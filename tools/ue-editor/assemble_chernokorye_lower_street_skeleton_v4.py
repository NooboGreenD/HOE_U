"""Read-only actual preflight or candidate-only provisional connected city walking structure. No cart turns/Hauliers certificate, no automatic save."""
import unreal as u,json,math,os,sys,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-lower-street-skeleton-cells-v4.json';assert sha(P)=='BADBA984EBF8201882D2079D4FB43D2EA5FF6C9D68E7D06E656E739279935256';plan=json.load(open(P));assert len(plan['cells'])==463 and plan['pair_positive_area_overlap_count']==0 and len(plan['shared_exact_seam_vertices'])==23;assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ.get('HOE_C1_STREET_SKELETON_ACTION','preflight');assert ACTION in('preflight','assemble','readback');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);assert start_sha==os.environ['HOE_C1_STREET_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_STREET_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_STREET_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());extra={v[0]for k,v in baseline.items()if k not in before315};assert extra==set(filter(None,os.environ.get('HOE_C1_STREET_BASELINE_EXTRA_LABELS','').split('|'))),('unexpected baseline changes',extra)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate'and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/LowerStreetSkeleton';NAME='SM_W04_LowerStreetSkeletonV4_ConnectedWalkway';PKG=DEST+'/'+NAME;LABEL='C1LowerStreetSkeleton_ConnectedPedestrian';GATENAME='SM_W04_LowerStreetSkeletonV4_TemporaryGardenGate';GATEPKG=DEST+'/'+GATENAME;GATELABEL='C1LowerStreetSkeleton_TemporaryGardenGate';assert all((n in by)==(ACTION=='readback')for n in(LABEL,GATELABEL));assert all(u.EditorAssetLibrary.does_asset_exist(n)==(ACTION=='readback')for n in(PKG,GATEPKG))
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start_sha,baseline_sha256=sha(basepath),plan_sha256=sha(P),cells=463,surface_terrain_checks=[],guard_intervals=[],vehicle_turns_certified=False,Hauliers_connectors_built=False,B055_forecourt_not_built=True,no_auto_save=True);cache={}
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def ground(x,y,occupied=True):
 k=(round(x,6),round(y,6));r=cache.get(k)
 if r is None:
  h=trace(x,y,[a for a in sub.get_all_level_actors()if a not in land]);assert h and h[9]in land,('Landscape missing',x,y);z=local(h[5])[2];top=trace(x,y,[])if ACTION!='readback'else None;r=(z,top);cache[k]=r
 if occupied and ACTION!='readback':assert r[1]and(r[1][9]in land or abs(local(r[1][5])[2]-r[0])<.025),('old actor occupies street skeleton',x,y,info(r[1]))
 return r[0]
def xyz(P,u,v):
 # Authored top triangle union, exact piecewise interpolation (not bilinear Z).
 a,b,c,d=P;weights=(1-u,u-v,v,0)if u>=v else(1-v,0,u,v-u);return tuple(sum(w*p[k]for w,p in zip(weights,P))for k in(0,1,2))
polys=[q['vertices']for q in plan['cells']];bottoms=[]
for i,P in enumerate(polys):
 gs=[]
 for U,VV in((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8)):
  x,y,z=xyz(P,U,VV);g=ground(x,y);rec=dict(cell=i,xy=[x,y],z=z,ground=g,fill=z-g);report['surface_terrain_checks'].append(rec);assert -.015<=z-g<=1.18,('actual cut or excessive localized street retaining',rec);gs.append(g)
 bottoms.append(min(gs+ [v[2]for v in P])-.14)
