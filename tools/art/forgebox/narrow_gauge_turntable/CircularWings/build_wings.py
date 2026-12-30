"""Independent circular wood wings. Source center deck and all existing mechanisms remain unchanged."""
import bpy as b,bmesh,sys,math,json
from pathlib import Path
from mathutils import Matrix,Vector
root=Path(__file__).parent
b.ops.wm.open_mainfile(filepath=str(root.parent/'Turntable'/'Turntable.blend'))
b.context.preferences.filepaths.save_version=0
sc=b.context.scene;sc.frame_set(1);b.context.view_layer.update()
rad=3.21;inner=1.30
vs=[];fs=[];ms=[]
def add(verts,faces,mat):
 k=len(vs);vs.extend(verts);fs.extend([tuple(k+i for i in p)for p in faces]);ms.extend([mat]*len(faces))
def prism(poly,z0,z1,mat):
 n=len(poly);add([(x,y,z)for z in(z0,z1)for x,y in poly],[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)],mat)
def box(x0,x1,y0,y1,z0,z1,mat):
 prism([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,mat)
# Same station pitch/0.132m board width as existing central deck. Curved ends follow true r=3.21m.
for s in (-1,1):
 for i in range(-23,24):
  x=i*.135;a=x-.066;c=x+.066
  if max(abs(a),abs(c))>=math.sqrt(rad*rad-inner*inner):continue
  # tiny inner longitudinal seam, existing curb at 1.27 untouched.
  y=inner+.0015
  pts=[(a,s*y),(c,s*y)]
  for j in range(7):
   q=c+(a-c)*j/6;pts.append((q,s*math.sqrt(rad*rad-q*q)))
  prism(pts,0,.055,'wood')
 # Outriggers extend existing transoms so wings are visibly supported; no changing bridge girders.
 for x in (-2.70,-1.97,-1.30,-.67,0,.67,1.30,1.97,2.70):
  a=x-.064;c=x+.064;h=math.sqrt((rad-.07)**2-max(abs(a),abs(c))**2)
  if h<inner+.09:continue
  lo,hi=sorted((s*1.14,s*h))
  box(a,c,lo,hi,-.191,-.021,'Casting')
  box(a-.018,c+.018,lo,hi,-.025,0,'edge')
  box(a-.018,c+.018,lo,hi,-.216,-.191,'edge')
  # fasteners at support endpoints flush with timber top (no visible raised trip).
  for t in (1.42,h-.035):
   if t>=h:continue
   cx=x;cy=s*t;r=.014
   pp=[(cx+r*math.cos(j*math.tau/10),cy+r*math.sin(j*math.tau/10))for j in range(10)]
   prism(pp,.053,.055,'edge')
 # Outer steel band under plank edges, restricted radius <=3.21.
 a0=math.asin((inner+.002)/rad);a1=math.pi-a0
 N=72
 for j in range(N):
  a=a0+(a1-a0)*j/N;d=a0+(a1-a0)*(j+1)/N
  poly=[(r*math.cos(q),s*r*math.sin(q))for r,q in ((3.185,a),(3.21,a),(3.21,d),(3.185,d))]
  prism(poly,-.026,.018,'edge')
me=b.data.meshes.new('SM_Forgebox_TurntablePreview_CircularWings');me.from_pydata(vs,[],fs);me.update()
mats=list(dict.fromkeys(ms))
for m in mats:me.materials.append(b.data.materials[m])
uv=me.uv_layers.new(name='UVMap')
for p,m in zip(me.polygons,ms):
 p.material_index=mats.index(m)
 axis=max(range(3),key=lambda j:abs(p.normal[j]));a,c=[i for i in range(3)if i!=axis]
 for l in p.loop_indices:
  v=me.vertices[me.loops[l].vertex_index].co;uv.data[l].uv=(v[a],v[c])
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
part=b.data.objects.new(me.name,me);sc.collection.objects.link(part)
b.context.view_layer.update()
lohi=[[float(fn(v.co[i]for v in me.vertices))for i in range(3)]for fn in(min,max)]
rmax=max(math.hypot(v.co.x,v.co.y)for v in me.vertices)
assert rmax<3.21001 and max(v.co.z for v in me.vertices)<=.05501
assert min(abs(v.co.y) for v in me.vertices if v.co.z>.03)>1.30
b.ops.object.select_all(action='DESELECT');part.select_set(True);b.context.view_layer.objects.active=part
dest=root/(part.name+'.fbx')
b.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
# Parent new wing assembly to same central deck in isolated source scene only.
deck=b.data.objects['Deck'];part.parent=deck;part.matrix_parent_inverse=deck.matrix_world.inverted()
sc.frame_set(1);b.context.view_layer.update()
meta=dict(file=dest.name,bounds_m=lohi,rest_pivot_ue_cm=[0,0,0],parent='Deck',vertices=len(me.vertices),materials=mats,radial_max_m=rmax,clearance_to_fixed_wall_min_m=3.25-rmax,wood_top_z_m=.055,deck_width_existing_m=2.60,inner_wing_y_m=1.3015,railhead_existing_z_m=.155,rail_port_radius_existing_m=3.23)
(root/'manifest.json').write_text(json.dumps(meta,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(root/'Turntable_CircularWings.blend'),compress=True)
for name,frame in [('top',1),('quarter',61)]:
 sc.frame_set(frame);sc.camera=b.data.objects[name]
 sc.render.resolution_x=1024;sc.render.resolution_y=740;sc.cycles.samples=4
 b.data.collections['90 Scale checks'].hide_render=True;b.data.collections['01 Pit'].hide_render=False;b.data.collections['03 Ports'].hide_render=False
 sc.render.filepath=str(root/(name+'.png'));b.ops.render.render(write_still=True)
print('WING SOURCE PASS',meta,flush=True)
