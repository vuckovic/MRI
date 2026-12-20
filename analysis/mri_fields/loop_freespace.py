"""Exact time-harmonic fields of a thin polygonal loop (square or circular) in free space.

The loop is split into short current elements; each element contributes the complete
Hertzian-dipole field (static, induction and radiation terms). This is the reference for
the COMSOL validation run (MRI_VALIDATION=1: ground and concrete replaced by air).
Time convention exp(+j w t), as in COMSOL.
"""
from __future__ import annotations

import numpy as np

C0 = 299_792_458.0
MU0 = 4e-7 * np.pi
ETA0 = MU0 * C0


def square_loop_xz(a: float, zc: float, n_per_side: int = 200):
    """Mid-points, direction vectors and lengths of a square loop in the XZ plane (normal +y)."""
    corners = np.array([[-a / 2, 0, zc - a / 2], [a / 2, 0, zc - a / 2],
                        [a / 2, 0, zc + a / 2], [-a / 2, 0, zc + a / 2]])
    mids, dirs, lens = [], [], []
    for i in range(4):
        p0, p1 = corners[i], corners[(i + 1) % 4]
        t = (np.arange(n_per_side) + 0.5) / n_per_side
        mids.append(p0 + np.outer(t, p1 - p0))
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        dirs.append(np.tile(d, (n_per_side, 1)))
        lens.append(np.full(n_per_side, np.linalg.norm(p1 - p0) / n_per_side))
    return np.vstack(mids), np.vstack(dirs), np.concatenate(lens)


def circle_loop_yz(d: float, zc: float, n_loop: int = 72, n_sub: int = 20):
    """Circular loop of diameter ``d`` in the YZ plane (axis along x), centre (0, 0, zc).

    Built from the same ``n_loop`` straight segments as the COMSOL polygon (vertices at angles
    -pi/2 + i 2 pi / n_loop), each split into ``n_sub`` current elements.
    """
    r = d / 2
    th = -np.pi / 2 + 2 * np.pi * np.arange(n_loop + 1) / n_loop
    verts = np.column_stack([np.zeros_like(th), r * np.cos(th), zc + r * np.sin(th)])
    mids, dirs, lens = [], [], []
    for p0, p1 in zip(verts[:-1], verts[1:]):
        t = (np.arange(n_sub) + 0.5) / n_sub
        L = np.linalg.norm(p1 - p0)
        mids.append(p0 + np.outer(t, p1 - p0))
        dirs.append(np.tile((p1 - p0) / L, (n_sub, 1)))
        lens.append(np.full(n_sub, L / n_sub))
    return np.vstack(mids), np.vstack(dirs), np.concatenate(lens)


def fields(points, f: float, current: float = 1.0, a: float = 1.0, zc: float = 1.0,
           n_per_side: int = 200):
    """Square loop (MRI-1): complex E (V/m) and H (A/m) at ``points`` (N x 3)."""
    return fields_of(points, f, current, square_loop_xz(a, zc, n_per_side))


def fields_circle(points, f: float, current: float = 1.0, d: float = 0.7, zc: float = 1.0,
                  n_loop: int = 72, n_sub: int = 20):
    """Circular loop (MRI-2): complex E (V/m) and H (A/m) at ``points`` (N x 3)."""
    return fields_of(points, f, current, circle_loop_yz(d, zc, n_loop, n_sub))


def fields_of(points, f: float, current: float, segments):
    """Complex E (V/m) and H (A/m) at ``points`` (N x 3) of current elements (mids, dirs, lens)."""
    pts = np.atleast_2d(np.asarray(points, float))
    k = 2 * np.pi * f / C0
    mids, dirs, lens = segments
    E = np.zeros(pts.shape, complex)
    H = np.zeros(pts.shape, complex)
    for m, u, dl in zip(mids, dirs, lens):
        Rv = pts - m
        R = np.linalg.norm(Rv, axis=1)[:, None]
        Rh = Rv / R
        g = current * dl * np.exp(-1j * k * R) / (4 * np.pi)
        uxR = np.cross(u, Rh)
        H += g * (1j * k / R + 1 / R**2) * uxR
        uR = Rh @ u
        trans = u - Rh * uR[:, None]
        radial = 3 * Rh * uR[:, None] - u
        E += ETA0 * g * (-1j * k / R * trans + (1 / R**2 + 1 / (1j * k * R**3)) * radial)
    return E, H


def magnetic_dipole_far_H(r: np.ndarray, f: float, moment: float, sin_theta: float = 1.0):
    """Far-field |H| of a magnetic dipole, k^2 m sin(theta) / (4 pi r)."""
    k = 2 * np.pi * f / C0
    return k**2 * moment * sin_theta / (4 * np.pi * np.asarray(r))
