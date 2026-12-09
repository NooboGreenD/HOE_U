"""Личный транспорт и прокатный двор (docs/22, docs/43): модели SM_Kit_*. Запускается из build_transport.py.

Ездовое стоит началом на земле, мордой на +X. Подвижные части отдельными моделями, начало в суставе или в оси колеса;
места суставов повторяет таблица в HoeMount.cpp. <Имя>Show: всё собрано в одну модель, она стоит в стойле и снимается для окна проката.
"""
import math

import build_kit_meshes as kit
import dress_borpassazh_level as base

Mesh = base.Mesh

# Материалы, которых нет в наборе: (имя, цвет, шероховатость, металл, свечение).
SURFACES = {
    "HorseCoat": ("MI_Kit_HorseCoat", (0.120, 0.052, 0.024), 0.62, 0, 0),
    "StagCoat": ("MI_Kit_StagCoat", (0.135, 0.085, 0.050), 0.85, 0, 0),
    "Mane": ("MI_Kit_Mane", (0.016, 0.012, 0.010), 0.72, 0, 0),
    "Copper": ("MI_Kit_Copper", (0.360, 0.130, 0.062), 0.38, 1, 0),
    "Rubber": ("MI_Kit_Rubber", (0.020, 0.018, 0.017), 0.90, 0, 0),
}


