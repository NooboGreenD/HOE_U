"""Prepared original W04 modular building source. Candidate only, not imported to UE.
Run after coordinated Blender slot. Uses common geometry helpers, materials in THIS folder; original W04 and fortress inputs read-only.
"""
import bpy as b,math,random,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
ART=ROOT.parents[2]
sys.path.insert(0,str(ART/'forgebox'/'standard_rail'))
import build_core as bc
from build_core import Mesh,reset,col,setcam,stage_scene
TEX=ROOT/'Maps';TEX.mkdir(exist_ok=True)
def rgb(name,c,rough=.75,metal=0):
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*c,1)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 bc.MATS[name]=m;return m
def image_node(m,path,color,tag,scale=(1,1,1),flip=False):
 nt=m.node_tree;nd=nt.nodes;L=nt.links.new;bs=nd.get('Principled BSDF')
 co=nd.new('ShaderNodeTexCoord');v=nd.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=scale;L(co.outputs['UV'],v.inputs[0])
 node=nd.new('ShaderNodeTexImage');node.image=b.data.images.load(str(path),check_existing=True);node.image.colorspace_settings.name=color;L(v.outputs[0],node.inputs['Vector'])
 if tag=='Normal':
  inp=node.outputs['Color']
  if flip:
   f=nd.new('ShaderNodeVectorMath');f.operation='MULTIPLY_ADD';f.inputs[1].default_value=(1,-1,1);f.inputs[2].default_value=(0,1,0);L(inp,f.inputs[0]);inp=f.outputs[0]
  no=nd.new('ShaderNodeNormalMap');no.inputs['Strength'].default_value=.55;L(inp,no.inputs['Color']);L(no.outputs['Normal'],bs.inputs['Normal'])
 else:L(node.outputs['Color'],bs.inputs[tag])
def maps(name,base,rough,kind,seed):
 n=768;rng=np.random.default_rng(seed);y,x=np.meshgrid(np.linspace(0,1,n,endpoint=False),np.linspace(0,1,n,endpoint=False),indexing='ij')
 def noise(a,d):return bc._noise(x,y,rng,a,d)
 g=noise(5,5);h=noise(23,23);f=noise(100,100);speck=rng.normal(0,.15,(n,n))
 if kind=='plaster':
  # uneven limewash, tiny pores and clustered cracks. Distance to cellular edges warped by several noise scales.
  u=(x+.009*h)*11;v=(y+.009*g)*11;dist1=np.full_like(x,1e9);dist2=dist1.copy()
  for i in range(-1,13):
   for j in range(-1,13):
    d2=(u-(i+rng.random()))**2+(v-(j+rng.random()))**2;mask=d2<dist1;dist2=np.where(mask,dist1,np.minimum(dist2,d2));dist1=np.minimum(dist1,d2)
  crack=np.clip(1-abs(np.sqrt(dist2)-np.sqrt(dist1))/.035,0,1)*np.clip((g+.5*h-.12)*2,0,1)
  worn=np.clip((g+.7*h-.40)*2.1,0,1);val=.075*g+.055*h+.038*f-.17*worn-.24*crack
  color=np.clip(np.array(base)[None,None,:]*(1+val[:,:,None]),0,1);color+=worn[:,:,None]*np.array([.008,-.017,-.022]);height=.006*g+.009*h+.007*f-.018*crack-.018*worn;rv=rough+.035*h+.045*f+.08*worn
 elif kind=='wood':
  grain=noise(4,110);rings=noise(12,48);val=.16*g+.18*grain+.075*rings+.045*f
  color=np.clip(np.array(base)[None,None,:]*(1+val[:,:,None]),0,1);height=.005*g+.013*grain+.007*rings;rv=rough+.05*grain+.04*h
 else:
  val=.15*g+.10*h+.09*f;chip=np.clip((f+.5*h-.65)*1.6,0,1)
  color=np.clip(np.array(base)[None,None,:]*(1+val[:,:,None])+chip[:,:,None]*.024,0,1);height=.004*g+.009*h+.006*f-.008*chip;rv=rough+.035*h+.045*f
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in (0,1)]
 N=np.stack([-dx*8,-dy*8,np.ones_like(dx)],axis=-1);N/=np.linalg.norm(N,axis=2,keepdims=True)
 for tag,arr in [('BaseColor',color),('Roughness',np.repeat(np.clip(rv,.12,.98)[:,:,None],3,2)),('Normal',(N*.5+.5))]:
  p=TEX/(name+'_'+tag+'.png')
  if not p.exists():bc._png_rgb(p,arr)
