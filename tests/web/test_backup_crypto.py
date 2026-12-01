"""Şifreli yedek zarfı ve fail-closed şifreleme politikası.

- Yedekler AES-256-GCM ile şifrelenir; başlık AAD olduğu için bozulma sessizce
  geçmez (yanlış parola ve kurcalanmış dosya reddedilir).
- ``required`` politikasında parola/kütüphane yoksa düz metin yedek bırakılmaz.
- ``preferred`` politikasında düz metin kalır ama durum ``skipped`` raporlanır.
- Şifreli yedek parola olmadan doğrulanamaz/geri yüklenemez.
"""
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import backup as B, backup_crypto as X, commercial as C, storage as S

ENV_KEYS = ("HAREZMI_BACKUP_DIR", "HAREZMI_BACKUP_OFFSITE_DIR", "HAREZMI_BACKUP_KEEP_DAYS",
            X.POLICY_ENV, X.PASSPHRASE_ENV)
SECRET = "drill-parola-1234567890"
WRONG = "baska-parola-0987654321"


class CryptoEnvelope(unittest.TestCase):
    """Zarf biçimi: şifreleme, çözme ve kurcalama tespiti."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.source = self.dir / "kaynak.sqlite3"
        self.source.write_bytes(b"SQLite format 3\x00" + bytes(range(64)))

    def tearDown(self):
        self.tmp.cleanup()

    def test_round_trip_keeps_bytes_and_marks_magic(self):
        sealed = self.dir / "kaynak.sqlite3.enc"
        X.encrypt_file(self.source, sealed, SECRET)
        self.assertTrue(X.is_encrypted(sealed))
        self.assertFalse(X.is_encrypted(self.source))
        plain = self.dir / "cozulen.sqlite3"
        X.decrypt_file(sealed, plain, SECRET)
        self.assertEqual(plain.read_bytes(), self.source.read_bytes())

    def test_wrong_passphrase_is_rejected(self):
        sealed = self.dir / "kaynak.sqlite3.enc"
        X.encrypt_file(self.source, sealed, SECRET)
        with self.assertRaises(X.BackupCryptoError):
            X.decrypt_file(sealed, self.dir / "yanlis.sqlite3", WRONG)

    def test_tampered_ciphertext_is_rejected(self):
        sealed = self.dir / "kaynak.sqlite3.enc"
        X.encrypt_file(self.source, sealed, SECRET)
        data = bytearray(sealed.read_bytes())
        data[-1] ^= 0xFF
        sealed.write_bytes(bytes(data))
        with self.assertRaises(X.BackupCryptoError):
            X.decrypt_file(sealed, self.dir / "bozuk.sqlite3", SECRET)

    def test_short_passphrase_is_refused(self):
        with self.assertRaises(X.BackupCryptoError):
            X.encrypt_file(self.source, self.dir / "kisa.sqlite3.enc", "kisa-parola")


class EncryptionPolicy(unittest.TestCase):
    """Politika çözümleme ve hazırlık raporu."""

    def test_policy_values(self):
        self.assertEqual(X.policy({}), "off")
        self.assertEqual(X.policy({X.POLICY_ENV: " Required "}), "required")
        self.assertEqual(X.policy({X.POLICY_ENV: "bazen"}), "invalid")

    def test_status_reports_missing_passphrase(self):
        state = X.status({X.POLICY_ENV: "required"})
        self.assertFalse(state["active"])
        self.assertFalse(state["passphrase_set"])
        self.assertIn(X.PASSPHRASE_ENV, state["reason"])

    def test_status_active_with_passphrase(self):
        state = X.status({X.POLICY_ENV: "required", X.PASSPHRASE_ENV: SECRET})
        self.assertTrue(state["active"])
        self.assertIsNone(state["reason"])

    def test_off_policy_needs_nothing(self):
        state = X.status({})
        self.assertFalse(state["active"])
        self.assertTrue(state["ready"])


class EncryptedBackups(unittest.TestCase):
    """storage katmanı: yedek oluşturma, doğrulama, geri yükleme."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old_db = S.DB
        self._env = dict(os.environ)
        for key in ENV_KEYS:
            os.environ.pop(key, None)
        S.DB = Path(self.tmp.name) / "drill.sqlite3"
        os.environ["HAREZMI_BACKUP_DIR"] = str(Path(self.tmp.name) / "backups")
        S.init()
        self.token = C.USER.set("drill")
        S.create_project("İlk Proje")

    def tearDown(self):
        C.USER.reset(self.token)
        os.environ.clear()
        os.environ.update(self._env)
        S.DB = self._old_db
        self.tmp.cleanup()

    def backup_dir(self):
        return Path(self.tmp.name) / "backups"

    def names(self):
        return sorted(project["name"] for project in S.list_projects())

    def require_encryption(self):
        os.environ[X.POLICY_ENV] = "required"
        os.environ[X.PASSPHRASE_ENV] = SECRET

    def test_required_encrypts_backup_and_restore_round_trip(self):
        self.require_encryption()
        saved = S.create_backup("drill")

        self.assertEqual(saved["encryption"]["status"], "encrypted")
        self.assertTrue(saved["file"].endswith(".sqlite3.enc"))
        # Düz metin yedek ve sidecar'ı diskte kalmamalı.
        self.assertEqual([p.name for p in self.backup_dir().glob("web_projects-*.sqlite3")], [])
        self.assertTrue(X.is_encrypted(saved["path"]))

        report = S.verify_backup(saved["path"])
        self.assertEqual(report["status"], "ok")
        self.assertTrue(report["encrypted"])

        S.create_project("Sonradan Eklenen")
        restored = S.restore_backup(saved["path"])
        self.assertEqual(restored["status"], "ok")
        self.assertEqual(self.names(), ["İlk Proje"])
        self.assertTrue(restored["safety_backup"].endswith(".sqlite3.enc"))
        self.assertEqual(S.verify_backup(restored["safety_backup"])["status"], "ok")

    def test_required_without_passphrase_creates_no_backup(self):
        os.environ[X.POLICY_ENV] = "required"
        with self.assertRaises(RuntimeError):
            S.create_backup("drill")
        self.assertEqual(list(self.backup_dir().glob("web_projects-*")), [])
        self.assertEqual(S.backup_health()["status"], "error")

    def test_invalid_policy_is_fail_closed(self):
        os.environ[X.POLICY_ENV] = "bazen"
        with self.assertRaises(RuntimeError):
            S.create_backup("drill")
        self.assertEqual(list(self.backup_dir().glob("web_projects-*")), [])

    def test_preferred_without_passphrase_keeps_plaintext_with_warning(self):
        os.environ[X.POLICY_ENV] = "preferred"
        saved = S.create_backup("drill")
        self.assertEqual(saved["encryption"]["status"], "skipped")
        self.assertTrue(saved["file"].endswith(".sqlite3"))
        self.assertEqual(S.verify_backup(saved["path"])["status"], "ok")

    def test_encrypted_backup_without_passphrase_is_not_healthy(self):
        self.require_encryption()
        saved = S.create_backup("drill")
        os.environ.pop(X.PASSPHRASE_ENV)
        report = S.verify_backup(saved["path"])
        self.assertEqual(report["status"], "error")
        self.assertTrue(report["encrypted"])
        with self.assertRaises(ValueError):
            S.restore_backup(saved["path"])

    def test_offsite_copy_ships_ciphertext_only(self):
        offsite = Path(self.tmp.name) / "offsite"
        offsite.mkdir()
        os.environ["HAREZMI_BACKUP_OFFSITE_DIR"] = str(offsite)
        self.require_encryption()
        saved = S.create_backup("drill")
        self.assertTrue(saved["offsite"]["ok"])
        self.assertEqual([p.name for p in offsite.glob("*.sqlite3")], [])
        copied = [p.name for p in offsite.iterdir()]
        self.assertIn(saved["file"], copied)
        self.assertIn(saved["file"] + ".sha256", copied)

    def test_cli_decrypt_writes_plaintext_copy_and_rejects_wrong_passphrase(self):
        self.require_encryption()
        saved = S.create_backup("drill")
        target = Path(self.tmp.name) / "cozulen.sqlite3"
        output = io.StringIO()
        with redirect_stdout(output):
            code = B.main(["--decrypt", saved["path"], "--out", str(target)])
        self.assertEqual(code, 0)
        self.assertTrue(target.is_file())
        conn = sqlite3.connect(target)
        try:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        finally:
            conn.close()

        os.environ[X.PASSPHRASE_ENV] = WRONG
        output = io.StringIO()
        with redirect_stdout(output):
            code = B.main(["--decrypt", saved["path"], "--out", str(Path(self.tmp.name) / "y.sqlite3")])
        self.assertEqual(code, 1)
        self.assertIn('"status": "error"', output.getvalue())

    def test_bare_cli_verify_reports_success_then_failure(self):
        # Haftalık cron argümansız ``--verify`` çağırır; argüman yokluğu
        # "işlem seçilmedi" hatasına dönüşmemeli.
        self.require_encryption()
        saved = S.create_backup("drill")
        output = io.StringIO()
        with redirect_stdout(output):
            code = B.main(["--verify"])
        self.assertEqual(code, 0, output.getvalue())
        report = json.loads(output.getvalue())
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["count"], 1)

        # Tek bayt bozulması sessizce geçmemeli: status=error ve çıkış kodu 1.
        tampered = bytearray(Path(saved["path"]).read_bytes())
        tampered[-1] ^= 0xFF
        Path(saved["path"]).write_bytes(tampered)
        self.assertEqual(S.verify_backups()["status"], "error")
        output = io.StringIO()
        with redirect_stdout(output):
            code = B.main(["--verify"])
        self.assertEqual(code, 1, output.getvalue())
        self.assertEqual(json.loads(output.getvalue())["status"], "error")

    def test_bare_cli_verify_fails_closed_without_passphrase(self):
        self.require_encryption()
        S.create_backup("drill")
        os.environ.pop(X.PASSPHRASE_ENV)
        self.assertEqual(S.verify_backups()["status"], "error")
        output = io.StringIO()
        with redirect_stdout(output):
            code = B.main(["--verify"])
        self.assertEqual(code, 1, output.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
