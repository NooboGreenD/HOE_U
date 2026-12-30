"""Place five R479 wagons on the previously verified 111.9m centered-rail curve; add a hidden topology-only occupancy probe."""
import unreal, math, json
from pathlib import Path
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def find(n):return next((a for a in sub.get_all_level_actors() if a.get_actor_label()==n),None)
def cls(n):
    c=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n);assert c,n
    return c
netcls=cls("HOERailRouteNetwork");leadcls=cls("HOERailVehiclePrototype");wagoncls=cls("HOERailWagonPrototype")
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\wagon_preview_export\manifest.json").read_text(encoding="utf-8"))
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/WagonPreview/"
master=find("Forgebox_CenteredSleepers_Master");assert master and not master.get_editor_property("generate_geometry")
source=find("Forgebox_14_RailVehicle_Prototype");assert source
def spawn(c,label,loc,folder):
    a=find(label)
    if not a:
        a=sub.spawn_actor_from_class(c,loc,unreal.Rotator());a.set_actor_label(label);a.set_folder_path(folder)
    else:a.modify();a.set_actor_location(loc,False,False);a.set_actor_rotation(unreal.Rotator(),False)
    return a
def make_cursor(seg,d,fwd=True):
    c=unreal.HOERailCursor();c.set_editor_property("segment_id",seg);c.set_editor_property("distance_cm",d);c.set_editor_property("forward",fwd);return c
def copy_loco(v):
    v.set_editor_property("initial_test_throttle",0.);v.set_editor_property("visual_yaw_offset",180.)
    v.set_editor_property("drive_settings",source.get_editor_property("drive_settings"))
    for m in ("visual","wheel_front","wheel_rear","rod_left","rod_right","vein"):
        c=v.get_editor_property(m);c.set_static_mesh(source.get_editor_property(m).get_editor_property("static_mesh"))
        c.set_relative_transform(source.get_editor_property(m).get_relative_transform(),False,False)
    for p in ("front_axle_pivot","rear_axle_pivot","left_rod_pivot","right_rod_pivot","vein_pivot","wheel_radius_cm","crank_radius_cm"):
        v.set_editor_property(p,source.get_editor_property(p))
def build_train(net,seg,start,kinds,prefix,folder,hidden=False):
    tr=net.sample_cursor(make_cursor(seg,start));lead=spawn(leadcls,prefix+"_Lead",tr.translation,folder)
    lead.set_actor_rotation(tr.rotation.rotator(),False);lead.set_editor_property("route_network",net)
    lead.set_editor_property("initial_cursor",make_cursor(seg,start));copy_loco(lead)
    lead.set_editor_property("rear_coupler_offset_cm",215.9);lead.set_editor_property("coupler_pin_gap_cm",30.)
    lead.set_actor_hidden_in_game(hidden)
    if hidden:lead.set_is_temporarily_hidden_in_editor(True)
    rear=215.9;wagons=[]
    for kind in kinds:
        kit=manifest[kind];parts=kit["parts"]
        front=-parts["LinkFront"]["pivot_ue_cm"][0];aft=parts["LinkRear"]["pivot_ue_cm"][0]
        back=rear+30.+front;rear=back+aft
        pos=net.sample_cursor(make_cursor(seg,start-back)).translation
        wf=-parts["WheelFront"]["pivot_ue_cm"][0];wr=parts["WheelRear"]["pivot_ue_cm"][0]
        frontpos=net.sample_cursor(make_cursor(seg,start-back+wf)).translation
        rearpos=net.sample_cursor(make_cursor(seg,start-back-wr)).translation
        pos=frontpos+(rearpos-frontpos)*(wf/(wf+wr))
        v=spawn(wagoncls,prefix+"_"+kind,pos,folder);v.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(rearpos,frontpos),False)
        for key,prop in (("Body","visual"),("WheelFront","wheel_front"),("WheelRear","wheel_rear"),("LinkFront","link_front"),("LinkRear","link_rear"),("EntryBar1","entry_bar1"),("EntryBar2","entry_bar2")):
            if key not in parts:continue
            mesh=unreal.load_asset(base+kind+"/SM_Forgebox_Wagon_"+kind+"_"+key);assert mesh,(kind,key)
            v.get_editor_property(prop).set_static_mesh(mesh)
        for key,prop in (("WheelFront","front_axle_pivot"),("WheelRear","rear_axle_pivot"),("LinkFront","front_link_pivot"),("LinkRear","rear_link_pivot"),("EntryBar1","entry_bar1_pivot"),("EntryBar2","entry_bar2_pivot")):
            if key in parts:v.set_editor_property(prop,unreal.Vector(*parts[key]["pivot_ue_cm"]))
        for key,prop in (("EntryBar1","entry_bar1_open_degrees"),("EntryBar2","entry_bar2_open_degrees")):
            if key in parts:v.set_editor_property(prop,float(parts[key]["open_y_degrees"]))
        v.set_editor_property("wheel_radius_cm",47.9);v.set_editor_property("preview_entry_open",False);v.refresh_rig()
        assert v.validate_rig(),kind
        v.set_actor_hidden_in_game(hidden)
        if hidden:v.set_is_temporarily_hidden_in_editor(True)
        wagons.append(v)
        print("HOE CONSIST FIXTURE WAGON",kind,back,front,aft,wf,wr)
    assert start>rear+15.
    lead.set_editor_property("consist_wagons",wagons)
    print("HOE CONSIST FIXTURE EXTENT",prefix,rear+15.)
    return lead,wagons
with unreal.ScopedEditorTransaction("HOE Forgebox: authored test consist"):
    folder="HOE_Forgebox_Testbed/Consist"
    net=spawn(netcls,"Forgebox_Consist_Network",master.get_actor_location(),folder)
    result=net.bake_selected_splines([master],25.);assert (result[0] if isinstance(result,tuple) else (result is True or result=="")),result
    seg=net.get_editor_property("graph").get_editor_property("segments")[0].get_editor_property("id")
    lead,wagons=build_train(net,seg,3500.,["Ore","Water","Timber","Freight","Passenger"],"Forgebox_Consist",folder)
    # Reuse the earlier intentionally geometry-free topology graph only as a hidden logic probe.
    topo=find("Forgebox_12_Turnout_Network");assert topo
    topolead,topowagons=build_train(topo,"Forgebox_Turnout_Stem",1600.,["Ore"],"Forgebox_ConsistTopology","HOE_Forgebox_Testbed/ConsistTopology",True)
    sub.set_selected_level_actors([lead])
    assert unreal.EditorLevelLibrary.save_current_level()
    print("HOE CONSIST FIXTURE SAVED",len(wagons),len(topowagons))
aim=net.sample_cursor(make_cursor(seg,2650.)).translation
cam=aim+unreal.Vector(-650,-1350,850)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))