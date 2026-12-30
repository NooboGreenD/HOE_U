'''Smoke the exact protected full-size manual launch script, stop after actual boarding-ready spawn.'''
import unreal as u,time,traceback
from pathlib import Path
namespace={'__name__':'__standard_manual_safe_smoke__'}
p=Path(r'E:\HOE_5\HOE_U\tools\ue-editor\start_forgebox_standard_turnout_play_safe.py')
exec(compile(p.read_text(encoding='utf-8'),str(p),'exec'),namespace)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
start=time.monotonic();handle=None
def tick(dt):
 global handle
 try:
  if time.monotonic()-start>60:raise RuntimeError('safe manual PIE did not start')
  world=ue.get_game_world()
  if not world or 'Forgebox_StandardTurnoutPlayTest' not in world.get_path_name():return
  if u.GameplayStatics.get_time_seconds(world)<2:return
  hero=u.GameplayStatics.get_player_pawn(world,0)
  lead=u.GameplayStatics.get_actor_of_class(world,u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailVehicle'))
  if not hero or not lead:return
  assert lead.can_board_driver(hero),(hero.get_actor_location(),lead.get_driver_entry_world())
  cfg=namespace['cfg'];assert all(cfg.get_editor_property(k)==v for k,v in namespace['props'].items())
  print('HOE STANDARD SAFE MANUAL SMOKE PASS',hero.get_actor_location(),lead.get_driver_entry_world())
  u.unregister_slate_post_tick_callback(handle);level.editor_request_end_play()
 except Exception as e:
  u.log_error('HOE STANDARD SAFE MANUAL SMOKE FAIL '+repr(e)+' '+traceback.format_exc());u.unregister_slate_post_tick_callback(handle);level.editor_request_end_play()
handle=u.register_slate_post_tick_callback(tick)
