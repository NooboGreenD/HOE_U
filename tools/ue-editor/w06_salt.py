"""W06 only. Local materials, facade dressings, street lamps, tidal shelf."""
from w06_oldtown import *
from violet_finishes import base,ash,coat
from place_violet_detail import apply_meshes
from violet_sites import height,xy
from random import Random
from math import degrees,sqrt,atan2
def scan():
    report=load('town_all');seen={};data={}
    cur=current(set(report)|{'W06_SurfaceDrift'})
    for k in sorted(report):
        a=cur[k];c=a.static_mesh_component
        n=c.static_mesh.get_name()
        if n not in seen:seen[n]=list(map(str,c.get_material_slot_names()))
        data[k]=[c.get_material(i).get_path_name() if c.get_material(i) else '' for i in range(len(seen[n]))]
    (src/'salt_slots.json').write_text(json.dumps(seen))
    (src/'salt_prior.json').write_text(json.dumps(data))
    ws=test_et20.ws
    print('SALT_SCAN',len(data),len(seen),ws.get_level_viewport_camera_info(),dirty())
def work(mode):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    sel=actors.get_selected_level_actors()
    try:
        if mode=='saltbuild':
            yield from shore()
            yield from fronts()
        if mode=='saltapply':
            for stage in (finish,shore,fronts,lighting):
                print('SALT_BEGIN',stage.__name__)
                try:yield from stage()
                except Exception:
                    u.log_error(traceback.format_exc())
                    if dirty():raise
        if mode=='saltscan':scan()
        if mode=='saltfinish':yield from finish()
        if mode=='saltshore':yield from shore()
        if mode=='saltfront':yield from fronts()
        if mode=='saltlight':yield from lighting()
        if mode=='saltbay':
            test_et20.ws.set_level_viewport_camera_info(u.Vector(-490935.344,1025948.176,16007.378),u.Rotator(pitch=-31.4,yaw=-90.373))
        if mode=='salttune':
            yield from lighting()
            yield from views()
            yield from near()
        if mode=='saltnear':yield from near()
        if mode=='saltview':yield from views()
        if mode=='salttest':yield from audit()
    finally:actors.set_selected_level_actors(sel)


import prepare_w06_salt,importlib
importlib.reload(prepare_w06_salt)
from prepare_w06_salt import palette2
def finish():
    palette()
    mats=palette2()
    yield
    report=load('town_all');live=load('town_live')
    keys={k for k,v in report.items()if v[-1].startswith('SM_W06_') and 'PortYard' not in v[-1] and 'NetFrame' not in v[-1]}
    keys.update(k for k in live if k.startswith(('W06_Trade_','W06_OldRoof_Izba','W06_OldRoof_Tavern','W06_OldRoof_Warehouse','W06_OldRoof_Store')))
    cur=current(keys)
    before=dirty();check(cur,keys,before)
    batch=[];result={}
    for k in sorted(keys):
        a=cur[k];c=a.static_mesh_component;n=c.static_mesh.get_name()
        assert n.startswith('SM_W06_'),(k,n)
        q=Random('salt-47:'+k)
        roof=q.choices(['Galena','Smoke','Cinder','Fired','Lichen'],weights=(32,23,19,17,9))[0]
        wall=q.choice(['Limewash','Limewash','Dun','Pewter','RedEarth','Umber'])
        stone=q.choice(['DampStone','Cobble','DampStone'])
        timber=q.choice(['Shipwood','Umber','TarOak'])
        swaps={'Pitch':'TarOak','SaltOak':timber,'Reef':stone,'Verdigris':'GreenCopper'}
        if 'Rookery' in n:
            i=int(n.split('Rookery')[-1].replace('Fit','').split('_')[-1])
            swaps.update(Shale=roof,Clay=roof,Bluestone=roof,Oxblood=roof,light=q.choice(['Glow0','Glow1','Glow1','Glow2']))
            if not i%2:swaps['Reef']=stone
            else:swaps['HarbourBrick']=q.choice(['RedEarth','DampStone','Umber'])
            if i%4:swaps[['Putty','Marl','Ochre','HarbourBrick'][i%4]]=wall
        elif 'Burgher' in n:swaps.update(Putty=wall)
        elif 'LivedGable'in n:swaps.update(lime=wall,rock=stone,grey=wall)
        elif 'LivedHouse' in n:
            i=int(n[-1])
            swaps[['Shale','Verdigris','Clay','Pitch','Oxblood','Shale','Verdigris','Clay'][i]]=roof
            if i in (1,3,4,5,6,7):swaps[['Sailcloth','HarbourBrick','Woad','Putty','Ochre','Shell','HarbourBrick','Putty'][i]]=wall
        elif 'Trade' in n or 'Course'in n:swaps.update(Clay=roof)
        elif 'HeadLight' in n:swaps.update(light='Glow2')
        else:continue
        targets=[(j,swaps[str(v)])for j,v in enumerate(c.get_material_slot_names()) if str(v) in swaps]
        if not any(c.get_material(j)!=mats[b] for j,b in targets):continue
        a.modify();c.modify()
        for j,b in targets:c.set_material(j,mats[b])
        result[k]=swaps;batch.append(a)
        if len(batch)>=28:
            commit(batch,before);batch=[]
            yield
    commit(batch,before)
    if result:(src/'salt_finish.json').write_text(json.dumps(result))
    print('SALT_FINISH',len(mats),len(result),dirty()-before)


