"""Writes STEP, STL and 3MF files.  Used by the CLI and, unchanged, by the browser."""
from __future__ import annotations

import json
from pathlib import Path

from build123d import export_step

from . import bom
from .meshio import shelf_layout, stl_bytes, tessellate, threemf_bytes
from .model import assembly, coupon_part, printed

HOW_TO = """HỘP SỐ HÀNH TINH - CÁCH DÙNG BỘ FILE NÀY

3mf/print_all.3mf   tất cả chi tiết cần in, đủ số lượng, đã xoay đúng chiều in (mở bằng Bambu Studio, Orca, Prusa...)
3mf/, stl/          từng chi tiết riêng, tên file trùng cột "Tên file" trong BOM
step/               bản CAD chính xác để sửa tiếp; gearbox_assembly.step là cả bộ đã lắp
bom/                danh sách chi tiết in và mua
config.json         thông số đã dùng; nạp lại được trên trang web

THỨ TỰ NÊN LÀM
1. In coupon_fit trước. Mỗi hàng có 1 đến 4 khía ở mép trái, ứng với bù lỗ 0.15 / 0.2 / 0.25 / 0.3 mm.
   Các cột là lỗ 3, 5, 6, 8 mm. Chọn hàng vừa tay, nhập số đó vào "Bù lỗ" rồi tạo lại file.
2. In các chi tiết còn lại. Gợi ý: PETG hoặc PLA+, lớp 0.2 mm, 4 vòng tường, độ đặc từ 40%, không cần support.
   plate_washer chỉ cần cho tầng xếp chồng. shaft_key chỉ cần khi trục có mặt vát.
3. Bôi mỡ lên răng trước khi lắp.
"""


def write_files(model, out, kinds=("step", "stl", "3mf", "bom")):
    """Fills out/{step,stl,3mf,bom}.  Returns the list of written files."""
    out = Path(out)
    d = model.design
    written = []

    def put(rel, data):
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
        written.append(path)

    parts = printed(model) + [coupon_part()]
    if "stl" in kinds or "3mf" in kinds:
        plate = []
        for p in parts:
            verts, tris = tessellate(p.printable())
            if "stl" in kinds:
                put(f"stl/{p.id}.stl", stl_bytes(verts, tris))
            if "3mf" in kinds:
                put(f"3mf/{p.id}.3mf", threemf_bytes([(p.name, verts, tris, [(0, 0)])]))
                if p is not coupon_part():
                    plate.append((p, verts, tris))
        if plate:
            sizes = [tuple(v[:, :2].max(0) - v[:, :2].min(0)) for p, v, _ in plate for _ in range(p.qty)]
            centres = iter(shelf_layout(sizes))
            put("3mf/print_all.3mf", threemf_bytes([(p.name, v, t, [next(centres) for _ in range(p.qty)]) for p, v, t in plate]))
    if "step" in kinds:
        (out / "step").mkdir(parents=True, exist_ok=True)
        for p in parts:
            path = out / f"step/{p.id}.step"
            export_step(p.shape, str(path))
            written.append(path)
        path = out / "step/gearbox_assembly.step"
        export_step(assembly(model), str(path))
        written.append(path)
    if "bom" in kinds:
        put("bom/BOM.csv", bom.to_csv(model))
        put("bom/BOM.md", "# BOM\n\n" + bom.to_markdown(model))
    put("config.json", json.dumps(vars(d.cfg), ensure_ascii=False, indent=2) + "\n")
    put("HUONG_DAN.txt", HOW_TO)
    return written
