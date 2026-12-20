#!/usr/bin/env python3
"""Фотоотчёт карты Province_West: камера-захват снимает заданные виды в PNG (docs/46 §4).

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecCmds="py .../photo_spots.py" -RenderOffscreen -SCCProvider=None -unattended   (нужна видеокарта: -ExecCmds, а не -ExecutePythonScript)
HOE_PHOTO_SET: набор видов (cradle — набросок Колыбели), HOE_PHOTO_MAP: карта для изолированного QA (по умолчанию Province_West), HOE_PHOTO_OUT: папка снимков.
Карта грузится целиком, свет и туман те же, что в игре; персонажей и того, что ставит игра при запуске, на снимках нет.
"""
import math
import os
import sys

import unreal as U  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_west_nature as nature  # noqa: E402
import west_terrain as wt  # noqa: E402

W, H = 1600, 900
WARM, SETTLE = 60, 90           # кадров до первого снимка и на каждый вид: тени, туман и подгрузка
SET = os.environ.get("HOE_PHOTO_SET", "cradle")
OUT = os.environ.get("HOE_PHOTO_OUT") or os.path.join(U.Paths.convert_relative_path_to_full(U.Paths.project_saved_dir()), "Photos", SET)


def look(at, to):
    dx, dy, dz = (b - a for a, b in zip(at, to))
    return math.degrees(math.atan2(dz, math.hypot(dx, dy))), math.degrees(math.atan2(dy, dx))


def cradle_spots():
    """(имя, камера, цель, угол обзора). Высоты в метрах над морем."""
    import cradle_sketch as cs
    s = cs.Sketch()
    sea = wt.SEA

    def up(q, m):
        return (q[0], q[1], sea + m * 100.0)
    mid = (s.x0 + s.size[0] / 2, s.y0 + s.size[1] / 2)
    st = {x["name"]: x["at"] for x in s.stations}
    spots = [
        ("00_cradle_from_space", up((mid[0], mid[1] + 1), 62000), up(mid, 0), 70),
        ("01_cradle_from_west", up((s.x0 - 15e5, mid[1] + 4e5), 9000), up((mid[0] + 5e5, mid[1]), 0), 60),
        ("02_cradle_from_south", up((mid[0] - 3e5, s.y0 + s.size[1] + 12e5), 7000), up((mid[0], mid[1] - 5e5), 0), 60),
    ]
    for k, (name, at, back, hgt) in enumerate((
            ("Железные Врата (Валт)", None, (-60e4, 45e4), 1800), ("Окоёмская Развилка", None, (-50e4, -40e4), 1500), ("Хладоморск", None, (40e4, 50e4), 2500),
            ("«Перекрест»", None, (-45e4, 45e4), 1500), ("«Ветряной Редут»", None, (40e4, 45e4), 1200), ("Рудная станция", None, (-40e4, -40e4), 2200),
            ("Житоград", None, (45e4, -40e4), 1300), ("Устьяр", None, (-45e4, -35e4), 1400))):
        q = st[name]
        spots.append(("%02d_%s" % (k + 3, cs_name(name)), up((q[0] + back[0], q[1] + back[1]), hgt), up(q, 100), 60))
    q = st["Окоёмская Развилка"]
    spots.append(("11_rail_close", up((q[0] - 18000, q[1] + 26000), 300), up(q, 90), 55))      # путь у Развилки вблизи
    return spots


