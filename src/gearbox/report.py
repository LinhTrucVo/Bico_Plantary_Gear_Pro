"""BOM.pdf: parts list, pictures of the whole gearbox, one page per printed part.

All drawings are cut from the 3D model, so they cannot disagree with it.
"""
from __future__ import annotations

import math

import numpy as np
from build123d import Box, Plane, Pos, Rot
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath

from . import bom, render
from .meshio import tessellate
from .model import exploded_offset, printed

A4 = (11.69, 8.27)
GREY = "#555b66"


def _placed(model, explode=False, cut=False):
    items = []
    for p in model.parts:
        for loc in (p.places if p.shape is not None else []):
            s = loc * p.shape
            if explode:
                s = Pos(0, 0, exploded_offset(model, p)) * s
            if cut:
                s = s - Pos(100, -100, 0) * Box(200, 200, 400)
                if s is None or not s.solids():
                    continue
            items.append((s, p.color))
    return items


def pictures(model):
    return {"assembled": render.crop(render.scene(_placed(model))),
            "exploded": render.crop(render.scene(_placed(model, explode=True), size=(900, 1500), elevation=20)),
            "section": render.crop(render.scene(_placed(model, cut=True)))}


def _title(fig, text, sub=""):
    fig.text(0.04, 0.945, text, fontsize=17, weight="bold", va="center")
    fig.text(0.96, 0.945, sub, fontsize=9, ha="right", va="center", color=GREY)


def _image(fig, box, img, caption=""):
    ax = fig.add_axes(box)
    ax.imshow(np.clip(img, 0, 1))
    ax.axis("off")
    ax.set_title(caption, fontsize=10, color=GREY)


def _bom_page(model):
    fig = Figure(figsize=A4)
    _title(fig, f"Hộp số hành tinh {model.design.motor.label}: danh sách chi tiết", "Đơn vị: mm")
    y = 0.885
    for k, v in bom.summary(model).items():
        fig.text(0.04, y, k, fontsize=9.5, color=GREY)
        fig.text(0.40, y, v, fontsize=9.5, weight="bold")
        y -= 0.026
    y -= 0.018
    cols = (0.04, 0.40, 0.46, 0.56, 0.68)
    for x, t in zip(cols, ("Tên", "SL", "Loại", "Nặng (g/cái)", "Ghi chú")):
        fig.text(x, y, t, fontsize=9.5, weight="bold")
    for r in bom.rows(model):
        y -= 0.029
        for x, t in zip(cols, (r["name"], r["qty"], r["source"], r["grams"], r["note"])):
            fig.text(x, y, str(t), fontsize=9.5, color="black" if r["source"] == "In 3D" else GREY)
    return fig


def _section(ax, part):
    """Cut through the axis (plane XZ), hatched, with overall dimensions."""
    shape = part.shape
    centre = shape.bounding_box().center()
    off_axis = max(abs(centre.X), abs(centre.Y)) > 0.5
    if off_axis:                                                   # turn it into the cutting plane
        shape = Rot(0, 0, -math.degrees(math.atan2(centre.Y, centre.X))) * shape
    box = shape.bounding_box()
    cut = shape.intersect(Plane.XZ)
    for face in cut.faces():
        verts, codes = [], []
        for wire in [face.outer_wire(), *face.inner_wires()]:
            pts = []
            for e in wire.order_edges():
                n = 2 if e.geom_type.name == "LINE" else 24
                pts += [(q.X, q.Z) for q in (e.position_at(t) for t in np.linspace(0, 1, n))]
            verts += pts + [pts[0]]
            codes += [MplPath.MOVETO] + [MplPath.LINETO] * (len(pts) - 1) + [MplPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=part.color + "55", edgecolor="#20242c", lw=0.9, hatch="////"))
    verts, _ = tessellate(shape)
    r = float(np.hypot(verts[:, 0], verts[:, 1]).max())            # parts on the axis are round: true outer diameter
    x0, x1 = (box.min.X, box.max.X) if off_axis else (-r, r)
    z0, z1 = box.min.Z, box.max.Z
    m = max(x1 - x0, z1 - z0) * 0.09
    arrow = dict(arrowstyle="<->", color="#b00020", lw=0.8)
    ax.annotate("", (x0, z0 - m), (x1, z0 - m), arrowprops=arrow)
    ax.text((x0 + x1) / 2, z0 - 1.25 * m, f"{x1 - x0:.2f}" if off_axis else f"Ø{x1 - x0:.2f}", color="#b00020", ha="center", va="top", fontsize=9)
    ax.annotate("", (x0 - m, z0), (x0 - m, z1), arrowprops=arrow)
    ax.text(x0 - 1.25 * m, (z0 + z1) / 2, f"{z1 - z0:.2f}", color="#b00020", ha="right", va="center", rotation=90, fontsize=9)
    ax.set_xlim(x0 - 3 * m, x1 + m)
    ax.set_ylim(z0 - 3 * m, z1 + m)
    ax.set_aspect("equal")
    ax.axis("off")


def _part_page(model, part):
    fig = Figure(figsize=A4)
    _title(fig, part.name, f"{part.id}  |  SL {part.qty}  |  In 3D" + ("  |  đặt úp khi in" if part.flip else ""))
    _image(fig, [0.04, 0.42, 0.52, 0.48], render.crop(render.scene([(part.shape, part.color)], size=(900, 700))))
    ax = fig.add_axes([0.04, 0.04, 0.56, 0.36])
    ax.set_title("Mặt cắt qua trục", fontsize=10, color=GREY)
    _section(ax, part)
    y = 0.86
    fig.text(0.64, y, "Kích thước chính (mm, đã gồm bù)", fontsize=10.5, weight="bold")
    for k, v in part.dims.items():
        y -= 0.04
        fig.text(0.64, y, k, fontsize=10, color=GREY)
        fig.text(0.95, y, f"{v:g}" if isinstance(v, int) else f"{round(v, 3):g}", fontsize=10, ha="right", weight="bold")
    return fig


def write_pdf(model, path, images=None):
    images = images or pictures(model)
    with PdfPages(path) as pdf:
        pdf.savefig(_bom_page(model))
        fig = Figure(figsize=A4)
        _title(fig, "Hình tổng thể")
        _image(fig, [0.02, 0.47, 0.48, 0.41], images["assembled"], "Đã lắp")
        _image(fig, [0.02, 0.02, 0.48, 0.41], images["section"], "Cắt để thấy bên trong")
        _image(fig, [0.52, 0.03, 0.46, 0.85], images["exploded"], "Hình bung, lắp từ dưới lên")
        pdf.savefig(fig)
        for p in printed(model):
            pdf.savefig(_part_page(model, p))
