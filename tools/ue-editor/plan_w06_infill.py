from violet_sites import *
from random import Random
from math import *
q=Random(31186)
def read(k):return json.loads((src/(k+'.json')).read_text())
def town(p):return ((p[0]+496877)/100,(p[1]-995104)/100)
blocks=[]
moves=read('streets')['moves']
for k,v in read('actors').items():
    if k.startswith('L1_') and '_Room' not in k:
        blocks.append((*town(moves[k][1] if k in moves else v['pos']),6.6 if 'House' in k or 'Cabin' in k else (2 if "Lamp" in k else 8)))
for name in ['courtyards','linkages','basin','harbourlife']:
    for k,(n,p,y,_) in read(name).items():
        if k.startswith('W06_YardWay'):continue
        blocks.append((*town(p),8 if 'DockWorks'in k else (1.7 if "Fixture" in k else 3.9)))
grid=set()
for v in read('yard_links').values():
    for x,y in v:grid.add((round(x),round(y)))
for i,r in enumerate([220,256]):
    for j in range(24,697):
        t=j/4;grid.add(tuple(map(round,polar(r+1.75*sin(t*.234+i)+1.4*cos(t*.307),t))))
for i in [20,49,76,90,102,131,160]:
    for r in range(181,290):grid.add(tuple(map(round,polar(r,i))))
rows=[]
pts=list(grid);q.shuffle(pts)
for a,b in pts:
    if len(rows)>=46:break
    for theta in q.sample(range(0,360,45),4):
        t=radians(theta+q.uniform(-10,10));d=q.uniform(8.6,13.7)
        x=a+d*cos(t);y=b+d*sin(t)
        if not (193<hypot(x,y)<282 and y<-29):continue
        if any(hypot(x-u,y-v)<r+5.88 for u,v,r in blocks):continue
        if any((round(x)+i,round(y)+j)in grid for i in range(-8,9)for j in range(-8,9)if i*i+j*j<48):continue
        z=height('harbour',x,y)
        if any(abs(height('harbour',x+u,y+v)-z)>20 for u in (-6,0,6)for v in(-6,0,6)):continue
        blocks.append((x,y,7.3))
        rows.append([x,y,z,degrees(t)+90,a,b]);break
print(len(rows),rows[:3])
(src/'lofts.json').write_text(json.dumps(rows))

