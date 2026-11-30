import sys,tempfile,unittest,copy,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from backend.app.main import app
from backend.app import storage as S
from fastapi.testclient import TestClient
from envelope_fixture import create_envelope

class EnvelopeTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.old=S.DB;S.DB=Path(cls.temp.name)/'boundary.sqlite3';cls.client=TestClient(app);cls.client.__enter__()
 @classmethod
 def tearDownClass(cls):cls.client.__exit__(None,None,None);S.DB=cls.old;cls.temp.cleanup()
 def setUp(self):
  self.h={'X-Project-ID':self.client.post('/api/web/projects',json={'name':'Yüzey testi'}).json()['id']}
 def upload(self,holes=True,thermal=True):
  f,self.guid,self.wall,self.window=create_envelope(holes,thermal)
  response=self.client.post('/api/web/bim/models',headers=self.h,files={'file':('surface.ifc',f.to_string().encode())});self.assertEqual(response.status_code,201,response.text[:1500]);self.mid=response.json()['id'];return f
 def preview(self):return self.client.post('/api/web/bim/preview/isi-kaybi',headers=self.h,json={'model_id':self.mid,'guid':self.guid}).json()
 def reviews(self,p):return [{'boundary_id':r['boundary_id'],'area_m2':r['area_m2'] or 10,'u_w_m2k':r['u']['value'] if r['u'] else .5,'direction':'Yatay' if r['kind'] in ('Çatı','Döşeme') else 'K'} for r in p['envelope']['rows']]
 def prepare(self,reviews):return self.client.post('/api/web/bim/envelope/prepare',headers=self.h,json={'model_id':self.mid,'guid':self.guid,'surfaces':reviews,'scope_acknowledged':True})
 def test_net_areas_thermal_units_and_independent_heat_sum(self):
  self.upload();p=self.preview();self.assertEqual([r['area_m2'] for r in p['envelope']['rows']],[10,2]);self.assertEqual(len(p['envelope']['skipped']),1)
  reviews=self.reviews(p);prepared=self.prepare(reviews);self.assertEqual(prepared.status_code,200,prepared.text);inputs=p['schema']['example'];inputs['elemanlar']=prepared.json()['elements'];inputs['mahal_alan_m2']=20
  r=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json={'model_id':self.mid,'guid':self.guid,'inputs':inputs,'confirmed':True,'envelope_surfaces':reviews,'envelope_scope_acknowledged':True})
  self.assertEqual(r.status_code,200,r.text[:1000]);data=r.json();self.assertEqual(len(data['bim']['envelope']['surfaces']),2)
  # 10 m² opaque wall + 2 m² glazing; a 2 m² opening must not also remain in the wall.
  self.assertAlmostEqual(sum(e['q_zamsiz'] for e in data['result']['elemanlar']),10*.5*23+2*1.5*23)
  self.assertIn('ThermalTransmittance',data['bim']['envelope']['surfaces'][0]['u_source'])
 def test_missing_u_and_direction_require_user_review(self):
  self.upload(thermal=False);p=self.preview();self.assertIsNone(p['envelope']['rows'][0]['u']);reviews=self.reviews(p);reviews[0]['direction']='-'
  self.assertEqual(self.prepare(reviews).status_code,422)
 def test_parent_without_opening_hole_needs_explicit_area_override(self):
  self.upload(holes=False);p=self.preview();self.assertIsNone(p['envelope']['rows'][0]['area_m2']);reviews=self.reviews(p)
  self.assertEqual(self.prepare(reviews).status_code,422);reviews[0]['area_override_confirmed']=True
  r=self.prepare(reviews);self.assertEqual(r.status_code,200);self.assertEqual(r.json()['provenance']['surfaces'][0]['area_source'],'Kullanıcı düzeltmesi')
 def test_incomplete_duplicate_or_forged_surface_values_rejected(self):
  self.upload();p=self.preview();reviews=self.reviews(p)
  self.assertEqual(self.prepare(reviews[:1]).status_code,422);self.assertEqual(self.prepare([reviews[0],reviews[0]]).status_code,422)
  elements=self.prepare(reviews).json()['elements'];elements[0]['alan_m2']=999
  inputs=p['schema']['example'];inputs['elemanlar']=elements
  r=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json={'model_id':self.mid,'guid':self.guid,'inputs':inputs,'confirmed':True,'envelope_surfaces':reviews,'envelope_scope_acknowledged':True});self.assertEqual(r.status_code,422)
 def test_duplicate_geometry_and_hole_disagreement(self):
  from backend.app.ifc_boundaries import extract
  import ifcopenshell.guid
  f,guid,wall,_=create_envelope();rel=f.by_guid(wall)
  clone=f.create_entity('IfcRelSpaceBoundary2ndLevel',GlobalId=ifcopenshell.guid.new(),RelatingSpace=rel.RelatingSpace,RelatedBuildingElement=rel.RelatedBuildingElement,ConnectionGeometry=rel.ConnectionGeometry,PhysicalOrVirtualBoundary='PHYSICAL',InternalOrExternalBoundary='EXTERNAL')
  data=extract(f,.001)[guid];self.assertEqual(sum(bool(r.get('blocked')) for r in data['rows']),2)
  f,guid,wall,window=create_envelope();surface=f.by_guid(window).ConnectionGeometry.SurfaceOnRelatingElement
  surface.OuterBoundary=f.createIfcPolyline([f.createIfcCartesianPoint(p) for p in [(1000.,500.),(2000.,500.),(2000.,1500.),(1000.,1500.),(1000.,500.)]])
  data=extract(f,.001)[guid];self.assertIsNone(data['rows'][0]['area_m2'])
 def test_roof_floor_mapping_and_thermal_dimension_rejection(self):
  from backend.app.ifc_boundaries import element_kind,thermal_u
  import ifcopenshell.guid
  f,guid,wall,_=create_envelope()
  roof=f.create_entity('IfcRoof',GlobalId=ifcopenshell.guid.new(),Name='Çatı',PredefinedType='FLAT_ROOF');floor=f.create_entity('IfcSlab',GlobalId=ifcopenshell.guid.new(),Name='Döşeme',PredefinedType='FLOOR')
  self.assertEqual(element_kind(roof),('Çatı','ÇT'));self.assertEqual(element_kind(floor),('Döşeme','TDÖ'))
  prop=next(p for p in f.by_type('IfcPropertySingleValue') if p.Name=='ThermalTransmittance');prop.Unit.Elements=[f.createIfcDerivedUnitElement(f.createIfcSIUnit(None,'LENGTHUNIT',None,'METRE'),1)]
  self.assertIsNone(thermal_u(f,f.by_guid(wall).RelatedBuildingElement))
 def test_partial_scope_is_enforced_by_both_endpoints(self):
  self.upload();p=self.preview();reviews=self.reviews(p);selection={'model_id':self.mid,'guid':self.guid}
  r=self.client.post('/api/web/bim/envelope/prepare',headers=self.h,json={**selection,'surfaces':reviews});self.assertEqual(r.status_code,422)
  prepared=self.prepare(reviews).json();inputs=p['schema']['example'];inputs['elemanlar']=prepared['elements']
  r=self.client.post('/api/web/bim/calculate/isi-kaybi',headers=self.h,json={**selection,'inputs':inputs,'confirmed':True,'envelope_surfaces':reviews});self.assertEqual(r.status_code,422)
  self.assertEqual(self.client.get('/api/web/results',headers=self.h).json(),[])
if __name__=='__main__':unittest.main(verbosity=2)
