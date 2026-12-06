#!/usr/bin/env python3
"""Consistency check for the "Bor-Passazh" prototype layout (no Unreal needed).

Compares three sources of truth that must stay identical:
  1. C++   HOE/Source/HOE/Private/Level/HoeLevelBootstrapSubsystem.cpp  (runtime bootstrap)
  2. Python tools/ue-editor/build_borpassazh_level.py LAYOUT          (editor .umap builder)
  3. Docs  docs/LEVEL_BORPASSAZH_PROTOTYPE.md section 2 table          (spec)

Usage:  python3 tools/ue-editor/check_borpassazh_layout.py      (exit code 0 = OK)
"""
import importlib.util
import os
import re
import sys
import types
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CPP = os.path.join(ROOT, "HOE", "Source", "HOE", "Private", "Level", "HoeLevelBootstrapSubsystem.cpp")
PY = os.path.join(ROOT, "tools", "ue-editor", "build_borpassazh_level.py")
DOC = os.path.join(ROOT, "docs", "LEVEL_BORPASSAZH_PROTOTYPE.md")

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


def main():
    cpp, py, doc = from_cpp(), from_python(), from_doc()
    errors = []
    if not cpp:
        errors.append("could not parse any actors from C++")
    missing_py = Counter(cpp) - Counter(py)
    extra_py = Counter(py) - Counter(cpp)
    errors += ["Python LAYOUT missing (vs C++): %s" % (k,) for k in missing_py.elements()]
    errors += ["Python LAYOUT extra   (vs C++): %s" % (k,) for k in extra_py.elements()]
    errors += _cmp_doc(cpp, doc)

    print("C++ actors: %d | Python LAYOUT: %d | doc rows: %d" % (len(cpp), len(py), len(doc)))
    if errors:
        print("LAYOUT MISMATCH:")
        for e in errors:
            print("  - " + e)
        return 1
    print("OK: C++ bootstrap, editor builder and spec are identical.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
