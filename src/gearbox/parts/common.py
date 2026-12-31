"""Small geometry helpers shared by the parts."""
from __future__ import annotations

import math

from build123d import Align, Box, Cylinder, Edge, Face, Pos, RegularPolygon, Rot, Solid, Vector, Wire, extrude

BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(d, h, z=0.0, x=0.0, y=0.0):
    """Cylinder of diameter d from z to z + h."""
    return Pos(x, y, z) * Cylinder(d / 2, h, align=BOTTOM)


def tube(od, idm, h, z=0.0):
    return cyl(od, h, z) - cyl(idm, h, z)


def polar(r, deg):
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def hexagon(af, h, z=0.0, x=0.0, y=0.0, rot=0.0):
    """Hexagonal prism, af = across flats, a corner points to `rot`."""
    return Pos(x, y, z) * Rot(0, 0, rot) * extrude(RegularPolygon(af / math.sqrt(3), 6), h)


def radial_box(r0, r1, width, deg, h, z=0.0, x=0.0, y=0.0):
    """Block spanning radius r0..r1, `width` wide, centred on the ray at angle `deg` from (x, y)."""
    return Pos(x, y, z) * Rot(0, 0, deg) * Pos((r0 + r1) / 2, 0, 0) * Box(r1 - r0, width, h, align=BOTTOM)


def radial_arc(r, depth, deg, h, z=0.0):
    """Round key or groove: a cylinder whose axis is on the circle of radius r, so it reaches `depth` past it."""
    return cyl(2 * depth, h, z, *polar(r, deg))


def prism(wire, h, z=0.0):
    return Pos(0, 0, z) * Solid.extrude(Face(wire), Vector(0, 0, h))


def twisted_prism(wire, h, z, twist_deg, sections=8):
    """Loft the same outline, rotated evenly from z to z + h.  twist_deg is the turn of the top face."""
    if abs(twist_deg) < 1e-9:
        return prism(wire, h, z)
    wires = []
    for i in range(sections + 1):
        t = i / sections
        wires.append(Pos(0, 0, z + h * t) * Rot(0, 0, twist_deg * t) * wire)
    return Solid.make_loft(wires, ruled=True)


def extrude_edges(edges, h, z=0.0):
    return prism(Wire(edges), h, z)


def arc(cx, cy, r, a0, a1):
    """Counter-clockwise arc from angle a0 to a1 (radians)."""
    at = lambda a: Vector(cx + r * math.cos(a), cy + r * math.sin(a), 0)
    return Edge.make_three_point_arc(at(a0), at((a0 + a1) / 2), at(a1))


def line(p, q):
    return Edge.make_line(Vector(p[0], p[1], 0), Vector(q[0], q[1], 0))


def single(shape):
    """Boolean results come back as compounds: return the one solid, or fail loudly."""
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"expected 1 solid, got {len(solids)}")
    return solids[0]


__all__ = ["BOTTOM", "arc", "cyl", "extrude_edges", "hexagon", "line", "polar", "prism", "radial_arc", "radial_box", "single", "tube", "twisted_prism"]
