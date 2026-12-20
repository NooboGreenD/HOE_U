#!/usr/bin/env python3
"""Воздушное бюро (docs/22 §3.5, docs/44): места причальных мачт, путь и расписание лайнеров. Без движка.

  python tools/world/airways.py                 проверить сохранённые линии без расчёта ландшафта
  python tools/world/airways.py --candidate     пересчитать пробный файл airways.candidate.json

Для сборки карты используется сохранённое расписание airways.json.
Старые модели рельефа и Пристани нужны только для пробного расчёта. Параметр --keep сохраняет места мачт.

Мировые сутки идут два часа. Служебные сутки лайнеров начинаются на рассвете, в 06:00: в этот миг все четыре судна стоят
у мачт, каждое у своей. Поэтому в нелётный день Мельницы (одиннадцатый) они просто остаются там до следующего рассвета.
На линии два лайнера, второй идёт тем же путём на полсуток позже.
"""
import argparse
import bisect
import json
import math
import os
import sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "airways.json")
# Размеры из tools/ue-editor/air_meshes.py, см.
BERTH_X = 5850.0            # от оси мачты до середины лайнера
BERTH_Z = 5070.0            # ось оболочки над порогом мачты
HALF = 5500.0
BELLY = 1650.0              # от оси оболочки до низа гондолы
# Мачта: код, название, вид, у какого плана искать место, от и до какого расстояния, м.
MASTS = [("stuzhen", "Стужень", "Granite", "A0", 120, 900), ("kapishche", "Капище Углей", "White", "E1", 60, 700), ("home", "Бор-Пассаж", "Larch", "BP", 60, 600),
         ("harbour", "Полукружье", "Light", "L1", 140, 900), ("strait", "Полукружье, морская", "Light", "L1", 140, 1100), ("customs", "Таможенный остров", "Iron", "T2", 0, 0), ("pristan", "Мглистая Пристань", "Iron", "P0", 300, 1100)]
# Остановки круга. Первая стоянка делится на начало и конец суток.
# Служебные сутки оба лайнера линии начинают на её концах, поэтому в Полукружье у каждой линии своя мачта.
LINES = [("Западная линия", ("Юрма", "Глухарь"), ["stuzhen", "kapishche", "home", "harbour", "home", "kapishche"]),
         ("Линия пролива", ("Альбатрос", "Буревестник"), ["strait", "customs", "pristan", "customs"])]
DAY = 1440.0
SECONDS = 5.0               # секунд игрока в минуте мира
TOP = 2400.0                # полный ход, см/с: канонные 60 км/ч в масштабе карты
PUSH = 45.0                 # разгон, см/с²
ASTERN = 22000.0            # столько отходит кормой
TURN = 4.5                  # разворот, градусов в секунду
LANE = 22000.0              # встречные расходятся: каждый держит вправо от оси
DOCK = 30.0                 # обычная стоянка, минуты мира
KEY = 1.0
OVER = 15000.0              # высота хода над землёй


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class World:
    """Земля обоих материков и островов и всё, что на ней построено."""

    def __init__(self):
        directory = os.path.dirname(os.path.abspath(__file__))
        if directory not in sys.path:
            sys.path.insert(0, directory)
        import east_settlements as es
        import east_terrain as et
        import west_settlements as ws
        import west_terrain as wt
        self.sea, self.terrace = wt.SEA, es.TERRACE
        self.west, self.land, self.rocks = wt.Terrain(), et.Terrain(), et.Isles()
        self.plans = {p.code: p for p in ws.build(self.west)}
        east = es.build(self.land) + es.build_isles(self.rocks)
        self.east = {p.code: p for p in east}
        for code in ("P0", "T2"):
            self.plans[code] = self.east[code]
        self.mid = (self.plans["BP"].origin[0] + self.east["T2"].origin[0]) * 0.6

    def terrain(self, x):
        return self.west if x < self.mid else self.land

    def ground(self, x, y):
        if math.dist((x, y), self.east["T2"].origin) < 250000:
            z = self.rocks.ground(x, y)
        else:
            z = self.terrain(x).ground(x, y)
        return max(z, self.sea)


