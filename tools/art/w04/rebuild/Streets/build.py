"""W04 Streets. Run with Python 3 and Shapely 2.2 (GEOS 3.10+)."""
from pathlib import Path
import csv, json, gzip, random, math
from math import *
from shapely import constrained_delaunay_triangles, prepare, get_parts, unary_union, set_precision
from shapely.geometry import LineString,Polygon,Point,box
import numpy as np
import shapely as sh
D=Path(__file__).resolve().parent
A=D.parents[4]/'docs/w04/atlas'
def read(n):
 with open(A/(n+'.csv'),encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def pts(s):return [tuple(map(float,q.split(',')))for q in s.split()]
def z(y):return -52-(y-296)*.1
rng=random.Random(236)
manifest={'zone':'Streets','meshes':{},'instances':[]}
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def unit(a):
 l=hypot(*a);return tuple(t/l for t in a)
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
raw={};ntri=0
def emit(mat,q,tint,n,tr,uv):
 global ntri
 p,m,s,t,u=raw.setdefault(mat,([],[],[],[],[]));a=len(p)
 p.extend([[round(i*100,3)for i in r]for r in q]);m.extend([n]*len(q));s.extend([round(tint,3)]*len(q));t.extend([[a+i for i in r]for r in tr]);u.extend(uv);ntri+=len(tr)
def face(mat,q,normal,tint=.82):
 x=sub(q[1],q[0]);y=sub(q[2],q[0]);r=cross(x,y)
 if hypot(*r)<1.e-7:return
 n=unit(r)
 if dot(n,normal)<0:
  q=list(reversed(q));n=tuple(-i for i in n)
 x=unit(sub(q[1],q[0]));y=cross(n,x)
 emit(mat,q,tint,n,[(0,i+1,i)for i in range(1,len(q)-1)],[[round(dot(sub(p,q[0]),k)/1.67,6)for k in (x,y)] for p in q])
def dump(name,collision='complex'):
 global raw,ntri
 if not raw:return
 assert ntri<45000,(name,ntri)
 name='Streets'+name
 path=D/(name+'.json.gz')
 with gzip.GzipFile(str(path)+'.part','wb',compresslevel=2,mtime=0)as g:g.write(json.dumps(raw,separators=(',',':')).encode())
 Path(str(path)+'.part').replace(path)
 manifest['meshes'][name]={'file':path.name,'collision':collision,'triangles':ntri}
 manifest['instances'].append(dict(id=name,mesh=name,xyz=[0]*3,yaw=0,scale=[1]*3))
 print(name,ntri,flush=True)
 raw={};ntri=0
def shape(poly,h,mat,color):
 if poly.is_empty or poly.area<.00002:return
 if poly.geom_type!='Polygon':
  for p in get_parts(poly):
   if p.geom_type=='Polygon':shape(p,h,mat,color)
  return
 q=list(poly.exterior.coords)[:-1]
 if len(q)>4 or len(poly.interiors) or (len(q)==4 and poly.convex_hull.area-poly.area>1e-8):
  for p in get_parts(constrained_delaunay_triangles(poly)):shape(p,h,mat,color)
  return
 flat(q,h,mat,color)
up=unit((0,.1,1))
def flat(q,h,mat,color):
 if sh_signed(q)<0:q=q[::-1]
 if len(q)<3:return
 tr=[]
 for i in range(1,len(q)-1):
  a,b,c=q[0],q[i],q[i+1]
  if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])>.00002:tr.append((0,i+1,i))
 if not tr:return
 emit(mat,[(x,y,z(y)+h)for x,y in q],color,up,tr,[[round((x-q[0][0])/1.67,6),round((y-q[0][1])/1.67,6)]for x,y in q])
def sh_signed(q):return sum(q[i-1][0]*p[1]-q[i-1][1]*p[0]for i,p in enumerate(q))
def inset(side,amt):return side.buffer(amt,quad_segs=5)
def skirts(poly,high,low,mat):
 for part in get_parts(sh.orient_polygons(poly)):
  for ring in [part.exterior,*part.interiors]:
   q=list(ring.coords)
   for a,b in zip(q,q[1:]):
    if dist(a,b)<.0008:continue
    pts3=[(*p,z(p[1])+h)for p,h in [(a,high),(b,high),(b,low),(a,low)]]
    face(mat,pts3,(b[1]-a[1],a[0]-b[0],0) if high>low else (a[1]-b[1],b[0]-a[0],0),.67)
