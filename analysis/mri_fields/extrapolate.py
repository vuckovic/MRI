"""Fit the FEM field-vs-distance data (to 40 m) and extrapolate to 100 m.

Three estimates are reported for every quantity:

* ``power``        log-log least squares  F = A r^-n               (best estimate)
* ``power_exp``    F = A r^-n exp(-alpha r), alpha >= 0            (captures ground-wave loss)
* ``bound_1_over_r`` F(r_fit_end) * r_fit_end / r                  (conservative upper bound:
                   in the far zone no field over a passive ground decays slower than 1/r,
                   apart from interference ripple)

The report also gives the Sommerfeld/Norton numerical distance, which tells whether the
ground wave has reached its 1/r^2 asymptote inside the fit window. If it has not, the
power-law extrapolation is uncertain and the spread between the estimates is the
uncertainty band.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np

from . import COLUMNS

C0 = 299_792_458.0
EPS0 = 8.8541878128e-12


def read_comsol_csv(path: str | Path) -> dict[str, np.ndarray]:
    """Read a COMSOL 'Data' export (``%`` header lines, whitespace or comma separated)."""
    rows = []
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        if not s or s.startswith("%"):
            continue
        rows.append([float(v) for v in s.replace(",", " ").split()])
    arr = np.array(rows)
    if arr.shape[1] != len(COLUMNS):
        raise ValueError(f"{path}: expected {len(COLUMNS)} columns, got {arr.shape[1]}")
    return {c: arr[:, i] for i, c in enumerate(COLUMNS)}


def distance_along_line(d: dict[str, np.ndarray]) -> np.ndarray:
    """Horizontal distance from the loop centre axis (x = y = 0)."""
    return np.hypot(d["x"], d["y"])


@dataclass
class Fit:
    model: str
    A: float
    n: float
    alpha: float
    rms_db: float

    def __call__(self, r):
        r = np.asarray(r, float)
        return self.A * r ** (-self.n) * np.exp(-self.alpha * r)


def fit_power(r, F) -> Fit:
    X = np.column_stack([np.ones_like(r), -np.log(r)])
    coef, *_ = np.linalg.lstsq(X, np.log(F), rcond=None)
    f = Fit("power", float(np.exp(coef[0])), float(coef[1]), 0.0, 0.0)
    f.rms_db = _rms_db(f, r, F)
    return f


def fit_power_exp(r, F) -> Fit:
    X = np.column_stack([np.ones_like(r), -np.log(r), -r])
    coef, *_ = np.linalg.lstsq(X, np.log(F), rcond=None)
    if coef[2] < 0:  # unphysical growth: fall back to alpha = 0
        f = fit_power(r, F)
        return Fit("power_exp", f.A, f.n, 0.0, f.rms_db)
    f = Fit("power_exp", float(np.exp(coef[0])), float(coef[1]), float(coef[2]), 0.0)
    f.rms_db = _rms_db(f, r, F)
    return f


def _rms_db(f: Fit, r, F) -> float:
    return float(np.sqrt(np.mean((20 * np.log10(f(r) / F)) ** 2)))


def numerical_distance(r, f, eps_r, sigma):
    """Norton numerical distance |p| for vertical and horizontal polarisation."""
    lam = C0 / f
    k0 = 2 * np.pi / lam
    epsc = eps_r - 1j * sigma / (2 * np.pi * f * EPS0)
    p_v = k0 * np.asarray(r) / 2 * abs((epsc - 1) / epsc**2)
    p_h = k0 * np.asarray(r) / 2 * abs(epsc - 1)
    return p_v, p_h


def extrapolate(r, F, r_fit=(20.0, 40.0), r_out=None):
    r = np.asarray(r, float)
    F = np.asarray(F, float)
    m = (r >= r_fit[0]) & (r <= r_fit[1]) & (F > 0)
    if m.sum() < 5:
        raise ValueError("need at least 5 points in the fit window")
    rf, Ff = r[m], F[m]
    fits = [fit_power(rf, Ff), fit_power_exp(rf, Ff)]
    r_end = rf.max()
    F_end = float(fits[0](r_end))
    if r_out is None:
        r_out = np.arange(r_end, 100.0 + 1e-9, 1.0)
    out = {f.model: f(r_out) for f in fits}
    out["bound_1_over_r"] = F_end * r_end / r_out
    return fits, np.asarray(r_out), out


def run_file(path, quantity="normE", r_fit=(20.0, 40.0), f=None, eps_g=10.0, sig_g=0.01,
             outdir=None, plot=True):
    d = read_comsol_csv(path)
    r = distance_along_line(d)
    F = d[quantity]
    if np.nanmax(F) <= 0 or np.nanmax(F) < 1e-12 * max(np.nanmax(d["normE"]) / 377.0, np.nanmax(d["normH"])):
        # e.g. |E| on the loop axis in free space: zero by symmetry, only numerical noise
        return {"file": Path(path).name, "quantity": quantity, "skipped": "field is zero by symmetry"}
    fits, r_out, est = extrapolate(r, F, r_fit)
    path = Path(path)
    outdir = Path(outdir or path.parent)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = f"{path.stem}_{quantity}_extrap"
    with open(outdir / f"{stem}.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["r_m"] + list(est))
        for i, ri in enumerate(r_out):
            w.writerow([f"{ri:.2f}"] + [f"{est[k][i]:.6e}" for k in est])
    summary = {
        "file": path.name, "quantity": quantity, "fit_window_m": list(r_fit),
        "fits": [asdict(x) for x in fits],
        "at_100m": {k: float(v[-1]) for k, v in est.items()},
        "spread_at_100m_dB": float(20 * np.log10(max(v[-1] for v in est.values())
                                                 / min(v[-1] for v in est.values()))),
    }
    if f is not None:
        pv, ph = numerical_distance(np.array([r_fit[1], 100.0]), f, eps_g, sig_g)
        summary["numerical_distance"] = {"vertical_pol": pv.tolist(), "horizontal_pol": ph.tolist(),
                                         "at_r_m": [r_fit[1], 100.0]}
    (outdir / f"{stem}.json").write_text(json.dumps(summary, indent=2))
    if plot:
        _plot(r, F, fits, r_out, est, quantity, outdir / f"{stem}.png", path.stem)
    return summary


def _plot(r, F, fits, r_out, est, quantity, png, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    unit = "V/m" if quantity.endswith("E") or quantity.startswith("E") else "A/m"
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    src = "analytic free-space reference" if title.startswith("freespace") else "FEM (COMSOL)"
    ax.loglog(r, F, "-", color="#1f4e79", lw=1.6, label=src)
    styles = {"power": ("#c55a11", "--"), "power_exp": ("#548235", "-."),
              "bound_1_over_r": ("#7f7f7f", ":")}
    for k, v in est.items():
        c, ls = styles[k]
        lab = {"power": f"power law, n = {fits[0].n:.2f}",
               "power_exp": f"power·exp, n = {fits[1].n:.2f}, α = {fits[1].alpha:.3g}/m",
               "bound_1_over_r": "1/r upper bound"}[k]
        ax.loglog(r_out, v, ls, color=c, lw=1.4, label=lab)
    ax.set_xlabel("distance from loop axis (m)")
    ax.set_ylabel(f"|{quantity[-1]}| ({unit}) at 1 A")
    ax.set_title(title, fontsize=10)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(png)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="COMSOL data exports (results/*_line_*.csv)")
    ap.add_argument("--quantity", default="both", choices=["normE", "normH", "both"])
    ap.add_argument("--fit-from", type=float, default=20.0)
    ap.add_argument("--fit-to", type=float, default=40.0)
    ap.add_argument("--freq-mhz", type=float, default=None, help="for numerical-distance diagnostics")
    ap.add_argument("--eps-g", type=float, default=10.0)
    ap.add_argument("--sig-g", type=float, default=0.01)
    ap.add_argument("--outdir", default=None)
    a = ap.parse_args(argv)
    qs = ["normE", "normH"] if a.quantity == "both" else [a.quantity]
    # Windows shells (PowerShell, cmd) do not expand wildcards for native programs
    files = []
    for pat in a.files:
        hits = sorted(glob.glob(pat))
        files.extend(hits if hits else [pat])
    for fpath in files:
        for q in qs:
            s = run_file(fpath, q, (a.fit_from, a.fit_to),
                         a.freq_mhz * 1e6 if a.freq_mhz else None, a.eps_g, a.sig_g, a.outdir)
            print(json.dumps({k: s[k] for k in ("file", "quantity", "skipped", "at_100m", "spread_at_100m_dB") if k in s}))


if __name__ == "__main__":
    main()
