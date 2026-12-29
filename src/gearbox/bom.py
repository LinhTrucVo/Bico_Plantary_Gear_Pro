"""Bill of materials as rows, CSV and Markdown.  The PDF is in report.py."""
from __future__ import annotations

import csv
import io

from .model import PRINT

PLA = 1.24e-3        # g / mm³, solid


def rows(model):
    out = []
    for p in sorted(model.parts, key=lambda p: p.source != PRINT):
        made = p.source == PRINT
        grams = p.shape.volume * PLA if made else None
        out.append({"id": p.id, "name": p.name, "qty": p.qty, "source": "In 3D" if made else "Mua sẵn",
                    "grams": round(grams, 2 if grams < 1 else 1) if made else "", "note": p.note, "file": p.id if made else ""})
    return out


def summary(model):
    d = model.design
    total = sum(r["grams"] * r["qty"] for r in rows(model) if r["grams"] != "")
    return {
        "Tỉ số truyền": f"{d.ratio:g} : 1",
        "Số răng sun / planet / ring": f"{d.zs} / {d.zp} / {d.zr}",
        "Chiều cao hộp (mặt motor đến mặt nắp)": f"{d.height:.1f} mm",
        "Đường kính thân / qua tai vít": f"{d.housing_od:.1f} / {2 * d.lug_r + d.lug_d:.1f} mm",
        "Khối lượng nhựa (PLA đặc 100%)": f"{total:.0f} g",
    }


def to_csv(model):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(["Mã", "Tên", "Số lượng", "Loại", "Khối lượng 1 cái (g)", "Ghi chú", "Tên file"])
    for r in rows(model):
        w.writerow([r["id"], r["name"], r["qty"], r["source"], r["grams"], r["note"], r["file"]])
    return "\ufeff" + buf.getvalue()        # BOM mark: Excel opens Vietnamese text correctly


def to_markdown(model):
    lines = [f"- **{k}:** {v}" for k, v in summary(model).items()]
    lines += ["", "| Tên | SL | Loại | Ghi chú |", "|---|---|---|---|"]
    lines += [f"| {r['name']} | {r['qty']} | {r['source']} | {r['note']} |" for r in rows(model)]
    return "\n".join(lines) + "\n"