# ---------------------------------------------------------------------------
# Гладкие тела
# ---------------------------------------------------------------------------
def unit(v):
    n = math.sqrt(sum(k * k for k in v)) or 1.0
    return tuple(k / n for k in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def loft(m, mat, path, sides=16, shade=0.82):
    """Тело вдоль линии в плоскости XZ. path: (x, y, z, полуширина по Y, полувысота поперёк линии). Концы закруглены, грани сглажены."""
    n = len(path)
    rows = []
    for i, (x, y, z, w, h) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(n - 1, i + 1)]
        d = unit((b[0] - a[0], b[1] - a[1], b[2] - a[2]))
        side = unit(cross((0, 0, 1), d)) if abs(d[2]) < 0.98 else (0.0, 1.0, 0.0)
        up = cross(d, side)
        rows.append([tuple((x, y, z)[k] + w * math.cos(t) * side[k] + h * math.sin(t) * up[k] for k in range(3))
                     for t in (2 * math.pi * j / sides for j in range(sides))])
    part = m.parts.setdefault(mat, ([], [], [], []))
    first = len(part[0])
    verts = [q for row in rows for q in row] + [tuple(path[0][:3]), tuple(path[-1][:3])]
    tris = []
    for i in range(n - 1):
        for j in range(sides):
            k = (j + 1) % sides
            a, b, c, d = i * sides + j, i * sides + k, (i + 1) * sides + j, (i + 1) * sides + k
            tris += [(a, b, c), (b, d, c)]
    for j in range(sides):
        k = (j + 1) % sides
        tris += [(n * sides, k, j), (n * sides + 1, (n - 1) * sides + j, (n - 1) * sides + k)]
    nrm = [[0.0, 0.0, 0.0] for _ in verts]
    mids = [tuple(p[:3]) for p in path]
    out = []
    for t in tris:
        a, b, c = (verts[i] for i in t)
        f = cross(tuple(c[k] - a[k] for k in range(3)), tuple(b[k] - a[k] for k in range(3)))      # как в Mesh.face
        out.append((t, f))
    # Обход один на всё тело: сторона проверяется по первой большой грани.
    vote = 0.0
    for t, f in out[:(n - 1) * sides * 2]:
        c = tuple(sum(verts[i][k] for i in t) / 3 for k in range(3))
        mid = mids[min(t) // sides]
        vote += sum((c[k] - mid[k]) * f[k] for k in range(3))
    for t, f in out:
        if vote < 0:
            t, f = (t[0], t[2], t[1]), tuple(-k for k in f)
        for i in t:
            for k in range(3):
                nrm[i][k] += f[k]
        part[3].append(tuple(i + first for i in t))
    part[0].extend(verts)
    part[1].extend(unit(v) for v in nrm)
    low, high = min(q[2] for q in verts), max(q[2] for q in verts)
    part[2].extend(shade * (0.72 + 0.28 * (q[2] - low) / max(1.0, high - low)) for q in verts)


def ball(m, mat, at, size, shade=0.82):
    loft(m, mat, [(at[0] + size[0] * math.sin(t), at[1], at[2], size[1] * max(0.05, math.cos(t)), size[2] * max(0.05, math.cos(t)))
                  for t in (math.pi * (k / 8.0 - 0.5) for k in range(9))], 14, shade)


def strap(m, mat, x, z, w, h, width=5.0, sides=18, span=(0, 360), tilt=0.0):
    """Ремень вокруг туловища: эллипс в плоскости YZ, толщина 1,6 см."""
    a0, a1 = span
    n = max(2, round(sides * (a1 - a0) / 360.0))
    pts = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        for grow, inner in ((1.6, False),):
            quad = []
            for t, dx in ((a, -width / 2), (a, width / 2), (b, width / 2), (b, -width / 2)):
                quad.append((x + dx + tilt * math.sin(t), (w + grow) * math.cos(t), z + (h + grow) * math.sin(t)))
            m.face(mat, quad, (x, 0, z), 0.8)


def mirror(m, put):
    for s in (-1, 1):
        put(s)


# ---------------------------------------------------------------------------
# Лошадь и лесной латунник
# ---------------------------------------------------------------------------
# Суставы: плечо и бедро (x, y, z), длина верхней части. Те же числа в HoeMount.cpp.
HORSE = {"neck": (62, 0, 132), "tail": (-82, 0, 137), "front": (48, 15, 106, 54), "hind": (-56, 16, 112, 56)}
STAG = {"neck": (56, 0, 136), "tail": (-72, 0, 138), "front": (44, 13, 110, 56), "hind": (-50, 14, 116, 58)}


def profile(path, x):
    """Обхват туловища в сечении x: (z, полуширина, полувысота)."""
    for a, b in zip(path, path[1:]):
        if a[0] <= x <= b[0]:
            f = (x - a[0]) / (b[0] - a[0])
            return tuple(a[k] + (b[k] - a[k]) * f for k in (2, 3, 4))
    raise ValueError(x)


def saddle(m, top, path):
    """Вальтрап, седло с луками, подпруга, тюк за седлом."""
    z, w, h = profile(path, 0)

    def cloth(x, t, grow):
        cz, cw, ch = profile(path, x)
        return (x, (cw + grow) * math.cos(t), cz + (ch + grow) * math.sin(t))
    cols, rows = [-40 + 68 * k / 6.0 for k in range(7)], [math.radians(-10 + 200 * k / 16.0) for k in range(17)]
    for grow, mat, pad in ((2.4, "Brass", 1.5), (3.0, "RedCloth", 0.0)):       # вальтрап лежит по спине, кант латунный
        for a, b in zip(cols, cols[1:]):
            for t0, t1 in zip(rows, rows[1:]):
                a1, b1 = a - pad * (a == cols[0]), b + pad * (b == cols[-1])
                m.face(mat, [cloth(a1, t0, grow), cloth(b1, t0, grow), cloth(b1, t1, grow), cloth(a1, t1, grow)], (a, 0, z), 0.75)
    loft(m, "Leather", [(-34, 0, top + 9, 6, 2), (-30, 0, top + 8, 17, 5), (-20, 0, top + 3, 18, 5), (-4, 0, top + 1, 15, 5), (10, 0, top + 4, 12, 5), (17, 0, top + 9, 7, 4), (19, 0, top + 12, 3, 2)], 14)
    m.tube("Brass", (18, 0, top + 10), (21, 0, top + 18), 2.4, 2.8, 8)
    strap(m, "Leather", 4, z, w + 2.4, h + 2.4, 7, 28)

    def side(s):
        loft(m, "Leather", [(-2, s * (w - 2), z + h * 0.62, 2.4, 14), (0, s * (w + 3.4), z + h * 0.35, 2.4, 16), (1, s * (w + 5.4), z, 2.0, 16), (3, s * (w + 4.4), z - h * 0.45, 1.6, 12), (4, s * (w + 3), z - h * 0.55, 1, 6)], 12)
        m.tube("Leather", (4, s * (w + 3), z - 4), (6, s * (w + 6), z - 34), 1.3, 1.3, 5)          # путлище и стремя
        kit.ring(m, "Brass", (6, s * (w + 6), z - 41), 6.5, 0.9, 10, "x")
        loft(m, "Leather", [(-60, s * (w - 1), z + 2, 4, 9), (-56, s * (w + 3), z + 1, 7, 13), (-40, s * (w + 3.5), z + 1, 7, 13), (-36, s * (w + 1), z + 2, 4, 9)], 10)
        m.box("Brass", (-48, s * (w + 10.5), z + 3), (4, 1.2, 5))
    mirror(m, side)
    m.tube("Canvas", (-47, -25, top + 8), (-47, 25, top + 8), 8.5, 8.5, 12)
    for y in (-14, 14):
        m.tube("Leather", (-47, y - 1.5, top + 8), (-47, y + 1.5, top + 8), 9.2, 9.2, 12)


HORSE_BODY = [(-90, 0, 128, 5, 8), (-86, 0, 126, 17, 19), (-74, 0, 124, 25, 26), (-56, 0, 124, 28, 29), (-32, 0, 121, 27, 28), (-6, 0, 118, 28, 29), (22, 0, 118, 27, 30),
              (44, 0, 121, 25, 31), (60, 0, 124, 21, 29), (72, 0, 124, 14, 21), (78, 0, 123, 5, 9)]


def horse_body():
    m = Mesh(970)
    loft(m, "HorseCoat", HORSE_BODY, 24)
    mirror(m, lambda s: loft(m, "HorseCoat", [(-68, s * 14, 140, 5, 5), (-64, s * 16, 130, 13, 16), (-58, s * 17, 114, 13, 17), (-56, s * 16, 98, 9, 12)], 12))
    mirror(m, lambda s: loft(m, "HorseCoat", [(38, s * 12, 140, 5, 6), (44, s * 15, 128, 11, 15), (49, s * 16, 112, 11, 14), (49, s * 15, 98, 8, 10)], 12))
    strap(m, "Leather", 66, 125, 18, 25, 5)
    saddle(m, 150, HORSE_BODY)
    return m


def horse_head():
    """Начало в основании шеи."""
    m = Mesh(971)
    loft(m, "HorseCoat", [(-14, 0, -16, 15, 22), (0, 0, -2, 16, 25), (16, 0, 16, 13, 20), (32, 0, 36, 11, 16), (45, 0, 54, 9, 13), (52, 0, 62, 5, 8)], 16)
    loft(m, "HorseCoat", [(38, 0, 69, 4, 6), (43, 0, 66, 9, 12), (54, 0, 59, 10.5, 14), (68, 0, 47, 9, 11), (82, 0, 35, 7, 8.5), (93, 0, 25, 7, 7.5), (99, 0, 19, 4, 4)], 16)
    loft(m, "Mane", [(98, 0, 24, 3.4, 2), (96, 0, 19, 5.5, 4), (92, 0, 16, 4, 3)], 10)
    for k in range(9):                                                      # грива
        t = k / 8.0
        x, z = -6 + 44 * t, 20 + 52 * t
        loft(m, "Mane", [(x, 0, z + 6, 2.4, 5), (x - 3, 5, z - 4, 2.6, 6), (x - 2, 12 - 2 * t, z - 17, 1.6, 5), (x, 13 - 2 * t, z - 27, 0.5, 2)], 8)
    loft(m, "Mane", [(45, 0, 76, 4, 3), (56, 0, 70, 4, 3), (66, 0, 59, 1.5, 1)], 8)

    def side(s):
        loft(m, "HorseCoat", [(42, s * 6, 72, 3.4, 3), (43, s * 7.5, 80, 3.0, 4), (45, s * 7, 89, 0.6, 1)], 8)
        ball(m, "Coal", (60, s * 9.2, 60), (2.6, 1.8, 2.4))
        ball(m, "Mane", (94, s * 5.0, 25), (2.0, 1.4, 1.8))
        m.tube("Leather", (46, s * 9, 70), (84, s * 8.6, 31), 1.0, 1.0, 5)
        kit.ring(m, "Brass", (86, s * 8.2, 27), 2.8, 0.7, 8, "y")
        m.tube("Leather", (86, s * 8.4, 26), (34, s * 12, 22), 0.7, 0.7, 4)     # поводья
        m.tube("Leather", (34, s * 12, 22), (-30, s * 7, 34), 0.7, 0.7, 4)
    mirror(m, side)
    for x, z, w, h in ((82, 36, 8.2, 9.2), (52, 61, 11, 14.5)):
        for k in range(12):
            a, b = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            m.tube("Leather", (x + h * 0.62 * math.sin(a), w * math.cos(a), z + h * 0.78 * math.sin(a)), (x + h * 0.62 * math.sin(b), w * math.cos(b), z + h * 0.78 * math.sin(b)), 1.0, 1.0, 4)
    return m


def horse_tail():
    m = Mesh(972)
    loft(m, "Mane", [(6, 0, 1, 4, 4), (-5, 0, 2, 5, 5), (-14, 0, -12, 6, 6), (-18, 0, -34, 7, 7), (-17, 0, -58, 6, 6), (-14, 0, -76, 2, 2)], 12)
    return m


def leg_upper(coat, length, front, thin=1.0):
    """Начало в плече или бедре, вниз до запястья или скакательного сустава."""
    m = Mesh(973)
    bow = 5.0 if front else -9.0
    w = (9.0, 8.5, 6.0, 5.0) if front else (11.0, 10.0, 6.5, 5.0)
    loft(m, coat, [(0, 0, 10, w[0] * 0.5, w[0] * 0.6), (0, 0, 2, w[0] * thin, w[0] * 1.35 * thin), (bow * 0.5, 0, -length * 0.35, w[1] * 0.9 * thin, w[1] * 1.15 * thin),
                   (bow * 0.3, 0, -length * 0.72, w[2] * 0.85 * thin, w[2] * thin), (0, 0, -length, w[3] * thin, w[3] * 1.15 * thin), (0, 0, -length - 5, 3 * thin, 3 * thin)], 12)
    return m


def leg_lower(coat, length, sock, hoof, thin=1.0):
    """Начало в запястье или скакательном суставе, копыто внизу на -length."""
    m = Mesh(974)
    loft(m, coat, [(0, 0, 5, 3.2 * thin, 3.5 * thin), (0, 0, 0, 5.2 * thin, 5.8 * thin), (0, 0, -8, 4.0 * thin, 4.6 * thin), (-1, 0, -length * 0.6, 3.1 * thin, 3.6 * thin)], 12)
    loft(m, sock, [(-1, 0, -length * 0.55, 3.2 * thin, 3.7 * thin), (-1, 0, -length * 0.76, 4.3 * thin, 5.0 * thin), (3, 0, -length + 9, 4.0 * thin, 4.6 * thin), (4, 0, -length + 7, 2, 2)], 12)
    if hoof == "stag":                              # раздвоенное копыто
        for s in (-1, 1):
            m.tube("Mane", (4, s * 2.4, -length + 9), (7, s * 2.8, -length), 2.2, 2.9, 8)
    else:
        m.tube("Mane", (3, 0, -length + 10), (6, 0, -length + 1.2), 4.6, 6.6, 12)
        m.tube("Steel", (6, 0, -length + 1.2), (6, 0, -length), 6.8, 6.8, 12)
    return m


STAG_BODY = [(-78, 0, 130, 5, 7), (-74, 0, 129, 15, 17), (-64, 0, 127, 21, 23), (-48, 0, 126, 23, 26), (-26, 0, 124, 22, 24), (-2, 0, 121, 23, 26), (22, 0, 121, 24, 28),
             (42, 0, 125, 22, 29), (56, 0, 129, 18, 26), (66, 0, 130, 11, 17), (71, 0, 130, 4, 7)]


def stag_body():
    m = Mesh(980)
    loft(m, "StagCoat", STAG_BODY, 24)
    mirror(m, lambda s: loft(m, "StagCoat", [(-60, s * 11, 142, 5, 5), (-57, s * 13, 133, 11, 14), (-52, s * 14, 118, 11, 14), (-50, s * 14, 104, 8, 10)], 12))
    mirror(m, lambda s: loft(m, "StagCoat", [(35, s * 10, 144, 5, 6), (40, s * 12, 132, 10, 13), (45, s * 14, 116, 9, 12), (45, s * 13, 104, 7, 9)], 12))
    loft(m, "FurLight", [(-81, 0, 124, 3, 6), (-78, 0, 126, 10, 13), (-74, 0, 127, 11, 14)], 12)     # светлое зеркало
    for k in range(7):                              # тонкая латунь проступает по хребту
        m.tube("Brass", (-62 + 5 * k, 0, 150 - 0.5 * k), (-67 + 5 * k, 0, 157 - 0.5 * k), 1.8, 0.4, 6)
    strap(m, "Leather", 58, 130, 17.5, 25, 5)
    saddle(m, 150, STAG_BODY)
    return m


def stag_head():
    m = Mesh(981)
    loft(m, "StagCoat", [(-12, 0, -14, 12, 20), (0, 0, 0, 13, 22), (12, 0, 20, 11, 17), (22, 0, 42, 9, 13), (30, 0, 61, 7.5, 10), (34, 0, 70, 4, 6)], 16)
    for k in range(10):                             # густая грива на горле
        t = k / 9.0
        loft(m, "Fur", [(10 + 22 * t, 0, -18 + 66 * t, 7 - 3 * t, 5), (14 + 20 * t, 0, -28 + 66 * t, 5 - 2 * t, 4), (15 + 18 * t, 0, -38 + 66 * t, 1, 1)], 8)
    loft(m, "StagCoat", [(22, 0, 76, 3, 5), (26, 0, 74, 8, 10), (36, 0, 70, 9, 11), (48, 0, 62, 7, 8.5), (60, 0, 54, 5.2, 6), (68, 0, 49, 4.8, 5.2), (72, 0, 46, 2.5, 3)], 14)
    ball(m, "Coal", (71, 0, 49), (3.0, 3.6, 2.8))

    def side(s):
        loft(m, "StagCoat", [(26, s * 7, 78, 2.6, 3), (21, s * 15, 83, 3.2, 4.6), (16, s * 23, 88, 0.6, 1)], 8)
        ball(m, "Coal", (42, s * 8.0, 70), (2.2, 1.6, 2.0))
        # Рога тонкие, латунные, с холодным просветом у основания не светятся: домашняя порода спокойна (docs/22 §2).
        q = [(30, s * 5, 82), (22, s * 15, 100), (10, s * 33, 124), (4, s * 44, 150), (14, s * 45, 176), (26, s * 38, 192)]
        for (a, b, r0, r1) in zip(q, q[1:], (3.0, 2.7, 2.5, 2.1, 1.6), (2.7, 2.5, 2.1, 1.6, 0.5)):
            m.tube("Brass", a, b, r0, r1, 8)
        for a, b in (((27, s * 8, 88), (48, s * 12, 104)), ((22, s * 15, 100), (40, s * 22, 122)), ((10, s * 33, 124), (30, s * 42, 148)),
                     ((4, s * 44, 150), (-14, s * 52, 170)), ((6, s * 45, 158), (-2, s * 56, 186)), ((14, s * 45, 176), (8, s * 48, 200))):
            mid = tuple((a[k] + b[k]) / 2 + (0, 0, -3)[k] for k in range(3))
            m.tube("Brass", a, mid, 2.0, 1.6, 7)
            m.tube("Brass", mid, b, 1.6, 0.4, 7)
        m.tube("Leather", (30, s * 8.6, 77), (60, s * 6.2, 56), 0.9, 0.9, 5)
        kit.ring(m, "Brass", (61, s * 6.4, 53), 2.4, 0.6, 8, "y")
        m.tube("Leather", (61, s * 6.6, 52), (20, s * 12, 22), 0.7, 0.7, 4)
        m.tube("Leather", (20, s * 12, 22), (-28, s * 7, 30), 0.7, 0.7, 4)
    mirror(m, side)
    for x, z, w, h in ((59, 55, 6.4, 7.0), (36, 70, 9.6, 11.6)):
        for k in range(12):
            a, b = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            m.tube("Leather", (x + h * 0.5 * math.sin(a), w * math.cos(a), z + h * 0.86 * math.sin(a)), (x + h * 0.5 * math.sin(b), w * math.cos(b), z + h * 0.86 * math.sin(b)), 0.9, 0.9, 4)
    return m


def stag_tail():
    m = Mesh(982)
    loft(m, "StagCoat", [(6, 0, 1, 3.5, 3.5), (-4, 0, 0, 4.5, 4), (-10, 0, -9, 4, 3.5), (-12, 0, -19, 1, 1)], 10)
    return m


# ---------------------------------------------------------------------------
# Паромотоколяска (tr-05): два больших колеса впереди, одно сзади
# ---------------------------------------------------------------------------
MOTOR = {"front": (72, 66, 48), "rear": (-104, 0, 38)}


def wheel(r, width, spokes):
    """Колесо вдоль Y, начало в оси: шина, обод, спицы в два ряда."""
    m = Mesh(990)
    kit.ring(m, "Rubber", (0, 0, 0), r - width * 0.45, width * 0.5, 28, "y")
    kit.ring(m, "Copper", (0, 0, 0), r - width * 0.95, width * 0.22, 28, "y")
    m.tube("Steel", (0, -7, 0), (0, 7, 0), 5.5, 5.5, 12)
    m.tube("Brass", (0, -9, 0), (0, 9, 0), 3, 3, 10)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        s = 1 if k % 2 else -1
        rim = r - width
        m.tube("Steel", (4 * math.cos(a + 0.5 * s), s * 5, 4 * math.sin(a + 0.5 * s)), (rim * math.cos(a), 0, rim * math.sin(a)), 0.55, 0.55, 4)
    return m


def gauge(m, x, y, z, r, out=(-1, 0, 0)):
    q = (x + out[0] * 4, y + out[1] * 4, z + out[2] * 4)
    m.tube("Brass", (x, y, z), q, r, r, 14)
    e = (q[0] + out[0] * 0.5, q[1] + out[1] * 0.5, q[2] + out[2] * 0.5)
    m.tube("Paper", q, e, r * 0.82, r * 0.82, 14)
    m.tube("Coal", e, (e[0] + out[0] * 0.5, e[1] + out[1] * 0.5 + r * 0.4, e[2] + r * 0.5), 0.6, 0.3, 4)


def motor_body():
    m = Mesh(991)
    bz, r = 96, 35
    # Рама
    for s in (-1, 1):
        limb = [(112, s * 24, 46), (-30, s * 24, 46), (-70, s * 15, 44), (-104, s * 13, 38)]
        for a, b in zip(limb, limb[1:]):
            m.tube("BlackMetal", a, b, 3.4, 3.4, 7)
        m.tube("BlackMetal", (-104, s * 13, 38), (-78, s * 14, 78), 2.2, 2.2, 6)
        m.box("Timber", (-22, s * 34, 36), (50, 18, 4))                          # подножка
        m.tube("BlackMetal", (-22, s * 24, 46), (-22, s * 34, 38), 2, 2, 6)
        for x in (84, 24):
            m.box("BlackMetal", (x, s * 19, 60), (10, 8, 28))
    m.tube("Steel", (-104, -14, 38), (-104, 14, 38), 2.4, 2.4, 8)
    m.tube("Steel", (72, -62, 48), (72, 62, 48), 3.2, 3.2, 8)
    m.box("BlackMetal", (70, 0, 46), (70, 46, 8))
    # Котёл лежит вдоль, днища выпуклые, швы в заклёпках
    loft(m, "Copper", [(8, 0, bz, 6, 6), (9, 0, bz, r * 0.75, r * 0.75), (14, 0, bz, r, r), (60, 0, bz, r, r), (106, 0, bz, r, r), (111, 0, bz, r * 0.9, r * 0.9), (115, 0, bz, r * 0.55, r * 0.55), (116, 0, bz, 5, 5)], 26)
    for x in (16, 60, 104):
        m.tube("Copper", (x - 3, 0, bz), (x + 3, 0, bz), r + 1.0, r + 1.0, 26)
        for k in range(22):
            a = 2 * math.pi * k / 22
            c, s = math.cos(a), math.sin(a)
            m.tube("Brass", (x, (r + 0.6) * c, bz + (r + 0.6) * s), (x, (r + 2.4) * c, bz + (r + 2.4) * s), 1.2, 0.7, 5)
    m.tube("Copper", (44, 0, bz + r - 3), (44, 0, bz + r + 42), 6.6, 6.0, 14)     # труба
    m.tube("BlackMetal", (44, 0, bz + r + 40), (44, 0, bz + r + 46), 7.6, 7.2, 14)
    m.tube("Coal", (44, 0, bz + r + 46), (44, 0, bz + r + 46.4), 5.8, 5.8, 12)
    m.tube("Copper", (82, 0, bz + r - 3), (82, 0, bz + r + 8), 13, 12, 16)         # люк
    m.tube("Brass", (82, 0, bz + r + 8), (82, 0, bz + r + 11), 14, 12, 16)
    m.tube("Brass", (82, 0, bz + r + 11), (82, 0, bz + r + 16), 1.6, 2.6, 8)
    for x, y in ((24, 0), (64, 10)):
        m.tube("Brass", (x, y, bz + r - 2), (x, y, bz + r + 11), 2.2, 2.2, 8)
        m.tube("Brass", (x, y, bz + r + 11), (x, y, bz + r + 13), 4.6, 3.6, 10)
    # Жильная колба спереди: стекло и латунь, внутри холодная жила (форсаж)
    cx, cy = 128, -6
    m.tube("Brass", (cx, cy, 62), (cx, cy, 70), 10, 11.5, 14)
    m.tube("Vein", (cx, cy, 72), (cx + 2, cy + 1, 100), 5, 3.6, 8)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.tube("Brass", (cx + 9.6 * math.cos(a), cy + 9.6 * math.sin(a), 69), (cx + 9.6 * math.cos(a), cy + 9.6 * math.sin(a), 103), 0.9, 0.9, 5)
        m.tube("Flesh", (cx + 5 * math.cos(a), cy + 5 * math.sin(a), 70), (cx + 2 * math.cos(a + 1.5), cy + 2 * math.sin(a + 1.5), 102), 1.5, 0.6, 5)
    m.tube("Brass", (cx, cy, 102), (cx, cy, 110), 11.5, 9, 14)
    m.tube("Brass", (cx, cy, 110), (cx, cy, 118), 4, 2.5, 8)
    pipe = [(cx, cy, 114), (cx, cy + 22, 114), (cx - 6, cy + 26, 108), (cx - 8, cy + 26, 56), (104, cy + 22, 50)]
    for a, b in zip(pipe, pipe[1:]):
        m.tube("Brass", a, b, 2.2, 2.2, 8)
    m.tube("Brass", (cx, cy, 62), (110, cy, 50), 3, 3, 8)
    m.box("BlackMetal", (112, 0, 50), (14, 56, 10))
    # Фонарь
    m.tube("Brass", (114, 22, 66), (126, 22, 66), 7, 9, 12)
    m.tube("Glow", (126, 22, 66), (126.6, 22, 66), 7.6, 7.6, 12)

    def side(s):
        # Крылья над большими колёсами
        pts = [math.radians(a) for a in range(-12, 193, 17)]
        for a, b in zip(pts, pts[1:]):
            q = [(72 + 56 * math.cos(t), s * y, 48 + 56 * math.sin(t)) for t, y in ((a, 56), (a, 77), (b, 77), (b, 56))]
            m.face("Copper", q, (72, s * 66, 48), 0.7)
            m.face("Copper", [(p[0] - 1.2 * math.cos(a), p[1], p[2] - 1.2 * math.sin(a)) for p in q], (72 + 200 * math.cos((a + b) / 2), s * 66, 48 + 200 * math.sin((a + b) / 2)), 0.45)
        m.tube("BlackMetal", (72, s * 34, 62), (72, s * 58, 103), 1.8, 1.8, 6)
        # Трубы и вентили вдоль котла
        m.tube("Brass", (14, s * 37, 78), (98, s * 37, 78), 2, 2, 8)
        for x in (30, 56, 80):
            m.tube("Brass", (x, s * 37, 78), (x, s * 36, 92), 1.6, 1.6, 6)
            kit.ring(m, "Brass", (x, s * 38, 95), 4, 0.8, 8, "y")
        m.tube("Steel", (72, s * 30, 52), (30, s * 30, 62), 3.2, 3.2, 8)         # цилиндр и шток
        m.tube("BlackMetal", (30, s * 30, 62), (8, s * 30, 66), 7, 7, 12)
    mirror(m, side)
    # Место водителя
    m.box("Copper", (-28, 0, 58), (46, 44, 24))
    m.box("Brass", (-28, 0, 70.5), (48, 46, 2))
    loft(m, "Leather", [(-52, 0, 75, 16, 4), (-48, 0, 75, 22, 6), (-28, 0, 75, 23, 6), (-10, 0, 74, 21, 5.5), (-6, 0, 74, 14, 3)], 14)
    loft(m, "Leather", [(-50, 0, 76, 20, 5), (-55, 0, 92, 23, 5.5), (-59, 0, 108, 21, 5), (-61, 0, 116, 12, 3)], 14)
    for y in (-12, 0, 12):                                                      # приборы перед водителем
        gauge(m, 4, y, 126 if y else 132, 5.6)
    m.tube("Brass", (6, -18, 120), (6, 18, 120), 1.6, 1.6, 8)
    # Рулевые рычаги
    for s in (-1, 1):
        for a, b in (((4, s * 8, 108), (-6, s * 20, 112)), ((-6, s * 20, 112), (-16, s * 21, 111))):
            m.tube("BlackMetal", a, b, 1.6, 1.6, 7)
        m.tube("Leather", (-12, s * 21, 111.4), (-22, s * 21, 110.5), 2.3, 2.3, 8)
    # Багаж над задним колесом
    m.box("Timber", (-98, 0, 82), (56, 50, 4))
    for s in (-1, 1):
        m.box("Timber", (-98, s * 24, 90), (56, 3, 12))
        m.box("Timber", (-98 + s * 27, 0, 90), (3, 50, 12))
    m.box("Leather", (-98, 0, 101), (46, 40, 32))
    for x in (-112, -84):
        m.box("Brass", (x, 0, 101), (4, 41.4, 33.2))
    m.tube("Canvas", (-98, -20, 123), (-98, 20, 123), 7, 7, 12)
    return m


# ---------------------------------------------------------------------------
# Прокатный двор
# ---------------------------------------------------------------------------
STALLS = (-470, -130, 210)      # середины трёх стойл по Y
COUNTER = (250, 470)            # где стоит стойка смотрителя: здесь начало AHoeRentYard


def rent_yard():
    """Навес 6,8 x 12,4 м, лицом на +X: три стойла, стойка смотрителя, коновязь, вывеска."""
    m = Mesh(995)
    x0, x1, half = -310, 290, 610
    back, front = 270, 350
    for y in (-600, -300, 40, 385, 600):
        m.box("Timber", (x1, y, front / 2 - 20), (20, 20, front + 40))
        m.box("Timber", (x0, y, back / 2 - 20), (20, 20, back + 40))
        m.tube("Timber", (x1, y, front - 70), (x1 - 70, y, front - 6), 6, 6, 5)
    m.box("Timber", (x1, 0, front), (22, 2 * half + 40, 22))
    m.box("Timber", (x0, 0, back), (22, 2 * half + 40, 22))
    for k in range(21):                                                         # задняя стена из досок
        y = -600 + 60 * k
        m.box("Timber" if k % 3 else "Wattle", (x0 - 8, y, 130), (6, 57, 262 + 6 * (k % 2)))
    for y, deep in ((-605, 1.0), (605, 1.0)):
        for k in range(10):
            x = x0 + 30 + 60 * k
            m.box("Timber", (x, y, 125 + 3.5 * k), (57, 6, 255 + 7 * k))
    n = 13                                                                      # кровля: тёс с нахлёстом
    tilt = math.degrees(math.atan2(front - back, x1 - x0))
    for k in range(n):
        y = -half - 30 + (2 * half + 60) * (k + 0.5) / n
        m.box("PaintRust" if k % 4 else "Timber", ((x0 + x1) / 2 + 20, y, (front + back) / 2 + 20 + 3 * (k % 2)), (740, (2 * half + 60) / n + 4, 7), 0, tilt)
    for y in (-300, 40, 385):                                                   # перегородки стойл
        for z in (45, 85, 125):
            m.box("Timber", (-20, y, z), (560, 8, 24))
    m.box("Soil", (-10, -115, 1.5), (590, 1000, 5))
    for y in STALLS:
        for k in range(26):                                                     # солома
            a = k * 2.4
            m.tube("Grass", (-180 + 130 * math.cos(a) * (k % 5) / 4, y + 120 * math.sin(a) * (k % 7) / 6, 5),
                   (-180 + 130 * math.cos(a) * (k % 5) / 4 + 26 * math.sin(a * 3), y + 120 * math.sin(a) * (k % 7) / 6 + 26 * math.cos(a * 3), 8), 1.6, 0.6, 4)
    for y in STALLS[:2]:                                                        # ясли с сеном
        m.box("Timber", (-272, y, 62), (50, 220, 34))
        m.blob("Grass", (-272, y, 84), (28, 100, 18), 12, 6, 0.16)
    for k in range(5):                                                          # уголь у места коляски
        m.blob("Coal", (-262 + 20 * (k % 2), 130 + 42 * k, 18), (34, 32, 26), 8, 5, 0.2)
    # Стойка смотрителя: прилавок, книга, фонарь, доска с ценами
    cx, cy = COUNTER
    m.box("Timber", (cx - 30, cy + 20, 52), (46, 190, 104))
    m.box("FreshWood", (cx - 30, cy + 20, 107), (66, 206, 7))
    for k in range(5):
        m.box("Wattle", (cx - 5, cy - 60 + 40 * k, 52), (5, 34, 92))
    m.box("Leather", (cx - 26, cy + 4, 113), (30, 40, 5))
    m.box("Paper", (cx - 26, cy + 4, 116), (28, 37, 2))
    m.tube("Brass", (cx - 30, cy + 70, 110), (cx - 30, cy + 70, 120), 9, 6, 10)
    m.tube("Glow", (cx - 30, cy + 70, 120), (cx - 30, cy + 70, 138), 5, 6, 8)
    m.tube("Brass", (cx - 30, cy + 70, 138), (cx - 30, cy + 70, 144), 8, 2, 10)
    m.box("Timber", (x0 + 4, cy + 20, 180), (8, 170, 110))
    for k in range(3):
        m.box("Paper", (x0 + 10, cy - 34 + 54 * k, 184), (3, 44, 70))
        for j in range(4):
            m.box("Coal", (x0 + 12, cy - 34 + 54 * k, 204 - 13 * j), (1, 32 - 6 * (j % 2), 3))
    for k in range(4):                                                          # сбруя на стене
        kit.ring(m, "Leather", (40 + 48 * k, 592, 185), 18, 2.4, 12, "y")
    kit.lantern(m, x1 + 34, 215, front - 70, 40)
    kit.lantern(m, x1 + 34, -300, front - 70, 40)
    # Коновязь и поилка перед навесом
    for y in (-560, -360, -160):
        m.tube("Timber", (x1 + 130, y, -40), (x1 + 130, y, 112), 8, 7, 8)
        kit.ring(m, "Steel", (x1 + 138, y, 84), 6, 1, 8, "x")
    m.tube("Timber", (x1 + 130, -590, 104), (x1 + 130, -130, 104), 6, 6, 8)
    m.box("Timber", (x1 + 70, -360, 26), (44, 230, 52))
    m.box("Water", (x1 + 70, -360, 47), (34, 218, 12))
    # Вывеска: ПРОКАТ
    board = Mesh(996)
    board.box("Timber", (0, 0, 0), (330, 10, 62))
    board.box("Brass", (0, 6, 33), (338, 5, 5))
    board.box("Brass", (0, 6, -33), (338, 5, 5))
    kit.sign(board, "ПРОКАТ", (0, 8, 0), 38, 1)
    kit.merge(m, board, (x1 + 112, -60, front + 62), -90)
    return m


# ---------------------------------------------------------------------------
# Сборка
# ---------------------------------------------------------------------------
def shown(parts):
    m = Mesh(999)
    for fn, at in parts:
        kit.merge(m, fn(), at)
    return m


def legs(coat, sock, hoof, j, thin):
    f, h = j["front"], j["hind"]
    return {"LegF": lambda: leg_upper(coat, f[3], True, thin), "LegFLow": lambda: leg_lower(coat, f[2] - f[3], sock, hoof, thin),
            "LegH": lambda: leg_upper(coat, h[3], False, thin), "LegHLow": lambda: leg_lower(coat, h[2] - h[3], sock, hoof, thin)}


def beast(name, body, head, tail, coat, sock, hoof, j, thin):
    parts = {"Body": body, "Head": head, "Tail": tail, **legs(coat, sock, hoof, j, thin)}
    stand = [(body, (0, 0, 0)), (head, j["neck"]), (tail, j["tail"])]
    for key, (x, y, z, up) in (("LegF", j["front"]), ("LegH", j["hind"])):
        for s in (-1, 1):
            stand += [(parts[key], (x, s * y, z)), (parts[key + "Low"], (x, s * y, z - up))]
    out = {"SM_Kit_%s%s" % (name, k): (fn, "none") for k, fn in parts.items()}
    out["SM_Kit_%sShow" % name] = (lambda: shown(stand), "none")
    return out


def front_wheel():
    return wheel(48, 9, 28)


def rear_wheel():
    return wheel(38, 9, 22)


KIT = {
    **beast("Horse", horse_body, horse_head, horse_tail, "HorseCoat", "Mane", "horse", HORSE, 1.0),
    **beast("Stag", stag_body, stag_head, stag_tail, "StagCoat", "Fur", "stag", STAG, 0.82),
    "SM_Kit_MotorBody": (motor_body, "none"),
    "SM_Kit_MotorWheelF": (front_wheel, "none"),
    "SM_Kit_MotorWheelR": (rear_wheel, "none"),
    "SM_Kit_MotorShow": (lambda: shown([(motor_body, (0, 0, 0)), (rear_wheel, MOTOR["rear"])] + [(front_wheel, (MOTOR["front"][0], s * MOTOR["front"][1], MOTOR["front"][2])) for s in (-1, 1)]), "none"),
    "SM_Kit_RentYard": (rent_yard, "complex"),
}
