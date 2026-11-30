"""Read explicit room boundaries. No whole-wall area or guessed compass direction."""
import math
from ifcopenshell.util import element as E,unit as U
try:
 from .ifc_shell import inspect as inspect_shell
except ImportError:
 from ifc_shell import inspect as inspect_shell

def polygon_area(curve):
 if not curve or not curve.is_a('IfcPolyline'):raise ValueError('Yalnızca kapalı poligon sınırlar destekleniyor.')
 points=[tuple(p.Coordinates) for p in curve.Points]
 if len(points)<4 or len(points)>10000 or any(len(p)!=2 or not all(math.isfinite(v) for v in p) for p in points):raise ValueError('Sınır iki boyutlu, sonlu bir poligon değil.')
 if points[0]!=points[-1]:raise ValueError('Sınır poligonu kapalı değil.')
 # GEOS validates self-intersections, holes and degeneracy; area is in local plane units.
 from shapely.geometry import Polygon
 shape=Polygon(points)
 if not shape.is_valid or shape.area<=0:raise ValueError('Sınır poligonu geçersiz veya kendini kesiyor.')
 return shape

def boundary_area(rel,scale):
 geom=rel.ConnectionGeometry
 surface=getattr(geom,'SurfaceOnRelatingElement',None) if geom else None
 if not surface or not surface.is_a('IfcCurveBoundedPlane'):raise ValueError('Mahale ait açık poligon yüzey geometrisi yok.')
 outer=polygon_area(surface.OuterBoundary);holes=[polygon_area(h) for h in surface.InnerBoundaries]
 from shapely.geometry import Polygon
 shape=Polygon(outer.exterior.coords,[h.exterior.coords for h in holes])
 if not shape.is_valid or shape.area<=0:raise ValueError('Yüzey açıklıkları geçersiz veya dış sınırın dışında.')
 if getattr(rel,'InnerBoundaries',()) and not holes:raise ValueError('Kapı/pencere alt sınırı var; ana yüzeyin net açıklıkları açıkça tanımlı değil.')
 children=getattr(rel,'InnerBoundaries',())
 if children:
  areas=[]
  for child in children:
   surface=getattr(getattr(child,'ConnectionGeometry',None),'SurfaceOnRelatingElement',None)
   if not surface or not surface.is_a('IfcCurveBoundedPlane'):raise ValueError('Alt sınır açıklığı doğrulanamıyor; net alan kullanıcı incelemesi gerektiriyor.')
   areas.append(polygon_area(surface.OuterBoundary).area-sum(polygon_area(h).area for h in surface.InnerBoundaries))
  if len(children)!=len(holes) or not math.isclose(sum(areas),sum(h.area for h in holes),rel_tol=1e-8,abs_tol=1e-5):raise ValueError('Kapı/pencere alanları ile ana yüzey açıklıkları uyuşmuyor; net alanı inceleyin.')
 return float(shape.area)*scale**2

def thermal_u(f,product):
 sets=[r.RelatingPropertyDefinition for r in getattr(product,'IsDefinedBy',()) if r.is_a('IfcRelDefinesByProperties')]
 typ=E.get_type(product)
 if typ:sets.extend(getattr(typ,'HasPropertySets',()) or ())
 for ps in sets:
  if not ps.is_a('IfcPropertySet') or ps.Name not in ('Pset_WallCommon','Pset_WindowCommon','Pset_DoorCommon','Pset_SlabCommon','Pset_RoofCommon'):continue
  for prop in ps.HasProperties:
   if not prop.is_a('IfcPropertySingleValue') or prop.Name!='ThermalTransmittance' or prop.NominalValue is None:continue
   unit=prop.Unit or U.get_project_unit(f,'THERMALTRANSMITTANCEUNIT')
   if not unit or getattr(unit,'UnitType',None)!='THERMALTRANSMITTANCEUNIT':return None
   try:
    if U.get_unit_dimensions(unit)!=(0,1,-3,0,-1,0,0):return None
    # IfcSIUnit names mass in GRAM: scale factors use grams as their mass basis.
    # W/(m² K) uses kilograms, so normalize the single mass exponent to kg.
    value=float(prop.NominalValue.wrappedValue)*U.get_unit_scale(unit)/1000.0
   except (TypeError,ValueError,AttributeError):return None
   if math.isfinite(value) and value>0:return {'value':value,'unit':'W/m²K','source':ps.Name+'.ThermalTransmittance'}
 return None

