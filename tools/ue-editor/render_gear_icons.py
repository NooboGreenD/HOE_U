"""Значки экипировки для окон инвентаря и верстака и картинки транспорта для проката: снимает модели на прозрачный фон.

Запуск (нужна видеокарта, поэтому -ExecCmds, а не -ExecutePythonScript):
  HOE_ICON_DIR=<папка> UnrealEditor-Cmd.exe HOE.uproject -ExecCmds="py .../render_gear_icons.py" -RenderOffscreen -unattended
Получаются T_UI_Gear_<Look>.png и T_UI_Mount_<код>.png, в проект их переносит import_ui_textures.py с HOE_UI_READY.
"""
import os
import sys

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ui"))
import make_ui_textures as ui  # noqa: E402

OUT = os.environ["HOE_ICON_DIR"]
ONLY = os.environ.get("HOE_ICON_ONLY", "").split()
ART = "/Game/HOE/Art/Character/"
MOUNTS = ("Horse", "Stag", "Motor", "Flyer")
BIG, SIZE = 512, 256
WARM, SETTLE = 90, 16
PAIRED = ("Wraps", "Sleeves", "Gloves", "Gauntlets")

U = unreal
actors = U.get_editor_subsystem(U.EditorActorSubsystem)


def spawn(cls, loc=(0, 0, 0), rot=(0, 0, 0)):
    return actors.spawn_actor_from_class(cls, U.Vector(*loc), U.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))


def sun(pitch, yaw, power):
    c = spawn(U.DirectionalLight, (0, 0, 500), (0, pitch, yaw)).light_component
    c.set_mobility(U.ComponentMobility.MOVABLE)
    c.set_intensity(power)


