"""Staged, independent UpperCivicHall import. Existing city assets and actors read-only; no map writes."""
import unreal as u,json,hashlib,os
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools()
smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and w.get_name()=='Chernokorye_RebuildCandidate' and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
SRC=Path(r'E:\HOE_5\HOE_U\tools\art\w04\house_catalog_candidate\UpperCivicHall')
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/UpperCivicHall'
MB='/Game/HOE/World/West/Chernokorye/RebuildPilot/DenseRowKit/Materials'
LB='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev'
assert not(eal.does_directory_exist(BASE) and eal.list_assets(BASE,recursive=True)),'Existing Civic candidate: stop, inspect; no overwrite.'
prior=json.loads((SRC.parent/'DenseRowKit'/'UE_import_validation.json').read_text(encoding='utf-8-sig'))
assert prior['status'].startswith('IMPORT PASS')
axis=prior['source_to_ue_axis'];assert axis=={'x':1,'y':-1,'z':1,'meters_to_cm':100},axis
look=json.loads((SRC.parent/'StreetLookdev'/'UE_import_validation.json').read_text(encoding='utf-8-sig'))
assert look['status']=='PASS' and look['materials']['FoundationStone']['source']['pixel_size']==1024
man=json.loads((SRC/'manifest.json').read_text(encoding='utf-8-sig'))
proof=json.loads((SRC/'verification.json').read_text(encoding='utf-8-sig'))
frozen=json.loads((SRC/'freeze_verified_sha256.json').read_text(encoding='utf-8-sig'))
assert len(frozen)==len(man['parts'])==9
assert set(frozen)=={p['file']for p in man['parts']}
for f,h in frozen.items():
 assert hashlib.sha256((SRC/f).read_bytes()).hexdigest()==h,('Civic source changed since verified freeze',f)
