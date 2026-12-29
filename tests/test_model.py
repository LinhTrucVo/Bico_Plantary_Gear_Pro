"""Real solids: printable, not intersecting, and bought parts fit.  Measured on the geometry, not on the numbers in design.py."""
import zipfile

import pytest
from build123d import GeomType, Mesher, Rot, import_step

from gearbox import bom, checks, export
from gearbox.config import make_config
from gearbox.model import BUY, PRINT, build_model, printed

CONFIGS = {
    "default": {},
    "oilite": {"output_support": "bushing", "planet_support": "bushing", "motor_shaft": "round"},
    "thin": {"ratio": "4:1", "gear_width": 8, "output_support": "6808", "plate_floor": 5, "motor_shaft_length": 22},
    "big": {"ratio": "6:1", "gear_width": 12, "ring_key_angle": 45, "plate_floor": 10, "output_groove": 0},
    "odd_planet": {"ratio": "4.8:1", "motor_shaft": "round", "motor_shaft_length": 14, "fit_hole": 0, "shaft_fit": 0},
    "loose": {"ratio": "5:1", "output_support": "6808", "planet_support": "bushing", "fit_hole": 0.5, "backlash": 0.5,
              "housing_wall": 8, "ring_wall": 6, "carrier_disc": 10},
    "stacked": {"stacked": "yes"},
}


@pytest.fixture(scope="module")
def model():
    return build_model()


def part(model, pid):
    return next(p for p in model.parts if p.id == pid)


def bores(shape):
    return {round(2 * f.radius, 3) for f in shape.faces().filter_by(GeomType.CYLINDER)}


@pytest.mark.parametrize("name", CONFIGS)
def test_all_checks_pass(name):
    failed = [c for c in checks.run_all(build_model(make_config(CONFIGS[name]))) if not c.ok]
    assert not failed, failed


def test_interference_check_detects_a_wrong_part(model):
    broken = build_model()
    planet = part(broken, "planet")
    planet.places = [loc * Rot(0, 0, 9) for loc in planet.places]
    assert checks.interference(broken)


def test_bought_parts_have_catalogue_size(model):
    size = part(model, "output_support").shape.bounding_box().size
    assert (size.X, size.Z) == (pytest.approx(62), pytest.approx(12))       # SKF 61908
    size = part(model, "bearing_693").shape.bounding_box().size
    assert (size.X, size.Z) == (pytest.approx(8), pytest.approx(4))


def test_seats_are_bought_size_plus_fit(model):
    assert 62.15 in bores(part(model, "cap").shape)
    assert 8.15 in bores(part(model, "planet").shape)
    assert 3.15 in bores(part(model, "carrier").shape)
    assert 5.15 in bores(part(model, "sun").shape)
    assert 39.9 in bores(part(model, "carrier").shape)


def test_planets_do_not_rub_on_the_plate(model):
    d = model.design
    assert d.gear_z0 - part(model, "plate").places[0].position.Z - d.boss_z >= 0.3


def test_every_bought_part_is_in_the_bom_once(model):
    rows = bom.rows(model)
    assert len(rows) == len(model.parts) == len({r["id"] for r in rows})
    assert {r["source"] for r in rows} == {"In 3D", "Mua sẵn"}
    assert all(p.source in (PRINT, BUY) and p.qty > 0 for p in model.parts)


def test_exported_files(model, tmp_path):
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


def test_parts_rest_on_the_print_bed(model):
    for p in printed(model):
        box = p.printable().bounding_box()
        assert box.min.Z == pytest.approx(0, abs=1e-6)


def test_browser_download(tmp_path):
    from gearbox import webapi
    path = tmp_path / "x.zip"
    path.write_bytes(webapi.download('{"ratio": "4:1"}', '["stl", "bom"]'))
    names = zipfile.ZipFile(path).namelist()
    assert "stl/ring.stl" in names and "bom/BOM.csv" in names and not any(n.startswith("step") for n in names)
