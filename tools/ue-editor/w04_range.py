"""External geometry clipper and height planning for the W04 demesne."""
from w04_plan import *
from w04_domain import *
from collections import defaultdict
C=sites['C']=read('castle_grid')[0]
def grid_at(name,limits,vals):
    X,Y,U,V=limits
    grid=[[vals.get((x,y),round(ground(x,y),3))for x in range(X,U+1,800)]for y in range(Y,V+1,800)]
    d=dict(grid=grid,origin=C,x=X,y=Y)
    save(name,d)
    return heightmap(d)
def section():
    rows=read('rock_before')
    pts=[];gaps=[];height={}
    for x,y,z,k in rows:
        a,b=local('C',x,y)
        r,t=radial(a,b);r/=outline(1,t)
        if r<173 and not k.startswith('Landscape'):gaps.append((round(r),round(a),round(b)))
        if k.startswith('Landscape'):height[x,y]=z
        if r>=153:continue
        if not k.startswith('Landscape'):continue
        target=-152+max(0,r-47)*.37
        if r>139:target+=(r-139)*.52
        to=round(min(z,C[2]+100*target),3)
        if z-to>1:
            pts.append([x,y,to,z])
            assert abs(ground(x,y)-z)<.5
    print(len(pts),min(gaps,default=0),len(gaps),min(z for x,y,z,_ in pts),max(old-z for x,y,z,old in pts))
    print('range',[(min(p),max(p))for p in zip(*pts)])
    h=grid_at('bowl',(-2376000,-864000,-2240000,-758400),height)
    for r in [128,138,150,165]:
        zz=[h(*polar(r,i*.01,0)[:2]) for i in range(629)]
        print(r,min(zz),max(zz))
    save('bench_cut',pts)


def tor():
    q=random.Random(7411);out=[]
    for X,Y,H,w in [(-286,112,25,30),(-238,104,48,39),(-192,119,38,38),(-148,123,46,43),(-84,126,37,48),(-11,146,34,41),(46,145,41,32),(96,157,49,35),(146,171,31,42),(197,178,27,42),(228,164,22,23),(104,215,19,30),(-52,191,24,33),(-194,174,21,42)]:
        for i in range(34):
            a=2.402*i+q.random()*.38;v=(i/35)**.68
            x=X+cos(a)*w*v*1.35;y=Y+sin(a)*w*v
            if (x>-152 and y<95)or(x>178 and y<145):continue
            R=q.uniform(.68,1.33)*(1.-v*.79)
            h0=h("C",x,y);ht=H*R
            width=w*R*q.uniform(.26,.58)
            out.append([x,y,h0,width,ht,q.uniform(.02,.42)])
    save('fangs',out)
    print('spurs',len(out),max(v[2]+v[4]for v in out))


