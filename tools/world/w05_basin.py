"""W05 only. Work on the actual 8 m heightfield. All numbers are UE centimetres.
Run 'survey', then survey_w05_basin in UE, then run with no arguments.
"""
import sys
from west_watershed import *
D=root.parent/'W05Detail'
rr=[np.array(p) for p in rivers[:37]]
def survey_area():
    cells=set()
    def stamp(x,y,r):
        x,y=round(x/800),round(y/800)
        cells.update((x+i,y+j) for i in range(-r,r+1) for j in range(-r,r+1))
    for r in rr:
        for x,y,z in r:stamp(x,y,10)
        for x,y,z in (r[0],r[-1]):stamp(x,y,35)
    for i,j in [(28,29),(29,30),(34,35),(18,17),(4,5)]:
        for x,y,z in np.linspace(rr[i][-1 if i==34 else 0],rr[j][0],18):stamp(x,y,40)
    for x,y,z in rr[34][-1:]:stamp(x,y,170)
    (np.array(sorted(cells),'i4')*800).tofile(D/'basin.xy')
if 'survey' in sys.argv:
    survey_area()
    sys.exit(0)
samples=np.fromfile(D/'basin.xy','<i4').reshape(-1,2)
gx,gy=((samples-o)/800).astype(int).T
oldZ=np.fromfile(D/'basin.z','<f4')
grid[gy,gx]=oldZ
def lengths(line):
    return np.r_[0,np.cumsum(np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1))]
def along(line,step=410):
    s=lengths(line)
    x=np.arange(0,s[-1],step)
    x=np.sort(np.r_[s,x[cKDTree(s[:,None]).query(x[:,None])[0]>105]])
    return np.array([np.interp(x,s,q) for q in line.T]).T
def ground_tri(p):
    # Landscape uses the lower left to upper right diagonal of each quad.
    uv=(p-o)/800
    x,y=np.floor(uv).astype(int).T
    a,b=(uv-np.floor(uv)).T
    return ((1-np.maximum(a,b))*grid[y,x]+np.minimum(a,b)*grid[y+1,x+1]
          +np.maximum(0,a-b)*grid[y,x+1]+np.maximum(0,b-a)*grid[y+1,x])

# New spring runs, overflow lake, cutoff channels and coastal fans.
# Radius is the wetted half width. Preserve existing road and rail surfaces.
def curve(keys,step=280):
    return along(np.asarray(w.spline(keys,step)),step*1.3)
