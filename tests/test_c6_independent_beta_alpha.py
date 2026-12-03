"""C6 -- alpha and beta qualified by routes independent of the referral.

``docs/prereg/prereg_pulse_reflection_v6.md:769-786`` is the gate: the requirement
is v6:771-773, the acceptance test v6:775-778 (agreement on both alpha and beta,
"dof and chi-squared printed with every fit"), licensed by the ``|S21| =
exp(-alpha d)`` identity at v6:780-781, and not licensed by the v1 circularity at
v6:783-786 (``alpha_hat = -16.015911 +- 0.907628 m^-1``, ``chi2/dof 6.62634`` on
dof 1 vs 3).

As frozen, the gate cannot fail: v6:777-778 makes the second branch -- a
disagreement "reported as a failure of the referral" -- a *pass*, so a report
that says "the referral is unqualified" discharges C6.  That is
``docs/design/c_gate_amendments.md:223`` ("fails R3 (iii) outright: the gate
cannot fail") and the repair is :245-250: make the second branch a fail of C6 and
leave the reporting duty as the fail message.  This file tests that repair.

T1  an honest world: both routes land on the truth, the fitted constant agrees
    inside the declared bars, and the printed page is complete (VERIFIED-BY-RUN)
T2  a referral honest in beta only: an amplitude-only disagreement is a FAIL
T3  a referral honest in alpha only: a phase-only disagreement is a FAIL
T4  the gate as transcribed from v6:777-778 passes every one of those worlds
T5  the joint fit is blind to the planes: the same fit, two plane truths
T6  the bar cannot arrive by omission, by widening, or by an unbounded argument
T7  what a caller *can* still do -- inflate the fit's own sigma (a visible limit)
T8  the route bar is the measured spread, to the coverage factor it declares

The routes are the two-plane closed forms of ``emfit/independent_alpha.py``; the
fitted numbers come from ``emfit.ports.fit_line`` (``emfit/ports.py:1058``), which
is not modified here.  Everything below is synthetic on purpose: the production
record of ``tools/host/pulse-reflection/`` carries no station- or plane-resolved
voltages, so C6 cannot be discharged on it from the artefacts in this repository
(see the module's ``ROUTE_LIMITS``).
"""

import inspect
import itertools
import math

import numpy as np
import pytest

from emfit import independent_alpha as c6
from emfit import ports

# The declared world.  ``beta`` is the guided wavelength of the frozen capture
# (``F_PULSE`` is the ``run_pulse.py`` value C5 also asserts); ``alpha`` is a
# lossy board, quoted in both units so the dB-per-metre reading is checkable.
C0 = 299792458.0
F_PULSE = 5.83e9
EPS_EFF = 2.5
BETA_TRUE = 2.0 * math.pi * F_PULSE * math.sqrt(EPS_EFF) / C0
LAMBDA_G = 2.0 * math.pi / BETA_TRUE
ALPHA_TRUE = 14.0
ALPHA_TRUE_DB_PER_M = 8.685889638 * ALPHA_TRUE

SEPARATION = c6.PLANE_SEPARATION_M
SIGMA = c6.SIGMA_COMPLEX_REL
BAR = c6.BAR_COVERAGE * math.sqrt(2.0) * SIGMA / SEPARATION

STATION_SPAN = 48.0e-3
N_STATIONS = 11
GAMMA_MAGNITUDE = 0.20
SEED = 20261203
N_REPEATS = 64


# ---------------------------------------------------------------------------
# the declared world, and the two measurements of it
# ---------------------------------------------------------------------------
def _noise(reference, rng):
    """Per-plane complex noise: ``sigma`` relative on each of Re and Im."""
    gaussian = rng.normal(size=np.shape(reference)) + 1j * rng.normal(size=np.shape(reference))
    return SIGMA * np.abs(reference) * gaussian


def _referral_record(alpha, beta, rng):
    """The record C6 refers: one station scan of a forward and a reflected wave.

    ``v(z) = exp(-gamma z) - Gamma exp(+gamma z)`` with ``gamma = alpha + 1j beta``
    -- the two-wave model of :class:`emfit.ports.LineFit`, each wave decaying in
    its own direction of travel.
    """
    z = np.linspace(0.0, STATION_SPAN, N_STATIONS)
    gamma = alpha + 1j * beta
    clean = np.exp(-gamma * z) - GAMMA_MAGNITUDE * np.exp(gamma * z)
    return z, clean + _noise(clean, rng), clean


