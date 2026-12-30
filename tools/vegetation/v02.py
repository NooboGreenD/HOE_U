import json, math, hashlib, random, struct, mmap
from pathlib import Path
from math import sin,cos,radians,dist,hypot
from collections import Counter
import xml.etree.ElementTree as ET
src=Path(__file__).resolve().parents[2]/'HOE/Saved/Zasevye'
out=src.parent/'Vegetation/W04/V02'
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
occupied=[];counts={}
for file in sorted(src.glob('seed_*.json')):
    hits=Counter()
    for k,rows in load(file.stem).items():
        for i,row in enumerate(rows):
            p=local(*row)
            if near(p,44,26):
                hits[k]+=1
                radius=5 if k in ('Hazel','Alders','Oaks') else 2
                occupied.append([file.stem,k,i,p,radius])
    counts[file.stem]=dict(hits)
masks=load('acre_mask')
def masked(p):
    x,y=world(*p)
    return any(abs(x-a)<=w and abs(y-b)<=h for a,b,w,h in masks)
def clearance(p):
    return min((dist(p,q)-r for _,_,_,q,r in occupied),default=1000)
granges=load('granges')
links=list(load('postpaths').values())+[load('coach_existing')]
linkdist=min(segment((X,Y),local(*a),local(*b)) for rows in links for a,b in zip(rows,rows[1:]))
yarddist=min(dist((X,Y),r[:2]) for r in granges)
assert linkdist>65 and yarddist>95
# P01 is an empty reservation, oriented along the local tangent.
def wall(a,b=0):return shifted(410,5.72+b,a)
reserve=[wall(a,b) for a,b in [(-3,-.93),(3,-.93),(3,.93),(-3,.93)]]
axis=[wall(a) for a in (-2,0,2)]
def check(p):
    return dict(road=margin(p,layers[5:]),field=margin(p,layers[:5]),gate=gate(p)-5,
                seeds=clearance(p),P01=poly(p,reserve))
# Lipschitz bound on the whole box from 10 cm grid via the nearest sample.
grid=[wall(-3+i*.1,-.93+j*.093) for i in range(61) for j in range(21)]
# Reject triangles too far from the centre by bounding circle.
centre=wall(0)
nearby={k:[t for t in ts if poly(centre,t)<10] for k,ts in triangles.items()}
def lower(keys):
    return min(poly(p,t) for k in keys for t in nearby[k] for p in grid)-.07
safe=dict(road=lower(layers[5:]),field=lower(layers[:5]),gate=min(map(gate,grid))-5-.07,
          seeds=min(map(clearance,grid))-.07)
print('P01',safe,'axis',axis,'routes',linkdist,yarddist,'counts',{k:v for k,v in counts.items() if v})
assert min(safe.values())>0
rng=random.Random(40403)
plants=[];reject=[]
for side in [-1,1]:
    for i in (370,375,381,386,392,398,404,411,416,420):
        for j in (3,0,1,2):
            high=j==3
            k='Bent' if high else 'Grass'
            a=rng.uniform(-2.1,2.1)
            offset=rng.uniform(5.35,6.82) if high else rng.uniform(3.92,4.98)
            p=tuple(round(v,3) for v in shifted(i,side*offset,a))
            r=1.03 if high else .66
            gaps=check(p)
            reasons=[key for key,v in gaps.items() if v<r+.25]
            if any(dist(p,h['xy_m'])<r+h['radius_m']+.45 for h in plants):reasons.append('spacing')
            if not near(p,31,11):reasons.append('edge')
            if not masked(p):reasons.append('acre')
            if reasons:
                reject.append([p,reasons])
                continue
            plants.append(dict(id='V02-%02d'%(len(plants)+1),asset=k,xy_m=p,world_ground_cm=xyz(p),
                radius_m=r,clearance_m=gaps,scale=round(rng.uniform(.57,.64) if not high else rng.uniform(.72,.86),3),
                yaw_deg=round(yaw+rng.uniform(-16,7),2),enabled=False,check_occupancy=True))
