#!/usr/bin/env python3
"""Read-only per-province verification of saved eastern settlement actors."""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_west_settlements as town  # noqa: E402
import settlements as st  # noqa: E402

with (SAVED / "HoeEastSettlementRequest.json").open(encoding="utf-8") as f:
    request = json.load(f)
provinces = request["provinces"]
with (SAVED / "HoeEastSettlementPlan.json").open(encoding="utf-8") as f:
    source = json.load(f)
plans = [p for p in source["plans"] if p["code"].split("_")[1][:3] in provinces]
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
load = [d.get_editor_property("guid") for d in descs if any(str(d.get_editor_property("label")).startswith(p["code"] + "_") for p in plans)]
u.WorldPartitionBlueprintLibrary.load_actors(load)
current = actors.get_all_level_actors()
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
land = next((a for a in current if a.get_actor_label() == "Landscape_Cradle_Unified"), None)
rows = []
for p in plans:
    owned = [a for a in current if a.get_actor_label().startswith(p["code"] + "_")]
    by_label = {a.get_actor_label(): a for a in owned}
    issues = []
    if not owned:
        issues.append("no saved actors")
    for a in owned:
        if not a.actor_has_tag("HoeEastFill"):
            issues.append("missing ownership tag: " + a.get_actor_label())
        if not str(a.get_folder_path()).startswith("East/Fill/Settlements/" + p["code"]):
            issues.append("wrong folder: " + a.get_actor_label())
    counts = Counter(i[0] for i in p["items"])
    ordinal = Counter()
    position_errors = 0
    for kind, local_u, local_v, _ in p["items"]:
        ordinal[kind] += 1
        c, s = math.cos(p["angle"]), math.sin(p["angle"])
        expected_x = p["origin"][0] + 100 * (local_u * c - local_v * p["flip"] * s)
        expected_y = p["origin"][1] + 100 * (local_u * s + local_v * p["flip"] * c)
        actual = []
        if kind in town.MANY:
            group = by_label.get(p["code"] + "_" + kind)
            if group:
                for component in group.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
                    for index in range(component.get_instance_count()):
                        transform = component.get_instance_transform(index, world_space=True)
                        actual.append(transform.translation)
        else:
            label = "%s_%s_%02d" % (p["code"], kind, ordinal[kind])
            a = by_label.get(label)
            if a:
                actual.append(a.get_actor_location())
        if actual and min(math.hypot(q.x - expected_x, q.y - expected_y) for q in actual) > 5.0:
            position_errors += 1
    if position_errors:
        issues.append("%d plan items are still at obsolete coordinates" % position_errors)
    for kind, count in sorted(counts.items()):
        if kind in town.MANY:
            a = by_label.get(p["code"] + "_" + kind)
            instances = sum(c.get_instance_count() for c in a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)) if a else 0
            if instances != count:
                issues.append("%s instances %d, expected %d" % (kind, instances, count))
        else:
            pattern = re.compile(re.escape(p["code"] + "_" + kind) + r"_\d+$")
            found = [a for a in owned if pattern.fullmatch(a.get_actor_label())]
            if not found and kind not in ("Shard", "Foe") and not kind.startswith("Raw"):
                issues.append("missing actor kind " + kind)
    if p["rank"] >= 2:
        for kind in st.HUB_SET:
            if counts[kind] < 1:
                issues.append("plan lost hub service " + kind)
    if land is not None and p["pads"]:
        q = p["pads"][0][0][0]
        angle, flip = p["angle"], p["flip"]
        c, s = math.cos(angle), math.sin(angle)
        x = p["origin"][0] + 100 * (q[0] * c - q[1] * flip * s)
        y = p["origin"][1] + 100 * (q[0] * s + q[1] * flip * c)
        z = float(u.HoeWorldBuilderLibrary.sample_saved_landscape(land, [u.Vector2D(x, y)])[0])
    else:
        z = None
    rows.append({"code": p["code"], "title": p["title"], "loaded_owned_actors": len(owned),
                 "classes": dict(Counter(a.get_class().get_name() for a in owned)),
                 "plan_items": len(p["items"]), "first_pad_sample_z": z, "issues": issues})
networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
issues = [p["code"] + ": " + i for p in rows for i in p["issues"]]
if len(networks) != 1 or len(networks[0].get_editor_property("lines")) != 188:
    issues.append("RailNetwork_West no longer has exactly 188 records")
report = {"status": "passed" if not issues else "failed", "world": world.get_path_name(),
          "provinces": provinces, "plans": rows, "network_line_count": len(networks[0].get_editor_property("lines")) if len(networks) == 1 else None,
          "issues": issues, "runtime_status": "not_playtested"}
with (SAVED / ("HoeEastSettlementVerification_" + "_".join(provinces) + ".json")).open("w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
u.log("HOE_EAST_SETTLEMENT_VERIFIED " + json.dumps({"status": report["status"], "provinces": provinces,
      "actors": sum(p["loaded_owned_actors"] for p in rows), "issues": issues[:20]}, ensure_ascii=False))
if issues:
    raise RuntimeError("Settlement verification failed")
