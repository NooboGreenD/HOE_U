"""Height, vegetation and mineral facies plans for W06. World cm unless indicated."""
from plan_w06_fen import *
import sys,zlib
def read(n):return json.loads((src/(n+'.json')).read_text())
def write(n,d):(src/(n+'.json')).write_text(json.dumps(d,separators=(',',':')))
def png(n,c):
    def blk(t,p):return struct.pack('>I',len(p))+t+p+struct.pack('>I',zlib.crc32(t+p))
    f=np.clip(c,0,255).astype('u1')
    data=b''.join(b'\x00'+row.tobytes()for row in f)
    (src/(n+'.png')).write_bytes(b'\x89PNG\r\n\x1a\n'+blk(b'IHDR',struct.pack('>IIBBBBB',f.shape[1],f.shape[0],8,2,0,0,0))+blk(b'IDAT',zlib.compress(data))+blk(b'IEND',b''))
def ss(t):
    f=np.clip(t,0.,1.);return f*f*(3-2*f)
def valley(k,w):
    return g.union_all([g.LineString([v[:2]for v in p]).buffer(w) for p in routes[k] if len(p)>1 and any(-1500000<x<-310000 and 344000<y<1180000 for x,y,*_ in p)])
objects=read('downs_objects')
A,B=-1376000,425600
xx=np.arange(A,-320000,800);yy=np.arange(B,1072000,800)
X,Y=np.meshgrid(xx,yy)
h0=z0+dz*field[round((B-y0)/step):round((B-y0)/step)+len(yy),round((A-x0)/step):round((A-x0)/step)+len(xx)].astype(float)
rx,ry=(xx/routes['cm']).round().astype(int)+1463,(yy/routes['cm']).round().astype(int)+1442
on=(zone[ry[:,None],rx[None,:]]==2)&(h0>-4320)
def stamp(x,y,r):
    m=np.hypot(X-x,Y-y)
    return m<r
def index(x,y):return np.rint((x-A)/800).astype(int),np.rint((y-B)/800).astype(int)
def line(k,w):
    o=valley(k,w);g.prepare(o)
    return g.contains_xy(o,X,Y)
