"""VEG-B03. No engine. Unchanged baseline and optional C1metres review."""
from pathlib import Path
import math as m,json,hashlib,argparse
import xml.etree.ElementTree as ET
home=Path(__file__).resolve().parents[2]/'HOE/Saved'
veg='Vegetation/W04/'
src='Zasevye/'
out=home/veg/'B03'
out.mkdir(exist_ok=True)
parser=argparse.ArgumentParser()
parser.add_argument('--mask',type=Path)
parser.add_argument('--roots',type=Path)
args=parser.parse_args()
hashes={}
def check(ok,msg):
    if not ok:raise ValueError(msg)
def read(k):
    p=(home/k).resolve()
    check(p.is_relative_to(home.resolve()) and p.suffix=='.json','Saved JSON only')
    data=p.read_bytes()
    hashes[p.relative_to(home).as_posix()]=hashlib.sha256(data).hexdigest()
    return json.loads(data)
def emit(k,v):
    (out/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def rot(x,y,t):
    c,s=m.cos(m.radians(t)),m.sin(m.radians(t))
    return x*c-y*s,x*s+y*c
X,Y,Z,T=read(src+'castle_grid.json')[0]
def local(x,y,z):return (*rot((x-X)/100,(y-Y)/100,-T),(z-Z)/100)
def at(x,y,t,u,v):
    a,b=rot(u,v,t)
    return [x+a,y+b]
def rect(x,y,t,w,l,h):return [at(x,y,t,u,v) for u,v in [(-w,l),(w,l),(w,h),(-w,h)]]
def edges(q):return zip(q,q[1:]+q[:1])
def inside(p,q):
    x,y=p[:2]
    return sum((b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in edges(q))%2==1
def dist(p,q):
    x,y=p[:2]
    def side(a,b,c,d):
        u,v=c-a,d-b
        f=min(1,max(0,((x-a)*u+(y-b)*v)/(u*u+v*v))) if u or v else 0
        return m.hypot(x-a-u*f,y-b-v*f)
    return min(side(*a,*b) for a,b in edges(q))
def gap(p,b):
    _,_,x,y,z,t,w,h=b
    u,v=rot(p[0]-x,p[1]-y,-t)
    return max(abs(u)-w,abs(v)-h)
parts=[('H05',src+'C1Review/H05-mask',45),('square',veg+'live/applied-mask',134),('H06',veg+'H06/delta',19),('H07',veg+'H07/live/applied-mask',20),('B01',veg+'B01/live/applied-mask',236),('B02',veg+'B02/live/applied-mask',2)]
masks=[]
for k,path,n in parts:
    rows=read(path+'.json')
    check(len(rows)==n,k)
    for tag,x,y,z,t,w,h in rows:masks.append([k,tag,*local(x,y,z),t-T,w,h])
graph=read(veg+'B02/live/saved.json')
verified=read(veg+'B02/live/verify-ok.json')
check(graph['points']==len(masks)==456 and all(graph[k]==verified[k] for k in ('sha','digest')),'Graph drift')
check(graph['sha']=='3283fecef7bb98cf7a928c616f313b244668c506cc2e5631515c1b8040bc9557','Check new baseline')
roads=read(src+'suburbways.json')
homes=read(src+'blocks.json')
paths=read(src+'aprons.json')
front=read(src+'C1Review/T02-saved.json')
reserve=read(src+'C1Review/C1-V01.json')['sites']['A2']['xy']
surfaces={}
def strip(tag,rows):
    pairs=[[[x-a,y-b],[x+a,y+b]] for x,y,a,b in rows]
    for i,(l,r) in enumerate(zip(pairs,pairs[1:])):surfaces[tag+'/'+str(i)]=l+r[::-1]
strip('road/square',[(x,y,-m.sin(t)*w*1.023,m.cos(t)*w*1.023) for x,y,t,w,*_ in roads['square']])
for i in [132,133]:
    _,(x,y,z),t,k,L,*_=homes[i]
    surfaces[f'house/{i}']=rect(x,y,t,4.785*k,-4.8515*k,4.8515*k)
    surfaces[f'steps/{i}']=rect(x,y,t,1.436,4.78*k-.009,4.78*k+L+.009)
    a,b=rot(1.23,0,t)
    strip(f'approach/{i}',[(u,v,a,b) for u,v,h in paths[i]])
control={}
for tag,q in surfaces.items():
    i,=[i for i,b in enumerate(masks) if b[:2]==['square',tag]]
    control[tag]=dict(mask_index=i,min_margin_m=-max(gap(p,masks[i]) for p in q))
    check(control[tag]['min_margin_m']>=0,tag)
check(len(control)==99,'Missing segment')
b01=read(src+'C1Review/B01/B01-mask.json')['C1metres']
verify=read(veg+'B02/live/verify-roots.json')
archive=read(veg+'live/verify-roots.json')
def roots(rows):
    return [(i,local(*r[1:4]),abs(r[4])*.724645768) for i,r in enumerate(rows) if r[0]=='SM_West_Meadow']
def audit(polys,rr):
    result={}
    for tag,q in polys.items():
        x,y=zip(*q);a,b,c,d=min(x),min(y),max(x),max(y)
        contacts=[];hits=[]
        for i,p,r in rr:
            if not (a-r<=p[0]<=c+r and b-r<=p[1]<=d+r):continue
            if inside(p,q):hits.append(i)
            elif dist(p,q)<=r:contacts.append(i)
        result[tag]=dict(inside=hits,edge=contacts)
    return result
def summary(a):return {k:len(set(i for v in a.values() for i in v[k])) for k in ('inside','edge')}
old=roots(archive);recent=roots(verify)
# Separate historical sources; never infer empty areas from a truncated scan.
anchors={132:3,133:12,134:49,135:57}
links={i:dict(sample=j,offset_m=m.dist(homes[i][-2:],roads['square'][j][:2])) for i,j in anchors.items()}
check(all(r['offset_m']<.5 for r in links.values()),'Anchor drift')
route=roads['square'][72::-1]
grid=read(src+'C1Review/B03/B03-grid.json')
zones={k:v for k,v in surfaces.items() if k not in ('road/square/72','road/square/73','road/square/74')}
zones.update({'B01/'+k:v for k,v in b01.items() if k in ('porters','008','008L','008R','arch','court')})
last=audit(zones,recent);first=audit({k:q for k,q in surfaces.items() if k in zones},old)
scope=[k for k,q in zones.items() if all(m.dist(p,(527,121))<=37 for p in q)]
stats=dict(old_square=summary(first),B02_visible=summary({k:last[k] for k in scope}),covered_segments=[int(k.split('/')[-1]) for k in scope if k.startswith('road/')],margin=min(v['min_margin_m'] for v in control.values()))
emit('baseline',dict(graph=graph,route_72_to_0=route,anchors=links,grid_rows=len(grid),frame=[X,Y,Z,T],masks=masks,fields=['source','tag','x','y','z','yaw','half_width','half_depth'],sources=hashes,stats=stats,surfaces=zones,control=control,T02=front,A2=reserve,old_square=first,B02_scan=last,B02_full_xy=scope))
emit('pending',dict(enabled=False,revision='Awaiting builder contours',expected=graph,delta=[]))
print(stats)
if args.mask:
    data=read(args.mask.resolve())
    q=data['C1metres']
    check(q and all(len(poly)>=3 and all(len(p)==2 and 430<p[0]<580 and 88<p[1]<190 for p in poly) for poly in q.values()),'Review frame and limits')
    result=dict(enabled=False,sha256=hashes,graph=graph,delta=[],old=audit(q,old),B02=audit(q,recent))
    if args.roots:
        fresh=roots(read(args.roots.resolve()))
        check(fresh,'Missing Meadow')
        review=audit(q,fresh)
        result.update(fresh=review)
        ids={i for v in review.values() for i in v['inside']}
        result['review_only']=[dict(index=i,c1=p,existing=[j for j,b in enumerate(masks) if abs(p[2]-b[4])<=5.5 and gap(p,b)<=0],reserve=inside(p,reserve),clearance=min((m.dist(p[:2],v[:2]) for j,v,r in fresh if j not in ids),default=None)) for i,p,r in fresh if i in ids]
    emit('review-'+hashlib.sha256(json.dumps(hashes).encode()).hexdigest()[:10],result)
svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1470 976',style='font-family:Segoe UI,Arial')
def add(g,n,**kw):return ET.SubElement(g,n,{k:str(v) for k,v in kw.items()})
def label(x,y,t,size=18,color='#1f3b49'):
    add(svg,'text',x=x,y=y,fill=color,style=f'font-size:{size}px;font-weight:600').text=t
add(svg,'rect',width=1470,height=976,fill='#faf9f2')
label(52,53,'B03    /    №008  —  square  —  №133 и №132',31)
label(52,92,'Исходные покрытия   ·   C1, метры   ·   шаг сетки 10 м   ·   +Y вниз   ·   новые контуры ожидаются')
g=add(svg,'svg',x=50,y=120,width=1364,height=748,viewBox='446 106 124 68',overflow='hidden')
def shape(q,fill,stroke='#fff',opacity=1):
    add(g,'polygon',points=' '.join(f'{x:.3f},{y:.3f}' for x,y in q),fill=fill,stroke=stroke,opacity=opacity,style='stroke-width:.055')
shape(rect(508,140,0,62,-34,34),'#e7ebdf')
for x in range(450,570,10):
    add(g,'path',d=f'M{x} 106v68',stroke='#c3cdbf',style='stroke-width:.06')
    label(37+11*(x-446),890,str(x),14)
for y in range(110,174,10):
    add(g,'path',d=f'M446 {y}h124',stroke='#c3cdbf',style='stroke-width:.06')
    label(10,125+11*(y-106),str(y),14)
for _,tag,x,y,z,t,w,h in masks:shape(rect(x,y,t,w,-h,h),'#92b9ac','#548478',.53)
shape(reserve,'#d7c6de','#8b709c',.84)
for k,q in zones.items():
    shape(q,('#287683' if k in scope else '#bb7d39') if k.startswith('road/') else '#ac977a')
for i in [8,132,133]:
    _,(x,y,z),t,k,*_=homes[i]
    shape(rect(x,y,t,4.785*k,-4.8515*k,4.8515*k) if i!=8 else read(src+'C1Review/H07/H07-plan.json')['8']['shell'],'#34485c')
    label(33+11*(x-446),126+11*(y-106),f'{i:03}',16,'white')
for i in [0,3,12,20,30,40,46,49,57,65,72]:
    x,y=roads['square'][i][:2]
    label(44+11*(x-446),87+11*(y-106),str(i),15)
for i,j in anchors.items():
    x,y=roads['square'][j][:2]
    add(g,'circle',cx=x,cy=y,r=.38,fill='#fff')
    if i>=134:label(26+11*(x-446),196+11*(y-106),f'№{i}',16)
label(1288,651,'А2',22)
label(120,226,'square 72 → 0   ·   подходы и дома №132–133',22)
label(120,268,'Исходные исключения покрывают все 96 участков.',18)
label(120,303,'Добавлено 0. Кромки нового мощения пока неизвестны.',18)
for x,c,t in [(50,'#bb7d39','0–45   ·   архив square'),(350,'#287683','46–71   ·   в радиусе B02'),(680,'#92b9ac','Прежние маски'),(956,'#ac977a','Подходы и B01'),(1215,'#d7c6de','Резерв А2')]:
    add(svg,'rect',x=x,y=924,width=22,height=22,fill=c)
    label(x+35,942,t)
ET.ElementTree(svg).write(out/'route.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'route.svg')
