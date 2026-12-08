"""Картинки окон инвентаря, верстака и операционной (docs/42 §7) по примерам ui-03, ui-05 и ui-18.

Запуск: python tools/ui/make_gear_textures.py <папка>. Нужен только Python, результат всегда одинаковый.
Значки самой экипировки снимает с моделей tools/ue-editor/render_gear_icons.py.
"""
import math
import os
import sys

from make_ui_textures import INK, Noise, box, brass, clamp, cover, mix, over, polygon, rivet, save

GOLD, STEEL, DARK, RED = (196, 150, 74), (150, 152, 150), (44, 32, 26), (150, 40, 28)
CYAN, BONE, WOOD, CLOTH = (70, 200, 206), (226, 210, 176), (140, 92, 52), (120, 130, 104)


def wood(x, y, n, rows=110.0):
    """Морёный дуб досками вдоль окна."""
    row = int(y / rows)
    t = n(x * 0.16 + row * 37.0, y * 2.4)
    c = mix((30, 18, 11), (74, 45, 27), clamp(t * 1.7 - 0.35))
    gap = min(y % rows, rows - y % rows)
    return tuple(v * (0.45 + 0.55 * clamp(gap / 3.0)) for v in c)


def desk(path, w, h):
    """Стол мастера во всё окно: доски и латунная окантовка с винтами."""
    n = Noise(w, h * 3, 46, 4, 51)

    def pixel(x, y):
        d = box(x, y, w / 2, h / 2, w / 2 - 3, h / 2 - 3, 16)
        if d > 2:
            return 0, 0, 0, 0
        p = over((0, 0, 0, 0), (8, 5, 3), cover(d - 1))
        far = math.hypot((x - w / 2) / w, (y - h / 2) / h)
        p = over(p, tuple(v * (1.25 - 0.95 * far) for v in wood(x, y, n)), cover(d + 14))
        if d > -18:
            p = over(p, brass(x, y, n, 0.25 * (0.5 - y / h) - 0.18), cover(d) * (1 - cover(d + 14)))
            p = over(p, (236, 200, 124), 0.5 * cover(abs(d + 2.5) - 0.8))
            p = over(p, (14, 9, 5), 0.8 * cover(abs(d + 15) - 1.6))
        for cx in (22, w / 2, w - 22):
            for cy in (22, h - 22):
                p = rivet(p, x, y, cx, 9 if cy == 22 and cx == w / 2 else h - 9 if cx == w / 2 else cy, 5.0)
        return p
    save(path, w, h, pixel)


def velvet(path, s, rim):
    """Отделение ящика: деревянный борт и зелёный бархат в тени борта. Середина тянется."""
    n, grain = Noise(s, s * 2, 34, 4, 52), Noise(s, s, 3, 2, 53)

    def pixel(x, y):
        d = box(x, y, s / 2, s / 2, s / 2 - 1, s / 2 - 1, 5)
        p = over((0, 0, 0, 0), mix((46, 27, 16), (98, 61, 36), n(x, y * 2.0)), cover(d))
        p = over(p, (170, 118, 68), 0.35 * cover(abs(d + 1.5) - 0.7))
        inner = d + rim
        cloth = mix((13, 34, 21), (30, 66, 40), clamp(n(x, y) * 1.4 - 0.2))
        shade = (1 - 0.6 * clamp(1 + inner / 12)) * (0.92 + 0.16 * grain(x, y))
        return over(p, tuple(v * shade for v in cloth), cover(inner))
    save(path, s, s, pixel)


def rim(path, s):
    """Белая кромка ячейки: цвет качества даёт игра."""
    def pixel(x, y):
        d = box(x, y, s / 2, s / 2, s / 2 - 3, s / 2 - 3, 4)
        glow = 0.30 * clamp(1 + d / 16) ** 2 * cover(d)
        return 255, 255, 255, max(glow, cover(abs(d + 1.5) - 1.5))
    save(path, s, s, pixel)


