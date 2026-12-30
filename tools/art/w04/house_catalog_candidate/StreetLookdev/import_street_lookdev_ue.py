"""Source-only staged. Creates new UE materials only; does not change any actors, meshes, map, originals."""
import unreal as u,json,hashlib,struct,re
from pathlib import Path
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary
assettools=u.AssetToolsHelpers.get_asset_tools()
ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and w.get_name()=='Chernokorye_RebuildCandidate' and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
SRC=Path(r'E:\HOE_5\HOE_U\tools\art\w04\house_catalog_candidate\StreetLookdev')
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev'
assert not(eal.does_directory_exist(BASE) and eal.list_assets(BASE,recursive=True)), 'Existing import: stop, inspect; no overwrite.'
data=json.loads((SRC/'manifest.json').read_text(encoding='utf-8-sig'))
for f,h in data.pop('files_sha256').items():
 assert hashlib.sha256((SRC/'Maps'/f).read_bytes()).hexdigest()==h,f
result={};assets=[];dimension_proof={}
def check_source_dimension(asset,filename,expected):
 # UE 5.8 Texture2D.cpp::GetAssetRegistryTags reads GetImportedSize() = Source.GetLogicalSize().
 # Blueprint_GetSizeX/Y are platform/resource-size queries and can return pending or cooked sizes.
 raw=filename.read_bytes()
 assert raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR',filename
 png=list(struct.unpack('>II',raw[16:24]));assert png==[expected,expected],(filename,png,expected)
 checks={};errors=[]
 try:
  src=G(asset,'source'); checks['FTextureSource']=[int(G(src,'size_x')),int(G(src,'size_y'))]
 except Exception as e:errors.append(str(e))
 try:
  ad=eal.find_asset_data(asset.get_path_name())
  tag=str(ad.get_tag_value('Dimensions') or '')
  mm=re.fullmatch(r'\s*(\d+)\s*[xX×]\s*(\d+)\s*',tag)
  if mm:checks['UE_AssetRegistry_Dimensions']=[int(mm[1]),int(mm[2])]
  else:errors.append('AssetRegistry tag: '+tag)
 except Exception as e:errors.append(str(e))
 # Require one actual editor source size (not PNG alone), and every available authoritative source must agree.
 assert checks and all(v==png for v in checks.values()),(asset.get_path_name(),png,checks,errors)
 impdata=G(asset,'asset_import_data');assert impdata
 actual=Path(impdata.get_first_filename());assert actual.is_file() and actual.samefile(filename),(actual,filename)
 return {'png_IHDR':png,'UE_source_dimensions':checks,'platform_size_at_import':[asset.blueprint_get_size_x(),asset.blueprint_get_size_y()],'import_filename':str(actual),'unavailable_methods':errors}
for family,info in data.items():
 textures={}
 kinds=['BaseColor','NormalDX','ORM' if 'world_tile_cm' in info else 'Roughness']
 for kind in kinds:
  name='T_W04_Pilot_'+family+'_'+kind
  folder=BASE+'/Textures';path=folder+'/'+name
  assert not eal.does_asset_exist(path)
  t=u.AssetImportTask()
  for k,v in [('filename',str(SRC/'Maps'/(family+'_'+kind+'.png'))),('destination_path',folder),('destination_name',name),('automated',True),('replace_existing',False),('save',False)]:S(t,k,v)
  assettools.import_asset_tasks([t]);a=u.load_asset(path)
  assert isinstance(a,u.Texture2D);assets.append(a);textures[kind]=a
  if kind=='BaseColor':S(a,'srgb',True)
  elif kind=='NormalDX':
   S(a,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);S(a,'srgb',False);S(a,'flip_green_channel',False)
  else:S(a,'compression_settings',u.TextureCompressionSettings.TC_MASKS);S(a,'srgb',False)
  dimension_proof[name]=check_source_dimension(a,SRC/'Maps'/(family+'_'+kind+'.png'),info['pixel_size'])
 name='M_W04_Pilot_'+family
 m=assettools.create_asset(name,BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert m;assets.append(m)
 def node(k,x,y):return ml.create_material_expression(m,getattr(u,'MaterialExpression'+k),x,y)
 def prop(n,out,p):assert ml.connect_material_property(n,out,getattr(u.MaterialProperty,p)),(family,p)
 def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(family,a.get_name(),out,b.get_name(),inp)
 if 'world_tile_cm' in info:
  size=node('Constant3Vector',-1400,-500);S(size,'constant',u.LinearColor(*info['world_tile_cm'],1))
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
 else:
  uv=node('TextureCoordinate',-1050,-470);S(uv,'u_tiling',info['uv_scale'][0]);S(uv,'v_tiling',info['uv_scale'][1])
  for kind,y,out,sampler,p in [('BaseColor',-350,'RGB','SAMPLERTYPE_COLOR','MP_BASE_COLOR'),('NormalDX',0,'RGB','SAMPLERTYPE_NORMAL','MP_NORMAL'),('Roughness',250,'R','SAMPLERTYPE_MASKS','MP_ROUGHNESS')]:
   a=node('TextureSample',-750,y);S(a,'texture',textures[kind]);S(a,'sampler_type',getattr(u.MaterialSamplerType,sampler));link(uv,'',a,'UVs');prop(a,out,p)
 S(m,'used_with_instanced_static_meshes',True);S(m,'used_with_spline_meshes',True)
 try:S(m,'used_with_nanite',True)
 except Exception:pass
 ml.recompile_material(m)
 result[family]={'material':m.get_path_name(),'textures':{k:v.get_path_name()for k,v in textures.items()},'source':info}
# No world or existing assets touched. Save only new packages.
for a in assets:assert eal.save_loaded_asset(a,False),a.get_path_name()
(SRC/'UE_import_validation.json').write_text(json.dumps({'status':'PASS','materials':result,'new_assets':len(assets),'map_modified':False,'texture_dimension_proof':dimension_proof},indent=2))
u.log('STREETLOOKDEV IMPORT PASS '+str(len(assets))+' new assets')

