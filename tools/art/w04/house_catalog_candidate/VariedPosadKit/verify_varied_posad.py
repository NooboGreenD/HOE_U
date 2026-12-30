import bpy as b,json,math,numpy as np,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent
manifest=json.loads((ROOT/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True)
report={}
for name,m in manifest.items():
 parts={};shell=None;W,D=m['footprint_m'];minx=1e9;maxx=-1e9
 for p in m['parts']:
  b.ops.wm.fbx_import(filepath=str(ROOT/name/p['file']))
  o=next(o for o in b.context.selected_objects if o.type=='MESH')
  vs=[o.matrix_world@v.co for v in o.data.vertices];bb=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)])
  e=float(np.max(np.abs(bb-np.array(p['bounds_local_m']))));assert e<.00002
  assert o.location.length<1e-5 and o.data.uv_layers and len(o.data.polygons)==p['polygons']
  assert set(q.name.split('.')[0]for q in o.data.materials)==set(p['material_slots'])
  minx=min(minx,bb[0,0]+p['pivot_source_m'][0]);maxx=max(maxx,bb[1,0]+p['pivot_source_m'][0])
  if p['name'].endswith('_Shell'):shell=BVHTree.FromPolygons(vs,[tuple(q.vertices)for q in o.data.polygons])
  parts[p['name']]=dict(roundtrip='PASS',bounds_error_m=e,UV0=True,materials=p['material_slots'],triangles=sum(len(q.vertices)-2 for q in o.data.polygons))
  b.ops.object.select_all(action='DESELECT')
 assert shell
 count=0
 for opening in m['facade_openings']:
  x0,x1,z0,z1=opening['box'];axis=opening['axis'];side=opening['side']
  for i in range(1,6):
   for j in range(1,8):
    x=x0+(x1-x0)*i/6;z=z0+(z1-z0)*j/8
    if axis=='Y':a=(x,side*(D/2+.24),z);dr=(0,-side,0)
    else:a=(W/2+.24,-x,z);dr=(-1,0,0)
    hit=shell.ray_cast(a,dr,.65)[0]
    assert hit is None,(name,opening,a,hit)
    count+=1
 party=0
 for s in (-1,1) if name.endswith('D5') else (-1,):
  for i in range(1,20):
   for j in range(1,12):
    y=-D/2+D*i/20;z=.2+j*.25
    hit=shell.ray_cast((s*(W/2+.2),y,z),(-s,0,0),.55)[0]
    assert hit is not None,(name,s,y,z)
    party+=1
 assert minx>=-W/2-.002,(name,minx)
 if name.endswith('D5'):assert maxx<=W/2+.002,(name,maxx)
 report[name]={'parts':parts,'actual_shell_opening_rays':count,'actual_blind_party_rays':party,'all_local_x_bounds_m':[float(minx),float(maxx)],'scope':'Source actual FBX reimport; not visual/UE gameplay collision proof'}
(ROOT/'verification.json').write_text(json.dumps(report,indent=2))
frozen={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()for p in ROOT.rglob('*.fbx')}
(ROOT/'freeze_verified_sha256.json').write_text(json.dumps(frozen,indent=2))
print('VARIED POSAD ACTUAL FBX ROUNDTRIP + OPENINGS + PARTY BLIND PASS',flush=True)
