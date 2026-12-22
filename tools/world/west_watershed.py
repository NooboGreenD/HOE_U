"""Regional relief, river surfaces and PCG samples. Run after west_survey and survey_west.
All coordinates and masks use cm in the existing Province_West landscape.
"""
from west_survey import root, shape, o, west, w, np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, map_coordinates
from collections import defaultdict
import json

t=json.loads((root/'lines.json').read_text())
cm=t['cm']
rivers=t['rivers']
actors=json.loads((root/'bounds.json').read_text())
origin=json.loads((root/'rivers.json').read_text())
zone=np.fromfile(root/'zone.bin','u1').reshape(west.Y_MAX-west.Y_MIN,west.X_MAX-west.X_MIN)
grid=np.full(shape,np.nan,'f4')
x,y=((np.fromfile(root/'xy.bin','<i4').reshape(-1,2)-o)/800).astype(int).T
grid[y,x]=np.fromfile(root/'z.bin','<f4')
coarse=grid[::6,::6]
assert np.isfinite(coarse).all()
def ground(p,fine=True):
    uv=(np.asarray(p)-o)/800
    axes=np.moveaxis(uv[...,::-1],-1,0)
    if fine:return map_coordinates(grid,axes,order=1,mode='nearest')
    return map_coordinates(coarse,axes/6,order=1,mode='nearest')

def world(px,py):return (np.array([px,py])-west.ANCHOR)*cm
def region(p):
    u,v=np.rint(p/cm+west.ANCHOR-[west.X_MIN,west.Y_MIN]).astype(int).T
    return np.array([0,5,6,4,3,2,1])[zone[v.clip(0,len(zone)-1),u.clip(0,zone.shape[1]-1)]]

def trace(lines):
    return cKDTree(np.concatenate([np.array(w.spline([q[:2] for q in r],800)) for r in lines if len(r)>1]))
rail=trace(t['rails'])
road=trace(t['roads'])
water=trace(rivers+[list(map(lambda q:world(*q),west.LAKE+west.LAKE[:1]))])
places=cKDTree([[(a[2]+a[5])/2,(a[3]+a[6])/2] for a in actors if a[1] in
    ('HoeStationHub','HoeHarvestPoint','TargetPoint','HoeAirMast','StaticMeshActor','HoeEmberPillar','HoeSynodShrine','HoeCraftingBench','HoeTavernCounter')
    and max(a[5]-a[2],a[6]-a[3])<75000 and not a[0].startswith(('West_River','Lake_','Sea','Trestle_'))])
def clearance(p):
    return np.minimum.reduce([rail.query(p)[0]-3800,road.query(p)[0]-1600,places.query(p)[0]-4400])

def smooth(a,b,x):
    v=np.clip((x-a)/(b-a),0,1)
    return v*v*(3-2*v)
def mix(a,b,x):
    return np.asarray(a)+(np.asarray(b)-a)*np.asarray(x)[...,None]
def unit(p):
    return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),.0001)
def field(n,s):
    v=gaussian_filter1d(rng.normal(size=n),s)
    return np.clip(v/max(v.std(),.01),-2,2)/2

rng=np.random.default_rng(591472)
rows=[]
spots=defaultdict(list)
pcg=defaultdict(list)
class Surface:
    def __init__(self):
        self.buffers=[]
        self.tri=[]
        self.n=0
    def add(self,p,rgb,up=False,uv=None):
        h,b=p.shape[:2]
        dy,dx=np.gradient(p,axis=(0,1))
        n=unit(np.cross(dx,dy))
        a=np.arange(h*b).reshape(h,b)[:-1,:-1].ravel()
        if np.median(n[...,2])<0:
            n=-n
            ix=[0,b,b+1,b+1,1,0]
        else:ix=[0,1,b+1,b+1,b,0]
        if up:n[:]=[0,0,1]
        if uv is None:uv=p[...,:2]/100000
        buf=np.concatenate([p,n,(np.clip(rgb,0,255)/255)**2.2,uv],axis=-1).reshape(-1,11)
        assert np.isfinite(buf).all()
        self.buffers.append(buf)
        self.tri.append((a[:,None]+self.n+ix).reshape(-1,3))
        self.n+=b*h
    def write(self,name,kind,center=None):
        if not self.n:return
        buf=np.concatenate(self.buffers)
        tri=np.concatenate(self.tri)
        if center is None:center=[*np.round(np.mean(buf[:,:2],axis=0),-2),0]
        buf[:,:3]-=center
        assert np.max(np.abs(buf[:,:3]))<4e6
        (root/(name+'.mesh')).write_bytes(buf.astype('<f4').tobytes()+tri.astype('<i4').tobytes())
        rows.append(dict(name=name,kind=kind,center=list(center),vertices=len(buf),triangles=len(tri)))

