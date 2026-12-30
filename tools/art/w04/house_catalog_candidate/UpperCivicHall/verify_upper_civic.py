"""Staged source verification, not executed until exclusive CPU slot. Actual exported FBX geometry checks."""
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
T=trees['Shell'];count=0;gallery_count=0
for rec in m['facade_openings']:
 axis=rec['axis'];side=rec['side'];c,w,bot,spring=rec['holes'];r=w/2
 depth=3.10 if rec['aperture']=='open gallery' else .96
 for i in range(1,10):
  x=c-r+2*r*i/10;top=spring+math.sqrt(max(0,r*r-(x-c)**2))
  for j in range(1,10):
   z=bot+(top-bot)*j/10
   if axis=='Y':a=(x,rec['wall_y_m']+side*.12,z);d=(0,-side,0)
   else:a=(rec['wall_x_m']+side*.12,rec['mapped_local_x_to_y']*x,z);d=(-side,0,0)
   hit=T.ray_cast(a,d,depth)[0];assert hit is None,(rec,a,hit)
   count+=1
   if rec['aperture']=='open gallery':gallery_count+=1
# Stairs actual surfaces on all 112 steps (two stairs × two storeys ×28).
F=trees['FloorsStairs'];step_count=0
for i in range(2):
 z=m['floors_m'][i];delta=m['floors_m'][i+1]-z;rise=delta/28
 for x in (-7.7,7.7):
  for j in range(14):
   for xx,yy,top in [(x-.86,-8.28+(j+.5)*.31,z+(j+1)*rise),(x+.86,-8.28+14*.31-(j+.5)*.31,z+(14+j+1)*rise)]:
    hit=F.ray_cast((xx,yy,top+.035),(0,0,-1),.065)[0]
    assert hit is not None and abs(hit.z-top)<.002,(xx,yy,top,hit)
    step_count+=1
# The exterior structure has the intended unscaled 23.6 ×22.0m footprint.
shell_record=next(p for p in m['parts']if p['name'].endswith('_Shell'))
b0,b1=shell_record['bounds_local_m'];assert abs(b1[0]-b0[0]-23.6)<.002 and abs(b1[1]-b0[1]-22.0)<.002
(ROOT/'verification.json').write_text(json.dumps({'parts':report,'actual_shell_opening_rays':count,'actual_full_gallery_depth_rays':gallery_count,'actual_stair_tread_measurements':step_count,'scope':'Blender actual exported FBX source readback; not Unreal or placement proof'},indent=2))
frozen={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in ROOT.glob('*.fbx')}
(ROOT/'freeze_verified_sha256.json').write_text(json.dumps(frozen,indent=2))
print('UPPER CIVIC FBX REREAD / APERTURES / STAIRS PASS',count,gallery_count,step_count)
