"""Bounded IFC extraction subprocess. Geometry is SI/world coordinates; quantities carry units."""
import sys,json,math,re
import ifcopenshell,ifcopenshell.geom
from ifcopenshell.util import element as E,unit as U
from ifc_boundaries import extract as boundaries

def extract(path):
 f=ifcopenshell.open(path)
 if f.schema not in ('IFC2X3','IFC4','IFC4X3','IFC4X3_ADD2'):raise ValueError('Bu IFC şeması desteklenmiyor: '+f.schema)
 products=f.by_type('IfcProduct')
 if len(products)>1500:raise ValueError('İlk BIM sürümünde model en fazla 1500 ürün içerebilir.')
 if len(f.by_type('IfcProject'))!=1 or not U.get_project_unit(f,'LENGTHUNIT'):raise ValueError('Tek bir IfcProject ve açık uzunluk birimi gereklidir.')
 scale=U.calculate_unit_scale(f)
 if not math.isfinite(scale) or scale<=0:raise ValueError('Pozitif ve sonlu bir uzunluk birimi gereklidir.')
 settings=ifcopenshell.geom.settings();settings.set('use-world-coords',True)
 rows=[];seen=set();faces_total=0;warnings=[]
 for p in products:
  guid=p.GlobalId
  if not guid or not re.fullmatch(r'[0-9A-Za-z_$]{22}',guid) or guid in seen:raise ValueError('Eksik, geçersiz veya yinelenen IFC GlobalId bulundu.')
  seen.add(guid)
  level=E.get_container(p) or E.get_aggregate(p)
  while level and not level.is_a('IfcBuildingStorey'):level=E.get_aggregate(level)
  row=dict(guid=guid,ifc_type=p.is_a(),name=p.Name or p.is_a(),storey=level.Name if level else None,quantities={},mesh=None)
  for rel in getattr(p,'IsDefinedBy',[]):
   qset=getattr(rel,'RelatingPropertyDefinition',None)
   if not qset or not qset.is_a('IfcElementQuantity'):continue
   for q in qset.Quantities:
    kind,value,unit,power=(None,None,None,None)
    if q.is_a('IfcQuantityArea'):kind,value,unit,power='area',q.AreaValue,'AREAUNIT',2
    elif q.is_a('IfcQuantityVolume'):kind,value,unit,power='volume',q.VolumeValue,'VOLUMEUNIT',3
    elif q.is_a('IfcQuantityLength'):kind,value,unit,power='length',q.LengthValue,'LENGTHUNIT',1
    if kind:
     declared=q.Unit or U.get_project_unit(f,unit)
     if declared is None or declared.UnitType!=unit:
      warnings.append(f'{guid}: {q.Name} için açık ve uygun birim yok; miktar atlandı.');continue
     try:factor=U.get_unit_scale(declared)
     except Exception:warnings.append(f'{guid}: {q.Name} birimi dönüştürülemedi; miktar atlandı.');continue
     n=float(value)*factor
     if math.isfinite(n) and n>=0:row['quantities'][q.Name]={'value':n,'unit':{1:'m',2:'m²',3:'m³'}[power],'kind':kind,'source':qset.Name+'.'+q.Name}
  if p.Representation:
   try:
    shape=ifcopenshell.geom.create_shape(settings,p);verts=list(shape.geometry.verts);faces=list(shape.geometry.faces)
    if not all(math.isfinite(v) for v in verts):raise ValueError('Sonlu olmayan koordinat')
    if faces_total+len(faces)//3<=250000:
     row['mesh']={'vertices':verts,'faces':faces};faces_total+=len(faces)//3
    else:warnings.append(guid+': çizim sınırı nedeniyle geometri gösterilmiyor.')
   except Exception:warnings.append(guid+': geometri üretilemedi; özellikler korunuyor.')
  rows.append(row)
 return {'extractor_version':3,'schema':f.schema,'length_scale_to_m':scale,'elements':rows,'space_boundaries':boundaries(f,scale),'warnings':warnings,'triangles':faces_total,'geometry_unit':'m','coordinate_system':'IFC world coordinates; Z up'}

if __name__=='__main__':
 try:
  result=extract(sys.argv[1]);text=json.dumps(result,ensure_ascii=False,allow_nan=False)
  if len(text)>35_000_000:raise ValueError('İşlenen model ilk sürüm sınırını aşıyor.')
  with open(sys.argv[2],'w',encoding='utf8') as out:out.write(text)
 except Exception as e:print(str(e),file=sys.stderr);sys.exit(1)
