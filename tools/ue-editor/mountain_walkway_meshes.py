#!/usr/bin/env python3
"""Spline stairs, exposed-edge landings and genuinely open mountain tunnels."""
import math
import build_kit_meshes as kit
import west_meshes as west

TABLE = {
    "SM_West_MountainStair": (lambda: stair(), "complex"),
    "SM_West_MountainLanding": (lambda: landing(), "complex"),
    # Decorative only: cross-flight railing ends must never capture a walking capsule.
    "SM_West_MountainRail": (lambda: rail(), "none"),
    "SM_West_MountainSupport": (lambda: support(), "complex"),
    "SM_West_MountainFooting": (lambda: footing(), "complex"),
    "SM_West_MountainCobble": (lambda: cobble(), "complex"),
    "SM_West_MountainTunnel": (lambda: tunnel(), "complex"),
    "SM_West_MountainTunnelPortal": (lambda: tunnel(True), "complex"),
    "SM_West_MountainChamber": (lambda: chamber(), "complex"),
    "SM_West_MountainRailLeft": (lambda: rail_side(1.0), "none"),
    "SM_West_MountainRailRight": (lambda: rail_side(-1.0), "none"),
}


def stair():
    """One metre of stairs: eight actual treads, rising one metre along +X."""
    m = kit.Mesh(2601)
    half, thick = 200.0, 20.0
    for i in range(8):
        x0, x1 = i * 100.0 / 8.0, (i + 1) * 100.0 / 8.0
        z0, z1 = i * 100.0 / 8.0, (i + 1) * 100.0 / 8.0
        m.box("GreyWood", ((x0 + x1) / 2.0, 0.0, z1 - thick / 2.0),
              (x1 - x0, half * 2.0, thick))
        if i:
            m.box("Timber", (x0, 0.0, (z0 + z1) / 2.0 - thick),
                  (4.0, half * 2.0 - 8.0, z1 - z0))
    # Structural stringers follow the incline and remain below the tread surface.
    for side in (-1.0, 1.0):
        m.tube("Timber", (0.0, side * 155.0, -30.0), (100.0, side * 155.0, 70.0), 11.0, 11.0, 4)
    return m


def landing():
    m = kit.Mesh(2602)
    for y in range(-175, 200, 50):
        m.box("GreyWood", (50.0, float(y), -10.0), (100.0, 47.0, 20.0))
    for side in (-1.0, 1.0):
        m.box("Timber", (50.0, side * 160.0, -32.0), (100.0, 22.0, 28.0))
    return m


def rail():
    """A metre of side railings; scale along the true three-dimensional segment."""
    m = kit.Mesh(2603)
    for side in (-1.0, 1.0):
        y = side * 185.0
        for x in (5.0, 95.0):
            m.box("Timber", (x, y, 52.0), (12.0, 12.0, 104.0))
        for z in (48.0, 100.0):
            m.box("GreyWood", (50.0, y, float(z)), (110.0, 10.0, 10.0))
    return m


def support():
    m = kit.Mesh(2604)
    m.box("Timber", (0.0, 0.0, -50.0), (36.0, 36.0, 100.0))
    m.box("GreyWood", (0.0, 0.0, -8.0), (60.0, 54.0, 16.0))
    return m


def footing():
    m = kit.Mesh(2605)
    m.box("Stone", (0.0, 0.0, -25.0), (85.0, 85.0, 50.0))
    m.box("GreyWood", (0.0, 0.0, 4.0), (48.0, 48.0, 8.0))
    return m


def rail_side(side):
    """One exposed-edge rail; there is never a second rail inside a tunnel."""
    m = kit.Mesh(2606 if side < 0 else 2607)
    y = side * 190.0
    for x in (8.0, 92.0):
        m.box("Timber", (x, y, 52.0), (12.0, 12.0, 104.0))
    for z in (48.0, 100.0):
        m.box("GreyWood", (50.0, y, float(z)), (100.0, 10.0, 10.0))
    return m


def cobble():
    """One metre of flush cobblestone, 4 m wide including low curbs."""
    m = kit.Mesh(2608)
    m.box("Stone", (50.0, 0.0, -10.0), (100.0, 400.0, 20.0))
    for ix in range(4):
        for iy in range(12):
            m.box("Ashlar", (12.5 + ix * 25.0, -165.0 + iy * 30.0, 0.0), (23.0, 28.0, 4.0))
    for side in (-1.0, 1.0):
        m.box("WetStone", (50.0, side * 190.0, 9.0), (100.0, 20.0, 22.0))
    return m


