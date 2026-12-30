import bpy as b, math
from mathutils import Vector as V
from pathlib import Path
src=Path(b.data.filepath)
assert src.parent.name=='05b'
out=src.parent.parent/'06';out.mkdir(exist_ok=True)
sc=b.context.scene;ob=b.data.objects
wheel=ob['Brake wheel'];post=ob['Brake column'];frame=ob['Control stand']
rise=.09
wheel.location.z+=rise
post.data=post.data.copy()
for v in post.data.vertices:v.co.z*=1+rise/.847
post.location.z+=rise/2
g=next(c for c in b.data.collections if c.name.startswith('98 Scale'))
g.hide_viewport=False;b.context.view_layer.update()
A=V((1.63,-.073,1.887));E=V((1.497,-.143,1.638));H=V((1.293,-.216,1.718))
T=H+V((0,0,rise))
u=(T-A).normalized();d=(T-A).length;l=(E-A).length;r=(H-E).length
q=(l*l-r*r+d*d)/(2*d)
F=A+u*q+((E-A)-u*(E-A).dot(u)).normalized()*math.sqrt(l*l-q*q)
count=0
for o in g.objects:
 for a,z in ((E,F),(H,T)):
  if (o.location-a).length<.0001:o.location=z;count+=1
 for a,z,c,k in ((A,E,A,F),(E,H,F,T)):
  if (o.location-(a+z)/2).length<.0001:
   o.location=(c+k)/2;o.rotation_quaternion=(k-c).to_track_quat('Z','Y');count+=1
assert count==5,count
print('Reach',l,r,(F-A).length,(T-F).length)
rim=next(o for o in wheel.children if o.name.startswith('Wheel handle'))
top=max((frame.matrix_world@V(v)).z for v in frame.bound_box)
for j in range(37):
 wheel.rotation_euler.z=math.tau*j/36;b.context.view_layer.update()
 gap=min((rim.matrix_world@v.co).z for v in rim.data.vertices)-top
 assert gap>.0499
wheel.rotation_euler.z=0
print('Clearance',gap,'wheel top',wheel.location.z+.013,'eye height approx 2.14')
g.hide_viewport=True;b.context.view_layer.update()
b.ops.wm.save_as_mainfile(filepath=str(out/src.name.replace('_05','_06')))
if 'rigid' not in src.name:
 for name in ['cab','fit']:
  sc.camera=ob[name];g.hide_render=g.hide_viewport=name!='fit'
  sc.render.filepath=str(out/(name+'.png'));b.ops.render.render(write_still=True)

