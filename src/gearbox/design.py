"""Every dimension of the gearbox.  Pure maths, no CAD.

All the part data is here: change a dimension in this file only.

z = 0 is the motor face, +z points to the output.  Names ending in _d are diameters, _r radii, _z heights.
A dimension is computed here ONCE; parts/, checks.py and bom.py only read it.
`fit` is the hole compensation (HOLE_COMP), `contour` the contour compensation (CONTOUR_COMP).  Bought parts that are
not printable (motor, nut, ball bearings, screws) get neither.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from .config import ConfigError, make_config

MIN_WALL = 0.8                 # 2 lines of a 0.4 mm nozzle

NEMA17 = SimpleNamespace(size=42.3, chamfer=5.0, length=40.0, pilot_d=22, pilot_h=2, pitch=31, hole_d=3.0,
                         hole_depth=4.5, shaft_d=5, shaft_l=15)
NEMA23_PITCH = 47.14
M3 = SimpleNamespace(d=3.0, nut_af=5.5, nut_h=2.4, sun_tap_d=2.6)
LUG_ANGLES = (0, 90, 180, 270)


class Design:
    def __init__(self, cfg=None):
        self.cfg = c = cfg if cfg is not None else make_config()
        self.fit, self.contour = c.fit_hole, c.contour_comp
        self.bushing_output = c.output_support == "bushing"
        self.planet_bearings = c.planet_support == "bearing"
        self._gears()
        self._stack()
        self._plate()
        self._carrier()
        self._cap()
        self._sun()
        self._planet_support()
        self._output_support()
        self._loose_parts()
        problems = [f"{name}: còn {value:.2f} mm, cần ít nhất {low:g} mm. {hint}".strip()
                    for name, value, low, hint in self.limits() if value < low - 1e-9]
        if problems:
            raise ConfigError(problems)

    # ------------------------------------------------------------------ gears
    def _gears(self):
        self.m = m = 1.0
        self.zs, self.zp, self.zr = zs, zp, zr = 16, 20, 56
        self.n = 3
        self.ratio = 1 + zr / zs
        self.a = m * (zs + zp) / 2                       # centre distance = radius of the planet pins
        self.pin_angles = (90, 210, 330)
        self.tooth_thin = self.fit / 4                   # tooth thinning per flank, backlash per mesh = fit
        self.tooth_tip_cut = self.fit / 4                # tooth tip shortening

    # ------------------------------------------------------------------ axial stack-up
    def _stack(self):
        self.floor_z, self.ring_h, self.w = 6, 12, 10
        self.gear_z1 = self.floor_z + self.ring_h        # tops of ring, sun and planets
        self.gear_z0 = self.gear_z1 - self.w
        self.boss_z = self.floor_z + self.ring_h - self.w
        self.wall_z = self.floor_z + 6                   # half of the ring sits in the plate, half in the cap
        self.carrier_z0 = self.gear_z1 + 0.6
        self.disc_t = 5.4                               # rim thickened 0.4 mm upward; the output seat stays put
        self.out_z0 = self.carrier_z0 + 5 + 0.6
        self.out_h = 12                                  # 6908 / bushing height
        self.bearing_top_z = self.out_z0 + self.out_h
        self.cap_z1 = self.bearing_top_z + 1.7
        self.shaft_z1 = self.cap_z1 + 2.5
        self.height = self.cap_z1

    # ------------------------------------------------------------------ motor plate, ring key, plate washer
    def _plate(self):
        fit, contour = self.fit, self.contour
        self.housing_od = 65 + 2 * 5
        self.ring_od = 65 + contour
        self.ring_seat_d = 65 + fit
        self.lug_r, self.lug_d, self.lug_angles = 76 / 2, 10, LUG_ANGLES
        self.lug_key_angles, self.lug_key_depth, self.lug_key_h = (0, 180), 2.75, 0.65
        self.lug_slot_grow, self.lug_slot_h = fit / 2, self.lug_key_h + fit
        self.bore_d = 40 + 2 * fit
        self.boss_d = 53.5
        self.motor_thr_d = M3.d + fit
        self.motor_csk_d, self.motor_csk_h = 5.6 + fit, 3.1
        self.nema23_csk_z = self.floor_z - self.motor_csk_h
        self.screw_hole_d = M3.d + fit
        self.nut_pocket_af, self.nut_pocket_h = M3.nut_af + fit, M3.nut_h + fit
        self.key_d, self.key_r = 4.0 + contour, 65 / 2 - 1.5 + 4.0 / 2
        self.key_angle = self.cfg.ring_key_angle
        self.key_h = self.wall_z - self.floor_z
        self.key_hole_d = 4.0 + fit
        # plate washer: only used when this stage sits on another gearbox
        self.washer_z0 = 2.8
        self.washer_h = self.boss_z - self.washer_z0
        self.washer_od, self.washer_bore_d = 40 + contour, 14 + fit
        self.washer_tab_r, self.washer_tab_w = 21.2 + contour / 2, 10.0 + contour
        self.washer_seat_r, self.washer_seat_w = 21.2 + fit, 10.0 + 2 * fit
        self.washer_angles = LUG_ANGLES
        self.washer_screw_d = self.motor_csk_d           # notches in the rim: the motor screw heads pass through

    # ------------------------------------------------------------------ cap and cap washer
    def _cap(self):
        fit = self.fit
        self.cap_t = self.cap_z1 - self.wall_z
        self.cap_recess_d = 65 + fit
        self.cap_lip_t = 1.5
        self.cap_head_d, self.cap_head_h = 5.0 + fit, 3.1
        self.cap_screw_l = 35
        # Anti-rotation chain, round keys of this radius: cap <- washer <- sleeve <- bushing
        # fit is a diameter allowance, so the groove grows by fit / 2 on the radius.
        self.stack_key, self.stack_key_angle = 0.55, 45
        self.stack_key_fit = self.fit / 2
        self.washer_ring_od = 65 + self.contour
        self.cavity_d = 59.0
        self.cavity_h = self.out_z0 - self.gear_z1

    # ------------------------------------------------------------------ carrier
    def _carrier(self):
        fit = self.fit
        self.disc_d = 58.6                               # cavity stays 59, radial gap 0.2 mm
        self.shaft_d = 40 + self.contour - 0.15           # clearance so the printed shaft enters the 6908 / bushing
        self.pin_hole_d = 6 + fit
        self.pin_hole_depth = 4.4
        self.out_hole_d, self.out_pcd_r, self.out_depth = 6, 22 / 2, 8
        self.out_bore_d, self.out_bore_depth = 5 + fit + 0.1, 8
        self.bore_key, self.bore_key_angle = 1.0, 45
        self.carrier_key_comp = fit
        # two radial M3x10 screws clamp the driven shaft
        self.out_screw_angles, self.out_screw_z = (45, 135), 5
        self.out_screw_tap_d, self.out_screw_cb_d = M3.sun_tap_d, 5 + fit
        self.out_screw_l = 10
        self.out_screw_cb_r0 = 5 / 2 + self.out_screw_l

    # ------------------------------------------------------------------ sun
    def _sun(self):
        self.sun_z0 = NEMA17.pilot_h + 0.4
        self.hub_h, self.hub_d = self.gear_z0 - self.sun_z0, 12
        self.sun_hole_comp = self.fit + 0.1
        self.sun_bore = NEMA17.shaft_d + self.sun_hole_comp
        self.grub_angles = (45, 135)
        self.grub_z = self.hub_h / 2
        self.grub_tap_d = M3.sun_tap_d
        self.motor_screw_l = 8

    # ------------------------------------------------------------------ inside the planets
    def _planet_support(self):
        fit, contour = self.fit, self.contour
        self.planet_bore = 8 + fit
        self.pin_l = self.carrier_z0 + self.pin_hole_depth - self.gear_z0
        # Printed shim on each pin, in the gap between the planet and the carrier disc.
        self.pin_washer_h, self.pin_washer_od = 0.5, 10.0
        self.pin_washer_bore = (3 if self.planet_bearings else 6) + fit
        if self.planet_bearings:
            self.pin_d = 3 + contour
            self.bearing_693 = SimpleNamespace(od=8, bore=3, h=4)
            self.tube_od, self.tube_bore, self.tube_l = 5 + contour, 3 + fit, self.w - 2 * 4
            self.sleeve_od, self.sleeve_bore, self.sleeve_h = 6 + contour, 3 + fit, self.pin_hole_depth
        else:
            self.pin_d = 6 + contour
            self.bushing_od, self.bushing_bore, self.bushing_h = 8 + contour, 6 + 3 * fit, 10

    # ------------------------------------------------------------------ between the cap washer and the output shaft
    def _output_support(self):
        fit, contour = self.fit, self.contour
        seat = 62                                        # OD of the 6908; the printed sleeve takes the same place
        self.seat_d = seat + fit
        if self.bushing_output:
            self.bush40_od, self.bush40_bore = 44 + contour, 40 + 3 * fit + 0.1
            self.sleeve62_od, self.sleeve62_bore = seat + contour, 44 + fit
            self.support_name = "Bạc đồng 40x44x12"
        else:
            self.bearing_od, self.bearing_bore = seat, 40
            self.support_name = "Vòng bi 6908 (40x62x12)"

    # ------------------------------------------------------------------ optional D-flat key for motor / driven shaft
    def _loose_parts(self):
        fit, contour = self.fit, self.contour
        self.shaft_key_flat_x = 4.5 - NEMA17.shaft_d / 2 + fit / 2
        self.shaft_key_r = NEMA17.shaft_d / 2 + contour / 2
        self.shaft_key_rib_w = self.bore_key + contour
        self.shaft_key_tip_r = NEMA17.shaft_d / 2 + self.bore_key
        self.shaft_key_l = 8
        self.motor_flat_x = 4.5 - NEMA17.shaft_d / 2     # flat of the D shaft (bought: no compensation)

    # ------------------------------------------------------------------ rules
    def limits(self):
        """(name, actual, minimum, hint).  Checked for every configuration, also in the browser."""
        a = math.radians(self.key_angle)
        key = (self.key_r * math.cos(a), self.key_r * math.sin(a))
        h = NEMA23_PITCH / 2
        nema23 = min(math.dist(key, (sx * h, sy * h)) for sx in (-1, 1) for sy in (-1, 1))
        return [
            ("Thành vòng đệm nắp quanh ổ trục ra",
             (self.washer_ring_od - self.seat_d) / 2 - (self.stack_key + self.stack_key_fit if self.bushing_output else 0),
             MIN_WALL, "Giảm bù lỗ."),
            ("Thành sun quanh lỗ trục", self.m * self.zs / 2 - 1.25 * self.m - self.sun_bore / 2, MIN_WALL, "Giảm bù lỗ."),
            ("Thành planet quanh ổ đỡ", self.m * self.zp / 2 - 1.25 * self.m - self.planet_bore / 2, MIN_WALL, "Giảm bù lỗ."),
            ("Nhựa giữa rãnh chốt ring và lỗ NEMA23", nema23 - (self.key_hole_d + self.motor_csk_d) / 2, MIN_WALL,
             "Đổi góc chốt ring."),
        ]
