"""Independent manual-pilot candidate, not generator. Two nonidentical roof/rhythm units."""
import bpy as b, math, random, json, sys
from pathlib import Path
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parent/'DenseRowKit'))
import build_dense_houses as h
from build_core import Mesh, col
from mathutils import Vector
def merge(dst,src,xf=lambda v:v):
 k=len(dst.v);dst.v.extend(xf(v)for v in src.v);dst.f.extend(tuple(k+i for i in f)for f in src.f);dst.m.extend(src.m);dst.s.extend(src.s)
def gable(m,w,d,e,r,mat):
 # Front/back closed triangles; ridge along depth. Narrow side blind, no overhang at party wall.
 for s in (-1,1):
  y=s*d/2;dy=-s*.31
  v=[(-w/2,y,e),(w/2,y,e),(0,y,e+r),(-w/2,y+dy,e),(w/2,y+dy,e),(0,y+dy,e+r)]
  m.add(v,[(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],mat)
def roof_plane(m,A,B,C,D,rows,cols,rng,material):
 # quad strips from eave A-B to top D-C, real overlapping thin tiles with slight height variance.
 def pt(u,v,dz):return tuple((1-v)*((1-u)*a+u*bb)+v*((1-u)*dd+u*c)+(dz if i==2 else 0)for i,(a,bb,c,dd)in enumerate(zip(A,B,C,D)))
 m.add([A,B,C,D],[(0,1,2,3)],'W04_OakDark')
 for i in range(rows):
  t0=i/rows;t1=min(1,(i+1.24)/rows);offs=.5*(i%2)
  for j in range(cols+1):
   u0=max(0,(j-offs)/cols);u1=min(1,(j+1-offs)/cols)
   if u1-u0<.003:continue
   zz=.055+rng.uniform(-.005,.006);vv=[pt(u0+.001,t0,zz),pt(u1-.001,t0,zz),pt(u1-.001,t1,zz),pt(u0+.001,t1,zz)]
   m.add(vv+[(x,y,z-.025)for x,y,z in vv],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],material if rng.random()<.93 else 'W04_Slate')
def finish_facade(shell,trim,glass,W,D,E,side,doors,windows,finish,beams,shutters=True):
 y=side*D/2;openings=[]
 for x,z,w,hg in doors:
  openings.append((x-w/2,x+w/2,z,z+hg));h.portal(trim,x,y,z,w,hg)
 for x,z,w,hg,sh in windows:
  openings.append((x-w/2,x+w/2,z-hg/2,z+hg/2));h.trim_window(trim,glass,x,y-side*.04,z,w,hg,sh and shutters)
 h.wall(side,W,D,0,E,openings,finish,shell)
 for z in beams:
  trim.box('W04_OakDark',(0,y+side*.025,z),(W-.04,.135,.19))
 for x in (-W/2+.18,W/2-.18):
  trim.box('W04_OakDark',(x,y,(.82+E)/2),(.19,.13,E-.82))
 return openings
def lamp(m,x,y,z,side=1):
 a=(x,y,z);q=(x,y+side*.39,z+.14)
 m.beam('W04_Iron',a,q,.045,.045);m.beam('W04_Iron',(x,y,z-.23),q,.034,.034)
 m.tube('W04_Iron',q,(x,y+side*.39,z-.03),.02,n=12)
 p=(x,y+side*.39,z-.23);m.plate('W04_Iron',(p[0],p[1],p[2]-.16),(.23,.23,.06),.035);m.box('W04_Lamp',p,(.15,.15,.25))
 for i in (-1,1):
  for j in (-1,1):m.box('W04_Iron',(p[0]+i*.08,p[1]+j*.08,p[2]),(.018,.018,.29))
 m.plate('W04_Iron',(p[0],p[1],p[2]+.16),(.25,.25,.07),.04)
