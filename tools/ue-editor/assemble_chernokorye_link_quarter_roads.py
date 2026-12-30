"""Independent actual four-road Weavers district transaction. Exact source right contour and internal shared seams, no auto save."""
import unreal as u,json,math,os,sys,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
PLAN=DOC/'chernokorye-link-quarter-actual-road-profiles-v1.json';SUR=D/'link_quarter_actual_survey.json';RR=D/'right_garden_contour_v1_saved_readback.json';assert sha(PLAN)==os.environ['HOE_C1_LINK_QUARTER_ROAD_PLAN_SHA'].upper()and sha(SUR)==os.environ['HOE_C1_LINK_QUARTER_ACTUAL_SURVEY_SHA'].upper()and sha(RR)=='CA3DAC1F77D976A3E6D2BD97F398C98F3D3CCC780CE03F1D223DE12926A3112A';plan,survey,rr=map(read,(PLAN,SUR,RR));assert plan['status']=='LINK_QUARTER_FRESH_ACTUAL_ROAD_PROFILE_SOURCE_ONLY'and plan['actual_survey_sha256']==sha(SUR)and plan['source_district_sha256']=='C9B7248F68D89137799148E76BEEE6BE6F3F0769B5CD491B80EB0D0E8778623B'and plan['internal_seams_exact']and plan['source_main_unmodified'];assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_LINK_QUARTER_ROAD_ACTION'];assert ACTION in('preflight','assemble','readback')
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);assert start_sha==os.environ['HOE_C1_LINK_QUARTER_ROAD_BASELINE_MAP_SHA'].upper();basepath=Path(os.environ['HOE_C1_LINK_QUARTER_ROAD_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_LINK_QUARTER_ROAD_BASELINE_SHA'].upper();baseline=read(basepath)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()==MAP+'.Chernokorye_RebuildCandidate'and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);x0,y0,z0,YAW=plan['frame_cm_yaw'];O=V(x0,y0,z0);ang=math.radians(YAW);C,H=math.cos(ang),math.sin(ang)
def at(x,y,z=0):return O+V(100*(x*C-y*H),100*(x*H+y*C),100*z)
def local(v):x,y=(v.x-x0)/100,(v.y-y0)/100;return x*C+y*H,y*C-x*H,(v.z-z0)/100
F=by['C1RightGarden_ConnectedPedestrianContour'];fm=F.get_component_by_class(u.StaticMeshComponent).static_mesh;assert fm.get_name()=='SM_W04_RightGardenContourV1_GreyStone'and fm.get_num_triangles(0)==rr['actual_lod0_triangles'];DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/LinkQuarterRoads';routes=plan['routes'];assert [q['name']for q in routes]==['LinkQuarterWestArcA','LinkQuarterWestArcB','LinkQuarterWestCourtLink','LinkQuarterEastRow'];LABELS=['C1LinkQuarter_'+n for n in ('WestArcA','WestArcB','WestCourtLink','EastRow')];NAMES=['SM_W04_LinkQuarter_'+n for n in ('WestArcA','WestArcB','WestCourtLink','EastRow')];PACKAGES=[DEST+'/'+n for n in NAMES];assert all((n in by)==(ACTION=='readback')for n in LABELS)and all(u.EditorAssetLibrary.does_asset_exist(p)==(ACTION=='readback')for p in PACKAGES)
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start_sha,baseline_sha256=sha(basepath),plan_sha256=sha(PLAN),survey_sha256=sha(SUR),source_right_contour_sha256=sha(RR),new_actor_labels=LABELS,new_asset_packages=PACKAGES,routes=[],source_main_unmodified=True,traffic_ready=False,no_auto_save=True);cache={};ignore_land=[a for a in orig if a not in land];onlyF=[a for a in orig if a!=F]
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);q=u.SystemLibrary.line_trace_single(world,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=q[1]if isinstance(q,tuple)else q;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def ground(x,y,allow_source=False,occupied=True):
 key=(round(x,6),round(y,6));r=cache.get(key)
 if r is None:
  g,gc=trace(x,y,ignore_land),trace(x,y,ignore_land,complex=True);assert g and gc and g[9]in land and gc[9]in land and abs(local(g[5])[2]-local(gc[5])[2])<.035,('actual terrain missing/mismatch',x,y);z=local(g[5])[2];tp,tc=(trace(x,y,[]),trace(x,y,[],complex=True))if ACTION!='readback'else(None,None);r=(z,tp,tc);cache[key]=r
 if occupied and ACTION!='readback':assert all(h and (h[9]in land or abs(local(h[5])[2]-r[0])<.025 or(allow_source and h[9]==F))for h in r[1:]),('actual old actor occupies district road',x,y,info(r[1]),info(r[2]))
 return r[0]
def xyz(P,u,v):
 w=(1-u,u-v,v,0)if u>=v else(1-v,0,u,v-u);return tuple(sum(a*b[k]for a,b in zip(w,P))for k in range(len(P[0])))
UV=((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8))
def area(P):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1]))/2
def bbox(P):return(min(v[0]for v in P),min(v[1]for v in P),max(v[0]for v in P),max(v[1]for v in P))
def overlap(P,Q):
 Q=Q if area(Q)>0 else Q[::-1];p=P[:]
 for a,b in zip(Q,Q[1:]+Q[:1]):
  if not p:return 0.
  out=[];cross=lambda v:(b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0])
  for x,y in zip(p,p[1:]+p[:1]):
   X,Y=cross(x),cross(y);ix,iy=X>=-1e-10,Y>=-1e-10
   if ix!=iy:
    t=X/(X-Y);out.append(tuple((1-t)*a+t*b for a,b in zip(x,y)))
   if iy:out.append(y)
  p=out
 return abs(area(p))if p else 0.
