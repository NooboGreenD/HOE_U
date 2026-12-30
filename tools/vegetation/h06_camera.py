import unreal as u,json
from pathlib import Path
out=Path('E:/HOE_5/HOE_U/HOE/Saved/Vegetation/W04/H06/live')
camera=u.get_editor_subsystem(u.UnrealEditorSubsystem)
pos,angles=json.loads((out/'inspect-info.json').read_text())['cam']
def capture():
    v,r=camera.get_level_viewport_camera_info()
    return [[v.x,v.y,v.z],[r.pitch,r.yaw,r.roll]]
current=capture()
if current[0]==pos and all(abs(x-y)<2 for x,y in zip(current[1],angles)):
    camera.set_level_viewport_camera_info(u.Vector(*pos),u.Rotator(pitch=angles[0],yaw=angles[1],roll=angles[2]))
(out/'camera-final.json').write_text(json.dumps(dict(initial=[pos,angles],before=current,after=capture())))
