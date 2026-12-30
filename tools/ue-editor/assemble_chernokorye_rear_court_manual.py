# Independent courtyard route; no automatic save or placement without explicit action.
PLAN_SHA='4C632DB013667A99CA1CAA136D7EAF299B847639767AA7B93D728BFE8B3AC1AE'
SPUR_SHA='8E84C81E278B8912422A7263A1A6756B966496B9C7A695CC2E1ADAA6945AB231'
import unreal as u,json,math,os,sys,hashlib,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';ACTION=os.environ.get('HOE_C1_REAR_COURT_ACTION','preflight');assert ACTION in ('preflight','assemble','readback');assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
for p,h in ((DOC/'chernokorye-rear-court-plan-v4.json',PLAN_SHA),(DOC/'chernokorye-rear-court-spurs.json',SPUR_SHA)):assert hashlib.sha256(p.read_bytes()).hexdigest().upper()==h
plan=json.load(open(DOC/'chernokorye-rear-court-plan-v4.json'));spurs=json.load(open(DOC/'chernokorye-rear-court-spurs.json'));assert all(q['approved'] for q in spurs);assert hashlib.sha256((D/'lower_posad_stage2_candidate_survey.json').read_bytes()).hexdigest().upper()==plan['survey_sha256']
MAIN_ONLY=os.environ.get('HOE_C1_REAR_MAIN_ONLY')=='1';deferred_spur_ids=[q['id']for q in spurs] if MAIN_ONLY else [];spurs=[] if MAIN_ONLY else spurs;MESH_NAME='SM_W04_ManualRearCourtV4_MainOnly' if MAIN_ONLY else 'SM_W04_ManualRearCourtV4'
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(sub.get_all_level_actors());orig_names={a.get_name()for a in orig};pilot=[a for a in orig if a.get_actor_label().startswith('C1Pilot_')];existing_rear=[a for a in orig if a.get_actor_label().startswith('C1RearCourt_')];assert len(pilot)>=75 and ((ACTION=='readback' and len(existing_rear)==1 and existing_rear[0].get_actor_label()=='C1RearCourt_WalkwayAndGuards') or (ACTION!='readback' and not existing_rear))
found=next(a for a in pilot if a.get_actor_label()=='C1Pilot_Foundations');assert found.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_ManualPilot_StreetscapeV2';land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land];created=[]
def dirty():return [p.get_path_name()for p in list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())]
assert not dirty()
def trace(x,y,ignore,zhi=180,zlo=-180):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,zhi*100),p+V(0,0,zlo*100),u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE,True);h=r[1] if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def ground(x,y):
 h=trace(x,y,ign+created);assert h and h[9] in land;return local(h[5])[2]
def lerp(A,B,u):return [(1-u)*a+u*b for a,b in zip(A,B)]
def piece(values,fs,v):
 i=0 if v<=fs[1] else 1;t=(v-fs[i])/(fs[i+1]-fs[i]);return lerp(values[i],values[i+1],t) if isinstance(values[i],(list,tuple)) else (1-t)*values[i]+t*values[i+1]
quad_by_rows={}
def pt(A,B,u,v):
 q=quad_by_rows.get(id(A));return lerp(piece(q['A_poly'],q['row_fractions'],v),piece(q['B_poly'],q['row_fractions'],v),u) if q else lerp(lerp(A[0],A[1],v),lerp(B[0],B[1],v),u)
def topz(q,u,v):
 if 'row_fractions' in q:return (1-u)*piece(q['z0_poly'],q['row_fractions'],v)+u*piece(q['z1_poly'],q['row_fractions'],v)
 return (1-u)*((1-v)*q['z0'][0]+v*q['z0'][1])+u*((1-v)*q['z1'][0]+v*q['z1'][1])
for i,r in enumerate(plan['segments']):r['owner']='main';r['ordinal']=i
segments=plan['segments'][:]
for spur in spurs:
 for i,q in enumerate(spur['segments']):q['owner']=spur['id'];q['ordinal']=i; q['max_plinth']=spur['max_plinth'];segments.append(q)
quad_by_rows.update({id(q['A']):q for q in segments if 'row_fractions' in q})
report={'action':ACTION,'map':w.get_path_name(),'saved':False,'segments':len(segments),'terrain_probes':0,'top_probes':0,'max_ground_coverage':0.,'min_ground_clearance':999.,'max_live_plinth':0.,'spurs':[q['id']for q in spurs],'main_only':MAIN_ONLY,'deferred_spur_ids':deferred_spur_ids}
# Exact original arch and new accepted Stage2A outer polyline: probe just within their existing surfaces only.
east=next(a for a in orig if a.get_actor_label()==plan['east_seam']['actor_label']);assert east.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_Stage2A_FittedStone'
for i,(x,y) in enumerate(plan['segments'][0]['A']):
 z=plan['segments'][0]['z0'][i];h=trace(x,y-.02,[a for a in orig if a!=found]);assert h and h[9]==found and abs(local(h[5])[2]-z)<.045,('existing arch seam mismatch',x,y,z,h)
