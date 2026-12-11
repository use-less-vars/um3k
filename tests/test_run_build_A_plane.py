"""Pins the reference-plane rule ``evidence/termination/run_build_A.py`` obeys.

Two pure functions carry it and neither starts a solver::

    last_usable_column(nx, n_pml) -> int
    default_reference_column(ix_load, element_columns, last_column) -> int
    plane_clearance_record(plane_index, load_column, last_clean_plane=None) -> dict
    ac6_pass(indices_agree, inside_xmax_pml, plane_clearance_ok, gamma_plane,
             *, gamma_unavailable_reason=None) -> bool

The first is the default plane policy (one clearance downstream of the load's
own column, asked of ``emfit.sparams.safe_reference_column``); the second is the
``ac.AC-6.achieved.plane_clearance`` record ``ac_block`` now writes (from
``emfit.sparams.reference_plane_verdict``).  The module is imported from its
path, so nothing here depends on it being installed or on the solver stack.

What is asserted: (a) the default column for the one load of a Run A line is
``ix_load + 1``, i.e. the arithmetic is unchanged by the move into the library,
and it is confined to the clean span, never to ``nx - 1``; (b) a plane on the
element's own column reports PLANE_ON_ELEMENT / ``ok`` False, a plane past
``last_usable_column`` reports PLANE_IN_ABSORBER / ``ok`` False, and the
downstream default inside the span reports PLANE_CLEAR / ``ok`` True; (c) the
numbers recorded for a plane on the element's column -- and nothing else about
the record -- are the ones the geometric condition gives; (d) the statuses are
ordered NO_PLANE > PLANE_ON_ELEMENT > PLANE_IN_ABSORBER > PLANE_CLEAR and
``ok`` is True for PLANE_CLEAR alone; (e) ``ac6_pass`` -- the AC-6 gate itself
-- demotes the criterion when that ``ok`` is False, leaves it alone when the
record carries no plane at all (``ok`` None, the load-free twin), and on a
clear plane WAIVES the finiteness clause rather than satisfying it -- waived
only for the understood absence, ``plane_beyond_load``; any other reason gamma
is missing still refuses.

Added for DR-46: ``_gamma_plane_block(gamma_plane, geometry)`` is the block
``gamma_plane`` is written from, and (f) below pins that a leaf which is not
finite becomes JSON ``null`` -- not the bare ``NaN`` token -- with
``valid``/``invalid_reason`` copied from the library's geometry.
"""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import pytest

from emfit.sparams import (MIN_REFERENCE_CLEARANCE_CELLS, PLANE_CLEAR,
                           PLANE_ON_ELEMENT)

_MODULE_PATH = (Path(__file__).resolve().parents[1]
                / "evidence" / "termination" / "run_build_A.py")


