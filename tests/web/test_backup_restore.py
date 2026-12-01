"""Yedekten geri yükleme tatbikatı.

- Yedek checksum + SQLite bütünlüğü doğrulanmadan canlı veriye dokunulmaz.
- Geri yüklemeden önce mevcut veritabanı ``web_projects-pre-restore-*`` olarak
  saklanır; yanlış yedek seçilirse geri dönüş vardır.
- CLI (`python -m backend.app.backup --restore ...`) aynı güvenlik kurallarını uygular.
"""
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import backup as B, commercial as C, storage as S

ENV_KEYS = ("HAREZMI_BACKUP_DIR", "HAREZMI_BACKUP_OFFSITE_DIR", "HAREZMI_BACKUP_KEEP_DAYS")


class BackupRestore(unittest.TestCase):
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

    def names(self):
        return sorted(project["name"] for project in S.list_projects())

    def test_round_trip_restores_and_keeps_safety_copy(self):
        saved = S.create_backup("drill")
        self.assertEqual(S.verify_backup(saved["path"])["status"], "ok")
        S.create_project("Sonradan Eklenen")
        self.assertEqual(self.names(), ["Sonradan Eklenen", "İlk Proje"])
        with S.connect() as conn:
            before = conn.execute("SELECT count(*) FROM projects").fetchone()[0]

        result = S.restore_backup(saved["path"])

        self.assertEqual(result["status"], "ok")
        self.assertEqual(self.names(), ["İlk Proje"])
        safety = result["safety_backup"]
        self.assertTrue(safety and Path(safety).is_file())
        safety_report = S.verify_backup(safety)
        self.assertEqual(safety_report["status"], "ok")
        # Güvenlik kopyası geri yüklemeden önceki tüm projeleri (varsayılan dahil) taşır.
        self.assertEqual(safety_report["projects"], before)

    def test_tampered_backup_is_rejected_without_touching_live_data(self):
        saved = S.create_backup("drill")
        S.create_project("Korunan Proje")
        path = Path(saved["path"])
        data = bytearray(path.read_bytes())
        data[-1] ^= 0xFF
        path.write_bytes(bytes(data))

        with self.assertRaises(ValueError):
            S.restore_backup(path)
        self.assertEqual(self.names(), ["Korunan Proje", "İlk Proje"])

    def test_missing_backup_is_rejected(self):
        with self.assertRaises(ValueError):
            S.restore_backup(Path(self.tmp.name) / "yok.sqlite3")
        self.assertEqual(self.names(), ["İlk Proje"])

    def test_cli_restore_returns_zero_and_reports_error(self):
        saved = S.create_backup("drill")
        S.create_project("Geri Alınacak")
        output = io.StringIO()
        with redirect_stdout(output):
            code = B.main(["--restore", saved["path"]])
        self.assertEqual(code, 0)
        self.assertIn('"safety_backup"', output.getvalue())
        self.assertEqual(self.names(), ["İlk Proje"])

        output = io.StringIO()
        with redirect_stdout(output):
            code = B.main(["--restore", str(Path(self.tmp.name) / "yok.sqlite3")])
        self.assertEqual(code, 1)
        self.assertIn('"status": "error"', output.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
