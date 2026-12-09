"""C9: the far window must sit on the same cells in every declared box.

`tools/host/c9/far_window.py` re-derives the station axis from (nx, n_pml,
ix_port) and then measures only the far part of it.  Two facts decide whether
the measured window is the SAME window in every box, and both are arithmetic:

  * the station cells are HELD by run_pulse.py's RESOLVED_BOX_FROZEN
    (x_first 18, x_last 423, n_stations 406) and no variant moves them, so the
    derivation must return the contiguous cells 18..423 in all of them;
  * the xmax absorber's inner face is nx - n_pml, and the far window stops at
    nx - n_pml - guard.  That cutoff must stay clear of the last station
    (423), or a variant would be measuring a different window than the frozen
    run -- which is exactly the confound xpad40 and pml12 exist to separate.

No solver, no npz, no emfit: the module is imported, not shelled out.  Only
the --selftest arm runs as a subprocess, because "exits 0 and prints PASS" is
a claim about the command line.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_C9_DIR = _ROOT / "tools" / "host" / "c9"
_PULSE_DIR = _ROOT / "tools" / "host" / "pulse-reflection"
for _p in (_C9_DIR, _PULSE_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import far_window  # noqa: E402  (needs the sys.path line above)
import run_pulse  # noqa: E402

#: Every box the far window is ever measured in, the frozen one included.
_BOXES = dict(run_pulse.VARIANT_BOXES)
_BOXES["frozen"] = run_pulse.RESOLVED_BOX_FROZEN
NAMES = sorted(_BOXES)

FAR_N = 150     # far_window.py's own default: the last 150 stations
GUARD = 11      # far_window.py's own default: cells kept clear of the absorber


# 1 ---------------------------------------------------------------- SELFTEST
def test_selftest_exits_zero_and_prints_pass():
    res = subprocess.run(
        [sys.executable, str(_C9_DIR / "far_window.py"), "--selftest"],
        cwd=str(_ROOT), capture_output=True, text=True, timeout=300)
    out = (res.stdout or "") + (res.stderr or "")
    assert res.returncode == 0, out
    assert "PASS" in out, out


# 2 ------------------------------------------------------------- DERIVATION
@pytest.mark.parametrize("name", NAMES)
def test_derivation_gives_cells_18_to_423_in_every_box(name):
    box = _BOXES[name]
    js, _note = far_window.derive_station_cells(
        box["nx"], box["ix_port"], box["n_stations"], far_window.CELL_M)
    js = [int(j) for j in js]
    assert len(js) == box["n_stations"] == far_window.N_EXPECT, (name, len(js))
    assert js[0] == far_window.X_FIRST == 18, (name, js[0])
    assert js[-1] == 423, (name, js[-1])
    assert js == list(range(18, 424)), (name, js[:4], js[-4:])


# 3 ----------------------------------------------------------- CUTOFF CLEAR
@pytest.mark.parametrize("name", NAMES)
def test_far_window_cutoff_is_not_binding_in_every_box(name):
    box = _BOXES[name]
    js, _note = far_window.derive_station_cells(
        box["nx"], box["ix_port"], box["n_stations"], far_window.CELL_M)
    start, end, cutoff = far_window.far_window(
        js, box["nx"], box["n_pml"], FAR_N, GUARD)
    assert cutoff == box["nx"] - box["n_pml"] - GUARD, (name, cutoff)
    # non-binding: the whole far window is strictly inside the cutoff
    assert cutoff >= 423, (name, cutoff)
    assert 18 <= start <= end <= 423, (name, start, end)
    # and the window really is the LAST FAR_N stations, identically in each
    assert (end - start + 1) == FAR_N, (name, start, end)


# 4 ------------------------------------------------------ ABSORBER GEOMETRY
def test_the_absorbed_inner_face_is_the_same_in_frozen_pml12_and_nc30():
    """pml12 raises n_pml by 6 AND nx by 6: the inner face does not move."""
    faces = set()
    for name in ("frozen", "pml12", "nc30", "nc45", "nc60"):
        box = _BOXES[name]
        faces.add(box["nx"] - box["n_pml"])
    assert faces == {434}, sorted(faces)
    # xpad40 is the one box that deliberately moves it: 480 - 6 = 474
    assert _BOXES["xpad40"]["nx"] - _BOXES["xpad40"]["n_pml"] == 474
