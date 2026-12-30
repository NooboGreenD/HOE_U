import bpy as b,math,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent
manifest=json.loads((ROOT/'manifest.json').read_text())
orig=json.loads((ROOT.parent/'Locomotive_232'/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True)
P=manifest['parts'][0]
b.ops.wm.fbx_import(filepath=str(ROOT/'FBX'/(P['name']+'.fbx')))
o=next(o for o in b.context.selected_objects if o.type=='MESH')
lohi=np.array([[fn(v.co[i]for v in o.data.vertices)for i in range(3)]for fn in(min,max)])
err=float(np.max(np.abs(lohi-np.array(P['bounds_world_m']))))
assert err<.00002
assert np.max(np.abs(np.array(o.matrix_world)-np.eye(4)))<1e-5
assert o.data.uv_layers and set(m.name for m in o.data.materials)==set(P['material_slots'])
assert len(o.data.polygons)==P['polygons']
b.ops.wm.open_mainfile(filepath=str(ROOT/'Locomotive_232_SaddleRefinement.blend'))
b.context.view_layer.update()
addon=b.data.objects[P['name']]
def make_tree(o,T=None):
 T=T or o.matrix_world
 return BVHTree.FromPolygons([T@v.co for v in o.data.vertices],[tuple(p.vertices)for p in o.data.polygons])
A=make_tree(addon);tests=[]
def check(name,T,phase):
 ob=b.data.objects[name];tree=make_tree(ob,T);hits=len(A.overlap(tree))
 tests.append(dict(part=name,phase=phase,intersections=hits))
 assert not hits,(name,phase,hits)
def trans(v):return Matrix.Translation(Vector(v))
def rotate(axis,a):return Matrix.Rotation(a,4,axis)
# Drivers: actual full 360 swept sample. Connecting rods translated and rotated using fixed slider target.
for i in range(36):
 a=2*math.pi*i/36
 ry=rotate('Y',a)
 for wheel in orig['driving_axles']:
  ob=b.data.objects[wheel['part']];check(ob.name,trans(wheel['center_m'])@ry,a)
 for rod in orig['rods']:
  ob=b.data.objects[rod['part']];p=Vector(rod['pin_base_m'])
  ax=(1.2 if 'Connecting' in ob.name else -3.)
  axle=Vector((ax,p.y,.82));new=axle+ry.to_3x3()@(p-axle)
  if 'Connecting' not in ob.name:
   check(ob.name,trans(new),a);continue
  q=Vector(rod['idle_crosshead_m']);d=q-p;L=math.hypot(d.x,d.z)
  h=q.z-new.z
  if abs(h)>L:raise ValueError((ob.name,h,L))
  dx=math.sqrt(max(0,L*L-h*h))
  delta=math.atan2(d.z,d.x)-math.atan2(h,dx)
  check(ob.name,trans(new)@rotate('Y',delta),a)
# Front/rear bogie transforms: simultaneous yaw and grade pitch conservative ±5°,±2°.
for bg in orig['bogies']:
 pivot=Vector(bg['pivot_m'])
 for yaw in (-5,0,5):
  for pitch in (-2,0,2):
   T=trans(pivot)@rotate('Z',math.radians(yaw))@rotate('Y',math.radians(pitch))@trans(-pivot)
   for name in [bg['name']]+bg['wheel_names']:
    ob=b.data.objects[name];check(name,T@ob.matrix_world,[yaw,pitch])
result=dict(roundtrip='PASS',bounds_local_m=lohi.tolist(),bounds_max_error_m=err,axis_identity=True,UV0=True,materials=P['material_slots'],dynamic_intersection_tests=len(tests),dynamic_intersections=sum(q['intersections']for q in tests),driver_samples_per_full_rotation=36,bogie_yaw_deg=[-5,0,5],bogie_pitch_deg=[-2,0,2],scope='Sampled triangle intersections on exported additive geometry vs actual moving source parts. Not physics/collision acceptance.')
(ROOT/'verification.json').write_text(json.dumps(result,indent=2))
print('SADDLE VERIFIED',result,flush=True)
