"""Server-side account boundary and monthly report entitlement."""
import os,secrets,datetime,hashlib,json
from contextvars import ContextVar
from zoneinfo import ZoneInfo
from fastapi import HTTPException

USER=ContextVar('harezmi_user',default='local')
BONUS=ContextVar('harezmi_bonus',default=None)
PLANS={'free':{'price':0,'limit':3},'starter':{'price':99,'limit':20},'professional':{'price':199,'limit':100},'office':{'price':399,'limit':500}}

def month():return datetime.datetime.now(ZoneInfo('Europe/Istanbul')).strftime('%Y-%m')
def init(c):
    c.execute('CREATE TABLE IF NOT EXISTS project_owners(project_id TEXT PRIMARY KEY REFERENCES projects(id),user_id TEXT NOT NULL)')
    c.execute("INSERT OR IGNORE INTO project_owners SELECT id,'local' FROM projects")
    c.execute('CREATE TABLE IF NOT EXISTS subscriptions(user_id TEXT PRIMARY KEY,plan TEXT NOT NULL,expires TEXT NOT NULL,cohort INTEGER,price_kurus INTEGER)')
    c.execute('CREATE TABLE IF NOT EXISTS report_usage(user_id TEXT NOT NULL,period TEXT NOT NULL,tab INTEGER NOT NULL,fingerprint TEXT NOT NULL,result_id TEXT NOT NULL,PRIMARY KEY(user_id,period,tab,fingerprint))')
    c.execute('CREATE TABLE IF NOT EXISTS paid_members(user_id TEXT PRIMARY KEY,ordinal INTEGER NOT NULL UNIQUE,cohort INTEGER NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS payment_events(event_id TEXT PRIMARY KEY,user_id TEXT NOT NULL,created TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS report_bonus_spend(result_id TEXT PRIMARY KEY,user_id TEXT NOT NULL,tab INTEGER NOT NULL,period TEXT NOT NULL)')

def activate_verified_payment(c,event_id,user,selected_plan,expires,charged_kurus):
    """Internal only: invoke AFTER provider signature and amount verification. No public caller."""
    c.execute('BEGIN IMMEDIATE')
    # Sağlayıcı aynı olayı yeniden gönderirse yanıt idempotent olmalı; eski bir
    # olayın süresi sonradan geçmiş olsa bile tutar/tarih doğrulaması 422 üretmez.
    if c.execute('SELECT 1 FROM payment_events WHERE event_id=?',(event_id,)).fetchone():return
    if selected_plan not in PLANS or selected_plan=='free':raise ValueError('Geçersiz ücretli plan')
    expiry=datetime.datetime.fromisoformat(expires)
    if expiry.tzinfo is None or expiry<=datetime.datetime.now(datetime.timezone.utc):raise ValueError('Geçersiz abonelik bitiş tarihi')
    expires=expiry.astimezone(datetime.timezone.utc).isoformat()
    member=c.execute('SELECT * FROM paid_members WHERE user_id=?',(user,)).fetchone()
    ordinal=member['ordinal'] if member else c.execute('SELECT coalesce(max(ordinal),0)+1 FROM paid_members').fetchone()[0]
    cohort=member['cohort'] if member else (ordinal-1)//1000+1
    if cohort!=1:raise ValueError('Sonraki 1000 abone için fiyat henüz tanımlanmadı')
    price=PLANS[selected_plan]['price']*100
    if charged_kurus!=price:raise ValueError('Ödeme tutarı plan fiyatıyla eşleşmiyor')
    if not member:c.execute('INSERT INTO paid_members VALUES(?,?,?)',(user,ordinal,cohort))
    c.execute('INSERT INTO payment_events VALUES(?,?,?)',(event_id,user,datetime.datetime.now(datetime.timezone.utc).isoformat()))
    c.execute('INSERT INTO subscriptions VALUES(?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET plan=excluded.plan,expires=excluded.expires,cohort=excluded.cohort,price_kurus=excluded.price_kurus',(user,selected_plan,expires,cohort,price))

def set_manual_subscription(c,user,selected_plan,expires):
    """Yönetici elle abonelik atar; ödeme kaydı (``paid_members``) üretmez."""
    if selected_plan not in PLANS or selected_plan=='free':raise ValueError('Geçersiz ücretli plan')
    raw=(expires or '').strip()
    try:expiry=datetime.datetime.fromisoformat(raw)
    except ValueError:raise ValueError('Bitiş tarihi YYYY-AA-GG biçiminde olmalı')
    if len(raw)==10:expiry=expiry.replace(hour=23,minute=59,second=59)
    if expiry.tzinfo is None:expiry=expiry.replace(tzinfo=ZoneInfo('Europe/Istanbul'))
    if expiry<=datetime.datetime.now(datetime.timezone.utc):raise ValueError('Bitiş tarihi gelecekte olmalı')
    expires=expiry.astimezone(datetime.timezone.utc).isoformat()
    existing=c.execute('SELECT cohort FROM subscriptions WHERE user_id=?',(user,)).fetchone()
    cohort=existing['cohort'] if existing else None
    c.execute('INSERT INTO subscriptions VALUES(?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET plan=excluded.plan,expires=excluded.expires,cohort=excluded.cohort,price_kurus=excluded.price_kurus',(user,selected_plan,expires,cohort,0))
    return {'user_id':user,'plan':selected_plan,'expires':expires,'cohort':cohort,'source':'manual'}

def clear_subscription(c,user):
    """Yönetici aboneliği kaldırır; kullanıcı ücretsiz plana döner."""
    c.execute('DELETE FROM subscriptions WHERE user_id=?',(user,))

