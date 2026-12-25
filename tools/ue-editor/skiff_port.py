"""Working corners of the eight W06 landings. Local dimensions are in cm."""
from w06_salt import *
from violet_core import cable,curved_pipe

def berth(i):
    m=Mesh(7213+i)
    q=m.rng
    paint=['Wine','PortLichen','FadedBlue','PortRedEarth','Ochre','Woad','Verdigris','Wine'][i]
    wood=q.choice(['PortShipwood','PortTarOak','PortUmber'])
    def rope(x,y,z,r,n):
        for j in range(n):
            ring(m,'PortDun',(x+q.uniform(-2,2),y+q.uniform(-2,2),z+2.6*j),r+q.uniform(-2,2),1.9,17)
    def pot(x,y,z):
        # Tapered wicker fish trap with a re-entrant funnel.
        for h,r in [(0,33),(7,34),(20,34),(32,30),(44,21),(49,13),(28,7)]:
            ring(m,'PortDun',(x,y,z+h),r,1.65,14)
        for j in range(12):
            t=pi*j/6
            def at(r,h):return x+r*cos(t),y+r*sin(t),z+h
            for a,b in [((33,0),(34,21)),((34,21),(21,44)),((21,44),(13,49)),((13,49),(7,28))]:
                m.tube(wood,at(*a),at(*b),1.35,1.35,5)
    if i in (0,2,5,7):
        # Curved sailcloth with alternating seams, a scalloped edge and table of fish.
        for s in (-1,1):
            for y in (-83,86):
                art.post(m,114*s,y,290 if y<0 else 244,-5,7)
                ring(m,'iron',(114*s,y,17),9,2)
            beam(m,wood,(114*s,-83,285),(114*s,86,240),10)
        for y,z in [(-83,286),(86,241)]:beam(m,wood,(-132,y,z),(132,y,z),11)
        def sheet(j,n):
            return -138+j*23,-99+34*n,299-9*n-16*sin(n*pi/6)+2*cos(j*.97)
        for j in range(12):
            col='Sailcloth' if j%4==0 else paint
            for n in range(6):
                a,b,c,d=sheet(j,n),sheet(j+1,n),sheet(j+1,n+1),sheet(j,n+1)
                for tri in [[a,b,c],[a,c,d]]:
                    for z in [0,500]:m.face(col,tri,(0,0,z))
            x,y,z=sheet(j,6)
            for sy in (-90,300):
                m.face(col,[sheet(j,6),sheet(j+1,6),(x+23,y,z-15),(x+11,y,z-21),(x,y,z-15)],(x,sy,z))
        for x in (-83,83):
            for y in (-26,42):m.box(wood,(x,y,45),(12,12,95))
        for j in range(6):m.box(wood,(0,j*15-30,95),(208+q.uniform(-4,4),14.6,7))
        for x in [-51,51]:
            shoe(m,'PortTarOak',(x,7,103),(95,73,10),5)
            for j in range(6):
                u0=x+q.uniform(-6,5)
                y=j*10-18
                z=112+q.uniform(-1,1)
                mat=q.choice(['PortPewter','PortLichen','PortGalena'])
                m.tube(mat,(u0-31,y,z),(u0+6,y,z+1),1.8,5.6,8)
                m.tube(mat,(u0+6,y,z+1),(u0+23,y+2,z),5.6,2.,8)
                m.tube('iron',(u0+16,y+2,z+3),(u0+16,y+2,z+5),1.,1.,6)
                for s in (-1,1):beam(m,mat,(u0-30,y,z),(u0-40,y+4*s,z+1),3,2)
        pot(-50,-45,3)
        rope(40,-8,2,25,6)
        cable(m,(-114,-83,271),(114,-83,271),34,1.8,'PortDun')
        for j in range(9):
            t=(j+1)/10
            x=228*t-114;z=271-136*t*(1-t)
            m.tube(paint if j%3 else 'PortDun',(x,-83,z-13),(x,-83,z+5),5,7,8)
    else:
        # Chain capstan, split brass drum, geared drive and hand brake.
        shoe(m,'PortDampStone',(0,0,10),(151,141,25),20)
        for z,r,R,h,k in [(22,56,48,19,'iron'),(41,36,36,66,'PortGreenCopper'),(107,45,49,10,'copper'),(117,40,29,8,'iron')]:
            m.tube(k,(0,0,z),(0,0,z+h),r,R,24,'gold')
        rope(0,0,48,40,11)
        cable(m,(0,40,55),(93,102,9),9,3,'PortDun')
        for j in range(24):
            a=pi*j/12
            m.box('iron',(51*cos(a),51*sin(a),42),(14,8,11),15*j)
        curved_pipe(m,'copper',[(-34,0,91),(-84,0,91),(-84,0,26),(-104,0,26)],7)
        ring(m,paint,(-84,0,112),29,4,18,'x')
        for j in range(6):
            a=pi*j/3
            beam(m,'iron',(-84,0,112),(-84,28*cos(a),112+28*sin(a)),4)
        beam(m,'iron',(-84,0,90),(-84,0,112),8)
        pot(71,-98,2);pot(-14,-101,2)
        rope(93,101,2,30,7)
    # Signal pennant and a protected amber lens. The quay centre stays clear.
    x=121 if i%2==0 else -121
    y=163
    h=348+q.randint(0,92)
    m.tube('PortTarOak',(x,y,-8),(x,y,h),11,6,12,'copper')
    for z in (18,79,h-120,h-12):ring(m,'copper',(x,y,z),11,2.4)
    for j in range(8):
        def p(a,s):return (x+a*15,y+9*sin(a*.88+i),h-24-5*sin(a*.41)-s*(58-6*a))
        for side in (-50,330):
            m.face(paint if j<6 else 'Sailcloth',[p(j,0),p(j+1,0),p(j+1,1),p(j,1)],(x,side,h-40))
    for z in (h,h+41):m.tube('iron',(x,y,z),(x,y,z+7),22,20,12)
    m.tube('PortGlow2',(x,y,h+7),(x,y,h+41),15,15,12)
    for j in range(6):
        a=j*pi/3
        beam(m,'iron',(x+16*cos(a),y+16*sin(a),h+5),(x+16*cos(a),y+16*sin(a),h+44),3)
    m.tube('PortGreenCopper',(x,y,h+48),(x,y,h+70),25,3,14)
    return m

