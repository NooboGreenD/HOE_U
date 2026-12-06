#!/usr/bin/env python3
"""Procedural build of the "Bor-Passazh" level prototype inside the UE 5.8 editor.

Run (editor Python console, HOE project loaded, "Editor Scripting Utilities" enabled):

    import sys
    sys.path.append(r"<path to tools/ue-editor>")
    import build_borpassazh_level as b
    b.build()

Coordinates match docs/LEVEL_BORPASSAZH_PROTOTYPE.md and the C++
UHoeLevelBootstrapSubsystem, so a hand-authored map and the runtime spawn coincide.

Note: height offsets (cm) are added to Z=0; with terrain present, nudge actors or
extend the script with a line-trace against the landscape.
"""
import unreal  # type: ignore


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


def build():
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

    unreal.log("[BOR-PASSAZH] done: spawned %d/%d actors" % (spawned, len(LAYOUT)))
    return spawned


if __name__ == "__main__":
    build()
