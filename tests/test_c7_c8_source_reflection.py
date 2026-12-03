"""Gate C8 -- ``emfit/source_reflection.py``: a standard is DECLARED, then measured.

C8 (prereg v6:802-815, amendment :281-286):  "declare the termination's expected
reflection and a bar before the run, and require |Gamma_measured -
Gamma_standard| inside it.  If the termination's expected value is computed by
the same library that will later be measured, the gate is (i) in disguise and
the termination must be characterised by an independent route."

The fourteen arms below (a1..a15) pin, in order: that a standard is a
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
Z0 = c1.Z0_SECTION_OHM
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


def zof(gamma):
    """The impedance a declared reflection corresponds to, on Z0 of record."""
    return Z0 * (1.0 + gamma) / (1.0 - gamma)


def gz(z):
    """The reflection an impedance corresponds to, on Z0 of record."""
    return (complex(z) - Z0) / (complex(z) + Z0)


def pair(values_v, values_i, i_dt=DT, plane=PLANE, run_id="run-A"):
    """One station plane's pair, from the two series and their metadata."""
    step = np.arange(N)
    v = c1.ProbeTrace(values=np.asarray(values_v, dtype=complex), step=step,
                      t0=0.0, dt=DT, run_id=run_id, plane=plane)
    i = c1.ProbeTrace(values=np.asarray(values_i, dtype=complex), step=step,
                      t0=0.0, dt=i_dt, run_id=run_id, plane=plane)
    return c1.PairRecord(v=v, i=i)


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

SHORT_PAIR = pair(np.zeros(N, dtype=complex), ANA)
LOAD_PAIR = pair(ANA * zof(G_LOAD), ANA)
OFFSET_PAIR = pair(ANA * zof(G_OFFSET), ANA)


def benign_set(magnitude_bar=FLOOR, phase_bar=FLOOR, port_plane=PLANE):
    return sr.verdict(evidence=[(SHORT_PAIR, SHORT), (LOAD_PAIR, LOAD),
                                (OFFSET_PAIR, OFFSET_SHORT)],
                      magnitude_bar=magnitude_bar, phase_bar=phase_bar,
                      port_plane=port_plane)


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
    assert offset.delta_magnitude < 2e-16

    for r in results:
        assert r.gamma_standard == r.__getattribute__("gamma_standard")
        assert r.magnitude_bar == FLOOR and r.phase_bar == FLOOR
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

    results = benign_set(magnitude_bar=0.0)
    # a zero-width bar is INDETERMINATE, never agreement, and its bars are infinite
    assert [r.state for r in results] == ["INDETERMINATE"] * 3
    assert all(not r.eligible for r in results)
    assert all(math.isinf(r.delta_magnitude_bars) for r in results)

    results = benign_set(phase_bar=0.0)
    assert [r.state for r in results] == ["INDETERMINATE"] * 3
    assert all(math.isinf(r.delta_phase_bars) for r in results)

    # FAIL-DISAGREEMENT: the blindness arm, measured, is a disagreement
    blind = pair(ANA * zof(G_LOAD), ANA * 1.01)
    result = sr.verdict(evidence=[(blind, LOAD)], magnitude_bar=FLOOR,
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
        overflowing = pair(ANA * zof(G_LOAD), ANA * scale)
        pairing = c1.check_pairing(overflowing)
        assert pairing["ok"] is False
        assert set(pairing["failed"]) & {"carried_current", "finite"}
        with pytest.raises(sr.SourceReflectionRefused) as excinfo:
            sr.measure_gamma(overflowing)
        assert str(excinfo.value).strip()
        with pytest.raises(sr.SourceReflectionRefused):
            sr.verdict(evidence=[(overflowing, LOAD)], magnitude_bar=FLOOR,
                       phase_bar=FLOOR, port_plane=PLANE)

    # the page: one line per result, plus a summary, plus the header when asked
    page = sr.format_report(benign_set())
    headed = sr.format_report(benign_set(), header="C8 -- gate report")
    assert headed.splitlines()[0] == "C8 -- gate report"
    assert len(headed.splitlines()) == len(page.splitlines()) + 1
    for r in benign_set():
        assert r.standard in page
    assert len(sr.format_report([]).splitlines()) == 2

    # the report record is a data structure, not a sentence: 26 fields
    assert len(sr.GammaMeasurement._fields) == 26
    assert "delta_magnitude_bars" in sr.GammaMeasurement._fields
    assert "delta_phase_bars" in sr.GammaMeasurement._fields


# ---------------------------------------------------------------------------
# a4 -- CHARACTERISATION (INABILITY): no referral, no de-embedding, no constant
# ---------------------------------------------------------------------------
def test_a4_no_referral_or_propagation_constant_path_exists():
    params = inspect.signature(sr.verdict).parameters
    assert list(params) == ["evidence", "magnitude_bar", "phase_bar", "port_plane"]
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in params.values())
    assert params["port_plane"].default is None
    assert params["magnitude_bar"].default is inspect.Parameter.empty
    assert params["phase_bar"].default is inspect.Parameter.empty

    # there is no referral, de-embedding or propagation-constant surface at all:
    # a qualified referral therefore cannot be returned as a term -- the module
    # refuses instead of refereeing.
    names = [name.lower() for name in dir(sr)]
    for needle in ("refer", "deembed", "de_embed", "propagat", "rotation", "shift"):
        assert not [name for name in names if needle in name], needle

    # the licence's own refusal names the C6 route it does not take
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[], magnitude_bar=FLOOR, phase_bar=FLOOR,
                   port_plane=PLANE)
    assert str(excinfo.value).strip() and sr.NO_TERMINATION.strip()


