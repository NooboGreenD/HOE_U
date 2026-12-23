import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_core import *

def hut(i):
    m=Mesh(313+i);q=m.rng
    R=410+60*i;h=320+i*47
    m.tube('dark',(0,0,-55),(0,0,-10),R+81,R+86,20,'fir')
    for j in range(16):
        t=(j+.5)*pi/8
        def p(a,r,z):return r*sin(a),r*cos(a),z
        x,y,_=p(t,R,0)
        art.post(m,x,y,h+6,-570,17)
        if j==15:continue
        a=t+pi/16
        x,y,_=p(a,R*.98,0)
        for z in range(0,h,32):
            if j%3==0 and 93<z<225:continue
            m.box(q.choice(['wood','dark','oak']),(x,y,z+12),(R*.39,22,32),-degrees(a))
        if j%3==0:
            m.box('light',(x,y,158),(R*.37,7,130),-degrees(a))
            for z in (96,151,221):m.box('dark',(x,y,z),(R*.41,34,10),-degrees(a))
            m.box('dark',(x,y,155),(9,35,131),-degrees(a))
    # Overlapping shingle skirts, weather cap and smoke louvre
    for level in range(2+i):
        r=R*(1.38-.326*level);b=h+level*167
        m.tube('dark',(0,0,b-38),(0,0,b+191),r,r*.48,22,'oak')
        for j in range(40):
            a=2*pi*j/40+.123*level
            beam(m,q.choice(['wood','oak','grey','dark']),p(a,r+q.uniform(3,29),b-34+q.uniform(-12,10)),p(a,r*.51,b+193),r*.139,18)
        ring(m,'teal',(0,0,b+169),r*.56,11,24)
    m.tube('copper',(0,0,b+186),(0,0,b+268),83,79,12)
    m.tube('teal',(0,0,b+265),(0,0,b+342),143,7,14)
    art.lantern(m,120,R+8,177)
    m.box('fir',(0,-192,76),(301,104,15))
    for x in [-122,122]:
        for y in [-224,-160]:m.box('dark',(x,y,34),(15,15,99))
        butt(m,2*x,63,-7)
    art.lantern(m,87,-212,85)
    return m
def still():
    m=Mesh(86)
    for x,y,r in [(0,0,95),(-172,-60,57),(166,-42,49)]:
        for a,b,w,v in [(0,69,1,1),(69,206,.91,.94),(206,267,.94,.33),(267,301,.33,.31)]:
            m.tube('iron' if not a else 'copper',(x,y,a),(x,y,b),w*r,v*r,18,'gold')
            ring(m,'teal',(x,y,a),w*r,7,18)
        if x:curved_pipe(m,'gold',[(x,y,298),(x,y,364),(0,0,415),(0,0,300)],10)
    for j in range(113):
        def coil(t):return 98*cos(t*.32),98*sin(t*.32),74+t*1.14
        m.tube('teal',coil(j),coil(j+1),5,5,6)
    curved_pipe(m,'teal',[(0,0,78),(0,152,78),(0,220,181),(0,274,181),(0,274,120)],11)
    butt(m,0,275,0,37)
    return m
def fen():
    for i in range(2):publish('Lodge'+str(i),hut(i))
    publish('Alembic',still())
    for k,deck,homes in [('marsh',-3410,[(-31,-31),(-38,-13),(-34,4),(-42,26),(-61,15),(-69,-9),(-56,-28)]),
                         ('eastbank',-4090,[(-47,-7),(-55,14),(-67,34),(-84,3)])]:
        m=Mesh(18)
        def walk(a,b,w=257):plankway(m,[a,b],w,True,False)
        def shore(y):return (-2080+y*.068 if k=='marsh' else -3080-y*.328,y,deck)
        for i,(x,y) in enumerate(homes):
            t=i%2;z=max(deck+64+(i%3)*49,height(k,x,y)+93)
            put('Lodge'+str(t),k,x,y,z,-90,label=k+'_Lodge'+str(i))
            a=shore(y*100)
            if i>=4 or (k=='eastbank' and i==3):a=((-5040 if k=='marsh' else -7070),y*100,deck+75)
            walk((x*100+405+t*60,y*100,z-10),a)
            art.lantern(m,a[0]-153,a[1]+148,a[2]+93)
            art.post(m,a[0]-153,a[1]+148,a[2]+93,a[2]-410)
        walk(shore(-3800),shore(3920),318)
        if k=='marsh':
            walk((-5040,-2800,deck+75),(-5040,1760,deck+75))
            walk((-5040,-440,deck+75),shore(-440))
            walk((-5040,1650,deck+75),shore(1650))
            walk(shore(3880),(-1660,5260,-3550))
        else:
            walk((-7070,300,deck+75),shore(300))
            walk((-7070,300,deck+75),(-10200,410,-4170))
        for y in [-1950,1130,2840]:
            a=shore(y);b=(a[0]+1420,y,deck-120)
            walk(a,b,475 if y==1130 else 319)
            for s in (-1,1):art.post(m,b[0],y+150*s,b[2]+76,b[2]-680)
            butt(m,b[0]-140,y+96,b[2]+14,30)
        x,y,z=shore(1130)
        walk((x-20,y+391,z),(x+819,y+391,z),417)
        put('Alembic',k,(x+436)/100,(y+446)/100,z,0,label=k+'_Still')
        for y in [-3100,-670,2090,3610]:
            x,y,z=shore(y);lamp(m,x+129,y,z,-1,'rust')
        publish(k+'Walk',m);put(k+'Walk',k,z=0)
    finish('fen')
    rows.clear()
