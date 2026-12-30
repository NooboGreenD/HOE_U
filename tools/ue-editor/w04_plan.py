"""W04 terrain sampling, local route protection and point sets in cm."""
from plan_w06_fen import ground,routes,zone
import shapely as g
import numpy as np
from pathlib import Path
from math import *
import json, random
src=Path(__file__).resolve().parents[2]/'HOE/Saved/Zasevye'
def read(k):return json.loads((src/(k+'.json')).read_text(encoding='utf-8'))
def save(k,v):(src/(k+'.json')).write_text(json.dumps(v,separators=(',',':')),encoding='utf-8')
sites=read('sites')
data=read('survey')
def point(k,a,b):
    x,y,z,t=sites[k];c=cos(radians(t));s=sin(radians(t))
    return (x+100*(a*c-b*s),y+100*(b*c+a*s))
def local(k,x,y):
    a,b,z,t=sites[k];c=cos(radians(t));s=sin(radians(t))
    return ((x-a)*.01*c+(y-b)*.01*s,(y-b)*.01*c-(x-a)*.01*s)
def h(k,a,b):return round((ground(*point(k,a,b))-sites[k][2])*.01,4)
def lines(which):
    return [g.LineString([v[:2]for v in q]) for q in routes[which]if len(q)>1]
roads,water,tracks=[g.MultiLineString(lines(k)) for k in ('roads','rivers','rails')]
def inzone(x,y):
    return zone[round(y/routes['cm'])+1442,round(x/routes['cm'])+1463]==3
def grid():
    for k in sites:
        spans=[-212,213] if k!='J1'else [-78,79]
        save('floor_'+k,[spans[0],[[h(k,i,j) for i in range(*spans)]for j in range(*spans)]])
def positions(k):
    for n,v in data.items():
        if not n.startswith(k+'_'):continue
        for p in ([v[0]] if v[2]!='Actor' else next(iter(v[3].values()))):
            yield n.split('_')[1],*local(k,*p[:2])
def links():
    for k in sites:
        p=g.Point(sites[k][:2]);q=roads.interpolate(roads.project(p))
        r=g.LineString([*([p,q])])
        print(k,'road',list(map(round,local(k,q.x,q.y))),round((ground(q.x,q.y)-sites[k][2])*.01,2),'track',round(r.distance(tracks)/100),'water',round(r.distance(water)/100),'zone',inzone(p.x,p.y))


from plan_w06_fen import field,x0,y0,step,z0,dz
def fade(low,high,v):
    a=np.clip((v-low)/(high-low),0,1)
    return a*a*(3-2*a)