def run(mode):
    if mode=='skiffportcove':
        name='W06_VaultLaunch'
        before=dirty()
        cur=current({name,'W06_TidalVault','Sea_Physics'})
        vault=cur['W06_TidalVault']
        assert vault.static_mesh_component.static_mesh.get_name()=='SM_W06_TidalVault'
        t=vault.get_actor_transform()
        p=t.transform_location(u.Vector(0,3082,-166))
        assert cur['Sea_Physics'].contains_water(p-u.Vector(0,0,10))
        yaw=vault.get_actor_rotation().yaw+90
        if name not in cur:
            mesh=u.load_asset(dest+'/SM_W06_SteamSkiff3')
            assert mesh
            sel=actors.get_selected_level_actors()
            try:
                b=spawn(u.StaticMeshActor,name,xyz(p),yaw)
                c=b.static_mesh_component
                c.set_mobility(u.ComponentMobility.MOVABLE)
                c.set_static_mesh(mesh)
                c.set_collision_profile_name('BlockAllDynamic')
                b.set_actor_scale3d(u.Vector(1.25,1.25,1.25))
                commit([b],before)
            finally:actors.set_selected_level_actors(sel)
        print('SKIFF_COVE',xyz(p),yaw,dirty()-before)
        yield
    if mode=='skiffportphoto':
        ws=test_et20.ws
        loc,rot=ws.get_level_viewport_camera_info()
        editor.editor_set_game_view(True)
        u.SystemLibrary.execute_console_command(world,'viewmode lit')
        b=current({'W06_VaultLaunch'})['W06_VaultLaunch']
        x,y,z=pos(b)
        try:yield from shots([('QuayTradeCove',[x+1070,y+1630,z+689],[-15,-123])])
        finally:ws.set_level_viewport_camera_info(loc,rot)
    if mode=='skiffport':
        before=dirty()
        names={'W06_Quay_'+str(i) for i in range(8)}
        cur=current(names)
        check(cur,names,before)
        palette();palette2()
        rows={}
        sel=actors.get_selected_level_actors()
        try:
            for i in range(8):
                a=cur['W06_Quay_'+str(i)]
                t=a.get_actor_transform()
                p=t.transform_location(u.Vector(842*(-1 if i%2 else 1),514,1))
                part='QuayTrade'+str(i)
                publish(part,berth(i))
                rows['W06_'+part]=['W06_'+part,xyz(p),a.get_actor_rotation().yaw,True]
                yield
            yield from apply_meshes(cur,before,rows,'quay_trade')
            print('SKIFF_PORT',len(rows),dirty()-before)
        finally:actors.set_selected_level_actors(sel)
    if mode=='skiffportview':
        ws=test_et20.ws
        loc,rot=ws.get_level_viewport_camera_info()
        editor.editor_set_game_view(True)
        u.SystemLibrary.execute_console_command(world,'viewmode lit')
        cur=current({'W06_QuayTrade2','W06_QuayTrade3'})
        shotspec=[]
        for i in [2,3]:
            a=cur['W06_QuayTrade'+str(i)]
            tr=a.get_actor_transform()
            p=tr.transform_location(u.Vector(-325 if i==2 else 325,535,239))
            shotspec.append(('QuayTrade'+str(i),xyz(p),[-9,a.get_actor_rotation().yaw+(-59 if i==2 else -121)]))
        try:yield from shots(shotspec)
        finally:ws.set_level_viewport_camera_info(loc,rot)