def scene():
    U.get_editor_subsystem(U.LevelEditorSubsystem).new_level("/Game/Icons_%d" % os.getpid())
    sun(-40, -60, 5.0)
    sun(-15, -140, 2.0)
    sky = spawn(U.SkyLight, (0, 0, 300)).light_component
    sky.set_mobility(U.ComponentMobility.MOVABLE)
    sky.set_editor_property("source_type", U.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    sky.set_editor_property("cubemap", U.load_asset("/Engine/EngineResources/GrayLightTextureCube") or U.load_asset("/Engine/MapTemplates/Sky/DaylightAmbientCubemap"))
    sky.set_intensity(2.0)


def items():
    for name in MOUNTS:
        yield "Mount_" + name, "/Game/HOE/Art/Kit/Meshes/SM_Kit_%sShow" % name, True
    for path in sorted(U.EditorAssetLibrary.list_assets(ART, True)):
        name = path.split(".")[-1]
        if "Impl" in name:  # у парных имплантов значок один, с левой стороны
            if not name.endswith("_0"):
                yield name[8:].replace("_1", ""), path, False
        elif name.startswith("SK_Gear_") and name != "SK_Gear_Head":
            yield name[8:], path, False
        elif name.startswith("SM_Gear_") and name != "SM_Gear_HookClaw":
            yield name[8:], path, True


def place(path, weapon):
    if weapon:
        a = spawn(U.StaticMeshActor)
        c = a.static_mesh_component
        c.set_mobility(U.ComponentMobility.MOVABLE)
        c.set_static_mesh(U.load_asset(path))
        # Оружие плоской стороной к камере, та смотрит вдоль -Y.
        a.set_actor_rotation(U.Rotator(roll=0, pitch=0, yaw=32 if "_Kit_" in path else 75), False)
    else:
        back = "Spine" in path or "CoreFrame" in path
        a = spawn(U.SkeletalMeshActor, (0, 0, 0), (0, 0, 158 if back else -22))
        c = a.skeletal_mesh_component
        c.set_skinned_asset_and_update(U.load_asset(path))
    for i, slot in enumerate(c.get_material_slot_names()):
        if str(slot) == "Accent":
            c.set_material(i, U.load_asset(ART + "Materials/MI_Gear_Grade2"))
    return a, c


def tone(v):
    v = max(0.0, v) * 1.15
    v = v * (2.51 * v + 0.03) / (v * (2.43 * v + 0.59) + 0.14)
    v = min(1.0, v)
    return 255 * (12.92 * v if v < 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


class Job:
    def __init__(self):
        self.todo = [i for i in items() if not ONLY or i[0] in ONLY]
        self.world = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
        self.rt = U.RenderingLibrary.create_render_target2d(self.world, BIG, BIG, U.TextureRenderTargetFormat.RTF_RGBA16F)
        self.frame, self.wait, self.actor = 0, 0, None

    def aim(self, x, z, width, roll):
        """Камера стоит на +Y и смотрит на -Y: вправо на снимке идёт +X."""
        c = self.cam.capture_component2d
        c.set_editor_property("ortho_width", width)
        self.cam.set_actor_location_and_rotation(U.Vector(x, 400, z), U.Rotator(roll=roll, pitch=0, yaw=-90), False, False)
        self.view = (x, z, width)
        self.wait = SETTLE

    def start(self):
        self.name, path, self.weapon = self.todo.pop(0)
        self.actor, comp = place(path, self.weapon)
        self.cam = spawn(U.SceneCapture2D)
        c = self.cam.capture_component2d
        for k, v in (("texture_target", self.rt), ("capture_source", U.SceneCaptureSource.SCS_SCENE_COLOR_HDR), ("projection_type", U.CameraProjectionMode.ORTHOGRAPHIC),
                     ("primitive_render_mode", U.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST), ("capture_every_frame", False)):
            c.set_editor_property(k, v)
        c.show_only_actor_components(self.actor)
        self.step = 0
        self.aim(0, 95 if "Mount_" in self.name or not self.weapon else 40, 900 if "Flyer" in self.name else 420 if self.weapon else 230, 0)

    def read(self):
        """Альфа у этого снимка обратная: 1 там, где пусто."""
        return U.RenderingLibrary.read_render_target_raw(self.world, self.rt, False)

    def bounds(self, px):
        half = not self.weapon and self.name.endswith(PAIRED)
        x0, x1, y0, y1 = BIG, 0, BIG, 0
        for y in range(0, BIG, 2):
            row = y * BIG
            for x in range(0, BIG // 2 if half else BIG, 2):
                if px[row + x].a < 0.5:
                    x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
        return x0, x1, y0, y1

    def next(self):
        px = self.read()
        if self.step == 0:
            x0, x1, y0, y1 = self.bounds(px)
            if x1 <= x0:
                raise RuntimeError("пустой снимок " + self.name)
            x, z, width = self.view
            k = width / BIG
            w, h = (x1 - x0) * k, (y1 - y0) * k
            cx, cz = x + ((x0 + x1) / 2 - BIG / 2) * k, z - ((y0 + y1) / 2 - BIG / 2) * k
            # Длинное оружие ложится по диагонали.
            tall, wide = h > 1.6 * w, w > 1.6 * h
            roll = 0 if self.name.startswith("Mount_") else 45 if tall else -45 if wide else 0
            side = (max(w, h) * 0.74 + min(w, h) * 0.7) if roll else max(w, h)
            self.step = 1
            self.aim(cx, cz, max(side * 1.08, 14.0), roll if self.weapon else 0)
            return

        def pixel(x, y):
            r = g = b = cover = 0.0
            for j in (0, 1):
                for i in (0, 1):
                    p = px[(int(y) * 2 + j) * BIG + int(x) * 2 + i]
                    a = 1.0 - min(1.0, max(0.0, p.a))
                    r, g, b, cover = r + p.r * a, g + p.g * a, b + p.b * a, cover + a
            if cover <= 0:
                return 0, 0, 0, 0
            return tone(r / cover), tone(g / cover), tone(b / cover), cover / 4
        ui.save(os.path.join(OUT, "T_UI_%s.png" % (self.name if self.name.startswith("Mount_") else "Gear_" + self.name)), SIZE, SIZE, pixel)
        self.actor.destroy_actor()
        self.cam.destroy_actor()
        self.actor = None

    def tick(self, _):
        self.frame += 1
        if self.frame < WARM:
            return
        try:
            if self.actor is None:
                if not self.todo:
                    U.log("[ICON] готово")
                    U.unregister_slate_post_tick_callback(self.handle)
                    U.SystemLibrary.quit_editor()
                    return
                self.start()
            elif self.wait > 0:
                self.wait -= 1
                self.cam.capture_component2d.capture_scene()
            else:
                self.next()
        except Exception as e:  # Иначе редактор без окна останется висеть.
            U.log_error("[ICON] %s: %s" % (getattr(self, "name", ""), e))
            U.unregister_slate_post_tick_callback(self.handle)
            U.SystemLibrary.quit_editor()


os.makedirs(OUT, exist_ok=True)
scene()
job = Job()
job.handle = U.register_slate_post_tick_callback(job.tick)
