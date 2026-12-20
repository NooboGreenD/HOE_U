"""Replace only high timber trestles by modular masonry viaducts.

Fixed 12 m arch/deck transforms preserve rail elevation. Independent vertical piers
reach measured ground; low timber bays and every railway path stay untouched.
"""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import build_east_fill as fill
import dress_borpassazh_level as base
import viaduct_meshes as viaduct

REQUEST = SAVED / "HoeViaductRepairRequest.json"
OUTPUT = SAVED / "HoeViaductRepair.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open Province_West before viaduct replacement")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before viaduct replacement")
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    desc_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = desc_value[1] if isinstance(desc_value, tuple) else desc_value
    prefixes = ("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_")
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
                                                 if str(d.get_editor_property("label")).startswith(prefixes)])
    current = actors.get_all_level_actors()
    if any(a.get_actor_label().startswith("EastFill_StoneViaductBatch_") for a in current):
        raise RuntimeError("Stone viaducts already exist; inspect instead of duplicating")
    networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Expected the verified 188-record network")
    batches = [a for a in current if a.get_actor_label().startswith("EastFill_TrestleBatch_")]
    if len(batches) != 47:
        raise RuntimeError("Expected the 47 measured original trestle batches")
    records = []
    for batch in batches:
        components = list(batch.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))
        if len(components) != 1:
            raise RuntimeError("Unexpected component count in " + batch.get_actor_label())
        component = components[0]
        original = [component.get_instance_transform(i, True) for i in range(component.get_instance_count())]
        records.append({"actor": batch, "component": component, "original": original,
                        "rotation": [batch.get_actor_rotation().roll, batch.get_actor_rotation().pitch,
                                     batch.get_actor_rotation().yaw],
                        "scale": xyz(batch.get_actor_scale3d()), "location": xyz(batch.get_actor_location())})
    positions = [xyz(t.translation) for row in records for t in row["original"]]
    heights = east.Heights(east.find_land())
    ground = heights.sample([(p[0], p[1]) for p in positions])
    high = 0
    low = 0
    offset = 0
    for row in records:
        row["keep"] = []
        row["stone"] = []
        count = len(row["original"])
        row_positions = positions[offset:offset + count]
        row_ground = ground[offset:offset + count]
        offset += count
        for transform, position, floor in zip(row["original"], row_positions, row_ground):
            if position[2] - floor >= 1800.0:
                row["stone"].append({"transform": transform, "position": position, "ground": floor})
                high += 1
            else:
                row["keep"].append(transform)
                low += 1
    summary = {"status": "preflight_passed_no_changes", "original_bays": len(positions),
               "high_stone_bays": high, "preserved_low_or_buried_timber_bays": low,
               "original_batch_actors": len(records), "network_records": 188,
               "arch_height_m": 5.4, "spring_below_deck_m": 7.0,
               "rule": "rail-to-ground clearance >= 18 m"}
    if not json.loads(REQUEST.read_text(encoding="utf-8")).get("allow_repair") is True:
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        return
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("Could not save the viaduct recovery point")
    touched_packages = set()
    try:
        meshes = {
            "Bay": fill.ensure_mesh("SM_Kit_StoneViaductBay", viaduct.bay()),
            "Pier": fill.ensure_mesh("SM_Kit_StoneViaductPier", viaduct.pier()),
            "Footing": fill.ensure_mesh("SM_Kit_StoneViaductFooting", viaduct.footing()),
        }
        made_batches = 0
        pier_count = 0
        footing_count = 0
        for row in records:
            if not row["stone"]:
                continue
            batch = row["actor"]
            bucket = batch.get_actor_label().rsplit("_", 1)[-1]
            grouped = {"Bay": [], "Pier": [], "Footing": []}
            piers = {}
            for item in row["stone"]:
                transform = item["transform"]
                x, y, z = item["position"]
                rot = transform.rotation.rotator()
                grouped["Bay"].append(transform)
                for sign in (-1.0, 1.0):
                    endpoint = u.MathLibrary.transform_location(transform, u.Vector(sign * 600.0, 0.0, 0.0))
                    px, py, rail_z = xyz(endpoint)
                    key = (round(px / 25.0), round(py / 25.0))
                    floor = heights.get(px, py)
                    top = rail_z + viaduct.SPRING_CM
                    pier_height = max(100.0, top - floor + 30.0)
                    if key not in piers or top > piers[key][2]:
                        piers[key] = (px, py, top, floor, pier_height, rot.yaw)
            for px, py, top, floor, pier_height, yaw in piers.values():
                grouped["Pier"].append(u.Transform(u.Vector(px, py, top), u.Rotator(roll=0, pitch=0, yaw=yaw),
                                                   u.Vector(1, 1, pier_height / viaduct.PIER_HEIGHT_CM)))
                grouped["Footing"].append(u.Transform(u.Vector(px, py, floor + 8.0),
                                                       u.Rotator(roll=0, pitch=0, yaw=yaw), u.Vector(1, 1, 1)))
            for kind, transforms in grouped.items():
                if not transforms:
                    continue
                label = "EastFill_StoneViaductBatch_%s_%s" % (kind, bucket)
                actor = fill.spawn(u.Actor, label, "Engineering/StoneViaducts", (0, 0, 0))
                before = list(actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))
                sds = u.get_engine_subsystem(u.SubobjectDataSubsystem)
                root = sds.k2_gather_subobject_data_for_instance(actor)[0]
                sds.add_new_subobject(u.AddNewSubobjectParams(
                    parent_handle=root, new_class=u.HierarchicalInstancedStaticMeshComponent, blueprint_context=None))
                added = [c for c in actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent) if c not in before]
                if len(added) != 1:
                    raise RuntimeError("Could not create stone HISM at " + label)
                component = added[0]
                component.set_editor_property("mobility", u.ComponentMobility.STATIC)
                component.set_static_mesh(meshes[kind])
                component.set_collision_profile_name("BlockAll")
                component.set_editor_property("can_ever_affect_navigation", False)
                component.set_editor_property("cast_shadow", True)
                for flag in ("affect_dynamic_indirect_lighting", "affect_distance_field_lighting", "visible_in_ray_tracing"):
                    component.set_editor_property(flag, False)
                component.add_instances(transforms, False, True)
                if component.get_instance_count() != len(transforms):
                    raise RuntimeError("Stone HISM count mismatch at " + label)
            made_batches += 1
            pier_count += len(grouped["Pier"])
            footing_count += len(grouped["Footing"])
            # World-space original transforms remain valid because original batch
            # actors were created at the identity transform. Assert this explicitly.
            if (math.dist(row["location"], [0, 0, 0]) > 0.01 or
                    any(abs(v) > 0.01 for v in row["rotation"]) or
                    any(abs(v - 1) > 0.001 for v in row["scale"])):
                raise RuntimeError("Non-identity trestle batch needs a local-transform conversion")
            component = row["component"]
            batch.modify()
            component.modify()
            component.clear_instances()
            if row["keep"]:
                component.add_instances(row["keep"], False, True)
            touched_packages.add(batch.get_package())
            if component.get_instance_count() != len(row["keep"]):
                raise RuntimeError("Timber preservation count mismatch at " + batch.get_actor_label())
        if len(networks[0].get_editor_property("lines")) != 188:
            raise RuntimeError("Rail network changed during viaduct replacement")
        if not levels.save_current_level():
            raise RuntimeError("Could not save masonry viaducts")
        if touched_packages and not u.EditorLoadingAndSavingUtils.save_packages(list(touched_packages), False):
            raise RuntimeError("Could not explicitly save changed trestle actor packages")
    except Exception as exc:
        REQUEST.write_text(json.dumps({"allow_repair": False}, indent=2), encoding="utf-8")
        OUTPUT.write_text(json.dumps({"status": "failed_rolled_back", "error": repr(exc)}, ensure_ascii=False, indent=2),
                          encoding="utf-8")
        levels.load_level(fill.MAP)
        raise
    REQUEST.write_text(json.dumps({"allow_repair": False}, indent=2), encoding="utf-8")
    report = dict(summary)
    report.update({"status": "saved_requires_rendered_playtest", "new_batch_actors": made_batches,
                   "stone_bays": high, "vertical_piers": pier_count, "ground_footings": footing_count,
                   "rail_geometry_changed": False, "network_records": 188,
                   "mesh_paths": [meshes[k].get_path_name() for k in sorted(meshes)]})
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    u.log("HOE_STONE_VIADUCTS " + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
