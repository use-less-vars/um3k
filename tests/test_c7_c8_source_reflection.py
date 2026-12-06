"""Gate C8 -- ``emfit/source_reflection.py``: a standard is DECLARED, then measured.

C8 (prereg v6:802-815, amendment :281-286):  "declare the termination's expected
reflection and a bar before the run, and require |Gamma_measured -
Gamma_standard| inside it.  If the termination's expected value is computed by
the same library that will later be measured, the gate is (i) in disguise and
the termination must be characterised by an independent route."

The seventeen arms below (a1..a17) pin, in order: that a standard is a
declaration and not a reading (a1); that an honest, independently-declared set
lands inside a 1e-6 floor and says so with its own numbers (a2); that the four
states stay four states and that a page is printed from field sums, not from
sentences (a3); that the module offers no referral, de-embedding or
propagation-constant path at all (a4); that a unity-only evidence set is
refused rather than passed (a5); that the gate is blind where the licence says
it is blind and falsifiable where it says it is falsifiable (a6); that a
reflection without a plane is not a reflection (a7); that a COMMON scale on
both probes is invisible at every termination -- so the gate cannot test it
from a V/I pair at all (a8); that a pair C1 refuses is refused, verbatim (a9);
that a corrected Gamma is its own term with its own bar and is never folded
back in (a10, a11); that a real pair carrying a complex Z is biased at a 1e-6
floor by an amount that is a property of the envelope, not of "real records"
(a12, a13); that no record in this tree can discharge C8 (a14); and that
importing this module does not drag in the study stack (a15).

CHARACTERISATION / INABILITY ARMS -- a4, a8, a12 and a13 state what the gate
and this library CANNOT do.  They are not evidence that a fault was caught, and
no later turn may cite them as such: a4 (a qualified referral cannot be
returned as a term, because the module refuses instead), a8 (a common scale on
both channels is invisible everywhere, so the gate cannot test it from a V/I
pair), a12 (a real pair at a 1e-6 floor carries a bias that is an envelope
property), a13 (the module's own docstring bias law is contradicted by the
module's own recipe -- see the defect note in a13).

The forward model that builds every synthetic pair here superposes travelling waves
on a declared reflection coefficient (``_pair_from_gamma``) against a LITERAL copy
of the section impedance, so an arm's expectation is formed by a different
expression from the one the reduction inverts.  a16 and a17 mutate the constant
production reads, and the generator's own algebra, to show the chain can fail.
This makes the arms non-vacuous.  It does NOT discharge C8: no source was measured,
no record is used, and C8's bars are still the 1e-6 algebra floor -- which C7's door
therefore REFUSES (c7_a11): the C7 block below consumes a source record carrying a
declared TYPE B bar, C1's propagation on |Gamma|, because a floor is not an
uncertainty.

Every number asserted here was measured on this tree (in-container, no solver);
each is quoted with the tolerance it is asserted at, and no number is asserted
that was not measured.
"""

import inspect
import math
import pathlib
import subprocess
import sys

import numpy as np
import pytest

from emfit import pulse_probe_pairing as c1
from emfit import source_reflection as sr

# ---------------------------------------------------------------------------
# the synthetic record: one recipe, used by every arm
# ---------------------------------------------------------------------------
N = 3200
DT = 5.084199652082656e-13
TAU = 2.4e-10
F0 = 5.82e9
W0 = 2.0 * math.pi * F0
# Section impedance of the line of record [ohm], transcribed as a LITERAL: the
# declaration is emfit/pulse_probe_pairing.py:211 (48.0237405 ohm; its own comment
# names the quasistatic value of Part 1 s4.4, under a stale C1:682-683 anchor).
# Deliberately NOT read
# from c1.Z0_SECTION_OHM -- the forward model below must share no symbol with the
# reduction it is used to test, or a wrong Z0 on the production side cancels
# exactly and no arm can see it (see a16).
Z0 = 48.0237405
PLANE = "port-A"
FLOOR = 1e-6                       # the declared resolution floor of the ALGEBRA

_t = (np.arange(N) - (N - 1) / 2.0) * DT
ENV = np.exp(-(_t / TAU) ** 2)
ANA = ENV * np.exp(1j * W0 * _t)

# the module's own docstring recipe: an UNCENTERED exponential envelope
_t_un = np.arange(N) * DT
ENV_EXP = np.exp(-_t_un / TAU)
REAL_CARRIER = ENV_EXP * np.cos(W0 * _t_un)
REAL_QUADRATURE = -ENV_EXP * np.sin(W0 * _t_un)

G_LOAD = 0.35 * math.e ** (-0.7j)
G_OFFSET = math.e ** (2.2j)
GS = 0.35 * math.e ** (-0.7j)
GT_TRUE = 0.42 - 0.31j
G_OBS = 0.36596906132147744 - 0.3916874565015449j


# NOTE: zof()/gz() below are no longer part of the forward model -- no synthetic
# standard pair is built through them any more (a16/a17 exist because that round
# trip cannot fail).  They remain as convenience algebra for the envelope-bias
# characterisation in a12/a13 and for the C7 block's G_TERM.
def zof(gamma):
    """The impedance a declared reflection corresponds to, on the literal Z0."""
    return Z0 * (1.0 + gamma) / (1.0 - gamma)


def gz(z):
    """The reflection an impedance corresponds to, on the literal Z0."""
    return (complex(z) - Z0) / (complex(z) + Z0)


def pair(values_v, values_i, i_dt=DT, plane=PLANE, run_id="run-A"):
    """One station plane's pair, from the two series and their metadata."""
    step = np.arange(N)
    v = c1.ProbeTrace(values=np.asarray(values_v, dtype=complex), step=step,
                      t0=0.0, dt=DT, run_id=run_id, plane=plane)
    i = c1.ProbeTrace(values=np.asarray(values_i, dtype=complex), step=step,
                      t0=0.0, dt=i_dt, run_id=run_id, plane=plane)
    return c1.PairRecord(v=v, i=i)


def _pair_from_gamma(load_gamma, z0, amp=ANA, current_scale=1.0, i_dt=DT):
    """One station plane's pair, superposed from a reflection coefficient.

    The line carries a forward wave ``amp`` and a reflected wave
    ``amp * load_gamma``, so the two series at the plane are
    ``v = amp*(1 + load_gamma)`` and ``i = amp*(1 - load_gamma)/z0``.  The pair is
    built from those waves and nothing else.

    The impedance is NEVER formed here.  Where an arm needs one, the test forms it
    exactly once, as ``z0*(1 + gamma)/(1 - gamma)``, from the declared ``gamma`` --
    a different expression from the one the reduction inverts, which is the point:
    an expectation that shares an expression with the reduction cannot fail
    (see a16, a17).

    ``current_scale`` scales the CURRENT series alone; it exists for the arms that
    deliberately put a scale error on one channel (a3, a6).  A scale common to both
    channels belongs in ``amp``.
    """
    load_gamma = complex(load_gamma)
    amplitude = np.asarray(amp, dtype=complex)
    values_v = amplitude * (1.0 + load_gamma)
    values_i = amplitude * (1.0 - load_gamma) / complex(z0) * current_scale
    return pair(values_v, values_i, i_dt=i_dt)


def realpair(z):
    """A REAL V/I pair carrying the complex impedance ``z`` (no analytic signal)."""
    z = complex(z)
    return pair(z.real * REAL_CARRIER + z.imag * REAL_QUADRATURE,
                REAL_CARRIER)


def standard(name, gamma, record=None):
    """A DECLARED termination: its expected reflection, and where that came from."""
    record = record or ("%s: closed form on Z0 of record, declared before the run, "
                        "independent of any estimator in this library" % name)
    return sr.Termination(
        name=name, gamma=complex(gamma),
        provenance_route="analytic-closed-form",
        provenance_citation="tests/test_c7_c8_source_reflection.py:standard() -- "
                            "Gamma_%s = %r by closed form" % (name, complex(gamma)),
        record=record)


SHORT = standard("short", -1.0 + 0j)
LOAD = standard("load", G_LOAD)
OFFSET_SHORT = standard("offset-short", G_OFFSET)

SHORT_PAIR = _pair_from_gamma(SHORT.gamma, Z0)
LOAD_PAIR = _pair_from_gamma(G_LOAD, Z0)
OFFSET_PAIR = _pair_from_gamma(G_OFFSET, Z0)


#: What C8's own bar ACCEPTS.  A bar is not a number: it states what it accepts,
#: and the module will not build one from a width alone.
WE_DO_NOT_ACCEPT = "we do not accept sub-floor shifts"


def floor_acceptance():
    """C8's own bar, declared: the algebra floor, as an ACCEPTANCE bar."""
    return sr.declare_acceptance_bar(FLOOR, WE_DO_NOT_ACCEPT)


def benign_set(acceptance_width=FLOOR, phase_bar=FLOOR, port_plane=PLANE):
    return sr.verdict(evidence=[(SHORT_PAIR, SHORT), (LOAD_PAIR, LOAD),
                                (OFFSET_PAIR, OFFSET_SHORT)],
                      acceptance_bar=sr.declare_acceptance_bar(
                          acceptance_width, WE_DO_NOT_ACCEPT),
                      phase_bar=phase_bar, port_plane=port_plane)


# ---------------------------------------------------------------------------
# a1 -- a standard is a DECLARATION, and the module enforces that it is one
# ---------------------------------------------------------------------------
def test_a1_a_standard_is_a_declaration_with_its_own_provenance():
    assert SHORT.gamma == -1.0 + 0j and LOAD.gamma == G_LOAD
    assert SHORT.provenance_route in sr.PROVENANCE_ROUTES
    assert SHORT.name and SHORT.record and SHORT.provenance_citation

    # keyword-only: a standard cannot arrive as a bare positional tuple
    with pytest.raises(TypeError):
        sr.Termination("short", -1.0 + 0j, "analytic-closed-form", "cite", "rec")

    # the forbidden provenance class -- this library's own computation -- is refused
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.Termination(name="victim", gamma=-1.0 + 0j,
                       provenance_route="computed-by-this-library",
                       provenance_citation="solve out/x.npz", record="this run")
    assert str(excinfo.value).strip()

    # an unnamed standard is not a declaration
    with pytest.raises(sr.SourceReflectionRefused):
        sr.Termination(name="", gamma=-1.0 + 0j,
                       provenance_route="analytic-closed-form",
                       provenance_citation="cite", record="rec")

    # a non-finite expected reflection is not a declaration either
    for bad in (float("nan"), float("inf"), complex(float("nan"), 0.0)):
        with pytest.raises(sr.SourceReflectionRefused):
            sr.Termination(name="bad", gamma=bad,
                           provenance_route="analytic-closed-form",
                           provenance_citation="cite", record="rec")


# ---------------------------------------------------------------------------
# a2 -- an honest set inside the 1e-6 floor, with its own numbers
# ---------------------------------------------------------------------------
def test_a2_honest_set_lands_inside_the_declared_floor():
    results = benign_set()
    assert len(results) == 3
    assert [r.state for r in results] == ["PASS-AGREEMENT"] * 3
    assert all(r.eligible for r in results)
    assert all(r.plane == PLANE for r in results)

    short, load, offset = results
    assert short.delta_magnitude == 0.0 and short.delta_phase == 0.0
    assert short.delta_magnitude_bars == 0.0
    assert load.delta_magnitude < 2e-16
    assert load.delta_phase < 2e-16
    # the pairs are superposed now (v = A*(1+g), i = A*(1-g)/Z0) instead of being
    # built from an impedance, so the band ratio's last bit moves: measured 2.2204e-16
    # for the offset standard, one ulp of the reflection and still ten orders inside
    # the 1e-6 floor this arm is about (it was < 2e-16 on the impedance-built pair)
    assert offset.delta_magnitude < 4.5e-16

    for r in results:
        assert r.gamma_standard == r.__getattribute__("gamma_standard")
        assert r.magnitude_bar_acceptance.width == FLOOR
        assert r.phase_bar == FLOOR
        # the bar C8 was handed, carried whole: a width with the basis it was
        # declared for and the unit it is measured in
        assert r.magnitude_bar_acceptance.basis == WE_DO_NOT_ACCEPT
        assert r.magnitude_bar_acceptance.units == sr.MAGNITUDE_BAR_UNITS
        # and C8 measures no source uncertainty of its own: the field C7 consumes
        # is left empty by this gate
        assert r.magnitude_bar_uncertainty is None
        assert r.delta_magnitude <= FLOOR and abs(r.delta_phase) <= FLOOR
        assert r.band["n_bins"] == 6 and r.band["k_min"] == 7 and r.band["k_max"] == 12
        assert r.c1_bar_ohm == pytest.approx(0.2037474753929583, rel=1e-12)

    # C1's own instrument bar on |Gamma| -- context, not this gate's bar
    assert short.c1_bar_gamma == pytest.approx(0.008485281374238573, rel=1e-9)
    assert load.c1_bar_gamma == pytest.approx(0.0012454493815962316, rel=1e-9)
    assert offset.c1_bar_gamma == pytest.approx(0.0067394394716019735, rel=1e-9)
    # the 1e-6 floor is the resolution of the ALGEBRA, four orders inside C1's bar
    assert load.c1_bar_gamma > 1000.0 * FLOOR
    assert sr.FLOOR_IS_NOT_A_BAR.strip()
    # the report's own words carry the numbers, not a verdict adjective
    assert "0.35" in load.reason or "6.2" in load.reason or "=%" not in load.reason


