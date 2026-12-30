"""Read-only actual verification of four corrected front-door approach reserves. Never creates or saves actors/assets and never removes guard. This is a survey, not a walkability certification."""
import unreal as u,json,math,os,hashlib,time
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLAN=R/'docs/w04/chernokorye-branch-door-approaches-v1.json';assert sha(PLAN)=='32C6A855D1DCC172D539340AE4D289BBB44CD431F30236DC099CE8A2A9265516';plan=json.load(open(PLAN));assert len(plan['selected'])==4 and len(plan['deferred'])==4;MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start=sha(MP);assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'and start==os.environ['HOE_C1_BRANCHDOOR_BASELINE_MAP_SHA256'].upper();base=Path(os.environ['HOE_C1_BRANCHDOOR_BASELINE_PATH']);assert base.parent==D and sha(base)==os.environ['HOE_C1_BRANCHDOOR_BASELINE_SHA256'].upper();baseline=json.load(open(base));ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();actors=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in actors};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in actors};land=[a for a in actors if isinstance(a,u.LandscapeProxy)];assert land;ignore_land=[a for a in actors if a not in land];V=u.Vector;G=lambda a,p:a.get_editor_property(p)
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
report=dict(status='INCOMPLETE',plan_sha256=sha(PLAN),map_sha256=start,baseline_sha256=sha(base),actor_count=len(actors),routes=[],no_save=True,no_placement=True,no_guard_changes=True,playable_entries_certified=False)
for q in plan['selected']:
 road=by[q['road_label']];door=by[q['door_label']];root=by[q['door_label'].removesuffix('_DoorFront')+'_Shell'];assert math.dist(local(door.get_actor_location()),q['actual_door_hinge_xyz'])<.01 and math.dist((door.get_actor_scale3d().x,door.get_actor_scale3d().y,door.get_actor_scale3d().z),(1,1,1))<1e-6;comp=road.get_component_by_class(u.StaticMeshComponent);assert comp and comp.static_mesh;onlyRoad=[a for a in actors if a!=road];n=q['inward_to_house'];rec=dict(id=q['id'],road_mesh=comp.static_mesh.get_path_name(),road_lod0_triangles=comp.static_mesh.get_num_triangles(0),door_actual_transform=local(door.get_actor_location()),door_asset=door.get_component_by_class(u.StaticMeshComponent).static_mesh.get_path_name(),cells=[],seam=[],guards=[],obstructions=[],support_failures=[]);E=q['actual_edge_xyz'];L=q['run_m'];F=q['true_door_facade_xyz'];
 for i,cell in enumerate(q['cells']):
  for j,pp in enumerate(cell['probes']):
   x,y,z=pp['xyz'];station=(x-E[0])*n[0]+(y-E[1])*n[1];gh=trace(x,y,ignore_land);gc=trace(x,y,ignore_land,complex=True);item=dict(cell=i,probe=j,xyz=[x,y,z],terrain_simple=gh,terrain_complex=gc);rec['cells'].append(item)
   if not gh or not gc or abs(gh['xyz'][2]-gc['xyz'][2])>.01 or not -.01<=z-gc['xyz'][2]<=1.2:rec['support_failures'].append(item)
   # Direct seam and door facade boundary have separate two-sided proof below; actual open cell occupancy includes all interior probes.
   if station>.025 and station<L-.025:
    h=trace(x,y,[],z+1.85,z-.12);hc=trace(x,y,[],z+1.85,z-.12,True);item.update(existing_simple=h,existing_complex=hc)
    if any(v and v['actor'] not in {a.get_actor_label()for a in land} for v in(h,hc)):rec['obstructions'].append(item)
 # Each exact old shared edge column and midpoint: inset old road support, and exterior terrain/geometry at +5cm. Keep old rails and record their physical proof independently.
 edge=q['edge_columns'];samples=edge+[[.5*(a[k]+b[k])for k in range(3)]for a,b in zip(edge,edge[1:])]
 for x,y,z in samples:
  X,Y=x-.22*n[0],y-.22*n[1];h=trace(X,Y,onlyRoad,z+.12,z-.12);hc=trace(X,Y,onlyRoad,z+.12,z-.12,True);record=dict(source_edge_xyz=[x,y,z],inset_simple=h,inset_complex=hc,positive_exterior_ground=trace(x+.05*n[0],y+.05*n[1],ignore_land));record['support_pass']=bool(h and hc and h['actor']==hc['actor']==q['road_label']and max(abs(h['xyz'][2]-z),abs(hc['xyz'][2]-z))<.035);rec['seam'].append(record)
 for gg in q['guard_opening_intervals']:
  A,B=gg['source_A'],gg['source_B'];nx,ny=gg['source_inward'];a,b=gg['clip_fraction_sorted'];g=[]
  for t in (a+.1*(b-a),(a+b)/2,b-.1*(b-a)):
   x,y,z=[(1-t)*v+t*w for v,w in zip(A,B)];X,Y=x+.06*nx,y+.06*ny;h=trace(X,Y,onlyRoad,z+1.12,z+.70);hc=trace(X,Y,onlyRoad,z+1.12,z+.70,True);g.append(dict(simple=h,complex=hc,expected_upper_rail_z=z+1.01,pass_rail=bool(h and hc and h['actor']==hc['actor']==q['road_label']and max(abs(h['xyz'][2]-z-1.01),abs(hc['xyz'][2]-z-1.01))<.035)))
  rec['guards'].append(dict(row=gg['source_guard_row'],side=gg['source_side'],samples=g))
 rec['screen_pass']=not rec['support_failures']and not rec['obstructions']and all(v['support_pass']for v in rec['seam'])and all(v['pass_rail']for g in rec['guards']for v in g['samples']);report['routes'].append(rec)
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names and sha(MP)==start;report['status']='BRANCH_DOOR_APPROACH_ACTUAL_SURVEY_COMPLETE_NO_PLACEMENT';report['candidate_pass_count']=sum(r['screen_pass']for r in report['routes']);out=D/('branch_door_approach_actual_survey_v1_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['candidate_pass_count'],out)
