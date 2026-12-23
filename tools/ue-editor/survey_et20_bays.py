"""Resolve unloaded western viaduct cells by descriptor, with no writes to the map."""
import sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
from place_w05_travel import current,src
from place_w05_detail import groups,actors
s=src.parent/'ET40'
raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
ds=raw[1] if isinstance(raw,tuple) else raw
labels=[str(d.get_editor_property('label')) for d in ds]
keys=[n for n in labels if n.startswith('Trestle_') or 'Tunnel_' in n or n.startswith('RailSwitch_')]
print('ET20_DESC',len(keys),keys[:5])
bays={}
for label,a in current(keys).items():
    if label in keys:
        p=a.get_actor_location()
        c=getattr(a,'static_mesh_component',None)
        bays[label]=[[p.x,p.y,p.z],a.get_actor_rotation().yaw,c.static_mesh.get_name() if c and c.static_mesh else '']
(s/'supports.json').write_text(json.dumps(bays))
print('ET20_BAYS',len(bays))
pre=[a for a in actors.get_all_level_actors() if a.actor_has_tag('ET20_Preview')]
if pre:
    assert all(a.is_hidden_ed() or a.get_editor_property('is_editor_only_actor') for a in pre)
    assert all(a.static_mesh_component.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION for a in pre)
    print('ET20_STATIC',len(pre))
for a in actors.get_all_level_actors():
    if a.get_actor_label()=='W05_PCG_Waterline':print('ET20_RIPARIAN',sum(groups(a).values()))
