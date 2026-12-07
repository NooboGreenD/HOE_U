#!/usr/bin/env python3
"""Планировка поселений по образцам docs/assets/settlements (правило: docs/21 §5.4).

Поселение собирается в своих осях, в метрах: u вдоль улицы, v от рельсов или реки вглубь. Три образца Пепельного бора:
  A station  станционный посёлок: площадь у перрона, улица с дворами вдоль пути, лесной двор, смолокурня, капище
  B ring     смоляной хутор: дома кольцом лицом к колодцу, частокол с двумя воротами, печи снаружи
  C river    сплавное село: улица вдоль берега, спуск брёвен, плоты, причал, мост к капищу на другом берегу
  halt       полустанок: сторожка, вышка, водоколонка

Здесь нет движка: только стандартная библиотека. Места на W05 задаёт w05_settlements.py.
"""
import math
import random

# Полуразмеры предметов в метрах: вдоль своей оси X (у домов это сторона двери) и поперёк. Нули не участвуют в проверке наложений.
SIZE = {
    "Cabin": (4.3, 3.2), "House": (4.6, 4.0), "Tavern": (5.2, 8.0), "Store": (4.6, 6.0), "Infirmary": (4.6, 4.0), "Barn": (6.5, 4.6),
    "OpenShed": (5.6, 3.4), "Chapel": (7.8, 5.4), "Lookout": (3.4, 3.4), "StationHouse": (2.4, 1.6), "Well": (2.0, 2.0),
    "Beds": (3.2, 2.4), "Rack": (2.2, 0.9), "LogPile": (3.2, 1.8), "PlankStack": (2.2, 1.0), "SawBench": (3.4, 0.8), "Cart": (2.6, 1.0),
    "Kiln": (3.3, 2.8), "Still": (1.0, 1.0), "ShardEgg": (3.5, 3.5), "Contracts": (1.0, 0.5), "Shrine": (1.0, 1.0),
    "Workbench": (1.2, 0.8),
}
HOUSES = ("Cabin", "House")
# Набор узла: без него поселение ранга 2 и выше не принимается (docs/17 §2).
HUB_SET = ("Contracts", "Store", "Tavern", "Infirmary", "Shrine")
TALL = ("Lookout", "Chapel")                    # вертикаль, по которой посёлок узнают издали
WIND = (0.94, 0.34)                             # куда дует: дым печей уходит от домов
PLOT = 20.0                                     # ширина двора вдоль улицы


