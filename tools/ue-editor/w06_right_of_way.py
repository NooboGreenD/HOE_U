"""Reconstruct the live W06 road corridors in site metres. Requires Shapely 2."""
from violet_sites import *
from math import *
from shapely import LineString,Polygon,Point,box,union_all,STRtree,prepare
from shapely.affinity import translate, rotate
from collections import defaultdict, Counter
def read(k):return json.loads((src/(k+'.json')).read_text())
def site(p):return (p[0]+496877)/100,(p[1]-995104)/100
def footprint(v):
    p,t,lo,hi,n=v[:5]
    a,b=v[5][:2] if len(v)>5 else (1,1)
    return translate(rotate(box(lo[0]*a/100,lo[1]*b/100,hi[0]*a/100,hi[1]*b/100),t,origin=(0,0)),*site(p))
town=read('town_all')
plan=read('town_plan')
live=read('road_live') if (src/'road_live.json').exists() else town
segments=[]
def add(k,points,w):
    l=LineString(points)
    if l.length>.12:segments.append((k,l,w))
for k,w in [('road',4.05),('lane',2.88)]:add(k,[site(p)for p in read('approach')[k]],w)
for a,b in [(24,47),(75,146)]:add('high',[polar(287,t)for t in range(a,b+1,2)],2.53)
for a,s in districts:add('high',[polar(r,a)for r in (286,290,295,298)],2.4)
for a in [45,90,135]:add('high',[polar(r,a)for r in (259,266,274,282,287)],2.12)
for i,pts in enumerate(read('streets')['streets']):add('bend',pts,1.66 if i<2 else 2.31)
for i,r in enumerate((220,256)):
    add('ring'+str(i),[polar(r+1.75*sin(t*.234+i)+1.4*cos(t*.307),t) for t in (j/4 for j in range(24,697))],1.9)
for i,a,b in plan['roads']:add('quarter',[a,b],1.85)
for i,(a,b,w) in enumerate(read('spits')['paths']):add('net',[a,b],w/2)
for k,line in read('yard_links').items():
    for _ in range(2):
        if len(line)>2:line=[line[0]]+[[(a+2*b+c)/4 for a,b,c in zip(line[j-1],line[j],line[j+1])] for j in range(1,len(line)-1)]+[line[-1]]
    if len(line)>1:add('yard',line,1.61 if 'Works'in k else 1.07)
def regions():
    parts=defaultdict(list)
    for k,l,w in segments:parts[k].append(l.buffer(w,cap_style='flat'))
    return {k:union_all(ls) for k,ls in parts.items()}
roads=regions()
if __name__=='__main__':
    for name,r in roads.items():
        hits=sorted([(round(footprint(v).intersection(r).area,1),k) for k,v in town.items() if footprint(v).intersects(r)],reverse=True)
        print(name,len(hits),hits[:17])