def tunnel(portal=False):
    """One metre of a barrel tunnel with 3.2 x 5.4 m clear interior."""
    m = kit.Mesh(2609 if not portal else 2610)
    inner, outer, spring = 160.0, 200.0, 380.0
    thick = 65.0 if portal else 42.0
    for side in (-1.0, 1.0):
        m.box("Ashlar", (50.0, side * (inner + thick / 2.0), (spring - 20.0) / 2.0),
              (100.0, thick, spring + 20.0))
        if portal:
            m.box("WetStone", (50.0, side * 205.0, 150.0), (120.0, 90.0, 340.0))
    steps = 16
    for i in range(steps):
        a, b = math.pi * i / steps, math.pi * (i + 1) / steps
        p0 = (inner * math.cos(a), spring + inner * math.sin(a))
        p1 = (inner * math.cos(b), spring + inner * math.sin(b))
        q0 = (outer * math.cos(a), spring + outer * math.sin(a))
        q1 = (outer * math.cos(b), spring + outer * math.sin(b))
        center = (50.0, 0.0, spring + 120.0)
        # Inner/outer barrel surfaces and the two visible voussoir rims.
        m.face("Ashlar", [(0.0, p0[0], p0[1]), (100.0, p0[0], p0[1]),
                          (100.0, p1[0], p1[1]), (0.0, p1[0], p1[1])], center)
        m.face("Stone", [(0.0, q0[0], q0[1]), (100.0, q0[0], q0[1]),
                         (100.0, q1[0], q1[1]), (0.0, q1[0], q1[1])], center)
        for x in (0.0, 100.0):
            m.face("WetStone" if portal else "Ashlar", [(x, p0[0], p0[1]), (x, q0[0], q0[1]),
                                                         (x, q1[0], q1[1]), (x, p1[0], p1[1])], center)
    if portal:
        m.box("WetStone", (50.0, 0.0, 588.0), (120.0, 60.0, 35.0))
    return m


def chamber():
    """A 4 m long turning room with 6.4 m clear width and two open exits."""
    m = kit.Mesh(2611)
    length, inner, outer, spring, thick = 400.0, 320.0, 400.0, 380.0, 80.0
    m.box("Stone", (200.0, 0.0, -12.0), (length, 640.0, 24.0))
    for ix in range(16):
        for iy in range(16):
            m.box("Ashlar", (12.5 + ix * 25.0, -300.0 + iy * 40.0, 1.0), (23.0, 38.0, 4.0))
    for side in (-1.0, 1.0):
        m.box("Ashlar", (200.0, side * (inner + thick / 2.0), spring / 2.0),
              (length, thick, spring))
        m.box("WetStone", (200.0, side * 322.0, 38.0), (length, 12.0, 76.0))
    for i in range(20):
        a, b = math.pi * i / 20.0, math.pi * (i + 1) / 20.0
        p0 = (inner * math.cos(a), spring + inner * math.sin(a))
        p1 = (inner * math.cos(b), spring + inner * math.sin(b))
        q0 = (outer * math.cos(a), spring + outer * math.sin(a))
        q1 = (outer * math.cos(b), spring + outer * math.sin(b))
        center = (200.0, 0.0, spring + 140.0)
        m.face("Ashlar", [(0.0, p0[0], p0[1]), (length, p0[0], p0[1]),
                          (length, p1[0], p1[1]), (0.0, p1[0], p1[1])], center)
        m.face("Stone", [(0.0, q0[0], q0[1]), (length, q0[0], q0[1]),
                         (length, q1[0], q1[1]), (0.0, q1[0], q1[1])], center)
    kit.lantern(m, 200.0, 0.0, 420.0, 80.0)
    return m


def materials():
    out = {slot: west.base.eal.load_asset(west.base.MAT_DIR + "/" + values[0]) for slot, values in west.base.SURFACES.items()}
    out.update({slot: west.base.eal.load_asset(kit.KIT + "/Materials/" + values[0]) for slot, values in kit.SURFACES.items()})
    out.update({slot: west.base.eal.load_asset(west.ROOT + "/Materials/" + values[0]) for slot, values in west.SURFACES.items()})
    return out


def build(only=None):
    selected = {name: value for name, value in TABLE.items() if only is None or name in only}
    old = west.base.MESH_DIR
    west.base.MESH_DIR = west.MESH_DIR
    try:
        mats = materials()
        for name, (fn, collision) in selected.items():
            mesh = fn()
            dyn, slots = west.base.to_dynamic(mesh)
            if any(mats.get(slot) is None for slot in slots):
                raise RuntimeError("Missing existing walkway material for " + name)
            sm = west.base.write_static_mesh(name, dyn, mats, slots, collision)
            west.base.set_simple_collision(sm, collision, mesh)
            if not west.base.eal.save_loaded_asset(sm, False):
                raise RuntimeError("Could not save walkway mesh " + name)
    finally:
        west.base.MESH_DIR = old
    return {name: west.base.eal.load_asset(west.MESH_DIR + "/" + name) for name in selected}
