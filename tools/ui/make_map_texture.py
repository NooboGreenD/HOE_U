"""Лист карты западного материка для окна карты и малой карты (docs/40 §5): карты провинций W01-W06 на старой бумаге.

Запуск: python tools/ui/make_map_texture.py <папка>. Нужен только Python. Края листа совпадают с краями ландшафта Province_West,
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


if __name__ == "__main__":
    make(sys.argv[1])
