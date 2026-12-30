from pathlib import Path
import bpy as b,math,bmesh
from math import *
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent
exec((root/'layout.py').read_text())
errors=0
for mod in ['Straight','Curve','Turnout']:
 b.ops.wm.open_mainfile(filepath=str(root/mod/(mod+'.blend')))
 sc=b.context.scene
 for frame in ([1,41] if mod=='Turnout' else [1]):
  sc.frame_set(frame);b.context.view_layer.update()
  vs=[];fs=[];names=[]
  for o in sc.objects:
   if o.type!='MESH' or o.name.startswith('Studio'):continue
   n=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices)
   for f in o.data.polygons:fs.append([n+i for i in f.vertices]);names.append(o.name)
  tr=BVHTree.FromPolygons(vs,fs)
  def hit(x,y,t,k,h):
   p,n,i,d=tr.ray_cast((x-k*sin(t),y+k*cos(t),.15505),(0,0,-1),h+.00006)
   return names[i] if p is not None else ''
  for s in [-1,1]:
   bad={};missing=[];length=4 if mod=='Straight' else 8 if mod=='Curve' else end
   for j in range(1,int(length*500)):
    u=j*.002
    if mod=='Curve':t=u/R;x=(R-s*.425)*sin(t);y=R-(R-s*.425)*cos(t)
    elif frame==41:
     x,y,t=center(u);x-=s*.425*sin(t);y+=s*.425*cos(t)
    else:x,y,t=main(s,u)
    if not any(hit(x,y,t,q,.0001) for q in (0,-.015,.015,-.03,.03)):missing.append(u)
    for k in (.3415,.3465,.359,.3715,.3765):
     obj=hit(x,y,t,s*(k-.425),.025)
     if obj:bad.setdefault(obj,[]).append(u)
   problems={k:(min(v),max(v)) for k,v in bad.items()}
   gaps=[q for i,q in enumerate(missing[1:]) if q-missing[i]<.0021]
   print(mod,frame,s,'flange',problems,'missing (2mm)',len(missing),missing[:5],'long',len(gaps),flush=True)
   errors+=len(missing)+len(bad)
assert errors==0

