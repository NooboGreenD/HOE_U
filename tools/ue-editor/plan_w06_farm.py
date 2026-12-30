"""Biotope-specific crop fields at the two W06 rural sites. World centimetres."""
import numpy as np
from plan_w06_fen import *
import shapely as sh
def read(k):return json.loads((src/(k+'.json')).read_text())
def write(k,d):(src/(k+'.json')).write_text(json.dumps(d,separators=(',',':')))
eye,rot=read('farm_cam')
pitch,yaw=map(radians,rot[:2])
forward=np.array([cos(pitch)*cos(yaw),cos(pitch)*sin(yaw),sin(pitch)])
right=np.array([-sin(yaw),cos(yaw),0])
up=np.cross(forward,right)
cx=727;cy=413;f=733
def pixel(loc):
    a=np.array(loc[:3])-eye
    return (round(cx+f*(a@right)/(a@forward),1),round(cy-f*(a@up)/(a@forward),1))
def xy_at(x,y,z=-2200):
    ray=forward+(x-cx)/f*right-(y-cy)/f*up
    return (np.array(eye)+ray*((z-eye[2])/ray[2]))[:2]
def lanes():
    d=read('way_courses');q=read('way_beds')
    d.pop('26_0',None);q.pop('Cross26_39_0',None)
    d.update(q)
    return d
