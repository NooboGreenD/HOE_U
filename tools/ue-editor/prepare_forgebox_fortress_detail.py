"""Create and compare only the new fortress test map; preserve source BP and existing levels."""
import unreal as u
import math,re

BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
SOURCE="/Game/HOE/Editor/Tools/BP_HOE_FortressWallSpline"
VARIANT=BASE+"/BP_HOE_FortressWallSpline_Detailed"
V=u.Vector
xyz=lambda v:(v.x,v.y,v.z)
G=lambda a,p:a.get_editor_property(p)
S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
assert not sub.get_all_level_actors(),"Existing fixture content; refuse to duplicate."
variant=u.load_asset(VARIANT);assert variant
api=u.HOEForgeboxFortressWallAuthoring
keys=("Core610_Straight","Core610_Curve","Parapet610_StraightA","Parapet610_CurveA")
art=tuple(u.load_asset(BASE+"/Meshes/SM_Fortress_"+k) for k in keys)
assert all(art)
def ok(r):return isinstance(r,str) or r is True or (isinstance(r,tuple) and len(r)>0 and r[0] is True)
def checked(r):assert ok(r),r;return r[-1] if isinstance(r,tuple) else r
print("HOE FORTRESS REFS",checked(api.inspect_wall_variant(variant,*art,True)))
# Undo/Redo must prove the authoring references, not just the visible meshes.
checked(api.configure_wall_variant(variant,*art,True))
checked(api.inspect_wall_variant(variant,*art,False))
checked(api.configure_wall_variant(variant,*art,False))
checked(api.inspect_wall_variant(variant,*art,True))
u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO")
print("HOE FORTRESS UNDO",checked(api.inspect_wall_variant(variant,*art,False)))
u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO")
print("HOE FORTRESS REDO",checked(api.inspect_wall_variant(variant,*art,True)))
if hasattr(u,"BlueprintEditorLibrary"):u.BlueprintEditorLibrary.compile_blueprint(variant)
checked(api.inspect_wall_variant(variant,*art,True))
assert eal.save_loaded_asset(variant,False)

def prop(obj,name,val=None,write=False):
    for p in (name,re.sub(r"(?<!^)(?=[A-Z])","_",name).lower()):
        try:
            if write:S(obj,p,val);return G(obj,p)
            return G(obj,p)
        except Exception as e:last=e
    raise last
def spline(a):
    s=a.get_components_by_class(u.SplineComponent);assert len(s)==1,s;return s[0]
def spawn(cls,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(cls,p,rot);assert a
    a.set_actor_label(label);a.set_folder_path("Forgebox_FortressWallDetailTest")
    return a
cls0=u.load_class(None,SOURCE+".BP_HOE_FortressWallSpline_C")
cls1=u.load_class(None,VARIANT+".BP_HOE_FortressWallSpline_Detailed_C")
assert cls0 and cls1
settings=u.GameplayStatics.get_actor_of_class(w,u.WorldSettings)
S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))

with u.ScopedEditorTransaction("Forgebox fortress detail fixtures"):
    floor=spawn(u.StaticMeshActor,"Fortress_Test_Floor",V(10000,3000,-100));floor.set_actor_scale3d(V(330,310,1))
    c=floor.get_components_by_class(u.StaticMeshComponent)[0]
    c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
    light=spawn(u.DirectionalLight,"Fortress_Test_Light",V(0,0,3200),u.Rotator(pitch=-40,yaw=-50))
    S(light.get_components_by_class(u.DirectionalLightComponent)[0],"intensity",4.)
    # One straight legacy modular pair (no gates) and one curved pair (fixed
    # gates and adjacent span constraints). Same local path, distinct positions.
    for curve,route,gate,y in (
        (False,[(0,0,0),(6000,0,0),(12000,0,0)],False,-5500),
        (True,[(0,0,0),(8000,0,0),(16000,0,0),(20500,1500,0),(24500,4500,0)],True,3500)):
        for detail,cls,dy in ((False,cls0,0),(True,cls1,3500)):
            name=("Curve" if curve else "Straight")+("_Detail" if detail else "_Proto")
            actor=spawn(cls,"Fortress_"+name,V(0,y+dy,0))
            for n,value in (("WallHeightCm",2500.),("ModularTowers",True),("CurvedWallSections",curve),
                            ("ClosedLoop",False),("GateEnabled",gate)):
                assert prop(actor,n,value,True)==value,(name,n)
            if gate:
                for n,value in (("GateDistanceCm",8000.),("FixedGateModule",True),("AdditionalGatePointIndices",[])):
                    prop(actor,n,value,True)
            s=spline(actor);s.clear_spline_points(False)
            for i,p in enumerate(route):
                s.add_spline_point(V(*p),u.SplineCoordinateSpace.LOCAL,False)
                typ=u.SplinePointType.CURVE if curve else u.SplinePointType.LINEAR
                s.set_spline_point_type(i,typ,False)
            s.update_spline()
            try:s.set_editor_property("spline_has_been_edited",True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            except Exception:
                try:s.set_editor_property("bSplineHasBeenEdited",True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
                except Exception:pass
            s=spline(actor); print("HOE FORTRESS SPLINE BEFORE", name,s.get_number_of_spline_points())
            before=tuple(xyz(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL))
                         for i in range(s.get_number_of_spline_points()))
            assert len(before)==len(route),before
            checked(api.rebuild_fixture_wall(actor))
            s=spline(actor)
            after=tuple(xyz(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL))
                        for i in range(s.get_number_of_spline_points()))
            assert before==after,(name,before,after)
            print("HOE FORTRESS FIXTURE",name,len(after),s.get_spline_length())
sub.set_selected_level_actors([])
aim=V(6500,-2000,2200);cam=V(3500,-1200,3200)
u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
assert level.save_current_level()
print("HOE FORTRESS FIXTURE SAVED",len(sub.get_all_level_actors()))