def plan():
    channels=[]
    def add(i,kind,q):
        assert np.isfinite(ground(q[:,:2])).all(),i
        assert np.all(np.diff(q[:,2])<=.001),(i,kind)
        assert np.all(rail.query(q[:,:2])[0]>q[:,3]+3650),(i,kind)
        channels.append(dict(parent=i,kind=kind,line=q.tolist()))
    sources=[0,4,5,7,8,9,10,11,12,15,16,18,19,20,21,24,26,27,30,31,32,33,34,35,36]
    for i in sources:
        r=rr[i] if i not in (0,5,16,36) else rr[i][::-1]
        z=r[0,2]
        head=r[0,:2]
        d=unit(head-r[1,:2])
        candidates=[]
        for a in np.linspace(-1.48,1.48,21):
            v=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])@d
            side=np.array([-v[1],v[0]])
            l=rng.uniform(7600,17000)
            raw=[head+v*f*l+side*rng.uniform(-.11,.11)*l*np.sin(f*np.pi) for f in [0,.24,.47,.68,.85,1]]
            p=curve(raw)[:,:2]
            s=lengths(p)/lengths(p)[-1]
            h=ground(p)
            free=clearance(p)
            if np.min(rail.query(p)[0])<6350 or np.min(places.query(p)[0])<7100 or np.min(road.query(p)[0])<min(road.query(head)[0]-10,4500):continue
            if (region(p)!=5).any() or np.min(road.query(p[s>.47])[0])<3600:continue
            dz=h-z
            lift=max(120,min(830,dz[-1]-60))
            level=z+np.minimum.accumulate(np.minimum(s**.46*lift,np.maximum(81*s,np.maximum(0,dz-55)))[::-1])[::-1]
            level[:]=gaussian_filter1d(level,1.7)
            level-=level[0]
            level+=z
            rad=500+155*(1-s)+rng.uniform(750,1830)*np.exp(-((s-.924)/.095)**2)+650*np.exp(-s/.108)
            pen=np.mean(abs((h-level)[s>.3]-90))+.027*np.maximum(0,4700-free[-1])+abs(a)*23+np.max(h-level)*.24
            if np.max(h-level)<580:candidates.append((pen,np.c_[p,level,rad]))
        if candidates:
            q=min(candidates,key=lambda v:v[0])[1][::-1]
            add(i,'spring',q)
        else:print('Natural bowl',i)
    # A saddle feeds both headwater valleys above the southeastern coast.
    keys=[(613200,170000),(607600,169000),(601700,172700),(594500,172200),(588800,169300),(582600,171500),(576900,170600),tuple(rr[28][0,:2])]
    for i,control in [(28,keys),(29,[keys[0],(618100,171600),(620500,175100),(625900,175600),(630100,179200),(639300,178200),(644700,180900),(651000,179500),tuple(rr[29][0,:2])])]:
        p=curve(control)[:,:2]
        s=lengths(p)/lengths(p)[-1]
        h=ground(p)
        start=-1690
        z=rr[i][0,2]
        upper=np.maximum(z,np.minimum.accumulate(h-95))
        level=np.minimum(upper,start-(start-z)*s**1.05)
        level=np.minimum.accumulate(np.maximum(level,z+35*(1-s)))
        level=gaussian_filter1d(level,2)
        level[:]=np.interp(level,[level[-1],level[0]],[z,start])
        level[:]=np.minimum(level+130*(1-s)**6,start)
        level[s<.09]=start
        rad=730+field(len(s),4)*200+s*230+2460*np.exp(-((s-.013)/.096)**2)
        print('Twin',i,'level',level[::16].astype(int),'cut',np.max(h-level),'min',np.min(h[s<.93]-level[s<.93]),'road',np.min(road.query(p[s<.88])[0]))
        add(i,'overflow',np.c_[p,level,rad])
    r=rr[34]
    p=curve([tuple(r[-1,:2]),(-368700,818950),(-368650,820650),(-367300,821780),(-365700,821400)])[:,:2]
    s=lengths(p)/lengths(p)[-1]
    add(34,'sink',np.c_[p,r[-1,2]-s*3,1810+2010*np.sin(s*np.pi)+s*150])
    # Choose floodplains with low gradients, keeping away from crossings, stations and escarpments.
    for i,r in enumerate(rr):
        candidates=[]
        for j in range(8,len(r)-12,5):
            if r[j,2]<-4190 or abs(r[j,2]-r[j+9,2])<36:continue
            l=r[j:j+10]
            if l[0,2]<l[-1,2]:l=l[::-1]
            if (np.diff(l[:,2])>=0).any():continue
            s=np.linspace(0,1,len(l))
            tang=unit(np.gradient(l[:,:2],axis=0))
            normal=np.stack([-tang[:,1],tang[:,0]],-1)
            for sign in (-1,1):
                off=np.sin(s*np.pi)**.91*rng.uniform(3920,5620)*(1+.12*np.sin(s*3*np.pi+.25*i))
                p=l[:,:2]+normal*off[:,None]*sign
                h=ground(p)
                if not np.isfinite(h).all() or np.min(clearance(p))<4600 or np.max(h-l[:,2])>350 or (region(p)!=5).any():continue
                q=curve(p.tolist())[:,:2]
                dist=lengths(q)/lengths(q)[-1]
                level=np.interp(dist,lengths(l)/lengths(l)[-1],l[:,2])
                rad=720+350*(np.sin(dist*np.pi*2+i)**2)+360*(1-np.sin(dist*np.pi))
                if (clearance(q)<3900).any():continue
                quality=np.max(ground(q)-level)-off.max()*.021
                candidates.append((quality,np.c_[q,level,rad]))
        if candidates:add(i,'braid',min(candidates,key=lambda v:v[0])[1])
    return channels
def clearing(channels):
    mask=[]
    for rec in channels:
        p=np.asarray(rec['line'])
        a=lengths(p)
        for t in np.linspace(0,a[-1],int(a[-1]/4300)+2):
            x,y,z,r=[np.interp(t,a,col) for col in p.T]
            if water.query([x,y])[0]<1540 and r<1850:continue
            mask.append([x,y,max(r+900,2470)])
    return mask
if __name__=='__main__' and 'plan' in sys.argv:
    channels=plan()
    mask=clearing(channels)
    print('W05 PLAN',len(channels),len(mask))
    (D/'drainage.json').write_text(json.dumps(dict(channels=channels,mask=mask)))

