"""Модели запада: дуб, ель, вереск, луг, грибы низин, гавань, башня барона, застава, шпиль Капища (docs/41 §6.3, §6.4). Запускается из build_west_*.py."""
import math
import os
import sys

import unreal  # type: ignore

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_kit_meshes as kit  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402

Mesh = base.Mesh
ROOT = "/Game/HOE/Art/Environment/West"
MESH_DIR = ROOT + "/Meshes"
SURFACES = {    # слот: (материал, цвет, шероховатость, металл, свечение)
    "OakLeaf": ("MI_West_OakLeaf", (0.092, 0.108, 0.032), 0.85, 0, 0),
    "OakBark": ("MI_West_OakBark", (0.105, 0.085, 0.062), 0.95, 0, 0),
    "Heather": ("MI_West_Heather", (0.300, 0.095, 0.250), 0.90, 0, 0),
    "HeatherStem": ("MI_West_HeatherStem", (0.085, 0.078, 0.036), 0.92, 0, 0),
    "Meadow": ("MI_West_MeadowGrass", (0.150, 0.175, 0.070), 0.90, 0, 0),
    "Cap": ("MI_West_SporeCap", (0.215, 0.105, 0.045), 0.80, 0, 0),
    "Gill": ("MI_West_SporeGill", (0.330, 0.225, 0.120), 0.85, 0, 0),
    "Spruce": ("MI_West_Spruce", (0.030, 0.050, 0.030), 0.90, 0, 0),
    "WetStone": ("MI_West_WetStone", (0.098, 0.094, 0.084), 0.55, 0, 0),
    # Кожи станций (docs/23 §4)
    "Tar": ("MI_West_Tar", (0.030, 0.024, 0.021), 0.48, 0, 0),
    "GreyWood": ("MI_West_GreyWood", (0.170, 0.152, 0.125), 0.92, 0, 0),
    "Ashlar": ("MI_West_Ashlar", (0.275, 0.245, 0.190), 0.85, 0, 0),
    "Lime": ("MI_West_Lime", (0.600, 0.560, 0.470), 0.88, 0, 0),
    "Felt": ("MI_West_Felt", (0.165, 0.125, 0.070), 0.97, 0, 0),
    # Мглистое Поморье
    "Reed": ("MI_West_Reed", (0.235, 0.190, 0.115), 0.95, 0, 0),
    "Peat": ("MI_West_Peat", (0.042, 0.030, 0.023), 0.97, 0, 0),
}