# Blended banks follow the channel footprint. Lower shelves can dip below the water.
banks={k:Surface() for k in range(1,7)}
habitat={1:[77,84,86],2:[110,108,98],3:[115,96,76],4:[136,123,88],5:[113,86,67],6:[135,94,71]}
province=[5]*37+[6]*4+[4]*13+[3]*6+[2]*16+[1]*16
def river(i,line):
    k=province[i]
    r=np.array(line)
    length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r[:,:2],axis=0),axis=1))]
    # Keep the knots of each original spline, including the junctions.
    even=np.linspace(0,length[-1],int(length[-1]/690)+2)
    dist=np.sort(np.r_[length,even[cKDTree(length[:,None]).query(even[:,None])[0]>230]])
    p=np.column_stack([np.interp(dist,length,q) for q in r.T])
    n=len(p)
    tangent=unit(gaussian_filter1d(np.gradient(p[:,:2],axis=0),1.2,axis=0))
    normal=np.stack([-tangent[:,1],tangent[:,0]],axis=-1)
    protected=clearance(p[:,:2])
    s=np.linspace(-2600,2600,53)
    xy=p[:,None,:2]+normal[:,None,:]*s[None,:,None]
    ground_z=ground(xy)
    level=p[:,2]
    dz=ground_z-level[:,None]
    assert np.isfinite(dz).all()
    # Find the first bank in both directions. Keep a margin under the Landscape.
    sides=[]
    for side in (-1,1):
        a=dz[:,26::side]
        idx=np.argmax(a>5,axis=1)
        idx[idx==0]=19
        j=np.arange(n)
        d=np.clip((5-a[j,idx-1])/np.maximum(1,a[j,idx]-a[j,idx-1]),0,1)
        edge=np.clip((idx-1+d)*100,650,2100)
        sides.append(edge)
        # Discontinuous gravel bars. Profiles start underwater and bury the outer edge.
        gate=(field(n,7)+.48*field(n,1.8))*.78+.35
        gate*=smooth(0,3600,protected)*smooth(5,160,level-w.SEA)
        gate*=smooth(800,4500,np.minimum(dist,length[-1]-dist))
        gate=np.minimum(gate,1)
        idxs=np.where(gate>.065)[0]
        for group in np.split(idxs,np.flatnonzero(np.diff(idxs)>1)+1):
            if len(group)<4:continue
            u=np.arange(group[0]-1,min(n,group[-1]+2))
            amp=np.maximum(0,gate[u])
            amp[[0,-1]]=0
            bend=amp*(380+175*field(len(u),1.5))
            dx=edge[u,None]+np.array([-143,-56,30,125,325,590])[None,:]-bend[:,None]*[1.1,1,.82,.39,.2,0]
            xy=p[u,None,:2]+side*normal[u,None,:]*dx[...,None]
            h=ground(xy)
            if not np.isfinite(h).all():continue
            zz=level[u,None]+np.array([-140,-14,8,35,72,80])+amp[:,None]*[0,9,38,64,69,32]
            zz+=rng.normal(0,9,zz.shape)
            zz[:,3:]=np.maximum(zz[:,3:],np.minimum(level[u,None]+300,h[:,3:]+23))
            zz[:,-1]=np.minimum(zz[:,-1]-125,h[:,-1]-100)
            zz[[0,-1]]=np.minimum(zz[[0,-1]],h[[0,-1]])-145
            color=mix([77,82,73],habitat[k],np.array([.04,.28,.84,1,1,.79]))[None,:,:]
            color=color*(1+.14*rng.normal(size=zz.shape))[...,None]
            # Keep the submerged edge, beach, crest and buried skirt in the longest reach.
            pick=[0,2,3,5] if k==5 else slice(None)
            banks[k].add(np.dstack((xy,zz))[:,pick],color[:,pick])
        # The original runtime planting mask excludes riverbeds to 23 m.
        # New plants stay within that corridor.
        for plant,rate,off,scale,low,high in [('Reeds',.72,22,82,-48,32),('Rushes',.64,168,112,10,170),
                                             ('Shrubs',.39,424,142,54,390),('Grove',.23,693,112,130,600)]:
            dx=edge+off+rng.normal(0,scale,n)
            along=rng.uniform(-162,162,n)
            pt=p[:,:2]+side*normal*dx[:,None]+tangent*along[:,None]
            h=ground(pt)
            steep=np.abs(ground(pt+normal*89)-ground(pt-normal*89))/178
            ok=(protected>2600)&(dx<2220)&(h-level>=low)&(h-level<=high)&(level>w.SEA+12)&(steep<.72)
            ok&=(gate<.1)&(rng.random(n)<rate*(.68+field(n,4)*.68))
            pcg[k,plant].append(np.column_stack([pt[ok],h[ok]]))
    # Opaque flow shading follows depth, independent of the widths of the gravel bars.
    q=np.array([-1,-.84,-.64,-.33,0,.33,.64,.84,1])
    half=np.maximum(1900,np.stack(sides,axis=-1)+155)
    offset=np.where(q[None,:]<0,half[:,0,None],half[:,1,None])*q
    xy=p[:,None,:2]+normal[:,None,:]*offset[...,None]
    depth=level[:,None]-ground(xy)
    edge=np.clip(1-depth/290,0,1)
    turb=field(n,6)*.16+field(n,1.7)*.09
    deep=mix([36,66,79],[53,86,86],.5+turb)
    rgb=mix(deep[:,None,:],[111,143,130],edge**1.25)
    rgb*=1+.105*field(n,2)[:,None,None]
    fall=np.sign(np.gradient(gaussian_filter1d(level,3)))
    down=(np.cumsum(np.diff(dist,prepend=0)*fall)/7500)[:,None]+np.zeros_like(offset)
    uv=np.stack([offset/2400,down],axis=2)
    # Match the existing sea and lake at the outlets.
    fade=np.minimum(smooth(0,112,level-w.SEA),smooth(0,4900,np.minimum(dist,length[-1]-dist)))
    rgb=mix([51,61,68],rgb,fade[:,None])
    v=Surface()
    v.add(np.dstack([xy,np.broadcast_to(level[:,None],offset.shape)]),rgb,True,uv)
    name=f'West_River_{i:02d}'
    assert np.allclose(origin[name][2:],r[len(r)//2])
    v.write(name,'Flow',origin[name][2:])
    if i==0:print('FIRST RIVER',n,np.percentile(dz[:,26],[0,10,90,100]))

def water_pass():
    for i,r in enumerate(rivers):river(i,r)
    for k,b in banks.items():b.write('W%02d_Shoals'%k,'Shoals')
    for (k,key),groups in sorted(pcg.items()):
        g=np.concatenate(groups)
        if not len(g):continue
        # Keep distinct locations at confluences.
        idx=np.unique(np.rint(g[:,:2]/187).astype('i4'),axis=0,return_index=True)[1]
        g=g[idx]
        g.astype('<f4').tofile(root/('W%02d_'%k+key+'.pcg'))
        spots['W%02d'%k].append(dict(layer=key,n=len(g),lo=g.min(0).tolist(),hi=g.max(0).tolist()))
    (root/'banks.json').write_text(json.dumps(spots,indent=2))
    print({k:sum(r['n'] for r in a) for k,a in spots.items()})
    (root/'water.json').write_text(json.dumps(rows,indent=2))
    print('HYDROLOGY',len(rows),sum(r['triangles'] for r in rows))

if __name__=='__main__': water_pass()
