"""Read-only actual current peripheral woodland candidate survey. Forty exact marked sites, three existing mature oak assets. No actors/assets saved or placed, no landscape/forest generation."""
import unreal as u,json,math,os,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLAN=R/'docs/w04/chernokorye-peripheral-woodland-framing-v3.json';assert sha(PLAN)=='5FD3725DB1D012C9B4671D8DB244D41227D408F9E194C86744A05AB9B6BD2FA8';plan=json.load(open(PLAN));assert len(plan['trees'])==40 and len(plan['zones'])==4;MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start=sha(MP);assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'and start==os.environ['HOE_C1_WOODLAND_BASELINE_MAP_SHA256'].upper();base=Path(os.environ['HOE_C1_WOODLAND_BASELINE_PATH']);assert base.parent==D and sha(base)==os.environ['HOE_C1_WOODLAND_BASELINE_SHA256'].upper();baseline=json.load(open(base));ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();actors=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in actors};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in actors};land=[a for a in actors if isinstance(a,u.LandscapeProxy)];assert land;ignore_land=[a for a in actors if a not in land];landlabels={a.get_actor_label()for a in land};V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
def frame(o,yaw):
 c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw));ox,oy,oz=o
 def at(x,y,z=0):return V(ox+100*(x*c-y*s),oy+100*(x*s+y*c),oz+100*z)
 def local(v):X,Y=(v.x-ox)/100,(v.y-oy)/100;return [X*c+Y*s,Y*c-X*s,(v.z-oz)/100]
 return at,local
at,local=frame(plan['frame_cm_yaw'][:3],plan['frame_cm_yaw'][3]);assert math.dist(local(at(2.1,-3.4,5.6)),[2.1,-3.4,5.6])<1e-8

def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(world,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;return dict(actor=raw[9].get_actor_label(),xyz=local(raw[5]))if raw and raw[9]else None
report=dict(status='INCOMPLETE',plan_sha256=sha(PLAN),map_sha256=start,baseline_sha256=sha(base),actor_count=len(actors),points=[],asset_catalog={},nearby_component_bounds=[],tree_proofs=[],unresolved_components=[],no_save=True,no_placement=True,no_terrain_change=True,not_build_approval=True);cache={}
def probe(x,y):
 key=(round(x,6),round(y,6));r=cache.get(key)
 if r is None:
  g=trace(x,y,ignore_land);gc=trace(x,y,ignore_land,complex=True);t=trace(x,y,[]);tc=trace(x,y,[],complex=True);missing=not(g and gc and g['actor']in landlabels and gc['actor']in landlabels);occupied=not(t and tc and t['actor']in landlabels and tc['actor']in landlabels);r=dict(xy=[x,y],terrain=g,terrain_complex=gc,top=t,top_complex=tc,missing=missing,occupied=occupied,terrain_dual_match=bool(g and gc and abs(g['xyz'][2]-gc['xyz'][2])<.01));cache[key]=r
 return r
for p in plan['survey_points']:
 x,y=p['xy'];r=probe(x,y);report['points'].append(dict(r,tags=p['tags']))
# Actual original mature asset geometry and material; actual render root ring proof, not an imaginary AABB root.
for code,d in plan['asset_catalog'].items():
 rec=dict(asset=d['asset']);report['asset_catalog'][code]=rec
 try:
  asset=u.load_asset(d['asset']);assert asset;file=R/'HOE/Content'/(d['asset'].removeprefix('/Game/')+'.uasset');assert sha(file)==d['sha256'];bb=asset.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];mats=[asset.get_material(i).get_path_name().split('.')[-1]for i in range(len(G(asset,'static_materials')))];assert set(mats)==set(d['source_materials']),('unexpected foliage material',mats);dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();S(opts,'request_tangents',False);req=u.GeometryScriptMeshReadLOD();S(req,'lod_type',u.GeometryScriptLODType.RENDER_DATA);S(req,'lod_index',0);u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(asset,dm,opts,req,False);N=dm.get_triangle_count();assert N==asset.get_num_triangles(0)and N>0;verts=set()
  for i in range(N):
   ok,A,B,C=dm.get_triangle_positions(i);assert ok;verts.update(tuple(round(z,5)for z in(v.x,v.y,v.z))for v in(A,B,C))
  del dm;vv=sorted(verts);actualbounds=[[min(v[k]for v in vv)for k in range(3)],[max(v[k]for v in vv)for k in range(3)]];radius=max(math.hypot(*v[:2])for v in vv)/100;srcerr=max(abs(a-b)for v,q in zip(actualbounds,d['source_bounds_cm'])for a,b in zip(v,q));assert srcerr<10. and abs(radius-d['source_radius_m'])<.10 and max(abs(a-b)for v,q in zip(actualbounds,bounds)for a,b in zip(v,q))<.10;root=[v for v in vv if v[2]<0 and math.hypot(*v[:2])<=150];assert len(root)>=6 and min(v[2]for v in root)<-30;angles=sorted(math.atan2(v[1],v[0])for v in root);gaps=[b-a for a,b in zip(angles,angles[1:])]+[angles[0]+math.tau-angles[-1]];assert max(gaps)<=math.radians(100),('root ring angular coverage',code,len(root),gaps);err=[min(math.dist(p,q)for q in root)for p in d['source_root_ring_cm']];rec.update(passed=True,sha256=sha(file),materials=mats,bounds_cm=bounds,actual_render_bounds_cm=actualbounds,actual_render_triangles=N,source_triangles=d['source_triangles'],actual_radius_m=radius,actual_root_vertices_cm=root,source_root_ring_max_error_cm=max(err),actual_ring_gap_max_deg=math.degrees(max(gaps)),source_bounds_error_cm=srcerr)
 except Exception:rec.update(passed=False,error=traceback.format_exc())
