"""C5 -- settle and record-length criterion: measured, not assumed.

``docs/prereg/prereg_pulse_reflection_v6.md:750-767`` is the criterion; the
settle costs it quotes are at v6:571-575 (C5:755 and v6:876 point at "Part 1
section 6.2", which carries only the derived phase table, v6:468-494).  The
repair under test is ``docs/design/c_gate_amendments.md:238-243``: the
tolerance is frozen before the run per operating point, and the residual is an
extended-window difference, never the fit being validated.

T1  the settle rule reproduces the frozen table from the record's own envelope
    (VERIFIED-BY-RUN on ``out/pulse_pec_capture.npz``; the table is FIXED-TESTED)
T2  the settle length is a function of gain and threshold, not a lookup
T3  the residual is an extended-window difference and responds to the window
T4  the acceptance bar cannot arrive by omission, and never fails open
T5  the record in hand: printed in full, and not silently satisfied
"""

import inspect
import math
from pathlib import Path

import numpy as np
import pytest

from emfit import settle

RECORD = (Path(__file__).resolve().parents[1]
          / "tools" / "host" / "pulse-reflection" / "out" / "pulse_pec_capture.npz")

#: Frozen in the capture (``run_pulse.py``), asserted rather than assumed.
DT_FROZEN = 5.084199652082656e-13
F_PULSE_FROZEN = 5.83e9
CELLS_FROZEN = [18, 60, 120, 200]
NSTEPS_FROZEN = 3200


@pytest.fixture(scope="module")
def record():
    return settle.load_capture(str(RECORD))


def _decaying_tone(n, gain, dt, f, amp=1.0):
    """A tone whose envelope decays by ``gain`` per round trip.

    The envelope is exponential with the per-round-trip gain ``gain``, which is
    what :func:`emfit.settle.measure_gain` reads off a record; the round trip is
    the frozen one, so the synthetic carries the geometry the rule was derived
    from and no fitted quantity at all.
    """
    k = np.arange(n, dtype=float)
    env = amp * np.exp(-k * math.log(1.0 / gain) / settle.ROUND_TRIP_STEPS)
    return env * np.cos(2.0 * math.pi * f * k * dt)


# --------------------------------------------------------------------------
# T1 -- the rule reproduces the frozen table, measured from the record
# --------------------------------------------------------------------------

def test_t1_round_trip_geometry_and_frozen_table_agree():
    """The published table is self-consistent with its own geometry."""
    assert settle.ROUND_TRIP_STEPS == pytest.approx(2.0 * (440 - 7) * (1487.8 / 844.0))
    assert settle.ROUND_TRIP_STEPS == pytest.approx(1526.5815165876777)
    wanted = {60: 10525.0, 120: 18506.0, 200: 18964.0}
    for cell, steps in wanted.items():
        row = settle.FROZEN_SETTLE[cell]
        assert row["steps"] == steps
        # round trips x round-trip length == the steps column, to its printed digits
        assert row["round_trips"] * settle.ROUND_TRIP_STEPS == pytest.approx(steps, rel=2e-3)
        # and the gain really is the gain that reaches 1 % after those round trips
        assert row["gain"] ** row["round_trips"] == pytest.approx(0.01, rel=1e-2)
    assert settle.FROZEN_SETTLE[18]["steps"] is None        # "no decay" (v6:575)


def test_t1_settle_rule_reproduces_the_frozen_steps_from_the_record(record):
    """Measured envelope -> settle length, against the documented numbers."""
    cells, rec = record["cells"], record["rec"]
    dt, f = record["dt"], record["f_pulse"]
    assert cells == CELLS_FROZEN
    assert dt == DT_FROZEN
    assert f == F_PULSE_FROZEN
    assert rec.shape == (NSTEPS_FROZEN, len(CELLS_FROZEN))
    for i, cell in enumerate(cells):
        gain = settle.measure_gain(rec[:, i], cell)
        assert gain == pytest.approx(settle.FROZEN_SETTLE[cell]["gain"], rel=1e-3)
        length = settle.settle_steps(gain)
        frozen = settle.FROZEN_SETTLE[cell]["steps"]
        if frozen is None:                                   # 18 GHz: no decay
            assert math.isinf(length)
        else:
            assert length == pytest.approx(frozen, rel=1e-3)


# --------------------------------------------------------------------------
# T2 -- a function of gain and threshold, not a constant
# --------------------------------------------------------------------------

