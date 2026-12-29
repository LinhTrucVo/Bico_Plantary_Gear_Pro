"""Every derived dimension of the gearbox, computed from the user options.  Pure maths, no CAD.

z = 0 is the motor face, +z points to the output.  Names ending in _d are diameters, _r radii, _z heights.
A dimension is computed here ONCE; parts/, checks.py and bom.py only read it.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from .config import RATIOS, ConfigError, make_config

MIN_WALL = 1.2                 # 3 lines of a 0.4 mm nozzle
MODULE = 1.0
PRESSURE_ANGLE = math.radians(20)
N_PLANETS = 3

# Bought parts: catalogue sizes, never compensated.
# abut_in: shoulder on the carrier, touches the inner race only.  abut_out: opening of the lips on the outer race.
OUTPUT_SUPPORTS = {            # SKF 61908 / 61808 abutment: da >= 43.2 / 42, Da <= 58.8 / 50
    "6908": SimpleNamespace(name="Vòng bi 6908 (40x62x12)", bore=40, od=62, width=12, abut_in=45.0, abut_out=57.5),
    "6808": SimpleNamespace(name="Vòng bi 6808 (40x52x7)", bore=40, od=52, width=7, abut_in=42.6, abut_out=49.5),
    "bushing": SimpleNamespace(name="Bạc đồng 40x44x12", bore=40, od=44, width=12, abut_in=42.4, abut_out=43.4),
}
NEMA17 = SimpleNamespace(size=42.3, length=40, pilot_d=22, pilot_h=2, pitch=31, hole_depth=4.5, shaft_d=5, flat=4.5)
M3 = SimpleNamespace(d=3.0, head_d=5.5, head_h=3.0, nut_af=5.5, nut_h=2.4, tap_d=2.6)
M3_LENGTHS = (6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60)
PIN_LENGTHS = (10, 12, 14, 16, 18, 20, 24)      # ISO 2338 dowel pins
# Stacked stage: a washer with 4 ears narrows the plate bore under the planets.  z0 = its underside.
WASHER = SimpleNamespace(z0=2.8, bore=14.0, tab_r=21.2, tab_w=10.0, angles=(0, 90, 180, 270))


class Design:
    def __init__(self, cfg=None):
        self.cfg = c = cfg if cfg is not None else make_config()
        fit = c.fit_hole
        self.fit = fit
        self._gears(c)
        self._stack(c)
        self._plate_and_housing(c, fit)
        self._planet_support(c, fit)
        self._carrier(c, fit)
        self._sun(c, fit)
        self._screws()
        problems = [f"{name}: còn {value:.2f} mm, cần ít nhất {low:g} mm. {hint}".strip()
                    for name, value, low, hint in self.limits() if value < low - 1e-9]
        if problems:
            raise ConfigError(problems)

    # ------------------------------------------------------------------ gears
    def _gears(self, c):
        self.m = m = MODULE
        self.zs, self.zp, self.zr = zs, zp, zr = RATIOS[c.ratio]
        self.n = n = N_PLANETS
        self.ratio = 1 + zr / zs
        # KHK gear technical reference, 17.1: the three conditions of a planetary set
        assert zr == zs + 2 * zp, "centre distance"
        assert (zs + zr) % n == 0, "equal spacing"
        assert zp + 2 < (zs + zp) * math.sin(math.pi / n), "neighbouring planets"
        self.a = m * (zs + zp) / 2                       # centre distance = radius of the planet pins
        self.backlash = c.backlash                       # circumferential, per mesh
        tip_cut, root = 0.05, 1.25 * m
        self.sun_tip_r, self.sun_root_r = zs * m / 2 + m - tip_cut, zs * m / 2 - root
        self.planet_tip_r, self.planet_root_r = zp * m / 2 + m - tip_cut, zp * m / 2 - root
        self.ring_tip_r, self.ring_root_r = zr * m / 2 - 0.6 * m, zr * m / 2 + root   # short ring teeth: no interference
        self.w = c.gear_width

    # ------------------------------------------------------------------ axial stack-up
    def _stack(self, c):
        s = self.support = OUTPUT_SUPPORTS[c.output_support]
        self.floor_z = c.plate_floor                     # ring seat
        self.boss_z = self.floor_z + 1.6                 # boss with the motor screws, inside the ring
        self.gear_z0 = self.boss_z + 0.4                 # planets never touch the plate
        self.gear_z1 = self.gear_z0 + self.w
        self.ring_h = self.gear_z1 - self.floor_z
        self.wall_z = self.floor_z + round(self.ring_h / 2, 3)   # half of the ring sits in the plate, half in the cap
        self.carrier_z0 = self.gear_z1 + 0.6
        self.disc_t = c.carrier_disc
        self.web_z = self.carrier_z0 + self.disc_t + 0.5
        self.web_t = 1.2                                 # web of the spacer ring under the outer race
        self.bearing_z0 = self.web_z + self.web_t
        self.bearing_z1 = self.bearing_z0 + s.width
        self.lip_z = self.bearing_z1 + 0.2               # 0.2 axial slack so the 4 screws clamp plate and cap
        self.cap_z1 = self.lip_z + 1.5
        self.shaft_z1 = self.cap_z1 + c.shaft_extra
        self.height = self.cap_z1

    # ------------------------------------------------------------------ plate, ring, spacer, cap
    def _plate_and_housing(self, c, fit):
        s = self.support
        self.ring_od = max(2 * (self.ring_root_r + c.ring_wall), s.od + 2)
        self.ring_seat_d = self.ring_od + fit
        self.housing_od = self.ring_od + 2 * c.housing_wall
        self.lug_r, self.lug_d = self.housing_od / 2 + 0.5, 10.0
        self.lug_angles = (0, 90, 180, 270)
        self.m3_hole_d = M3.d + fit
        self.m3_head_d = M3.head_d + 0.2 + fit
        self.nut_af, self.nut_depth = M3.nut_af + fit, M3.nut_h + 0.4
        self.boss_d = 2 * self.ring_tip_r - 1.2
        self.pilot_d = NEMA17.pilot_d + fit              # centres the plate on the motor; the sun passes through it
        # stacked stage: the output shaft of the stage below turns inside the plate, under the washer
        self.stacked = c.stacked == "yes"
        self.stack_bore_d = s.bore + 2 * fit
        self.washer_z0, self.washer_h = WASHER.z0, self.boss_z - WASHER.z0
        self.washer_od, self.washer_bore_d = s.bore, WASHER.bore + fit
        self.washer_tab_r, self.washer_tab_w = WASHER.tab_r, WASHER.tab_w
        self.washer_seat_r, self.washer_seat_w = WASHER.tab_r + fit, WASHER.tab_w + 2 * fit
        self.washer_angles = WASHER.angles
        self.key_d, self.key_r = 4.0, self.ring_od / 2 + 0.5
        self.key_angle = c.ring_key_angle
        self.key_h = self.wall_z - self.floor_z
        self.key_hole_d = self.key_d + fit
        self.spacer_h = self.bearing_z0 - self.gear_z1
        self.cavity_d = self.zr * self.m + 3             # clears the planets and the carrier disc
        self.seat_d = s.od + fit
        self.lip_d = s.abut_out

    # ------------------------------------------------------------------ planets
    def _planet_support(self, c, fit):
        self.planet_bore = 8 + fit
        self.planet_bearings = c.planet_support == "bearing"
        self.pin_d = 3 if self.planet_bearings else 6
        self.pin_hole_d = self.pin_d + fit
        need = self.w + (self.carrier_z0 - self.gear_z1) + 4.5
        self.pin_l = next(l for l in PIN_LENGTHS if l >= need)
        self.pin_in_carrier = self.pin_l - (self.carrier_z0 - self.gear_z0)
        self.pin_hole_depth = self.pin_in_carrier + 0.1
        self.tube_l = self.w - 8 if self.planet_bearings else 0        # spacer between the two 693 (width 4 each)

    # ------------------------------------------------------------------ carrier
    def _carrier(self, c, fit):
        self.disc_d = max(2 * (self.a + self.pin_d / 2 + 3), self.support.abut_in + 2)
        self.shaft_d = self.support.bore + c.shaft_fit
        self.shoulder_d = self.support.abut_in
        # the centre bore takes a driven shaft: 0.1 more than other holes
        self.out_hole_d, self.out_bore_d = c.output_hole_d + fit, c.output_bore_d + fit + 0.1
        self.out_pcd_r, self.out_depth = c.output_hole_pcd / 2, c.output_hole_depth
        self.groove = c.output_groove
        # a long motor shaft reaches into the carrier: blind relief hole
        self.shaft_l = c.motor_shaft_length
        self.relief_d = NEMA17.shaft_d + 2.0
        self.relief_depth = max(0.0, self.shaft_l + 0.8 - self.carrier_z0)

    # ------------------------------------------------------------------ sun
    def _sun(self, c, fit):
        self.sun_z0 = NEMA17.pilot_h + 0.4
        if self.stacked:                                  # clear the output shaft of the stage below
            self.sun_z0 = max(self.sun_z0, c.shaft_extra + 0.2)
        self.hub_h, self.hub_d = self.gear_z0 - self.sun_z0, 12.0
        self.d_shaft = c.motor_shaft == "d"
        self.sun_bore = NEMA17.shaft_d + fit
        self.sun_flat_x = NEMA17.flat - NEMA17.shaft_d / 2 + fit / 2       # flat face of the D bore, from the axis
        self.grub_angles = (0,) if self.d_shaft else (45, 135)
        self.shaft_grip = min(self.shaft_l, self.gear_z1) - self.sun_z0

    # ------------------------------------------------------------------ screws (standard lengths)
    def _screws(self):
        self.motor_seat_z = self.boss_z - M3.head_h - 0.1
        fits = [l for l in M3_LENGTHS if 3.0 <= l - self.motor_seat_z <= NEMA17.hole_depth]
        self.motor_screw_l = fits[-1] if fits else 0
        room = self.cap_z1 - 0.2 - M3.head_h - 0.1       # screw tip stays 0.2 above the bottom face
        self.cap_screw_l = max(l for l in M3_LENGTHS if l <= room)
        self.cap_head_depth = self.cap_z1 - 0.2 - self.cap_screw_l

    # ------------------------------------------------------------------ rules
    def limits(self):
        """(name, actual, minimum, hint).  Checked for every configuration, also in the browser."""
        key_out = self.key_r + self.key_hole_d / 2
        nearest = min(abs((self.key_angle - g + 180) % 360 - 180) for g in self.lug_angles)
        key_to_screw = math.sqrt(self.key_r ** 2 + self.lug_r ** 2 - 2 * self.key_r * self.lug_r * math.cos(math.radians(nearest)))
        out_r = self.out_hole_d / 2 + self.groove
        W = MIN_WALL
        stack = [
            ("Khe giữa trục tầng dưới và vòng đệm", self.washer_z0 - self.cfg.shaft_extra, 0.3, "Giảm phần trục ra nhô khỏi nắp."),
            ("Độ dày vòng đệm tấm đế", self.washer_h, 2, "Tăng độ dày sàn tấm đế."),
            ("Gờ tấm đế quanh hốc vòng đệm", self.boss_d / 2 - self.washer_seat_r, W, ""),
        ] if self.stacked else []
        return stack + [
            ("Thành sun quanh lỗ trục", self.sun_root_r - self.sun_bore / 2, W, ""),
            ("Trục motor ăn vào sun", self.shaft_grip, 8, "Trục motor quá ngắn."),
            ("Nhựa quanh lỗ vít chặn sun", (self.hub_h - M3.tap_d) / 2, 0.9, "Tăng độ dày sàn tấm đế."),
            ("Thành planet quanh ổ đỡ", self.planet_root_r - self.planet_bore / 2, W, ""),
            ("Thành ring tại rãnh chốt", self.key_r - self.key_hole_d / 2 - self.ring_root_r, W, "Tăng độ dày thành ring."),
            ("Vỏ tấm đế tại rãnh chốt", self.housing_od / 2 - key_out, W, "Tăng độ dày vỏ."),
            ("Nhựa giữa chốt ring và vít nắp", key_to_screw - (self.key_hole_d + self.m3_hole_d) / 2, W, "Đổi góc chốt ring hoặc tăng độ dày vỏ."),
            ("Nhựa giữa ring và vít nắp", self.lug_r - self.m3_head_d / 2 - self.ring_seat_d / 2, W, "Tăng độ dày vỏ."),
            ("Tai vít quanh đầu vít", (self.lug_d - self.m3_head_d) / 2, W, ""),
            ("Tai vít quanh đai ốc", self.lug_d / 2 - self.nut_af / math.sqrt(3), W, ""),
            ("Sàn dưới đầu vít motor", self.motor_seat_z, 2.4, "Tăng độ dày sàn tấm đế."),
            ("Vít motor có chiều dài chuẩn", self.motor_screw_l, 6, "Đổi độ dày sàn tấm đế."),
            ("Vành spacer đỡ vòng bi", (self.ring_od - self.cavity_d) / 2, W, "Tăng độ dày thành ring."),
            ("Chốt planet ngập trong carrier", self.pin_in_carrier, 4.5, ""),
            ("Đáy lỗ chốt planet", self.disc_t - self.pin_hole_depth, 0.8, "Tăng độ dày đĩa carrier."),
            ("Khe giữa hai planet", 2 * self.a * math.sin(math.pi / self.n) - 2 * self.planet_tip_r, 0.5, ""),
            ("Khe planet và thành spacer", self.cavity_d / 2 - self.a - self.planet_tip_r, 0.3, ""),
            ("Khe đĩa carrier và spacer", (self.cavity_d - self.disc_d) / 2, 0.5, ""),
            ("Khe vai carrier và vành vòng bi", (self.lip_d - self.shoulder_d) / 2, 0.4, ""),
            ("Mép ngoài lỗ trục ra", self.shaft_d / 2 - self.out_pcd_r - out_r, W, "Giảm vòng tròn hoặc đường kính 4 lỗ."),
            ("Nhựa giữa lỗ giữa và 4 lỗ", self.out_pcd_r - out_r - self.out_bore_d / 2 - self.groove, W, "Tăng vòng tròn 4 lỗ hoặc giảm đường kính lỗ."),
            ("Nhựa giữa 4 lỗ trục ra", self.out_pcd_r * math.sqrt(2) - self.out_hole_d - self.groove, W, "Tăng vòng tròn 4 lỗ hoặc giảm đường kính lỗ."),
            ("Nhựa trên lỗ thoát trục motor", self.shaft_z1 - self.out_depth - self.carrier_z0 - self.relief_depth, W,
             "Giảm độ sâu lỗ trục ra hoặc tăng phần trục nhô ra."),
        ]