def element_kind(p):
 if p.is_a('IfcWall'):return ('Duvar','DD')
 if p.is_a('IfcWindow'):return ('Pencere','ÇP')
 if p.is_a('IfcDoor'):return ('Duvar','DK')
 if p.is_a('IfcRoof'):return ('Çatı','ÇT')
 if p.is_a('IfcSlab'):return ('Çatı','ÇT') if getattr(p,'PredefinedType',None)=='ROOF' else ('Döşeme','TDÖ')
 return None

def extract(f,scale):
 result={}
 relations=f.by_type('IfcRelSpaceBoundary')
 if len(relations)>5000:raise ValueError('Mahale ait sınır sayısı ilk sürüm sınırını aşıyor (5000).')
 for space in f.by_type('IfcSpace'):
  rels=list(getattr(space,'BoundedBy',()))
  # Mixing levels double counts surfaces. Prefer the most detailed available level.
  original=rels
  second=[r for r in rels if r.is_a('IfcRelSpaceBoundary2ndLevel')]
  first=[r for r in rels if r.is_a('IfcRelSpaceBoundary1stLevel')]
  rels=second or first or rels
  rows=[];skipped=[{'boundary_id':r.GlobalId,'reason':'Daha ayrıntılı sınır düzeyi kullanıldığı için dahil edilmedi.'} for r in original if r not in rels];seen=set();seen_surfaces={}
  for rel in rels:
   external=rel.InternalOrExternalBoundary
   if rel.PhysicalOrVirtualBoundary!='PHYSICAL' or external!='EXTERNAL':
    skipped.append({'boundary_id':rel.GlobalId,'reason':'Fiziksel dış sınır değil: '+str(external)});continue
   p=rel.RelatedBuildingElement;kind=element_kind(p) if p else None
   row={'boundary_id':rel.GlobalId,'element_guid':p.GlobalId if p else None,'name':p.Name or p.is_a() if p else 'Eleman belirtilmedi','ifc_type':p.is_a() if p else None,'kind':kind[0] if kind else None,'code':kind[1] if kind else None,'area_m2':None,'area_source':'IfcRelSpaceBoundary.ConnectionGeometry','u':thermal_u(f,p) if p else None,'issues':[]}
   if not kind:row['issues'].append('Bu sınırın eleman türü için hesap eşlemesi yok.')
   if not rel.GlobalId or rel.GlobalId in seen:raise ValueError('Yinelenen veya eksik mahal sınırı GlobalId.')
   seen.add(rel.GlobalId)
   try:row['area_m2']=boundary_area(rel,scale)
   except ValueError as error:row['issues'].append(str(error))
   surface=getattr(rel.ConnectionGeometry,'SurfaceOnRelatingElement',None) if rel.ConnectionGeometry else None
   identity=(p.GlobalId,surface.id()) if p and surface else None
   if identity and identity in seen_surfaces:
    row['blocked']=True;seen_surfaces[identity]['blocked']=True
    row['issues'].append('Aynı elemanın aynı yüzey geometrisi iki sınırda kullanılmış; mükerrer hesap engellendi.')
    seen_surfaces[identity]['issues'].append('Bu yüzey başka bir sınırda da kullanılmış; mükerrer hesap engellendi.')
   elif identity:seen_surfaces[identity]=row
   rows.append(row)
  result[space.GlobalId]={'rows':rows,'skipped':skipped,'relation_count':len(rels),'shell_check':inspect_shell(space,rels,scale,polygon_area),'scope':'Yalnızca açık PHYSICAL / EXTERNAL sınırlar; tam bina kabuğu onayı değildir.'}
 return result
