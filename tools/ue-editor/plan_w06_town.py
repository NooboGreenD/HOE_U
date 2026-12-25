from violet_sites import *
from random import Random
from math import *
def read(k):return json.loads((src/(k+'.json')).read_text())
live=read('town_live');d=read('actors')
def town(p):return (p[0]/100+4968.77,p[1]/100-9951.04)
def rect(x,y,t,w,h):
 c,s=cos(radians(t)),sin(radians(t))
 return x,y,c,s,w,h
def gap(a,b):
 x,y,c,s,w,h=a
 X,Y,C,S,W,H=b
 u,v=X-x,Y-y
 if abs(u)>w+h+W+H+6 or abs(v)>w+h+W+H+6:return 100
 l=abs(c*C+s*S);r=abs(c*S-s*C)
 return max(abs(u*c+v*s)-w-W*l-H*r,abs(v*c-u*s)-h-H*l-W*r,abs(u*C+v*S)-W-w*l-h*r,abs(v*C-u*S)-H-w*r-h*l)
homes={}
for k,(p,t,scale,model,o,e) in live.items():
 if k.startswith('L1_'):
    kind=k.split('_')[1]
    if kind=='Cabin':w,h=4.,3.1
    elif kind=='House':w,h=4.72,3.8
    elif kind in ('Izba','IzbaShut'):w,h=6.5,8.6
    elif kind in ('Tavern','Store','Warehouse','Infirmary','Forge'):
        _,_,_,lo,hi=read('room_bounds')[k]
        w,h=[(hi[i]-lo[i])/200 for i in [0,1]]
    else:continue
 elif k.startswith('W06_Infill'):
    i=int(model[-1]);w,h=[344,322,369,338,365,333,349,354][i]/100+.75,[391,424,385,413,401,419,383,409][i]/100+.76
 elif k.startswith('W06_Merchant_'):
    i=int(model[-1]);w,h=[515,651,459,556][i]/100+.78,[682,538,602,525][i]/100+.58
 elif k=='W06_AdventurersHall':w,h=20,19
 else:continue
 homes[k]=rect(*town(p),t,w,h)
for k,w,h in [('L1_Chapel_01',12,12),('L1_RaftOffice_01',5,9),('L1_Keep_01',12,12)]:
 homes[k]=rect(*town(d[k]['pos']),d[k]['yaw'],w,h)
def clashes():
 return [(k,v,round(gap(homes[k],homes[v]),2))for k in homes for v in homes if k<v and gap(homes[k],homes[v])<0]
print(len(homes),len(clashes()),clashes()[:30])
q=Random(513)
fixed=dict(homes)
moves={}
def shift(k,p):
 x,y,c,s,w,h=homes[k];X,Y=p
 homes[k]=(X,Y,c,s,w,h)
 moves[k]=[X-x,Y-y]
lofts=read('lofts')
for u,v,g in sorted(clashes(),key=lambda v:v[2]):
 k=next((k for k in (u,v)if k.startswith('L1_IzbaShut')),v)
 x,y,c,s,w,h=homes[k]
 if gap(homes[u],homes[v])>=0:continue
 assert 'Infill'in k or 'IzbaShut'in k,k
 found=None
 for i in range(1,111):
    for j in range(32):
        X=x+i*.35*cos(j*pi/16);Y=y+i*.35*sin(j*pi/16)
        p=X,Y,c,s,w,h
        if any(gap(p,o)<.85 for n,o in homes.items()if n!=k):continue
        if abs(height('harbour',X,Y)-live[k][0][2])>4:continue
        if 'Infill'in k:
            # +Y is the front of the narrow shop-houses.
            f=(X-s*(h+1.6),Y+c*(h+1.6),c,s,1.35,1.65)
            if any(gap(f,o)<.32 for n,o in homes.items()if n!=k):continue
        found=X,Y;break
    if found:break
 assert found,k
 shift(k,found)
 if 'Infill'in k:
    row=lofts[int(k[-2:])]
    row[:2]=found
    if i>13:row[4:]=[found[0]-s*9,found[1]+c*9]
print('shifts',moves,'left',clashes())
from collections import defaultdict
bins=defaultdict(list)
def put(o):
 x,y,_,_,w,h=o
 r=hypot(w,h)+.4
 for i in range(floor((x-r)/18),floor((x+r)/18)+1):
    for j in range(floor((y-r)/18),floor((y+r)/18)+1):bins[i,j].append(o)
def vacant(o,space):
 x,y,_,_,w,h=o
 r=hypot(w,h)+space
 for i in range(floor((x-r)/18),floor((x+r)/18)+1):
    for j in range(floor((y-r)/18),floor((y+r)/18)+1):
        for other in bins[i,j]:
            if gap(o,other)<space:return False
 return True
def path(a,b,w):
 x,y=a;X,Y=b;L=hypot(X-x,Y-y)
 if L>.01:put(rect((X+x)/2,(y+Y)/2,degrees(atan2(Y-y,X-x)),L/2,w))
