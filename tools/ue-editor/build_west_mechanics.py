"""One articulated fold, matched crossheads and rolling library equipment."""
from pathlib import Path
import sys,json,math
sys.path.insert(0,str(Path(__file__).parent))
from build_west_curves import *
from hl01_drive import driver,shaft,cast
from build_et20_grilles import grate

def fold():
    m=Mesh(822)
    # Flared ends lap adjacent folds; the crests carry cast brass stanchions.
    def outline(x,r):
        q=[(x,-r,-30),(x,-r,313)]
        for i in range(1,9):
            a=pi*i/16
            q.append((x,-118-(r-118)*cos(a),313+(r-118)*sin(a)))
        q.extend((x,-y,z) for _,y,z in q[::-1])
        return q+[q[0]]
    previous=None
    for x,r in [(-76,202),(-54,202),(-43,204),(-33,210),(-11,230),(0,234),(11,230),(33,210),(43,204),(54,202),(76,202)]:
        path=outline(x,r)
        if previous:
            for a,b,c,d in zip(previous,previous[1:],path,path[1:]):
                q=[a,b,d,c]
                m.face('coal' if x>0 else 'dark',q,(0,0,180))
                m.face('dark' if x>0 else 'iron',q,(0,0,9999) if a[2]>313 else (0,1000 if a[1]>0 else -1000,0))
        previous=path
    pipe(m,'iron',outline(0,236),9,8)
    pipe(m,'copper',outline(0,230)[:-1],4,8)
    for d in S:
        shoe(m,'iron',(0,d*177,-8),(155,31,16),13)
        for z,r,k in [(104,7,'gold'),(49,4,'copper')]:stroke(m,k,(-76,d*176,z),(76,d*176,z),r)
        cyl(m,'iron',0,d*176,-4,110,7)
        cyl(m,'copper',0,d*176,2,23,11)
        lampion(m,0,d*188,271)
    for x in range(-48,49,6):m.box('Steel',(x,0,-1.7),(1.6,350,3.4))
    for j in range(-14,15):m.box('iron',(0,j*12,-5),(149,2.4,6))
    return m

def slider():
    m=Mesh(7)
    shoe(m,'iron',(0,0,0),(83,58,66),18)
    for d in S:
        shoe(m,'copper',(0,0,d*30),(98,64,10),14)
        cast(m,0,d,18,44,0,26,'gold')
        cast(m,0,d,42,49,0,16,'coal',10)
    m.tube('Steel',(-461,0,0),(-32,0,0),17,17,18)
    for i in (-123,-89,-76,-50):
        m.tube('copper',(i,0,0),(i+8,0,0),22,22,18)
    return m

def beam(length,r):
    m=Mesh(912)
    m.tube('iron',(0,0,0),(length,0,0),r,r,10)
    for d in S:
        stroke(m,'copper',(34,d*r,0),(length-34,d*r,0),r*.33)
    for x in (0,length):
        for v,k,t in [(1.74,'iron',1.31),(1.24,'gold',1.47),(.75,'coal',1.65)]:
            m.tube(k,(x,-r*t,0),(x,r*t,0),r*v,r*v,22)
    return m

def ladder():
    m=Mesh(172)
    # Origin is the handle, local +Y faces books. Wheelbase clears the reading chairs.
    for d in S:
        x=61*d
        stroke(m,'wood',(x,0,-68),(x,122,727),10)
        stroke(m,'gold',(x,-7,-68),(x,115,727),4)
        curved_pipe(m,'copper',[(x,0,-34),(x,-21,5),(x,33,358),(x,67,392)],6)
        for t,h in [(0,-68),(122,727)]:
            stroke(m,'iron',(x-16,t,h),(x+16,t,h),8)
            stroke(m,'iron',(x,t-15,h),(x,t+15,h),17)
        for j in (0,5,11,17,22):
            y,h=6+j*5.07,-32+j*33
            m.tube('gold',(x-13,y,h),(x+13,y,h),6,6,12)
        curved_pipe(m,'iron',[(x,113,679),(x,119,756),(x,171,756),(x,171,710)],7)
    for j in range(23):
        y,h=6+j*5.07,-32+j*33
        shoe(m,'grey',(0,y,h),(128,24,7),7,4)
        stroke(m,'copper',(-55,y-10,h+3),(55,y-10,h+3),2)
    return m

