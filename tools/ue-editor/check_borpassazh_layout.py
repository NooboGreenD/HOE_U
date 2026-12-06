#!/usr/bin/env python3
"""Consistency check for the "Bor-Passazh" prototype layout (no Unreal needed).

Compares three sources of truth that must stay identical:
  1. C++   HOE/Source/HOE/Private/Level/HoeLevelBootstrapSubsystem.cpp  (runtime bootstrap)
  2. Python tools/ue-editor/build_borpassazh_level.py LAYOUT          (editor .umap builder)
  3. Docs  docs/LEVEL_BORPASSAZH_PROTOTYPE.md section 2 table          (spec)
  4. Map   docs/borpassazh_layout.json (optional; written in the editor by
           tools/ue-editor/export_borpassazh_layout.py) - the real hand-tuned .umap

Usage:
  python3 tools/ue-editor/check_borpassazh_layout.py            # exit code 0 = OK
  python3 tools/ue-editor/check_borpassazh_layout.py --suggest  # print LAYOUT rows taken from the map export
"""
import importlib.util
import json
import os
import re
import sys
import types
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CPP = os.path.join(ROOT, "HOE", "Source", "HOE", "Private", "Level", "HoeLevelBootstrapSubsystem.cpp")
PY = os.path.join(ROOT, "tools", "ue-editor", "build_borpassazh_level.py")
DOC = os.path.join(ROOT, "docs", "LEVEL_BORPASSAZH_PROTOTYPE.md")
MAP_JSON = os.path.join(ROOT, "docs", "borpassazh_layout.json")
TOL_CM = 1.0
TOL_DEG = 1.0

YAW_BY_ROT = {"FacePlayer": 180.0, "Forward.Rotation()": 0.0, "FRotator::ZeroRotator": 0.0}


def _key(cls, x, y, z, yaw):
    return (cls, round(x), round(y), round(z), round(yaw) % 360)


def _offset(expr):
    """Evaluate 'Origin - Right * 380.0f + Forward * 120.0f' with Forward=+X, Right=+Y."""
    x = y = 0.0
    for sign, axis, val in re.findall(r"([+-])\s*(Right|Forward)\s*\*\s*([0-9.]+)f?", expr):
        v = float(val) * (-1.0 if sign == "-" else 1.0)
        if axis == "Forward":
            x += v
        else:
            y += v
    return x, y


def from_cpp():
    src = open(CPP, encoding="utf-8").read()
    body = src[src.index("::BuildBorPassazhLevel(UWorld*"):]
    body = body[: body.index("::BuildBorPassazhLevelInCurrentWorld")]
    out = []
    m = re.search(r"StationPos\s*=\s*(Origin[^;]+);", body)
    yaw = re.search(r"StationRot\([^,]+,\s*Forward\.Rotation\(\)\.Yaw\s*([+-]\s*[0-9.]+)f?", body)
    if m and yaw:
        x, y = _offset(m.group(1))
        out.append(_key("HoeStationHub", x, y, 0.0, float(yaw.group(1).replace(" ", ""))))
    pat = re.compile(r"SpawnGroundedAt\(World,\s*A(\w+)::StaticClass\(\),\s*(Origin[^,]*),\s*([^,]+?),\s*([0-9.]+)f?\)")
    for cls, expr, rot, height in pat.findall(body):
        x, y = _offset(expr)
        out.append(_key(cls, x, y, float(height), YAW_BY_ROT.get(rot.strip(), float("nan"))))
    return out


