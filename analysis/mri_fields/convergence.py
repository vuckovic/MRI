"""Mesh and PML convergence check: compare variant runs of one case with the baseline run.

    python -m mri_fields.convergence --baseline results/m2_23p6MHz --variants results \
        --case 1 --freq-mhz 23.6 --outdir results/m2_23p6MHz/convergence

Variant CSVs are named case<N>_<f>MHz<tag>_<line>.csv (written by build_model.ps1 -Tag <tag>).
For every receiver line and |E|, |H| the script reports the difference to the baseline in dB
between r_from and r_to, and the change of the 100 m extrapolation. Acceptance: |diff| < 0.5 dB.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .extrapolate import distance_along_line, extrapolate, read_comsol_csv

LINES = ["xline_h1m", "xline_h2m", "yline_h1m", "yline_h2m"]
QUANT = {"normE": "|E|", "normH": "|H|"}
VARIANTS = {
    "_meshcoarse": "mesh coarser (air lambda/5)",
    "_meshfine": "mesh finer (air lambda/7)",
    "_pmlthick": "PML 9 m instead of 6 m",
    "_domlarge": "PML moved out (domain 50 m instead of 45 m)",
}
LIMIT_DB = 0.5


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--variants", required=True)
    ap.add_argument("--case", type=int, default=1)
    ap.add_argument("--freq-mhz", type=float, default=23.6)
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--r-from", type=float, default=5.0)
    ap.add_argument("--r-to", type=float, default=40.0)
    ap.add_argument("--fit-from", type=float, default=20.0)
    ap.add_argument("--fit-to", type=float, default=38.0)
    a = ap.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tag = f"{a.freq_mhz:g}MHz"
    out = Path(a.outdir or Path(a.baseline) / "convergence")
    out.mkdir(parents=True, exist_ok=True)
    summary = {"case": a.case, "frequency_MHz": a.freq_mhz, "window_m": [a.r_from, a.r_to],
               "limit_dB": LIMIT_DB, "variants": {}}
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), dpi=150, sharex=True)
    found = False
    for v, label in VARIANTS.items():
        vs = {}
        for i, ln in enumerate(LINES):
            pb = Path(a.baseline) / f"case{a.case}_{tag}_{ln}.csv"
            pv = Path(a.variants) / f"case{a.case}_{tag}{v}_{ln}.csv"
            if not (pb.exists() and pv.exists()):
                continue
            B, V = read_comsol_csv(pb), read_comsol_csv(pv)
            rb, rv = distance_along_line(B), distance_along_line(V)
            for q in QUANT:
                if B[q].max() < 1e-9:
                    continue
                fv = np.interp(rb, rv, V[q])
                d = 20 * np.log10(fv / B[q])
                m = (rb >= a.r_from) & (rb <= a.r_to)
                _, _, eb = extrapolate(rb, B[q], (a.fit_from, a.fit_to))
                _, _, ev = extrapolate(rv, V[q], (a.fit_from, a.fit_to))
                d100 = 20 * np.log10(ev["power"][-1] / eb["power"][-1])
                vs[f"{ln}_{q}"] = {"max_abs_dB": round(float(np.abs(d[m]).max()), 2),
                                   "median_dB": round(float(np.median(d[m])), 2),
                                   "at_100m_dB": round(float(d100), 2)}
                ax = axes.flat[i]
                ax.plot(rb[m], d[m], lw=1.2, ls="-" if q == "normH" else "--",
                        label=f"{label}, {QUANT[q]}")
                found = True
        if vs:
            worst = max(x["max_abs_dB"] for x in vs.values())
            vs["worst_dB"] = worst
            vs["pass"] = worst < LIMIT_DB
            summary["variants"][v] = vs
    for i, ln in enumerate(LINES):
        ax = axes.flat[i]
        ax.axhspan(-LIMIT_DB, LIMIT_DB, color="#e2f0d9", zorder=0)
        ax.axhline(0, color="k", lw=0.6)
        ax.set_title(ln.replace("_", ", "), fontsize=10)
        ax.set_ylabel("variant - baseline (dB)")
        ax.grid(True, alpha=0.3)
        if i >= 2:
            ax.set_xlabel("horizontal distance from loop centre (m)")
    if found:
        axes.flat[0].legend(fontsize=6, frameon=False)
    fig.suptitle(f"Case {a.case}, {a.freq_mhz:g} MHz: convergence checks (green band: +/-{LIMIT_DB} dB)")
    fig.tight_layout()
    fig.savefig(out / f"convergence_case{a.case}_{tag}.png")
    plt.close(fig)
    (out / f"convergence_case{a.case}_{tag}.json").write_text(json.dumps(summary, indent=2))
    for v, vs in summary["variants"].items():
        print(f"{v:14s} worst {vs['worst_dB']:5.2f} dB  {'PASS' if vs['pass'] else 'FAIL'}")
    return summary


if __name__ == "__main__":
    main()