r=read('streets')[:6];axes=[LineString(pts(t['axis_m']))for t in r]
for k in (4,5):
 a=list(axes[k].coords)
 for i,j in [(0,0),(-1,3)]:
  a[i]=axes[j].interpolate(axes[j].project(Point(a[i]))).coords[0]
 axes[k]=LineString(a)
axes.append(LineString([(172,296),(172,310)]))
streets=[q.buffer(3 if i==6 else 2.30,cap_style=2,quad_segs=6) for i,q in enumerate(axes)]
frame=box(0,296,345,530)
core=inset(inset(unary_union(streets),2.25),-2.25).intersection(frame)
main=unary_union(streets[:4])
outer=inset(core,1.60).intersection(frame)
edge=inset(core,.225).intersection(frame)
lane=core.buffer(-.185,quad_segs=4)
gutter=core.difference(lane)
curb=edge.difference(core);walk=outer.difference(edge)
assert len(list(get_parts(core)))==1
volumes={r['name']:Polygon(pts(r['polygon']))for r in read('volumes')if r['name'][0]in 'BK'}
print('Road overlap m2',[(k,p.intersection(outer).area)for k,p in volumes.items()if p.intersection(outer).area>.000001])
assert max(p.intersection(outer).area for p in volumes.values())<.000001
assert abs(lane.area+gutter.area+curb.area+walk.area-outer.area)<.001
shape(lane,-.014,'Slate',.5)
shape(gutter,-.016,'Pewter',.52)
shape(curb,.095,'Cut',.67)
shape(walk,.095,'Slate',.51)
skirts(outer,.095,-.15,'Paver')
skirts(core,-.016,.095,'Cut')
dump('Base')

# All joints are in one plane. At junctions the cross street ends at the edge of the continuous main band.
batch=0
def tiles(s,w,h,gap,dz,mat,vertical=False):
 global batch
 if vertical:s=sh.transform(s,lambda q:q[:,::-1])
 prepare(s)
 ymin=floor(s.bounds[1]/h)
 for y in range(ymin,ceil(s.bounds[3]/h),64):
  top=min(y+64,ceil(s.bounds[3]/h))
  cells=np.mgrid[y:top,floor(s.bounds[0]/w)-1:ceil(s.bounds[2]/w)+1].reshape(2,-1)
  a=(cells[1]+(cells[0]%2)*.5)*w+gap/2;b=cells[0]*h+gap/2
  mask=sh.box(a,b,a+w-gap,b+h-gap)
  allin=sh.contains(s,mask)
  cut=np.where(~allin&sh.intersects(s,mask))[0]
  boundary=sh.intersection(mask[cut],s)
  if vertical:boundary=sh.transform(boundary,lambda q:q[:,::-1])
  for x0,y0 in zip(a[allin].tolist(),b[allin].tolist()):
   x1=x0+w-gap;y1=y0+h-gap
   q=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
   if vertical:q=[(y,x) for x,y in reversed(q)]
   flat(q,dz,mat,rng.uniform(.59,.94))
   if ntri>=35800:batch+=1;dump('Paving%02d'%batch,'none')
  for p in boundary:
   shape(p,dz,mat,rng.uniform(.61,.9))
   if ntri>=35800:batch+=1;dump('Paving%02d'%batch,'none')
# Group by district bands for visibility.
for idx,line in enumerate(axes[:4]):
 strip=line.buffer(4.0,cap_style=3,quad_segs=5)
 for s,w,h,gap,dz,mat in [(lane,.37,.53,.013,0,'Paver'),(walk,.91,.65,.014,.108,'Paver'),(curb,.82,.59,.011,.11,'Cut')]:
  tiles(s.intersection(strip),w,h,gap,dz,mat)
 if ntri>14000:batch+=1;dump('Paving%02d'%batch,'none')
left=unary_union([q.buffer(4.0,cap_style=3,quad_segs=5)for q in axes[:4]])
for s,w,h,gap,dz,mat in [(lane,.37,.53,.013,0,'Paver'),(walk,.91,.65,.014,.108,'Paver'),(curb,.82,.59,.011,.11,'Cut')]:
 tiles(s.difference(left),w,h,gap,dz,mat,True)
batch+=1;dump('Paving%02d'%batch,'none')

# Passage-space primitives. Positive v points from entrance to courtyard.
def frame0(a,b):
 global O,X,Y
 O=a;Y=unit(sub(b,a));X=Y[1],-Y[0]
