"""Set absolute, route-derived pitches on mountain shells, curbs and rails."""
import json, math
from pathlib import Path
import unreal as u
SAVED = Path(__file__).resolve().parents[2] / "HOE/Saved"
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != "/Game/HOE/Maps/Province_West":
    raise RuntimeError("Open Province_West before pitch repair")
if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Stop PIE before pitch repair")
source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
routes = {r["code"]: r["engineering"]["approach"] for r in source["plans"] if r["code"] in ("EF_E01B", "EF_E02B", "EF_E03B")}
labels = [code + "_MountainPath_" + suffix for code in routes for suffix in ("Cobble", "Tunnel", "Portal", "RailLeft", "RailRight")]
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs if str(d.get_editor_property("label")) in labels])
if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("Could not save pitch-repair recovery point")

def expected(code, suffix):
    segments = routes[code]["segments"]
    rows = []
    for i, s in enumerate(segments):
        pitch = math.degrees(math.atan2(s["b"][2] - s["a"][2], s["run_cm"]))
        selected = ((suffix == "Cobble" and s["surface"] == "cobble") or
                    (suffix == "Tunnel" and s["mode"] == "tunnel") or
                    (suffix in ("RailLeft", "RailRight") and s["rail_left" if suffix == "RailLeft" else "rail_right"]
                     and s["surface"] in ("stairs", "cobble")))
        if selected:
            rows.append((s["direction_yaw"], pitch))
        if suffix == "Portal" and s["mode"] == "tunnel":
            if i == 0 or segments[i - 1]["mode"] != "tunnel":
                rows.append((s["direction_yaw"], pitch))
            if i + 1 == len(segments) or segments[i + 1]["mode"] != "tunnel":
                rows.append((s["direction_yaw"] + 180.0, -pitch))
    return rows

rows = []
for actor in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    label = actor.get_actor_label()
    if label not in labels:
        continue
    if not actor.actor_has_tag("HoeEastFill"):
        raise RuntimeError("Unowned pitch-repair actor " + label)
    code, suffix = label[:7], label.rsplit("_", 1)[-1]
    transforms = expected(code, suffix)
    components = actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
    if len(components) != 1 or components[0].get_instance_count() != len(transforms):
        raise RuntimeError("Unexpected pitch-repair counts for " + label)
    component = components[0]
    actor.modify()
    component.modify()
    changed = 0
    for index, (yaw, pitch) in enumerate(transforms):
        transform = component.get_instance_transform(index, True)
        old = transform.rotation.rotator()
        if abs(old.pitch - pitch) < 0.0001 and abs(old.yaw - yaw) < 0.0001:
            continue
        transform.rotation = u.Rotator(pitch=pitch, yaw=yaw, roll=0.0).quaternion()
        if not component.update_instance_transform(index, transform, True, True, True):
            raise RuntimeError("Could not update %s instance %d" % (label, index))
        changed += 1
    rows.append({"actor": label, "instances": len(transforms), "pitch_corrected": changed})
if not u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("Could not save corrected mountain pitches")
report = {"status": "saved_pitch_corrected", "actors": rows}
(SAVED / "HoeMountainPitchRepair.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
