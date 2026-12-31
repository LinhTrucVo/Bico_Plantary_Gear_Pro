"""The complete gearbox: which parts exist, how many, where they sit.  BOM, exports, checks and the web view all read this.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from types import SimpleNamespace

from build123d import Color, Compound, Pos, Rot

from . import gears
from .design import M3, Design
from .parts import carrier, coupon, hardware, housing
from .parts import gears as gear_parts
from .parts.common import polar

PRINT, BUY = "print", "buy"


@dataclass
class Part:
    id: str                             # file name
    name: str                           # shown to the user
    source: str                         # PRINT | BUY
    shape: object
    places: list = field(default_factory=list)      # build123d Locations in the assembly
    color: str = "#999999"
    layer: float = 0.0                  # position in the exploded view
    flip: bool = False                  # print upside down
    note: str = ""
    dims: dict = field(default_factory=dict)        # key dimensions for the BOM drawing

    @property
    def qty(self):
        return len(self.places)

    def printable(self):
        """Shape in print orientation, centred on the axis of its bounding box, resting on z = 0."""
        s = Rot(180, 0, 0) * self.shape if self.flip else self.shape
        box = s.bounding_box()
        x, y = (box.min.X + box.max.X) / 2, (box.min.Y + box.max.Y) / 2
        if max(abs(x), abs(y)) < 0.5:           # keep gears and round parts on their own axis
            x = y = 0.0
        return Pos(-x, -y, -box.min.Z) * s


def build_model(cfg=None, moving_angle=0.0):
    """moving_angle: carrier rotation in degrees (used by the collision tests)."""
    d = Design(cfg)
    sun_rot, planets = (moving_angle, []) if d.direct else gears.pose(d, moving_angle)
    at = lambda z, x=0.0, y=0.0, rot=0.0: Pos(x, y, z) * Rot(0, 0, rot)
    lugs = [polar(d.lug_r, g) for g in d.lug_angles]
    motor_xy = list(d.motor_holes)
    on_planets = lambda z: [at(z, *polar(d.a, ang), rot) for ang, rot in planets]
    on_pins = lambda z: [at(z, *polar(d.a, ang)) for ang, _ in planets]
    f = lambda v: f"{round(v, 2):g}"
    # exploded layers: everything above the pins shifts with the number of layers the variant needs
    carrier_layer = 8 if d.planet_bearings else 6
    washer_layer = carrier_layer + 1
    cap_layer = washer_layer + (3 if d.bushing_output else 2)

    if d.direct:
        return _direct_model(d, at, lugs, motor_xy, sun_rot)
    parts = [
        Part("motor", f"Motor {d.motor.label}", BUY, hardware.motor(d, sun_rot), [at(0)], "#4d4d54", 0,
             note=f"Trục Ø{d.motor.shaft_d:g}" + (" mặt vát" if d.has_flat else "")),
        Part("plate", "Tấm đế motor", PRINT, housing.plate(d), [at(0)], "#ffd91a", 1,
             dims={"Đường kính thân": d.housing_od, "Cao": d.wall_z, "Độ dày sàn": d.floor_z, "Lỗ đặt ring": d.ring_seat_d,
                   "Lỗ giữa": d.bore_d, "Vòng tròn vít nắp": 2 * d.lug_r}),
        Part("plate_washer", "Vòng đệm tấm đế", PRINT, housing.plate_washer(d), [at(d.washer_z0)], "#f2bf33", 1.35,
             note="Chỉ cho tầng xếp chồng",
             dims={"Đường kính đĩa": d.washer_od, "Lỗ giữa": d.washer_bore_d, "Dày": d.washer_h, "Tai rộng": d.washer_tab_w}),
        Part("motor_screw", f"Vít M{d.motor_screw_d:g}x{d.motor_screw_l} đầu trụ", BUY,
             hardware.screw(d.motor_screw_l, d.motor_head_d, d.motor_head_h, d.motor_screw_d),
             [at(d.motor_screw_z, x, y) for x, y in motor_xy], "#0d0d0d", 1.5, note="Tấm đế vào motor"),
        Part("nut", "Đai ốc M3", BUY, hardware.nut(d), [at(0, x, y, g) for (x, y), g in zip(lugs, d.lug_angles)],
             "#bfbfc7", -0.17, note="Hốc dưới tấm đế"),
        Part("ring_key", "Chốt chống xoay ring", PRINT, housing.ring_key(d), [at(d.floor_z, *polar(d.key_r, d.key_angle))],
             "#e6e633", 1.6, dims={"Đường kính": d.key_d, "Dài": d.key_h}),
        Part("ring", f"Bánh răng ring {d.zr}T", PRINT, gear_parts.ring(d), [at(d.floor_z)], "#3373f2", 2,
             dims={"Số răng": d.zr, "Mô-đun": d.m, "Đường kính ngoài": d.ring_od, "Cao": d.ring_h, "Rãnh chốt": d.key_hole_d}),
        Part("sun", f"Bánh răng sun {d.zs}T", PRINT, gear_parts.sun(d), [at(d.sun_z0, rot=sun_rot)], "#ff8000", 3, flip=True,
             dims={"Số răng": d.zs, "Mô-đun": d.m, "Lỗ trục": d.sun_bore, "Cao": d.hub_h + d.w, "Hub": d.hub_d}),
        Part("grub_screw", "Vít chặn M3x10", BUY, None, [None] * len(d.grub_angles), note="Giữ sun trên trục motor"),
        *([Part("shaft_key", "Chốt mặt vát (tùy chọn)", PRINT, hardware.shaft_key(d),
               [at(d.sun_z0, rot=sun_rot)], "#e666b3", 3.5,
               note="Chỉ dùng khi trục có mặt vát", dims={"Dài": d.shaft_key_l, "Gân rộng": d.shaft_key_rib_w}),
           Part("out_shaft_key", "Chốt mặt vát trục ra (tùy chọn)", PRINT, hardware.shaft_key(d, output=True),
               [at(d.shaft_z1 - d.shaft_key_l, rot=moving_angle + d.out_key_angle - d.bore_key_angle)], "#e666b3", 3.5,
               note="Chỉ dùng khi trục có mặt vát", dims={"Dài": d.shaft_key_l, "Gân rộng": d.shaft_key_rib_w})]
          if d.has_flat else []),
        Part("planet", f"Bánh răng planet {d.zp}T", PRINT, gear_parts.planet(d), on_planets(d.gear_z0), "#33bf4d", 4,
             dims={"Số răng": d.zp, "Mô-đun": d.m, "Lỗ ổ đỡ": d.planet_bore, "Bề rộng": d.w}),
    ]
    if d.planet_bearings:
        parts += [
            Part("bearing_693", "Vòng bi 693 (3x8x4)", BUY, hardware.bearing_693(d),
                 on_pins(d.gear_z0) + on_pins(d.gear_z1 - d.bearing_693.h), "#8ca6cc", 5, note="2 cái mỗi planet"),
            Part("planet_tube", "Ống cách giữa 2 vòng bi 693", PRINT, hardware.planet_tube(d),
                 on_pins(d.gear_z0 + d.bearing_693.h), "#f299bf", 6,
                 dims={"Đường kính ngoài": d.tube_od, "Lỗ": d.tube_bore, "Dài": d.tube_l}),
            Part("pin", f"Chốt thép Ø3x{f(d.pin_l)}", BUY, hardware.pin(d), on_pins(d.gear_z0), "#ccccd9", 8, note="Trục của planet"),
            Part("pin_sleeve", f"Ống lót chốt 3/6x{f(d.sleeve_h)}", PRINT, hardware.pin_sleeve(d), on_pins(d.carrier_z0), "#996633", 8,
                 dims={"Đường kính ngoài": d.sleeve_od, "Lỗ": d.sleeve_bore, "Dài": d.sleeve_h}),
        ]
    else:
        parts += [
            Part("bushing_planet", f"Bạc đồng 8x6x{f(d.bushing_h)}", BUY, hardware.bushing_planet(d), on_pins(d.gear_z0), "#cc9933", 5),
            Part("pin", f"Chốt thép Ø6x{f(d.pin_l)}", BUY, hardware.pin(d), on_pins(d.gear_z0), "#ccccd9", 6, note="Trục của planet"),
        ]
    parts += [
        Part("pin_washer", f"Vòng đệm chốt {f(d.pin_washer_od)}x{f(d.pin_washer_bore)}x{f(d.pin_washer_h)}", PRINT,
             hardware.pin_washer(d), on_pins(d.gear_z1), "#d9c27a", carrier_layer - 0.5,
             note="Lót khe giữa planet và đĩa carrier",
             dims={"Đường kính ngoài": d.pin_washer_od, "Lỗ": d.pin_washer_bore, "Dày": d.pin_washer_h}),
        Part("carrier", "Carrier và trục ra", PRINT, carrier.carrier(d), [at(d.carrier_z0, rot=moving_angle)], "#e63333", carrier_layer,
             dims={"Đường kính đĩa": d.disc_d, "Trục ra": d.shaft_d, "Cao": d.shaft_z1 - d.carrier_z0, "Lỗ chốt": d.pin_hole_d,
                   "Bán kính chốt": d.a, "4 lỗ trục ra": d.out_hole_d, "Vòng tròn 4 lỗ": 2 * d.out_pcd_r, "Lỗ giữa": d.out_bore_d}),
        Part("output_screw", f"Vít M3x{d.out_screw_l}", BUY, None, [None] * len(d.out_screw_angles),
             note="Kẹp trục bị dẫn trong carrier"),
        Part("cap_washer", "Vòng đệm nắp", PRINT, housing.cap_washer(d), [at(d.gear_z1)], "#73bfe6", washer_layer,
             dims={"Đường kính ngoài": d.washer_ring_od, "Lòng carrier": d.cavity_d, "Ổ đỡ": d.seat_d,
                   "Cao": d.bearing_top_z - d.gear_z1}),
    ]
    if d.bushing_output:
        parts += [
            Part("sleeve_62", "Ống lót nhựa 62/44x12", PRINT, hardware.sleeve_62(d), [at(d.out_z0)], "#59cccc", washer_layer + 1,
                 dims={"Đường kính ngoài": d.sleeve62_od, "Lỗ": d.sleeve62_bore, "Cao": d.out_h}),
            Part("output_support", d.support_name, BUY, hardware.bushing_40(d), [at(d.out_z0)], "#cc9933", washer_layer + 2,
                 note="Đỡ trục ra"),
        ]
    else:
        parts.append(Part("output_support", d.support_name, BUY, hardware.bearing_6908(d), [at(d.out_z0)], "#8ca6cc",
                          washer_layer + 1, note="Đỡ trục ra"))
    parts += [
        Part("cap", "Nắp", PRINT, housing.cap(d), [at(d.wall_z)], "#9959d9", cap_layer, flip=True,
             dims={"Đường kính thân": d.housing_od, "Cao": d.cap_t, "Lòng chứa ring": d.cap_recess_d, "Lỗ thoát trục": d.bore_d}),
        Part("cap_screw", f"Vít M3x{d.cap_screw_l} đầu trụ", BUY, hardware.screw(d.cap_screw_l, 5.0, d.cap_head_h),
             [at(d.cap_z1, x, y) for x, y in lugs], "#0d0d0d", cap_layer + 1, note="Siết nắp, tấm đế và đai ốc"),
    ]
    return SimpleNamespace(design=d, parts=parts)


def _direct_model(d, at, lugs, motor_xy, shaft_rot):
    """Ratio 1: the motor shaft drives the output shaft.  No planetary gears."""
    parts = [
        Part("motor", f"Motor {d.motor.label}", BUY, hardware.motor(d, shaft_rot), [at(0)], "#4d4d54", 0,
             note=f"Trục Ø{d.motor.shaft_d:g}"),
        Part("plate", "Tấm đế motor", PRINT, housing.plate(d), [at(0)], "#ffd91a", 1),
        Part("motor_screw", f"Vít M{d.motor_screw_d:g}x{d.motor_screw_l} đầu trụ", BUY,
             hardware.screw(d.motor_screw_l, d.motor_head_d, d.motor_head_h, d.motor_screw_d),
             [at(d.motor_screw_z, x, y) for x, y in motor_xy], "#0d0d0d", 1.5, note="Tấm đế vào motor"),
        Part("carrier", "Trục ra truyền thẳng", PRINT, carrier.carrier(d), [at(d.carrier_z0)], "#e63333", 4),
        Part("cap_washer", "Vòng đệm nắp", PRINT, housing.cap_washer(d), [at(d.gear_z1)], "#73bfe6", 5),
        Part("output_support", d.support_name, BUY,
             hardware.bushing_40(d) if d.bushing_output else hardware.bearing_6908(d), [at(d.out_z0)], "#8ca6cc", 6),
        Part("cap", "Nắp", PRINT, housing.cap(d), [at(d.wall_z)], "#9959d9", 7, flip=True),
        Part("cap_screw", f"Vít M3x{d.cap_screw_l} đầu trụ", BUY, hardware.screw(d.cap_screw_l, 5.0, d.cap_head_h),
             [at(d.cap_z1, x, y) for x, y in lugs], "#0d0d0d", 8),
    ]
    if d.bushing_output:
        parts.insert(6, Part("sleeve_62", "Ống lót nhựa", PRINT, hardware.sleeve_62(d), [at(d.out_z0)], "#59cccc", 5.5))
    return SimpleNamespace(design=d, parts=parts)


@lru_cache(maxsize=1)
def coupon_part():
    """Fit test piece, the same for every configuration."""
    return Part("coupon_fit", "Mẫu thử độ khít (in trước tiên)", PRINT, coupon.coupon(), [Pos(0, 0, 0)])


def printed(model):
    return [p for p in model.parts if p.source == PRINT]


def exploded_offset(model, part, gap=14.0):
    """z shift of a part in the exploded view."""
    return part.layer * gap


def assembly(model):
    """Labelled, coloured compound for the STEP export."""
    children = []
    for p in model.parts:
        if p.shape is None:
            continue
        for loc in p.places:
            s = loc * p.shape
            s.label = p.id                 # copies share one STEP product, so they share its name
            s.color = Color(p.color)
            children.append(s)
    return Compound(label="gearbox", children=children)
