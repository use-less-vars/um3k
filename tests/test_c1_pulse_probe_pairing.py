"""C1 -- synchronised V and I at one station plane, and the ratio that forms Gamma.

``docs/prereg/prereg_pulse_reflection_v6.md:675-692`` is the gate.  The requirement
(v6:677-679) is V(t) and I(t) "from the same run, on the same step grid, with the same
time origin"; the acceptance test (v6:681-684) is "Sample a closed-form single
travelling wave at one plane with both probes on identical step grids and form the
ratio V/I", passing when "the complex ratio returns the section impedance of the very
cross-section the probes sampled -- quasistatic 48.0237405 ohm for the line of record
-- inside a complex bound declared before the test runs, the bound carried as a bar
and not as a point."  v6:686-687 licenses ``Gamma = (V - Z0 I)/(V + Z0 I)`` at that
plane; v6:689-692 does not license anything else -- "Gamma is a two-probe construct,
so absent C1 there is no Gamma at all -- not a coarse Gamma, none."

What this file declares *before* it measures anything: the truth is
``c1.Z0_SECTION_OHM``, the per-probe relative noise ``c1.SIGMA_COMPLEX_REL``, the
coverage factor ``c1.BAR_COVERAGE`` and the band fraction ``c1.BAND_FRACTION`` -- all
module constants of ``emfit/pulse_probe_pairing.py``, none of them settable from a
call site (:func:`c1.section_impedance_bar` takes no arguments at all).  The bar that
follows is ``k sqrt(2) sigma Z0`` = 0.2037474753929583 ohm = 0.4243 % of the section
impedance.

The arms, and what each one is for:

T0  the bar is a declaration: zero-argument, computed from the constants, not
    widen-able from any call site
T1  an honest pair: the closed-form travelling wave returns 48.0237405 ohm inside the
    bar, PASS, and the printed page carries the evidence it is graded on
T2  a current scaled by 1.3: the ratio returns Z0/1.3, 54.39 bars out, FAIL -- and the
    nine field checks cannot see it (a manufactured current, ``PAIRING_LIMITS``)
T3  a one-sample time-origin slip on one probe: all nine field checks hold, and the
    complex ratio fails by PHASE (|delta| 0.8929 ohm, 4.38 bars) -- the worked case of
    ``PAIRING_LIMITS``; a real time-domain ratio is blind to it, which is why none is
    used anywhere in the module
T4  a pair that is not a pair -- wrong length, wrong dt, wrong origin, forged flags --
    is refused before any impedance is formed
T5  the bar cannot arrive by omission, by widening, or by an unbounded argument
T6  the circular arm ``I := V/Z0`` cannot fail: it passes the honest case and the slip
    case alike, so no single-probe route discharges C1
T7  the four states stay apart: no measurement is not a disagreement, and a zero-width
    bar is not agreement
T8  a V-only capture -- the production record's shape -- is refused, naming the half it
    does not have, rather than completed by inventing a current
T9  the declared sigma carries its status: the tree's underived-number flag is read out of
    the module, so the sentence that says what kind of number 1.0e-3 is cannot be dropped,
    duplicated, or moved off the constant it disqualifies

The wave is the closed-form single travelling wave C1:681 asks for, sampled at the
step size of the recorded run (``tools/host/pulse-reflection/out/pulse_pec_capture.npz``,
``dt = 5.084199652082656e-13`` s, 3200 steps), so the band, the frequencies and the
bar are the ones the record of record would present.  V and I are formed from two
independent expressions of the same wave (``E`` and ``H``), not by scaling one array
twice, except in T6 where the scaling is the point.
"""

import inspect
import math
import pathlib

import numpy as np
import pytest

from emfit import pulse_probe_pairing as c1

#: Samples and step size of the run of record (the capture artefact's own dt).
N_SAMPLES = 3200
DT = 5.084199652082656e-13

#: The closed-form wave: a Gaussian-windowed carrier, narrow enough that the occupied
#: band is six bins wide but not so narrow that the estimator has one bin to work on.
TAU_S = 2.4e-10
F0_HZ = 5.82e9

