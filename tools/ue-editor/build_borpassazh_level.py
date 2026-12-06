#!/usr/bin/env python3
"""Build the "Bor-Passazh" level prototype inside the UE 5.8 editor.

Run (Python console in the editor, HOE project loaded, plugins
"Python Editor Script Plugin" + "Editor Scripting Utilities" enabled):

    import sys
    sys.path.append(r"<path to tools/ue-editor>")
    import build_borpassazh_level as b
    b.build()                                  # creates /Game/HOE/Maps/BorPassazh if missing, populates + saves
    b.build("/Game/HOE/Maps/BorPassazh")        # or target an explicit path

What it does:
  1. Creates the .umap (if it does not exist yet) and makes it the current level.
  2. Spawns every prototype actor at the canonical coordinates from
     docs/LEVEL_BORPASSAZH_PROTOTYPE.md (identical to the C++ UHoeLevelBootstrapSubsystem).
  3. Saves the level.

NOTE: the .umap is a binary LFS asset. Per project protocol (docs/09) the agent does not
commit binaries to Git - you commit it yourself via git-lfs (git lfs lock / add / commit).
You do NOT need a .umap to playtest: the runtime LevelBootstrap builds the same level via
the console command `hoe.BuildBorPassazhLevel`.
"""
import unreal  # type: ignore


MAP_PATH = "/Game/HOE/Maps/BorPassazh"

# (C++ class, X, Y, Z_meters, Yaw_degrees)
LAYOUT = [
    ("HoeStationHub",            500.0, -700.0, 0.00, -90.0),
    ("HoeCraftingBench",         120.0, -380.0, 0.00, 180.0),
    ("HoeResourceNode",           40.0, -560.0, 0.30,   0.0),
    ("HoeResourceNode",          210.0, -560.0, 0.30,   0.0),
    ("HoeResourceNodeVein",       40.0, -720.0, 0.30,   0.0),
    ("HoeResourceNodeVein",      210.0, -720.0, 0.30,   0.0),
    ("HoeSteamBarrel",           180.0,  560.0, 0.45, 180.0),
    ("HoeSteamVent",              80.0,  740.0, 0.00,   0.0),
    ("HoeWalkerEnemy",           340.0,  660.0, 0.92, 180.0),
    ("HoeShieldbearerEnemy",     280.0,  840.0, 0.92, 180.0),
    ("HoeSynodShrine",             0.0, -380.0, 0.00, 180.0),
    ("HoeCampaignChronicleBoard", 220.0, -220.0, 0.65, 180.0),
    ("HoeSupplyCaravan",         -280.0, 1080.0, 0.00,   0.0),
    ("HoeSeamRiftZone",         2800.0,  900.0, 0.00,   0.0),
]

# World directors (self-spawning; not placed here).
WORLD_DIRECTORS = [
    "HoeRegionEconomyManager",
    "HoeBiomeManager",
    "HoeWeatherDirector",
    "HoeSeasonCampaignManager",
]


def _resolve_class(class_name: str):
    """Resolve a C++ actor UClass from the HOE module by name or /Script/HOE.* path."""
    candidate = getattr(unreal, class_name, None)
    if candidate is not None and isinstance(candidate, type) and issubclass(candidate, unreal.Actor):
        return candidate
    loaded = unreal.load_object(None, "/Script/HOE." + class_name)
    if loaded is not None:
        return loaded
    raise RuntimeError("Class '%s' not found (is the HOE module loaded?)" % class_name)


def _ensure_level(map_path: str) -> None:
    """Create the .umap if missing and make it the current level. Never aborts the build."""
    try:
        exists = unreal.EditorAssetLibrary.does_asset_exist(map_path)
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning("[BOR-PASSAZH] cannot query asset existence (%s); spawning into CURRENT level" % exc)
        return

    if exists:
        unreal.log("[BOR-PASSAZH] level %s exists; spawning into CURRENT level (open it first if empty)" % map_path)
        return

    try:
        unreal.log("[BOR-PASSAZH] creating level %s ..." % map_path)
        ok = unreal.EditorLevelLibrary.new_level(map_path)
        if not ok:
            unreal.log_warning("[BOR-PASSAZH] new_level returned False; spawning into CURRENT level")
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning("[BOR-PASSAZH] could not create level (%s); spawning into CURRENT level" % exc)


def build(map_path: str = MAP_PATH):
    _ensure_level(map_path)
    spawned = 0
    for class_name, x, y, z, yaw in LAYOUT:
        try:
            cls = _resolve_class(class_name)
            loc = unreal.Vector(x, y, z)
            rot = unreal.Rotator(0.0, yaw, 0.0)
            actor = unreal.EditorLevelLibrary.spawn_actor_from_class(cls, loc, rot)
            if actor is None:
                unreal.log_warning("[BOR-PASSAZH] failed to spawn %s" % class_name)
                continue
            spawned += 1
            unreal.log("[BOR-PASSAZH] + %s @ (%.0f, %.0f, %.2f) yaw %.0f" % (class_name, x, y, z, yaw))
        except Exception as exc:  # noqa: BLE001
            unreal.log_error("[BOR-PASSAZH] %s: %s" % (class_name, exc))

    for director in WORLD_DIRECTORS:
        unreal.log("[BOR-PASSAZH] world director (auto-spawn): %s" % director)

    try:
        unreal.EditorLevelLibrary.save_current_level()
        unreal.log("[BOR-PASSAZH] level saved: %s" % map_path)
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning("[BOR-PASSAZH] could not auto-save (%s); use File > Save or Ctrl+S" % exc)

    unreal.log("[BOR-PASSAZH] done: spawned %d/%d actors" % (spawned, len(LAYOUT)))
    return spawned


if __name__ == "__main__":
    build()
