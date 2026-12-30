"""Separate four-port turntable test fixture on the authorized map with the actual authored rig."""
import unreal, math, json
from pathlib import Path
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
def find(n):return next((a for a in sub.get_all_level_actors() if a.get_actor_label()==n),None)
def cls(n):
    c=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n);assert c,n
    return c
splinecls=cls("HOEWorldSplineActor");netcls=cls("HOERailRouteNetwork");tablecls=cls("HOERailTurntablePrototype");vehiclecls=cls("HOERailVehiclePrototype")
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/"
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\turntable_preview_export\manifest.json").read_text(encoding="utf-8"))
meshes={key:unreal.load_asset(base+"TurntablePreview/SM_Forgebox_TurntablePreview_"+key) for key in manifest}
assert len(meshes)==16 and all(meshes.values())
rails=unreal.load_asset(base+"TrackPreview/SM_Forgebox_TrackPreview_RailPair4m")
sleepers=unreal.load_asset(base+"TrackPreview/SM_Forgebox_TrackPreview_SleeperFasteners")
cube=unreal.load_asset("/Engine/BasicShapes/Cube");bedmat=unreal.load_asset(base+"dark")
assert rails and sleepers and cube and bedmat
x0,y0=-2156000.,-867000.
land=[a for a in actors if "Landscape" in a.get_class().get_name()]
assert land
for a in actors:
    q=a.get_actor_location()
    assert a in land or a.get_actor_label().startswith("Forgebox_Table_") or not (abs(q.x-x0)<3200 and abs(q.y-y0)<3200),("Occupied area",a.get_actor_label())
def trace(x,y):
    result=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[a for a in actors if a not in land],unreal.DrawDebugTrace.NONE,True)
    h=result[1] if isinstance(result,tuple) else result
    assert h and h.to_tuple()[0],("No terrain",x,y)
    return h.to_tuple()[5].z
hs=[trace(x0+x,y0+y) for x in range(-2500,2501,500) for y in range(-2500,2501,500)]
z0=math.ceil(max(hs)+150.);thick=z0-min(hs)+20.
assert thick<1800.,("choose a flatter plot",thick)
def V(x=0,y=0,z=0):return unreal.Vector(x0+x,y0+y,z0+z)
folder="HOE_Forgebox_Testbed/Turntable"
def spawn(c,label,loc):
    a=find(label)
    if not a:
        a=sub.spawn_actor_from_class(c,loc,unreal.Rotator());a.set_actor_label(label);a.set_folder_path(folder)
    else:a.modify();a.set_actor_location(loc,False,False);a.set_actor_rotation(unreal.Rotator(),False)
    return a
def path(label,points,geom):
    a=spawn(splinecls,label,points[0]);a.set_editor_property("route_id",label);a.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE)
    a.set_editor_property("rail_head_offset_cm",15.5);a.set_editor_property("generate_geometry",geom)
    p=a.get_components_by_class(unreal.SplineComponent)[0];p.clear_spline_points(False)
    for i,pt in enumerate(points):
        p.add_spline_point(pt,unreal.SplineCoordinateSpace.WORLD,False)
        p.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    p.update_spline()
    if geom:
        rail=unreal.HOESplineLayer();rail.set_editor_property("mesh",rails);rail.set_editor_property("spacing_cm",400.)
        sl=unreal.HOESplineLayer();sl.set_editor_property("mesh",sleepers);sl.set_editor_property("spacing_cm",50.)
        sl.set_editor_property("placement",unreal.HOESplinePlacement.REPEATED_MESH);sl.set_editor_property("center_repeated_meshes",True)
        sl.set_editor_property("include_end",False);sl.set_editor_property("collision_profile","NoCollision")
        bed=unreal.HOESplineLayer();bed.set_editor_property("mesh",cube);bed.set_editor_property("spacing_cm",400.)
        bed.set_editor_property("scale",unreal.Vector(1,1.8,thick/100));bed.set_editor_property("offset",unreal.Vector(0,0,-thick/2-1))
        bed.set_editor_property("material_override",bedmat);bed.set_editor_property("collision_profile","NoCollision")
        a.set_editor_property("spline_layers",[rail,sl,bed])
    a.rebuild_spline()
    return a
