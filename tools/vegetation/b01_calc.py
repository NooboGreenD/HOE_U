"""Offline B01, corrected C1metres export only."""
from b01 import *
key='C1Review/B01/B01-'
data=read(key+'mask')
require(hashes[key+'mask']=='7a75db7d8dd2727905cd553b1e39f23d189a6fb1e590a3e9feefd5754143418d','Review new contours')
A,B,H=data['base'];R=data['yaw']
require(building['base']==data['base'] and R==building['yaw'],'H07 drift')
def uv(x,y):return rot(x-A,y-B,-R)
def xy(x,y):
    a,b=rot(x,y,R)
    return A+a,B+b
polys={k:[(round(u,3),round(v,4)) for u,v in (uv(*p) for p in q)] for k,q in data['C1metres'].items()}
require(len(polys)==25 and all(-25<=x<=22 and -11<y<27 for q in polys.values() for x,y in q),'Bounds')
require(polys['arch'][:2]==polys['court'][2:][::-1],'Disconnected arch')
grid=[(x,y,z) for x,y,z,n in read(key+'grid') if str(n).startswith('Landscape') and z is not None]
old=[[uv(*p) for p in corners(b)] for b in masks if abs(b[3]-H)<5.5 and abs(area(intersect([uv(*p) for p in corners(b)],abox(-26,-12,23,28))))>1e-7]
def bands(x):
    spans=[]
    for q in polys.values():
        hits=sorted(b+(d-b)*(x-a)/(c-a) for (a,b),(c,d) in edges(q) if min(a,c)<=x<max(a,c))
        require(len(hits) in (0,2),'Non monotone')
        if hits:spans.append(hits)
    merged=[]
    for lo,hi in sorted(spans):
        if merged and lo<=merged[-1][1]+.0002:merged[-1][1]=max(merged[-1][1],hi)
        else:merged.append([lo,hi])
    return merged
xs=sorted({x for q in polys.values() for x,y in q}|{4.52,4.56})  # historic verge root 918
tiles=[];surface=0
def slab(a,b):
    global surface
    left,right=bands(a+1e-8),bands(b-1e-8)
    require(len(left)==len(right),'Topology')
    if any(max(abs(l-r),abs(h-s))>.085 for (l,h),(r,s) in zip(left,right)):
        slab(a,(a+b)/2);slab((a+b)/2,b);return
    for (l,h),(r,s) in zip(left,right):
        surface+=(b-a)*(h+s-l-r)/2
        y,z=min(l,r),max(h,s)
        for t in reversed(tiles):
            if t[2]==a and abs(t[1]-y)<.00001 and abs(t[3]-z)<.00001 and b-t[0]<10:
                t[2]=b;break
        else:tiles.append([a,y,b,z])
for a,b in zip(xs,xs[1:]):slab(a,b)
boxes=[]
for a,y,b,z in tiles:
    parts=remainder(abox(a,y,b,z),old)
    spans=[]
    for p in sorted(parts,key=lambda p:min(v for u,v in p)):
        l=min(v for u,v in p);r=max(v for u,v in p)
        if spans and l<=spans[-1][1]+.025:spans[-1][1]=max(spans[-1][1],r)
        else:spans.append([l,r])
    for l,r in spans:
        count=math.ceil((r-l)/10)
        for i in range(count):
            boxes.append([a-.001,l+(r-l)*i/count-.001,b+.001,l+(r-l)*(i+1)/count+.001])
def match(p,x,y):return p[0]<=x<=p[2] and p[1]<=y<=p[3]
delta=[];zerr=[]
for i,p in enumerate(boxes):
    a,l,b,r=p;x,y=(a+b)/2,(l+r)/2
    zs=[h for u,v,h in grid if match(p,u,v)] or [min(grid,key=lambda row:dist(row[:2],[x,y]))[2]]
    h=(max(zs)+min(zs))/2
    zerr.append(max(zs)-h)
    delta.append([f'B01/{i:03}',*world(*xy(x,y),H+h),T+R,(b-a)/2,(r-l)/2])
