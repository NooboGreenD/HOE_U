#!/usr/bin/env python3
"""Play the saved Province_West in PIE and capture the live player viewport.

Run with -ExecCmds="py <this file>" -RenderOffscreen (not NullRHI) and
a fresh -UserDir, leaving the default Play Standalone setting in effect.
No package saves. The viewing camera and daylight setting exist only for QA.
"""
import hashlib
import json
import math
import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_e09_rail_pilot as build  # noqa: E402

QA_TAG = "E09PilotQACamera"
PIE_PREFIX = "UEDPIE"
ROLLING_STOCK = "E09PilotRollingStock"
SERVICE_ASSETS = {
    "SM_Kit_Locomotive": 2, "SM_Kit_Tender": 2,
    "SM_Kit_E09LocalCoach": 1, "SM_Kit_E09LocalFlatcar": 1,
}


def pt(v):
    return v.x, v.y, v.z


def saved_checks(actors):
    """Compare the reopened graph and four hubs to the pre-pilot readback."""
    p = build.SAVED / "Reports/e09_pilot_preflight.json"
    prior = json.loads(p.read_text(encoding="utf-8"))
    net = build.cradle.unique(actors, "RailNetwork_West", u.HoeRailNetwork)
    if net.get_path_name() != prior["network"]:
        raise RuntimeError("The registered rail actor was replaced")
    e09 = [(i, line) for i, line in enumerate(net.get_editor_property("lines"))
           if line.get_editor_property("section") >= 200]
    if len(e09) != len(prior["lines"]) or len(e09) != 21:
        raise RuntimeError("Wrong number of saved E09 rail lines")
    for (idx, got), want in zip(e09, prior["lines"]):
        if ([idx, got.get_editor_property("section"), got.get_editor_property("next_section"),
             str(got.get_editor_property("title"))] != [want[k] for k in ("index", "section", "next", "title")]
                or [pt(v) for v in got.get_editor_property("points")] != [tuple(v) for v in want["points"]]):
            raise RuntimeError(f"The saved rail line at index {idx} was changed")
    titles = []
    for label, old in zip(build.HUB_LABELS, prior["stations"].values()):
        a = build.cradle.unique(actors, label, u.HoeStationHub)
        title = str(a.get_editor_property("station_title"))
        yaw_error = (a.get_actor_rotation().yaw - old["yaw"] + 180.0) % 360.0 - 180.0
        if (title != old["title"] or a.get_editor_property("home_station") != old["home"]
                or math.dist(pt(a.get_actor_location()), old["location"]) > 0.01 or abs(yaw_error) > 0.01):
            raise RuntimeError(f"The existing hub {label} differs from preflight")
        titles.append(title)
    return {"saved_tracks_unchanged": len(e09), "saved_hubs_unchanged": titles}


def terrain_below(w, xyz):
    x, y, z = xyz
    hits = u.SystemLibrary.line_trace_multi_for_objects(
        w, u.Vector(x, y, z + 3500), u.Vector(x, y, z - 5000),
        [u.ObjectTypeQuery.OBJECT_TYPE_QUERY1], False, [], u.DrawDebugTrace.NONE, True)
    if isinstance(hits, tuple) and len(hits) == 2 and isinstance(hits[0], bool):
        hits = hits[1]
    for hit in hits or []:
        row = hit.to_tuple()
        if any(isinstance(v, u.LandscapeProxy) for v in row):
            return row[4].z
    return None


