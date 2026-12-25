from violet_sites import *
from math import *
from random import Random
def read(k):return json.loads((src/(k+'.json')).read_text())
def town(p):return ((p[0]+496877)/100,(p[1]-995104)/100)
blocks=[]
rect=[]
for k,(p,t,s,l,h) in read('room_bounds').items():
    x,y=town(p)
    rect.append((x,y,cos(radians(t)),sin(radians(t)),l[0]*s[0]/100,h[0]*s[0]/100,l[1]*s[1]/100,h[1]*s[1]/100))
for name in ['courtyards','linkages','basin','harbourlife','wards']:
    for k,(n,p,y,_) in read(name).items():
        if k.startswith('W06_YardWay'):continue
        blocks.append((*town(p),10 if 'DockWorks'in k or n.startswith('Gable') else (1.7 if "Fixture" in k else 3.9)))
grid=set()
for v in read('yard_links').values():
    for x,y in v:grid.add((round(x),round(y)))
for i,r in enumerate([220,256]):
    for j in range(24,697):
        t=j/4;grid.add(tuple(map(round,polar(r+1.75*sin(t*.234+i)+1.4*cos(t*.307),t))))
for i in [20,49,76,90,102,131,160]:
    for r in range(181,290):grid.add(tuple(map(round,polar(r,i))))
rows=read('lofts')
ids=[8,17,21,25,26,34]
for i,(x,y,*_) in enumerate(rows):
    if i not in ids:blocks.append((x,y,7))
def clean(x,y):
    if any((round(x)+i,round(y)+j)in grid for i in range(-7,8)for j in range(-7,8)if i*i+j*j<47):return False
    if any(hypot(x-u,y-v)<r+6 for u,v,r in blocks):return False
    for u,v,c,s,l,h,b,t in rect:
        X=(x-u)*c+(y-v)*s;Y=(y-v)*c-(x-u)*s
        if hypot(max(l-X,0,X-h),max(b-Y,0,Y-t))<6.45:return False
    return True
q=Random(550)
for i in ids:
    X,Y=rows[i][:2]
    found=False
    for a,b in sorted(grid,key=lambda p:dist(p,(X,Y))):
        for j in range(21):
            t=radians(j*17+q.uniform(-6,6));d=q.uniform(9,14)
            x=a+d*cos(t);y=b+d*sin(t)
            if not (196<hypot(x,y)<275 and y<-29 and clean(x,y)):continue
            z=height('harbour',x,y)
            if any(abs(height('harbour',x+u,y+v)-z)>20 for u in (-6,0,6)for v in(-6,0,6)):continue
            blocks.append((x,y,7))
            rows[i]=[x,y,z,degrees(t)+90,a,b];print(i,rows[i]);found=True;break
        if found:break
    assert found
(src/'lofts_fit.json').write_text(json.dumps(rows))

