#!/usr/bin/env python3
"""Read-only export of the saved eastern rail graph, hubs and rolling-stock meshes."""
import hashlib
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "HOE/Saved/HoeEastTransportAudit.json"
def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]
def xyzw(q):
    return [float(q.x), float(q.y), float(q.z), float(q.w)]
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
load = [d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("native_class")).endswith("HoeStationHub")
        or str(d.get_editor_property("label")) in ("RailNetwork_West", "E09_Pilot_Dispatch")]
u.WorldPartitionBlueprintLibrary.load_actors(load)
current = actors.get_all_level_actors()
networks = [a for a in current if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
if len(networks) != 1:
    raise RuntimeError("Expected one saved RailNetwork_West")
network = networks[0]
lines = []
for index, line in enumerate(network.get_editor_property("lines")):
    points = [(float(p.x), float(p.y), float(p.z)) for p in line.get_editor_property("points")]
    length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    lines.append({"index": index, "title": str(line.get_editor_property("title")),
                  "section": line.get_editor_property("section"), "next": line.get_editor_property("next_section"),
                  "points": points, "length_cm": length})
hubs = []
for hub in sorted((a for a in current if isinstance(a, u.HoeStationHub)), key=lambda a: a.get_actor_label()):
    t = hub.get_actor_transform()
    origin = t.translation
    dock = u.MathLibrary.transform_location(t, u.Vector(-2000, 545, 0))
    boxes = []
    for box in hub.get_components_by_class(u.BoxComponent):
        boxes.append({"name": box.get_name(), "extent": xyz(box.get_editor_property("box_extent")),
                      "relative_location": xyz(box.get_editor_property("relative_location"))})
    model_name = str(hub.get_editor_property("platform_model"))
    model_path = model_name if model_name.startswith("/Game/") else "/Game/HOE/Art/Kit/Meshes/" + (model_name or "SM_Kit_StationPlatform")
    model = u.EditorAssetLibrary.load_asset(model_path)
    model_size = None
    if model:
        bounds = model.get_bounding_box()
        lo, hi = bounds.get_editor_property("min"), bounds.get_editor_property("max")
        model_size = [hi.x - lo.x, hi.y - lo.y, hi.z - lo.z]
    hubs.append({"label": hub.get_actor_label(), "title": str(hub.get_editor_property("station_title")),
                 "location": xyz(origin), "rotation": xyzw(t.rotation),
                 "dock": xyz(dock), "home": hub.get_editor_property("home_station"),
                 "platform_model": model_name, "platform_mesh_path": model_path, "platform_mesh_size": model_size,
                 "collision_boxes": boxes})
meshes = []
for name in ("SM_Kit_E09LocalCoach", "SM_Kit_E09LocalFlatcar", "SM_Kit_Locomotive", "SM_Kit_Tender"):
    mesh = u.EditorAssetLibrary.load_asset("/Game/HOE/Art/Kit/Meshes/" + name)
    if mesh:
        b = mesh.get_bounding_box()
        lo, hi = b.get_editor_property("min"), b.get_editor_property("max")
        meshes.append({"name": name, "size_cm": [hi.x-lo.x, hi.y-lo.y, hi.z-lo.z],
                       "min": xyz(lo), "max": xyz(hi)})
pilots = [{"label": a.get_actor_label(), "location": xyz(a.get_actor_location())}
          for a in current if isinstance(a, u.HoeE09RailPilot)]
fingerprint = hashlib.sha256(json.dumps(lines, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
result = {"status": "exported", "world": world.get_path_name(), "line_count": len(lines),
          "network_fingerprint": fingerprint, "lines": lines, "hubs": hubs, "pilots": pilots, "rolling_stock_meshes": meshes,
          "runtime_status": "not_playtested"}
with OUT.open("w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
u.log("HOE_EAST_TRANSPORT_AUDIT " + json.dumps({"lines": len(lines), "hubs": len(hubs), "pilots": len(pilots)}, ensure_ascii=False))
