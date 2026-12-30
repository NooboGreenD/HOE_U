"""River distance bands on the saved landscape. Geometry units are centimetres."""
from violet_sites import *
import struct,random
import numpy as np
from math import *
from collections import defaultdict
import shapely as g
root=src.parent/'WestSurface'
routes=json.loads((root/'lines.json').read_text())
zone=np.fromfile(root/'zone.bin','u1').reshape(1925,2156)
with (src.parent/'Sea/Landscape.raw').open('rb') as f:
    nx,ny,x0,y0,step,_,z0,dz=struct.unpack('<ii6d',f.read(56))
    field=np.fromfile(f,'<u2').reshape(ny,nx)
def ground(x,y):
    i,a=divmod((x-x0)/step,1);j,b=divmod((y-y0)/step,1)
    i=int(i);j=int(j)
    return z0+dz*(field[j,i]*(1-max(a,b))+field[j+1,i+1]*min(a,b)+field[j,i+1]*max(0,a-b)+field[j+1,i]*max(0,b-a))
def inside(x,y):
    return zone[round(y/routes['cm'])+1442,round(x/routes['cm'])+1463]==2
def corridor(kind,w):
    return g.union_all([g.LineString([v[:2]for v in p]).buffer(w) for p in routes[kind]if len(p)>1])
mask=g.union_all([corridor('rails',7200),corridor('roads',2100)])
g.prepare(mask)
seeds=defaultdict(list)
mud={}
def make(k,id):
    q=random.Random(id*2699)
    A,B=sites[k][:2]
    path=np.array(routes['rivers'][id])
    path=path[np.argsort(path[:,1])]
    def river(y):return float(np.interp(y,path[:,1],path[:,0])),float(np.interp(y,path[:,1],path[:,2]))
    deck=g.box(-82,-45,1,55) if id==37 else g.box(-110,-42,-6,44)
    g.prepare(deck)
    def fits(x,y,r):
        return inside(x,y) and not g.contains_xy(mask,x,y) and not g.contains_xy(bounds[r],(x-A)/100,(y-B)/100)
    bounds={r:deck.buffer(r)for r in [-1,0,1,3,7,13,22]}
    for b in bounds.values():g.prepare(b)
    low=B-(54000 if id==37 else 46000);high=B+(47000 if id==37 else 27900)
    old=[(*xy(k,x,y),s*1190) for x,y,s in groves[k]]
    root=list(old)
    # Large asymmetrical families, interspersed with bare glades along each river.
    for name,N,radius,rad,lo,hi in [('Thrones',260,1620,22,.74,1.61),('Shelves',780,672,13,.64,1.37),('Fans',1500,307,7,.54,1.24)]:
        for i in range(N):
            y=q.uniform(low,high)
            X,H=river(y)
            s=q.choice([-1,1])
            x=X+s*q.uniform(2650 if name!='Fans' else 2120,20600 if name!='Fans' else 10800)
            a,b=(x-A)/100,(y-B)/100
            if abs(b)<55 and s>0 and abs(x-X)<4780:continue
            if q.random()>.53+.21*sin(x*.00072)+.22*cos(y*.00063+s)+.14*sin(.0011*(x+y)):continue
            t=q.uniform(lo,hi);d=radius*t
            if not fits(x,y,rad) or any((x-U)**2+(y-V)**2<(R+d)**2 for U,V,R in root):continue
            z=ground(x,y)
            if z<H+61 or z<-4360 or z>H+1930 or max(abs(ground(x+u*d,y+v*d)-z) for u,v in [(1,0),(0,1),(-1,0),(0,-1)])>d*.25:continue
            root.append((x,y,d));seeds[name].append((x,y,z-15*t,q.uniform(-180,180),t))
    # Clusters around the host roots followed by broken water-margin populations.
    for x,y,d in root:
        if abs(y-B)>25400:continue
        for n in range(q.randint(4,11)):
            a=q.random()*tau;r=q.uniform(.68,1.6)*d
            X=x+cos(a)*r;Y=y+sin(a)*r
            if fits(X,Y,1) and ground(X,Y)>river(Y)[1]+82:
                seeds[q.choice(['Tuft','Rot','Fronds','Fronds','Moss'])].append((X,Y,ground(X,Y)-5,q.random()*360,q.uniform(.57,1.35)))
    for i in range(1680):
        y=q.uniform(B-33700,B+min(27200,high-B))
        X,H=river(y)
        side=q.choice([-1,1])
        x=X+side*(1920+q.random()**2*6790)
        if not fits(x,y,1) or ground(x,y)<H+60 or ground(x,y)<-4390:continue
        if sin(x/660)+cos(y/846)+sin(y/439+x/782)<-.89:continue
        for j in range(q.randint(2,6)):
            u=x+q.gauss(0,177);v=y+q.gauss(0,168);z=ground(u,v)
            h,w=river(v)
            if abs(u-h)<1710 or z<w+61 or not fits(u,v,1):continue
            kind=q.choices(['Moss','Rot','Fronds','Tuft','Rock','Snag'],[29,7,17,29,8,1])[0]
            if kind=='Snag' and not fits(u,v,3):continue
            t=q.uniform(.68,1.5)
            seeds[kind].append((u,v,z-(13 if kind in ('Moss','Rock','Snag') else 5),q.random()*360,t))
    # Preserve the actual river level, leave the original wet shelves exposed along the toe.
    skin=[]
    for y in range(int(B-30000)//800*800,int(B+min(25000,high-B)),800):
        X,H=river(y)
        for x in range(int(X-15500)//800*800,int(X+15500),800):
            verts=[]
            for U,V in [(x,y),(x,y+800),(x+800,y+800),(x+800,y)]:
                u,v=river(V);z=ground(U,V)
                fade=min((13800-abs(U-u))/3510,(25200-abs(V-B))/4400)
                fall=min(1.,fade+.15*sin(U/512)+.15*sin(V/716))
                lift=3.6+1.9*sin(U/271)*cos(V/343)-max(0,.41-fall)*111
                if not inside(U,V) or z<-4420 or g.contains_xy(mask,U,V):lift=-112
                verts.append([U-A,V-B,z+lift,lift])
            for ids in ((0,1,2),(2,3,0)):
                t=[verts[i] for i in ids]
                if max(p[3] for p in t)>0:skin.append([p[:3]for p in t])
    mud[k]=skin
    print(k,'scatter',len(root),'peat',len(skin))
if __name__=='__main__':
    make('marsh',37);make('eastbank',38)
    assert len(seeds['Thrones'])>18
    print({k:len(v)for k,v in seeds.items()})
    for key,v in [('fen_ground',mud),('fen_seeds',seeds)]:
        (src/(key+'.json')).write_text(json.dumps(v,separators=(',',':')))

