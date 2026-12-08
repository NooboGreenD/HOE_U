#!/usr/bin/env python3
"""Промыслы и придорожные места запада (правило: docs/41 §6.10). Без движка.

Промысел: площадка у дороги, на ней 3-6 точек добычи одного сырья (AHoeHarvestPoint) и инвентарь артели.
Сырьё каждой провинции взято из docs/06 §3. Место ищется само: нужный биом, рядом дорога или вода, ровно, далеко от домов, рельсов и других промыслов.
Придорожное место: привал, разбитый обоз, огни, дозор, развалины, колодец. Его на карте нет, его находят в пути.
"""
import math
import random

import settlements as st
import west
import west_terrain as wt

# провинция: [(сырьё, название места, сколько, условие)]
CRAFTS = {
    "W05": [("LarchResin", "Подсочная делянка", 3, "road"), ("LarchLog", "Лесосека", 2, "road"), ("LiveOre", "Выход живой руды", 3, "road"), ("Fish", "Рыбный стан", 1, "river")],
    "W06": [("SeaSalt", "Соляные чеки", 2, "sea"), ("HeatherHoney", "Вересковая пасека", 3, "heath"), ("YardOak", "Корабельная роща", 2, "road"), ("SporeCore", "Споровая низина", 2, "spore"), ("Fish", "Рыбный стан", 1, "sea")],
    "W04": [("Wool", "Стригальня", 3, "road"), ("MeadowHay", "Сенокос", 1, "road"), ("Fish", "Рыбный стан", 2, "sea")],
    "W03": [("MeadowHay", "Сенокос", 3, "road"), ("Fish", "Озёрный стан", 3, "lake"), ("Wool", "Стригальня", 1, "road")],
    "W02": [("PitCoal", "Угольный разрез", 3, "road"), ("AditOre", "Рудный забой", 3, "road"), ("LarchLog", "Горная лесосека", 1, "road")],
    "W01": [("DeadOre", "Пласт мёртвой руды", 4, "dune"), ("LarchLog", "Таёжная лесосека", 3, "road"), ("LarchResin", "Таёжная подсочка", 1, "road"), ("Fish", "Фьордовый стан", 1, "sea")],
}
WAYSIDE = ("camp", "wreck", "fires", "guard", "ruin", "well")
WAYSIDES = {"W05": 6, "W06": 6, "W04": 5, "W03": 6, "W02": 6, "W01": 8}
RAWS = sorted({c[0] for rows in CRAFTS.values() for c in rows})
# Полуразмеры точек добычи, м
st.SIZE.update({"Raw" + k: (1.0, 1.0) for k in RAWS})
st.SIZE.update(RawSeaSalt=(2.4, 2.4), RawLarchLog=(2.6, 1.2), RawYardOak=(2.6, 1.4), RawWool=(1.5, 0.8), RawFish=(2.2, 1.0), RawPitCoal=(1.8, 1.5), RawAditOre=(1.6, 1.5),
               RawDeadOre=(1.7, 1.6), RawLiveOre=(1.6, 1.6), RawMeadowHay=(1.5, 1.5), BrassNode=(0.6, 0.6), CraftPost=(0.6, 0.6))
st.TALL += ("CraftPost",)
PAD = 20.0


def ring(p, kind, n, r, turn=0.0, face=180.0):
    for k in range(n):
        a = turn + 360.0 * k / n
        p.add(kind, r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), a + face)


