"""Create independent track and actual-size capsule rulers for the measurement locomotive."""
import math,unreal
from pathlib import Path
src=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\exercise_forgebox_testbed.py").read_text(encoding="utf-8")
exec(src.split('with unreal.ScopedEditorTransaction("HOE Forgebox: validate terrain layer"):',1)[0])
loco=next((a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_04_Locomotive_Measure07"),None)
if not loco:raise RuntimeError("Measurement locomotive missing")
mesh=unreal.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_NarrowGauge")
if not mesh:raise RuntimeError("Existing rail mesh missing")
name="Forgebox_05_NarrowGauge_Measure"
x0,y0=-2177280,-902000
track=next((a for a in sub.get_all_level_actors() if a.get_actor_label()==name),None)
if track is None:
    coords=[(x0-1800,y0),(x0+1800,y0),(x0+4200,y0+1000),(x0+6000,y0+2800),(x0+7400,y0+4400)]
    # Keep authored grade, do not snap rail mesh to arbitrary terrain bumps.
    floor=max(terrain_z(x,y) for x,y in coords[:2])+22
    points=[unreal.Vector(x,y,floor+i*40) for i,(x,y) in enumerate(coords)]
    with unreal.ScopedEditorTransaction("HOE Forgebox: rail geometry measurement"):
        track=sub.spawn_actor_from_class(cls,points[0],unreal.Rotator())
        track.set_actor_label(name);track.set_folder_path("HOE_Forgebox_Testbed")
        track.set_editor_property("route_id","Forgebox_Testbed_NarrowGauge")
        track.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE)
        layer=configure_layer(unreal.HOESplineLayer(),mesh,400,unreal.Vector(1,85/72,1),False,0)
        track.set_editor_property("spline_layers",[layer])
        p=track.get_components_by_class(unreal.SplineComponent)[0]
        p.clear_spline_points(False)
        for v in points:p.add_spline_point(v,unreal.SplineCoordinateSpace.WORLD,False)
        for i in range(len(points)):p.set_spline_point_type(i,unreal.SplinePointType.CURVE,False)
        p.update_spline()
        repeat(track)
        print("HOE RAIL TEST READY",track.get_actor_label(),p.get_spline_length())
else:
    p=track.get_components_by_class(unreal.SplineComponent)[0]
# place prototype at exact rail head along straight start. Tread plane local Z 0.
d=1800
t=p.get_transform_at_distance_along_spline(d,unreal.SplineCoordinateSpace.WORLD,False)
loc=t.translation+unreal.Vector(0,0,15.5)
# Only test fixture. Correct positively oriented X track; the loco's visual front is -X.
loco.set_actor_location(loc,False,False)
loco.set_actor_rotation(t.rotation.rotator(),False)
print("HOE LOCO ON RAIL",loco.get_actor_location(),loco.get_actor_rotation())
capsule_cls=unreal.load_class(None,"/Script/Engine.TriggerCapsule")
if capsule_cls:
    for label,local in [("Forgebox_06_Capsule_Standing_70x180",unreal.Vector(128,-18,86.1+90)),
                         ("Forgebox_07_Capsule_Reference_70x180",unreal.Vector(0,180,90))]:
        a=next((a for a in sub.get_all_level_actors() if a.get_actor_label()==label),None)
        if a is None:
            wp=unreal.MathLibrary.transform_location(loco.get_actor_transform(),local)
            a=sub.spawn_actor_from_class(capsule_cls,wp,unreal.Rotator())
            a.set_actor_label(label);a.set_folder_path("HOE_Forgebox_Testbed")
            cap=a.get_components_by_class(unreal.CapsuleComponent)[0]
            cap.set_capsule_size(35,90,False)
            cap.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            a.set_actor_hidden_in_game(True)
            print("HOE CAPSULE RULER",label,cap.get_unscaled_capsule_radius(),cap.get_unscaled_capsule_half_height())
sub.set_selected_level_actors([loco])
unreal.EditorLevelLibrary.save_current_level()
print("HOE RAIL FIT SCENE SAVED")

