"""The gears mesh and turn, and the check that says so is able to fail."""
import numpy as np
import pytest

from gearbox import gears
from gearbox.config import make_config
from gearbox.design import Design


def design(**kw):
    return Design(make_config(kw))


@pytest.mark.parametrize("fit", (0.15, 0.2, 0.3))
def test_no_collision_while_turning(fit):
    assert gears.collisions(design(fit_hole=fit)) == 0


def test_check_detects_wrong_phase():
    assert gears.collisions(design(), planet_error_deg=3) > 0


def test_ratio():
    d = design()
    assert d.ratio == pytest.approx(4.5)
    assert gears.pose(d, 10)[0] == pytest.approx(45)


@pytest.mark.parametrize("wire", (gears.sun_wire, gears.planet_wire, gears.ring_wire))
def test_outline_is_closed(wire):
    p = gears.polygon(wire(design()))
    assert np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1).max() < 1.0
