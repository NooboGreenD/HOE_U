"""Read-only checks on the measured track and locomotve in the test level."""
import unreal,math
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
loco=next(a for a in actors if a.get_actor_label()=="Forgebox_04_Locomotive_Measure07")
track=next(a for a in actors if a.get_actor_label()=="Forgebox_05_NarrowGauge_Measure")
all_pieces=track.get_components_by_class(unreal.SplineMeshComponent)
pieces=[c for c in all_pieces if "NarrowGauge" in c.get_editor_property("static_mesh").get_name()]
print("HOE RAIL PIECE COUNT",len(pieces),track.get_editor_property("generated_pieces"))
assert len(all_pieces)==track.get_editor_property("generated_pieces") and len(pieces)>2
for c in pieces:
    for s in (c.get_start_scale(),c.get_end_scale()):
        assert abs(s.x*72-85)<.05,(c.get_name(),s)
print("HOE RAIL GAUGE CENTERS CM",85.0,"INNER HEADS CM",66*85/72)
errors=[]
for i,x in enumerate((-107.1,39)):
    for side in (-1,1):
        wp=unreal.MathLibrary.transform_location(loco.get_actor_transform(),unreal.Vector(x,42.5*side,0))
        hit=unreal.SystemLibrary.line_trace_single(world,wp+unreal.Vector(0,0,20),wp-unreal.Vector(0,0,20),
            unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[a for a in actors if a!=track],unreal.DrawDebugTrace.NONE,True)
        if isinstance(hit,tuple):hit=hit[1]
        data=hit.to_tuple() if hit else None
        print("HOE RAIL WHEEL TRACE",i,side, "hit" if data and data[0] else "miss",data[5].z-wp.z if data and data[0] else None)
        if not data or not data[0] or abs(data[5].z-wp.z)>2:errors.append((i,side))
assert not errors,errors
print("HOE RAIL AUDIT PASS")


