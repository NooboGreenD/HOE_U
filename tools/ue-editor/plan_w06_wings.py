from plan_w06_clear import *
import random
live.update(read('road_moves'))
houses=read('road_town')
obstacles={k:footprint(v) for k,v in live.items() if fixed(k)}
for j,(x,y,z,t) in enumerate(read('clear_beds')):
    obstacles['bed'+str(j)]=translate(rotate(box(-2.04,-.95,2.04,.95),t,origin=(0,0)),x,y)
for k,(p,t,lo,hi,n) in houses.items():
    if 'Rookery' in n:d=hi[0]/100+3.75
    elif k.startswith(('W06_Infill','W06_Merchant')):t+=90;d=hi[1]/100+3.2
    else:continue
    x,y=site(p)
    obstacles['door'+k]=LineString([(x,y),(x+d*cos(radians(t)),y+d*sin(radians(t)))]).buffer(1.6)
street=union_all([LineString(p).buffer(w+.78) for _,p,w in read('clear_lines')]+
                 [roads[k].buffer(1.) for k in ('road','lane','bend','net')])
prepare(street)
zone=Polygon([site(v) for v in read('approach')['wall']]).buffer(-6).difference(Point(0,0).buffer(187))
q=random.Random(1376);results={};shapes={}
for mode,target in [('U',16),('L',25)]:
    ks=list(houses)
    q.shuffle(ks)
    for k in ks:
        if sum(v[0]==mode for v in results.values())>=target:break
        p,t,lo,hi,n=houses[k]
        if 'Rookery'in n and 'Hill' not in n and k not in results:i=int(n.split('Rookery')[-1].replace('Fit',''))
        else:continue
        if i<5 or i%4==0 or mode=='U' and i<9:continue
        a=[320,390,444][i//4];b=[234,302,355][i//4]
        x,y=site(p)
        if any(hypot(x-X,y-Y)<31 for X,Y in shapes.values()):continue
        signs=[1,-1];q.shuffle(signs)
        found=False
        for L in [725,590,463]:
            for s in signs:
                hands=[-1,1] if mode=='U' else [q.choice([-1,1])]
                span=316 if mode=='U' else q.choice([365,414])
                ends=[L,L-q.choice([0,105,154])] if mode=='U' else [L]
                left=-a if -1 in hands else a-span-201
                right=a if 1 in hands else -a+span+201
                trial=translate(rotate(box((left-35)/100,s*(b-10)/100,(right+35)/100,s*(b+L+156)/100),t,origin=(0,0)),x,y)
                if street.intersects(trial) or not zone.contains(trial):continue
                if any(v!=k and trial.distance(h)<1.02 for v,h in obstacles.items()):continue
                if max(abs(height('harbour',u,v)-p[2]) for u,v in trial.exterior.coords)>14:continue
                results[k]=[mode,i,s,span,list(zip(hands,ends))]
                obstacles['new'+k]=trial;shapes[k]=(x,y)
                found=True;break
            if found:break
print(Counter(v[0] for v in results.values()),list(results.items())[:2])
(src/'clear_wings.json').write_text(json.dumps(results))