def _planes(alpha, beta, rng):
    """The independent measurement: one voltage on each of two planes.

    Near plane at ``z = 0``, far plane at ``z = d``; no reflection, no fit, no
    model.  The noise is drawn from the declared ``sigma`` and from nothing else.
    """
    near = np.exp(0.0 + 0.0j)
    far = np.exp(-(alpha + 1j * beta) * SEPARATION)
    return (near + _noise(near, rng), far + _noise(far, rng))


def _fit(z, v, reference):
    """Fit the referral and reduce it to ``(fit, chi2, dof)``.

    ``chi2`` is formed against the declared per-plane noise, per real component:
    ``sigma_c = sigma * |clean|``, so an honest fit gives ``chi2/dof ~ 1``.  The
    model is rebuilt from the fitted parameters so that the residual is the one
    the gate is judging, not a re-derivation of the fit's own bookkeeping.
    """
    fit = ports.fit_line(z, v, n_wave=2)
    if fit.alpha is None or fit.alpha_sigma is None or fit.beta_sigma is None:
        raise AssertionError(
            "the referral fit did not report alpha and its sigma: %r" % (fit,))
    gamma = fit.alpha + 1j * fit.beta
    model = (fit.forward * np.exp(-gamma * z) + fit.backward * np.exp(+gamma * z))
    sigma_c = SIGMA * np.abs(reference)
    chi2 = float(np.sum(np.abs(v - model) ** 2 / sigma_c ** 2))
    return fit, chi2, 2 * z.size - 6


def _assess(fit, chi2, dof, planes, fit_bar_scale=1.0):
    """Hand the fit and the two planes to the gate (no number is tuned here)."""
    near, far = planes
    return c6.verdict(
        alpha_fit=fit.alpha,
        beta_fit=fit.beta,
        alpha_route=c6.alpha_from_amplitude_ratio(
            near, far, plane_separation=SEPARATION),
        beta_route=c6.beta_from_phase_progression(
            near, far, plane_separation=SEPARATION),
        alpha_fit_bar=fit_bar_scale * fit.alpha_sigma,
        beta_fit_bar=fit_bar_scale * fit.beta_sigma,
        chi2=chi2,
        dof=dof)


def _frozen_c6_pass(alpha_agrees, beta_agrees, reported=True):
    """C6 exactly as transcribed from ``prereg_pulse_reflection_v6.md:777-778``.

    Pass if alpha and beta both agree, *or* if the disagreement is reported as a
    failure of the referral.  ``reported`` defaults to True because the module
    under test always reports; a gate whose reporting duty is also its pass
    condition passes whenever it is used.
    """
    return (bool(alpha_agrees) and bool(beta_agrees)) or bool(reported)


def _report(result, header):
    """The printed page of one result, as a string."""
    return c6.format_report([result], header=header)


