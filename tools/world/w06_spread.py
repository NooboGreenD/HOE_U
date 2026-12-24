"""Only the outside approach moves. Quintic transitions end before the original splice and the balloon loop."""
from w06_pass import *
old=read('west20_pass.json')
def track():
    a,b,c=[local(old[i]['points'])for i in [13,14,15]]
    i=len(upstream()[0])-1
    assert np.allclose(a[A+i,:2],center-225*h+12.1*v)
    path=a[A:].copy()
    s=lengths(path)
    def ramp(x):
        x=np.clip(x,0,1)
        return x**3*(10-15*x+6*x*x)
    w=10*ramp((s-125)/411)*ramp((s[i]+910-s)/386)
    n=left(unit(np.gradient(path[:,:2],axis=0)))
    path[:,:2]+=n*w[:,None]
    path[:,2]+=.45*ramp(s/220)*ramp((650-s)/325)
    a[A:]=path
    assert np.allclose(a[-1],b[0])
    line=np.vstack([a[A:-1],b[:-1],c[:len(c)-len(r2)+B+1]])
    return a,line
def stats(line):
    p=dense(line,10);d=unit(np.gradient(p[:,:2],axis=0))
    ds=np.linalg.norm(np.gradient(p[:,:2],axis=0),axis=1)
    rad=ds/np.maximum(1e-10,np.linalg.norm(np.gradient(d,axis=0),axis=1))
    grade=abs(np.gradient(p[:,2])/ds)
    deck=np.max([ground(p[:,:2]+left(d)*w)for w in (-10,0,10)],axis=0)
    print('radius grade clearance',min(rad),max(grade),min(p[:,2]-deck),p[np.argmin(p[:,2]-deck)])
    print('distance',min(np.linalg.norm(p[:len(p)//2,:2]-dock,axis=1)))
    assert min(rad)>158 and max(grade)<.0182 and min(p[:,2]-deck)>-.2
if __name__=='__main__':
    a,line=track();stats(line)
    new=read('west20_pass.json')
    new[13]['points'][A:]=xyz(a[A:]).tolist()
    (D/'spread.json').write_text(json.dumps(new))
    p=dense(line,3)
    plan=read('approach.json')
    plan['rail']=np.c_[xyz(p),ground(p[:,:2])*100,lengths(p)].tolist()
    (D/'wide.json').write_text(json.dumps(plan))
