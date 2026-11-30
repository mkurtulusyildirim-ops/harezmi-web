import sys,tempfile,unittest,io,json,os,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from backend.app.main import app
from backend.app import storage as S,bim,registry as R,commercial as C
from fastapi.testclient import TestClient
from pypdf import PdfReader
from bim_fixture import create

class BimTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.original=S.DB;S.DB=Path(cls.temp.name)/'bim.sqlite3';cls.client=TestClient(app);cls.client.__enter__()
 @classmethod
 def tearDownClass(cls):cls.client.__exit__(None,None,None);S.DB=cls.original;cls.temp.cleanup()
 def setUp(self):
  self.pid=self.client.post('/api/web/projects',json={'name':'BIM test'}).json()['id'];self.h={'X-Project-ID':self.pid};self.file,self.guid=create();self.mid=None
 def upload(self,f=None):
  response=self.client.post('/api/web/bim/models',headers=self.h,files={'file':('model.ifc',(f or self.file).to_string().encode(),'application/octet-stream')})
  self.assertEqual(response.status_code,201,response.text[:1000]);data=response.json();self.mid=data['id'];return data
 def test_units_and_geometry(self):
  d=self.upload();e=next(e for e in d['elements'] if e['guid']==self.guid)
  self.assertEqual(e['quantities']['NetFloorArea']['value'],20);self.assertEqual(e['quantities']['Height']['value'],3)
  verts=e['mesh']['vertices'];self.assertAlmostEqual(max(verts[0::3])-min(verts[0::3]),4);self.assertEqual(e['storey'],'Zemin')
  self.assertTrue(d['triangles']>0)
 def test_preview_confirm_calculate_pdf_and_stale(self):
  self.upload();selection={'model_id':self.mid,'guid':self.guid};p=self.client.post('/api/web/bim/preview/isi-kaybi',json=selection,headers=self.h).json()
  inputs=p['schema']['example'];inputs['mahal_alan_m2']=20
  body={**selection,'inputs':inputs,'applied_fields':['mahal_alan_m2']}
  self.assertEqual(self.client.post('/api/web/bim/calculate/isi-kaybi',json=body,headers=self.h).status_code,422)
  r=self.client.post('/api/web/bim/calculate/isi-kaybi',json={**body,'confirmed':True},headers=self.h);self.assertEqual(r.status_code,200,r.text[:600]);rid=r.json()['id']
  pdf=self.client.get('/api/web/report/'+rid,headers=self.h);self.assertEqual(pdf.status_code,200);text=''.join(p.extract_text() for p in PdfReader(io.BytesIO(pdf.content)).pages);self.assertIn(self.guid,text)
  changed,_=create(30);self.upload(changed)
  self.assertTrue(self.client.get('/api/web/bim/result/'+rid,headers=self.h).json()['bim']['stale'])
  self.assertEqual(self.client.post('/api/web/bim/calculate/isi-kaybi',json={**body,'confirmed':True},headers=self.h).status_code,409)
  self.assertEqual(self.client.get('/api/web/report/'+rid,headers=self.h).status_code,200)
 def test_model_ownership_and_invalid_file(self):
  self.upload();other=self.client.post('/api/web/projects',json={'name':'Other'}).json()['id']
  self.assertEqual(self.client.get('/api/web/bim/models/'+self.mid,headers={'X-Project-ID':other}).status_code,404)
  self.assertEqual(self.client.post('/api/web/bim/models',headers=self.h,files={'file':('bad.ifc',b'wrong')}).status_code,422)
 def test_all_module_coverage_and_no_guessed_pool_fields(self):
  d=self.client.get('/api/web/bim/coverage').json()['modules'];self.assertEqual(len(d),len(R.ITEMS)+1);self.assertTrue(any(m['tab']==8 for m in d));self.assertTrue(any(m['tab']==10 for m in d))
  self.upload();key=next(m['key'] for m in d if m['tab']==8);r=self.client.post('/api/web/bim/preview/'+key,json={'model_id':self.mid,'guid':self.guid},headers=self.h)
  self.assertEqual(r.status_code,200);self.assertEqual(r.json()['suggestions'],{})
 def test_reupload_does_not_invalidate(self):
  old=self.upload()['id'];self.assertEqual(self.upload()['id'],old)
 def test_explicit_quantity_units_and_missing_units(self):
  quantity=self.file.by_type('IfcQuantityArea')[0];quantity.AreaValue=200000.;quantity.Unit=self.file.createIfcSIUnit(None,'AREAUNIT','CENTI','SQUARE_METRE')
  d=self.upload();space=next(e for e in d['elements'] if e['guid']==self.guid);self.assertAlmostEqual(space['quantities']['NetFloorArea']['value'],20.)
  quantity.Unit=None;units=self.file.by_type('IfcProject')[0].UnitsInContext;units.Units=[u for u in units.Units if u.UnitType!='AREAUNIT']
  d=self.upload();space=next(e for e in d['elements'] if e['guid']==self.guid);self.assertNotIn('NetFloorArea',space['quantities']);self.assertTrue(d['warnings'])
 def test_forged_source_and_duplicate_guids(self):
  self.upload();selection={'model_id':self.mid,'guid':self.guid};inputs=R.schema('isi-kaybi')['example'];inputs['mahal_alan_m2']=999
  response=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json={**selection,'inputs':inputs,'confirmed':True,'applied_fields':['mahal_alan_m2']});self.assertEqual(response.status_code,422)
  self.file.by_type('IfcDuctSegment')[0].GlobalId=self.guid
  response=self.client.post('/api/web/bim/models',headers=self.h,files={'file':('bad.ifc',self.file.to_string().encode())});self.assertEqual(response.status_code,422)
 def test_legacy_u_calculation_can_link_model(self):
  self.upload();body={'model_id':self.mid,'guid':self.guid}
  preview=self.client.post('/api/web/bim/preview/u-hesabi',json=body,headers=self.h);self.assertEqual(preview.status_code,200)
  inputs=preview.json()['schema']['example'];r=self.client.post('/api/web/bim/calculate/u-hesabi',headers=self.h,json={**body,'inputs':inputs,'confirmed':True})
  self.assertEqual(r.status_code,200,r.text[:600]);self.assertIn('u_val',r.json()['result']);self.assertEqual(r.json()['bim']['guid'],self.guid)
 def test_quota_and_repeated_calculation_with_bim_provenance(self):
  old=dict(os.environ)
  try:
   os.environ['HAREZMI_MODE']='production';os.environ['HAREZMI_GATEWAY_SECRET']='x'*40
   # Production is fail-closed: the test must declare its pilot user and module.
   os.environ['MEK_PILOT_USERS']='bim-free-user';os.environ['MEK_PILOT_MODULES']='isi-kaybi'
   self.h={'X-Harezmi-Gateway':'x'*40,'X-Harezmi-User':'bim-free-user'}
   self.pid=self.client.post('/api/web/projects',headers=self.h,json={'name':'Free BIM'}).json()['id'];self.h['X-Project-ID']=self.pid
   self.upload();base={'model_id':self.mid,'guid':self.guid,'confirmed':True};inputs=R.schema('isi-kaybi')['example']
   body={**base,'inputs':inputs};a=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json=body);b=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json=body)
   self.assertEqual(a.status_code,200,a.text[:500]);self.assertEqual(b.status_code,200)
   ids=[a.json()['id']]
   for i in (1,2):
    response=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json={**base,'inputs':{**inputs,'mahal_adi':str(i)}})
    self.assertEqual(response.status_code,200);ids.append(response.json()['id'])
   fourth=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json={**base,'inputs':{**inputs,'mahal_adi':'four'}})
   self.assertEqual(fourth.status_code,200)
   for rid in ids:self.assertEqual(self.client.get('/api/web/report/'+rid,headers=self.h).status_code,200)
   self.assertEqual(self.client.get('/api/web/report/'+fourth.json()['id'],headers=self.h).status_code,402)
   # Identical inputs and provenance remain idempotent at report issuance.
   self.assertEqual(self.client.get('/api/web/report/'+b.json()['id'],headers=self.h).status_code,200)
  finally:os.environ.clear();os.environ.update(old)
 def test_archival_package_preserves_ifc(self):
  self.upload();response=self.client.get('/api/web/bim/archive',headers=self.h);self.assertEqual(response.status_code,200)
  with zipfile.ZipFile(io.BytesIO(response.content)) as z:
   manifest=json.loads(z.read('manifest.json'));self.assertEqual(manifest['models'][0]['id'],self.mid)
   self.assertIn(b'ISO-10303-21',z.read('models/'+self.mid+'.ifc'))
if __name__=='__main__':unittest.main(verbosity=2)