def find_site(w, mast, taken):
    code, title, look, plan, near, far = mast
    p = w.plans[plan]
    if code == "customs":
        # Терраса острова: место прежней мачты, корма лайнера над морем.
        x, y = p.to_ue(160.0, -70.0)
        return x, y, w.terrace, min((open_sky(w, x, y, w.terrace, a), a) for a in range(0, 360, 10))[1], 0.0
    t = w.terrain(p.origin[0])
    others = (w.plans if t is w.west else w.east).values()
    things = [(q.to_ue(*i[1:3]), i[0]) for q in others if math.dist(q.origin, p.origin) < 200000 for i in q.items]
    lanes = [q.to_ue(*v) for q in others if math.dist(q.origin, p.origin) < 200000 for s in q.streets for a, b in zip(s[0], s[0][1:])
             for v in [(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8) for k in range(9)]]
    roads = [q[:2] for r in t.roads for q in r if math.dist(q[:2], p.origin) < 200000]
    best = None
    for k in range(1400):
        a, r = k * 2.39996, 100 * math.sqrt(near ** 2 + (far ** 2 - near ** 2) * k / 1400)
        x, y = p.origin[0] + r * math.cos(a), p.origin[1] + r * math.sin(a)
        if t.coast(*t.p.to_map(x, y)) * t.p.cm < 4000 or t._near_rail(x, y)[0] < 4500 or t._near_river(x, y)[0] < 5000 or t.lake(x, y) < 3000:
            continue
        if min((math.dist((x, y), q) for q, _ in things), default=1e9) < 3300 or min((math.dist((x, y), q) for q in lanes + roads), default=1e9) < 2300:
            continue
        if min((math.dist((x, y), q) for q in taken), default=1e9) < 38000:
            continue
        zs = [t.ground(x + d * math.cos(b), y + d * math.sin(b)) for d in (500, 1100, 1900) for b in (j * math.pi / 5 for j in range(10))]
        spread = max(zs) - min(zs)
        if spread > 260 or min(zs) < w.sea + 180:
            continue
        sky, yaw = min((open_sky(w, x, y, max(zs), g), g) for g in range(0, 360, 15))
        score = spread * 2 + sky + r * 0.02
        if best is None or score < best[0]:
            best = score, x, y, max(zs) + 40, yaw, spread          # рельеф карты мельче расчётного: цоколь с запасом
    if best is None:
        raise SystemExit("нет места для мачты %s" % title)
    return best[1:]


