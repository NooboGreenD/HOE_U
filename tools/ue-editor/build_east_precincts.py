"""Build separate ceremonial piers on Oko and paved streets in Valt."""
import json
import math
import struct
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0,str(Path(__file__).parent))
from build_east_landmarks import base, mats, polar, publish, spire

src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
places=json.loads((src/'places.json').read_text())
for k,v in {'leaf':'West/Materials/MI_West_Spruce', 'brick':'Ashwood/Materials/MI_Dress_KilnBrick',
            'sand':'West/Materials/MI_West_DuneSand','bark':'Ashwood/Materials/MI_Dress_Bark',
            'green':'West/Materials/MI_West_OakLeaf','earth':'Ashwood/Materials/MI_Dress_Soil'}.items():
    mats[k]=u.load_asset('/Game/HOE/Art/Environment/'+v)
    assert mats[k]
step=2.5924/4*100000/24*2
row=next(r for r in json.loads((src/'surface.json').read_text()) if r['code']=='E06')
data=(src/'E06.bin').read_bytes()[:36*row['vertices']]
grid={(round((vx+row['x'])/step-.5), round((vy+row['y'])/step)):z
      for vx,vy,z in struct.iter_unpack('<fff24x',data)}


def sample(x,y):
    # Same NW-SE diagonal as the walkable surface.
    x,y=x/step-.5,y/step
    i,j=math.floor(x),math.floor(y)
    a,b=x-i,y-j
    return ((1-max(a,b))*grid[i,j]+min(a,b)*grid[i+1,j+1]+
            max(0,a-b)*grid[i+1,j]+max(0,b-a)*grid[i,j+1])


def cypress(m,x,y,z,h):
    m.tube('bark',(x,y,z-55),(x,y,z+h*.55),24,14,7)
    for k in range(3):
        start=z+h*(.12+.19*k)
        m.tube('leaf',(x,y,start),(x,y,start+h*(.51-.025*k)),h*(.122-.017*k),7,8)


def lamp(m,x,y,z,sign):
    m.tube('slate',(x,y,z-15),(x,y,z+61),31,24,8)
    m.tube('gold',(x,y,z+54),(x,y,z+455),9,5,8)
    m.tube('gold',(x,y,z+428),(x,y+sign*142,z+428),6,5,6)
    m.tube('gold',(x,y,z+347),(x,y+sign*89,z+427),4,4,6)
    y+=sign*116
    for mat,b,t,r,s in [('gold',395,430,4,4),('gold',374,395,39,7),
                         ('warm',315,374,19,32),('gold',297,315,5,22)]:
        m.tube(mat,(x,y,z+b),(x,y,z+t),r,s,8)


def solar_eye(m,x,y,z):
    for k in range(4):
        m.box('slate' if k%2 else 'pale',(x,y,z+18+k*32),(375-k*50,375-k*50,34))
    m.tube('slate',(x,y,z+113),(x,y,z+447),123,85,8)
    m.tube('gold',(x,y,z+430),(x,y,z+472),154,154,12)
    z+=680
    m.tube('gold',(x-42,y,z),(x+42,y,z),237,237,32)
    for i in range(16):
        a=i*math.tau/16
        dx,dz=polar(a,226)
        ex,ez=polar(a,325 if i%2 else 371)
        m.tube('gold',(x+dx,y,z+dz),(x+ex,y,z+ez),43,2,6)
    for s in (-1,1):
        for mat,off,r in [('window',40,199),('gold',50,181),('stone',61,79),('gold',72,50)]:
            m.tube(mat,(x,y+off*s,z),(x,y+(off+15)*s,z),r,r,28)
        for t in (-1,1):
            for i in range(12):
                a,b=i*math.pi/12,(i+1)*math.pi/12
                m.tube('window',(x+171*math.cos(a),y+68*s,z+t*87*math.sin(a)),
                       (x+171*math.cos(b),y+68*s,z+t*87*math.sin(b)),9,9,6)


def abbey(m):
    # Orchard lanes, cloister arcade and garden wall.
    for sign in (-1,1):
        for k in range(10):
            x=-3900+k*945
            if k<9:
                m.box('pale',(x+472,sign*4860,78),(952,114,221))
                m.box('slate',(x+472,sign*4860,198),(955,142,24))
            cypress(m,x+347,sign*5530,0,m.rng.uniform(1360,2440))
        for x in range(-2790,1710,375):
            y=sign*2760
            m.tube('pale',(x,y,-25),(x,y,512),39,33,8)
            m.tube('slate',(x,y,448),(x,y,525),48,65,8)
        m.box('roof',(-700,sign*2890,552),(4500,660,99))
        for x in (2590,3940,5350):
            cypress(m,x,sign*1640,0,m.rng.uniform(1090,1700))
            m.box('green',(x,sign*1620,96),(1080,505,205))
        m.box('pale',(5200,sign*2810,120),(128,4060,318))
        m.box('slate',(5200,sign*2810,280),(153,4060,23))
        m.box('pale',(4950,sign*870,231),(530,540,532))
        m.tube('gold',(4950,sign*870,486),(4950,sign*870,1060),398,19,8)
    for x in (-3200,-2530,2890,4220):
        for sign in (-1,1):
            lamp(m,x,sign*(2450 if x<0 else 977),0,-sign)


