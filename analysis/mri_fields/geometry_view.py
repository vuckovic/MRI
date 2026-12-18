"""Model view requested by @Jaekel: room, pit, rebar, loop and receiver lines for each case.

    python -m mri_fields.geometry_view --outdir ../docs/img
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from . import params as P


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
    fig = plt.figure(figsize=(11, 4.6), dpi=150)
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    rx, ry, rz, t = p["room_x"] / 2, p["room_y"] / 2, p["room_z"], p["t_wall"]
    _box(ax, -rx, rx, -ry, ry, 0, rz, color="#7f7f7f", lw=1)
    _box(ax, -rx - t, rx + t, -ry - t, ry + t, -t, rz + t, color="#bfbfbf", lw=0.6)
    if case >= 2:
        px, py, d, tp = p["pit_x"] / 2, p["pit_y"] / 2, p["d_pit"], p["t_pit"]
        _box(ax, -px, px, -py, py, -d, 0, color="#c55a11", lw=1)
        _box(ax, -px - tp, px + tp, -py - tp, py + tp, -d - tp, 0, color="#f4b183", lw=0.6)
        if case == 3:
            s = p["s_rebar"]
            gx, gy, zf = px + tp / 2, py + tp / 2, -(d + tp / 2)
            for y in np.arange(-gy, gy + 1e-9, s):
                ax.plot([-gx, gx], [y, y], [zf, zf], color="#404040", lw=0.4)
            for x in np.arange(-gx, gx + 1e-9, s):
                ax.plot([x, x], [-gy, gy], [zf, zf], color="#404040", lw=0.4)
    a, zc = p["a_loop"], p["z_loop"]
    lx = [-a / 2, a / 2, a / 2, -a / 2, -a / 2]
    lz = [zc - a / 2, zc - a / 2, zc + a / 2, zc + a / 2, zc - a / 2]
    ax.plot(lx, [0] * 5, lz, color="#c00000", lw=2.5, label="loop 1x1 m, 1 A")
    gx = np.array([-8, 8, 8, -8, -8]); gy = np.array([-6, -6, 6, 6, -6])
    ax.plot(gx, gy, 0 * gx, color="#548235", lw=0.8, label="ground z = 0")
    ax.plot([p["x_rx0"], 8], [0, 0], [p["h_rx1"]] * 2, color="#1f4e79", lw=1.5, label="x line (to 40 m)")
    ax.plot([0, 0], [p["y_rx0"], 6], [p["h_rx1"]] * 2, color="#2e75b6", lw=1.5, ls="--", label="y line (to 40 m)")
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); ax.set_zlabel("z (m)")
    ax.set_box_aspect((16, 12, 6))
    ax.view_init(22, -58)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title(f"Case {case}: 3D view (near region)", fontsize=10)

    # side section y = 0
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.axhspan(-3, 0, color="#e2efda")
    ax2.add_patch(plt.Rectangle((-rx - t, -t), 2 * (rx + t), rz + 2 * t, color="#bfbfbf"))
    ax2.add_patch(plt.Rectangle((-rx, 0), 2 * rx, rz, color="white"))
    if case >= 2:
        ax2.add_patch(plt.Rectangle((-px - tp, -d - tp), 2 * (px + tp), d + tp, color="#f4b183"))
        ax2.add_patch(plt.Rectangle((-px, -d), 2 * px, d, color="white"))
        if case == 3:
            gx_ = px + tp / 2
            ax2.plot([-gx_, gx_], [zf, zf], color="#404040", lw=1, ls=(0, (1, 1)))
            ax2.plot([-gx_, -gx_], [zf, -0.05], color="#404040", lw=1, ls=(0, (1, 1)))
            ax2.plot([gx_, gx_], [zf, -0.05], color="#404040", lw=1, ls=(0, (1, 1)), label="rebar grid")
    ax2.plot(lx, lz, color="#c00000", lw=2.5)
    for h, c in ((p["h_rx1"], "#1f4e79"), (p["h_rx2"], "#2e75b6")):
        ax2.plot([p["x_rx0"], 9], [h, h], color=c, lw=1.2)
        ax2.annotate(f"receivers {h:g} m", (6.2, h + 0.08), fontsize=7, color=c)
    ax2.axhline(0, color="#548235", lw=1)
    ax2.set_xlim(-9, 9); ax2.set_ylim(-2.5, 3.5); ax2.set_aspect("equal")
    ax2.set_xlabel("x (m)"); ax2.set_ylabel("z (m)")
    ax2.set_title(f"Section y = 0 (loop centre z = {zc:g} m)", fontsize=10)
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
