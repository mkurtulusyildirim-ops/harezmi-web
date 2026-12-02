"""İmzalı ödeme sağlayıcı webhook'u.

Sağlayıcıya özgü imza ve gövde biçimi ``payment_adapters`` içinde çözülür.
Adaptör katmanı ham olayı ortak biçime çevirir::

    POST /api/web/payments/webhook
    X-Harezmi-Payment-Provider: generic | stripe   (isteğe bağlı; yoksa tanınır)

    # generic (varsayılan):
    X-Harezmi-Payment-Timestamp: <unix saniye>
    X-Harezmi-Payment-Signature: sha256=<hmac_sha256(secret, timestamp + "." + raw_body)>

    # stripe:
    Stripe-Signature: t=<unix>,v1=<hmac_sha256(secret, "<t>." + raw_body)>

Tutar ve plan doğrulaması ``commercial.activate_verified_payment`` içinde
yeniden yapılır. Aynı ``event_id`` ikinci kez abonelik/kota üretmez; bu yüzden
sağlayıcı yeniden gönderimleri (retry) güvenlidir.
"""
from __future__ import annotations

import json
import os

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from . import commercial as C, payment_adapters as A, storage

router = APIRouter(prefix="/api/web/payments", tags=["payments"])
TOLERANCE = 300
EVENT_TYPES = set(A.OLAY_TIPLERI)


class PaymentEvent(BaseModel):
    event_id: str = Field(min_length=8, max_length=200)
    event_type: str = Field(default="subscription.paid", max_length=80)
    user_id: str = Field(min_length=1, max_length=200)
    plan: str = Field(min_length=1, max_length=40)
    expires: str = Field(min_length=10, max_length=60)
    amount_kurus: int = Field(gt=0, le=100_000_000)
    currency: str = Field(default="TRY", min_length=3, max_length=3)
    provider: str | None = Field(default=None, max_length=80)


def secret() -> str:
    value = (os.getenv("HAREZMI_PAYMENT_SECRET") or "").strip()
    if len(value) < 32 or value.startswith("REPLACE_"):
        return ""
    return value


def enabled() -> bool:
    return bool(secret())


def _signature(secret_value: str, timestamp: str, body: bytes) -> str:
    """Geriye dönük yardımcı: generic imza biçimini üretir."""
    return A.genel_imza(secret_value, timestamp, body)


def _tolerance() -> int:
    try:
        return max(30, min(3600, int(os.getenv("HAREZMI_PAYMENT_TOLERANCE_SECONDS", str(TOLERANCE)))))
    except (TypeError, ValueError):
        return TOLERANCE


@router.get("/status")
def payment_status():
    return {
        "enabled": enabled(),
        "webhook": "/api/web/payments/webhook",
        "signature": "HMAC-SHA256(timestamp + '.' + raw_body) veya Stripe-Signature (t/v1)",
        "provider_header": A.SAGLAYICI_BASLIGI,
        "providers": A.katalog(),
        "default_provider": A.VARSAYILAN_SAGLAYICI,
        "tolerance_seconds": _tolerance(),
        "plans": {key: {"label": value["label"], "price_tl": value["price"], "limit_per_tab": value["limit"]}
                  for key, value in C.plan_catalog().items()},
        "note": "Webhook yalnızca HAREZMI_PAYMENT_SECRET tanımlıysa açılır; sağlayıcı adaptörü imzayı bu biçimde üretmelidir.",
    }


@router.post("/webhook")
async def payment_webhook(request: Request):
    secret_value = secret()
    if not secret_value:
        raise HTTPException(503, "Ödeme webhook'u yapılandırılmadı (HAREZMI_PAYMENT_SECRET).")
    body = await request.body()
    if len(body) > 64 * 1024:
        raise HTTPException(413, "Ödeme olayı en fazla 64 KB olabilir.")
    try:
        saglayici = A.secim(request.headers)
    except A.AdaptorHatasi as exc:
        raise HTTPException(422, str(exc)) from exc
    gecerli, mesaj = saglayici.imza_dogrula(secret_value, request.headers, body)
    if not gecerli:
        raise HTTPException(401, mesaj)
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(422, f"Ödeme olayı okunamadı: {exc}") from exc
    try:
        event = PaymentEvent.model_validate(A.olay_uret(saglayici, payload))
    except A.AdaptorHatasi as exc:
        raise HTTPException(422, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, f"Ödeme olayı doğrulanamadı: {exc}") from exc
    if event.event_type not in EVENT_TYPES:
        raise HTTPException(422, "Desteklenmeyen ödeme olayı.")
    if event.currency.upper() != "TRY":
        raise HTTPException(422, "Yalnızca TRY ödemeleri kabul edilir.")
    try:
        with storage.connect() as conn:
            C.activate_verified_payment(
                conn,
                event.event_id,
                event.user_id,
                event.plan.strip().lower(),
                event.expires,
                event.amount_kurus,
            )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {
        "status": "ok",
        "event_id": event.event_id,
        "user_id": event.user_id,
        "plan": event.plan.strip().lower(),
        "provider": event.provider or saglayici.anahtar,
        "idempotent": True,
    }
