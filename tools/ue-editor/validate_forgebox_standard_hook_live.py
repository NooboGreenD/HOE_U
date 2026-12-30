'''Actual existing PullHook input from station platform to standard coach roof; no profile/time changes.'''
import unreal as u,time,math,hashlib,traceback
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
phase=-1;mark=0.;start=time.monotonic();handle=None;result='FAIL';hero=pc=car=roof=cam=None;last_aim=None;candidates=[];index=0;max_z=0.;claw_point=None
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def pt(x,y,z=0):return u.MathLibrary.transform_location(car.get_actor_transform(),V(x,y,z))
def local(p):return u.MathLibrary.inverse_transform_location(car.get_actor_transform(),p)
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE HOOK PHASE',phase,local(hero.get_actor_location()) if hero and car else None)
def move(t):
    a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<5:return True
    hero.add_movement_input(d/dist,min(1.,dist/35.),True);return False
def use_hook():
    if u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,'IA_UseResonanceTool',1.):
        print('HOE HOOK REAL ENHANCED INPUT INJECTED guarded editor helper');return
    # This is not a rail action: the rail test helper intentionally whitelists
    # only E and cab actions. Inject the existing character action through the
    # public EnhancedInput subsystem, without changing C++ or bypassing hook RPC.
    a=u.find_object(hero,'IA_UseResonanceTool') or u.find_object(None,hero.get_path_name()+'.IA_UseResonanceTool')
    assert a and isinstance(a,u.InputAction),('missing existing input action',hero.get_path_name(),a)
    cls=u.load_class(None,'/Script/EnhancedInput.EnhancedInputLocalPlayerSubsystem');errors=[]
    for f in (lambda:u.SubsystemBlueprintLibrary.get_local_player_sub_system_from_player_controller(pc,cls),lambda:u.SubsystemBlueprintLibrary.get_local_player_subsystem(pc,cls),lambda:u.get_local_player_subsystem(pc,cls),lambda:u.get_local_player_subsystem(pc.get_local_player(),cls)):
        try:
            inp=f()
            if inp:
                inp.inject_input_vector_for_action(a,V(1,0,0),[],[]);print('HOE HOOK REAL ENHANCED INPUT INJECTED',a.get_path_name());return
        except Exception as e:errors.append(str(e))
    raise RuntimeError('No EnhancedInput public injection '+str(errors))
def claw():
    for c in hero.get_components_by_class(u.StaticMeshComponent):
        m=G(c,'static_mesh')
        if m and 'SM_Gear_HookClaw' in m.get_name() and c.is_visible():return c
    return None
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def trace(world):
    origin=cam.get_world_location();d=cam.get_forward_vector();delta=hero.get_actor_location()-origin;a=origin+d*max(0.,delta.x*d.x+delta.y*d.y+delta.z*d.z+40.);b=a+d*1850.
    h=u.SystemLibrary.line_trace_single(world,a,b,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero],u.DrawDebugTrace.NONE,True)
    if isinstance(h,tuple):h=h[1]
    return h.to_tuple() if h else None
def tick(dt):
    global phase,mark,hero,pc,car,roof,cam,candidates,index,last_aim,initial_z,max_z,claw_point
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before;print('HOE HOOK LIVE',result,'profile unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>100:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world:return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<3:return
            hero=u.GameplayStatics.get_player_pawn(world,0);pc=u.GameplayStatics.get_player_controller(world,0);ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOEStandardRailVehicle'))
            if not hero or len(ls)!=1:return
            cars=list(G(ls[0],'consist_wagons'))
            if len(cars)<7:return
            car=next(a for a in cars if any('DayCoach' in G(p,'mesh').get_name() for p in G(a,'standard_parts')));roof=next(c for c in car.get_components_by_class(u.StaticMeshComponent) if G(c,'static_mesh') and G(c,'static_mesh').get_name()=='SM_StdDayCoach_Roof');cam=hero.get_components_by_class(u.CameraComponent)[0]
            candidates=[pt(0,y,z) for y,z in ((135,410),(120,410),(100,420),(70,430),(145,405),(0,440),(135,395))];go(0,now)
        elif phase==0:
            if move(pt(0,260)):initial_z=hero.get_actor_location().z;max_z=initial_z;go(1,now)
        elif phase==1:
            target=candidates[index];pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_world_location(),target))
            if now-mark>.35:
                d=trace(world)
                if d and d[0] and d[9]==car and d[10]==roof:
                    last_aim=d[5];print('HOE HOOK CAMERA ACTUAL ROOF TRACE PASS',local(last_aim));use_hook();go(2,now)
                elif now-mark>1.2:
                    index+=1
                    if index>=len(candidates):raise AssertionError(('cannot aim camera at actual roof',[(d[9].get_name() if d and d[0] and d[9] else None)]))
                    mark=now
        elif phase==2:
            c=claw()
            if c and now-mark>.18: # existing projectile HookFlySeconds=.12; never sample hand-to-anchor flight
                claw_point=c.get_world_location();q=local(claw_point)
                assert abs(q.x)<150 and abs(q.y)<170 and 350<q.z<460,(q,local(last_aim))
                assert u.MathLibrary.vector_distance(claw_point,last_aim)<35.,(claw_point,last_aim)
                verify=u.SystemLibrary.line_trace_single(world,claw_point+V(0,0,50),claw_point-V(0,0,50),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero],u.DrawDebugTrace.NONE,True)
                if isinstance(verify,tuple):verify=verify[1]
                hit=verify.to_tuple() if verify else None
                assert hit and hit[0] and hit[9]==car and hit[10]==roof and u.MathLibrary.vector_distance(hit[5],claw_point)<5.,('claw not on actual roof surface',q,hit)
                print('HOE HOOK REAL CLAW ANCHORED ON COACH ROOF PASS',q);go(3,now)
            elif now-mark>3:raise AssertionError('actual PullHook input did not attach')
        elif phase==3:
            max_z=max(max_z,hero.get_actor_location().z)
            if max_z-initial_z>80 and (not claw() or now-mark>4):
                print('HOE HOOK REAL BODY PULL PASS',max_z-initial_z,'final local',local(hero.get_actor_location()));finish(True)
            elif now-mark>8:raise AssertionError(('hook anchored but failed body pull',max_z-initial_z,local(hero.get_actor_location())))
    except Exception as e:print('HOE HOOK LIVE FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE HOOK LIVE START')