def land():
    import plan_w06_farm as fn
    from shapely.affinity import rotate
    fn.level=ground
    def worldgeom(shape):
        return g.transform(shape,lambda x,y:point('C',x,y),interleaved=False)
    def loc(shape):
        return g.transform(shape,lambda x,y:local('C',x,y),interleaved=False)
    farm=g.Polygon([(-1158,-777),(-847,-968),(-465,-1079),(-149,-1171),(138,-1112),(497,-1006),(778,-926),(619,-536),(466,-619),(333,-756),(87,-781),(-101,-680),(-428,-440),(-599,-344),(-797,-358)])
    extent=worldgeom(farm.buffer(520)).envelope
    forb=g.union_all([loc(obj.intersection(extent)).buffer(gap)for obj,gap in [(water,73),(roads,22),(tracks,121)]])
    boulders=[g.Point(*local('C',x,y))for x,y,z,k in read('c1_plots') if not k.startswith('Landscape')and local('C',x,y)[1]<-300]
    avoid=g.union_all(boulders).buffer(15).union(forb)
    farm=farm.difference(avoid).buffer(-20).buffer(16)
    q=random.Random(74102)
    # A winding haul road with three manorial farms and secondary field entrances on both sides.
    trunk=fn.roundline([(-1072,-785),(-860,-714),(-701,-665),(-575,-676),(-407,-776),(-301,-866),(-123,-897),(59,-948),(256,-901),(415,-835),(528,-770),(644,-698),(763,-680)])
    trunk=g.LineString(trunk)
    paths={'Sheaves':trunk}
    yards=[];pads=[]
    for offset in (-751,-196,448):
        p0=trunk.interpolate(trunk.project(g.Point(offset,{-751:-686,-196:-889,448:-813}[offset])))
        a=trunk.interpolate(trunk.project(p0)-12)
        ang=degrees(atan2(p0.y-a.y,p0.x-a.x))
        pads.append(rotate(g.box(p0.x-43,p0.y-34,p0.x+43,p0.y+34),ang,origin=p0))
        yards.append([p0.x,p0.y,h('C',p0.x,p0.y),ang])
    save('granges',yards)
    south=fn.roundline([(637,-291),(664,-291),(694,-286),(720,-300),(754,-321),(783,-309)])
    paths['Sacks']=g.LineString(south)
    cuts=[trunk.buffer(3.21),*pads]
    for i,(x,y) in enumerate([(-943,-745),(-836,-707),(-648,-680),(-520,-705),(-345,-840),(-92,-908),(97,-937),(269,-901),(397,-839),(546,-763)]):
        p=trunk.interpolate(trunk.project(g.Point(x,y)))
        dx=q.uniform(-.27,.14)
        line=g.LineString([(p.x+t*dx+12*sin(t*.014),p.y+t) for t in range(-590,601,10)])
        margin=farm.buffer(-6)
        for seg in g.get_parts(line.intersection(margin)):
            if seg.length>61 and seg.distance(p)<.12:
                paths['Furrow%d'%i]=seg;cuts.append(seg.buffer(1.951))
    paddocks=sorted([f.buffer(-6).buffer(5)for f in g.get_parts(farm.difference(g.union_all([v.buffer(11)for v in cuts]))) if f.area>1600],key=lambda v:v.centroid.x)
    # Fallow margins are kept narrow to avoid unnaturally wide bare verges.
    full=g.union_all([p.buffer(8).intersection(farm).difference(g.union_all(cuts).buffer(1.45)) for p in paddocks])
    paddocks=sorted([f.buffer(-4).buffer(4)for f in g.get_parts(full) if f.area>1500],key=lambda v:v.centroid.x)
    print('plots',len(paddocks),sum(v.area for v in paddocks),yards,flush=True)
    lanes0={};drove=[];rut=[]
    for key,line in paths.items():
        w=2.78 if key in ['Sacks','Sheaves'] else 1.33
        if key=='Sacks':w=3.12
        drove.append(line.buffer(w))
        rut.extend([line.offset_curve(t).buffer(.171)for t in (-.858,.858)])
        line=g.segmentize(line,1.14)
        lanes0[key]=[[round(x,3),round(y,3),h('C',x,y)]for x,y in line.coords]
    # The last metres on the loading side cross the stone crest, with its own collision.
    lanes0['Sacks']=[v for v in lanes0['Sacks'] if radial(*v[:2])[0]/outline(1,radial(*v[:2])[1])>165]
    save('cartways',lanes0)
    grain=defaultdict(list);surfaces=defaultdict(list)
    for i,p in enumerate(paddocks):
        k=['Rye','Stubble','Wheat','Oats','Plough','Oats','Rye','Wheat','Wheat','Stubble','Rye','Plough','Oats'][i%13]
        p=worldgeom(p);surfaces[k].append(p)
        if k in ('Wheat','Rye','Oats'):
            values=[]
            fn.sowrows(p,dict(Wheat=13,Rye=98,Oats=-18)[k],values,q)
            grain[k].extend([v[:5]+v[6:] for v in values])
    save('seed_Sheaves',grain)
    print('grains',[(k,len(v))for k,v in grain.items()],flush=True)
    works=g.union_all([trunk.buffer(3.18),*drove])
    surf={k:g.union_all(v)for k,v in surfaces.items()}
    surf.update(Cart=worldgeom(g.union_all([*drove,*pads])),Rut=worldgeom(g.union_all(rut)))
    exclusion=worldgeom(g.union_all([farm,works.buffer(3),g.Polygon([polar(171,tval(j),0)[:2]for j in range(N)]),g.union_all([g.Point(x,y).buffer(w*1.12+2)for x,y,z,w,H,d in read('fangs')])]))
    g.prepare(exclusion)
    out={}
    for k,v in read('seed_Orchards').items():
        out[k]=[p for p in v if not g.contains_xy(exclusion,p[0],p[1])]
    save('seed_Demesne',out);save('acre_mask',fn.masks(exclusion))
    print('filtered',sum(map(len,out.values())),flush=True)
    for k,v in surf.items():
        out=fn.tilemesh(v,8.48 if k=='Rut' else 6.37 if k=='Cart'else 6.34)
        save('strip_'+k,out)
        print(k,len(out),flush=True)
    save('strip_info',{k:round(v.area/1e8,2)for k,v in surf.items()})


