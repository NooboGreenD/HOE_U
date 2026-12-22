"""Furniture add-ons in floor-plan space. Seat and takeable part are separate gameplay actors."""
from pathlib import Path
import math,sys
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_yards import art,Mesh,ring,cos,sin,pi
for k,t in [('wood','Oak'),('dark','Tar'),('grey','Silverwood'),('cut','Fir')]:
    art.pal[k]=u.load_asset(art.dest+'/M_W05_'+t)
def stem(m,mat,x,y,z,r,h,r1=None):
    m.tube(mat,(x,y,z),(x,y,z+h),r,r if r1 is None else r1,12)
def lantern(m,x,y,z,spore=False):
    for h in (0,24):stem(m,'iron',x,y,z+h,9,3)
    stem(m,'copper',x,y,z+27,10,6,3)
    stem(m,'vein' if spore else 'light',x,y,z+3,5,21,6)
    for i in range(6):
        a=i*pi/3
        stem(m,'gold',x+7*cos(a),y+7*sin(a),z+2,0.65,23)
    ring(m,'iron',(x,y,z+36),4,.72,12,'y')
def book(m,x,y,z):
    m.box('cloth',(x,y,z+1),(36,24,2),-4)
    for i in (-1,1):
        m.box('cream',(x+8*i,y-.65*i,z+3),(16,22,3),-4)
        for j in range(5):m.box('grey',(x+8*i,y+j*3-6-.65*i,z+4.57),(9+.59*j,.36,.15),-4)
    stem(m,'teal',x+28,y-8,z,4.6,8,2.4)
    m.tube('cut',(x+28,y-8,z+5),(x+34,y-12,z+23),.57,1.2)
def part(m):
    ring(m,'gold',(0,0,2.6),9,2.2,18)
    for i in range(12):
        a=pi*i/6
        m.box('gold',(11*cos(a),11*sin(a),2.6),(4.5,2.55,4.8),i*30)
        if i%2==0:m.tube('copper',(0,0,2.6),(8*cos(a),8*sin(a),2.6),2,1.35)
    stem(m,'teal',0,0,0,4.7,7,3.8)
    stem(m,'gold',0,0,7,2.65,4)
    stem(m,'iron',0,0,11,1.5,3)
def tavern(m):
    for j in range(3):
        y=271+50*j
        stem(m,'copper',2026,y,100,6,34,4)
        stem(m,'gold',2026,y,99,10,5)
        m.tube('teal',(2026,y,131),(2004,y,131),5,4)
        stem(m,'gold',2004,y,122,3,14)
        stem(m,'wood',2004,y,136,2,16,4)
        ring(m,'gold',(2021,y,146),8,1,16,'x')
        m.tube('cream',(2021,y,146),(2023,y,146),7.8,7.8,16)
        m.tube('iron',(2020,y,146),(2020,y-3+j*3,151),.6,.4)
        stem(m,'copper',1999,y+7,100,5,12,6)
        stem(m,'dark',1999,y+7,112,4.6,.3)
    lantern(m,2010,413,100,True)
    for x,y in [(1052,442),(927,1217),(1602,1142)]:
        lantern(m,x+57,y,80)
        for j in range(3):
            stem(m,'wood',x-54+27*j,y+(-1)**j*19,80,5.5,13,6)
            stem(m,'gold',x-54+27*j,y+(-1)**j*19,92,6.1,1)
    book(m,1546,487,80)
def office(m):
    z=82.5
    book(m,2503,721,z)
    lantern(m,2458,748,z,True)
    stem(m,'wood',2541,745,z,6,3)
    stem(m,'gold',2541,745,z+3,2,8,5)
    for i in range(3):m.box('cream',(2495,755,z+1+2*i),(27,14,2),i*5-15)
def station(m):
    x,y=430,485
    for s in (-1,1):
        for t in (-1,1):
            stem(m,'dark',x+s*53,y+t*26,0,5,76,6)
            stem(m,'iron',x+s*53,y+t*26,0,6,10)
            stem(m,'wood',x+s*18,y-72+t*18,0,3.6,44)
        stem(m,'wood',x+s*18,y-91,38,3,49)
        m.box('wood',(x,y-91,72+s*8),(44,5,11))
    for j in range(4):m.box('cut',(x,y-30+j*20,77),(132,19.5,6))
    for j in range(4):m.box('wood',(x,y-88+j*11,46),(47,10.6,5))
    m.box('dark',(x,y+26,65),(120,5,16))
    book(m,x+6,y-6,80)
    lantern(m,x+46,y+18,80)
def cottage(m):
    x,y=777,817
    lantern(m,x+54,y-4,80)
    stem(m,'wood',x-27,y,80,10,7,16)
    stem(m,'dark',x-27,y,87,14,.2)
    for i in range(3):stem(m,'rust' if i else 'spruce',x-34+i*7,y+3*(i%2),86,4,6,2)
    m.tube('cut',(x-42,y-22,81),(x-8,y-18,81),1,1)
    stem(m,'cut',x-8,y-18,80,3,2)
    book(m,1316,423,80)
def main():
    for key,fn in [('Fitting',part),('Bar',tavern),('Clerk',office),('Waiting',station),('Hearth',cottage)]:
        m=Mesh(952)
        fn(m)
        art.publish(key,m)
    print('W05_LIFE_BUILT')
if __name__=='__main__':main()