class Plan:
    """items: (вид, u, v, yaw). yaw в осях посёлка: 0 вдоль u, 90 вдоль v. Масштаба нет, подъём задаёт сборка."""

    def __init__(self, code, title, kind, rank, seed):
        self.code, self.title, self.kind, self.rank = code, title, kind, rank
        self.rng = random.Random(seed)
        self.items, self.lamps, self.streets, self.pads, self.clear, self.gates = [], [], [], [], [], []
        self.origin, self.angle, self.flip, self.level = (0.0, 0.0), 0.0, 1, None
        self.wind_local = WIND

    # --- оси -------------------------------------------------------------
    def place(self, origin, angle, flip=1):
        """origin в сантиметрах UE, angle в радианах: направление u. flip = -1, если v смотрит влево от u."""
        self.origin, self.angle, self.flip = origin, angle, flip
        c, s = math.cos(angle), math.sin(angle)
        self.wind_local = (WIND[0] * c + WIND[1] * s, flip * (-WIND[0] * s + WIND[1] * c))
        return self

    def to_ue(self, u, v):
        c, s, v = math.cos(self.angle), math.sin(self.angle), v * self.flip
        return self.origin[0] + 100.0 * (u * c - v * s), self.origin[1] + 100.0 * (u * s + v * c)

    def yaw(self, yaw):
        return math.degrees(self.angle) + self.flip * yaw

    # --- кирпичики --------------------------------------------------------
    def add(self, kind, u, v, yaw=0.0):
        self.items.append((kind, u, v, yaw))

    def lamp(self, u, v, yaw=0.0):
        self.items.append(("LampPost", u, v, yaw))
        a = math.radians(yaw)
        self.lamps.append((u + 0.7 * math.cos(a), v + 0.7 * math.sin(a), 2.9))

    def street(self, pts, half):
        self.streets.append((pts, half))

    def pad(self, pts, half, slope):
        """Земля под посёлком выравнивается: pts из одной точки дают круг."""
        self.pads.append((pts, half, slope))
        self.clear.append((pts, half - 2.0))

    def fence(self, a, b, gap=None):
        """Плетень секциями по 4 м; gap: (доля, метры) проём под калитку."""
        n = max(1, round(math.dist(a, b) / 4.0))
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for k in range(n):
            t = (k + 0.5) / n
            if gap and abs(t - gap[0]) * math.dist(a, b) < gap[1] / 2:
                continue
            self.add("Fence", a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, yaw)

    def yard(self, u, v, facing, depth=24.0, width=PLOT):
        """Двор: дом у улицы, за ним грядки и дровник, вокруг плетень. facing: +1, если двор лежит со стороны больших v."""
        rng, house = self.rng, self.rng.choice(("Cabin", "Cabin", "House"))
        shift = rng.uniform(-2.0, 2.0)
        front, back = v, v + facing * depth
        self.add(house, u + shift, v + facing * 5.4, -90.0 * facing)
        self.add("Beds", u - 4.2, v + facing * (depth - 6.5), 0)
        if rng.random() < 0.6:
            self.add("Beds", u + 4.2, v + facing * (depth - 6.5), 0)
        else:
            self.add("Rack", u + 4.4, v + facing * (depth - 6.0), rng.uniform(-20, 20))
        self.add("LogPile", u - shift * 0.5 + 3.5 * rng.choice((-1, 1)), v + facing * 12.6, 0)
        w = width / 2
        self.fence((u - w, front), (u - w, back))
        self.fence((u - w, back), (u + w, back))
        self.fence((u + w, front), (u + w, back))
        self.fence((u - w, front), (u - w + 4.0, front))
        self.fence((u + w - 4.0, front), (u + w, front))

    def tar_works(self, u, v, kilns):
        """Печи в ряд, перед ними куб, бочки и поленницы."""
        for k in range(kilns):
            self.add("Kiln", u + (k - (kilns - 1) / 2.0) * 9.0, v, 90)
        self.add("Still", u - 6.0, v + 9.0, 90)
        for k in range(10):
            self.add("TarBarrel", u + (k % 5) * 0.9, v + 9.0 + (k // 5) * 0.9, 33 * k)
        self.add("LogPile", u + 9.5, v + 10.0, 5)
        self.add("LogPile", u + 9.5, v + 14.5, -4)
        self.add("Cart", u - 1.0, v + 15.0, 25)
        self.clear.append(([(u, v + 5.0)], 19.0))
        self.streets.append(([(u - 8.0, v + 6.5), (u + 8.0, v + 6.5)], 4.0))

    def log_yard(self, u, v):
        """Лесной двор: навес с пилой, штабеля брёвен и досок."""
        self.add("OpenShed", u, v, 0)
        self.add("SawBench", u, v, 0)
        for k in range(4):
            self.add("LogPile", u - 11.0 + 7.4 * k, v + 9.0, self.rng.uniform(-4, 4))
            self.add("PlankStack", u - 9.0 + 5.6 * k, v - 7.5, self.rng.uniform(-4, 4))
        self.add("Cart", u + 10.5, v + 1.0, 60)
        self.clear.append(([(u, v)], 19.0))
        self.streets.append(([(u - 10.0, v), (u + 10.0, v)], 4.0))

    def stumps(self, u, v, r0, r1, n):
        """Вырубка: пни по кольцу, лес за ними начинается не сразу."""
        for _ in range(n * 6):
            if n == 0:
                break
            a, r = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(r0, r1)
            x, y = u + r * math.cos(a), v + r * math.sin(a)
            if self.free(x, y, 1.5):
                self.add("Stump", x, y, self.rng.uniform(0, 360))
                n -= 1

    def holy_place(self, u, v, yaw, chapel=True):
        """Осколок в кольце огней и плетне, рядом молельня Синода. Вход со стороны yaw."""
        a = math.radians(yaw)
        e = (math.cos(a), math.sin(a))
        self.add("ShardEgg", u, v, 0)
        self.add("VeinRoots", u, v, 0)
        for k in range(10):
            b = a + 2 * math.pi * (k + 0.5) / 10
            self.add("Brazier", u + 7.5 * math.cos(b), v + 7.5 * math.sin(b), 36 * k)
        for k in range(20):
            b = a + 2 * math.pi * (k + 0.5) / 20
            if k not in (0, 19):
                self.add("Fence", u + 12.7 * math.cos(b), v + 12.7 * math.sin(b), math.degrees(b) + 90)
        self.clear.append(([(u, v)], 16.0))
        self.street([(u + e[0] * 11, v + e[1] * 11), (u + e[0] * 24, v + e[1] * 24)], 2.5)
        if chapel:
            self.add("Chapel", u + e[0] * 22 - e[1] * 11, v + e[1] * 22 + e[0] * 11, yaw - 90)
            self.add("Shrine", u + e[0] * 19 + e[1] * 4.5, v + e[1] * 19 - e[0] * 4.5, yaw + 90)
            self.clear.append(([(u + e[0] * 22 - e[1] * 11, v + e[1] * 22 + e[0] * 11)], 11.0))

    # --- проверки ----------------------------------------------------------
    def corners(self, item, grow=0.0):
        kind, u, v, yaw = item
        hx, hy = SIZE[kind]
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        return [(u + x * c - y * s, v + x * s + y * c) for x, y in
                ((hx + grow, hy + grow), (-hx - grow, hy + grow), (-hx - grow, -hy - grow), (hx + grow, -hy - grow))]

    def free(self, u, v, r):
        for it in self.items:
            if it[0] in SIZE and math.hypot(it[1] - u, it[2] - v) < r + math.hypot(*SIZE[it[0]]):
                return False
        return all(segment_distance((u, v), pts) > half + r for pts, half in self.streets)

    def houses(self):
        return [i for i in self.items if i[0] in HOUSES]

    def check(self):
        """Правило §5.4 как проверка. Пустой список: посёлок можно строить."""
        bad, kinds = [], [i[0] for i in self.items]
        lo, hi = {0: (1, 3), 1: (3, 12), 2: (8, 40)}[self.rank]
        if not lo <= len(self.houses()) <= hi:
            bad.append("домов %d, нужно от %d до %d" % (len(self.houses()), lo, hi))
        if self.rank >= 2:
            bad += ["нет набора узла: " + k for k in HUB_SET if k not in kinds]
        if not any(k in kinds for k in TALL):
            bad.append("нет вертикального ориентира")
        if self.rank >= 1 and "Well" not in kinds:
            bad.append("нет колодца")
        if self.kind == "ring" and len(self.gates) < 2:
            bad.append("у частокола меньше двух ворот")
        solid = [i for i in self.items if i[0] in SIZE and i[0] != "SawBench"]
        for n, a in enumerate(solid):
            for b in solid[n + 1:]:
                if math.hypot(a[1] - b[1], a[2] - b[2]) < math.hypot(*SIZE[a[0]]) + math.hypot(*SIZE[b[0]]) and \
                        overlap(self.corners(a), self.corners(b)):
                    bad.append("наложение: %s и %s у (%.0f, %.0f)" % (a[0], b[0], a[1], a[2]))
        for i in solid:
            if i[0] in HOUSES + ("Tavern", "Store", "Infirmary", "Barn", "Chapel"):
                for pts, half in self.streets:
                    if any(segment_distance(q, pts) < half - 0.6 for q in self.corners(i)):
                        bad.append("%s стоит на улице у (%.0f, %.0f)" % (i[0], i[1], i[2]))
                        break
        # Дым не идёт на дома: от печи до дома не ближе 35 м, и дом не стоит прямо под ветром.
        w = self.wind_local
        for k in (i for i in self.items if i[0] == "Kiln"):
            for h in self.houses():
                du, dv = h[1] - k[1], h[2] - k[2]
                d = math.hypot(du, dv)
                if d < 35 or (d < 90 and (du * w[0] + dv * w[1]) / d > 0.8):
                    bad.append("печь у (%.0f, %.0f) дымит на дом (%.0f, %.0f)" % (k[1], k[2], h[1], h[2]))
        return bad


def segment_distance(p, pts):
    if len(pts) == 1:
        return math.dist(p, pts[0])
    best = 1e9
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
        best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
    return best


def overlap(p, q):
    """Пересекаются ли два выпуклых четырёхугольника (разделяющая ось)."""
    for poly in (p, q):
        for i in range(4):
            a, b = poly[i], poly[(i + 1) % 4]
            n = (b[1] - a[1], a[0] - b[0])
            s, t = [n[0] * c[0] + n[1] * c[1] for c in p], [n[0] * c[0] + n[1] * c[1] for c in q]
            if max(s) <= min(t) + 1e-6 or max(t) <= min(s) + 1e-6:
                return False
    return True


# ---------------------------------------------------------------------------
# Образцы
# ---------------------------------------------------------------------------
def station(plan, yards):
    """A. Начало осей в AHoeStationHub: u по ходу поезда, v от рельсов за перрон. Перрон занимает u от -80 до 8, v до 6."""
    p, street = plan, 50.0
    half = PLOT / 2
    p.pad([(-110, 46), (70, 46)], 40.0, 30.0)
    p.street([(-125, street), (85, street)], 3.6)
    p.street([(-20, 8), (-20, street)], 4.0)                                # от перрона к улице
    p.street([(-20, 28), (-20.1, 28)], 10.0)                                # площадь
    p.add("StationHouse", -84.5, -0.7, 0)
    p.add("WaterCrane", 14.0, -1.4, 0)
    p.add("Lookout", 24.0, 15.0, 0)
    p.add("Well", -20.0, 30.0, 0)
    p.add("Contracts", -29.0, 14.0, 90)
    p.add("Tavern", -40.5, 31.0, 0)
    p.add("Store", 0.5, 31.0, 180)
    p.add("Infirmary", -20.0, street + 9.4, -90)
    p.add("Workbench", -11.0, 14.0, 90)
    for u, v in ((-31, 20), (-9, 20), (-31, 41), (-9, 41)):
        p.lamp(u, v, 90 if v < 30 else -90)
    # Дворы: сначала дальняя сторона улицы от площади в обе стороны, потом ближняя.
    far = [s * (half + 12.0 + PLOT * k) - 20.0 for k in range(4) for s in (-1, 1)]
    near = [-78.0, 32.0, -98.0, 52.0]
    for k in range(yards):
        if k < len(far):
            p.yard(far[k], street + 4.6, 1)
        else:
            p.yard(near[k - len(far)], street - 4.6, -1, 22.0)
    for k in range(-4, 4):
        p.lamp(-20 + 24 * k + 12, street - 4.2, 90)
    # Промыслы по концам улицы: печи под ветром, лесной двор с другой стороны.
    down = 1 if p.wind_local[0] >= 0 else -1
    tar_u, log_u = (122.0, -152.0) if down > 0 else (-162.0, 112.0)
    p.street([(85 if down > 0 else -125, street), (tar_u, street + 6)], 3.0)
    p.street([(-125 if down > 0 else 85, street), (log_u, street - 8)], 3.0)
    p.tar_works(tar_u + 12 * down, street + 8, 3)
    p.log_yard(log_u, street - 8)
    p.pad([(tar_u + 12 * down, street + 13)], 20.0, 25.0)
    p.pad([(log_u, street - 8)], 20.0, 25.0)
    p.street([(-32.0, street), (-32.0, 82), (-20, 100), (-20, 118)], 2.0)      # тропа к капищу между дворами
    p.holy_place(-20.0, 142.0, -90)
    p.pad([(-20, 135)], 26.0, 25.0)
    p.stumps(-20, 60, 75, 125, 46)
    return p


def ring(plan, slots, roads):
    """B. Дома кольцом. slots: сколько мест в кольце, roads: два угла ворот в градусах."""
    p = plan
    services = ["Tavern", "Store", "Infirmary"] if p.rank >= 2 else []
    inner = p.rank >= 2 and slots > 16              # большой посёлок: службы стоят вторым кольцом у колодца
    slots -= 3 if inner else 0
    arc = 15.5                                      # столько метров кольца нужно одному двору
    r = max(26.0, slots * arc / (2 * math.pi) + 3.0)
    wall = r + 25.0
    p.pad([(0, 0)], wall + 4.0, 35.0)
    p.street([(0, 0), (0.1, 0)], 13.0 if inner else r - 13.0)
    if inner:
        p.street([((r - 10) * math.cos(k * math.pi / 12), (r - 10) * math.sin(k * math.pi / 12)) for k in range(25)], 3.2)
    for g in roads:
        a = math.radians(g)
        start = 10.0 if inner else r - 14
        p.street([(start * math.cos(a), start * math.sin(a)), ((wall + 22) * math.cos(a), (wall + 22) * math.sin(a))], 3.2)
    p.add("Well", 0, 0, 0)
    p.add("Contracts", -5.5, 3.5, 0)
    p.add("Workbench", 5.5, -4.0, 180)
    if inner:
        for k, what in enumerate(services):
            g = roads[0] + 45.0 + 120.0 * k
            p.add(what, 23.0 * math.cos(math.radians(g)), 23.0 * math.sin(math.radians(g)), g + 180)
        services = []

    def angles(n):
        """Места по кольцу, кроме ворот."""
        out = []
        for k in range(n * 4):
            g = roads[0] + 360.0 * (k + 0.5) / (n * 4)
            if all(abs((g - x + 180) % 360 - 180) * math.pi / 180 * r > 13.5 for x in roads) and \
                    all(abs((g - x + 180) % 360 - 180) * math.pi / 180 * r > arc - 0.6 for x in out):
                out.append(g)
        return out
    spots = angles(slots)
    order = services + ["Yard"] * max(0, len(spots) - len(services))
    step = max(1, len(spots) // (len(services) + 1)) if services else 1
    for s_index, s in enumerate(services):          # службы стоят вразбивку между домами
        order.remove(s)
        order.insert(min(len(order), s_index * step), s)
    for g, what in zip(spots, order):
        a = math.radians(g)
        c, s = math.cos(a), math.sin(a)
        if what == "Yard":
            p.add(p.rng.choice(("Cabin", "Cabin", "House")), r * c, r * s, g + 180)
            for side in (-1, 1):
                p.add("Beds", (r + 13.5) * c - side * 4.0 * s, (r + 13.5) * s + side * 4.0 * c, g + 90)
        else:
            p.add(what, (r + 1.0) * c, (r + 1.0) * s, g + 180)
    n = round(2 * math.pi * wall / 4.0)
    for k in range(n):
        g = roads[0] + 360.0 * k / n
        if min(abs((g - x + 180) % 360 - 180) for x in roads) * math.pi / 180 * wall > 4.6:
            p.add("Palisade", wall * math.cos(math.radians(g)), wall * math.sin(math.radians(g)), g + 90)
    for g in roads:
        a = math.radians(g)
        p.gates.append(g)
        p.add("Gate", wall * math.cos(a), wall * math.sin(a), g)
        for side in (-1, 1):
            p.lamp((wall + 3) * math.cos(a) - side * 5 * math.sin(a), (wall + 3) * math.sin(a) + side * 5 * math.cos(a), g + 90 * -side)
    for k in range(6):
        a = math.radians(60 * k + 30)
        out = r - 15 if inner else r - 11
        p.lamp(out * math.cos(a), out * math.sin(a), 60 * k + 210)
    g = math.radians(roads[0] + 14.0 * 57.3 / wall)
    p.add("Lookout", (wall + 7.0) * math.cos(g), (wall + 7.0) * math.sin(g), math.degrees(g))

    def outside(want, reach, width):
        """Угол за стеной ближе всего к want, свободный от дорог."""
        best = min((abs((q - want + 180) % 360 - 180), q) for q in range(0, 360, 3)
                   if all(abs((q - x + 180) % 360 - 180) * math.pi / 180 * reach > width for x in list(roads) + taken))
        taken.append(best[1])
        return math.radians(best[1])
    taken = []
    down = math.degrees(math.atan2(p.wind_local[1], p.wind_local[0]))
    a, far = outside(down, wall + 38, 30), wall + 38
    u, v = far * math.cos(a), far * math.sin(a)
    p.tar_works(u, v, 2 if p.rank < 2 else 3)
    p.pad([(u, v + 5)], 20.0, 25.0)
    a = outside(down + 120, wall + 18, 34)
    u, v = (wall + 18) * math.cos(a), (wall + 18) * math.sin(a)
    p.add("Barn", u, v, math.degrees(a) + 180)
    p.clear.append(([(u, v)], 14.0))
    for side in (-1, 1):
        p.add("Rack", u - side * 9 * math.sin(a), v + side * 9 * math.cos(a), math.degrees(a))
    a = outside(down + 220, wall + 34, 34)
    far = wall + (52 if p.rank >= 2 else 34)
    p.holy_place(far * math.cos(a), far * math.sin(a), math.degrees(a) + 180, p.rank >= 2)
    p.pad([(far * math.cos(a), far * math.sin(a))], 18.0, 25.0)
    p.stumps(0, 0, wall + 5, wall + 34, 34)
    return p


def river(plan, yards):
    """C. Начало осей на оси реки: u по течению, v от воды на берег села. Река от -19 до 19, берег от 24."""
    p, street = plan, 46.0
    end = 36.5 + PLOT * ((yards + 1) // 2)
    p.pad([(-end + 20, street + 8), (end - 20, street + 8)], 28.0, 9.0)
    p.street([(-end, street), (end, street)], 3.6)
    p.street([(0, street), (0.1, street)], 9.0)
    p.add("Well", 0, street + 6.0, 0)
    p.add("Contracts", -7.0, street + 5.5, -90)
    p.add("Workbench", 7.0, street + 5.5, -90)
    p.add("Tavern", 0, street + 18.5, -90)
    p.add("Store", -18.5, street + 10.0, -90)
    p.add("Infirmary", 17.5, street + 9.6, -90)
    for k in range(yards):
        side = -1 if k % 2 else 1
        p.yard(side * (36.5 + PLOT * (k // 2)), street + 4.6, 1, 24.0)
    for k in range(-3, 4):
        p.lamp(26.0 * k + 13, street - 4.4, 90)
    # Берег: причал и мост у площади, спуск брёвен и плоты ниже по течению.
    p.add("Jetty", -26.0, 17.0, -90)
    p.street([(-26, 26), (-26, street)], 2.0)
    p.street([(0, 26), (0, street)], 2.6)
    for k in range(10):
        p.add("Bridge", 0, -30.0 + 6.0 * k, 90)
    p.add("LogSlide", 44.0, 24.0, -90)
    p.add("LogPile", 36.0, 33.0, 90)
    p.add("LogPile", 52.0, 33.0, 90)
    for k in range(5):
        p.add("Raft", 30.0 + 9.5 * k, 11.0 + (k % 2) * 1.5, p.rng.uniform(-6, 6))
    p.add("Lookout", -44.0, 33.0, 0)
    p.add("Rack", -56.0, 34.0, 0)
    p.add("Rack", -62.0, 34.0, 0)
    down = 1 if p.wind_local[0] >= 0 else -1
    p.log_yard(-down * (end + 22), street + 4)
    p.pad([(-down * (end + 22), street + 4)], 20.0, 12.0)
    p.tar_works(down * (end + 58), street + 4, 2)
    p.pad([(down * (end + 58), street + 9)], 20.0, 12.0)
    p.street([(down * end, street), (down * (end + 46), street + 10)], 3.0)
    # Капище на другом берегу, за мостом.
    p.street([(0, -26), (0, -42)], 2.4)
    p.holy_place(0.0, -66.0, 90)
    p.pad([(0, -58)], 26.0, 12.0)
    p.stumps(0, street + 30, 55, 100, 30)
    return p


def halt(plan):
    """Полустанок у перрона: сторожка, сарай, вышка."""
    p = plan
    p.pad([(-40, 22), (0, 22)], 18.0, 25.0)
    p.street([(-20, 8), (-20, 20)], 3.0)
    p.add("StationHouse", -84.5, -0.7, 0)
    p.add("WaterCrane", 14.0, -1.4, 0)
    p.add("Cabin", -32.0, 22.0, 0)
    p.add("Barn", -6.0, 25.0, 180)
    p.add("Lookout", 16.0, 16.0, 0)
    p.add("LogPile", -32.0, 30.0, 0)
    p.lamp(-25, 12, 90)
    p.lamp(-15, 12, 90)
    p.stumps(-20, 25, 28, 60, 14)
    return p


def choose(rank, station_m, river_m):
    """Какой образец подходит месту: станция рядом, берег рядом или хутор."""
    if station_m < 250:
        return "station" if rank >= 2 else "halt"
    return "river" if rank >= 2 and river_m < 550 else "ring"


def draw_svg(plans, path):
    """Чертёж для просмотра: каждый посёлок в своих осях, 2 пикселя на метр."""
    colors = {"Fence": "#9a7b4f", "Palisade": "#5b4226", "Gate": "#d08020", "LampPost": "#ffb000", "Stump": "#c8b090", "Kiln": "#c04020",
              "ShardEgg": "#10b0c0", "Brazier": "#ff8030", "Well": "#3060d0", "Beds": "#70a050", "Chapel": "#404060", "Bridge": "#907050"}
    out, y0, width = [], 0, 1000
    for p in plans:
        out.append('<g transform="translate(500,%d) scale(2)"><text x="-240" y="-150" font-size="9">%s «%s», %s, ранг %d, домов %d</text>'
                   % (y0 + 360, p.code, p.title, p.kind, p.rank, len(p.houses())))
        for pts, half in p.streets:
            d = " ".join("%.1f,%.1f" % q for q in pts)
            out.append('<polyline points="%s" fill="none" stroke="#e0d4b8" stroke-width="%.1f" stroke-linecap="round"/>' % (d, 2 * half))
        for it in p.items:
            c = colors.get(it[0], "#806040")
            if it[0] in SIZE:
                out.append('<polygon points="%s" fill="%s"><title>%s</title></polygon>' % (" ".join("%.1f,%.1f" % q for q in p.corners(it)), c, it[0]))
                if it[0] in HOUSES + ("Tavern", "Store", "Infirmary", "Chapel", "Barn"):
                    a = math.radians(it[3])
                    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="red" stroke-width=".8"/>' % (
                        it[1], it[2], it[1] + SIZE[it[0]][0] * math.cos(a), it[2] + SIZE[it[0]][0] * math.sin(a)))
                    if it[0] not in HOUSES:
                        out.append('<text x="%.1f" y="%.1f" font-size="5">%s</text>' % (it[1], it[2], it[0]))
            elif it[0] in ("Fence", "Palisade"):
                a = math.radians(it[3])
                out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width=".7"/>' % (
                    it[1] - 2 * math.cos(a), it[2] - 2 * math.sin(a), it[1] + 2 * math.cos(a), it[2] + 2 * math.sin(a), c))
            else:
                out.append('<circle cx="%.1f" cy="%.1f" r="1.2" fill="%s"><title>%s</title></circle>' % (it[1], it[2], c, it[0]))
        out.append("</g>")
        y0 += 760
    with open(path, "w", encoding="utf-8") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"><rect width="100%%" height="100%%" fill="#f6f2e8"/>%s</svg>'
                % (width, y0, "\n".join(out)))
