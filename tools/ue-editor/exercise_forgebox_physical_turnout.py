"""Place a separate authored turnout preview fixture on the authorized test map.
Graph centerline is measured from the exact authored Blender layout; no original map or assets replaced.
"""
import math,json,unreal
from pathlib import Path
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not w or "Chernokorye_CityBuilding" not in w.get_path_name():raise RuntimeError("Not authorized test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
def find(n):return next((a for a in sub.get_all_level_actors() if a.get_actor_label()==n),None)
def cls(n):
    c=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n);assert c,n
    return c
splinecls=cls("HOEWorldSplineActor");netcls=cls("HOERailRouteNetwork");viscls=cls("HOERailTurnoutVisual");vehiclecls=cls("HOERailVehiclePrototype")
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/"
railmesh=unreal.load_asset(base+"TrackPreview/SM_Forgebox_TrackPreview_Full4m");cube=unreal.load_asset("/Engine/BasicShapes/Cube");bedmat=unreal.load_asset(base+"dark")
assert railmesh and cube and bedmat
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\turnout_preview_export\manifest.json").read_text(encoding="utf-8"))
meshpath=base+"TurnoutPreview/SM_Forgebox_TurnoutPreview_"
parts={key:unreal.load_asset(meshpath+key) for key in manifest}
assert len(parts)==6 and all(parts.values())
# Coordinates deliberately away from old 09-12 graph test, and 04/05/13/14 rail route.
x0,y0=-2155000.,-884000.
land=[a for a in actors if "Landscape" in a.get_class().get_name()]
assert land
for a in actors:
    q=a.get_actor_location()
    if x0-5000<q.x<x0+7000 and y0-1400<q.y<y0+1400 and not a.get_actor_label().startswith("Forgebox_Physical_") and a not in land:
        raise RuntimeError("Occupied fixture area: "+a.get_actor_label())
def terrain(x,y):
    hit=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[a for a in actors if a not in land],unreal.DrawDebugTrace.NONE,True)
    if isinstance(hit,tuple):hit=hit[1]
    d=hit.to_tuple() if hit else None
    assert d and d[0],("terrain trace",x,y)
    return d[5].z
# Flat fixture for measured geometry (not a landscape edit).
hs=[terrain(x0+x,y0+y) for x in range(-4000,6401,400) for y in (-1000,0,500)]
z0=math.ceil(max(hs)+20.)
thick=z0-min(hs)+20.
assert thick<1800.,("choose a flatter test site",thick)
def V(x,y=0,z=0):return unreal.Vector(x0+x,y0+y,z0+z)
folder="HOE_Forgebox_Testbed/PhysicalTurnout"
def spawn(c,label,loc):
    a=find(label)
    if not a:
        a=sub.spawn_actor_from_class(c,loc,unreal.Rotator())
        a.set_actor_label(label);a.set_folder_path(folder)
    else:a.modify();a.set_actor_location(loc,False,False);a.set_actor_rotation(unreal.Rotator(),False)
    return a
def path(label,route,points,geom):
    a=spawn(splinecls,label,points[0]);a.set_editor_property("route_id",route);a.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE)
    a.set_editor_property("rail_head_offset_cm",15.5);a.set_editor_property("generate_geometry",geom)
    p=a.get_components_by_class(unreal.SplineComponent)[0];p.clear_spline_points(False)
    for i,pt in enumerate(points):
        p.add_spline_point(pt,unreal.SplineCoordinateSpace.WORLD,False)
        p.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    p.update_spline()
    if geom:
        rail=unreal.HOESplineLayer();rail.set_editor_property("mesh",railmesh);rail.set_editor_property("spacing_cm",400.)
        bed=unreal.HOESplineLayer();bed.set_editor_property("mesh",cube);bed.set_editor_property("spacing_cm",400.)
        bed.set_editor_property("scale",unreal.Vector(1,1.8,thick/100))
        bed.set_editor_property("offset",unreal.Vector(0,0,-thick/2-1));bed.set_editor_property("material_override",bedmat)
        bed.set_editor_property("collision_profile","NoCollision")
        a.set_editor_property("spline_layers",[rail,bed])
    a.rebuild_spline()
    return a
# Layout units cm. Centerline follows R5000, from x=100 through angle .16 then tangent.
R,A,X=5000.,.16,100.
arcend=X+R*math.sin(A)
def branch_y(x):
    theta=math.asin(min(math.sin(A),(x-X)/R)) if x>X else 0.
    return -(R-R*math.cos(theta)+(x-X-R*math.sin(theta))*math.tan(theta))
