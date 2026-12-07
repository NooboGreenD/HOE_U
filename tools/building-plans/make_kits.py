#!/usr/bin/env python3
"""Ассет-листы зон: какие SM-модули нужны каждому поселению и влезает ли зона в бюджет 180.

Источники:
  kits.json      — семейства модулей (кит), строение → семейства, зона → семейства и строения;
  buildings.json — планы строений (метки и типы комнат дают интерьерные модули автоматически).

Запуск:
  python3 tools/building-plans/make_kits.py            # пересобрать docs/20 (блок между маркерами)
  python3 tools/building-plans/make_kits.py --check    # только проверка (CI), код 1 при ошибке
  python3 tools/building-plans/make_kits.py --csv PATH # манифест zone,asset,family для импорта в UE

Правила (docs/06 §6, docs/09 §7, docs/13 §15):
  - уникальных SM в зоне ≤ budget_sm (180);
  - имена ASCII, префикс SM_, без пробелов и final_final;
  - каждое строение buildings.json описано в kits.json и стоит хотя бы в одной зоне;
  - каждая метка и тип комнаты плана имеет модуль, и этот модуль есть в каком-то семействе.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
NAME_RE = re.compile(r"^SM_[A-Za-z0-9_]+$")
BAD_RE = re.compile(r"(final_final|copy|new_new)", re.IGNORECASE)
BEGIN, END = "<!-- KITS:BEGIN -->", "<!-- KITS:END -->"


def load():
    kits = json.loads((HERE / "kits.json").read_text(encoding="utf-8"))
    spec = json.loads((HERE / "buildings.json").read_text(encoding="utf-8"))
    return kits, spec


def fam_assets(kits, key):
    f = kits["families"][key]
    return [f["prefix"] + p for p in f["pieces"]]


def owner_map(kits):
    """asset -> семейство (для манифеста и проверки)."""
    own = {}
    for key in kits["families"]:
        for a in fam_assets(kits, key):
            own.setdefault(a, key)
    return own


def building_assets(kits, b):
    """Модули строения: семейства + свои модули + модули из меток и комнат плана."""
    entry = kits["buildings"][b["id"]]
    out = {}
    for key in entry["families"]:
        for a in fam_assets(kits, key):
            out[a] = key
    for a in entry["own"]:
        out[a] = "own:" + b["id"]
    for fl in b["floors"]:
        for r in fl["rooms"]:
            for a in kits["room_assets"].get(r[5], []):
                out.setdefault(a, "plan")
        for m in fl["marks"]:
            for a in kits["mark_assets"].get(m[2], []):
                out.setdefault(a, "plan")
    return out


def analyse(kits, spec):
    errors, warnings = [], []
    bmap = {b["id"]: b for b in spec["buildings"]}
    fams = kits["families"]
    owners = owner_map(kits)

    for key, f in fams.items():
        for a in fam_assets(kits, key):
            if not NAME_RE.match(a) or BAD_RE.search(a):
                errors.append(f"семейство {key}: плохое имя {a}")
    for table in ("mark_assets", "room_assets"):
        for k, names in kits[table].items():
            for a in names:
                if a not in owners:
                    errors.append(f"{table}[{k}]: {a} нет ни в одном семействе")
    marks_used = {m[2] for b in spec["buildings"] for fl in b["floors"] for m in fl["marks"]}
    rooms_used = {r[5] for b in spec["buildings"] for fl in b["floors"] for r in fl["rooms"]}
    for k in sorted(marks_used - set(kits["mark_assets"])):
        errors.append(f"метка плана «{k}» не сопоставлена модулям (mark_assets)")
    for k in sorted(rooms_used - set(kits["room_assets"])):
        errors.append(f"тип комнаты «{k}» не сопоставлен модулям (room_assets)")

    for bid, entry in kits["buildings"].items():
        if bid not in bmap:
            errors.append(f"kits.buildings: {bid} нет в buildings.json")
        for key in entry["families"]:
            if key not in fams:
                errors.append(f"{bid}: неизвестное семейство {key}")
        for a in entry["own"]:
            if not NAME_RE.match(a):
                errors.append(f"{bid}: плохое имя {a}")
    for bid in bmap:
        if bid not in kits["buildings"]:
            errors.append(f"строение {bid} не описано в kits.json")
    if errors:
        return errors, warnings, None

    bassets = {bid: building_assets(kits, bmap[bid]) for bid in bmap}
    zones, placed = [], Counter()
    for z in kits["zones"]:
        assets = {}
        for key in z["families"]:
            if key not in fams:
                errors.append(f"зона {z['id']}: неизвестное семейство {key}")
                continue
            for a in fam_assets(kits, key):
                assets[a] = key
        for bid in z["buildings"]:
            if bid not in bmap:
                errors.append(f"зона {z['id']}: неизвестное строение {bid}")
                continue
            placed[bid] += 1
            for a, src in bassets[bid].items():
                assets.setdefault(a, src)
        zones.append({"zone": z, "assets": assets})
    for bid in bmap:
        if not placed[bid]:
            errors.append(f"строение {bid} не стоит ни в одной зоне")
    in_zones = {a for zz in zones for a in zz["assets"]}
    for key in fams:
        if not any(a in in_zones for a in fam_assets(kits, key)):
            warnings.append(f"семейство {key} не используется ни одной зоной")
        unused = [a for a in fam_assets(kits, key) if a not in in_zones]
        if unused and any(a in in_zones for a in fam_assets(kits, key)):
            warnings.append(f"семейство {key}: детали не стоят ни в одной зоне — " + ", ".join(unused))

    seen = Counter(a for zz in zones for a in zz["assets"])
    budget = kits["budget_sm"]
    for zz in zones:
        n = len(zz["assets"])
        zz["n"] = n
        zz["only_here"] = sorted(a for a in zz["assets"] if seen[a] == 1)
        if n > budget:
            errors.append(f"зона {zz['zone']['id']}: {n} SM > бюджета {budget}")
        elif n > budget * 0.9:
            warnings.append(f"зона {zz['zone']['id']}: {n} SM — запас меньше 10 %")
    return errors, warnings, {"zones": zones, "bassets": bassets, "seen": seen, "bmap": bmap}


def render(kits, data) -> str:
    budget = kits["budget_sm"]
    fams = kits["families"]
    zones, bassets, seen, bmap = data["zones"], data["bassets"], data["seen"], data["bmap"]
    total = len(seen)
    L = [BEGIN, "", "*Блок ниже генерирует `tools/building-plans/make_kits.py` из `kits.json` и `buildings.json`. Руками не править.*", ""]

    L += ["### 2.1 Сводка по зонам", "",
          f"Всего уникальных SM во всех зонах: **{total}**. Бюджет зоны — **{budget}** SM ([06 §6](06_biomes_and_zones.md)).", "",
          "| Зона (док 17) | Ранг | SM / бюджет | Запас | Общих с другими зонами | Только здесь | Строений | MI-скинов |",
          "|---|---|---|---|---|---|---|---|"]
    for zz in zones:
        z, n = zz["zone"], zz["n"]
        only = len(zz["only_here"])
        shared = n - only
        bar = "✅" if n <= budget * 0.9 else ("⚠️" if n <= budget else "❌")
        L.append(f"| {z['title']} · §{z['doc17']} | {z['rank']} | {bar} {n} / {budget} | {budget - n} | "
                 f"{shared} ({round(100 * shared / n)} %) | {only} | {len(z['buildings'])} | {len(z['mi'])} |")
    L += ["", "«Общих» — модули, которые стоят ещё хотя бы в одной зоне (словарь 13 §3 переиспользуется); «только здесь» — ландмарки и региональные модули.", ""]

    L += ["### 2.2 Семейства модулей", "",
          "Имя модуля = префикс + деталь. Размер — по сетке 400 см; материал — MI тримов (13 §3.4), не новая геометрия.", "",
          "| Семейство | Что | Деталей | Зон | Детали |", "|---|---|---|---|---|"]
    for key, f in fams.items():
        nz = sum(1 for zz in zones if any(a in zz["assets"] for a in fam_assets(kits, key)))
        pieces = ", ".join(f["pieces"])
        extra = (" — " + f["note"]) if f.get("note") else ""
        size = f" ({f['size']})" if f.get("size") else ""
        L.append(f"| `{key}` | {f['title']}{size}{extra} | {len(f['pieces'])} | {nz} | `{f['prefix']}` + {pieces} |")
    L.append("")

    L += ["### 2.3 Метки плана → модули интерьера", "",
          "Метки и типы комнат с планов (19 §1.8) превращаются в модули автоматически, поэтому новый план сразу попадает в смету зоны.", "",
          "| Метка / комната | Модули |", "|---|---|"]
    for k, names in kits["mark_assets"].items():
        L.append(f"| метка `{k}` | " + (", ".join(f"`{a}`" for a in names) if names else "— (актор, не меш)") + " |")
    for k, names in kits["room_assets"].items():
        L.append(f"| комната `{k}` | " + (", ".join(f"`{a}`" for a in names) if names else "—") + " |")
    L.append("")

    L += ["### 2.4 Зоны", ""]
    for zz in zones:
        z = zz["zone"]
        L += [f"#### {z['title']} — {zz['n']} / {budget} SM", ""]
        if z.get("note"):
            L += [z["note"], ""]
        titles = ", ".join(f"{bmap[b]['title']} (`{b}`)" for b in z["buildings"])
        L += [f"- **Строения ({len(z['buildings'])}):** {titles}.",
              "- **Семейства зоны:** " + ", ".join(f"`{k}`" for k in z["families"]) + ".",
              "- **MI-скины:** " + ", ".join(f"`{m}`" for m in z["mi"]) + ".",
              f"- **Только в этой зоне ({len(zz['only_here'])}):** " + (", ".join(f"`{a}`" for a in zz["only_here"]) or "—") + ".", ""]

    L += ["### 2.5 Строения → модули", "",
          "Сколько SM нужно строению целиком и какие модули у него свои (не из общих семейств).", "",
          "| Строение | SM всего | Свои модули |", "|---|---|---|"]
    for bid, assets in bassets.items():
        own = kits["buildings"][bid]["own"]
        L.append(f"| {bmap[bid]['title']} (`{bid}`) | {len(assets)} | " + (", ".join(f"`{a}`" for a in own) or "—") + " |")
    L += ["", END]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--csv", metavar="PATH")
    args = ap.parse_args()
    kits, spec = load()
    errors, warnings, data = analyse(kits, spec)
    for w in warnings:
        print("WARN:", w)
    if errors:
        for e in errors:
            print("ERROR:", e)
        print(f"kits: FAIL ({len(errors)} ошибок)")
        return 1
    for zz in data["zones"]:
        print(f"  {zz['zone']['id']:<10} {zz['n']:>4} / {kits['budget_sm']}  (только здесь {len(zz['only_here'])})")
    print(f"kits: PASS — зон {len(data['zones'])}, строений {len(data['bmap'])}, уникальных SM всего {len(data['seen'])}")
    if args.csv:
        owners = owner_map(kits)
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["zone", "asset", "family"])
            for zz in data["zones"]:
                for a in sorted(zz["assets"]):
                    w.writerow([zz["zone"]["id"], a, owners.get(a, zz["assets"][a])])
        print("csv:", args.csv)
    doc = ROOT / kits["doc"]
    block = render(kits, data)
    text = doc.read_text(encoding="utf-8") if doc.exists() else ""
    if BEGIN not in text or END not in text:
        print(f"ERROR: в {kits['doc']} нет маркеров {BEGIN} … {END}")
        return 1
    new = text[: text.index(BEGIN)] + block + text[text.index(END) + len(END):]
    if args.check:
        if new != text:
            print(f"ERROR: {kits['doc']} устарел — запусти make_kits.py без --check")
            return 1
        return 0
    if new != text:
        doc.write_text(new, encoding="utf-8")
        print("обновлён", kits["doc"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
