'''Import only the independently measured standard turnout ten-part kit; preserve all other assets.'''
import unreal as u,json,hashlib
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
root=Path(r'E:\HOE_5\HOE_U');src=root/'tools/art/forgebox/standard_rail';manifest=json.loads((src/'StandardTurnout/manifest.json').read_text())
assert manifest['gauge_inner_m']==1.435 and manifest['branch_radius_m']==150 and manifest['branch_heading_deg']==10 and len(manifest['parts'])==10
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);w=ue.get_editor_world();assert w and 'Forgebox_StandardSteamPlayTest' in w.get_path_name()
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
base='/Game/HOE/Art/Transportation/Forgebox/StandardRail';folder=base+'/Meshes/StandardTurnout'
protected=[root/'HOE/Content/HOE/Maps/Forgebox_StandardSteamPlayTest.umap',root/'HOE/Content/HOE/Maps/Forgebox_NarrowRailPlayTest.umap',root/'HOE/Content/HOE/Art/Kit/Meshes/SM_Kit_Locomotive.uasset']
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
def expected(p):
 a,b=[[100*(v[i]-p['pivot_m'][i]) for i in range(3)] for v in p['bounds_world_m']];a[1],b[1]=-b[1],-a[1];return a+b
def measured(mesh):
 b=mesh.get_bounding_box();return [b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z]
def err(mesh,p):return max(abs(a-b) for a,b in zip(expected(p),measured(mesh)))
def create(p):
 ui=u.FbxImportUI()
 for k,v in (('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
 d=G(ui,'static_mesh_import_data')
 for k,v in (('combine_meshes',True),('import_uniform_scale',1.),('convert_scene',True),('convert_scene_unit',True),('force_front_x_axis',True),('import_rotation',u.Rotator(yaw=90.)),('auto_generate_collision',False),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):S(d,k,v)
 t=u.AssetImportTask()
 for k,v in (('filename',str(src/p['file'])),('destination_path',folder),('destination_name',p['name']),('automated',True),('replace_existing',False),('save',False),('options',ui),('factory',u.FbxFactory())):S(t,k,v)
 tools.import_asset_tasks([t]);return u.load_asset(folder+'/'+p['name'])
rows=[]
for p in manifest['parts']:
 name=p['name'];path=folder+'/'+name;mesh=u.load_asset(path) if eal.does_asset_exist(path) else create(p)
 assert mesh and err(mesh,p)<.01,(name,err(mesh,p),expected(p),measured(mesh)) # 0.1mm bound tolerance, actual prior 0.005mm
 ns=smes.get_nanite_settings(mesh)
 if G(ns,'enabled'):S(ns,'enabled',False);smes.set_nanite_settings(mesh,ns,True)
 assert not G(smes.get_nanite_settings(mesh),'enabled')
 used=[]
 for i,slot in enumerate(G(mesh,'static_materials')):
  choices=(str(G(slot,'material_slot_name')),str(G(slot,'imported_material_slot_name')))
  key=next((x for x in choices if x in p['material_slots']),None);assert key,(name,choices,p['material_slots'])
  material=u.load_asset(base+'/Materials/M_StdRail_'+key);assert material,key;mesh.set_material(i,material);used.append(key)
 assert set(used)==set(p['material_slots'])
 if any(name.endswith(x) for x in ('StockClosure','BladeStraight','BladeDiverge','CastFrog','CheckRails')):
  bs=G(mesh,'body_setup');S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
  assert G(bs,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
 assert eal.save_loaded_asset(mesh,False)
 rows.append({'mesh':name,'bound_error_cm':err(mesh,p),'materials':used,'bounds_cm':measured(mesh)})
 print('HOE STANDARD TURNOUT FBX PASS',name,err(mesh,p),used)
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in before.items())
report=root/'HOE/Saved/Logs/Forgebox_StandardTurnout_ArtImport.json';report.write_text(json.dumps(rows,indent=2));print('HOE STANDARD TURNOUT ART IMPORT PASS',len(rows),'max cm',max(x['bound_error_cm'] for x in rows))