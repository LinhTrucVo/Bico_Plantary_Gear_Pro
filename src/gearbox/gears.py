"""Involute gear outlines and planetary kinematics.  parts/gears.py extrudes the same outlines the collision sweep checks.

The outlines are the FreeCAD involute profile, with every tooth tip shortened by `tip_cut` and every flank offset by `thin`.
"""
from __future__ import annotations

import math

import numpy as np
from build123d import Edge, Face, Vector, Wire

from . import involute

# involute.py expects degrees and converts to radians itself.  Changing this changes every tooth.
PRESSURE_ANGLE_DEG = 20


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


def gear_wire(module, teeth, internal, thin, tip_cut, solid=True):
    """Closed outline in the XY plane.  internal=True gives the cavity of a ring gear.

    solid=True uses a face offset: same outline as the wire offset, but the wire offset tears the mesh of many tooth counts.
    Collision checks use the wire offset, which is much faster and matches the face outline.
    """
    builder = _Builder()
    make = involute.CreateInternalGear if internal else involute.CreateExternalGear
    make(builder, module, teeth, PRESSURE_ANGLE_DEG, addCoeff=(0.6 if internal else 1.0) - tip_cut / module)
    wire = Wire(builder.edges)
    if not thin:
        return wire
    amount = thin if internal else -thin
    if not solid:
        return wire.offset_2d(amount)
    face = Face(wire).offset_2d(amount)
    if isinstance(face, list):
        face = face[0]
    return face.outer_wire()


def sun_wire(d):
    return gear_wire(d.m, d.zs, False, d.tooth_thin, d.tooth_tip_cut)


def planet_wire(d):
    return gear_wire(d.m, d.zp, False, d.tooth_thin, d.tooth_tip_cut)


def ring_wire(d):
    return gear_wire(d.m, d.zr, True, d.tooth_thin, d.tooth_tip_cut)


_PHASE = {}
_POLY = {}


def outline(d, teeth, internal):
    """Cached collision polygon of one gear outline."""
    key = (d.m, teeth, internal, d.tooth_thin, d.tooth_tip_cut)
    if key not in _POLY:
        _POLY[key] = polygon(gear_wire(d.m, teeth, internal, d.tooth_thin, d.tooth_tip_cut, solid=False))
    return _POLY[key]


def _mesh_hits(d, sun, planet, ring, phase, carrier_deg=0.0, stop_early=False):
    """Outline penetrations of the three planets at one carrier angle.  Polygons are built once by the caller."""
    sun_tip, planet_tip, ring_tip = (f(np.hypot(*p.T)) for f, p in ((np.max, sun), (np.max, planet), (np.min, ring)))
    sun_rot = carrier_deg * d.ratio
    spin = phase + carrier_deg * (1 - d.zr / d.zp)
    s = moved(sun, sun_rot)
    hits = 0
    for base in d.pin_angles:
        ang = carrier_deg + base
        centre = np.array([d.a * math.cos(math.radians(ang)), d.a * math.sin(math.radians(ang))])
        p = moved(planet, spin, *centre)
        r = np.hypot(p[:, 0], p[:, 1])
        near = lambda q: q[np.hypot(*(q - centre).T) < planet_tip + 0.1]
        hits += int(inside(p[r < sun_tip + 0.1], s).sum() + inside(near(s), p).sum())
        hits += int((~inside(p[r > ring_tip - 0.1], ring)).sum() + inside(near(ring), p).sum())
        if stop_early and hits:
            return hits
    return hits


def mesh_phase(d):
    """Planet rotation at carrier 0 that lets all three planets mesh.  None if no rotation works.

    The old rule, half a planet tooth, is right for the reviewed 16/20/56 set and wrong for many other counts.
    """
    key = (d.m, d.zs, d.zp, d.zr, d.tooth_thin, d.tooth_tip_cut, d.a)
    if key in _PHASE:
        return _PHASE[key]
    sun, planet, ring = outline(d, d.zs, False), outline(d, d.zp, False), outline(d, d.zr, True)
    pitch = 360 / d.zp
    steps = 12
    travel = 360 / d.zs / d.ratio

    def clear(phase, sweep):
        angles = (k * travel / steps for k in range(steps)) if sweep else (0.0,)
        return all(_mesh_hits(d, sun, planet, ring, phase, ang, stop_early=True) == 0 for ang in angles)

    found = None
    tried = []
    phases = [180 / d.zp, 0.0]
    phases += [pitch * i / 24 for i in range(24)]
    # A wrong phase usually hits at carrier 0, so reject those before the 12-step sweep.
    for phase in phases:
        if any(abs(phase - t) < 1e-9 for t in tried):
            continue
        tried.append(phase)
        if clear(phase, False) and clear(phase, True):
            found = phase
            break
    _PHASE[key] = found
    return found


def pose(d, carrier_deg=0.0):
    """Ring fixed.  Returns (sun rotation, [(planet position angle, planet rotation), ...]) in degrees."""
    positions = [carrier_deg + a for a in d.pin_angles]
    phase = mesh_phase(d)
    if phase is None:
        phase = 180 / d.zp
    spin = phase + carrier_deg * (1 - d.zr / d.zp)
    return carrier_deg * d.ratio, [(p, spin) for p in positions]


# ---------------------------------------------------------------------- collision sweep
def polygon(wire, n=8):
    """Outline -> dense polygon (N x 2), edges chained end to start."""
    # wire.edges() is already in order for these gear outlines.  order_edges() sorts them and is much slower.
    edges = list(wire.edges())
    if edges:
        ends = [(e.position_at(0), e.position_at(1)) for e in edges]
        gap = max(min((a1 - b0).length, (a1 - b1).length, (a0 - b0).length, (a0 - b1).length)
                  for (a0, a1), (b0, b1) in zip(ends, ends[1:] + ends[:1]))
        if gap > 1e-4:
            edges = list(wire.order_edges())
    chains = []
    for e in edges:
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
    if d.direct:
        return 0
    sun, planet, ring = outline(d, d.zs, False), outline(d, d.zp, False), outline(d, d.zr, True)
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
