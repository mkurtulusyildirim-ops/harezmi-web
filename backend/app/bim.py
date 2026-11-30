"""IFC revisions and explicit calculation provenance, shared by every registered module."""
import json,hashlib,uuid,tempfile,subprocess,sys,threading,copy,io,zipfile,math
from pathlib import Path
from fastapi import APIRouter,Request,UploadFile,File,HTTPException
from pydantic import BaseModel,Field
from starlette.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from . import storage as S,registry as R
from . import bim_envelope as BE,upload_guard as UG

router=APIRouter(prefix='/api/web/bim',tags=['BIM'])
LOCK=threading.BoundedSemaphore(1)

def item_for(key):
 if key=='u-hesabi':return {'tab':1,'label':'U Değeri / Isıl Performans'}
 if key not in R.ITEMS:raise HTTPException(404,'Hesap bulunamadı.')
 return R.ITEMS[key]

def schema_for(key):
 if key!='u-hesabi':return R.schema(key)
 from .routers.sekme1 import HesapRequest
 return {'key':key,'tab':1,'label':'U Değeri / Isıl Performans','schema':HesapRequest.model_json_schema(),'example':{'proje_adi':'BIM bileşeni','sehir':'İSTANBUL','bilesen_tipi':'1- Dış Duvar','kod':'DD1','katmanlar':[{'kod':'Örnek malzeme — doğrulayın','d_cm':20,'lamda':.5}],'saydamlar':[]}}

def init():
 with S.connect() as c:
  create_schema(c)

def create_schema(c):
 c.execute('CREATE TABLE IF NOT EXISTS bim_models(id TEXT PRIMARY KEY,project_id TEXT NOT NULL REFERENCES projects(id),filename TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL,original BLOB NOT NULL,created TEXT NOT NULL)')
 c.execute('CREATE INDEX IF NOT EXISTS bim_project ON bim_models(project_id,created)')
 c.execute('CREATE TABLE IF NOT EXISTS result_context(result_id TEXT PRIMARY KEY REFERENCES results(id),data TEXT NOT NULL)')

def project(req):
 p=req.headers.get('X-Project-ID','default');S.get_project(p);return p

def model(pid,mid):
 S.get_project(pid)
 with S.connect() as c:r=c.execute('SELECT * FROM bim_models WHERE id=? AND project_id=?',(mid,pid)).fetchone()
 if not r:raise HTTPException(404,'Model bulunamadı.')
 return dict(id=r['id'],filename=r['filename'],digest=r['digest'],created=r['created'],**json.loads(r['payload']))

def latest(pid):
 with S.connect() as c:r=c.execute('SELECT id FROM bim_models WHERE project_id=? ORDER BY created DESC,rowid DESC LIMIT 1',(pid,)).fetchone()
 return r['id'] if r else None

def context_status(pid,rid):
 S.get_project(pid)
 with S.connect() as c:r=c.execute('SELECT x.data FROM result_context x JOIN results r ON r.id=x.result_id WHERE r.id=? AND r.project_id=?',(rid,pid)).fetchone()
 if not r:return None
 data=json.loads(r['data']);data['stale']=latest(pid)!=data['model_id'];return data

def parse(content):
 if not LOCK.acquire(blocking=False):raise HTTPException(503,'Başka bir model işleniyor. Biraz sonra tekrar deneyin.')
 try:
  with tempfile.TemporaryDirectory() as folder:
   source=Path(folder)/'model.ifc';output=Path(folder)/'model.json';source.write_bytes(content)
   try:r=subprocess.run([sys.executable,str(Path(__file__).with_name('bim_worker.py')),str(source),str(output)],capture_output=True,timeout=60)
   except subprocess.TimeoutExpired:raise HTTPException(422,'Model 60 saniyelik işleme sınırını aştı. Daha küçük bir kat/sistem modeli yükleyin.')
   if r.returncode:raise HTTPException(422,'IFC okunamadı: '+r.stderr.decode('utf8',errors='replace')[-1200:])
   return json.loads(output.read_text(encoding='utf8'))
 finally:LOCK.release()

