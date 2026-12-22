"""Sample the inner edge of the W05 stockades and house foundations. Units in cm."""
from west_watershed import root,rail,np,json,cKDTree
from collections import defaultdict
from math import sin,cos,radians,tau,atan2,degrees
from scipy.ndimage import map_coordinates
D=root.parent/'W05Detail'
towns=json.loads((D/'towns.json').read_text())
centers=json.loads((D/'centers.json').read_text())
r=np.random.default_rng(5760)
layers=defaultdict(list)
def xy(x,y,yaw,dx,dy):
    a=radians(yaw)
    return x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a)
def offset(k,d0,span=55):
    for j in range(k):
        yield (j+.5)/k*d0-d0/2+r.uniform(-span,span)
for code,center in centers.items():
    if code=='Egg':continue
    terrain=np.fromfile(D/(code+'.height'),'<f4').reshape(243,243)
    patch=defaultdict(list)
    def drop(k,x,y,z,yaw=0):patch[k].append((x,y,z,yaw))
    def scatter(k,x,y,z,yaw,dx,dy):drop(k,*xy(x,y,yaw,dx,dy),z,yaw)
    wx,wy,wz=towns[code+'_Well_01']['xyz']
    for n,v in towns.items():
        if not n.startswith(code+'_') or n.endswith('_In'):continue
        kind=n.split('_')[1]
        x,y,z=v['xyz']
        yaw=v['yaw']
        if kind in ('Palisade','Fence','Beds'):
            for group,points in v['batches'].items():
                for x,y,z,yaw in points:
                    if kind=='Beds':
                        for j in (-4,-3,-2,-1,0,1,2,3,4):
                            for dy in (0,160):
                                scatter('Vegetables',x,y,z+22,yaw,j*61+r.uniform(-8,8),dy+r.uniform(-11,11))
                    else:
                        for s in (-1,1):
                            if r.random()<.25:continue
                            for dx in offset(6 if kind=='Palisade' else 3,355 if kind=='Palisade' else 217,17):
                                scatter('Verge',x,y,z,yaw,dx,s*r.uniform(32,135))
                            if kind=='Palisade' and r.random()<.55:
                                scatter('Thicket',x,y,z,yaw,r.uniform(-180,180),s*r.uniform(80,169))
        if kind in ('House','Cabin','Izba','IzbaShut','Barn','Tavern','Infirmary','Chapel','Store','Forge','Warehouse','TarHouse','RaftOffice'):
            hx,hy,_=v['extent']
            cx,cy,_=v['center']
            for side in (-1,1):
                for i in offset(max(4,int(hy/44)),2*hy,26):
                    if side==1 and abs(i)<min(471,hy*.88):continue
                    dist=r.uniform(12,104)
                    scatter('Verge',cx,cy,z,yaw,side*(hx+dist),i)
                for i in offset(max(4,int(hx/36)),2*hx,29):
                    if r.random()<.26:continue
                    scatter('Verge',cx,cy,z,yaw,i,side*(hy+r.uniform(15,102)))
                    if r.random()<.13 and i<hx*.3:
                        scatter('Thicket',cx,cy,z,yaw,i,side*(hy+r.uniform(43,137)))
            if kind in ('Izba','IzbaShut','Cabin','House'):
                s=r.choice([-1,1])
                for i in range(24):
                    scatter('Verge',cx,cy,z,yaw,-hx+r.normal(0,122),s*(hy+r.normal(15,122)))
                if kind in ('Izba','IzbaShut'):
                    scatter('Bench',cx,cy,z,yaw,hx+23,-hy*.76)
        if kind=='Well':
            # Narrow and worn paving with open dirt between broken outer rings.
            for j in range(11):
                radius=155+37*j
                num=int(tau*radius/55)
                phase=r.random()
                for i in range(num):
                    a=tau*(i+phase)/num
                    if j>=4 and r.random()+.18*sin(a*5)<.065*(j-3):continue
                    drop('Cobbles',x+cos(a)*radius,y+sin(a)*radius,z+r.uniform(-1,1.4),degrees(a))
            if code in ('S1','S2','S5','S6'):
                t=dict(S1=125,S2=0,S5=163,S6=100)[code]
                for s in ([-1,1] if code in ('S2','S6') else [1]):
                    d0=778 if s==1 else 867
                    for j in (-1,1):
                        for i in range(15):scatter('Verge',x,y,z,t,s*(d0+r.normal(12,58)),j*r.normal(249,45))
                    scatter('Cargo',x,y,z,t,s*(d0+28),s*356)
                    scatter('Bench',x,y,z,t,s*(d0+249),-146)
    if code=='S4':
        for x in (-10780,-9540,-8950,-6880,-5320,-4170,1310,2240,3590,6900,7570,8370,8940,10320):
            scatter('Cargo',550905,-356441,-708,18,x,-1758)
        for x in offset(477,32500):
            if abs(x)<710:continue
            scatter('Verge',550905,-356441,-740,18,x,r.uniform(-2180,-1980))
    for k,values in patch.items():
        a=np.array(values)
        p=a[:,:2]
        h=map_coordinates(terrain,((p-center)/800+121).T[::-1],order=1,mode='nearest')
        ok=rail.query(p)[0]>3250
        if k in ('Verge','Thicket'):
            ok&=abs(a[:,2]-h)<63
            a[:,2]=h-3
            if code=='S4':
                v=-(a[:,0]-550905)*.309+(a[:,1]+356441)*.95106
                ok&=(v<-1993)|(v>1380)
            for name,b in towns.items():
                if not name.startswith(code+'_Gate'):continue
                dx,dy=(p-b['xyz'][:2]).T
                t=radians(b['yaw'])
                ok&=~((abs(dx*sin(t)-dy*cos(t))<370)&(np.hypot(dx,dy)<1300))
            sep=39 if k=='Verge' else 129
            ok&=np.array([j==min(row) for j,row in enumerate(cKDTree(p).query_ball_point(p,sep))])
        elif k in ('Bench','Cobbles'):ok&=abs(a[:,2]-h)<9
        layers[k].append(a[ok])
out={}
for k,rows in layers.items():
    data=np.concatenate(rows)
    assert np.isfinite(data).all() and len(data)>0
    data.astype('<f4').tofile(D/(k+'.court'))
    out[k]=dict(count=len(data),lo=data.min(0)[:3].tolist(),hi=data.max(0)[:3].tolist())
print({k:v['count'] for k,v in out.items()})
(D/'court.json').write_text(json.dumps(out,indent=2))
