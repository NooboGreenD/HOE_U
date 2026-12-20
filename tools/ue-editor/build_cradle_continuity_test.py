#!/usr/bin/env python3
"""Archived East helpers. The old build_cradle_continuity_test writer is disabled."""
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
    raise RuntimeError('Retired East workflow: build_cradle_continuity_test. Do not regenerate the obsolete Cradle data.')


if __name__ == "__main__":
    build()
