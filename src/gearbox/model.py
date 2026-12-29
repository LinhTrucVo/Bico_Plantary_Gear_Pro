"""The complete gearbox: which parts exist, how many, where they sit.  BOM, exports, checks and the web view all read this."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from types import SimpleNamespace

from build123d import Color, Compound, Pos, Rot

from . import gears
from .design import M3, NEMA17, Design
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
        """Shape in print orientation, resting on z = 0."""
        s = Rot(180, 0, 0) * self.shape if self.flip else self.shape
        return Pos(0, 0, -s.bounding_box().min.Z) * s


def build_model(cfg=None, moving_angle=0.0):
    """moving_angle: carrier rotation in degrees (used by the collision tests)."""
    d = Design(cfg)
    sun_rot, planets = gears.pose(d, moving_angle)
    at = lambda z, x=0.0, y=0.0, rot=0.0: Pos(x, y, z) * Rot(0, 0, rot)
    lugs = [polar(d.lug_r, g) for g in d.lug_angles]
    p = NEMA17.pitch / 2
    motor_xy = [(p, p), (-p, p), (-p, -p), (p, -p)]
    on_planets = lambda z: [at(z, *polar(d.a, ang), rot) for ang, rot in planets]
    s = d.support
    f = lambda v: f"{v:g}"

    parts = [
        Part("motor", "Motor NEMA17", BUY, hardware.motor(d, sun_rot), [at(-NEMA17.length)], "#3c3f46", 0,
             note=f"Trục Ø5 {'chữ D' if d.d_shaft else 'tròn'}, dài tối đa {f(d.shaft_l)} mm"),
        Part("motor_screw", f"Vít M3x{d.motor_screw_l} đầu trụ", BUY, hardware.screw(d.motor_screw_l),
             [at(d.motor_seat_z - d.motor_screw_l, x, y) for x, y in motor_xy], "#22252b", 1.6, note="Tấm đế vào motor"),
        Part("nut", "Đai ốc M3", BUY, hardware.nut(d), [at(d.nut_depth - M3.nut_h, x, y, g) for (x, y), g in zip(lugs, d.lug_angles)],
             "#c9ccd3", 0.6, note="Hốc dưới tấm đế"),
        Part("plate", "Tấm đế", PRINT, housing.plate(d), [at(0)], "#f2c230", 1,
             dims={"Đường kính thân": d.housing_od, "Cao": d.wall_z, "Độ dày sàn": d.floor_z, "Lỗ đặt ring": d.ring_seat_d,
                   "Lỗ định tâm motor": d.pilot_d, "Lưới lỗ motor": NEMA17.pitch, "Vòng tròn vít nắp": 2 * d.lug_r}),
        Part("ring_key", "Chốt chống xoay ring", PRINT, housing.ring_key(d), [at(d.floor_z, *polar(d.key_r, d.key_angle))], "#f59e42", 1.7,
             dims={"Đường kính": d.key_d, "Dài": d.key_h}),
        Part("ring", f"Bánh răng ring {d.zr}T", PRINT, gear_parts.ring(d), [at(d.floor_z)], "#3f7ae0", 2.2,
             dims={"Số răng": d.zr, "Mô-đun": d.m, "Đường kính ngoài": d.ring_od, "Cao": d.ring_h, "Rãnh chốt": d.key_hole_d}),
        Part("sun", f"Bánh răng sun {d.zs}T", PRINT, gear_parts.sun(d), [at(d.sun_z0, rot=sun_rot)], "#ef7d22", 3.2, flip=True,
             dims={"Số răng": d.zs, "Mô-đun": d.m, "Đường kính đỉnh": 2 * d.sun_tip_r, "Lỗ trục": d.sun_bore,
                   "Cao": d.hub_h + d.w, "Hub": d.hub_d}),
        Part("grub_screw", "Vít chặn M3x4", BUY, None, [None] * len(d.grub_angles),
             note="Giữ sun trên trục dẫn" if d.stacked else "Giữ sun trên trục motor"),
        Part("planet", f"Bánh răng planet {d.zp}T", PRINT, gear_parts.planet(d), on_planets(d.gear_z0), "#37b36b", 4.2,
             dims={"Số răng": d.zp, "Mô-đun": d.m, "Đường kính đỉnh": 2 * d.planet_tip_r, "Lỗ ổ đỡ": d.planet_bore, "Bề rộng": d.w}),
    ]
    if d.planet_bearings:
        parts.append(Part("bearing_693", "Vòng bi 693 (3x8x4)", BUY, hardware.planet_bearing(d),
                          on_planets(d.gear_z0) + on_planets(d.gear_z1 - 4), "#9fb4cc", 5.0, note="2 cái mỗi planet"))
        if d.tube_l > 0:
            parts.append(Part("planet_tube", "Ống cách 2 vòng bi 693", PRINT, hardware.planet_tube(d), on_planets(d.gear_z0 + 4), "#d987b3", 4.7,
                              dims={"Đường kính ngoài": 5, "Lỗ": 3 + d.fit, "Dài": d.tube_l}))
    else:
        parts.append(Part("bushing_planet", f"Bạc đồng 6x8x{f(d.w)}", BUY, hardware.planet_bushing(d), on_planets(d.gear_z0), "#c98f3c", 5.0))
    parts += [
        Part("pin", f"Chốt thép Ø{d.pin_d}x{d.pin_l}", BUY, hardware.pin(d), on_planets(d.gear_z0), "#d5d8de", 5.8, note="Trục của planet"),
        Part("carrier", "Carrier và trục ra", PRINT, carrier.carrier(d), [at(d.carrier_z0, rot=moving_angle)], "#d94141", 6.6,
             dims={"Đường kính đĩa": d.disc_d, "Trục ra": d.shaft_d, "Cao": d.shaft_z1 - d.carrier_z0, "Lỗ chốt": d.pin_hole_d,
                   "Bán kính chốt": d.a, "4 lỗ trục ra": d.out_hole_d, "Vòng tròn 4 lỗ": 2 * d.out_pcd_r}),
        Part("spacer", "Vòng đỡ ổ trục ra", PRINT, housing.spacer(d), [at(d.gear_z1)], "#5ec4cf", 7.8, flip=True,
             dims={"Đường kính ngoài": d.ring_od, "Lòng trong": d.cavity_d, "Lỗ vành": d.lip_d, "Cao": d.spacer_h}),
        Part("output_support", s.name, BUY, hardware.output_support(d), [at(d.bearing_z0)], "#c98f3c" if d.cfg.output_support == "bushing" else "#9fb4cc", 9.0,
             note="Đỡ trục ra"),
        Part("cap", "Nắp", PRINT, housing.cap(d), [at(d.wall_z)], "#8d63d6", 12, flip=True,
             dims={"Đường kính thân": d.housing_od, "Cao": d.cap_z1 - d.wall_z, "Ổ vòng bi": d.seat_d, "Lòng chứa ring": d.ring_seat_d,
                   "Lỗ thoát trục": d.lip_d}),
        Part("cap_screw", f"Vít M3x{d.cap_screw_l} đầu trụ", BUY, hardware.screw(d.cap_screw_l), [at(0.2, x, y) for x, y in lugs], "#22252b", 13.5,
             note="Siết nắp, tấm đế và đai ốc"),
    ]
    if d.stacked:                       # sits on another gearbox instead of a motor
        parts = [p for p in parts if p.id not in ("motor", "motor_screw")]
        parts.append(Part("plate_washer", "Vòng đệm tấm đế", PRINT, housing.plate_washer(d), [at(d.washer_z0)], "#f2a930", 1.35,
                          note="Đặt vào tấm đế", dims={"Đường kính đĩa": d.washer_od, "Lỗ giữa": d.washer_bore_d,
                                                        "Dày": d.washer_h, "Tai rộng": d.washer_tab_w}))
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
