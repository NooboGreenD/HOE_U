from pathlib import Path
import bpy as b,json,math,numpy as np
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent;folder=root/'02_Detail';source=root.parent.parent/'w04/city_tools'
b.ops.wm.open_mainfile(filepath=str(folder/'Wall610.blend'))
manifest=json.loads((folder/'manifest.json').read_text())
def tree(objects):
 v=[];f=[]
 for o in objects:
  if o.type!='MESH':continue
  f.extend([tuple(i+len(v) for i in p.vertices) for p in o.data.polygons]);v.extend([o.matrix_world@q.co for q in o.data.vertices])
 return BVHTree.FromPolygons(v,f)
sc=b.context.scene;sc.view_layers[0].update()
samples={}
for name in manifest:
 o=b.data.objects[name];m=o.data
 if name.startswith('Parapet'):
  assert min(abs(i.co.y) for i in m.vertices)>3.23999
  T=tree([o]);n=0
  for s in (-1,1):
   for j in range(5):
    x=-2.44+j*1.22
    hit=T.ray_cast((x,s*3.54,2),(0,0,-1))[0]
    assert abs(hit.z-1.6)<.00001
    slit=T.ray_cast((x,0,1.22),(0,s,0))[0] is None
    assert slit==(j%2==(1 if name.endswith('A') else 0))
    n+=int(slit)
    if j<4:
     h=T.ray_cast((x+.61,s*3.54,2),(0,0,-1))[0]
     assert abs(h.z-.9)<.00001
  samples[name]=n
 if 'Curve' in name or name.startswith('Foundation'):
  xx={round(v.co.x,5) for v in m.vertices}
  for i in range(25):assert any(abs(u-(i/24-.5)*6.1)<.00002 for u in xx)
  assert max(abs(m.vertices[e.vertices[0]].co.x-m.vertices[e.vertices[1]].co.x) for e in m.edges)<6.1/24+.0001
straight=tree(b.data.collections['Assembly'].objects)
def cast(t,x,y):
 z=t.ray_cast((x,y,28),(0,0,-1))[0]
 assert z and abs(z.z-23.4)<.00005,(x,y,z)
for i in range(4):
 for dx in [-.002,0,.002]:
  for y in [-3.239,-2,0,2,3.239]:cast(straight,-9.15+6.1*i+dx,y)
bend=tree(b.data.collections['Bend test'].objects);R=8*6.10/(math.pi/2)
for i in range(1,8):
 for dx in [-.002,0,.002]:
  a=(i*6.1+dx)/R
  for y in [-3.239,-2,0,2,3.239]:cast(bend,(R-y)*math.sin(a),R-(R-y)*math.cos(a))
print('sockets',samples,'60 straight 105 bend rays')
def load(p):
 b.ops.wm.read_factory_settings(use_empty=True);b.ops.wm.fbx_import(filepath=str(p));return next(o for o in b.context.scene.objects if o.type=='MESH')
def bounds(o):return np.array([[min(v.co[i] for v in o.data.vertices) for i in range(3)],[max(v.co[i] for v in o.data.vertices) for i in range(3)]])
for suffix,old in [('Straight','Proto'),('Curve','CurveProto')]:
 for base in ['Core610','Parapet610']:
  proto=load(source/'TowerPrototypeFBX'/('SM_HOE_Wall_'+base+'_'+old+'.fbx'));B=bounds(proto);print('baseline',base,suffix,B)
  for n,e in manifest.items():
   if n.startswith(base+'_'+suffix):assert np.max(np.abs(B-np.array(e['bounds_local_m'])))<.00001
for name,e in manifest.items():
 m=load(folder/e['fbx']).data
 uv=np.empty(len(m.loops)*2,'f');m.uv_layers[0].data.foreach_get('uv',uv)
 t=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('loops',t)
 a,c,d=uv.reshape(-1,2)[t.reshape(-1,3)].transpose(1,0,2);c-=a;d-=a
 bad=int((abs(c[:,0]*d[:,1]-c[:,1]*d[:,0])<1e-12).sum());print('UV',name,bad)
 assert not bad
print('OK')
