"""Small static study models for the first rural pass. Run with UE Python."""
import json
import math
import sys
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_east_landmarks import base, hall, polar, publish
from build_east_precincts import cypress


def site(radius=3480,top='earth'):
    m=base.Mesh(radius)
    m.tube('slate',(0,0,-990),(0,0,-58),radius+135,radius,16)
    m.tube(top,(0,0,-58),(0,0,0),radius+15,radius,16)
    return m


def cottage(m,x,y,yaw,stone='pale',roof='brick',w=860,d=1160,h=436):
    a=math.radians(yaw)
    hall(m,x,y,w,d,h,yaw,stone,roof)
    def pt(i,j,z):
        return (x+i*math.cos(a)-j*math.sin(a),y+i*math.sin(a)+j*math.cos(a),z)
    for sign in (-1,1):
        m.face(stone,[pt(t,sign*d/2,h+z) for t,z in [(-w/2,0),(w/2,0),(0,w*.25)]],(x,y,h/2))
        m.box('bark',pt(w*sign*.5,0,65),(32,d,116),yaw)
        for t in (-.32,.32):
            m.box('window',pt(w*sign*.50,d*t,h*.56),(31,d*.129,h*.34),yaw)
            m.box('timber',pt(w*sign*.51,d*t,h*.56),(44,12,h*.36),yaw)
            m.box('slate',pt(w*sign*.51,d*t,h*.39),(58,d*.156,26),yaw)
        m.box('bark',pt(0,sign*d*.5,134),(174,42,268),yaw)
        m.box('gold',pt(0,sign*d*.52,264),(199,36,13),yaw)
    m.box('brick',pt(w*.24,d*.25,h+w*.18),(97,107,w*.41),yaw)
    m.box('stone',pt(w*.24,d*.25,h+w*.39),(117,127,33),yaw)


def chimney(m,x,y,h):
    m.tube('brick',(x,y,-30),(x,y,h),h*.061,h*.036,12)
    for f in (.35,.62,.84,.96,1):
        r=h*(.068-f*.024)
        m.tube('window',(x,y,h*f-45),(x,y,h*f),r,r,12)


def mill():
    m=site(top='sand')
    m.tube('slate',(0,0,-85),(0,0,1870),685,470,20)
    m.tube('timber',(0,0,1840),(0,0,2530),675,42,20)
    m.tube('bark',(0,0,1820),(0,0,1870),668,668,20)
    m.box('bark',(654,0,159),(78,211,319))
    for k in range(8):
        a=k*math.pi/4
        m.box('window',(*polar(a,558),1120),(54,96,270),45*k)
    m.tube('window',(0,0,1750),(975,0,1750),111,99,10)
    m.tube('gold',(950,0,1750),(1006,0,1750),109,65,10)
    for i in range(4):
        a=.72+i*math.pi/2
        def rot(r,w=0,x=862):
            return (x,r*math.cos(a)-w*math.sin(a),1750+r*math.sin(a)+w*math.cos(a))
        m.tube('bark',rot(0),rot(1530),35,18,6)
        for t in (-1,1):
            m.tube('timber',rot(260),rot(1480,t*186),10,10,5)
        for t in (-1,1):
            m.face('pale',[rot(237,0),rot(1460,-179),rot(1460,179)],(863+t*100,0,1750))
        m.tube('bark',rot(1470,-183),rot(1470,183),12,12,5)
    for i in range(4):
        a=1.36+i*1.16
        x,y=polar(a,2410)
        m.tube('pale',(x,y,-10),(x,y,389),545,545,12)
        m.tube('earth',(x,y,380),(x,y,807),649,80,12)
        m.box('bark',(*polar(a,1880),128),(61,170,257),math.degrees(a))
    for i in range(3):
        for j in range(8):
            x,y=1420+i*337,-1190+j*300
            if abs(y)<410: continue
            m.tube('sand',(x,y,0),(x,y,235),124,145,8)
            m.tube('bark',(x,y,113),(x,y,128),143,143,8)
    return m


