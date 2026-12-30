'''Possessed-player narrow passenger: detached + attached, actual stairs, seats, gate interlock, ride and exit.'''
import unreal as u,time,math,hashlib,traceback,os
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
if os.environ.get('HOE_PREPARE_NARROW_MULTI')=='1':
    p=Path(r'E:\HOE_5\HOE_U\tools\ue-editor\prepare_forgebox_narrow_multi_sweep_fixture.py')
    exec(compile(p.read_text(encoding='utf-8'),str(p),'exec'),{})
    assert level.load_level('/Game/HOE/Maps/Forgebox_NarrowPassengerWalkTest')
assert 'Forgebox_NarrowPassengerWalkTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0.;start=time.monotonic();handle=None;result='FAIL';hero=pc=lead=car=None;way=[]
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def action():assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,'IA_Interact',1.)
def tf():return G(car,'visual').get_world_transform()
def worldpt(x,y,z=0):return u.MathLibrary.transform_location(tf(),V(x,y,z))
def local():return u.MathLibrary.inverse_transform_location(tf(),hero.get_actor_location())
def cap():return G(hero,'capsule_component')
def speed():return G(G(lead,'motion'),'speed_cm_s')
def travel():return G(G(lead,'motion'),'signed_travel_cm')
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE PASSENGER PHASE',phase,local() if hero and car else None)
def move(t):
    a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<3:return True
    hero.add_movement_input(d/dist,min(1.,dist/35.),True);return False
def follow():
    if way and move(way[0]):way.pop(0)
    return not way
def joint():
    a=u.MathLibrary.transform_location(G(lead,'visual').get_world_transform(),V(G(lead,'rear_coupler_offset_cm'),0,84.5));b=u.MathLibrary.transform_location(tf(),G(car,'front_link_pivot'));q=(a+b)*.5
    return V(q.x,car.get_actor_location().y-160,0)
def grounded_floor():
    p=local();assert 180<p.z<215,(p,hero.get_actor_location());assert G(G(hero,'character_movement'),'movement_mode')==u.MovementMode.MOVE_WALKING,p
    print('HOE PASSENGER REAL FLOOR PASS',p,'capsule',cap().get_unscaled_capsule_radius(),cap().get_unscaled_capsule_half_height())
    world=ue.get_game_world();ignored=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if a!=car]
    for x,y in ((0,0),(-23,0),(23,0),(0,3),(0,-3)):
        h=u.SystemLibrary.line_trace_single(world,worldpt(x,y,250),worldpt(x,y,70),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,u.DrawDebugTrace.NONE,True)
        if isinstance(h,tuple):h=h[1]
        d=h.to_tuple() if h else None
        if d and d[0]:print('HOE PASSENGER FLOOR RAY',x,y,u.MathLibrary.inverse_transform_location(tf(),d[5]))
