"""VEG-W04-01. Offline only. Python 3.11+, standard library."""
import json, random, struct, hashlib, mmap
from pathlib import Path
from math import cos,sin,radians,degrees,atan2,hypot,dist
from collections import Counter
import xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[2]
src=root/'HOE/Saved/Zasevye'
out=root/'HOE/Saved/Vegetation/W04'
out.mkdir(parents=True,exist_ok=True)
hashes={}
def read(name):
    data=(src/(name+'.json')).read_bytes()
    hashes[name]=hashlib.sha256(data).hexdigest()
    return json.loads(data)
def save(name,obj):
    (out/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
ox,oy,oz,yaw=read('castle_grid')[0]
c,s=cos(radians(yaw)),sin(radians(yaw))
def world(x,y):
    return ox+100*(x*c-y*s),oy+100*(x*s+y*c)
def local(x,y):
    return ((x-ox)*c+(y-oy)*s)/100,((y-oy)*c-(x-ox)*s)/100
with (src.parent/'Sea/Landscape.raw').open('rb') as f:
    raw=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
hashes['../Sea/Landscape.raw']=hashlib.sha256(raw).hexdigest()
nx,ny,x0,y0,step,_,z0,dz=struct.unpack_from('<ii6d',raw)
def ground(x,y):
    X,Y=world(x,y)
    i,a=divmod((X-x0)/step,1)
    j,b=divmod((Y-y0)/step,1)
    assert 0<=i<nx-1 and 0<=j<ny-1
    def h(u,v):return struct.unpack_from('<H',raw,56+2*int((j+v)*nx+i+u))[0]
    return z0+dz*(h(0,0)*(1-max(a,b))+h(1,1)*min(a,b)+h(1,0)*max(0,a-b)+h(0,1)*max(0,b-a))

boxes=[]
holds=[]
def gap(p,box):
    _,x,y,t,w,d=box
    a,b=p[0]-x,p[1]-y
    return hypot(max(0,abs(a*cos(t)+b*sin(t))-w),max(0,abs(b*cos(t)-a*sin(t))-d))
# Fit both cross sections, including the outer shoulders, in one oriented box.
def fit(tag,pts,t,pad,target=boxes):
    u,v=cos(t),sin(t)
    a,b=zip(*[(x*u+y*v,y*u-x*v) for x,y in pts])
    i,j=(min(a)+max(a))/2,(min(b)+max(b))/2
    x,y=i*u-j*v,i*v+j*u
    if not (440<=x<=571 and 120<=y<=176):return
    box=[tag,x,y,t,(max(a)-min(a))/2+pad,(max(b)-min(b))/2+pad]
    assert all(gap(p,box)<1e-8 for p in pts)
    target.append(box)
def strip(tag,rows,pad):
    for k,((x,y,a,b),(X,Y,A,B)) in enumerate(zip(rows,rows[1:])):
        fit(f'{tag}/{k}',[(x-a,y-b),(x+a,y+b),(X-A,Y-B),(X+A,Y+B)],atan2(Y-y,X-x),pad)
roads=read('suburbways')
for name,line in roads.items():
    strip('road/'+name,[(x,y,-sin(t)*w*1.023,cos(t)*w*1.023) for x,y,t,w,*_ in line],.25)
homes=read('blocks')
paths=read('aprons')
for i,(_,(x,y,z),angle,k,L,*_) in enumerate(homes):
    t=radians(angle)
    def pt(a,b):return x+a*cos(t)-b*sin(t),y+a*sin(t)+b*cos(t)
    for name,w,lo,hi in [('house',4.785*k,-4.8515*k,4.8515*k),('steps',1.436,4.78*k-.009,4.78*k+L+.009)]:
        fit(f'{name}/{i:03}',[pt(a,b) for a in (-w,w) for b in (lo,hi)],t,.4)
    strip(f'approach/{i:03}',[(a,b,1.23*cos(t),1.23*sin(t)) for a,b,*_ in paths[i]],.27)
sites=read('C1Review/C1-V01')['sites']
for name,r in sites.items():
    fit(name,r['xy'],0,.5,holds)
    if name!="A2":continue
    access=r['access']
    (x,y),(X,Y)=access['axis']
    t=atan2(Y-y,X-x)
    fit(name+'/access',access['axis'],t,access['width']/2+.5,holds)
assert len(holds)==2 and holds[0][0]=='A2'
err=max(abs(ground(x,y)-oz-z*100) for path in paths[132:136] for x,y,z in path[:1])
print('ground delta cm',err)
assert err<.11
def export(box):
    tag,x,y,t,w,d=box
    return [tag,*world(x,y),ground(x,y),yaw+degrees(t),w,d]
def scope(b):
    kind,key,*_=b[0].split('/')
    if kind!='road':return 132<=int(key)<=135
    return key=='square' or any(gap(row,b)<6 for row in roads['square'])
active=list(filter(scope,boxes))
mask=list(map(export,active))
save('Meadow-mask',mask)
occupied=[]
counts={}
def scan(name,groups):
    hits=Counter()
    for kind,points in groups.items():
        for i,row in enumerate(points):
            p=local(*row[:2])
            if 430<p[0]<582 and 110<p[1]<186:
                hits[kind]+=1
                radius=5 if kind in ('Oaks','Alders','Hazel') else 2
                occupied.append([name,kind,i,*p,radius])
    counts[name]=dict(hits)
for file in sorted(src.glob('seed_*.json')):
    scan(file.stem,read(file.stem))
scan('H05-rootsAfter',{'Meadow':[r[1:] for r in read('C1Review/H05-rootsAfter')]})
print(counts)
assets={'Grass':'World/West/Violet/SM_W06_Fescue0','Heads':'World/West/Violet/SM_W06_Bell3',
        'Meadow':'Art/Environment/West/Meshes/SM_West_Meadow','graph':'World/West/Zasevye/PCG_W04_CrownLand'}
for key,path in assets.items():
    assert (root/'HOE/Content/HOE'/(path+'.uasset')).is_file()
    assets[key]='/Game/HOE/'+path+'.'+path.split('/')[-1]
save('assets',assets)
rng=random.Random(40401)
plants=[]
rejected=[]
def clearance(p):
    return min([gap(p,b) for b in boxes+holds]+[dist(p,o[3:5])-o[5] for o in occupied])
for idx in (4,11,18,24,31,37,43,49,55,60):
    x,y,t,w,*_=roads['square'][idx]
    for j in range(50):
        a,b=rng.uniform(-2.6,2.6),rng.uniform(4.5,8.5)
        p=[round(x+a*cos(t)-b*sin(t),3),round(y+a*sin(t)+b*cos(t),3)]
        reasons=[]
        if any(gap(p,b)<1.25 for b in boxes):reasons.append('surface')
        if any(gap(p,b)<1.25 for b in holds):reasons.append('reserve')
        if any(dist(p,o[3:5])<o[5]+1.25 for o in occupied):reasons.append('seed')
        if any(dist(p,h['xy_m'])<2.6 for h in plants):reasons.append('spacing')
        if reasons:
            rejected.append([idx,j,p,reasons])
            continue
        plants.append(dict(id=f'SQ{idx:02}-{j}',xy_m=p,world_ground_cm=[*world(*p),ground(*p)],
            asset='Heads' if len(plants)%4==2 else 'Grass',yaw_deg=rng.randrange(360),scale=round(rng.uniform(.58,.78),3),
            check_occupancy=True,enabled=False))
        if sum(h['id'].startswith(f'SQ{idx:02}-') for h in plants)==3:break
print(len(plants),[h['xy_m'] for h in plants])
assert plants and len([b for b in boxes if b[0].startswith('road/square/')])==len(roads['square'])-1
for h in plants:
    assert dist(local(*h['world_ground_cm'][:2]),h['xy_m'])<1e-7
save('trial',dict(task='VEG-W04-01',enabled=False,seed=40401,origin_cm_yaw=[ox,oy,oz,yaw],
    mask_fields=['id','worldX_cm','worldY_cm','groundZ_cm','yaw_deg','halfX_m','halfY_m'],
    hold_only=list(map(export,holds)),occupied_fields=['source','kind','index','x_m','y_m','radius_m'],
    rejected=rejected,occupied=occupied,counts=counts,plants=plants,sha256=hashes,ground_error_cm=err,
    min_clearance_m=min(clearance(h['xy_m']) for h in plants)))

svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1400 720',width='1400',height='720')
def label(x,y,msg,size=18,color='#203b39',anchor='start'):
    e=ET.SubElement(svg,'text',x=str(x),y=str(y),fill=color)
    e.attrib.update({'font-family':'Segoe UI, sans-serif','font-size':str(size),'text-anchor':anchor})
    e.text=msg
ET.SubElement(svg,'rect',width='1400',height='720',fill='#faf7ec')
label(42,48,'Чернокорье    /    Торговая дуга square',32)
label(1358,46,'VEG-W04-01    •    ПРОБА ВНЕ UE',18,anchor='end')
label(42,82,'C1   +X →   +Y ↓     •     метры     /     Зелёная полоса у почты и аукциона     /     Ранняя осень',19)
g=ET.SubElement(svg,'svg',x='40',y='105',width='1320',height='540',viewBox='440 120 132 54',overflow='hidden')
ET.SubElement(g,'rect',x='440',y='120',width='132',height='54',fill='#e3e8cd')
for x in range(450,571,10):
    ET.SubElement(g,'path',d=f'M{x} 120v54',stroke='#cdd4bc',style='stroke-width:.08')
    label(10*x-4360,666,str(x),14,anchor='middle')
for b in boxes+holds:
    tag,x,y,t,w,d=b
    color=('#dfb877' if b in holds else '#c6c7b9' if b not in active else
           '#94563f' if tag.startswith('house') else '#cb8961' if not tag.startswith('road') else '#bca58b')
    ET.SubElement(g,'rect',x=str(-w),y=str(-d),width=str(w*2),height=str(d*2),fill=color,
                  transform=f'translate({x} {y}) rotate({degrees(t)})')
for i in range(132,136):
    x,y,_=homes[i][1]
    label(x*10-4360,y*10-1088,str(i),21,'white','middle')
label(1240,450,'А2',22,anchor='middle')
label(600,474,'square',17,anchor='middle')
label(600,300,'porters',16,anchor='middle')
for h in plants:
    x,y=h['xy_m']
    e=ET.SubElement(g,'circle',cx=str(x),cy=str(y),r='.78',fill='#126653' if h['asset']=='Grass' else '#74418b',stroke='white',style='stroke-width:.16')
    ET.SubElement(e,'title').text=h['id']+' '+str(h['xy_m'])
label(42,701,'●  Fescue0',18,'#126653')
label(175,701,'●  Bell3',18,'#74418b')
label(295,701,'■  Дома и входы',18,'#94563f')
label(490,701,'■  Дороги Meadow',18,'#896849')
label(705,701,'■  Резерв и въезд',18,'#946318')
label(929,701,'■  Контекст',18,'#626458')
label(1358,701,f'{len(plants)} кандидатов   /   0 в UE',18,anchor='end')
ET.ElementTree(svg).write(out/'square.svg',encoding='utf-8',xml_declaration=True)
ET.parse(out/'square.svg')
print(Counter(b[0].split('/')[0] for b in active),len(rejected),Counter(h['asset'] for h in plants))
