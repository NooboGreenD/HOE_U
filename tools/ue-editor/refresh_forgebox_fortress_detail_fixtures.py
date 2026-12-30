"""Freshly spawn the two isolated detailed fixture actors after Blueprint art updates.
This tests new generator defaults instead of editing stale re-instanced HISM assets."""
import unreal as u,re
from pathlib import Path
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
VAR=BASE+"/BP_HOE_FortressWallSpline_Detailed"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
api=u.HOEForgeboxFortressWallAuthoring;bp=u.load_asset(VAR);cls=u.load_class(None,VAR+".BP_HOE_FortressWallSpline_Detailed_C");assert bp and cls
names=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")

def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True)
expected=None
for suffix,lod in (("_Weathered","_AuthoredLOD"),("_Weathered","_LODTrial"),("_Weathered",""),("","_LODTrial"),("","")):
    path=[BASE+"/Meshes/SM_Fortress_"+n+suffix+(lod if i>=2 else "") for i,n in enumerate(names)]
    if not all(u.EditorAssetLibrary.does_asset_exist(p) for p in path):continue
    mesh=[u.load_asset(p) for p in path]
    if all(mesh) and ok(api.inspect_wall_variant(bp,*mesh,True)):expected=[m.get_name() for m in mesh];break
assert expected,"No exact active reference set; refuse to regenerate fixture"
print("HOE FORTRESS FRESH FIXTURE EXPECTED",expected)
# Read the rejected LOD copies' exact role bounds and collision/material status.
for key,oldname in zip(names[2:],("SM_HOE_Wall_Parapet610_Proto","SM_HOE_Wall_Parapet610_CurveProto")):
    lp=BASE+"/Meshes/SM_Fortress_"+key+"_Weathered_LODTrial"
    if u.EditorAssetLibrary.does_asset_exist(lp):
        lm=u.load_asset(lp);om=u.load_asset("/Game/HOE/Editor/Tools/TowerPrototype/"+oldname)
        q=lm.get_bounding_box();p=om.get_bounding_box()
        err=max(abs(x-y) for x,y in zip((q.min.x,q.min.y,q.min.z,q.max.x,q.max.y,q.max.z),(p.min.x,p.min.y,p.min.z,p.max.x,p.max.y,p.max.z)))
        print("HOE FORTRESS REJECTED LOD DIAGNOSTIC",key,"max bounds error",err,"slots",len(lm.get_editor_property("static_materials")),"proxy",lm.get_editor_property("complex_collision_mesh")==om,"body",bool(lm.get_editor_property("body_setup")))
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
def prop(a,n,v):
    for p in (n,re.sub(r"(?<!^)(?=[A-Z])","_",n).lower()):
        try:a.set_editor_property(p,v);return G(a,p)
        except Exception as e:last=e
    raise last

def spline(a):
    s=a.get_components_by_class(u.SplineComponent);assert len(s)==1;return s[0]
def active_names(a):
    result=set()
    for c in a.get_components_by_class(u.StaticMeshComponent):
        m=G(c,"static_mesh")
        if m and m.get_name().startswith("SM_Fortress_") and (not isinstance(c,u.InstancedStaticMeshComponent) or c.get_instance_count()>0):result.add(m.get_name())
    return result

def check(a,curve):
    desired={expected[1],expected[3]} if curve else {expected[0],expected[2]}
    got=active_names(a)
    family=lambda k:k.startswith("SM_Fortress_Core610") or k.startswith("SM_Fortress_Parapet610")
    wall_meshes={n for n in got if family(n)}
    assert wall_meshes==desired,(a.get_actor_label(),wall_meshes,desired)
    print("HOE FORTRESS FRESH ACTUAL ROLES",a.get_actor_label(),sorted(wall_meshes))

old=[];new=[]
try:
    for curve,label in ((False,"Fortress_Straight_Detail"),(True,"Fortress_Curve_Detail")):
        o=next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
        a=sub.spawn_actor_from_class(cls,o.get_actor_location(),o.get_actor_rotation());assert a
        new.append(a);old.append(o);a.set_actor_label(label+"_FreshCandidate");a.set_folder_path("Forgebox_FortressWallDetailTest")
        for n,value in (("WallHeightCm",2500.),("ModularTowers",True),("CurvedWallSections",curve),("ClosedLoop",False),("GateEnabled",curve)):
            assert prop(a,n,value)==value
        if curve:
            for n,value in (("GateDistanceCm",8000.),("FixedGateModule",True),("AdditionalGatePointIndices",[])):prop(a,n,value)
        s0=spline(o);points=[s0.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL) for i in range(s0.get_number_of_spline_points())]
        s=spline(a);s.set_spline_points(points,u.SplineCoordinateSpace.LOCAL,False)
        for i in range(len(points)):s.set_spline_point_type(i,u.SplinePointType.CURVE if curve else u.SplinePointType.LINEAR,False)
        s.update_spline();s.set_editor_property("spline_has_been_edited",True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
        assert ok(api.rebuild_fixture_wall(a));s=spline(a);assert s.get_number_of_spline_points()==len(points)
        check(a,curve)
    # Both new actors were generated from the current BP with no per-component override.
    for o,a in zip(old,new):
        label=o.get_actor_label();o.set_actor_label(label+"_SupersededFixture");a.set_actor_label(label)
        assert sub.destroy_actor(o)
    new=[]
except Exception:
    for a in new:
        if u.SystemLibrary.is_valid(a):sub.destroy_actor(a)
    raise
sub.set_selected_level_actors([])
p=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\validate_forgebox_fortress_detail.py");scope={"__name__":"__main__","__file__":str(p)}
exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
for curve,label in ((False,"Fortress_Straight_Detail"),(True,"Fortress_Curve_Detail")):
    check(next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label),curve)
assert level.save_current_level()
print("HOE FORTRESS FRESH FIXTURE PASS all four actual roles match active BP")