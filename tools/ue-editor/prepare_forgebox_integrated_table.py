"""Verify the native turnout append, reject distant fresh assemblies without actor leaks; select table anchor."""
import unreal,json
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);ue=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem);level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_IntegratedRailTest" in w.get_path_name() and not level.is_in_play_in_editor()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);actors=lambda:sub.get_all_level_actors()
find=lambda label:next(a for a in actors() if a.get_actor_label()==label)
net=find("Forgebox_Integrated_Network");anchor=find("Forgebox_Integrated_TableAnchor");bad=find("Forgebox_Integrated_InvalidAnchor")
Gdata=lambda:G(net,"graph")
def sample(p):
    v=G(p,"position");r=G(p,"rotation");return [G(p,"distance_cm"),v.x,v.y,v.z,r.pitch,r.yaw,r.roll]
def sig():
    j=G(Gdata(),"junctions")[0]
    return {"segments":[[str(G(s,"id")),str(G(s,"start_node")),str(G(s,"end_node")),[sample(p) for p in G(s,"samples")]] for s in G(Gdata(),"segments")],
        "junction":[str(G(j,"node")),str(G(j,"stem")),[str(x) for x in G(j,"branches")],str(G(j,"initial_branch")),G(j,"protection_distance_cm"),G(j,"requires_actuator")]}
def ok(r):return r[0] if isinstance(r,tuple) else (r is True or r=="")
def val(r):return r[0] if isinstance(r,tuple) else r
vis=[a for a in actors() if a.get_class().get_name()=="HOERailTurnoutVisual"]
assert len(vis)==1 and G(vis[0],"route_network")==net and len([a for a in actors() if a.get_class().get_name()=="HOERailRouteNetwork"])==1
assert len(G(Gdata(),"segments"))==4 and len(G(Gdata(),"junctions"))==1 and len(G(Gdata(),"gates"))==0 and ok(net.validate_graph())
assert len(actors())==18,len(actors())
initial=sig();base=initial["segments"][0];assert base[0]=="Forgebox_Integrated_Base" and base[1:3]==["N_0000","N_0001"]
assert str(G(vis[0],"junction_node"))==initial["junction"][0]
for table in (False,True):
    r=unreal.HOEForgeboxRailAuthoring.attach_new_rail_assembly(net,bad,table);assert not val(r),r
    assert len(actors())==18 and sig()==initial and G(vis[0],"route_network")==net
    print("HOE INTEGRATED REJECT",table,len(actors()),repr(r))
Path(r"E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_15_IntegratedBaseline_20261229.json").write_text(json.dumps(initial),encoding="utf-8")
vis[0].set_actor_label("Forgebox_Integrated_Turnout")
sub.set_selected_level_actors([net,anchor]);aim=unreal.Vector(8700,0,0);cam=aim+unreal.Vector(-1100,-1350,900)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
assert level.save_current_level()
print("HOE INTEGRATED TURNOUT PASS",len(actors()),str(G(vis[0],"junction_node")))
