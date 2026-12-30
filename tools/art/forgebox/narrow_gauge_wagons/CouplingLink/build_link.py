"""Single additive forged elongated R479 oval, below cap and joined through lower existing U bars."""
import bpy as b,bmesh,math,json,numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
b.ops.wm.open_mainfile(filepath=str(ROOT.parent/'Ore'/'Ore.blend'))
b.context.preferences.filepaths.save_version=0
sc=b.context.scene;sc.frame_set(1)
orig_mats={m.name:m for m in b.data.materials}
for o in sc.objects:
 if o.type=='MESH':o.hide_render=True
c=b.data.collections.new('11 Additive joint');sc.collection.children.link(c)
# Nominal pin gap 30cm, source U lower bar centers offset inward 6.1cm and down26.1cm.
# Elliptical half ends (XZ radii 60/50mm), tube 16mm; inner X radius 44mm remains >=31.6mm at min pitch.
pin_gap=.30;lower_offset=.061;nominal=pin_gap-2*lower_offset;half=nominal/2
ax=.060;az=.050;tube=.016;z=-.261
points=[];N=32
# Left convex half arc from top to bottom; straight lower bridge; right arc from bottom to top.
for i in range(N+1):
 a=math.pi/2+math.pi*i/N;points.append(Vector((-half+ax*math.cos(a),0,z+az*math.sin(a))))
for i in range(1,8):points.append(Vector((-half+nominal*i/8,0,z-az)))
for i in range(N+1):
 a=-math.pi/2+math.pi*i/N;points.append(Vector((half+ax*math.cos(a),0,z+az*math.sin(a))))
for i in range(1,8):points.append(Vector((half-nominal*i/8,0,z+az)))
nv=12;verts=[];faces=[]
for i,p in enumerate(points):
 tangent=(points[(i+1)%len(points)]-points[(i-1)%len(points)]).normalized()
 radial=Vector((-tangent.z,0,tangent.x));up=Vector((0,1,0))
 for j in range(nv):
  a=math.tau*j/nv;verts.append(p+tube*(radial*math.cos(a)+up*math.sin(a)))
 for j in range(nv):
  k=(i+1)%len(points);faces.append((i*nv+j,i*nv+(j+1)%nv,k*nv+(j+1)%nv,k*nv+j))
me=b.data.meshes.new('SM_Forgebox_R479_CouplingLink');me.from_pydata(verts,[],faces);me.update();me.materials.append(orig_mats['edge'])
uv=me.uv_layers.new(name='UVMap')
for p in me.polygons:
 p.use_smooth=True
 for l in p.loop_indices:
  vi=me.loops[l].vertex_index;uv.data[l].uv=(vi//nv/len(points),vi%nv/nv)
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
part=b.data.objects.new(me.name,me);c.objects.link(part)
b.ops.object.select_all(action='DESELECT');part.select_set(True);b.context.view_layer.objects.active=part
dest=ROOT/(part.name+'.fbx')
b.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
bounds=[[float(fn(v.co[i]for v in me.vertices))for i in range(3)]for fn in(min,max)]
meta=dict(file=dest.name,pivot_ue_cm=[0,0,0],bounds_m=bounds,material_slots=['edge'],vertices=len(me.vertices),polygons=len(me.polygons),nominal_pin_span_m=.30,pin_z_m=.845,pin_gap_allowed_m=[.25,.45],source_lower_bar_offset_m=[.061,0,-.261],source_lower_bar_radius_m=.028,nominal_lower_bar_span_m=nominal,oval_local_z_m=-.261,eye_center_local_x_m=[-half,half],tube_radius_m=tube,ellipse_centerline_radii_xz_m=[ax,az],mesh_calculate_scale_x='actual lower U bar center separation / 0.178; keep Y and Z scale1',pose='root at actual lower-bar midpoint plus 0.261m along local up, X points from one actual lower bar to other; derive actual bar endpoints via existing vehicle facing X and pivot transforms',visual_only_no_collision=True,source_unchanged=True,fbx_axis_forward='-Y',fbx_axis_up='Z')
(ROOT/'manifest.json').write_text(json.dumps(meta,indent=2))
# Exact source FBX previews: actual Ore body and U links, one front + one rear.
refs=ROOT.parent.parent/'wagon_preview_export';man=json.loads((refs/'manifest.json').read_text())['Ore']['parts']
preview=b.data.collections.new('99 actual prior Ore parts');sc.collection.children.link(preview)
def load(key):
 d=man[key];b.ops.wm.fbx_import(filepath=str(refs/Path(d['file']).name));o=next(o for o in b.context.selected_objects if o.type=='MESH')
 for cl in list(o.users_collection):cl.objects.unlink(o)
 preview.objects.link(o)
 for i,m in enumerate(o.data.materials):
  n=m.name.split('.')[0]
  if n in orig_mats:o.data.materials[i]=orig_mats[n]
 o.hide_render=False;return o
left=load('Body');right=left.copy();right.data=left.data;preview.objects.link(right)
L=load('LinkRear');R=load('LinkFront')
# Source rail pin spacing inside original body from frozen manifest.
lp=abs(man['LinkRear']['pivot_ue_cm'][0])/100;rp=abs(man['LinkFront']['pivot_ue_cm'][0])/100
def pose(g):
 left.location=(-g/2-lp,0,0);right.location=(g/2+rp,0,0)
 L.location=(-g/2,0,.845);R.location=(g/2,0,.845)
 part.location=(0,0,.845);part.scale.x=(g-.122)/.178;b.context.view_layer.update()
# Camera focused on actual pin/socket area, no synthetic preview substitutes.
cam_data=b.data.cameras.new('Link inspection');cam_data.type='ORTHO';cam_data.ortho_scale=.95
cam=b.data.objects.new('Link inspection',cam_data);sc.collection.objects.link(cam);cam.location=(.20,-2.0,1.32);cam.rotation_euler=(Vector((0,0,.69))-cam.location).to_track_quat('-Z','Y').to_euler()
sc.camera=cam;sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.render.resolution_x=1000;sc.render.resolution_y=720
# Existing source lights may be distributed around full body; add one local area key.
ld=b.data.lights.new('Joint light','AREA');ld.energy=240;ld.shape='DISK';ld.size=2.;light=b.data.objects.new('Joint light',ld);sc.collection.objects.link(light);light.location=(.0,-1.6,2.2);light.rotation_euler=(Vector((0,0,.65))-light.location).to_track_quat('-Z','Y').to_euler()
for gap,name in [(.30,'nominal'),(.25,'minimum'),(.45,'maximum')]:
 pose(gap);sc.render.filepath=str(ROOT/(name+'.png'));b.ops.render.render(write_still=True)
pose(.30)
b.ops.wm.save_as_mainfile(filepath=str(ROOT/'R479_CouplingLink.blend'),compress=True)
print('R479 LINK SOURCE PASS',meta,flush=True)
