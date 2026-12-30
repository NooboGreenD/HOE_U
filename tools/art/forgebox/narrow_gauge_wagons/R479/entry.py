import bpy as b,math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path
b.ops.wm.open_mainfile(filepath=str(Path(__file__).parent/'Passenger/Passenger.blend'))
for o in b.context.scene.objects:
 if o.name.startswith('Entry bar'):o.rotation_euler.y=math.pi/2*o['lift_Y_sign']
b.context.view_layer.update()
pts=[];faces=[];names=[]
for o in b.context.scene.objects:
 if o.type!='MESH' or o.name.startswith('Studio'):continue
 start=len(pts)
 pts.extend(o.matrix_world@v.co for v in o.data.vertices)
 for f in o.data.polygons:
  faces.append([start+i for i in f.vertices]);names.append(o.name)
t=BVHTree.FromPolygons(pts,faces)
bad=set()
supports=[]
for o in b.context.scene.objects:
 if o.name.split('.')[0] in ('Step','Tread grip','Bed board'):
  vs=[o.matrix_world@Vector(v) for v in o.bound_box]
  supports.append((min(v.y for v in vs),max(v.y for v in vs),max(v.z for v in vs)))
for j in range(112):
 y=-2.22+j*.02
 z=0
 for lo,hi,top in supports:
  delta=max(0,lo-y,y-hi)
  if delta<=.35:z=max(z,top+math.sqrt(.35**2-delta**2)-.35)
 for m in range(56):
  v=Vector((0,y,z+.353+m*.02))
  p,n,i,d=t.find_nearest(v)
  if d<.34999:bad.add(names[i])
print('Entry intersections',bad);assert not bad

