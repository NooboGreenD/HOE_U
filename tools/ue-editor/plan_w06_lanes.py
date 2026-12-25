"""Pedestrian links in metres from the harbour survey. Run outside Unreal."""
from violet_sites import *
from math import *
import heapq
def load(name):return json.loads((src/(name+'.json')).read_text())
def town(p):return ((p[0]+496877)/100,(p[1]-995104)/100)
def cell(p):return tuple(round(x)for x in p)
obstacles=set();roads=set();targets={};cost={}
def reserve(p,r):
    a,b=cell(p)
    for x in range(a-int(r)-2,a+int(r)+3):
        for y in range(b-int(r)-2,b+int(r)+3):
            d=hypot(x-p[0],y-p[1])
            if d<r:obstacles.add((x,y))
            elif d<r+1.6:cost[x,y]=3
def project(p,angle,r):
    t=radians(angle)
    return p[0]+r*cos(t),p[1]+r*sin(t)
def walkway(line):
    for (x,y),(X,Y)in zip(line,line[1:]):
        n=ceil(hypot(X-x,Y-y)*2)
        for k in range(n+1):roads.add(cell((x+(X-x)*k/n,y+(Y-y)*k/n)))
moves=load('streets')['moves']
for k,(_,p,t) in moves.items():
    if k.startswith(('L1_House_','L1_Cabin_')):
        reserve(town(p),5.7 if 'House' in k else 4.9)
        targets[k]=project(town(p),t,8.17 if 'House' in k else 7.47)
for k,v in load('actors').items():
    if not k.startswith('L1_') or k in moves or any(c in k for c in ('_Room','Lamp','Boat','Ship','Pier')):continue
    reserve(town(v['pos']),8.3 if 'Warehouse' in k else 6.4)
for k,(_,p,t,_)in load('basin').items():
    if 'DockWorks' in k:
        reserve(town(p),6.7)
        targets[k]=project(town(p),t+90,7.44)
for k,(_,p,t,_)in load('harbourlife').items():
    if 'Bazaar'in k:reserve(town(p),5)
for line in load('streets')['streets']:walkway(line)
for r in [220,256]:
    i=int(r==256)
    walkway([polar(r+1.75*sin(t*.234+i)+1.4*cos(t*.307),t)for t in range(6,175)])
for a,b in [(24,47),(75,146)]:walkway([polar(287,t)for t in range(a,b+1)])
# Prefer walking down established streets. Avoid steep slopes and the ferry throat.
base=[cell(polar(184,t/5))for t in range(1,901)]
dist={p:0 for p in base};prev={};heap=[(0,p) for p in base];heapq.heapify(heap)
missing=set(map(cell,targets.values()))
from functools import lru_cache
@lru_cache(None)
def level(p):return height('harbour',*p)
while heap and missing:
    d,p=heapq.heappop(heap)
    if d>dist[p]:continue
    missing.discard(p)
    x,y=p
    for i,j in [(1,0),(0,1),(-1,0),(0,-1),(1,1),(-1,-1),(-1,1),(1,-1)]:
        v=x+i,y+j
        if v[1]>0 or not 182<hypot(*v)<371 or v in obstacles:continue
        slope=abs(level(v)-level(p))/hypot(i,j)
        if slope>41:continue
        value=d+hypot(i,j)*(.26 if v in roads else cost.get(v,1))+.039*slope
        if value<dist.get(v,1e8):
            dist[v]=value;prev[v]=p;heapq.heappush(heap,(value,v))
lines={};built=set()
for k,x in sorted(targets.items(),key=lambda z:-dist.get(cell(z[1]),0)):
    p=cell(x);line=[x]
    if p not in dist:continue
    while p in prev and p not in built:
        built.add(p);p=prev[p];line.append(p)
    lines[k]=line
print('Shops and homes',len(lines),'of',len(targets),'metres',len(built),'unlinked',set(targets)-lines.keys())
(src/'yard_links.json').write_text(json.dumps(lines))


