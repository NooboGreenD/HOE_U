"""Лист карты западного материка для окна карты и малой карты (docs/40 §5): карты провинций W01-W06 на старой бумаге.

Запуск: python tools/ui/make_map_texture.py <папка> [east]; со словом east рисует второй лист, T_UI_MapEast (Пролив Пепла и Поморье), со словом sea морской, T_UI_MapSea (очертания материков),
со словом cradle лист наброска Колыбели, T_UI_MapCradle. Нужен только Python. Края листа совпадают с краями ландшафта Province_West,
поэтому место игрока на листе считается простым делением. Пути, станции и метки рисует игра поверх листа.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import make_ui_textures as ui  # noqa: E402
import province_w05 as w05  # noqa: E402
import west  # noqa: E402
import west_terrain as wt  # noqa: E402

NAME, TITLE = "MapWest", "Дикобережье"
PAPER, DARK, INK = (226, 210, 172), (196, 172, 126), (58, 42, 30)
EAST_SHEET = (1250.0, -700.0, 2640.0, 960.0)         # пиксели W05
SEA, LAKE = (142, 172, 178), (150, 172, 176)


def tiles():
    out = {}
    for code in west.CODES:
        path = w05.TILE if code == "W05" else os.path.join(os.path.dirname(w05.TILE), code + ".png")
        out[code] = w05.read_png(path) + west.OFFSETS[code]
    return out


def make(out):
    p, art = west.Province(), tiles()
    x0, y0 = p.to_map(wt.X0, wt.Y0)
    x1, y1 = p.to_map(wt.X0 + wt.NX * wt.COMPONENT, wt.Y0 + wt.NY * wt.COMPONENT)
    w, h = round(x1 - x0), round(y1 - y0)
    shape = type("Shape", (wt.Terrain,), {"__init__": lambda self: None})()     # нужно только расстояние до берега
    shape.p = p
    shape._coast()
    stain, grain, wave = ui.Noise(w, h, 300, 5, 61), ui.Noise(w, h, 4, 2, 62), ui.Noise(w, h, 40, 3, 63)
    shore = west.LAKE + west.LAKE[:1]
    box = [min(q[0] for q in west.LAKE) - 3, min(q[1] for q in west.LAKE) - 3, max(q[0] for q in west.LAKE) + 3, max(q[1] for q in west.LAKE) + 3]

    def drawn(px, py):
        """Цвет карты провинции в точке или None, если там её рисунка нет."""
        code = p.code(px, py)
        if code is None:
            return None
        for name in (code,) + west.CODES:
            tw, th, rows, ox, oy = art[name]
            i, j = int(px - ox), int(py - oy)
            if 0 <= i < tw and 0 <= j < th and rows[j][i * 4 + 3] > 127:
                return tuple(rows[j][i * 4:i * 4 + 3])
        return PAPER

    def pixel(x, y):
        px, py = x0 + x * (x1 - x0) / w, y0 + y * (y1 - y0) / h
        paper = ui.mix(PAPER, DARK, ui.clamp((stain(x, y) - 0.40) * 2.0))
        d = shape.coast(px, py)
        c = drawn(px, py)
        if c is None:
            # Вода: бумага, у берега голубая отмывка и две линии, как на старых картах.
            c = ui.mix(paper, SEA, 0.35 + 0.55 * math.exp(min(0.0, d) / 34.0))
            for line in (6.0, 13.0):
                c = ui.mix(c, INK, 0.22 * ui.clamp(1.2 - abs(-d - line - 1.5 * wave(x, y))))
        else:
            if box[0] < px < box[2] and box[1] < py < box[3] and p.code(px, py) == "W02" and west.inside(west.LAKE, px, py):
                c = ui.mix(c, LAKE, 0.5)
            c = tuple(a * b / 255.0 * 1.06 for a, b in zip(c, ui.mix((255, 250, 235), (235, 214, 170), ui.clamp((stain(x, y) - 0.35) * 1.8))))
        if abs(d) < 1.4:
            c = ui.mix(c, INK, 0.75 * ui.clamp(1.4 - abs(d)))
        for isle in west.ISLES:
            q = math.dist((px, py), isle[:2]) - 5.0
            c = ui.mix(ui.mix(c, (206, 190, 150), ui.cover(q)), INK, ui.cover(abs(q) - 0.7))
        if box[0] < px < box[2] and box[1] < py < box[3]:
            c = ui.mix(c, INK, 0.6 * ui.clamp(1.2 - west.to_line((px, py), shore)))
        shade = 1.0 + 0.05 * (grain(x, y) - 0.5) - 0.35 * math.exp(-min(x, y, w - x, h - y) / 26.0)
        return tuple(v * shade for v in c) + (1.0,)
    os.makedirs(out, exist_ok=True)
    ui.save(os.path.join(out, "T_UI_%s.png" % NAME), w, h, pixel)


def make_east(out):
    """Второй лист: Пролив Пепла с таможенным островом, паромная линия и Мглистое Поморье. Края те же, что SHEET в build_east.py."""
    import east
    import east_settlements as es
    import east_terrain as et
    p, (x0, y0, x1, y1) = east.Province(), EAST_SHEET
    w, h = round(x1 - x0), round(y1 - y0)
    shape = type("Shape", (et.Terrain,), {"__init__": lambda self: None})()
    shape.p = p
    shape._coast()
    rocks = et.Isles()
    mid = p.to_map(*rocks.isles[2][1:3])
    stain, grain, wave = ui.Noise(w, h, 300, 5, 64), ui.Noise(w, h, 4, 2, 65), ui.Noise(w, h, 40, 3, 66)
    city = next(q for q in es.build(et.Terrain()) if q.code == "P0")
    dots = set()                                    # паромная линия: точки через 14 пикселей
    for line in es.ferry_ways(city, es.build_isles(rocks)[2]):
        way, run = [p.to_map(*q) for q in line], 0.0
        for a, b in zip(way, way[1:]):
            seg = math.dist(a, b)
            while run < seg:
                dots.add((a[0] + (b[0] - a[0]) * run / seg, a[1] + (b[1] - a[1]) * run / seg))
                run += 14.0
            run -= seg
    cells = {}
    for q in dots:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                cells.setdefault((int(q[0] // 8) + i, int(q[1] // 8) + j), []).append(q)

    def pixel(x, y):
        px, py = x0 + x, y0 + y
        paper = ui.mix(PAPER, DARK, ui.clamp((stain(x, y) - 0.40) * 2.0))
        past = math.hypot(max(shape.x0 - px, 0, px - shape.x0 - shape.w), max(shape.y0 - py, 0, py - shape.y0 - shape.h))
        d = shape.coast(px, py) - past
        if math.dist((px, py), mid) < 130:
            d = max(d, rocks.coast(px, py))
        i, j = int(px - east.OFFSET[0]), int(py - east.OFFSET[1])
        if p.is_land(px, py):
            c = tuple(p.rows[j][i * 4:i * 4 + 3])
            c = tuple(a * b / 255.0 * 1.06 for a, b in zip(c, ui.mix((255, 250, 235), (235, 214, 170), ui.clamp((stain(x, y) - 0.35) * 1.8))))
        elif d > 0:
            c = ui.mix(paper, (206, 190, 150), 0.5)     # соседние провинции и острова: чистая бумага
        else:
            c = ui.mix(paper, SEA, 0.35 + 0.55 * math.exp(d / 34.0))
            for line in (6.0, 13.0):
                c = ui.mix(c, INK, 0.22 * ui.clamp(1.2 - abs(-d - line - 1.5 * wave(x, y))))
        if abs(d) < 1.4:
            c = ui.mix(c, INK, 0.75 * ui.clamp(1.4 - abs(d)))
        c = ui.mix(c, ui.mix(paper, SEA, 0.2), ui.clamp(past / 90.0))     # дальше берег ещё не снят с карты мира
        for q in cells.get((int(px // 8), int(py // 8)), ()):
            c = ui.mix(c, INK, 0.7 * ui.cover(math.dist((px, py), q) - 2.2))
        shade = 1.0 + 0.05 * (grain(x, y) - 0.5) - 0.35 * math.exp(-min(x, y, w - x, h - y) / 26.0)
        return tuple(v * shade for v in c) + (1.0,)
    os.makedirs(out, exist_ok=True)
    ui.save(os.path.join(out, "T_UI_MapEast.png"), w, h, pixel)


def make_sea(out):
    """Морской лист: только очертания материков и паромная линия. Игра показывает его в открытом море."""
    import east
    import east_settlements as es
    import east_terrain as et
    (x0, y0, x1, y1), w = east.SEA_SHEET, 2048
    k = (x1 - x0) / w
    h = round((y1 - y0) / k)
    p, coast, rocks = east.Province(), es.shores(), et.Isles()
    x0e, y0e, y1e = 1800.0, -592.0, 300.0
    isles = [(*p.to_map(*q[1:3]), q) for q in rocks.isles]
    stain, grain, wave = ui.Noise(w, h, 300, 5, 67), ui.Noise(w, h, 4, 2, 68), ui.Noise(w, h, 40, 3, 69)
    city = next(q for q in es.build(et.Terrain()) if q.code == "P0")
    cells = {}
    for line in es.ferry_ways(city, es.build_isles(rocks)[2]):
        run = 0.0
        for a, b in zip(line, line[1:]):
            a, b = ([(v - o) / k for v, o in zip(p.to_map(*q), (x0, y0))] for q in (a, b))
            seg = math.dist(a, b)
            while run < seg:
                q = a[0] + (b[0] - a[0]) * run / seg, a[1] + (b[1] - a[1]) * run / seg
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        cells.setdefault((int(q[0] // 8) + i, int(q[1] // 8) + j), []).append(q)
                run += 11.0
            run -= seg

    def pixel(x, y):
        px, py = x0 + x * k, y0 + y * k
        paper = ui.mix(PAPER, DARK, ui.clamp((stain(x, y) - 0.40) * 2.0))
        d = coast(px, py)
        if any(math.dist((px, py), q[:2]) < 130 for q in isles):
            d = max(d, rocks.coast(px, py))
        d /= k
        if d > 0:
            c = ui.mix(paper, (206, 190, 150), 0.45 + 0.35 * math.exp(-d / 16.0))
        else:
            c = ui.mix(paper, SEA, 0.35 + 0.55 * math.exp(d / 26.0))
            for line in (5.0, 10.0, 16.0):
                c = ui.mix(c, INK, 0.2 * ui.clamp(1.2 - abs(-d - line - 1.5 * wave(x, y))))
        if abs(d) < 1.8:
            c = ui.mix(c, INK, 0.85 * ui.clamp(1.8 - abs(d)))
        past = max(0.0, y0e - py, py - y1e) if px > x0e else 0.0
        c = ui.mix(c, ui.mix(paper, SEA, 0.3), ui.clamp(past / 70.0))     # дальше берег Колыбели ещё не снят с карты мира
        for q in cells.get((int(x // 8), int(y // 8)), ()):
            c = ui.mix(c, INK, 0.7 * ui.cover(math.dist((x, y), q) - 1.8))
        shade = 1.0 + 0.05 * (grain(x, y) - 0.5) - 0.35 * math.exp(-min(x, y, w - x, h - y) / 26.0)
        return tuple(v * shade for v in c) + (1.0,)
    os.makedirs(out, exist_ok=True)
    ui.save(os.path.join(out, "T_UI_MapSea.png"), w, h, pixel)


def make_cradle(out):
    """Лист наброска Колыбели (docs/46): карты провинций E01–E15 на бумаге. Края — ландшафт наброска, cradle_sketch.extent()."""
    import cradle_sketch as cs
    tiles = cs.load_tiles()
    x0, y0, nx, ny = cs.extent(tiles)
    (c0x, c0y), (c1x, c1y) = cs.Sketch.to_canvas(x0, y0), cs.Sketch.to_canvas(x0 + nx * cs.COMPONENT, y0 + ny * cs.COMPONENT)
    w = 2048
    k = (c1x - c0x) / w
    h = round((c1y - c0y) / k)
    stain, grain = ui.Noise(w, h, 300, 5, 71), ui.Noise(w, h, 4, 2, 72)

    def art(cx, cy):
        for ox, oy, tw, th, rows in tiles.values():
            i, j = int(cx - ox), int(cy - oy)
            if 0 <= i < tw and 0 <= j < th and rows[j][i * 4 + 3] > 127:
                return rows[j][i * 4:i * 4 + 3]
        return None

    def pixel(x, y):
        cx, cy = c0x + x * k, c0y + y * k
        paper = ui.mix(PAPER, DARK, ui.clamp((stain(x, y) - 0.40) * 2.0))
        c = art(cx, cy)
        if c is None:
            near = sum(art(cx + dx * k * 2, cy + dy * k * 2) is not None for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            c = ui.mix(ui.mix(paper, SEA, 0.55), INK, 0.2 * near)
        else:
            c = tuple(a * b / 255.0 * 1.06 for a, b in zip(c, ui.mix((255, 250, 235), (235, 214, 170), ui.clamp((stain(x, y) - 0.35) * 1.8))))
        shade = 1.0 + 0.05 * (grain(x, y) - 0.5) - 0.35 * math.exp(-min(x, y, w - x, h - y) / 26.0)
        return tuple(v * shade for v in c) + (1.0,)
    os.makedirs(out, exist_ok=True)
    ui.save(os.path.join(out, "T_UI_MapCradle.png"), w, h, pixel)


if __name__ == "__main__":
    (make_east if "east" in sys.argv[2:] else make_sea if "sea" in sys.argv[2:] else make_cradle if "cradle" in sys.argv[2:] else make)(sys.argv[1])