# ---------------------------------------------------------------------------
# T1 -- the honest world
# ---------------------------------------------------------------------------
def test_t1_honest_world_agrees_and_prints_the_page():
    """Both routes recover the truth; the fitted constant agrees inside the bars.

    This is the arm that must PASS, and the printed numbers are the record of
    *how* it passed: fitted value, fit bar, route, route bar, delta, combined
    bar, the ratio in bars, chi-squared with its dof, and the state.
    """
    rng = np.random.default_rng(SEED)
    z, v, clean = _referral_record(ALPHA_TRUE, BETA_TRUE, rng)
    planes = _planes(ALPHA_TRUE, BETA_TRUE, rng)
    fit, chi2, dof = _fit(z, v, clean)
    result = _assess(fit, chi2, dof, planes)

    header = ("C6 T1 -- honest world: alpha %.6g 1/m (%.6g dB/m), beta %.6g rad/m "
              "(lambda_g %.6g mm), planes %.3g m apart"
              % (ALPHA_TRUE, ALPHA_TRUE_DB_PER_M, BETA_TRUE, LAMBDA_G * 1e3, SEPARATION))
    page = _report(result, header)
    print(page)
    print("truth    alpha %.6f  beta %.6f" % (ALPHA_TRUE, BETA_TRUE))
    print("fitted   alpha %.6f +/- %.6f  beta %.6f +/- %.6f  (chi2/dof %.4g)"
          % (fit.alpha, fit.alpha_sigma, fit.beta, fit.beta_sigma, chi2 / dof))
    print("route    alpha %.6f  beta %.6f  (declared bar %.6f each)"
          % (result["alpha"]["route"], result["beta"]["route"], c6.alpha_route_bar()))
    for name in ("alpha", "beta"):
        row = result[name]
        print("%s  delta %.6f  combined %.6f  %.3f bars  agrees %s"
              % (name, row["delta"], row["combined_bar"], row["ratio"], row["agrees"]))

    # the two routes are independent of the referral, and land on the truth
    assert result["alpha"]["route"] == pytest.approx(ALPHA_TRUE, abs=3.0 * BAR)
    assert result["beta"]["route"] == pytest.approx(BETA_TRUE, abs=3.0 * BAR)
    # the fit recovers the truth too, so agreement is a real comparison
    assert fit.alpha == pytest.approx(ALPHA_TRUE, abs=10.0 * fit.alpha_sigma)
    assert fit.beta == pytest.approx(BETA_TRUE, abs=10.0 * fit.beta_sigma)

    # the bar is the declared one, taken from the module and not from this test
    assert result["alpha"]["route_bar"] == c6.alpha_route_bar() == BAR
    assert result["beta"]["route_bar"] == c6.beta_route_bar() == BAR
    assert BAR == pytest.approx(0.35355339059327373, rel=0.0, abs=1e-15)

    assert result["state"] == "PASS-AGREEMENT"
    assert result["eligible"] is True
    assert result["alpha"]["agrees"] is True
    assert result["beta"]["agrees"] is True

    # the printed page carries every number C6:775-778 asks for
    assert "chi2 %.6g on dof %d" % (result["chi2"], result["dof"]) in page
    assert "state PASS-AGREEMENT" in page
    assert "not eligible" not in page
    assert page.startswith(header)


# ---------------------------------------------------------------------------
# T2 -- a referral honest in beta only
# ---------------------------------------------------------------------------
def test_t2_amplitude_only_disagreement_is_a_fail():
    """The planes see a loss 30 % above the fitted one: FAIL-DISAGREEMENT.

    The phase is untouched, so beta still agrees -- the gate must fail on the one
    quantity that disagrees, and the fail must carry the reporting duty rather
    than being discharged by it.
    """
    rng = np.random.default_rng(SEED + 1)
    z, v, clean = _referral_record(ALPHA_TRUE, BETA_TRUE, rng)
    planes = _planes(1.3 * ALPHA_TRUE, BETA_TRUE, rng)
    fit, chi2, dof = _fit(z, v, clean)
    result = _assess(fit, chi2, dof, planes)

    print(_report(result, "C6 T2 -- planes at 1.3 * alpha_true, beta true"))
    assert result["state"] == "FAIL-DISAGREEMENT"
    assert result["eligible"] is False
    assert result["alpha"]["agrees"] is False
    assert result["beta"]["agrees"] is True
    assert result["alpha"]["ratio"] > 1.0
    assert result["beta"]["ratio"] < 1.0
    assert "failure of the referral" in result["reason"]
    assert "NOT qualified" in result["agreement"]
    # the same page also fails the frozen transcription only via the repair
    assert _frozen_c6_pass(result["alpha"]["agrees"], result["beta"]["agrees"]) is True


# ---------------------------------------------------------------------------
# T3 -- a referral honest in alpha only
# ---------------------------------------------------------------------------
def test_t3_phase_only_disagreement_is_a_fail():
    """The planes see a phase constant 2 % high: FAIL-DISAGREEMENT.

    2 % of ``beta_true`` is 3.864 rad/m against a declared bar of 0.354 rad/m, so
    the perturbation is eleven bars from the noise floor: the arm fails because
    the phase disagrees, not because the measurement was unlucky.
    """
    rng = np.random.default_rng(SEED + 2)
    z, v, clean = _referral_record(ALPHA_TRUE, BETA_TRUE, rng)
    planes = _planes(ALPHA_TRUE, 1.02 * BETA_TRUE, rng)
    fit, chi2, dof = _fit(z, v, clean)
    result = _assess(fit, chi2, dof, planes)

    print(_report(result, "C6 T3 -- planes at 1.02 * beta_true, alpha true"))
    assert 0.02 * BETA_TRUE > 5.0 * c6.beta_route_bar()
    assert result["state"] == "FAIL-DISAGREEMENT"
    assert result["eligible"] is False
    assert result["beta"]["agrees"] is False
    assert result["alpha"]["agrees"] is True
    assert "failure of the referral" in result["reason"]


