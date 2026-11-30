"""Synthetic IFC room boundary fixture; dimensions are millimetres."""
from bim_fixture import create
import ifcopenshell.guid

def create_envelope(holes=True,thermal=True):
 f,guid=create();space=f.by_guid(guid);storey=f.by_type('IfcBuildingStorey')[0]
 def root(kind,**values):return f.create_entity(kind,GlobalId=ifcopenshell.guid.new(),**values)
 def poly(points):return f.createIfcPolyline([f.createIfcCartesianPoint(tuple(float(n) for n in p)) for p in points])
 plane=f.createIfcPlane(f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((2000.,2500.,0.)),f.createIfcDirection((0.,1.,0.)),f.createIfcDirection((-1.,0.,0.))))
 outer=poly([(0,0),(4000,0),(4000,3000),(0,3000),(0,0)])
 opening=poly([(1000,500),(2000,500),(2000,2500),(1000,2500),(1000,500)])
 wall=root('IfcWall',Name='Kuzey dış duvar',PredefinedType='STANDARD')
 window=root('IfcWindow',Name='Kuzey pencere',OverallHeight=2000.,OverallWidth=1000.,PredefinedType='WINDOW')
 def box(product,size,origin):
  axis=f.createIfcAxis2Placement3D(f.createIfcCartesianPoint(tuple(float(v) for v in origin)),None,None)
  product.ObjectPlacement=f.createIfcLocalPlacement(None,axis)
  local=f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.,0.,0.)),None,None)
  profile=f.createIfcRectangleProfileDef('AREA',None,None,float(size[0]),float(size[1]))
  solid=f.createIfcExtrudedAreaSolid(profile,local,f.createIfcDirection((0.,0.,1.)),float(size[2]))
  context=f.by_type('IfcGeometricRepresentationContext')[0]
  product.Representation=f.createIfcProductDefinitionShape(None,None,[f.createIfcShapeRepresentation(context,'Body','SweptSolid',[solid])])
 box(wall,(4000,200,3000),(0,2500,0));box(window,(1000,100,2000),(500,2500,500))
 void=root('IfcOpeningElement',Name='Pencere açıklığı');box(void,(1000,300,2000),(500,2500,500))
 root('IfcRelVoidsElement',RelatingBuildingElement=wall,RelatedOpeningElement=void)
 root('IfcRelFillsElement',RelatingOpeningElement=void,RelatedBuildingElement=window)
 root('IfcRelContainedInSpatialStructure',RelatingStructure=storey,RelatedElements=[wall,window])
 wall_surface=f.createIfcCurveBoundedPlane(plane,outer,[opening] if holes else [])
 wall_boundary=root('IfcRelSpaceBoundary2ndLevel',RelatingSpace=space,RelatedBuildingElement=wall,ConnectionGeometry=f.createIfcConnectionSurfaceGeometry(wall_surface,None),PhysicalOrVirtualBoundary='PHYSICAL',InternalOrExternalBoundary='EXTERNAL')
 window_boundary=root('IfcRelSpaceBoundary2ndLevel',RelatingSpace=space,RelatedBuildingElement=window,ConnectionGeometry=f.createIfcConnectionSurfaceGeometry(f.createIfcCurveBoundedPlane(plane,opening,[]),None),PhysicalOrVirtualBoundary='PHYSICAL',InternalOrExternalBoundary='EXTERNAL',ParentBoundary=wall_boundary)
 root('IfcRelSpaceBoundary2ndLevel',RelatingSpace=space,RelatedBuildingElement=wall,PhysicalOrVirtualBoundary='VIRTUAL',InternalOrExternalBoundary='INTERNAL')
 if thermal:
  kg=f.createIfcSIUnit(None,'MASSUNIT','KILO','GRAM');second=f.createIfcSIUnit(None,'TIMEUNIT',None,'SECOND');kelvin=f.createIfcSIUnit(None,'THERMODYNAMICTEMPERATUREUNIT',None,'KELVIN')
  unit=f.createIfcDerivedUnit([f.createIfcDerivedUnitElement(kg,1),f.createIfcDerivedUnitElement(second,-3),f.createIfcDerivedUnitElement(kelvin,-1)],'THERMALTRANSMITTANCEUNIT',None)
  for product,name,value in [(wall,'Pset_WallCommon',.5),(window,'Pset_WindowCommon',1.5)]:
   prop=f.createIfcPropertySingleValue('ThermalTransmittance',None,f.createIfcThermalTransmittanceMeasure(value),unit)
   pset=root('IfcPropertySet',Name=name,HasProperties=[prop]);root('IfcRelDefinesByProperties',RelatedObjects=[product],RelatingPropertyDefinition=pset)
 return f,guid,wall_boundary.GlobalId,window_boundary.GlobalId
