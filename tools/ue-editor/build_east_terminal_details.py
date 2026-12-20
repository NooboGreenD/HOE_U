#!/usr/bin/env python3
"""Canonical local details for E01–E03 stations; no legacy mesh is overwritten."""
import json
import math
import sys
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE)]
import build_continental_rolling_stock as rolling  # noqa: E402
import build_kit_meshes as kit  # noqa: E402
import build_west_settlements as town  # noqa: E402
import ember_meshes as em  # noqa: E402
import pomor_meshes as pm  # noqa: E402
import station_meshes as stm  # noqa: E402
import west_meshes as wm  # noqa: E402

base = rolling.base
MESHES = kit.KIT + "/Meshes"
DETAILS = {
    "SM_Kit_EastSnowGallery": "snow_gallery",
    "SM_Kit_EastGateArch": "gate_arch",
    "SM_Kit_EastRepairGantry": "repair_gantry",
    "SM_Kit_EastParadePortico": "parade_portico",
    "SM_Kit_EastTelegraphTower": "telegraph_tower",
}


def snow_gallery():
    """A 12 m avalanche/snow gallery with a clear 8.4 m rail bore."""
    m = kit.Mesh(1201)
    for x in (-540, -180, 180, 540):
        for y in (-480, 480):
            m.box("Stone", (x, y, 280), (100, 150, 560))
            m.box("Stone", (x, y, 22), (150, 200, 44))
    for y in (-480, 480):
        m.box("Stone", (0, y, 580), (1200, 150, 90))
        for x in (-360, 0, 360):
            m.box("Timber", (x, y * 0.92, 480), (22, 24, 210))
    em.roof(m, 1280, 1160, 620, 210, 26, "Tar", (0, 0, 0), 0)
    for x in range(-560, 561, 80):
        m.box("Lime", (x, 0, 829), (76, 1060, 14))
    return m


def gate_arch():
    """Fortress gate cross-section: X follows the rails, Y crosses them."""
    m = kit.Mesh(1202)
    for side in (-1, 1):
        m.box("Stone", (0, side * 720, 360), (720, 390, 720))
        m.box("Stone", (0, side * 495, 650), (720, 90, 170))
        for x in (-270, 270):
            m.box("Stone", (x, side * 720, 760), (90, 430, 90))
    m.box("Stone", (0, 0, 790), (720, 1570, 220))
    m.box("Brick", (0, 0, 935), (760, 1660, 70))
    m.box("Brass", (-366, 0, 795), (8, 260, 110))
    m.box("BlackMetal", (-372, 0, 795), (5, 190, 75))
    return m


def repair_gantry():
    """Open 18 x 10 m repair shed with a visible overhead crane beam."""
    m = kit.Mesh(1203)
    for x in (-800, 0, 800):
        for y in (-430, 430):
            m.box("Brick", (x, y, 45), (150, 150, 90))
            m.tube("BlackMetal", (x, y, 80), (x, y, 650), 19, 16, 8)
        m.tube("BlackMetal", (x, -430, 610), (x, 430, 610), 18, 18, 8)
    for y in (-430, 430):
        m.tube("BlackMetal", (-850, y, 620), (850, y, 620), 20, 20, 8)
    em.roof(m, 1900, 1120, 670, 190, 22, "Tar", (0, 0, 0), 0)
    m.box("PaintRust", (0, 0, 585), (1600, 45, 58))
    m.box("Brass", (180, 0, 540), (110, 100, 65))
    m.tube("BlackMetal", (180, 0, 515), (180, 0, 235), 5, 5, 6)
    kit.ring(m, "BlackMetal", (180, 0, 220), 35, 6, 12, "y")
    return m


def parade_portico():
    """A symmetrical six-column station portico, 16 m wide, facing local +X."""
    m = kit.Mesh(1204)
    m.box("Stone", (0, 0, 18), (430, 1700, 36))
    for y in (-700, -420, -140, 140, 420, 700):
        m.tube("Lime", (40, y, 36), (40, y, 530), 27, 23, 12)
        m.box("Brass", (40, y, 515), (76, 76, 24))
    m.box("Lime", (35, 0, 555), (260, 1710, 65))
    em.roof(m, 330, 1800, 590, 250, 20, "Tar", (20, 0, 0), 90)
    kit.ring(m, "Brass", (-164, 0, 650), 72, 9, 20, "x")
    return m


def telegraph_tower():
    """Stone optical-telegraph tower with a black shutter and exterior stair landings."""
    m = kit.Mesh(1205)
    m.box("Stone", (0, 0, 35), (720, 720, 70))
    for side in (-1, 1):
        m.box("Stone", (side * 275, 0, 620), (90, 620, 1180))
        m.box("Stone", (0, side * 275, 620), (620, 90, 1180))
    for z in (240, 600, 980, 1240):
        m.box("Stone", (0, 0, z), (690, 690, 45))
    for k in range(22):
        m.box("Timber", (365, -260 + (k % 11) * 52, 95 + k * 52), (180, 52, 18))
    for side in (-1, 1):
        m.box("BlackMetal", (side * 160, -330, 1450), (290, 36, 310))
        m.box("Brass", (side * 160, -354, 1450), (250, 8, 12))
    m.tube("BlackMetal", (0, 0, 1220), (0, 0, 1770), 10, 7, 8)
    m.box("Tar", (0, 0, 1265), (760, 760, 30))
    return m


