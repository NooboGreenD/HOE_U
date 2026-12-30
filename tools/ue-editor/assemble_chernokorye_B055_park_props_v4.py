"""Tiny optional B055 park dressing: two existing saplings and one bench on proven reserves. Exact baseline, no asset modifications/no auto save."""
import unreal as u,json,math,os,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-B055-open-forecourt-v2.json';S=D/'b055_open_forecourt_v4_saved.json';RR=D/'b055_open_forecourt_v4_saved_readback.json';VR=D/'b055_open_forecourt_v4_verified_reload.json';assert sha(P)=='CF0B06D72C9DAA713D61944B299622EB6645D0F779C8C3DDD5AE3C71F1743AF2'and sha(S)=='C2A364813FB1331790F83A86F8BFDE37058FBDE0F6C3A6819492D4D406AE5B7C'and sha(RR)=='D15DD4C1FA1A84118DEA5E7F854BF54803337D887D2B3F07079D5212D43103D5'and sha(VR)=='6BCB0CD49174587CACA5168576C792BB3AA66CAD696009612A34E910AECDF81B';plan=json.load(open(P));saved=json.load(open(S));proof=json.load(open(RR));assert proof['status']=='B055_OPEN_FORECOURT_SAVED_READBACK_PASS'and len(proof['physical_surface_probes'])==216 and all(q['clear']for q in proof['walking_capsules']);assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ.get('HOE_C1_B055_PROPS_ACTION','preflight');assert ACTION in('preflight','assemble','readback');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);assert start_sha==os.environ['HOE_C1_B055_PROPS_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_B055_PROPS_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_B055_PROPS_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());assert {v[0]for k,v in baseline.items()if k not in before315}==set(filter(None,os.environ.get('HOE_C1_B055_PROPS_BASELINE_EXTRA_LABELS','').split('|')))
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);YAW=74.61460876464841
# Freeze world frame in closures, so subsequent actor/component/local angle aliases cannot overwrite the transform.
def _make_frame(origin_xyz,yaw,vector_ctor):
 ox,oy,oz=origin_xyz;angle=math.radians(yaw);cos_yaw,sin_yaw=math.cos(angle),math.sin(angle)
 def to_world(x,y,z=0):return vector_ctor(ox+100*(x*cos_yaw-y*sin_yaw),oy+100*(x*sin_yaw+y*cos_yaw),oz+100*z)
 def to_local(v):X,Y=(v.x-ox)/100,(v.y-oy)/100;return X*cos_yaw+Y*sin_yaw,Y*cos_yaw-X*sin_yaw,(v.z-oz)/100
 return to_world,to_local
at,local=_make_frame((-2337128.629,-856211.793,3671.268),YAW,V)
assert math.dist(local(at(3.21,-4.56,6.78)),(3.21,-4.56,6.78))<1e-8
F=by['C1B055_OpenForecourt'];assert F.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_B055_OpenForecourtV2';FEED=by['C1LowerStreetSkeleton_ConnectedPedestrian'];LABELS=['C1B055_Park_Bench','C1B055_Park_Tree01','C1B055_Park_Tree02'];assert all((n in by)==(ACTION=='readback')for n in LABELS)
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start_sha,baseline_sha256=sha(basepath),source_forecourt_readback_sha256=sha(RR),new_actor_labels=LABELS,new_asset_packages=[],props=[],walking_capsules=[],no_auto_save=True);available=[q for q in proof['prop_reserves']if q['available_reserve']];assert len(available)==3 and [q['kind']for q in available]==['bench','tree','tree'];source=json.load(open(DOC/'chernokorye-public-square-b055-platform.json'))['props'];prepared=[]
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def ground(x,y):
 h=trace(x,y,[a for a in orig if a not in land]);assert h and h[9]in land;return local(h[5])[2]
def squaretop(x,y):
 only=[a for a in sub.get_all_level_actors()if a!=F];hs=trace(x,y,only,8,5);hc=trace(x,y,only,8,5,True);assert hs and hc and hs[9]==F and hc[9]==F and abs(local(hs[5])[2]-local(hc[5])[2])<.02,('actual exact B055 paver support',x,y,info(hs),info(hc));return local(hc[5])[2]
