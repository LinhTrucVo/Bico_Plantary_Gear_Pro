"""Planet carrier with the output shaft."""
from __future__ import annotations

from build123d import Plane, Solid, Vector

from .common import cyl, polar, radial_box, single


def carrier(d):
    top = d.shaft_z1 - d.carrier_z0
    body = cyl(d.disc_d, d.disc_t)
    body += cyl(d.shaft_d, top - d.disc_t, d.disc_t)
    for deg in d.pin_angles:
        body -= cyl(d.pin_hole_d, d.pin_hole_depth, 0, *polar(d.a, deg))
    holes = [(d.out_hole_d, *polar(d.out_pcd_r, deg)) for deg in (0, 90, 180, 270)]
    for dia, x, y in holes:
        body -= cyl(dia, d.out_depth, top - d.out_depth, x, y)
    body -= cyl(d.out_bore_d, d.out_bore_depth, top - d.out_bore_depth)
    if d.motor_shaft_bore_h:
        body -= cyl(d.motor_shaft_bore_d, d.motor_shaft_bore_h)
    for dia, x, y in [(d.out_bore_d, 0.0, 0.0)] + holes:
        k = d.carrier_key_comp
        body -= radial_box(dia / 2 - 0.5, dia / 2 + d.bore_key + k, d.bore_key + k, d.out_key_angle,
                           d.out_bore_depth, top - d.out_bore_depth, x, y)
    for deg in d.out_screw_angles:
        x, y = polar(1.0, deg)
        direction = Vector(x, y, 0)
        for dia, r0, r1 in ((d.out_screw_tap_d, 0, d.out_screw_cb_r0), (d.out_screw_cb_d, d.out_screw_cb_r0, d.shaft_d / 2 + 1)):
            axis = Plane(origin=(x * r0, y * r0, top - d.out_screw_z), x_dir=(0, 0, 1), z_dir=direction)
            body -= Solid.make_cylinder(dia / 2, r1 - r0, axis)
    return single(body)
