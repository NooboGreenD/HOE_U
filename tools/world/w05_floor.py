"""Ferns, flower drifts, riparian gravel and gardens tied to the surveyed W05 data."""
from west_watershed import root,ground,rail,road,water,places,rivers,np,json,cKDTree,w
from scipy.ndimage import map_coordinates,gaussian_filter
from collections import defaultdict
import math,struct
D=root.parent/'W05Detail'
towns=json.loads((D/'towns.json').read_text())
centers=json.loads((D/'centers.json').read_text())
rng=np.random.default_rng(90551)
sets=defaultdict(list)
def put(k,p):
    if len(p):sets[k].append(p)
def pos(q,z):return np.column_stack([q,z])
def clear(p,dist):
    return (rail.query(p)[0]>3800+dist)&(road.query(p)[0]>780+dist)
for code,center in centers.items():
    center=np.array(center)
    h=np.fromfile(D/(code+'.height'),'<f4').reshape(243,243)
    def z(q):return map_coordinates(h,((q-center)/800+121).T[::-1],order=1,mode='nearest')
    site=[v for n,v in towns.items() if n.startswith(code+'_')]
    obstacles=[]
    for a in site:
        if 'mesh' in a:obstacles.append((*a['center'][:2],max(a['size'][:2])+160))
        for mesh,instances in a.get('batches',{}).items():
            for x,y,height,yaw in instances:
                obstacles.append((x,y,366 if 'Beds' in mesh else 192))
                if 'Beds' not in mesh:continue
                rot=math.radians(yaw)
                cr,sr=math.cos(rot),math.sin(rot)
                for i in range(-4,5):
                    point=np.array([[x+61*i*cr+sr*160,y+61*i*sr-cr*160]])
                    if rail.query(point)[0]>3200:put('Garden',pos(point,[height+24]))
    if code=='Egg':obstacles.append((*center,6740))
    c=towns[code+'_Well_01']['xyz'][:2] if code!='Egg' else center
    for layer,count,spacing in [('Pioneer',400,455),('Hazel',1380,130),('Moss',5700,60)]:
        radius=rng.uniform(5300 if code in ('S2','S5') else 7400,29200,count)
        theta=rng.uniform(0,math.tau,count)
        q=np.stack((radius*np.cos(theta),radius*np.sin(theta)),axis=1)+c
        ok=clear(q,spacing)&(water.query(q)[0]>2650+spacing)&(z(q)>w.SEA+420)
        if code=='S4':
            d=q-[550905,-356441]
            u=d[:,0]*.9511+d[:,1]*.309
            v=-d[:,0]*.309+d[:,1]*.9511
            ok&=~((abs(u)<26900)&(v>-8800)&(v<3800))
        if code=='BP':ok&=radius>15200
        # The west village entrances and paths are reserved even on the open side of a gate.
        for a in site:
            if '_Gate_' in a['label']:
                dx,dy=(q-np.array(a['xyz'][:2])).T
                t=math.radians(a['yaw'])
                ok&=~((abs(dx*np.sin(t)-dy*np.cos(t))<990)&(np.hypot(dx,dy)<6300))
        for x,y,r in obstacles:
            ok&=(q[:,0]-x)**2+(q[:,1]-y)**2>(r+spacing)**2
        ok&=(np.abs(z(q+[300,0])-z(q-[300,0]))+np.abs(z(q+[0,300])-z(q-[0,300])))<257
        ok&=np.sin(q[:,0]/1292+.16*np.sin(q[:,1]/317))+np.cos(q[:,1]/2094)>.16
        q=q[ok]
        put(layer,pos(q,z(q)))
# The width of each margin is measured independently from the river level to the land intersection.
for i,line in enumerate(rivers[:37]):
    r=np.array(line)
    length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r[:,:2],axis=0),axis=1))]
    a=np.linspace(0,length[-1],len(r)*4)
    q=np.stack([np.interp(a,length,t) for t in r.T],1)
    v=np.gradient(q[:,:2],axis=0)
    v/=np.linalg.norm(v,axis=1)[:,None]
    n=np.stack((-v[:,1],v[:,0]),1)
    for sgn in [-1,1]:
        idx=np.where((np.sin(a/2713+i)+np.sin(a/5921+1.4*sgn)+rng.normal(0,.27,len(a)))>0.72)[0]
        if not len(idx):continue
        samples=q[idx,None,:2]+sgn*n[idx,None,:]*np.arange(700,2301,100)[None,:,None]
        h=ground(samples)
        near=np.argmin(abs(h-q[idx,2,None]),axis=1)
        p=samples[np.arange(len(idx)),near]
        for layer,m,off,low,high in [('Shingle',3,-45,-85,118),('Moss',2,380,46,246),('Hazel',1,712,120,390)]:
            j=idx.repeat(m)
            pt=p.repeat(m,axis=0)+v[j]*rng.normal(0,186,(len(j),1))+sgn*n[j]*(off+rng.normal(0,128,(len(j),1)))
            g=ground(pt)
            ok=clear(pt,210)&(places.query(pt)[0]>2730)&(g-q[j,2]>=low)&(g-q[j,2]<=high)&(g>w.SEA+80)
            ok&=abs(ground(pt+n[j]*98)-ground(pt-n[j]*98))<108
            put(layer,pos(pt[ok],g[ok]))
# Fine gravel and low herbs on the outer edge opposite the S4 timber landing.
a=math.radians(18)
rot=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
for layer,n,low,high in [('Shingle',1450,-52,147),('Moss',1320,109,265),('Hazel',224,121,285)]:
    u=rng.uniform(-17500,16700,n)
    v=rng.uniform(1080,3570,n)
    q=np.stack([u,v],1)@rot+[550905,-356441]
    z=ground(q)
    level=-935-.0064*u
    ok=(z-level>low)&(z-level<high)&(np.abs(u)>1000)&(v<=3250)
    put(layer,pos(q[ok],z[ok]))
manifest={}
for k,g in sets.items():
    p=np.concatenate(g)
    radius=dict(Shingle=94,Garden=29,Moss=147,Pioneer=573,Hazel=189)[k]
    ids=[i for i,a in enumerate(cKDTree(p[:,:2]).query_ball_point(p[:,:2],radius)) if i==min(a)]
    p=p[ids]
    assert np.isfinite(p).all()
    p.astype('<f4').tofile(D/(k+'.pcg'))
    manifest[k]=dict(count=len(p),lo=p.min(0).tolist(),hi=p.max(0).tolist())
print('W05_FLOOR',{k:v['count'] for k,v in manifest.items()})
(D/'floor.json').write_text(json.dumps(manifest,indent=2))
# Tangent-space flow texture. Independent lengths along and across the current.
n=512
def noise(s):
    v=gaussian_filter(rng.normal(size=(n,n)),s,mode='wrap')
    return v/v.std()
f=noise((6,2.1))+.6*noise((2,1.4))+.83*noise((27,6))+.19*noise((.86,.8))
dx=(np.roll(f,1,1)-np.roll(f,-1,1))*.37
dy=(np.roll(f,1,0)-np.roll(f,-1,0))*.78
body=np.clip(np.stack([108+f*35,128+dy*66,128+dx*66],2),0,255).astype('u1')
(D/'T_W05_Current.tga').write_bytes(bytes((0,0,2,0,0,0,0,0,0,0,0,0,0,2,0,2,24,32))+body.tobytes())