def pier(site,num):
    m=base.Mesh(620+num)
    abbey(m)
    a=math.radians(site['yaw'])
    cs,sn=math.cos(a),math.sin(a)
    def ground(x,y=0):
        return sample(site['x']+cs*x-sn*y,site['y']+sn*x+cs*y)-site['z']
    sea=-4500-site['z']
    shore=next(x for x in range(9400,61000,50) if ground(x)<sea)
    deck=sea+186
    start=6320
    count=math.ceil((shore-start)/550)
    def cross(x):
        return max(deck,max(ground(x,y) for y in (-432,0,432))+24)
    prev=start
    prev_h=12
    for i in range(1,count+1):
        x=start+(shore-start)*i/count
        h=cross(x)
        slope=math.atan2(h-prev_h,x-prev)
        for mat,y,w,off in [('slate',0,810,0),('pale',-431,54,10),('pale',431,54,10)]:
            m.box(mat,((x+prev)/2+43*math.sin(slope),y,(h+prev_h)/2-43*math.cos(slope)+off),
                  (math.hypot(x-prev,h-prev_h)+3,w,86),0,math.degrees(slope))
        if i%4==0:
            for sign in [-1,1]:
                if i%12==0:
                    lamp(m,x,sign*426,h,-sign)
                else:
                    m.box('pale',(x,sign*429,h+45),(69,69,166))
                if x<shore-4200:
                    y=sign*(900+m.rng.uniform(0,320))
                    cypress(m,x,y,ground(x,y),m.rng.uniform(1070,1900))
        prev,prev_h=x,h
    assert abs(prev_h-deck)<2
    # T-shaped liturgy deck on short masonry arches.
    end=shore+4730
    m.box('slate',(shore+2190,0,deck-39),(4390,797,78))
    m.box('slate',(end,0,deck-39),(690,11300,78))
    for k in range(7):
        x=shore+k*681
        m.box('stone',(x,0,deck-715),(197,756,1320))
        if k%2==1:
            lamp(m,x,376,deck,-1)
    for k in range(-8,9):
        y=k*690
        m.box('stone',(end,y,deck-815),(652,144,1550))
        if k!=0:
            m.box('pale',(end+315,y,deck+53),(57,58,118))
        if k%2 and k<7:
            lamp(m,end-306,y,deck,1)
        if k<8:
            for t in (-1,1):
                m.box('slate',(end,y+345+201*t,deck-168),(319,662,114),90,-27*t)
    solar_eye(m,end,5210,deck)
    print('EAST_PIER',num,shore)
    return m


def streets():
    m=base.Mesh(1011)
    def ring(inner,outer,mat,level):
        for i in range(192):
            a,b=i*math.tau/192,(i+1)*math.tau/192
            quad=[(*polar(t,r),level) for t,r in [(a,inner),(b,inner),(b,outer),(a,outer)]]
            m.face(mat,quad,(0,0,-200))
    # Stone and brick paving between the residential blocks.
    m.tube('slate',(0,0,-130),(0,0,15),14800,14800,96)
    for r in (12650,14020,14380):
        ring(r-110,r+110,'sand',21)
    for j,r in enumerate([15000,22500,30050,36000,43400,50800,57500,62800,69500,74900,80500,86400]):
        width=1060 if j in (0,1,3,5,8,11) else 609
        ring(r-width,r+width,'stone' if j%3==0 else 'earth',9)
        for t in (-1,1):
            ring(r+t*width-115,r+t*width+115,'sand' if j%3==0 else 'slate',12)
    for j in range(8):
        a=j*math.tau/8
        cx,cy=polar(a,54300)
        m.box('slate',(cx,cy,-35),(87100,2650,111),j*45)
        for t in (-1,1):
            dx,dy=polar(a+math.pi/2,1200*t)
            m.box('sand',(cx+dx,cy+dy,-33),(87100,164,119),j*45)
            for r in range(15500,87300,3000):
                if min(abs(r-v) for v in (39300,65500,89300))<3400:
                    continue
                x,y=polar(a,r)
                cypress(m,x+dx*1.14,y+dy*1.14,0,m.rng.uniform(1400,2250))
        for r in (34600,43200,61300,69800,85500,93700):
            x,y=polar(a,r)
            m.tube('brick',(x,y,-100),(x,y,15),2920,2920,16)
        # Bastions on the approach to each of the eight openings.
        for t in (-1,1):
            x,y=polar(a+t*.185,92700)
            m.tube('slate',(x,y,-250),(x,y,1670),4400,3620,6)
            m.tube('pale',(x,y,1670),(x,y,1930),3650,3650,6)
            m.tube('stone',(x,y,1930),(x,y,1980),3230,3230,6)
        # Brass domes and tall spires frame the central court.
        x,y=polar(a+math.pi/8,9350)
        m.tube('pale',(x,y,-40),(x,y,4250),2190,1850,16)
        for i in range(6):
            lo,hi=i*math.pi/12,(i+1)*math.pi/12
            m.tube('gold',(x,y,4250+2010*math.sin(lo)),(x,y,4250+2010*math.sin(hi)),
                   2070*math.cos(lo),max(10,2070*math.cos(hi)),16)
        m.tube('gold',(x,y,6190),(x,y,7880),175,10,8)
    return m


if __name__=='__main__':
    for i,site in enumerate(places[1:],1):
        publish('SM_Oko_Pier_%02d'%i,pier(site,i))
    publish('SM_Valt_Streets',streets())
    print('EAST_PRECINCTS_BUILT',len(places))

