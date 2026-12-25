"""Generate earth on the exact West heightfield and clipped rings around existing PCG roots."""
from plan_w06_watch import *
from shapely import get_parts
wall=[site(v) for v in read('approach')['wall']]
zone=Polygon(wall).buffer(-.6).difference(Point(0,0).buffer(183,quad_segs=96))
for sign in [-1,1]:
    zone=zone.union(Point(sign*243,0).buffer(81).intersection(box(-337,-64,337,72)))
zone=zone.difference(Point(0,0).buffer(183,quad_segs=96)).buffer(0)

zfun,x0,y0,step=terrain()
C=(-496877,995104)
def z(x,y):return float(zfun(C[0]+x*100,C[1]+y*100))
def write(name,d):(src/(name+'.json')).write_text(json.dumps(d,separators=(',',':')))
def triangles(area):
    x,y,X,Y=area.bounds
    a,b=(x0-C[0])/100,(y0-C[1])/100
    d=step/100
    I,J=np.meshgrid(np.arange(floor((x-a)/d),ceil((X-a)/d)),np.arange(floor((y-b)/d),ceil((Y-b)/d)))
    u=a+d*I.flatten();v=b+d*J.flatten()
    pts=np.stack([np.stack([u,v],axis=1),np.stack([u,v+d],axis=1),np.stack([u+d,v+d],axis=1),np.stack([u+d,v],axis=1)],axis=1)
    orig=g.polygons(pts[:,[0,1,2,2,3,0]].reshape(-1,3,2))
    cut=g.get_parts(g.intersection(orig,area))
    faces=g.get_parts(g.constrained_delaunay_triangles(cut[g.area(cut)>.0005]))
    return g.get_coordinates(faces[g.area(faces)>.0001]).reshape(-1,4,2)[:,:3]
def mesh(area,name,up):
    rows=[]
    for tri in triangles(area):
        q=[(x*100,y*100,z(x,y)+up) for x,y in tri]
        if min(t[2] for t in q)>-4260:rows.append(q)
    print(name,len(rows))
    write(name,rows)
fort=loop(Polygon([(-32.3,-72.35),(-.6,-75),(41.1,-65.9),(41.1,-22.6),(36.1,12.6),(29.9,32.1),(-31.9,32.1)]),*site(K),24)
streets=union_all([LineString(q).buffer(w+.16) for kind,q,w in read('clear_lines') if len(q)>1])
front=loop(box(-36,-16,36,14),*site((-479839,984517)),58)
avoid=union_all([fort.buffer(.85),front,streets]+[footprint(live[k]).buffer(.18) for k in town if k in live and not k.startswith(('L1_Tavern','L1_Keep'))])
def roots():
    mask=read('civicplants');seeds=[];remove=Counter()
    for k in ['Conifers','Thorn']:
        omit=set(mask[k]['omit']);old=len(omit)
        for i,p in enumerate(struct.iter_unpack('<ffff',(src/(k+'.scroll')).read_bytes())):
            if i in omit:continue
            q=Point(site(p))
            if not zone.contains(q):continue
            big=k=='Conifers'
            if q.distance(fort)<1.02 or q.distance(front)<.76:
                omit.add(i);remove[k]+=1;continue
            seeds.append((q.x,q.y,1.52 if big else .94,k))
        mask[k]['omit']=sorted(omit);mask[k]['count']-=len(omit)-old
    write('soil_mask',mask)
    unique=set();blocked=[]
    for file in list(src.glob('soil_at?.json'))+list(src.glob('soil_play?.json'))+[src/'soil_live.json']:
        data=json.loads(file.read_text())
        for k,items in data.items():
            if 'PCGRuntime' not in k or not any(t in k for t in ['Shrub','Sapling','Spruce','Oak_']):continue
            for p in items:
                x,y=site(p)
                if not zone.contains(Point(x,y)) or (round(x,1),round(y,1)) in unique:continue
                unique.add((round(x,1),round(y,1)))
                if avoid.distance(Point(x,y))<.32:
                    blocked.append(p[:2]);continue
                seeds.append((x,y,1.09,'runtime'))
    write('soil_blocked',blocked)
    print('plants',Counter(q[-1] for q in seeds),'inside building',remove)
    return seeds
def garden():
    seeds=roots()
    permitted=zone.difference(avoid)
    discs=union_all([Point(x,y).buffer(r+.39,quad_segs=5) for x,y,r,_ in seeds]).buffer(-.39,quad_segs=4)
    poly=discs.intersection(permitted).buffer(-.22).buffer(.22).simplify(.065,preserve_topology=True)
    beds=[];rings=[]
    for b in get_parts(poly):
        if b.area<.65 or not any(b.contains(Point(x,y)) for x,y,*_ in seeds):continue
        beds.append(b)
        for ring in [b.exterior,*b.interiors]:
            if ring.length<1.8:continue
            n=ceil(ring.length/.78)
            points=[ring.interpolate(i/n,normalized=True)for i in range(n)]
            rings.append([[q.x*100,q.y*100,z(q.x,q.y)] for q in points])
    union=union_all(beds)
    covered=[p for p in seeds if union.covers(Point(*p[:2]))]
    print('beds',len(beds),round(union.area),'covered',len(covered),'skipped',[(round(x),round(y),k)for x,y,r,k in seeds if not union.covers(Point(x,y))][:9])
    write('soil_rings',rings)
    write('soil_roots',seeds)
    mesh(union,'soil_beds',9.4)
if __name__=='__main__':
    mesh(zone,'soil_town',1.18)
    garden()

