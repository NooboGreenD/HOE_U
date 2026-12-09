"""Картинки интерфейса по примерам docs/assets/ui: книга, латунные таблички, циферблаты, штамп, полоса сил, знаки карты.

Запуск: python tools/ui/make_ui_textures.py <папка>. Нужен только Python, результат всегда одинаковый.
В проект картинки переносит tools/ue-editor/import_ui_textures.py.
"""
import math
import os
import random
import struct
import sys
import zlib

INK = (52, 38, 28)


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


class Noise:
    """Плавный шум от 0 до 1: сумма сеток с шагом cell, cell/2 и так далее."""

    def __init__(self, w, h, cell, octaves, seed):
        rng, self.layers, amp, total = random.Random(seed), [], 1.0, 0.0
        for _ in range(octaves):
            gw, gh = int(w / cell) + 3, int(h / cell) + 3
            self.layers.append((cell, amp, [[rng.random() for _ in range(gw)] for _ in range(gh)]))
            total += amp
            amp, cell = amp * 0.5, max(1.0, cell / 2)
        self.total = total

    def __call__(self, x, y):
        s = 0.0
        for cell, amp, g in self.layers:
            u, v = x / cell, y / cell
            i, j = int(u), int(v)
            u, v = u - i, v - j
            u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
            a, b = g[j], g[j + 1]
            s += amp * ((a[i] * (1 - u) + a[i + 1] * u) * (1 - v) + (b[i] * (1 - u) + b[i + 1] * u) * v)
        return s / self.total


def box(x, y, cx, cy, hx, hy, r):
    """Расстояние до прямоугольника со скруглением r: внутри меньше нуля."""
    dx, dy = abs(x - cx) - hx + r, abs(y - cy) - hy + r
    return math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - r


def cover(d):
    return clamp(0.5 - d)


def over(dst, rgb, a):
    """Наложить цвет на пиксель [r, g, b, a] без умножения на прозрачность."""
    if a <= 0.0:
        return dst
    out = a + dst[3] * (1 - a)
    return tuple((c * a + d * dst[3] * (1 - a)) / out for c, d in zip(rgb, dst)) + (out,)


def save(path, w, h, pixel):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            r, g, b, a = pixel(x + 0.5, y + 0.5)
            raw += bytes((int(clamp(r, 0, 255)), int(clamp(g, 0, 255)), int(clamp(b, 0, 255)), int(clamp(a) * 255 + 0.5)))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    print(os.path.basename(path), w, h)


def brass(x, y, n, light=0.0):
    """Старая латунь: свет сверху, пятна патины."""
    t = n(x, y)
    c = mix((122, 88, 40), (186, 146, 76), clamp(t * 1.5 - 0.3))
    if t < 0.36:
        c = mix(c, (74, 66, 44), (0.36 - t) * 3.0)
    return tuple(v * (1.0 + light) for v in c)


def rivet(p, x, y, cx, cy, r):
    d = math.hypot(x - cx, y - cy) - r
    if d > 2.5:
        return p
    p = over(p, (20, 13, 8), 0.6 * cover(math.hypot(x - cx, y - cy - 1.5) - r - 0.8))
    k = clamp(0.5 - ((x - cx) + (y - cy)) / (2.2 * r))
    return over(p, mix((84, 58, 26), (236, 204, 132), k), cover(d))


def plate(path, w, h, lit):
    """Табличка: латунная рамка, внутри тёмная эмаль или светлая бумага. Края не тянутся, середина тянется."""
    n = Noise(w, h, 24, 4, 7)

    def pixel(x, y):
        p = (0, 0, 0, 0)
        d = box(x, y, w / 2, h / 2, w / 2 - 2, h / 2 - 2, 9)
        p = over(p, (12, 8, 5), 0.75 * cover(d - 1.5))
        p = over(p, brass(x, y, n, 0.28 * (0.5 - y / h) + (0.30 if lit else -0.12)), cover(d))
        inner = d + 6.0
        p = over(p, (34, 22, 11), 0.8 * cover(abs(inner) - 1.0))
        fill = mix((224, 204, 160), (244, 230, 194), n(x, y)) if lit else mix((30, 24, 19), (52, 41, 31), n(x, y))
        p = over(p, fill, cover(inner + 1.0))
        for cx in (12.5, w - 12.5):
            p = rivet(p, x, y, cx, h / 2, 3.2)
        return p
    save(path, w, h, pixel)


