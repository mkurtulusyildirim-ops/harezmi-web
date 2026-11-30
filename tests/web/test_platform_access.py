"""Ücretsiz/ekonomik erişim, yönetici mutlak girişi ve kullanıcı kısıtları.

Kurallar:
- ``MEK_ADMIN_USERS`` kimlikleri pilot onayı, modül listesi, rapor/AI kotası,
  hız sınırı ve kullanıcı kısıtlarından muaftır.
- ``access_mode=open`` iken herkes ücretsiz planla girer; ``pilot`` iken onay gerekir.
- Yönetici, kullanıcıyı ``limited`` (rapor/AI kapalı) veya ``suspended``
  (tüm API kapalı) olarak kısıtlayabilir; kendisi ve diğer yöneticiler korunur.
- Plan fiyat/limitleri panelden kaydedilir ve anında geçerli olur.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app import storage as S, commercial as C, registry as R, quota as Q, limiter as L

LOCAL = ("127.0.0.1", 50000)
REMOTE = ("203.0.113.7", 51234)
SECRET = "p" * 40
ENV_KEYS = (
    "HAREZMI_MODE",
    "HAREZMI_GATEWAY_SECRET",
    "MEK_ADMIN_USERS",
    "MEK_PILOT_USERS",
    "MEK_PILOT_MODULES",
    "HAREZMI_ADMIN_OPEN",
    "HAREZMI_ACCESS_MODE",
    "HAREZMI_RATE_LIMIT",
    "HAREZMI_RATE_LIMIT_PER_MINUTE",
    "HAREZMI_RATE_LIMIT_WINDOW_SECONDS",
    "HAREZMI_AI_MONTHLY_LIMIT",
)


class PlatformAccess(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old_db = S.DB
        self._env = dict(os.environ)
        S.DB = Path(self.tmp.name) / "platform.sqlite3"
        S.init()
        R.load()
        for key in ENV_KEYS:
            os.environ.pop(key, None)
        self.local = TestClient(app, client=LOCAL)
        self.remote = TestClient(app, client=REMOTE)
        L.reset()

    def tearDown(self):
        C.USER.set("local")
        os.environ.clear()
        os.environ.update(self._env)
        S.DB = self._old_db
        L.reset()
        self.tmp.cleanup()

    def production(self, users="member", admin="patron"):
        os.environ.update({
            "HAREZMI_MODE": "production",
            "HAREZMI_GATEWAY_SECRET": SECRET,
            "MEK_PILOT_USERS": users,
            "MEK_PILOT_MODULES": "isi-kaybi",
        })
        if admin:
            os.environ["MEK_ADMIN_USERS"] = admin

    @staticmethod
    def headers(user):
        return {"X-Harezmi-Gateway": SECRET, "X-Harezmi-User": user}

    def as_user(self, user, action):
        token = C.USER.set(user)
        try:
            return action()
        finally:
            C.USER.reset(token)

    def test_admin_bypasses_pilot_and_sees_every_module(self):
        self.production(users="member", admin="patron")
        admin_catalog = self.remote.get("/api/web/catalog", headers=self.headers("patron"))
        self.assertEqual(admin_catalog.status_code, 200, admin_catalog.text[:300])
        expected = set(R.ITEMS) - {"havuz_motoru-havuz_kimyasal_hesapla"}
        self.assertEqual({m["key"] for m in admin_catalog.json()["modules"]}, expected)
        member_catalog = self.remote.get("/api/web/catalog", headers=self.headers("member"))
        self.assertEqual(member_catalog.status_code, 200)
        self.assertEqual({m["key"] for m in member_catalog.json()["modules"]}, {"isi-kaybi"})
        denied = self.remote.get("/api/web/catalog", headers=self.headers("yabanci"))
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json()["detail"]["code"], "pilot_access_required")

    def test_admin_is_never_blocked_by_report_limit(self):
        self.production()
        period = C.month()

        def fill(user):
            tab = R.ITEMS["isi-kaybi"]["tab"]
            with S.connect() as c:
                for index in range(C.PLAN_DEFAULTS["free"]["limit"] + 3):
                    c.execute(
                        "INSERT INTO report_usage VALUES(?,?,?,?,?)",
                        (user, period, tab, f"{user}-{index}", f"{user}-rid-{index}"),
                    )

        fill("patron")
        fill("member")
        with S.connect() as c:
            self.assertIsNone(C.reserve(c, "isi-kaybi", {"proje": "p", "inputs": {}}, "patron-new"))
        error = self.as_user("member", self._reserve_error)
        self.assertEqual(error.status_code, 402)

    def _reserve_error(self):
        with S.connect() as c:
            try:
                C.reserve(c, "isi-kaybi", {"proje": "p", "inputs": {}}, "member-new")
            except HTTPException as exc:
                return exc
        self.fail("Kısıtsız ücretsiz kullanıcı rapor hakkını aşamamalıydı.")
    def test_admin_quota_and_rate_limit_are_unlimited(self):
        self.production()
        os.environ["HAREZMI_AI_MONTHLY_LIMIT"] = "1"
        self.as_user("patron", lambda: (Q.consume("ai"), Q.consume("ai")))
        self.as_user("member", lambda: Q.consume("ai"))
        with self.assertRaises(HTTPException) as quota_error:
            self.as_user("member", lambda: Q.consume("ai"))
        self.assertEqual(quota_error.exception.status_code, 429)
        os.environ.update({"HAREZMI_RATE_LIMIT": "1", "HAREZMI_RATE_LIMIT_PER_MINUTE": "1",
                           "HAREZMI_RATE_LIMIT_WINDOW_SECONDS": "60"})
        L.reset()
        for _ in range(3):
            allowed = self.remote.get("/api/web/privacy", headers=self.headers("patron"))
            self.assertEqual(allowed.status_code, 200, allowed.text[:200])
        L.reset()
        self.assertEqual(self.remote.get("/api/web/privacy", headers=self.headers("member")).status_code, 200)
        blocked = self.remote.get("/api/web/privacy", headers=self.headers("member"))
        self.assertEqual(blocked.status_code, 429, blocked.text[:200])

    def test_open_access_mode_lets_anyone_in(self):
        self.production(users="", admin="patron")
        denied = self.remote.get("/api/web/projects", headers=self.headers("yeni"))
        self.assertEqual(denied.status_code, 403)
        saved = self.remote.put("/api/web/admin/access", json={"mode": "open"},
                                headers=self.headers("patron"))
        self.assertEqual(saved.status_code, 200, saved.text[:300])
        self.assertEqual(saved.json()["access_mode"], "open")
        self.assertEqual(self.remote.get("/api/web/projects", headers=self.headers("yeni")).status_code, 200)
        overview = self.remote.get("/api/web/admin/overview", headers=self.headers("patron")).json()
        self.assertEqual(overview["access_mode"], "open")
        self.assertIn("access_mode_saved", [row["action"] for row in overview["audit"]])
        self.remote.put("/api/web/admin/access", json={"mode": "pilot"}, headers=self.headers("patron"))
        self.assertEqual(self.remote.get("/api/web/projects", headers=self.headers("yeni")).status_code, 403)
        bad = self.remote.put("/api/web/admin/access", json={"mode": "herkese"}, headers=self.headers("patron"))
        self.assertEqual(bad.status_code, 422)

    def test_suspension_blocks_api_but_keeps_account_visible(self):
        self.production()
        saved = self.remote.put("/api/web/admin/users/member/restriction",
                                json={"status": "suspended", "reason": "ödeme gecikmesi"},
                                headers=self.headers("patron"))
        self.assertEqual(saved.status_code, 200, saved.text[:300])
        blocked = self.remote.get("/api/web/projects", headers=self.headers("member"))
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.json()["detail"]["code"], "account_suspended")
        account = self.remote.get("/api/web/account", headers=self.headers("member"))
        self.assertEqual(account.status_code, 200, account.text[:300])
        self.assertEqual(account.json()["restriction"]["status"], "suspended")
        self.assertEqual(account.json()["restriction"]["reason"], "ödeme gecikmesi")
        self.assertEqual(self.remote.get("/api/web/projects", headers=self.headers("patron")).status_code, 200)
        cleared = self.remote.delete("/api/web/admin/users/member/restriction",
                                     headers=self.headers("patron"))
        self.assertEqual(cleared.status_code, 200)
        self.assertEqual(self.remote.get("/api/web/projects", headers=self.headers("member")).status_code, 200)
    def test_limited_restriction_blocks_new_reports_and_ai(self):
        self.production()
        self.assertEqual(
            self.remote.put("/api/web/admin/users/member/restriction",
                            json={"status": "limited", "reason": "kota"},
                            headers=self.headers("patron")).status_code,
            200,
        )

        def check():
            with S.connect() as c:
                status = C.status(c)
            self.assertEqual(status["limit_per_tab"], 0)
            self.assertEqual(status["restriction"]["status"], "limited")
            with S.connect() as c:
                try:
                    C.reserve(c, "isi-kaybi", {"proje": "p", "inputs": {}}, "limited-rid")
                except HTTPException as exc:
                    self.assertEqual(exc.status_code, 402)
                    self.assertEqual(exc.detail["code"], "account_limited")
                else:
                    self.fail("Kısıtlı kullanıcı yeni rapor oluşturamamalıydı.")
            with self.assertRaises(HTTPException) as ai_error:
                Q.consume("ai")
            self.assertEqual(ai_error.exception.status_code, 429)

        self.as_user("member", check)

    def test_admin_and_self_cannot_be_restricted(self):
        self.production(admin="patron,ikinci")
        own = self.remote.put("/api/web/admin/users/patron/restriction",
                              json={"status": "suspended"}, headers=self.headers("patron"))
        self.assertEqual(own.status_code, 422)
        other = self.remote.put("/api/web/admin/users/ikinci/restriction",
                                json={"status": "suspended"}, headers=self.headers("patron"))
        self.assertEqual(other.status_code, 422)
        invalid = self.remote.put("/api/web/admin/users/member/restriction",
                                  json={"status": "bozuk"}, headers=self.headers("patron"))
        self.assertEqual(invalid.status_code, 422)
        past = self.remote.put("/api/web/admin/users/member/restriction",
                               json={"status": "suspended", "until": "2000-01-01"},
                               headers=self.headers("patron"))
        self.assertEqual(past.status_code, 422)

    def _status(self):
        with S.connect() as c:
            return C.status(c)

    def test_plan_edits_apply_immediately(self):
        self.production()
        headers = self.headers("patron")
        saved = self.remote.put("/api/web/admin/plans", json={"plans": [
            {"key": "free", "label": "Halka açık", "price": 0, "limit": 7},
            {"key": "starter", "label": "Destekçi", "price": 49, "limit": 30},
        ]}, headers=headers)
        self.assertEqual(saved.status_code, 200, saved.text[:300])
        plans = saved.json()["plans"]
        self.assertEqual(plans["free"], {"label": "Halka açık", "price": 0, "limit": 7})
        self.assertEqual(plans["starter"]["price"], 49)
        self.assertIn("professional", plans)
        public = self.remote.get("/api/web/plans", headers=self.headers("member"))
        self.assertEqual(public.status_code, 200)
        free = next(item for item in public.json()["plans"] if item["key"] == "free")
        self.assertEqual((free["label"], free["price_tl"], free["limit_per_tab"]), ("Halka açık", 0, 7))
        self.assertEqual(public.json()["access_mode"], "pilot")
        status = self.as_user("member", self._status)
        self.assertEqual(status["limit_per_tab"], 7)
        self.assertEqual(status["label"], "Halka açık")
        for bad in (
            {"plans": [{"key": "free", "label": "X", "price": 5, "limit": 1}]},
            {"plans": [{"key": "gold", "label": "X", "price": 10, "limit": 1}]},
            {"plans": [{"key": "starter", "label": "X", "price": -1, "limit": 1}]},
            {"plans": [{"key": "starter", "label": "X", "price": 10, "limit": -1}]},
            {"plans": []},
        ):
            self.assertEqual(self.remote.put("/api/web/admin/plans", json=bad, headers=headers).status_code, 422, bad)
        removed = self.remote.put("/api/web/admin/plans", json={"plans": [
            {"key": "starter", "label": "Destekçi", "price": 49, "limit": 30},
        ]}, headers=headers)
        self.assertEqual(removed.status_code, 200)
        self.assertIn("free", removed.json()["plans"])

    def test_new_endpoints_require_admin(self):
        self.production()
        member = self.headers("member")
        self.assertEqual(self.remote.put("/api/web/admin/access", json={"mode": "open"}, headers=member).status_code, 403)
        self.assertEqual(self.remote.put("/api/web/admin/plans", json={"plans": []}, headers=member).status_code, 403)
        self.assertEqual(
            self.remote.put("/api/web/admin/users/member/restriction",
                            json={"status": "suspended"}, headers=member).status_code,
            403,
        )
        self.assertEqual(self.remote.delete("/api/web/admin/users/member/restriction", headers=member).status_code, 403)

    def test_public_plans_visible_without_approval(self):
        self.production(users="", admin="patron")
        pricing = self.remote.get("/api/web/plans", headers=self.headers("onaysiz"))
        self.assertEqual(pricing.status_code, 200, pricing.text[:300])
        keys = {item["key"] for item in pricing.json()["plans"]}
        self.assertIn("free", keys)
        self.remote.put("/api/web/admin/users/onaysiz/restriction",
                        json={"status": "suspended"}, headers=self.headers("patron"))
        still_visible = self.remote.get("/api/web/plans", headers=self.headers("onaysiz"))
        self.assertEqual(still_visible.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
