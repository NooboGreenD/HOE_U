from pathlib import Path
import runpy,csv
out=Path(__file__).resolve().parent
exec((out.parents[1]/'guild008/shell.py').read_text(encoding='utf-8-sig').split('def pane')[0])
m=Grain(172)
rng=random.Random(44)
manifest=dict(zone='Base',meshes={},instances=[])
def save(tag,collision='complex'):
 global m
 n='Base'+tag
 raw={k:[*p,m.uv[k]]for k,p in m.parts.items()}
 runpy.run_path(str(out.parents[1]/'trade/repair_uv.py'))['repair'](raw,False)
 with gzip.open(out/(n+'.json.gz'),'wt',compresslevel=2)as h:json.dump(raw,h,separators=(',',':'),allow_nan=False)
 manifest['meshes'][n]=dict(file=n+'.json.gz',collision=collision)
 manifest['instances'].append(dict(id=n,mesh=n,xyz=[0,0,0],yaw=0,scale=[1,1,1]))
 print(n,sum(len(p[3])for p in raw.values()),list(raw))
 m=Grain(172)
def b(k,x,y,z,w,d,h):
 if min(w,d,h)>0.0001:box(m,k,(x,y,z),(w,d,h))
def slab(k,x,X,y,Y,z,Z):
 b(k,(x+X)/2,(y+Y)/2,(z+Z)/2,X-x,Y-y,Z-z)