RUN_ID = "c1-closed-form-travelling-wave"
PLANE = "station-1"

STEPS = np.arange(N_SAMPLES, dtype=float)
TIME_S = STEPS * DT
CENTER_S = 0.5 * (N_SAMPLES - 1) * DT
WAVE = np.exp(-((TIME_S - CENTER_S) / TAU_S) ** 2) * np.cos(2.0 * math.pi * F0_HZ * (TIME_S - CENTER_S))
CURRENT = WAVE / c1.Z0_SECTION_OHM

CAPTURE = pathlib.Path("tools/host/pulse-reflection/out/pulse_pec_capture.npz")


# ---------------------------------------------------------------------------
# helpers -- a pair is two probes and their metadata, never a computed quantity
# ---------------------------------------------------------------------------
def trace(values, *, step=None, dt=DT, t0=0.0, run_id=RUN_ID, plane=PLANE):
    """One probe, with the metadata a recorder would stamp on it."""
    values = np.asarray(values)
    if step is None:
        step = np.arange(values.size, dtype=float)
    return c1.ProbeTrace(values, step, t0, dt, run_id, plane)


def pair(v_values=None, i_values=None, *, v_dt=DT, i_dt=DT, v_t0=0.0, i_t0=0.0,
         v_run=RUN_ID, i_run=RUN_ID, v_plane=PLANE, i_plane=PLANE,
         v_step=None, i_step=None):
    """A pair of probes at one plane.  Both series may be given, or both defaulted."""
    if v_values is None and i_values is None:
        v_values, i_values = WAVE, CURRENT
    return c1.PairRecord(
        v=trace(v_values, step=v_step, dt=v_dt, t0=v_t0, run_id=v_run, plane=v_plane),
        i=trace(i_values, step=i_step, dt=i_dt, t0=i_t0, run_id=i_run, plane=i_plane))


def bar():
    return c1.section_impedance_bar()


def bars(z):
    """How many declared bars a measured ratio sits from the truth."""
    return abs(complex(z) - c1.Z0_SECTION_OHM) / bar()


def show(result, header=None):
    """Print the page C1:681-684 asks for, and return it for the assertions to read."""
    page = c1.format_report([result], header=header)
    print(page)
    return page


class _ForgedRecord:
    """A record whose flags claim pairing and whose fields disagree -- flags are not read."""

    paired = True
    is_paired = True
    ok = True
    eligible = True

    def __init__(self, v, i):
        self.v, self.i = v, i


NINE_CHECKS = ["same_run", "same_plane", "same_length", "same_dt", "same_origin",
               "same_grid", "grid_uniform", "finite", "carried_current"]


# ---------------------------------------------------------------------------
# T0 -- the bound is a declaration
# ---------------------------------------------------------------------------
def test_t0_the_bar_is_a_declaration_and_cannot_be_widened_from_a_call_site():
    """0.2037474753929583 ohm = k sqrt(2) sigma Z0, and there is no argument to widen."""
    declared = 3.0 * math.sqrt(2.0) * 1.0e-3 * 48.0237405
    assert bar() == pytest.approx(0.2037474753929583, rel=0.0, abs=1e-15)
    assert bar() == pytest.approx(declared, rel=1e-15)
    assert bar() > 0.0 and math.isfinite(bar())
    assert bar() / c1.Z0_SECTION_OHM == pytest.approx(4.2426406871192857e-3, rel=1e-12)

    # zero-argument: there is no call site at which to widen it
    assert list(inspect.signature(c1.section_impedance_bar).parameters) == []
    with pytest.raises(TypeError):
        c1.section_impedance_bar(0.5)
    with pytest.raises(TypeError):
        c1.section_impedance_bar(sigma=1.0e-2)

    # the four declarations exist as module attributes, and only as module attributes
    for name in ("Z0_SECTION_OHM", "SIGMA_COMPLEX_REL", "BAR_COVERAGE", "BAND_FRACTION",
                 "STATES", "CAPTURE_SCHEMA"):
        assert name in vars(c1), name
    assert c1.STATES == ("PASS-AGREEMENT", "FAIL-DISAGREEMENT",
                         "FAIL-NO-MEASUREMENT", "INDETERMINATE")
    print("T0 bar %.16g ohm = %.6g %% of the section impedance" % (bar(), bar() / c1.Z0_SECTION_OHM * 100))