# ---------------------------------------------------------------------------
# a3 -- four states stay four states; the page is printed from fields
# ---------------------------------------------------------------------------
def test_a3_the_four_states_are_kept_apart():
    assert tuple(sr.STATES) == ("PASS-AGREEMENT", "FAIL-DISAGREEMENT",
                               "FAIL-NO-MEASUREMENT", "INDETERMINATE")

    results = benign_set(acceptance_width=0.0)
    # a zero-width bar is INDETERMINATE, never agreement, and its bars are infinite
    assert [r.state for r in results] == ["INDETERMINATE"] * 3
    assert all(not r.eligible for r in results)
    assert all(math.isinf(r.delta_magnitude_bars) for r in results)

    results = benign_set(phase_bar=0.0)
    assert [r.state for r in results] == ["INDETERMINATE"] * 3
    assert all(math.isinf(r.delta_phase_bars) for r in results)

    # FAIL-DISAGREEMENT: the blindness arm, measured, is a disagreement
    blind = _pair_from_gamma(G_LOAD, Z0, current_scale=1.01)
    result = sr.verdict(evidence=[(blind, LOAD)],
                        acceptance_bar=floor_acceptance(),
                        phase_bar=FLOOR, port_plane=PLANE)[0]
    assert result.state == "FAIL-DISAGREEMENT" and not result.eligible
    assert result.delta_magnitude_bars == pytest.approx(4914.961958, rel=1e-6)

    # FAIL-NO-MEASUREMENT is a declared state, and it is UNREACHABLE through this
    # public surface -- not merely untested.  Every upstream input is validated
    # finite (Termination refuses a non-finite Gamma), and the one route that could
    # carry a non-finite ratio -- a series whose carried energy overflows -- is
    # refused by C1 BEFORE any Gamma exists.  Demonstrated, not asserted:
    #
    #   overflowing = pair(ANA * zof(G_LOAD), ANA * 1e160)
    #   pairing = c1.check_pairing(overflowing)   -> ok False, carried_current fails
    #
    # That upstream refusal is *why* the state is unreachable: a number that is not
    # a number never enters the comparison, so it can never be graded as agreement
    # either.  CHARACTERISATION, not evidence of a fault caught.
    assert "FAIL-NO-MEASUREMENT" in sr.STATES
    assert all(r.state != "FAIL-NO-MEASUREMENT" for r in benign_set())

    for scale in (1e160, 1e200):
        overflowing = _pair_from_gamma(G_LOAD, Z0, current_scale=scale)
        pairing = c1.check_pairing(overflowing)
        assert pairing["ok"] is False
        assert set(pairing["failed"]) & {"carried_current", "finite"}
        with pytest.raises(sr.SourceReflectionRefused) as excinfo:
            sr.measure_gamma(overflowing)
        assert str(excinfo.value).strip()
        with pytest.raises(sr.SourceReflectionRefused):
            sr.verdict(evidence=[(overflowing, LOAD)],
                       acceptance_bar=floor_acceptance(),
                       phase_bar=FLOOR, port_plane=PLANE)

    # the page: one line per result, plus a summary, plus the header when asked
    page = sr.format_report(benign_set())
    headed = sr.format_report(benign_set(), header="C8 -- gate report")
    assert headed.splitlines()[0] == "C8 -- gate report"
    assert len(headed.splitlines()) == len(page.splitlines()) + 1
    for r in benign_set():
        assert r.standard in page
    assert len(sr.format_report([]).splitlines()) == 2

    # the report record is a data structure, not a sentence: 27 fields -- the 25 the
    # C8 gate itself needs, plus the two TRAILING defaulted ones that a bar needs to
    # be a claim two readers can tell apart: the grade bar C8 ACCEPTED, and the
    # source uncertainty the downstream door (C7) CONSUMES.  C8's own verdict reads
    # the first; the second is a field this gate leaves None, and the two are
    # deliberately NOT one number wearing two roles
    assert len(sr.GammaMeasurement._fields) == 27
    assert sr.GammaMeasurement._fields[-2:] == ("magnitude_bar_acceptance",
                                                "magnitude_bar_uncertainty")
    assert "delta_magnitude_bars" in sr.GammaMeasurement._fields
    assert "delta_phase_bars" in sr.GammaMeasurement._fields


# ---------------------------------------------------------------------------
# a4 -- CHARACTERISATION (INABILITY): no referral, no de-embedding, no constant
# ---------------------------------------------------------------------------
def test_a4_no_referral_or_propagation_constant_path_exists():
    params = inspect.signature(sr.verdict).parameters
    assert list(params) == ["evidence", "acceptance_bar", "phase_bar", "port_plane"]
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in params.values())
    assert params["port_plane"].default is None
    assert params["acceptance_bar"].default is inspect.Parameter.empty
    assert params["phase_bar"].default is inspect.Parameter.empty
    # the bar to be accepted is a BAR, not a number: the annotation names the type
    # the gate demands, so a float cannot arrive here unnoticed
    assert str(params["acceptance_bar"].annotation) in (sr.AcceptanceBar,
                                                         "AcceptanceBar")

    # there is no referral, de-embedding or propagation-constant surface at all:
    # a qualified referral therefore cannot be returned as a term -- the module
    # refuses instead of refereeing.
    names = [name.lower() for name in dir(sr)]
    for needle in ("refer", "deembed", "de_embed", "propagat", "rotation", "shift"):
        assert not [name for name in names if needle in name], needle

    # the licence's own refusal names the C6 route it does not take
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[], acceptance_bar=floor_acceptance(),
                   phase_bar=FLOOR, port_plane=PLANE)
    assert str(excinfo.value).strip() and sr.NO_TERMINATION.strip()


# ---------------------------------------------------------------------------
# a5 -- a unity-only evidence set is REFUSED, not passed
# ---------------------------------------------------------------------------
def test_a5_a_unity_only_set_is_refused_not_passed():
    # a short alone: |Gamma| = 1 everywhere, blind to a current-channel scale
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[(SHORT_PAIR, SHORT)],
                   acceptance_bar=floor_acceptance(),
                   phase_bar=FLOOR, port_plane=PLANE)
    assert sr.UNITY_ONLY.split(".")[0] in str(excinfo.value)

    # two unity standards are still unity-only
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[(SHORT_PAIR, SHORT), (OFFSET_PAIR, OFFSET_SHORT)],
                   acceptance_bar=floor_acceptance(),
                   phase_bar=FLOOR, port_plane=PLANE)
    assert sr.UNITY_ONLY.split(".")[0] in str(excinfo.value)

    # one measured non-unity termination is enough to license the gate
    results = sr.verdict(evidence=[(SHORT_PAIR, SHORT), (LOAD_PAIR, LOAD)],
                         acceptance_bar=floor_acceptance(),
                         phase_bar=FLOOR, port_plane=PLANE)
    assert [r.state for r in results] == ["PASS-AGREEMENT"] * 2


# ---------------------------------------------------------------------------
# a6 -- blind exactly where the licence says blind, falsifying where it says so
# ---------------------------------------------------------------------------
def test_a6_blind_at_the_unity_standard_falsifiable_at_the_load():
    # s = 1.01 on the CURRENT channel: Gamma = (V - s Z0 I)/(V + s Z0 I)
    scaled = 1.01
    short_g, _b, _p = sr.measure_gamma(
        _pair_from_gamma(SHORT.gamma, Z0, current_scale=scaled))
    assert abs(short_g) == 1.0
    assert abs(short_g - SHORT.gamma) == 0.0            # EXACTLY blind, not small

    load_g, _b, _p = sr.measure_gamma(
        _pair_from_gamma(G_LOAD, Z0, current_scale=scaled))
    delta = abs(load_g - G_LOAD)
    assert delta == pytest.approx(4.914961958e-03, rel=1e-6)
    assert delta / FLOOR == pytest.approx(4914.961958, rel=1e-6)
    assert abs(load_g) == pytest.approx(0.346671132, rel=1e-8)
    phase_delta = abs(math.remainder(math.atan2(load_g.imag, load_g.real)
                                     - math.atan2(G_LOAD.imag, G_LOAD.real),
                                     2.0 * math.pi))
    assert phase_delta == pytest.approx(1.038097863e-02, rel=1e-6)

    # in one set the short passes and the load does not, so the set is not eligible
    results = sr.verdict(evidence=[(_pair_from_gamma(SHORT.gamma, Z0,
                                                    current_scale=scaled), SHORT),
                                   (_pair_from_gamma(G_LOAD, Z0,
                                                     current_scale=scaled), LOAD)],
                         acceptance_bar=floor_acceptance(),
                         phase_bar=FLOOR, port_plane=PLANE)
    assert results[0].state == "PASS-AGREEMENT"
    assert results[1].state == "FAIL-DISAGREEMENT"
    assert not any(r.eligible for r in results if r.standard == "load")


# ---------------------------------------------------------------------------
# a7 -- a reflection without a plane is not a reflection
# ---------------------------------------------------------------------------
def test_a7_the_plane_is_named_or_the_verdict_is_refused():
    with pytest.raises(sr.PlaneRefused) as excinfo:
        sr.verdict(evidence=[(LOAD_PAIR, LOAD)],
                   acceptance_bar=floor_acceptance(), phase_bar=FLOOR)
    assert sr.PLANE_NOT_PORT.split(".")[0] in str(excinfo.value)

    with pytest.raises(sr.PlaneRefused) as excinfo:
        sr.verdict(evidence=[(LOAD_PAIR, LOAD)],
                   acceptance_bar=floor_acceptance(),
                   phase_bar=FLOOR, port_plane="port-B")
    assert "probe plane of the record is 'port-A'" in str(excinfo.value)

    # the record's own plane is carried into every result, never assumed
    assert {r.plane for r in benign_set()} == {PLANE}


# ---------------------------------------------------------------------------
# a8 -- CHARACTERISATION (INABILITY): a common scale is invisible everywhere
# ---------------------------------------------------------------------------
def test_a8_a_common_scale_on_both_channels_is_invisible_at_every_termination():
    deltas = {}
    for factor in (1.01, 1.20, 3.00):
        set_results = sr.verdict(
            evidence=[(_pair_from_gamma(SHORT.gamma, Z0, amp=ANA * factor), SHORT),
                      (_pair_from_gamma(G_LOAD, Z0, amp=ANA * factor), LOAD),
                      (_pair_from_gamma(G_OFFSET, Z0, amp=ANA * factor), OFFSET_SHORT)],
            acceptance_bar=floor_acceptance(),
            phase_bar=FLOOR, port_plane=PLANE)
        assert [r.state for r in set_results] == ["PASS-AGREEMENT"] * 3
        deltas[factor] = max(r.delta_magnitude for r in set_results)

    # the residual is last-ulp noise from scaling each series separately
    # (measured: |dGamma| = 6.21e-17 at factor 1.01, above 2.3e-16 at 3.00); the
    # physics claim is that the scale sits ten orders inside the 1e-6 floor, so
    # 1e-15 is the honest bound and 2.3e-16 was one ulp too tight
    assert all(value < 1e-15 for value in deltas.values())
    assert max(deltas.values()) < 1e-15
    # it divides out of Z = V/I, so the gate cannot test it from a V/I pair at all
    assert sr.COMMON_SCALE_IS_INVISIBLE.strip()


# ---------------------------------------------------------------------------
# a9 -- a pair C1 refuses is a refusal here, with C1's reason verbatim
# ---------------------------------------------------------------------------
def test_a9_a_c1_refusal_is_a_refusal_here_not_a_state():
    bad = _pair_from_gamma(G_LOAD, Z0, i_dt=DT * 1.001)
    assert c1.check_pairing(bad)["ok"] is False
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.measure_gamma(bad)
    assert "same_dt" in str(excinfo.value)

    # and it never reaches a state: the verdict refuses before forming a Gamma
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[(bad, LOAD)], acceptance_bar=floor_acceptance(),
                   phase_bar=FLOOR, port_plane=PLANE)
    assert "same_dt" in str(excinfo.value)


