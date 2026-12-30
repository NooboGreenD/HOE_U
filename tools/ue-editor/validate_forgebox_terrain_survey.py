"""Verify landscape-only, read-only survey against actual saved fixtures; never save maps."""
import unreal, math
G=lambda a,p:a.get_editor_property(p)
V=unreal.Vector
ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name() and not level.is_in_play_in_editor()
def find(label):return next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
def snapshot(a):
    p=G(a,"path_spline")
    vec=lambda v:(v.x,v.y,v.z)
    r=a.get_actor_rotation()
    return (len(sub.get_all_level_actors()),vec(a.get_actor_location()),(r.pitch,r.yaw,r.roll),vec(a.get_actor_scale3d()),G(a,"generated_pieces"),str(G(a,"route_id")),p.get_number_of_spline_points(),tuple(vec(p.get_location_at_spline_point(i,unreal.SplineCoordinateSpace.WORLD)) for i in range(p.get_number_of_spline_points())))
def trace(w,pos,ignore):
    r=unreal.SystemLibrary.line_trace_single(w,pos+V(0,0,10000),pos-V(0,0,10000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple()[5].z if h and h.to_tuple()[0] else None
a=find("Forgebox_Integrated_BaseTrack");before=snapshot(a);s=a.survey_terrain(200.,10000.,8.,100.,0.)
assert G(s,"valid") and G(s,"landscape_hits")==0 and G(s,"missing_samples")==16, G(s,"status")
assert len(G(s,"issues"))==1 and G(G(s,"issues")[0],"issue_mask")==8
assert G(s,"max_abs_grade_percent")<.001 and G(s,"max_cut_cm")==0 and G(s,"max_fill_cm")==0
assert not G(a.survey_terrain(10.,10000.,8.,100.,0.),"valid")
assert snapshot(a)==before,(snapshot(a),before)
print("HOE SURVEY NO LANDSCAPE PASS",G(s,"status"),"no mutation",before[0])
assert level.load_level("/Game/HOE/Maps/Chernokorye_CityBuilding")
w=ue.get_editor_world();assert "Chernokorye_CityBuilding" in w.get_path_name()
a=find("Forgebox_LandscapeOnly_Footpath");prop=find("Forgebox_TerrainProp");before=snapshot(a)
actors=sub.get_all_level_actors();land=[b for b in actors if "Landscape" in b.get_class().get_name()]
ignore=[b for b in actors if b not in land];assert land
# Demand a sample at the raised prop station by 200cm spacing (~1200m path in cm).
reports=[]
for offset in (0.,300.,-300.):
    s=a.survey_terrain(200.,10000.,8.,75.,offset)
    assert G(s,"valid") and G(s,"missing_samples")==0 and G(s,"landscape_hits")>=7,G(s,"status")
    stations=G(s,"stations");errors=[];blocker=False;cuts=[];fills=[];masks=[]
    for q in stations:
        pos=G(q,"route_position");assert G(q,"has_landscape")
        ground=trace(w,pos,ignore);assert ground is not None
        errors.append(abs(ground-G(q,"landscape_z")));d=pos.z-ground
        assert abs(G(q,"clearance_cm")-d)<.2
        if abs(pos.x-prop.get_actor_location().x)<80:
            above=trace(w,pos,[b for b in ignore if b!=prop]);blocker=blocker or above-ground>200.
        cuts.append(max(0.,-d));fills.append(max(0.,d));masks.append(G(q,"issue_mask"))
    assert max(errors)<.2 and blocker,(errors,blocker)
    assert abs(G(s,"max_cut_cm")-max(cuts))<.2 and abs(G(s,"max_fill_cm")-max(fills))<.2
    if offset==300.:assert G(s,"max_fill_cm")>250 and all(m&2 for m in masks),masks
    if offset==-300.:assert G(s,"max_cut_cm")>200 and all(m&1 for m in masks),masks
    assert snapshot(a)==before,(snapshot(a),before)
    print("HOE SURVEY LANDSCAPE PASS",offset,G(s,"status"),"prop ignored true, max_z_error_cm",max(errors),"actors",before[0])
print("HOE SURVEY READ ONLY ALL PASS; no map save")