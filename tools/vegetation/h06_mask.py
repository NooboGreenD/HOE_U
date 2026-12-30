"""VEG-W04-06, offline delta only. Python standard library."""
from pathlib import Path
from math import sin,cos,radians,degrees,atan2,dist,hypot
from collections import Counter
import json,hashlib,xml.etree.ElementTree as ET
src=Path(__file__).resolve().parents[2]/'HOE/Saved/Zasevye'
out=src.parent/'Vegetation/W04/H06'
out.mkdir(parents=True,exist_ok=True)
hashes={}
def load(k):
    b=(src/(k+'.json')).read_bytes()
    hashes[k]=hashlib.sha256(b).hexdigest()
    return json.loads(b)
def write(k,data):
    (out/(k+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
prefix='C1Review/H06/H06-'
plan=load(prefix+'plan')
review=load(prefix+'review')
roots=load(prefix+'meadow')
paths=load('aprons')
frame=load('C1Review/H03-survey')['frame']
assert frame==load('castle_grid')[0]
X,Y,Z,T=frame
def rot(x,y,t):
    c,s=cos(radians(t)),sin(radians(t))
    return c*x-s*y,s*x+c*y
def world(x,y,z):
    a,b=rot(x,y,T)
    return X+100*a,Y+100*b,Z+100*z
def local(x,y):return rot((x-X)/100,(y-Y)/100,-T)
base=load('C1Review/H05-mask')+load('../Vegetation/W04/live/applied-mask')
initial=load('../Vegetation/W04/live/saved')
assert len(base)==initial['points']==179
def gap(p,b):
    _,x,y,z,t,w,h=b
    a,c=rot(p[0]-x,p[1]-y,-t)
    return hypot(max(0,abs(a)-w),max(0,abs(c)-h))
def fromworld(b):
    tag,x,y,z,t,w,h=b
    return [tag,*local(x,y),(z-Z)/100,t-T,w,h]
old=[fromworld(b) for b in base if dist(local(*b[1:3]),(423,21))<40]
boxes=[];omitted=[];polys=[]
def covered(pts,bs,depth=0):
    # Convex containment per child proves full union coverage, not just vertices.
    if any(all(gap(p,b)<1e-8 for p in pts) for b in bs):return True
    if depth==7 or any(min(gap(p,b) for b in bs)>1e-8 for p in pts):return False
    def mid(a,b):return tuple((x+y)/2 for x,y in zip(a,b))
    edges=[mid(a,b) for a,b in zip(pts,pts[1:]+pts[:1])]
    centre=mid(edges[0],edges[2])
    return all(covered([p,edges[j],centre,edges[j-1]],bs,depth+1) for j,p in enumerate(pts))
def fit(tag,pts,t,z,pad):
    a,b=zip(*(rot(x,y,-t) for x,y in pts))
    x,y=rot((min(a)+max(a))/2,(min(b)+max(b))/2,t)
    box=[tag,x,y,z,t,(max(a)-min(a))/2+pad,(max(b)-min(b))/2+pad]
    assert all(gap(p,box)<1e-8 for p in pts)
    polys.append((tag,pts))

    if tag.startswith("approach") and covered(pts,[q for q in old if abs(q[3]-z)<2]):
        omitted.append(tag)
    else:boxes.append(box)
def inside(p,ps):
    x,y=p
    return sum((b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in zip(ps,ps[1:]+ps[:1]))%2
def classify(p):
    for i,rec in plan.items():
        for name,key in [('inside','shell'),('foundation','foundation'),('stairs','stairs'),('path','approach')]:
            if inside(p,rec[key]):return i+'/'+name
    return None
for i,r in plan.items():
    label=f'{int(i):03}'
    a,=[v for v in review if v['label']=='W04_Burgess_'+label]
    assert dist(local(*a['world'][:2]),r['base'][:2])<.002
    assert abs((a['yaw']-T-r['yaw']+180)%360-180)<.01
    assert all(inside(p,r['foundation']) for p in r['shell'])
    fit('house/'+label,r['foundation'],r['yaw'],r['floorZ'],.4)
    path=paths[int(i)]
    fit('steps/'+label,r['stairs'],r['yaw'],(r['floorZ']+path[0][2])/2,.4)
    assert gap(r['threshold'],boxes[-2])==0
    a=r['approach'];n=len(path)
    assert len(a)==2*n==22
    for j,(p,q) in enumerate(zip(path,path[1:])):
        pts=[a[j],a[j+1],a[-j-2],a[-j-1]]
        assert abs(dist(pts[0],pts[3])-2.46)<1e-6
        assert dist(p[:2],[(v+w)/2 for v,w in zip(pts[0],pts[3])])<1e-6
        t=degrees(atan2(q[1]-p[1],q[0]-p[0]))
        fit(f'approach/{label}/{j:02}',pts,t,(p[2]+q[2])/2,.27)
assert all(covered(pts,boxes+old) for _,pts in polys)
delta=[[tag,*world(x,y,z),T+t,w,h] for tag,x,y,z,t,w,h in boxes]
boxes=list(map(fromworld,delta))
assert all(covered(pts,boxes+old) for _,pts in polys)
records=[]
for idx,(_,x,y,z,k) in enumerate(roots):
    p=local(x,y);elev=(z-Z)/100
    def hits(bs):return [b[0] for b in bs if abs(elev-b[3])<=5.5 and gap(p,b)==0]
    key=classify(p)
    match=hits(boxes)
    assert not key or match or hits(old)
    records.append(dict(index=idx,xy=p,z=elev,kind=key,delta=match,prior=hits(old),
        near=not match and min(gap(p,b) for b in boxes)<.73*k))
counts=Counter(v['kind'] for v in records if v['kind'])
assert counts=={i+'/'+k:len(rows) for i,r in plan.items() for k,rows in r['roots'].items()}
stats=dict(on_surface=counts,delta_centres=sum(bool(r['delta']) for r in records),
           extra=sum(bool(r['delta']) and not r['kind'] for r in records),
           nearby=sum(r['near'] for r in records),prior=sum(bool(r['prior']) for r in records))
print(stats,len(delta),omitted)
write('delta',delta)
write('check',dict(id='VEG-W04-06',enabled=False,frame=frame,sha256=hashes,expected_graph=initial,
    fields=['id','worldX_cm','worldY_cm','worldZ_cm','yaw_deg','halfX_m','halfY_m'],
    omitted=omitted,stats=stats,roots=records))
svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1300',height='984',viewBox='0 0 1300 984')
def elem(g,kind,**kw):
    return ET.SubElement(g,kind,{k.replace('_','-'):str(v) for k,v in kw.items()})
def label(x,y,msg,size=20,color='#273f3b'):
    elem(svg,'text',x=x,y=y,font_size=size,fill=color,font_family='Segoe UI, sans-serif').text=msg
elem(svg,'rect',width=1300,height=984,fill='#faf6eb')
label(42,53,'Чернокорье    /    Подходы к porters',34)
label(42,88,'VEG-W04-06    •    Контуры H06    /    C1   +X →   +Y ↓    /    Расчёт до применения в UE')
g=elem(svg,'svg',x=42,y=118,width=840,height=840,viewBox='407 6 30 30',overflow='hidden')
elem(g,'rect',x=407,y=6,width=30,height=30,fill='#e2e8d2')
for arr,col in [(old,'#a8c3d2'),(boxes,'#d57f5b')]:
    for tag,x,y,z,t,w,h in arr:
        e=elem(g,'rect',x=-w,y=-h,width=2*w,height=2*h,fill=col,transform=f'translate({x} {y}) rotate({t})')
        elem(e,'title').text=tag
for i,r in plan.items():
    for k,color in [('foundation','#e7c68e'),('shell','#f8e6c2'),('stairs','#b7966d'),('approach','#ddc9aa')]:
        elem(g,'polygon',points=' '.join(f'{x},{y}' for x,y in r[k]),fill=color,stroke='#856856',stroke_width=.045)
    x,y,z=r['threshold']
    elem(g,'circle',cx=x,cy=y,r=.2,fill='#153668')
for r in records:
    x,y=r['xy']
    color='#9b2427' if r['kind'] else '#de6706' if r['delta'] else '#49734e'
    elem(g,'circle',cx=x,cy=y,r=.105 if r['delta'] else .068,fill=color)
for i,r in plan.items():
    x,y,z=r['base']
    elem(g,'rect',x=x-1,y=y-.54,width=2,height=1.08,rx=.17,fill='#49392c')
    label(42+28*(x-407)-17,118+28*(y-6)+7,'0'+i,19,'white')
label(918,156,'19 новых контуров',28)
for j,(txt,color) in enumerate([('■  Добавка Meadow','#b85636'),('■  Существующая H05','#41718a'),('●  Порог','#153668'),('●  На поверхности   129','#9b2427'),('●  В запасе маски   25','#b65409'),('●  Вне добавки','#49734e')]):
    label(918,211+40*j,txt,21,color)
for j,msg in enumerate(['Корни по H06-meadow','                                  015       016','Пол                            32         39','Основание                 7         25','Ступени                      5           4','Подход                       9           8','Всего                        53         76']):
    label(918,523+40*j,msg,22 if not j else 20)
label(918,838,'Фрагменты у дороги уже',19)
label(918,866,'покрыты маской porters.',19)
elem(svg,'path',d='M920 920h140m-140 -6v12m140 -12v12',stroke='#243c34',stroke_width=2)
label(1080,927,'5 м')
ET.ElementTree(svg).write(out/'h06.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'h06.svg')
