#!/usr/bin/env python3
"""Набросок Колыбели: суша, рельеф, реки, озёра и рельсовая сеть провинций E01–E08, E10–E15 (docs/46).

  python tools/world/cradle_sketch.py out     посчитать, проверить и нарисовать out_cradle.png (карта масштаба)

Задача наброска — масштаб: весь материк на карте Province_West в своих координатах, грубой сеткой (клетка 32 м).
Поморье (E09) уже собрано подробно (east_terrain.py); набросок его не трогает и у его края сводит высоты к нему.
Пути взяты с опорной карты (docs/28, cradle_rail_network.json): насыпь и полоса пути на земле, станции и мачты — метки.
Поездов и расписаний здесь нет, это следующий этап.
"""
import json
import math
import os
import struct
import sys
import zlib
from array import array

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import province_w05 as w05  # noqa: E402
from west_terrain import SEA, distance_field, fbm, smooth  # noqa: E402

TILES = os.path.dirname(w05.TILE)
QUAD = 3200.0                   # клетка наброска, см
UPSAMPLE = 3
STEP = QUAD * UPSAMPLE          # высоты через 96 м
COMPONENT = 126 * QUAD          # 4032 м
DEPTH = SEA - 3720.0
W05_AT = (1308, 1788)           # место W05 на общем холсте тайлов
CM = w05.KM_PER_PIXEL * 1e5 / w05.RATIO     # 2700 см на пиксель холста
CODES = ["E%02d" % k for k in range(1, 16) if k != 9]
E09_BLEND_CM = 250000.0
PROFILE_BLEND_CELLS = 12         # два прохода; смешиваются полные профили, не только амплитуды

# Провинция: (имя, основа, размах в метрах, крупность холмов в км, характер). Высоты над морем.
RELIEF = {
    "E01": ("Хладный Кряж", 92, 155, 4.2, "rolling"),
    "E02": ("Звёздная Застава", 90, 120, 5.0, "rolling"),
    "E03": ("Кипрейное Верховье", 110, 170, 6.0, "rolling"),
    "E04": ("Дымная Пойма", 12, 18, 4.0, "flat"),
    "E05": ("Долгобережье", 60, 190, 5.0, "rolling"),
    "E06": ("Окоём", 80, 110, 5.0, "rolling"),
    "E07": ("Хлебное Междуречье", 45, 35, 8.0, "flat"),
    "E08": ("Восходное Взморье", 55, 160, 4.5, "rolling"),
    "E10": ("Престольный округ", 70, 55, 7.0, "flat"),
    "E11": ("Красные Яры", 200, 120, 6.0, "canyons"),
    "E12": ("Степь Колесниц", 55, 40, 9.0, "flat"),
    "E13": ("Пришовье", 75, 70, 6.0, "rolling"),
    "E14": ("Охряное Приморье", 110, 150, 5.0, "terraces"),
    "E15": ("Копрова Гряда", 300, 520, 5.0, "ridges"),
}
# Биом провинции (docs/06 §3.17, docs/24): климат игры (EHoeBiomeId) и цвет почвы, линейный альбедо.
# Своих профилей климата у новых биомов пока нет: берётся ближайший из девяти (решение наброска, docs/46 §2).
BIOMES = {
    "E01": ("Хладные кряжи", "ASHWOOD", (0.050, 0.064, 0.050)),
    "E02": ("Полынные увалы", "STEPPE_OF_CHARIOTS", (0.105, 0.110, 0.080)),
    "E03": ("Кипрейное лесостепье", "ASHWOOD", (0.075, 0.090, 0.045)),
    "E04": ("Заводская пойма и плавни", "MISTY_MARSHES", (0.060, 0.062, 0.040)),
    "E05": ("Северное взморье", "MISTY_HARBOUR", (0.040, 0.066, 0.040)),
    "E06": ("Око", "CAPITAL_VALT", (0.110, 0.118, 0.070)),
    "E07": ("Житные поля", "STEPPE_OF_CHARIOTS", (0.200, 0.160, 0.060)),
    "E08": ("Холмистое приморье", "MISTY_HARBOUR", (0.075, 0.115, 0.050)),
    "E10": ("Валт и пригороды", "CAPITAL_VALT", (0.090, 0.100, 0.052)),
    "E11": ("Каньонные яры", "RUST_DUNES_RIM", (0.230, 0.085, 0.045)),
    "E12": ("Степь Колесниц", "STEPPE_OF_CHARIOTS", (0.190, 0.150, 0.075)),
    "E13": ("Колонии Черты и Разлом", "SEAM_BELT", (0.078, 0.088, 0.060)),
    "E14": ("Сухое охряное приморье", "RUST_DUNES_RIM", (0.280, 0.160, 0.060)),
    "E15": ("Рудная гряда", "EMBER_SANCTUARY", (0.070, 0.070, 0.078)),
    "E09": ("Мглистое Поморье", "MISTY_HARBOUR", (0.070, 0.062, 0.036)),
}
SNOW_M = {"E01": 950, "E15": 1050, "E03": 1000}     # выше снег

