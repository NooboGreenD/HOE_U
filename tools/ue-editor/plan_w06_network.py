"""Footpaths, local markets and river crossings, W06 only. World centimetres."""
import plan_w06_downs as G
from plan_w06_downs import *
from plan_w06_way import smooth
from heapq import heappop,heappush
from shapely.ops import nearest_points,substring
pic=G.enter()
z=np.load(src/'downs_result.npz')['z'].astype(float)
roads={i:g.LineString(routes['roads'][i])for i in range(25,35)}
water={i:g.LineString([p[:2]for p in routes['rivers'][i]]) for i in [37,38,39,40]}
places=read('way_places')
def goals(k):
    return [v[1:3]for n,v in places.items()if n.startswith(k) and ('Raw' in n or 'Brass' in n or 'Shrine' in n)]
def center(k):return np.mean(goals(k),0)
def elevate():
    path=src.parents[1]/'Content/HOE/World/West/PlantData/WestRanges.bin'
    with path.open('rb') as f:
        _,nv,nt,nr=np.fromfile(f,'i4',4)
        V=np.fromfile(f,'f4',nv*3).reshape(-1,3)
        T=np.fromfile(f,'i4',nt*3).reshape(-1,3)
    V=V[T].astype(float)
    C=V.mean(axis=1)
    sub=(C[:,0]>A-20000)&(C[:,0]<-300000)&(C[:,1]>400000)&(C[:,1]<1110000)
    for tri in V[sub]:
        i,j=index(*tri[:,:2].T)
        sl=np.s_[max(int(j.min()),0):max(0,int(j.max())+1),max(int(i.min()),0):max(0,int(i.max())+1)]
        if z[sl].size<1:continue
        (a,b,h),(c,d,e),(r,s,t)=tri
        c-=a;d-=b;r-=a;s-=b
        den=c*s-d*r
        if abs(den)<1:continue
        x,y=X[sl]-a,Y[sl]-b
        u,v=(x*s-y*r)/den,(y*c-x*d)/den
        z[sl]=np.maximum(z[sl],np.where((u>=0)&(v>=0)&(u+v<=1),h+u*(e-h)+v*(t-h),-100000))
    np.save(src/'way_ground.npy',z)
if not (src/'way_ground.npy').exists():elevate()
else:z=np.load(src/'way_ground.npy')
grad=np.hypot(*np.gradient(z,800))
cost=1+3*grad+G.pcg*3+G.works*.41+G.river*.58+~on*15+G.rail*48
cost+=np.sin(X/6700+Y/8430)*.155+np.sin(Y/4251-X/8492)*.191
def cell(p):
    i,j=index(*np.array(p)[:2]);return int(j),int(i)
def pt(i):return [float(X[i]),float(Y[i])]
def route(a,b):
    # Cost of crossing a contour rises with the grade. Do not straighten across a cliff.
    st,goal=cell(a),cell(b)
    todo=[(0.,0.,st)];prev={};costs={st:0.}
    moves=[(x,y,hypot(x,y))for x in range(-2,3)for y in range(-2,3)if 0<x*x+y*y<=5 and x*x+y*y!=4]
    while todo:
        _,d,k=heappop(todo)
        if k==goal:break
        if d>costs[k]:continue
        for u,v,length in moves:
            m=k[0]+u,k[1]+v
            if not (0<=m[0]<len(yy)and 0<=m[1]<len(xx)):continue
            slope=abs(z[k]-z[m])/(800*length)
            dw=d+length*(cost[m]+23*slope**2+250*max(0,slope-.167))
            if dw<costs.get(m,1e15):
                costs[m]=dw;prev[m]=k
                heappush(todo,(dw+hypot(m[0]-goal[0],m[1]-goal[1]),dw,m))
    line=[b];k=goal
    while k!=st:
        k=prev[k]
        if k!=st:line.append(pt(k))
    p=g.LineString([a,*line[::-1]]).simplify(695)
    return g.LineString(smooth(list(p.coords),185))
def near(ln,p):return ln.interpolate(ln.project(g.Point(p))).coords[0]
def crop(ln,t1,t2):
    return substring(ln,max(0,t1),min(ln.length,t2))