def panel(path, w, h):
    """Латунная доска прибора с винтами по углам."""
    n = Noise(w, h, 60, 5, 11)

    def pixel(x, y):
        d = box(x, y, w / 2, h / 2, w / 2 - 3, h / 2 - 3, 14)
        p = over((0, 0, 0, 0), (10, 7, 4), 0.7 * cover(d - 2.5))
        p = over(p, brass(x, y, n, 0.22 * (0.5 - y / h) - 0.25), cover(d))
        p = over(p, (232, 196, 120), 0.45 * cover(abs(d + 2.5) - 0.8))
        p = over(p, (40, 26, 12), 0.7 * cover(abs(d + 8) - 0.9))
        for cx in (17, w - 17):
            for cy in (17, h - 17):
                p = rivet(p, x, y, cx, cy, 4.2)
        return p
    save(path, w, h, pixel)


def gauge(path, s, red_low):
    """Циферблат на 270 градусов. Красная доля в начале шкалы (здоровье) или в конце (нагрев)."""
    n, c, r = Noise(s, s, 40, 4, 3), s / 2, s / 2 - 3

    def pixel(x, y):
        q = math.hypot(x - c, y - c)
        a = math.degrees(math.atan2(x - c, c - y))
        ring = r * 0.80
        p = over((0, 0, 0, 0), (10, 7, 4), 0.7 * cover(q - r - 2))
        p = over(p, brass(x, y, n, 0.34 * (c - y) / r * (1 if q > r * 0.9 else -1)), cover(q - r))
        p = over(p, (28, 18, 10), cover(q - ring - 2))
        p = over(p, mix((214, 198, 160), (240, 228, 198), n(x, y) * 0.7 + 0.3 * (1 - q / r)), cover(q - ring))
        t = (a + 135) / 270
        if 0.0 <= t <= 1.0:
            if (t < 0.3) if red_low else (t > 0.75):
                p = over(p, (170, 44, 32), 0.85 * cover(abs(q - ring * 0.84) - ring * 0.07))
            near = round(t * 20) / 20
            off = math.radians((t - near) * 270) * q
            big = round(near * 20) % 5 == 0
            p = over(p, INK, cover(abs(off) - (1.3 if big else 0.6)) * cover(abs(q - ring * (0.82 if big else 0.86)) - ring * (0.12 if big else 0.07)))
        p = over(p, INK, 0.8 * cover(abs(q - ring * 0.95) - 0.6) * (1.0 if 0 <= t <= 1 else 0.0))
        for k in range(8):
            b = math.radians(k * 45 + 22.5)
            p = rivet(p, x, y, c + r * 0.9 * math.sin(b), c - r * 0.9 * math.cos(b), r * 0.035)
        return p
    save(path, s, s, pixel)


def needle(path, s):
    """Стрелка циферблата, смотрит вверх; картинку поворачивают вокруг середины."""
    c, length = s / 2, s * 0.32

    def pixel(x, y):
        up = c - y
        half = 3.4 * (1 - up / length) + 0.7 if up > 0 else 3.6
        p = over((0, 0, 0, 0), (32, 22, 16), cover(abs(x - c) - half) * cover(up - length) * cover(-up - s * 0.09))
        return rivet(p, x, y, c, c, s * 0.045)
    save(path, s, s, pixel)


