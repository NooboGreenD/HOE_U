import bpy as b,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'IndustrialBridge_02.blend'))
sc=b.context.scene;dg=b.context.evaluated_depsgraph_get()
meshes={};pts=[];faces=[]
for o in sc.collection.objects:
 t=o.evaluated_get(dg);m=t.data
 v=[t.matrix_world@q.co for q in m.vertices]
 meshes[o.name]=v
 if o.name.startswith('Deck'):
  faces.extend([tuple(i+len(pts) for i in f.vertices) for f in m.polygons]);pts.extend(v)
assert len(meshes)==15
tree=BVHTree.FromPolygons(pts,faces)
for x in [-4.94,-2.5,-.001,0,.001,2.5,4.94]:
 for y in [-1.997,-.7,.7,1.997]:
  hit=tree.ray_cast((x,y,.45),(0,0,-1))[0]
  assert hit and abs(hit.z)<.006,(x,y,hit)
clear=min(abs(q.y) for key,v in meshes.items() if not key.startswith('Deck') for q in v if q.z>0)
assert clear>=1.99999,clear
for obj in ['Truss','Deck','PipeSpan','Girders']:
 assert abs(max(q.x for q in meshes[obj]))<1e-5 and abs(min(q.x for q in meshes[obj+'.001']))<1e-5
assert min(q.z for v in meshes.values() for q in v)==-3.5
print('OK 15 placements, clear width',2*clear,'datum -3.50; 28 deck rays, 4 module boundaries')
