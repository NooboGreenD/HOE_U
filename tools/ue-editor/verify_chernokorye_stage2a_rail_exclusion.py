"""Read-only live rail-exclusion proof for Stage2A, plus exact frozen route hashes."""
import math,json,os,hashlib,sys
from pathlib import Path
import unreal as u
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229");railD=Path(r"D:/HOEForgeboxBuilds/W04RailSurveyStaging")
level=u.get_editor_subsystem(u.LevelEditorSubsystem);ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
def dirty():return list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())
assert not dirty()
mode=os.environ.get("HOE_C1_RAIL_CHECK_AREA","east");assert mode in ("east","rear")
audit=json.loads((R/"docs/w04"/("chernokorye-stage2-rail-exclusion.json" if mode=="east" else "chernokorye-stage4-rail-exclusion.json")).read_text(encoding="utf8"));assert audit["status"]==("OFFLINE_RAIL_EXCLUSION_GEOMETRY_PASS_NOT_LIVE_WORLD_GUARD" if mode=="east" else "OFFLINE_RAIL_EXCLUSION_GEOMETRY_PASS_NOT_LIVE_GUARD")
for name,hash in audit["source_hashes"].items():
 f=railD/name
 if not f.exists():f=R/"docs/w04"/name
 if not f.exists():f=next(D.parent.rglob(name))
 assert hashlib.sha256(f.read_bytes()).hexdigest().upper()==hash
physical=["W04_Candidate_Pilot_BallastSupport","W04_Candidate_Pilot_Track","W04_Candidate_Train_R479","W04_Candidate_Train_Ore01"]
actors={a.get_actor_label():a for a in sub.get_all_level_actors()}
assert all(n in actors for n in physical+["W04_Candidate_Train_Network"])
O=(-2337128.629,-856211.793);a=math.radians(74.61460876464841);c,s=math.cos(a),math.sin(a)
def world(x,y):return O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c)
def bb(pts):return [min(p[0]for p in pts),min(p[1]for p in pts),max(p[0]for p in pts),max(p[1]for p in pts)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
mode=os.environ.get("HOE_C1_RAIL_CHECK_AREA","east");assert mode in ("east","rear")
plan=json.loads((R/"docs/w04/chernokorye-lower-posad-stage2-porch-options.json").read_text(encoding="utf8"))
areas={}
for q in plan:
 X,Y,Z=q["root_local_xyz"];W,L=q["whole_dimensions_m"];t=math.radians(q["yaw_world_deg"])-a;ct,st=math.cos(t),math.sin(t)
 pts=[world(X+x*ct-y*st,Y+x*st+y*ct) for x in (-W/2-.2,W/2+.2) for y in (-L/2-3.5,L/2+3.5)]
 areas[q["id"]]=bb(pts)
sys.path.insert(0,str(R/"tools/ue-editor"))
import chernokorye_stage2a_road_curve as curve
curve_check=curve.check();assert curve_check["resampled_min_radius_m"]>=14
path=curve.dense(.10)
for i,(A,B) in enumerate(zip(path,path[1:])):
 areas["Road"+str(i)]=bb([world(P[0]+x,P[1]+y)for P in (A,B) for x in (-5.,5.) for y in (-5.,5.)])
if mode=="rear":
 areas={}
 rear=json.loads((R/"docs/w04/chernokorye-rear-court-plan-v4.json").read_text(encoding="utf8"))
 spurs=json.loads((R/"docs/w04/chernokorye-rear-court-spurs.json").read_text(encoding="utf8"))
 for label,seq in [("RearMain",rear["segments"])]+[(x["id"],x["segments"])for x in spurs]:
  for i,q in enumerate(seq):
   areas[label+str(i)]=bb([world(P[0]+x,P[1]+y)for P in q["A"]+q["B"]for x in (-.35,.35)for y in (-.35,.35)])
bounds={}
for n in physical:
 origin,extent=actors[n].get_actor_bounds(False)
 bounds[n]=[origin.x-extent.x,origin.y-extent.y,origin.x+extent.x,origin.y+extent.y]
 assert extent.x>0 and extent.y>0,(n,extent)
gaps={k:{n:gap(a,b) for n,b in bounds.items()}for k,a in areas.items()}
m=min((v,k,n)for k,vs in gaps.items()for n,v in vs.items());assert m[0]>=15,m
assert not dirty()
report=dict(status="LIVE_STAGE2A_RAIL_EXCLUSION_PASS" if mode=="east" else "LIVE_REAR_COURT_RAIL_EXCLUSION_PASS",minimum_world_AABB_gap_m=m,actual_bounds=bounds,conservative_area_world_AABB=areas,gaps_m=gaps,route_hashes_exact=True,curve_check=curve_check,road_buffer_m=5,reserved_offline_minimums=audit.get("minimums",audit.get("summary")),no_save=True)
(D/("stage2a_live_rail_exclusion.json" if mode=="east" else "rear_court_live_rail_exclusion.json")).write_text(json.dumps(report,indent=2),encoding="utf8");print("STAGE2A LIVE RAIL EXCLUSION PASS",m)