# ---------------------------------------------------------------------------
# a10 -- a correction is its own term with its own bar, never folded in
# ---------------------------------------------------------------------------
def test_a10_a_corrected_gamma_is_its_own_term_with_its_own_bar():
    correction = sr.correct_gamma(G_OBS, source_reflection=GS, source_bar=FLOOR)
    assert correction.gamma_observed == G_OBS
    assert correction.corrected == GT_TRUE              # exact to the float
    assert correction.corrected != correction.gamma_observed
    assert correction.term == pytest.approx(0.054030938678522544 + 0.08168745650154491j,
                                            rel=1e-12, abs=1e-30)
    assert abs(correction.term - (-G_OBS ** 2 * GS / (1.0 + G_OBS * GS))) < 1e-16
    assert abs(correction.term) == pytest.approx(9.793969e-02, rel=1e-6)
    # the bar travels with the term; it is not the 1e-6 floor of the observation
    assert correction.bar == pytest.approx(2.725000000e-07, rel=1e-9)
    assert correction.bar < FLOOR              # weighted by |Gobs|^2/|1+Gobs Gs|^2
    first_order = abs(G_OBS) ** 2 * FLOOR
    assert first_order == pytest.approx(2.873524e-07, rel=1e-6)
    assert correction.bar / first_order == pytest.approx(0.9484, rel=1e-3)
    assert correction.source_bar == FLOOR and correction.source_reflection == GS
    assert correction.reason.strip()


# ---------------------------------------------------------------------------
# a11 -- every way of correcting without a bar, or through a singularity, refuses
# ---------------------------------------------------------------------------
def test_a11_a_correction_without_a_bar_or_through_a_singularity_is_refused():
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.correct_gamma(G_OBS, source_reflection=GS, source_bar=None)
    assert sr.CORRECTION_WITHOUT_BAR.split(".")[0] in str(excinfo.value)

    with pytest.raises(TypeError):
        sr.correct_gamma(G_OBS, source_reflection=GS)

    for observed, source in ((-1.0 + 0j, 1.0 + 0j), (1.0 + 0j, -1.0 + 0j)):
        with pytest.raises(sr.SourceReflectionRefused) as excinfo:
            sr.correct_gamma(observed, source_reflection=source, source_bar=FLOOR)
        assert sr.SINGULAR_CORRECTION.split(".")[0] in str(excinfo.value)


# ---------------------------------------------------------------------------
# a12 -- CHARACTERISATION: a real pair at a 1e-6 floor carries an envelope bias
# ---------------------------------------------------------------------------
def test_a12_a_real_pair_at_a_microscopic_floor_carries_an_envelope_bias():
    # the module docstring's own recipe: uncentered exponential envelope
    cases = {48.0 + 4.0j: 5.078418e-03,
             zof(G_LOAD): 2.668156e-02,
             312.8j: 3.881291e-02}
    for z, expected in cases.items():
        gamma, _band, _pairing = sr.measure_gamma(realpair(z))
        delta = abs(gamma - gz(z))
        assert delta == pytest.approx(expected, rel=1e-4)

    # a REAL impedance is recovered without bias: the bias is in the reactance
    real_z = 99.74161488461539
    gamma, _band, _pairing = sr.measure_gamma(realpair(real_z))
    assert abs(gamma - gz(real_z)) == pytest.approx(1.121252e-16, abs=1e-18)

    # an analytic pair on the same envelope is at the float floor
    for z in cases:
        gamma, _band, _pairing = sr.measure_gamma(_pair_from_gamma(gz(z), Z0))
        # measured: 1.6e-16, two ulp of the reflection -- the pair is superposed rather
        # than built from the impedance, which moves this by well under an ulp (was
        # < 1.2e-16 when the pair was ``ANA * z`` and V/I was identically z)
        assert abs(gamma - gz(z)) < 2.3e-16

    # so the bias is a property of the ENVELOPE's spectral tails, not of "a real
    # record": the gaussian envelope on the same impedances is 1e7 times smaller
    for z, exponential_bias in cases.items():
        z = complex(z)
        gaussian_pair = pair(ENV * (z.real * np.cos(W0 * _t) - z.imag * np.sin(W0 * _t)),
                             ENV * np.cos(W0 * _t))
        gamma, _band, _pairing = sr.measure_gamma(gaussian_pair)
        assert abs(gamma - gz(z)) < 1e-3 * exponential_bias or abs(gamma - gz(z)) < 1e-8


# ---------------------------------------------------------------------------
# a13 -- CHARACTERISATION: the docstring's own bias law is contradicted
# ---------------------------------------------------------------------------
def test_a13_the_docstring_bias_law_is_contradicted_by_its_own_recipe():
    z = 48.0 + 4.0j
    taus = (TAU / 2.0, TAU, TAU * 2.0, TAU * 4.0)
    biases = []
    for tau in taus:
        env = np.exp(-_t_un / tau)
        series = env * (z.real * np.cos(W0 * _t_un) - z.imag * np.sin(W0 * _t_un))
        gamma, _band, _pairing = sr.measure_gamma(pair(series, env * np.cos(W0 * _t_un)))
        biases.append(abs(gamma - gz(z)))

    assert biases[0] == pytest.approx(1.078231e-02, rel=1e-4)
    assert biases[1] == pytest.approx(5.078418e-03, rel=1e-4)
    assert biases[2] == pytest.approx(2.473097e-03, rel=1e-4)
    assert biases[3] == pytest.approx(1.237360e-03, rel=1e-4)

    # bias * (w0 tau) is constant to ~9 %, i.e. the bias falls as 1/(w0 tau)
    products = [bias * W0 * tau for bias, tau in zip(biases, taus)]
    assert max(products) / min(products) < 1.1
    assert products[0] == pytest.approx(0.047315, rel=1e-3)
    assert products[3] == pytest.approx(0.043438, rel=1e-3)

    # ... NOT as 1/(w0 tau)^2, as the module docstring states: that product moves
    # by a factor of 7.3 over the same four envelopes, and "~1.3 %" is nowhere.
    squares = [bias * (W0 * tau) ** 2 for bias, tau in zip(biases, taus)]
    assert max(squares) / min(squares) > 7.0
    assert max(biases) < 1.3e-02 and min(biases) > 1.0e-03


# ---------------------------------------------------------------------------
# a14 -- no record in this tree discharges C8
# ---------------------------------------------------------------------------
def test_a14_no_record_in_this_tree_discharges_c8():
    root = pathlib.Path(__file__).resolve().parents[1]

    # the module refuses to manufacture a standard from a tree artefact, by name
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.standard_for_tree_artefact()
    assert sr.NO_RECORD_AVAILABLE.split(".")[0] in str(excinfo.value)
    with pytest.raises(sr.SourceReflectionRefused):
        sr.standard_for_tree_artefact("artifacts/load_trace_A.npz")

    # the only load traces in the tree carry three keys and none of C1's seven
    with np.load(root / "artifacts" / "load_trace_A.npz") as npz:
        keys = sorted(npz.files)
    assert keys == ["load_i", "load_t_ns", "load_v"]
    assert not set(keys) & set(c1.CAPTURE_SCHEMA)
    with pytest.raises(c1.PairingRefused) as excinfo:
        c1.pair_from_capture(str(root / "artifacts" / "load_trace_A.npz"))
    missing = [name for name in c1.CAPTURE_SCHEMA if name not in keys]
    assert len(missing) == len(c1.CAPTURE_SCHEMA)
    for name in c1.CAPTURE_SCHEMA:
        assert name in str(excinfo.value)

    # the load's expected reflection is a run-deck input in this library's own run
    with np.load(root / "artifacts" / "live_run.npz") as npz:
        assert float(npz["load_ohm"]) == 50.0
    # and the one "known termination" artefact is the same codebase's fields
    assert (root / "evidence" / "termination").is_dir()


# ---------------------------------------------------------------------------
# a15 -- importing this module does not drag in the study stack
# ---------------------------------------------------------------------------
def test_a15_import_hygiene():
    # Measured in a clean interpreter, not in this one.  pytest has already
    # imported whatever the session needed before this test runs, so a lookup in
    # THIS `sys.modules` answers a question about the session's history rather
    # than about the import edge: any earlier test that touched emfit.studies --
    # or that left it behind -- decides the answer.  A subprocess that imports
    # only emfit.source_reflection is the same measurement a fresh `python3 -c`
    # makes, and it is the one the claim is about.
    probe = subprocess.run(
        [sys.executable, "-c",
         "import sys, emfit.source_reflection; "
         "print('emfit.studies' in sys.modules)"],
        capture_output=True, text=True,
        cwd=str(pathlib.Path(__file__).resolve().parents[1]))
    assert probe.returncode == 0, probe.stderr
    assert probe.stdout.strip() == "False"
    import emfit.source_reflection as reimported
    assert reimported is sr
    assert len(sr.__all__) == 27
    assert len(set(sr.__all__)) == 27
    for name in ("PROVENANCE_ROUTES", "STATES", "Termination", "GammaMeasurement",
                 "measure_gamma", "verdict", "correct_gamma",
                 "standard_for_tree_artefact", "format_report"):
        assert name in sr.__all__

    # A second subprocess used to sit here -- `python -c "import emfit.studies"`,
    # asserted to exit non-zero with "RuntimeError" on stderr.  What it measured was
    # the kernel, not this module: `emfit.studies` reaches emfit/evolve.py:324
    # (`_KERNEL = _load_kernel()`), and the `except` branch at emfit/evolve.py:252-270
    # raises at emfit/evolve.py:259 when an emfit_core extension file is on disk but
    # not importable by that interpreter (studies.py:49 -> nearfield.py:119 ->
    # scatter.py:87 -> evolve.py:324).  Measured on this tree the same command exits 1
    # with that RuntimeError when build/cpp is off PYTHONPATH and exits 0 when it is on
    # it, so the assertion held only while the compiled kernel was unreachable from
    # sys.path -- a statement about the environment, not about C8.  The import edge it
    # named is carried by the static read below, which is the only way to see an edge
    # hidden inside `try: import ... except ImportError:` at all: such an edge is
    # absent from sys.modules whenever the swallowing branch ran, so no probe of
    # sys.modules can tell "not imported" from "import failed quietly".
    import ast

    def _imports_the_module_makes(source_path):
        """Every import target executed by `import emfit.source_reflection`."""
        targets = []

        def walk(node):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef,
                                      ast.ClassDef, ast.Lambda)):
                    continue  # runs when called, not when this module is imported
                if isinstance(child, ast.Import):
                    targets.extend(alias.name for alias in child.names)
                elif isinstance(child, ast.ImportFrom):
                    if child.level:
                        base = "emfit" if child.module is None else "emfit." + child.module
                    else:
                        base = child.module or ""
                    targets.append(base)
                    targets.extend(base + "." + alias.name
                                   for alias in child.names if alias.name != "*")
                walk(child)

        walk(ast.parse(source_path.read_text()))
        return targets

    study_edge = [target
                  for target in _imports_the_module_makes(pathlib.Path(sr.__file__))
                  if target == "emfit.studies" or target.startswith("emfit.studies.")]
    assert study_edge == [], study_edge


