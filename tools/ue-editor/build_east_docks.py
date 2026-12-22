"""E09 Port. All five meshes use the original harbour actor's local space, with sea at zero."""
from pathlib import Path
import math,sys
from math import sin,cos,pi,radians,degrees
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_east_landmarks import base,publish,mats,polar
from build_east_precincts import lamp
for key,name in [('iron','Kit/Materials/MI_Kit_BlackMetal'),('red','Environment/Ashwood/Materials/MI_Dress_KilnBrick'),
                 ('wood','Environment/Ashwood/Materials/MI_Dress_Bark'),('plank','Environment/West/Materials/MI_West_GreyWood')]:
    mats[key]=u.load_asset('/Game/HOE/Art/'+name)
assert all(mats.values())


def quay(angle,r,along=0):
    a=radians(angle)
    return -6252.9+r*cos(a)-along*sin(a),-47.5+r*sin(a)+along*cos(a)


def cargo(m,x,y,h,a,drum=False):
    if drum:
        for i,j,r,t,material in [(0,67,48,57,'wood'),(67,140,57,48,'wood'),
                                  (13,24,52,54,'iron'),(63,73,58,58,'iron'),(112,123,53,52,'iron')]:
            m.tube(material,(x,y,h+i),(x,y,h+j),r,t,10)
    else:
        m.box(m.rng.choice(['wood','timber','red']),(x,y,h+69),(142,141,138),a)
        for z in [12,122]:
            m.box('plank',(x,y,h+z),(151,153,15),a)
        for sign in (-1,1):
            t=radians(a)
            m.box('wood',(x+sign*74*cos(t),y+sign*74*sin(t),h+70),(12,166,15),a)
            m.box('plank',(x+sign*75*sin(t),y-sign*75*cos(t),h+71),(167,11,14),a,33)
            dx,dy=polar(t,sign*54)
            m.box('iron',(x+dx,y+dy,h+71),(10,148,142),a)


def string(m,x,y,xx,yy,h,sag):
    def p(i):
        t=i/16
        return x+t*(xx-x),y+t*(yy-y),h-sag*4*t*(1-t)
    for i in range(16):
        m.tube('iron',p(i),p(i+1),2.6,2.6,4)
        if i%2:
            a,b,z=p(i)
            m.tube('iron',(a,b,z),(a,b,z-25),6,9,5)
            m.tube('warm',(a,b,z-25),(a,b,z-53),14,9,6)


def gallery():
    m=base.Mesh(940)
    for a in [-82,-75,-69,-63,-57,-51,-45,-39,-18,-10,10,18,37,57,61,81]:
        for i in range(2):
            for j in range(-1,2):
                x,y=quay(a,17118+i*165,j*158)
                drum=m.rng.random()<.30
                cargo(m,x,y,340,a,drum)
                if i and not drum and m.rng.random()<.75:cargo(m,x,y,479,a,False)
        if a in (-82,-39,37,61):lamp(m,*quay(a,17432,340),333,1)
    for start in [-79.6,-55.6,35.8]:
        prev=None
        for n in range(5):
            x,y=quay(start+4*n,17741)
            m.tube('iron',(x,y,290),(x,y,1110),15,9,6)
            m.tube('gold',(x,y,1090),(x,y,1171),27,4,8)
            if prev:string(m,*prev,x,y,1070,98)
            prev=(x,y)
    return m