es=plan['east_seam'];end=plan['segments'][-1];report['east_seam_probe_records']=[]
for v in (.04,.25,.5,.75,.96):
 x,y=pt(end['A'],end['B'],1.,v);z=topz(end,1.,v);dx,dy=piece(es['probe_inward_unit'],es['fractions'],v);h=trace(x+.025*dx,y+.025*dy,[a for a in orig if a!=east]);actual=local(h[5])[2] if h else None;report['east_seam_probe_records'].append(dict(x=x,y=y,z=z,actual=actual));assert h and h[9]==east and abs(actual-z)<.045,('existing exact Stage2A paver seam mismatch',x,y,z,actual)
if ACTION!='readback':
 for q in segments:
  for i in range(5):
   for v in (0,.25,.5,.75,1.):
    t=i/4;x,y=pt(q['A'],q['B'],t,v);z=topz(q,t,v);g=ground(x,y);report['terrain_probes']+=1;clear=z-g;report['min_ground_clearance']=min(report['min_ground_clearance'],clear);report['max_live_plinth']=max(report['max_live_plinth'],clear);assert -.015<=clear<=1.1,('unsupported path',q['owner'],q['ordinal'],x,y,clear)
    # Probe the occupied head-height envelope, not the roof above a clear arch.
    # A full-height ray still records overhead geometry; the limited ray must independently locate the actual path/terrain surface.
    full=trace(x,y,[]);assert full;high=local(full[5])[2];h=trace(x,y,[],z+2.25,-180) if high>z+2.25 else full
    if high>z+2.25:report['overhead_clearance_probes']=report.get('overhead_clearance_probes',0)+1;report['min_overhead_m']=min(report.get('min_overhead_m',999.),high-z)
    assert h;report['top_probes']+=1;actual=local(h[5])[2];seam=q['owner']=='main' and (q['ordinal']==0 and i==0 or q['ordinal']==len(plan['segments'])-1 and i==4)
    # Existing edge support exactly at the join; actual existing rear door threshold permitted only at its branch end.
    seam|=q['owner']!='main' and q['ordinal']==len(next(p for p in spurs if p['id']==q['owner'])['segments'])-1 and i==4
    assert h[9] in land or actual-g<.075 or (seam and abs(actual-z)<.065),('actual top obstruction',q['owner'],q['ordinal'],x,y,h[9].get_actor_label(),actual,z)
 assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==orig_names
 (D/'manual_rear_court_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE REAR COURT PREFLIGHT PASS',report)
def hit_detail(h):
 if not h:return {'hit':False}
 return {'hit':True,'actor':h[9].get_actor_label() if h[9] else None,'z':local(h[5])[2]}