def bar(path, w, h):
    """Рамка полосы сил: окно прозрачное, заполнение рисует игра под рамкой."""
    n = Noise(w, h, 30, 4, 5)

    def pixel(x, y):
        hx = w / 2 - 14
        d = box(x, y, w / 2, h / 2, hx, h / 2 - 5, 4)
        tip = abs(y - h / 2) + abs(abs(x - w / 2) - hx) * 0.8 - 8
        e = min(d, tip if abs(x - w / 2) > hx - 8 else 99)
        hole = cover(box(x, y, w / 2, h / 2, hx - 5, h / 2 - 10, 2))
        p = over((0, 0, 0, 0), (10, 7, 4), 0.7 * cover(e - 1.5))
        p = over(p, brass(x, y, n, 0.5 * (0.5 - y / h)), cover(e))
        return p[:3] + (p[3] * (1 - hole),)
    save(path, w, h, pixel)


def stamp(path, w, h):
    """Оттиск штампа: белая двойная рамка с пропусками краски, цвет даёт игра."""
    n = Noise(w, h, 7, 3, 21)

    def pixel(x, y):
        d = box(x, y, w / 2, h / 2, w / 2 - 3, h / 2 - 3, 6)
        worn = clamp((n(x, y) - 0.26) * 6)
        a = max(cover(abs(d + 2) - 1.7), 0.75 * cover(abs(d + 7.5) - 0.7))
        return 255, 255, 255, max(a * worn, 0.07 * cover(d))
    save(path, w, h, pixel)


def book(path, w, h):
    """Раскрытая книга: кожаный переплёт со швом, латунные углы, два листа старой бумаги."""
    leather, stain, grain = Noise(w, h, 16, 4, 31), Noise(w, h, 260, 5, 32), Noise(w, h, 5, 2, 33)
    tear = Noise(w, h, 26, 4, 34)
    mid = w / 2

    def pixel(x, y):
        d = box(x, y, mid, h / 2, mid - 2, h / 2 - 2, 16)
        if d > 1:
            return 0, 0, 0, 0
        t = leather(x, y)
        p = mix((38, 21, 13), (84, 50, 31), t) + (cover(d),)
        p = over(p, (16, 9, 5), 0.7 * clamp(1 + d / 7))
        if abs(d + 11) < 1.6 and (x + y) % 13 < 8:
            p = over(p, (176, 136, 84), 0.65 * cover(abs(d + 11) - 0.9))
        # Стопка листов под верхним, затем сам лист.
        for step, c in ((9, (150, 128, 92)), (5, (186, 164, 124))):
            p = over(p, mix(c, (110, 88, 58), 0.6 * (int(x + y) % 3 == 0)), cover(box(x, y, mid, h / 2, mid - 28 + step, h / 2 - 28 + step * 0.6, 4)))
        page = box(x, y, mid, h / 2, mid - 28, h / 2 - 28, 5) + (tear(x, y) - 0.45) * 7
        a = cover(page)
        if a > 0:
            s, fold = stain(x, y), abs(x - mid)
            c = mix((242, 228, 194), (206, 178, 130), clamp((s - 0.42) * 2.4))
            c = mix(c, (150, 112, 68), 0.75 * clamp(1 + (page + 2) / 34) ** 2)
            shade = 1 - 0.55 * math.exp(-fold / 16) - 0.16 * math.exp(-fold / 70) + 0.05 * (grain(x, y) - 0.5)
            p = over(p, tuple(v * shade for v in c), a)
        # Латунные углы.
        ex, ey = min(x, w - x), min(y, h - y)
        corner = ex + ey - 62
        if corner < 2:
            p = over(p, (14, 9, 5), 0.6 * cover(corner - 1.5) * cover(d))
            p = over(p, brass(x, y, leather, 0.25 * (1 if y < h / 2 else -0.3)), cover(corner) * cover(d + 1))
            p = over(p, (240, 208, 136), 0.5 * cover(abs(corner + 3) - 0.7) * cover(d + 1))
            p = rivet(p, ex, ey, 19, 19, 4.5)
        return p
    save(path, w, h, pixel)


