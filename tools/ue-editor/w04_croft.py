"""Dry-stone folds and field lanes for the three outlying W04 steadings."""
from w04_range import *
import plan_w06_farm as fn
from shapely.ops import substring
fn.level=ground
for k in ['G1','G2','G3','M1','M2','M3']:
    sites[k]=[*data[k+'_Well_01'][0],0]
def shape(k,geom):return g.transform(geom,lambda x,y:point(k,x,y),interleaved=False)
def terrain(k,x,y):return float(h(k,x,y))
def triple(k,p):return (*p,terrain(k,*p))
def lanes(k):
    if k=='M2':return [fn.roundline([(0,-57),(-3,-96),(0,-135),(30,-155),(57,-157),(78,-167),(110,-165),(140,-146)])]
    s=g.Point(*sites[k][:2]);q=roads.interpolate(roads.project(s));x,y=local(k,q.x,q.y)
    t=radians(data[k+'_Cottage_01'][1])
    def at(x,y):return (x*cos(t)-y*sin(t),x*sin(t)+y*cos(t))
    a=[(-4,2),(-17,5),(-29,4),(-41,-2),(-52,0),(-78,39)] if k=='G1' else [at(*v) for v in [(2,-3),(3,-14),(3,-27),(3,-39),(3,-57),(1,-84)]]
    if k=='G2':a.extend([(26,-112),(-12,-152),(-72,-173)])
    if k=='G3':a.extend([(83,-83),(72,-135),(30,-193)])
    u0,v0=a[-1]
    for i in range(1,11):
        u=i/10;v=(1-u)
        warp=(37*sin(2.56*pi*u)+11*sin(u*6*pi))*sin(pi*u)
        a.append((x*u+u0*v+warp,y*u+v0*v-.24*warp))
    return [fn.roundline(a)]
def pathinfo(k):
    path=lanes(k)[0]
    if k[0]=='G':
        t=radians(data[k+'_Cottage_01'][1])
        def at(x,y):return (x*cos(t)-y*sin(t),x*sin(t)+y*cos(t))
        nodes=[(-52,0),(-61,-19),(-74,-41),(-77,-74),(-61,-90),(-38,-94)] if k=='G1' else [at(*v)for v in [(3,-57),(22,-64),(52,-65),(68,-51),(86,-40)]]
        spur=fn.roundline(nodes)
    else:spur=fn.roundline([(78,-167),(65,-134),(89,-106),(138,-88)])
    return path,spur
def pathrecord(k,path):
    out=[]
    for d in np.linspace(0,path.length,ceil(path.length/1.53)+1):
        p=path.interpolate(d);X,Y=point(k,p.x,p.y)
        out.append([round(X,2),round(Y,2),float(round(ground(X,Y),2))])
    return out
def survey():
    data={}
    for k in ('G1','G2','G3','M2'):
        col=[]
        for i,path in enumerate(pathinfo(k)):
            row=pathrecord(k,path)
            assert all(inzone(x,y) for x,y,z in row)
            data[k+str(i)]=row
            print(k,i,len(row),round(max(abs(b[2]-a[2])/dist(a[:2],b[:2]) for a,b in zip(row,row[1:])),3))
    save('steads',data)
    save('fieldsites',{k:sites[k]for k in ['G1','G2','G3','M1','M2','M3']})
if __name__=='__main__':survey()