# ---------------------------------------------------------------------------
# T1 -- the honest pair
# ---------------------------------------------------------------------------
def test_t1_an_honest_pair_returns_the_section_impedance_inside_the_bar():
    """C1:681-684: the complex ratio returns 48.0237405 ohm inside the declared bar."""
    p = pair()
    pairing = c1.check_pairing(p)
    assert pairing["ok"] is True
    assert pairing["failed"] == []
    assert list(pairing["checks"]) == NINE_CHECKS
    assert all(pairing["checks"].values())
    assert pairing["evidence"]["v"]["samples"] == N_SAMPLES
    assert pairing["evidence"]["v"]["step"] == (0, N_SAMPLES - 1)

    z = c1.sample_impedance(p)
    result = c1.verdict(p)
    page = show(result, header="T1  honest pair: closed-form travelling wave, 3200 steps, dt %r s" % (DT,))

    assert result["state"] == "PASS-AGREEMENT"
    assert result["eligible"] is True
    assert result["truth"] == c1.Z0_SECTION_OHM == 48.0237405
    assert result["bar"] == pytest.approx(0.2037474753929583, abs=1e-15)
    assert z == result["z"] == pytest.approx(complex(48.0237405), abs=1e-9)
    assert result["delta_magnitude"] < 1e-9
    assert result["bars"] < 1e-6

    band = result["band"]
    assert (band["n_bins"], band["k_min"], band["k_max"]) == (6, 7, 12)
    assert band["df_hz"] == pytest.approx(614649347.7532686, rel=1e-12)
    assert band["f_min_hz"] == pytest.approx(4302545434.272881, rel=1e-12)
    assert band["f_max_hz"] == pytest.approx(7375792173.039223, rel=1e-12)
    assert band["k_min"] >= 1 and band["k_max"] <= N_SAMPLES // 2 - 1   # no DC, no Nyquist

    # the page carries the evidence the state is graded on, not just the state
    for needle in ("V/I", "truth 48.0237405", "bar 0.203747475 ohm", "band 6 bins, k 7..12",
                   "state PASS-AGREEMENT", "v: run", "i: run", "plane 'station-1'",
                   "samples 3200", "steps 0..3199", "phase"):
        assert needle in page, needle
    assert "not eligible" not in page


# ---------------------------------------------------------------------------
# T2 -- a current scaled by 1.3: nine field checks true, FAIL by 54 bars
# ---------------------------------------------------------------------------
def test_t2_a_current_scaled_by_1_3_is_fifty_four_bars_out_and_the_record_cannot_see_it():
    """The ratio returns Z0/1.3 -- and every field check still holds (PAIRING_LIMITS)."""
    p = pair(np.asarray(WAVE), 1.3 * CURRENT)
    pairing = c1.check_pairing(p)
    assert pairing["ok"] is True, "a manufactured current passes all nine field checks"
    assert pairing["failed"] == []

    result = c1.verdict(p)
    show(result, header="T2  the current scaled by 1.3: Z = Z0/1.3")
    expected = 48.0237405 / 1.3
    assert result["z"].real == pytest.approx(expected, rel=1e-12)
    assert abs(result["z"].imag) < 1e-12
    assert result["delta_magnitude"] == pytest.approx(48.0237405 - expected, rel=1e-9)
    assert result["bars"] == pytest.approx(54.39282932204215, rel=1e-6)
    assert result["bars"] > 50.0
    assert result["state"] == "FAIL-DISAGREEMENT"
    assert result["eligible"] is False
    assert "not satisfied" in result["reason"] and "v6:689-692" in result["reason"]
    assert "no Gamma may be formed" in result["reason"]
    assert "do not return the section impedance" in result["agreement"]