# ---------------------------------------------------------------------------
# a16 -- MUTATION: the reference impedance is not shared, so it is not cancelled
# ---------------------------------------------------------------------------
def test_a16_c8_mutation_z0_the_reference_impedance_is_visible_at_the_load():
    """A wrong ``Z0`` on the production side moves the measured Gamma.

    The pair is built once, on the LITERAL :data:`Z0` transcribed from
    ``emfit/pulse_probe_pairing.py:211``, and is not rebuilt while the constant the
    reduction actually reads (``c1.Z0_SECTION_OHM``, looked up as a module attribute
    at call time in ``emfit/source_reflection.py:537``, ``:542`` and ``:543``) is
    patched, so an error there can only show up in the Gamma that comes back.

    Under the old shared-constant fixture this mutation was INVISIBLE: the pair was
    built with ``zof()`` on ``c1.Z0_SECTION_OHM`` and the expectation was built on
    the same constant, so the error cancelled in ``gz(zof(G)) == G`` and a2/a6 stayed
    green.  That is the defect this arm closes; the ``phantom`` pair below
    re-demonstrates the blindness on the same mutation.
    """
    honest = _pair_from_gamma(G_LOAD, Z0)
    gamma, _band, _pairing = sr.measure_gamma(honest)
    assert abs(gamma - G_LOAD) < 1e-15          # the honest chain lands on the standard

    z_expected = Z0 * (1.0 + G_LOAD) / (1.0 - G_LOAD)   # the test's own expression, once

    original = c1.Z0_SECTION_OHM                # what production reads, at call time
    mutated = original * 1.01
    try:
        c1.Z0_SECTION_OHM = mutated
        wrong, _band, _pairing = sr.measure_gamma(honest)
        graded = sr.verdict(evidence=[(honest, LOAD)],
                            acceptance_bar=floor_acceptance(),
                            phase_bar=FLOOR, port_plane=PLANE)[0]
        # the OLD fixture on the same mutation: pair rebuilt on the mutated constant,
        # expectation on that same constant -- the error cancels to the last bit
        phantom, _band, _pairing = sr.measure_gamma(_pair_from_gamma(G_LOAD, mutated))
    finally:
        c1.Z0_SECTION_OHM = original
    assert c1.Z0_SECTION_OHM == original        # restored, whatever happened above

    # measured on this tree: 48.0237405 -> 48.503977905 ohm (1 % high) moves
    # Gamma_load by 4.9e-3 -- some 4900 of the 1e-6 algebra-floor bars -- and the
    # impedance the test forms from that Gamma by ~0.8 ohm.
    drift = abs(wrong - G_LOAD)
    z_returned = Z0 * (1.0 + wrong) / (1.0 - wrong)
    assert 1e-3 < drift < 1e-2
    assert drift / FLOOR > 1000.0
    assert abs(z_returned - z_expected) > 0.5   # stated tolerance, in ohm
    assert graded.state == "FAIL-DISAGREEMENT" and not graded.eligible

    # and the shared-constant fixture is blind to the very same mutation
    assert abs(phantom - G_LOAD) < 1e-15


# ---------------------------------------------------------------------------
# a17 -- MUTATION: the generator's own algebra is wrong, so the chain can fail
# ---------------------------------------------------------------------------
def test_a17_c8_mutation_generator_a_wrong_pair_does_not_return_the_standard():
    """A wrong forward model is not silently inverted back to the declared Gamma.

    One sign in the current wave -- ``i = amp*(1 + gamma)/z0`` instead of
    ``amp*(1 - gamma)/z0`` -- makes ``V/I`` identically ``z0``, so the reduction
    returns ``Gamma = 0`` for a standard declared at ``|Gamma| = 0.35``.  Nothing in
    the chain repairs it: the returned value is wrong by the whole standard, which is
    the capability a2 on its own could not demonstrate.
    """
    wrong_pair = pair(ANA * (1.0 + G_LOAD),
                      ANA * (1.0 + G_LOAD) / Z0)   # the defect: (1 + gamma), not (1 - gamma)
    gamma, _band, _pairing = sr.measure_gamma(wrong_pair)

    # measured on this tree: the reduction returns 0 (to the float floor) where the
    # standard is 0.35*exp(-0.7j), i.e. a drift of 0.35 = |Gamma_load|.
    assert abs(gamma) < 1e-12
    drift = abs(gamma - G_LOAD)
    assert drift == pytest.approx(abs(G_LOAD), rel=1e-9)
    assert drift > 1e-3                          # stated tolerance: 1000 bars of 1e-6

    graded = sr.verdict(evidence=[(wrong_pair, LOAD)],
                        acceptance_bar=floor_acceptance(),
                        phase_bar=FLOOR, port_plane=PLANE)[0]
    assert graded.state == "FAIL-DISAGREEMENT" and not graded.eligible


# ===========================================================================
# GATE C7 -- ``emfit/terminated_source.py``: a bar is DECLARED, then the
# PEC-versus-terminated shift is bounded by it.
#
# Appended below the C8 block; the C8 arms, its helpers and its module-level
# constants above are untouched.  The C7 arms carry their own prefix
# (``test_c7_a1`` .. ``test_c7_a11``) and reuse the rig above -- ``pair``,
# ``standard``, ``benign_set``, ``gz``/``zof``, ``G_LOAD``, ``FLOOR`` --
# rather than inventing geometry or a second source-measurement shape.
#
# A C7 pass is a licensed CLAIM, not a measurement: it says R_src matters less
# than the bar declared for this claim.  R_src's own value is C8's subject, so
# the C8 measurement consumed here is the real ``GammaMeasurement`` that
# ``benign_set()`` returns (``verdict`` on three declared standards, no solver,
# no ``emfit.studies``).
#
# CHARACTERISATION ARM: c7_a8 states what this gate and the frozen text CANNOT do.
# It is not evidence that a fault was caught, and no later turn may cite it as such:
# an error common to both runs cancels in the difference, so C7 cannot test a common
# error at all.
#
# c7_a9 is the opposite shape: it MEASURES that a pure phase rotation is caught (the
# graded quantity is the magnitude of a complex difference, so a phase rotation is not
# invisible), and it pins that the phase bar is gone from the caller-facing surface --
# a bar nobody compares is worse than no bar.
# ===========================================================================
import ast
import re

from emfit import terminated_source as c7


def c7_literal(template):
    """The longest literal segment of a refusal template (the part that is not a field).

    Asserting this, rather than a hand-copied sentence, keeps an arm tied to the
    NAMED constant: edit the constant and the assertion follows it, emit a
    different constant at the raise site and the arm fails.
    """
    return max(re.split(r"\{[^}]*\}", template), key=len).strip()


#: The claim the bar is declared FOR.  The amendment's objection is that a bare
#: number is an argument; the answer is not to move the argument onto the bar.
C7_BASIS = ("the claim under test quotes a port reflection to two digits, so a "
            "PEC-versus-terminated shift in |Gamma| below one part in a hundred "
            "does not move it -- C7 must show R_src matters less than this bar")

#: A 2 % change in the impedance seen at the plane, expressed as a reflection
#: through the house's own Z0 algebra rather than as invented geometry.
C7_IMPEDANCE_SHIFT = 0.02
G_PEC = G_LOAD                                # the declared load on Z0 of record
G_TERM = gz(zof(G_LOAD) * (1.0 + C7_IMPEDANCE_SHIFT))

#: The two defining records.  Distinct objects AND distinct identities, so no
#: arm books one capture as two runs by accident.
C7_RECORD_PEC = {"artifact": "pec_default_run.npz", "case": "pec-default"}
C7_RECORD_TERM = {"artifact": "terminated_source_run.npz", "case": "terminated"}


def c7_bar(width, basis=C7_BASIS):
    """A bar declared for the claim named by ``basis`` -- the only way to make one."""
    return c7.declare_shift_bar(width, basis)


def c7_run(label, kind, gamma, record_id, record=None):
    """One run: its Gamma, which kind it is, and the record it came from."""
    return c7.RunReflection(label=label, kind=kind, gamma=gamma,
                            record_id=record_id, record=record)


def c7_runs(gamma_pec=G_PEC, gamma_terminated=G_TERM, **overrides):
    """The two runs of one case: the PEC default and the terminated source."""
    # defaults are one well-formed case; ``overrides`` varies one field at a time
    fields = dict(pec_label="pec-default", pec_kind=c7.PEC, pec_gamma=gamma_pec,
                  pec_id="record-pec", pec_record=C7_RECORD_PEC,
                  term_label="terminated-source", term_kind=c7.TERMINATED,
                  term_gamma=gamma_terminated, term_id="record-term",
                  term_record=C7_RECORD_TERM)
    fields.update(overrides)
    return (c7_run(fields["pec_label"], fields["pec_kind"], fields["pec_gamma"],
                   fields["pec_id"], fields["pec_record"]),
            c7_run(fields["term_label"], fields["term_kind"], fields["term_gamma"],
                   fields["term_id"], fields["term_record"]))


#: C8's measurement of the LOAD standard: a number, a physical basis, an
#: uncertainty, and C8's own PASS-AGREEMENT.  This is the record C7 consumes.
#:
#: THE WIDTH C7 CONSUMES IS A DECLARED TYPE B BAR, NOT THE ALGEBRA FLOOR.  The
#: record carries TWO bars, in two fields with two types: C8's ACCEPTANCE bar
#: (``magnitude_bar_acceptance``), which ``benign_set`` declares at width
#: :data:`FLOOR` -- that is C8's business, and the seventeen C8 arms are
#: written against it -- and the UNCERTAINTY bar
#: (``magnitude_bar_uncertainty``), which is the one C7's consumer reads and
#: the one declared below.  C7's door REFUSES the floor width as an
#: uncertainty (``emfit/terminated_source.py``: ``ALGEBRA_FLOOR`` /
#: ``SOURCE_BAR_IS_THE_FLOOR``), because the floor is the resolution of a
#: noiseless algebra and not a measurement uncertainty; a width one gate may
#: ACCEPT is not a width the other may CONSUME.  So the fixture is rewired
#: HERE, at the single place C7 reads a source, and NOT inside ``benign_set``:
#: rewiring the shared helper would move all seventeen C8 arms to cover one
#: gate's rule.
#:
#: The width is C1's declared bar on the section impedance, propagated through
#: ``dGamma/dZ = 2 Z0/(Z + Z0)^2`` on this record's OWN ``z_measured``.  It is
#: computed below from the LITERAL :data:`Z0` of this file, so it shares no symbol
#: with either production module, and it is cross-checked (in c7_a11) against the
#: propagation ``emfit/source_reflection.py`` reports beside the same measurement
#: (``c1_bar_gamma``).
#:
#: Its basis and its unit travel with it: a width is a claim, and a claim states
#: where it comes from and what it is measured in (``|Gamma|``, dimensionless and
#: said so).
C1_BAR_OHM = 3.0 * math.sqrt(2.0) * 1.0e-3 * Z0   # c1.section_impedance_bar() [ohm]

C7_SOURCE_BASIS = (
    "TYPE B, declared before the run and never fitted to it: C1's stated bar on the "
    "section impedance (a declared 0.1 % per-probe amplitude noise at k = 3, giving "
    "0.2037474753929583 ohm on 48.0237405 ohm -- emfit/pulse_probe_pairing.py:211, "
    "213-225, 330-350), propagated to a bar on |Gamma| through "
    "dGamma/dZ = 2*Z0/(Z + Z0)^2 at this record's own z_measured. Not a measured "
    "certificate, not this gate's residual, and not the 1e-6 algebra floor")


def _c1_bar_gamma(z):
    """|dGamma/dZ| * C1's bar on Z, on the LITERAL Z0 -- the Type B width C7 consumes."""
    return abs(2.0 * Z0 / (complex(z) + Z0) ** 2) * C1_BAR_OHM


_C7_LOAD = benign_set()[1]
C7_SOURCE = _C7_LOAD._replace(
    magnitude_bar_uncertainty=sr.declare_uncertainty_bar(
        _c1_bar_gamma(_C7_LOAD.z_measured), C7_SOURCE_BASIS))


def c7_grade(bar, runs=None, source="__default__"):
    """One graded comparison, with the well-formed inputs as the default."""
    pec, term = c7_runs() if runs is None else runs
    return c7.check_shift(shift_bar=bar, pec=pec, terminated=term,
                          source_measurement=C7_SOURCE if source == "__default__"
                          else source)



def c7_say(tag, result):
    """Print every measured number of one grading beside the bar it was judged against."""
    bars = "%.3f" % result.shift_in_bars if math.isfinite(result.shift_in_bars) else "inf"
    print("\nC7 %-22s shift=%.6e  bar=%.6e  shift_in_bars=%s  "
          "|dt|-|dp|=%.6e  state=%-18s eligible=%s"
          % (tag, result.shift, result.shift_bar, bars, result.delta_magnitudes,
             result.state, result.eligible))


# ---------------------------------------------------------------------------
# c7_a1 -- a bar cannot arrive by omission: it is structural, not conventional
# ---------------------------------------------------------------------------
def test_c7_a1_a_bar_cannot_arrive_by_omission():
    sig = inspect.signature(c7.check_shift)
    assert list(sig.parameters) == ["shift_bar", "pec", "terminated",
                                    "source_measurement"]
    for name, param in sig.parameters.items():
        assert param.kind is inspect.Parameter.KEYWORD_ONLY, name
    # no default to fall back on: an omitted bar is a bound the claimant never made
    assert sig.parameters["shift_bar"].default is inspect.Parameter.empty

    pec, term = c7_runs()
    # no positional route either -- the whole signature is keyword-only
    with pytest.raises(TypeError):
        c7.check_shift(c7_bar(0.05), pec, term, C7_SOURCE)

    with pytest.raises(TypeError) as excinfo:
        c7.check_shift(pec=pec, terminated=term, source_measurement=C7_SOURCE)
    assert "shift_bar" in str(excinfo.value)
    assert "keyword-only" in str(excinfo.value)

    # the same at the only public constructor of a bar
    with pytest.raises(TypeError) as excinfo:
        c7.declare_shift_bar(basis=C7_BASIS)
    assert "value" in str(excinfo.value)
    assert inspect.signature(c7.declare_shift_bar).parameters["value"].default \
        is inspect.Parameter.empty

    # None is not a bar: TypeError, the line C8 takes on magnitude_bar
    with pytest.raises(TypeError) as excinfo:
        c7_grade(None)
    assert c7_literal(c7.SHIFT_BAR_REQUIRED) in str(excinfo.value)
    with pytest.raises(TypeError) as excinfo:
        c7.declare_shift_bar(None, C7_BASIS)
    assert c7_literal(c7.SHIFT_BAR_REQUIRED) in str(excinfo.value)


