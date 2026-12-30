"""Cross sections at the western cape. Only the inland approach is regraded."""
from plan_w06_cape import *
def rounded(P):
    line=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        for t in (0,.25,.5,.75,1):
            line.append(tuple(y+.36*((x-y)*(1-t)**2+(z-y)*t*t) for x,y,z in zip(a,b,c)))
    return g.LineString(line+[P[-1]])
def sample(line,length=.66):
    n=ceil(line.length/length)
    return [line.interpolate(i/n,normalized=True).coords[0]for i in range(n+1)]
def side(pts,i):
    a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)]
    t=atan2(b[1]-a[1],b[0]-a[0])
    return -sin(t),cos(t)
line=rounded([(15,48),(21,47.7),(26,44),(33,43),(42,45),(55,44),(64,39),(72,32),(78,25),(82,16),(87,7),(91,-6),(94,-16),(99,-22),(104,-23),(109,-19),(109,-10),(105,2),(102,11),(101,23),(104,38),(108,47),(115,50),(124,47),(133,39),(140,38)])
points=sample(line)
# Fit a shallow bench into the 8 m terrain grid. Regularise the shoulders against
# their previous heights; tangents and both margins of the way share a target grade.
def weights(x,y):
    i,a=divmod(x,8);j,b=divmod(y,8);a/=8;b/=8;i*=8;j*=8
    return {(i,j):1-max(a,b),(i+8,j+8):min(a,b),(i+8,j):max(a-b,0),(i,j+8):max(b-a,0)}
def profile(t):
    return float(np.interp(t,[0,12,22,line.length-18,line.length-6,line.length],[-3.63,-3.93,-4.93,-26.68,-27.32,-27.36]))
grid=[(x,y)for x in range(32,121,8)for y in range(-40,81,8)if line.distance(g.Point(x,y))<17 and not(x<48 and y<32)]
eye=np.eye(len(grid))
rows=[];targets=[]
def fit(coeff,goal,weight):
    E=np.zeros(len(grid))
    for p,s in coeff.items():
        goal-=h(*p)*s
        if p in grid:E+=eye[grid.index(p)]*s
    rows.append(E*weight);targets.append(goal*weight)
for x,y in grid:
    fit({(x,y):1},h(x,y),.25+.08*line.distance(g.Point(x,y)))
    for dx,dy in [(8,0),(0,8)]:
        fit({(x,y):2,(x-dx,y-dy):-1,(x+dx,y+dy):-1},0,.83)
for i,(x,y) in enumerate(points):
    d=line.length*i/(len(points)-1)
    if d<14:continue
    u,v=side(points,i)
    for s in [-1.52,0,1.52]:fit(weights(x+s*u,y+s*v),profile(d),2.27)
solution=np.linalg.lstsq(rows,targets,rcond=None)[0]
cut=[]
for (x,y),z in zip(grid,solution):
    if abs(z)<.03:continue
    u,v=pos(x,y);old=ground(u,v)
    assert ok(u,v)
    new=round((old+z*100-z0)/dz)
    field[int((v-y0)/step),int((u-x0)/step)]=new
    cut.append([u,v,round(z0+new*dz,4),round(old,4)])
print('bench',len(cut),max(abs(z)for z in solution),line.length)
store('moor_grade',cut)
def heights(pts):return [(x,y,h(x,y))for x,y in pts]
def report(pts):
    print('incline',np.percentile([abs(b[2]-a[2])/dist(a[:2],b[:2]) for a,b in zip(pts,pts[1:])],[50,90,100]))