# ---------------------------------------------------------------------------
# T4 -- the gate as frozen, and the repair
# ---------------------------------------------------------------------------
def test_t4_the_frozen_gate_cannot_fail():
    """C6 as transcribed from v6:777-778 passes both perturbed worlds.

    Every combination of the two agreement flags is a pass as long as the failure
    was reported -- which it always is, because reporting is what a gate does.
    The module returns FAIL-DISAGREEMENT for the same worlds; that difference is
    the repair at ``docs/design/c_gate_amendments.md:245-250`` and is the whole
    of what this milestone changes.
    """
    outcomes = {}
    for alpha_agrees, beta_agrees in itertools.product((True, False), repeat=2):
        outcomes[(alpha_agrees, beta_agrees)] = _frozen_c6_pass(alpha_agrees, beta_agrees)
    print("frozen v6:777-778 pass table %r" % (outcomes,))
    assert all(outcomes.values()), outcomes
    assert outcomes[(False, False)] is True
    assert outcomes[(False, True)] is True
    assert outcomes[(True, False)] is True
    # only an unreported disagreement fails the frozen gate, and an unreported
    # disagreement is not a state the module can produce
    assert _frozen_c6_pass(False, False, reported=False) is False

    for planes_truth, name in (((1.3 * ALPHA_TRUE, BETA_TRUE), "amplitude"),
                               ((ALPHA_TRUE, 1.02 * BETA_TRUE), "phase")):
        rng = np.random.default_rng(SEED + 3)
        z, v, clean = _referral_record(ALPHA_TRUE, BETA_TRUE, rng)
        fit, chi2, dof = _fit(z, v, clean)
        result = _assess(fit, chi2, dof, _planes(*planes_truth, rng))
        frozen = _frozen_c6_pass(result["alpha"]["agrees"], result["beta"]["agrees"])
        print("T4 %-11s frozen gate -> %s ; emfit.independent_alpha -> %s"
              % (name, "PASS" if frozen else "FAIL", result["state"]))
        assert frozen is True
        assert result["state"] == "FAIL-DISAGREEMENT"
        assert result["eligible"] is False


# ---------------------------------------------------------------------------
# T5 -- the joint fit is blind to the planes
# ---------------------------------------------------------------------------
def test_t5_the_fit_cannot_see_the_planes():
    """One referral record, two plane truths: the fit is bitwise identical.

    The fit's own sigma is internal -- it is the scatter of the residual at the
    stations -- so nothing in the referral can know that the loss measured across
    the two planes is different.  The same fitted numbers therefore produce a
    PASS and a FAIL depending only on the planes, which is exactly why the routes
    and not the covariance are what qualify the referral.  This is the structural
    form of the blind spot the v1 numbers show at v6:783-786.
    """
    rng = np.random.default_rng(SEED + 4)
    z, v, clean = _referral_record(ALPHA_TRUE, BETA_TRUE, rng)
    fit, chi2, dof = _fit(z, v, clean)
    honest = _assess(fit, chi2, dof, _planes(ALPHA_TRUE, BETA_TRUE, rng))
    wrong = _assess(fit, chi2, dof, _planes(1.3 * ALPHA_TRUE, BETA_TRUE, rng))

    for name in ("alpha", "beta"):
        assert wrong[name]["fit"] == honest[name]["fit"]
        assert wrong[name]["fit_bar"] == honest[name]["fit_bar"]
        assert wrong[name]["delta"] != honest[name]["delta"]
    assert wrong["chi2"] == honest["chi2"]
    assert wrong["chi2_per_dof"] == honest["chi2_per_dof"]
    assert wrong["dof"] == honest["dof"]

    assert honest["state"] == "PASS-AGREEMENT"
    assert wrong["state"] == "FAIL-DISAGREEMENT"

    # the wrong world looks healthy from inside the fit: small residual, sane chi2
    print("T5 fit residual %.3g, chi2/dof %.4g, alpha_sigma %.4g (scale of the "
          "disagreement: alpha delta %.4g)" % (fit.residual, chi2 / dof, fit.alpha_sigma,
                                               wrong["alpha"]["delta"]))
    assert fit.residual < 1e-2
    assert 0.0 < chi2 / dof < 3.0
    assert wrong["alpha"]["ratio"] > 1.0


