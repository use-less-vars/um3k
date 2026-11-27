"""Host-tool tests for the homogeneous-fill check (no emfit import, no kernel).

The two tool modules live OUTSIDE the package tree, so they are loaded by file
path with importlib.  homog_check imports the unchanged fitter
tools/host/fit/portsolve3.py, which has to be on sys.path first.

Run with no PYTHONPATH at all:  python3 -m pytest tests/test_host_homog_check.py -q
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
BOX = ROOT / "tools" / "host" / "box"
FIT = ROOT / "tools" / "host" / "fit"
SPEC = ROOT / "solves" / "specs" / "homog-stripline.json"

CELL = 2.6666666666666667e-4
F_HZ = 5.827786408327289e9
EXACT = math.sqrt(4.4)
K0 = 2.0 * math.pi * F_HZ / 299792458.0


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


if str(FIT) not in sys.path:
    sys.path.insert(0, str(FIT))
hc = _load("homog_check", BOX / "homog_check.py")


def _dump(beta_scale=1.0, ny=60, nz=33):
    """A dump matching load()'s contract with a clean single wave in every column."""
    cells = np.arange(18, 424)
    x = cells * CELL
    v = 1e-3 * np.exp(-1j * (K0 * EXACT * beta_scale) * x)
    ez = np.zeros((cells.size, ny, nz), dtype=complex)
    ez[:, :, 0] = -v[:, None] / CELL       # V_of() = -sum(Ez[:, iy, :6]) * CELL
    return dict(Ez=ez, cells=cells, x=x, f=F_HZ, k0=K0, ny1=ny, nk=nz,
                name="synthetic")


def _save(d, path):
    np.savez_compressed(path, plane_Ez=d["Ez"],
                        plane_station_cells=d["cells"],
                        plane_station_x=d["x"],
                        plane_f=np.float64(d["f"]))
    return path


def _summary_line(d, path, capsys):
    """The REAL 'HOMOG SUMMARY:' line homog_check.main() prints for this dump."""
    hc.main(["--npz", str(_save(d, path)), "--expect", repr(EXACT)])
    out = capsys.readouterr().out
    hits = [ln for ln in out.splitlines() if ln.startswith("HOMOG SUMMARY: ")]
    assert len(hits) == 1, out[-2000:]
    return hits[0]


def test_t1_synthetic_pass():
    d = _dump()
    hc.K0 = d["k0"]
    r = hc.row("verdict", d, 29, hc.V_of(d, 29), 257, 393)
    assert abs(r["ratio"] / EXACT - 1.0) < 1e-6, r


def test_t2_synthetic_fail():
    d = _dump(beta_scale=1.005)
    hc.K0 = d["k0"]
    r = hc.row("verdict", d, 29, hc.V_of(d, 29), 257, 393)
    rel = r["ratio"] / EXACT - 1.0
    assert rel > 1e-3, rel
    assert ("PASS" if abs(rel) <= hc.GATE else "FAIL") == "FAIL"


def test_t3_spec_gate(tmp_path, capsys):
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    for rel in spec["modules"]:
        assert (ROOT / rel).exists(), rel
    cfg = spec["config"]
    assert cfg["eps_r"] == cfg["eps_top"] == 4.4
    assert cfg["verdict_iy"] == 29
    assert cfg["window_cells"] == [257, 393]
    rx = spec["verdict"]["regex"]
    target, tol = spec["verdict"]["target"], spec["verdict"]["tol"]

    good = _summary_line(_dump(), tmp_path / "t3_pass.npz", capsys)
    m = re.search(rx, good)
    assert m, good
    assert abs(float(m.group(1)) - target) <= tol, (good, tol)

    bad = _summary_line(_dump(beta_scale=1.005), tmp_path / "t3_fail.npz", capsys)
    m = re.search(rx, bad)
    assert m, bad
    assert abs(float(m.group(1)) - target) > tol, (bad, tol)


def test_t4_expect_default():
    v, src = hc._expect_default()
    assert abs(v ** 2 - 4.4) < 1e-12, (v, src)
    assert isinstance(src, str) and src