def mine():
    m=site(top='stone')
    cottage(m,-1980,0,0,'slate','stone',1070,2200,865)
    cottage(m,50,-2150,90,'timber','copper',990,1940,550)
    chimney(m,-2180,1430,2950)
    for i in (-1,1):
        for j in (-1,1):
            m.tube('window',(i*676,j*677,-150),(i*430,j*430,3500),86,64,5)
            for k in range(4):
                t=k*839
                r=670-58*k
                m.tube('timber',(i*r,j*r,t),(-i*(r-58),j*(r-58),t+841),41,35,5)
                m.tube('bark',(i*r,j*r,t),(i*(r-58),-j*(r-58),t+841),38,38,5)
        m.tube('window',(2480,i*808,-20),(430,i*430,3400),81,72,5)
        m.tube('bark',(710,i*697,75),(1810,i*687,1140),38,38,5)
        m.tube('bark',(1720,i*687,1140),(520,i*520,2040),38,38,5)
    m.box('slate',(0,0,3440),(1290,1180,147))
    for y in (-235,235):
        def rim(a):return (547*math.cos(a),y,3650+547*math.sin(a))
        for i in range(24):
            p=rim(math.tau*i/24)
            m.tube('window',p,rim(math.tau*(i+1)/24),35,35,6)
            m.tube('timber',(0,y,3650),p,12,10,5)
        m.tube('window',(0,y,4197),(-1930,y,1040),13,13,6)
    for i in range(5):
        for j in range(2):
            m.box('timber',(-1080+i*451,1750+j*448,215),(427,420,430))
            m.box('window',(-1080+i*451,1750+j*448,315),(446,439,55))
    return m


def kilns():
    m=site(top='sand')
    for i in (-1,0,1):
        y=i*1310
        x=-1160 if i else -1590
        for mat,lo,hi,r,s in [('brick',0,725,579,536),('stone',714,786,568,568),
                              ('brick',784,1680,535,218),('brick',1680,2160,218,191),
                              ('stone',2130,2230,239,239)]:
            m.tube(mat,(x,y,lo),(x,y,hi),r,s,18)
        m.box('window',(x+554,y,205),(68,316,407))
        m.box('warm',(x+595,y,154),(19,202,157))
    for j in (-1,1):
        cottage(m,904,j*1860,90,'pale','copper',969,1970,511)
        for i in range(12):
            x,y=390+127*i,j*1025
            m.tube('brick',(x,y,0),(x,y,82),34,61,8)
            m.tube('copper',(x,y,82),(x,y,139),61,29,8)
            m.tube('brick',(x,y,139),(x,y,167),31,33,8)
    return m


def beacon():
    m=site(1690,'slate')
    for mat,b,t,r,s in [('stone',0,414,746,652),('pale',409,1960,598,425),('brick',1960,2470,428,369),
                         ('pale',2470,3020,370,311),('stone',3000,3130,562,562),('warm',3130,3510,237,237),
                         ('roof',3510,3920,429,21),('gold',3920,4180,24,7)]:
        m.tube(mat,(0,0,b),(0,0,t),r,s,20)
    for i in range(12):
        a=math.pi*i/6
        x,y=polar(a,258)
        m.tube('window',(x,y,3110),(x,y,3540),16,16,6)
        x,y=polar(a,530)
        m.tube('window',(x,y,3120),(x,y,3260),11,11,5)
        m.tube('window',(x,y,3260),(*polar(a+math.pi/6,530),3260),9,9,5)
    for j in range(6):
        a=math.pi*j/3
        m.box('window',(*polar(a,531),961),(61,113,296),j*60)
    cottage(m,-1090,0,0,'pale','brick',682,1200,395)
    return m


def granary():
    m=site()
    for i in (-1,0,1):
        for j in (-1,1):
            x,y=i*1170-870,j*611
            m.tube('brick',(x,y,-10),(x,y,2070),571,571,16)
            m.tube('roof',(x,y,2065),(x,y,2510),606,148,16)
            for h in (260,1240,1880):
                m.tube('timber',(x,y,h),(x,y,h+53),584,584,16)
    cottage(m,1560,0,0,'brick','stone',1220,2660,1130)
    m.box('slate',(-830,0,2480),(3540,449,147))
    for j in (-1,1):
        cottage(m,-322,j*2170,90,'timber','brick',820,2570,448)
    return m


