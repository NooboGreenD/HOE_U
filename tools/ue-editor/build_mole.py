"""West-only alterations. Keep scheduled ship keys and ticket locations fixed."""
import sys,time,importlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from finish_w06_pass import *
import build_w06_basin as kit
from build_w06_approach import Mesh,beam,ring,lamp,art,shoe,publish,init
def terminal():
    m=Mesh(311);q=m.rng
    def deck(x,X,y,Y,z):
        n=math.ceil((X-x)/98);w=(X-x)/n
        m.box('Reef',((x+X)/2,(y+Y)/2,z-352),(X-x,Y-y,673))
        for i in range(n):
            u0=x+w*(i+.5)
            count=math.ceil((Y-y)/110)+i%2;l=(Y-y)/count
            for j in range(count):
                m.box(q.choice(['Reef','rock','Bluestone','Reef']),(u0,y+(j+.5)*l,z-12),(w-1.6,l-1.3,24))
            m.box('Pitch',(u0,Y-9,z-87),(w,18,119))
            if i%4==0:
                art.post(m,u0,Y-32,z-11,-463,23)
                ring(m,'iron',(u0,Y-32,z-59),24,6)
    deck(-1940,4140,-1803,-801,324)
    deck(1910,3000,-801,-398,327)
    deck(3000,4020,-801,350,327)
    for x in (-1750,-970,74,1510,2860):
        m.tube('iron',(x,-925,322),(x,-925,412),28,22,12,'gold')
        ring(m,'copper',(x,-925,404),25,6)
    # Platform canopy clears the boarding gate, hanging sign and ticket window.
    for x in (-1550,-700,150,1470,2590):
        for y in (-1630,-1050):
            art.post(m,x,y,717,323,17)
            for z in [356,631,685]:ring(m,'copper',(x,y,z),19,5)
            for s in (-1,1):
                beam(m,'Pitch',(x,y,547),(x+s*146,y,708),19)
            if y==-1050:art.lantern(m,x+98,y,576)
        for y in [-1730,-952]:beam(m,'SaltOak',(x,y,706),(x,-1341,891),29)
    for j in range(63):
        x=-1711+j*72
        for y in (-1770,-902):
            beam(m,'Verdigris' if j%6 else 'FadedBlue',(x,y,711),(x,-1336,904),71,23)
            if j%3==0:beam(m,'copper',(x,y,722),(x,-1336,917),9)
    for y,z in [(-1770,704),(-902,704),(-1336,911)]:
        beam(m,'copper',(-1750,y,z),(2810,y,z),32)
    for x in [-1350,-441,2199]:
        for s in [-1,1]:m.box('iron',(x+127*s,-1490,354),(21,63,61))
        for i in range(5):m.box('SaltOak',(x,-1514+i*14,386),(357,13,12))
        for z in (413,434):m.box('SaltOak',(x,-1525,z),(357,17,18))
    for j in range(12):
        m.box('gold',(903,-847-51*j,326),(42,28,4))
    lamp(m,3420,-310,327,1,'rust')
    publish('SteamLanding',m)

def ferry():
    init();terminal();kit.promenade()
    before=dirty()
    labels=['W06_Quay_7','W06_TidalSteps7','W06_QuayCart7','W06_Hoist_7','L1_Boat_08']
    old='W06_SaltMole7';key='W06_SteamLanding'
    names=set(labels)|{old,'W06_BasinMaster','Ferry_Ship_00','L1_Mole'}
    cur=current(names|{key});check(cur,names,before)
    ship=cur['Ferry_Ship_00'];tr=ship.get_actor_transform()
    assert math.dist(pos(ship),load('ferry_check')['area']['Ferry_Ship_00'][0])<1
    assert list(map(xyz,ship.get_editor_property('eastbound')))==load('ferry_check')['eastbound']
    assert list(map(xyz,ship.get_editor_property('westbound')))==load('ferry_check')['westbound']
    if key in cur:
        print('MOLE_ALREADY_SAVED');return
    b=cur['L1_Mole']
    c,=b.get_components_by_class(u.InstancedStaticMeshComponent)
    for j,p,y,scale in load('wharf_parts')['L1_Mole']:
        if 18<=j<=22:assert math.dist(xyz(tr.inverse_transform_location(c.get_instance_transform(j,True).translation)),p)<.1
    master=cur['W06_BasinMaster']
    assert master.get_editor_property('skiffs')[7]==cur[labels[4]]
    info=load('ferry_check')['area']
    for k in labels:assert math.dist(pos(cur[k]),info[k][0])<1
    pivot=u.Vector(-496877,995104,0);rot=u.Rotator(yaw=15)
    def shift(v):
        d=v-pivot;t=math.radians(15)
        return pivot+u.Vector(d.x*math.cos(t)-d.y*math.sin(t),d.x*math.sin(t)+d.y*math.cos(t),d.z)
    locations=list(master.get_editor_property('landings'))
    locations[7]=shift(locations[7])
    angle=ship.get_actor_rotation().yaw
    model=u.load_asset(dest+'/SM_W06_SteamLanding')
    curve=u.load_asset(dest+'/SM_W06_FerryCurve')
    assert model and curve
    for k in labels:move(cur[k],xyz(shift(cur[k].get_actor_location())),info[k][1]+15)
    master.modify();master.set_editor_property('landings',locations)
    b.modify();c.modify()
    for j in range(18,23):
        t=c.get_instance_transform(j,True)
        t.translation=tr.transform_location(u.Vector(3510-1205*(j-18),-1320,128))
        t.rotation=u.Rotator(yaw=angle+90).quaternion()
        assert c.update_instance_transform(j,t,True,True,True)
    cur[old].modify();comp=cur[old].static_mesh_component;comp.modify();comp.set_static_mesh(curve)
    obj=spawn(u.StaticMeshActor,key,pos(ship),angle)
    obj.static_mesh_component.set_static_mesh(model);obj.static_mesh_component.set_collision_profile_name('BlockAll')
    commit([cur[k]for k in labels]+[master,b,cur[old],obj],before)
    print('MOLE_SAVED',pos(obj),pos(cur[labels[0]]),dirty()-before)