def intersects(P,Q):A,B=bbox(P),bbox(Q);return not(A[2]<=B[0]+1e-8 or B[2]<=A[0]+1e-8 or A[3]<=B[1]+1e-8 or B[3]<=A[1]+1e-8)and overlap(P,Q)>1e-7
# Strict geometric no positive-area overlaps globally, including existing right contour. Junctions share boundaries only.
oldpolys=[[v[:2]for v in z]for z in rr['surface_cells']];W=D/'weavers_district_roads_v1_saved_readback.json';assert sha(W)=='75DF6B8E2B97871152486CE3EF49B40B869D51B465D170ABD967203BBC1D0812';weavers=read(W);oldpolys += [[v[:2]for v in c['vertices']]for r in weavers['routes']for c in r['cells']];allcells=[]
for j,rec in enumerate(routes):
 for i,cell in enumerate(rec['cells']):
  P=[v[:2]for v in cell['vertices']];assert not any(intersects(P,Q)for Q in oldpolys),('existing right contour overlap',rec['name'],i)
  assert all(not intersects(P,Q)for _,_,Q in allcells),('new road overlap',rec['name'],i);allcells.append((j,i,P))
assert len(allcells)==plan['total_cells']
# Strict existing seam support/no source surface outside. Geometry is exact older saved contour edge, no removal.
seams=[]
for i in (0,1,3):
 r=routes[i]
 edge=r['source_exact_shared_edge_xyz'];nextrow=r['actual_top_rows'][1];K=r['center_index'];vx,vy=nextrow[K][0]-edge[K][0],nextrow[K][1]-edge[K][1];L=math.hypot(vx,vy);out=(vx/L,vy/L);rec=[]
 for A,B in zip(edge,edge[1:]):
  for t in(.15,.5,.85):
   x,y,z=[a+t*(b-a)for a,b in zip(A,B)];p=[]
   for ds in(-.12,-.025,.025):
    h=trace(x+out[0]*ds,y+out[1]*ds,onlyF);hc=trace(x+out[0]*ds,y+out[1]*ds,onlyF,complex=True);p.append(dict(offset=ds,simple=info(h),complex=info(hc)))
   assert all(v['simple']and v['complex']and v['simple']['actor']==v['complex']['actor']==F.get_actor_label()and abs(v['simple']['xyz'][2]-z)<.05 and abs(v['complex']['xyz'][2]-z)<.05 for v in p[:2])and not p[-1]['simple']and not p[-1]['complex'],('exact right old-side seam mismatch',r['name'],p);rec.append(dict(xyz=[x,y,z],checks=p))
 seams.append(dict(route_index=i,route=r['name'],edge=edge,outward=out,old_source_probes=rec))
