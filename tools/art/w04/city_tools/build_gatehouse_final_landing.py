import bpy,bmesh,math,sys,os,json
from mathutils import Vector
root=sys.argv[sys.argv.index("--")+1]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
parts=[];roof=[]
def solid(poly,y0,y1,dest=None):
 if dest is None:dest=parts
 n=len(poly);v=[(y0,x,z) for x,z in poly]+[(y1,x,z) for x,z in poly]
 f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 dest.append((v,f))
def box(x0,x1,y0,y1,z0,z1,dest=None):
 if x1>x0 and y1>y0 and z1>z0:solid([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],y0,y1,dest)
def wedge(cx,cy,ri,ro,a0,a1,z0,z1):
 v=[];f=[]
 for j in range(5):
  a=a0+(a1-a0)*j/4
  for r,z in [(ri,z0),(ro,z0),(ro,z1),(ri,z1)]:v.append((cy+r*math.sin(a),cx+r*math.cos(a),z))
 for j in range(4):
  k=4*j;l=k+4;f += [(k,l,l+1,k+1),(k+1,l+1,l+2,k+2),(k+2,l+2,l+3,k+3),(k+3,l+3,l,k)]
 f += [(0,1,2,3),(19,18,17,16)]
 parts.append((v,f))
def beam(a,b,w=.10):
 # positions in wall/approach axes; convert to Blender
 a=Vector((a[1],a[0],a[2]));b=Vector((b[1],b[0],b[2]));d=(b-a).normalized()
 s=d.cross(Vector((0,0,1)))
 if s.length<.001:s=Vector((1,0,0))
 s.normalize();s *= w/2;u=d.cross(s).normalized()*w/2
 v=[tuple(p+q) for p in (a,b) for q in (-s-u,s-u,s+u,-s+u)]
 parts.append((v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]))
H=17.55;deck=23.4;top=29.0;R=6;D=13.29;half=17.5;spring=7.5
# Arched main passage (12 m clear), solid masonry above it up to mezzanine
for i in range(48):
 x0=-R+2*R*i/48;x1=-R+2*R*(i+1)/48
 z0=spring+math.sqrt(max(0,R*R-x0*x0));z1=spring+math.sqrt(max(0,R*R-x1*x1))
 solid([(x0,z0),(x1,z1),(x1,H),(x0,H)],-D,D)
# Two wing chambers, side passages connect guardrooms to vehicle tunnel
for side in (-1,1):
 def wing(a,b,y0,y1,z0,z1,dest=None):
  x0,x1=sorted((side*a,side*b));box(x0,x1,y0,y1,z0,z1,dest)
 wing(6,half,-D,D,-18,0)
 # tunnel-side jamb, open guardroom door at street level
 for y0,y1 in [(-D,-1.7),(1.7,D)]:wing(6,7.15,y0,y1,0,H)
 wing(6,7.15,-1.7,1.7,3.2,H)
 # stone facade and outside flank; accessible wall-level portal
 for y0,y1 in [(-D,-D+1.1),(D-1.1,D)]:wing(6,half,y0,y1,0,top)
 wing(16.35,half,-D,D,0,deck)
 for y0,y1 in [(-D,-3.15),(3.15,D)]:wing(16.35,half,y0,y1,deck,top)
 wing(16.35,half,-3.15,3.15,deck+3.6,top)
 # lower and upper stair landings; mid floor links central chamber
 wing(7.15,16.35,-D+1.15,3.4,H-.35,H)
 
 # rail across exposed outer landing edge, leaving stair entry gap
 # helical stairs: four revolutions, 144 uniform 16.25cm risers.
 cx=side*11.5;cy=6.9;ri=.95;ro=3.0;N=144;rise=deck/N
 # central masonry support
 wedge(cx,cy,.001,.87,0,math.pi/2,0,deck)
 wedge(cx,cy,.001,.87,math.pi/2,math.pi,0,deck)
 wedge(cx,cy,.001,.87,math.pi,1.5*math.pi,0,deck)
 wedge(cx,cy,.001,.87,1.5*math.pi,2*math.pi,0,deck)
 for i in range(N+36 if side<0 else N):
  a=-math.pi/2+i*2*math.pi/36;b=a+2*math.pi/36
  z=(i+1)*rise if i<N else deck+(i-N+1)*(top+.55-deck)/36
  wedge(cx,cy,ri,ro,a-.004,b+.004,z-.20,z)
  for rad in (ri+.05,ro-.04):
   # omit rails immediately at the south landing on exit levels
   if rad>2.0 and i in (0,105,106,107,108,109,110,141,142,143,177,178,179):continue
   p=(cx+rad*math.cos(a),cy+rad*math.sin(a),z)
   q=(cx+rad*math.cos(b),cy+rad*math.sin(b),z+(rise if i<N else (top+.55-deck)/36))
   beam(p,(p[0],p[1],p[2]+1.05),.09)
   beam((p[0],p[1],p[2]+1.05),(q[0],q[1],q[2]+1.05),.11)
 # direct upper and middle approach landings fill gap to stair at south tangent
 # Flat rectangular landing tongues stay outside the inner spiral, with the exact gap left open.
 for level in (H,deck):
  box(cx-1.45,cx+1.45,3.4,4.12,level-.30,level)
  for xx in (cx-1.45,cx+1.45):
   beam((xx,3.37,level),(xx,3.37,level+1.08),.09)
   beam((xx,4.12,level),(xx,4.12,level+1.08),.09)
   for zz in (.52,1.08):beam((xx,3.37,level+zz),(xx,4.12,level+zz),.11)
  left,right=sorted((side*7.15,side*16.35)) if level==H else (cx-1.45,cx+1.45)
  for x0,x1 in ((left,cx-1.45),(cx+1.45,right)):
   if x1>x0:
    for zz in (.52,1.08):beam((x0,3.37,level+zz),(x1,3.37,level+zz),.11)
    n=max(1,math.ceil((x1-x0)/1.1))
    for j in range(n+1):
     xx=x0+(x1-x0)*j/n;beam((xx,3.37,level),(xx,3.37,level+1.08),.09)
 # The terminating spiral has a level exit quadrant at the bridge.
 # Keep the ascending negative-side spiral completely open.
 if side>0:
  box(cx,cx+1.45,4.12,5.95,deck-.30,deck)
  for yy in (4.12,5.03,5.95):beam((cx+1.45,yy,deck),(cx+1.45,yy,deck+1.08),.09)
  for zz in (.52,1.08):
   beam((cx+1.45,4.12,deck+zz),(cx+1.45,5.95,deck+zz),.11)
   beam((cx+1.45,5.95,deck+zz),(cx,5.95,deck+zz),.11)
  beam((cx,5.95,deck),(cx,5.95,deck+1.08),.09)
 # Guard central mezzanine's edge along the exposed side-wing opening.
 for zz in (.52,1.08):beam((side*7.08,3.4,H+zz),(side*7.08,D-1.1,H+zz),.11)
 for j in range(9):
  yy=3.4+(D-1.1-3.4)*j/8;beam((side*7.08,yy,H),(side*7.08,yy,H+1.08),.09)
