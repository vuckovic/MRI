import numpy as np

from mri_fields import params as P
from mri_fields.extrapolate import extrapolate, numerical_distance
from mri_fields.loop_freespace import ETA0, fields, fields_circle, magnetic_dipole_far_H


def test_parameters_file_parses():
    p = P.for_case(2)
    assert p["f0"] == 23.6e6
    assert p["room_x"] == 6 and p["room_y"] == 3.6 and p["room_z"] == 2.4
    # MRI-2: whole room on level -1, ceiling slab flush with the ground, loop 1 m above floor
    assert np.isclose(p["z_fin"], -2.65) and np.isclose(p["z_loop"], -1.65)
    assert P.for_case(1)["z_loop"] == 1.0
    assert p["d_loop"] == 0.7 and P.for_case(3)["rebar_on"] == 1.0


def test_small_loop_matches_magnetic_dipole_far_field():
    f, a = 23.6e6, 0.05
    r = np.array([60.0, 100.0])
    pts = np.column_stack([r, 0 * r, 0 * r])  # equatorial plane of a y-directed dipole
    E, H = fields(pts, f, 1.0, a, 0.0, n_per_side=50)
    ref = magnetic_dipole_far_H(r, f, a * a)
    assert np.allclose(np.linalg.norm(H, axis=1), ref, rtol=0.02)
    assert np.allclose(np.linalg.norm(E, axis=1) / np.linalg.norm(H, axis=1), ETA0, rtol=0.02)


def test_static_limit_on_axis():
    # on the axis of a square loop at k*r << 1: H = 4 a^2 I / (pi (4 z^2 + a^2) sqrt(4 z^2 + 2 a^2))
    a, z = 1.0, 0.7
    _, H = fields([[0, z, 0]], 1e3, 1.0, a, 0.0)
    ref = 4 * a**2 / (np.pi * (4 * z**2 + a**2) * np.sqrt(4 * z**2 + 2 * a**2))
    assert abs(np.linalg.norm(H) - ref) / ref < 1e-3


def test_extrapolation_recovers_free_space_field_at_100m():
    f = 23.6e6
    r = np.arange(3.0, 40.01, 0.25)
    pts = np.column_stack([r, 0 * r, np.full_like(r, 1.0)])
    _, H = fields(pts, f, 1.0, 1.0, 1.0, n_per_side=80)
    fits, r_out, est = extrapolate(r, np.linalg.norm(H, axis=1), (20, 40))
    _, H100 = fields([[100.0, 0, 1.0]], f, 1.0, 1.0, 1.0, n_per_side=80)
    exact = np.linalg.norm(H100)
    assert abs(est["power"][-1] / exact - 1) < 0.05
    assert est["bound_1_over_r"][-1] >= 0.95 * exact


def test_numerical_distance_values():
    pv, ph = numerical_distance(np.array([40.0]), 23.6e6, 10, 0.01)
    assert 0.3 < pv[0] < 2 and ph[0] > 50


def test_circular_loop_static_on_axis():
    # on the axis of a circular loop at k*r << 1: H = I r^2 / (2 (r^2 + x^2)^1.5)
    r, x = 0.35, 0.6
    _, H = fields_circle([[x, 0, 0]], 1e3, 1.0, 2 * r, 0.0, n_loop=720, n_sub=2)
    ref = r**2 / (2 * (r**2 + x**2) ** 1.5)
    assert abs(np.linalg.norm(H) - ref) / ref < 1e-3
    # the 72-segment polygon used by COMSOL differs from the true circle by < 0.1 dB
    _, H72 = fields_circle([[x, 0, 0]], 1e3, 1.0, 2 * r, 0.0)
    assert abs(20 * np.log10(np.linalg.norm(H72) / ref)) < 0.1


def test_small_circular_loop_matches_magnetic_dipole_far_field():
    f, d = 23.6e6, 0.05
    r = np.array([60.0, 100.0])
    pts = np.column_stack([0 * r, r, 0 * r])  # loop plane = equatorial plane of the x dipole
    E, H = fields_circle(pts, f, 1.0, d, 0.0, n_loop=72, n_sub=2)
    ref = magnetic_dipole_far_H(r, f, np.pi * d**2 / 4)
    assert np.allclose(np.linalg.norm(H, axis=1), ref, rtol=0.02)
    assert np.allclose(np.linalg.norm(E, axis=1) / np.linalg.norm(H, axis=1), ETA0, rtol=0.02)