report['old_source_seams']=seams
# No guards on exact shared seams. Actual drop measurement on exterior only. Short edge only exempt when strict safe <=45cm.
def guards(rec,idx):
 tops=rec['actual_top_rows'];K=rec['center_index'];out=[];short=[]
 def edge(A,B,center,key):
  dx,dy=B[0]-A[0],B[1]-A[1];L=math.hypot(dx,dy);assert L>1e-8;nx,ny=-dy/L,dx/L;mid=[(a+b)/2 for a,b in zip(A,B)];
  if (center[0]-mid[0])*nx+(center[1]-mid[1])*ny<0:nx,ny=-nx,-ny
  drop=max(v[2]-ground(v[0]-.06*nx,v[1]-.06*ny,False,False)for v in(A,mid,B));
  if L<=.1:assert drop<=.45,('short exposed corner unsafe',rec['name'],key,drop);short.append(dict(edge=key,drop=drop));return
  if drop>.45:out.append(dict(edge=key,A=A,B=B,inward=[nx,ny],drop=drop))
 for j,(A,B)in enumerate(zip(tops,tops[1:])):
  for k in(0,-1):
   if idx<2 and k==(0 if idx==0 else -1):
    ix=rec['seam_indices'];
    if ix['52.4']<=j<ix['55.6']:continue
   edge(A[k],B[k],[(x+y)/2 for x,y in zip(A[K],B[K])],(j,k))
 if idx in(0,1,3):edge(tops[-1][0],tops[-1][-1],tops[-2][K],('cap',-1))
 return out,short
if ACTION=='readback':
 saved=read(Path(os.environ['HOE_C1_LINK_QUARTER_ROAD_ASSEMBLED_REPORT']));assert saved['status']=='LINK_QUARTER_ROADS_PHYSICAL_PASS_UNSAVED'and saved['plan_sha256']==sha(PLAN)and saved['old_source_seams']==json.loads(json.dumps(seams));report['routes']=saved['routes'];report['physical_cells']=saved['physical_cells'];report['actual_rail_margin_m']=saved['actual_rail_margin_m']
