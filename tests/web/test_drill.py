"""Üretim erişim tatbikatı (``python -m backend.app.drill``).

Kurallar:
- Tatbikat gerçek bir uvicorn süreci başlatır ve kimlik kapısını üretim modunda sınar.
- Gateway sırrı, oturum başlığı ve pilot onayı yoksa istek reddedilir (fail-closed).
- Yönetici kimliği geçer; pilot kimliği yönetici ucunda 403 alır.
- İmzasız/sahte imzalı ödeme webhook'u 401, geçerli imza 422 (hak vermez).
- Dış modda (``--base-url``) sır eksikse ağa çıkmadan hata verilir.
"""
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import drill as D

SECRET = "0123456789abcdef" * 4


class DrillSpawned(unittest.TestCase):
    """Tek bir sunucu örneği üzerinde tüm kapılar sınanır."""

    @classmethod
    def setUpClass(cls):
        cls.report = D.run(startup_timeout=120)

    @staticmethod
    def check(report, ident):
        rows = [row for row in report["checks"] if row["id"] == ident]
        assert len(rows) == 1, f"{ident} için tek kayıt beklenirdi: {rows}"
        return rows[0]

    def test_report_shape(self):
        self.assertEqual(self.report["status"], "ok", self.report)
        self.assertEqual(self.report["counts"]["error"], 0)
        self.assertEqual(self.report["mode"], "spawned")
        self.assertTrue(self.report["base_url"].startswith("http://127.0.0.1:"))
        self.assertGreaterEqual(len(self.report["checks"]), 15)

    def test_gateway_and_session_fail_closed(self):
        for ident in ("gateway_required", "gateway_wrong_secret", "session_required",
                      "static_fail_closed"):
            self.assertEqual(self.check(self.report, ident)["status"], "ok", ident)
        self.assertIn("401", self.check(self.report, "gateway_required")["message"])

    def test_pilot_and_admin_boundaries(self):
        self.assertEqual(self.check(self.report, "pilot_blocked")["status"], "ok")
        self.assertIn("pilot_access_required", self.check(self.report, "pilot_blocked")["message"])
        self.assertEqual(self.check(self.report, "plans_public_read")["status"], "ok")
        self.assertEqual(self.check(self.report, "pilot_allowed")["status"], "ok")
        self.assertEqual(self.check(self.report, "admin_blocked")["status"], "ok")
        self.assertEqual(self.check(self.report, "admin_allowed")["status"], "ok")

    def test_security_headers_and_rate_limit(self):
        self.assertEqual(self.check(self.report, "security_headers")["status"], "ok")
        self.assertEqual(self.check(self.report, "admin_headers_no_store")["status"], "ok")
        self.assertEqual(self.check(self.report, "rate_limit_headers")["status"], "ok")

    def test_webhooks_require_valid_signature(self):
        self.assertEqual(self.check(self.report, "webhook_unsigned")["status"], "ok")
        self.assertEqual(self.check(self.report, "webhook_bad_signature")["status"], "ok")
        signed = self.check(self.report, "webhook_signature_verified")
        self.assertEqual(signed["status"], "ok")
        self.assertIn("422", signed["message"])


class DrillExternal(unittest.TestCase):
    def test_external_mode_requires_gateway_secret(self):
        settings = {"gateway": "", "payment": "", "admin": "a-admin", "pilot": "a-pilot"}
        report = D.run(base_url="http://127.0.0.1:9", settings=settings)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["mode"], "external")
        self.assertIn("HAREZMI_GATEWAY_SECRET", report["checks"][0]["message"])

    def test_unreachable_server_is_reported(self):
        settings = {"gateway": SECRET, "payment": SECRET, "admin": "a-admin", "pilot": "a-pilot"}
        report = D.run(base_url="http://127.0.0.1:1", settings=settings)
        self.assertEqual(report["status"], "error")
        self.assertIn("yanıt vermiyor", report["checks"][0]["message"])

    def test_cli_prints_json_and_exits_nonzero(self):
        env = {"HAREZMI_GATEWAY_SECRET": SECRET, "MEK_ADMIN_USERS": "a-admin",
               "MEK_PILOT_USERS": "a-pilot"}
        buffer = io.StringIO()
        with patch.dict(os.environ, env, clear=False), redirect_stdout(buffer):
            self.assertEqual(D.main(["--json", "--base-url", "http://127.0.0.1:1"]), 1)
        report = json.loads(buffer.getvalue())
        self.assertEqual(report["status"], "error")
        self.assertIn("checks", report)


if __name__ == "__main__":
    unittest.main()
