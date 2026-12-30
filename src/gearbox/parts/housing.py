"""Static parts: motor plate, plate washer, ring key, cap washer, cap."""
from __future__ import annotations

import math

from ..design import NEMA17, NEMA23_PITCH
from .common import arc, cyl, extrude_edges, hexagon, line, polar, radial_box, single, tube


def _lug_key(d, deg, h, z, grow=0.0):
    """Anti-slide key of one lug: the lug disc cut by a chord on its counter-clockwise side, trimmed by the body circle."""
    a = math.radians(deg)
    sr, rl, rb = d.lug_r, d.lug_d / 2 + grow, d.housing_od / 2 - grow
    off = d.lug_d / 2 - d.lug_key_depth - grow                     # chord offset from the lug centre
    cx, cy = sr * math.cos(a), sr * math.sin(a)
    ur, ut = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    at = lambda s: (cx + s * ur[0] + off * ut[0], cy + s * ur[1] + off * ut[1])
    p_out = at(math.sqrt(rl ** 2 - off ** 2))
    p_in = at(math.sqrt(rb ** 2 - off ** 2) - sr)
    th = math.acos((rb ** 2 + sr ** 2 - rl ** 2) / (2 * rb * sr))  # lug circle meets body circle at angle a + th
    la0 = a + math.atan2(off, math.sqrt(rl ** 2 - off ** 2))
    la1 = la0 + (math.atan2(rb * math.sin(a + th) - cy, rb * math.cos(a + th) - cx) - la0) % (2 * math.pi)
    ba0 = a + math.asin(off / rb)
    ba1 = ba0 + (a + th - ba0) % (2 * math.pi)
    return extrude_edges([arc(cx, cy, rl, la0, la1), arc(0, 0, rb, ba0, ba1), line(p_in, p_out)], h, z)


def plate(d):
    """Bolts to the motor (NEMA17, or NEMA23 flange).  Lower half of the ring; nuts in pockets under the 4 lugs."""
    lugs = [polar(d.lug_r, g) for g in d.lug_angles]
    body = tube(d.housing_od, d.bore_d, d.floor_z)
    body += tube(d.housing_od, d.ring_seat_d, d.wall_z - d.floor_z, d.floor_z)
    for x, y in lugs:
        body += cyl(d.lug_d, d.wall_z, 0, x, y)
    body += tube(d.boss_d, d.bore_d, d.boss_z - d.floor_z, d.floor_z)
    p = NEMA17.pitch / 2
    for x, y in ((p, p), (-p, p), (-p, -p), (p, -p)):
        body -= cyl(d.motor_thr_d, d.boss_z - d.motor_csk_h, 0, x, y)
        body -= cyl(d.motor_csk_d, d.motor_csk_h, d.boss_z - d.motor_csk_h, x, y)
    p = NEMA23_PITCH / 2
    for x, y in ((p, p), (-p, p), (-p, -p), (p, -p)):
        body -= cyl(d.motor_thr_d, d.nema23_csk_z, 0, x, y)
        body -= cyl(d.motor_csk_d, d.wall_z - d.nema23_csk_z, d.nema23_csk_z, x, y)
    for (x, y), deg in zip(lugs, d.lug_angles):
        body -= cyl(d.screw_hole_d, d.wall_z, 0, x, y)
        body -= hexagon(d.nut_pocket_af, d.nut_pocket_h, 0, x, y, deg)
    body -= cyl(d.key_hole_d, d.key_h, d.floor_z, *polar(d.key_r, d.key_angle))
    for deg in d.washer_angles:
        body -= radial_box(d.bore_d / 2 - 1, d.washer_seat_r, d.washer_seat_w, deg, d.boss_z - d.washer_z0, d.washer_z0)
    for deg in d.lug_key_angles:
        body -= _lug_key(d, deg, d.lug_slot_h, d.wall_z - d.lug_slot_h, d.lug_slot_grow)
    return single(body)


def plate_washer(d):
    """Narrows the plate bore under the planets, four ears rest in the plate notches, the rim clears the motor screws."""
    body = tube(d.washer_od, d.washer_bore_d, d.washer_h)
    for deg in d.washer_angles:
        body += radial_box(d.washer_od / 2 - 1, d.washer_tab_r, d.washer_tab_w, deg, d.washer_h)
    p = NEMA17.pitch / 2
    for x, y in ((p, p), (-p, p), (-p, -p), (p, -p)):
        body -= cyl(d.washer_screw_d, d.washer_h, 0, x, y)
    return single(body)


def ring_key(d):
    return single(cyl(d.key_d, d.key_h))


def cap_washer(d):
    """Sits on the ring: ring stop, carrier cavity and seat of the output bearing (or printed sleeve)."""
    h = d.bearing_top_z - d.gear_z1
    k, ang = d.stack_key, d.stack_key_angle
    body = cyl(d.washer_ring_od, h)
    body -= cyl(d.cavity_d, d.cavity_h)
    body -= cyl(d.seat_d, h - d.cavity_h, d.cavity_h)
    body += radial_box(d.washer_ring_od / 2 - 0.5, d.washer_ring_od / 2 + k, k, ang, h)
    if d.bushing_output:                                # the printed sleeve has a key, the ball bearing does not
        body -= radial_box(d.seat_d / 2 - 0.5, d.seat_d / 2 + k + d.fit, k + d.fit, ang, h - d.cavity_h, d.cavity_h)
    return single(body)


def cap(d):
    """Plain bore for ring and cap washer, a lip on top, two anti-slide keys under the lugs.  Printed upside down."""
    lugs = [polar(d.lug_r, g) for g in d.lug_angles]
    top = d.cap_t
    body = cyl(d.housing_od, top)
    for x, y in lugs:
        body += cyl(d.lug_d, top, 0, x, y)
    body -= cyl(d.cap_recess_d, top)
    body += tube(d.cap_recess_d + 2, d.bore_d, d.cap_lip_t, top - d.cap_lip_t)
    for x, y in lugs:
        body -= cyl(d.screw_hole_d, top, 0, x, y)
        body -= cyl(d.cap_head_d, d.cap_head_h, top - d.cap_head_h, x, y)
    for deg in d.lug_key_angles:
        body += _lug_key(d, deg, d.lug_key_h, -d.lug_key_h)
    r, k = d.cap_recess_d / 2, d.stack_key
    body -= radial_box(r - 0.5, r + k + d.fit, k + d.fit, d.stack_key_angle, d.bearing_top_z - d.wall_z)
    return single(body)
