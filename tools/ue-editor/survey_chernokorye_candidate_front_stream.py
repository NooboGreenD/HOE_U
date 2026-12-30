"""Read-only proof of current candidate terrain ownership and actual refined creek coverage.
No terrain edits, water creation, actor placement or map save. Source estimates are not proof.
"""
import os,math,json,hashlib
from pathlib import Path
import unreal as u
assert os.environ.get("HOE_C1_CREEK_SURVEY")=="1"
MAP="/Game/HOE/Maps/Chernokorye_RebuildCandidate"
ROOT=Path(r"E:/HOE_5/HOE_U")
F=ROOT/"HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap"
RES=Path(r"D:/HOEForgeboxBuilds/W04RailSurveyStaging/W04_FrontStream_NaturalProfileReserve.json")
OUT=Path(os.environ["HOE_C1_CREEK_REPORT"])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
before=sha(F); assert before==os.environ["HOE_C1_CREEK_EXPECTED_SHA"].upper()
assert OUT.is_absolute() and OUT.drive.upper()=="D:" and not OUT.exists()
assert sha(RES)=="4B4125B62AC12FCA9F4014DD047770B3F9B6205864694E4CED7D87D22B6C2137"
r=json.loads(RES.read_text(encoding="utf-8-sig"))
assert len(r["profiles"])==1209 and r["final_new_exact_survey_required"]
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_path_name().split(".",1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();n=len(actors);assert n==int(os.environ["HOE_C1_CREEK_EXPECTED_COUNT"])
labels=sorted(a.get_actor_label() for a in actors)
land=[a for a in actors if a.get_class().get_name() in ("Landscape","LandscapeStreamingProxy")]; assert land
ignore=[a for a in actors if a not in land]
C=(-2314473.0435799686,-905127.9978263649,11962.567521171895,102.35445404052739);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector
def world(x,y,z=0): return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def ray(x,y,ig):
    p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,50000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ig,u.DrawDebugTrace.NONE,True)
    h=q[1] if isinstance(q,tuple) else q;t=h.to_tuple() if h else None
    if not t or not t[0]: return None
    a=t[9];c=t[10];return {"z":(t[5].z-C[2])/100,"label":a.get_actor_label() if a else None,"component":c.get_name() if c else None}
def vv(a):return [a.x,a.y,a.z]
L=[]
for a in land:
    o,b=a.get_actor_bounds(False,False)
    comps=a.get_components_by_class(u.LandscapeComponent);ts=set();unreadable=0
    for c in comps:
        try:
            t=c.get_editor_property("heightmap_texture")
            if t:ts.add(t.get_path_name())
            else:unreadable+=1
        except Exception:unreadable+=1
    L.append({"label":a.get_actor_label(),"actor_path":a.get_path_name(),"component_count":len(comps),"bounds_cm":[vv(o),vv(b)],"heightmap_paths":sorted(ts),"heightmap_unreadable":unreadable})
rows=[];missing=blocked=covered=0;front_missing=front_blocked=0;soil_error=[];cuts=[]
for s in r["profiles"]:
    station=s["refined_station_m"]
    points=[]
    for q in s["cross_section"]:
        x,y,z=q["position_local_m"];l=ray(x,y,ignore);top=ray(x,y,[]);occupied=bool(top and top["label"] not in [a.get_actor_label() for a in land])
        miss=l is None
        missing+=miss;blocked+=occupied;covered+=not miss
        if station<=105:front_missing+=miss;front_blocked+=occupied
        err=None if miss else l["z"]-q["actual_soil_est_m"];cut=None if miss else l["z"]-z
        if err is not None:soil_error.append(err);cuts.append(cut)
        points.append({"role":q["role"],"local_design_xyz_m":[x,y,z],"source_soil_est_m":q["actual_soil_est_m"],"actual_land":l,"actual_top":top,"occupied":occupied,"difference_from_source_est_m":err,"actual_cut_m":cut})
    rows.append({"station_m":station,"centerline_local_m":s["centerline_local_m"],"points":points})
assert sha(F)==before and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
river_labels=[x for x in labels if "river" in x.lower() or "water" in x.lower()]
report={"status":"CANDIDATE_CREEK_COVERAGE_READONLY_COMPLETE","map":MAP,"map_sha256":before,"actor_count":n,"reserve_sha256":sha(RES),"landscapes":L,"river_labels":river_labels,"real_main_river_41_present":any("West_River_41"==x for x in labels),"stations":len(rows),"physical_points":covered+missing,"covered":covered,"missing":missing,"occupied":blocked,"front_missing":front_missing,"front_occupied":front_blocked,"actual_minus_source_est_m":[min(soil_error),max(soil_error)] if soil_error else None,"actual_cuts_m":[min(cuts),max(cuts)] if cuts else None,"rows":rows,"not_build_approval":True}
OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("CANDIDATE CREEK COVERAGE READONLY",covered,missing,blocked,front_missing,front_blocked,OUT)