# ---------------------------------------------------------------------------
# T3 -- a one-sample origin slip: all nine checks hold, the complex ratio fails
# ---------------------------------------------------------------------------
def test_t3_a_one_sample_origin_slip_fails_on_the_phase_term():
    """|delta| 0.8929 ohm, 4.38 bars, and it is a rotation: the modulus is unchanged."""
    slipped = pair(np.roll(WAVE, 1), CURRENT)
    assert c1.check_pairing(slipped)["ok"] is True, "metadata cannot see a one-sample slip"

    result = c1.verdict(slipped)
    show(result, header="T3  V slipped by one sample (step index and t0 say otherwise)")
    delta = result["delta"]
    assert result["state"] == "FAIL-DISAGREEMENT"
    assert result["bars"] == pytest.approx(4.382661465509555, rel=1e-6)
    assert result["bars"] > 4.0 and result["bars"] < 4.6

    # the failure is attributable to phase, not magnitude: assert on the complex delta
    assert delta.imag == pytest.approx(-0.8929166480749606, rel=1e-6)
    assert abs(delta.real) < 0.02
    assert abs(delta.imag) > 40.0 * abs(delta.real)
    assert abs(result["z"]) == pytest.approx(48.0237405, rel=1e-4)
    assert result["phase_rad"] == pytest.approx(-0.018594345650721957, rel=1e-6)
    k_mid = 0.5 * (result["band"]["k_min"] + result["band"]["k_max"])
    assert result["phase_rad"] == pytest.approx(-2.0 * math.pi * k_mid / N_SAMPLES, abs=2e-4)

    # the mirror slip on the current conjugates the ratio
    mirror = c1.verdict(pair(np.asarray(WAVE), np.roll(CURRENT, 1)))
    assert mirror["delta"].imag == pytest.approx(-delta.imag, rel=1e-9)
    assert mirror["phase_rad"] == pytest.approx(-result["phase_rad"], abs=1e-12)
    assert mirror["state"] == "FAIL-DISAGREEMENT"

    # a real time-domain least-squares ratio is blind to the same slip -- inside the bar,
    # so it would PASS, which is why no real ratio is used anywhere in the module
    real = float(np.sum(np.roll(WAVE, 1) * CURRENT) / np.sum(CURRENT * CURRENT))
    real_bars = abs(real - 48.0237405) / bar()
    assert real_bars == pytest.approx(0.0412642017862476, rel=1e-3)
    assert abs(real - 48.0237405) < bar()
    assert result["delta_magnitude"] > bar()
    print("T3  complex %+.9f bars (FAIL) vs real time-domain %+.9f bars (would PASS)"
          % (result["bars"], real_bars))


# ---------------------------------------------------------------------------
# T4 -- a pair that is not a pair is refused before any impedance is formed
# ---------------------------------------------------------------------------
def test_t4_a_pair_that_is_not_a_pair_is_refused_before_any_impedance():
    """Wrong length, dt, origin, run, plane, grid, memory, energy -- and forged flags."""

    def refused(p, expect):
        pairing = c1.check_pairing(p)          # reports; it never raises
        assert pairing["ok"] is False
        assert pairing["failed"], "a refused pair must name what failed"
        for name in expect:
            assert name in pairing["failed"], (name, pairing["failed"])
            assert pairing["checks"][name] is False
            assert name in pairing["reason"]
        with pytest.raises(c1.PairingRefused):
            c1.sample_impedance(p)             # refused before forming anything
        with pytest.raises(c1.PairingRefused):
            c1.verdict(p)
        return pairing

    cases = [
        ("a series of a different length", pair(np.asarray(WAVE), CURRENT[:-5]), ["same_length"]),
        ("a different step size", pair(i_dt=2.0 * DT), ["same_dt"]),
        ("a different time origin", pair(i_t0=0.5 * DT), ["same_origin"]),
        ("a different run", pair(i_run="another-run"), ["same_run"]),
        ("a different plane", pair(i_plane="station-2"), ["same_plane"]),
        ("a step grid that skips", pair(v_step=2.0 * STEPS, i_step=2.0 * STEPS), ["grid_uniform"]),
        ("the voltage's own array as the current", pair(np.asarray(WAVE), np.asarray(WAVE)),
         ["carried_current"]),
        ("a current with no energy", pair(np.asarray(WAVE), np.zeros(N_SAMPLES)),
         ["carried_current"]),
        ("an empty pair", pair(np.array([]), np.array([])), ["same_length"]),
    ]
    for label, p, expect in cases:
        pairing = refused(p, expect)
        print("T4  %-42s refused by %s" % (label, pairing["failed"]))

    # the grid that skips steps says so in words, not only in a flag
    skipped = c1.check_pairing(pair(v_step=2.0 * STEPS, i_step=2.0 * STEPS))
    assert "not by one" in skipped["reason"]

    # a forged record: flags claim pairing, the fields disagree, and flags are not read
    forged = _ForgedRecord(trace(np.asarray(WAVE)), trace(CURRENT[:-5]))
    assert forged.paired is True and forged.is_paired is True and forged.ok is True
    pairing = refused(forged, ["same_length"])
    assert pairing["checks"]["same_length"] is False
    with pytest.raises(c1.PairingRefused):
        c1.verdict(forged)