# ---------------------------------------------------------------------------
# T6 -- the bar cannot arrive by omission or by widening
# ---------------------------------------------------------------------------
def test_t6_the_bar_is_not_a_call_site_parameter():
    """No argument of the gate can widen, scale, or omit a bar.

    Six checks: every parameter of :func:`emfit.independent_alpha.verdict` is
    keyword-only and has no default; no parameter is named after a way of
    softening a comparison; the two bar functions take no argument at all and
    refuse one; each required number raises ``TypeError`` if omitted or ``None``;
    the combined bar is the plain quadrature sum; and a bar of zero width is
    ``INDETERMINATE`` rather than agreement.
    """
    parameters = inspect.signature(c6.verdict).parameters
    assert [p.kind for p in parameters.values()] == [inspect.Parameter.KEYWORD_ONLY] * 8
    assert all(p.default is inspect.Parameter.empty for p in parameters.values())
    assert set(parameters) == {
        "alpha_fit", "beta_fit", "alpha_route", "beta_route",
        "alpha_fit_bar", "beta_fit_bar", "chi2", "dof"}

    banned = ("tolerance", "atol", "rtol", "scale", "slack", "expand", "factor",
              "widen", "pad", "margin", "bar_scale", "sigma")
    offenders = [name for name in parameters
                 if any(word in name.lower() for word in banned)]
    assert offenders == [], offenders

    for bar in (c6.alpha_route_bar, c6.beta_route_bar):
        assert dict(inspect.signature(bar).parameters) == {}
        with pytest.raises(TypeError):
            bar(1.0)
        with pytest.raises(TypeError):
            bar(scale=2.0)

    assert c6.combined_bar(3.0, 4.0) == 5.0
    assert c6.combined_bar(c6.alpha_route_bar(), c6.beta_route_bar()) == pytest.approx(
        math.hypot(BAR, BAR), rel=0.0, abs=0.0)

    rng = np.random.default_rng(SEED + 5)
    z, v, clean = _referral_record(ALPHA_TRUE, BETA_TRUE, rng)
    fit, chi2, dof = _fit(z, v, clean)
    near, far = _planes(ALPHA_TRUE, BETA_TRUE, rng)
    complete = dict(
        alpha_fit=fit.alpha, beta_fit=fit.beta,
        alpha_route=c6.alpha_from_amplitude_ratio(near, far, plane_separation=SEPARATION),
        beta_route=c6.beta_from_phase_progression(near, far, plane_separation=SEPARATION),
        alpha_fit_bar=float(fit.alpha_sigma), beta_fit_bar=float(fit.beta_sigma),
        chi2=chi2, dof=dof)

    for missing in ("alpha_fit_bar", "beta_fit_bar", "chi2", "dof"):
        partial = dict(complete)
        del partial[missing]
        with pytest.raises(TypeError):
            c6.verdict(**partial)
        nulled = dict(complete)
        nulled[missing] = None
        with pytest.raises(TypeError):
            c6.verdict(**nulled)

    with pytest.raises(TypeError):
        c6.verdict(complete["alpha_fit"], complete["beta_fit"], complete["alpha_route"],
                   complete["beta_route"], complete["alpha_fit_bar"],
                   complete["beta_fit_bar"], complete["chi2"], complete["dof"])

    with pytest.raises(ValueError):
        c6.verdict(**dict(complete, dof=0))

    assert c6.verdict(**complete)["state"] == "PASS-AGREEMENT"

    no_measurement = c6.verdict(**dict(complete, alpha_route=float("nan")))
    print("T6 alpha_route = nan -> %s" % (no_measurement["state"],))
    assert no_measurement["state"] == "FAIL-NO-MEASUREMENT"
    assert no_measurement["eligible"] is False

    zero_bar = c6.verdict(**dict(complete, alpha_fit_bar=0.0))
    print("T6 alpha_fit_bar = 0 -> %s" % (zero_bar["state"],))
    assert zero_bar["state"] == "INDETERMINATE"
    assert zero_bar["eligible"] is False