def pbr(name,texture,c,rough,kind,seed,scale=(1,1,1)):
 maps(texture,c,rough,kind,seed);m=rgb(name,c,rough)
 for tag,cs,ti in [('BaseColor','sRGB','Base Color'),('Roughness','Non-Color','Roughness'),('Normal','Non-Color','Normal')]:
  image_node(m,TEX/(texture+'_'+tag+'.png'),cs,ti,scale)
 return m
def init():
 reset();b.context.preferences.filepaths.save_version=0
 pbr('W04_Lime','LimePlaster',(.58,.50,.40),.84,'plaster',479,(.72,.72,1))
 pbr('W04_LimeWarm','LimeWarm',(.50,.40,.31),.83,'plaster',610,(.72,.72,1))
 pbr('W04_Oak','WeatheredOak',(.23,.17,.12),.76,'wood',2026,(1,1,1))
 pbr('W04_OakDark','OakDark',(.15,.115,.082),.78,'wood',971,(1,1,1))
 pbr('W04_Slate','OldSlate',(.26,.26,.25),.77,'stone',621,(2.3,2.3,1))
 pbr('W04_Tile','OldTile',(.37,.23,.17),.79,'stone',622,(2.3,2.3,1))
 # Reuse actual 03 weathered ashlar tile, no map edits. Original tile reference scale 6.1×4m.
 stone=rgb('W04_Ashlar',(.44,.40,.34),.83)
 src=ART/'forgebox'/'fortress_wall_detail'/'03_WeatheredLookdev'/'Maps'
 image_node(stone,src/'Ashlar_BaseColor.png','sRGB','Base Color',(1/6.1,1/4,1))
 image_node(stone,src/'Ashlar_NormalDX.png','Non-Color','Normal',(1/6.1,1/4,1),True)
 rgb('W04_Iron',(.12,.115,.105),.48,.85);rgb('W04_Copper',(.29,.16,.085),.49,.78)
 glass=rgb('W04_Glass',(.28,.31,.30),.22,.12);bs=glass.node_tree.nodes.get('Principled BSDF');bs.inputs['Alpha'].default_value=.54
 try:glass.surface_render_method='DITHERED'
 except:pass
 lamp=rgb('W04_Lamp',(.78,.45,.16),.32);bs=lamp.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=(.85,.37,.09,1);bs.inputs['Emission Strength'].default_value=.8
def wall(front,W,D,z0,z1,openings,finish,m):
 # front/back real masonry openings, split BOTH X and Z outside actual openings.
 y=front*(D/2-.155)
 xe=sorted({-W/2,W/2,*[q for a,d,_,_ in openings for q in (a,d)]})
 for a,d in zip(xe,xe[1:]):
  mid=(a+d)*.5;holes=sorted((lo,hi)for x,X,lo,hi in openings if x<mid<X)
  at=z0
  for lo,hi in holes+[(z1,z1)]:
   if lo>at:
    for l,h,k in [(at,min(lo,.80),'W04_Ashlar'),(max(at,.80),lo,finish)]:
     if h-l>1e-5:m.box(k,((a+d)/2,y,(l+h)/2),(d-a,.31,h-l))
   at=hi
