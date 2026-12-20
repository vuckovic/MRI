"""Write free-space reference data in the same format as the COMSOL exports.

Compare with a COMSOL run made with MRI_VALIDATION=1 (ground and concrete set to air):
    python -m mri_fields.reference --freq-mhz 23.6 --outdir ../results/reference
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from . import params as P
from .loop_freespace import fields_circle


def receiver_lines(p):
    xs = np.arange(p["x_rx0"], p["r_max"] + 1e-9, p["dx_rx"])
    ys = np.arange(p["y_rx0"], p["r_max"] + 1e-9, p["dx_rx"])
    lines = {}
    for h in (p["h_rx1"], p["h_rx2"]):
        ht = f"h{round(h)}m"
        lines[f"xline_{ht}"] = np.column_stack([xs, np.zeros_like(xs), np.full_like(xs, h)])
        lines[f"yline_{ht}"] = np.column_stack([np.zeros_like(ys), ys, np.full_like(ys, h)])
    return lines


def write(path, pts, E, H):
    nE = np.linalg.norm(E, axis=1)
    nH = np.linalg.norm(H, axis=1)
    data = np.column_stack([pts, nE, nH, np.abs(E), np.abs(H)])
    hdr = ("% Free-space reference (mri_fields.reference)\n"
           "% x y z normE normH |Ex| |Ey| |Ez| |Hx| |Hy| |Hz|\n")
    with open(path, "w") as fh:
        fh.write(hdr)
        np.savetxt(fh, data, fmt="%.8e")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--freq-mhz", type=float, default=None)
    ap.add_argument("--case", type=int, default=1, help="sets the loop height (1: z = 1 m, 2/3: z = -1.65 m)")
    ap.add_argument("--outdir", default="results/reference")
    a = ap.parse_args(argv)
    p = P.for_case(a.case)
    f = (a.freq_mhz * 1e6) if a.freq_mhz else p["f0"]
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for name, pts in receiver_lines(p).items():
        E, H = fields_circle(pts, f, p["I_loop"], p["d_loop"], p["z_loop"], int(p["n_loop"]))
        fn = out / f"freespace_case{a.case}_{f/1e6:g}MHz_{name}.csv"
        write(fn, pts, E, H)
        print(fn)


if __name__ == "__main__":
    main()
