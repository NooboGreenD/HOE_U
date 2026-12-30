"""Read-only actual macro garden survey: current candidate, five actual side seams, all terrain and occupancy. No actors/assets saved or placed."""
import unreal as u,json,math,os,hashlib,time
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLAN=R/'docs/w04/chernokorye-right-garden-precinct-v2.json';assert sha(PLAN)=='59A13F236EDA6BB2A876F494E565C651C0939A8F18A448E9A473786599008BC7';plan=json.load(open(PLAN));assert len(plan['survey_points'])==5622 and len(plan['plots'])==4 and len(plan['rungs'])==5;MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start=sha(MP);assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'and start==os.environ['HOE_C1_GARDENPRECINCT_BASELINE_MAP_SHA256'].upper();base=Path(os.environ['HOE_C1_GARDENPRECINCT_BASELINE_PATH']);assert base.parent==D and sha(base)==os.environ['HOE_C1_GARDENPRECINCT_BASELINE_SHA256'].upper();baseline=json.load(open(base));ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();actors=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in actors};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in actors};land=[a for a in actors if isinstance(a,u.LandscapeProxy)];assert land;ignore_land=[a for a in actors if a not in land];F=by[plan['main_route_label']];assert all(n in by for n in plan['old_orchard_immutable_labels']);onlyF=[a for a in actors if a!=F];V=u.Vector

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
report=dict(status='INCOMPLETE',plan_sha256=sha(PLAN),map_sha256=start,baseline_sha256=sha(base),actor_count=len(actors),points=[],seams=[],actor_bounds=[],asset_catalog=[],no_save=True,no_placement=True,no_guard_changes=True,not_build_approval=True);landlabels={a.get_actor_label()for a in land};counts={}
for p in plan['survey_points']:
 x,y=p['xy'];g=trace(x,y,ignore_land);gc=trace(x,y,ignore_land,complex=True);t=trace(x,y,[]);tc=trace(x,y,[],complex=True);missing=not(g and gc and g['actor']in landlabels and gc['actor']in landlabels);occupied=not(t and tc and t['actor']in landlabels and tc['actor']in landlabels);zmatch=bool(g and gc and abs(g['xyz'][2]-gc['xyz'][2])<.01);report['points'].append(dict(xy=[x,y],tags=p['tags'],terrain=g,terrain_complex=gc,top=t,top_complex=tc,missing=missing,occupied=occupied,terrain_dual_match=zmatch))
 for tag in p['tags']:
  rec=counts.setdefault(tag,dict(points=0,missing=0,occupied=0,terrain_mismatch=0));rec['points']+=1;rec['missing']+=missing;rec['occupied']+=occupied;rec['terrain_mismatch']+=not zmatch
for r in plan['rungs']:
 E=r['existing_source_edge_xyz'];center=E[1];p=r['centerline_xy'][-1];L=math.dist(center[:2],p);n=[(b-a)/L for a,b in zip(center,p)];points=E+[[.5*(a[k]+b[k])for k in range(3)]for a,b in zip(E,E[1:])];proof=[]
 for x,y,z in points:
  for ds in(-.20,-.025,.025):
   X,Y=x+n[0]*ds,y+n[1]*ds;h=trace(X,Y,onlyF);hc=trace(X,Y,onlyF,complex=True);good=bool(h and hc and h['actor']==hc['actor']==F.get_actor_label()and abs(h['xyz'][2]-hc['xyz'][2])<.025 and abs(hc['xyz'][2]-z)<.035)if ds<0 else h is None and hc is None;proof.append(dict(source_xyz=[x,y,z],ds=ds,actual_simple=h,actual_complex=hc,pass_seam=good))
 report['seams'].append(dict(name=r['name'],source_row=r['main_row'],records=proof,pass_seam=all(v['pass_seam']for v in proof)))
# Actual bounds of current actors are needed for plant envelope and legacy row/route protection. Store only those in broad garden upper-local extent + rail/depot actors.
loX=min(p['xy'][0]for p in plan['survey_points'])-10;hiX=max(p['xy'][0]for p in plan['survey_points'])+10;loY=min(p['xy'][1]for p in plan['survey_points'])-10;hiY=max(p['xy'][1]for p in plan['survey_points'])+10
for actor in actors:
 if actor in land:continue
 p,e=actor.get_actor_bounds(False);name=actor.get_actor_label();corners=[local(p+V(dx*e.x,dy*e.y,dz*e.z))for dx in(-1,1)for dy in(-1,1)for dz in(-1,1)];bb=[min(q[k]for q in corners)for k in range(3)]+[max(q[k]for q in corners)for k in range(3)];rail=any(x in name.lower()for x in('rail','track','depot','r479','ballast','quarry'))
 if rail or (bb[0]<=hiX and bb[3]>=loX and bb[1]<=hiY and bb[4]>=loY):report['actor_bounds'].append(dict(label=name,bounds_upper_local_m=bb,rail_related=rail))
for name,assetpath in plan['plant_assets'].items():
 asset=u.load_asset(assetpath);assert asset;bb=asset.get_bounding_box();file=R/'HOE/Content'/((assetpath.removeprefix('/Game/'))+'.uasset');report['asset_catalog'].append(dict(species=name,path=assetpath,sha256=sha(file),bounds_cm=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]],lod0_triangles=asset.get_num_triangles(0)))
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names and sha(MP)==start;report.update(status='RIGHT_GARDEN_PRECINCT_ACTUAL_SURVEY_COMPLETE_NO_PLACEMENT',counts_by_tag=counts,missing=sum(p['missing']for p in report['points']),occupied=sum(p['occupied']for p in report['points']),terrain_mismatch=sum(not p['terrain_dual_match']for p in report['points']));out=D/('right_garden_precinct_actual_survey_v2_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(report['points']),report['missing'],report['occupied'],report['terrain_mismatch'],[r['pass_seam']for r in report['seams']],out)
