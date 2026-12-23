"""High-pressure compound engine. Open spoked driving wheels at paired gauge."""
from build_et20 import Mesh,merge,gear,ring,stroke,pi,cos,sin,S,solid,publish,s,report,body
def guards(m,c,d):
    for x in (-1490,1490):
        # A continuous plate separates the interior, the cross shaft passes via a drop gear.
        c.box('iron',(x,600*d,361),(1330,420,502))
        m.box('iron',(x,d*397,350),(1332,27,537))
        for k in S:
            m.box('iron',(x+k*656,d*625,349),(22,480,529))
            m.box('copper',(x+k*653,d*822,342),(33,29,519))
        m.box('iron',(x,d*631,606),(1342,540,36))
        for i in range(-4,5):
            m.box('iron',(x+i*147,d*381,371),(16,14,458))
            m.box('grey',(x+i*147,d*611,628),(144,444,11))
            for z in (169,512):
                m.tube('gold',(x+i*147,d*367,z),(x+i*147,d*392,z),7,7,6)
        for k in S:
            xx=x+k*296
            for z in (126,284):
                m.tube('iron',(xx,d*387,z),(xx,d*444,z),92,92,16)
                m.tube('copper',(xx,d*381,z),(xx,d*402,z),66,66,16)
            m.box('iron',(xx,d*418,209),(171,55,175))
        stroke(m,'gold',(x-665,837*d,583),(x+665,837*d,583),12)
def cast(m,x,d,a,b,z,r,k,n=24):
    m.tube(k,(x,d*a,z),(x,d*b,z),r,r,n)
def driver():
    m=Mesh(6719)
    for d in S:
        cast(m,0,d,390,814,0,45,'iron')
        for y in (480,720):
            # Real openings between tapered spokes. Turned steel tyre and inside flange.
            for yy,r,t,k in [(y,247,22,'Steel'),(y-19,253,23,'iron'),(y+22,246,14,'copper'),(y+32,232,6,'gold')]:
                ring(m,k,(0,d*yy,0),r,t,52,'y')
            for j in range(16):
                a=j*pi/8
                u,v=cos(a),sin(a)
                m.tube('rust',(44*u,d*y,44*v),(238*u,d*y,238*v),23,12,8)
                stroke(m,'gold',(62*u,d*(y+16),62*v),(229*u,d*(y+12),229*v),6)
                cast(m,223*u,d,y+13,y+32,223*v,7,'gold',7)
            cast(m,0,d,y-36,y+41,0,75,'iron')
            cast(m,0,d,y+38,y+56,0,56,'copper')
            for j in range(8):
                a=j*pi/4
                cast(m,49*cos(a),d,y+53,y+69,49*sin(a),7,'gold',6)
        cast(m,0,d,779,808,0,48,'gold')
        m.box('iron',(64,d*781,0),(179,43,67))
        cast(m,129,d,768,885,0,39,'copper')
        cast(m,129,d,877,905,0,22,'gold')
        for k in range(-4,5):
            a=pi+k*.117
            cast(m,181*cos(a),d,735,767,181*sin(a),28,'iron',10)
    return m
def shaft():
    m=Mesh(5690)
    cast(m,0,1,-412,412,0,29,'Steel')
    for y in (-181,-78,78,181):
        cast(m,0,1,y-22,y+22,0,41,'copper')
        for k in S:cast(m,0,1,y+k*23,y+k*27,0,43,'gold')
        for j in range(6):
            a=j*pi/3
            cast(m,39*cos(a),1,y-19,y+19,39*sin(a),5,'iron',6)
    for j in range(3):
        a=j*2*pi/3
        cast(m,29*cos(a),1,-368,368,29*sin(a),4,'gold',7)
    return m
def link():
    m=Mesh(226)
    m.box('iron',(50,0,0),(99,32,49))
    for k in S:
        m.box('copper',(50,17*k,0),(93,4,22))
        m.box('gold',(50,19*k,0),(91,4,6))
    for x in (0,100):
        cast(m,x,1,-24,24,0,41,'iron')
        cast(m,x,1,-30,30,0,28,'gold')
        cast(m,x,1,-32,32,0,19,'coal',8)
    return m
def main():
    from build_et20_districts import materials
    from build_et20_grilles import grate
    import json
    materials()
    m,c=body('HL01')
    publish('Compound_Hull',m)
    publish('Compound_Walk',c,True)
    wh=driver()
    bar=link()
    axle=shaft()
    publish('Spoked',wh)
    publish('Link',bar)
    publish('Transfer',axle)
    m,c=Mesh(73),Mesh(84)
    for x in (-1490,1490):grate(m,c,x,'traction')
    publish('MainGrille',m)
    publish('MainGrille_Walk',c,True)
    for x in (-1786,-1194,1194,1786):
        merge(m,wh,(x,0,284))
        merge(m,axle,(x,0,126))
    for x in (-429,429):
        merge(m,gear('Fly'),(x,-346,384))
        m.tube('gold',(x+81,-287,384),((-914 if x<0 else 914),-287,393),12,12,12)
    for d in S:
        for x in (-1786,1194):
            m.box('iron',(x+425,d*827,284),(592,34,48))
            m.box('gold',(x+425,d*849,284),(592,9,16))
            for dx in (129,721):cast(m,x+dx,d,807,867,284,34,'copper')
        for k in S:
            stroke(m,'copper',(1194*k+129,d*880,284),(676*k,d*880,284),19)
    publish('CompoundInspect',m)
    (s/'compound.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
