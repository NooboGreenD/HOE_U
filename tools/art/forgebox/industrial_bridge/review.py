import bpy as b
from pathlib import Path
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'IndustrialBridge_02.blend'))
sc=b.context.scene
for name in ['three','pier','side','top','below']:
 sc.camera=b.data.objects[name];sc.render.filepath=str(root/(name+'.png'));b.ops.render.render(write_still=True)

