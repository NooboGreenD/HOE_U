import bpy as b,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent
manifest=json.loads((root/'manifest.json').read_text())
results={}
for name,m in manifest.items():
 b.ops.wm.read_factory_settings(use_empty=True)
 W,D=m['footprint_m'];N=m['storeys'];result={};objs={}
 for p in m['parts']:
  b.ops.wm.fbx_import(filepath=str(root/name/p['file']))
  o=next(o for o in b.context.selected_objects if o.type=='MESH')
  vs=[o.matrix_world@v.co for v in o.data.vertices]
  bounds=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)])
  e=float(np.max(np.abs(bounds-np.array(p['bounds_local_m']))))
  assert e<.00002,(p['name'],e)
  assert o.location.length<1e-5 and o.data.uv_layers
  assert [m.name.split('.')[0]for m in o.data.materials]==[x.split('.')[0]for x in p['material_slots']]
  assert len(o.data.polygons)==p['polygons']
  o.location=p['pivot_source_m'];objs[p['name']]=o
  result[p['name']]=dict(roundtrip='PASS',bounds_error_m=e,UV0=True)
  b.ops.object.select_all(action='DESELECT')
 b.context.view_layer.update()
 shell=objs[name+'_Shell']
 def tree(o):return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices)for p in o.data.polygons])
 T=tree(shell)
 # Side party walls planar and continuous for wall body, window-free.
 for s in (-1,1):
  for y in np.linspace(-D/2+.5,D/2-.5,13):
   for z in np.linspace(.10,m['floor_z_m'][-1]+3.0,10):
    p=T.ray_cast((s*(W/2+.10),float(y),float(z)),(-s,0,0),.35)[0]
    assert p is not None and abs(p.x-s*W/2)<.0001,(name,y,z,s)
 # Assert actual window/door void in shell only (door/frames separately).
 openings=0
 for side in (-1,1):
  x=side*W*.28
  for z in (.35,1.05,2.1):
   q=T.ray_cast((x,side*(D/2+.15),z),(0,-side,0),.7)[0]
   assert q is None,(name,'door',side,z,q)
  openings+=1
  for lev in range(1,N):
   for x in (-W*.29,0,W*.29):
    z=.20+lev*3.10+1.48
    q=T.ray_cast((x,side*(D/2+.15),z),(0,-side,0),.7)[0]
    assert q is None,(name,'window',side,lev,x,q)
    openings+=1
 # Party plane bounds all parts except door pivot applied; roof and trims stay inside exact X width.
 allx=[abs((o.matrix_world@q.co).x)for o in objs.values()for q in o.data.vertices]
 assert max(allx)<=W/2+.0002,(name,max(allx),W)
 # floor/stair exact riser/tread ray samples. Test walkline x center, rising top surfaces.
 F=tree(objs[name+'_FloorsStairs']); tests=[]
 for i,op in enumerate(m['stairs_openings']):
  x=(op[0]+op[1])/2;y0=op[2]+.12;z0=m['floor_z_m'][i]
  for j in range(18):
   y=y0+(j+.5)*.26;z=z0+(j+1)*m['stair_rise_m']
   p=F.ray_cast((x,y,z+.09),(0,0,-1),.18)[0]
   assert p is not None and abs(p.z-z)<.001,(name,i,j,p,z)
   tests.append([i,j,float(p.z)])
 results[name]=dict(parts=result,party_side_ray_count=260,actual_door_window_voids=openings,max_abs_source_x_m=max(allx),stair_step_ray_count=len(tests),stairs_rise_m=m['stair_rise_m'],scope='geometry-only, no UE/PIE, no dynamic collision test')
 print(name,'PASS',len(result),openings,len(tests),flush=True)
(root/'verification.json').write_text(json.dumps(results,indent=2))
print('DENSE ROW SOURCE REIMPORT AND BASIC CLEARANCE PASS',flush=True)
