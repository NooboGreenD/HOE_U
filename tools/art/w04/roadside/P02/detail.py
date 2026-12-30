import bpy as b
from mathutils import Vector
s=b.context.scene
c=s.camera
c.location=(5.65,-1.65,.67)
c.rotation_euler=(Vector((3.93,.035,.038))-c.location).to_track_quat('-Z','Y').to_euler()
c.data.type='PERSP'
c.data.lens=64
s.render.resolution_x=1040
s.render.resolution_y=480
s.render.filepath='//detail.png'
b.ops.render.render(write_still=True)
