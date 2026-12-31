"""3D preview in the OCP CAD Viewer panel.  See README.md, section "Preview".

Run cell 1 once, then cell 2 after each change (Python stays running, so libraries are imported only once).
Running the whole file (Ctrl+F5) also works, it is just slower.
"""
# %% 1. setup: run once
import hashlib
import sys
from pathlib import Path

import build123d
from IPython import get_ipython
from ocp_vscode import show

from gearbox import gears, involute
from gearbox.config import load_config
from gearbox.model import build_model, exploded_offset
from gearbox.parts import common
from gearbox.parts import gears as gear_parts

if ip := get_ipython():                     # in a cell: reload edited files in src/ automatically
    ip.run_line_magic("load_ext", "autoreload")
    ip.run_line_magic("autoreload", "2")

if hasattr(sys.stdout, "reconfigure"):      # Windows consoles are not UTF-8 by default; Jupyter has no reconfigure
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CACHE = Path(__file__).parent / "_cache"


# Why cached_ring exists: the ring gear is by far the slowest part to build (about 2 of the 4 seconds of
# build_model), and it rarely changes while working on other parts.  So the finished solid is saved to _cache/
# and read back (0.05 s) as long as nothing that shapes it has changed.  The file name is a hash of
#   - the Design values that ring() uses,
#   - the source files that draw the ring, and the build123d version.
# If ring() starts using another Design value, ADD IT to `values`, or an outdated ring will be shown.
# Only the preview does this: build, check, tests and the web app always build the ring from scratch.
def cached_ring(make_ring):
    """Wrap parts.gears.ring with the disk cache."""
    def ring(d):
        values = (d.m, d.zr, d.tooth_thin, d.tooth_tip_cut, d.ring_od, d.ring_h,
                  d.key_r, d.key_angle, d.key_hole_d, d.helical, d.helix_deg, d.w, build123d.__version__)
        code = b"".join(Path(m.__file__).read_bytes() for m in (gears, involute, gear_parts, common))
        path = CACHE / f"ring-{hashlib.sha256(repr(values).encode() + code).hexdigest()[:16]}.brep"
        if path.exists():
            return build123d.import_brep(path)
        shape = make_ring(d)
        CACHE.mkdir(exist_ok=True)
        build123d.export_brep(shape, path)
        return shape

    ring.is_cached = True
    return ring


# %% 2. preview: run after each change (save the file first)
CONFIG = Path(__file__).parent / "configs" / "nema17_45.json"
# CONFIG = Path(__file__).parent / "configs" / "bldc_2808_m08_helical.json"
EXPLODE = True      # True: pull the parts apart along the axis, in assembly order.  False: assembled
# EXPLODE = False

if not hasattr(gear_parts.ring, "is_cached"):       # again after every reload: reloading restores the plain ring()
    gear_parts.ring = cached_ring(gear_parts.ring)

model = build_model(load_config(CONFIG))
shapes, names, colors = [], [], []
for part in model.parts:
    if part.shape is None:
        continue
    for i, loc in enumerate(part.places, 1):
        shape = loc * part.shape
        if EXPLODE:
            shape = build123d.Pos(0, 0, exploded_offset(model, part)) * shape
        shapes.append(shape)
        names.append(f"{part.id}_{i}")
        colors.append(part.color)

show(*shapes, names=names, colors=colors)

# %%