def seated(i):
    assert G(car,'passenger_seats')[i]==hero and hero.get_attach_parent_actor()==car
    assert abs(cap().get_unscaled_capsule_radius()-22)<.1 and abs(cap().get_unscaled_capsule_half_height()-60)<.1
    assert abs(local().x-(-91.2 if i==0 else 91.2))<1
    print('HOE PASSENGER SEAT PASS',i,local())
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,hero,pc,lead,car,way,initial,seat_before
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before;print('HOE PASSENGER LIVE',result,'profile unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>180:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world:return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase>=0 and now-mark>20:raise RuntimeError('phase timeout '+str(phase)+' local '+str(local())+' way '+str(way))
        if phase==-1:
            if now<3:return
            hero=u.GameplayStatics.get_player_pawn(world,0);pc=u.GameplayStatics.get_player_controller(world,0)
            ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailVehiclePrototype'))
            if not hero or len(ls)!=1:return
            lead=ls[0];cars=list(G(lead,'consist_wagons'))
            if not cars or not G(cars[0],'state').get_editor_property('ready'):return
            car=cars[0];assert G(car,'entry_bar1').get_editor_property('static_mesh') and G(car,'entry_bar2').get_editor_property('static_mesh');way=[V(hero.get_actor_location().x,-165,0),joint()];go(0,now)
        elif phase==0:
            if follow():assert lead.can_player_uncouple(hero,car);action();go(1,now)
        elif phase==1:
            if G(car,'parked'):
                way=[V(hero.get_actor_location().x,-210,0),worldpt(0,210)];go(2,now)
            elif now-mark>4:raise AssertionError('detach failed')
        elif phase==2:
            if follow() and now-mark>.8:action();go(3,now)
        elif phase==3:
            if G(car,'entry_open'):way=[worldpt(0,165),worldpt(0,125),worldpt(0,80),worldpt(0,0)];go(4,now)
            elif now-mark>4:raise AssertionError('gate did not open')
        elif phase==4:
            if follow():grounded_floor();action();go(5,now)
        elif phase==5:
            if not G(car,'entry_open'):way=[worldpt(-29,0)];go(6,now)
            elif now-mark>4:raise AssertionError('inside close failed')
        elif phase==6:
            if follow() and now-mark>.8:action();go(7,now)
        elif phase==7:
            if hero.get_attach_parent_actor()==car:seated(0);go(8,now)
            elif now-mark>4:raise AssertionError('seat0 failed')
        elif phase==8:
            if now-mark>.8:action();go(9,now)
        elif phase==9:
            if hero.get_attach_parent_actor() is None:grounded_floor();assert abs(cap().get_unscaled_capsule_radius()-35)<.1;way=[worldpt(29,0)];go(10,now)
            elif now-mark>4:raise AssertionError('stand0 failed')
        elif phase==10:
            if follow() and now-mark>.8:action();go(11,now)
        elif phase==11:
            if hero.get_attach_parent_actor()==car:seated(1);go(12,now)
            elif now-mark>4:raise AssertionError('seat1 failed')
        elif phase==12:
            if now-mark>.8:action();go(13,now)
        elif phase==13:
            if hero.get_attach_parent_actor() is None:grounded_floor();way=[worldpt(0,0)];go(14,now)
        elif phase==14:
            if follow() and now-mark>.8:action();go(15,now)
        elif phase==15:
            if G(car,'entry_open'):way=[worldpt(0,80),worldpt(0,125),worldpt(0,165),worldpt(0,210)];go(16,now)
        elif phase==16:
            if follow():way=[worldpt(0,210),V(joint().x,-210,0),joint()];go(17,now)
        elif phase==17:
            if follow() and now-mark>.8:assert lead.can_player_couple(hero,car);action();go(18,now)
        elif phase==18:
            if not G(car,'parked'):way=[V(hero.get_actor_location().x,-210,0),worldpt(0,210)];go(19,now)
        elif phase==19:
            if follow() and now-mark>.8:action();go(20,now)
        elif phase==20:
            if G(car,'entry_open'):way=[worldpt(0,165),worldpt(0,125),worldpt(0,80)];go(21,now)
        elif phase==21:
            if follow():initial=travel();assert lead.set_drive_command(.2,False);go(22,now)
        elif phase==22:
            if now-mark>1.:
                assert abs(travel()-initial)<.1 and speed()<.01 and G(car,'entry_open'),(travel(),initial,speed());print('HOE PASSENGER OBSTRUCTED GATE DEPART REFUSED');way=[worldpt(0,0),worldpt(-29,0)];go(23,now)
        elif phase==23:
            if follow() and now-mark>.8:action();go(24,now)
        elif phase==24:
            if hero.get_attach_parent_actor()==car:
                seated(0);seat_before=local();initial=travel();assert G(car,'entry_open');assert lead.set_drive_command(.2,False);go(25,now)
        elif phase==25:
            if travel()-initial>150:
                assert not G(car,'entry_open') and hero.get_attach_parent_actor()==car and u.MathLibrary.vector_distance(local(),seat_before)<1.;print('HOE PASSENGER MOVING RETAINED AND AUTO CLOSED PASS');action();go(26,now)
            elif now-mark>8:raise AssertionError('seated departure failed')
        elif phase==26:
            if now-mark>.8:assert hero.get_attach_parent_actor()==car;assert lead.set_drive_command(0.,True);go(27,now)
        elif phase==27:
            if speed()<.01 and now-mark>.8:action();go(28,now)
        elif phase==28:
            if hero.get_attach_parent_actor() is None:grounded_floor();way=[worldpt(0,0)];go(29,now)
        elif phase==29:
            if follow() and now-mark>.8:action();go(30,now)
        elif phase==30:
            if G(car,'entry_open'):way=[worldpt(0,80),worldpt(0,125),worldpt(0,165),worldpt(0,210)];go(31,now)
        elif phase==31:
            if follow():assert hero.get_attach_parent_actor() is None and abs(cap().get_unscaled_capsule_half_height()-90)<.1;print('HOE PASSENGER FULL DETACHED AND ATTACHED LOOP PASS');finish(True)
    except Exception as e:print('HOE PASSENGER LIVE FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE PASSENGER LIVE START')