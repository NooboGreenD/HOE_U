#!/usr/bin/env python3
"""Здания с интерьером по планам tools/building-plans/buildings.json (правило: docs/41 §5.5).

  python tools/world/buildings.py              расставить мебель и проверить здания W05
  python tools/world/buildings.py out.svg      вдобавок нарисовать планы с мебелью
  python tools/world/buildings.py --all        проверить все здания каталога

Комнаты, двери и метки берутся из каталога без изменений. Здесь к ним добавляются стены, окна, лестницы и мебель, затем
проверяется, что от входа можно дойти до каждой двери, комнаты и игрового предмета. Движка здесь нет.
Единицы: сантиметры, оси плана (x вправо, y вниз), начало в левом верхнем углу плана.
"""
import json
import math
import os
import random
import sys
from collections import deque

SPEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "building-plans", "buildings.json")
U = 400.0                                       # модуль каталога
OUT, IN = 36.0, 20.0                            # толщина наружных стен и перегородок
BODY = 42.0                                     # игрок 35 см в радиусе и запас
OPEN_AIR = ("outdoor", "water")

# Высота этажа: где возможен бой, не ниже 4 м (docs/19 §1.1).
HEIGHT = {"arch-tavern": 400, "arch-infirmary": 400, "arch-chapel": 500, "arch-forge": 440, "arch-warehouse": 460, "arch-shop": 320, "w-bor-izba": 310, "st-small": 400, "st-big": 400}
# Комнаты под открытым небом, хотя в каталоге они не «двор».
NO_WALLS = ("Смоляные печи-ямы",)
# Двери шире обычных: (здание, этаж) -> {номер двери: (ширина, высота)}.
WIDE = {("arch-tavern", "Этаж 1"): {3: (600, 300)}, ("arch-forge", "Этаж 1"): {0: (340, 320)},
        ("arch-warehouse", "Этаж 1"): {0: (360, 340), 1: (360, 340)}, ("arch-chapel", "Этаж 1"): {0: (200, 280), 1: (260, 320), 4: (300, 340)},
        ("st-small", "Этаж 1"): {0: (200, 280), 3: (220, 280)}, ("st-big", "Этаж 1"): {0: (240, 300), 5: (240, 300)}}
# Лестницы: этаж -> (x, y) нижней ступени, направление подъёма, ширина. Подъём 20 см, проступь 27 см.
STAIRS = {"arch-tavern": ((100, 2265), (0, -1), 150, 27.0), "arch-shop": ((1105, 1470), (0, -1), 130, 22.0), "st-big": ((1250, 912), (-1, 0), 130, 27.0)}     # низ марша, куда идёт вверх, ширина, ступень
# Поправка каталога: лестница таверны выходит в комнату хозяина, и к остальным комнатам шли бы через неё.
PATCH = {("arch-tavern", "Этаж 2"): dict(
    rooms=[[0, 3.5, 3, 2.5, "Хозяин", "live"]], into=[[0, 3.5, 1, 2.5, "Лестница", "service"], [1, 3.5, 2, 2.5, "Хозяин", "live"]],
    doors=[[1.5, 3.5, "h"]], doors_into=[[0.5, 3.5, "h"], [2, 3.5, "h"]])}