def building(m,x,y,w,d,h,yaw,mat='red',roof='stone',base_z=333):
    a=radians(yaw)
    def pt(i,j,z):return x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a),z+base_z
    m.box('slate',pt(0,0,-62),(w+63,d+63,253),yaw)
    m.box(mat,pt(0,0,h/2),(w,d,h),yaw)
    m.box('stone',pt(0,0,96),(w+36,d+37,73),yaw)
    m.box('plank',pt(0,0,h-51),(w+46,d+46,64),yaw)
    for sign in (-1,1):
        m.face(mat,[pt(-w/2,sign*d/2,h-2),pt(w/2,sign*d/2,h-2),pt(0,sign*d/2,h+w*.347)],pt(0,0,0))
        m.box(roof,pt(sign*w*.25,0,h+w*.1735),(.647*w,d+111,56),yaw,-sign*34.8)
        m.box('wood',pt(0,sign*(d*.5+14),254),(.41*w,28,511),yaw)
        for f in [-1,1]:
            m.box('iron',pt(f*w*.21,sign*(d*.5+32),260),(43,38,525),yaw)
            m.box('plank',pt(f*w*.1,sign*(d*.5+47),251),(.45*w,20,19),yaw,sign*f*64)
        m.box('gold',pt(0,sign*(d*.5+35),534),(w*.49,67,46),yaw)
        for k in range(4):
            m.box('iron',pt((k-1.5)*w*.17,sign*d*.5,h-236),(w*.123,45,227),yaw)
        for j in range(7):
            yy=(j-3)*d*.142
            m.box('stone',pt(sign*.5*w,yy, .5*h),(68,36,h),yaw)
            if j==6:continue
            for z in (.34*h,.74*h):
                ctr=yy+.071*d
                m.box('iron',pt(sign*.5*w,ctr,z),(31,d*.081,h*.236),yaw)
                m.box(m.rng.choice(['roof','warm','stone','stone']),pt(sign*(.5*w+16),ctr,z),
                      (9,d*.072,h*.21),yaw)
                m.box('wood',pt(sign*(.5*w+20),ctr,z),(14,14,h*.216),yaw)
                m.box('plank',pt(sign*(.5*w+20),ctr,z-h*.12),(73,d*.105,25),yaw)
    m.box('iron',pt(0,0,h+w*.345),(91,d+155,62),yaw)
    for j in (-.32,.32):
        m.box('red',pt(w*.23,d*j,h+w*.29),(134,130,515),yaw)
        m.box('slate',pt(w*.23,d*j,h+w*.29+237),(176,176,81),yaw)


def tower(m,x,y):
    # Trestle bracing and riveted water tank in ref-94.
    def p(i,z,r):return (x+r*cos(i*pi/4),y+r*sin(i*pi/4),z)
    for i in range(8):
        m.tube('stone',p(i,202,803),p(i,555,803),137,118,6)
        m.tube('wood',p(i,535,803),p(i,3852,506),65,52,6)
        for j in range(4):
            z=535+j*825
            r=803-j*74
            m.tube('iron',p(i,z,r),p(i+1,z,r),32,32,5)
            m.tube('wood',p(i,z,r),p(i+1,z+825,r-74),27,26,5)
            m.tube('wood',p(i+1,z,r),p(i,z+825,r-74),27,26,5)
    for mat,b,t,r,s in [('iron',3800,3970,927,927),('timber',3970,5230,774,794),
                         ('roof',5230,5740,927,83),('gold',5720,6070,52,14)]:
        m.tube(mat,(x,y,b),(x,y,t),r,s,24)
    for z in range(3980,5240,249):
        m.tube('iron',(x,y,z),(x,y,z+47),809,809,24)
    for i in range(32):
        a,b=i*pi/16,(i+1)*pi/16
        xx,yy=x+902*cos(a),y+902*sin(a)
        m.tube('iron',(xx,yy,3960),(xx,yy,4107),7,7,5)
        m.tube('iron',(xx,yy,4107),(x+902*cos(b),y+902*sin(b),4107),6,6,5)
    m.tube('copper',(x,y,321),(x,y,3980),96,96,10)


def works():
    m=base.Mesh(942)
    for x,y,w,d,h in [(-5570,-28060,1230,2980,1100),(-7320,-28750,1390,3570,1250),
                      (-9350,-28100,1450,2360,922),(-6890,-21410,1420,2740,1107),
                      (-9520,-21840,1320,2950,931),(-11480,-21750,1080,1710,850)]:
        building(m,x,y,w,d,h,0)
    tower(m,-5320,-24370)
    for x,y,h in [(-5550,-30950,5540),(-7590,-31700,4760),(-8820,-24340,3860)]:
        m.tube('slate',(x,y,195),(x,y,812),627,510,10)
        m.tube('red',(x,y,780),(x,y,h),368,183,16)
        for p in (1100,1950,2760,h-461,h-99):
            rad=409-(p-780)*185/(h-780)
            m.tube('iron',(x,y,p),(x,y,p+80),rad,rad,16)
        m.tube('iron',(x,y,h),(x,y,h+24),159,159,16)
    for i in range(11):
        cargo(m,-7180-i*284,-25090,333,0,i%3==0)
    for i in range(7):
        lamp(m,-4360-i*1190,-25740,332,1)
    return m


