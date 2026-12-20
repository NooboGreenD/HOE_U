#!/usr/bin/env python3
"""Build a disposable, partitioned continuity test map without touching Province_West.

Run only after confirming that /Game/Developers/deamo/Cradle_Continuity_Test_v6 does not exist:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_cradle_continuity_test.py" -RenderOffscreen -SCCProvider=None -unattended

This creates a NEW map plus test-only World Partition actors. It never opens, cleans,
or saves the production Province_West map. It uses the same Cradle graybox data and
E09 specialized terrain function so their geometric seam can be inspected in UE.
"""
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_cradle_sketch as cradle_builder  # noqa: E402
import build_west_nature as nature  # noqa: E402
import cradle_sketch as cradle  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import east_terrain as east_terrain  # noqa: E402

TEST_NAME = "Cradle_Continuity_Test_v6"
TEST_MAP = "/Game/Developers/deamo/" + TEST_NAME
CRADLE_MATERIAL = "/Game/HOE/Art/Environment/West/Materials/M_Cradle_Landscape"
LAYER_ASSET = TEST_MAP + "/LandscapeTrack/LI_Track"


def log(message):
    unreal.log("[CRADLE-CONTINUITY-TEST] %s" % message)


def require_asset(path):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if not asset:
        raise RuntimeError("Required existing asset is missing: " + path)
    return asset


def add_test_lighting():
    """Use the project's established west sunset rig, scoped to this test level."""
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    base.actors = actors
    sun = actors.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0.0, 0.0, 100000.0),
        unreal.Rotator(pitch=-35.0, yaw=25.0, roll=0.0),
    )
    sun.set_actor_label("Sun")
    sun_component = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sun_component.set_intensity(7.5)
    sun_component.set_editor_property("atmosphere_sun_light", True)

    sky_atmosphere = actors.spawn_actor_from_class(
        unreal.SkyAtmosphere, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(0.0, 0.0, 0.0)
    )
    sky_atmosphere.set_actor_label("SkyAtmosphere")

    fog = actors.spawn_actor_from_class(
        unreal.ExponentialHeightFog, unreal.Vector(0.0, 0.0, cradle.SEA), unreal.Rotator(0.0, 0.0, 0.0)
    )
    fog.set_actor_label("HeightFog")

    sky = actors.spawn_actor_from_class(
        unreal.SkyLight, unreal.Vector(0.0, 0.0, 50000.0), unreal.Rotator(0.0, 0.0, 0.0)
    )
    sky.set_actor_label("SkyLight")
    sky_component = sky.get_component_by_class(unreal.SkyLightComponent)
    sky_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky_component.set_editor_property("real_time_capture", True)
    sky_component.set_intensity(2.0)
    base.build_lighting()
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label() in ("Sun", "SkyAtmosphere", "SkyLight", "HeightFog", "PPV_AshwoodSunset"):
            actor.set_editor_property("is_spatially_loaded", False)


def add_test_sea(actors, sketch, plane, water):
    """Add a non-colliding sea surface to the test map; never touch the shared Sea actor."""
    sea = actors.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(sketch.x0 + sketch.size[0] / 2, sketch.y0 + sketch.size[1] / 2, cradle.SEA),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    sea.set_actor_label("TEST_SeaSurface")
    component = sea.static_mesh_component
    component.set_static_mesh(plane)
    component.set_material(0, water)
    component.set_collision_profile_name("NoCollision")
    component.set_cast_shadow(False)
    component.set_mobility(unreal.ComponentMobility.STATIC)
    sea.set_actor_scale3d(unreal.Vector(sketch.size[0] / 100.0 * 1.08, sketch.size[1] / 100.0 * 1.08, 1.0))
    cradle_builder.w.always_loaded(sea)


def make_cradle_grid(sketch):
    return cradle_builder.grid(sketch)


def make_carve(points, half_width_cm, slope_cm):
    carve = unreal.HoeCarveLine()
    nature.put(
        carve,
        points=[unreal.Vector(x, y, z) for x, y, z in points],
        half_width_cm=half_width_cm,
        slope_cm=slope_cm,
    )
    return carve


def make_combined_carves(sketch, e09):
    out = [make_carve(points, 1600.0, 4000.0) for points in sketch.carves()]
    out.extend(make_carve(points, 700.0, 2600.0) for points in cradle_builder.w.embankments(e09))
    out.extend(
        make_carve([(x, y, z - 380.0) for x, y, z in river], half, 900.0)
        for river, half in zip(e09.rivers, e09.river_half)
    )
    return out


def e09_surface(e09, x, y):
    map_point = e09.p.to_map(x, y)
    if e09.coast(*map_point) <= -36.0:
        return east_terrain.DEPTH
    return e09.ground(x, y)