# lower central mezzanine is H top of arch; bridge above crosses directly along town wall
box(-half,half,-3.4,3.4,deck-.40,deck)
for y in (-3.35,3.37):
 # railing along bridge, openings toward both side stairs on positive approach side
 spans=[(-16.35,16.35)] if y<0 else [(-16.35,-12.95),(-10.05,10.05),(12.95,16.35)]
 for x0,x1 in spans:
  beam((x0,y,deck+1.07),(x1,y,deck+1.07),.13)
  beam((x0,y,deck+.52),(x1,y,deck+.52),.08)
  n=max(1,math.ceil((x1-x0)/1.2))
  for j in range(n+1):
   x=x0+(x1-x0)*j/n;beam((x,y,deck),(x,y,deck+1.07),.09)
# full-height front/back shell over the opening forms a large shared nadvratny hall
box(-6,6,-D,-D+1.1,H,top)
box(-6,6,D-1.1,D,H,top)
# roof is a distinct source object so interior can be inspected with it hidden
# Roof stairwell open above the extended negative-side spiral; four slabs retain the rest.
for x0,x1,y0,y1 in [(-half,-14.8,-D,D),(-8.2,half,-D,D),(-14.8,-8.2,-D,3.55),(-14.8,-8.2,10.25,D)]:
 box(x0,x1,y0,y1,top,top+.55,roof)
box(-11.5,-8.2,3.5,5.95,top+.25,top+.55,roof)
for zz in (.52,1.08):beam((-11.5,5.95,top+.55+zz),(-8.2,5.95,top+.55+zz),.11)
for xx in (-11.5,-10.4,-9.3,-8.2):beam((xx,5.95,top+.55),(xx,5.95,top+1.63),.09)
for x0,x1,y0,y1 in [(-14.8,-14.65,3.55,10.25),(-8.35,-8.2,5.95,10.25),(-14.8,-8.2,10.1,10.25)]:
 box(x0,x1,y0,y1,top+.55,top+1.65,roof)
# side battlements around both ends of the roof
for x0,x1 in [(-half,-half+.65),(half-.65,half)]:
 box(x0,x1,-D+.65,D-.65,top+.55,top+1.45,roof)
 for j in range(19):
  cy=-D+1.2+j*(2*D-2.4)/18
  box(x0,x1,cy-.35,cy+.35,top+1.45,top+2.15,roof)