def owns(c,pid):
    if not c.execute('SELECT 1 FROM project_owners WHERE project_id=? AND user_id=?',(pid,USER.get())).fetchone():raise HTTPException(404,'Proje bulunamadı.')

def plan(c):
    r=c.execute('SELECT * FROM subscriptions WHERE user_id=?',(USER.get(),)).fetchone()
    return r['plan'] if r and r['expires']>datetime.datetime.now(datetime.timezone.utc).isoformat() and r['plan'] in PLANS else 'free'

def tab_for(module):
    from . import registry
    return 1 if module=='u-hesabi' else registry.ITEMS[module]['tab']

def reserve(c,module,inputs,rid):
    if USER.get()=='local':return None
    if module=='u-hesabi':
        from .routers.sekme1 import HesapRequest
        inputs={**inputs,'inputs':HesapRequest.model_validate(inputs['inputs']).model_dump()}
    tab=tab_for(module);period=month()
    fingerprint=hashlib.sha256(json.dumps([module,inputs],sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    old=c.execute('SELECT result_id FROM report_usage WHERE user_id=? AND period=? AND tab=? AND fingerprint=?',(USER.get(),period,tab,fingerprint)).fetchone()
    # Recalculation in a different project is a separate report; caller includes project in inputs.
    if old:
        # A deleted report leaves immutable consumption in the ledger. Recreating
        # the same fingerprint reattaches its result without charging again.
        previous=old['result_id']
        if not c.execute('SELECT 1 FROM results WHERE id=?',(previous,)).fetchone():
            c.execute('UPDATE report_usage SET result_id=? WHERE user_id=? AND period=? AND tab=? AND fingerprint=?',(rid,USER.get(),period,tab,fingerprint))
            c.execute('UPDATE report_bonus_spend SET result_id=? WHERE result_id=?',(rid,previous))
            return None
        return previous
    used=c.execute('SELECT count(*) FROM report_usage r WHERE user_id=? AND period=? AND tab=? AND NOT EXISTS (SELECT 1 FROM report_bonus_spend b WHERE b.result_id=r.result_id)',(USER.get(),period,tab)).fetchone()[0]
    current_plan=plan(c);limit=PLANS[current_plan]['limit']
    if used>=limit:
        spent=c.execute('SELECT count(*) FROM report_bonus_spend WHERE user_id=? AND tab=?',(USER.get(),tab)).fetchone()[0]
        granted=(BONUS.get() or {}).get(str(tab),0)
        if current_plan!='free' or spent>=granted:raise HTTPException(402,f'Bu sekmenin aylık {limit} rapor hakkı ve varsa bonus hakları doldu. Aylık haklar gelecek ay başında açılır.')
        c.execute('INSERT INTO report_bonus_spend VALUES(?,?,?,?)',(rid,USER.get(),tab,period))
    c.execute('INSERT INTO report_usage VALUES(?,?,?,?,?)',(USER.get(),period,tab,fingerprint,rid))
    return None

def status(c):
    p=plan(c)
    spent={str(r[0]):r[1] for r in c.execute('SELECT tab,count(*) FROM report_bonus_spend WHERE user_id=? GROUP BY tab',(USER.get(),))}
    from . import payments
    return {'plan':'local' if USER.get()=='local' else p,'period':month(),'limit_per_tab':None if USER.get()=='local' else PLANS[p]['limit'],'used':{str(r[0]):r[1] for r in c.execute('SELECT tab,count(*) FROM report_usage r WHERE user_id=? AND period=? AND NOT EXISTS(SELECT 1 FROM report_bonus_spend b WHERE b.result_id=r.result_id) GROUP BY tab',(USER.get(),month()))},'bonus_remaining':{k:max(0,v-spent.get(k,0)) for k,v in (BONUS.get() or {}).items()},'payments_enabled':payments.enabled()}

async def boundary(request,call_next):
    path=request.url.path
    if path in ('/healthz','/readyz','/api/health') and request.method in ('GET','HEAD'):
        return await call_next(request)
    # Ödeme sağlayıcısı kullanıcı oturumu taşımaz; yalnızca HMAC imzalı webhook muaftır.
    if path=='/api/web/payments/webhook' and request.method=='POST':
        return await call_next(request)
    production=os.getenv('HAREZMI_MODE','local')=='production'
    user='local'
    bonus={}
    if production:
        key=os.getenv('HAREZMI_GATEWAY_SECRET','')
        if len(key)<32 or key.startswith('REPLACE_') or not secrets.compare_digest(request.headers.get('X-Harezmi-Gateway',''),key):
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':'Yetkili site bağlantısı gerekli.'},status_code=401)
        user=request.headers.get('X-Harezmi-User','')
        if not user or len(user)>200:
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':'Oturum açmanız gerekiyor.'},status_code=401)
        from .mek_pilot import approved_user
        if not approved_user(user):
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':{'code':'pilot_access_required','message':'Limited pilot: this account has not been approved.'}},status_code=403)
        try:
            parsed=json.loads(request.headers.get('X-Harezmi-Bonus','{}'))
            if not isinstance(parsed,dict) or len(parsed)>20:raise ValueError()
            bonus={str(k):v for k,v in parsed.items() if str(k).isdigit() and isinstance(v,int) and not isinstance(v,bool) and 0<=v<=1000000}
        except (ValueError,TypeError):
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':'Bonus verisi geçersiz.'},status_code=400)
        # Aşağı akıştaki hız sınırı yalnızca burada doğrulanmış kimliğe güvenir.
        request.state.harezmi_authenticated=True
    token=USER.set(user)
    bonus_token=BONUS.set(bonus)
    try:return await call_next(request)
    finally:USER.reset(token);BONUS.reset(bonus_token)
