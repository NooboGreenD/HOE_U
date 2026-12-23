"""Cook the actual W05 relief triangles and a sampled buffer along the Western route."""
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial import cKDTree
import json,struct
root=Path(__file__).resolve().parents[2]/'HOE'
src=root/'Saved/WestSurface'
out=root/'Content/HOE/World/West/PlantData'
out.mkdir(parents=True,exist_ok=True)
m=next(r for r in json.loads((src/'relief.json').read_text()) if r['name']=='W05_Ridges')
assert m['center']==[-418300,101200,0]
v,n=m['vertices'],m['triangles']
p=src/'W05_Ridges.mesh'
xyz=np.fromfile(p,'<f4',v*11).reshape(-1,11)[:,:3].astype(float)+m['center']
faces=np.fromfile(p,'<i4',offset=v*44).reshape(-1,3)
assert faces.shape==(n,3) and np.isfinite(xyz).all() and faces.min()==0 and faces.max()<v
rail=[]
for r in json.loads((root/'Saved/ET40/west20.json').read_text()):
    x=np.array(r['points'])[:,:2]
    pts=CubicHermiteSpline(np.arange(len(x)),x,np.gradient(x,axis=0))(np.linspace(0,len(x)-1,4*(len(x)-1)+1))
    rail.append(np.c_[pts[:-1],pts[1:]])
rail=np.concatenate(rail)
assert np.max(np.linalg.norm(rail[:,2:]-rail[:,:2],axis=1))<1200
with (out/'WestSlope.bin').open('wb') as f:
    f.write(struct.pack('<4i',50502,v,n,len(rail)))
    xyz.astype('<f4').tofile(f)
    faces.tofile(f)
    rail.astype('<f4').tofile(f)
q=xyz[faces].mean(1)
ix=np.argsort(-q[:,2])
samples=[]
for i in ix:
    if all(np.linalg.norm(np.asarray(x[:2])-q[i,:2])>50000 for x in samples):samples.append(q[i].tolist())
    if len(samples)==32:break
(root/'Saved/W05Detail/summits.json').write_text(json.dumps(samples))
print('W05_SURFACE',v,n,len(rail),samples[:2])
