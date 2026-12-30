'''Dedicated local PIE / one owned client: measured standard lever range, switch state/visual and trailing occupancy replication.'''
import unreal as u,time,traceback,hashlib,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_StandardTurnoutPlayTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'));old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
assert all(G(config,k)==x for k,x in zip(old,(False,False,'')))
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True);started=time.monotonic();phase=-1;mark=0;handle=None;result='FAIL';saw_motion=False
lc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailVehicle');tc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailTurnout')
def get(w):return u.GameplayStatics.get_actor_of_class(w,lc),u.GameplayStatics.get_actor_of_class(w,tc),u.GameplayStatics.get_player_pawn(w,0)
def state(t):return next(x for x in G(G(t,'route_network'),'switch_states') if G(x,'node')==G(t,'junction_node'))
def speed(v):return G(G(v,'motion'),'speed_cm_s')
def cursor(v):return G(G(v,'motion'),'cursor')
def seg(v):return str(G(cursor(v),'segment_id'))
def dist(v):return G(cursor(v),'distance_cm')
def move(h,t):
 p=h.get_actor_location();v=V(t.x-p.x,t.y-p.y,0);d=math.hypot(v.x,v.y)
 if d<12:return True
 h.add_movement_input(v/d,min(1.,d/45.),True);return False
def go(i,t):
 global phase,mark
 phase=i;mark=t;print('HOE STANDARD TURNOUT NET PHASE',phase,round(t,2))
def finish(ok):
 global phase,result
 phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
 global phase,mark,handle,saw_motion,target,entry,main,siding,tail_checked,notch2
 try:
  if phase==99:
   if level.is_in_play_in_editor():return
   for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
   assert hashes()==before and all(G(config,k)==x for k,x in old.items());print('HOE STANDARD TURNOUT NET SESSION',result,'profile unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
  if time.monotonic()-started>300:raise RuntimeError('timeout '+str(phase))
  worlds=u.EditorLevelLibrary.get_pie_worlds(True)
  if len(worlds)!=2:return
  s=next((x for x in worlds if u.GameplayStatics.get_game_mode(x)),None)
  if not s:return
  c=next(x for x in worlds if x!=s);sv,st,sh=get(s);cv,ct,ch=get(c)
  if None in (sv,st,sh,cv,ct,ch) or not G(G(sv,'motion'),'ready') or not G(G(cv,'motion'),'ready'):return
  now=u.GameplayStatics.get_time_seconds(s)
  if phase==-1:
   if now<5 or not ch.is_locally_controlled():return
   assert sv.has_authority() and sh.has_authority() and not cv.has_authority() and not ch.has_authority()
   assert st.is_measured_kit_aligned() and ct.is_measured_kit_aligned()
   main=str(G(st,'straight_branch'));siding=str(G(st,'diverging_branch'));assert str(G(state(st),'selected_branch'))==str(G(state(ct),'selected_branch'))==main
   assert not ct.request_switch(True) and not G(ct,'route_network').set_switch(G(ct,'junction_node'),G(ct,'diverging_branch'))
   assert not st.can_use_lever(sh) and not ct.can_use_lever(ch)
   ch.narrow_rail_switch(ct);p=G(ct,'lever').get_world_location();target=V(p.x,p.y+45,0);entry=cv.get_driver_entry_world();entry=V(entry.x,entry.y+55,0);go(0,now)
  elif phase==0 and now-mark>1.:
   assert str(G(state(st),'selected_branch'))==main and not G(state(st),'switch_moving');print('HOE STANDARD TURNOUT NET OUT-OF-RANGE OWNED RPC REJECTED');go(1,now)
  elif phase==1:
   if move(ch,target) and st.can_use_lever(sh) and ct.can_use_lever(ch):ch.narrow_rail_switch(ct);go(2,now)
  elif phase==2:
   if G(state(st),'switch_moving') and G(state(ct),'switch_moving'):
    assert str(G(state(st),'selected_branch'))==str(G(state(ct),'selected_branch'))==main
    if .2<G(st,'visual_alpha')<.8 and .1<G(ct,'visual_alpha')<.9:saw_motion=True
   if str(G(state(st),'selected_branch'))==str(G(state(ct),'selected_branch'))==siding and abs(G(st,'visual_alpha')-1.)<.02 and abs(G(ct,'visual_alpha')-1.)<.02:
    assert saw_motion;print('HOE STANDARD TURNOUT NET OWNED LEVER, MOTION AND LOCK REPLICATED');go(3,now)
   elif now-mark>5:raise AssertionError(('switch convergence',state(st),state(ct),G(st,'visual_alpha'),G(ct,'visual_alpha')))
  elif phase==3:
   if move(ch,entry) and sv.can_board_driver(sh) and cv.can_board_driver(ch):ch.narrow_rail_interact(cv);go(4,now)
  elif phase==4 and G(sv,'driver')==sh and G(cv,'driver')==ch:
   ch.narrow_rail_notch(1);notch2=False;go(5,now)
  elif phase==5:
   if not notch2 and now-mark>1.:ch.narrow_rail_notch(1);notch2=True
   if seg(sv)==siding and seg(cv)==siding and 7400.<dist(sv)<8400. and G(state(st),'occupied_consists')>0 and G(state(ct),'occupied_consists')>0:
    assert not st.request_switch(False);print('HOE STANDARD TURNOUT NET TRAILING OCCUPANCY REPLICATED, THROW REFUSED',dist(sv),dist(cv));ch.narrow_rail_aux(0);go(6,now)
  elif phase==6:
   if speed(sv)<.01 and speed(cv)<.01 and abs(dist(sv)-dist(cv))<.25:
    assert seg(sv)==seg(cv)==siding and not G(state(st),'occupied_consists') and not G(state(ct),'occupied_consists')
    sw=list(G(sv,'consist_wagons'));cw=list(G(cv,'consist_wagons'));assert len(sw)==len(cw)==3 and all(u.MathLibrary.vector_distance(a.get_actor_location(),b.get_actor_location())<1. for a,b in zip(sw,cw))
    print('HOE STANDARD TURNOUT NET ACTUAL SIDING CONSIST CONVERGED, PROTECTION RELEASED',dist(sv),dist(cv));ch.narrow_rail_interact(cv);go(7,now)
   elif now-mark>15.:raise AssertionError('stop convergence')
  elif phase==7:
   if G(sv,'driver') is None and G(cv,'driver') is None and u.MathLibrary.vector_distance(sh.get_actor_location(),ch.get_actor_location())<1.:finish(True)
   elif now-mark>2.:raise AssertionError('owned driver exit convergence')
 except Exception as e:
  u.log_error('HOE STANDARD TURNOUT NET FAILURE '+repr(e)+' '+traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play()