'''Actual possessed-character E/W/S/B/V/L/Space on independent standard railway/7-car train.'''
import unreal as u,time,hashlib,traceback,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_StandardSteamPlayTest' in ue.get_editor_world().get_path_name()
assert not level.is_in_play_in_editor()
# Correct only the duplicated test PlayerStart to face its measured boarding side.
import json
sign=json.loads(Path(r'E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_27_StandardArtImport.json').read_text())['y_sign']
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
ps=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='Forgebox_Play_Start')
yaw=90.*sign;loc=ps.get_actor_location()
edlead=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='Standard_Steam_232')
entry=edlead.get_driver_entry_world();startpos=V(entry.x,entry.y-sign*55,180.)
if abs((ps.get_actor_rotation().yaw-yaw+180.)%360.-180.)>.01 or u.MathLibrary.vector_distance(loc,startpos)>.1:
    ps.set_actor_rotation(u.Rotator(yaw=yaw),False)
    ps.set_actor_location(startpos,False,True)
    assert u.MathLibrary.vector_distance(ps.get_actor_location(),startpos)<.1
    assert level.save_current_level()
print('HOE STANDARD test PlayerStart exact',ps.get_actor_location(),ps.get_actor_rotation())
platform=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='Standard_Platform')
assert abs(platform.get_actor_location().y-(10550 if sign<0 else 11450))<.1,platform.get_actor_location()
sub.set_selected_level_actors([])
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
assert all(G(config,k)==x for k,x in zip(old,(False,False,'')))
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence');shots=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Screenshots\WindowsEditor')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-2;mark=time.monotonic();started=mark;handle=None;result='FAIL';lead=narrow=hero=pc=None;cars=[];tail=None
shots_before={p.name for p in shots.glob('ScreenShot*.png')}
def action(prop,value=1.):assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,prop,value),prop
def m():return G(lead,'motion')
def sp():return G(m(),'speed_cm_s')
def travel():return G(m(),'signed_travel_cm')
def seg():return str(G(G(m(),'cursor'),'segment_id'))
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE STANDARD PLAYER PHASE',phase,now,lead.get_actor_location() if lead else None,sp() if lead else None,seg() if lead else None,travel() if lead else None)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def move(t):
    a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<12:return True
    hero.add_movement_input(d/dist,min(1.,dist/45.),True);return False
def parts(a,role):
    return [(p,c) for p,c in zip(G(a,'standard_parts'),G(a,'standard_components')) if G(p,'role')==role]
def trace_pin(car,prop):
    return u.MathLibrary.transform_location(G(car,'visual').get_world_transform(),G(car,prop))
def check_wheels():
    global wheel_first
    world=ue.get_game_world()
    tracks=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor')) if G(a,'family')==u.HOEWorldSplineFamily.STANDARD_RAIL]
    assert len(tracks)==2
    ignore=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if a not in tracks]
    ray_count=0
    for a,count in [(lead,7)]+[(x,4) for x in cars]:
        ps=parts(a,u.HOEStandardRailRenderRole.WHEELSET);assert len(ps)==count,(a.get_name(),len(ps))
        for p,c in ps:
            h=c.get_world_location();r=G(p,'wheel_radius_cm')
            assert abs(h.z-(28.+r))<1.,(a.get_name(),h,r)
            if h.x>=18000:
                err=abs(math.hypot(h.x-18000,h.y-29000)-18000.)
            else:err=abs(h.y-11000.)
            assert err<12.,(a.get_name(),h,err)
            right=c.get_right_vector()
            for sign in (-1,1):
                tread=h+right*(75.25*sign)-V(0,0,r)
                hit=u.SystemLibrary.line_trace_single(world,tread+V(0,0,20),tread-V(0,0,20),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ignore,u.DrawDebugTrace.NONE,True)
                if isinstance(hit,tuple):hit=hit[1]
                data=hit.to_tuple() if hit else None
                assert data and data[0] and abs(data[5].z-tread.z)<.5,(a.get_name(),tread,data)
                ray_count+=1
    print('HOE STANDARD SEPARATE WHEELS CONTACT/POSITION PASS 7 lead +',4*len(cars),'actual tread rays',ray_count)
def screenshot(label,world):
    u.SystemLibrary.execute_console_command(world,'Shot showui',pc);print('HOE STANDARD SCREENSHOT',label)
