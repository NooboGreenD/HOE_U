"""Offline B03 review. Default combines recorded snapshots; --fresh accepts one full scan."""
from pathlib import Path
import math as m,json,hashlib,argparse
home=Path(__file__).resolve().parents[2]/'HOE/Saved'
veg=home/'Vegetation/W04';out=veg/'B03';folder=home/'Zasevye/C1Review/B03'
def check(b,msg):
    if not b:raise ValueError(msg)
hashes={}
def read(path):
    path=path.resolve()
    check(path.is_relative_to(home.resolve()) and path.suffix=='.json','Saved only')
    data=path.read_bytes()
    hashes[path.relative_to(home).as_posix()]=hashlib.sha256(data).hexdigest()
    return json.loads(data)
def scan(path):return {tuple(r) for r in read(path) if r[0]=='SM_West_Meadow'}
parser=argparse.ArgumentParser()
parser.add_argument('--fresh',type=Path)
args=parser.parse_args()
base=read(out/'baseline.json')
for k,h in base['sources'].items():
    if 'B03-grid' not in k:check(hashlib.sha256((home/k).read_bytes()).hexdigest()==h,k)
meta=read(folder/'B03-mask.json');q=meta['C1metres']
paths=read(folder/'B03-paths.json')
check(len(q)==26 and len(q['square'])==146 and len(paths['0'])>=145,'Review revision')
old=scan(veg/'live/verify-roots.json')
before=scan(veg/'B01/live/before-roots.json')
recent=scan(veg/'B02/live/verify-roots.json')
check(before<=old and len(before-recent)==373,'Snapshot mismatch')
rows=sorted(scan(args.fresh) if args.fresh else (old-before)|recent)
check(rows,'Empty')
X,Y,Z,T=base['frame']
def rot(x,y,t):
    c,s=m.cos(m.radians(t)),m.sin(m.radians(t))
    return x*c-y*s,x*s+y*c
def local(r):return (*rot((r[1]-X)/100,(r[2]-Y)/100,-T),(r[3]-Z)/100)
def world(x,y,z):
    a,b=rot(x,y,T)
    return X+100*a,Y+100*b,Z+100*z
def inside(x,y,poly):
    return sum((b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]))%2==1
def gap(p,b):
    x,y,z,t,w,h=b
    u,v=rot(p[0]-x,p[1]-y,-t)
    return max(abs(u)-w,abs(v)-h)
def az(a,b):return m.degrees(m.atan2(b[1]-a[1],b[0]-a[0]))
pts=[local(r) for r in rows]
S=read(home/'Zasevye/suburbways.json')['square']
def clamp(v):return max(0,min(1,v))
def section(j,d):
    j+=clamp((j-68)/4)*min(3,max(-2.1,d*.83-.211)+.81*clamp((-d-1)/1.3))
    i=min(74,int(j))
    x,y,t=[a+(b-a)*(j-i) for a,b in zip(S[i],S[i+1])][:3]
    u=d+3.35*clamp((j-57)/7)*clamp((73-j)/7)
    return [x-u*m.sin(t),y+u*m.cos(t)]
for j in range(73):
    for d,k in [(-4.59,j),(4.59,-1-j)]:
        check(m.dist(section(j,d),q['square'][k])<.0001,'New junction')
