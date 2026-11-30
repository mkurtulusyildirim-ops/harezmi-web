"""Yönetici abonelik yönetimi testleri.

Elle atama yalnızca yöneticiye açıktır, ödeme kaydı üretmez ve denetim kaydına yazılır.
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
from backend.app import commercial as C

LOCAL = ("127.0.0.1", 50000)
REMOTE = ("203.0.113.7", 51234)
FUTURE = "2099-12-31"
PAST = "2000-01-01"


class SubscriptionAdmin(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old_db = S.DB
        self._env = dict(os.environ)
        S.DB = Path(self.tmp.name) / "subscription.sqlite3"
        S.init()
        for key in ("HAREZMI_MODE", "HAREZMI_GATEWAY_SECRET", "MEK_ADMIN_USERS", "HAREZMI_ADMIN_OPEN"):
            os.environ.pop(key, None)
        self.local = TestClient(app, client=LOCAL)
        self.remote = TestClient(app, client=REMOTE)

    def tearDown(self):
        C.USER.set("local")
        os.environ.clear()
        os.environ.update(self._env)
        S.DB = self._old_db
        self.tmp.cleanup()

    def assign(self, plan="starter", expires=FUTURE, client=None):
        return (client or self.local).put(
            "/api/web/admin/users/demo/subscription", json={"plan": plan, "expires": expires}
        )

    def plan_of(self, user):
        token = C.USER.set(user)
        try:
            with S.connect() as conn:
                return C.plan(conn)
        finally:
            C.USER.reset(token)

    def test_admin_assigns_and_clears_subscription(self):
        response = self.assign()
        self.assertEqual(response.status_code, 200, response.text[:300])
        self.assertEqual(response.json()["plan"], "starter")
        self.assertEqual(response.json()["source"], "manual")
        self.assertEqual(self.plan_of("demo"), "starter")
        overview = self.local.get("/api/web/admin/overview").json()
        row = next(item for item in overview["users"] if item["user_id"] == "demo")
        self.assertEqual(row["plan"], "starter")
        self.assertTrue(row["expires"].startswith("2099-12-31"))
        cleared = self.local.delete("/api/web/admin/users/demo/subscription")
        self.assertEqual(cleared.status_code, 200)
        self.assertEqual(self.plan_of("demo"), "free")

    def test_remote_client_cannot_assign_or_clear_subscription(self):
        self.assertEqual(self.assign(client=self.remote).status_code, 403)
        self.assertEqual(self.remote.delete("/api/web/admin/users/demo/subscription").status_code, 403)
        self.assertEqual(self.plan_of("demo"), "free")

    def test_invalid_plan_and_past_date_are_rejected(self):
        self.assertEqual(self.assign(plan="free").status_code, 422)
        self.assertEqual(self.assign(plan="platinum").status_code, 422)
        self.assertEqual(self.assign(expires=PAST).status_code, 422)
        self.assertEqual(self.assign(expires="31.12.2099").status_code, 422)
        self.assertEqual(self.plan_of("demo"), "free")

    def test_manual_assignment_does_not_create_payment_record(self):
        self.assertEqual(self.assign().status_code, 200)
        with S.connect() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM paid_members").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM payment_events").fetchone()[0], 0)

    def test_subscription_change_is_audited(self):
        self.assertEqual(self.assign().status_code, 200)
        self.assertEqual(self.local.delete("/api/web/admin/users/demo/subscription").status_code, 200)
        actions = [row["action"] for row in self.local.get("/api/web/admin/overview").json()["audit"]]
        self.assertIn("subscription_saved", actions)
        self.assertIn("subscription_cleared", actions)


if __name__ == "__main__":
    unittest.main(verbosity=2)
