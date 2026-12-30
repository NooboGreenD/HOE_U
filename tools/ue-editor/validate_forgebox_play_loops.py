'''Actual possessed-player full laps of the clear southern and northern routes, with on-foot switch/turntable setup and actual action E. No test teleports.'''
import unreal as u,time,traceback,hashlib,math,json
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
ed=ue.get_editor_world();assert 'Forgebox_NarrowRailPlayTest' in ed.get_path_name()
# Exact baked graph for a readable schematic companion to the real elevated screenshot.
allactors=sub.get_all_level_actors();ednet=next(a for a in allactors if a.get_class().get_name()=='HOERailRouteNetwork');gr=G(ednet,'graph')
xyz=lambda v:[v.x/100,v.y/100,v.z/100]
segments=[{'id':str(G(a,'id')),'start':str(G(a,'start_node')),'end':str(G(a,'end_node')),'points':[xyz(G(p,'position')) for p in G(a,'samples')]} for a in G(gr,'segments')]
objects=[{'label':a.get_actor_label(),'position':xyz(a.get_actor_location())} for a in allactors if a.get_class().get_name() in ('HOERailTurnoutVisual','HOERailTurntablePrototype','HOERailVehiclePrototype','HOERailWagonPrototype')]
road=next(a for a in allactors if a.get_actor_label()=='Forgebox_Play_Road');rsp=G(road,'path_spline');roads=[xyz(rsp.get_location_at_distance_along_spline(rsp.get_spline_length()*i/100,u.SplineCoordinateSpace.WORLD)) for i in range(101)]
Path(r'E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_26_PlayGraph_20261229.json').write_text(json.dumps({'segments':segments,'objects':objects,'road':roads},ensure_ascii=False),encoding='utf-8')
print('HOE LOOP GRAPH EXPORT',len(segments),len(objects))
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence');shots=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Screenshots\WindowsEditor')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();phase=-3;mark=start;handle=None;result='FAIL';lead=hero=table=pc=net=west=east=None;trace=[];first=[];second=[];way=[];base='Forgebox_Integrated_Base';overview=set(p.name for p in shots.glob('HighresScreenshot*.png'))
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def action(prop,value=1.):assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,prop,value),prop
def m():return G(lead,'motion')
def speed():return G(m(),'speed_cm_s')
def d():return G(m(),'signed_travel_cm')
def seg():return str(G(G(m(),'cursor'),'segment_id'))
def state():return G(table,'state')
def p():return lead.get_actor_location()
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE LOOP PHASE',phase,now,p() if lead else None,speed() if lead else None,seg() if lead else None)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def move(t):
    a=hero.get_actor_location();v=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(v.x,v.y)
    if dist<12:return True
    hero.add_movement_input(v/dist,min(1.,dist/45.),True);return False

def follow():
    if not way:return True
    if move(way[0]):way.pop(0)
    return not way

def lever_pos(sw):return G(sw,'lever').get_world_location()
def switch_state(sw):return next(x for x in G(net,'switch_states') if G(x,'node')==G(sw,'junction_node'))
def switch_ready(sw):return not G(switch_state(sw),'switch_moving') and G(switch_state(sw),'selected_branch')==G(sw,'diverging_branch')
def start_lever_walk(sw):
    global way
    pt=lever_pos(sw);loc=hero.get_actor_location();side=-1 if pt.y<0 else 1
    # Walk around locomotive and rails via clear station ground; no teleports.
    away=side*350
    way=[V(loc.x,loc.y+(-180 if loc.y<0 else 180),0),V(p().x-600,loc.y+(-180 if loc.y<0 else 180),0),V(p().x-600,away,0),V(pt.x,away,0),V(pt.x,pt.y+side*100,0)]

