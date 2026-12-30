'''Actual possessed AHoeCharacter PIE, using the same callable entrypoints as W/S/B/E/Space/L.'''
import unreal as u,time,traceback,hashlib
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_NarrowRailDriveTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''}
old={}
for k,x in props.items():
    old[k]=G(config,k);config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes()
u.EditorPythonScripting.set_keep_python_script_alive(True)
started=time.monotonic();phase=-1;mark=None;handle=None;result='FAIL'
v=hero=blocker=None
cls=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype')
def motion():return G(v,'motion')
def d():return G(motion(),'signed_travel_cm')
def speed():return G(motion(),'speed_cm_s')
def notch():return G(v,'driver_notch')
def entry():
    visual=G(v,'visual')
    return u.MathLibrary.transform_location(visual.get_world_transform(),G(v,'driver_entry'))
def cap():return G(hero,'capsule_component')
def pos():return hero.get_actor_location()
def attached():
    assert G(v,'driver')==hero and hero.get_attach_parent_actor()==v
    assert abs(cap().get_unscaled_capsule_radius()-22.)<.01 and abs(cap().get_unscaled_capsule_half_height()-60.)<.01
    assert hero.get_actor_location().z>v.get_actor_location().z+100
def go(n,world):
    global phase,mark
    phase=n;mark=u.GameplayStatics.get_time_seconds(world);print('HOE DRIVER PHASE',phase,mark,d() if v else None,speed() if v else None)
def finish(ok):
    global result,phase
    result='PASS' if ok else 'FAIL';phase=99
    if level.is_in_play_in_editor():level.editor_request_end_play()
def restore():
    global phase,handle
    assert not level.is_in_play_in_editor()
    for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    assert hashes()==before,'Persistence changed'
    print('HOE DRIVER SESSION',result,'persistence unchanged',len(before))
    u.unregister_slate_post_tick_callback(handle);handle=None;phase=100;u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
    global phase,mark,v,hero,blocker,result,full_travel,reverse_start,block_x
    try:
        if phase==99:
            if not level.is_in_play_in_editor():restore()
            return
        if time.monotonic()-started>180:raise RuntimeError('driver timeout phase '+str(phase))
        world=ue.get_game_world()
        if not world or 'Forgebox_NarrowRailDriveTest' not in world.get_path_name():return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<2:return
            hero=u.GameplayStatics.get_player_pawn(world,0)
            vs=u.GameplayStatics.get_all_actors_of_class(world,cls)
            if not hero or len(vs)!=1:return
            v=vs[0]
            assert hero.get_class().get_name()=='HoeCharacter' and v.has_authority() and hero.has_authority(),hero
            blocker=next(a for a in u.GameplayStatics.get_all_actors_of_class(world,u.StaticMeshActor) if a.get_actor_label()=='Forgebox_Driver_Blocker')
            assert G(motion(),'ready') and speed()<.01 and G(v,'player_drive_enabled')
            assert abs(cap().get_unscaled_capsule_radius()-35)<.01 and abs(cap().get_unscaled_capsule_half_height()-90)<.01
            print('HOE DRIVER PAWN',pos(),'vehicle',v.get_actor_location(),'entry',entry(),'mode',G(G(hero,'character_movement'),'movement_mode'))
            assert not v.request_driver_notch(None,1) and not v.request_driver_board(None) and not v.request_driver_exit(None)
            assert v.can_board_driver(hero),'Position or grounding invalid'
            hero.narrow_rail_interact(v);attached()
            assert G(G(hero,'camera_boom'),'target_arm_length')==12.
            print('HOE DRIVER BOARD PASS',pos(),cap().get_unscaled_capsule_radius(),cap().get_unscaled_capsule_half_height())
            hero.narrow_rail_notch(99);assert notch()==0
            hero.narrow_rail_aux(1);assert not v.request_driver_whistle(hero) # cooldown proves hero RPC was accepted
            hero.narrow_rail_aux(2);assert G(v,'driver_lantern')
            assert G(G(v,'driver_lantern_light'),'visible')
            hero.narrow_rail_aux(2);assert not G(v,'driver_lantern')
            hero.narrow_rail_notch(1);assert notch()==1
            go(0,world)
        elif phase==0:
            attached()
            if now-mark>.40:
                if notch()<4:hero.narrow_rail_notch(1);mark=now
                else:go(1,world)
        elif phase==1:
            attached()
            if speed()>=1249.5:
                assert notch()==4 and d()>5000 and not G(motion(),'reverse')
                full_travel=d();print('HOE DRIVER 45KMH PASS',speed(),full_travel)
                # Same E RPC as interact: stop first, stay seated while rolling.
                hero.narrow_rail_interact(v);attached();assert notch()==0
                go(2,world)
        elif phase==2:
            attached()
            if speed()<.01:
                assert d()>full_travel
                reverse_start=d();hero.narrow_rail_notch(-1);assert notch()==-1
                go(3,world)
        elif phase==3:
            attached()
            if speed()>100 and d()<reverse_start-50:
                assert G(motion(),'reverse')
                print('HOE DRIVER REVERSE PASS',speed(),d(),reverse_start)
                hero.narrow_rail_aux(0);assert notch()==0
                go(4,world)
        elif phase==4:
            attached()
            if speed()<.01:
                # A movable blocking cube intersects the leading housing before further reverse travel.
                loc=v.get_actor_location();block_x=loc.x-390
                assert blocker.set_actor_location(V(block_x,loc.y,loc.z+140),False,True)
                reverse_start=d();hero.narrow_rail_notch(-1);assert notch()==-1
                go(5,world)
        elif phase==5:
            attached()
            if speed()<.01 and notch()==0 and now-mark>1.:
                assert reverse_start-d()>5 and v.get_actor_location().x>block_x+200
                print('HOE DRIVER OBSTRUCTION PASS',v.get_actor_location(),block_x,reverse_start-d())
                # Exit is blocked on open side; standing capsule cannot be reinstated there.
                pt=entry();assert blocker.set_actor_location(V(pt.x,pt.y,v.get_actor_location().z+90),False,True)
                go(6,world)
        elif phase==6:
            if now-mark>.6:
                hero.narrow_rail_interact(v);attached()
                print('HOE DRIVER BLOCKED EXIT PASS',pos())
                assert blocker.set_actor_location(V(12500,1200,100),False,True)
                go(7,world)
        elif phase==7:
            if now-mark>.8:
                hero.narrow_rail_interact(v)
                assert G(v,'driver') is None and hero.get_attach_parent_actor() is None
                assert abs(cap().get_unscaled_capsule_radius()-35)<.01 and abs(cap().get_unscaled_capsule_half_height()-90)<.01
                assert G(G(hero,'camera_boom'),'target_arm_length')==220.
                assert speed()<.01 and notch()==0
                print('HOE DRIVER EXIT PASS',pos(),d(),speed(),G(G(hero,'character_movement'),'movement_mode'))
                go(8,world)
        elif phase==8:
            if now-mark>.5:
                assert G(hero,'character_movement').is_moving_on_ground() and v.can_board_driver(hero)
                hero.narrow_rail_interact(v);attached()
                print('HOE DRIVER REBOARD PASS',pos());finish(True)
    except Exception as e:
        print('HOE DRIVER LIVE FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play();print('HOE DRIVER PLAY START')
