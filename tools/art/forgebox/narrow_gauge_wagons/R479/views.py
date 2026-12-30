import bpy as b, sys
from pathlib import Path
root=Path(__file__).parent
for name in sys.argv[sys.argv.index('--')+1:]:
 folder=root/name
 b.ops.wm.open_mainfile(filepath=str(folder/(name+'.blend')))
 sc=b.context.scene;sc.cycles.samples=6
 for angle in ['three','side','front']+(['open'] if name=='Passenger' else []):
  if angle=='open':
   for o in sc.objects:
    if o.name.startswith('Entry bar'):o.rotation_euler.y=1.57079633*o['lift_Y_sign']
  b.data.objects['Studio ground'].hide_render=angle in ('side','front')
  sc.camera=b.data.objects[angle];sc.render.filepath=str(folder/(angle+'.png'));b.ops.render.render(write_still=True)