assert man['footprint_m']==[23.6,22.0] and man['origin_m']==[0,0,0]
assert proof['actual_shell_opening_rays']==5670 and proof['actual_full_gallery_depth_rays']==405 and proof['actual_stair_tread_measurements']==112
assert all(proof['parts'][p['name']]['actual_FBXReread']=='PASS' and proof['parts'][p['name']]['UV0'] and proof['parts'][p['name']]['bounds_error_m']<.00002 for p in man['parts'])
def imp(p):
 name=p['name'];folder=BASE+'/Meshes'
 assert not eal.does_asset_exist(folder+'/'+name)
 opts=u.FbxImportUI()
 for k,v in [('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)]:S(opts,k,v)
 d=G(opts,'static_mesh_import_data')
 for k,v in [('combine_meshes',True),('import_uniform_scale',100.),('auto_generate_collision',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),('build_nanite',False)]:S(d,k,v)
 t=u.AssetImportTask()
 for k,v in [('filename',str(SRC/p['file'])),('destination_path',folder),('destination_name',name),('automated',True),('replace_existing',False),('save',False),('options',opts),('factory',u.FbxFactory())]:S(t,k,v)
 assets.import_asset_tasks([t]);mesh=u.load_asset(folder+'/'+name);assert isinstance(mesh,u.StaticMesh),(name,G(t,'imported_object_paths'))
 return mesh
def bounds(mesh):
 bb=mesh.get_bounding_box();return [bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z]
def expected(p):
 lo,hi=[list(x)for x in p['bounds_local_m']]
 lo[1],hi[1]=-hi[1],-lo[1]
 return [100*x for x in lo+hi]
def nonanite(mesh):
 n=smes.get_nanite_settings(mesh)
 if G(n,'enabled'):S(n,'enabled',False);smes.set_nanite_settings(mesh,n,True)
 assert not G(smes.get_nanite_settings(mesh),'enabled')
new=[];report={};meshes={}
# Import exactly 9 new mesh packages, verify all local bounds and source materials before making any material/proxy.
for p in man['parts']:
 n=p['name'];mesh=imp(p);new.append(mesh);meshes[n]=mesh;nonanite(mesh)
 bb=bounds(mesh);err=max(abs(x-y)for x,y in zip(bb,expected(p)));assert err<=.25,(n,bb,expected(p),err)
 ts=mesh.get_num_triangles(0);source_t=proof['parts'][n]['triangles'];assert ts>0
 # FBX import may remove degenerate triangulations of arch endpoints; record actual count.
 # A loss >2% is not the verified source shape. No package is saved in that case.
 assert abs(ts-source_t)<=max(2,source_t*.02),(n,ts,source_t)
 x,y,z=p['pivot_source_m'];assert p['pivot_source_m']==proof['parts'][n]['pivot_source_m']
 rec=dict(asset=mesh.get_path_name(),bounds_cm=bb,bounds_error_cm=err,relative_pivot_cm=[100*x,-100*y,100*z],triangles=ts,source_triangulated_faces=source_t,triangle_delta=ts-source_t)
 matched=[]
 for slot in G(mesh,'static_materials'):
  keys=(str(G(slot,'material_slot_name')),str(G(slot,'imported_material_slot_name')))
  k=next((x for x in keys if x in p['materials']),None);assert k,(n,keys,p['materials']);matched.append(k)
 assert set(matched)==set(p['materials']),(n,matched,p['materials']);rec['slot_ids']=matched
 report[n]=rec
# Read-only verified W04 material/texture package references. New civic stone uses the same authored stone
# maps but physically sized 60 cm wide ×30 cm high blocks. Landscape/road/foundation materials untouched.
keys={k for p in man['parts']for k in p['materials']}
materials={k:u.load_asset(MB+'/M_DensePilot_'+k)for k in keys if k!='W04_Ashlar'}
assert all(materials.values()) and 'W04_Slate' in materials
textures={k:u.load_asset(look['materials']['FoundationStone']['textures'][k])for k in ('BaseColor','NormalDX','ORM')}
assert all(isinstance(a,u.Texture2D)for a in textures.values())
assert G(textures['BaseColor'],'srgb') and not G(textures['NormalDX'],'srgb') and not G(textures['ORM'],'srgb')
assert G(textures['NormalDX'],'compression_settings')==u.TextureCompressionSettings.TC_NORMALMAP
mat=assets.create_asset('M_W04_CivicAshlar',BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert mat;new.append(mat)
def node(k,x,y):return ml.create_material_expression(mat,getattr(u,'MaterialExpression'+k),x,y)
def prop(n,out,p):assert ml.connect_material_property(n,out,getattr(u.MaterialProperty,p)),p
def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(a.get_name(),out,b.get_name(),inp)
size=node('Constant3Vector',-1400,-500);S(size,'constant',u.LinearColor(480,480,360,1))
def sample(k,y,sampler,normal=False):
 t=node('TextureObject',-1400,y);S(t,'texture',textures[k]);S(t,'sampler_type',getattr(u.MaterialSamplerType,sampler))
 f=node('MaterialFunctionCall',-1000,y);n='WorldAlignedNormal' if normal else 'WorldAlignedTexture'
 fn=u.load_asset('/Engine/Functions/Engine_MaterialFunctions01/Texturing/'+n+'.'+n);assert fn
 if hasattr(f,'set_material_function'):f.set_material_function(fn)
 else:S(f,'material_function',fn)
 if hasattr(f,'update_from_function_resource'):f.update_from_function_resource()
 link(t,'',f,'TextureObject');link(size,'',f,'TextureSize');return f
prop(sample('BaseColor',-350,'SAMPLERTYPE_COLOR'),'XYZ Texture','MP_BASE_COLOR')
prop(sample('NormalDX',50,'SAMPLERTYPE_NORMAL',True),'XYZ Texture','MP_NORMAL')
orm=sample('ORM',450,'SAMPLERTYPE_MASKS')
for i,pname in enumerate(('MP_AMBIENT_OCCLUSION','MP_ROUGHNESS','MP_METALLIC')):
 ch=node('ComponentMask',-450,400+i*160)
 for j,c in enumerate(('r','g','b','a')):S(ch,c,i==j)
 link(orm,'XYZ Texture',ch,'');prop(ch,'',pname)
S(mat,'used_with_instanced_static_meshes',True);ml.recompile_material(mat);materials['W04_Ashlar']=mat
assert set(materials)==keys and all(materials.values())
for p in man['parts']:
 n=p['name'];mesh=meshes[n];rec=report[n]
 for i,k in enumerate(rec['slot_ids']):mesh.set_material(i,materials[k]);assert mesh.get_material(i)==materials[k]
 rec['material_paths']=[materials[k].get_path_name()for k in rec['slot_ids']]
 if n.endswith(('_Shell','_Glass','_FloorsStairs','_StairGuards')):
  dest=BASE+'/Collision/'+n+'_Collision';assert not eal.does_asset_exist(dest)
  proxy=eal.duplicate_asset(mesh.get_path_name().split('.')[0],dest);assert proxy and proxy!=mesh;new.append(proxy);nonanite(proxy)
  assert proxy.get_num_triangles(0)==mesh.get_num_triangles(0) and proxy.get_num_vertices(0)==mesh.get_num_vertices(0)
  assert max(abs(x-y)for x,y in zip(bounds(proxy),bounds(mesh)))<=.001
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
# No asset saves before complete material assignment + geometry/pivot/proxy checks. No map saves or actor changes.
for a in new:assert eal.save_loaded_asset(a,False),a.get_path_name()
out={'status':'IMPORT PASS; actual delayed collision readback and manual placement still required','asset_destination':BASE,'source_to_ue_axis':axis,'front_axis_y_sign':-1,'parts':report,'new_asset_count':len(new),'civic_stone_world_tile_cm':[480,480,360],'civic_stone_nominal_blocks_cm':[60,30],'source_textures_read_only':{k:v.get_path_name()for k,v in textures.items()},'footprint_cm':[2360,2200],'actor_changes':0,'map_saved':False}
(SRC/'UE_import_validation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
u.log('UPPER CIVIC IMPORT PASS '+str(len(report))+' meshes, '+str(len(new))+' new packages; no map changes')
