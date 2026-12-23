"""Plant in local groups with increasing distance from the active waterline.
Read the post-sculpt survey. Do not scatter on boarding areas or the mast trail.
"""
from w05_basin import *
grid[gy,gx]=np.fromfile(D/'basin.after','<f4')
rng=np.random.default_rng(54051)
out={}
def write(k,p):
    assert np.isfinite(p).all()
    xy=p[:,:2]
    ok=(region(xy)==5)&(rail.query(xy)[0]>2050)
    p=p[ok]
    out[k]=dict(count=len(p),lo=p[:,:3].min(0).tolist(),hi=p[:,:3].max(0).tolist())
    p.astype('<f4').tofile(D/(k+'.bank'))
def spray(k,source,groups,n,spread,slope,drop):
    pts=np.fromfile(root/('W05_Flood_'+source+'.pcg'),'<f4').reshape(-1,3)
    head=pts[rng.choice(len(pts),min(len(pts),groups),replace=False)]
    head=np.repeat(head,rng.integers(2,n+1,len(head)),axis=0)
    q=head[:,:2]+rng.normal(size=(len(head),2))*spread
    z=ground_tri(q)
    ok=np.isfinite(z)&(abs(z-head[:,2])<slope)&(clearance(q)>0)
    q=q[ok]
    p=np.c_[q,z[ok]-drop,rng.uniform(-179,179,len(q))]
    write(k,p)
spray('Slipstone','Reeds',810,13,142,38,5)
spray('AlderEdge','Grove',770,6,327,76,11)
spray('SeedBed','Shrubs',1300,9,147,29,5)
spray('ReedTongue','Rushes',630,13,111,19,4)
spray('Deadfall','Grove',170,3,226,24,8)
routes=json.loads((D/'travel.json').read_text())['routes']
edges=[]
for group,ways in routes.items():
    for path in ways:
        rows=np.array(path['rows'])
        for i in range(5,len(rows)-5):
            if rng.random()>.66:continue
            for j in [0,-1]:
                a=rows[i,j]
                d=a-rows[i,5]
                if abs(a[0]-1985)<1910 and abs(a[1])<27000:continue
                for _ in range(rng.integers(1,5)):
                    p=a+d*rng.uniform(.09,.79)+rng.normal(size=3)*[12,12,0]
                    edges.append([p[0],p[1],a[2]-6,rng.uniform(0,359)])
write('TracksideVerge',np.array(edges))
(D/'bank20.json').write_text(json.dumps(out))
print({k:v['count'] for k,v in out.items()})
