"""Read the actual West route from the map, without regenerating or saving it."""
from pathlib import Path
import unreal as u
import json
s=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'ET40'
s.mkdir(exist_ok=True)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
actors={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
station=actors['Station_home']
def xyz(p):return [p.x,p.y,p.z]
out=dict(lines=[],dock=xyz(station.get_actor_transform().transform_location(u.Vector(-2000,545,0))),yaw=station.get_actor_rotation().yaw)
for line in actors['RailNetwork_West'].get_editor_property('lines'):
    row={k:line.get_editor_property(k) for k in ('section','next_section','title')}
    row['points']=[xyz(p) for p in line.get_editor_property('points')]
    out['lines'].append(row)
(s/'west.json').write_text(json.dumps(out))
print('ET40_SURVEY',len(out['lines']),out['dock'],out['yaw'])
