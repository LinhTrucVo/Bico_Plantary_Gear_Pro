"""Bushings, bearings, pins, small printed tubes, the shaft key, and simple models of motor, screws and nuts."""
from __future__ import annotations

import math

from ..design import M3
from .common import arc, cyl, extrude_edges, hexagon, line, radial_arc, radial_box, single, tube


def motor(d, shaft_rot=0.0):
    """z = 0 is the mounting face.  D shaft, its flat turned with the sun (shaft_rot, degrees)."""
    n = d.motor
    if n.shape == "square":
        h, c = n.size / 2, n.chamfer
        pts = [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]
        body = extrude_edges([line(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))], n.length, -n.length)
    else:
        body = cyl(n.size, n.length, -n.length)
    if n.pilot_d:
        body += cyl(n.pilot_d, n.pilot_h)
    body += cyl(n.shaft_d, n.shaft_l)
    for x, y in n.holes:
        body -= cyl(n.hole_d, n.hole_depth, -n.hole_depth, x, y)
    if n.flat is not None:
        body -= radial_box(d.motor_flat_x, n.shaft_d, n.shaft_d + 1, d.bore_key_angle + shaft_rot, n.shaft_l - n.pilot_h,
                           n.pilot_h)
    return single(body)


def screw(length, head_d, head_h, diameter=None):
    """Socket head screw, z = 0 is the top of the head."""
    dia = M3.d if diameter is None else diameter
    return single(cyl(dia, length, -head_h - length) + cyl(head_d, head_h, -head_h))


def nut(d):
    return single(hexagon(M3.nut_af, M3.nut_h) - cyl(M3.d, M3.nut_h))


def bushing_planet(d):
    return single(tube(d.bushing_od, d.bushing_bore, d.bushing_h))


def bearing_693(d):
    return single(tube(d.bearing_693.od, d.bearing_693.bore, d.bearing_693.h))


def planet_tube(d):
    """Printed spacer between the two 693."""
    return single(tube(d.tube_od, d.tube_bore, d.tube_l))


def pin_sleeve(d):
    """Printed sleeve: 3 mm pin inside the 6 mm carrier hole."""
    return single(tube(d.sleeve_od, d.sleeve_bore, d.sleeve_h))


def pin(d):
    return single(cyl(d.pin_d, d.pin_l))


def pin_washer(d):
    """Shim on the planet pin, between the planet and the carrier disc."""
    return single(tube(d.pin_washer_od, d.pin_washer_bore, d.pin_washer_h))


def bearing_6908(d):
    return single(tube(d.bearing_od, d.bearing_bore, d.out_h))


def _key_rib(d, od):
    return radial_arc(od / 2, d.stack_key, d.stack_key_angle, d.out_h)


def bushing_40(d):
    return single(tube(d.bush40_od, d.bush40_bore, d.out_h) + _key_rib(d, d.bush40_od))


def sleeve_62(d):
    """Printed sleeve between the cap washer and the bronze bushing: a key rib outside, a key groove inside."""
    body = tube(d.sleeve62_od, d.sleeve62_bore, d.out_h) + _key_rib(d, d.sleeve62_od)
    r, k = d.sleeve62_bore / 2, d.stack_key
    return single(body - radial_arc(r, k + d.stack_key_fit, d.stack_key_angle, d.out_h))


def shaft_key(d, output=False):
    """Fills the flat of a D shaft; its rib sits in the 1x1 groove of the sun bore / carrier bore."""
    if output:
        fx, r, tip = d.out_shaft_key_flat_x, d.out_shaft_key_r, d.out_shaft_key_tip_r
    else:
        fx, r, tip = d.shaft_key_flat_x, d.shaft_key_r, d.shaft_key_tip_r
    hw = d.shaft_key_rib_w / 2
    base = math.radians(d.bore_key_angle)
    cs, sn = math.cos(base), math.sin(base)
    at = lambda u, t: (u * cs - t * sn, u * sn + t * cs)
    a0, a1 = math.asin(hw / r), math.acos(fx / r)
    rim, h = math.sqrt(r ** 2 - hw ** 2), math.sqrt(r ** 2 - fx ** 2)
    edges = [line(at(fx, -h), at(fx, h)), arc(0, 0, r, base + a0, base + a1),
             line(at(rim, hw), at(tip, hw)), line(at(tip, hw), at(tip, -hw)),
             line(at(tip, -hw), at(rim, -hw)), arc(0, 0, r, base - a1, base - a0)]
    return single(extrude_edges(edges, d.shaft_key_l))
