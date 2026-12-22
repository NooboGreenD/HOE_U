"""Build valid ground samples for the editable PCG graphs. No spawning here."""
import json
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from east_harbour import data,owner,src,rows,world,interp,xy0,step
rng=np.random.default_rng(94261)
sites=json.loads((src/'districts.json').read_text())
places=json.loads((src/'places.json').read_text())
districts=np.array([[p['x'],p['y']] for p in sites])
avoid=cKDTree(districts)
port=np.load(src/'quay.npy')
water=data[:,:,0]<=-4500
shore=nd.distance_transform_edt(~water)
y,x=np.indices(owner.shape)
field=np.zeros(owner.shape)
for s,w in [(19,.38),(7,.34),(3,.22),(1.6,.11)]:
    field+=w*nd.map_coordinates(rng.normal(size=(int(1326/s)+6,int(1201/s)+6)),[y/s+2,x/s+2],order=3)
def rnd(a,b):return rng.uniform(a,b)
evergreen=[.97,.41,.76,.49,.93,.35,.08,.28,.66,.29,.26,.06,.65,.14,.95]
cover=[.89,.12,.61,.28,.83,.43,.09,.37,.45,.24,.14,.03,.35,.08,.57]
layers={}
def add(code,kind,coords):
    if len(coords):
        layers.setdefault(code+'_'+kind,[]).append(coords)

def place(code,kind,x,y):
    if not len(x):return
    ix,iy=np.floor(x/step-729.5).astype(int),np.floor(y/step+879).astype(int)
    ok=(ix>0)&(iy>0)&(ix<1199)&(iy<1324)
    x,y,ix,iy=x[ok],y[ok],ix[ok],iy[ok]
    q=world(x,y)
    z=q[:,0]
    k=int(code[1:])
    ok=(owner[iy,ix]==k)&(z>-4370)&(z<80400)&(q[:,3]>(.988 if kind=='Canopy' else .94))
    ok&=np.hypot((x-xy0[0])/38700,(y-xy0[1])/48200)>1.36
    ok&=np.hypot(x-6159650,y+1371812)>104500
    ok&=np.hypot((x-6587000)/230000,(y+1650000)/198000)>1.0
    d=avoid.query(np.column_stack([x,y]))[0]
    ok&=d>(8600 if kind=='Canopy' else 4900)
    if kind=='Reeds':
        ok&=z<-3760
    if kind in ('Trees','Canopy'):
        ok&=z>-4070
        # Leave open pasture, steppe, orchards and red cliffs between wooded bands.
        if k in (2,7,11,12,14):ok&=(field[iy,ix]>.32)|(shore[iy,ix]<4)
    xyz=np.column_stack([x[ok],y[ok],z[ok]])
    if kind=='Trees':
        mask=rng.random(len(xyz))<evergreen[k-1]
        add(code,'Fir',xyz[mask])
        add(code,'Oak',xyz[~mask])
    else:add(code,kind,xyz)


for k,r in enumerate(rows,1):
    c=r['code']
    # Unpack the earlier small trial clusters into individual tree candidates.
    old=np.vstack([np.fromfile(src/(c+'_'+str(t)+'.inst'),'<f4').reshape(-1,5) for t in (0,1)])
    place(c,'Trees',old[:,0],old[:,1])
    j,i=np.where((owner==k)&(data[:,:,0]>-4300)&(data[:,:,0]<79000)&(data[:,:,3]>.968))
    vx=(i+729.5+rng.random(len(i)))*step
    vy=(j-879+rng.random(len(j)))*step
    keep=(field[j,i]>.58-.77*cover[k-1])&(rng.random(len(i))<.43*cover[k-1])
    place(c,'Canopy',vx[keep],vy[keep])
    mask=(rng.random(len(i))<.054)&(field[j,i]>-.1)
    place(c,'Shrubs',vx[mask],vy[mask])
    j,i=np.where((owner==k)&(shore<=2.1)&(shore>0))
    n=min(len(i),490)
    sample=rng.choice(len(i),n,False)
    x=(i[sample]+729.5)*step
    y=(j[sample]-879)*step
    for _ in range(5):place(c,'Reeds',x+rng.normal(0,2250,n),y+rng.normal(0,2250,n))
    # Small grassy patches and scrub around inhabited areas, never on a foundation.
    for site in [p for p in sites if p['name'][:3]==c]:
        for layer,num,limit in [('Grass',520,11300),('Shrubs',46,13300),('Trees',26,17800)]:
            if k in (2,12,14) and layer=='Trees':continue
            a=rng.uniform(-np.pi,np.pi,num)
            radius=rng.uniform(4900,limit,num)
            place(c,layer,site['x']+radius*np.cos(a),site['y']+radius*np.sin(a))
    for layer,num in [('Grass',2900),('Shrubs',1270)]:
        pick=rng.integers(len(old),size=num)
        place(c,layer,old[pick,0]+rng.normal(0,880,num),old[pick,1]+rng.normal(0,880,num))
    if c=='E10':
        for layer,num in [('Trees',1720),('Grass',5870),('Shrubs',1100)]:
            a=rng.uniform(-np.pi,np.pi,num)
            rad=rng.uniform(105000,167000,num)
            valid=(np.abs(np.sin((a+np.deg2rad(32))*4))>.21)&(np.sin(a*19+rad/7550)>.02)
            place(c,layer,6159650+rad[valid]*np.cos(a[valid]),-1371812+rad[valid]*np.sin(a[valid]))

