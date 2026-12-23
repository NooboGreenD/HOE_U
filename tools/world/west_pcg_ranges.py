"""Bake the real triangles of all Western ridges for PCG height projection."""
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicHermiteSpline
import json,struct
root=Path(__file__).resolve().parents[2]/'HOE'
src=root/'Saved/WestSurface'
out=root/'Content/HOE/World/West/PlantData'
out.mkdir(parents=True,exist_ok=True)

P,F=[],[]
samples={}
pivots={}
nv=0
for m in json.loads((src/'relief.json').read_text()):
    if m['kind']!='Ridges':continue
    key=m['name']
    v,n=m['vertices'],m['triangles']
    p=src/(key+'.mesh')
    xyz=np.fromfile(p,'<f4',v*11).reshape(-1,11)[:,:3].astype(float)+m['center']
    faces=np.fromfile(p,'<i4',offset=v*44).reshape(-1,3)
    assert faces.shape==(n,3) and np.isfinite(xyz).all() and faces.min()==0 and faces.max()<v
    P.append(xyz)
    F.append(faces+nv)
    nv+=v
    pivots[key]=m['center']
    # Meshes are regular grids, one per distinct hill. Include each crest
    # and samples down both shoulders, where the PCG trees will be visible.
    side=35 if key[:3] in ('W01','W02') else 25
    part=(side-1)**2*2
    assert n%part==0
    q=xyz[faces].mean(1).reshape(-1,part,3)
    samples[key]=[]
    for hill in q:
        samples[key].extend([hill[hill[:,2].argmax()].tolist(),*hill[::max(1,part//12)].tolist()])
    print(key,len(q),n)
assert len(samples)==6
xyz,faces=np.concatenate(P),np.concatenate(F)
v,n=len(xyz),len(faces)
rail=[]
for r in json.loads((root/'Saved/ET40/west20.json').read_text()):
    x=np.array(r['points'])[:,:2]
    pts=CubicHermiteSpline(np.arange(len(x)),x,np.gradient(x,axis=0))(np.linspace(0,len(x)-1,4*(len(x)-1)+1))
    rail.append(np.c_[pts[:-1],pts[1:]])
rail=np.concatenate(rail)
assert np.max(np.linalg.norm(rail[:,2:]-rail[:,:2],axis=1))<1200
with (out/'WestRanges.bin').open('wb') as f:
    f.write(struct.pack('<4i',50502,v,n,len(rail)))
    xyz.astype('<f4').tofile(f)
    faces.tofile(f)
    rail.astype('<f4').tofile(f)

(src/'range_samples.json').write_text(json.dumps(dict(samples=samples,pivots=pivots)))
print('WEST_PCG_SURFACES',v,n,len(rail))
