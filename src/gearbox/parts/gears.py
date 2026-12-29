"""Sun, planet and ring gear."""
from __future__ import annotations

from build123d import Plane, Pos, Solid, Vector

from .. import gears
from .common import cyl, polar, prism, radial_box, single, tube


def sun(d):
    """Hub at the bottom (motor side), teeth on top.  Round bore with a 1x1 key groove, two M3 grub screws in the hub."""
    body = tube(d.hub_d, d.sun_bore, d.hub_h) + (prism(gears.sun_wire(d), d.w, d.hub_h) - cyl(d.sun_bore, d.w, d.hub_h))
    for deg in d.grub_angles:
        # from the axis outwards, one side only
        x, y = polar(1.0, deg)
        axis = Plane(origin=(0, 0, d.grub_z), x_dir=(0, 0, 1), z_dir=Vector(x, y, 0))
        body -= Solid.make_cylinder(d.grub_tap_d / 2, d.hub_d / 2 + 1, axis)
    r, c = d.sun_bore / 2, d.sun_hole_comp
    body -= radial_box(r - 0.5, r + d.bore_key + c, d.bore_key + c, d.bore_key_angle, d.hub_h + d.w)
    return single(body)


def planet(d):
    return single(prism(gears.planet_wire(d), d.w) - cyl(d.planet_bore, d.w))


def ring(d):
    """Plain cylinder outside, teeth inside, one round groove for the loose anti-rotation pin."""
    body = cyl(d.ring_od, d.ring_h) - prism(gears.ring_wire(d), d.ring_h)
    x, y = polar(d.key_r, d.key_angle)
    return single(body - cyl(d.key_hole_d, d.ring_h, 0, x, y))
