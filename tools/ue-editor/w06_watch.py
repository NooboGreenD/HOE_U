"""Two lots inside the Polukruzhye curtain wall. Local X follows quay; Y points into port."""
from w06_clear_roads import *
from math import *
from place_violet import spawn
from build_w06_rooms import desk,library,seat,bed
from violet_core import cable
import struct
K=(-482803.5788,963494.8688)
B=(-479839.0,984517.0)
def turn(p,t):
    c=cos(radians(t));s=sin(radians(t))
    return (p[0]*c-p[1]*s,p[0]*s+p[1]*c)
def local(p,o,t):
    return turn((p[0]-o[0],p[1]-o[1]),-t)
def pt(x,y,z,o=K,t=24):
    a,b=turn((x,y),t)
    return [o[0]+a,o[1]+b,z]
def dump(name,d):(src/(name+'.json')).write_text(json.dumps(d,indent=1))
def scan():
    cur=current({'L1_Keep_01','L1_Tavern_01','L1_Tavern_02'})
    data={}
    for k,a in cur.items():
        p=pos(a)
        x,y=local(p,K,24);s,t=local(p,B,58)
        if not (-7800<x<10500 and -7700<y<8100 or abs(s)<4980 and abs(t)<3410 or 'L1_Tavern' in k):continue
        model='';mats=[]
        if isinstance(a,u.StaticMeshActor)and a.static_mesh_component.static_mesh:
            c=a.static_mesh_component;model=c.static_mesh.get_name()
            mats=[c.get_material(j).get_name() if c.get_material(j) else '' for j in range(c.get_num_materials())]
        data[k]=[p,a.get_actor_rotation().yaw,model,a.get_class().get_name(),xyz(a.get_actor_scale3d()),mats,a.get_editor_property('is_spatially_loaded')]
    dump('watchlots',data)
    loc,rot=test_et20.ws.get_level_viewport_camera_info()
    dump('watchcam',[xyz(loc),[rot.pitch,rot.yaw]])
    print('WATCH_SCAN',len(data),dirty())
def work(cmd):
    if cmd.startswith('soil'):
        import w06_soil,importlib
        yield from importlib.reload(w06_soil).run(cmd[4:])
    if cmd=='bank':yield from bank()
    if cmd=='survey':legacy()
    if cmd=='adapt':yield from adapt()
    if cmd=='scan':scan()
    if cmd=='guard':yield from guard()
    if cmd=='salon':yield from salon()
    if cmd=='inn':yield from inn()
    if cmd=='drill':yield from drill()
    if cmd=='finish':yield from refine()
    if cmd=='slope':measure()
    if cmd=='focus':
        eye,rot=load('watchcam')
        test_et20.ws.set_level_viewport_camera_info(u.Vector(*eye),u.Rotator(pitch=rot[0],yaw=rot[1]))
    if cmd=='patch':yield from patch()
    if cmd=='play':
        ws=test_et20.ws;view=ws.get_level_viewport_camera_info()
        try:
            trial=Tour()
            while not trial.done:yield
        finally:ws.set_level_viewport_camera_info(*view)
    if cmd=='photo':yield from show()
    if cmd=='settle':yield from show(True)
    if cmd=='verify':yield from verify()
    yield

def boot():
    palette();palette2()
    art.pal['Court']=u.load_asset(dest+'/M_W06_CourtSetts')
    art.pal['Roadstone']=u.load_asset(dest+'/M_W06_CarriageStone')
def make(rows,before,batch):
    records={'W06_'+k:['W06_'+n,p,t,solid] for k,n,p,t,solid in rows}
    yield from apply_meshes(current(set(records)),before,records,'watch_'+batch)
