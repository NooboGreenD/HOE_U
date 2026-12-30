"""Validate R479 turnout and turntable template creation, exact authored rig poses and rotated graph.
The native menu may create either beforehand. Only the two own surveyed sites are modified."""
import unreal, math, json
from pathlib import Path
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
api=unreal.HOEForgeboxRailAuthoring
def actor(label):return next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
an1=actor("Forgebox_AssemblyAnchor_Turnout");an2=actor("Forgebox_AssemblyAnchor_Turntable")
def count():return len(sub.get_all_level_actors())
def value(r):return r[0] if isinstance(r,tuple) else r
def ok(r):return r[0] if isinstance(r,tuple) else (r is True or r=="")
def net_at(anchor):
    return next((a for a in sub.get_all_level_actors() if a.get_class().get_name()=="HOERailRouteNetwork" and unreal.MathLibrary.vector_distance(a.get_actor_location(),anchor.get_actor_location())<.05),None)
def get_or_create(anchor,fn,expected):
    n=count();net=net_at(anchor)
    if not net:
        net=value(fn(anchor));assert net and count()==n+expected,("create",anchor.get_actor_label(),net,count(),n)
    assert ok(net.validate_graph())
    n=count();assert not value(fn(anchor)) and count()==n,("duplicate",anchor.get_actor_label())
    assert not value(fn(net)) and count()==n,("invalid anchor",anchor.get_actor_label())
    return net
n1=get_or_create(an1,api.create_turnout_assembly,8)
n2=get_or_create(an2,api.create_turntable_assembly,12)
g1=n1.get_editor_property("graph");g2=n2.get_editor_property("graph")
assert len(g1.get_editor_property("segments"))==3 and len(g1.get_editor_property("junctions"))==1
assert len(g2.get_editor_property("segments"))==6 and len(g2.get_editor_property("gates"))==4
assert not list(g2.get_editor_property("junctions"))
assert len({str(s.get_editor_property("id")) for s in list(g1.get_editor_property("segments"))+list(g2.get_editor_property("segments"))})==9
v=next(a for a in sub.get_all_level_actors() if a.get_class().get_name()=="HOERailTurnoutVisual" and a.get_editor_property("route_network")==n1)
t=next(a for a in sub.get_all_level_actors() if a.get_class().get_name()=="HOERailTurntablePrototype" and a.get_editor_property("route_network")==n2)
assert ok(t.validate_binding())
base=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox")
m1=json.loads((base/"turnout_preview_export"/"manifest.json").read_text(encoding="utf-8"))
m2=json.loads((base/"turntable_preview_export"/"manifest.json").read_text(encoding="utf-8"))
def pose(c,loc,q):
    assert c.get_editor_property("static_mesh"),c
    tr=c.get_relative_transform()
    assert unreal.MathLibrary.vector_distance(tr.translation,unreal.Vector(*loc))<.021,(c,tr.translation,loc)
    r=tr.rotation
    assert abs(1.-abs(r.x*q[0]+r.y*q[1]+r.z*q[2]+r.w*q[3]))<.0002,(c,r,q)
mapping={"Fixed":"fixed","BladeStraight":"blade_straight","BladeBranch":"blade_branch","Crossing":"crossing","Lever":"lever","Stretcher":"stretcher"}
for a in (0.,1.,0.):
    v.set_editor_property("preview_alpha",a);v.refresh_preview()
    for key,prop in mapping.items():
        p=m1[key]
        pose(v.get_editor_property(prop),p["end_pivot_ue_cm" if a else "start_pivot_ue_cm"],p["delta_quat_ue_xyzw"] if a else [0,0,0,1])
print("HOE NATIVE TURNOUT POSE PASS",v.get_actor_label(),v.get_actor_rotation())
order=["Lock1","Lock2","Lock3","Lock4","Barrier1","Barrier2","Roller1","Roller2","Roller3","Roller4","Drive","Indicator","Selector","Flag"]
for i,frame in enumerate(("1","61","121","181","1")):
    t.set_editor_property("preview_index",i%4);t.refresh_preview()
    for key,c in [("Deck",t.get_editor_property("deck"))]+list(zip(order,t.get_editor_property("part_components"))):
        p=m2[key]["poses"][frame];pose(c,p["location"],p["rotation_xyzw"])
print("HOE NATIVE TURNTABLE POSE PASS",t.get_actor_label(),t.get_actor_rotation())
# Create native locomotives on measured approaches, not directly on the moving mechanism.
j=g1.get_editor_property("junctions")[0]
def cur(s,d,fwd):
    c=unreal.HOERailCursor();c.set_editor_property("segment_id",s);c.set_editor_property("distance_cm",d);c.set_editor_property("forward",fwd);return c
def loco(net,c):
    found=next((x for x in sub.get_all_level_actors() if x.get_class().get_name()=="HOERailVehiclePrototype" and x.get_editor_property("route_network")==net),None)
    return found or value(api.create_locomotive(net,c))
l1=loco(n1,cur(j.get_editor_property("stem"),400.,True))
l2=loco(n2,cur(t.get_editor_property("approach_segments")[2],1100.,False))
assert l1 and l2
# Greybox support is limited to this designated test site, not included in production template.
cube=unreal.load_asset("/Engine/BasicShapes/Cube");mat=unreal.load_asset("/Game/HOE/Editor/Tools/ForgeboxMeasurements/dark")
def support(anchor,label,local,scale):
    if any(x.get_actor_label()==label for x in sub.get_all_level_actors()):return
    center=unreal.MathLibrary.transform_location(anchor.get_actor_transform(),unreal.Vector(*local))
    a=sub.spawn_actor_from_class(unreal.StaticMeshActor,center,anchor.get_actor_rotation())
    a.set_actor_label(label);a.set_folder_path(anchor.get_folder_path());a.set_actor_scale3d(unreal.Vector(*scale))
    c=a.get_components_by_class(unreal.StaticMeshComponent)[0];c.set_static_mesh(cube);c.set_material(0,mat);c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
def depth(anchor):return float(next(str(x).split("_")[-1] for x in anchor.get_editor_property("tags") if str(x).startswith("ForgeboxSupportCm_")))
d1,d2=depth(an1),depth(an2)
with unreal.ScopedEditorTransaction("HOE Forgebox: native template test-only supports"):
    support(an1,"Forgebox_AssemblySupport_Turnout",(1100,-400,-d1/2-1),(103,18,d1/100))
    support(an2,"Forgebox_AssemblySupport_TablePit",(0,0,-126.5-(d2-126.5)/2-1),(10.2,10.2,(d2-126.5)/100))
    for i,(dx,dy) in enumerate(((1,0),(0,-1),(-1,0),(0,1))):
        support(an2,"Forgebox_AssemblySupport_Port"+str(i),(1500*dx,1500*dy,-d2/2-1),(20 if dx else 1.8,20 if dy else 1.8,d2/100))
sub.set_selected_level_actors([t])
assert unreal.EditorLevelLibrary.save_current_level()
aim=t.get_actor_location();cam=aim+unreal.Vector(-950,1100,920)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE NATIVE ASSEMBLIES PASS",count(),n1.get_actor_label(),n2.get_actor_label())
