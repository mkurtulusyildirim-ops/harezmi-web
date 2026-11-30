"""Closed rectangular room, with one window hole, for edge-audit tests."""
import ifcopenshell.guid
from envelope_fixture import create_envelope

def create_shell():
 f,guid,wall,window=create_envelope();space=f.by_guid(guid)
 for rel in list(f.by_type('IfcRelSpaceBoundary')):
  if rel.PhysicalOrVirtualBoundary=='VIRTUAL':f.remove(rel)
 def face(name,kind,origin,normal,xaxis,width,height):
  p=f.create_entity(kind,GlobalId=ifcopenshell.guid.new(),Name=name)
  plane=f.createIfcPlane(f.createIfcAxis2Placement3D(f.createIfcCartesianPoint(tuple(float(v) for v in origin)),f.createIfcDirection(tuple(float(v) for v in normal)),f.createIfcDirection(tuple(float(v) for v in xaxis))))
  curve=f.createIfcPolyline([f.createIfcCartesianPoint(tuple(float(v) for v in xy)) for xy in [(0,0),(width,0),(width,height),(0,height),(0,0)]])
  surface=f.createIfcCurveBoundedPlane(plane,curve,[])
  return f.create_entity('IfcRelSpaceBoundary2ndLevel',GlobalId=ifcopenshell.guid.new(),RelatingSpace=space,RelatedBuildingElement=p,ConnectionGeometry=f.createIfcConnectionSurfaceGeometry(surface,None),PhysicalOrVirtualBoundary='PHYSICAL',InternalOrExternalBoundary='EXTERNAL')
 face('Güney dış duvar','IfcWall',(-2000,-2500,0),(0,-1,0),(1,0,0),4000,3000)
 face('Doğu dış duvar','IfcWall',(2000,-2500,0),(1,0,0),(0,1,0),5000,3000)
 face('Batı dış duvar','IfcWall',(-2000,2500,0),(-1,0,0),(0,-1,0),5000,3000)
 roof=face('Çatı','IfcRoof',(-2000,-2500,3000),(0,0,1),(1,0,0),4000,5000)
 face('Dış havaya bakan döşeme','IfcSlab',(-2000,2500,0),(0,0,-1),(1,0,0),4000,5000)
 return f,guid,roof.GlobalId
