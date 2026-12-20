"""Model view requested by @Jaekel: room, rebar, loop and receiver lines for each case (MRI-2).

    python -m mri_fields.geometry_view --outdir ../docs/img
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from . import params as P

CASE_TITLE = {1: "room on ground level", 2: "room on level -1 (below ground)",
              3: "level -1, rebar in all walls"}


def _box(ax, x0, x1, y0, y1, z0, z1, **kw):
    for xs, ys in (((x0, x1), (y0, y0)), ((x0, x1), (y1, y1)), ((x0, x0), (y0, y1)), ((x1, x1), (y0, y1))):
        for z in (z0, z1):
            ax.plot(xs, ys, [z, z], **kw)
    for x in (x0, x1):
        for y in (y0, y1):
            ax.plot([x, x], [y, y], [z0, z1], **kw)


def draw(case: int, png: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    p = P.for_case(case)
    rx, ry, rz, t = p["room_x"] / 2, p["room_y"] / 2, p["room_z"], p["t_wall"]
    zf = p["z_fin"] + 0.0  # avoid printing -0
    r, zc = p["r_loop"], p["z_loop"]
    s = p["s_rebar"]
    gx, gy, gzf, gzc = rx + t / 2, ry + t / 2, zf - t / 2, zf + rz + t / 2  # rebar mid-planes
    th = np.linspace(0, 2 * np.pi, 145)

    fig = plt.figure(figsize=(11, 4.8), dpi=150)
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    _box(ax, -rx, rx, -ry, ry, zf, zf + rz, color="#7f7f7f", lw=1)
    _box(ax, -rx - t, rx + t, -ry - t, ry + t, zf - t, zf + rz + t, color="#bfbfbf", lw=0.6)
    if case == 3:
        for y in np.arange(-gy, gy + 1e-9, s):
            ax.plot([-gx, gx], [y, y], [gzf, gzf], color="#404040", lw=0.3)
        for x in np.arange(-gx, gx + 1e-9, s):
            ax.plot([x, x], [-gy, gy], [gzf, gzf], color="#404040", lw=0.3)
        for x in np.arange(-gx, gx + 1e-9, 2 * s):
            ax.plot([x, x], [gy, gy], [gzf, gzc], color="#404040", lw=0.3)
        for z in np.arange(gzf, gzc + 1e-9, 2 * s):
            ax.plot([-gx, gx], [gy, gy], [z, z], color="#404040", lw=0.3)
    ax.plot(0 * th, r * np.cos(th), zc + r * np.sin(th), color="#c00000", lw=2.5,
            label=f"loop {p['d_loop']:g} m dia., 1 A, axis x")
    ax.plot([-0.8, 0.8], [0, 0], [zc, zc], color="#c00000", lw=0.8, ls=":")
    g_x = np.array([-8, 8, 8, -8, -8]); g_y = np.array([-6, -6, 6, 6, -6])
    ax.plot(g_x, g_y, 0 * g_x, color="#548235", lw=0.8, label="ground z = 0")
    ax.plot([p["x_rx0"], 8], [0, 0], [p["h_rx1"]] * 2, color="#1f4e79", lw=1.5, label="x line, loop axis (to 40 m)")
    ax.plot([0, 0], [p["y_rx0"], 6], [p["h_rx1"]] * 2, color="#2e75b6", lw=1.5, ls="--",
            label="y line, loop plane (to 40 m)")
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); ax.set_zlabel("z (m)")
    ax.set_box_aspect((16, 12, 7))
    ax.view_init(22, -58)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title(f"Case {case}: {CASE_TITLE[case]}", fontsize=10)

    # section x = 0 (the loop plane)
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.axhspan(-4, 0, color="#e2efda")
    ax2.add_patch(plt.Rectangle((-ry - t, zf - t), 2 * (ry + t), rz + 2 * t, color="#bfbfbf"))
    ax2.add_patch(plt.Rectangle((-ry, zf), 2 * ry, rz, color="white"))
    if case == 3:
        kw = dict(color="#404040", lw=1, ls=(0, (1, 1)))
        ax2.plot([-gy, gy, gy, -gy, -gy], [gzf, gzf, gzc, gzc, gzf], label="rebar grid", **kw)
    ax2.plot(r * np.cos(th), zc + r * np.sin(th), color="#c00000", lw=2.5)
    ax2.plot(0, zc, "+", color="#c00000")
    for h, c in ((p["h_rx1"], "#1f4e79"), (p["h_rx2"], "#2e75b6")):
        ax2.plot([p["y_rx0"], 9], [h, h], color=c, lw=1.2)
        ax2.annotate(f"receivers {h:g} m", (5.8, h + 0.08), fontsize=7, color=c)
    ax2.axhline(0, color="#548235", lw=1)
    ax2.set_xlim(-9, 9); ax2.set_ylim(-3.5, 3.0); ax2.set_aspect("equal")
    ax2.set_xlabel("y (m)"); ax2.set_ylabel("z (m)")
    ax2.set_title(f"Section x = 0, loop plane (inner floor z = {zf:g} m, loop centre z = {zc:g} m)",
                  fontsize=9)
    if case == 3:
        ax2.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(png)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="docs/img")
    a = ap.parse_args(argv)
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    for c in (1, 2, 3):
        fn = out / f"model_view_case{c}.png"
        draw(c, fn)
        print(fn)


if __name__ == "__main__":
    main()
