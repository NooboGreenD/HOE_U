"""STAGED ONLY. Import verified DenseRowKit to dedicated pilot path; no map spawning/saving.
Run in editor only when coordinator opens Chernokorye manual pilot and grants exclusive import slot.
All inputs frozen by SHA256; refuses any existing destination assets, no replace/delete.
"""
import unreal as u,json,hashlib,math
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary
assettools=u.AssetToolsHelpers.get_asset_tools()
ml=u.MaterialEditingLibrary
smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and 'Chernokorye' in w.get_path_name() and not level.is_in_play_in_editor(), 'Open separate Chernokorye pilot editor outside PIE before running this import.'
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/DenseRowKit'
assert not(eal.does_directory_exist(BASE) and eal.list_assets(BASE,recursive=True)), 'Destination already exists or partial prior import; stop, inspect; no overwrite.'
SRC=Path(r'E:\HOE_5\HOE_U\tools\art\w04\house_catalog_candidate\DenseRowKit')
ASHLAR=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\fortress_wall_detail\03_WeatheredLookdev\Maps')
proof=json.loads((SRC/'verification.json').read_text(encoding='utf-8-sig'))
man=json.loads((SRC/'manifest.json').read_text(encoding='utf-8-sig'))
frozen=json.loads((SRC/'freeze_verified_sha256.json').read_text(encoding='utf-8-sig'))
for key,expected in frozen.items():
 p=(ASHLAR/key.split('/',1)[1]) if key.startswith('@Ashlar/') else SRC/key
 assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==expected, ('Input changed since verified freeze',key)
assert len(man)==2 and sum(len(v['parts'])for v in man.values())==14
for n,m in man.items():
 assert all(proof[n]['parts'][p['name']]['roundtrip']=='PASS' for p in m['parts'])
 assert m['party_walls_blind'] and proof[n]['party_side_ray_count']==260
 assert proof[n]['max_abs_source_x_m']<=m['footprint_m'][0]/2+.0002
 assert m['clear_door_m']==[1.10,2.24]
 assert m['stair_rise_m']<=.175 and m['stair_tread_m']>=.25
assets=[]
def imp(path,folder,name,opts=None):
 target=folder+'/'+name
 assert not eal.does_asset_exist(target),target
 t=u.AssetImportTask()
 for k,v in (('filename',str(path)),('destination_path',folder),('destination_name',name),('automated',True),('replace_existing',False),('save',False)):S(t,k,v)
 if opts:
  S(t,'options',opts);S(t,'factory',u.FbxFactory())
 assettools.import_asset_tasks([t])
 a=u.load_asset(target);assert a,(path,target,G(t,'imported_object_paths'))
 assets.append(a);return a