for i,(q,label)in enumerate(zip(available,LABELS)):
 x,y=q['xy'];asset=u.load_asset(q['asset']);assert asset;bb=asset.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];assert max(abs(a-b)for v,w in zip(bounds,q['actual_bounds_cm'])for a,b in zip(v,w))<.01;src=next(v for v in source if v['pilot_xy']==q['xy']);yaw=src['yaw_world_deg'];scale=1. if i==0 else(.65 if i==1 else.70);rec=dict(label=label,kind=q['kind'],xy=[x,y],asset=q['asset'],bounds_cm=bounds,yaw=yaw,uniform_scale=scale,support=[])
 if i==0:
  # Actual bench feet supported on sloped paver, tiny intentional embed; all four actual footprint corners and center.
  a=math.radians(yaw-YAW);bc,bs=math.cos(a),math.sin(a);pts=[(x+(u*bc-v*bs),y+(u*bs+v*bc))for u,v in((bb.min.x/100,bb.min.y/100),(bb.max.x/100,bb.min.y/100),(bb.max.x/100,bb.max.y/100),(bb.min.x/100,bb.max.y/100),(0,0))];zs=[]
  for p0 in pts:
   z=squaretop(*p0);zs.append(z);top=trace(*p0,[])if ACTION!='readback'else None;su=(-(p0[0]+34.)+(p0[1]+39.3))/math.sqrt(2);sv=(-(p0[0]+34.)-(p0[1]+39.3))/math.sqrt(2);ez=6.786398463527595+.0125*su+.015*sv;assert 1.9<su<4.7 and -3.<sv<-1.55 and abs(z-ez)<.025,('bench exact authored pad',p0,su,sv,z,ez)
   if ACTION!='readback':assert top and top[9]==F,('bench pad occupied',p0,info(top))
   rec['support'].append(dict(xy=p0,paver_z=z,authored_expected_z=ez,square_uv=[su,sv]))
  assert max(zs)-min(zs)<.05;root=min(zs)-bb.min.z/100-.005;rec['root_z']=root;rec['base_embed_range_m']=[.005,.005+max(zs)-min(zs)]
 else:
  radius=max(abs(bb.min.x),abs(bb.max.x),abs(bb.min.y),abs(bb.max.y))*scale/100;assert radius<.60 and 3<=bb.max.z*scale/100<=4.;g=ground(x,y);assert abs(g-q['terrain_z'])<.03;root=g-.02;rec['root_z']=root;rec['soil_radius_m']=.60;rec['actual_scaled_radius_m']=radius;rec['base_buried_m']=g-(root+bb.min.z*scale/100)
  for rad in(0,.35,.60):
   for j in range(1 if rad==0 else 16):
    a=j*math.tau/16;X=x+rad*math.cos(a);Y=y+rad*math.sin(a);h=trace(X,Y,[])if ACTION!='readback'else trace(X,Y,[v for v in orig if v.get_actor_label()in LABELS]);assert h and h[9]in land,('soil/crown reserve not clear from actual old paver/actors',label,X,Y,info(h));rec['support'].append(dict(xy=[X,Y],soil_z=ground(X,Y)))
 report['props'].append(rec);prepared.append((rec,asset,root,yaw,scale))
if ACTION!='readback':assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='B055_PROPS_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('b055_park_props_v4_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(prepared),str(out))
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_B055_PROPS_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_B055_PROPS_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_B055_PROPS_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_B055_PROPS_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='B055_PROPS_PREFLIGHT_PASS_NO_PLACEMENT'and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['props']==json.loads(json.dumps(report['props']))
 try:
  for rec,asset,z,yaw,scale in prepared:
   x,y=rec['xy'];a=sub.spawn_actor_from_class(u.StaticMeshActor,at(x,y,z),u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label(rec['label']);a.set_folder_path('C1 Rebuild/07 B055 Open Forecourt');S(a,'tags',[u.Name('C1_B055_MiniPark_ProvenPocket')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(asset);comp.set_collision_profile_name('BlockAll'if rec['kind']=='bench'else'NoCollision');a.set_actor_scale3d(V(scale,scale,scale))
  print('B055 PARK PROPS CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',len(created))
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()}
  for rec,asset,z,yaw,scale in prepared:
   a=current[rec['label']];comp=a.get_component_by_class(u.StaticMeshComponent);x,y=rec['xy'];s=a.get_actor_scale3d();assert abs((a.get_actor_rotation().yaw-yaw+180)%360-180)<.01 and comp.static_mesh==asset and math.dist(local(a.get_actor_location()),(x,y,z))<.005 and max(abs(v-scale)for v in(s.x,s.y,s.z))<1e-6 and comp.get_collision_profile_name()==('BlockAll'if rec['kind']=='bench'else'NoCollision');rec['actual_transform_exact']=True;rec['actual_collision_profile']=str(comp.get_collision_profile_name())
  def capsule(P,Q,label,blocker=None):
   r=u.SystemLibrary.capsule_trace_single(w,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;rec=dict(label=label,hit=info(raw),expected_blocker=blocker,passed=(not bool(raw)) if blocker is None else bool(raw and raw[9]==current[blocker]));report['walking_capsules'].append(rec);assert rec['passed'],rec
  # Actual unchanged feeder→five steps→square center walk, then both ends of 3.1m central aisle. No arbitrary sweep through occupied seat.
  A=plan['lower_feeder_edge'];B=plan['upper_square_edge'];lo=[(x+y)/2 for x,y in zip(A[0],A[-1])];hi=[(x+y)/2 for x,y in zip(B[0],B[-1])];pts=[(lo[0]+.6,lo[1],lo[2]-.07)]
  for i in range(5):t=(i+.5)/5;pts.append(((1-t)*lo[0]+t*hi[0],(1-t)*lo[1]+t*hi[1],lo[2]+(i+1)*(hi[2]-lo[2])/5))
  pts.extend([tuple(hi),(-34.,-39.3,6.786398463527595)])
  for i,(p,q)in enumerate(zip(pts,pts[1:])):capsule(p,q,('existing_connected_feeder',i))
  t=math.radians(135);c,s=math.cos(t),math.sin(t);C=(-34.,-39.3,6.786398463527595)
  for aisle_run in(-4.2,4.2):capsule(C,(-34+aisle_run*c,-39.3+aisle_run*s,C[2]+.0125*aisle_run),('central_aisle_branch',aisle_run))
  # Intentional negative bench seat collision: approach laterally from central side into actual seat. Tree props are NoCollision and physically outside paved aisle.
  q=prepared[0][0];x,y=q['xy'];a=math.radians(135);nx,ny=-math.sin(a),math.cos(a);z=squaretop(x,y);capsule((x+1.0*nx,y+1.0*ny,z),(x,y,z),'negative_occupied_bench',LABELS[0]);report.update(status='B055_PROPS_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'B055_PROPS_SAVED_READBACK_PASS',positive_clear_capsules=sum(r['expected_blocker']is None and r['passed']for r in report['walking_capsules']),negative_bench_blocked=True);out=D/('b055_park_props_v4_assembled_unsaved.json'if ACTION=='assemble'else'b055_park_props_v4_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(prepared),report['positive_clear_capsules'])
 except Exception:
  (D/'b055_park_props_v4_physical_error.json').write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names