assert plants and all(dist(local(*h['world_ground_cm']),h['xy_m'])<1e-6 for h in plants)
assets={k:'/Game/HOE/World/West/Violet/SM_W06_'+v+'.SM_W06_'+v for k,v in [('Grass','Fescue0'),('Bent','Bent0')]}
def save(name,obj):
    (out/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
t=math.degrees(math.atan2(axis[2][1]-axis[0][1],axis[2][0]-axis[0][0]))
fence=dict(id='P01',placed=False,xy_m=reserve,world_cm=list(map(xyz,reserve)),axis_m=axis,
    axis_world_cm=list(map(xyz,axis)),yaw_world_deg=yaw+t,lower_clearance_m=safe,
    ground_range_cm=[min(map(ground,grid)),max(map(ground,grid))])
save('trial',dict(id='VEG-W04-03',enabled=False,frame_cm_deg=frame,centre_m=[X,Y],seed=40403,
    P01=fence,Furrow2_axis_m=furrow,keep_half_width_m=5,Sheaves_m=road[361:430],
    hashes_sha256=hashes,assets=assets,plants=plants,rejected=reject,occupied=occupied,counts=counts,
    grange_distance_m=yarddist,post_distance_m=linkdist,ground_error_cm=error))
print(Counter(h['asset'] for h in plants),len(reject),fence['ground_range_cm'],error)

svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1440',height='920',viewBox='0 0 1440 920')
def elem(g,kind,**kw):return ET.SubElement(g,kind,{k.replace('_','-'):str(v) for k,v in kw.items()})
def label(x,y,msg,size=19,fill='#263e36',anchor='start'):
    elem(svg,'text',x=x,y=y,font_size=size,fill=fill,font_family='Segoe UI, sans-serif',text_anchor=anchor).text=msg
elem(svg,'rect',width=1440,height=920,fill='#faf6eb')
label(40,52,'Засевье    /    Луг у полевого въезда',34)
label(1400,49,'VEG-W04-03    •    V02    /    ТОЛЬКО ПРОБА',18,anchor='end')
label(40,92,'C1   +X →   +Y ↓     •     Участок 68 × 34 м     •     Центр  −647,701    −662,644 м     •     Ранняя осень')
g=elem(svg,'svg',x=40,y=116,width=1360,height=680,viewBox=f'{X-34} {Y-17} 68 34',overflow='hidden')
elem(g,'rect',x=X-34,y=Y-17,width=68,height=34,fill='#dce6bf')
def coords(ps):return ' '.join(f'{p[0]:.4f},{p[1]:.4f}' for p in ps)
for k,color in zip(layers,['#e2c47c','#d2b88e','#cacf87','#be9876','#f0d7a1','#bda68b','#92755c']):
    for tri in triangles[k]:
        elem(g,'polygon',points=coords(tri),fill=color,stroke=color,stroke_width=.025)
for _,k,_,p,r in occupied:
    elem(g,'circle',cx=p[0],cy=p[1],r=.17,fill='#795632')
elem(g,'polyline',points=coords(furrow),stroke='#fff8e9',stroke_width=10,opacity=.48,fill='none')
for sign in [-1,1]:
    def sidepoint(a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        return a[0]-sign*5*dy/hypot(dx,dy),a[1]+sign*5*dx/hypot(dx,dy)
    elem(g,'polyline',points=coords([sidepoint(a,b) for a,b in zip(furrow,furrow[1:])]),stroke='#875f44',stroke_width=.065,stroke_dasharray='.36 .24',fill='none')
elem(g,'polygon',points=coords(reserve),stroke='#7a3950',stroke_width=.11,fill='#edc4ca',stroke_dasharray='.29 .15')
for j in range(2):
    elem(g,'polyline',points=coords(axis[j:j+2]),stroke=['#913d5e','#b76882'][j],stroke_width=.33,fill='none')
for h in plants:
    x,y=h['xy_m'];high=h['asset']=='Bent'
    color='#86531d' if high else '#24664a'
    elem(g,'circle',cx=x,cy=y,r=h['radius_m'],fill='none',stroke=color,stroke_width=.055)
    el=elem(g,'ellipse',cx=x,cy=y,rx=.65 if high else .39,ry=.25,transform=f'rotate(-8 {x} {y})',fill=color)
    elem(el,'title').text=h['id']+'   '+str(h['xy_m'])
for x,y,k in [(85,174,'Овёс'),(1230,174,'Рожь'),(85,744,'Пашня'),(1230,744,'Пшеница')]:
    label(x,y,k,22)
label(210,467,'Sheaves    →',21)
label(677,246,'Furrow2',17,anchor='middle')
label(714,462,'10 м',18,anchor='middle')
label(1065,634,'P01   /   резерв',19,anchor='middle')
elem(svg,'path',d='M1065 609 L1057 568',stroke='#7a3950',stroke_width=2)
elem(svg,'path',d='M300 735h200m-200 -6v12m200 -12v12',stroke='#263e36',stroke_width=2)
label(400,724,'10 м',16,anchor='middle')
for i,(txt,col) in enumerate([('●   Низкие злаки','#24664a'),('●   Метёлки','#86531d'),('•   Точки культур','#795632'),('┄   Проезд без посадок','#875f44'),('▰   Место ограды','#913d5e')]):
    label([40,315,545,815,1165][i],840,txt,19,col)
label(40,887,'Круги показывают расчётный радиус. Перед посадкой проверить корни и габариты в UE. Ограда не размещена.',18)
ET.ElementTree(svg).write(out/'meadow.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'meadow.svg')