def ring(path, s):
    """Обод малой карты: латунь, деления и буква С на севере; середина прозрачная."""
    n, c, r = Noise(s, s, 40, 4, 41), s / 2, s / 2 - 3
    inner = r * 112.0 / 126.0

    def pixel(x, y):
        q, a = math.hypot(x - c, y - c), math.degrees(math.atan2(x - c, c - y))
        p = over((0, 0, 0, 0), (10, 7, 4), 0.7 * cover(q - r - 2))
        p = over(p, brass(x, y, n, 0.34 * (c - y) / r), cover(q - r))
        p = over(p, (28, 18, 10), cover(q - inner - 2.5))
        near = round(a / 15) * 15
        off = math.radians(a - near) * q
        big = near % 90 == 0
        p = over(p, INK, cover(abs(off) - (2.2 if big else 0.8)) * cover(abs(q - (r + inner) / 2) - (r - inner) * (0.40 if big else 0.22)))
        for k in range(4):
            b = math.radians(k * 90 + 45)
            p = rivet(p, x, y, c + (r + inner) / 2 * math.sin(b), c - (r + inner) / 2 * math.cos(b), (r - inner) * 0.22)
        # Латунный кружок с буквой С.
        cy = c - (r + inner) / 2
        k = (r - inner) * 0.62
        e = math.hypot(x - c, y - cy)
        p = over(p, INK, cover(e - k - 1.5))
        p = over(p, (238, 224, 188), cover(e - k))
        if x < c + k * 0.22:
            p = over(p, (150, 34, 24), cover(abs(e - k * 0.52) - k * 0.15))
        hole = cover(q - inner)
        return p[:3] + (p[3] * (1 - hole * (0 if e < k + 2 else 1)),)
    save(path, s, s, pixel)


def day_disc(path, s):
    """Диск часов: сверху день с солнцем, снизу ночь с Мельницей и Венцом. Игра крутит его за латунным окошком."""
    c, r = s / 2, s / 2 - 1
    rng = random.Random(11)
    stars = [(rng.uniform(0, s), rng.uniform(c + 6, s), rng.uniform(0.6, 1.5)) for _ in range(46)]

    def pixel(x, y):
        q = math.hypot(x - c, y - c)
        up = (c - y) / r
        sky = mix((214, 128, 62), (150, 186, 190), clamp(up * 2.2)) if up > 0 else mix((150, 74, 48), (20, 28, 52), clamp(-up * 3.0))
        p = over((0, 0, 0, 0), sky, cover(q - r))
        # Солнце с лучами.
        sx, sy = c, c - r * 0.56
        e, a = math.hypot(x - sx, y - sy), math.atan2(y - sy, x - sx)
        p = over(p, (250, 214, 120), cover(e - r * (0.27 + 0.09 * (1 if math.cos(a * 12) > 0.1 else 0))))
        p = over(p, (120, 62, 20), cover(abs(e - r * 0.20) - 1.0))
        p = over(p, (255, 240, 186), cover(e - r * 0.19))
        # Мельница и кольцо Венца.
        for tx, ty, k in stars:
            p = over(p, (226, 230, 240), cover(math.hypot(x - tx, y - ty) - k) * cover(q - r + 2))
        mx, my = c, c + r * 0.56
        dx, dy = x - mx, y - my
        u, v = dx * 0.94 + dy * 0.34, (-dx * 0.34 + dy * 0.94) / 0.30
        band = cover((abs(math.hypot(u, v) - r * 0.40) - r * 0.055) * 0.6)
        ball = cover(math.hypot(dx, dy) - r * 0.23)
        shade = mix((226, 226, 214), (120, 128, 146), clamp(0.5 + (dx + dy) / (r * 0.5)))
        if v > 0:
            return over(over(p, (236, 216, 170), band), shade, ball)
        return over(over(p, shade, ball), (236, 216, 170), band)
    save(path, s, s, pixel)


