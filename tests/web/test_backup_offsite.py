"""Offsite yedek senkronizasyonu (rclone köprüsü) testleri.

Gerçek rclone kurulumu gerekmez: ``senkron`` çalıştırıcıyı parametre olarak
alır, testler sahte bir runner ile komut sırasını ve hata davranışını denetler.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from backend.app import backup, backup_offsite as B, storage as S

UZAK = "b2:harezmi-yedek"


class AyarVeKomutTestleri(unittest.TestCase):
    def test_varsayilan_yerel_dizin_ve_bos_uzak(self):
        ayar = B.ayarlar({})
        self.assertEqual(ayar["remote"], "")
        self.assertEqual(ayar["binary"], "rclone")
        self.assertEqual(ayar["local"].name, "backups")

    def test_ortam_degiskenleri_okunur(self):
        ayar = B.ayarlar({"HAREZMI_BACKUP_DIR": "/yedekler",
                          "HAREZMI_BACKUP_RCLONE_REMOTE": UZAK,
                          "HAREZMI_BACKUP_RCLONE_BIN": "/usr/bin/rclone"})
        self.assertEqual(str(ayar["local"]).replace("\\", "/"), "/yedekler")
        self.assertEqual(ayar["remote"], UZAK)
        self.assertEqual(ayar["binary"], "/usr/bin/rclone")

    def test_eksik_ve_bozuk_uzak_hedef_hata_verir(self):
        self.assertTrue(B.dogrula(B.ayarlar({})))
        self.assertTrue(B.dogrula(B.ayarlar({"HAREZMI_BACKUP_RCLONE_REMOTE": "yedekler"})))
        self.assertTrue(B.dogrula(B.ayarlar({"HAREZMI_BACKUP_RCLONE_REMOTE": "b2:boş luk"})))
        self.assertEqual(B.dogrula(B.ayarlar({"HAREZMI_BACKUP_RCLONE_REMOTE": UZAK})), [])

    def test_komutlar_kopyalar_ve_dogrular(self):
        komutlar = B.komutlar(B.ayarlar({"HAREZMI_BACKUP_RCLONE_REMOTE": UZAK}))
        self.assertEqual(len(komutlar), 2)
        kopyala, dogrula = komutlar
        self.assertEqual(kopyala[:2], ["rclone", "copy"])
        self.assertIn("--immutable", kopyala)
        self.assertIn("--checksum", kopyala)
        self.assertIn(B.YEDEK_DESENI, kopyala)
        self.assertEqual(dogrula[:2], ["rclone", "check"])
        self.assertIn("--one-way", dogrula)


class SenkronTestleri(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = {"HAREZMI_BACKUP_DIR": self.tmp.name,
                    "HAREZMI_BACKUP_RCLONE_REMOTE": UZAK}

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_komutlari_dondurur_calistirmaz(self):
        def patlar(komut):  # pragma: no cover - çağrılmamalı
            raise AssertionError("dry_run çalıştırıcı çağırmamalı")

        sonuc = B.senkron(runner=patlar, env=self.env, dry_run=True)
        self.assertEqual(sonuc["status"], "ok")
        self.assertTrue(sonuc["dry_run"])
        self.assertEqual(len(sonuc["commands"]), 2)

    def test_basarili_senkron_dogrulanir(self):
        cagrilar = []

        def runner(komut):
            cagrilar.append(komut)
            return 0, "Transferred: 3 / 3"

        sonuc = B.senkron(runner=runner, env=self.env)
        self.assertEqual(sonuc["status"], "ok")
        self.assertTrue(sonuc["verified"])
        self.assertEqual([k[1] for k in cagrilar], ["copy", "check"])
        self.assertEqual(sonuc["remote"], UZAK)

    def test_kopyalama_hatasi_durur(self):
        cagrilar = []

        def runner(komut):
            cagrilar.append(komut)
            return 3, "directory not found"

        sonuc = B.senkron(runner=runner, env=self.env)
        self.assertEqual(sonuc["status"], "error")
        self.assertIn("copy", sonuc["error"])
        self.assertEqual(len(cagrilar), 1, "Kopyalama başarısızken doğrulama çalışmamalı")
        self.assertIn("directory not found", sonuc["steps"][0]["output"])

    def test_dogrulama_hatasi_cikis_kodu_uretir(self):
        sonuc = B.senkron(runner=lambda komut: (0 if komut[1] == "copy" else 1, "differ"), env=self.env)
        self.assertEqual(sonuc["status"], "error")
        self.assertIn("check", sonuc["error"])

    def test_eksik_yapilandirma_ve_dizin_hata_verir(self):
        with self.assertRaises(B.OffsiteHatasi):
            B.senkron(env={"HAREZMI_BACKUP_DIR": self.tmp.name})
        with self.assertRaises(B.OffsiteHatasi):
            B.senkron(env={"HAREZMI_BACKUP_DIR": str(Path(self.tmp.name) / "yok"),
                           "HAREZMI_BACKUP_RCLONE_REMOTE": UZAK})


class CliTestleri(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_db = S.DB
        S.DB = Path(self.tmp.name) / "cli.sqlite3"

    def tearDown(self):
        S.DB = self.old_db
        self.tmp.cleanup()

    def test_sync_offsite_uzak_hedef_yoksa_1_doner(self):
        tampon = io.StringIO()
        with patch.dict(os.environ, {"HAREZMI_BACKUP_DIR": self.tmp.name}, clear=False):
            os.environ.pop("HAREZMI_BACKUP_RCLONE_REMOTE", None)
            with contextlib.redirect_stdout(tampon):
                kod = backup.main(["--sync-offsite"])
        cikti = json.loads(tampon.getvalue())
        self.assertEqual(kod, 1)
        self.assertEqual(cikti["status"], "error")
        self.assertIn("HAREZMI_BACKUP_RCLONE_REMOTE", cikti["error"])