# Хребты сверх характера провинции: (провинция, ломаная в пикселях тайла, полуширина км, высота м).
RIDGES = [
    ("E03", [(560, 40), (600, 140), (640, 250), (670, 330)], 4.0, 820),          # Сторожевой хребет на северном острие
    ("E15", [(120, 120), (380, 200), (620, 210), (820, 260)], 5.0, 500),         # сланцевые кряжи
    ("E06", [(250, 180), (320, 260), (360, 330)], 2.5, 120),                     # Молельные гряды, север
    ("E06", [(240, 470), (330, 470), (430, 500)], 2.0, 110),                     # Молельные гряды, юг
]
# Оси массивов по E01.png (docs/24 §2.8): западный и восточный гребни по сторонам Студёнки.
# У каждой гряды пологая подошва, крутое ядро и свой максимум; южный язык остаётся холмистым.
E01_MASSIFS = (
    ([(22, 84), (54, 96), (94, 110), (133, 103), (168, 87), (198, 67), (224, 59)], 4.3, 2.35, 1650),
    ([(209, 178), (217, 144), (234, 120), (255, 106), (274, 84), (291, 66)], 3.9, 2.05, 1510),
)
E01_VALLEY = [(253, 30), (237, 64), (209, 92), (183, 109), (175, 135), (181, 167), (194, 208), (204, 230)]

# Озёра: (провинция, середина в пикселях тайла, полуоси в пикселях, поворот в градусах, имя).
LAKES = [
    ("E06", (170, 405), (48, 28), 35, "Око"),
    ("E06", (212, 318), (20, 14), 40, "Слеза"),
    ("E06", (110, 340), (12, 8), 0, ""),
]
# Реки: (провинция, русло в пикселях тайла, полуширина м, имя).
RIVERS = [
    ("E10", [(535, 8), (565, 70), (580, 140), (578, 200), (595, 260), (520, 290), (450, 285), (405, 255), (355, 230), (310, 255), (288, 310), (300, 380),
             (318, 440), (280, 480), (230, 512), (190, 470), (130, 430), (85, 410), (55, 460), (0, 470)], 60, "Валтица"),
    ("E06", [(215, 425), (300, 470), (380, 515), (460, 520)], 25, "Сток"),
    ("E06", [(130, 430), (120, 500), (150, 560), (220, 620), (270, 700)], 25, ""),
    ("E13", [(300, 330), (360, 340), (470, 380), (620, 420), (720, 450), (810, 460)], 20, ""),
]
# Разлом: два отрезка провала в E13 (пиксели тайла), полуширина и глубина в метрах.
RIFT = [[(205, 195), (300, 270), (380, 370), (470, 450), (560, 540), (620, 600)], [(630, 625), (680, 690), (720, 760), (750, 810)]]
RIFT_HALF, RIFT_DEPTH = 260.0, 160.0
BRIDGE_CM = 1200.0              # выше земли полотно идёт мостом
GRADE = 0.025
TUNNEL_CM = 3000.0              # глубже выемка не режется: путь уходит в тоннель
CRATERS = [("E12", (470, 300), 30), ("E12", (520, 330), 18), ("E12", (430, 350), 22), ("E12", (560, 280), 14)]     # Капельное поле: пиксели, радиус
GLOTKA = ("E10", (720, 700), 50)        # карстовая воронка: пиксели, радиус


