"""Save only after the recovered map passes its actor and railway invariants."""
import json
from pathlib import Path
import unreal as u
ROOT = Path(__file__).resolve().parents[2]
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split('.')[0] != '/Game/HOE/Maps/Province_West':
    raise RuntimeError('Wrong world; refusing to save')
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError('PIE is active; refusing to save')
sub = u.get_editor_subsystem(u.EditorActorSubsystem)
actors = sub.get_all_level_actors()
networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == 'RailNetwork_West']
stations = [a for a in actors if isinstance(a, u.HoeStationHub)]
proxies = [a for a in actors if isinstance(a, u.LandscapeStreamingProxy)]
if len(networks) != 1 or len(networks[0].get_editor_property('lines')) != 188:
    raise RuntimeError('Railway recovery failed; refusing to save')
if len(stations) != 43 or len(proxies) != 307:
    raise RuntimeError('Actor recovery incomplete; refusing to save')
sub.set_selected_level_actors([])
level_ok = u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
if not level_ok:
    raise RuntimeError('Level save returned failure')
packages_ok = u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
if not packages_ok:
    raise RuntimeError('External package save returned failure')
report = {'status': 'recovered_and_saved', 'actor_count': len(actors), 'station_count': len(stations),
          'landscape_proxy_count': len(proxies), 'network_records': 188,
          'level_saved': level_ok, 'packages_saved': packages_ok,
          'visual_capture': 'Saved/VisualQA/MountainSpline/Recovery_E01B_103355_CaptureViewport_0.png'}
(ROOT / 'HOE/Saved/HoeRecoverySaved.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