def test_t2_settle_length_responds_to_both_its_parameters():
    """Invariant 13: a test that passes for every parameter value tests nothing.

    The two exact identities below can only hold for ``ln(fraction)/ln(gain)``;
    a table lookup (or any constant) fails them for every argument set where the
    arguments differ.
    """
    # a faster decay (a smaller gain) settles sooner
    assert settle.settle_steps(0.3) < settle.settle_steps(0.5) < settle.settle_steps(0.7)
    frozen_steps = {row["steps"] for row in settle.FROZEN_SETTLE.values() if row["steps"]}
    assert settle.settle_steps(0.1234) not in frozen_steps
    # ln(0.001)/ln(0.01) == 3/2 and ln(0.01)/ln(0.5) == 2 * ln(0.01)/ln(0.25)
    assert settle.settle_steps(0.5127, fraction=0.001) == pytest.approx(
        1.5 * settle.settle_steps(0.5127), rel=1e-12)
    assert settle.settle_steps(0.5) == pytest.approx(
        2.0 * settle.settle_steps(0.25), rel=1e-12)


def test_t2_no_decay_thresholds_and_refusals():
    assert math.isinf(settle.settle_steps(1.2104))       # 18 GHz, v6:575
    assert math.isinf(settle.settle_steps(1.0))
    with pytest.raises(TypeError):
        settle.settle_steps(None)
    for bad in (0.0, -0.5, float("nan")):
        with pytest.raises(ValueError):
            settle.settle_steps(bad)
    for bad in (0.0, 1.0, 1.5, -0.01):
        with pytest.raises(ValueError):
            settle.settle_steps(0.5, fraction=bad)


# --------------------------------------------------------------------------
# T3 -- extended-window difference, never a fit residual
# --------------------------------------------------------------------------

def test_t3_residual_has_no_fit_in_its_signature():
    """c_gate_amendments.md:238-243 -- "never from the fit being validated"."""
    params = list(inspect.signature(settle.truncation_residual).parameters)
    assert params == ["column", "dt", "f_pulse", "n_window"]
    for banned in ("gain", "fit", "phase", "amplitude", "gamma", "params"):
        assert banned not in params


def test_t3_residual_shrinks_as_the_window_extends():
    """A settled window's sum stops changing when the window doubles."""
    dt, f = DT_FROZEN, F_PULSE_FROZEN
    settled = _decaying_tone(40000, 0.5127, dt, f)
    residuals = [settle.truncation_residual(settled, dt, f, n)
                 for n in (2500, 5000, 10000, 20000, 40000)]
    assert all(a > b for a, b in zip(residuals, residuals[1:])), residuals
    assert residuals[-1] < 1e-3                     # 40000 steps: settled
    assert residuals[0] > 0.1                       # 2500 steps: not settled


def test_t3_the_verdict_turns_on_the_window_and_on_the_bar():
    """Both branches are live: the same physics passes or fails on the window
    and on the tolerance, so neither is a constant that always fires."""
    dt, f = DT_FROZEN, F_PULSE_FROZEN
    long_record = _decaying_tone(40000, 0.5127, dt, f)
    length = settle.settle_steps(settle.measure_gain(long_record, 60))

    # branch 1 -- window at or beyond the settle length
    passed = settle.verdict(long_record, 60, dt=dt, f_pulse=f, tolerance=1e-2)
    assert passed["state"] == "PASS-SETTLED" and passed["eligible"] is True
    assert passed["window_steps"] >= passed["settle_steps_measured"]

    # the same record truncated: branch 1 fails and the residual is large
    cut = settle.verdict(long_record[:3200], 60, dt=dt, f_pulse=f, tolerance=1e-2)
    assert cut["state"] == "FAIL" and cut["eligible"] is False
    assert cut["residual"] > 1e-2
    assert "too short" in cut["reason"]

    # branch 2 -- window short of the settle length, residual below the bar
    window = 10000
    assert window < length
    residual = settle.truncation_residual(long_record, dt, f, window)
    loose = settle.verdict(long_record, 60, dt=dt, f_pulse=f, tolerance=2 * residual,
                           n_window=window)
    tight = settle.verdict(long_record, 60, dt=dt, f_pulse=f, tolerance=residual / 2,
                           n_window=window)
    assert loose["state"] == "PASS-RESIDUAL" and loose["eligible"] is True
    assert tight["state"] == "FAIL" and tight["eligible"] is False
    assert loose["residual_bar"][1] is True and tight["residual_bar"][1] is False


