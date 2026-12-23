"""Reconcile W06's earlier gravel banks with the low-water survey, and sample the top visible face."""
from w06_margins import *
from west_watershed import cKDTree
def mesh(row):
    raw=(root/(row['name']+'.mesh')).read_bytes()
    v=np.frombuffer(raw,'<f4',count=11*row['vertices']).reshape(-1,11).astype(float)
    v[:,:3]+=row['center']
    f=np.frombuffer(raw,'<i4',offset=44*row['vertices']).reshape(-1,3)
    return v,f
def reconcile():
    beds=json.loads((folder/'banks.json').read_text())
    old=next(r for r in json.loads((root/'water.json').read_text())if r['name']=='W06_Shoals')
    v,f=mesh(old)
    # The earlier W06 mesh uses six columns per cross-section.
    assert len(v)%6==0
    near=np.vstack([mesh(b)[0][:,:2] for b in beds])
    tree=cKDTree(near)
    p=v[:,:2]
    reach=tree.query(p)[0].reshape(-1,6).min(axis=1)
    amount=(1-smooth(112,627,reach)).repeat(6)
    amount*=smooth(4700,6400,rail.query(p)[0])*smooth(1550,2700,road.query(p)[0])
    h=floor(p)
    assert np.isfinite(h).all()
    v[:,2]-=amount*np.maximum(0,v[:,2]-h+76)
    # Replace the stretched relief lookup with metre-scale UVs and a shaded wet edge.
    light=np.clip(v[:,6:9].mean(1)**.46/.375,.42,1.43)
    v[:,6:9]=(light[:,None]*np.tile([[37,42,38],[55,51,48],[80,68,59],[94,82,70],[91,89,65],[85,78,56]],(len(v)//6,1))/255)**2.2
    v[:,9:11]=(p-old['center'][:2])/362
    v[:,:3]-=old['center']
    s=Surface();s.n=len(v);s.buffers=[v];s.tri=[f]
    s.write('W06_RecedingWater','Silt',old['center'])
    (folder/'oldbank.json').write_text(json.dumps(rows[-1]))
    print('W06_SHELVES',len(v),int((amount>.5).sum()))
    # Exact visible surface by barycentric intersection, including sloping bars.
    for i in [37,38]:
        tri=[]
        for r in [rows[-1]]+[b for b in beds if str(i) in b['name']]:
            verts,idx=mesh(r);tri.append(verts[idx,:3])
        faces=np.vstack(tri);lookup=cKDTree(faces[:,:,:2].mean(1))
        def top(pt):
            _,idx=lookup.query(pt,k=32)
            A,B,C=np.moveaxis(faces[idx],2,0)
            D=pt[:,None,:]-A[:,:,:2];B=B-A;C=C-A
            def det(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
            div=det(B,C);div[np.abs(div)<1.e-6]=np.nan
            u=det(D,C)/div;t=det(B,D)/div
            mask=(u>=0)&(t>=0)&(u+t<=1)
            return np.maximum(floor(pt),np.max(np.where(mask,A[:,:,2]+u*B[:,:,2]+t*C[:,:,2],-1e5),axis=1))
        path=np.array(rivers[i])
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1))]
        for hand in [-1,1]:
            for k,reach,size in [('Tussock',(1380,2570),120),('Gravel',(1140,1990),185),('Blackthorn',(1680,2590),535)]:
                a=np.arange(3700,arc[-1]-3700,size,dtype=float);a+=rng.uniform(-42,42,len(a))
                p=np.column_stack([np.interp(a,arc,v)for v in path.T])
                d=unit(gaussian_filter1d(np.gradient(p[:,:2],axis=0),4,axis=0))
                n=np.c_[-d[:,1],d[:,0]]*hand
                b=p[:,:2]+n*rng.uniform(*reach,len(p))[:,None]
                # Irregular clumps, dense in village stretches, occasional open banks.
                vmark=np.array(sites['marsh' if i==37 else 'eastbank'][:2])
                local=np.linalg.norm(b-vmark,axis=1)<21600
                ok=(region(b)==6)&(p[:,2]>-4470)&(rail.query(b)[0]>5200)&(road.query(b)[0]>1980)
                ok&=(tree.query(b)[0]<1010)&~deck(b,i)
                ok&=(field(len(b),5)+rng.normal(0,.35,len(b))>np.where(local,-.84,.16))
                b=b[ok];p=p[ok];d=d[ok]
                z=top(b)
                good=(z>p[:,2]+(37 if k=='Blackthorn' else -5))&(z-p[:,2]<271)
                good&=abs(floor(b+d*40)-floor(b-d*40))<61
                xyz=np.c_[b,z-(19 if k=='Blackthorn' else 7),np.degrees(np.arctan2(d[:,1],d[:,0]))]
                pts[k].append(xyz[good])
    spec={}
    for k,data in pts.items():
        a=np.vstack(data)
        assert np.isfinite(a).all()
        a.astype('<f4').tofile(folder/(k+'.under'))
        spec[k]=dict(count=len(a),lo=a[:,:3].min(0).tolist(),hi=a[:,:3].max(0).tolist())
    print('W06_UNDER',[(k,v['count'])for k,v in spec.items()])
    (folder/'under.json').write_text(json.dumps(spec))
if __name__=='__main__':reconcile()
