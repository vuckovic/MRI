"""Read comsol/parameters.txt (the single source of truth shared with the COMSOL model)."""
from __future__ import annotations

import re
from pathlib import Path

_UNITS = {
    "": 1.0, "m": 1.0, "A": 1.0, "S/m": 1.0, "Hz": 1.0,
    "kHz": 1e3, "MHz": 1e6, "GHz": 1e9, "mm": 1e-3, "cm": 1e-2,
}

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "comsol" / "parameters.txt"


def parse_value(expr: str) -> float:
    """Convert a COMSOL literal such as ``23.6[MHz]`` or ``10`` to SI."""
    m = re.fullmatch(r"\s*([-+0-9.eE]+)\s*(?:\[([^\]]*)\])?\s*", expr)
    if not m:
        raise ValueError(f"only literal parameter values are supported: {expr!r}")
    unit = m.group(2) or ""
    if unit not in _UNITS:
        raise ValueError(f"unknown unit {unit!r} in {expr!r}")
    return float(m.group(1)) * _UNITS[unit]


def load(path: str | Path = DEFAULT_FILE) -> dict[str, float]:
    out: dict[str, float] = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        name, expr, *_ = line.split("\t")
        out[name.strip()] = parse_value(expr)
    return out


def for_case(case: int, path: str | Path = DEFAULT_FILE) -> dict[str, float]:
    """Parameters with the case switches applied the same way as MriLoopModel.java."""
    p = load(path)
    p["buried_on"] = 1.0 if case >= 2 else 0.0
    p["rebar_on"] = 1.0 if case == 3 else 0.0
    p["r_loop"] = p["d_loop"] / 2
    p["z_fin"] = -p["buried_on"] * (p["d_cover"] + p["t_wall"] + p["room_z"])
    p["z_loop"] = p["z_fin"] + p["h_loop"]
    return p
