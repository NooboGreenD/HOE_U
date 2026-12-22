"""Sample low-density groves and exposed rock directly on the east surface triangles."""
import json
from pathlib import Path
import numpy as np

out = Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
rows = json.loads((out/'surface.json').read_text())
sites = json.loads((out/'places.json').read_text())
rng = np.random.default_rng(51516)
step = 2.5924/4*100000/24*2
height = np.full((1326,1201), -10000.,dtype='f')
owner = np.zeros((1325,1200),dtype='u1')
normal = np.zeros_like(height)
for k,row in enumerate(rows,1):
    path = out/(row['code']+'.bin')
    v = np.fromfile(path,'<f4',row['vertices']*9).reshape(-1,9)
    i,j = np.rint((v[:,:2]+[row['x'],row['y']])/step+[ -729.5,879]).astype(int).T
    height[j,i] = v[:,2]
    normal[j,i] = v[:,5]
    a = np.fromfile(path,'<i4',offset=row['vertices']*36)[::6]
    owner[j[a],i[a]] = k
coverage = [185,45,158,78,209,175,45,78,107,153,52,48,122,55,115]
spruce = [.95,.41,.69,.32,.92,.35,.08,.28,.46,.25,.18,.09,.63,.2,.91]
groups = {}
for k,n in enumerate(coverage,1):
    y,x = np.where((owner==k)&(height[:-1,:-1]>-4000)&(height[:-1,:-1]<77000)&(normal[:-1,:-1]>.93))
    a = rng.choice(len(y),n,replace=False)
    cy,cx = y[a],x[a]
    # Groves, not rows. Jittered cells keep the trunks apart.
    gy,gx = np.indices((12,12))
    size = (n,12,12)
    yaw = rng.uniform(-np.pi,np.pi,(n,1,1))
    u = (gx-5.5+rng.uniform(-.32,.32,size))*rng.uniform(.17,.33,(n,1,1))
    v = (gy-5.5+rng.uniform(-.32,.32,size))*rng.uniform(.14,.28,(n,1,1))
    ix = cx[:,None,None]+np.cos(yaw)*u-np.sin(yaw)*v
    iy = cy[:,None,None]+np.sin(yaw)*u+np.cos(yaw)*v
    ix,iy = ix.flatten(),iy.flatten()
    x,y = np.floor(ix).astype(int),np.floor(iy).astype(int)
    a,b = ix-x,iy-y
    # Match the NW to SE diagonal used for the collision mesh.
    z = ((1-np.maximum(a,b))*height[y,x]+np.minimum(a,b)*height[y+1,x+1]
         +np.maximum(0,a-b)*height[y,x+1]+np.maximum(0,b-a)*height[y+1,x])
    wx,wy = (ix+729.5)*step,(iy-879)*step
    keep = (owner[y,x]==k)&(z>-4130)&(z<81500)&(normal[y,x]>.915)
    keep &= np.hypot(wx-4200000,wy+1604000)>88000
    for p in sites:
        keep &= np.hypot(wx-p['x'],wy-p['y']) > (113000 if p['name']=='E10_Valt' else 9600)
    keep &= rng.random(len(x)) < np.tile(np.clip(.98-((gx-5.5)**2+(gy-5.5)**2)/55,0,.92).ravel(),n)
    mode = np.where(rng.random(len(x))<spruce[k-1],0,1)
    mode[(rng.random(len(x))<.08)|(normal[y,x]<.96)] = 2
    for asset in range(3):
        q = keep & (mode==asset)
        count = int(q.sum())
        vals = np.column_stack([wx[q],wy[q],z[q]-[28,20,18][asset],rng.uniform(0,360,count),
                                rng.uniform(.72,1.42 if asset!=2 else 3.8,count)])
        key=f'E{k:02d}_{asset}'
        vals.astype('<f4').tofile(out/(key+'.inst'))
        groups[key] = count
print(sum(groups.values()),'instances',len(groups),'batches')
(out/'groves.json').write_text(json.dumps(groups,indent=2))

