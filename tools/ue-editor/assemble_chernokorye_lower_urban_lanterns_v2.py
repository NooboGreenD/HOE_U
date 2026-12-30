"""Nine restrained unit cobbled city lanterns, existing immutable mesh only, exact current physical footing/old walking route. No trail lighting or light gameplay; root saves explicitly."""
import unreal as u,json,math,os,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLANFILE=DOC/'chernokorye-lower-urban-lanterns-v1.json';assert sha(PLANFILE)=='A8B73367334A23A6F6CA92F6AB4223CD8A8C37F83F01679E1E3D1D9A11C99C63';plan=json.load(open(PLANFILE));assert len(plan['slots'])==9 and all(len(q['alternatives'])==6 for q in plan['slots']);assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_LANTERNS_ACTION'];assert ACTION in('preflight','assemble','readback');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);assert start_sha==os.environ['HOE_C1_LANTERNS_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_LANTERNS_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_LANTERNS_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());assert {v[0]for k,v in baseline.items()if k not in before315}==set(filter(None,os.environ.get('HOE_C1_LANTERNS_BASELINE_EXTRA_LABELS','').split('|')))
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()==MAP+'.Chernokorye_RebuildCandidate'and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);YAW=74.61460876464841
# Immutable coordinate bindings avoid module-loop alias shadowing; same lower site frame accepted pilot.
def make_frame(origin,yaw,V0):
 ox,oy,oz=origin;a=math.radians(yaw);C,H=math.cos(a),math.sin(a)
 def at(x,y,z=0):return V0(ox+100*(x*C-y*H),oy+100*(x*H+y*C),oz+100*z)
 def local(v):X,Y=(v.x-ox)/100,(v.y-oy)/100;return X*C+Y*H,Y*C-X*H,(v.z-oz)/100
 return at,local
at,local=make_frame((-2337128.629,-856211.793,3671.268),YAW,V);assert math.dist(local(at(2.1,-3.4,5.6)),(2.1,-3.4,5.6))<1e-8
LABELS=[q['label']for q in plan['slots']];assert all((n in by)==(ACTION=='readback')for n in LABELS);ASSET=plan['asset'];ASSETFILE=R/'HOE/Content'/((ASSET.removeprefix('/Game/'))+'.uasset');asset_hash=sha(ASSETFILE);assert asset_hash=='201B49606963CC77AF959D8C68BD01B2B2D423D27E2B09C2D978DDAFCA2569F0'and asset_hash==plan['existing_lamp_assets_sha256']['Cobbled'];mesh=u.load_asset(ASSET);assert mesh;bb=mesh.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];expected=[[-24.5,-24.5,0.],[24.5,68.93894076,313.87298107]];assert max(abs(a-b)for v,q in zip(bounds,expected)for a,b in zip(v,q))<.1,('existing lamp actual dimensions',bounds);materials=[mesh.get_material(i).get_path_name()for i in range(len(G(mesh,'static_materials')))];assert {n.split('.')[-1].removeprefix('M_StdRail_')for n in materials}=={'StoneOre','BlackIron','Steel','IronOxide','Glass','Brass','Lamp'},materials
# Accepted surface source labels, exact East native name differs from old planning shorthand. No trail surfaces admitted. For all routes check actual native center and actual physical paved shoulder at 3.05m.
SOURCES={'Pilot':('C1Pilot_Street',{'C1Pilot_Foundations'}),'East':('C1Stage2A_EastStreet',{'C1Stage2A_FittedStone'}),'WestMarket':('C1WestT_Market',{'C1WestT_Surface'}),'Hauliers':('C1HauliersStage1_NativeSource',{'C1HauliersStage1_Pavers'}),'R1_B055_Right':('C1LowerStreetSkeleton_ConnectedPedestrian',{'C1LowerStreetSkeleton_ConnectedPedestrian'}),'R2_Parallel':('C1LowerStreetSkeleton_ConnectedPedestrian',{'C1LowerStreetSkeleton_ConnectedPedestrian'})};assert all(k in by and all(n in by for n in v)for k,v in SOURCES.values());SURFACES=set(n for a,b in SOURCES.values()for n in ({a}|b))|{'C1Stage2A_CurbStoneContinuous','C1WestT_Curbs','C1HauliersStage1_Curbs','C1HauliersStage1_RoadBed'};old=[a for a in orig if a.get_actor_label()not in LABELS];ignore_land=[a for a in orig if a not in land];ignore_new=[a for a in orig if a.get_actor_label()in LABELS]
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start_sha,baseline_sha256=sha(basepath),plan_sha256=sha(PLANFILE),new_actor_labels=LABELS,new_asset_packages=[],lanterns=[],rejected_alternatives=[],actual_asset_sha256=asset_hash,materials=materials,bounds_cm=bounds,decorative_no_collision=True,no_light_actor=True,no_trail_lamps=True,no_auto_save=True);railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in railnames);rb={};oldboxes=[];doorpoints=[]
for actor in old:
 n=actor.get_actor_label();q=n.lower();p,e=actor.get_actor_bounds(False);b=[p.x-e.x,p.y-e.y,p.z-e.z,p.x+e.x,p.y+e.y,p.z+e.z];
 if n in railnames or (any(v in q for v in('depot','quarry','rail','track','haul'))and any(v in q for v in('rail','track','ballast','train','r479','turnout')) and 'street'not in q):
  if e.x>0 and e.y>0:rb[n]=b
 if 'door' in q and n.startswith('C1'):doorpoints.append((n,p))
 # AABB broadphase for actual individual visible house/building components, furniture/props, accepted old walls. Road/sidewalk support meshes have broadcase volume but are checked by actual terrain and surface traces instead.
 if n.startswith('C1') and n not in SURFACES and not n.endswith('TemporaryBarrier')and actor.get_components_by_class(u.StaticMeshComponent) and e.x>0 and e.y>0 and e.z>0:oldboxes.append((n,b))
