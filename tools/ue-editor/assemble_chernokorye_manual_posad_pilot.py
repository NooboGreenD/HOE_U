"""Hand-authored K02 benchmark on exact named rebuild candidate; not district generation."""
import unreal as u, math, json, os, sys, traceback
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U")
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
SRC=R/"tools/art/w04/house_catalog_candidate/DenseRowKit"
ARCH=SRC.parent/"DenseRowKit_ArchCandidate"
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
assert not any(a.get_actor_label().startswith("C1Pilot_") for a in sub.get_all_level_actors()),"Inspect existing pilot instead of repeating"
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841
A=math.radians(YAW);c,s=math.cos(A),math.sin(A)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):
 x,y=(v.x-O.x)/100,(v.y-O.y)/100
 return (x*c+y*s,y*c-x*s,(v.z-O.z)/100)
def rot(dx,dy,angle):
 a=math.radians(angle);return dx*math.cos(a)-dy*math.sin(a),dx*math.sin(a)+dy*math.cos(a)
original=sub.get_all_level_actors();land=[a for a in original if isinstance(a,u.LandscapeProxy)]
assert land
ign=[a for a in original if a not in land]
def trace(x,y,ignore,zhi=180,zlo=-180):
 p=at(x,y);result=u.SystemLibrary.line_trace_single(w,p+V(0,0,zhi*100),p+V(0,0,zlo*100),u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE,True)
 h=result[1] if isinstance(result,tuple) else result
 if not h:return None
 z=h.to_tuple()
 if not z[0]:return None
 return z
def terrain(x,y):
 h=trace(x,y,ign+[a for a in sub.get_all_level_actors() if a not in original])
 assert h,(x,y)
 return local(h[5])[2]
rep=json.loads((SRC/"UE_import_validation.json").read_text(encoding="utf8"))
assert rep["source_to_ue_axis"]["y"]==-1
archrep=json.loads((ARCH/"UE_import_validation.json").read_text(encoding="utf8"))
man=json.loads((SRC/"manifest.json").read_text(encoding="utf8"))
parts=rep["parts"];created=[];report={"map":w.get_path_name(),"homes":[],"samples":[],"warnings":[]}
FOLDER="C1 Rebuild/01 Manual Posad Pilot"
def spawn_mesh(label,asset,p,yaw,scale=(1.,1.,1.),profile="BlockAll",movable=False):
 mesh=u.load_asset(asset) if isinstance(asset,str) else asset
 assert mesh,asset
 a=sub.spawn_actor_from_class(u.StaticMeshActor,p,u.Rotator(yaw=yaw));assert a
 created.append(a);a.set_actor_label("C1Pilot_"+label);a.set_folder_path(FOLDER);S(a,"tags",[u.Name("C1_Rebuild_ManualPilot_20261229")])
 comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(mesh);comp.set_mobility(u.ComponentMobility.MOVABLE if movable else u.ComponentMobility.STATIC)
 comp.set_collision_profile_name(profile);a.set_actor_scale3d(V(*scale))
 return a
sys.path.insert(0,str(R/"tools/ue-editor"))
import dress_borpassazh_level as base
base.MESH_DIR="/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetPilot"
STONE=u.load_asset("/Game/HOE/World/West/Chernokorye/RebuildPilot/DenseRowKit/Materials/M_DensePilot_W04_Ashlar")
assert STONE
support=base.Mesh(29)
def box(x,y,z,wx,wy,h):
 if h>.008 and wx>.004 and wy>.004:support.box("Stone",(x*100,y*100,z*100),(wx*100,wy*100,h*100))
def platform(x,y,width,depth,top,bottom):
 assert top>bottom
 box(x,y,(top+bottom)/2,width,depth,top-bottom)