# ---------------------------------------------------------------------------
# T5 -- the bar cannot arrive by omission, by widening, or by an open argument
# ---------------------------------------------------------------------------
def test_t5_the_bar_cannot_arrive_by_omission_by_widening_or_by_an_open_argument(monkeypatch):
    """One parameter, and it is the pair: no call site can set, scale or omit the bound."""
    p = pair()
    assert list(inspect.signature(c1.verdict).parameters) == ["pair"]
    for bad in (lambda: c1.verdict(),
                lambda: c1.verdict(p, bar=1.0),
                lambda: c1.verdict(p, sigma=1.0e-2),
                lambda: c1.verdict(p, z0=1.0),
                lambda: c1.verdict(p, band_fraction=1.0)):
        with pytest.raises(TypeError):
            bad()

    result = c1.verdict(p)
    assert result["bar"] == bar() == pytest.approx(0.2037474753929583, abs=1e-15)
    assert result["bar_coverage"] == c1.BAR_COVERAGE
    assert result["sigma_complex_rel"] == c1.SIGMA_COMPLEX_REL
    assert result["band_fraction"] == c1.BAND_FRACTION

    # a null input is not graded and not defaulted: it is refused
    with pytest.raises(c1.PairingRefused):
        c1.verdict(None)

    # widening exists only as a change to the declaration every user sees, and then it
    # moves every call at once -- it is not a local act
    monkeypatch.setattr(c1, "SIGMA_COMPLEX_REL", 1.0e-2)
    assert bar() == pytest.approx(10.0 * 0.2037474753929583, rel=1e-12)
    widened = c1.verdict(pair(np.roll(WAVE, 1), CURRENT))
    assert widened["bar"] == pytest.approx(2.037474753929583, rel=1e-12)
    assert widened["sigma_complex_rel"] == 1.0e-2
    assert widened["state"] == "PASS-AGREEMENT"     # the same slip, ten times the noise
    print("T5  the same slip is %.9g bars at the declared sigma and %.9g bars at 10x it"
          % (4.382661465509555, widened["bars"]))


# ---------------------------------------------------------------------------
# T6 -- the circular arm: I := V/Z0 cannot fail
# ---------------------------------------------------------------------------
def test_t6_the_circular_arm_i_equals_v_over_z0_cannot_fail():
    """A single-probe route returns Z0 for *any* V, slips included: it cannot discharge C1."""
    noisy_wave = WAVE + 1.0e-3 * np.max(np.abs(WAVE)) * np.random.default_rng(7).standard_normal(N_SAMPLES)
    arms = [("honest", np.asarray(WAVE)),
            ("slipped by one sample on BOTH probes", np.roll(WAVE, 1)),
            ("noisy", noisy_wave)]
    for label, v in arms:
        circular = pair(np.asarray(v), np.asarray(v) / c1.Z0_SECTION_OHM)
        assert c1.check_pairing(circular)["ok"] is True, label
        result = c1.verdict(circular)
        assert result["state"] == "PASS-AGREEMENT", label
        assert result["bars"] < 1e-6, label
        assert result["delta_magnitude"] < 1e-12, label
    print("T6  the circular arm returns Z0 on %d of %d arms: it cannot fail" % (len(arms), len(arms)))

    # the blindness, stated as the difference between the two routes on ONE slip
    slipped_v = np.roll(WAVE, 1)
    independent = c1.verdict(pair(slipped_v, CURRENT))
    circular_slip = c1.verdict(pair(slipped_v, slipped_v / c1.Z0_SECTION_OHM))
    assert independent["state"] == "FAIL-DISAGREEMENT"
    assert circular_slip["state"] == "PASS-AGREEMENT"
    assert circular_slip["delta_magnitude"] < 1e-12 < independent["delta_magnitude"]
    assert independent["bars"] > 4.0
    print("T6  the same slip: independent probes %.9g bars (FAIL) vs circular I:=V/Z0 %.9g bars (PASS)"
          % (independent["bars"], circular_slip["bars"]))


