"""On-demand experiment: try option combinations and write a report.  Not part of regular tests."""
from __future__ import annotations

import itertools
import json
from pathlib import Path

from .config import OPTIONS, PRESET_KEYS, ConfigError, defaults, make_config
from .design import Design

ROOT = Path(__file__).resolve().parents[2]
PREFERRED_RATIOS = {"1", "3.5", "4", "4.5", "5"}


def _choice_map():
    return {o.key: o for o in OPTIONS if o.key in PRESET_KEYS}


def parse_filters(pairs):
    """['motor=nema17', 'ratio=4.5'] -> {'motor': 'nema17', 'ratio': '4.5'}."""
    known = _choice_map()
    out = {}
    for raw in pairs:
        if "=" not in raw:
            raise ConfigError([f"Bộ lọc '{raw}' phải có dạng option=giá_trị."])
        key, value = raw.split("=", 1)
        opt = known.get(key)
        if opt is None:
            raise ConfigError([f"Không lọc được '{key}'. Dùng một trong: {', '.join(PRESET_KEYS)}."])
        allowed = {str(v) for v, _ in opt.choices}
        if value not in allowed:
            raise ConfigError([f"{opt.label}: '{value}' không hợp lệ. Chọn một trong: {', '.join(allowed)}."])
        out[key] = value
    return out


def iter_combinations(changed=None, filters=None):
    """Yield mechanical option dicts.  --changed varies one option; otherwise the cartesian product."""
    filters = dict(filters or {})
    opts = _choice_map()
    base = {k: defaults()[k] for k in PRESET_KEYS}
    base.update(filters)
    if changed:
        if changed not in opts:
            raise ConfigError([f"Không đổi được '{changed}'. Dùng một trong: {', '.join(PRESET_KEYS)}."])
        for value, _ in opts[changed].choices:
            if changed in filters and filters[changed] != value:
                continue
            row = dict(base)
            row[changed] = value
            yield row
        return
    keys = [k for k in PRESET_KEYS if k not in filters]
    axes = [[v for v, _ in opts[k].choices] for k in keys]
    for combo in itertools.product(*axes) if keys else [()]:
        row = dict(base)
        row.update(zip(keys, combo))
        yield row


def _layout(d):
    slack = d.housing_od - d.motor.size
    return {
        "motor": d.motor.label,
        "motor_size_mm": d.motor.size,
        "housing_od_mm": round(d.housing_od, 1),
        "height_mm": round(d.height, 1),
        "housing_minus_motor_mm": round(slack, 1),
        "teeth": "truyền thẳng" if d.direct else f"{d.zs}/{d.zp}/{d.zr}",
        "ratio": d.ratio,
    }


def _economy(cfg, d):
    """Layout / cost fitness.  No money prices: PLA and bought parts are not priced here."""
    reasons = []
    if cfg.tooth == "helical":
        reasons.append("răng chéo khó in hơn răng thẳng")
    if cfg.ratio not in PREFERRED_RATIOS:
        reasons.append(f"tỷ số {cfg.ratio}:1 ngoài khoảng 3.5–5 thường dùng")
    if cfg.module in ("0.3", "1.5"):
        reasons.append(f"module {cfg.module} kém về độ bền khi in hoặc kích thước thân")
    slack = d.housing_od - d.motor.size
    if slack > 35:
        reasons.append(f"thân Ø{d.housing_od:.1f} dư {slack:.1f} mm so với motor {d.motor.size:g}")
    if cfg.planet_support == "bushing" or cfg.output_support == "bushing":
        support = "bạc đồng"
    else:
        support = "vòng bi"
    return {
        "support": support,
        "optimal": not reasons,
        "notes": reasons or ["ổn về tỷ số, kiểu răng, module và thân so với motor"],
    }


def evaluate(values, solids=False, full=False):
    row = {"options": values, "ok": False, "problems": [], "layout": None, "economy": None, "checks": None}
    try:
        cfg = make_config(values)
        design = Design(cfg)
    except ConfigError as e:
        row["problems"] = e.problems
        return row
    row["ok"] = True
    row["layout"] = _layout(design)
    row["economy"] = _economy(cfg, design)
    if full:
        solids = True
    if solids or full:
        from . import checks
        from .model import build_model
        model = build_model(cfg)
        results = checks.run_all(model, full=full)
        failed = [c for c in results if not c.ok]
        row["checks"] = {"passed": len(results) - len(failed), "total": len(results),
                         "failed": [f"{c.name}: {c.detail}" for c in failed]}
        if failed:
            row["ok"] = False
            row["problems"] = row["checks"]["failed"]
        from .bom import summary
        row["layout"]["plastic_g"] = summary(model)["Khối lượng nhựa (PLA đặc 100%)"]
    return row


def _md(rows):
    lines = [
        "# Báo cáo thử tổ hợp",
        "",
        "Script này không chạy trong pytest hay `gearbox check`. Chỉ chạy khi cần thử tổ hợp mới.",
        "",
        f"- Số tổ hợp: {len(rows)}",
        f"- Lắp được: {sum(1 for r in rows if r['ok'])}",
        f"- Lỗi: {sum(1 for r in rows if not r['ok'])}",
        f"- Tối ưu trong số lắp được: {sum(1 for r in rows if r['ok'] and r['economy'] and r['economy']['optimal'])}",
        "",
        "| Tổ hợp | Kết quả | Kích thước | Layout | Kinh phí / tối ưu |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        opt = ", ".join(f"{k}={v}" for k, v in r["options"].items())
        if r["layout"]:
            lay = r["layout"]
            size = f"thân Ø{lay['housing_od_mm']}, cao {lay['height_mm']} mm, răng {lay['teeth']}"
            layout = f"{lay['motor']} {lay['motor_size_mm']:g} mm, thân dư {lay['housing_minus_motor_mm']} mm"
            if "plastic_g" in lay:
                layout += f", nhựa {lay['plastic_g']}"
        else:
            size, layout = "—", "—"
        if r["ok"]:
            eco = r["economy"]
            money = ("tối ưu" if eco["optimal"] else "chưa tối ưu") + f" ({eco['support']}): " + "; ".join(eco["notes"])
            status = "OK"
        else:
            money = "—"
            status = "Lỗi: " + "; ".join(r["problems"])
        lines.append(f"| `{opt}` | {status} | {size} | {layout} | {money} |")
    return "\n".join(lines) + "\n"


def run(changed=None, filters=None, solids=False, full=False, out="_report"):
    out = Path(out)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, values in enumerate(iter_combinations(changed, filters), 1):
        print(f"== {i}  " + " ".join(f"{k}={v}" for k, v in values.items()), flush=True)
        row = evaluate(values, solids=solids, full=full)
        print("   " + ("OK" if row["ok"] else "Lỗi: " + "; ".join(row["problems"])), flush=True)
        rows.append(row)
    (out / "report.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "report.md").write_text(_md(rows), encoding="utf-8")
    print(f"report -> {out / 'report.md'}")
    return True
