'''Actual possessed-player full-size turnout: both directions, physical lever E, occupancy lock and wheel contact.'''
import unreal as u,time,traceback,hashlib,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert 'Forgebox_StandardTurnoutPlayTest' in ue.get_editor_world().get_path_name();sub.set_selected_level_actors([])
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
assert all(G(config,k)==x for k,x in zip(old,(False,False,'')))
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence');shots=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Screenshots\WindowsEditor')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();snap0={p.name for p in shots.glob('ScreenShot*.png')};u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0;started=time.monotonic();handle=None;result='FAIL';hero=pc=lead=turn=net=narrow=None;cars=[];checked=set();locks=set()
def act(n,value=1.):assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,n,value),n
def m():return G(lead,'motion')
def speed():return G(m(),'speed_cm_s')
def cur():return G(m(),'cursor')
def seg():return str(G(cur(),'segment_id'))
def dist():return G(cur(),'distance_cm')
def state():return next(x for x in G(net,'switch_states') if G(x,'node')==G(turn,'junction_node'))
def occupied():return G(state(),'occupied_consists')>0
def go(i,t):
 global phase,mark
 phase=i;mark=t;print('HOE STANDARD TURNOUT LIVE PHASE',phase,round(t,2),seg() if lead else '',round(dist(),2) if lead else 0,round(speed(),2) if lead else 0)
def finish(ok):
 global phase,result
 phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def move(t):
 a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
 if dist<12:return True
 hero.add_movement_input(d/dist,min(1.,dist/45.),True);return False

