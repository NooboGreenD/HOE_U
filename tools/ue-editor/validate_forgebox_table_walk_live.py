'''Real EnhancedInput action route and focused Slate keyboard events; actual walking and train travel, no teleports.'''
import unreal as u,time,traceback,hashlib,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_NarrowRailPlayTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence');shots=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Screenshots\WindowsEditor')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();phase=-3;mark=start;handle=None;result='FAIL';lead=hero=table=pc=inp=None;trace=[];way=[];captured=set();shots_before={p.name for p in shots.glob('ScreenShot*.png')}
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
# Load all source UI assets; actual HUD and Slate load their own rooted textures via HoeUiArt.
assets=[]
for n in ('speed_dial','needle','power_plate','power_on','power_off','controls','console_B','bearing','platform','port_idle','port_active','port_target','button','button_ready','button_disabled'):
    a=u.load_asset('/Game/HOE/Art/UI/T_UI_Rail_'+n);assert a,n;assets.append(a);print('HOE UI ASSET',n,a.get_name(),G(a,'compression_settings'))
def sshot(label,world):
    if label in captured:return
    u.SystemLibrary.execute_console_command(world,'Shot showui',pc);captured.add(label);print('HOE UI SHOT',label)
def get_input(controller):
    cls=u.load_class(None,'/Script/EnhancedInput.EnhancedInputLocalPlayerSubsystem');errors=[]
    for f in (lambda:u.SubsystemBlueprintLibrary.get_local_player_sub_system_from_player_controller(controller,cls),lambda:u.SubsystemBlueprintLibrary.get_local_player_subsystem(controller,cls),lambda:u.get_local_player_subsystem(controller,cls),lambda:u.get_local_player_subsystem(controller.get_local_player(),cls)):
        try:
            obj=f()
            if obj:return obj
        except Exception as e:errors.append(str(e))
    raise RuntimeError('No EnhancedInput subsystem: '+str(errors))
def action(prop,value=1.):
    assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,prop,value),prop
def m():return G(lead,'motion')
def speed():return G(m(),'speed_cm_s')
def seg():return str(G(G(m(),'cursor'),'segment_id'))
def state():return G(table,'state')
def p():return lead.get_actor_location()
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE UI PHASE',phase,now,p() if lead else None,speed() if lead else None,seg() if lead else None)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def move(t):
    a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<12:return True
    hero.add_movement_input(d/dist,min(1.,dist/45.),True);return False

def follow():
    if not way:return True
    if move(way[0]):way.pop(0)
    return not way

