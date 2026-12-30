import json, math, hashlib, random, struct, mmap
from pathlib import Path
from math import sin,cos,radians,dist,hypot
from collections import Counter
import xml.etree.ElementTree as ET
src=Path(__file__).resolve().parents[2]/'HOE/Saved/Zasevye'
out=src.parent/'Vegetation/W04/V02/edge05'
out.mkdir(parents=True,exist_ok=True)
hashes={}
def load(k):
    b=(src/(k+'.json')).read_bytes()
    hashes[k+'.json']=hashlib.sha256(b).hexdigest()
    return json.loads(b)
frame=load('castle_grid')[0]
ox,oy,oz,yaw=frame
c,s=cos(radians(yaw)),sin(radians(yaw))
def local(x,y,*_):return ((x-ox)*c+(y-oy)*s)/100,((y-oy)*c-(x-ox)*s)/100
def world(x,y):return ox+100*(x*c-y*s),oy+100*(x*s+y*c)
routes=load('cartways')
road=routes['Sheaves']
layers=['Rye','Stubble','Oats','Plough','Wheat','Cart','Rut']
# C1 metres. Window includes a margin around both lanes.
X,Y=-647.701,-662.644
def near(p,w=36,h=18):return abs(p[0]-X)<w and abs(p[1]-Y)<h
def segment(p,a,b):
    x,y=p;u,v=a[:2];dx,dy=b[0]-u,b[1]-v
    t=max(0,min(1,((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy or 1)))
    return hypot(x-u-t*dx,y-v-t*dy)
def poly(p,tri):
    ds=[];side=[]
    for a,b in zip(tri,tri[1:]+tri[:1]):
        ds.append(segment(p,a,b))
        side.append((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))
    return min(ds) if min(side)<0<max(side) or max(side)==min(side) else 0
triangles={}
for k in layers:
    ts=[[local(*p) for p in tri] for tri in load('strip_'+k)]
    triangles[k]=[t for t in ts if any(near(p,49,32) for p in t)]
def margin(p,ks):return min(poly(p,t) for k in ks for t in triangles[k])
def shifted(i,offset,a=0):
    x,y,_=road[i]
    dx,dy,_=[v-u for u,v in zip(road[i-1],road[i+1])]
    n=hypot(dx,dy)
    return x+(dx*a-dy*offset)/n,y+(dy*a+dx*offset)/n
furrow=[p for p in routes['Furrow2'] if near(p,40,26)]
def gate(p):return min(segment(p,a,b) for a,b in zip(furrow,furrow[1:]))
with (src.parent/'Sea/Landscape.raw').open('rb') as f:
    raw=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
hashes['../Sea/Landscape.raw']=hashlib.sha256(raw).hexdigest()
nx,ny,x0,y0,step,_,z0,dz=struct.unpack_from('<ii6d',raw)
def ground(p):
    x,y=world(*p)
    i,a=divmod((x-x0)/step,1);j,b=divmod((y-y0)/step,1)
    assert 0<=i<nx-1 and 0<=j<ny-1
    def h(u,v):return struct.unpack_from('<H',raw,56+2*int((j+v)*nx+i+u))[0]
    return z0+dz*(h(0,0)*(1-max(a,b))+h(1,1)*min(a,b)+h(1,0)*max(a-b,0)+h(0,1)*max(b-a,0))
def xyz(p):return [*world(*p),ground(p)]
error=max(abs(ground(p[:2])-oz-100*p[2]) for p in road+furrow if near(p))
assert error<.1
# Occupancy by export revision. Retain provenance even for historical seeds.
import re
def prior(name):
    b=(out.parent/name).read_bytes()
    hashes['../Vegetation/W04/V02/'+name]=hashlib.sha256(b).hexdigest()
    return json.loads(b)
trial=prior('trial.json')
assert all(trial['hashes_sha256'][k]==v for k,v in hashes.items() if not k.startswith('../Vegetation'))
saved=prior('live/saved.json')['actors']
actual=prior('live/verify-actors.json')
bounds=prior('live/verify-bounds.json')
radii={}
for key,box in bounds.items():
    x,y,z,u,v,w=map(float,re.findall(r'[-0-9.]+',box))
    radii[key]=hypot(max(abs(x),abs(u)),max(abs(y),abs(v)))/100
old=[]
for a in saved:
    kind,=[k for k,v in trial['assets'].items() if a['mesh']==v]
    assert any(label==a['label'] and dist(a['world'],[x,y,z])<.01 for label,x,y,z,_ in actual)
    old.append([local(*a['world']),radii[kind]*max(a['scale'][:2]),a['label'][-2:]])
assert len(old)==len(actual)==len(set(row[2] for row in old))==27
crop=prior('live/crop-radii.json')
roots=[(local(x,y),crop[k]*scale/100) for k,x,y,z,scale,_ in prior('live/verify-roots.json')]
assert len(roots)==84
reserve=trial['P01']['xy_m']
# Retain a continuous oblique break across the verge.
cut=[(-663.15,-660),(-661.8,-654)]
patches=[(-671.5,-657.86,2.1,.93,.21),(-669.6,-657.21,1.9,.63,-.12),
         (-667.5,-658.04,2.3,.96,-.14),(-665.25,-657.29,1.92,.94,.18),
         (-664.25,-658.40,1.2,.56,-.1),(-660.12,-658.20,1.95,.87,.13),
         (-658.41,-657.28,1.72,.87,-.06),(-656.98,-658.02,1.37,.64,-.21)]
def gaps(p,r):
    return dict(road=margin(p,layers[5:])-r,field=margin(p,layers[:5])-r,
        gate=gate(p)-5-r,P01=poly(p,reserve)-r,crop=min(dist(p,q)-w for q,w in roots)-r,
        old=min(dist(p,q)-w for q,w,_ in old)-r,break_m=segment(p,*cut)-.52-r)
rng=random.Random(40405)
plants=[];reject=Counter()
def offer(p,k):
    p=tuple(round(v,3) for v in p)
    high=k=='Bent'
    size=round(rng.uniform(.49,.59) if high else rng.uniform(.32,.47),3)
    z=round(rng.uniform(.68,.81) if high else rng.uniform(.19,.34),3)
    r=radii[k]*size
    if not (-673<=p[0]-r and p[0]+r<=-655 and -659.5<=p[1]-r and p[1]+r<=-655.5):
        reject['edge']+=1;return
    if any(dist(p,h['xy_m'])<max(.33,.51*(r+h['r_m'])) for h in plants):
        reject['spacing']+=1;return
    clearance=gaps(p,r)
    for name,value in clearance.items():
        if value<dict(road=.39,field=.33,old=.07,break_m=.01).get(name,.3):
            reject[name]+=1;return
    plants.append(dict(id='E%03d'%(len(plants)+1),asset=k,xy_m=p,ground_cm=xyz(p),
        scale=[size,size,z],yaw_deg=round(yaw+rng.uniform(-40,31),2),r_m=r,gaps_m=clearance))
for p in [(-671.35,-657.22),(-667.23,-657.29),(-665.59,-657.03),(-658.43,-657.11)]:
    offer(p,'Bent')
for _ in range(95):
    for x,y,a,b,t in patches:
        u,v=rng.uniform(-1,1),rng.uniform(-1,1)
        if u*u+v*v>rng.uniform(.52,1.19):continue
        offer((x+a*u*cos(t)-b*v*sin(t),y+a*u*sin(t)+b*v*cos(t)),'Grass')
assert plants and all(dist(local(*h['ground_cm']),h['xy_m'])<1e-6 for h in plants)
def coverage(group):
    # 5 cm samples of conservative horizontal envelopes, not blade coverage.
    cells=set()
    for (x,y),r,*_ in group:
        for i in range(max(0,int((x+673-r)*20)),min(360,int((x+673+r)*20)+1)):
            for j in range(max(0,int((y+659.5-r)*20)),min(80,int((y+659.5+r)*20)+1)):
                if dist((i*.05-672.975,j*.05-659.475),(x,y))<=r:cells.add((i,j))
    return round(len(cells)/28800,4)
summary=dict(counts=dict(Counter(h['asset'] for h in plants)),rejected=dict(reject),
    min_gaps_m={k:min(h['gaps_m'][k] for h in plants) for k in plants[0]['gaps_m']},
    min_step_m=min(dist(a['xy_m'],b['xy_m']) for a in plants for b in plants if a!=b),
    envelopes=[coverage(old),coverage(old+[(h['xy_m'],h['r_m']) for h in plants])])
print(summary)
data=dict(id='VEG-W04-05',enabled=False,requires_live_check=True,seed=40405,origin_cm_deg=frame,
    window_m=[-673,-659.5,-655,-655.5],break_axis_m=cut,break_width_m=1.04,
    P01_m=reserve,excluded_actors=old,assets=trial['assets'],summary=summary,sha256=hashes,
    groups=[dict(mesh=k,instances=[h for h in plants if h['asset']==k]) for k in ['Grass','Bent']])
(out/'edge.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1500',height='920',viewBox='0 0 1500 920')
def elem(g,kind,**kw):
    return ET.SubElement(g,kind,{k.replace('_','-'):str(v) for k,v in kw.items()})
def label(x,y,msg,size=20,color='#243f36',anchor='start'):
    elem(svg,'text',x=x,y=y,font_size=size,fill=color,font_family='Segoe UI, sans-serif',text_anchor=anchor).text=msg
def coords(ps):return ' '.join(f'{x:.4f},{y:.4f}' for x,y,*_ in ps)
elem(svg,'rect',width=1500,height=920,fill='#f8f5e9')
label(50,53,'Засевье    /    Нижний ярус у Sheaves',34)
label(1450,51,'VEG-W04-05    •    V02    /    ПРОЕКТ',19,anchor='end')
label(50,92,'Камера edge     /     C1, метры     /     +X →   +Y ↓     /     18 × 4 м     /     центры и расчётные габариты')
def panel(top,detail):
    scale=70 if detail else 20
    x0,y0=(-674,-661) if detail else (-683,-667)
    height=420 if detail else 280
    g=elem(svg,'svg',x=50,y=top,width=1400,height=height,viewBox=f'{x0} {y0} {1400/scale} {height/scale}',overflow='hidden')
    elem(g,'rect',x=x0,y=y0,width=1400/scale,height=height/scale,fill='#e1e4c8')
    for key in layers:
        color={'Cart':'#c3a584','Rut':'#997655','Plough':'#b68c64'}.get(key,'#e1bd77')
        for tri in triangles[key]:
            elem(g,'polygon',points=coords(tri),fill=color,stroke=color,stroke_width=.018)
    if not detail:
        elem(g,'polyline',points=coords(furrow),stroke='white',stroke_width=10,opacity=.55,fill='none')
        elem(g,'polygon',points=coords(reserve),stroke='#823455',fill='#db92aa',stroke_width=.09)
    elem(g,'rect',x=-673,y=-659.5,width=18,height=4,fill='none',stroke='#486550',stroke_dasharray='.15 .09',stroke_width=1.6/scale)
    if detail:
        elem(g,'polyline',points=coords(cut),stroke='#fcf5dd',stroke_width=1.04,opacity=.8,fill='none')
    for (x,y),r,n in old:
        elem(g,'circle',cx=x,cy=y,r=r,fill='#3a6279',stroke='#204158',stroke_width=1/scale)
        if detail and -674<x<-654:label(50+(x-x0)*scale,top+(y-y0)*scale+6,n,17,'white','middle')
    for h in plants:
        x,y=h['xy_m'];r=h['r_m'];t=h['yaw_deg']-yaw
        col='#b56916' if h['asset']=='Bent' else '#357339'
        elem(g,'circle',cx=x,cy=y,r=r,fill=col,opacity=.26)
        el=elem(g,'ellipse',cx=x,cy=y,rx=r*.62,ry=r*.24,transform=f'rotate({t} {x} {y})',fill=col)
        elem(el,'title').text=h['id']+' '+str(h['xy_m'])
    if detail:
        elem(g,'path',d='M-673 -660.35h2m-2 -.08v.16m2 -.16v.16',stroke='#352e26',stroke_width=.03)
        label(190,top+36,'2 м',17,anchor='middle')
        label(812,top+40,'Разрыв',17,anchor='middle')
        label(1400,top+36,'Кромка тракта',18,anchor='end')
    else:
        label(155,top+90,'Sheaves    →',18)
        label(763,top+93,'Furrow2   /   10 м',17,anchor='middle')
        label(1090,top+153,'P01',18,anchor='middle')
        label(425,top+250,'Пробная полоса',17,anchor='middle')
panel(115,True)
label(50,574,'●  Сохранено в UE',19,'#3a6279')
label(345,574,'●  Низкая трава',19,'#357339')
label(610,574,'●  Метёлки',19,'#a0550c')
label(845,574,'■  Резерв ограды',19,'#823455')
label(1450,574,'Ниже — положение у въезда',18,anchor='end')
panel(597,False)
label(50,905,'Пунктир — границы пробы. Светлая полоса внизу — свободный въезд. Новые растения не размещены.',17)
ET.ElementTree(svg).write(out/'edge.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'edge.svg')
