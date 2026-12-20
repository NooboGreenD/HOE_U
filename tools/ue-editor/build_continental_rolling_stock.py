#!/usr/bin/env python3
"""Create the eight distinct ordinary-service car bodies without touching legacy cars."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE)]
import build_e09_rail_pilot as local  # noqa: E402
import build_kit_meshes as kit  # noqa: E402

base = local.base
OUT = ROOT / "HOE/Saved/HoeContinentalRollingStock.json"


def passenger(seed, wall, windows, kind):
    m = kit.Mesh(seed)
    local.underframe(m)
    for side in (-1, 1):
        y = side * 252
        holes = [(-655, -455, 110, 336), (455, 655, 110, 336)]
        holes += [(x - w / 2, x + w / 2, 211, 311) for x, w in windows]
        kit.slab_wall(m, wall, -800, 800, y, 110, 344, holes)
        for x, w in windows:
            kit.window_x(m, x, y, 261, w, 100, side, "PaintCream", True)
        for x in (-655, -455, 455, 655):
            m.box("Timber", (x, y, 223), (9, 25, 226))
        for x0, x1 in ((-800, -655), (-455, 455), (655, 800)):
            m.box("Brass", ((x0 + x1) * 0.5, side * 264, 190), (x1 - x0, 4, 6))
        for x in (-555, 555):
            m.box("FreshWood", (x, side * 280, 84), (184, 47, 9))
    for x in (-792, 792):
        m.box(wall, (x, 0, 227), (16, 496, 234))
    kit.arch_roof(m, "BlackMetal", -819, 819, 267, 344, 34)
    if kind == "economy":
        for side in (-1, 1):
            for x in (-340, -110, 110, 340):
                m.box("CabWood", (x, side * 163, 151), (76, 110, 14))
                m.box("CabWood", (x - 34, side * 163, 182), (8, 110, 64))
        for x in (-365, 0, 365):
            m.tube("Brass", (x, 0, 374), (x, 0, 394), 14, 18, 10)
    elif kind == "restaurant":
        for side in (-1, 1):
            for x in (-330, 0, 330):
                m.box("CabWood", (x, side * 135, 188), (115, 90, 10))
                m.box("Brass", (x, side * 135, 148), (10, 10, 76))
                for dx in (-88, 88):
                    m.box("PaintRust", (x + dx, side * 135, 148), (50, 62, 12))
                    m.box("PaintRust", (x + dx, side * 158, 177), (50, 8, 58))
        m.box("BlackMetal", (-650, 0, 398), (95, 95, 65))
        m.tube("BlackMetal", (-650, 0, 415), (-650, 0, 500), 25, 22, 12)
        for x in (-250, 0, 250):
            m.tube("Brass", (x, 0, 374), (x, 0, 404), 18, 22, 12)
    elif kind == "coupe":
        for x in (-480, -160, 160, 480):
            m.box("CabWood", (x, 55, 225), (10, 380, 230))
        for side in (-1, 1):
            for x in (-560, -240, 80, 400):
                m.box("PaintTeal", (x, side * 170, 153), (160, 95, 18))
                m.box("FreshWood", (x, side * 200, 190), (160, 18, 65))
        for x in (-320, 0, 320):
            m.tube("Brass", (x, 0, 374), (x, 0, 390), 11, 15, 10)
    elif kind == "sv":
        for x in (-350, 350):
            m.box("CabWood", (x, 45, 225), (12, 400, 230))
        for side in (-1, 1):
            for x in (-510, 0, 510):
                m.box("PaintCream", (x, side * 165, 153), (190, 120, 20))
                m.box("Brass", (x, side * 214, 190), (190, 8, 65))
            m.box("Brass", (0, side * 265, 324), (900, 5, 9))
        for x in (-510, 0, 510):
            m.box("Brass", (x, 0, 384), (70, 34, 14))
    return m


def mail_car():
    m = kit.Mesh(940)
    local.underframe(m)
    for side in (-1, 1):
        y = side * 252
        holes = [(-610, -420, 110, 322), (420, 610, 110, 322), (-80, 80, 242, 275)]
        kit.slab_wall(m, "PaintCream", -800, 800, y, 110, 352, holes)
        for x in (-515, 515):
            m.box("PaintRust", (x, y, 218), (185, 20, 215))
            m.box("Brass", (x, side * 267, 245), (120, 5, 8))
        m.box("BlackMetal", (0, y, 258), (160, 8, 33))
        m.box("Brass", (0, side * 264, 301), (280, 5, 12))
    for x in (-792, 792):
        m.box("PaintCream", (x, 0, 231), (16, 496, 242))
    kit.arch_roof(m, "BlackMetal", -819, 819, 267, 352, 30)
    for x in (-360, 0, 360):
        for y in (-120, 0, 120):
            m.box("Timber", (x, y, 145), (130, 90, 70))
    return m


def box_car():
    m = kit.Mesh(941)
    local.underframe(m)
    for side in (-1, 1):
        y = side * 252
        kit.slab_wall(m, "PaintRust", -800, 800, y, 110, 350, [(-190, 190, 110, 320)])
        for x in range(-720, 721, 120):
            m.box("Timber", (x, y, 230), (12, 22, 240))
        m.box("CabWood", (0, side * 267, 215), (370, 22, 215))
        for x in (-185, 185):
            m.box("Steel", (x, side * 282, 215), (10, 8, 225))
        m.box("Steel", (0, side * 282, 330), (520, 10, 12))
    for x in (-792, 792):
        m.box("PaintRust", (x, 0, 230), (16, 496, 240))
    kit.arch_roof(m, "BlackMetal", -819, 819, 267, 350, 32)
    return m


def gondola():
    m = kit.Mesh(942)
    local.underframe(m)
    for side in (-1, 1):
        m.box("PaintRust", (0, side * 247, 195), (1580, 18, 178))
        for x in (-730, -480, -240, 0, 240, 480, 730):
            m.box("Steel", (x, side * 260, 195), (14, 16, 185))
    for x in (-790, 790):
        m.box("PaintRust", (x, 0, 195), (20, 500, 178))
    for i in range(15):
        x = -680 + i * 97
        height = 190 + (i * 37 % 65)
        m.box("Coal", (x, 0, height), (105, 420 - (i % 3) * 35, 80 + (i % 4) * 20))
    return m


def platform():
    m = local.flatcar()
    for x, y, sx, sy, sz in ((-470, -110, 260, 190, 145), (-470, 120, 260, 170, 115), (-80, 0, 360, 250, 120), (410, -100, 300, 180, 155), (440, 130, 220, 130, 105)):
        m.box("FreshWood", (x, y, 110 + sz / 2), (sx, sy, sz))
        for dx in (-sx * 0.32, sx * 0.32):
            m.box("Steel", (x + dx, y, 110 + sz / 2), (9, sy + 5, sz + 5))
    for y in (-155, -52, 52, 155):
        m.box("Timber", (160, y, 282), (1080, 42, 42))
    return m


def build():
    old = base.MESH_DIR
    base.MESH_DIR = kit.KIT + "/Meshes"
    rows = []
    try:
        factories = {
            "SM_Kit_PassengerEconomy": lambda: passenger(950, "PaintTeal", [(-700, 85), (-350, 85), (-115, 85), (115, 85), (350, 85), (700, 85)], "economy"),
            "SM_Kit_PassengerRestaurant": lambda: passenger(951, "PaintCream", [(-690, 130), (-340, 150), (0, 150), (340, 150), (690, 130)], "restaurant"),
            "SM_Kit_PassengerCoupe": lambda: passenger(952, "PaintTeal", [(-650, 110), (-320, 110), (0, 110), (320, 110), (650, 110)], "coupe"),
            "SM_Kit_PassengerSV": lambda: passenger(953, "PaintCream", [(-590, 170), (0, 190), (590, 170)], "sv"),
            "SM_Kit_FreightMail": mail_car,
            "SM_Kit_FreightBox": box_car,
            "SM_Kit_FreightGondola": gondola,
            "SM_Kit_FreightPlatform": platform,
        }
        for name, factory in factories.items():
            path = base.MESH_DIR + "/" + name
            geom = factory()
            if not u.EditorAssetLibrary.does_asset_exist(path):
                dyn, slots = base.to_dynamic(geom)
                materials = {}
                for slot in slots:
                    directory, table = (kit.KIT + "/Materials", kit.SURFACES) if slot in kit.SURFACES else (base.MAT_DIR, base.SURFACES)
                    materials[slot] = local.asset(directory + "/" + table[slot][0])
                mesh = base.write_static_mesh(name, dyn, materials, slots, "none")
                if not mesh or not u.EditorAssetLibrary.save_loaded_asset(mesh, False):
                    raise RuntimeError("Cannot save " + name)
            mesh = u.EditorAssetLibrary.load_asset(path)
            if not mesh:
                raise RuntimeError("Missing generated mesh " + name)
            bounds = mesh.get_bounding_box()
            lo, hi = bounds.get_editor_property("min"), bounds.get_editor_property("max")
            rows.append({"name": name, "path": path, "triangles": sum(len(p[3]) for p in geom.parts.values()),
                         "size_cm": [hi.x - lo.x, hi.y - lo.y, hi.z - lo.z]})
    finally:
        base.MESH_DIR = old
    report = {"status": "built", "count": len(rows), "meshes": rows, "legacy_meshes_modified": False}
    with OUT.open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    u.log("HOE_CONTINENTAL_ROLLING_STOCK " + json.dumps({"count": len(rows)}))


if __name__ == "__main__":
    build()
