"""L1. Upper streets climbed from the outer promenade."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from violet_core import *
def herring(i,rooms=None):
    m=Mesh(295+i);q=m.rng
    w=[515,651,459,556][i];d=[682,538,602,525][i]
    count=[3,2,4,3][i];h=330*count
    roof=['rust','dark','redwood','spruce'][i]
    face=['lime','oak','lime','grey'][i]
    m.box('rock',(0,0,-169),(2*w,2*d,333))
    # Shopfront on a stone plinth with a walk-in ground storey.
    m.box('fir',(0,0,-4),(2*w,2*d,13))
    for s in (-1,1):
        m.box('rock',(s*(w-23),0,157),(46,2*d,314))
        m.box('rock',(s*(w+102)/2,d-23,157),(w-102,46,314))
        art.post(m,104*s,d,329,-12,14)
    m.box('rock',(0,-d,163),(2*w,45,326))
    if rooms:rooms.fit(m,i,w,d,count,face,'Pitch',330)
    else:
        m.box('fir',(0,-d+220,76),(744,125,18))
        for x in [-290,290]:
            m.box('dark',(x,-d+220,34),(30,115,75))
            crate(m,x,-d+219,87,'grey')
            butt(m,x,0)
        art.lantern(m,0,-d+215,85)
    for level in range(count):
        z=330*level
        if level and rooms:rooms.warehouse_wall(m,w,d,z,face)
        elif level:m.box(face,(0,0,z+162),(2*w+38,2*d+39,327))
        if not rooms or level==count-1:m.box('dark',(0,0,z+321),(2*w+98,2*d+98,29))
        for s in (-1,1):
            for x in (-w,-int(w*.34),int(w*.34),w):
                m.box('dark',(x,s*(d+21),z+163),(22,29,330))
            for y in (-d,0,d):
                m.box('dark',(s*(w+20),y,z+163),(28,22,330))
            for j in [-1,0,1]:
                if level==0 and j==0:continue
                x=j*w*.67;y=s*(d+34)
                if not level or not rooms:m.box('dark',(x,y,z+161),(150,18,161))
                if not level or not rooms:m.box(q.choice(['light','light','teal','iron']),(x,y+s*10,z+161),(112,9,129))
                for b in (-1,1):
                    m.box('oak',(x+b*91,y+s*10,z+161),(38,14,146),b*17)
                m.box('dark',(x,y+s*18,z+161),(10,9,135))
                m.box('dark',(x,y+s*18,z+185),(129,11,8))
                m.box('grey',(x,y,z+81),(172,58,14))
            for j in [-1,1]:
                beam(m,'dark',(s*(w+25),j*d,z+21),(s*(w+25),0,z+308),20)
                m.box('dark',(s*(w+28),j*d*.5,z+151),(15,179,156))
                for u0 in [-1,1]:m.box('teal',(s*(w+38),j*d*.5+u0*38,z+151),(10,61,125))
    rise=w*[.94,.76,1.19,.88][i]
    for s in (-1,1):
        y=s*(d+25)
        m.face(face,[(-w,y,h),(w,y,h),(0,y,h+rise)],(0,0,h))
        beam(m,'dark',(0,y,h),(0,y,h+rise),28)
        for t in [-1,1]:beam(m,'dark',(t*w,y,h),(0,y,h+rise),26)
        ring(m,'gold',(0,y+s*23,h+rise*.37),67,10,14,'y')
        m.tube('teal',(0,y,h+rise*.37),(0,y+s*22,h+rise*.37),61,61,14,'light')
        for j in range(13):
            def p(t):return (s*(w+78)*t,0,h+rise*(1-t)-25*t)
            beam(m,roof,p(j/13),p((j+1)/13),2*d+166,32)
            x,_,z=p((j+1)/13)
            m.box('wood' if j==12 else roof,(x,0,z+16),(19,2*d+170,13))
    m.tube('copper',(0,-d-97,h+rise),(0,d+97,h+rise),26,26,10)
    m.box('rock',(-w*.54,-d*.6,h+rise*.75),(124,146,rise*.89))
    m.box('stone',(-w*.54,-d*.6,h+rise*1.196),(156,164,50))
    lamp(m,w-37,d+64,0,-1,'rust')
    if i%2:awning(m,-w+189,d+233,0,roof)
    return m
def stairs(m,x,y,h,z,width):
    n=math.ceil((h-z)/16)
    for i in range(n):
        m.box('rock',(x,y+34*i,h-(i+1)*(h-z)/n-24),(width,36,49))
    for s in (-1,1):
        beam(m,'stone',(x+s*(width/2+21),y,h+36),(x+s*(width/2+21),y+34*n,z+35),45,121)
def tier(i):
    m=Mesh(807+i)
    for off,y,w,d,h in [(0,0,8030,2980,0),(i*330,-3370,7240,3430,660)]:
        m.box('rock',(off,y,h-555),(w,d,1094))
        for j in range(14):
            for l in range(6):
                m.box(m.rng.choice(['rock','stone','rock']),(off+((j+.5)/14-.5)*w,y+((l+.5)/6-.5)*d,h-13),(w/14-3,d/6-3,26))
        for j in range(16):
            x=off+w*((j+.5)/16-.5);v=y+d/2
            m.box('stone',(x,v,h-373),(w/16-4,38,729))
            m.box('rock',(x,v,h-22),(w/16-4,124,44))
            if abs(x)>660:
                m.box('dark',(x,v+26,h-522),(298,23,363))
                for b in range(11):
                    def p(t):return x+180*cos(t*pi/11),v+45,h-343+180*sin(t*pi/11)
                    beam(m,'rock',p(b),p(b+1),69,56)
                if j%3==0:lamp(m,x+172,v-104,h,-1,'spruce')
    m.box('rock',(0,-1575,-64),(900,190,126))
    stairs(m,0,-1610,660,0,567)
    stairs(m,0,1500,0,-575,806)
    for j in [-1,1]:
        awning(m,j*2020,982,0,'rust' if i else 'spruce')
        crate(m,j*2425,992,0,'fir')
        for l in range(4):butt(m,j*2820,800+l*94,0,32)
    return m
def build():
    for i in range(4):publish('Gable'+str(i),herring(i))
    for i in range(2):publish('Ward'+str(i),tier(i))
    for j,(a,s) in enumerate(districts):
        i=j%2;yaw=90-a;h=-4500+905
        x,y=polar(323,a)
        put('Ward'+str(i),'harbour',x,y,h,yaw,label='UpperStreet'+str(j))
        for l,(u0,v) in enumerate([(-30,-4),(-13,-3.6),(12,-4),(28,-5),(-25,-36),(-8,-38),(8,-35),(25,-37)]):
            dx,dy=polar(u0+(i*3.3 if l>3 else 0),a-90);x1,y1=polar(323-v,a)
            put('Gable'+str((j+l*3+l//3)%4),'harbour',x1+dx,y1+dy,h+(660 if l>3 else 0),yaw+(l*13+j*3)%9-4,label='Merchant_%d_%d'%(j,l))
    m=Mesh(579)
    for a,b in [(24,47),(75,146)]:
        stonepath(m,'harbour',[polar(287,t)for t in range(a,b+1,2)],506)
    for a,s in districts:
        stonepath(m,'harbour',[polar(r,a)for r in (286,290,295,298)],480)
    for a in [45,90,135]:stonepath(m,'harbour',[polar(r,a)for r in (259,266,274,282,287)],423)
    publish('HighRoad',m);put('HighRoad','harbour',z=0,solid=False)
    finish('wards')
if __name__=='__main__':build()

