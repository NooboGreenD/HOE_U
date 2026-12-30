"""Prepared true pass-through upper-volume arch for W04 manual K02 pilot only.
No map or existing house edits. Source ground-center root; street front +Y.
"""
import bpy as b,math,random,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).parent
KIT=ROOT.parent/'DenseRowKit'
sys.path.insert(0,str(KIT))
import build_dense_houses as house
from build_dense_houses import Mesh,col,trim_window,wall
# Reuse material source/maps EXACT, read-only from verified kit. No regeneration/overwrite.
origmaps=house.maps
def skip_existing(name,base,rough,kind,seed):
 assert all((house.TEX/(name+'_'+k+'.png')).is_file()for k in ('BaseColor','Normal','Roughness'))
house.maps=skip_existing
house.init()
W=6.40;D=8.20;r=2.05;spring=4.25;th=.36;R=r+th;top=6.78;eave=9.72;rise=2.28
id='SM_W04_DensePassThroughArch_C';c=col(id);body=Mesh();tr=Mesh();glass=Mesh();roof=Mesh()
def prism_xz(m,poly,a,d,k):
 n=len(poly);m.add([(x,y,z)for y in(a,d)for x,z in poly],
 [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)],k)
# Continuous stone side piers, rectangular clear width 4.10m up to spring 4.25m.
# Upper sides filled to spandrel top. No ground slab: existing road pavement remains unaltered.
for s in (-1,1):
 body.box('W04_Ashlar',(s*(W/2+r)/2,0,spring/2),(W/2-r,D,spring))
 body.box('W04_Ashlar',(s*(W/2+R)/2,0,(spring+top)/2),(W/2-R,D,top-spring))
# Barrel vault: radial masonry solids span full passage depth 8.20m, physically supported on piers.
# Longitudinal segmented barrel surface and authentic individual voussoir ring.
N=48
for i in range(N):
 a=i*math.pi/N;d=(i+1)*math.pi/N
 poly=[(q*math.cos(t),spring+q*math.sin(t))for q,t in [(r,a),(R,a),(R,d),(r,d)]]
 prism_xz(body,poly,-D/2,D/2,'W04_Ashlar')
# Spandrel from outer arc to solid upper wall below floor. Single continuous body, no fake opaque portal.
for i in range(N):
 a=-R+2*R*i/N;d=-R+2*R*(i+1)/N
 z0=spring+math.sqrt(max(0,R*R-a*a));z1=spring+math.sqrt(max(0,R*R-d*d))
 prism_xz(body,[(a,z0),(d,z1),(d,top),(a,top)],-D/2,D/2,'W04_Ashlar')
# Actual decorative voussoirs at both ends, 17 blocks with tiny mortar seams and slight protrusion.
# No decorative piece intrudes into verified clear rectangular passage.
for side in (-1,1):
 y0,y1=sorted((side*(D/2-.035),side*(D/2+.11)))
 for i in range(17):
  a=(i+.018)*math.pi/17;d=(i+.982)*math.pi/17
  rad=R+.045 if i==8 else R+.025
  poly=[(q*math.cos(t),spring+q*math.sin(t))for q,t in [(r+.012,a),(rad,a),(rad,d),(r+.012,d)]]
  prism_xz(tr,poly,y0,y1,'W04_Ashlar')
 for s in (-1,1):
  x=s*(r+.18)
  for j in range(11):
   h=spring/11;q=(j+.5)*h
   tr.plate('W04_Ashlar',(x,side*(D/2+.04),q),(.32,.23,h-.012),.027)
  # wall lamp support >2.05m off center, fully outside min rectangular envelope ±1.8m.
  x=s*2.39;z=2.58
  tr.beam('W04_Iron',(x,side*D/2,z+.34),(x,side*(D/2+.27),z+.34),.043,.043)
  tr.tube('W04_Iron',(x,side*(D/2+.27),z+.34),(x,side*(D/2+.27),z+.19),.018,n=12)
  tr.plate('W04_Iron',(x,side*(D/2+.27),z),(.20,.20,.07),.016)
  tr.box('W04_Lamp',(x,side*(D/2+.27),z+.10),(.125,.125,.17))
  tr.plate('W04_Iron',(x,side*(D/2+.27),z+.20),(.24,.24,.055),.02)
 # Thick horizontal lintel/floor band and timber posts above arch, no false door.
 tr.box('W04_OakDark',(0,side*(D/2+.025),top+.09),(W-.04,.15,.23))
 for j in range(7):
  x=-W*.44+j*W*.88/6
  tr.box('W04_Oak',(x,side*(D/2+.10),top-.025),(.18,.18,.18))
 openings=[]
 for x in (-1.35,1.35):
  z=top+1.52;ww=1.28;hh=1.54
  openings.append((x-ww/2,x+ww/2,z-hh/2,z+hh/2));trim_window(tr,glass,x,side*(D/2-.035),z,ww,hh,False)
 wall(side,W,D,top,eave,openings,'W04_Lime',body)
 for x in (-W/2+.14,0,W/2-.14):
  tr.box('W04_OakDark',(x,side*D/2,(top+eave)/2),(.22,.15,eave-top))
 for s in (-1,1):
  x=s*(W/2-.14)
  tr.beam('W04_OakDark',(x,side*D/2,top+.32),(x-s*.60,side*D/2,top+1.14),.12,.10)
 tr.box('W04_OakDark',(0,side*(D/2+.03),eave-.12),(W-.04,.16,.22))
