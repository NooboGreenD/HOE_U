"""16 owner-approved coarse city shells, exact actual terrain preflight and candidate-only localized basement supports. Root owns deferred verification and save. No playable entrances/interiors certified."""
import unreal as u,json,math,os,sys,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';ART=R/'tools/art/w04/house_catalog_candidate/LowerPosadBlockoutCatalog';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-lower-integrated-urban-reserve-v1.json';F=D/'lower_integrated_actual_prefit.json';A=D/'lower_integrated_urban_actual_ALL_20261230_034417.json';assert sha(P)=='08EEB300F33A171B2F1AEFA0FB612D550F57D765CC89641387FFCF2E7FC051A8' and sha(F)=='00BC250E32B45117ECF94584578DB91685FC6C9A0C622B450FAC95EEF332B840' and sha(A)=='1A7A279F75BEF957DFE629A8D9B165BA8ABCC7E3CB61E6FDF3DF01507B3E4D2D';plan=json.load(open(P));fit=json.load(open(F));survey=json.load(open(A));assert fit['survey_sha256']==sha(A) and fit['actual_actor_count']==315 and survey['status']=='ACTUAL_SURVEY_COMPLETE_CONDITIONAL_NO_PLACEMENT';assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ.get('HOE_C1_INTEGRATED_MASS_ACTION','preflight');assert ACTION in('preflight','assemble','readback');BATCH=os.environ.get('HOE_C1_INTEGRATED_BATCH','ALL16');assert BATCH in('ALL16','R1','R2','HAUL','LOWER');selected=[q for q in fit['lots']if q['status']=='SUPPORTED_COARSE_MASSING_PREFIT_CONDITIONAL'and(BATCH=='ALL16'or q['id'].startswith(BATCH))];assert selected and len([q for q in fit['lots']if q['status']=='SUPPORTED_COARSE_MASSING_PREFIT_CONDITIONAL'])==16
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);basepath=Path(os.environ['HOE_C1_INTEGRATED_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_INTEGRATED_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());assert start_sha==os.environ['HOE_C1_INTEGRATED_EXPECTED_MAP_SHA256'].upper()
# Root may approve exactly two separately verified wall actors before the massing batch; no generic changed baseline permitted.
extra={v[0]for k,v in baseline.items()if k not in before315};wall_expected=set(filter(None,os.environ.get('HOE_C1_INTEGRATED_WALL_PAIR_LABELS','').split('|')));assert len(wall_expected)in(0,2);expected_new={ 'C1IntegratedMass_'+q['id']+'_'+v['name'].split('_')[-1] for q in selected for v in q['source_manifest_parts']}|{'C1IntegratedMass_'+q['id']+'_Foundation'for q in selected};assert len(expected_new)==8*len(selected)
if ACTION=='readback':assert extra==wall_expected|expected_new and len(baseline)==315+len(wall_expected)+len(expected_new),(len(baseline),extra,wall_expected,expected_new)
else:assert extra==wall_expected and len(baseline)==315+len(wall_expected),(len(baseline),extra,wall_expected)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate'and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);PREFIX='C1IntegratedMass_';DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/IntegratedMassing';imports=json.load(open(ART/'UE_import_validation.json',encoding='utf-8-sig'));assert imports['status'].startswith('IMPORT PASS')and imports['new_asset_count']==60 and imports['source_to_ue_axis']=={'x':1,'y':-1,'z':1,'meters_to_cm':100};assets={};report=dict(status='INCOMPLETE',action=ACTION,batch=BATCH,map_sha256=start_sha,baseline_sha256=sha(basepath),lot_ids=[q['id']for q in selected],actual_roots={},support_cells={},mesh_triangles={},part_proof=[],support_probe_count=0,placeholder_only=True,playable_entries_certified=False,no_auto_save=True);cache={}
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def liveground(x,y,occupied=True):
 k=(round(x,6),round(y,6));r=cache.get(k)
 if r is None:
  h=trace(x,y,[a for a in sub.get_all_level_actors()if a not in land]);assert h and h[9]in land,('actual terrain missing',x,y);z=local(h[5])[2];top=trace(x,y,[])if ACTION!='readback'else None;r=(z,top);cache[k]=r
 if occupied and ACTION!='readback':assert r[1]and(r[1][9]in land or abs(local(r[1][5])[2]-r[0])<.025),('old actor occupies actual support/roof reserve',x,y,info(r[1]))
 return r[0]
def pose(q,x,y):
 t=math.radians(q['yaw_local_deg']);c,s=math.cos(t),math.sin(t);return q['xy'][0]+x*c-y*s,q['xy'][1]+x*s+y*c

def assetpose(q,x,y):
 # FBX source +Y front became Unreal -Y. Rotate asset yaw +180 relative to planned source +Y frontage; rectangular footprint unchanged, exact part pivots preserved.
 t=math.radians(q['yaw_local_deg']+180);c,s=math.cos(t),math.sin(t);return q['xy'][0]+x*c-y*s,q['xy'][1]+x*s+y*c

def poly_area(P):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1]))/2

