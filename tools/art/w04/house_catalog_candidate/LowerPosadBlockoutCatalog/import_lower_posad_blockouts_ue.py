"""Staged: import 6 verified LOWER POSAD BLOCKOUTS only. No level/actor changes or existing-asset edits."""
import unreal as u,json,hashlib,os
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools()
smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and w.get_name()=='Chernokorye_RebuildCandidate' and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
SRC=Path(r'E:\HOE_5\HOE_U\tools\art\w04\house_catalog_candidate\LowerPosadBlockoutCatalog')
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/LowerPosadBlockoutCatalog'
MB='/Game/HOE/World/West/Chernokorye/RebuildPilot/DenseRowKit/Materials'
LB='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials'
assert not(eal.does_directory_exist(BASE) and eal.list_assets(BASE,recursive=True)),'Existing blockout destination: stop, inspect; no overwrite.'
prior=json.loads((SRC.parent/'DenseRowKit'/'UE_import_validation.json').read_text(encoding='utf-8-sig'))
assert prior['status'].startswith('IMPORT PASS')
axis=prior['source_to_ue_axis'];assert axis=={'x':1,'y':-1,'z':1,'meters_to_cm':100}
look=json.loads((SRC.parent/'StreetLookdev'/'UE_import_validation.json').read_text(encoding='utf-8-sig'));assert look['status']=='PASS'
man=json.loads((SRC/'manifest.json').read_text(encoding='utf-8-sig'))
proof=json.loads((SRC/'verification.json').read_text(encoding='utf-8-sig'))
frozen=json.loads((SRC/'freeze_verified_sha256.json').read_text(encoding='utf-8-sig'))
assert len(man)==6 and set(man)==set(proof) and len(frozen)==42
assert {m['catalog_code']for m in man.values()}=={'E6','F7','G8','H9','J10','K11'}
expected_files={family+'/'+p['file']for family,m in man.items()for p in m['parts']};assert expected_files==set(frozen)
for f,hh in frozen.items():
 assert hashlib.sha256((SRC/f).read_bytes()).hexdigest()==hh,('Verified blockout changed',f)
assert sum(v['actual_shell_opening_rays']for v in proof.values())==2100
assert sum(v['actual_blind_party_rays']for v in proof.values())==2299
assert sum(v['actual_stair_treads']for v in proof.values())==108
assert sum(v['actual_full_passage_rays']for v in proof.values())==1200
for n,m in man.items():
 assert m['status'].startswith('BLOCKOUT ONLY') and len(m['parts'])==7
 assert m['ground_pivot_m']==[0,0,0] and m['street_front_source']=='+Y' and m['entry_datum_m']==.2 and m['door_clear_m']==[1.1,2.24]
 assert all(proof[n]['parts'][p['name']]['actual_FBXReread']=='PASS' and proof[n]['parts'][p['name']]['UV0'] and proof[n]['parts'][p['name']]['bounds_error_m']<.00002 for p in m['parts'])
 if m['catalog_code']=='J10':assert m['clear_carriage_passage_m']==[2.4,2.6,14.] and proof[n]['actual_full_passage_rays']==1200
 # Party envelope measured from all source parts at intended pivot.
 lo,hi=proof[n]['all_local_x_bounds_m'];assert lo>=-m['footprint_m'][0]/2-.002
 if m['catalog_code']!='H9':assert hi<=m['footprint_m'][0]/2+.002
keys={k for m in man.values()for p in m['parts']for k in p['materials']}
materials={k:u.load_asset(MB+'/M_DensePilot_'+k)for k in keys}
# Keep varied lime and slate/clay roofs; reuse approved StreetLookdev tonal variant and world-aligned small masonry.
for k,v in {'W04_Lime':'WarmPlaster','W04_Oak':'WeatheredOak','W04_Ashlar':'FoundationStone'}.items():
 if k in keys:materials[k]=u.load_asset(LB+'/M_W04_Pilot_'+v)
