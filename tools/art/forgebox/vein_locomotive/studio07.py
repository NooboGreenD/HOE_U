import bpy as b
from pathlib import Path
from mathutils import Vector as V
sc=b.context.scene
folder=Path(__file__).resolve().parent/'07'
folder.mkdir(exist_ok=True)
def camera07():
 cam=b.data.cameras.new('reservoir');cam.lens=72
 o=b.data.objects.new(cam.name,cam);b.data.collections['99 Studio'].objects.link(o)
 o.location=(-.83,-5.24,2.21);o.rotation_euler=(V((-.17,-.55,1.833))-o.location).to_track_quat('-Z','Y').to_euler()
 o.hide_set(True)
def shoot(prefix,angles):
 sc.cycles.samples=14;sc.render.resolution_x=1440;sc.render.resolution_y=920
 for n in angles:
  sc.camera=b.data.objects[n];sc.render.filepath=str(folder/(prefix+n+'.png'));b.ops.render.render(write_still=True)
if Path(b.data.filepath).stem=='VeinLocomotive_06' and __name__=='__main__' and not globals().get('pass07'):
 camera07();shoot('06_',('three','reservoir'))

