
"""Upland plant communities, outside the settlements, access and track reserves."""
from plan_w06_wild import *
streams_mask=corridor('rivers',2900)
g.prepare(streams_mask)
for k,rad,minimum,count in [('heath',294,11,1010),('ruins',221,35,530),('synod',98,23,180),('weigh',214,38,461),('cove',213,57,465)]:
    A,B,*_=sites[k]
    trees=[]
    def valid(x,y):
        if not minimum<hypot(x,y)<rad:return False
        if k=='heath':
            if abs(y-5*sin((x/1.12+45)*.1)-10)<2 and abs(x)<55:return False
            if -27<x<18 and -26<y<0:return False
            if abs(x+5+.14*y)<2.8 and abs(y)<54:return False
        X,Y=xy(k,x,y)
        return ok(X,Y) and not g.contains_xy(streams_mask,X,Y) and height(k,x,y)>-4330
    before=sum(map(len,sources.values()))
    for _ in range(count):
        a=q.random()*2*pi
        d=q.uniform(minimum,rad)
        x,y=cos(a)*d,sin(a)*d
        if not valid(x,y):continue
        f=sin(x/20+y/16)+.6*sin(x/9-y/13)+.52*cos(y/7)
        if f<-.73:continue
        X,Y=xy(k,x,y);h=height(k,x,y)
        steep=max(abs(height(k,x+dx,y+dy)-h) for dx,dy in [(2,0),(0,2),(-2,0),(0,-2)])
        if steep>108:continue
        if f>.72 and q.random()<.29 and d>54 and steep<66 and not any(hypot(x-u,y-v)<9 for u,v in trees):
            typ='Oaks' if (q.random()<.78 and k!='synod') else 'Firs'
            push(typ,X,Y,h-22,q.uniform(.71,1.22))
            trees.append((x,y))
        for j in range(q.randint(3,8)):
            u=x+q.gauss(0,5.4);v=y+q.gauss(0,3.8)
            if not valid(u,v):continue
            X,Y=xy(k,u,v);z=height(k,u,v)
            typ=q.choices(['Blackthorn','Heather','Shingle','Blossom'],[3,7,1 if steep<39 else 6,4])[0]
            push(typ,X,Y,z-(14 if typ=='Shingle' else 6),q.uniform(.66,1.34))
    print(k,'new',sum(map(len,sources.values()))-before,'trees',len(trees))
save('wild_hills')
