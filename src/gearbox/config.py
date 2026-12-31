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


BASIC = "Cơ bản"
FIT = "Độ khít khi in"

OPTIONS = (
    Option("module", BASIC, "Module bánh răng", "1", "Module càng nhỏ thì hộp càng nhỏ. Bản đã review dùng M1.",
           choices=(("0.3", "M0.3"), ("0.5", "M0.5"), ("0.8", "M0.8"), ("1", "M1.0"), ("1.5", "M1.5"))),
    Option("motor", BASIC, "Motor", "nema17", "Mỗi mã BLDC theo một mẫu đã ghi trong README. Hãng khác có thể không khớp lỗ.",
           choices=(("nema17", "Stepper NEMA17"), ("nema23", "Stepper NEMA23"),
                    ("bldc_1503", "BLDC 1503"), ("bldc_1504", "BLDC 1504"), ("bldc_2208", "BLDC 2208"),
                    ("bldc_2804", "BLDC 2804"), ("bldc_2808", "BLDC 2808"), ("bldc_4015", "BLDC 4015"))),
    Option("tooth", BASIC, "Kiểu răng", "spur", "Răng thẳng là bản đã review. Răng chéo dùng góc xoắn 15°.",
           choices=(("spur", "Răng thẳng"), ("helical", "Răng chéo"))),
    Option("ratio", BASIC, "Tỷ số truyền", "4.5", "1 là truyền thẳng, không qua bánh răng hành tinh.",
           choices=(("1", "1:1"), ("3.5", "3.5:1"), ("4", "4:1"), ("4.5", "4.5:1"), ("5", "5:1"),
                    ("6", "6:1"), ("7", "7:1"), ("8", "8:1"), ("9", "9:1"), ("10", "10:1"),
                    ("12", "12:1"), ("15", "15:1"))),
    Option("output_support", BASIC, "Ổ đỡ trục ra", "6908", "Chi tiết nằm giữa vòng đệm nắp và trục ra Ø40.",
           choices=(("6908", "Vòng bi 6908 (40x62x12)"), ("bushing", "Bạc đồng 40x44x12 và ống lót nhựa"))),
    Option("planet_support", BASIC, "Ổ đỡ planet", "bearing", "Chi tiết nằm trong 3 bánh răng planet.",
           choices=(("bearing", "6 vòng bi 693 (3x8x4), chốt Ø3"), ("bushing", "3 bạc đồng 8x6x10, chốt Ø6"))),
    # ---- printer calibration
    Option("fit_hole", FIT, "Bù lỗ", 0.15, "Cộng vào đường kính lỗ; cũng quyết định độ rơ răng. Lắp chặt quá: tăng. Dưới 0.15 thì răng đâm nhau.", min=0.15, max=0.3, step=0.05),
    Option("contour_comp", FIT, "Bù biên ngoài", 0.0, "Cộng vào đường kính ngoài của chi tiết in. Lắp chặt quá: đặt số âm.", min=-0.2, max=0.1, step=0.05),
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
