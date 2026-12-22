"""Worn paths and courtyards for W05. XY in cm. Z comes from the surveyed, saved landscape."""
import json,math
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parents[2]/'HOE/Saved/W05Detail'
towns=json.loads((D/'towns.json').read_text())
centers=json.loads((D/'centers.json').read_text())
rng=np.random.default_rng(5991)
def field(n,x,y):
    f=gaussian_filter(rng.normal(size=(n,n)),(x,y),mode='wrap')
    return f/f.std()
def texture(name,wood):
    n=1024
    y,x=np.mgrid[:n,:n]
    if wood:
        v=y+field(n,40,113)*6+field(n,106,210)*19
        t=np.zeros((n,n))
        for _ in range(13):
            a,b=rng.uniform(0,n,2)
            dx=(x-a+n/2)%n-n/2
            dy=(y-b+n/2)%n-n/2
            d=np.hypot(dx*.38,dy)
            v+=np.exp(-(d/46)**2)*dy*2
            t+=np.exp(-(d/16)**2)*(.5+np.cos(d*.6)*.36)
        h=.39*np.cos(v*np.pi/6.4)+field(n,2,43)*.64+field(n,.83,19)*.55+field(n,13,72)*.66-t*3+field(n,.39,1.3)*.51
        h+=np.maximum(0,field(n,.82,80)-1.9)*-1.6
    else:
        h=field(n,22,22)*.68+field(n,6,6)*.66+field(n,1.9,1.9)*.58+field(n,.5,.5)*.49
        for num,size in ((250,13),(4300,4)):
            p=rng.uniform(0,n,(num,2))
            dist=cKDTree(p,boxsize=n).query(np.stack([x,y],axis=-1))[0]/size
            h+=np.maximum(0,1.0-dist**2)*1.38-.44*np.exp(-((dist-1)*6)**2)
    dx=np.roll(h,1,1)-np.roll(h,-1,1)
    dy=np.roll(h,1,0)-np.roll(h,-1,0)
    tex=np.stack([127+dx*37,127+dy*37,134+h*36],axis=-1)
    (D/('T_W05_'+name+'.tga')).write_bytes(bytes((0,0,2,0,0,0,0,0,0,0,0,0,0,4,0,4,24,32))+np.clip(tex,1,254).astype('u1').tobytes())
texture('Weathered',True)
texture('Scree',False)
routes={}
def height(code,p):
    grid=np.fromfile(D/(code+'.height'),'<f4').reshape(243,243)
    return map_coordinates(grid,np.moveaxis(((p-centers[code])/800+121)[...,::-1],-1,0),order=1,mode='nearest')
def way(code,points,width,kind='lane'):
    p=np.asarray(points,dtype=float)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=-1))]
    a=np.linspace(0,s[-1],int(s[-1]/66)+2)
    curve=CubicSpline(s,p,bc_type='natural')
    u=curve(a)
    direction=curve(a,1)
    normal=direction[:,::-1]*[-1,1]/np.linalg.norm(direction,axis=1)[:,None]
    u+=normal*(np.sin(a*.0085)*width*.029+np.sin(a*.012)*width*.019)[:,None]
    cols=np.array([-1.23,-1.,-.84,-.61,-.37,0,.37,.61,.84,1.,1.23])
    v=cols[None,:]*(1+.075*np.sin(a[:,None]*.0057)+.043*np.sin(a[:,None]*.013))
    v+=rng.uniform(-1,1,size=v.shape)*(.03+.045*cols**2)
    xy=u[:,None,:]+normal[:,None,:]*v[:,:,None]*width/2
    z=height(code,xy)
    z+=np.array([-2.3,1.6,2.1,2.3,2.5,2.65,2.6,2.2,2.1,1.4,-2.4])+rng.uniform(-.45,.45,v.shape)
    if kind=='post':z+=1.55
    routes.setdefault(code,[]).append(dict(kind=kind,rows=np.concatenate([xy,z[:,:,None]],-1).round(2).tolist()))
# Keep the platform, switch and both track beds entirely intact.
way('BP',[(-706,12),(-206,-316),(242,-605),(353,-994),(437,-1400),(654,-1638),(845,-1650)],235)
way('BP',[(3036,-1650),(3730,-1728),(4530,-2180),(5430,-2610),(6200,-3230),(7610,-3485),(8660,-3930),(9640,-4535),(10430,-5210),(11030,-5350),(11687,-4976)],322,'mast')
way('BP',[(9511,-4390),(9232,-3870),(9208,-3320),(9290,-2855)],187,'post')
way('BP',[(-600,10),(-1063,584),(-1837,967),(-2287,1211),(-2588,1303)],285)
way('BP',[(-2554,1297),(-3324,1332),(-3830,1587),(-3800,2196)],218,'post')
way('BP',[(-2453,1284),(-2110,928),(-1990,361)],191)
way('BP',[(-1106,620),(-700,1191),(-260,1877),(275,2244),(365,2770)],223)
way('BP',[(-2700,1290),(-3860,1073),(-4840,1254),(-5440,1644),(-5610,2643),(-5455,4393),(-5403,6470),(-5243,8910),(-5310,11152)],271)
way('BP',[(-4850,1275),(-5260,498),(-5458,-773),(-5508,-2229),(-5414,-3454),(-5286,-5240),(-5469,-7400)],249)
for y in (4725,6599,-3674,-1657,8207,10535,-8609):
    way('BP',[(-5410,y-185),(-5663,y-66),(-6100,y)],151,'post')
way('BP',[(-5258,8509),(-4587,8427),(-3600,8098),(-2975,8447)],190)
# Foot-worn spurs between the well, the gates and real entrances in the round settlements.
for code in ['S1','S2','S5','S6']:
    start=np.array(towns[code+'_Well_01']['xyz'][:2])
    for n,v in towns.items():
        if not n.startswith(code+'_') or n.endswith('_In'):continue
        kind=n.split('_')[1]
        if kind not in ('Gate','Izba','IzbaShut','House','Cabin','Forge','Barn'):continue
        a=np.radians(v['yaw'])
        t=np.array([np.cos(a),np.sin(a)])
        b=t[::-1]*[-1,1]
        p=np.array(v['xyz'][:2])
        if kind=='Gate':
            way(code,[p+q*t+b*e for q,e in [(-1400,50),(-705,28),(0,0),(575,-30),(1320,-198)]],298)
            continue
        if np.linalg.norm(p-start)>4400:continue
        front,across={'Cabin':(421,0),'House':(537,0),'Izba':(748,-600),'IzbaShut':(748,-600),'Forge':(1010,0),'Barn':(675,0)}[kind]
        end=p+t*front+b*across
        dist=np.linalg.norm(end-start)
        if dist<840:continue
        d=(end-start)/dist
        side=d[::-1]*[-1,1]
        way(code,[start+d*408,start+d*(dist*.60)+side*rng.uniform(-125,125),end+t*187,end],rng.uniform(131,194))
grid=routes['BP'][1]['rows']
clear=[row[5][:2]+[576] for row in grid[::9]]
clear+=[[9780,-2410,1540],[9250,-3500,710],[11130,-5220,830]]
(D/'travel.json').write_text(json.dumps(dict(routes=routes,clear=clear)))
print('W05 travel',[(k,len(v))for k,v in routes.items()],len(clear))
print('house z',height('BP',np.array([[9780,-2410],[10580,-3050],[8980,-3050]])))
