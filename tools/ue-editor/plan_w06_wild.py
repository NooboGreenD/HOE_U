"""Sampling for West W06 only. Project earthworks and all distances in cm."""
from plan_w06_fen import *
from shapely.affinity import translate
import sys
def saved(k):return json.loads((src/(k+'.json')).read_text())
def store(k,v):(src/(k+'.json')).write_text(json.dumps(v,separators=(',',':')))
q=random.Random(606265)
sources=defaultdict(list)
live=saved('wild_live')
reef=g.Point(*sites['harbour'][:2]).buffer(98000)
protect=[reef,mask,g.Point(*sites['ford'][:2]).buffer(41200)]
for k in ['marsh','eastbank']:
    X,Y,*_=sites[k]
    for a,b in saved('fen_walks')[k]:
        protect.append(translate(g.LineString([a[:2],b[:2]]),X,Y).buffer(258))
    for j in ('marsh','eastbank'):
        if k!=j:continue
        for key,row in live.items():
            if key.startswith('W06_'+k+'_Lodge'):protect.append(g.Point(*row[0][:2]).buffer(692))
    protect.append(translate(g.box(-2390 if k=='marsh' else -3860,870,-620 if k=='marsh' else -2140,2330),X,Y))
    for y in ([-3520,-165,3470] if k=='marsh' else [-3150,-350,2260,3550]):
        X0=X+(-2080+y*.068 if k=='marsh' else -3080-y*.328)
        protect.append(g.box(X0-220,Y+y-293,X0+785,Y+y+293))
    protect.append(g.LineString([(X+(-2080+y*.068 if k=='marsh' else -3080-y*.328),Y+y)for y in [-3800,3920]]).buffer(320))
avoid=g.union_all(protect)
g.prepare(avoid)
def ok(x,y):return inside(x,y) and not g.contains_xy(avoid,x,y)
def push(k,x,y,h,s,yaw=None):
    if not ok(x,y):return
    sources[k].append([round(x,2),round(y,2),round(h,2),round(q.uniform(-180,180) if yaw==None else yaw,1),round(s,3)])
def streams():
    for i,site in [(37,'marsh'),(38,'eastbank'),(40,None),(39,None)]:
        path=np.array(routes['rivers'][i]);lens=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1))]
        for d in np.arange(3300,lens[-1]-2600,202 if site else 411):
            j=np.searchsorted(lens,d)
            P=path[j-1];D=path[j]-P
            x,y,z=P+D*(d-lens[j-1])/(lens[j]-lens[j-1])
            if not ok(x,y) or z<-4480:continue
            local=site and hypot(x-sites[site][0],y-sites[site][1])<30700
            tail=i==37 and y>912000
            grove=i==40 and y>874000
            if not (local or tail or grove) and q.random()>.13:continue
            a=atan2(D[1],D[0]);f=sin(a);v=cos(a)
            for s in (-1,1):
                def to(t,r):return x+v*t-f*s*r,y+f*t+v*s*r
                if ground(x,y)>z-21:continue
                edge=next((r for r in range(200,3400,65)if ground(*to(0,r))>z+1),None)
                if edge==None or edge<641:continue
                flow=sin(.0017*d+.81*s)+sin(d*.00068+4*s)+sin(d*.0041)
                # Cross-bank strands anchored on both dry and wet sides of the actual cut.
                for k,off,w,lo,hi,sink in [
                    ('Boulders',65,1.05,.68,1.48,24),('Mossrock',337,.85,.67,1.53,19),
                    ('Rush',145,.96,.8,1.52,6),('Damp',650,.81,.82,1.47,5),
                    ('Floats',-198,.39,.61,1.26,1),('Clumps',928,.62,.58,1.3,9),
                    ('Deadfall',472,.071,.54,1.43,8)]:
                    if q.random()>w*(.79+.25*flow)*(1 if local else .52):continue
                    r=edge+off+q.uniform(-114,107)
                    u,b=to(q.uniform(-123,123),r)
                    h=ground(u,b)
                    if abs(h-z)>320:continue
                    if k=='Floats':
                        if h>=z-17:continue
                        h=z+4
                    if k=='Rush' and h<z-45:continue
                    if k=='Boulders':h=max(h,z-14)
                    push(k,u,b,h-sink,q.uniform(lo,hi),degrees(a)+q.uniform(-38,38))
                if (tail or grove) and q.random()<.54:
                    u,b=to(q.uniform(-340,340),edge+q.uniform(1030,9000))
                    h=ground(u,b)
                    if h-z<49 or h<-4380 or hypot(u+847931,b-961348)<5350:continue
                    if not any((U-u)**2+(V-b)**2<(R+915)**2 for U,V,R in trunks):
                        t=q.uniform(.68,1.31)
                        push('Riparian',u,b,h-17,t)
                        trunks.append([u,b,t*685])
                    for j in range(7):
                        U=u+q.gauss(0,830);V=b+q.gauss(0,836)
                        if ground(U,V)>z+62:push(q.choice(['Clumps','Damp','Mossrock']),U,V,ground(U,V)-10,q.uniform(.72,1.42))
    for k in ['marsh','eastbank']:
        X,Y,*_=sites[k]
        for j in range(640):
            u=X+q.uniform(-11300,-1600);v=Y+q.uniform(-5150,5250)
            if not ok(u,v):continue
            for n in range(q.randint(2,5)):
                x=u+q.gauss(0,106);y=v+q.gauss(0,96)
                h=ground(x,y)
                if h<(-3630 if k=='marsh' else -4290):continue
                push(q.choices(['Mossrock','Russet','Damp','Clumps'],[3,3,5,3])[0],x,y,h-8,q.uniform(.51,1.13))
