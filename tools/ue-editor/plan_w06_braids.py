"""Broken ribbons of vegetation on the four W06 tributaries, including the salt road."""
from plan_w06_roves import *
def plan():
    rng=random.Random(6060465)
    corridor=g.LineString([(-1356000+100*x,617600+100*y)for x,y,*_ in read('bends_walk')['trail']]).buffer(980)
    obstacles=[corridor]
    for k,v in lanes().items():
        obstacles.append(g.LineString([p[:2]for p in v['path']]).buffer(v['width']*100+115))
    avoid=g.union_all(obstacles)
    g.prepare(avoid)
    out=defaultdict(list)
    for k,river in water.items():
        path=np.array(routes['rivers'][k])
        ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1))]
        def pose(d):
            q=min(river.length-1,max(0,d))
            j=np.searchsorted(ds,q,side='right')
            t=(q-ds[j-1])/(ds[j]-ds[j-1])
            x,y,h=path[j-1]*(1-t)+path[j]*t
            a,b,_=(path[j]-path[j-1])/(ds[j]-ds[j-1])
            return float(x),float(y),float(h),float(a),float(b)
        for s in (-1,1):
            cape=k==39
            drift=rng.uniform(-pi,pi)
            def dot(key,along,lateral,lo,hi):
                x,y,h,a,b=pose(along)
                x-=lateral*b*s;y+=lateral*a*s
                if lateral<705 or not inside(x,y):return
                t=cell([x,y])
                if G.rail[t] or hypot(x+496877,y-995104)<139000:return
                if not cape and G.works[t]:return
                if cape and (hypot(x+1356000,y-617600)<13200 or hypot(x+1320504,y-618395)<8800):return
                if g.contains_xy(avoid,x,y):return
                if key in ['Osier','Pine','Limb','Thorn'] and (not G.safe[t] or grad[t]>.32):return
                out[key].append([round(x,1),round(y,1),round(h,1),round(degrees(atan2(b,a))+rng.uniform(-142,127),1),round(rng.uniform(lo,hi),3),k])
            d=2400.
            while d<ds[-1]-(17400 if cape else 7800):
                d+=rng.uniform(310,921) if cape else rng.uniform(631,1411)
                f=.44*sin(d/2727+drift)+.23*cos(d/1219-drift)+.24*sin(d/5640+drift*2)
                if f<-.35 and rng.random()<.78:continue
                lush=rng.random()<.57+.46*f
                if lush:
                    for _ in range(rng.randint(2,5)):
                        a=d+rng.gauss(0,511);b=rng.uniform(1130,2400)
                        for j in range(rng.randint(3,8)):
                            dot('Rush' if b<1720 else 'Marsh',a+rng.gauss(0,185),b+rng.gauss(0,154),.59,1.43)
                    for _ in range(rng.randint(1,5)):dot('Thorn',d+rng.gauss(0,442),rng.uniform(1820,3460),.44,1.15)
                if not lush or rng.random()<.29:
                    for _ in range(rng.randint(2,6)):dot('Shale',d+rng.gauss(0,343),rng.uniform(1050,1820),.46,1.59)
                if rng.random()<(.47 if cape else .15)+.15*f:
                    c=rng.uniform(2300,5100)
                    for _ in range(rng.randint(1,5 if cape else 3)):
                        dot('Osier',d+rng.gauss(0,785),c+rng.gauss(0,684),.41,1.16)
                    if rng.random()<.33:dot('Limb',d,c+440,.61,1.15)
                if not cape or not 32000<d<98500:continue
                # Copses in the lee of the headland, separated by open sightlines.
                if rng.random()<.41:
                    c=rng.uniform(3800,17200)
                    for j in range(rng.randint(2,8)):
                        a=d+rng.gauss(0,1340);b=c+rng.gauss(0,958)
                        dot('Pine' if b>6520 and rng.random()<.59 else 'Osier',a,b,.46,1.173)
                        for _ in range(rng.randrange(2,6)):dot('Thorn',a+rng.gauss(0,495),b+rng.gauss(0,525),.58,1.04)
                        for _ in range(rng.randrange(4,11)):dot('Bracken',a+rng.gauss(0,882),b+rng.gauss(0,695),.63,1.42)
    write('rove_alluvial',out)
    print({k:len(v)for k,v in out.items()},sum(map(len,out.values())))
if __name__=='__main__':plan()