def build_meshes():
    factories = {"snow_gallery": snow_gallery, "gate_arch": gate_arch,
                 "repair_gantry": repair_gantry, "parade_portico": parade_portico,
                 "telegraph_tower": telegraph_tower}
    rows = []
    old = base.MESH_DIR
    base.MESH_DIR = MESHES
    try:
        for name, key in DETAILS.items():
            path = MESHES + "/" + name
            geom = factories[key]()
            if not u.EditorAssetLibrary.does_asset_exist(path):
                dyn, slots = base.to_dynamic(geom)
                materials = {}
                for slot in slots:
                    if slot in kit.SURFACES:
                        directory, table = kit.KIT + "/Materials", kit.SURFACES
                    elif slot in wm.SURFACES:
                        directory, table = wm.ROOT + "/Materials", wm.SURFACES
                    else:
                        directory, table = base.MAT_DIR, base.SURFACES
                    if slot not in table:
                        raise RuntimeError("No material for terminal detail slot " + slot)
                    materials[slot] = u.EditorAssetLibrary.load_asset(directory + "/" + table[slot][0])
                mesh = base.write_static_mesh(name, dyn, materials, slots, "complex")
                if not mesh or not u.EditorAssetLibrary.save_loaded_asset(mesh, False):
                    raise RuntimeError("Cannot save " + name)
            mesh = u.EditorAssetLibrary.load_asset(path)
            if not mesh:
                raise RuntimeError("Missing terminal detail " + name)
            rows.append({"name": name, "path": path, "triangles": sum(len(p[3]) for p in geom.parts.values())})
    finally:
        base.MESH_DIR = old
    return rows


def dress(plan, dock_z, ground, own):
    """Place only the canonical features of the current E01–E03 plan."""
    if plan.code not in {"EF_E01A", "EF_E01B", "EF_E02A", "EF_E02B", "EF_E03A", "EF_E03B"}:
        return []
    placed = []

    def put(kind, u0, v0, yaw=0.0, z=None, scale=1.0):
        path = MESHES + "/SM_Kit_East" + kind
        mesh = u.EditorAssetLibrary.load_asset(path)
        if mesh is None:
            raise RuntimeError("Missing canonical mesh " + path)
        x, y = plan.to_ue(u0, v0)
        prefix = "%s_Canonical%s" % (plan.code, kind)
        label = "%s_%02d" % (prefix, 1 + sum(item.startswith(prefix) for item in placed))
        a = own(base.place_mesh(mesh, label, "", (x, y, ground(x, y) if z is None else z), plan.yaw(yaw)), plan.code)
        a.set_actor_scale3d(u.Vector(scale, scale, scale))
        placed.append(label)
        return a

    def existing(kind, u0, v0, yaw=0.0):
        path = town.PATHS[kind]
        mesh = u.EditorAssetLibrary.load_asset(path)
        if mesh is None:
            raise RuntimeError("Missing existing canonical prop " + kind)
        x, y = plan.to_ue(u0, v0)
        prefix = "%s_Canonical%s" % (plan.code, kind)
        label = "%s_%02d" % (prefix, 1 + sum(item.startswith(prefix) for item in placed))
        a = own(base.place_mesh(mesh, label, "", (x, y, ground(x, y)), plan.yaw(yaw)), plan.code)
        placed.append(label)
        return a

    if plan.code == "EF_E01A":
        put("SnowGallery", -127, -5.45)
        existing("EngineShed", 92, 74, 180)
        existing("TallCrane", 92, 25, 0)
        existing("Warehouse", 120, 50, 90)
    elif plan.code == "EF_E01B":
        put("SnowGallery", -105, -5.45)
        put("SnowGallery", 58, -5.45)
        existing("LogRamp", 35, 56, 90)
    elif plan.code == "EF_E02A":
        put("GateArch", -105, -5.45)
        put("GateArch", 105, -5.45)
        existing("TollBooth", -78, 15, 90)
        existing("TollBooth", 78, 15, -90)
        existing("Banner", 0, 65, 0)
    elif plan.code == "EF_E02B":
        put("RepairGantry", 50, 62, 90)
        existing("LogRamp", 50, 56, 90)
        existing("SteamTractor", 65, 65, 0)
    elif plan.code == "EF_E03A":
        put("ParadePortico", -52, 10.8, -90)
        for u0 in (-20, 0, 20):
            existing("Banner", u0, 53, 0)
    elif plan.code == "EF_E03B":
        put("TelegraphTower", 38, 42)
        put("SnowGallery", -105, -5.45)
        existing("WaterCrane", 12, 3, 0)
    return placed


def main():
    rows = build_meshes()
    report = {"status": "built", "count": len(rows), "meshes": rows,
              "legacy_meshes_modified": False, "placed_in_world": False}
    (SAVED / "HoeEastTerminalDetails.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HOE_EAST_TERMINAL_DETAILS " + json.dumps({"count": len(rows)}))


if __name__ == "__main__":
    main()