def day_rim(path, s):
    """Корпус часов: латунный обод, нижняя половина закрыта пластиной, наверху стрелка."""
    n, c, r = Noise(s, s, 30, 4, 43), s / 2, s / 2 - 3

    def pixel(x, y):
        q = math.hypot(x - c, y - c)
        p = over((0, 0, 0, 0), (10, 7, 4), 0.7 * cover(q - r - 2))
        p = over(p, brass(x, y, n, 0.34 * (c - y) / r), cover(q - r))
        window = max(q - r * 0.80, y - c - r * 0.10)
        p = over(p, (28, 18, 10), cover(window - 2.5))
        a = math.degrees(math.atan2(x - c, c - y))
        near = round(a / 22.5) * 22.5
        if abs(near) <= 90:
            p = over(p, INK, cover(abs(math.radians(a - near) * q) - 1.0) * cover(abs(q - r * 0.91) - r * 0.05))
        # Шестерня на пластине.
        g = math.hypot(x - c, y - c - r * 0.46)
        b = math.atan2(y - c - r * 0.46, x - c)
        p = over(p, (64, 44, 22), cover(g - r * (0.25 if math.cos(b * 10) > 0 else 0.20)))
        p = over(p, brass(x, y, n, 0.25), cover(g - r * 0.12))
        for cx in (-0.62, 0.62):
            p = rivet(p, x, y, c + r * cx, c + r * 0.34, r * 0.06)
        p = p[:3] + (p[3] * (1 - cover(window)),)
        return over(p, (150, 34, 24), cover(polygon([(c - r * 0.09, c - r * 0.97), (c + r * 0.09, c - r * 0.97), (c, c - r * 0.70)])(x, y)))
    save(path, s, s, pixel)