def local(x,y):return O[0]+x*X[0]+y*Y[0],O[1]+x*X[1]+y*Y[1]
def spot(x,y,h):
 a,b=local(x,y)
 return a,b,h+z(b)
def plane(k,q,n,t=.8):
 face(k,[spot(*p) for p in q],(X[0]*n[0]+Y[0]*n[1],X[1]*n[0]+Y[1]*n[1],n[2]),t)
def cub(k,a,b,l,r,u,v,t=.8):
 a,b=sorted([a,b]);l,r=sorted([l,r]);u,v=sorted([u,v])
 if min(b-a,r-l,v-u)<.001:return
 for x,w in [(a,-1),(b,1)]:plane(k,[(x,l,u),(x,r,u),(x,r,v),(x,l,v)],(w,0,0),t)
 for y,w in [(l,-1),(r,1)]:plane(k,[(a,y,u),(b,y,u),(b,y,v),(a,y,v)],(0,w,0),t)
 for h,w in [(u,-1),(v,1)]:plane(k,[(a,l,h),(b,l,h),(b,r,h),(a,r,h)],(0,0,w),t)
def pier(L,r,large):
 # The spring is 4.24m above the walking surface; opening is 3.68m across.
 inner=1.84;spring=4.24;N=13
 for s in [-1,1]:
  cub('Paver',s*inner,s*r,.065,L-.065,-.14,spring)
  for end,d in [(0,1),(L,-1)]:
   for j in range(8):
    cub('Paver',s*inner,s*r,end+d*.008,end+d*.065,j*.53+.006,(j+1)*.53-.006,rng.uniform(.68,1.))
   cub('Cut',s*1.82,s*r,end+d*.005,end+d*.28,spring-.2,spring,.84)
 # One continuous masonry barrel with a slightly projecting, radially jointed surround
 for i in range(N):
  a,b=i*pi/N,(i+1)*pi/N
  x,h=inner*cos(a),spring+inner*sin(a)
  u,v=inner*cos(b),spring+inner*sin(b)
  plane('Paver',[(x,.065,h),(u,.065,v),(u,L-.065,v),(x,L-.065,h)],(-cos((a+b)/2),0,-sin((a+b)/2)),.58)
  for end,d in [(.065,-1),(L-.065,1)]:
   plane('Paver',[(x,end,h),(u,end,v),(u,end,6.65),(x,end,6.65)],(0,d,0))
   R=2.27 if i==N//2 else 2.19;shade=rng.uniform(.69,1.)
   def pos(t,r,k):return cos(t)*r,end+d*k,spring+sin(t)*r
   thick=.064 if i==N//2 else .058
   aa=a+.004;bb=b-.004
   plane('Paver',[pos(aa,inner,thick),pos(bb,inner,thick),pos(bb,R,thick),pos(aa,R,thick)],(0,d,0),shade)
   for rad,side in [(inner,-1),(R,1)]:plane('Paver',[pos(aa,rad,0),pos(bb,rad,0),pos(bb,rad,thick),pos(aa,rad,thick)],(side*cos((a+b)/2),0,side*sin((a+b)/2)),shade)
 for s in (-1,1):
  for end,d in [(.065,-1),(L-.065,1)]:
   plane('Paver',[(s*inner,end,spring),(s*r,end,spring),(s*r,end,6.65),(s*inner,end,6.65)],(0,d,0))
  plane('Paver',[(s*r,.065,spring),(s*r,L-.065,spring),(s*r,L-.065,6.65),(s*r,.065,6.65)],(s,0,0))
 # shared soffit rib collars throughout the longer galleries
 if large:
  for j in range(1,8):
   y=L*j/8
   for s in [-1,1]:cub('Cut',s*1.81,s*1.839,y-.12,y+.12,-.12,spring,.83)
   for i in range(N):
    a,b=i*pi/N,(i+1)*pi/N
    plane('Cut',[(1.81*cos(t),w,spring+1.81*sin(t)) for t,w in [(a,y-.12),(b,y-.12),(b,y+.12),(a,y+.12)]],(-cos((a+b)/2),0,-sin((a+b)/2)))