# Мебель: ширина вдоль стены, глубина, высота, способ. wall: спиной к стене, free: посреди комнаты.
ITEMS = {
    "table": (210, 190, 80, "free"), "roundtable": (190, 190, 80, "free"), "bar": (220, 70, 100, "free"), "shelf": (160, 42, 200, "wall"),
    "bed": (110, 215, 95, "wall"), "wardbed": (100, 210, 95, "wall"), "bunk": (100, 210, 190, "wall"), "chest": (110, 65, 70, "wall"),
    "barrels": (170, 85, 150, "wall"), "crates": (170, 120, 170, "wall"), "stack": (200, 200, 190, "free"), "sacks": (150, 80, 70, "wall"),
    "rstove": (210, 230, 190, "wall"), "fireplace": (280, 110, 400, "wall"), "range": (180, 90, 100, "wall"), "worktable": (180, 75, 90, "wall"),
    "bench": (170, 45, 50, "wall"), "desk": (170, 140, 90, "wall"), "washstand": (70, 50, 110, "wall"), "coats": (140, 35, 190, "wall"),
    "cupboard": (130, 55, 205, "wall"), "loom": (160, 110, 170, "wall"), "hearth": (320, 230, 440, "wall"), "anvil": (90, 90, 95, "free"),
    "engine": (190, 120, 190, "free"), "tools": (220, 35, 200, "wall"), "coalbin": (200, 120, 90, "wall"), "jars": (170, 45, 205, "wall"),
    "boiler": (170, 160, 260, "wall"), "scales": (170, 130, 190, "free"), "winch": (180, 110, 130, "free"), "rope": (130, 80, 60, "wall"),
    "weapons": (200, 45, 190, "wall"), "altar": (200, 90, 110, "wall"), "bell": (230, 230, 330, "free"), "woodstack": (250, 110, 170, "wall"),
    "pit": (260, 260, 60, "free"), "vein": (110, 60, 170, "wall"), "corner": (90, 45, 200, "wall"), "cloth": (110, 12, 230, "wall"),
    "post": (40, 40, 400, "free"), "rug": (320, 210, 2, "free"),
    "ticket": (220, 90, 225, "wall"), "telegraph": (170, 110, 170, "wall"), "timetable": (230, 14, 230, "wall"), "maptable": (260, 160, 95, "free"),
    "buffet": (240, 75, 160, "wall"), "cages": (190, 65, 200, "wall"), "luggage": (190, 90, 120, "wall"),
    # Игровые предметы: акторы ставит сборка карты.
    "@Tavern": (190, 100, 170, "free"), "@Store": (190, 150, 250, "free"), "@Infirmary": (180, 100, 190, "free"),
    "@Workbench": (170, 110, 200, "wall"), "@Contracts": (150, 90, 190, "wall"), "@Shrine": (190, 190, 260, "free"),
}
# Вещи на заданных местах: (этаж, вещь, x, y, куда смотрит). Стойка таверны стоит в широком проёме зала.
FIXED = {"arch-tavern": [(0, "bar", 2005, 325, 180), (0, "@Tavern", 2005, 540, 180)]}
FIRES = {"rstove": (80, 80, -50), "fireplace": (150, 80, 0), "range": (60, 60, -10), "hearth": (170, 150, -20), "boiler": (60, 60, -20)}   # труба: размеры и сдвиг назад

