"""Exact time-harmonic fields of a thin rectangular loop in free space.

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


def fields(points, f: float, current: float = 1.0, a: float = 1.0, zc: float = 1.0,
           n_per_side: int = 200):
    """Complex E (V/m) and H (A/m) at ``points`` (N x 3) for a loop current ``current``."""
    pts = np.atleast_2d(np.asarray(points, float))
    k = 2 * np.pi * f / C0
    mids, dirs, lens = square_loop_xz(a, zc, n_per_side)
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
