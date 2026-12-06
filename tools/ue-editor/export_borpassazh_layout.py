#!/usr/bin/env python3
"""Export the CURRENT editor level to JSON so the layout can be synced back into code.

Editor -> repo bridge (the agent cannot reach the editor directly; git is the channel).

Run in the UE editor with the map open (e.g. BorPassazh):
    Tools -> Execute Python Script...  -> pick this file
or Output Log (mode "Cmd"):
    py "E:/HOE_5/HOE_U/tools/ue-editor/export_borpassazh_layout.py"

Writes  <repo>/docs/borpassazh_layout.json  with:
  - map path, engine version, export time (UTC);
  - every level actor: class, class path, label, outliner folder, tags,
    location (cm), rotation (roll/pitch/yaw, deg), scale, is_hoe (C++ class of the HOE module);
  - a short tail of warnings/errors from the editor log (Saved/Logs/HOE.log).
Then commit the JSON:  git add docs/borpassazh_layout.json && git commit -m "Export BorPassazh layout"
"""
import datetime
import json
import os

import unreal  # type: ignore

TAG = "[BOR-PASSAZH][export]"
OUT_REL = os.path.join("docs", "borpassazh_layout.json")
MAX_ACTORS = 5000
LOG_TAIL_LINES = 120
LOG_KEYWORDS = ("Error", "Warning", "BOR-PASSAZH", "БОР-ПАССАЖ", "LogHOE", "Ensure", "Assert")

# Editor-internal actors that carry no layout information.
SKIP_CLASSES = {
    "WorldSettings", "AbstractNavData", "RecastNavMesh", "GameplayDebuggerPlayerManager",
    "WorldDataLayers", "WorldPartitionMiniMap", "LevelBounds", "Brush", "DefaultPhysicsVolume",
    "ChaosDebugDrawActor", "GameNetworkManager", "LevelInstanceEditorInstanceActor",
}


def _repo_root():
    project_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    return os.path.normpath(os.path.join(project_dir, ".."))


def _actors():
    cls = getattr(unreal, "EditorActorSubsystem", None)
    if cls is not None:
        return list(unreal.get_editor_subsystem(cls).get_all_level_actors())
    return list(unreal.EditorLevelLibrary.get_all_level_actors())


def _world_path():
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        return world.get_path_name()
    except Exception:  # noqa: BLE001
        return "?"


def _r(value, digits=2):
    return round(float(value), digits)


def _actor_record(actor):
    cls = actor.get_class()
    class_name = cls.get_name()
    class_path = cls.get_path_name()
    loc = actor.get_actor_location()
    rot = actor.get_actor_rotation()
    scale = actor.get_actor_scale3d()
    try:
        folder = str(actor.get_folder_path())
    except Exception:  # noqa: BLE001
        folder = ""
    try:
        tags = [str(t) for t in actor.tags]
    except Exception:  # noqa: BLE001
        tags = []
    return {
        "class": class_name,
        "class_path": class_path,
        "is_hoe": class_path.startswith("/Script/HOE."),
        "label": actor.get_actor_label(),
        "folder": "" if folder == "None" else folder,
        "tags": tags,
        "location": [_r(loc.x), _r(loc.y), _r(loc.z)],
        "rotation": {"roll": _r(rot.roll), "pitch": _r(rot.pitch), "yaw": _r(rot.yaw)},
        "scale": [_r(scale.x, 3), _r(scale.y, 3), _r(scale.z, 3)],
    }


def _log_tail():
    try:
        log_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_log_dir())
        path = os.path.join(log_dir, "HOE.log")
        if not os.path.isfile(path):
            return []
        with open(path, encoding="utf-8", errors="replace") as handle:
            lines = handle.readlines()[-4000:]
        picked = [ln.rstrip() for ln in lines if any(k in ln for k in LOG_KEYWORDS)]
        return picked[-LOG_TAIL_LINES:]
    except Exception as exc:  # noqa: BLE001
        return ["<log read failed: %s>" % exc]


def export(out_path=None):
    out_path = out_path or os.path.join(_repo_root(), OUT_REL)
    world_path = _world_path()
    if "BorPassazh" not in world_path:
        unreal.log_warning("%s current level is %s (not BorPassazh) - exporting it anyway" % (TAG, world_path))

    records = []
    for actor in _actors()[:MAX_ACTORS]:
        try:
            if actor.get_class().get_name() in SKIP_CLASSES:
                continue
            records.append(_actor_record(actor))
        except Exception as exc:  # noqa: BLE001
            unreal.log_warning("%s skipped an actor: %s" % (TAG, exc))
    records.sort(key=lambda r: (not r["is_hoe"], r["class"], r["location"]))

    try:
        engine = unreal.SystemLibrary.get_engine_version()
    except Exception:  # noqa: BLE001
        engine = "?"

    data = {
        "format": "hoe-level-layout/1",
        "map": world_path,
        "engine_version": engine,
        "exported_utc": datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z",
        "units": {"location": "cm", "rotation": "deg (roll, pitch, yaw)"},
        "actor_count": len(records),
        "hoe_actor_count": sum(1 for r in records if r["is_hoe"]),
        "actors": records,
        "log_tail": _log_tail(),
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    unreal.log("%s wrote %d actors (%d HOE) -> %s" % (TAG, data["actor_count"], data["hoe_actor_count"], out_path))
    unreal.log("%s next: git add docs/borpassazh_layout.json && git commit && git push" % TAG)
    return out_path


if __name__ == "__main__":
    export()