# guardroom exits: narrow side balconies and straight inner-side stairs, leaving central vehicle lane open.
for side in (-1,1):
 def sidebox(a,b,y0,y1,z0,z1):
  x0,x1=sorted((side*a,side*b));box(x0,x1,y0,y1,z0,z1)
 sidebox(4.6,6,-1.7,3.0,-.28,0)
 # 10 stairs down 1.8m along the inside face of the gate
 for i in range(29):
  step=10.29/29;y0=3.0+i*step;z1=-(i+1)*.18
  sidebox(4.6,6,y0,y0+step,z1-.27,z1)
 for y in (-1.6,0,1.5,3):
  beam((side*4.65,y,0),(side*4.65,y,1.07),.09)
 beam((side*4.65,-1.7,1.07),(side*4.65,3,1.07),.12)
 for z in (.52,1.07):beam((side*4.65,-1.7,z),(side*5.98,-1.7,z),.12)
 beam((side*5.98,-1.7,0),(side*5.98,-1.7,1.07),.09)
 beam((side*4.65,3,1.07),(side*4.65,13.29,1.07-29*.18),.12)
 for i in range(1,30,2):
  y=3+i*(10.29/29);z=-i*.18;beam((side*4.65,y,z),(side*4.65,y,z+1.07),.09)
# two external 20 cm steps on each side, matching gate-width-scaled 1.2m gap
for side in (-1,1):
 x0,x1=sorted((side*17.5,side*18.73))
 box(x0,x1,-3.84,3.84,-18,deck-.4)
 for y0,y1 in [(-3.84,-3.15),(3.15,3.84)]:
  box(x0,x1,y0,y1,deck-.4,deck+.9)
  box(x0,x1,y0,y1,deck+.9,deck+1.6)
 x0,x1=sorted((side*17.5,side*18.1));box(x0,x1,-3.15,3.15,deck-.4,deck)
 x0,x1=sorted((side*18.1,side*18.7));box(x0,x1,-3.15,3.15,deck-.4,deck-.2)
 for y in (-3.05,3.05):
  beam((side*18.7,y,deck-.4),(side*18.7,y,deck-.4+1.05),.09)
  beam((side*17.5,y,deck),(side*17.5,y,deck+1.05),.09)
  beam((side*18.7,y,deck-.4+1.05),(side*17.5,y,deck+1.05),.12)
for y0,y1 in [(-D,-D+.65),(D-.65,D)]:
 box(-half,half,y0,y1,top+.55,top+1.45,roof)
 for i in range(26):
  cx=-half+.7+i*(2*half-1.4)/25
  box(cx-.35,cx+.35,y0,y1,top+1.45,top+2.15,roof)
def build(name,parts,scale):
 v=[];f=[]
 for a,b in parts:
  off=len(v);v.extend([(q[0]/scale[0],q[1]/scale[1],q[2]/scale[2]) for q in a]);f.extend([tuple(off+j for j in p) for p in b])
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
 bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(m);bm.free()
 mat=bpy.data.materials.new(name+"_Stone");m.materials.append(mat)
 uv=m.uv_layers.new(name="UVMap")
 for p in m.polygons:
  for i in p.loop_indices:
   q=m.vertices[m.loops[i].vertex_index].co;uv.data[i].uv=(q.y,q.z if abs(p.normal.z)<.5 else q.x)
 ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob);return ob
source=build("Gatehouse_Interior_Physical",parts,(1,1,1));ro=build("Gatehouse_Roof_Physical",roof,(1,1,1))
export=build("SM_HOE_GatehouseFinalLanding_Proto",parts+roof,(3,3500/1880,2500/1200))
bpy.ops.object.select_all(action="DESELECT");export.select_set(True);bpy.context.view_layer.objects.active=export
bpy.ops.export_scene.fbx(filepath=os.path.join(root,"TowerPrototypeFBX",export.name+".fbx"),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,global_scale=1,mesh_smooth_type="FACE",add_leaf_bones=False)
export.hide_set(True);export.hide_render=True;ro.hide_set(True);ro.hide_render=True
bpy.ops.object.select_all(action="DESELECT");source.select_set(True);bpy.context.view_layer.objects.active=source
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"GatehouseFinalLanding_Prototype.blend"))
with open(os.path.join(root,"GatehouseFinalLanding_Prototype.json"),"w") as f:json.dump(dict(gate_width_m=35,depth_m=26.58,clear_width_m=12,clear_height_center_m=13.5,deck_m=23.4,mezzanine_m=17.55,stairs_count=2,steps_per_stair=144,riser_m=.1625,guardroom_door_m=[3.4,3.2],roof_m=29,roof_access=True,threshold_steps=[.20,.20],approach_gap_m=1.2),f,indent=2)
print("GATEHOUSE V2 READY",len(export.data.vertices),len(export.data.polygons))
