"""Pins AC-3/AC-5 against an UNMEASURED |S21| (DR-43, defect D-1).

``ac_block`` quotes a |S21| in AC-3 and AC-5.  A record with no cut plane
carries the station-span ratio there (``emfit/studies.py:4137-4153``), which is
"not an S21 on one cross-section, so it is NOT publishable (DR-43)" -- the same
decision that makes ``published_s21_block`` write ``s21.*`` as None and
``passivity_record`` write NOT_ASSESSABLE.  Before this file, AC-3/AC-5 were the
two criteria that still published ``abs(res.s21)`` unconditionally: the banked
probe artefact records ``ac.AC-3.achieved.s21_abs = 1.0245790898163003`` and the
same value in AC-5, a number no estimator produced, with AC-3 reading a hard
``pass: false`` for a measurement that was never taken.

Both branches are pinned here: the unmeasured one (nulls and NOT_ASSESSABLE) and
the measured one (numbers and booleans exactly as before).  The assertions are
behavioural -- ``ac_block`` is called on a record built here -- and the numbers
are literals, so a silent change of shape fails.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


def _load_run_build_a():
    """Import ``evidence/termination/run_build_A.py`` as a module."""
    evidence = Path(__file__).resolve().parents[1] / "evidence" / "termination"
    if str(evidence) not in sys.path:
        sys.path.insert(0, str(evidence))
    import run_build_A

    return run_build_A


#: The station-span ratio the banked no-cut-plane artefact carries in
#: ``ac.AC-3.achieved.s21_abs``.  No criterion may publish it.
STATION_SPAN_RATIO = 1.0245790898163003


def _record(**overrides):
    """A minimal Run-A record: what ``ac_block`` reads, and nothing else."""
    base = dict(
        s21=1.0 + 0.0j,
        s21_raw=1.0 + 0.0j,
        gamma_port=1.5e-4 + 0.0j,
        gamma_plane=2.0e-4 + 0.0j,
        s21_plane_index=52,
        s21_planes=(20.0e-3, 30.0e-3),
        s21_provenance="cut_plane@20.400mm",
        s21_unmeasured_reason=None,
        geometry={
            "loads": [{"ohm": 50.0}],
            "cell": 5.0e-4,
            "nx": 62,
            "n_pml": 3,
            "s21_plane_requested": 52,
        },
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _ac(**overrides):
    """``ac_block`` on a record; ``s11=`` sets the port reflection |S11|."""
    s11 = overrides.pop("s11", None)
    if s11 is not None:
        overrides["gamma_port"] = s11
    run_build_A = _load_run_build_a()
    return run_build_A.ac_block(
        _record(**overrides),
        load_mm=20.0,
        load_ohm=50.0,
        peak_mb=297.82,
        wall_s=12.0,
    )


# --- Case 1: no cut plane named -> nothing to quote -----------------------

#: Arm C's measured |S11|: 700x the 1.0e-3 bar, so AC-3's |S11| half fails
#: outright no matter what |S21| would have read.
ARM_C_S11 = 0.7012891261458155


def test_unmeasured_s21_with_a_passing_s11_is_unknown():
    """|S11| passes, |S21| has no number -> the conjunction is UNKNOWN."""
    ac = _ac(s21=STATION_SPAN_RATIO + 0.0j, s21_provenance=None)
    ac3 = ac["AC-3"]

    assert ac3["achieved"]["s21_abs"] is None
    assert ac3["achieved"]["s21_abs_minus_one"] is None
    assert ac3["pass"] is None, (
        "with the |S11| half passing, the verdict depends on the unmeasured "
        "half, so it is unknown -- null, not false and not true")
    assert "NOT_ASSESSABLE" in ac3["status"]
    assert "station-span" in ac3["status"]
    assert "DR-43" in ac3["status"]


def test_unmeasured_s21_with_a_failing_s11_is_false_not_null():
    """Kleene AND: the |S11| half fails, so AC-3 is FALSE regardless of |S21|."""
    ac = _ac(s21=STATION_SPAN_RATIO + 0.0j, s11=ARM_C_S11 + 0.0j,
             s21_provenance=None)
    ac3 = ac["AC-3"]

    assert ac3["achieved"]["s11_abs"] == ARM_C_S11
    assert ac3["achieved"]["s21_abs"] is None
    assert ac3["pass"] is False, (
        "a failure already measured must not be laundered into 'unknown' by an "
        "unmeasured |S21|: false AND unknown is false")
    assert "regardless of |S21|" in ac3["status"]
    assert "not met" in ac3["status"]
    assert "0.701289" in ac3["status"], "the status must quote the |S11| read"
    assert "1.0e-3" in ac3["status"], "the status must quote the bar"
    assert "pass`` is false, not null" in ac3["status"]


def test_unmeasured_ac3_still_reports_the_s11_it_did_measure():
    ac = _ac(s21=STATION_SPAN_RATIO + 0.0j, s21_provenance=None)
    achieved = ac["AC-3"]["achieved"]

    assert achieved["s11_abs"] == 1.5e-4
    assert achieved["s11_bar"] == 1.0e-3
    assert achieved["s21_bar"] == 1.0e-3
    assert "0.00015" in ac["AC-3"]["status"], (
        "the status must record what |S11| alone read (1.5e-4 as `:.6g`)")


def test_unmeasured_ac5_publishes_no_s21_and_no_tripwire_headroom():
    ac = _ac(s21=STATION_SPAN_RATIO + 0.0j, s21_provenance=None)
    ac5 = ac["AC-5"]

    assert ac5["achieved"]["s21_abs"] is None
    assert ac5["achieved"]["headroom_below_tripwire"] is None
    assert ac5["achieved"]["tripwire"] == 1.0 + 1e-5
    assert ac5["pass"] is None
    assert ac5["pass_scope"] == "magnitude half only"
    assert "NOT_ASSESSABLE" in ac5["status"]
    assert "must not be read as AC-5 closed" in ac5["status"], (
        "the seam half's prose must survive the unmeasured branch")


def test_unmeasured_ac5_stays_null_even_when_s11_fails():
    """AC-5's bar is |S21| alone, so a failed |S11| half cannot decide it."""
    ac = _ac(s21=STATION_SPAN_RATIO + 0.0j, s11=ARM_C_S11 + 0.0j,
             s21_provenance=None)
    assert ac["AC-5"]["pass"] is None


