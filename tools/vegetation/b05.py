"""Read-only W04 B05 baseline, C1 metres."""
from pathlib import Path
import math as m,json,csv,hashlib,gzip
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2]
src=root/'HOE/Saved/Zasevye';v=src.parent/'Vegetation/W04';out=v/'B05'
out.mkdir(exist_ok=True)
sha={}
def raw(p):
 b=p.read_bytes();sha[p.relative_to(root).as_posix()]=hashlib.sha256(b).hexdigest();return b
def read(p):return json.loads(raw(p.with_suffix('.json')))
def emit(k,data):(out/(k+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
d=v/'B03/live'
base=read(d.parent/'baseline');graph=read(d/'saved');ok=read(d/'verify-ok')
assert all(graph[k]==h for k,h in ok.items()) and read(v/'B04/live/audit')['sha']==graph['sha']
X,Y,Z,T=base['frame']
def rot(x,y,t):
 c,s=m.cos(m.radians(t)),m.sin(m.radians(t))
 return x*c-y*s,x*s+y*c
def local(x,y,z):return (*rot((x-X)/100,(y-Y)/100,-T),(z-Z)/100)
def at(x,y,t,u,w):
 a,b=rot(u,w,t);return [x+a,y+b]
def box(x,y,t,w,l,h):return [at(x,y,t,u,b) for u,b in [(-w,l),(w,l),(w,h),(-w,h)]]
masks=base['masks']+[['B03',k,*local(x,y,z),t-T,w,h] for k,x,y,z,t,w,h in read(d/'applied-mask')]
assert len(masks)==graph['points']==738
def inside(x,y,q):return sum((b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in zip(q,q[1:]+q[:1]))%2==1
def gap(x,y,p,q):
 u,w=q[0]-p[0],q[1]-p[1];a=x-p[0];b=y-p[1]
 t=max(0,min(1,(a*u+b*w)/(u*u+w*w))) if u or w else 0
 return m.hypot(a-t*u,b-t*w)
rr={i:[*local(*r[1:4]),r[4]] for i,r in enumerate(read(d/'verify-roots')) if r[0]=='SM_West_Meadow'}
assert len(rr)==9569
rr={i:p for i,p in rr.items() if 503<p[0]<602 and 79<p[1]<148}
zones={}
def zone(k,q):
 hit=[];edge=[]
 xx,yy=zip(*q);a,b,c,e=min(xx)-2,max(xx)+2,min(yy)-2,max(yy)+2
 for i,(x,y,z,s) in rr.items():
    if not(a<x<b and c<y<e):continue
    if inside(x,y,q):hit.append(i)
    elif min(gap(x,y,p,r) for p,r in zip(q,q[1:]+q[:1]))<=.724646*s:edge.append(i)
 zones[k]=dict(xy=q,centers=hit,radius_only=edge,within_80m=all(m.dist(p,[501,150])<80 for p in q))
r=read(src/'suburbways')['porters'];homes=read(src/'blocks');paths=read(src/'aprons')
atlas=root/'docs/w04/atlas';raw(atlas/'workyards.md')
rows={x['id']:x for x in csv.DictReader(raw(atlas/'addresses.csv').decode('utf-8-sig').splitlines())}
def section(i):
 x,y,t,w,*_=r[i];return [[x-m.sin(t)*w*k,y+m.cos(t)*w*k] for k in (-1.023,1.023)]
for j in range(155,182):zone('porters/'+str(j),section(j)+section(j+1)[::-1])
anchors={}
for i in [9,10,22,23,24,25]:
 k=f'{i:03}';row=rows['B'+k];_,(x,y,z),t,s,L,*_=homes[i]
 assert m.dist([x,y,z],[float(row[j]) for j in 'xyz'])<.001
 j=min(range(len(r)),key=lambda j:m.dist(homes[i][-2:],r[j][:2]))
 assert j==int(row['axis'])
 anchors[k]=dict(base=[x,y,z],sample=j,apron=paths[i])
 zone(k+'/base',box(x,y,t,4.785*s,-4.8515*s,4.8515*s))
 zone(k+'/steps',box(x,y,t,1.436,4.78*s-.009,4.78*s+L+.009))
 zone(k+'/approach',[at(a,b,t,h,0) for h,line in [(-1.23,paths[i]),(1.23,paths[i][::-1])] for a,b,*_ in line])
b01=read(src/'C1Review/B01/B01-mask')
for k in ('009L','009','009R','022','arch','porters'):zone('B01/'+k,b01['C1metres'][k])
zone('B02/steps',read(src/'C1Review/B02/B02-009')['C1metres']['009steps'])
a,b=b01['C1metres']['porters'][47:49]
def side(p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
i,=[j for j in range(155,182) if side(r[j])*side(r[j+1])<=0]
f=side(r[i])/(side(r[i])-side(r[i+1]))
join=[x+(y-x)*f for x,y in zip(r[i],r[i+1])]
verts=set()
for pos,norm,_,_,_ in json.loads(gzip.decompress(raw(root/'tools/art/w04/block008/Road.json.gz'))).values():
 for (x,y,z),n in zip(pos,norm):
    if abs(x-2200)<.01 and n[2]>.5:
        verts.add(tuple(round(v,5) for v in [*at(*b01['base'][:2],b01['yaw'],x/100,y/100),b01['base'][2]+z/100]))
local_masks=[]
for index,(owner,k,x,y,z,t,w,h) in enumerate(masks):
 q=box(x,y,t,w,-h,h)
 if max(p[0] for p in q)<536 or min(p[0] for p in q)>600 or max(p[1] for p in q)<81 or min(p[1] for p in q)>144:continue
 local_masks.append([index,owner,k,x,y,z,t,w,h])
emit('baseline',dict(enabled=False,delta=[],sha256=sha,graph=graph,frame=base['frame'],masks=local_masks,anchors=anchors,axis155_182=r[155:183],seam=dict(ends=[a,b],sample=i+f,axis=join,road_top=sorted(verts)),zones=zones,meadow=rr))
print(i+f,join,len(verts),min(p[2] for p in verts),max(p[2] for p in verts),len(local_masks))
print([(k,len(v['centers']),len(v['radius_only'])) for k,v in zones.items() if k.startswith('B0')])
print([k for k,v in zones.items() if not v['within_80m']][:5])
print([(k,len(v['centers'])) for k,v in zones.items() if v['within_80m'] and k.startswith('porters')])

svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1240 1060',style='font-family:Segoe UI,Arial')
def add(g,n,**kw):return ET.SubElement(g,n,{k:str(v) for k,v in kw.items()})
def label(x,y,t,size=18):add(svg,'text',x=x,y=y,fill='#203747',style=f'font-size:{size}px;font-weight:600').text=t
add(svg,'rect',width=1240,height=1060,fill='#faf9f2')
label(42,55,'B05   /   porters 155–182     ·     исходные границы',32)
label(42,93,'C1 в метрах    /    +Y вниз    /    без новых исключений')
g=add(svg,'svg',x=42,y=130,width=952,height=882,viewBox='533 81 68 63',overflow='hidden')
def shape(q,c,o=.8):add(g,'polygon',points=' '.join(f'{x:.4f},{y:.4f}' for x,y in q),fill=c,opacity=o,stroke='#fff',style='stroke-width:.05')
shape([[533,81],[601,81],[601,144],[533,144]],'#e4eddf',1)
for _,_,_,x,y,z,t,w,h in local_masks:shape(box(x,y,t,w,-h,h),'#79b3a5',.65)
for k,vv in zones.items():
 if k.startswith('B01/'):continue
 shape(vv['xy'],'#455e73' if k.endswith('/base') else '#c1a17b')
add(g,'circle',cx=501,cy=150,r=80,fill='none',stroke='#ac3941',style='stroke-width:.15;stroke-dasharray:.5 .25')
for j,vv in zones.items():
 if j.startswith('porters'):
    for idx in vv['centers']:add(g,'circle',cx=rr[idx][0],cy=rr[idx][1],r=.14,fill='#842c24')
add(g,'line',x1=a[0],x2=b[0],y1=a[1],y2=b[1],stroke='#db5626',style='stroke-width:.24')
for k,row in anchors.items():
 x,y,z=row['base']
 add(g,'text',x=x,y=y+.45,style='fill:white;font-weight:bold;font-size:1.35px;text-anchor:middle').text=k
for i in [155,159,164,168,173,182]:
 x,y=r[i][:2]
 add(g,'text',x=x,y=y+.4,style='fill:#183044;font-size:.95px;text-anchor:middle').text=str(i)
for i,(c,t) in enumerate([('#79b3a5','Маски Meadow'),('#455e73','Основания'),('#c1a17b','Пути и ступени'),('#db5626','Торец B01'),('#842c24','Корни на пути'),('#ac3941','Предел 80 м')]):
 add(svg,'rect',x=1012,y=200+i*58,width=19,height=19,fill=c)
 label(1041,216+i*58,t,17)
label(1012,655,'За пунктиром',18);label(1012,685,'нужен новый замер',17)
ET.ElementTree(svg).write(out/'zones.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'zones.svg')
print(len(set(i for k,v in zones.items() if k.startswith('porters') and v['within_80m'] for i in v['centers'])))
