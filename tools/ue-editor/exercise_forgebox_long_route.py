"""Create a long independent Forgebox route for 250m section tests."""
import unreal
from pathlib import Path
src=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\exercise_forgebox_testbed.py").read_text(encoding="utf-8")
exec(src.split('with unreal.ScopedEditorTransaction("HOE Forgebox: validate terrain layer"):',1)[0])
name="Forgebox_03_Long_250m_Source"
if any(a.get_actor_label().startswith(name) for a in sub.get_all_level_actors()):
    raise RuntimeError("Long fixture already exists; use existing actor")
x0,y0=-2150000,-960000
coords=[(x0,y0),(x0+3000,y0+14000),(x0-3000,y0+29000),(x0+2000,y0+45000),(x0,y0+62000)]
points=[unreal.Vector(x,y,terrain_z(x,y)+20) for x,y in coords]
with unreal.ScopedEditorTransaction("HOE Forgebox: create long independent route"):
    a=sub.spawn_actor_from_class(cls,points[0],unreal.Rotator())
    a.set_actor_label(name)
    a.set_folder_path("HOE_Forgebox_Testbed")
    a.set_editor_property("route_id","Forgebox_Testbed_Long250")
    a.set_editor_property("family",unreal.HOEWorldSplineFamily.FOOTPATH)
    road=configure_layer(unreal.HOESplineLayer(),road_mesh,400,unreal.Vector(1,.5,1),True,15,mesh)
    deco=configure_layer(unreal.HOESplineLayer(),lamp_mesh,1000,unreal.Vector(1,1,1),True,0)
    deco.set_editor_property("placement",unreal.HOESplinePlacement.REPEATED_MESH)
    deco.set_editor_property("offset",unreal.Vector(0,200,0))
    a.set_editor_property("spline_layers",[road,deco])
    p=a.get_components_by_class(unreal.SplineComponent)[0]
    p.clear_spline_points(False)
    for v in points:p.add_spline_point(v,unreal.SplineCoordinateSpace.WORLD,False)
    for i in range(len(points)):p.set_spline_point_type(i,unreal.SplinePointType.CURVE,False)
    p.update_spline()
    repeat(a)
    sub.set_selected_level_actors([a])
    print("HOE FORGEBOX LONG SOURCE READY",a.get_actor_label(),p.get_spline_length())