dirs=[(1,0),(0,-1),(-1,0),(0,1)]
def radial(i,r):return V(dirs[i][0]*r,dirs[i][1]*r)
def qaxis(q):
    mag=math.sqrt(sum(v*v for v in q[:3]))
    assert mag>1e-5,q
    return unreal.Vector(*(v/mag for v in q[:3])),math.degrees(2*math.atan2(mag,q[3]))
order=["Lock1","Lock2","Lock3","Lock4","Barrier1","Barrier2","Roller1","Roller2","Roller3","Roller4","Drive","Indicator","Selector","Flag"]
with unreal.ScopedEditorTransaction("HOE Forgebox: authored indexed turntable test"):
    approach=[path("Forgebox_Table_Port"+str(i),[radial(i,323),radial(i,2500)],False) for i in range(4)]
    deck=[path("Forgebox_Table_Deck"+str(i),[radial(i+2,323),radial(i,323)],False) for i in range(2)]
    geom=[path("Forgebox_Table_View"+str(i),[radial(i,500),radial(i,2500)],True) for i in range(4)]
    net=spawn(netcls,"Forgebox_Table_Network",V())
    result=net.bake_selected_splines(approach+deck,25.)
    assert (result[0] if isinstance(result,tuple) else (result is True or result=="")),result
    graph=net.get_editor_property("graph")
    byid={str(s.get_editor_property("id")):s for s in graph.get_editor_property("segments")}
    apids=["Forgebox_Table_Port"+str(i) for i in range(4)]
    dsids=["Forgebox_Table_Deck"+str(i) for i in range(2)]
    nodes=[byid[id].get_editor_property("start_node") for id in apids]
    gates=[]
    for node in nodes:
        g=unreal.HOERailGate();g.set_editor_property("node",node);g.set_editor_property("protection_distance_cm",100.)
        gates.append(g)
    graph.set_editor_property("gates",gates);net.set_editor_property("graph",graph)
    result=net.validate_graph();assert (result[0] if isinstance(result,tuple) else (result is True or result=="")),result
    tab=spawn(tablecls,"Forgebox_Table_Prototype",V())
    tab.set_editor_property("route_network",net);tab.set_editor_property("port_nodes",nodes)
    tab.set_editor_property("approach_segments",apids);tab.set_editor_property("deck_segments",dsids)
    tab.set_editor_property("port_radius_cm",323.);tab.set_editor_property("usable_half_length_cm",280.)
    tab.set_editor_property("rail_head_cm",15.5);tab.set_editor_property("initial_index",0)
    tab.set_editor_property("secure_duration",1.5);tab.set_editor_property("seconds_per_quarter",4.);tab.set_editor_property("lock_duration",1.5)
    tab.get_editor_property("fixed").set_static_mesh(meshes["Fixed"])
    tab.get_editor_property("deck").set_static_mesh(meshes["Deck"])
    comps=tab.get_editor_property("part_components");assert len(comps)==14
    poses=[]
    for k,c in zip(order,comps):
        c.set_static_mesh(meshes[k]);m=manifest[k];p=unreal.HOETurntablePartPose()
        rest=unreal.Vector(*m["rest_pivot_ue_cm"]);active=rest
        axis=unreal.Vector(0,0,1);factor=0.
        if k.startswith("Lock"):
            role=unreal.HOETurntablePart.LOCK_PIN;active=unreal.Vector(*m["poses"]["12"]["location"])
        elif k.startswith("Barrier"):
            role=unreal.HOETurntablePart.BARRIER;active=unreal.Vector(*m["poses"]["7"]["location"])
        elif k.startswith("Roller"):
            role=unreal.HOETurntablePart.ROLLER;axis=unreal.Vector(*m["axis_ue"]);factor=2.45/.152
        elif k=="Drive":role=unreal.HOETurntablePart.DRIVE;factor=9.
        elif k=="Indicator":
            role=unreal.HOETurntablePart.INDICATOR;axis,ang=qaxis(m["poses"]["61"]["rotation_xyzw"]);factor=-ang/90
        elif k=="Selector":
            role=unreal.HOETurntablePart.SELECTOR;axis,factor=qaxis(m["poses"]["61"]["rotation_xyzw"])
        else:
            assert k=="Flag";role=unreal.HOETurntablePart.FLAG;axis,factor=qaxis(m["poses"]["12"]["rotation_xyzw"])
        p.set_editor_property("function",role);p.set_editor_property("rest_location",rest);p.set_editor_property("active_location",active)
        p.set_editor_property("axis",axis);p.set_editor_property("rotation_factor",factor);poses.append(p)
    tab.set_editor_property("part_poses",poses)
    result=tab.validate_binding();assert (result[0] if isinstance(result,tuple) else (result is True or result=="")),result
    # Match the original Blender indexed frames, all 16 pieces and four positions.
    for index,frame in enumerate(("1","61","121","181")):
        tab.set_editor_property("preview_index",index);tab.refresh_preview()
        for k,c in [("Deck",tab.get_editor_property("deck"))]+list(zip(order,comps)):
            tr=c.get_relative_transform();auth=manifest[k]["poses"][frame];q=auth["rotation_xyzw"];rot=tr.rotation
            assert unreal.MathLibrary.vector_distance(tr.translation,unreal.Vector(*auth["location"]))<.02,(k,index,tr.translation,auth)
            dot=abs(rot.x*q[0]+rot.y*q[1]+rot.z*q[2]+rot.w*q[3])
            assert abs(1.-dot)<.0002,(k,index,dot,rot,q)
        print("HOE TURNTABLE PREVIEW INDEX",index,"matches authored frame",frame)
    tab.set_editor_property("preview_index",0);tab.refresh_preview()
    # Test platform pad beneath the existing pit floor, never occluding the pit itself.
    pad=spawn(unreal.StaticMeshActor,"Forgebox_Table_Base",V(0,0,-126.5-(thick-126.5)/2-1))
    sm=pad.get_components_by_class(unreal.StaticMeshComponent)[0];sm.set_static_mesh(cube);sm.set_material(0,bedmat)
    pad.set_actor_scale3d(unreal.Vector(10.2,10.2,(thick-126.5)/100));sm.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    source=find("Forgebox_14_RailVehicle_Prototype");assert source
    cursor=unreal.HOERailCursor();cursor.set_editor_property("segment_id",apids[2]);cursor.set_editor_property("distance_cm",1100.)
    cursor.set_editor_property("forward",False)
    tr=net.sample_cursor(cursor);v=spawn(vehiclecls,"Forgebox_Table_Vehicle",tr.translation)
    v.set_actor_rotation(tr.rotation.rotator(),False);v.set_editor_property("route_network",net);v.set_editor_property("initial_cursor",cursor)
    v.set_editor_property("initial_test_throttle",0.);v.set_editor_property("visual_yaw_offset",180.)
    v.set_editor_property("drive_settings",source.get_editor_property("drive_settings"))
    for m in ("visual","wheel_front","wheel_rear","rod_left","rod_right","vein"):
        c=v.get_editor_property(m);c.set_static_mesh(source.get_editor_property(m).get_editor_property("static_mesh"))
        c.set_relative_transform(source.get_editor_property(m).get_relative_transform(),False,False)
    for p in ("front_axle_pivot","rear_axle_pivot","left_rod_pivot","right_rod_pivot","vein_pivot","wheel_radius_cm","crank_radius_cm"):
        v.set_editor_property(p,source.get_editor_property(p))
    sub.set_selected_level_actors([tab])
    assert unreal.EditorLevelLibrary.save_current_level()
    print("HOE TURNTABLE FIXTURE SAVED",nodes,z0,thick)
cam=V(-900,850,800);aim=V(0,0,50)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))