import bpy as b,json,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent;m=json.loads((ROOT/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True)
def load(p):
 b.ops.wm.fbx_import(filepath=str(p));o=next(o for o in b.context.selected_objects if o.type=='MESH')
 return o
link=load(ROOT/m['file'])
vs=[link.matrix_world@v.co for v in link.data.vertices]
bb=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)])
err=float(np.max(np.abs(bb-np.array(m['bounds_m']))));assert err<.00002
assert link.location.length<1e-5 and link.data.uv_layers and set(x.name for x in link.data.materials)==set(m['material_slots'])
refs=ROOT.parent.parent/'wagon_preview_export';man=json.loads((refs/'manifest.json').read_text())['Ore']['parts']
body=load(refs/Path(man['Body']['file']).name);Lf=load(refs/Path(man['LinkFront']['file']).name);Lr=load(refs/Path(man['LinkRear']['file']).name)
lp=abs(man['LinkRear']['pivot_ue_cm'][0])/100;rp=abs(man['LinkFront']['pivot_ue_cm'][0])/100
def tree(o,T):return BVHTree.FromPolygons([T@v.co for v in o.data.vertices],[tuple(p.vertices)for p in o.data.polygons])
def T(v):return Matrix.Translation(Vector(v))
def Ry(a):return Matrix.Rotation(a,4,'Z')
checks=[]
for gap in (.25,.30,.45):
 for yl,yr in ((0,0),(-5,5),(5,-5),(-8,8)):
  lpin=Vector((-gap/2,0,.845));rpin=Vector((gap/2,0,.845));RL=Ry(math.radians(yl));RR=Ry(math.radians(yr))
  tL=T(lpin)@RL;tR=T(rpin)@RR
  a=tL@Vector((.061,0,-.261));d=tR@Vector((-.061,0,-.261))
  dx=d-a;phi=math.atan2(dx.y,dx.x);center=(a+d)*.5+Vector((0,0,.261));scale=dx.length/.178
  trans=T(center)@Ry(phi)@Matrix.Diagonal((scale,1,1,1))
  obj=tree(link,trans)
  hits={}
  for n,o,xf in [('L_Ring',Lr,tL),('R_Ring',Lf,tR),('L_Body',body,tL@T((-lp,0,-.845))),('R_Body',body,tR@T((rp,0,-.845)))]:hits[n]=len(obj.overlap(tree(o,xf)))
  checks.append(dict(pin_gap_m=gap,yaw_deg=[yl,yr],actual_lower_bar_gap_m=dx.length,mesh_scale_x=scale,surface_intersections=hits))
(root:=ROOT/'verification.json').write_text(json.dumps(dict(roundtrip='PASS',bounds_error_m=err,checks=checks),indent=2))
assert not any(n for c in checks for n in c['surface_intersections'].values()),checks
print('ALL ACTUAL LOWER BAR SURFACE INTERSECTION TESTS PASS',len(checks),err,flush=True)
