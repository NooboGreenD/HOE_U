"""Plant roots must stay off constructed surfaces at the maximum radius of every cluster."""
from plan_w06_moor import *
from random import Random
q=Random(46930)
for k in masks:g.prepare(masks[k])
for X,Y,H,_ in read('moor_grade'):
    field[int((Y-y0)/step),int((X-x0)/step)]=round((H-z0)/dz)
def zz(k,x,y):
    if k=='cape':return ground(-1356000+100*x,617600+100*y)/100
    return land(k,x,y)+height(k,0,0)/100
def valid(k,x,y):
    X,Y=origin[k]
    u=X+x*100;v=Y+y*100
    return inside(u,v) and not g.contains_xy(mask,u,v)
rads={'Gorse':1.53,'Heath':3.58,'Rushes':1.49,'Low':1.,'Thicket':3.11}
def fill(k):
    seeds=defaultdict(list)
    X,Y=origin[k]
    def seed(x,y,kind,size):
        if not valid(k,x,y) or blocked(k,x,y,rads[kind]*size):return
        z=zz(k,x,y)
        slope=hypot(zz(k,x+.5,y)-zz(k,x-.5,y),zz(k,x,y+.5)-zz(k,x,y-.5))
        if z<-42.8 or slope>.4 or (kind=='Heath' and slope>.244):return
        if k=='synod' and hypot(x,y)<21.5:z+=.046
        if k=='cape':
            if x<5 or y<-27:return
            if hypot(x-30,y-17)<91:z+=.057
        t=max(0.026,size*(.045+.61*slope))
        seeds[kind].append([round(X+x*100,2),round(Y+y*100,2),round((z-t)*100,2),q.randint(0,359),round(size,3)])
    if k=='synod':
        for j in range(500):
            a=5*pi*j/500
            r=8.91+.348*a+q.uniform(-.292,.292)
            x=r*cos(a);y=r*sin(a)
            seed(x,y,'Low' if j%3==0 else 'Gorse',q.uniform(.29,.561))
    line={'synod':pilgrim['path'],'cape':cape['trail'],'heath':wax['path']}[k]
    for j in range({'synod':350,'cape':315,'heath':180}[k]):
        if k=='heath':
            x=q.uniform(-57,55);y=q.uniform(-30,48)
        else:
            l=q.randint(0,len(line)-1)
            u,v=side(line,l);x,y,z=line[l]
            r=q.choice([-1,1])*q.uniform(3.43,14.4);x+=r*u;y+=r*v
        if sin(x*.134+y*.42)+.45*cos(.64*x)+q.random()<.018:continue
        for i in range(q.randint(4,13)):
            u=x+q.gauss(0,1.66);v=y+q.gauss(0,1.76)
            typ=q.choices(list(rads),[4,3,7,5,.65])[0]
            seed(u,v,typ,q.uniform(.332,.939))
    for j in range(127 if k!='cape' else 245):
        x=q.uniform(-49,48);y=q.uniform(-39,51)
        if k=='cape':x=q.uniform(11,125);y=q.uniform(-21,62)
        if k=='synod' and hypot(x,y)<23.56:continue
        for i in range(7):
            typ=q.choices(list(rads),[5,3,7,5,.35])[0]
            seed(x+q.gauss(0,1.666),y+q.gauss(0,1.241),typ,q.uniform(.348,.852))
    print(k,{g:len(v)for g,v in seeds.items()})
    store('moor_bloom_'+k,seeds)
for location in ['synod','heath','cape']:fill(location)

