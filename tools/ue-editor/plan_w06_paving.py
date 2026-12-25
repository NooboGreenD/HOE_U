"""Fit two paving materials to the W06 terrain and cut out the live buildings."""
from plan_w06_clear import *
import shapely as g
import numpy as np
import heapq, random, struct
live.update(read('road_moves'))
places={k:footprint(v) for k,v in live.items() if fixed(k)}
def union(items):
    return g.union_all(list(items),grid_size=.005)
def blocks():
    for k,b in places.items():
        if k.startswith('W06_Yard_'):
            # The centre of a courtyard is a tiled passage between its two raised beds.
            p,t=live[k][:2]
            for y in [-2.32,2.32]:
                yield translate(rotate(box(0,y-.99,4.42,y+.99),t,origin=(0,0)),*site(p))
        elif 'Rookery' in live[k][4]:yield b.buffer(-.44)
        elif k.startswith('W06_Infill'):yield b.buffer(-.61)
        elif k=='W06_AdventurersHall':yield b.buffer(-1.6)
        else:yield b
revision=(src/'road_facilities.json').exists() and (src/'clear_wings.json').exists()
fixtures=[]
if revision:
    for k,points in read('road_facilities').items():
        if k.startswith('AirMast'):
            fixtures.append(g.MultiPoint(points).convex_hull.buffer(1.05))
    for k,(_,i,s,span,legs) in read('clear_wings').items():
        p,t=live[k][:2];a,b=[(320,234),(390,302),(444,355)][i//4]
        for hand,length in legs:
            wing=box(hand*(a-span)/100,s*b/100,hand*a/100,s*(b+length)/100)
            fixtures.append(translate(rotate(wing,t,origin=(0,0)),*site(p)).buffer(.4))
    for x,y,z,t in read('clear_beds'):
        fixtures.append(translate(rotate(box(-2.04,-.95,2.04,.95),t,origin=(0,0)),x,y))
hard=union(list(blocks())+fixtures)
extras=[]
for kind,line,w in segments:
    if kind not in ('bend','net'):continue
    obstacles=union(fixtures+[places['W06_Fishers000'],places['W06_Fishers001']])
    for sub in g.get_parts(line.difference(obstacles.buffer(.45))):
        if sub.length>.85:extras.append([kind,list(sub.coords),w])
entry=read('approach')['road'][:-5]
entry+=[[*xy('harbour',x,y),height('harbour',x,y)+dz] for x,y,dz in [(.65,-295.88,10),(.24,-293.66,7),(0,-291.44,5),(0,-289.55,4.25)]]
edges=[]
for p,q in zip(entry,entry[1:]):
    x,y=site(p);X,Y=site(q);d=hypot(X-x,Y-y)
    if not edges:edges.append([(x+(y-Y)*t/d,y+(X-x)*t/d) for t in [-4.05,4.05]])
    edges.append([(X+(y-Y)*t/d,Y+(X-x)*t/d) for t in [-4.05,4.05]])
roadcut=Polygon([p for p,q in edges]+[q for p,q in edges[::-1]]).buffer(0)
guild=[(-31+4.5*t*t*(3-2*t),-315.86+30.46*t) for t in np.linspace(0,1,29)]
hold=union([roadcut]+[LineString(p).buffer(w,cap_style='flat') for _,p,w in extras])
# Stop at the inside face of the wall and the city-side coping of the promenade.
wall=[site(v) for v in read('approach')['wall']]
zone=Polygon(wall).buffer(-4).difference(Point(0,0).buffer(184,quad_segs=96))
for sign in [-1,1]:
    zone=zone.union(Point(sign*243,0).buffer(81).intersection(box(-337,-64,337,72)))
zone=zone.difference(Point(0,0).buffer(184,quad_segs=96)).buffer(0)
garden=union([p for k,p in places.items()if k.startswith(('W06_Planter','W06_Yard_','W06_UpperStreet'))])
def grid(shape):
    g.prepare(shape)
    return g.contains_xy(shape,np.arange(-440,441)[None,:],np.arange(-435,96)[:,None])
blocked=grid(hard.buffer(1.13))|~grid(zone.buffer(2))
comfort=grid(hard.buffer(2.6))
inside=grid(hard.buffer(.69))
def cell(x,y):return round(x)+440,round(y)+435
def ok(x,y):return 0<=x<881 and 0<=y<531 and not blocked[y,x]
def snap(p):
    x,y=cell(*p)
    if ok(x,y):return x,y
    return min(((a,b) for a in range(x-12,x+13)for b in range(y-12,y+13) if ok(a,b)),key=lambda t:(t[0]-x)**2+(t[1]-y)**2,default=None)
def walk(a,b):
    if not a or not b or a==b:return []
    X,Y=b;pool=[(0,0,a)];parents={a:None};cost={a:0}
    while pool and len(cost)<29000:
        _,c,p=heapq.heappop(pool)
        if c>cost[p]:continue
        x,y=p
        if p==b:
            path=[]
            while p:
                path.append((p[0]-440,p[1]-435));p=parents[p]
            return list(LineString(path[::-1]).simplify(.54).coords)
        for i,j,w in ((1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(-1,1,1.414),(1,-1,1.414),(-1,-1,1.414)):
            u,v=x+i,y+j
            if not ok(u,v):continue
            if i*j and (inside[y,u] or inside[v,x]):continue
            d=c+w*(1.72 if comfort[v,u] else 1.)
            if d>=cost.get((u,v),1e9):continue
            cost[u,v]=d;parents[u,v]=p
            heapq.heappush(pool,(d+hypot(X-u,Y-v),d,(u,v)))
    return []
lines=[]
def connect(kind,pts,width,step):
    curve=LineString(pts)
    stops=[snap(curve.interpolate(t,normalized=True).coords[0]) for t in np.linspace(0,1,ceil(curve.length/step)+1)]
    for a,b in zip(stops,stops[1:]):
        p=walk(a,b)
        if len(p)<2:continue
        for _ in range(2):
            if len(p)>2:
                smooth=[p[0]]+[(.16*x+.68*y+.16*z,.16*i+.68*j+.16*k) for (x,i),(y,j),(z,k) in zip(p,p[1:],p[2:])]+[p[-1]]
                if not g.dwithin(LineString(smooth),hard,.99):p=smooth
        if g.dwithin(LineString(p),hard,.55):continue
        if LineString(p).length<step*2.7:lines.append([kind,p,width])
for k,l,w in segments:
    if k in ('ring0','ring1','high','yard'):connect(k,l.coords,w,29 if k!='yard' else 42)
    if k=='quarter' and l.distance(hard)>1:lines.append([k,list(l.coords),w])
connect('axis',[(0,-287),(0,-185)],2.8,24)
connect('mast',[(-269,-101),(-278,-106),(-286,-97)],1.75,16)
for a in [20,49,76,102,131,160]:
    connect('quay',[polar(185,a),polar(287,a)],1.9,27)
for a,s in districts:connect('trade',[polar(287,a),polar(305,a)],2.,24)
for k,(p,t,lo,hi,n) in read('road_town').items():
    if 'Close' in k:
        a,b=plan['houses'][int(k[-3:])][-2:]
        if k in read('road_moves'):a,b=0.,site(p)[1]
        d=hi[0]/100-.24
    elif k.startswith('W06_Infill'):
        a,b=read('lofts')[int(k[-2:])][-2:];t+=90;d=hi[1]/100-.38
    else:continue
    x,y=site(p)
    connect('door',[(x+d*cos(radians(t)),y+d*sin(radians(t))),(a,b)],1.25,22)
print('paths',len(lines),flush=True)
paths=union(LineString(p).buffer(w,quad_segs=3) for _,p,w in lines)
paths=paths.buffer(.4).buffer(-.4).simplify(.14).difference(hard.buffer(.16))
avenue=LineString(guild).buffer(3.55,cap_style='flat')
apron=Polygon([(-4.05,-289.55),(4.05,-289.55),(5.5,-287),(-5.5,-287)])
paths=union([paths,avenue,apron])
lines.append(['guild',guild,3.55])
pad=union([paths,hold])
free=zone.difference(union([pad.buffer(2),hard.buffer(2),garden.buffer(1)]))
g.prepare(free)
q=random.Random(7412);beds=[]
for i in range(2400):
    t=q.uniform(6,174);r=q.uniform(195,387)
    x,y=polar(r,t)
    if not free.contains(Point(x,y)) or any(hypot(x-X,y-Y)<38 for X,Y,*_ in beds):continue
    if abs(x)<14 and y<-267:continue
    z=height('harbour',x,y)
    if z<-4240 or max(abs(height('harbour',x+a,y+b)-z) for a in [-2,2]for b in [-2,2])>6:continue
    beds.append((x,y,z,90-t+q.uniform(-11,11)))
    if len(beds)==46:break
if revision:beds=read('clear_beds')
flowers=union(translate(rotate(box(-2.04,-.95,2.04,.95),a,origin=(0,0)),x,y)for x,y,z,a in beds)
# Road, threshold and court share edges, not coplanar faces. Keep the existing
# causeway, harbour paths and terraces above their own foundations.
excluded=union([garden,hold,flowers]+[b.buffer(-.6) for k,b in places.items() if k in town and not loose(k) and b.area>24])
slab=zone.difference(excluded)
if revision:slab=slab.difference(union(t.buffer(-.63) for t in fixtures[2:2+sum(len(v[-1])for v in read('clear_wings').values())]))
if revision:
    from w06_edging import borders
    slab=borders(live,zone,paths,hold,beds,places)
main=slab.intersection(paths)
patio=slab.difference(paths)
print('areas',round(main.area),round(patio.area),len(beds),flush=True)
def dump(name,d): (src/(name+'.json')).write_text(json.dumps(d))
dump('clear_lines',lines);dump('clear_beds',beds)
dump('clear_extras',extras)
dump('clear_entry',dict(road=entry,guild=guild))

# Subdivide on actual eight-metre landscape diagonals, not a flat floating plane.
with (src.parent/'Sea/Landscape.raw').open('rb') as f:
    nx,ny,x0,y0,step,_,z0,dz=struct.unpack('<ii6d',f.read(56))
    h=np.fromfile(f,'<u2').reshape(ny,nx)
cx,cy=-496877,995104
def elevation(u,v):
    X=(u*100+cx-x0)/step;Y=(v*100+cy-y0)/step
    i=X.astype(int);j=Y.astype(int);a=X-i;b=Y-j
    return z0+dz*(h[j,i]*(1-np.maximum(a,b))+h[j+1,i+1]*np.minimum(a,b)+h[j+1,i]*np.maximum(0,b-a)+h[j,i+1]*np.maximum(0,a-b))
I,J=np.meshgrid(np.arange(-57,57),np.arange(-55,12))
u=I.flatten()*8-cx%800/100;v=J.flatten()*8-cy%800/100
gridxy=np.stack([np.stack([u,v],axis=1),np.stack([u,v+8],axis=1),np.stack([u+8,v+8],axis=1),np.stack([u+8,v],axis=1)],axis=1)
tiles=g.polygons(gridxy[:,[0,1,2,2,3,0]].reshape(-1,3,2))
def triangle_mesh(area,layer):
    chunks=[]
    # Clip locally to limit polygon overlay work around the city perimeter.
    for i in range(-5,5):
        for j in range(-5,1):
            a,b=i*96,j*96
            mask=(u>=a)&(u<a+96)&(v>=b)&(v<b+96)
            local=g.clip_by_rect(area,a-1,b-1,a+105,b+105)
            if local.is_empty:continue
            local=g.make_valid(local)
            pieces=g.intersection(tiles[np.repeat(mask,2)],local,grid_size=.01)
            parts=g.get_parts(pieces)
            parts=parts[g.area(parts)>.012]
            tri=g.get_parts(g.constrained_delaunay_triangles(parts))
            if len(tri)==0:continue
            tri=tri[g.area(tri)>.003]
            xy=g.get_coordinates(tri).reshape(-1,4,2)[:,:3]
            x,y=xy[:,:,0],xy[:,:,1]
            z=elevation(x,y)
            keep=(z.min(axis=1)>-4250)&(np.ptp(z,axis=1)<158)
            tri=np.stack([x*100,y*100,z+layer],axis=2)[keep]
            if len(tri):chunks.append(tri)
    return np.vstack(chunks)
rows=[]
for kind,mesh in [('Setts',triangle_mesh(patio,2.45)),('Way',triangle_mesh(main,4.25))]:
    # Geometry Script expects clockwise faces viewed from above.
    a,b=mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]
    flip=a[:,0]*b[:,1]-a[:,1]*b[:,0]>0
    mesh[flip]=mesh[flip,::-1,:]
    print(kind,len(mesh),flush=True)
    for i,t in enumerate(np.array_split(mesh,15)):
        name=kind+str(i)
        t.astype('<f4').tofile(src/(name+'.tri'))
        rows.append(name)
dump('clear_paving',rows)
