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


def choose_teeth(ratio, module, planet_bore, sun_bore=0.0, fit=0.15):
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
        if not _teeth_mesh(module, zs, zp, zr, fit):
            continue
        return zs, zp, zr
    if ratio >= 15:
        raise ConfigError([f"Tỷ số {ratio:g}:1 không lắp được 3 planet: bánh planet chạm nhau."])
    raise ConfigError([f"Không chọn được số răng cho tỷ số {ratio:g}:1 với module {module:g}."])


def _teeth_mesh(module, zs, zp, zr, fit):
    """True when some planet rotation lets the three planets mesh and keep meshing."""
    from types import SimpleNamespace
    from . import gears
    probe = SimpleNamespace(m=module, zs=zs, zp=zp, zr=zr, a=module * (zs + zp) / 2,
                            tooth_thin=fit / 4, tooth_tip_cut=fit / 4, pin_angles=(90, 210, 330),
                            ratio=1 + zr / zs)
    return gears.mesh_phase(probe) is not None


class Design:
    def __init__(self, cfg=None):
        self.cfg = c = cfg if cfg is not None else make_config()
        self.fit, self.contour = c.fit_hole, c.contour_comp
        self.bushing_output = c.output_support == "bushing"
        self.planet_bearings = c.planet_support == "bearing"
        self.motor = MOTORS[c.motor]
        self.reviewed = (c.module == "1" and c.motor == "nema17" and c.tooth == "spur" and c.ratio == "4.5"
                         and float(c.tooth_h) == 10 and float(c.carrier_shaft_h) == 21.8
                         and float(c.out_bush_bore) == 40 and float(c.out_bush_od) == 44 and float(c.out_bush_h) == 12
                         and float(c.planet_bush_od) == 8 and float(c.planet_bush_bore) == 6 and float(c.planet_bush_h) == 10)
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
                    for name, value, low, hint in self.limits() if value < low - 1e-6]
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
        planet_bore = (float(self.cfg.planet_bush_od) if not self.planet_bearings else 8) + self.fit
        sun_bore = self.motor.shaft_d + self.fit + 0.1
        self.zs, self.zp, self.zr = choose_teeth(float(self.cfg.ratio), m, planet_bore, sun_bore, self.fit)
        self.ratio = 1 + self.zr / self.zs
        self.a = m * (self.zs + self.zp) / 2             # centre distance = radius of the planet pins
        if gears_phase_missing(self):
            raise ConfigError([f"Bánh răng {self.zs}/{self.zp}/{self.zr} không ăn khớp được với 3 planet."])

    # ------------------------------------------------------------------ axial stack-up
    def _stack(self):
        self.w = float(self.cfg.tooth_h)
        self.floor_z = 6
        self.ring_h = max(12.0, self.w + 2)               # reviewed ring is 12 mm around 10 mm teeth
        self.gear_z1 = self.floor_z + self.ring_h        # tops of ring, sun and planets
        self.gear_z0 = self.gear_z1 - self.w
        self.boss_z = self.floor_z + self.ring_h - self.w
        self.wall_z = self.floor_z + self.ring_h / 2     # half of the ring sits in the plate, half in the cap
        self.carrier_z0 = self.gear_z1 + 0.6
        self.disc_t = 5.4                               # rim thickened 0.4 mm upward; the output seat stays put
        self.out_z0 = self.carrier_z0 + 5 + 0.6
        self.out_h = float(self.cfg.out_bush_h) if self.bushing_output else 12
        self.bearing_top_z = self.out_z0 + self.out_h
        self.cap_z1 = self.bearing_top_z + 1.7
        self.shaft_z1 = self.carrier_z0 + float(self.cfg.carrier_shaft_h)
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
        if not self.reviewed and not self.direct:
            # Keep the boss inside the ring tooth tips.  A small ring cannot also carry the motor screw heads.
            ring_tip_d = self.m * (self.zr - 1.2)
            self.boss_d = min(self.boss_d, ring_tip_d - 2 * MIN_WALL)
        self.motor_thr_d = motor.screw_d + fit
        self.motor_csk_d = motor.screw_d + 2.6 + fit
        self.motor_csk_h = 3.1
        # Reviewed heads sit on the boss.  Other rings can be smaller than the NEMA17 screw circle, so the heads sit in the floor.
        self.motor_screw_z = self.boss_z if self.reviewed else self.floor_z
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
        if not self.reviewed and not self.direct:
            washer_od = min(washer_od, self.m * (self.zr - 1.2) - 2 * MIN_WALL)
        self.washer_od, self.washer_bore_d = washer_od + contour, (14 + fit if self.reviewed else motor.shaft_d + 2 + fit)
        self.washer_tab_r, self.washer_tab_w = 21.2 + contour / 2, 10.0 + contour
        self.washer_seat_r, self.washer_seat_w = 21.2 + fit, 10.0 + 2 * fit
        if not self.reviewed:
            self.washer_tab_r = self.washer_seat_r = washer_od / 2 + 1.2
            if not self.direct:
                self.washer_tab_r = min(self.washer_tab_r, self.m * (self.zr - 1.2) / 2 - MIN_WALL)
                self.washer_seat_r = self.washer_tab_r + self.fit / 2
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
            shaft = float(self.cfg.out_bush_bore) if self.bushing_output else 40.0
        else:
            shaft = float(self.cfg.out_bush_bore) if self.bushing_output else max(8.0, 40.0 * self.scale)
            self.disc_d = min(self.ring_od - self.contour - 1.0, max(shaft + 8, 2 * self.a + 12))
        self.shaft_d = shaft + self.contour - 0.15        # clearance so the printed shaft enters the bearing / bushing
        pin_bore = 3.0 if self.planet_bearings else float(self.cfg.planet_bush_bore)
        self.pin_hole_d = (6 if self.planet_bearings else pin_bore) + fit
        self.pin_hole_depth = 4.4
        self.bore_key, self.bore_key_angle = 1.0, 45
        self.out_key_angle = -45.0                       # key on the output shaft top
        self.carrier_key_comp = fit
        # Keep the reviewed 5.25 mm hole at the default fit; other fits still grow the printed hole.
        self.out_bore_d = float(self.cfg.out_bore) + fit - 0.15
        self.out_bore_depth = 8
        self.out_hole_d, self.out_depth = float(self.cfg.out_hole) + fit, 8
        pcd = 22.0 if self.reviewed else max(6.0, shaft * 0.55)
        if not self.reviewed:
            pcd = self._fit_out_holes(pcd)
        self.out_pcd_r = pcd / 2
        self.out_bore_max = self._out_bore_max()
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
        if not self.reviewed:
            self.washer_bore_d = max(self.washer_bore_d, self.hub_d + self.fit)
        # A long motor shaft reaches into the carrier.  The reviewed NEMA17 shaft stops below it.
        self.motor_shaft_bore_d = 0.0
        self.motor_shaft_bore_h = 0.0
        if not self.reviewed and motor.shaft_l > self.carrier_z0:
            self.motor_shaft_bore_d = motor.shaft_d + self.fit
            self.motor_shaft_bore_h = motor.shaft_l - self.carrier_z0 + 0.4
        self.grub_angles = (45, 135)
        self.grub_z = max(self.hub_h / 2, 1.0)
        self.grub_tap_d = M3.sun_tap_d if self.hub_d >= 8 else 1.6
        self.motor_screw_d = motor.screw_d
        self.motor_head_d = 5.5 if motor.screw_d >= 3 else motor.screw_d + 1.8
        self.motor_head_h = 3.0 if motor.screw_d >= 3 else 2.0
        self.motor_screw_l = 8 if motor.screw_d >= 3 else 6
        if not self.reviewed:
            # Keep the tip inside the motor hole.  Heads now sit on the floor, closer to the motor.
            self.motor_screw_l = min(self.motor_screw_l, self.motor_screw_z - self.motor_head_h + motor.hole_depth - 0.2)

    # ------------------------------------------------------------------ inside the planets
    def _planet_support(self):
        fit, contour = self.fit, self.contour
        bush_od = float(self.cfg.planet_bush_od)
        bush_bore = float(self.cfg.planet_bush_bore)
        self.planet_bore = (8 if self.planet_bearings else bush_od) + fit
        self.pin_l = self.carrier_z0 + self.pin_hole_depth - self.gear_z0
        # Printed shim on each pin, in the gap between the planet and the carrier disc.
        self.pin_washer_h, self.pin_washer_od = 0.5, 10.0
        self.pin_washer_bore = (3 if self.planet_bearings else bush_bore) + fit
        if self.planet_bearings:
            self.pin_d = 3 + contour
            self.bearing_693 = SimpleNamespace(od=8, bore=3, h=4)
            self.tube_od, self.tube_bore, self.tube_l = 5 + contour, 3 + fit, self.w - 2 * 4
            self.sleeve_od, self.sleeve_bore, self.sleeve_h = 6 + contour, 3 + fit, self.pin_hole_depth
        else:
            self.pin_d = bush_bore + contour
            self.bushing_od, self.bushing_bore, self.bushing_h = bush_od + contour, bush_bore + 3 * fit, float(self.cfg.planet_bush_h)

    # ------------------------------------------------------------------ between the cap washer and the output shaft
    def _output_support(self):
        fit, contour = self.fit, self.contour
        bush_bore, bush_od = float(self.cfg.out_bush_bore), float(self.cfg.out_bush_od)
        if self.bushing_output:
            seat = bush_od + 18                              # printed sleeve wall around the default 44 mm bushing is 62
            self.seat_d = seat + fit
            self.bush40_od, self.bush40_bore = bush_od + contour, bush_bore + 3 * fit + 0.1
            self.sleeve62_od, self.sleeve62_bore = seat + contour, bush_od + fit
            self.support_name = f"Bạc đồng {bush_bore:g}x{bush_od:g}x{self.out_h:g}"
            return
        if self.reviewed:
            seat = 62                                        # OD of the 6908
            self.seat_d = seat + fit
            self.bearing_od, self.bearing_bore = seat, 40
            self.support_name = "Vòng bi 6908 (40x62x12)"
            return
        # Unreviewed sizes: the output seat follows the scaled shaft.  The bought bearing is no longer 6908.
        shaft = self.shaft_d - self.contour + 0.15
        seat = shaft + 8
        self.seat_d = seat + fit
        self.bearing_od, self.bearing_bore = seat, shaft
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
        # Output bore is chosen separately from the motor shaft, so the carrier key follows the hole.
        out_shaft = max(2.0, self.out_bore_d - fit - 0.1)
        out_flat = out_shaft - 0.5
        self.out_shaft_key_flat_x = out_flat - out_shaft / 2 + fit / 2
        self.out_shaft_key_r = out_shaft / 2 + contour / 2
        self.out_shaft_key_tip_r = out_shaft / 2 + self.bore_key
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
        rows.append(("Lỗ giữa carrier cách 4 lỗ và mép trục", self._out_bore_gap(), 1.0,
                     f"Giảm lỗ giữa xuống tối đa {self.out_bore_max:.2f} mm."))
        hole_gap = min(self.shaft_d / 2 - self.out_pcd_r - self.out_hole_d / 2,
                       self.out_pcd_r * math.sqrt(2) - self.out_hole_d)
        rows.append(("4 lỗ quanh trục ra cách mép trục và nhau", hole_gap, 1.0, "Giảm đường kính 4 lỗ."))
        rows.append(("Trục carrier nhô khỏi nắp", self.shaft_z1 - self.cap_z1, 0.5, "Tăng chiều cao trục carrier."))
        if self.bushing_output:
            rows.append(("Bạc trục ra: đường kính ngoài lớn hơn lỗ",
                         float(self.cfg.out_bush_od) - float(self.cfg.out_bush_bore), 1.0, "Tăng đường kính ngoài hoặc giảm lỗ bạc."))
        if self.direct:
            return rows
        if not self.planet_bearings:
            rows.append(("Bạc planet: đường kính ngoài lớn hơn lỗ",
                         float(self.cfg.planet_bush_od) - float(self.cfg.planet_bush_bore), 1.0,
                         "Tăng đường kính ngoài hoặc giảm lỗ bạc."))
            rows.append(("Bạc planet không cao hơn răng", self.w - float(self.cfg.planet_bush_h), 0.0,
                         "Giảm chiều cao bạc hoặc tăng chiều cao răng."))
        elif self.planet_bearings:
            rows.append(("Hai vòng bi 693 nằm trong chiều cao răng", self.w - 8, 0.0, "Tăng chiều cao răng."))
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

    def _out_bore_gap(self, bore=None):
        """Smallest wall from the centre hole, including its key, to the four holes and the shaft rim."""
        bore = self.out_bore_d if bore is None else bore
        key_r = bore / 2 + self.bore_key + self.carrier_key_comp
        hole_r = self.out_hole_d / 2
        hole_key_r = hole_r + self.bore_key + self.carrier_key_comp
        gaps = [(self.shaft_d - bore) / 2]
        key_ang = math.radians(self.out_key_angle)
        key = (key_r * math.cos(key_ang), key_r * math.sin(key_ang))
        for deg in (0, 90, 180, 270):
            hx, hy = self.out_pcd_r * math.cos(math.radians(deg)), self.out_pcd_r * math.sin(math.radians(deg))
            gaps.append(math.hypot(hx, hy) - bore / 2 - hole_r)
            gaps.append(math.hypot(hx - key[0], hy - key[1]) - hole_r)
            hole_key_ang = math.radians(deg + self.out_key_angle)
            kx, ky = hx + hole_key_r * math.cos(hole_key_ang), hy + hole_key_r * math.sin(hole_key_ang)
            gaps.append(math.hypot(kx, ky) - bore / 2)
            gaps.append(math.hypot(kx - key[0], ky - key[1]))
        return min(gaps)

    def _fit_out_holes(self, pcd):
        """Grow the bolt circle, then shrink the four holes only if the shaft cannot keep 1 mm."""
        key = self.bore_key + self.fit

        def place(hole):
            need = self.out_bore_d / 2 + key + hole / 2 + 1.0
            need = max(need, (hole + 1.0) / math.sqrt(2))
            rim = self.shaft_d / 2 - 1.0 - hole / 2 - key
            return 2 * min(max(pcd / 2, need), rim), need <= rim + 1e-9

        placed, ok = place(self.out_hole_d)
        if ok:
            return placed
        lo, hi = 2.0 + self.fit, self.out_hole_d
        for _ in range(40):
            mid = (lo + hi) / 2
            if place(mid)[1]:
                lo = mid
            else:
                hi = mid
        self.out_hole_d = lo
        return place(lo)[0]

    def _out_bore_max(self):
        """Largest centre hole that still leaves 1 mm to the four holes and the shaft rim."""
        lo, hi = 0.0, self.shaft_d
        for _ in range(40):
            mid = (lo + hi) / 2
            if self._out_bore_gap(mid) >= 1.0:
                lo = mid
            else:
                hi = mid
        return lo


def gears_phase_missing(d):
    if d.direct:
        return False
    from . import gears
    return gears.mesh_phase(d) is None


def _square_holes(pitch):
    h = pitch / 2
    return ((h, h), (-h, h), (-h, -h), (h, -h))
