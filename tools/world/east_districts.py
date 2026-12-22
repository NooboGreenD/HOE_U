"""Choose clear sites from the actually triangulated east, excluding saved props."""
import json
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree

out=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
rows=json.loads((out/'surface.json').read_text())
places=json.loads((out/'places.json').read_text())
groups=json.loads((out/'groves.json').read_text())
step=2.5924/4*100000/24*2
height=np.full((1326,1201),-10000.,dtype='f')
owner=np.zeros_like(height,'u1')
for k,row in enumerate(rows,1):
    path=out/(row['code']+'.bin')
    v=np.fromfile(path,'<f4',row['vertices']*9).reshape(-1,9)
    i,j=np.rint((v[:,:2]+[row['x'],row['y']])/step+[-729.5,879]).astype(int).T
    height[j,i]=v[:,2]
    owner[j,i]=k

props=cKDTree(np.vstack([np.fromfile(out/(g+'.inst'),'<f4').reshape(-1,5)[:,:2] for g in groups]))
wet=height<=-4500
sea=nd.binary_propagation(owner==0,mask=wet)
dist,nearest=nd.distance_transform_edt(~sea,return_indices=True)
bank=nd.distance_transform_edt(~wet)
fan=np.array([[1,1,0],[1,1,1],[0,1,1]],bool)
upper=nd.maximum_filter(height,footprint=fan)
lower=nd.minimum_filter(height,footprint=fan)
span=upper-lower
rng=np.random.default_rng(515112)
plan=[
    (1,'Headframe',5,1750,130,1020,'upland'),(2,'Redoubt',3,1750,22,195,'upland'),
    (3,'Apiary',11,1600,12,215,'rural'),(4,'Smelter',6,1950,6,43,'river'),
    (5,'Beacon',4,2800,4,125,'sea'),(7,'Granary',9,1840,10,120,'river'),
    (7,'Mill',12,1400,12,175,'rural'),(8,'Vineyard',9,1300,11,190,'rural'),
    (8,'Beacon',2,2800,4,95,'sea'),(11,'Watch',5,1800,40,370,'upland'),
    (12,'Mill',19,2100,10,150,'rural'),(13,'Redoubt',7,2300,35,290,'rift'),
    (14,'Kilns',7,1570,7,155,'rural'),(14,'Watch',3,1900,10,200,'sea'),
    (15,'Headframe',6,1850,90,900,'upland'),(15,'Beacon',1,1100,4,455,'tip')]
sites=[]
for k,kind,num,spacing,lo,hi,style in plan:
    clear=nd.minimum_filter((owner==k).astype('u1'),3)
    limit=1550 if kind=='Beacon' else 840 if kind=='Headframe' else 510 if kind=='Watch' else 315
    y,x=np.where((clear>0)&(span<limit)&(lower>lo*100-4500)&(upper<hi*100-4500)&(bank>1.8))
    wx,wy=(x+729.5)*step,(y-879)*step
    rank=rng.random(x.size)-span[y,x]/450.
    if style=='sea':
        rank-=np.abs(dist[y,x]-4)*.26
    if style=='tip':
        rank+=y*.12-dist[y,x]*.19
    if style=='river':
        rank-=abs(bank[y,x]-5)*.084+np.maximum(0,17-dist[y,x])*.08
    if style=='upland':
        rank+=height[y,x]/(hi*57)
    if style=='rift':
        ridge=nd.maximum_filter(height,45)
        rank+=np.clip((ridge[y,x]-height[y,x])/10200,0,1.2)
    if style=='rural':
        rank+=np.minimum(bank[y,x],8)*.04
    n=0
    for q in np.argsort(-rank):
        a,b=float(wx[q]),float(wy[q])
        if props.query([a,b])[0]<6500: continue
        if any((p['x']-a)**2+(p['y']-b)**2<(100*spacing)**2 for p in places+sites): continue
        j,i=int(y[q]),int(x[q])
        if style in ('sea','tip') and dist[j,i]>14: continue
        yaw=float(rng.uniform(-179,179))
        if style in ('sea','tip'):
            sy,sx=nearest[:,j,i]
            yaw=float(np.degrees(np.arctan2(sy-j,sx-i)))
        n+=1
        # A lattice point's triangle fan extends to at least step/sqrt(2).
        factor=.49 if kind=='Beacon' else .96
        top=height[j,i]+factor*(upper[j,i]-height[j,i])
        sites.append(dict(name=f'E{k:02d}_{kind}_{n:02d}',kind=kind,x=round(a),y=round(b),
                          z=round(float(top))+10,yaw=round(yaw,3),max_drop=round(float(span[j,i])*factor)+10))
        if n==num: break
    print(k,kind,n,num)
    assert n, (k,kind)
print(len(sites))
(out/'districts.json').write_text(json.dumps(sites,indent=2))