require(max(zerr)<5,'Slope')
residual=sum(abs(area(f)) for t in tiles for f in remainder(abox(*t),old+[abox(*p) for p in boxes if p[0]<t[2] and p[2]>t[0]]))
require(residual<.00001,'Coverage')
hits=[];outside=[]
for j,(x,y,z,scale) in enumerate(roots):
    u,v=uv(x,y)
    on=any(l<=v<=r for l,r in bands(u))
    masked=any(match(p,u,v) and abs(local(*d[1:4])[2]-z)<5.5 for p,d in zip(boxes,delta))
    if on:hits.append(j);require(masked,'Missed historic root')
    elif masked:outside.append(j)
emit('delta',delta)
stats=dict(points=len(delta),surface_m2=surface,tile_extra_m2=sum((b-a)*(r-l) for a,l,b,r in tiles)-surface,residual_m2=residual,landscape_max_dz=max(zerr),historic_hits=len(hits),historic_outside=outside)
print(stats)
emit('calculation',dict(enabled=False,graph=state,frame=frame,sha256=hashes,stats=stats,boxes=boxes,delta_sha256=hashlib.sha256((out/'delta.json').read_bytes()).hexdigest()))

require(not outside,'Verge')
svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1450 1100',style='font-family:Segoe UI,Arial')
add(svg,'rect',width=1450,height=1100,fill='#f8f6ee')
def title(x,y,t,size=18,color='#1f3946'):
    add(svg,'text',x=x,y=y,fill=color,style=f'font-size:{size}px;font-weight:600').text=t
title(48,52,'B01    /    №008   ·   новое мощение и двор',33)
title(48,85,'Расчёт Meadow   /   оси фасада №008 в метрах   /   +Y к улице   /   сетка 5 м')
g=add(svg,'svg',x=45,y=120,width=1100,height=924,viewBox='-26 -13 50 42',overflow='hidden')
shape(abox(-26,-13,24,29),'#e1eadb')
for i in range(-25,25,5):
    add(g,'path',d=f'M{i} -13v42',stroke='#c0cfbd',style='stroke-width:.04')
    title(55+22*(i+26),1070,str(i),14)
for i in range(-10,30,5):
    add(g,'path',d=f'M-26 {i}h50',stroke='#c0cfbd',style='stroke-width:.04')
    title(9,126+22*(i+13),str(i),14)
for q in old:shape(q,'#83bfb0','#57968a',.6)
for k,q in polys.items():shape(q,'#c4b799' if k=='porters' else '#dcd0b6','#584934',.8)
for p in boxes:shape(abox(*p),'#edaa55','#a76028',.65)
for k,q in polys.items():shape(q,'none','#473e30')
for j,(x,y,*_) in enumerate(roots):
    u,v=uv(x,y)
    add(g,'circle',cx=round(u,3),cy=round(v,3),r=.088,fill='#873e27' if j in hits else '#366339')
u,v=uv(527,121)
add(g,'circle',cx=u,cy=v,r=30,fill='none',stroke='#a24648',style='stroke-width:.065;stroke-dasharray:.24 .2')
for x,y,t in [(-16,2,'west'),(-21,3,'007'),(-7,7,'008L'),(4,8,'008R'),(8.6,0,'двор'),(8.6,5.9,'арка'),(12,-5.7,'shed'),(6,-9,'rear'),(18,23,'022'),(18,9,'009R'),(-9,13,'porters'),(-21,20,'opp. 0'),(-14,21,'opp. 1'),(-8,23,'opp. 2'),(-1,24,'opp. 3'),(0,0,'№008')]:
    add(svg,'text',x=45+22*(x+26),y=125+22*(y+13),style='text-anchor:middle;font-weight:bold;font-size:16px;fill:#1b3443;stroke:#fff9e9;stroke-width:3px;paint-order:stroke').text=t
for i,(c,t) in enumerate([('#83bfb0','Старая маска'),('#c4b799','Контуры B01'),('#edaa55','Дополнение'),('#873e27','Meadow внутри'),('#366339','Meadow снаружи'),('#a24648','Контроль 30 м')]):
    y=180+60*i
    add(svg,'rect',x=1170,y=y-16,width=20,height=20,fill=c)
    title(1200,y,t)
for i,t in enumerate(['25 контуров',f'{len(delta)} исключений',f'{len(hits)} центров внутри','Срез H07','№022 проверить','после передачи UE','Без записи в граф']):
    title(1170,645+43*i,t,19)
ET.ElementTree(svg).write(out/'B01.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'B01.svg')

