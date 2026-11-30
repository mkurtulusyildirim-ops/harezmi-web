"""Yönetici paneli: kullanıcı onayı ve modül erişimi.

Masaüstü ``ui/admin_panel.py`` yerine web'e uyarlanmıştır. Ayarlar
SQLite'ta tutulur; ``MEK_PILOT_MODULES`` / ``MEK_PILOT_USERS`` ortam
değişkenleri varsayılan olarak geçerlidir, panelden kaydedilen değerler
ortam değişkenlerini geçersiz kılar.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.routing import APIRoute
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from . import storage


class _SecureAdminRoute(APIRoute):
    """Yönetici yanıtları önbelleğe alınmaz ve çerçeve içinde gösterilemez."""

    def get_route_handler(self):
        original = super().get_route_handler()

        async def hardened(request: Request):
            response = await original(request)
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
            return response

        return hardened


def require_admin(request: Request) -> str:
    if not is_admin(request):
        raise HTTPException(403, "Yönetici yetkisi gerekli.")
    return current_user()


router = APIRouter(
    prefix="/api/web/admin",
    tags=["admin"],
    route_class=_SecureAdminRoute,
    dependencies=[Depends(require_admin)],
)
ROOT = Path(__file__).resolve().parents[2]
templates = Jinja2Templates(directory=str(ROOT / "templates"))


def init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS admin_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS pilot_users(user_id TEXT PRIMARY KEY,created TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS user_permissions(user_id TEXT NOT NULL,module TEXT NOT NULL,allowed INTEGER NOT NULL,PRIMARY KEY(user_id,module))")
    conn.execute("CREATE TABLE IF NOT EXISTS user_roles(user_id TEXT PRIMARY KEY,role TEXT NOT NULL,updated TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS admin_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,created TEXT NOT NULL,user_id TEXT NOT NULL,action TEXT NOT NULL,detail TEXT NOT NULL)")


def _env_set(name: str) -> set[str]:
    return {x.strip() for x in os.getenv(name, "").split(",") if x.strip()}


def current_user() -> str:
    from .commercial import USER

    return USER.get()


_LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient"}


def _is_loopback(request: Request | None) -> bool:
    if request is None or request.client is None:
        return False
    return (request.client.host or "").strip() in _LOOPBACK_HOSTS


def _admin_open_for_local() -> bool:
    return os.getenv("HAREZMI_ADMIN_OPEN", "").strip().lower() in {"1", "true", "yes", "on"}


def is_admin(request: Request | None = None) -> bool:
    """Yönetici paneli yalnızca açıkça yetkilendirilmiş kimliklere açıktır.

    - ``MEK_ADMIN_USERS`` doluysa yalnızca listedeki kullanıcılar girer (üretim ve yerel).
    - Liste boşsa üretimde kimse giremez (fail-closed); yerelde yalnızca aynı
      makineden (127.0.0.1 / ::1) gelen istekler girer.
    - ``HAREZMI_ADMIN_OPEN=1`` yalnızca yerel denemelerde uzak istemcilere açar.
    - ``user_roles`` tablosundaki ``admin`` etiketi tek başına panel açmaz.
    """
    admins = _env_set("MEK_ADMIN_USERS")
    production = os.getenv("HAREZMI_MODE", "local") == "production"
    if admins:
        if current_user() not in admins:
            return False
        # Yerel modda kimlik doğrulanmadığı için aynı kimlik adını kullanan uzak
        # istemcilere güvenilmez; açıkça HAREZMI_ADMIN_OPEN verilmedikçe reddedilir.
        if production:
            return True
        return _admin_open_for_local() or _is_loopback(request)
    if production:
        return False
    return _admin_open_for_local() or _is_loopback(request)


def _get(key: str):
    try:
        with storage.connect() as c:
            row = c.execute("SELECT value FROM admin_settings WHERE key=?", (key,)).fetchone()
    except Exception:
        return None
    if not row:
        return None
    try:
        return json.loads(row["value"])
    except (TypeError, ValueError):
        return row["value"]


def _set(key: str, value) -> None:
    with storage.connect() as c:
        c.execute(
            "INSERT INTO admin_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value, ensure_ascii=False)),
        )


def module_override() -> set[str] | None:
    """Panelden kaydedilmiş modül listesi; yoksa None (ortam değişkeni geçerli)."""
    value = _get("modules")
    return set(value) if isinstance(value, list) else None


def user_module_override(user_id: str) -> set[str] | None:
    """Kullanıcıya özel modül listesi; yoksa None (genel pilot listesi geçerli)."""
    try:
        with storage.connect() as c:
            rows = c.execute("SELECT module,allowed FROM user_permissions WHERE user_id=?", (user_id,)).fetchall()
    except Exception:
        return None
    if not rows:
        return None
    return {row["module"] for row in rows if int(row["allowed"])}


def effective_modules(user_id: str | None = None) -> set[str]:
    user_id = user_id or current_user()
    override = user_module_override(user_id)
    if override is not None:
        return override
    global_override = module_override()
    if global_override is not None:
        return global_override
    return _env_set("MEK_PILOT_MODULES")


def user_role(user_id: str) -> str:
    try:
        with storage.connect() as c:
            row = c.execute("SELECT role FROM user_roles WHERE user_id=?", (user_id,)).fetchone()
    except Exception:
        row = None
    return row["role"] if row else "kullanıcı"


def set_user_permissions(user_id: str, modules: list[str]) -> set[str]:
    catalog = _module_catalog()
    unknown = [key for key in modules if key not in catalog]
    if unknown:
        raise HTTPException(422, "Bilinmeyen modül: " + ", ".join(unknown[:5]))
    with storage.connect() as c:
        c.execute("DELETE FROM user_permissions WHERE user_id=?", (user_id,))
        for key in sorted(set(modules)):
            c.execute("INSERT INTO user_permissions(user_id,module,allowed) VALUES(?,?,1)", (user_id, key))
    return set(modules)


def approved_users() -> set[str]:
    try:
        with storage.connect() as c:
            rows = c.execute("SELECT user_id FROM pilot_users").fetchall()
    except Exception:
        rows = []
    return _env_set("MEK_PILOT_USERS") | {r["user_id"] for r in rows}


def audit(action: str, detail: dict) -> None:
    with storage.connect() as c:
        c.execute(
            "INSERT INTO admin_audit(created,user_id,action,detail) VALUES(?,?,?,?)",
            (storage.now(), current_user(), action, json.dumps(detail, ensure_ascii=False)),
        )


def _module_catalog() -> dict[str, dict]:
    from . import registry as R

    R.load()
    katalog = {key: {"key": key, "tab": item["tab"], "label": item["label"]} for key, item in R.ITEMS.items()}
    katalog.setdefault("u-hesabi", {"key": "u-hesabi", "tab": 1, "label": "U Değeri / Isıl Performans"})
    return katalog


def overview(request: Request | None = None) -> dict:
    from . import registry as R, commercial as C

    R.load()
    mode = os.getenv("HAREZMI_MODE", "local")
    production = mode == "production"
    override = module_override()
    allowed = override if override is not None else _env_set("MEK_PILOT_MODULES")
    modules = []
    for key, item in sorted(_module_catalog().items(), key=lambda kv: (kv[1]["tab"], kv[0])):
        modules.append({
            "key": key,
            "tab": item["tab"],
            "tab_label": R.TABS.get(item["tab"], ""),
            "label": item["label"],
            "enabled": True if not production else key in allowed,
        })
    with storage.connect() as c:
        users = []
        user_ids = set()
        for table, column in (("project_owners", "user_id"), ("pilot_users", "user_id"),
                              ("subscriptions", "user_id"), ("user_roles", "user_id"),
                              ("user_permissions", "user_id")):
            try:
                user_ids.update(row[0] for row in c.execute(f"SELECT DISTINCT {column} FROM {table}"))
            except Exception:
                continue
        approved = approved_users()
        for user_id in sorted(user_ids):
            project_count = c.execute("SELECT count(*) FROM project_owners WHERE user_id=?", (user_id,)).fetchone()[0]
            sub = c.execute("SELECT plan,expires FROM subscriptions WHERE user_id=?", (user_id,)).fetchone()
            permission_rows = c.execute("SELECT count(*) FROM user_permissions WHERE user_id=?", (user_id,)).fetchone()[0]
            permissions = c.execute("SELECT count(*) FROM user_permissions WHERE user_id=? AND allowed=1", (user_id,)).fetchone()[0]
            users.append({
                "user_id": user_id,
                "projects": project_count,
                "plan": sub["plan"] if sub else "free",
                "expires": sub["expires"] if sub else None,
                "approved": (not production) or user_id in approved,
                "role": user_role(user_id),
                "permission_override": bool(permission_rows),
                "permission_count": permissions,
            })
        usage = {}
        for row in c.execute("SELECT user_id,tab,count(*) AS reports FROM report_usage WHERE period=? GROUP BY user_id,tab", (C.month(),)):
            usage.setdefault(row["user_id"], {})[str(row["tab"])] = row["reports"]
        audit_rows = [dict(r) for r in c.execute("SELECT created,user_id,action,detail FROM admin_audit ORDER BY id DESC LIMIT 50")]
    return {
        "mode": mode,
        "production": production,
        "current_user": current_user(),
        "is_admin": is_admin(request),
        "override_active": override is not None,
        "allowed_modules": sorted(allowed) if production else sorted(_module_catalog()),
        "tabs": R.TABS,
        "modules": modules,
        "users": users,
        "usage": usage,
        "period": C.month(),
        "audit": audit_rows,
        "module_errors": R.ERRORS,
    }


class ModuleBody(BaseModel):
    modules: list[str] = Field(default_factory=list)


class UserBody(BaseModel):
    user_id: str = Field(min_length=1, max_length=200)
    approve: bool = True


@router.get("/overview")
def get_overview(request: Request):
    return overview(request)


@router.post("/modules")
def save_modules(body: ModuleBody):
    bilinmeyen = [k for k in body.modules if k not in _module_catalog()]
    if bilinmeyen:
        raise HTTPException(422, "Bilinmeyen modül: " + ", ".join(bilinmeyen[:5]))
    _set("modules", sorted(set(body.modules)))
    audit("modules_saved", {"modules": sorted(set(body.modules))})
    return {"status": "ok", "allowed_modules": sorted(set(body.modules))}


@router.delete("/modules")
def reset_modules():
    with storage.connect() as c:
        c.execute("DELETE FROM admin_settings WHERE key='modules'")
    audit("modules_reset", {})
    return {"status": "ok", "message": "Modül listesi ortam değişkenine döndürüldü."}


@router.post("/users")
def save_user(body: UserBody):
    with storage.connect() as c:
        if body.approve:
            c.execute("INSERT OR IGNORE INTO pilot_users(user_id,created) VALUES(?,?)", (body.user_id, storage.now()))
        else:
            c.execute("DELETE FROM pilot_users WHERE user_id=?", (body.user_id,))
    audit("user_saved", {"user_id": body.user_id, "approve": body.approve})
    return {"status": "ok", "approved_users": sorted(approved_users())}


class PermissionBody(BaseModel):
    modules: list[str] = Field(default_factory=list)


class RoleBody(BaseModel):
    role: str = Field(min_length=1, max_length=40)


class SubscriptionBody(BaseModel):
    plan: str = Field(min_length=1, max_length=40)
    expires: str = Field(min_length=10, max_length=40)


@router.put("/users/{user_id}/subscription")
def save_user_subscription(user_id: str, body: SubscriptionBody):
    from . import commercial as C

    try:
        with storage.connect() as c:
            saved = C.set_manual_subscription(c, user_id, body.plan.strip().lower(), body.expires)
    except ValueError as e:
        raise HTTPException(422, str(e))
    audit("subscription_saved", {"user_id": user_id, "plan": saved["plan"], "expires": saved["expires"]})
    return {"status": "ok", **saved}


@router.delete("/users/{user_id}/subscription")
def delete_user_subscription(user_id: str):
    from . import commercial as C

    with storage.connect() as c:
        C.clear_subscription(c, user_id)
    audit("subscription_cleared", {"user_id": user_id})
    return {"status": "ok", "message": "Abonelik kaldırıldı; kullanıcı ücretsiz plana döndü."}


@router.get("/users/{user_id}/permissions")
def get_user_permissions(user_id: str):
    override = user_module_override(user_id)
    effective = effective_modules(user_id)
    return {
        "user_id": user_id,
        "override": sorted(override) if override is not None else None,
        "effective": sorted(effective),
        "modules": _module_catalog(),
        "role": user_role(user_id),
    }


@router.put("/users/{user_id}/permissions")
def save_user_permissions(user_id: str, body: PermissionBody):
    modules = set_user_permissions(user_id, body.modules)
    audit("user_permissions_saved", {"user_id": user_id, "modules": sorted(modules)})
    return {"status": "ok", "user_id": user_id, "modules": sorted(modules)}


@router.delete("/users/{user_id}/permissions")
def reset_user_permissions(user_id: str):
    with storage.connect() as c:
        c.execute("DELETE FROM user_permissions WHERE user_id=?", (user_id,))
    audit("user_permissions_reset", {"user_id": user_id})
    return {"status": "ok", "message": "Kullanıcıya özel liste kaldırıldı; genel pilot listesi geçerli."}


@router.put("/users/{user_id}/role")
def save_user_role(user_id: str, body: RoleBody):
    role = body.role.strip().casefold()
    if role not in {"admin", "mühendis", "muhendis", "viewer", "kullanıcı", "kullanici"}:
        raise HTTPException(422, "Geçersiz rol. admin, mühendis, viewer veya kullanıcı seçin.")
    with storage.connect() as c:
        c.execute("INSERT INTO user_roles(user_id,role,updated) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET role=excluded.role,updated=excluded.updated",
                  (user_id, role, storage.now()))
    audit("user_role_saved", {"user_id": user_id, "role": role})
    return {"status": "ok", "user_id": user_id, "role": role}


@router.delete("/users/{user_id}")
def delete_user(user_id: str):
    if user_id == current_user():
        raise HTTPException(422, "Kendi hesabınızı silemezsiniz.")
    with storage.connect() as c:
        c.execute("DELETE FROM pilot_users WHERE user_id=?", (user_id,))
        c.execute("DELETE FROM user_permissions WHERE user_id=?", (user_id,))
        c.execute("DELETE FROM user_roles WHERE user_id=?", (user_id,))
    audit("user_deleted", {"user_id": user_id})
    return {"status": "ok", "message": "Kullanıcı onayı ve yetkileri kaldırıldı. Projeleri korunur."}


@router.get("/metrics")
def metrics():
    """Süreç içi istek/gecikme metrikleri, DB boyutu ve yedek sağlığı."""
    from . import observability, quota, payments
    return {
        "process": observability.snapshot(),
        "database": storage.stats(),
        "backups": storage.backup_health(),
        "quota": quota.status(),
        "payments": {"enabled": payments.enabled()},
    }


@router.get("/backups")
def backups(verify: bool = False):
    """Yedek listesi; ``verify=true`` son 5 yedeğin bütünlüğünü de kontrol eder."""
    data = storage.backup_status()
    if verify:
        data["verification"] = storage.verify_backups(limit=5)
    return data


@router.post("/backups", status_code=201)
def create_backup():
    result = storage.create_backup("admin")
    audit("backup_created", {"file": result.get("file"), "bytes": result.get("bytes")})
    return result


@router.get("/payments")
def payment_events(limit: int = 100):
    """İmzalı webhook ile işlenen ödeme olaylarının denetim listesi."""
    limit = max(1, min(500, int(limit)))
    with storage.connect() as c:
        rows = c.execute(
            "SELECT event_id,user_id,created FROM payment_events ORDER BY created DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return {"count": len(rows), "events": [dict(row) for row in rows],
            "note": "Yalnızca olay kimliği ve kullanıcı kimliği saklanır; kart verisi işlenmez."}


@router.delete("/users/{user_id}/data")
def delete_user_data(user_id: str, confirm: str = ""):
    """KVKK silme talebi: kullanıcı projelerini ve kişisel kayıtlarını temizler."""
    if confirm != "DELETE":
        raise HTTPException(422, "Silme için confirm=DELETE parametresi gerekir.")
    if user_id == current_user():
        raise HTTPException(422, "Kendi hesabınızı bu uçtan silemezsiniz; hesap menüsünü kullanın.")
    result = storage.purge_user_data(user_id)
    audit("user_data_deleted", {"user_id": user_id, "deleted_projects": result.get("deleted_projects")})
    return result


@router.get("/page", response_class=HTMLResponse)
def admin_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin.html", context={"title": "Yönetici Paneli"})