assert all(materials.values()) and set(materials)==keys
def imp(family,p):
 n=p['name'];folder=BASE+'/Meshes/'+family
 assert not eal.does_asset_exist(folder+'/'+n)
 opts=u.FbxImportUI()
 for k,v in [('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)]:S(opts,k,v)
 d=G(opts,'static_mesh_import_data')
 for k,v in [('combine_meshes',True),('import_uniform_scale',100.),('auto_generate_collision',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),('build_nanite',False)]:S(d,k,v)
 t=u.AssetImportTask()
 for k,v in [('filename',str(SRC/family/p['file'])),('destination_path',folder),('destination_name',n),('automated',True),('replace_existing',False),('save',False),('options',opts),('factory',u.FbxFactory())]:S(t,k,v)
 assets.import_asset_tasks([t]);mesh=u.load_asset(folder+'/'+n);assert isinstance(mesh,u.StaticMesh),(n,G(t,'imported_object_paths'))
 return mesh
def bounds(mesh):
 bb=mesh.get_bounding_box();return [bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z]
def expected(p):
 lo,hi=[list(x)for x in p['bounds_local_m']];lo[1],hi[1]=-hi[1],-lo[1]
 return [100*x for x in lo+hi]
def nonanite(mesh):
 n=smes.get_nanite_settings(mesh)
 if G(n,'enabled'):S(n,'enabled',False);smes.set_nanite_settings(mesh,n,True)
 assert not G(smes.get_nanite_settings(mesh),'enabled')
def source_to_ue(v):return [100*v[0],-100*v[1],100*v[2]]
new=[];parts={};placement={}
for family,m in man.items():
 for p in m['parts']:
  n=p['name'];mesh=imp(family,p);new.append(mesh);nonanite(mesh)
  bb=bounds(mesh);exp=expected(p);err=max(abs(x-y)for x,y in zip(bb,exp));assert err<=.25,(n,bb,exp,err)
  sourceproof=proof[family]['parts'][n];tr=mesh.get_num_triangles(0);source_t=sourceproof['triangles'];assert tr>0 and abs(tr-source_t)<=max(8,source_t*.02),(n,tr,source_t)
  assert p['pivot_source_m']==sourceproof['pivot_m']
  rec=dict(asset=mesh.get_path_name(),family=family,catalog_code=m['catalog_code'],bounds_cm=bb,bounds_error_cm=err,relative_pivot_cm=source_to_ue(p['pivot_source_m']),triangles=tr,source_triangles=source_t,triangle_delta=tr-source_t)
  used=[]
  for i,s in enumerate(G(mesh,'static_materials')):
   kk=(str(G(s,'material_slot_name')),str(G(s,'imported_material_slot_name')))
   key=next((x for x in kk if x in p['materials']),None);assert key,(n,kk,p['materials'])
   mesh.set_material(i,materials[key]);assert mesh.get_material(i)==materials[key];used.append(key)
  assert set(used)==set(p['materials']),(n,used,p['materials'])
  rec['material_slots']=used;rec['material_paths']=[materials[k].get_path_name()for k in used]
  if n.endswith(('_Shell','_Glass','_FloorsStairs')):
   dest=BASE+'/Collision/'+family+'/'+n+'_Collision';assert not eal.does_asset_exist(dest)
   proxy=eal.duplicate_asset(mesh.get_path_name().split('.')[0],dest);assert proxy and proxy!=mesh;new.append(proxy);nonanite(proxy)
   assert max(abs(x-y)for x,y in zip(bounds(proxy),bounds(mesh)))<=.001
   assert proxy.get_num_triangles(0)==mesh.get_num_triangles(0) and proxy.get_num_vertices(0)==mesh.get_num_vertices(0)
   assert [str(G(s,'material_slot_name'))for s in G(proxy,'static_materials')]==[str(G(s,'material_slot_name'))for s in G(mesh,'static_materials')]
   S(mesh,'complex_collision_mesh',proxy);assert G(mesh,'complex_collision_mesh')==proxy
   bs=G(mesh,'body_setup');assert bs;S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
   assert G(bs,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
   rec.update(collision_proxy=proxy.get_path_name(),proxy_triangles=proxy.get_num_triangles(0),component_profile='BlockAll',mobility='STATIC')
  elif '_Door' in n:
   smes.remove_collisions(mesh);smes.add_simple_collisions(mesh,u.ScriptCollisionShapeType.BOX)
   S(G(mesh,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_DEFAULT)
   rec.update(component_profile='BlockAllDynamic',mobility='MOVABLE')
  else:
   smes.remove_collisions(mesh);rec.update(component_profile='NoCollision',mobility='STATIC')
  parts[n]=rec
 # Authoritative source-derived placement coordinates for parent; no spawned actors. Door centers independent of hinges.
 W,D=m['footprint_m'];ports=[]
 for o in m['window_and_door_voids']:
  x0,x1,z0,z1=o['box'];k=o['kind'];s=o['side']
  if k not in ('pedestrian door','open shop/service bay','carriage through passage'):continue
  assert o['axis']=='Y'
  ports.append({'kind':k,'source_side':s,'center_ground_cm':source_to_ue([(x0+x1)/2,s*D/2,z0]),'clear_width_cm':100*(x1-x0),'clear_height_cm':100*(z1-z0),'portal_direction_ue_y':-s})
 shell=next(p for p in m['parts']if p['name'].endswith('_Shell'))
 roof=next(p for p in m['parts']if p['name'].endswith('_Roof'))
 pl={'family':family,'catalog_code':m['catalog_code'],'status':'BLOCKOUT ONLY - not finished interior, gameplay or visual proof','source_pivot_cm':[0,0,0],'front_ue_axis':'-Y','footprint_cm':[100*W,100*D],'floor_levels_cm':[round(100*z,4)for z in m['floor_levels_m']],'threshold_z_cm':20.,'party_wall_contract':m['party_wall_contract'],'roof_kind':m['roof_kind'],'shell_bounds_cm':parts[shell['name']]['bounds_cm'],'roof_bounds_cm':parts[roof['name']]['bounds_cm'],'parts':[parts[p['name']]for p in m['parts']],'portal_clear_envelopes':ports,'stair_reserve_boxes_cm':[[100*x0,100*x1,-100*y1,-100*y0]for x0,x1,y0,y1 in m['stairs_reserve_m']],'replacement_contract':'same root transform and parcel/floor/entry datums, no actor scaling; fit terrain/foundations after survey'}
 if m['catalog_code']=='J10':
  pl['clear_carriage_passage_cm']=[240.,260.,1400.];pl['source_full_depth_clear_rays']=1200
  pl['passage_note']='No floor slab in lane; physical continuous ground/road required, do not close apertures or spawn trim collision. Verify actual delayed engine line and character sweeps after placement.'
 placement[family]=pl
assert len(parts)==42 and len(placement)==6 and len(new)==60
# All required checks complete; only the 60 fresh packages may be saved. No level/actor writes.
for a in new:assert eal.save_loaded_asset(a,False),a.get_path_name()
out={'status':'IMPORT PASS - BLOCKOUT ONLY; placement, delayed UE collision and visual QA required','asset_destination':BASE,'source_to_ue_axis':axis,'parts':parts,'placement_manifest':placement,'source_proof':{'opening_rays':2100,'party_rays':2299,'stair_treads':108,'j10_clear_through_rays':1200},'new_asset_count':len(new),'map_saved':False,'actor_changes':0}
(SRC/'UE_import_validation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
(SRC/'UE_placement_manifest.json').write_text(json.dumps({'status':'BLOCKOUT ONLY - no level placement yet','asset_destination':BASE,'front_ue_axis':'-Y','unit_types':placement},indent=2),encoding='utf-8')
u.log('LOWER POSAD BLOCKOUT IMPORT PASS 42 meshes, 18 precise collision proxies, no map writes')
