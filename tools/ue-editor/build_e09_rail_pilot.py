#!/usr/bin/env python3
"""Legacy East helpers. The old production writer has been retired."""
import hashlib
import json
import math
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path.insert(0, str(HERE))
import build_cradle_sketch as cradle  # noqa: E402
import build_kit_meshes as kit  # noqa: E402
import east  # noqa: E402

base = cradle.base
WEST = "/Game/HOE/Art/Environment/West/Meshes/"
ASHWOOD = "/Game/HOE/Art/Environment/Ashwood/Meshes/"
PREFIX = "E09_Pilot_"
FOLDER = "East/E09 Rail Pilot"
HUB_LABELS = ("Station_pristan", "Station_shlyuz", "Station_strelka", "Station_most")


def log(msg):
    u.log("[E09-BUILD] " + msg)


def xyz(v):
    return v.x, v.y, v.z


def asset(path):
    obj = u.EditorAssetLibrary.load_asset(path)
    if not obj:
        raise RuntimeError("Missing existing asset: " + path)
    return obj


def confirm_backup():
    if os.environ.get("HOE_E09_ALLOW_ADD") != "1":
        raise RuntimeError("An explicit additive map write is required (HOE_E09_ALLOW_ADD=1)")
    backup = Path(os.environ["HOE_E09_BACKUP"]).resolve(strict=True)
    if not backup.is_relative_to(SAVED.resolve()):
        raise RuntimeError("Use a verified project-local snapshot")
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    rel = "HOE/Content/HOE/Maps/Province_West.umap"
    rec = next(r for r in manifest["files"] if r[0] == rel)
    if len(manifest["files"]) < 1000:
        raise RuntimeError("Checkpoint does not cover the World Partition packages")
    for path in (ROOT / rel, backup / rel):
        if hashlib.sha256(path.read_bytes()).hexdigest() != rec[2]:
            raise RuntimeError("Level and checkpoint differ: " + str(path))
    return backup


def save_pilot_level(levels, backup):
    """Do not let Save Current Level silently save dirty legacy WP packages."""
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    content = "HOE/Content/"
    level = content + "HOE/Maps/Province_West.umap"
    originals = [(p, size, sha) for p, size, sha in manifest["files"] if p.startswith(content) and p != level]
    protected = {"/Game/" + p.removeprefix(content).rsplit(".", 1)[0] for p, _, _ in originals}
    dirty = {p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()}
    legacy = sorted(protected & dirty)
    if legacy:
        raise RuntimeError(f"Refusing level save: {len(legacy)} original packages are dirty, e.g. {legacy[:3]}. Keep the checkpoint.")
    if not levels.save_current_level():
        raise RuntimeError("Could not save the existing gameplay level")
    changed = []
    for name, size, sha in originals:
        p = ROOT / name
        if not p.is_file() or p.stat().st_size != size or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            changed.append(name)
    if changed:
        raise RuntimeError(f"Level save rewrote {len(changed)} protected packages, e.g. {changed[:3]}. Do not accept this save.")


def coach():
    m = kit.Mesh(921)
    underframe(m)
    for side in (-1, 1):
        y = side * 252
        windows = (-722, -347, -118, 118, 347, 722)
        holes = [(-655, -455, 110, 336), (455, 655, 110, 336)] + [(x - 39, x + 39, 219, 302) for x in windows]
        kit.slab_wall(m, "PaintTeal", -800, 800, y, 110, 344, holes)
        for x in windows:
            kit.window_x(m, x, y, 260, 78, 83, side, "PaintCream")
        for x in (-655, -455, 455, 655):
            m.box("Timber", (x, y, 223), (8, 24, 226))
        for x in (-555, 555):
            m.box("FreshWood", (x, side * 280, 84), (184, 47, 9))
        for x in (-340, -110, 110, 340):
            m.box("CabWood", (x, side * 163, 151), (76, 110, 14))
            m.box("CabWood", (x - 34, side * 163, 182), (8, 110, 64))
        for x0, x1 in ((-800, -655), (-455, 455), (655, 800)):
            m.box("Brass", ((x0 + x1) * 0.5, side * 263, 189), (x1 - x0, 3, 5))
    for x in (-792, 792):
        m.box("PaintTeal", (x, 0, 227), (16, 496, 234))
    kit.arch_roof(m, "BlackMetal", -819, 819, 267, 344, 34)
    for x in (-365, 0, 365):
        m.tube("Brass", (x, 0, 374), (x, 0, 394), 14, 18, 10)
    return m


def underframe(m):
    m.box("BlackMetal", (0, 0, 76), (1590, 315, 36))
    for side in (-1, 1):
        m.box("Steel", (0, side * 248, 86), (1595, 22, 35))
    for end in (-1, 1):
        m.box("PaintRust", (end * 796, 0, 88), (18, 508, 34))
        for y in (-146, 146):
            m.tube("BlackMetal", (end * 800, y, 86), (end * 841, y, 86), 20, 20, 12)
    for x in (-544, 544):
        kit.bogie(m, x)
    for k in range(40):
        m.box("FreshWood" if k % 4 == 0 else "Timber", (-780 + k * 40, 0, 105), (39, 501, 10))


