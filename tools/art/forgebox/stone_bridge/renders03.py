import bpy as b, sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).parent/'03_Final'
b.ops.wm.open_mainfile(filepath=str(root/'StoneBridge_03.blend'))
sc=b.context.scene
for name in sys.argv[sys.argv.index('--')+1:]:
 if name=='surface':
  cam=b.data.objects['three'];cam.location=(-5.4,-1.03,1.52)
  cam.rotation_euler=(Vector((-3,-1.4,0))-cam.location).to_track_quat('-Z','Y').to_euler()
  cam.data.ortho_scale=4.05
 else:cam=b.data.objects[name]
 sc.camera=cam;sc.render.filepath=str(root/(name+'.png'));b.ops.render.render(write_still=True)