def test_t3_an_unmeasurable_residual_is_not_zero(record):
    """A window that cannot be judged raises or is INDETERMINATE -- never a pass."""
    col = record["rec"][:, 1]
    dt, f = record["dt"], record["f_pulse"]
    with pytest.raises(TypeError):
        settle.truncation_residual(col, dt, f, None)
    with pytest.raises(ValueError):
        settle.truncation_residual(col, dt, f, 4)
    with pytest.raises(ValueError):
        settle.truncation_residual(col, dt, f, len(col) + 1)
    with pytest.raises(ValueError):
        settle.truncation_residual(col, 0.0, f, 1000)

    # a record too short to see one round trip: no settle length, no residual bar
    short = settle.verdict(col[:1200], 60, dt=dt, f_pulse=f, tolerance=1e-2)
    assert short["state"] in ("FAIL", "INDETERMINATE")
    assert short["eligible"] is False
    assert short["settle_steps_measured"] is None


# --------------------------------------------------------------------------
# T4 -- the acceptance bar cannot arrive by omission
# --------------------------------------------------------------------------

def test_t4_tolerance_is_keyword_only_with_no_default(record):
    params = inspect.signature(settle.verdict).parameters
    tol = params["tolerance"]
    assert tol.kind is inspect.Parameter.KEYWORD_ONLY
    assert tol.default is inspect.Parameter.empty
    col = record["rec"][:, 1]
    dt, f = record["dt"], record["f_pulse"]
    with pytest.raises(TypeError):
        settle.verdict(col, 60, dt=dt, f_pulse=f)                    # omitted
    with pytest.raises(TypeError):
        settle.verdict(col, 60, dt=dt, f_pulse=f, tolerance=None)    # explicit None
    with pytest.raises(TypeError):
        settle.verdict(col, 60, dt, f, 0.01)                         # positional


def test_t4_a_degenerate_bar_never_passes(record):
    """NaN tolerance compares False, so the gate fails closed, not open."""
    col = record["rec"][:, 1]
    dt, f = record["dt"], record["f_pulse"]
    v = settle.verdict(col, 60, dt=dt, f_pulse=f, tolerance=float("nan"))
    assert v["eligible"] is False
    assert v["residual_bar"][1] is False


# --------------------------------------------------------------------------
# T5 -- the record in hand: printed in full, and not silently satisfied
# --------------------------------------------------------------------------

def test_t5_every_cell_of_the_production_record_fails_and_says_why(record):
    cells, rec = record["cells"], record["rec"]
    dt, f = record["dt"], record["f_pulse"]
    tolerance = 1e-3                              # a bar frozen before the run
    results = [settle.verdict(rec[:, i], cell, dt=dt, f_pulse=f, tolerance=tolerance)
               for i, cell in enumerate(cells)]

    assert [r["cell"] for r in results] == CELLS_FROZEN
    assert [r["state"] for r in results] == ["FAIL"] * len(cells)
    assert not any(r["eligible"] for r in results)

    for r, cell in zip(results, cells):
        # the window actually available, in steps and in time
        assert r["window_steps"] == NSTEPS_FROZEN
        assert r["window_time_s"] == pytest.approx(NSTEPS_FROZEN * DT_FROZEN, rel=1e-12)
        assert r["window_time_s"] == pytest.approx(1.62694388866645e-09, rel=1e-9)
        # the settle length, measured and as published
        frozen = settle.FROZEN_SETTLE[cell]["steps"]
        if frozen is None:
            assert math.isinf(r["settle_steps_measured"])
        else:
            assert r["settle_steps_measured"] == pytest.approx(frozen, rel=1e-3)
            assert r["settle_steps_measured"] > r["window_steps"]
            assert "too short" in r["reason"]
        # the residual with its bar, stated as an explicit comparison
        assert r["residual"] > tolerance
        assert r["residual_bar"][1] is False
        assert "not below the tolerance" in r["reason"]


def test_t5_the_report_carries_every_element_c5_asks_for(record):
    cells, rec = record["cells"], record["rec"]
    dt, f = record["dt"], record["f_pulse"]
    results = [settle.verdict(rec[:, i], cell, dt=dt, f_pulse=f, tolerance=1e-3)
               for i, cell in enumerate(cells)]
    text = settle.format_report(results, header="C5 settle / record-length criterion")

    for frozen_steps in ("10525", "18506", "18964"):         # v6:571-575
        assert frozen_steps in text
    assert "3200" in text                                    # the window, in steps
    assert ("%.6g" % (NSTEPS_FROZEN * DT_FROZEN)) in text     # ... and in time
    assert "FAIL" in text
    for r in results:
        assert ("%.6g" % r["residual"]) in text               # the residual, with its bar
    assert text.count("not below the tolerance") == len(cells)
    assert "no decay" in text                                 # 18 GHz, v6:575
