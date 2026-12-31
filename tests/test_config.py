"""Options: reviewed configs work, everything else is refused with a readable message."""
import json
from pathlib import Path

import pytest

from gearbox.config import REVIEWED_CONFIGS, ConfigError, defaults, load_config, make_config
from gearbox.design import Design

ROOT = Path(__file__).parents[1]


def test_defaults_are_valid():
    Design(make_config(defaults()))


@pytest.mark.parametrize("name", REVIEWED_CONFIGS)
def test_reviewed_configs(name):
    Design(load_config(ROOT / "configs" / name))


def test_impossible_sets_are_refused():
    for values in ({"ratio": "15"}, {"preset": "nope"}):
        try:
            Design(make_config(values))
        except ConfigError as e:
            assert e.problems and all(e.problems)
        else:
            raise AssertionError(values)


@pytest.mark.parametrize("values", [{"ratio": "4.5:1"}, {"nope": 1}, {"fit_hole": "abc"}, {"fit_hole": 9}, {"fit_hole": float("nan")}, {"fit_hole": None}])
def test_bad_values_are_refused(values):
    with pytest.raises(ConfigError):
        make_config(values)


def test_schema_is_json():
    from gearbox.webapi import form
    data = json.loads(json.dumps(form()))
    assert {o["key"] for o in data["options"]} == set(data["defaults"])