def add_ramp(xmin,xmax,y0,y1,z0l,z0r,z1l,z1r,bottom):
 # Explicit planar faces with real corner heights; top can be split into two triangles.
 pts=[(xmin,y0,z0l),(xmax,y0,z0r),(xmax,y1,z1r),(xmin,y1,z1l)]
 lo=[(x,y,bottom)for x,y,z in pts];v=[tuple(k*100 for k in q) for q in pts+lo]
 ctr=tuple(sum(p[i] for p in v)/8 for i in range(3))
 for q in ((0,1,2),(0,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):support.face("Stone",[v[i] for i in q],ctr)
def house_root_z(x,y,width,depth):
 vals=[terrain(x+dx,y+dy) for dx in (-width/2,-width/4,0,width/4,width/2) for dy in (-depth/2,0,depth/2)]
 return max(vals)+.055,min(vals)-.2,max(vals)-min(vals)
ROAD_Y=12.4;NEAR_EDGE=ROAD_Y-3.6;FAR_EDGE=ROAD_Y+3.6
# Simple manual program: exact measured source whole widths, no scaling or random arrangement.
# Near row: H07 original-scale volume at its documented frame. Neighbors face +Y of H07.
# Far row: independently placed houses, actual access/arch opposite H07.
layout=[
 ("N1","A",-16.14,7.10,-1),("N2","B",-25.19,7.10,-1),("N3","B",11.87,7.10,-1),("N4","A",20.92,7.10,-1),
 ("F1","B",2.02,18.40,1),("F2","A",-7.03,18.40,1),("F3","B",-16.08,18.40,1),("F4","A",17.46,18.40,1),("F5","B",26.51,18.40,1)]
# side -1 = near row model faces world local +Y (rotate imported -Y by 180).
fam={"A":"SM_W04_DenseResidence_A","B":"SM_W04_DenseCraftHome_B"}
def build_road():
 result=u.HOEForgeboxRoadSectionAuthoring.create_road_profile(u.HOERoadProfileKind.COBBLED_INTERCITY,at(-33,ROAD_Y,terrain(-33,ROAD_Y)))
 road=result[0] if isinstance(result,tuple) else result;assert road,result
 created.append(road);road.set_actor_label("C1Pilot_Street");road.set_folder_path(FOLDER);S(road,"tags",[u.Name("C1_Rebuild_ManualPilot_20261229")])
 S(road,"rebuild_on_construction",False)
 spline=G(road,"path_spline");spline.clear_spline_points(False)
 for x in range(-33,35,3):
  spline.add_spline_point(at(x,ROAD_Y,terrain(x,ROAD_Y)),u.SplineCoordinateSpace.WORLD,False)
  spline.set_spline_point_type(spline.get_number_of_spline_points()-1,u.SplinePointType.LINEAR,False)
 spline.update_spline()
 p=G(road,"profile")
 for k,v in (("carriageway_width_cm",480.),("left_shoulder_cm",120.),("right_shoulder_cm",120.),("max_grade_pct",18.),("natural_surface",True),("natural_max_crossfall_pct",18.),("natural_clearance_cm",.75),("sample_step_cm",60.),("left_fence",False),("right_fence",False),("road_lamps",False)):S(p,k,v)
 S(road,"profile",p);S(road,"terrain_fit",u.HOERoadTerrainFit.LANDSCAPE_CENTER_AND_SHOULDER_EDGES)
 mat=u.load_asset("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials/M_RoadNatural_Cobble");assert mat
 for name in ("carriageway_material","left_shoulder_material","right_shoulder_material"):S(road,name,mat)
 road.rebuild_road();assert G(road,"last_build_valid"),G(road,"generation_status")
 q=road.survey_road(False);assert G(q,"valid") and G(q,"missing_samples")==0,G(q,"status")
 report["road"]={"valid":True,"stations":len(list(G(q,"stations"))),"width_m":4.8,"shoulders_m":[1.2,1.2]}
 return road
def hero():
 record=json.loads((R/"HOE/Saved/Zasevye/C1Review/H07/H07-savedC.json").read_text(encoding="utf8"))
 # Retain exact original documented group transforms; whole-shell actual scale verified in live survey.
 for item in record["actors"]:
  if not item.get("mesh"):continue
  scale=item["scale"]
  if "Shell008" in item["mesh"]:scale=[1.0738821480186909]*3
  p=V(*item["world"]);spawn_mesh("H07_"+item["label"],item["mesh"],p,item["yaw"],scale,item["collision"])
 report["homes"].append({"id":"H07","side":-1,"minx":-11.74,"maxx":7.04,"height":18.07,"scale_preserved":True})
 # H07 entry adapted later only if its existing prior stairs don't connect exactly.
def house(id,key,x,front,side):
 m=man[fam[key]];width,depth=m["footprint_m"]
 y=front+side*depth/2;delta=180 if side==-1 else 0
 z,bottom,relief=house_root_z(x,y,width,depth)
 platform(x,y,width,depth,z-.015,bottom)
 for part in m["parts"]:
  r=parts[part["name"]];px,py,pz=r["relative_pivot_cm"];dx,dy=rot(px/100,py/100,delta)
  movable=r["mobility"]=="MOVABLE";adjust=90 if part["name"].endswith("DoorFront") else -90 if part["name"].endswith("DoorRear") else 0
  spawn_mesh(id+"_"+part["name"].split("_")[-1],r["asset"],at(x+dx,y+dy,z+pz/100),YAW+delta+adjust,profile=r["component_profile"],movable=movable)
 # Physical steps are part of manually fitted stone support asset, not scaled doors.
 for b in rep["threshold_simple_collision_boxes"][fam[key]]:
  cx,cy,cz=b["center_cm"];ex,ey,ez=b["extent_cm"];dx,dy=rot(cx/100,cy/100,delta)
  box(x+dx,y+dy,z+cz/100,ex*2/100,ey*2/100,ez*2/100)
 rec=parts[fam[key]+"_DoorFront"];px,py,pz=rec["relative_pivot_cm"];dx,dy=rot((px+52.5)/100,py/100,delta)
 doorx=x+dx;doorY=y+dy
 edge=NEAR_EDGE if side==-1 else FAR_EDGE
 rise=z+.20-terrain(doorx,edge);stair_run=max(0,abs(front-edge)-.15);count=max(0,math.ceil(rise/.17))
 if count:
  tread=min(.29,stair_run/count)
  if tread<.225:report["warnings"].append(f"{id}: short entrance tread {tread:.3f}; adjust after QA")
  if tread>.12:
   toward=-side # near front extends positive Y, far extends negative Y
   datum=z+.2-rise
   for i in range(count):
    top=datum+rise*(i+1)/count
    center=front+toward*(count-i-.5)*tread
    low=min(terrain(doorx,center)-.05,datum-.05)
    if top>low:box(doorx,center,(top+low)/2,1.38,tread+0.006,top-low)
 report["homes"].append({"id":id,"family":key,"side":side,"minx":x-width/2,"maxx":x+width/2,"front":front,"root":[x,y,z],"ground_relief_m":relief,"entry_rise_m":rise,"treads":count,"scale":[1,1,1],"door":[doorx,doorY,z+.2],"rotation_deg":YAW+delta})
def arch():
 x=10.;front=18.40;y=front+4.10
 # arch is through-body on far row, imported -Y front remains toward the street.
 vals=[terrain(x+dx,y+dy)for dx in(-2.05,0,2.05)for dy in(-4.1,0,4.1)]
 z=max(vals)+.04;bottom=min(vals)-.2
 platform(x,y,6.4,8.2,z,bottom)
 # Continuous ramp joining passage floor to shoulder. Preserve 3.6m clear inside.
 y0=FAR_EDGE;y1=front;xl=x-1.82;xr=x+1.82
 z0l=terrain(xl,y0)+.025;z0r=terrain(xr,y0)+.025
 add_ramp(xl,xr,y0,y1,z0l,z0r,z,z,min(z0l,z0r,z)-.25)
 for name,r in archrep["parts"].items():
  px,py,pz=r.get("relative_pivot_cm",[0,0,0]);spawn_mesh("Arch_"+name,r["asset"],at(x+px/100,y+py/100,z+pz/100),YAW,profile=r["component_profile"])
 report["arch"]={"root":[x,y,z],"minx":x-3.2,"maxx":x+3.2,"side":1,"clear_nominal_m":[3.6,4.2],"ramp_grade_pct":100*max(abs(z-z0l),abs(z-z0r))/abs(y1-y0)}
 return x,y,z
try:
 road=build_road();hero()
 for p in layout:house(*p)
 ax,ay,az=arch()
 for side in (-1,1):
  intervals=[(h["minx"],h["maxx"],h["id"])for h in report["homes"]if h["side"]==side]
  if side==1:intervals.append((report["arch"]["minx"],report["arch"]["maxx"],"Arch"))
  intervals.sort()
  gaps=[round(b[0]-a[1],5)for a,b in zip(intervals,intervals[1:])]
  assert all(k>=.009 for k in gaps),(side,gaps)
  report.setdefault("side_gaps",{})[str(side)]=gaps
 # Non-scaled hand-authored supports and steps combined with properly projected PBR UV.
 name="SM_W04_ManualPilot_Foundations"
 assert not u.EditorAssetLibrary.does_asset_exist(base.MESH_DIR+"/"+name)
 assert u.EditorAssetLibrary.make_directory(base.MESH_DIR) or u.EditorAssetLibrary.does_directory_exist(base.MESH_DIR)
 dyn,slots=base.to_dynamic(support);sm=base.write_static_mesh(name,dyn,{"Stone":STONE},slots,"complex")
 assert sm and u.EditorAssetLibrary.save_loaded_asset(sm,False)
 spawn_mesh("Foundations",sm,O,YAW)
 # Real line traces for passage with actual imported geometry; no assertion of dynamic door interaction.
 z=az
 hits=[]
 for dx in (-1.6,0,1.6):
  for hh in (.35,1.2,2.1,3.8,4.1):
   p=at(ax+dx,ay-3.95,z+hh);q=at(ax+dx,ay+3.95,z+hh)
   rr=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);hhit=rr[1]if isinstance(rr,tuple)else rr
   if hhit and hhit.to_tuple()[0]:hits.append([dx,hh])
 report["arch"]["through_rays"]=15;report["arch"]["blocked_rays"]=hits
 if hits:report["warnings"].append("Arch through rays blocked: inspect collision before acceptance.")
 for h in report["homes"]:
  if "door" not in h:continue
  x,y,z=h["door"];side=h["side"];p=at(x,y-side*.7,z+1.12);q=at(x,y+side*1.5,z+1.12)
  rr=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);hh=rr[1]if isinstance(rr,tuple)else rr
  h["door_capsule_clear"]=not(hh and hh.to_tuple()[0])
  if not h["door_capsule_clear"]:report["warnings"].append(h["id"]+" door capsule requires inspection")
 # Maintain only the explicitly named candidate map, not source map or profile.
 assert level.save_current_level()
 report["saved_layout"]=True;report["actors_created"]=len(created)
 (D/"manual_posad_pilot_result.json").write_text(json.dumps(report,indent=2),encoding="utf8")
 cam=at(29,12.4,terrain(29,12.4)+1.85);aim=at(0,12.4,terrain(0,12.4)+4.0)
 ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
 print("CHERNOKORYE MANUAL POSAD PILOT LAYOUT SAVED",len(created),len(report["warnings"]),report["road"])
except Exception:
 (D/"manual_posad_pilot_error.json").write_text(json.dumps({"trace":traceback.format_exc(),"report":report},indent=2),encoding="utf8")
 # Unsaved candidate actors only; preserve existing scene and source files.
 for a in reversed(created):
  try:sub.destroy_actor(a)
  except Exception:pass
 raise