def paper(x, y, w, h, stain, tear, edge=8.0):
    d = box(x, y, w / 2, h / 2, w / 2 - edge, h / 2 - edge, 3) + (tear(x, y) - 0.45) * 6
    c = mix((240, 226, 192), (208, 182, 136), clamp((stain(x, y) - 0.4) * 2.2))
    c = mix(c, (146, 110, 68), 0.7 * clamp(1 + (d + 1) / 26) ** 2)
    p = over((0, 0, 0, 0), (0, 0, 0), 0.5 * clamp(0.5 - (box(x, y, w / 2 + 2, h / 2 + 3, w / 2 - edge, h / 2 - edge, 3)) / 6))
    return over(p, c, cover(d)), d


def sheet(path, w, h):
    """Лист чертежа или бирка: середина тянется."""
    stain, tear = Noise(w, h, 120, 4, 54), Noise(w, h, 18, 3, 55)
    save(path, w, h, lambda x, y: paper(x, y, w, h, stain, tear)[0])


def capsule(ax, ay, bx, by, ra, rb):
    dx, dy = bx - ax, by - ay
    q = dx * dx + dy * dy or 1.0

    def dist(x, y):
        t = clamp(((x - ax) * dx + (y - ay) * dy) / q)
        return math.hypot(x - ax - dx * t, y - ay - dy * t) - (ra + (rb - ra) * t)
    return dist


def atlas(path, w, h):
    """Анатомический лист: человек гравюрой. Места слотов на нём знает SHoeSurgery.cpp."""
    stain, tear = Noise(w, h, 170, 5, 56), Noise(w, h, 22, 3, 57)
    half = [  # Правая половина, середина тела на x = 0. Части: голова, шея, торс, рука, нога.
        capsule(0, 92, 0, 118, 40, 34), capsule(0, 128, 0, 146, 26, 20), capsule(0, 150, 0, 205, 21, 25),
        capsule(0, 205, 66, 218, 24, 30), capsule(30, 240, 34, 300, 52, 46), capsule(22, 300, 20, 388, 50, 42), capsule(24, 400, 30, 424, 46, 44),
        capsule(90, 224, 122, 330, 30, 23), capsule(122, 330, 160, 436, 23, 13), capsule(160, 440, 172, 470, 14, 13),
        capsule(172, 468, 178, 510, 7, 4), capsule(165, 470, 164, 514, 6, 4), capsule(178, 464, 191, 500, 6, 4), capsule(158, 462, 146, 488, 6, 4),
        capsule(38, 440, 50, 570, 46, 32), capsule(50, 570, 54, 700, 31, 18), capsule(54, 700, 62, 722, 17, 12),
    ]
    muscles = [capsule(14, 238, 62, 246, 16, 22), capsule(14, 306, 15, 310, 13, 13), capsule(14, 336, 15, 340, 13, 13), capsule(13, 366, 14, 380, 12, 11),
               capsule(58, 300, 46, 380, 10, 8), capsule(92, 226, 108, 270, 19, 15), capsule(112, 300, 122, 326, 12, 10), capsule(130, 350, 148, 410, 13, 7),
               capsule(44, 450, 48, 540, 22, 15), capsule(66, 450, 62, 540, 10, 8), capsule(52, 566, 52, 574, 13, 13), capsule(60, 600, 58, 670, 12, 7), capsule(40, 600, 46, 660, 9, 6),
               capsule(13, 100, 17, 100, 8, 8), capsule(0, 128, 8, 128, 2.5, 1.5)]
    ear = capsule(43, 100, 43, 110, 8, 6)
    # От гнёзд по краям листа к глазам, ушам и кистям.
    leads = [capsule(110, 82, 258, 101, 0, 0), capsule(110, 176, 260, 104, 0, 0), capsule(450, 82, 326, 103, 0, 0), capsule(450, 176, 326, 108, 0, 0),
             capsule(62, 372, 106, 466, 0, 0), capsule(498, 372, 454, 466, 0, 0)]

    def pixel(x, y):
        p, d = paper(x, y, w, h, stain, tear)
        if d > -12:
            return p
        u = abs(x - w / 2)
        dist = [f(u, y) for f in half]
        # Мягкое слияние частей, чтобы плечи и бёдра переходили плавно.
        body = -4.0 * math.log(sum(math.exp(-v / 4.0) for v in dist if v < 80) or 1e-9)
        body = min(body, ear(u, y))
        ink = cover(abs(body) - 1.2)
        if body < 0:
            p = over(p, (228, 206, 164), 0.55)
            depth = -body
            # Штрихи повторяют контур и редеют к середине.
            wave = abs((depth + 0.18 * y) % 5.0 - 2.5)
            side = 1.25 if x > w / 2 else 0.8
            ink = max(ink, side * 0.50 * clamp(1 - depth / 26) * cover(wave - 0.7))
            for m in muscles:
                v = m(u, y)
                if v < 0.8:
                    ink = max(ink, 0.62 * cover(abs(v) - 0.6), 0.34 * clamp(1 + v / 9) * cover(abs((x * 0.6 + y) % 4.6 - 2.3) - 0.6) * (v < 0))
            if 160 < y < 420:
                ink = max(ink, 0.5 * cover(u - 0.7))
        ink = max(ink, 0.8 * cover(min(f(x, y) for f in leads) - 0.6))
        return over(p, INK, 0.9 * clamp(ink))
    save(path, w, h, pixel)


