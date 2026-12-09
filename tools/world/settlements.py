#!/usr/bin/env python3
"""Планировка поселений по образцам docs/assets/settlements (правило: docs/41 §5.4).

Поселение собирается в своих осях, в метрах: u вдоль улицы, v от рельсов или реки вглубь. Три образца Пепельного бора:
  A station  станционный посёлок: площадь у перрона, улица с дворами вдоль пути, лесной двор, смолокурня, капище
  B ring     смоляной хутор: дома кольцом лицом к колодцу, частокол с двумя воротами, печи снаружи
  C river    сплавное село: улица вдоль берега, спуск брёвен, плоты, причал, мост к капищу на другом берегу
  halt       полустанок: вокзал, вышка или водокачка, двор по промыслу провинции (docs/23 §4, docs/41 §5.6)
Образцы Прибрежья (ref-40, 42, 43, 45):
  station с промыслом "market"   посад: вместо печей торг, вместо капища башня барона и молельня; "customs": то же с таможенным двором
  harbour    гавань: каменная набережная полукругом, дома дугами лицом к воде, причалы, мол с маяком, башня на холме
  toll       застава на тракте: шлагбаум, сторожка, вышка
  shrine     Осколок под присмотром Синода на открытом холме
Образцы Угольного Края (ref-77, 80, 81, 83, town-kapishche-a):
  posad      посад паломников: Свечной торг дугами у озера, за ним гостинцы полукольцом, сбоку обитель за белой стеной, с другой стороны табор
  ostrog     фронтовой острог: частокол с башнями, казармы, перед ним окопы, колья и осадные башни
  fishers    рыбацкая слободка в тростнике: мостки, лодки, сети
  watch      сторожевая вышка на перевале
Образцы Засевья (ref-49...54):
  castle     замок на хребте: каменная стена с круглыми башнями, донжон, двор, перед воротами барон берёт пошлину
  sprout     пятно прорастания: Осколок, жилы лучами, срезы, латунная ограда; внутри остатки деревни или контора Синода
  carvers    тайный лагерь Резчиков: палатки, перегонка, стол с поддельными лицензиями
  croft      пастушья заимка: каменный дом, стога, сухая кладка
  ring и river с промыслом "hay": вместо печей стога и загон
Образцы Мостовых Гор (ref-67, 68, 69, 72, 74):
  fortress   оплот у озера: тот же замок, за ним пристань
  mouth      устье туннеля-Жилы: портал в склоне, будка сбора платы, стоянка пульс-саней
  veinbridge мост-Жила через ущелье, по краям башни-ворота
  inn        ворота паломнического тракта: арка, гостиный двор, огни
  mill       водяная мельница на ручье
  ring и river с промыслом "mine": вместо печей копёр и вагонетки, у реки водяная мельница
Образцы Веерной Тайги (ref-58...63, town-stuzhen-a, village-dunes-a, b):
  terraces   Стужень: пять уступов над фьордом, лестницы и фуникулёр, корпуса Гильдии, канатка к хребту
  barony     Еловый Торг: замок, перед воротами ярмарка и слобода
  galleries  посёлок «Краба»: карьер, вокруг кольцо галерей на сваях, сирена
  serai      караван-сарай: квадратный двор со стеной, ряды лавок, снаружи палатки
  greatcamp  молельня и лагерь у Великого Осколка
  ridge      станция канатки за хребтом

Здесь нет движка: только стандартная библиотека. Места на W05 задаёт west_settlements.py.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildings as bp  # noqa: E402

DECK, GALLERY_R, GALLERIES = 4.5, 34.0, 18       # высота галерей дюн, радиус кольца по середине настила, число клиньев
TERRACE_RISE, TERRACE_RUN, TERRACE_STEP, TERRACES = 7.0, 12.0, 50.0, 5       # уступы Стуженя: подъём, длина склона, шаг вглубь, число
# Полуразмеры предметов в метрах: вдоль своей оси X (у домов это сторона двери) и поперёк. Нули не участвуют в проверке наложений.
SIZE = {
    "Cabin": (4.3, 3.2), "House": (4.6, 4.0), "Barn": (6.5, 4.6), "OpenShed": (5.6, 3.4), "Lookout": (3.4, 3.4), "StationHouse": (2.4, 1.6), "Well": (2.0, 2.0),
    "Beds": (3.2, 2.4), "Rack": (2.2, 0.9), "LogPile": (3.2, 1.8), "PlankStack": (2.2, 1.0), "SawBench": (3.4, 0.8), "Cart": (2.6, 1.0),
    "Kiln": (3.3, 2.8), "Still": (1.0, 1.0), "ShardEgg": (3.5, 3.5), "Contracts": (1.0, 0.5), "Shrine": (1.0, 1.0),
    "GuestHouse": (5.6, 6.6), "WhiteTower": (4.4, 4.4), "WhiteGate": (3.4, 8.6), "SealTower": (6.2, 6.2), "Cells": (4.6, 14.4), "TentCone": (2.3, 2.3), "TentRidge": (2.6, 1.9),
    "Campfire": (0.9, 0.9), "CandleStall": (1.9, 1.9), "CandleShop": (1.9, 1.9), "OstrogTower": (3.2, 3.2), "Barrack": (4.2, 10.4), "SiegeTower": (4.2, 3.4), "Haystack": (1.9, 1.9),
    "StoneTower": (4.6, 4.6), "StoneGate": (4.2, 9.2), "RuinHouse": (4.4, 5.4), "Cottage": (3.8, 5.6), "VeinCut": (1.2, 2.6), "LicenceDesk": (0.8, 1.2), "ForgerDesk": (0.8, 1.2), "Tripod": (1.8, 1.8),
    "VeinCrates": (1.6, 1.2), "ExpeditionTent": (3.4, 4.4),
    "Headframe": (9.6, 3.2), "OreCart": (3.0, 1.0), "WaterMill": (4.4, 3.6), "PilgrimArch": (2.0, 6.2), "PulseStop": (1.6, 1.0),
    "GuildHall": (6.4, 15.2), "CableStation": (6.8, 4.8), "Siren": (2.0, 2.0),
    "WaterTowerWood": (3.0, 3.2), "WaterTowerStone": (3.0, 3.2), "WaterTowerWhite": (3.0, 3.2), "SignalBox": (2.6, 3.6), "Turntable": (10.8, 10.8), "EngineShed": (9.8, 7.2),
    "HandCrane": (1.4, 1.2), "LogRamp": (5.2, 4.2), "SporeSieve": (4.2, 1.2), "SteamTractor": (3.4, 1.5), "TollBooth": (2.2, 2.4), "PictoBoard": (0.4, 1.9),
    "CanalHouseA": (5.0, 3.7), "CanalHouseB": (5.4, 4.7), "ReedCot": (4.3, 3.2), "TallCrane": (3.4, 3.0), "StarFort": (36.0, 36.0), "BrickTower": (4.6, 4.6), "BrickGate": (4.2, 9.2),
    "StiltHouse": (4.4, 3.4), "FerryStop": (1.4, 1.6), "AirMast": (3.2, 3.2), "PumpHouse": (6.4, 5.4), "PeatStack": (2.0, 1.1),
    "Workbench": (1.2, 0.8), "Keep": (8.6, 8.6), "Stall": (1.9, 1.5), "Crane": (3.0, 1.8), "Lighthouse": (4.2, 4.2), "NetRack": (2.6, 0.7),
}
OPEN = tuple(bp.W05)                            # здания с интерьером, размеры берутся из их планов (docs/41 §5.5)
SIZE.update({k: b.half_size() for k, b in bp.load().items()})
DOOR = {k: b.local(*b.entry[:2])[1] / 100 for k, b in bp.load().items()}    # сдвиг входа от середины фасада
SIZE["IzbaShut"] = SIZE["Izba"]                 # та же изба с закрытой дверью, без интерьера
SIZE["BrickShut"] = SIZE["BrickHome"]
HOUSES = ("Cabin", "House", "Izba", "IzbaShut", "BrickHome", "BrickShut", "CanalHouseA", "CanalHouseB", "ReedCot")
BUILT = HOUSES + OPEN[1:] + ("Barn", "GuestHouse", "SealTower", "Cells", "Barrack", "Cottage", "WaterMill", "Headframe", "GuildHall", "CableStation", "EngineShed", "SignalBox", "PumpHouse")
LODGING = HOUSES + ("GuestHouse", "Hostel")        # где живут: и постоялые дворы
PORCH = 2.2                                     # ступени крыльца выходят за стену
# Набор узла: без него поселение ранга 2 и выше не принимается (docs/17 §2, docs/19 §1). Алтарь стоит в молельне, верстак в кузне.
HUB_SET = ("Contracts", "Store", "Tavern", "Infirmary", "Chapel", "Forge")
TALL = ("WaterTowerWood", "WaterTowerStone", "WaterTowerWhite", "GuildHall", "Siren", "CableStation", "PilgrimArch", "VeinPortal", "StoneGate", "Headframe", "WaterMill", "Lookout", "Chapel", "Keep", "Lighthouse", "SealTower", "OstrogTower", "StoneTower", "Shard", "Still", "TallCrane", "AirMast", "PumpHouse", "BrickTower")                    # вертикаль, по которой посёлок узнают издали
WIND = (0.94, 0.34)                             # куда дует: дым печей уходит от домов


def plot(house):
    """Двор: ширина вдоль улицы и глубина."""
    return (24.0, 30.0) if house.startswith("Izba") else (19.0, 24.0)


class Plan:
    """items: (вид, u, v, yaw). yaw в осях посёлка: 0 вдоль u, 90 вдоль v. Масштаба нет, подъём задаёт сборка."""

    def __init__(self, code, title, kind, rank, seed):
        self.code, self.title, self.kind, self.rank = code, title, kind, rank
        self.rng = random.Random(seed)
        self.items, self.lamps, self.streets, self.pads, self.clear, self.gates = [], [], [], [], [], []
        self.cable = 0.0                        # куда смотрит трос канатки, в осях посёлка
        self.deck_line, self.links = [], []     # мостки через воду и дороги к соседям, в сантиметрах UE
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

    def clear_doors(self):
        """Фонарь не стоит напротив входа: у двери горит свой свет."""
        for kind, u, v, yaw in [i for i in self.items if i[0] in DOOR]:
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            hx, side = SIZE[kind][0], DOOR[kind] * self.flip
            way = [(u + x * c - side * s, v + x * s + side * c) for x in (hx - 4.0, hx + 8.0)]
            near = {i for i in self.items if i[0] == "LampPost" and segment_distance(i[1:3], way) < 2.6}
            self.items = [i for i in self.items if i not in near]
            self.lamps = [q for q in self.lamps if all(math.dist(q[:2], i[1:3]) > 1.0 for i in near)]
        return self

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

    def deck(self, n, share=0.27):
        """Дома посёлка: примерно 27 % изб открыты, остальные жилые дома закрыты (docs/19 §1)."""
        opened = max(1, round(share * n))
        shut = round(0.2 * n)
        out = ["Izba"] * opened + ["IzbaShut"] * shut + [self.rng.choice(("Cabin", "Cabin", "House")) for _ in range(n - opened - shut)]
        self.rng.shuffle(out)
        return out

    def row(self, houses, edge, side, v, facing):
        """Дворы подряд от края edge в сторону side. Возвращает новый край."""
        for house in houses:
            width = plot(house)[0]
            self.yard(edge + side * width / 2, v, facing, house)
            edge += side * width
        return edge

    def yard(self, u, v, facing, house):
        """Двор: дом у улицы, за ним грядки и дровник, вокруг плетень. facing: +1, если двор лежит со стороны больших v."""
        rng, (width, depth) = self.rng, plot(house)
        shift, hx = rng.uniform(-1.4, 1.4), SIZE[house][0]
        front, back, rear = v, v + facing * depth, 2 * hx + PORCH + 0.2
        self.add(house, u + shift, v + facing * (hx + PORCH + 0.2), -90.0 * facing)
        self.add("Beds", u - 4.2, v + facing * (depth - 4.5), 0)
        if rng.random() < 0.6:
            self.add("Beds", u + 4.2, v + facing * (depth - 4.5), 0)
        else:
            self.add("Rack", u + 4.4, v + facing * (depth - 4.5), rng.uniform(-20, 20))
        self.add("LogPile", u - shift * 0.5 + 3.5 * rng.choice((-1, 1)), v + facing * (rear + 2.6), 0)
        w = width / 2
        self.fence((u - w, front), (u - w, back))
        self.fence((u - w, back), (u + w, back))
        self.fence((u + w, front), (u + w, back))
        self.fence((u - w, front), (u - w + 4.0, front))
        self.fence((u + w - 4.0, front), (u + w, front))

    def tar_works(self, u, v, kilns, slope=25.0):
        """Печи в ряд, напротив смолокурня, между ними куб и бочки, по бокам поленницы."""
        for k in range(kilns):
            self.add("Kiln", u + (k - (kilns - 1) / 2.0) * 9.0, v, 90)
        self.add("Still", u - 6.0, v + 9.0, 90)
        for k in range(10):
            self.add("TarBarrel", u + (k % 5) * 0.9, v + 9.0 + (k // 5) * 0.9, 33 * k)
        self.add("TarHouse", u, v + 19.0, -90)
        self.add("LogPile", u + 17.0, v + 9.0, 85)
        self.add("LogPile", u + 17.0, v + 17.0, 94)
        self.add("Cart", u - 16.0, v + 12.0, 65)
        self.pad([(u, v + 10.0)], 25.0, slope)
        self.streets.append(([(u - 8.0, v + 6.5), (u + 8.0, v + 6.5)], 4.0))

    def hay_yard(self, u, v, slope=25.0):
        """Сенокосный двор: стога, загон для овец, навес и телега. Место то же, что у печей."""
        for k in range(7):
            self.add("Haystack", u - 15.0 + (k % 4) * 6.4 + (k // 4) * 3.0, v + (k // 4) * 6.0, 40 * k)
        self.add("OpenShed", u - 8.0, v + 18.0, 0)
        self.add("Cart", u + 15.5, v + 2.0, 70)
        c = [(u + 1.0, v + 12.0), (u + 21.0, v + 12.0), (u + 21.0, v + 26.0), (u + 1.0, v + 26.0)]
        for k, (a, b) in enumerate(zip(c, c[1:] + c[:1])):
            self.fence(a, b, (0.5, 4.0) if k == 0 else None)
        self.pad([(u, v + 10.0)], 25.0, slope)

    def mine_yard(self, u, v, slope=25.0):
        """Двор штольни: копёр, отвал, вагонетки, крепёжный лес. Место то же, что у печей."""
        self.add("Headframe", u - 2.0, v + 17.0, 0)
        for k in range(4):
            self.add("OreCart", *((u - 8.0 + 6.2 * k, v + 1.0) if k < 3 else (u + 14.5, v + 13.0)), 0)
        self.add("LogPile", u - 10.0, v - 6.0, 0)
        self.add("LogPile", u - 2.0, v - 6.0, 0)
        self.add("VeinCrates", u + 7.0, v - 6.0, 25)
        self.add("Tripod", u + 15.0, v + 22.0, 0)
        self.lamp(u + 6.0, v + 10.6, -90)
        self.pad([(u, v + 10.0)], 25.0, slope)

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

    def holy_place(self, u, v, yaw, chapel=True, slope=22.0):
        """Осколок в кольце огней и плетне, рядом молельня Синода с алтарём внутри. Вход со стороны yaw."""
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
        reach = 42.0 if chapel else 24.0
        self.street([(u + e[0] * 11, v + e[1] * 11), (u + e[0] * reach, v + e[1] * reach)], 2.5)
        if chapel:
            self.add("Chapel", u + e[0] * 27 - e[1] * 17, v + e[1] * 27 + e[0] * 17, yaw - 90)
            self.pad([(u + e[0] * 19 - e[1] * 7, v + e[1] * 19 + e[0] * 7)], 34.0, slope)
        else:
            self.pad([(u, v)], 18.0, slope)

    def market(self, u, v, rows=2):
        """Торг: ряды прилавков под навесами, телеги, общий стол объявлений уже стоит на площади."""
        for k in range(5):
            for j in range(rows):
                self.add("Stall", u + (k - 2) * 6.0, v + j * 9.0, 90 if j % 2 == 0 else -90)
        self.add("Cart", u - 17.5, v + 3.0, 80)
        self.add("Cart", u + 17.5, v + 6.0, 105)
        for side in (-1, 1):
            self.lamp(u + side * 15.0, v - 4.0, 90)
        self.pad([(u, v + 4.5)], 24.0, 22.0)
        self.streets.append(([(u - 13.0, v + 4.5), (u + 13.0, v + 4.5)], 3.0))

    def keep_yard(self, u, v, yaw, slope=26.0):
        """Башня барона на подсыпке и молельня рядом. Вход со стороны yaw, места столько же, сколько у капища."""
        a = math.radians(yaw)
        e = (math.cos(a), math.sin(a))
        self.add("Keep", u, v, yaw)
        self.add("Chapel", u + e[0] * 27 - e[1] * 17, v + e[1] * 27 + e[0] * 17, yaw - 90)
        self.street([(u + e[0] * 11, v + e[1] * 11), (u + e[0] * 42, v + e[1] * 42)], 2.5)
        for side in (-1, 1):
            self.add("Brazier", u + e[0] * 11 - side * e[1] * 4, v + e[1] * 11 + side * e[0] * 4, 0)
        self.pad([(u + e[0] * 19 - e[1] * 7, v + e[1] * 19 + e[0] * 7)], 34.0, slope)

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
        lo, hi = {0: (0, 3), 1: (3, 12), 2: (8, 40), 3: (40, 90), 4: (90, 160)}[self.rank]
        homes = sum(k in LODGING for k in kinds)
        if not lo <= homes <= hi:
            bad.append("домов %d, нужно от %d до %d" % (homes, lo, hi))
        if self.rank >= 2:
            bad += ["нет набора узла: " + k for k in HUB_SET if k not in kinds]
        if self.kind != "wayside" and not any(k in kinds for k in TALL):
            bad.append("нет вертикального ориентира")
        if self.rank >= 1 and "Well" not in kinds:
            bad.append("нет колодца")
        share = (kinds.count("Izba") + kinds.count("BrickHome")) / max(1, len(self.houses()))
        if self.rank >= 1 and not (0.1 if self.rank > 2 else 0.18) <= share <= 0.35:
            bad.append("открытых домов %.0f %%, нужно 20-30" % (100 * share))
        if self.rank >= 1 and not any(k in kinds for k in ("Forge", "Store")):
            bad.append("нет ни кузни, ни лавки")
        if self.kind == "ring" and len(self.gates) < 2:
            bad.append("у частокола меньше двух ворот")
        solid = [i for i in self.items if i[0] in SIZE and i[0] != "SawBench"]
        for n, a in enumerate(solid):
            for b in solid[n + 1:]:
                if math.hypot(a[1] - b[1], a[2] - b[2]) < math.hypot(*SIZE[a[0]]) + math.hypot(*SIZE[b[0]]) and \
                        overlap(self.corners(a), self.corners(b)):
                    bad.append("наложение: %s и %s у (%.0f, %.0f)" % (a[0], b[0], a[1], a[2]))
        for i in solid:
            if i[0] in BUILT:
                if any(min(segment_distance(q, pts) - half for pts, half, _ in self.pads) > 0.5 for q in self.corners(i)):
                    bad.append("%s стоит не на ровной площадке у (%.0f, %.0f)" % (i[0], i[1], i[2]))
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
BRICK = {"pristan": "VokzalPomor", "strelka": "VokzalPomor", "shlyuz": "VokzalPomorSmall", "most": "VokzalPomorSmall"}     # Мглистое Поморье: обожжённый кирпич


def vokzal(p, style, kind=None):
    """Вокзал между перроном и посёлком, входом к поезду. Рядом вещи двора, которых требует провинция (docs/23 §4)."""
    kind = kind or BRICK.get(style) or "Vokzal" + "".join(w.title() for w in style.split("_"))
    p.add(kind, -52.0, 10.8, -90)
    p.street([(-76.0, 4.4), (-24.0, 4.4)], 0.8)
    p.add("WaterCrane", 14.0, -1.4, 0)
    return kind


def station_yard(p, style):
    """Двор большой станции по сторонам от площади. Свободны полосы u 8...60 и v 4...26."""
    if style == "home":                             # узловая: будка, круг и депо
        p.add("SignalBox", 11.0, 8.6, -90)
        p.add("WaterTowerStone", 33.5, 11.0, 0)
        p.add("Turntable", 50.5, 15.0, 0)
        p.add("EngineShed", 73.0, 15.0, 180)
        p.add("LogRamp", -96.0, 9.0, 0)
        p.pad([(48.0, 16.0), (76.0, 16.0)], 14.0, 22.0)
    elif style == "north_east":                     # смоляная: рампа, кран, бочки
        p.add("WaterTowerWood", 33.5, 11.0, 0)
        p.add("LogRamp", 10.0, 9.4, 0)
        p.add("HandCrane", 17.5, 7.0, 90)
        for k in range(12):
            p.add("TarBarrel", -78.0 - (k % 6) * 0.9, 8.0 + (k // 6) * 0.9, 33 * k)
    elif style == "border":                         # пропускной пункт: башни, частокол, шлагбаум, досмотр
        p.add("OstrogTower", 33.5, 11.0, 180)
        p.add("OstrogTower", -96.0, 10.5, 0)
        p.add("TollBooth", -13.5, 12.0, -90)
        p.add("Barrier", -20.0, 16.5, 0)
        p.add("WaterTowerWood", 12.0, 12.0, 0)
        for k in range(3):
            p.add("Palisade", 39.5 + 4.0 * k, 11.0, 0)
            p.add("Palisade", -102.0 - 4.0 * k, 10.5, 0)
    elif style == "ford":                           # низины: сита от спор по краю двора
        p.add("WaterTowerStone", 33.5, 11.0, 0)
        for k in range(3):
            p.add("SporeSieve", -86.0 - 9.0 * k, 8.0, 0)
        p.add("SporeSieve", 10.0, 8.0, 0)
        p.add("PictoBoard", -26.5, 9.5, -90)
    elif style == "posad":                          # свечной торг у белой аркады
        p.add("WaterTowerWhite", 33.5, 11.0, 0)
        for k in range(4):
            p.add("CandleStall", -80.0 - 6.0 * k, 9.5, -90)
        for k in range(2):
            p.add("CandleStall", 8.5 + 6.0 * k, 9.5, -90)
        for u in (-30.5, -9.5):
            p.add("Brazier", u, 7.5, 0)
        p.add("PictoBoard", -26.5, 9.5, -90)
    elif style == "strelka":                        # узел Поморья: круг, депо, будка
        p.add("SignalBox", 11.0, 8.6, -90)
        p.add("WaterTowerStone", 33.5, 11.0, 0)
        p.add("Turntable", 50.5, 15.0, 0)
        p.add("EngineShed", 73.0, 15.0, 180)
        p.add("PictoBoard", -26.5, 9.5, -90)
        p.pad([(48.0, 16.0), (76.0, 16.0)], 14.0, 22.0)


def station(plan, yards, trade="tar", style="home"):
    """A. Начало осей в AHoeStationHub: u по ходу поезда, v от рельсов за перрон. Перрон занимает u от -80 до 8, v до 6."""
    p, street = plan, 62.0
    deck = p.deck(yards)
    # Дворы: дальняя сторона улицы в обе стороны от лазарета, до четырёх с каждой, остальные за кузней на ближней.
    left = p.row(deck[0:8:2], -44.0, -1, street + 4.6, 1)
    right = p.row(deck[1:8:2], 0.0, 1, street + 4.6, 1)
    right = max(right, p.row(deck[8:], 46.0, 1, street - 4.6, -1))
    left = min(left, -108.0)
    p.pad([(left + 8, 52), (right - 8, 52)], 46.0, 30.0)
    p.street([(left - 4, street), (right + 4, street)], 3.6)
    p.street([(-20, 8), (-20, street)], 4.0)                                # от перрона к улице
    p.street([(-20, 34), (-20.1, 34)], 9.6)                                 # площадь
    p.street([(-88, 37), (-88, street)], 2.5)                               # к воротам пакгауза
    vokzal(p, style)
    station_yard(p, style)
    p.add("Lookout", 24.0, 15.0, 0)
    p.add("Well", -20.0, 34.0, 0)
    p.add("Contracts", -28.0, 14.0, 90)
    p.add("Tavern", -44.0, 34.0, 0)
    p.add("Store", 0.0, 34.0, 180)
    p.add("Forge", 30.0, 48.0, 90)
    p.add("Warehouse", -88.0, 26.0, 90)
    p.add("Infirmary", -20.0, street + 16.2, -90)
    for u, v in ((-30, 11), (-10, 11), (-29, 54), (-11, 54)):
        p.lamp(u, v, 90 if v < 30 else -90)
    for k in range(math.ceil((left + 8) / 24), int((right + 20) // 24)):
        p.lamp(24 * k - 12, street - 4.2, 90)
    # Промыслы по концам улицы: печи под ветром, лесной двор с другой стороны.
    down = 1 if p.wind_local[0] >= 0 else -1
    lee, luff = (right, left) if down > 0 else (left, right)
    tar_u, log_u = lee + 80 * down, luff - 62 * down
    p.street([(lee, street), (tar_u - 8 * down, street + 14.5)], 3.0)
    p.street([(luff, street), (log_u, street - 8)], 3.0)
    p.log_yard(log_u, street - 8)
    p.pad([(log_u, street - 8)], 20.0, 25.0)
    p.street([(-40.0, street), (-40.0, 98), (-20, 126)], 2.0)                  # тропа к капищу между дворами
    if trade == "tar":
        p.tar_works(tar_u, street + 8, 3)
        p.holy_place(-20.0, 168.0, -90)
    elif trade == "depot":
        p.market(tar_u, street + 10, 2)
        p.add("Chapel", -20.0, 146.0, -90)
        p.pad([(-20.0, 146.0)], 22.0, 22.0)
    else:
        p.market(tar_u, street + 10, 2)
        p.keep_yard(-20.0, 168.0, -90)
        if trade == "customs":
            p.add("Warehouse", tar_u + 4 * down, street - 24.0, 90)
            p.pad([(tar_u + 4 * down, street - 24.0)], 20.0, 14.0)
    p.stumps(-20, 70, 85, 135, 46)
    return p


def pack(kinds, roads, front, gate, gap=3.0):
    """Фасады по кругу радиуса не меньше front, лицом внутрь, в двух дугах между воротами. Возвращает радиус и [(вид, угол)]."""
    while True:
        arcs = [[roads[0], (roads[1] - roads[0]) % 360, []], [roads[1], (roads[0] - roads[1]) % 360, []]]
        edge = math.degrees(math.atan((gate + 1.0) / front))
        room = [a[1] - 2 * edge for a in arcs]
        need = {k: 2 * math.degrees(math.atan((max(SIZE[k][1], 5.5) + gap / 2) / front)) for k in kinds}
        for k in sorted(kinds, key=lambda q: -need[q]):
            n = 0 if room[0] >= room[1] else 1
            room[n] -= need[k]
            arcs[n][2].append(k)
        if min(room) >= 0:
            break
        front += 1.0
    out = []
    for (start, _, items), left in zip(arcs, room):
        # Крупные здания чередуются с домами, остаток места делится поровну.
        items = items[0::2] + items[1::2][::-1]
        space, g = left / (len(items) + 1), start + edge
        for k in items:
            g += space
            out.append((k, g + need[k] / 2))
            g += need[k]
    return front, out


def ring(plan, houses, roads, trade="tar"):
    """B. Дома кольцом. houses: сколько домов, roads: два угла ворот в градусах."""
    p = plan
    services = ["Tavern", "Store", "Infirmary", "Forge"] if p.rank >= 2 else ["Forge"]
    inner = p.rank >= 2 and houses > 11             # большой посёлок: службы стоят вторым кольцом у колодца
    deck = p.deck(houses)

    def polar(g, r, side=0.0):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        return r * c - side * s, r * s + side * c

    plaza, spots = pack(services if inner else services + deck, roads, 16.0, 3.2)
    front = plaza
    for k, g in spots if inner else ():
        p.add(k, *polar(g, plaza + SIZE[k][0]), g + 180)
    if inner:
        back = max(math.hypot(plaza + 2 * SIZE[k][0], SIZE[k][1]) for k in services)
        front, spots = pack(deck, roads, back + 9.0, 3.2)
        p.street([polar(15 * k, front - 4.8) for k in range(25)], 3.2)
    wall = 0.0
    for k, g in spots:
        rear = front + 2 * SIZE[k][0]
        p.add(k, *polar(g, front + SIZE[k][0]), g + 180)
        if k in HOUSES:
            for side in (-1, 1):
                p.add("Beds", *polar(g, rear + 4.0, side * 3.8), g + 90)
        wall = max(wall, math.hypot(rear, SIZE[k][1]) + 3.0, rear + (10.0 if k in HOUSES else 0.0))
    p.pad([(0, 0)], wall + 4.0, 35.0)
    p.street([(0, 0), (0.1, 0)], plaza - 2.6)
    for g in roads:
        p.street([polar(g, plaza - 5), polar(g, wall + 22)], 3.2)
    p.add("Well", 0, 0, 0)
    p.add("Contracts", -5.5, 3.5, 0)
    n = round(2 * math.pi * wall / 4.0)
    for k in range(n):
        g = roads[0] + 360.0 * k / n
        if min(abs((g - x + 180) % 360 - 180) for x in roads) * math.pi / 180 * wall > 4.6:
            p.add("Palisade", *polar(g, wall), g + 90)
    for g in roads:
        p.gates.append(g)
        p.add("Gate", *polar(g, wall), g)
        for side in (-1, 1):
            p.lamp(*polar(g, wall + 3, side * 5), g - 90 * side)
            p.lamp(*polar(g, front - 1.0, side * 4.4), g - 90 * side)
            if inner:
                p.lamp(*polar(g, plaza - 1.0, side * 4.4), g - 90 * side)
    g = roads[0] + math.degrees(14.0 / wall)
    p.add("Lookout", *polar(g, wall + 7.0), g)

    def outside(want, reach, width):
        """Угол за стеной ближе всего к want, свободный от дорог и занятых мест."""
        def far(q, x):
            return abs((q - x + 180) % 360 - 180) * math.pi / 180 * reach
        best = min((abs((q - want + 180) % 360 - 180), q) for q in range(0, 360, 3)
                   if all(far(q, x) > width for x in roads) and all(far(q, x) > width + w for x, w in taken))
        taken.append((best[1], width))
        return best[1]

    def lane(g, *ends):
        """Дорожка вдоль стены от ближних ворот до угла g и дальше наружу."""
        turn = min(((g - x + 180) % 360 - 180 for x in roads), key=abs)
        n = max(1, round(abs(turn) / 8))
        p.street([polar(g - turn * (n - k) / n, wall + 14) for k in range(n + 1)] + list(ends), 2.0)
    taken = []
    down = math.degrees(math.atan2(p.wind_local[1], p.wind_local[0]))
    g = outside(down, wall + 62, 30)
    u, v = polar(g, wall + 62)
    if trade == "tar":
        p.tar_works(u, v, 2 if p.rank < 2 else 3)
    elif trade == "mine":
        p.mine_yard(u, v)
    else:
        p.hay_yard(u, v)
    lane(g, (u - math.copysign(15.5, u), v + 6.5), (u, v + 6.5))
    g, store = outside(down + 120, wall + 27, 23), "Warehouse" if p.rank >= 2 else "Barn"
    p.add(store, *polar(g, wall + 27), g + 180)
    lane(g)
    p.pad([polar(g, wall + 27)], 20.0, 8.0)
    for side in (-1, 1):
        p.add("Rack", *polar(g, wall + 27, side * (SIZE[store][1] + 4)), g)
    far = wall + (84 if p.rank >= 2 else 44)
    g = outside(down + 220, far, 36)
    p.holy_place(*polar(g, far), g + 180, p.rank >= 2)
    lane(g, polar(g, far - 20))
    p.stumps(0, 0, wall + 5, wall + 34, 34)
    return p


def river(plan, yards, trade="tar"):
    """C. Начало осей на оси реки: u по течению, v от воды на берег села. Река от -19 до 19, берег от 24."""
    p, street = plan, 46.0
    deck = p.deck(yards)
    right = p.row(deck[0::2], 53.0, 1, street + 4.6, 1)
    left = p.row(deck[1::2], -60.0, -1, street + 4.6, 1)
    p.pad([(left + 20, street + 12), (right - 20, street + 12)], 32.0, 9.0)
    p.street([(left, street), (right, street)], 3.6)
    p.street([(0, street), (0.1, street)], 9.0)
    p.add("Well", 0, street + 6.0, 0)
    p.add("Contracts", -7.0, street + 5.5, -90)
    p.add("Tavern", 0, street + 26.0, -90)
    p.add("Store", -26.0, street + 14.0, -90)
    p.add("Forge", -46.0, street + 14.0, -90)
    p.add("Infirmary", 35.0, street + 16.2, -90)
    for k in range(math.ceil(left / 26), int(right // 26)):
        p.lamp(26.0 * k + 6, street - 4.4, 90)
    # Берег: контора, причал и мост у площади, спуск брёвен и плоты ниже по течению.
    p.add("RaftOffice", -13.0, 33.0, 90)
    p.add("Jetty", -26.0, 17.0, -90)
    p.street([(-26, 26), (-26, street)], 2.0)
    p.street([(0, 26), (0, street)], 2.6)
    for k in range(10):
        p.add("Bridge", 0, -30.0 + 6.0 * k, 90)
    if trade == "tar":
        p.add("LogSlide", 44.0, 24.0, -90)
        p.add("LogPile", 36.0, 33.0, 90)
        p.add("LogPile", 52.0, 33.0, 90)
        for k in range(5):
            p.add("Raft", 30.0 + 9.5 * k, 11.0 + (k % 2) * 1.5, p.rng.uniform(-6, 6))
    elif trade == "mine":
        p.add("WaterMill", 40.0, 29.0, 180 if p.flip > 0 else 0)
    else:
        for k in range(4):
            p.add("NetRack", 34.0 + 7.0 * k, 33.0, p.rng.uniform(-8, 8))
            p.add("Boat", 33.0 + 8.0 * k, 14.0 + (k % 2) * 2.0, p.rng.uniform(-12, 12))
    p.add("Lookout", -44.0, 33.0, 0)
    p.add("Rack", -56.0, 34.0, 0)
    p.add("Rack", -62.0, 34.0, 0)
    down = 1 if p.wind_local[0] >= 0 else -1
    lee, luff = (right, left) if down > 0 else (left, right)
    if trade == "tar":
        p.log_yard(luff - down * 32, street + 4)
        p.pad([(luff - down * 32, street + 4)], 20.0, 12.0)
        p.tar_works(lee + down * 62, street + 4, 2, 12.0)
    elif trade == "mine":
        p.mine_yard(lee + down * 62, street + 4, 12.0)
    else:
        p.hay_yard(lee + down * 62, street + 4, 12.0)
    if trade == "tar":
        p.street([(luff, street), (luff - down * 22, street + 4)], 3.0)
    p.street([(lee, street), (lee + down * 54, street + 10.5)], 3.0)
    # Капище на другом берегу, за мостом.
    p.street([(0, -26), (0, -44)], 2.4)
    p.holy_place(0.0, -85.0, 90, True, 12.0)
    p.stumps(0, street + 30, 55, 100, 30)
    return p


def halt(plan, style="west"):
    """Полустанок у перрона: вокзал, двор по промыслу провинции, дом смотрителя."""
    p = plan
    p.pad([(-62, 23), (14, 23)], 19.0, 25.0)
    p.street([(-20, 5), (-20, 34)], 3.2)
    p.street([(-66, 21.5), (12, 21.5)], 2.6)
    vokzal(p, style)
    p.lamp(-25, 12, 90)
    p.lamp(-14, 12, 90)
    p.lamp(-62, 18.2, 90)
    if style in ("west", "south", "border_small"):
        p.add("Izba", -44.0, 32.6, -90)
    if style == "west":                             # лесопогрузка
        p.add("Lookout", 18.0, 14.0, 0)
        p.add("LogRamp", -3.0, 9.6, 0)
        p.add("HandCrane", 6.5, 8.0, 90)
        p.add("Barn", -4.0, 31.0, -90)
        for k in range(3):
            p.add("LogPile", -63.0 + 7.4 * (k - 1), 28.0 if k < 2 else 34.0, 0)
        p.add("Cart", 12.0, 28.0, 20)
    elif style == "south":                          # у моста: будка и почтовый двор
        p.add("SignalBox", -5.0, 9.4, -90)
        p.add("WaterTowerStone", 12.0, 11.0, 0)
        p.add("Barn", -4.0, 31.0, -90)
        p.add("Cart", -62.0, 29.0, 15)
        p.add("PictoBoard", -27.0, 9.0, -90)
    elif style == "border_small":                   # вторая сторона пропускного пункта
        p.add("OstrogTower", 14.0, 10.0, 180)
        p.add("TollBooth", -10.0, 10.0, -90)
        p.add("Barrier", -20.0, 15.0, 0)
        p.add("Barrack", -2.0, 30.0, -90)
        for k in range(21):
            p.add("Palisade", -66.0 + 4.0 * k, 41.0, 0)
    elif style == "harbour":                        # конечная: краны, таможня, рыбный ряд
        p.add("WaterTowerStone", 16.0, 11.0, 0)
        p.add("Crane", -6.0, 9.5, -90)
        p.add("Crane", 4.0, 9.5, -90)
        p.add("Warehouse", -50.0, 33.0, -90)
        p.add("TollBooth", -27.0, 10.0, 0)
        for k in range(4):
            p.add("Stall", -10.0 + 6.0 * k, 27.5, -90)
        for k in range(3):
            p.add("NetRack", -10.0 + 7.0 * k, 35.0, 10 * k)
    elif style == "meadow":                         # экспедиция к Осколку: тягачи, палатки, клетки с ячейками
        p.add("WaterTowerWood", 16.0, 11.0, 0)
        for k in range(3):
            p.add("SteamTractor", -9.0 + 9.0 * k, 28.0 + 2.0 * (k % 2), 70 + 12 * k)
        p.add("ExpeditionTent", -58.0, 31.0, -90)
        p.add("ExpeditionTent", -46.0, 31.0, -90)
        p.add("ExpeditionTent", -34.0, 31.0, -90)
        for k in range(4):
            p.add("VeinCrates", -10.0 + 4.4 * k, 8.5 + (k % 2) * 4.0, 25 * k)
        p.add("Tripod", 7.0, 35.5, 0)
        p.add("PictoBoard", -27.0, 9.0, -90)
    elif style == "castle":                         # пошлина барона у подножия замка
        p.add("WaterTowerWood", 16.0, 11.0, 0)
        p.add("TollBooth", -12.5, 12.0, 180)
        p.add("Barrier", -20.0, 15.0, 0)
        p.add("PictoBoard", -27.0, 9.0, -90)
        p.add("Cottage", -44.0, 32.0, -90)
        p.add("Cart", -6.0, 27.5, 12)
        p.add("Cart", 2.5, 28.5, -8)
        for u in (-26.0, -14.0):
            p.add("Banner", u, 18.0, 90)
        for k in range(18):
            if abs(-65.0 + 4.2 * k + 20.0) > 4.5:
                p.add("DryWall", -65.0 + 4.2 * k, 41.0, 0)
    elif style == "pristan":                        # грузовой двор у стен Пристани
        p.add("WaterTowerStone", 16.0, 11.0, 0)
        p.add("TallCrane", -5.0, 9.6, 180)
        p.add("TallCrane", 5.0, 9.6, 180)
        p.add("Warehouse", -50.0, 33.0, -90)
        p.add("TollBooth", -27.0, 10.0, 0)
        for k in range(4):
            p.add("VeinCrates", -14.0 + 5.0 * k, 28.0 + (k % 2) * 3.0, 25 * k)
    elif style == "shlyuz":                         # насосы держат осушенную полосу
        p.add("WaterTowerStone", 16.0, 11.0, 0)
        p.add("PumpHouse", -3.0, 33.0, -90)
        p.add("BrickHome", -46.0, 32.6, -90)
        p.add("PictoBoard", -27.0, 9.0, -90)
        for k in range(3):
            p.add("PeatStack", 12.0, 26.0 + 3.6 * k, 0)
    elif style == "most":                           # полустанок у моста
        p.add("WaterTowerStone", 16.0, 11.0, 0)
        p.add("SignalBox", -5.0, 9.4, -90)
        p.add("BrickHome", -46.0, 32.6, -90)
        p.add("HandCrane", 6.5, 8.0, 90)
        for k in range(4):
            p.add("PeatStack", -8.0 + 5.4 * k, 29.0, 0)
    p.stumps(-20, 25, 46, 70, 14 if style in ("west", "south", "border_small") else 0)
    return p


RENT = (3.4, 6.2, 8.0)                          # прокатный двор: полуглубина навеса, полуширина, площадка перед ним


def rent_yard(p):
    """Место прокатного двора у станции (docs/43): на ровной площадке, навес не на улице, выезд на улицу, ближе к выходу с перрона.

    Возвращает (u, v, yaw), навес смотрит по yaw. В items двор не входит: его ставит build_transport.py, посёлок при этом не пересобирается.
    """
    hx, hy, apron = RENT
    solid = [i for i in p.items if i[0] in SIZE]
    small = [i for i in p.items if i[0] not in SIZE]
    best = None

    def block(u, v, yaw, x0, x1):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        return [(u + x * c - y * s, v + x * s + y * c) for x, y in ((x1, hy), (x0, hy), (x0, -hy), (x1, -hy))]

    def clear(box):
        mid = (sum(q[0] for q in box) / 4, sum(q[1] for q in box) / 4)
        reach = math.dist(mid, box[0])
        if any(math.dist(mid, i[1:3]) < reach + math.hypot(*SIZE[i[0]]) + 1 and overlap(box, p.corners(i, 0.6)) for i in solid):
            return False
        return not any(math.dist(mid, i[1:3]) < reach + 3 and overlap(box, [(i[1] + a, i[2] + b) for a, b in ((2, 2), (-2, 2), (-2, -2), (2, -2))]) for i in small)

    for iu in range(-120, 90, 2):
        for iv in range(8, 84, 2):
            for yaw in (-90.0, 0.0, 180.0, 90.0):
                u, v = float(iu), float(iv)
                score = math.dist((u, v), (-20.0, 12.0)) + (0.0 if yaw == -90.0 else 4.0)
                if best and score >= best[0]:
                    continue
                shed, front = block(u, v, yaw, -hx, hx), block(u, v, yaw, hx, hx + apron)
                if min(q[1] for q in shed + front) < 7.0:
                    continue
                if any(min(segment_distance(q, pts) - half for pts, half, _ in p.pads) > -0.5 for q in shed + front):
                    continue
                if any(segment_distance(q, pts) < half + 0.4 for q in shed + [(u, v)] for pts, half in p.streets):
                    continue
                c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                score += 0.8 * min(max(0.0, segment_distance((u + r * c, v + r * s), pts) - half) for pts, half in p.streets for r in (hx + 3.0, hx + apron + 2.0))
                if (best is None or score < best[0]) and clear(shed) and clear(front):
                    best = (score, u, v, yaw)
    return best[1:] if best else None


BASIN = 170.0           # радиус гавани, м


def harbour(plan, houses):
    """D. Начало осей в середине гавани: u на восток, v от моря на берег. Набережная идёт по полукругу радиуса BASIN."""
    p, R = plan, BASIN

    def polar(g, r, side=0.0):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        return r * c - side * s, r * s + side * c

    def arc(r, a=0.0, b=180.0, step=7.5):
        n = max(1, round((b - a) / step))
        return [polar(a + (b - a) * k / n, r) for k in range(n + 1)]
    # Площадка под город, потом чаша гавани: у набережной земля обрывается в воду.
    p.pad(arc(R + 68, 4, 176), 66.0, 55.0)
    p.pad([(0, 0)], R - 4.0, 5.0)
    n = round(math.pi * R / 12.0)
    for k in range(n):
        g = 180.0 * (k + 0.5) / n
        p.add("Quay", *polar(g, R), g + 180)
    # Мол продолжает круг в море; вход в гавань с юга.
    for a, b in ((-62, 0), (180, 246)):
        m = round(math.radians(b - a) * R / 12.0)
        for k in range(m):
            g = a + (b - a) * (k + 0.5) / m
            p.add("Mole", *polar(g, R + 3), g + 180)
    p.add("Lighthouse", *polar(-60, R + 3), 120)
    for g in (36, 63, 117, 144):
        p.add("Pier", *polar(g, R - 20), g + 180)
        for side in (-1, 1):
            p.add("Boat", *polar(g, R - p.rng.uniform(14, 30), side * 4.6), g + 90 + p.rng.uniform(-8, 8))
    p.add("Ship", *polar(90, R - 14), 0)
    p.add("Ship", *polar(150, 70), 65)
    p.add("Ship", *polar(30, 60), -20)
    for g in (80, 101, 52):
        p.add("Crane", *polar(g, R + 5.2), g + 180)
    for g in (44, 70, 110, 134, 151):
        p.add("NetRack", *polar(g, R + 9), g + 90)
    radial = (45.0, 90.0, 135.0)
    rows = [R + 17.0, R + 57.0, R + 93.0]
    for front in rows:
        p.street(arc(front - 4.5, 8, 172), 3.6)
    for g in radial:
        p.street([polar(g, R + 12), polar(g, R + 122)], 3.2)
    p.street([polar(90, R + 120), polar(90, R + 150)], 3.2)
    services = [["Tavern", "Warehouse", "RaftOffice", "Store", "Tavern", "Warehouse"], ["Forge", "Infirmary", "Chapel", "Store"], []]
    deck = p.deck(houses, 0.16)
    for front, big in zip(rows, services):
        spans = list(zip((10.0,) + radial, radial + (170.0,)))
        for j, (a, b) in enumerate(spans):
            edge = math.degrees(4.6 / front)
            a, b, kinds = a + edge, b - edge, big[j::4]

            def need(k):
                return 2 * math.degrees(math.atan((max(SIZE[k][1], 4.5) + 1.6) / front))
            while deck and sum(map(need, kinds)) + need(deck[-1]) < b - a:
                kinds.append(deck.pop())
            p.rng.shuffle(kinds)
            space, g = (b - a - sum(map(need, kinds))) / (len(kinds) + 1), a
            for k in kinds:
                g += space
                mid = g + need(k) / 2
                p.add(k, *polar(mid, front + PORCH + 0.4 + SIZE[k][0]), mid + 180)
                g += need(k)
    for k in range(15):
        g = 12.0 + 156.0 * k / 14
        if min(abs(g - x) for x in radial) > 2.0:
            p.lamp(*polar(g, R + 10.6), g + 180)
            p.lamp(*polar(g, rows[1] - 1.2), g + 180)
    p.add("Well", *polar(90, R + 12.4, 6.0), 0)
    p.add("Contracts", *polar(90, R + 12.6, -6.4), 270)
    # Башня барона над городом.
    u, v = polar(66, R + 176)
    p.add("Keep", u, v, 246)
    p.pad([(u, v)], 22.0, 40.0)
    p.street([polar(90, R + 150), polar(78, R + 165), polar(66, R + 164)], 2.4)
    return p


def arc_row(p, front, spans, big, deck, gap=1.6, loose=True):
    """Фасады по дуге радиуса front лицом к середине. spans: отрезки между улицами, big: обязательные здания каждого отрезка, остальное добирается из deck."""
    def polar(g, r):
        return r * math.cos(math.radians(g)), r * math.sin(math.radians(g))

    def need(k):
        return 2 * math.degrees(math.atan((max(SIZE[k][1], 4.5) + gap) / front))
    for (a, b), kinds in zip(spans, big):
        kinds = list(kinds)
        while deck and sum(map(need, kinds)) + need(deck[-1]) < b - a:
            kinds.append(deck.pop())
        p.rng.shuffle(kinds)
        space, g = (b - a - sum(map(need, kinds))) / (len(kinds) + 1), a
        if space < 0:
            raise ValueError("дуга %.0f-%.0f мала" % (a, b))
        for k in kinds:
            g += space
            mid = g + need(k) / 2
            p.add(k, *polar(mid, front + PORCH + 0.4 + SIZE[k][0]), mid + 180)
            g += need(k)


SHORE = 58.0            # от середины Свечного торга до воды, м


def posad(plan, houses):
    """E. Посад паломников. Начало осей в середине Свечного торга: u вдоль берега, v от озера вглубь. К острову, в сторону -v, уходит гать."""
    p = plan

    def polar(g, r, side=0.0):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        return r * c - side * s, r * s + side * c

    def arc(r, a, b):
        n = max(1, round(r * math.radians(b - a) / 8.0))
        return [polar(a + (b - a) * k / n, r) for k in range(n + 1)]
    p.pad([(-150, 76), (120, 76)], 120.0, 16.0)
    p.pad([(-70, 110), (70, 110)], 96.0, 24.0)
    p.pad([(-230, 10), (-160, 10)], 54.0, 16.0)
    p.street([(-190, -38), (150, -38)], 4.2)                                # набережная
    p.street([(0, 0), (0.1, 0)], 12.0)
    p.street([(0, -SHORE), (0, 0)], 4.2)
    radial = (45.0, 90.0, 135.0)
    # Свечной торг: три дуги прилавков, покупатель идёт между дугами.
    shops = 0
    for n, r in enumerate((22.0, 34.0, 46.0)):
        count = int(math.radians(164) * r / 4.6)
        for k in range(count + 1):
            g = 8 + 164.0 * k / count
            if min(abs(g - x) for x in radial) * math.radians(1) * r > 4.4:
                real = n == 0 and abs(abs(g - 90) - 27) < 5.5 and shops < 4
                shops += real
                p.add("CandleShop" if real else "CandleStall", *polar(g, r), g + 180)
        p.streets.append((arc(r - 5.0, 6, 174), 2.8))
    p.add("Well", 0.0, 0.0, 0)
    p.add("Contracts", -9.5, 2.0, 0)
    for k in range(8):
        g = 22.5 + 45 * k
        p.add("Brazier", *polar(g, 12.5), g)
    # Гостинцы полукольцом, за ними дома посада.
    for g in radial:
        p.street([polar(g, 12), polar(g, 194)], 3.4)
    p.street(arc(66.0, 6, 174), 7.0)
    p.street(arc(77.0, 6, 174), 3.0)
    spans = [(a + 3.4, b - 3.4) for a, b in zip((2.0,) + radial, radial + (178.0,))]
    arc_row(p, 82.0, spans, (["Tavern", "GuestHouse"], ["Hostel", "Store"], ["Hostel", "GuestHouse"], ["Tavern", "GuestHouse"]), [])
    p.street(arc(115.0, 14, 166), 3.6)
    deck = p.deck(houses, 0.2) + ["GuestHouse"] * 6
    p.rng.shuffle(deck)
    outer = [(a + 2.9, b - 2.9) for a, b in zip((15.0,) + radial, radial + (165.0,))]
    arc_row(p, 120.0, outer, (["Forge"], ["Infirmary"], ["Warehouse"], ["GuestHouse"]), deck)
    p.street(arc(148.0, 20, 160), 3.2)
    arc_row(p, 153.0, [(a + 2.2, b - 2.2) for a, b in zip((20.0,) + radial, radial + (160.0,))], ([], [], [], []), deck)
    p.street(arc(176.0, 28, 152), 3.0)
    arc_row(p, 181.0, [(a + 1.8, b - 1.8) for a, b in zip((28.0,) + radial, radial + (152.0,))], ([], [], [], []), deck)
    for k in range(13):
        g = 12 + 13.0 * k
        if min(abs(g - x) for x in radial) > 3:
            p.lamp(*polar(g, 54.6), g + 180)
        if 20 < g < 160 and min(abs(g - x) for x in radial) > 2:
            p.lamp(*polar(g, 111.0), g)
    for k in range(14):
        p.add("Brazier", -180 + 25.0 * k, -44.0, 0)
        if k % 2:
            p.lamps.append((-180 + 25.0 * k, -44.0, 1.6))
    # Обитель Синода: белая стена с башнями, внутри церковь, кельи и чёрный шпиль с Печатью.
    u0, u1, v0, v1 = 146.0, 238.0, -30.0, 42.0
    corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for k, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        p.add("WhiteTower", *a, 0)
        length, yaw = math.dist(a, b), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        n = round((length - 8.0) / 6.0)
        for i in range(n):
            t = (4.0 + (i + 0.5) * (length - 8.0) / n) / length
            at = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if k != 3 or abs(at[1] - 6.0) > 9.5:
                p.add("WhiteWall", *at, yaw)
    p.add("WhiteGate", u0, 6.0, 180)
    p.street([(62, -38), (112, 6), (u0 + 2, 6.0)], 3.2)
    p.street([(u0, 6.0), (u0 + 30, 6.0)], 3.2)
    p.add("Chapel", u0 + 48.0, 6.0, 180)
    p.add("SealTower", u0 + 74.0, 6.0, 180)
    p.add("Cells", u0 + 32.0, v1 - 8.5, -90)
    p.add("Cells", u0 + 32.0, v0 + 8.5, 90)
    p.add("Cells", u0 + 66.0, v1 - 8.5, -90)
    for k in range(4):
        p.add("Beds", u0 + 56.0 + 8.0 * k, v0 + 8.0, 0)
    for s in (-1, 1):
        p.lamp(u0 - 5.0, 6.0 + 9.4 * s, 180)
        p.lamp(u0 + 18.0, 6.0 + 5.6 * s, -90 * s)
    p.pad([(u0 + 18, 6), (u1 - 18, 6)], 48.0, 30.0)
    # Табор паломников: палатки неровными рядами вокруг костров.
    p.street([(-62, -38), (-132, 24), (-262, 24)], 2.6)
    for i in range(5):
        for j in range(3):
            cu, cv = -152.0 - 24.0 * i, (-16.0, 7.0, 41.0)[j] + (i % 2) * 2.5
            p.add("Campfire", cu, cv, 0)
            p.lamps.append((cu, cv, 0.9))
            for k in range(5):
                g = 72.0 * k + p.rng.uniform(-9, 9) + 20 * i
                u, v = cu + 7.6 * math.cos(math.radians(g)), cv + 7.6 * math.sin(math.radians(g))
                if p.free(u, v, 0.1) or p.free(u, v, -1.0):
                    p.add(p.rng.choice(("TentCone", "TentCone", "TentRidge")), u, v, g + 180)
    for k in range(6):
        p.add("Banner", -140.0 - 22.0 * k, 27.8, 90)
    return p


def ostrog(plan):
    """F. Фронтовой острог: u вдоль фронта, v в тыл. Окопы и колья лежат со стороны -v, к нейтральной полосе."""
    p, hu, hv = plan, 40.0, 30.0
    p.pad([(-14, 0), (14, 0)], 46.0, 40.0)
    corners = [(-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv)]
    for k, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        p.add("OstrogTower", *a, 45 + 90 * k + 180)
        n, yaw = round((math.dist(a, b) - 6.0) / 4.0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for i in range(n):
            t = (3.0 + (i + 0.5) * (math.dist(a, b) - 6.0) / n) / math.dist(a, b)
            at = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if k % 2 or abs(at[0]) > 4.9:
                p.add("Palisade", *at, yaw)
    for v, yaw in ((-hv, -90), (hv, 90)):
        p.gates.append(yaw)
        p.add("Gate", 0.0, v, yaw)
        for s in (-1, 1):
            p.lamp(5.4 * s, v + math.copysign(3.4, v), 0)
    p.street([(0, -hv - 12), (0, hv + 30)], 3.2)
    p.street([(0, 0), (0.1, 0)], 11.0)
    p.add("Barrack", -26.0, 17.0, -90)
    p.add("Barrack", 26.0, 17.0, -90)
    p.add("Barrack", -27.0, -18.0, 90)
    p.add("Store", 24.0, -14.0, 180)
    p.add("Well", -7.5, 0.0, 0)
    p.add("Contracts", 8.0, 5.0, 180)
    p.add("Campfire", 7.0, -6.0, 0)
    p.lamps.append((7.0, -6.0, 0.9))
    for s in (-1, 1):
        p.add("Banner", 6.4 * s, -hv - 5.0, 0)
        p.add("Banner", 11.5 * s, 12.0, 0)
    # Окопы зигзагом: две линии с проходом у тракта, между ними колья.
    for v0, reach in ((-58.0, 96.0), (-88.0, 120.0)):
        for s in (-1, 1):
            u, v, turn = 7.0 * s, v0, 1
            while abs(u) < reach:
                a, b = (u, v), (u + 16.0 * s, v + 7.0 * turn)
                yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                for i in range(4):
                    t = (i + 0.5) / 4
                    p.add("Revetment", a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, yaw + (180 if s < 0 else 0))
                u, v, turn = b[0], b[1], -turn
    for v0 in (-72.0, -103.0):
        for k in range(-13, 14):
            if abs(k) > 1 and p.rng.random() < 0.8:
                p.add("Stakes", 8.0 * k + p.rng.uniform(-1.5, 1.5), v0 + p.rng.uniform(-2.5, 2.5), p.rng.uniform(-14, 14))
    p.clear.append(([(-95, -78), (95, -78)], 36.0))
    p.add("SiegeTower", -52.0, -122.0, 90)
    p.add("SiegeTower", 64.0, -128.0, 100)
    p.add("VeinRoots", 30.0, -74.0, 20)
    p.street([(0, -42), (0, -140)], 2.6)
    for k in range(9):
        g, r = 40.0 * k, 11.5
        p.add(("TentRidge", "TentCone")[k % 2], -58.0 + r * math.cos(math.radians(g)), 34.0 + r * math.sin(math.radians(g)), g + 180)
    p.add("Campfire", -58.0, 34.0, 0)
    p.lamps.append((-58.0, 34.0, 0.9))
    p.pad([(-58.0, 34.0)], 17.0, 20.0)
    return p


def wall_ring(p, corners, kind, step, tower, gates, reach=4.2):
    """Стена по углам секциями step метров. gates: {номер стороны: полуширина проёма в середине}."""
    for k, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        p.add(tower, *a, 45 + 90 * k + 180)
        length, yaw = math.dist(a, b), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        parts = [(reach, length - reach)] if k not in gates else [(reach, length / 2 - gates[k]), (length / 2 + gates[k], length - reach)]
        for lo, hi in parts:
            n = math.ceil((hi - lo) / step - 0.05)
            for i in range(n):
                t = (lo + (i + 0.5) * (hi - lo) / n) / length
                p.add(kind, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, yaw)


def castle(plan):
    """H. Замок: ворота со стороны -v, к дороге. Донжон в глубине двора."""
    p, hu, hv = plan, 45.0, 38.0
    p.pad([(-10, -4), (10, -4)], 64.0, 55.0)
    wall_ring(p, [(-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv)], "StoneWall", 6.0, "StoneTower", {0: 8.8})
    p.add("StoneGate", 0.0, -hv, -90)
    p.gates.append(-90)
    p.street([(0, -62), (0, -6)], 3.2)
    p.street([(0, -2), (0.1, -2)], 12.0)
    p.add("Keep", 0.0, 23.0, -90)
    p.add("Chapel", -28.0, 20.0, -90)
    p.add("Barrack", 31.0, 18.0, 180)
    p.add("Forge", -28.0, -17.0, 0)
    p.add("Store", 28.0, -16.0, 180)
    p.add("Well", -7.0, -1.0, 0)
    p.add("Contracts", 8.5, 3.0, 180)
    p.add("LicenceDesk", -9.0, 6.5, -60)
    for s in (-1, 1):
        p.add("Banner", 7.0 * s, -hv - 6.5, 0)
        p.add("Banner", 9.6 * s, 11.0, 0)
        p.lamp(5.6 * s, -hv - 9.0, 90)
        p.lamp(10.5 * s, -10.5, 90)
    # Пошлина барона: шлагбаум и сторожка перед воротами, обозы ждут.
    p.add("Barrier", 0.0, -54.0, 0)
    p.add("Cabin", 11.0, -54.0, 180)
    for k in range(3):
        p.add("Cart", -8.0 - 7.0 * k, -52.0 + 1.5 * (k % 2), 90 + p.rng.uniform(-12, 12))
    p.add("VeinCrates", -12.0, -45.5, 20)
    # Жилы стекают по скале из-под стен.
    for u, g in ((-30, 100), (-12, 84), (14, 94), (33, 78)):
        for k in range(6):
            a = math.radians(g)
            p.add("VeinRun", u + (hv * 0 + 8.0 * k) * math.cos(a), hv + 3.0 + 8.0 * k * math.sin(a), g)
    return p


def sprout(plan, what):
    """I. Пятно прорастания: Осколок в начале осей (его ставят ориентиры), дорога подходит со стороны +u."""
    p = plan

    def polar(g, r):
        return r * math.cos(math.radians(g)), r * math.sin(math.radians(g))
    p.pad([(0, 0)], 66.0, 40.0)
    p.add("Shard", 0.0, 0.0, 0)
    rays = [22.5 + 45 * k for k in range(8)]
    for n, g in enumerate(rays):
        cut = 26.0 if n % 2 else 33.0
        p.add("VeinCut", *polar(g, cut), g + 90)
        for r in (17.0, 25.0, 33.0, 41.0, 49.0, 57.0, 65.0):
            if abs(r - cut) > 5.5 or r > 45:
                p.add("VeinRun", *polar(g + p.rng.uniform(-1, 1), r), g)
    n = 54
    for k in range(n):                                   # латунная ограда с проходом к дороге
        g = 360.0 * (k + 0.5) / n
        if min(g, 360 - g) > 6:
            p.add("BrassFence", *polar(g, 54.0), g + 90)
    p.street([(22, 0), (96, 0)], 2.8)
    for s in (-1, 1):
        p.lamp(58.0, 7.0 * s, -90 * s)
    for k in range(6):
        p.add("Debris", *polar(60.0 * k + 8, 44.0 + 5 * (k % 2)), 70 * k)
    if what == "village":
        for k in range(16):
            g = 22.5 * k
            if k:
                p.add("RuinHouse", *polar(g, 42.5), g + 180)
        p.add("Well", 12.0, -14.5, 0)
        p.add("Cart", 17.5, 7.0, 30)
    for k in range(5):
        g = 72.0 * k + 36
        p.add("Tripod", *polar(g, 21.5 if k != 2 else 23.0), g)
    # Снаружи ограды экспедиция: контора Синода или палатки учёных.
    p.pad([(86, 26)], 26.0, 24.0)
    if what == "synod":
        p.add("Chapel", 84.0, 22.0, -90)
        p.add("LicenceDesk", 70.5, 10.5, -90)
    else:
        p.add("ExpeditionTent", 78.0, 15.0, -90)
        p.add("ExpeditionTent", 92.0, 15.0, -90)
        if what == "village":
            p.add("LicenceDesk", 70.5, 10.5, -90)
    p.add("Campfire", 66.5, 22.0, 0)
    p.lamps.append((66.5, 22.0, 0.9))
    for k in range(3):
        p.add("VeinCrates", 67.5 + 5.0 * k, -7.5, 15 * k)
    p.add("Cart", 84.0, -8.0, 8)
    return p


def carvers(plan):
    """J. Лагерь Резчиков в дубраве: без огней снаружи, стол с поддельными лицензиями."""
    p = plan
    p.pad([(0, 0)], 22.0, 20.0)
    for k, g in enumerate((20, 75, 130, 185, 240)):
        p.add("TentRidge" if k % 2 else "ExpeditionTent", 13.0 * math.cos(math.radians(g)), 13.0 * math.sin(math.radians(g)), g + 180)
    p.add("Campfire", 0.0, 0.0, 0)
    p.lamps.append((0.0, 0.0, 0.9))
    p.add("Still", -3.0, -5.5, 0)
    p.add("ForgerDesk", 5.0, -5.0, 130)
    p.add("VeinCrates", 1.0, -9.5, 10)
    p.add("VeinCut", 8.5, -15.0, 20)
    p.add("VeinCut", -8.0, -17.5, -30)
    for k in range(3):
        p.add("VeinRun", 14.0 + 7.5 * k, -18.0 - 2.0 * k, -15)
    p.street([(6, 0.0), (34, 0)], 1.8)
    return p


def croft(plan):
    """K. Заимка пастухов: дом, стога, стенки сухой кладки (ref-54)."""
    p = plan
    p.pad([(0, 0)], 24.0, 26.0)
    p.add("Cottage", 0.0, 0.0, 0)
    p.add("Lookout", -15.0, 6.0, 0)
    p.add("Well", 11.0, 8.0, 0)
    for k in range(7):
        p.add("Haystack", 20.0 + 7.5 * (k % 4), -16.0 - 8.0 * (k // 4) + (k % 2) * 2.0, 50 * k)
    for (a, b), gap in ((((-30, -28), (54, -28)), 0.5), (((54, -28), (54, 24)), None), (((54, 24), (-30, 24)), None), (((-30, 24), (-30, -28)), 0.35), (((10, -28), (4, -70)), None), (((54, 24), (84, 52)), None)):
        n = round(math.dist(a, b) / 4.0)
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for k in range(n):
            t = (k + 0.5) / n
            if gap is None or abs(t - gap) * n > 1.1:
                p.add("DryWall", a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, yaw)
    p.lamp(6.5, 4.0, 0)
    return p


def fortress(plan):
    """L. Озёрный оплот: замок, ворота со стороны -v от воды, за стеной спуск к пристани (ref-67)."""
    p = castle(plan)
    p.items = [i for i in p.items if i[0] != "VeinRun"]
    p.street([(58, -20), (58, 60)], 2.6)
    p.street([(58, 60), (20, 92)], 2.6)
    for s in (-1, 1):
        for k in range(4):
            p.add("Stakes", s * (20.0 + 8.0 * k), -70.0 - 2.0 * (k % 2), 0)
    return p


def mouth(plan):
    """M. Устье туннеля-Жилы: u наружу из склона, портал в начале осей. Вторая площадка врезана в склон."""
    p = plan
    p.pad([(26, 0)], 27.0, 22.0)
    p.pad([(-9, 0), (12, 0)], 8.0, 9.0)
    p.add("VeinPortal", 0.0, 0.0, 0)
    p.add("PulseStop", 16.0, -3.6, 180)
    p.add("Cabin", 21.0, 14.0, -90)
    p.add("Barrier", 30.0, 0.0, 0)
    p.add("Lookout", 34.0, 13.0, 0)
    for k in range(3):
        p.add("OreCart", 22.0 + 6.3 * k, -9.0, 0)
    p.add("VeinCrates", 17.0, -14.5, 10)
    p.add("Cart", 33.0, -15.0, 20)
    p.add("Campfire", 27.5, 8.0, 0)
    p.lamps.append((27.5, 8.0, 0.9))
    for s in (-1, 1):
        p.lamp(13.0, 6.5 * s, -90 * s)
        p.lamp(36.0, 5.0 * s, -90 * s)
    p.street([(12, 0), (52, 0)], 2.8)
    return p


def veinbridge(plan):
    """N. Мост-Жила: u вдоль моста, поперёк прорезано ущелье. Дно у концов поднимается до земли: оттуда можно выйти."""
    p = plan
    p.pad([(-66, 0), (66, 0)], 46.0, 40.0)
    p.pads.append(([(0, -190), (0, -90), (0, 90), (0, 190)], 11.0, 17.0))
    p.add("VeinBridge", 0.0, 0.0, 0)
    for s in (-1, 1):
        p.add("StoneGate", 46.0 * s, 0.0, 0 if s > 0 else 180)
        p.add("Banner", 54.0 * s, 8.0, 0)
        p.lamp(55.0 * s, -5.5, 90)
        p.lamp(55.0 * s, 5.5, -90)
        p.street([(37 * s, 0), (104 * s, 0)], 2.8)
    p.add("Cabin", 63.0, 12.0, -90)
    p.add("Cottage", -70.0, 17.0, -90)
    p.add("Cart", 68.0, -8.0, 5)
    p.add("Cart", 75.0, -8.5, -4)
    for v, g in ((-22.0, 70), (24.0, 110)):             # на дне режут ту же Жилу
        p.add("VeinCut", 2.0, v, g)
    for k in range(9):
        p.add("VeinRun", p.rng.uniform(-3, 3), -78.0 + 8.0 * k + (90 if k > 4 else 0), 90 + p.rng.uniform(-8, 8))
    return p


def inn(plan):
    """O. Ворота тракта: начало осей на дороге, u вдоль неё. Гостиный двор, лавка свечей, огни вдоль обочин (ref-72)."""
    p = plan
    p.pad([(-14, 0), (20, 0)], 36.0, 30.0)
    p.street([(-50, 0), (56, 0)], 3.4)
    p.add("PilgrimArch", -24.0, 0.0, 0)
    p.add("Hostel" if "Hostel" in SIZE else "GuestHouse", 13.0, 20.0, -90)
    p.add("GuestHouse", 8.0, -14.5, 90)
    p.add("Chapel", -14.0, 20.0, -90)
    p.add("CandleShop", -13.0, -8.0, 90)
    p.add("Well", 27.0, -10.0, 0)
    p.add("Contracts", 24.5, 7.0, -90)
    for k in range(2):
        p.add("Cart", 30.0 + 7.0 * k, 9.0, 6 * k)
    for k in range(5):
        for s in (-1, 1):
            if abs(-40.0 + 20.0 * k + 24.0) > 5:
                p.lamp(-40.0 + 20.0 * k, 4.9 * s, -90 * s)
    return p


def terraces(plan, houses):
    """Q. Стужень: начало осей на урезе фьорда, v вглубь. Уступы по 38 м, между ними склон 7 м на 12 м (docs/17 §2.1 A)."""
    p, wide = plan, 112.0
    stairs = (-58.0, 0.0, 58.0)
    deck = p.deck(houses)
    # Что стоит на уступах кроме домов: порт, торг, Цеховая гора, жильё, верх с молельней и канаткой.
    big = [["Warehouse", "Warehouse", "Tavern"], ["Store", "Hostel", "Infirmary", "Forge"], ["GuildHall", "GuildHall", "GuildHall", "GuildHall"],
           ["Forge", "Hostel"], ["Chapel"]]
    for k in range(TERRACES):
        v0 = 14.0 + TERRACE_STEP * k
        p.pad([(-wide, v0 + 19), (wide, v0 + 19)], 19.0, TERRACE_RUN)
        p.street([(-wide - 8, v0 + 4.5), (wide + 8, v0 + 4.5)], 3.6)
        row, share = list(big[k]), math.ceil(len(deck) / (TERRACES - k))
        mine, deck = deck[:share], deck[share:]
        for n, kind in enumerate(mine):
            row.insert(min(len(row), 1 + 2 * n), kind)
        edge, left = -wide - 4.0, []
        for kind in row:
            hv = SIZE[kind][1]
            while any(abs(edge + hv - x) < hv + r for x, r in ([(x, 4.4) for x in stairs] if k < TERRACES - 1 else [(88.0, 10.0)])):
                edge += 0.5
            if edge + 2 * hv > wide + 6:
                left.append(kind)
                continue
            p.add(kind, edge + hv, v0 + 10.4 + SIZE[kind][0] + (2.0 if kind in HOUSES else 0.0), -90)
            edge += 2 * hv + 1.6
        deck = left + deck if k < TERRACES - 1 else deck
        for n in range(9):
            u = -100.0 + 25.0 * n
            if min(abs(u - x) for x in stairs) > 4:
                p.lamp(u, v0 + 0.9, 90)
        if k < TERRACES - 1:
            for x in stairs:
                p.add("TerraceStair" if x != 58.0 else "Funicular", x, v0 + 38 + TERRACE_RUN / 2, 90)
                p.street([(x, v0 + 6), (x, v0 + 38)], 2.6)
    p.add("Well", 30.0, 70.0, 0)
    p.add("Contracts", 8.0, 72.0, -90)
    p.add("CableStation", 88.0, 14.0 + TERRACE_STEP * 4 + 22.0, p.cable)
    p.street([(88, 218), (88, 228)], 2.4)
    for u in (-84.0, -42.0, 0.0, 42.0, 84.0):
        p.add("Jetty", u, 4.0, -90)
        for s in (-1, 1):
            p.add("Boat", u + 4.4 * s, -2.0 + 3 * s, 90 + p.rng.uniform(-8, 8))
    p.add("Crane", 21.0, 19.0, -90)
    return p


def barony(plan, houses):
    """R. Еловый Торг: замок, перед ним ярмарочное поле, слобода срубов по обе стороны (ref-60)."""
    p = castle(plan)
    p.items = [i for i in p.items if i[0] not in ("VeinRun", "LicenceDesk")]
    deck, street = p.deck(houses), -74.0
    n = len(deck) // 2
    right = p.row(deck[:n], 36.0, 1, street - 4.6, -1)
    left = p.row(deck[n:], -36.0, -1, street - 4.6, -1)
    p.pad([(left + 24, street - 14), (right - 24, street - 14)], 32.0, 30.0)
    p.street([(left, street), (right, street)], 3.4)
    p.market(0.0, -101.0, 3)
    p.street([(0, -62), (0, -94)], 3.0)
    p.pad([(-18, -132), (18, -132)], 27.0, 24.0)
    p.add("Tavern", -20.0, -138.0, 90)
    p.add("Infirmary", 18.0, -136.0, 90)
    p.log_yard(right + 26.0, street - 6.0)
    p.pad([(right + 26.0, street - 6.0)], 20.0, 14.0)
    for k in range(8):
        a = math.radians(200 + 20 * k)
        p.add("TentCone" if k % 2 else "TentRidge", 50.0 * math.cos(a), -152.0 + 26.0 * math.sin(a), math.degrees(a) + 180)
    for k in range(math.ceil(left / 28), int(right // 28)):
        if abs(28 * k) > 12:
            p.lamp(28.0 * k, street + 4.4, -90)
    return p


def galleries(plan):
    """S. Посёлок «Краба»: карьер в начале осей, кольцо галерей, лестницы наружу, рудный двор (docs/17 §2.4 A)."""
    p = plan

    def polar(g, r):
        return r * math.cos(math.radians(g)), r * math.sin(math.radians(g))
    p.pad([(0, 0)], 62.0, 45.0)
    p.pad([(0, 0)], 9.0, 16.0)
    p.add("Crab", 0.0, 0.0, 20)
    goods = {1: "DeckTavern", 4: "DeckStore", 7: "DeckContracts", 10: "DeckBench", 13: "DeckInfirmary", 16: ""}
    for k in range(GALLERIES):
        g = 360.0 * k / GALLERIES
        p.add("GalleryOpen" if k in goods else "GalleryHouse", *polar(g, GALLERY_R), g)
        if k in goods:
            p.lamps.append((*polar(g, GALLERY_R), DECK + 2.6))
            if goods[k]:
                p.add(goods[k], *polar(g + 5.5, GALLERY_R + 3.2), g + 180)
        if k in (1, 7, 13):
            p.add("GalleryStair", *polar(g, GALLERY_R + 6.0), g)
    p.add("Siren", *polar(160, 52), 0)
    p.add("TideCentre", 0.0, 0.0, 0)
    for k in range(6):
        p.add("OreCart", 48.0 + 6.2 * (k % 3), -17.0 - 4.0 * (k // 3), 0)
    for k in range(3):
        p.add("VeinCrates", 52.0 + 5.0 * k, -28.0, 12 * k)
        p.add("Cart", 46.0 + 7.0 * k, 33.0, 10 * k)
    for k in range(6):
        p.add("AshGlass", *polar(60 * k + 35, 84.0 + 14 * (k % 2)), 50 * k)
    for k in range(5):
        p.add("VeinRun", *polar(72 * k + 10, 19.0), 72 * k + 10)
    p.add("VeinCut", *polar(95, 22.0), 5)
    p.add("VeinCut", *polar(275, 22.0), 185)
    p.street([(52, 18), (96, 30)], 3.0)
    return p


def serai(plan):
    """T. Караван-сарай: двор 60 x 60 м, ворота со стороны -v, внутри ряды и гостиный двор (docs/17 §2.4 B)."""
    p, h = plan, 33.0
    p.pad([(0, -8), (0.1, -8)], 58.0, 40.0)
    wall_ring(p, [(-h, -h), (h, -h), (h, h), (-h, h)], "StoneWall", 6.0, "StoneTower", {0: 8.8})
    p.add("StoneGate", 0.0, -h, -90)
    p.gates.append(-90)
    p.street([(0, -58), (0, -4)], 3.2)
    p.add("Well", 0.0, 2.0, 0)
    p.add("Tavern", -11.0, 16.0, -90)
    p.add("Hostel", 17.6, 16.0, -90)
    for s in (-1, 1):
        for k in range(4):
            p.add("Stall", s * 25.0, -19.0 + 6.4 * k, 180 if s > 0 else 0)
        p.lamp(5.4 * s, -h - 8.0, 90)
        p.lamp(9.0 * s, -8.0, 90)
        for k in range(3):
            p.add("TentCone" if k % 2 else "TentRidge", s * (16.0 + 9.0 * k), -h - 17.0, 90)
    p.add("Contracts", -6.5, 1.0, 0)
    for k in range(4):
        p.add("Cart", -12.0 + 8.0 * k, -14.0, 80 + 9 * k)
    p.add("VeinCrates", 13.0, -20.0, 15)
    return p


def greatcamp(plan):
    """U. Лагерь у Великого Осколка: Осколок в начале осей (его ставят ориентиры), кольцо жаровен, молельня в 130 м (ref-63)."""
    p = plan

    def polar(g, r):
        return r * math.cos(math.radians(g)), r * math.sin(math.radians(g))
    p.add("Shard", 0.0, 0.0, 0)
    for k in range(30):
        p.add("Brazier", *polar(12.0 * k + 6, 78.0), 0)
    for k in range(6):
        p.add("VeinCut", *polar(60.0 * k + 30, 62.0), 60.0 * k + 120)
    p.pad([(128, 0)], 32.0, 34.0)
    p.street([(84, 0), (164, 0)], 2.8)
    p.add("Chapel", 128.0, 18.0, -90)
    p.add("LicenceDesk", 112.0, 6.0, -90)
    for k in range(4):
        p.add("ExpeditionTent" if k % 2 else "TentRidge", 112.0 + 10.5 * k, -13.0, 90)
    p.add("Campfire", 125.0, -5.8, 0)
    p.lamps.append((125.0, -5.8, 0.9))
    p.add("LogPile", 151.0, 10.0, 0)
    for u in (96.0, 144.0):
        for s in (-1, 1):
            p.lamp(u, 4.6 * s, -90 * s)
    return p


def ridge(plan):
    """V. Станция канатки за хребтом: трос уходит вдоль +u (ref-59)."""
    p = plan
    p.pad([(-14, 2)], 38.0, 30.0)
    p.add("CableStation", 4.0, 0.0, p.cable)
    p.add("Hostel", -26.0, 14.0, -90)
    p.add("Cottage", -8.0, 20.0, -90)
    p.add("Lookout", 6.0, -15.0, 0)
    p.add("LogPile", -8.0, -14.0, 0)
    p.add("Cart", -16.0, -12.0, 15)
    p.add("Well", -20.0, -3.0, 0)
    p.street([(-46, 0), (-6, 0)], 2.8)
    for u in (-30, -10):
        p.lamp(u, -4.8, 90)
    return p


def mill(plan):
    """P. Водяная мельница на ручье: начало осей на оси реки, v от воды на берег (ref-69)."""
    p = plan
    p.pad([(-6, 36), (14, 36)], 17.0, 3.0)
    p.add("WaterMill", 0.0, 22.5, 180 if p.flip > 0 else 0)
    p.add("Cottage", 16.0, 42.0, -90)
    p.add("Cart", -12.0, 40.0, 20)
    p.add("LogPile", -13.0, 47.0, 0)
    p.add("Haystack", 2.0, 49.0, 0)
    p.lamp(6.5, 36.0, -90)
    p.street([(-8, 36), (0, 74)], 2.2)
    return p


def fishers(plan):
    """G. Рыбацкая слободка: начало осей на урезе воды, v вглубь берега."""
    p = plan
    deck = ["Izba", "Cabin", "IzbaShut", "House", "Izba", "Cabin"]
    p.row(deck[:3], 6.0, 1, 34.6, 1)
    p.row(deck[3:], -6.0, -1, 34.6, 1)
    p.pad([(-48, 40), (48, 40)], 30.0, 20.0)
    p.street([(-76, 30), (76, 30)], 3.2)
    p.street([(0, 4), (0, 74)], 2.4)
    p.add("Well", 12.0, 22.0, 0)
    p.add("Lookout", -14.0, 20.0, 0)
    p.add("Store", 0.0, 84.0, -90)
    p.pad([(0, 84)], 14.0, 16.0)
    for u in (-44.0, 0.0, 44.0):
        p.add("Jetty", u, -2.0, -90)
        for s in (-1, 1):
            p.add("Boat", u + 4.2 * s, -7.0 + 3 * s, 90 + p.rng.uniform(-10, 10))
    for k in range(6):
        p.add("NetRack", -62.0 + 9.5 * k + (36 if k > 2 else 0), 18.0, p.rng.uniform(-12, 12))
    for k in range(4):
        p.add("Rack", 26.0 + 8.0 * k, 24.0, 0)
    for k in range(120):
        u = p.rng.uniform(-150, 150)
        if min(abs(u - x) for x in (-44, 0, 44)) > 8:
            p.add("Reeds", u, p.rng.uniform(-12, 3), p.rng.uniform(0, 360))
    for u in (-50, -24, 24, 50):
        p.lamp(u, 26.6, 90)
    return p


def watch(plan):
    """Сторожевая вышка: сторожка, сигнальный огонь."""
    p = plan
    p.pad([(0, 0)], 17.0, 20.0)
    p.add("Lookout", 6.0, -4.0, 0)
    p.add("Cabin", -7.0, 4.0, -60)
    p.add("Brazier", 2.0, 7.0, 0)
    p.lamps.append((2.0, 7.0, 1.6))
    p.add("LogPile", -2.0, -9.0, 20)
    return p


def toll(plan):
    """Застава: начало осей на тракте, u вдоль него."""
    p = plan
    p.pad([(0, 0)], 24.0, 22.0)
    p.street([(-24, 0), (24, 0)], 3.4)
    p.add("Barrier", 0, 0, 90)
    p.add("Cabin", -8.0, 11.0, -90)
    p.add("Lookout", 9.0, 11.0, 0)
    p.add("LogPile", -17.0, 11.0, 90)
    p.add("Cart", 14.0, -7.0, 12)
    for u in (-5, 5):
        p.lamp(u, -5.2, 90)
    return p


def shrine(plan):
    """Осколок в кольце огней, молельня Синода рядом, тропа на юг."""
    plan.holy_place(0.0, 0.0, 90, True, 30.0)
    return plan


def choose(rank, station_m, river_m):
    """Какой образец подходит месту: станция рядом, берег рядом или хутор."""
    if station_m < 250:
        return "station" if rank >= 2 else "halt"
    return "river" if rank >= 2 and river_m < 550 else "ring"


def draw_svg(plans, path):
    """Чертёж для просмотра: каждый посёлок в своих осях, 2 пикселя на метр."""
    colors = {"Fence": "#9a7b4f", "Palisade": "#5b4226", "Gate": "#d08020", "LampPost": "#ffb000", "Stump": "#c8b090", "Kiln": "#c04020",
              "ShardEgg": "#10b0c0", "Brazier": "#ff8030", "Well": "#3060d0", "Beds": "#70a050", "Chapel": "#404060", "Bridge": "#907050", "Quay": "#888", "Mole": "#555", "Ship": "#822", "Keep": "#666"}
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
                if it[0] in BUILT:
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
