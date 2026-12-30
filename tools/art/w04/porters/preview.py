import bpy,sys
from mathutils import Vector
from pathlib import Path
out=Path(sys.argv[-1])
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True
sc.render.resolution_x=1024;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Studio');sc.world.color=(.34,.31,.29)
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO'
for pos,w in [((-3.2,2,6),640),((4,-3,5),510)]:
 bpy.ops.object.light_add(type='AREA',location=pos)
 a=bpy.context.object;a.data.energy=w;a.data.shape='DISK';a.data.size=4
 a.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
bpy.context.object.data.materials.append(bpy.data.materials.new('Floor'))
for k,target,scale in [('015',(.01,-.916,1.01),7.88),('016',(1.139,-.636,1.126),7.48)]:
 for col in bpy.data.collections:col.hide_render=col.hide_viewport=(not col.name.startswith(k) or "Upper" in col.name or "sign" in col.name)
 cam.location=Vector(target)+Vector((-3.1,10,5.51))
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=scale
 sc.render.filepath=str(out/(k+'.png'))
 bpy.ops.render.render(write_still=True)



