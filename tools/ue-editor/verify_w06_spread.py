"""Only visit the five active loops through the harbour. Return to the station view on exit."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from finish_w06_pass import *
ws=u.get_editor_subsystem(u.UnrealEditorSubsystem)
def view():
    ws.set_level_viewport_camera_info(u.Vector(-521740,940370,8860),u.Rotator(pitch=-28,yaw=21))
    print('VIOLET_PORT_VIEW')
class Verify(Validate):
    def restore(self):
        super().restore()
        view()
if __name__=='__main__':
    assert not editor.is_in_play_in_editor()
    cur=current({net,hub})
    assert equal(list(data(cur[net].get_editor_property('lines'))),load('verified_wide'))
    view()
    if hasattr(u.HoeTrainSegment,'audit_western_loop') or hasattr(u.HoeTrainSegment,'call_method'):
        u.spread_check=Verify()