class QA:
    def __init__(self, levels, data, photo_dir, report_path, saved):
        self.levels = levels
        self.worlds = u.get_editor_subsystem(u.UnrealEditorSubsystem)
        self.data = data
        self.photo_dir = photo_dir
        self.report_path = report_path
        self.start = time.monotonic()
        self.stage = "enter"
        self.frame = 0
        self.times = []
        self.files = []
        self.pending = None
        self.result = {"status": "FAIL", "map_requested": "Province_West", "mode": "Standalone PIE Offscreen", **saved}
        self.last = None
        self.handle = u.register_slate_post_tick_callback(self.tick)
        self.levels.editor_request_begin_play()

    def stop(self, error=None):
        if self.last:
            self.result["runtime"] = self.last
        self.result.update(stage=self.stage, photos=self.files, elapsed_real_s=time.monotonic() - self.start)
        if self.times:
            t = sorted(self.times)
            self.result["offscreen_pie_frame_ms"] = {
                "count": len(t), "median": statistics.median(t), "p95": t[int(.95 * (len(t) - 1))],
                "note": "Whole local PIE scene near the Gallery at 1x, not an incremental GPU or client requirement",
            }
        if error:
            self.result["error"] = str(error)
            u.log_error("[E09-PIE] FAIL: " + str(error))
        else:
            self.result["status"] = "PASS"
            u.log("[E09-PIE] PASS " + repr(self.last))
        try:
            with self.report_path.open("x", encoding="utf-8") as f:
                json.dump(self.result, f, ensure_ascii=False, indent=2)
        finally:
            u.unregister_slate_post_tick_callback(self.handle)
            self.levels.editor_request_end_play()
            u.SystemLibrary.quit_editor()

    def scene(self):
        w = self.worlds.get_game_world()
        if not w or PIE_PREFIX not in w.get_path_name():
            return None, None
        return w, u.GameplayStatics.get_actor_of_class(w, u.HoeE09RailPilot)

    def camera_at(self, w, stage, anchor, side, exposure=0.4, fov=63.0):
        """Set both the real PIE viewpoint and its World Partition streaming source."""
        at = tuple(c + d for c, d in zip(anchor, side))
        camera = self.camera
        component = camera.get_editor_property("camera_component")
        component.set_editor_property("field_of_view", fov)
        component.set_editor_property("constrain_aspect_ratio", False)
        pp = component.get_editor_property("post_process_settings")
        for k, v in (("override_auto_exposure_method", True), ("auto_exposure_method", u.AutoExposureMethod.AEM_MANUAL),
                     ("override_auto_exposure_apply_physical_camera_exposure", True), ("auto_exposure_apply_physical_camera_exposure", False),
                     ("override_auto_exposure_bias", True), ("auto_exposure_bias", exposure)):
            pp.set_editor_property(k, v)
        component.set_editor_property("post_process_settings", pp)
        component.set_editor_property("post_process_blend_weight", 1.0)
        dx, dy, dz = (b - a for a, b in zip(at, anchor))
        rot = u.Rotator(roll=0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
        camera.set_actor_location_and_rotation(u.Vector(*at), rot, False, True)
        self.pc.set_view_target_with_blend(camera, 0.0)
        self.stage = stage
        self.frame = 0
        u.log(f"[E09-PIE] camera {stage}: {at}")

    def screenshot(self, w, name):
        """The Shot command uses the game viewport, including its real WP/Nanite state."""
        if self.pending is None:
            p = self.photo_dir / (name + ".png")
            self.pending = (p, self.frame)
            u.SystemLibrary.execute_console_command(w, f'Shot filename="{p.as_posix()}" -nosuffix', self.pc)
            return False
        p, requested = self.pending
        if p.is_file():
            raw = p.read_bytes()
            if len(raw) > 9000 and raw.startswith(b"\x89PNG\r\n\x1a\n") and raw.endswith(b"IEND\xaeB`\x82"):
                self.files.append({"path": str(p), "sha256": hashlib.sha256(raw).hexdigest()})
                self.pending = None
                return True
        if self.frame - requested > 35:
            raise RuntimeError("The PIE viewport did not export " + str(p))
        return False

    def find(self, w, label):
        actors = u.GameplayStatics.get_all_actors_with_tag(w, "HoeE09Pilot")
        return next((a for a in actors if a.get_actor_label() == "E09_Pilot_" + label), None)

    def verify_rolling_stock(self, w):
        cars = u.GameplayStatics.get_all_actors_with_tag(w, ROLLING_STOCK)
        if len(cars) != 6:
            raise RuntimeError(f"Expected six real rolling-stock actors in PIE, got {len(cars)}")
        body_meshes = Counter()
        for car in cars:
            for comp in car.get_components_by_class(u.StaticMeshComponent):
                mesh = comp.get_editor_property("static_mesh")
                if mesh and comp.is_visible() and mesh.get_name() in SERVICE_ASSETS:
                    body_meshes[mesh.get_name()] += 1
        if dict(body_meshes) != SERVICE_ASSETS:
            raise RuntimeError(f"Unexpected train art (do not accept placeholders): {body_meshes}")
        self.result["rolling_stock_meshes"] = dict(body_meshes)
        self.cars = cars

    def rail_ground(self, w, where, near):
        anchors = [pt(car.get_actor_location()) for car in self.cars]
        anchors = [p for p in anchors if math.dist(p[:2], near[:2]) < 13500]
        contacts = [terrain_below(w, p) for p in anchors]
        if not anchors or not any(h is not None for h in contacts):
            return False
        self.result.setdefault("rail_origin_above_landscape_cm", {})[where] = [
            round(p[2] - h, 2) for p, h in zip(anchors, contacts) if h is not None]
        return True

    def tick(self, dt):
        try:
            self.step(dt)
        except Exception as error:
            self.stop(error)

    def step(self, dt):
        if time.monotonic() - self.start > 420:
            raise RuntimeError("Timed out stage " + self.stage)
        w, a = self.scene()
        if not a:
            if self.stage != "enter":
                raise RuntimeError("PIE service disappeared")
            return
        q = json.loads(a.pilot_report())
        self.last = q
        if q["failed"]:
            raise RuntimeError("Service rejected saved routes; see LogHoeE09Pilot")
        if not q["ready"]:
            return
        self.frame += 1
        if self.stage == "enter":
            if not u.SystemLibrary.is_standalone(w):
                raise RuntimeError("Use an isolated -UserDir with Play Standalone, not a server-only PIE world")
            self.pc = u.GameplayStatics.get_player_controller(w, 0)
            if not self.pc:
                return
            cameras = u.GameplayStatics.get_all_actors_with_tag(w, QA_TAG)
            if len(cameras) != 1:
                raise RuntimeError("Missing unsaved QA camera in PIE")
            self.camera = cameras[0]
            self.result["pie_world"] = w.get_path_name()
            self.verify_rolling_stock(w)
            # Visual QA only: daylight never changes the save or pilot clock.
            u.SystemLibrary.execute_console_command(w, "hoe.Time 11.5", self.pc)
            anchor = pt(a.passenger_anchor())
            nearby = [pt(car.get_actor_location()) for car in self.cars]
            nearby = [p for p in nearby if math.dist(p, anchor) < 5800]
            at = tuple(sum(c) / len(nearby) + (130 if i == 2 else 0) for i, c in enumerate(zip(*nearby)))
            self.gallery_anchor = anchor
            self.camera_at(w, "gallery", at, (2350, 3680, 1410))
        elif self.stage == "gallery":
            if self.frame > 36:
                self.times.append(dt * 1000)
            if self.frame >= 65 and (self.pending or self.rail_ground(w, "gallery", self.gallery_anchor)):
                if q["docked_at"] != 0:
                    raise RuntimeError("Gallery stopped-state capture missed its dwell window")
                if self.screenshot(w, "01_passenger_at_gallery"):
                    self.stage = "normal_departure"
        elif self.stage == "normal_departure":
            self.times.append(dt * 1000)
            advance = math.dist(pt(a.passenger_anchor()), self.gallery_anchor)
            if q["docked_at"] == -1 and advance > 1200.0:
                self.result["normal_rate_departure_m"] = round(advance / 100, 2)
                self.stage = "movement"
                a.set_audit_rate(170)
        elif self.stage == "movement":
            if q["visits"][1] == 1 and q["docked_at"] == 1 and not self.result.get("lock_capture"):
                a.set_audit_rate(0)
                self.lock_anchor = pt(a.passenger_anchor())
                self.camera_at(w, "lock", tuple(x + d for x, d in zip(self.lock_anchor, (10, 60, 160))), (2300, 4700, 1750), fov=69.0)
            elif q["pass"] and q["docked_at"] == 2:
                a.set_audit_rate(0)
                cx, cy, z = self.data["yard_centre_cm"]
                yaw = math.radians(self.data["yaw_deg"])
                self.camera_at(w, "yard", (cx + 600 * math.cos(yaw), cy + 600 * math.sin(yaw), z + 205), (-3650, 4900, 2700))
        elif self.stage == "lock":
            if self.frame >= 65 and (self.pending or self.rail_ground(w, "lock", self.lock_anchor)):
                if self.screenshot(w, "02_passenger_at_lock"):
                    self.result["lock_capture"] = True
                    self.stage = "movement"
                    a.set_audit_rate(170)
        elif self.stage == "yard":
            if self.frame < 65:
                return
            deck, ramp, crane, cargo = (self.find(w, label) for label in ("YardDeck", "YardRamp", "HandCrane", "DeliveredPeat"))
            if not all((deck, ramp, crane, cargo)) or (self.pending is None and not self.rail_ground(w, "yard", self.data["delivery_rail_cm"])):
                return
            if cargo.get_editor_property("hidden"):
                raise RuntimeError("Freight arrived but the unloading art is still hidden")
            self.result["streamed_yard_actors"] = [o.get_actor_label() for o in (deck, ramp, crane, cargo)]
            if self.screenshot(w, "03_strelka_freight_yard"):
                hx, hy = self.data["habitat_centre_xy_cm"]
                self.camera_at(w, "habitat", (hx, hy, self.data["habitat_ground_cm"] + 175), (-3160, 4330, 2470), fov=65.0)
        elif self.stage == "habitat":
            if self.frame < 65:
                return
            patch = self.find(w, "Habitat")
            if not patch:
                return
            comps = patch.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
            counts = {c.get_editor_property("static_mesh").get_name(): c.get_instance_count() for c in comps}
            if sorted(counts.values()) != sorted(self.data["habitat_instances"].values()):
                raise RuntimeError(f"Wrong runtime HISM instance counts: {counts}")
            self.result["streamed_habitat"] = counts
            if self.screenshot(w, "04_e09_heath_edge"):
                if len({p["sha256"] for p in self.files}) != 4:
                    raise RuntimeError("Photographs are not distinct")
                if not self.result.get("lock_capture") or q["visits"] != [2, 2, 2]:
                    raise RuntimeError("A stop was missed")
                self.stop()


def run():
    _, levels, _, _ = build.cradle.open_production()
    with (build.SAVED / "Reports/e09_pilot_build.json").open(encoding="utf-8") as f:
        data = json.load(f)
    build.near_actors(build.descriptors(), data["yard_centre_cm"])
    editor_actors = build.base.actors.get_all_level_actors()
    build.cradle.unique(editor_actors, "E09_Pilot_Dispatch", u.HoeE09RailPilot)
    saved = saved_checks(editor_actors)
    photo_name = os.environ.get("HOE_E09_PHOTOS", "e09_rail_pilot_20261210")
    report_name = os.environ.get("HOE_E09_VERIFY", "e09_pilot_runtime.json")
    if any(Path(n).name != n or n in (".", "..") for n in (photo_name, report_name)):
        raise RuntimeError("Names only")
    photos = build.SAVED / "Photos" / photo_name
    result = build.SAVED / "Reports" / report_name
    if result.exists():
        raise RuntimeError("Keep the previous report")
    photos.mkdir(exist_ok=False)
    camera = build.base.actors.spawn_actor_from_class(u.CameraActor, u.Vector(*data["yard_centre_cm"]))
    camera.set_editor_property("tags", [QA_TAG])
    camera.set_editor_property("is_spatially_loaded", False)
    return QA(levels, data, photos, result, saved)


if __name__ == "__main__":
    try:
        job = run()
    except Exception as error:
        u.log_error("[E09-PIE] Failed before play: " + str(error))
        u.SystemLibrary.quit_editor()
        raise
