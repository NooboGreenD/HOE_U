"""Transient visibility test across real editor frames. Restores and never saves."""
import json
import sys
import traceback
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE), str(ROOT / "tools/world")]
import build_east_settlements as east
import build_cradle_sketch as cradle
import cradle_sketch as cs

class Probe:
    def __init__(self):
        self.world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
        if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
            raise RuntimeError("Stop PIE before mask probe")
        self.land = east.find_land()
        self.grid = cradle.grid(cs.Sketch(), production=True)
        requested_x, requested_y = 6363740.736026746, -3738503.8421867127
        self.x = self.grid.origin.x + round((requested_x - self.grid.origin.x) / self.grid.quad_cm) * self.grid.quad_cm
        self.y = self.grid.origin.y + round((requested_y - self.grid.origin.y) / self.grid.quad_cm) * self.grid.quad_cm
        self.stroke = u.HoeTrackStroke()
        self.stroke.set_editor_property("points", [u.Vector2D(self.x, self.y)])
        self.stroke.set_editor_property("half_width_cm", 1200.0)
        self.stroke.set_editor_property("strength", 1.0)
        self.points = [u.Vector2D(self.x + dx, self.y + dy) for dx, dy in ((0, 0), (-50, 0), (50, 0), (0, -50), (0, 50))]
        self.report = {"requested_xy": [requested_x, requested_y], "snapped_xy": [self.x, self.y],
                       "before": self.masks(), "before_floor": self.floor(), "frames": [], "saved": False}
        self.frame = 0
        self.handle = u.register_slate_post_tick_callback(self.tick)

    def masks(self):
        return list(u.HoeWorldBuilderLibrary.sample_landscape_visibility(self.land, self.points))

    def floor(self):
        z = u.HoeWorldBuilderLibrary.sample_saved_landscape(self.land, [self.points[0]])[0]
        result = u.SystemLibrary.line_trace_single(self.world, u.Vector(self.x, self.y, z + 200), u.Vector(self.x, self.y, z - 200),
            u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, True)
        hit = result[1] if isinstance(result, tuple) else result
        if hit is None:
            return None
        return next((a.get_actor_label() for a in hit.to_tuple() if isinstance(a, u.Actor)), None)

    def save(self):
        (SAVED / "HoeRailVisibilityFrameProbe.json").write_text(json.dumps(self.report, indent=2), encoding="utf-8")
        print(json.dumps(self.report))

    def tick(self, dt):
        try:
            self.frame += 1
            if self.frame == 1:
                self.report["changed"] = u.HoeWorldBuilderLibrary.cut_landscape_holes(self.world, self.grid, [self.stroke], False)
            if self.frame == 6:
                self.report["collision_refresh_changed"] = u.HoeWorldBuilderLibrary.cut_landscape_holes(self.world, self.grid, [self.stroke], False)
            if self.frame == 18:
                self.report["restore_collision_refresh_changed"] = u.HoeWorldBuilderLibrary.cut_landscape_holes(self.world, self.grid, [self.stroke], True)
            if 1 <= self.frame <= 12:
                self.report["frames"].append({"frame": self.frame, "masks": self.masks(), "floor": self.floor()})
            if self.frame == 12:
                self.report["after"] = self.masks()
                self.report["after_floor"] = self.floor()
                self.report["restored"] = u.HoeWorldBuilderLibrary.cut_landscape_holes(self.world, self.grid, [self.stroke], True)
            if 12 < self.frame < 24:
                self.report["frames"].append({"frame": self.frame, "masks": self.masks(), "floor": self.floor()})
            if self.frame == 24:
                self.report["final"] = self.masks()
                self.report["final_floor"] = self.floor()
                self.report["status"] = "restored_no_save"
                self.save()
                u.unregister_slate_post_tick_callback(self.handle)
        except Exception as exc:
            self.report["status"] = "failed"
            self.report["error"] = repr(exc)
            self.report["traceback"] = traceback.format_exc()
            self.save()
            u.unregister_slate_post_tick_callback(self.handle)

job = Probe()
