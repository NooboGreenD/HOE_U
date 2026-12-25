"""Tie the fort's stone revetment to the underlying landscape triangles."""
from w06_right_of_way import *
import struct, numpy as np, shapely as g
K=(-482803.5788,963494.8688)
p=json.loads((src/'watchlots.json').read_text())
def loop(z,x,y,b=0):return translate(rotate(z,b,origin=(0,0)),x,y)
def terrain():
    with (src.parent/'Sea/Landscape.raw').open('rb') as f:
        nx,ny,x0,y0,step,_,z0,dz=struct.unpack('<ii6d',f.read(56))
        h=np.fromfile(f,'<u2').reshape(ny,nx)
    def z(x,y):
        fx=(x-x0)/step;fy=(y-y0)/step
        i,j=int(fx),int(fy);a=fx-i;b=fy-j
        return z0+dz*(h[j,i]*(1-max(a,b))+h[j+1,i+1]*min(a,b)+h[j+1,i]*max(0,b-a)+h[j,i+1]*max(0,a-b))
    return z,x0,y0,step
def generate():
    z,u,v,step=terrain()
    inner=Polygon([(-3200,-7150),(-40,-7470),(4010,-6490),(4000,-2260),(3550,1230),(2900,3140),(-3120,3140)])
    edge=Polygon([(-3320,-3200),(-930,-6000),(2800,-5110),(4860,-3130),(5950,-1370),(5760,1300),(5030,3280),(4370,4230),(3260,4670),(1720,5080),(80,5180),(-1490,5120),(-2630,4680),(-3340,3640),(-3570,612)])
    toe=Polygon([(4460,-2640),(5680,-2450),(6240,-1630),(6400,-80),(6300,2080),(6000,3640),(5040,4140),(4260,3430)])
    area=loop(edge.union(toe).difference(inner),*K,24)
    # Cover only the broken shoulder between the terraces. Keep the existing cropped lanes.
    paths=[LineString([xy('harbour',*q)for q in coords]).buffer(w*100) for kind,coords,w in read('clear_lines') if max(q[0]for q in coords)>78 and min(q[0]for q in coords)<240 and min(q[1]for q in coords)<-240]
    area=area.difference(union_all(paths).buffer(-27))
    x0,y0,x1,y1=area.bounds
    rows=[]
    for i in range(floor((x0-u)/step),ceil((x1-u)/step)):
        for j in range(floor((y0-v)/step),ceil((y1-v)/step)):
            x,y=u+i*step,v+j*step
            corners=[(x,y),(x,y+step),(x+step,y+step),(x+step,y)]
            for tri in [corners[:3],corners[2:]+corners[:1]]:
                clip=area.intersection(Polygon(tri))
                for face in g.get_parts(g.constrained_delaunay_triangles(clip)):
                    if face.area>11:rows.append([(a-K[0],b-K[1],z(a,b)+3.6+1.6*sin(a/210)*cos(b/154))for a,b in list(face.exterior.coords)[:3]])
    (src/'watchrevet.json').write_text(json.dumps(rows))
    print(len(rows),round(area.area/10000))
if __name__=='__main__':generate()
