import bpy as b, bmesh,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
root=Path(__file__).parent/'03_Final'
b.ops.wm.open_mainfile(filepath=str(root/'StoneBridge_03.blend'))
sc=b.context.scene;dg=b.context.evaluated_depsgraph_get();info=json.loads((root/'manifest.json').read_text())
vs=[];faces=[]
for n,row in info.items():
 obs=[b.data.objects[q['name']] for q in row['instances']]
 assert len(set(o.data for o in obs))==1
 o=obs[0];bm=bmesh.new();bm.from_mesh(o.data)
 assert all(e.is_manifold for e in bm.edges) and o.data.uv_layers
 assert all(f.calc_area()>1e-10 for f in bm.faces),n
 bm.free()
 for i,dim in enumerate(row['size_m_before_bevel']):
  a=[v.co[i] for v in o.data.vertices]
  assert abs(min(a)+max(a))<.00001 and abs(max(a)-min(a)-dim)<.00001
 for o in obs:
  assert tuple(o.scale)==(1,1,1)
  t=o.evaluated_get(dg);mesh=t.data
  offset=len(vs);vs.extend(t.matrix_world@v.co for v in mesh.vertices)
  faces.extend(tuple(offset+i for i in f.vertices) for f in mesh.polygons)
tree=BVHTree.FromPolygons(vs,faces)
for x in [-6,0,6]:
 for i in range(-13,14):
  for z in [-5.9,-5.015,-4.105]:
   assert tree.ray_cast((x+i*.1,-5.5,z),(0,1,0),11)[0] is None
 p=tree.ray_cast((x,.2,-6.02),(0,0,1),10)[0]
 print('Opening X, crown clear',x,p.z+6.02);assert p.z+6.02>5.09
for x in [-8.9,-6,-3.001,-3,-2.999,-.5,2.999,3,3.001,7.6,8.9]:
 for y in [-2.982,-2.21,-.19,.02,1.9,2.25,2.982]:
  assert tree.ray_cast((x,y,.001),(0,0,1),2.1)[0] is None
  hit=tree.ray_cast((x,y,.02),(0,0,-1),.065)[0]
  assert hit and hit.z>-.041,(x,y,hit)
print('OK',len(info),'unique',sum(len(r['instances'])for r in info.values()),'placed',sum(len(f)-2 for f in faces),'evaluated tris')

from itertools import combinations
objs=[]
for o in b.data.collections['01 Modular stone'].objects:
 t=o.evaluated_get(dg);m=t.data
 v=[t.matrix_world@p.co for p in m.vertices]
 f=[tuple(q.vertices) for q in m.loop_triangles]
 ext=[(min(q[i]for q in v),max(q[i]for q in v))for i in range(3)]
 objs.append((o.name,ext,v,f,BVHTree.FromPolygons(v,f,all_triangles=True)))
def split(p,q):
 n=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
 d=[(v-p[0]).dot(n) for v in q]
 return min(d)<-.00002 and max(d)>.00002
# Strict intersection of open triangle interiors along the shared line of planes.
def penetrates(p,q):
 n=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
 m=(q[1]-q[0]).cross(q[2]-q[0]).normalized()
 axis=n.cross(m).normalized()
 def chord(t,r,N):
  d=[(v-r[0]).dot(N) for v in t];a=[]
  for i in range(3):
   j=(i+1)%3
   if d[i]*d[j]<0:a.append((t[i].lerp(t[j],d[i]/(d[i]-d[j]))-p[0]).dot(axis))
   elif d[i]==0:a.append((t[i]-p[0]).dot(axis))
  return min(a),max(a)
 a,d=chord(p,q,m);c,e=chord(q,p,n)
 return min(d,e)-max(a,c)>.00002
problems=[]
for (n,bb,v,f,tree1),(n2,bb2,v2,f2,tree2) in combinations(objs,2):
 if any(min(u[1],w[1])-max(u[0],w[0])<.00002 for u,w in zip(bb,bb2)):continue
 for a,d in tree1.overlap(tree2):
  p=[v[k]for k in f[a]];q=[v2[k]for k in f2[d]]
  if split(p,q) and split(q,p) and penetrates(p,q):
   problems.append((n,n2));print('Crossing',n,n2,p,q);break
for n in ['Deck','Parapet','ArchSpan']:
 assert info[n]['size_m'][0]==6.
print('Module penetrations',problems);assert not problems