def fbx_ui():
 opts=u.FbxImportUI()
 for k,v in [('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)]:S(opts,k,v)
 d=G(opts,'static_mesh_import_data')
 # Existing narrow / world authoring convention: -Y/Z FBX_SCALE_ALL, explicit metres to cm=100.
 for k,v in [('combine_meshes',True),('import_uniform_scale',100.),('auto_generate_collision',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)]:S(d,k,v)
 try:S(d,'build_nanite',False)
 except Exception:pass
 return opts
def readbounds(mesh):
 a=mesh.get_bounding_box();return [a.min.x,a.min.y,a.min.z,a.max.x,a.max.y,a.max.z]
def expected_bounds(p,ys):
 a,z=[list(v)for v in p['bounds_local_m']]
 if ys<0:a[1],z[1]=-z[1],-a[1]
 return [100*x for x in a+z]
# Import and measure only brand-new mesh packages FIRST. No textures/materials if convention fails.
# Resolve one common Y reflection sign from asymmetric Trim/Doors, never independently flip pieces.
meshes={};possible={-1,1};result={}
for family,m in man.items():
 for p in m['parts']:
  n=p['name'];mesh=imp(SRC/family/p['file'],BASE+'/Meshes/'+family,n,fbx_ui())
  got=readbounds(mesh)
  opts={ys for ys in possible if max(abs(x-y)for x,y in zip(got,expected_bounds(p,ys)))<=.25}
  assert opts, ('FBX convention or bounds failed; no replacement/retry',n,got,[expected_bounds(p,a)for a in possible])
  possible=opts
  assert mesh.get_num_triangles(0)>0
  ns=smes.get_nanite_settings(mesh)
  if G(ns,'enabled'):
   S(ns,'enabled',False);smes.set_nanite_settings(mesh,ns,True)
  assert not G(smes.get_nanite_settings(mesh),'enabled')
  meshes[n]=mesh
  result[n]={'asset':mesh.get_path_name(),'bounds_cm':got,'triangles':mesh.get_num_triangles(0),'family':family}
assert len(possible)==1,('Ambiguous signed coordinate calibration; do not place units',possible)
ys=next(iter(possible))
def source_to_ue(v):return [100*v[0],100*v[1]*ys,100*v[2]]
# Exact material identities and UV scales from prepared source.
# Generated maps are sRGB BaseColor, separate linear roughness, OpenGL +Y Normal.
MAPS={
 'W04_Lime':('LimePlaster',(.72,.72)),
 'W04_LimeWarm':('LimeWarm',(.72,.72)),
 'W04_Oak':('WeatheredOak',(1.,1.)),
 'W04_OakDark':('OakDark',(1.,1.)),
 'W04_Slate':('OldSlate',(2.3,2.3)),
 'W04_Tile':('OldTile',(2.3,2.3))}
CONSTANTS={
 'W04_Iron':((.12,.115,.105),.48,.85),
 'W04_Copper':((.29,.16,.085),.49,.78),
 'W04_Glass':((.20,.23,.22),.28,.12),
 'W04_Lamp':((.78,.45,.16),.32,0.)}
materials={}
def node(m,k,x,y):return ml.create_material_expression(m,getattr(u,'MaterialExpression'+k),x,y)
def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(a.get_name(),out,b.get_name(),inp)
def prop(n,out,p):assert ml.connect_material_property(n,out,getattr(u.MaterialProperty,p)),p
def scalar(m,k,v,x,y):
 n=node(m,'ScalarParameter',x,y);S(n,'parameter_name',k);S(n,'default_value',v);return n
def uv_node(m,scale):
 n=node(m,'TextureCoordinate',-1050,-470);S(n,'u_tiling',scale[0]);S(n,'v_tiling',scale[1]);return n
def sample(m,uv,t,name,y,sampler):
 n=node(m,'TextureSample',-750,y);S(n,'texture',t);S(n,'sampler_type',getattr(u.MaterialSamplerType,sampler));link(uv,'',n,'UVs');return n
def tex(file,name,kind,flip=False):
 a=imp(file,BASE+'/Textures','T_DensePilot_'+name)
 assert isinstance(a,u.Texture2D)
 if kind=='BaseColor':S(a,'srgb',True)
 elif kind=='Normal':
  S(a,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);S(a,'srgb',False);S(a,'flip_green_channel',flip)
 else:
  S(a,'compression_settings',u.TextureCompressionSettings.TC_MASKS);S(a,'srgb',False)
 return a
used=set(x for m in man.values()for p in m['parts']for x in p['material_slots'])
assert used==set(MAPS)|set(CONSTANTS)|{'W04_Ashlar'},used
for k in sorted(used):
 name='M_DensePilot_'+k
 mat=assettools.create_asset(name,BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert mat;assets.append(mat);materials[k]=mat
 S(mat,'used_with_instanced_static_meshes',True)
 if k in MAPS:
  family,scale=MAPS[k];uv=uv_node(mat,scale)
  for kind,ysamp,out,sampler,pp in [('BaseColor',-350,'RGB','SAMPLERTYPE_COLOR','MP_BASE_COLOR'),('Normal',0,'RGB','SAMPLERTYPE_NORMAL','MP_NORMAL'),('Roughness',250,'R','SAMPLERTYPE_MASKS','MP_ROUGHNESS')]:
   a=tex(SRC/'Maps'/(family+'_'+kind+'.png'),family+'_'+kind,kind,kind=='Normal')
   prop(sample(mat,uv,a,kind,ysamp,sampler),out,pp)
  prop(scalar(mat,'Metallic',0.,-750,420),'','MP_METALLIC')
 elif k=='W04_Ashlar':
  uv=uv_node(mat,(1/6.1,1/4.0))
  base=tex(ASHLAR/'Ashlar_BaseColor.png','Ashlar_BaseColor','BaseColor')
  normal=tex(ASHLAR/'Ashlar_NormalDX.png','Ashlar_NormalDX','Normal',False)
  orm=tex(ASHLAR/'Ashlar_ORM.png','Ashlar_ORM','ORM')
  prop(sample(mat,uv,base,'BaseColor',-350,'SAMPLERTYPE_COLOR'),'RGB','MP_BASE_COLOR')
  prop(sample(mat,uv,normal,'Normal',0,'SAMPLERTYPE_NORMAL'),'RGB','MP_NORMAL')
  a=sample(mat,uv,orm,'ORM',300,'SAMPLERTYPE_MASKS')
  for ch,pp in [('R','MP_AMBIENT_OCCLUSION'),('G','MP_ROUGHNESS'),('B','MP_METALLIC')]:prop(a,ch,pp)
 else:
  c,r,metal=CONSTANTS[k];n=node(mat,'VectorParameter',-750,-350);S(n,'parameter_name','Tint');S(n,'default_value',u.LinearColor(*c,1));prop(n,'RGB','MP_BASE_COLOR')
  prop(scalar(mat,'Roughness',r,-750,180),'','MP_ROUGHNESS');prop(scalar(mat,'Metallic',metal,-750,360),'','MP_METALLIC')
  if k=='W04_Glass':
   S(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);S(mat,'two_sided',True)
   S(mat,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
   prop(scalar(mat,'Opacity',.40,-750,540),'','MP_OPACITY')
  if k=='W04_Lamp':
   e=node(mat,'Multiply',-380,-150);link(n,'RGB',e,'A');link(scalar(mat,'Glow',.8,-750,-170),'',e,'B');prop(e,'','MP_EMISSIVE_COLOR')
 ml.recompile_material(mat)
def disable_nanite(mesh):
 ns=smes.get_nanite_settings(mesh)
 if G(ns,'enabled'):S(ns,'enabled',False);smes.set_nanite_settings(mesh,ns,True)
 assert not G(smes.get_nanite_settings(mesh),'enabled')
for family,m in man.items():
 for p in m['parts']:
  n=p['name'];mesh=meshes[n]
  slots=G(mesh,'static_materials');matched=[]
  for i,s in enumerate(slots):
   candidates=(str(G(s,'material_slot_name')),str(G(s,'imported_material_slot_name')))
   key=next((x for x in candidates if x in materials),None);assert key,(n,candidates)
   mesh.set_material(i,materials[key]);matched.append(key)
  assert set(matched)==set(p['material_slots']), (n,matched,p['material_slots'])
  rec=result[n];rec.update(material_slots=matched,relative_pivot_cm=source_to_ue(p['pivot_source_m']),bounds_error_cm=max(abs(x-y)for x,y in zip(rec['bounds_cm'],expected_bounds(p,ys))))
  if n.endswith(('_Shell','_FloorsStairs','_Glass')):
   # Separate independent complex collision proxy from exact verified structural surface.
   # The render SM references proxy; never spawn proxy as a visible actor.
   dest=BASE+'/Collision/'+family+'/'+n+'_Collision'
   assert not eal.does_asset_exist(dest)
   proxy=eal.duplicate_asset(mesh.get_path_name().split('.')[0],dest)
   assert proxy and proxy!=mesh
   assets.append(proxy);disable_nanite(proxy)
   assert max(abs(x-y)for x,y in zip(readbounds(proxy),readbounds(mesh)))<=.001
   S(mesh,'complex_collision_mesh',proxy);assert G(mesh,'complex_collision_mesh')==proxy
   body=G(mesh,'body_setup');assert body
   S(body,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
   assert G(body,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
   rec.update(collision='Static complex proxy',collision_proxy=proxy.get_path_name(),component_profile='BlockAll',mobility='STATIC')
  elif '_Door' in n:
   # Movable rigid door: simple box only, preserve exact measured hinge local transform.
   smes.remove_collisions(mesh);smes.add_simple_collisions(mesh,u.ScriptCollisionShapeType.BOX)
   body=G(mesh,'body_setup');assert body
   S(body,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_DEFAULT)
   rec.update(collision='Simple box',component_profile='BlockAllDynamic',mobility='MOVABLE')
  else:
   # Decorative roof/trim should not block real door/stair route in this first non-rooftop pilot.
   smes.remove_collisions(mesh)
   rec.update(collision='None; set component NoCollision at manual placement',component_profile='NoCollision',mobility='STATIC')
  print('HOE DENSE PILOT VERIFIED',n,rec)
# Write only new asset packages, no map save or spawning. Stop on any failed preflight.
for a in assets:assert eal.save_loaded_asset(a,False),a.get_path_name()
thresholds={}
for family,m in man.items():
 W,D=m['footprint_m'];dx=W*.28
 q=[dict(center_cm=source_to_ue([s*dx,s*(D/2+.17),.05]),extent_cm=[68.,16.5,5.])for s in (-1,1)]
 if 'CraftHome' in family:q.append(dict(center_cm=source_to_ue([-W*.15,D/2+.17,.05]),extent_cm=[165.5,16.5,5.]))
 thresholds[family]=q
report=dict(threshold_simple_collision_boxes=thresholds,status='IMPORT PASS only; no scene placement or gameplay trace',asset_destination=BASE,source_to_ue_axis=dict(x=1,y=ys,z=1,meters_to_cm=100),source_front_axis='+Y',ue_front_axis_y_sign=ys,import_scale=100,parts=result,placement_requirements=['Use relative_pivot_cm for every part at common family root','Apply component collision profiles from report','Never place proxy as visual','Hinge transform own local pivot; check door sweep manually','No roof access until collision prototype validated','Attach invisible simple box collision for visual threshold steps from threshold_simple_collision_boxes, not entire decorative Trim'])
(SRC/'UE_import_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOE DENSE ROW PILOT ASSETS ONLY PASS',len(result),'Y sign',ys)