def build_materials():
    out = {s: base.eal.load_asset("%s/%s" % (base.MAT_DIR, v[0])) for s, v in base.SURFACES.items()}
    out.update({s: base.eal.load_asset("%s/Materials/%s" % (kit.KIT, v[0])) for s, v in kit.SURFACES.items()})
    parent, tools = base.eal.load_asset(base.MAT_DIR + "/M_Ashwood_Surface"), unreal.AssetToolsHelpers.get_asset_tools()
    for slot, (name, rgb, rough, metal, glow) in SURFACES.items():
        path = "%s/Materials/%s" % (ROOT, name)
        mi = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else tools.create_asset(
            name, ROOT + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        base.mel.set_material_instance_parent(mi, parent)
        base.mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
        for key, value in (("Roughness", rough), ("Metallic", metal), ("EmissiveStrength", glow)):
            base.mel.set_material_instance_scalar_parameter_value(mi, key, value)
        base.mel.update_material_instance(mi)
        base.eal.save_loaded_asset(mi, False)
        out[slot] = mi
    return out


def up_normals(m, *slots):
    """Мелочь освещается как земля под ней, без чёрных травинок против солнца."""
    for s in slots:
        if s in m.parts:
            m.parts[s][1][:] = [(0.0, 0.0, 1.0)] * len(m.parts[s][1])
    return m


# ---------------------------------------------------------------------------
# Природа
# ---------------------------------------------------------------------------
def oak(seed, h, spread):
    """Старый дуб: короткий толстый ствол, кривые сучья, крона из отдельных шапок."""
    m = Mesh(seed)
    rng, r = m.rng, h * 0.036
    fork = h * 0.26
    lean = (rng.uniform(-0.04, 0.04) * h, rng.uniform(-0.04, 0.04) * h)
    m.tube("OakBark", (0, 0, -60), (lean[0] * 0.4, lean[1] * 0.4, h * 0.05), r * 1.7, r * 1.15, 9)
    m.tube("OakBark", (lean[0] * 0.4, lean[1] * 0.4, h * 0.04), (lean[0], lean[1], fork), r * 1.15, r * 0.92, 9)
    n = 6
    for k in range(n):
        a = 6.2832 * (k + rng.uniform(-0.25, 0.25)) / n
        out, z = spread * rng.uniform(0.42, 0.62), h * rng.uniform(0.46, 0.66)
        mid = (lean[0] + out * 0.5 * math.cos(a), lean[1] + out * 0.5 * math.sin(a), fork + (z - fork) * 0.42)
        end = (lean[0] + out * math.cos(a), lean[1] + out * math.sin(a), z)
        m.tube("OakBark", (lean[0], lean[1], fork - r * 0.5), mid, r * 0.62, r * 0.42, 6)
        m.tube("OakBark", mid, end, r * 0.42, r * 0.2, 5)
        m.blob("OakLeaf", (end[0], end[1], z + h * 0.06), (spread * 0.40, spread * 0.40, h * 0.145), 8, 5, 0.26)
    m.tube("OakBark", (lean[0], lean[1], fork - r * 0.4), (lean[0], lean[1], h * 0.78), r * 0.66, r * 0.25, 6)
    m.blob("OakLeaf", (lean[0], lean[1], h * 0.82), (spread * 0.46, spread * 0.46, h * 0.18), 9, 5, 0.24)
    for k in range(4):
        a = 6.2832 * (k + rng.uniform(0.2, 0.8)) / 4
        m.blob("OakLeaf", (lean[0] + spread * 0.36 * math.cos(a), lean[1] + spread * 0.36 * math.sin(a), h * 0.74), (spread * 0.32, spread * 0.32, h * 0.13), 7, 4, 0.28)
    return m


def oak_patch(seed, size, step, seg, trunk):
    """Кусок дубравы для дальнего плана."""
    m = Mesh(seed)
    rng, n = m.rng, int(size / step)
    for i in range(n * n):
        x, y = ((i % n + rng.uniform(0.15, 0.85)) / n - 0.5) * size, ((i // n + rng.uniform(0.15, 0.85)) / n - 0.5) * size
        h = rng.uniform(1250, 1900)
        if trunk:
            m.tube("OakBark", (x, y, -300), (x, y, h * 0.5), 55, 40, 4)
        m.blob("OakLeaf", (x, y, h * 0.64), (step * 0.62, step * 0.62, h * 0.36), seg, 4 if trunk else 3, 0.24)
    return m


def heather(seed, size, bushes):
    """Куртина вереска: тёмные стебли снизу, лиловые кисти сверху."""
    m = Mesh(seed)
    rng = m.rng
    for _ in range(bushes):
        a, r = rng.uniform(0, 6.2832), size * math.sqrt(rng.random())
        x, y, s = r * math.cos(a), r * math.sin(a), rng.uniform(0.75, 1.3)
        m.blob("HeatherStem", (x, y, 10 * s), (30 * s, 30 * s, 20 * s), 5, 3, 0.3)
        for _ in range(7):
            b, q, h = rng.uniform(0, 6.2832), rng.uniform(4, 28) * s, rng.uniform(34, 56) * s
            px, py = x + q * math.cos(b), y + q * math.sin(b)
            tip = (px + 7 * math.cos(b), py + 7 * math.sin(b), h)
            w = 5.5 * s
            tri = [(px - w * math.sin(b), py + w * math.cos(b), 14 * s), (px + w * math.sin(b), py - w * math.cos(b), 14 * s), tip]
            shade = rng.uniform(0.55, 1.0)
            m.face("Heather", tri, (px - 50 * math.cos(b), py - 50 * math.sin(b), 0), shade)
            m.face("Heather", tri, (px + 50 * math.cos(b), py + 50 * math.sin(b), 90), shade)
    return up_normals(m, "Heather", "HeatherStem")


def heath_patch(seed, size=900.0):
    """Лиловое пятно вереска для среднего плана: низкие бугры без отдельных кистей."""
    m = Mesh(seed)
    for _ in range(26):
        a, r = m.rng.uniform(0, 6.2832), size * 0.5 * math.sqrt(m.rng.random())
        s = m.rng.uniform(55, 110)
        m.blob("Heather" if m.rng.random() < 0.7 else "HeatherStem", (r * math.cos(a), r * math.sin(a), 2), (s, s, m.rng.uniform(24, 44)), 6, 3, 0.3)
    return up_normals(m, "Heather", "HeatherStem")


def meadow(seed=205):
    m = Mesh(seed)
    for k in range(16):
        a, r = m.rng.uniform(0, 6.28), m.rng.uniform(0, 34)
        x, y, h = r * math.cos(a), r * math.sin(a), m.rng.uniform(34, 78)
        dx, dy, px, py = math.cos(a) * h * 0.35, math.sin(a) * h * 0.35, -math.sin(a) * 2.8, math.cos(a) * 2.8
        tri, s = [(x - px, y - py, -2), (x + px, y + py, -2), (x + dx, y + dy, h)], m.rng.uniform(0.6, 1.0)
        m.face("Meadow", tri, (x + dx * 9, y + dy * 9, -h), s)
        m.face("Meadow", tri, (x - dx * 9, y - dy * 9, h * 2), s)
    return up_normals(m, "Meadow")


def cap(m, x, y, z, r, h, seg=12):
    """Шляпка гриба: выпуклый верх, пластинки снизу."""
    rings = [[(x + r * f * math.cos(6.2832 * k / seg), y + r * f * math.sin(6.2832 * k / seg), z + h * g) for k in range(seg)]
             for f, g in ((1.0, 0.0), (0.82, 0.42), (0.45, 0.8))]
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            q = (k + 1) % seg
            m.face("Cap", [a[k], a[q], b[q], b[k]], (x, y, z - h))
    for k in range(seg):
        q = (k + 1) % seg
        m.face("Cap", [rings[2][k], rings[2][q], (x, y, z + h)], (x, y, z - h))
        m.face("Gill", [rings[0][k], rings[0][q], (x, y, z + h * 0.16)], (x, y, z + h * 3), 0.55 + 0.35 * (k % 2))


def mushroom(seed, h, tiers):
    """Гриб-дерево низин: ярусы шляпок на одной ноге, по ноге светятся жилы (ref-41)."""
    m = Mesh(seed)
    r = h * 0.085
    m.tube("Gill", (0, 0, -50), (0, 0, h * 0.4), r * 1.5, r, 9)
    m.tube("Gill", (0, 0, h * 0.4), (0, 0, h), r, r * 0.6, 9)
    for k in range(tiers):
        f = k / max(1, tiers - 1)
        a = m.rng.uniform(0, 6.28)
        cap(m, r * 0.5 * math.cos(a), r * 0.5 * math.sin(a), h * (0.5 + 0.48 * f), h * (0.46 - 0.22 * f), h * 0.13)
    for k in range(5):
        a = 6.2832 * k / 5
        m.tube("Vein", (r * 1.5 * math.cos(a), r * 1.5 * math.sin(a), -20), (r * 0.98 * math.cos(a + 0.5), r * 0.98 * math.sin(a + 0.5), h * 0.42), r * 0.07, r * 0.05, 4)
    return m


def toadstools(seed=213):
    m = Mesh(seed)
    for _ in range(6):
        a, d, h = m.rng.uniform(0, 6.28), m.rng.uniform(0, 70), m.rng.uniform(28, 85)
        x, y = d * math.cos(a), d * math.sin(a)
        m.tube("Gill", (x, y, -8), (x, y, h), h * 0.12, h * 0.08, 6)
        cap(m, x, y, h * 0.9, h * 0.42, h * 0.3, 8)
    return m


# ---------------------------------------------------------------------------
# Камень и море. Верх набережной на нуле: сборка ставит её на уровень площадки.
# ---------------------------------------------------------------------------
def masonry(m, x0, x1, y, z0, z1, out, mat="WetStone", course=85.0, block=170.0, depth=26.0):
    """Ряды грубых блоков на стороне y, лицом в сторону out."""
    n, z, row = max(1, round((z1 - z0) / course)), z0, 0
    dz = (z1 - z0) / n
    for row in range(n):
        x = x0 - (block / 2 if row % 2 else 0)
        while x < x1 - 1:
            a, b = max(x, x0), min(x + block * m.rng.uniform(0.85, 1.15), x1)
            if b - a > 12:
                m.box(mat, ((a + b) / 2, y + out * m.rng.uniform(-3, 4), z0 + (row + 0.5) * dz), (b - a - 4, depth, dz - 4))
            x = b if b > a else x + block


def quay():
    """Секция набережной 12 м: X к воде, Y вдоль. Стена уходит под воду, сверху плиты и тумба."""
    m = Mesh(221)
    m.box("WetStone", (-240, 0, -640), (500, 1260, 1250))
    for row in range(8):
        for k in range(7):
            y = -630 + (k + (0.5 if row % 2 else 0)) * 190
            if y < 600:
                m.box("WetStone", (14 + m.rng.uniform(-4, 5), y + 60, -40 - row * 84), (28, 184, 79))
    for k in range(7):
        m.box("Stone", (-24, -540 + k * 180, 4), (110, 176, 26))
        for j in range(4):
            m.box("Stone", (-140 - j * 112, -540 + k * 180 + (j % 2) * 40, 0), (108, 174, 18))
    m.tube("BlackMetal", (-40, -300, 10), (-40, -300, 62), 17, 21, 10)
    m.tube("Timber", (44, 120, -700), (44, 120, 40), 15, 14, 7)
    m.tube("Timber", (44, 420, -700), (44, 420, 22), 15, 14, 7)
    for k in range(3):
        m.tube("Coal", (30, 160 + k * 70, -90 - k * 60), (34, 300 - k * 20, -720), 9, 15, 5)     # корни жил в швах
    m.tube("Vein", (36, 190, -160), (40, 250, -520), 4, 4, 4)
    return m


def mole():
    """Секция мола 12 м: двойная стена, по морской стороне парапет."""
    m = Mesh(222)
    m.box("WetStone", (0, 0, -900), (760, 1260, 1780))
    for side in (-1, 1):
        for row in range(6):
            for k in range(7):
                y = -630 + (k + (0.5 if row % 2 else 0)) * 190
                if y < 600:
                    m.box("WetStone", (side * (392 + m.rng.uniform(-4, 6)), y + 60, -50 - row * 92), (30, 184, 87))
    for k in range(7):
        for j in range(5):
            m.box("Stone", (-300 + j * 140, -540 + k * 180, -2), (136, 175, 24))
        m.box("WetStone", (-350, -540 + k * 180, 70), (70, 170, 130))
    m.tube("BlackMetal", (300, 0, 8), (300, 0, 60), 17, 21, 10)
    return m


def round_tower(m, r0, r1, z0, z1, sides=14, rows=14):
    """Круглая кладка: каждый ряд чуть повёрнут."""
    for k in range(rows):
        a, b = z0 + (z1 - z0) * k / rows, z0 + (z1 - z0) * (k + 1) / rows
        r = r0 + (r1 - r0) * k / rows
        m.tube("WetStone" if k < 3 else "Stone", (0, 0, a), (0, 0, b + 1), r + m.rng.uniform(-5, 5), r + m.rng.uniform(-7, 3), sides)


def lighthouse():
    """Маяк-жаровня на конце мола (ref-40)."""
    m = Mesh(223)
    m.tube("WetStone", (0, 0, -1800), (0, 0, 40), 460, 420, 16)
    round_tower(m, 330, 215, 40, 1500)
    m.tube("Stone", (0, 0, 1500), (0, 0, 1560), 290, 290, 14)
    kit.ring(m, "BlackMetal", (0, 0, 1650), 270, 6, 20)
    for k in range(10):
        a = 6.2832 * k / 10
        m.box("BlackMetal", (270 * math.cos(a), 270 * math.sin(a), 1605), (8, 8, 100))
        m.tube("BlackMetal", (120 * math.cos(a), 120 * math.sin(a), 1560), (170 * math.cos(a), 170 * math.sin(a), 1790), 7, 7, 5)
    m.blob("Glow", (0, 0, 1800), (130, 130, 150), 9, 5, 0.3)
    m.box("Timber", (345, 0, 150), (30, 110, 210))
    for z in (520, 900, 1250):
        m.box("Glow", (275 - z * 0.055, 0, z), (24, 34, 80))
    return m


def keep():
    """Донжон барона: 16 x 16 м, зубцы, угловая башенка, вход со ступенями на +X (ref-43)."""
    m = Mesh(224)
    h, top = 780.0, 2300.0
    m.box("Stone", (0, 0, (top - 300) / 2), (2 * h - 40, 2 * h - 40, top + 300))
    for out in (-1, 1):
        masonry(m, -h, h, out * (h - 12), -260, top, out, "Stone", 120, 230)
    for out in (-1, 1):         # те же ряды на боковых стенах
        rows = 21
        for r in range(rows):
            y = -h + (110 if r % 2 else 0)
            while y < h - 10:
                w = min(m.rng.uniform(190, 260), h - y)
                m.box("Stone", (out * (h - 12 + m.rng.uniform(-3, 4)), y + w / 2, -200 + r * 121), (26, w - 5, 116))
                y += w
    m.box("Stone", (0, 0, top + 20), (2 * h + 90, 2 * h + 90, 50))
    for s in (-1, 1):
        for k in range(8):
            q = -h + 20 + k * (2 * h - 40) / 7
            m.box("Stone", (q, s * (h + 15), top + 110), (120, 60, 150))
            m.box("Stone", (s * (h + 15), q, top + 110), (60, 120, 150))
    m.box("Stone", (-h + 190, -h + 190, top + 260), (420, 420, 520))
    m.tube("PaintRust", (-h + 190, -h + 190, top + 520), (-h + 190, -h + 190, top + 900), 330, 4, 4)
    for z in (620, 1180, 1740):
        for q in (-360, 60, 420):
            for s in (-1, 1):
                m.box("Glow" if (z + q) % 3 else "Coal", (q, s * (h + 3), z), (44, 8, 130))
                m.box("Glow" if (z + q) % 2 else "Coal", (s * (h + 3), q, z), (8, 44, 130))
    m.box("Timber", (h + 8, 0, 290), (20, 190, 310))
    for s in (-1, 1):
        m.box("BlackMetal", (h + 20, 0, 290 + s * 90), (6, 180, 16))
        m.box("RedCloth", (h + 10, s * 290, 900), (6, 130, 420))
    for k in range(7):
        m.box("Stone", (h + 60 + k * 42, 0, 60 - k * 30), (44, 300, 130))
    return m


def crane():
    """Портовый кран: X к воде."""
    m = Mesh(225)
    m.box("Timber", (0, 0, 30), (560, 320, 60))
    for s in (-1, 1):
        m.box("Timber", (-60, s * 90, 190), (380, 30, 30), 0, 58)
        m.box("Timber", (110, s * 90, 190), (340, 30, 30), 0, 122)
        m.tube("Brass", (20, s * 112, 210), (20, s * 132, 210), 95, 95, 18)
    m.box("Timber", (330, 0, 560), (940, 44, 44), 0, 40)
    m.tube("BlackMetal", (20, -130, 210), (20, 130, 210), 16, 16, 8)
    m.tube("Coal", (680, 0, 850), (680, 0, 240), 4, 4, 5)
    m.box("FreshWood", (680, 0, 180), (110, 110, 110))
    m.tube("Coal", (680, 0, 850), (20, 0, 290), 4, 4, 5)
    m.box("Stone", (-210, 0, 120), (130, 240, 120))
    return m


def pier():
    """Причал 36 м на сваях: X к середине гавани."""
    m = Mesh(226)
    for k in range(98):
        m.box("FreshWood" if k % 9 == 0 else "Timber", (-1782 + k * 36.5, 0, 6), (33.5, 380, 9))
    for k in range(10):
        for s in (-1, 1):
            m.tube("Timber", (-1740 + k * 386, s * 178, -1100), (-1740 + k * 386, s * 178, 74 if k % 2 else 4), 16, 14, 7)
    for s in (-1, 1):
        m.box("Timber", (0, s * 150, -14), (3560, 22, 30))
    for k in range(4):
        m.box("PaintRust" if k % 2 else "FreshWood", (-1200 + k * 730, 120 if k % 2 else -120, 46), (90, 80, 70))
    return m


def hull(m, length, beam, z0, deck, mat, bow=0.34, steps=10):
    """Корпус вдоль X, нос на +X; высота от киля z0 до палубы deck."""
    ribs = []
    for k in range(steps + 1):
        f = k / steps
        w = beam / 2 * (min(1.0, (1 - f) / bow) ** 0.6 if f > 1 - bow else 0.78 + 0.22 * min(1.0, f / 0.3))
        x = (f - 0.5) * length
        rise = (max(0.0, f - 0.6) ** 2 * 0.9 + max(0.0, 0.25 - f) ** 2 * 1.6) * (deck - z0)
        ribs.append([(x, 0, z0 + rise * 0.4), (x, w * 0.62, z0 + (deck - z0) * 0.3 + rise * 0.5), (x, w, deck + rise),
                     (x, -w * 0.62, z0 + (deck - z0) * 0.3 + rise * 0.5), (x, -w, deck + rise)])
    for a, b in zip(ribs, ribs[1:]):
        mid = ((a[0][0] + b[0][0]) / 2, 0, (z0 + deck) / 2)
        for i, j in ((0, 1), (1, 2), (0, 3), (3, 4)):
            m.face(mat, [a[i], a[j], b[j], b[i]], mid)
        m.face("FreshWood", [(a[2][0], a[2][1] * 0.96, a[2][2] - 26), (a[4][0], a[4][1] * 0.96, a[4][2] - 26), (b[4][0], b[4][1] * 0.96, b[4][2] - 26),
                             (b[2][0], b[2][1] * 0.96, b[2][2] - 26)], (mid[0], 0, z0 - 500))
        for s in (2, 4):        # борт изнутри
            m.face(mat, [a[s], b[s], (b[s][0], b[s][1] * 0.96, b[s][2] - 26), (a[s][0], a[s][1] * 0.96, a[s][2] - 26)], (mid[0], a[s][1] * 3, deck), 0.6)
    m.face(mat, [ribs[0][0], ribs[0][1], ribs[0][2], ribs[0][4], ribs[0][3]], (0, 0, deck))
    return ribs


def boat():
    m = Mesh(227)
    hull(m, 620, 190, -45, 48, "Timber", 0.42, 8)
    for x in (-150, 20, 160):
        m.box("FreshWood", (x, 0, 34), (34, 168, 8))
    for s in (-1, 1):
        m.tube("FreshWood", (-180, s * 60, 46), (200, s * 46, 44), 4, 4, 5)
    m.blob("Canvas", (-215, 0, 34), (50, 60, 24), 7, 3, 0.3)
    return m


def ship():
    """Двухмачтовое каботажное судно, паруса убраны."""
    m = Mesh(228)
    hull(m, 2700, 720, -260, 250, "Timber", 0.36, 14)
    m.box("PaintRust", (-1040, 0, 380), (520, 560, 230))
    for s in (-1, 1):
        m.box("Glow", (-1040 + 120, s * 283, 400), (70, 6, 70))
        m.box("Glow", (-1150, s * 283, 400), (70, 6, 70))
    m.box("FreshWood", (-1040, 0, 500), (560, 600, 16))
    m.box("Timber", (120, 0, 250), (300, 220, 50))
    for x, h in ((-420, 2000), (480, 2250)):
        m.tube("FreshWood", (x, 0, 200), (x, 0, h), 22, 10, 8)
        for z, w in ((h * 0.52, 1050), (h * 0.8, 720)):
            m.tube("Timber", (x + 24, -w / 2, z), (x + 24, w / 2, z), 10, 10, 6)
            m.tube("Canvas", (x + 30, -w / 2 + 30, z - 22), (x + 30, w / 2 - 30, z - 22), 26, 26, 7)
        for s in (-1, 1):
            for dx in (-90, 0, 90):
                m.tube("Coal", (x + dx, s * 335, 260), (x, 0, h * 0.8), 2.5, 2.5, 3)
    m.tube("FreshWood", (1150, 0, 360), (1860, 0, 620), 18, 8, 7)
    m.tube("Coal", (1860, 0, 620), (480, 0, 2200), 2.5, 2.5, 3)
    return m


def net_rack():
    m = Mesh(229)
    for x in (-230, 0, 230):
        m.tube("Timber", (x, 0, -30), (x, 0, 210), 8, 7, 6)
    m.tube("Timber", (-245, 0, 200), (245, 0, 200), 6, 6, 6)
    for k in range(22):
        x = -220 + k * 21
        m.tube("Wattle", (x, 0, 200), (x + m.rng.uniform(-14, 14), m.rng.uniform(-16, 16), m.rng.uniform(25, 70)), 1.4, 1.4, 3)
    for z in (80, 120, 160):
        m.tube("Wattle", (-220, 0, z), (222, 0, z + 4), 1.4, 1.4, 3)
    for k in range(6):
        m.blob("FreshWood", (-200 + k * 80, 18, 12), (13, 13, 13), 6, 4, 0.05)
    return m


def stall():
    """Прилавок под навесом: покупатель подходит с +X."""
    m = Mesh(230)
    for x in (-130, 120):
        for y in (-160, 160):
            m.box("Timber", (x, y, 120 if x > 0 else 140), (10, 10, 240 if x > 0 else 280))
    m.face("Canvas", [(160, -185, 238), (160, 185, 238), (-160, 185, 290), (-160, -185, 290)], (0, 0, 0))
    m.face("Canvas", [(160, -185, 236), (160, 185, 236), (-160, 185, 288), (-160, -185, 288)], (0, 0, 900), 0.6)
    m.box("FreshWood", (70, 0, 88), (90, 330, 10))
    m.box("Timber", (70, 0, 44), (70, 310, 80))
    for k in range(6):
        y = -130 + k * 52
        m.box("Wattle", (70, y, 102), (60, 44, 20))
        for _ in range(4):
            m.blob(("PaintRust", "Cap", "PaintGreen")[k % 3], (70 + m.rng.uniform(-18, 18), y + m.rng.uniform(-12, 12), 116), (10, 10, 9), 6, 4, 0.1)
    m.tube("Timber", (-80, 120, -5), (-80, 120, 78), 30, 30, 10)
    return m


def barrier():
    """Шлагбаум поперёк дороги: брус вдоль X, проход сбоку оставлен."""
    m = Mesh(231)
    m.box("Timber", (-420, 0, 70), (30, 30, 200))
    m.box("Timber", (330, 0, 60), (24, 24, 170))
    for k in range(9):
        m.box("RedCloth" if k % 2 else "PaintCream", (-380 + k * 82, 0, 112), (82, 13, 13))
    m.box("Stone", (-500, 0, 100), (90, 60, 60))
    for x, y in ((430, 0), (-600, 40), (560, -30)):
        m.box("Stone", (x, y, 40), (36, 24, 130))
    return m


def shrub(seed):
    """Куст орешника: зелёный, в отличие от рыжих кустов бора."""
    m = Mesh(seed)
    for k in range(5):
        a, r = 6.2832 * k / 5 + m.rng.uniform(-0.4, 0.4), m.rng.uniform(25, 60)
        top = m.rng.uniform(70, 130)
        m.tube("OakBark", (0, 0, -10), (r * math.cos(a), r * math.sin(a), top), 5, 3, 4)
        m.blob("OakLeaf", (r * math.cos(a), r * math.sin(a), top), (58, 58, 46), 7, 4, 0.3)
    return m


def spire():
    """Шпиль-реликварий Капища Углей, 150 м: каменный низ, из него вырос чёрный металл (ref-01, ref-76). Вход на +X."""
    m = Mesh(231)
    for k, (r, z0, z1) in enumerate(((2900, -2500, 160), (2450, 160, 520), (2000, 520, 900))):
        m.tube("WetStone" if k == 0 else "Stone", (0, 0, z0), (0, 0, z1), r * 1.03, r, 24, "Stone")
    for k in range(20):             # парадная лестница
        m.box("Stone", (3640 - k * 86, 0, -560 + k * 48), (88, 900, 1000))
    for k in range(16):             # каменная башня рядами, каждый чуть уже
        z0, r = 900 + k * 260, 1500 - k * 34
        m.tube("Stone", (0, 0, z0), (0, 0, z0 + 262), r + m.rng.uniform(-12, 12), r - 20, 20)
    for k in range(10):             # контрфорсы
        a = 6.2832 * (k + 0.5) / 10
        c, s = math.cos(a), math.sin(a)
        m.tube("Stone", (1850 * c, 1850 * s, 800), (1080 * c, 1080 * s, 4300), 190, 120, 6)
        m.tube("Stone", (1850 * c, 1850 * s, 800), (1850 * c, 1850 * s, 2300), 210, 150, 6)
        m.tube("BlackMetal", (1850 * c, 1850 * s, 2300), (1800 * c, 1800 * s, 3300), 150, 8, 6)
        for z in (1900, 3000, 4100):
            r, b = 1500 - (z - 900) / 260 * 34 + 8, a + 0.314
            m.box("Glow", (r * math.cos(b), r * math.sin(b), z), (30, 90, 420), math.degrees(b))
    m.tube("BlackMetal", (0, 0, 4900), (0, 0, 9200), 900, 420, 16)
    m.tube("BlackMetal", (0, 0, 9200), (0, 0, 15000), 420, 6, 12)
    for k in range(9):              # жилы металла обвивают башню и сходятся к острию
        a, prev = 6.2832 * k / 9, None
        for i in range(15):
            f = i / 14.0
            z, b = 2600 + 10800 * f, a + 1.5 * f
            r = (1320 - 1230 * f ** 0.8) + 190 * math.sin(3.1416 * f)
            q = (r * math.cos(b), r * math.sin(b), z)
            if prev:
                m.tube("BlackMetal", prev, q, 150 * (1 - 0.8 * (i - 1) / 14.0), 150 * (1 - 0.8 * f), 6)
            prev = q
        m.tube("BlackMetal", prev, (prev[0] * 3.2, prev[1] * 3.2, prev[2] + 700), 30, 3, 5)
    for z, r in ((4950, 1060), (7000, 760), (9300, 520)):
        kit.ring(m, "Brass", (0, 0, z), r, 34, 28)
    for k in range(7):
        a = 6.2832 * k / 7
        m.box("Glow", (700 * math.cos(a), 700 * math.sin(a), 6100), (40, 70, 520), math.degrees(a))
    m.box("Coal", (1500, 0, 1230), (120, 420, 680))
    for s in (-1, 1):
        m.box("Brass", (1560, s * 240, 1230), (60, 50, 720))
        m.tube("Stone", (2250, s * 620, 500), (2250, s * 620, 980), 90, 70, 8)
        m.blob("Glow", (2250, s * 620, 1020), (70, 70, 80), 7, 4, 0.3)
    return m


def spruce(seed, h, base_r, layers, low, wide):
    """Ель: тёмная хвоя почти до земли, ярусы шире книзу."""
    m = Mesh(seed)
    m.tube("Bark", (0, 0, -60), (0, 0, h * 0.97), base_r, 4, 7)
    for i in range(layers):
        t = i / (layers - 1.0)
        z = h * (low + (0.93 - low) * t)
        m.skirt("Spruce", z, z + h * (0.17 - 0.08 * t), h * (wide - (wide - 0.025) * t) * m.rng.uniform(0.9, 1.1), 12, h * 0.035)
    return m


NATURE = {
    "SM_West_Spruce_A": (lambda: spruce(232, 2600, 34, 13, 0.10, 0.17), "trunk"), "SM_West_Spruce_B": (lambda: spruce(233, 3200, 42, 15, 0.16, 0.155), "trunk"),
    "SM_West_Spruce_C": (lambda: spruce(234, 1500, 20, 10, 0.06, 0.20), "trunk"),
    "SM_West_Shrub": (lambda: shrub(218), "none"),
    "SM_West_Oak_A": (lambda: oak(201, 1700, 900), "trunk"), "SM_West_Oak_B": (lambda: oak(202, 1350, 820), "trunk"),
    "SM_West_Oak_C": (lambda: oak(203, 1950, 980), "trunk"),
    "SM_West_OakMid_A": (lambda: oak_patch(206, 4000, 1000, 7, True), "none"), "SM_West_OakMid_B": (lambda: oak_patch(207, 4000, 1000, 7, True), "none"),
    "SM_West_OakFar_A": (lambda: oak_patch(208, 16000, 1600, 5, False), "none"), "SM_West_OakFar_B": (lambda: oak_patch(209, 16000, 1600, 5, False), "none"),
    "SM_West_Heather_A": (lambda: heather(210, 75, 4), "none"), "SM_West_Heather_B": (lambda: heather(211, 110, 6), "none"),
    "SM_West_HeathPatch_A": (lambda: heath_patch(214), "none"), "SM_West_HeathPatch_B": (lambda: heath_patch(215), "none"),
    "SM_West_Meadow": (meadow, "none"),
    "SM_West_Mushroom_A": (lambda: mushroom(216, 1150, 5), "trunk"), "SM_West_Mushroom_B": (lambda: mushroom(217, 620, 3), "trunk"),
    "SM_West_Toadstools": (toadstools, "none"),
}
TOWN = {
    "SM_West_Spire": (spire, "complex"),
    "SM_West_Quay": (quay, "complex"), "SM_West_Mole": (mole, "complex"), "SM_West_Lighthouse": (lighthouse, "complex"), "SM_West_Keep": (keep, "complex"),
    "SM_West_Crane": (crane, "complex"), "SM_West_Pier": (pier, "complex"), "SM_West_Boat": (boat, "complex"), "SM_West_Ship": (ship, "complex"),
    "SM_West_NetRack": (net_rack, "box"), "SM_West_Stall": (stall, "complex"), "SM_West_Barrier": (barrier, "complex"),
}
base.NO_NANITE = tuple(base.NO_NANITE) + ("SM_West_Heather_A", "SM_West_Heather_B", "SM_West_Meadow", "SM_West_HeathPatch_A", "SM_West_HeathPatch_B")


def build(table, materials):
    old, base.MESH_DIR = base.MESH_DIR, MESH_DIR
    try:
        for name, (fn, collision) in table.items():
            mesh = fn()
            dyn, slots = base.to_dynamic(mesh)
            sm = base.write_static_mesh(name, dyn, materials, slots, collision)
            base.set_simple_collision(sm, collision, mesh)
            base.eal.save_loaded_asset(sm, False)
            unreal.log("[WEST] %s: %d треугольников" % (name, sum(len(p[3]) for p in mesh.parts.values())))
    finally:
        base.MESH_DIR = old