# ---------------------------------------------------------------------------
# c7_a2 -- a bar cannot be widened after the number is known
# ---------------------------------------------------------------------------
def test_c7_a2_a_bar_cannot_be_widened_once_the_number_is_known():
    bar = c7_bar(0.05)
    assert isinstance(bar, c7.ShiftBar) and isinstance(bar, tuple)
    assert bar._fields == ("bar", "basis", "units")
    assert (bar.bar, bar.basis) == (0.05, C7_BASIS)

    # frozen: neither half can be rewritten in place, so the bar that was declared
    # before the run is the bar the shift meets
    with pytest.raises(AttributeError):
        bar.bar = 0.5
    with pytest.raises(AttributeError):
        bar.basis = "a claim invented after the number"
    with pytest.raises(AttributeError):
        bar.append(0.5)

    # equality is structural, so a re-declared bar is the same bar
    assert bar == c7_bar(0.05) and hash(bar) == hash(c7_bar(0.05))

    # a bare float is not a claim: SHIFT_BAR_IS_A_CLAIM, not a silent coercion
    for bare in (0.05, 5e-2, np.float64(0.05)):
        with pytest.raises(c7.ShiftBarRefused) as excinfo:
            c7_grade(bare)
        assert c7_literal(c7.SHIFT_BAR_IS_A_CLAIM) in str(excinfo.value)
    # ... and neither is a bare pair wearing the right shape
    with pytest.raises(c7.ShiftBarRefused):
        c7_grade((0.05, C7_BASIS))
    assert issubclass(c7.ShiftBarRefused, c7.TerminatedSourceRefused)


def test_r2_ac_and_unc_bars_are_two_types():
    """R2: one number, two roles -- and two types, so a role cannot be
    spelled by accident."""
    acc = sr.AcceptanceBar(0.5, "what we accept")
    unc = sr.UncertaintyBar(0.5, "what we know")
    assert type(acc) is not type(unc)
    assert not isinstance(acc, sr.UncertaintyBar)
    assert not isinstance(unc, sr.AcceptanceBar)
    # identical shape: the difference is carried by the TYPE alone
    assert acc._fields == unc._fields == ("width", "basis", "units")
    # the unit vocabulary is shared, and both modules agree on it
    assert sr.MAGNITUDE_BAR_UNITS == c7.MAGNITUDE_BAR_UNITS == "|Gamma|"
    assert acc.units == unc.units == "|Gamma|"
    # the floor is an admissible ACCEPTANCE width and a refused
    # UNCERTAINTY width: that is the ruling in one place
    sr.declare_acceptance_bar(FLOOR, "we do not accept sub-floor shifts")
    with pytest.raises(sr.BarRefused):
        sr.declare_uncertainty_bar(FLOOR, "we do not accept sub-floor shifts")


def test_r2_c7_refuses_the_acceptance_role_by_name():
    """R2: the door names the wrong role before it measures the width."""
    def door(**replacement):
        return c7_grade(c7_bar(0.05), source=C7_SOURCE._replace(**replacement))

    above = 1e3 * C7_SOURCE.magnitude_bar_uncertainty.width
    wrong_role = sr.AcceptanceBar(above, C7_SOURCE_BASIS)
    with pytest.raises(c7.SourceNotMeasured) as excinfo:
        door(magnitude_bar_uncertainty=wrong_role)
    assert c7_literal(c7.SOURCE_BAR_IS_AN_ACCEPTANCE_BAR) in str(excinfo.value)
    # the width is four orders above the floor, so had the door tested
    # width or floor first this bar would have been ADMITTED: the refusal
    # above is therefore caused by the ROLE, and by nothing else
    with pytest.raises(c7.SourceNotMeasured) as empty:
        door(magnitude_bar_uncertainty=None)
    assert c7_literal(c7.SOURCE_HAS_NO_UNCERTAINTY) in str(empty.value)
    # two different refusals, not one object reused
    assert c7.SOURCE_BAR_IS_AN_ACCEPTANCE_BAR != c7.SOURCE_HAS_NO_UNCERTAINTY
    assert str(excinfo.value) != str(empty.value)


# ---------------------------------------------------------------------------
# c7_a3 -- the basis is load-bearing; a zero-width bar never passes
# ---------------------------------------------------------------------------
def test_c7_a3_the_basis_is_load_bearing_and_zero_width_never_passes():
    for blank in ("", "   ", "\t\n ", None):
        with pytest.raises(c7.ShiftBarRefused) as excinfo:
            c7.declare_shift_bar(0.05, blank)
        assert c7_literal(c7.SHIFT_BAR_NO_BASIS) in str(excinfo.value)

    # a non-string basis is not a justification: a basis that is not a string has no
    # basis at all, so every type below is refused BY NAME as NO_BASIS -- it must not
    # escape as the AttributeError ``basis.strip()`` once raised from inside the
    # validator, or a named refusal would be reachable only when the caller cooperates
    for not_text in (7, 0.05, None, ["a claim"], b"a claim"):
        with pytest.raises(c7.ShiftBarRefused) as excinfo:
            c7.declare_shift_bar(0.05, not_text)
        assert c7_literal(c7.SHIFT_BAR_NO_BASIS) in str(excinfo.value), not_text

    # a bar is a WIDTH in |Gamma|: finite, non-negative, not a truth value
    for bad in (float("nan"), float("inf"), float("-inf"), -1e-9, -1.0, -0.0 - 0.5,
                True, False, complex(0.05, 0.0), object(), [0.05], {"bar": 0.05}):
        with pytest.raises(c7.ShiftBarRefused) as excinfo:
            c7.declare_shift_bar(bad, C7_BASIS)
        assert c7_literal(c7.SHIFT_BAR_MALFORMED) in str(excinfo.value), bad

    # zero width is allowed AS A DECLARATION and can never pass -- a claim of
    # infinite precision no measurement supports (C1 and C8 take the same line)
    zero = c7_bar(0.0)
    assert zero.bar == 0.0 and zero.basis == C7_BASIS
    result = c7_grade(zero)
    c7_say("a3 zero-width bar", result)
    assert result.state == c7.INDETERMINATE
    assert result.eligible is False
    assert math.isinf(result.shift_in_bars)

    # a ShiftBar can be built directly (it is a NamedTuple), so the basis is
    # checked at the GATE too -- and there the module calls it MALFORMED
    with pytest.raises(c7.ShiftBarRefused) as excinfo:
        c7_grade(c7.ShiftBar(0.05, "   "))
    assert c7_literal(c7.SHIFT_BAR_MALFORMED) in str(excinfo.value)



# ---------------------------------------------------------------------------
# c7_a4 -- R_src is CONSUMED, not derived: this module holds no route to it
# ---------------------------------------------------------------------------
def test_c7_a4_r_src_is_consumed_by_its_own_c8_record_and_never_derived_here():
    # the consumed record is a real C8 measurement, passed through bit-for-bit
    assert isinstance(C7_SOURCE, sr.GammaMeasurement)
    # C8 publishes its states positionally (``sr.STATES``); it names no constant
    # for them, so the arm reads the state by name from that tuple
    assert C7_SOURCE.state == sr.STATES[0] == c7.PASS_AGREEMENT
    assert C7_SOURCE.eligible is True
    ok = c7_grade(c7_bar(0.05))
    c7_say("a4 consumed", ok)
    assert ok.source_reflection == C7_SOURCE.gamma_measured
    assert abs(ok.source_reflection - C7_SOURCE.gamma_measured) == 0.0
    assert ok.source_magnitude == C7_SOURCE.magnitude_measured
    assert ok.source_magnitude_bar == C7_SOURCE.magnitude_bar_uncertainty.width
    # the width it carries is a DECLARED Type B bar, and it is the propagation C8
    # reports beside the same measurement -- asserted against this file's own algebra
    # on the literal Z0, then against the module's number, so neither can drift alone
    assert (C7_SOURCE.magnitude_bar_uncertainty.width
            == pytest.approx(_c1_bar_gamma(C7_SOURCE.z_measured), rel=1e-15))
    assert (C7_SOURCE.magnitude_bar_uncertainty.width
            == pytest.approx(C7_SOURCE.c1_bar_gamma, rel=1e-12))
    assert (C7_SOURCE.magnitude_bar_uncertainty.width
            > 1e3 * FLOOR)        # four orders above the floor
    assert C7_SOURCE.magnitude_bar_uncertainty.basis == C7_SOURCE_BASIS
    assert C7_SOURCE.magnitude_bar_uncertainty.units == c7.MAGNITUDE_BAR_UNITS == "|Gamma|"
    assert ok.source_state == C7_SOURCE.state == c7.PASS_AGREEMENT
    assert C7_SOURCE.provenance_route in ok.source_basis
    assert C7_SOURCE.provenance_citation in ok.source_citation

    def refused(constant, source):
        with pytest.raises(c7.SourceNotMeasured) as excinfo:
            c7_grade(c7_bar(0.05), source=source)
        assert c7_literal(constant) in str(excinfo.value)

    with pytest.raises(c7.SourceNotMeasured) as excinfo:
        c7_grade(c7_bar(0.05), source=None)
    assert c7_literal(c7.NO_SOURCE_MEASUREMENT) in str(excinfo.value)

    # no number
    refused(c7.SOURCE_HAS_NO_NUMBER, C7_SOURCE._replace(magnitude_measured=float("nan")))
    refused(c7.SOURCE_HAS_NO_NUMBER, C7_SOURCE._replace(magnitude_measured=None))
    # no physical basis
    refused(c7.SOURCE_HAS_NO_BASIS, C7_SOURCE._replace(provenance_route="   "))
    refused(c7.SOURCE_HAS_NO_BASIS, C7_SOURCE._replace(provenance_citation=""))
    # no uncertainty -- ONE bar is consumed, the one C7 compares (a4 pins the read set)
    refused(c7.SOURCE_HAS_NO_UNCERTAINTY, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(0.0, C7_SOURCE_BASIS,
                                                    c7.MAGNITUDE_BAR_UNITS)))
    refused(c7.SOURCE_HAS_NO_UNCERTAINTY, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(float("nan"), C7_SOURCE_BASIS,
                                                    c7.MAGNITUDE_BAR_UNITS)))
    refused(c7.SOURCE_HAS_NO_UNCERTAINTY, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(None, C7_SOURCE_BASIS,
                                                    c7.MAGNITUDE_BAR_UNITS)))
    # ... and a width that is a WIDTH but not an uncertainty: the algebra floor is
    # refused by its own name, because "no uncertainty" would report the wrong fault
    refused(c7.SOURCE_BAR_IS_THE_FLOOR, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(FLOOR, C7_SOURCE_BASIS,
                                                    c7.MAGNITUDE_BAR_UNITS)))
    refused(c7.SOURCE_BAR_IS_THE_FLOOR, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(FLOOR / 2.0, C7_SOURCE_BASIS,
                                                    c7.MAGNITUDE_BAR_UNITS)))
    # a width with no basis, and a basis that only restates the number
    refused(c7.SOURCE_BAR_HAS_NO_BASIS, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(
            C7_SOURCE.magnitude_bar_uncertainty.width, None, c7.MAGNITUDE_BAR_UNITS)))
    refused(c7.SOURCE_BAR_HAS_NO_BASIS, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(
            C7_SOURCE.magnitude_bar_uncertainty.width, "   ", c7.MAGNITUDE_BAR_UNITS)))
    refused(c7.SOURCE_BAR_HAS_NO_BASIS, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(
            C7_SOURCE.magnitude_bar_uncertainty.width, "0.008485281374238573",
            c7.MAGNITUDE_BAR_UNITS)))
    # a width with no unit -- a |Gamma| bar is dimensionless and has to say so
    refused(c7.SOURCE_BAR_HAS_NO_UNITS, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(
            C7_SOURCE.magnitude_bar_uncertainty.width, C7_SOURCE_BASIS, None)))
    refused(c7.SOURCE_BAR_HAS_NO_UNITS, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(
            C7_SOURCE.magnitude_bar_uncertainty.width, C7_SOURCE_BASIS, "")))
    refused(c7.SOURCE_BAR_HAS_NO_UNITS, C7_SOURCE._replace(
        magnitude_bar_uncertainty=sr.UncertaintyBar(
            C7_SOURCE.magnitude_bar_uncertainty.width, C7_SOURCE_BASIS, "ohm")))
    # not qualified: C8's own state, and eligibility, are both required
    refused(c7.SOURCE_NOT_QUALIFIED,
            C7_SOURCE._replace(state=sr.STATES[3], eligible=False))
    refused(c7.SOURCE_NOT_QUALIFIED,
            C7_SOURCE._replace(state=sr.STATES[1], eligible=False))
    refused(c7.SOURCE_NOT_QUALIFIED, C7_SOURCE._replace(eligible=False))
    refused(c7.SOURCE_NOT_QUALIFIED, C7_SOURCE._replace(eligible=None))
    # a foreign object with none of the attributes is not a measurement
    refused(c7.SOURCE_HAS_NO_NUMBER, object())

    # the structural pin: no route to R_src of its own.  Nine hundred lines of
    # prose could claim it; the source text is what decides.
    text = pathlib.Path(c7.__file__).read_text(encoding="utf-8")
    tree = ast.parse(text)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module.split(".")[0])
    assert imported == {"__future__", "emfit", "math", "typing"}, sorted(imported)

    named_calls = {node.func.id for node in ast.walk(tree)
                   if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    assert not named_calls & {"open", "eval", "exec", "compile", "__import__",
                              "loadtxt", "load", "solve"}
    assert "np.load" not in text and "loadtxt" not in text and ".npz" not in text

    # everything read off the caller's record, by name -- nothing else is touched
    read_attrs = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "getattr" and len(node.args) == 3
                and isinstance(node.args[1], ast.Constant)):
            read_attrs.add(node.args[1].value)
    assert read_attrs == {"magnitude_measured", "provenance_route",
                          "provenance_citation", "magnitude_bar_uncertainty",
                          "state", "eligible", "gamma_measured"}, sorted(read_attrs)

    # no expression COMPUTES a source reflection: no arithmetic node has a
    # measured attribute as an operand, so R_src cannot be re-derived here
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp):
            for side in (node.left, node.right):
                assert not (isinstance(side, ast.Attribute)
                            and side.attr in {"gamma_measured", "magnitude_measured",
                                              "magnitude_bar_uncertainty"}), ast.dump(node)