# ---------------------------------------------------------------------------
# T7 -- the four states stay apart
# ---------------------------------------------------------------------------
def test_t7_the_four_states_stay_apart(monkeypatch):
    """No measurement is not a disagreement; a zero-width bar is not agreement."""
    p = pair()
    assert c1.verdict(p)["state"] == "PASS-AGREEMENT"
    assert set(c1.STATES) == {"PASS-AGREEMENT", "FAIL-DISAGREEMENT",
                              "FAIL-NO-MEASUREMENT", "INDETERMINATE"}

    # a bar of zero width is INDETERMINATE: infinite precision is not a claim
    monkeypatch.setattr(c1, "SIGMA_COMPLEX_REL", 0.0)
    assert bar() == 0.0
    zero = c1.verdict(p)
    assert zero["state"] == "INDETERMINATE"
    assert zero["eligible"] is False
    assert math.isnan(zero["bars"])
    assert "0.0" in zero["reason"]
    monkeypatch.undo()

    # a non-finite truth is FAIL-NO-MEASUREMENT, never read as a disagreement
    monkeypatch.setattr(c1, "Z0_SECTION_OHM", float("nan"))
    missing = c1.verdict(p)
    assert missing["state"] == "FAIL-NO-MEASUREMENT"
    assert missing["eligible"] is False
    assert math.isnan(missing["bars"])
    assert "truth" in missing["reason"]
    monkeypatch.undo()

    # a pair that is not a pair is none of the four: it raises, the same way every time
    with pytest.raises(c1.PairingRefused) as first:
        c1.verdict(pair(i_run="another-run"))
    with pytest.raises(c1.PairingRefused) as second:
        c1.verdict(pair(i_run="another-run"))
    assert str(first.value) == str(second.value)
    assert not any(state in str(first.value) for state in c1.STATES)


# ---------------------------------------------------------------------------
# T8 -- a V-only capture is refused, not completed
# ---------------------------------------------------------------------------
def test_t8_a_v_only_capture_is_refused_not_completed(tmp_path):
    """The production record's shape carries V alone: refused, naming the half it lacks."""
    cells = np.array([18, 60, 120, 200])
    rec = np.zeros((N_SAMPLES, cells.size))
    rec[:, 0] = WAVE
    v_only = tmp_path / "pulse_pec_capture.npz"
    np.savez(v_only, rec=rec, cells=cells, dt=DT, f_pulse=F0_HZ, arm="pec", walls=(-1, -1),
             nsteps=N_SAMPLES, n_pml=10, n_strip=4, nx=400, ny=200, nz=1)

    with pytest.raises(c1.PairingRefused) as excinfo:
        c1.pair_from_capture(v_only)
    message = str(excinfo.value)
    assert rec.shape == (N_SAMPLES, 4)
    for missing in ("rec_i", "step", "t0", "run_id", "plane"):
        assert missing in message, missing
    assert "no Gamma at all" in message
    print("T8  V-only capture refused: %s" % message.split(": it holds")[0])

    # the artefact of record is the same shape, and is refused the same way
    if CAPTURE.exists():
        with pytest.raises(c1.PairingRefused) as real:
            c1.pair_from_capture(CAPTURE)
        assert "rec_i" in str(real.value)
        stored = np.load(CAPTURE, allow_pickle=False)
        assert np.asarray(stored["rec"]).shape == (N_SAMPLES, 4)
        assert float(stored["dt"]) == pytest.approx(DT, rel=1e-15)

    # a seven-key capture is a pair, and it grades
    complete = tmp_path / "pair.npz"
    np.savez(complete, rec_v=WAVE, rec_i=CURRENT, step=STEPS, dt=DT, t0=0.0,
             run_id=RUN_ID, plane=PLANE)
    rebuilt = c1.pair_from_capture(complete)
    assert c1.check_pairing(rebuilt)["ok"] is True
    assert c1.verdict(rebuilt)["state"] == "PASS-AGREEMENT"

    # one key short is refused, and the refusal names it
    partial = tmp_path / "no_origin.npz"
    np.savez(partial, rec_v=WAVE, rec_i=CURRENT, step=STEPS, dt=DT, run_id=RUN_ID, plane=PLANE)
    with pytest.raises(c1.PairingRefused) as excinfo:
        c1.pair_from_capture(partial)
    assert "t0" in str(excinfo.value)
    assert c1.CAPTURE_SCHEMA == ("rec_v", "rec_i", "step", "dt", "t0", "run_id", "plane")


