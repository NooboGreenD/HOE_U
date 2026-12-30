"""Candidate-only measured 215m right-garden pedestrian link. Root owns editor/save. Strict physical preflight, deferred verify, independent reload; no cart or cliff claim."""
import unreal as u,json,math,os,sys,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-right-garden-primary-contour-v1.json';assert sha(P)=='2C25307E01F0D6397B6C13B837ED968791F3ADA1107DBB434DA55DB7E105B9B8';plan=json.load(open(P));assert len(plan['rows'])==89 and plan['cells_count']==176 and not plan['traffic_ready'];assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_RIGHTCONTOUR_ACTION'];assert ACTION in ('preflight','assemble','readback');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);assert start_sha==os.environ['HOE_C1_RIGHTCONTOUR_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_RIGHTCONTOUR_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_RIGHTCONTOUR_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());extra={v[0]for k,v in baseline.items()if k not in before315};assert extra==set(filter(None,os.environ.get('HOE_C1_RIGHTCONTOUR_BASELINE_EXTRA_LABELS','').split('|'))),('unexpected baseline changes',extra)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate'and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);x0,y0,z0,YAW=plan['frame_cm_yaw'];O=V(x0,y0,z0);t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/RightGardenContour';NAME='SM_W04_RightGardenContourV1_GreyStone';PKG=DEST+'/'+NAME;LABEL='C1RightGarden_ConnectedPedestrianContour';assert (LABEL in by)==(ACTION=='readback');assert u.EditorAssetLibrary.does_asset_exist(PKG)==(ACTION=='readback')
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start_sha,baseline_sha256=sha(basepath),plan_sha256=sha(P),route_length_m=plan['route_length_m'],cells=176,pedestrian_only=True,traffic_ready=False,cliff_transfer_not_built=True,upper_stepped_route_not_built=True,no_auto_save=True,new_actor_labels=[LABEL],new_asset_packages=[PKG]);cache={}
if ACTION!='readback':
 densepath=Path(os.environ['HOE_C1_RIGHTCONTOUR_DENSE_SURVEY_PATH']);assert densepath.parent==D and sha(densepath)==os.environ['HOE_C1_RIGHTCONTOUR_DENSE_SURVEY_SHA256'].upper();dense=json.load(open(densepath));assert dense['status']=='RIGHT_GARDEN_CURRENT_READONLY_COMPLETE'and dense['map_sha256']==start_sha and dense['actor_count']==len(orig)and dense['plan_sha256']==sha(P)and dense['primary_missing']==0 and len(dense['primary_points'])==3533 and all(q['present']for q in dense['seams']);report['current_dense_survey_sha256']=sha(densepath)
ignore_land=[a for a in orig if a not in land];startactor=by['C1LowerGardenArrival_Terraces'];endactor=by['C1IntermediateTerrace_MiddleRightGarden_Terrace_PedestrianTerrace_TEMP'];assert startactor.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_LowerGardenArrivalV1_Terraces' and endactor.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_IntermediateTerrace_MiddleRightGarden_Terrace_PedestrianTerrace_TEMP'
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def ground(x,y,occupied=True):
 k=(round(x,6),round(y,6));r=cache.get(k)
 if r is None:
  h=trace(x,y,ignore_land);assert h and h[9]in land,('Landscape missing',x,y);z=local(h[5])[2];top=trace(x,y,[])if ACTION!='readback'else None;r=(z,top);cache[k]=r
 if occupied and ACTION!='readback':assert r[1]and(r[1][9]in land or abs(local(r[1][5])[2]-r[0])<.025),('old actor occupies public spine',x,y,info(r[1]))
 return r[0]
def xyz(P,u,v):
 a,b,c,d=P;weights=(1-u,u-v,v,0)if u>=v else(1-v,0,u,v-u);return tuple(sum(w*p[k]for w,p in zip(weights,P))for k in range(len(P[0])))
