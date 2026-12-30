"""Grain valley along the edge of W06. World cm."""
from plan_w06_fen import *
import shapely as sh
def read(n):return json.loads((src/(n+'.json')).read_text())
def write(n,d):(src/(n+'.json')).write_text(json.dumps(d,separators=(',',':')))
eye,rot=read('weir_view')
a,t=map(radians,rot[:2]);f=733
forward=np.array([cos(a)*cos(t),cos(a)*sin(t),sin(a)])
right=np.array([-sin(t),cos(t),0])
up=np.cross(forward,right)
def pix(p):
    q=np.array(p[:3])-eye
    return (round(737+f*(q@right)/(q@forward)),round(550-f*(q@up)/(q@forward)))
def pick(x,y,z=0):
    r=forward+(x-737)/f*right-(y-550)/f*up
    return (np.array(eye)+r*((z-eye[2])/r[2]))[:2]
objects=read('weir_objects')


Z=np.array(read('weir_land')).reshape(-1,417)
def height0(x,y,Z=Z):
    i,a=divmod(x/800+830,1);j,b=divmod(y/800-888,1)
    i=int(i);j=int(j)
    return Z[j,i]*(1-max(a,b))+Z[j+1,i+1]*min(a,b)+Z[j,i+1]*max(0,a-b)+Z[j+1,i]*max(0,b-a)
def srcxy(x,y):
    # Image-to-viewport registration from the stream head, saddler's fork and crop lanes.
    i=x*.899-.115*(y-330)+14
    j=y*1.14+.112*(x-1355)-17
    p=pick(i,j)
    for _ in range(3):p=pick(i,j,height0(*p))
    return tuple(map(float,p))
blue=[(1355,316),(1303,354),(1264,365),(1218,373),(1144,393),(1063,386),(1021,392),(952,433),(900,452),(837,450),(766,467),(682,481),(625,475),(565,484),(528,513),(498,555),(463,593),(450,686),(456,757),(452,816)]
purple=[(94,370),(227,397),(438,408),(573,422),(646,406),(774,355),(858,313),(906,268),(964,243),(1061,246),(1104,255),(1192,256),(1291,278),(1329,308),(1393,380),(1393,468),(1344,503),(1251,568),(668,582),(557,554),(304,550),(106,472)]


def fit():
    dd=read('farm_routes')
    # Adjacent croft crossroads, the north road ends and the extant spring.
    pts=[(dd[1][0],(1245,739)),(dd[8][0],(801,759)),(dd[8][-1],(781,608)),(dd[2][-1],(872,614)),(dd[2][0],(896,753)),(dd[5][-1],(1060,640)),(dd[5][0],(1020,760)),(dd[0][0],(737,769)),(dd[0][-1],(1316,642)),(routes['rivers'][34][-1],(1361,316))]
    def cost(u):
        X,Y,H,A,T=u;A,T=map(radians,[A,T])
        fw=np.array([cos(A)*cos(T),cos(A)*sin(T),sin(A)])
        rt=np.array([-sin(T),cos(T),0])
        v=np.cross(fw,rt)
        return np.array([[736+733*(q@rt)/(q@fw)-x,426-733*(q@v)/(q@fw)-y]for p,(x,y) in pts for q in [np.array(p[:3])-[X,Y,H]]]).ravel()
    u=np.array([*eye,*rot[:2]])
    for i in range(20):
        d=cost(u)
        J=np.array([(cost(u+v*.0001)-d)*10000 for v in np.eye(5)]).T
        u+=np.linalg.lstsq(J, -d,rcond=None)[0]
    return u,cost(u).round()
(X,Y,H,A,T),err=fit()
a0,t0=map(radians,[A,T]);fwd=np.array([cos(a0)*cos(t0),cos(a0)*sin(t0),sin(a0)])
rt=np.array([-sin(t0),cos(t0),0]);vu=np.cross(fwd,rt)
def target(x,y,z=None):
    v=fwd+rt*(x-736)/733-vu*(y-426)/733
    def at(h):return (np.array([X,Y,H])+v*((h-H)/v[2]))[:2]
    if z!=None:return at(z)
    p=at(0)
    for _ in range(4):p=at(height0(*p))
    return p
