"""W06. Smugglers' tidal vault, broken headland wall, toll, heath and seal."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_core import *
def vault(cave):
    m=Mesh(712+int(cave));q=m.rng
    for s in (-1,1):
        for j in range(10 if cave else 3):
            y=271-j*248
            for b in range(7 if cave else 10):
                if not cave and b>6 and s==1 and j>0:continue
                shoe(m,q.choice(['rock','stone']),(s*(667-b*18+q.uniform(-30,25)),y,b*145-149),(q.uniform(423,520),275,154),42,3)
            if cave:
                for t in range(4):
                    m.tube('rock',(s*(1020+t*280),y,-341),(s*(744+t*300),y,q.uniform(921,1632)),672,343,7,'rock')
        wild(m,[(s*950,478,-71),(s*737,456,137),(s*713,469,482),(s*497,466,617),(s*652,456,836),(s*585,443,1029)],49)
    for i in range(19):
        def p(j):return 486*cos(j*pi/19),197,562+486*sin(j*pi/19)
        beam(m,'rock' if i%2 else 'stone',p(i),p(i+1),583,219)
    if cave:
        for i in range(9):m.tube('rock',(22,36-i*247,1433),(0,-222-i*247,1466),473,481,8,'rock')
        m.box('obsidian',(0,-1810,413),(1224,232,1146))
        for i in range(7):
            x=i*113-351
            wild(m,[(x,-1668,42),(x-85,-1655,338),(x+186,-1660,652),(x+55,-1653,893)],27)
        plankway(m,[(0,-1630,0),(0,660,0),(0,2560,-66)],581,True,False)
        for i in range(7):crate(m,(-1)**i*167,-1470+i*207,0,'oak')
        for y in (-1413,-630,515,1925):lamp(m,-235,y,0,1,'rust')
        for s in [-1,1]:
            for i in range(7):
                x=s*q.uniform(425,1223);y=q.uniform(632,1592)
                m.tube('rock',(x,y,-640),(x-122,y+51,q.uniform(80,534)),244,127,7,'rock')
    else:
        for s in (-1,1):
            for i in range(10):
                for b in range(q.randint(2,7)):
                    shoe(m,'rock',(s*(997+208*i),75+sin(i)*51,b*121-96),(213,321,121),24,2)
        # Spalled blocks at the foot of the arch, leaving the central path open.
        for j in range(13):
            m.box('stone',(q.choice([-1,1])*q.randint(847,1524),q.randint(-721,-369),q.randint(3,37)),(132,136,135),17*j,27*j)
        for j in range(25):
            m.box('rock',(q.choice([-1,1])*q.uniform(717,2431),q.uniform(381,1081),40),(141,176,129),j*27,j*19)
    return m
def main():
    publish('TidalVault',vault(True));publish('Headland',vault(False))
    put('TidalVault','cove',-255,249,-4334,31)
    put('Derrick','cove',-266.4,263.2,-4392,109,label='CaveWinch')
    put('Headland','ruins',0,0,-3966,5)
    put('Lodge0','ruins',-21,16,-3892,29,label='Shepherd')
    m=Mesh(104)
    for i in range(11):
        a=i*2*pi/11
        beam(m,'gold',(202*cos(a),0,202*sin(a)),(251*cos(a),0,251*sin(a)),54)
    ring(m,'teal',(0,0,0),199,26,44,'y')
    m.tube('iron',(0,-17,0),(0,8,0),189,189,33,'iron')
    cable(m,(-155,19,26),(155,19,26),74,14,'gold')
    for j in range(-3,4):
        x=j*35;z=-48+74*(x/155)**2
        m.tube('gold',(x,19,z),(x*1.17,19,z-44),7,3,7)
    for x in [-159,159]:art.post(m,x,-18,190,-709,17)
    publish('ClosedEye',m);put('ClosedEye','synod',0,10,10920)
    m=Mesh(151)
    for j in range(91):
        if j in range(40,45):continue
        x=(j-45)*1.12;y=5*sin(j*.1)+10;h=height('heath',x,y)
        for b in range(m.rng.randint(3,5)):
            shoe(m,'rock',(x*100+b%2*37,y*100,h+b*34-29),(113,84-b*6,39),13,2)
        if j%12==1:wild(m,[(x*100,y*100+44,h-14),(x*100+42,y*100+43,h+74),(x*100+111,y*100+35,h+91)],16)
    publish('Croft',m);put('Croft','heath',z=0)
    put('Gable1','weigh',3,-3,height('weigh',3,-3)+48,-53,label='TollOffice')
    m=Mesh(55)
    for s in [-1,1]:
        art.post(m,0,s*624,362,-341,27)
        art.lantern(m,0,s*624,361)
        for j in range(4):m.box('iron',(0,s*624,221+j*32),(212,14,9))
    for j in range(12):beam(m,'cream' if j%2 else 'rust',(0,598-j*16,139+j*69),(0,582-j*16,208+j*69),23)
    butt(m,0,722,-12)
    publish('TollGate',m);put('TollGate','weigh',20,0,height('weigh',20,0),51)
    finish('trail')
if __name__=='__main__':main()
