'''Rendered actual short camera verification after standard-only own-cab channel fix.'''
import unreal as u,time,traceback,hashlib
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_StandardSteamPlayTest' in ue.get_editor_world().get_path_name()
ui=u.get_editor_subsystem(u.EditorActorSubsystem);ui.set_selected_level_actors([])
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence');shots=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Screenshots\WindowsEditor')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();snap0={p.name for p in shots.glob('ScreenShot*.png')};u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0;started=time.monotonic();handle=None;result='FAIL';hero=pc=lead=None
def act(n):assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,n,1.)
def go(i,t):
 global phase,mark
 phase=i;mark=t
def finish(ok):
 global phase,result
 phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
 global hero,pc,lead,phase,mark,handle,loc0,angle0
 try:
  if phase==99:
   if level.is_in_play_in_editor():return
   for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
   assert hashes()==before
   print('HOE STANDARD CAMERA SESSION',result,'profile unchanged',len(before),'screenshots',[p.name for p in shots.glob('ScreenShot*.png') if p.name not in snap0])
   u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);return
  if time.monotonic()-started>90:raise RuntimeError('timeout '+str(phase))
  w=ue.get_game_world()
  if not w:return
  t=u.GameplayStatics.get_time_seconds(w)
  if phase==-1:
   if t<2:return
   hero=u.GameplayStatics.get_player_pawn(w,0);pc=u.GameplayStatics.get_player_controller(w,0)
   lead=u.GameplayStatics.get_actor_of_class(w,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailVehicle'))
   if not hero or not lead:return
   assert lead.can_board_driver(hero);act('IA_Interact');go(0,t)
  elif phase==0 and G(lead,'driver')==hero:
   act('IA_DebugSpawnZones');go(1,t)
  elif phase==1 and t-mark>1.3:
   cam=hero.get_components_by_class(u.CameraComponent)[0]
   loc0=cam.get_world_location()
   assert G(G(hero,'camera_boom'),'target_arm_length')==1800. and u.MathLibrary.vector_distance(loc0,hero.get_actor_location())>1000.,loc0
   u.SystemLibrary.execute_console_command(w,'Shot showui',pc)
   angle0=pc.get_control_rotation();pc.set_control_rotation(u.Rotator(pitch=angle0.pitch,yaw=angle0.yaw+60.,roll=0.))
   print('HOE STANDARD CAMERA EXTERNAL ACTUAL PASS',loc0);go(2,t)
  elif phase==2 and t-mark>1.:
   cam=hero.get_components_by_class(u.CameraComponent)[0]
   loc=cam.get_world_location();ang=pc.get_control_rotation()
   assert u.MathLibrary.vector_distance(loc,loc0)>500 and abs((ang.yaw-angle0.yaw+180)%360-180)>50.
   u.SystemLibrary.execute_console_command(w,'Shot showui',pc);print('HOE STANDARD CAMERA FREE LOOK PASS',loc,ang)
   act('IA_DebugSpawnZones');go(3,t)
  elif phase==3 and t-mark>1.:
   cam=hero.get_components_by_class(u.CameraComponent)[0]
   assert G(G(hero,'camera_boom'),'target_arm_length')==12. and u.MathLibrary.vector_distance(cam.get_world_location(),hero.get_actor_location())<150.
   u.SystemLibrary.execute_console_command(w,'Shot showui',pc)
   print('HOE STANDARD CAMERA CAB RETURN PASS');act('IA_Interact');go(4,t)
  elif phase==4 and G(lead,'driver') is None:finish(True)
 except Exception as e:
  u.log_error('HOE STANDARD CAMERA FAILURE '+repr(e)+' '+traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play()