def atlas(castle=False):
    info={}
    if castle:
        sites['C1']=read('castle_grid')[0]
    for k,n in ([('C1',142)] if castle else [('P1',187),('P2',158),('J1',96),('P3',178)]):
        ox,oy=sites[k][:2]
        ix,iy=round((ox-x0)/step),round((oy-y0)/step)
        X,Y=x0+step*ix,y0+step*iy
        u,v=np.meshgrid(np.arange(-n,n+1),np.arange(-n,n+1))
        xx,yy=X+step*u,Y+step*v
        altitude=z0+dz*field[iy+v,ix+u]
        a,b=(xx-ox)*.01,(yy-oy)*.01
        d=np.hypot(a,b)
        ripple=.39*np.sin(a*.019+.29*np.sin(.07*b))+.34*np.cos(.017*b+.32*np.cos(.015*a))+.17*np.sin(.006*a-.011*b)+.10*np.cos(.081*a+.071*b)
        cover=1.-fade(.59,.991,d/(n*.01*step)+.079*ripple)
        cover*=1.-fade(.925,1,np.maximum(np.abs(u),np.abs(v))/n)
        inside=zone[np.rint(yy/routes['cm']).astype(int)+1442,np.rint(xx/routes['cm']).astype(int)+1463]==3
        cover*=inside
        t=g.box(xx.min()-15200,yy.min()-15200,xx.max()+15200,yy.max()+15200)
        pts=g.points(xx,yy)
        for obj,min_d,extra in [(tracks,8900,5000),(water,2650,2500),(roads,790,1540)]:
            obj=obj.intersection(t)
            if not obj.is_empty:cover*=fade(min_d,min_d+extra,g.distance(pts,obj))
        height=np.rint(np.clip((altitude+6200)*(65535./25800),0,65535)).astype(int)
        cover*=(altitude>-6100)&(altitude<19500)
        tone=.578+.204*ripple+.158*np.cos(.0083*a+.36*np.sin(.01*b))+.06*np.sin(.0031*b)
        if k=='C1':
            tone=.462+.276*ripple+.072*np.cos(.015*a+.019*b)
            tone*=.19+.81*fade(42,183,d)
        elif k!='J1':
            dist=d*(1+.064*np.sin(.062*a)+.038*np.cos(.098*b))
            tone=tone*fade(20,88,dist)+.079*(1-fade(20,88,dist))
            tone-=.145*(1-fade(0.,6.,np.abs(dist-54)))
        else:tone*=.24+.76*fade(10,38,d)
        pix=np.stack([height%256,height//256,np.rint(cover*254),np.rint(np.clip(tone,0,1)*255)],axis=2)
        w=2*n+1
        (src/('T_W04_'+k+'.tga')).write_bytes(bytes((0,0,2,0,0,0,0,0,0,0,0,0,w&255,w>>8,w&255,w>>8,32,0x28))+pix.astype('u1').tobytes())
        info[k]=[X,Y,w*step]
        print(k,round(np.sum(cover)*64/1e6,2),'km2',np.min(altitude),np.max(altitude))
    save('atlasC' if castle else 'atlas',info)


def walks():
    # +X points through each fenced opening. Keep this line straight until clear of the cargo.
    controls={
        'P1':[(24,0),(86,0),(167,12),(228,9),(349,-25),(468,-17),(597,17),(741,1)],
        'P2':[(23,0),(95,0),(194,-17),(375,-53),(486,-43),(628,14),(758,32),(905,5),(957,0),(982,0),(1048,0),(1071,0)],
        'P3':[(24,0),(94,0),(243,21),(385,17),(524,-28),(694,-46),(818,-8),(981,48),(1149,72),(1237,63),(1509,-25),(1615,-45),(1804,-38),(1959,-2)],
        'J1':[(2.8,0),(21,0),(61,15),(156,46),(241,102),(315,121),(421,185),(489,202)]}
    for k,ctl in controls.items():
        anchor=g.Point(sites[k][:2]);q=roads.interpolate(roads.project(anchor))
        end=local(k,q.x,q.y);ctl.append(end)
        def curve(j,t):
            a,b,c,d=map(lambda i:ctl[max(0,min(i,len(ctl)-1))],(j-1,j,j+1,j+2))
            return [(2*b[i]+(c[i]-a[i])*t+(2*a[i]-5*b[i]+4*c[i]-d[i])*t*t+(3*(b[i]-c[i])+d[i]-a[i])*t**3)*.5 for i in (0,1)]
        def lane(x,y):
            if k=='P2'and 957<=x<=1071:return 0.
            fade=min(1.,max(0,(x-(18 if k=='J1'else 79))*.027),max(0,(end[0]-x)*.061))
            if k=='P2':fade=min(fade,abs(x-957)*.05,abs(x-1071)*.05)
            return y+fade*(1.34*sin(x*.057)+1.08*cos(x*.094)+.29*sin(x*.143))
        steps=[curve(j,i/80)for j in range(len(ctl)-1)for i in range(80)]+[end]
        shape=g.LineString([(x,lane(x,y))for x,y in steps])
        width={'J1':.89,'P1':1.79,'P2':1.93,'P3':2.38}[k]
        count=ceil(shape.length/1.76)
        path=[]
        for i in range(count+1):
            t=i*shape.length/count
            p=shape.interpolate(t);x,y=p.x,p.y
            a=shape.interpolate(max(0,t-.65));b=shape.interpolate(t+.65)
            angle=atan2(b.y-a.y,b.x-a.x)
            w=width*(1+.042*sin(x*.639)+.083*sin(x*.131)+.038*sin(x*1.637))
            if k=='P2'and 976<x<1056:w=w+(2.11-w)*min(1,(x-976)/15,(1056-x)/14)
            z=h(k,x,y)
            assert inzone(*point(k,x,y)),(k,i)
            path.append([round(x,4),round(y,4),float(z),round(angle,6),round(w,3)]+[float(h(k,x-sin(angle)*w*side,y+cos(angle)*w*side))for side in (-1,-.54,.54,1)])
        grade=[abs(b[2]-a[2])/hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(path,path[1:])if not(k=='P2' and 988<a[0]<1045)]
        r=g.LineString([point(k,*p[:2])for p in path])
        print(k,'length',round(shape.length,2),'max slope',round(max(grade)*100,1),'%','paved',round(r.distance(roads)/100,3),'water',round(r.distance(water)/100),'track',round(r.distance(tracks)/100),'end',end)
        save('lane_'+k,path)


def keepout(k):
    # All experiments in a single local tangent plane. Distances below in metres.
    x,y=sites[k][:2]
    import shapely.affinity as af
    near=g.box(x-237000,y-237000,x+237000,y+237000)
    def frame(obj):
        obj=af.translate(obj.intersection(near),-x,-y)
        return af.rotate(af.scale(obj,.01,.01,origin=(0,0)),-sites[k][3],origin=(0,0))
    elems=[]
    for obj,r in [(tracks,87),(water,27),(roads,11.5)]:elems.append(frame(obj).buffer(r))
    protections={'BrassFence':3.5,'Chapel':16.8,'Well':3.2,'VeinCrates':2.8,'Campfire':2,'RuinHouse':8.15,'Cart':3.25,'LampPost':.9,'LicenceDesk':2.6,'ExpeditionTent':7.45,'Tripod':2,'VeinCut':2.5,'TentRidge':4.8,'Still':2.4,'ForgerDesk':2.6,'Foe':1.5}
    for typ,px,py in positions(k):
        if typ in protections:elems.append(g.Point(px,py).buffer(protections[typ],quad_segs=6))
    for label,v in data.items():
        if label.startswith(k+'_') or v[2]=='Actor':continue
        x1,y1=local(k,*v[0][:2])
        if max(abs(x1),abs(y1))<2310 and hypot(x1,y1)>78:elems.append(g.Point(x1,y1).buffer(18))
    if k!='J1':
        elems.append(g.Point(0,0).buffer(13.2))
        elems.append(g.MultiLineString(read(k+'_veins')).buffer(.55,quad_segs=4))
        elems.append(g.box(0,-3.1,100,3.1))
    else:elems.append(g.Point(0,0).buffer(15.6))
    path=read('lane_'+k)
    route=g.LineString([p[:2]for p in path])
    elems.append(route.buffer(max(p[4]for p in path)+.22))
    return route,g.union_all(elems)
def vegetation(k,seed):
    from collections import defaultdict
    q=random.Random(seed)
    route,base=keepout(k)
    rings=[base.buffer(v,quad_segs=4)for v in [1.71,2.52,6.8]]
    for geom in rings:g.prepare(geom)
    out=defaultdict(list)
    def add(key,a,b,s,margin,sink):
        if g.contains_xy(rings[margin],a,b):return
        x,y=point(k,a,b)
        if not inzone(x,y):return
        z=ground(x,y)
        slopex=(ground(x+175,y)-ground(x-175,y))/350
        slopey=(ground(x,y+175)-ground(x,y-175))/350
        if hypot(slopex,slopey)>.29:return
        t=q.random()*tau
        pitch=degrees(atan(cos(t)*slopex+sin(t)*slopey))if margin==0 else 0
        roll=degrees(atan(sin(t)*slopex-cos(t)*slopey))if margin==0 else 0
        out[key].append([round(float(i),3) for i in [x,y,z-sink,degrees(t),s,pitch,roll]])
    radius=710 if k=='J1'else 1020
    trunks=defaultdict(list)
    for i in range(39 if k=='J1' else 64):
        theta=q.random()*tau
        r=q.uniform(60,radius)
        px,py=r*cos(theta),r*sin(theta)
        axis=theta+q.uniform(.75,2.35)
        length=q.uniform(24,86)
        for j in range(q.randint(12,56)):
            t=q.gauss(0,length*.75);v=q.gauss(0,14)+11*sin(t*.022+theta)
            a,b=px+cos(axis)*t-sin(axis)*v,py+sin(axis)*t+cos(axis)*v
            if hypot(a,b)<(25 if k=='J1' else 98)or hypot(a,b)>radius:continue
            u,v=floor(a/10),floor(b/10)
            if any(hypot(a-x,b-y)<7.96 for l in range(u-1,u+2) for m in range(v-1,v+2)for x,y in trunks[l,m]):continue
            if g.contains_xy(rings[2],a,b):continue
            trunks[u,v].append((a,b))
            add('Oaks' if i%4 or j%3==0 else 'Alders',a,b,q.uniform(.75,1.37),2,18)
            if j%3==0:add('Hazel',a+q.uniform(-5,5),b+q.uniform(-5,5),q.uniform(.71,1.14),1,12)
    # Road verges break up into drifts at the shoulders. No uniform hedge on both sides.
    for j in range(int(route.length/6.5)):
        t=q.uniform(0,route.length)
        sign=q.choice((-1,1))
        for _ in range(q.randint(5,18)):
            at=min(route.length-.5,max(0,t+q.gauss(0,6)))
            p=route.interpolate(at);p1=route.interpolate(at+.49)
            az=atan2(p1.y-p.y,p1.x-p.x)
            w=sign*q.uniform(3.2,12.5)
            a,b=p.x-w*sin(az),p.y+w*cos(az)
            key=q.choices(['Grass','Heads','Briar','Hazel','Shale'],weights=[38,18,16,8,20])[0]
            add(key,a,b,q.uniform(.68,1.28),int(key in ('Hazel','Briar')),10 if key=='Hazel' else 3)
    for i in range(1160 if k!='J1' else 828):
        a=q.random()*tau;r=q.uniform(12,248 if k!='J1'else 162)
        px,py=r*cos(a),r*sin(a)
        key=q.choices(['Grass','Bent','Heads','Briar','Shale','Hazel'],weights=[35,14,21,12,14,4])[0]
        if r<73 and key=='Hazel':key='Shale'
        az=.56+.72*sin(.027*px)+.51*sin(.019*py)
        for j in range(q.randint(2,7) if key in ['Hazel','Shale','Briar']else q.randint(7,22)):
            t=q.gauss(0,5.6);v=q.gauss(0,2.28)
            a,b=px+cos(az)*t-sin(az)*v,py+sin(az)*t+cos(az)*v
            add(key,a,b,q.uniform(.59,1.32),int(key in ('Hazel','Briar')),9 if key=='Hazel' else 3)
    save('seed_'+k,out)
    print(k,{n:len(v)for n,v in out.items()},sum(map(len,out.values())),flush=True)
def grow():
    for i,k in enumerate(sites):vegetation(k,i*1387+973)


def camp_sites():
    camps={}
    for k in ('P1','P2','P3'):
        p=read('lane_'+k)
        opts=[]
        cover=read('seed_'+k)
        pts=np.array([local(k,*row[:2]) for name,rows in cover.items() for row in rows if name in ('Hazel','Alders','Oaks')])
        for x,y,z,t,*_ in p:
            if abs(x-500)>36:continue
            for side in (-1,1):
                az=t+side*pi*.5
                co,si=cos(az),sin(az)
                px,py=x+co*39,y+si*39
                def P(i,j):return px+co*i-si*j,py+si*i+co*j
                e=[abs(h(k,*P(i,j))-h(k,*P(i+di,j+dj)))for i in range(-27,29,6)for j in range(-31,32,7)for di,dj in [(5,0),(0,5)]]
                close=np.sum(np.hypot(pts[:,0]-px,pts[:,1]-py)<55)
                value=max(e)+np.mean(e)+.0015*abs(hypot(px,py)-500)+close*.05
                opts.append((float(value),int(close),float(max(e)),(px,py,az)))
        score,count,rise,(px,py,az)=min(opts)
        c,s=cos(az),sin(az)
        def P(i,j):return px+c*i-s*j,py+s*i+c*j
        camp=[*point(k,px,py),ground(*point(k,px,py)),sites[k][3]+degrees(az)]
        f=lambda i,j:float(h(k,*P(i,j))-h(k,px,py))
        camps[k]=dict(site=camp,rel=[px,py,az],floor=[[round(f(x,y),4)for x in range(-45,46)]for y in range(-45,46)])
        print(k,round(hypot(px,py),1),count,round(rise,3),camp)
    save('camps',camps)


def marches():
    from collections import defaultdict
    q=random.Random(92173)
    v=data['C1_StoneGate_01'];sites['C']=[*v[0],v[1]]
    out=defaultdict(list)
    cx,cy=sites['C'][:2]
    region=g.box(cx-112000,cy-112000,cx+112000,cy+112000)
    forbid=g.union_all([obj.intersection(region).buffer(r) for obj,r in [(tracks,8900),(water,2900),(roads,1832)]])
    g.prepare(forbid)
    def plant(k,a,b,t):
        x,y=point('C',a,b)
        if not inzone(x,y) or g.contains_xy(forbid,x,y):return
        if a>=365 and abs(b)<18:return
        if -190<a<388 and abs(b)<(173 if a<61 else 146 if a<210 else 121):return
        z=ground(x,y)
        rise=hypot(ground(x+187,y)-ground(x-187,y),ground(x,y+187)-ground(x,y-187))/374
        if rise>.298:return
        scale=round(q.uniform(.79,1.35),3)
        out[k].append([round(float(i),3)for i in [x,y,z-t,q.uniform(0,360),scale,0,0]])
    for i in range(92):
        theta=q.random()*tau;r=q.uniform(190,788)
        x,y=52+r*cos(theta),r*sin(theta)
        for j in range(q.randint(7,40)):
            s=q.gauss(0,38)
            a,b=x+s*sin(theta),y-s*cos(theta)+q.gauss(0,18)
            if j%2==0:plant(q.choice(['Oaks','Oaks','Alders']),a,b,21)
            for k,t in [('Hazel',11),('Briar',9),('Grass',5),('Shale',4)]:
                plant(k,a+q.gauss(0,5),b+q.gauss(0,6),t)
    for i in range(470):
        a,b=q.uniform(-210,525),q.choice([1,-1])*q.uniform(133,262)
        for j in range(18):
            plant(q.choice(['Grass','Heads','Bent','Grass']),a+q.gauss(0,6),b+q.gauss(0,4),3)
    # Shoulder drifts follow the surviving approach lane.
    for i in range(920):
        a,b=q.uniform(380,620),q.choice([1,-1])*q.uniform(19,45)
        plant(q.choice(['Grass','Heads','Bent','Briar']),a,b,5)
    # Keep raised shrubberies off streets, close the bare outer ring around camp clearings.
    for k,item in read('camps').items():
        v=item['site'];sites['outpost']=v
        for i in range(54):
            phi=q.uniform(-2.436,2.4);d=q.uniform(44,78)
            x,y=d*cos(phi),d*sin(phi)
            for j in range(17):
                a,b=x+q.gauss(0,5),y+q.gauss(0,6)
                if hypot(a,b)<42 or a<-19:continue
                xx,yy=point('outpost',a,b)
                if not inzone(xx,yy):continue
                name=q.choices(['Oaks','Hazel','Briar','Grass','Heads','Bent'],weights=[4,6,8,39,22,21])[0]
                out[name].append([round(float(i),3)for i in [xx,yy,ground(xx,yy)-(17 if name in ('Oaks','Hazel')else 4),q.uniform(0,360),q.uniform(.72,1.21),0,0]])
    for area in ('Castle','CampP1','CampP2','CampP3'):
        if area=='Castle':test=lambda x,y:hypot(x-cx,y-cy)<130000
        else:
            ox,oy=read('camps')[area[-2:]]['site'][:2]
            test=lambda x,y:hypot(x-ox,y-oy)<11000
        selection={name:[p for p in vs if test(*p[:2])]for name,vs in out.items()}
        selection={name:vs for name,vs in selection.items()if vs}
        save('seed_'+area,selection)
        print(area,sum(map(len,selection.values())))


def expansion():
    from collections import defaultdict
    import shapely.affinity as af
    C=sites['C']=read('castle_grid')[0]
    q=random.Random(7413)
    def H(x,y):return float(h('C',x,y))
    def soften(coords):
        for i in range(3):
            pts=[coords[0]]
            for a,b in zip(coords,coords[1:]):
                pts.extend([tuple(.77*u+.23*v for u,v in zip(a,b)),tuple(.23*u+.77*v for u,v in zip(a,b))])
            coords=pts+[coords[-1]]
        return g.LineString(coords)
    def orchard(x,y):
        # A long outward-falling bank with an orchard at the foot of the west wall.
        trend=-7.-.174*(x-90)-.107*(-y-65)-3.28*min(1,max(0,(x-148)/60))
        return max(H(x,y)+.61,trend)
    def roof(x,y):
        if 85<=x<=368 and y<-65:
            v=min(1.,(x-85)/14.,(368-x)/32.)
            return H(x,y)+(orchard(x,y)-H(x,y))*v
        return H(x,y)
    def edge(x):return -141.-9.41*sin(x*.049)-11.8*cos(.025*x)
    bank=[]
    for i in range(143):
        x=85+283*i/142
        bank.append([[round(x,3),round(y,3),round(roof(x,y),3),round(H(x,y),3)]for y in np.linspace(-65.01,edge(x),22)])
    save('orchard',bank)
    pits=[(153,100,-33.15),(219,100,-33.15),(233,100,-33.19),(268,100,-41.24),(320,100,-54.78),(370,100,-67.26),(401,100,H(401,100))]
    lanes=[
        ('ore',4.72,[(x,y)for x,y,z in pits]),
        ('supply',3.65,[(401,100),(441,94),(471,71),(511,51),(548,35),(556,-3.36)]),
        ('eastern',3.1,[(384,-2.31),(398,45),(419,56),(456,46),(490,22),(527,12),(540,-3.31)]),
        ('porters',2.55,[(428,-2.6),(439,54),(450,120),(475,142),(531,133),(567,110),(591,73),(585,32),(586,-3.52)]),
        ('hauliers',2.38,[(326,100),(349,137),(391,157),(439,148),(478,116),(508,81),(556,87),(588,75)]),
        ('smoke',2.48,[(419,55),(408,99),(396,147),(386,158)]),
        ('oakstreet',3.4,[(413,-2.48),(424,-40),(462,-54),(537,-41),(560,-56),(579,-36),(583,-3.52)]),
        ('tanners',2.61,[(367,-2.23),(380,-56),(388,-89),(416,-111),(443,-105),(478,-83),(500,-87),(552,-125),(586,-97),(579,-36)]),
        ('southfield',2.43,[(350,-111),(395,-153),(454,-143),(512,-154),(557,-124)]),
        ('chandler',2.51,[(451,-143),(431,-105),(425,-48),(426,-38)]),
        ('furnishers',2.31,[(503,-152),(490,-89),(511,-47),(521,-3.12)]),
        ('garden',2.12,[(105,-98),(148,-94),(189,-104),(229,-97),(268,-92),(320,-105),(350,-111),(387,-90)]),
        ('bow',1.64,[(147,-95),(185,-77),(218,-79),(230,-98)]),
        ('orchard',1.72,[(110,-98),(128,-116),(164,-112),(205,-117),(252,-115),(283,-106),(312,-105)]),
        ('square',2.2,[(454,148),(492,160),(538,152),(546,125)])]
    ribbons={};buffer=[]
    def zmap(name,x,y):
        if name=='ore':
            return float(np.interp(x,[v[0]for v in pits],[v[2]for v in pits]))
        if name in ('tanners','eastern','porters','oakstreet') and x<441 and abs(y)<37:
            roadz=-53.5-(x-352)*15.43/69
            if x>421:roadz=H(x,y)+.26*max(0.,1.-abs(y)*.078)
            a=max(0.,min(1.,(abs(y)-5.8)/25.4))
            return H(x,y)*a+roadz*(1-a)
        if name=='hauliers' and x<375 and y<146:
            a=max(0.,min(1.,(y-105.)/39.))
            return H(x,y)*a+(1-a)*float(np.interp(x,[v[0]for v in pits],[v[2]for v in pits]))
        return roof(x,y) if y<0 else H(x,y)
    lines={}
    for name,w,p in lanes:
        line=g.LineString(p) if name=='ore' else soften(p)
        pts=[]
        for d in np.linspace(0,line.length,ceil(line.length/1.49)+1):
            t=line.interpolate(d);a=line.interpolate(max(0,d-.41));b=line.interpolate(d+.41)
            x,y=t.x,t.y;az=atan2(b.y-a.y,b.x-a.x)
            width=w*(1+.035*sin(d*.499)+.024*sin(d*.16)) if name!='ore'else w
            zs=[zmap(name,x-sin(az)*width*r,y+cos(az)*width*r) for r in (-1,0,1)]
            pts.append([round(v,4)for v in (x,y,az,width,*zs,H(x,y))])
        lines[name]=line
        ribbons[name]=pts;buffer.append(line.buffer(w+1.251))
    # Preserve the provincial highway, the old gate approach and every new intersection.
    buffer.append(g.LineString([(339,-2),(650,-3.9)]).buffer(8.661))
    forbidden=g.union_all(buffer)
    cover=[forbidden]
    homes=[];seen=[]
    for name in ['porters','southfield','supply','oakstreet','hauliers','chandler','tanners','furnishers','smoke','eastern','square']:
        route=lines[name]
        for side in (-1,1):
            d=q.uniform(2,10)
            while d<route.length-3:
                start=d;d+=q.uniform(3.21,5.25)
                p=route.interpolate(start);a=route.interpolate(max(start-1,0));b=route.interpolate(start+1)
                angle=atan2(b.y-a.y,b.x-a.x)
                s=q.uniform(.837,1.09)
                yaw=angle+(pi if side>0 else 0)+q.uniform(-.207,.207)
                gap=q.uniform(11.9,17.4)
                x=p.x-side*gap*sin(angle);y=p.y+side*gap*cos(angle)
                if x<376 or x>596 or abs(y)>168:continue
                if any(hypot(x-a,y-b)<12.719*(s+r)*.5 for a,b,r in seen):continue
                poly=af.translate(af.rotate(g.box(-5.4*s,-5.89*s,5.4*s,7.12*s),degrees(yaw),origin=(0,0)),x,y)
                if poly.intersects(forbidden) or any(poly.intersects(g0)for g0 in cover[1:]):continue
                z=H(x,y);t=cos(yaw);u=sin(yaw)
                def ht(a,b):return H(x+t*a-u*b,y+u*a+t*b)
                corners=[ht(a*s,b*s)for a in (-4.65,0,4.65)for b in (-4.95,0,4.95)]
                floor=max(corners)+.13
                if floor-min(corners)>3.92 or floor-ht(0,5*s)>2.612:continue
                scale=s
                typ=q.choice([0,2,4,5,7,8,9,10,11,12,13,14,15])
                size=4.687 if typ<8 else 4.81
                a0,b0=x-u*size*s,y+t*size*s
                height=floor-ht(0,size*s)
                lx=max(1.,height*1.78)
                while lx<8.9 and (floor-ht(0,size*s+lx))>.48*lx:lx+=.47
                if lx>7.72:continue
                base=ht(0,size*s+lx)
                if g.LineString([(a0,b0),(a0-u*lx,b0+t*lx)]).buffer(1.37).intersects(forbidden):continue
                if base>floor+.13:continue
                cover.append(poly);seen.append((x,y,s))
                homes.append([typ,[x,y,floor],degrees(yaw),s,lx,base,min(corners),p.x,p.y])
                d+=8.636
    save('blocks',homes);save('suburbways',ribbons)
    print('plots',len(homes),round(sum(l.length for l in lines.values())),flush=True)
    # Isolate all the protected land touched by the new town from the old forest.
    result=defaultdict(list)
    for name,vv in read('seed_Castle').items():
        for v in vv:
            x,y=local('C',*v[:2])
            if not (-183<x<611 and abs(y)<186):result[name].append(v)
    tree=[]
    for _ in range(5800):
        x=q.uniform(103,339);y=q.uniform(edge(x)+6.5,-72)
        typ=q.choices(['Alders','Oaks','Hazel','Heads','Grass','Briar'],weights=[8,6,9,24,43,10])[0]
        if min(abs(x-r) for r in (107,146,237,289,343))<4.2:continue
        if forbidden.contains(g.Point(x,y)):continue
        islarge=typ in ['Alders','Oaks','Hazel']
        if islarge:
            if forbidden.distance(g.Point(x,y))<3.41 or any(hypot(x-a,y-b)<6.31 for a,b in tree):continue
            tree.append((x,y))
        if not islarge and q.random()<.39:continue
        z=C[2]+100*roof(x,y)-(14 if islarge else 3.1)
        result[typ].append([round(float(t),3) for t in (*point('C',x,y),z,q.uniform(0,360),q.uniform(.55,.849) if islarge else q.uniform(.58,1.19),0,0)])
    save('seed_Orchards',result)
    print('new pcg',len(tree),sum(map(len,result.values())),flush=True)


def aprons():
    sites['C']=read('castle_grid')[0]
    paths=[]
    for typ,(x0,y0,z0),t,s,l,landing,low,x,y in read('blocks'):
        a=radians(t)
        x1=x0-sin(a)*(4.78*s+l);y1=y0+cos(a)*(4.78*s+l)
        row=[]
        for f in np.linspace(0,1,11):
            u=x1+(x-x1)*f;v=y1+(y-y1)*f
            row.append([u,v,float(h('C',u,v))])
        paths.append(row)
    save('aprons',paths)

