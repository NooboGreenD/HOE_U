"""Read-only exact frozen rail record + current candidate AABB clearance for West T, Market and 10m stub only."""
import math,json,os,hashlib
from pathlib import Path
import unreal as u
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');railD=Path(r'D:/HOEForgeboxBuilds/W04RailSurveyStaging');DOC=R/'docs/w04'
AUD=DOC/'chernokorye-stage3-rail-exclusion.json';assert hashlib.sha256(AUD.read_bytes()).hexdigest().upper()=='DFB8424A76A1F671CF67311D772A7C9517BEDAA5B59D88853E4E6A7B53BFA9FE';audit=json.load(open(AUD));assert audit['status']=='OFFLINE_RAIL_EXCLUSION_GEOMETRY_PASS_NOT_LIVE_GUARD'
for name,expected in audit['source_hashes'].items():
 paths=[railD/name,DOC/name];p=next((x for x in paths if x.is_file()),None);assert p and hashlib.sha256(p.read_bytes()).hexdigest().upper()==expected,(name,expected)
P=DOC/'chernokorye-lower-street-network-v3.json';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()=='A3ABCCF8ED1750D2786441578C4EAD009D9E265FD5ED338743123652F15588D4';plan=json.load(open(P));assert all(v[0]>2. for name in ('WestT','Market','Hauliers')for v in audit['summary'][name].values())
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
def dirty():return list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())
assert not dirty();all_actors=list(sub.get_all_level_actors());names={a.get_name()for a in all_actors};by_label={a.get_actor_label():a for a in all_actors};physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by_label for n in physical+['W04_Candidate_Train_Network'])
O=(-2337128.629,-856211.793);t=math.radians(74.61460876464841);c,s=math.cos(t),math.sin(t)
def world(x,y):return O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c)
def bb(P):P=list(P);return [min(x for x,y in P),min(y for x,y in P),max(x for x,y in P),max(y for x,y in P)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
# Whole T incl exact old asymmetrical sidewalk edge; 0.5m conservative non-road margin.
areas={'WestTMain':bb(world(x,y)for x in(-53.5,-32.5)for y in(6.6,18.9)),'WestTSouth':bb(world(x,y)for x in(-47.28,-38.72)for y in(1.9,12.9)),'HauliersStub10m':bb(world(x,y)for x in(-47.28,-38.72)for y in(-8.1,2.9))}
rows=plan['roads']['Market']['rows'];assert abs(rows[-1]['s']-15.891979832463445)<1e-8
# Actual new road shoulder extent3.78m +0.5m margin; segment AABB conservatively covers curved path.
for i,(a,b)in enumerate(zip(rows,rows[1:])):areas['MarketRow'+str(i)]=bb(world(q['p'][0]+x,q['p'][1]+y)for q in(a,b)for x in(-4.28,4.28)for y in(-4.28,4.28))
bounds={}
for n in physical:
 origin,extent=by_label[n].get_actor_bounds(False);assert extent.x>0 and extent.y>0,(n,extent);bounds[n]=[origin.x-extent.x,origin.y-extent.y,origin.x+extent.x,origin.y+extent.y]
gaps={k:{n:gap(a,b)for n,b in bounds.items()}for k,a in areas.items()};m=min((v,k,n)for k,vs in gaps.items()for n,v in vs.items());assert m[0]>=15.,m
assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==names
report=dict(status='LIVE_WEST_T_RAIL_EXCLUSION_PASS',minimum_world_AABB_gap_m=m,actual_bounds=bounds,conservative_area_world_AABB=areas,gaps_m=gaps,route_hashes_exact=True,audit_sha256=hashlib.sha256(AUD.read_bytes()).hexdigest().upper(),road_buffer_m=4.28,offline_reserved={n:audit['summary'][n]for n in ('WestT','Market','Hauliers')},stub_only=True,no_save=True)
(D/'west_t_live_rail_exclusion.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST T LIVE RAIL EXCLUSION PASS',m)
