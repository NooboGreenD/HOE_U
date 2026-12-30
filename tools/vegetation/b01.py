"""VEG-B01. Read exports only. No Unreal imports or executable placement commands."""
from pathlib import Path
import math,json,hashlib,argparse
from math import sin,cos,radians,degrees,atan2,dist
import xml.etree.ElementTree as ET
src=Path(__file__).resolve().parents[2]/'HOE/Saved/Zasevye'
out=src.parent/'Vegetation/W04/B01'
out.mkdir(parents=True,exist_ok=True)
hashes={}
def read(k):
    b=(src/(k+'.json')).read_bytes()
    hashes[k]=hashlib.sha256(b).hexdigest()
    return json.loads(b)
def emit(name,data):
    (out/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def require(test,reason):
    if not test:raise ValueError(reason)
def rot(x,y,t):
    c,s=cos(radians(t)),sin(radians(t))
    return c*x-s*y,s*x+c*y
frame=read('castle_grid')[0]
X,Y,Z,T=frame
def local(x,y,z):
    return [*rot((x-X)/100,(y-Y)/100,-T),(z-Z)/100]
def world(x,y,z):
    a,b=rot(x,y,T)
    return [X+100*a,Y+100*b,Z+100*z]
def corners(box):
    _,x,y,z,t,w,h=box
    return [[x+a,y+b] for a,b in (rot(u,v,t) for u,v in [(-w,-h),(w,-h),(w,h),(-w,h)])]
def edges(poly):return zip(poly,poly[1:]+poly[:1])
def side(a,b,p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
def area(p):return sum(side(p[0],a,b) for a,b in edges(p))/2 if p else 0
def ccw(poly):return poly if area(poly)>0 else poly[::-1]
def inside(p,poly):return all(side(a,b,p)>=-1e-8 for a,b in edges(ccw(poly)))
def cut(p,a,b,sign):
    result=[]
    for u,v in edges(p):
        i,j=side(a,b,u)*sign,side(a,b,v)*sign
        if i>=0:result.append(u)
        if i*j<0:result.append([x+(y-x)*i/(i-j) for x,y in zip(u,v)])
    return result
def intersect(p,q):
    for a,b in edges(ccw(q)):p=cut(p,a,b,1)
    return p
def minus(p,q):
    if abs(area(intersect(p,q)))<1e-9:return [p]
    pieces=[]
    for a,b in edges(ccw(q)):
        rem=cut(p,a,b,-1)
        if abs(area(rem))>1e-8:pieces.append(rem)
        p=cut(p,a,b,1)
    return pieces
def remainder(poly,polys):
    parts=[poly]
    for q in polys:
        parts=[r for p in parts for r in minus(p,q)]
        if not parts:break
    return parts
def abox(a,b,c,d):return [[a,b],[c,b],[c,d],[a,d]]
window=abox(502,96,554,145)
v='../Vegetation/W04/'
h='C1Review/H07/H07-'
state=read(v+'H07/live/saved')
masks=[]
for name,key in [('H05','C1Review/H05-mask'),('square',v+'live/applied-mask'),('H06',v+'H06/delta'),('H07',v+'H07/live/applied-mask')]:
    for tag,x,y,z,t,w,b in read(key):
        masks.append([name+'/'+tag,*local(x,y,z),t-T,w,b])
require(len(masks)==state['points']==218,'Check baseline')
local_boxes=[b for b in masks if abs(area(intersect(corners(b),window)))>1e-8]
historic=read(v+'H07/live/verify-info')
require(historic['sha']==state['sha'] and historic['points']==len(masks),'Snapshot mismatch')
roots=[local(*row[1:4])+[row[4]] for row in read(v+'H07/live/verify-roots') if row[0]=='SM_West_Meadow']
building=read(h+'plan')['8']
building.pop("roots",None)
facade=read(h+'manifestC')
actor,=[a for a in facade['actors'] if a['label']=='W04_Burgess_008']
require(dist(local(*actor['world'])[:2],building['base'][:2])<.002 and abs((actor['yaw']-T-building['yaw']+180)%360-180)<.01,'Moved shell')
require(actor==read(h+'saved')['actors'][0],'H07c drift')
routes=read('suburbways')
road=routes['porters']
aprons=read('aprons')
blocks=read('blocks')
def section(row):
    x,y,t,w,l,z,r,g=row
    return [[x-sin(t)*w*k,y+cos(t)*w*k] for k in (-1.023,1.023)]
def strip(rows,i):return section(rows[i])+section(rows[i+1])[::-1]
def samples(i):
    p=strip(road,i)
    elev=road[i][5]
    prior=[corners(b) for b in local_boxes if abs(b[3]-elev)<5.5]
    uncovered=sum(abs(area(q)) for q in remainder(p,prior))
    return dict(segment=i,xy_m=p,axis_m=road[i][:2],width_m=2*road[i][3],
        z_lcr_ground_m=road[i][4:],uncovered_m2=round(uncovered,5),
        snapshot_complete=all(dist(pt,[527,121])<30 and abs(elev+83)<5 for pt in p),
        meadow_indices=[j for j,r in enumerate(roots) if inside(r[:2],p)])
segments=[samples(i) for i in range(125,157)]
neighbours=[]
for i,(_,base,t,k,L,*_) in enumerate(blocks):
    if i==8 or not inside(base[:2],window):continue
    neighbours.append(dict(id=f'{i:03}',foundation=corners([i,*base,t,4.785*k,4.8515*k]),approach=aprons[i]))
baseline=dict(id='VEG-B01',status='snapshot H07, geometry pending',frame=frame,window_m=window,
    graph=state,sha256=hashes,building=building,facade=actor,neighbours=neighbours,
    road=segments,porters_rows_125_157=road[125:158],apron008=aprons[8],masks_c1_m=local_boxes,
    meadow_c1_m_scale=roots,snapshot_center_m=[527,121,-83],snapshot_radius_m=31)
emit('baseline',baseline)
print(len(local_boxes),len(roots),[n['id'] for n in neighbours])
print([(q['segment'],q['uncovered_m2'],len(q['meadow_indices'])) for q in segments])

def polygon(points):
    require(3<=len(points)<=16 and all(len(p)==2 and all(math.isfinite(x) for x in p)
            and inside(p,window) for p in points),'Outside B01 or invalid XY')
    p=ccw(points)
    require(area(p)>.001 and all(dist(a,b)>.001 and all(side(a,b,x)>=-1e-8 for x in p)
            for a,b in edges(p)),'Split into simple convex pieces')
    return p

def fit(q,z,tag):
    def candidate(a,b):
        t=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        x,y=zip(*(rot(*p,-t) for p in q))
        w,h=(max(x)-min(x))/2,(max(y)-min(y))/2
        return [tag,*rot((max(x)+min(x))/2,(max(y)+min(y))/2,t),z,t,w,h]
    return min((candidate(a,b) for a,b in edges(q)),key=lambda b:b[5]*b[6])

def preview(payload):
    require(payload['frame']==frame and payload['graph_sha']==state['sha'] and payload['revision'].strip(),'Wrong revision or frame')
    preserve=[polygon(p) for p in payload['preserve_xy_m']]
    zones=payload['surfaces']
    require(zones and len(zones)==len({r['id'] for r in zones}),'Missing surfaces or duplicate ID')
    planned=[];coverage=[];flags=[]
    for p in preserve:
        if any(abs(area(intersect(p,corners(b))))>.00001 for b in local_boxes):
            flags.append('Existing mask on protected ground. Review without deletion.')
    for row in zones:
        tag=row['id'];kind=row['kind']
        require(tag.strip() and kind in ('paving','sidewalk','gutter','steps','floor','arch_ground','yard_paving','threshold'),'No roof or inferred courtyard')
        q=polygon(row['xy_m'])
        require(all(abs(area(intersect(q,p)))<1e-7 for p in preserve),'Protected land intersects surface')
        zs=row['ground_z_m']
        require(len(zs)==len(q) and all(math.isfinite(z) and -110<z<-55 for z in zs) and max(zs)-min(zs)<2,'Ground elevations required per vertex, split slopes')
        z=(max(zs)+min(zs))/2
        existing=[corners(b) for b in local_boxes+planned if max(abs(h-b[3]) for h in zs)<5.5]
        for fragment in remainder(q,existing):
            if abs(area(fragment))<1e-7:continue
            b=fit(fragment,z,'VEG-B01/'+tag+'/'+str(len(planned)))
            poly=corners(b)
            if (4*b[5]*b[6]-abs(area(fragment))>.02 or not all(inside(p,window) for p in poly)
                or any(abs(area(intersect(poly,p)))>1e-8 for p in preserve)):
                flags.append(dict(id=tag,reason='Split or review uncovered fragment',xy_m=fragment))
                continue
            planned.append(b)
        uncovered=sum(abs(area(p)) for p in remainder(q,existing+[corners(b) for b in planned if max(abs(h-b[3]) for h in zs)<5.5]))
        coverage.append(dict(id=tag,m2=area(q),residual_m2=uncovered))
        if uncovered>.00001:flags.append(tag+' incomplete')
    return dict(enabled=False,kind='offline preview',revision=payload['revision'],flags=flags,coverage=coverage,
        candidates=[[k,*world(x,y,z),t+T,w,h] for k,x,y,z,t,w,h in planned])

template=dict(frame=frame,graph_sha=state['sha'],revision='',surfaces=[],preserve_xy_m=[])
emit('template',template)
def test():
    def row(id,p):return dict(id=id,kind='paving',xy_m=p,ground_z_m=[-83]*len(p))
    def run(rows,keep=[]):return preview(dict(template,revision='synthetic',surfaces=rows,preserve_xy_m=keep))
    require(not run([row('existing',strip(road,142))])['candidates'],'Existing surface')
    a=abox(505,106,508,108);b=abox(507,106,509,108)
    result=run([row('a',a),row('b',b)])
    require(not result['flags'] and abs(sum(4*v[5]*v[6] for v in result['candidates'])-8)<1e-6,'Repeated overlap')
    require(run([row('wedge',[[505,106],[508,106],[505,109]])])['flags'],'Unsafe triangle')
    for rows,keep in [([],[]),([row('a',a),row('a',b)],[]),([row('a',a)],[b]),([dict(row('a',a),kind='arch_roof')],[])]:
        try:run(rows,keep)
        except ValueError:continue
        raise AssertionError('Expected rejection')
    print('Synthetic checks OK')
test()
parser=argparse.ArgumentParser()
parser.add_argument('--input',type=Path)
args=parser.parse_args()
if args.input:
    require(args.input.resolve().is_relative_to(out.resolve()) and args.input.name=='contours.json','Use B01/contours.json')
    result=preview(json.loads(args.input.read_bytes()))
    result['input_sha256']=hashlib.sha256(args.input.read_bytes()).hexdigest()
    emit('preview-'+result['input_sha256'][:12],result)

svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1390 1060',style='font-family:Segoe UI,Arial')
def add(parent,name,**kw):return ET.SubElement(parent,name,{k:str(v) for k,v in kw.items()})
def label(x,y,s,size=18,color='#183345'):
    add(svg,'text',x=x,y=y,fill=color,style=f'font-size:{size}px;font-weight:600').text=s
add(svg,'rect',width=1390,height=1060,fill='#faf9f4')
label(42,53,'B01    /    №008   ·   porters     —     состояние после H07',32)
label(43,87,'Засевье    /    C1, метры    /    +X вправо, +Y вниз    /    шаг сетки 5 м',17)
g=add(svg,'svg',x=42,y=120,width=936,height=882,viewBox='502 96 52 49',overflow='hidden')
def shape(p,c,stroke='#ffffff',opacity=1):
    add(g,'polygon',points=' '.join(f'{x:.4f},{y:.4f}' for x,y in p),fill=c,stroke=stroke,opacity=opacity,style='stroke-width:.05')
shape(window,'#e7ebdf')
for x in range(505,554,5):
    add(g,'path',d=f'M{x} 96v49',stroke='#c3ccbd',style='stroke-width:.04')
    label(30+18*(x-502),1028,str(x),14)
for y in range(100,145,5):
    add(g,'path',d=f'M502 {y}h52',stroke='#c3ccbd',style='stroke-width:.04')
    label(7,125+18*(y-96),str(y),14)
for b in local_boxes:shape(corners(b),'#6fbab4','#257773',.38)
for n in neighbours:
    p=n['foundation'];shape(p,'#ccc7bf')
    label(26+18*(sum(x for x,y in p)/4-502),125+18*(sum(y for x,y in p)/4-96),n['id'],15)
for s in segments:
    shape(s['xy_m'],'#32827e' if not s['uncovered_m2'] else '#d79d49' if s['segment']>=144 else '#bb7969')
for x,y,*_ in roots:
    add(g,'circle',cx=round(x,3),cy=round(y,3),r=.085,fill='#315928')
for k,c in [('shell','#314659'),('stairs','#947655'),('approach','#bf9870')]:shape(building[k],c)
label(396,509,'008',24,'white')
for i in [125,130,135,138,141,144,146,150,154]:
    x,y=road[i][:2]
    label(41+18*(x-502),125+18*(y-96),str(i),14,'white')
for i,(c,title,sub) in enumerate([
('#314659','№008  ·  17,6 × 12 м','Контур H07, фасад H07c'),
('#947655','Вход и подход','9 ступеней до порога'),
('#ccc7bf','Соседние основания','Ориентир из blocks'),
('#6fbab4','Маска Meadow','48 прямоугольников в окне'),
('#315928','Центры Meadow','Замер H07, радиус 31 м'),
('#bb7969','125–135   /   47 центров','Повторить замер после работ'),
('#32827e','136–143  и  146–156','Полотно закрыто в плане'),
('#d79d49','144–145   /   0 центров','Вне маски 13,93 м²')]):
    y=154+i*91
    add(svg,'rect',x=1014,y=y-17,width=20,height=20,fill=c)
    label(1048,y,title,20);label(1048,y+28,sub,16)
label(1014,921,'Новые контуры ожидаются',21)
label(1014,955,'Расчистка и посадки не выполнялись',16)
ET.ElementTree(svg).write(out/'porters.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'porters.svg')
