"""User-facing options.  This is the ONLY place that defines what can be customised.

The web form, the CLI and the config files in configs/*.json are all generated from / validated against OPTIONS.
Lengths are in mm, angles in degrees.  Everything that is not listed here is derived in design.py.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from types import SimpleNamespace


class ConfigError(ValueError):
    """Invalid option values or an impossible combination.  `problems` is a list of messages for the user."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))


@dataclass(frozen=True)
class Option:
    key: str
    group: str
    label: str
    default: object
    help: str = ""
    choices: tuple | None = None      # ((value, label), ...) -> drop-down
    min: float | None = None          # number -> min / max / step
    max: float | None = None
    step: float | None = None
    unit: str = "mm"


# (sun, planet, ring) teeth, 3 planets.  ratio = 1 + ring / sun
RATIOS = {
    "4:1": (18, 18, 54),
    "4.5:1": (16, 20, 56),
    "4.8:1": (15, 21, 57),
    "5:1": (18, 27, 72),
    "6:1": (15, 30, 75),
}

BASIC = "Cơ bản"
FIT = "Độ khít khi in"
PLATE = "Tấm đế"
RING = "Ring và vỏ"
CARRIER = "Carrier và trục ra"

OPTIONS = (
    # ---- basic: enough for most users
    Option("ratio", BASIC, "Tỉ số truyền", "4.5:1", "Motor quay bao nhiêu vòng thì trục ra quay 1 vòng. Tỉ số lớn: khỏe hơn, chậm hơn, hộp to hơn.",
           choices=tuple((k, f"{k}  ({s}/{p}/{r} răng)") for k, (s, p, r) in RATIOS.items())),
    Option("motor_shaft", BASIC, "Trục motor NEMA17 (Ø5)", "d", "Trục có mặt vát giữ bánh răng chắc hơn nhiều so với trục tròn.",
           choices=(("d", "Có mặt vát (chữ D, còn 4.5 mm)"), ("round", "Tròn, giữ bằng 2 vít chặn"))),
    Option("motor_shaft_length", BASIC, "Chiều dài trục motor", 24.0, "Đo từ mặt motor (mặt phẳng lớn) đến đầu trục.", min=14, max=25, step=0.5),
    Option("gear_width", BASIC, "Bề rộng bánh răng", 10, "Rộng hơn thì khỏe hơn nhưng hộp dày hơn.",
           choices=((8, "8 mm (mỏng)"), (10, "10 mm (chuẩn)"), (12, "12 mm (khỏe)"))),
    Option("output_support", BASIC, "Ổ đỡ trục ra", "6908", "Chi tiết mua sẵn đỡ trục ra Ø40.",
           choices=(("6908", "Vòng bi 6908 (40x62x12), chắc"), ("6808", "Vòng bi 6808 (40x52x7), mỏng hơn 5 mm"),
                    ("bushing", "Bạc đồng 40x44x12"))),
    Option("planet_support", BASIC, "Ổ đỡ planet", "bearing", "Chi tiết mua sẵn nằm trong 3 bánh răng planet.",
           choices=(("bearing", "6 vòng bi 693 (3x8x4)"), ("bushing", "3 bạc đồng 6x8"))),
    # ---- printer calibration
    Option("fit_hole", FIT, "Bù lỗ", 0.15, "Cộng vào đường kính mọi lỗ in. Lắp chặt quá: tăng. Lỏng quá: giảm. In coupon_fit để chọn số đúng.", min=0, max=0.5, step=0.05),
    Option("backlash", FIT, "Độ rơ răng", 0.15, "Khe giữa hai răng ăn khớp. Kẹt hoặc ồn: tăng. Rơ quá: giảm. Độc lập với bù lỗ.", min=0.05, max=0.5, step=0.05),
    Option("shaft_fit", FIT, "Bù trục ra", -0.1, "Cộng vào đường kính trục Ø40. Âm = nhỏ hơn để luồn vào vòng bi.", min=-0.4, max=0, step=0.05),
    # ---- part parameters
    Option("stacked", PLATE, "Tầng xếp chồng", "no", "Tầng đặt trên một hộp số khác: không gắn motor, tấm đế có lỗ Ø40 và thêm vòng đệm tấm đế.",
           choices=(("no", "Không (tầng gắn motor)"), ("yes", "Có (đặt trên tầng khác)"))),
    Option("plate_floor", PLATE, "Độ dày sàn tấm đế", 6.0, "Mỏng hơn thì hộp thấp hơn nhưng yếu hơn.", min=5, max=10, step=0.5),
    Option("ring_key_angle", RING, "Góc chốt chống xoay ring", 90.0, "Tính từ trục X, ngược chiều kim đồng hồ.", min=0, max=359, step=1, unit="độ"),
    Option("ring_wall", RING, "Độ dày thành ring", 3.25, "Từ chân răng ra mặt ngoài ring.", min=3, max=6, step=0.25),
    Option("housing_wall", RING, "Độ dày vỏ", 5.0, "Từ mặt ngoài ring ra mặt ngoài hộp.", min=4, max=8, step=0.5),
    Option("carrier_disc", CARRIER, "Độ dày đĩa carrier", 6.5, "Phải đủ dày để giữ chốt planet.", min=6.5, max=10, step=0.5),
    Option("shaft_extra", CARRIER, "Trục ra nhô khỏi nắp", 2.5, "", min=0.5, max=20, step=0.5),
    Option("output_hole_d", CARRIER, "Đường kính 4 lỗ trục ra", 6.0, "4 lỗ truyền lực ra ngoài.", min=3, max=8, step=0.5),
    Option("output_hole_pcd", CARRIER, "Vòng tròn 4 lỗ trục ra", 22.0, "Đường kính vòng tròn đi qua tâm 4 lỗ.", min=16, max=28, step=1),
    Option("output_hole_depth", CARRIER, "Độ sâu lỗ trục ra", 8.0, "", min=4, max=12, step=1),
    Option("output_bore_d", CARRIER, "Lỗ giữa trục ra", 5.0, "Chỉ để định tâm, không dùng để truyền lực.", min=3, max=8, step=0.5),
    Option("output_groove", CARRIER, "Rãnh trong lỗ trục ra", 1.0, "Rãnh vuông hướng 45° trong 4 lỗ và lỗ giữa. 0 = không có rãnh.", min=0, max=2, step=0.5),
)
BY_KEY = {o.key: o for o in OPTIONS}


