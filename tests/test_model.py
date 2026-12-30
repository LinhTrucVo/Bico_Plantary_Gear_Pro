"""Real solids: printable, not intersecting, exported correctly."""
import zipfile

import pytest
from build123d import Mesher, Rot, import_step

from gearbox import bom, checks, export
from gearbox.config import make_config
from gearbox.design import MIN_WALL
from gearbox.model import BUY, PRINT, build_model, printed
from gearbox.parts.common import tube

CONFIGS = {
    "default": {},
    "oilite": {"output_support": "bushing", "planet_support": "bushing"},
    "loose": {"fit_hole": 0.3, "contour_comp": -0.2, "ring_key_angle": 0},
}

VARIANTS = ("default", "oilite")


@pytest.fixture(scope="module")
def models():
    return {name: build_model(make_config(CONFIGS[name])) for name in VARIANTS}


def part(model, pid):
    return next(p for p in model.parts if p.id == pid)


@pytest.mark.parametrize("name", CONFIGS)
def test_all_checks_pass(name):
    failed = [c for c in checks.run_all(build_model(make_config(CONFIGS[name]))) if not c.ok]
    assert not failed, failed


@pytest.mark.parametrize("name", CONFIGS)
def test_wall_around_the_output_seat_is_whole(name):
    """Measured on the solid: the cap washer keeps MIN_WALL around the seat, also at the key groove."""
    model = build_model(make_config(CONFIGS[name]))
    d = model.design
    groove = d.stack_key + d.stack_key_fit if d.bushing_output else 0.0
    wall = tube(d.seat_d + 2 * (groove + MIN_WALL), d.seat_d + 2 * groove, d.out_h, d.cavity_h)
    missing = wall - part(model, "cap_washer").shape
    assert missing is None or sum(s.volume for s in missing.solids()) < 1e-3


def test_interference_check_detects_a_wrong_part():
    broken = build_model()
    planet = part(broken, "planet")
    planet.places = [loc * Rot(0, 0, 9) for loc in planet.places]
    assert checks.interference(broken)


@pytest.mark.parametrize("variant", VARIANTS)
def test_every_part_is_in_the_bom_once(models, variant):
    model = models[variant]
    rows = bom.rows(model)
    assert len(rows) == len(model.parts) == len({r["id"] for r in rows})
    assert {r["source"] for r in rows} == {"In 3D", "Mua sẵn"}
    assert all(p.source in (PRINT, BUY) and p.qty > 0 for p in model.parts)


def test_exported_files(models, tmp_path):
    model = models["default"]
    export.write_files(model, tmp_path)
    ids = {p.id for p in printed(model)} | {"coupon_fit"}
    assert {f.stem for f in (tmp_path / "stl").iterdir()} == ids
    assert {f.stem for f in (tmp_path / "3mf").iterdir()} == ids | {"print_all"}
    assert {f.stem for f in (tmp_path / "step").iterdir()} == ids | {"gearbox_assembly"}
    # read back with independent readers
    sun = import_step(str(tmp_path / "step/sun.step"))
    assert sun.volume == pytest.approx(part(model, "sun").shape.volume, rel=1e-3)
    reader = Mesher()                                                       # lib3mf, the reference 3MF library
    reader.read(str(tmp_path / "3mf/print_all.3mf"))
    meshes = reader.model.GetMeshObjects()
    count = 0
    while meshes.MoveNext():
        count += 1
        assert meshes.GetCurrentMeshObject().IsManifoldAndOriented()
    assert count == len(printed(model))
    assert reader.model.GetBuildItems().Count() == sum(p.qty for p in printed(model))


def test_parts_rest_on_the_print_bed(models):
    for p in printed(models["default"]):
        assert p.printable().bounding_box().min.Z == pytest.approx(0, abs=1e-6)


def test_browser_download(tmp_path):
    from gearbox import webapi
    path = tmp_path / "x.zip"
    path.write_bytes(webapi.download('{"planet_support": "bushing"}', '["stl", "bom"]'))
    names = zipfile.ZipFile(path).namelist()
    assert "stl/ring.stl" in names and "bom/BOM.csv" in names and not any(n.startswith("step") for n in names)