def load_tiles():
    with open(os.path.join(TILES, "provinces.json"), encoding="utf-8") as f:
        at = {p["id"]: (p["offset_px"], p["size_px"]) for p in json.load(f)["provinces"]}
    tiles = {}
    for code in CODES + ["E09"]:
        (ox, oy), _ = at[code]
        w, h, rows = w05.read_png(os.path.join(TILES, code + ".png"))
        tiles[code] = (ox, oy, w, h, rows)
    return tiles


def province_at_canvas(tiles, cx, cy):
    for code, (ox, oy, w, h, rows) in tiles.items():
        i, j = math.floor(cx - ox), math.floor(cy - oy)
        if 0 <= i < w and 0 <= j < h and rows[j][i * 4 + 3] > 127:
            return code
    return None


def extent(tiles=None):
    """Ландшафт наброска: (x0, y0, участков по X, по Y). Края листа карты MapCradle те же."""
    tiles = tiles or load_tiles()
    xs = [t[0] for t in tiles.values()] + [t[0] + t[2] for t in tiles.values()]
    ys = [t[1] for t in tiles.values()] + [t[1] + t[3] for t in tiles.values()]
    x0, y0 = Sketch.to_ue(min(xs) - 60, min(ys) - 60)
    x1, y1 = Sketch.to_ue(max(xs) + 60, max(ys) + 60)
    return x0, y0, math.ceil((x1 - x0) / COMPONENT), math.ceil((y1 - y0) / COMPONENT)


