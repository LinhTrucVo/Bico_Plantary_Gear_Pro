"""Mounting data for the motors offered in OPTIONS.

Each BLDC entry follows one named product.  The same size code from another maker can differ.
Lengths are mm.  `holes` are (x, y) on the mounting face.  `flat` is the D-flat distance from the axis, or None.
"""
from __future__ import annotations

import math
from types import SimpleNamespace


def _square(pitch):
    h = pitch / 2
    return ((h, h), (-h, h), (-h, -h), (h, -h))


def _rect(dx, dy):
    return ((dx / 2, dy / 2), (-dx / 2, dy / 2), (-dx / 2, -dy / 2), (dx / 2, -dy / 2))


def _circle(diameter, count=4, start=45.0):
    r = diameter / 2
    return tuple((r * math.cos(math.radians(start + i * 360 / count)),
                  r * math.sin(math.radians(start + i * 360 / count))) for i in range(count))


# NEMA17 keeps the reviewed model: shaft length 15 mm, not the 24 mm often printed on datasheets.
NEMA17 = SimpleNamespace(
    id="nema17", label="NEMA17", kind="stepper", shape="square",
    size=42.3, chamfer=5.0, length=40.0, pilot_d=22.0, pilot_h=2.0,
    shaft_d=5.0, shaft_l=15.0, flat=4.5, hole_d=3.0, hole_depth=4.5,
    screw_d=3.0, holes=_square(31.0), source="Mô hình NEMA17 đang dùng trong bản đã review",
)

MOTORS = {
    "nema17": NEMA17,
    "nema23": SimpleNamespace(
        id="nema23", label="NEMA23", kind="stepper", shape="square",
        size=56.4, chamfer=5.0, length=56.0, pilot_d=38.1, pilot_h=1.6,
        shaft_d=6.35, shaft_l=21.0, flat=5.71, hole_d=5.1, hole_depth=6.0,
        screw_d=5.0, holes=_square(47.14),
        source="NEMA ICS 16, khung 23: mặt 56.4, lỗ 47.14, pilot 38.1x1.6, lỗ thông 5.1, trục 6.35",
    ),
    "bldc_1503": SimpleNamespace(
        id="bldc_1503", label="BLDC 1503", kind="bldc", shape="round",
        size=19.0, chamfer=0.0, length=15.4, pilot_d=0.0, pilot_h=0.0,
        shaft_d=1.5, shaft_l=3.0, flat=None, hole_d=2.0, hole_depth=3.0,
        screw_d=2.0, holes=_circle(12.0),
        source="VCI SPARK 1503: Ø19 x 15.4, trục Ø1.5 dài 3, 4x M2 trên vòng Ø12",
    ),
    "bldc_1504": SimpleNamespace(
        id="bldc_1504", label="BLDC 1504", kind="bldc", shape="round",
        size=21.6, chamfer=0.0, length=13.45, pilot_d=0.0, pilot_h=0.0,
        shaft_d=1.5, shaft_l=4.0, flat=None, hole_d=2.0, hole_depth=3.0,
        screw_d=2.0, holes=_square(9.0),
        source="iFlight XING 1504: Ø21.6 x 13.45, trục Ø1.5 nhô 4.0, 4x M2 bước 9x9",
    ),
    "bldc_2208": SimpleNamespace(
        id="bldc_2208", label="BLDC 2208", kind="bldc", shape="round",
        size=27.5, chamfer=0.0, length=26.5, pilot_d=9.0, pilot_h=1.5,
        shaft_d=3.0, shaft_l=1.5, flat=None, hole_d=2.5, hole_depth=3.0,
        screw_d=3.0, holes=_rect(16.0, 19.0),
        source="DFRobot FIT1035: Ø27.5, thân 26.5, trục Ø3 nhô 1.5, 4x M3 bước 16x19",
    ),
    "bldc_2804": SimpleNamespace(
        id="bldc_2804", label="BLDC 2804", kind="bldc", shape="round",
        size=34.5, chamfer=0.0, length=15.0, pilot_d=12.0, pilot_h=4.5,
        shaft_d=12.0, shaft_l=4.5, flat=None, hole_d=2.2, hole_depth=4.0,
        screw_d=2.5, holes=_square(13.4),
        source="DFRobot FIT1034: Ø34.5, thân 15, trục rỗng Ø12 nhô 4.5, 4x M2.5 bước 13.4",
    ),
    "bldc_2808": SimpleNamespace(
        id="bldc_2808", label="BLDC 2808", kind="bldc", shape="round",
        size=34.8, chamfer=0.0, length=22.0, pilot_d=0.0, pilot_h=0.0,
        shaft_d=5.0, shaft_l=15.0, flat=None, hole_d=3.0, hole_depth=4.0,
        screw_d=3.0, holes=_circle(19.0),
        source="EMAX E3 2808: Ø34.8, trục Ø5 nhô 15, 4x M3 trên vòng Ø19",
    ),
    "bldc_4015": SimpleNamespace(
        id="bldc_4015", label="BLDC 4015", kind="bldc", shape="round",
        size=45.0, chamfer=0.0, length=25.0, pilot_d=10.0, pilot_h=1.0,
        shaft_d=10.0, shaft_l=1.0, flat=None, hole_d=2.1, hole_depth=3.0,
        screw_d=2.5, holes=_circle(26.0),
        source="DFRobot FIT1036: Ø45, thân 25, trục rỗng Ø10, 4x M2.5 trên vòng Ø26",
    ),
}
