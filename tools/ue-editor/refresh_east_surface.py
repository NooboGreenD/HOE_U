"""Refresh the surface in the running editor one package per update."""
import sys
import traceback
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import build_east_surface as terrain


def update():
    pending=terrain.build()
    editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert not editor.is_in_play_in_editor()

    def tick(dt):
        # UE pumps nested Slate ticks during compilation and SavePackage.
        if pending.gi_running or editor.is_in_play_in_editor():
            return
        try:
            next(pending)
        except StopIteration:
            u.unregister_slate_post_tick_callback(handle)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            u.log_error(traceback.format_exc())

    handle=u.register_slate_post_tick_callback(tick)


update()
