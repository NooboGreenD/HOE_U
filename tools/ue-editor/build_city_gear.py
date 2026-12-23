"""Folding tunnels, inspection deck, traction assembly, Western track section and lineside kit."""
from pathlib import Path
import math,sys,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_et20_districts import materials,publish,gear,s,report,merge
from et_city import *
from build_w05_yards import butt
from hl01_drive import driver,cast,shaft
from build_et20_grilles import grate
def joins():
    c=Mesh(35)
    c.box('iron',(0,0,-13),(100,394,26))
    for d in S:c.box('iron',(0,194*d,202),(100,12,416))
    c.box('iron',(0,0,410),(100,402,11))
    publish('Vestibule',c,True)
    m=Mesh(410)
    for i in range(-48,50,4):m.box('Steel',(i,0,-1),(1,358,3))
    for i in range(-172,176,12):m.box('iron',(0,i,-4),(100,3,7))
    for d in S:
        m.box('iron',(0,180*d,-9),(100,26,18))
        m.box('gold',(0,176*d,101),(100,9,10))
        m.box('copper',(0,176*d,47),(100,5,6))
    publish('DeckNet',m)
    m=Mesh(411)
    for d in S:
        m.box('iron',(0,d*177,53),(8,9,102))
        m.box('gold',(0,d*188,17),(12,16,27))
    for x0,x1,y0,y1 in [(-66,-46,203,203),(-46,0,203,234),(0,46,234,203),(46,66,203,203)]:
        def polygon(q):
            m.face('dark',q)
            m.face('coal',list(reversed(q)))
        for d in S:
            polygon([(x0,d*y0,-23),(x1,d*y1,-23),(x1,d*y1,356),(x0,d*y0,356)])
            for j in range(4):
                def v(x,y,a):
                    t=pi*a/8
                    return (x,d*(142+(y-142)*cos(t)),355+(y-142)*sin(t))
                polygon([v(x0,y0,j),v(x1,y1,j),v(x1,y1,j+1),v(x0,y0,j+1)])
        polygon([(x0,-142,213+y0),(x1,-142,213+y1),(x1,142,213+y1),(x0,142,213+y0)])
        polygon([(x0,-y0,-23),(x1,-y1,-23),(x1,y1,-23),(x0,y0,-23)])
    for d in S:
        stroke(m,'iron',(0,234*d,-18),(0,234*d,357),9)
        stroke(m,'copper',(0,197*d,18),(0,197*d,342),4)
        lampion(m,0,186*d,279)
    publish('Pleat',m)
    m=Mesh(713)
    # Display copy only. The game positions each of the eight folds separately.
    for i in range(8):
        a=Mesh(109)
        for d in S:
            for x1,x2,y1,y2 in [(-52,0,199,234),(0,52,234,199)]:
                q=[(x1,d*y1,-23),(x2,d*y2,-23),(x2,d*y2,421),(x1,d*y1,421)]
                a.face('dark',q)
                a.face('coal',list(reversed(q)))
            a.box('iron',(0,234*d,200),(14,12,430))
            a.box('gold',(0,170*d,101),(102,8,7))
            a.box('iron',(0,170*d,48),(10,9,106))
        a.box('dark',(0,0,423),(102,446,19))
        for x in range(-47,51,10):a.box('Steel',(x,0,-2),(3,358,6))
        for y in range(-181,182,14):a.box('iron',(0,y,-4),(101,3,7))
        merge(m,a,((i-3.5)*100,0,0))
    publish('BellowDisplay',m)
def assembly():
    m,c=Mesh(1),Mesh(2)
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
        m.tube('gold',(x+81,-287,384),((-914 if x<0 else 914),-287,393),12,12,12)
    for d in S:
        for a,b,z in [(-1660,-1044,302),(1123,1583,210),(1583,2043,210)]:
            m.box('iron',((a+b)*.5,d*827,z),(b-a,34,48))
            m.box('gold',((a+b)*.5,d*849,z),(b-a,9,16))
            for x in (a,b):cast(m,x,d,807,867,z,34,'copper')
        for x,z in [(-1044,302),(1123,210)]:
            stroke(m,'copper',(x,d*880,z),((676 if x>0 else -676),d*880,284),19)
    publish('PilotDisplay',m)
def railway():
    m=gear('Gauge')
    for d in S:
        for a,b,h,l,k in [(797,954,6,-34,'stone'),(954,1010,-34,-56,'dark'),(1010,1182,-56,19,'stone'),(1182,1331,19,-83,'stone')]:
            m.face(k,[(-67,d*a,h),(67,d*a,h),(67,d*b,l),(-67,d*b,l)],(0,0,-500))
        if d<0:m.box('stone',(0,0,-106),(129,1562,161))
        m.box('dark',(0,996*d,4),(128,102,4))
    publish('Embankment',m)
    m=Mesh(200)
    for d in S:
        y=1640*d
        m.box('stone',(0,y,35),(378,336,451))
        for x in (-104,104):
            for v in S:
                m.box('iron',(x,y+v*80,1794),(40,43,3230))
                for i in range(10):
                    z=239+310*i
                    stroke(m,'copper',(x,y-80*v,z),(x,y+80*v,z+310),14)
                    m.box('iron',(x,y+v*80,z),(63,72,25))
            stroke(m,'iron',(x,y,2491),(x,d*975,3346),41)
            for i in range(6):
                a=270*i*d
                stroke(m,'iron',(x,a,3367),(x,a+135*d,3633),14)
                stroke(m,'iron',(x,a+135*d,3633),(x,a+270*d,3367),14)
        for h in (3377,3632):m.box('iron',(d*99,0,h),(53,3424,48))
        lampion(m,-141,1334*d,3150)
    m.box('iron',(0,0,3345),(183,2344,515))
    for z in (3120,3562):m.box('gold',(0,0,z),(218,2381,26))
    publish('Gantry',m,True)
    m=Mesh(235)
    for i in range(6):
        for j in range(4 if i<4 else 3):
            m.box('wood',((i%3)*16,j*48-75,26+i*32),(889,44,32),j*.83)
    for x in (-351,306):m.box('iron',(x,0,112),(17,224,225))
    for i in range(5):butt(m,512,i*111-151,0,48)
    publish('Worksite',m,True)
    m=Mesh(445)
    m.box('stone',(0,0,43),(658,506,139))
    m.box('wood',(0,0,284),(581,431,347))
    for d in S:
        m.box('dark',(0,d*148,537),(722,374,41),90,-d*29)
        m.box('light',(122,d*221,304),(187,12,131))
        for i in (-1,0,1):m.box('iron',(120+i*89,d*232,304),(13,24,142))
        for i in range(10):m.box('iron',(-317+i*69,d*148,561),(374,9,10),90,-d*29)
        m.box('iron',(-107,d*222,229),(153,21,254))
        lampion(m,-202,246*d,313)
        for k in S:m.box('grey',(k*279,d*215,291),(36,36,357))
    cyl(m,'iron',-190,98,522,229,37)
    publish('SwitchCabin',m,True)
    m=Mesh(136)
    cyl(m,'iron',0,0,0,614,17)
    m.box('iron',(0,0,568),(32,187,127))
    for d in S:
        m.box('gold',(0,d*65,570),(37,40,58))
        m.box('iron',(0,0,605),(59,209,11))
    m.box('gold',(0,0,165),(63,64,92))
    stroke(m,'iron',(0,0,184),(0,-58,261),10)
    cyl(m,'rust',0,-58,248,23,14)
    publish('Semaphore',m)
materials()
joins()
assembly()
railway()
(s/'citygear.json').write_text(json.dumps(report,indent=2))
