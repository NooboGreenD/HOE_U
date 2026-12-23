"""Station display uses the actual first PIE stop and its approach. No game actors."""
from pathlib import Path
import math,json
import numpy as np
from scipy.interpolate import CubicHermiteSpline
s=Path(__file__).resolve().parents[2]/'HOE/Saved/ET40'
lines=json.loads((s/'west20.json').read_text())
units=json.loads((s/'parked20.json').read_text())
assert len(units)==20 and units[-1][0].endswith('HL01')
rows=[units[-1],units[-2],*units[:-2]]
out=[]
def emit(mesh,p,yaw,sx=1.):
    out.append([mesh,list(p),yaw,sx])
for i,(name,p,(_,yaw,_)) in enumerate(rows):
    emit(name,p,yaw)
    emit('SM_ET20_'+('Engine' if i==0 else 'Tender' if i==1 else 'Bogie')+'Preview',p,yaw)
    if i:
        def seam(row,d):
            y=math.radians(row[2][1])
            return np.array(row[1])+[d*math.cos(y),d*math.sin(y),108]
        a,b=seam(rows[i-1],-2290),seam(rows[i],2290)
        emit('SM_ET20_Gangway',(a+b)*.5,math.degrees(math.atan2(*(a-b)[1::-1])),(np.linalg.norm(a-b)+96)/100)
def axis(line):
    p=np.asarray(line['points'])
    curve=CubicHermiteSpline(np.arange(len(p)),p,np.gradient(p,axis=0))
    return curve(np.linspace(0,len(p)-1,(len(p)-1)*40+1))
points=np.r_[axis(next(x for x in lines if x['next_section']==0 and x['section']==11))[:-1],axis(lines[0])]
d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
t=[d[np.argmin(np.linalg.norm(points-p,axis=1))] for _,p,_ in rows]
assert np.max(np.abs(np.diff(t)+5280))<130
ds=np.arange(t[-1]-7530,t[0]+9800,1320.)
pp=np.stack([np.interp(ds,d,col) for col in points.T],1)
for a,b in zip(pp,pp[1:]):
    emit('SM_ET20_RailPreview',(a+b)*.5,math.degrees(math.atan2(*(b-a)[1::-1])),np.linalg.norm(b-a)/1320.)
assert np.isfinite(np.array([o[1] for o in out])).all()
(s/'preview.json').write_text(json.dumps(out))
print(len(out),'editor only meshes')
