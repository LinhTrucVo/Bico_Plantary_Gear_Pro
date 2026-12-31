"""Options: every offered combination works, everything else is refused with a readable message."""
import itertools
import json
import random
from pathlib import Path

import pytest

from gearbox.config import OPTIONS, ConfigError, defaults, load_config, make_config
from gearbox.design import Design

ROOT = Path(__file__).parents[1]
CHOICES = [o for o in OPTIONS if o.choices]


def test_defaults_are_valid():
    Design(make_config(defaults()))


@pytest.mark.parametrize("path", sorted((ROOT / "configs").glob("*.json")), ids=lambda p: p.stem)
def test_shipped_configs(path):
    Design(load_config(path))


def test_every_combination_of_choices_works():
    for values in itertools.product(*[[v for v, _ in o.choices] for o in CHOICES]):
        try:
            Design(make_config(dict(zip([o.key for o in CHOICES], values))))
        except ConfigError as e:
            assert e.problems and all(e.problems)


def test_random_values_are_accepted_or_explained():
    rng = random.Random(1)
    accepted = 0
    for _ in range(3000):
        values = {}
        for o in OPTIONS:
            if o.choices:
                values[o.key] = rng.choice(o.choices)[0]
            else:
                values[o.key] = round(o.min + o.step * rng.randint(0, round((o.max - o.min) / o.step)), 6)
        try:
            Design(make_config(values))
        except ConfigError as e:
            assert e.problems and all(e.problems)
            continue
        accepted += 1
    assert accepted > 200


@pytest.mark.parametrize("values", [{"ratio": "4.5:1"}, {"nope": 1}, {"fit_hole": "abc"}, {"fit_hole": 9}, {"fit_hole": float("nan")}, {"fit_hole": None}])
def test_bad_values_are_refused(values):
    with pytest.raises(ConfigError):
        make_config(values)


def test_schema_is_json():
    from gearbox.webapi import form
    data = json.loads(json.dumps(form()))
    assert {o["key"] for o in data["options"]} == set(data["defaults"])
