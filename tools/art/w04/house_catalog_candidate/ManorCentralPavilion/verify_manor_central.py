"""Staged readback, not executed. Exact structural dimensions, openings, stairs, and wing interface source evidence."""
import bpy as b,json,math,numpy as np,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent;m=json.loads((ROOT/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True)
report={};trees={}
for p in m['parts']:
 b.ops.wm.fbx_import(filepath=str(ROOT/p['file']))
 ob=next(o for o in b.context.selected_objects if o.type=='MESH')
 vs=[ob.matrix_world@v.co for v in ob.data.vertices]
 bb=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)])
 e=float(np.max(np.abs(bb-np.array(p['bounds_local_m']))));assert e<.00002
 assert ob.location.length<1e-5 and ob.data.uv_layers and len(ob.data.polygons)==p['polygons']
 assert set(q.name.split('.')[0]for q in ob.data.materials)==set(p['materials'])
 trees[p['name'].removeprefix(m['name']+'_')]=BVHTree.FromPolygons(vs,[tuple(q.vertices)for q in ob.data.polygons])
 report[p['name']]={'actual_FBXReread':'PASS','bounds_error_m':e,'UV0':True,'pivot_source_m':p['pivot_source_m'],'triangles':sum(len(q.vertices)-2 for q in ob.data.polygons)}
 b.ops.object.select_all(action='DESELECT')
T=trees['Shell'];n=0;ni=0;ng=0;nw=0
for rec in m['apertures']+m['interior_room_apertures']:
 axis,side,surface,q=rec['axis'],rec['side'],rec['surface_m'],rec['opening'];cx,w,base,sp=q;r=w/2
 interior=rec['kind'].startswith('interior');gallery=rec['kind']=='open loggia';wing=rec['kind']=='wing connector'
 depth=(2.98 if gallery else .67 if rec['kind']=='inner entry' else .43 if interior else .70)
 for i in range(1,10):
  x=cx-r+2*r*i/10;top=sp+math.sqrt(max(0,r*r-(x-cx)**2))
  for j in range(1,10):
   z=base+(top-base)*j/10
   if axis=='Y':a=(x,surface+side*.10,z);d=(0,-side,0)
   else:a=(surface+side*.10,rec['map_sign']*x+rec.get('map_offset_y',0),z);d=(-side,0,0)
   hit=T.ray_cast(a,d,depth)[0];assert hit is None,(rec,a,hit)
   n+=1;ni+=int(interior);ng+=int(gallery);nw+=int(wing)
# Exact manufactured shell rectangle (no geometry rescaling).
shell=next(p for p in m['parts']if p['name'].endswith('_Shell'));lo,hi=shell['bounds_local_m']
assert abs(hi[0]-lo[0]-24)<.002 and abs(hi[1]-lo[1]-20)<.002
# Actual step tops, one ray at each tread center; both return flights measured independently.
F=trees['FloorsStairs'];ns=0
for i,N in enumerate([30,28]):
 z=m['floor_levels_m'][i];delta=m['floor_levels_m'][i+1]-z;r=delta/N;half=N//2
 y0=-.60;y1=y0-half*.32
 for j in range(half):
  for xx,yy,top in [(0,y0-(j+.5)*.32,z+(j+1)*r),(-2.52,y1+(j+.5)*.32,z+(half+j+1)*r),(2.52,y1+(j+.5)*.32,z+(half+j+1)*r)]:
   hit=F.ray_cast((xx,yy,top+.035),(0,0,-1),.065)[0];assert hit is not None and abs(hit.z-top)<.002,(xx,yy,top,hit);ns+=1
 r=delta/28
 for j in range(14):
  for xx,yy,top in [(8.90-.86,-8.08+(j+.5)*.31,z+(j+1)*r),(8.90+.86,-8.08+14*.31-(j+.5)*.31,z+(14+j+1)*r)]:
   hit=F.ray_cast((xx,yy,top+.035),(0,0,-1),.065)[0];assert hit is not None and abs(hit.z-top)<.002,(xx,yy,top,hit);ns+=1
# Exact leaf pivots and geometry: determine that each source local hinge starts near an edge, not its center.
doors=[p for p in m['parts']if '_Door' in p['name']]
for p in doors:
 lo,hi=p['bounds_local_m'];axis=1 if 'Wing' in p['name'] else 0
 assert min(abs(lo[axis]),abs(hi[axis]))<.09,(p['name'],lo,hi)
(ROOT/'verification.json').write_text(json.dumps({'parts':report,'actual_shell_aperture_rays':n,'actual_interior_room_aperture_rays':ni,'actual_full_loggia_depth_rays':ng,'actual_wing_interface_aperture_rays':nw,'actual_stair_tread_measurements':ns,'doors':len(doors),'scope':'Actual source FBX geometry; not Unreal collision, gameplay or placement proof'},indent=2))
frozen={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in ROOT.glob('*.fbx')}
(ROOT/'freeze_verified_sha256.json').write_text(json.dumps(frozen,indent=2))
print('MANOR SOURCE FBX REREAD / APERTURES / STAIRS / HINGES PASS',n,ni,ng,nw,ns)

