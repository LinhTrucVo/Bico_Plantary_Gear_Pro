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
    role: str = ""                    # preset / detail / fit: the web form hides detail when a preset is shown


BASIC = "Cơ bản"
FIT = "Độ khít khi in"
PRESET_KEYS = ("module", "motor", "tooth", "ratio", "output_support", "planet_support")
# Regular pytest / gearbox check cover only these files.  Add a name after review, a real test, and approval.
REVIEWED_CONFIGS = ("nema17_45.json", "nema17_45_oilite.json")

# Combo box: reviewed first, then efficiency high to low.  recommended=False marks a bulky, fragile or hard-to-print set.
PRESETS = (
    {"id": "nema17_45", "label": "NEMA17, M1, 4.5:1, vòng bi 6908 và 693 — đề xuất, đã review",
     "recommended": True, "module": "1", "motor": "nema17", "tooth": "spur", "ratio": "4.5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_45_oilite", "label": "NEMA17, M1, 4.5:1, bạc đồng — đề xuất, đã review",
     "recommended": True, "module": "1", "motor": "nema17", "tooth": "spur", "ratio": "4.5",
     "output_support": "bushing", "planet_support": "bushing"},
    {"id": "nema17_5", "label": "NEMA17, M1, 5:1, vòng bi — đề xuất",
     "recommended": True, "module": "1", "motor": "nema17", "tooth": "spur", "ratio": "5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_4", "label": "NEMA17, M1, 4:1, vòng bi — đề xuất",
     "recommended": True, "module": "1", "motor": "nema17", "tooth": "spur", "ratio": "4",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_35", "label": "NEMA17, M1, 3.5:1, vòng bi — đề xuất",
     "recommended": True, "module": "1", "motor": "nema17", "tooth": "spur", "ratio": "3.5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_1", "label": "NEMA17, truyền thẳng 1:1 — đề xuất khi không cần giảm tốc",
     "recommended": True, "module": "1", "motor": "nema17", "tooth": "spur", "ratio": "1",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema23_45", "label": "NEMA23, M1, 4.5:1, vòng bi — đề xuất",
     "recommended": True, "module": "1", "motor": "nema23", "tooth": "spur", "ratio": "4.5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "bldc_2808_m08", "label": "BLDC 2808, M0.8, 4.5:1, vòng bi — đề xuất, hộp gọn",
     "recommended": True, "module": "0.8", "motor": "bldc_2808", "tooth": "spur", "ratio": "4.5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_6", "label": "NEMA17, M1, 6:1, vòng bi — kém hiệu quả, thân lớn",
     "recommended": False, "module": "1", "motor": "nema17", "tooth": "spur", "ratio": "6",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_45_helical", "label": "NEMA17, M1, 4.5:1, răng chéo — kém hiệu quả, khó in",
     "recommended": False, "module": "1", "motor": "nema17", "tooth": "helical", "ratio": "4.5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "bldc_2808_45", "label": "BLDC 2808, M1, 4.5:1 — kém hiệu quả, thân dư so với motor",
     "recommended": False, "module": "1", "motor": "bldc_2808", "tooth": "spur", "ratio": "4.5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_m15", "label": "NEMA17, M1.5, 4.5:1 — kém hiệu quả, thân lớn",
     "recommended": False, "module": "1.5", "motor": "nema17", "tooth": "spur", "ratio": "4.5",
     "output_support": "6908", "planet_support": "bearing"},
    {"id": "nema17_m03", "label": "NEMA17, M0.3, 4.5:1 — kém hiệu quả, răng nhỏ khó in",
     "recommended": False, "module": "0.3", "motor": "nema17", "tooth": "spur", "ratio": "4.5",
     "output_support": "6908", "planet_support": "bearing"},
)
PRESET_BY_ID = {p["id"]: p for p in PRESETS}