def clip(P,Q):
 Q=Q if poly_area(Q)>0 else Q[::-1];p=P[:]
 for a,b in zip(Q,Q[1:]+Q[:1]):
  if not p:return []
  out=[];cross=lambda v:(b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0])
  for x,y in zip(p,p[1:]+p[:1]):
   X,Y=cross(x),cross(y);ix,iy=X>=-1e-10,Y>=-1e-10
   if ix!=iy:
    t=X/(X-Y);out.append(tuple((1-t)*a+t*b for a,b in zip(x,y)))
   if iy:out.append(y)
  p=out
 return p

def rect(x,y,W,L,ang=0):t=math.radians(ang);c,s=math.cos(t),math.sin(t);return [(x+a*c-b*s,y+a*s+b*c)for a,b in((-W/2,-L/2),(W/2,-L/2),(W/2,L/2),(-W/2,L/2))]
# Entire planned road envelope incl conditional Hauliers. No shell/support intrudes, independent current rail AABB. Existing assets read only.
roadpolys=[(r['id'],p)for r in plan['roads']for p in r['polygons']];net=json.load(open(DOC/'chernokorye-lower-street-network-v3.json'));assert sha(DOC/'chernokorye-lower-street-network-v3.json')==plan['source_hashes']['street_network'];rows=net['roads']['Hauliers']['rows']
for a,b in zip(rows,rows[1:]):x,y=a['p'];X,Y=b['p'];roadpolys.append(('Hauliers',rect((x+X)/2,(y+Y)/2,math.hypot(X-x,Y-y)+.05,8.6,math.degrees(math.atan2(Y-y,X-x)))))
square=rect(-34,-39.3,10,6,135);allroofs=[];prepared=[];report['asset_part_count']=0
for q in selected:
 id=q['id'];names_expected={PREFIX+id+'_'+v['name'].split('_')[-1]for v in q['source_manifest_parts']}|{PREFIX+id+'_Foundation'}
 if ACTION!='readback':assert not any(n in by for n in names_expected)and not u.EditorAssetLibrary.does_asset_exist(DEST+'/SM_W04_IntegratedMass_'+id+'_Basement')
 cat=q['catalog'];pk=q['source_manifest_parts'][0]['name'].rsplit('_',1)[0];pm=imports['placement_manifest'][pk];expected_dims=[100*x for x in q['footprint_m']];expected_floors=[100*x for x in q['floor_levels_m']];expected_boxes=[[100*x0,100*x1,-100*y1,-100*y0]for x0,x1,y0,y1 in q['stairs_reserve_m']];actual_boxes=pm['stair_reserve_boxes_cm'];diag=dict(id=id,catalog=cat,manifest_catalog=pm['catalog_code'],expected_footprint_cm=expected_dims,actual_footprint_cm=pm['footprint_cm'],front_ue_axis=pm['front_ue_axis'],pivot_cm=pm['source_pivot_cm'],expected_floor_levels_cm=expected_floors,actual_floor_levels_cm=pm['floor_levels_cm'],expected_stair_boxes_cm=expected_boxes,actual_stair_boxes_cm=actual_boxes,single_story_no_stairs=(len(expected_floors)==1));assert pm['catalog_code']==cat and len(pm['footprint_cm'])==2 and max(abs(a-b)for a,b in zip(pm['footprint_cm'],expected_dims))<=.001 and pm['front_ue_axis']=='-Y' and pm['source_pivot_cm']==[0,0,0],('source outline/pivot/axis mismatch',diag);assert len(expected_floors)==len(pm['floor_levels_cm']) and max(abs(a-b)for a,b in zip(expected_floors,pm['floor_levels_cm']))<=.001,('source floor mismatch',diag);assert len(expected_boxes)==len(actual_boxes) and all(len(a)==len(b)==4 and max(abs(x-y)for x,y in zip(a,b))<=.001 for a,b in zip(expected_boxes,actual_boxes)),('source exact reflected stair reserve mismatch',diag);assert (len(expected_floors)==1 and not expected_boxes and cat=='K11')or(len(expected_floors)>1 and len(expected_boxes)==len(expected_floors)-1),('source intentional single/storey stair count mismatch',diag);report.setdefault('placement_manifest_diagnostics',[]).append(diag);rows=[]
 for p in q['source_manifest_parts']:
  n=p['name'];v=imports['parts'][n];m=u.load_asset(v['asset']);assert m and m.get_num_triangles(0)==v['triangles'];bb=m.get_bounding_box();actual=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(a-b)for a,b in zip(actual,v['bounds_cm']))<.25;assert not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled');
  if 'collision_proxy'in v:assert G(m,'complex_collision_mesh').get_path_name()==v['collision_proxy']
  assets[n]=(m,v);rows.append(v);report['asset_part_count']+=1
 bb=[min(p['bounds_cm'][i]+p['relative_pivot_cm'][i]for p in rows)for i in(0,1)]+[max(p['bounds_cm'][i+3]+p['relative_pivot_cm'][i]for p in rows)for i in(0,1)];roof=[assetpose(q,a/100,b/100)for a,b in((bb[0],bb[1]),(bb[2],bb[1]),(bb[2],bb[3]),(bb[0],bb[3]))];assert not any(abs(poly_area(clip(roof,p)))>1e-7 for _,p in roadpolys)and abs(poly_area(clip(roof,square)))<1e-7,('whole asset roof intrudes reserved road/square',id);allroofs.append((id,roof))
 # Exact live support lattice, no interpolation trusting a frozen source at actual assembly. Compare actual ground to offline estimate only as diagnostic; all new root from actual max.
 samples=[];max_error=0.
 for a,b,z in q['actual_support_probe_points']:
  x,y=pose(q,a,b);g=liveground(x,y);samples.append(g);max_error=max(max_error,abs(g-z))
 root=max(samples)+.055;assert abs(root-q['root_z'])<=.06 and root-min(samples)<=3.0,('actual support root/relief violation',id,root,q['root_z'],root-min(samples));assert max_error<=.08,('actual survey interpolation differs',id,max_error)
 cells=[]
 for j,wall in enumerate(q['wall_cells']):
  poly=[pose(q,*p)for p in wall['polygon']];gs=[liveground(*p)for p in poly];cx=sum(p[0]for p in poly)/4;cy=sum(p[1]for p in poly)/4;gs.append(liveground(cx,cy));bottom=min(gs)-.14;top=root-.135;assert bottom<top and root-min(gs)<=3.0,('actual bearing height violation',id,j);cells.append(dict(kind='Wall',polygon=poly,bottom_z=bottom,top_z=top,ground_min=min(gs),ground_max=max(gs)))
 for slab in q['slabs']:
  x0,y0,x1,y1=slab['bounds'];poly=[pose(q,*p)for p in((x0,y0),(x1,y0),(x1,y1),(x0,y1))];cells.append(dict(kind='Slab',polygon=poly,bottom_z=root-.135,top_z=root-.015))
 # Roof corners + central high clearance latest actual top, conservative overhang through existing actors must be empty. Actual support mesh occupies house only.
 for a in roof:liveground(*a)
 report['actual_roots'][id]=dict(xy=q['xy'],z=root,max_support_m=root-min(samples),max_interpolation_error_cm=max_error*100,asset_yaw_world=YAW+q['yaw_local_deg']+180,doors_closed_placeholder=True,roof_xy=roof,stairs_front_reserve=q['stairs_reserve_m']);report['support_cells'][id]=cells;prepared.append((q,root,cells,names_expected))
