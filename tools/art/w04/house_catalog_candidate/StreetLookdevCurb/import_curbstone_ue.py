"""Staged, independent CurbStone PBR material only. No actor, map or existing asset modification."""
import unreal as u,json,hashlib,struct,re,os
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and w.get_name()=='Chernokorye_RebuildCandidate' and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
SRC=Path(r'E:\HOE_5\HOE_U\tools\art\w04\house_catalog_candidate\StreetLookdevCurb')
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdevCurb'
assert not(eal.does_directory_exist(BASE) and eal.list_assets(BASE,recursive=True)),'Existing curb package: inspect, no overwrite.'
data=json.loads((SRC/'manifest.json').read_text(encoding='utf-8-sig'))
assert data['material_slot']=='Curb' and data['tile_cm']==[240.,24.] and data['size_px']==[1024,128]
assert data['uv0_metric_m']==[1.,1.] and sum(data['block_lengths_cm'])==240.
assert len(data['files_sha256'])==3
for f,h in data['files_sha256'].items():assert hashlib.sha256((SRC/'Maps'/f).read_bytes()).hexdigest()==h,f
def check_source_dimension(a,filename):
 raw=filename.read_bytes();assert raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR',filename
 png=list(struct.unpack('>II',raw[16:24]));assert png==data['size_px']
 checks={};errors=[]
 try:
  src=G(a,'source');checks['FTextureSource']=[int(G(src,'size_x')),int(G(src,'size_y'))]
 except Exception as e:errors.append(str(e))
 try:
  ad=eal.find_asset_data(a.get_path_name());tag=str(ad.get_tag_value('Dimensions')or '')
  mm=re.fullmatch(r'\s*(\d+)\s*[xX]\s*(\d+)\s*',tag)
  if mm:checks['UE_AssetRegistry_Dimensions']=[int(mm[1]),int(mm[2])]
  else:errors.append('AssetRegistry tag '+tag)
 except Exception as e:errors.append(str(e))
 assert checks and all(v==png for v in checks.values()),(a.get_path_name(),png,checks,errors)
 impdata=G(a,'asset_import_data');assert impdata
 actual=Path(impdata.get_first_filename());assert actual.is_file() and actual.samefile(filename),(actual,filename)
 return {'png_IHDR':png,'UE_source_dimensions':checks,'platform_size_at_import':[a.blueprint_get_size_x(),a.blueprint_get_size_y()],'import_filename':str(actual),'unavailable_methods':errors}
new=[];tex={};proof={}
for k in ('BaseColor','NormalDX','ORM'):
 filename=SRC/'Maps'/('CurbStone_'+k+'.png');name='T_W04_Pilot_CurbStone_'+k;folder=BASE+'/Textures';assert not eal.does_asset_exist(folder+'/'+name)
 t=u.AssetImportTask()
 for p,v in [('filename',str(filename)),('destination_path',folder),('destination_name',name),('automated',True),('replace_existing',False),('save',False)]:S(t,p,v)
 assets.import_asset_tasks([t]);a=u.load_asset(folder+'/'+name);assert isinstance(a,u.Texture2D)
 new.append(a);tex[k]=a
 if k=='BaseColor':S(a,'srgb',True)
 elif k=='NormalDX':
  S(a,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);S(a,'srgb',False);S(a,'flip_green_channel',False)
 else:S(a,'compression_settings',u.TextureCompressionSettings.TC_MASKS);S(a,'srgb',False)
 S(a,'address_x',u.TextureAddress.TA_WRAP);S(a,'address_y',u.TextureAddress.TA_WRAP)
 proof[k]=check_source_dimension(a,filename)
mat=assets.create_asset('M_W04_Pilot_CurbStone',BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert mat;new.append(mat)
def node(k,x,y):return ml.create_material_expression(mat,getattr(u,'MaterialExpression'+k),x,y)
def prop(n,out,p):assert ml.connect_material_property(n,out,getattr(u.MaterialProperty,p)),p
def link(a,out,b,inp):assert ml.connect_material_expressions(a,out,b,inp),(a.get_name(),out,b.get_name(),inp)
# Local UV0 input MUST be in meters: U accumulated longitudinal length, V face height/width.
# Four blocks along 2.4m tile = average 0.60 m; no transverse joints. Physical scale not tied to world compass.
uv=node('TextureCoordinate',-1050,-470);S(uv,'u_tiling',data['material_tiling'][0]);S(uv,'v_tiling',data['material_tiling'][1])
assert abs(G(uv,'u_tiling')-1/2.4)<1e-6 and abs(G(uv,'v_tiling')-1/.24)<1e-6
def sample(k,y,sampler):
 n=node('TextureSample',-750,y);S(n,'texture',tex[k]);S(n,'sampler_type',getattr(u.MaterialSamplerType,sampler));link(uv,'',n,'UVs');return n
prop(sample('BaseColor',-350,'SAMPLERTYPE_COLOR'),'RGB','MP_BASE_COLOR')
prop(sample('NormalDX',0,'SAMPLERTYPE_NORMAL'),'RGB','MP_NORMAL')
orm=sample('ORM',300,'SAMPLERTYPE_MASKS')
for ch,pp in [('R','MP_AMBIENT_OCCLUSION'),('G','MP_ROUGHNESS'),('B','MP_METALLIC')]:prop(orm,ch,pp)
S(mat,'used_with_instanced_static_meshes',True);S(mat,'used_with_spline_meshes',True);ml.recompile_material(mat)
for a in new:assert eal.save_loaded_asset(a,False),a.get_path_name()
out={'status':'IMPORT PASS; actual view/UV placement verification still required','material':mat.get_path_name(),'textures':{k:v.get_path_name()for k,v in tex.items()},'source':data,'dimension_proof':proof,'asset_count':len(new),'map_saved':False,'actor_changes':0}
(SRC/'UE_import_validation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
u.log('STREET CURBSTONE IMPORT PASS, 4 new packages only')
