"""Conservative boundary-edge audit. Edge pairing is not solid/thermal certification."""
import math,itertools
from collections import Counter,defaultdict
import numpy as np
from ifcopenshell.util.placement import get_axis2placement

def inspect(space,relations,scale,polygon_reader,tolerance=1e-5):
 result={'status':'unverified','label':'Kontrol edilemedi','tolerance_m':tolerance,'boundary_count':len(relations),'checked_boundaries':0,'missing_geometry':[],'open_edge_count':0,'nonmanifold_edge_count':0,'component_count':0,'limits':'Yalnızca desteklenen düzlemsel poligon sınırlarının kenar eşleşmesi kontrol edilir; hacim, kendini kesme ve ısıl kabuk tamlığı onayı değildir.'}
 rings=[];bounds=[]
 for rel in relations:
  try:
   surface=getattr(getattr(rel,'ConnectionGeometry',None),'SurfaceOnRelatingElement',None)
   if not surface or not surface.is_a('IfcCurveBoundedPlane'):raise ValueError('Desteklenen sınır yüzeyi yok.')
   pose=get_axis2placement(surface.BasisSurface.Position)
   if not np.all(np.isfinite(pose)) or not np.allclose(pose[:3,:3].T@pose[:3,:3],np.eye(3),atol=1e-7):raise ValueError('Geçersiz sınır koordinat sistemi.')
   face=[]
   for curve in [surface.OuterBoundary,*surface.InnerBoundaries]:
    polygon=polygon_reader(curve)
    points=[tuple(float(x) for x in (pose@np.array([p[0],p[1],0.,1.]))[:3]*scale) for p in list(polygon.exterior.coords)[:-1]]
    if not all(math.isfinite(v) for p in points for v in p):raise ValueError('Sonlu olmayan sınır koordinatı.')
    face.append(points)
   rings.append(face);bounds.append(rel.GlobalId)
  except (ValueError,TypeError,AttributeError,RuntimeError) as error:result['missing_geometry'].append({'boundary_id':rel.GlobalId,'reason':str(error)})
 result['checked_boundaries']=len(rings)
 if sum(len(r) for face in rings for r in face)>2500:
  result['label']='Kenar kontrolü boyut sınırını aştı';return result
 if not rings:return result
 # Weld only points within the declared Euclidean tolerance; do not round larger gaps closed.
 vertices=[];buckets=defaultdict(list)
 def vertex(point):
  key=tuple(math.floor(v/tolerance) for v in point)
  for delta in itertools.product((-1,0,1),repeat=3):
   for idx in buckets[tuple(key[i]+delta[i] for i in range(3))]:
    if math.dist(point,vertices[idx])<=tolerance:return idx
  idx=len(vertices);vertices.append(point);buckets[key].append(idx);return idx
 edges=[]
 for face_id,face in enumerate(rings):
  for ring in face:
   ids=[vertex(p) for p in ring]
   edges.extend((ids[i],ids[(i+1)%len(ids)],face_id) for i in range(len(ids)))
 points=np.asarray(vertices);incidence=defaultdict(list)
 # Split straight edges at shared vertices so ordinary T-junctions are not false gaps.
 for a,b,face in edges:
  vector=points[b]-points[a];length2=float(vector@vector)
  if length2<=tolerance**2:continue
  t=(points-points[a])@vector/length2
  distance=np.linalg.norm(points-(points[a]+t[:,None]*vector),axis=1)
  cuts=sorted([(float(t[j]),j) for j in range(len(points)) if -1e-12<=t[j]<=1+1e-12 and distance[j]<=tolerance])
  for (_,u),(_,v) in zip(cuts,cuts[1:]):
   if u!=v and math.dist(vertices[u],vertices[v])>tolerance:incidence[tuple(sorted((u,v)))].append(face)
 result['open_edge_count']=sum(len(faces)==1 for faces in incidence.values())
 result['nonmanifold_edge_count']=sum(len(faces)!=2 or len(set(faces))!=2 for faces in incidence.values() if len(faces)>1)
 graph={i:set() for i in range(len(rings))}
 for faces in incidence.values():
  for face in faces:graph[face].update(set(faces)-{face})
 unseen=set(graph);components=0
 while unseen:
  components+=1;todo=[unseen.pop()]
  while todo:
   node=todo.pop();neighbors=graph[node]&unseen;unseen-=neighbors;todo.extend(neighbors)
 result['component_count']=components
 if result['missing_geometry']:result['label']='Eksik veya desteklenmeyen sınır geometrisi'
 elif result['nonmanifold_edge_count']:
  result.update(status='ambiguous',label='Mükerrer veya çoklu kenar birleşimi var')
 elif result['open_edge_count']:
  result.update(status='open',label='Açık kenarlar bulundu')
 elif components!=1 or len(rings)<4 or np.any(np.ptp(points,axis=0)<=tolerance):
  result.update(status='ambiguous',label='Tek bir üç boyutlu kabuk doğrulanamadı')
 else:result.update(status='matched_edges',label='Desteklenen sınırların kenarları eşleşiyor')
 return result