def ring(path, s, lit):
    """Гнездо импланта: латунный обод; занятое светится жилой."""
    n, c, r = Noise(s, s, 26, 3, 58), s / 2, s / 2 - 10

    def pixel(x, y):
        q = math.hypot(x - c, y - c)
        p = (0, 0, 0, 0)
        if lit:
            p = over(p, CYAN, 0.75 * clamp(1 - (q - r) / 10) ** 2)
        p = over(p, (16, 10, 6), 0.8 * cover(q - r - 1.5))
        p = over(p, brass(x, y, n, 0.4 * (c - y) / r), cover(q - r))
        inner = r * 0.80
        p = over(p, (20, 13, 8), cover(q - inner - 1.5))
        back = mix((12, 52, 58), (28, 108, 114), clamp(1 - q / inner)) if lit else mix((52, 42, 32), (92, 76, 58), clamp(1.1 - (y / s)))
        p = over(p, back, cover(q - inner))
        return over(p, (244, 214, 150), 0.5 * cover(abs(q - r + 2) - 0.7))
    save(path, s, s, pixel)


def thermometer(path, w, h):
    """Прибор «вес жилы»: окно трубки прозрачное, столбик рисует игра. Окно по высоте от 40 до h-120."""
    n, c = Noise(w, h, 50, 4, 59), w / 2
    top, low = 40.0, h - 120.0

    def pixel(x, y):
        d = box(x, y, c, h / 2, c - 3, h / 2 - 3, 12)
        p = over((0, 0, 0, 0), (10, 7, 4), 0.7 * cover(d - 2))
        p = over(p, brass(x, y, n, 0.2 * (0.5 - y / h) - 0.25), cover(d))
        p = over(p, mix((214, 196, 154), (240, 226, 192), n(x, y)), cover(d + 12))
        p = over(p, INK, 0.7 * cover(abs(d + 12) - 0.9))
        if top <= y <= low:
            t = (low - y) / (low - top) * 20
            near = round(t)
            off = abs(t - near) * (low - top) / 20
            big = near % 5 == 0
            for side in (-1, 1):
                at = (x - c) * side
                p = over(p, INK if near < 15 else RED, cover(off - (1.2 if big else 0.6)) * cover(abs(at - (28 if big else 25)) - (9 if big else 6)))
        tube = box(x, y, c, (top + low + 40) / 2, 16, (low + 40 - top) / 2 + 8, 16)
        bulb = math.hypot(x - c, y - (h - 66)) - 34
        shape = min(tube, bulb)
        p = over(p, brass(x, y, n, 0.35 * (c - x) / 20), cover(shape))
        p = over(p, (30, 20, 12), cover(min(tube + 4, bulb + 6)))
        p = over(p, mix((10, 16, 18), (30, 92, 98), clamp(0.9 - math.hypot(x - c + 8, y - h + 76) / 26)), cover(bulb + 8))
        hole = cover(box(x, y, c, (top + low) / 2, 9, (low - top) / 2, 6))
        return p[:3] + (p[3] * (1 - hole),)
    save(path, w, h, pixel)


