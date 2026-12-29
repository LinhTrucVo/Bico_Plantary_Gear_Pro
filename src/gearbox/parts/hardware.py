"""Simplified models of the bought parts (assembly view and collision checks only) and the small printed tube."""
from __future__ import annotations

from build123d import Box, Pos, Rot

from ..design import M3, NEMA17
from .common import BOTTOM, cyl, hexagon, single, tube


def motor(d, shaft_deg=0.0):
    """z = 0 is the BOTTOM of the motor body; the mounting face is at NEMA17.length.  shaft_deg turns the shaft."""
    n = NEMA17
    body = Box(n.size, n.size, n.length, align=BOTTOM) + cyl(n.pilot_d, n.pilot_h, n.length)
    shaft = cyl(n.shaft_d, d.shaft_l, n.length)
    if d.d_shaft:
        shaft -= Pos(n.flat - n.shaft_d / 2, 0, n.length + n.pilot_h) * Box(
            n.shaft_d, 2 * n.shaft_d, d.shaft_l, align=(BOTTOM[0].MIN, BOTTOM[1], BOTTOM[2]))
    body += Rot(0, 0, shaft_deg) * shaft
    p = n.pitch / 2
    for x, y in ((p, p), (-p, p), (-p, -p), (p, -p)):
        body -= cyl(M3.d, n.hole_depth, n.length - n.hole_depth, x, y)
    return single(body)


def output_support(d):
    return single(tube(d.support.od, d.support.bore, d.support.width))


def planet_bearing(d):
    return single(tube(8, 3, 4))


def planet_bushing(d):
    return single(tube(8, 6, d.w))


def planet_tube(d):
    """Printed spacer between the inner races of the two 693."""
    return single(tube(5, 3 + d.fit, d.tube_l))


def pin(d):
    return single(cyl(d.pin_d, d.pin_l))


def screw(length):
    """Cap screw, tip at z = 0, head on top."""
    return single(cyl(M3.d, length) + cyl(M3.head_d, M3.head_h, length))


def nut(d):
    return single(hexagon(M3.nut_af, M3.nut_h) - cyl(M3.d, M3.nut_h))
