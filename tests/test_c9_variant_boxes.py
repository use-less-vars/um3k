"""C9/V1: the DECLARED diagnostic variant boxes must BE boxes.

`VARIANT_BOXES` is not a menu -- each entry is the frozen V1 box with one
named physical change, and the builder's own rules tie the counts together
(studies.py:3148-3150):

    nx = n_pml + n_ref + n_line            (n_ref = 1)
    ny = 2*n_pml + n_strip + 2*n_clean
    nz = n_sub + n_air + n_top
    ix_port = n_pml + n_ref
    j_centre = n_pml + n_clean + n_strip//2

The first table inserted into run_pulse.py moved `n_pml` to 12 and `n_clean`
to 12 while leaving nx 440 and ix_port 7 in place, so it declared a 446-cell
box that carried a 440-cell shape -- an internally inconsistent box that the
cfg-versus-box comparisons could not see, because the cfg's nx/ny/nz/ix_port
are all COPIED from the box.  These tests hold down both halves: the entries
satisfy the arithmetic, and check_mesh_variant() refuses an entry that does
not.  No solver, no emfit, no file I/O.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# `tools/host/pulse-reflection` is not a package (the name carries a hyphen),
# so the driver is imported by putting its directory on sys.path.  Derived
# from this file, never hardcoded -- same device as
# tests/test_c9_capture_payload.py.
_PULSE_DIR = (Path(__file__).resolve().parents[1]
              / "tools" / "host" / "pulse-reflection")
if str(_PULSE_DIR) not in sys.path:
    sys.path.insert(0, str(_PULSE_DIR))

import run_pulse  # noqa: E402  (needs the sys.path line above)

FROZEN = run_pulse.RESOLVED_BOX_FROZEN
BOXES = run_pulse.VARIANT_BOXES
NAMES = ("pml12", "nc30", "nc45", "nc60", "xpad40")

#: The shape each variant's own counts imply, from the rules quoted above.
SHAPE = {"pml12": (446, 72, 33), "nc30": (440, 84, 33),
         "nc45": (440, 114, 33), "nc60": (440, 144, 33),
         "xpad40": (480, 60, 33)}
#: n_pml + n_clean + n_strip//2, per variant.
J_CENTRE = {"pml12": 36, "nc30": 42, "nc45": 57, "nc60": 72, "xpad40": 30}
#: nx*ny*nz per variant, as the run table quotes it on the console.
CELLS = {"pml12": 1059696, "nc30": 1219680, "nc45": 1655280, "nc60": 2090880,
         "xpad40": 950400}
#: Exactly the keys each entry may move away from RESOLVED_BOX_FROZEN.
MOVED = {"pml12": {"variant", "n_pml", "nx", "ny", "ix_port", "j_centre"},
         "nc30": {"variant", "n_clean", "ny", "j_centre"},
         "nc45": {"variant", "n_clean", "ny", "j_centre"},
         "nc60": {"variant", "n_clean", "ny", "j_centre"},
         "xpad40": {"variant", "n_line", "nx", "j_centre"}}
#: Keys a variant may NOT move: the physics, the cells, the run length.
HELD = ("n_sub", "n_strip", "n_ref", "n_air", "n_top", "eps_r", "cell", "dt",
        "x_first", "x_last", "n_stations", "warm", "acc")


def _cfg(name):
    """The cfg a variant run builds -- through the real build_cfg()."""
    return run_pulse.build_cfg(run_pulse.ARM_PML, frozen=BOXES[name])


# 1 ------------------------------------------------------------------ SHAPE
def test_shape_identities_and_expected_shape():
    for name in NAMES:
        box = BOXES[name]
        got = (box["nx"], box["ny"], box["nz"])
        assert got == SHAPE[name], (name, got, SHAPE[name])
        assert box["nx"] == box["n_pml"] + box["n_ref"] + box["n_line"], name
        assert box["ny"] == (2 * box["n_pml"] + box["n_strip"]
                             + 2 * box["n_clean"]), name
        assert box["nz"] == box["n_sub"] + box["n_air"] + box["n_top"], name
        assert box["ix_port"] == box["n_pml"] + box["n_ref"], name
        assert (box["x_last"] - box["x_first"] + 1
                == box["n_stations"]), name
        assert run_pulse._expected_shape(_cfg(name)) == SHAPE[name], name


# 2 ------------------------------------------------------------ DIFF KEYS
def test_entries_move_exactly_the_declared_keys():
    for name in NAMES:
        box = BOXES[name]
        moved = set(k for k in set(box) | set(FROZEN)
                    if box.get(k, "<absent>") != FROZEN.get(k, "<absent>"))
        assert moved == MOVED[name], (
            name, "extra", sorted(moved - MOVED[name]),
            "missing", sorted(MOVED[name] - moved))


# 3 -------------------------------------------------------------- J_CENTRE
def test_j_centre_is_the_implied_column():
    for name in NAMES:
        box = BOXES[name]
        implied = (box["n_pml"] + box["n_clean"] + box["n_strip"] // 2)
        assert box["j_centre"] == implied, (name, box["j_centre"], implied)
        assert box["j_centre"] == J_CENTRE[name], (name, box["j_centre"])


# 4 ------------------------------------------------------------ HELD KEYS
def test_held_keys_are_the_frozen_ones():
    for name in NAMES:
        for key in HELD:
            assert BOXES[name][key] == FROZEN[key], (name, key,
                                                    BOXES[name][key])
        assert "j_centre" not in FROZEN, "the frozen copy must not carry it"


# 4b --------------------------------------------------------------- CELLS
def test_declared_cell_count_is_nx_times_ny_times_nz():
    """The cells a run table quotes must BE the product of the three counts."""
    for name in NAMES:
        box = BOXES[name]
        assert box["nx"] * box["ny"] * box["nz"] == CELLS[name], (
            name, box["nx"] * box["ny"] * box["nz"], CELLS[name])
        assert box["nx"] * box["ny"] * box["nz"] == (
            SHAPE[name][0] * SHAPE[name][1] * SHAPE[name][2]), name
    assert FROZEN["nx"] * FROZEN["ny"] * FROZEN["nz"] == 871200


# 5 ------------------------------------------------------------ Y-SYMMETRY
def test_strip_is_centred_and_the_sides_are_symmetric():
    for name in NAMES:
        box = BOXES[name]
        below = box["j_centre"] - box["n_strip"] // 2 - box["n_clean"]
        above = (box["ny"] - (box["j_centre"] + box["n_strip"] // 2
                              + box["n_clean"]))
        assert below == box["n_pml"], (name, "ymin side", below)
        assert above == box["n_pml"], (name, "ymax side", above)


# 6 ---------------------------------------------------------- GATE ACCEPTS
def test_check_mesh_variant_accepts_every_declared_entry():
    for name in NAMES:
        shape = run_pulse.check_mesh_variant(_cfg(name), BOXES[name])
        assert shape == SHAPE[name], (name, shape)
        assert shape == (BOXES[name]["nx"], BOXES[name]["ny"],
                         BOXES[name]["nz"]), name


# 7 -------------------------------------------------------- FROZEN UNCHANGED
def test_the_frozen_box_still_passes_and_is_still_refused_when_doctored():
    cfg = run_pulse.build_cfg(run_pulse.ARM_PML, frozen=FROZEN)
    assert run_pulse.check_mesh(cfg) == (run_pulse.NX, run_pulse.NY,
                                         run_pulse.NZ)
    doctored = dict(FROZEN, nx=run_pulse.NX + 1)
    with pytest.raises(ValueError):
        run_pulse.check_mesh(
            run_pulse.build_cfg(run_pulse.ARM_PML, frozen=doctored))
    # and the variant gate does not admit the frozen box at all
    with pytest.raises(ValueError):
        run_pulse.check_mesh_variant(cfg, FROZEN)


# 8 ------------------------------------------------- DOCTORED ENTRIES REFUSED
def test_a_doctored_ix_port_is_refused(monkeypatch):
    """The exact error the corrected table fixes: n_pml 12 with ix_port 7."""
    doctored = dict(BOXES["pml12"], ix_port=7)
    monkeypatch.setitem(run_pulse.VARIANT_BOXES, "pml12", doctored)
    with pytest.raises(ValueError):
        run_pulse.check_mesh_variant(_cfg("pml12"), doctored)


def test_a_stale_ny_is_refused(monkeypatch):
    doctored = dict(BOXES["pml12"], ny=60)
    monkeypatch.setitem(run_pulse.VARIANT_BOXES, "pml12", doctored)
    with pytest.raises(ValueError):
        run_pulse.check_mesh_variant(_cfg("pml12"), doctored)


def test_an_undeclared_variant_name_is_refused():
    for bad in ("nope", "", None, 12):
        with pytest.raises(ValueError):
            run_pulse.check_mesh_variant(_cfg("pml12"),
                                         dict(BOXES["pml12"], variant=bad))


def test_a_doctored_j_centre_is_refused(monkeypatch):
    """The sixth identity: j_centre must be n_pml + n_clean + n_strip//2.

    Previously a known gap, pinned as a passing test: a doctored column
    cleared check_mesh_variant() and was caught only by run_arm()'s own
    j_centre refusal, which needs a solve.  The identity is now checked
    here, so a doctored column costs a test run instead of a full solve.
    """
    doctored = dict(BOXES["pml12"], j_centre=30)
    monkeypatch.setitem(run_pulse.VARIANT_BOXES, "pml12", doctored)
    with pytest.raises(ValueError):
        run_pulse.check_mesh_variant(_cfg("pml12"), doctored)
    # BOXES aliases run_pulse.VARIANT_BOXES, so undo first: otherwise this
    # loop re-feeds the doctored box into the gate and raises again.
    monkeypatch.undo()
    # the identity is not a blanket refusal: the declared entries still pass
    for name in NAMES:
        assert run_pulse.check_mesh_variant(_cfg(name), BOXES[name]) == (
            SHAPE[name])


# 9 -------------------------------------------------------------- NO ALIASING
def test_entries_are_copies_not_aliases():
    assert len(set(id(BOXES[n]) for n in NAMES)) == len(NAMES)
    for name in NAMES:
        assert BOXES[name] is not FROZEN, name
        copy = dict(BOXES[name])
        copy["nx"] = 1
        copy["variant"] = "scribbled"
        assert BOXES[name]["nx"] == SHAPE[name][0], name
        assert BOXES[name]["variant"] == name, name
        assert FROZEN["nx"] == run_pulse.NX, name

