"""Root-controlled transactional public city stages (street V4, B055 V4, R1 pedestrian connector, garden). Exact chained core/extra and only named packages. No ordinary Play."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ['HOE_C1_PUBLIC_STAGE_MODE'];stage=os.environ['HOE_C1_PUBLIC_STAGE'];assert mode in('preflight','assemble','readback') and stage in('STREET','B055','R1','GARDEN','B055_PROPS','MIDSPINE','RIGHTCONTOUR','ORCHARD','LANTERNS','BRANCHSTREETS','GARDENPRECINCT','WOODLAND');R=Path(r'E:/HOE_5/HOE_U/tools/ue-editor');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';mapfile=R.parent.parent/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';AS='/Game/HOE/World/West/Chernokorye/RebuildPilot/';GATE='C1LowerStreetSkeleton_TemporaryGardenGate';GATEPKG=AS+'LowerStreetSkeleton/SM_W04_LowerStreetSkeletonV4_TemporaryGardenGate'
CFG={
 'STREET':dict(file='assemble_chernokorye_lower_street_skeleton_v4.py',sha='4CAC93FC2EC50E39150CB8CD6D8717C290231F0E53AE932795031700FA391E43',stem='lower_street_skeleton_v4',action='HOE_C1_STREET_SKELETON_ACTION',prefix='HOE_C1_STREET',status='LOWER_STREET_SKELETON',labels=['C1LowerStreetSkeleton_ConnectedPedestrian',GATE],packages=[AS+'LowerStreetSkeleton/SM_W04_LowerStreetSkeletonV4_ConnectedWalkway',GATEPKG],cells=463),
 'B055':dict(file='assemble_chernokorye_B055_open_forecourt_v4.py',sha='58C97DA3E384C2475BAD3289EA953674ABFC68195D742408F4F0927AF57B234F',stem='b055_open_forecourt_v4',action='HOE_C1_B055_FORECOURT_ACTION',prefix='HOE_C1_B055',status='B055_OPEN_FORECOURT',labels=['C1B055_OpenForecourt'],packages=[AS+'B055Forecourt/SM_W04_B055_OpenForecourtV2'],cells=72),
 'R1':dict(file='assemble_chernokorye_R1_hauliers_pedestrian_connector.py',sha='8ADCD39E43724725917887642E133B39F1090522695DC9608DDF9D32A7A80069',stem='r1_hauliers_connector',action='HOE_C1_R1_CONNECTOR_ACTION',prefix='HOE_C1_R1_CONNECTOR',status='R1_HAULIERS_CONNECTOR',labels=['C1R1_HauliersPedestrianConnector'],packages=[AS+'R1HauliersConnector/SM_W04_R1_HauliersPedestrianConnectorV1'],cells=30),
 'GARDEN':dict(file='assemble_chernokorye_lower_garden_arrival_v2.py',sha='A86A37CE6C348F45DDA8354FB92596BBD8FB73ED90E7A68E48333827AD292B9A',stem='lower_garden_arrival_v2',action='HOE_C1_GARDEN_ARRIVAL_ACTION',prefix='HOE_C1_GARDEN',status='LOWER_GARDEN_ARRIVAL',labels=['C1LowerGardenArrival_Terraces'],packages=[AS+'LowerGardenArrival/SM_W04_LowerGardenArrivalV1_Terraces'],cells=96),
 'B055_PROPS':dict(file='assemble_chernokorye_B055_park_props_v4.py',sha='C9DD07B165A96DE3BF6159C7B612C71AF10EBFD4C3AE64B420D6B80E9BACB63C',stem='b055_park_props_v4',action='HOE_C1_B055_PROPS_ACTION',prefix='HOE_C1_B055_PROPS',status='B055_PROPS',labels=['C1B055_Park_Bench','C1B055_Park_Tree01','C1B055_Park_Tree02'],packages=[],cells=0),
 'MIDSPINE':dict(file='assemble_chernokorye_intermediate_public_spine_v1.py',sha='A1EB8C291D0B5EA723678C4AA907F0378AE1244E94E871628D5954D52C96B29D',stem='intermediate_public_spine_v1',action='HOE_C1_MIDSPINE_ACTION',prefix='HOE_C1_MIDSPINE',status='INTERMEDIATE_PUBLIC_SPINE',labels=['C1Intermediate_PublicPedestrianSpine'],packages=[AS+'IntermediatePublicSpine/SM_W04_IntermediatePublicSpineV1_GreyStone'],cells=338),
 'RIGHTCONTOUR':dict(file='assemble_chernokorye_right_garden_contour_v1.py',sha='554A8185A54EC4F5B8D544043F5A052D19EE7A2C6E8A82B5AD1D9E78A1A95735',stem='right_garden_contour_v1',action='HOE_C1_RIGHTCONTOUR_ACTION',prefix='HOE_C1_RIGHTCONTOUR',status='RIGHT_GARDEN_CONTOUR',labels=['C1RightGarden_ConnectedPedestrianContour'],packages=[AS+'RightGardenContour/SM_W04_RightGardenContourV1_GreyStone'],cells=176),
 'ORCHARD':dict(file='assemble_chernokorye_right_garden_orchard_v2.py',sha='B6837DE29D583756F7F19685456C071487863FC8F3A79A4A6B05141708F6C631',stem='right_garden_orchard_v2',action='HOE_C1_ORCHARD_ACTION',prefix='HOE_C1_ORCHARD',status='RIGHT_GARDEN_ORCHARD',labels=[label for q in('LowerKitchenGardens','MidOrchardTerrace','GardenShelfOrchard')for label in ['C1RightGarden_'+q+'_PathsBeds']+['C1RightGarden_'+q+'_Hazel_'+str(side)+'_'+str(k)for side in(-1,1)for k in(0,1)]],packages=[AS+'RightGardenOrchards/SM_W04_RightGarden_'+q+'_PathsBeds'for q in('LowerKitchenGardens','MidOrchardTerrace','GardenShelfOrchard')],cells=0),
 'LANTERNS':dict(file='assemble_chernokorye_lower_urban_lanterns_v2.py',sha='359110D7105FF38099ECD8B9450D84CE06A9E98109DCF35E4F77CBC45631E452',stem='lower_urban_lanterns_v2',action='HOE_C1_LANTERNS_ACTION',prefix='HOE_C1_LANTERNS',status='LOWER_URBAN_LANTERNS',labels=['C1UrbanLamp_'+q for q in('Pilot_West','Pilot_Center','Pilot_East','East_Lower','WestMarket','Hauliers_West','Hauliers_East','R1_City','R2_City')],packages=[],cells=0),
 'BRANCHSTREETS':dict(file='assemble_chernokorye_spine_branch_streets_v4.py',sha='5C5760273C74992F1BE1F41F060A4638B217D06ED03E98B00B13F8B2A65DAA97',stem='spine_branch_streets_v4',action='HOE_C1_BRANCHSTREETS_ACTION',prefix='HOE_C1_BRANCHSTREETS',status='SPINE_BRANCH_STREETS',labels=['C1SpineBranch_'+q+'_PedestrianStreet'for q in('01','02','03')],packages=[AS+'SpineBranchStreets/SM_W04_SpineBranch_'+q+'_PedestrianStreet'for q in('01','02','03')],cells=424)}
if stage=='GARDENPRECINCT':
 precinct_mode=os.environ['HOE_C1_GARDENPRECINCT_MODE'];assert precinct_mode in('FULL','CORE','CORE_SPURS');gp=R.parent.parent/'docs/w04/chernokorye-right-garden-precinct-v2.json';assert hashlib.sha256(gp.read_bytes()).hexdigest().upper()=='59A13F236EDA6BB2A876F494E565C651C0939A8F18A448E9A473786599008BC7';gplan=json.load(open(gp));gplots=gplan['plots']if precinct_mode=='FULL'else gplan['plots'][:2];gplants=sorted(l for p in gplots for row in p['rows']for l in row['local_plant_reserve']);gprefix='C1RightGardenPrecinct_';gdest=AS+'GardenPrecinct/';CFG[stage]=dict(file='assemble_chernokorye_right_garden_precinct_v4.py',sha='0DDD437A626A5E74EAE26846CCA4603853658D0A2EA554376C356431A2E7B1DC',stem='right_garden_precinct_v4_'+precinct_mode.lower(),action='HOE_C1_GARDENPRECINCT_ACTION',prefix='HOE_C1_GARDENPRECINCT',status='GARDEN_PRECINCT',labels=[gprefix+'ConnectedPaths']+[gprefix+p['name']+'_TerracedRows'for p in gplots]+gplants,packages=[gdest+'SM_W04_RightGardenPrecinct_ConnectedPaths']+[gdest+'SM_W04_RightGardenPrecinct_'+p['name']+'_TerracedRows'for p in gplots],cells=0)
if stage=='WOODLAND':
 wood_survey=Path(os.environ['HOE_C1_PUBLIC_DENSE_SURVEY']);assert wood_survey.parent==D and hashlib.sha256(wood_survey.read_bytes()).hexdigest().upper()==os.environ['HOE_C1_PUBLIC_DENSE_SURVEY_SHA256'].upper();wood_data=json.load(open(wood_survey));assert wood_data['status']=='PERIPHERAL_WOODLAND_ACTUAL_SURVEY_COMPLETE_NO_PLACEMENT'and wood_data['plan_sha256']=='5FD3725DB1D012C9B4671D8DB244D41227D408F9E194C86744A05AB9B6BD2FA8' and not wood_data['unresolved_components'];wood_selected=[v for v in wood_data['tree_proofs']if v['eligible']];assert 30<=len(wood_selected)<=40 and 3<=len({v['group']for v in wood_selected})<=4 and len(wood_selected)==wood_data['eligible_count'];CFG[stage]=dict(file='assemble_chernokorye_peripheral_woodland_v3.py',sha='9D04F91F3CC32F1BB1F81D3830F31E7ED1C2E384AAE8B8D154C2FDCB528F6887',stem='peripheral_woodland_v3',action='HOE_C1_WOODLAND_ACTION',prefix='HOE_C1_WOODLAND',status='PERIPHERAL_WOODLAND',labels=[v['label']for v in wood_selected],packages=[],cells=0)
cfg=CFG[stage];A=R/cfg['file'];stem=cfg['stem'];prefix=cfg['prefix'];labels=set(cfg['labels']);packages=set(cfg['packages']);removed={GATE}if stage=='GARDEN'else set();sourceproof=D/(stem+'_assembled_unsaved.json');sourceread=D/(stem+'_saved_readback.json');sp=D/(stem+'_saved_snapshot.json');ep=D/(stem+'_saved_extra.json');srp=D/(stem+'_saved.json');stamp=time.strftime('%Y%m%d_%H%M%S')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert sha(A)==cfg['sha'];ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
normalize=lambda v:re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(v));G=lambda a,p:a.get_editor_property(p)
# Preserve exact compatible root snapshot schema + stronger live component/actor state as a second independent comparison.
def snap(a):
 rows=[]
 for c in a.get_components_by_class(u.SceneComponent):
  row=[c.get_name(),c.get_class().get_path_name(),normalize(c.get_world_transform())]
  if isinstance(c,u.StaticMeshComponent):
   m=G(c,'static_mesh');row += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]]
   if isinstance(c,u.InstancedStaticMeshComponent):
    n=c.get_instance_count();row += [n,[normalize(c.get_instance_transform(i,False)) for i in range(n)]]
  if isinstance(c,u.LightComponent):
   props={}
   for k in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
    try:props[k]=normalize(G(c,k))
    except Exception:pass
   row += [props]
  rows.append(row)
 return [a.get_actor_label(),a.get_class().get_path_name(),normalize(a.get_actor_transform()),sorted(rows,key=lambda x:x[0])]
def extra(a):
 props={};rows=[]
 for k in ('tags','hidden','is_editor_only_actor','actor_enable_collision'):
  try:props[k]=normalize(G(a,k))
  except Exception:pass
 for k in ('get_actor_enable_collision','is_hidden'):
  try:props[k]=normalize(getattr(a,k)())
  except Exception:pass
 for c in a.get_components_by_class(u.SceneComponent):
  v={}
  for k in ('mobility','visible','hidden_in_game','cast_shadow','collision_profile_name','collision_enabled'):
   try:v[k]=normalize(G(c,k))
   except Exception:pass
  for k in ('is_visible','get_collision_enabled','get_collision_profile_name','get_num_sections'):
   try:v[k]=normalize(getattr(c,k)())
   except Exception:pass
  if isinstance(c,u.MeshComponent):v['materials']=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
  if isinstance(c,u.SplineComponent):
   n=c.get_number_of_spline_points();v['spline_points']=[normalize(c.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)];v['spline_tangents']=[normalize(c.get_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)]
  rows.append([c.get_name(),c.get_class().get_path_name(),v])
 # Native road properties/reflected profile exact snapshot, not mutable copy assumptions.
 if isinstance(a,u.HOERoadProfileActor):
  for k in ('profile','terrain_fit','rebuild_on_construction','last_build_valid','road_collision'):
   try:props[k]=normalize(G(a,k))
   except Exception:pass
 if a.get_actor_label()=='C1HauliersStage1_NativeSource':
  props['explicit_authored_cross_sections']=[list(G(q,'top_z_cm'))for q in G(a,'authored_cross_sections')];props['uv_origin_cm']=G(a,'uv_origin_cm')
 return [props,sorted(rows,key=lambda x:x[0])]
def actors():return {a.get_name():snap(a) for a in sub.get_all_level_actors()}
def extras():return {a.get_name():extra(a) for a in sub.get_all_level_actors()}
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
def exact(p):return json.loads(p.read_text(encoding='utf8'))
def save_json(p,value):assert not p.exists(),('refuse overwrite verified record',str(p));p.write_text(json.dumps(value,indent=2),encoding='utf8')

oldcore=D/'next_east_two_v3_saved_snapshot.json';oldextra=D/'next_east_two_v3_saved_extra.json';assert sha(oldcore)=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515' and sha(oldextra)=='57117D45BDF1CD24F5E613296D6C9A0470E283833BEAEEA93D9B37A05CD2AD3F';oldbase=exact(oldcore);oldex=exact(oldextra);assert len(oldbase)==len(oldex)==315
# Current confirmed stage inputs are explicit paths and hashes. Never "latest" an unknown previous core/extra.
def input_file(name):
 p=Path(os.environ[name]);assert p.is_absolute()and p.parent==D and p.is_file()and sha(p)==os.environ[name+'_SHA256'].upper(),name;return p
corepath=input_file('HOE_C1_PUBLIC_CURRENT_CORE');expath=input_file('HOE_C1_PUBLIC_CURRENT_EXTRA');currenthash=os.environ['HOE_C1_PUBLIC_CURRENT_MAP_SHA256'].upper();assert sha(mapfile)==currenthash and dirty()==([],[]);baseline=exact(corepath);expected_extra=exact(expath);assert len(baseline)==len(expected_extra)and set(baseline)==set(expected_extra)and all(baseline.get(k)==v for k,v in oldbase.items())and all(expected_extra.get(k)==v for k,v in oldex.items());extra_labels={v[0]for k,v in baseline.items()if k not in oldbase};extra_digest=hashlib.sha256('|'.join(sorted(extra_labels)).encode('utf-8')).hexdigest().upper();assert (len(extra_labels)==int(os.environ['HOE_C1_PUBLIC_CURRENT_EXTRA_COUNT']) and extra_digest==os.environ['HOE_C1_PUBLIC_CURRENT_EXTRA_LABELSET_SHA256'].upper()) if stage in('GARDENPRECINCT','WOODLAND') else extra_labels==set(filter(None,os.environ.get('HOE_C1_PUBLIC_CURRENT_EXTRA_LABELS','').split('|'))),('exact supplied extra labels differ',len(extra_labels),extra_digest)
if mode!='readback':
 assert not labels&set(v[0]for v in baseline.values())and removed.issubset(set(v[0]for v in baseline.values()))and all(not u.EditorAssetLibrary.does_asset_exist(p)for p in packages)
 if mode=='assemble':assert os.environ.get('HOE_C1_PUBLIC_OWNER_APPROVED')=='1'and not any(p.exists()for p in(sp,ep,srp,sourceproof,sourceread))
else:
 sr=exact(srp);assert sr['status']==cfg['status']+'_EXPLICIT_SAVE_PASS'and sha(mapfile)==sr['map_sha256'] and corepath==sp and expath==ep and sha(sp)==sr['saved_snapshot_sha256'] and sha(ep)==sr['saved_extra_sha256'];assert all(u.EditorAssetLibrary.does_asset_exist(p)for p in packages)
# Preserve gate asset itself even when garden removes only its actor. Physical source never modifies the asset.
gatefile=R.parent.parent/'HOE/Content/HOE/World/West/Chernokorye/RebuildPilot/LowerStreetSkeleton/SM_W04_LowerStreetSkeletonV4_TemporaryGardenGate.uasset';gatehash=sha(gatefile)if stage=='GARDEN'else None
if stage=='GARDEN':assert gatefile.is_file()

def source_env(m):
 os.environ[cfg['action']]=m;os.environ[prefix+'_BASELINE_PATH']=str(corepath);os.environ[prefix+'_BASELINE_SHA256']=sha(corepath);os.environ[prefix+'_BASELINE_MAP_SHA256']=currenthash
 if stage in('GARDENPRECINCT','WOODLAND'):os.environ[prefix+'_BASELINE_EXTRA_COUNT']=str(len(extra_labels));os.environ[prefix+'_BASELINE_EXTRA_SHA256']=extra_digest
 else:os.environ[prefix+'_BASELINE_EXTRA_LABELS']='|'.join(sorted(extra_labels))
 if stage=='WOODLAND' or (stage=='GARDENPRECINCT' and m!='readback'):
  dense=input_file('HOE_C1_PUBLIC_DENSE_SURVEY');os.environ[prefix+'_SURVEY_PATH']=str(dense);os.environ[prefix+'_SURVEY_SHA256']=sha(dense)
 if stage=='RIGHTCONTOUR' and m!='readback':
  dense=input_file('HOE_C1_PUBLIC_DENSE_SURVEY');os.environ[prefix+'_DENSE_SURVEY_PATH']=str(dense);os.environ[prefix+'_DENSE_SURVEY_SHA256']=sha(dense)

def no_change(b,e):assert actors()==b and extras()==e and dirty()==([],[])and sha(mapfile)==currenthash

def prove(p,physical):
 if stage=='WOODLAND':
  assert set(p['new_actor_labels'])==labels and not p['new_asset_packages'] and p['actual_eligible_count']==len(wood_selected) and len(p['trees'])==len(wood_selected) and p['visual_only'] and p['no_collision'] and p['no_terrain_change'] and p['no_auto_save'] and p['selected_exact_actual'] and p['survey_sha256']==sha(wood_survey) and p['spine_narrowphase_asset_sha256']=='3FD9B14B2B9672BC650B143F613F0FD11784AC5330035894F632BFD1DF347E91' and p['spine_narrowphase_actual_render_triangles']==4776 and all(q['actual_spine_narrowphase_crown_margin_m']>=0 and q['actual_root_slope_max_pct']<=30 and q['actual_crown_exclusion_margin_m'][0]>=0 and q['explicit_reserve_margin_m'][0]>=0 and .10-1e-7<=q['root_burial_minmax_m'][0]<=q['root_burial_minmax_m'][1]<=.90+1e-7 for q in p['trees'])
  if physical:assert len(p['physical'])==len(wood_selected) and all(q['actual_transform_exact']and q['actual_collision_disabled']and q['actual_asset_hash_unchanged']and q['actual_root_support_unchanged']and q['root_vertices']for q in p['physical'])
  return
 if stage=='GARDENPRECINCT':
  assert set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==packages and p['mode']==precinct_mode and p['no_auto_save'] and p['no_terrain_mutation'] and not p['traffic_ready'] and p['outer_trail_built']==(precinct_mode!='CORE_SPURS') and p['actual_rail_margin_m']>=15 and set(p['panel_cells'])=={q['name']for q in gplots} and len(p['plants'])==len(gplants) and {q['label']for q in p['plants']}==set(gplants)
  nr=5 if precinct_mode=='FULL'else 3;assert len(p['seams'])==nr and len(p['path_routes'])==nr+int(precinct_mode!='CORE_SPURS') and all(q['max_grade_pct']<=18.0001 and q['max_exposed_drop_m']<=.45 and q['fill_minmax_m'][0]>=-.012 and q['fill_minmax_m'][1]<=.65 for q in p['path_routes']) and all(.034999<=q['root_burial_range_m'][0]<=q['root_burial_range_m'][1]<=.30 for q in p['plants'])
  if physical:
   assert len(p['physical_surface_probes'])==3*(len(p['path_cells'])+sum(len(v)for v in p['panel_cells'].values())) and all(q['clear']for q in p['walking_capsules']) and len(p['walking_capsules'])>=nr and len(p['physical_source_seams'])==nr*10 and all(abs(v['exact_full_width_tie_m']-2.2)<1e-6 and abs(v['transverse_inset_m'])<=.02+1e-8 and (v['ds']<0 or min(v['first_triangle_barycentric'])>1e-6) for v in p['physical_source_seams']) and bool(p['physical_outer_seams'])==(precinct_mode!='CORE_SPURS') and len(p['actual_plant_proof'])==len(gplants) and all(q['actual_transform_exact']and q['actual_collision_disabled']and q['actual_root_support_unchanged']for q in p['actual_plant_proof']) and set(p['mesh_triangles'])==set(cfg['labels'][:len(packages)]) and all(v>0 for v in p['mesh_triangles'].values())
  return
 if stage=='BRANCHSTREETS':
  assert set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==packages and p['no_auto_save'] and p['pedestrian_only'] and not p['traffic_ready'] and p['source_main_unmodified'] and p['source_spine_readback_sha256']=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5' and p['actual_rail_margin_m'][0]>=15 and p['cells']==424 and len(p['routes'])==3
  assert [q['step_count']for q in p['routes']]==[0,2,2] and [q['width_m']for q in p['routes']]==[3.6,3.6,3.2] and sum(len(q['cells'])for q in p['routes'])==424 and [len(q['short_miter_edge_proof'])for q in p['routes']]==[0,0,1] and p['routes'][2]['short_miter_edge_proof'][0]['actual_exposed_drop_m']<=.45 and all(q['max_actual_grade_pct']<=18.0001 and q['max_actual_tread_grade_pct']<=2.0001 and max(v['fill']for v in q['actual_fill_m'])<=1.05 for q in p['routes'])
  if physical:assert len(p['physical_surface_probes'])==1272 and len(p['walking_capsules'])==82 and all(q['clear']for q in p['walking_capsules']) and len(p['physical_terminal_guard_checks'])==2 and all(q['terminal_dead_end_guarded'] and q['standing_clearance_m']==.55 and q['full_capsule_cm']==[70,180] and not q['negative_crossing']['clear'] and -.01<=q['guard_depth_m']<=.12 and .89<=q['guard_height_m']<=1.05 for q in p['physical_terminal_guard_checks']) and len(p['physical_source_seam_probes'])==96 and len(p['physical_step_probes'])==4 and all(q['authored_riser_m']<=.17 and q['actual_riser_m']<=.18 and abs(q['actual_riser_m']-q['authored_riser_m'])<.025 and q['tread_run_m']>=.30 for q in p['physical_step_probes']) and [len(q['physical_short_miter_edges'])for q in p['routes']]==[0,0,1] and p['routes'][2]['physical_short_miter_edges'][0]['guard_not_required'] and p['routes'][2]['physical_short_miter_edges'][0]['actual_exposed_drop_m']<=.45 and all(q['mesh_triangles']>0 for q in p['routes'])
  return
 if stage=='LANTERNS':
  assert set(p['new_actor_labels'])==labels and not p['new_asset_packages'] and p['no_auto_save'] and p['no_trail_lamps'] and p['decorative_no_collision'] and p['no_light_actor'] and p['actual_asset_sha256']=='201B49606963CC77AF959D8C68BD01B2B2D423D27E2B09C2D978DDAFCA2569F0' and p['actual_rail_margin_m'][0]>=15 and len(p['lanterns'])==9 and p['actual_walkway_capsules']==18
  assert all(q['scale']==1. and q['full_paved_width_untouched'] and len(q['footing'])==25 and q['footing_embed_minmax_m'][1]<=.0870001 and q['actual_door_margin_m'][0]>=2 and all(v['clear']for v in q['walking_capsules']) and (q['mount_kind']=='Landscape' or (q['mount_kind']=='C1Pilot_Foundations' and q['clear_paver_width_m']>=1.2 and len(q['mount_material_proof'])==25)) for q in p['lanterns']) and p['pilot_foundation_asset_sha256']=='B161E01409D6E317E3A9A29B94E98478BFDEAF5897D3640AF54B91081FCAAD6D' and p['pilot_foundation_render_triangles']==2336
  if physical:assert len(p['physical'])==9 and all(q['actual_transform_exact']and q['asset_unchanged']and q['actual_no_collision']and q['no_light_component']and len(q['footing_actual_unchanged'])==25 and all(v['clear']for v in q['walking_capsules']) for q in p['physical'])
  return
 if stage=='ORCHARD':
  assert set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==packages and p['no_auto_save'] and p['no_flattening'] and not p['traffic_ready'] and p['actual_rail_margin_m'][0]>=15 and len(p['plots'])==3 and len(p['right_route_readback_sha256'])==64
  assert len(p['asset_catalog'])==3 and all(q['actual_render_triangles']==240 and q['root_cluster_count']==5 and q['source_bounds_max_error_cm']<.05 and q['source_radius_error_cm']<.05 and .25<=q['suggested_scale']<=1. and .65<=q['scaled_height_m']<=3.2 and q['scaled_true_radius_m']<=.900001 for q in p['asset_catalog']);assert all(q['access']['grade_pct']<=18.0001 and q['access']['max_fill_m']<=.70 and q['access']['max_exposed_drop_m']<=.45 and len(q['plants'])==4 and all(v['actual_root_stem_count']==5 and v['actual_root_vertex_count']==20 for v in q['plants']) and len(q['seam']['records'])==5 for q in p['plots']) and p['physical_cells']==sum(len(q['cells'])for q in p['plots'])
  if physical:assert len(p['physical_surface_probes'])==p['physical_cells']*3 and len(p['walking_capsules'])==48 and all(q['clear']for q in p['walking_capsules']) and len(p['physical_seam_probes'])==18 and len(p['actual_plant_proof'])==12 and all(q['actual_transform_exact']and q['actual_collision_disabled']and q['actual_root_support_unchanged']for q in p['actual_plant_proof']) and len(p['mesh_triangles'])==3 and all(n>0 for n in p['mesh_triangles'].values())
  return
 if stage=='B055_PROPS':
  assert set(p['new_actor_labels'])==labels and not p['new_asset_packages']and p['no_auto_save'] and p['source_forecourt_readback_sha256']=='D15DD4C1FA1A84118DEA5E7F854BF54803337D887D2B3F07079D5212D43103D5' and len(p['props'])==3
  assert [q['kind']for q in p['props']]==['bench','tree','tree'] and [q['uniform_scale']for q in p['props']]==[1.,.65,.70] and len(p['props'][0]['support'])==5 and all(abs(q['paver_z']-q['authored_expected_z'])<.025 for q in p['props'][0]['support'])
  if physical:assert all(q['actual_transform_exact']for q in p['props']) and p['negative_bench_blocked'] and p['positive_clear_capsules']>=9 and all(q['passed']for q in p['walking_capsules'])
  return
 assert p['cells']==cfg['cells'] and set(p['new_actor_labels'])==labels and set(p['new_asset_packages'])==packages and p['actual_rail_margin_m'][0]>=15 and p['no_auto_save'] and p.get('vehicle_turns_certified',False)==False and p.get('traffic_ready',False)==False
 if stage=='MIDSPINE':assert len(p['market_source_seams'])==3 and len(p['actual_top_rows'])==170 and p['route_length_m']>474 and p['max_actual_grade_pct']<=18.0001 and p['pedestrian_only'] and p['cliff_transfer_not_built'] and max(q['fill']for q in p['actual_fill_m'])<=1.05
 if stage=='RIGHTCONTOUR':assert len(p['dual_source_seams'])==2 and all(len(q['records'])==5 for q in p['dual_source_seams']) and len(p['actual_top_rows'])==89 and p['route_length_m']>214 and p['max_actual_grade_pct']<=18.0001 and p['pedestrian_only'] and p['upper_stepped_route_not_built'] and max(q['fill']for q in p['actual_fill_m'])<=.95 and len(p['current_dense_survey_sha256'])==64
 if not physical:return
 assert len(p['physical_surface_probes'])==cfg['cells']*3 and p['walking_capsules'] and all(q['clear']for q in p['walking_capsules']) and p['actual_lod0_triangles']>0
 if stage=='MIDSPINE':assert len(p['walking_capsules'])==170 and len(p['physical_guard_probes'])==len(p['guard_intervals'])
 if stage=='RIGHTCONTOUR':assert len(p['walking_capsules'])==90 and len(p['physical_guard_probes'])==len(p['guard_intervals']) and len(p['physical_dual_seam_probes'])==20
 if stage=='STREET':
  # Frozen actual source readback explicitly compares live gate LOD0 to assembled report and checks collision enabled; it intentionally omits redundant JSON field.
  gate_count=p.get('gate_authored_triangles')
  if mode=='readback':
   assert sha(sourceproof)==sr['sourceproof_sha256'];expected_gate=exact(sourceproof)['gate_authored_triangles'];assert expected_gate>0
   gate=next(a for a in sub.get_all_level_actors()if a.get_actor_label()==GATE);gm=gate.get_component_by_class(u.StaticMeshComponent).static_mesh;assert gm.get_num_triangles(0)==expected_gate and gate.get_actor_enable_collision()
   assert gate_count is None or gate_count==expected_gate;gate_count=expected_gate
  assert p['temporary_gate_negative_capsule']['blocked_as_required']and p['temporary_gate_negative_capsule']['hit']['actor']==GATE and gate_count>0 and len(p['temporary_gate_intervals'])==2
 if stage=='B055':assert len(p['feeder_seam_records'])==5 and sum(q['available_reserve']and q['kind']=='tree'for q in p['prop_reserves'])==2 and sum(q['available_reserve']and q['kind']=='bench'for q in p['prop_reserves'])==1 and all(not q['spawned']for q in p['prop_reserves'])
 if stage=='R1':assert len(p['source_seam_records'])>=10
 if stage=='GARDEN':assert len(p['shared_existing_node_edge_excluded_from_guard'])==1 and abs(p['shared_existing_node_edge_excluded_from_guard'][0]['width_m']-1.8)<1e-7 and p['temporary_gate_removed_after_supported_clear_route'] and p['expected_removed_actor_label']==GATE and len(p['source_seam_records'])==5 and sha(gatefile)==gatehash

def diff_exact(before,bextra,after,aextra):
 new=set(after)-set(before);gone=set(before)-set(after);same=set(before)&set(after);changed_core={k:before[k][0]for k in same if after[k]!=before[k]};changed_extra={k:before[k][0]for k in same if aextra[k]!=bextra[k]};d=dict(old_count=len(before),new_count=len(new),removed_count=len(gone),new_labels=sorted(after[k][0]for k in new),removed_labels=sorted(before[k][0]for k in gone),changed_core=changed_core,changed_extra=changed_extra);assert set(before)==set(bextra)and set(after)==set(aextra);assert d['new_labels']==sorted(labels)and d['removed_labels']==sorted(removed)and not changed_core and not changed_extra,d;return d

u.EditorPythonScripting.set_keep_python_script_alive(True);state={'handle':None,'start':time.monotonic(),'phase':0,'finish':None,'busy':False,'terminated':False}
def disarm():
 if state['handle']is not None:h=state['handle'];state['handle']=None;u.unregister_slate_post_tick_callback(h)
def stop():
 if state['terminated']:return
 state['terminated']=True;disarm();u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
 if state['busy']or state['terminated']or time.monotonic()-state['start']<8.:return
 state['busy']=True
 try:
  if state['phase']==0:
   b=actors();e=extras();assert b==baseline and e==expected_extra,('current candidate core/extra mismatch',len(b),len(baseline));state['before']=b;state['extra']=e;source_env(mode)
   if mode=='readback':
    pc=Path(sr['prior_core_path']);pe=Path(sr['prior_extra_path']);assert pc.parent==pe.parent==D and sha(pc)==sr['prior_core_sha256']and sha(pe)==sr['prior_extra_sha256'];diff_exact(exact(pc),exact(pe),b,e);assert sha(sourceproof)==sr['sourceproof_sha256'];os.environ[prefix+'_ASSEMBLED_REPORT']=str(sourceproof);assert not sourceread.exists();runpy.run_path(str(A),run_name='__main__');no_change(b,e);p=exact(sourceread);assert p['status']==cfg['status']+'_SAVED_READBACK_PASS';prove(p,True);assert stage in('B055_PROPS','LANTERNS','WOODLAND') or ([q['mesh_triangles']for q in p['routes']]==[q['mesh_triangles']for q in sr['proof']['routes']] if stage=='BRANCHSTREETS' else (p['mesh_triangles']==sr['proof']['mesh_triangles'] if stage in('ORCHARD','GARDENPRECINCT') else p['actual_lod0_triangles']==sr['proof']['actual_lod0_triangles']));save_json(D/(stem+'_verified_reload.json'),dict(status=cfg['status']+'_INDEPENDENT_RELOAD_PASS',map_sha256=currenthash,core_sha256=sha(corepath),extra_sha256=sha(expath),source_readback_sha256=sha(sourceread),actor_count=len(b),new_labels=sorted(labels),removed_labels=sorted(removed)));print('PUBLIC STAGE INDEPENDENT SAVED RELOAD PASS',stage,len(b));stop();return
   if mode=='preflight':
    old=set(D.glob(stem+'_actual_preflight_*.json'));runpy.run_path(str(A),run_name='__main__');no_change(b,e);published=set(D.glob(stem+'_actual_preflight_*.json'))-old;assert len(published)==1;pf=published.pop();p=exact(pf);assert p['status']==cfg['status']+'_PREFLIGHT_PASS_NO_PLACEMENT' and p['map_sha256']==currenthash and p['baseline_sha256']==sha(corepath);prove(p,False);save_json(D/(stem+'_preflight_verified_'+stamp+'.json'),dict(status=cfg['status']+'_STRICT_PREFLIGHT_VERIFIED',map_sha256=currenthash,core_sha256=sha(corepath),extra_sha256=sha(expath),preflight_path=str(pf),preflight_sha256=sha(pf),actor_count=len(b),new_labels=sorted(labels),removed_labels=sorted(removed),new_asset_packages=sorted(packages)));print('PUBLIC STAGE STRICT PREFLIGHT PASS',stage,len(b),str(pf),sha(pf));stop();return
   pf=input_file('HOE_C1_PUBLIC_PREFLIGHT');p=exact(pf);assert p['status']==cfg['status']+'_PREFLIGHT_PASS_NO_PLACEMENT'and p['map_sha256']==currenthash and p['baseline_sha256']==sha(corepath);prove(p,False);os.environ[prefix+'_PREFLIGHT_PATH']=str(pf);os.environ[prefix+'_PREFLIGHT_SHA256']=sha(pf);os.environ[prefix+'_OWNER_APPROVED']='1';os.environ[prefix+'_DEFER_VERIFY']='1';
   for pkg in packages:folder=pkg.rsplit('/',1)[0];assert u.EditorAssetLibrary.does_directory_exist(folder)or u.EditorAssetLibrary.make_directory(folder)
   ns=runpy.run_path(str(A),run_name='__main__');state['finish']=ns['finish_physical_checks'];assert callable(state['finish']);state['phase']=1;state['start']=time.monotonic();return
  disarm();state['finish']();p=exact(sourceproof);assert p['status']==cfg['status']+'_PHYSICAL_PASS_UNSAVED';prove(p,True);b=state['before'];be=state['extra'];a,e=actors(),extras();d=diff_exact(b,be,a,e);save_json(D/(stem+'_pre_save_diff_'+stamp+'.json'),d);dm,dc=dirty();assert set(dm)=={MAP}and set(dc)==packages,(dm,dc)
  for pkg in sorted(packages):asset=u.load_asset(pkg);assert asset and u.EditorAssetLibrary.save_loaded_asset(asset,False),pkg
  assert level.save_current_level()and a==actors()and e==extras()and dirty()==([],[])
  if stage=='GARDEN':assert sha(gatefile)==gatehash
  save_json(sp,a);save_json(ep,e);save_json(srp,dict(status=cfg['status']+'_EXPLICIT_SAVE_PASS',map_sha256=sha(mapfile),prior_map_sha256=currenthash,prior_core_path=str(corepath),prior_core_sha256=sha(corepath),prior_extra_path=str(expath),prior_extra_sha256=sha(expath),saved_snapshot_sha256=sha(sp),saved_extra_sha256=sha(ep),sourceproof_sha256=sha(sourceproof),prior_actor_count=len(b),total_actor_count=len(a),new_labels=sorted(labels),removed_labels=sorted(removed),saved_assets=sorted(packages),proof=p));print('PUBLIC STAGE EXPLICIT SAVE PASS',stage,len(a),sorted(labels),sorted(removed));stop()
 except Exception:
  (D/(stem+'_wrapper_'+mode+'_error_'+stamp+'.txt')).write_text(traceback.format_exc(),encoding='utf8');u.log_error(traceback.format_exc());stop()
 finally:state['busy']=False
state['handle']=u.register_slate_post_tick_callback(tick)