rack=next(r for r in meta['anchors'] if r[0]=='Rack')
check(m.dist(section(2.03,9.21),rack[1:3])<.001,'Rack moved')
def band(j,w):return [section(j,-w),section(j+1,-w),section(j+1,w),section(j,w)]
groups={};angles={};labels={};hits={};road={}
for k,poly in q.items():
    xx,yy=zip(*poly);l,r,b,u=min(xx),max(xx),min(yy),max(yy)
    check(440<l<r<552 and 105<b<u<180,k)
    ids=[i for i,(x,y,z) in enumerate(pts) if l<=x<=r and b<=y<=u and inside(x,y,poly)]
    hits[k]=ids
    for i in ids:
        labels.setdefault(i,[]).append(k)
        if k=='square':
            j,=[n for n in range(72) if inside(*pts[i][:2],band(n,4.59))]
            a,b1=paths['0'][2*j],paths['0'][2*j+2];t=az(a,b1)
            x,y=rot(pts[i][0]-a[0],pts[i][1]-a[1],-t)
            kind='bed' if inside(*pts[i][:2],band(j,2.48)) else 'walk'
            road[i]=[j,kind,y]
            tag=k+('/L' if y<0 else '/R')+'/'+str(j//4)
        else:tag=k;t=az(poly[0],poly[1])
        if len(labels[i])==1:
            groups.setdefault(tag,[]).append(i);angles.setdefault(tag,t)
check(all(not inside(*pts[i][:2],base['A2']) for i in labels),'Reserve')
outside=[p for i,p in enumerate(pts) if i not in labels and 435<p[0]<560 and 98<p[1]<190]
def corners(box):
    x,y,z,t,w,h=box
    return [[x+a,y+b] for a,b in (rot(u,v,t) for u,v in [(-w,-h),(w,-h),(w,h),(-w,h)])]
def fit(ids,t):
    a,b=zip(*(rot(*pts[i][:2],-t) for i in ids))
    z=[pts[i][2] for i in ids]
    return [*rot((min(a)+max(a))/2,(min(b)+max(b))/2,t),(min(z)+max(z))/2,t,(max(a)-min(a))/2+.04,(max(b)-min(b))/2+.04]
boxes=[];audit=[]
def group(tag,ids):
    t=angles[tag];box=fit(ids,t)
    x,y,z,t,w,h=box
    support=q[tag.split('/')[0]]
    ok=all(inside(*p,support) for p in corners(box))
    if not ok and len(ids)==1:
        for pad in (.02,.01,.005,.001):
            box[-2:]=[pad,pad]
            if all(inside(*p,support) for p in corners(box)):break
        x,y,z,t,w,h=box
        ok=all(inside(*p,support) for p in corners(box))
    if not ok and len(ids)==1:
        def line(a,b):
            t=az(a,b)
            u,v=rot(x-a[0],y-a[1],-t)
            return m.hypot(v,max(0,-u,u-m.dist(a,b))),v,t
        _,v,t=min(line(a,b) for a,b in zip(support,support[1:]+support[:1]))
        dx,dy=rot(0,m.copysign(.04-abs(v)/2,v),t)
        x+=dx;y+=dy;w=.005;h=.04
        box=[x,y,z,t,w,h]
        ok=all(inside(*p,support) for p in corners(box))
        check(ok and gap(pts[ids[0]],box)<=0,'Edge fit')
    clear=min((gap(p,box) for p in outside if abs(p[0]-x)<w+h+3 and abs(p[1]-y)<w+h+3),default=3)
    if len(ids)>1 and (not ok or clear<1.08 or max(w,h)>5 or w*h>len(ids)*.44):
        order=sorted(ids,key=lambda i:rot(*pts[i][:2],-t)[int(h>w)])
        group(tag,order[:len(ids)//2]);group(tag,order[len(ids)//2:]);return
    check(clear>0,'Exterior center')
    boxes.append(['B03/%03d'%len(boxes),*world(x,y,z),t+T,w,h])
    audit.append(dict(group=tag,ids=ids,clearance_capped_m=min(clear,3),contained=ok,review=clear<1.08 or not ok,corners=corners(box)))
for tag,ids in groups.items():
    safe=[]
    for i in ids:
        x,y,z=pts[i]
        if any(abs(u-x)<1.6 and abs(v-y)<1.6 and gap((u,v),fit([i],angles[tag]))<1.08 for u,v,h in outside):
            group(tag,[i])
        else:safe.append(i)
    if safe:group(tag,safe)
prior=[i for i in labels if any(abs(pts[i][2]-b[4])<=5.5 and gap(pts[i],b[2:])<=0 for b in base['masks'])]
check(sorted(i for a in audit for i in a['ids'])==sorted(labels),'Duplicate')
stats=dict(roots=len(rows),target=len(labels),recent=sum(rows[i] in recent for i in labels),bed=sum(v[1]=='bed' for v in road.values()),walk=sum(v[1]=='walk' for v in road.values()),wings=sum(any(k.startswith('wing') for k in ks) for ks in labels.values()),prior=len(prior),boxes=len(boxes),review=sum(a['review'] for a in audit))
print(stats)
print({k:len(v) for k,v in hits.items()})
plan=dict(enabled=False,source='fresh' if args.fresh else 'archive+B02',stats=stats,sha256=hashes,expected=base['graph'],surfaces=q,hits=hits,road=road,prior=prior,targets={i:dict(root=rows[i],c1=pts[i],in_B02=rows[i] in recent) for i in labels},boxes=boxes,audit=audit)
(out/('fresh.json' if args.fresh else 'proposal.json')).write_text(json.dumps(plan,indent=2),encoding='utf8')
import xml.etree.ElementTree as ET
svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1512 882',style='font-family:Segoe UI,Arial')
def sub(parent,n,**kw):return ET.SubElement(parent,n,{k:str(v) for k,v in kw.items()})
def label(x,y,t,size=18):
    sub(svg,'text',x=x,y=y,fill='#203747',style=f'font-size:{size}px;font-weight:600').text=t
sub(svg,'rect',width=1512,height=882,fill='#faf8f0')
label(42,53,'B03    /    square 72 → 0     ·     предварительная маска Meadow',31)
label(42,92,f"{len(q)} контуров    /    {len(labels)} центров    /    исключений в расчёте {len(boxes)}    /    запись отключена")
g=sub(svg,'svg',x=42,y=123,width=1428,height=660,viewBox='440 120 119 55',overflow='hidden')
def shape(poly,col,stroke):
    sub(g,'polygon',points=' '.join(f'{x:.5f},{y:.5f}' for x,y in poly),fill=col,stroke=stroke,style='stroke-width:.05')
shape([[440,120],[559,120],[559,175],[440,175]],'#e5ebdf','none')
for k,poly in q.items():shape(poly,'#b5c5ce' if k.startswith('wing') else '#dcd0b6','#736b59')
for j in range(72):shape(band(j,2.48),'#afaaa0','#afaaa0')
for a in audit:
    shape(a['corners'],'#f6dda6','#a47838')
    for i in a['ids']:
        x,y,z=pts[i]
        sub(g,'circle',cx=x,cy=y,r=.14,fill='#bc392a' if a['review'] else '#12655b')
for i in [0,3,12,24,36,49,57,64,72]:
    x,y=paths['0'][2*i][:2]
    label(35+12*(x-440),129+12*(y-120),str(i),15)
label(72,185,'Синим показаны новые объёмы. Светлым — тротуары и площадки.')
label(72,221,'Точки у кромок требуют сверки с текущими корнями в UE.')
for x,color,s in [(48,'#12655b','Центр Meadow'),(295,'#bc392a','Риск потерь снаружи'),(625,'#f6dda6','Локальное исключение'),(976,'#afaaa0','Проезжая часть')]:
    sub(svg,'rect',x=x,y=814,width=22,height=22,fill=color)
    label(x+35,832,s)
ET.ElementTree(svg).write(out/('fresh.svg' if args.fresh else 'proposal.svg'),encoding='utf-8',xml_declaration=True)