def defaults() -> dict:
    return {o.key: o.default for o in OPTIONS}


def schema() -> list[dict]:
    """JSON-ready description of the form."""
    return [asdict(o) for o in OPTIONS]


def make_config(values: dict | None = None) -> SimpleNamespace:
    """Defaults + `values`, validated one by one.  Combinations are checked in design.Design."""
    problems, out = [], defaults()
    for key, value in (values or {}).items():
        opt = BY_KEY.get(key)
        if opt is None:
            problems.append(f"Không có thông số tên '{key}'.")
        elif opt.choices:
            allowed = {str(v): v for v, _ in opt.choices}
            if str(value) in allowed:
                out[key] = allowed[str(value)]
            else:
                problems.append(f"{opt.label}: '{value}' không hợp lệ. Chọn một trong: {', '.join(allowed)}.")
        else:
            try:
                number = float(value)
            except (TypeError, ValueError):
                problems.append(f"{opt.label}: '{value}' không phải là số.")
                continue
            if opt.min <= number <= opt.max:          # also rejects NaN
                out[key] = number
            else:
                problems.append(f"{opt.label}: {value} nằm ngoài khoảng {opt.min:g} đến {opt.max:g} {opt.unit}.")
    if problems:
        raise ConfigError(problems)
    return SimpleNamespace(**out)


def load_config(path) -> SimpleNamespace:
    return make_config(json.loads(Path(path).read_text(encoding="utf-8-sig")))
