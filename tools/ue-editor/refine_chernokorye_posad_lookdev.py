"""Candidate-only street lookdev + fitted public walking strips. Never touches source map."""
import unreal as u, math,json,os,sys,traceback
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
old=json.loads((D/"manual_posad_pilot_result.json").read_text(encoding="utf8"));assert old["saved_layout"]
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;A=math.radians(YAW);c,s=math.cos(A),math.sin(A)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):
 x,y=(v.x-O.x)/100,(v.y-O.y)/100
 return (x*c+y*s,y*c-x*s,(v.z-O.z)/100)
actors=sub.get_all_level_actors();land=[a for a in actors if isinstance(a,u.LandscapeProxy)];assert len(land)==1
find=lambda name:next(a for a in actors if a.get_actor_label()==name)
ignore=[a for a in actors if a not in land]
def ground(x,y):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,18000),p-V(0,0,18000),u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE,True)
 h=r[1] if isinstance(r,tuple)else r;assert h and h.to_tuple()[0],(x,y);return local(h.to_tuple()[5])[2]
P="/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/"
mats={k:u.load_asset(P+"M_W04_Pilot_"+k)for k in ["RoadCobble","SidewalkPaver","FoundationStone","WarmPlaster","WeatheredOak"]}
assert all(mats.values()),mats
newpath="/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Meshes"
name="SM_W04_ManualPilot_StreetscapeV2";assert not u.EditorAssetLibrary.does_asset_exist(newpath+"/"+name)
assert u.EditorAssetLibrary.make_directory(newpath) or u.EditorAssetLibrary.does_directory_exist(newpath)
sys.path.insert(0,str(R/"tools/ue-editor"))
import dress_borpassazh_level as base
base.MESH_DIR=newpath
mesh=base.Mesh(29)
def box(mat,x,y,z,wx,wy,h):
 if h>.008 and wx>.004 and wy>.004:mesh.box(mat,(x*100,y*100,z*100),(wx*100,wy*100,h*100))