def top(k,x,X,y,Y,Z):
 facet(m,k,[(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],(x,y,Z-1))
def arch(x,y,z,r,h,d,t,n=15):
 for side in (-1,1):
  xx=x+side*(r+t/2)
  b('Paver',xx,y,z+h/2,t,d,h)
  for a,w,H in [(.22,.32,.44),(h-.19,.28,.32),(h-.47,.12,.15)]:b('Cut',xx,y,z+a,t+w,d+w,H)
 for i in range(n):
  a=i*pi/n;c=(i+1)*pi/n;key=i==n//2
  def pt(u,v,side):return x+v*cos(u),y+side*(d/2+.065*key),z+h+v*sin(u)
  s=r+t+.2*key
  q=[pt(u,v,k)for k in [-1,1]for u,v in [(a,r),(c,r),(c,s),(a,s)]]
  center=tuple(sum(p)/8 for p in zip(*q))
  for f in [[0,1,2,3],[4,5,6,7],[0,1,5,4],[2,3,7,6],[1,2,6,5],[0,3,7,4]]:
   facet(m,'Cut' if key or i%4==0 else 'Paver',[q[j]for j in f],center)
levels=[(-25,44,6,0),(44,84,0,-6),(84,124,-6,-12),(124,170,-12,-34),(170,216,-34,-43),(216,256,-43,-52),(256,296,-52,-52)]
for x in range(0,345,15):
 for y in range(296,536,20):
  facet(m,'Paver',[(a,c,-52.08-(c-296)*.1)for a,c in [(x,y),(x+15,y),(x+15,y+20),(x,y+20)]],(x,y,-100))
for j,(a,y,z,lo) in enumerate(levels):
 # Split top around central descending staircase. The deep tier also has an open gallery.
 h=z-lo;n=ceil(h/.17);t=.284;start=y-n*t
 edge=151 if j==3 else y
 for l,r in [(0,169.5),(173.5,345)]:
  slab('Paver',l,r,a,edge,-90,z)
  if edge!=y:
   slab('Paver',l,r,edge,y,z-2,z)
   slab('Slate',l,r,edge,y,-90,lo)
 slab('Paver',169.5,173.5,a,start,-90,z)
 if n:
  for i in range(n):
   zz=z-(i+1)*h/n
   slab('Cut' if i%5==0 else 'Paver',169.5,173.5,start+i*t,start+(i+1)*t,zz-.3,zz)
  for x in [169.58,173.42]:
   for i in range(0,n+1,5):
    zz=z-h*i/n
    b('Pewter',x,start+t*i,zz+.45,.09,.09,1.15)
   stick(m,'Oak',(x,start,z+1),(x,y,lo+1),.135)
 if j:
  for l,r in [(0,169.5),(173.5,345)]:
   for off,w in [(7,.25),(6.1,.4),(1,.42)]:
    slab('Cut',l,r,y-off-w,y-off,z+.002,z+.03)
 if j<6:
  for l,r in [(0,169.4),(173.6,345)]:
   slab('Paver',l,r,y-.62,y-.06,z,z+.81)
   slab('Cut',l,r,y-.69,y+.06,z+.81,z+.973)
   slab('Cut',l,r,y-.26,y+.24,z-.46,z-.04)
   slab('Slate',l,r,y-.2,y+.16,z-.76,z-.53)
   for x in range(3,345,6):
    if l+.5<x<r-.5:
     b('Paver',x,y-.33,z+.52,.74,.9,1.2)
     b('Cut',x,y-.33,z+1.18,.88,1,.17)
 if j!=3 and h:
  for x in list(range(5,165,10))+list(range(181,342,10)):
   b('Paver',x,y+.32,lo+h*.45,1.8,.91,h*.9)
   b('Cut',x,y+.38,lo+.35,2.4,1.18,.7)
   b('Cut',x,y+.41,z-1.11,2.11,1.04,.46)
   for u in range(1,int(h)):
    if u>1:b('Slate',x,y+.781,lo+u,1.82,.024,.044)
 for x in [.32,344.68]:
  b('Paver',x,(a+y)/2,z+.5,.64,y-a,1)
  b('Cut',x,(a+y)/2,z+1.07,.75,y-a,.16)
save('Terrain')
for r in csv.DictReader(open('docs/w04/atlas/passages.csv',encoding='utf-8-sig')):
 if not r['id'].startswith('U'):continue
 j=int(r['id'][1]);x,y=map(float,r['path_m'].split()[0].split(','));z=levels[j][2]
 for yy in (y-10,y-5.5,y-.56):
  arch(x,yy,z,1.97,3.8,.89,.49,11)
 for s in (-1,1):b('Paver',x+s*2.35,y-5.4,z+3.26,.29,10.6,6.52)
 b('Paver',x,y-5.45,z+6.53,4.96,10.9,.45)
 b('Slate',x,y-5.45,z+6.87,4.98,10.97,.29)
 b('Copper',x,y-.01,z+6.34,4.99,.23,.25)
save('Arcades')
for x in range(12,338,12):
 if 156<x<187:continue
 arch(x,168.95,-34,5.08,13.55,2, .92,17)
 for side in [-1,1]:
  b('Paver',x+side*5.56,159.55,-24.12,.87,16.9,19.73)
  for dz in [1.5,4.5,8,11]:
   b('Cut',x+side*5.56,169,-34+dz,1.06,2.27,.19)
 b('Slate',x,151.22,-24,10.18,.4,19.8)
 for z in (-31,-29,-27):
  b('Pewter',x,151.6,z,10.11,.32,.32)
 if x not in [72,96,240,264]:
  for s in [-1,1]:
   b('Beam',x+s*1.76,153.4,-30.7,3.44,.5,6.6)
   for z in [-33,-30,-28]:b('Pewter',x+s*1.76,153.69,z,3.44,.17,.22)
for x in (136,185):
 b('Paver',x+11.5,173,-30,23,7,8)
 for i in range(5):b('Oak',x+2.5+i*4.5,176.7,-30,3.7,.45,5)
 b('Slate',x+11.5,173,-25.72,23.5,7.6,.6)
for x in [3,162.7,181.6,341.5]:
 b('Paver',x,161,-24,5.6,17.8,20)
save('Foundry')
for x in (72,96,240,264):
 for low,high,r,t,k in [(0,1,4,3.9,'Paver'),(1,6.8,3.75,3.5,'Clay'),(6.8,9,3.5,1.8,'Copper'),(9,17,1.8,1.45,'Slate')]:
  line(m,k,(x,161,-34+low),(x,161,-34+high),r,t,20)
 for h,r in [(1.2,3.85),(5.8,3.65),(6.7,3.6),(9,1.95),(12,1.81),(16,1.59)]:
  line(m,'Pewter',(x,161,-34+h),(x,161,-33.72+h),r,n=20)
 for side in [-1,1]:
  xx=x+4.42*side
  line(m,'Copper',(xx,164,-34),(xx,164,-20),.31,n=12)
  line(m,'Copper',(xx,164,-20),(x,161,-20),.31,n=12)
  for z in range(-33,-19,2):line(m,'Pewter',(xx,164,z),(xx,164,z+.21),.39,n=12)
 b('Beam',x,164.6,-30.8,4,.63,3.58)
 b('Straw',x,164.98,-30.88,3.47,.17,2.94)
 for s in range(-3,4):b('Pewter',x+s*.46,165.1,-30.8,.119,.14,3.44)
 b('Clay',x,167.3,-33.31,1.7,5.2,.69)
 b('Straw',x,167.3,-32.95,1.22,5.17,.08)
for x in (15,23,323,331):
 h=37+(x%5)*2
 line(m,'Slate',(x,158,-12),(x,158,h-12),2.88,1.54,16)
 for i in range(2,h,4):
  r=3.12-1.34*i/h
  line(m,'Pewter',(x,158,i-12),(x,158,i-11.54),r,n=16)
 line(m,'Clay',(x,158,h-13),(x,158,h-11),1.96,n=16)
save('Forges')
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))

