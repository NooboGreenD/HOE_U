'''Possessed-player integrated route exercise: drive through turnout, park on table, use control, depart.''' 
import unreal as u,time,traceback,hashlib,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_NarrowRailPlayTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();phase=-1;mark=0;handle=None;result='FAIL';lead=hero=table=None;trace=[]
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def m():return G(lead,'motion')
def speed():return G(m(),'speed_cm_s')
def seg():return str(G(G(m(),'cursor'),'segment_id'))
def state():return G(table,'state')
def p():return lead.get_actor_location()
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE PLAY PHASE',phase,now,p() if lead else None,speed() if lead else None,seg() if lead else None)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def move(t):
    a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<12:return True
    hero.add_movement_input(d/dist,min(1.,dist/45.),True);return False

def tick(dt):
    global phase,mark,lead,hero,table,handle,tr,startpos,travel
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before
            print('HOE PLAY SESSION',result,'persistence unchanged',len(before),'segments',trace);u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>210:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world or 'Forgebox_NarrowRailPlayTest' not in world.get_path_name():return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<2:return
            hero=u.GameplayStatics.get_player_pawn(world,0);ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailVehiclePrototype'));ts=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailTurntablePrototype'))
            if not hero or len(ls)!=1 or len(ts)!=1:return
            lead=ls[0];table=ts[0];assert hero.get_class().get_name()=='HoeCharacter' and G(table,'binding_ready') and G(m(),'ready')
            assert lead.can_board_driver(hero),(hero.get_actor_location(),lead.get_driver_entry_world());hero.narrow_rail_interact(lead);assert G(lead,'driver')==hero
            lead.toggle_driver_view(hero);assert G(G(hero,'camera_boom'),'target_arm_length')==550.
            print('HOE PLAY ORBIT CAMERA PASS');u.SystemLibrary.execute_console_command(world,'Shot showui',u.GameplayStatics.get_player_controller(world,0))
            hero.narrow_rail_notch(1);go(0,now)
        elif phase in (0,1,2,3,7,8):
            assert G(lead,'driver')==hero
            if not trace or trace[-1]!=seg():trace.append(seg());print('HOE PLAY SEGMENT',seg(),p())
            if phase==0:
                if now-mark>.6 and G(lead,'driver_notch')<4:hero.narrow_rail_notch(1);mark=now
                if p().x>4600:hero.narrow_rail_aux(0);go(1,now)
            elif phase==1:
                if speed()<.01:
                    assert p().x<8650;hero.narrow_rail_notch(1);go(2,now)
            elif phase==2:
                if p().x>8655:hero.narrow_rail_aux(0);go(3,now)
            elif phase==3:
                if speed()<.01:
                    assert abs(p().x-table.get_actor_location().x)<55,(p(),table.get_actor_location());assert seg() in [str(x) for x in G(table,'deck_segments')]
                    travel=G(m(),'signed_travel_cm');hero.narrow_rail_interact(lead);assert G(lead,'driver') is None,(hero.get_actor_location(),lead.get_driver_entry_world())
                    print('HOE PLAY DECK PARK EXIT PASS',p(),hero.get_actor_location());go(4,now)
            elif phase==7:
                if p().y>600 or p().y<-600:
                    assert seg() in [str(x) for x in G(table,'approach_segments')];print('HOE PLAY TABLE DEPART PASS',p(),seg());hero.narrow_rail_aux(0);go(8,now)
            elif phase==8 and speed()<.01:finish(True)
        elif phase==4:
            console=table.get_console_world_position();loc=hero.get_actor_location()
            if table.can_use_console(hero):
                assert len(table.get_port_angles())==4;reason=str(table.get_index_block_reason(1));assert reason in ('None',''),reason
                hero.narrow_rail_table(table,1);assert G(state(),'moving');print('HOE PLAY INDEX REQUEST PASS',table.get_port_angles(),console,loc);go(5,now)
            elif now-mark>2:
                # Explicit test setup if the pit rim is not traversable: stand adjacent to the physical console.
                delta=console-table.get_actor_location();n=math.hypot(delta.x,delta.y);assert n>1
                dest=V(console.x+delta.x/n*100,console.y+delta.y/n*100,90)
                assert hero.set_actor_location(dest,False,True);print('HOE PLAY CONSOLE TEST SETUP TELEPORT',dest);mark=now
        elif phase==5:
            if G(state(),'moving'):
                assert speed()<.01 and abs(G(m(),'signed_travel_cm')-travel)<.05
            elif G(state(),'committed_index')==1:
                assert not G(state(),'fault');print('HOE PLAY INDEX LOCK PASS',p(),G(state(),'committed_angle_degrees'));go(6,now)
        elif phase==6:
            if lead.can_board_driver(hero):
                hero.narrow_rail_interact(lead);assert G(lead,'driver')==hero;hero.narrow_rail_notch(1);go(7,now)
            elif now-mark>2:
                pt=lead.get_driver_entry_world();assert hero.set_actor_location(V(pt.x,pt.y,90),False,True);print('HOE PLAY REMOUNT TEST SETUP TELEPORT',pt);mark=now
    except Exception as e:print('HOE PLAY LIVE FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE PLAY LIVE START')
