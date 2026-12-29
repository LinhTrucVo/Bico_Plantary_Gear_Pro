"""Options: every offered combination works, everything else is refused with a readable message."""
import itertools
import json
import random
from pathlib import Path

import pytest

from gearbox.config import OPTIONS, ConfigError, defaults, load_config, make_config
from gearbox.design import M3_LENGTHS, NEMA17, PIN_LENGTHS, Design

ROOT = Path(__file__).parents[1]
CHOICES = [o for o in OPTIONS if o.choices]


def test_defaults_are_valid():
    Design(make_config(defaults()))


@pytest.mark.parametrize("path", sorted((ROOT / "configs").glob("*.json")), ids=lambda p: p.stem)
def test_shipped_configs(path):
    Design(load_config(path))


def test_every_combination_of_choices_works():
    """A beginner who only touches the drop-downs and the shaft length must never hit an error."""
    for values in itertools.product(*[[v for v, _ in o.choices] for o in CHOICES]):
        for length in (14, 20, 25):
            d = Design(make_config({**dict(zip([o.key for o in CHOICES], values)), "motor_shaft_length": length}))
            assert d.cap_screw_l in M3_LENGTHS and d.motor_screw_l in M3_LENGTHS and d.pin_l in PIN_LENGTHS


def test_random_values_are_accepted_or_explained():
    rng = random.Random(1)
    accepted = 0
    for _ in range(3000):
        values = {}
        for o in OPTIONS:
            if o.choices:
                values[o.key] = rng.choice(o.choices)[0]
            else:
                values[o.key] = o.min + o.step * rng.randint(0, round((o.max - o.min) / o.step))
        try:
            d = Design(make_config(values))
        except ConfigError as e:
            assert e.problems and all(e.problems)
            continue
        accepted += 1
        # screws neither bottom out in the motor nor stick out of the plate
        assert 3.0 <= d.motor_screw_l - d.motor_seat_z <= NEMA17.hole_depth
        assert d.cap_z1 - d.cap_head_depth - d.cap_screw_l == pytest.approx(0.2)
    assert accepted > 300


@pytest.mark.parametrize("values", [{"ratio": "7:1"}, {"nope": 1}, {"fit_hole": "abc"}, {"fit_hole": 9}, {"fit_hole": float("nan")}, {"fit_hole": None}])
def test_bad_values_are_refused(values):
    with pytest.raises(ConfigError):
        make_config(values)


def test_schema_is_json():
    from gearbox.webapi import form
    data = json.loads(json.dumps(form()))
    assert {o["key"] for o in data["options"]} == set(data["defaults"])