# ---------------------------------------------------------------------------
# c7_a5 -- one record twice is not two runs; equal numbers are not one record
# ---------------------------------------------------------------------------
def test_c7_a5_one_record_twice_is_not_two_runs():
    # one identity, two Gamma: still one capture
    with pytest.raises(c7.OneRecordTwice) as excinfo:
        c7_grade(c7_bar(0.05), runs=c7_runs(term_id="record-pec"))
    assert c7_literal(c7.ONE_RECORD_TWICE) in str(excinfo.value)

    # two identities, ONE artefact: the record identity is a string two callers can
    # disagree about, so the object is checked as well
    shared = {"artifact": "one_capture.npz", "case": "run-twice"}
    with pytest.raises(c7.OneRecordTwice) as excinfo:
        c7_grade(c7_bar(0.05), runs=c7_runs(pec_record=shared, term_record=shared))
    assert c7_literal(c7.ONE_RECORD_TWICE) in str(excinfo.value)

    # relabelling one capture as PEC and again as TERMINATED does not save it: the
    # labels and the kinds are already correct in every call above
    with pytest.raises(c7.OneRecordTwice):
        c7_grade(c7_bar(0.05), runs=c7_runs(
            pec_label="run-A-as-PEC", term_label="run-A-as-TERMINATED",
            pec_id="capture-17", term_id="capture-17",
            pec_record=shared, term_record=shared))
    # ... and neither does giving the two claims different Gamma values
    with pytest.raises(c7.OneRecordTwice):
        c7_grade(c7_bar(0.05), runs=c7_runs(term_id="record-pec", term_gamma=G_TERM))
    assert issubclass(c7.OneRecordTwice, c7.TerminatedSourceRefused)

    # CONVERSELY: two genuinely different records that carry EQUAL Gamma grade -- the
    # refusal is about provenance, not about equal numbers
    assert C7_RECORD_PEC is not C7_RECORD_TERM
    equal = c7_grade(c7_bar(0.05), runs=c7_runs(term_gamma=G_PEC))
    c7_say("a5 equal Gamma", equal)
    assert equal.pec_record != equal.terminated_record
    assert equal.shift == 0.0
    assert equal.state == c7.INDETERMINATE


# ---------------------------------------------------------------------------
# c7_a6 -- kinds are pinned; every missing part is refused by its own name
# ---------------------------------------------------------------------------
def test_c7_a6_kinds_are_pinned_and_every_missing_part_has_its_own_refusal():
    assert (c7.PEC, c7.TERMINATED) == ("PEC", "TERMINATED")
    assert c7.STATES == ("PASS-AGREEMENT", "FAIL-DISAGREEMENT",
                         "FAIL-NO-MEASUREMENT", "INDETERMINATE")
    # kind and state are different vocabularies: a run's kind is never a state
    assert set((c7.PEC, c7.TERMINATED)).isdisjoint(c7.STATES)

    # both mistakes, and the swap
    for pec_kind, term_kind in ((c7.PEC, c7.PEC), (c7.TERMINATED, c7.TERMINATED),
                                (c7.TERMINATED, c7.PEC)):
        with pytest.raises(c7.RunRefused) as excinfo:
            c7_grade(c7_bar(0.05), runs=c7_runs(pec_kind=pec_kind,
                                              term_kind=term_kind))
        assert c7_literal(c7.SHIFT_NOT_PEC_VERSUS_TERMINATED) in str(excinfo.value)

    # a missing run, refused with the run's own name in the refusal
    for index, name in ((0, "pec"), (1, "terminated")):
        runs = list(c7_runs())
        runs[index] = None
        with pytest.raises(c7.RunRefused) as excinfo:
            c7_grade(c7_bar(0.05), runs=tuple(runs))
        assert c7_literal(c7.NO_RUN) in str(excinfo.value)
        assert name in str(excinfo.value)

    # a non-run: a bare Gamma is a number, not a run
    runs = list(c7_runs())
    runs[0] = G_PEC
    with pytest.raises(c7.RunRefused) as excinfo:
        c7_grade(c7_bar(0.05), runs=tuple(runs))
    assert c7_literal(c7.RUN_IS_NOT_A_RUN) in str(excinfo.value)

    # a run with no record
    for missing in ("", "   ", None):
        with pytest.raises(c7.RunRefused) as excinfo:
            c7_grade(c7_bar(0.05), runs=c7_runs(pec_id=missing))
        assert c7_literal(c7.RUN_HAS_NO_RECORD) in str(excinfo.value)

    # a run that was never reduced
    with pytest.raises(c7.RunRefused) as excinfo:
        c7_grade(c7_bar(0.05), runs=c7_runs(pec_gamma=None))
    assert c7_literal(c7.RUN_HAS_NO_GAMMA) in str(excinfo.value)
    with pytest.raises(c7.RunRefused) as excinfo:
        c7_grade(c7_bar(0.05), runs=c7_runs(term_gamma=None))
    assert c7_literal(c7.RUN_HAS_NO_GAMMA) in str(excinfo.value)



# ---------------------------------------------------------------------------
# c7_a7 -- one step, all four states it can reach, and exactly one eligible
# ---------------------------------------------------------------------------
def test_c7_a7_one_step_and_the_four_states_it_can_reach():
    shift = abs(complex(G_TERM) - complex(G_PEC))
    print("\nC7 a7 the step under test: |G_TERM - G_PEC| = %.6e" % shift)
    print("       G_PEC  = %r  (|.| = %.6e)" % (complex(G_PEC), abs(G_PEC)))
    print("       G_TERM = %r  (|.| = %.6e)" % (complex(G_TERM), abs(G_TERM)))
    # the graded number comes out of the house Z0 algebra, not out of this file
    assert shift > c7.SHIFT_RESOLUTION and shift > 0.0
    assert abs(G_PEC) == 0.35
    assert abs(G_TERM) == pytest.approx(0.35, rel=C7_IMPEDANCE_SHIFT)

    seen = {}

    def note(tag, result):
        c7_say(tag, result)
        seen[result.state] = result.eligible
        return result

    # (1) two records, equal Gamma: a difference of exactly zero is the arithmetic
    #     cancelling, so INDETERMINATE -- not a pass, and not a quiet zero
    flat = note("a7 shift == 0", c7_grade(c7_bar(0.05), runs=c7_runs(term_gamma=G_PEC)))
    assert flat.shift == 0.0
    assert flat.state == c7.INDETERMINATE and flat.eligible is False
    assert "resolution" in flat.reason and "not a measurement" in flat.reason

    # (2) a number that did not happen outranks every other rule -- including a bar
    #     the shift would otherwise pass, and including a zero-width bar
    for poison in (complex(float("nan"), 0.0), complex(0.0, float("inf")),
                   complex(float("-inf"), 0.0)):
        bad = note("a7 gamma %r" % (poison,),
                   c7_grade(c7_bar(1.0), runs=c7_runs(term_gamma=poison)))
        assert bad.state == c7.FAIL_NO_MEASUREMENT and bad.eligible is False
        assert not math.isfinite(bad.shift)
    bad = note("a7 NaN + zero bar",
               c7_grade(c7_bar(0.0), runs=c7_runs(pec_gamma=complex(float("nan"), 0.0))))
    assert bad.state == c7.FAIL_NO_MEASUREMENT
    assert math.isinf(bad.shift_in_bars)      # rule 1 is decided before rule 2

    # (3) the bar is an INCLUSIVE bound, and a hair either side of it decides
    exact = note("a7 bar == shift", c7_grade(c7_bar(shift)))
    assert exact.shift == shift and exact.shift_bar == shift
    assert exact.shift_in_bars == 1.0
    assert exact.resolution == c7.SHIFT_RESOLUTION == 1e-16
    assert exact.state == c7.PASS_AGREEMENT and exact.eligible is True

    wider = note("a7 bar = shift*1.000001", c7_grade(c7_bar(shift * 1.000001)))
    assert wider.shift == shift and wider.shift_in_bars < 1.0
    assert wider.state == c7.PASS_AGREEMENT and wider.eligible is True

    tighter = note("a7 bar = shift*0.999999", c7_grade(c7_bar(shift * 0.999999)))
    assert tighter.shift == shift and tighter.shift_in_bars > 1.0
    assert tighter.state == c7.FAIL_DISAGREEMENT and tighter.eligible is False
    # a failure sends the claim to C8, and says so by name
    assert "C8" in tighter.reason
    # the cheap comparison would have passed it: the magnitude-only term is far
    # inside the bar that the complex difference breaks
    assert tighter.delta_magnitudes < tighter.shift_bar < tighter.shift

    # (4) the resolution rule, probed at its own boundary: 2e-17 is the arithmetic
    #     cancelling even inside a 0.05 bar; 2.9e-16 is not, and passes
    tiny = note("a7 shift 2e-17", c7_grade(c7_bar(0.05), runs=c7_runs(
        gamma_pec=complex(1e-17, 0.0), gamma_terminated=complex(3e-17, 0.0))))
    assert 0.0 < tiny.shift <= c7.SHIFT_RESOLUTION
    assert tiny.state == c7.INDETERMINATE and tiny.eligible is False
    small = note("a7 shift 2.9e-16", c7_grade(c7_bar(0.05), runs=c7_runs(
        gamma_pec=complex(1e-17, 0.0), gamma_terminated=complex(3e-16, 0.0))))
    assert c7.SHIFT_RESOLUTION < small.shift < 0.05
    assert small.state == c7.PASS_AGREEMENT and small.eligible is True

    # (5) a zero-width bar is INDETERMINATE whatever the shift is
    zero = note("a7 zero-width bar", c7_grade(c7_bar(0.0)))
    assert zero.state == c7.INDETERMINATE and zero.eligible is False
    assert math.isinf(zero.shift_in_bars)
    assert "zero width" in zero.reason

    # ONE step, all four states, and exactly one of them is a licensed pass
    assert set(seen) == set(c7.STATES), sorted(seen)
    assert [state for state, eligible in seen.items() if eligible] \
        == [c7.PASS_AGREEMENT]


