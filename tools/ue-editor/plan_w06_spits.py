from check_w06_town import *
from random import Random
q=Random(620)
base=read('town_stalls')
for k,(p,t,s,m,o,e) in live.items():
    if k.startswith(('W06_Fixture','W06_DockWorks','W06_Quay_','W06_Watch','Airship','AirMast','W06_TidalSteps')):
        base[k]=[o,0,[-j for j in e],e,m]
def makebox(row):
    p,t,lo,hi,name=row
    x,y=town(p)
    dx,dy=[(lo[i]+hi[i])/200 for i in [0,1]]
    w,h=[(hi[i]-lo[i])/200 for i in [0,1]]
    c=cos(radians(t));s=sin(radians(t))
    return rect(x+c*dx-s*dy,y+s*dx+c*dy,t,w,h)
used=[makebox(r)for r in base.values()if town(r[0])[1]>-68]
def clear(r,g=1.2):return all(gap(r,o)>g for o in used)
paths=[];items=[];sides=[]
def line(pts,w):
 for a,b in zip(pts,pts[1:]):
    paths.append([a,b,w])
    x,y=a;X,Y=b;L=hypot(X-x,Y-y)
    used.append(rect((x+X)/2,(y+Y)/2,degrees(atan2(Y-y,X-x)),L/2,w/2+.24))
def add(n,x,y,t,w,h):
 r=rect(x,y,t,w,h)
 if not clear(r):return False
 z=height('harbour',x,y)
 if any(abs(height('harbour',x+a,y+b)-z)>16 for a in [-w,w]for b in [-h,h]):return False
 used.append(r)
 items.append([n,x,y,z,t]);return True
for s in [-1,1]:
 def pt(x,y):return s*x,y
 assert add('HeadLight',*pt(193,48),90+s*39,6.1,6.1)
 line([pt(181,-17),pt(184,3),pt(193,16),pt(201,39),pt(208,58),pt(240,60),pt(272,52),pt(296,32)],3.3)
 line([pt(193,16),pt(217,12),pt(245,17),pt(266,12),pt(287,16),pt(314,9)],4)
 line([pt(201,39),pt(226,36),pt(252,32),pt(276,38),pt(296,32),pt(314,9)],3.4)
 line([pt(217,12),pt(217,-7)],2.8)
 line([pt(245,17),pt(252,32),pt(240,60)],2.8)
 line([pt(193,48),pt(201,39)],2.6)
 line([pt(287,16),pt(296,32)],2.8)
routes=[]
for (x,y),(X,Y),w in paths:
 for j in range(1,round(hypot(X-x,Y-y))):
    f=j/hypot(X-x,Y-y)
    routes.append((x+(X-x)*f,y+(Y-y)*f,atan2(Y-y,X-x)))
q.shuffle(routes)
for a,b,t in routes:
 if b<4:continue
 for side in q.sample([1,-1],2):
    v=t+side*pi/2+q.uniform(-.31,.31)
    i=q.choice([0,2,4,5,6,8,9,10])
    length=[3.2,3.9,4.44][i//4]
    r=length+q.uniform(4.7,7.2)
    x=a+r*cos(v);y=b+r*sin(v)
    if abs(x)<184 or y<-6 or (abs(x)>280 and y<10):continue
    n='Rookery'+('Fit' if i<4 else '')+str(i)
    if add(n,x,y,degrees(v)+180,length+1.26,[3,3.8,4.3][i//4]):
        sides.append([(x-length*cos(v),y-length*sin(v)),(a,b),2.3])
        used.append(rect((x+a)/2,(y+b)/2,degrees(v),r/2,1.4))
        break
q.shuffle(routes)
for a,b,t in routes:
 v=t+q.choice([-pi/2,pi/2])
 x=a+cos(v)*6.2;y=b+sin(v)*6.2
 if y<1 or abs(x)<184:continue
 n=q.choice(['NetFrame','NetFrame','PortYard3','PortYard5','PortYard4','PortYard1'])
 add(n,x,y,degrees(v)+180,1.96,2.7)
print(Counter(i[0]for i in items))
(src/'spits.json').write_text(json.dumps(dict(items=items,paths=paths+sides)))