for k,v in homes.items():
 put(v)
 x,y,c,s,w,h=v
 if k.startswith('W06_Infill') or k.startswith('W06_Merchant'):c,s,w=-s,c,h
 path((x,y),(x+c*(w+5),y+s*(w+5)),1.9)
for k,(p,t,_,model,o,e) in live.items():
 if k.startswith(('W06_Bazaar','W06_Fixture','W06_DockWorks','W06_Yard_','W06_Watch','W06_Planter','W06_Hoist','W06_SeekersLight','AirMast','W06_TidalSteps')):
    put(rect(*town(o),0,min(14,e[0]/100+1),min(14,e[1]/100+1)))
 if k.startswith('W06_UpperStreet'):
    x,y=town(p);t=radians(t)
    put(rect(x+16*sin(t),y-16*cos(t),degrees(t),41,36))
for line in list(read('yard_links').values())+read('streets')['streets']:
 for a,b in zip(line,line[1:]):path(a,b,1.9)
for t in (20,45,49,76,90,102,131,135,160):
 path(polar(177,t),polar(300,t),3.7)
for t in (27,44,78,106,124,143):path(polar(275,t),polar(319,t),3.9)
for t in (56,57,58,59,60,61,62,63,64,65,66,67,68,69,70):path(polar(289,t),polar(416,t),5)
path((-31,-301),(-31,-385),13)
roads=[]
for i,r in enumerate([220,256,287,389,328,189,365]):
 def pt(t):
    return polar(r+(1.75*sin(t*.234+i)+1.4*cos(t*.307)if i<2 else sin(t*.23)*2),t)
 for j in range(14,707):
    t=j/4
    a,b=pt(t),pt(t+.25)
    if i>2 and not vacant(rect(*a,0,1.65,1.65),.15):continue
    path(a,b,2.4)
    roads.append((i,a,b))
choices=roads[:];q.shuffle(choices)
new=[]
for i,(a,b),_ in choices:
 for side in q.sample([1,-1],2):
    size=q.choices([0,1,2],[2,4,4])[0]
    w,h=[(4.05,3.11),(4.8,3.85),(5.27,4.4)][size]
    t=atan2(b,a)+q.uniform(-.24,.24)+(pi if side<0 else 0)
    L=w+q.uniform(4.7,9.3);x=a+cos(t)*L;y=b+sin(t)*L
    if not (186<hypot(x,y)<399 and y<-29):continue
    box=rect(x,y,degrees(t)+180,w,h)
    if not vacant(box,1.25):continue
    z=height('harbour',x,y)
    slope=[height('harbour',x+u,y+v)-z for u in (-w,0,w)for v in (-h,0,h)]
    if max(slope)>38 or min(slope)<-82:continue
    z+=max(slope)
    if abs(z-height('harbour',x-w*cos(t),y-w*sin(t)))>20:continue
    edge=x-(w+.5)*cos(t),y-(w+.5)*sin(t)
    if not vacant(rect((edge[0]+a)/2,(edge[1]+b)/2,degrees(t),max(0,(L-w-4)/2),1.25),-.65):continue
    put(box)
    path((x,y),(a,b),1.9)
    new.append([size*4+q.choices([0,1,2,3],[2,4,3,2])[0],x,y,z,degrees(t)+180,a,b])
    break
# Secondary shopfronts opening directly onto inner alleys.
points=[polar(r,t*.5) for t in range(14,348) for r in range(192,285,2)]
q.shuffle(points)
for x,y in points:
 if not vacant(rect(x,y,0,2.4,2.4),.15):continue
 i,(a,b),_=min(roads,key=lambda e:(e[1][0]-x)**2+(e[1][1]-y)**2)
 t=atan2(b-y,a-x)
 L=hypot(a-x,b-y)
 if L<7 or L>14:continue
 box=rect(x,y,degrees(t),4.09,3.15)
 if not vacant(box,.63):continue
 if any(not vacant(rect(x+cos(t)*l,y+sin(t)*l,degrees(t),.4,1.05),.05)for l in range(4,int(L-2))):continue
 put(box);path((x,y),(a,b),1.63)
 new.append([q.randrange(3),x,y,height('harbour',x,y),degrees(t),a,b])
print('count',len(new))
props=[]
for i,(a,b),_ in choices:
 if q.random()>.43:continue
 t=atan2(b,a)+q.uniform(-.26,.26)+q.choice([pi,0])
 x=a+cos(t)*5.9;y=b+sin(t)*5.9
 if not (185<hypot(x,y)<402 and y<-22):continue
 r=rect(x,y,degrees(t),1.88,2.12)
 if not vacant(r,.53):continue
 z=height('harbour',x,y)
 if any(abs(z-height('harbour',x+u,y+v))>20 for u in [-2,2]for v in [-2,2]):continue
 put(r)
 props.append([q.randrange(6),x,y,z,degrees(t)+180])
print('props',len(props))
assert not clashes()
(src/'town_plan.json').write_text(json.dumps(dict(moves=moves,lofts=lofts,houses=new,props=props,roads=[(i,a,b) for i,a,b in roads if i>=3])))