OPTIONS = (
    Option("preset", BASIC, "Tổ hợp", "nema17_45",
           "Chọn một tổ hợp. Bản đã review đứng trước, rồi xếp theo hiệu quả từ cao xuống thấp. Độ khít khi in vẫn chỉnh được.",
           choices=tuple((p["id"], p["label"]) for p in PRESETS), role="preset"),
    Option("module", BASIC, "Module bánh răng", "1", "Module càng nhỏ thì hộp càng nhỏ. Bản đã review dùng M1.",
           choices=(("0.3", "M0.3"), ("0.5", "M0.5"), ("0.8", "M0.8"), ("1", "M1.0"), ("1.5", "M1.5")), role="detail"),
    Option("motor", BASIC, "Motor", "nema17", "Mỗi mã BLDC theo một mẫu đã ghi trong README. Hãng khác có thể không khớp lỗ.",
           choices=(("nema17", "Stepper NEMA17"), ("nema23", "Stepper NEMA23"),
                    ("bldc_1503", "BLDC 1503"), ("bldc_1504", "BLDC 1504"), ("bldc_2208", "BLDC 2208"),
                    ("bldc_2804", "BLDC 2804"), ("bldc_2808", "BLDC 2808"), ("bldc_4015", "BLDC 4015")), role="detail"),
    Option("tooth", BASIC, "Kiểu răng", "spur", "Răng thẳng là bản đã review. Răng chéo dùng góc xoắn 15°.",
           choices=(("spur", "Răng thẳng"), ("helical", "Răng chéo")), role="detail"),
    Option("ratio", BASIC, "Tỷ số truyền", "4.5", "1 là truyền thẳng, không qua bánh răng hành tinh.",
           choices=(("1", "1:1"), ("3.5", "3.5:1"), ("4", "4:1"), ("4.5", "4.5:1"), ("5", "5:1"),
                    ("6", "6:1"), ("7", "7:1"), ("8", "8:1"), ("9", "9:1"), ("10", "10:1"),
                    ("12", "12:1"), ("15", "15:1")), role="detail"),
    Option("output_support", BASIC, "Ổ đỡ trục ra", "6908", "Chi tiết nằm giữa vòng đệm nắp và trục ra Ø40.",
           choices=(("6908", "Vòng bi 6908 (40x62x12)"), ("bushing", "Bạc đồng 40x44x12 và ống lót nhựa")), role="detail"),
    Option("planet_support", BASIC, "Ổ đỡ planet", "bearing", "Chi tiết nằm trong 3 bánh răng planet.",
           choices=(("bearing", "6 vòng bi 693 (3x8x4), chốt Ø3"), ("bushing", "3 bạc đồng 8x6x10, chốt Ø6")), role="detail"),
    Option("tooth_h", BASIC, "Chiều cao răng", 10,
           "Chiều cao bánh răng sun, planet và ring. Bản đã review dùng 10 mm.",
           min=4, max=20, step=0.05),
    Option("carrier_shaft_h", BASIC, "Chiều cao trục carrier", 21.8,
           "Từ đáy đĩa carrier đến mặt trên trục ra. Bản đã review dùng 21.8 mm.",
           min=15, max=40, step=0.05),
    Option("out_bush_bore", BASIC, "Lỗ bạc trục ra", 40,
           "Đường kính lỗ bạc đồng trục ra. Chỉ dùng khi ổ trục ra là bạc đồng. Bản oilite dùng 40 mm.",
           min=8, max=80, step=0.05),
    Option("out_bush_od", BASIC, "Đường kính ngoài bạc trục ra", 44,
           "Đường kính ngoài bạc đồng trục ra. Chỉ dùng khi ổ trục ra là bạc đồng. Bản oilite dùng 44 mm.",
           min=10, max=90, step=0.05),
    Option("out_bush_h", BASIC, "Chiều cao bạc trục ra", 12,
           "Chiều cao bạc đồng trục ra. Chỉ dùng khi ổ trục ra là bạc đồng. Bản oilite dùng 12 mm.",
           min=4, max=24, step=0.05),
    Option("planet_bush_od", BASIC, "Đường kính ngoài bạc planet", 8,
           "Đường kính ngoài bạc đồng planet. Chỉ dùng khi ổ planet là bạc đồng. Bản oilite dùng 8 mm.",
           min=4, max=20, step=0.05),
    Option("planet_bush_bore", BASIC, "Lỗ bạc planet", 6,
           "Đường kính lỗ bạc đồng planet, cũng là đường kính chốt. Chỉ dùng khi ổ planet là bạc đồng. Bản oilite dùng 6 mm.",
           min=2, max=16, step=0.05),
    Option("planet_bush_h", BASIC, "Chiều cao bạc planet", 10,
           "Chiều cao bạc đồng planet. Chỉ dùng khi ổ planet là bạc đồng. Bản oilite dùng 10 mm.",
           min=4, max=20, step=0.05),
    Option("out_bore", BASIC, "Lỗ giữa carrier", 5.25,
           "Đường kính lỗ giữa trục ra. Tối đa tùy tổ hợp: mép lỗ cách 4 lỗ kia và mép trục ít nhất 1 mm.",
           min=2, max=100, step=0.05),
    Option("out_hole", BASIC, "4 lỗ quanh trục ra", 5,
           "Đường kính danh nghĩa của 4 lỗ. Lỗ in bằng giá trị này cộng bù lỗ.",
           min=2, max=20, step=0.05),
    # ---- printer calibration
    Option("fit_hole", FIT, "Bù lỗ", 0.15, "Cộng vào đường kính lỗ; cũng quyết định độ rơ răng. Lắp chặt quá: tăng. Dưới 0.15 thì răng đâm nhau.", min=0.15, max=0.3, step=0.05, role="fit"),
    Option("contour_comp", FIT, "Bù biên ngoài", 0.0, "Cộng vào đường kính ngoài của chi tiết in. Lắp chặt quá: đặt số âm.", min=-0.2, max=0.1, step=0.05, role="fit"),
)
BY_KEY = {o.key: o for o in OPTIONS}


def defaults() -> dict:
    return {o.key: o.default for o in OPTIONS}


def schema() -> list[dict]:
    """JSON-ready description of the form."""
    return [asdict(o) for o in OPTIONS]


def preset_values() -> dict:
    """Mechanical option values of every preset, keyed by preset id."""
    return {p["id"]: {k: p[k] for k in PRESET_KEYS} for p in PRESETS}


def make_config(values: dict | None = None) -> SimpleNamespace:
    """Defaults + `values`, validated one by one.  Combinations are checked in design.Design."""
    raw = dict(values or {})
    preset = raw.pop("preset", None)
    problems, out = [], defaults()
    if preset is not None:
        if str(preset) not in PRESET_BY_ID:
            problems.append(f"Tổ hợp: '{preset}' không hợp lệ. Chọn một trong: {', '.join(PRESET_BY_ID)}.")
        else:
            out["preset"] = str(preset)
            out.update(preset_values()[str(preset)])
    for key, value in raw.items():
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
