"""Final train section conventions, in centimetres."""
import math
from build_et20 import Mesh,kit,merge,cyl,pipe,lampion,boiler,ring,turret,rail,solid,slab,stair,seat,table,stroke,pi,sin,cos,S,console,fit,technical,upper
from et20_roles import roles,paint
from et20_interiors import district,stack,bunk
titles=['КАССА','ПАРОВАЯ','МАСТЕРСКАЯ','КУЗНИЦА','ПОЧТА','СКЛАД','РЫНОК','РЯДЫ','ТОРГИ','БИРЖА','ЛАЗАРЕТ','ПАЛАТЫ','ПЛОЩАДЬ','БИБЛИОТЕКА','ЛЮКС','РЕСТОРАН','КУПЕ','АРТЕЛЬ']
names=dict(zip(roles,titles),HL01='РУБКА',Tender='ВОДА')
def text_plate(m,label,x,y,z,w=247):
    m.box('gold',(x,y,z),(14,w+14,58))
    m.box('dark',(x,y,z),(19,w,49))
    for k in S:
        plate=Mesh()
        kit.sign(plate,label,(0,0,0),min(31,w/len(label)),1,'cream')
        merge(m,plate,(x+11*k,y,z),-90*k)
        stroke(m,'copper',(x,y+k*w*.37,z+30),(x,y+k*w*.37,752),3)
def stores(m,c,r):
    for x in (-1657,1578):text_plate(m,names[r],x,0,567)
    if r in ('Tender','HL01'):return
    for d in S:
        for x in (454,1048) if d==1 else (-960,777):
            y=d*621
            for z in (142,268,394,520):
                solid(m,c,'dark',(x,y,z),(502,263,18))
                m.box('copper',(x,y-129*d,z),(488,12,17))
                for j in range(4):
                    h=57+((j*37+z*13)%48)
                    xx=x-177+118*j
                    m.box('grey' if j%2 else 'wood',(xx,y,z+11+h/2),(109,234,h))
                    for k in S:m.box('iron',(xx+37*k,y,z+11+h/2),(7,239,h+3))
                    m.box('cream',(xx,y-119*d,z+42),(31,4,19))
            for a in S:
                for b in S:m.box('iron',(x+249*a,y+122*b,367),(16,17,534))
def tender(m,c):
    for d in S:
        solid(m,c,'iron',(0,d*867,1062),(4521,45,576))
        solid(m,c,'dark',(d*2250,0,1062),(52,1757,576))
        for j in range(14):
            x=-2123+j*326
            m.box('spruce',(x,d*897,1064),(311,16,462))
            m.box('copper',(x-149,d*912,1064),(20,21,491))
            for z in (872,1261):m.tube('gold',(x-149,d*911,z),(x-149,d*938,z),9,9,7)
        for x in (-1800,-922,595,1670):
            if d==1 and x<0:continue
            console(m,c,x,d*574)
            for k in range(3):
                m.box('paint',(x+63,d*(542+36*k),1027),(45,32,175))
                stroke(m,'gold',(x+42,d*(542+36*k),974),(x+18,d*(542+36*k),1003),6)
            pipe(m,'copper',[(x+47,d*679,834),(x+47,d*679,1220),(x+267,d*679,1220),(x+267,d*679,1331)],13)
        for z in (1204,1261):stroke(m,'gold',(-2220,d*403,z),(2220,d*403,z),13)
        for x in (-1932,-1140,-349,483,1254,1946):lampion(m,x,d*304,1206)
        boiler(m,-2000,1999,d*421,1490,287,'paint')
        for x in (-1988,1990):
            m.tube('iron',(x,421*d,1490),(x+(79 if x>0 else -79),421*d,1490),282,213,28)
        for x in (-904,967):
            cyl(m,'iron',x,d*421,1734,107,94)
            cyl(m,'copper',x,d*421,1832,63,100,159,24)
            ring(m,'gold',(x,421*d,1894),154,11,26)
            cyl(m,'coal',x,d*421,1894,3,142,n=24)
            pipe(m,'gold',[(x,d*644,1602),(x,d*838,1602),(x,d*838,1300)],19)
        rail(m,-2088,2088,d*818,1332)
    solid(m,c,'iron',(0,0,1325),(4550,1783,31))
def motor(m,c):
    for d in S:
        for y in (-632,-724):
            pipe(m,'copper',[(d*653,y,415),(d*653,y,660),(d*1216,y,660),(d*1216,-117,675),(d*580,477,675),(d*451,477,508)],21)
        x=429*d
        m.box('iron',(x,-518,345),(81,92,409))
        m.tube('copper',(x,-671,384),(x,-287,384),48,48,20)
        ring(m,'gold',(x,-473,384),69,15,20,'y')
        for k in S:
            stroke(m,'iron',(x,-471,384),(x+k*148,-479,140),26)
        m.tube('iron',(914*d,-286,393),(1077*d,-286,393),65,65,20)
        for dx in (931,1011,1062):m.tube('copper',(dx*d,-286,393),((dx+12)*d,-286,393),75,75,18)
        for z in (173,584):stroke(m,'iron',(996*d,-288,393),(996*d,-443,z),19)
        for a in (110,294,490,708):
            pipe(m,'gold',[(a*d,-598,473),(a*d,-598,661),(a*d,-384,675)],8)
def armoured(m,r):
    if r=='Hall':return
    for d in S:
        for j in range(12):
            x=-2035+370*j
            if (j in (1,5,9) and r in ('Clinic','Ward','Dining','Tail','Commons')) or (j in (2,8) and r in ('Power','Post','Workshop','Auction','Exchange')):continue
            m.box(paint(r),(x,d*867,1251),(336,30,821))
            m.box('dark',(x,d*843,1251),(321,12,805))
            if r in ('Workshop','Forge','Freight','Power'):
                for k in S:m.box('copper',(x,d*893,1153),(485,15,17),0,k*53)
            if r in ('Clinic','Ward'):
                for w,h in [(121,35),(35,121)]:m.box('teal',(x,d*899,1075),(w,18,h))
        for j in S:
            m.box(paint(r),(d*2261,j*548,1286),(34,651,924))
        m.box('iron',(d*2262,0,1797),(39,1742,164))
    if r in ('Workshop','Forge','Freight'):
        for i in range(-2,3):
            m.box('iron',(i*771,0,1932),(633,439,229))
            m.box('copper',(i*771,0,2061),(671,514,34),0,8)
    if r in ('Ward','Clinic'):
        for x in ((-1420,1420) if r=='Clinic' else (0,)):
            turret(m,x,0,1846,259,283,False)
    if r=='Dining':
        for d in S:
            for x in (-1355,0,1331):turret(m,x,d*648,1856,162,362)
    if r=='Tail':
        for d in S:boiler(m,-1930,1778,526*d,1910,153,'spruce')
def city(r):
    if r in ('Tender','HL01'):
        m,c=Mesh(784),Mesh(507)
        technical(m,c,r)
        if r=='HL01':
            from hl01_engine import traction
            traction(m,c)
            motor(m,c)
        else:tender(m,c)
    elif r in ('Rows','Market','Library','Sleeper','Habitat'):
        from et20_rooms import rooms
        m,c=rooms(r)
    else:
        m,c=district(r)
        armoured(m,r)
        if r in ('Hall','Commons'):
            from et20_rooms import gallery
            gallery(m,c,r)
    stores(m,c,r)
    return m,c