def cradle_seam_spots():
    """Close views of four land-to-land E09 province-mask transitions."""
    import cradle_sketch as cs
    import east_terrain as et

    terrain = et.Terrain()
    g = terrain.grid
    sketch = cs.Sketch((g.x0, g.y0, g.x0 + g.size[0], g.y0 + g.size[1]))
    width, height = sketch.gw, sketch.gh
    e09_cells = [k for k, code in enumerate(sketch.code) if code == "E09"]
    if not e09_cells:
        raise RuntimeError("E09 mask is absent from the continuity-test footprint")
    center_x = sketch.x0 + (sum(k % width for k in e09_cells) / len(e09_cells)) * cs.STEP
    center_y = sketch.y0 + (sum(k // width for k in e09_cells) / len(e09_cells)) * cs.STEP

    candidates = []
    for j in range(height):
        for i in range(width):
            inside = j * width + i
            if sketch.code[inside] != "E09" or sketch.coast[inside] <= 2:
                continue
            for ni, nj in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if not (0 <= ni < width and 0 <= nj < height):
                    continue
                outside = nj * width + ni
                if sketch.code[outside] in (None, "E09") or sketch.coast[outside] <= 2:
                    continue
                x0, y0 = sketch.x0 + i * cs.STEP, sketch.y0 + j * cs.STEP
                x1, y1 = sketch.x0 + ni * cs.STEP, sketch.y0 + nj * cs.STEP
                candidates.append((inside, outside, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0))
    if not candidates:
        raise RuntimeError("No land-to-land E09 seam samples are available for screenshots")

    chosen, spots = set(), []
    for name, dx, dy in (("east", 1, 0), ("west", -1, 0), ("north", 0, 1), ("south", 0, -1)):
        options = []
        for candidate in candidates:
            inside, outside, x, y, nx, ny = candidate
            if (inside, outside) in chosen:
                continue
            vx, vy = x - center_x, y - center_y
            length = math.hypot(vx, vy) or 1.0
            along = (vx * dx + vy * dy) / length
            cross = abs(vx * dy - vy * dx) / length
            edge_clearance = min(sketch.coast[inside], sketch.coast[outside])
            options.append((along - 0.8 * cross + 0.002 * edge_clearance, candidate))
        if not options:
            break
        _, candidate = max(options, key=lambda item: item[0])
        inside, outside, x, y, nx, ny = candidate
        chosen.add((inside, outside))
        ax = sketch.x0 + (outside % width) * cs.STEP
        ay = sketch.y0 + (outside // width) * cs.STEP
        h0 = sketch.natural(x, y, inside)
        map_point = terrain.p.to_map(x, y)
        h1 = terrain.ground(x, y) if terrain.coast(*map_point) > -36.0 else et.DEPTH
        target_z = (h0 + h1) * 0.5
        normal = math.hypot(nx, ny) or 1.0
        camera = (x + nx / normal * 180000.0, y + ny / normal * 180000.0, target_z + 150000.0)
        target = (x, y, target_z)
        spots.append(("e09_seam_" + name, camera, target, 42.0))
    return spots


def cs_name(title):
    table = {"Железные Врата (Валт)": "valt", "Окоёмская Развилка": "okoem", "Хладоморск": "khladomorsk", "«Перекрест»": "perekrest", "«Ветряной Редут»": "redut",
             "Рудная станция": "kopry", "Житоград": "zhitograd", "Устьяр": "ustyar"}
    return table.get(title, "spot")


class Job:
    def __init__(self, spots):
        self.todo = list(spots)
        self.world = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
        self.rt = U.RenderingLibrary.create_render_target2d(self.world, W, H, U.TextureRenderTargetFormat.RTF_RGBA8)
        self.cam = U.get_editor_subsystem(U.EditorActorSubsystem).spawn_actor_from_class(U.SceneCapture2D, U.Vector(0, 0, 0))
        c = self.cam.capture_component2d
        for k, v in (("texture_target", self.rt), ("capture_source", U.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False),
                     ("always_persist_rendering_state", True)):     # глаз привыкает к свету, сглаживание копится от кадра к кадру
            c.set_editor_property(k, v)
        if SET == "cradle_seams":
            settings = c.get_editor_property("post_process_settings")
            manual = getattr(getattr(U, "AutoExposureMethod", None), "AEM_MANUAL", None)
            overrides = [
                ("override_auto_exposure_apply_physical_camera_exposure", True),
                ("auto_exposure_apply_physical_camera_exposure", False),
                ("override_auto_exposure_bias", True),
                ("auto_exposure_bias", 2.5),
                ("override_ambient_cubemap_intensity", True),
                ("ambient_cubemap_intensity", 0.35),
            ]
            if manual is not None:
                overrides.extend((("override_auto_exposure_method", True), ("auto_exposure_method", manual)))
            gray = U.EditorAssetLibrary.load_asset("/Engine/EngineResources/GrayLightTextureCube")
            if gray:
                overrides.extend((("override_ambient_cubemap", True), ("ambient_cubemap", gray)))
            for key, value in overrides:
                try:
                    settings.set_editor_property(key, value)
                except Exception as error:
                    U.log_warning("[PHOTO] camera post-process property %s unavailable: %s" % (key, error))
            c.set_editor_property("post_process_blend_weight", 1.0)
            c.set_editor_property("post_process_settings", settings)
        self.frame, self.wait, self.name = 0, 0, None

    def start(self):
        self.name, at, to, fov = self.todo.pop(0)
        pitch, yaw = look(at, to)
        self.cam.capture_component2d.set_editor_property("fov_angle", fov)
        self.cam.set_actor_location_and_rotation(U.Vector(*at), U.Rotator(roll=0, pitch=pitch, yaw=yaw), False, False)
        self.wait = SETTLE

    def shoot(self):
        U.RenderingLibrary.export_render_target(self.world, self.rt, OUT, self.name + ".png")
        self.name = None

    def tick(self, _):
        self.frame += 1
        if self.frame < WARM:
            return
        try:
            if self.name is None:
                if not self.todo:
                    U.log("[PHOTO] готово: %s" % OUT)
                    U.unregister_slate_post_tick_callback(self.handle)
                    U.SystemLibrary.quit_editor()
                    return
                self.start()
            elif self.wait > 0:
                self.wait -= 1
                self.cam.capture_component2d.capture_scene()
            else:
                self.shoot()
        except Exception as e:  # иначе редактор без окна останется висеть
            U.log_error("[PHOTO] %s: %s" % (self.name, e))
            U.unregister_slate_post_tick_callback(self.handle)
            U.SystemLibrary.quit_editor()


os.makedirs(OUT, exist_ok=True)
MAP_PATH = os.environ.get("HOE_PHOTO_MAP")
if MAP_PATH:
    levels = U.get_editor_subsystem(U.LevelEditorSubsystem)
    if not levels.load_level(MAP_PATH):
        raise RuntimeError("не открыта карта фото-QA: " + MAP_PATH)
else:
    nature.open_map()
job = Job({"cradle": cradle_spots, "cradle_seams": cradle_seam_spots}[SET]())
job.handle = U.register_slate_post_tick_callback(job.tick)
