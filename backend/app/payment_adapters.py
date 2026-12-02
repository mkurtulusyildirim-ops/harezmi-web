"""Ödeme sağlayıcı adaptörleri.

Sağlayıcılar webhook gövdelerini ve imzalarını farklı biçimlerde üretir.
Bu modül, sağlayıcıya özgü ham olayı uygulamanın anladığı tek biçime çevirir
(``event_id``, ``event_type``, ``user_id``, ``plan``, ``expires``,
``amount_kurus``, ``currency``) ve imzayı sağlayıcının kendi şemasıyla
doğrular. Uygulamanın geri kalanı (``payments.PaymentEvent`` ve
``commercial.activate_verified_payment``) yalnızca bu ortak biçimi görür.

Sağlayıcı seçimi
----------------
1. ``X-Harezmi-Payment-Provider: stripe`` başlığı açıkça verilebilir.
2. Başlık yoksa ``Stripe-Signature`` varlığına göre otomatik tanınır.
3. Hiçbiri yoksa ``generic`` kullanılır (mevcut HMAC-SHA256 sözleşmesi).

Yeni sağlayıcı eklemek
----------------------
1. ``_<saglayici>_imza_dogrula`` ve ``_<saglayici>_olay`` fonksiyonlarını yazın.
   İmza fonksiyonu ``(secret, headers, body) -> (gecerli, mesaj)`` döndürür;
   olay fonksiyonu ortak alanları taşıyan bir ``dict`` döndürür veya
   ``AdaptorHatasi`` yükseltir.
2. ``SAGLAYICILAR`` sözlüğüne ``Saglayici(...)`` kaydı ekleyin.
3. ``tests/web/test_payment_adapters.py`` içine imza ve olay testlerini ekleyin.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

# Sağlayıcıdan bağımsız kabul edilen iç olay tipleri.
OLAY_TIPLERI = ("subscription.paid", "subscription.renewed", "payment.succeeded")
VARSAYILAN_SAGLAYICI = "generic"
SAGLAYICI_BASLIGI = "X-Harezmi-Payment-Provider"


class AdaptorHatasi(ValueError):
    """Sağlayıcı olayı beklenen biçimde değil veya zorunlu alan eksik."""


def _baslik(headers: Mapping[str, str], ad: str) -> str:
    """Başlığı büyük/küçük harf duyarsız okur (dict ve Starlette Headers uyumlu)."""
    if ad in headers:
        return str(headers[ad] or "")
    hedef = ad.lower()
    for anahtar, deger in headers.items():
        if str(anahtar).lower() == hedef:
            return str(deger or "")
    return ""


def _tolerans(env_adi: str, varsayilan: int) -> int:
    try:
        return max(30, min(3600, int(os.getenv(env_adi, str(varsayilan)))))
    except (TypeError, ValueError):
        return varsayilan


# --- generic: mevcut HMAC sözleşmesi ---------------------------------------

def genel_imza(secret: str, timestamp: str, body: bytes) -> str:
    """``sha256=HMAC(secret, timestamp + '.' + raw_body)`` üretir."""
    ozet = hmac.new(secret.encode("utf-8"), timestamp.encode("ascii") + b"." + body,
                    hashlib.sha256).hexdigest()
    return f"sha256={ozet}"


def _genel_imza_dogrula(secret: str, headers: Mapping[str, str], body: bytes):
    stamp = _baslik(headers, "X-Harezmi-Payment-Timestamp").strip()
    signature = _baslik(headers, "X-Harezmi-Payment-Signature").strip()
    if not stamp or not signature:
        return False, "Ödeme imzası ve zaman damgası zorunludur."
    try:
        olay_zamani = int(stamp)
    except ValueError:
        return False, "Ödeme zaman damgası geçersiz."
    if abs(time.time() - olay_zamani) > _tolerans("HAREZMI_PAYMENT_TOLERANCE_SECONDS", 300):
        return False, "Ödeme olayı zaman aşımına uğradı; yeniden gönderin."
    if not hmac.compare_digest(genel_imza(secret, stamp, body), signature):
        return False, "Ödeme imzası doğrulanamadı."
    return True, "ok"


def _genel_olay(payload: Mapping[str, Any]) -> dict[str, Any]:
    alanlar = dict(payload)
    eksik = [ad for ad in ("event_id", "user_id", "plan", "expires", "amount_kurus")
             if not alanlar.get(ad)]
    if eksik:
        raise AdaptorHatasi(f"Ödeme olayında zorunlu alan eksik: {', '.join(eksik)}.")
    return alanlar


# --- Stripe ----------------------------------------------------------------

# Stripe olay adı -> iç olay adı.
STRIPE_OLAYLARI = {
    "checkout.session.completed": "subscription.paid",
    "invoice.paid": "subscription.renewed",
    "invoice.payment_succeeded": "subscription.renewed",
    "payment_intent.succeeded": "payment.succeeded",
}


def stripe_imza_dogrula(secret: str, headers: Mapping[str, str], body: bytes):
    """``Stripe-Signature: t=<unix>,v1=<hmac>[,v1=...]`` biçimini doğrular.

    İmza metni ``f"{t}.{raw_body}"``; anahtar sağlayıcının webhook sırrıdır
    (``HAREZMI_PAYMENT_SECRET``). Zaman toleransı Stripe'ın önerdiği 300 sn'dir
    ve ``HAREZMI_PAYMENT_TOLERANCE_SECONDS`` ile daraltılabilir.
    """
    raw = _baslik(headers, "Stripe-Signature").strip()
    if not raw:
        return False, "Stripe-Signature başlığı zorunludur."
    parcalar: dict[str, list[str]] = {}
    for parca in raw.split(","):
        if "=" not in parca:
            continue
        anahtar, deger = parca.split("=", 1)
        parcalar.setdefault(anahtar.strip(), []).append(deger.strip())
    zaman = (parcalar.get("t") or [""])[0]
    imzalar = parcalar.get("v1") or []
    if not zaman or not imzalar:
        return False, "Stripe imza başlığı okunamadı (t/v1 eksik)."
    try:
        olay_zamani = int(zaman)
    except ValueError:
        return False, "Ödeme zaman damgası geçersiz."
    if abs(time.time() - olay_zamani) > _tolerans("HAREZMI_PAYMENT_TOLERANCE_SECONDS", 300):
        return False, "Ödeme olayı zaman aşımına uğradı; yeniden gönderin."
    beklenen = hmac.new(secret.encode("utf-8"), f"{zaman}.".encode("ascii") + body,
                        hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(beklenen, imza) for imza in imzalar):
        return False, "Ödeme imzası doğrulanamadı."
    return True, "ok"


def _stripe_olay(payload: Mapping[str, Any]) -> dict[str, Any]:
    tip = str(payload.get("type") or "").strip()
    ic_tip = STRIPE_OLAYLARI.get(tip)
    if not ic_tip:
        raise AdaptorHatasi(f"Desteklenmeyen Stripe olayı: {tip or '(boş)'}.")
    veri = payload.get("data") or {}
    nesne = veri.get("object") or {}
    if not isinstance(nesne, Mapping):
        raise AdaptorHatasi("Stripe olayında data.object nesne değil.")
    meta = nesne.get("metadata") or {}
    if not isinstance(meta, Mapping):
        meta = {}
    olay = {
        "event_id": payload.get("id"),
        "event_type": ic_tip,
        "user_id": nesne.get("client_reference_id") or meta.get("user_id") or meta.get("user"),
        "plan": meta.get("plan"),
        "expires": meta.get("expires") or meta.get("expires_at"),
        "amount_kurus": nesne.get("amount_total", nesne.get("amount_paid", nesne.get("amount"))),
        "currency": str(nesne.get("currency") or "try").upper(),
        "provider": "stripe",
    }
    eksik = [ad for ad in ("event_id", "user_id", "plan", "expires", "amount_kurus")
             if not olay.get(ad)]
    if eksik:
        raise AdaptorHatasi(
            "Stripe olayında zorunlu alan eksik: " + ", ".join(eksik)
            + " (metadata.plan, metadata.expires ve client_reference_id gönderilmeli).")
    return olay


@dataclass(frozen=True)
class Saglayici:
    anahtar: str
    etiket: str
    imza_basligi: str
    olay_tipleri: tuple[str, ...]
    imza_dogrula: Callable[[str, Mapping[str, str], bytes], tuple[bool, str]]
    olay_donustur: Callable[[Mapping[str, Any]], dict[str, Any]]


SAGLAYICILAR: dict[str, Saglayici] = {
    "generic": Saglayici(
        anahtar="generic",
        etiket="Genel HMAC-SHA256 (kendi adaptörünüz)",
        imza_basligi="X-Harezmi-Payment-Signature",
        olay_tipleri=tuple(OLAY_TIPLERI),
        imza_dogrula=_genel_imza_dogrula,
        olay_donustur=_genel_olay,
    ),
    "stripe": Saglayici(
        anahtar="stripe",
        etiket="Stripe (Stripe-Signature, t/v1)",
        imza_basligi="Stripe-Signature",
        olay_tipleri=tuple(sorted(STRIPE_OLAYLARI)),
        imza_dogrula=stripe_imza_dogrula,
        olay_donustur=_stripe_olay,
    ),
}


def secim(headers: Mapping[str, str]) -> Saglayici:
    """İstek başlıklarından sağlayıcıyı seçer (açık başlık > otomatik tanıma)."""
    istenen = _baslik(headers, SAGLAYICI_BASLIGI).strip().lower()
    if istenen:
        if istenen not in SAGLAYICILAR:
            raise AdaptorHatasi(
                f"Bilinmeyen ödeme sağlayıcısı: {istenen}. "
                f"Desteklenenler: {', '.join(sorted(SAGLAYICILAR))}.")
        return SAGLAYICILAR[istenen]
    if _baslik(headers, "Stripe-Signature"):
        return SAGLAYICILAR["stripe"]
    return SAGLAYICILAR[VARSAYILAN_SAGLAYICI]


def olay_uret(saglayici: Saglayici, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Sağlayıcıya özgü gövdeyi ortak olay alanlarına çevirir."""
    if not isinstance(payload, Mapping):
        raise AdaptorHatasi("Ödeme gövdesi bir nesne olmalı.")
    olay = saglayici.olay_donustur(payload)
    olay.setdefault("provider", saglayici.anahtar)
    return olay


def katalog() -> dict[str, dict[str, Any]]:
    """``/api/web/payments/status`` için sağlayıcı özeti."""
    return {
        anahtar: {
            "label": saglayici.etiket,
            "signature_header": saglayici.imza_basligi,
            "event_types": list(saglayici.olay_tipleri),
        }
        for anahtar, saglayici in sorted(SAGLAYICILAR.items())
    }
