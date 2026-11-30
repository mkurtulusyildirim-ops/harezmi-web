"""Synthetic IFC4 test model, millimetre geometry with explicit SI area/volume quantities."""
import ifcopenshell,ifcopenshell.guid

def create(area=20):
 f=ifcopenshell.file(schema='IFC4')
 def root(kind,**kw):return f.create_entity(kind,GlobalId=ifcopenshell.guid.new(),**kw)
 point=lambda xyz:f.createIfcCartesianPoint(tuple(float(x) for x in xyz))
 axis=f.createIfcAxis2Placement3D(point((0,0,0)),None,None)
 placement=f.createIfcLocalPlacement(None,axis)
 context=f.createIfcGeometricRepresentationContext(None,'Model',3,1e-5,axis,None)
 length=f.createIfcSIUnit(None,'LENGTHUNIT','MILLI','METRE');areaunit=f.createIfcSIUnit(None,'AREAUNIT',None,'SQUARE_METRE');volume=f.createIfcSIUnit(None,'VOLUMEUNIT',None,'CUBIC_METRE')
 project=root('IfcProject',Name='Sentetik BIM test projesi',RepresentationContexts=[context],UnitsInContext=f.createIfcUnitAssignment([length,areaunit,volume]))
 storey=root('IfcBuildingStorey',Name='Zemin',ObjectPlacement=placement,CompositionType='ELEMENT')
 root('IfcRelAggregates',RelatingObject=project,RelatedObjects=[storey])
 space=root('IfcSpace',Name='Test Mahali',ObjectPlacement=placement,CompositionType='ELEMENT',PredefinedType='INTERNAL')
 root('IfcRelAggregates',RelatingObject=storey,RelatedObjects=[space])
 def representation(product,x,y,z):
  profile=f.createIfcRectangleProfileDef('AREA',None,None,float(x),float(y))
  solid=f.createIfcExtrudedAreaSolid(profile,axis,f.createIfcDirection((0.,0.,1.)),float(z))
  body=f.createIfcShapeRepresentation(context,'Body','SweptSolid',[solid]);product.Representation=f.createIfcProductDefinitionShape(None,None,[body])
 representation(space,4000,5000,3000)
 duct=root('IfcDuctSegment',Name='Hava kanalı',ObjectPlacement=placement,PredefinedType='RIGIDSEGMENT');representation(duct,300,4500,300)
 root('IfcRelContainedInSpatialStructure',RelatingStructure=storey,RelatedElements=[duct])
 quantities=[f.createIfcQuantityArea('NetFloorArea',None,None,float(area),None),f.createIfcQuantityVolume('NetVolume',None,None,60.,None),f.createIfcQuantityLength('Height',None,None,3000.,None)]
 qset=root('IfcElementQuantity',Name='Qto_SpaceBaseQuantities',Quantities=quantities)
 root('IfcRelDefinesByProperties',RelatedObjects=[space],RelatingPropertyDefinition=qset)
 return f,space.GlobalId

if __name__=='__main__':
 from pathlib import Path
 out=Path(__file__).parent.parent/'outputs/bim_ornek_model.ifc';f,_=create();f.write(str(out));print(out)
