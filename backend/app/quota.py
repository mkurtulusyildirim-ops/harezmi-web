"""Kullanıcı bazlı aylık AI/OCR kotası.

Rapor hakkından (``commercial.py``) ayrıdır: asistan, OCR, görsel model ve ses
profili çağrıları pahalı CPU/GPU işleridir. Kota yerelde sınırsızdır; üretimde
varsayılan olarak açıktır ve ``0`` değeri ilgili kotayı kapatır.
"""
from __future__ import annotations

import os

from fastapi import HTTPException

from . import storage

DEFAULTS = {"ai": 500, "agent": 300, "ocr": 100, "vision": 100, "voice": 50}
LABELS = {
    "ai": "asistan",
    "agent": "ajan",
    "ocr": "OCR/dosya analizi",
    "vision": "görsel model",
    "voice": "ses profili",
}


def init(conn) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ai_usage("
        "user_id TEXT NOT NULL,period TEXT NOT NULL,kind TEXT NOT NULL,used INTEGER NOT NULL,"
        "updated TEXT NOT NULL,PRIMARY KEY(user_id,period,kind))"
    )


def _production() -> bool:
    return os.getenv("HAREZMI_MODE", "local").strip().lower() in {"production", "prod"}


def _limit(kind: str) -> int:
    name = f"HAREZMI_{kind.upper()}_MONTHLY_LIMIT"
    try:
        return max(0, int(os.getenv(name, str(DEFAULTS.get(kind, 0)))))
    except (TypeError, ValueError):
        return DEFAULTS.get(kind, 0)


def _user() -> str:
    from .commercial import USER

    return USER.get()


def _superuser() -> bool:
    from . import admin

    return admin.is_admin_identity(_user())


def _limited() -> bool:
    from . import admin

    row = admin.effective_restriction(_user())
    return bool(row and row["status"] == "limited")


def status() -> dict:
    if not _production():
        return {"enabled": False, "unlimited": True, "period": None, "limits": DEFAULTS, "used": {}}
    if _superuser():
        from .commercial import month

        return {"enabled": True, "unlimited": True, "period": month(), "limits": DEFAULTS, "used": {}}
    from .commercial import month

    period = month()
    limits = {kind: _limit(kind) for kind in DEFAULTS}
    used = {}
    try:
        with storage.connect() as conn:
            rows = conn.execute(
                "SELECT kind,used FROM ai_usage WHERE user_id=? AND period=?", (_user(), period)
            ).fetchall()
    except Exception:
        rows = []
    for row in rows:
        used[row["kind"]] = row["used"]
    return {
        "enabled": True,
        "unlimited": False,
        "period": period,
        "limits": limits,
        "used": used,
        "remaining": {kind: max(0, limits[kind] - used.get(kind, 0)) for kind in limits},
    }


def consume(kind: str, amount: int = 1) -> None:
    """Kotadan düşer; sınır aşıldıysa HTTP 429 yükseltir."""
    if not _production() or amount <= 0:
        return
    if _superuser():
        return
    if _limited():
        raise HTTPException(
            429,
            detail={
                "code": "account_limited",
                "message": "Hesabınız kısıtlandığı için asistan, OCR, görsel model ve ses profili kullanımı geçici olarak kapalı.",
            },
        )
    kind = kind.strip().lower()
    limit = _limit(kind)
    if limit <= 0:
        return
    from .commercial import month

    period = month()
    user = _user()
    with storage.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT used FROM ai_usage WHERE user_id=? AND period=? AND kind=?",
            (user, period, kind),
        ).fetchone()
        used = int(row["used"]) if row else 0
        if used + amount > limit:
            label = LABELS.get(kind, kind)
            raise HTTPException(
                429,
                detail=(
                    f"Aylık {label} kotası doldu ({used}/{limit}). "
                    "Kota gelecek ay başında yenilenir; yönetici limiti artırabilir."
                ),
            )
        conn.execute(
            "INSERT INTO ai_usage(user_id,period,kind,used,updated) VALUES(?,?,?,?,?) "
            "ON CONFLICT(user_id,period,kind) DO UPDATE SET used=used+excluded.used,updated=excluded.updated",
            (user, period, kind, amount, storage.now()),
        )
