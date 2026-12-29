"""Planet carrier with the output shaft."""
from __future__ import annotations

from .common import cyl, polar, radial_groove, single


def carrier(d):
    top = d.shaft_z1 - d.carrier_z0
    body = cyl(d.disc_d, d.disc_t)
    body += cyl(d.shoulder_d, d.bearing_z0 - d.carrier_z0)       # touches the inner race only
    body += cyl(d.shaft_d, top)
    for i in range(d.n):
        body -= cyl(d.pin_hole_d, d.pin_hole_depth, 0, *polar(d.a, 360 * i / d.n))
    if d.relief_depth > 0:
        body -= cyl(d.relief_d, d.relief_depth)
    z = top - d.out_depth
    holes = [(d.out_bore_d, 0.0, 0.0)] + [(d.out_hole_d, *polar(d.out_pcd_r, deg)) for deg in (0, 90, 180, 270)]
    for dia, x, y in holes:
        body -= cyl(dia, d.out_depth, z, x, y)
        if d.groove > 0:
            body -= radial_groove(dia, d.groove, 45, d.out_depth, z, x, y)
    return single(body)