def open_sky(w, x, y, z, yaw):
    """Насколько земля мешает лайнеру стоять и подходить с этой стороны."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return sum(max(0.0, w.ground(x + d * c - v * s, y + d * s + v * c) - z - (d - 12000) * 0.05 * (d > 12000) + 300) for d in range(2000, 90000, 8000) for v in (-2500, 2500))


def round_off(pts):
    for _ in range(6):
        pts = pts[:1] + [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for a, b in zip(pts, pts[1:]) for f in (0.25, 0.75)] + pts[-1:]
    return pts


class Track:
    """Кривая по длине."""

    def __init__(self, pts):
        self.pts, self.run = pts, [0.0]
        for a, b in zip(pts, pts[1:]):
            self.run.append(self.run[-1] + math.dist(a, b))
        self.total = self.run[-1]

    def at(self, s):
        s = min(max(s, 0.0), self.total)
        i = min(max(bisect.bisect_right(self.run, s) - 1, 0), len(self.pts) - 2)
        f = (s - self.run[i]) / max(1e-6, self.run[i + 1] - self.run[i])
        return tuple(p + (q - p) * f for p, q in zip(self.pts[i], self.pts[i + 1]))


def leg(w, a, b):
    """Перелёт от мачты a к мачте b: функция секунды -> (x, y, z, курс) и длительность в секундах."""
    def unit(m):
        return math.cos(math.radians(m["yaw"])), math.sin(math.radians(m["yaw"]))
    ua, ub = unit(a), unit(b)

    def off(m, u, d):
        return m["x"] + u[0] * (BERTH_X + d), m["y"] + u[1] * (BERTH_X + d)
    start, gate = off(a, ua, ASTERN), off(b, ub, 130000.0)
    n = math.dist(start, gate)
    h = ((gate[0] - start[0]) / n, (gate[1] - start[1]) / n)
    lane = min(LANE, n * 0.1)
    side = (-h[1] * lane, h[0] * lane)                # вправо от хода: Y в UE смотрит на юг
    run = min(120000.0, n * 0.3)
    mid = [(start[0] + h[0] * run + side[0], start[1] + h[1] * run + side[1]), (gate[0] - h[0] * run + side[0], gate[1] - h[1] * run + side[1])]
    flat = Track(round_off([start, *mid, gate, off(b, ub, 40000.0), off(b, ub, 0.0)]))
    za, zb = a["z"] + BERTH_Z, b["z"] + BERTH_Z

    # Высота: над самым высоким местом вокруг, подъём и спуск пологие.
    step = 4000.0
    count = int(flat.total / step) + 2
    floor = []
    for i in range(count):
        x, y = flat.at(i * step)
        floor.append(max(w.ground(x + dx, y + dy) for dx, dy in ((0, 0), (9000, 0), (-9000, 0), (0, 9000), (0, -9000))) + OVER)
    lift = [max(floor[max(0, i - 4):i + 5]) for i in range(count)]
    for order in (range(1, count), range(count - 2, -1, -1)):
        back = -1 if order.step > 0 else 1
        for i in order:
            lift[i] = max(lift[i], lift[i + back] - step * 0.045)
    lift = [sum(lift[max(0, i - 8):i + 9]) / len(lift[max(0, i - 8):i + 9]) for i in range(count)]
    climb = za + 6000.0

    def height(s):
        i = min(int(s / step), count - 2)
        z = lift[i] + (lift[i + 1] - lift[i]) * (s / step - i)
        rest = flat.total - s
        z = min(z, climb + 0.13 * s)
        # Последние 400 м почти ровно, причаливает сверху вниз.
        down = zb + 900.0 * ease(rest / 25000.0) + 0.13 * max(0.0, rest - 32000.0)
        return min(z, down)

    # Время хода: разгон, полный ход, перед мачтой малый.
    def speed(s):
        rest = flat.total - s
        return max(30.0, min(TOP, math.sqrt(2 * PUSH * s + 900.0), math.sqrt(2 * PUSH * 0.45 * rest + 4.0) if rest < 60000 else math.sqrt(2 * PUSH * rest)))
    clock, s, t = [(0.0, 0.0)], 0.0, 0.0
    while s < flat.total - 1:
        d = min(max(20.0, speed(s) * 0.5), flat.total - s)
        t += d / speed(s + d / 2)
        s += d
        clock.append((t, s))
    times = [q[0] for q in clock]
    p0, p1 = flat.at(0), flat.at(6000)
    course0 = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    nose = a["yaw"] + 180.0
    spin = (course0 - nose + 180.0) % 360.0 - 180.0
    back_t, spin_t = 46.0, max(10.0, abs(spin) / TURN * 1.5)

    def pose(sec):
        if sec <= back_t:
            f = ease(sec / back_t)
            x, y = off(a, ua, ASTERN * f)
            return x, y, za + 3600.0 * ease(sec / (back_t + spin_t)) * 1.0, nose
        if sec <= back_t + spin_t:
            f = ease((sec - back_t) / spin_t)
            return (*start, za + 3600.0 * ease(sec / (back_t + spin_t)), nose + spin * f)
        k = sec - back_t - spin_t
        i = min(max(bisect.bisect_right(times, k) - 1, 0), len(clock) - 2)
        s = clock[i][1] + (clock[i + 1][1] - clock[i][1]) * min(1.0, (k - times[i]) / max(1e-6, times[i + 1] - times[i]))
        p, q = flat.at(s - 5000), flat.at(s + 5000)
        turn = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        z = za + 3600.0 + (height(s) - za - 3600.0) * ease(s / 30000.0)
        return (*flat.at(s), z, turn)
    return pose, back_t + spin_t + times[-1], flat.total


def soften(keys, rows):
    """Повороты плавные: каждая минута полёта усредняется с соседними. У мачты окно сходит на нет, причал не сдвигается."""
    free = [min(abs(i * KEY - m) for _, a, b in rows for m in (a, b)) / KEY if not any(a <= i * KEY <= b for _, a, b in rows) else 0 for i in range(len(keys))]

    def mean(i, axis, most):
        w = min(most, int(free[i]))
        part = [k[axis] for k in keys[i - w:i + w + 1]]
        return sum(part) / len(part)
    return [(mean(i, 0, 4), mean(i, 1, 4), mean(i, 2, 4), mean(i, 3, 12)) for i in range(len(keys))]


def plan_line(w, masts, stops):
    """Круг длиной в сутки: ключи пути и остановки. Лишнее время уходит в стоянки на концах линии и в Бор-Пассаже на обратном пути."""
    legs = [leg(w, masts[a], masts[b]) for a, b in zip(stops, stops[1:] + stops[:1])]
    fly = [math.ceil(q[1] / SECONDS) for q in legs]
    spare = DAY - sum(fly) - DOCK * len(stops)
    print("  перелёты, минут игрока: %s; км: %s; запас %.0f минут мира" % (["%.1f" % (f / 12) for f in fly], ["%.1f" % (q[2] / 1e5) for q in legs], spare))
    if spare < 0:
        raise SystemExit("круг не помещается в сутки")
    dock = [DOCK] * len(stops)
    far = len(stops) // 2
    first = math.floor((DAY / 2 - sum(fly[:far]) - DOCK * (far - 1)) / 2)      # целые минуты: стоянка кончается ровно на ключе пути
    dock[far] = DAY - 2 * first - sum(fly) - DOCK * (len(stops) - 2)
    if min(first * 2, dock[far]) < DOCK:
        raise SystemExit("на конце линии нет времени на стоянку: %.0f и %.0f" % (first * 2, dock[far]))
    keys, rows, now, yaw = [], [], first, None
    table = [(0.0, first, None, masts[stops[0]])]
    rows.append([stops[0], 0.0, first])
    for k, (pose, _, _) in enumerate(legs):
        table.append((now, now + fly[k], (pose, legs[k][1]), None))
        now += fly[k]
        if k + 1 < len(stops):
            table.append((now, now + dock[k + 1], None, masts[stops[k + 1]]))
            rows.append([stops[k + 1], now, now + dock[k + 1]])
            now += dock[k + 1]
    table.append((now, DAY, None, masts[stops[0]]))
    rows.append([stops[0], now, DAY])
    for i in range(round(DAY / KEY) + 1):
        m = i * KEY
        a, b, move, mast = next(r for r in table if r[0] <= m <= r[1])
        if move:
            q = move[0](min((m - a) / (b - a), 1.0) * move[1])
        else:
            r = math.radians(mast["yaw"])
            q = mast["x"] + BERTH_X * math.cos(r), mast["y"] + BERTH_X * math.sin(r), mast["z"] + BERTH_Z, mast["yaw"] + 180.0
        yaw = q[3] if yaw is None else yaw + (q[3] - yaw + 180.0) % 360.0 - 180.0
        keys.append((q[0], q[1], q[2], yaw))
    return soften(keys, rows), rows


def check(w, masts, lines):
    bad, low = [], 1e9
    for line in lines:
        keys = line["keys"]
        for i, (x, y, z, yaw) in enumerate(keys):
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            gap = min(z - BELLY - w.ground(x + d * c, y + d * s) for d in (-HALF, 0, HALF))
            docked = any(a <= i * KEY <= b for _, a, b in line["stops"])
            if not docked:
                low = min(low, gap)
                if gap < 2400:
                    bad.append("%s: в минуту %d под гондолой %.0f м" % (line["title"], i, gap / 100))
        for p, q in zip(keys, keys[1:]):
            if math.dist(p[:3], q[:3]) / KEY / SECONDS > TOP * 1.1 or abs(p[3] - q[3]) / KEY / SECONDS > TURN * 1.3:
                bad.append("%s: рывок %.0f см/с, %.1f град/с" % (line["title"], math.dist(p[:3], q[:3]) / KEY / SECONDS, abs(p[3] - q[3]) / KEY / SECONDS))
    # Все четыре судна: у одной мачты по одному, в воздухе не ближе 250 м.
    n = round(DAY / KEY)
    ships = [(line, half) for line in lines for half in (0, n // 2)]
    near = (1e9, 0)
    for i in range(n):
        at = [line["keys"][(i + half) % n] for line, half in ships]
        for a in range(4):
            for b in range(a):
                near = min(near, (math.dist(at[a][:3], at[b][:3]), i))
    if near[0] < 25000:
        bad.append("лайнеры сходятся на %.0f м в минуту %d" % (near[0] / 100, near[1]))
    for half in (0, n // 2):
        for line in lines:
            if not any(a <= half * KEY <= b for _, a, b in line["stops"]):
                bad.append("%s: в 06:00 лайнер в воздухе" % line["title"])
    print("ниже всего под гондолой %.0f м, ближе всего лайнеры %.0f м" % (low / 100, near[0] / 100))
    return bad


def hour(minute):
    m = round(minute + 360) % 1440
    return "%02d:%02d" % (m // 60, m % 60)


def validate_service(data):
    """Validate the saved service without importing terrain or spawning anything."""
    masts, lines = data["masts"], data["lines"]
    if set(masts) != {row[0] for row in MASTS} or len(lines) != len(LINES):
        raise ValueError("Incomplete airway service")
    for code, name, look, *_ in MASTS:
        mast = masts[code]
        if (mast["title"] != name or mast["look"] != look or
                not all(math.isfinite(mast[k]) for k in ("x", "y", "z", "yaw"))):
            raise ValueError("Invalid mast " + code)
    count = round(DAY / KEY)
    for line, (title, ships, calls) in zip(lines, LINES):
        keys, stops = line["keys"], line["stops"]
        if (title != line["title"] or tuple(line["ships"]) != ships or
                [row[0] for row in stops] != calls + calls[:1] or
                stops[0][1] != 0 or stops[-1][2] != DAY):
            raise ValueError("Wrong service or missing calls on " + title)
        if len(keys) != count + 1 or any(len(k) != 4 or not all(map(math.isfinite, k)) for k in keys):
            raise ValueError("Invalid route keys on " + title)
        if (math.dist(keys[0][:3], keys[-1][:3]) > 1 or
                abs(math.remainder(keys[0][3] - keys[-1][3], 360)) > 0.01):
            raise ValueError("Open daily cycle on " + title)
        end = -1
        for code, start, stop in stops:
            if not end < start < stop <= DAY or math.ceil(start / KEY) > math.floor(stop / KEY):
                raise ValueError("Overlapping or empty call at " + code)
            end = stop
            mast = masts[code]
            angle = math.radians(mast["yaw"])
            berth = (mast["x"] + BERTH_X * math.cos(angle), mast["y"] + BERTH_X * math.sin(angle),
                     mast["z"] + BERTH_Z)
            for k in keys[math.ceil(start / KEY):math.floor(stop / KEY) + 1]:
                if math.dist(k[:3], berth) > 1 or abs(math.remainder(k[3] - mast["yaw"] - 180, 360)) > 0.01:
                    raise ValueError("Wrong berth at " + code)
        if not any(a <= DAY / 2 <= b for _, a, b in stops):
            raise ValueError("Second ship starts away from a mast")
        for a, b in zip(keys, keys[1:]):
            if math.dist(a[:3], b[:3]) > TOP * 1.1 * KEY * SECONDS or abs(a[3]-b[3]) > TURN * 1.3 * KEY * SECONDS:
                raise ValueError("Discontinuous motion on " + title)
    tracks = [(line["keys"], shift) for line in lines for shift in (0, count // 2)]
    for i in range(count):
        positions = [ks[(i + shift) % count][:3] for ks, shift in tracks]
        if any(math.dist(p, q) < 25000 for j, p in enumerate(positions) for q in positions[:j]):
            raise ValueError("Ship separation failure at key %d" % i)


def load_service(path=OUT):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    validate_service(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="store_true", help="Write a new trial file only")
    parser.add_argument("--keep", action="store_true", help="Trial run using saved mast positions")
    args = parser.parse_args()
    if not (args.candidate or args.keep):
        load_service()
        print("PASS (7 masts, 2 lines, 4 ships). Terrain clearance requires the saved Landscape.")
        return 0
    candidate = os.path.splitext(OUT)[0] + ".candidate.json"
    if os.path.exists(candidate):
        raise FileExistsError(candidate)
    w = World()
    masts = load_service()["masts"] if args.keep else {}
    for row in MASTS if not masts else ():
        x, y, z, yaw, spread = find_site(w, row, [(m["x"], m["y"]) for m in masts.values()])
        masts[row[0]] = dict(title=row[1], look=row[2], x=x, y=y, z=z, yaw=float(yaw))
        print("%s: (%.0f, %.0f, %.0f) м, корма на %d, перепад %.0f см, до середины посёлка %.0f м" % (row[1], x / 100, y / 100, z / 100, yaw, spread, math.dist((x, y), w.plans[row[3]].origin) / 100))
    lines = []
    for title, ships, stops in LINES:
        print(title)
        keys, rows = plan_line(w, masts, stops)
        lines.append(dict(title=title, ships=ships, stops=rows, keys=[[round(v, 2) for v in k] for k in keys]))
        for code, a, b in rows:
            print("  %-18s %s - %s, у второго %s - %s" % (masts[code]["title"], hour(a), hour(b), hour(a + 720), hour(b + 720)))
    bad = check(w, masts, lines)
    if not bad:
        data = dict(masts=masts, lines=lines)
        validate_service(data)
        with open(candidate, "x", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        print(candidate)
    print("\n".join(bad[:40]) or "правило соблюдено")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
