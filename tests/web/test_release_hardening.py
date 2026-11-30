"""Yayın sertleştirme testleri: başlıklar, hız sınırı, kota, yedek, ödeme, KVKK."""
import datetime
import hashlib
import hmac
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app import commercial as C, quota as Q, storage as S, upload_guard as UG, limiter


class ReleaseHardening(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_db = S.DB
        S.DB = Path(self.tmp.name) / "hardening.sqlite3"
        S.init()
        self.token = C.USER.set("hardening-user")
        limiter.reset()

    def tearDown(self):
        C.USER.reset(self.token)
        S.DB = self.old_db
        limiter.reset()
        self.tmp.cleanup()

    def test_security_headers_and_hsts(self):
        with patch.dict(os.environ, {"HAREZMI_MODE": "production", "HAREZMI_RATE_LIMIT": "0"}):
            response = TestClient(app).get("/api/health", headers={"X-Forwarded-Proto": "https"})
        self.assertEqual(response.status_code, 200, response.text[:300])
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")
        self.assertIn("default-src 'self'", response.headers["content-security-policy"])
        self.assertEqual(response.headers["strict-transport-security"], "max-age=31536000; includeSubDomains")
        self.assertTrue(response.headers["x-request-id"])

    def test_unhandled_error_keeps_security_headers_and_hides_details(self):
        with patch.object(S, "list_projects", side_effect=RuntimeError("gizli ayrıntı")), \
                patch("backend.app.observability._ACCESS.exception"):
            response = TestClient(app, raise_server_exceptions=False).get("/api/web/projects")
        self.assertEqual(response.status_code, 500, response.text[:300])
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertIn("default-src 'self'", response.headers["content-security-policy"])
        self.assertTrue(response.headers["x-request-id"])
        self.assertNotIn("gizli ayrıntı", response.text)
        self.assertEqual(response.json()["status"], "error")

    def test_rate_limit_does_not_trust_spoofed_user_header(self):
        env = {
            "HAREZMI_MODE": "local",
            "HAREZMI_RATE_LIMIT": "1",
            "HAREZMI_RATE_LIMIT_PER_MINUTE": "1",
            "HAREZMI_RATE_LIMIT_WINDOW_SECONDS": "60",
        }
        with patch.dict(os.environ, env):
            client = TestClient(app)
            self.assertEqual(client.get("/api/web/privacy", headers={"X-Harezmi-User": "a"}).status_code, 200)
            blocked = client.get("/api/web/privacy", headers={"X-Harezmi-User": "b"})
        self.assertEqual(blocked.status_code, 429, blocked.text[:300])

    def test_rate_limit_is_per_verified_user_behind_gateway(self):
        env = {
            "HAREZMI_MODE": "production",
            "HAREZMI_GATEWAY_SECRET": "g" * 40,
            "MEK_PILOT_USERS": "rate-a,rate-b",
            "HAREZMI_RATE_LIMIT": "1",
            "HAREZMI_RATE_LIMIT_PER_MINUTE": "1",
            "HAREZMI_RATE_LIMIT_WINDOW_SECONDS": "60",
        }
        gateway = {"X-Harezmi-Gateway": "g" * 40}
        with patch.dict(os.environ, env):
            client = TestClient(app)
            first = client.get("/api/web/privacy", headers={**gateway, "X-Harezmi-User": "rate-a"})
            second = client.get("/api/web/privacy", headers={**gateway, "X-Harezmi-User": "rate-b"})
            blocked = client.get("/api/web/privacy", headers={**gateway, "X-Harezmi-User": "rate-a"})
            unknown = client.get("/api/web/privacy", headers={**gateway, "X-Harezmi-User": "rate-x"})
        self.assertEqual(first.status_code, 200, first.text[:300])
        self.assertEqual(second.status_code, 200, second.text[:300])
        self.assertEqual(blocked.status_code, 429, blocked.text[:300])
        self.assertEqual(unknown.status_code, 403, unknown.text[:300])

    def test_rate_limit_returns_429_with_retry_after(self):
        env = {
            "HAREZMI_MODE": "local",
            "HAREZMI_RATE_LIMIT": "1",
            "HAREZMI_RATE_LIMIT_PER_MINUTE": "2",
            "HAREZMI_RATE_LIMIT_WINDOW_SECONDS": "60",
        }
        with patch.dict(os.environ, env):
            client = TestClient(app)
            self.assertEqual(client.get("/api/web/privacy").status_code, 200)
            self.assertEqual(client.get("/api/web/privacy").status_code, 200)
            blocked = client.get("/api/web/privacy")
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.json()["code"], "rate_limited")
        self.assertGreaterEqual(int(blocked.headers["retry-after"]), 1)
        self.assertEqual(blocked.headers["x-content-type-options"], "nosniff")

    def test_upload_guard_rejects_mismatched_magic_bytes(self):
        self.assertEqual(UG.validate("plan.pdf", b"%PDF-1.7\n...", {"pdf"}), "pdf")
        self.assertEqual(UG.validate("model.ifc", b"ISO-10303-21;\nHEADER;", {"ifc"}), "ifc")
        self.assertEqual(UG.validate("data.json", b'{"a": 1}', {"json"}), "json")
        for name, content in (
            ("plan.exe", b"MZ"),
            ("plan.pdf", b"not a pdf"),
            ("photo.png", b"\xff\xd8\xff\xe0"),
            ("empty.csv", b""),
        ):
            with self.assertRaises(UG.UploadRejected, msg=name):
                UG.validate(name, content, {"pdf", "png", "csv"})

    def test_monthly_ai_quota_is_enforced(self):
        with patch.dict(os.environ, {"HAREZMI_MODE": "production", "HAREZMI_AI_MONTHLY_LIMIT": "2"}):
            Q.consume("ai")
            Q.consume("ai")
            with self.assertRaises(HTTPException) as caught:
                Q.consume("ai")
            status = Q.status()
        self.assertEqual(caught.exception.status_code, 429)
        self.assertEqual(status["used"]["ai"], 2)
        self.assertEqual(status["remaining"]["ai"], 0)

    def test_backup_is_created_checksummed_and_verifiable(self):
        backup_dir = Path(self.tmp.name) / "backups"
        offsite_dir = Path(self.tmp.name) / "offsite"
        with patch.dict(os.environ, {
            "HAREZMI_BACKUP_DIR": str(backup_dir),
            "HAREZMI_BACKUP_OFFSITE_DIR": str(offsite_dir),
            "HAREZMI_BACKUP_KEEP_DAYS": "30",
        }):
            self.assertEqual(S.verify_backups()["status"], "warning")
            created = S.create_backup("test")
            self.assertEqual(created["status"], "ok")
            self.assertTrue(Path(created["path"]).is_file())
            self.assertTrue(Path(created["path"] + ".sha256").is_file())
            self.assertTrue((offsite_dir / created["file"]).is_file())
            checked = S.verify_backup(created["path"])
            self.assertEqual(checked["status"], "ok", checked)
            self.assertTrue(checked["checksum_match"])
            self.assertEqual(checked["integrity"], "ok")
            self.assertEqual(S.backup_status()["count"], 1)
            self.assertEqual(S.backup_health()["status"], "ok")
            # Boş/yarım offsite dosyası, sidecar doğru olsa bile hazır sayılmaz.
            (offsite_dir / created["file"]).write_bytes(b"")
            empty_offsite = S.backup_health()
            self.assertTrue(empty_offsite["valid"])
            self.assertFalse(empty_offsite["offsite_ok"])
            self.assertEqual(empty_offsite["status"], "warning")
            # Offsite hedefi tanımlıyken kopya kaybolursa /readyz sessizce
            # "ok" dememeli; eksik offsite kopyası degraded sayılır.
            (offsite_dir / created["file"]).unlink()
            degraded = S.backup_health()
            self.assertEqual(degraded["status"], "warning")
            self.assertTrue(degraded["offsite_configured"])
            self.assertFalse(degraded["offsite_ok"])

    def test_offsite_copy_fails_closed_on_checksum_mismatch(self):
        backup_dir = Path(self.tmp.name) / "backups"
        offsite_dir = Path(self.tmp.name) / "offsite"
        with patch.dict(os.environ, {
            "HAREZMI_BACKUP_DIR": str(backup_dir),
            "HAREZMI_BACKUP_OFFSITE_DIR": str(offsite_dir),
        }):
            created = S.create_backup("checksum")
            local = Path(created["path"])
            # Sidecar doğru kalırken yerel dosya bozulursa kopya sessizce
            # "başarılı" sayılmamalı; offsite hedefte yeniden hash doğrulanır.
            local.write_bytes(b"bozulmus yedek")
            copied = S._copy_offsite(local)
            preserved = offsite_dir / created["file"]
            self.assertEqual(hashlib.sha256(preserved.read_bytes()).hexdigest(), created["sha256"])
            self.assertEqual(list(offsite_dir.glob("*.tmp")), [])
        self.assertFalse(copied["ok"], copied)
        self.assertIn("checksum", copied["error"].lower())
        # Offsite hedefi yerel dizinle aynıysa kopya "başarılı" görünmemeli.
        with patch.dict(os.environ, {
            "HAREZMI_BACKUP_DIR": str(backup_dir),
            "HAREZMI_BACKUP_OFFSITE_DIR": str(backup_dir),
        }):
            same = S.create_backup("same-dir")
            status = S.backup_status()
            health = S.backup_health()
        self.assertFalse(same["offsite"]["ok"])
        self.assertIn("aynı", same["offsite"]["error"])
        self.assertFalse(status["backups"][0]["offsite"])
        self.assertEqual(health["status"], "warning")

    def test_old_backups_are_pruned_locally_and_offsite(self):
        backup_dir = Path(self.tmp.name) / "backups"
        offsite_dir = Path(self.tmp.name) / "offsite"
        old_name = "web_projects-2000-01-01.sqlite3"
        with patch.dict(os.environ, {
            "HAREZMI_BACKUP_DIR": str(backup_dir),
            "HAREZMI_BACKUP_OFFSITE_DIR": str(offsite_dir),
            "HAREZMI_BACKUP_KEEP_DAYS": "30",
        }):
            S.create_backup("current")
            for directory in (backup_dir, offsite_dir):
                (directory / old_name).write_bytes(b"eski")
                (directory / (old_name + ".sha256")).write_text("0" * 64 + "  x\n", encoding="utf-8")
            created = S.create_backup("next")
            self.assertFalse((backup_dir / old_name).exists())
            self.assertFalse((offsite_dir / old_name).exists())
        self.assertIn(old_name, created["removed_old"])
        self.assertIn(old_name, created["removed_old_offsite"])

    def _payment(self, body):
        raw = json.dumps(body).encode("utf-8")
        timestamp = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp()))
        signature = "sha256=" + hmac.new(
            ("p" * 40).encode(), timestamp.encode() + b"." + raw, hashlib.sha256
        ).hexdigest()
        headers = {
            "Content-Type": "application/json",
            "X-Harezmi-Payment-Timestamp": timestamp,
            "X-Harezmi-Payment-Signature": signature,
        }
        return TestClient(app).post("/api/web/payments/webhook", content=raw, headers=headers)

    def test_signed_payment_webhook_is_idempotent(self):
        event = {
            "event_id": "evt-hardening-0001",
            "event_type": "subscription.paid",
            "user_id": "payer-user",
            "plan": "starter",
            "expires": (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=30)).isoformat(),
            "amount_kurus": 9900,
            "currency": "TRY",
        }
        with patch.dict(os.environ, {"HAREZMI_PAYMENT_SECRET": "p" * 40, "HAREZMI_RATE_LIMIT": "0"}):
            first = self._payment(event)
            second = self._payment(event)
            # Aynı olay kimliği eski/tutarsız bir gövdeyle yeniden gelse bile
            # ilk işlem korunmalı; sağlayıcı retry'ı 422 almamalı.
            stale = dict(event, expires="2000-01-01T00:00:00+00:00", amount_kurus=1)
            third = self._payment(stale)
        self.assertEqual(first.status_code, 200, first.text[:300])
        self.assertEqual(second.status_code, 200, second.text[:300])
        self.assertEqual(third.status_code, 200, third.text[:300])
        with S.connect() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM payment_events").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT count(*) FROM paid_members").fetchone()[0], 1)
            subscription = conn.execute("SELECT plan,price_kurus FROM subscriptions WHERE user_id='payer-user'").fetchone()
            self.assertEqual(tuple(subscription), ("starter", 9900))

    def test_payment_rejects_wrong_amount_and_bad_signature(self):
        event = {
            "event_id": "evt-hardening-0002",
            "event_type": "subscription.paid",
            "user_id": "payer-user",
            "plan": "starter",
            "expires": (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=30)).isoformat(),
            "amount_kurus": 100,
            "currency": "TRY",
        }
        with patch.dict(os.environ, {"HAREZMI_PAYMENT_SECRET": "p" * 40, "HAREZMI_RATE_LIMIT": "0"}):
            wrong_amount = self._payment(event)
            bad_signature = TestClient(app).post(
                "/api/web/payments/webhook",
                content=b"{}",
                headers={"X-Harezmi-Payment-Timestamp": "1", "X-Harezmi-Payment-Signature": "sha256=bad"},
            )
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("HAREZMI_PAYMENT_SECRET", None)
            disabled = TestClient(app).post("/api/web/payments/webhook", content=b"{}")
        self.assertEqual(wrong_amount.status_code, 422)
        self.assertEqual(bad_signature.status_code, 401)
        self.assertEqual(disabled.status_code, 503)
        with S.connect() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM payment_events").fetchone()[0], 0)

    def test_privacy_delete_removes_projects_but_keeps_payment_audit(self):
        project = S.create_project("KVKK test")
        with S.connect() as conn:
            conn.execute("INSERT INTO payment_events VALUES(?,?,?)", ("evt-legal-1", "hardening-user", S.now()))
        client = TestClient(app)
        env = {
            "HAREZMI_MODE": "production",
            "HAREZMI_GATEWAY_SECRET": "g" * 40,
            "MEK_PILOT_USERS": "hardening-user",
            "HAREZMI_RATE_LIMIT": "0",
        }
        headers = {"X-Harezmi-Gateway": "g" * 40, "X-Harezmi-User": "hardening-user"}
        with patch.dict(os.environ, env):
            self.assertEqual(client.delete("/api/web/account", headers=headers).status_code, 428)
            response = client.delete(
                "/api/web/account",
                headers={**headers, "X-Harezmi-Confirm": "DELETE-MY-DATA"},
            )
        self.assertEqual(response.status_code, 200, response.text[:300])
        self.assertGreaterEqual(response.json()["deleted_projects"], 1)
        with self.assertRaises(HTTPException) as caught:
            S.get_project(project["id"])
        self.assertEqual(caught.exception.status_code, 404)
        with S.connect() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM payment_events").fetchone()[0], 1)

    def test_privacy_quota_and_readiness_endpoints(self):
        client = TestClient(app)
        privacy = client.get("/api/web/privacy")
        self.assertEqual(privacy.status_code, 200)
        self.assertIn("delete_endpoint", privacy.json())
        self.assertEqual(client.get("/api/web/quota").status_code, 200)
        ready = client.get("/readyz")
        self.assertEqual(ready.status_code, 200, ready.text[:300])
        self.assertIn(ready.json()["status"], {"ok", "degraded"})
        self.assertEqual(ready.json()["database"], "ok")


if __name__ == "__main__":
    unittest.main()
