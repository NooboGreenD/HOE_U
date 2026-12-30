import bpy as b,json,math,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent;m=json.loads((ROOT/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True)
vv=[];ff=[];report={}
for p in m['parts']:
 b.ops.wm.fbx_import(filepath=str(ROOT/p['file']))
 o=next(o for o in b.context.selected_objects if o.type=='MESH')
 vs=[o.matrix_world@v.co for v in o.data.vertices];bb=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)])
 e=float(np.max(np.abs(bb-np.array(p['bounds_local_m']))));assert e<.00002
 assert o.location.length<1e-5 and o.data.uv_layers and len(o.data.polygons)==p['polygons']
 assert set(m.name.split('.')[0]for m in o.data.materials)==set(p['material_slots'])
 k=len(vv);vv.extend(vs);ff.extend(tuple(k+i for i in q.vertices)for q in o.data.polygons)
 report[p['name']]=dict(roundtrip='PASS',bounds_error_m=e,origin_m=[0,0,0],UV0=True)
 b.ops.object.select_all(action='DESELECT')
T=BVHTree.FromPolygons(vv,ff);D=m['passage_depth_m'];count=0
for i in range(-30,31):
 x=i*.06
 for j in range(1,71):
  z=j*.06
  for s in (-1,1):
   hit=T.ray_cast((x,s*(D/2+.4),z),(0,-s,0),D+.8)[0]
   assert hit is None,(x,z,s,hit)
   count+=1
for s in (-1,1):
 hit=T.ray_cast((0,0,4.25),(s,0,0),2.20)[0]
 assert hit is not None and abs(hit.x-s*2.05)<.001
p=T.ray_cast((0,0,4.25),(0,0,1),3)[0];assert abs(p.z-6.30)<.001
(ROOT/'verification.json').write_text(json.dumps(dict(parts=report,actual_reimport_clear_through_rays=count,minimum_rectangular_clearance_m=[3.6,4.2],actual_straight_opening_width_m=4.1,spring_z_m=4.25,crown_z_m=p.z,scope='actual source FBX geometry; no UE collision or PIE proof'),indent=2))
print('ARCH ACTUAL FBX ROUNDTRIP + FULL THROUGHPATH PASS',count,flush=True)