def derrick():
    m=Mesh(981)
    for z,r in [(0,212),(53,161),(106,134)]:m.tube('iron' if z!=53 else 'teal',(0,0,z),(0,0,z+53),r,r,22,'gold')
    for s in (-1,1):
        for y in (-139,139):beam(m,'oak',(s*94,y,114),(s*67,-23,619),38)
        beam(m,'fir',(s*63,-272,229),(s*38,655,855),46)
        beam(m,'dark',(s*63,21,222),(s*43,531,769),26)
        cable(m,(s*76,-198,189),(s*76,-23,648),14,6,'iron')
        cable(m,(s*76,-23,648),(s*36,648,883),17,6,'iron')
        ring(m,'gold',(s*115,0,371),104,14,24,'x')
        for j in range(22):
            a=2*pi*j/22
            y,z=118*cos(a),371+118*sin(a)
            m.box('iron',(s*115,y,z),(25,18,18))
            if j%3==0:m.tube('teal',(s*115,0,371),(s*115,y,z),7,8,6)
    for y,z,r in [(0,371,45),(650,852,35),(-20,620,49)]:m.tube('iron',(-137,y,z),(137,y,z),r,r,16,'gold')
    cable(m,(-10,16,441),(-10,642,882),22,6)
    for x in (-17,17):m.tube('wood',(x,666,857),(x,666,337),5,5,6)
    ring(m,'teal',(0,666,301),38,9,15,'y')
    shoe(m,'rock',(0,-230,231),(212,114,186),17)
    art.lantern(m,0,-230,330)
    return m
def quay(i):
    m=Mesh(452+i);q=m.rng
    # Cargo terrace projects out over the circular sea wall.
    m.box('rock',(0,83,-356),(2350,1470,690))
    for j in range(7):
        x=-1180
        while x<1160:
            w=min(1180-x,q.randint(133,238))
            if w<7:break
            shoe(m,q.choice(['rock','stone','rock']),(x+w/2,814+q.uniform(-4,6),-50-j*97),(w-3,146,94),9,2)
            x+=w
    for j in range(12):
        for l in range(10):
            m.box(q.choice(['rock','rock','stone']),(-1084+197*j,-575+153*l,-13),(195,150,26),q.uniform(-.45,.45))
    for s in [-1,1]:
        x=s*1104
        for y in range(-530,860,224):
            m.box('rock',(x,y,-273),(177,219,541))
            if y>330:
                art.post(m,x,y,102,-689,25)
                ring(m,'iron',(x,y,84),31,6)
        lamp(m,x,-461,0,-s,'paint')
        ring(m,'iron',(s*678,935,-134),62,12,16,'y')
        for z in [-42,-205]:m.tube('teal',(s*675,892,z),(s*675,947,z),23,23,10)
    for j in range(3):
        x=q.randint(-1080,728)
        wild(m,[(x,900,-495),(x-34,899,-245),(x+87,902,-133),(x+176,898,-112),(x+251,892,-14)],26)
    for j in range(7):
        x=((-837 if i==0 else 748)+q.randint(-75,84))
        if j%2:crate(m,x,-350+155*j,0,'oak')
        else:butt(m,x,-350+155*j,0,q.randint(32,47))
    if i:awning(m,-588,-261,0,'spruce')
    else:
        for j in [-1,1]:art.post(m,212+j*313,-314,281,-54,13)
        for h in range(76,282,29):cable(m,(-101,-314,h),(525,-314,h),53,2,'wood')
        for j in range(18):
            t=j/17
            m.tube('wood',(-101+t*626,-314,76-212*t*(1-t)),(-101+t*626,-314,282-212*t*(1-t)),2,2,4)
    return m
def quays():
    publish('SteamTug',tug());publish('Derrick',derrick())
    for j in range(2):publish('Wharf'+str(j),quay(j))
    for j,a in enumerate([20,49,76,102,131,160,-19,199]):
        x,y=polar(168,a);yaw=90-a
        put('Wharf'+str(j%2),'harbour',x,y,-4162,yaw,label='Quay_'+str(j))
        if j not in (2,5):
            dx,dy=polar(4 if j%2==0 else -4,a-90)
            u,v=polar(162.6,a)
            put('Derrick','harbour',u+dx,v+dy,-4161,yaw+(-12 if j%2 else 17),label='Hoist_'+str(j))
        if j in (1,4,6):
            put('SteamTug','harbour',*polar(155.1,a),-4500,90-a,label='Tug_'+str(j))
    finish('quays');rows.clear()
if __name__=='__main__':fen();quays()
