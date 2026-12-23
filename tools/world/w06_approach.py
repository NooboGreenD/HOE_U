from w06_pass import *
a,b,c=route()
p=dense(np.vstack([a[A:-1],b[:-1],c[:len(c)-len(r2)+B+1]]),3)
g=ground(p[:,:2])
s=lengths(p)
sup={}
for k,(q,y,m) in read('../ET40/supports.json').items():
    if not k.startswith('Trestle_') or not 279<=int(k[8:])<=296:continue
    j=int(k[8:])<=286
    t=np.linalg.norm(local(q)[:2]-(r1[A] if j else r2[B])[:2])
    if not j:t=s[-1]-t
    at=lambda t:np.array([np.interp(t,s,v)for v in p.T])
    d=at(t+1)-at(t-1)
    sup[k]=[xyz(at(t)).tolist(),math.degrees(math.atan2(-d[1],d[0]))]
# Sweep through the open pass. Original court exits at x=-38.5.
q=station[:2]+h*38.5-v*68
road=np.array([q+v*1.1,q-v*12,[-130,515],[-128,495],[-99,481],[-51,474],[-13,453],[0,430],[0,414],[0,395],[1,371],[-1,340],[1,307],[0,287]])
fn=CubicSpline(lengths(road),road)
t=np.linspace(0,lengths(road)[-1],166);rp=fn(t)
z=ground(rp)+.12
start=station[2]+.71
u=lengths(road)[8]
z=np.maximum(z,CubicHermiteSpline([0,u,u+200],[start,z[np.argmin(abs(t-u))],-46],[0,-.035,-.03])(t))
print('RAMP',q,z[0],max(abs(np.gradient(z,t))),min(np.linalg.norm(rp[:,:2],axis=1)))
wall=[]
for deg in [-8,0,9,17,28,37,48,55,66,74,81,88.25,91.75,99,109,117,129,138,146,153,163,173,180]:
    x,y=wallpoint(deg);wall.append(xyz([x,y,max(-44.,float(ground([[x,y]])[0]))]).tolist())
guild=[-31,340];print('GUILD',ground([[x,y]for x in [-52,-31,-10]for y in [320,340,360]]))
lane=np.array([[-31,319],[-31,309],[-25,299],[-13,293],[0,287]])
r=dense(lane,6)
plan=dict(wall=wall,road=xyz(np.c_[rp,z]).tolist(),lane=xyz(np.c_[r,ground(r)+.14]).tolist(),supports=sup,
    rail=np.c_[xyz(p),g*100,s].tolist(),station=xyz(station).tolist(),angle=yaw)
(D/'approach.json').write_text(json.dumps(plan))