# ---------------------------------------------------------------------------
# c7_a8 -- CHARACTERISATION: an error common to both runs cancels in the
# difference, so C7 cannot test a common error at all
# ---------------------------------------------------------------------------
def test_c7_a8_characterisation_a_common_error_cancels_and_c7_cannot_see_it():
    """What C7 cannot do.  Not a catch: no later turn may cite this as evidence.

    The shift is a DIFFERENCE of two runs, so any error added to both of them --
    a miscounted sample interval, a gain applied to both arms, a window that
    shortens both records equally -- leaves the graded number untouched.  The
    module says so itself (``emfit/terminated_source.py:98-108``) and the prereg
    says the same about run-to-run scatter.  The arm measures the cancellation
    rather than trusting the prose.
    """
    eps = sys.float_info.epsilon
    base = c7_grade(c7_bar(0.05))
    c7_say("a8 no common error", base)
    assert base.state == c7.PASS_AGREEMENT

    #: every error below is applied to BOTH runs, which is what makes it common
    common_errors = (0.01, -0.0037, 1e-3, complex(0.01, -0.004),
                     complex(-0.02, 0.031), complex(0.0, 0.05))
    residue = 0.0
    print("\nC7 a8 a common error applied to both runs (eps = %.3e):" % eps)
    for error in common_errors:
        moved_pec = complex(G_PEC) + error
        moved_term = complex(G_TERM) + error
        bound = 8.0 * eps * max(1.0, abs(moved_pec), abs(moved_term))
        # the error really is in both numbers ...
        assert abs(moved_pec - complex(G_PEC)) == pytest.approx(abs(error), rel=1e-12)
        both = c7_grade(c7_bar(0.05),
                        runs=c7_runs(gamma_pec=moved_pec, gamma_terminated=moved_term))
        c7_say("a8 + %-22r" % (error,), both)
        # ... one of them moved by the whole error, and the shift did not move
        assert both.gamma_pec == moved_pec and both.gamma_terminated == moved_term
        here = abs(both.delta - base.delta)
        residue = max(residue, here)
        assert here <= bound, (error, here, bound)
        assert abs(both.shift - base.shift) <= bound
        assert both.state == base.state == c7.PASS_AGREEMENT
    print("C7 a8 measured residue: max |delta(with common error) - delta| = %.3e  "
          "(bound 8*eps*max(1,|g|), never asserted as an exact zero)" % residue)
    assert residue <= 8.0 * eps * max(1.0, abs(G_TERM))

    # the shape of the blindness in one line: an error FIVE TIMES the graded shift,
    # applied to both runs, changes nothing -- not the shift, not the state
    loud = complex(0.0, 0.05)
    assert abs(loud) > 5.0 * base.shift
    blind = c7_grade(c7_bar(0.05), runs=c7_runs(gamma_pec=complex(G_PEC) + loud,
                                               gamma_terminated=complex(G_TERM) + loud))
    c7_say("a8 a large common error", blind)
    assert blind.shift == pytest.approx(base.shift, rel=1e-12)
    assert (blind.state, blind.eligible) == (base.state, base.eligible)
    print("C7 a8: an error of |e| = %.3e (%.1f x the shift) common to both runs leaves "
          "the shift at %.6e and the state at %s, so C7 bounds the source "
          "termination's effect on the record and can test NO error that is common "
          "to the two runs"
          % (abs(loud), abs(loud) / base.shift, blind.shift, blind.state))


# ---------------------------------------------------------------------------
# c7_a9 -- the phase bar is GONE from the caller-facing surface (a bar nobody
# compares is worse than no bar), and removing it costs no sensitivity: the graded
# quantity is the complex difference, so a pure phase rotation is caught
# ---------------------------------------------------------------------------
def test_c7_a9_there_is_no_phase_bar_on_the_caller_facing_surface():
    """The phase bar is REMOVED, not printed: a bar nobody compares is worse than no bar.

    C7 grades exactly one number, ``|Gamma_terminated - Gamma_pec|``, so a second bar
    would gate nothing -- and a caller-settable bar that gates nothing is a licence, not
    a decoration.  That is the same objection that forces ``magnitude_bar`` and
    ``phase_bar`` to be REQUIRED in C8, where both are compared; C7 compares one, so it
    takes one.

    Removing the bar costs no sensitivity, because the graded quantity is the complex
    difference: measured below, |Gamma| = 0.35 with phase +0.05 rad gives a graded shift
    of 1.749818e-02 = 2|Gamma|sin(dphi/2) = 0.01749817714029863, while the magnitude
    difference stays at 5.551e-17 -- a ratio of ~3.2e14.  So there is NO phase blindness
    in C7; what the magnitude difference can do is make a phase rotation look invisible,
    which is why it is printed beside the graded quantity and never instead of it.
    """
    eps = sys.float_info.epsilon
    dphi = 0.05
    rotated = complex(G_PEC) * np.exp(1j * dphi)      # same |Gamma|, phase + dphi
    assert abs(rotated) == pytest.approx(abs(G_PEC), rel=8 * eps)

    theory = 2.0 * abs(G_PEC) * math.sin(dphi / 2.0)  # |a - a e^{i dphi}|
    run = c7_grade(c7_bar(1e-6), runs=c7_runs(term_gamma=rotated))
    c7_say("a9 pure phase +%.3f rad" % dphi, run)
    print("       theory 2|G|sin(dphi/2) = %.6e   delta_magnitudes = %.6e   "
          "SHIFT_RESOLUTION = %.0e" % (theory, run.delta_magnitudes, c7.SHIFT_RESOLUTION))

    # the magnitude-only term cannot see the rotation ...
    assert run.delta_magnitudes <= 8.0 * eps * max(1.0, abs(rotated))
    # ... and the graded term sees all of it: a pure phase mismatch IS caught
    assert run.shift == pytest.approx(theory, rel=1e-12)
    assert run.shift > 1e-3 and run.shift > 1e12 * max(run.delta_magnitudes, eps)
    assert run.shift > c7.SHIFT_RESOLUTION
    # so a bar a magnitude-only comparison would sail past is broken by the phase
    assert run.delta_magnitudes < run.shift_bar < run.shift
    assert run.state == c7.FAIL_DISAGREEMENT and run.eligible is False
    print("C7 a9: the graded quantity is |Delta Gamma| (phase-SENSITIVE), and "
          "delta_magnitudes is the phase-blind term reported beside it -- the "
          "hypothesis that the shift only sees magnitudes is false")

    # THE BAR IS GONE -- asserted at the SURFACE, not described in prose: the entry
    # point takes one bar, and the record it returns carries no phase bar field.
    sig = inspect.signature(c7.check_shift)
    assert list(sig.parameters) == ["shift_bar", "pec", "terminated",
                                    "source_measurement"]
    assert not [name for name in sig.parameters if "phase" in name]
    assert not [field for field in c7.ShiftMeasurement._fields if "phase" in field]

    # and nothing is read off the caller's C8 record to fill one: a4 pins the exact
    # ``getattr`` read set, and the identifier occurs nowhere in the module at all --
    # the docstring names the removal in words rather than in the token
    text = pathlib.Path(c7.__file__).read_text(encoding="utf-8")
    assert "phase_bar" not in text
    assert "phase_measured" not in text      # never read, so never comparable


# ---------------------------------------------------------------------------
# c7_a10 -- the page: the consumed R_src with its bar and basis, the shift as its
# own term, the declared bar with its claim, and the state
# ---------------------------------------------------------------------------
def test_c7_a10_the_page_carries_the_consumed_r_src_the_shift_and_the_bar():
    agree = c7_grade(c7_bar(0.05))
    page = c7.format_report(agree)
    print("\n" + page + "\n")

    # which two runs, from which records
    assert agree.pec_label in page and agree.terminated_label in page
    assert agree.pec_record in page and agree.terminated_record in page
    assert agree.pec_record != agree.terminated_record

    # the consumed R_src, as a complex number (phase and all), with |R_src| and the ONE
    # bar this gate consumes, and the physical basis for that value (v6:793-795)
    assert ("%.6e%+.6ei" % (agree.source_reflection.real, agree.source_reflection.imag)) in page
    assert ("%.6e" % agree.source_magnitude) in page
    assert ("%.6e" % agree.source_magnitude_bar) in page
    assert "no bar on phase" in page      # the removal is on the page, not hidden
    assert agree.source_basis in page and C7_SOURCE.provenance_route in page
    assert agree.source_state in page and agree.source_state == c7.PASS_AGREEMENT

    # the shift as its own term, with the magnitude-only difference beside it
    assert ("%.6e" % agree.shift) in page
    assert ("%.6e" % agree.delta_magnitudes) in page
    assert ("%.6e" % agree.shift_bar) in page
    assert agree.shift_bar_basis in page
    assert ("%.0e" % agree.resolution) in page
    assert agree.state in page and "(eligible)" in page
    assert "(not eligible)" not in page
    assert agree.reason in page                       # verbatim, not paraphrased
    assert c7.PREREG_CITATION in page and c7.AMENDMENT_CITATION in page

    # the failing page is the same page with the other state on it
    fail = c7_grade(c7_bar(agree.shift * 0.5))
    fail_page = c7.format_report(fail)
    print("\n" + fail_page + "\n")
    assert fail.state == c7.FAIL_DISAGREEMENT and fail.eligible is False
    assert fail.state in fail_page and "(not eligible)" in fail_page
    assert "(eligible)" not in fail_page
    assert fail.reason in fail_page
    assert ("%.6e" % fail.shift) in fail_page and ("%.6e" % fail.shift_bar) in fail_page

    # a bar count that does not exist is said, not printed as inf
    zero = c7.format_report(c7_grade(c7_bar(0.0)))
    assert "undefined (a zero-width bar admits no count)" in zero
    # ... and no field of the page ends in a bare ``inf`` (the reason's word
    # "infinite" is not a bar count)
    assert not any(line.rstrip().endswith("inf") for line in zero.splitlines())

    # a rendering, not a measurement: same inputs, same page, no state moved
    assert c7.format_report(c7_grade(c7_bar(0.05))) == page
    assert c7_grade(c7_bar(0.05)).state == agree.state

    # nothing renders through a solver or a study: this module cannot reach one
    text = pathlib.Path(c7.__file__).read_text(encoding="utf-8")
    assert "import emfit" not in text
    assert "emfit.studies" not in text and "emfit.solver" not in text

    # a page needs a measurement: None is a TypeError, a bare number is not a record
    with pytest.raises(TypeError):
        c7.format_report(None)
    for bare in (agree.shift, 0.5, (agree.state,), {"state": c7.PASS_AGREEMENT}):
        with pytest.raises(AttributeError):
            c7.format_report(bare)