def roller():
    m=Mesh(66)
    for x,z in [(-61,-68),(61,-68),(-61,733),(61,733)]:
        y=0 if z<0 else 144
        m.tube('iron',(x,y-8,z),(x,y+8,z),22,22,24)
        for j in range(6):
            a=pi*j/3
            stroke(m,'gold',(x,y-10,z),(x+19*cos(a),y-10,z+19*sin(a)),2)
    return m

def showdrive():
    m,c=Mesh(7),Mesh(8)
    for x in (-1490,1490):grate(m,c,x,'traction')
    for x in (-1786,-1194,1194,1786):merge(m,shaft(),(x,0,126))
    for x in (-1798,-1182,1030,1490,1950):
        w=driver()
        r=286 if x<0 else 194
        f=r/268
        for part in w.parts.values():part[0][:]=[(a*f,b,h*f) for a,b,h in part[0]]
        merge(m,w,(x,0,r+16))
    for x in (-429,429):
        merge(m,gear('Fly'),(x,-346,384))
        X=x+81+math.copysign(math.sqrt(366**2-9**2),x)
        k=slider()
        for p in k.parts.values():p[0][:]=[(u*.59,v*.72,h*.72) for u,v,h in p[0]]
        merge(m,k,(X,-286,393),0 if x>0 else 180)
        stroke(m,'gold',(x+81,-286,384),(X,-286,393),14)
    for d in S:
        for a,b,z in [(-1660,-1044,302),(1123,1583,210),(1583,2043,210)]:
            merge(m,beam(b-a,20),(a,d*827,z))
        for x,z,l in [(-1044,302,594),(1123,210,453)]:
            X=x-math.copysign(math.sqrt(l*l-50**2-(z-284)**2),x)
            merge(m,slider(),(X,930*d,284),0 if x>0 else 180)
            stroke(m,'copper',(x,d*880,z),(X,d*930,284),21)
            cast(m,x,d,852,921,z,31,'gold')
    return m

def main():
    materials()
    f=fold()
    publish('Flex',f)
    m=Mesh(524)
    for i in range(8):merge(m,f,((i-3.5)*100,0,0))
    publish('FlexDisplay',m)
    for l,r in [(366,14),(594,19),(453,19),(616,20),(460,20)]:publish('Beam'+str(l),beam(l,r))
    publish('Crosshead',slider())
    publish('Runner',ladder())
    # Eight wheels share a single wheel mesh per axle pair, local spin axis +Y.
    w=Mesh(66)
    w.tube('iron',(0,-8,0),(0,8,0),22,22,24)
    ring(w,'copper',(0,-8,0),18,3,18,'y')
    for j in range(6):
        a=pi*j/3
        stroke(w,'gold',(0,-10,0),(19*cos(a),-10,19*sin(a)),2)
    publish('Roller',w)
    hand=Mesh(148)
    ring(hand,'rust',(0,0,0),45,6,40,'x')
    for j in range(6):
        a=j*pi/3
        stroke(hand,'copper',(0,0,0),(0,45*cos(a),45*sin(a)),4)
    hand.tube('gold',(-12,0,0),(37,0,0),14,9,16)
    hand.tube('wood',(-23,39,0),(3,39,0),6,6,14)
    publish('SteamHand',hand)
    publish('DriveDisplay',showdrive())
    m=Mesh(73)
    l=ladder()
    merge(l,roller())
    for x,d in [(-1790,1),(964,1),(-1335,-1),(1476,-1)]:merge(m,l,(x,399*d,880),0 if d>0 else 180)
    publish('LibraryDisplay',m)
    # Rail contact at 1596; rollers run on top of the guide.
    m=Mesh(101)
    merge(m,hand,(312,357,267),-90)
    publish('HandDisplay',m)
    (s/'movement.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