def hamlets():
    q=random.Random(4813)
    records={};rows=read('steads')
    for k in ('G1','G2','G3','M2'):
        L,V=pathinfo(k)
        mesh=g.union_all([L.buffer(1.735 if k!='M2' else 2.45),V.buffer(1.23)])
        wheel=g.union_all([path.offset_curve(s*.796).buffer(.116)for path in [L,V] for s in (-1,1)])
        site=sites[k];length=V.length
        x,y=V.coords[-1];a,b=V.interpolate(length-7).coords[0]
        d=atan2(y-b,x-a)
        if k=='M2':d=-.12
        if k=='G3':d-=.25
        def p(u,v):return (x+u*cos(d)-v*sin(d),y+u*sin(d)+v*cos(d))
        # Two flanks of a broad pasture, a gate to the outer lane, and a narrow stock run.
        fw=q.uniform(55,78);left=q.uniform(-53,-38);cut=q.uniform(12,21)
        out=[[(1,6),(4,24),(1,41),(17,47),(fw-8,43),(fw,27),(fw+6,3),(fw, left+5),(32,left),(5,left+4),(-1,-18),(-1,-7)],
             [(cut,46),(cut+3,18),(cut+8,7)],[(cut+9,-2),(cut+11,-27),(cut+14,left+1)]]
        paths=[]
        for line in out:
            ribbon=fn.roundline([p(i,j)for i,j in line])
            walls=ribbon.difference(mesh.buffer(3.2))
            if k=='M2':walls=walls.intersection(g.box(111,-151,247,-41))
            for part in g.get_parts(walls):
                if part.length<6:continue
                points=[triple(k,part.interpolate(d).coords[0])for d in np.linspace(0,part.length,ceil(part.length/1.26)+1)]
                paths.append(points)
        pads=[]
        wall=g.MultiLineString([[v[:2]for v in path]for path in paths])
        for i,j,typ in [(10,-10,'shed'),(10,9,'cart'),(6,23,'trough'),(40,25,'rick'),(48,22,'rick'),(42,-18,'rick'),(33,-14,'rick'),(43,-28,'rick'),(32,13,'rick')]:
            a,b=p(i,j);r={'shed':6.2,'cart':4.7,'rick':3.7,'trough':2.8}[typ]
            if g.Point(a,b).distance(mesh)<r or g.Point(a,b).distance(wall)<r:continue
            if not inzone(*point(k,a,b)):continue
            if min(dist((a,b),c[:2]) for c in pads+[(-1e3,1e3)])<r+3:continue
            pads.append([a,b,terrain(k,a,b),degrees(d)+q.uniform(-10,10),typ])
        yard=g.LineString([p(-1,0),p(13,0),p(32,-2)]).buffer(1.42)
        mesh=mesh.union(yard).union(g.Point(x,y).buffer(4.62))
        keep=mesh.buffer(2.4).union(wall.buffer(1.6)).union(g.union_all([g.Point(a,b).buffer(7)for a,b,*_ in pads]))
        output={'fence':paths,'stuff':pads,'centre':triple(k,p(18,0)),'yaw':degrees(d)}
        for key,geom,z in [('Cart',mesh,6.53),('Rut',wheel,8.71)]:
            # Process each stretch separately to avoid a giant triangulation over unused land.
            output[key]=fn.tilemesh(shape(k,geom),z)
        records[k]=output
        print(k,len(output['Cart']),len(output['Rut']),len(pads),output['centre'],flush=True)
        seed(k,shape(k,keep),[L,V],p)
    save('croftwork',records)
def seed(k,keep,paths,place=None):
    q=random.Random(19793+sum(map(ord,k)));layers={};trees=[]
    site=sites[k]
    avoid=g.union_all([g.Point(*v[:2]).buffer(730) for name,z in data.items() if name.startswith(k+'_') for v in ([z[0]] if z[2]!='Actor' else next(iter(z[3].values())))])
    if k=='C':avoid=g.GeometryCollection()
    extent=keep.envelope.buffer(10500)
    protect=keep.union(avoid).union(tracks.intersection(extent).buffer(5800)).union(roads.intersection(extent).buffer(860))
    if k!='C':protect=protect.union(water.intersection(extent).buffer(2700))
    g.prepare(protect)
    def sprig(x,y,key,sz=1.):
        X,Y=point(k,x,y)
        if not inzone(X,Y) or g.contains_xy(protect,X,Y):return
        if k.startswith('G') and hypot(x,y)<60 or k=='M2' and hypot(x,y)<109:return
        if k=='C' and (-1197<y<-1158 or y<-2047 or y>-984):return
        if key in ['Oaks','Alders']:
            if any(hypot(a-x,b-y)<7.8 for a,b in trees):return
            trees.append((x,y))
        z=float(ground(X,Y))
        if z<-4400:return
        layers.setdefault(key,[]).append([round(X,2),round(Y,2),round(z-2,2),round(q.uniform(-180,180),2),round(sz*q.uniform(.73,1.31),3),0.,0.])
    for path in paths:
        for i in range(ceil(path.length/10)):
            d=q.random()*path.length
            x,y=path.interpolate(d).coords[0];u,v=path.interpolate(max(0,d-1)).coords[0]
            t=atan2(y-v,x-u)+q.choice([-pi/2,pi/2]);w=q.uniform(6,42)
            x+=cos(t)*w;y+=sin(t)*w
            if q.random()<.54:
                for j in range(q.randrange(2,7)):sprig(x+q.gauss(0,8),y+q.gauss(0,7),q.choice(['Oaks','Alders','Hazel']),.84 if k!='C'else .99)
            for _ in range(q.randrange(11,33)):
                sprig(x+q.gauss(0,6),y+q.gauss(0,6),q.choice(['Grass','Bent','Grass','Briar','Shale','Heads']),1.15)
    if place:
        for _ in range(94):
            x,y=place(q.uniform(-20,94),q.uniform(-64,69))
            for j in range(q.randrange(6,17)):
                sprig(x+q.gauss(0,3.8),y+q.gauss(0,3.8),q.choice(['Grass','Bent','Heads','Grass','Shale']),1.1)
    if k=='C':
        for s in (-1,1):
            for _ in range(560):
                x=1041+q.uniform(-71,74);y=-1178+s*(21+q.random()**2*27)
                sprig(x,y,q.choice(['Shale','Shale','Briar','Bent','Hazel','Grass']),.87)
    save('seed_Post'+k,layers)
    print(k,'pcg',sum(map(len,layers.values())),flush=True)
