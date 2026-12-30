import bpy as b,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
manifest=json.loads((ROOT/'manifest.json').read_text())
report={}
for n,p in manifest.items():
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.wm.fbx_import(filepath=str(ROOT/p['file']))
 obs=[o for o in b.context.scene.objects if o.type=='MESH'];assert len(obs)==1
 o=obs[0];me=o.data
 vs=[o.matrix_world@v.co for v in me.vertices]
 bounds=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)])
 err=float(np.max(np.abs(bounds-np.array(p['bounds_source_m']))));assert err<.00002
 assert o.location.length<1e-5 and abs(bounds[0,2])<1e-6
 assert len(me.vertices)==p['vertices'] and len(me.polygons)==p['quad_count']
 assert [m.name for m in me.materials]==p['slots']
 slots={m.name:sum(f.material_index==i for f in me.polygons)for i,m in enumerate(me.materials)}
 assert all(v>0 for v in slots.values()),(n,slots)
 assert me.uv_layers and len(me.uv_layers)==1
 uv=me.uv_layers[0].data
 roots=[float(uv[i].uv.y)for i,l in enumerate(me.loops)if abs(vs[l.vertex_index].z)<1e-6]
 tip=[float(uv[i].uv.y)for i,l in enumerate(me.loops)if uv[i].uv.y>.99999]
 assert roots and all(abs(x)<1e-5 for x in roots)
 assert tip and min(tip)>.99999
 assert min(q.uv.y for q in uv)>=-1e-5 and max(q.uv.y for q in uv)<=1+1e-5
 me.calc_loop_triangles()
 for t in me.loop_triangles:
  a,c,d=(uv[i].uv for i in t.loops);q=c-a;r=d-a
  assert abs(q.x*r.y-q.y*r.x)>1e-12
 report[n]=dict(roundtrip='PASS',bounds_error_m=err,root_pivot_m=[0,0,0],height_m=float(bounds[1,2]),root_v_zero_count=len(roots),tip_v_one_count=len(tip),UV0_non_degenerate=True,material_face_counts=slots,quad_count=len(me.polygons),vertices=len(me.vertices))
 print(n,report[n],flush=True)
(ROOT/'verification.json').write_text(json.dumps(report,indent=2))
# Open exact authored source; stable original blend untouched, render actual modules.
b.ops.wm.open_mainfile(filepath=str(ROOT/'RiverAquaticPlants.blend'))
sc=b.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_percentage=100
sc.world=b.data.worlds.new('Plant inspection studio');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.29,.34,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.5
objects=[b.data.objects[n]for n in manifest]
for i,o in enumerate(objects):o.location.x=(i-1)*.70
# Neutral ground allows silhouettes and rooted tip clearance to read; no synthetic plant substitute.
b.ops.mesh.primitive_cube_add(size=1,location=(0,0,-.045));floor=b.context.object;floor.scale=(3.1,2.1,.08)
mat=b.data.materials.new('Neutral inspection base');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.13,.16,.17,1);mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.85;floor.data.materials.append(mat)
def light(n,pos,power,size,col):
 d=b.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=col
 o=b.data.objects.new(n,d);sc.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,.2))-o.location).to_track_quat('-Z','Y').to_euler()
light('Cool key',(-1.6,-2.0,2.1),320,2.5,(.84,.93,1))
light('Warm rim',(1.4,1.1,1.8),220,2.0,(1,.86,.64))
light('Fill',(0,-.8,1.8),100,1.7,(1,1,1))
d=b.data.cameras.new('Actual plant lineup');d.type='ORTHO';d.ortho_scale=2.45
cam=b.data.objects.new('Actual plant lineup',d);sc.collection.objects.link(cam);sc.camera=cam
def camera(pos,target,scale):
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();d.ortho_scale=scale
camera((2.3,-4.4,2.2),(0,0,.25),2.35)
sc.render.resolution_x=1100;sc.render.resolution_y=740;sc.render.filepath=str(ROOT/'variants.png');b.ops.render.render(write_still=True)
for i,o in enumerate(objects):
 for q in objects:q.hide_render=q!=o
 x=o.location.x;h=report[o.name]['height_m'];camera((x+1.4,-2.2,1.2),(x,0,h*.53),max(.70,h*1.35))
 sc.render.resolution_x=700;sc.render.resolution_y=800;sc.render.filepath=str(ROOT/(o.name+'.png'));b.ops.render.render(write_still=True)
print('AQUATIC ROUNDTRIP + ACTUAL RENDERS PASS',flush=True)