def slab(mat,x,y,width,depth,top,bottom):box(mat,x,y,(top+bottom)/2,width,depth,top-bottom)
def poly(mat,points,bottom):
 v=[tuple(k*100 for k in p)for p in points+[(x,y,bottom)for x,y,z in points]]
 cen=tuple(sum(p[i] for p in v)/8 for i in range(3))
 for q in((0,1,2),(0,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face(mat,[v[i]for i in q],cen)
# True raised sidewalks: not overlapping road shoulders at same height. Distinct pavers plus curb, opening at arch.
for side,y0,y1 in [(-1,7.10,10.00),(1,14.80,18.40)]:
 # Around arch, skip rectangular 3.64m area and preserve sloped through approach.
 stops=[-33.+i for i in range(67)]
 if side==1:stops=sorted(set(stops+[8.12,11.88]))
 for x0,x1 in zip(stops,stops[1:]):
  if side==1 and x0>=8.119 and x1<=11.881:continue
  # Each adjacent cell uses exactly the same surveyed corner heights.
  cuts=[y0,(2*y0+y1)/3,(y0+2*y1)/3,y1]
  for a,b in zip(cuts,cuts[1:]):
   p=[(x0,a,ground(x0,a)+.12),(x1,a,ground(x1,a)+.12),(x1,b,ground(x1,b)+.12),(x0,b,ground(x0,b)+.12)]
   # top only; no internal vertical faces, sections share boundaries.
   for tri in ((0,1,2),(0,2,3)):
    v=[tuple(k*100 for k in p[i])for i in tri];mesh.face("Paver",v,(sum(q[0]for q in v)/3,sum(q[1]for q in v)/3,min(q[2]for q in v)-100))
  # curb along carriageway side, 18cm thick and top 14–16cm from ground.
  edge=10. if side==-1 else 14.8;f=edge-.18 if side==-1 else edge+.18
  p=[(x0,edge,ground(x0,edge)+.155),(x1,edge,ground(x1,edge)+.155),(x1,f,ground(x1,f)+.155),(x0,f,ground(x0,f)+.155)]
  poly("Stone",p,min(q[2]for q in p)-.25)
rep=json.loads((R/"tools/art/w04/house_catalog_candidate/DenseRowKit/UE_import_validation.json").read_text(encoding="utf8"))
manifest=json.loads((R/"tools/art/w04/house_catalog_candidate/DenseRowKit/manifest.json").read_text(encoding="utf8"))
fam={"A":"SM_W04_DenseResidence_A","B":"SM_W04_DenseCraftHome_B"}
steps=[];warnings=[];tread_samples=[]
# Rebuild the support mesh only; houses remain exactly where first manual montage saved them.
for h in old["homes"]:
 if h["id"]=="H07":continue
 x,y,z=h["root"];side=h["side"];m=manifest[fam[h["family"]]];wid,dep=m["footprint_m"]
 bottom=min(ground(x+dx,y+dy)for dx in(-wid/2,0,wid/2) for dy in(-dep/2,0,dep/2))-.2
 slab("Stone",x,y,wid,dep,z-.015,bottom)
 for b in rep["threshold_simple_collision_boxes"][fam[h["family"]]]:
  cx,cy,cz=b["center_cm"];ex,ey,ez=b["extent_cm"];sign=-1 if side==-1 else 1
  box("Stone",x+sign*cx/100,y+sign*cy/100,z+cz/100,ex*2/100,ey*2/100,ez*2/100)
 dx,dy,top=h["door"];front=h["front"]
 if side==-1:
  # Seven/eight shallow original treads were only 19–22cm. Turn them parallel to the façade,
  # leave main sidewalk unobstructed. Small top landing from the doorway into the stair.
  sy=front+.68;start=dx+.74;target=.28
  n=8
  for _ in range(4):
   end=start+n*target;low=ground(end,sy)+.12;n=max(1,math.ceil((top-low)/.17))
  end=start+n*target;low=ground(end,sy)+.12;rise=top-low
  if n>14 or rise<=0:warnings.append(h["id"]+" slope impossible; inspect");continue
  landing_bottom=min(ground(dx,sy)-.1,low-.12);slab("Stone",dx,sy,1.48,1.28,top,landing_bottom)
  for i in range(n):
   ztop=top-rise*(i+1)/n;cx=start+(i+.5)*target;zb=min(ground(cx,sy)-.1,low-.12)
   if ztop>zb:slab("Stone",cx,sy,target+.004,1.24,ztop,zb);tread_samples.append((h["id"],cx,sy,ztop))
  steps.append({"id":h["id"],"type":"parallel","tread_cm":target*100,"rise_cm":rise/n*100,"count":n,"landing":[dx,sy,top],"clear_public_width_m":10.-(sy+.62)})
 else:
  edge=16.;start=front;target=.28;low=ground(dx,edge)+.12;rise=top-low;n=max(1,math.ceil(rise/.17));run=n*target
  if run>abs(front-edge)-.02:warnings.append(h["id"]+" stairs meet public way; actual run "+str(run))
  for i in range(n):
   ztop=top-rise*(i+1)/n;cy=start-(i+.5)*target;zb=min(ground(dx,cy)-.1,low-.12)
   if ztop>zb:slab("Stone",dx,cy,1.38,target+.004,ztop,zb);tread_samples.append((h["id"],dx,cy,ztop))
  steps.append({"id":h["id"],"type":"straight","tread_cm":target*100,"rise_cm":rise/n*100,"count":n})
ax,ay,az=old["arch"]["root"];front=ay-4.1
bottom=min(ground(ax+dx,ay+dy)for dx in(-3.2,0,3.2)for dy in(-4.1,0,4.1))-.2
slab("Stone",ax,ay,6.4,8.2,az,bottom)
# Ramp starts at carriageway edge, through sidewalk break; no curb across arch.
xl=ax-1.82;xr=ax+1.82;y0=14.8
zl=ground(xl,y0)+.025;zr=ground(xr,y0)+.025
poly("Paver",[(xl,y0,zl),(xr,y0,zr),(xr,front,az),(xl,front,az)],min(zl,zr,az)-.25)
ramp_pct=100*max(abs(az-zl),abs(az-zr))/(front-y0)
dyn,slots=base.to_dynamic(mesh);newmesh=base.write_static_mesh(name,dyn,{"Stone":mats["FoundationStone"],"Paver":mats["SidewalkPaver"]},slots,"complex")
assert newmesh and u.EditorAssetLibrary.save_loaded_asset(newmesh,False)
foundation=find("C1Pilot_Foundations");fc=foundation.get_component_by_class(u.StaticMeshComponent);fc.set_static_mesh(newmesh);fc.set_collision_profile_name("BlockAll")
# Verify physical treads against the new actual collision mesh, not just analytical dimensions.
tread_hits=[];tread_bad=[]
for id,x,y,z in tread_samples:
 rr=u.SystemLibrary.line_trace_single(w,at(x,y,z+.30),at(x,y,z-.30),u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
 h=rr[1]if isinstance(rr,tuple)else rr
 if not h or not h.to_tuple()[0]:tread_bad.append([id,x,y,z,"missing"]);continue
 hit=h.to_tuple();p=local(hit[5]);error=abs((p[2]-z)*100)
 if error>.25:tread_bad.append([id,x,y,z,error])
 else:tread_hits.append(error)
if tread_bad:warnings.append("Physical tread discrepancies "+str(tread_bad[:8]))

# Distinct paved road shader on existing verified native actor; no mesh/source asset edit.
road=find("C1Pilot_Street")
for prop in ("carriageway_material","left_shoulder_material","right_shoulder_material"):S(road,prop,mats["RoadCobble"])
road.rebuild_road();assert G(road,"last_build_valid")
# House material instance override on candidate actor components only, preserve H07 hero original materials.
changed=0
for a in actors:
 label=a.get_actor_label()
 if not (label.startswith(("C1Pilot_N","C1Pilot_F","C1Pilot_Arch")) or (label.startswith("C1Pilot_H07_") and ("Burgess_008" in label or "Trim008" in label))):continue
 if label.startswith("C1Pilot_Foundations"):continue
 comp=a.get_component_by_class(u.StaticMeshComponent)
 if not comp:continue
 sm=comp.static_mesh
 for i,slot in enumerate(G(sm,"static_materials")):
  k=str(G(slot,"material_slot_name"))
  if "Lime" in k:comp.set_material(i,mats["WarmPlaster"]);changed+=1
  elif "OakDark" in k or k=="Beam":comp.set_material(i,mats["WeatheredOak"]);changed+=1
# Replace checkerboard only on candidate landscape, no heights/weight changes and no old material writes.
landmat=u.load_asset("/Game/HOE/Art/Environment/West/Materials/M_West_Landscape");assert landmat
S(land[0],"landscape_material",landmat)
# Correct template sky dome origin: source template was tens of km away from W04.
sun=find("DirectionalLight");sun.set_actor_location(O,False,True);sun.set_actor_rotation(u.Rotator(pitch=-42,yaw=YAW+35),False)
lc=sun.get_component_by_class(u.DirectionalLightComponent);S(lc,"intensity",5.5)
try:lc.set_light_color(u.LinearColor(1.0,.95,.88,1.0))
except Exception:pass
sky=find("SkyLight");sky.set_actor_location(O,False,True);sk=sky.get_component_by_class(u.SkyLightComponent);sk.set_mobility(u.ComponentMobility.MOVABLE);S(sk,"real_time_capture",True);S(sk,"intensity",1.65)
dome=find("SM_SkySphere");dome.set_actor_location(O,False,True);dc=dome.get_component_by_class(u.StaticMeshComponent);bounds=dc.static_mesh.get_bounding_box();radius=max(abs(bounds.min.x),abs(bounds.max.x),1.0)
dome.set_actor_scale3d(V(max(1.,5000000./radius),max(1.,5000000./radius),max(1.,5000000./radius)))
# Actual candidate sky atmosphere and fog stay the same actors; align around W04, gentle fog.
atm=find("SkyAtmosphere");atm.set_actor_location(O,False,True)
try:
 fog=find("ExponentialHeightFog");fog.set_actor_location(O,False,True);S(fog.get_component_by_class(u.ExponentialHeightFogComponent),"fog_density",.008)
except Exception as exc:warnings.append("Fog property "+str(exc))
pp=sub.spawn_actor_from_class(u.PostProcessVolume,O,u.Rotator());pp.set_actor_label("C1Pilot_LookdevExposure");pp.set_folder_path("C1 Rebuild/01 Manual Posad Pilot")
S(pp,"unbound",True);settings=G(pp,"settings")
try:S(settings,"override_auto_exposure_bias",True);S(settings,"auto_exposure_bias",.65);S(pp,"settings",settings)
except Exception as exc:warnings.append("Exposure "+str(exc))
# Recreate actual H07 recorded fill lights in the candidate only; without these the copied windows were black.
hero_lights=json.loads((R/"HOE/Saved/Zasevye/C1Review/H07/H07-savedC.json").read_text(encoding="utf8"))["actors"]
for item in hero_lights:
 if "power" not in item or "radius" not in item:continue
 a=sub.spawn_actor_from_class(u.PointLight,V(*item["world"]),u.Rotator());a.set_actor_label("C1Pilot_H07_Original_"+item["label"]);a.set_folder_path("C1 Rebuild/01 Manual Posad Pilot")
 lc=a.get_component_by_class(u.PointLightComponent);S(lc,"intensity",float(item["power"]));S(lc,"attenuation_radius",float(item["radius"]));lc.set_light_color(u.LinearColor(1.0,.73,.43,1.0))

# Recheck same doorway traces, arch, and street center after changes, retain warning details.
checks=[]
for h in old["homes"]:
 if "door" not in h:continue
 x,y,z=h["door"];side=h["side"];p=at(x,y-side*.7,z+1.12);q=at(x,y+side*1.5,z+1.12)
 rr=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);hh=rr[1]if isinstance(rr,tuple)else rr
 checks.append({"id":h["id"],"clear":not(hh and hh.to_tuple()[0])})
assert all(q["clear"]for q in checks),checks
blocked=[]
for dx in (-1.6,0,1.6):
 for hh in(.35,1.2,2.1,3.8,4.1):
  rr=u.SystemLibrary.line_trace_single(w,at(ax+dx,ay-3.95,az+hh),at(ax+dx,ay+3.95,az+hh),u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);hi=rr[1]if isinstance(rr,tuple)else rr
  if hi and hi.to_tuple()[0]:blocked.append([dx,hh])
assert not blocked,blocked
assert level.save_current_level()
(D/"manual_posad_lookdev_result.json").write_text(json.dumps({"saved":True,"steps":steps,"ramp_grade_pct":ramp_pct,"door_checks":checks,"arch_through_blocked":blocked,"material_overrides":changed,"tread_ray_hits":len(tread_hits),"tread_ray_failures":tread_bad,"warnings":warnings,"landscape_material":landmat.get_path_name()},indent=2),encoding="utf8")
print("CHERNOKORYE STREET LOOKDEV V2 SAVED",len(steps),ramp_pct,changed,warnings)