def tick(dt):
    global phase,mark,lead,hero,table,handle,pc,net,west,east,way,first,second,trace,startd
    try:
        t=time.monotonic()
        if phase==-3:
            if t-mark>3:
                u.SystemLibrary.execute_console_command(ed,'HighResShot 1');print('HOE LOOP OVERVIEW SHOT');phase=-2;mark=t
            return
        if phase==-2:
            if t-mark>3:
                print('HOE LOOP OVERVIEW FILES',[p.name for p in shots.glob('HighresScreenshot*.png') if p.name not in overview]);level.editor_request_begin_play();phase=-1
            return
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before;print('HOE LOOP SESSION',result,'persistence unchanged',len(before),'main',first,'alternate',second);u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if t-start>350:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world or 'Forgebox_NarrowRailPlayTest' not in world.get_path_name():return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<3:return
            pc=u.GameplayStatics.get_player_controller(world,0);hero=u.GameplayStatics.get_player_pawn(world,0);ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailVehiclePrototype'));ts=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailTurntablePrototype'));ns=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailRouteNetwork'));sw=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailTurnoutVisual'))
            if not hero or len(ls)!=1 or len(ts)!=1 or len(ns)!=1 or len(sw)!=3:return
            lead=ls[0];table=ts[0];net=ns[0];west=next(a for a in sw if a.get_actor_label()=='Forgebox_Play_WestTurnout');east=next(a for a in sw if a.get_actor_label()=='Forgebox_Integrated_Turnout')
            assert lead.can_board_driver(hero);action('IA_Interact');go(10,now)
        elif phase==10:
            if G(lead,'driver')==hero:startd=d();go(0,now)
            elif now-mark>4:raise AssertionError('E did not board')
        elif phase in (0,1,20,21):
            assert G(lead,'driver')==hero
            if not trace or trace[-1]!=seg():trace.append(seg());print('HOE LOOP TRAVERSE',phase,seg(),p())
            if phase==0:
                if G(lead,'driver_notch')<4:action('IA_MoveForward')
                # Brake on west stem before base; 45km/h braking distance about 35m.
                if 'Forgebox_Play_LoopMainWest' in trace and str(G(west,'straight_branch')) in trace and p().x>-9500 and abs(p().y)<50:
                    action('IA_DebugSpawnBotSwarm');go(1,now)
            elif phase==1:
                if speed()<.01:
                    assert 'Forgebox_Play_LoopMainEast' in trace and 'Forgebox_Play_LoopMainWest' in trace and seg()==base,(trace,seg(),p())
                    first=list(trace);print('HOE MAIN LOOP PASS',d()-startd,p());action('IA_Interact');go(2,now)
            elif phase==20:
                if G(lead,'driver_notch')<3:action('IA_MoveForward')
                if 'Forgebox_Play_LoopBranch' in trace and str(G(west,'diverging_branch')) in trace and p().x>-8500 and abs(p().y)<50:
                    action('IA_DebugSpawnBotSwarm');go(21,now)
            elif phase==21:
                if speed()<.01:
                    assert 'Forgebox_Play_SouthConnector' in trace and 'Forgebox_Play_LoopBranch' in trace and seg()==base,(trace,seg(),p())
                    second=list(trace);print('HOE ALTERNATE LOOP PASS',d()-startd,p());finish(True)
        elif phase==2:
            if G(lead,'driver') is None:start_lever_walk(west);go(3,now)
            elif now-mark>5:raise AssertionError('E did not dismount')
        elif phase==3:
            if follow() and west.can_use_lever(hero):
                print('HOE WEST LEVER WALK PASS',hero.get_actor_location(),lever_pos(west));action('IA_Interact');go(4,now)
        elif phase==4:
            if switch_ready(west):
                print('HOE WEST E SWITCH PASS');pt=lever_pos(east);loc=hero.get_actor_location();side=-1 if pt.y<0 else 1;way=[V(loc.x,loc.y+(-240 if loc.y<0 else 240),0),V(p().x-650,loc.y+(-240 if loc.y<0 else 240),0),V(p().x-650,side*450,0),V(pt.x,side*450,0),V(pt.x,pt.y+side*100,0)];go(5,now)
            elif now-mark>8:raise AssertionError('West turnout did not switch')
        elif phase==5:
            if follow() and east.can_use_lever(hero):
                print('HOE EAST LEVER WALK PASS',hero.get_actor_location(),lever_pos(east));action('IA_Interact');go(6,now)
        elif phase==6:
            if switch_ready(east):
                print('HOE EAST E SWITCH PASS');loc=hero.get_actor_location();way=[V(loc.x,550,0),V(9350,550,0),V(9042,389,0)];go(7,now)
            elif now-mark>8:raise AssertionError('East turnout did not switch')
        elif phase==7:
            if follow() and table.can_use_console(hero):action('IA_Interact');go(8,now)
        elif phase==8:
            if G(pc,'show_mouse_cursor') and now-mark>1.5:
                assert u.HOEForgeboxRailAuthoring.test_focused_rail_console_key('Right');assert u.HOEForgeboxRailAuthoring.test_focused_rail_console_key('Enter');go(9,now)
            elif now-mark>5:raise AssertionError('Console E did not open')
        elif phase==9:
            if G(state(),'committed_index')==1 and not G(state(),'moving'):
                assert u.HOEForgeboxRailAuthoring.test_focused_rail_console_key('Escape');pt=lead.get_driver_entry_world();way=[V(9042,550,0),V(p().x-600,550,0),V(p().x-600,-310,0),V(pt.x,-310,0),pt];go(11,now)
            elif now-mark>14:raise AssertionError('Table not locked')
        elif phase==11:
            if follow() and lead.can_board_driver(hero):action('IA_Interact');go(19,now)
        elif phase==19:
            if G(lead,'driver')==hero:trace=[];startd=d();go(20,now)
            elif now-mark>4:raise AssertionError('E did not reboard')
    except Exception as e:print('HOE LOOP LIVE FAIL',repr(e),traceback.format_exc());finish(False)
sub.set_selected_level_actors([]);aim=V(-3000,0,0);cam=V(-3000,-3500,56000);u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));handle=u.register_slate_post_tick_callback(tick);print('HOE LOOP OVERVIEW START')
