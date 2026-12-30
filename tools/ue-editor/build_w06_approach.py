from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_violet_guild import *
from build_west_forecourts import height as court
plan=read('approach')
def save(n,m,p,y=0,solid=True):
    publish(n,m);records['W06_'+n]=['W06_'+n,p,y,solid]
def segment(a,b):
    x,y,z=a;dx,dy,dz=[v-u for u,v in zip(a,b)]
    L=hypot(dx,dy)
    def at(s=0,d=0,h=0):return (x+s*dx/L-d*dy/L,y+s*dy/L+d*dx/L,z+s*dz/L+h)
    return at,L,degrees(atan2(dy,dx))
def viaduct():
    track=plan['rail'];total=track[-1][-1]
    for j in range(0,len(track)-1,189):
        group=track[j:j+190];org=group[0][:3]
        m=Mesh(951+j);preview=Mesh(543+j)
        q=[[x-org[0],y-org[1],z-org[2]] for x,y,z,g,t in group]
        for i,(a,b)in enumerate(zip(q,q[1:])):
            at,L,yaw=segment(a,b)
            g,t=group[i][3:];height=group[i][2]-g
            beam(m,'Bluestone',at(-32,0,-141),at(L+32,0,-141),2130,180)
            for d in (-1,1):
                beam(m,'Reef',at(-34,d*1028,-70),at(L+34,d*1028,-70),120,80)
                for w in (659,763):beam(preview,'iron',at(-21,d*w,3),at(L+21,d*w,3),24,32)
            for k in range(4):m0=at(L*k/4,0,-32);preview.box('Pitch',m0,(43,1720,31),yaw)
            if (i+j)%3 or t<99 or total-t<118 or height<180:continue
            base=g-org[2]-350
            for d in [-1,1]:
                x,y,h=at(0,d*825)
                m.box('Reef',(x,y,(base+h-186)/2),(359,416,h-186-base),yaw)
                m.box('Bluestone',(x,y,base+328),(573,539,648),yaw)
                m.box('rock',(x,y,h-264),(580,462,156),yaw)
                for s in [-1,1]:
                    beam(m,'Reef',at(s*111,d*825,-min(height,853)),at(s*763,d*825,-175),390,176)
                    beam(m,'rock',at(s*105,d*1013,-min(height,854)),at(s*780,d*1013,-168),47,96)
            m.box('Bluestone',at(0,0,-315),(328,1940,220),yaw)
        save('Arcade%d'%j,m,org)
        save('TrackStudy%d'%j,preview,org,0,False)
def courtbase():
    m=Mesh(519);row=json.loads((src.parent/'WestSurface/platform_heights.json').read_text())['Station_harbour']['heights']
    m.box('Reef',(-3330,-3330,-1695),(13400,6940,3360))
    def p(i,j):return (i,j,court(row,i,j)-3)
    for x in range(-10000,3400,400):
        for y in range(-6800,100,300):
            a=p(x,y);b=p(x+400,y);c=p(x+400,y+300);d=p(x,y+300)
            for tri in [[a,b,c],[a,c,d]]:m.face('Reef',tri,(x,y,-333),m.rng.uniform(.78,1.04))
        if abs(x+3850)>631:m.box('Bluestone',(x+190,-6810,41),(401,81,288))
        if x%1200==0:
            m.box('rock',(x,-6800,-1558),(259,319,3330))
            if abs(x+3850)>615:lamp(m,x,-6800,151,1,'rust')
    for x in [-10000,3400]:
        m.box('Bluestone',(x,-3300,57),(84,7000,231))
        for y in range(-6510,0,1000):m.box('rock',(x,y,-1583),(330,265,3410))
    save('PortTerrace',m,plan['station'],plan['angle'])
