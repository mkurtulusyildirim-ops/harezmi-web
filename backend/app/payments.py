"""İmzalı ödeme sağlayıcı webhook'u.

Sağlayıcıya özgü imza biçimi değişebilir. Bu uç, sağlayıcı adaptörünün
ürettiği ortak olayı kabul eder::

    POST /api/web/payments/webhook
    X-Harezmi-Payment-Timestamp: <unix saniye>
    X-Harezmi-Payment-Signature: sha256=<hmac_sha256(secret, timestamp + "." + raw_body)>

Tutar ve plan doğrulaması ``commercial.activate_verified_payment`` içinde
yeniden yapılır. Aynı ``event_id`` ikinci kez abonelik/Kota üretmez.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from . import commercial as C, storage

router = APIRouter(prefix="/api/web/payments", tags=["payments"])
TOLERANCE = 300
EVENT_TYPES = {"subscription.paid", "subscription.renewed", "payment.succeeded"}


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
    digest = hmac.new(
        secret_value.encode("utf-8"),
        timestamp.encode("ascii") + b"." + body,
        hashlib.sha256,
    ).hexdigest()
    return f"sha256={digest}"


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
        "signature": "HMAC-SHA256(timestamp + '.' + raw_body)",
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
    timestamp = (request.headers.get("X-Harezmi-Payment-Timestamp") or "").strip()
    signature = (request.headers.get("X-Harezmi-Payment-Signature") or "").strip()
    if not timestamp or not signature:
        raise HTTPException(401, "Ödeme imzası ve zaman damgası zorunludur.")
    try:
        event_time = int(timestamp)
    except ValueError as exc:
        raise HTTPException(401, "Ödeme zaman damgası geçersiz.") from exc
    if abs(time.time() - event_time) > _tolerance():
        raise HTTPException(401, "Ödeme olayı zaman aşımına uğradı; yeniden gönderin.")
    expected = _signature(secret_value, timestamp, body)
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(401, "Ödeme imzası doğrulanamadı.")
    try:
        payload = json.loads(body.decode("utf-8"))
        event = PaymentEvent.model_validate(payload)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(422, f"Ödeme olayı okunamadı: {exc}") from exc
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
        "provider": event.provider,
        "idempotent": True,
    }
