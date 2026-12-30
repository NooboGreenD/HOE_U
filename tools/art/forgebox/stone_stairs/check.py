import bpy as b,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'StoneStairs_02.blend'))
sc=b.context.scene;dg=b.context.evaluated_depsgraph_get()
manifest=json.loads((root/'manifest.json').read_text())
pts=[];faces=[];clear=10;posts=0
for o in sc.collection.objects:
 t=o.evaluated_get(dg);m=t.data
 v=[t.matrix_world@q.co for q in m.vertices]
 name=o.name.split('.')[0]
 if name in ['Step','Landing']:
  faces.extend([tuple(i+len(pts) for i in f.vertices) for f in m.polygons]);pts.extend(v)
 if name in ['StepCurb','LandingCurb','Terminal','Post','Rail','Transition','Entry','Exit']:
  clear=min(clear,min(abs(q.y) for q in v))
 if name=='Post':
  assert abs(max(q.z for q in v)-(o.location.z-.2)-1.05)<.00001
  posts+=1
tree=BVHTree.FromPolygons(pts,faces)
N=0
for name in ['Step','Landing']:
 for x,_,z,_ in manifest[name]['instances_xyz_m_yaw_deg']:
  for y in [-1.24,-.26,.26,1.24]:
   for dx in [-.15,.15]:
    hit=tree.ray_cast((x+dx,y,6),(0,0,-1))[0]
    assert hit and abs(hit.z-z)<.00001,(x,y,hit)
    N+=1
assert abs(clear-1.25)<.00001 and posts==16
print('OK',N,'rays',2*clear,'width',posts,'post tops +1.05')