def from_python():
    stub = types.ModuleType("unreal")
    sys.modules.setdefault("unreal", stub)
    spec = importlib.util.spec_from_file_location("build_borpassazh_level", PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return [_key(*row) for row in mod.LAYOUT]


def from_doc():
    out = []
    row = re.compile(r"^\|[^|]*\|\s*`A(\w+)`\s*\|\s*`\(([-0-9.]+),\s*([-0-9.]+),\s*([-0-9.]+)\)`\s*\|\s*([^|]*)\|\s*([0-9.]+)\s*\|")
    for line in open(DOC, encoding="utf-8"):
        m = row.match(line.strip())
        if not m:
            continue
        cls, x, y, _z, yaw_txt, height = m.groups()
        yaw_txt = yaw_txt.strip()
        if "вход" in yaw_txt:
            yaw = 180.0
        else:
            n = re.search(r"-?[0-9.]+", yaw_txt)
            yaw = float(n.group(0)) if n else None
        out.append((cls, round(float(x)), round(float(y)), round(float(height)), None if yaw is None else round(yaw) % 360))
    return out


def _cmp_doc(reference, doc):
    """Doc rows with yaw '—' (None) match any yaw."""
    errors = []
    pool = list(reference)
    for row in doc:
        hit = next((r for r in pool if r[:4] == row[:4] and (row[4] is None or r[4] == row[4])), None)
        if hit is None:
            errors.append("doc row not in C++: %s" % (row,))
        else:
            pool.remove(hit)
    errors += ["C++ actor missing in doc: %s" % (r,) for r in pool]
    return errors


def _yaw_delta(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def from_map_json():
    """HOE actors from the editor export: (class, x, y, z, yaw, pitch, roll, label)."""
    if not os.path.isfile(MAP_JSON):
        return None
    data = json.load(open(MAP_JSON, encoding="utf-8"))
    out = []
    for a in data.get("actors", []):
        if not a.get("is_hoe"):
            continue
        x, y, z = a["location"]
        r = a["rotation"]
        out.append((a["class"], x, y, z, r["yaw"], r["pitch"], r["roll"], a.get("label", "")))
    return out


def _cmp_map(py_rows, map_rows):
    """Greedy nearest same-class matching; report drift beyond tolerance."""
    errors = []
    layout_classes = {r[0] for r in py_rows}
    pool = [m for m in map_rows if m[0] in layout_classes]
    for cls, x, y, z, yaw in py_rows:
        cands = [m for m in pool if m[0] == cls]
        if not cands:
            errors.append("map has no %s (layout expects it at (%.0f, %.0f))" % (cls, x, y))
            continue
        m = min(cands, key=lambda c: (c[1] - x) ** 2 + (c[2] - y) ** 2)
        pool.remove(m)
        d_xy = ((m[1] - x) ** 2 + (m[2] - y) ** 2) ** 0.5
        d_z = abs(m[3] - z)
        d_yaw = _yaw_delta(m[4], yaw)
        tilt = max(abs(m[5]), abs(m[6]))
        if d_xy > TOL_CM or d_z > TOL_CM or d_yaw > TOL_DEG or tilt > TOL_DEG:
            errors.append(
                "map drift %-26s '%s': layout (%.0f, %.0f, %.0f) yaw %.0f -> map (%.1f, %.1f, %.1f) yaw %.1f"
                " pitch %.1f roll %.1f  [dXY %.1f cm, dZ %.1f cm, dYaw %.1f deg]"
                % (cls, m[7], x, y, z, (yaw + 180.0) % 360.0 - 180.0, m[1], m[2], m[3], m[4], m[5], m[6], d_xy, d_z, d_yaw))
    errors += ["map has extra %s '%s' at (%.1f, %.1f, %.1f) - not in layout" % (m[0], m[7], m[1], m[2], m[3]) for m in pool]
    others = sorted({m[0] for m in map_rows if m[0] not in layout_classes})
    if others:
        print("note: map also contains HOE classes outside the layout: %s" % ", ".join(others))
    return errors


def suggest():
    rows = from_map_json()
    if rows is None:
        print("no %s - run export_borpassazh_layout.py in the editor first" % os.path.relpath(MAP_JSON, ROOT))
        return 1
    print("LAYOUT = [  # from %s" % os.path.relpath(MAP_JSON, ROOT))
    for cls, x, y, z, yaw, pitch, roll, label in rows:
        extra = "" if max(abs(pitch), abs(roll)) <= TOL_DEG else "  # pitch %.1f roll %.1f" % (pitch, roll)
        print('    (%-28s %7.1f, %7.1f, %6.1f, %6.1f),  # %s%s' % ('"%s",' % cls, x, y, z, yaw, label, extra))
    print("]")
    return 0


def main():
    if "--suggest" in sys.argv:
        return suggest()
    cpp, py, doc = from_cpp(), from_python(), from_doc()
    errors = []
    if not cpp:
        errors.append("could not parse any actors from C++")
    missing_py = Counter(cpp) - Counter(py)
    extra_py = Counter(py) - Counter(cpp)
    errors += ["Python LAYOUT missing (vs C++): %s" % (k,) for k in missing_py.elements()]
    errors += ["Python LAYOUT extra   (vs C++): %s" % (k,) for k in extra_py.elements()]
    errors += _cmp_doc(cpp, doc)

    map_rows = from_map_json()
    if map_rows is not None:
        errors += _cmp_map(py, map_rows)

    print("C++ actors: %d | Python LAYOUT: %d | doc rows: %d | map export: %s"
          % (len(cpp), len(py), len(doc), "absent" if map_rows is None else "%d HOE actors" % len(map_rows)))
    if errors:
        print("LAYOUT MISMATCH:")
        for e in errors:
            print("  - " + e)
        return 1
    print("OK: C++ bootstrap, editor builder, spec%s are identical." % ("" if map_rows is None else " and the real map"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
