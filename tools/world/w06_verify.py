"""Dry clearance check on saved, not proposed, sections of the harbour line."""
from w06_pass import *
from scipy.spatial import cKDTree
net=read('verified_wide.json')
before=read('west20_before.json')
for i,(l,r) in enumerate(zip(net,before)):
    for key in ('title','section','next_section'):assert l[key]==r[key]
    if i not in (13,14,15):assert l['points']==r['points']
a,b,c=[local(net[i]['points'])for i in [13,14,15]]
assert np.allclose(a[-1],b[0]) and np.allclose(b[-1],c[0])
p=dense(np.vstack([a[A-5:-1],b[:-1],c[:len(c)-len(r2)+B+6]]),40)
s=lengths(p)
def pos(t):return np.stack([np.interp(t,s,v)for v in p.T],-1)
def frame(t,span):
    f=pos(t+span);r=pos(t-span);x=unit(f-r)
    y=unit(np.cross([0,0,1],x))
    return (f+r)/2,x,y,np.cross(x,y)
t=np.arange(80,s[-1]-80,.4)
dot=lambda u,v:np.sum(u*v,axis=1)
rear=frame(t-26.4,18)
results={}
for span in [18,14.9]:
    front=frame(t+26.4,span)
    axis=unit(rear[1]+front[1])
    def extent(q):return 24.05*abs(dot(q[1],axis))+11.22*abs(dot(q[2],axis))+13.75*abs(dot(q[3],axis))
    gap=dot(front[0]-rear[0]+13.75*(front[3]-rear[3]),axis)-extent(rear)-extent(front)
    turn=np.degrees(np.arccos(np.clip(dot(front[1],rear[1]),-1,1)))
    results[span]=[len(t),min(gap),max(turn)]
    print(span,len(t),'min gap',min(gap),'max angle',max(turn))
    assert min(gap)>.05
# Distance from the platform to the opposite line, including the small Hermite sampling error.
station_gap=min(np.linalg.norm(p[:len(p)//2,:2]-dock,axis=1))
assert abs(station_gap-34.2)<.01
# Verify cross-tile seams and the open channel, including buried edges.
water=cKDTree(dense(local(read('../WestSurface/lines.json')['rivers'][38]),26)[:,:2])
seen={};near=1e6;count=0
for r in read('talus.json'):
    a=np.fromfile(D.parent/'WestSurface'/(r['name']+'.mesh'),'<f',r['vertices']*11).reshape(-1,11)
    q=local(a[:,:3]+r['center'])
    near=min(near,min(water.query(q[:,:2])[0]))
    for x,y,z in q:
        if (x,y) in seen:
            count+=1
            assert abs(seen[x,y]-z)<.012,(x,y,seen[x,y],z)
        seen[x,y]=z
print('shore',near,'seams',count,'spacing',station_gap)
assert near>43 and count>100
(D/'wide_clearance.json').write_text(json.dumps(dict(clearance=results,river=near,edges=count,spacing=station_gap)))
