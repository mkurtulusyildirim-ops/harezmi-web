import os,sys,io,math,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
from fastapi.testclient import TestClient
from fastapi import HTTPException
from backend.app.main import app
from backend.app import registry as R,storage as S
from backend.app import quantity_takeoff as Q

class FullWorkflows(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.old=S.DB;S.DB=Path(self.temp.name)/'test.sqlite3'
  self.env=patch.dict(os.environ,{'HAREZMI_MODE':'local'});self.env.start();self.client=TestClient(app);self.client.__enter__()
 def tearDown(self):self.client.__exit__(None,None,None);self.env.stop();S.DB=self.old;self.temp.cleanup()
 def calculate(self,key,inputs=None):return self.client.post('/api/web/calculate/'+key,json=inputs or R.schema(key)['example'])
 def test_projects_have_real_stages_and_empty_projects_are_rejected(self):
  for key,stages in [('havuz_motoru-havuz_projesi_hesapla',['havuz_hacmi','sirkulasyon','filtrasyon','pompa','boru','isitma']),('yangin_motoru-yangin_projesi_hesapla',['sprinkler','hidrant','depo','hidrolik','pompa','boru_capi'])]:
   inputs=R.schema(key)['example'];response=self.calculate(key,inputs);self.assertEqual(response.status_code,200,response.text)
   result=response.json()['result']
   for stage in stages:self.assertIsInstance(result[stage+'_sonuc'],dict,stage)
   empty={'proje':{'proje_adi':'Empty'}}
   self.assertEqual(self.calculate(key,empty).status_code,422)
 def test_pool_project_does_not_bypass_production_chemical_hold(self):
  inputs=R.schema('havuz_motoru-havuz_projesi_hesapla')['example'];inputs['proje']['kimyasal']={}
  with patch.dict(os.environ,{'HAREZMI_MODE':'production','MEK_PILOT_MODULES':'havuz_motoru-havuz_projesi_hesapla'}):
   with self.assertRaises(HTTPException) as error:R.calculate('havuz_motoru-havuz_projesi_hesapla',inputs)
   self.assertEqual(error.exception.status_code,403)
 def test_ahu_and_vrf_design_stages(self):
  self.assertEqual(self.calculate('ahu-hucre').status_code,200)
  self.assertEqual(self.calculate('ahu_model_secim_motoru-sec').status_code,200)
  data=self.calculate('vrf-tasarim');self.assertEqual(data.status_code,200,data.text)
  for key in ['secim','refnet','borulama','sarj','kapasite','enerji','ses','yag_donusu']:self.assertIsInstance(data.json()['result'][key],dict,key)
  self.assertEqual(len(data.json()['result']['hesap_adimlari']),8)
  bad=R.schema('vrf-tasarim')['example'];bad['sistem']['kok_grup']['alt_gruplar'][1]['id']=bad['sistem']['kok_grup']['alt_gruplar'][0]['id']
  self.assertEqual(self.calculate('vrf-tasarim',bad).status_code,422)
 def test_ahu_recovery_energy_units(self):
  from core.models.klima_santrali import KlimaSantrali,HucreTipi
  from core.engines.klima_santrali_motoru import KlimaSantraliMotoru,KCALH_TO_W
  ks=KlimaSantrali(mahal_kis_kt=22,dis_kis_kt=0);ks.hucre_ekle(HucreTipi.ISI_GERI_KAZANIM)
  result,_=KlimaSantraliMotoru()._hucre_hesabi(ks,1.2,{'v_debi_m3h':3600},{},0)
  row=result[0];expected=3600*1.2*.24*row['verim']*22*KCALH_TO_W
  self.assertAlmostEqual(row['kapasite_w'],expected)
  self.assertGreater(row['kapasite_w'],10000)
 def test_verified_dose_mass_density_and_product_basis(self):
  from backend.app.calculations.verified_pool_dosing import calculate,VerifiedDose
  values=dict(urun_adi='Test product',analiz_referansi='Test analysis',etiket_referansi='Test label',doz_dogrulandi=True,su_hacmi_m3=100,uygulama_dozu_mg_l=1,aktif_kutle_yuzde=12,yogunluk_kg_l=1.2,uygulama_suresi_saat=2,gunluk_uygulama=2)
  result=calculate(VerifiedDose(**values));self.assertAlmostEqual(result['tek_uygulama_aktif_kg'],.1);self.assertAlmostEqual(result['tek_uygulama_urun_kg'],.1/.12);self.assertAlmostEqual(result['tek_uygulama_urun_l'],.1/.12/1.2);self.assertAlmostEqual(result['gerekli_pompa_l_saat'],.1/.12/1.2/2)
  product=calculate(VerifiedDose(**values,miktar_temeli='urun'));self.assertAlmostEqual(product['tek_uygulama_urun_kg'],.1)
  for change in [dict(doz_dogrulandi=False),dict(etiket_referansi=''),dict(analiz_referansi=''),dict(gunluk_uygulama=24,uygulama_suresi_saat=2)]:
   with self.assertRaises(ValueError):calculate(VerifiedDose(**{**values,**change}))
  device=calculate(VerifiedDose(**values,calisma_modu='cihaz',cihaz_protokolu='http'));self.assertFalse(device['cihaz_durumu']['etkin']);self.assertEqual(device['cihaz_durumu']['gonderilen_komut'],0)
 def test_verified_dose_uses_actual_pool_project_volume(self):
  inputs=R.schema('havuz_motoru-havuz_projesi_hesapla')['example'];inputs['dogrulanmis_doz'].update(urun_adi='Test',analiz_referansi='Analysis',etiket_referansi='Label',doz_dogrulandi=True,su_hacmi_m3=999,uygulama_dozu_mg_l=1)
  response=self.calculate('havuz_motoru-havuz_projesi_hesapla',inputs);self.assertEqual(response.status_code,200,response.text)
  result=response.json()['result'];self.assertEqual(result['dogrulanmis_doz_sonuc']['uygulanan_su_hacmi_m3'],result['havuz_hacmi_sonuc']['su_hacmi_m3'])
  response=self.calculate('havuz_motoru-havuz_kimyasal_hesapla');self.assertEqual(response.status_code,403)
 def test_disabled_project_stage_does_not_reuse_imported_result(self):
  key='yangin_motoru-yangin_projesi_hesapla';inputs=R.schema(key)['example'];inputs['proje']['pompa']=None;inputs['proje']['pompa_sonuc']={}
  response=self.calculate(key,inputs);self.assertEqual(response.status_code,200,response.text);self.assertIsNone(response.json()['result']['pompa_sonuc'])
 def test_backup_uri_with_spaces_unicode_hash_and_percent(self):
  path=Path(self.temp.name)/'Yedek # % İ'
  with patch.dict(os.environ,{'HAREZMI_BACKUP_DIR':str(path),'HAREZMI_BACKUP_OFFSITE_DIR':''}):
   backup=S.create_backup('special');self.assertEqual(S.verify_backup(backup['path'])['status'],'ok')
 def dxf(self):
  import ezdxf
  doc=ezdxf.new();doc.units=6;m=doc.modelspace();m.add_line((0,0),(3,4),dxfattribs={'layer':'PIPE'})
  m.add_lwpolyline([(0,0),(2,0),(2,3),(0,3)],close=True,dxfattribs={'layer':'ROOM'})
  m.add_circle((10,10),1,dxfattribs={'layer':'CIRCLE'})
  block=doc.blocks.new('PIPE_BLOCK');block.add_line((0,0),(1,0));m.add_blockref('PIPE_BLOCK',(0,0),dxfattribs={'xscale':2,'yscale':2,'rotation':90,'layer':'BLOCK'})
  stream=io.StringIO();doc.write(stream);return stream.getvalue().encode()
 def test_dxf_lengths_areas_blocks_and_units(self):
  data=Q.dxf(self.dxf(),'test.dxf');rows=data['ozet']
  lookup={(r['grup'],r['birim']):r['miktar'] for r in rows}
  self.assertAlmostEqual(lookup['PIPE','m'],5);self.assertAlmostEqual(lookup['ROOM','m'],10);self.assertAlmostEqual(lookup['ROOM','m²'],6);self.assertAlmostEqual(lookup['CIRCLE','m'],2*math.pi);self.assertAlmostEqual(lookup['CIRCLE','m²'],math.pi);self.assertAlmostEqual(lookup['BLOCK','m'],2)
  mm=Q.dxf(self.dxf(),'test.dxf','mm');self.assertAlmostEqual(next(r['miktar'] for r in mm['ozet'] if r['grup']=='ROOM' and r['birim']=='m²'),.000006)
  self.assertTrue(data['tam_geometri'])
 def test_ifc_explicit_units_and_duplicate_dimension(self):
  model={'id':'m','filename':'test.ifc','digest':'a'*64,'elements':[{'guid':'id1','ifc_type':'IfcSpace','quantities':{'Length':{'value':4,'unit':'m','kind':'length'},'Height':{'value':3,'unit':'m','kind':'length'},'NetArea':{'value':20,'unit':'m²','kind':'area'}}}]}
  result=Q.ifc(model,['Length','NetArea'],['IfcSpace']);self.assertEqual(len(result['kalemler']),2)
  with self.assertRaises(ValueError):Q.ifc(model,['Length','Height'],['IfcSpace'])
  model['elements'][0]['quantities']['Length']['unit']='mm'
  with self.assertRaises(ValueError):Q.ifc(model,['Length'],['IfcSpace'])
 def test_dxf_route_creates_draft_and_existing_report_works(self):
  r=self.client.post('/api/web/takeoff/dxf',files={'file':('test.dxf',self.dxf(),'application/dxf')})
  self.assertEqual(r.status_code,200,r.text);data=r.json()
  self.assertGreater(len(data['result']['kalemler']),3)
  response=self.client.get('/api/web/report/'+data['id']);self.assertEqual(response.status_code,200,response.text[:100] if response.status_code!=200 else '')
  self.assertTrue(response.content.startswith(b'%PDF'))

if __name__=='__main__':unittest.main()