def match(p):
    q=np.array(p[:3])-[X,Y,H];return (round(736+733*(q@rt)/(q@fwd)),round(426-733*(q@vu)/(q@fwd)))


# Place the western bend a little upstream of the road fork so only one span is required.
import shapely.ops as ops
from math import *
start=routes['rivers'][34][-1]
finish=routes['rivers'][38][170]
outline=sh.Polygon([target(*p) for p in purple])
def smoothline(pts):
    pts=np.array(pts);out=[]
    for b,c,d,e in zip([pts[0],*pts],pts,pts[1:],[*pts[2:],pts[-1]]):
        for u in np.linspace(0,1,25,endpoint=False):
            out.append(c+(d-c)*(3*u*u-2*u**3)+.49*u*(1-u)*((d-b)*(1-u)-(e-c)*u))
    return sh.LineString(out+[pts[-1]])
v=[start[:2],[-371650,821970],*[target(*p) for p in blue[1:12]],target(625,474),target(568,466),target(532,487),target(505,529),target(469,586),target(450,671),target(455,748),[-573318,871010],finish[:2]]
L=smoothline(v);length=L.length
C=read('way_courses');E=read('way_beds')
paths={k:sh.LineString([p[:2]for p in r['path']])for k,r in (C|E).items()if len(r['path'])>1}
cross=paths['30_1'].intersection(L);span=L.project(cross)
road=sh.union_all([v for v in paths.values()if v.distance(outline)<70000])
rail=sh.MultiLineString([[p[:2]for p in r['points']]for r in read('spread')if len(r['points'])>1]).intersection(outline.buffer(92000))
def along(u):return np.array(L.interpolate(max(0,min(length,u))).coords[0])
def uv(u,s=0):
    p=along(u);v=along(u+370)-along(u-370)
    return p+np.array([-v[1],v[0]])*s/np.linalg.norm(v)