def drawer(path, w, h):
    """Ящик с сырьём: доска, латунная ручка снизу. Бока не тянутся."""
    n = Noise(w, h * 3, 30, 4, 60)

    def pixel(x, y):
        d = box(x, y, w / 2, h / 2, w / 2 - 2, h / 2 - 2, 4)
        p = over((0, 0, 0, 0), (8, 5, 3), 0.8 * cover(d - 1.5))
        c = mix((58, 35, 21), (116, 74, 44), clamp(n(x * 0.2, y * 2.2) * 1.6 - 0.3))
        p = over(p, tuple(v * (1.1 - 0.35 * y / h) for v in c), cover(d))
        p = over(p, (190, 136, 84), 0.4 * cover(abs(d + 2) - 0.7))
        return over(p, (18, 10, 6), 0.6 * cover(abs(d + 6) - 0.8))
    save(path, w, h, pixel)


def glass(path, s):
    """Виньетка портрета: тёмные края старого снимка."""
    def pixel(x, y):
        d = math.hypot((x - s / 2) / (s / 2), (y - s / 2) / (s / 2))
        return 8, 5, 3, 0.85 * clamp((d - 0.62) / 0.6) ** 1.5
    save(path, s, s, pixel)


def icon(path, parts, s=96):
    """Предмет: части с объёмом и тёмным контуром, свет сверху слева."""
    def pixel(x, y):
        d = min(f(x, y) for f, _ in parts)
        if d > 4:
            return 0, 0, 0, 0
        p = over((0, 0, 0, 0), (10, 7, 5), 0.9 * cover(d - 2.2))
        for f, color in parts:
            v = f(x, y)
            if v < 1:
                light = clamp(0.5 + (v - f(x - 2.5, y - 2.5)) / 6, 0, 1) if v > -7 else 0.5
                shade = 0.62 + 0.76 * (1 - light) + 0.12 * (0.5 - y / s)
                p = over(p, (24, 16, 11), 0.7 * cover(v - 0.8))
                p = over(p, tuple(c * shade for c in color), cover(v + 0.6))
        return p
    save(path, s, s, pixel)


def silhouette(path, parts, s=96):
    """Пустое место на теле: ровный белый силуэт, цвет даёт игра."""
    save(path, s, s, lambda x, y: (255, 255, 255, cover(min(f(x, y) for f in parts))))


def disc(cx, cy, r):
    return lambda x, y: math.hypot(x - cx, y - cy) - r


def oval(cx, cy, rx, ry):
    k = min(rx, ry)
    return lambda x, y: (math.hypot((x - cx) / rx, (y - cy) / ry) - 1) * k


def rect(cx, cy, hx, hy, r=2.0):
    return lambda x, y: box(x, y, cx, cy, hx, hy, r)


def hoop(cx, cy, r, t):
    return lambda x, y: abs(math.hypot(x - cx, y - cy) - r) - t


def cog(cx, cy, r, teeth, hole):
    def dist(x, y):
        a, q = math.atan2(y - cy, x - cx), math.hypot(x - cx, y - cy)
        edge = r + (5 if math.cos(a * teeth) > 0 else 0)
        return max(q - edge, hole - q)
    return dist


def both(f):
    return lambda x, y: min(f(x, y), f(96 - x, y))