def fishmarket():
    m=base.Mesh(948)
    for k in range(5):
        x=-4730-k*881
        y=27100
        for t in (1,-1):
            for s in (1,-1):
                m.box('wood',(x+323*t,y+467*s,549),(31,31,578))
            for i in range(6):
                m.box('pale' if i%2==0 else ('copper' if k%2 else 'roof'),
                      (x+201*t,y-452+i*181,839),(452,186,23),0,-t*18)
        m.box('wood',(x,y,421),(670,794,181))
        for t in (-1,1):
            for j in range(4):
                cargo(m,x+t*156,y-298+j*194,512,0,(j+k)%3==0)
    building(m,-5700,29900,1330,2570,1038,90,'pale','copper')
    building(m,-8110,30300,1530,1800,986,90,'red','roof')
    for i in range(7):
        x=-3880-i*895
        lamp(m,x,28180,334,1)
        if i:string(m,x,28180,x+895,28180,743,102)
    return m


def belfry():
    m=base.Mesh(941)
    x,y=-10280,30460
    m.box('slate',(x,y,366),(1626,1626,445))
    for mat,b,t,r,s in [('red',477,2340,948,884),('slate',2320,2480,975,975),('pale',2480,3870,803,774),
                        ('gold',3870,4010,923,923),('iron',4010,4800,662,652),('pale',4800,4960,819,819),
                        ('roof',4960,5550,977,540),('roof',5550,7550,540,41),('warm',7540,7860,119,90),
                        ('gold',7850,8300,42,6)]:
        m.tube(mat,(x,y,b),(x,y,t),r,s,8)
    for k in range(8):
        a=k*pi/4
        dx,dy=polar(a,699)
        m.tube('pale',(x+dx,y+dy,4000),(x+dx,y+dy,4806),86,64,7)
        a+=pi/8
        dx,dy=polar(a,849)
        m.box('iron',(x+dx,y+dy,1550),(43,127,739),degrees(a))
        def at(r,h=3170,t=0):
            return x+r*cos(a)-t*sin(a),y+r*sin(a)+t*cos(a),h
        for mat,r,size in [('iron',755,281),('gold',773,265),('warm',790,219)]:
            m.tube(mat,at(r-29),at(r),size,size,24)
        m.tube('iron',at(801),at(801,3332,67),13,10,6)
        m.tube('iron',at(801),at(801,3160,-140),13,10,6)
    return m


def wharf():
    m=base.Mesh(947)
    # North of the curved mole. The ferry enters from the opposite side.
    for i in range(56):
        x=-17230+i*97
        m.box('plank' if i%4 else 'timber',(x,-17740,340),(94,1160,57))
        if i%5==0:
            for t in (-1,1):
                y=-17740+t*497
                m.tube('wood',(x,y,-447),(x,y,481),42,39,9)
                m.tube('iron',(x,y,421),(x,y,453),45,45,9)
                if i%10==0 and t==-1:lamp(m,x,y,464,1)
    for j in range(34):
        y=-18310-j*97
        m.box('timber' if j%4 else 'plank',(-12130,y,340),(808,94,58))
        if j%5==0:
            for s in (-1,1):
                m.tube('wood',(-12130+s*344,y,-340),(-12130+s*344,y,420),33,31,7)
    for i in range(9):cargo(m,-16400+i*363,-18003,368,0,i%3!=0)
    for side in (-1,1):
        for j in range(4):
            x=-15860+j*716
            m.tube('wood',(x,-17740+side*388,331),(x,-17740+side*388,866),22,20,6)
        m.box('roof',(-14787,-17740+side*246,903),(586,2640,37),90,-side*19)
    return m


if __name__=='__main__':
    for name,fn in [('Cargo',gallery),('Works',works),('Market',fishmarket),('Clock',belfry),('Wharf',wharf)]:
        publish('SM_E09_'+name,fn())
    print('EAST_DOCKS_BUILT',5)