for i,(id,a) in enumerate(allroofs):
 for j,b in allroofs[i+1:]:assert abs(poly_area(clip(a,b)))<1e-7,('actual whole roof overlap',id,j)
railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in railnames);rb={}
for n in railnames:p,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rb[n]=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y]
def bbox(P):v=[at(x+dx,y+dy)for x,y in P for dx in(-.5,.5)for dy in(-.5,.5)];return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
margin=min((gap(bbox(p),b),id,n)for id,p in allroofs for n,b in rb.items());assert margin[0]>=15.;report['actual_rail_margin_m']=margin;report['support_probe_count']=len(cache);report['new_actor_labels']=sorted(set().union(*(z[3]for z in prepared)));report['new_asset_packages']=[DEST+'/SM_W04_IntegratedMass_'+q['id']+'_Basement'for q,_,_,_ in prepared]
if ACTION!='readback':assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='INTEGRATED_MASS_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('lower_integrated_mass_'+BATCH+'_v2_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(prepared),report['support_probe_count'],str(out));
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_INTEGRATED_MASS_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_INTEGRATED_MASS_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_INTEGRATED_MASS_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_INTEGRATED_MASS_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='INTEGRATED_MASS_PREFLIGHT_PASS_NO_PLACEMENT' and pr['lot_ids']==report['lot_ids'] and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['actual_roots']==json.loads(json.dumps(report['actual_roots'])) and pr['support_cells']==json.loads(json.dumps(report['support_cells']));sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;mat=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_FoundationStone');assert mat
 def spawn(label,asset,loc,yaw,rec):
  a=sub.spawn_actor_from_class(u.StaticMeshActor,loc,u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label(label);a.set_folder_path('C1 Rebuild/05 Integrated Coarse Massing');S(a,'tags',[u.Name('C1_IntegratedCoarseMassing_Placeholder_NotPlayable')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(asset);comp.set_mobility(u.ComponentMobility.MOVABLE if rec.get('mobility')=='MOVABLE'else u.ComponentMobility.STATIC);comp.set_collision_profile_name(rec.get('component_profile','BlockAll'));a.set_actor_scale3d(V(1,1,1));return a
 try:
  for q,root,cells,labels in prepared:
   id=q['id'];mesh=base.Mesh(29);name='SM_W04_IntegratedMass_'+id+'_Basement';base.NO_NANITE=tuple(base.NO_NANITE)+(name,)
   for b in cells:
    P=b['polygon'];v=[tuple(100*k for k in(*p,z))for z in(b['top_z'],b['bottom_z'])for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in(0,1,2));
    for tri in((0,1,2),(0,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Stone',[v[i]for i in tri],cen)
   dyn,slots=base.to_dynamic(mesh);count=sum(len(p[3])for p in mesh.parts.values());sm=base.write_static_mesh(name,dyn,{'Stone':mat},slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);report['mesh_triangles'][id]=count;spawn(PREFIX+id+'_Foundation',sm,O,YAW,{})
   for p in q['source_manifest_parts']:
    n=p['name'];asset,rec=assets[n];px,py,pz=rec['relative_pivot_cm'];x,y=assetpose(q,px/100,py/100);spawn(PREFIX+id+'_'+n.split('_')[-1],asset,at(x,y,root+pz/100),YAW+q['yaw_local_deg']+180,rec)
  assert len(created)==len(report['new_actor_labels']);print('INTEGRATED MASS ASSEMBLED UNSAVED, AWAIT ROOT DEFERRED PHYSICAL',len(created),len(prepared))
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  allactors=list(sub.get_all_level_actors());current={a.get_actor_label():a for a in allactors};records=[];side_records=[];expected=report['mesh_triangles'] if ACTION=='assemble' else json.load(open(Path(os.environ['HOE_C1_INTEGRATED_MASS_ASSEMBLED_REPORT'])))['mesh_triangles']
  for q,root,cells,labels in prepared:
   id=q['id'];f=current[PREFIX+id+'_Foundation'];sm=f.get_component_by_class(u.StaticMeshComponent).static_mesh;assert sm.get_num_triangles(0)==expected[id] and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');only=[a for a in allactors if a!=f]
   # Actual slab top collision traverses a grid INSIDE the roofed footprint, actor-only (covered by source floors). Side walls are checked actual lower contact by preflight and lateral collision where exposed.
   for b in cells:
    P=b['polygon'];cx=sum(v[0]for v in P)/4;cy=sum(v[1]for v in P)/4
    if b['kind']=='Slab':
     for u0 in(.1,.3,.5,.7,.9):
      for v0 in(.1,.3,.5,.7,.9):
       x,y=[(1-u0)*((1-v0)*P[0][i]+v0*P[3][i])+u0*((1-v0)*P[1][i]+v0*P[2][i])for i in(0,1)];z=b['top_z'];hs=trace(x,y,only,z+.1,z-.1);hc=trace(x,y,only,z+.1,z-.1,True);rec=dict(id=id,xy=[x,y],z=z,simple=info(hs),complex=info(hc));records.append(rec);assert all(h and h[9]==f and abs(local(h[5])[2]-z)<.025 for h in(hs,hc)),rec
    else:
     # Exposed wall upper face, safely below slab; isolate foundation and check actual collision even on tall local masonry.
     z=b['top_z'];h=trace(cx,cy,only,z+.005,z-.12,True);rec=dict(id=id,xy=[cx,cy],z=z,hit=info(h));side_records.append(rec);assert h and h[9]==f and abs(local(h[5])[2]-z)<.025,rec
   for p in q['source_manifest_parts']:
    n=p['name'];asset,v=assets[n];a=current[PREFIX+id+'_'+n.split('_')[-1]];comp=a.get_component_by_class(u.StaticMeshComponent);px,py,pz=v['relative_pivot_cm'];x,y=assetpose(q,px/100,py/100);expected_pos=(x,y,root+pz/100);scale=a.get_actor_scale3d();assert comp.static_mesh==asset and math.dist(local(a.get_actor_location()),expected_pos)<.01 and math.dist((scale.x,scale.y,scale.z),(1,1,1))<1e-7;report['part_proof'].append(dict(label=a.get_actor_label(),asset=asset.get_path_name(),xyz=expected_pos,unit_scale=True,doors_closed_placeholder=n.endswith(('DoorFront','DoorRear'))))
  report.update(status='INTEGRATED_MASS_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'INTEGRATED_MASS_SAVED_READBACK_PASS',physical_slab_probes=records,physical_wall_probes=side_records,all_parts_unit_scale=True,playable_entries_certified=False);out=D/('lower_integrated_mass_'+BATCH+('_v2_assembled_unsaved.json'if ACTION=='assemble'else'_v2_saved_readback.json'));assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(prepared),len(records),len(side_records))
 except Exception:
  (D/('lower_integrated_mass_'+BATCH+'_v2_physical_error.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names



