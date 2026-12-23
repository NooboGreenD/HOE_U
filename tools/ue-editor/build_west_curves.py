"""Second skin of the western train. All meshes remain in original car coordinates."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build_et20_districts import materials,publish,report,s
from et_city import *
from et20_rooms import rooms
from build_et20 import gear
import hl01_engine

def shoe(m,k,c,size,r=20,n=7):
    # Horizontal rounded casting with a continuously rolled perimeter.
    x,y,z=c
    a,b,h=(v/2 for v in size)
    r=min(a,b,r)
    path=[]
    for i in range(4):
        for j in range(n+1):
            t=(i+j/n)*pi/2
            path.append((x+(a-r)*(1 if i in (0,3) else -1)+r*cos(t),y+(b-r)*(1 if i<2 else -1)+r*sin(t)))
    top=[(u,v,z+h) for u,v in path]
    base=[(u,v,z-h) for u,v in path]
    m.face(k,top,c)
    m.face(k,base,c)
    for i in range(len(path)):m.face(k,[base[i-1],top[i-1],top[i],base[i]],c)

def curved_pipe(m,k,pts,r,n=10):
    q=[pts[0]]
    def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        radius=min(3*r+15,math.dist(a,b)*.44,math.dist(b,c)*.44)
        if radius<1:continue
        u=mix(b,a,radius/math.dist(a,b))
        v=mix(b,c,radius/math.dist(b,c))
        for j in range(7):
            t=j/6
            q.append(mix(mix(u,b,t),mix(b,v,t),t))
    q.append(pts[-1])
    for a,b in zip(q,q[1:]):
        if math.dist(a,b)>.1:m.tube(k,a,b,r,r,max(10,n))

def eased_corners(m):
    # Split the long side faces BEFORE curving. Without this a four-vertex sill would
    # shrink along its full length. Clip both sides of each material seam identically.
    def split(q,k,t):
        lo,hi=[],[]
        for a,b in zip(q[-1:]+q[:-1],q):
            v,w=a[k]-t,b[k]-t
            if (v>0 and w<0) or (v<0 and w>0):
                u=v/(v-w)
                p=tuple(t if h==k else a[h]+u*(b[h]-a[h]) for h in range(3))
                lo.append(p)
                hi.append(p)
            if w<=0:lo.append(b)
            if w>=0:hi.append(b)
        return [v for v in (lo,hi) if len(v)>2]
    def bend(p):
        x,y,z=p
        u=max(0,abs(x)-2120)
        v=max(0,abs(y)-730)
        if not (u and v):return p
        tu=min(1.,u/170)
        tv=min(1.,v/170)
        return (math.copysign(2120+u*math.sqrt(1-.50*tv*tv),x),
                math.copysign(730+v*math.sqrt(1-.50*tu*tu),y),z)
    corners=Mesh(47)
    for k,(pos,n,sh,tris) in m.parts.items():
        keep=[]
        for tri in tris:
            q=[pos[i] for i in tri]
            if max(abs(p[0]) for p in q)<=2120 or max(abs(p[1]) for p in q)<=730:
                keep.append(tri)
                continue
            faces=[q]
            for a,h in [(0,2120),(1,730)]:
                low=min(p[a] for p in q)
                high=max(p[a] for p in q)
                for d in S:
                    for j in range(7):
                        t=d*(h+j*170/6)
                        if low<t<high:
                            faces=[f for poly in faces for f in (split(poly,a,t) if min(v[a] for v in poly)<t<max(v[a] for v in poly) else [poly])]
            for poly in faces:
                corners.face(k,[bend(v) for v in poly],None,sh[tri[0]])
        # Compact orphan vertices so the engine computes tight bounds.
        used=sorted({i for tri in keep for i in tri})
        ix={v:i for i,v in enumerate(used)}
        for part in (pos,n,sh):part[:]=[part[i] for i in used]
        tris[:]=[tuple(ix[j] for j in tri) for tri in keep]
    merge(m,corners)

def side_drive(m):
    # Two opposed crossheads per flank. The piston axis is outboard of the cylinders.
    for d in S:
        for sign in S:
            for h in (235,333):
                stroke(m,'Steel',(sign*374,d*931,h),(sign*826,d*931,h),11)
                stroke(m,'gold',(sign*374,d*943,h),(sign*826,d*943,h),5)
            for x in (375,821):
                stroke(m,'iron',(sign*x,d*930,213),(sign*x,d*930,353),14)
                stroke(m,'iron',(sign*x,d*830,284),(sign*x,d*932,284),19)
            for a,b,r,k in [(57,287,59,'iron'),(90,232,63,'copper'),(288,320,43,'gold'),(323,348,34,'iron')]:
                m.tube(k,(sign*a,d*930,284),(sign*b,d*930,284),r,r,22)
            curved_pipe(m,'gold',[(112*sign,d*931,341),(112*sign,d*931,461),(573*sign,d*881,461),(573*sign,d*842,376)],15)
        # Curved running boards over the two wheel groups leave the wheels exposed.
        for x,h in [(-1490,620),(1490,500)]:
            for k,off,r in [('iron',0,33),('gold',9,9)]:
                q=[(x-677+i*1354/22,d*(912+off),h-148+148*sin(i*pi/22)**.67) for i in range(23)]
                pipe(m,k,q,r)
        # Sheltered, rounded foot of the cab.
        curved_pipe(m,'copper',[(-2115,d*888,799),(-2115,d*888,1416),(381,d*888,1416),(381,d*888,804)],23)
    for sign in S:
        for h in (357,429):
            stroke(m,'Steel',(sign*639,-286,h),(sign*926,-286,h),7)
        stroke(m,'iron',(sign*684,-289,355),(sign*684,-459,213),15)
    for z,b,t in [(1854,1714,36),(1885,1750,34),(1910,1710,19),(1930,1661,21),(1946,1589,16),(1959,1510,16),(1972,1387,13),(1985,1179,13),(1996,965,10)]:
        shoe(m,'copper' if z in (1885,1959) else 'iron',(-527,0,z),(2180-(1750-b)*.68,b,t),254)
    shoe(m,'iron',(2352,0,320),(241,1745,73),105)
    for x in (-1880,-1302,-726,-141,356):
        for d in S:
            curved_pipe(m,'gold',[(x-166,d*894,1374),(x-194,d*894,1427),(x-194,d*650,1514)],13)

def finish(r):
    # Scope the rounded elbows to the west assembly only, including the boiler feeds.
    import et_city
    a,b=hl01_engine.pipe,et_city.pipe
    hl01_engine.pipe=et_city.pipe=curved_pipe
    try:
        if r=='Library':
            m,c=rooms(r,True)
            stores(m,c,r)
        else:m,c=city(r)
    finally:hl01_engine.pipe,et_city.pipe=a,b
    if r=='HL01':side_drive(m)
    else:
        for d in S:
            for z,k,radius in [(761,'copper',16),(795,'gold',8)]:
                curved_pipe(m,k,[(-2271,d*667,z),(-2271,d*898,z),(2271,d*898,z),(2271,d*667,z)],radius)
        for side in S:
            for k,h in [('iron',771),('gold',790)]:
                stroke(m,k,(side*2271,-670,h),(side*2271,670,h),12)
    if r in ('Hall','Commons'):
        for z,h in ((2529,39),(2567,35),(2591,21)):
            shoe(m,'copper' if z==2529 else 'iron',(2146,505,z),(1104,727-(z-2529),h),151)
    eased_corners(m)
    publish('Arc_'+r+'_Hull',m)
if __name__=='__main__':
    materials()
    for r in ['HL01','Library','Tender']+[k for k in roles if k!='Library']:finish(r)
    (s/'arc.json').write_text(json.dumps(report,indent=2))