def lighting():
    # Keep the weather, sun, exposure and sky controller intact. Local grading only.
    before=dirty()
    report=load('town_all')
    key='W06_SaltAir'
    labels={key}
    plan={}
    for k,(p,t,lo,hi,n) in sorted(report.items()):
        if 'Rookery' not in n:continue
        i=int(n.split('Rookery')[-1].replace('Fit','').split('_')[-1])
        x=[320,390,444][i//4]
        q=Random('quay'+k)
        if q.random()>.39:continue
        h={'L1_Cabin_30':153,'L1_Cabin_14':170,'L1_Cabin_12':126}.get(k,0)
        # Recessed lantern, enough spill to break up the thresholds without lighting the next house.
        plan['W06_Wick_'+k]=[k,x+73,-110,205+h,q.uniform(10.5,23.5),q.uniform(314,433)]
    cur=current({key}|set(plan)|{v[0]for v in plan.values()})
    if key not in cur:
        v=spawn(u.PostProcessVolume,key,[-496877,979104,7300])
        v.set_actor_scale3d(u.Vector(1,1,1))
        _,ext=v.get_actor_bounds(False)
        assert min(ext.x,ext.y,ext.z)>1,ext
        v.set_actor_scale3d(u.Vector(43600/ext.x,26700/ext.y,13400/ext.z))
        v.set_editor_property('unbound',False)
        v.set_editor_property('priority',1.)
        v.set_editor_property('blend_weight',.82)
        v.set_editor_property('blend_radius',6900.)
        sett=v.get_editor_property('settings')
        for s,b in [('color_saturation',u.Vector4(1.,.98,.97,.76)),('color_contrast',u.Vector4(1.,1.,1.,1.065)),
                    ('color_gain',u.Vector4(.952,.976,1.022,1.)),('bloom_intensity',.31),('vignette_intensity',.29)]:
            sett.set_editor_property('override_'+s,True)
            sett.set_editor_property(s,b)
        v.set_editor_property('settings',sett)
        commit([v],before)
    batch=[]
    for label,(k,x,y,h,strength,r)in plan.items():
        p=xyz(cur[k].get_actor_transform().transform_location(u.Vector(x,y,h)))
        if label in cur:
            a=cur[label]
            check(cur,{label},before)
            assert a.actor_has_tag(tag)
            l=a.get_component_by_class(u.PointLightComponent)
            a.modify();l.modify()
        else:
            a=spawn(u.PointLight,label,p)
            l=a.get_component_by_class(u.PointLightComponent)
        l.set_mobility(u.ComponentMobility.MOVABLE)
        l.set_light_color(u.LinearColor(1.,.50,.205,1.))
        l.set_intensity(strength)
        l.set_cast_shadows(False)
        for prop,value in [('attenuation_radius',r),('max_draw_distance',5150.),('source_radius',11.)]:
            l.set_editor_property(prop,value)
        batch.append(a)
        if len(batch)>=16:commit(batch,before);batch=[];yield
    commit(batch,before)
    print('SALT_LIGHT',len(plan),dirty()-before)


def detail(i,q):
    # Local +X is the entrance. Leave the 152 cm opening and all upper casements clear.
    m=Mesh(q.randrange(100000))
    w=[320,390,444][i//4];d=[234,302,355][i//4]
    floors=[1,2,2,3][i%4];eave=319*floors+15
    face=w+10*(floors-1);side=d+8*(floors-1)
    variant=q.randrange(5)
    oak=q.choice(['PortShipwood','PortUmber','PortTarOak'])
    cloth=q.choice(['Wine','PortLichen','PortDun','FadedBlue','PortRedEarth'])
    # Quoin stones, alternate headers and stretchers, with a damp lower course.
    for sign in (-1,1):
        for j in range(8):
            x=35 if j%2 else 56
            m.box(q.choice(['PortCobble','PortDampStone','Reef']),(w-8,(d-x*.5+14)*sign,36+j*36),(47,x-1,34),q.uniform(-2.2,2.2))
        m.box('PortDampStone',(w+7,sign*(d+90)*.5,35),(16,d-91,38))
        if variant in (0,2,4):
            for j in range(6):
                m.box('PortCobble',(w+10,sign*89,36+39*j),(25,23,37))
        if variant in (1,3):
            # Layered iron shutters with forged strap ends and bolts.
            for j in [-1,1]:
                y=sign*d*.57+j*69
                for a in range(4):m.box(cloth,(w+20,y+6*a-9,173),(7,5.6,119))
                for z in [135,209]:
                    m.box('iron',(w+26,y,z),(5,26,4))
                    m.tube('gold',(w+28,y,z),(w+30,y,z),1.6,1.6,6)
    # Downpipe, collars and shoe, cast-iron gutter under the gable.
    for s in (-1,1):
        m.tube('PortGreenCopper',(w-48,s*(side+24),56),(w-48,s*(side+24),eave-25),6,7,9)
        for z in range(69,eave-32,172):
            ring(m,'iron',(w-48,s*(side+24),z),8,2,10)
        beam(m,'iron',(w-48,s*(side+24),58),(w-48,s*(side+56),24),14)
    if floors>=2:
        # Projecting joists and mortises; individually capped end-grain.
        for j in range(-4,5):
            y=(d-31)*j/4
            m.box(oak,(w+22,y,323),(55,15,19))
            m.box('cut',(w+50,y,323),(2,13,16))
        if variant in (0,1,3):
            span=d*.57
            if variant==0:span=-span
            if variant==3:span=0
            half=82 if span else d*.65
            for j in range(6):
                m.box(oak,(w+15+j*14,span,354),(13.6,half*2+10,9))
            for s in [-1,1]:
                y=span+s*half
                beam(m,'Pitch',(w+13,y,295),(w+87,y,350),10)
                beam(m,'iron',(w+14,y,438),(w+99,y,438),6)
            m.box('Pitch',(w+92,span,349),(15,half*2+12,16))
            m.box(oak,(w+96,span,440),(10,half*2+13,7))
            cnt=round(half/11)
            for j in range(cnt+1):
                y=span-half+2*half*j/cnt
                beam(m,'iron',(w+96,y,354),(w+96,y,439),3.7)
                if j%2==0:ring(m,'PortGreenCopper',(w+96,y,396),12,2,9,'x')
        else:
            # Painted projecting drip caps over the two upper lights.
            for s in [-1,1]:
                y=s*(d+8)*.57
                beam(m,'Pitch',(w+11,y,585),(w+76,y,555),169,10)
                for j in range(7):
                    Y=y-72+24*j
                    beam(m,cloth if j%3 else 'PortLimewash',(w+11,Y,592),(w+81,Y,558),23,7)
    if variant in (1,4):
        # Warehouse cathead with a pulley and a pair of parted hoist lines.
        z=eave+87
        m.box(oak,(face+42,0,z),(189,20,22))
        beam(m,'Pitch',(face,0,z-82),(face+95,0,z),13)
        ring(m,'gold',(face+117,0,z-21),18,5,14,'y')
        for s in [-1,1]:
            beam(m,'PortShipwood',(face+117+s*18,0,z-21),(face+102+s*10,0,eave-36),2.6)
    else:
        z=eave+35
        for s in [-1,1]:
            beam(m,'PortTarOak',(face+6,s*(side-33),z-14),(face+6,s*83,z+66),12)
    return m
def fronts():
    palette()
    palette2()
    rows={};report=load('town_all');before=dirty()
    # Group by block, never generate a single city-wide draw call.
    buckets={}
    for k,(p,t,lo,hi,n) in sorted(report.items()):
        if 'Rookery' not in n:continue
        i=int(n.split('Rookery')[-1].replace('Fit','').split('_')[-1])
        a,b=[int((p[j]-[-542000,948000][j])//18000) for j in [0,1]]
        origin=[-533000+18000*a,957000+18000*b,-4000]
        lift={'L1_Cabin_30':153,'L1_Cabin_14':170,'L1_Cabin_12':126}.get(k,0)
        buckets.setdefault((a,b),[origin,[]])[1].append((i,k,(p[0]-origin[0],p[1]-origin[1],p[2]-origin[2]+lift),t))
    for (a,b),(origin,entries) in sorted(buckets.items()):
        m=Mesh(200+a*12+b)
        for i,k,p,t in entries:merge(m,detail(i,Random(k+'-docks')),p,t)
        n='Cornices%d_%d'%(a,b)
        publish(n,m)
        rows['W06_'+n]=['W06_'+n,origin,0,False]
        print('SALT_BLOCK',n,len(entries))
        yield
    yield from apply_meshes(current(set(rows)),before,rows,'salt_facades')
    print('SALT_FRONTS',len(rows),sum(len(d[1]) for d in buckets.values()),dirty()-before)


def shore():
    palette()
    palette2()
    before=dirty()
    rows={}
    for s in (-1,1):
        m=Mesh(422+s);q=m.rng
        def slab(x,y,z,r,angle,ratio):
            n=q.randint(5,9)
            # Tilted planes of split shale in clusters, with a much darker splash zone.
            rings=[]
            for h,rad in [(-1.5,1.22),(.08,1.09),(.67,.87),(1.,.51)]:
                vs=[]
                for l in range(n):
                    t=l*2*pi/n+.11*h
                    u0=r*(cos(t)*rad*q.uniform(.92,1.1)+h*.19)
                    v0=r*ratio*sin(t)*rad*q.uniform(.89,1.14)
                    vs.append((x+u0*cos(angle)-v0*sin(angle),y+u0*sin(angle)+v0*cos(angle),z+r*(h*.89+cos(t)*.12+q.uniform(-.11,.1))))
                rings.append(vs)
            col=q.choice(['PortDampStone','PortGalena','PortSmoke','PortLichen'])
            for j in range(3):
                l,h=rings[j:j+2]
                for i in range(n):m.face('PortGalena' if j==0 else col,[l[i-1],l[i],h[i],h[i-1]],(x,y,z),q.uniform(.53,.87))
            m.face(col,rings[3],(x,y,z),.89)
        last=None
        for j in range(177):
            t=.23+j*(pi-.69)/176
            def at(r):return s*(242+r*cos(t)),r*sin(t)
            lo,hi=0,152
            for _ in range(13):
                mid=(lo+hi)*.5
                if height('harbour',*at(mid))>-4499:lo=mid
                else:hi=mid
            x,y=at(lo)
            if abs(x)<176 or abs(x)>350 or y<26:continue
            # Recesses and exposed spurs break the smooth landscape contour.
            spur=max(0,cos(19*t+s*2.7)+.63*cos(t*37-.5*s))
            tilt=t*s+.34+q.uniform(-.16,.16)
            for k in range(2+round(spur*3)):
                r=q.uniform(68,204)*(1+spur*.58) if not k else q.uniform(31,157)
                u0,v0=at(lo+q.uniform(-2.2,1.85)+k*spur*.69)
                z=max(-4560,height('harbour',u0,v0))-r*.23
                slab(u0*100+q.uniform(-68,68),v0*100+q.uniform(-68,68),z,r,tilt,q.uniform(.42,.79))
            if .87<t<1.23 or 1.94<t<2.17:
                X,Y=at(lo-1.6)
                H=height('harbour',X,Y)+q.uniform(98,143)
                m.tube('PortTarOak',(100*X,100*Y,-4760),(100*X+8,100*Y,H),23,18,8,'cut')
                ring(m,'iron',(100*X+7,100*Y,H-21),20,3,9)
                if last and hypot(last[0]-X*100,last[1]-Y*100)<255:
                    beam(m,'PortShipwood',last,(100*X,100*Y,H-65),25,27)
                last=(X*100,Y*100,H-65)
        name='IntertidalShelf'+str(int(s>0))
        publish(name,m)
        rows['W06_'+name]=['W06_'+name,[*xy('harbour',0,0),0],0,True]
        yield
    yield from apply_meshes(current(set(rows)),before,rows,'salt_shore')
    print('SALT_SHORE',dirty()-before)


def views():
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    actors.set_selected_level_actors([])
    try:
        yield from shots([('SaltPanorama',[-496877,1035200,29000],[-31,-90]),
         ('SaltQuays',[-484640,1004180,-650],[-20,-34]),
         ('SaltLights',[-512045,1002765,-2030],[-13,-146]),
         ('SaltMarket',[-513730,983450,-2650],[-13,-127]),
         ('SaltHouses',[-502177,980220,1380],[-24,-71])])
    finally:ws.set_level_viewport_camera_info(loc,rot)
def audit():
    report=load('town_all')
    scans={k for k,v in report.items()if 'Rookery'in v[-1]}
    corners=load('salt_facades_actors')
    keys=scans|set(corners)|{'W06_SaltAir','W06_SurfaceDrift','W06_IntertidalShelf0','W06_IntertidalShelf1'}
    cur=current(keys)
    check(cur,keys,dirty())
    blockers=[]
    for k in sorted(scans):
        a=cur[k]
        c=a.static_mesh_component
        n=c.static_mesh.get_name()
        assert n==report[k][4]
        assert any(z and z.get_name().startswith('M_W06_Port') for z in c.get_materials()),k
        L=[320,390,444][int(n.split('Rookery')[-1].replace('Fit','').split('_')[-1])//4]
        lift={'L1_Cabin_30':153,'L1_Cabin_14':170,'L1_Cabin_12':126}.get(k,0)
        t=a.get_actor_transform()
        pt=lambda x,y:t.transform_location(u.Vector(x,y,124+lift))
        for p,q in [(pt(L+(48 if lift else 145),0),pt(-L+209,0)),(pt(0,-102),pt(0,102))]:
            hit=u.SystemLibrary.capsule_trace_single(world,p,q,35,90,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            if isinstance(hit,tuple):hit=hit[1]
            if hit:
                obj=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
                if obj:blockers.append((k,obj.get_owner().get_actor_label()))
    assert not cur['W06_SaltAir'].get_editor_property('unbound')
    print('SALT_CHECK',len(scans),len(corners),len(blockers),blockers[:3],cur['W06_SurfaceDrift'].static_mesh_component.get_material(0).get_name(),dirty())
    yield


def near():
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    actors.set_selected_level_actors([])
    frames=[]
    house=load('town_all')
    for k,j in [('W06_Fishers041',0),('W06_Fishers024',1),('L1_House_03',2),('W06_Close073',3)]:
        (x,y,z),t=house[k][:2]
        theta=radians(t+(-16 if j%2 else 23))
        frames.append(('SaltClose%d'%j,[x+1330*cos(theta),y+1330*sin(theta),z+171],[9,degrees(theta)+180]))
    try:yield from shots(frames)
    finally:ws.set_level_viewport_camera_info(loc,rot)
