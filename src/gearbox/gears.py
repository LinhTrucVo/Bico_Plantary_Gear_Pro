"""Involute gear outlines and planetary kinematics.  Pure maths (numpy); parts/gears.py turns outlines into solids.

One outline function serves both the CAD model and the collision sweep, so what is checked is what is printed.
"""
from __future__ import annotations

import math

import numpy as np

from .design import PRESSURE_ANGLE


def _inv(x):
    return math.tan(x) - x


def tooth_half_angle(z, m, width, r):
    """Half of the tooth angle at radius r, for a tooth `width` mm thick on the pitch circle."""
    rp = z * m / 2
    rb = rp * math.cos(PRESSURE_ANGLE)
    at = math.acos(min(1.0, rb / r)) if r > rb else 0.0
    return width / (2 * rp) + _inv(PRESSURE_ANGLE) - _inv(at)


def outline(z, m, tip_r, root_r, width, phase=0.0, n=9):
    """Closed counter-clockwise outline as segments ("spline" | "arc" | "line", points).  A tooth is centred on `phase` (rad)."""
    rb = z * m / 2 * math.cos(PRESSURE_ANGLE)
    start = max(rb * 1.0005, root_r)
    # points are denser near the base circle, where the involute bends most
    radii = [start + (tip_r - start) * (k / (n - 1)) ** 1.5 for k in range(n)]
    half = [tooth_half_angle(z, m, width, r) for r in radii]
    at = lambda r, t: (r * math.cos(t), r * math.sin(t))
    pitch = 2 * math.pi / z
    segments = []
    for k in range(z):
        c = phase + k * pitch
        if start > root_r + 1e-6:
            segments.append(("line", [at(root_r, c - half[0]), at(start, c - half[0])]))
        segments.append(("spline", [at(r, c - h) for r, h in zip(radii, half)]))
        segments.append(("arc", [at(tip_r, c - half[-1]), at(tip_r, c), at(tip_r, c + half[-1])]))
        segments.append(("spline", [at(r, c + h) for r, h in zip(reversed(radii), reversed(half))]))
        if start > root_r + 1e-6:
            segments.append(("line", [at(start, c + half[0]), at(root_r, c + half[0])]))
        a0, a1 = c + half[0], c + pitch - half[0]
        segments.append(("arc", [at(root_r, a0), at(root_r, (a0 + a1) / 2), at(root_r, a1)]))
    return segments


def tooth_width(d):
    """Pitch-circle tooth thickness of the sun and the planets: each gives up half of the backlash."""
    return math.pi * d.m / 2 - d.backlash / 2


def sun_outline(d, **kw):
    # phase: with the planets at 0/120/240 deg the sun already meshes at rotation 0
    phase = math.pi / d.zs if d.zp % 2 == 0 else 0.0
    return outline(d.zs, d.m, d.sun_tip_r, d.sun_root_r, tooth_width(d), phase, **kw)


def planet_outline(d, **kw):
    return outline(d.zp, d.m, d.planet_tip_r, d.planet_root_r, tooth_width(d), **kw)


def ring_outline(d, **kw):
    """The CAVITY of the ring gear: an external outline whose teeth are the tooth spaces of the ring."""
    return outline(d.zr, d.m, d.ring_root_r, d.ring_tip_r, math.pi * d.m / 2 + d.backlash / 2, **kw)


def pose(d, carrier_deg=0.0):
    """Ring fixed.  Returns (sun rotation, [(planet position angle, planet rotation), ...]) in degrees."""
    planets = [(carrier_deg + 360 * i / d.n,) for i in range(d.n)]
    return carrier_deg * (1 + d.zr / d.zs), [(p, p * (1 - d.zr / d.zp)) for (p,) in planets]


# ---------------------------------------------------------------------- collision sweep
def polygon(segments):
    """Outline -> dense polygon (N x 2)."""
    pts = []
    for kind, p in segments:
        if kind == "arc":
            r = math.hypot(*p[0])
            a0, a1 = math.atan2(p[0][1], p[0][0]), math.atan2(p[2][1], p[2][0])
            span = (a1 - a0) % (2 * math.pi)
            pts += [(r * math.cos(a0 + span * k / 4), r * math.sin(a0 + span * k / 4)) for k in range(4)]
        else:
            pts += p[:-1]
    return np.array(pts)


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
    sun, planet, ring = (polygon(f(d, n=16)) for f in (sun_outline, planet_outline, ring_outline))
    step = 360 / d.zs / d.ratio / steps
    hits = 0
    for k in range(steps):
        sun_rot, planets = pose(d, k * step)
        s = moved(sun, sun_rot)
        for ang, rot in planets:
            centre = np.array([d.a * math.cos(math.radians(ang)), d.a * math.sin(math.radians(ang))])
            p = moved(planet, rot + planet_error_deg, *centre)
            r = np.hypot(p[:, 0], p[:, 1])                                 # only points near the mesh can collide
            near = lambda q: q[np.hypot(*(q - centre).T) < d.planet_tip_r + 0.1]
            hits += int(inside(p[r < d.sun_tip_r + 0.1], s).sum() + inside(near(s), p).sum())               # sun <-> planet
            hits += int((~inside(p[r > d.ring_tip_r - 0.1], ring)).sum() + inside(near(ring), p).sum())     # planet stays in the ring cavity
    return hits
