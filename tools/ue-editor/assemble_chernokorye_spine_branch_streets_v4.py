"""Three exact side-connected pedestrian urban streets. Two explicit short stepped entrances, source spine unchanged. Candidate only, no automatic save."""
import unreal as u,json,math,os,sys,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLANFILE=DOC/'chernokorye-spine-branch-street-profiles-v3.json';RR=D/'intermediate_public_spine_v1_saved_readback.json';SR=D/'intermediate_public_spine_v1_verified_reload.json';AS=D/'spine_branch_street_actual_survey.json';assert sha(PLANFILE)=='6F5BC84644ED2752075EAE758635D4E5517A3508C0B89651307D4A8C4D6B3EBA'and sha(RR)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5'and sha(AS)=='D4F986B998D4EEAF928D782DB95CBC56A95D6DF522D4FEA87438E9D6C05F38D9';plan=json.load(open(PLANFILE));rr=json.load(open(RR));sr=json.load(open(SR));assert sr['source_readback_sha256']==sha(RR) and sr['status']=='INTERMEDIATE_PUBLIC_SPINE_INDEPENDENT_RELOAD_PASS';assert len(plan['routes'])==3 and sum(q['cells_count']for q in plan['routes'])==424 and [q['step_count']for q in plan['routes']]==[0,2,2];assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_BRANCHSTREETS_ACTION'];assert ACTION in('preflight','assemble','readback');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);assert start_sha==os.environ['HOE_C1_BRANCHSTREETS_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_BRANCHSTREETS_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_BRANCHSTREETS_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());assert {v[0]for k,v in baseline.items()if k not in before315}==set(filter(None,os.environ.get('HOE_C1_BRANCHSTREETS_BASELINE_EXTRA_LABELS','').split('|')))
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);x0,y0,z0,YAW=plan['frame_cm_yaw'];O=V(x0,y0,z0)
def make_frame(origin,yaw,V0):
 ox,oy,oz=origin;a=math.radians(yaw);C,H=math.cos(a),math.sin(a)
 def at(x,y,z=0):return V0(ox+100*(x*C-y*H),oy+100*(x*H+y*C),oz+100*z)
 def local(v):X,Y=(v.x-ox)/100,(v.y-oy)/100;return X*C+Y*H,Y*C-X*H,(v.z-oz)/100
 return at,local
