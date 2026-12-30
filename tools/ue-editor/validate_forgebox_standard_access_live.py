'''Possessed-player walk from real station platform, open/close actual standard doors, all passenger/mail/cargo aisles.'''
import unreal as u,time,math,hashlib,traceback,os
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_StandardAccessTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0.;start=time.monotonic();handle=None;result='FAIL';hero=pc=lead=car=None;way=[];index=0;items=[]
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def action():assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,'IA_Interact',1.)
def tf():return car.get_actor_transform()
def pt(x,y,z=0):return u.MathLibrary.transform_location(tf(),V(x,y,z))
def local():return u.MathLibrary.inverse_transform_location(tf(),hero.get_actor_location())
def openstate():return bool(G(car,'standard_door_states')[door])
def travel():return G(G(lead,'motion'),'signed_travel_cm')
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE STANDARD ACCESS PHASE',phase,kind if car else '',local() if hero and car else None)
def move(t):
    a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<(1.3 if kind=='CompartmentCoach' else 8):return True
    hero.add_movement_input(d/dist,min(1.,dist/35.),True);return False
def follow():
    if way and move(way[0]):way.pop(0)
    return not way
def inside():
    P=local();assert 210<P.z<250 and G(G(hero,'character_movement'),'movement_mode')==u.MovementMode.MOVE_WALKING,(kind,P);print('HOE STANDARD ACCESS FLOOR PASS',kind,P)
def roof_ray(world):
    ignore=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if a!=car]
    h=u.SystemLibrary.line_trace_single(world,pt(0,0,550),pt(0,0,250),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    if isinstance(h,tuple):h=h[1]
    d=h.to_tuple() if h else None;assert d and d[0] and d[5].z>car.get_actor_location().z+330.,(kind,d)
    print('HOE STANDARD ACCESS SIMPLE ROOF HIT PASS',kind,d[5])
def select(now):
    global car,kind,door,dx,way
    kind,car=items[index];ps=list(G(car,'standard_parts'));door=next(i for i,p in enumerate(ps) if G(p,'pivot').y>0 and (('CargoDoor' in G(p,'mesh').get_name()) if kind=='MailCoach' else ('SlidingDoor' in G(p,'mesh').get_name()) if kind=='Boxcar' else ('_Door_' in G(p,'mesh').get_name() and G(p,'pivot').x<0)))
    dx=0 if kind in ('MailCoach','Boxcar') else G(ps[door],'pivot').x+45
    assert not openstate();way=[V(hero.get_actor_location().x,car.get_actor_location().y+260,0),pt(dx,260)];go(0,now)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,hero,pc,lead,car,way,index,items,initial,kind,door,dx
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before;print('HOE STANDARD ACCESS LIVE',result,'profile unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>240:raise RuntimeError('timeout '+str(phase)+' '+str(kind if car else ''))
        world=ue.get_game_world()
        if not world:return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase>=0 and now-mark>40:raise RuntimeError('phase timeout '+str(phase)+' '+str(kind if car else '')+' local '+str(local())+' way '+str(way))
        if phase==-1:
            if now<3:return
            hero=u.GameplayStatics.get_player_pawn(world,0);pc=u.GameplayStatics.get_player_controller(world,0);ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOEStandardRailVehicle'))
            if not hero or len(ls)!=1:return
            lead=ls[0];cars=list(G(lead,'consist_wagons'))
            if len(cars)<7:return
            items=[(k,next(a for a in cars if any(k in G(p,'mesh').get_name() for p in G(a,'standard_parts')))) for k in (tuple(os.environ['HOE_ACCESS_ONLY'].split(',')) if os.environ.get('HOE_ACCESS_ONLY') else ('DayCoach','CompartmentCoach','MailCoach','Boxcar'))]
            select(now)
        elif phase==0:
            if follow() and now-mark>.8:roof_ray(world);action();go(1,now)
        elif phase==1:
            if openstate():way=[pt(dx,180),pt(dx,130)];go(2,now)
            elif now-mark>4:raise AssertionError('door did not open')
        elif phase==2:
            if follow() and now-mark>.8:action();go(3,now)
        elif phase==3:
            if now-mark>.8:
                assert openstate(),'door closed on occupied doorway';print('HOE STANDARD ACCESS OBSTRUCTED CLOSE REFUSED',kind);way=([pt(dx,91),pt(dx+90,91)] if kind=='CompartmentCoach' else [pt(dx,90),pt(dx,35 if kind in ('MailCoach','Boxcar') else 10)]);go(4,now)
        elif phase==4:
            if follow():
                inside();initial=travel();assert lead.set_drive_command(.1,False);go(5,now)
        elif phase==5:
            if now-mark>1.:
                assert abs(travel()-initial)<.1,'train moved with standing occupant';print('HOE STANDARD ACCESS OCCUPIED DEPART REFUSED',kind);action();go(6,now)
        elif phase==6:
            if not openstate():
                if kind=='DayCoach':way=[pt(-800,0),pt(800,0),pt(-800,0),pt(dx,10)]
                elif kind=='CompartmentCoach':
                    way=[pt(-838,91)]
                    for i in range(7):
                        x=-785+i*260;way.extend([pt(x,91),pt(x,0),pt(x,91)])
                    way.extend([pt(dx+90,91)])
                elif kind=='MailCoach':way=[pt(0,0),pt(-300,0),pt(300,0),pt(dx,35)]
                else:way=[pt(0,0),pt(-300,0),pt(300,0),pt(dx,35)]
                go(7,now)
            elif now-mark>4:raise AssertionError('inside close failed')
        elif phase==7:
            if follow():inside();print('HOE STANDARD ACCESS FULL AISLE PASS',kind);action();go(8,now)
        elif phase==8:
            if openstate():way=([pt(dx,91),pt(dx,130),pt(dx,180),pt(dx,260)] if kind=='CompartmentCoach' else [pt(dx,90),pt(dx,130),pt(dx,180),pt(dx,260)]);go(9,now)
            elif now-mark>4:raise AssertionError('inside reopen failed')
        elif phase==9:
            if follow():
                assert local().y>235;print('HOE STANDARD ACCESS REAL EXIT PASS',kind,local());index+=1
                if index==len(items):finish(True)
                else:select(now)
    except Exception as e:print('HOE STANDARD ACCESS LIVE FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE STANDARD ACCESS LIVE START')