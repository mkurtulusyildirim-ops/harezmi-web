import unittest,sys,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'backend'))
from backend.app.ifc_boundaries import extract
from backend.app.bim_envelope import resolve,SurfaceReview
from fastapi import HTTPException
from shell_fixture import create_shell
from envelope_fixture import create_envelope

class ShellTests(unittest.TestCase):
 def test_closed_box_with_window_hole_and_edge_subdivision(self):
  f,g,roof=create_shell();data=extract(f,.001)[g];check=data['shell_check']
  self.assertEqual(check['status'],'matched_edges',check);self.assertEqual(check['checked_boundaries'],7);self.assertEqual(check['open_edge_count'],0)
  rel=f.by_type('IfcRelSpaceBoundary2ndLevel')[0];curve=rel.ConnectionGeometry.SurfaceOnRelatingElement.OuterBoundary
  points=list(curve.Points);points.insert(1,f.createIfcCartesianPoint((2000.,0.)));curve.Points=points
  self.assertEqual(extract(f,.001)[g]['shell_check']['status'],'matched_edges')
 def test_missing_roof_and_one_mm_gap_remain_open(self):
  f,g,roof=create_shell();f.remove(f.by_guid(roof));check=extract(f,.001)[g]['shell_check'];self.assertEqual(check['status'],'open');self.assertEqual(check['open_edge_count'],4)
  f,g,roof=create_shell();point=f.by_guid(roof).ConnectionGeometry.SurfaceOnRelatingElement.BasisSurface.Position.Location;point.Coordinates=(-2000.,-2500.,3001.)
  self.assertEqual(extract(f,.001)[g]['shell_check']['status'],'open')
 def test_missing_geometry_is_not_a_success(self):
  f,g,roof=create_shell();f.by_guid(roof).ConnectionGeometry=None;check=extract(f,.001)[g]['shell_check'];self.assertEqual(check['status'],'unverified');self.assertEqual(len(check['missing_geometry']),1)
 def test_duplicate_face_is_ambiguous(self):
  import ifcopenshell.guid
  f,g,roof=create_shell();r=f.by_guid(roof);f.create_entity('IfcRelSpaceBoundary2ndLevel',GlobalId=ifcopenshell.guid.new(),RelatingSpace=r.RelatingSpace,RelatedBuildingElement=r.RelatedBuildingElement,ConnectionGeometry=r.ConnectionGeometry,PhysicalOrVirtualBoundary='PHYSICAL',InternalOrExternalBoundary='EXTERNAL')
  check=extract(f,.001)[g]['shell_check'];self.assertEqual(check['status'],'ambiguous');self.assertGreater(check['nonmanifold_edge_count'],0)
 def test_partial_shell_requires_explicit_scope_acknowledgement(self):
  f,g,_,_=create_envelope();data=extract(f,.001)[g];model={'space_boundaries':{g:data}};space={'guid':g,'ifc_type':'IfcSpace'}
  reviews=[SurfaceReview(boundary_id=r['boundary_id'],area_m2=r['area_m2'],u_w_m2k=r['u']['value'],direction='K') for r in data['rows']]
  with self.assertRaises(HTTPException):resolve(model,space,reviews)
  elements,context=resolve(model,space,reviews,True);self.assertTrue(context['scope_acknowledged']);self.assertEqual(len(elements),2)
if __name__=='__main__':unittest.main(verbosity=2)
