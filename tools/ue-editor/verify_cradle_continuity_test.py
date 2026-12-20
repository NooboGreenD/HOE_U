#!/usr/bin/env python3
"""Read-only reopen validation for the isolated Cradle continuity test map."""
import unreal

TEST_MAP = "/Game/Developers/deamo/Cradle_Continuity_Test_v6"
LAYER_ASSET = TEST_MAP + "/LandscapeTrack/LI_Track"
MATERIAL = "/Game/HOE/Art/Environment/West/Materials/M_Cradle_Landscape"


def verify():
    assets = unreal.EditorAssetLibrary
    for path in (TEST_MAP, LAYER_ASSET, MATERIAL):
        if not assets.does_asset_exist(path):
            raise RuntimeError("Required saved test dependency is missing: " + path)

    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not levels.load_level(TEST_MAP):
        raise RuntimeError("Could not reopen isolated test map: " + TEST_MAP)

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world:
        raise RuntimeError("No editor world after reopening test map")
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    roots = [actor for actor in actors if isinstance(actor, unreal.Landscape)]
    proxies = [actor for actor in actors if isinstance(actor, unreal.LandscapeProxy)]
    if len(roots) != 1 or roots[0].get_actor_label() != "TEST_Landscape_Cradle_E09_Continuous":
        raise RuntimeError("Reopened map does not contain the expected single root Landscape")
    labels = {actor.get_actor_label(): actor for actor in actors}
    sea = labels.get("TEST_SeaSurface")
    if not sea or not sea.static_mesh_component.get_editor_property("static_mesh"):
        raise RuntimeError("Reopened map is missing the isolated sea surface")
    for label in ("Sun", "SkyLight", "SkyAtmosphere", "HeightFog", "PPV_AshwoodSunset"):
        if label not in labels:
            raise RuntimeError("Reopened test lighting actor is missing: " + label)

    layer = assets.load_asset(LAYER_ASSET)
    material = assets.load_asset(MATERIAL)
    if not layer or not material:
        raise RuntimeError("LayerInfo or landscape material failed to load")
    assigned_material = roots[0].get_editor_property("landscape_material")
    if not assigned_material:
        raise RuntimeError("Reopened Landscape has no material assigned")

    bounds = [actor.get_actor_bounds(False) for actor in proxies]
    min_x = min(origin.x - extent.x for origin, extent in bounds)
    min_y = min(origin.y - extent.y for origin, extent in bounds)
    min_z = min(origin.z - extent.z for origin, extent in bounds)
    max_x = max(origin.x + extent.x for origin, extent in bounds)
    max_y = max(origin.y + extent.y for origin, extent in bounds)
    max_z = max(origin.z + extent.z for origin, extent in bounds)
    unreal.log(
        "[CRADLE-VERIFY] reopen=PASS map=%s roots=%d WP_proxies=%d bounds=(%.0f,%.0f,%.0f)..(%.0f,%.0f,%.0f) layer=%s material=%s"
        % (
            world.get_path_name(),
            len(roots),
            max(0, len(proxies) - 1),
            min_x,
            min_y,
            min_z,
            max_x,
            max_y,
            max_z,
            layer.get_path_name(),
            assigned_material.get_path_name(),
        )
    )
    unreal.SystemLibrary.quit_editor()


verify()