# ---------------------------------------------------------------------------
# T9 -- the declared sigma carries its status, and the flag is not deletable
# ---------------------------------------------------------------------------
def test_t9_the_declared_sigma_carries_its_underived_status():
    """PROVENANCE, not numerics: the declaration says what kind of number 1.0e-3 is.

    ``SIGMA_COMPLEX_REL`` is not a measured quantity, and the module says so at the
    constant, in the flag this tree already uses for an underived number
    (reports/2026-10-26_13-52-03_Design_pass_1__modal_port_pipeline_ownership__and_.md:182):
    the number is proposed, not derived, and the operator should rule on it.  This arm
    reads that sentence out of the source, so an edit that drops the flag, duplicates it,
    or moves it off the constant fails here instead of passing silently.
    """
    def prose(block):
        """Comment text with the ``#`` / ``#:`` markers stripped, whitespace normalised.

        The markers are line furniture, not words: without this a reflow of the sentence
        would split a needle, and the pin would fail on a change to the numbering of a
        comment rather than on a change to what the comment says.
        """
        lines = (line.lstrip("#:").strip() for line in block.splitlines())
        return " ".join(" ".join(lines).split())

    source = inspect.getsource(c1)
    text = prose(source)

    # the flag, word for word, and exactly once -- a copy elsewhere cannot stand in for it
    assert text.count("proposed, not derived") == 1, (
        "the underived-number flag is not on exactly one declaration")
    assert text.count("the operator should rule on it") == 1, (
        "the ownership clause is not exactly once: an unowned flag is not a flag")

    # attached to the number it disqualifies: the flag sits in SIGMA_COMPLEX_REL's own
    # ``#:`` block, and nothing but more of that block stands between it and the assignment
    lines = source.splitlines()
    flag_at = [i for i, line in enumerate(lines) if "proposed, not derived" in line][0]
    declared_at = [i for i, line in enumerate(lines)
                   if line.startswith("SIGMA_COMPLEX_REL =")][0]
    assert flag_at < declared_at, "the flag does not precede the constant it flags"
    between = lines[flag_at + 1:declared_at]
    assert all(line.startswith("#:") for line in between), between

    # and the bar's own docstring states the three inputs' statuses separately
    doc = " ".join(inspect.getdoc(c1.section_impedance_bar).split())
    assert "``SIGMA_COMPLEX_REL`` is DECLARED and underived" in doc, doc
    assert "One declared input, one supported factor, one structural factor" in doc
    assert "tests/test_c6_independent_beta_alpha.py:453" in doc
    assert "the bar is declared, not measured" in doc

    # provenance only: this arm touches neither the number nor the bar it builds
    assert c1.SIGMA_COMPLEX_REL == 1.0e-3
    assert bar() == pytest.approx(0.2037474753929583, abs=1e-15)
    print("T9  the declared sigma carries its status (proposed, not derived); bar %.9g ohm"
          % (bar(),))

