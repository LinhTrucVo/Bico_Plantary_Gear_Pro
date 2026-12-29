"""Fit test piece: print this first, then choose `fit_hole`."""
from __future__ import annotations

from build123d import Box, Pos

from .common import BOTTOM, cyl, single

HOLES = (3, 5, 6, 8)                    # pin / motor shaft / pin / planet bearing
FITS = (0.0, 0.1, 0.15, 0.2, 0.3)       # row 1..5, marked by 1..5 notches on the left edge
PITCH_X, PITCH_Y = 13.0, 12.0


def coupon():
    w, h = PITCH_X * len(HOLES) + 4, PITCH_Y * len(FITS) + 2
    body = Box(w, h, 5, align=BOTTOM)
    for r, fit in enumerate(FITS):
        y = h / 2 - PITCH_Y * (r + 0.5) - 1
        for c, dia in enumerate(HOLES):
            body -= cyl(dia + fit, 5, 0, -w / 2 + PITCH_X * (c + 0.5) + 3, y)
        for k in range(r + 1):
            body -= Pos(-w / 2, y + (k - r / 2) * 2.0, 0) * Box(3, 1, 5, align=BOTTOM)
    return single(body)