def edge():
    q=random.Random(9267155)
    pts=defaultdict(list)
    rows=read('c1_plots')+read('rock_before')
    vals={(x,y):z for x,y,z,k in rows if k.startswith('Landscape')}
    avoid=[g.Point(x,y)for x,y,z,k in rows if not k.startswith('Landscape')]
    mask=read('acre_mask')
    clear=g.union_all([g.box(x-a,y-b,x+a,y+b) for x,y,a,b in mask]).buffer(501)
    clear=g.union_all([clear,g.union_all(avoid).buffer(1760)])
    g.prepare(clear)
    tile=clear.envelope.buffer(18800)
    margin=roads.intersection(tile).buffer(1520).union(water.intersection(tile).buffer(3380))
    g.prepare(margin)
    bins=defaultdict(list)
    for i in range(268):
        j=q.uniform(6,231)
        x,y,_=polar(q.uniform(173,209),tval(j),0)
        if i>139:
            x=q.uniform(-1110,630)
            y=q.choice([-727+sin(.007*x)*140,-806+cos(.009*x)*230,-981+sin(.008*x)*147])
        for k in range(47):
            a=x+q.gauss(0,14.4);b=y+q.gauss(0,13.2)
            X,Y=point('C',a,b)
            if not inzone(X,Y) or g.contains_xy(clear,X,Y)or g.contains_xy(margin,X,Y):continue
            if i>=140 and clear.distance(g.Point(X,Y))>3500:continue
            if i<140 and (a>1060 or b< -612):continue
            typ=q.choices(['Oaks','Alders','Hazel','Briar','Grass','Shale','Bent'],weights=[11,11,15,12,23,9,13])[0]
            islarge=typ in ['Oaks','Alders','Hazel']
            if islarge:
                u,v=int(a//7),int(b//7)
                if any(hypot(a-p,b-r)<6.31 for dx in [-1,0,1]for dy in [-1,0,1]for p,r in bins[u+dx,v+dy]):continue
                bins[u,v].append((a,b))
            z=ground(X,Y)
            pts[typ].append([round(float(f),3) for f in (X,Y,z-(24 if islarge else 3),q.uniform(0,360),q.uniform(.58,1.1),0.,0.)])
    save('seed_Fringes',pts)
    print({k:len(v)for k,v in pts.items()})


def barnyards():
    for k,(x,y,z,t) in enumerate(read('granges')):
        a,b=point('C',x,y)
        X,Y=int(a//800)*800,int(b//800)*800
        grid_at('croft%d'%k,(X-8000,Y-8000,X+8000,Y+8000),{})
    path=read('cartways')
    p0=path['Sacks'][-1]
    path['LoadRoad']=[p0]+[ring(0,i) for i in range(36,9,-1)]
    save('cartways',path)

