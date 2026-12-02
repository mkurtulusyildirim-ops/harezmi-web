"""Ödeme adaptörleri: sağlayıcı seçimi, imza doğrulama ve olay dönüşümü.

Adaptör katmanı, sağlayıcıdan bağımsız webhook sözleşmesini korur:
``payment_adapters.secim`` doğru adaptörü seçer, ``imza_dogrula`` sağlayıcının
kendi şemasını uygular ve ``olay_uret`` ham gövdeyi ``PaymentEvent`` alanlarına
çevirir. Uçtan uca testler gerçek webhook ucunu (geçici veritabanıyla) sürer.
"""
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

from fastapi.testclient import TestClient

from backend.app import commercial as C, payment_adapters as A, storage as S
from backend.app.main import app

SECRET = "p" * 40


def _gelecek(gun: int = 30) -> str:
    return (datetime.datetime.now(datetime.timezone.utc)
            + datetime.timedelta(days=gun)).isoformat()


def _genel_basliklar(body: bytes, secret: str = SECRET, stamp: int | None = None) -> dict:
    zaman = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp())
                if stamp is None else stamp)
    return {
        "X-Harezmi-Payment-Timestamp": zaman,
        "X-Harezmi-Payment-Signature": A.genel_imza(secret, zaman, body),
    }


def _stripe_basliklar(body: bytes, secret: str = SECRET, stamp: int | None = None) -> dict:
    zaman = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp())
                if stamp is None else stamp)
    imza = hmac.new(secret.encode(), f"{zaman}.".encode() + body, hashlib.sha256).hexdigest()
    return {"Stripe-Signature": f"t={zaman},v1={imza}"}


def _stripe_olay(event_id: str = "evt_stripe_0001", tip: str = "checkout.session.completed") -> dict:
    return {
        "id": event_id,
        "type": tip,
        "data": {
            "object": {
                "client_reference_id": "stripe-user",
                "metadata": {"plan": "starter", "expires": _gelecek()},
                "amount_total": 9900,
                "currency": "try",
            }
        },
    }


class AdaptorSecimTestleri(unittest.TestCase):
    def test_varsayilan_genel_adaptor(self):
        self.assertEqual(A.secim({"Content-Type": "application/json"}).anahtar, "generic")

    def test_stripe_basligi_otomatik_taninir(self):
        self.assertEqual(A.secim({"Stripe-Signature": "t=1,v1=x"}).anahtar, "stripe")

    def test_acik_baslik_otomatik_tanimayi_ezer(self):
        saglayici = A.secim({"X-Harezmi-Payment-Provider": "GENERIC",
                             "Stripe-Signature": "t=1,v1=x"})
        self.assertEqual(saglayici.anahtar, "generic")

    def test_bilinmeyen_saglayici_reddedilir(self):
        with self.assertRaises(A.AdaptorHatasi):
            A.secim({"X-Harezmi-Payment-Provider": "paypal"})

    def test_katalog_saglayicilari_listeler(self):
        katalog = A.katalog()
        self.assertIn("generic", katalog)
        self.assertIn("stripe", katalog)
        self.assertEqual(katalog["stripe"]["signature_header"], "Stripe-Signature")


class GenelImzaTestleri(unittest.TestCase):
    def setUp(self):
        self.body = json.dumps({"event_id": "evt-generic-01"}).encode()

    def test_gecerli_imza_kabul_edilir(self):
        gecerli, mesaj = A.SAGLAYICILAR["generic"].imza_dogrula(
            SECRET, _genel_basliklar(self.body), self.body)
        self.assertTrue(gecerli, mesaj)

    def test_zaman_asimi_reddedilir(self):
        eski = int(datetime.datetime.now(datetime.timezone.utc).timestamp()) - 4000
        gecerli, mesaj = A.SAGLAYICILAR["generic"].imza_dogrula(
            SECRET, _genel_basliklar(self.body, stamp=eski), self.body)
        self.assertFalse(gecerli)
        self.assertIn("zaman aşımı", mesaj)

    def test_govde_degisirse_imza_tutmaz(self):
        basliklar = _genel_basliklar(self.body)
        gecerli, _ = A.SAGLAYICILAR["generic"].imza_dogrula(
            SECRET, basliklar, self.body + b" ")
        self.assertFalse(gecerli)

    def test_eksik_alan_adaptor_hatasi(self):
        with self.assertRaises(A.AdaptorHatasi):
            A.olay_uret(A.SAGLAYICILAR["generic"], {"event_id": "evt-generic-02"})


