"""Adjust only the existing named rail fixture to a smooth authored grade; add test roadbed.
Never changes landscape, main map, or source art. No production ballast claim.
"""
import math,unreal
from pathlib import Path
src=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\exercise_forgebox_testbed.py").read_text(encoding="utf-8")
exec(src.split('with unreal.ScopedEditorTransaction("HOE Forgebox: validate terrain layer"):',1)[0])
aa=sub.get_all_level_actors()
track=next(a for a in aa if a.get_actor_label()=="Forgebox_05_NarrowGauge_Measure")
loco=next(a for a in aa if a.get_actor_label()=="Forgebox_04_Locomotive_Measure07")
s=track.get_components_by_class(unreal.SplineComponent)[0]
old_points=[s.get_location_at_spline_point(i,unreal.SplineCoordinateSpace.WORLD) for i in range(s.get_number_of_spline_points())]
old_layers=track.get_editor_property("spline_layers")
assert len(old_points)==5 and len(old_layers) in (1,2)
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/"
source=unreal.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_NarrowGauge")
dup_path=base+"SM_Forgebox_NarrowGauge_Measure"
dup=unreal.load_asset(dup_path) if unreal.EditorAssetLibrary.does_asset_exist(dup_path) else unreal.EditorAssetLibrary.duplicate_asset(source.get_path_name(),dup_path)
assert dup and source!=dup
for i in range(len(dup.get_editor_property("static_materials"))):
    m=source.get_material(i)
    print("HOE RAIL SOURCE SLOT",i,m.get_name() if m else "None")
    nm=m.get_name().lower() if m else ""
    mat=unreal.load_asset(base+("wood" if any(k in nm for k in ("wood","timber","sleeper")) else "Track"))
    assert mat
    dup.set_material(i,mat)
assert unreal.EditorAssetLibrary.save_loaded_asset(dup,False)
cube=unreal.load_asset("/Engine/BasicShapes/Cube")
bedmat=unreal.load_asset(base+"dark")
assert cube and bedmat
def survey():
    ln=s.get_spline_length(); result=[]
    for i in range(math.ceil(ln/100)+1):
        d=min(i*100,ln);t=s.get_transform_at_distance_along_spline(d,unreal.SplineCoordinateSpace.WORLD,False)
        for y in (-90.,0.,90.):
            p=unreal.MathLibrary.transform_location(t,unreal.Vector(0,y,-1.))
            result.append(p.z-terrain_z(p.x,p.y))
    return min(result),max(result)
with unreal.ScopedEditorTransaction("HOE Forgebox: test smooth rail grade and roadbed"):
    track.modify()
    for i,p in enumerate(old_points):
        s.set_location_at_spline_point(i,unreal.Vector(p.x,p.y,terrain_z(p.x,p.y)+32),unreal.SplineCoordinateSpace.WORLD,False)
    s.update_spline()
    lo,hi=survey()
    lift=max(0.,8.-lo)
    if lift>0.:
        for i in range(len(old_points)):
            p=s.get_location_at_spline_point(i,unreal.SplineCoordinateSpace.WORLD)
            s.set_location_at_spline_point(i,p+unreal.Vector(0,0,lift),unreal.SplineCoordinateSpace.WORLD,False)
        s.update_spline()
    lo,hi=survey()
    print("HOE RAIL GRADE REVISED",lo,hi,"length",s.get_spline_length(),"lift",lift)
    if lo<5 or hi>120:
        for i,p in enumerate(old_points):s.set_location_at_spline_point(i,p,unreal.SplineCoordinateSpace.WORLD,False)
        s.update_spline()
        raise RuntimeError("Grade outside test bed design range; original points restored")
    rail=old_layers[0];rail.set_editor_property("mesh",dup)
    thick=math.ceil(hi+12)
    bed=configure_layer(unreal.HOESplineLayer(),cube,400,unreal.Vector(1,1.8,thick/100),False,0,bedmat)
    bed.set_editor_property("offset",unreal.Vector(0,0,-thick/2-1))
    bed.set_editor_property("collision_profile","NoCollision")
    track.set_editor_property("spline_layers",[rail,bed])
    repeat(track)
    # Preserve the three local capsule positions relative to the measurement vehicle.
    rulers=[a for a in aa if a.get_actor_label().startswith(("Forgebox_06_Capsule","Forgebox_07_Capsule","Forgebox_08_Capsule"))]
    prev=loco.get_actor_transform()
    rel=[unreal.MathLibrary.inverse_transform_location(prev,a.get_actor_location()) for a in rulers]
    t=s.get_transform_at_distance_along_spline(1800,unreal.SplineCoordinateSpace.WORLD,False)
    loco.set_actor_location(unreal.MathLibrary.transform_location(t,unreal.Vector(0,0,15.5)),False,False)
    loco.set_actor_rotation(t.rotation.rotator(),False)
    for a,v in zip(rulers,rel):
        a.set_actor_location(unreal.MathLibrary.transform_location(loco.get_actor_transform(),v),False,False)
    sub.set_selected_level_actors([loco])
    unreal.EditorAssetLibrary.save_loaded_asset(dup,False)
    assert unreal.EditorLevelLibrary.save_current_level()
    print("HOE RAIL GRADE AND BED SAVED",lo,hi,thick,track.get_editor_property("generated_pieces"))
