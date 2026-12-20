"""Summarise a set of COMSOL runs: validation, decay exponents, case ratios, 100 m extrapolation.

    python -m mri_fields.report results/m2_23p6MHz --freq-mhz 23.6 --outdir results/m2_23p6MHz/report
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .extrapolate import distance_along_line, extrapolate, numerical_distance, read_comsol_csv

LINES = ["xline_h1m", "xline_h2m", "yline_h1m", "yline_h2m"]
QUANT = {"normE": ("|E|", "V/m", "dB(uV/m)"), "normH": ("|H|", "A/m", "dB(uA/m)")}
CASE_LABEL = {1: "Case 1: room on ground", 2: "Case 2: room on level -1", 3: "Case 3: level -1, rebar walls"}
COLORS = {1: "#1f4e79", 2: "#c55a11", 3: "#548235", 0: "#7f7f7f"}


def db(v):
    return 20 * np.log10(np.asarray(v) / 1e-6)


def at(r, F, r0):
    return float(np.interp(r0, r, F))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--freq-mhz", type=float, default=23.6)
    ap.add_argument("--reference", default="results/reference")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--fit-from", type=float, default=20.0)
    ap.add_argument("--fit-to", type=float, default=38.0)
    a = ap.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder = Path(a.folder)
    out = Path(a.outdir or folder / "report")
    out.mkdir(parents=True, exist_ok=True)
    f = a.freq_mhz
    tag = f"{f:g}MHz"
    summary = {"frequency_MHz": f, "fit_window_m": [a.fit_from, a.fit_to], "validation": {}, "lines": {}}

    # validation
    for ln in LINES:
        v = folder / f"case1_{tag}_val_{ln}.csv"
        ref = Path(a.reference) / f"freespace_case1_{tag}_{ln}.csv"
        if not (v.exists() and ref.exists()):
            continue
        A, B = read_comsol_csv(v), read_comsol_csv(ref)
        for q in QUANT:
            if B[q].max() < 1e-9:
                continue
            d = 20 * np.log10(A[q] / B[q])
            summary["validation"][f"{ln}_{q}"] = {"median_dB": round(float(np.median(d)), 2),
                                                 "max_abs_dB": round(float(np.abs(d).max()), 2)}

    # cases
    for ln in LINES:
        data = {}
        for c in (1, 2, 3):
            p = folder / f"case{c}_{tag}_{ln}.csv"
            if p.exists():
                data[c] = read_comsol_csv(p)
        if not data:
            continue
        ref = read_comsol_csv(Path(a.reference) / f"freespace_case1_{tag}_{ln}.csv")
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), dpi=150)
        line_sum = {}
        for ax, q in zip(axes, QUANT):
            name, unit, dbu = QUANT[q]
            qs = {}
            for c, d in data.items():
                r = distance_along_line(d)
                F = d[q]
                fits, r_out, est = extrapolate(r, F, (a.fit_from, a.fit_to))
                qs[f"case{c}"] = {
                    "at_m": {str(x): float(at(r, F, x)) for x in (5, 10, 20, 30, 40) if x >= r.min()},
                    "dB_at_40m": round(float(db(at(r, F, 40))), 1),
                    "exponent_n": round(fits[0].n, 2),
                    "power_exp": {"n": round(fits[1].n, 2), "alpha_per_m": round(fits[1].alpha, 4)},
                    "fit_rms_dB": round(fits[0].rms_db, 2),
                    "at_100m": {k: float(v[-1]) for k, v in est.items()},
                    "at_100m_dB": {k: round(float(db(v[-1])), 1) for k, v in est.items()},
                }
                ax.loglog(r, F, color=COLORS[c], lw=1.6, label=f"{CASE_LABEL[c]} (n = {fits[0].n:.2f})")
                ax.loglog(r_out, est["power"], color=COLORS[c], lw=1.1, ls="--")
                ax.fill_between(r_out, np.minimum(est["power"], est["power_exp"]), est["bound_1_over_r"],
                                color=COLORS[c], alpha=0.12, lw=0)
            if ref[q].max() > 1e-9:
                rr = distance_along_line(ref)
                ax.loglog(rr, ref[q], color=COLORS[0], lw=1, ls=":", label="free space (no ground, no room)")
            ax.axvspan(40, 100, color="#f2f2f2", zorder=0)
            ax.text(42, ax.get_ylim()[0] * 1.5, "extrapolated", fontsize=8, color="#595959")
            ax.set_xlabel("horizontal distance from loop centre (m)")
            ax.set_ylabel(f"{name} ({unit}) at 1 A")
            ax.grid(True, which="both", alpha=0.3)
            ax.legend(fontsize=7, frameon=False, loc="lower left")
            ax.set_title(f"{name}, {ln.replace('_', ', ').replace('line', ' line').replace('h', 'height ')}", fontsize=10)
            for c in (2, 3):
                if f"case{c}" in qs:
                    for x in ("10", "20", "30", "40"):
                        if x in qs[f"case{c}"]["at_m"] and x in qs["case1"]["at_m"]:
                            qs[f"case{c}"].setdefault("vs_case1_dB", {})[x] = round(
                                20 * np.log10(qs[f"case{c}"]["at_m"][x] / qs["case1"]["at_m"][x]), 1)
                    qs[f"case{c}"]["vs_case1_at_100m_dB"] = round(
                        20 * np.log10(qs[f"case{c}"]["at_100m"]["power"] / qs["case1"]["at_100m"]["power"]), 1)
            line_sum[q] = qs
        fig.suptitle(f"MRI loop, {f:g} MHz, 1 A: {ln}", fontsize=11)
        fig.tight_layout()
        fig.savefig(out / f"{tag}_{ln}.png")
        plt.close(fig)
        summary["lines"][ln] = line_sum

    case_figures(folder, Path(a.reference), out, f, (a.fit_from, a.fit_to), plt)
    combined_figures(folder, Path(a.reference), out, f, (a.fit_from, a.fit_to), plt)
    combined_figures(folder, Path(a.reference), out, f, (a.fit_from, a.fit_to), plt, mode="linear")
    combined_figures(folder, Path(a.reference), out, f, (a.fit_from, a.fit_to), plt, mode="db")

    pv, ph = numerical_distance(np.array([40.0, 100.0]), f * 1e6, 10, 0.01)
    summary["numerical_distance_40_100m"] = {"vertical": pv.round(2).tolist(), "horizontal": ph.round(1).tolist()}
    (out / f"summary_{tag}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=1)[:200])
    return summary


def case_figures(folder, reference, out, f, window, plt):
    """One 2 x 2 figure per case: rows x line / y line, columns |E| / |H|, both receiver heights."""
    tag = f"{f:g}MHz"
    heights = {"h1m": ("-", "height 1 m"), "h2m": ("-.", "height 2 m")}
    for c in (1, 2, 3):
        if not any((folder / f"case{c}_{tag}_{ln}.csv").exists() for ln in LINES):
            continue
        fig, axes = plt.subplots(2, 2, figsize=(12, 8.4), dpi=150)
        for row, line in enumerate(("xline", "yline")):
            for col, q in enumerate(QUANT):
                ax = axes[row, col]
                name, unit, _ = QUANT[q]
                for h, (ls, hl) in heights.items():
                    p = folder / f"case{c}_{tag}_{line}_{h}.csv"
                    if not p.exists():
                        continue
                    d = read_comsol_csv(p)
                    r = distance_along_line(d)
                    fits, r_out, est = extrapolate(r, d[q], window)
                    col_c = COLORS[c] if h == "h1m" else "#000000"
                    ax.loglog(r, d[q], color=col_c, lw=1.6, ls=ls, label=f"COMSOL, {hl} (n = {fits[0].n:.2f})")
                    ax.loglog(r_out, est["power"], color=col_c, lw=1.0, ls="--")
                    ax.fill_between(r_out, np.minimum(est["power"], est["power_exp"]), est["bound_1_over_r"],
                                    color=col_c, alpha=0.12, lw=0)
                    rp = reference / f"freespace_case1_{tag}_{line}_{h}.csv"
                    if rp.exists() and h == "h1m":
                        ref = read_comsol_csv(rp)
                        if ref[q].max() > 1e-9:
                            ax.loglog(distance_along_line(ref), ref[q], color=COLORS[0], lw=1, ls=":",
                                      label="free space, height 1 m")
                ax.axvspan(40, 100, color="#f2f2f2", zorder=0)
                ax.set_xlabel("horizontal distance from loop centre (m)")
                ax.set_ylabel(f"{name} ({unit}) at 1 A")
                ax.grid(True, which="both", alpha=0.3)
                ax.legend(fontsize=7, frameon=False, loc="lower left")
                where = "x line (loop axis)" if line == "xline" else "y line (loop plane)"
                ax.set_title(f"{name}, {where}", fontsize=10)
        fig.suptitle(f"{CASE_LABEL[c]}, {f:g} MHz, 1 A (shaded grey: extrapolated 40 to 100 m)", fontsize=11)
        fig.tight_layout()
        fig.savefig(out / f"{tag}_case{c}.png")
        plt.close(fig)


def combined_figures(folder, reference, out, f, window, plt, mode="loglog"):
    """One 2 x 2 figure per receiver height with all cases in every panel (rows: x line / y line,
    columns: |E| / |H|), so the cases can be compared directly.
    mode: "loglog" (default), "linear" (both axes linear, suffix _linear) or "db" (linear distance,
    field in dB(uV/m) / dB(uA/m), suffix _dB)."""
    linear = mode == "linear"
    to_db = mode == "db"
    conv = (lambda v: db(v)) if to_db else (lambda v: v)
    tag = f"{f:g}MHz"
    for h, hl in (("h1m", "1 m"), ("h2m", "2 m")):
        if not any((folder / f"case{c}_{tag}_{line}_{h}.csv").exists()
                   for c in (1, 2, 3) for line in ("xline", "yline")):
            continue
        fig, axes = plt.subplots(2, 2, figsize=(12, 8.4), dpi=150)
        if mode == "loglog":
            plot = lambda ax, x, y, **k: ax.loglog(x, y, **k)
        else:
            plot = lambda ax, x, y, **k: ax.plot(x, conv(y), **k)
        for row, line in enumerate(("xline", "yline")):
            for col, q in enumerate(QUANT):
                ax = axes[row, col]
                name, unit, dbu = QUANT[q]
                for c in (1, 2, 3):
                    p = folder / f"case{c}_{tag}_{line}_{h}.csv"
                    if not p.exists():
                        continue
                    d = read_comsol_csv(p)
                    r = distance_along_line(d)
                    fits, r_out, est = extrapolate(r, d[q], window)
                    plot(ax, r, d[q], color=COLORS[c], lw=1.6, label=f"{CASE_LABEL[c]} (n = {fits[0].n:.2f})")
                    plot(ax, r_out, est["power"], color=COLORS[c], lw=1.0, ls="--")
                    ax.fill_between(r_out, conv(np.minimum(est["power"], est["power_exp"])),
                                    conv(est["bound_1_over_r"]), color=COLORS[c], alpha=0.12, lw=0)
                rp = reference / f"freespace_case1_{tag}_{line}_{h}.csv"
                if rp.exists():
                    ref = read_comsol_csv(rp)
                    if ref[q].max() > 1e-9:
                        plot(ax, distance_along_line(ref), ref[q], color=COLORS[0], lw=1, ls=":",
                                  label="free space (no ground, no room)")
                ax.axvspan(40, 100, color="#f2f2f2", zorder=0)
                ax.set_xlabel("horizontal distance from loop centre (m)")
                ax.set_ylabel(f"{name} ({dbu if to_db else unit}) at 1 A")
                ax.grid(True, which="both", alpha=0.3)
                if mode != "loglog":
                    ax.set_xlim(0, 100)
                if linear:
                    ax.set_ylim(bottom=0)
                ax.legend(fontsize=7, frameon=False, loc="lower left" if mode == "loglog" else "upper right")
                where = "x line (loop axis)" if line == "xline" else "y line (loop plane)"
                ax.set_title(f"{name}, {where}", fontsize=10)
        fig.suptitle(f"All cases, {f:g} MHz, 1 A, receiver height {hl}, "
                     f"{dict(loglog='log-log', linear='linear', db='field in dB, linear distance')[mode]} axes (dashed: extrapolation, shaded grey: 40 to 100 m)",
                     fontsize=11)
        fig.tight_layout()
        fig.savefig(out / f"{tag}_all_cases_{h}{dict(loglog='', linear='_linear', db='_dB')[mode]}.png")
        plt.close(fig)


if __name__ == "__main__":
    main()
