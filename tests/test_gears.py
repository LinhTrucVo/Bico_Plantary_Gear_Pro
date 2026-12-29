"""The gears mesh and turn, and the check that says so is able to fail."""
import math

import numpy as np
import pytest

from gearbox import gears
from gearbox.config import RATIOS, make_config
from gearbox.design import Design


def design(**kw):
    return Design(make_config(kw))


@pytest.mark.parametrize("ratio", RATIOS)
@pytest.mark.parametrize("backlash", (0.05, 0.15, 0.5))
def test_no_collision_while_turning(ratio, backlash):
    assert gears.collisions(design(ratio=ratio, backlash=backlash)) == 0


@pytest.mark.parametrize("ratio", RATIOS)
def test_check_detects_wrong_phase(ratio):
    assert gears.collisions(design(ratio=ratio), planet_error_deg=3) > 0


@pytest.mark.parametrize("ratio", RATIOS)
def test_ratio_name_matches_teeth(ratio):
    d = design(ratio=ratio)
    assert d.ratio == pytest.approx(float(ratio.split(":")[0]))
    assert gears.pose(d, 10)[0] == pytest.approx(10 * d.ratio)


@pytest.mark.parametrize("backlash", (0.1, 0.3))
def test_backlash_is_what_the_user_asked_for(backlash):
    """Turn the sun until it touches a fixed planet, both ways: the free play on the pitch circle is the option value."""
    d = design(backlash=backlash)
    sun, planet = gears.polygon(gears.sun_outline(d, n=60)), gears.moved(gears.polygon(gears.planet_outline(d, n=60)), 0, d.a, 0)
    hit = lambda deg: gears.inside(planet, gears.moved(sun, deg)).any() or gears.inside(gears.moved(sun, deg), planet).any()
    limits = []
    for sign in (1, -1):
        lo, hi = 0.0, 5.0
        for _ in range(20):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if hit(sign * mid) else (mid, hi)
        limits.append(lo)
    play = math.radians(sum(limits)) * d.zs * d.m / 2
    assert play == pytest.approx(backlash, abs=0.02)


@pytest.mark.parametrize("ratio", RATIOS)
def test_contact_ratio(ratio):
    """More than one pair of teeth is always engaged (> 1.2), otherwise the motion is jerky."""
    d = design(ratio=ratio)
    c, s = math.cos(gears.PRESSURE_ANGLE), math.sin(gears.PRESSURE_ANGLE)
    path = lambda tip, z: math.sqrt(tip ** 2 - (z * d.m / 2 * c) ** 2)
    pitch = math.pi * d.m * c
    outer = (path(d.sun_tip_r, d.zs) + path(d.planet_tip_r, d.zp) - d.a * s) / pitch
    inner = (path(d.planet_tip_r, d.zp) - path(d.ring_tip_r, d.zr) + d.a * s) / pitch
    assert min(outer, inner) > 1.2


def test_outline_is_closed():
    p = gears.polygon(gears.planet_outline(design()))
    gaps = np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1)
    assert gaps.max() < 1.0