def causeway(entry=None, junction=False):
    m=Mesh(87);org=plan['road'][0]
    for k,w in ([('road',405)] if entry else [('road',405),('lane',288)]):
        path=[[v-u for v,u in zip(p,org)] for p in (entry or plan[k])]
        last=None
        for i,(a,b)in enumerate(zip(path,path[1:])):
            at,L,yaw=segment(a,b)
            if not last:last=[at(0,d)for d in (-w,-160,160,w)]
            edge=[at(L,d)for d in (-w,-160,160,w)]
            for j in range(3):
                for tri in [[last[j],last[j+1],edge[j]],[edge[j],last[j+1],edge[j+1]]]:
                    m.face('Reef' if j==1 else 'rock',tri,at(0,0,-300),m.rng.uniform(.76,1))
            last=edge
            raised=a[2]+org[2]>-3880 and k=='road'
            dep=3450 if raised else 155
            end=entry and i==len(path)-2
            m.box('Bluestone',at(L/2-(17 if end else 0),0,-dep/2-31),(L+(34 if end else 68),w*2-19,dep),yaw)
            for d in [-1,1]:
                if junction and k=='road' and d==-1 and 92<=i<=109:continue
                beam(m,'Bluestone',at(-16,w*d,-21),at(L-.5 if end else L+16,w*d,-21),43,58)
                if raised:
                    beam(m,'Reef',at(-15,d*w,29),at(L+15,d*w,29),48,88)
                    beam(m,'SaltOak',at(-15,d*w,93),at(L+15,d*w,93),24,17)
                    m.box('Pitch',at(0,d*w,45),(27,28,119),yaw)
                if i%12==6 and k=='road':
                    x,y,z=at(0,d*w,85 if raised else 0);lamp(m,x,y,z,d,'rust')
    if entry:return m
    save('PilgrimsRoad',m,org)
def curtain():
    wall=plan['wall']
    for i,p in enumerate(wall):
        m=Mesh(36+i);r=720 if i in (11,12) else m.rng.randrange(520,645)
        h=2390 if i in (11,12) else m.rng.randint(1580,1960)
        for z,t,b,e,c in [(-850,380,r+143,r,'Bluestone'),(380,h,r,r-31,'Reef'),(h-221,h-70,r-34,r+56,'rock'),(h-70,h,r+56,r+56,'Bluestone')]:
            m.tube(c,(0,0,z),(0,0,t),b,e,18,c)
        for j in range(18):
            t=j*pi/9
            def pos(w,z):return (w*cos(t),w*sin(t),z)
            m.box('Reef',pos(r,h+55),(91,112,123),j*20)
            m.box('rock',pos(r-3,h-163),(135,66,182),j*20)
            if j%2==0:
                m.box('Pitch',pos(r-22,h-487),(40,47,193),j*20)
                m.box('Ochre',pos(r-23,h-590),(57,82,28),j*20)
        if i%3==0 or i in (11,12):
            m.tube('Pitch',(0,0,h),(0,0,h+164),r*.74,r*.74,16)
            m.tube('Verdigris',(0,0,h+139),(0,0,h+951),r*.93,19,16,'Pitch')
            m.tube('gold',(0,0,h+943),(0,0,h+1220),13,7)
            pennant(m,0,0,h+1210,'Wine',362)
        save('Watch%02d'%i,m,p)
        if i==len(wall)-1:break
        diff=[v-u for u,v in zip(p,wall[i+1])]
        at,L,yaw=segment((0,0,0),diff)
        m=Mesh(74+i)
        if i==11:
            m.box('Reef',at(L/2,0,1070),(L,512,570),yaw)
            for d in [-1,1]:
                for j in range(13):
                    def arch(t):return at(L/2+566*cos(t*pi/13),d*245,592+243*sin(t*pi/13))
                    beam(m,'Ochre',arch(j),arch(j+1),84,123)
                for j in range(-5,6):m.box('Pitch',at(L/2+j*87,d*112,758),(23,19,206),yaw)
        else:
            beam(m,'Reef',at(0,0,253),at(L,0,253),392,1730)
            beam(m,'Bluestone',at(0,0,130),at(L,0,130),510,490)
            for j in range(710,int(L)-535,681):
                m.box('rock',at(j,0,238),(138,563,1551),yaw)
                m.box('Bluestone',at(j,0,939),(177,576,142),yaw)
        top=1351 if i==11 else 1110
        beam(m,'rock',at(0,0,top),at(L,0,top),549,110)
        for d in [-1,1]:
            beam(m,'Bluestone',at(0,d*220,top+99),at(L,d*220,top+99),82,103)
            for j in range(393,int(L)-300,241):m.box('Reef',at(j,d*220,top+182),(139,87,116),yaw)
        save('Bastion%02d'%i,m,p)
if __name__=='__main__':
    init();viaduct();courtbase();causeway();curtain()
    (src/'fort.json').write_text(json.dumps(records))
    print('VIOLET_FORT_READY',len(records))