def fmap():
    rail=line('rails',11300)
    road=line('roads',2980);river=line('rivers',5400)
    safe=on&~rail&~stamp(-496877,995104,135000)
    rail|=stamp(-508000,932000,56600)
    boxes=[]
    for k,(p,c,e,n) in objects.items():
        if k.startswith(('W06_PCG','Nature')) or max(e[:2])>58500 or min(e[:2])<2:continue
        if n.startswith(('SM_W06_Scroll','SM_W06_Peat')):continue
        if c[1]<925000 or c[0]<-625000:boxes.append(g.box(c[0]-e[0]-1800,c[1]-e[1]-1800,c[0]+e[0]+1800,c[1]+e[1]+1800))
    for k,cl,x,y,z,u,v,*_ in json.loads((root/'bounds.json').read_text()):
        if -1370000<x<-320000 and 386000<y<1070000 and u-x<80000 and v-y<80000 and not k.startswith(('Landscape','PCG','Foliage','Water','InstancedFoliage')):
            boxes.append(g.box(x-2800,y-2800,u+2800,v+2800))
    for k,r in [('marsh',16000),('heath',10400),('weigh',18300),('eastbank',16600),('ford',32800),('synod',9800),('ruins',18000),('bluff',17600),('cove',48000)]:
        boxes.append(g.Point(*sites[k][:2]).buffer(r))
    boxes.append(g.box(-1370000,586000,-1290000,650000))
    areas=g.union_all(boxes);g.prepare(areas)
    works=g.contains_xy(areas,X,Y)
    pcg=np.zeros_like(on)
    for k,p in read('downs_pcgs').items():
        a=np.array(p);i,j=index(a[:,0],a[:,1]);pcg[j,i]=True
    path=src.parents[1]/'Content/HOE/World/West/PlantData/WestRanges.bin'
    with path.open('rb') as f:
        _,nv,nt,nr=np.fromfile(f,'i4',4)
        V=np.fromfile(f,'f4',nv*3).reshape(-1,3)
        T=np.fromfile(f,'i4',nt*3).reshape(-1,3)
        R=np.fromfile(f,'f4',nr*4).reshape(-1,4)
    V=V[T]
    C=V.mean(axis=1)
    sub=(C[:,0]>A-20000)&(C[:,0]<-300000)&(C[:,1]>400000)&(C[:,1]<1110000)
    polygons=g.polygons(V[sub,:,:2])
    ridge=np.zeros_like(on)
    for poly in polygons:
        x,y,u,v=poly.bounds
        i,j=index(np.array([x-800,u+800]),np.array([y-800,v+800]))
        sl=np.s_[max(j[0],0):max(0,j[1]+1),max(i[0],0):max(0,i[1]+1)]
        ridge[sl]|=g.intersects_xy(poly,X[sl],Y[sl])
    print('footprints',len(boxes),len(polygons),ridge.sum(),on.sum(),pcg.sum(),rail.sum())
    # Include the refreshed live route, independent of the original line export.
    sub=(R[:,0]>A-20000)&(R[:,0]<-300000)&(R[:,1]>400000)&(R[:,1]<1110000)
    for x,y,*_ in R[sub]:
        i,j=index(x,y)
        sl=np.s_[max(j-15,0):max(0,j+16),max(i-15,0):max(0,i+16)]
        rail[sl]|=np.hypot(X[sl]-x,Y[sl]-y)<11000
    safe&=~rail
    np.savez(src/'downs_grid.npz',safe=safe,road=road,river=river,works=works,pcg=pcg,ridge=ridge,rail=rail)
    pic=np.zeros((*on.shape,3))
    pic[on]=(77,103,63);pic[on]+=np.clip((h0[on]+1600)/110,-35,115)[:,None]
    pic[ridge]=[138,90,54];pic[pcg]=[21,55,28];pic[works]=[236,191,110];pic[river]=[42,125,179];pic[road]=[172,132,64];pic[rail]=[186,63,59];pic[on&~safe]*=.63
    pic[::125,:]=160;pic[:,::125]=160
    png('downs_map',pic);np.save(src/'downs_pic.npy',pic)
if 'map'in sys.argv:fmap()

def enter():
    globals().update({k:v for k,v in np.load(src/'downs_grid.npz').items()})
    return np.load(src/'downs_pic.npy')
# Hand-selected folds where there is room for a slope on both sides.
circles=[(821,623,91),(753,650,73),(705,593,73),(794,551,48),(861,570,46),(837,685,41),(676,653,59),
(587,583,68),(533,519,68),(486,451,49),(428,411,44),(350,396,71),(236,351,81),(143,255,86),(233,243,57),
(484,180,67),(543,151,64),(567,270,77),(619,315,53),(622,389,39),
(802,238,79),(877,305,85),(778,361,72),(932,339,57),(1001,395,56),(1113,406,53),
(548,334,57),(719,329,56),(523,246,52),(819,420,32),(615,662,36)]
def select():
    pic=enter();choices=[]
    good=safe.copy()
    # no clearance in the rail reserve, the city footprint, or adjacent provinces
    for i,j,r in circles:
        xx0,yy0=X[j,i],Y[j,i]
        a=int(np.floor(np.sqrt(((X[~good]-xx0)**2+(Y[~good]-yy0)**2).min())/800))-3
        r=min(a,r)
        if r<21:continue
        choices.append([int(xx0),int(yy0),int(r*800)])
        sel=stamp(xx0,yy0,800*r)
        assert not (sel&~safe).any()
        pic[sel]=.56*pic[sel]+[22,6,105]
        pic[j-2:j+2,i-2:i+2]=255
    write('downs_ranges',choices);png('downs_reserve',pic)
    print(len(choices),round(sum(pi*(r/1e5)**2 for x,y,r in choices),2))
if 'select'in sys.argv:select()