def icons(f):
    line = capsule
    icon(f("Item_Parts"), [(cog(40, 40, 24, 9, 9), GOLD), (cog(66, 66, 14, 7, 5), STEEL)])
    icon(f("Item_Plate"), [(polygon([(14, 34), (66, 18), (82, 60), (30, 78)]), GOLD), (disc(26, 38, 3), DARK), (disc(64, 27, 3), DARK), (disc(72, 58, 3), DARK), (disc(34, 69, 3), DARK)])
    icon(f("Item_Steel"), [(polygon([(14, 52), (30, 36), (84, 36), (70, 52)]), (176, 178, 176)), (polygon([(14, 52), (70, 52), (70, 70), (14, 70)]), STEEL), (polygon([(70, 52), (84, 36), (84, 54), (70, 70)]), (108, 110, 110))])
    icon(f("Item_Ligature"), [(polygon([(14, 52), (30, 36), (84, 36), (70, 52)]), (98, 120, 120)), (polygon([(14, 52), (70, 52), (70, 70), (14, 70)]), (60, 72, 74)),
                              (line(20, 64, 40, 56, 2, 2.5), CYAN), (line(40, 56, 64, 64, 2.5, 1.5), CYAN), (line(40, 56, 52, 40, 2.5, 1), CYAN)])
    icon(f("Item_Rod"), [(line(20, 78, 70, 26, 6, 6), GOLD), (line(34, 64, 58, 39, 2.5, 2.5), CYAN), (disc(74, 22, 9), STEEL)])
    icon(f("Item_Log"), [(polygon([(16, 60), (62, 24), (80, 44), (34, 80)]), WOOD), (oval(25, 70, 13, 13), (206, 164, 108)), (hoop(25, 70, 7, 0.8), (130, 86, 48)), (line(52, 44, 64, 34, 1, 1), (96, 60, 34))])
    icon(f("Item_Cloth"), [(rect(48, 60, 34, 12, 6), CLOTH), (rect(48, 42, 32, 11, 6), (148, 146, 120)), (rect(48, 25, 28, 9, 6), (176, 166, 136)), (rect(48, 43, 4, 29, 1), RED)])
    icon(f("Item_Wool"), [(disc(34, 54, 17), BONE), (disc(60, 56, 18), BONE), (disc(48, 38, 18), (238, 226, 198)), (disc(48, 64, 15), (214, 198, 164))])
    icon(f("Item_Ore"), [(polygon([(12, 66), (24, 36), (48, 24), (74, 36), (86, 64), (64, 80), (30, 80)]), (112, 102, 94)), (polygon([(34, 46), (46, 38), (50, 50), (40, 58)]), GOLD), (polygon([(58, 54), (70, 50), (72, 62), (62, 68)]), GOLD)])
    icon(f("Item_LiveOre"), [(polygon([(12, 66), (24, 36), (48, 24), (74, 36), (86, 64), (64, 80), (30, 80)]), (64, 66, 70)), (line(30, 66, 46, 46, 2, 3.5), CYAN), (line(46, 46, 68, 40, 3.5, 1.5), CYAN), (line(46, 46, 62, 68, 3, 1.5), CYAN)])
    icon(f("Item_DeadOre"), [(polygon([(12, 66), (24, 36), (48, 24), (74, 36), (86, 64), (64, 80), (30, 80)]), (168, 164, 156)), (line(30, 64, 48, 44, 1.5, 1.5), (90, 86, 82)), (line(48, 44, 70, 62, 1.5, 1), (90, 86, 82))])
    icon(f("Item_Coal"), [(polygon([(10, 72), (18, 50), (38, 46), (48, 64), (40, 80), (18, 80)]), (48, 46, 48)), (polygon([(44, 78), (46, 56), (66, 48), (86, 60), (84, 78), (62, 82)]), (60, 58, 60)), (polygon([(32, 44), (44, 24), (64, 28), (66, 46), (48, 54)]), (74, 72, 74))])
    icon(f("Item_Jar"), [(rect(48, 56, 24, 26, 9), (214, 150, 48)), (rect(48, 26, 20, 6, 2), WOOD), (rect(48, 58, 15, 10, 1), BONE)])
    icon(f("Item_Salt"), [(polygon([(20, 38), (76, 38), (84, 80), (12, 80)]), (172, 150, 112)), (polygon([(24, 40), (36, 24), (48, 20), (62, 25), (72, 40)]), (240, 238, 232)), (rect(48, 60, 14, 8, 1), BONE)])
    icon(f("Item_Fish"), [(oval(44, 50, 30, 15), (128, 148, 152)), (polygon([(68, 50), (88, 34), (84, 50), (88, 66)]), (104, 124, 130)), (polygon([(38, 37), (54, 26), (58, 38)]), (104, 124, 130)), (disc(26, 47, 3), DARK), (line(34, 42, 34, 58, 1, 1), DARK)])
    icon(f("Item_Spore"), [(disc(48, 50, 27), (104, 72, 112)), (disc(40, 42, 8), CYAN), (disc(58, 56, 6), CYAN), (disc(42, 64, 4.5), CYAN), (disc(61, 37, 4), CYAN)])
    icon(f("Item_Hay"), [(polygon([(30, 20), (66, 20), (54, 48), (74, 80), (22, 80), (42, 48)]), (204, 170, 84)), (rect(48, 48, 10, 4, 1), RED), (line(38, 26, 45, 46, 1, 1), (140, 108, 44)), (line(58, 26, 51, 46, 1, 1), (140, 108, 44)), (line(45, 52, 36, 76, 1, 1), (140, 108, 44)), (line(51, 52, 60, 76, 1, 1), (140, 108, 44))])
    icon(f("Item_Brass"), [(polygon([(12, 70), (28, 44), (50, 56), (44, 78)]), GOLD), (cog(60, 42, 18, 8, 7), (176, 128, 58)), (polygon([(50, 74), (70, 62), (86, 72), (74, 82)]), (214, 172, 96))])
    icon(f("Item_Vein"), [(line(16, 78, 44, 50, 5, 8), (66, 34, 46)), (line(44, 50, 76, 22, 8, 3), (66, 34, 46)), (line(44, 50, 76, 60, 6, 2), (66, 34, 46)), (line(40, 52, 26, 26, 5, 2), (66, 34, 46)),
                          (line(20, 74, 46, 49, 1, 2.2), CYAN), (line(46, 49, 73, 25, 2.2, 1), CYAN), (line(46, 50, 70, 58, 1.6, 0.8), CYAN)])
    icon(f("Item_Bottle"), [(rect(48, 58, 18, 24, 7), (70, 108, 78)), (rect(48, 26, 6, 12, 2), (70, 108, 78)), (rect(48, 13, 5, 4, 1), WOOD), (rect(48, 60, 14, 10, 1), BONE)])
    icon(f("Item_Bandage"), [(oval(40, 48, 24, 24), BONE), (hoop(40, 48, 14, 1), (170, 150, 116)), (disc(40, 48, 5), (150, 130, 98)), (polygon([(42, 62), (84, 62), (84, 74), (38, 74)]), (238, 226, 198)), (rect(70, 68, 2, 5, 0), RED), (rect(70, 68, 5, 2, 0), RED)])
    icon(f("Item_Candle"), [(rect(48, 58, 10, 24, 2), BONE), (rect(48, 82, 22, 4, 2), GOLD), (lambda x, y: math.hypot((x - 48) / 0.6, y - 24 if y > 24 else (y - 24) * 0.6) - 9, (250, 178, 66))])
    icon(f("Item_Seal"), [(cog(48, 44, 25, 11, 0), GOLD), (disc(48, 44, 19), (222, 184, 108)), (line(34, 43, 62, 43, 1.6, 1.6), DARK), (line(39, 48, 37, 53, 1.2, 1.2), DARK), (line(48, 49, 48, 55, 1.2, 1.2), DARK), (line(57, 48, 59, 53, 1.2, 1.2), DARK), (polygon([(38, 70), (46, 70), (42, 88), (34, 88)]), RED), (polygon([(50, 70), (58, 70), (62, 88), (54, 88)]), RED)])
    icon(f("Item_Paper"), [(polygon([(14, 34), (74, 22), (82, 62), (22, 74)]), BONE), (line(26, 43, 66, 35, 1.2, 1.2), DARK), (line(28, 52, 58, 46, 1, 1), DARK), (line(30, 61, 50, 57, 1, 1), DARK), (disc(70, 54, 7), RED)])
    icon(f("Item_Kit"), [(line(28, 72, 64, 34, 6, 6), STEEL), (lambda x, y: max(math.hypot(x - 69, y - 28) - 16, -box(x, y, 76, 20, 8, 8, 1)), STEEL), (rect(30, 76, 18, 5, 2), WOOD), (disc(69, 29, 5), GOLD)])
    icon(f("Item_Lamp"), [(hoop(48, 24, 10, 1.6), GOLD), (rect(48, 34, 13, 4, 2), GOLD), (rect(48, 56, 15, 18, 5), (44, 124, 130)), (rect(48, 56, 5, 12, 4), (180, 244, 244)), (rect(48, 78, 18, 5, 2), GOLD)])
    icon(f("Item_Implant1"), [(lambda x, y: max(math.hypot(x - 48, y - 78) - 46, math.hypot(x - 48, y - 18) - 46), BONE), (cog(48, 48, 16, 10, 0), GOLD), (disc(48, 48, 10), (30, 108, 114)), (disc(48, 48, 4.5), DARK), (disc(44, 44, 2.2), (230, 250, 250))])
    icon(f("Item_Implant2"), [(lambda x, y: min(oval(50, 38, 22, 26)(x, y), oval(44, 66, 13, 17)(x, y)), (206, 158, 122)), (lambda x, y: abs(oval(50, 39, 13, 17)(x, y)) - 2.2, GOLD), (cog(47, 46, 7, 7, 0), (30, 108, 114)), (line(44, 60, 42, 82, 2.4, 1.6), GOLD)])
    icon(f("Item_Implant3"), [(rect(48, 60, 17, 16, 5), GOLD), (rect(48, 84, 12, 7, 2), STEEL), (line(34, 46, 30, 22, 4.5, 3.5), GOLD), (line(43, 44, 42, 14, 4.5, 3.5), GOLD), (line(53, 44, 55, 15, 4.5, 3.5), GOLD), (line(62, 48, 68, 24, 4.5, 3.5), GOLD), (line(32, 66, 16, 48, 5, 3.5), GOLD),
                              (disc(48, 60, 8), (30, 108, 114)), (disc(48, 60, 3.5), CYAN)])
    icon(f("Item_Implant4"), [(lambda x, y: min(disc(37, 42, 18)(x, y), disc(59, 42, 18)(x, y), polygon([(20, 48), (76, 48), (48, 84)])(x, y)), (140, 44, 40)), (line(40, 26, 38, 12, 5, 5), GOLD), (line(56, 26, 60, 14, 4, 4), GOLD), (hoop(48, 48, 13, 2.4), GOLD), (disc(48, 48, 9), (30, 108, 114)), (disc(48, 48, 4), CYAN)])
    spine = [(rect(48, 14 + 14 * k, 13 - k % 2, 4.6, 2), BONE if k % 2 else GOLD) for k in range(6)]
    icon(f("Item_Implant5"), [(line(48, 8, 48, 90, 3.4, 3.4), CYAN)] + spine + [(both(line(62, 14 + 28 * k, 74, 20 + 28 * k, 2.6, 1.4)), STEEL) for k in range(3)])

    silhouette(f("Place_Weapon"), [line(24, 74, 76, 16, 3.4, 2.2), line(22, 56, 42, 74, 3, 3), line(16, 82, 28, 69, 4, 3.4)])
    silhouette(f("Place_Shield"), [polygon([(20, 18), (48, 10), (76, 18), (74, 54), (48, 88), (22, 54)])])
    silhouette(f("Place_Head"), [lambda x, y: max(min(disc(48, 42, 27)(x, y), rect(48, 60, 27, 18, 5)(x, y)), -rect(48, 50, 17, 4, 1)(x, y), -rect(48, 64, 4, 14, 1)(x, y))])
    silhouette(f("Place_Chest"), [polygon([(34, 16), (62, 16), (86, 28), (78, 48), (68, 44), (70, 84), (26, 84), (28, 44), (18, 48), (10, 28)])])
    silhouette(f("Place_Hands"), [rect(48, 58, 17, 16, 6), rect(48, 82, 19, 7, 2), line(35, 46, 32, 24, 4.5, 4), line(44, 44, 43, 16, 4.5, 4), line(53, 44, 54, 17, 4.5, 4), line(62, 48, 66, 26, 4.5, 4), line(32, 64, 17, 48, 5, 4)])
    silhouette(f("Place_Legs"), [both(polygon([(20, 10), (42, 10), (42, 70), (42, 86), (10, 86), (12, 76), (24, 68)]))])


def make(out):
    os.makedirs(out, exist_ok=True)

    def f(name):
        return os.path.join(out, "T_UI_%s.png" % name)
    desk(f("Desk"), 1600, 900)
    velvet(f("Velvet"), 128, 10)
    velvet(f("Cell"), 96, 5)
    rim(f("CellRim"), 96)
    sheet(f("Sheet"), 400, 400)
    atlas(f("Atlas"), 560, 760)
    ring(f("Slot"), 96, False)
    ring(f("SlotLit"), 96, True)
    thermometer(f("VeinScale"), 150, 560)
    drawer(f("Drawer"), 200, 64)
    glass(f("Vignette"), 128)
    icons(f)


if __name__ == "__main__":
    make(sys.argv[1])
