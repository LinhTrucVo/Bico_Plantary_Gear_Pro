"""Acceptance checks.  A build with a failed check is not released (docs/SPEC.md lists what they stand for)."""
from __future__ import annotations

from dataclasses import dataclass

from . import gears
from .meshio import mesh_volume, open_edges, tessellate
from .model import build_model, coupon_part, printed


@dataclass
class Check:
    name: str
    ok: bool
    detail: str


def check_design(d):
    """Walls, clearances, standard screw lengths.  (Design refuses bad values, so this is the written record.)"""
    return [Check(name, value >= low - 1e-9, f"{value:.2f} mm (tối thiểu {low:g})") for name, value, low, _ in d.limits()]


def check_motion(d):
    hits = gears.collisions(d)
    return [Check("Răng không va chạm khi quay (12 vị trí)", hits == 0, "không chạm" if hits == 0 else f"{hits} điểm đâm nhau")]


def check_solids(parts):
    """Every printed part: one valid solid and a watertight mesh of the same volume."""
    out = []
    for p in parts:
        verts, tris = tessellate(p.shape)
        gaps, vol, mesh = open_edges(tris), p.shape.volume, mesh_volume(verts, tris)
        ok = bool(p.shape.is_valid) and gaps == 0 and abs(mesh - vol) < 0.01 * vol
        out.append(Check(f"Khối in được: {p.name}", ok, f"{vol / 1000:.1f} cm³, {gaps} cạnh hở"))
    return out


def interference(model):
    """[(part a, part b, overlap mm³)] for every pair of placed parts, exact 3D booleans."""
    placed = []
    for p in model.parts:
        for i, loc in enumerate(p.places if p.shape is not None else []):
            s = loc * p.shape
            placed.append((f"{p.id}_{i + 1}", s, s.bounding_box()))
    found = []
    for i, (na, a, ba) in enumerate(placed):
        for nb, b, bb in placed[i + 1:]:
            if any(getattr(ba.min, k) > getattr(bb.max, k) - 1e-6 or getattr(bb.min, k) > getattr(ba.max, k) - 1e-6 for k in "XYZ"):
                continue
            common = a.intersect(b)
            vol = sum(s.volume for s in common.solids()) if common is not None else 0.0
            if vol > 1e-3:
                found.append((na, nb, vol))
    return found


def check_interference(cfg, angles=(0.0, 1.9)):
    out = []
    for deg in angles:
        bad = interference(build_model(cfg, deg))
        out.append(Check(f"Không chi tiết nào chồng nhau (carrier quay {deg:g}°)", not bad,
                         "0 mm³" if not bad else "; ".join(f"{a} / {b}: {v:.2f} mm³" for a, b, v in bad)))
    return out


def run_all(model, full=True):
    """full=False skips the slow 3D booleans (used in the browser)."""
    d, parts = model.design, printed(model)
    out = check_design(d) + check_motion(d)
    if not full:
        return out + check_solids(parts)
    return out + check_solids(parts + [coupon_part()]) + check_interference(d.cfg)
