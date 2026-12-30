"""Verify native infrastructure presets in isolated testbed; compare legacy and landscape-only traces."""
import unreal, math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def find(*labels):
    a=[a for a in sub.get_all_level_actors() if a.get_actor_label() in labels];assert len(a)==1,(labels,len(a));return a[0]
origin=find("Forgebox_InfrastructureOrigin");foot=find("HOE Footpath","Forgebox_LandscapeOnly_Footpath");pipe=find("HOE Steam Pipe","Forgebox_SteamPipe_Flanges");bank=find("HOE River Bank","Forgebox_RiverBank_Preview")
base=origin.get_actor_location()+unreal.Vector(1000,0,0)
land=[a for a in sub.get_all_level_actors() if "Landscape" in a.get_class().get_name()]
def trace(x,y,ignore):
    h=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
    hit=h[1] if isinstance(h,tuple) else h;assert hit and hit.to_tuple()[0],(x,y);return hit.to_tuple()[5].z
def terrain(x,y):return trace(x,y,[a for a in sub.get_all_level_actors() if a not in land])
for a,name,expected in [(foot,"Forgebox_LandscapeOnly_Footpath",unreal.HOEWorldSplineFamily.FOOTPATH),(pipe,"Forgebox_SteamPipe_Flanges",unreal.HOEWorldSplineFamily.STEAM_PIPE),(bank,"Forgebox_RiverBank_Preview",unreal.HOEWorldSplineFamily.RIVER_BANK)]:
    assert a.get_editor_property("family")==expected, name
    a.set_actor_label(name);a.set_folder_path(origin.get_folder_path());a.set_editor_property("route_id",name)
def set_path(a,coords,grounded):
    v=[unreal.Vector(base.x+dx,base.y+dy,terrain(base.x+dx,base.y+dy)+z if grounded else base.z+z) for dx,dy,z in coords]
    a.set_actor_location(v[0],False,False);p=a.get_components_by_class(unreal.SplineComponent)[0];p.clear_spline_points(False)
    for i,pt in enumerate(v):
        p.add_spline_point(pt,unreal.SplineCoordinateSpace.WORLD,False)
        p.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    p.update_spline();a.rebuild_spline();return p

def count(a):return len(a.get_components_by_class(unreal.SplineMeshComponent))+sum(c.get_instance_count() for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent))
def repeated(a):
    n=count(a);a.rebuild_spline();assert count(a)==n==a.get_editor_property("generated_pieces") and n>0;return n

def ends(a):
    return [unreal.MathLibrary.transform_location(c.get_world_transform(),loc) for c in a.get_components_by_class(unreal.SplineMeshComponent) for loc in (c.get_start_position(),c.get_end_position())]
with unreal.ScopedEditorTransaction("HOE Forgebox: infrastructure test fixtures"):
    for a in (foot,pipe,bank):a.modify()
    layers=foot.get_editor_property("spline_layers");assert len(layers)==1 and layers[0].get_editor_property("snap_layer_to_terrain")
    layer=layers[0];layer.set_editor_property("landscape_only",True);layers[0]=layer;foot.set_editor_property("spline_layers",layers)
    p=set_path(foot,[(0,0,40),(1200,0,40)],True)
    # Blocking raised prop at the first interior interval's boundary. Measure by actual visibility traces.
    candidates=ends(foot);p0=min(candidates,key=lambda v:abs(v.x-(base.x+400)))
    pos=unreal.Vector(p0.x,p0.y,terrain(p0.x,p0.y)+250.)
    prop=next((x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_TerrainProp"),None)
    if prop is None:
        prop=sub.spawn_actor_from_class(unreal.StaticMeshActor,pos,unreal.Rotator());prop.set_actor_label("Forgebox_TerrainProp");prop.set_folder_path(origin.get_folder_path())
    prop.set_actor_location(pos,False,False);prop.set_actor_scale3d(unreal.Vector(1.6,1.6,1.))
    c=prop.get_components_by_class(unreal.StaticMeshComponent)[0];c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS);c.set_collision_profile_name("BlockAll")
    above=trace(pos.x,pos.y,[a for a in sub.get_all_level_actors() if a not in land and a!=prop]);ground=terrain(pos.x,pos.y);assert above-ground>200
    foot.rebuild_spline();correct=max(abs(v.z-terrain(v.x,v.y)-15.) for v in ends(foot));assert correct<3.,correct
    layers=foot.get_editor_property("spline_layers");layer=layers[0];layer.set_editor_property("landscape_only",False);layers[0]=layer;foot.set_editor_property("spline_layers",layers);assert not foot.get_editor_property("spline_layers")[0].get_editor_property("landscape_only");foot.rebuild_spline()
    legacy=max(v.z-terrain(v.x,v.y)-15. for v in ends(foot));assert legacy>200.,legacy
    layer.set_editor_property("landscape_only",True);layers[0]=layer;foot.set_editor_property("spline_layers",layers);assert foot.get_editor_property("spline_layers")[0].get_editor_property("landscape_only");foot.rebuild_spline();assert repeated(foot)>0
    assert max(abs(v.z-terrain(v.x,v.y)-15.) for v in ends(foot))<3.
    # Pipe in fixed grade, horizontal straight 12m at 2m elevation, body + boundary flanges.
    pl=pipe.get_editor_property("spline_layers");assert len(pl)==2;assert not pl[0].get_editor_property("snap_layer_to_terrain") and not pl[1].get_editor_property("snap_layer_to_terrain")
    pp=set_path(pipe,[(0,900,250),(1200,900,250)],False)
    assert repeated(pipe)==9,pipe.get_editor_property("generated_pieces")
    meshes=pipe.get_components_by_class(unreal.SplineMeshComponent);flanges=pipe.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
    assert len(meshes)==4 and len(flanges)==1 and flanges[0].get_instance_count()==5
    centers=[]
    for i in range(5):
        v=flanges[0].get_instance_transform(i,True);t=v[1] if isinstance(v,tuple) else v
        centers.append(t.translation)
    assert all(unreal.MathLibrary.vector_distance(v,pp.get_location_at_distance_along_spline(i*300.,unreal.SplineCoordinateSpace.WORLD))<.1 for i,v in enumerate(centers)),centers
    # Bank uses two separate landscape-only repeated mesh rows; no terrain carving.
    bl=bank.get_editor_property("spline_layers");assert len(bl)==2 and all(l.get_editor_property("landscape_only") for l in bl)
    bp=set_path(bank,[(0,2000,50),(1200,2000,50)],True);n=repeated(bank)
    rows=bank.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent);assert len(rows)==2 and all(c.get_instance_count()>0 for c in rows)
    assert bl[0].get_editor_property("offset").y==-200 and bl[1].get_editor_property("offset").y==200
    print("HOE INFRA EDITOR PASS", "foot_error_cm",correct,"legacy_prop_error_cm",legacy,"pipe",len(meshes),flanges[0].get_instance_count(),"bank",n)
sub.set_selected_level_actors([]);aim=base+unreal.Vector(600,1000,50);cam=aim+unreal.Vector(-900,-2200,1500)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim));assert unreal.EditorLevelLibrary.save_current_level()