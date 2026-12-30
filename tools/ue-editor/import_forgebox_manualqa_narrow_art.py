'''Import only the two independent measured narrow-gauge manual-QA art additions.'''
import json,unreal as u
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
root=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox')
base='/Game/HOE/Editor/Tools/ForgeboxMeasurements/'
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world and 'Forgebox_NarrowRailPlayTest' in world.get_path_name()
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
for family,sub,dest,name in [('narrow_gauge_turntable','CircularWings','TurntablePreview','SM_Forgebox_TurntablePreview_CircularWings'),('narrow_gauge_track','FixedClassicFrog','TurnoutPreview','SM_Forgebox_TurnoutPreview_ClassicFrog'),('narrow_gauge_wagons','CouplingLink','WagonPreview','SM_Forgebox_R479_CouplingLink')]:
    src=root/family/sub;manifest=json.loads((src/'manifest.json').read_text(encoding='utf-8'));folder=base+dest;asset=folder+'/'+name
    mesh=u.load_asset(asset) if u.EditorAssetLibrary.does_asset_exist(asset) else None
    existing=bool(mesh)
    if not mesh:
        t=u.AssetImportTask()
        for k,v in [('filename',str(src/(name+'.fbx'))),('destination_path',folder),('destination_name',name),('automated',True),('replace_existing',False),('save',False)]:S(t,k,v)
        opts=u.FbxImportUI()
        for k,v in [('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)]:S(opts,k,v)
        d=G(opts,'static_mesh_import_data')
        for k,v in [('combine_meshes',True),('import_uniform_scale',100.),('auto_generate_collision',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE)]:S(d,k,v)
        S(t,'options',opts);S(t,'factory',u.FbxFactory());u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);mesh=u.load_asset(asset)
    assert mesh,name
    box=mesh.get_bounding_box();size=box.max-box.min;raw=manifest['bounds_m'];expected=[100*(lohi[1]-lohi[0]) for lohi in raw] if len(raw)==3 else [100*(raw[1][i]-raw[0][i]) for i in range(3)]
    assert max(abs(v-e) for v,e in zip((size.x,size.y,size.z),expected))<1.,(name,size,expected)
    if existing and sub!='CouplingLink':
        print('HOE MANUAL QA NARROW ART EXISTING VERIFIED',name,size);continue
    for i,slot in enumerate(G(mesh,'static_materials')):
        slotname=str(G(slot,'material_slot_name'));candidates=[slotname,manifest.get('materials',manifest.get('material_slots',[]))[i] if i<len(manifest.get('materials',manifest.get('material_slots',[]))) else 'dark','dark']
        mat=next((u.load_asset(base+x) for x in candidates if u.EditorAssetLibrary.does_asset_exist(base+x)),None);assert mat,(name,slotname);mesh.set_material(i,mat)
    if sub!='CouplingLink':
        bs=G(mesh,'body_setup');assert bs;S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False),name
    print('HOE MANUAL QA NARROW ART PASS',name,size)