def build_corner():
 name='SM_W04_PosadCorner_C4';W=9.20;D=10.4;E=9.50;R=3.12;c=col(name);rng=random.Random(631)
 shell=Mesh();tr=Mesh();glass=Mesh();roof=Mesh();floor=Mesh();doors=[]
 # -X neighbor face exact blind, +X end opens onto lane. Front/rear different rhythm: paired stair lights and single tall bay, not repeated grid.
 shell.box('W04_Ashlar',(-W/2+.145,0,.4),(.29,D-.62,.8));shell.box('W04_Lime',(-W/2+.145,0,(.8+E)/2),(.29,D-.62,E-.8))
 allholes=[]
 specs={1:([(-2.2,.2,1.10,2.24)],[(-.2,1.52,1.16,1.52,True),(2.08,1.52,1.16,1.52,True),(-2.55,4.76,.86,1.66,False),(-1.35,4.76,.86,1.66,False),(1.72,4.83,1.58,1.72,True),(-1.98,7.63,1.03,1.46,True),(1.27,7.63,1.03,1.46,True),(2.79,7.63,.65,1.2,False)]),-1:([(2.0,.2,1.1,2.24)],[(-2.2,1.5,1.18,1.52,True),(-2.6,4.8,1.2,1.55,True),(.12,4.8,1.4,1.60,False),(2.64,4.8,.72,1.52,False),(-.9,7.75,1.5,1.48,True),(2.18,7.75,1.16,1.49,True)])}
 for s,(ds,ws) in specs.items():
  holes=finish_facade(shell,tr,glass,W,D,E,s,ds,ws,'W04_Lime',[3.31,6.41,E-.15]);allholes.extend({'axis':'Y','side':s,'box':v}for v in holes)
  for x,z,w,hg in ds:doors.append(h.door(name+'_Door'+('Front'if s>0 else'Rear'),x,s*(D/2-.085),z,w-.05,hg-.045,c))
  # carved braces in blank strips outside apertures.
  for z in (3.4,6.5):
   tr.beam('W04_OakDark',(-4.37,s*D/2,z+.03),(-3.80,s*D/2,z+.88),.12,.10)
  tr.tube('W04_Copper',(4.20,s*(D/2+.15),.17),(4.20,s*(D/2+.15),E-.12),.048,n=16)
 # Transform end façade local +Y into global +X. Local width D-.62 avoids intersecting corner thickness.
 s2=Mesh();t2=Mesh();g2=Mesh();ws=[(-3.48,1.55,1.02,1.48,True),(-.65,1.55,1.18,1.48,True),(2.69,1.55,1.04,1.46,True),(-2.85,4.85,1.12,1.62,True),(.18,4.85,.88,1.55,False),(2.79,4.84,1.12,1.62,True),(-2.55,7.85,.93,1.35,False),(1.98,7.85,1.20,1.48,True)]
 holes=finish_facade(s2,t2,g2,D-.62,W,E,1,[],ws,'W04_LimeWarm',[3.31,6.41,E-.15])
 for target,src in ((shell,s2),(tr,t2),(glass,g2)):merge(target,src,lambda p:(p[1],-p[0],p[2]))
 allholes.extend({'axis':'X','side':1,'box':v,'transform':'global Y=-local X'} for v in holes)
 gable(shell,W,D,E,R,'W04_Lime')
 # gable framing at front; no fake glass in solid attic. Tiny carved timber ventilation panel only.
 for s in (-1,1):
  y=s*(D/2+.025);tr.beam('W04_OakDark',(-W/2+.085,y,E),(0,y,E+R-.08),.17,.14);tr.beam('W04_OakDark',(0,y,E+R-.08),(W/2-.085,y,E),.17,.14)
  tr.box('W04_OakDark',(0,y,E+1.32),(.19,.12,2.67))
  for x in (-1.6,1.6):tr.beam('W04_OakDark',(x,y,E+.13),(0,y,E+R-1.0),.14,.11)
 lamp(tr,-3.15,D/2,2.45)
 for s in (-1,1):roof_plane(roof,(s*W/2,-D/2-.27,E),(s*W/2,D/2+.27,E),(0,D/2+.27,E+R),(0,-D/2-.27,E+R),18,34,rng,'W04_Slate')
 roof.tube('W04_Slate',(0,-D/2-.27,E+R+.065),(0,D/2+.27,E+R+.065),.09,n=16)
 roof.plate('W04_Ashlar',(-1.45,-2.05,E+R-.12),(.72,.79,2.34),.043);roof.plate('W04_Ashlar',(-1.45,-2.05,E+R+1.05),(.91,.97,.19),.035)
 stairs=[]
 for i in range(2):
  x=(-1 if i==0 else 1)*(W/2-1.12);y=-D*.5+.76;opening=(x-.64,x+.64,y-.12,y+18*.26+.18);stairs.append(opening)
  h.staircase(floor,x,y,.20+i*3.1,3.10)
 for i in range(3):h.box_floor(floor,W,D,.20+i*3.1,stairs[i-1]if i else None)
 return name,c,[shell,tr,glass,roof,floor],doors,dict(footprint_m=[W,D],storeys=3,party_side='-X only',exposed_side='+X',door_clear_m=[1.10,2.24],floor_z_m=[.2,3.3,6.4],roof='front/rear gable ridge Y',facade_openings=allholes,stairs_openings=stairs)