exit_y=branch_y(2200.)
BX=2200+4000*math.cos(A);BY=exit_y-4000*math.sin(A)
print("HOE PHYSICAL TURNOUT SITE",x0,y0,z0,thick,exit_y,BX,BY)
with unreal.ScopedEditorTransaction("HOE Forgebox: authored physical turnout test"):
    stemid="Forgebox_Physical_Stem"; straightid="Forgebox_Physical_Straight";branchid="Forgebox_Physical_Branch"
    stem=path(stemid,stemid,[V(-4000),V(100)],False)
    straight=path(straightid,straightid,[V(100),V(2200),V(6200)],False)
    xs=[X+R*math.sin(A*i/32) for i in range(33)]+[2200.]
    branch=path(branchid,branchid,[V(x,branch_y(x)) for x in xs]+[V(BX,BY)],False)
    gstem=path("Forgebox_Physical_ApproachMesh","Forgebox_Physical_GeomStem",[V(-4000),V(0)],True)
    gstraight=path("Forgebox_Physical_ThroughMesh","Forgebox_Physical_GeomStraight",[V(2200),V(6200)],True)
    gbranch=path("Forgebox_Physical_DivergeMesh","Forgebox_Physical_GeomBranch",[V(2200,exit_y),V(BX,BY)],True)
    net=spawn(netcls,"Forgebox_Physical_Network",V(0))
    result=net.bake_selected_splines([stem,straight,branch],25.)
    assert (result[0] if isinstance(result,tuple) else (result is True or result=="")),result
    graph=net.get_editor_property("graph")
    js=graph.get_editor_property("junctions");assert len(js)==1
    j=js[0];j.set_editor_property("initial_branch",straightid)
    j.set_editor_property("requires_actuator",True);j.set_editor_property("protection_distance_cm",2200.)
    graph.set_editor_property("junctions",[j]);net.set_editor_property("graph",graph)
    node=j.get_editor_property("node")
    # Mesh origin and geometry aligned to Blender/UE measured endpoints.
    vis=spawn(viscls,"Forgebox_Physical_Turnout",V(0))
    vis.set_editor_property("route_network",net);vis.set_editor_property("junction_node",node)
    vis.set_editor_property("straight_branch",straightid);vis.set_editor_property("diverging_branch",branchid)
    vis.set_editor_property("throw_seconds",2.0);vis.set_editor_property("preview_alpha",0.)
    mapping={"Fixed":("fixed",None),"BladeStraight":("blade_straight","blade_straight_pose"),"BladeBranch":("blade_branch","blade_branch_pose"),
             "Crossing":("crossing","crossing_pose"),"Lever":("lever","lever_pose"),"Stretcher":("stretcher","stretcher_pose")}
    for k,(comp,prop) in mapping.items():
        c=vis.get_editor_property(comp);c.set_static_mesh(parts[k])
        if prop:
            p=unreal.HOERailTurnoutPartPose()
            p.set_editor_property("straight_location",unreal.Vector(*manifest[k]["start_pivot_ue_cm"]))
            p.set_editor_property("diverging_location",unreal.Vector(*manifest[k]["end_pivot_ue_cm"]))
            q=unreal.Quat(*manifest[k]["delta_quat_ue_xyzw"])
            p.set_editor_property("diverging_rotation",q.rotator())
            vis.set_editor_property(prop,p)
    vis.refresh_preview()
    # Test-only rectangular support under footprint; no landscape edit or production ballast.
    support=spawn(unreal.StaticMeshActor,"Forgebox_Physical_Foundation",V(1100,-40,-thick/2-1))
    sm=support.get_components_by_class(unreal.StaticMeshComponent)[0];sm.set_static_mesh(cube);sm.set_material(0,bedmat)
    support.set_actor_scale3d(unreal.Vector(22.0,6.1,thick/100));sm.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    # Independent rigid test locomotive, initially stationary a full 40m back from points.
    source=find("Forgebox_14_RailVehicle_Prototype");assert source
    cursor=unreal.HOERailCursor();cursor.set_editor_property("segment_id",stemid);cursor.set_editor_property("distance_cm",400.);cursor.set_editor_property("forward",True)
    t=net.sample_cursor(cursor);v=spawn(vehiclecls,"Forgebox_Physical_Vehicle",t.translation)
    v.set_actor_rotation(t.rotation.rotator(),False);v.set_editor_property("route_network",net);v.set_editor_property("initial_cursor",cursor)
    v.set_editor_property("initial_test_throttle",0.);v.set_editor_property("visual_yaw_offset",180.);v.set_editor_property("junction_clearance_cm",2400.)
    v.set_editor_property("drive_settings",source.get_editor_property("drive_settings"))
    for m in ("visual","wheel_front","wheel_rear","rod_left","rod_right","vein"):
        c=v.get_editor_property(m);c.set_static_mesh(source.get_editor_property(m).get_editor_property("static_mesh"))
        c.set_relative_transform(source.get_editor_property(m).get_relative_transform(),False,False)
    for prop in ("front_axle_pivot","rear_axle_pivot","left_rod_pivot","right_rod_pivot","vein_pivot","wheel_radius_cm","crank_radius_cm"):
        v.set_editor_property(prop,source.get_editor_property(prop))
    # Verify poses in editor without committing the graph.
    for alpha in (0.,1.,0.):
        vis.set_editor_property("preview_alpha",alpha);vis.refresh_preview()
        for k,(comp,prop) in mapping.items():
            if not prop:continue
            tr=vis.get_editor_property(comp).get_relative_transform()
            expected=unreal.Vector(*manifest[k]["end_pivot_ue_cm" if alpha else "start_pivot_ue_cm"])
            assert (tr.translation-expected).length()<.01,(k,alpha,tr.translation,expected)
            q=unreal.Quat(*manifest[k]["delta_quat_ue_xyzw"]) if alpha else unreal.Quat(0,0,0,1)
            rot=tr.rotation
            assert abs(1.-abs(rot.x*q.x+rot.y*q.y+rot.z*q.z+rot.w*q.w))<1e-4,(k,alpha,rot,q)
    sub.set_selected_level_actors([vis])
    assert unreal.EditorLevelLibrary.save_current_level()
    print("HOE PHYSICAL TURNOUT FIXTURE SAVED",node,exit_y,[a.get_editor_property("generated_pieces") for a in (gstem,gstraight,gbranch)])
camera=V(-1000,1800,1450);focus=V(850,0,50)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(camera,unreal.MathLibrary.find_look_at_rotation(camera,focus))