# Component-level exact conservative world AABBs, including invisible collision-disabled plants/props and existing forest instances, not actor centers. Only near four bounded zones.
def bbox_points(pts):return [min(v[i]for v in pts)for i in range(3)]+[max(v[i]for v in pts)for i in range(3)]
def box_world(p,e):return bbox_points([local(p+V(dx*e.x,dy*e.y,dz*e.z))for dx in(-1,1)for dy in(-1,1)for dz in(-1,1)])
def gap(x,y,b):return math.hypot(max(b[0]-x,x-b[3],0),max(b[1]-y,y-b[4],0))
def close_any(b):return any(gap(t['xy'][0],t['xy'][1],b)<t['crown_radius_screen_m']+35 for t in plan['trees'])
def margin(label):
 n=label.lower()
 if any(k in n for k in('rail','track','depot','quarry','cave','freight','haul','turnout','turntable','bridge','ballast')):return 20.
 if any(k in n for k in('wall','fortress','gate','cliff','rock')):return 20.
 if any(k in n for k in('street','path','road','door','house','garden','manor','terrace','skeleton','courtyard'))or label.startswith('C1'):return 12.
 return 3.
mesh_types=tuple(v for v in (getattr(u,'StaticMeshComponent',None),getattr(u,'SkeletalMeshComponent',None),getattr(u,'ProceduralMeshComponent',None),getattr(u,'DynamicMeshComponent',None))if v is not None)
for actor in actors:
 if actor in land:continue
 label=actor.get_actor_label();n=label.lower()
 if any(k in n for k in('skysphere','skyatmosphere','skydome','volumetriccloud','exponentialheightfog')):continue
 for comp in actor.get_components_by_class(u.PrimitiveComponent):
  if not isinstance(comp,mesh_types):continue
  try:
   p,e,_=u.SystemLibrary.get_component_bounds(comp);b=box_world(p,e)
   if not close_any(b):continue
   if isinstance(comp,u.InstancedStaticMeshComponent):
    sm=G(comp,'static_mesh');N=comp.get_instance_count();assert sm and N<=20000,('instance bounds too broad for bounded survey',N);bb=sm.get_bounding_box()
    for i in range(N):
     T=comp.get_instance_transform(i,True);T=T[-1]if isinstance(T,tuple)else T;assert T;B=bbox_points([local(T.transform_location(V(x,y,z)))for x in(bb.min.x,bb.max.x)for y in(bb.min.y,bb.max.y)for z in(bb.min.z,bb.max.z)])
     if close_any(B):report['nearby_component_bounds'].append(dict(actor=label,component=comp.get_name(),instance=i,bounds_upper_local_m=B,minimum_crown_clearance_m=margin(label)))
   else:report['nearby_component_bounds'].append(dict(actor=label,component=comp.get_name(),bounds_upper_local_m=b,minimum_crown_clearance_m=margin(label)))
  except Exception:report['unresolved_components'].append(dict(actor=label,component=comp.get_name(),error=traceback.format_exc()))