else:
 for idx,rec in enumerate(routes):
  r=dict(rec);actual_fills=[]
  for cell in rec['cells']:
   for U,VV in UV:
    x,y,z=xyz(cell['vertices'],U,VV);g=ground(x,y,allow_source=idx in(0,1,3) and cell['row']==0 and U==0);d=z-g;assert -.012<=d<=1.30,('fresh actual road fit differs',rec['name'],cell['row'],cell['column'],d);actual_fills.append(d)
  r['guard_intervals'],r['short_exterior_edges']=guards(rec,idx);r['actual_fill_minmax_m']=[min(actual_fills),max(actual_fills)];r['mesh_triangles']=0;report['routes'].append(r)
 railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];rb={}
 for n in railnames:a,e=by[n].get_actor_bounds(False);rb[n]=[a.x-e.x,a.y-e.y,a.x+e.x,a.y+e.y]
 def wb(P):v=[at(x+dx,y+dy)for x,y in P for dx in(-.5,.5)for dy in(-.5,.5)];return[min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
 def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
 margin=min((gap(wb(P),b),j,i,n)for j,i,P in allcells for n,b in rb.items());assert margin[0]>=15.;report['actual_rail_margin_m']=margin;report['physical_cells']=len(allcells);report['actual_ground_probe_count']=len(cache);assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='LINK_QUARTER_ROADS_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('link_quarter_roads_v1_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['physical_cells'],report['actual_ground_probe_count'],str(out))
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_LINK_QUARTER_ROAD_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_LINK_QUARTER_ROAD_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_LINK_QUARTER_ROAD_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_LINK_QUARTER_ROAD_PREFLIGHT_SHA'].upper();pr=read(pf);assert pr['status']=='LINK_QUARTER_ROADS_PREFLIGHT_PASS_NO_PLACEMENT'and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['routes']==json.loads(json.dumps(report['routes']))and pr['old_source_seams']==json.loads(json.dumps(seams));sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(M+'M_W04_Pilot_'+v)for k,v in [('Paver','SidewalkPaver'),('Stone','FoundationStone'),('Oak','WeatheredOak')]};assert all(mats.values())
 try:
  for rec,assetname,label in zip(report['routes'],NAMES,LABELS):
   base.NO_NANITE=tuple(base.NO_NANITE)+(assetname,);builder=base.Mesh(29)
   def prism(P,bottom,mat='Paver',side='Stone'):
    v=[tuple(100*q for q in p)for p in P]+[tuple(100*q for q in(p[0],p[1],bottom))for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(p[2]for p in P)>bottom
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
   dyn,slots=base.to_dynamic(builder);count=sum(len(p[3])for p in builder.parts.values());sm=base.write_static_mesh(assetname,dyn,mats,slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);actor=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));assert actor;created.append(actor);actor.set_actor_label(label);actor.set_folder_path('C1 Rebuild/15 Link Quarter Roads');S(actor,'tags',[u.Name('C1_LinkQuarter_NoVehicleClaim')]);comp=actor.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');actor.set_actor_scale3d(V(1,1,1));rec['mesh_triangles']=count
  print('LINK QUARTER ROADS CREATED UNSAVED AWAIT DEFERRED PHYSICAL',len(created),report['physical_cells'])
 except Exception:
  for actor in reversed(created):sub.destroy_actor(actor)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};records=[];guards0=[];caps=[];seamproof=[]
  def capsule(P,Q,label):
   r=u.SystemLibrary.capsule_trace_single(world,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;item=dict(label=label,clear=not bool(raw),hit=info(raw));caps.append(item);assert item['clear'],item
  def actual_support(actor,x,y,z):
   h=trace(x,y,[],z+.15,z-.15);hc=trace(x,y,[],z+.15,z-.15,True);assert h and hc and h[9]==hc[9]==actor and max(abs(local(h[5])[2]-z),abs(local(hc[5])[2]-z))<.035,('actual seam/support',actor.get_actor_label(),x,y,z,info(h),info(hc));return dict(simple=info(h),complex=info(hc))
  for idx,(rec,label) in enumerate(zip(report['routes'],LABELS)):
   actor=current[label];sm=actor.get_component_by_class(u.StaticMeshComponent).static_mesh;assert sm.get_num_triangles(0)==rec['mesh_triangles'] and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled')
   for i,cell in enumerate(rec['cells']):
    for U,VV in((.25,.25),(.5,.5),(.75,.75)):
     x,y,z=xyz(cell['vertices'],U,VV);records.append(dict(route=rec['name'],cell=i,xyz=[x,y,z],**actual_support(actor,x,y,z)))
   for g in rec['guard_intervals']:
    x,y,z=[(v+w)/2 for v,w in zip(g['A'],g['B'])];nx,ny=g['inward'];x+=.06*nx;y+=.06*ny;only=[v for v in current.values()if v!=actor];h=trace(x,y,only,z+1.12,z+.70,True);assert h and h[9]==actor and abs(local(h[5])[2]-(z+1.01))<.035;guards0.append(dict(route=rec['name'],hit=info(h)))
   top=rec['actual_top_rows'];K=rec['center_index'];end=rec['seam_indices']['54.0']if idx<2 else len(top)-1
   if idx==3:
    # Positive route intentionally stops safely before a possible terminal guard. The separate physical guard ray checks real rail if present.
    A,B=top[-2][K],top[-1][K];L=math.dist(A[:2],B[:2]);assert L>.56;C0=[a+(1-.55/L)*(b-a)for a,b in zip(A,B)];actual_support(actor,*C0)
    for j in range(end-1):capsule(top[j][K],top[j+1][K],(rec['name'],'center_route',j))
    capsule(A,C0,(rec['name'],'terminal_safe_stop'))
    if any(g['edge'][0]=='cap'for g in rec['guard_intervals']):
     z=u.SystemLibrary.capsule_trace_single(world,at(C0[0],C0[1],C0[2]+1.12),at(B[0],B[1],B[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=z[1]if isinstance(z,tuple)else z;raw=h.to_tuple()if h and h.to_tuple()[0]else None;assert raw and raw[9]==actor;report.setdefault('expected_terminal_guard_hits',[]).append(info(raw))
   else:
    for j in range(end):capsule(top[j][K],top[j+1][K],(rec['name'],'center_route',j))
  # Physical old contour seam: both sides of exact boundary and full capsule from old standing floor to new street center.
  for seam in seams:
   idx=seam['route_index'];rec=report['routes'][idx];edge=rec['source_exact_shared_edge_xyz'];nextrow=rec['actual_top_rows'][1];K=rec['center_index'];out=seam['outward'];actor=current[LABELS[idx]]
   for j,(A,B)in enumerate(zip(edge,edge[1:])):
    for t in(.25,.5,.75):
     Q=[a+t*(b-a)for a,b in zip(A,B)];N=[a+t*(b-a)for a,b in zip(nextrow[j],nextrow[j+1])];L=math.dist(Q[:2],N[:2]);f=.04/L;P=[a+f*(b-a)for a,b in zip(Q,N)];old=[Q[0]-out[0]*.04,Q[1]-out[1]*.04,Q[2]];seamproof.append(dict(route=rec['name'],source=actual_support(F,*old),new=actual_support(actor,*P)))
   A=edge[K];N=nextrow[K];old=[A[0]-out[0]*.50,A[1]-out[1]*.50,A[2]];h=trace(old[0],old[1],[]);assert h and h[9]==F;old[2]=local(h[5])[2];capsule(old,N,(rec['name'],'old_contour_entry'))
  # Internal crosslink edges exact shared vertices. Probe 4cm into each actual surface and walk from spine center through to crosslink.
  for idx in (2,):
   rec=report['routes'][idx];lo,mid,hi=(52.4,54.,55.6);actor=current[LABELS[idx]];top=rec['actual_top_rows'];K=rec['center_index']
   for sidx,rowi,step,name in ((0,0,1,'west'),(1,-1,-1,'east')):
    spine=report['routes'][sidx];target=current[LABELS[sidx]];edge=top[rowi];nextrow=top[rowi+step];Q=edge[K];N=nextrow[K];C0=spine['actual_top_rows'][spine['seam_indices'][str(mid)]][spine['center_index']]
    for j,(A,B)in enumerate(zip(edge,edge[1:])):
     for t in(.25,.5,.75):
      H0=[a+t*(b-a)for a,b in zip(A,B)];H1=[a+t*(b-a)for a,b in zip(nextrow[j],nextrow[j+1])];L=math.dist(H0[:2],H1[:2]);f=.04/L;P=[a+f*(b-a)for a,b in zip(H0,H1)];dx,dy=C0[0]-Q[0],C0[1]-Q[1];L0=math.hypot(dx,dy);T=[H0[0]+dx*.04/L0,H0[1]+dy*.04/L0,H0[2]];seamproof.append(dict(route=rec['name'],side=name,spine=actual_support(target,*T),new=actual_support(actor,*P)))
    capsule(C0,N,(rec['name'],name,'internal_junction'))
  assert len(records)==3*report['physical_cells']and len(seamproof)>0 and all(q['clear']for q in caps);report.update(physical_surface_probes=records,physical_guard_probes=guards0,walking_capsules=caps,physical_seam_probes=seamproof,status='LINK_QUARTER_ROADS_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'LINK_QUARTER_ROADS_SAVED_READBACK_PASS');out=D/('link_quarter_roads_v1_assembled_unsaved.json'if ACTION=='assemble'else'link_quarter_roads_v1_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(records),len(guards0),len(caps),len(seamproof))
 except Exception:
  (D/('link_quarter_roads_v1_physical_error_'+time.strftime('%Y%m%d_%H%M%S')+'.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for actor in reversed(created):sub.destroy_actor(actor)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
