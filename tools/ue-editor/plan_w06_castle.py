"""Heights and sowing mask of the isolated headland, in metres relative to the gate."""
from plan_w06_cape import *
def sample(line,length=1):
    p=g.LineString(line)
    count=ceil(p.length/length)
    return [p.interpolate(i/count,normalized=True).coords[0]for i in range(count+1)]
def ribbon(line,width):
    result=[];walk=[]
    pts=sample(line,.78)
    for i,(x,y) in enumerate(pts):
        a,b=pts[max(0,i-1)],pts[min(i+1,len(pts)-1)]
        t=atan2(b[1]-a[1],b[0]-a[0])
        row=[]
        w=width*(1+.085*sin(i*.27)+.05*cos(i*.92))
        for s in [-1,-.77,0,.79,1]:
            u=x-s*w*sin(t);v=y+s*w*cos(t)
            row.append([u,v,h(u,v)+(.115 if abs(s)<1 else -.012)])
        result.append(row);walk.append(row[2])
    return result,walk
trail=[(15,48),(21,47.7),(27,44),(33,40),(39,38),(46,40),(51,37),(56,32),(62,28),(69,26),(77,23),(82,18),(89,9),(94,2),(98,-4),(101,-5),(103,-3),(105,3),(106,9),(108,18),(111,27),(118,36),(125,38),(140,38),(151,34),(161,28),(175,26),(195,30),(202,28),(216,19),(221,12),(228,7),(237,6),(246,9),(253,14),(263,24),(275,28),(288,27),(303,22),(321,22),(335,19),(353,8),(357,7.8)]
foot=[(26,44),(22,38),(21,34),(23,29),(26,21),(25,16),(20,13),(18.1,10.1),(18.1,8.6),(19,7.7)]
paths=[ribbon(trail,1.52),ribbon(foot,.86)]
bridge=[(0,-16,h(0,-16)+.14),(0,-9,0),(0,0,0),(0,37,-.925),(1,40,-1.16),(3.3,43,-1.62),(7,45.68,-2.36),(11,47.56,-2.88),(15,48,-3.22),(17,48,-3.38)]
curve=sample(bridge,.88)
crosswalk=curve
print('slope',*[round(max((abs(b[2]-a[2])/dist(a[:2],b[:2]),a[:2])for a,b in zip(walk,walk[1:]))[0],3)for _,walk in paths],h(17,48),h(0,-16))
walks=paths[0][1]
for a,b in zip(walks,walks[1:]):
    if abs(b[2]-a[2])>.44:print('steep',round(a[0],1),round(a[1],1),round(b[2]-a[2],2))
fence=[]
for route in [[(16.95,9.87),(13.,8.55),(10.2,6.21),(11.8,1.5),(14.6,-2.6),(17.4,-3.6)],[(19.5,10.1),(23,11.86),(28.7,11.45),(31,6.4),(31.6,1.68),(29.7,-1.65),(25.5,-2.94)]]:
    fence.append([(x,y,h(x,y))for x,y in sample(route,.78)])
paddock=[]
for x,y,t in [(12.6,5.68,103),(13.7,4.27,29),(15.1,5.49,71),(14.9,3.54,10),(25.1,8.42,150),(27.1,7.69,133),(27.25,9.03,29)]:
    paddock.append([x,y,h(x,y),t])
# Preserve both Landscape triangles on the diagonal, feather the outer edge into heath.
apron=[]
def land(x,y):
    amount=(1-hypot((x-30)/123,(y-17)/96)+.045*sin(.12*x+.145*y)+.027*cos(.2*y))
    z=h(x,y)
    return (x,y,z+max(-.41,min(.061,amount*1.04,z+32.24)))
for x in range(-48,168,8):
    for y in range(-96,136,8):
        pts=[land(x+u,y+v)for u,v in [(0,0),(8,0),(8,8),(0,8)]]
        if all(z<h(a,b) for a,b,z in pts):continue
        apron.append(pts)
store('cape_site',dict(bridge=crosswalk,trail=paths[0][0],foot=paths[1][0],apron=apron,fence=fence,sheep=paddock))
store('cape_walk',dict(bridge=crosswalk,trail=walks,foot=paths[1][1]))




# Maintain clearances to both sides of the parapet and straight to the croft door.
from shapely.affinity import rotate
q.seed(47163)
bounds=g.union_all([g.LineString(trail).buffer(1.82),g.LineString(foot).buffer(1.42),
    g.LineString([(x,y)for x,y,z in bridge]).buffer(2.84),
    rotate(g.box(17.3,-1.92,26.7,5.92),28,origin=(22,2)),g.LineString([(18.1,10),(21,4)]).buffer(1.54),
    g.box(-6.3,-2.36,6.3,2.4),g.Point(-14.5,-.4).buffer(5.56),g.box(7.5,-27,26.5,-8.4),
    g.LineString([(8,-10),(26,-10),(37,-23)]).buffer(1.28)]+[g.Point(x,y).buffer(.79)for x,y,_,_ in paddock])
g.prepare(bounds)
wider=bounds.buffer(1.32);g.prepare(wider)
for j in range(960):
    x=q.uniform(-26,152);y=q.uniform(-85,124)
    core=j<387
    if core:x=q.uniform(-22,48);y=q.uniform(-31,56)
    if hypot(x-54,y-20)>131 or x>127 or x<-16 and y<24:continue
    lush=.69+.23*sin(x*.31+y*.14)+.23*sin(.16*y)+.18*cos(.1*x-.07*y)
    if q.random()>.86*lush:continue
    k=q.choices(['Heather','Shingle','Thorn','Tufts','Sward'],[3.5,2.4,1.35,2.43,3.8])[0]
    for i in range(q.randint(4,17)):
        a=x+q.gauss(0,2.37);b=y+q.gauss(0,1.61)+.34*(a-x);z=h(a,b)
        garden=10<a<31.6 and -.6<b<12.5
        plant=q.choice(['Tufts','Sward'])if garden else k
        if z<-31.57 or g.contains_xy(bounds,a,b):continue
        slope=hypot(h(a+.49,b)-h(a-.49,b),h(a,b+.49)-h(a,b-.49))
        t=q.uniform(.44,1.13)if not garden else q.uniform(.25,.55)
        if slope>.61:plant='Shingle'
        if plant in ('Heather','Thorn') and g.contains_xy(wider,a,b):plant='Tufts'
        if plant=='Heather' and slope>.26:plant='Shingle' if q.random()<.54 else 'Tufts'
        if plant=='Shingle':t*=1.24
        z+=.051-t*min(.68,slope*.55)-(.085 if plant=='Shingle' else .025)
        push(plant,*pos(a,b),H+100*z,t)
for i in range(570):
    x=q.uniform(-8,53);y=q.uniform(-9,55)
    if g.contains_xy(bounds,x,y):continue
    z=h(x,y)
    k=q.choice(['Tufts','Sward','Tufts','Shingle'])
    if 11<x<32 and y<12:k='Sward'
    push(k,*pos(x,y),H+100*z-3,q.uniform(.26,.66))
for j in range(300):
    x=q.uniform(37,148);y=q.uniform(-78,126)
    if h(x,y)<-28.3 or hypot(x-54,y-20)>125 or g.contains_xy(wider,x,y) or y<42 and -30<y and x<74:continue
    if cos(x*.12)+sin(y*.092)<.71:continue
    push('Windbreak',*pos(x,y),H+100*h(x,y)-28,q.uniform(.38,.93))
save('cape_plants')