def verify_physical(a):
 comp=a.get_component_by_class(u.StaticMeshComponent);sm=comp.static_mesh;assert sm.get_name()==MESH_NAME and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');sc=a.get_actor_scale3d();assert max(abs(q-1.)for q in (sc.x,sc.y,sc.z))<.001
 assert math.dist(local(a.get_actor_location()),(0,0,0))<.001
 if ACTION=='readback':expected_triangles=json.load(open(D/'manual_rear_court_saved.json'))['proof']['authored_triangles']
 else:expected_triangles=report['authored_triangles']
 assert sm.get_num_triangles(0)==expected_triangles,('LOD0 triangle loss',sm.get_num_triangles(0),expected_triangles);report['actual_lod0_triangles']=sm.get_num_triangles(0)
 only=[q for q in sub.get_all_level_actors()if q!=a];hits=0;caps=0;last={};records=[];walk=[];report['surface_records']=records;report['capsule_records']=walk
 def clear(P,Q,label):
  rr=u.SystemLibrary.capsule_trace_single(w,P,Q,35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=rr[1]if isinstance(rr,tuple)else rr;raw=h.to_tuple()if h and h.to_tuple()[0]else None;r=dict(label=label,clear=not bool(raw),hit=hit_detail(raw));walk.append(r);assert not raw,('walking capsule',r)
 for q in segments:
  for vv in (.2,.5,.8):
   x,y=pt(q['A'],q['B'],.5,vv);z=topz(q,.5,vv);h=trace(x,y,only,z+.20,z-.20);actual=hit_detail(h);r=dict(owner=q['owner'],ordinal=q['ordinal'],kind=q['kind'],xy=[x,y],expected_z=z,support_hit=actual);records.append(r);assert h and h[9]==a and abs(actual['z']-z)<.025,('physical paver/tread top',r)
   top=trace(x,y,[],z+.20,z-.20);r['world_top_hit']=hit_detail(top);assert top and top[9]==a and abs(r['world_top_hit']['z']-z)<.025,('actual exposed path top',r);hits+=1
  x,y=pt(q['A'],q['B'],.10,.5);X,Y=pt(q['A'],q['B'],.90,.5);p=at(x,y,topz(q,.10,.5)+1.12);b=at(X,Y,topz(q,.90,.5)+1.12)
  clear(p,b,(q['owner'],q['ordinal'],'segment'));caps+=1
  if q['owner']in last:clear(last[q['owner']],p,(q['owner'],q['ordinal'],'transition'));caps+=1
  last[q['owner']]=b
 # Explicit shared junction and both seams; no claim that separate paths connect from intra-path checks alone.
 for spur in spurs:
  X,Y=spur['start'];z=spur['segments'][0]['z0'][0];clear(at(X,Y+.85,z+1.12),at(*pt(spur['segments'][0]['A'],spur['segments'][0]['B'],.6,.5),z+1.12),(spur['id'],'main_to_branch'));caps+=1
  X,Y=spur['end'];z=spur['segments'][-1]['z1'][0];clear(at(X,Y+.55,z+1.12),at(X,Y-.65,z+1.12),(spur['id'],'rear_door'));caps+=1
 start=plan['segments'][0];end=plan['segments'][-1];sz=start['z0'][0];ez=sum(end['z1'])/2
 clear(at(10,26.6-.55,sz+1.12),at(10,26.6+.55,sz+1.12),('arch_exit_seam',));caps+=1
 x,y=pt(end['A'],end['B'],1.,.5);ez=topz(end,1.,.5);dx,dy=piece(es['probe_inward_unit'],es['fractions'],.5);clear(at(x-.55*dx,y-.55*dy,ez+1.12),at(x+.55*dx,y+.55*dy,ez+1.12),('sidewalk_seam',));caps+=1
 report.update(physical_surface_probes=hits,walking_capsules=caps,rear_door_capsules_clear=len(spurs),main_branch_joins_clear=len(spurs),arch_sidewalk_seams_clear=2,nanite_disabled=True)
if ACTION=='readback':
 a=existing_rear[0];verify_physical(a);assert not dirty() and {x.get_name()for x in sub.get_all_level_actors()}==orig_names;report['saved_readback_actual']=True
 (D/'manual_rear_court_saved_readback.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE REAR COURT SAVED READBACK PASS',report['physical_surface_probes'],report['walking_capsules'])
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_STAGE2A_OWNER_VISUAL_APPROVED')=='1' and os.environ.get('HOE_C1_STAGE2A_RAIL_EXCLUSION_VERIFIED')=='1'
 sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base
 base.MESH_DIR='/Game/HOE/World/West/Chernokorye/RebuildPilot/RearCourt';name=MESH_NAME;assert not u.EditorAssetLibrary.does_asset_exist(base.MESH_DIR+'/'+name)
 M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(M+'M_W04_Pilot_'+k)for k in ('SidewalkPaver','FoundationStone','WeatheredOak')};assert all(mats.values());mesh=base.Mesh(29)
 def prism(A,B,z0,z1,bottom,mat='Paver',side='Stone'):
  xy=[A[0],B[0],B[1],A[1]];zs=[z0[0],z1[0],z1[1],z0[1]];v=[tuple(100*q for q in (*p,z))for p,z in zip(xy,zs)]+[tuple(100*q for q in (*p,bottom))for p in xy];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(zs)>bottom
  for ids in ((0,1,2),(0,2,3)):mesh.face(mat,[v[i]for i in ids],cen)
  for ids in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face(side,[v[i]for i in ids],cen)
 def rail(q,k):
  # Outside full clear width only; short spans conform to actual row end heights. No rail across spur junction landing or arch/sidewalk seam.
  A,B=q['A'],q['B'];Z0,Z1=q['z0'][k],q['z1'][k]
  def outer(row,amount):p=row[k];other=row[1-k];dx,dy=p[0]-other[0],p[1]-other[1];L=math.hypot(dx,dy);return [p[0]+dx/L*amount,p[1]+dy/L*amount]
  A1,A2=outer(A,.02),outer(A,.12);B1,B2=outer(B,.02),outer(B,.12)
  # Low solid stone toe then thin continuous wooden guards, one high post per 0.6-1.2m cell.
  for offset,h in ((.42,.09),(.93,.09)):
   # Horizontal beams represented as closed sloping solid strips, using bottom below lower top at both ends only.
   prism([A1,A2],[B1,B2],[Z0+offset+h]*2,[Z1+offset+h]*2,min(Z0,Z1)+offset,'Oak','Oak')
  p=A1;v=A2;dx,dy=B1[0]-A1[0],B1[1]-A1[1];L=max(.001,math.hypot(dx,dy));r=[p[0]+dx/L*.10,p[1]+dy/L*.10];s=[v[0]+dx/L*.10,v[1]+dy/L*.10];prism([p,v],[r,s],[Z0+1.02]*2,[Z0+1.02]*2,Z0,'Oak','Oak')
 try:
  for q in segments:
   A,B=q['A'],q['B'];z0,z1=q['z0'],q['z1'];lo=min(ground(*pt(A,B,t,v))for t in(0,.25,.5,.75,1)for v in(0,.5,1))-.14
   if 'row_fractions' in q:
    for k in (0,1):prism(q['A_poly'][k:k+2],q['B_poly'][k:k+2],q['z0_poly'][k:k+2],q['z1_poly'][k:k+2],min(lo,min(q['z0_poly']+q['z1_poly'])-.10))
   else:prism(A,B,z0,z1,min(lo,min(z0+z1)-.10))
   close_deferred=MAIN_ONLY and q['owner']=='main' and q['kind']=='landing' and (abs(q['A'][0][0]-17.2)<.01 or abs(q['A'][0][0]-24.4)<.01)
   if q['max_plinth']>.45 or close_deferred:
    for k in (0,1):
     if close_deferred and q['max_plinth']<=.45 and k!=0:continue
     # South edge of the two exact main landings opens into rear door spurs; no barrier across those openings.
     if not MAIN_ONLY and q['owner']=='main' and k==0 and q['kind']=='landing' and (abs(q['A'][0][0]-17.2)<.01 or abs(q['A'][0][0]-24.4)<.01):continue
     # Do not place an end post in the doorway threshold itself; rails parallel to branch edges only.
     rail(q,k)
  assert u.EditorAssetLibrary.make_directory(base.MESH_DIR) or u.EditorAssetLibrary.does_directory_exist(base.MESH_DIR);report['authored_triangles']=sum(len(p[3])for p in mesh.parts.values());base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(mesh);sm=base.write_static_mesh(name,dyn,{'Paver':mats['SidewalkPaver'],'Stone':mats['FoundationStone'],'Oak':mats['WeatheredOak']},slots,'complex');assert sm
  ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);n=ed.get_nanite_settings(sm);S(n,'enabled',False);ed.set_nanite_settings(sm,n,True);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);body=G(sm,'body_setup');S(body,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);assert G(body,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
  a=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));assert a;created.append(a);a.set_actor_label('C1RearCourt_WalkwayAndGuards');a.set_folder_path('C1 Rebuild/02 Rear Courtyard');S(a,'tags',[u.Name('C1_Rebuild_RearCourt_20261229')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');a.set_actor_scale3d(V(1,1,1))
  def finish_physical_checks():
   """Zero-argument callable: root wrapper waits for Slate collision initialization; no internal scheduling/save."""
   try:
    assert not report.get('assembled_unsaved'),'already verified'
    verify_physical(a);assert orig_names.issubset({x.get_name()for x in sub.get_all_level_actors()});report.update(assembled_unsaved=True,nanite_disabled=True)
    (D/'manual_rear_court_assembled_unsaved.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE REAR COURT ASSEMBLED UNSAVED PASS',report['physical_surface_probes'],report['walking_capsules']);print('NO AUTO SAVE: review actual walkway, junction, stairs and edges.')
   except Exception:
    (D/'manual_rear_court_error.json').write_text(json.dumps({'report':report,'trace':traceback.format_exc()},indent=2),encoding='utf8');print('CHERNOKORYE REAR COURT PHYSICAL VALIDATION FAIL',traceback.format_exc())
    for actor in reversed(created):
     try:sub.destroy_actor(actor)
     except Exception:pass
    raise
  if os.environ.get('HOE_C1_REAR_COURT_DEFER_VERIFY')=='1':print('CHERNOKORYE REAR COURT CREATED UNSAVED AWAIT ROOT PHYSICAL CHECK',len(created))
  else:finish_physical_checks()
 except Exception:
  (D/'manual_rear_court_error.json').write_text(json.dumps({'report':report,'trace':traceback.format_exc()},indent=2),encoding='utf8')
  for a in reversed(created):
   try:sub.destroy_actor(a)
   except Exception:pass
  raise
