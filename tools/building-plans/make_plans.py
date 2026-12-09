#!/usr/bin/env python3
"""Генератор планов интерьеров строений Оковья (док 19).

Вход:  tools/building-plans/buildings.json  — спека строений (комнаты в модулях 400 см).
Выход: docs/assets/buildings/plans/<id>.svg  — поэтажные планы с русскими подписями;
       раздел каталога в docs/19_buildings_and_interiors.md между маркерами
       <!-- CATALOG:BEGIN --> и <!-- CATALOG:END -->.

Запуск:  python3 tools/building-plans/make_plans.py [--check] [--png DIR]
  --check  только проверить спеку (пересечения комнат, двери на стенах, метки внутри этажа)
  --png    дополнительно отрендерить PNG-превью (нужен pip-пакет resvg-py), в Git не кладутся.
Без сторонних зависимостей (кроме опционального превью).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from xml.sax.saxutils import escape

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPEC = os.path.join(os.path.dirname(__file__), "buildings.json")
OUT_DIR = os.path.join(ROOT, "docs", "assets", "buildings", "plans")
DOC = os.path.join(ROOT, "docs", "19_buildings_and_interiors.md")

M = 44          # пикселей на модуль 400 см
PAD = 26
GAP = 1.1       # промежуток между этажами, модулей
FONT = "'PT Serif', Georgia, 'DejaVu Serif', serif"
INK = "#3b2a1a"
PAPER = "#f3e9d2"

ROOM_TYPES = {
    "hub":     ("#e9bd6c", "игровая функция (хаб)"),
    "live":    ("#eadcbc", "жильё"),
    "work":    ("#d6a27c", "производство"),
    "store":   ("#cdbb95", "склад"),
    "service": ("#ddd2b8", "служебное, проход"),
    "sacred":  ("#fbf8f0", "Синод, сакральное"),
    "defense": ("#bba78c", "оборона"),
    "hidden":  ("#9a8670", "тайное (Резчики)"),
    "vein":    ("#bfe3df", "Жилы, зона Резонанса"),
    "water":   ("#b4c8cb", "вода, причал"),
    "outdoor": ("#efe5cc", "двор, открытое"),
}

MARKS = {
    "stair": "лестница", "vein": "Жила (циан)", "fire": "огонь (очаг, горн, котёл)",
    "water": "колодец, водоколонка, бак", "bell": "колокол, семафор", "lift": "подъёмник, кран",
    "hatch": "люк, тайный ход", "altar": "алтарь, резонатор-глушитель", "chest": "хранилище игрока, лут",
    "spawn": "точка игрока (отдых, возрождение)", "npc": "NPC-функция", "table": "стол, верстак, прилавок",
    "bed": "спальные места", "lamp": "фонарь-ландмарк", "gun": "орудие, бойница",
    "wheel": "механизм (колесо, привод, весы)", "flag": "точка захвата (PvP)",
<<<<<<< HEAD
=======
    "trophy": "трофейная полка (реликвии)", "seal": "печать Синода (лицензия, глушитель)",
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
}

ACCESS = {"О": "открытый, бесшовный вход", "И": "инстанс / подуровень", "Д": "декорация, дверь закрыта"}


# ---------------------------------------------------------------- проверки

def check(spec: dict) -> list[str]:
    errs: list[str] = []
    ids = set()
    groups = {g["key"] for g in spec["groups"]}
    for b in spec["buildings"]:
        bid = b["id"]
        if bid in ids:
            errs.append(f"{bid}: повтор id")
        ids.add(bid)
        if b["group"] not in groups:
            errs.append(f"{bid}: неизвестная группа {b['group']}")
        for k in ("title", "place", "rank", "access", "ext", "int", "game", "vein", "floors"):
            if k not in b:
                errs.append(f"{bid}: нет поля {k}")
        for fl in b.get("floors", []):
            w, h = fl["w"], fl["h"]
            rooms = fl["rooms"]
            for r in rooms:
                x, y, rw, rh, name, t = r[:6]
                if t not in ROOM_TYPES:
                    errs.append(f"{bid}/{fl['name']}: тип {t}")
                if x < -1e-6 or y < -1e-6 or x + rw > w + 1e-6 or y + rh > h + 1e-6:
                    errs.append(f"{bid}/{fl['name']}: «{name}» вне этажа")
            inner = [r for r in rooms if r[5] != "outdoor"]
            for i, a in enumerate(inner):
                for c in inner[i + 1:]:
                    ox = min(a[0] + a[2], c[0] + c[2]) - max(a[0], c[0])
                    oy = min(a[1] + a[3], c[1] + c[3]) - max(a[1], c[1])
                    contains = (a[0] <= c[0] + 1e-6 and a[1] <= c[1] + 1e-6 and a[0] + a[2] >= c[0] + c[2] - 1e-6 and a[1] + a[3] >= c[1] + c[3] - 1e-6) or \
                               (c[0] <= a[0] + 1e-6 and c[1] <= a[1] + 1e-6 and c[0] + c[2] >= a[0] + a[2] - 1e-6 and c[1] + c[3] >= a[1] + a[3] - 1e-6)
                    if ox > 1e-6 and oy > 1e-6 and not contains:
                        errs.append(f"{bid}/{fl['name']}: пересечение «{a[4]}» и «{c[4]}»")
            for d in fl.get("doors", []):
                x, y, o = d[0], d[1], d[2]
                on = False
                for r in rooms:
                    rx, ry, rw, rh = r[:4]
                    if o == "h" and (abs(y - ry) < 1e-6 or abs(y - ry - rh) < 1e-6) and rx - 1e-6 <= x <= rx + rw + 1e-6:
                        on = True
                    if o == "v" and (abs(x - rx) < 1e-6 or abs(x - rx - rw) < 1e-6) and ry - 1e-6 <= y <= ry + rh + 1e-6:
                        on = True
                if not on:
                    errs.append(f"{bid}/{fl['name']}: дверь {d} не на стене")
            for mk in fl.get("marks", []):
                if mk[2] not in MARKS:
                    errs.append(f"{bid}/{fl['name']}: метка {mk[2]}")
                if not (0 <= mk[0] <= w and 0 <= mk[1] <= h):
                    errs.append(f"{bid}/{fl['name']}: метка {mk} вне этажа")
    return errs


# ---------------------------------------------------------------- рисование

def wrap(text: str, max_px: float, size: float) -> list[str]:
    cw = size * 0.63
    words = text.split()
    lines, cur = [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if len(t) * cw <= max_px or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


<<<<<<< HEAD
def room_label(x, y, w, h, text, marks=()) -> str:
    for size in (12, 11, 10, 9, 8):
        lines = wrap(text, w - 6, size)
        if max(len(l) for l in lines) * size * 0.63 <= w - 4 and len(lines) * size * 1.15 <= h - 4:
            break
    out = []
    lh = size * 1.15
    tw = max(len(l) for l in lines) * size * 0.63
    th = len(lines) * lh
    cx = x + w / 2
    best_cy, best_hits = y + h / 2, None
    # сдвиг подписи, чтобы не накрывать значки (лестница, сундук…)
    for dy in (0, -0.22, 0.22, -0.33, 0.33, -0.12, 0.12, -0.4, 0.4):
        cy = y + h / 2 + dy * h
        if cy - th / 2 < y + 2 or cy + th / 2 > y + h - 2:
            continue
        hits = sum(1 for (mx, my) in marks if abs(mx - cx) < tw / 2 + 10 and abs(my - cy) < th / 2 + 10)
        if best_hits is None or hits < best_hits:
            best_cy, best_hits = cy, hits
        if hits == 0:
            break
    y0 = best_cy - (len(lines) - 1) * lh / 2 + size * 0.35
    for i, l in enumerate(lines):
        out.append(f'<text x="{x + w / 2:.1f}" y="{y0 + i * lh:.1f}" font-size="{size}" text-anchor="middle" '
=======
LABEL_HITS: list[str] = []   # диагностика: подписи, которые всё же накрывают значки


def room_label(x, y, w, h, text, marks=(), tag="") -> str:
    """Подпись комнаты: подбираем кегль и сдвиг так, чтобы не накрывать значки."""
    fits = []
    for size in (12, 11, 10, 9, 8):
        lines = wrap(text, w - 6, size)
        if max(len(l) for l in lines) * size * 0.63 <= w - 4 and len(lines) * size * 1.15 <= h - 4:
            fits.append((size, lines))
    if not fits:
        fits = [(8, wrap(text, w - 6, 8))]
    best = None  # (hits, -size, shift, size, lines, cx, cy)
    for size, lines in fits:
        lh = size * 1.15
        tw = max(len(l) for l in lines) * size * 0.63
        th = len(lines) * lh
        for dy in (0, -0.22, 0.22, -0.33, 0.33, -0.12, 0.12, -0.4, 0.4):
            for dx in (0, -0.15, 0.15, -0.25, 0.25):
                cx = x + w / 2 + dx * w
                cy = y + h / 2 + dy * h
                if cy - th / 2 < y + 2 or cy + th / 2 > y + h - 2 or cx - tw / 2 < x + 2 or cx + tw / 2 > x + w - 2:
                    continue
                hits = sum(1 for (mx, my) in marks if abs(mx - cx) < tw / 2 + 9 and abs(my - cy) < th / 2 + 9)
                key = (hits, -size, abs(dx) + abs(dy))
                if best is None or key < best[0]:
                    best = (key, size, lines, cx, cy)
        if best and best[0][0] == 0:
            break
    if best is None:
        size, lines = fits[-1]
        best = ((0, 0, 0), size, lines, x + w / 2, y + h / 2)
    (hits, _, _), size, lines, cx, cy = best
    if hits:
        LABEL_HITS.append(f"{tag}: «{text}»")
    lh = size * 1.15
    y0 = cy - (len(lines) - 1) * lh / 2 + size * 0.35
    out = []
    for i, l in enumerate(lines):
        out.append(f'<text x="{cx:.1f}" y="{y0 + i * lh:.1f}" font-size="{size}" text-anchor="middle" '
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
                   f'font-family="{FONT}" fill="{INK}" stroke="{PAPER}" stroke-width="3" stroke-opacity=".8" paint-order="stroke" stroke-linejoin="round">{escape(l)}</text>')
    return "".join(out)


def icon(kind: str, cx: float, cy: float, s: float = 9) -> str:
    if kind == "stair":
        r = [f'<rect x="{cx - s:.1f}" y="{cy - s * 1.2:.1f}" width="{2 * s:.1f}" height="{2.4 * s:.1f}" fill="#f7f0de" stroke="{INK}" stroke-width="1.2"/>']
        for i in range(1, 5):
            yy = cy - s * 1.2 + i * 2.4 * s / 5
            r.append(f'<line x1="{cx - s:.1f}" y1="{yy:.1f}" x2="{cx + s:.1f}" y2="{yy:.1f}" stroke="{INK}" stroke-width="1"/>')
        return "".join(r)
    if kind == "vein":
        p = (f"M{cx - s * 1.6:.1f},{cy + s:.1f} C{cx - s * .5:.1f},{cy + s * .2:.1f} {cx - s * .3:.1f},{cy - s * .2:.1f} {cx + s * .2:.1f},{cy - s * .9:.1f} "
             f"M{cx - s * .4:.1f},{cy + s * .1:.1f} C{cx + s * .4:.1f},{cy + s * .3:.1f} {cx + s:.1f},{cy - s * .1:.1f} {cx + s * 1.6:.1f},{cy + s * .4:.1f} "
             f"M{cx - s * .9:.1f},{cy + s * .55:.1f} L{cx - s * 1.2:.1f},{cy - s * .5:.1f}")
        return (f'<path d="{p}" fill="none" stroke="#5fe0d6" stroke-width="5" stroke-linecap="round" opacity=".55"/>'
                f'<path d="{p}" fill="none" stroke="#111" stroke-width="2.2" stroke-linecap="round"/>')
    if kind == "fire":
        return (f'<circle cx="{cx}" cy="{cy}" r="{s * .9:.1f}" fill="#e98a3a" stroke="{INK}" stroke-width="1"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{s * .4:.1f}" fill="#b8321f"/>')
    if kind == "water":
        return (f'<circle cx="{cx}" cy="{cy}" r="{s:.1f}" fill="#9fc2cc" stroke="{INK}" stroke-width="1.2"/>'
                f'<path d="M{cx - s * .6:.1f},{cy:.1f} q{s * .3:.1f},-{s * .35:.1f} {s * .6:.1f},0 t{s * .6:.1f},0" fill="none" stroke="{INK}" stroke-width="1"/>')
    if kind == "bell":
        return (f'<path d="M{cx - s * .8:.1f},{cy + s * .7:.1f} Q{cx - s * .7:.1f},{cy - s:.1f} {cx:.1f},{cy - s:.1f} Q{cx + s * .7:.1f},{cy - s:.1f} {cx + s * .8:.1f},{cy + s * .7:.1f} Z" '
                f'fill="#d9a93a" stroke="{INK}" stroke-width="1.2"/>')
    if kind == "lift":
        return (f'<rect x="{cx - s:.1f}" y="{cy - s:.1f}" width="{2 * s:.1f}" height="{2 * s:.1f}" fill="#efe5cc" stroke="{INK}" stroke-width="1.3"/>'
                f'<path d="M{cx - s:.1f},{cy - s:.1f} L{cx + s:.1f},{cy + s:.1f} M{cx + s:.1f},{cy - s:.1f} L{cx - s:.1f},{cy + s:.1f}" stroke="{INK}" stroke-width="1.1"/>')
    if kind == "hatch":
        return f'<rect x="{cx - s:.1f}" y="{cy - s:.1f}" width="{2 * s:.1f}" height="{2 * s:.1f}" fill="none" stroke="{INK}" stroke-width="1.5" stroke-dasharray="3 2"/>'
    if kind == "altar":
        return (f'<circle cx="{cx}" cy="{cy}" r="{s:.1f}" fill="#fffaf0" stroke="#b8902f" stroke-width="2"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{s * .45:.1f}" fill="#d9a93a"/>')
    if kind == "chest":
        return (f'<rect x="{cx - s:.1f}" y="{cy - s * .6:.1f}" width="{2 * s:.1f}" height="{1.2 * s:.1f}" fill="#8a5a33" stroke="{INK}" stroke-width="1"/>'
                f'<line x1="{cx - s:.1f}" y1="{cy - s * .1:.1f}" x2="{cx + s:.1f}" y2="{cy - s * .1:.1f}" stroke="#d9a93a" stroke-width="1.2"/>')
    if kind == "spawn":
        return f'<path d="M{cx},{cy - s * 1.1:.1f} L{cx + s:.1f},{cy} L{cx},{cy + s * 1.1:.1f} L{cx - s:.1f},{cy} Z" fill="#f2b640" stroke="{INK}" stroke-width="1.2"/>'
    if kind == "npc":
        return (f'<circle cx="{cx}" cy="{cy - s * .35:.1f}" r="{s * .38:.1f}" fill="{INK}"/>'
                f'<path d="M{cx - s * .6:.1f},{cy + s * .75:.1f} Q{cx:.1f},{cy - s * .2:.1f} {cx + s * .6:.1f},{cy + s * .75:.1f} Z" fill="{INK}"/>')
    if kind == "table":
        return f'<rect x="{cx - s * 1.1:.1f}" y="{cy - s * .45:.1f}" width="{2.2 * s:.1f}" height="{.9 * s:.1f}" fill="#b98d5f" stroke="{INK}" stroke-width="1"/>'
    if kind == "bed":
        return (f'<rect x="{cx - s * .55:.1f}" y="{cy - s:.1f}" width="{1.1 * s:.1f}" height="{2 * s:.1f}" fill="#f4ecd8" stroke="{INK}" stroke-width="1"/>'
                f'<rect x="{cx - s * .45:.1f}" y="{cy - s * .9:.1f}" width="{.9 * s:.1f}" height="{.5 * s:.1f}" fill="#d8c9a8"/>')
    if kind == "lamp":
        return (f'<circle cx="{cx}" cy="{cy}" r="{s * .95:.1f}" fill="#f2c25a" opacity=".55"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{s * .45:.1f}" fill="#c0392b" stroke="{INK}" stroke-width="1"/>')
    if kind == "gun":
        return (f'<circle cx="{cx - s * .2:.1f}" cy="{cy:.1f}" r="{s * .55:.1f}" fill="#555" stroke="{INK}" stroke-width="1"/>'
                f'<rect x="{cx - s * .2:.1f}" y="{cy - s * .22:.1f}" width="{s * 1.3:.1f}" height="{s * .44:.1f}" fill="#333"/>')
    if kind == "wheel":
        r = [f'<circle cx="{cx}" cy="{cy}" r="{s:.1f}" fill="none" stroke="{INK}" stroke-width="1.6"/>']
        for a in range(0, 180, 45):
            dx, dy = s * math.cos(math.radians(a)), s * math.sin(math.radians(a))
            r.append(f'<line x1="{cx - dx:.1f}" y1="{cy - dy:.1f}" x2="{cx + dx:.1f}" y2="{cy + dy:.1f}" stroke="{INK}" stroke-width="1"/>')
        return "".join(r)
    if kind == "flag":
        return (f'<line x1="{cx - s * .5:.1f}" y1="{cy + s:.1f}" x2="{cx - s * .5:.1f}" y2="{cy - s:.1f}" stroke="{INK}" stroke-width="1.6"/>'
                f'<path d="M{cx - s * .5:.1f},{cy - s:.1f} L{cx + s:.1f},{cy - s * .55:.1f} L{cx - s * .5:.1f},{cy - s * .1:.1f} Z" fill="#a8322a"/>')
<<<<<<< HEAD
=======
    if kind == "trophy":
        r = [f'<rect x="{cx - s * 1.2:.1f}" y="{cy + s * .35:.1f}" width="{2.4 * s:.1f}" height="{s * .35:.1f}" fill="#8a5a33" stroke="{INK}" stroke-width="1"/>']
        for i, dx in enumerate((-.75, 0, .75)):
            r.append(f'<path d="M{cx + dx * s - s * .3:.1f},{cy + s * .35:.1f} L{cx + dx * s:.1f},{cy - s * (.5 if i == 1 else .2):.1f} L{cx + dx * s + s * .3:.1f},{cy + s * .35:.1f} Z" fill="#d9a93a" stroke="{INK}" stroke-width=".8"/>')
        return "".join(r)
    if kind == "seal":
        # печать Ковчега: диск с 11 зубцами (цикл Мельницы), кольцо и сомкнутое око
        r = []
        pts = []
        for i in range(22):
            a = math.radians(i * 360 / 22 - 90)
            rr = s * (1.08 if i % 2 == 0 else .9)
            pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
        r.append(f'<polygon points="{" ".join(pts)}" fill="#d9a93a" stroke="{INK}" stroke-width="1"/>')
        r.append(f'<circle cx="{cx}" cy="{cy}" r="{s * .68:.1f}" fill="#f6e7b8" stroke="{INK}" stroke-width=".9"/>')
        r.append(f'<path d="M{cx - s * .5:.1f},{cy:.1f} Q{cx:.1f},{cy - s * .42:.1f} {cx + s * .5:.1f},{cy:.1f} Q{cx:.1f},{cy + s * .42:.1f} {cx - s * .5:.1f},{cy:.1f} Z" fill="none" stroke="{INK}" stroke-width="1"/>')
        r.append(f'<line x1="{cx - s * .5:.1f}" y1="{cy:.1f}" x2="{cx + s * .5:.1f}" y2="{cy:.1f}" stroke="{INK}" stroke-width="1.2"/>')
        return "".join(r)
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
    raise KeyError(kind)


def _inside(rooms, x, y) -> bool:
    return any(r[5] != "outdoor" and r[0] < x < r[0] + r[2] and r[1] < y < r[1] + r[3] for r in rooms)


def door(d, ox, oy, rooms=()) -> str:
    x, y, o = d[0], d[1], d[2]
    ent = len(d) > 3 and d[3] == "in"
    L = 0.3 * M
    px, py = ox + x * M, oy + y * M
    out = []
    if o == "h":
        out.append(f'<rect x="{px - L / 2:.1f}" y="{py - 3:.1f}" width="{L:.1f}" height="6" fill="{PAPER}"/>')
        out.append(f'<path d="M{px - L / 2:.1f},{py:.1f} A{L:.1f},{L:.1f} 0 0 1 {px + L / 2:.1f},{py - L * .87:.1f}" fill="none" stroke="{INK}" stroke-width=".8"/>')
        if ent and not _inside(rooms, x, y + 0.15):
            out.append(f'<path d="M{px - 6:.1f},{py + 15:.1f} L{px + 6:.1f},{py + 15:.1f} L{px:.1f},{py + 6:.1f} Z" fill="#a8322a"/>')
        elif ent:
            out.append(f'<path d="M{px - 6:.1f},{py - 15:.1f} L{px + 6:.1f},{py - 15:.1f} L{px:.1f},{py - 6:.1f} Z" fill="#a8322a"/>')
    else:
        out.append(f'<rect x="{px - 3:.1f}" y="{py - L / 2:.1f}" width="6" height="{L:.1f}" fill="{PAPER}"/>')
        out.append(f'<path d="M{px:.1f},{py - L / 2:.1f} A{L:.1f},{L:.1f} 0 0 1 {px + L * .87:.1f},{py + L / 2:.1f}" fill="none" stroke="{INK}" stroke-width=".8"/>')
        if ent and not _inside(rooms, x - 0.15, y):
            out.append(f'<path d="M{px - 15:.1f},{py - 6:.1f} L{px - 15:.1f},{py + 6:.1f} L{px - 6:.1f},{py:.1f} Z" fill="#a8322a"/>')
        elif ent:
            out.append(f'<path d="M{px + 15:.1f},{py - 6:.1f} L{px + 15:.1f},{py + 6:.1f} L{px + 6:.1f},{py:.1f} Z" fill="#a8322a"/>')
    return "".join(out)


def render(b: dict) -> str:
    floors = b["floors"]
    fw = [f["w"] * M for f in floors]
    fh = [f["h"] * M for f in floors]
    plan_w = sum(fw) + GAP * M * (len(floors) - 1)
    head = 64
<<<<<<< HEAD
=======
    top_extra = 14 if any(len(d) > 3 and d[3] == "in" and d[2] == "h" and abs(d[1]) < 1e-6 for f in floors for d in f.get("doors", [])) else 0
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
    used_types, used_marks = [], []
    for f in floors:
        for r in f["rooms"]:
            if r[5] not in used_types:
                used_types.append(r[5])
        for mk in f.get("marks", []):
            if mk[2] not in used_marks:
                used_marks.append(mk[2])
    legend_items = [("room", t) for t in used_types] + [("mark", k) for k in used_marks] + [("door", "in")]
    W = max(plan_w + 2 * PAD, 860)
    cols = max(1, int((W - 2 * PAD) // 270))
    leg_rows = math.ceil(len(legend_items) / cols)
<<<<<<< HEAD
    H = head + max(fh) + 26 + 40 + leg_rows * 20 + PAD
=======
    H = head + top_extra + max(fh) + 26 + 40 + leg_rows * 20 + PAD
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
         f'<rect width="100%" height="100%" fill="{PAPER}"/>',
         f'<rect x="6" y="6" width="{W - 12:.0f}" height="{H - 12:.0f}" fill="none" stroke="#8a6a44" stroke-width="1.5"/>',
         f'<text x="{PAD}" y="30" font-size="18" font-weight="bold" font-family="{FONT}" fill="{INK}">{escape(b["title"])}</text>',
         f'<text x="{PAD}" y="50" font-size="12" font-family="{FONT}" fill="#6b5236">{escape(b["place"])} · ранг/класс: {escape(str(b["rank"]))} · доступ: {escape(b["access"])} · сетка 1 клетка = 4 м</text>']
    x0 = PAD
    for f in floors:
<<<<<<< HEAD
        oy = head + 22
        o.append(f'<text x="{x0:.1f}" y="{oy - 8:.1f}" font-size="12" font-style="italic" font-family="{FONT}" fill="#6b5236">'
=======
        oy = head + 22 + top_extra
        top_in = any(len(d) > 3 and d[3] == "in" and d[2] == "h" and abs(d[1]) < 1e-6 for d in f.get("doors", []))
        o.append(f'<text x="{x0:.1f}" y="{oy - (22 if top_in else 8):.1f}" font-size="12" font-style="italic" font-family="{FONT}" fill="#6b5236">'
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
                 f'{escape(f["name"])} — {f["w"] * 4:g}×{f["h"] * 4:g} м</text>')
        # сетка
        for i in range(int(f["w"]) + 1):
            o.append(f'<line x1="{x0 + i * M:.1f}" y1="{oy:.1f}" x2="{x0 + i * M:.1f}" y2="{oy + f["h"] * M:.1f}" stroke="#c9b48c" stroke-width=".6" stroke-dasharray="2 3"/>')
        for j in range(int(f["h"]) + 1):
            o.append(f'<line x1="{x0:.1f}" y1="{oy + j * M:.1f}" x2="{x0 + f["w"] * M:.1f}" y2="{oy + j * M:.1f}" stroke="#c9b48c" stroke-width=".6" stroke-dasharray="2 3"/>')
        rooms = sorted(f["rooms"], key=lambda r: (0 if r[5] == "outdoor" else 1, -r[2] * r[3]))
        for r in rooms:
            x, y, w, h, name, t = r[:6]
            col = ROOM_TYPES[t][0]
            rx, ry = x0 + x * M, oy + y * M
            if t == "outdoor":
                o.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{w * M:.1f}" height="{h * M:.1f}" fill="{col}" stroke="#8a6a44" stroke-width="1.3" stroke-dasharray="6 4"/>')
            else:
                o.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{w * M:.1f}" height="{h * M:.1f}" fill="{col}" stroke="{INK}" stroke-width="3.2"/>')
                if t == "vein":
                    for k in range(0, int((w + h) * M), 10):
                        o.append(f'<line x1="{rx + max(0, k - h * M):.1f}" y1="{ry + min(k, h * M):.1f}" x2="{rx + min(k, w * M):.1f}" y2="{ry + max(0, k - w * M):.1f}" stroke="#4fb8b0" stroke-width=".7" opacity=".55"/>')
                if t == "hidden":
                    for k in range(0, int((w + h) * M), 12):
                        o.append(f'<line x1="{rx + max(0, k - h * M):.1f}" y1="{ry + min(k, h * M):.1f}" x2="{rx + min(k, w * M):.1f}" y2="{ry + max(0, k - w * M):.1f}" stroke="#5a4838" stroke-width=".7" opacity=".5"/>')
        for d in f.get("doors", []):
            o.append(door(d, x0, oy, f["rooms"]))
        for mk in f.get("marks", []):
            o.append(icon(mk[2], x0 + mk[0] * M, oy + mk[1] * M))
        mpx = [(x0 + mk[0] * M, oy + mk[1] * M) for mk in f.get("marks", [])]
        for r in rooms:
            x, y, w, h, name, t = r[:6]
            if len(r) > 6:  # явная точка подписи (для комнат с вложенными зонами)
                lx, ly = r[6]
                lw = min(w, 3) * M
                o.append(room_label(x0 + lx * M - lw / 2, oy + ly * M - M / 2, lw, M, name))
            else:
<<<<<<< HEAD
                o.append(room_label(x0 + x * M, oy + y * M, w * M, h * M, name, mpx))
        x0 += f["w"] * M + GAP * M
    # масштаб
    sy = head + 22 + max(fh) + 22
=======
                o.append(room_label(x0 + x * M, oy + y * M, w * M, h * M, name, mpx, f"{b['id']}/{f['name']}"))
        x0 += f["w"] * M + GAP * M
    # масштаб
    sy = head + top_extra + 22 + max(fh) + 22
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
    o.append(f'<rect x="{PAD}" y="{sy:.1f}" width="{M}" height="5" fill="{INK}"/><rect x="{PAD + M}" y="{sy:.1f}" width="{M}" height="5" fill="none" stroke="{INK}"/>')
    o.append(f'<text x="{PAD + 2 * M + 8}" y="{sy + 6:.1f}" font-size="11" font-family="{FONT}" fill="{INK}">0 — 4 — 8 м</text>')
    # легенда
    ly = sy + 26
    for i, (kind, key) in enumerate(legend_items):
        cx = PAD + (i % cols) * 270
        cy = ly + (i // cols) * 20
        if kind == "room":
            col, label = ROOM_TYPES[key]
            o.append(f'<rect x="{cx}" y="{cy - 9}" width="18" height="12" fill="{col}" stroke="{INK}" stroke-width="1.2"/>')
        elif kind == "mark":
            label = MARKS[key]
            o.append(icon(key, cx + 9, cy - 3, 6.5))
        else:
            label = "вход"
            o.append(f'<path d="M{cx + 3},{cy + 2} L{cx + 15},{cy + 2} L{cx + 9},{cy - 8} Z" fill="#a8322a"/>')
        o.append(f'<text x="{cx + 24}" y="{cy + 1}" font-size="11" font-family="{FONT}" fill="{INK}">{escape(label)}</text>')
    o.append("</svg>")
    return "\n".join(o)


# ---------------------------------------------------------------- каталог в доке

def catalog(spec: dict) -> str:
    out = []
    by_group: dict[str, list] = {}
    for b in spec["buildings"]:
        by_group.setdefault(b["group"], []).append(b)
    n = 0
    for g in spec["groups"]:
        items = by_group.get(g["key"], [])
        if g.get("level") == 2:
            out.append(f"\n## {g['title']}\n")
            if g.get("intro"):
                out.append(g["intro"] + "\n")
        else:
            out.append(f"\n### {g['title']}\n")
            if g.get("intro"):
                out.append(g["intro"] + "\n")
        for b in items:
            n += 1
            sz = " + ".join(f"{f['name']} {f['w'] * 4:g}×{f['h'] * 4:g} м" for f in b["floors"])
            out.append(f"\n#### {b['title']}\n")
            out.append(f"`{b['id']}` · {b['place']} · ранг/класс {b['rank']} · доступ **{b['access']}** · {sz}\n")
            if b.get("img"):
                out.append(f"![Концепт: {b['title']}](assets/buildings/{b['img']})\n")
            out.append(f"![План: {b['title']}](assets/buildings/plans/{b['id']}.svg)\n")
            out.append(f"- **Экстерьер:** {b['ext']}")
            out.append(f"- **Интерьер и маршрут:** {b['int']}")
            out.append(f"- **Игровое:** {b['game']}")
            out.append(f"- **Жилы:** {b['vein']}")
            if b.get("note"):
                out.append(f"- **Примечание:** {b['note']}")
            out.append("")
    out.insert(0, f"_Каталог сгенерирован `tools/building-plans/make_plans.py` из `buildings.json`: {n} строений. Править спеку, а не этот раздел._\n")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--png", default=None)
    a = ap.parse_args()
    spec = json.load(open(SPEC, encoding="utf-8"))
    errs = check(spec)
    for e in errs:
        print("ОШИБКА:", e)
    if errs:
        return 1
    print(f"спека OK: {len(spec['buildings'])} строений")
    if a.check:
        return 0
    os.makedirs(OUT_DIR, exist_ok=True)
    for b in spec["buildings"]:
        svg = render(b)
        p = os.path.join(OUT_DIR, b["id"] + ".svg")
        open(p, "w", encoding="utf-8").write(svg)
        if a.png:
            import resvg_py  # type: ignore
            os.makedirs(a.png, exist_ok=True)
            fonts = [os.path.join(os.path.dirname(__import__("matplotlib").__file__), "mpl-data", "fonts", "ttf")]
            png = resvg_py.svg_to_bytes(svg_string=svg, font_dirs=fonts, serif_family="DejaVu Serif")
            open(os.path.join(a.png, b["id"] + ".png"), "wb").write(bytes(png))
    if os.path.exists(DOC):
        s = open(DOC, encoding="utf-8").read()
        A, B = "<!-- CATALOG:BEGIN -->", "<!-- CATALOG:END -->"
        if A in s and B in s:
            s = s[: s.index(A) + len(A)] + "\n" + catalog(spec) + "\n" + s[s.index(B):]
            open(DOC, "w", encoding="utf-8").write(s)
            print("каталог в доке 19 обновлён")
    print(f"SVG: {len(spec['buildings'])} → {os.path.relpath(OUT_DIR, ROOT)}")
<<<<<<< HEAD
=======
    if LABEL_HITS:
        print(f"подписи поверх значков: {len(LABEL_HITS)}")
        for h in LABEL_HITS:
            print("  -", h)
>>>>>>> 350379041e4b28df352f5fc4868a62119d914013
    return 0


if __name__ == "__main__":
    sys.exit(main())
