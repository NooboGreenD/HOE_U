import bpy as b,math
from pathlib import Path
src=Path(__file__).parent/'02_Detail/Wall610.blend'
b.ops.wm.open_mainfile(filepath=str(src));b.context.preferences.filepaths.save_version=0
R=8*6.10/(math.pi/2)
for i,o in enumerate(b.data.collections['Bend test'].objects):
 m=b.data.objects[o.name.split('.')[0][5:]].data
 for v,w in zip(o.data.vertices,m.vertices):
  x,y,z=w.co;q=round(x+(i//2+.5)*6.1,6)/R
  v.co=((R-y)*math.sin(q),R-(R-y)*math.cos(q),z)
 o.data.update()
b.ops.wm.save_as_mainfile(filepath=str(src))