def tick(dt):
    global phase,mark,lead,narrow,hero,pc,cars,tail,handle,target,returntarget,side,stop_dist,wheel_first
    try:
        if phase==-2:
            if time.monotonic()-mark<4:return
            u.SystemLibrary.execute_console_command(ue.get_editor_world(),'HighResShot 1')
            print('HOE STANDARD ACTUAL EDITOR OVERVIEW');go(-3,time.monotonic());return
        if phase==-3:
            if time.monotonic()-mark<3:return
            level.editor_request_begin_play();go(-1,time.monotonic());return
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert all(G(config,k)==x for k,x in old.items()) and hashes()==before
            actual=[x.name for x in shots.glob('ScreenShot*.png') if x.name not in shots_before]
            print('HOE STANDARD PLAYER SESSION',result,'profile files unchanged',len(before),'screenshots',actual)
            u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-started>300:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world or 'Forgebox_StandardSteamPlayTest' not in world.get_path_name():return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<2:return
            pc=u.GameplayStatics.get_player_controller(world,0);hero=u.GameplayStatics.get_player_pawn(world,0)
            ls=u.GameplayStatics.get_all_actors_of_class(world,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype'))
            if not hero or len(ls)!=2:return
            lead=next(x for x in ls if G(x,'standard_gauge_vehicle'));narrow=next(x for x in ls if not G(x,'standard_gauge_vehicle'))
            assert hero.get_class().get_name()=='HoeCharacter' and lead.validate_standard_rig() and G(m(),'ready') and G(G(narrow,'motion'),'ready')
            cars=list(G(lead,'consist_wagons'));assert len(cars)==7 and all(G(G(w,'state'),'ready') and w.validate_standard_rig() for w in cars)
            assert all(G(x,'visual').get_editor_property('static_mesh') is not None for x in cars+[lead])
            check_wheels()
            wheel_first=parts(lead,u.HOEStandardRailRenderRole.WHEELSET)[0][1].get_world_rotation()
            assert lead.can_board_driver(hero),(hero.get_actor_location(),lead.get_driver_entry_world())
            tail=cars[-1];joint=(trace_pin(cars[-2],'rear_link_pivot')+trace_pin(tail,'front_link_pivot'))*.5
            side=1. if hero.get_actor_location().y>11000 else -1.
            target=V(joint.x,11000+side*220.,0);returntarget=V(lead.get_driver_entry_world().x,11000+side*220.,0)
            go(0,now)
        elif phase==0:
            if move(target):
                assert lead.can_player_uncouple(hero,tail),(hero.get_actor_location(),target)
                action('IA_Interact');go(1,now)
        elif phase==1:
            if G(tail,'parked') and len(G(lead,'consist_wagons'))==6 and now-mark>.5:
                assert lead.can_player_couple(hero,tail)
                print('HOE STANDARD REAL E UNCOUPLE PASS');action('IA_Interact');go(2,now)
        elif phase==2:
            if not G(tail,'parked') and len(G(lead,'consist_wagons'))==7:
                print('HOE STANDARD REAL E RECOUPLE PASS');go(3,now)
        elif phase==3:
            if move(returntarget):
                assert lead.can_board_driver(hero),(hero.get_actor_location(),lead.get_driver_entry_world())
                action('IA_Interact');go(4,now)
        elif phase==4:
            if G(lead,'driver')==hero:
                cap=G(hero,'capsule_component');assert abs(cap.get_unscaled_capsule_radius()-22)<.05 and abs(cap.get_unscaled_capsule_half_height()-60)<.05
                print('HOE STANDARD REAL E BOARD PASS',hero.get_actor_location(),hero.get_actor_rotation())
                action('IA_DebugSpawnZones');go(5,now)
        elif phase==5:
            if abs(G(G(hero,'camera_boom'),'target_arm_length')-1800.)<.1 and now-mark>1.:
                cam=hero.get_components_by_class(u.CameraComponent)[0]
                assert u.MathLibrary.vector_distance(cam.get_world_location(),hero.get_actor_location())>1000.,cam.get_world_location()
                print('HOE STANDARD ACTUAL EXTERNAL ORBIT CAMERA',cam.get_world_location())
                screenshot('full-size orbit HUD',world);action('IA_DebugSpawnSurveyBeacon');go(6,now)
        elif phase==6:
            if G(lead,'driver_lantern') and now-mark>.5:
                assert G(lead,'driver_lantern_light').is_visible()
                assert G(lead,'driver_whistle_sound').get_name()=='SFX_StandardSteamWhistle_Double'
                print('HOE STANDARD HEADLAMP ACTION PASS, independent standard whistle asset loaded')
                action('IA_Jump');go(7,now)
        elif phase==7:
            if now-mark>.5:
                assert G(lead,'driver_whistle_sound') and not lead.request_driver_whistle(hero),'whistle action failed to establish cooldown'
                print('HOE STANDARD WHISTLE ACTION COOLDOWN PASS (audio not auditioned)')
                action('IA_MoveForward');go(8,now)
        elif phase==8:
            assert G(lead,'driver')==hero
            if now-mark>.8 and G(lead,'driver_notch')<4:action('IA_MoveForward');mark=now
            if travel()>5000 and now-mark>1.3 and G(lead,'driver_notch')==4:
                check_wheels()
                rotation=parts(lead,u.HOEStandardRailRenderRole.WHEELSET)[0][1].get_world_rotation()
                assert max(abs((getattr(rotation,k)-getattr(wheel_first,k)+180.)%360.-180.) for k in ('pitch','roll','yaw'))>1.
                print('HOE STANDARD WHEEL SPIN PASS',wheel_first,rotation)
                screenshot('moving full-size train HUD',world);go(9,now)
        elif phase==9:
            if seg()=='Standard_Curve' and lead.get_actor_location().x>18800:
                check_wheels();screenshot('full-size locomotive entered curve',world)
                print('HOE STANDARD PLAYER SEAM PASS',lead.get_actor_location(),sp())
                action('IA_DebugSpawnBotSwarm');go(10,now)
        elif phase==10:
            if sp()<.01:
                check_wheels();stop_dist=travel()
                assert seg()=='Standard_Curve' and stop_dist>22000
                action('IA_MoveForward',-1.);go(11,now)
        elif phase==11:
            if travel()<stop_dist-1200:
                assert G(m(),'reverse');action('IA_DebugSpawnBotSwarm');go(12,now)
        elif phase==12:
            if sp()<.01:
                assert travel()<stop_dist-1200 and G(G(narrow,'motion'),'speed_cm_s')<.01
                check_wheels();action('IA_Interact');go(13,now)
        elif phase==13 and G(lead,'driver') is None:
            cap=G(hero,'capsule_component');assert abs(cap.get_unscaled_capsule_radius()-35)<.1 and abs(cap.get_unscaled_capsule_half_height()-90)<.1
            print('HOE STANDARD ACTUAL PLAYER PASS E/W/S/B/V/L/Space, seven independent wagons; detach+reattach, curve contact, return standing capsule')
            finish(True)
    except Exception as e:
        u.log_error('HOE STANDARD PLAYER FAILURE '+repr(e)+' '+traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick)
