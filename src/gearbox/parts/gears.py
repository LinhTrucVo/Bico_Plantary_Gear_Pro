"""Sun, planet and ring gear."""
from __future__ import annotations

from build123d import Plane, Pos, Rot, Solid, Vector

import math

from .. import gears
from .common import cyl, polar, prism, radial_box, single, tube, twisted_prism


def _twist(d, teeth, hand, height=None):
    """Turn of the top face, degrees.  hand is +1 or -1.  height defaults to the tooth width."""
    if not d.helical:
        return 0.0
    radius = d.m * teeth / 2
    return hand * math.degrees((d.w if height is None else height) * math.tan(math.radians(d.helix_deg)) / radius)


def sun(d):
    """Hub at the bottom (motor side), teeth on top.  Round bore with a 1x1 key groove, two M3 grub screws in the hub."""
    teeth = twisted_prism(gears.sun_wire(d), d.w, d.hub_h, _twist(d, d.zs, 1))
    body = tube(d.hub_d, d.sun_bore, d.hub_h) + (teeth - cyl(d.sun_bore, d.w, d.hub_h))
    for deg in d.grub_angles:
        # from the axis outwards, one side only
        x, y = polar(1.0, deg)
        axis = Plane(origin=(0, 0, d.grub_z), x_dir=(0, 0, 1), z_dir=Vector(x, y, 0))
        body -= Solid.make_cylinder(d.grub_tap_d / 2, d.hub_d / 2 + 1, axis)
    r, c = d.sun_bore / 2, d.sun_hole_comp
    body -= radial_box(r - 0.5, r + d.bore_key + c, d.bore_key + c, d.bore_key_angle, d.hub_h + d.w)
    return single(body)


def planet(d):
    body = twisted_prism(gears.planet_wire(d), d.w, 0.0, _twist(d, d.zp, -1))
    return single(body - cyl(d.planet_bore, d.w))


def ring(d):
    """Plain cylinder outside, teeth inside, one round groove for the loose anti-rotation pin."""
    # Internal mesh keeps the planet hand, opposite the sun.
    twist = _twist(d, d.zr, -1, d.ring_h)
    cavity = twisted_prism(gears.ring_wire(d), d.ring_h, 0.0, twist)
    if d.helical:
        # Ring teeth start below the planets.  Turn the cavity so the section at the planet face matches the 2D mesh.
        cavity = Rot(0, 0, -twist * (d.gear_z0 - d.floor_z) / d.ring_h) * cavity
    body = cyl(d.ring_od, d.ring_h) - cavity
    x, y = polar(d.key_r, d.key_angle)
    return single(body - cyl(d.key_hole_d, d.ring_h, 0, x, y))