def build():
    channels=json.loads((D/'drainage.json').read_text())['channels']
    # Share vertices across a whole watershed. Assign cells to their nearest reach only
    # after computing z, so boundaries do not create cracks or doubled water.
    lines=[]
    def record(i,p,rad,island):
        s=lengths(p)
        tang=unit(np.gradient(p[:,:2],axis=0))
        v=np.cumsum(np.sign(np.gradient(gaussian_filter1d(p[:,2],2)))*np.diff(s,prepend=0))
        lines.append(np.c_[p[:,:3],np.broadcast_to(rad,len(p)),tang,v,np.full(len(p),i),np.full(len(p),island)])
    for i,r in enumerate(rr):
        p=along(r,180)
        radius=1770+field(len(p),27)*195
        # Flat ends in the marine shelf continue under the sea surface.
        for view in (p,p[::-1]):
            if view[0,2]==w.SEA:
                d=lengths(view)
                view[:,2]-=6*(1-smooth(0,4800,d))
                radius[::1 if view is p else -1]+=580*(1-smooth(0,22000,d))
        record(i,p,radius,0)
    for c in channels:
        p=along(np.asarray(c['line']),135)
        record(c['parent'],p,p[:,3],1)
    stream=np.vstack(lines)
    tree=cKDTree(stream[:,:2])
    dist,j=tree.query(samples)
    h=stream[j,2]
    rad=stream[j,3]
    new=stream[j,8]>0
    # Recess new channels and cut low, asymmetrical, scalloped terraces along old banks.
    # Alter single measured vertices only. Leave roads, trestles and bridges intact.
    local=dist<rad+2250
    cl=np.zeros(len(j))
    cl[local]=clearance(samples[local])
    x,y=samples.T.astype(float)
    ripple=87*np.sin(x*.00121+y*.00047)+115*np.sin(y*.00092-x*.00029)
    radius=rad+ripple*np.where(new,.48,.9)
    depth=np.where(new,np.clip(.18*rad,158,345),257)
    dz=oldZ-h
    shore=dist-radius
    channel=h-depth+smooth(-radius*.55,815,shore)*(depth+98)
    feather=1-smooth(360,2160,shore)
    # Restrict the original, already vegetated corridors to eroded margins.
    terrace=np.maximum(.0,np.sin(x*.000132+y*.000113)*.8+np.cos(y*.00041-x*.00032)*.45)
    blend=np.where(new,1,np.clip(terrace,0,1)*.52*smooth(0,300,h-w.SEA))
    blend*=smooth(0,1490,cl)
    # Some original sources lie directly on the old road's river crossing.
    # The road already passes over the old bed. Feather into that bed from upstream.
    blend[new]=smooth(4200,5800,rail.query(samples[new])[0])*smooth(3600,5200,places.query(samples[new])[0])
    blend*=feather
    blend[~local]=0
    blend[(~new)&((dz>430)|(dz<45))]=0
    blend[(~new)&(region(samples)!=5)]=0
    # Never sculpt over the province seam.
    blend[(new)&(region(samples)!=5)]=0
    cut=np.maximum(0,(oldZ-channel)*blend)
    cut[(cut<8)|((~new)&(cut<53))]=0
    cuts=np.flatnonzero(cut>0)
    assert rail.query(samples[cuts])[0].min()>4200
    grid[gy,gx]=oldZ-cut
    print('CUT',len(cuts),'max',cut.max(),'protected rails',rail.query(samples[cuts])[0].min(),'road',road.query(samples[cuts])[0].min())
    # Spot check every 1.35 m down the new streamlines, including confluences.
    def check():
        worst=[]
        for c,p in zip(channels,lines[37:]):
            err=ground_tri(p[:,:2])-p[:,2]
            worst.append((round(float(err.max())),c['parent'],c['kind'],list(map(int,p[err.argmax(),:3]))))
        print('BED',sorted(worst,reverse=True)[:6])
        return max(worst)[0]
    bad=check()
    # Very narrow headwater channels on 8 m terrain need at least one fully wet quad.
    for p in lines[37:]:
        dry=ground_tri(p[:,:2])-p[:,2]>-39
        ix,iy=np.floor((p[dry,:2]-o)/800).astype(int).T
        for da,db in ((0,0),(1,0),(0,1),(1,1)):
            np.minimum.at(grid,(iy+db,ix+da),p[dry,2]-64)
    assert check()<-25
    cut=oldZ-grid[gy,gx]
    cuts=np.flatnonzero(cut>0)
    assert rail.query(samples[cuts])[0].min()>4200
    assert (region(samples[cuts])==5).all()
    # Group editing by ~4km proxy block, retaining only the changed samples.
    sculpts=np.c_[samples[cuts],grid[gy[cuts],gx[cuts]],oldZ[cuts]]
    centers=np.floor((samples[cuts]-o)/403200).astype(int)
    chunks=defaultdict(list)
    for (a,b),pt in zip(centers,sculpts):chunks[f'{a}_{b}'].append(pt.tolist())
    (D/'sculpt.json').write_text(json.dumps(chunks))
    # One common triangular surface, with a skirt of submerged triangles in the banks.
    # A one-cell ring around all wet vertices also fills the original abrupt river tips.
    delta=grid[gy,gx]-h
    wet=(delta<26)&(dist<np.maximum(2410,rad+900))
    wet[dist<585]=True
    cells=np.unique(np.concatenate([(gy[wet]+a)*shape[1]+gx[wet]+b for a in (-1,0) for b in (-1,0)]))
    flat=cells[:,None]+[0,1,shape[1]+1,shape[1]]
    keys,inv=np.unique(flat.ravel(),return_inverse=True)
    faces=inv.reshape(-1,4)
    xy=o+np.stack([keys%shape[1],keys//shape[1]],axis=1)*800
    # Inverse distance over nearby flow knots smooths the level between adjacent flows.
    d,near=tree.query(xy,k=5)
    ii=near[:,0]
    row=stream[ii]
    weight=1/(d*d+2000)
    z=(stream[near,2]*weight).sum(axis=1)/weight.sum(axis=1)
    g=grid.ravel()[keys]
    assert np.isfinite(g).all()
    shallow=np.clip(1-(z-g)/294,0,1)
    silt=.49+.24*np.sin(xy[:,0]/3000+xy[:,1]/4700)+.12*np.cos(xy[:,1]/957)
    rgb=mix(mix([32,65,68],[54,87,83],silt),[119,142,115],shallow**1.65)
    rgb=mix([51,61,68],rgb,smooth(0,135,z-w.SEA))
    side=(xy[:,1]-row[:,1])*row[:,4]-(xy[:,0]-row[:,0])*row[:,5]
    uv=np.c_[side/2400,row[:,6]/7500]
    xyz=np.c_[xy,z]
    buf=np.c_[xyz,np.tile([0,0,1],(len(z),1)),(rgb/255)**2.2,uv]
    own=tree.query(xy[faces].mean(axis=1))[1]
    ids=stream[own,7].astype(int)
    # Test the actual mesh height over the matching Landscape triangles.
    lookup=dict(zip(cells,faces.tolist()))
    cover=[]
    for p in lines:
        u=(p[:,:2]-o)/800
        x,y=np.floor(u).astype(int).T
        a,b=(u-np.floor(u)).T
        fi=np.array([lookup[k] for k in y*shape[1]+x])
        level=z[fi[:,0]]*(1-np.maximum(a,b))+z[fi[:,2]]*np.minimum(a,b)+z[fi[:,1]]*np.maximum(0,a-b)+z[fi[:,3]]*np.maximum(0,b-a)
        cover.extend((level-ground_tri(p[:,:2])).tolist())
    print('MESH_WATER',len(cover),min(cover),len(cells),'sculpt batches',len(chunks))
    assert min(cover)>20
    for i in range(37):
        name='W05_Drain_%02d'%i
        center=origin['West_River_%02d'%i][2:]
        quads=faces[ids==i]
        verts,tri=np.unique(quads[:,[0,1,2,2,3,0]].ravel(),return_inverse=True)
        mesh=Surface()
        mesh.buffers=[buf[verts]]
        mesh.n=len(verts)
        mesh.tri=[tri.reshape(-1,3)]
        mesh.write(name,'Flow',center)
    # Retain planted stretches, resample their actual new bank heights. Add clustered
    # wetland habitat around springs, alluvial islands and the two wet basins.
    plants=[]
    for layer,lo,hi,rate in [('Grove',105,330,.17),('Reeds',-66,44,2.4),('Rushes',6,151,1.52),('Shrubs',63,245,.56)]:
        pts=np.fromfile(root/('W05_'+layer+'.pcg'),'<f4').reshape(-1,3)
        p=stream[stream[:,8]>0]
        pick=rng.integers(0,len(p),int(len(p)*rate))
        p=p[pick]
        offset=p[:,3]*rng.choice([-1,1],len(p))*rng.uniform(.66,1.74,len(p))
        added=p[:,:2]+offset[:,None]*np.column_stack([-p[:,5],p[:,4]])
        added=added[(clearance(added)>0)&(region(added)==5)]
        allxy=np.vstack([pts[:,:2],added])
        zz=ground_tri(allxy)
        dd,idx=tree.query(allxy)
        dz=zz-stream[idx,2]
        ok=np.isfinite(zz)&(dz>lo)&(dz<hi)
        ok[:len(pts)]|=(np.abs(zz[:len(pts)]-pts[:,2])<20)&(dz[:len(pts)]>lo-45)
        xyz=np.c_[allxy,zz][ok]
        xyz.astype('<f4').tofile(root/('W05_Flood_'+layer+'.pcg'))
        plants.append(dict(layer=layer,n=len(xyz),lo=xyz.min(axis=0).tolist(),hi=xyz.max(axis=0).tolist()))
    data=dict(plants=plants,rows=rows,checked=len(cover),mindepth=min(cover),cuts=len(cuts))
    (D/'basin.json').write_text(json.dumps(data,indent=2))
    print('W05_HYDRO',len(rows),sum(a['n'] for a in plants))
if __name__=='__main__' and 'plan' not in sys.argv:build()