def apiary(vines=False):
    m=site(top='green')
    cottage(m,-1800,0,0,'pale' if vines else 'timber','brick',1060,2420,628)
    for j in (-1,1):
        cottage(m,-582,j*2110,90,'pale','copper' if vines else 'timber')
        for i in range(3):
            cypress(m,513+i*656,j*2190,0,1100+i*170)
    for n in range(6):
        x=-583+n*610
        for sign in (-1,1):
            if vines:
                m.box('earth',(x,sign*959,24),(230,1290,51))
                for j in range(4):
                    y=sign*(327+j*420)
                    m.tube('bark',(x,y,0),(x,y,281),14,11,6)
                m.box('leaf',(x,sign*953,206),(177,1340,122))
                m.box('green',(x+12,sign*951,274),(126,1240,46))
            else:
                for j in range(4):
                    y=sign*(394+j*395)
                    m.box('bark',(x,y,39),(121,125,78))
                    m.box('sand' if (n+j)%2 else 'pale',(x,y,137),(159,160,146))
                    m.box('window',(x+81,y,104),(9,74,28))
                    m.box('roof',(x,y,212),(187,186,33))
    return m


def foundry():
    m=site(top='stone')
    for j in (-1,1):
        cottage(m,1106,j*1207,0,'brick','window',1680,1970,1290)
        chimney(m,-1409,j*1310,4690 if j>0 else 3920)
        m.tube('copper',(-1409,j*1310,966),(703,j*1310,966),132,132,10)
        for k in range(5):
            m.box('warm',(1961,j*1207+(k-2)*339,660),(12,113,548))
    m.tube('window',(-1624,0,0),(-1624,0,1980),711,631,16)
    m.tube('copper',(-1624,0,1980),(-1624,0,2530),660,233,16)
    return m


def fort(single=False):
    m=site(2430 if single else 3480,'slate')
    def tower(x,y,h):
        m.tube('stone',(x,y,-40),(x,y,h),610,506,8)
        m.tube('pale',(x,y,h),(x,y,h+97),591,591,8)
        m.tube('copper',(x,y,h+97),(x,y,h+740),639,35,8)
        for n in range(8):
            a=n*math.pi/4
            dx,dy=polar(a,502)
            m.box('window',(x+dx,y+dy,h-279),(85,132,347),n*45)
    if single:
        tower(0,0,3150)
        cottage(m,-1265,0,0,'pale','brick',870,1730,563)
        for j in (-1,1):
            m.box('brick',(76,j*1580,236),(2600,245,478))
        return m
    cottage(m,-840,0,0,'brick','stone',1260,2530,963)
    for i in range(8):
        a,b=i*math.pi/4,(i+1)*math.pi/4
        x,y=polar(a,2610)
        tower(x,y,1890 if i%2 else 1620)
        dx,dy=polar(b,2610)
        m.box('slate',((x+dx)/2,(y+dy)/2,615 if i else 918),(2050,367,1250 if i else 652),112.5+i*45)
        for n in range(7):
            t=n/7
            m.box('stone',(x*(1-t)+dx*t,y*(1-t)+dy*t,1320),(185,381,225),112.5+i*45)
    return m


models={'Headframe':mine,'Mill':mill,'Apiary':apiary,'Beacon':beacon,'Watch':lambda:fort(True),
        'Smelter':foundry,'Granary':granary,'Kilns':kilns,'Redoubt':fort,'Vineyard':lambda:apiary(True)}
src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
sites=json.loads((src/'districts.json').read_text())
assert {p['kind'] for p in sites}==set(models)
for kind,fn in models.items():
    model=fn()
    limit=1870 if kind=='Beacon' else 3660
    assert max(math.hypot(x,y) for part in model.parts.values() for x,y,z in part[0])<limit,kind
    publish('SM_East_'+kind,model)
print('EAST_DISTRICTS_BUILT',len(models))
