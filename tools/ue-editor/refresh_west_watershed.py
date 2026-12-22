"""Refresh exclusively the generated watershed meshes, one per editor tick."""
import unreal as u
import json,sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import build_west_watershed as ws
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert not editor.is_in_play_in_editor()
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'

def refresh(only=None):
    m={True:ws.material(True),False:ws.material(False)}
    rows=json.loads((ws.src/'water.json').read_text())+json.loads((ws.src/'relief.json').read_text())
    assert len(rows)==110
    if only is not None:
        rows=[r for r in rows if r['name'] in only]
        assert len(rows)==len(only)
    cur={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
    save=u.EditorLoadingAndSavingUtils
    dirty={p.get_path_name() for p in list(save.get_dirty_map_packages())+list(save.get_dirty_content_packages())}
    targets=[]
    for row in rows:
        path=ws.dest+'/SM_'+row['name']
        actor=cur[row['name']]
        assert path not in dirty and actor.get_package().get_path_name() not in dirty
        assert actor.static_mesh_component.static_mesh==u.load_asset(path)
        v=actor.get_actor_location()
        assert all(abs(q-z)<1 for q,z in zip(row['center'],[v.x,v.y,v.z]))
        targets.append(actor.get_package())
        ws.bake(row,m[row['kind']=='Flow'])
        yield
    assert save.save_packages(targets,False)
    print('WEST_SURFACES_REFRESHED',len(rows))

def begin(only=None):
    it=refresh(only)
    def step(dt):
        if it.gi_running or editor.is_in_play_in_editor():return
        try:next(it)
        except StopIteration:u.unregister_slate_post_tick_callback(handle)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            u.log_error(traceback.format_exc())
    handle=u.register_slate_post_tick_callback(step)
if __name__=='__main__':begin()
