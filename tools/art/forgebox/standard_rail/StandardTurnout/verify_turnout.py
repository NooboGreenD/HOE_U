import bpy as b,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent
manifest=json.loads((root/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True)
def local_bounds(o):
 return np.array([[fn(v.co[i] for v in o.data.vertices) for i in range(3)] for fn in (min,max)])
objects=[]
results={}
for p in manifest['parts']:
 b.ops.wm.fbx_import(filepath=str(root/'FBX'/(p['name']+'.fbx')))
 o=next(o for o in b.context.selected_objects if o.type=='MESH')
 assert o.location.length<.00001
 assert np.max(np.abs(np.array(o.matrix_world)-np.eye(4)))<1e-5
 err=float(np.max(np.abs(local_bounds(o)-(np.array(p['bounds_world_m'])-np.array(p['pivot_m'])))))
 assert err<.00002,(p['name'],err)
 assert set(m.name.split('.')[0] for m in o.data.materials)==set(p['material_slots'])
 assert o.data.uv_layers and len(o.data.polygons)==p['polygons']
 o.location=p['pivot_blender_m'];objects.append(o)
 results[p['name']]=dict(imported_bounds_local_m=local_bounds(o).tolist(),error_m=err,axis_identity=True,UV0=True)
 b.ops.object.select_all(action='DESELECT')
b.context.view_layer.update()
R=150;g=.7525;theta=math.radians(10);L=R*math.sin(theta)
def rail_y(x,s):return R-math.sqrt((R-s*g)**2-x*x)
def tree(objs):
 vv=[];ff=[]
 for o in objs:
  k=len(vv);vv.extend(o.matrix_world@v.co for v in o.data.vertices);ff.extend(tuple(k+i for i in p.vertices)for p in o.data.polygons)
 return BVHTree.FromPolygons(vv,ff)
def hit(t,x,y):
 p=t.ray_cast((x,-y,.45),(0,0,-1))[0];return None if p is None else p.z
# Actual exported stock rail top endpoint pairs at both branch rail heads.
stock=objects[0]
v=np.array([stock.matrix_world@q.co for q in stock.data.vertices]);v[:,1]*=-1
checks=[]
for s in (-1,1):
 for branched in (False,True):
  a=theta if branched else 0
  xc=(R-s*g)*math.sin(a) if branched else L
  yc=R-(R-s*g)*math.cos(a) if branched else s*g
  for d in (-.035,.035):
   expect=np.array([xc-d*math.sin(a),yc+d*math.cos(a),.28])
   e=float(np.min(np.linalg.norm(v-expect,axis=1)))
   assert e<.00002,(s,branched,d,e)
   checks.append(dict(branch=branched,side=s,head_edge_offset_m=d,error_m=e))
# Full wheel tread supported through both poses by actual imported rail surfaces.
poses={}
for diverge in (False,True):
 for o in objects:
  if 'Blade' in o.name:o.rotation_euler.z=-math.radians(manifest['poses']['SM_StdTurnout_BladeStraight']['diverge_yaw_deg']) if diverge else 0
 b.context.view_layer.update();t=tree(objects[:4])
 maxz=.28
 rows=[]
 for s in (-1,1):
  xend=(R-s*g)*math.sin(theta) if diverge else L
  misses=[];sample_count=0;flange_hits=[]
  for x in np.linspace(.001,xend-.015,int(xend/.02)+1):
   x=float(x);y=rail_y(x,s) if diverge else s*g;sample_count+=1
   if not any((z:=hit(t,x,y+dy)) is not None and abs(z-.28)<.0005 for dy in np.linspace(-.060,.060,13)):misses.append(x)
   # Flange corridor check at nominal center and ±12mm within 30mm flange width.
   # Check just full running-rail surfaces, ignore guard/low ties.
   if any((z:=hit(t,x,y-s*.077+dy))is not None and z>.2495 for dy in (-.012,0,.012)):flange_hits.append(x)
  assert len(misses)==0,(diverge,s,misses)
  def spans(a):
   out=[]
   for x in a:
    if out and x-out[-1][-1]<.04:out[-1].append(x)
    else:out.append([x])
   return [[round(q[0],4),round(q[-1],4),len(q)]for q in out]
  rows.append(dict(side=s,tread_samples=sample_count,no_full_tread_misses=True,flange_surface_intersection_spans=spans(flange_hits)))
 poses['diverge' if diverge else 'straight']=rows
results.update(exit_head_edges=checks,selected_pose_reimport=poses)
(root/'verification_roundtrip.json').write_text(json.dumps(results,indent=2))
print('ROUNDTRIP & TREAD PASS',len(objects),max(q['error_m']for q in checks),flush=True)
