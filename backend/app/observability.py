"""İstek kimliği, erişim günlüğü ve süreç içi metrikler.

Üretimde dosya günlükleri ``HAREZMI_LOG_DIR`` altında döndürülür; metrikler
Prometheus istemcisi gerektirmeden yönetici panelinden okunabilir. Bu modül
harici bir servise veri göndermez ve istek gövdesini kaydetmez.
"""
from __future__ import annotations

import collections
import json
import logging
import math
import os
import re
import threading
import time
import uuid
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[2]
_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
_LOCK = threading.Lock()
_CONFIGURED = False
_STARTED = time.monotonic()
_COUNTERS: collections.Counter[str] = collections.Counter()
_DURATIONS: dict[str, collections.deque[float]] = {}
_ERRORS: collections.Counter[str] = collections.Counter()
_MAX_ROUTE_KEYS = 400
_ACCESS = logging.getLogger("harezmi.access")
_APP = logging.getLogger("harezmi")


def _int_env(name: str, default: int, minimum: int = 0) -> int:
    try:
        return max(minimum, int(os.getenv(name, str(default))))
    except (TypeError, ValueError):
        return default


def configure_logging() -> None:
    """Döndürmeli dosya günlüklerini bir kez yapılandırır."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    _CONFIGURED = True
    level_name = os.getenv("HAREZMI_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    _APP.setLevel(level)
    _ACCESS.setLevel(level)
    _ACCESS.propagate = False
    directory = Path(os.getenv("HAREZMI_LOG_DIR", str(ROOT / "data" / "logs")))
    max_bytes = _int_env("HAREZMI_LOG_MAX_BYTES", 10 * 1024 * 1024, 1024 * 1024)
    backups = _int_env("HAREZMI_LOG_BACKUP_COUNT", 7, 1)
    try:
        directory.mkdir(parents=True, exist_ok=True)
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        for logger, filename in ((_APP, "app.log"), (_ACCESS, "access.log")):
            if any(isinstance(handler, RotatingFileHandler) for handler in logger.handlers):
                continue
            handler = RotatingFileHandler(
                directory / filename,
                maxBytes=max_bytes,
                backupCount=backups,
                encoding="utf-8",
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.propagate = False
    except OSError:
        _APP.warning("Dosya günlüğü açılamadı; stderr günlüğü kullanılacak.", exc_info=True)


def request_id(request: Request) -> str:
    """Geçerli istek kimliğini döndürür; yoksa üretir."""
    current = getattr(request.state, "request_id", "")
    if isinstance(current, str) and current:
        return current
    incoming = (request.headers.get("X-Request-ID") or "").strip()
    current = incoming if _REQUEST_ID.fullmatch(incoming) else uuid.uuid4().hex
    request.state.request_id = current
    return current


def _route_key(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None) or request.url.path
    return path[:160] if len(path) > 160 else path


def record(method: str, path: str, status: int, duration_ms: float) -> None:
    """Ham istek sayacını ve gecikme özetini günceller."""
    key = f"{method.upper()} {path}"
    with _LOCK:
        _COUNTERS[key] += 1
        if status >= 400:
            _ERRORS[f"{status} {path}"] += 1
        if len(_DURATIONS) >= _MAX_ROUTE_KEYS and path not in _DURATIONS:
            return
        values = _DURATIONS.setdefault(path, collections.deque(maxlen=512))
        values.append(max(0.0, duration_ms))


def _percentile(values: list[float], ratio: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(len(ordered) * ratio) - 1))
    return ordered[index]


def snapshot() -> dict[str, Any]:
    """Yönetici paneli için süreç içi metrik özeti."""
    with _LOCK:
        total = sum(_COUNTERS.values())
        errors = sum(_ERRORS.values())
        route_rows = []
        for path, values in sorted(_DURATIONS.items(), key=lambda item: -len(item[1]))[:20]:
            samples = list(values)
            if not samples:
                continue
            route_rows.append({
                "route": path,
                "sample": len(samples),
                "avg_ms": round(sum(samples) / len(samples), 1),
                "p95_ms": round(_percentile(samples, 0.95), 1),
                "max_ms": round(max(samples), 1),
            })
        top = [{"request": key, "count": count} for key, count in _COUNTERS.most_common(20)]
        error_rows = [{"error": key, "count": count} for key, count in _ERRORS.most_common(20)]
    return {
        "uptime_s": round(time.monotonic() - _STARTED, 1),
        "requests": total,
        "errors": errors,
        "error_ratio": round(errors / total, 4) if total else 0.0,
        "top_requests": top,
        "top_errors": error_rows,
        "routes": route_rows,
    }


async def middleware(request: Request, call_next):
    """Her isteğe kimlik, süre ve erişim günlüğü ekler."""
    rid = request_id(request)
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration = (time.perf_counter() - started) * 1000
        record(request.method, _route_key(request), 500, duration)
        _ACCESS.exception(json.dumps({
            "request_id": rid,
            "method": request.method,
            "path": request.url.path,
            "status": 500,
            "duration_ms": round(duration, 1),
        }, ensure_ascii=False))
        # İşlenmeyen hatayı burada yanıta çevir; aksi halde Starlette'in dıştaki
        # ServerErrorMiddleware yanıtı güvenlik başlıklarından önce üretilir.
        response = JSONResponse(
            {"status": "error", "detail": "Beklenmeyen sunucu hatası.", "request_id": rid},
            status_code=500,
        )
        response.headers["X-Request-ID"] = rid
        return response
    duration = (time.perf_counter() - started) * 1000
    route = _route_key(request)
    status = response.status_code
    record(request.method, route, status, duration)
    response.headers["X-Request-ID"] = rid
    response.headers.setdefault("Server-Timing", f"app;dur={duration:.1f}")
    _ACCESS.info(json.dumps({
        "request_id": rid,
        "method": request.method,
        "path": request.url.path,
        "route": route,
        "status": status,
        "duration_ms": round(duration, 1),
        "bytes": response.headers.get("content-length", ""),
        "client": request.client.host if request.client else "",
    }, ensure_ascii=False))
    return response
