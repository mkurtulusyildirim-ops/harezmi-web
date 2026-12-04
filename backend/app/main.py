import sys
import logging
from pathlib import Path
from contextlib import asynccontextmanager

BASE_DIR=Path(__file__).resolve().parents[2]
BACKEND_DIR=BASE_DIR/'backend'
for directory in [BASE_DIR,BACKEND_DIR]:
    if str(directory) not in sys.path:sys.path.insert(0,str(directory))

from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from backend.app import storage,registry,commercial,observability,limiter,security,payments
from backend.app.routers import sekme1
from backend.app.web_router import router
from backend.app import bim,admin
from backend.app.quantity_takeoff import router as takeoff_router

@asynccontextmanager
async def lifespan(app):
    observability.configure_logging()
    storage.init()
    bim.init()
    registry.load()
    app_logger=logging.getLogger('harezmi')
    for error in registry.ERRORS:app_logger.error('Hesap yüklenemedi: %s',error)
    app_logger.info('Harezmi MEP başladı: sürüm=%s mod=%s modül=%s',app.version,__import__('os').getenv('HAREZMI_MODE','local'),len(registry.ITEMS))
    yield

app=FastAPI(title='Harezmi MEP · Mekanik · Elektrik · Tesisat',version='3.0.0',lifespan=lifespan)
# Son eklenen en dışta çalışır: güvenlik başlıkları 429/500 yanıtlarını da kapsar.
# Sıra dıştan içe: güvenlik -> gözlem -> kimlik sınırı -> hız sınırı.
# Hız sınırı kimlik doğrulamasından sonra çalışır; böylece istemcinin uydurduğu
# X-Harezmi-User başlığıyla ayrı sayaçlar açması engellenir.
app.middleware('http')(limiter.middleware)
app.middleware('http')(commercial.boundary)
app.middleware('http')(observability.middleware)
app.middleware('http')(security.headers)
app.mount('/static',StaticFiles(directory=str(BASE_DIR/'static')),name='static')
app.include_router(payments.router)
app.include_router(sekme1.router)
app.include_router(router)
app.include_router(bim.router)
app.include_router(admin.router)
app.include_router(takeoff_router)

@app.get('/api/health')
def health(request:Request):
    return {'status':'ok','service':'MEK','version':app.version,'modules':len(registry.ITEMS),
            'errors':registry.ERRORS,'uptime_s':observability.snapshot()['uptime_s'],
            'request_id':observability.request_id(request)}

@app.get("/api/web/account")
def account():
    with storage.connect() as c:return commercial.status(c)

@app.get('/healthz')
def liveness(request:Request):
    return {'status':'ok','service':'MEK','version':app.version,
            'uptime_s':observability.snapshot()['uptime_s'],'request_id':observability.request_id(request)}


@app.get('/readyz')
def readiness():
    try:
        with storage.connect() as c:c.execute('SELECT 1').fetchone()
    except Exception as exc:
        return JSONResponse({'status':'error','database':'unavailable','detail':str(exc)[:200]},status_code=503)
    backups=storage.backup_health()
    return {'status':'degraded' if backups['status']!='ok' else 'ok','database':'ok',
            'version':app.version,'backups':backups}