def build():
    assets = unreal.EditorAssetLibrary
    content_root = os.path.abspath(os.path.join(HERE, "..", "..", "HOE", "Content"))
    package_rel = os.path.join("Developers", "deamo", TEST_NAME)
    package_file = os.path.join(content_root, package_rel + ".umap")
    layer_file = os.path.join(content_root, package_rel, "LandscapeTrack", "LI_Track.uasset")
    external_actors = os.path.join(content_root, "__ExternalActors__", package_rel)
    external_objects = os.path.join(content_root, "__ExternalObjects__", package_rel)
    hlod_assets = [TEST_MAP + "_HLODLayer_Instanced", TEST_MAP + "_HLODLayer_Merged"]
    physical_outputs = [
        package_file,
        layer_file,
        os.path.join(content_root, "Developers", "deamo", TEST_NAME + "_HLODLayer_Instanced.uasset"),
        os.path.join(content_root, "Developers", "deamo", TEST_NAME + "_HLODLayer_Merged.uasset"),
        external_actors,
        external_objects,
    ]
    asset_outputs = [TEST_MAP, LAYER_ASSET] + hlod_assets
    if any(assets.does_asset_exist(path) for path in asset_outputs) or any(os.path.exists(path) for path in physical_outputs):
        raise RuntimeError("Refusing to overwrite any existing test output: " + TEST_MAP)

    water_path = "/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_LakeWater"
    for path in (CRADLE_MATERIAL, water_path, "/Engine/BasicShapes/Plane"):
        if not assets.does_asset_exist(path):
            raise RuntimeError("Required existing test dependency is missing: " + path)
    material, water, plane = (require_asset(path) for path in (CRADLE_MATERIAL, water_path, "/Engine/BasicShapes/Plane"))
    for method in ("heights", "carves", "bridges", "tunnels"):
        if not callable(getattr(cradle.Sketch, method, None)):
            raise RuntimeError("Cradle terrain API is incomplete: Sketch." + method)

    # Build and validate all CPU-side terrain/tracks before creating any test package.
    e09 = east_terrain.Terrain()
    grid = e09.grid
    sketch = cradle.Sketch((grid.x0, grid.y0, grid.x0 + grid.size[0], grid.y0 + grid.size[1]))
    heights = sketch.heights(
        lambda x, y: e09_surface(e09, x, y), integrate_e09=True, e09_blend_cm=cradle.E09_BLEND_CM
    )
    strokes = [
        nature.stroke(line["pts"], 1700.0 if line["main"] else 1200.0, 0.9)
        for line in sketch.lines
    ]
    strokes.extend(nature.stroke(line, 420.0) for line in e09.roads)
    strokes.extend(nature.stroke(line, 600.0, 0.8) for line in e09.rails.values())
    carves = make_combined_carves(sketch, e09)
    log("grid=%dx%d, unified terrain samples=%d, carves=%d, track strokes=%d" % (sketch.gw, sketch.gh, len(heights), len(carves), len(strokes)))

    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not levels.new_level(TEST_MAP, True):
        raise RuntimeError("Could not create isolated World Partition test map: " + TEST_MAP)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world:
        raise RuntimeError("Editor did not return the new test world")
    if not unreal.HoeWorldBuilderLibrary.set_streaming_grid(world, 51200, 102400):
        raise RuntimeError("Could not configure the canonical 512 m / 1024 m streaming grid")
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    add_test_lighting()
    add_test_sea(actor_subsystem, sketch, plane, water)

    land = unreal.HoeWorldBuilderLibrary.create_landscape(
        world,
        material,
        LAYER_ASSET,
        make_cradle_grid(sketch),
        heights,
        carves,
        strokes,
    )
    if not land:
        raise RuntimeError("Unified Cradle/E09 test landscape creation failed")
    land.set_actor_label("TEST_Landscape_Cradle_E09_Continuous")
    landscape_actors = actor_subsystem.get_all_level_actors()
    landscape_roots = [a for a in landscape_actors if isinstance(a, unreal.Landscape)]
    landscape_proxies = [a for a in landscape_actors if isinstance(a, unreal.LandscapeProxy)]
    if len(landscape_roots) != 1 or landscape_roots[0].get_actor_label() != "TEST_Landscape_Cradle_E09_Continuous":
        raise RuntimeError("Continuity test must contain exactly one root Landscape actor")
    log("one root Landscape; World Partition landscape proxies=%d" % max(0, len(landscape_proxies) - 1))

    # Save only the isolated LayerInfo and current test level. Do not save every
    # dirty package: the project's startup map is Province_West.
    layer_info = assets.load_asset(LAYER_ASSET)
    if not layer_info or not assets.save_loaded_asset(layer_info, False):
        raise RuntimeError("Could not save isolated test LayerInfo: " + LAYER_ASSET)
    if not levels.save_current_level():
        raise RuntimeError("Could not save the isolated continuity test map")
    if not assets.does_asset_exist(TEST_MAP) or not assets.does_asset_exist(LAYER_ASSET):
        raise RuntimeError("Saved test map or Landscape LayerInfo is not registered")
    log("saved isolated unified Landscape map: " + TEST_MAP)
    log("one heightfield contains Cradle and specialized E09 terrain, with a test-only sea surface; production map was not targeted")


if __name__ == "__main__":
    build()
