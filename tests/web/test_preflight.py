"""Üretim öncesi yapılandırma denetimi (``python -m backend.app.preflight``).

Kurallar:
- Gateway sırrı, yönetici listesi ve KVKK iletişimi eksikse yayın kapısı kapanır.
- Offsite yedek dizini yerel dizinle aynı olamaz; iki dizinin de yazılabilir olması gerekir.
- Bozuk/yok veritabanı ayırt edilir; denetim canlı veriyi değiştirmez.
- ``--strict`` uyarıları da hata sayar; ``--json`` makine tarafından okunur çıktı verir.
"""
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import preflight as P

GATEWAY_SECRET = "0123456789abcdef" * 3


def production_env(tmp, **overrides):
    """Geçerli bir üretim ortamı; testler tek alanı bozarak ihlal üretir."""
    env = {
        "HAREZMI_MODE": "production",
        "HAREZMI_GATEWAY_SECRET": GATEWAY_SECRET,
        "MEK_ADMIN_USERS": "platform-admin",
        "MEK_PILOT_USERS": "pilot-user",
        "HAREZMI_PAYMENT_SECRET": "f" * 40,
        "HAREZMI_PRIVACY_CONTACT": "destek@ornek.com",
        "HAREZMI_PRIVACY_CONTROLLER": "Harezmi MEK",
        "HAREZMI_PRIVACY_VERSION": "2026-12-01",
        "HAREZMI_BACKUP_DIR": str(Path(tmp) / "backups"),
        "HAREZMI_BACKUP_OFFSITE_DIR": str(Path(tmp) / "offsite"),
        "HAREZMI_BACKUP_KEEP_DAYS": "30",
        # Pilot verisi (IFC modelleri, ses profilleri) offsite'e düz metin çıkmasın.
        "HAREZMI_BACKUP_ENCRYPTION": "required",
        "HAREZMI_BACKUP_PASSPHRASE": "ci-drill-parola-1234567890",
        "HAREZMI_LOG_LEVEL": "INFO",
        "HAREZMI_RATE_LIMIT": "true",
        "HAREZMI_VOICE_CONSENT_REQUIRED": "true",
    }
    env.update(overrides)
    # Varsayılan offsite bağlama noktası hazır; preflight dizini kendisi oluşturmaz.
    Path(tmp, "offsite").mkdir(parents=True, exist_ok=True)
    return env


@contextmanager
def clean_environ(values):
    """Ortam değişkenlerini izole eder (CLI testleri ``os.environ`` okur)."""
    old = dict(os.environ)
    for key in list(os.environ):
        if key.startswith(("HAREZMI_", "MEK_")):
            os.environ.pop(key)
    os.environ.update(values)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(old)


class Preflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "ready.sqlite3"
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE projects(id TEXT PRIMARY KEY, name TEXT NOT NULL)")
        conn.commit()
        conn.close()

    @staticmethod
    def check(report, ident):
        rows = [row for row in report["checks"] if row["id"] == ident]
        assert len(rows) == 1, f"{ident} için tek kayıt beklenirdi: {rows}"
        return rows[0]

    def test_valid_production_environment_passes(self):
        report = P.run(environ=production_env(self.tmp.name), db_path=self.db)
        self.assertEqual(report["status"], "ok", report)
        self.assertEqual(report["counts"]["error"], 0)
        self.assertEqual(report["counts"]["warning"], 0)
        self.assertEqual(self.check(report, "database")["status"], "ok")
        self.assertEqual(self.check(report, "backup_offsite")["status"], "ok")

    def test_missing_gateway_and_admin_block_release(self):
        env = production_env(self.tmp.name, HAREZMI_GATEWAY_SECRET="", MEK_ADMIN_USERS="")
        report = P.run(environ=env, db_path=self.db)
        self.assertEqual(report["status"], "error")
        self.assertEqual(self.check(report, "gateway_secret")["status"], "error")
        self.assertEqual(self.check(report, "admin_users")["status"], "error")

    def test_placeholder_and_short_secrets_are_rejected(self):
        env = production_env(
            self.tmp.name,
            HAREZMI_GATEWAY_SECRET="REPLACE_WITH_RANDOM_SECRET_AT_LEAST_32_CHARACTERS",
            HAREZMI_PAYMENT_SECRET="short",
        )
        report = P.run(environ=env, db_path=self.db)
        self.assertEqual(self.check(report, "gateway_secret")["status"], "error")
        self.assertEqual(self.check(report, "payment_secret")["status"], "error")

    def test_predictable_gateway_secret_only_warns(self):
        report = P.run(environ=production_env(self.tmp.name, HAREZMI_GATEWAY_SECRET="x" * 40),
                       db_path=self.db)
        self.assertEqual(self.check(report, "gateway_secret")["status"], "warning")
        self.assertNotEqual(report["status"], "error")

    def test_offsite_cannot_be_local_backup_dir(self):
        shared = str(Path(self.tmp.name) / "same")
        env = production_env(self.tmp.name, HAREZMI_BACKUP_DIR=shared, HAREZMI_BACKUP_OFFSITE_DIR=shared)
        report = P.run(environ=env, db_path=self.db)
        self.assertEqual(self.check(report, "backup_offsite")["status"], "error")
        self.assertEqual(report["status"], "error")

    def test_missing_offsite_warns_but_does_not_block(self):
        env = production_env(self.tmp.name)
        env.pop("HAREZMI_BACKUP_OFFSITE_DIR")
        report = P.run(environ=env, db_path=self.db)
        self.assertEqual(self.check(report, "backup_offsite")["status"], "warning")
        self.assertEqual(report["status"], "warning")

    def test_missing_offsite_mount_is_error(self):
        missing = str(Path(self.tmp.name) / "takili-degil" / "yedek")
        env = production_env(self.tmp.name, HAREZMI_BACKUP_OFFSITE_DIR=missing)
        self.assertFalse(Path(missing).exists())
        report = P.run(environ=env, db_path=self.db)
        self.assertEqual(self.check(report, "backup_offsite")["status"], "error")
        self.assertFalse(Path(missing).exists(), "preflight bağlama noktasını oluşturmamalı")

    def test_database_missing_and_corrupt_are_reported(self):
        missing = P.run(environ=production_env(self.tmp.name), db_path=Path(self.tmp.name) / "yok.sqlite3")
        self.assertEqual(self.check(missing, "database")["status"], "warning")
        broken = Path(self.tmp.name) / "bozuk.sqlite3"
        broken.write_bytes(b"bu bir veritabani degil" * 20)
        corrupt = P.run(environ=production_env(self.tmp.name), db_path=broken)
        self.assertEqual(self.check(corrupt, "database")["status"], "error")
        self.assertEqual(corrupt["status"], "error")

    def test_default_privacy_contact_warns(self):
        env = production_env(self.tmp.name, HAREZMI_PRIVACY_CONTACT=P.DEFAULT_PRIVACY_CONTACT)
        report = P.run(environ=env, db_path=self.db)
        self.assertEqual(self.check(report, "privacy_contact")["status"], "warning")

    def test_cli_exit_codes_and_json(self):
        good = production_env(self.tmp.name)
        with clean_environ(good):
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                self.assertEqual(P.main(["--json", "--database", str(self.db)]), 0)
            report = json.loads(buffer.getvalue())
            self.assertEqual(report["status"], "ok")
            self.assertIn("checks", report)
        bad = production_env(self.tmp.name, MEK_ADMIN_USERS="")
        with clean_environ(bad):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(P.main(["--database", str(self.db)]), 1)

    def test_strict_mode_fails_on_warnings(self):
        env = production_env(self.tmp.name)
        env.pop("HAREZMI_BACKUP_OFFSITE_DIR")
        with clean_environ(env):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(P.main(["--database", str(self.db)]), 0)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(P.main(["--strict", "--database", str(self.db)]), 1)


if __name__ == "__main__":
    unittest.main()