# The detailed harbour has a second, 4 m rather than 54 m triangulation.
centers=np.array([v['xyz'][:2] for key,v in json.loads((src/'port_actors.json').read_text()).items()
                  if key.startswith('P0_') and v['xyz'][0]>4000000])-xy0
obstacles=cKDTree(centers)
for layer,num,clear in [('Grass',26700,1750),('Shrubs',4300,1920),('Reeds',17150,1830),('Trees',3670,2390)]:
    xy=rng.uniform([-52400,-62600],[53000,61300],size=(num,2))
    x,y=xy.T
    z,dy,dx=interp(port,(x+60000)/400,(y+66000)/400).T
    r=np.hypot(x/38700,y/48200)
    urban=(np.hypot(x+6050,y+48)<35500)&(x>-7400)
    keep=(~urban)&(r<1.135)&(z>32)&(np.hypot(dx,dy)<.34)&(obstacles.query(xy)[0]>clear)
    keep&=~(((x>-13150)&(x<-3220)&(y>-32700)&(y<-16600))|((x>-11500)&(x<-3110)&(y>25750)&(y<32000)))
    keep&=(np.hypot(x+21235,y+8698)>5400)&(np.hypot(x+9200,y-21100)>6300)&(np.hypot(x-23700,y-24600)>7100)
    keep&=(z>world(x+xy0[0],y+xy0[1])[:,0]+4500)
    if layer=='Reeds':keep&=z<203
    if layer=='Trees':
        keep&=(z>220)&(np.sin(x/4160)+np.sin(y/3200)+.7*np.sin((x+y)/1830)>.35)
    if layer=='Grass':
        keep&=np.minimum(abs(y+26000-.16*x-910*np.sin(x/4490)),abs(y-24200+.12*x+890*np.cos(x/3850)))>465
    a=np.column_stack([x[keep]+xy0[0],y[keep]+xy0[1],z[keep]-4500])
    if layer=='Trees':
        add('E09','Fir',a[::2]);add('E09','Oak',a[1::2])
    else:add('E09',layer,a)

# Flanking shelter belts meet the landward edge of the marsh. Keep shipping lanes open.
rng=np.random.default_rng(6767)
for layer,count in [('Trees',4600),('Canopy',752),('Grass',5700),('Shrubs',3450)]:
    a=rng.uniform(-2.31,2.38,count)
    r=rng.uniform(1.27,3.8,count)
    x,y=38700*r*np.cos(a),48200*r*np.sin(a)
    mask=(np.sin(x/13550)+.53*np.sin(y/4100)+np.cos((y-x*.4)/11900)>.0)&(abs(y)>5710)
    place('E09',layer,x[mask]+xy0[0],y[mask]+xy0[1])

# Ground cover and small copses between the radial paths and the 16 courtyards.
for layer,count in [('Trees',15400),('Grass',22800),('Shrubs',9900),('Reeds',37800)]:
    x=rng.uniform(6385000,6799000,count)
    y=rng.uniform(-1865000,-1450000,count)
    sample=world(x,y)
    z=sample[:,0]
    keep=(z>-4450)&(z<4200)&(sample[:,3]>.956)
    keep&=owner[np.floor(y/step+879).astype(int),np.floor(x/step-729.5).astype(int)]==6
    keep&=(np.hypot((x-6587000)/230000,(y+1650000)/198000)<1.0)
    if layer=='Reeds':
        keep&=z<-4200
    if layer=='Trees':
        keep&=(z>-3650)&(np.cos(x/6770)+np.sin(y/7370)+np.sin((x+y)/5000)>.37)
    for loc in places[1:]:
        a=np.radians(loc['yaw'])
        dx,dy=x-loc['x'],y-loc['y']
        along=dx*np.cos(a)+dy*np.sin(a)
        across=dy*np.cos(a)-dx*np.sin(a)
        keep&=(np.hypot(dx,dy)>8860)&~((along>0)&(along<55500)&(abs(across)<2350))
    xyz=np.column_stack([x[keep],y[keep],z[keep]])
    if layer=='Trees':
        add('E06','Fir',xyz[::3]);add('E06','Oak',xyz[1::3]);add('E06','Oak',xyz[2::3])
    else:add('E06',layer,xyz)
manifest={}
for key,sets in sorted(layers.items()):
    coords=np.concatenate(sets)
    coords.astype('<f4').tofile(src/(key+'.pcg'))
    manifest[key]=len(coords)
print('PCG_INPUT',len(manifest),sum(manifest.values()),{k:v for k,v in manifest.items() if k.startswith('E09')})
(src/'pcg.json').write_text(json.dumps(manifest,indent=2))
