#!/usr/bin/env python3
"""Walk a mountain approach using the real Windows W key in client PIE.

The post-tick driver only steers the PlayerController toward successive saved
waypoints and records the actual capsule. No location assignment, teleport,
anti-cheat bypass or direct movement-component injection is used.
"""
import ctypes
import json
import math
import sys
import time
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"


def xy(loc):
    return (float(loc.x), float(loc.y))


def main():
    if len(sys.argv) < 2:
        raise RuntimeError("Usage: walk_mountain_route.py EF_E01B")
    code = sys.argv[1]
    if code not in ("EF_E01B", "EF_E02B", "EF_E03B"):
        raise RuntimeError("Unknown mountain route: " + code)
    source = json.loads((SAVED / "HoeEastSettlementPlan.json").read_text(encoding="utf-8"))
    row = next(r for r in source["plans"] if r["code"] == code)
    route = row["engineering"]["approach"]
    reverse = len(sys.argv) > 2 and sys.argv[2].lower() == "reverse"
    points = list(reversed(route["points"])) if reverse else route["points"]
    angle, flip, origin = row["angle"], row["flip"], row["origin"]
    c, s = math.cos(angle), math.sin(angle)

    def to_world(point):
        u0, v = point[:2]
        v *= flip
        return (origin[0] + 100 * (u0 * c - v * s), origin[1] + 100 * (u0 * s + v * c), point[2])

    waypoints = [to_world(q) for q in points[1:]]
    job = WalkJob(code + ("_reverse" if reverse else ""), waypoints)
    globals()["_mountain_walk_job"] = job
    job.handle = u.register_slate_post_tick_callback(job.tick)
    u.log("HOE_MOUNTAIN_WALK_BEGIN " + code)


class WalkJob:
    def __init__(self, code, waypoints):
        self.code = code
        self.waypoints = waypoints
        self.index = 0
        self.started = time.monotonic()
        self.last_change = self.started
        self.best = float("inf")
        self.frames = 0
        self.samples = []
        self.visits = []
        self.done = False
        self.start_location = None
        self.last_sample = 0.0
        self.handle = None
        self.world_path = None
        self.locally_controlled = False
        self.key_down = False
        self.output = SAVED / ("HoeMountainWalk_" + code + ".json")

    def finish(self, status, reason, pawn=None):
        if self.done:
            return
        self.done = True
        result = {"status": status, "code": self.code, "reason": reason,
                  "elapsed_real_seconds": time.monotonic() - self.started,
                  "waypoints_reached": self.index, "waypoints_total": len(self.waypoints),
                  "visited": self.visits, "samples": self.samples,
                  "actual_start_cm": self.start_location,
                  "actual_end_cm": list(xy(pawn.get_actor_location())) + [pawn.get_actor_location().z] if pawn else None,
                  "world": self.world_path, "locally_controlled": self.locally_controlled,
                  "movement_mode": "Physical W key + PlayerController steering; no teleport or location assignment"}
        if self.key_down:
            ctypes.windll.user32.keybd_event(0x57, 0, 2, 0)
            self.key_down = False
        self.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if self.handle is not None:
            u.unregister_slate_post_tick_callback(self.handle)
        log = u.log if status == "passed" else u.log_error
        log("HOE_MOUNTAIN_WALK " + json.dumps({"code": self.code, "status": status, "reason": reason,
             "reached": self.index, "total": len(self.waypoints)}, ensure_ascii=False))

    def tick(self, _dt):
        if self.done:
            return
        try:
            server_world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
            if not server_world:
                if time.monotonic() - self.started > 90:
                    self.finish("failed", "PIE world did not appear after 90 seconds")
                return
            # In this listen-server PIE the editor returns UEDPIE_0 (authority).
            # Resolve its already-running UEDPIE_1 client; never synthesize a
            # movement result on the non-locally-controlled server Character.
            client_path = server_world.get_path_name().replace("UEDPIE_0_", "UEDPIE_1_", 1)
            world = u.find_object(None, client_path)
            pawn = u.GameplayStatics.get_player_character(world, 0) if world else None
            if pawn is None or not pawn.is_locally_controlled():
                if time.monotonic() - self.started > 90:
                    self.finish("failed", "No locally controlled client Character after 90 seconds")
                return
            self.world_path = world.get_path_name()
            self.locally_controlled = True
            controller = u.GameplayStatics.get_player_controller(world, 0)
            self.frames += 1
            if self.start_location is None:
                self.start_location = list(xy(pawn.get_actor_location())) + [pawn.get_actor_location().z]
                return
            # Allow world partition, floor collision and initial falling to settle.
            if time.monotonic() - self.started < 12:
                return
            now = time.monotonic()
            pos = pawn.get_actor_location()
            target = self.waypoints[self.index]
            dx, dy = target[0] - pos.x, target[1] - pos.y
            distance = math.hypot(dx, dy)
            if distance < 55.0:
                self.visits.append({"index": self.index + 1, "target": list(target),
                                    "actual": [pos.x, pos.y, pos.z], "seconds": now - self.started})
                self.index += 1
                self.best = float("inf")
                self.last_change = now
                u.log("HOE_MOUNTAIN_WALK_POINT %s %d/%d" % (self.code, self.index, len(self.waypoints)))
                if self.index == len(self.waypoints):
                    self.finish("passed", "Entire route traversed by Character movement", pawn)
                    return
                target = self.waypoints[self.index]
                dx, dy = target[0] - pos.x, target[1] - pos.y
                distance = math.hypot(dx, dy)
            if distance < self.best - 5.0:
                self.best = distance
                self.last_change = now
            if now - self.last_change > 22.0:
                self.finish("failed", "No horizontal progress toward waypoint %d for 22 s; distance %.1f cm" %
                            (self.index + 1, distance), pawn)
                return
            if now - self.started > 720.0:
                self.finish("failed", "Route exceeded twelve-minute QA limit", pawn)
                return
            if now - self.last_sample >= 2.0:
                movement = pawn.get_movement_component()
                self.samples.append({"seconds": now - self.started, "position": [pos.x, pos.y, pos.z],
                                     "target_index": self.index + 1, "distance_cm": distance,
                                     "velocity": [movement.velocity.x, movement.velocity.y, movement.velocity.z],
                                     "input": [movement.get_pending_input_vector().x, movement.get_pending_input_vector().y,
                                               movement.get_pending_input_vector().z],
                                     "is_falling": movement.is_falling(),
                                     "w_physical": bool(ctypes.windll.user32.GetAsyncKeyState(0x57) & 0x8000),
                                     "control_yaw": controller.get_control_rotation().yaw,
                                     "pawn_yaw": pawn.get_actor_rotation().yaw})
                self.last_sample = now
            yaw = math.degrees(math.atan2(dy, dx))
            controller.set_control_rotation(u.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
            if not self.key_down:
                # Slate does not expose the SceneViewport as a text widget. Focus
                # its visible game area, then use the same physical W key as a player.
                mouse = ctypes.windll.user32
                mouse.SetCursorPos(750, 400)
                mouse.mouse_event(2, 0, 0, 0, 0)
                mouse.mouse_event(4, 0, 0, 0, 0)
                mouse.keybd_event(0x57, 0, 0, 0)
                self.key_down = True
                u.log("HOE_MOUNTAIN_WALK_KEYBOARD W down")
        except Exception as exc:
            self.finish("failed", repr(exc))


if __name__ == "__main__":
    main()