@router.get('/models')
def models(request:Request):
 pid=project(request)
 with S.connect() as c:rows=c.execute('SELECT id,filename,digest,created FROM bim_models WHERE project_id=? ORDER BY created DESC,rowid DESC',(pid,)).fetchall()
 return {'models':[dict(r) for r in rows],'active_model_id':latest(pid)}

@router.post('/models',status_code=201)
async def upload(request:Request,file:UploadFile=File(...)):
 pid=project(request)
 if not (file.filename or '').lower().endswith('.ifc'):raise HTTPException(422,'Bu sürüm yalnızca .ifc dosyası kabul eder.')
 content=await file.read(25*1024*1024+1)
 if len(content)>25*1024*1024:raise HTTPException(413,'IFC dosyası en fazla 25 MB olabilir.')
 try:UG.validate(file.filename or '',content,{'ifc'},'IFC dosyası')
 except UG.UploadRejected as exc:raise HTTPException(422,str(exc)) from exc
 digest=hashlib.sha256(content).hexdigest();active=latest(pid)
 if active:
  previous=model(pid,active)
  if previous['digest']==digest and previous.get('extractor_version',1)>=3:return previous
 payload=await run_in_threadpool(parse,content);mid=uuid.uuid4().hex
 with S.connect() as c:c.execute('INSERT INTO bim_models VALUES(?,?,?,?,?,?,?)',(mid,pid,Path(file.filename.replace('\\','/')).name,digest,json.dumps(payload,ensure_ascii=False,allow_nan=False),content,S.now()))
 return model(pid,mid)

@router.get('/models/{mid}')
def get_model(mid:str,request:Request):return model(project(request),mid)

@router.get('/coverage')
def coverage():
 R.load()
 items={'u-hesabi':item_for('u-hesabi'),**R.ITEMS}
 return {'modules':[{'key':k,'tab':v['tab'],'label':v['label'],'linking':'element-and-model-provenance','automatic_fields':['mahal_alan_m2'] if k=='isi-kaybi' else [],'status':'Alan aktarımı; mühendislik doğrulaması ayrıca gerekli' if k=='isi-kaybi' else 'Elle doğrulanmış girdilerle model ilişkilendirme'} for k,v in items.items()]}

@router.get('/links')
def links(request:Request):
 pid=project(request);active=latest(pid)
 with S.connect() as c:rows=c.execute('SELECT x.result_id,x.data FROM result_context x JOIN results r ON r.id=x.result_id WHERE r.project_id=?',(pid,)).fetchall()
 return {'links':[{'result_id':r['result_id'],**json.loads(r['data']),'stale':json.loads(r['data'])['model_id']!=active} for r in rows]}

@router.get('/archive')
def archive(request:Request):
 pid=project(request);p=S.get_project(pid);stream=io.BytesIO()
 with S.connect() as c:rows=c.execute('SELECT id,filename,digest,created,original FROM bim_models WHERE project_id=? ORDER BY created',(pid,)).fetchall()
 # An archival download, not a promise of automatic project restoration.
 manifest={'format':'harezmi-bim-archive-v1','project':p,'models':[{k:r[k] for k in ('id','filename','digest','created')} for r in rows],'links':links(request)['links'],'results':S.results(pid)}
 with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
  for r in rows:z.writestr('models/'+r['id']+'.ifc',r['original'])
 stream.seek(0)
 return StreamingResponse(stream,media_type='application/zip',headers={'Content-Disposition':'attachment; filename="bim-project-archive.zip"'})