assert all(n in rb for n in railnames)
# Accepted V2 Pilot walking strips are explicitly 2.9/3.6m wide, authored paver top +.12m over actual terrain, not an obstruction. Exact old mesh is immutable; only its Paver material triangles in a fully supported visible outer pocket may carry a decorative lamp. Stone stair/curb/wall or mixed mount is rejected.
PF=by['C1Pilot_Foundations'];pfcomp=PF.get_component_by_class(u.StaticMeshComponent);pfmesh=pfcomp.static_mesh;assert pfmesh.get_name()=='SM_W04_ManualPilot_StreetscapeV2';PFFILE=R/'HOE/Content/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Meshes/SM_W04_ManualPilot_StreetscapeV2.uasset';PFHASH=sha(PFFILE);assert PFHASH=='B161E01409D6E317E3A9A29B94E98478BFDEAF5897D3640AF54B91081FCAAD6D' and pfmesh.get_num_triangles(0)==2336
pfmat=[pfmesh.get_material(i).get_path_name()for i in range(len(G(pfmesh,'static_materials')))];paver_ids={i for i,n in enumerate(pfmat)if n.split('.')[-1]=='M_W04_Pilot_SidewalkPaver'};assert len(paver_ids)==1;dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();S(opts,'request_tangents',False);req=u.GeometryScriptMeshReadLOD();S(req,'lod_type',u.GeometryScriptLODType.RENDER_DATA);S(req,'lod_index',0);u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(pfmesh,dm,opts,req,False);assert dm.get_triangle_count()==pfmesh.get_num_triangles(0);T=pfcomp.get_world_transform();pftri=[]
for j in range(dm.get_triangle_count()):
 ok,A,B,C=dm.get_triangle_positions(j);mi,valid=dm.get_triangle_material_id(j);assert ok and valid;pts=[local(u.MathLibrary.transform_location(T,v))for v in(A,B,C)];pftri.append(dict(id=j,material=int(mi),xyz=pts,bounds=[min(v[0]for v in pts),min(v[1]for v in pts),max(v[0]for v in pts),max(v[1]for v in pts)]))