def shots(items):
    ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    for name,p,r in items:
        ed.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1]))
        start=time.monotonic()
        while time.monotonic()-start<5:yield
        u.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(src/(name+'.png')).replace(chr(92),'/'))
        start=time.monotonic()
        while time.monotonic()-start<2:yield
def stage(cmd):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    sel=actors.get_selected_level_actors()
    try:
        if cmd=='final':
            actors.set_selected_level_actors([])
            x,y,z,yaw,_,_=load('lofts')[3]
            t=math.radians(yaw+76)
            yield from shots([('quayside_new',[-507730,1000050,2200],[-55,151]),('painted_gables',[-496877+x*100+2350*math.cos(t),995104+y*100+2350*math.sin(t),z+695],[-4,yaw+256]),('steam_pier',[-508400,999560,-1040],[-29,148])])
        elif cmd=='test':
            from place_tide import Passage
            assert not dirty()
            test=Passage()
            while not test.done:yield
        elif cmd=='audit':
            yield from audit()
        elif cmd=='dock':
            ferry()
            yield from shots([('pier_high',[-507730,1000050,2200],[-55,151]),('pier_close',[-513190,997835,-2400],[-21,69])])
        else:
            import w06_infills
            yield from importlib.reload(w06_infills).build(cmd)
    finally:actors.set_selected_level_actors(sel)
    print('MOLE_FINISHED',cmd)


def audit():
    names={'Ferry_Ship_00','Ferry_Ship_02','L1_Mole','W06_SteamLanding','W06_BasinMaster','W06_Quay_7'}
    cur=current(names)
    tr=cur['Ferry_Ship_00'].get_actor_transform()
    ignored=[cur['Ferry_Ship_00'],cur['Ferry_Ship_02']]
    def cast(a,b):
        x,y=[tr.transform_location(u.Vector(*p))for p in (a,b)]
        hit=u.SystemLibrary.line_trace_single(world,x,y,u.TraceTypeQuery.ECC_VISIBILITY,True,ignored,u.DrawDebugTrace.NONE,True)
        if isinstance(hit,tuple):hit=hit[1]
        if not hit:return None
        obj=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
        return obj.get_owner().get_actor_label()if obj else None
    tests=[cast((x,y,420),(x,y,250))for x in [835,900,965] for y in [-830,-857,-894]]
    print('MOLE_TRAP',tests)
    failures=[]
    count=0
    for x in range(-2280,2281,30):
        w=710 if -1080<=x<=0 else min(1.,(2300-x)/1656)**.6*480
        for z in [19,120,278,339]:
            for side in (-1,1):
                hit=cast((x,0,z),(x,(w+25)*side,z))
                if hit:failures.append((x,z,side,hit))
                count+=1
    print('MOLE_HULL',count,len(failures),failures[:6])
    master=cur['W06_BasinMaster']
    entry=master.get_editor_property('landings')[7]
    quay=cur['W06_Quay_7'].get_actor_transform().transform_location(u.Vector(0,604,92))
    print('MOLE_ENTRY',(entry-quay).length())
    (src/'ferry_trace.json').write_text(json.dumps(dict(gangway=tests,traces=count,hits=failures,landing_error_cm=(entry-quay).length())))
    yield


