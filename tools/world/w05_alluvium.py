"""Uneven low gravel shelves along the fresh cuts, based on the saved triangular collision grid."""
from w05_basin import *
grid[gy,gx]=np.fromfile(D/'basin.after','<f4')
cs=json.loads((D/'drainage.json').read_text())['channels']
groups=defaultdict(Surface)
def tri(a):
    return ground_tri(a.reshape(-1,2)).reshape(a.shape[:-1])
def margins(i,p,new):
    a=lengths(p)
    s=np.linspace(0,a[-1],int(a[-1]/(232 if new else 430))+2)
    q=np.column_stack([np.interp(s,a,k) for k in p.T])
    direction=unit(gaussian_filter1d(np.gradient(q[:,:2],axis=0),1.25,axis=0))
    n=np.c_[-direction[:,1],direction[:,0]]
    land=groups[i//5]
    for sign in (-1,1):
        m=n*sign
        step=np.arange(0,5120,100)
        z=tri(q[:,None,:2]+step[None,:,None]*m[:,None])-q[:,None,2]
        first=np.argmax(z>5,axis=1)
        ii=np.arange(len(first))
        edge=100*(first-1+np.clip((5-z[ii,first-1])/np.maximum(1,z[ii,first]-z[ii,first-1]),0,1))
        v=field(len(s),4)+field(len(s),1.1)*.52
        outer=q[:,:2]+m*edge[:,None]
        ok=(edge>375)&(edge<4650)&(clearance(outer)>540)&(q[:,2]>w.SEA+27)&(region(outer)==5)
        ok&=(v>(-.56 if new else .26))
        selected=np.flatnonzero(ok)
        for block in np.split(selected,np.flatnonzero(np.diff(selected)>1)+1):
            if len(block)<6:continue
            u=block
            f=np.linspace(0,np.pi,len(u))
            mag=np.clip(np.sin(f)*3,0,1)*np.clip(.77+v[u]*.49,.18,1.42)
            strip=np.minimum(edge[u]*.39,275+field(len(u),1.3)*105)*mag
            dx=edge[u,None]+np.array([-138,-83,-16,73,262,510])[None,:]-strip[:,None]*[1.23,1,.76,.35,.08,0]
            xy=q[u,None,:2]+dx[...,None]*m[u,None]
            h=tri(xy)
            if not np.isfinite(h).all():continue
            wl=q[u,None,2]
            zz=wl+[-110,-8,12,34,54,69]+mag[:,None]*[0,2,12,24,17,0]
            zz+=rng.normal(0,6,zz.shape)
            zz[:,3:]=np.maximum(zz[:,3:],h[:,3:]+[8,12,-90])
            zz[:,0]=np.minimum(zz[:,0],h[:,0]-36)
            zz[:,-1]=h[:,-1]-108
            zz[[0,-1]]=h[[0,-1]]-114
            color=mix([64,63,54],[141,119,91],np.array([.05,.14,.53,.98,.79,.43]))
            color=color[None,:,:]*(1+rng.normal(0,.122,zz.shape))[...,None]
            land.add(np.dstack((xy,zz)),color,uv=(xy-xy[0:1,0:1])/419)
for i,r in enumerate(rr):margins(i,r,False)
for c in cs:margins(c['parent'],np.array(c['line']),True)
for i,v in groups.items():v.write('W05_Alluvium_%02d'%i,'Silt')
print('W05_SILT',len(rows),sum(r['triangles'] for r in rows))
(D/'silt.json').write_text(json.dumps(rows))
