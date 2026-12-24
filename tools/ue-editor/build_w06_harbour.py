"""Layer of working harbour details and station stonework for W06 only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_approach import *
def coaster(i):
    m=Mesh(7209+i)
    L=[1330,965,1160][i];w=[331,275,302][i]
    paint=['Wine','FadedBlue','Verdigris'][i]
    def pt(t,s,j):
        z=[-192,-57,34,132,203,233,269,282][j]
        half=w*(1-.45*t*t-.47*abs(t)**5)*(1-.19*t)
        return (L*t*(.91+.09*j/7),s*half*[.2,.72,.95,1.04,1,.98,.955,.97][j],z+82*t*t+18*t)
    for k in range(24):
        t=k/12-1;b=(k+1)/12-1
        for s in (-1,1):
            for j,c in enumerate(['Pitch','Bluestone',paint,'SaltOak','Pitch',paint,'gold']):
                a,d,e,f=pt(t,s,j),pt(b,s,j),pt(b,s,j+1),pt(t,s,j+1)
                m.face(c,[a,d,e],(0,0,50));m.face(c,[a,e,f],(0,0,50))
            for j in [3,5,7]:beam(m,'Pitch'if j!=7 else 'SaltOak',pt(t,s,j),pt(b,s,j),18,15)
            if 3<k<19 and k%2:
                p=pt(t,s,4)
                ring(m,'gold',p,24,5,16,'y')
                m.tube('Pitch',p,(p[0],p[1]+s*4,p[2]),21,21,12,'Pitch')
        m.face('oak',[pt(t,-1,7),pt(t,1,7),pt(b,1,7),pt(b,-1,7)],(0,0,0))
    for s in [-1,1]:
        for j in range(7):
            m.face('Pitch',[pt(s,-1,j),pt(s,1,j),pt(s,1,j+1),pt(s,-1,j+1)],(0,0,0))
        cable(m,pt(.68*s,-1,7),(s*678,-665,204),73,5,'wood')
        for j in range(3):
            a=pt((j-1)*.44,s,7)
            ring(m,'Pitch',(a[0],a[1]+s*24,a[2]-114),58,15,16,'y')
            beam(m,'wood',a,(a[0],a[1]+s*24,a[2]-58),8)
    x=-L*.54
    shoe(m,'SaltOak',(x,0,424),(442,351,234),32)
    shoe(m,'Verdigris',(x,0,555),(497,396,47),46)
    for s in [-1,1]:
        for j in range(5):m.box('light' if j%3 else 'teal',(x+(j-2)*72,s*178,456),(53,13,91))
        art.lantern(m,x+182,s*151,583)
    m.tube('iron',(x-105,0,555),(x-105,0,864),54,46,16,'Pitch')
    for z in (642,797,862):ring(m,'copper',(x-105,0,z),52,7,16)
    for u,h in [(.23,1904-i*112)]+([(-.33,1421)]if not i else []):
        x=u*L
        m.tube('oak',(x,0,275),(x,0,h),27,11,12)
        for z in (359,h-496,h-139):ring(m,'iron',(x,0,z),25,6,12)
        pennant(m,x,0,h,paint,269)
        for s in [-1,1]:
            cable(m,(x,0,h-146),pt(s*.9,1,7),53,4,'Pitch')
            for j in range(-2,3):cable(m,(x,0,h-425),pt(u+j*.09,s,7),16,3,'Pitch')
            for j in range(15):
                f=.07+j*.053
                def knot(a):
                    p=pt(u+a*.18,s,7)
                    return tuple(v*f+t*(1-f)for v,t in zip(p,(x,0,h-425)))
                beam(m,'wood',knot(-1),knot(1),4)
        for z,span in [(h-257,329),(h-596,469)]:
            m.tube('Pitch',(x,-span,z),(x,span,z),13,13,9)
            for j in range(12):
                def fold(t):return (x,span*(t/6-1),z-24-16*sin(t*pi/3)**2)
                m.tube('Shell',fold(j),fold(j+1),21,26,10)
                if j%2==0:ring(m,'Pitch',fold(j),26,5,12,'y')
            for s in (-1,1):cable(m,(x,s*span,z),(x,0,h-77),21,3)
    for j in range(3):butt(m,L*.51,(j-1)*89,305,38)
    beam(m,'SaltOak',(L*.82,0,335),(L+269,0,505),27)
    return m
def ships():
    for i,j in enumerate([0,3,5]):
        _,p,y,_=read('quays')['W06_Quay_'+str(j)]
        a=y*pi/180
        save('Coaster%d'%i,coaster(i),[p[0]-sin(a)*1560,p[1]+cos(a)*1560,-4500],y)
