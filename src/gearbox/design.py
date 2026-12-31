"""Every dimension of the gearbox.  Pure maths, no CAD.

All the part data is here: change a dimension in this file only.

z = 0 is the motor face, +z points to the output.  Names ending in _d are diameters, _r radii, _z heights.
A dimension is computed here ONCE; parts/, checks.py and bom.py only read it.
`fit` is the hole compensation (HOLE_COMP), `contour` the contour compensation (CONTOUR_COMP).  Bought parts that are
not printable (motor, nut, ball bearings, screws) get neither.

The reviewed gearbox is module 1, NEMA17, spur teeth, ratio 4.5.  That combination keeps the dimensions below unchanged.
Other combinations recompute teeth, housing and the motor mount.  Those combinations are not reviewed.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from .config import ConfigError, make_config
from .motors import MOTORS, NEMA17

MIN_WALL = 0.8                 # 2 lines of a 0.4 mm nozzle

NEMA23_PITCH = 47.14
M3 = SimpleNamespace(d=3.0, nut_af=5.5, nut_h=2.4, sun_tap_d=2.6)
LUG_ANGLES = (0, 90, 180, 270)
HELIX_DEG = 15.0


def choose_teeth(ratio, module, planet_bore, sun_bore=0.0):
    """Smallest sun that matches `ratio`, meshes with 3 planets, and leaves a wall around the bearings."""
    if abs(ratio - 4.5) < 1e-9 and abs(module - 1.0) < 1e-9 and sun_bore <= 5.5:
        return 16, 20, 56
    target = ratio - 1.0
    for zs in range(9, 161):
        zr = round(zs * target)
        if zr <= zs or abs(zr / zs - target) > 0.02:
            continue
        if (zr - zs) % 2 or (zs + zr) % 3:
            continue
        zp = (zr - zs) // 2
        if zp < 9:
            continue
        # planet tip circles must clear each other
        centre = module * (zs + zp) / 2
        tip = module * (zp + 2) / 2
        if 2 * centre * math.sin(math.pi / 3) < 2 * tip + 0.4:
            continue
        if module * zp / 2 - 1.25 * module - planet_bore / 2 < MIN_WALL:
            continue
        if module * zs / 2 - 1.25 * module - sun_bore / 2 < MIN_WALL:
            continue
        return zs, zp, zr
    if ratio >= 15:
        raise ConfigError([f"Tỷ số {ratio:g}:1 không lắp được 3 planet: bánh planet chạm nhau."])
    raise ConfigError([f"Không chọn được số răng cho tỷ số {ratio:g}:1 với module {module:g}."])


class Design:
    def __init__(self, cfg=None):
        self.cfg = c = cfg if cfg is not None else make_config()
        self.fit, self.contour = c.fit_hole, c.contour_comp
        self.bushing_output = c.output_support == "bushing"
        self.planet_bearings = c.planet_support == "bearing"
        self.motor = MOTORS[c.motor]
        self.reviewed = (c.module == "1" and c.motor == "nema17" and c.tooth == "spur" and c.ratio == "4.5")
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
        self.m = m = float(self.cfg.module)
        self.helical = self.cfg.tooth == "helical"
        self.helix_deg = HELIX_DEG if self.helical else 0.0
        self.n = 3
        self.pin_angles = (90, 210, 330)
        self.tooth_thin = self.fit / 4                   # tooth thinning per flank, backlash per mesh = fit
        self.tooth_tip_cut = self.fit / 4                # tooth tip shortening
        self.direct = self.cfg.ratio == "1"
        if self.direct:
            self.zs = self.zp = self.zr = 0
            self.ratio = 1.0
            self.a = 0.0
            return
        planet_bore = 8 + self.fit
        sun_bore = self.motor.shaft_d + self.fit + 0.1
        self.zs, self.zp, self.zr = choose_teeth(float(self.cfg.ratio), m, planet_bore, sun_bore)
        self.ratio = 1 + self.zr / self.zs
        self.a = m * (self.zs + self.zp) / 2             # centre distance = radius of the planet pins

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
        motor = self.motor
        if self.reviewed:
            ring_od = 65.0
            housing = 75.0
        else:
            ring_od = 65.0 if self.direct else self.m * (self.zr + 9)
            housing = max(ring_od + 10, motor.size + 8)
        self.scale = ring_od / 65.0
        self.housing_od = housing if self.reviewed else housing + contour
        self.ring_od = ring_od + contour
        self.ring_seat_d = ring_od + fit
        self.lug_r = (76 / 2) * (housing / 75.0)
        self.lug_d, self.lug_angles = 10, LUG_ANGLES
        self.lug_key_angles, self.lug_key_depth, self.lug_key_h = (0, 180), 2.75, 0.65
        self.lug_slot_grow, self.lug_slot_h = fit / 2, self.lug_key_h + fit
        bore = 40.0 if self.reviewed else max(40.0 * self.scale, motor.pilot_d + 2, motor.shaft_d + 4)
        self.bore_d = bore + 2 * fit
        self.boss_d = 53.5 if self.reviewed else min(ring_od - 2, max(bore + 8, motor.pilot_d + 6))
        self.motor_thr_d = motor.screw_d + fit
        self.motor_csk_d = motor.screw_d + 2.6 + fit
        self.motor_csk_h = 3.1
        self.nema23_csk_z = self.floor_z - self.motor_csk_h
        self.screw_hole_d = M3.d + fit
        self.nut_pocket_af, self.nut_pocket_h = M3.nut_af + fit, M3.nut_h + fit
        key = 4.0
        self.key_r = ring_od / 2 - 1.5 + key / 2
        if not self.reviewed and not self.direct:
            root_r = self.m * (self.zr + 2.5) / 2
            rim = ring_od / 2 - root_r
            key = min(4.0, max(1.2, rim * 0.7))
            self.key_r = ring_od / 2 - key / 2 - 0.3
            if self.key_r - key / 2 < root_r + 0.3:
                key = max(1.0, rim - 0.6)
                self.key_r = root_r + 0.3 + key / 2
        self.key_d = key + contour
        self.key_angle = 90.0
        self.key_h = self.wall_z - self.floor_z
        self.key_hole_d = key + fit
        self.motor_holes = tuple(motor.holes)
        # The reviewed plate also carries the NEMA23 holes.  Other motors use only their own holes.
        self.extra_motor_holes = _square_holes(NEMA23_PITCH) if self.reviewed else ()
        self.extra_motor_thr_d = M3.d + fit
        self.extra_motor_csk_d = 5.6 + fit
        # plate washer: only used when this stage sits on another gearbox
        self.washer_z0 = 2.8
        self.washer_h = self.boss_z - self.washer_z0
        washer_od = 40.0 if self.reviewed else bore
        self.washer_od, self.washer_bore_d = washer_od + contour, (14 + fit if self.reviewed else motor.shaft_d + 2 + fit)
        self.washer_tab_r, self.washer_tab_w = 21.2 + contour / 2, 10.0 + contour
        self.washer_seat_r, self.washer_seat_w = 21.2 + fit, 10.0 + 2 * fit
        if not self.reviewed:
            self.washer_tab_r = self.washer_seat_r = washer_od / 2 + 1.2
        self.washer_angles = LUG_ANGLES
        self.washer_screw_d = self.motor_csk_d           # notches in the rim: the motor screw heads pass through

    # ------------------------------------------------------------------ cap and cap washer
    def _cap(self):
        fit = self.fit
        self.cap_t = self.cap_z1 - self.wall_z
        self.cap_recess_d = self.ring_od - self.contour + fit
        self.cap_lip_t = 1.5
        self.cap_head_d, self.cap_head_h = 5.0 + fit, 3.1
        self.cap_screw_l = 35
        # Anti-rotation chain, round keys of this radius: cap <- washer <- sleeve <- bushing
        # fit is a diameter allowance, so the groove grows by fit / 2 on the radius.
        self.stack_key, self.stack_key_angle = 0.55, 45
        self.stack_key_fit = self.fit / 2
        self.washer_ring_od = self.ring_od
        self.cavity_d = 59.0 if self.reviewed else max(self.disc_d + 0.4, self.bore_d)
        self.cavity_h = self.out_z0 - self.gear_z1

    # ------------------------------------------------------------------ carrier
    def _carrier(self):
        fit = self.fit
        if self.reviewed:
            self.disc_d = 58.6                           # cavity stays 59, radial gap 0.2 mm
            shaft = 40.0
        else:
            shaft = max(8.0, 40.0 * self.scale)
            self.disc_d = min(self.ring_od - self.contour - 1.0, max(shaft + 8, 2 * self.a + 12))
        self.shaft_d = shaft + self.contour - 0.15        # clearance so the printed shaft enters the bearing / bushing
        self.pin_hole_d = 6 + fit
        self.pin_hole_depth = 4.4
        pcd = 22.0 if self.reviewed else max(6.0, shaft * 0.55)
        self.out_hole_d, self.out_pcd_r, self.out_depth = (6 if self.reviewed else max(2.0, 6 * self.scale)), pcd / 2, 8
        self.out_bore_d, self.out_bore_depth = (5 + fit + 0.1) if self.reviewed else (max(2.0, shaft * 0.35) + fit), 8
        self.bore_key, self.bore_key_angle = 1.0, 45
        self.carrier_key_comp = fit
        # two radial M3x10 screws clamp the driven shaft
        self.out_screw_angles, self.out_screw_z = (45, 135), 5
        self.out_screw_tap_d, self.out_screw_cb_d = M3.sun_tap_d, 5 + fit
        self.out_screw_l = 10
        self.out_screw_cb_r0 = 5 / 2 + self.out_screw_l
        if not self.reviewed:
            self.out_screw_l = min(10.0, max(3.0, self.shaft_d / 2 - 1.5))
            self.out_screw_cb_r0 = min(2.5 + self.out_screw_l, self.shaft_d / 2 - 0.6)

    # ------------------------------------------------------------------ sun
    def _sun(self):
        motor = self.motor
        # Reviewed sun starts above the NEMA17 pilot.  A short motor shaft lowers the sun so the shaft still enters it.
        self.sun_z0 = motor.pilot_h + 0.4
        if not self.reviewed:
            self.sun_z0 = min(self.sun_z0, max(0.1, motor.shaft_l - 1.0))
        self.hub_h = self.gear_z0 - self.sun_z0
        self.sun_hole_comp = self.fit + 0.1
        self.sun_bore = motor.shaft_d + self.sun_hole_comp
        self.hub_d = 12.0 if self.reviewed else max(self.sun_bore + 2 * MIN_WALL + 1.0, motor.shaft_d + 4)
        self.grub_angles = (45, 135)
        self.grub_z = max(self.hub_h / 2, 1.0)
        self.grub_tap_d = M3.sun_tap_d if self.hub_d >= 8 else 1.6
        self.motor_screw_l = 8 if motor.screw_d >= 3 else 6
        self.motor_screw_d = motor.screw_d
        self.motor_head_d = 5.5 if motor.screw_d >= 3 else motor.screw_d + 1.8
        self.motor_head_h = 3.0 if motor.screw_d >= 3 else 2.0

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
        if self.reviewed:
            seat = 62                                        # OD of the 6908; the printed sleeve takes the same place
            self.seat_d = seat + fit
            if self.bushing_output:
                self.bush40_od, self.bush40_bore = 44 + contour, 40 + 3 * fit + 0.1
                self.sleeve62_od, self.sleeve62_bore = seat + contour, 44 + fit
                self.support_name = "Bạc đồng 40x44x12"
            else:
                self.bearing_od, self.bearing_bore = seat, 40
                self.support_name = "Vòng bi 6908 (40x62x12)"
            return
        # Unreviewed sizes: the output seat follows the scaled shaft.  The bought bearing is no longer 6908.
        shaft = self.shaft_d - self.contour + 0.15
        seat = shaft + 8
        self.seat_d = seat + fit
        self.bearing_od, self.bearing_bore = seat, shaft
        self.bush40_od, self.bush40_bore = shaft + 4 + contour, shaft + 3 * fit + 0.1
        self.sleeve62_od, self.sleeve62_bore = seat + contour, self.bush40_od + fit
        self.support_name = f"Ổ trục ra tính theo trục Ø{shaft:.1f}"

    # ------------------------------------------------------------------ optional D-flat key for motor / driven shaft
    def _loose_parts(self):
        fit, contour = self.fit, self.contour
        motor = self.motor
        flat = motor.flat if motor.flat is not None else motor.shaft_d
        self.shaft_key_flat_x = flat - motor.shaft_d / 2 + fit / 2
        self.shaft_key_r = motor.shaft_d / 2 + contour / 2
        self.shaft_key_rib_w = self.bore_key + contour
        self.shaft_key_tip_r = motor.shaft_d / 2 + self.bore_key
        self.shaft_key_l = 8
        self.motor_flat_x = flat - motor.shaft_d / 2     # flat of the D shaft (bought: no compensation)
        self.has_flat = motor.flat is not None

    # ------------------------------------------------------------------ rules
    def limits(self):
        """(name, actual, minimum, hint).  Checked for every configuration, also in the browser."""
        rows = [
            ("Thành vòng đệm nắp quanh ổ trục ra",
             (self.washer_ring_od - self.seat_d) / 2 - (self.stack_key + self.stack_key_fit if self.bushing_output else 0),
             MIN_WALL, "Giảm bù lỗ."),
        ]
        if self.direct:
            return rows
        rows += [
            ("Thành sun quanh lỗ trục", self.m * self.zs / 2 - 1.25 * self.m - self.sun_bore / 2, MIN_WALL,
             "Tăng module hoặc đổi motor trục nhỏ hơn."),
            ("Thành planet quanh ổ đỡ", self.m * self.zp / 2 - 1.25 * self.m - self.planet_bore / 2, MIN_WALL, "Giảm bù lỗ."),
            ("Trục motor nằm trong sun", self.motor.shaft_l - self.sun_z0, 0.5, "Trục motor quá ngắn."),
        ]
        a = math.radians(self.key_angle)
        key = (self.key_r * math.cos(a), self.key_r * math.sin(a))
        holes = list(self.motor_holes) + list(self.extra_motor_holes)
        if holes:
            gap = min(math.dist(key, hole) for hole in holes) - (self.key_hole_d + self.motor_csk_d) / 2
            rows.append(("Nhựa giữa rãnh chốt ring và lỗ motor", gap, MIN_WALL, "Đổi góc chốt ring."))
        return rows


def _square_holes(pitch):
    h = pitch / 2
    return ((h, h), (-h, h), (-h, -h), (h, -h))
