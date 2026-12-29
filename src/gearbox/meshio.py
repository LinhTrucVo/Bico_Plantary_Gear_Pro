"""Triangle meshes: tessellation, watertightness test, binary STL and 3MF writers.

Written with numpy and the standard library only, so the browser version produces the same files as the desktop.
"""
from __future__ import annotations

import io
import zipfile
from xml.sax.saxutils import quoteattr

import numpy as np

TOLERANCE, ANGLE = 0.03, 0.2             # mm / rad: finer than a 0.4 mm nozzle can show


def tessellate(shape, tolerance=TOLERANCE, angle=ANGLE):
    """Shape -> (vertices N x 3 float, triangles M x 3 int) with shared vertices merged."""
    verts, tris = shape.tessellate(tolerance, angle)
    v = np.array([(p.X, p.Y, p.Z) for p in verts], dtype=float)
    t = np.array(tris, dtype=np.int64)
    # faces are meshed one by one: merge the duplicated vertices along their common edges
    _, first, index = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True)
    t = index.reshape(-1)[t]
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
    return v[first], t[keep]


def open_edges(tris):
    """Number of edges not shared by exactly two opposite triangles.  0 = watertight, slicers accept it."""
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    n = int(tris.max()) + 1
    forward, count = np.unique(e[:, 0] * n + e[:, 1], return_counts=True)
    backward = np.unique(e[:, 1] * n + e[:, 0])
    return int((count > 1).sum() + np.setxor1d(forward, backward).size)


def mesh_volume(verts, tris):
    a, b, c = (verts[tris[:, k]] for k in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


def stl_bytes(verts, tris):
    a, b, c = (verts[tris[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    data = np.zeros(len(tris), dtype=[("f", "<f4", (4, 3)), ("a", "<u2")])
    data["f"] = np.stack([n, a, b, c], axis=1)
    return b"gearbox (mm)".ljust(80, b" ") + np.uint32(len(tris)).tobytes() + data.tobytes()


_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>"""
_RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>"""


def threemf_bytes(objects):
    """objects: [(name, verts, tris, [(x, y), ...positions])] -> 3MF package."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
           'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>']
    items = []
    for i, (name, verts, tris, places) in enumerate(objects, 1):
        out.append(f'<object id="{i}" type="model" name={quoteattr(name)}><mesh><vertices>')
        out += [f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in verts]
        out.append("</vertices><triangles>")
        out += [f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris]
        out.append("</triangles></mesh></object>")
        items += [f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.3f} {y:.3f} 0"/>' for x, y in places]
    out += ["</resources><build>", *items, "</build></model>"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _TYPES)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("3D/3dmodel.model", "".join(out))
    return buf.getvalue()


def shelf_layout(sizes, width=230.0, gap=6.0):
    """Row packing of (w, h) rectangles, biggest first.  Returns the centre of each rectangle."""
    centres, x, y, row = [None] * len(sizes), 0.0, 0.0, 0.0
    for i in sorted(range(len(sizes)), key=lambda k: -sizes[k][1]):
        w, h = sizes[i]
        if x > 0 and x + w > width:
            x, y, row = 0.0, y + row + gap, 0.0
        centres[i] = (x + w / 2, y + h / 2)
        x, row = x + w + gap, max(row, h)
    return centres
