"""API uçları için süreç içi kayan pencere hız sınırı.

Çok işçili (multi-worker) kurulumda her işçi kendi sayacını tutar; kesin
dağıtık kota için Redis/veritabanı tabanlı bir katman gerekir. Buradaki amaç
tek kullanıcı/istemcinin OCR, IFC, rapor ve asistan uçlarını kilitlemesini
önlemektir. Üretimde varsayılan olarak açıktır.
"""
from __future__ import annotations

import collections
import hashlib
import math
import os
import threading
import time
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse

_LOCK = threading.Lock()
_HITS: dict[tuple[str, str], collections.deque[float]] = {}
_CALLS = 0
# (yol öneki, dakikalık istek, pencere saniyesi, kategori)
RULES = (
    ("/api/web/assistant/voice/", 20, 60, "ai"),
    ("/api/web/assistant/file", 20, 60, "ocr"),
    ("/api/web/assistant/vision", 20, 60, "ai"),
    ("/api/web/assistant/agent", 30, 60, "ai"),
    ("/api/web/assistant", 60, 60, "ai"),
    ("/api/web/bim/models", 12, 60, "upload"),
    ("/api/web/inspect/", 20, 60, "ocr"),
    ("/api/web/import", 30, 60, "upload"),
    ("/api/web/report/", 60, 60, "report"),
    ("/api/web/calculate/", 240, 60, "calculate"),
    ("/api/sekme1/", 60, 60, "calculate"),
    ("/api/web/", 600, 60, "web"),
    ("/api/", 1200, 60, "default"),
)
_TRUE = {"1", "true", "yes", "on", "evet"}


def enabled() -> bool:
    raw = os.getenv("HAREZMI_RATE_LIMIT")
    if raw is not None and raw.strip():
        return raw.strip().lower() in _TRUE
    return os.getenv("HAREZMI_MODE", "local").strip().lower() in {"production", "prod"}


def _identity(request: Request) -> str:
    # X-Harezmi-User yalnızca ticari kimlik sınırında doğrulandıysa kullanılır.
    # Aksi halde istemci her istekte farklı kullanıcı adı uydurup sayaçları
    # çoğaltabilir; imzasız ödeme webhook'u gibi uçlar IP ile sınırlanır.
    user = (request.headers.get("X-Harezmi-User") or "").strip()
    if user and getattr(request.state, "harezmi_authenticated", False):
        return "u:" + hashlib.sha256(user.encode("utf-8")).hexdigest()[:24]
    host = request.client.host if request.client else "unknown"
    return "ip:" + (host or "unknown")[:100]


def _int_env(name: str, default: int, minimum: int = 1) -> int:
    try:
        return max(minimum, int(os.getenv(name, str(default))))
    except (TypeError, ValueError):
        return default


def _rule_for(path: str) -> tuple[str, int, int, str]:
    rule = next((item for item in RULES if path.startswith(item[0])), RULES[-1])
    prefix, limit, window, category = rule
    # Test ve acil daraltma için tüm kuralları tek değerle geçersiz kıl.
    global_limit = os.getenv("HAREZMI_RATE_LIMIT_PER_MINUTE")
    if global_limit:
        try:
            limit = max(1, int(global_limit))
        except ValueError:
            pass
    window = _int_env("HAREZMI_RATE_LIMIT_WINDOW_SECONDS", window, 1)
    return prefix, limit, window, category


def consume(key: str, limit: int, window: int = 60) -> tuple[bool, int, float]:
    """Kayan pencerede bir isteği sayar.

    Dönüş: (izin verildi mi, kalan, pencere sıfırlanma zamanı).
    """
    now = time.monotonic()
    reset = now + window
    with _LOCK:
        bucket = _HITS.setdefault((key, f"{limit}:{window}"), collections.deque())
        while bucket and bucket[0] <= now - window:
            bucket.popleft()
        if len(bucket) >= limit:
            return False, 0, (bucket[0] + window)
        bucket.append(now)
        return True, max(0, limit - len(bucket)), reset


def reset() -> None:
    with _LOCK:
        _HITS.clear()


def _cleanup(now: float) -> None:
    global _CALLS
    _CALLS += 1
    if _CALLS % 500:
        return
    stale = [key for key, bucket in _HITS.items() if not bucket or bucket[-1] <= now - 3600]
    for key in stale:
        _HITS.pop(key, None)


def _cors_headers() -> dict[str, str]:
    return {}


def _is_admin_request(request: Request) -> bool:
    """Yönetici kimliği hız sınırına takılmaz (mutlak yönetici girişi)."""
    user = (request.headers.get("X-Harezmi-User") or "").strip()
    if not user or not getattr(request.state, "harezmi_authenticated", False):
        return False
    from . import admin

    return admin.is_admin_identity(user)


async def middleware(request: Request, call_next):
    path = request.url.path
    if request.method in ("OPTIONS", "HEAD") or not path.startswith("/api/"):
        return await call_next(request)
    if not enabled():
        return await call_next(request)
    if _is_admin_request(request):
        return await call_next(request)
    identity = _identity(request)
    prefix, limit, window, category = _rule_for(path)
    allowed, remaining, reset_at = consume(f"{identity}|{prefix}", limit, window)
    now = time.monotonic()
    _cleanup(now)
    headers = {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Reset": str(int(time.time() + max(0, reset_at - now))),
        "X-RateLimit-Policy": category,
    }
    if not allowed:
        retry = max(1, int(math.ceil(reset_at - now)))
        headers["Retry-After"] = str(retry)
        return JSONResponse(
            status_code=429,
            content={
                "detail": f"İstek hızı sınırı aşıldı. {retry} saniye sonra tekrar deneyin.",
                "code": "rate_limited",
                "retry_after": retry,
            },
            headers=headers,
        )
    response = await call_next(request)
    for key, value in headers.items():
        response.headers.setdefault(key, value)
    return response
