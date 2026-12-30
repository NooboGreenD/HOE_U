"""STAGED ONLY. Import independent verified true pass-through module AFTER DenseRowKit material import.
No world/actor writes or map saves; no replacing any existing package.
"""
import unreal as u,json,hashlib
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools()
smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and 'Chernokorye' in w.get_path_name() and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
SRC=Path(r'E:\HOE_5\HOE_U\tools\art\w04\house_catalog_candidate\DenseRowKit_ArchCandidate')
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/DensePassThroughArch'
MB='/Game/HOE/World/West/Chernokorye/RebuildPilot/DenseRowKit/Materials'
assert not(eal.does_directory_exist(BASE) and eal.list_assets(BASE,recursive=True)),'Refuse overwrite existing arch candidate'
prior=json.loads((SRC.parent/'DenseRowKit'/'UE_import_validation.json').read_text(encoding='utf-8-sig'))
assert prior['status'].startswith('IMPORT PASS') and prior['asset_destination'].endswith('/DenseRowKit')
axis=prior['source_to_ue_axis'];assert axis['x']==1 and axis['z']==1 and axis['meters_to_cm']==100
ys=axis['y'];assert ys in(-1,1)
man=json.loads((SRC/'manifest.json').read_text(encoding='utf-8-sig'))
proof=json.loads((SRC/'verification.json').read_text(encoding='utf-8-sig'))
frozen=json.loads((SRC/'freeze_verified_sha256.json').read_text(encoding='utf-8-sig'))
for f,h in frozen.items():
 assert hashlib.sha256((SRC/f).read_bytes()).hexdigest()==h,('Arch source changed since verified freeze',f)
assert proof['actual_reimport_clear_through_rays']==8540 and proof['minimum_rectangular_clearance_m']==[3.6,4.2]
assert man['passage_depth_m']==8.2 and man['source_pivot']==[0,0,0]
materials={k:u.load_asset(MB+'/M_DensePilot_'+k)for p in man['parts']for k in p['material_slots']}
assert all(materials.values()),'Import house PBR first; no fallback material substitution'
def imp(p):
 name=p['name'];folder=BASE+'/Meshes'
 assert not eal.does_asset_exist(folder+'/'+name)
 opts=u.FbxImportUI()
 for k,v in [('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)]:S(opts,k,v)
 d=G(opts,'static_mesh_import_data')
 for k,v in [('combine_meshes',True),('import_uniform_scale',100.),('auto_generate_collision',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)]:S(d,k,v)
 try:S(d,'build_nanite',False)
 except Exception:pass
 t=u.AssetImportTask()
 for k,v in [('filename',str(SRC/p['file'])),('destination_path',folder),('destination_name',name),('automated',True),('replace_existing',False),('save',False),('options',opts),('factory',u.FbxFactory())]:S(t,k,v)
 assets.import_asset_tasks([t]);mesh=u.load_asset(folder+'/'+name);assert mesh
 return mesh
def bounds(mesh):
 b=mesh.get_bounding_box();return [b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z]
def expected(p):
 lo,hi=[list(x)for x in p['bounds_local_m']]
 if ys<0:lo[1],hi[1]=-hi[1],-lo[1]
 return [100*x for x in lo+hi]
def nonanite(mesh):
 n=smes.get_nanite_settings(mesh)
 if G(n,'enabled'):S(n,'enabled',False);smes.set_nanite_settings(mesh,n,True)
 assert not G(smes.get_nanite_settings(mesh),'enabled')
new=[];report={}
for p in man['parts']:
 n=p['name'];mesh=imp(p);new.append(mesh);nonanite(mesh)
 err=max(abs(x-y)for x,y in zip(bounds(mesh),expected(p)));assert err<=.25,(n,err)
 rec=dict(asset=mesh.get_path_name(),bounds_cm=bounds(mesh),bounds_error_cm=err,relative_pivot_cm=[0,0,0],triangles=mesh.get_num_triangles(0))
 assert rec['triangles']>0
 used=[]
 for i,s in enumerate(G(mesh,'static_materials')):
  keys=(str(G(s,'material_slot_name')),str(G(s,'imported_material_slot_name')))
  k=next((x for x in keys if x in materials),None);assert k,(n,keys)
  mesh.set_material(i,materials[k]);used.append(k)
 assert set(used)==set(p['material_slots'])
 rec['material_slots']=used
 if n.endswith(('_Shell','_Glass')):
  dest=BASE+'/Collision/'+n+'_Collision'
  assert not eal.does_asset_exist(dest)
  proxy=eal.duplicate_asset(mesh.get_path_name().split('.')[0],dest);assert proxy;new.append(proxy);nonanite(proxy)
  assert max(abs(x-y)for x,y in zip(bounds(proxy),bounds(mesh)))<=.001
  S(mesh,'complex_collision_mesh',proxy);assert G(mesh,'complex_collision_mesh')==proxy
  bs=G(mesh,'body_setup');S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
  assert G(bs,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
  rec.update(collision_proxy=proxy.get_path_name(),component_profile='BlockAll',mobility='STATIC')
 else:
  smes.remove_collisions(mesh)
  rec.update(component_profile='NoCollision',mobility='STATIC')
 report[n]=rec
 print('HOE DENSE ARCH IMPORT PASS',n,rec)
for asset in new:assert eal.save_loaded_asset(asset,False)
out=dict(status='IMPORT PASS only; needs actual UE throughpath and capsule/vehicle traces',asset_destination=BASE,source_to_ue_axis=axis,front_axis_y_sign=ys,parts=report,clear_rect_cm=[360,420],depth_cm=820,no_ground_pavement=True,placement='root at center XY ground Z; use existing street pavement; upper volume decorative, no access; never place collision proxy visibly')
(SRC/'UE_import_validation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('HOE DENSE ARCH ASSET IMPORT PASS',len(report))
