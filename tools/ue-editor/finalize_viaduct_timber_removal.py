"""Make a complete one-deck timber/masonry partition using each bay's own ground."""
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
import viaduct_meshes as viaduct

REQUEST = SAVED / "HoeViaductTimberRemovalRequest.json"
OUTPUT = SAVED / "HoeViaductTimberRemoval.json"
NAMES = ("SM_Kit_Trestle", "SM_Kit_StoneViaductBay", "SM_Kit_StoneViaductPier", "SM_Kit_StoneViaductFooting")


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def component(actor):
    rows = list(actor.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent))
    if len(rows) != 1:
        raise RuntimeError("Unexpected viaduct HISM count " + actor.get_actor_label())
    return rows[0]


def transforms(actor):
    comp = component(actor)
    return [comp.get_instance_transform(i, True) for i in range(comp.get_instance_count())]


def identity(actor):
    rotation = actor.get_actor_rotation()
    return (math.dist(xyz(actor.get_actor_location()), [0, 0, 0]) <= 0.01
            and all(abs(v) <= 0.01 for v in (rotation.roll, rotation.pitch, rotation.yaw))
            and all(abs(v - 1) <= 0.001 for v in xyz(actor.get_actor_scale3d())))


def position_key(transform):
    return tuple(round(v, 1) for v in xyz(transform.translation))


