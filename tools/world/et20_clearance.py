"""Sweep a 52.8 m pitch car against its neighbours on the measured western splines.
Measurements in cm. Preserve the on-disk reverse paths, branch endpoints and elevations.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from collections import Counter
import json
s=Path(__file__).resolve().parents[2]/'HOE/Saved/ET40'
src=json.loads((s/'west.json').read_text())
lines=src['lines']
assert len(lines)==45 and all(0<=l['section']<200 for l in lines)
rows=[]
for i,l in enumerate(lines):
    if 'обход' in l['title']:continue
    q=dict(l)
    if i+1<len(lines) and 'обход' in lines[i+1]['title']:
        a,b=np.array(l['points']),np.array(lines[i+1]['points'])
        assert l['section']==lines[i+1]['section'] and l['next_section']==lines[i+1]['next_section']
        assert np.allclose(a[[0,-1]],b[[0,-1]]) and np.max(np.linalg.norm(a-b,axis=1))<1202
        q['points']=(a+(b-a)*640/1200).tolist()
        q['berth']=True
    rows.append(q)
assert len(rows)==34
def unit(t):return t/np.maximum(np.linalg.norm(t,axis=1,keepdims=True),.0001)
def perp(t):return np.stack([-t[:,1],t[:,0]],1)
def dot(a,b):return (a*b).sum(axis=1)
def sweep(points,lo,hi):
    p=np.asarray(points)
    k=np.arange(len(p))
    curve=CubicHermiteSpline(k,p,np.gradient(p,axis=0))
    key=np.arange(0,len(p)-1,.025)
    q=curve(key)
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
    def sample(t):return curve(np.interp(t,length,key))[:,:2]
    d=np.arange(max(4600,length[int(40*lo)]),min(length[-1]-4600,length[int(40*hi)]),95.)
    if not len(d):return
    def pose(d):
        a,b=sample(d-1800),sample(d+1800)
        return (a+b)/2,unit(b-a)
    a,u=pose(d-2640)
    b,v=pose(d+2640)
    h=unit(u+v)
    bend=np.rad2deg(np.arccos(np.clip(dot(u,v),-1,1)))
    # Separating plane normal is the bisector of the two car tangents.
    # Full bounding box for both cars, including the restaurant eaves and suite balconies.
    # The lookout above the tender / ward, and the leading snowplough, affect
    # lateral clearance only. Keep the actual joint anchors at 22.9 m.
    half=2405
    gap=dot(b-a,h)-half*dot(u+v,h)-1122*(abs(dot(perp(u),h))+abs(dot(perp(v),h)))
    bridge=np.linalg.norm(b-a-2290*(u+v),axis=1)
    # Lateral swept distance from centreline, including body corners and chord sagitta.
    over=0.
    for t in (-half,0,half,2686):
        delta=a+u*t-sample(d-2640+t)
        over=max(over,np.max(abs(dot(delta,perp(u))))+1122)
    return len(d),float(gap.min()),float(bend.max()),float(over),float(bridge.min()),float(bridge.max())
results={}
for i,l in enumerate(rows):
    a=l['points']
    results[str(i)]=sweep(a,0,len(a)-2)
    for j,r in enumerate(rows):
        if l['next_section']!=r['section']:continue
        b=r['points']
        assert np.linalg.norm(np.array(a[-1])-b[0])<.1
        results[f'{i}/{j}']=sweep(a[-8:]+b[1:8],4,10)
values=np.array([v for v in results.values() if v])
print('samples, min joint, max yaw, max envelope, bridge range',sum(values[:,0]),min(values[:,1]),max(values[:,2]),max(values[:,3]),min(values[:,4]),max(values[:,5]))
print(sorted(results.items(),key=lambda r:r[1][1])[:3])
(s/'sweep.json').write_text(json.dumps(results,indent=2))
assert min(values[:,1])>5
(s/'west20.json').write_text(json.dumps(rows))
