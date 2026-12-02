"""KVKK veri işleme envanteri testleri.

Envanter yalnızca metin değil, **koddaki gerçek davranışa** bağlı olmalı:
saklama süreleri ortam değişkenlerinden okunur ve her kayıt işleyen kod
dosyasını gösterir. Bu testler, kaydın sessizce bayatlamasını engeller.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from fastapi.testclient import TestClient

from backend.app import privacy as P
from backend.app.main import app

DOSYA_DESENI = re.compile(r"backend/app/[a-z0-9_/]+\.py")
ZORUNLU_ALANLAR = ("kategori", "veri", "amac", "dayanak", "saklama", "imha", "kaynak", "aktarim")


class EnvanterIcerikTestleri(unittest.TestCase):
    def setUp(self):
        self.envanter = P.envanter({})

    def test_tum_kayitlar_alanlari_doldurur(self):
        self.assertGreaterEqual(len(self.envanter["kayitlar"]), 6)
        for kayit in self.envanter["kayitlar"]:
            for alan in ZORUNLU_ALANLAR:
                with self.subTest(kategori=kayit["kategori"], alan=alan):
                    self.assertTrue(str(kayit[alan]).strip(), f"{alan} boş")

    def test_kategoriler_benzersiz(self):
        adlar = [k["kategori"] for k in self.envanter["kayitlar"]]
        self.assertEqual(len(adlar), len(set(adlar)))

    def test_kaynak_dosyalari_gercekten_var(self):
        for kayit in self.envanter["kayitlar"]:
            dosyalar = DOSYA_DESENI.findall(kayit["kaynak"])
            self.assertTrue(dosyalar, f"{kayit['kategori']}: kod yolu yok")
            for dosya in dosyalar:
                with self.subTest(kategori=kayit["kategori"], dosya=dosya):
                    self.assertTrue((ROOT / dosya).is_file(), f"{dosya} yok")

    def test_ozet_sayilari_tutarli(self):
        ozet = self.envanter["ozet"]
        self.assertEqual(ozet["kategori"], len(self.envanter["kayitlar"]))
        self.assertEqual(ozet["acik_riza_gereken"],
                         sum(1 for k in self.envanter["kayitlar"] if "açık rıza" in k["dayanak"]))
        self.assertEqual(ozet["aktarim_var"],
                         sum(1 for k in self.envanter["kayitlar"]
                             if k["aktarim"] != P.AKTARIM_YOK))
        self.assertGreaterEqual(ozet["acik_riza_gereken"], 1, "Ses profili açık rıza gerektirir")

    def test_basvuru_ve_ihlal_metni_iletisim_adresini_tasir(self):
        self.assertIn(self.envanter["contact"], self.envanter["basvuru"])
        self.assertIn("DELETE /api/web/account", self.envanter["basvuru"])
        self.assertIn("72 saat", self.envanter["ihla"])


class SaklamaSuresiTestleri(unittest.TestCase):
    def _kayit(self, env, kategori):
        return next(k for k in P.envanter(env)["kayitlar"] if k["kategori"] == kategori)

    def test_varsayilan_sureler_kullanilir(self):
        self.assertIn("30 gün", self._kayit({}, "yedekler")["saklama"])
        self.assertIn("180 gün", self._kayit({}, "isteğe bağlı ses profili")["saklama"])
        self.assertIn("7 dosya", self._kayit({}, "işlem günlükleri")["saklama"])

    def test_ortam_degiskenleri_envantere_yansir(self):
        env = {"HAREZMI_BACKUP_KEEP_DAYS": "7",
               "HAREZMI_VOICE_RETENTION_DAYS": "90",
               "HAREZMI_LOG_BACKUP_COUNT": "3",
               "HAREZMI_BACKUP_ENCRYPTION": "required"}
        self.assertIn("7 gün", self._kayit(env, "yedekler")["saklama"])
        self.assertIn("AES-256-GCM", self._kayit(env, "yedekler")["saklama"])
        self.assertIn("90 gün", self._kayit(env, "isteğe bağlı ses profili")["saklama"])
        self.assertIn("3 dosya", self._kayit(env, "işlem günlükleri")["saklama"])

    def test_bozuk_deger_varsayilana_duser(self):
        kayit = self._kayit({"HAREZMI_BACKUP_KEEP_DAYS": "abc"}, "yedekler")
        self.assertIn("30 gün", kayit["saklama"])

    def test_sifreleme_kapaliyken_uyari_metni(self):
        kayit = self._kayit({"HAREZMI_BACKUP_ENCRYPTION": "off"}, "yedekler")
        self.assertIn("şifreleme kapalı", kayit["saklama"])


class EnvanterUcuTestleri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_uc_envanteri_dondurur(self):
        yanit = self.client.get("/api/web/privacy/envanter")
        self.assertEqual(yanit.status_code, 200)
        govde = yanit.json()
        self.assertEqual(govde["kayitlar"], P.envanter()["kayitlar"])
        self.assertEqual(govde["contact"], P.envanter()["contact"])

    def test_aydinlatma_ozeti_envantere_baglidir(self):
        ozet = self.client.get("/api/web/privacy").json()
        self.assertEqual(ozet["inventory_endpoint"], "/api/web/privacy/envanter")
        envanter = self.client.get(ozet["inventory_endpoint"]).json()
        self.assertEqual(envanter["version"], ozet["version"])
        self.assertEqual(envanter["contact"], ozet["contact"])


if __name__ == "__main__":
    unittest.main()
