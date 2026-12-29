"""Small geometry helpers shared by the parts."""
from __future__ import annotations

import math

from build123d import Align, Box, Cylinder, Pos, RegularPolygon, Rot, Solid, Vector, extrude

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


def radial_groove(hole_d, size, deg, h, z, x=0.0, y=0.0):
    """Square groove `size` wide and deep in the wall of a hole."""
    length = hole_d / 2 + size
    return Pos(x, y, z) * Rot(0, 0, deg) * Pos(length / 2, 0, 0) * Box(length, size, h, align=BOTTOM)


def single(shape):
    """Boolean results come back as compounds: return the one solid, or fail loudly."""
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"expected 1 solid, got {len(solids)}")
    return solids[0]


__all__ = ["BOTTOM", "Solid", "Vector", "cyl", "hexagon", "polar", "radial_groove", "single", "tube"]