def add_batch(label, mesh_name, rows):
    if not rows:
        return
    actor = fill.spawn(u.Actor, label, "Engineering/StoneViaducts", (0, 0, 0))
    sds = u.get_engine_subsystem(u.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(actor)[0]
    sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root,
        new_class=u.HierarchicalInstancedStaticMeshComponent, blueprint_context=None))
    comp = component(actor)
    comp.set_editor_property("mobility", u.ComponentMobility.STATIC)
    comp.set_static_mesh(fill.asset(fill.MESH_DIR + "/" + mesh_name))
    comp.set_collision_profile_name("BlockAll")
    comp.set_editor_property("can_ever_affect_navigation", False)
    comp.set_editor_property("cast_shadow", True)
    for flag in ("affect_dynamic_indirect_lighting", "affect_distance_field_lighting", "visible_in_ray_tracing"):
        comp.set_editor_property(flag, False)
    comp.add_instances(rows, False, True)
    if comp.get_instance_count() != len(rows):
        raise RuntimeError("Could not add corrected masonry HISM " + label)


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open Province_West before viaduct correction")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before viaduct correction")
    expected = json.loads((SAVED / "HoeViaductRepair.json").read_text(encoding="utf-8"))
    if expected.get("status") != "saved_requires_rendered_playtest":
        raise RuntimeError("Stone viaduct save report is not valid")
    value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = value[1] if isinstance(value, tuple) else value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("label")).startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_"))
        or str(d.get_editor_property("native_class").get_name()) in ("Landscape", "LandscapeStreamingProxy", "HoeRailNetwork")])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    networks = [a for a in actors if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
        raise RuntimeError("Expected the unchanged 188-record network")
    batches = [a for a in actors if a.get_actor_label().startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_"))]
    if any(not identity(a) for a in batches):
        raise RuntimeError("Non-identity viaduct actor transform")
    heights = east.Heights(east.find_land())
    records = []
    original_high = []
    existing_stone = set()
    timber_total = 0
    for actor in batches:
        comp = component(actor)
        mesh = comp.get_editor_property("static_mesh")
        name = mesh.get_name() if mesh else "None"
        if name not in NAMES:
            raise RuntimeError("Unexpected viaduct mesh " + name)
        rows = transforms(actor)
        positions = [xyz(t.translation) for t in rows]
        ground = heights.sample([(p[0], p[1]) for p in positions])
        remove = []
        if name in ("SM_Kit_Trestle", "SM_Kit_StoneViaductBay"):
            high = [p[2] - z >= 1800.0 for p, z in zip(positions, ground)]
            remove = [i for i, value in enumerate(high) if value == (name == "SM_Kit_Trestle")]
            if name == "SM_Kit_Trestle":
                timber_total += len(rows)
                original_high.extend(t for t, value in zip(rows, high) if value)
            else:
                existing_stone.update(position_key(t) for t, value in zip(rows, high) if value)
        records.append({"actor": actor, "component": comp, "mesh": name, "rows": rows, "remove": remove})
    if timber_total != expected["original_bays"]:
        raise RuntimeError("Expected all original timber instances before correction")
    new_bays = [t for t in original_high if position_key(t) not in existing_stone]
    required_piers = {}
    endpoints = []
    for transform in original_high:
        yaw = transform.rotation.rotator().yaw
        for sign in (-1.0, 1.0):
            endpoint = u.MathLibrary.transform_location(transform, u.Vector(sign * 600, 0, 0))
            px, py, rail_z = xyz(endpoint)
            endpoints.append(((round(px / 25.0), round(py / 25.0)), px, py, rail_z, yaw))
    endpoint_ground = heights.sample([(row[1], row[2]) for row in endpoints])
    for (key, px, py, rail_z, yaw), floor in zip(endpoints, endpoint_ground):
        top = rail_z + viaduct.SPRING_CM
        if key not in required_piers or top > required_piers[key][2]:
            required_piers[key] = (px, py, top, floor, yaw)
    support_instances = {name: {} for name in ("SM_Kit_StoneViaductPier", "SM_Kit_StoneViaductFooting")}
    for actor in batches:
        mesh = component(actor).get_editor_property("static_mesh")
        name = mesh.get_name() if mesh else "None"
        if name not in support_instances:
            continue
        for transform in transforms(actor):
            p = xyz(transform.translation)
            key = (round(p[0] / 25.0), round(p[1] / 25.0))
            support_instances[name].setdefault(key, []).append(p)
    existing_support = {name: set(rows) for name, rows in support_instances.items()}
    new_piers, new_footings = [], []
    for key, (px, py, top, floor, yaw) in required_piers.items():
        rotation = u.Rotator(roll=0, pitch=0, yaw=yaw)
        if key not in existing_support["SM_Kit_StoneViaductPier"]:
            new_piers.append(u.Transform(u.Vector(px, py, top), rotation,
                u.Vector(1, 1, max(100.0, top - floor + 30.0) / viaduct.PIER_HEIGHT_CM)))
        if key not in existing_support["SM_Kit_StoneViaductFooting"]:
            new_footings.append(u.Transform(u.Vector(px, py, floor + 8.0), rotation, u.Vector(1, 1, 1)))
    retained_support_keys = {name: set() for name in ("SM_Kit_StoneViaductPier", "SM_Kit_StoneViaductFooting")}
    for row in records:
        if row["mesh"] in retained_support_keys:
            seen = retained_support_keys[row["mesh"]]
            row["remove"] = []
            for i, transform in enumerate(row["rows"]):
                key = (round(transform.translation.x / 25.0), round(transform.translation.y / 25.0))
                if key not in required_piers or key in seen:
                    row["remove"].append(i)
                else:
                    seen.add(key)
        remove = set(row["remove"])
        row["keep"] = [t for i, t in enumerate(row["rows"]) if i not in remove]
    counts = {name: sum(component(a).get_instance_count() for a in batches
                        if component(a).get_editor_property("static_mesh").get_name() == name) for name in NAMES}
    removed = {name: sum(len(r["remove"]) for r in records if r["mesh"] == name) for name in NAMES}
    added = {"SM_Kit_Trestle": 0, "SM_Kit_StoneViaductBay": len(new_bays),
             "SM_Kit_StoneViaductPier": len(new_piers), "SM_Kit_StoneViaductFooting": len(new_footings)}
    result_counts = {name: counts[name] - removed[name] + added[name] for name in NAMES}
    if result_counts["SM_Kit_Trestle"] + result_counts["SM_Kit_StoneViaductBay"] != timber_total:
        raise RuntimeError("Planned deck partition is incomplete")
    if result_counts["SM_Kit_StoneViaductPier"] != len(required_piers) or result_counts["SM_Kit_StoneViaductFooting"] != len(required_piers):
        diagnostic = {"status": "preflight_support_invariant_failed", "required_support_keys": len(required_piers),
                      "result_counts": result_counts, "removed_counts": removed, "added_counts": added,
                      "existing_support_instances": {name: sum(len(rows) for rows in support_instances[name].values()) for name in support_instances},
                      "existing_support_keys": {name: len(support_instances[name]) for name in support_instances},
                      "duplicate_supports": {name: [{"key": list(key), "instances": rows} for key, rows in support_instances[name].items() if len(rows) > 1][:20] for name in support_instances}}
        OUTPUT.write_text(json.dumps(diagnostic, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError("Planned support partition is incomplete: " + json.dumps(diagnostic, ensure_ascii=False))
    summary = {"status": "preflight_passed_no_changes", "original_bays": timber_total,
               "before_counts": counts, "removed_counts": removed, "added_counts": added,
               "result_counts": result_counts, "network_records": 188,
               "rule": "own rail-to-ground clearance >= 18 m"}
    if json.loads(REQUEST.read_text(encoding="utf-8")).get("allow_remove") is not True:
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        return
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("Could not save viaduct correction recovery point")
    touched_packages = set()
    try:
        for row in records:
            if not row["remove"]:
                continue
            actor, comp = row["actor"], row["component"]
            actor.modify()
            comp.modify()
            comp.clear_instances()
            if row["keep"]:
                comp.add_instances(row["keep"], False, True)
            if comp.get_instance_count() != len(row["keep"]):
                raise RuntimeError("Viaduct correction count mismatch " + actor.get_actor_label())
            touched_packages.add(actor.get_package())
        add_batch("EastFill_StoneViaductBatch_Bay_GroundCorrection", "SM_Kit_StoneViaductBay", new_bays)
        add_batch("EastFill_StoneViaductBatch_Pier_GroundCorrection", "SM_Kit_StoneViaductPier", new_piers)
        add_batch("EastFill_StoneViaductBatch_Footing_GroundCorrection", "SM_Kit_StoneViaductFooting", new_footings)
        live = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
                if a.get_actor_label().startswith(("EastFill_TrestleBatch_", "EastFill_StoneViaductBatch_"))]
        remaining = {name: sum(component(a).get_instance_count() for a in live
                               if component(a).get_editor_property("static_mesh").get_name() == name) for name in NAMES}
        if remaining != result_counts:
            raise RuntimeError("Live corrected viaduct counts differ from preflight")
        if len(networks[0].get_editor_property("lines")) != 188:
            raise RuntimeError("Rail network changed during viaduct correction")
        if not levels.save_current_level():
            raise RuntimeError("Could not save corrected viaducts")
        if touched_packages and not u.EditorLoadingAndSavingUtils.save_packages(list(touched_packages), False):
            raise RuntimeError("Could not explicitly save changed viaduct actor packages")
    except Exception as exc:
        REQUEST.write_text(json.dumps({"allow_remove": False}, indent=2), encoding="utf-8")
        OUTPUT.write_text(json.dumps({"status": "failed_rolled_back", "error": repr(exc)}, ensure_ascii=False, indent=2), encoding="utf-8")
        levels.load_level(fill.MAP)
        raise
    REQUEST.write_text(json.dumps({"allow_remove": False}, indent=2), encoding="utf-8")
    report = dict(summary)
    report.update({"status": "saved_requires_reload_verification", "remaining_counts": remaining,
                   "rail_geometry_changed": False})
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    expected.update({"high_stone_bays": remaining["SM_Kit_StoneViaductBay"],
                     "preserved_low_or_buried_timber_bays": remaining["SM_Kit_Trestle"],
                     "stone_bays": remaining["SM_Kit_StoneViaductBay"],
                     "vertical_piers": remaining["SM_Kit_StoneViaductPier"],
                     "ground_footings": remaining["SM_Kit_StoneViaductFooting"],
                     "ground_classification_corrected_per_instance": True,
                     "status": "saved_requires_rendered_playtest"})
    (SAVED / "HoeViaductRepair.json").write_text(json.dumps(expected, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    u.log("HOE_VIADUCT_GROUND_CORRECTION " + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
