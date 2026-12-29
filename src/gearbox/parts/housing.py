"""Static printed parts: plate, ring key, spacer ring, cap."""
from __future__ import annotations

from ..design import NEMA17
from .common import cyl, hexagon, polar, single, tube


def plate(d):
    """Bolts to the motor.  Holds the lower half of the ring; M3 nuts sit in pockets under the 4 lugs."""
    body = cyl(d.housing_od, d.wall_z)
    for deg in d.lug_angles:
        body += cyl(d.lug_d, d.wall_z, 0, *polar(d.lug_r, deg))
    body -= cyl(d.ring_seat_d, d.wall_z, d.floor_z)
    body += cyl(d.boss_d, d.boss_z - d.floor_z, d.floor_z)
    body -= cyl(d.pilot_d, d.boss_z)
    p = NEMA17.pitch / 2
    for x, y in ((p, p), (-p, p), (-p, -p), (p, -p)):
        body -= cyl(d.m3_hole_d, d.boss_z, 0, x, y)
        body -= cyl(d.m3_head_d, d.boss_z, d.motor_seat_z, x, y)
    for deg in d.lug_angles:
        x, y = polar(d.lug_r, deg)
        body -= cyl(d.m3_hole_d, d.wall_z, 0, x, y)
        body -= hexagon(d.nut_af, d.nut_depth, 0, x, y, deg)
    body -= cyl(d.key_hole_d, d.key_h, d.floor_z, *polar(d.key_r, d.key_angle))
    return single(body)


def ring_key(d):
    return single(cyl(d.key_d, d.key_h))


def spacer(d):
    """Sits on the ring and carries the outer race of the output bearing on a thin web."""
    web_z = d.spacer_h - d.web_t
    return single(tube(d.ring_od, d.cavity_d, web_z) + tube(d.ring_od, d.lip_d, d.web_t, web_z))


def cap(d):
    """Diameters only grow from the top down, so it prints upside down without supports."""
    z = lambda h: h - d.wall_z                    # the cap starts at the top of the plate wall
    top = z(d.cap_z1)
    body = cyl(d.housing_od, top)
    for deg in d.lug_angles:
        body += cyl(d.lug_d, top, 0, *polar(d.lug_r, deg))
    body -= cyl(d.ring_seat_d, z(d.bearing_z0) + 0.1)
    body -= cyl(d.seat_d, z(d.lip_z))
    body -= cyl(d.lip_d, top)
    for deg in d.lug_angles:
        x, y = polar(d.lug_r, deg)
        body -= cyl(d.m3_hole_d, top, 0, x, y)
        body -= cyl(d.m3_head_d, d.cap_head_depth, top - d.cap_head_depth, x, y)
    return single(body)
