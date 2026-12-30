"""Read-only reload of the independent saved cinematic fortress showcase."""
import unreal as u
TEST="/Game/HOE/Maps/Forgebox_FortressArtShowcase"
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();find=lambda n:next(a for a in actors if a.get_actor_label()==n)
wall=find("Showcase_Fortress_Detailed")
assert wall.get_class().get_path_name().endswith("BP_HOE_FortressWallSpline_Detailed_C")
s=wall.get_components_by_class(u.SplineComponent)[0];expected=(V(0,0,0),V(8000,0,0),V(16000,0,0),V(20500,1500,0))
assert s.get_number_of_spline_points()==len(expected)
for i,p in enumerate(expected):assert (s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)-p).length()<.02
roles={}
for c in wall.get_components_by_class(u.StaticMeshComponent):
    m=G(c,"static_mesh")
    if not m:continue
    n=m.get_name();cnt=c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 1
    if cnt:roles[n]=roles.get(n,0)+cnt
for n in ("SM_Fortress_Core610_Curve_Weathered","SM_Fortress_Parapet610_CurveA_Weathered_AuthoredLOD","SM_Fortress_Tower_ShellSector30_Detailed","SM_Fortress_Tower_DoorSector30_Detailed","SM_Fortress_Tower_ObservationRoof_Detailed","SM_Fortress_GatehouseFinalLanding_Detailed_Compat"):
    assert roles.get(n,0)>0,(n,roles)
assert roles["SM_Fortress_GatehouseFinalLanding_Detailed_Compat"]==1
sun=find("Showcase_WarmSun").get_components_by_class(u.DirectionalLightComponent)[0]
sky=find("Showcase_SkyAmbient").get_components_by_class(u.SkyLightComponent)[0]
assert G(sun,"cast_shadows") and G(sun,"intensity")>0 and G(sky,"intensity")>0
assert find("Showcase_SkyAtmosphere") and find("Showcase_AerialPerspective")
print("HOE FORTRESS SHOWCASE RELOAD LIGHT",G(sun,"intensity"),G(sky,"intensity"),"shadow",G(sun,"cast_shadows"))
ground=find("Showcase_Ground").get_components_by_class(u.StaticMeshComponent)[0]
assert ground.get_material(0).get_name() in ("M_Ashwood_Ground","MI_West_MeadowGrass")
for n in ("Showcase_HumanScale_Deck","Showcase_HumanScale_Gate"):
    a=find(n);c=a.get_components_by_class(u.SkeletalMeshComponent)[0]
    assert c.get_skeletal_mesh_asset().get_name()=="SKM_Manny_Simple"
    center,extent,radius=u.SystemLibrary.get_component_bounds(c);assert 150.<2*extent.z<230.
    print("HOE FORTRESS SHOWCASE RELOAD HUMAN",n,2*extent.z)
# Actual deck is still reachable at the saved scale reference; no visual-only fake.
p=find("Showcase_HumanScale_Deck").get_actor_location();ignore=[a for a in actors if a!=wall]
r=u.SystemLibrary.line_trace_single(w,p+V(0,0,70),p-V(0,0,100),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple();assert t[0] and abs(t[5].z-p.z)<5.,t
print("HOE FORTRESS SHOWCASE RELOAD PASS",len(actors),"route cm",s.get_spline_length(),"actual roles",roles,"real deck support",t[5])