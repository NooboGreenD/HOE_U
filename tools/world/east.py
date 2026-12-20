#!/usr/bin/env python3
"""Восточный материк Колыбель: провинция E09 «Мглистое Поморье» и таможенный остров в проливе (docs/41 §6.11, решение D21).

  python tools/world/east.py    проверить данные карты

Место и размер взяты с общей карты мира: сдвиг E09 от W05 стоит в provinces.json, масштаб тот же, что на западе (1:24).
Поэтому пролив в игре такой же широкий, как на карте. Точки сняты вручную с E09.png в её пикселях; moved() переводит их в пиксели W05.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import province_w05 as w05  # noqa: E402
import west  # noqa: E402
from west_terrain import noise, smooth  # noqa: E402

CODE, TITLE = "E09", "Мглистое Поморье"
MARSH, MEADOW, HEATH, BARE = 9, west.MEADOW, west.HEATH, 8
OFFSET = (2012, -592)
SEA_SHEET = (-1027.0, -1100.0, 2640.0, 960.0)        # морской лист карты, пиксели W05: оба материка

# Море внутри контура карты: гавань Пристани и вход в неё между молами. На карте город условно больше, в игре радиус гавани 170 м.
HARBOUR = (44.0, 428.0)
SEA = [[(-30, 399), (-4, 399), (20, 412), (38, 420.5), (44, 421), (44, 435), (38, 435.5), (20, 444), (-4, 457), (-30, 457)]]
# (русло, полуширина в метрах). Край низкий, поэтому вся вода стоит на уровне моря.
MGLITSA = [(420, 470), (405, 488), (380, 512), (345, 545), (322, 565), (300, 585), (278, 603), (255, 618), (225, 620), (195, 615), (165, 613), (140, 625), (118, 634)]
RIVERS = [(MGLITSA, 45), ([(318, 243), (290, 232), (262, 226), (232, 228), (205, 214), (182, 203), (177, 180), (176, 150), (168, 118)], 12),
          ([(250, 490), (244, 508), (236, 528), (226, 546), (219, 556)], 9), ([(198, 572), (190, 586), (165, 579), (140, 573), (112, 571)], 9),
          ([(356, 745), (370, 722), (366, 705), (345, 692), (318, 672), (290, 655), (268, 632), (257, 618)], 11)]
LAKE = (208.0, 562.0, 270.0, 345.0, 470.0)      # озеро Оттиск: середина, радиус воды, гребень вала, подошва, метры
ROADS = [
    [(61, 428), (76, 426), (100, 412), (125, 385), (143, 356), (165, 335), (195, 322), (205, 296), (206, 274)],
    [(214, 262), (240, 280), (262, 300), (278, 345), (292, 385), (304, 430), (308, 480), (316, 515)],
    [(203, 244), (194, 220), (186, 190), (184, 150), (186, 110), (205, 80), (232, 58)],
    [(186, 190), (150, 196), (110, 195), (76, 190), (64, 215), (62, 260), (62, 310), (66, 350), (76, 380), (78, 405), (76, 426)],
    [(316, 527), (290, 538), (262, 546), (243, 540), (215, 530), (190, 512), (170, 496), (140, 472), (100, 456), (80, 446), (76, 426)],
    [(243, 540), (240, 565), (232, 590), (222, 620), (212, 650), (215, 690), (222, 716)],
    [(222, 728), (195, 750), (172, 772), (156, 786)], [(120, 684), (145, 694), (180, 708), (218, 722)],
    [(228, 728), (265, 732), (300, 738), (350, 752), (385, 764), (398, 776)], [(385, 428), (368, 462), (345, 498), (322, 518)],
    [(330, 530), (343, 560), (352, 578), (356, 600)],
]
HEATH_HILLS = [(268, 70), (330, 52), (362, 30), (400, -10), (600, -10), (600, 120), (520, 215), (460, 260), (440, 345), (396, 345), (345, 285), (322, 215), (290, 150)]
DISTRICTS = [   # (код, название, чем известен, точки)
    ("pristan", "Мглистая Пристань", "порт каналов и кранов", [(52, 428), (44, 412), (44, 446), (60, 440), (60, 415)]),
    ("pristan_yards", "Крановая сторона", "пути, склады, дым буксиров", [(78, 412), (85, 432), (74, 392)]),
    ("dyuker_cape", "Дюкерный мыс", "отсюда уйдёт под пролив Переправа", [(75, 160), (110, 150), (60, 200), (150, 140)]),
    ("west_fogs", "Береговые туманы", "тракт над проливом", [(65, 260), (65, 320), (100, 250)]),
    ("tsaplino_marsh", "Цаплины топи", "свайная деревня охотников", [(205, 255), (170, 290), (245, 250), (235, 300), (150, 240)]),
    ("north_shore", "Северный берег", "ветер с ледяных морей", [(215, 75), (180, 110), (260, 110), (290, 60)]),
    ("heather_hills", "Вересковые холмы", "сухой край над туманом", [(340, 100), (430, 60), (480, 130), (500, 40), (380, 220), (400, 300)]),
    ("drained_belt", "Осушенная полоса", "дамбы и насосы Державы", [(235, 425), (180, 440), (135, 430), (280, 400), (330, 360)]),
    ("strelka", "Поморская Стрелка", "узел трёх дорог", [(392, 420), (375, 440), (400, 390)]),
    ("ottisk", "Озеро Оттиск", "след капли Венца", [(208, 562), (185, 545), (230, 575)]),
    ("valki", "Валки", "посад у кольцевого вала", [(318, 520), (290, 510), (270, 545), (330, 490)]),
    ("middle_marsh", "Средние марши", "протоки без имён", [(150, 520), (110, 500), (240, 480), (120, 550)]),
    ("mglitsa", "Берега Мглицы", "баржи с торфом и лесом", [(180, 625), (255, 625), (300, 595), (350, 560), (145, 615)]),
    ("mouth", "Мглицкое Устье", "рыбаки и торфяная пристань", [(115, 680), (110, 650), (140, 700)]),
    ("peat", "Торфяные Гати", "чёрные поля и гати", [(225, 728), (200, 690), (260, 700), (280, 760), (230, 780)]),
    ("salt", "Соляной Затон", "солеварни на взморье", [(150, 795), (130, 760), (190, 830), (240, 880)]),
    ("south_line", "Южная линия", "дорога к степям", [(400, 768), (365, 640), (380, 700), (430, 810), (330, 720)]),
    ("south_fogs", "Южная мгла", "последние топи перед степью", [(330, 840), (290, 890), (380, 860)]),
]

# Цепь из пяти скалистых островов посреди пролива, между мысом W02 и Дюкерным мысом (ref-101). Пиксели W05.
STRAIT = ((1142.0, -633.0), (2072.0, -450.0))       # ближайшие берега двух материков
ISLES = [("Западный Клык", -66.0, 5.0, 170, 120, 2600), ("Чаячий", -35.0, -5.0, 210, 150, 2100), ("Таможенный остров", 0.0, 0.0, 460, 270, 1500),
         ("Колокольный", 36.0, 4.0, 190, 140, 2300), ("Восточный Клык", 66.0, -5.0, 160, 110, 2700)]     # имя, сдвиг вдоль и поперёк цепи (пиксели), полуоси (м), высота (см)


def moved(q):
    return (q[0] + OFFSET[0], q[1] + OFFSET[1]) + tuple(q[2:])


def isle_axis():
    (ax, ay), (bx, by) = STRAIT
    n = math.dist(*STRAIT)
    return ((ax + bx) / 2, (ay + by) / 2), ((bx - ax) / n, (by - ay) / n)


def isles():
    """(имя, x, y в пикселях W05, полуоси в метрах, высота); длинная ось острова лежит вдоль цепи."""
    (cx, cy), (ux, uy) = isle_axis()
    return [(name, cx + ux * a - uy * b, cy + uy * a + ux * b, rx, ry, top) for name, a, b, rx, ry, top in ISLES]


class Province:
    """Суша E09, топь и вереск в точке. Координаты: пиксели W05, как у западной провинции."""

    def __init__(self):
        with open(os.path.join(os.path.dirname(w05.TILE), "provinces.json"), encoding="utf-8") as f:
            at = {p["id"]: p["offset_px"] for p in json.load(f)["provinces"]}
        if (at[CODE][0] - at["W05"][0], at[CODE][1] - at["W05"][1]) != OFFSET:
            raise ValueError("сдвиг E09 не совпадает с provinces.json")
        self.w, self.h, self.rows = w05.read_png(os.path.join(os.path.dirname(w05.TILE), CODE + ".png"))
        self.cm = w05.KM_PER_PIXEL * 1e5 / w05.RATIO
        self._marsh = self._wash()

    to_ue, to_map = w05.Province.to_ue, w05.Province.to_map

    def is_land(self, px, py):
        x, y = px - OFFSET[0], py - OFFSET[1]
        i, j = math.floor(x), math.floor(y)
        return 0 <= i < self.w and 0 <= j < self.h and self.rows[j][i * 4 + 3] > 127 and not any(west.inside(s, x, y) for s in SEA)

    def code(self, px, py):
        return CODE if self.is_land(px, py) else None

    def _wash(self, cell=8):
        """Топь на карте залита бирюзой: средний перевес синего над красным в клетке 8 x 8."""
        gw, gh = self.w // cell + 1, self.h // cell + 1
        total, count = [[0.0] * gw for _ in range(gh)], [[0] * gw for _ in range(gh)]
        for y, row in enumerate(self.rows):
            for x in range(self.w):
                r, g, b, a = row[x * 4:x * 4 + 4]
                if a > 127 and r > 120:
                    total[y // cell][x // cell] += b - r
                    count[y // cell][x // cell] += 1
        grid = [[t / n if n > 12 else -40.0 for t, n in zip(*p)] for p in zip(total, count)]
        for _ in range(2):
            grid = [[sum(grid[j][i] for j in range(max(0, y - 1), min(gh, y + 2)) for i in range(max(0, x - 1), min(gw, x + 2))) /
                     ((min(gh, y + 2) - max(0, y - 1)) * (min(gw, x + 2) - max(0, x - 1))) for x in range(gw)] for y in range(gh)]
        self.cell = cell
        return grid

    def heath(self, px, py):
        """0 вне холмов, дальше пикселей вглубь от их подошвы."""
        q = px - OFFSET[0] + 34 * (noise(px / 24.0, py / 24.0, 421) - 0.5), py - OFFSET[1] + 34 * (noise(px / 24.0, py / 24.0, 422) - 0.5)
        return west.to_line(q, HEATH_HILLS + HEATH_HILLS[:1]) if west.inside(HEATH_HILLS, *q) else 0.0

    def marsh(self, px, py):
        """0 сухо, 1 топь."""
        u, v = (px - OFFSET[0]) / self.cell - 0.5, (py - OFFSET[1]) / self.cell - 0.5
        i, j = math.floor(u), math.floor(v)

        def at(a, b):
            return self._marsh[min(max(b, 0), len(self._marsh) - 1)][min(max(a, 0), len(self._marsh[0]) - 1)]
        u, v = u - i, v - j
        d = (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v
        return smooth(-30.0, -6.0, d) * (1 - smooth(0.0, 10.0, self.heath(px, py)))

    def forest(self, px, py):
        """Редкие ольшаники островами: леса в Поморье почти нет."""
        return 0.75 * smooth(0.62, 0.78, noise(px / 9.0, py / 9.0, 411)) * (1 - 0.5 * self.marsh(px, py))

    def biome(self, px, py):
        if self.heath(px, py) > 3.0:
            return HEATH
        return MARSH if self.marsh(px, py) > 0.4 else MEADOW


def check(p):
    bad = []
    for title, group in (("река", [r[0] for r in RIVERS]), ("дорога", ROADS)):
        bad += ["%s вне суши: %s" % (title, q) for line in group for q in line[1:-1] if not p.is_land(*moved(q))]
    bad += ["район %s: точка %s не на суше" % (d[1], q) for d in DISTRICTS for q in d[3] if not p.is_land(*moved(q))]
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    prov = Province()
    km = prov.cm / 1e5
    land = [(x, y) for y in range(0, prov.h, 3) for x in range(0, prov.w, 3) if prov.is_land(*moved((x, y)))]
    share = {k: sum(prov.biome(*moved(q)) == k for q in land) / len(land) for k in (MARSH, MEADOW, HEATH)}
    print("%s %s: %.1f x %.1f км, суша %.0f км², топь %.0f %%, луг %.0f %%, вереск %.0f %%" % (
        CODE, TITLE, prov.w * km, prov.h * km, len(land) * 9 * km * km, 100 * share[MARSH], 100 * share[MEADOW], 100 * share[HEATH]))
    print("пролив между берегами %.1f км, остров от Дикобережья в %.1f км" % (math.dist(*STRAIT) * km, math.dist(*STRAIT) * km / 2))
    problems = check(prov)
    print("\n".join(problems) or "данные карты согласованы")
    sys.exit(bool(problems))
