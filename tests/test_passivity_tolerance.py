"""The passivity gate's tolerance: one number, one derivation, one home.

``PASSIVITY_TOL`` was 4.0e-9 -- the float64 roundoff of ``|S11|^2 + |S21|^2``
plus the 9-decimal copy a reader might re-sum from the file.  A gate set there
can only fire on float dust: a 1% excess of |S21| already moves the sum by
2e-2, four orders of magnitude above it, so it passed every pair whose error
was percent-level -- the only size of error it exists to catch.  The tolerance
is now tied to a NAMED error, the two-wave |S11| residual: the sum squares two
moduli, and a modulus with relative error r puts 2r on its square, so
``PASSIVITY_TOL = 2 * 0.138 = 0.276``.

This file is the ONE place that value is written down.  The sibling tests read
``run_build_A.PASSIVITY_TOL`` rather than carrying a second copy, so a future
change of the derivation cannot leave an assertion behind asserting a number
the writer no longer uses.

The numbers below are literals on purpose.  Arm D's published pair is pinned at
its real sum, so a change that let the gate pass a DIFFERENT pair cannot also
make this file pass.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest


def _load_run_build_a():
    """Import ``evidence/termination/run_build_A.py`` as a module."""
    evidence = Path(__file__).resolve().parents[1] / "evidence" / "termination"
    if str(evidence) not in sys.path:
        sys.path.insert(0, str(evidence))
    import run_build_A

    return run_build_A


#: The netlists the ``STRUCTURES`` rows name (``run_build_A.py:724-725`` and
#: ``:789-790``).  Built from this file's location, not from the rows, so the
#: "not an override" case cannot be satisfied by a row that moved.
NETLISTS = Path(__file__).resolve().parents[1] / "evidence" / "termination" \
    / "netlists"


def test_the_tolerance_is_twice_the_largest_documented_s11_residual():
    run_build_A = _load_run_build_a()
    # 13.8% is the largest of the three residuals the s11 validation_reason
    # records (5.5% n=64/20mm, 7.6% n=54/100ohm, 13.8% n=79/30mm).
    assert run_build_A.S11_TWO_WAVE_REL_ERR_MAX == 0.138
    # Literal, not 2.0 * the constant: the value has to be checkable without
    # re-running the derivation it is meant to pin.
    assert run_build_A.PASSIVITY_TOL == 0.276


def test_arm_d_published_pair_sums_to_its_real_value_and_passes():
    run_build_A = _load_run_build_a()
    record = run_build_A.passivity_guard(0.8559564, 0.636123440)

    # The published sum is 1.137314464146: inside 1 + 0.276, outside 1.0.  It
    # used to be flagged, which is the defect this tolerance change fixes -- a
    # physically passive load graded non-passive on a gate that could not tell
    # 13% of estimator scatter from a violation.
    assert record["status"] is None
    # 1e-7, not exact: the two magnitudes above are the 7- and 9-decimal copies
    # this artefact prints, so re-summing them lands 7.5e-8 low.  Pinning the
    # published literal at float noise would be asserting the copy, not the sum.
    assert abs(record["power_sum"] - 1.137314464146) < 1e-7
    assert record["tolerance"] == 0.276
    assert "passive-coherent" in record["verdict"]


def test_a_pair_over_the_tolerance_is_still_flagged():
    run_build_A = _load_run_build_a()
    # 1.00 + 0.49 = 1.49: a real violation, not scatter.
    record = run_build_A.passivity_guard(1.0, 0.7)

    assert record["status"] == "FAIL_PASSIVITY"
    assert record["power_sum"] == pytest.approx(1.49)
    assert "not passive" in record["verdict"]


def test_an_absent_magnitude_is_not_evaluated_rather_than_passed():
    run_build_A = _load_run_build_a()
    record = run_build_A.passivity_guard(0.5, None)

    assert record["status"] is None
    assert record["power_sum"] is None
    assert "not evaluated" in record["verdict"]


def test_every_branch_names_its_tolerance_and_its_magnitude():
    run_build_A = _load_run_build_a()
    evaluated = run_build_A.passivity_guard(0.8559564, 0.636123440)
    unevaluable = run_build_A.passivity_guard(0.5, None)
    skipped = run_build_A.passivity_record(
        0.5, None, {"measured": False, "unmeasured_reason": "no cut plane"})

    for record in (evaluated, unevaluable, skipped):
        for key in ("tolerance_basis", "s11_magnitude_basis"):
            value = record[key]
            assert isinstance(value, str) and value.strip(), (key, record)
        assert record["tolerance"] == 0.276

    # The identity of the magnitude is the s11 block's own wording, quoted: a
    # reader of the passivity record must not have to guess which |S11| was
    # squared.
    assert unevaluable["s11_magnitude_basis"] == (
        "modulus of B/A from fit_beta(n_wave=2), referred to z=0, "
        "plane-invariant at alpha=0, not de-embedded.")
    # The derivation, not just the number: 2 x the largest residual.
    assert "13.8%" in unevaluable["tolerance_basis"]
    # Identical key sets, so a reader never has to guess which branch wrote it.
    assert set(evaluated) == set(unevaluable) == set(skipped)


def test_a_netlist_the_arm_does_not_own_is_recorded_as_an_override():
    run_build_A = _load_run_build_a()
    record = run_build_A.netlist_override_record("D", "load_stub.json")

    assert record["netlist_override"] is True
    # The path is the caller's own string, unrewritten: the record has to show
    # what was asked for, not a normalised form of it.
    assert record["netlist_path"] == "load_stub.json"
    assert Path(record["netlist_default_path"]).name == "load_diode.json"


def test_the_arms_own_netlist_is_not_an_override():
    run_build_A = _load_run_build_a()
    owned = NETLISTS / "load_diode.json"
    # The row must name this file, or the False below is pinned against a
    # fantasy: D's termination IS this document.
    assert Path(run_build_A.STRUCTURES["D"]["netlist"]).resolve() == \
        owned.resolve()

    record = run_build_A.netlist_override_record("D", str(owned))

    assert record["netlist_override"] is False
    assert record["netlist_path"] == str(owned)


def test_no_netlist_typed_is_not_an_override():
    run_build_A = _load_run_build_a()
    record = run_build_A.netlist_override_record("D", None)

    # D's own document is FILLED IN later (run_build_A.py:3710-3711).  Running
    # the arm's default is not a deviation from the arm, which is why the
    # record is computed before that fill rather than after it.
    assert record["netlist_override"] is False
    assert record["netlist_path"] is None
    assert Path(record["netlist_default_path"]).name == "load_diode.json"


def test_a_structure_with_no_netlist_cannot_own_one():
    run_build_A = _load_run_build_a()
    assert run_build_A.STRUCTURES["A"].get("netlist") is None

    record = run_build_A.netlist_override_record(
        "A", str(NETLISTS / "load_diode.json"))

    # There is no document the path could be, so any netlist here is an
    # override -- the arm simulated with a termination it does not declare.
    assert record["netlist_override"] is True
    assert record["netlist_default_path"] is None