def lights(spec,before):
    names=set(spec);cur=current(names)
    items=[]
    for k,(p,power,r) in spec.items():
        if k in cur:continue
        a=spawn(u.PointLight,k,p)
        c=a.get_component_by_class(u.PointLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_light_color(u.LinearColor(1.,.51,.203,1.))
        c.set_intensity(power)
        c.set_cast_shadows(False)
        for key,value in [('attenuation_radius',r),('max_draw_distance',16500.),('source_radius',19.)]:
            c.set_editor_property(key,value)
        items.append(a)
    commit(items,before)

def volume(m,mat,loop,top,depth):
    x=sum(x for x,y in loop)/len(loop);y=sum(y for x,y in loop)/len(loop)
    a=[(i,j,top) for i,j in loop];b=[(i,j,top-depth) for i,j in loop]
    m.face(mat,a,(x,y,top-5))
    m.face(mat,b,(x,y,top-5))
    for i in range(len(loop)):m.face(mat,[a[i-1],a[i],b[i],b[i-1]],(x,y,top-5))

H=-3072.
wall=[(-3230,-7235),(-60,-7500),(4110,-6590),(4110,-2260),(3610,1260),(2990,3210),(-3190,3210)]
def foundation():
    m=Mesh(51066)
    volume(m,'PortDampStone',wall,-14,1375)
    volume(m,'Court',wall,0,15)
    for (x,y),(X,Y) in zip(wall,wall[1:]+wall[:1]):
        d=hypot(X-x,Y-y);c=(X-x)/d;s=(Y-y)/d
        yaw=degrees(atan2(s,c))
        def at(t,w,z):return (x+t*c-s*w,y+t*s+c*w,z)
        count=round(d/380)
        for j in range(count):
            u=(j+.5)*d/count
            if y==3210==Y and abs(at(u,0,0)[0])<448:continue
            for z,h,w,mat in [(-634,1264,83,'Reef'),(-105,43,123,'PortDun'),(-37,54,112,'PortCobble')]:
                m.box(mat,at(u,0,z),(d/count-1,w,h),yaw)
            m.box('PortDampStone',at(u,-59,-554),(88,122,1106),yaw)
            m.box('PortCobble',at(u,-58,-58),(113,164,92),yaw)
            for z in [-288,-533,-778]:
                m.box('Marl',at(u,-46,z),(103,161,22),yaw)
    # Stair landings follow the crest into the lower paved street.
    ys=[3210];levels=[0.]
    for j in range(63):
        ys.append(ys[-1]+(152 if j in (14,30,46) else 36))
        levels.append(-(j+1)*16.7)
    for i,(y,Y) in enumerate(zip(ys,ys[1:])):
        z=levels[i+1];mid=(Y+y)/2
        m.box('PortDampStone',(0,mid,z-242),(730,Y-y+.5,480))
        for j in range(5):m.box('PortCobble' if (j+i)%4 else 'Marl',((j-2)*144,mid,z-7),(143.4,Y-y,14))
        for s in (-1,1):
            m.box('Reef',(s*361,mid,z-155),(51,Y-y+1,366))
            if i%4==0 or Y-y>80:
                for t in (y,Y) if Y-y>80 else (y,):
                    m.tube('iron',(s*361,t,z+17),(s*361,t,z+107),7,8,8)
            beam(m,'SaltOak',(s*361,y,levels[i]+99),(s*361,Y,z+99),14,13)
    for s in [-1,1]:
        for y,z in [(3090,0),(ys[15],levels[15]),(ys[47],levels[47]),(ys[-1],levels[-1])]:
            m.box('PortCobble',(s*395,y,z-81),(85,94,334))
            m.box('PortDun',(s*395,y,z+92),(103,107,21))
            art.lantern(m,s*395,y,z+104)
    return m

def landings():
    # Build solid masonry underneath the three old cantilevered doorsteps and their garden strips.
    rows=load('watchlots')
    for num in ['30','14','12']:
        k='L1_Cabin_'+num;p,t=rows[k][:2]
        m=Mesh(int(num)+188)
        def surface(x,y=0):
            a,b=turn((x,y),t)
            return height('harbour',(p[0]+a+496877)/100,(p[1]+b-995104)/100)-p[2]
        end=838
        m.box('Reef',(243,0,-638),(1192,706,1266))
        m.box('PortCobble',(243,0,-10),(1196,717,20))
        for s in (-1,1):
            for x in range(-289,861,133):
                m.box('PortDampStone',(x,s*352,-450),(88,68,901))
                m.box('Marl',(x,s*352,-36),(106,96,44))
            for y in [150,265]:
                m.box('PortDampStone',(826,s*y,-382),(65,92,760))
            for x in range(322,827,126):
                m.box('Reef',(x,s*345,27),(127,34,54))
                m.box('PortDun',(x,s*345,59),(127,48,13))
                m.tube('PortTarOak',(x,s*345,39),(x,s*345,114),7,8,8)
            beam(m,'SaltOak',(313,s*345,114),(834,s*345,114),12)
        length=next((i for i in range(1,40) if -17*i<=surface(end+i*31)+7),39)
        drop=max(0,-surface(end+length*31)-6)
        for j in range(length):
            x=end+31*(j+.5)
            z=-drop*(j+1)/length
            m.box('Reef',(x,0,z-217),(31.2,252,432))
            m.box('Marl',(x,0,z-5),(31,252,10))
            for s in [-1,1]:
                if j%3==0:m.box('Pitch',(x,s*124,z+38),(10,10,106))
        for s in (-1,1):beam(m,'SaltOak',(end,s*124,96),(end+length*31,s*124,96-drop),12)
        print('WATCH_STEPS',num,length,round(drop),round(surface(811)))
        yield 'QuarryStoop'+num,m,p,t

def barricade():
    m=Mesh(5412)
    for (x,y),(X,Y) in zip(wall[2:],wall[3:]+[wall[0]]):
        d=hypot(X-x,Y-y);c=(X-x)/d;s=(Y-y)/d
        yaw=degrees(atan2(s,c))
        def at(t,w,z):return (x+t*c-s*w,y+t*s+c*w,z)
        count=round(d/31)
        for j in range(count):
            a=(j+.5)*d/count
            if y==Y==3210 and abs(at(a,0,0)[0])<439:continue
            h=m.rng.uniform(186,226)+(32 if j%7==0 else 0)
            k=m.rng.choice(['PortShipwood','PortTarOak','SaltOak','PortUmber'])
            m.tube(k,at(a,29,-17),at(a,29,h),16,14,7)
            m.tube('cut',at(a,29,h),at(a-4,30,h+35),14,1,7)
            if j%7==0:m.tube('iron',at(a,29,h-29),at(a,29,h-14),16,16,8)
        for h in [48,157]:
            if y==Y==3210:
                for sign,edge in ((1,x),(-1,X)):beam(m,'PortTarOak',(edge,3159,h),(sign*444,3159,h),25)
            else:beam(m,'PortTarOak',at(0,51,h),at(d,51,h),24)
    return m

def guard():
    boot()
    before=dirty();cur=current({'L1_Keep_01'})
    check(cur,{'L1_Keep_01'},before)
    rows=[]
    for k,m,p,t in landings():
        publish(k,m);rows.append((k,k,p,t,True))
        yield
    yield from make(rows,before,'doorsteps')
    publish('DrillSquare',foundation())
    yield
    publish('GarrisonPale',barricade())
    yield
    a=cur['L1_Keep_01'];p=pt(0,-5220,H)
    assert a.static_mesh_component.static_mesh.get_name()=='SM_West_Keep'
    if math.dist(pos(a),p)>.1:
        assert math.dist(pos(a),load('watchlots')['L1_Keep_01'][0])<.3
        move(a,p,114);commit([a],before)
    yield from make([(n,n,pt(0,0,H),24,True) for n in ('DrillSquare','GarrisonPale')],before,'garrison')
    print('WATCH_GUARD',dirty()-before)

def forge(name,m):
    missing=[k for k in m.parts if k not in art.pal or not art.pal[k]]
    assert not missing,missing
    publish(name,m)
def refurbish(before,edits):
    cur=current(set(edits));check(cur,set(edits),before);batch=[]
    for k,(name,p,t) in edits.items():
        a=cur[k]
        assert a.static_mesh_component.static_mesh.get_name() in (load('road_live')[k][4],'SM_W06_'+name),k
        assert min(math.dist(pos(a),p),math.dist(pos(a),load('road_live')[k][0]))<.33,k
        assert u.load_asset(dest+'/SM_W06_'+name)
    for k,(name,p,t) in edits.items():
        a=cur[k];swap(a,name,batch)
        if math.dist(pos(a),p)>.1 or abs((a.get_actor_rotation().yaw-t+180)%360-180)>.01:
            move(a,p,t)
            if a not in batch:batch.append(a)
    commit(batch,before)
    print('WATCH_REUSED',list(edits),dirty()-before)
def table(m,x,y,h):
    for i in [-1,1]:
        for j in [-1,1]:m.box('PortTarOak',(x+52*i,y+67*j,h+41),(13,14,83))
    shoe(m,'PortShipwood',(x,y,h+84),(142,175,10),14,4)
    for j in [-1,1]:
        ring(m,'copper',(x+9,y+j*60,h+91),18,2,12)
        m.tube('PortGreenCopper',(x-30,y+j*52,h+89),(x-30,y+j*52,h+109),7,8,10)
    m.tube('PortDun',(x+15,y,h+89),(x+15,y,h+118),4,4,8)
    m.tube('PortGlow2',(x+15,y,h+118),(x+15,y,h+125),2.5,0.5,6)
def patrons(prefix,origin,t,slots,before):
    from w06_furniture import scope,parts
    labels={}
    for i,(x,y,z) in enumerate(slots):
        for s in (-1,1):
            labels['W06_'+prefix+'Chair%d_%s'%(i,'A' if s<0 else 'B')]=(u.HoeBench,pt(x+s*120,y,z+4,origin,t),t+(180 if s>0 else 0),None)
        labels['W06_'+prefix+'Curio%d'%i]=(u.HoeResourceNode,pt(x-32,y+7,z+89.2,origin,t),t+17,parts[i%3])
    cur=current(set(labels));batch=[]
    for k,(cls,p,yaw,model) in labels.items():
        if k in cur:
            assert math.dist(pos(cur[k]),p)<.1;continue
        a=spawn(cls,k,p,yaw)
        a.set_editor_property('tags',[tag,'W06',scope]+(['LooseBrass'] if model else ['RoomSeat','TableSeat','SingleChair']))
        if model:
            c=a.get_component_by_class(u.StaticMeshComponent)
            c.set_static_mesh(u.load_asset(dest+'/SM_W06_'+model))
            c.set_relative_scale3d(u.Vector(1,1,1));c.set_collision_profile_name('NoCollision')
        batch.append(a)
        if len(batch)>=24:commit(batch,before);batch=[];yield
    commit(batch,before)
    print('WATCH_SEATING',prefix,len(labels),dirty()-before)
def rail(m,x,y,X,Y,z,h=102):
    n=max(1,round(hypot(X-x,Y-y)/67))
    for j in range(n+1):
        a=x+(X-x)*j/n;b=y+(Y-y)*j/n
        m.box('PortTarOak',(a,b,z+h/2),(9,9,h))
        if not j%3:m.box('copper',(a,b,z+h-13),(13,13,6))
    for v in [32,h]:beam(m,'SaltOak',(x,y,z+v),(X,Y,z+v),10)
def flight(m,x,y,z,n,run,rise,width,sgn=1):
    for i in range(n):
        X=x+sgn*(i+.5)*run;Z=z+(i+1)*rise/n
        m.box('PortShipwood',(X,y,Z-11),(run+.4,width,22))
        m.box('copper',(X-sgn*(run/2-2),y,Z-.5),(4,width,1))
        if not i%3:m.box('Pitch',(X,y+width/2,Z+39),(9,9,108))
    for s in [-1,1]:beam(m,'PortTarOak',(x,y+s*(width/2-10),z-13),(x+sgn*run*n,y+s*(width/2-10),z+rise-13),19,26)
    beam(m,'SaltOak',(x,y+width*.5,z+105),(x+sgn*run*n,y+width*.5,z+rise+102),11)
def arch(m,x,y,z,r,stone,depth=39,n=14):
    for j in range(n):
        p=lambda i:(x+r*cos(i*pi/n),y,z+r*sin(i*pi/n))
        beam(m,'PortDun' if j==n//2 else stone,p(j),p(j+1),depth,27)
def pane_y(m,x,y,z,s,i,r=48,rich=False):
    a=Mesh(46)
    color=['PortGlow1','PortGlow0','Woad','PortGlow0','Woad','PortGlow1','PortGlow0'][i%7]
    h=123
    a.box('Pitch',(0,0,0),(12,r*2+16,h+21))
    a.box(color,(8,0,0),(7,r*2,h))
    for t in [-1,1]:
        a.box('PortTarOak',(14,t*(r+4),0),(17,10,h+9))
        a.box('Wine' if rich else 'PortLichen',(10,t*(r+22),-2),(9,27,h-5))
        for u0 in [-1,1]:a.box('iron',(17,t*(r+22),u0*40),(5,30,6))
    a.box('SaltOak',(17,0,0),(7,6,h))
    for H0 in [-19,31]:a.box('Pitch',(17,0,H0),(8,r*2,5))
    a.box('PortCobble',(12,0,-h/2-11),(41,2*r+54,15))
    a.box('PortTarOak',(11,0,h/2+8),(24,2*r+32,14))
    if rich:
        for j in range(7):
            p=lambda k:(10,r*cos(k*pi/7),63+r*.7*sin(k*pi/7))
            a.face(color,[(10,0,62),p(j),p(j+1)],(0,0,0))
            beam(a,'copper',p(j),p(j+1),8)
        for t in [-1,1]:beam(a,'Pitch',(16,0,62),(16,t*r*.65,89),5)
    merge(m,a,(x,y,z),90*s)
def pitched(m,x,y,w,d,h,rise,tile,angle=0,style='PortDun',over=42):
    a=Mesh(m.rng.randrange(500000))
    for s in (-1,1):
        a.face(style,[(s*w/2,-d/2,h-8),(s*w/2,d/2,h-8),(s*w/2,0,h+rise)],(0,0,h-50))
        a.face('PortTarOak',[(-w/2,s*d/2,h),(w/2,s*d/2,h),(w/2,0,h+rise),(-w/2,0,h+rise)],(0,0,h-500))
        for t in [-1,1]:beam(a,'PortTarOak',(s*w/2,t*d/2,h),(s*w/2,0,h+rise),21)
        beam(a,'PortTarOak',(s*w/2,0,h),(s*w/2,0,h+rise),23)
    courses(a,w,d,h,rise,over,tile,16)
    merge(m,a,(x,y,0),angle)
def chimney(m,x,y,h):
    m.box('HarbourBrick',(x,y,h-176),(80,86,524))
    for z in [h+22,h+68]:m.box('PortCobble',(x,y,z),(101,108,14))
    for s in [-1,1]:m.tube('Clay',(x+20*s,y,h+82),(x+20*s,y,h+154),16,21,10,'Pitch')
def innbody():
    m=Mesh(8007);r=Mesh(519)
    slots=[]
    m.box('PortDampStone',(0,0,-98),(3210,1595,216))
    m.box('PortShipwood',(0,0,10),(3136,1542,14))
    for s in [-1,1]:
        for i in range(2):
            h=17+372*i
            mat='PortDun' if i else 'PortCobble'
            m.box(mat,(s*1555,0,h+186),(43,1540,372))
            if s==1 and not i:
                for t in (-1,1):m.box(mat,(t*869,755,h+186),(1402,47,372))
                m.box(mat,(0,755,h+325),(341,47,94))
            else:m.box(mat,(0,s*755,h+186),(3130,47,372))
            for j in range(-5,6):
                x=j*276
                if j or i or s<0:pane_y(m,x,s*781,h+174,s,j+2*i+1,55)
                if i:
                    m.box('PortTarOak',(x+134,s*785,h+180),(21,26,366))
                    for t in [-1,1]:beam(m,'PortUmber',(x+134,s*785,h+176),(x+134+t*88,s*785,h+319),14)
            m.box('PortTarOak',(0,s*774,h+354),(3204,67,38))
            for j in [-2,-1,0,1,2]:
                wnd=Mesh(42);pane_y(wnd,j*286,0,h+167,1,i+j,45);merge(m,wnd,(s*1577,0,0),-s*90)
        for t in (-1,1):m.box('PortTarOak',(s*1566,t*764,388),(47,53,765))
        for j in range(8):m.box('PortDampStone',(s*1565,781,51+43*j),(63 if j%2 else 88,68,42))
    # Open gallery overlooking the taproom. Continuous stair and two walkable balconies.
    m.box('PortTarOak',(0,0,755),(3194,1591,28))
    m.box('SaltOak',(0,551,375),(3118,417,28))
    for s in [-1,1]:
        m.box('SaltOak',(1278*s,-174,375),(534,1042,28))
        rail(m,1015*s,-640,1015*s,350,389)
    m.box('SaltOak',(-875,-531,375),(283,416,28))
    m.box('SaltOak',(427,-531,375),(1175,416,28))
    rail(m,-1004,341,1004,341,389);rail(m,-151,-320,1004,-320,389)
    flight(m,-748,-516,17,21,28,372,222)
    for s in [-1,1]:
        for y in [-313,319]:
            m.box('PortTarOak',(s*1017,y,202),(35,35,371))
            for f in [-1,1]:beam(m,'PortTarOak',(s*1017,y,236),(s*1017+f*113,y,365),16)
        for y in [12,429]:
            x=677*s;table(m,x,y,17);slots.append((x,y,17))
        table(m,1281*s,25,389);slots.append((1281*s,25,389))
    # Kegs, service gap and back bar.
    for i in range(7):butt(m,80+156*i,-619,18,53)
    for j in range(3):
        m.box('PortTarOak',(584,-673,176+55*j),(1110,92,9))
        for i in range(14):
            x=119+i*69;z=181+j*55
            k=m.rng.choice(['Verdigris','Wine','PortLichen'])
            m.tube(k,(x,-644,z),(x,-644,z+24),9,7,8);m.tube(k,(x,-644,z+24),(x,-644,z+37),4,3,7)
    m.box('PortUmber',(544,-308,70),(998,83,106))
    shoe(m,'SaltOak',(544,-308,129),(1045,111,14),22)
    for j in range(11):m.box('copper',(84+92*j,-263,69),(5,7,94))
    for x in [136,571,934]:art.lantern(m,x,-301,136)
    for j in range(4):crate(m,-1407,-560+178*j,17,'PortShipwood')
    for s in [-1,1]:
        m.box('PortTarOak',(s*174,786,169),(39,81,336))
        art.lantern(m,s*206,846,203)
        m.box('PortCobble',(s*202,868,53),(53,89,101))
    # A projecting sign with a copper tankard.
    beam(r,'iron',(247,777,355),(247,1058,355),12)
    for y in [914,999]:beam(r,'iron',(247,y,355),(247,y,308),5)
    shoe(r,'PortTarOak',(247,956,269),(20,168,103),8)
    for s in (-1,1):
        r.box('gold',(247+s*11,951,267),(6,46,57))
        ring(r,'copper',(247+s*15,981,266),19,6,12,'x')
        r.box('PortDun',(247+s*15,951,296),(7,53,11))
    pitched(r,0,0,3210,1600,765,564,'PortFired')
    pitched(r,0,771,553,607,348,209,'PortSmoke',90)
    for x in [-1110,-483,482,1110]:
        r.box('PortUmber',(x,535,983),(303,304,189))
        pane_y(r,x,695,981,1,x//10,42)
        pitched(r,x,503,422,301,1076,164,'PortSmoke',90)
    for x in [-1293,1322]:chimney(r,x,-336,1195)
    return m,r,slots
def inn():
    boot();before=dirty()
    m,r,slots=innbody()
    k='L1_Warehouse_01';cap='W06_OldRoof_Warehouse_01'
    p,t=load('road_live')[k][:2];t-=90
    forge('CopperTankard',m);yield
    forge('TankardTiles',r);yield
    refurbish(before,{k:('CopperTankard',p,t),cap:('TankardTiles',p,t)})
    yield from patrons('Tankard',p,t,[(x,y,p[2]+z)for x,y,z in slots],before)
    lights({'W06_TankardWick%d'%j:(pt(x,y,p[2]+z,p,t),v,rad)for j,(x,y,z,v,rad) in enumerate([(0,922,281,44,602),(552,-174,185,69,850),(-580,102,246,61,890),(868,230,511,48,760),(-934,194,548,50,763)])},before)
    print('WATCH_INN',dirty()-before)

def pennon(m,x,y,h):
    m.tube('PortTarOak',(x,y,0),(x,y,h),11,7,10,'gold')
    m.tube('gold',(x,y,h),(x,y,h+38),11,1,7)
    beam(m,'SaltOak',(x-95,y,h-21),(x+95,y,h-21),10)
    for i in range(-4,4):
        def at(j,a):
            return (x+20*j,y+sin(j*1.6)*7+15*a,h-26-(248-abs(j)*11)*a)
        pts=[at(i,0),at(i+1,0),at(i+1,1),at(i,1)]
        for s in (-1,1):m.face('PortRedEarth' if i in [-4,3] else 'Wine',pts,(x,y+128*s,80))
    for j in range(4):beam(m,'gold',(x+44*cos(j*pi/2),y+18,h-107+52*sin(j*pi/2)),(x+44*cos((j+1)*pi/2),y+18,h-107+52*sin((j+1)*pi/2)),7)
def quarters(m,x,y,w,armory):
    a=Mesh(int(w)+53)
    a.box('PortShipwood',(0,0,-13),(w,997,54))
    a.box('PortCobble',(0,-481,211),(w,48,420))
    for s in (-1,1):
        a.box('PortDampStone',(s*(w/2-18),0,219),(36,952,429))
        a.box('PortDun',(s*(w/4+63),478,214),(w/2-126,36,426))
        a.box('PortTarOak',(s*128,482,177),(25,56,334))
        for j in (0,1):pane_y(a,s*(274+265*j),503,193,1,j,51)
        art.lantern(a,s*164,552,211)
        a.box('PortTarOak',(s*(w/2-14),489,221),(31,39,425))
        a.box('PortDampStone',(s*(w/4+66),485,52),(w/2-132,61,92))
    a.box('PortTarOak',(0,478,374),(w+22,52,101))
    a.box('Pitch',(0,0,430),(w+25,1010,31))
    for j in [-2,-1,0,1,2]:
        if not armory:bed(a,j*247,-272,16,'Wine' if j%2 else 'PortLichen')
        else:
            crate(a,j*257,-336,16,'PortUmber')
            butt(a,j*257+51,-115,16,46)
    for j in (-1,1):desk(a,j*(w*.5-183),150,14,armory)
    pitched(a,0,0,w,1000,437,427,'PortGalena' if armory else 'PortFired')
    chimney(a,-w*.31,-212,748)
    merge(m,a,(x,y,0))
def drillhall():
    m=Mesh(9382)
    quarters(m,-1995,-5190,1810,False)
    quarters(m,2120,-5170,1940,True)
    # Upper gallery and pitched watch roof on the existing tower.
    for s in [-1,1]:
        m.box('PortUmber',(0,-5220+s*876,1483),(1889,55,67))
        m.box('PortUmber',(s*884,-5220,1483),(54,1776,67))
        for j in range(-3,4):
            beam(m,'PortTarOak',(j*258,-5220+s*770,1174),(j*258,-5220+s*945,1474),38)
            m.box('PortCobble',(j*258,-5220+s*889,1675),(211,63,246))
            pane_y(m,j*258,-5220+s*926,1662,s,j,46)
        for j in range(5):m.box('PortTarOak',(s*887,-5880+j*331,1656),(51,53,312))
        m.box('PortUmber',(s*883,-5220,1811),(56,1849,59))
    for j in range(4):
        corners=[(-1020,-6220),(1020,-6220),(1020,-4220),(-1020,-4220)]
        a,b=corners[j-1];c,d=corners[j]
        m.face('PortSmoke',[(a,b,1812),(c,d,1812),(c*.32,-5220+(d+5220)*.32,2420),(a*.32,-5220+(b+5220)*.32,2420)],(0,-5220,1734))
        beam(m,'PortGreenCopper',(a,b,1815),(a*.32,-5220+(b+5220)*.32,2430),28)
    for s in [-1,1]:
        # Return walls, corner blocks and stair to watch gallery.
        for i in range(6):
            y=-6540+473*i
            m.box('Reef',(s*3110,y,213),(143,475,520))
            m.box('PortCobble',(s*3110,y,485),(188,476,62))
            for j in (-1,0,1):m.box('PortDampStone',(s*3110,y+j*159,570),(152,93,154))
        shoe(m,'PortDampStone',(s*3110,-3750,333),(648,637,766),117)
        shoe(m,'PortCobble',(s*3110,-3750,697),(698,701,71),121)
        for v in [-1,1]:
            for t in [-1,1]:m.box('PortTarOak',(s*3110+v*259,-3750+t*251,880),(33,33,322))
        for j in range(4):
            a=pi*.5*j
            m.face('PortGalena',[(s*3110+485*cos(a+pi/4),-3750+485*sin(a+pi/4),1014),(s*3110+485*cos(a-pi/4),-3750+485*sin(a-pi/4),1014),(s*3110,-3750,1374)],(s*3110,-3750,865))
        art.lantern(m,s*3110,-3488,746)
        pennon(m,s*959,-3946,590)
    return m
def drills():
    m=Mesh(982)
    # Trampled practice ring. Two openings towards the watch house and the gate.
    cx=68;cy=519
    for j in range(44):
        def p(j,r,z):
            a=j*pi/22
            return cx+r*cos(a),cy+r*sin(a),z
        m.face('PortUmber' if j%7 else 'PortShipwood',[(cx,cy,2),p(j,1071,2),p(j+1,1071,2)],(cx,cy,-60))
        if j%22 not in (9,10,11,12):
            beam(m,'PortDun',p(j,1064,4),p(j+1,1064,4),21,7)
            if j%2==0:
                x,y,z=p(j,1111,0)
                m.tube('SaltOak',(x,y,-3),(x,y,81),10,10,8)
                ring(m,'iron',(x,y,65),10,2)
                for t in [40,69]:
                    beam(m,'PortShipwood',p(j,1111,t),p(j+1,1101,t-6),6)
                    beam(m,'PortShipwood',p(j+1,1101,t-6),p(j+2,1111,t),6)
    # A row of straw butts and a timber backstop along the range.
    for j in range(6):
        x=-2320+j*372
        for s in [-1,1]:beam(m,'PortShipwood',(x+76*s,-2754,0),(x+27*s,-2807,251),13)
        beam(m,'PortTarOak',(x,-2934,0),(x,-2812,218),19)
        for i,(r,k) in enumerate([(112,'Ochre'),(93,'PortDun'),(73,'Wine'),(54,'PortDun'),(33,'Wine'),(13,'gold')]):
            m.tube(k,(x,-2802+i*3,165),(x,-2797+i*3,165),r,r,22,k)
        ring(m,'PortUmber',(x,-2794,165),111,7,22,'y')
    for j in range(12):
        m.box('SaltOak' if j%3 else 'PortShipwood',(-1410,-3020,17+29*j),(2372,49,28))
    for j in range(6):m.box('PortTarOak',(-2550+j*461,-2993,180),(33,41,390))
    for j in range(7):
        x=1512+(j%2)*636;y=-2578+j*558
        m.box('PortTarOak',(x,y,119),(28,31,242))
        for t in [-1,1]:
            beam(m,'SaltOak',(x+t*65,y,0),(x,y,77),15)
            beam(m,'PortShipwood',(x,y,161),(x+t*97,y-24,146+t*20),19)
        m.tube('Ochre',(x,y,81),(x,y,170),32,48,13)
        for z,r in [(93,36),(133,44),(157,48)]:ring(m,'PortUmber',(x,y,z),r,5)
        m.tube('PortDun',(x,y,182),(x,y,219),24,27,11)
        m.tube('iron',(x,y,208),(x,y,236),32,9,12,'copper')
        m.tube('Wine',(x,y-38,134),(x,y-54,134),33,34,11)
    for s in (-1,1):
        x=s*1798
        for j in range(3):
            y=944+j*319
            for sign in [-1,1]:
                beam(m,'PortTarOak',(x+sign*247,y,0),(x+sign*247,y,163),19)
                beam(m,'PortShipwood',(x-242,y,87+sign*38),(x+242,y,87+sign*38),16)
            for i in range(7):
                X=x-173+i*56
                beam(m,'SaltOak',(X,y-27,0),(X,y+22,241),7)
                m.tube('iron',(X,y+22,237),(X,y+27,284),12,1,6)
        for j in range(3):butt(m,s*(2076+112*j),2349,2,47)
        for y in [-3372,2594]:pennon(m,649*s,y,497)
        for y in [-3490,-1320,2295]:
            x=2490*s
            m.box('Reef',(x,y,47),(97,97,96))
            m.tube('iron',(x,y,80),(x,y,359),16,10,10)
            beam(m,'iron',(x-101,y,350),(x+101,y,350),14)
            for t in [-1,1]:art.lantern(m,x+t*87,y,269)
        for j in range(3):
            x=s*(530+197*j);y=3010
            crate(m,x,y,0,'PortShipwood')
    return m
def drill():
    boot();before=dirty()
    for name,f in [('WatchBarracks',drillhall),('TrainingField',drills)]:
        forge(name,f());yield
        yield from make([(name,name,pt(0,0,H),24,True)],before,name)
    l={}
    for s in [-1,1]:
        for j,(x,y,z,power,r) in enumerate([(2490,-3490,286,88,1030),(2490,-1320,286,106,1080),(2490,2295,286,116,1240),(397,3070,163,66,748),(396,5080,-617,75,893),(s*0+1981,-4566,232,72,920),(538,-4064,278,87,1026)]):
            l['W06_WatchLume%d_%d'%(s+1,j)]=(pt(s*x,y,H+z),power,r)
    lights(l,before)
    print('WATCH_DRILLS',dirty()-before)

Z=-4169.4
level=94
story=352
def runwall(m,x,X,y,z,s,mat,gaps=()):
    left=x
    def bar(a,b,h,H):
        if b>a:m.box(mat,((a+b)*.5,y,z+(h+H)*.5),(b-a,35,H-h))
    for a,b in gaps:
        bar(left,a,0,story);bar(a,b,266,story);left=b
        for t in (a,b):m.box('PortTarOak',(t,y,z+137),(24,49,274))
        m.box('PortUmber',((a+b)/2,y,z+263),(b-a+57,54,24))
    bar(left,X,0,story)
    m.box('PortCobble',((x+X)/2,y+s*7,z+story-21),(X-x+18,59,39))
    m.box('PortDun',((x+X)/2,y+s*16,z+story-46),(X-x+14,44,7))
def scarlet(m,x,y,h,s,j):
    pane_y(m,x,y,h,s,j,51,True)
    if j%4!=3:
        for t in (-1,1):
            m.box('Wine',(x+t*34,y+19*s,h+1),(23,3,121))
            m.box('copper',(x+t*36,y+22*s,h-20),(29,4,8))
def partition(m,x,y,z,width=590):
    m.box('PortPewter',(x,y,z+161),(19,width,322))
    for s in [-1,1]:m.box('PortUmber',(x,y+s*width/2,z+160),(27,27,321))
def room(m,x,y,z,i):
    bed(m,x-152,y-131,z,'Wine' if i%2 else 'PortLichen')
    m.box('PortUmber',(x+106,y-180,z+36),(98,87,72))
    m.box('PortDun',(x+106,y-180,z+74),(106,92,8))
    art.lantern(m,x+106,y-182,z+78)
    m.box('Wine' if i%2 else 'PortRedEarth',(x+37,y+37,z+1),(183,225,2))
    m.box('PortTarOak',(x+223,y+133,z+99),(92,122,198))
    for k in range(2):
        m.box('SaltOak',(x+174,y+104+k*61,z+104),(9,53,169))
        m.box('gold',(x+168,y+116+k*34,z+91),(4,7,9))
def longhouse():
    m=Mesh(6431);orn=Mesh(716)
    # Paved courtyard opens through a vaulted entrance. Front and rear stairs are kept off the quay.
    m.box('PortDampStone',(0,-131,-62),(7150,2748,280))
    m.box('Court',(0,-131,85),(7150,2748,18))
    for y0,s in [(1243,1),(-1505,-1)]:
        for j in range(5):
            z=level-(j+1)*16.8
            m.box('PortCobble',(0,y0+s*(j+.5)*38,z-42),(654+23*j,38,84))
            m.box('PortDun',(0,y0+s*(j+.89)*38,z-.4),(654+23*j,5,1.3))
    for j in range(4):
        z=level+story*j
        if j==0:
            m.box('PortShipwood',(0,-954,z-3),(7045,1000,7))
        else:
            for a,b in [(-3540,-1030),(-470,3540)]:
                m.box('PortShipwood',((a+b)/2,-950,z-14),(b-a,1020,28))
            for a,b in [(-1460,-1254),(-1006,-440)]:
                m.box('PortShipwood',(-750,(a+b)/2,z-14),(560,b-a,28))
            rail(m,-1027,-1006,-470,-1006,z)
            rail(m,-1027,-1254,-470,-1254,z)
            if j==3:rail(m,-1030,-1254,-1030,-1006,z)
        if j<3:flight(m,-1030,-1130,z,20,28,story,194)
        for s in [-1,1]:
            y=-1460 if s<0 else -443
            end=3540 if s<0 or j==3 else 2595
            gaps=[] if j else [(-164,164)]
            if j in [1,2] and s>0:gaps=[(-1530,-1370),(1370,1530)]
            runwall(m,-end,end,y,z,s,['PortDampStone','PortDun','PortPewter','PortUmber'][j],gaps)
            for i in range(-11,12):
                x=i*305
                if abs(x)+75>end or any(a-79<x<b+79 for a,b in gaps):continue
                scarlet(orn,x,y+s*19,z+155,s,3*j+i+s)
            for i in range(-5,6):
                x=610*i+148
                if abs(x)+46>end or any(a-73<x<b+73 for a,b in gaps):continue
                orn.box('PortDampStone',(x,y+s*23,z+156),(31,31,309))
            m.box('PortCobble' if not j else 'PortPewter',(s*3523,-955,z+173),(38,1009,354))
        for sign in (-1,1):
            if j>0:
                for t in [1,2,3]:
                    x=sign*(1190+t*622)
                    partition(m,x-sign*311,-1161,z,576)
                    room(m,x,-1168,z,t+j)
                    m.box('PortLimewash',(x+sign*116,-873,z+166),(381,22,332))
                    m.box('PortTarOak',(x-sign*194,-874,z+288),(235,33,66))
            else:
                for x in (1670,2530,3125):library(m,x*sign,-1282,z)
                for x in [920,1670,2530,3125]:
                    m.box('PortTarOak',(sign*x,-869,z+169),(34,31,341))
                    for f in [-1,1]:beam(m,'PortUmber',(sign*x,-869,z+231),(sign*x+f*113,-869,z+318),16)
        m.box('Wine',(0,-697,z+1),(4934,226,2))
    m.box('Pitch',(0,-950,level+4*story-4),(7124,1078,28))
    # Reception and ledgers are offset from the line of sight through the portal.
    m.box('PortTarOak',(1154,-1110,148),(937,110,108))
    shoe(m,'PortShipwood',(1154,-1110,207),(968,131,12),11)
    for x in (777,1496):art.lantern(m,x,-1110,214)
    for s in [-1,1]:
        for j in [1,2]:
            z=level+story*j
            m.box('PortShipwood',(s*1450,-350,z-9),(518,196,18))
            rail(m,1191*s,-255,1709*s,-255,z)
            for d in [-1,1]:
                x=1450*s+259*d
                rail(m,x,-440,x,-255,z)
                beam(m,'iron',(x,-455,z-147),(x,-260,z-7),16)
    return m,orn

def galleries():
    m=Mesh(7158);orn=Mesh(2782);slots=[]
    for s in [-1,1]:
        for j in range(3):
            z=level+j*story
            wall=['PortDampStone','PortDun','PortPewter'][j]
            xmid=1922*s
            m.box('PortShipwood',(xmid,751,z-14),(3236,870,28 if j else 29))
            m.box('SaltOak',(s*3064,-65,z-14),(952,770,28))
            for y,side in [(1170,1),(331,-1)]:
                A,D=(304,3540) if side>0 else (304,2595)
                gaps=[] if side==1 or j else [(s*1391-114,s*1391+114)]
                runwall(m,*sorted([s*A,s*D]),y,z,side,wall,gaps)
                for i in range(10):
                    x=s*(477+i*315)
                    if abs(x)>D-59 or any(a-91<x<b+91 for a,b in gaps):continue
                    if j:scarlet(orn,x,y+side*19,z+156,side,i+3*j+s)
                    else:
                        orn.box('Pitch',(x,y+side*22,z+144),(94,14,123))
                        orn.box('PortGlow0' if i%3 else 'Woad',(x,y+side*32,z+144),(69,7,100))
                        for v in [-23,0,23]:orn.box('PortTarOak',(x+v,y+side*41,z+145),(6,11,101))
                        orn.box('PortCobble',(x,y+side*32,z+78),(121,39,19))
                        orn.box('Marl',(x,y+side*32,z+210),(116,37,22))
                for i in range(6):
                    x=s*(314+i*630)
                    if abs(x)>D+35:continue
                    for k in range(5):orn.box('PortCobble',(x,y+side*28,z+34+k*64),(54 if k%2 else 72,45,62))
            m.box(wall,(s*3521,367,z+170),(38,1628,355))
            m.box(wall,(s*2608,-45,z+173),(31,780,350))
            for i in [-1,0,1,2]:
                tmp=Mesh(123);scarlet(tmp,0,0,z+149,1,i+5*j)
                merge(orn,tmp,(s*3545,i*356+148,0),-s*90)
            if j:m.box(wall,(s*317,743,z+175),(35,841,350))
            else:
                for y in [425,1063]:m.box('PortCobble',(s*317,y,z+174),(35,194,350))
                m.box('PortUmber',(s*317,744,z+306),(41,454,91))
            if j==0:
                for X in [745,1718,2452,3159]:
                    table(m,s*X,814,z);slots.append((s*X,814,z))
                for x in [720,2008,2880]:art.lantern(orn,s*x,1208,z+204)
            else:
                for i in range(4):
                    x=s*(722+i*640)
                    partition(m,x+s*317,875,z,550)
                    m.box('PortDun',(x+s*114,610,z+160),(393,18,320))
                    m.box('PortUmber',(x-s*202,610,z+285),(243,21,72))
                    rm=Mesh(53);room(rm,0,0,0,3*i+j)
                    merge(m,rm,(x,865,z),180)
        m.box('Pitch',(s*1922,751,level+3*story),(3266,919,16))
        m.box('Pitch',(s*3071,-78,level+3*story),(974,817,16))
    # Tall arch facing the harbour, with a clear 5 m passage through the building.
    for s in [-1,1]:
        for y in (364,1164):
            m.box('PortDampStone',(s*310,y,level+246),(112,131,492))
            m.box('PortDun',(s*310,y,level+310),(146,151,31))
            art.lantern(m,s*352,y+92,level+195)
            for x1 in [260,344]:m.tube('PortTarOak',(s*x1,y+76,level),(s*x1,y+76,level+682),13,12,10)
        m.box('PortUmber',(s*275,763,level+500),(96,817,394))
    for y in (334,1204):
        arch(orn,0,y,level+301,262,'PortCobble',82)
        m.box('PortTarOak',(0,y,level+690),(630,79,261))
        for j in range(-2,3):orn.box('PortUmber',(j*114,y+29,level+690),(33,74,201))
    m.box('PortTarOak',(0,754,level+583),(618,910,40))
    m.box('Wine',(0,70,level+2),(323,2263,3))
    return m,orn,slots

def roofline():
    m=Mesh(7735)
    pitched(m,0,-949,7154,1074,level+story*4,481,'PortSmoke',style='PortPewter')
    for s in [-1,1]:
        pitched(m,s*1767,754,2876,910,level+3*story,394,'PortGalena',style='PortUmber')
        pitched(m,s*3084,116,2272,1004,level+3*story+36,503,'PortCinder',90,'PortUmber')
        for side in (-1,1):
            beam(m,'SaltOak',(s*3084,1264,1189),(s*3084+side*254,1264,1441),21)
            beam(m,'PortGreenCopper',(s*3084+side*473,1270,1207),(s*3084,1270,1695),20)
        ring(m,'copper',(s*3084,1277,1378),81,11,20,'y')
        m.tube('PortGlow0',(s*3084,1262,1378),(s*3084,1272,1378),71,71,20)
        for t in range(6):
            a=t*pi/3
            beam(m,'Pitch',(s*3084,1287,1378),(s*3084+78*cos(a),1287,1378+78*sin(a)),7)
        for x in (3475,2601,419,1580):
            m.tube('PortGreenCopper',(x*s,1232,25),(x*s,1232,1164),10,10,9)
            for z in range(79,1164,155):ring(m,'copper',(x*s,1232,z),12,2.4,9)
        for x in (1127,2311):chimney(m,x*s,-1176,1944)
        chimney(m,2066*s,508,1499)
    # A two-stage projecting gable with a hammered brass rose.
    for z,span,ht,d in [(891,774,329,1090),(524,549,203,287)]:
        pitched(m,0,1312-d/2,d,span,z,ht,'PortCinder',90,'PortUmber')
        for s in [-1,1]:
            beam(m,'copper',(0,1362,z+ht+18),(s*(span/2+44),1362,z-22),13)
            m.tube('gold',(s*span/2,1353,z-28),(s*span/2,1353,z+91),6,1,7)
    m.tube('Wine',(0,1325,1021),(0,1350,1021),107,106,32)
    ring(m,'gold',(0,1360,1021),104,8,32,'y')
    for j in range(8):
        t=pi*j/4
        ring(m,'copper',(55*cos(t),1367,1021+55*sin(t)),25,6,12,'y')
    m.tube('PortGlow1',(0,1357,1021),(0,1378,1021),26,29,12)
    return m
def salon():
    boot();before=dirty()
    m,d=longhouse()
    forge('RoseResidence',m);yield
    forge('RoseCasements',d);yield
    m,d,slots=galleries()
    forge('RoseGalleries',m);yield
    forge('RoseLoggia',d);yield
    forge('RoseGables',roofline());yield
    p=pt(0,0,Z,B,58)
    # Retain both source packages. The two shells share one court, roof and portals.
    edits={'L1_Tavern_01':('RoseResidence',p,58),'L1_Tavern_02':('RoseGalleries',p,58),
           'W06_OldRoof_Tavern_01':('RoseCasements',p,58),'W06_OldRoof_Tavern_02':('RoseLoggia',p,58)}
    fixture={'W06_Fixture36':pt(2040,-40,Z+level,B,58),'W06_StreetLife110':pt(-2089,0,Z+level,B,58)}
    cur=current(set(fixture))
    check(cur,set(fixture),before)
    for k,target in fixture.items():
        assert min(math.dist(pos(cur[k]),q)for q in (target,load('watchlots')[k][0]))<.23,k
    refurbish(before,edits)
    batch=[]
    for k,target in fixture.items():
        a=cur[k]
        if math.dist(pos(a),target)>.2:move(a,target,58 if k.endswith('36') else 57);batch.append(a)
    commit(batch,before)
    yield from make([('RoseHouseRoof','RoseGables',p,58,False)],before,'gables')
    yield from patrons('RoseHouse',B,58,[(x,y,Z+z) for x,y,z in slots],before)
    points={}
    for s in [-1,1]:
        for j,(x,y,z,power,r) in enumerate([(343,1350,333,91,633),(286,228,314,63,614),(1996,747,327,76,860),
          (746,813,320,43,605),(3048,806,310,47,707),(1650,-811,316,52,804),
          (724,1289,354,25,507),(2839,1325,359,27,575),(2780,26,755,19,582)]):
            points['W06_RoseWick%d_%d'%(1+s,j)]=(pt(s*x,y,Z+z,B,58),power,r)
    for j in range(4):points['W06_RoseStair%d'%j]=(pt(-687,-942,Z+level+story*j+215,B,58),52,763)
    lights(points,before)
    print('WATCH_SALON',dirty()-before)

def show(settle=False):
    before=dirty()
    rt=u.RenderingLibrary.create_render_target2d(world,1617,739,u.TextureRenderTargetFormat.RTF_RGBA8)
    eye,angles=load('watchcam')
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*eye),transient=True)
    try:
        cap=cam.capture_component2d
        for key,v in dict(texture_target=rt,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True).items():cap.set_editor_property(key,v)
        def bp(x,y,z):return pt(x,y,Z+z,B,58)
        def kp(x,y,z):return pt(x,y,H+z)
        p,t=load('road_live')['L1_Warehouse_01'][:2]
        def ip(x,y,z):return pt(x,y,p[2]+z,p,t-90)
        def clay(x,y,z):return [-496877+x*100,995104+y*100,-3906+z*100]
        plans={
            'PineBeds':(clay(-22,-376,4),clay(-29,-379,.95),78,2.52),
            'BriarBeds':(clay(214,-319,10),clay(206,-330,1),74,2.39),
            'NorthGrove':(clay(287,-244,13),clay(298,-257,1),81,2.48),
            'GateClay':(clay(-38,-363,18),clay(-38,-386,0),75,2.52),
            'WallGarden':(clay(296,-247,2.5),clay(300,-252,.86),76,2.35),
            'PortAfter':(eye,None,90,2.38),
            'Garrison':(kp(827,8629,5643),kp(40,-1413,312),72,2.35),
            'QuayHouse':(bp(-950,8060,3020),bp(0,-201,689),66,2.37),
            'RedGate':(bp(373,2660,364),bp(-45,822,558),86,2.15),
            'TapRoom':(ip(-151,688,190),ip(348,-361,221),89,2.15),
            'TankardBar':(ip(-155,119,174),ip(599,-413,165),82,2.28),
            'RoseHall':(bp(-475,668,level+186),bp(-2332,813,level+153),78,2.22),
            'OldInn':(ip(738,3303,1384),ip(-101,0,412),72,2.34),
            'EastSteps':(kp(8974,1954,2766),kp(4752,441,-199),82,2.32),
            'DrillRing':(kp(295,2719,477),kp(0,-2984,566),79,2.35)}
        for name,(eye,target,fov,bias) in plans.items():
            if settle and name not in ('GateClay','EastSteps','PineBeds'):continue
            pp=cap.get_editor_property('post_process_settings')
            pp.set_editor_property('override_auto_exposure_bias',True)
            pp.set_editor_property('auto_exposure_bias',bias)
            cap.set_editor_property('post_process_settings',pp)
            cap.set_editor_property('post_process_blend_weight',1.)
            cap.set_editor_property('fov_angle',fov)
            if target:
                d=u.Vector(*target)-u.Vector(*eye)
                rot=u.Rotator(pitch=degrees(atan2(d.z,hypot(d.x,d.y))),yaw=degrees(atan2(d.y,d.x)))
            else:rot=u.Rotator(pitch=angles[0],yaw=angles[1])
            cam.set_actor_location_and_rotation(u.Vector(*eye),rot,False,True)
            for _ in range(82 if settle else 15):
                cap.capture_scene()
                yield
            u.RenderingLibrary.export_render_target(world,rt,str(src),'W06'+name+'.png')
            print('WATCH_FRAME',name)
            yield
    finally:
        actors.destroy_actor(cam)
        print('WATCH_PHOTO',dirty()-before)

def probe(w,name,sector=None):
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False]
    errors=[];paths={}
    def obj(h):
        c=next((v for v in h.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
        return c.get_owner().get_actor_label() if c else '-'
    def walk(k,pts):
        upper=k.startswith(('garrison','yard','guarddoor','tower','L1_Cabin_'))
        if sector is not None and sector!=upper:return
        paths[k]=len(pts)
        prev=None
        for i,p in enumerate(pts):
            q=u.Vector(*p)
            hit=u.SystemLibrary.line_trace_single(w,q+u.Vector(0,0,66),q-u.Vector(0,0,111),*args)
            if isinstance(hit,tuple):hit=hit[1]
            if not hit:errors.append((k,i,'gap'));prev=None;continue
            z=hit.to_tuple()[4].z
            if abs(z-p[2])>30:errors.append((k,i,obj(hit),'ground',round(z-p[2])))
            if prev:
                if abs(prev.z-z)>32:errors.append((k,i,obj(hit),'step',round(z-prev.z)))
                h=max(z,prev.z)+111
                sweep=u.SystemLibrary.capsule_trace_single(w,u.Vector(prev.x,prev.y,h),u.Vector(q.x,q.y,h),35,86,*args)
                if isinstance(sweep,tuple):sweep=sweep[1]
                if sweep:errors.append((k,i,obj(sweep),'blocked'))
            prev=u.Vector(q.x,q.y,z)
    walk('portal',[pt(0,y,Z+(max(0,level-max(0,y-1243,-1505-y)*.44)),B,58) for y in range(1580,-1788,-21)])
    for j in range(3):
        walk('rose'+str(j),[pt(x,-1130,Z+level+j*story+max(0,min(1,(x+1030)/560))*story,B,58)for x in range(-1130,-344,14)])
    for side in (-1,1):
        for j in range(3):
            walk('passage'+str(j)+'_'+str(side),[pt(side*3107,y,Z+level+story*j,B,58)for y in range(-621,452,23)])
    p,t=load('road_live')['L1_Warehouse_01'][:2]
    walk('taproom',[pt(0,y,p[2]+17,p,t-90)for y in range(1060,-175,-22)])
    walk('gallery',[pt(x,-516,p[2]+17+max(0,min(1,(x+754)/588))*372,p,t-90)for x in range(-837,-66,15)])
    points=[pt(0,3156,H)]
    v=3210
    for j in range(63):
        width=152 if j in (14,30,46)else 36
        points.append(pt(0,v+width/2,H-(j+1)*16.7));v+=width
    points.extend(pt(0,y,H-1052) for y in [v+11,v+49,v+101])
    walk('garrison',points)
    walk('yard',[pt(0,y,H)for y in range(3150,-3770,-42)])
    walk('guarddoor',[pt(0,y,H+15) for y in range(-3980,-5510,-26)])
    for j in range(4):
        walk('tower'+str(j),[pt(x,-5821,H+15+356*j+max(0,min(1,(x+280)/560))*356) for x in range(-390,408,13)])
    for num,length,drop in [('30',31,515),('14',34,576),('12',7,109)]:
        k='L1_Cabin_'+num;p,t=load('watchlots')[k][:2]
        rise={'30':153,'14':170,'12':126}[num]
        steps=round(rise/17)
        walk(k+'_door',[pt(x,0,p[2]+14+rise*(1-min(1,max(0,(x-384)/((steps-1)*29)))),p,t) for x in range(120,675,16)])
        walk(k,[pt(x,0,p[2]+6,p,t)for x in range(671,838,31)]+[pt(853+31*j,0,p[2]-drop*min(1,(j+1)/length),p,t)for j in range(length+3)])
    dump('watchcheck_'+name,dict(counts=paths,hits=errors))
    print('WATCH_CHECK',name,sum(paths.values()),len(errors),errors[:2])
class Tour(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame==7:
                hero=u.GameplayStatics.get_player_pawn(w,0)
                if hero:hero.set_actor_location(u.Vector(*pt(0,1643,Z+162,B,58)),False,True)
            if self.frame==92:
                import w06_soil
                w06_soil.survey('soil_finalport',w)
                probe(w,'waterfront',False)
                for cls in [u.HoeBench,u.HoeResourceNode,u.HoeTavernCounter,u.HoeContractBoard]:
                    fixtures=[a for a in u.GameplayStatics.get_all_actors_of_class(w,cls)
                        if a.get_actor_label().startswith(('W06_Tankard','W06_RoseHouse','L1_Warehouse_01_','L1_Tavern_01_','L1_Tavern_02_'))]
                    print('WATCH_LIVE',cls.__name__,len(fixtures))
                hero=u.GameplayStatics.get_player_pawn(w,0)
                hero.set_actor_location(u.Vector(*pt(0,-3280,H+148)),False,True)
            if self.frame<184:return
            import w06_soil
            w06_soil.survey('soil_finalfort',w)
            print('WATCH_PAWN',pos(u.GameplayStatics.get_player_pawn(w,0)))
            for a in u.GameplayStatics.get_all_actors_of_class(w,u.StaticMeshActor):
                if a.get_actor_label()=='L1_Keep_01':
                    print('WATCH_KEEP',pos(a),a.static_mesh_component.static_mesh.get_name(),a.static_mesh_component.get_collision_profile_name())
            probe(w,'garrison',True)
            first=load('watchcheck_waterfront')
            second=load('watchcheck_garrison')
            dump('watchcheck_pie',dict(counts={**first['counts'],**second['counts']},hits=first['hits']+second['hits']))
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()
def verify():
    probe(world,'edit')
    yield

def keepbody():
    m=Mesh(962)
    m.box('PortDampStone',(0,0,-122),(1632,1632,274))
    for j in range(5):
        h=15+j*356
        mat=['PortDampStone','PortCobble','PortPewter','PortDun','PortTarOak'][j]
        if j:
            m.box('PortShipwood',(0,164,h-12),(1560,1232,24))
            for s in (-1,1):m.box('PortShipwood',(s*530,-616,h-12),(500,328,24))
            rail(m,-279,-451,279,-451,h)
            if j==4:rail(m,-279,-725,-279,-451,h)
        if j<4:flight(m,-280,-601,h,20,28,356,195)
        for s in [-1,1]:
            runwall(m,-781,781,s*761,h,s,mat,[(-131,131)] if j==0 and s==1 else [])
            m.box(mat,(s*763,0,h+177),(40,1491,357))
            for v in [-1,1]:
                for z in range(46,356,91):
                    m.box('PortCobble' if j<3 else 'PortUmber',(s*764,v*774,h+z),(123 if z%2 else 86,96,88))
                if j<4:
                    pane_y(m,s*479,v*789,h+164,v,s+j,47)
                    wnd=Mesh(341);pane_y(wnd,v*391,0,h+159,1,j,45)
                    merge(m,wnd,(s*789,0,0),-s*90)
            m.box('PortDampStone',(s*787,0,h+333),(58,1604,39))
        if j==0:
            desk(m,-502,2,h,True);library(m,643,-172,h)
            for s in [-1,1]:
                m.box('PortDun',(s*154,797,174),(45,60,318))
                art.lantern(m,s*186,861,217)
        if j in (1,2):
            for x in (-518,526):bed(m,x,458,h,'Wine')
            library(m,641,-90,h)
        if j>=3:desk(m,460,403,h,True)
    arch(m,0,808,267,141,'Marl',41)
    for s in [-1,1]:
        for i in range(3):m.box('Wine',(s*287+i*38-39,794+6*i,896),(41,13,461-33*abs(i-1)))
        m.box('gold',(s*287,809,1131),(163,22,17))
        for j in range(4):
            beam(m,'gold',(s*287+45*cos(j*pi/2),823,928+87*sin(j*pi/2)),(s*287+45*cos((j+1)*pi/2),823,928+87*sin((j+1)*pi/2)),9)
    m.box('PortTarOak',(0,0,1802),(1740,1740,52))
    for j in range(4):
        for i in range(12):
            def slope(a,b):
                w=1001-697*b
                x,y=turn((w*a,w),90*j)
                return (x,y,1819+616*b)
            a=i/12;b=(i+1)/12
            m.face('PortGalena' if i%4 else 'PortSmoke',[slope(-1,a),slope(1,a),slope(1,b),slope(-1,b)],(0,0,1734))
            beam(m,'PortGreenCopper',slope(-1,a),slope(1,a),12)
    m.tube('PortUmber',(0,0,2382),(0,0,2643),422,415,8)
    for j in range(8):
        x=392*cos(j*pi/4);y=392*sin(j*pi/4)
        m.box('PortGlow0',(x,y,2528),(39,101,136),j*45)
    m.tube('PortGreenCopper',(0,0,2643),(0,0,3110),531,9,8)
    m.tube('gold',(0,0,3090),(0,0,3250),17,6,9)
    return m

def apron():
    m=Mesh(2067)
    outer={}
    for triangle in load('watchrevet'):
        t=[(*turn((x,y),-24),z-H+10) for x,y,z in triangle]
        m.face('Roadstone',t,(t[0][0],t[0][1],t[0][2]-97))
        for i in range(3):
            edge=tuple(sorted((t[i-1],t[i])))
            if edge in outer:del outer[edge]
            else:outer[edge]=t[(i+1)%3]
    for (a,b),c in outer.items():
        m.face('PortCobble',[a,b,(*b[:2],b[2]-42),(*a[:2],a[2]-42)],c)
    # Stone footing and flank piers merge the square into the existing rise.
    for s in [-1,1]:
        for j in range(10):
            x=s*(585+j*246)
            z=height('harbour',*((v-b)/100 for v,b in zip(pt(x,3350,0),(-496877,995104))))-H
            m.box('Reef',(x,3335,z-131),(109,270,268))
            for i in range(4):
                m.box('PortCobble',(x,3252+26*i,z*(.26*i+.16)),(91+i*11,128+38*i,-z*.29))
            m.box('PortDun',(x,3274,-66),(121,181,31))
    return m
def stile(num):
    m=Mesh(int(num)+987)
    length,drop={'30':(31,515),'14':(34,576),'12':(7,109)}[num]
    for s in [-1,1]:
        for j in range(7):
            x=22+122*j
            m.box('PortCobble',(x,s*368,-317),(119,49,609))
            beam(m,'Reef',(x,s*370,-21),(x,s*450,-548),54,61)
            m.box('PortDun',(x,s*408,-315),(66,109,20))
        for i in range(length):
            x=853+i*31
            z=-(i+1)*drop/length
            m.box('PortDampStone',(x,s*138,z-290),(31.4,32,630))
            m.box('PortCobble',(x,s*137,z+32),(32,47,19))
            if i%7==0:m.box('Reef',(x,s*164,z-312),(67,59,618))
        art.lantern(m,808,s*306,84)
    return m

def refine():
    boot();before=dirty()
    m,r,slots=innbody()
    m.box('Marl',(-163,-530,379),(38,314,20))
    for x in (-801,901):
        m.box('PortCobble',(x,859,-46),(1455,191,107))
    for x in [-1224,-593,590,1214]:
        m.box('PortTarOak',(x,765,375),(29,102,731))
        art.lantern(m,x,842,211)
        for j in [-1,1]:
            beam(m,'PortUmber',(x,807,446),(x+j*135,807,694),15)
    for x in (-588,639):
        beam(m,'iron',(x,0,755),(x,0,463),7)
        ring(m,'PortTarOak',(x,0,451),126,9,23)
        for j in range(6):
            a=pi*j/3
            if j%2==0:beam(m,'iron',(x,0,606),(x+126*cos(a),126*sin(a),458),4)
            m.tube('PortDun',(x+124*cos(a),124*sin(a),451),(x+124*cos(a),124*sin(a),480),6,5,7,'PortGlow1')
    forge('CopperTankardHall',m);yield
    forge('SaltWatch',keepbody());yield
    forge('QuarryBank',apron());yield
    rows=[('QuarryBank','QuarryBank',pt(0,0,H),24,False)]
    for num in ['30','14','12']:
        name='StoneLanding'+num
        p,t=load('watchlots')['L1_Cabin_'+num][:2]
        forge(name,stile(num));rows.append((name,name,p,t,False))
        yield
    cur=current({'L1_Keep_01','L1_Warehouse_01'});check(cur,{'L1_Keep_01','L1_Warehouse_01'},before)
    items=[]
    for k,n,old,t in [('L1_Keep_01','SaltWatch','SM_West_Keep',24),('L1_Warehouse_01','CopperTankardHall','SM_W06_CopperTankard',38.0073394775391)]:
        a=cur[k]
        assert a.static_mesh_component.static_mesh.get_name() in (old,'SM_W06_'+n)
        swap(a,n,items)
        if a in items:move(a,pos(a),t)
    commit(items,before)
    yield from make(rows,before,'earthworks')
    p,t=load('road_live')['L1_Warehouse_01'][:2]
    lamps={'W06_TankardFire'+str(s):(pt(s*610,0,p[2]+419,p,t-90),85,925)for s in (-1,1)}
    lamps.update({'W06_SaltWatchGlow'+str(j):(pt(0,-5103,H+211+j*356),51,923)for j in range(5)})
    lights(lamps,before)
    print('WATCH_FINISHED',dirty()-before)

def measure():
    a=current({'W06_QuarryBank'})['W06_QuarryBank']
    pts=[]
    for tri in load('watchrevet'):
        x,y,z=[sum(seq)/3 for seq in zip(*tri)]
        P=a.get_actor_transform().transform_location(u.Vector(x,y,z-H))
        hit=u.SystemLibrary.line_trace_single(world,P+u.Vector(0,0,350),P-u.Vector(0,0,700),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
        if isinstance(hit,tuple):hit=hit[1]
        if hit:
            obj=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
            if obj:
                pts.append([local(xyz(P),K,24),P.z,hit.to_tuple()[4].z-P.z,obj.get_owner().get_actor_label()])
    dump('watchslope',pts)
    print('WATCH_SLOPE',pos(a),a.get_actor_rotation().yaw,len(pts),a.static_mesh_component.is_visible())


def patch():
    boot()
    before=dirty()
    forge('SaltRevetment',apron())
    names={'W06_QuarryBank'}
    cur=current(names)
    check(cur,names,before)
    a=cur['W06_QuarryBank']
    pending=[]
    swap(a,'SaltRevetment',pending)
    if abs(a.get_actor_rotation().yaw-24)>.01:
        move(a,pt(0,0,H),24)
        if a not in pending:pending.append(a)
    commit(pending,before)
    rows=[]
    for num,rise in [('30',153),('14',170),('12',126)]:
        k='L1_Cabin_'+num
        p,t=load('watchlots')[k][:2]
        end=384+(round(rise/17)-1)*29
        m=Mesh(945+int(num))
        m.box('PortCobble',(end+24,0,5),(48,194,21))
        m.box('PortDun',(end+44,0,15.5),(7,194,1))
        name='DoorSill'+num
        forge(name,m)
        rows.append((name,name,p,t,True))
        yield
    yield from make(rows,before,'stairlips')


def legacy():
    raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
    ds=raw[1] if isinstance(raw,tuple) else raw
    names={str(d.get_editor_property('label')) for d in ds}
    names={k for k in names if k.startswith(('L1_Tavern_01_','L1_Tavern_02_','L1_Warehouse_01_','L1_Keep_01_'))}
    cur=current(names)
    data={k:[pos(a),a.get_actor_rotation().yaw,a.get_class().get_name(),a.static_mesh_component.static_mesh.get_name() if isinstance(a,u.StaticMeshActor)and a.static_mesh_component.static_mesh else ''] for k,a in cur.items() if k in names}
    dump('watchlegacy',data)
    print('WATCH_LEGACY',len(data))
    return data


def casement(m,x,y,h,s,curtains=False):
    m.box('PortTarOak',(x,y,h),(108,17,161))
    m.box('PortGlow0' if curtains else 'PortGlow1',(x,y+s*10,h),(85,6,137))
    for k in (-1,0,1):
        m.box('Pitch',(x+k*40,y+14*s,h),(5,8,147))
        m.box('PortUmber',(x,y+17*s,h+k*55),(97,6,6))
    m.box('SaltOak',(x,y+9*s,h-81),(139,32,12))
    if curtains:
        m.tube('copper',(x-89,y+s*18,h+91),(x+89,y+s*18,h+91),4,4,8)
        for t in [-1,1]:
            for j in range(4):
                X=x+t*(45+j*9)
                beam(m,'Wine',(X,y+s*(19+5*(j%2)),h+89),(X+11*t,y+s*21,h-16),12,11)
                beam(m,'Wine',(X+11*t,y+s*21,h-16),(X,y+s*(23+4*(j%2)),h-105),13,10)
            m.box('gold',(x+t*69,y+s*24,h-12),(45,17,8))

def linings():
    m=Mesh(8762)
    for s in (-1,1):
        for j in range(2):
            z=17+j*372
            m.box('PortTarOak',(s*1529,0,z+49),(16,1451,96))
            m.box('SaltOak',(s*1521,0,z+99),(24,1457,9))
            for i in range(-5,6):
                if s<0 and not j or (not i and not j):continue
                casement(m,i*276,s*729,z+174,-s)
        for i in [-2,-1,0,1,2]:
            tmp=Mesh(4)
            for z in [184,556]:casement(tmp,0,0,z,1)
            merge(m,tmp,(s*1529,i*286,0),s*90)
    for x in (-1021,1017):
        beam(m,'PortUmber',(x,-712,715),(x,712,715),34,57)
        for t in (-1,1):beam(m,'PortTarOak',(x,t*697,503),(x,t*498,695),19)
    for s in (-1,1):
        for x in [320,843]:
            m.tube('PortGreenCopper',(x+s*29,-294,137),(x+s*29,-294,154),7,8,9)
            ring(m,'copper',(x+s*29,-294,154),8,1.3,9)
    yield 'TankardLining',m
    for s in (-1,1):
        m=Mesh(9301+s)
        for j in range(3):
            z=level+j*story
            for i in range(10):
                casement(m,s*(477+i*315),1151,z+151,-1,True)
            m.box('PortTarOak',(s*1920,1146,z+32),(3161,15,62))
            m.box('gold',(s*1920,1137,z+65),(3161,7,5))
        for j in range(4):
            z=level+story*j
            for i in range(1,12):
                if not (s<0 and i in (2,3)):casement(m,s*i*305,-1440,z+155,1,True)
        for j in range(5):
            x=s*(600+j*592)
            m.box('PortTarOak',(x,751,level+317),(22,803,36))
            for y in [380,1121]:beam(m,'PortUmber',(x,y,level+234),(x,751+(y-751)*.71,level+315),17)
        yield ('RoseLiningWest' if s<0 else 'RoseLiningEast'),m
    # Bespoke visible query surfaces for the existing inn, reception and contracts.
    for name in ['TankardService','RoseService','QuayNotices']:
        m=Mesh(2571)
        if name=='QuayNotices':
            m.box('PortTarOak',(0,0,0),(216,16,151))
            for s in (-1,1):
                m.box('SaltOak',(s*104,7,0),(14,22,171))
                m.box('SaltOak',(0,7,s*76),(216,21,13))
            for i in range(4):
                for j in range(2):
                    x=-71+47*i;z=-29+59*j
                    m.box('PortLimewash' if (i+j)%3 else 'PortDun',(x,11,z),(38,5,50))
                    m.tube('copper',(x,11,z+19),(x,19,z+19),3,3,7)
                    for n in range(4):m.box('PortUmber',(x-2,14,z+9-6*n),(24-n*2,2,1.5))
                    m.box('Wine',(x+7,15,z-16),(7,3,6))
        else:
            m.box('PortUmber',(0,0,0),(184,19,92))
            for s in (-1,1):
                m.box('copper',(0,13,s*41),(198,9,6))
                m.box('SaltOak',(s*91,9,0),(12,18,89))
                m.box('gold',(s*55,12,0),(7,5,58))
            ring(m,'copper',(0,14,0),32,4,18,'y')
            if name=='TankardService':
                m.box('gold',(-4,15,0),(21,6,33))
                ring(m,'gold',(10,17,1),9,3,10,'y')
            else:
                for i in range(6):ring(m,'gold',(12*cos(i*pi/3),16,12*sin(i*pi/3)),8,2,9,'y')
        yield name,m


def adapt():
    boot()
    before=dirty()
    data=load('watchlegacy')
    names=set(data)
    cur=current(names)
    check(cur,names,before)
    p,t=load('road_live')['L1_Warehouse_01'][:2]; t-=90
    def ip(x,y,z):return pt(x,y,p[2]+z,p,t)
    def bp(x,y,z):return pt(x,y,Z+z,B,58)
    for name,m in linings():
        forge(name,m)
        yield
    targets={
        'L1_Tavern_01_In':('RoseLiningEast',bp(0,0,0),58),
        'L1_Tavern_02_In':('RoseLiningWest',bp(0,0,0),58),
        'L1_Warehouse_01_In':('TankardLining',p,t),
        'L1_Tavern_01_Tavern':('RoseService',bp(1154,-1053,149),58),
        'L1_Tavern_02_Tavern':('TankardService',ip(571,-262,70),t),
        'L1_Warehouse_01_Contracts':('QuayNotices',ip(-1216,698,165),t+180),
        'L1_Tavern_01_Smoke':(None,bp(2311,-1176,2098),58),
        'L1_Tavern_02_Smoke':(None,ip(-1293,-336,1349),t)}
    for k in names:
        if k in targets:continue
        assert data[k][2]=='PointLight',k
        s=-1 if '_02_' in k else 1
        if k.endswith('_Door'):
            q=ip(-254,871,233) if 'Warehouse' in k else bp(s*1172,31,309)
        else:
            i=int(k[-2:])
            if 'Warehouse' in k:q=ip([-1262,0,1262][i%3],512 if i<3 else 20,257 if i<3 else 629)
            elif i<16:q=bp(s*(1176+(i%4)*622),-1145,level+225+story*(i//4))
            elif i<24:q=bp(s*(722+(i%4)*640),853,level+221+story*(1+(i-16)//4))
            elif i<27:q=bp(s*3056,-124,level+232+story*(i-24))
            else:q=bp(s*(725+(i-27)*720),780,level+212)
        targets[k]=(None,q,0)
    pending=[]
    for k,(model,q,angle) in targets.items():
        a=cur[k]
        assert a.get_class().get_name()==data[k][2]
        assert min(math.dist(pos(a),ref)for ref in (data[k][0],q))<.5,k
        move(a,q,angle)
        if model:
            c=a.get_component_by_class(u.StaticMeshComponent)
            assert c
            sm=u.load_asset(dest+'/SM_W06_'+model)
            assert sm
            c.modify();c.set_static_mesh(sm);c.set_editor_property('override_materials',[])
            c.set_relative_scale3d(u.Vector(1,1,1))
            if k.endswith('_In'):
                c.set_editor_property('ld_max_draw_distance',15300.)
                c.set_collision_profile_name('NoCollision')
        elif isinstance(a,u.PointLight):
            c=a.get_component_by_class(u.PointLightComponent)
            c.modify();c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_intensity(26 if '_Room_' in k else 41)
            c.set_light_color(u.LinearColor(1.,.42,.16,1.))
            c.set_cast_shadows(False)
            c.set_editor_property('attenuation_radius',492.)
            c.set_editor_property('max_draw_distance',7600.)
        pending.append(a)
        if len(pending)>=16:commit(pending,before);pending=[];yield
    commit(pending,before)
    print('WATCH_ADAPTED',len(targets),dirty()-before)


def bank():
    boot()
    before=dirty()
    m=apron()
    def elev(x,y):
        a,b,_=pt(x,y,0)
        return height('harbour',(a+496877)/100,(b-995104)/100)-H
    # Short courses of battered masonry and iron spillways between, clear of the stair flights.
    for x,y,count,dx,dy in [(4510,-455,7,-9,115),(4880,-426,8,-11,115),(5260,-362,7,-9,115),
                            (4162,1652,9,-35,115),(4520,1846,9,-33,115),(4860,2073,8,-29,115)]:
        yaw=degrees(atan2(-dx,dy))
        for j in range(count):
            X=x+dx*j;Y=y+dy*j
            z=elev(X-217,Y)+27
            w=hypot(dx,dy)
            m.box('PortDampStone',(X-88,Y,z-131),(212,w+1,258),yaw)
            m.box('PortCobble',(X-84,Y,z-4),(225,w-1,12),yaw)
            m.box('Marl',(X+12,Y,z+6),(37,w+1,19),yaw)
            if j in (0,count-1,count//2):
                m.box('Reef',(X+31,Y,z-119),(56,55,247),yaw)
                m.box('PortCobble',(X+30,Y,z+12),(77,73,19),yaw)
                if j==count//2:
                    m.tube('PortGreenCopper',(X+34,Y,z-42),(X+93,Y,z-49),19,15,12,'Pitch')
                    m.tube('iron',(X+84,Y,z-48),(X+90,Y,z-49),18,18,12)
    forge('GarrisonBank',m)
    yield
    names={'W06_QuarryBank'}
    cur=current(names);check(cur,names,before)
    a=cur['W06_QuarryBank']
    pending=[]
    swap(a,'GarrisonBank',pending)
    a.static_mesh_component.set_collision_profile_name('BlockAll')
    commit(pending,before)
    print('WATCH_BANK',dirty()-before)

