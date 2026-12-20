#!/usr/bin/env python3
"""Photograph the production map using -ExecCmds="py ..." (the Slate job must stay alive)."""
import json
import math
import os
import sys
from pathlib import Path

import unreal as u  # type: ignore

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_cradle_sketch as build  # noqa: E402


def positions(report):
    e01 = report["e01_landforms"]
    a, b = e01["west_crest"]["xy_cm"], e01["east_crest"]["xy_cm"]
    mx, my = [(x + y) / 2 for x, y in zip(a, b)]
    yield "e01_massifs", (mx + 220000, my + 460000, 266000), (mx, my, 53000), 56
    gx, gy = e01["gorge"]["xy_cm"]
    yield "e01_studyonye_vorota", (gx - 39000, gy - 180000, 149000), (gx, gy + 125000, 40000), 69
    fx, fy = e01["southern_foothills"]["xy_cm"]
    yield "e01_foothills", (fx - 210000, fy + 310000, 124000), (fx, fy - 50000, 15000), 62
    for pair in ("E03/E09", "E09/E10", "E09/E12"):
        a, b = report["seam_probes_cm"][pair][1]
        x, y = ((i + j) / 2 for i, j in zip(a, b))
        nx, ny = ((i - j) / 9600 for i, j in zip(a, b))
        yield "seam_" + pair.replace("/", "_").lower(), (x + 155000 * nx, y + 155000 * ny, 138000), (x, y, 0), 59


def low_seam_positions(report, landscape):
    """An oblique inspection pass, framed with the saved mesh heights, not the coarse source."""
    specs = []
    for pair in ("E03/E09", "E09/E10", "E09/E12"):
        a, b = report["seam_probes_cm"][pair][-1]
        mx, my = ((x + y) / 2 for x, y in zip(a, b))
        nx, ny = ((y - x) / 9600 for x, y in zip(a, b))
        eye = (mx - nx * 165000 - ny * 36000, my - ny * 165000 + nx * 36000)
        target = (mx + nx * 32000, my + ny * 32000)
        line = [tuple(x + i / 7 * (y - x) for x, y in zip(eye, target)) for i in range(8)]
        specs.append(("seam_" + pair.replace("/", "_").lower(), eye, target, line))
    coordinates = [p for _, _, _, line in specs for p in line]
    z = u.HoeWorldBuilderLibrary.sample_saved_landscape(landscape, [u.Vector2D(*p) for p in coordinates])
    if len(z) != len(coordinates) or not all(math.isfinite(h) for h in z):
        raise RuntimeError("Cannot frame the saved E09 geometry")
    for i, (name, eye, target, _) in enumerate(specs):
        h = z[8 * i:8 * (i + 1)]
        yield name, (*eye, max(h) + 28000), (*target, h[-1] + 1800), 55


class Capture:
    def __init__(self, world, viewpoints, output, exposure_bias):
        self.world = world
        self.output = output
        self.queue = iter(viewpoints)
        self.info = []
        self.frames = -90
        self.current = None
        self.rt = u.RenderingLibrary.create_render_target2d(world, 1440, 810, u.TextureRenderTargetFormat.RTF_RGBA8)
        self.camera = build.base.actors.spawn_actor_from_class(u.SceneCapture2D, u.Vector(0, 0, 0))
        self.camera.set_editor_property("is_editor_only_actor", True)
        self.capture = self.camera.capture_component2d
        for key, value in (("texture_target", self.rt), ("capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR),
                           ("capture_every_frame", False), ("capture_on_movement", False), ("always_persist_rendering_state", True)):
            self.capture.set_editor_property(key, value)
        pp = self.capture.get_editor_property("post_process_settings")
        for key, value in (("override_auto_exposure_method", True), ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
                           ("override_auto_exposure_apply_physical_camera_exposure", True), ("auto_exposure_apply_physical_camera_exposure", False),
                           ("override_auto_exposure_bias", True), ("auto_exposure_bias", exposure_bias)):
            pp.set_editor_property(key, value)
        self.capture.set_editor_property("post_process_settings", pp)
        self.capture.set_editor_property("post_process_blend_weight", 1.0)
        self.handle = u.register_slate_post_tick_callback(self.tick)

    def stop(self):
        u.unregister_slate_post_tick_callback(self.handle)
        build.base.actors.destroy_actor(self.camera)
        u.SystemLibrary.quit_editor()

    def tick(self, dt):
        try:
            self.frames += 1
            if self.frames < 0:
                return
            if self.current is None:
                self.current = next(self.queue, None)
                if self.current is None:
                    with (self.output / "cameras.json").open("x", encoding="utf-8") as f:
                        json.dump(self.info, f, indent=2)
                    build.log("photos ready: " + str(self.output))
                    self.stop()
                    return
                name, eye, tgt, fov = self.current
                dx, dy, dz = (b - a for a, b in zip(eye, tgt))
                rot = u.Rotator(pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)), roll=0)
                self.capture.set_editor_property("fov_angle", fov)
                self.camera.set_actor_location_and_rotation(u.Vector(*eye), rot, False, False)
                self.frames = 0
                return
            if self.frames <= 14:
                self.capture.capture_scene()
                return
            name, eye, tgt, fov = self.current
            u.RenderingLibrary.export_render_target(self.world, self.rt, str(self.output), name + ".png")
            if not (self.output / (name + ".png")).is_file():
                raise RuntimeError("Missing capture " + name)
            self.info.append({"name": name, "position_cm": eye, "target_cm": tgt, "fov": fov})
            self.current = None
        except Exception as exc:
            u.log_error("[CRADLE-PHOTO] " + str(exc))
            self.stop()


def run():
    saved = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
    with (saved / "Reports/cradle_integration_build.json").open(encoding="utf-8") as f:
        report = json.load(f)
    world, _, actors, _ = build.open_production()
    land = build.unique(actors, build.ROOT_LABEL, u.Landscape)
    low = os.environ.get("HOE_CRADLE_PHOTO_MODE") == "seams"
    viewpoints = list(low_seam_positions(report, land) if low else positions(report))
    name = os.environ.get("HOE_CRADLE_PHOTO_DIR", "cradle_integrated")
    if Path(name).name != name or name in (".", ".."):
        raise RuntimeError("Choose a new folder name under Saved/Photos")
    out = saved / "Photos" / name
    out.mkdir(exist_ok=False)
    return Capture(world, viewpoints, out, 3.3 if low else 2.0)


if __name__ == "__main__":
    job = run()