def around(ln,p,l):
    t=ln.project(g.Point(p));return crop(ln,t-l,t+l)
def network():
    result={}
    def add(k,p,w=1.36,style='dirt',end=None):
        n=ceil(p.length/204)
        pts=np.array(g.get_coordinates(g.line_interpolate_point(p,np.linspace(0,1,n+1),normalized=True)))
        i,j=index(*pts.T)
        result[k]=dict(xy=pts.round(2).tolist(),width=w,style=style,end=end)
        print(k,round(p.length/100),round(grad[j,i].max(),2),int(G.rail[j,i].sum()),int((~on[j,i]).sum()))
        return p
    def spur(k,b,ln,w=1.36,style='dirt',trim=850,end=None):
        if type(ln)==int:ln=roads[ln]
        p=route(near(ln,b),b)
        return add(k,crop(p,0,max(p.length*.61,p.length-trim)),w,style,end)
    # First link the existing furrows. The two sides of the raised railway use
    # their existing undercroft. No at-grade shortcut across a live track.
    for i,j in [(26,27),(31,30)]:
        a,b=nearest_points(roads[i],roads[j]);add('Link'+str(i),g.LineString([a,b]),2.35,'cart')
    for num,i in [(11,27),(12,28),(13,31),(14,26),(15,25),(16,30),(17,28),(18,25)]:
        k='Q'+str(num);b=center(k)
        spur(k,b,i,1.14 if num not in (15,16)else 1.68,'dirt',1060)
    for k,i in [('Z09',33),('Z12',26),('Z11',29)]:
        spur(k,center(k),i,1.54,'paved'if i==29 else 'cart',1190)
    # Real ends of existing built paths instead of origin markers inside houses.
    spur('Castle',[-1320300,618380],26,1.94,'paved',0)
    spur('Wax',[-1041790,584014],25,1.42,'dirt',380)
    spur('Bluff',sites['bluff'][:2],33,1.52,'cart',1550)
    spur('Q10',center('Q10'),27,1.72,'cart',1060)
    a,b=sites['marsh'][:2]
    dest=[a-4270,b-5780]
    h=route(near(roads[28],dest),dest)
    add('Mire',g.LineString(smooth([*list(h.simplify(450).coords),[a-4130,b-3560],[a-4260,b-2390],[a-5040,b-2080]],168)),1.28,'dirt',-3335.)
    a,b=sites['eastbank'][:2]
    spur('Bank',[a-10200,b-680],25,1.62,'cart',0,-4170.)
    fish=spur('Q19',center('Q19'),32,1.27,'dirt',1120)
    cave=spur('Cove',sites['cove'][:2],28,1.13,'dirt',1680)
    add('Winch',g.LineString(smooth([cave.coords[-1],[-968110,922500],[-974800,929700],[-981500,936300],[-984920,940400],[-983740,943650],[-981200,945660],[-980000,947920],[-979900,950280],[-980840,951540],[-983120,951080],[-985210,949810],[-987510,950880],[-989930,950895],[-990730,950448]],174)),1.08,'dirt',-4398.)
    from plan_w06_way import world
    axis=read('way_axis')
    tip,other=[np.array(world(*p[:2]))for p in axis[:2]]
    add('Slip',g.LineString(smooth([roads[30].coords[-3],roads[30].coords[-2],tip-4*(other-tip),tip,other],148)),4.194,'cart',axis[1][2]*100-1)
    add('Ford',g.LineString(smooth([roads[29].interpolate(8200).coords[0],roads[29].interpolate(4500).coords[0],[-843121,798724],[-842590,802098]],168)),2.10,'cart')
    for j in [25,26,27,28,30]:
        ln=roads[j]
        for i,l in water.items():
            for n,p in enumerate(g.get_parts(ln.intersection(l))):
                if p.geom_type!='Point':continue
                t=ln.project(p);sub=crop(ln,t-8400,t+8400)
                if j==25 and i==40 and n!=1:sub=crop(ln,t-6900,t+6900)
                add('Cross%d_%d_%d'%(j,i,n),g.LineString(smooth(list(sub.coords),185)),2.58 if j in [25,30] else 1.87,'cart')
    write('way_network',result)
if __name__=='__main__':network()


