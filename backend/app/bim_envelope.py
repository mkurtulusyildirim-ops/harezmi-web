"""Server-side review contract for IFC room envelope -> heat loss inputs."""
import math
from pydantic import BaseModel,Field,ConfigDict
from typing import Literal
from fastapi import HTTPException

class SurfaceReview(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 boundary_id:str
 area_m2:float=Field(gt=0,le=1000000)
 u_w_m2k:float=Field(gt=0,le=100)
 direction:Literal['K','KD','D','GD','G','GB','B','KB','Yatay','Toprak','-']
 area_override_confirmed:bool=False

def preview(model,space):
 if space['ifc_type']!='IfcSpace':raise HTTPException(422,'Yüzey aktarımı için IfcSpace seçin.')
 data=model.get('space_boundaries',{}).get(space['guid'])
 if data is None:return {'rows':[],'skipped':[],'relation_count':0,'scope':'Bu modelde sınır verisi yok. IFC dosyasını bu sürümle yeniden yükleyin.'}
 return data

def resolve(model,space,reviews,scope_acknowledged=False):
 data=preview(model,space);rows=data['rows'];by_id={r.boundary_id:r for r in reviews}
 if not rows:raise HTTPException(422,'Modelde bu mahal için aktarılabilir fiziksel dış sınır yok.')
 shell=data.get('shell_check',{'status':'unverified','label':'Kenar kontrol kaydı yok'})
 if shell['status']!='matched_edges' and not scope_acknowledged:raise HTTPException(422,'Mahalin sınırları açık veya doğrulanamadı. Kısıtlı dış yüzey kapsamını ayrıca onaylayın.')
 if len(by_id)!=len(reviews) or set(by_id)!={r['boundary_id'] for r in rows}:raise HTTPException(422,'Yüzey incelemesi bütün dış sınırları tam bir kez içermelidir.')
 elements=[];sources=[]
 for row in rows:
  review=by_id[row['boundary_id']]
  if row.get('blocked'):raise HTTPException(422,row['name']+': modelde mükerrer sınır var. IFC sınırlarını düzeltin veya elle hesap akışını kullanın.')
  if not row['kind']:raise HTTPException(422,row['name']+': desteklenmeyen eleman türü; elle hesap akışını kullanın.')
  area=row['area_m2'];changed=area is None or not math.isclose(area,review.area_m2,rel_tol=1e-9,abs_tol=1e-7)
  if changed and not review.area_override_confirmed:raise HTTPException(422,row['name']+': alan eksik veya değiştirildi; kullanıcı düzeltmesini onaylayın.')
  if review.direction=='-':raise HTTPException(422,row['name']+': dış yüzey yönünü veya Yatay/Toprak seçimini doğrulayın.')
  if row['kind'] in ('Duvar','Pencere') and review.direction in ('Yatay','Toprak'):raise HTTPException(422,row['name']+': duvar/pencere için ana veya ara yön seçin.')
  if row['kind'] in ('Çatı','Döşeme') and review.direction not in ('Yatay','Toprak'):raise HTTPException(422,row['name']+': bu sürümde çatı/döşeme için Yatay veya Toprak seçin; eğimli yüzeyleri elle inceleyin.')
  if review.direction=='Toprak':raise HTTPException(422,row['name']+': toprak teması özel düzeltme gerektirir; mevcut elle hesap ekranını kullanın.')
  values={'ad':row['name'],'alan_m2':review.area_m2,'u_w_m2k':review.u_w_m2k,'yon':review.direction,'tip':row['kind'],'kod':row['code'],'uzunluk_m':0,'eleman_yukseklik_m':0,'adet':1,'bosluk_m2':0,'bilesen_kodu':''}
  elements.append(values)
  u=row.get('u');u_from_model=bool(u and math.isclose(u['value'],review.u_w_m2k,rel_tol=1e-9,abs_tol=1e-9))
  sources.append({'boundary_id':row['boundary_id'],'element_guid':row['element_guid'],'name':row['name'],'area_m2':review.area_m2,'model_area_m2':area,'area_source':'Kullanıcı düzeltmesi' if changed else row['area_source'],'u_w_m2k':review.u_w_m2k,'u_source':u['source'] if u_from_model else 'Kullanıcı girdisi','direction':review.direction,'direction_source':'Kullanıcı doğrulaması','issues':row['issues']})
 return elements,{'surfaces':sources,'skipped_boundaries':data['skipped'],'shell_check':shell,'scope_acknowledged':scope_acknowledged,'scope':data['scope'],'source':'IFC physical external space boundaries'}