rows=plan['rows'];ss=[q['station_m']for q in rows];seams=[]
# Exact physically measured dual old mesh edges. Probe five lateral interior offsets, two longitudinal insets + outward clear, both simple and complex; reconstruct actual planar lateral datum endpoints, no assumption old planned height equals saved.
seamzs=[]
for row,actor,inside,expected in[(rows[0],startactor,-1,plan['source_seam_screen_xyz']),(rows[-1],endactor,1,plan['destination_seam_screen_xyz'])]:
 normal=row['normal'];tangent=(normal[1],-normal[0]);half=row['width_m']/2;only=[a for a in orig if a!=actor];records=[]
 for off in (-half+.012,-half/2,0.,half/2,half-.012):
  x,y=row['center_xy'][0]+normal[0]*off,row['center_xy'][1]+normal[1]*off;rr=[]
  for ds in(.20*inside,.025*inside,-.025*inside):
   X,Y=x+tangent[0]*ds,y+tangent[1]*ds;h=trace(X,Y,only,complex=True);hs=trace(X,Y,only);rr.append(dict(ds=ds,complex=info(h),simple=info(hs)))
  assert all(q['complex']and q['simple']and q['complex']['actor']==actor.get_actor_label()and q['simple']['actor']==actor.get_actor_label()and abs(q['complex']['xyz'][2]-q['simple']['xyz'][2])<.02 for q in rr[:2]) and rr[-1]['complex']is None and rr[-1]['simple']is None,('exact dual old seam',actor.get_actor_label(),off,rr)
  zA,zB=rr[0]['complex']['xyz'][2],rr[1]['complex']['xyz'][2];z=zB+(zB-zA)*.025/.175;records.append(dict(offset_m=off,xy=[x,y],z=z,hits=rr))
 slope=(records[-1]['z']-records[0]['z'])/(records[-1]['offset_m']-records[0]['offset_m']);centerZ=records[2]['z'];assert all(abs(q['z']-(centerZ+slope*q['offset_m']))<.008 for q in records),('old seam not planar',actor.get_actor_label(),records)
 zvals=[centerZ+slope*off for off in(-half,0.,half)];assert all(abs(z-q[2])<.08 for z,q in zip(zvals,expected)),('source or destination actual edge changed from protected reserve',actor.get_actor_label(),zvals,expected);seamzs.append(zvals);seams.append(dict(actor=actor.get_actor_label(),inside_direction=inside,tangent=tangent,zvalues=zvals,records=records))
sourceZ,destZ=seamzs;report['dual_source_seams']=seams
# Readback must reconstruct EXACT authored profile, not refit against subsequently added actors.
if ACTION=='readback':
 saved=json.load(open(Path(os.environ['HOE_C1_RIGHTCONTOUR_ASSEMBLED_REPORT'])));assert saved['status']=='RIGHT_GARDEN_CONTOUR_PHYSICAL_PASS_UNSAVED'and saved['plan_sha256']==sha(P);assert json.dumps(saved['dual_source_seams'],sort_keys=True)==json.dumps(seams,sort_keys=True);tops=saved['actual_top_rows'];polys=saved['surface_cells'];bottoms=saved['bottoms'];guards=saved['guard_intervals'];report.update(actual_top_rows=tops,surface_cells=polys,bottoms=bottoms,guard_intervals=guards,actual_fill_m=saved['actual_fill_m'],max_actual_grade_pct=saved['max_actual_grade_pct'],actual_rail_margin_m=saved['actual_rail_margin_m'],current_dense_survey_sha256=saved['current_dense_survey_sha256'])