# Exact narrowphase for one long curved path only. Its rotated AABB is not occupied road. Verify immutable saved/actual current asset and read EVERY actual LOD0 render triangle transformed into current world. Every other component remains conservative AABB, no reduced 12m crown clearance.
SPINE='C1Intermediate_PublicPedestrianSpine';SPINECOMP='StaticMeshComponent0';SP=D/'intermediate_public_spine_v1_saved_readback.json';assert sha(SP)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5';sp=json.load(open(SP));assert sp['status']=='INTERMEDIATE_PUBLIC_SPINE_SAVED_READBACK_PASS'and sp['actual_lod0_triangles']==4776;spine=by[SPINE];sc=spine.get_component_by_class(u.StaticMeshComponent);assert sc.get_name()==SPINECOMP;sm=sc.static_mesh;sf=R/'HOE/Content'/(sp['new_asset_packages'][0].removeprefix('/Game/')+'.uasset');assert sha(sf)=='3FD9B14B2B9672BC650B143F613F0FD11784AC5330035894F632BFD1DF347E91' and sm.get_path_name().split('.')[0]==sp['new_asset_packages'][0] and sm.get_num_triangles(0)==4776;dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();S(opts,'request_tangents',False);req=u.GeometryScriptMeshReadLOD();S(req,'lod_type',u.GeometryScriptLODType.RENDER_DATA);S(req,'lod_index',0);u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(sm,dm,opts,req,False);assert dm.get_triangle_count()==4776;T=sc.get_world_transform();tri=[]
for i in range(dm.get_triangle_count()):
 ok,A,B,C=dm.get_triangle_positions(i);assert ok;tri.append([local(T.transform_location(v))[:2]for v in(A,B,C)])
del dm

def segdistance(p,a,b):
 dx=b[0]-a[0];dy=b[1]-a[1];L=dx*dx+dy*dy;t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L))if L>1e-16 else 0.;return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def polygon_distance(p,P):
 sides=list(zip(P,P[1:]+P[:1]));area=sum(a[0]*b[1]-a[1]*b[0]for a,b in sides);signs=[(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])for a,b in sides]
 if abs(area)>1e-8 and (all(v>=-1e-9 for v in signs)or all(v<=1e-9 for v in signs)):return 0.
 return min(segdistance(p,a,b)for a,b in sides)
spine_narrow={}
for t in plan['trees']:
 p=t['xy'];actual=min(polygon_distance(p,P)for P in tri);prior=min(polygon_distance(p,[v[:2]for v in P])for P in sp['surface_cells']);assert abs(actual-prior)<.25,('actual spine render/saved physical surface mismatch',t['label'],actual,prior);spine_narrow[t['label']]=dict(actual_render_triangle_distance_m=actual,prior_saved_surface_distance_m=prior,retained_clearance_m=12.)