def trim_window(m,g,x,y,z,w,h,shutter=False):
 # Aperture boundaries, actual frame resting on masonry jambs; separate tinted glazing and inset sills.
 s=1 if y>0 else -1
 for X in (x-w/2,x+w/2):m.box('W04_OakDark',(X,y,z),(.105,.18,h+.14))
 for Z in (z-h/2,z+h/2):m.box('W04_OakDark',(x,y,Z),(w+.11,.18,.11))
 m.box('W04_Oak',(x,y+s*.09,z-h/2-.075),(w+.26,.25,.13))
 for i in range(1,3):m.box('W04_OakDark',(x+w*(i/3-.5),y,z),(.038,.065,h-.09))
 for i in range(1,3):m.box('W04_OakDark',(x,y,z+h*(i/3-.5)),(w-.09,.06,.034))
 g.box('W04_Glass',(x,y-s*.016,z),(w-.09,.022,h-.09))
 if shutter:
  for side in (-1,1):
   X=x+side*(w*.5+.18)
   m.box('W04_Oak',(X,y+s*.08,z),(.28,.07,h))
   for Z in (z-h*.33,z+h*.33):m.box('W04_Iron',(X,y+s*.12,Z),(.27,.025,.048))
def portal(m,x,y,z,w,h):
 s=1 if y>0 else -1
 for X in (x-w*.5-.07,x+w*.5+.07):
  for i in range(math.ceil(h/.31)):
   q=z+i*h/math.ceil(h/.31)
   m.plate('W04_Ashlar',(X,y+s*.025,q+h/(2*math.ceil(h/.31))),(.24,.21,h/math.ceil(h/.31)-.007),.026)
 m.plate('W04_Ashlar',(x,y+s*.035,z+h+.11),(w+.38,.25,.22),.028)
def door(name,x,y,z,w,h,c):
 m=Mesh();s=1 if y>0 else -1
 for i in range(8):m.box('W04_OakDark',(x-w*.5+(i+.5)*w/8,y,z+h/2),(w/8-.004,.086,h))
 for Z in (z+.32,z+h-.32):m.box('W04_Iron',(x,y+s*.053,Z),(w-.12,.022,.07))
 m.ring('W04_Copper',(x+w*.31,y+s*.07,z+1.02),0,.052,.010,'y',22)
 hinge=(x-w*.5,y,z)
 return m.obj(name,hinge,c)
def box_floor(m,W,D,z,opening=None):
 a=-W/2+.31;d=W/2-.31;l=-D/2+.31;r=D/2-.31
 if opening is None:m.box('W04_OakDark',(0,0,z-.12),(d-a,r-l,.24));return
 x,X,y,Y=opening
 for p,q,u,v in [(a,x,l,r),(X,d,l,r),(x,X,l,y),(x,X,Y,r)]:
  if q-p>.001 and v-u>.001:m.box('W04_OakDark',((p+q)/2,(u+v)/2,z-.12),(q-p,v-u,.24))
def staircase(m,x,y0,z0,H,width=1.10):
 N=18;rise=H/N;run=.26;z=z0
 for i in range(N):
  yy=y0+(i+.5)*run;m.box('W04_Oak',(x,yy,z+(i+1)*rise-.045),(width,run-.004,.09))
 for s in (-1,1):
  X=x+s*(width*.5-.055)
  m.beam('W04_OakDark',(X,y0,z0),(X,y0+N*run,z0+H),.16,.22)
  for j in (0,5,10,15,18):m.box('W04_OakDark',(X,y0+j*run,z0+j*rise+.48),(.075,.075,.96))
  m.beam('W04_OakDark',(X,y0,z0+.96),(X,y0+N*run,z0+H+.96),.082,.071)
