"""Real solids: identical to the original FreeCAD project, printable, not intersecting."""
import json
import zipfile
from pathlib import Path

import pytest
from build123d import Mesher, Rot, import_step
from nanocct.BRepGProp import BRepGProp
from nanocct.GProp import GProp_GProps

from gearbox import bom, checks, export
from gearbox.config import make_config
from gearbox.model import BUY, PRINT, build_model, printed

# volume and bounding box of every body in the FCStd files of github.com/LinhTrucVo/Bico_Plantary_Gear
ORIGINAL = json.loads(Path(__file__).with_name("original.json").read_text(encoding="utf-8"))["parts"]


# Deliberate fixes of clashes that the original has, so these bodies no longer match it:
# the motor has a D shaft (room for the shaft key), the plate washer is notched for the motor screw heads.
CHANGED = {
    "nema17_motor": {"volume": 70446.6009, "box": [-21.15, -21.15, -40.0, 21.15, 21.15, 15.0]},
    "plate_washer": {"volume": 5954.463, "box": [-21.2, -21.2, 0.0, 21.2, 21.2, 5.2]},
}
EXPECTED = ORIGINAL | CHANGED

CONFIGS = {
    "default": {},
    "oilite": {"output_support": "bushing", "planet_support": "bushing"},
    "loose": {"fit_hole": 0.3, "contour_comp": -0.2, "ring_key_angle": 0},
}

# part id -> body of the original, per variant
COMMON = {"motor": "nema17_motor", "plate": "motor_plate", "plate_washer": "plate_washer", "nut": "nut_m3",
          "ring_key": "ring_key", "ring": "ring_56T", "sun": "sun_16T", "shaft_key": "shaft_flat_key",
          "planet": "planet_20T", "carrier": "carrier", "cap_washer": "cap_washer", "cap": "housing_cap"}
ORIGINAL_IDS = {
    "default": COMMON | {"bearing_693": "bearing_693", "planet_tube": "spacer_5x3x2", "pin": "pin_3x15",
                         "pin_sleeve": "pin_sleeve_3x6x4.4", "output_support": "bearing_6908"},
    "oilite": COMMON | {"bushing_planet": "bushing_8x6x10", "pin": "pin_6x15", "sleeve_60": "sleeve_60x44x12",
                        "output_support": "bushing_40x44x12"},
}


@pytest.fixture(scope="module")
def models():
    return {name: build_model(make_config(CONFIGS[name])) for name in ORIGINAL_IDS}


def part(model, pid):
    return next(p for p in model.parts if p.id == pid)


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, props, 1e-7, True)
    return props.Mass()


@pytest.mark.parametrize("variant", ORIGINAL_IDS)
def test_parts_are_identical_to_the_original(models, variant):
    ids = ORIGINAL_IDS[variant]
    shapes = {p.id: p.shape for p in models[variant].parts if p.shape is not None and not p.id.endswith("_screw")}
    assert set(shapes) == set(ids)
    for pid, name in ids.items():
        box = shapes[pid].bounding_box()
        got = [box.min.X, box.min.Y, box.min.Z, box.max.X, box.max.Y, box.max.Z]
        assert volume(shapes[pid]) == pytest.approx(EXPECTED[name]["volume"], abs=0.01), pid
        assert got == pytest.approx(EXPECTED[name]["box"], abs=0.002), pid


@pytest.mark.parametrize("name", CONFIGS)
def test_all_checks_pass(name):
    failed = [c for c in checks.run_all(build_model(make_config(CONFIGS[name]))) if not c.ok]
    assert not failed, failed


def test_interference_check_detects_a_wrong_part():
    broken = build_model()
    planet = part(broken, "planet")
    planet.places = [loc * Rot(0, 0, 9) for loc in planet.places]
    assert checks.interference(broken)


@pytest.mark.parametrize("variant", ORIGINAL_IDS)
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