def ix(key):return u.HOEForgeboxRailAuthoring.test_focused_rail_console_key(key)
def tick(dt):
    global phase,mark,lead,hero,table,handle,pc,inp,starttravel,travel,way,look_before
    try:
        if phase==-3:
            if time.monotonic()-mark>3:
                u.SystemLibrary.execute_console_command(ue.get_editor_world(),'HighResShot 1');print('HOE UI FINAL OVERVIEW SHOT');phase=-2;mark=time.monotonic()
            return
        if phase==-2:
            if time.monotonic()-mark>3:level.editor_request_begin_play();phase=-1;print('HOE UI LIVE START')
            return
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before
            print('HOE UI SESSION',result,'persistence unchanged',len(before),'segments',trace,'screenshots',[p.name for p in shots.glob('ScreenShot*.png') if p.name not in shots_before]);u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>270:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world or 'Forgebox_NarrowRailPlayTest' not in world.get_path_name():return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<3:return
            pc=u.GameplayStatics.get_player_controller(world,0);hero=u.GameplayStatics.get_player_pawn(world,0);ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailVehiclePrototype'));ts=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailTurntablePrototype'))
            if not hero or len(ls)!=1 or len(ts)!=1:return
            lead=ls[0];table=ts[0];assert hero.get_class().get_name()=='HoeCharacter' and G(table,'binding_ready') and G(m(),'ready')
            print('HOE UI ENHANCED INPUT editor-only injection through existing local player subsystem')
            assert lead.can_board_driver(hero);action('IA_Interact');go(10,now)
        elif phase==10:
            if G(lead,'driver')==hero:
                print('HOE UI E BOARD PASS');action('IA_DebugSpawnZones');go(11,now)
            elif now-mark>3:raise AssertionError('E did not board')
        elif phase==11:
            if G(G(hero,'camera_boom'),'target_arm_length')==550.:
                print('HOE UI V ORBIT PASS');look_before=pc.get_control_rotation();hero.add_controller_yaw_input(24.);hero.add_controller_pitch_input(5.);go(110,now)
            elif now-mark>3:raise AssertionError('V did not switch camera')
        elif phase==110:
            rot=pc.get_control_rotation();delta=abs((rot.yaw-look_before.yaw+180)%360-180)
            if delta>3:
                print('HOE UI FREE LOOK PASS',look_before,rot);pc.set_control_rotation(look_before);action('IA_DebugSpawnSurveyBeacon');go(12,now)
            elif now-mark>2:raise AssertionError(('free look did not update',look_before,rot))
        elif phase==12:
            if G(lead,'driver_lantern'):
                action('IA_Jump');go(121,now)
            elif now-mark>3:raise AssertionError('L did not turn lantern on')
        elif phase==121:
            if now-mark>.15:
                assert G(lead,'driver_whistle_sound') and not lead.request_driver_whistle(hero),'Space did not engage whistle cooldown'
                print('HOE UI SPACE WHISTLE PASS');go(0,now)
        elif phase in (0,1,2,3,7,8):
            assert G(lead,'driver')==hero
            if not trace or trace[-1]!=seg():trace.append(seg());print('HOE UI SEGMENT',seg(),p())
            if phase==0:
                if G(lead,'driver_notch')<4:action('IA_MoveForward')
                if speed()>=500: sshot('HUD_speed',world)
                if speed()>=1249: sshot('HUD_45kmh',world)
                if p().x>4600:action('IA_DebugSpawnBotSwarm');go(1,now)
            elif phase==1:
                if speed()<.01:
                    assert p().x<8650;action('IA_MoveForward');go(2,now)
                elif now-mark>.5 and G(lead,'driver_notch')!=0:raise AssertionError('B did not brake')
            elif phase==2:
                if p().x>8655:action('IA_DebugSpawnBotSwarm');go(3,now)
            elif phase==3:
                if speed()<.01:
                    assert abs(p().x-table.get_actor_location().x)<55,(p(),table.get_actor_location());assert seg() in [str(x) for x in G(table,'deck_segments')]
                    travel=G(m(),'signed_travel_cm');action('IA_Interact');go(13,now)
            elif phase==7:
                if p().y<-600:
                    assert seg() in [str(x) for x in G(table,'approach_segments')];print('HOE UI TABLE DEPART PASS',p(),seg());action('IA_DebugSpawnBotSwarm');go(8,now)
            elif phase==8 and speed()<.01:finish(True)
        elif phase==13:
            if G(lead,'driver') is None:
                assert table.has_walkable_disk() and str(table.get_index_block_reason(1))=='People',(hero.get_actor_location(),table.get_index_block_reason(1))
                print('HOE WALKABLE DISK E EXIT PASS',hero.get_actor_location())
                way=[V(8435,-150,0),V(8435,150,0),V(8965,150,0),V(8965,-150,0),V(8560,-150,0)];go(130,now)
            elif now-mark>3:raise AssertionError('E did not exit at deck')
        elif phase==130:
            if way and move(way[0]):
                loc=hero.get_actor_location();hit=u.SystemLibrary.line_trace_single(world,loc,loc-V(0,0,180),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero,lead],u.DrawDebugTrace.NONE,True)
                if isinstance(hit,tuple):hit=hit[1]
                data=hit.to_tuple() if hit else None
                assert data and data[0] and data[5].z>-1 and data[5].z<18,(loc,data)
                assert G(G(hero,'character_movement'),'movement_mode')==u.MovementMode.MOVE_WALKING,loc
                assert str(table.get_index_block_reason(1))=='People',loc
                print('HOE WALKABLE DISK CHECKPOINT',loc,data[5]);way.pop(0)
            if not way:
                print('HOE WALKABLE DISK FULL LOOP PASS');way=[V(8380,-560,0),V(9340,-560,0),V(9340,550,0),V(9042,389,0)];go(4,now)
        elif phase==4:
            if follow() and table.can_use_console(hero):
                print('HOE UI WALK CONSOLE PASS',hero.get_actor_location());assert len(table.get_port_angles())==4;action('IA_Interact');go(14,now)
        elif phase==14:
            if G(pc,'show_mouse_cursor') and now-mark>1.5:
                sshot('Console_initial',world);go(141,now)
            elif now-mark>5:raise AssertionError('E did not open console')
        elif phase==141:
            if now-mark>.6:assert ix('Right'),'Console right not handled';go(15,now)
        elif phase==15:
            if now-mark>1.5:
                sshot('Console_selected',world);go(151,now)
        elif phase==151:
            if now-mark>.6:assert ix('Enter'),'Console Enter not handled';go(16,now)
        elif phase==16:
            if G(state(),'moving'):
                assert G(state(),'target_index')==1;print('HOE UI ACTUAL SLATE APPLY PASS');go(5,now)
            elif now-mark>5:raise AssertionError('Apply did not rotate')
        elif phase==5:
            if G(state(),'moving'):
                assert speed()<.01 and abs(G(m(),'signed_travel_cm')-travel)<.05
                if now-mark>2.5:sshot('Console_rotating',world)
            elif G(state(),'committed_index')==1:
                assert not G(state(),'fault');print('HOE UI INDEX LOCK PASS',p(),G(state(),'committed_angle_degrees'));go(17,now)
        elif phase==17:
            if now-mark>1.5:
                sshot('Console_locked',world);go(171,now)
        elif phase==171:
            if now-mark>.6:assert ix('Escape'),'Console close not handled';go(18,now)
        elif phase==18:
            if not G(pc,'show_mouse_cursor'):
                pt=lead.get_driver_entry_world();way=[V(9042,550,0),V(8160,550,0),V(8160,315,0),pt];go(6,now)
            elif now-mark>4:raise AssertionError('Esc did not close')
        elif phase==6:
            if follow() and lead.can_board_driver(hero):
                print('HOE UI WALK REMOUNT PASS',hero.get_actor_location());action('IA_Interact');go(19,now)
        elif phase==19:
            if G(lead,'driver')==hero:action('IA_MoveForward');go(7,now)
            elif now-mark>4:raise AssertionError('E did not remount')
    except Exception as e:print('HOE UI LIVE FAIL',repr(e),traceback.format_exc());finish(False)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);sub.set_selected_level_actors([]);aim=V(-3000,0,0);cam=V(-3000,-1200,26000);u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));handle=u.register_slate_post_tick_callback(tick);print('HOE UI FINAL OVERVIEW START')