# Обстановка по названию комнаты. «вещь/метка»: поставить как можно ближе к этой метке плана, с «?» только если метка есть. Число: сколько штук.
FURNISH = {
    "Общий зал": ["fireplace/fire", "post*4", "table*11", "shelf*3", "barrels*2", "bench*4", "cloth*4"],
    "Стойка": ["barrels", "shelf*2"],
    "Кабинет": ["roundtable/table", "roundtable", "shelf*3", "cupboard", "bench*2", "cloth*3"],
    "Кухня": ["range/fire", "worktable*4", "table", "shelf*2", "barrels*2", "sacks*2", "cupboard"],
    "Кладовая": ["crates*2", "sacks*2", "shelf*2", "barrels"], "Погреб": ["barrels*5", "crates*3", "sacks*3", "shelf"],
    "Сени": ["coats", "bench"], "Клеть": ["chest/chest", "sacks", "shelf", "barrels"],
    "Комната игрока": ["bed/spawn", "chest/chest", "desk", "cupboard*2", "washstand", "roundtable", "shelf*2", "cloth*3", "coats"],
    "Комната": ["bed/bed", "bed", "chest", "washstand", "cupboard", "coats", "bench", "cloth"], "Хозяин": ["bed", "desk", "cupboard*2", "chest", "shelf*2", "cloth*2"],
    "Бельевая": ["shelf*3", "cupboard", "washstand"],
    "Приёмная": ["desk/npc", "bench*5", "coats", "cupboard", "shelf", "cloth*2"], "Операционная": ["@Infirmary/table", "jars*3", "washstand*2", "worktable*3", "cupboard*2", "wardbed"],
    "Протезная": ["tools/wheel", "worktable*3", "shelf*3", "chest", "table"], "Палата": ["wardbed*11", "washstand*3", "cupboard*2", "table"],
    "Склад жил": ["vein/vein", "jars*6", "chest", "worktable"], "Котельная": ["boiler/fire", "sacks*2", "shelf", "washstand*2", "coalbin"],
    "Неф": ["bell/altar", "vein/vein", "cloth*8"], "Апсида": ["@Shrine/altar"], "Ризница": ["chest", "coats*2", "cupboard"], "Притвор": ["bench*2"],
    "Лицензионная": ["desk/npc", "shelf*2", "cupboard"],
    "Лавка": ["@Store/table", "shelf*6", "barrels*2", "crates*2", "sacks", "cupboard", "stack"], "Горница": ["rstove/fire?", "bed/bed", "loom", "table", "corner", "chest", "bench"],
    "Спальня": ["bed/bed", "chest", "cupboard", "washstand"], "Лестница": [],
    "Горновой": ["hearth/fire", "engine/wheel", "anvil*2", "tools*3", "worktable*3", "coalbin", "barrels*2", "crates*2", "vein/vein", "post*2"],
    "Уголь": ["coalbin*3", "crates", "chest/chest"], "Верстак игрока": ["@Workbench/table", "tools", "shelf*2", "chest"],
    "Зал хранения": ["post*4", "crates*9", "stack*10", "barrels*5", "sacks*4", "chest/chest", "vein/vein"],
    "Контора контрактов": ["@Contracts/npc", "desk", "shelf*2", "cupboard"], "Весовая": ["scales/wheel", "sacks*2", "crates", "shelf"],
    "Изба с печью": ["rstove/fire", "table", "shelf*2", "bench*2", "cupboard", "worktable", "barrels", "corner"],
    "Бондарная": ["worktable/table", "tools", "barrels*2", "woodstack"], "Склад бочек": ["chest/chest", "barrels*5"],
    "Сушильный навес": ["woodstack*4"], "Смоляные печи-ямы": ["pit/fire", "pit/fire2", "vein/vein"],
    "Контора сплава": ["desk/table", "desk", "shelf*2", "bench*2", "cupboard", "chest", "coats", "cloth"], "Склад багров": ["tools", "rope*2", "chest/chest"],
    "Причал": ["winch/wheel"], "Караульная": ["desk/npc", "bench*2", "coats"], "Оружейная": ["weapons*3", "chest/chest"],
    "Общая спальня": ["bunk*12", "chest*3", "coats", "bench*2"], "Трапезная": ["table*2", "bench*3", "shelf", "corner"],
    # Вокзалы (docs/23)
    "Зал ожидания": ["rstove", "timetable", "ticket", "bench*6", "coats", "luggage*2", "cloth*2"], "Билетная касса": ["@Contracts", "desk", "shelf", "cupboard"],
    "Телеграфная": ["telegraph*2", "shelf", "bench", "cupboard"], "Буфет": ["buffet*2", "roundtable*2", "table", "shelf*2", "barrels", "bench*2", "cloth"],
    "Багажная": ["luggage*3", "crates*2", "sacks*2", "scales", "shelf", "chest"], "Картографическая": ["maptable", "shelf*3", "timetable", "desk", "cages"],
    "Начальник станции": ["bed", "desk", "cupboard", "washstand", "coats", "shelf", "chest"], "Дежурка": ["bunk*4", "table", "chest*2", "coats", "washstand", "weapons"],
    "Галерея": ["bench*2", "cupboard", "cloth"],
    "Кубрик": ["bunk*8", "chest*2", "bench*2"], "Камера": ["bunk", "bench", "vein/vein"],
}
# Запас для остальных зданий каталога: по роли комнаты.
BY_TYPE = {"hub": ["desk/npc", "shelf*2", "bench*2", "cupboard"], "live": ["bed/bed", "chest", "cupboard", "bench"], "work": ["worktable/table", "tools", "shelf"],
           "store": ["crates*3", "barrels*2", "sacks*2", "shelf", "chest/chest"], "service": ["shelf", "bench"], "sacred": ["bench*2"],
           "defense": ["weapons", "bench*2"], "hidden": ["worktable/table", "crates", "jars"], "vein": ["vein/vein", "jars"], "outdoor": [], "water": []}


class Room:
    def __init__(self, r):
        self.x0, self.y0, self.x1, self.y1 = r[0] * U, r[1] * U, (r[0] + r[2]) * U, (r[1] + r[3]) * U
        self.name, self.type = r[4], r[5]
        self.open = r[5] in OPEN_AIR or r[4] in NO_WALLS

    def has(self, x, y, grow=0.0):
        return self.x0 - grow < x < self.x1 + grow and self.y0 - grow < y < self.y1 + grow


class Wall:
    """Отрезок стены: axis 'h' вдоль x, 'v' вдоль y. side: куда смотрит улица (+1, -1) или 0 у перегородки."""

    def __init__(self, axis, at, a, b, side, rooms):
        self.axis, self.at, self.a, self.b, self.side, self.rooms = axis, at, a, b, side, rooms
        self.holes = []                         # (вид, середина, ширина, низ, верх)

    def point(self, t, off=0.0):
        return (t, self.at + off) if self.axis == "h" else (self.at + off, t)


class Floor:
    pass


