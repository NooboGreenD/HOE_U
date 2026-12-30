"""Read-only extended candidate ground around revised lower-city plan. No map save."""
import unreal as u,json,csv,math
from pathlib import Path
R=Path(r"E:/HOE_5/HOE_U");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
old=json.loads((D/"pilot_candidate_ground.json").read_text(encoding="utf8"))
v=u.Vector;o=v(-2337128.629,-856211.793,3671.268);theta=math.radians(74.61460876464841);c,s=math.cos(theta),math.sin(theta)
def world(x,y,z=0):return o+v(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-o.x)/100,(v.y-o.y)/100;return [x*c+y*s,y*c-x*s,(v.z-o.z)/100]
actors=sub.get_all_level_actors();land=[a for a in actors if isinstance(a,u.LandscapeProxy)];assert land
ignore=[a for a in actors if a not in land]
def dirty():
 q=u.EditorLoadingAndSavingUtils;return sorted(p.get_path_name()for p in list(q.get_dirty_map_packages())+list(q.get_dirty_content_packages()))
def hit(x,y,ig):
 a=world(x,y);r=u.SystemLibrary.line_trace_single(w,a+v(0,0,18000),a-v(0,0,18000),u.TraceTypeQuery.ECC_VISIBILITY,False,ig,u.DrawDebugTrace.NONE,True)
 h=r[1]if isinstance(r,tuple)else r
 if not h or not h.to_tuple()[0]:return None
 z=h.to_tuple();p=z[10]if len(z)>10 else None;own=p.get_owner()if p and hasattr(p,"get_owner")else None
 return {"z":local(z[5])[2],"actor":own.get_actor_label()if own else "?"}
before=dirty()
coords={(x,y)for x in range(-80,86,2)for y in range(-60,51,2)}
plan=list(csv.DictReader((R/"docs/w04/chernokorye-lower-posad-revised-stage2.csv").open(encoding="utf-8-sig")))
for row in plan:
 x,y=float(row["pilot_x_m"]),float(row["pilot_y_m"]);rad=max(3, max(float(row.get("actual_width_m")or 0),float(row.get("actual_depth_m")or 0))/2+2)
 for i in range(math.floor(x-rad),math.ceil(x+rad)+1):
  for j in range(math.floor(y-rad),math.ceil(y+rad)+1):coords.add((i,j))
rows=[]
for n,(x,y)in enumerate(sorted(coords)):
 gr=hit(x,y,ignore);top=hit(x,y,[]);rows.append({"x":x,"y":y,"terrain":gr,"top":top})
 if n%2000==0:print("CHERNOKORYE STAGE2 GRID",n,len(coords))
after=dirty();known={(p["x"],p["y"]):p["terrain"]["pos"][2]for p in old["grid"]if p["terrain"]}
delta=[abs(known[(p["x"],p["y"])]-p["terrain"]["z"])*100 for p in rows if (p["x"],p["y"])in known and p["terrain"]]
data={"map":w.get_path_name(),"coarse_2m_targeted_1m":rows,"actual_lots":len(plan),"missing_terrain":sum(not r["terrain"]for r in rows),"missing_top":sum(not r["top"]for r in rows),"pilot_overlap_samples":len(delta),"pilot_overlap_max_error_cm":max(delta)if delta else None,"dirty_before":before,"dirty_after":after}
(D/"lower_posad_stage2_candidate_survey.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
print("CHERNOKORYE STAGE2 SURVEY",len(rows),data["missing_terrain"],data["pilot_overlap_max_error_cm"])