# Exact exterior segments. Split collinear edge overlap; no throwaway guards on shared street seams or B055 entry. Rail only where actual drop>45cm. All guard strips INSIDE owned pavement.
E=[(i,a,b)for i,P in enumerate(polys)for a,b in zip(P,P[1:]+P[:1])];guards=[]
for i,a,b in E:
 dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);assert L>1e-6;cover=[]
 for j,A,B in E:
  if j==i:continue
  # Cheap AABB first.
  if max(A[0],B[0])<min(a[0],b[0])-1e-6 or min(A[0],B[0])>max(a[0],b[0])+1e-6 or max(A[1],B[1])<min(a[1],b[1])-1e-6 or min(A[1],B[1])>max(a[1],b[1])+1e-6:continue
  dist=lambda v:((v[0]-a[0])*dy-(v[1]-a[1])*dx)/L
  if max(abs(dist(A)),abs(dist(B)))>1e-6:continue
  t=lambda v:((v[0]-a[0])*dx+(v[1]-a[1])*dy)/(L*L);lo=max(0,min(t(A),t(B)));hi=min(1,max(t(A),t(B)))
  if hi-lo>1e-7:cover.append((lo,hi))
 cur=0.;gaps=[]
 for lo,hi in sorted(cover):
  if lo>cur+1e-7:gaps.append((cur,lo))
  cur=max(cur,hi)
 if cur<1-1e-7:gaps.append((cur,1.))
 P=polys[i];cx=sum(v[0]for v in P)/4;cy=sum(v[1]for v in P)/4;mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2;nx,ny=-dy/L,dx/L
 if (cx-mx)*nx+(cy-my)*ny<0:nx,ny=-nx,-ny
 for lo,hi in gaps:
  if L*(hi-lo)<.02:continue
  A=[(1-lo)*x+lo*y for x,y in zip(a,b)];B=[(1-hi)*x+hi*y for x,y in zip(a,b)];mid=[(x+y)/2 for x,y in zip(A,B)];drop=max(v[2]-ground(v[0]-.05*nx,v[1]-.05*ny,False)for v in(A,mid,B));
  if drop>.45:guards.append(dict(cell=i,A=A,B=B,inward=[nx,ny],drop=drop))