def distance_field(f,n=34):
    # Local distance to the nearest protected height sample, in grid cells.
    v=np.where(f,0.,n+1.).astype('f4')
    for j in range(n):
        v[1:,:]=np.minimum(v[1:,:],v[:-1,:]+1)
        v[:-1,:]=np.minimum(v[:-1,:],v[1:,:]+1)
        v[:,1:]=np.minimum(v[:,1:],v[:,:-1]+1)
        v[:,:-1]=np.minimum(v[:,:-1],v[:,1:]+1)
        for sl in [v,v[::-1,:]]:
            sl[1:,1:]=np.minimum(sl[1:,1:],sl[:-1,:-1]+1.414)
            sl[:-1,:-1]=np.minimum(sl[:-1,:-1],sl[1:,1:]+1.414)
    return v
def noise(x,y,size,seed,ywidth=None):
    rng=np.random.default_rng(seed)
    q=rng.uniform(-1,1,(512,512)).astype('f4')
    x=x/size;y=y/(ywidth or size)
    i=np.floor(x).astype('i4');j=np.floor(y).astype('i4')
    u=ss(x-i);v=ss(y-j)
    def row(j):return (1-u)*q[j%512,i%512]+u*q[j%512,(i+1)%512]
    return (1-v)*row(j)+v*row(j+1)
def average(a,n=1):
    for _ in range(n):
        a=(np.roll(a,1,1)+np.roll(a,-1,1)+a*2)*.25
        a=(np.roll(a,1,0)+np.roll(a,-1,0)+a*2)*.25
    return a
