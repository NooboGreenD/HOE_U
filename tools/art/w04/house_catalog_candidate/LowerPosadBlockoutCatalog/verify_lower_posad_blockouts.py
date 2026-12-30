"""Staged actual FBX readback and source geometry checks. No execution until CPU slot."""
import bpy as b,json,math,numpy as np,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent;manifest=json.loads((ROOT/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True);result={}
for ID,m in manifest.items():
 W,D=m['footprint_m'];parts={};trees={};minx=1e9;maxx=-1e9;vsall=[];fsall=[]
 for rec in m['parts']:
  b.ops.wm.fbx_import(filepath=str(ROOT/ID/rec['file']));ob=next(o for o in b.context.selected_objects if o.type=='MESH')
  vs=[ob.matrix_world@v.co for v in ob.data.vertices];fs=[tuple(q.vertices)for q in ob.data.polygons]
  bb=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)]);err=float(np.max(np.abs(bb-np.array(rec['bounds_local_m']))))
  assert err<.00002 and ob.location.length<1e-5 and ob.data.uv_layers and len(ob.data.polygons)==rec['polygons']
  assert set(q.name.split('.')[0]for q in ob.data.materials)==set(rec['materials'])
  minx=min(minx,bb[0,0]+rec['pivot_source_m'][0]);maxx=max(maxx,bb[1,0]+rec['pivot_source_m'][0])
  tag=rec['name'].removeprefix(ID+'_');trees[tag]=BVHTree.FromPolygons(vs,fs)
  if tag in ('Shell','Trim','FloorsStairs'):
   j=len(vsall);vsall.extend(vs);fsall.extend(tuple(j+k for k in f)for f in fs)
  parts[rec['name']]={'actual_FBXReread':'PASS','bounds_error_m':err,'UV0':True,'triangles':sum(len(f)-2 for f in fs),'pivot_m':rec['pivot_source_m']}
  b.ops.object.select_all(action='DESELECT')
 T=trees['Shell'];nr=0;nb=0;ns=0
 for v in m['window_and_door_voids']:
  x0,x1,z0,z1=v['box'];s=v['side']
  for i in range(1,6):
   for j in range(1,8):
    xx=x0+(x1-x0)*i/6;z=z0+(z1-z0)*j/8
    if v['axis']=='Y':a=(xx,s*(D/2+.20),z);d=(0,-s,0)
    else:a=(W/2+.20,v['map_sign']*xx,z);d=(-1,0,0)
    hit=T.ray_cast(a,d,.53)[0];assert hit is None,(ID,v,a,hit)
    nr+=1
 for s in(-1,1) if m['party_wall_contract']=='Both X blind' else(-1,):
  for i in range(1,20):
   for j in range(1,12):
    yy=-D/2+D*i/20;zz=.2+j*.25
    hit=T.ray_cast((s*(W/2+.2),yy,zz),(-s,0,0),.55)[0];assert hit is not None,(ID,s,yy,zz)
    nb+=1
 assert minx>=-W/2-.002,(ID,minx)
 if m['party_wall_contract']=='Both X blind':assert maxx<=W/2+.002,(ID,maxx)
 F=trees['FloorsStairs'];ST=m['story_height_m']
 for i,q in enumerate(m['stairs_reserve_m']):
  x=(q[0]+q[1])/2;y=q[2]+.12;z=m['floor_levels_m'][i]
  for j in range(18):
   yy=y+(j+.5)*.26;top=z+(j+1)*ST/18
   hit=F.ray_cast((x,yy,top+.035),(0,0,-1),.065)[0];assert hit is not None and abs(hit.z-top)<.002,(ID,x,yy,top,hit)
   ns+=1
 through=0
 if 'clear_carriage_passage_m'in m:
  Tfull=BVHTree.FromPolygons(vsall,fsall);left=-W/2+.31
  for i in range(1,25):
   for j in range(1,26):
    x=left+2.4*i/25;z=2.6*j/26
    for s in(-1,1):
     hit=Tfull.ray_cast((x,s*(D/2+.24),z),(0,-s,0),D+.48)[0]
     assert hit is None,(ID,x,z,hit);through+=1
 result[ID]={'parts':parts,'actual_shell_opening_rays':nr,'actual_blind_party_rays':nb,'actual_stair_treads':ns,'actual_full_passage_rays':through,'all_local_x_bounds_m':[float(minx),float(maxx)],'scope':'Actual source FBX geometry; not finished interior, UE collision/visual or placement proof'}
(ROOT/'verification.json').write_text(json.dumps(result,indent=2))
frozen={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in ROOT.rglob('*.fbx')}
(ROOT/'freeze_verified_sha256.json').write_text(json.dumps(frozen,indent=2))
print('LOWER POSAD SIX BLOCKOUT FBX SOURCE VERIFY PASS',len(frozen),flush=True)
