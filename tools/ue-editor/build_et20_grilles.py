"""Transverse axle inspection walks. Fine open grille, smooth traversal proxy."""
import math,sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_et20_districts import materials
from build_et20 import Mesh,merge,gear,publish,ring,cyl,stroke,pi,sin,cos,S,s,report
def running(name):
    m=gear('Driver' if name=='Crankshaft' else 'Axle')
    for y in (-235,-85,86,236):
        m.tube('copper',(0,y-18,0),(0,y+18,0),33,33,16)
        for k in S:m.tube('gold',(0,y+k*18,0),(0,y+k*23,0),37,37,18)
        for j in range(6):
            a=j*pi/3
            x,z=34*cos(a),34*sin(a)
            m.tube('iron',(x,y-21,z),(x,y+21,z),4,4,6)
    for i in range(3):
        a=i*2*pi/3
        m.tube('gold',(26*cos(a),-388,26*sin(a)),(26*cos(a),388,26*sin(a)),3.1,3.1,6)
    return m
def grate(m,c,x,engine):
    r=377 if engine=='traction' else 249 if engine else 190
    h=180 if engine=='traction' else 229 if engine else 169
    run=199 if engine else 135
    w=159
    # Longitudinal bearers, crossbars and woven floor. The shoulders stop boots at the axle guards.
    for y in (-w,-76,76,w):
        m.box('iron',(x,y,h-7),(2*r,10,14))
        m.box('gold',(x,y,h+.5),(2*r,2,1.4))
    for j in range(-r+3,r,12):m.box('Steel',(x+j,0,h-2),(2.6,2*w,4))
    for j in range(-w+4,w,14):m.box('iron',(x,j,h-5),(2*r,2.1,4))
    c.box('iron',(x,0,h-6),(2*r,2*w+2,12))
    for d in S:
        # Rounded brass edges and narrow lamp slits on the edge of the grating.
        for t in range(-r+18,r,53):cyl(m,'copper',x+t,w*d,h,2,3,n=6)
        m.box('light',(x,d*143,h-25),(2*r-18,3,4))
        for y in (204,308):
            m.box('coal',(x,d*y,(h+107)*.5),(2*r,106,h-109))
            m.box('iron',(x,d*y,h-4),(2*r-3,104,8))
            for j in range(-r+22,r,29):m.box('copper',(x+j,d*y,h+.2),(7,83,1))
        c.box('iron',(x,d*265,h-6),(2*r,216,12))
        edge=x+r*d
        land=edge+run*d
        pitch=-d*math.degrees(math.atan2(h-110,run))
        length=math.hypot(run,h-110)
        center=((land+edge)*.5,0,(110+h)*.5-4)
        for q in (m,c):q.box('iron',center,(length+3,746,9),0,pitch)
        for b in S:
            stroke(m,'gold',(edge,b*w,h),(land,b*w,110),3)
            for i in range(4):
                z=h+(110-h)*(i+.5)/4
                m.box('copper',(edge+(land-edge)*(i+.5)/4,b*256,z+1),(9,153,3),0,pitch)
        for i in range(7):
            t=(i+1)/8
            m.box('Steel',(edge+(land-edge)*t,0,h+(110-h)*t+1),(4,2*w-4,2),0,pitch)
        m.box('gold',(edge,0,h),(9,2*w,2))
def main():
    materials()
    ax=running('Crossshaft')
    cr=running('Crankshaft')
    publish('Crossshaft',ax)
    publish('Crankshaft',cr)
    for kind in ('Coach','Tender','Engine'):
        engine=kind=='Engine'
        m,c=Mesh(377),Mesh(392)
        rear=-1190 if kind=='Tender' else -1800
        for x in (rear,1800):grate(m,c,x,engine)
        key=kind+'Grille'
        publish(key,m)
        publish(key+'_Walk',c,True)
        step=180 if engine else 122
        for x in (rear-step,rear+step,1800-step,1800+step):
            merge(m,cr if engine else ax,(x,0,170 if engine else 112))
        if engine:
            for x in (-429,429):
                merge(m,gear('Fly'),(x,-346,384))
                m.tube('gold',(x+81,-287,384),((-914 if x<0 else 914),-287,393),12,12,12)
            for d in S:
                for k in (-1800,1800):m.tube('copper',(k-102,d*812,170),(k+258,d*812,170),19,19,10)
        publish(kind+'Inspect',m)
    (s/'grilles.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
