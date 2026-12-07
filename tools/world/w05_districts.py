#!/usr/bin/env python3
"""Районы провинции W05 (docs/41 §5.2). Названия рабочие: в каноне их пока нет.

  python tools/world/w05_districts.py            проверить районы
  python tools/world/w05_districts.py out.ppm    вдобавок раскрасить карту по районам

Район задан опорными точками в пикселях карты W05. Место относится к тому району, чья точка ближе всего: так у районов
нет ни щелей, ни наложений. Чтобы сдвинуть границу, добавьте или передвиньте точку. Так же считает AHoeDistrictMap в игре.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import province_w05 as w05  # noqa: E402

DISTRICTS = [   # (код, название, чем известен, точки)
    ("borpassazh", "Бор-Пассаж", "узел железных дорог", [(470, 395), (505, 430), (455, 440), (545, 420)]),
    ("shard_wood", "Осколочная чаща", "глухой лес у Осколка", [(50, 310), (90, 350), (50, 420), (100, 450), (150, 400), (200, 385), (70, 500), (130, 290)]),
    ("black_pits", "Чёрные ямы", "смоляные ямы", [(185, 300), (165, 325), (205, 285)]),
    ("west_gate", "Западная застава", "рельсы к границе провинции", [(75, 590), (130, 570), (190, 530), (250, 515), (205, 590)]),
    ("seven_streams", "Семиречье", "реки, мосты и брод", [(260, 340), (310, 370), (260, 420), (320, 430), (370, 400), (390, 460), (320, 475)]),
    ("long_pines", "Долгие боры", "лесные полосы между реками", [(270, 600), (345, 560), (350, 620), (420, 560), (440, 610), (400, 520)]),
    ("coal_cape", "Угольный мыс", "угольные печи на юге", [(505, 680), (445, 715), (400, 670), (540, 730), (470, 790), (400, 800), (470, 860)]),
    ("south_landing", "Южный берег", "конец южной линии", [(530, 490), (505, 570), (560, 540), (615, 560), (625, 630)]),
    ("thick_wood", "Густой бор", "самый частый лес провинции", [(600, 150), (560, 190), (640, 200), (520, 270), (580, 270), (520, 330)]),
    ("north_cape", "Северный мыс", "берег и редкий лес", [(710, 85), (750, 120), (790, 130), (735, 170)]),
    ("crossroads", "Двудворье", "два посёлка у рельсов", [(705, 235), (710, 285), (650, 290), (770, 220)]),
    ("east_pines", "Восточные гривы", "лес на холмах", [(650, 370), (700, 380), (650, 450), (690, 470), (740, 440), (650, 520)]),
    ("tar_shore", "Дегтярный берег", "смоляные ямы у моря", [(800, 330), (770, 390), (820, 380), (830, 300)]),
    ("lee_shore", "Подветренный берег", "реки к морю", [(820, 460), (780, 520), (720, 560), (690, 620), (740, 610)]),
    ("bare_neck", "Голый перешеек", "дороги без укрытия", [(850, 220), (900, 200), (950, 190), (1000, 180), (900, 270)]),
    ("tar_island", "Печной полуостров", "печи вокруг смоляной ямы", [(970, 330), (960, 390), (990, 350)]),
    ("far_cape", "Дальний мыс", "край провинции", [(1060, 180), (1120, 230), (1150, 140), (1070, 70), (1130, 40)]),
]


def owner(px, py):
    return min(range(len(DISTRICTS)), key=lambda i: min((px - x) ** 2 + (py - y) ** 2 for x, y in DISTRICTS[i][3]))


def check(p, step=4):
    """Точки лежат на суше, район состоит из одного куска (куски меньше 2 % не в счёт)."""
    bad = ["%s: точка %s не на суше" % (d[1], q) for d in DISTRICTS for q in d[3] if not p.is_land(*q)]
    cells = {(x, y): owner(x, y) for y in range(0, p.h, step) for x in range(0, p.w, step) if p.is_land(x, y)}
    area, left = [0] * len(DISTRICTS), dict(cells)
    pieces = [[] for _ in DISTRICTS]
    for k in cells.values():
        area[k] += 1
    while left:
        start, k = left.popitem()
        todo, n = [start], 1
        while todo:
            x, y = todo.pop()
            for q in ((x + step, y), (x - step, y), (x, y + step), (x, y - step)):
                if left.get(q) == k:
                    del left[q]
                    todo.append(q)
                    n += 1
        pieces[k].append(n)
    for k, d in enumerate(DISTRICTS):
        big = [n for n in pieces[k] if n > area[k] * 0.02]
        if len(big) != 1:
            bad.append("%s: кусков %d" % (d[1], len(big)))
    km = w05.KM_PER_PIXEL / w05.RATIO * step
    return bad, [a * km * km for a in area]


def draw(p, path):
    tint = [(214, 120, 100), (120, 170, 110), (90, 90, 110), (220, 180, 90), (110, 170, 200), (160, 190, 90), (150, 110, 80), (230, 150, 170)]
    with open(path, "wb") as f:
        f.write(b"P6 %d %d 255\n" % (p.w, p.h))
        own = [[owner(x, y) if p.is_land(x, y) else -1 for x in range(p.w)] for y in range(p.h)]
        for y in range(p.h):
            row = bytearray()
            for x in range(p.w):
                k = own[y][x]
                if k < 0:
                    row += bytes((236, 240, 244))
                elif k != own[y][max(x - 2, 0)] or k != own[max(y - 2, 0)][x]:
                    row += bytes((120, 20, 20))
                else:
                    row += bytes((p.rows[y][x * 4 + i] * (tint[k % 8][i] + 255)) // 510 for i in range(3))
            f.write(row)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    prov = w05.Province()
    errors, areas = check(prov)
    for d, a in zip(DISTRICTS, areas):
        print("%-20s %5.1f км²" % (d[1], a))
    print("замечания:", errors or "нет")
    if len(sys.argv) > 1:
        draw(prov, sys.argv[1])
    sys.exit(1 if errors else 0)
