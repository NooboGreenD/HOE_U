"""Reload and verify the saved masonry viaduct replacement; no scene writes."""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_fill as fill
import build_east_settlements as east


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world or world.get_path_name().split(".")[0] != fill.MAP:
    levels.load_level(fill.MAP)
expected = json.loads((SAVED / "HoeViaductRepair.json").read_text(encoding="utf-8"))
if expected.get("status") != "saved_requires_rendered_playtest":
    raise RuntimeError("Masonry replacement has not reported a successful save")
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
    if str(d.get_editor_property("label")).startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_"))
    or str(d.get_editor_property("native_class").get_name()) in ("Landscape", "LandscapeStreamingProxy", "HoeRailNetwork")])
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
land = east.find_land()
heights = east.Heights(land)
counts = {"SM_Kit_Trestle": 0, "SM_Kit_StoneViaductBay": 0, "SM_Kit_StoneViaductPier": 0, "SM_Kit_StoneViaductFooting": 0}
timber, stone, stone_transforms = [], [], []
support_positions = {"SM_Kit_StoneViaductPier": [], "SM_Kit_StoneViaductFooting": []}
batch_counts = {}
for actor in actors:
    label = actor.get_actor_label()
    if not label.startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_")):
        continue
    batch_counts[label] = batch_counts.get(label, 0) + 1
    components = list(actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))
    if len(components) != 1:
        raise RuntimeError("Unexpected viaduct component count " + label)
    component = components[0]
    mesh = component.get_editor_property("static_mesh")
    name = mesh.get_name() if mesh else "None"
    if name not in counts:
        raise RuntimeError("Unexpected viaduct mesh " + name)
    transforms = [component.get_instance_transform(i, True) for i in range(component.get_instance_count())]
    counts[name] += len(transforms)
    if name == "SM_Kit_Trestle":
        timber.extend(xyz(t.translation) for t in transforms)
    elif name == "SM_Kit_StoneViaductBay":
        stone.extend(xyz(t.translation) for t in transforms)
        stone_transforms.extend(transforms)
    elif name in support_positions:
        support_positions[name].extend(xyz(t.translation) for t in transforms)
if any(count != 1 for count in batch_counts.values()):
    raise RuntimeError("Duplicate viaduct batch labels")
(SAVED / "HoeStoneViaductInspect.json").write_text(json.dumps({"mesh_instance_counts": counts, "batch_counts": batch_counts}, indent=2), encoding="utf-8")
if counts["SM_Kit_Trestle"] != expected["preserved_low_or_buried_timber_bays"]:
    raise RuntimeError("Persisted timber count mismatch: " + repr(counts))
if counts["SM_Kit_StoneViaductBay"] != expected["stone_bays"]:
    raise RuntimeError("Persisted stone bay count mismatch")
if counts["SM_Kit_StoneViaductPier"] != expected["vertical_piers"] or counts["SM_Kit_StoneViaductFooting"] != expected["ground_footings"]:
    raise RuntimeError("Persisted pier or footing count mismatch")
networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
    raise RuntimeError("Rail network changed during viaduct replacement")
ground = heights.sample([(p[0], p[1]) for p in timber])
high_timber = [{"position": p, "clearance_m": (p[2]-z)/100} for p, z in zip(timber, ground) if p[2]-z >= 1800.0-0.1]
if high_timber:
    raise RuntimeError("High timber bays remain: " + repr(high_timber[:4]))
all_stone_ground = heights.sample([(p[0], p[1]) for p in stone])
low_stone = [{"position": p, "clearance_m": (p[2]-z)/100} for p, z in zip(stone, all_stone_ground) if p[2]-z < 1800.0-0.1]
if low_stone:
    raise RuntimeError("Low masonry bays remain where timber is required: " + repr(low_stone[:4]))
if len(timber) + len(stone) != expected["original_bays"]:
    raise RuntimeError("The preserved timber/stone deck partition is incomplete")
timber_keys = {tuple(round(v, 1) for v in p) for p in timber}
stone_keys = {tuple(round(v, 1) for v in p) for p in stone}
if len(timber_keys) != len(timber) or len(stone_keys) != len(stone) or timber_keys & stone_keys:
    raise RuntimeError("A duplicated timber or masonry deck position remains")
required_support_keys = set()
for transform in stone_transforms:
    for sign in (-1.0, 1.0):
        p = u.MathLibrary.transform_location(transform, u.Vector(sign * 600, 0, 0))
        required_support_keys.add((round(p.x / 25.0), round(p.y / 25.0)))
for name, positions in support_positions.items():
    keys = {(round(p[0] / 25.0), round(p[1] / 25.0)) for p in positions}
    if len(keys) != len(positions) or keys != required_support_keys:
        raise RuntimeError("Persisted duplicated, missing or orphaned supports: " + name)
# Prefer a close review of a complete, moderately high bay rather than an extreme outlier.
ground_stone = heights.sample([(p[0], p[1]) for p in stone[::max(1, len(stone)//400)]])
sampled_stone = stone[::max(1, len(stone)//400)]
candidates = [p for p, z in zip(sampled_stone, ground_stone) if 2200 <= p[2]-z <= 6500]
if not candidates:
    candidates = sampled_stone
at = candidates[len(candidates)//2]
report = {"status": "persisted_pass_requires_rendered_review", "mesh_instance_counts": counts,
          "batch_actors": len(batch_counts), "high_timber_remaining": 0, "network_records": 188,
          "review_target": at, "review_clearance_m": (at[2]-heights.get(at[0], at[1]))/100,
          "camera_jobs": []}
for name, offset, target_offset in (("side", (-3000, 4200, 1800), (0, 0, -700)),
                                    ("arch", (500, 2200, -300), (0, 0, -850))):
    camera = [at[i]+offset[i] for i in range(3)]
    target = [at[i]+target_offset[i] for i in range(3)]
    delta = [target[i]-camera[i] for i in range(3)]
    report["camera_jobs"].append({"name": "StoneViaduct_"+name, "location": camera, "target": target,
        "rotation": {"pitch": math.degrees(math.atan2(delta[2], math.hypot(delta[0], delta[1]))),
                     "yaw": math.degrees(math.atan2(delta[1], delta[0])), "roll": 0}})
(SAVED / "HoeStoneViaductVerify.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
u.log("HOE_STONE_VIADUCT_VERIFY " + json.dumps({k: v for k, v in report.items() if k != "camera_jobs"}, ensure_ascii=False))
