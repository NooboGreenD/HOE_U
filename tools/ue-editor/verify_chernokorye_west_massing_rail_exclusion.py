"""Live current candidate West massing rail exclusion, all 5 roof/court/front approach envelopes, no save."""
import unreal as u,json,math,os,hashlib
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');railD=Path(r'D:/HOEForgeboxBuilds/W04RailSurveyStaging');DOC=R/'docs/w04';assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';P=DOC/'chernokorye-west-massing-v3.json';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();assert sha(P)=='AAE3C3166F18CF5D2EAC6E5C72C430883B0A3C133082D3996A5D53128CAC8530';plan=json.load(open(P));assert len(plan['lots'])==5 and all(min(q['rail_offline_m'].values())>2 for q in plan['lots'])
AUD=DOC/'chernokorye-stage3-rail-exclusion.json';assert sha(AUD)=='DFB8424A76A1F671CF67311D772A7C9517BEDAA5B59D88853E4E6A7B53BFA9FE';audit=json.load(open(AUD));assert audit['status']=='OFFLINE_RAIL_EXCLUSION_GEOMETRY_PASS_NOT_LIVE_GUARD'
for name,h in audit['source_hashes'].items():p=next((x for x in(railD/name,DOC/name)if x.is_file()),None);assert p and sha(p)==h,name
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
def dirty():return list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())
assert not dirty();actors=list(sub.get_all_level_actors());names={a.get_name()for a in actors};by={a.get_actor_label():a for a in actors};physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in physical+['W04_Candidate_Train_Network'])
O=(-2337128.629,-856211.793);t=math.radians(74.61460876464841);c,s=math.cos(t),math.sin(t)
def world(x,y):return O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c)
def bb(P):P=list(P);return [min(x for x,y in P),min(y for x,y in P),max(x for x,y in P),max(y for x,y in P)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
areas={}
for q in plan['lots']:
 points=q['whole_source_roof_polygon']+q['rear_court_polygon'];X,Y,Z=q['root_local_xyz'];W,L=q['footprint_m'];front=q['front_y'];side=1 if q['yaw_world_deg']<180 else -1;ey=min(d['actual_saved_paver_edge'][1]for d in q['doors'])if side>0 else max(d['actual_saved_paver_edge'][1]for d in q['doors']);points += [(X+x,y)for x in(-W/2,W/2)for y in(front,ey)];areas[q['id']]=bb(world(x+dx,y+dy)for x,y in points for dx in(-.5,.5)for dy in(-.5,.5))
bounds={}
for n in physical:o,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;bounds[n]=[o.x-e.x,o.y-e.y,o.x+e.x,o.y+e.y]
gaps={k:{n:gap(a,b)for n,b in bounds.items()}for k,a in areas.items()};m=min((v,k,n)for k,vs in gaps.items()for n,v in vs.items());assert m[0]>=15,m;assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==names
report=dict(status='LIVE_WEST_MASSING_RAIL_EXCLUSION_PASS',minimum_world_AABB_gap_m=m,five_lots=list(areas),actual_bounds=bounds,conservative_area_world_AABB=areas,gaps_m=gaps,route_hashes_exact=True,no_save=True);(D/'west_massing_live_rail_exclusion.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST MASSING LIVE RAIL EXCLUSION PASS',m)