class StripeAdaptorTestleri(unittest.TestCase):
    def setUp(self):
        self.body = json.dumps(_stripe_olay()).encode()
        self.saglayici = A.SAGLAYICILAR["stripe"]

    def test_gecerli_imza_kabul_edilir(self):
        gecerli, mesaj = self.saglayici.imza_dogrula(
            SECRET, _stripe_basliklar(self.body), self.body)
        self.assertTrue(gecerli, mesaj)

    def test_coklu_v1_icinden_gecerli_imza_bulunur(self):
        basliklar = _stripe_basliklar(self.body)
        # Aynı imza başlığında eski/geçersiz bir v1 de bulunabilir; geçerli
        # olanlardan biri eşleşirse istek kabul edilmelidir.
        basliklar["Stripe-Signature"] += f",v1={'0' * 64}"
        gecerli, mesaj = self.saglayici.imza_dogrula(SECRET, basliklar, self.body)
        self.assertTrue(gecerli, mesaj)

    def test_yanlis_imza_ve_zaman_asimi_reddedilir(self):
        yanlis = self.saglayici.imza_dogrula(
            "x" * 40, _stripe_basliklar(self.body), self.body)
        eski = int(datetime.datetime.now(datetime.timezone.utc).timestamp()) - 4000
        gecmis = self.saglayici.imza_dogrula(
            SECRET, _stripe_basliklar(self.body, stamp=eski), self.body)
        self.assertFalse(yanlis[0])
        self.assertFalse(gecmis[0])
        self.assertIn("zaman aşımı", gecmis[1])

    def test_t_ve_v1_eksikse_reddedilir(self):
        gecerli, mesaj = self.saglayici.imza_dogrula(
            SECRET, {"Stripe-Signature": "t=12345"}, self.body)
        self.assertFalse(gecerli)
        self.assertIn("t/v1", mesaj)

    def test_olay_ortak_bicime_cevrilir(self):
        olay = A.olay_uret(self.saglayici, _stripe_olay())
        self.assertEqual(olay["event_type"], "subscription.paid")
        self.assertEqual(olay["user_id"], "stripe-user")
        self.assertEqual(olay["plan"], "starter")
        self.assertEqual(olay["amount_kurus"], 9900)
        self.assertEqual(olay["currency"], "TRY")
        self.assertEqual(olay["provider"], "stripe")

    def test_fatura_olayi_yenileme_sayilir(self):
        olay = A.olay_uret(self.saglayici, _stripe_olay("evt_stripe_inv", "invoice.paid"))
        self.assertEqual(olay["event_type"], "subscription.renewed")

    def test_desteklenmeyen_olay_ve_eksik_metadata_reddedilir(self):
        with self.assertRaises(A.AdaptorHatasi):
            A.olay_uret(self.saglayici, _stripe_olay(tip="customer.created"))
        eksik = _stripe_olay()
        eksik["data"]["object"]["metadata"] = {}
        with self.assertRaises(A.AdaptorHatasi):
            A.olay_uret(self.saglayici, eksik)


class WebhookUctanUcaTestleri(unittest.TestCase):
    """Gerçek uç: adaptör -> imza -> ortak olay -> abonelik aktivasyonu."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_db = S.DB
        S.DB = Path(self.tmp.name) / "payments.sqlite3"
        S.init()
        self.token = C.USER.set("adapter-user")
        self.client = TestClient(app)

    def tearDown(self):
        C.USER.reset(self.token)
        S.DB = self.old_db
        self.tmp.cleanup()

    def _post(self, body: bytes, headers: dict):
        with patch.dict(os.environ, {"HAREZMI_PAYMENT_SECRET": SECRET,
                                     "HAREZMI_RATE_LIMIT": "0"}):
            return self.client.post("/api/web/payments/webhook", content=body, headers=headers)

    def test_stripe_webhook_abonelik_acar(self):
        body = json.dumps(_stripe_olay()).encode()
        yanit = self._post(body, _stripe_basliklar(body))
        self.assertEqual(yanit.status_code, 200, yanit.text[:300])
        govde = yanit.json()
        self.assertEqual(govde["provider"], "stripe")
        self.assertEqual(govde["plan"], "starter")
        with S.connect() as conn:
            satir = conn.execute(
                "SELECT plan,price_kurus FROM subscriptions WHERE user_id='stripe-user'").fetchone()
            self.assertEqual(tuple(satir), ("starter", 9900))
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM payment_events WHERE event_id='evt_stripe_0001'").fetchone()[0], 1)

    def test_stripe_imzasiz_istek_401(self):
        body = json.dumps(_stripe_olay()).encode()
        yanit = self._post(body, {"Content-Type": "application/json"})
        self.assertEqual(yanit.status_code, 401, yanit.text[:300])

    def test_bilinmeyen_saglayici_422(self):
        body = json.dumps(_stripe_olay()).encode()
        basliklar = {**_stripe_basliklar(body), "X-Harezmi-Payment-Provider": "paypal"}
        yanit = self._post(body, basliklar)
        self.assertEqual(yanit.status_code, 422, yanit.text[:300])
        self.assertIn("paypal", yanit.text)

    def test_genel_adaptor_degismedi(self):
        olay = {
            "event_id": "evt-generic-0001",
            "event_type": "subscription.paid",
            "user_id": "adapter-user",
            "plan": "professional",
            "expires": _gelecek(),
            "amount_kurus": 19900,
            "currency": "TRY",
        }
        body = json.dumps(olay).encode()
        yanit = self._post(body, _genel_basliklar(body))
        self.assertEqual(yanit.status_code, 200, yanit.text[:300])
        self.assertEqual(yanit.json()["provider"], "generic")

    def test_status_ucu_adaptorleri_listeler(self):
        with patch.dict(os.environ, {"HAREZMI_PAYMENT_SECRET": SECRET}):
            govde = self.client.get("/api/web/payments/status").json()
        self.assertTrue(govde["enabled"])
        self.assertEqual(govde["provider_header"], A.SAGLAYICI_BASLIGI)
        self.assertIn("stripe", govde["providers"])
        self.assertIn("Stripe-Signature", govde["signature"])
