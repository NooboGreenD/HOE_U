import bpy as b
from pathlib import Path
from math import *
b.ops.wm.open_mainfile(filepath=str(Path(__file__).parent/'Turntable/Turntable.blend'))
sc=b.context.scene
def items(n):return [o for o in sc.objects if o.name.split('.')[0]==n]
def pts(o):return [o.matrix_world@v.co for v in o.data.vertices]
def ends(n):return [p for o in items(n) for p in pts(o) if abs(hypot(p.x,p.y)-3.23)<.00001]
def check(v,tol=.00001):assert abs(v)<tol,v
assert len(items('Roller'))==4 and len(items('Lock'))==4
assert len(items('Barrier'))==2
for i in range(5):
 sc.frame_set(1+60*i)
 src=ends('Deck rail');dst=ends('Approach')
 print('Ends',len(src),len(dst));assert len(src)==56 and len(dst)==112
 err=max(min((v-w).length for w in dst) for v in src)
 print('Index',i,'interface error mm',err*1000)
 check(err)
 for o in items('Lock'):check(abs(o.location.x)-2.939)
 for o in items('Barrier'):check(o.location.z-.096)
 check(max(p.z for p in src)-.155)
 if i==0:
  for o in items('Deck rail'):
   vs=pts(o);y=[abs(p.y) for p in vs]
   check(min(y)-.3896);check(max(y)-.4604)
   print('Length',max(p.x for p in vs)-min(p.x for p in vs))
for i in range(4):
 for j in (13,19,31,42,49):
  sc.frame_set(i*60+j)
  for o in items('Lock'):check(abs(o.location.x)-2.742)
  for o in items('Barrier'):check(o.location.z-.993)
  for o in items('Roller'):check(o.matrix_world.translation.z+.682)
  check(b.data.objects['Drive'].rotation_euler.z-(pi/16-4.5+9*b.data.objects['Deck'].rotation_euler.z),.0001)
sc.frame_set(31)
for group in ('02 Deck','05 Bogies and beams'):
 vals=[(hypot(p.x,p.y),o.name)for o in b.data.collections[group].objects if o.type=='MESH'for p in pts(o)]
 print('Swept radius',group,max(vals));assert max(vals)[0]<3.231
print('OK')