at,local=make_frame((x0,y0,z0),YAW,V);assert math.dist(local(at(2.1,-3.4,5.6)),(2.1,-3.4,5.6))<1e-8
F=by['C1Intermediate_PublicPedestrianSpine'];fm=F.get_component_by_class(u.StaticMeshComponent).static_mesh;assert fm.get_name()=='SM_W04_IntermediatePublicSpineV1_GreyStone'and fm.get_num_triangles(0)==rr['actual_lod0_triangles'];DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/SpineBranchStreets';LABELS=['C1SpineBranch_'+str(i).zfill(2)+'_PedestrianStreet'for i in(1,2,3)];NAMES=['SM_W04_SpineBranch_'+str(i).zfill(2)+'_PedestrianStreet'for i in(1,2,3)];PACKAGES=[DEST+'/'+n for n in NAMES];assert all((n in by)==(ACTION=='readback')for n in LABELS)and all(u.EditorAssetLibrary.does_asset_exist(p)==(ACTION=='readback')for p in PACKAGES)
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start_sha,baseline_sha256=sha(basepath),plan_sha256=sha(PLANFILE),source_spine_readback_sha256=sha(RR),new_actor_labels=LABELS,new_asset_packages=PACKAGES,routes=[],cells=424,pedestrian_only=True,traffic_ready=False,source_main_unmodified=True,no_auto_save=True);cache={};ignore_land=[a for a in orig if a not in land];onlyF=[a for a in orig if a!=F]
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 pos=at(x,y);r=u.SystemLibrary.line_trace_single(world,pos+V(0,0,high*100),pos+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def ground(x,y,occupied=True):
 key=(round(x,6),round(y,6));r=cache.get(key)
 if r is None:
  hit=trace(x,y,ignore_land);assert hit and hit[9]in land,('Landscape missing',x,y);z=local(hit[5])[2];top=trace(x,y,[])if ACTION!='readback'else None;r=(z,top);cache[key]=r
 if occupied and ACTION!='readback':assert r[1]and(r[1][9]in land or abs(local(r[1][5])[2]-r[0])<.025),('old actor occupies branch street',x,y,info(r[1]))
 return r[0]
def xyz(P,u,v):
 a,b,c,d=P;weights=(1-u,u-v,v,0)if u>=v else(1-v,0,u,v-u);return tuple(sum(w*p[k]for w,p in zip(weights,P))for k in range(len(P[0])))
UV=((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8))
def seam_proof(route):
 edge=route['source_exact_shared_edge_xyz'];tx,ty=route['source_tangent'];out=(-ty,tx);d=route['outward_branch_tangent'];out=out if out[0]*d[0]+out[1]*d[1]>0 else(-out[0],-out[1]);probes=[];points=[]
 for A,B in zip(edge,edge[1:]):
  for t in(.05,.5,.95):points.append([(1-t)*a+t*b for a,b in zip(A,B)])
 for x,y,z in points:
  checks=[]
  for ds in(-.20,-.025,.025):
   X,Y=x+out[0]*ds,y+out[1]*ds;h=trace(X,Y,onlyF);hc=trace(X,Y,onlyF,complex=True);checks.append(dict(ds=ds,simple=info(h),complex=info(hc)))
  assert all(q['simple']and q['complex']and q['simple']['actor']==F.get_actor_label()and q['complex']['actor']==F.get_actor_label()and max(abs(q['simple']['xyz'][2]-z),abs(q['complex']['xyz'][2]-z))<.025 for q in checks[:2]) and checks[-1]['simple']is None and checks[-1]['complex']is None,('actual exact old side boundary/guard',route['name'],x,y,z,checks)
  probes.append(dict(source_xyz=[x,y,z],checks=checks))
 return dict(outward_normal=list(out),source_edge_xyz=edge,records=probes)
def fit_route(route,seam):
 rows=route['rows'];ss=[q['station_m']for q in rows];K=route['center_index'];edge=seam['source_edge_xyz'];z0=edge[K][2];fs=route['fractions'];jumps=route['step_risers_at_rows_m'];zone=next(i for i,s in enumerate(ss)if abs(s-route['stair_tread_zone_end_m'])<1e-6);assert len(rows)==len(jumps)and all(0<=v<=.17 for v in jumps)and sum(v>0 for v in jumps)==route['step_count'];assert all(ss[i+1]-ss[i]>=.30-1e-6 for i,v in enumerate(jumps[:-1])if v>0);xy=[q['row_xy']for q in rows];cross=[[(v[2]-z0)*max(0,1-s/8.)for v in edge]for s in ss];rise=[sum(jumps[:i+1])for i in range(len(rows))];before=[a-b for a,b in zip(rise,jumps)];gdist=[0.]
 for j in range(len(rows)-1):gdist.append(gdist[-1]+(.02 if j<zone else .18)*(ss[j+1]-ss[j]))
 requirements=[max(ground(*v,occupied=(i!=0))-cross[i][k]for k,v in enumerate(q))+.025 for i,q in enumerate(xy)];requirements[0]=z0;base=[z-v for z,v in zip(requirements,before)];base[0]=z0;samples=[]
 for i in range(len(rows)-1):
  for k in range(len(fs)-1):
   poly=[xy[i][k],xy[i+1][k],xy[i+1][k+1],xy[i][k+1]];rec=[]
   for U,VV in UV:
    x,y=xyz(poly,U,VV);g=ground(x,y,occupied=not(i==0 and U==0));rec.append((U,VV,x,y,g))
   samples.append((i,k,rec))
 for iteration in range(12):
  core=[max(z-abs(v-t)for z,t in zip(base,gdist))for v in gdist];assert core[0]<=z0+1e-6,('actual bounded entry needs different stair plan; preserve old',route['name'],core[0],z0);core[0]=z0;center=[v+r for v,r in zip(core,rise)];tops=[[[x,y,z+cross[i][k]]for k,(x,y)in enumerate(v)]for i,(v,z)in enumerate(zip(xy,center))];cells=[];fills=[];fail=[]
  for i,k,recs in samples:
   end=[[x,y,z-jumps[i+1]]for x,y,z in tops[i+1]];P=[tops[i][k],end[k],end[k+1],tops[i][k+1]];cells.append(dict(row=i,column=k,vertices=P,bottom=min([q[4]for q in recs]+[v[2]for v in P])-.12))
   for U,VV,x,y,g in recs:
    z=xyz(P,U,VV)[2];d0=z-g;fills.append(dict(row=i,column=k,xy=[x,y],z=z,ground=g,fill=d0))
    if d0<-.012:
     if i==0:assert U>1e-6,('fixed branch entry buried',route['name'],x,y,z,g);fail.append((1,(-d0+.018)/U))
     else:fail.extend((v,-d0+.018)for v in(i,i+1))
  if not fail:break
  for i,d0 in fail:base[i]=max(base[i],core[i]+d0)
 else:raise AssertionError(('actual branch fit did not converge',route['name']))
 grade=max(abs(v-u)/(b-a)*100 for u,v,a,b in zip(core,core[1:],ss,ss[1:]));tread=max((abs(core[j+1]-core[j])/(ss[j+1]-ss[j])*100 for j in range(zone)),default=0.);assert grade<=18.0001 and tread<=2.0001 and max(v['fill']for v in fills)<=1.05 and len(cells)==route['cells_count'];guards=[];short_edges=[]
 # Local side guard only where actual drop>.45m, independently named in report; potential future house entries stay placeholder until safe stair+guard opening same transaction. Source old seam remains open.
 for i,(A,B)in enumerate(zip(tops,tops[1:])):
  end=[[x,y,z-jumps[i+1]]for x,y,z in B]
  for k in(0,len(fs)-1):
   a,b=A[k],end[k];dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);short=(route['name']=='SpineBranchRecon_03'and i==0 and k==len(fs)-1 and abs(L-.021281292110172097)<1e-6);assert L>.1 or short,('unexpected short branch guard edge',route['name'],i,k,L,a,b);nx,ny=-dy/L,dx/L;mid=[(x+y)/2 for x,y in zip(a,b)];q=A[K]
   if (q[0]-a[0])*nx+(q[1]-a[1])*ny<0:nx,ny=-nx,-ny
   drop=max(v[2]-ground(v[0]-.06*nx,v[1]-.06*ny,False)for v in(a,mid,b));
   if short:
    # Exact 2.128cm miter side at Branch03 first .45m tread. It is not a guard rail span. Independently measure actual exposed terrain at both ends/midpoint; only omit if nonhazardous <=45cm, otherwise reject entire stage. Adjacent edges unchanged.
    assert drop<=.45,('short corner requires separate guard redesign; reject',route['name'],i,k,drop,a,b);short_edges.append(dict(row=i,side=1,A=a,B=b,inward=[nx,ny],horizontal_length_m=L,actual_exposed_drop_m=drop,classification='EXACT_SHORT_MITER_NO_GUARD_SAFE_DROP'));continue
   if drop>.45:guards.append(dict(row=i,side=-1 if k==0 else 1,A=a,B=b,inward=[nx,ny],drop=drop))
 a,b=tops[-1][0],tops[-1][-1];dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L;mid=tops[-1][K];prev=tops[-2][K]
 if (prev[0]-mid[0])*nx+(prev[1]-mid[1])*ny<0:nx,ny=-nx,-ny
 drop=max(v[2]-ground(v[0]-.06*nx,v[1]-.06*ny,False)for v in(a,mid,b));
 if drop>.45:guards.append(dict(row=len(tops)-1,side=0,A=a,B=b,inward=[nx,ny],drop=drop))
 return dict(name=route['name'],source_main_station_m=route['source_main_station_m'],source_seam=seam,width_m=route['width_m'],length_m=route['length_m'],center_index=K,fractions=fs,actual_top_rows=tops,step_risers_at_rows_m=jumps,step_count=route['step_count'],stair_tread_zone_end_m=route['stair_tread_zone_end_m'],max_actual_grade_pct=grade,max_actual_tread_grade_pct=tread,actual_fill_m=fills,cells=cells,guard_intervals=guards,short_miter_edge_proof=short_edges,traffic_ready=False,mesh_triangles=0)
