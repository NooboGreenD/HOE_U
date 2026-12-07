#!/usr/bin/env python3
"""Create the "Bor-Passazh" level (BorPassazh.umap) inside the UE 5.8 editor.

EASIEST WAY (no typing of Python):
    Editor menu  Tools -> Execute Python Script...  -> pick this file.

OR one line in the Output Log console (mode "Cmd"):
    py "E:/HOE_5/HOE_U/tools/ue-editor/build_borpassazh_level.py"

OR from the Output Log in mode "Python", line by line:
    import sys; sys.path.append(r"E:/HOE_5/HOE_U/tools/ue-editor")
    import build_borpassazh_level as b; b.build()

What it does:
  1. Opens /Game/HOE/Maps/BorPassazh (creates it if missing).
  2. Adds a basic playable environment: floor, sun, sky light, atmosphere, fog, PlayerStart.
  3. Places every prototype actor at the canonical coordinates from
     docs/LEVEL_BORPASSAZH_PROTOTYPE.md (identical to C++ UHoeLevelBootstrapSubsystem).
  4. Saves the level. Re-running is safe: actors already present at the same spot are skipped.

AUTOMATIC: HOE/Content/Python/init_unreal.py calls build() on editor startup if the map is missing.

The .umap is a binary LFS asset: commit it yourself (git lfs lock / add / commit).
"""
import os

import unreal  # type: ignore


MAP_PATH = "/Game/HOE/Maps/BorPassazh"
TAG = "[BOR-PASSAZH]"

# (C++ class, X, Y, Z_cm, Yaw_degrees[, (scale_x, scale_y, scale_z)])
LAYOUT = [
    ("HoeStationHub",            800.0, -700.0,  0.0, -90.0),
    ("HoeCraftingBench",         120.0, -380.0,  0.0, 180.0),
    ("HoeResourceNode",           40.0, -560.0, 30.0, 180.0),
    ("HoeResourceNode",          210.0, -560.0, 30.0, 180.0),
    ("HoeResourceNodeVein",       40.0, -720.0, 30.0, 180.0),
    ("HoeResourceNodeVein",      210.0, -720.0, 30.0, 180.0),
    ("HoeSteamBarrel",           180.0,  560.0, 45.0, 180.0),
    ("HoeSteamVent",              80.0,  740.0,  0.0, 180.0, (0.6, 0.6, 0.4)),
    ("HoeWalkerEnemy",           3100.0, 2620.0, 92.0, 180.0),
    ("HoeShieldbearerEnemy",     3350.0, 2595.0, 92.0, 180.0),
    ("HoeSynodShrine",          -220.0, -380.0,  0.0, 180.0),
    ("HoeCampaignChronicleBoard", 220.0, -220.0, 65.0, 180.0),
    ("HoeSupplyCaravan",         260.0, 1500.0,  0.0,  90.0),
    ("HoeSeamRiftZone",         2800.0,  900.0,  0.0,   0.0),
]

# World directors spawn themselves at runtime (GetOrSpawn) - not placed in the map.
WORLD_DIRECTORS = [
    "HoeRegionEconomyManager",
    "HoeBiomeManager",
    "HoeWeatherDirector",
    # Sprint 28: lives in the Game Feature plugin GF_Season1_Ashes, spawned only while a season wave is active.
    "HoeSeasonCampaignManager (GF_Season1_Ashes)",
]


# ---------------------------------------------------------------- editor API helpers
def _subsystem(name):
    cls = getattr(unreal, name, None)
    if cls is None:
        return None
    try:
        return unreal.get_editor_subsystem(cls)
    except Exception:  # noqa: BLE001
        return None


def _level_sub():
    return _subsystem("LevelEditorSubsystem")


def _actor_sub():
    return _subsystem("EditorActorSubsystem")


def _asset_exists(path):
    """Asset registry check + on-disk check (the registry may still be scanning at startup)."""
    try:
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            return True
    except Exception:  # noqa: BLE001
        pass
    if path.startswith("/Game/"):
        content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
        rel = path[len("/Game/"):].replace("/", os.sep) + ".umap"
        return os.path.isfile(os.path.join(content_dir, rel))
    return False


def _new_level(path):
    sub = _level_sub()
    if sub is not None:
        return sub.new_level(path)
    return unreal.EditorLevelLibrary.new_level(path)  # pre-5.0 fallback


def _load_level(path):
    sub = _level_sub()
    if sub is not None:
        return sub.load_level(path)
    return unreal.EditorLevelLibrary.load_level(path)


def _save_level():
    sub = _level_sub()
    if sub is not None:
        return sub.save_current_level()
    return unreal.EditorLevelLibrary.save_current_level()


def _all_actors():
    sub = _actor_sub()
    if sub is not None:
        return list(sub.get_all_level_actors())
    return list(unreal.EditorLevelLibrary.get_all_level_actors())


def _spawn(cls, loc, rot):
    sub = _actor_sub()
    if sub is not None:
        return sub.spawn_actor_from_class(cls, loc, rot)
    return unreal.EditorLevelLibrary.spawn_actor_from_class(cls, loc, rot)


