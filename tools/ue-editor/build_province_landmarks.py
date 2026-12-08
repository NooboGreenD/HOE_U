#!/usr/bin/env python3
"""Ориентиры провинции Province_Ashwood по референсам ref-11, 13, 18, 28, 33-35: небо, молельня, Осколки, смолокурня, станции.

Запуск при закрытом редакторе, после build_province_ashwood.py:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_province_landmarks.py" -RenderOffscreen -SCCProvider=None -unattended

Карту дополняет: повторный запуск удаляет и ставит заново только акторы с тегом HoeLandmark и убирает деревья,
которые попали на площадки. Остальное на карте не трогает.
После запуска пересоберите дальний вид: build_province_far_view.py.
"""
import math
import os
import random
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_kit_meshes as kit  # noqa: E402
import build_province_ashwood as prov  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402

TAG = "HoeLandmark"
Mesh, smooth, fbm = base.Mesh, base.smooth, base.fbm


def log(msg):
    unreal.log("[LANDMARKS] %s" % msg)


# ---------------------------------------------------------------------------
# Небо: Мельница с кольцом Венца (ref-35). Свет запечён в цвет вершин.
# ---------------------------------------------------------------------------
SKY_AZIMUTH, SKY_ELEVATION, SKY_DISTANCE = 12.0, 25.0, 3.0e7
MOON_R = SKY_DISTANCE * math.tan(math.radians(7.0))


def _unit(v):
    n = math.sqrt(sum(k * k for k in v))
    return tuple(k / n for k in v)


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _direction(azimuth, elevation):
    a, e = math.radians(azimuth), math.radians(elevation)
    return (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))


VIEW = _direction(SKY_AZIMUTH, SKY_ELEVATION)               # от игрока к луне
_SUN = _direction(base.SUN_AZIMUTH, base.SUN_ELEVATION)
LIGHT = _unit(tuple(0.75 * _SUN[i] - 0.65 * VIEW[i] for i in range(3)))   # освещённая сторона повёрнута к игроку
RIGHT = _unit(_cross((0, 0, 1), VIEW))
UP = _cross(VIEW, RIGHT)


def _noise3(p, f, seed):
    return (fbm(p[0] * f + 7, p[1] * f + 3, 3, seed) + fbm(p[1] * f + 5, p[2] * f + 9, 3, seed + 5) +
            fbm(p[2] * f + 2, p[0] * f + 4, 3, seed + 9)) / 3.0


def _add_grid(mesh, rows, shades, closed):
    """Гладкая сетка одним куском: нормали материалу не нужны, он двусторонний."""
    part = mesh.parts.setdefault("Sky", ([], [], [], []))
    off, n = len(part[0]), len(rows[0])
    for row, sh in zip(rows, shades):
        part[0].extend(row)
        part[1].extend([(0, 0, 1)] * n)
        part[2].extend(sh)
    for i in range(len(rows) - 1):
        for j in range(n if closed else n - 1):
            a, b = off + i * n + j, off + i * n + (j + 1) % n
            part[3].extend(((a, b, b + n), (a, b + n, a + n)))


