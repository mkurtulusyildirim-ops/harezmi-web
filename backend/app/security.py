"""Tarayıcı güvenlik başlıkları ve üretimde HSTS.

CSP, mevcut çalışma alanının inline betiklerini kırmamak için
``'unsafe-inline'`` içerir; buna karşın dış kaynak, çerçeve ve nesne yükleme
kapalıdır. Daha sıkı bir CSP için betiklerin ayrı dosyalara taşınması gerekir.
"""
from __future__ import annotations

import os

from starlette.requests import Request

CSP = (
    "default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'; "
    "form-action 'self'; script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "media-src 'self' blob:; font-src 'self' data:; connect-src 'self'; "
    "worker-src 'self' blob:; manifest-src 'self'"
)
_PRODUCTION = {"production", "prod"}


def _is_production() -> bool:
    return os.getenv("HAREZMI_MODE", "local").strip().lower() in _PRODUCTION


def _is_https(request: Request) -> bool:
    forwarded = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
    return request.url.scheme == "https" or forwarded == "https"


async def headers(request: Request, call_next):
    response = await call_next(request)

    def default(name: str, value: str) -> None:
        # Uç noktaya özel daha sıkı başlıkları (ör. yönetici no-referrer) ezme.
        if name not in response.headers:
            response.headers[name] = value

    default("X-Content-Type-Options", "nosniff")
    default("X-Frame-Options", "DENY")
    default("Referrer-Policy", "strict-origin-when-cross-origin")
    default("Permissions-Policy", "camera=(), geolocation=(), payment=(), microphone=(self)")
    default("Cross-Origin-Opener-Policy", "same-origin")
    default("Cross-Origin-Resource-Policy", "same-origin")
    default("X-Permitted-Cross-Domain-Policies", "none")
    response.headers["Content-Security-Policy"] = CSP
    default("Vary", "X-Forwarded-Proto")
    if _is_production() and _is_https(request):
        default("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if request.url.path.startswith("/api/") or request.url.path.startswith("/admin"):
        default("Cache-Control", "no-store")
    for header in ("server", "x-powered-by"):
        try:
            del response.headers[header]
        except KeyError:
            pass
    return response
