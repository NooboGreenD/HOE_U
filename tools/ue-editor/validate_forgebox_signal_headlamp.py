'''Actual PIE signal component states and standard clock-driven/manual headlamp; no global time changes.'''
import unreal as u,time,hashlib,traceback,datetime
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
path=ue.get_editor_world().get_path_name();narrow='Forgebox_NarrowRailPlayTest' in path
assert narrow or 'Forgebox_StandardTurnoutPlayTest' in path
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0.;start=time.monotonic();handle=None;result='FAIL';hero=pc=lead=sw=None
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def action(x):assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,x,1.)
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE SIGNAL LAMP PHASE',phase)
def signs(expected):
    parts=sorted([x for x in sw.get_components_by_class(u.TextRenderComponent) if x.get_name().startswith('ProtectionSign')],key=lambda x:x.get_name())
    assert len(parts)==3,[(x.get_name(),G(x,'text')) for x in parts]
    actual=[]
    for p in parts:
        text=str(G(p,'text'));color=G(p,'text_render_color');actual.append('GO' in text);assert ('22m' if narrow else '35m') in text and ((color.g>color.r) if 'GO' in text else (color.r>color.g)),(text,color)
    assert actual==expected,(actual,expected);print('HOE SIGNAL ACTUAL COLORS PASS',actual,sw.get_lever_status())
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,hero,pc,lead,sw,network,token,next_diverge
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before;print('HOE SIGNAL LAMP LIVE',result,'profile unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>100:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world:return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<4:return
            hero=u.GameplayStatics.get_player_pawn(world,0);pc=u.GameplayStatics.get_player_controller(world,0)
            ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailVehiclePrototype' if narrow else 'HOEStandardRailVehicle'));ss=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailTurnoutVisual' if narrow else 'HOEStandardRailTurnout'))
            if not hero or len(ls)!=1 or not ss:return
            lead=ls[0];sw=next((x for x in ss if str(x.get_lever_status())=='Ready'),None)
            if not sw:return
            network=G(sw,'route_network');token='ManualQA_ReadOnlyStatus';initial_diverge=G(sw,'visual_alpha')>.5;next_diverge=not initial_diverge
            if narrow:
                for x in ss:
                    assert G(x,'classic_frog').is_visible() and G(x,'classic_frog').get_editor_property('static_mesh') and not G(x,'crossing').is_visible()
                print('HOE SIGNAL NARROW ACTUAL FIXED FROGS PASS',len(ss))
            signs([True,not initial_diverge,initial_diverge]);assert sw.request_switch(next_diverge);go(0,now)
        elif phase==0:
            if now-mark>.3:assert str(sw.get_lever_status())=='Moving';signs([False,False,False]);go(1,now)
        elif phase==1:
            if str(sw.get_lever_status())=='Ready':go(11,now)
        elif phase==11:
            # Refresh runs before actuator commit; the first Ready frame may
            # safely remain all-red. Allow normal runtime tick propagation.
            if now-mark>.25:
                signs([True,not next_diverge,next_diverge]);assert network.set_junction_occupied(G(sw,'junction_node'),token,True);go(2,now)
        elif phase==2:
            if now-mark>.3:
                assert str(sw.get_lever_status())=='Occupied';signs([True,not next_diverge,next_diverge]);assert not sw.request_switch(not next_diverge);assert network.set_junction_occupied(G(sw,'junction_node'),token,False);go(3,now)
        elif phase==3:
            if now-mark>.3:
                assert str(sw.get_lever_status())=='Ready'
                if narrow:finish(True)
                else:assert lead.can_board_driver(hero);action('IA_Interact');go(4,now)
        elif phase==4:
            if G(lead,'driver')==hero:
                assert 'AUTO' in str(G(lead,'headlamp_mode')).upper()
                clocks=u.GameplayStatics.get_all_actors_of_class(world,u.load_class(None,'/Script/HOE.HoeWorldClock'));assert len(clocks)==1,'world clock absent'
                clock=clocks[0]
                try:
                    hour=((G(clock,'AnchorDays')+(now-G(clock,'AnchorSeconds'))*G(clock,'DaysPerSecond'))%1.)*24.
                except Exception as e:
                    # Some UE Python versions hide private replicated UPROPERTY.
                    # AHoeWorldClock::BeginPlay uses UTC epoch or StartHour; read
                    # that exact config, without broadcasting any time changes.
                    daysec=max(1.,float(G(config,'DayLengthMinutes')))*60.
                    sh=float(G(config,'StartHour'))
                    hour=(sh+now*24./daysec)%24. if sh>=0. else (((time.time()-datetime.datetime(2026,12,1,tzinfo=datetime.timezone.utc).timestamp())/daysec)%1.)*24.
                    print('HOE LAMP CLOCK READONLY FORMULA FALLBACK',repr(e),hour)
                if hour>=19 or hour<6.5:assert G(lead,'driver_lantern'),hour
                elif 7<=hour<18.5:assert not G(lead,'driver_lantern'),hour
                print('HOE LAMP ACTUAL CLOCK AUTO PASS',hour,G(lead,'driver_lantern'));action('IA_DebugSpawnSurveyBeacon');go(5,now)
        elif phase==5:
            if now-mark>.8:assert G(lead,'driver_lantern') and 'FORCE_ON' in str(G(lead,'headlamp_mode')).upper();action('IA_DebugSpawnSurveyBeacon');go(6,now)
        elif phase==6:
            if now-mark>.8:assert not G(lead,'driver_lantern') and 'FORCE_OFF' in str(G(lead,'headlamp_mode')).upper();action('IA_DebugSpawnSurveyBeacon');go(7,now)
        elif phase==7:
            if now-mark>.8:assert 'AUTO' in str(G(lead,'headlamp_mode')).upper();print('HOE LAMP ACTUAL OVERRIDE CYCLE PASS',G(lead,'driver_lantern'));finish(True)
    except Exception as e:print('HOE SIGNAL LAMP LIVE FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE SIGNAL LAMP LIVE START')