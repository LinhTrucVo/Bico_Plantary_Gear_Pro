"""Shaded isometric pictures with a small numpy z-buffer: no GPU, no display, works on any CI runner."""
from __future__ import annotations

import math

import numpy as np

from .meshio import tessellate


def _rgb(color):
    return np.array([int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def scene(items, size=(1400, 1100), azimuth=-50.0, elevation=28.0, cut=False):
    """items: [(shape, "#rrggbb")].  cut=True removes the front quarter so the inside is visible.  Returns an RGB array."""
    ss = 2                                               # supersampling
    w, h = size[0] * ss, size[1] * ss
    az, el = math.radians(azimuth), math.radians(elevation)
    right = np.array([-math.sin(az), math.cos(az), 0])
    view = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
    up = np.cross(view, right)
    cam = np.stack([right, up, view])
    light = np.array([0.35, 0.55, 0.76])

    meshes = []
    for shape, color in items:
        v, t = tessellate(shape, 0.08, 0.25)
        tri = v[t]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        meshes.append((tri @ cam.T, n @ cam.T, tri, _rgb(color)))
    pts = np.concatenate([m[0].reshape(-1, 3) for m in meshes])
    lo, hi = pts[:, :2].min(0), pts[:, :2].max(0)
    k = min(w / (hi - lo)[0], h / (hi - lo)[1]) * 0.94
    mid = (lo + hi) / 2

    depth = np.full((h, w), -np.inf)
    image = np.ones((h, w, 3))
    ident = np.zeros((h, w), dtype=np.int32)
    for m, (tri, normal, world, rgb) in enumerate(meshes, 1):
        x = (tri[:, :, 0] - mid[0]) * k + w / 2
        y = h / 2 - (tri[:, :, 1] - mid[1]) * k
        z = tri[:, :, 2]
        for i in range(len(tri)):
            if normal[i, 2] <= 0 and not cut:            # back face
                continue
            x0, x1 = max(int(x[i].min()), 0), min(int(x[i].max()) + 1, w - 1)
            y0, y1 = max(int(y[i].min()), 0), min(int(y[i].max()) + 1, h - 1)
            (ax, bx, cx), (ay, by, cy) = x[i], y[i]
            area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(area) < 1e-9 or x1 < x0 or y1 < y0:
                continue
            px, py = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            b = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / area
            c = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / area
            zz = z[i, 0] + b * (z[i, 1] - z[i, 0]) + c * (z[i, 2] - z[i, 0])
            view_ok = (b >= -1e-6) & (c >= -1e-6) & (b + c <= 1 + 1e-6) & (zz > depth[y0:y1 + 1, x0:x1 + 1])
            if view_ok.any():
                shade = 0.42 + 0.58 * max(0.0, float(normal[i] @ light)) if normal[i, 2] > 0 else 0.35
                depth[y0:y1 + 1, x0:x1 + 1][view_ok] = zz[view_ok]
                image[y0:y1 + 1, x0:x1 + 1][view_ok] = rgb * shade
                ident[y0:y1 + 1, x0:x1 + 1][view_ok] = m
    # dark outlines where the part or the depth changes
    edge = np.zeros((h, w), dtype=bool)
    for axis in (0, 1):
        d = np.abs(np.diff(np.where(np.isfinite(depth), depth, -1e6), axis=axis)) > 1.2
        d |= np.diff(ident, axis=axis) != 0
        edge[(slice(0, -1), slice(None)) if axis == 0 else (slice(None), slice(0, -1))] |= d
    image[edge] *= 0.35
    return image.reshape(size[1], ss, size[0], ss, 3).mean(axis=(1, 3))


def crop(image, pad=12):
    ys, xs = np.where((image < 0.985).any(axis=2))
    return image[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]