def save(name):
    for k,v in sources.items():
        assert all(ok(x,y) for x,y,*_ in v)
    print({k:len(v)for k,v in sources.items()})
    store(name,sources)
trunks=[(x,y,620*t) for k,v in saved('fen_seeds').items() if k in ('Thrones','Shelves') for x,y,z,yaw,t in v]
if __name__=='__main__' and len(sys.argv)==1:
    streams();save('wild_banks')


def tussocks():
    for k,index in (('marsh',37),('eastbank',38)):
        X,Y=sites[k][:2]
        path=np.array(routes['rivers'][index])
        path=path[np.argsort(path[:,1])]
        walk=g.union_all([translate(g.LineString([a[:2],b[:2]]),X,Y) for a,b in saved('wild_walks')[k]])
        refuge=walk.buffer(184)
        for key,row in live.items():
            if key.startswith('W06_'+k+'_Lodge'):refuge=refuge.union(g.Point(*row[0][:2]).buffer(490))
        g.prepare(refuge)
        for i in range(1253):
            x=X+q.uniform(-12100,8700);y=Y+q.uniform(-7750,8110)
            if i<484:
                x=X+q.uniform(-8930,-1770);y=Y+q.uniform(-4210,4230)
            water=np.interp(y,path[:,1],path[:,2])
            if not inside(x,y) or g.contains_xy(mask,x,y) or ground(x,y)<water+17:continue
            log=i%17==0
            near=g.contains_xy(refuge,x,y)
            if log and ok(x,y) and not near and walk.distance(g.Point(x,y))>650:
                push('NurseLog',x,y,ground(x,y)-14,q.uniform(.6,1.34))
            for j in range(q.randint(3,8)):
                a=x+q.gauss(0,142);b=y+q.gauss(0,103)
                h=ground(a,b)
                if h<water+11 or g.contains_xy(refuge,a,b) or not inside(a,b) or g.contains_xy(mask,a,b):continue
                kind=q.choices(['Mounds','Copperleaf','Reedbed','Caps'],[4,6,5,1])[0]
                if not ok(a,b):continue
                push(kind,a,b,h-3,q.uniform(.78,1.47))
        # Short plants against the piles, using a tighter exclusion for ground cover only.
        for j in range(1800):
            x=X+q.uniform(-8110,-1550);y=Y+q.uniform(-3870,3840)
            if not inside(x,y) or g.contains_xy(mask,x,y) or g.contains_xy(refuge,x,y) or ok(x,y):continue
            h=ground(x,y)
            if h<np.interp(y,path[:,1],path[:,2])+15:continue
            sources[q.choice(['Mounds','Caps','Copperleaf'])].append([x,y,h-4,q.uniform(0,360),q.uniform(.6,.95)])
    print({k:len(v)for k,v in sources.items()})
    store('wild_cover',sources)
if __name__=='__main__' and sys.argv[1:]==['turf']:tussocks()