def flatcar():
    m = kit.Mesh(922)
    underframe(m)
    for side in (-1, 1):
        for x in (-736, -520, -299, 299, 520, 736):
            m.box("PaintRust", (x, side * 247, 142), (10, 14, 63))
        for x in (-502, 502):
            m.box("Timber", (x, side * 249, 132), (476, 9, 37))
    for end in (-1, 1):
        m.box("Timber", (end * 768, 0, 147), (12, 476, 60))
    return m


def build_bodies():
    """Use the same rail-kit frame, wheels and old material instances, but new single-storey bodies."""
    old = base.MESH_DIR
    stats = []
    base.MESH_DIR = kit.KIT + "/Meshes"
    try:
        for name, fn in (("SM_Kit_E09LocalCoach", coach), ("SM_Kit_E09LocalFlatcar", flatcar)):
            path = base.MESH_DIR + "/" + name
            geom = fn()
            triangles = sum(len(p[3]) for p in geom.parts.values())
            if not u.EditorAssetLibrary.does_asset_exist(path):
                dyn, slots = base.to_dynamic(geom)
                materials = {}
                for slot in slots:
                    directory, table = (kit.KIT + "/Materials", kit.SURFACES) if slot in kit.SURFACES else (base.MAT_DIR, base.SURFACES)
                    materials[slot] = asset(directory + "/" + table[slot][0])
                mesh = base.write_static_mesh(name, dyn, materials, slots, "none")
                if not mesh or not u.EditorAssetLibrary.save_loaded_asset(mesh, False):
                    raise RuntimeError("Cannot save new body " + name)
            stats.append({"asset": path, "triangles_in_source": triangles})
    finally:
        base.MESH_DIR = old
    return stats


def descriptors():
    v = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    return v[1] if isinstance(v, tuple) else v


def near_actors(ds, around):
    load = []
    boxes = []
    for d in ds:
        label = str(d.get_editor_property("label"))
        bounds = d.get_editor_property("bounds")
        lo = xyz(bounds.get_editor_property("min"))
        hi = xyz(bounds.get_editor_property("max"))
        if label in HUB_LABELS or label == "RailNetwork_West":
            load.append(d.get_editor_property("guid"))
        if max(hi[0] - lo[0], hi[1] - lo[1]) < 100000 and lo[0] - 34000 <= around[0] <= hi[0] + 34000 and lo[1] - 34000 <= around[1] <= hi[1] + 34000:
            boxes.append((label, lo, hi))
            load.append(d.get_editor_property("guid"))
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    return boxes


def old_clear(boxes, x, y, margin, skip=()):
    return all(math.hypot(max(0, a[0]-x, x-b[0]), max(0, a[1]-y, y-b[1])) >= margin
               for label,a,b in boxes if label not in skip and "Fog" not in label and b[2]-a[2] > 20)


def near_segment(x, y, a, b):
    vx,vy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((x-a[0])*vx+(y-a[1])*vy)/max(1,vx*vx+vy*vy)))
    return math.hypot(x-a[0]-t*vx,y-a[1]-t*vy)


def terrain_trace(world, xy, ground, *, check_old=False):
    x, y = xy
    def got(z): return u.Vector(x,y,z)
    hits = u.SystemLibrary.line_trace_multi_for_objects(world, got(ground + 4200), got(ground - 4200),
                   [u.ObjectTypeQuery.OBJECT_TYPE_QUERY1], False, [], u.DrawDebugTrace.NONE, True)
    if isinstance(hits, tuple) and len(hits) == 2 and isinstance(hits[0],bool): hits=hits[1]
    found = False
    for hit in hits or []:
        h = hit.to_tuple()
        actor = next((obj for obj in h if isinstance(obj,u.Actor)),None)
        if isinstance(actor,u.LandscapeProxy) and abs(h[4].z-ground) <= 125: found=True
        elif check_old and actor and not actor.get_actor_label().startswith(PREFIX) and ground+25 < h[4].z < ground+710:
            return False
    return found


def pose_on(mesh, label, sub, at, dims=None, yaw=0.0, pitch=0.0, top=False, solid=True):
    """Top or bottom of a real prefab, not its arbitrary mesh pivot."""
    bounds=mesh.get_bounding_box()
    low=xyz(bounds.get_editor_property("min")); high=xyz(bounds.get_editor_property("max"))
    size=[b-a for a,b in zip(low,high)]
    scale=tuple(d/max(1,n) if d else 1.0 for d,n in zip(dims or (0,0,0),size))
    x,y,z=at
    z -= (high[2] if top else low[2])*scale[2]
    a=base.place_mesh(mesh,PREFIX+label,"",(x,y,z),yaw)
    a.set_actor_scale3d(u.Vector(*scale))
    a.set_actor_rotation(u.Rotator(pitch=pitch,yaw=yaw,roll=0),False)
    a.set_folder_path(FOLDER+"/"+sub)
    a.set_editor_property("tags",["HoeE09Pilot"])
    c=a.static_mesh_component
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    c.set_editor_property("can_ever_affect_navigation",solid)
    return a


def run():
    raise RuntimeError("Legacy East generation retired. Do not reapply build_e09_rail_pilot to Province_West.")


if __name__ == "__main__":
    run()