def build_workshop():
 name='SM_W04_PosadWorkshop_D5';W=10.;D=10.;Erear=4.05;Efront=3.52;R=5.75;yc=-1.05;c=col(name);rng=random.Random(721)
 shell=Mesh();tr=Mesh();gl=Mesh();roof=Mesh();floor=Mesh();doors=[]
 specs={1:([(-2.52,.2,2.54,2.63),(.72,.20,2.20,2.43)],[(3.48,1.68,1.05,1.35,True)]),-1:([(2.8,.2,1.10,2.24)],[(-3.15,1.65,1.47,1.42,True),(-.6,1.65,.82,1.32,False)])}
 allholes=[]
 for s,(ds,ws)in specs.items():
  E=Efront if s>0 else Erear
  holes=finish_facade(shell,tr,gl,W,D,E,s,ds,ws,'W04_LimeWarm',[E-.18]);allholes.extend({'axis':'Y','side':s,'box':v}for v in holes)
  # Broad permanent open working bays, rear personnel door separate, no collision faux closure.
  if s<0:doors.append(h.door(name+'_DoorRear',2.8,s*(D/2-.085),.2,1.05,2.195,c))
  else:
   for x,z,w,hg in ds:
    tr.box('W04_OakDark',(x-.5*w-.17,s*D/2+.035,(z+2.85)/2),(.15,.16,2.85-z))
    tr.box('W04_OakDark',(x+.5*w+.17,s*D/2+.035,(z+2.85)/2),(.15,.16,2.85-z))
 # both side neighbors blind, asymmetrical gable actual closed polygon.
 for s in (-1,1):
  x=s*(W/2-.145);shell.box('W04_Ashlar',(x,0,.4),(.29,D-.62,.8))
  a=[(x-.145,-D/2+.31,.8),(x-.145,D/2-.31,.8),(x-.145,D/2-.31,Efront),(x-.145,yc,R),(x-.145,-D/2+.31,Erear)]
  shell.add(a+[(p[0]+.29,p[1],p[2])for p in a],[(0,1,2,3,4),(5,9,8,7,6)]+[(i,(i+1)%5,(i+1)%5+5,i+5)for i in range(5)],'W04_LimeWarm')
 for x in (-4.65,4.65):
  tr.tube('W04_Copper',(x,D/2+.13,.16),(x,D/2+.13,Efront-.09),.043,n=14)
  for z in (1.3,2.7):tr.ring('W04_Iron',(x,D/2+.13,z),0,.05,.009,'z',14)
 lamp(tr,2.52,D/2,2.4);lamp(tr,-4.37,D/2,2.55)
 # sheltered shop awning supported by brackets; irregular silhouette lower than residential row.
 for x in (-4.35,-.65,2.04):
  tr.beam('W04_OakDark',(x,D/2,2.99),(x,D/2+.68,3.06),.11,.12)
  tr.beam('W04_OakDark',(x,D/2,2.73),(x,D/2+.56,3.04),.11,.10)
 roof_plane(roof,(-4.48,D/2+.76,3.07),(2.27,D/2+.76,3.07),(2.27,D/2-.03,3.35),(-4.48,D/2-.03,3.35),4,22,rng,'W04_Tile')
 roof_plane(roof,(-W/2,D/2+.27,Efront),(W/2,D/2+.27,Efront),(W/2,yc,R),(-W/2,yc,R),22,30,rng,'W04_Tile')
 roof_plane(roof,(-W/2,-D/2-.26,Erear),(W/2,-D/2-.26,Erear),(W/2,yc,R),(-W/2,yc,R),15,30,rng,'W04_Tile')
 roof.tube('W04_Slate',(-W/2+.09,yc,R+.06),(W/2-.09,yc,R+.06),.09,n=16)
 roof.plate('W04_Ashlar',(2.98,-1.80,R-.14),(.76,.80,1.72),.04);roof.plate('W04_Ashlar',(2.98,-1.80,R+.72),(.91,.95,.18),.03)
 # Ground floor real slab; compact open storage loft only, deliberately no occupied second floor.
 h.box_floor(floor,W,D,.2)
 x=3.52;y=-D/2+.8;N=18;h.staircase(floor,x,y,.2,3.1)
 # Loft storage platform from y=-3.3..0.85, opening entire stair lane, no obstructing step top.
 floor.box('W04_OakDark',(-.57,-1.22,3.18),(7.63,4.17,.24))
 floor.box('W04_OakDark',(3.95,1.065,3.18),(1.49,1.17,.24))
 floor.beam('W04_OakDark',(-4.35,.86,4.18),(2.65,.86,4.18),.085,.08)
 for x in (-4.35,-2,-.25,2.65):floor.box('W04_OakDark',(x,.86,3.74),(.08,.08,.88))
 return name,c,[shell,tr,gl,roof,floor],doors,dict(footprint_m=[W,D],storeys='ground + storage loft; not dwelling',party_side='both X',door_clear_m=[1.10,2.24],work_bays_clear_m=[[2.54,2.63],[2.20,2.43]],floor_z_m=[.2,3.3],roof='asymmetric catslide ridge X',facade_openings=allholes,stairs_openings=['storage loft, partial platform only'])
