'''Persist usage flags only on four new independent standard track PBR materials; no material graph changes.'''
import unreal as u,shutil,hashlib
from pathlib import Path
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();assert w and 'Forgebox_StandardTurnoutPlayTest' in w.get_path_name()
base='/Game/HOE/Art/Transportation/Forgebox/StandardRail/Materials';src=Path(r'E:\HOE_5\HOE_U\HOE\Content\HOE\Art\Transportation\Forgebox\StandardRail\Materials');backup=Path(r'D:\HOEForgeboxBuilds\Forgebox_StandardBackup_20261229\BeforeStandardTrackUsageFlags');backup.mkdir(exist_ok=True)
for key in ('BlackIron','IronOxide','Steel','WoodDark'):
 name='M_StdRail_'+key;m=u.load_asset(base+'/'+name);assert m
 p=src/(name+'.uasset');b=backup/p.name
 if not b.exists():shutil.copy2(p,b)
 count=u.MaterialEditingLibrary.get_num_material_expressions(m)
 m.set_editor_property('used_with_instanced_static_meshes',True)
 if key!='WoodDark':m.set_editor_property('used_with_spline_meshes',True)
 u.MaterialEditingLibrary.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
 assert u.MaterialEditingLibrary.get_num_material_expressions(m)==count and m.get_editor_property('used_with_instanced_static_meshes') and (key=='WoodDark' or m.get_editor_property('used_with_spline_meshes'))
 print('HOE STANDARD TRACK PERSISTED USAGE',key,'expression count',count,'spline',m.get_editor_property('used_with_spline_meshes'),'instances',m.get_editor_property('used_with_instanced_static_meshes'))
print('HOE STANDARD TRACK USAGE FLAGS PASS, no graph change')