def build(id,W,D,N,craft=False):
 c=col(id);rng=random.Random(sum(ord(a)for a in id));story=3.10;floor0=.20;E=floor0+N*story;rooflift=2.65 if N==2 else 3.04
 shell=Mesh();tr=Mesh();glass=Mesh();roof=Mesh();inside=Mesh();doors=[]
 finish='W04_LimeWarm' if craft else 'W04_Lime'
 # Side party walls fully blind and exactly flush to width. No overhang or corner ornament across shared side.
 for s in (-1,1):
  x=s*(W/2-.145)
  shell.box('W04_Ashlar',(x,0,.40),(.29,D-.62,.80))
  shell.box(finish,(x,0,(.8+E)/2),(.29,D-.62,E-.8))
  # Closed gable, no side glazing into neighbor.
  v=[(x-.145,-D*.5,E),(x-.145,D*.5,E),(x-.145,0,E+rooflift),(x+.145,-D*.5,E),(x+.145,D*.5,E),(x+.145,0,E+rooflift)]
  shell.add(v,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],finish)
 # Doors and windows, genuine openings. Facade depth on front and rear only.
 yface=D/2
 opens={1:[],-1:[]};win={1:[],-1:[]}
 # ground: residential side entry; workshop broad working opening and independent rear house entry.
 dx=(W*.28 if not craft else W*.28);dw=1.10;dh=2.24
 for side in (-1,1):
  x=dx if side==1 else -dx
  width=dw;opens[side].append((x-width/2,x+width/2,floor0,floor0+dh))
  portal(tr,x,side*yface,floor0,width,dh)
  tr.plate('W04_Ashlar',(x,side*(yface+.17),.05),(width+.26,.33,.10),.025)
  doors.append(door(id+'_Door'+('Front' if side>0 else 'Rear'),x,side*(yface-.085),floor0,width-.05,dh-.045,c))
  if craft and side==1:
   x=-W*.15;ww=3.05;hh=2.35;opens[side].append((x-ww/2,x+ww/2,floor0,floor0+hh));portal(tr,x,yface,floor0,ww,hh);tr.plate('W04_Ashlar',(x,yface+.17,.05),(ww+.26,.33,.10),.025)
  else:
   x=-dx if side==1 else dx;ww=1.72;hh=1.50;z=1.47
   opens[side].append((x-ww/2,x+ww/2,z-hh/2,z+hh/2));win[side].append((x,z,ww,hh,True))
  # living floors consistent scale, 2/3 window bays
  for s in range(1,N):
   for x in (-W*.29,0,W*.29):
    ww=1.30 if N==2 else 1.47;hh=1.58;z=floor0+s*story+1.48
    opens[side].append((x-ww/2,x+ww/2,z-hh/2,z+hh/2));win[side].append((x,z,ww,hh,(s+int(side>0))%2==0 and x!=0))
  wall(side,W,D,0,E,opens[side],finish,shell)
  for x,z,w,h,sh in win[side]:trim_window(tr,glass,x,side*(yface-.04),z,w,h,sh)
  # Thick oak framework, restrained bracing in blank bays, floor beams and peg ends.
  for z in [floor0+story*i for i in range(1,N)]+[E-.13]:
   tr.box('W04_OakDark',(0,side*(yface+.025),z),(W-.04,.135,.23))
   for i in range(8):
    x=-W*.45+i*W*.9/7;tr.box('W04_Oak',(x,side*(yface+.11),z-.11),(.19,.16,.17))
  for x in (-W/2+.14,W/2-.14):
   tr.box('W04_OakDark',(x,side*yface,(.88+E)/2),(.22,.15,E-.88))
   for i in range(1,N):
    a=floor0+i*story;tr.beam('W04_OakDark',(x,side*yface,a+.25),(x-math.copysign(.57,x),side*yface,a+1.02),.12,.10)
  # Eave gutter / downspout near end, remains inside module X.
  x=-W/2+.27
  tr.tube('W04_Copper',(x,side*(yface+.12),.18),(x,side*(yface+.12),E-.12),.045,n=14)
  for z in (1.3,2.6,4.0,5.3,6.6,8.0):
   if z<E-.3:tr.ring('W04_Iron',(x,side*(yface+.12),z),0,.052,.009,'z',14)
 # shop sign, wall lantern hanging bracket and small protected threshold.
 for x in (dx-.85,):
  tr.beam('W04_Iron',(x,yface,2.5),(x,yface+.29,2.55),.042,.042)
  tr.tube('W04_Iron',(x,yface+.28,2.55),(x,yface+.28,2.39),.015,n=10)
  tr.plate('W04_Iron',(x,yface+.28,2.20),(.20,.20,.09),.02)
  tr.box('W04_Lamp',(x,yface+.28,2.31),(.13,.13,.18))
  tr.plate('W04_Iron',(x,yface+.28,2.43),(.23,.23,.055),.02)
 if craft:
  tr.beam('W04_Iron',(-W*.34,yface,2.71),(-W*.34,yface+.57,2.71),.05,.05)
  tr.box('W04_OakDark',(-W*.34,yface+.50,2.52),(.47,.07,.39))
 # Roof actual individually thin overlapping tiles, ridge X, no side overhang in party walls.
 # Each slope from outside eave to ridge, slight varying slate/tile colour without material slot proliferation.
 yend=D/2+.28
 for s in (-1,1):
  def pt(x,t,z=0):return (x,s*yend*(1-t),E+rooflift*t+z)
  roof.add([pt(-W/2,0),pt(W/2,0),pt(W/2,1),pt(-W/2,1)],[(0,1,2,3)],'W04_OakDark')
  length=math.hypot(yend,rooflift);rows=math.ceil(length/.31);cols=math.ceil(W/.32)
  for i in range(rows):
   t0=i/rows;t1=min(1,(i+1.23)/rows)
   for j in range(cols+1):
    offset=(.5*(i%2));x0=max(-W/2,-W/2+(j-offset)*W/cols);x1=min(W/2,-W/2+(j+1-offset)*W/cols)
    if x1-x0<.04:continue
    shift=rng.uniform(-.008,.009);zz=.055+shift
    v=[pt(x0+.004,t0,zz),pt(x1-.004,t0,zz),pt(x1-.004,t1,zz),pt(x0+.004,t1,zz)]
    vv=v+[(x,y,z-.027)for x,y,z in v]
    mat='W04_Tile' if craft and rng.random()<.78 else 'W04_Slate'
    roof.add(vv,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],mat)
  roof.box('W04_OakDark',(0,s*yend,E-.075),(W,.10,.17))
 for j in range(math.ceil(W/.28)):
  x=-W/2+(j+.5)*W/math.ceil(W/.28);roof.tube('W04_Slate',(x-W/math.ceil(W/.28)*.50,0,E+rooflift+.055),(x+W/math.ceil(W/.28)*.50,0,E+rooflift+.055),.105,.105,12)
 chimneyX=W*.25;roof.plate('W04_Ashlar',(chimneyX,-.68,E+rooflift-.1),(.64,.74,2.00),.055);roof.plate('W04_Ashlar',(chimneyX,-.68,E+rooflift+.93),(.84,.93,.18),.035)
 # Real stair floor cut and floors; no faux stair behind closed facade.
 stairs=[]
 for i in range(N-1):
  x=(-1 if i%2==0 else 1)*(W/2-1.10);y=-D*.5+.74; opening=(x-.64,x+.64,y-.12,y+18*.26+.18)
  stairs.append(opening)
  staircase(inside,x,y,floor0+i*story,story)
 for i in range(N):
  box_floor(inside,W,D,floor0+i*story,stairs[i-1] if i>0 else None)
  if i>0:
   a,d,l,r=stairs[i-1];z=floor0+i*story
   for x in (a,d):
    for y in (l,(l+r)/2,r):inside.box('W04_OakDark',(x,y,z+.48),(.06,.06,.96))
    inside.beam('W04_OakDark',(x,l,z+.96),(x,r,z+.96),.07,.06)
 # export independent components later
 shellob=shell.obj(id+'_Shell',(0,0,0),c);trimob=tr.obj(id+'_Trim',(0,0,0),c);glassob=glass.obj(id+'_Glass',(0,0,0),c);roofob=roof.obj(id+'_Roof',(0,0,0),c);insideob=inside.obj(id+'_FloorsStairs',(0,0,0),c)
 return [shellob,trimob,glassob,roofob,insideob]+doors,dict(footprint_m=[W,D],storeys=N,street_axis='+Y source',floor_z_m=[floor0+i*story for i in range(N)],clear_door_m=[1.10,2.24],stair_width_m=1.10,stair_rise_m=story/18,stair_tread_m=.26,party_wall_x_m=[-W/2,W/2],party_walls_blind=True,stairs_openings=stairs,source_origin_m=[0,0,0],art_candidate_not_gameplay_proof=True)