report['spine_narrowphase']=dict(actor=SPINE,component=SPINECOMP,asset_sha256=sha(sf),saved_readback_sha256=sha(SP),actual_render_triangles=len(tri),tree_distances=spine_narrow,unchanged_other_components=True)
for t in plan['trees']:
 rec=dict(label=t['label'],group=t['group'],species=t['species'],xy=t['xy'],uniform_scale=t['uniform_scale'],local_yaw_deg=t['local_yaw_deg']);reasons=[];cat=report['asset_catalog'][t['species']];x,y=t['xy'];scale=t['uniform_scale'];rootproof=[]
 if not cat.get('passed'):reasons.append('asset render/material/root proof failed')
 if report['unresolved_components']:reasons.append('unresolved actual component envelope; review before placement')
 pts=[p for p in report['points']if any(v.startswith(t['label']+':')for v in p['tags'])];rec['survey_point_count']=len(pts);rec['missing_points']=sum(p['missing']for p in pts);rec['occupied_points']=sum(p['occupied']for p in pts);rec['dual_mismatch_points']=sum(not p['terrain_dual_match']for p in pts)
 if rec['missing_points'] or rec['occupied_points'] or rec['dual_mismatch_points']:reasons.append('actual terrain/current top footprint not clear')
 if cat.get('passed'):
  radius=cat['actual_radius_m']*scale;rec['actual_crown_radius_m']=radius;rec['height_m']=cat['actual_render_bounds_cm'][1][2]*scale/100;A=math.radians(t['local_yaw_deg']);ca,sa=math.cos(A),math.sin(A)
  for a,b,c0 in cat['actual_root_vertices_cm']:
   X=x+(a*ca-b*sa)*scale/100;Y=y+(a*sa+b*ca)*scale/100;Z=c0*scale/100;v=probe(X,Y);rootproof.append(dict(xy=[X,Y],root_local_z=Z,actual_terrain=v))
  center=probe(x,y);slope=[]
  for k in range(12):
   ang=k*math.tau/12;p=probe(x+1.2*math.cos(ang),y+1.2*math.sin(ang))
   if p['terrain_complex']and center['terrain_complex']:slope.append(abs(p['terrain_complex']['xyz'][2]-center['terrain_complex']['xyz'][2])/1.2*100)
  rec['actual_root_ring']=rootproof;rec['actual_root_slope_max_pct']=max(slope,default=999.)
  if len(slope)!=12 or rec['actual_root_slope_max_pct']>30.:reasons.append('actual local root slope exceeds 30pct')
  if not center['terrain_complex']or any(v['actual_terrain']['missing']or v['actual_terrain']['occupied']or not v['actual_terrain']['terrain_dual_match']for v in rootproof):reasons.append('exact root ring terrain/contact failed')
  else:
   centerz=center['terrain_complex']['xyz'][2];vals=[v['actual_terrain']['terrain_complex']['xyz'][2]-v['root_local_z']for v in rootproof];lo=max(max(vals)-.90,centerz-.40);hi=min(min(vals)-.10,centerz+.40)
   if lo>hi:reasons.append('cannot ground entire mature trunk ring without excessive burial')
   else:
    z=min(hi,max(lo,centerz+.05));burial=[v-z for v in vals];rec.update(root_z=z,actual_center_ground_z=centerz,root_burial_minmax_m=[min(burial),max(burial)]);assert min(burial)>=.10-1e-7 and max(burial)<=.90+1e-7 and abs(z-centerz)<=.40+1e-7
  actual_gaps=[((spine_narrow[t['label']]['actual_render_triangle_distance_m'] if (b['actor']==SPINE and b['component']==SPINECOMP) else gap(x,y,b['bounds_upper_local_m']))-radius-b['minimum_crown_clearance_m'],b['actor'],b['component'])for b in report['nearby_component_bounds']];assert all(b['minimum_crown_clearance_m']==12. for b in report['nearby_component_bounds']if b['actor']==SPINE and b['component']==SPINECOMP);rec['actual_spine_narrowphase_crown_margin_m']=spine_narrow[t['label']]['actual_render_triangle_distance_m']-radius-12.;best=min(actual_gaps,default=(999.,'None','None'));rec['actual_crown_exclusion_margin_m']=best
  if best[0]<0:reasons.append('actual component/crown exclusion conflict')
  reserves=[(math.hypot(max(b['bounds'][0]-x,x-b['bounds'][1],0),max(b['bounds'][2]-y,y-b['bounds'][3],0))-radius-b['margin_m'],b['name'])for b in plan['exclusion_contract']['explicit_reserves']];rec['explicit_reserve_margin_m']=min(reserves)
  if rec['explicit_reserve_margin_m'][0]<0:reasons.append('explicit future reserve exclusion conflict')
 rec.update(eligible=not reasons,reasons=reasons);report['tree_proofs'].append(rec)
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names and sha(MP)==start;report.update(status='PERIPHERAL_WOODLAND_ACTUAL_SURVEY_COMPLETE_NO_PLACEMENT',eligible_count=sum(t['eligible']for t in report['tree_proofs']),actual_unique_probe_count=len(cache),missing=sum(p['missing']for p in report['points']),occupied=sum(p['occupied']for p in report['points']));out=D/('peripheral_woodland_actual_survey_v2_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['eligible_count'],report['missing'],report['occupied'],len(report['unresolved_components']),out)