class Building:
    def __init__(self, spec, seed=7):
        self.id, self.title, self.rng = spec["id"], spec["title"], random.Random(seed)
        self.look = spec.get("look", spec["id"])   # кожа: один план может стоять в разных провинциях в разных материалах
        self.floors, self.items, self.lights, self.trouble = [], [], [], []
        self.entry = None
        z, chimneys = 0.0, []
        # Подвалы в каталоге отдельные уровни (доступ И), здесь их нет.
        upper = [f for f in spec["floors"] if not any(k in f["name"].lower() for k in ("подвал", "подуров", "подзем", "шахт"))] or spec["floors"]
        self.w, self.h = upper[0]["w"] * U, upper[0]["h"] * U
        for n, f in enumerate(upper):
            fl = self.floor(f, n, z)
            z += fl.height
            fl.blocks = list(chimneys)          # трубы нижних печей проходят сквозь этаж
            self.stair_blocks(fl, n, len(upper))
            self.furnish(fl, n)
            chimneys += [self.flue(i) for i in self.items if i[4] == n and i[0] in FIRES]
            self.floors.append(fl)
            self.trouble += ["%s, %s: %s" % (self.id, f["name"], t) for t in self.walk(fl, n)]

    # --- стены --------------------------------------------------------------
    def floor(self, f, n, z):
        rooms, doors = [list(r) for r in f["rooms"]], [list(d) for d in f["doors"]]
        fix = PATCH.get((self.id, f["name"]))
        if fix:
            rooms = [r for r in rooms if r[:6] not in fix["rooms"]] + fix["into"]
            doors = [d for d in doors if d not in fix["doors"]] + fix["doors_into"]
        fl = Floor()
        fl.name, fl.z, fl.height = f["name"], z, float(HEIGHT.get(self.id, 340))
        fl.w, fl.h = f["w"] * U, f["h"] * U
        fl.rooms, fl.marks = [Room(r) for r in rooms], [(m[0] * U, m[1] * U, m[2]) for m in f["marks"]]
        fl.walls = self.walls(fl)
        wide, fl.doors = WIDE.get((self.id, f["name"]), {}), []
        for k, d in enumerate(doors):
            x, y, axis, entry = d[0] * U, d[1] * U, d[2], len(d) > 3
            size = wide.get(k) or ((140, 240) if entry else (120, 230))
            t, at = (x, y) if axis == "h" else (y, x)
            run = [w for w in fl.walls if w.axis == axis and abs(w.at - at) < 1 and w.a < t < w.b]
            if run:
                w = run[0]
                t = min(max(t, w.a + size[0] / 2 + 25), w.b - size[0] / 2 - 25)
                w.holes.append(("entry" if entry and n == 0 else "door", t, size[0], 0.0, min(size[1], fl.height - 45.0)))
                x, y = w.point(t)
            fl.doors.append((x, y, axis, size[0]))
            if entry and n == 0 and self.entry is None:
                self.entry = (x, y, axis, bool(run))
        for w in fl.walls:
            if w.side:
                self.windows(w, fl)
        return fl

    def walls(self, fl):
        inside = [r for r in fl.rooms if not r.open]

        def room(x, y):
            return next((r for r in inside if r.has(x, y)), None)
        out = []
        for axis in "hv":
            lines = sorted({v for r in inside for v in ((r.y0, r.y1) if axis == "h" else (r.x0, r.x1))})
            cuts = sorted({v for r in inside for v in ((r.x0, r.x1) if axis == "h" else (r.y0, r.y1))})
            for at in lines:
                last = None
                for a, b in zip(cuts, cuts[1:]):
                    mid = (a + b) / 2
                    p, q = (room(mid, at - 5), room(mid, at + 5)) if axis == "h" else (room(at - 5, mid), room(at + 5, mid))
                    if p is q:
                        last = None
                        continue
                    if last and last.rooms == (p, q):
                        last.b = b
                        continue
                    last = Wall(axis, at, a, b, 0 if p and q else (1 if p else -1), (p, q))
                    out.append(last)
        return out

    def windows(self, w, fl):
        room = w.rooms[0] or w.rooms[1]
        step = 520.0 if room.type in ("store", "hidden", "vein", "defense") else 260.0
        n = int((w.b - w.a - 120) // step) or (1 if w.b - w.a > 190 else 0)
        for k in range(n):
            t = w.a + (w.b - w.a) * (k + 0.5) / n
            if all(abs(t - h[1]) > h[2] / 2 + 75 for h in w.holes):
                w.holes.append(("window", t, 84.0, 95.0, 205.0))

    # --- лестницы и трубы ------------------------------------------------------
    def stair_blocks(self, fl, n, count):
        fl.stair = fl.hole = None
        s = STAIRS.get(self.id)
        if not s or count < 2:
            return
        (x, y), (dx, dy), width, tread = s
        steps = round(self.floors_height(n) / 20.0)
        run = steps * tread

        def rect(r0, r1):
            xs = sorted((x + dx * r0 - abs(dy) * width / 2, x + dx * r1 + abs(dy) * width / 2))
            ys = sorted((y + dy * r0 - abs(dx) * width / 2, y + dy * r1 + abs(dx) * width / 2))
            return xs[0], ys[0], xs[1], ys[1]
        if n == 0:
            fl.stair = ((x, y), (dx, dy), width, steps, tread)
            fl.blocks.append(rect(0, run))
            fl.keep = [rect(-90, 0)]
        else:
            fl.hole = rect(0, run)
            fl.blocks.append(fl.hole)
            fl.keep = [rect(run, run + 110)]
            fl.start = (x + dx * (run + 50), y + dy * (run + 50))

    def floors_height(self, n):
        return float(HEIGHT.get(self.id, 340))

    def flue(self, item):
        kind, x, y, yaw, _ = item
        w, d, back = FIRES[kind]
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        x, y = x + back * c, y + back * s           # yaw: куда смотрит лицо вещи
        hx, hy = (d / 2, w / 2) if abs(c) > 0.5 else (w / 2, d / 2)
        return x - hx, y - hy, x + hx, y + hy

    # --- мебель ---------------------------------------------------------------
    def furnish(self, fl, n):
        fl.keep = getattr(fl, "keep", [])
        for x, y, axis, width in fl.doors:
            a, b = width / 2 + 12, 125.0
            fl.keep.append((x - a, y - b, x + a, y + b) if axis == "h" else (x - b, y - a, x + b, y + a))
        for k, kind, x, y, yaw in FIXED.get(self.id, ()):
            if k == n:
                self.items.append((kind, x, y, yaw, n))
                fl.blocks.append(self.rect(kind, x, y, yaw))
        for r in fl.rooms:
            wish = next((v for k, v in FURNISH.items() if r.name.startswith(k)), BY_TYPE[r.type])
            for entry in wish:
                entry, _, many = entry.partition("*")
                kind, _, mark = entry.partition("/")
                if mark.endswith("?"):
                    mark = mark[:-1]
                    if not self.mark(fl, r, mark):
                        continue
                for _ in range(int(many or 1)):
                    spot = self.spot(fl, r, kind, self.mark(fl, r, mark))
                    if spot:
                        self.items.append((kind,) + spot + (n,))
                        fl.blocks.append(self.rect(kind, *spot))
                    elif kind[0] == "@" or mark:
                        self.trouble.append("%s, %s: не поместилось «%s» в «%s»" % (self.id, fl.name, kind, r.name))
            if r.name.startswith("Неф"):
                self.pews(fl, r, n)
            if not r.open:
                lx, ly = r.x1 - r.x0, r.y1 - r.y0
                if r.type in ("live", "hub") and min(lx, ly) > 500 and not r.name.startswith("Операционная"):      # ковёр лежит под мебелью и никому не мешает
                    self.items.append(("rug", (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2, 90 if lx >= ly else 0, n))
                k = max(1, round(max(lx, ly) / 650.0))
                for i in range(k):
                    f = (i + 0.5) / k
                    self.lights.append((r.x0 + lx * (f if lx >= ly else 0.5), r.y0 + ly * (0.5 if lx >= ly else f), fl.z + fl.height - 95,
                                        min(900.0, 260 + 0.55 * max(min(lx, ly), max(lx, ly) / k)), r.type))

    @staticmethod
    def mark(fl, r, name):
        second, name = name.endswith("2"), name.rstrip("2")
        found = [(x, y) for x, y, m in fl.marks if m == name and r.has(x, y, 1)]
        return found[min(int(second), len(found) - 1)] if found else None

    @staticmethod
    def rect(kind, x, y, yaw):
        w, d = ITEMS[kind][:2]
        hx, hy = (d / 2, w / 2) if abs(math.cos(math.radians(yaw))) > 0.5 else (w / 2, d / 2)
        return x - hx, y - hy, x + hx, y + hy

    def spot(self, fl, r, kind, goal):
        w, d, tall, mode = ITEMS[kind]
        gap = 4.0 + (IN / 2 if r.open else OUT / 2)
        options = []
        if mode == "wall":
            for side, yaw in (("y0", 90), ("y1", -90), ("x0", 0), ("x1", 180)):
                across = side[0] == "y"
                lo, hi = (r.x0, r.x1) if across else (r.y0, r.y1)
                sign = 1 if side[1] == "0" else -1
                depth = getattr(r, side) + sign * (gap + d / 2)
                t = lo + gap + w / 2
                while t <= hi - gap - w / 2 + 0.1:
                    options.append((t, depth, yaw) if across else (depth, t, yaw))
                    t += 20.0
        else:
            x = r.x0 + gap + w / 2
            step = 25.0
            door = next((d for d in fl.doors if r.has(d[0], d[1], 5)), None)
            while x <= r.x1 - gap - w / 2:
                y = r.y0 + gap + d / 2
                while y <= r.y1 - gap - d / 2:
                    options.append((x, y, -90 if kind[0] == "@" and door and door[1] < y else 90))      # прилавок смотрит на вход
                    y += step
                x += step
        best = None
        aisle = 2 * BODY + 6                        # проход между свободно стоящими вещами
        for x, y, yaw in options:
            q = self.rect(kind, x, y, yaw)
            if any(hit(q, k) for k in fl.keep):
                continue
            if any(hit(q, b, aisle if mode == "free" else 6.0) for b in fl.blocks):
                continue
            if mode == "free" and kind[0] != "@" and (min(q[0] - r.x0, r.x1 - q[2]) < aisle + 15 or min(q[1] - r.y0, r.y1 - q[3]) < aisle + 15):
                continue
            if mode == "wall":
                c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                front = (x + c * (d / 2 + 45), y + s * (d / 2 + 45))
                if any(b[0] - 20 < front[0] < b[2] + 20 and b[1] - 20 < front[1] < b[3] + 20 for b in fl.blocks):
                    continue
                if tall > 110 and self.covers_window(fl, q, yaw):
                    continue
            if goal:
                score = math.dist((x, y), goal)
            elif mode == "free":
                # Подальше от остальных вещей, чтобы столы заняли весь зал.
                near = min([math.dist((x, y), ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)) for b in fl.blocks] or [400])
                score = self.rng.random() * 60 - min(near, 420) - 0.1 * min(x - r.x0, r.x1 - x, y - r.y0, r.y1 - y)
            else:
                edge = min(x - r.x0, r.x1 - x) + min(y - r.y0, r.y1 - y)
                score = edge + self.rng.random() * 240
            if best is None or score < best[0]:
                best = (score, (x, y, yaw))
        return best and best[1]

    @staticmethod
    def covers_window(fl, q, yaw):
        for w in fl.walls:
            if w.side and (w.axis == "h") == (abs(yaw) == 90):
                lo, hi = (q[0], q[2]) if w.axis == "h" else (q[1], q[3])
                near = min(abs(q[1] - w.at), abs(q[3] - w.at)) if w.axis == "h" else min(abs(q[0] - w.at), abs(q[2] - w.at))
                if near < 60 and any(h[0] == "window" and lo < h[1] + 30 and hi > h[1] - 30 for h in w.holes):
                    return True
        return False

    def pews(self, fl, r, n):
        """Скамьи кольцом вокруг колокола, проходы крестом."""
        cx, cy = next((i[1], i[2]) for i in self.items if i[0] == "bell" and i[4] == n)
        for radius in (330.0, 450.0, 570.0):
            count = int(2 * math.pi * radius / 190)
            for k in range(count):
                a = 2 * math.pi * (k + 0.5) / count
                x, y = cx + radius * math.cos(a), cy + radius * math.sin(a)
                if min(abs(x - cx), abs(y - cy)) < 165 or not (r.x0 + 130 < x < r.x1 - 130 and r.y0 + 130 < y < r.y1 - 130):
                    continue
                q = (x - 75, y - 75, x + 75, y + 75)
                if any(hit(q, b) for b in fl.keep):
                    continue
                self.items.append(("pew", x, y, math.degrees(a) + 180, n))
                fl.blocks.append((x - 55, y - 55, x + 55, y + 55))

    # --- проверка проходов -------------------------------------------------------
    def walk(self, fl, n):
        """Обход этажа клетками 20 см: игрок должен дойти от входа до всех дверей, комнат и игровых предметов."""
        c, nx, ny = 20.0, int(fl.w / 20.0) + 20, int(fl.h / 20.0) + 20       # поле 2 м вокруг дома

        def cell(x, y):
            return int((x + 200) // c), int((y + 200) // c)
        busy = [bytearray(ny) for _ in range(nx)]

        def block(q, grow):
            for i in range(max(0, int((q[0] - grow + 200) // c + 1)), min(nx, int((q[2] + grow + 200) // c + 1))):
                for j in range(max(0, int((q[1] - grow + 200) // c + 1)), min(ny, int((q[3] + grow + 200) // c + 1))):
                    busy[i][j] = 1
        for w in fl.walls:
            t, half = w.a, (OUT if w.side else IN) / 2
            for kind, mid, width, _, _ in sorted(w.holes, key=lambda h: h[1]) + [("end", w.b + 5000, 10000, 0, 0)]:
                if kind == "window":
                    continue
                q = w.point(t, -half) + w.point(min(w.b, mid - width / 2), half)
                block((min(q[0], q[2]), min(q[1], q[3]), max(q[0], q[2]), max(q[1], q[3])), BODY)
                t = mid + width / 2
        for b in fl.blocks:
            block(b, BODY - 4)
        if n == 0:
            start = self.entry[:2] if self.entry else (fl.w / 2, -100)
        elif getattr(fl, "start", None):
            start = fl.start
        else:
            return []                           # этаж без лестницы: сюда не попасть, проверять нечего
        seen, todo = {cell(*start)}, deque([cell(*start)])
        while todo:
            i, j = todo.popleft()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < nx and 0 <= b < ny and not busy[a][b] and (a, b) not in seen:
                    seen.add((a, b))
                    todo.append((a, b))

        def reached(x, y, r):
            i, j = cell(x, y)
            k = int(r // c)
            return any((i + a, j + b) in seen for a in range(-k, k + 1) for b in range(-k, k + 1))
        bad = ["не дойти до двери (%.1f, %.1f)" % (x / U, y / U) for x, y, _, w in fl.doors if not reached(x, y, w / 2 - 20)]
        if fl.stair:
            (x, y), (dx, dy) = fl.stair[:2]
            if not reached(x - dx * 50, y - dy * 50, 20):
                bad.append("не подойти к нижней ступени")
        for r in fl.rooms:
            if not r.open:
                total = [(i, j) for i in range(*[cell(v, 0)[0] for v in (r.x0, r.x1)]) for j in range(*[cell(0, v)[1] for v in (r.y0, r.y1)]) if not busy[i][j]]
                got = sum(q in seen for q in total)
                if not total or got < 0.8 * len(total):
                    bad.append("в «%s» доступно %d%% пола" % (r.name, 100 * got / max(1, len(total))))
        for kind, x, y, yaw, k in self.items:
            if k == n and kind[0] == "@":
                a = math.radians(yaw)
                d = ITEMS[kind][1] / 2 + BODY + 25
                if not reached(x + d * math.cos(a), y + d * math.sin(a), 40):
                    bad.append("не подойти к «%s»" % kind[1:])
        return bad

    def turn(self):
        """Поворот, после которого вход смотрит на +X, как у остальных домов."""
        if not self.entry:
            return 0
        x, y, axis, _ = self.entry
        if axis == "h":
            return 90 if y < self.h / 2 else -90
        return 180 if x < self.w / 2 else 0

    def local(self, x, y):
        """Точка плана в осях модели."""
        a = math.radians(self.turn())
        c, s, x, y = round(math.cos(a)), round(math.sin(a)), x - self.w / 2, y - self.h / 2
        return x * c - y * s, x * s + y * c

    def half_size(self):
        """Полуразмеры в метрах: вдоль оси входа и поперёк."""
        return (self.h / 200, self.w / 200) if abs(self.turn()) == 90 else (self.w / 200, self.h / 200)


def hit(p, q, gap=0.0):
    return p[0] < q[2] + gap and q[0] < p[2] + gap and p[1] < q[3] + gap and q[1] < p[3] + gap


# Вокзалы: сокращённый arch-station без перрона, он уже стоит отдельно. Глубина 10 м: столько места между перроном и посёлком.
SMALL = dict(title="Вокзал полустанка", floors=[dict(name="Этаж 1", w=6, h=2.5, marks=[], rooms=[
    [0, 0, 3, 2.5, "Зал ожидания", "hub"], [3, 0, 1.5, 1.25, "Билетная касса", "hub"], [3, 1.25, 1.5, 1.25, "Телеграфная", "hub"], [4.5, 0, 1.5, 2.5, "Багажная", "store"]],
    doors=[[1.5, 0, "h", "in"], [3, 0.6, "v"], [3, 1.9, "v"], [5.25, 0, "h"], [0.7, 2.5, "h"]])])
BIG = dict(title="Узловой вокзал", floors=[dict(name="Этаж 1", w=9, h=2.5, marks=[], rooms=[
    [0, 0, 3.5, 2.5, "Зал ожидания", "hub"], [3.5, 0, 1.5, 1.25, "Билетная касса", "hub"], [3.5, 1.25, 1.5, 1.25, "Телеграфная", "hub"],
    [5, 0, 2, 2.5, "Буфет", "hub"], [7, 0, 2, 2.5, "Багажная", "store"]],
    doors=[[1.75, 0, "h", "in"], [3.5, 0.6, "v"], [5, 1.9, "v"], [3.5, 1.75, "v"], [0.7, 2.5, "h"], [8, 0, "h"], [6, 0, "h"]]),
    dict(name="Этаж 2", w=9, h=2.5, marks=[], rooms=[
    [0, 1.25, 6, 1.25, "Галерея", "service"], [0, 0, 3.5, 1.25, "Картографическая", "hub"], [3.5, 0, 2.5, 1.25, "Начальник станции", "live"], [6, 0, 3, 2.5, "Дежурка", "live"]],
    doors=[[0.7, 1.25, "h"], [4.75, 1.25, "h"], [6, 1.8, "v"]])])
VOKZAL = {"VokzalHome": ("st-big", "home"), "VokzalWest": ("st-small", "west"), "VokzalNorthEast": ("st-small", "north_east"), "VokzalSouth": ("st-small", "south"),
          "VokzalBorder": ("st-big", "border"), "VokzalBorderSmall": ("st-small", "border_small"), "VokzalFord": ("st-small", "ford"), "VokzalHarbour": ("st-big", "harbour"),
          "VokzalMeadow": ("st-big", "meadow"), "VokzalCastle": ("st-small", "castle"), "VokzalPosad": ("st-big", "posad"),
          "VokzalPomor": ("st-big", "pomor"), "VokzalPomorSmall": ("st-small", "pomor_small")}


def catalog():
    with open(SPEC, encoding="utf-8") as f:
        book = {b["id"]: b for b in json.load(f)["buildings"]}
    book.update({k: dict(SMALL if plan == "st-small" else BIG, id=plan, look="st-" + look) for k, (plan, look) in VOKZAL.items()})
    book["e-pomor-home"] = dict(book["w-bor-izba"], look="e-pomor-home")           # план избы в кирпиче Поморья
    return book


W05 = {"Izba": "w-bor-izba", "Tavern": "arch-tavern", "Store": "arch-shop", "Infirmary": "arch-infirmary", "Chapel": "arch-chapel", "Forge": "arch-forge",
       "Warehouse": "arch-warehouse", "Hostel": "w-kapishche-hostel", "TarHouse": "w-bor-tar", "RaftOffice": "w-bor-raft-office"}
W05["BrickHome"] = "e-pomor-home"
W05.update({k: k for k in VOKZAL})


def load(table=None):
    book = catalog()
    return {k: Building(book[v]) for k, v in (table or W05).items()}


def draw_svg(buildings, path):
    out, y0, k = [], 40, 0.25
    for b in buildings:
        x0 = 20
        for n, fl in enumerate(b.floors):
            out.append('<g transform="translate(%g,%g) scale(%g)"><text x="0" y="-30" font-size="70">%s, %s</text>' % (x0, y0, k, b.title, fl.name))
            for r in fl.rooms:
                out.append('<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/><text x="%g" y="%g" font-size="36" fill="#999">%s</text>' % (
                    r.x0, r.y0, r.x1 - r.x0, r.y1 - r.y0, "#f4f4e4" if r.open else "#fff8e8", r.x0 + 30, r.y0 + 60, r.name))
            for w in fl.walls:
                t = OUT if w.side else IN
                p, q = w.point(w.a), w.point(w.b)
                out.append('<path d="M%g %gL%g %g" stroke="#333" stroke-width="%g"/>' % (*p, *q, t))
                for kind, mid, width, _, _ in w.holes:
                    p, q = w.point(mid - width / 2), w.point(mid + width / 2)
                    out.append('<path d="M%g %gL%g %g" stroke="%s" stroke-width="%g"/>' % (*p, *q, {"window": "#6cf", "entry": "#f33"}.get(kind, "#fff"), t))
            if fl.stair or fl.hole:
                q = fl.hole or b.floors[1].hole
                out.append('<rect x="%g" y="%g" width="%g" height="%g" fill="#ccc"/>' % (q[0], q[1], q[2] - q[0], q[3] - q[1]))
            for kind, x, y, yaw, m in b.items:
                if m == n:
                    w, d = ITEMS.get(kind, (150, 50))[:2]
                    out.append('<g transform="translate(%g,%g) rotate(%g)"><rect x="%g" y="%g" width="%g" height="%g" fill="%s" stroke="#420"/></g>'
                               '<text x="%g" y="%g" font-size="32" text-anchor="middle">%s</text>' % (
                                   x, y, yaw, -d / 2, -w / 2, d, w, "#f9a" if kind[0] == "@" else "#dba", x, y + 10, kind))
            out.append("</g>")
            x0 += fl.w * k + 50
        y0 += b.h * k + 70
    with open(path, "w", encoding="utf-8") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="%d" font-family="sans-serif"><rect width="100%%" height="100%%" fill="#fff"/>%s</svg>' % (y0, "".join(out)))


if __name__ == "__main__":
    table = {k: k for k in catalog()} if "--all" in sys.argv else W05
    done = load(table)
    bad = [t for b in done.values() for t in b.trouble]
    for key, b in done.items():
        print("%-12s %-20s %2.0f x %2.0f м, этажей %d, комнат %d, вещей %d" % (
            key, b.id, b.w / 100, b.h / 100, len(b.floors), sum(len(f.rooms) for f in b.floors), len(b.items)))
    if sys.argv[-1].endswith(".svg"):
        draw_svg(done.values(), sys.argv[-1])
    print("\n".join(bad) or "все проходы свободны")
    sys.exit(bool(bad))