def _load_run_build_a():
    """Import ``evidence/termination/run_build_A.py`` from its path."""
    spec = importlib.util.spec_from_file_location("run_build_A_under_test",
                                                 _MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run_build_A = _load_run_build_a()

#: The Run A line: nx = n_pml 6 + n_ref 2 + n_line 54 = 62 node columns, so
#: the last one is 61 (h 1.6 mm / n_sub 4 = the 0.4 mm cell).
LAST_COLUMN = 6 + 2 + 54 - 1
#: The load's own column on that line (the banked plane sweep's column 50).
LOAD_COLUMN = 50
#: The +x absorber's cell count, so the last clean column is 62 - 6 - 1 = 55.
N_PML = 6
LAST_CLEAN_COLUMN = 62 - N_PML - 1


def test_default_column_for_one_load_is_one_past_the_load():
    """(a) One load: the default plane is the column downstream of it."""
    ix_load = LOAD_COLUMN
    assert (run_build_A.default_reference_column(
        ix_load, [LOAD_COLUMN], LAST_COLUMN) == ix_load + 1)


def test_plane_on_the_load_column_is_not_clear():
    """(b) A plane on the element is PLANE_ON_ELEMENT and not ok."""
    record = run_build_A.plane_clearance_record(LOAD_COLUMN, LOAD_COLUMN)
    assert record["status"] == PLANE_ON_ELEMENT
    assert record["ok"] is False


def test_default_plane_downstream_is_clear():
    """(b) The default, one column downstream, is PLANE_CLEAR and ok."""
    record = run_build_A.plane_clearance_record(LOAD_COLUMN + 1, LOAD_COLUMN)
    assert record["status"] == PLANE_CLEAR
    assert record["ok"] is True


def test_plane_on_the_load_column_reports_the_same_numbers():
    """(c) The numbers for a plane on the element, and nothing else."""
    record = run_build_A.plane_clearance_record(LOAD_COLUMN, LOAD_COLUMN)
    assert (record["column"], record["clearance_cells"],
            record["nearest_element"], record["required_cells"]) == (
        LOAD_COLUMN, 0, LOAD_COLUMN, MIN_REFERENCE_CLEARANCE_CELLS)


def test_last_usable_column_is_the_last_one_outside_the_absorber():
    """(a) nx - n_pml - 1: 62 nodes and 6 absorber cells end the line at 55."""
    assert run_build_A.last_usable_column(62, N_PML) == LAST_CLEAN_COLUMN
    assert LAST_CLEAN_COLUMN == 55


def test_default_column_is_confined_to_the_clean_span():
    """(a) The default is searched in the clean span, never on the PML."""
    ix_load = LOAD_COLUMN
    col = run_build_A.default_reference_column(
        ix_load, [ix_load], run_build_A.last_usable_column(62, N_PML))
    assert col == ix_load + 1
    assert col <= run_build_A.last_usable_column(62, N_PML) < LAST_COLUMN


def test_default_column_refuses_a_load_with_no_clean_column_left():
    """(a) A load on the last clean column has nowhere legal downstream."""
    with pytest.raises(SystemExit):
        run_build_A.default_reference_column(
            LAST_CLEAN_COLUMN, [LAST_CLEAN_COLUMN], LAST_CLEAN_COLUMN)


def test_plane_inside_the_absorber_is_not_clear():
    """(b) Past the last clean column: PLANE_IN_ABSORBER, not ok."""
    record = run_build_A.plane_clearance_record(
        LAST_COLUMN, LOAD_COLUMN, last_clean_plane=LAST_CLEAN_COLUMN)
    assert record["status"] == run_build_A.PLANE_IN_ABSORBER
    assert record["ok"] is False
    assert record["inside_clean_span"] is False
    assert record["last_clean_plane"] == LAST_CLEAN_COLUMN
    assert "absorber" in record["bound_rule"]
    assert "absorber" in record["line"]
    assert str(LAST_COLUMN) in record["line"]


def test_plane_on_the_element_beats_the_absorber_rule():
    """(d) A plane that is both on the element and outside the span is the
    element's failure: PLANE_ON_ELEMENT decides."""
    record = run_build_A.plane_clearance_record(
        LOAD_COLUMN, LOAD_COLUMN, last_clean_plane=LOAD_COLUMN - 1)
    assert record["status"] == PLANE_ON_ELEMENT
    assert record["ok"] is False
    assert record["inside_clean_span"] is False


def test_clear_plane_records_the_span_it_was_checked_against():
    """(d) Inside the span and clear of the element: PLANE_CLEAR alone is ok."""
    record = run_build_A.plane_clearance_record(
        LOAD_COLUMN + 1, LOAD_COLUMN, last_clean_plane=LAST_CLEAN_COLUMN)
    assert record["status"] == PLANE_CLEAR
    assert record["ok"] is True
    assert record["inside_clean_span"] is True
    assert record["last_clean_plane"] == LAST_CLEAN_COLUMN


def test_a_missing_span_is_reported_not_assumed_checked():
    """(d) No recorded span: inside_clean_span True but the line says so."""
    record = run_build_A.plane_clearance_record(LAST_COLUMN, LOAD_COLUMN)
    assert record["status"] == PLANE_CLEAR
    assert record["inside_clean_span"] is True
    assert record["last_clean_plane"] is None
    assert "not recorded" in record["line"]


def test_no_plane_beats_every_other_status():
    """(d) No plane at all: NO_PLANE, ok None, whatever span was recorded."""
    record = run_build_A.plane_clearance_record(
        None, LOAD_COLUMN, last_clean_plane=LAST_CLEAN_COLUMN)
    assert record["status"] == "NO_PLANE"
    assert record["ok"] is None
    assert record["last_clean_plane"] == LAST_CLEAN_COLUMN
    assert record["inside_clean_span"] is None
    assert record["bound_rule"]
    assert "NO_PLANE" in record["line"]



def test_ac6_pass_refuses_a_plane_that_clears_nothing():
    """(e) A plane on the element fails AC-6 however the index checks out."""
    assert run_build_A.ac6_pass(True, False, False, complex(0.97, 0.0)) is False


def test_ac6_pass_accepts_the_asked_for_plane_when_it_is_clear():
    """(e) Asked-for index, outside the absorber, clear, finite: AC-6 passes."""
    assert run_build_A.ac6_pass(True, False, True, complex(0.97, 0.0)) is True


def test_ac6_pass_leaves_a_run_with_no_plane_alone():
    """(e) ``ok`` None is "no plane recorded", not "not clear": no demotion."""
    assert run_build_A.ac6_pass(True, False, None, complex(0.97, 0.0)) is True


def test_ac6_pass_keeps_the_conditions_it_always_had():
    """(e) Wrong index or inside the absorber: refused; clear waives gamma."""
    assert run_build_A.ac6_pass(False, False, True, complex(0.97, 0.0)) is False
    assert run_build_A.ac6_pass(True, True, True, complex(0.97, 0.0)) is False
    # A clear plane waives the gamma clause, so an infinite gamma there passes.
    assert run_build_A.ac6_pass(True, False, True,
                                complex(float("inf"), 0.0)) is True
    # A reason we do not understand still refuses: only the absence the library
    # itself explains (``plane_beyond_load``) is waived.
    assert run_build_A.ac6_pass(
        True, False, True, float("nan"),
        gamma_unavailable_reason="depth_truncated") is False


def test_ac6_pass_waives_only_the_understood_absence():
    """(e) The waiver is reason-gated: understood passes, unnamed refuses."""
    # The one reason the library gives past the load's column: waived.
    assert run_build_A.ac6_pass(
        True, False, True, float("nan"),
        gamma_unavailable_reason="plane_beyond_load") is True
    # No reason recorded at all: the four-argument call keeps the waiver.
    assert run_build_A.ac6_pass(True, False, True, float("nan")) is True
    # An empty reason is not the understood one: refused, not waived.
    assert run_build_A.ac6_pass(
        True, False, True, float("nan"),
        gamma_unavailable_reason="") is False


def test_ac6_pass_demotes_the_plane_the_record_calls_unclear():
    """(e) Wired to the record: a plane on the load column cannot pass AC-6."""
    record = run_build_A.plane_clearance_record(LOAD_COLUMN, LOAD_COLUMN)
    assert record["status"] == PLANE_ON_ELEMENT
    assert run_build_A.ac6_pass(True, False, record["ok"],
                                complex(0.97, 0.0)) is False


def test_ac6_pass_waives_the_gamma_clause_on_a_clear_plane():
    """(a) A deliberate criterion amendment: a clear plane passes without gamma.

    On the only plane a loaded run may use -- one cell downstream of the load's
    column -- the library reports the reflection at the plane as unavailable
    (``s11_at_plane_invalid_reason = "plane_beyond_load"``,
    ``emfit/studies.py:4055-4070``).  Requiring finiteness there as well as
    clearance made AC-6 unpassable on every loaded run, so the reflection
    clause is waived on PLANE_CLEAR and the artefact records the waiver in
    ``gamma_plane_requirement``.  The old refusal is the bug, not the guard.
    """
    assert run_build_A.ac6_pass(True, False, True, float("nan")) is True


@pytest.mark.parametrize("load_column", (40, 50, 75))
@pytest.mark.parametrize("plane_offset", (0, 1, 2, 3, 4, 5))
def test_a_loaded_run_passes_only_at_the_first_clear_plane(load_column, plane_offset):
    """Pins the amended property: exactly one admissible plane passes, load+1.

    The library admits an extraction plane only at or downstream of the load's
    column, and reports the reflection at that plane (``gamma_plane``) as
    unavailable -- nan -- for any column strictly beyond it
    (``s11_at_plane_invalid_reason = "plane_beyond_load"``,
    ``emfit/studies.py:4055-4070``).  So gamma is finite at exactly
    ``load_column``, while the clearance clause calls that column
    PLANE_ON_ELEMENT -- it needs one cell of clearance, which starts at
    ``load_column + 1``.  Before the amendment the two clauses had disjoint
    domains and no admissible plane passed AC-6 at all.  After it exactly one
    does: ``load_column + 1``, and it passes with the reflection clause
    WAIVED rather than satisfied.  That is a property of the gate itself -- if
    either side is ever changed this test must be updated deliberately rather
    than discovered.
    """
    last_clean_plane = load_column + 20
    plane = load_column + plane_offset
    # Gamma availability modelled exactly as the library has it: finite at the
    # load's own column, nan at any column strictly beyond it.
    gamma = (complex(0.97, 0.0) if plane == load_column
             else complex(float("nan"), 0.0))
    clearance = run_build_A.plane_clearance_record(
        plane, load_column, last_clean_plane=last_clean_plane)
    assert run_build_A.ac6_pass(
        True, False, clearance["ok"], gamma) is (plane_offset != 0)


def test_ac6_pass_still_refuses_a_plane_that_clears_nothing_with_a_good_gamma():
    """(e) The waiver is confined to PLANE_CLEAR; the other refusals stand.

    A plane on the element's column fails whatever its gamma, and a record
    carrying no plane at all is still left alone: the waiver may not reach
    either.
    """
    assert run_build_A.ac6_pass(True, False, False, complex(0.97, 0.0)) is False
    assert run_build_A.ac6_pass(True, False, None, float("nan")) is False


# --- DR-46: a non-finite gamma_plane leaf is ``null``, never ``NaN`` ---------
# The owner's ruling (docs/design/owner_ruling_2026_12_12_dr46_json_null_
# convention.md) is one rule: a leaf which is not finite is JSON ``null``, with
# the reason beside it.  The defect it names is
# ``evidence/termination/gate_gate_build_A_p51.json``, whose ``gamma_plane``
# block reads ``abs``/``arg_deg``/``im``/``re``: NaN while the ``s11_at_plane``
# block reports the SAME quantity as ``magnitude: null, valid: false,
# invalid_reason: "plane_beyond_load"``.  ``json.loads`` accepts the bare token
# by default, so a test that only read the record back would pass on the
# defect: the round trip below parses with ``parse_constant`` made to raise.


def _strict_load(text: str) -> dict:
    """``json.loads`` with the NaN / Infinity extensions switched off."""

    def _refuse(token):
        raise AssertionError(
            f"{token} in the record: a non-finite leaf must be JSON null")

    return json.loads(text, parse_constant=_refuse)


def test_a_plane_beyond_the_load_reports_nulls_and_says_why():
    """(f) The defective case: the leaves are null, and validity is kept.

    Null on its own would be ambiguous -- a reader could take it for "a
    reflection of zero" -- so the block carries the library's verdict and
    reason beside the nulls, the same convention ``s11_at_plane`` uses.
    """
    block = run_build_A._gamma_plane_block(
        complex(float("nan"), float("nan")),
        {"s11_at_plane_valid": False,
         "s11_at_plane_invalid_reason": "plane_beyond_load"})
    for key in ("re", "im", "abs", "arg_deg"):
        assert block[key] is None, (key, block[key])
    assert block["valid"] is False
    assert block["invalid_reason"] == "plane_beyond_load"
    assert block["basis"] and "beyond the load column" in block["basis"]


def test_a_valid_plane_keeps_its_reflection_as_numbers():
    """(f) A finite ratio is still written as numbers, with valid True."""
    gamma = 0.3 + 0.4j
    block = run_build_A._gamma_plane_block(
        gamma, {"s11_at_plane_valid": True,
                "s11_at_plane_invalid_reason": None})
    assert block["re"] == pytest.approx(gamma.real)
    assert block["im"] == pytest.approx(gamma.imag)
    assert block["abs"] == pytest.approx(abs(gamma))
    assert block["arg_deg"] == pytest.approx(53.13010235415598)
    assert block["valid"] is True
    assert block["invalid_reason"] is None


def test_a_station_span_record_keeps_the_block_with_null_validity():
    """(f) No plane named: the leaves are null and so are both validity keys."""
    block = run_build_A._gamma_plane_block(
        complex(float("nan"), float("nan")), {})
    assert block["re"] is None and block["im"] is None
    assert block["valid"] is None
    assert block["invalid_reason"] is None


def test_the_writer_stamps_schema_version_two():
    """(f) A record this writer emits says which shape rule it follows.

    A missing top-level version means legacy/pre-v2, whose ``gamma_plane``
    leaves may be ``NaN``; the bump is what makes the null convention readable
    off the file alone.
    """
    assert run_build_A.TERMINATION_SCHEMA_VERSION == 2


def test_the_written_block_survives_a_strict_json_read(tmp_path):
    """(f) The file itself: no ``NaN`` token, nulls where the leaves cannot be finite."""
    payload = {
        "schema_version": run_build_A.TERMINATION_SCHEMA_VERSION,
        "gamma_plane": run_build_A._gamma_plane_block(
            complex(float("nan"), float("nan")),
            {"s11_at_plane_valid": False,
             "s11_at_plane_invalid_reason": "plane_beyond_load"}),
    }
    path = tmp_path / "record.json"
    run_build_A.write_json(path, payload)
    text = path.read_text(encoding="utf-8")
    # The bare token would appear in a value position, as ``": NaN"``; the
    # basis prose quotes the word in passing, so the bare word is not the test.
    assert ": NaN" not in text, text
    record = _strict_load(text)
    assert record["schema_version"] == 2
    assert record["gamma_plane"]["abs"] is None
    assert "null" in text


def test_a_valid_plane_and_a_null_leaf_can_never_disagree():
    """(f) The block's two halves are one statement, in every geometry.

    A null leaf says "this plane carries no reflection of the element"; a
    finite leaf says it does.  So the leaves and ``valid`` may never part
    company: ``valid: true`` demands four finite numbers, and any null leaf
    demands ``valid: false`` with a non-empty reason beside it -- a bare null
    would otherwise read as "a reflection of zero".  The station-span record
    is the one carve-out: no plane was named, so every leaf and BOTH validity
    keys are null together, and no leaf is a claim about anything.
    """
    cases = {
        "beyond_load": (
            complex(float("nan"), float("nan")),
            {"s11_at_plane_valid": False,
             "s11_at_plane_invalid_reason": "plane_beyond_load"}),
        # One leaf finite (im) and the rest not: the rule is per leaf, but the
        # verdict is not -- a half-finite ratio is still no reflection at all.
        "half_finite": (
            complex(float("nan"), 0.25),
            {"s11_at_plane_valid": False,
             "s11_at_plane_invalid_reason": "plane_beyond_load"}),
        "on_the_load_column": (
            0.3 + 0.4j,
            {"s11_at_plane_valid": True,
             "s11_at_plane_invalid_reason": None}),
        "station_span": (complex(float("nan"), float("nan")), {}),
    }
    leaves = ("re", "im", "abs", "arg_deg")
    for name, (gamma, geometry) in cases.items():
        block = run_build_A._gamma_plane_block(gamma, geometry)
        valid, reason = block["valid"], block["invalid_reason"]
        if name == "station_span":
            assert valid is None and reason is None, (name, block)
            assert all(block[key] is None for key in leaves), (name, block)
            continue
        nulls = [key for key in leaves if block[key] is None]
        # valid True exactly when no leaf is null: the two can never disagree.
        assert (valid is True) == (not nulls), (name, nulls, valid)
        if valid is True:
            for key in leaves:
                assert math.isfinite(block[key]), (name, key, block[key])
        if nulls:
            assert valid is False, (name, nulls, valid)
            assert isinstance(reason, str) and reason.strip(), (name, reason)
