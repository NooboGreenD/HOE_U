'''Enable query geometry only on the independent standard vehicle shell/roof/door/payload assets.'''
import json,unreal as u
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
root=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\standard_rail')
base='/Game/HOE/Art/Transportation/Forgebox/StandardRail/Meshes/'
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world and 'Forgebox_StandardSteamPlayTest' in world.get_path_name()
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
changes=[]
for family in ('Tender','DayCoach','CompartmentCoach','MailCoach','Boxcar','Flatcar','Gondola'):
    m=json.loads((root/family/'manifest.json').read_text(encoding='utf-8'))
    for p in m['parts']:
        name=p['name']
        if not (name.endswith(('_Body','_Roof')) or 'Door_' in name or '_Payload_' in name):continue
        mesh=u.load_asset(base+family+'/'+name);assert mesh,name
        body=G(mesh,'body_setup');assert body,name
        S(body,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert G(body,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE,name
        assert u.EditorAssetLibrary.save_loaded_asset(mesh,False),name
        changes.append(name);print('HOE RAIL SHELL COLLISION',family,name)
print('HOE RAIL SHELL COLLISION ASSETS PASS',len(changes))