# Exactly 1.8m future garden opening gets independently removable temporary rail actor, never left open in this transaction.
gate_guards=[g for g in guards if all(abs(v[0]-20.78)<1e-6 and -66.9-1e-6<=v[1]<=-65.1+1e-6 for v in(g['A'],g['B']))];assert len(gate_guards)==2 and abs(sum(math.dist(g['A'][:2],g['B'][:2])for g in gate_guards)-1.8)<1e-6,('actual gate width/drop',gate_guards);permanent_guards=[g for g in guards if g not in gate_guards];report['temporary_gate_intervals']=gate_guards;report['guard_intervals']=guards;report['max_actual_fill_m']=max(v['fill']for v in report['surface_terrain_checks']);report['actual_unique_ground_probes']=len(cache)
# Exact current rail exclusion from actor AABB for every surface polygon.
railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in railnames);rb={}
for n in railnames:p0,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rb[n]=[p0.x-e.x,p0.y-e.y,p0.x+e.x,p0.y+e.y]
def bbox(P):v=[at(x+dx,y+dy)for x,y,z in P for dx in(-.5,.5)for dy in(-.5,.5)];return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
margin=min((gap(bbox(p),b),i,n)for i,p in enumerate(polys)for n,b in rb.items());assert margin[0]>=15.;report['actual_rail_margin_m']=margin;report['new_actor_labels']=[LABEL,GATELABEL];report['new_asset_packages']=[PKG,GATEPKG]
if ACTION!='readback':assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='LOWER_STREET_SKELETON_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('lower_street_skeleton_v4_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['actual_unique_ground_probes'],len(guards),report['max_actual_fill_m'],str(out))
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_STREET_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_STREET_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_STREET_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_STREET_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='LOWER_STREET_SKELETON_PREFLIGHT_PASS_NO_PLACEMENT' and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['surface_terrain_checks']==report['surface_terrain_checks']and pr['guard_intervals']==report['guard_intervals'];sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;base.NO_NANITE=tuple(base.NO_NANITE)+(NAME,GATENAME);M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(M+'M_W04_Pilot_'+v)for k,v in [('Cobble','RoadCobble'),('Paver','SidewalkPaver'),('Stone','FoundationStone'),('Oak','WeatheredOak')]};assert all(mats.values());mesh=base.Mesh(29)
 def prism(P,bottom,mat='Paver',side='Stone'):
  v=[tuple(100*q for q in p)for p in P]+[tuple(100*q for q in (p[0],p[1],bottom))for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(p[2]for p in P)>bottom
  for ids in ((0,1,2),(0,2,3)):mesh.face(mat,[v[i]for i in ids],cen)
  for ids in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face(side,[v[i]for i in ids],cen)
 try:
  for q,b in zip(plan['cells'],bottoms):prism(q['vertices'],b,q['mat'])
  # Continuous short oak rails, posts deduplicated. A full-size capsule must fit alongside rails; any future doorway gap requires own approved transition.
  postkeys=set()
  for g in permanent_guards:
   A,B=g['A'],g['B'];nx,ny=g['inward'];L=math.dist(A[:2],B[:2]);
   def v(p,t,h):return(p[0]+nx*t,p[1]+ny*t,p[2]+h)
   for h in(.42,.93):prism([v(A,.02,h+.08),v(B,.02,h+.08),v(B,.10,h+.08),v(A,.10,h+.08)],min(A[2],B[2])+h,'Oak','Oak')
   for t0 in(0.,max(0,L-.08)):
    a=[(1-t0/L)*x+t0/L*y for x,y in zip(A,B)];b=[(1-min(1,(t0+.08)/L))*x+min(1,(t0+.08)/L)*y for x,y in zip(A,B)];key=tuple(round(x,4)for x in v(a,.06,0));
    if key in postkeys:continue
    postkeys.add(key);prism([v(a,.02,1.02),v(b,.02,1.02),v(b,.10,1.02),v(a,.10,1.02)],min(a[2],b[2]),'Oak','Oak')
  dyn,slots=base.to_dynamic(mesh);count=sum(len(p[3])for p in mesh.parts.values());sm=base.write_static_mesh(NAME,dyn,mats,slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);a=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));assert a;created.append(a);a.set_actor_label(LABEL);a.set_folder_path('C1 Rebuild/06 Lower Street Skeleton');S(a,'tags',[u.Name('C1_LowerStreetSkeleton_PedestrianProvisional_NoVehicleClaim')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');a.set_actor_scale3d(V(1,1,1));report['authored_triangles']=count
  # Separate independent gate mesh over exact two edge strips; supported by the already-created permanent platform.
  mesh=base.Mesh(29);postkeys=set()
  for g in gate_guards:
   A,B=g['A'],g['B'];nx,ny=g['inward'];L=math.dist(A[:2],B[:2]);
   def v(p,t,h):return(p[0]+nx*t,p[1]+ny*t,p[2]+h)
   for h in(.42,.93):prism([v(A,.02,h+.08),v(B,.02,h+.08),v(B,.10,h+.08),v(A,.10,h+.08)],min(A[2],B[2])+h,'Oak','Oak')
   for t0 in(0.,max(0,L-.08)):
    a0=[(1-t0/L)*x+t0/L*y for x,y in zip(A,B)];b0=[(1-min(1,(t0+.08)/L))*x+min(1,(t0+.08)/L)*y for x,y in zip(A,B)];key=tuple(round(x,4)for x in v(a0,.06,0));
    if key in postkeys:continue
    postkeys.add(key);prism([v(a0,.02,1.02),v(b0,.02,1.02),v(b0,.10,1.02),v(a0,.10,1.02)],min(a0[2],b0[2]),'Oak','Oak')
  dyn,slots=base.to_dynamic(mesh);gcount=sum(len(p[3])for p in mesh.parts.values());gm=base.write_static_mesh(GATENAME,dyn,mats,slots,'complex');assert gm and not G(ed.get_nanite_settings(gm),'enabled');ed.remove_collisions(gm);S(gm,'lod_for_collision',0);S(G(gm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);ga=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));assert ga;created.append(ga);ga.set_actor_label(GATELABEL);ga.set_folder_path('C1 Rebuild/06 Lower Street Skeleton');S(ga,'tags',[u.Name('C1_TemporaryGardenGate_DoNotRemoveUntilSupportedBranch')]);gc=ga.get_component_by_class(u.StaticMeshComponent);gc.set_static_mesh(gm);gc.set_collision_profile_name('BlockAll');ga.set_actor_scale3d(V(1,1,1));report['gate_authored_triangles']=gcount;print('LOWER STREET SKELETON CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',count,gcount)
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};a=current[LABEL];sm=a.get_component_by_class(u.StaticMeshComponent).static_mesh;expected=report['authored_triangles']if ACTION=='assemble'else json.load(open(Path(os.environ['HOE_C1_STREET_ASSEMBLED_REPORT'])))['authored_triangles'];assert sm.get_num_triangles(0)==expected and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');gate=current[GATELABEL];gmesh=gate.get_component_by_class(u.StaticMeshComponent).static_mesh;ge=report['gate_authored_triangles']if ACTION=='assemble'else json.load(open(Path(os.environ['HOE_C1_STREET_ASSEMBLED_REPORT'])))['gate_authored_triangles'];assert gmesh.get_num_triangles(0)==ge and gate.get_actor_enable_collision();only=[v for v in current.values()if v!=a];gonly=[v for v in current.values()if v!=gate];records=[];caps=[];guard_hits=[]
  for i,P in enumerate(polys):
   for U,VV in((.25,.25),(.5,.5),(.75,.75)):
    x,y,z=xyz(P,U,VV);h=trace(x,y,only,z+.12,z-.12);hc=trace(x,y,only,z+.12,z-.12,True);world=trace(x,y,[],z+.12,z-.12);rec=dict(cell=i,xyz=[x,y,z],simple=info(h),complex=info(hc),world=info(world));records.append(rec);assert all(v and v[9]==a and abs(local(v[5])[2]-z)<.025 for v in(h,hc,world)),rec
  for g in guards:
   x,y,z=[(v+w)/2 for v,w in zip(g['A'],g['B'])];nx,ny=g['inward'];x+=.06*nx;y+=.06*ny;target=gate if g in gate_guards else a;h=trace(x,y,gonly if g in gate_guards else only,z+1.12,z+.70,True);rec=dict(xy=[x,y],z=z,hit=info(h),temporary=(g in gate_guards));guard_hits.append(rec);assert h and h[9]==target and abs(local(h[5])[2]-(z+1.01))<.035,rec
  def capsule(P,Q,label):
   r=u.SystemLibrary.capsule_trace_single(w,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;rec=dict(label=label,clear=not bool(raw),hit=info(raw));caps.append(rec)
  R1=plan['routes']['R1_B055_Right'];R2=plan['routes']['R2_Parallel'];LOW=plan['routes']['LowerCrosslink'];N1=plan['routes']['R1_Lower'][0];N2=plan['routes']['R2_Lower'][0];FEED=plan['routes']['B055_Feeder'];route=R1[1:]+[N1]+LOW+[N2]+list(reversed(R2[1:]));
  for i,(p,q)in enumerate(zip(route,route[1:])):capsule(p,q,('connected_lower_city_route',i))
  for i,(p,q)in enumerate(zip(FEED,FEED[1:])):capsule(p,q,('B055_feeder',i))
  x,y,z=FEED[-1];capsule((x-.6,y,FEED[-2][2]),(x+.6,y,z-.024),('B055_to_R1_exact_sidewalk_seam',));# Negative test: actual unsupported future garden descent is blocked by exact temporary gate, not by an unrelated actor.
  N2=plan['routes']['R2_Lower'][0];z=N2[2]-.04*3.78;r=u.SystemLibrary.capsule_trace_single(w,at(20.,-66,z+1.12),at(21.3,-66,z+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;report['temporary_gate_negative_capsule']=dict(expected=GATELABEL,hit=info(raw),blocked_as_required=bool(raw and raw[9]==gate));assert raw and raw[9]==gate,report['temporary_gate_negative_capsule'];report['walking_capsules']=caps;report['physical_surface_probes']=records;report['physical_guard_probes']=guard_hits;assert all(r['clear']for r in caps),('actual pedestrian route blocked',[r for r in caps if not r['clear']]);report.update(status='LOWER_STREET_SKELETON_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'LOWER_STREET_SKELETON_SAVED_READBACK_PASS',actual_lod0_triangles=expected);out=D/('lower_street_skeleton_v4_assembled_unsaved.json'if ACTION=='assemble'else'lower_street_skeleton_v4_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(records),len(guard_hits),len(caps))
 except Exception:
  (D/'lower_street_skeleton_v4_physical_error.json').write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names