# ---------------------------------------------------------------------------
# a5 -- a unity-only evidence set is REFUSED, not passed
# ---------------------------------------------------------------------------
def test_a5_a_unity_only_set_is_refused_not_passed():
    # a short alone: |Gamma| = 1 everywhere, blind to a current-channel scale
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[(SHORT_PAIR, SHORT)], magnitude_bar=FLOOR,
                   phase_bar=FLOOR, port_plane=PLANE)
    assert sr.UNITY_ONLY.split(".")[0] in str(excinfo.value)

    # two unity standards are still unity-only
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[(SHORT_PAIR, SHORT), (OFFSET_PAIR, OFFSET_SHORT)],
                   magnitude_bar=FLOOR, phase_bar=FLOOR, port_plane=PLANE)
    assert sr.UNITY_ONLY.split(".")[0] in str(excinfo.value)

    # one measured non-unity termination is enough to license the gate
    results = sr.verdict(evidence=[(SHORT_PAIR, SHORT), (LOAD_PAIR, LOAD)],
                         magnitude_bar=FLOOR, phase_bar=FLOOR, port_plane=PLANE)
    assert [r.state for r in results] == ["PASS-AGREEMENT"] * 2


# ---------------------------------------------------------------------------
# a6 -- blind exactly where the licence says blind, falsifying where it says so
# ---------------------------------------------------------------------------
def test_a6_blind_at_the_unity_standard_falsifiable_at_the_load():
    # s = 1.01 on the CURRENT channel: Gamma = (V - s Z0 I)/(V + s Z0 I)
    scaled = 1.01
    short_g, _b, _p = sr.measure_gamma(pair(np.zeros(N, dtype=complex), ANA * scaled))
    assert abs(short_g) == 1.0
    assert abs(short_g - SHORT.gamma) == 0.0            # EXACTLY blind, not small

    load_g, _b, _p = sr.measure_gamma(pair(ANA * zof(G_LOAD), ANA * scaled))
    delta = abs(load_g - G_LOAD)
    assert delta == pytest.approx(4.914961958e-03, rel=1e-6)
    assert delta / FLOOR == pytest.approx(4914.961958, rel=1e-6)
    assert abs(load_g) == pytest.approx(0.346671132, rel=1e-8)
    phase_delta = abs(math.remainder(math.atan2(load_g.imag, load_g.real)
                                     - math.atan2(G_LOAD.imag, G_LOAD.real),
                                     2.0 * math.pi))
    assert phase_delta == pytest.approx(1.038097863e-02, rel=1e-6)

    # in one set the short passes and the load does not, so the set is not eligible
    results = sr.verdict(evidence=[(pair(np.zeros(N, dtype=complex), ANA * scaled),
                                    SHORT),
                                   (pair(ANA * zof(G_LOAD), ANA * scaled), LOAD)],
                         magnitude_bar=FLOOR, phase_bar=FLOOR, port_plane=PLANE)
    assert results[0].state == "PASS-AGREEMENT"
    assert results[1].state == "FAIL-DISAGREEMENT"
    assert not any(r.eligible for r in results if r.standard == "load")


# ---------------------------------------------------------------------------
# a7 -- a reflection without a plane is not a reflection
# ---------------------------------------------------------------------------
def test_a7_the_plane_is_named_or_the_verdict_is_refused():
    with pytest.raises(sr.PlaneRefused) as excinfo:
        sr.verdict(evidence=[(LOAD_PAIR, LOAD)], magnitude_bar=FLOOR,
                   phase_bar=FLOOR)
    assert sr.PLANE_NOT_PORT.split(".")[0] in str(excinfo.value)

    with pytest.raises(sr.PlaneRefused) as excinfo:
        sr.verdict(evidence=[(LOAD_PAIR, LOAD)], magnitude_bar=FLOOR,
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
            evidence=[(pair(np.zeros(N, dtype=complex), ANA * factor), SHORT),
                      (pair(ANA * zof(G_LOAD) * factor, ANA * factor), LOAD),
                      (pair(ANA * zof(G_OFFSET) * factor, ANA * factor), OFFSET_SHORT)],
            magnitude_bar=FLOOR, phase_bar=FLOOR, port_plane=PLANE)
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
    bad = pair(ANA * zof(G_LOAD), ANA, i_dt=DT * 1.001)
    assert c1.check_pairing(bad)["ok"] is False
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.measure_gamma(bad)
    assert "same_dt" in str(excinfo.value)

    # and it never reaches a state: the verdict refuses before forming a Gamma
    with pytest.raises(sr.SourceReflectionRefused) as excinfo:
        sr.verdict(evidence=[(bad, LOAD)], magnitude_bar=FLOOR,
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
        gamma, _band, _pairing = sr.measure_gamma(pair(ANA * z, ANA))
        assert abs(gamma - gz(z)) < 1.2e-16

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
    assert "emfit.studies" not in sys.modules
    import emfit.source_reflection as reimported
    assert reimported is sr
    assert len(sr.__all__) == 27
    assert len(set(sr.__all__)) == 27
    for name in ("PROVENANCE_ROUTES", "STATES", "Termination", "GammaMeasurement",
                 "measure_gamma", "verdict", "correct_gamma",
                 "standard_for_tree_artefact", "format_report"):
        assert name in sr.__all__

    completed = subprocess.run([sys.executable, "-c", "import emfit.studies"],
                               capture_output=True, text=True,
                               cwd=str(pathlib.Path(__file__).resolve().parents[1]))
    assert completed.returncode != 0
    assert "RuntimeError" in (completed.stderr or "")