def craft(p, raw):
    """Вход на площадку со стороны +u: там столб со знаком и телега."""
    p.raw = raw
    p.pad([(0, 0)], PAD, 18.0)
    p.street([(PAD + 4.0, 0), (6.0, 0)], 1.8)
    p.add("CraftPost", 17.0, 4.0, 0)
    point = "Raw" + raw
    if raw == "LarchResin":
        ring(p, point, 6, 12.5, 40.0)
        for k in range(6):
            p.add("TarBarrel", -1.5 + 0.9 * (k % 3), 1.0 + 0.9 * (k // 3), 31 * k)
        p.add("Rack", -2.0, -4.0, 10)
        p.add("Cart", 5.5, -7.0, 25)
    elif raw in ("LarchLog", "YardOak"):
        for k in range(4):
            p.add(point, -12.0 + 7.0 * k, 9.5 + (k % 2) * 1.2, 4.0 * k - 6)
        p.add("LogPile", -11.0, -3.5, 88)
        p.add("LogPile", -6.0, -3.5, 92)
        p.add("SawBench", 1.5, -8.5, 0)
        p.add("PlankStack", 8.0, -9.0, 5)
        p.add("Cart", -2.0, 2.5, 8)
        p.stumps(0, 0, 20.0, 34.0, 14)
    elif raw in ("LiveOre", "DeadOre", "PitCoal"):
        ring(p, point, 5 if raw == "PitCoal" else 4, 11.0, 50.0)
        p.add("Tripod", -1.0, 2.5, 0)
        p.add("OreCart", 1.5, -3.8, 10)
        p.add("VeinCrates", -5.0, -4.0, 30)
        if raw == "DeadOre":
            p.add("TentCone", -3.0, 16.0, 0)
            p.add("TentCone", 3.5, 16.5, 0)
    elif raw == "AditOre":
        p.add("Headframe", -5.0, 10.5, 0)
        for k in range(4):
            p.add(point, -15.0 + 6.0 * k, -9.0 - (k % 2) * 1.5, 90)
        p.add("OreCart", -11.0, 0.5, 5)
        p.add("OreCart", -3.5, 0.5, 0)
        p.add("LogPile", 10.0, 11.0, 80)
    elif raw == "Fish":
        for k in range(3):
            p.add(point, -9.0 + 6.5 * k, -9.0, 0)
        p.add("NetRack", -8.0, 3.0, 12)
        p.add("NetRack", -1.5, 4.5, -8)
        p.add("OpenShed", -2.0, 12.0, 0)
        for k in range(4):
            p.add("TarBarrel", 7.0 + 0.9 * (k % 2), 8.5 + 0.9 * (k // 2), 40 * k)
        p.add("Campfire", 3.5, -2.5, 0)
    elif raw == "SeaSalt":
        for k in range(6):
            p.add(point, -11.0 + 6.0 * (k % 3), -13.0 + 6.0 * (k // 3), 0)
        p.add("OpenShed", -7.0, 8.0, 0)
        p.add("Cart", 6.5, 8.0, 70)
    elif raw == "HeatherHoney":
        for k in range(6):
            p.add(point, -11.0 + 4.2 * k, 9.0 + (k % 2) * 1.5, -90)
        p.add("Cabin", -8.0, -7.0, 40)
        p.add("Rack", 3.0, -8.0, 0)
        for k in range(7):
            p.add("DryWall", -14.0 + 4.0 * k, 14.0, 0)
    elif raw == "SporeCore":
        ring(p, point, 5, 11.0, 36.0)
        p.add("Tripod", -1.5, 0.5, 0)
        p.add("TentRidge", -3.0, -14.5, 0)
        p.add("VeinCrates", 4.0, -4.5, 12)
    elif raw == "Wool":
        for k in range(4):
            p.add(point, -10.0 + 5.0 * k, -5.0, 90)
        p.add("OpenShed", -4.0, -13.0, 0)
        c = [(-15.0, 3.0), (5.0, 3.0), (5.0, 17.0), (-15.0, 17.0)]
        for k, (a, b) in enumerate(zip(c, c[1:] + c[:1])):
            p.fence(a, b, (0.5, 4.0) if k == 0 else None)
        p.add("Haystack", -10.0, 12.0, 20)
        p.add("Haystack", -3.0, 12.5, 70)
    elif raw == "MeadowHay":
        for k in range(5):
            p.add(point, -12.0 + 5.0 * k, 8.0 + 3.0 * (k % 2), 50 * k)
        for k in range(4):
            p.add("Haystack", -12.0 + 6.5 * k, -10.0 - 1.5 * (k % 2), 40 * k)
        p.add("Cart", -3.0, -2.5, 5)
        p.add("Rack", -10.0, -2.0, 0)
    p.lamp(8.0, 4.0, 0)
    return p


def wayside(p, what):
    """Дорога подходит со стороны +u."""
    p.what = what
    p.pad([(0, 0)], 13.0, 14.0)
    if what == "camp":
        p.add("Campfire", 0, 0, 0)
        p.lamps.append((0.0, 0.0, 1.0))
        p.add("TentRidge", -6.0, 1.0, 0)
        p.add("TentRidge", -1.0, 7.0, 80)
        p.add("Cart", 2.0, -6.5, 15)
        p.add("LogPile", -7.0, -6.5, 60)
    elif what == "wreck":
        p.add("Cart", 1.0, 0.5, 130)
        p.add("Debris", -2.5, 3.5, 20)
        p.add("VeinCrates", -4.5, -2.5, 65)
        for k in range(5):
            p.add("TarBarrel", 4.5 + 1.1 * (k % 3), -4.0 - 1.2 * (k // 3), 50 * k)
        p.add("BrassNode", -1.0, -6.0, 10)
        p.add("BrassNode", 3.5, 5.5, 70)
        p.add("Foe", -8.0, 4.0, 0)
    elif what == "fires":
        p.add("Shrine", -3.0, 0, 0)
        for s in (-1, 1):
            p.add("Brazier", 2.0, s * 4.5, 0)
            p.lamps.append((2.0, s * 4.5, 1.6))
            p.add("Banner", -5.5, s * 5.5, 0)
    elif what == "guard":
        p.add("Lookout", -4.0, 3.0, 0)
        p.add("Campfire", 3.0, -2.0, 0)
        p.lamps.append((3.0, -2.0, 1.0))
        p.add("LogPile", -3.0, -6.5, 10)
        for k in range(3):
            p.add("Stakes", 8.5, -7.0 + 7.0 * k, 90)
    elif what == "ruin":
        p.add("RuinHouse", -3.0, 0.5, 0)
        p.add("Debris", 5.0, 4.5, 50)
        p.add("BrassNode", 4.0, -5.5, 0)
        p.add("BrassNode", -1.0, 8.5, 30)
        p.add("Foe", 4.0, 9.0, 0)
    else:
        p.add("Well", 0, 0, 0)
        p.add("Cart", -1.5, -6.0, 20)
        p.add("Haystack", -7.0, 3.0, 0)
        p.lamp(4.5, 3.0, 0)
    return p


class Finder:
    def __init__(self, t, near, plans):
        self.t, self.near = t, near
        self.busy = [(p.origin, 52000.0) for p in plans]
        self.busy += [(t.p.to_ue(*q), 22000.0) for q in west.SHARDS]
        for p in plans:
            self.busy += [(p.to_ue(*i[1:3]), 9000.0) for i in p.items if i[0] in ("Keep", "SealTower")] + [(q[:2], 9000.0) for q in p.deck_line[::20]]
        self.spots = {code: [] for code in west.CODES}
        step, rng = 3, random.Random(905)
        for y in range(west.Y_MIN, west.Y_MAX, step):
            for x in range(west.X_MIN, west.X_MAX, step):
                q = (x + rng.uniform(0, step), y + rng.uniform(0, step))
                code = t.p.code(*q)
                if code:
                    self.spots[code].append(q)
        for rows in self.spots.values():
            rng.shuffle(rows)

    def pull(self, kind, x, y, r):
        """Подвинуть точку туда, где ей место: к дороге, реке, озеру или морю. Возвращает точку и угол оси u (на дорогу) или None."""
        t, cm = self.t, self.t.p.cm
        field = {"road": lambda a, b: self.near(a, b)[0], "river": lambda a, b: t._near_river(a, b)[0], "lake": t.lake,
                 "sea": lambda a, b: t.coast(*t.p.to_map(a, b)) * cm}["road" if kind not in ("river", "lake", "sea") else kind]
        want = {"road": 4800.0, "river": 5200.0, "lake": 2900.0, "sea": 5600.0}.get(kind, 4800.0) + (r - PAD) * 100
        d = field(x, y)
        if d > (60000 if kind == "sea" else 50000):
            return None
        for _ in range(40):
            d = field(x, y)
            if abs(d - want) < 150:
                break
            gx, gy = field(x + 400, y) - field(x - 400, y), field(x, y + 400) - field(x, y - 400)
            n = math.hypot(gx, gy)
            if n < 1:
                return None
            move = max(-4000.0, min(4000.0, want - d))
            x, y = x + gx / n * move, y + gy / n * move
        if abs(field(x, y) - want) > 400:
            return None
        gx, gy = field(x + 400, y) - field(x - 400, y), field(x, y + 400) - field(x, y - 400)
        if kind in ("lake", "sea", "river"):            # -v смотрит на воду
            return x, y, st_frame(gx, gy)
        return x, y, math.atan2(-gy, -gx)

    def fits(self, code, kind, x, y, r, drop):
        t = self.t
        q = t.p.to_map(x, y)
        if t.p.code(*q) != code or t._near_rail(x, y)[0] < 6500 or t._near_river(x, y)[0] < 2300 + r * 100 or t.lake(x, y) < 800 + r * 100:
            return False
        if t.coast(*q) * t.p.cm < 2700 + r * 100 * 0.9 or self.near(x, y)[0] < 400 + r * 100:
            return False
        biome = t.p.biome(*q)
        if biome != {"dune": west.DUNE, "spore": west.SPORE, "heath": west.HEATH}.get(kind, biome) or biome == west.SNOW or (kind != "dune" and r == PAD and biome == west.DUNE):
            return False
        if any(math.dist((x, y), at) < gap for at, gap in self.busy):
            return False
        zs = [t.ground(x + f * r * 100 * math.cos(a), y + f * r * 100 * math.sin(a)) for f in (0.5, 1.0) for a in (k * math.pi / 4 for k in range(8))]
        return max(zs) - min(zs) < drop and min(zs) > wt.SEA + 250

    def find(self, code, kind, n, r, drop, gap):
        out = []
        for relax in (1.0, 1.6, 2.4):
            for q in self.spots[code]:
                if len(out) == n:
                    return out
                at = self.pull(kind, *self.t.p.to_ue(*q), r)
                if at and self.fits(code, kind, at[0], at[1], r, drop * relax) and all(math.dist(at[:2], o[:2]) > gap / relax for o in out):
                    out.append(at)
                    self.busy.append((at[:2], 45000.0))
        return out


def st_frame(dx, dy):
    return math.atan2(-dx, dy)


def build(t, near, plans):
    """Планы промыслов и придорожных мест. Посёлки уже стоят и не двигаются."""
    finder, out, k = Finder(t, near, plans), [], 0
    for code in west.CODES:
        for raw, title, n, kind in CRAFTS[code]:
            for x, y, angle in finder.find(code, kind, n, PAD, 450.0, 180000.0):
                k += 1
                p = craft(st.Plan("Q%02d" % k, title, "craft", 0, 900 + k).place((x, y), angle), raw)
                p.province = code
                if kind in ("road", "dune", "heath", "spore"):
                    d = near(x, y)[0]
                    p.links.append([p.to_ue(PAD, 0), (x + d * math.cos(angle), y + d * math.sin(angle))])
                out.append(p)
    k = 0
    for code in west.CODES:
        for x, y, angle in finder.find(code, "road", WAYSIDES[code], 13.0, 350.0, 140000.0):
            k += 1
            p = wayside(st.Plan("Z%02d" % k, "Придорожное место", "wayside", 0, 950 + k).place((x, y), angle), WAYSIDE[(k * 5 + west.CODES.index(code)) % 6])
            p.province = code
            out.append(p)
    return out