def key(x,y):return '%d_%d'%((x+4132800)//403200,(y+4132800)//403200)
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


# Two low-head impoundments. The remaining fall is distributed over the reaches.
dams=[70500,165300]
def stage(s):
    return np.interp(s,[0,40500,65000,70500,70850,113000,158000,165300,165650,209000,234000,251000,length],
                     [start[2]+2,-1915,-1950,-1952,-2348,-2610,-2760,-2763,-3181,-3400,-3566,-3687,finish[2]+1])
def width(s):
    v=1250+135*np.sin(s/4210)+115*np.sin(s/1980+.4)+114*np.cos(s/8987)
    for d in dams:v+=735*np.exp(-((s-d+3890)/3655)**2)
    return v+345*smooth((s-length+7300)/7300)
I,J=np.meshgrid(np.arange(-830,-413),np.arange(888,1119));xx=I*800;yy=J*800
def gradient():
    pts=sh.points(xx,yy);stk=sh.points(xx.ravel(),yy.ravel())
    s=np.linspace(0,length,670)
    sample=sh.points([along(u)for u in s])
    tree=sh.STRtree(sample)
    near=tree.nearest(stk).reshape(xx.shape)
    Y=sh.get_y(sample)[near];X=sh.get_x(sample)[near]
    D=np.hypot(X-xx,Y-yy);alongd=s[near]
    vx,vy=np.gradient(sh.get_x(sample))[near],np.gradient(sh.get_y(sample))[near]
    sd=D*np.sign((yy-Y)*vx-(xx-X)*vy)
    z=stage(alongd);b=width(alongd)+(88*np.sin(alongd/840)+103*np.sin(alongd/1733))*np.sign(sd)
    # A shallow gravel margin, secondary flood shelf and irregular wider sides.
    toe=D-b
    h=z-252+np.maximum(0,(D-b*.43))*.216
    h=np.minimum(h,z-124)+np.clip(toe+260,0,490)*.34
    shoulder=z+32+np.maximum(toe-155,0)*(.33+.061*np.sin(alongd/2120+np.sign(sd)*1.94)+.034*np.sin(alongd/679))
    for d in dams:
        h=np.where(np.abs(alongd-d)<860,np.minimum(h,stage(d+400)-186+np.maximum(toe-90,0)*.53),h)
        # Shelf for a mill on the downstream right bank with its wheel in the millrace.
        a=np.linalg.norm(np.stack([xx,yy],axis=-1)-uv(d+950,-1910),axis=-1)
        pad=stage(d+400)+145
        shoulder=shoulder*(1-smooth((2310-a)/1010))+pad*smooth((2310-a)/1010)
    bench=h*(1-smooth((toe+255)/504))+shoulder*smooth((toe+255)/504)
    # Smooth minimum prevents a knife edge where the valley meets untouched slopes.
    Znew=np.minimum(bench,Z)-255*np.square(np.maximum(0,1-np.abs(bench-Z)/1010))
    Znew=np.where(D<15000,Znew,Z)
    nearrail=sh.distance(pts,rail)
    Znew=np.where(nearrail<5300,Z,Znew)
    # No changes to the previously laid roads except under the one surveyed span.
    keep=sh.union_all([p for k,p in paths.items()if k!='30_1' and p.distance(L)<22000])
    Znew=np.where(sh.distance(pts,keep)<1070,Z,Znew)
    Znew=np.where(Z-Znew>3,np.round(Znew*256/300)*300/256,Z)
    Znew=np.minimum(Znew,Z)
    delta=Z-Znew
    np.savez(src/'weir_result.npz',z=Znew,D=D,S=alongd,sd=sd,b=b)
    edits=defaultdict(list)
    for j,i in np.argwhere(delta>.5):
        x,y=int(xx[j,i]),int(yy[j,i])
        edits[key(x,y)].append([x,y,round(Znew[j,i],3),round(Z[j,i],3)])
    write('weir_earth',edits)
    print('earth',[(k,len(v)) for k,v in edits.items()],np.max(delta),np.min(nearrail[delta>1]),np.min(Znew))
    print('wet',max(height0(*along(u),Znew)-stage(u)for u in range(0,int(length),128)))
    approach=[(i,x,y,z,height0(x,y,Znew))for i,(x,y,z,*_)in enumerate(C['30_1']['path'])if 370<=i<=518]
    print('deck',[(i,round(z-h))for i,x,y,z,h in approach if i%5==0])
    write('weir_bed',[[float(t)for t in (*along(s),stage(s),width(s),s)]for s in sorted(set(np.arange(0.,length,240).tolist()+[length]+[p+j for p in dams for j in (0,155,350,465)]))])
    write('weir_mills',[[*map(float,along(u)),float(stage(u)),float(stage(u+400)),degrees(atan2(*(along(u+350)-along(u-350))[::-1])),float(width(u))]for u in dams])
    return Znew


def biomap():
    # Build small merged rectangular planting reserves.
    info=np.load(src/'weir_result.npz')
    new=info['z'];D=info['D'];s=info['S'];sd=info['sd'];w=info['b']
    pts=sh.points(xx,yy);changed=Z-new>1
    # Cover all of the changed heightfield even where a side enters an old clearing.
    mask1=np.any([np.roll(np.roll(changed,i,axis=0),j,axis=1) for i in [-2,-1,0,1,2]for j in [-2,-1,0,1,2]],axis=0)
    boxes=[]
    for j in range(len(yy)):
        ids=np.where(mask1[j])[0]
        if len(ids):
            for row in np.split(ids,np.where(np.diff(ids)>1)[0]+1):
                boxes.append([int((xx[j,row[0]]+xx[j,row[-1]])/2),int(yy[j,row[0]]),len(row)*400+10,410])
    write('weir_mask',boxes)
    rdist=sh.distance(pts,road);tdist=sh.distance(pts,rail)
    area=sh.contains_xy(outline,xx,yy)
    inside0=area|mask1
    # Feathered FACIES RGBA map plus a terrain altitude mask for the local decal.
    a=area.astype(float)
    for i in range(20):a=(a*2+np.roll(a,1,axis=1)+np.roll(a,-1,axis=1)+np.roll(a,1,axis=0)+np.roll(a,-1,axis=0))/6
    cloud=.46+.167*np.sin(xx/10290+yy/3750)+.171*np.sin(yy/3980-xx/4590)+.113*np.cos(yy/1760+xx/4130)
    force=np.maximum(a,.99*mask1)*smooth((rdist-265)/1350)*smooth((tdist-5400)/4300)
    force*=smooth((new-stage(s)+48)/118)
    facies=.12+(.37+.62*cloud)*smooth((D-w)/6890)
    z16=np.clip(np.round((new+6200)*(65535./25800)),0,65535).astype('u2')
    pix=np.stack([z16%256,z16//256,np.round(force*255),np.round(np.clip(facies,.05,.97)*255)],axis=2).astype('u1')
    h,wid=new.shape
    (src/'T_W06_Runoff.tga').write_bytes(bytes((0,0,2,0,0,0,0,0,0,0,0,0,wid&255,wid>>8,h&255,h>>8,32,0x28))+pix.tobytes())
    canopy={'Alder':[],'Coppice':[],'Thorn':[],'Sedge':[],'Boulder':[],'Meadow':[]}
    rng=random.Random(175007)
    for j,i in np.argwhere(inside0 & (rdist>515)&(tdist>6200)):
        x=xx[j,i];y=yy[j,i];r=D[j,i]-w[j,i];reach=s[j,i]
        if min(abs(reach-a) for a in dams)<3230 and D[j,i]<4580:continue
        if abs(reach-span)<970 and D[j,i]<10700:continue
        def put(k,x0,y0,scale):
            X=x+rng.uniform(-x0,x0);Y=y+rng.uniform(-y0,y0);p=height0(X,Y,new)
            if p<stage(reach)+(6 if k=='Boulder'else 39):return
            if max(abs(height0(X+i,Y+j,new)-p) for i,j in [(0,171),(0,-171),(171,0),(-171,0)])>(111 if k=='Boulder'else 79):return
            sink={'Boulder':49,'Alder':27,'Coppice':15}.get(k,6)
            canopy[k].append([round(float(f),3) for f in (X,Y,p-sink,rng.randrange(360),scale)])
        if mask1[j,i]and r>510 and rdist[j,i]>1580 and rng.random()<cloud[j,i]*.56:
            put('Alder',269,269,rng.uniform(.65,1.22))
        if mask1[j,i]and r>300 and rdist[j,i]>940 and rng.random()<.54:put('Coppice',258,266,rng.uniform(.58,1.12))
        if mask1[j,i]and r<2020 and rng.random()<.6:put('Boulder',282,327,rng.uniform(.35,.91))
        if r<1620 and D[j,i]>520:
            for n in range(rng.randrange(3,8)):put('Sedge',393,380,rng.uniform(.83,1.32))
        if mask1[j,i]and r>180 and rdist[j,i]>740:
            for n in range(rng.randrange(1,4)):put('Thorn',358,371,rng.uniform(.63,.99))
            for n in range(rng.randrange(3)):put('Meadow',381,386,rng.uniform(.76,1.31))
    write('weir_cover',canopy)
    print('cover',[(k,len(v))for k,v in canopy.items()],len(boxes),int(force.sum()),(xx.min()+xx.max())/2,(yy.min()+yy.max())/2)


def piers():
    new=np.load(src/'weir_result.npz')['z'];road=C['30_1']['path']
    write('weir_piers',{str(j):float(height0(*road[j][:2],new))for j in range(405,488)})
    for s in dams:
        a=along(s)
        print('sill',s,'z',stage(s),stage(s+400))
        for t in (0,450,900,1650,2150):
            print(t,[round(height0(*uv(s+t,d),new)-stage(s+400))for d in (-3250,-2800,-2220,-1900,-1420,-1110,-820,0,1450,2200,2700)])


def water():
    new=np.load(src/'weir_result.npz')['z']
    out=[]
    def record(label,name,kind,v,t):
        (root/(name+'.mesh')).write_bytes(np.array(v,dtype='<f4').tobytes()+np.array(t,dtype='<i4').tobytes())
        out.append(dict(label=label,name=name,kind=kind,vertices=len(v),triangles=len(t)))
    bed=read('weir_bed')
    for start0 in range(0,len(bed)-1,245):
        org=np.array(bed[start0][:3]);v=[];T=[]
        for i in range(start0,min(len(bed),start0+246)):
            x,y,z,r,s=bed[i]
            p=np.array([x,y]);t=along(s+412)-along(s-412);t=t/np.linalg.norm(t);n=np.array([-t[1],t[0]])
            if i==0:p-=155*t;z-=13
            if i==len(bed)-1:p+=t*305;z-=6
            w=min(3020,r+1160)
            if i<9:w=min(w,673+192*i)
            if i>len(bed)-11:w=min(w,1100+178*(len(bed)-i-1))
            for j,k in enumerate(np.linspace(-1.,1.,15)):
                X,Y=p+n*k*w
                depth=z-height0(X,Y,new)
                edge=np.clip(1-depth/246,0,1)
                col=np.array([.023,.060,.065])*(1-edge)+np.array([.115,.174,.126])*edge
                foam=sum(np.exp(-((s-d-402)/397)**2)for d in dams)
                col+=np.array([.241,.295,.324])*foam*(.83+.164*sin(k*53+s*.069))
                idx=len(v)
                v.append([X-org[0],Y-org[1],z-org[2],0,0,1,*col,k*w/2398,-s/5770])
                if i>start0 and j:
                    T.extend([[idx-16,idx-1,idx],[idx-16,idx,idx-15]])
        record('W06_Spillway'+str(start0),'W06_TurningStream'+str(start0),'Flow',v,T)
    for r in read('relief')+read('banks'):
        if r['name'] not in ['W06_Scroll38_1','W06_Peat_38_2']:continue
        raw=(root/(r['name']+'.mesh')).read_bytes()
        v=np.frombuffer(raw,'<f4',count=11*r['vertices']).reshape(-1,11).copy();t=np.frombuffer(raw,'<i4',offset=44*len(v)).reshape(-1,3)
        count=0
        for row in v:
            x,y,z=row[:3].astype(float)+r['center']
            if not (-586000<x<-562000 and 846000<y<889000):continue
            u=L.project(sh.Point(x,y));d=L.distance(sh.Point(x,y));h=height0(x,y,new)
            if d<3670 and u>length-31600:
                w=smooth((3670-d)/1480)
                row[2]=min(row[2],row[2]+w*(min(h-67,stage(u)-160)-z))
                count+=1
        print('recess',r['name'],count)
        if count:record(r['name'],r['name']+'Fork',r['kind'],v,t)
    write('weir_meshes',out)


def valley_segments():
    # Keep airborne spore density tied to the same river splines as the PCG.
    from pathlib import Path
    dest=Path(__file__).resolve().parents[2]/'HOE/Source/HOE/Private/Visual/HoeVioletRivers.inl'
    lines=['// Generated by plan_w06_weir.valley_segments. In metres, west map.']
    for coords in [routes['rivers'][i] for i in [37,38,39,40]]+[json.loads((src/'weir_bed.json').read_text())]:
        import shapely
        q=list(shapely.LineString([p[:2]for p in coords]).simplify(850).coords)
        for a,b in zip(q,q[1:]):
            lines.append('\t{%d, %d, %d, %d},'%tuple(round(k/100)for k in a+b))
    dest.write_text('\n'.join(lines)+'\n')
    print(dest,len(lines))