# Upper side walls are blind party walls, no glazing into adjacent building. Decorative volume, no interior access.
for s in (-1,1):
 x=s*(W/2-.145)
 body.box('W04_Lime',(x,0,(top+eave)/2),(.29,D-.62,eave-top))
 v=[(x-.145,-D*.5,eave),(x-.145,D*.5,eave),(x-.145,0,eave+rise),(x+.145,-D*.5,eave),(x+.145,D*.5,eave),(x+.145,0,eave+rise)]
 body.add(v,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],'W04_Lime')
 # rain pipe and small eaves braces, entirely on front/back bands, within X boundary.
 for side in (-1,1):
  xx=s*(W/2-.28);tr.tube('W04_Copper',(xx,side*(D/2+.14),.18),(xx,side*(D/2+.14),eave-.10),.043,n=12)
# Visible structural floor deck spanning above barrel (no circulation designed upstairs).
body.box('W04_OakDark',(0,0,top+.12),(W-.58,D-.62,.24))
# Real layered handmade tiles on separate roof; no side overhang.
rng=random.Random(479);Y=D/2+.26
for s in (-1,1):
 def pt(x,t,z=0):return (x,s*Y*(1-t),eave+rise*t+z)
 roof.add([pt(-W/2,0),pt(W/2,0),pt(W/2,1),pt(-W/2,1)],[(0,1,2,3)],'W04_OakDark')
 rows=math.ceil(math.hypot(Y,rise)/.31);cols=math.ceil(W/.32)
 for i in range(rows):
  t0=i/rows;t1=min(1,(i+1.24)/rows)
  for j in range(cols+1):
   x0=max(-W/2,-W/2+(j-.5*(i%2))*W/cols);x1=min(W/2,-W/2+(j+1-.5*(i%2))*W/cols)
   if x1-x0<.04:continue
   zz=.055+rng.uniform(-.009,.008)
   v=[pt(x0+.004,t0,zz),pt(x1-.004,t0,zz),pt(x1-.004,t1,zz),pt(x0+.004,t1,zz)]
   roof.add(v+[(x,y,z-.025)for x,y,z in v],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],'W04_Tile' if rng.random()<.57 else 'W04_Slate')
 roof.box('W04_OakDark',(0,s*Y,eave-.07),(W,.10,.15))
for j in range(math.ceil(W/.28)):
 a=-W/2+j*W/math.ceil(W/.28);d=-W/2+(j+1)*W/math.ceil(W/.28);roof.tube('W04_Slate',(a,0,eave+rise+.055),(d,0,eave+rise+.055),.104,n=12)
roof.plate('W04_Ashlar',(W*.24,-.58,eave+rise-.08),(.57,.68,1.72),.04)
roof.plate('W04_Ashlar',(W*.24,-.58,eave+rise+.81),(.78,.89,.16),.03)
parts=[body.obj(id+'_Shell',(0,0,0),c),tr.obj(id+'_Trim',(0,0,0),c),glass.obj(id+'_Glass',(0,0,0),c),roof.obj(id+'_Roof',(0,0,0),c)]
for p in parts:house.align_wood_uv(p)
def tree(objs):
 vv=[];ff=[]
 for o in objs:
  k=len(vv);vv.extend(o.matrix_world@v.co for v in o.data.vertices);ff.extend(tuple(k+i for i in p.vertices)for p in o.data.polygons)
 return BVHTree.FromPolygons(vv,ff)
T=tree(parts)
count=0
# True full-through ray grid covering declared 3.60 x 4.20m rectangular envelope. 
# Start outside one face, ray through total 8.20m plus decorative jambs, both directions.
for x in [i*.06 for i in range(-30,31)]:
 for j in range(1,71):
  z=j*.06
  for s in (-1,1):
   hit=T.ray_cast((x,s*(D/2+.4),z),(0,-s,0),D+.8)[0]
   assert hit is None,(x,z,s,hit)
   count+=1
# Exact body cross-section boundary at 3.6m/4.2 high and actual crown / spring.
for s in (-1,1):
 p=T.ray_cast((0,0,spring), (s,0,0),2.20)[0]
 assert p is not None and abs(p.x-s*r)<.001,p
p=T.ray_cast((0,0,spring),(0,0,1),3)[0];assert abs(p.z-(spring+r))<.001,p
meta=dict(role='Independent dense-row covered arched passage, manual pilot only',units='m',source_pivot=[0,0,0],source_axis='X across, +Y front, Z up',fbx_axis_forward='-Y',fbx_axis_up='Z',footprint_m=[W,D],minimum_rectangular_clearance_m=[3.6,4.2],actual_straight_opening_width_m=2*r,spring_z_m=spring,actual_crown_z_m=spring+r,passage_depth_m=D,upper_volume='decorative only, no access/stair',no_ground_pavement=True,materials_source='../DenseRowKit/Maps + approved fortress Ashlar',party_walls_blind=True,full_ray_count=count,parts=[])
for ob in parts:
 b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
 f=ROOT/(ob.name+'.fbx')
 b.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
 bounds=[[float(fn(v.co[i]for v in ob.data.vertices))for i in range(3)]for fn in(min,max)]
 assert max(abs(bounds[0][0]),abs(bounds[1][0]))<=W/2+.0002
 meta['parts'].append(dict(name=ob.name,file=f.name,pivot_source_m=[0,0,0],bounds_local_m=bounds,material_slots=[m.name for m in ob.data.materials],vertices=len(ob.data.vertices),polygons=len(ob.data.polygons)))
(ROOT/'manifest.json').write_text(json.dumps(meta,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(ROOT/'DensePassThroughArch_Candidate.blend'),compress=True)
print('TRUE RECTANGULAR THROUGH RAYS PASS',count,meta,flush=True)