def dormer(L,r,large):
 h=9.63 if large else 9.16
 cub('Lime',-r+.09,r-.09,.21,L-.21,6.65,h)
 cub('Beam',-r+.04,r-.04,.035,L-.035,6.64,6.87)
 cub('Beam',-r+.04,r-.04,.035,L-.035,h-.14,h+.04)
 for end,d in [(.21,-1),(L-.21,1)]:
  for x in [-r+.2,0,r-.2]:
   cub('Oak',x-.086,x+.086,end,end+d*.119,6.87,h-.14)
  for x in [-r/2,r/2]:
   for i in range(3):
    for j in range(2):
     x1=x-.516+i*.344;w=7.21+j*.66
     plane('Glaze',[(x1,end+d*.056,w),(x1+.31,end+d*.056,w),(x1+.31,end+d*.056,w+.63),(x1,end+d*.056,w+.63)],(0,d,0),rng.uniform(.5,.91))
   cub('Beam',x-.61,x+.61,end,end+d*.051,7.14,8.6)
   cub('Cut',x-.72,x+.72,end,end+d*.15,7.075,7.18)
   cub('Copper',x-.68,x+.68,end,end+d*.14,8.59,8.69)
  plane('Lime',[(-r+.09,end,h),(0,end,h+1.53),(r-.09,end,h)],(0,d,0))
  cub('Oak',-.08,.08,end,end+.12*d,h,h+1.49)
 for s in [-1,1]:
  plane('Slate',[(0,0,h+1.62),(s*r,0,h+.047),(s*r,L,h+.047),(0,L,h+1.62)],(s,0,1),.7)
  for end,d in [(.01,-1),(L-.01,1)]:
   plane('Oak',[(0,end,h+1.62),(s*r,end,h+.047),(s*r,end,h-.13),(0,end,h+1.45)],(0,d,0))
  if large:
   for j in range(9):
    y=L*(j+.5)/9
    cub('Oak',s*(r-.09),s*(r-.012),y-.07,y+.07,6.87,h-.14)
    for k in (-1,1):
     v=y+k*.94
     cub('Beam',s*(r-.09),s*(r-.06),v-.54,v+.54,7.2,8.84)
     cub('Glaze',s*(r-.06),s*(r-.035),v-.43,v+.43,7.31,8.73)
     cub('Cut',s*(r-.035),s*(r-.01),v-.03,v+.03,7.31,8.73)
     cub('Oak',s*(r-.035),s*(r-.01),v-.43,v+.43,8,8.06)
   for i in [1,3]:
    y=i*L/4
    cub('Paver',s*.69,s*1.18,y-.27,y+.27,h+1,h+2.35)
    cub('Cut',s*.615,s*1.255,y-.35,y+.35,h+2.35,h+2.49)
 cub('Copper',-.083,.083,0,L,h+1.55,h+1.67)
def endwalls():
 groups={}
 for row in read('lots'):
  k=row['district']
  if k.startswith('K'):groups.setdefault(k,[]).append(row)
 for k,group in groups.items():
  ang=radians(float(group[0]['rotation']));X=cos(ang),sin(ang);Y=-X[1],X[0]
  bounds=[]
  for row in group:
   p=pts(row['points_local_m']);x=[dot(q,X)for q in p];y=[dot(q,Y)for q in p]
   bounds.append((min(x),max(x),min(y),max(y)))
  l=min(q[0]for q in bounds);r=max(q[1]for q in bounds)
  u=min(q[2]for q in bounds);v=max(q[3]for q in bounds)
  for y,d in [(u,1),(v,-1)]:
   bank=[q for q in bounds if min(abs(y-q[2]),abs(y-q[3]))<.01]
   for a,b in [(l,min(q[0]for q in bank)),(max(q[1]for q in bank),r)]:
    if b-a<.08:continue
    q=a+.01;t=b-.01
    def world(x,y):return X[0]*x+Y[0]*y,X[1]*x+Y[1]*y
    frame0(world(q,y),world(q,y+1))
    w=t-q
    cub('Paver',0,w,d*.1,d*.56,-.11,2.52)
    cub('Slate',0,w,d*.035,d*.63,2.52,2.71)
    for j in range(round(w/2.5)):
     x=(j+.5)*w/round(w/2.5)
     cub('Cut',x-.15,x+.15,d*.02,d*.68,-.11,2.85)
     cub('Paver',x-.2,x+.2,d*.012,d*.69,2.85,3.04)
endwalls()
for row in read('passages'):
 k=row['id']
 if not k.startswith('K'):continue
 a,b=pts(row['path_m']);frame0(a,b)
 large=k.endswith('P');r=2.99 if large else 2.39;L=dist(a,b)
 pier(L,r,large);dormer(L,r,large)
print('art',ntri)
dump('Gates')
(D/'manifest.json').write_text(json.dumps(manifest,indent=2))