def polygon(pts):
    """Расстояние до многоугольника: внутри меньше нуля."""
    def dist(x, y):
        best, hit = 1e9, False
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            dx, dy = bx - ax, by - ay
            t = clamp(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
            if (ay > y) != (by > y) and x < ax + (y - ay) * dx / dy:
                hit = not hit
        return -best if hit else best
    return dist


def icon(path, parts, s=64):
    """Значок карты: части (расстояние, цвет) на общей бумажной кайме, чтобы читался на любом месте."""
    def pixel(x, y):
        d = min(f(x, y) for f, _ in parts)
        p = over((0, 0, 0, 0), (240, 226, 190), 0.9 * cover(d - 3.5))
        p = over(p, (30, 20, 14), cover(d - 1.6))
        for f, color in parts:
            p = over(p, color, cover(f(x, y)))
        return p
    save(path, s, s, pixel)


def map_icons(f):
    def disc(cx, cy, r):
        return lambda x, y: math.hypot(x - cx, y - cy) - r

    def rect(cx, cy, hx, hy, r=1.0):
        return lambda x, y: box(x, y, cx, cy, hx, hy, r)
    gold, red, dark, white = (204, 158, 78), (160, 38, 26), (44, 32, 26), (244, 232, 204)
    icon(f("MapPlayer"), [(polygon([(32, 6), (50, 54), (32, 43), (14, 54)]), red), (polygon([(32, 14), (32, 39), (20, 48)]), (214, 92, 66))])
    icon(f("MapStation"), [(disc(32, 22, 17), gold), (polygon([(17, 30), (47, 30), (32, 59)]), gold), (disc(32, 22, 11), white),
                           (rect(32, 20, 6, 5.5), dark), (rect(32, 28, 8, 1.4), dark)])
    icon(f("MapTrain"), [(rect(32, 32, 26, 26, 9), red), (rect(26, 30, 12, 7, 5), white), (rect(42, 27, 6, 10), white), (rect(19, 20, 3, 5), white),
                         (disc(20, 43, 5), white), (disc(32, 43, 5), white), (disc(44, 43, 5), white)])
    icon(f("MapTown"), [(rect(32, 42, 22, 10), gold), (rect(15, 34, 6, 18), gold), (rect(49, 34, 6, 18), gold), (polygon([(21, 32), (43, 32), (32, 10)]), red),
                        (rect(32, 46, 4.5, 6), dark)])
    icon(f("MapVillage"), [(rect(32, 42, 15, 11), white), (polygon([(11, 33), (53, 33), (32, 12)]), (128, 74, 44)), (rect(32, 46, 4, 7), dark)])
    icon(f("MapShard"), [(lambda x, y: math.hypot((x - 32) / 0.68, (y - 33) / (1.05 if y < 33 else 0.85)) - 24, (24, 24, 28)),
                         (polygon([(25, 16), (30, 13), (26, 36), (22, 34)]), (70, 190, 196))])
    icon(f("MapLandmark"), [(polygon([(32, 6), (39, 25), (58, 32), (39, 39), (32, 58), (25, 39), (6, 32), (25, 25)]), gold), (disc(32, 32, 5), dark)])
    icon(f("MapCraft"), [(polygon([(13, 50), (18, 55), (44, 27), (39, 22)]), (150, 98, 54)), (polygon([(23, 9), (43, 14), (53, 24), (57, 43), (49, 31), (36, 18)]), (176, 180, 176))])     # кирка
    icon(f("MapFerry"), [(polygon([(5, 39), (59, 39), (49, 55), (14, 55)]), (34, 84, 104)), (rect(32, 32, 17, 6), white), (rect(26, 18, 4, 9), red), (rect(39, 18, 4, 9), red),
                         (disc(23, 32, 2), dark), (disc(32, 32, 2), dark), (disc(41, 32, 2), dark)])
    icon(f("MapMount"), [(lambda x, y: max(abs(math.hypot((x - 32) * 1.08, y - 28) - 17) - 5.5, y - 34) if y < 34 else max(abs(abs(x - 32) - 14.5) - 5.0, y - 54), gold),
                         (disc(17, 46, 1.8), dark), (disc(47, 46, 1.8), dark), (disc(17, 34, 1.8), dark), (disc(47, 34, 1.8), dark), (disc(22, 18, 1.8), dark), (disc(42, 18, 1.8), dark)])     # подкова
    icon(f("MapAirship"), [(polygon([(6, 16), (20, 27), (6, 38)]), red), (lambda x, y: (math.hypot((x - 35) / 2.0, y - 27) - 13), white), (rect(36, 27, 25, 1.2), gold),
                           (rect(36, 47, 11, 4.5), gold), (rect(28, 41, 1.2, 4), dark), (rect(44, 41, 1.2, 4), dark)])
    icon(f("MapAirMast"), [(polygon([(27, 16), (37, 16), (50, 58), (43, 58), (32, 22), (21, 58), (14, 58)]), gold), (rect(32, 38, 10, 2), gold), (rect(32, 17, 15, 2.6), gold), (disc(32, 9, 5), red)])     # решётка и огонь
    icon(f("MapGoal"), [(rect(17, 34, 2.6, 25), dark), (polygon([(20, 9), (54, 19), (20, 33)]), (34, 120, 128))])


def make(out):
    os.makedirs(out, exist_ok=True)
    f = lambda name: os.path.join(out, "T_UI_%s.png" % name)
    plate(f("Plate"), 96, 52, False)
    plate(f("PlateLit"), 96, 52, True)
    panel(f("Panel"), 400, 132)
    gauge(f("GaugeHealth"), 176, True)
    gauge(f("GaugeHeat"), 176, False)
    needle(f("Needle"), 176)
    bar(f("Bar"), 460, 32)
    stamp(f("Stamp"), 128, 56)
    book(f("Book"), 1440, 880)
    ring(f("MapRing"), 320)
    map_icons(f)
    day_disc(f("DayDisc"), 160)
    day_rim(f("DayRim"), 192)


if __name__ == "__main__":
    make(sys.argv[1])
