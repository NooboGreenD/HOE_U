"""Production courts, working shopfronts and tidal stairs. W06 only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_approach import *

def slip():
    m=Mesh(949)
    for j in range(15):
        y=895+33*j
        m.box('SaltOak',(0,y,-19-16*j),(218,32,31))
        for s in (-1,1):
            m.box('iron',(s*92,y,-3-16*j),(9,9,3))
    for s in [-1,1]:
        beam(m,'Pitch',(s*85,882,-34),(s*85,1390,-278),27,47)
        for y,z in [(904,0),(1140,-120),(1380,-238)]:
            art.post(m,114*s,y,z+96,-600,12)
            ring(m,'copper',(114*s,y,z+79),15,4)
        beam(m,'oak',(s*114,904,96),(s*114,1380,-142),12)
    art.lantern(m,114,904,98)
    publish('TidalSteps',m)
    for j in range(8):
        _,p,y,_=read('quays')['W06_Quay_'+str(j)]
        a=y*pi/180
        dx=580*(1 if j%2 else -1)
        records['W06_TidalSteps%d'%j]=['W06_TidalSteps',[p[0]+dx*cos(a),p[1]+dx*sin(a),p[2]],y,True]

def frontage(i):
    m=Mesh(695+i)
    w=[515,651,459,556][i%4];d=[682,538,602,525][i%4]
    h=330*[3,2,4,3][i%4]
    x=w-75
    curved_pipe(m,'copper',[(x+25,d+88,8),(x+25,d+88,h-49),(x+25,d+132,h),(0,d+132,h)],10)
    for z in range(60,h-40,208):ring(m,'iron',(x+25,d+88,z),13,4)
    if i<4:
        # Projecting loft hoist with iron cheek plates and a suspended tackle.
        z=h+99
        beam(m,'Pitch',(0,d,z),(0,d+385,z),31,33)
        for s in [-1,1]:beam(m,'SaltOak',(s*135,d+47,z-118),(0,d+265,z),16)
        ring(m,'gold',(0,d+341,z-37),39,8,18,'x')
        m.tube('iron',(-22,d+341,z-37),(22,d+341,z-37),17,17,10)
        cable(m,(0,d+378,z-37),(0,d+378,383),4,4)
        ring(m,'iron',(0,d+378,350),33,6,14,'x')
    else:
        cable(m,(-w,d+90,586),(w,d+90,572),88,4)
        for j in range(8):
            t=.12+.104*j
            z=586-t*14-352*t*(1-t)
            size=m.rng.randint(59,134)
            m.box(m.rng.choice(['Wine','Shell','Ochre','FadedBlue']),(w*(2*t-1),d+90,z-size/2),(76,6,size),m.rng.uniform(-7,7),-6)
    publish('Loft%d'%i,m)

def shed(i):
    m=Mesh(7103+i);q=m.rng
    paint=['Wine','Verdigris','FadedBlue','Ochre','Oxblood','Pitch'][i]
    shoe(m,'Reef',(0,0,-52),(1172,891,129),55,5)
    for j in range(-14,15):m.box('SaltOak',(39*j,0,14),(37,835,14))
    for x in [-520,0,520]:
        for s in [-1,1]:
            art.post(m,x,s*350,390,-11,19)
            for z in (55,322):ring(m,'iron',(x,s*350,z),22,5)
            beam(m,'SaltOak',(x,s*350,254),(x,s*172,388),24)
        for s in [-1,1]:beam(m,'Pitch',(x,0,559),(x,s*431,368),31)
    for j in range(25):
        x=(j-12)*45
        for s in [-1,1]:
            beam(m,paint if j%4 else 'Bluestone',(x,0,575),(x,s*450,374),44,23)
        m.box('SaltOak',(x,-357,194),(43,24,355))
    m.tube('copper',(-596,0,582),(596,0,582),17,17,12)
    for s in [-1,1]:
        art.lantern(m,s*483,377,212)
        for t in range(3):butt(m,s*483,114*t-170,23,38)
    if i%3==0:
        # Condenser, riveted drum, flywheel and brass manifold.
        m.tube('iron',(-269,-40,24),(-269,-40,365),113,113,22,'copper')
        for z in range(47,367,63):ring(m,'copper',(-269,-40,z),116,8,22)
        curved_pipe(m,'copper',[(-260,-38,351),(-260,-38,421),(184,-38,421),(184,-38,82)],22)
        for j in range(13):
            a=2*pi*j/13
            beam(m,'iron',(185,71,172),(185+138*cos(a),71,172+138*sin(a)),13)
        ring(m,'gold',(185,71,172),147,14,30,'y')
        for z in (382,662,750):ring(m,'iron',(-260,-165,z),57,9)
        m.tube('Bluestone',(-260,-165,25),(-260,-165,750),63,49,16)
    elif i%3==1:
        for j in range(5):crate(m,j*154-310,-208,22,'oak')
        for j in range(4):crate(m,j*154-251,-208,120,'fir')
        m.box('Pitch',(0,127,122),(706,122,21))
        for s in [-1,1]:
            m.box('oak',(s*283,127,68),(35,101,103))
            ring(m,'copper',(s*163,127,148),63,8)
            m.tube('iron',(s*163,127,128),(s*163,127,150),62,62,18,'gold')
        beam(m,'iron',(0,131,121),(0,131,303),15)
        beam(m,'gold',(-187,131,295),(187,131,295),12)
        for s in [-1,1]:cable(m,(s*163,131,295),(s*163,131,154),5,4)
    else:
        for j in range(23):
            x=(j-11)*35
            cable(m,(x,0,324),(x+29,41,95),16,3)
        for j in range(9):cable(m,(-395,5*j,322-27*j),(418,5*j,322-27*j),21,3)
        for x in (-314,327):
            for z in range(30,151,15):ring(m,'wood',(x,207,z),68,8,18)
    for row in range(5):
        for col in range(13):
            m.box(q.choice(['Reef','rock','Bluestone']),((col-6)*92,470+row*61,-14),(90,59,39),q.uniform(-.6,.6))
    for s in (-1,1):
        m.box('iron',(s*412,508,6),(189,77,5))
        for j in range(10):m.box('Pitch',(s*412+(j-4.5)*17,508,10),(10,59,4))
    publish('DockWorks%d'%i,m)

def cart(i):
    m=Mesh(551+i)
    for s in (-1,1):
        beam(m,'SaltOak',(-111,s*54,65),(259,s*54,80),12)
        m.box('iron',(202,s*54,39),(11,12,78))
        for j in range(3):m.box('oak',(0,s*78,93+j*22),(239,9,20))
        for x in (-97,97):m.box('Pitch',(x,s*84,109),(13,8,90))
        ring(m,'Pitch',(0,s*99,61),55,7,21,'y')
        ring(m,'iron',(0,s*99,61),61,3,21,'y')
        for j in range(10):
            a=pi*j/5
            beam(m,'SaltOak',(0,s*99,61),(55*cos(a),s*99,61+55*sin(a)),6)
    m.tube('iron',(0,-116,61),(0,116,61),13,13,10,'gold')
    for j in range(9):m.box('SaltOak',((j-4)*26,0,76),(25,156,11))
    if i==0:crate(m,-33,0,82,'fir')
    if i==1:
        for x in (-62,34):butt(m,x,0,82,43)
    if i==2:
        for j in range(8):
            m.tube('copper',(-191,j%4*29-44,97+j//4*28),(169,j%4*29-44,97+j//4*28),13,13,10,'Pitch')
    publish('FreightCart%d'%i,m)

def launch(i):
    # 6.2 m mould, scaled to 7.75 m at the berth. Leave the helm well clear.
    m=Mesh(915+i)
    paint=['Wine','FadedBlue','Verdigris','Ochre'][i]
    def frame(t,s,j):
        half=97*(1-.38*t*t-.45*abs(t)**4)*(1-.18*t)
        return (t*(282+j*4),s*half*[.17,.54,.79,.92,.99,1,1.015,1.04][j],
                [-44,-31,-14,5,21,37,48,55][j]+t*t*27+8*t)
    for k in range(24):
        a=k/12-1;b=(k+1)/12-1
        for s in (-1,1):
            for j,mat in enumerate(['Pitch','Pitch','SaltOak',paint,'SaltOak',paint,'gold']):
                v=[frame(a,s,j),frame(b,s,j),frame(b,s,j+1),frame(a,s,j+1)]
                for tri in ([0,1,2],[0,2,3]):
                    m.face(mat,[v[t]for t in tri],(0,0,15))
                    m.face('oak',[(v[t][0],v[t][1]-s*2,v[t][2])for t in tri],(0,500*s,10))
                if k%3==0:beam(m,'Pitch',frame(a,s,j),frame(a,s,j+1),7)
            for j in (3,7):beam(m,'SaltOak',frame(a,s,j),frame(b,s,j),7)
        m.face('Pitch',[frame(a,-1,0),frame(b,-1,0),frame(b,1,0),frame(a,1,0)],(0,0,10))
    for s in [-1,1]:
        for j in range(7):
            m.face(paint,[frame(s,-1,j),frame(s,1,j),frame(s,1,j+1),frame(s,-1,j+1)],(0,0,0))
        for x in (-97,77):
            ring(m,'gold',(x,s*91,63),10,3,12,'x')
        beam(m,'SaltOak',(-178,s*78,73),(151,s*73,68),7)
        m.box('oak',(-183,s*77,74),(72,16,6))
    for x in range(-228,240,19):
        m.box('SaltOak',(x,0,8),(18,166-86*(x/230)**2,7))
    for x in (-148,77,166):
        m.box('oak',(x,0,42),(38,181-46*(x/172)**2,8))
    # Small steam auxiliary aft, towing bitt and cabin light.
    m.tube('iron',(-207,0,12),(-207,0,104),40,38,16,'copper')
    for z in (29,69,101):ring(m,'copper',(-207,0,z),39,4)
    m.tube('Pitch',(-207,0,104),(-207,0,166),14,11,14,'iron')
    ring(m,'gold',(-207,0,163),13,4)
    curved_pipe(m,'copper',[(-175,0,78),(-157,-27,78),(-157,-27,14)],6)
    for z in range(48,79,6):ring(m,'wood',(162,0,z),30,4)
    if i in (1,3):butt(m,105,0,46,26)
    if i==2:shoe(m,'SaltOak',(124,0,72),(88,89,51),7)
    art.lantern(m,231,0,49)
    publish('SteamSkiff%d'%i,m)

def promenade():
    from build_w06_approach import Mesh,beam,publish,lamp,ring,polar,init
    init()
    rows={}
    for i in range(8):
        m=Mesh(871+i);q=m.rng
        start=-20+i*27.5
        for j in range(47 if i==7 else 55):
            a=start+(j+.5)*.5
            yaw=90-a
            def at(r,z):
                x,y=polar(r,a);return x,y,z
            m.box('Reef',at(17780,-345),(165,1540,668),yaw)
            for k in range(8):
                r=17100+192*k
                m.box(q.choice(['Bluestone','Reef','rock','rock','stone']),at(r,-16+q.uniform(-.9,.9)),(r*.008727-1,190,32),yaw)
            # Tide marks and battered courses. Keep all access gaps free of street furniture.
            for k in range(4):
                m.box('Bluestone' if k>=2 else 'Reef',at(16994+k*8,-66-119*k),(147,96,116),yaw)
            gap=min(abs(a-b) for b in (-19,20,36,49,63,76,102,117,131,144,160,184,199))
            if gap<5:continue
            m.box('stone',at(17002,3),(147,113,34),yaw)
            if j%6==0:
                x,y,z=at(17113,0)
                m.tube('Pitch',(x,y,-24),(x,y,97),28,22,10,'iron')
                for h in (24,87):ring(m,'copper',(x,y,h),26,5)
            if j in (9,37):
                x,y,z=at(17260,0)
                lamp(m,x,y,0,1,'rust')
            if j%9==4:
                m.box('Pitch',at(18253,3),(134,78,6),yaw)
                for k in range(7):
                    m.box('iron',at(18224+10*k,8),(133,5,7),yaw)
        name='FerryCurve' if i==7 else 'SaltMole%d'%i
        publish(name,m)
        rows['W06_'+name]=['W06_'+name,[-496877,995104,-4160],0,True]
    return rows

def build():
    init();slip()
    moves=read('streets')['moves']
    for i in range(4):cart(i);launch(i)
    for j in range(8):
        _,p,y,_=read('quays')['W06_Quay_'+str(j)]
        a=y*pi/180
        x=439*(-1 if j%2 else 1)
        records['W06_QuayCart%d'%j]=['W06_FreightCart%d'%(j%4),[p[0]+x*cos(a)-112*sin(a),p[1]+x*sin(a)+112*cos(a),p[2]],y+22-j*7,True]
    for i in range(8):frontage(i)
    for k,(n,p,y,_) in read('wards').items():
        if not n.startswith('Gable'):continue
        _,p,y=moves[k]
        i=int(n[-1])+4*((int(k[-1])+int(k[-3]))%2)
        records[k.replace('Merchant','Loft')]=['W06_Loft%d'%i,p,y,False]
    for i in range(6):shed(i)
    occupied=[]
    for k,row in read('actors').items():
        if not k.startswith('L1_') or 'Lamp' in k:continue
        p=moves[k][1] if k in moves else row['pos']
        occupied.append(((p[0]+496877)/100,(p[1]-995104)/100))
    q=Random(620)
    count=0
    for a in range(6,177,4):
        if any(abs(a-b)<3 for b in [20,49,76,90,102,131,160]):continue
        for r in q.sample([202,225,249,269],4):
            t=a+q.uniform(-1,1)
            x,y=polar(r+q.uniform(-3,3),t)
            if min(hypot(x-u,y-v)for u,v in occupied)<16:continue
            z=height('harbour',x,y)
            if abs(z+4169)>24:continue
            occupied.append((x,y))
            records['W06_DockWorks%02d'%count]=['W06_DockWorks%d'%((count+a//4)%6),[*xy('harbour',x,y),z],90-t+q.uniform(-12,12),True]
            count+=1
            if count>=2 and q.random()<.54:break
    (src/'basin.json').write_text(json.dumps(records))
    print('BASIN_KIT',len(records),count)
if __name__=='__main__':build()