def moon():
    """Только повёрнутая к игроку половина: полупрозрачный материал не должен показывать изнанку."""
    rng = random.Random(77)
    craters = []
    for _ in range(90):
        c = _unit((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        craters.append((c, 0.035 + 0.17 * rng.random() ** 3))

    def radius(p):
        r = 1.0 + 0.16 * (_noise3(p, 1.1, 200) - 0.5) + 0.035 * (_noise3(p, 4.5, 230) - 0.5)
        for c, size in craters:
            d = math.sqrt(max(0.0, 2 - 2 * _dot(p, c))) / size
            if d < 1.35:
                r += size * (0.16 * (d * d - 1) if d < 1 else 0.05 * (1.35 - d) / 0.35)
        return r
    rings, seg = 90, 220
    pts = []
    for i in range(rings + 1):
        phi = max(1e-3, 0.5 * math.pi * i / rings)
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            s, c = math.sin(phi), math.cos(phi)
            p = tuple(s * (math.cos(a) * RIGHT[k] + math.sin(a) * UP[k]) - c * VIEW[k] for k in range(3))
            r = radius(p)
            row.append(tuple(k * r for k in p))
        pts.append(row)
    shades = []
    for i in range(rings + 1):
        row = []
        for j in range(seg):
            p = pts[i][j]
            du = [pts[i][(j + 1) % seg][k] - pts[i][j - 1][k] for k in range(3)]
            dv = [pts[min(i + 1, rings)][j][k] - pts[max(i - 1, 0)][j][k] for k in range(3)]
            n = _cross(du, dv)
            n = _unit(n) if i > 1 else _unit(p)
            if _dot(n, p) < 0:
                n = tuple(-k for k in n)
            albedo = 0.62 + 0.75 * (_noise3(p, 2.2, 260) - 0.25)
            row.append(min(1.0, max(0.0, _dot(n, LIGHT)) ** 0.8 * albedo))
        shades.append(row)
    m = Mesh(1)
    _add_grid(m, [[tuple(k * MOON_R for k in p) for p in row] for row in pts], shades, True)
    return m


def ring_basis():
    tilt, roll = math.radians(17), math.radians(-15)
    u = tuple(RIGHT[i] * math.cos(roll) + UP[i] * math.sin(roll) for i in range(3))
    flat = tuple(-RIGHT[i] * math.sin(roll) + UP[i] * math.cos(roll) for i in range(3))
    v = tuple(VIEW[i] * math.cos(tilt) + flat[i] * math.sin(tilt) for i in range(3))
    return u, v


def venets(front):
    """Половина кольца: front ближе к игроку, рисуется поверх луны. С роем обломков."""
    u, v = ring_basis()
    m, rng = Mesh(2), random.Random(91 if front else 92)
    a0 = math.pi if front else 0.0

    def at(r, a, lift=0.0):
        n = _cross(u, v)
        return tuple((u[i] * math.cos(a) + v[i] * math.sin(a)) * r + n[i] * lift for i in range(3))

    def lit(p):
        """Тень луны на кольце."""
        along = _dot(p, LIGHT)
        off = math.sqrt(max(0.0, _dot(p, p) - along * along))
        return 1.0 if along > 0 else 0.12 + 0.88 * smooth(0.93, 1.03, off)
    bands, seg = 72, 200
    rows, shades = [], []
    for i in range(bands + 1):
        t = i / bands
        r = 1.42 + 1.12 * t
        band = 0.25 + 0.95 * base.noise(t * 26, 3.3, 300) * (0.55 + 0.45 * base.noise(t * 7, 8.1, 310))
        band *= smooth(0, 0.06, t) * (1 - smooth(0.80, 1.0, t))
        if 0.56 < t < 0.60:
            band *= 0.15
        rows.append([tuple(k * MOON_R for k in at(r, a0 + math.pi * j / seg)) for j in range(seg + 1)])
        shades.append([min(1.0, band * lit(at(r, a0 + math.pi * j / seg)) * (0.8 + 0.4 * base.noise(j / 9.0, t * 9, 320)))
                       for j in range(seg + 1)])
    _add_grid(m, rows, shades, False)
    part = m.parts["Sky"]
    for _ in range(420):
        r, a = rng.choice((rng.gauss(2.55, 0.10), rng.uniform(1.5, 2.7))), a0 + rng.uniform(0, math.pi)
        c, size = at(r, a, rng.gauss(0, 0.035)), 0.004 + 0.017 * rng.random() ** 4
        rock = Mesh(rng.randrange(10 ** 6))
        rock.blob("Sky", tuple(k * MOON_R for k in c), (size * MOON_R,) * 3, 6, 4, 0.35)
        pos, nrm, _, tris = rock.parts["Sky"]
        off = len(part[0])
        part[0].extend(pos)
        part[1].extend(nrm)
        part[2].extend(0.10 + 0.90 * max(0.0, _dot(n, LIGHT)) * lit(c) for n in nrm)
        part[3].extend(tuple(k + off for k in tri) for tri in tris)
    return m


def stars():
    """Купол звёзд над горизонтом: мелкие четырёхугольники, гуще вдоль Млечного Пути (ref-33)."""
    rng, m = random.Random(700), Mesh(3)
    part = m.parts.setdefault("Sky", ([], [], [], []))
    pole = _direction(40, 35)
    far = SKY_DISTANCE * 1.4
    count = 0
    while count < 3600:
        p = _unit((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        band = math.exp(-(_dot(p, pole) / 0.16) ** 2)
        if p[2] < 0.02 or rng.random() > 0.25 + 0.75 * band:
            continue
        count += 1
        power = rng.random() ** 5
        size = far * math.radians(0.030 + 0.055 * power)
        shade = (0.14 + 0.86 * power) * smooth(0.02, 0.25, p[2])
        a = _unit(_cross(p, (0.3, 0.2, 0.93)))
        b = _cross(p, a)
        off = len(part[0])
        for s, q in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            part[0].append(tuple(far * p[i] + size * (s * a[i] + q * b[i]) for i in range(3)))
            part[1].append((0, 0, 1))
            part[2].append(shade)
        part[3].extend(((off, off + 1, off + 2), (off, off + 2, off + 3)))
    return m


def build_sky_material(name, glow, opacity_dark, opacity_gain):
    """Цвет и свет из вершин, без тумана: небо не тонет в дымке земли. Тёмные места пропускают цвет неба."""
    U, P = unreal, unreal.MaterialProperty
    e, op = base._expr, base._op
    mat = base._new_material(name)
    mat.set_editor_property("blend_mode", U.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", U.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("use_translucency_vertex_fog", False)
    color = e(mat, U.MaterialExpressionVectorParameter, -800, 0, parameter_name="Color", default_value=U.LinearColor(1.0, 0.80, 0.56, 1))
    k = e(mat, U.MaterialExpressionScalarParameter, -800, 200, parameter_name="Glow", default_value=glow)
    vc = e(mat, U.MaterialExpressionVertexColor, -800, 350)
    lit = op(mat, U.MaterialExpressionMultiply, -550, 100, color, (vc, "R"))
    base.mel.connect_material_property(op(mat, U.MaterialExpressionMultiply, -350, 100, lit, k), "", P.MP_EMISSIVE_COLOR)
    a = op(mat, U.MaterialExpressionMultiply, -550, 400, (vc, "R"), None, const_b=opacity_gain)
    # Solid: 1 ночью, 0 днём, когда сквозь тёмные места видно небо. Меняет AHoeAshwoodAtmosphere.
    solid = e(mat, U.MaterialExpressionScalarParameter, -700, 520, parameter_name="Solid", default_value=1.0)
    a = op(mat, U.MaterialExpressionAdd, -400, 400, a, op(mat, U.MaterialExpressionMultiply, -550, 520, solid, None, const_b=opacity_dark))
    fade = e(mat, U.MaterialExpressionScalarParameter, -300, 560, parameter_name="Fade", default_value=1.0)
    a = op(mat, U.MaterialExpressionMultiply, -150, 450, base._saturate(mat, -250, 400, a), fade)
    base.mel.connect_material_property(a, "", P.MP_OPACITY)
    base.mel.recompile_material(mat)
    base.eal.save_loaded_asset(mat, False)
    return mat


# ---------------------------------------------------------------------------
# Постройки и Наследие
# ---------------------------------------------------------------------------
def lancet(m, x, y, z, w, h, along_x, out):
    """Стрельчатое окно: свет и тёмный переплёт."""
    for mat, d, dw in (("BlackMetal", 3, 16), ("Glow", 7, 0)):
        ww, hh = w + dw, h + dw
        pts = [(-ww / 2, -hh / 2), (ww / 2, -hh / 2), (ww / 2, hh * 0.2), (0, hh * 0.62), (-ww / 2, hh * 0.2)]
        face = [((x + a, y + out * d, z + b) if along_x else (x + out * d, y + a, z + b)) for a, b in pts]
        m.face(mat, face, (x, y - out * 50, z) if along_x else (x - out * 50, y, z))
    m.box("BlackMetal", (x, y + out * 9, z) if along_x else (x + out * 9, y, z), (5, 4, h) if along_x else (4, 5, h))
    for dz in (-h * 0.2, h * 0.08):
        m.box("BlackMetal", (x, y + out * 9, z + dz) if along_x else (x + out * 9, y, z + dz), (w, 4, 5) if along_x else (4, w, 5))


def pinnacle(m, x, y, z, h, r):
    m.box("BlackMetal", (x, y, z + h * 0.15), (r * 2, r * 2, h * 0.3))
    m.tube("BlackMetal", (x, y, z + h * 0.3), (x, y, z + h), r * 1.1, 1.5, 4)
    m.blob("Brass", (x, y, z + h), (r * 0.35,) * 3, 6, 4, 0.05)


def chapel():
    """Молельня Синода (ref-13): камень внизу, тёмный металл наверху. Вход на +X."""
    m = Mesh(401)
    lx, ly, wall = 1150.0, 720.0, 520.0
    m.box("Stone", (0, 0, -70), (lx + 120, ly + 120, 190))
    m.box("Stone", (0, 0, wall / 2 + 20), (lx, ly, wall))
    for k in range(5):
        x = -lx / 2 + 40 + k * (lx - 80) / 4
        for s in (-1, 1):
            m.box("Stone", (x, s * (ly / 2 + 40), 160), (74, 96, 400))
            m.box("Stone", (x, s * (ly / 2 + 22), 420), (62, 60, 180))
            pinnacle(m, x, s * (ly / 2 + 22), 510, 170, 17)
            if k < 4:
                lancet(m, x + (lx - 80) / 8, s * ly / 2, 290, 84, 270, True, s)
    top, rise, over = wall + 20, 560.0, 50.0
    half = ly / 2 + over
    for s in (-1, 1):
        slab = [(-lx / 2 - over, s * half, top - 30), (lx / 2 + over, s * half, top - 30),
                (lx / 2 + over, 0, top + rise), (-lx / 2 - over, 0, top + rise)]
        m.face("BlackMetal", slab, (0, 0, top), 0.8)
        m.face("Timber", [(p[0], p[1], p[2] - 14) for p in slab], (0, s * half, top + rise), 0.5)
        for k in range(13):
            x = -lx / 2 - 30 + k * (lx + 60) / 12
            m.tube("Steel", (x, s * half, top - 24), (x, 0, top + rise + 6), 5, 5, 4)
        for k in range(3):   # слуховые окна
            x = -300 + k * 300
            y, z = s * half * 0.55, top + rise * 0.36
            m.box("BlackMetal", (x, y, z + 40), (110, 120, 130))
            lancet(m, x, y + s * 60, z + 35, 50, 90, True, s)
            pinnacle(m, x, y + s * 20, z + 100, 110, 12)
        x = s * lx / 2
        m.face("Stone", [(x, -ly / 2, top - 2), (x, ly / 2, top - 2), (x, 0, top + rise - 60)], (0, 0, top))
    for y, z, w, h in ((0, 400, 120, 420), (-190, 320, 84, 270), (190, 320, 84, 270)):   # алтарная стена
        lancet(m, -lx / 2, y, z, w, h, False, -1)
    for k in range(24):
        m.tube("BlackMetal", (-lx / 2 + k * 36, 0, top + rise), (-lx / 2 + k * 36, 0, top + rise + 46), 3, 0.8, 4)
    # Портал с розой
    fx = lx / 2
    m.box("BlackMetal", (fx + 60, 0, 210), (140, 400, 440))
    m.face("BlackMetal", [(fx + 131, -220, 428), (fx + 131, 220, 428), (fx + 131, 0, 660)], (0, 0, 300))
    for s in (-1, 1):
        m.face("BlackMetal", [(fx - 10, s * 220, 428), (fx + 131, s * 220, 428), (fx + 131, 0, 660), (fx - 10, 0, 660)], (fx, 0, 300))
        m.tube("Brass", (fx + 136, s * 130, 20), (fx + 136, s * 130, 330), 11, 11, 8)
        m.box("Paper", (fx + 8, s * 280, 400), (8, 92, 130))
        m.box("Brass", (fx + 5, s * 280, 400), (8, 110, 148))
        kit.lantern(m, fx + 170, s * 250, 250, 40)
        m.tube("Steel", (fx + 130, s * 190, 314), (fx + 172, s * 252, 314), 4, 4, 5)
    m.box("Timber", (fx + 134, 0, 170), (10, 200, 310))
    m.box("Brass", (fx + 140, 0, 170), (5, 8, 310))
    kit.ring(m, "Brass", (fx + 10, 0, 760), 96, 9, 24, "x")
    m.tube("Glow", (fx + 2, 0, 760), (fx + 6, 0, 760), 88, 88, 24)
    for k in range(8):
        a = math.pi * k / 4
        m.tube("BlackMetal", (fx + 9, 0, 760), (fx + 9, 92 * math.cos(a), 760 + 92 * math.sin(a)), 5, 5, 4)
    for k in range(3):
        m.box("Stone", (fx + 190 + k * 46, 0, 8 - k * 16), (60, 340 + k * 40, 30))
    # Звонница
    bx, z = lx / 2 - 210, top + rise - 190
    m.box("BlackMetal", (bx, 0, z + 60), (250, 250, 330))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box("BlackMetal", (bx + sx * 98, sy * 98, z + 350), (36, 36, 270))
            pinnacle(m, bx + sx * 110, sy * 110, z + 480, 170, 15)
    m.box("BlackMetal", (bx, 0, z + 490), (250, 250, 24))
    m.tube("Brass", (bx, 0, z + 300), (bx, 0, z + 400), 66, 26, 14)
    m.tube("Steel", (bx, 0, z + 400), (bx, 0, z + 480), 6, 6, 6)
    m.tube("BlackMetal", (bx, 0, z + 500), (bx, 0, z + 1080), 128, 6, 8)
    zc = z + 1200
    m.tube("Brass", (bx, 0, z + 1070), (bx, 0, zc + 110), 8, 8, 6)
    m.tube("Brass", (bx, -96, zc), (bx, 96, zc), 8, 8, 6)
    kit.ring(m, "Brass", (bx, 0, zc), 56, 8, 16, "x")
    return m


def shard_egg():
    """Осколок Ковчега: гладкое тёмное яйцо, 13 м над землёй."""
    m = Mesh(402)
    pos, nrm, col, tris = m.parts.setdefault("BlackMetal", ([], [], [], []))
    rings, seg = 40, 64
    for i in range(rings + 1):
        t = min(max(math.pi * i / rings, 0.01), math.pi - 0.01)
        c, s = math.cos(t), math.sin(t)
        r, dr, dz = 470 * s * (1 + 0.16 * c), 470 * (c + 0.16 * (c * c - s * s)), 760 * s
        n = math.hypot(dr, dz)
        for k in range(seg):     # гладкие нормали: полированная поверхность без граней
            ca, sa = math.cos(2 * math.pi * k / seg), math.sin(2 * math.pi * k / seg)
            pos.append((r * ca, r * sa, 560 - 760 * c))
            nrm.append((dz / n * ca, dz / n * sa, -dr / n))
            col.append(0.8)
    for i in range(rings):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            tris.extend(((a, b + seg, b), (a, a + seg, b + seg)))
    return m


def vein_roots(seed, count, reach, climb):
    """Жилы от Осколка: тёмные корни с холодным светом по хребту, расходятся и ветвятся."""
    m = Mesh(seed)
    rng = m.rng

    def root(p, a, r, length, depth):
        steps = max(5, int(length / 130))
        hump, bend = rng.uniform(0.2, 1.0), rng.uniform(-0.12, 0.12)
        for k in range(steps):
            t = (k + 1) / steps
            a += bend + rng.uniform(-0.22, 0.22)
            s = length / steps
            q = (p[0] + s * math.cos(a), p[1] + s * math.sin(a), hump * 95 * max(0.0, math.sin(t * 8 + seed)) * (1 - t) + 6 - 22 * t)
            r0, r1 = r * (1 - 0.85 * k / steps) + 2, r * (1 - 0.85 * t) + 2
            m.tube("Flesh", p, q, r0, r1, 7)
            if k % 4 != 3:
                m.tube("Vein", (p[0], p[1], p[2] + r0 * 0.82), (q[0], q[1], q[2] + r1 * 0.82), r0 * 0.28, r1 * 0.28, 4)
            if depth and 0.2 < t < 0.8 and rng.random() < 0.42:
                root(q, a + rng.choice((-1, 1)) * rng.uniform(0.5, 0.95), r1 * 0.7, length * (1 - t) * 0.9, depth - 1)
            p = q
    for k in range(count):
        a = 2 * math.pi * k / count + rng.uniform(-0.15, 0.15)
        c, s = math.cos(a), math.sin(a)
        z = rng.uniform(0.5, 1.0) * climb
        prev = (446 * c, 446 * s, z)
        for q in ((500 * c, 500 * s, z * 0.45), (580 * c, 580 * s, 40)):   # по боку вниз
            m.tube("Flesh", prev, q, 30, 36, 7)
            m.tube("Vein", (prev[0] + 24 * c, prev[1] + 24 * s, prev[2] + 12), (q[0] + 24 * c, q[1] + 24 * s, q[2] + 18), 8, 9, 4)
            prev = q
        root(prev, a, 36, reach * rng.uniform(0.7, 1.1), 2)
    return m


def float_stones():
    m = Mesh(405)
    for _ in range(70):
        a, r, z = m.rng.uniform(0, 6.28), m.rng.uniform(520, 1250), 180 + 900 * m.rng.random()
        s = 5 + 34 * m.rng.random() ** 3
        m.blob("Stone", (r * math.cos(a), r * math.sin(a), z), (s, s * 0.8, s * 0.7), 6, 4, 0.3)
    return m


def brazier():
    m = Mesh(406)
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.tube("BlackMetal", (44 * math.cos(a), 44 * math.sin(a), -20), (14 * math.cos(a), 14 * math.sin(a), 92), 5, 4, 5)
    for z, r in ((86, 30), (108, 42), (130, 50)):
        kit.ring(m, "BlackMetal", (0, 0, z), r, 3.5, 12)
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.tube("BlackMetal", (30 * math.cos(a), 30 * math.sin(a), 84), (52 * math.cos(a), 52 * math.sin(a), 140), 3, 2.5, 4)
    m.blob("Coal", (0, 0, 108), (34, 34, 18), 8, 4, 0.2)
    for k in range(6):
        a, r = 2 * math.pi * k / 6, 15
        m.tube("Glow", (r * math.cos(a), r * math.sin(a), 112),
               (r * 1.2 * math.cos(a + 0.5), r * 1.2 * math.sin(a + 0.5), m.rng.uniform(160, 205)), 12, 0.8, 5)
    m.tube("Glow", (0, 0, 112), (4, 0, 232), 18, 0.8, 6)
    return m


def ruin_house():
    """Брошенный дом в пятне прорастания (ref-28): камень, провалившаяся крыша, тёмные окна, Жилы по стенам."""
    m = Mesh(407)
    lx, ly, wall = 1000.0, 560.0, 330.0
    rng = m.rng
    for s in (-1, 1):
        for k in range(10):
            x = -lx / 2 + 50 + k * 100
            h = wall - (rng.uniform(40, 190) if s < 0 and k > 5 else rng.uniform(0, 14))
            if k in (2, 6) and s > 0:   # окна
                m.box("Stone", (x, s * ly / 2, 40), (100, 52, 200))
                m.box("Timber", (x, s * ly / 2, h - 40), (110, 58, 22))
                m.box("Stone", (x, s * ly / 2, h - 12), (100, 52, 36))
            elif k == 4 and s > 0:      # дверь
                m.box("Timber", (x, s * ly / 2, 228), (116, 58, 20))
                m.box("Stone", (x, s * ly / 2, h - 46), (100, 52, 92))
            else:
                m.box("Stone", (x, s * ly / 2, h / 2 - 30), (101, 52 + rng.uniform(-5, 5), h + 60))
        m.box("Stone", (s * lx / 2, 0, wall / 2 - 30), (52, ly, wall + 60))
        for x, inner in ((s * lx / 2, (0, 0, wall)), (s * (lx / 2 - 26), (s * lx, 0, wall))):
            m.face("Stone", [(x, -ly / 2, wall), (x, ly / 2, wall), (x, 0, wall + 290)], inner)
    ln, deg = math.hypot(ly / 2 + 50, 320), math.degrees(math.atan2(320, ly / 2 + 50))
    for s in (-1, 1):
        for k in range(17):
            x = -lx / 2 + 30 + k * 59
            m.box("Timber", (x, s * (ly / 4 + 10), wall + 140), (ln, 10, 14), 90 * s, -deg)
            if rng.random() < (0.45 if 5 < k < 13 else 0.92):
                m.box("Wattle", (x, s * (ly / 4 + 14), wall + 156 + rng.uniform(-6, 4)), (ln * rng.uniform(0.8, 1.0), 57, 22), 90 * s, -deg)
    m.box("Timber", (0, 0, wall + 292), (lx + 60, 18, 20), 0, -1.2)
    m.box("Stone", (lx / 2 - 70, 60, wall + 270), (90, 90, 300))
    for _ in range(7):
        p = (rng.uniform(-420, 420), ly / 2 + 34, -10)
        for j in range(6):
            q = (p[0] + rng.uniform(-70, 70), ly / 2 + 34, p[2] + rng.uniform(35, 75))
            m.tube("Flesh", p, q, 13 - j * 1.8, 11 - j * 1.7, 5)
            if j % 2 == 0:
                m.tube("Vein", (p[0], p[1] + 10, p[2]), (q[0], q[1] + 9, q[2]), 3, 2.5, 4)
            p = q
    return m


def clay_kiln():
    """Смолокуренная печь ref-18: глина на каменном поясе. Устье на +X, горло на 455."""
    m = Mesh(408)
    m.tube("Stone", (0, 0, -40), (0, 0, 80), 262, 250, 18)
    for z0, z1, r0, r1 in ((80, 220, 238, 208), (220, 360, 208, 168), (360, 440, 168, 138)):
        m.tube("Wattle", (0, 0, z0), (0, 0, z1), r0, r1, 18)
    m.tube("Coal", (0, 0, 438), (0, 0, 455), 142, 128, 18)
    m.box("Stone", (226, 0, 85), (90, 190, 210))
    m.box("Coal", (268, 0, 80), (10, 120, 140))
    m.box("Glow", (274, 0, 48), (6, 84, 56))
    m.tube("Brick", (0, 200, 150), (0, 420, 110), 22, 22, 8)
    m.tube("Timber", (0, 440, -10), (0, 440, 100), 48, 48, 12)
    return m


def still():
    """Латунный куб для дёгтя с трубой (ref-18)."""
    m = Mesh(409)
    m.tube("BlackMetal", (0, 0, -20), (0, 0, 100), 84, 78, 14)
    m.box("Glow", (80, 0, 44), (8, 52, 40))
    m.tube("Brass", (0, 0, 100), (0, 0, 270), 72, 72, 18)
    m.tube("Brass", (0, 0, 270), (0, 0, 326), 72, 20, 18)
    for z in (106, 180, 264):
        kit.ring(m, "BlackMetal", (0, 0, z), 74, 4, 18)
    m.tube("PaintRust", (0, 0, 320), (0, 0, 520), 17, 15, 10)
    m.tube("Brass", (0, 60, 250), (0, 240, 250), 13, 13, 8)
    m.tube("Brass", (0, 240, 250), (0, 260, 60), 13, 13, 8)
    m.tube("Paper", (70, 24, 210), (77, 24, 210), 15, 15, 12)
    return m


def flume():
    """Жёлоб на козлах, секция 6 м вдоль X."""
    m = Mesh(410)
    for x in (-250, 50):
        for s in (-1, 1):
            m.tube("Timber", (x, s * 80, -40), (x, s * 26, 170), 9, 8, 6)
        m.box("Timber", (x, 0, 150), (16, 150, 14))
    m.box("FreshWood", (0, 0, 162), (604, 70, 8))
    for s in (-1, 1):
        m.box("FreshWood", (0, s * 37, 180), (604, 8, 44))
    m.box("Water", (0, 0, 180), (604, 64, 3))
    return m


def water_crane():
    """Водоколонка ref-11: стрела повёрнута вдоль пути (X), чтобы не мешать поезду."""
    m = Mesh(411)
    m.tube("BlackMetal", (0, 0, -20), (0, 0, 34), 62, 46, 14)
    m.tube("PaintRust", (0, 0, 34), (0, 0, 430), 25, 23, 12)
    for z in (120, 260, 420):
        m.tube("BlackMetal", (0, 0, z - 9), (0, 0, z + 9), 33, 33, 12)
    m.tube("PaintRust", (0, 0, 430), (0, 0, 540), 42, 42, 14)
    m.tube("PaintRust", (0, 0, 540), (0, 0, 590), 42, 8, 14)
    m.tube("PaintRust", (0, 0, 470), (270, 0, 440), 19, 17, 10)
    m.tube("PaintRust", (270, 0, 452), (270, 0, 250), 21, 24, 10)
    m.tube("Steel", (0, 0, 575), (200, 0, 452), 4, 4, 5)
    kit.ring(m, "Brass", (0, -42, 150), 24, 3.5, 14, "y")
    m.tube("Brass", (0, -24, 150), (0, -42, 150), 5, 5, 6)
    return m


def lookout():
    """Вышка ref-11, 17 м."""
    m = Mesh(412)
    top, b0, b1 = 1250.0, 270.0, 170.0

    def leg(corner, z):
        b = b0 + (b1 - b0) * z / top
        return (corner[0] * b, corner[1] * b, z)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for c in corners:
        m.box("Stone", (c[0] * b0, c[1] * b0, 0), (80, 80, 70))
        m.tube("Timber", leg(c, 0), leg(c, top), 17, 13, 7)
        m.box("Timber", (c[0] * 225, c[1] * 225, top + 140), (18, 18, 280))
    levels = [40, 340, 640, 940, top - 10]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        for z in levels:
            m.tube("Timber", leg(a, z), leg(b, z), 9, 9, 6)
        for z0, z1 in zip(levels, levels[1:]):
            m.tube("Timber", leg(a, z0), leg(b, z1), 7, 7, 5)
    for k in range(11):
        m.box("FreshWood" if k % 4 == 0 else "Timber", (-225 + k * 45, 0, top + 6), (42, 500, 12))
    for s in (-1, 1):
        for z in (60, 105):
            m.box("Timber", (0, s * 242, top + z), (500, 9, 12))
            m.box("Timber", (s * 242, 0, top + z), (9, 500, 12))
        for k in range(12):
            m.box("Timber", (-230 + k * 42, s * 242, top + 58), (30, 6, 104))
            m.box("Timber", (s * 242, -230 + k * 42, top + 58), (6, 30, 104))
        m.tube("FreshWood", (b0 + 60, s * 26, 0), (b1 + 60, s * 26, top + 60), 5, 5, 5)
    rim = [(x * 310, y * 310, top + 270) for x, y in corners]
    for k in range(4):
        m.face("Timber", [rim[k], rim[(k + 1) % 4], (0, 0, top + 450)], (0, 0, top + 200), 0.75)
        m.face("Timber", [rim[k], rim[(k + 1) % 4], (0, 0, top + 285)], (0, 0, top + 600), 0.5)
    kit.lantern(m, 0, 0, top + 200, 50)
    for k in range(36):
        x = b0 + 60 + (b1 - b0) * k * 34 / top
        m.tube("FreshWood", (x, -26, 30 + k * 34), (x, 26, 30 + k * 34), 3.5, 3.5, 4)
    return m


MESHES = {
    "SM_Landmark_Chapel": (chapel, "complex"),
    "SM_Landmark_ShardEgg": (shard_egg, "complex"),
    "SM_Landmark_VeinRootsCalm": (lambda: vein_roots(403, 13, 1000, 60), "none"),
    "SM_Landmark_VeinRootsWild": (lambda: vein_roots(404, 18, 2100, 520), "none"),
    "SM_Landmark_FloatStones": (float_stones, "none"),
    "SM_Landmark_Brazier": (brazier, "box"),
    "SM_Landmark_RuinHouse": (ruin_house, "complex"),
    "SM_Landmark_ClayKiln": (clay_kiln, "complex"),
    "SM_Landmark_Still": (still, "box"),
    "SM_Landmark_Flume": (flume, "complex"),
    "SM_Landmark_WaterCrane": (water_crane, "complex"),
    "SM_Landmark_Lookout": (lookout, "complex"),
}
SKY = {"SM_Sky_Moon": (moon, "M_Sky_Moon"), "SM_Sky_RingBack": (lambda: venets(False), "M_Sky_Ring"),
       "SM_Sky_RingFront": (lambda: venets(True), "M_Sky_Ring"), "SM_Sky_Stars": (stars, "M_Sky_Stars")}


def build_assets():
    """HOE_LANDMARKS_ONLY="Chapel,Sky": пересобрать только эти меши."""
    only = [w for w in os.environ.get("HOE_LANDMARKS_ONLY", "").split(",") if w]
    materials = {s: base.eal.load_asset("%s/%s" % (base.MAT_DIR, v[0])) for s, v in base.SURFACES.items()}
    materials.update({s: base.eal.load_asset("%s/Materials/%s" % (kit.KIT, v[0])) for s, v in kit.SURFACES.items()})
    sky = {"M_Sky_Moon": build_sky_material("M_Sky_Moon", 0.75, 0.15, 2.2), "M_Sky_Ring": build_sky_material("M_Sky_Ring", 0.70, 0.0, 1.2),
           "M_Sky_Stars": build_sky_material("M_Sky_Stars", 1.6, 0.0, 1.6)}
    old, base.MESH_DIR = base.MESH_DIR, prov.MESH_DIR
    base.NO_NANITE = tuple(base.NO_NANITE) + tuple(SKY)
    out = {}
    try:
        for name, (fn, how) in list(MESHES.items()) + list(SKY.items()):
            path = "%s/%s" % (prov.MESH_DIR, name)
            if only and not any(w in name for w in only) and base.eal.does_asset_exist(path):
                out[name] = base.eal.load_asset(path)
                continue
            mesh = fn()
            dyn, slots = base.to_dynamic(mesh)
            collision = "none" if name in SKY else how
            sm = base.write_static_mesh(name, dyn, {"Sky": sky[how]} if name in SKY else materials, slots, collision)
            base.set_simple_collision(sm, collision, mesh)
            base.eal.save_loaded_asset(sm, False)
            out[name] = sm
            log("%s: %d треугольников" % (name, sum(len(p[3]) for p in mesh.parts.values())))
    finally:
        base.MESH_DIR = old
    return out


# ---------------------------------------------------------------------------
# Расстановка
# ---------------------------------------------------------------------------
def load_everything():
    lib = unreal.WorldPartitionBlueprintLibrary
    found = lib.get_actor_descs()
    descs = found[1] if isinstance(found, tuple) else found
    lib.load_actors([d.get_editor_property("guid") for d in descs])
    log("акторов на карте: %d" % len(base.actors.get_all_level_actors()))


def find_site(x, y, radius):
    """Самое ровное место рядом с (x, y): без путей, дорог, реки и лагерей."""
    camps = [a.get_actor_location() for a in base.actors.get_all_level_actors() if isinstance(a, unreal.HoeEnemySpawnPoint)]
    best = None
    for i in range(700):
        a, r = i * 2.4, 330.0 * math.sqrt(i)
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        if prov.near_rail(px, py)[0] < 3000 + radius or abs(px - prov.river_x(py)) < 6000 + radius or \
                prov.near_road(px, py)[0] < min(2900, 300 + radius):
            continue
        if any(math.hypot(c.x - px, c.y - py) < radius + 2500 for c in camps):
            continue
        hs = [prov.height(px + q * radius * math.cos(k * 0.785), py + q * radius * math.sin(k * 0.785))
              for k in range(8) for q in (0.35, 0.7, 1.0)]
        score = max(hs) - min(hs) + r * 0.004
        if best is None or score < best[0]:
            best = (score, px, py)
    if best is None:
        raise RuntimeError("нет места у (%d, %d)" % (x, y))
    log("площадка (%.0f, %.0f), перепад %.0f см" % (best[1], best[2], best[0]))
    return best[1], best[2]


def clear_trees(circles):
    n = 0
    for a in base.actors.get_all_level_actors():
        if not a.get_actor_label().startswith("Forest_"):
            continue
        for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent):
            drop = []
            for i in range(c.get_instance_count()):
                p = c.get_instance_transform(i, True).translation
                if any((p.x - x) ** 2 + (p.y - y) ** 2 < r * r for x, y, r in circles):
                    drop.append(i)
            if drop:
                a.modify()
                c.remove_instances(drop)
                n += len(drop)
    log("убрано деревьев и камней: %d" % n)


def mark(a, always=False):
    a.set_editor_property("tags", [TAG])
    if always:
        prov.always_loaded(a)
    return a


def put(sm, label, x, y, yaw=0.0, dz=0.0, always=False):
    return mark(base.place_mesh(sm, label, "Landmarks", (x, y, prov.height(x, y) + dz), yaw), always)


def fire(label, x, y, z, radius=1100.0, candelas=22.0, color=None):
    a = mark(base.spawn(unreal.PointLight, label, "Landmarks", (x, y, z)))
    c = a.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS)
    c.set_intensity(candelas)
    c.set_light_color(unreal.LinearColor(*(color or (1.0, 0.50, 0.16)), 1))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(False)


def smoke(label, x, y, z, power):
    a = mark(prov.actor(unreal.HoeSmokeSource, label, "Dressing/Landmarks", (x, y, z)))
    a.set_editor_property("power", power)


def place(m):
    for a in [a for a in base.actors.get_all_level_actors() if a.actor_has_tag(TAG)]:
        base.actors.destroy_actor(a)
    circles = []

    # Небо
    at = tuple(k * SKY_DISTANCE for k in VIEW)
    for order, name in enumerate(("SM_Sky_RingBack", "SM_Sky_Moon", "SM_Sky_RingFront")):
        a = mark(base.place_mesh(m[name], name[3:], "Landmarks", at), True)
        c = a.static_mesh_component
        c.set_collision_profile_name("NoCollision")
        c.set_editor_property("translucency_sort_priority", -30 + order)
        for flag in ("cast_shadow", "affect_dynamic_indirect_lighting", "affect_distance_field_lighting", "visible_in_ray_tracing",
                     "can_ever_affect_navigation"):
            c.set_editor_property(flag, False)

    # Молельня и укрощённый Осколок в кольце огней
    x, y = find_site(-56000, -15000, 2600)
    circles.append((x, y, 3000))
    ex, ey = x + 1300, y
    put(m["SM_Landmark_Chapel"], "Chapel_Synod", x - 1100, y - 200, 35, 30, True)
    put(m["SM_Landmark_ShardEgg"], "Chapel_Shard", ex, ey, 0, -40, True)
    put(m["SM_Landmark_VeinRootsCalm"], "Chapel_Roots", ex, ey)
    for k in range(12):
        a = 2 * math.pi * k / 12
        bx, by = ex + 830 * math.cos(a), ey + 830 * math.sin(a)
        put(m["SM_Landmark_Brazier"], "Chapel_Brazier_%02d" % k, bx, by, 40 * k)
        if k % 3 == 0:
            fire("Chapel_Fire_%02d" % k, bx, by, prov.height(bx, by) + 230)
    chapel_at = (round(x), round(y))

    # Пятно прорастания: дикий Осколок, брошенный дом, парящие камни
    x, y = find_site(88000, 11000, 2800)
    circles.append((x, y, 3300))
    put(m["SM_Landmark_ShardEgg"], "Sprout_Shard", x, y, 70, -60, True)
    put(m["SM_Landmark_VeinRootsWild"], "Sprout_Roots", x, y)
    put(m["SM_Landmark_FloatStones"], "Sprout_Stones", x, y).static_mesh_component.set_collision_profile_name("NoCollision")
    put(m["SM_Landmark_RuinHouse"], "Sprout_House", x - 1750, y - 900, -60, 20)
    for k in range(3):
        fire("Sprout_Glow_%d" % k, x + 750 * math.cos(2.1 * k), y + 750 * math.sin(2.1 * k), prov.height(x, y) + 260, 1500, 26,
             (0.10, 0.90, 0.95))
    sprout_at = (round(x), round(y))

    # Смоляная Заимка: печи, куб, жёлоб, бочки
    x, y = -131900.0, 5200.0
    circles.append((x + 100, y, 1900))
    for k, (dx, dy, yaw) in enumerate(((300, -1000, 170), (520, -50, 185), (260, 950, 200))):
        put(m["SM_Landmark_ClayKiln"], "Tar_Kiln_%d" % k, x + dx, y + dy, yaw)
        smoke("Tar_Smoke_%d" % k, x + dx, y + dy, prov.height(x + dx, y + dy) + 470, (0.55, 0.8, 0.35)[k])
        fire("Tar_Fire_%d" % k, x + dx - 380, y + dy, prov.height(x, y) + 90, 900, 14)
    put(m["SM_Landmark_Still"], "Tar_Still", x - 420, y - 480, 180)
    for k in range(5):
        put(m["SM_Landmark_Flume"], "Tar_Flume_%d" % k, x - 900, y - 1200 + k * 600, 90)
    ash = {n: base.eal.load_asset("%s/SM_Ashwood_%s" % (base.MESH_DIR, n)) for n in ("TarBarrel", "LogPile", "Cart")}
    rng = random.Random(18)
    for k in range(14):
        put(ash["TarBarrel"], "Tar_Barrel_%02d" % k, x - 480 + (k % 5) * 84, y + 180 + (k // 5) * 86 + rng.uniform(-8, 8), 33 * k)
    for k in range(3):
        put(ash["LogPile"], "Tar_Logs_%d" % k, x - 350 + 40 * k, y + 1000 + k * 330, 4 * k)
    put(ash["Cart"], "Tar_Cart", x - 500, y - 1150, 65)

    # Станции: водоколонка со стороны пути, вышка за посёлком
    for label, cx, cy in (("BorPassazh", prov.MAIN_X + 360, -450), ("Zaimka", -140360, 9800), ("Kordon", 139640, 9800)):
        put(m["SM_Landmark_WaterCrane"], "Crane_" + label, cx, cy, 90)
    for label, tx, ty in (("BorPassazh", -3500, 2300), ("Zaimka", -134000, -3200), ("Kordon", 146800, 5200)):
        put(m["SM_Landmark_Lookout"], "Lookout_" + label, tx, ty, 0, 0, True)
        circles.append((tx, ty, 650))

    # Огни по берегу озера у шпиля
    for k in range(16):
        a = math.radians(95 + k * 170 / 15.0)
        r = 1.22 * base.lake_radius(a)
        bx, by = base.LAKE[0] + 1120 * r * math.cos(a), base.LAKE[1] + 1450 * r * math.sin(a)
        put(m["SM_Landmark_Brazier"], "Lake_Brazier_%02d" % k, bx, by, 50 * k)
        if k % 4 == 1:
            fire("Lake_Fire_%02d" % k, bx, by, 230)
    clear_trees(circles)
    log("молельня %s, прорастание %s" % (chapel_at, sprout_at))


def build():
    meshes = build_assets()
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(prov.MAP_PATH):
        raise RuntimeError("не открыта карта " + prov.MAP_PATH)
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    prov.build_heights()
    base.height = prov.height
    load_everything()
    place(meshes)
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")
    log("готово")


if __name__ == "__main__":
    # HOE_SKY_ONLY=1: только модели и материалы неба, карту не трогать.
    if os.environ.get("HOE_SKY_ONLY"):
        os.environ["HOE_LANDMARKS_ONLY"] = "Stars"
        build_assets()
        log("небо готово")
    else:
        build()
