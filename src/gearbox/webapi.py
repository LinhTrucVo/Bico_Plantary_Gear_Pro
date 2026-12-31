"""What the browser calls (web/worker.js).  Plain JSON in, plain JSON or bytes out."""
from __future__ import annotations

import base64
import io
import json
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from . import bom, checks, export
from .config import ConfigError, defaults, make_config, preset_values, schema
from .meshio import tessellate
from .model import build_model, exploded_offset


def form():
    return {"options": schema(), "defaults": defaults(), "presets": preset_values()}


def _b64(array, dtype):
    return base64.b64encode(np.ascontiguousarray(array, dtype=dtype).tobytes()).decode()


def _matrix(loc):
    t = loc.wrapped.Transformation()
    return [t.Value(r, c) for r in (1, 2, 3) for c in (1, 2, 3, 4)]


def preview(config_json):
    """Meshes, checks and BOM of one configuration; {"problems": [...]} when it is impossible."""
    try:
        model = build_model(make_config(json.loads(config_json)))
    except ConfigError as e:
        return {"problems": e.problems}
    parts = []
    for p in model.parts:
        if p.shape is None:
            continue
        verts, tris = tessellate(p.shape, 0.05, 0.25)
        parts.append({"id": p.id, "name": p.name, "source": p.source, "color": p.color,
                      "explode": exploded_offset(model, p, 9.0), "places": [_matrix(loc) for loc in p.places],
                      "v": _b64(verts, "<f4"), "t": _b64(tris, "<u4")})
    results = checks.run_all(model, full=False)
    return {"parts": parts, "checks": [vars(c) for c in results], "bom": bom.rows(model), "summary": bom.summary(model)}


def download(config_json, kinds_json):
    """Zip with the requested kinds of files ("step", "stl", "3mf", "bom")."""
    model = build_model(make_config(json.loads(config_json)))
    if not all(c.ok for c in checks.run_all(model, full=False)):
        raise ValueError("Cấu hình này chưa đạt kiểm tra.")
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as tmp:
        files = export.write_files(model, tmp, json.loads(kinds_json))
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.relative_to(Path(tmp)).as_posix())
    return buf.getvalue()
