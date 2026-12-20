import json
from pathlib import Path
import unreal as u
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
a = next(a for a in actors if a.get_actor_label() == "EF_E01B_MountainPath_Tunnel")
c = a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)[0]
rows = []
for i in range(c.get_instance_count()):
    t = c.get_instance_transform(i, True)
    q, r, s = t.translation, t.rotation.rotator(), t.scale3d
    rows.append({"index":i,"location":[q.x,q.y,q.z],"rotation":[r.pitch,r.yaw,r.roll],"scale":[s.x,s.y,s.z]})
report = {"actor_transform": str(a.get_actor_transform()), "component_transform": str(c.get_world_transform()),
          "mesh": c.get_editor_property("static_mesh").get_path_name(), "instances": rows,
          "forward_pitch_plus48": str(u.MathLibrary.get_forward_vector(u.Rotator(pitch=48.0, yaw=0.0, roll=0.0))),
          "forward_pitch_minus48": str(u.MathLibrary.get_forward_vector(u.Rotator(pitch=-48.0, yaw=0.0, roll=0.0)))}
Path("E:/HOE_5/HOE_U/HOE/Saved/HoeMountainTunnelInstances.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps({"count":len(rows),"first":rows[:2]}))
