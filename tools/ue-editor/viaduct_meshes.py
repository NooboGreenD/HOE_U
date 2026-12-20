#!/usr/bin/env python3
"""Modular masonry railway viaduct: 12 m bays, vertical piers, fixed arches.

The arch and deck never stretch vertically. A separate 10 m pier mesh scales from
the arch springing to measured ground; a separate footing embeds in that ground.
"""
import math
import build_kit_meshes as kit

BAY_CM = 1200.0
SPRING_CM = -700.0
RISE_CM = 540.0
PIER_HEIGHT_CM = 1000.0


def prism(m, mat, cross_xz, y0=-250.0, y1=250.0):
    """Extrude a convex XZ cross-section across the railway's width."""
    center = (sum(p[0] for p in cross_xz) / len(cross_xz), (y0 + y1) / 2,
              sum(p[1] for p in cross_xz) / len(cross_xz))
    m.face(mat, [(x, y0, z) for x, z in cross_xz], center)
    m.face(mat, [(x, y1, z) for x, z in cross_xz], center)
    for a, b in zip(cross_xz, cross_xz[1:] + cross_xz[:1]):
        m.face(mat, [(a[0], y0, a[1]), (b[0], y0, b[1]),
                     (b[0], y1, b[1]), (a[0], y1, a[1])], center)


def arch_half(m, left):
    """One half-arch; the adjacent bay supplies the other half of each opening."""
    sign = -1.0 if left else 1.0
    steps = 8
    for i in range(steps):
        # Angles run from the crown at the opening centre to the springing at a pier.
        a0 = (math.pi / 2) * i / steps
        a1 = (math.pi / 2) * (i + 1) / steps
        inner = []
        outer = []
        for a in (a0, a1):
            inner.append((sign * (300.0 + 300.0 * math.cos(a)), SPRING_CM + RISE_CM * math.sin(a)))
            outer.append((sign * (300.0 + 380.0 * math.cos(a)), SPRING_CM + (RISE_CM + 85.0) * math.sin(a)))
        prism(m, "Ashlar", [inner[0], inner[1], outer[1], outer[0]])
        # Thin, slightly darker mortar break between individual voussoirs.
        if i:
            x, z = inner[0]
            for y in (-252.0, 252.0):
                m.box("WetStone", (x, y, z), (8.0, 3.0, 28.0), yaw=sign * math.degrees(a0))


def bay():
    m = kit.Mesh(2401)
    # Flat railway deck, with the top at Z=0 like SM_Kit_Trestle.
    m.box("Stone", (0, 0, -60), (BAY_CM, 540, 120))
    m.box("Ashlar", (0, 0, -135), (BAY_CM, 580, 35))
    for side in (-1, 1):
        m.box("Ashlar", (0, side * 272, 25), (BAY_CM, 28, 50))
        m.box("Stone", (0, side * 272, 57), (BAY_CM, 38, 14))
    for end in (-BAY_CM / 2.0, BAY_CM / 2.0):
        # Projecting caps sit on bay boundaries, where the independent piers are.
        m.box("Ashlar", (end, 0, SPRING_CM - 25), (205, 625, 60))
    arch_half(m, True)
    arch_half(m, False)
    return m


def pier():
    """Pivot at the top; scale Z only, from the springing down to the ground."""
    m = kit.Mesh(2402)
    m.box("Ashlar", (0, 0, -PIER_HEIGHT_CM / 2), (160, 500, PIER_HEIGHT_CM))
    m.box("Stone", (0, 0, -45), (205, 565, 90))
    for side in (-1, 1):
        m.box("Stone", (0, side * 260, -PIER_HEIGHT_CM / 2), (120, 45, PIER_HEIGHT_CM))
    # Recessed masonry courses retain their horizontal world orientation because
    # this mesh is never pitched with the rail grade.
    for z in range(-200, -1000, -200):
        m.box("WetStone", (0, 0, z), (166, 506, 5))
    return m


def footing():
    m = kit.Mesh(2403)
    m.box("Stone", (0, 0, -70), (250, 650, 180))
    m.box("Ashlar", (0, 0, 25), (205, 565, 35))
    return m