report(heights(points))
def deck(pts,width,grade):
    dist0=np.r_[0,np.cumsum([dist(a,b) for a,b in zip(pts,pts[1:])])]
    bed=[]
    for i,(x,y) in enumerate(pts):
        u,v=side(pts,i)
        bed.append(max(h(x+t*u*width,y+t*v*width)for t in [-1,-.5,0,.5,1])+.104)
    # Minimum continuous cap above bank obstacles under the longitudinal limit.
    bed=np.array(bed)
    bench=np.max(bed[:,None]-grade*abs(dist0[:,None]-dist0[None,:]),axis=0)
    bench=np.convolve(np.pad(bench,4,'edge'),np.ones(9)/9,'valid')+.06
    print('raise',np.percentile(bench-bed,[50,90,100]),bench[0],bench[-1])
    return [(x,y,float(z))for (x,y),z in zip(pts,bench)]
walk=deck(points,1.24,.158);report(walk)



old=saved('cape_site');oldwalk=saved('cape_walk')
tail=sample(rounded([(140,38),(151,34),(161,28),(175,26),(195,30),(202,28),(216,19),(221,12),(228,7),(237,6),(246,9),(253,14),(263,24),(275,28),(288,27),(303,22),(321,22),(335,19),(353,8),(357,7.8)]))
walk+=deck(tail,1.17,.145)[1:]
# Join the existing bridge at its elevation and set the entrance to the croft on the verge.
for i,(x,y,z)in enumerate(walk[:9]):
    walk[i]=(x,y,min(z,-3.22+i*.035))
footline=rounded([(26,44),(23.1,39),(21,33),(22.7,27),(26,21),(24,15),(20,13),(18.1,10.1),(18.4,8.6),(19,7.7)])
foot=deck(sample(footline,.48),.746,.185)
p=min(walk,key=lambda p:dist(p[:2],foot[0][:2]))
for i,(x,y,z) in enumerate(foot):
    if i<9:foot[i]=(x,y,p[2]-.01+(foot[9][2]-p[2]+.01)*i/9)
    if i>=len(foot)-10:foot[i]=(x,y,min(z,.59+.079*(len(foot)-1-i)))
report(walk);report(foot)
def section(pts,width):
    sections=[]
    for i,(x,y,z) in enumerate(pts):
        u,v=side(pts,i)
        w=width*(1+.051*sin(.18*i)+.029*cos(.56*i))
        row=[]
        for r in [-1.62,-1.23,-1,-.65,0,.65,1,1.23,1.62]:
            a=x+r*w*u;b=y+r*w*v
            l=h(a,b)
            # Shoulders turn down into the heath, no unsupported meshes across the drop.
            top=z-abs(r)*.025
            if abs(r)>1.4:top=l-.151
            elif abs(r)>1:top=max(l+.077,top-.099)
            row.append([a,b,top])
        sections.append(row)
    return sections
old['trail']=section(walk,1.18);old['foot']=section(foot,.738)
oldwalk['trail']=walk;oldwalk['foot']=foot
for row in old['apron']:
    for pt in row:
        x,y,z=pt
        if [X+x*100,Y+y*100]in [p[:2]for p in cut]:pt[2]=h(x,y)+.061
store('bends_site',old)
store('bends_walk',oldwalk)
# Reproject the existing headland seeds together, collaring the entire new route.
seeds=saved('cape_plants')
clear=g.union_all([g.LineString(walk).buffer(1.95),g.LineString(foot).buffer(1.34)])
for k,raw in seeds.items():
    out=[]
    for a,b,z,t,s in raw:
        x=(a-X)/100;y=(b-Y)/100
        if clear.distance(g.Point(x,y))<(.94 if k in ['Heather','Thorn']else 2.45 if k=='Windbreak'else .42)*s:continue
        slope=hypot(h(x+.5,y)-h(x-.5,y),h(x,y+.5)-h(x,y-.5))
        if k!='Shingle' and slope>.62:continue
        z=H+100*h(x,y)+3.6-100*s*min(.68,slope*.55)-(8 if k=='Shingle'else 2)
        out.append([a,b,round(z,2),t,s])
    seeds[k]=out
print('retained',sum(map(len,seeds.values())))
store('bends_seeds',seeds)