if ACTION=='readback':
 saved=json.load(open(Path(os.environ['HOE_C1_BRANCHSTREETS_ASSEMBLED_REPORT'])));assert saved['status']=='SPINE_BRANCH_STREETS_PHYSICAL_PASS_UNSAVED'and saved['plan_sha256']==sha(PLANFILE);report['routes']=saved['routes'];report['actual_rail_margin_m']=saved['actual_rail_margin_m']
 for route,rec in zip(plan['routes'],report['routes']):assert json.dumps(seam_proof(route),sort_keys=True)==json.dumps(rec['source_seam'],sort_keys=True)
else:
 for route in plan['routes']:report['routes'].append(fit_route(route,seam_proof(route)))
 railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in railnames);rb={}
 for n in railnames:p0,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rb[n]=[p0.x-e.x,p0.y-e.y,p0.x+e.x,p0.y+e.y]
 def bbox(P):v=[at(x+dx,y+dy)for x,y,z in P for dx in(-.5,.5)for dy in(-.5,.5)];return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
 def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
 margin=min((gap(bbox(p['vertices']),b),rec['name'],i,n)for rec in report['routes']for i,p in enumerate(rec['cells'])for n,b in rb.items());assert margin[0]>=15.;report['actual_rail_margin_m']=margin;report['actual_unique_ground_probes']=len(cache);assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='SPINE_BRANCH_STREETS_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('spine_branch_streets_v4_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['actual_unique_ground_probes'],str(out))
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_BRANCHSTREETS_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_BRANCHSTREETS_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_BRANCHSTREETS_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_BRANCHSTREETS_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='SPINE_BRANCH_STREETS_PREFLIGHT_PASS_NO_PLACEMENT' and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['routes']==json.loads(json.dumps(report['routes']));sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(M+'M_W04_Pilot_'+v)for k,v in [('Paver','SidewalkPaver'),('Stone','FoundationStone'),('Oak','WeatheredOak')]};assert all(mats.values())
 try:
  for rec,assetname,label in zip(report['routes'],NAMES,LABELS):
   base.NO_NANITE=tuple(base.NO_NANITE)+(assetname,);builder=base.Mesh(29)
   def prism(P,bottom,mat='Paver',side='Stone'):
    v=[tuple(100*q for q in p)for p in P]+[tuple(100*q for q in (p[0],p[1],bottom))for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(p[2]for p in P)>bottom
    for ids in ((0,1,2),(0,2,3)):builder.face(mat,[v[i]for i in ids],cen)
    for ids in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):builder.face(side,[v[i]for i in ids],cen)
   for p in rec['cells']:prism(p['vertices'],p['bottom'])
   postkeys=set()
   for g in rec['guard_intervals']:
    A,B=g['A'],g['B'];nx,ny=g['inward'];L=math.dist(A[:2],B[:2]);
    def vg(p,t,h):return(p[0]+nx*t,p[1]+ny*t,p[2]+h)
    for h in(.42,.93):prism([vg(A,.02,h+.08),vg(B,.02,h+.08),vg(B,.10,h+.08),vg(A,.10,h+.08)],min(A[2],B[2])+h,'Oak','Oak')
    for t0 in(0.,max(0,L-.08)):
     a0=[(1-t0/L)*x+t0/L*y for x,y in zip(A,B)];b0=[(1-min(1,(t0+.08)/L))*x+min(1,(t0+.08)/L)*y for x,y in zip(A,B)];key=tuple(round(x,4)for x in vg(a0,.06,0));
     if key in postkeys:continue
     postkeys.add(key);prism([vg(a0,.02,1.02),vg(b0,.02,1.02),vg(b0,.10,1.02),vg(a0,.10,1.02)],min(a0[2],b0[2]),'Oak','Oak')
   dyn,slots=base.to_dynamic(builder);count=sum(len(p[3])for p in builder.parts.values());sm=base.write_static_mesh(assetname,dyn,mats,slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);actor=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));assert actor;created.append(actor);actor.set_actor_label(label);actor.set_folder_path('C1 Rebuild/13 Upper Branch Streets');S(actor,'tags',[u.Name('C1_UpperBranchPedestrian_NoCartClaim')]);comp=actor.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');actor.set_actor_scale3d(V(1,1,1));rec['mesh_triangles']=count
  print('SPINE BRANCH STREETS CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',len(created),sum(q['mesh_triangles']for q in report['routes']))
 except Exception:
  for actor in reversed(created):sub.destroy_actor(actor)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};records=[];caps=[];guard_hits=[];seam_hits=[];step_hits=[];terminal_checks=[]
  def capsule(P,Q,label):
   r=u.SystemLibrary.capsule_trace_single(world,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;caps.append(dict(label=label,clear=not bool(raw),hit=info(raw)))
  for rec,route,label in zip(report['routes'],plan['routes'],LABELS):
   actor=current[label];sm=actor.get_component_by_class(u.StaticMeshComponent).static_mesh;assert sm.get_num_triangles(0)==rec['mesh_triangles'] and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');only=[v for v in current.values()if v!=actor];rprobes=[];rguards=[];rseams=[];rsteps=[];short_proof=[]
   for v in rec['short_miter_edge_proof']:
    A,B=v['A'],v['B'];mid=[(x+y)/2 for x,y in zip(A,B)];nx,ny=v['inward'];ig=[a for a in current.values()if a not in land];ds=[]
    for X,Y,Z in(A,mid,B):
     h=trace(X-.06*nx,Y-.06*ny,ig);assert h and h[9]in land,('short edge actual terrain missing',v);ds.append(Z-local(h[5])[2])
    assert v['classification']=='EXACT_SHORT_MITER_NO_GUARD_SAFE_DROP' and abs(v['horizontal_length_m']-.021281292110172097)<1e-6 and max(ds)<=.45 and abs(max(ds)-v['actual_exposed_drop_m'])<.005;short_proof.append(dict(actual_exposed_drop_m=max(ds),terrain_actual_unchanged=True,guard_not_required=True))
   rec['physical_short_miter_edges']=short_proof
   for i,cell in enumerate(rec['cells']):
    P=cell['vertices']
    for U,VV in((.25,.25),(.5,.5),(.75,.75)):
     x,y,z=xyz(P,U,VV);h=trace(x,y,only,z+.12,z-.12);hc=trace(x,y,only,z+.12,z-.12,True);top=trace(x,y,[],z+.12,z-.12);item=dict(route=rec['name'],cell=i,xyz=[x,y,z],simple=info(h),complex=info(hc),world=info(top));records.append(item);rprobes.append(item);assert all(v and v[9]==actor and abs(local(v[5])[2]-z)<.025 for v in(h,hc,top)),item
   for g in rec['guard_intervals']:
    x,y,z=[(v+w)/2 for v,w in zip(g['A'],g['B'])];nx,ny=g['inward'];x+=.06*nx;y+=.06*ny;h=trace(x,y,only,z+1.12,z+.70,True);item=dict(route=rec['name'],xy=[x,y],z=z,hit=info(h));guard_hits.append(item);rguards.append(item);assert h and h[9]==actor and abs(local(h[5])[2]-(z+1.01))<.035,item
   out=rec['source_seam']['outward_normal'];jump=rec['step_risers_at_rows_m'][0]
   def barycentric_xy(P,X,Y):
    a,b,c=P;ux,uy=b[0]-a[0],b[1]-a[1];vx,vy=c[0]-a[0],c[1]-a[1];wx,wy=X-a[0],Y-a[1];det=ux*vy-uy*vx;assert abs(det)>1e-10;v=(wx*vy-wy*vx)/det;w=(ux*wy-uy*wx)/det;return (1-v-w,v,w)
   # Every source seam sample is retained. The new-side probe is exactly 2.5cm
   # perpendicular to the shared edge, but follows its actual first-cell miter
   # toward the corresponding next-row point, not an arbitrary normal ray.
   # The two authored top triangles must contain the probe strictly, and its
   # expected Z is their exact barycentric surface. No collision/width gate relaxed.
   for n,sp0 in enumerate(rec['source_seam']['records']):
    x,y,z=sp0['source_xyz'];k=n//3;t=(.05,.5,.95)[n%3];cell=rec['cells'][k];assert cell['row']==0 and cell['column']==k;P=cell['vertices'];A=[(1-t)*P[0][i]+t*P[3][i]for i in range(3)];B=[(1-t)*P[1][i]+t*P[2][i]for i in range(3)];assert math.dist(A,[x,y,z+jump])<1e-7;d=[B[i]-A[i]for i in(0,1)];advance=sum(a*b for a,b in zip(d,out));assert advance>.025;f=.025/advance;assert 0<f<1
    for ds in(-.025,.025):
     if ds<0:X,Y=x+out[0]*ds,y+out[1]*ds;Z=z;weights=None;tri_index=None
     else:
      X,Y=x+d[0]*f,y+d[1]*f;assert abs((X-x)*out[0]+(Y-y)*out[1]-.025)<1e-8;triangles=[[P[i]for i in ids]for ids in((0,1,2),(0,2,3))];options=[(min(w),i,w)for i,T in enumerate(triangles)for w in[barycentric_xy(T,X,Y)]];margin,tri_index,weights=max(options);assert margin>1e-6,('new-side sample outside authored first-cell top',rec['name'],n,[X,Y],options);Z=sum(w*p[2]for w,p in zip(weights,triangles[tri_index]));assert abs(Z-(z+jump))<.025,('unexpected seam profile discontinuity',rec['name'],n,Z,z,jump)
     h=trace(X,Y,[],Z+.12,Z-.12);hc=trace(X,Y,[],Z+.12,Z-.12,True);target=F if ds<0 else actor;item=dict(route=rec['name'],seam_sample=n,source_xyz=[x,y,z],probe_xyz=[X,Y,Z],ds=ds,expected=target.get_actor_label(),expected_z=Z,first_cell_barycentric=weights,first_cell_triangle=tri_index,simple=info(h),complex=info(hc));seam_hits.append(item);rseams.append(item);assert h and hc and h[9]==hc[9]==target and max(abs(local(h[5])[2]-Z),abs(local(hc[5])[2]-Z))<.035,item
   tops=rec['actual_top_rows'];K=rec['center_index'];start=tops[0][K];oldz=start[2]-jump;before=[start[0]-.6*out[0],start[1]-.6*out[1],oldz];capsule(before,start,(rec['name'],'existing_spine_to_entry_step'))
   terminal=[g for g in rec['guard_intervals']if g['side']==0];assert len(terminal)<=1;assert bool(terminal)==(rec['name']in('SpineBranchRecon_01','SpineBranchRecon_02')),('unexpected terminal guard topology',rec['name'],terminal)
   for i,(p,q) in enumerate(zip(tops,tops[1:])):
    if i!=len(tops)-2 or not terminal:capsule(p[K],q[K],(rec['name'],'full_center_route',i));continue
    # The actual cul-de-sac is guarded, not a through route. Walk the full final
    # center segment to a standing point .55m before its terminal rail, including
    # the complete 70x180 capsule; then deliberately try to cross the real rail.
    # The end cap has no alternate exit until a future separately fitted extension.
    g=terminal[0];A,B=g['A'],g['B'];nx,ny=g['inward'];P,Q=p[K],q[K];assert g['row']==len(tops)-1 and abs((Q[0]-A[0])*nx+(Q[1]-A[1])*ny)<1e-7;L=(P[0]-Q[0])*nx+(P[1]-Q[1])*ny;assert L>.55;f=.55/L;stand=[(1-f)*a+f*b for a,b in zip(Q,P)];assert abs((stand[0]-A[0])*nx+(stand[1]-A[1])*ny-.55)<1e-7;h=trace(stand[0],stand[1],[],stand[2]+.12,stand[2]-.12);hc=trace(stand[0],stand[1],[],stand[2]+.12,stand[2]-.12,True);assert h and hc and h[9]==hc[9]==actor and max(abs(local(h[5])[2]-stand[2]),abs(local(hc[5])[2]-stand[2]))<.025,('terminal standing floor',rec['name'],stand,info(h),info(hc));capsule(P,stand,(rec['name'],'full_center_route_to_guarded_terminal',i));assert caps[-1]['clear'],caps[-1]
    # The attempted route to the exact terminal must hit the intentional actual
    # upper guard close to its center, not ground, a tread, nor another obstacle.
    capsule(stand,Q,(rec['name'],'negative_terminal_guard',i));negative=caps.pop();hit=negative['hit'];assert not negative['clear']and hit and hit['actor']==label,negative;hx,hy,hz=hit['xyz'];guard_depth=(hx-A[0])*nx+(hy-A[1])*ny;guard_height=hz-Q[2];assert -.01<=guard_depth<=.12 and .89<=guard_height<=1.05 and math.hypot(hx-Q[0],hy-Q[1])<=.40,('expected actual terminal rail hit',rec['name'],negative,guard_depth,guard_height);terminal_checks.append(dict(route=rec['name'],row=i,full_capsule_cm=[70,180],standing_xyz=stand,standing_clearance_m=.55,standing_floor_simple=info(h),standing_floor_complex=info(hc),guard_depth_m=guard_depth,guard_height_m=guard_height,negative_crossing=negative,terminal_dead_end_guarded=True))
   for i,jump in enumerate(rec['step_risers_at_rows_m']):
    if jump<=0:continue
    z0=tops[i][K][2];x,y=tops[i][K][:2];d=out if i==0 else [(tops[i+1][K][k]-tops[i-1][K][k])for k in(0,1)];L=math.hypot(*d);d=[v/L for v in d];hits=[]
    for ds in(-.025,.025):
     X,Y=x+ds*d[0],y+ds*d[1];Z=z0-(jump if ds<0 else 0.);h=trace(X,Y,[],Z+.12,Z-.12);hc=trace(X,Y,[],Z+.12,Z-.12,True);target=F if i==0 and ds<0 else actor;assert h and hc and h[9]==hc[9]==target and max(abs(local(h[5])[2]-Z),abs(local(hc[5])[2]-Z))<.025,('actual step tread/edge',rec['name'],i,ds,info(h),info(hc),Z);hits.append(local(hc[5])[2])
    item=dict(route=rec['name'],row=i,authored_riser_m=jump,actual_riser_m=hits[1]-hits[0],tread_run_m=route['rows'][i+1]['station_m']-route['rows'][i]['station_m']);assert abs(item['actual_riser_m']-jump)<.025 and item['actual_riser_m']<=.18 and item['tread_run_m']>=.30;step_hits.append(item);rsteps.append(item)
   rec.update(physical_surface_probes=rprobes,physical_guard_probes=rguards,physical_source_seam_probes=rseams,physical_step_probes=rsteps)
  report.update(physical_surface_probes=records,walking_capsules=caps,physical_guard_probes=guard_hits,physical_source_seam_probes=seam_hits,physical_step_probes=step_hits,physical_terminal_guard_checks=terminal_checks);assert len(terminal_checks)==2 and len(records)==424*3 and len(step_hits)==4 and all(q['clear']for q in caps),('actual branch route blocked',[q for q in caps if not q['clear']]);report.update(status='SPINE_BRANCH_STREETS_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'SPINE_BRANCH_STREETS_SAVED_READBACK_PASS');out=D/('spine_branch_streets_v4_assembled_unsaved.json'if ACTION=='assemble'else'spine_branch_streets_v4_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(records),len(guard_hits),len(caps),len(step_hits))
 except Exception:
  (D/('spine_branch_streets_v4_physical_error_'+time.strftime('%Y%m%d_%H%M%S')+'.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for actor in reversed(created):sub.destroy_actor(actor)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