def causeway():
    rows=read('postpaths')
    ls=[g.LineString([local('C',*v[:2])for v in rows[k]]) for k in ['hither','beyond']]
    seed('C',shape('C',g.union_all([l.buffer(7.7)for l in ls])),ls)


def beach():
    k='M3';sites[k]=[*sites[k][:3],135]
    q=random.Random(652491)
    layers={}
    routes=[fn.roundline([(-9,-81),(-8,-61),(-7.3,-38),(-8.2,-19),(-7,0),(-8,24),(-8.6,53),(-6,61)]),
        fn.roundline([(-8,-50),(1,-48),(5,-49),(9,-54.4),(12,-56),(14,-56),(17,-56)]),
        fn.roundline([(-8,-16),(1,-16),(6,-16),(12,-12),(14,-12),(17,-12)]),
        fn.roundline([(-8,43),(-2,43),(5,38),(11,32),(14,32),(17,32)])]
    pads=g.union_all([g.Point(10,y).buffer(4.4)for y in (-56,-12,32)])
    geom=g.union_all([pads]+[l.buffer(1.71 if i==0 else 1.15)for i,l in enumerate(routes)])
    lane=shape(k,geom)
    save('cove_paving',fn.tilemesh(lane,6.1))
    save('shoreline',{k+str(i):pathrecord(k,l)for i,l in enumerate(routes)})
    marks=[(12,-44,0,1),(12,17,-4,2),(10,46,13,0),(8,-81,14,0)]
    yard=[]
    for x,y,t,typ in marks:
        X,Y=point(k,x,y)
        yard.append([X,Y,float(ground(X,Y)),t+45,typ])
    save('cove_pads',yard)
    for site in ('M3','M1'):
        layers={}
        v=sites[site]
        avoid=g.union_all([g.Point(*p[:2]).buffer(590 if z[2]=='Actor' else 1520)for n,z in data.items() if n.startswith(site+'_') for p in ([z[0]] if z[2]!='Actor' else next(iter(z[3].values())))])
        extent=g.Point(v[:2]).buffer(48000)
        protected=avoid.union(roads.intersection(extent).buffer(991)).union(water.intersection(extent).buffer(2360))
        if site=='M3':protected=protected.union(lane.buffer(355)).union(g.union_all([g.Point(*v[:2]).buffer(814) for v in yard]))
        g.prepare(protected)
        for ia in range(244):
            a,b=(q.uniform(-163,8),q.uniform(-207,204))if site=='M3' else (q.uniform(-163,171),q.uniform(-233,230))
            for j in range(q.randrange(7,22)):
                x,y=a+q.gauss(0,5),b+q.gauss(0,7)
                X,Y=point(site,x,y)
                if not inzone(X,Y) or g.contains_xy(protected,X,Y):continue
                z=float(ground(X,Y))
                if z<-4400 or site=='M3' and x>-44 and -90<y<76:continue
                if site=='M1' and abs(x*.824+y*.556)<57:continue
                key=q.choice(['Shale','Bent','Grass','Grass','Heads','Briar','Hazel','Shale','Grass'])
                if j==0 and q.random()<.54:key='Oaks'
                layers.setdefault(key,[]).append([round(X,2),round(Y,2),round(z-2,2),round(q.uniform(-180,180),2),round(q.uniform(.61,1.122),3),0.,0.])
        save('seed_Bank'+site,layers)
        print(site,sum(map(len,layers.values())))