def _resolve_class(class_name):
    """Resolve an actor UClass: Python-exposed name, then /Script/HOE.*, then /Script/Engine.*."""
    candidate = getattr(unreal, class_name, None)
    if candidate is not None:
        return candidate
    for module in ("HOE", "Engine"):
        path = "/Script/%s.%s" % (module, class_name)
        try:
            loaded = unreal.load_class(None, path)
        except Exception:  # noqa: BLE001
            loaded = None
        if loaded is not None:
            return loaded
    raise RuntimeError("class '%s' not found (is the HOE module compiled and loaded?)" % class_name)


def _class_name_of(actor):
    try:
        return actor.get_class().get_name()
    except Exception:  # noqa: BLE001
        return ""


def _already_placed(existing, class_name, loc, tolerance_cm=50.0):
    for actor in existing:
        if _class_name_of(actor) != class_name:
            continue
        try:
            if actor.get_actor_location().distance(loc) <= tolerance_cm:
                return True
        except Exception:  # noqa: BLE001
            continue
    return False


# ---------------------------------------------------------------- steps
def _open_or_create(map_path):
    if _asset_exists(map_path):
        unreal.log("%s opening existing level %s" % (TAG, map_path))
        ok = _load_level(map_path)
    else:
        unreal.log("%s creating new level %s" % (TAG, map_path))
        ok = _new_level(map_path)
    if not ok:
        raise RuntimeError("could not open/create %s (see Output Log above)" % map_path)


def _place(existing, class_name, x, y, z, yaw, label=None, scale=None):
    loc = unreal.Vector(x, y, z)
    if _already_placed(existing, class_name, loc):
        unreal.log("%s = %s already at (%.0f, %.0f) - skipped" % (TAG, class_name, x, y))
        return None
    cls = _resolve_class(class_name)
    actor = _spawn(cls, loc, unreal.Rotator(0.0, 0.0, yaw))  # Rotator(roll, pitch, yaw)
    if actor is None:
        unreal.log_warning("%s failed to spawn %s" % (TAG, class_name))
        return None
    if scale is not None:
        actor.set_actor_scale3d(unreal.Vector(*scale))
    if label:
        try:
            actor.set_actor_label(label)
        except Exception:  # noqa: BLE001
            pass
    unreal.log("%s + %s @ (%.0f, %.0f, %.0f) yaw %.0f" % (TAG, class_name, x, y, z, yaw))
    return actor


def _build_environment(existing):
    """Floor + lighting + PlayerStart, so the empty map is immediately playable."""
    floor = _place(existing, "StaticMeshActor", 0.0, 0.0, -5.0, 0.0, "Floor_1km")
    if floor is not None:
        mesh = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")  # Cube has collision
        mat = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")
        comp = floor.static_mesh_component
        if mesh is not None:
            comp.set_static_mesh(mesh)
        if mat is not None:
            comp.set_material(0, mat)
        floor.set_actor_scale3d(unreal.Vector(1000.0, 1000.0, 0.1))  # 1 km x 1 km, 10 cm thick, top at Z=0

    sun = _place(existing, "DirectionalLight", 0.0, 0.0, 1000.0, 0.0, "Sun")
    if sun is not None:
        sun.set_actor_rotation(unreal.Rotator(0.0, -45.0, 30.0), False)
        try:
            sun.light_component.set_editor_property("atmosphere_sun_light", True)
        except Exception:  # noqa: BLE001
            pass
    _place(existing, "SkyAtmosphere", 0.0, 0.0, 0.0, 0.0, "SkyAtmosphere")
    sky = _place(existing, "SkyLight", 0.0, 0.0, 500.0, 0.0, "SkyLight")
    if sky is not None:
        try:
            sky.light_component.set_editor_property("real_time_capture", True)
        except Exception:  # noqa: BLE001
            pass
    _place(existing, "ExponentialHeightFog", 0.0, 0.0, 0.0, 0.0, "HeightFog")
    # Player spawns at the "entrance" facing +X (station to the left-front, combat glade to the right).
    _place(existing, "PlayerStart", -600.0, 0.0, 120.0, 0.0, "PlayerStart_Entrance")


def build(map_path=MAP_PATH):
    _open_or_create(map_path)
    existing = _all_actors()

    try:
        _build_environment(existing)
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning("%s environment step failed: %s" % (TAG, exc))

    spawned = 0
    for row in LAYOUT:
        class_name, x, y, z, yaw = row[:5]
        scale = row[5] if len(row) > 5 else None
        try:
            if _place(existing, class_name, x, y, z, yaw, scale=scale) is not None:
                spawned += 1
        except Exception as exc:  # noqa: BLE001
            unreal.log_error("%s %s: %s" % (TAG, class_name, exc))

    for director in WORLD_DIRECTORS:
        unreal.log("%s world director (spawns itself at runtime): %s" % (TAG, director))

    if _save_level():
        unreal.log("%s saved %s" % (TAG, map_path))
    else:
        unreal.log_warning("%s auto-save failed - press Ctrl+S" % TAG)

    unreal.log("%s DONE: new HOE actors placed %d/%d (re-runs skip existing)" % (TAG, spawned, len(LAYOUT)))
    return spawned


if __name__ == "__main__":
    build()