def _ifc_properties(result, context):
 props={'Harezmi_Module':str(result.get('module') or '')[:255],'Harezmi_Label':str(result.get('label') or '')[:255],
       'Harezmi_Result_ID':str(result.get('id') or ''),'Harezmi_Created':str(result.get('created') or ''),
       'Harezmi_Model_Digest':str(context.get('model_sha256') or '')[:128],'Harezmi_GUID':str(context.get('guid') or '')[:64],
       'Harezmi_Provenance':'Web hesap kaydı; mühendislik doğrulaması ayrıca gerekir.'}
 for section,prefix in (('input','Girdi'),('result','Sonuc')):
  for key,value in (result.get(section) or {}).items():
   if not isinstance(value,(bool,int,float,str)):continue
   if isinstance(value,float) and not math.isfinite(value):continue
   name=(prefix+'_'+str(key))[:255]
   props[name]=value[:1000] if isinstance(value,str) else value
 return props

@router.get('/export/{rid}')
def export_result_ifc(rid:str,request:Request):
 """Hesap sonucunu, bağlı olduğu IFC elemanına Harezmi_Hesap property set'i olarak yazar."""
 pid=project(request)
 result=S.get_result(pid,rid)
 if not result:raise HTTPException(404,'Hesap kaydı bulunamadı.')
 context=context_status(pid,rid)
 if not context:raise HTTPException(422,'Bu hesap bir IFC elemanına bağlı değil; önce BIM üzerinden hesaplayın.')
 with S.connect() as c:row=c.execute('SELECT filename,original FROM bim_models WHERE id=? AND project_id=?',(context['model_id'],pid)).fetchone()
 if not row:raise HTTPException(404,'Kaynak IFC modeli bulunamadı.')
 try:import ifcopenshell,ifcopenshell.api
 except ImportError as exc:raise HTTPException(501,'IFC dışa aktarım için IfcOpenShell kurulu değil.') from exc
 try:
  with tempfile.TemporaryDirectory(prefix='harezmi-ifc-') as folder:
   source=Path(folder)/'source.ifc';target=Path(folder)/'result.ifc';source.write_bytes(row['original'])
   model_file=ifcopenshell.open(str(source))
   element=model_file.by_guid(context['guid'])
   if element is None:raise ValueError('IFC modelinde GlobalId bulunamadı: '+context['guid'])
   pset=ifcopenshell.api.run('pset.add_pset',model_file,product=element,name='Harezmi_Hesap')
   ifcopenshell.api.run('pset.edit_pset',model_file,pset=pset,properties=_ifc_properties(result,context))
   model_file.write(str(target));data=target.read_bytes()
  if b'ISO-10303-21' not in data[:1024]:raise ValueError('IFC motoru geçerli STEP dosyası üretmedi.')
 except HTTPException:raise
 except Exception as exc:raise HTTPException(422,'IFC sonuç yazımı başarısız: '+str(exc)) from exc
 filename=Path(row['filename']).stem+'-harezmi-sonuc.ifc'
 return StreamingResponse(io.BytesIO(data),media_type='application/x-step',headers={'Content-Disposition':f'attachment; filename="{filename}"','X-Harezmi-Result':rid})

class Selection(BaseModel):
 model_id:str
 guid:str

def selected(pid,body):
 m=model(pid,body.model_id)
 if latest(pid)!=m['id']:raise HTTPException(409,'Modelin yeni sürümü yüklendi. Güncel modelden tekrar seçim yapın.')
 e=next((e for e in m['elements'] if e['guid']==body.guid),None)
 if not e:raise HTTPException(404,'IFC elemanı bulunamadı.')
 return m,e

def suggestions(e,key):
 if key!='isi-kaybi' or e['ifc_type']!='IfcSpace':return {}
 for name in ['NetFloorArea','GrossFloorArea']:
  q=e['quantities'].get(name)
  if q and q['kind']=='area' and q['value']>0:return {'mahal_alan_m2':dict(value=q['value'],source=q['source'],unit=q['unit'])}
 return {}

@router.post('/preview/{key}')
def preview(key:str,body:Selection,request:Request):
 item_for(key)
 m,e=selected(project(request),body)
 envelope=BE.preview(m,e) if key=='isi-kaybi' and e['ifc_type']=='IfcSpace' else None
 return {'model_id':m['id'],'guid':e['guid'],'suggestions':suggestions(e,key),'envelope':envelope,'warning':'Yalnızca açık miktarlar aktarılır. Örnek hesap girdileri tasarım kabulü değildir; tüm girdileri inceleyin.','schema':schema_for(key)}