def align_wood_uv(ob):
 # Per connected wooden primitive: grain follows the actual long member, not the global axis.
 me=ob.data;uv=me.uv_layers[0].data;wood={i for i,m in enumerate(me.materials) if m.name.startswith('W04_Oak')}
 if not wood:return
 adj=[[]for v in me.vertices]
 for e in me.edges:
  a,d=e.vertices;adj[a].append(d);adj[d].append(a)
 seen=set();axes={}
 needed={v for p in me.polygons if p.material_index in wood for v in p.vertices}
 for i in needed:
  if i in seen:continue
  stack=[i];vs=[];seen.add(i)
  while stack:
   j=stack.pop();vs.append(j)
   for q in adj[j]:
    if q not in seen:seen.add(q);stack.append(q)
  points=np.array([me.vertices[k].co[:] for k in vs]);pts=points-points.mean(axis=0)
  _,_,vt=np.linalg.svd(pts,full_matrices=False);axis=Vector(vt[0].tolist())
  for k in vs:axes[k]=axis
 for p in me.polygons:
  if p.material_index not in wood:continue
  v=axes[p.vertices[0]];n=p.normal;u=v-n*v.dot(n)
  if u.length<.05:continue # actual end face retains original planar UV
  u.normalize();w=n.cross(u).normalized()
  for l in p.loop_indices:
   q=me.vertices[me.loops[l].vertex_index].co;uv[l].uv=(q.dot(u),q.dot(w))
