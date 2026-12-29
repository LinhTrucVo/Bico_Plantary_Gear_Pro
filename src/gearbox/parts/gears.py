"""Sun, planet and ring gear."""
from __future__ import annotations

from build123d import Box, Edge, Face, Pos, Rot, Solid, Vector, Wire

from .. import gears
from ..design import M3
from .common import BOTTOM, cyl, polar, single


def _prism(segments, h, z=0.0):
    edges = []
    for kind, pts in segments:
        pts = [Vector(x, y, z) for x, y in pts]
        if kind == "spline":
            edges.append(Edge.make_spline(pts))
        elif kind == "arc":
            edges.append(Edge.make_three_point_arc(*pts))
        else:
            edges.append(Edge.make_line(*pts))
    return Solid.extrude(Face(Wire(edges)), Vector(0, 0, h))


def sun(d):
    """Hub at the bottom (motor side), teeth on top.  D bore or round bore, plus grub screw holes in the hub."""
    body = cyl(d.hub_d, d.hub_h) + _prism(gears.sun_outline(d), d.w, d.hub_h)
    total = d.hub_h + d.w
    bore = cyl(d.sun_bore, total)
    if d.d_shaft:
        bore -= Pos(d.sun_flat_x, 0, 0) * Box(d.sun_bore, 2 * d.sun_bore, total, align=(BOTTOM[0].MIN, BOTTOM[1], BOTTOM[2]))
    body -= bore
    for deg in d.grub_angles:
        body -= Pos(0, 0, d.hub_h / 2) * Rot(0, 0, deg) * Rot(0, 90, 0) * cyl(M3.tap_d, d.hub_d)
    return single(body)


def planet(d):
    return single(_prism(gears.planet_outline(d), d.w) - cyl(d.planet_bore, d.w))


def ring(d):
    """Plain cylinder outside, teeth inside, one round groove for the loose anti-rotation pin."""
    body = cyl(d.ring_od, d.ring_h) - _prism(gears.ring_outline(d), d.ring_h)
    x, y = polar(d.key_r, d.key_angle)
    return single(body - cyl(d.key_hole_d, d.ring_h, 0, x, y))