# ---------------------------------------------------------------------------
# T7 -- what a caller can still do, and how visible it is
# ---------------------------------------------------------------------------
def test_t7_an_inflated_fit_sigma_can_buy_a_pass():
    """The remaining loosening a caller controls: the fit's own sigma.

    Inflating ``alpha_fit_bar`` by 1000 turns T2's ``FAIL-DISAGREEMENT`` into
    ``PASS-AGREEMENT``.  The route bar does not move -- it is not a parameter --
    and the printed page shows the inflated bar, so the passing state is visible
    as a pass bought rather than measured.  This test records the limit; it does
    not license it.
    """
    rng = np.random.default_rng(SEED + 6)
    z, v, clean = _referral_record(ALPHA_TRUE, BETA_TRUE, rng)
    planes = _planes(1.3 * ALPHA_TRUE, BETA_TRUE, rng)
    fit, chi2, dof = _fit(z, v, clean)
    honest = _assess(fit, chi2, dof, planes)
    inflated = _assess(fit, chi2, dof, planes, fit_bar_scale=1000.0)

    assert honest["state"] == "FAIL-DISAGREEMENT"
    assert inflated["state"] == "PASS-AGREEMENT"
    assert inflated["eligible"] is True
    assert inflated["alpha"]["fit_bar"] > 100.0 * honest["alpha"]["fit_bar"]
    assert inflated["alpha"]["route_bar"] == honest["alpha"]["route_bar"] == c6.alpha_route_bar()
    assert inflated["beta"]["route_bar"] == c6.beta_route_bar()

    page = _report(inflated, "C6 T7 -- alpha_fit_bar inflated 1000x")
    print(page)
    assert "fitted %-13.6f" % inflated["alpha"]["fit"] in page
    assert "%.3g" % inflated["alpha"]["fit_bar"] in page
    assert "state PASS-AGREEMENT" in page


# ---------------------------------------------------------------------------
# T8 -- the route bar against the measured spread
# ---------------------------------------------------------------------------
def test_t8_the_declared_bar_is_the_measured_spread():
    """``BAR_COVERAGE`` is not a wish: 64 repetitions of the two planes scatter
    at ``sqrt(2) sigma / d``, so the declared bar is the coverage factor times the
    spread actually observed -- and the disagreement each perturbed world asserts
    is many bars above it.
    """
    rng = np.random.default_rng(SEED + 7)
    alpha_route = np.empty(N_REPEATS)
    beta_route = np.empty(N_REPEATS)
    for k in range(N_REPEATS):
        near, far = _planes(ALPHA_TRUE, BETA_TRUE, rng)
        alpha_route[k] = c6.alpha_from_amplitude_ratio(
            near, far, plane_separation=SEPARATION)
        beta_route[k] = c6.beta_from_phase_progression(
            near, far, plane_separation=SEPARATION)

    alpha_spread = float(np.std(alpha_route, ddof=1))
    beta_spread = float(np.std(beta_route, ddof=1))
    alpha_mean = float(np.mean(alpha_route))
    beta_mean = float(np.mean(beta_route))
    print("T8 %d repetitions" % (N_REPEATS,))
    print("  alpha route mean %.6f (truth %.6f) spread %.6f; declared bar %.6f "
          "(= %.3f x spread)" % (alpha_mean, ALPHA_TRUE, alpha_spread, BAR,
                                 BAR / alpha_spread))
    print("  beta  route mean %.6f (truth %.6f) spread %.6f; declared bar %.6f "
          "(= %.3f x spread)" % (beta_mean, BETA_TRUE, beta_spread, BAR,
                                 BAR / beta_spread))
    print("  resolution: alpha 30%% of truth = %.4f > 5 bars = %.4f ; "
          "beta 2%% of truth = %.4f > 5 bars = %.4f"
          % (0.3 * ALPHA_TRUE, 5.0 * c6.alpha_route_bar(),
             0.02 * BETA_TRUE, 5.0 * c6.beta_route_bar()))

    assert c6.alpha_route_bar() == pytest.approx(c6.BAR_COVERAGE * alpha_spread, rel=0.35)
    assert c6.beta_route_bar() == pytest.approx(c6.BAR_COVERAGE * beta_spread, rel=0.35)
    assert alpha_mean == pytest.approx(ALPHA_TRUE, abs=3.0 * c6.alpha_route_bar())
    assert beta_mean == pytest.approx(BETA_TRUE, abs=3.0 * c6.beta_route_bar())

    # the disagreements the other arms assert are far outside this resolution
    assert 0.3 * ALPHA_TRUE > 5.0 * c6.alpha_route_bar()
    assert 0.02 * BETA_TRUE > 5.0 * c6.beta_route_bar()
