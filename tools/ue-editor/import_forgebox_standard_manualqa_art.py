'''Independent new saddle/link/buffer/hut parts only; existing source assets are never replaced.'''
import json,unreal as u
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
art=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\standard_rail');base='/Game/HOE/Art/Transportation/Forgebox/StandardRail/'
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world and 'Forgebox_StandardSteamPlayTest' in world.get_path_name()
assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
families=['Locomotive_232_SaddleRefinement','StandardCouplingLink','StandardKeeperHut']+['StandardBufferRig/'+x for x in ('Locomotive_232','Tender','DayCoach','CompartmentCoach','MailCoach','Boxcar','Flatcar','Gondola')]
count=0
for folder in families:
    m=json.loads((art/folder/'manifest.json').read_text(encoding='utf-8'));dst=base+'Meshes/'+folder
    for part in m['parts']:
        name=part['name'];asset=dst+'/'+name;mesh=u.load_asset(asset) if u.EditorAssetLibrary.does_asset_exist(asset) else None
        if not mesh:
            task=u.AssetImportTask()
            for k,v in [('filename',str(art/part['file'])),('destination_path',dst),('destination_name',name),('automated',True),('replace_existing',False),('save',False)]:S(task,k,v)
            opts=u.FbxImportUI()
            for k,v in [('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)]:S(opts,k,v)
            d=G(opts,'static_mesh_import_data')
            for k,v in [('combine_meshes',True),('import_uniform_scale',1.),('convert_scene',True),('convert_scene_unit',True),('force_front_x_axis',True),('import_rotation',u.Rotator(yaw=90.)),('auto_generate_collision',False),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)]:S(d,k,v)
            S(task,'options',opts);S(task,'factory',u.FbxFactory());u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);mesh=u.load_asset(asset)
        assert mesh,asset
        bb=mesh.get_bounding_box();got=[(bb.min.x,bb.min.y,bb.min.z),(bb.max.x,bb.max.y,bb.max.z)];lo,hi=part['bounds_world_m'];p=part['pivot_m']
        expected=[((lo[0]-p[0])*100,-(hi[1]-p[1])*100,(lo[2]-p[2])*100),((hi[0]-p[0])*100,-(lo[1]-p[1])*100,(hi[2]-p[2])*100)]
        err=max(abs(got[j][i]-expected[j][i]) for j in (0,1) for i in (0,1,2));assert err<.6,(asset,got,expected,err)
        for i,slot in enumerate(G(mesh,'static_materials')):
            names=[str(G(slot,'material_slot_name')),str(G(slot,'imported_material_slot_name'))];key=next((x for x in names if u.EditorAssetLibrary.does_asset_exist(base+'Materials/M_StdRail_'+x)),None)
            assert key,(asset,names);mesh.set_material(i,u.load_asset(base+'Materials/M_StdRail_'+key))
        if name.endswith('_Body_BufferRig') or 'KeeperHut' in name:
            bs=G(mesh,'body_setup');assert bs;S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert u.EditorAssetLibrary.save_loaded_asset(mesh,False),asset;count+=1
        print('HOE MANUAL QA STANDARD ART',folder,name,'error cm',err)
print('HOE MANUAL QA STANDARD ART PASS',count)