def plan():
    pic=enter()
    envelope=np.full(on.shape,-150000.)
    for x,y,r in read('downs_ranges'):
        envelope=np.maximum(envelope,r-np.hypot(X-x,Y-y))
    region=envelope>0
    assert (safe[region]).all()
    # Do not change any original support vertex under a construction, bank,
    # rail, plant root, custom ridge, outlet or irregular coastal lip.
    skip=~region|road|river|works|pcg|ridge|rail|~safe
    close=distance_field(skip)
    x=(X-A)/100.;y=(Y-B)/100.
    warp=noise(x,y,404,411)*67+noise(x,y,140,109)*17
    u=.842*x+.54*y+warp
    v=-.54*x+.842*y+noise(x,y,600,315)*117+noise(x,y,222,127)*26
    flank=noise(u,v,638,8434,238)
    spur=noise(u,v,284,609,113)
    crack=noise(u+56,v,140,612,66)
    tuft=noise(u,v,57,712,37)
    raw=ss(.53+.42*flank+.239*spur+.111*crack)
    # Discontinuous gneiss ribs divided by shallow saddles and old runoff scars.
    lip=1-np.abs(1.047*flank+.33*spur+.12*crack-.143)
    wet=ss((h0+4200)/5600)
    worn=(5.4+30.8*raw+34.61*lip**3+6.6*spur+2.55*crack+1.269*tuft)*(.58+.42*wet)
    cut=np.maximum(-.18*(h0+4290)*.01,-8.11+8.77*raw)
    rise=(worn-9.63+cut)
    allow=ss((close-1.6)/33.2)*ss((envelope-1850)/np.clip(18700+5550*crack+2750*flank,10800,26900))
    shift=average(rise*allow,3)
    shift[close<2.1]=0
    shift=np.where(skip,0,np.maximum(shift,(-4300-h0)*.01))
    # Limit slope in both axes without spreading changes into protected cells.
    fixed=(close<2.1)|(envelope<=1400)
    shift[fixed]=0
    for _ in range(7):
        med=average(shift)
        grade=np.hypot(*np.gradient(shift))/8
        shift=shift+(med-shift)*ss((grade-.218)/.174)
        shift[fixed]=0
    for _ in range(20):
        d0=shift.copy()
        for ax in [0,1]:
            for t in [-1,1]:
                v=np.roll(shift,t,ax)
                shift=np.clip(shift,v-2.53,v+2.53)
        shift[fixed]=0
        if np.max(abs(shift-d0))<.002:break
    z=h0+np.rint(shift*100/dz)*dz
    z[abs(z-h0)<5]=h0[abs(z-h0)<5]
    assert not np.any((z!=h0)&skip)
    grade=np.hypot(*np.gradient(z))/800
    # Keep steep existing faces unchanged, cap new grades at 1:2.1.
    d=z-h0
    for _ in range(16):
        for ax in [0,1]:
            for t in [-1,1]:
                side=np.roll(h0,t,ax)
                m=np.maximum(258,abs(h0-side))
                l=np.roll(d,t,ax)+side-h0
                d=np.where(d>0,np.minimum(d,np.maximum(0,l+m)),np.maximum(d,np.minimum(0,l-m)))
    for i in range(12):
        soft=average(d)
        d=np.where(fixed,0,soft*.74+.26*d)
    z=h0+np.rint(d/dz)*dz
    z[abs(d)<6]=h0[abs(d)<6]
    grade=np.hypot(*np.gradient(z))/800
    delta=z-h0
    act=delta!=0
    assert not (act&skip).any()
    print('coverage km2',region.sum()*.000064,'change',act.sum(),round(act.sum()*.000064,2),'extent',delta.min(),delta.max(),'grades',np.percentile(grade[act],[0,85,95,99,100]))
    print('distance',np.min(envelope[act]))
    np.savez(src/'downs_result.npz',env=envelope,close=close,z=z,grade=grade,flank=flank,spur=spur)
    grad=np.gradient(z)
    p=pic.copy()
    p[region&~skip]=np.array([.81,1.,.74])[None,:]*(112+(.35*grad[0]-.46*grad[1])+delta*.009)[region&~skip,None]
    png('downs_relief',p)
    order=np.argwhere(act)
    chunks=defaultdict(list)
    for i,j in order:
        x=int(xx[j]);y=int(yy[i])
        chunks[str((x+4132800)//403200)+'_'+str((y+4132800)//403200)].append([x,y,float(z[i,j]),float(h0[i,j])])
    print({k:len(v)for k,v in chunks.items()});write('downs_earth',chunks)
if 'plan'in sys.argv:plan()

def atlas():
    enter()
    data=np.load(src/'downs_result.npz');z=data['z'];grade=data['grade']
    x=(X-A)/100.;y=(Y-B)/100.
    # Hard exclusions taper out before the road, shoreline and railway.
    reserved=~safe|rail|works|road|river
    ease=distance_field(reserved,14)
    cover=ss((ease-1.3)/10)*ss((z+4250)/710)
    # Established ground variation outside the new folds, too.
    facets=noise(.81*x+.47*y,-.47*x+.81*y,197,173,117)
    grain=noise(x,y,54,809)
    grit=noise(x+11,y,23,721)
    basin=(average(z,8)-z)/66
    climate=np.clip(.26+.16*ss((z+3480)/8200)+.28*facets+.147*grain+.104*grit-.27*basin+.25*grade,.015,.988)
    z16=np.clip(np.round((z+6200)*(65535./25800)),0,65535).astype('u2')
    pix=np.stack([z16%256,z16//256,np.round(cover*255),np.round(climate*255)],axis=2).astype('u1')
    w=len(xx);h=len(yy)
    (src/'T_W06_Facies.tga').write_bytes(bytes((0,0,2,0,0,0,0,0,0,0,0,0,w&255,w>>8,h&255,h>>8,32,0x28))+pix.tobytes())
    assert np.max(cover[~safe|rail|works|road|river])==0
    print('surface',w,h,(cover>.05).sum()*.000064)
if 'atlas'in sys.argv:atlas()

def grow():
    enter()
    data=np.load(src/'downs_result.npz')
    z=data['z'];grade=data['grade'];env=data['env']
    x=(X-A)/100.;y=(Y-B)/100.
    q=np.random.default_rng(62506)
    reserve=~safe|rail|works|road|river|ridge
    free=distance_field(reserve,10)
    can=ss((env+2900)/13900)
    # Patches follow sheltered lee slopes. Alder and medicinal shelves favour the lower, cooler areas.
    dy,dx=np.gradient(z)
    wet=ss((2750-z)/5640)
    wind=ss((dy-dx+160)/381.)
    shade=noise(x+.24*y,y-.36*x,249,718,146)
    glades=noise(x,y,81,941)
    edges=noise(x,y,31,848)
    splits=noise(x-y*.28,y+.35*x,531,331,264)
    little=noise(x,y,17,153)
    shelter=.41*shade+.227*glades+.16*edges+.145*little+.23*wind+.234*wet+.22*splits-.288*grade
    wood=ss((shelter+.168)/.685)
    moor=noise(x,y,118,589)
    rocky=ss((grade-.057)/.31)*ss((moor+.55)/.946)
    shrubs=ss((moor+glades*.48+.45+little*.32)/1.07)*ss((.87-wood)/.61)
    green=ss((1-wood)*1.75)*ss((.41+glades+edges*.4+little*.29)/1.14)*ss((.41-grade)/.23)
    ok=(free>1.92)&(env>-3600)&(z>-4130)
    # Small irregular gaps within a grove. Keep the edges broken past the reserve.
    active=ok&(grade<.495)
    stems=np.zeros_like(on)
    out=defaultdict(list)
    def scatter(k,chance,size,radius,sink,slope,turn=None,canopy=False,coverage=None):
        d=(coverage if coverage is not None else can)
        take=active&(grade<slope)&(q.random(X.shape)<chance*d)
        if canopy:take&=~stems
        i,j=np.where(take);n=len(i)
        sc=q.uniform(*size,n)
        a=q.random(n)-.5;b=q.random(n)-.5
        keep=(free[i,j]-.83)*8>sc*radius+.34
        i,j,sc,a,b=[v[keep]for v in [i,j,sc,a,b]]
        if canopy:stems[i,j]=True
        t=j+a;s=i+b
        l=np.floor(t).astype(int);m=np.floor(s).astype(int)
        f=t-l;r=s-m
        depth=z[m,l]*(1-np.maximum(f,r))+z[m+1,l+1]*np.minimum(f,r)+z[m,l+1]*np.maximum(f-r,0)+z[m+1,l]*np.maximum(r-f,0)
        rot=q.uniform(-179,179,len(i)) if turn is None else turn+q.normal(0,19,len(i))
        depth-=sc*(sink+np.minimum(.28,grade[i,j])*min(radius,3.)*6.)
        px=A+t*800;py=B+s*800
        loc=np.stack([px.round(1),py.round(1),depth.round(1),rot.round(1),sc.round(3)],axis=1)
        out[k]=loc.tolist()
    scatter('DownOak',wood**2*(.094+.124*wet),(.59,1.287),13.56,9,.284,canopy=True)
    scatter('FellPine',wood**1.82*(.177-.139*wet),(.568,1.381),4.64,8,.35,canopy=True)
    scatter('Spore',wood**1.72*ss((-1210-z)/2420)*.023,(.488,.993),16.7,23,.199,canopy=True)
    scatter('Thorn',.064*ss(1.11-abs(wood-.52)*1.48)*ss(.61+edges),(.55,1.164),3.12,8,.312)
    scatter('Shale',.153*rocky+.012*ss(glades),(.444,1.77),2.27,5,.478,29)
    scatter('Heath',.227*shrubs+.022*ss(glades),(.554,1.2),3.58,4,.295)
    scatter('Brake',.141*green*wet+.07*wood*ss(edges+.24),(.48,1.057),2.86,5,.268)
    scatter('Ling',.169*green,.0 if False else (.513,1.38),1.53,4,.287)
    # Flank outcrops are resolved as separate collidable meshes.
    spots=active&(env>7500)&(free>4.1)&(grade>.152)&(rocky>.385)&(q.random(X.shape)<.031)&(wood<.48)
    chosen=[]
    for j,i in zip(*np.where(spots)):
        if all((i-a)**2+(j-b)**2>96 for a,b in chosen):
            chosen.append((int(i),int(j)))
    write('downs_seed',out);write('downs_cairns',chosen)
    print({k:len(v)for k,v in out.items()},len(chosen))
if 'grow'in sys.argv:grow()

def slabs():
    data=np.load(src/'downs_result.npz');z=data['z']
    bands=defaultdict(list)
    for i,j in read('downs_cairns'):
        a=int(X[j,i]);b=int(Y[j,i]);h=z[j,i]
        s=(z[j,i+1]-z[j,i-1])/1600;t=(z[j+1,i]-z[j-1,i])/1600
        key=str((a+1376000)//288000)+str((b-425600)//240000)
        bands[key].append([a,b,float(h),float(s),float(t)])
    write('downs_bands',bands)
    print({k:len(v)for k,v in bands.items()})
if 'slabs'in sys.argv:slabs()