def main():
 h.init();b.context.preferences.filepaths.save_version=0
 result={}
 for name,c,parts,doors,meta in [build_corner(),build_workshop()]:
  folder=ROOT/name;folder.mkdir(exist_ok=True)
  objects=[m.obj(name+'_'+suffix,(0,0,0),c)for m,suffix in zip(parts,['Shell','Trim','Glass','Roof','FloorsStairs'])]+doors
  records=[]
  for ob in objects:
   h.align_wood_uv(ob);b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
   p=ob.location.copy();ob.location=(0,0,0);b.context.view_layer.update();f=folder/(ob.name+'.fbx')
   b.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
   lohi=[[float(fx(v.co[i]for v in ob.data.vertices))for i in range(3)]for fx in(min,max)]
   ob.location=p
   records.append(dict(name=ob.name,file=f.name,pivot_source_m=list(p),bounds_local_m=lohi,material_slots=[q.name for q in ob.data.materials],vertices=len(ob.data.vertices),polygons=len(ob.data.polygons)))
  meta.update(parts=records,street_axis='+Y source',origin_m=[0,0,0],source_only=True)
  (folder/'manifest.json').write_text(json.dumps(meta,indent=2));result[name]=meta
  for ob in objects:ob.location.x+=(-5.4 if name.endswith('C4') else 5.4)
 (ROOT/'manifest.json').write_text(json.dumps(result,indent=2))
 b.ops.wm.save_as_mainfile(filepath=str(ROOT/'VariedPosadKit_Candidate.blend'),compress=True)
 print('VARIED POSAD SOURCE DONE, GPU render omitted by coordinator',flush=True)
if __name__=='__main__':main()


