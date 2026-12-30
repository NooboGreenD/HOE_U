"""Replace only the named test route's old scaled preview with dimension-correct authored module.
Retain existing duplicate assets. Roll back unsaved changes if four contacts fail.
"""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not authorized test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
track=next(a for a in actors if a.get_actor_label()=="Forgebox_05_NarrowGauge_Measure")
loco=next(a for a in actors if a.get_actor_label()=="Forgebox_04_Locomotive_Measure07")
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/"
mesh=unreal.load_asset(base+"TrackPreview/SM_Forgebox_TrackPreview_Full4m")
assert mesh
old=track.get_editor_property("spline_layers")
assert len(old)==2
oldmesh=old[0].get_editor_property("mesh");oldscale=old[0].get_editor_property("scale")
with unreal.ScopedEditorTransaction("HOE Forgebox: authored straight rail module"):
    track.modify()
    layers=track.get_editor_property("spline_layers")
    rail=layers[0]
    rail.set_editor_property("mesh",mesh)
    rail.set_editor_property("scale",unreal.Vector(1,1,1))
    track.set_editor_property("spline_layers",[rail,layers[1]])
    track.rebuild_spline()
    initial=track.get_editor_property("generated_pieces")
    track.rebuild_spline()
    try:
        assert initial==56==track.get_editor_property("generated_pieces")
        allpieces=track.get_components_by_class(unreal.SplineMeshComponent)
        print("HOE AUTHORED TRACK PIECES",len(allpieces),[(c.get_name(),c.get_editor_property("static_mesh").get_name()) for c in allpieces[:8]])
        pieces=[c for c in allpieces if c.get_editor_property("static_mesh").get_path_name()==mesh.get_path_name()]
        assert len(pieces)==28
        for c in pieces:
            for s in (c.get_start_scale(),c.get_end_scale()):assert abs(s.x-1)<.001 and abs(s.y-1)<.001
        for x in (-107.1,39.):
            for side in (-1,1):
                wp=unreal.MathLibrary.transform_location(loco.get_actor_transform(),unreal.Vector(x,42.5*side,0))
                hit=unreal.SystemLibrary.line_trace_single(world,wp+unreal.Vector(0,0,20),wp-unreal.Vector(0,0,20),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[a for a in actors if a!=track],unreal.DrawDebugTrace.NONE,True)
                if isinstance(hit,tuple):hit=hit[1]
                data=hit.to_tuple() if hit else None
                assert data and data[0] and abs(data[5].z-wp.z)<2,(x,side,data)
                print("HOE AUTHORED TRACK CONTACT",x,side,data[5].z-wp.z)
    except Exception:
        rail.set_editor_property("mesh",oldmesh);rail.set_editor_property("scale",oldscale)
        track.set_editor_property("spline_layers",[rail,layers[1]]);track.rebuild_spline()
        print("HOE AUTHORED TRACK ROLLBACK")
        raise
    for name in ("edge","Track","wood","iron","rim"):
        if unreal.EditorAssetLibrary.does_asset_exist(base+name):
            unreal.EditorAssetLibrary.save_asset(base+name,True)
    assert unreal.EditorLevelLibrary.save_current_level()
    print("HOE AUTHORED TRACK FIT PASS",len(pieces),initial)


