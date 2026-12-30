
from plan_w06_wild import *
d=saved("wild_delta")
for x,y,z,h in d['cut']:field[int((y-y0)/step),int((x-x0)/step)]=round((z-z0)/dz)
# Shoreline includes a few cells of the coastal water mask. No ocean asset is changed.
def add(k,x,y,h,s):
    if not -869000<x<-845000 or not 994000<y<1008700 or g.contains_xy(mask,x,y):return
    sources[k].append([x,y,h,q.uniform(-180,180),s])
edges=np.fromfile(src.parent/'Sea'/'edges.bin','<f8').reshape(-1,2,2)
edges=edges[(abs(edges[:,0,0]+858000)<10200)&(abs(edges[:,0,1]-1002000)<10400)]
channel=g.LineString([a[:2]for a in d['sea']])
for p0,p1 in edges:
    for _ in range(7):
        x,y=p0+q.random()*(p1-p0)
        if channel.distance(g.Point(x,y))<1760:continue
        for j in range(q.randint(2,7)):
            X=x+q.gauss(0,320)
            Y=y+q.gauss(0,293)
            h=ground(X,Y);dist=channel.distance(g.Point(X,Y))
            if dist<1620:continue
            if abs(h+4500)<155:
                s=q.uniform(.89,2.24)*(1.36 if dist<3600 else .78)
                add('ShoreStone',X,Y,max(-4600,h)-32,s)
            if -4484<h<-4260:
                add('Wrack',X,Y,h-6,q.uniform(.51,1.31))
            if -4450<h<-4270 and q.random()<.05:add('Strand',X,Y,h-19,q.uniform(.6,.91))
for j,(x,y,z,w,a,b) in enumerate(d['sea']):
    if j<134 or j>197:continue
    for s in (-1,1):
        for i in range(8):
            dx=q.uniform(1100,3910)
            X=x+a*s*dx;Y=y+b*s*dx
            h=ground(X,Y)
            if abs(h-z)<85 and dx>1250:
                add('ShoreStone',X,Y,h-14,q.uniform(.59,1.88))
            if z+5<h<z+123:add('Wrack',X,Y,h-7,q.uniform(.62,1.38))
store('wild_beach',sources)
print('coast', {k:len(v)for k,v in sources.items()})
sources.clear()
for k in ('heath','ruins'):
    for i in range(760):
        if k=='heath':
            x=q.uniform(-32,25);y=q.uniform(-24,17)
            if (-19<x<-5 and -15<y<0) or abs(x+5+y*.14)<2.36 or abs(y+3)<1.17:continue
            if -1<x<16 and -16<y<-4 and min(abs(y+9.4),abs(x+1))<1.6:continue
            if 1>sin(x*.36)+sin(y*.43)+q.random() and abs(y-5*sin((x/1.12+45)*.1)-10)>3.7:continue
        else:
            x=q.uniform(-36,37);y=q.uniform(-31,30)
            if abs(x-.09*y)<4 or hypot(x+21,y-16)<8 or hypot(x-23,y+11)<6:continue
            if x*x+y*y>34**2 or (q.random()<.5 and abs(y-x*.085)>8):continue
        X,Y=xy(k,x,y)
        h=height(k,x,y)
        if not ok(X,Y):continue
        if q.random()<.37:push('Lichen',X,Y,h-10,q.uniform(.32,.68))
        else:push('Nectar',X,Y,h-6,q.uniform(.57,1.26))
save('wild_honey')