class Sketch:
    """Сетка наброска. Координаты холста тайлов (canvas) переводятся в UE так же, как на западе: через W05."""

    def __init__(self, e09=None):
        self.tiles = load_tiles()
        self.x0, self.y0, self.nx, self.ny = extent(self.tiles)
        self.size = self.nx * COMPONENT, self.ny * COMPONENT
        self.gw, self.gh = self.nx * 126 // UPSAMPLE + 1, self.ny * 126 // UPSAMPLE + 1
        self.e09_grid = e09
        self._label()
        self._features()

    # --- координаты -------------------------------------------------------
    @staticmethod
    def to_ue(cx, cy):
        return (cx - W05_AT[0] - w05.ANCHOR[0]) * CM, (cy - W05_AT[1] - w05.ANCHOR[1]) * CM

    @staticmethod
    def to_canvas(x, y):
        return x / CM + w05.ANCHOR[0] + W05_AT[0], y / CM + w05.ANCHOR[1] + W05_AT[1]

    def tile_ue(self, code, q):
        ox, oy = self.tiles[code][:2]
        return self.to_ue(ox + q[0], oy + q[1])

    def points(self):
        for j in range(self.gh):
            for i in range(self.gw):
                yield self.x0 + i * STEP, self.y0 + j * STEP

    def in_e09(self, x, y, pad=0.0):
        g = self.e09_grid
        return g is not None and g[0] - pad < x < g[2] + pad and g[1] - pad < y < g[3] + pad

    # --- суша и провинции ---------------------------------------------------
    def province_at(self, cx, cy):
        return province_at_canvas(self.tiles, cx, cy)

    def _label(self):
        self.code = []
        for x, y in self.points():
            self.code.append(self.province_at(*self.to_canvas(x, y)))
        land = [c is not None for c in self.code]
        inner, outer = distance_field(land, self.gw, self.gh), distance_field([not v for v in land], self.gw, self.gh)
        self.coast = [a - b for a, b in zip(inner, outer)]
        e09 = [code == "E09" for code in self.code]
        e09_inner = distance_field(e09, self.gw, self.gh)
        e09_outer = distance_field([not value for value in e09], self.gw, self.gh)
        self.e09_distance = array("f", (a - b for a, b in zip(e09_inner, e09_outer)))
        # Вес каждой стороны применяется к её полному профилю (масштаб и форма тоже).
        # При доле провинции 1 профиль не меняется; на суше смешиваются только соседние профили.
        self.profile_weights = [(RELIEF[c][1:] if c in RELIEF else (8.0, 6.0, 5.0, "flat"),
                                 array("f", self._blur([float(q == c) for q in self.code], PROFILE_BLEND_CELLS, 2)))
                                for c in self.tiles]

    def _blur(self, v, r, passes):
        w, h = self.gw, self.gh
        for _ in range(passes):
            rows = []
            for j in range(h):
                row, acc = v[j * w:(j + 1) * w], 0.0
                pre = [0.0]
                for a in row:
                    acc += a
                    pre.append(acc)
                rows.extend((pre[min(w, i + r + 1)] - pre[max(0, i - r)]) / (min(w, i + r + 1) - max(0, i - r)) for i in range(w))
            out = [0.0] * (w * h)
            for i in range(w):
                pre, acc = [0.0], 0.0
                for j in range(h):
                    acc += rows[j * w + i]
                    pre.append(acc)
                for j in range(h):
                    out[j * w + i] = (pre[min(h, j + r + 1)] - pre[max(0, j - r)]) / (min(h, j + r + 1) - max(0, j - r))
            v = out
        return v

    def colors(self, h):
        """Цвет почвы в каждой точке сетки: биом провинции, на границах смешан (около 1 км); снег на вершинах,
        полосы пашен в Междуречье и колониях, тёмный Разлом. Склоны и тропы красит материал."""
        chans = [self._blur([BIOMES[c][2][n] if c in BIOMES else 0.06 for c in self.code], 5, 2) for n in range(3)]
        out = []
        for k, (x, y) in enumerate(self.points()):
            c = [chans[n][k] for n in range(3)]
            code, z = self.code[k], (h[k] - SEA) / 100.0
            if code in ("E07", "E13") and self.coast[k] > 4:        # лоскут полей: полосы по 300–600 м
                band = fbm(x / 60000, y / 60000, 2, 941)
                stripe = (math.floor((x * 0.8 + y * 0.6) / (30000 + 30000 * band)) + math.floor(band * 7)) % 3
                c = [v * (0.75, 1.0, 1.25)[stripe] for v in c]
            if code in SNOW_M:
                top = SNOW_M[code]
                snow = smooth(top - 120, top + 80, z + 60 * (fbm(x / 8000, y / 8000, 2, 951) - 0.5))
                c = [v + (0.80 - v) * snow for v in c]
            for seg in self.rift:
                d = to_line((x, y), seg)
                if d < 40000:
                    c = [v * (0.35 + 0.65 * smooth(5000, 40000, d)) for v in c]
            out.append(tuple(c))
        return out

    # --- реки, озёра, хребты, пути ----------------------------------------------
    def _features(self):
        self.rivers = [([self.tile_ue(c, q) for q in pts], half * 100.0, name) for c, pts, half, name in RIVERS]
        self.lakes = []
        for c, mid, (a, b), turn, name in LAKES:
            self.lakes.append((self.tile_ue(c, mid), a * CM, b * CM, math.radians(turn), name))
        self.ridges = [([self.tile_ue(c, q) for q in pts], half * 1e5, top * 100.0) for c, pts, half, top in RIDGES]
        self.massifs = [([self.tile_ue("E01", q) for q in pts], foot * 1e5, core * 1e5, top * 100.0)
                        for pts, foot, core, top in E01_MASSIFS]
        self.e01_valley = [self.tile_ue("E01", q) for q in E01_VALLEY]
        self.rift = [[self.tile_ue("E13", q) for q in seg] for seg in RIFT]
        self.craters = [(self.tile_ue(c, q), r * CM) for c, q, r in CRATERS]
        self.glotka = (self.tile_ue(GLOTKA[0], GLOTKA[1]), GLOTKA[2] * CM)
        with open(os.path.join(TILES, "cradle_rail_network.json"), encoding="utf-8") as f:
            net = json.load(f)
        self.lines, self.stations = [], []
        for line in net["lines"]:
            if line["kind"] == "sea":
                continue
            pts = [self.to_ue(4 * u, 4 * v) for u, v in line["pts"]]
            # В подробном Поморье свои пути: там линия обрывается у края его земли.
            runs, cur = [], []
            for q in pts:
                if self.in_e09(*q, -2000.0):
                    if len(cur) > 1:
                        runs.append(cur)
                    cur = []
                else:
                    cur.append(q)
            if len(cur) > 1:
                runs.append(cur)
            for k, run in enumerate(runs):
                self.lines.append({"id": line["id"] + ("" if k == 0 else "_%d" % k), "name": line["name"], "main": line["kind"] == "main", "pts": densify(run, 2000.0)})
        for s in net["stations"]:
            q = self.to_ue(4 * s["pt"][0], 4 * s["pt"][1])
            if not self.in_e09(*q):
                self.stations.append({"name": s["name"], "rank": s["rank"], "at": q, "province": self.province_at(*self.to_canvas(*q))})
        self.cells = {}
        for k, line in enumerate(self.lines):
            for i, q in enumerate(line["pts"][:-1]):
                key = (int(q[0] // 10000), int(q[1] // 10000))
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        self.cells.setdefault((key[0] + di, key[1] + dj), set()).add((k, i))

    # --- высоты -----------------------------------------------------------------
    def cell(self, x, y):
        i = min(max(round((x - self.x0) / STEP), 0), self.gw - 1)
        j = min(max(round((y - self.y0) / STEP), 0), self.gh - 1)
        return j * self.gw + i

    def natural(self, x, y, k, dry=False):
        """Высота без путей, см. dry: без русел, озёр, кратеров и провалов — по ней ведут полотно."""
        d = self.coast[k] + 2.5 * (fbm(x / 30000, y / 30000, 2, 905) - 0.5)
        if d <= 0:
            return SEA + (DEPTH - SEA) * smooth(0, 25, -d)
        weights = [(profile, w[k]) for profile, w in self.profile_weights if w[k] > 0.0]
        weight_sum = sum(w for _, w in weights)
        h = sum(w * profile_height(x, y, *profile) for profile, w in weights) / weight_sum if weights else 300.0
        for line, half, top in self.ridges:
            dr = to_line((x, y), line)
            if dr < half:
                # Crest shape follows the massif scale: short-wave noise multiplied by
                # the full ridge height produced 100+ m steps at the E01/E03 boundary.
                wavelength = half * 0.42
                ridge_form = 0.76 + 0.35 * fbm(x / wavelength, y / wavelength, 3, 921)
                h += top * (1 - smooth(0, half, dr)) * ridge_form
        # E01: высоты задают оси обоих массивов и их широкие предгорья, а не большой
        # равномерный базовый уровень всей провинции. Гребни меняются вдоль осей.
        for line, foot, core, top in self.massifs:
            dr = to_line((x, y), line)
            if dr < foot:
                shoulder = 0.30 * (1 - smooth(0, foot, dr))
                crest = 0.70 * (1 - smooth(0, core, dr))
                ridge_form = 0.80 + 0.20 * fbm(x / 54000, y / 54000, 3, 921)
                h += top * ridge_form * (shoulder + crest)
        # Высокому массиву нужен более широкий склон к морю, чем низкому берегу.
        shore_cells = 14.0 + 9.0 * smooth(45000.0, 155000.0, h)
        h = SEA + max(h, 300.0) * smooth(0, shore_cells, d)
        if dry:
            return h
        distance = to_line((x, y), self.e01_valley)
        if distance < 104000.0:
            # Ущелье с профилем стока к северной губе, не постоянное значение на всём дне.
            y0, y1 = self.e01_valley[0][1], self.e01_valley[-1][1]
            bed = SEA - 60 + 7800 * smooth(y0, y1, y)
            h -= max(0.0, h - bed) * (1 - smooth(900, 104000, distance))
        for line, half, _ in self.rivers:
            dr = to_line((x, y), line)
            if dr < half + 9000:
                valley = smooth(half * 0.5, half + 9000, dr)
                h += (min(h, SEA - 350) - h) * (1 - valley)
        for (cx, cy), a, b, turn, _ in self.lakes:
            u, v = x - cx, y - cy
            u, v = u * math.cos(turn) + v * math.sin(turn), -u * math.sin(turn) + v * math.cos(turn)
            r = math.hypot(u / a, v / b)
            if r < 2.2:
                h = SEA - 600 * (1 - smooth(0.6, 1.0, r)) - 80 if r < 1.0 else SEA + 150 + (h - SEA - 150) * smooth(1.0, 2.2, r)
        for (cx, cy), rad in self.craters:
            r = math.dist((x, y), (cx, cy)) / rad
            if r < 1.6:
                h += 1200 * (smooth(0.7, 1.0, r) - smooth(1.0, 1.6, r)) - 1800 * (1 - smooth(0.0, 0.85, r))
        (gx, gy), rad = self.glotka
        r = math.dist((x, y), (gx, gy)) / rad
        if r < 1.0:
            h -= 4000 * (1 - smooth(0, 1, r)) ** 2
        for seg in self.rift:
            dr = to_line((x, y), seg)
            if dr < RIFT_HALF * 100 * 3:
                jag = 0.7 + 0.6 * fbm(x / 4000, y / 4000, 2, 931)
                h = max(h - RIFT_DEPTH * 100 * (1 - smooth(RIFT_HALF * 100 * 0.4 * jag, RIFT_HALF * 100 * 3, dr)), min(h, SEA + 900))     # сухой провал, дно выше моря
        return h

    def natural_at(self, x, y):
        return self.nat[self.cell(x, y)]

    def rail_levels(self, natural):
        """Высота полотна: уклон не круче 2,5 % (набросок: в горах выемки); через реки, озёра и провалы — мостом."""
        for line in self.lines:
            pts = line["pts"]
            ground = [natural(q) for q in pts]
            # Полотно ведут по земле без долин рек и провалов, сглаженной на ±500 м: над долинами получается мост.
            z = [max(self.natural(q[0], q[1], self.cell(*q), dry=True), SEA + 600) for q in pts]
            line["ground"] = ground
            line["valley"] = [d - g > BRIDGE_CM for d, g in zip(z, ground)]      # здесь земля прорезана рекой или провалом
            for _ in range(2):
                pre = [0.0]
                for v in z:
                    pre.append(pre[-1] + v)
                z = [(pre[min(len(z), i + 11)] - pre[max(0, i - 10)]) / (min(len(z), i + 11) - max(0, i - 10)) for i in range(len(z))]
            for _ in range(2):              # уклон
                for i in range(1, len(z)):
                    z[i] = min(max(z[i], z[i - 1] - GRADE * 2000), z[i - 1] + GRADE * 2000)
                for i in range(len(z) - 2, -1, -1):
                    z[i] = min(max(z[i], z[i + 1] - GRADE * 2000), z[i + 1] + GRADE * 2000)
            line["z"] = z

    def near_rail(self, x, y):
        """(расстояние до ближайшего пути, высота полотна там); дальше 10 км не ищет."""
        best = (1e18, 0.0)
        for k, i in self.cells.get((int(x // 10000), int(y // 10000)), ()):
            p, z = self.lines[k]["pts"], self.lines[k]["z"]
            d, t = seg_dist((x, y), p[i], p[i + 1])
            if d < best[0]:
                best = (d, z[i] + (z[i + 1] - z[i]) * t)
        return best

    def heights(self, e09_ground=None, *, integrate_e09=False, e09_blend_cm=E09_BLEND_CM, preserve_e09_shore=False):
        """Sample one continuous continent heightfield when integrate_e09 is true.

        The default preserves the existing underlay mode used by the production
        builder. The integrated mode selects E09 from its raster province mask,
        keeps the specialized E09 sampler in the core, and feather-blends across
        the administrative edge rather than the separate Landscape rectangle.
        The production migration preserves the original E09 mask to the coast;
        its feather is one-sided, on the adjacent region. Keep both the weight
        and coarse fallback for restoring saved E09 detail on the fine grid.
        """
        if integrate_e09 and e09_ground is None:
            raise ValueError("integrate_e09 requires the specialized E09 ground sampler")
        if integrate_e09 and e09_blend_cm <= 0:
            raise ValueError("e09_blend_cm must be positive")
        nat = [0.0] * (self.gw * self.gh)
        for k, (x, y) in enumerate(self.points()):
            nat[k] = self.natural(x, y, k)
        self.nat = nat
        self.rail_levels(lambda q: nat[self.cell(*q)])
        out = []
        self.detail_weights, self.detail_fallback = array("f"), array("f")
        for k, (x, y) in enumerate(self.points()):
            if not integrate_e09 and self.in_e09(x, y, -300.0):
                out.append(DEPTH - 2000)
                continue
            if not integrate_e09 and self.in_e09(x, y) and e09_ground:
                out.append(e09_ground(x, y) - 30.0)
                continue
            h = nat[k]
            if self.coast[k] > -1:
                d, z = self.near_rail(x, y)
                if d < 9000 and -TUNNEL_CM < z - h < BRIDGE_CM:
                    h = z + (h - z) * smooth(1200, 9000, d)
            if integrate_e09:
                distance = self.e09_distance[k] * STEP
                weight = (1 - smooth(0, e09_blend_cm, -distance) if preserve_e09_shore
                          else e09_blend_weight(distance, e09_blend_cm))
                fallback = e09_ground(x, y) if weight > 0.0 else h
                self.detail_weights.append(weight)
                self.detail_fallback.append(fallback)
                h = blend_e09_height(h, fallback, weight)
            elif e09_ground and self.in_e09(x, y, 2500.0):
                g = self.e09_grid
                edge = min(abs(x - g[0]), abs(x - g[2]), abs(y - g[1]), abs(y - g[3]))
                h = e09_ground(x, y) + (h - e09_ground(x, y)) * smooth(0, 2500.0, edge)
            out.append(h)
        return out


    def carves(self):
        """Return railway embankments and cuts, excluding bridges and tunnels."""
        out = []
        for line in self.lines:
            run = []
            for q, z, ground in zip(line["pts"], line["z"], line["ground"]):
                if z - ground > BRIDGE_CM or ground - z > TUNNEL_CM:
                    if len(run) > 1:
                        out.append(run)
                    run = []
                else:
                    run.append((q[0], q[1], z))
            if len(run) > 1:
                out.append(run)
        return out

    def tunnels(self):
        """Return tunnel portal endpoints and railway elevations."""
        out = []
        for line in self.lines:
            points, heights, ground = line["pts"], line["z"], line["ground"]
            start = None
            for i in range(len(points)):
                deep = ground[i] - heights[i] > TUNNEL_CM
                if deep and start is None:
                    start = i
                if not deep and start is not None:
                    out.append((points[start], points[i], heights[start], heights[i]))
                    start = None
            if start is not None:
                out.append((points[start], points[-1], heights[start], heights[-1]))
        return out

    def bridges(self):
        """Return railway segments where the landform is cut by a bridge."""
        out = []
        for line in self.lines:
            points, heights, ground = line["pts"], line["z"], line["ground"]
            for i in range(len(points) - 1):
                if heights[i] - ground[i] > BRIDGE_CM or heights[i + 1] - ground[i + 1] > BRIDGE_CM:
                    out.append((points[i], points[i + 1], heights[i], heights[i + 1]))
        return out


def profile_height(x, y, base, amp, wavelength_km, kind):
    """Coherent terrain relief of one province at a world coordinate (cm, above sea)."""
    scale = wavelength_km * 1e5
    if kind == "ridges":
        n = (1 - abs(2 * fbm(x / scale, y / scale, 4, 913) - 1)) ** 2
    elif kind == "canyons":
        cut = abs(2 * fbm(x / scale, y / scale, 3, 917) - 1)
        n = 0.75 + 0.25 * fbm(x / 20000, y / 20000, 2, 918) - 0.9 * (1 - smooth(0.02, 0.12, cut))
    else:
        n = fbm(x / scale, y / scale, 4, 911)
        if kind == "terraces":
            # Keep terraces but join each step continuously instead of jumping at n * 6 == integer.
            n = (math.floor(n * 6) + smooth(0.54, 1.0, (n * 6) % 1)) / 6
    return (base + amp * (n - 0.35)) * 100.0


def e09_blend_weight(signed_distance_cm, blend_radius_cm):
    """Return the specialized E09 weight; signed distance is positive in E09."""
    return smooth(-blend_radius_cm, blend_radius_cm, signed_distance_cm)


def blend_e09_height(neighbor_cm, e09_cm, weight):
    """Blend adjacent-region and specialized E09 elevations."""
    return neighbor_cm + (e09_cm - neighbor_cm) * weight


def densify(pts, step):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    n = ax * ax + ay * ay
    t = 0.0 if n == 0 else min(1.0, max(0.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / n))
    return math.dist(p, (a[0] + ax * t, a[1] + ay * t)), t


def to_line(p, line):
    return min(seg_dist(p, a, b)[0] for a, b in zip(line, line[1:]))


# --- карта масштаба --------------------------------------------------------------
def write_png(path, w, h, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[j * w * 3:(j + 1) * w * 3]) for j in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def draw(s, h, path):
    """Отмывка рельефа, пути, станции; сетка 10 км. По карте видно, как велик материк в игре."""
    w, hh = s.gw, s.gh
    img = bytearray(w * hh * 3)
    for j in range(hh):
        for i in range(w):
            k = j * w + i
            z = h[k]
            if z < SEA:
                c = (70, 96, 118) if z > SEA - 900 else (52, 74, 96)
                if s.in_e09(s.x0 + i * STEP, s.y0 + j * STEP):
                    c = (150, 160, 150)
            else:
                m = (z - SEA) / 100.0
                dx = h[k + 1] - h[k - 1] if 0 < i < w - 1 else 0.0
                dy = h[k + w] - h[k - w] if 0 < j < hh - 1 else 0.0
                shade = max(0.55, min(1.25, 1.0 + (-dx - dy) / 2600.0))
                low, mid, high = (120, 146, 92), (176, 160, 112), (236, 232, 226)
                t = min(1.0, m / 300.0)
                c = tuple(a + (b - a) * t for a, b in zip(low, mid)) if m < 300 else tuple(a + (b - a) * min(1, (m - 300) / 900) for a, b in zip(mid, high))
                c = tuple(min(255, int(v * shade)) for v in c)
            img[k * 3:k * 3 + 3] = bytes(int(v) for v in c)

    def dot(x, y, r, col):
        ci, cj = round((x - s.x0) / STEP), round((y - s.y0) / STEP)
        for dj in range(-r, r + 1):
            for di in range(-r, r + 1):
                if di * di + dj * dj <= r * r and 0 <= ci + di < w and 0 <= cj + dj < hh:
                    k = ((cj + dj) * w + ci + di) * 3
                    img[k:k + 3] = bytes(col)
    for x in range(int(s.x0 // 1e6) + 1, int((s.x0 + s.size[0]) // 1e6) + 1):     # сетка 10 км
        for j in range(0, hh, 2):
            dot(x * 1e6, s.y0 + j * STEP, 0, (90, 90, 90))
    for y in range(int(s.y0 // 1e6) + 1, int((s.y0 + s.size[1]) // 1e6) + 1):
        for i in range(0, w, 2):
            dot(s.x0 + i * STEP, y * 1e6, 0, (90, 90, 90))
    for line in s.lines:
        for q in densify(line["pts"], STEP / 2):
            dot(*q, 1 if line["main"] else 0, (40, 30, 26))
    for st in s.stations:
        dot(*st["at"], 5 if st["rank"] in "HC" else 3, (180, 40, 30))
    write_png(path, w, hh, img)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import east_terrain as et
    t = et.Terrain()
    g = t.grid
    s = Sketch((g.x0, g.y0, g.x0 + g.size[0], g.y0 + g.size[1]))
    h = s.heights(lambda x, y: t.ground(x, y))
    land = sum(1 for c in s.code if c and c != "E09")
    print("набросок: %d x %d участков по %.1f км, %.0f x %.0f км, сетка %d x %d" % (s.nx, s.ny, COMPONENT / 1e5, s.size[0] / 1e5, s.size[1] / 1e5, s.gw, s.gh))
    print("суша без Поморья %.0f км², высоты %.0f..%.0f м над морем" % (land * (STEP / 1e5) ** 2, (min(h) - SEA) / 100, (max(h) - SEA) / 100))
    for code in CODES:
        ks = [k for k, c in enumerate(s.code) if c == code]
        zs = sorted(h[k] for k in ks)
        print("  %s %-22s %6.0f км²  высота %4.0f / %4.0f м" % (code, RELIEF[code][0], len(ks) * (STEP / 1e5) ** 2, (zs[len(zs) // 2] - SEA) / 100, (zs[-1] - SEA) / 100))
    length = sum(math.dist(a, b) for line in s.lines for a, b in zip(line["pts"], line["pts"][1:])) / 1e5
    print("линий %d, путей %.0f км, станций %d" % (len(s.lines), length, len(s.stations)))
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    draw(s, h, out + "_cradle.png")
    print("карта:", out + "_cradle.png")