def generate():
 init();sets=[];manifest={}
 for id,w,d,n,craft in [('SM_W04_DenseResidence_A',8.5,10.5,2,False),('SM_W04_DenseCraftHome_B',9.5,11.2,3,True)]:
  parts,meta=build(id,w,d,n,craft);folder=ROOT/id;folder.mkdir(exist_ok=True)
  m=[]
  for ob in parts:
   align_wood_uv(ob)
   b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
   p=ob.location.copy();ob.location=(0,0,0);b.context.view_layer.update()
   f=folder/(ob.name+'.fbx')
   b.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
   lohi=[[float(fx(v.co[i]for v in ob.data.vertices))for i in range(3)]for fx in(min,max)]
   ob.location=p
   m.append(dict(name=ob.name,file=f.name,pivot_source_m=list(p),bounds_local_m=lohi,material_slots=[q.name for q in ob.data.materials],vertices=len(ob.data.vertices),polygons=len(ob.data.polygons)))
  meta['parts']=m;(folder/'manifest.json').write_text(json.dumps(meta,indent=2));manifest[id]=meta
  sets.append(parts)
 (ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2))
 # Visual studio only: two adjacent prototypes kept separate; actual source mesh positions.
 for i,parts in enumerate(sets):
  offset=(-4.75 if i==0 else 4.25)
  for ob in parts:ob.location.x+=offset
 cam=stage_scene(20,rail=False);b.data.objects['STUDIO_FLOOR'].location.z=.32
 sc=b.context.scene;sc.render.resolution_x=1440;sc.render.resolution_y=920
 setcam(cam,(17,23,15),(0,0,5.5),24);b.ops.wm.save_as_mainfile(filepath=str(ROOT/'DenseRowKit_Candidate.blend'),compress=True)
 if '--no-render' in sys.argv:
  print('DENSE ROW SOURCE ONLY, render skipped',flush=True);return
 for name,pos,tgt,scale in [('street',(14,28,12),(0,0,5.5),23),('rear',(-14,-28,13),(0,0,5.5),23),('roof',(8,5,33),(0,0,5),23),('front',(0,30,7),(0,0,6),21)]:
  setcam(cam,pos,tgt,scale);sc.render.filepath=str(ROOT/(name+'.png'));b.ops.render.render(write_still=True)
 print('DENSE ROW CANDIDATE SOURCE GENERATED',flush=True)
if __name__=='__main__':generate()