def check_wheels(tag):
 if tag in checked:return
 w=ue.get_game_world();tracks=[x for x in u.GameplayStatics.get_all_actors_of_class(w,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor')) if G(x,'family')==u.HOEWorldSplineFamily.STANDARD_RAIL]
 ignore=[x for x in u.GameplayStatics.get_all_actors_of_class(w,u.Actor) if x not in tracks and x!=turn]
 n=0
 for a,count in [(lead,7)]+[(x,4) for x in cars]:
  ps=[(p,c) for p,c in zip(G(a,'standard_parts'),G(a,'standard_components')) if G(p,'role')==u.HOEStandardRailRenderRole.WHEELSET];assert len(ps)==count
  for p,c in ps:
   h=c.get_world_location();r=G(p,'wheel_radius_cm');assert abs(h.z-(28.+r))<1.,(tag,a.get_name(),h,r)
   right=c.get_right_vector()
   for sign in (-1,1):
    found=False
    # The measured frog/points intentionally have narrow center gaps; a full-width tread still finds head support.
    for dy in (0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6):
     tread=h+right*(75.25*sign+dy)-V(0,0,r)
     hit=u.SystemLibrary.line_trace_single(w,tread+V(0,0,20),tread-V(0,0,20),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ignore,u.DrawDebugTrace.NONE,True)
     if isinstance(hit,tuple):hit=hit[1]
     data=hit.to_tuple() if hit else None
     if data and data[0] and abs(data[5].z-tread.z)<.5:found=True;break
    assert found,(tag,a.get_name(),h,sign)
    n+=1
 checked.add(tag);print('HOE STANDARD TURNOUT ACTUAL WHEEL TREAD SUPPORT PASS',tag,n)
def drive_notch(t,reverse=False):
 global mark
 if now-mark>.85 and abs(G(lead,'driver_notch'))<2:
  act('IA_MoveForward',-1. if reverse else 1.);mark=t

def tick(dt):
 global hero,pc,lead,turn,net,narrow,phase,mark,handle,cars,main,siding,stem,lever_target,entry_target,now,mid_seen
 try:
  if phase==99:
   if level.is_in_play_in_editor():return
   for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
   assert hashes()==before and all(G(config,k)==v for k,v in old.items())
   print('HOE STANDARD TURNOUT LIVE SESSION',result,'profile unchanged',len(before),'screenshots',[p.name for p in shots.glob('ScreenShot*.png') if p.name not in snap0]);u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
  if time.monotonic()-started>420:raise RuntimeError('timeout '+str(phase))
  w=ue.get_game_world()
  if not w:return
  now=u.GameplayStatics.get_time_seconds(w)
  if phase==-1:
   if now<2:return
   hero=u.GameplayStatics.get_player_pawn(w,0);pc=u.GameplayStatics.get_player_controller(w,0)
   ls=u.GameplayStatics.get_all_actors_of_class(w,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype'))
   if not hero or len(ls)!=2:return
   lead=next(x for x in ls if G(x,'standard_gauge_vehicle'));narrow=next(x for x in ls if not G(x,'standard_gauge_vehicle'))
   turn=u.GameplayStatics.get_actor_of_class(w,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailTurnout'));assert turn and turn.is_measured_kit_aligned()
   net=G(turn,'route_network');assert net==G(lead,'route_network') and G(m(),'ready');cars=list(G(lead,'consist_wagons'));assert len(cars)==3
   main=str(G(turn,'straight_branch'));siding=str(G(turn,'diverging_branch'));stem='TurnoutFixture_Approach';assert str(G(state(),'selected_branch'))==main and not occupied()
   assert lead.can_board_driver(hero);assert not net.set_switch(G(turn,'junction_node'),G(turn,'diverging_branch'))
   check_wheels('start');act('IA_Interact');go(0,now)
  elif phase==0 and G(lead,'driver')==hero:
   act('IA_DebugSpawnZones');go(1,now)
  elif phase==1 and now-mark>1.:
   act('IA_MoveForward');go(2,now)
  elif phase==2:
   drive_notch(now)
   if occupied() and 'main' not in locks:
    assert not turn.request_switch(True);locks.add('main');print('HOE STANDARD TURNOUT OCCUPANCY BLOCKS THROW on main approach')
   if seg()==main:
    if 800.<dist()<1800.:check_wheels('main_switch')
    if dist()>3300.:check_wheels('main_exit')
    if 6500.<dist()<8000. and 'main_tail' not in locks:
     assert occupied() and not turn.request_switch(True);locks.add('main_tail');print('HOE STANDARD TURNOUT TAIL STILL LOCKS after lead fully clears main protection',dist())
    if dist()>11000.:act('IA_DebugSpawnBotSwarm');go(3,now)
  elif phase==3 and speed()<.01:
   assert seg()==main and not occupied() and all(x in locks for x in ('main','main_tail')) and 'main_switch' in checked and 'main_exit' in checked
   check_wheels('main_all_clear');u.SystemLibrary.execute_console_command(w,'Shot showui',pc);print('HOE STANDARD TURNOUT REAL PLAYER MAIN PASS',dist())
   go(4,now)
  elif phase==4 and now-mark>1.:
   act('IA_MoveForward',-1.);go(5,now)
  elif phase==5:
   drive_notch(now,True)
   if seg()==stem and dist()<23700.:act('IA_DebugSpawnBotSwarm');go(6,now)
  elif phase==6 and speed()<.01:
   assert seg()==stem and dist()<22500. and not occupied();check_wheels('main_return');act('IA_Interact');go(7,now)
  elif phase==7 and G(lead,'driver') is None:
   p=G(turn,'lever').get_world_location();lever_target=V(p.x,p.y+45,0);e=lead.get_driver_entry_world();entry_target=V(e.x,e.y+55,0);go(8,now)
  elif phase==8 and move(lever_target):
   assert turn.can_use_lever(hero) and not occupied(),(hero.get_actor_location(),lever_target)
   act('IA_Interact');mid_seen=False;go(9,now)
  elif phase==9:
   if G(state(),'switch_moving'):
    assert str(G(state(),'selected_branch'))==main and not turn.request_switch(False)
    al=G(turn,'visual_alpha')
    if .25<al<.75:
     mid_seen=True;assert abs(G(G(turn,'blade_straight'),'relative_rotation').yaw)>.1
   elif str(G(state(),'selected_branch'))==siding:
    assert mid_seen and abs(G(turn,'visual_alpha')-1.)<.02 and abs(G(G(turn,'blade_straight'),'relative_rotation').yaw-.808908)<.02
    assert abs(G(G(turn,'stretcher'),'relative_location').y+11.08235)<.1
    check_wheels('switch_thrown_while_train_clear');print('HOE STANDARD TURNOUT REAL E LEVER + MECHANICAL THROW PASS');go(10,now)
  elif phase==10 and move(entry_target):
   assert lead.can_board_driver(hero);act('IA_Interact');go(11,now)
  elif phase==11 and G(lead,'driver')==hero:
   act('IA_DebugSpawnZones');go(12,now)
  elif phase==12 and now-mark>1.:
   act('IA_MoveForward');go(13,now)
  elif phase==13:
   drive_notch(now)
   if occupied() and 'siding' not in locks:
    assert not turn.request_switch(False);locks.add('siding');print('HOE STANDARD TURNOUT OCCUPANCY BLOCKS THROW on siding approach')
   if seg()==siding:
    if 800.<dist()<1800.:check_wheels('siding_switch')
    if 3000.<dist()<5000.:check_wheels('siding_reverse_arc')
    if dist()>6500.:check_wheels('siding_parallel')
    if 6500.<dist()<8000. and 'siding_tail' not in locks:
     assert occupied() and not turn.request_switch(False);locks.add('siding_tail');print('HOE STANDARD TURNOUT TAIL STILL LOCKS after lead fully clears siding protection',dist())
    if dist()>12000.:act('IA_DebugSpawnBotSwarm');go(14,now)
  elif phase==14 and speed()<.01:
   assert seg()==siding and not occupied() and all(x in locks for x in ('siding','siding_tail')) and all(x in checked for x in ('siding_switch','siding_reverse_arc','siding_parallel'))
   check_wheels('siding_all_clear');u.SystemLibrary.execute_console_command(w,'Shot showui',pc);print('HOE STANDARD TURNOUT REAL PLAYER SIDING PASS',dist());go(15,now)
  elif phase==15 and now-mark>1.:
   act('IA_MoveForward',-1.);go(16,now)
  elif phase==16:
   drive_notch(now,True)
   if seg()==stem and dist()<23700.:act('IA_DebugSpawnBotSwarm');go(17,now)
  elif phase==17 and speed()<.01:
   assert seg()==stem and dist()<22500. and not occupied() and G(G(narrow,'motion'),'speed_cm_s')<.01
   check_wheels('siding_return');act('IA_Interact');go(18,now)
  elif phase==18 and G(lead,'driver') is None:
   cap=G(hero,'capsule_component');assert abs(cap.get_unscaled_capsule_radius()-35)<.1 and abs(cap.get_unscaled_capsule_half_height()-90)<.1
   print('HOE STANDARD TURNOUT REAL PLAYER BOTH ROUTES AND REVERSE PASS',len(checked),'tread checkpoints',len(locks),'occupied refusal proofs');finish(True)
 except Exception as e:
  u.log_error('HOE STANDARD TURNOUT LIVE FAILURE '+repr(e)+' '+traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play()