else:
 # Live measured rows plus actual interior cells; constraints propagate no-cut terrain to row datums, grade <=18%, exact old edge remains pinned.
 section=[[(x,y)for x,y in q['row_xy']]for q in rows];cross=[[(sourceZ[k]-sourceZ[1])*max(0,1-s/8.)+(destZ[k]-destZ[1])*max(0,1-(ss[-1]-s)/8.)for k in range(3)]for s in ss];base=[max(ground(*v,occupied=(i not in(0,len(rows)-1)))-cross[i][k]for k,v in enumerate(q))+.025 for i,q in enumerate(section)];base[0]=sourceZ[1];base[-1]=destZ[1];samples=[]
 UV=((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8));
 for i in range(len(rows)-1):
  for k in (0,1):
   poly=[section[i][k],section[i+1][k],section[i+1][k+1],section[i][k+1]];rec=[]
   for U,VV in UV:
    x,y=xyz(poly,U,VV);g=ground(x,y,occupied=not((i==0 and U==0)or(i==len(rows)-2 and U==1)));rec.append((U,VV,x,y,g))
   samples.append((i,k,rec))
 # Difference constraints on the centerline, with a tiny margin for fading seam crossfall; reconstruct exact triangular top at every interior actual survey probe.
 limit=.18;center=[]
 for iteration in range(10):
  center=[max(z-limit*abs(v-t)for z,t in zip(base,ss))for v in ss];assert center[0]<=sourceZ[1]+.00001 and center[-1]<=destZ[1]+.00001,('dual fixed seam cannot obey live terrain/grade',center[0],sourceZ[1],center[-1],destZ[1]);center[0]=sourceZ[1];center[-1]=destZ[1];tops=[[[x,y,z+cross[i][k]]for k,(x,y)in enumerate(v)]for i,(v,z)in enumerate(zip(section,center))];polys=[];bottoms=[];fail=[];fill=[]
  for i,k,recs in samples:
   poly=[tops[i][k],tops[i+1][k],tops[i+1][k+1],tops[i][k+1]];polys.append(poly);bottoms.append(min([v[4]for v in recs]+[v[2]for v in poly])-.12)
   for U,VV,x,y,g in recs:
    z=xyz(poly,U,VV)[2];d=z-g;fill.append(dict(cell=i*2+k,xy=[x,y],z=z,ground=g,fill=d));
    if d<-.012:
     if i==0:assert U>1e-6,('existing fixed source end buried',x,y,z,g);base[1]=max(base[1],center[1]+(-d+.018)/U)
     elif i==len(rows)-2:assert U<1-1e-6,('existing fixed destination end buried',x,y,z,g);base[-2]=max(base[-2],center[-2]+(-d+.018)/(1-U))
     else:fail.append((i,-d+.018))
  if not fail and min(q['fill']for q in fill)>=-.012:break
  for i,d in fail:base[i]=max(base[i],center[i]+d);base[i+1]=max(base[i+1],center[i+1]+d)
 else:raise AssertionError(('actual live terrain fit did not converge',min(q['fill']for q in fill)))
 grade=max(abs(center[i+1]-center[i])/(ss[i+1]-ss[i])*100 for i in range(len(ss)-1));assert grade<=18.0001 and max(q['fill']for q in fill)<=.95,('localized support/grade',grade,max(q['fill']for q in fill));report.update(actual_top_rows=tops,surface_cells=polys,bottoms=bottoms,actual_fill_m=fill,max_actual_grade_pct=grade)
 # Exterior side guard only where actual ground drop >45cm; exact natural Market terminal remains open. Ends only guarded if a drop exists, no arbitrary fence repetition.
 guards=[]
 for i in range(len(rows)-1):
  for k,inside in ((0,1),(2,1)):
   A,B=tops[i][k],tops[i+1][k];L=math.dist(A[:2],B[:2]);dx,dy=B[0]-A[0],B[1]-A[1];nx,ny=-dy/L,dx/L;mid=[(a+b)/2 for a,b in zip(A,B)];q=tops[i][inside]
   if (q[0]-A[0])*nx+(q[1]-A[1])*ny<0:nx,ny=-nx,-ny
   drop=max(v[2]-ground(v[0]-.06*nx,v[1]-.06*ny,False)for v in (A,mid,B));
   if drop>.45:guards.append(dict(A=A,B=B,inward=[nx,ny],drop=drop))
 report['guard_intervals']=guards;report['actual_unique_ground_probes']=len(cache)
 # Independent real protected rail AABB. No accepted asset changes allowed by root transaction wrapper.
 railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in railnames);railnames+=sorted(n for n in by if n not in railnames and any(x in n.lower()for x in ('depot','quarry','rail','track','ballast','haul')) and any(x in n.lower()for x in ('track','rail','ballast','train','r479','turnout')) and not ('street' in n.lower() or 'skeleton' in n.lower()));rb={}
 for n in railnames:
  p0,e=by[n].get_actor_bounds(False)
  if e.x>0 and e.y>0:rb[n]=[p0.x-e.x,p0.y-e.y,p0.x+e.x,p0.y+e.y]
 assert all(n in rb for n in railnames[:4])
 def bbox(P):v=[at(x+dx,y+dy)for x,y,z in P for dx in(-.5,.5)for dy in(-.5,.5)];return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
 def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
 margin=min((gap(bbox(p),b),i,n)for i,p in enumerate(polys)for n,b in rb.items());assert margin[0]>=15.,('actual rail exclusion',margin);report['actual_rail_margin_m']=margin
 assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='RIGHT_GARDEN_CONTOUR_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('right_garden_contour_v1_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['actual_unique_ground_probes'],len(guards),max(v['fill']for v in report['actual_fill_m']),str(out))
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_RIGHTCONTOUR_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_RIGHTCONTOUR_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_RIGHTCONTOUR_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_RIGHTCONTOUR_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='RIGHT_GARDEN_CONTOUR_PREFLIGHT_PASS_NO_PLACEMENT' and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['actual_top_rows']==tops and pr['actual_fill_m']==report['actual_fill_m']and pr['guard_intervals']==guards and pr['current_dense_survey_sha256']==report['current_dense_survey_sha256'];sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;base.NO_NANITE=tuple(base.NO_NANITE)+(NAME,);M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(M+'M_W04_Pilot_'+v)for k,v in [('Paver','SidewalkPaver'),('Stone','FoundationStone'),('Oak','WeatheredOak')]};assert all(mats.values());mesh=base.Mesh(29)
 def prism(P,bottom,mat='Paver',side='Stone'):
  v=[tuple(100*q for q in p)for p in P]+[tuple(100*q for q in (p[0],p[1],bottom))for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(p[2]for p in P)>bottom
  for ids in ((0,1,2),(0,2,3)):mesh.face(mat,[v[i]for i in ids],cen)
  for ids in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face(side,[v[i]for i in ids],cen)
 try:
  for q,b in zip(polys,bottoms):prism(q,b)
  postkeys=set()
  for g in guards:
   A,B=g['A'],g['B'];nx,ny=g['inward'];L=math.dist(A[:2],B[:2]);
   def v(p,t,h):return(p[0]+nx*t,p[1]+ny*t,p[2]+h)
   for h in(.42,.93):prism([v(A,.02,h+.08),v(B,.02,h+.08),v(B,.10,h+.08),v(A,.10,h+.08)],min(A[2],B[2])+h,'Oak','Oak')
   for t0 in(0.,max(0,L-.08)):
    a0=[(1-t0/L)*x+t0/L*y for x,y in zip(A,B)];b0=[(1-min(1,(t0+.08)/L))*x+min(1,(t0+.08)/L)*y for x,y in zip(A,B)];key=tuple(round(x,4)for x in v(a0,.06,0));
    if key in postkeys:continue
    postkeys.add(key);prism([v(a0,.02,1.02),v(b0,.02,1.02),v(b0,.10,1.02),v(a0,.10,1.02)],min(a0[2],b0[2]),'Oak','Oak')
  dyn,slots=base.to_dynamic(mesh);count=sum(len(p[3])for p in mesh.parts.values());sm=base.write_static_mesh(NAME,dyn,mats,slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);a=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));assert a;created.append(a);a.set_actor_label(LABEL);a.set_folder_path('C1 Rebuild/10 Right Garden Contour');S(a,'tags',[u.Name('C1_RightGarden_Pedestrian_NoUpperTrainingOrCartClaim')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');a.set_actor_scale3d(V(1,1,1));report['authored_triangles']=count;print('RIGHT GARDEN CONTOUR CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',count)
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};actor=current[LABEL];sm=actor.get_component_by_class(u.StaticMeshComponent).static_mesh;expected=report['authored_triangles']if ACTION=='assemble'else saved['authored_triangles'];assert sm.get_num_triangles(0)==expected and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');only=[v for v in current.values()if v!=actor];records=[];caps=[];guard_hits=[]
  for i,P in enumerate(polys):
   for U,VV in((.25,.25),(.5,.5),(.75,.75)):
    x,y,z=xyz(P,U,VV);h=trace(x,y,only,z+.12,z-.12);hc=trace(x,y,only,z+.12,z-.12,True);world=trace(x,y,[],z+.12,z-.12);rec=dict(cell=i,xyz=[x,y,z],simple=info(h),complex=info(hc),world=info(world));records.append(rec);assert all(v and v[9]==actor and abs(local(v[5])[2]-z)<.025 for v in(h,hc,world)),rec
  for g in guards:
   x,y,z=[(v+w)/2 for v,w in zip(g['A'],g['B'])];nx,ny=g['inward'];x+=.06*nx;y+=.06*ny;h=trace(x,y,only,z+1.12,z+.70,True);rec=dict(xy=[x,y],z=z,hit=info(h));guard_hits.append(rec);assert h and h[9]==actor and abs(local(h[5])[2]-(z+1.01))<.035,rec
  def capsule(P,Q,label):
   r=u.SystemLibrary.capsule_trace_single(w,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;caps.append(dict(label=label,clear=not bool(raw),hit=info(raw)))
  start=tops[0][1];t=seams[0]['tangent'];before=[start[0]-.5*t[0],start[1]-.5*t[1],start[2]];capsule(before,tops[1][1],'old_lower_garden_entry');end=tops[-1][1];t=seams[-1]['tangent'];after=[end[0]+.5*t[0],end[1]+.5*t[1],end[2]];capsule(tops[-2][1],after,'existing_garden_shelf_arrival');
  for i,(p,q)in enumerate(zip(tops,tops[1:])):capsule(p[1],q[1],('full_pedestrian_route',i))
  seam_proof=[]
  for r0,row,old in [(seams[0],tops[0],startactor),(seams[1],tops[-1],endactor)]:
   tangent=r0['tangent'];inside=r0['inside_direction'];center=row[1];n0=rows[0]['normal'] if old==startactor else rows[-1]['normal'];half=math.dist(row[0][:2],row[2][:2])/2
   for off in (-half+.02,-half/2,0.,half/2,half-.02):
    x,y=center[0]+n0[0]*off,center[1]+n0[1]*off;z=center[2]+(row[2][2]-row[0][2])*off/(2*half)
    for ds in(.025*inside,-.025*inside):
     X,Y=x+tangent[0]*ds,y+tangent[1]*ds;h=trace(X,Y,[],z+.15,z-.15);hc=trace(X,Y,[],z+.15,z-.15,True);target=old if ds*inside>0 else actor;item=dict(old=old.get_actor_label(),offset_m=off,ds=ds,expected=target.get_actor_label(),simple=info(h),complex=info(hc));seam_proof.append(item);assert h and hc and h[9]==hc[9]==target and max(abs(local(h[5])[2]-z),abs(local(hc[5])[2]-z))<.035,item
  report.update(walking_capsules=caps,physical_surface_probes=records,physical_guard_probes=guard_hits,physical_dual_seam_probes=seam_proof);assert all(r['clear']for r in caps),('actual pedestrian route blocked',[r for r in caps if not r['clear']]);report.update(status='RIGHT_GARDEN_CONTOUR_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'RIGHT_GARDEN_CONTOUR_SAVED_READBACK_PASS',actual_lod0_triangles=expected);out=D/('right_garden_contour_v1_assembled_unsaved.json'if ACTION=='assemble'else'right_garden_contour_v1_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(records),len(guard_hits),len(caps))
 except Exception:
  (D/('right_garden_contour_v1_physical_error_'+time.strftime('%Y%m%d_%H%M%S')+'.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
