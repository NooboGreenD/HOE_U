"""West only. The original castellan's road ends 200m before the ford."""
from w04_range import *
import plan_w06_farm as fn

def depart():
    fn.level=ground
    x,y,z=read('depots')['Station_castle'][0];yaw=radians(read('depots')['Station_castle'][1])
    def at(u,v):return local('C',x+100*(u*cos(yaw)-v*sin(yaw)),y+100*(u*sin(yaw)+v*cos(yaw)))
    def globalshape(shape):return g.transform(shape,lambda x,y:point('C',x,y),interleaved=False)
    A=(924.062815,-978.65065)
    a=fn.roundline([A,(952,-1020),(998,-1057),(1034,-1109),(1041,-1136),(1041,-1152)])
    b=fn.roundline([(1041,-1204),(1041,-1228),(1054,-1260),(1102,-1313),(1134,-1350),(1167,-1401),(1217,-1447),(1288,-1486),(1341,-1555),(1371,-1638),(1426,-1709),(1483,-1816),(1496,-1879),(1537,-1965),at(-32,-100),at(-23,-72),at(-21.8,-49),at(-22,-40),at(-25,-32),at(-31,-24),at(-32.8,-17),at(-33,-9),at(-33,-3.26)])
    c=fn.roundline([(581,-4),(593,-3.9),(610,-2.36),(627,-1.7)])
    cross=g.LineString([(1041,-1152),(1041,-1204)])
    shapes=[a,b,c]
    for path in shapes:
        gg=globalshape(path)
        assert all(inzone(x,y) for x,y in gg.coords)
        print(round(path.length),round(gg.distance(tracks)/100,1),round(gg.distance(water)/100,1))
    apron=g.Polygon([at(i,j) for i,j in [(-35,-5),(-35,-14),(-34,-19),(-31,-19),(-31,-14),(-31,-5)]]).buffer(1.34)
    footprint=g.union_all([apron]+[l.buffer(3.12 if l!=c else 3.58,cap_style='flat') for l in shapes])
    ruts=g.union_all([l.offset_curve(s*.895).buffer(.145)for s in [-1,1]for l in shapes])
    mask=globalshape(footprint.union(cross.buffer(4.5)).buffer(3.58))
    output={}
    for k,line in zip(['hither','beyond','link'],shapes):
        row=[]
        for d in np.linspace(0,line.length,1+ceil(line.length/1.5)):
            p=line.interpolate(d);X,Y=point('C',p.x,p.y)
            row.append([round(X,2),round(Y,2),round(ground(X,Y),2)])
        print(k,'grade',max(abs(j[2]-i[2])/dist(i[:2],j[:2])for i,j in zip(row,row[1:])),row[0],row[-1])
        output[k]=row
    output['ford']=[[*point('C',1041,-1178-x),C[2]+100*(-103.53+.082+.93*(1-(x/26.5)**2))]for x in range(-26,27)]
    save('postpaths',output)
    save('roadclear',fn.masks(mask))
    for k,s,z in [('Cart',footprint,6.83),('Rut',ruts,8.94)]:
        save('post_'+k,fn.tilemesh(globalshape(s),z))
    print('done')
if __name__=='__main__':depart()