def survey():
    for k,v in read('farm_bounds').items():
        if k in ('Station_harbour','W06_ClockArch','AirMast_harbour','W06_WatchBarracks'):print(k,pixel(v[1]))
    for k,v in lanes().items():
        p=v['path'];q=[pixel(t)for t in p[::max(1,len(p)//8)]+[p[-1]]]
        if any(300<x<1320 and 80<y<760 for x,y in q):print(k,q)
    for p in [(591,233),(1107,214),(823,414),(551,487),(418,768),(607,725),(1132,422),(1305,356),(1147,564)]:print(p,xy_at(*p).round())

north=[(597,247),(677,218),(814,213),(893,225),(992,225),(1080,217),(1112,229),(1127,270),(1146,293),(1095,343),(1004,390),(901,403),(818,407),(756,414),(630,410),(598,383)]
west=[(548,484),(635,484),(696,509),(655,567),(623,657),(608,726),(552,754),(465,778),(423,765),(464,670),(512,575)]
groves=[[(1065,418),(1116,384),(1154,404),(1182,455),(1174,483),(1132,470),(1082,441)],[(1126,348),(1173,319),(1212,310),(1263,315),(1308,365),(1335,434),(1323,475),(1270,545),(1243,522),(1251,451),(1233,399),(1190,377)],[(1097,547),(1204,546),(1247,559),(1246,584),(1176,587),(1104,596)]]
h=read('farm_h')
bad={tuple(p):k for k,L in h['other'].items() for p in L}
Z={tuple(map(int,k.split(','))):v for k,v in h['z'].items() if v is not None}
def level(x,y):
    i,a=divmod(x/800,1);j,b=divmod(y/800,1)
    def val(i,j):return Z[i,j] if (i,j)in Z else ground(800*i,800*j)
    return val(i,j)*(1-max(a,b))+val(i+1,j+1)*min(a,b)+val(i+1,j)*max(a-b,0)+val(i,j+1)*max(b-a,0)
def pick(p):
    z=-3400
    for _ in range(3):
        q=xy_at(*p,z);z=level(*q)
    return tuple(q)
def point(p):return tuple(map(int,pixel([*p,level(*p)])))
def poly(P):return sh.Polygon(list(map(pick,P))).buffer(0)
areas=list(map(poly,[north,west]+groves))
def tr(p):
    x,y=p[:2];t=radians(14.093704224)
    return -490500+100*(x*cos(t)-y*sin(t)),933980+100*(x*sin(t)+y*cos(t))
roads={k:sh.LineString([p[:2]for p in v['path']])for k,v in lanes().items()if len(v['path'])>1}
roads['saddle']=sh.LineString(list(map(tr,read('way_axis'))))
roads['entry']=sh.LineString([p[:2] for p in read('clear_entry')['road']])
area=sh.box(-620000,820000,-300000,1010000)
roads={k:v for k,v in roads.items()if v.intersects(area)}
rd=sh.union_all(list(roads.values()))


# The two as-built rail lines are offset from the old WestSurface guide.
rails=sh.MultiLineString([[p[:2]for p in r['points']]for r in read('spread') if len(r['points'])>1])
bridge=sh.LineString([p[:2]for p in read('approach')['rail']])
rail=sh.union_all([rails.intersection(area),bridge.intersection(area)])
structures=sh.union_all([sh.box(x-a,y-b,x+a,y+b) for k,(cls,(x,y,z),(a,b,c),*_) in read('farm_bounds').items()
    if a<10500 and b<10500 and not k.startswith('W06_PCG_') and sh.contains_xy(area,x,y)])
obstructions=sh.union_all([structures,sh.MultiPoint([(i*800,j*800)for i,j in bad]).buffer(643,quad_segs=2)])
def density(x,y):return .5+.21*sin(x*.000662+y*.00018)+.21*cos(y*.00093-.00051*x)+.135*sin(.00185*x+.00172*y)
def treeplan():
    q=random.Random(60627)
    trees={k:[]for k in ('Spire','Amber','Dark','Oak','Outer')}
    old=read('lens_points')
    grid=defaultdict(list)
    for k,L in old.items():
        for _,x,y,*_ in L:grid[(floor(x/1400),floor(y/1400))].append((x,y,540))
    counts=[];treechecks=[]
    for idx,a in enumerate(areas[2:]):
        n=0
        # A conservative radius includes the diagonal of the full crown, even after scaling.
        site=a.buffer(-155).difference(rail.buffer(4000)).difference(rd.buffer(2000)).difference(obstructions.buffer(1700))
        sh.prepare(site)
        l,b,r,t=site.bounds
        for _ in range(round(a.area/34000)):
            x=q.uniform(l,r);y=q.uniform(b,t)
            if not sh.contains_xy(site,x,y) or not inside(x,y):continue
            blend=density(x,y)
            if blend<.147 or q.random()>.4+.48*blend:continue
            z=level(x,y)
            if z<-4080 or max(abs(level(x+i,y+j)-z)for i,j in [(0,420),(420,0),(0,-420),(-420,0)])>145:continue
            p=sh.Point(x,y);edge=min(p.distance(a.boundary),p.distance(rail)-3800)
            typ='Outer' if edge<1050 and q.random()<.73 else q.choices(['Spire','Amber','Dark','Oak'],[4,3,2.7+.96*sin(y/3160),1.25])[0]
            rad,scale={'Spire':(781,1.04),'Amber':(700,1.13),'Dark':(881,1.24),'Oak':(1340,1.07),'Outer':(705,.98)}[typ]
            s=scale*q.uniform(.84,1.17)*(.95+.092*blend)
            radius=rad*s
            if p.distance(rail)<3650+radius or p.distance(rd)<1200+radius or p.distance(obstructions)<600+radius:continue
            I=floor(x/1400);J=floor(y/1400)
            if any(hypot(x-u,y-v)<max(785,(radius+w)*(.61-.122*blend)) for i in range(I-1,I+2)for j in range(J-1,J+2)for u,v,w in grid[i,j]):continue
            grid[I,J].append((x,y,radius))
            trees[typ].append([round(X,3)for X in [x,y,z-15,q.randrange(360),s]])
            treechecks.append([p.distance(rail)-radius,p.distance(rd)-radius,p.distance(obstructions)-radius])
            n+=1
        counts.append(n)
    print('Tall stands',counts,'crown clearances m',np.min(treechecks,axis=0)/100)
    write('farm_stands',trees);write('farm_woodcheck',[counts,np.min(treechecks,axis=0).tolist()])


def roundline(nodes):
    # Interpolate through the gate and lane junctions, retaining their exact positions.
    nodes=np.array(nodes)
    ext=[nodes[0],*nodes,nodes[-1]]
    out=[]
    for a,b,c,d in zip(ext,ext[1:],ext[2:],ext[3:]):
        l=np.linalg.norm(c-b)
        v=(c-a)*l/max(l,np.linalg.norm(c-a))
        w=(d-b)*l/max(l,np.linalg.norm(d-b))
        for t in np.arange(0.,1.,1/max(4,ceil(l/550))):
            out.append((1-t*t*(3-2*t))*b+t*t*(3-2*t)*c+t*(1-t)*((1-t)*v-t*w))
    return sh.LineString(out+[nodes[-1]])
def snap(p,key):
    t=roads[key]
    return tuple(t.interpolate(t.project(sh.Point(pick(p)))).coords[0])
def curve(*coords):return roundline([pick(p)if p[0]>0 else p for p in coords])
yards=[(pick((913,277)),-8.),(pick((589,604)),-43.)]
def local(idx,x,y):
    (a,b),t=yards[idx];t=radians(t)
    return (a+100*(x*cos(t)-y*sin(t)),b+100*(x*sin(t)+y*cos(t)))
def trails(idx):
    P=yards[idx][0]
    if idx==0:
        A=snap((632,310),'saddle');B=snap((967,234),'33_0');C=snap((725,406),'saddle')
        return [
            (265,curve(A,(669,300),(722,298),(783,311),(817,312),(867,293),P,(939,257),B)),
            (224,curve(P,(977,280),(1028,287),(1089,300),(1102,310))),
            (196,curve((722,298),(724,269),snap((716,229),'33_0'))),
            (208,curve((817,312),(771,331),(737,359),(734,386),C)),
            (181,curve((737,359),(793,365),(850,366),(911,346),(955,338),(1014,332),(1040,315),(1028,287))),
            (150,curve((783,311),(796,282),(821,262),snap((820,235),'33_0'))),
            (164,curve((955,338),(970,312),(977,280))),
            (147,curve((955,338),(950,356),(927,369),(919,383),(929,398))),
            (155,curve((669,300),(677,271),snap((659,222),'33_0'))),
            (148,curve((793,365),(819,381),(814,401))),
            (166,curve((867,293),(882,309),(911,326),(932,331),(942,340),(955,338))),
            (162,curve((1028,287),(1018,263),snap((990,230),'33_0'))),
            (150,curve((1040,315),(1066,326),(1081,351))),
            (144,curve((1014,332),(1004,356),(973,397))),
            (151,curve((646,395),(654,378),snap((677,354),'saddle')))]
    else:
        return [
           (236,curve((712,507),(681,509),(644,525),(621,555),P,(555,630),(541,669),(503,713),(480,753))),
           (201,curve((621,555),(588,550),(546,562),(529,569))),
           (178,curve(P,(558,594),(525,600),(499,627))),
           (148,curve((541,669),(511,660),(490,666),(468,701))),
           (149,curve((503,713),(541,719),(574,710),(610,680))),
           (148,curve((588,550),(577,523),(583,490))),
           (156,curve((541,669),(581,657),(609,651),(622,627)))]
def parts(p):
    for a in sh.get_parts(p):
        if a.geom_type=='Polygon':yield a
        elif a.geom_type=='MultiPolygon':yield from a.geoms
def soften(p,d):return p.buffer(-d,quad_segs=4).buffer(d,quad_segs=4)
def design(idx):
    a=areas[idx].buffer(-1000 if not idx else -910)
    if idx==0:
        # Keep north of the railway approaches, and leave the wild belt above the old byway untouched.
        far=poly([(597,240),(672,232),(754,239),(872,246),(958,246),(1030,233),(1104,211),(1190,365),(841,439),(580,439)])
        a=a.intersection(far)
    a=a.difference(rd.buffer(1280)).difference(rail.buffer(5800))
    loc=lambda x,y:local(idx,x,y)
    yard=soften(sh.Polygon([loc(x,y) for x,y in [(-38,-13),(-24,-25),(7,-23),(29,-15),(38,14),(11,24),(-22,19),(-35,14)]]),920)
    paths=trails(idx)
    lane=sh.union_all([l.buffer(w,quad_segs=5)for w,l in paths]+[yard])
    edge=soften(a,1870)
    # Headlands separate working land from the public lane. Long contour strips form irregular furlongs.
    work=edge.difference(lane.buffer(402))
    sh.prepare(a)
    work=work.difference(sh.union_all([sh.Point(x,y).buffer(975)for k,L in read('lens_points').items()for _,x,y,*_ in L if -553000<x<-370000 and 835000<y<894000 and sh.contains_xy(a,x,y)]))
    fields=[]
    for p in parts(soften(work,772)):
        if p.area<15100000:continue
        fields.append(p)
    return fields,lane,paths,yard
def evaluate():
    for idx in range(2):
        fields,lane,paths,yard=design(idx)
        print('Lots',idx,len(fields),'ha',round(sum(p.area for p in fields)/1e8,1),'farm',point(yard.centroid.coords[0]),'lane rail gap',int(lane.distance(rail)/100))
        print([(point(p.centroid.coords[0]),round(p.area/1e8,1))for p in fields])
        for k,(_,L) in enumerate(paths):
            q=list(L.coords);W=[(abs(level(*p)-level(*t))/dist(p,t),point(t)) for p,t in zip(q,q[1:])]
            print(k,round(L.length/100),round(max(W)[0],2),max(W)[1],round(dist(q[-1],q[-2])))


# Exact landscape triangles, including the diagonal. Visual soil and wheel ruts
# follow the collision surface instead of draping a planar decal over the hillside.
def tilemesh(geom,zlift):
    geom=geom.simplify(6,preserve_topology=True)
    l,b,r,t=geom.bounds
    ii,jj=np.meshgrid(np.arange(floor(l/800),ceil(r/800)),np.arange(floor(b/800),ceil(t/800)))
    a=np.stack([ii.ravel(),jj.ravel()],axis=1)*800
    A=np.concatenate([a[:,None,:]+[[0,0],[800,0],[800,800]],a[:,None,:]+[[0,0],[800,800],[0,800]]])
    tris=sh.polygons(A);sh.prepare(geom)
    touch=sh.intersects(geom,tris);keep=sh.contains(geom,tris)
    clip=sh.get_parts(sh.intersection(tris[touch&~keep],geom))
    clipped=sh.get_parts(sh.constrained_delaunay_triangles(clip[sh.area(clip)>1.]))
    def vertex(x,y):return [round(float(x),2),round(float(y),2),round(float(level(x,y)+zlift),2)]
    out=[[vertex(x,y)for x,y in a]for a in A[keep].tolist()]
    for tri in clipped[sh.area(clipped)>1.]:
        out.append([vertex(x,y)for x,y in list(tri.exterior.coords)[:3]])
    return out
def masks(geom):
    # Cover only the field interiors and the cartway. Merge contiguous 4 metre cells.
    x,y,X,Y=geom.bounds
    cells=400
    a,b=np.meshgrid(np.arange(floor(x/cells)-1,ceil(X/cells)+1),np.arange(floor(y/cells)-1,ceil(Y/cells)+1))
    occ=sh.contains_xy(geom.buffer(270),cells*a+200,cells*b+200)
    boxes=[]
    for j in range(len(b)):
        while occ[j].any():
            i=np.argmax(occ[j])
            p=i+1
            while p<occ.shape[1] and occ[j,p]:p+=1
            h=j+1
            while h<len(occ)and np.all(occ[h,i:p]):h+=1
            occ[j:h,i:p]=False
            l,r=int((p-i)*200),int((h-j)*200)
            boxes.append([int(a[j,i])*cells+l,int(b[j,i])*cells+r,l+3,r+3])
    return boxes
def sowrows(geom,deg,T,rng):
    # Small, tangent-aligned crop clusters within the working headlands.
    t=radians(deg);c=cos(t);s=sin(t)
    from shapely.affinity import rotate
    p=rotate(geom.buffer(-446),-deg,origin=(0,0))
    if p.is_empty:return
    l,b,r,h=p.bounds;sh.prepare(p)
    for i in np.arange(l,r,724):
        for j in np.arange(b,h,724):
            if not sh.contains_xy(p,i,j):continue
            x=i*c-j*s;y=i*s+j*c
            z=level(x,y)
            u=(level(x+331*c,y+331*s)-level(x-331*c,y-331*s))/662
            v=(level(x-331*s,y+331*c)-level(x+331*s,y-331*c))/662
            T.append([round(float(f),3) for f in (x,y,z-4,deg,rng.uniform(.967,1.034),len(T),degrees(atan(u)),-degrees(atan2(v,hypot(1,u))))])
def draw():
    plots=[];data={};tracks=[];boxes=[];seed={'Wheat':[],'Oats':[],'Rye':[]}
    rng=random.Random(631)
    for idx in range(2):
        fields,lane,paths,yard=design(idx)
        farm='Ridge'if idx==0 else 'Inlet'
        print('farm',farm,'lots',len(fields),'ha',round(sum(p.area for p in fields)/1e8,1))
        U=sh.union_all(fields+[lane])
        boxes+=masks(U)
        data[farm]={}
        for j,p in enumerate(fields):
            k=['Wheat','Stubble','Oats','Rye','Plough','Oats','Wheat','Rye','Stubble','Wheat','Oats','Plough'][(j+5*idx)%12]
            data[farm].setdefault(k,[]).extend(tilemesh(p,3.8))
            if k in seed:sowrows(p,{'Wheat':13,'Rye':98,'Oats':-18}[k],seed[k],rng)
            plots.append([farm,k,round(p.area/1e8,3),point(p.representative_point().coords[0])])
        data[farm]['Cart']=tilemesh(lane,5.1)
        rut=[]
        for w,L in paths:
            tracks.append([[round(x,2),round(y,2),round(level(x,y),2)]for x,y in L.coords])
            if w>=175:
                for s in (-1,1):rut.append(L.offset_curve(s*82).buffer(18))
        data[farm]['Rut']=tilemesh(sh.union_all(rut).difference(yard.buffer(-222)),6.1)
        print(farm,{k:len(v)for k,v in data[farm].items()},'rail',round(U.distance(rail)/100))
    print('crop blocks',[(k,len(v))for k,v in seed.items()],'masks',len(boxes))
    for k,obj in [('farm_surface',data),('farm_routes',tracks),('farm_crops',seed),('farm_lots',plots),('farm_masks',boxes),('farm_yards',yards)]:write(k,obj)


def detail_plan():
    rng=random.Random(632);margins={'Quickset':[],'Coppice':[],'Grasses':[]};fence={}
    for i,name in enumerate(('Ridge','Inlet')):
        fields,lane,paths,yard=design(i);rails0=[]
        F=sh.union_all(fields)
        # Keep verges short on blind bends and leave each access and turning circle free.
        allow=F.buffer(600).difference(F.buffer(77)).difference(lane.buffer(79)).difference(rd.buffer(1010)).difference(rail.buffer(5350))
        sh.prepare(allow)
        for j,(w,L) in enumerate(paths):
            for side in (-1,1):
                line=L.offset_curve(side*(w+169))
                pts=[];gap=rng.randint(0,12)
                for d in np.arange(600,line.length-440,265):
                    p=line.interpolate(d);x,y=p.coords[0]
                    if len(pts)>rng.randint(19,35)or not sh.contains_xy(allow,x,y) or (pts and dist(pts[-1][:2],(x,y))>306):
                        if len(pts)>3:rails0.append(pts)
                        gap=max(gap,rng.randint(5,18));pts=[]
                    if gap>0:gap-=1;continue
                    pts.append([round(x,2),round(y,2),round(level(x,y),2)])
                if len(pts)>3:rails0.append(pts)
        fence[name]=rails0
        for j,p in enumerate(fields):
            ring=p.buffer(216).exterior
            for d in np.arange(0,ring.length,169):
                x,y=ring.interpolate(d).coords[0]
                x+=rng.uniform(-92,92);y+=rng.uniform(-92,92)
                if not sh.contains_xy(allow,x,y)or density(x,y)<.22:continue
                k=rng.choices(['Quickset','Coppice','Grasses'],[.47,.16,.37])[0]
                s=rng.uniform(.52,.96)if k!='Grasses' else rng.uniform(.86,1.3)
                if k=='Coppice' and (lane.distance(sh.Point(x,y))<320 or rng.random()<.54):k='Quickset'
                margins[k].append([round(X,3)for X in [x,y,level(x,y)-5,rng.randrange(360),s]])
        print(name,len(rails0),'posts',sum(len(p)for p in rails0))
    write('farm_fence',fence);write('farm_hedge',margins)
    print([len(p) for p in margins.values()])

def turnaround():
    x,y,_=read('farm_routes')[15][0]
    circle=sh.Point(x-347,y-34).buffer(817,quad_segs=12)
    assert circle.distance(rail)>5800 and not circle.intersects(obstructions)
    write('farm_turn',[tilemesh(circle,7.3),masks(circle)])

if __name__=='__main__':
    # Regenerate the planting and mesh inputs from the stored pre-build W06 survey.
    # Existing scene packages are not overwritten by this offline stage.
    treeplan()
    draw()
    detail_plan()
    turnaround()

