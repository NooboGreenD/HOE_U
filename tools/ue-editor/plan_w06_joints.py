from plan_w06_network import *
d=read('way_courses');q=read('way_beds')
allroads={**d,**q}
lines={k:g.LineString([p[:2]for p in v['path']])for k,v in allroads.items()}
join={};signs={}
for k in q:
    if k.startswith('Cross'):
        for i in [0,-1]:
            p=q[k]['path'][i][:3]
            n=min(d,key=lambda r:lines[r].distance(g.Point(p[:2])))
            dist0=lines[n].distance(g.Point(p[:2]))
            if dist0>32 and dist0<255:
                a=nearest_points(lines[n],g.Point(p[:2]))[0]
                join[k+str(abs(i))]=[(a.x+p[0])/2,(a.y+p[1])/2,p[2],min(q[k]['width']*141,332)]
for key,j,r in [('30_0',0,610),('33_0',0,516),('Link31',-1,448),('27_1',-1,517),('Link26',-1,395),('Bank',0,426),('Mire',0,361),('Station_0',0,376),('Q10',0,391),('Wax',0,424),('Cove',0,288),('Ford',0,387),('Winch',0,225),('Slip',0,431),('Q19',0,309)]:
    join[key]=[*allroads[key]['path'][j][:3],r]
# Choose a dry verge between branches. Labels identify the carved pictogram
# and point to the outgoing arm rather than the straight line to its destination.
for key,kind in [('30_0','port'),('33_0','ore'),('Q10','salt'),('Mire','fungi'),('Q19','fish'),('Wax','hive'),('Bank','fungi'),('Z11','shrine'),('Z09','ore'),('Z12','ore'),('Q15','oak'),('Q16','oak'),('Q17','fungi'),('Cove','fish'),('Castle','tower'),('Q11','salt'),('Q12','hive'),('Q13','hive'),('Q14','hive'),('Q18','fungi'),('Station_0','tower')]:
    a=allroads[key]['path'];x,y,h=a[0][:3]
    target=a[min(6,len(a)-1)];t=atan2(target[1]-y,target[0]-x)
    candidates=[]
    for u in (1,-1):
        for phi in [.85,1.21,.65,1.58,2.13,2.61]:
            for r in (546,697,824,1045):
                p=x+r*cos(t+u*phi),y+r*sin(t+u*phi)
                if G.rail[cell(p)] or not inside(*p):continue
                gap=min(l.distance(g.Point(p))-100*allroads[k]['width']for k,l in lines.items())
                if gap<152:continue
                candidates.append([r+abs(gap-245)+58*phi,*p])
    if not candidates:continue
    for _,xx0,yy0 in sorted(candidates):
        if all(hypot(p[0]-xx0,p[1]-yy0)>640 for p in signs.values()):break
    else:continue
    signs[key]=[xx0,yy0,h,degrees(t),kind]
print('joins',len(join),'signs',len(signs))
write('way_details',dict(signs=signs,joins=join))
