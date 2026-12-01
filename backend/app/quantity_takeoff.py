"""Unit-aware drawing quantities; no inference of pipe sizes, prices or compliance."""
import io,math,hashlib,collections
from typing import Literal
from pydantic import BaseModel,Field,ConfigDict

class QuantityRow(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    kaynak_id:str=Field(min_length=1,max_length=160)
    grup:str=Field(min_length=1,max_length=160)
    aciklama:str=Field(min_length=1,max_length=200)
    birim:Literal['m','m²','m³','adet']
    miktar:float=Field(ge=0,le=1e12)

def summarize(kalemler:list[QuantityRow],dosya:str='',sha256:str=''):
    if not 1<=len(kalemler)<=20000:raise ValueError('1–20000 metraj satırı gereklidir.')
    if len(dosya)>200 or len(sha256)>64:raise ValueError('Kaynak bilgisi çok uzun.')
    seen=set();groups=collections.defaultdict(float)
    rows=[]
    for row in kalemler:
        row=QuantityRow.model_validate(row)
        identity=(row.kaynak_id,row.aciklama,row.birim)
        if identity in seen:raise ValueError('Aynı kaynak miktarı iki kez eklenemez.')
        seen.add(identity);groups[(row.grup,row.aciklama,row.birim)]+=row.miktar;rows.append(row.model_dump())
    return dict(kalemler=rows,ozet=[dict(grup=g,aciklama=a,birim=u,miktar=q) for (g,a,u),q in sorted(groups.items())],
        dosya=dosya,sha256=sha256,kapsam='Çizim/model miktarlarıdır; gerçek imalat, fiyat veya uygunluk onayı değildir.')

def dxf(content:bytes,filename:str,unit_override:str|None=None):
    import ezdxf
    if len(content)>12*1024*1024:raise ValueError('DXF en fazla 12 MB olabilir.')
    if content.startswith(b'AutoCAD Binary DXF'):raise ValueError('ASCII DXF kullanın; ikili DXF desteklenmiyor.')
    doc=ezdxf.read(io.StringIO(content.decode('utf-8-sig',errors='strict')))
    units={1:('in',.0254),2:('ft',.3048),4:('mm',.001),5:('cm',.01),6:('m',1.)}
    overrides={name:factor for name,factor in units.values()}
    declared=units.get(doc.header.get('$INSUNITS',0));warnings=[]
    if unit_override:
        if unit_override not in overrides:raise ValueError('Birim mm, cm, m, in veya ft olmalıdır.')
        unit=(unit_override,overrides[unit_override]);warnings.append('Birim kullanıcı tarafından seçildi; çizimle doğrulayın.')
    elif declared:unit=declared
    else:raise ValueError('DXF birimi eksik/desteklenmiyor. Çizim birimini açıkça seçin.')
    scale=unit[1];rows=[];skipped=collections.Counter();processed=0
    def add(e,key,description,value,u,layer):
        if not math.isfinite(value) or value<0:raise ValueError('Sonlu ve negatif olmayan geometri gereklidir.')
        rows.append(QuantityRow(kaynak_id=key,grup=layer,aciklama=description,birim=u,miktar=value))
        if len(rows)>20000:raise ValueError('Metraj satır sınırı aşıldı.')
    def walk(entities,prefix='',stack=(),depth=0,inherited='0'):
        nonlocal processed
        if depth>8:raise ValueError('Blok iç içe geçme sınırı aşıldı.')
        for i,e in enumerate(entities):
            processed+=1
            if processed>20000:raise ValueError('DXF nesne işleme sınırı aşıldı.')
            typ=e.dxftype();key=prefix+str(e.dxf.handle or i);layer=e.dxf.layer
            if layer=='0' and inherited!='0':layer=inherited
            if typ=='INSERT':
                name=e.dxf.name
                if name in stack:raise ValueError('Döngüsel blok başvurusu bulundu.')
                instances=e.multi_insert() if e.mcount>1 else [e]
                for j,instance in enumerate(instances):
                    processed+=1
                    if processed>20000:raise ValueError('DXF blok örneği sınırı aşıldı.')
                    # Non-uniform transforms may produce ELLIPSE; these are
                    # explicitly excluded rather than measured as circles.
                    failures=[]
                    children=list(instance.virtual_entities(skipped_entity_callback=lambda ent,reason:failures.append(reason)))
                    skipped['BLOCK_TRANSFORM']+=len(failures)
                    walk(children,key+'/'+str(j)+'/',stack+(name,),depth+1,layer)
                continue
            if typ=='LINE':
                add(e,key,'Çizgi uzunluğu',math.dist(e.dxf.start,e.dxf.end)*scale,'m',layer)
            elif typ in ('ARC','CIRCLE'):
                radius=float(e.dxf.radius)
                if radius<=0:raise ValueError('Yay/çember yarıçapı pozitif olmalıdır.')
                angle=2*math.pi if typ=='CIRCLE' else math.radians((e.dxf.end_angle-e.dxf.start_angle)%360)
                add(e,key,'Yay/çember uzunluğu',radius*angle*scale,'m',layer)
                if typ=='CIRCLE':add(e,key,'Kapalı alan',math.pi*(radius*scale)**2,'m²',layer)
            elif typ=='LWPOLYLINE':
                length=0.
                for part in e.virtual_entities():
                    if part.dxftype()=='LINE':length+=math.dist(part.dxf.start,part.dxf.end)
                    elif part.dxftype()=='ARC':length+=part.dxf.radius*math.radians((part.dxf.end_angle-part.dxf.start_angle)%360)
                    else:raise ValueError('Polyline parçası desteklenmiyor.')
                add(e,key,'Polyline uzunluğu',length*scale,'m',layer)
                vertices=list(e.get_points('xyb'))
                if e.closed and len(vertices)>=3 and not any(abs(p[2])>1e-12 for p in vertices):
                    area=abs(sum(vertices[i][0]*vertices[(i+1)%len(vertices)][1]-vertices[(i+1)%len(vertices)][0]*vertices[i][1] for i in range(len(vertices))))/2
                    add(e,key,'Kapalı alan',area*scale**2,'m²',layer)
                elif e.closed and any(abs(p[2])>1e-12 for p in vertices):skipped['BULGED_AREA']+=1
            else:skipped[typ]+=1
    walk(doc.modelspace())
    if skipped:warnings.append('Ölçülmeyen nesne/alanlar: '+', '.join(f'{k}={v}' for k,v in sorted(skipped.items()) if v))
    result=summarize(rows,filename[:200],hashlib.sha256(content).hexdigest())
    result.update(birim=unit[0],olcek_m=scale,uyarilar=warnings,eksik_nesneler=dict(skipped),tam_geometri=not any(skipped.values()),
        yontem='Modelspace LINE, ARC, CIRCLE, LWPOLYLINE ve dönüştürülebilen iç içe INSERT. Çizgi uzunluğu fiziksel boru/kanal metrajı olarak otomatik sınıflandırılmaz.')
    return result

# File extraction creates a draft. Only the existing report endpoint issues
# a report and consumes the monthly tab16 entitlement.
from fastapi import APIRouter,Request,UploadFile,File,HTTPException
from starlette.concurrency import run_in_threadpool
router=APIRouter(prefix='/api/web/takeoff',tags=['Metraj'])

def _project(request):
    from . import storage as S,mek_pilot as P
    P.require_module('metraj')
    pid=request.headers.get('X-Project-ID','default');S.get_project(pid);return pid

def _save(pid,result):
    from . import storage as S
    inputs={key:result[key] for key in ('kalemler','dosya','sha256')}
    rid=S.save_result(pid,'metraj','Kaynak dosyadan metraj',inputs,result,consume_quota=False)
    return dict(id=rid,result=result)

@router.post('/dxf')
async def dxf_upload(request:Request,file:UploadFile=File(...),unit:str|None=None):
    pid=_project(request)
    if not (file.filename or '').lower().endswith('.dxf'):raise HTTPException(422,'ASCII .dxf dosyası seçin.')
    content=await file.read(12*1024*1024+1)
    if len(content)>12*1024*1024:raise HTTPException(413,'DXF en fazla 12 MB olabilir.')
    try:result=await run_in_threadpool(dxf,content,file.filename,unit)
    except Exception as exc:raise HTTPException(422,'DXF metrajı çıkarılamadı: '+str(exc)[:500])
    return _save(pid,result)

class IfcSelection(BaseModel):
    model_id:str=Field(min_length=1,max_length=80)
    quantities:list[str]=Field(default_factory=lambda:['Length','NetArea','NetVolume'],min_length=1,max_length=20)
    types:list[str]=Field(default_factory=lambda:['IfcFlowSegment','IfcFlowTerminal','IfcFlowFitting'],min_length=1,max_length=30)

@router.post('/ifc')
def ifc_extract(request:Request,body:IfcSelection):
    from . import bim
    pid=_project(request);model=bim.model(pid,body.model_id)
    if bim.latest(pid)!=body.model_id:raise HTTPException(409,'Modelin yeni sürümü var; güncel modeli seçin.')
    try:result=ifc(model,body.quantities,body.types)
    except ValueError as exc:raise HTTPException(422,str(exc))
    return _save(pid,result)

def ifc(model:dict,names:list[str],types:list[str]):
    if not names or len(names)>20 or len(names)!=len(set(names)):raise ValueError('Benzersiz IFC miktar adları seçin (en fazla 20).')
    if not types or len(types)>30:raise ValueError('Metraja dahil edilecek IFC türlerini açıkça seçin.')
    rows=[];missing=[];units={'length':'m','area':'m²','volume':'m³'}
    for e in model['elements']:
        if e['ifc_type'] not in types:continue
        used=set();found=False
        for name in names:
            q=e.get('quantities',{}).get(name)
            if not q:continue
            kind=q.get('kind')
            if kind not in units or q.get('unit')!=units[kind]:raise ValueError('Doğrulanmış SI birimi olmayan IFC miktarı aktarılamaz.')
            if kind in used:raise ValueError('Aynı elemanda aynı boyuttan iki miktar seçildi; net/brüt veya boy/yükseklik birlikte toplanamaz.')
            used.add(kind);found=True
            rows.append(QuantityRow(kaynak_id=e['guid'],grup=e['ifc_type'],aciklama=name,birim=q['unit'],miktar=q['value']))
        if not found:missing.append(e['guid'])
    result=summarize(rows,model['filename'][:200],model['digest'])
    result.update(model_id=model['id'],uyarilar=[f'{len(missing)} elemanda seçilen miktar bulunmadı.'] if missing else [],eksik_elemanlar=missing,
        yontem='IFC içindeki açık ve SI birimine dönüştürülmüş miktarlar; geometriden eksik miktar tahmin edilmez.')
    return result
