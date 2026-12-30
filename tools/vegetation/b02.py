"""Read-only street edge check. Default input B01. Optional --config B02/next.json."""
from pathlib import Path
import math as m, json, re, hashlib, argparse
from collections import Counter
home=Path(__file__).resolve().parents[2]/'HOE/Saved'
out=home/'Vegetation/W04/B02'
out.mkdir(exist_ok=True)
def write(name,obj):
    (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def check(ok,msg):
    if not ok: raise ValueError(msg)
base='Vegetation/W04/B01/live/'
source='Zasevye/C1Review/B01/B01-'
default=dict(name='B01',mask=source+'mask.json',roots=base+'verify-roots.json',before=base+'before-roots.json',
    bounds='Vegetation/W04/live/verify-bounds.json',meshes={'SM_West_Meadow':'Meadow'},
    frame='Zasevye/castle_grid.json',cameras=source+'fix-cameras.json',views=['Street','Rise','Arch','Plan','Court','Facade'],
    center=[527,121,-83],range_m=39)
parser=argparse.ArgumentParser()
parser.add_argument('--config',type=Path)
args=parser.parse_args()
cfg=default if not args.config else json.loads(args.config.read_bytes())
name=cfg['name']
check(re.fullmatch('[a-zA-Z0-9_-]+',name) and (not args.config or name!='B01'),'Use a new street ID')
hashes={}
def read(k):
    path=(home/cfg[k]).resolve()
    check(path.is_relative_to(home.resolve()) and path.suffix=='.json','Saved JSON only')
    data=path.read_bytes()
    hashes[k]=hashlib.sha256(data).hexdigest()
    return json.loads(data)
def segments(q):return zip(q,q[1:]+q[:1])
def inside(x,y,q):
    return sum((b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in segments(q))%2==1
def nearest(x,y,a,b,c,d):
    u,v=c-a,d-b
    t=max(0,min(1,((x-a)*u+(y-b)*v)/(u*u+v*v))) if u or v else 0
    return m.hypot(x-a-u*t,y-b-v*t),a+u*t,b+v*t
check(nearest(2,1,0,0,1,0)[0]==m.sqrt(2) and nearest(.5,1,0,0,1,0)[0]==1,'Segment tests')
def dot(u,v):return sum(a*b for a,b in zip(u,v))
def project(p,cam):
    _,a,b,fov=cam
    f=[(v-u)/m.dist(a,b) for u,v in zip(a,b)]
    h=m.hypot(*f[:2])
    if not h:return
    right=[-f[1]/h,f[0]/h,0];up=[-f[0]*f[2]/h,-f[1]*f[2]/h,h]
    d=[x-y for x,y in zip(p,a)]
    z=dot(d,f)
    if z<=0:return
    scale=720/m.tan(m.radians(fov/2))/z
    x,y=720+dot(d,right)*scale,405-dot(d,up)*scale
    if 0<x<1440 and 0<y<810:return [round(x),round(y),round(z,2)]
mask=read('mask')['C1metres']
X,Y,Z,T=read('frame')[0];c,s=m.cos(m.radians(T)),m.sin(m.radians(T))
cams=[cam for cam in read('cameras') if cam[0] in cfg['views']]
bounds=read('bounds')
rad={}
for mesh,k in cfg['meshes'].items():
    x,y,z,u,v,w=[float(n)/100 for n in re.findall(r'[XYZ]=([-+0-9.eE]+)',bounds[k])]
    rad[mesh]=[m.hypot(max(abs(x),abs(u)),max(abs(y),abs(v))),z,w]
def xyz(r):
    a,b=(r[1]-X)/100,(r[2]-Y)/100
    return a*c+b*s,b*c-a*s,(r[3]-Z)/100
def on(r):
    x,y,_=xyz(r)
    return any(inside(x,y,q) for q in mask.values())
after=read('roots');before=read('before')
missing=sorted({r[0] for r in after+before}-rad.keys())
check(not missing,'Provide bounds for '+str(missing))
removed=Counter(map(tuple,before))-Counter(map(tuple,after))
added=Counter(map(tuple,after))-Counter(map(tuple,before))
risks=[];per={k:[] for k in mask}
for i,r in enumerate(after):
    x,y,z=xyz(r)
    radius,lo,hi=rad[r[0]];scale=abs(r[4]);radius*=scale
    contacts=[]
    for k,q in mask.items():
        d,a,b,j=min((*nearest(x,y,*p,*t),j) for j,(p,t) in enumerate(segments(q)))
        if inside(x,y,q):d=-d
        if d<=radius:
            per[k].append(i)
            contacts.append(dict(id=k,edge=j,xy=[a,b],distance=d,overlap=radius-d))
    if contacts:
        contacts.sort(key=lambda hit:hit['distance'])
        p=[*contacts[0]['xy'],z+hi*scale*.35]
        views={cam[0]:v for cam in cams if (v:=project(p,cam))}
        risks.append(dict(index=i,mesh=r[0],xyz=[x,y,z],z_range=[z+lo*scale,z+hi*scale],radius=radius,contacts=contacts,views=views))
margin=cfg['range_m']-max(m.dist(p,cfg['center'][:2]) for q in mask.values() for p in q)
stats=dict(before=len(before),after=len(after),inside=sum(on(r) for r in after),removed_outside=sum(not on(r) for r in removed.elements()),added=sum(added.values()),possible=len(risks),no_projection=sum(not p['views'] for p in risks),xy_margin=margin,max_radius=max(rad[r[0]][0]*abs(r[4]) for r in after+before))
if name=='B01':
    check(hashes['mask']=='7a75db7d8dd2727905cd553b1e39f23d189a6fb1e590a3e9feefd5754143418d','Mask changed')
    write('input.json',cfg)
write(name+'-edges.json',dict(stats=stats,sha256=hashes,mesh_radius_z=rad,by_surface=per,risks=risks))
print(stats,{k:len(v) for k,v in per.items()})
# Optional second pass over exported walkable triangles in streets with B01 layout.
if name=='B01' or cfg.get('geometry'):
    import gzip
    from collections import defaultdict
    geo=cfg.get('geometry','tools/art/w04/block008')
    folder=(home.parents[1]/geo).resolve()
    check(folder.is_relative_to((home.parents[1]/'tools').resolve()),'Use tools exports')
    info=json.loads((home/cfg['mask']).read_bytes())
    A,B,H=info['base'];t=m.radians(info['yaw'])
    def transform(v):
        x,y,z=[i/100 for i in v]
        return A+x*m.cos(t)-y*m.sin(t),B+x*m.sin(t)+y*m.cos(t),H+z
    def cells(x,y,r):
        for i in range(m.floor(x-r),m.floor(x+r)+1):
            for j in range(m.floor(y-r),m.floor(y+r)+1):yield i,j
    triangles=[];index=defaultdict(set)
    for part in ('Road','Court'):
        raw=(folder/(part+'.json.gz')).read_bytes()
        hashes[part]=hashlib.sha256(raw).hexdigest()
        for mat,(pos,norm,_,faces,_) in json.loads(gzip.decompress(raw)).items():
            vertices=list(map(transform,pos))
            for face in faces:
                if min(norm[j][2] for j in face)<.5:continue
                q=[vertices[j] for j in face]
                xx,yy,zz=zip(*q)
                for i in range(m.floor(min(xx)),m.floor(max(xx))+1):
                    for j in range(m.floor(min(yy)),m.floor(max(yy))+1):index[i,j].add(len(triangles))
                triangles.append((part,q))
    def clip(q,z,sign):
        result=[]
        for a,b in segments(q):
            i,j=sign*(a[2]-z),sign*(b[2]-z)
            if i>=0:result.append(a)
            if i*j<0:result.append(tuple(u+(v-u)*i/(i-j) for u,v in zip(a,b)))
        return result
    stone=[]
    for i,r in enumerate(after):
        x,y,z=xyz(r)
        radius,lo,hi=rad[r[0]];scale=abs(r[4]);radius*=scale
        near=[]
        for j in sorted(set().union(*(index[k] for k in cells(x,y,radius)))):
            part,q=triangles[j]
            q=clip(clip(q,z+lo*scale,1),z+hi*scale,-1)
            if not q:continue
            xy=[p[:2] for p in q]
            d,u,v=(0,x,y) if inside(x,y,xy) else min(nearest(x,y,*a,*b) for a,b in segments(xy))
            if d<=radius:near.append((d,part,u,v))
        if near:
            d,part,u,v=min(near)
            stone.append(dict(index=i,part=part,nearest=[u,v],distance=d,overlap=radius-d,xyz=[x,y,z]))
    stats.update(triangles=len(triangles),stone_possible=len(stone))
    write(name+'-stone.json',dict(stats=stats,sha256=hashes,stone=stone))
    print(len(stone),Counter(p['part'] for p in stone),[p['index'] for p in stone if p['distance']<.2])