class EnvelopePrepare(Selection):
 surfaces:list[BE.SurfaceReview]=Field(max_length=300)
 scope_acknowledged:bool=False

@router.post('/envelope/prepare')
def prepare_envelope(body:EnvelopePrepare,request:Request):
 m,e=selected(project(request),body);elements,provenance=BE.resolve(m,e,body.surfaces,body.scope_acknowledged)
 return {'elements':elements,'provenance':provenance}

class Calculation(Selection):
 inputs:dict
 confirmed:bool=False
 applied_fields:list[str]=Field(default_factory=list,max_length=50)
 envelope_surfaces:list[BE.SurfaceReview]|None=Field(default=None,max_length=300)
 envelope_scope_acknowledged:bool=False

@router.post('/calculate/{key}')
def calculate(key:str,body:Calculation,request:Request):
 item=item_for(key)
 if not body.confirmed:raise HTTPException(422,'Girdileri kontrol ettiğinizi onaylamalısınız.')
 pid=project(request);m,e=selected(pid,body)
 available=suggestions(e,key)
 if any(f not in available or body.inputs.get(f)!=available[f]['value'] for f in body.applied_fields):raise HTTPException(422,'Modelden aktarıldığı belirtilen değerler modelle eşleşmiyor.')
 from pydantic import ValidationError
 inputs=copy.deepcopy(body.inputs)
 envelope_context=None
 if body.envelope_surfaces is not None:
  if key!='isi-kaybi':raise HTTPException(422,'Mahalle ilişkili dış yüzey aktarımı şu aşamada yalnızca ısı kaybı hesabında kullanılır.')
  expected,envelope_context=BE.resolve(m,e,body.envelope_surfaces,body.envelope_scope_acknowledged)
  actual=inputs.get('elemanlar',[])
  if not isinstance(actual,list) or len(actual)!=len(expected) or any(not isinstance(row,dict) or any(row.get(k)!=v for k,v in source.items()) for row,source in zip(actual,expected)):raise HTTPException(422,'Yüzey girdileri inceleme kaydıyla eşleşmiyor. Yüzeyleri yeniden uygulayın veya elle giriş bağlantısını kullanın.')
 try:
  if key in ('isi-kaybi','isi-kazanci'):
   lib=S.library(pid)
   for row in inputs.get('elemanlar',[]):
    code=row.get('bilesen_kodu')
    if code:
     component=lib['bilesenler'].get(code)
     if component is None:raise ValueError(code+': U kütüphanesinde bileşen bulunamadı.')
     value=component.get('u_val',component.get('u',component.get('U'))) if isinstance(component,dict) else component
     if value is None:raise ValueError(code+': kayıtlı U değeri bulunamadı.')
     row['u_w_m2k']=float(value)
  if key=='u-hesabi':
   from .routers.sekme1 import HesapRequest,thermal_result
   typed=HesapRequest.model_validate(inputs);inputs=typed.model_dump();result=thermal_result(typed)
  else:result=R.calculate(key,inputs)
 except (ValidationError,ValueError,TypeError,ZeroDivisionError,KeyError,OverflowError) as err:raise HTTPException(422,str(err))
 # One transaction: reject a model revision race before creating a report or consuming quota.
 provenance={'model_id':m['id'],'model_sha256':m['digest'],'filename':m['filename'],'ifc_schema':m['schema'],'guid':e['guid'],'ifc_type':e['ifc_type'],'name':e['name'],'storey':e['storey'],'applied_fields':{f:available[f] for f in body.applied_fields},'confirmed_by_user':True}
 if envelope_context:provenance['envelope']=envelope_context
 rid=S.save_result(pid,key,item['label'],inputs,result,context=provenance,consume_quota=False)
 return {'id':rid,'result':result,'bim':context_status(pid,rid)}

@router.get('/result/{rid}')
def result_source(rid:str,request:Request):return {'bim':context_status(project(request),rid)}
