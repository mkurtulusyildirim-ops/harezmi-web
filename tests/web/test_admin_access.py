"""Yönetici paneli erişim denetimi testleri.

Kurallar:
- ``MEK_ADMIN_USERS`` doluysa yalnızca listedeki kimlik girer.
- Liste boşsa üretimde kimse giremez (fail-closed); yerelde yalnızca aynı makine.
- ``HAREZMI_ADMIN_OPEN=1`` yalnızca yerel modda uzak istemciye açar.
- ``user_roles`` tablosundaki ``admin`` etiketi tek başına panel açmaz.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app import storage as S

LOCAL = ("127.0.0.1", 50000)
REMOTE = ("203.0.113.7", 51234)
SECRET = "z" * 40


class AdminAccess(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old_db = S.DB
        self._env = dict(os.environ)
        S.DB = Path(self.tmp.name) / "admin.sqlite3"
        S.init()
        for key in (
            "HAREZMI_MODE",
            "HAREZMI_GATEWAY_SECRET",
            "MEK_ADMIN_USERS",
            "MEK_PILOT_USERS",
            "MEK_PILOT_MODULES",
            "HAREZMI_ADMIN_OPEN",
        ):
            os.environ.pop(key, None)
        self.local = TestClient(app, client=LOCAL)
        self.remote = TestClient(app, client=REMOTE)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)
        S.DB = self._old_db
        self.tmp.cleanup()

    def production(self, users="local"):
        os.environ["HAREZMI_MODE"] = "production"
        os.environ["HAREZMI_GATEWAY_SECRET"] = SECRET
        os.environ["MEK_PILOT_USERS"] = users
        os.environ["MEK_PILOT_MODULES"] = "isi-kaybi"

    @staticmethod
    def headers(user="local"):
        return {"X-Harezmi-Gateway": SECRET, "X-Harezmi-User": user}

    def test_remote_client_is_rejected_in_local_mode(self):
        self.assertEqual(self.remote.get("/admin").status_code, 403)
        self.assertEqual(self.remote.get("/api/web/admin/overview").status_code, 403)
        self.assertEqual(self.remote.get("/api/web/admin/page").status_code, 403)
        written = self.remote.post("/api/web/admin/modules", json={"modules": ["isi-kaybi"]})
        self.assertEqual(written.status_code, 403)

    def test_loopback_client_is_allowed_in_local_mode(self):
        page = self.local.get("/admin")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.headers["cache-control"], "no-store")
        self.assertEqual(page.headers["x-frame-options"], "DENY")
        self.assertEqual(page.headers["referrer-policy"], "no-referrer")
        overview = self.local.get("/api/web/admin/overview")
        self.assertEqual(overview.status_code, 200, overview.text[:300])
        self.assertTrue(overview.json()["is_admin"])

    def test_explicit_admin_list_restricts_even_loopback(self):
        os.environ["MEK_ADMIN_USERS"] = "patron"
        self.assertEqual(self.local.get("/admin").status_code, 403)
        os.environ["MEK_ADMIN_USERS"] = "local"
        self.assertEqual(self.local.get("/admin").status_code, 200)
        self.assertEqual(self.remote.get("/admin").status_code, 403)

    def test_admin_open_flag_is_local_only(self):
        os.environ["HAREZMI_ADMIN_OPEN"] = "1"
        self.assertEqual(self.remote.get("/admin").status_code, 200)
        self.production()
        self.assertEqual(self.remote.get("/admin", headers=self.headers()).status_code, 403)

    def test_production_without_admin_list_is_fail_closed(self):
        self.production()
        self.assertEqual(self.remote.get("/admin", headers=self.headers()).status_code, 403)
        self.assertEqual(
            self.remote.get("/api/web/admin/overview", headers=self.headers()).status_code, 403
        )
        self.assertEqual(
            self.remote.post(
                "/api/web/admin/users", json={"user_id": "yeni", "approve": True}, headers=self.headers()
            ).status_code,
            403,
        )

    def test_production_allows_only_listed_admin(self):
        self.production(users="patron,ikinci")
        os.environ["MEK_ADMIN_USERS"] = "patron"
        self.assertEqual(
            self.remote.get("/api/web/admin/overview", headers=self.headers("ikinci")).status_code, 403
        )
        allowed = self.remote.get("/api/web/admin/overview", headers=self.headers("patron"))
        self.assertEqual(allowed.status_code, 200, allowed.text[:300])
        self.assertTrue(allowed.json()["is_admin"])
        self.assertEqual(allowed.headers["cache-control"], "no-store")
        self.assertEqual(self.remote.get("/admin", headers=self.headers("patron")).status_code, 200)

    def test_role_label_alone_does_not_grant_panel(self):
        self.production()
        with S.connect() as conn:
            conn.execute(
                "INSERT INTO user_roles(user_id,role,updated) VALUES(?,?,?)",
                ("local", "admin", "2026-01-01T00:00:00"),
            )
        self.assertEqual(
            self.remote.get("/api/web/admin/overview", headers=self.headers()).status_code, 403
        )

    def test_write_endpoints_require_admin(self):
        self.assertEqual(
            self.remote.put("/api/web/admin/users/demo/role", json={"role": "admin"}).status_code, 403
        )
        self.assertEqual(self.remote.delete("/api/web/admin/users/demo").status_code, 403)
        self.assertEqual(
            self.local.put("/api/web/admin/users/demo/role", json={"role": "mühendis"}).status_code, 200
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
