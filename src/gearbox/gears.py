"""Involute gear outlines and planetary kinematics.  parts/gears.py extrudes the same outlines the collision sweep checks.

The outlines reproduce common/gear_profile.py of the original FreeCAD project: the FreeCAD involute profile, with every
tooth tip shortened by `tip_cut` and every flank offset by `thin`.
"""
from __future__ import annotations

import math

import numpy as np
from build123d import Edge, Vector, Wire

from . import involute

# Degrees.  The original passes math.radians(20) to a FreeCAD function that expects degrees, so the gears it prints
# have a 0.349 deg pressure angle, not 20.  Kept on purpose: this project reproduces the original exactly.
PRESSURE_ANGLE_DEG = math.radians(20)


class _Builder:
    """The subset of FreeCAD's FCWireBuilder that involute.py needs, producing build123d edges."""

    def __init__(self):
        self.pos, self.theta, self.edges = None, 0.0, []

    def _to(self, p):
        x, y = involute.rotate(p, self.theta)
        return Vector(x, y, 0)

    def move(self, p):
        self.pos = Vector(p[0], p[1], 0)

    def line(self, p):
        end = self._to(p)
        self.edges.append(Edge.make_line(self.pos, end))
        self.pos = end

    def arc(self, p, r, sweep):
        end = self._to(p)
        mid = _arc_midpoints((end.X, end.Y), (self.pos.X, self.pos.Y), r)[sweep]
        self.edges.append(Edge.make_three_point_arc(self.pos, Vector(*mid, 0), end))
        self.pos = end

    def curve(self, *points):
        poles = [self.pos] + [self._to(p) for p in points]
        self.edges.append(Edge.make_bezier(*poles))
        self.pos = poles[-1]

    def close(self):
        pass


def _arc_midpoints(p1, p2, r):
    """The two candidate mid points of an arc of radius r through p1 and p2 (same maths as FreeCAD's midpoints)."""
    vx, vy = p2[0] - p1[0], p2[1] - p1[1]
    b = math.hypot(vx, vy)
    v = (vx / b, vy / b)
    angle = math.acos(b ** 2 / (2 * b * r))
    out = []
    for sign in (1, -1):
        wx, wy = involute.rotate(v, sign * angle)
        c = (p1[0] + r * wx, p1[1] + r * wy)
        mx, my = (p1[0] + p2[0]) / 2 - c[0], (p1[1] + p2[1]) / 2 - c[1]
        d = math.hypot(mx, my)
        out.append((c[0] + r * mx / d, c[1] + r * my / d))
    return out


def gear_wire(module, teeth, internal, thin, tip_cut):
    """Closed outline in the XY plane.  internal=True gives the cavity of a ring gear."""
    builder = _Builder()
    make = involute.CreateInternalGear if internal else involute.CreateExternalGear
    make(builder, module, teeth, PRESSURE_ANGLE_DEG, addCoeff=(0.6 if internal else 1.0) - tip_cut / module)
    wire = Wire(builder.edges)
    return wire.offset_2d(thin if internal else -thin) if thin else wire


def sun_wire(d):
    return gear_wire(d.m, d.zs, False, d.tooth_thin, d.tooth_tip_cut)


def planet_wire(d):
    return gear_wire(d.m, d.zp, False, d.tooth_thin, d.tooth_tip_cut)


def ring_wire(d):
    return gear_wire(d.m, d.zr, True, d.tooth_thin, d.tooth_tip_cut)


def pose(d, carrier_deg=0.0):
    """Ring fixed.  Returns (sun rotation, [(planet position angle, planet rotation), ...]) in degrees."""
    positions = [carrier_deg + a for a in d.pin_angles]
    # half a planet tooth: with the sun and the ring at 0 deg this is where all three planets mesh
    spin = 180 / d.zp + carrier_deg * (1 - d.zr / d.zp)
    return carrier_deg * d.ratio, [(p, spin) for p in positions]


# ---------------------------------------------------------------------- collision sweep
def polygon(wire, n=8):
    """Outline -> dense polygon (N x 2), edges chained end to start."""
    chains = []
    for e in wire.order_edges():
        count = 2 if e.geom_type.name == "LINE" else n
        chains.append([(q.X, q.Y) for q in (e.position_at(t) for t in np.linspace(0, 1, count))])
    pts = chains[0]
    if min(math.dist(pts[0], chains[1][0]), math.dist(pts[0], chains[1][-1])) < 1e-6:
        pts = pts[::-1]
    for c in chains[1:]:
        if math.dist(pts[-1], c[-1]) < math.dist(pts[-1], c[0]):
            c = c[::-1]
        pts = pts + c[1:]
    return np.array(pts[:-1])


def moved(poly, rot_deg, x=0.0, y=0.0):
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    return poly @ np.array([[c, s], [-s, c]]) + (x, y)


def inside(points, poly):
    """Even-odd test, vectorised."""
    x, y = points[:, 0:1], points[:, 1:2]
    x0, y0 = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    crosses = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return (np.count_nonzero(crosses & (x < xi), axis=1) % 2).astype(bool)


def collisions(d, steps=12, planet_error_deg=0.0):
    """Number of outline points that penetrate another gear while the carrier turns by one sun tooth.  0 = runs freely.

    planet_error_deg deliberately mis-phases the planets; the tests use it to prove that this check can fail.
    """
    sun, planet, ring = (polygon(f(d)) for f in (sun_wire, planet_wire, ring_wire))
    sun_tip, planet_tip, ring_tip = (f(np.hypot(*p.T)) for f, p in ((np.max, sun), (np.max, planet), (np.min, ring)))
    step = 360 / d.zs / d.ratio / steps
    hits = 0
    for k in range(steps):
        sun_rot, planets = pose(d, k * step)
        s = moved(sun, sun_rot)
        for ang, rot in planets:
            centre = np.array([d.a * math.cos(math.radians(ang)), d.a * math.sin(math.radians(ang))])
            p = moved(planet, rot + planet_error_deg, *centre)
            r = np.hypot(p[:, 0], p[:, 1])                                 # only points near the mesh can collide
            near = lambda q: q[np.hypot(*(q - centre).T) < planet_tip + 0.1]
            hits += int(inside(p[r < sun_tip + 0.1], s).sum() + inside(near(s), p).sum())                     # sun <-> planet
            hits += int((~inside(p[r > ring_tip - 0.1], ring)).sum() + inside(near(ring), p).sum())         # planet stays in the ring cavity
    return hits