del dm;report['pilot_foundation_asset_sha256']=PFHASH;report['pilot_foundation_render_triangles']=len(pftri)
def paver_render(x,y,z):
 hits=[]
 for rec in pftri:
  a,b,c,d=rec['bounds']
  if not(a-1e-6<=x<=c+1e-6 and b-1e-6<=y<=d+1e-6):continue
  A,B,C=rec['xyz'];den=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1])
  if abs(den)<1e-12:continue
  q=((B[1]-C[1])*(x-C[0])+(C[0]-B[0])*(y-C[1]))/den;r=((C[1]-A[1])*(x-C[0])+(A[0]-C[0])*(y-C[1]))/den;s=1-q-r
  if min(q,r,s)>=-1e-6:hits.append(dict(id=rec['id'],material=rec['material'],z=q*A[2]+r*B[2]+s*C[2]))
 assert hits,('Pilot actual render has no triangle at footing',x,y,z);top=max(v['z']for v in hits);v=[r for r in hits if abs(r['z']-top)<.01];assert all(r['material']in paver_ids for r in v) and abs(top-z)<.025,('Pilot actual top not exposed Paver material',x,y,z,v);return v
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(world,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def footprint(P,z0,z1):
 vs=[at(x,y,z)for x,y in P for z in(z0,z1)];return [min(v.x for v in vs),min(v.y for v in vs),min(v.z for v in vs),max(v.x for v in vs),max(v.y for v in vs),max(v.z for v in vs)]
def distance2(a,b):return math.hypot(max(a[0]-b[3],b[0]-a[3],0),max(a[1]-b[4],b[1]-a[4],0))/100
def overlap(a,b):return all(min(a[i+3],b[i+3])-max(a[i],b[i])>1. for i in range(3))
def cap(p,q):
 r=u.SystemLibrary.capsule_trace_single(world,at(p[0],p[1],p[2]+1.12),at(q[0],q[1],q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,ignore_new,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;return dict(clear=not bool(raw),hit=info(raw),start=p,end=q)
def test_candidate(cand,label):
 route=cand['route'];roadlabel,pavers=SOURCES[route];x,y=cand['pole_xy'];tx,ty=cand['tangent'];nx,ny=cand['outward'];cx,cy=cand['centerline_xy'];assert cand['offset_from_center_m']-.245>=cand['paved_outer_halfwidth_m']+.18-1e-7;assert abs(math.hypot(nx,ny)-1)<1e-6 and abs(math.hypot(tx,ty)-1)<1e-6;assert abs(((((cand['yaw_world_deg']-YAW+90)-math.degrees(math.atan2(-ny,-nx)))+180)%360)-180)<1e-5
 # Actual unit 49cm square foundation, sampled 25 points. Every point must be actual open Landscape, no old porch/curb, strict nonfloating embed no giant leveling.
 an=math.radians(cand['yaw_world_deg']-YAW);ca,sa=math.cos(an),math.sin(an);feet=[];basepoly=[];mounts=[];mount_proof=[];soil=[]
 for U,W in itertools_product((-.245,-.1225,0.,.1225,.245)):
  X,Y=x+U*ca-W*sa,y+U*sa+W*ca;h=trace(X,Y,ignore_land);top=trace(X,Y,ignore_new);tc=trace(X,Y,ignore_new,complex=True);assert h and top and tc and h[9]in land and top[9]==tc[9]and abs(local(top[5])[2]-local(tc[5])[2])<.02,('occupied actual lamp footing',X,Y,info(top),info(tc),info(h));gz=local(h[5])[2];tz=local(top[5])[2];soil.append([X,Y,gz]);kind='Landscape'if top[9]in land else top[9].get_actor_label();mounts.append(kind)
  if kind=='Landscape':assert abs(tz-gz)<.02,('terrain mount discrepancy',X,Y,gz,tz)
  elif route=='Pilot'and top[9]==PF:
   assert -33<X<33 and ((7.1<Y<10.)or(14.8<Y<18.4)) and abs(tz-gz-.12)<.025,('Pilot outside exposed verified paver footprint or step',X,Y,gz,tz);mount_proof.append(dict(xy=[X,Y],terrain_z=gz,paver_z=tz,render=paver_render(X,Y,tz)))
  else:raise AssertionError(('unapproved occupied actual lamp footing',X,Y,info(top),info(tc),info(h)))
  feet.append([X,Y,tz])
  if abs(U)==.245 and abs(W)==.245:basepoly.append([X,Y])
 assert len(set(mounts))==1,('mixed lamp mounting footprint',mounts);mount_kind=mounts[0];clear_paver_width=None
 if mount_kind=='C1Pilot_Foundations':
  # Actual accepted curb inner edge9.82 or14.98; keep continuous >=1.2m unobstructed carriage-side paver aisle across whole unit foot.
  clear_paver_width=(9.82-max(v[1]for v in feet)) if y<12.4 else(min(v[1]for v in feet)-14.98);assert clear_paver_width>=1.2 and len(mount_proof)==25,('Pilot actual clear carriage-side walking width',clear_paver_width)
 zs=[q[2]for q in feet];z=min(zs)-.012;assert max(zs)-min(zs)<=.075,('actual lamp foot terrain too uneven',min(zs),max(zs));embed=[v-z for v in zs];assert max(embed)<=.0870001
 # Actual unit lamp arm towards road, never extends along wrong direction. The 3.14m silhouette AABB must be disjoint from all existing building parts and other props. No old asset modification.
 # Use local bound corners, not a generic actor-wide footprint; conservative rectangular volume around lamp body and arm.
 envelope=[]
 for U in (-.245,.245):
  for W in (-.245,.6894):envelope.append([x+U*ca-W*sa,y+U*sa+W*ca])
 box0=footprint(envelope,z,z+3.139);collisions=[n for n,b in oldboxes if overlap(box0,b)];assert not collisions,('old actual actor envelope conflicts with lamp',collisions)
 wp=at(x,y,z);door_gap=min((math.hypot(wp.x-p.x,wp.y-p.y)/100,n)for n,p in doorpoints);assert door_gap[0]>=2.0,('actual door approach reserve',door_gap)
 rail_gap=min((distance2(box0,b),n)for n,b in rb.items());assert rail_gap[0]>=15.,('actual rail exclusion',rail_gap)
 # Actual old native carriageway center, confirmed paved shoulder. No paver/trail substitution. Full 70x180 walking clearance along the sidewalk (2.4m long) preserved, no fixture occupying lane.
 center_hit=trace(cx,cy,ignore_new);center_complex=trace(cx,cy,ignore_new,complex=True);assert center_hit and center_complex and center_hit[9].get_actor_label()==roadlabel and center_complex[9].get_actor_label()==roadlabel and abs(local(center_hit[5])[2]-local(center_complex[5])[2])<.035,('actual accepted paved road center',route,info(center_hit),info(center_complex));walk=[];walk_probes=[]
 for d in(-1.2,0.,1.2):
  X,Y=cx+3.05*nx+d*tx,cy+3.05*ny+d*ty;h=trace(X,Y,ignore_new);hc=trace(X,Y,ignore_new,complex=True);assert h and hc and h[9].get_actor_label()in pavers and hc[9].get_actor_label()in pavers and abs(local(h[5])[2]-local(hc[5])[2])<.03,('actual existing sidewalk',route,X,Y,info(h),info(hc));Z=local(hc[5])[2];walk.append([X,Y,Z]);walk_probes.append(dict(simple=info(h),complex=info(hc)));assert z+2.35-Z>1.95,('minimum conservative decorative arm headroom',z,Z)
 caps=[cap(a,b)for a,b in zip(walk,walk[1:])];assert all(q['clear']for q in caps),('actual existing sidewalk walking capsule',caps)
 return dict(label=label,alternative=cand,root_z=z,footing=feet,mount_kind=mount_kind,mount_material_proof=mount_proof,terrain_support=soil,clear_paver_width_m=clear_paver_width,footing_embed_minmax_m=[min(embed),max(embed)],actual_door_margin_m=door_gap,actual_rail_margin_m=rail_gap,road_center_simple=info(center_hit),road_center_complex=info(center_complex),sidewalk_probes=walk_probes,walking_points=walk,walking_capsules=caps,full_paved_width_untouched=True,asset=ASSET,scale=1.,yaw=cand['yaw_world_deg'])
def itertools_product(seq):return [(a,b)for a in seq for b in seq]
if ACTION=='readback':
 saved=json.load(open(Path(os.environ['HOE_C1_LANTERNS_ASSEMBLED_REPORT'])));assert saved['status']=='LOWER_URBAN_LANTERNS_PHYSICAL_PASS_UNSAVED'and saved['plan_sha256']==sha(PLANFILE);choices=[v['alternative']for v in saved['lanterns']]
 for slot,cand in zip(plan['slots'],choices):assert cand in slot['alternatives'];report['lanterns'].append(test_candidate(cand,slot['label']))
else:
 for slot in plan['slots']:
  chosen=None
  for idx,cand in enumerate(slot['alternatives']):
   try:
    if report['lanterns']:assert all(math.dist(cand['pole_xy'],q['alternative']['pole_xy'])>=8. for q in report['lanterns']),('minimum visual spacing from previously selected lamp',cand['pole_xy'])
    chosen=test_candidate(cand,slot['label']);break
   except AssertionError as e:report['rejected_alternatives'].append(dict(label=slot['label'],index=idx,reason=str(e)))
  if chosen is None:
   continue
  report['lanterns'].append(chosen)
 if len(report['lanterns'])!=9:
  reject=D/('lower_urban_lanterns_v2_rejected_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not reject.exists();reject.write_text(json.dumps(report,indent=2),encoding='utf8');raise AssertionError(('Fewer than nine safe fixed slots; all alternatives recorded; no placement',len(report['lanterns']),str(reject)))
 assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
assert len(report['lanterns'])==9 and min(q['actual_rail_margin_m'][0]for q in report['lanterns'])>=15.;report['actual_rail_margin_m']=min(q['actual_rail_margin_m']for q in report['lanterns']);report['actual_walkway_capsules']=sum(len(q['walking_capsules'])for q in report['lanterns']);assert report['actual_walkway_capsules']==18
if ACTION=='preflight':
 report['status']='LOWER_URBAN_LANTERNS_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('lower_urban_lanterns_v2_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(report['lanterns']),str(out))
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_LANTERNS_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_LANTERNS_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_LANTERNS_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_LANTERNS_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='LOWER_URBAN_LANTERNS_PREFLIGHT_PASS_NO_PLACEMENT'and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['lanterns']==json.loads(json.dumps(report['lanterns']))
 try:
  for q in report['lanterns']:
   x,y=q['alternative']['pole_xy'];actor=sub.spawn_actor_from_class(u.StaticMeshActor,at(x,y,q['root_z']),u.Rotator(yaw=q['yaw']));assert actor;created.append(actor);actor.set_actor_label(q['label']);actor.set_folder_path('C1 Rebuild/12 Lower Urban Lanterns');S(actor,'tags',[u.Name('C1_CobbledUrbanLamp_DecorativeNoLightGameplay')]);comp=actor.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(mesh);comp.set_collision_profile_name('NoCollision');actor.set_actor_scale3d(V(1,1,1))
  assert len(created)==9;print('LOWER URBAN LANTERNS CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',len(created))
 except Exception:
  for actor in reversed(created):sub.destroy_actor(actor)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};physical=[];assert sha(ASSETFILE)==asset_hash and sha(PFFILE)==PFHASH
  for q in report['lanterns']:
   actor=current[q['label']];comp=actor.get_component_by_class(u.StaticMeshComponent);x,y=q['alternative']['pole_xy'];s0=actor.get_actor_scale3d();assert comp.static_mesh==mesh and comp.get_collision_profile_name()=='NoCollision'and math.dist(local(actor.get_actor_location()),(x,y,q['root_z']))<.005 and abs((actor.get_actor_rotation().yaw-q['yaw']+180)%360-180)<.01 and max(abs(v-1.)for v in(s0.x,s0.y,s0.z))<1e-6;assert not actor.get_components_by_class(u.LightComponent)
   current_terrain_ignore=[a for a in current.values()if a not in land];feet=[]
   for (X,Y,Z),(Gx,Gy,Gz) in zip(q['footing'],q['terrain_support']):
    g=trace(X,Y,current_terrain_ignore);h=trace(X,Y,[a for a in current.values()if a.get_actor_label()in LABELS]);hc=trace(X,Y,[a for a in current.values()if a.get_actor_label()in LABELS],complex=True);assert g and g[9]in land and abs(local(g[5])[2]-Gz)<.005 and h and hc and h[9]==hc[9]and max(abs(local(h[5])[2]-Z),abs(local(hc[5])[2]-Z))<.005;assert h[9]in land if q['mount_kind']=='Landscape'else h[9]==PF
    if q['mount_kind']=='C1Pilot_Foundations':paver_render(X,Y,Z)
    feet.append(info(h))
   caps=[cap(a,b)for a,b in zip(q['walking_points'],q['walking_points'][1:])];assert all(r['clear']for r in caps);physical.append(dict(label=q['label'],actual_transform_exact=True,asset_unchanged=True,actual_no_collision=True,no_light_component=True,footing_actual_unchanged=feet,walking_capsules=caps))
  assert len(physical)==9;report.update(status='LOWER_URBAN_LANTERNS_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'LOWER_URBAN_LANTERNS_SAVED_READBACK_PASS',physical=physical);out=D/('lower_urban_lanterns_v2_assembled_unsaved.json'if ACTION=='assemble'else'lower_urban_lanterns_v2_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(physical),sum(len(q['walking_capsules'])for q in physical))
 except Exception:
  (D/('lower_urban_lanterns_v2_physical_error_'+time.strftime('%Y%m%d_%H%M%S')+'.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