# ---------------------------------------------------------------------------
# c7_a11 -- the door: the ALGEBRA floor is REFUSED as an uncertainty, and a bar
# that declares its basis and its unit is ADMITTED and graded
# ---------------------------------------------------------------------------
def test_c7_a11_floor_bar():
    """A width is a claim: the floor is refused, a declared Type B bar is consumed.

    Four blocks, and why each one is here.

    (1) THE FIXTURE'S OWN BAR, AS A NUMBER.  ``benign_set`` still declares C8's
    ACCEPTANCE bar ``magnitude_bar_acceptance`` at :data:`FLOOR` -- that is C8's
    business, and the seventeen C8 arms keep the floor they were written against --
    so the C7 fixture is rewired at :data:`C7_SOURCE` instead to carry a TYPE B bar
    on the ``magnitude_bar_uncertainty`` field C7 consumes: C1's declared bar
    on the section impedance, propagated through ``dGamma/dZ`` at the record's own
    ``z_measured``.  The number is asserted three ways -- against this file's own
    algebra on the LITERAL :data:`Z0`, against the propagation C8 reports beside
    the same measurement (``c1_bar_gamma``), and against the floor it must clear --
    so a wrong bar on either side is visible.

    (2) THE DOOR REFUSES THE FLOOR.  ``_consume_source`` classifies a width in two
    steps: absent / non-numeric / non-positive (``SOURCE_HAS_NO_UNCERTAINTY``) and
    then at-or-below :data:`c7.ALGEBRA_FLOOR` (``SOURCE_BAR_IS_THE_FLOOR``).  The
    floor is the resolution of the algebra, not an uncertainty, and the refusal
    says so in words and names C1's propagation as the input that does exist.
    ``test_c7_a11_floor_bar_must_refuse_the_floor`` below sweeps that boundary and
    the basis/unit rules in full; this block pins the one width the arms above
    consume.

    (3) WHAT THE FLOOR USED TO PRODUCE, kept as measured history.  Before the door
    existed the fixture's floor WAS the bar, and this same step graded
    ``shift = 9.742394384796536e-03`` = 9742.394385 bars of ``1e-6`` and returned
    FAIL-DISAGREEMENT: a licensed claim turned into a failure by the KIND of number
    the bar was, not by any measurement.  Nothing asserts that grading any more,
    because it can no longer be produced; the numbers stay here so the removal is
    auditable, and the same shift now passes the bar the claim actually declared.

    (4) THE MUTATION THIS ARM CATCHES.  The two comparisons and their raises are
    read as TEXT (whitespace normalised), so an edit to an operand, to the sense of
    a comparison, or to the refusal a guard raises fails this arm rather than
    slipping past a suite that only probes the far side of the boundary.

    Nothing here discharges C7.  C7 remains CONDITIONAL TRUTH with its default at
    PEC: this arm pins what the door does with a width, not what a source is.
    """
    # ---- (1) the fixture's own bar is a DECLARED Type B bar ------------------
    assert FLOOR == sr.ALGEBRA_FLOOR == c7.ALGEBRA_FLOOR == 1e-6
    assert C1_BAR_OHM == pytest.approx(0.2037474753929583, rel=1e-15)
    own = abs(2.0 * Z0 / (C7_SOURCE.z_measured + Z0) ** 2) * C1_BAR_OHM
    print("C7 a11 the width C7 consumes: Type B bar = %.6e (floor %.0e, C1 bar on Z "
          "%.6e ohm, |Gamma| = %.6e)"
          % (C7_SOURCE.magnitude_bar_uncertainty.width, FLOOR, C1_BAR_OHM,
             abs(C7_SOURCE.gamma_measured)))
    assert (C7_SOURCE.magnitude_bar_uncertainty.width
            == pytest.approx(own, rel=1e-15))
    assert (C7_SOURCE.magnitude_bar_uncertainty.width
            == pytest.approx(C7_SOURCE.c1_bar_gamma, rel=1e-12))
    # four orders above the floor
    assert C7_SOURCE.magnitude_bar_uncertainty.width > 1e3 * FLOOR
    assert C7_SOURCE.magnitude_bar_uncertainty.basis == C7_SOURCE_BASIS
    assert (C7_SOURCE.magnitude_bar_uncertainty.units
            == c7.MAGNITUDE_BAR_UNITS == "|Gamma|")
    # ... and it arrives by the ordinary route: a C8 measurement that did pass
    assert C7_SOURCE.state == sr.STATES[0] == c7.PASS_AGREEMENT
    assert C7_SOURCE.eligible is True

    # the item graded against the bar the claim declares -- grade read off the object
    item = c7_grade(c7_bar(0.05))
    c7_say("a11 declared Type B bar", item)
    assert (item.source_magnitude_bar
            == C7_SOURCE.magnitude_bar_uncertainty.width)   # carried verbatim
    assert item.shift_in_bars == pytest.approx(item.shift / item.shift_bar, rel=1e-12)
    # the step did not change with the door: only the width it is judged against did
    assert item.shift == pytest.approx(9.742394384796536e-03, rel=1e-12)
    assert item.state == c7.PASS_AGREEMENT and item.eligible is True

    # ---- (2) the door refuses the floor, by its own name ---------------------
    def door(**replacement):
        """The graded item if the door admits the replacement; otherwise its refusal."""
        return c7_grade(c7_bar(0.05), source=C7_SOURCE._replace(**replacement))

    # the absence/non-number half of the width rule is unchanged
    for absent in (0.0, -1e-6, float("nan"), float("inf"), None, True, "0.05"):
        with pytest.raises(c7.SourceNotMeasured) as excinfo:
            door(magnitude_bar_uncertainty=absent)
        assert c7_literal(c7.SOURCE_HAS_NO_UNCERTAINTY) in str(excinfo.value), absent

    # ... and the floor half is the rule this repair landed: the width every arm above
    # used to consume is REFUSED, and the refusal says what the floor is, what it is
    # not, and which input in this tree does exist instead
    with pytest.raises(c7.SourceNotMeasured) as excinfo:
        door(magnitude_bar_uncertainty=sr.UncertaintyBar(
            FLOOR, C7_SOURCE_BASIS, c7.MAGNITUDE_BAR_UNITS))
    floor_text = str(excinfo.value)
    c7_literal(c7.SOURCE_BAR_IS_THE_FLOOR)
    print("\nC7 a11 the door's refusal of the floor:\n  %s" % floor_text)
    assert c7_literal(c7.SOURCE_BAR_IS_THE_FLOOR) in floor_text
    assert "ALGEBRA_FLOOR" in floor_text and "1e-06" in floor_text
    assert "NOT a measurement uncertainty" in floor_text
    assert "0.2037474753929583" in floor_text     # C1's propagation, named
    assert "dGamma/dZ" in floor_text

    # ---- (4) the mutation: the guard TEXT is what decides -------------------
    # read from the function itself, whitespace normalised, so a reformat passes and
    # an edit to a comparison does not
    source_text = " ".join(inspect.getsource(c7._consume_source).split())
    # the numeric guard: one comparison, one raise -- change the operand or the sense
    # and this line matches nothing
    assert ("if (isinstance(bar.width, (bool, str, bytes)) "
            "or not _finite(bar.width) or float(bar.width) <= 0.0):"
            in source_text)
    assert source_text.count("<= 0.0") == 1
    # the floor rule, as its own comparison and its own refusal name
    assert "if float(bar.width) <= ALGEBRA_FLOOR:" in source_text
    assert source_text.count("<= ALGEBRA_FLOOR") == 1
    assert ("raise SourceNotMeasured( SOURCE_BAR_IS_THE_FLOOR.format("
            "uncertainty=float(bar.width), floor=ALGEBRA_FLOOR))") in source_text
    # a declared width also says where it comes from and what it is measured in
    assert ("if not isinstance(bar.basis, str) or _blank(bar.basis) "
            "or _restated_number(bar.basis):") in source_text
    assert ("raise SourceNotMeasured( SOURCE_BAR_HAS_NO_BASIS.format("
            "uncertainty=float(bar.width), basis=bar.basis))") in source_text
    assert ("or bar.units.strip() != MAGNITUDE_BAR_UNITS)") in source_text
    assert ("raise SourceNotMeasured( SOURCE_BAR_HAS_NO_UNITS.format("
            "uncertainty=float(bar.width), units=bar.units, "
            "expected=MAGNITUDE_BAR_UNITS))") in source_text
    # and the admitted width is STORED, once -- the rule decides, the record reports
    assert source_text.count('"magnitude_bar": float(bar.width)') == 1


# ---------------------------------------------------------------------------
# c7_a11 (2) -- the door's boundary, swept: the floor, below the floor, a width
# with no basis, a width with no unit, and the one input that is admitted
# ---------------------------------------------------------------------------
def test_c7_a11_floor_bar_must_refuse_the_floor():
    """A width at or below :data:`ALGEBRA_FLOOR` is not an uncertainty, and is refused.

    Five blocks: (a) the floor itself; (b) every width below it, and one hair above
    it, so the boundary is pinned from both sides; (c) the basis and the unit, which
    a declared width must name and a bare number cannot; (d) the widths that are not
    numbers at all; (e) the ONE input that is admitted and graded -- C1's declared
    propagation -- so that everything above is a boundary and not a wall.

    This was a STRICT XFAIL while the rule was missing from production (a width was
    classified only as finite and > 0, so ``1e-6`` sailed through and the shift was
    graded against the resolution of the algebra).  The rule landed, the body passes,
    and the marker is GONE: a test that is expected to fail and passes is a note
    nobody reads, and the next reader cannot tell it from a stale one.
    """
    assert c7.ALGEBRA_FLOOR == sr.ALGEBRA_FLOOR == FLOOR == 1e-6

    def door(**replacement):
        return c7_grade(c7_bar(0.05), source=C7_SOURCE._replace(**replacement))

    def refused(constant, label, **replacement):
        with pytest.raises(c7.SourceNotMeasured) as excinfo:
            door(**replacement)
        assert c7_literal(constant) in str(excinfo.value), label

    # ---- (a) the floor itself, and (b) every width below it -----------------
    for floor_bar in (FLOOR, FLOOR / 2.0, FLOOR * 1e-3, 1e-9, 5e-324):
        refused(c7.SOURCE_BAR_IS_THE_FLOOR, floor_bar, magnitude_bar_uncertainty=(
            sr.UncertaintyBar(floor_bar, C7_SOURCE_BASIS, c7.MAGNITUDE_BAR_UNITS)))

    # the boundary is INCLUSIVE at the floor and open above it: a width one part in
    # 1e12 above the floor is a different rule's business, not the floor's
    above = FLOOR * (1.0 + 1e-12)
    assert above > FLOOR
    admitted_above = door(magnitude_bar_uncertainty=sr.UncertaintyBar(
        above, C7_SOURCE_BASIS, c7.MAGNITUDE_BAR_UNITS))
    c7_say("a11 floor*(1+1e-12)", admitted_above)
    assert admitted_above.source_magnitude_bar == above

    # ---- (c) a width must name its basis, and its basis cannot be the number --
    for no_basis in (None, "", "   ", "\t\n ", "1e-6", "0.008485281374238573",
                     " 0.00848 ", "6", 7, 0.0085, True, ["C1's bar"], b"C1's bar"):
        refused(c7.SOURCE_BAR_HAS_NO_BASIS, no_basis, magnitude_bar_uncertainty=(
            sr.UncertaintyBar(C7_SOURCE.magnitude_bar_uncertainty.width, no_basis,
                              c7.MAGNITUDE_BAR_UNITS)))
    # ... a real basis survives the "restated number" test, or (e) below could not pass
    assert not c7._restated_number(C7_SOURCE_BASIS)
    assert c7._restated_number("1e-6") and c7._restated_number(" 0.00848 ")

    # ---- a width must say what it is measured in: |Gamma|, dimensionless -----
    for no_units in (None, "", "   ", "ohm", "Ohm", "ohms", "rad", "|gamma|",
                     "1", 1, 0.5, True, ["|Gamma|"]):
        refused(c7.SOURCE_BAR_HAS_NO_UNITS, no_units, magnitude_bar_uncertainty=(
            sr.UncertaintyBar(C7_SOURCE.magnitude_bar_uncertainty.width, C7_SOURCE_BASIS,
                              no_units)))
    # padding is tolerated (it is a string comparison after ``strip``), a wrong unit
    # is not: the gate strips, then requires the declared token exactly
    padded = door(magnitude_bar_uncertainty=sr.UncertaintyBar(
        C7_SOURCE.magnitude_bar_uncertainty.width, C7_SOURCE_BASIS, "  |Gamma|  "))
    assert padded.source_magnitude_bar == C7_SOURCE.magnitude_bar_uncertainty.width

    # ---- (d) widths that are not numbers at all -----------------------------
    for not_a_number in (0.0, -0.0, -1e-6, -1.0, float("nan"), float("inf"),
                         float("-inf"), None, True, False, "0.05", b"0.05",
                         complex(0.05, 0.0), object(), [0.05], {"bar": 0.05}):
        refused(c7.SOURCE_HAS_NO_UNCERTAINTY, not_a_number,
                magnitude_bar_uncertainty=not_a_number)

    # ---- (e) the ONE admitted input: C1's declared propagation, graded ------
    admitted = door()          # the fixture's own Type B bar, unchanged
    c7_say("a11 C1 Type B bar admitted", admitted)
    assert admitted.source_magnitude_bar == C7_SOURCE.magnitude_bar_uncertainty.width
    assert admitted.source_magnitude_bar > FLOOR
    assert admitted.state == c7.PASS_AGREEMENT and admitted.eligible is True
    # the same width against the claims it can be judged against: carried, never
    # replaced by the declared bar or by the floor
    for width in (0.05, 0.01, admitted.shift, admitted.shift * 0.5):
        graded = c7_grade(c7_bar(width))
        assert graded.source_magnitude_bar == C7_SOURCE.magnitude_bar_uncertainty.width
        assert graded.shift_bar == width

    # C8's own arms are untouched: a record C8 builds still carries the floor as its
    # ACCEPTANCE bar and no uncertainty at all, and C7 refuses it -- the two gates
    # disagree by design, in that order (C8's bar is the caller's declaration; C7's
    # is a measurement's)
    raw = benign_set()[1]
    assert raw.magnitude_bar_acceptance.width == FLOOR
    # C8 declares the floor as its ACCEPTANCE bar, so the record carries no
    # uncertainty to consume: no width, and therefore no basis and no unit to state
    assert raw.magnitude_bar_uncertainty is None
    with pytest.raises(c7.SourceNotMeasured) as excinfo:
        c7_grade(c7_bar(0.05), source=raw)
    assert c7_literal(c7.SOURCE_HAS_NO_UNCERTAINTY) in str(excinfo.value)

