"""Read-only verification after the single Undo Delete Actors transaction."""
import collections
import json
from pathlib import Path
import unreal as u
ROOT = Path(__file__).resolve().parents[2]
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split('.')[0] != '/Game/HOE/Maps/Province_West':
    raise RuntimeError('Unexpected editor world: ' + str(world))
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError('PIE must remain stopped')
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
counts = collections.Counter(a.get_class().get_name() for a in actors)
networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == 'RailNetwork_West']
stations = [a for a in actors if isinstance(a, u.HoeStationHub)]
landscapes = [a for a in actors if isinstance(a, u.LandscapeStreamingProxy)]
report = {
    'status': 'read_only_recovery_verification',
    'world': world.get_path_name(),
    'actor_count': len(actors),
    'network_count': len(networks),
    'network_records': [len(a.get_editor_property('lines')) for a in networks],
    'station_count': len(stations),
    'landscape_proxy_count': len(landscapes),
    'class_counts': dict(counts.most_common()),
    'station_labels': sorted(a.get_actor_label() for a in stations),
    'selected_actor_count': len(u.get_editor_subsystem(u.EditorActorSubsystem).get_selected_level_actors()),
}
(ROOT / 'HOE/Saved/HoeRecoveryVerification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