def test_the_station_span_ratio_appears_nowhere_in_either_criterion():
    ac = _ac(s21=STATION_SPAN_RATIO + 0.0j, s21_provenance=None)
    for name in ("AC-3", "AC-5"):
        assert ac[name]["achieved"]["s21_abs"] != STATION_SPAN_RATIO
        assert ac[name]["achieved"]["s21_abs"] is None


def test_the_key_set_does_not_depend_on_which_branch_wrote_it():
    ac3_keys = ["s11_abs", "s11_bar", "s21_abs", "s21_abs_minus_one", "s21_bar"]
    ac5_keys = ["headroom_below_tripwire", "s21_abs", "tripwire"]
    for overrides in ({},                                  # measured
                      {"s21_provenance": None},             # unknown
                      {"s21_provenance": None, "s11": ARM_C_S11}):  # false
        ac = _ac(**overrides)
        assert sorted(ac["AC-3"]["achieved"]) == ac3_keys
        assert sorted(ac["AC-5"]["achieved"]) == ac5_keys
        assert set(ac["AC-3"]) == {"bar", "achieved", "pass",
                                   "closable_in_run_a", "status"}
        assert set(ac["AC-5"]) == {"bar", "achieved", "pass", "pass_scope",
                                   "closable_in_run_a", "status"}


# --- Case 2: a cut plane was named -> unchanged numbers and booleans ------

def test_measured_ac3_scores_on_the_published_numbers():
    ac = _ac(s21=0.99999 + 0.0j)
    ac3 = ac["AC-3"]

    assert ac3["achieved"]["s21_abs"] == 0.99999
    assert ac3["achieved"]["s21_abs_minus_one"] == abs(0.99999 - 1.0)
    assert ac3["achieved"]["s11_abs"] == 1.5e-4
    assert ac3["pass"] is True
    assert ac3["status"] == "scored"


def test_measured_ac5_tripwire_passes_below_one():
    ac = _ac(s21=0.99999 + 0.0j)
    ac5 = ac["AC-5"]

    assert ac5["achieved"]["s21_abs"] == 0.99999
    assert ac5["achieved"]["tripwire"] == 1.0 + 1e-5
    assert ac5["achieved"]["headroom_below_tripwire"] == (1.0 + 1e-5) - 0.99999
    assert ac5["pass"] is True
    assert ac5["status"].startswith("magnitude half scored on this run")


def test_measured_but_failing_reads_false_not_null():
    ac = _ac(s21=1.1 + 0.0j)


    assert ac["AC-3"]["achieved"]["s21_abs"] == 1.1
    assert ac["AC-3"]["achieved"]["s21_abs_minus_one"] == pytest.approx(0.1)
    assert ac["AC-3"]["pass"] is False
    assert ac["AC-5"]["pass"] is False
    assert ac["AC-5"]["achieved"]["headroom_below_tripwire"] == pytest.approx(
        -0.1 + 1e-5)
