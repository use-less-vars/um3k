"""Gate C6 -- propagation constant qualified by routes independent of the referral.

Frozen sources, and what each one actually says
-----------------------------------------------
``docs/prereg/prereg_pulse_reflection_v6.md:769-786`` is C6, "Propagation-constant
qualification (Level 2 prerequisite only)" (v6:769).  The requirement (v6:771-773)
is a propagation constant "qualified by a route independent of the reflection
record being referred: alpha and beta each measured with uncertainty, not jointly
fitted out of the same data".  The acceptance test (v6:775-778) names the routes
-- "two-plane phase progression for beta, a transmission or calorimetric route
for alpha" -- asks for a bar on each and then to "compare the fitted alpha_hat
against them", states the pass condition -- "agreement inside the combined bars,
or disagreement reported as a failure of the referral" -- and adds "dof and
chi-squared printed with every fit, as Part 1 section 5.2 already requires".
v6:780-781 is what passing licenses (the Level 2 referral of ``Gamma_loc(x_s)`` to
``x_0``, the band and the cross-section, nothing else); v6:783-786 is what it does
not, and it names the construction this module exists to refuse: "the circular
construction v1 used: a joint fit of alpha from a reflection-only record.
Concretely, alpha_hat = -16.015911 +/- 0.907628 m^-1 with chi2/dof 6.62634 on dof
1 against 3 on dof 2 is the circularity named in Part 1 section 5.3".

Why this module exists (the R3 repair)
--------------------------------------
``docs/design/c_gate_amendments.md:245`` records C6 as failing R3 (iii) "outright:
the gate cannot fail", and :268-272 states the repair: "Both alternatives are
passes.  The gate therefore passes for every value of the fitted alpha_hat ...
make the second branch a **fail** of C6 (a disagreement is information that the
referral is unqualified, not a discharge of the gate), leaving the reporting duty
as the fail message rather than the pass condition."  So here a disagreement is
:data:`STATES`' ``FAIL-DISAGREEMENT`` and its ``reason`` carries the reporting
duty; there is no reading of this module under which a disagreement is eligible.
Nothing in :mod:`emfit.ports` is changed: the referral fit is called, never
redefined.

The two routes, and why they are independent of the referral
------------------------------------------------------------
* beta -- :func:`beta_from_phase_progression`: the phase progression between the
  same two planes, ``beta = -angle(v_far / v_near) / d``.  This is the "two-plane
  phase progression" of v6:776-777.
* alpha -- :func:`alpha_from_amplitude_ratio`: the log-amplitude difference
  between those two planes, ``alpha = -ln(|v_far| / |v_near|) / d``.  This is the
  transmission route of v6:777 in its two-plane form: a section of length ``d``
  transmits ``|S21| = exp(-alpha d)``, i.e. ``alpha = -ln|S21| / d``
  (``emfit/ports.py:1065-1070``, the identity :func:`emfit.ports.fit_line`
  documents for its own ``alpha``).

Neither route fits anything: no least squares, no model, no parameter estimated
by optimisation -- the closed form *is* the measurement.  Neither route reads any
quantity from the reflection record being referred; the fitted ``alpha_hat`` is
the thing *compared*, never an input.  What the two routes do share is the pair
of planes themselves: they are independent estimators of *different* parameters
from the same two voltages, not two independent experiments.  That is what C6
asks for -- independence from the referand -- and it is not more than that.

The bar, and why it cannot be widened from a call site
------------------------------------------------------
Each route is reported with a bar computed from the declared acquisition noise,
and the fit is compared against the route through the *combined* bar
``sqrt(bar_route^2 + bar_fit^2)``.

:data:`PLANE_SEPARATION_M`, :data:`SIGMA_COMPLEX_REL` and :data:`BAR_COVERAGE`
are module constants, frozen before any measurement in
``tests/test_c6_independent_beta_alpha.py`` was taken.  :func:`alpha_route_bar`
and :func:`beta_route_bar` take **no arguments at all**, so the route bar cannot
be widened from a call site: there is no call site at which to widen it.  The
only bar a caller supplies is the fit's own sigma, which v6:775-778 requires the
fit to produce; it is echoed in the returned dict and printed by
:func:`format_report`, so an inflated one is visible rather than silent.

Epistemic state of what this module returns
-------------------------------------------
A verdict is a statement about the *voltages handed in*: both routes are
evaluated from those voltages and the verdict compares them with the numbers the
fit produced from its own record.  It is VERIFIED-BY-RUN against those inputs and
against nothing else.  It does not qualify the production record of
``tools/host/pulse-reflection/`` and cannot: see :data:`ROUTE_LIMITS`.

Four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9): PASS-AGREEMENT,
FAIL-DISAGREEMENT, FAIL-NO-MEASUREMENT, INDETERMINATE.  Only PASS-AGREEMENT is
eligible.  A non-finite number is FAIL-NO-MEASUREMENT, never a pass (invariant 8:
silent failure is the default mode); a zero or missing bar is INDETERMINATE,
because a bar of zero is a claim of infinite precision that no measurement
supports, and it is not read as agreement.
"""

from __future__ import annotations

import math

import numpy as np

__all__ = [
    "PLANE_SEPARATION_M", "SIGMA_COMPLEX_REL", "BAR_COVERAGE",
    "C6_CITATION", "C6_REPAIR_CITATION", "ROUTE_LIMITS", "STATES",
    "alpha_from_amplitude_ratio", "beta_from_phase_progression",
    "alpha_route_bar", "beta_route_bar", "combined_bar",
    "verdict", "format_report",
]

#: Where the gate is, clause by clause (``docs/kb/CORE/00_invariants.md`` 7).
C6_CITATION = (
    "C6: docs/prereg/prereg_pulse_reflection_v6.md:769-786 (requirement v6:771-773, "
    "acceptance test v6:775-778, licensed v6:780-781, not licensed v6:783-786)")

#: The audit finding and its minimal repair.
C6_REPAIR_CITATION = (
    "docs/design/c_gate_amendments.md:245 (fails R3 (iii) outright: the gate cannot fail) "
    "and :270-272 (make the second branch a fail of C6)")

#: What these routes cannot do, so a PASS cannot be mistaken for more than it is.
ROUTE_LIMITS = (
    "two planes only: the route bar is the declared per-plane noise propagated through the "
    "closed form, so it cannot bound a *systematic* error common to both planes (probe "
    "placement, a mode other than the dominant one, dispersion between the planes). "
    "The production record of tools/host/pulse-reflection/ carries no station- or "
    "plane-resolved voltages, so C6 cannot be discharged on it from the artefacts in this "
    "repository; the gate is made runnable and failable, not passed")

# The three declarations the bar is built from.  They are constants because a bar that
# a call site can widen is not a bar (docs/design/c_gate_amendments.md:270-272), and
# they predate every measurement in tests/test_c6_independent_beta_alpha.py.

#: Distance between the two measurement planes [m].  A wave is resolvable over it while
#: ``beta * d < pi`` -- the same limit :func:`emfit.ports.fit_beta` scans within
#: ("beyond one half cycle per station spacing the stations cannot see the wave at all",
#: ``emfit/ports.py:886-889``) and the reason :func:`emfit.ports.suggest_probe_spacing`
#: (:1267-1284) keeps ``beta_max * d <= fraction * pi``.
PLANE_SEPARATION_M = 12.0e-3

#: Declared per-plane measurement noise: the relative complex error on a plane voltage,
#: i.e. 0.1 % on the amplitude and 1 mrad on the phase.  A property of the acquisition,
#: declared rather than measured -- nothing in this module reads it back from data.
#:
#: Declared, and *underived*: the number is **proposed, not derived**, and
#: the operator should rule on it -- the flag this tree already carries for an underived number
#: (reports/2026-10-26_13-52-03_Design_pass_1__modal_port_pipeline_ownership__and_.md:182, at the
#: number itself, and in the registers that quote it, docs/design/d52b_claim_inventory.md:121 and
#: docs/design/soundness.md:265).  Nothing in this tree measures or derives 1.0e-3, and no
#: uncertainty budget for the acquisition is recorded anywhere, so the width is a DECLARED
#: property of the acquisition, not a measured one.  A campaign that quotes this sigma quotes
#: that status with it.
SIGMA_COMPLEX_REL = 1.0e-3

#: Coverage factor of the qualification bar.  A bar that must not fail an honest
#: measurement by chance is set at 3 sigma: at 2 sigma an honest world is rejected
#: ~5 % of the time per quantity, and the gate compares two.
BAR_COVERAGE = 3.0

#: The four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9).
STATES = ("PASS-AGREEMENT", "FAIL-DISAGREEMENT", "FAIL-NO-MEASUREMENT", "INDETERMINATE")


# ---------------------------------------------------------------------------
# validation
# ---------------------------------------------------------------------------
def _as_plane(name: str, values) -> np.ndarray:
    """One plane's voltage(s) as a flat complex array, refusing the unmeasured."""
    arr = np.asarray(values, dtype=complex)
    if arr.ndim > 1:
        raise ValueError("%s must be a scalar or a 1-D array of plane voltages, got shape %r"
                         % (name, arr.shape))
    if arr.size == 0:
        raise ValueError("%s is empty: an empty plane is not a measurement" % (name,))
    if not np.all(np.isfinite(arr)):
        raise ValueError("%s holds a non-finite value: an unmeasured plane is not a "
                         "measurement (docs/kb/CORE/00_invariants.md 8)" % (name,))
    return arr


def _separation(plane_separation) -> float:
    if plane_separation is None:
        raise TypeError(
            "plane_separation is required and has no default -- a route whose geometry is "
            "unstated has no scale, and the bar is quoted per metre of it (%s)"
            % (C6_CITATION,))
    d = float(plane_separation)
    if not (math.isfinite(d) and d > 0.0):
        raise ValueError("plane_separation must be finite and > 0, got %r" % (plane_separation,))
    return d


def _shrink(values):
    flat = np.ravel(values)
    return float(flat[0]) if flat.size == 1 else values


# ---------------------------------------------------------------------------
# the two routes -- closed forms, no fit anywhere in either
# ---------------------------------------------------------------------------
def alpha_from_amplitude_ratio(v_near, v_far, *, plane_separation):
    """``alpha`` from the log-amplitude difference between two planes [1/m].

    ``v_near`` and ``v_far`` are the voltages at the near and the far plane of the
    uniform section, ``plane_separation`` metres apart, with the far plane further
    along ``+z``.  A wave ``A exp(-(alpha + 1j beta) z)`` gives
    ``|v_far| / |v_near| = exp(-alpha d)``, so

        ``alpha = -ln(|v_far| / |v_near|) / d``

    which is the transmission route of ``prereg_pulse_reflection_v6.md:777``:
    ``|S21| = exp(-alpha d)`` over the section, i.e. ``alpha = -ln|S21| / d``
    (``emfit/ports.py:1065-1070``).  Positive for a decaying wave, matching the sign
    convention of :class:`emfit.ports.LineFit`.  No fit, no model, no reflection
    record: nothing here is estimated, so there is nothing for a bar to come from
    inside the estimator -- the bar is :func:`alpha_route_bar`.

    Returns a float for scalar inputs, an array for array inputs.

    Raises
    ------
    TypeError
        If ``plane_separation`` is omitted, or passed as ``None``.
    ValueError
        If a plane is empty, non-finite, or has zero amplitude (no ratio exists),
        or if ``plane_separation`` is not finite and positive.
    """
    d = _separation(plane_separation)
    near = _as_plane("v_near", v_near)
    far = _as_plane("v_far", v_far)
    if near.shape != far.shape:
        raise ValueError("v_near and v_far must have the same shape, got %r and %r"
                         % (near.shape, far.shape))
    a_near = np.abs(near)
    a_far = np.abs(far)
    if np.any(a_near == 0.0) or np.any(a_far == 0.0):
        raise ValueError("a plane voltage is zero: no amplitude ratio, hence no alpha")
    return _shrink(-np.log(a_far / a_near) / d)


def beta_from_phase_progression(v_near, v_far, *, plane_separation):
    """``beta`` from the two-plane phase progression [rad/m].

    ``beta = -angle(v_far / v_near) / d`` -- the "two-plane phase progression" of
    ``prereg_pulse_reflection_v6.md:776-777``.  The phase difference is measured
    modulo ``2*pi``, so the route is only a measurement of ``beta`` while
    ``beta * d < pi``; beyond that the planes cannot see the wave, exactly as in
    :func:`emfit.ports.fit_beta` ("beyond one half cycle per station spacing the
    stations cannot see the wave at all", ``emfit/ports.py:886-889``).  Only a
    forward wave is measured, so ``beta`` is positive by construction -- the same
    convention :func:`emfit.ports.fit_beta` and :class:`emfit.ports.LineFit` keep.

    Returns a float for scalar inputs, an array for array inputs.

    Raises
    ------
    TypeError
        If ``plane_separation`` is omitted, or passed as ``None``.
    ValueError
        If a plane is empty, non-finite or zero; if the phase difference reaches
        ``pi`` (an exact half wavelength, where the progression aliases); or if the
        phase does not advance towards the far plane.
    """
    d = _separation(plane_separation)
    near = _as_plane("v_near", v_near)
    far = _as_plane("v_far", v_far)
    if near.shape != far.shape:
        raise ValueError("v_near and v_far must have the same shape, got %r and %r"
                         % (near.shape, far.shape))
    if np.any(np.abs(near) == 0.0):
        raise ValueError("a plane voltage is zero: no phase ratio, hence no beta")
    phi = np.angle(far / near)                       # measured modulo 2*pi
    aliased = np.abs(phi) >= np.pi - 1e-12
    if np.any(aliased):
        worst = float(np.ravel(phi[aliased])[0]) if np.ndim(phi) else float(phi)
        raise ValueError(
            "the planes are %.6g rad apart in phase (near a multiple of pi): the progression "
            "aliases there, so beta cannot be read -- move the planes (emfit/ports.py:886-889)"
            % (worst,))
    beta = -phi / d
    if np.any(np.asarray(beta) <= 0.0):
        raise ValueError(
            "the phase does not advance towards the far plane (beta <= 0): this route measures "
            "the forward wave only, as emfit.ports.fit_beta does")
    return _shrink(beta)


# ---------------------------------------------------------------------------
# the bars
# ---------------------------------------------------------------------------
def _plane_noise_bar() -> float:
    """``k * sqrt(2) * sigma / d`` [1/m and rad/m].

    The per-plane complex noise ``sigma`` is an amplitude error of ``sigma``
    relative and a phase error of ``sigma`` rad.  A ratio of two planes carries
    ``sqrt(2)`` of one plane's error, a difference divided by ``d`` carries ``1/d``,
    and both routes have exactly that form:

    * alpha: ``-ln(|v_far|/|v_near|)/d`` -- the relative amplitude error is
      dimensionless, so the bar is ``k sqrt(2) sigma / d`` [1/m];
    * beta: ``-angle(v_far/v_near)/d`` -- the phase error is in radians, so the bar
      is ``k sqrt(2) sigma / d`` [rad/m].

    Both are built from the three frozen declarations and from nothing else.
    """
    return BAR_COVERAGE * math.sqrt(2.0) * SIGMA_COMPLEX_REL / PLANE_SEPARATION_M


def alpha_route_bar() -> float:
    """The declared bar on :func:`alpha_from_amplitude_ratio` [1/m].

    Takes no arguments: the bar is a property of the declared acquisition, not of
    the data, and cannot be widened by a caller.
    """
    return _plane_noise_bar()


def beta_route_bar() -> float:
    """The declared bar on :func:`beta_from_phase_progression` [rad/m].

    Takes no arguments, for the same reason as :func:`alpha_route_bar`.
    """
    return _plane_noise_bar()


def combined_bar(first, second) -> float:
    """``sqrt(first^2 + second^2)`` -- the combined bar of v6:777-778.

    Two independent bars add in quadrature; there is no other term, and no factor
    a caller can supply.
    """
    return math.hypot(float(first), float(second))


# ---------------------------------------------------------------------------
# the verdict
# ---------------------------------------------------------------------------
def _number(name: str, value) -> float:
    if value is None:
        raise TypeError("%s is required; None is not a measurement (%s)" % (name, C6_CITATION))
    return float(value)


def verdict(*, alpha_fit, beta_fit, alpha_route, beta_route,
            alpha_fit_bar, beta_fit_bar, chi2, dof) -> dict:
    """Compare a fitted propagation constant with the two independent routes.

    Parameters
    ----------
    alpha_fit, beta_fit : float
        The fitted ``alpha_hat`` and ``beta_hat`` from the reflection record being
        referred -- the numbers C6 asks to have qualified, not inputs to a route.
    alpha_route, beta_route : float
        :func:`alpha_from_amplitude_ratio` and :func:`beta_from_phase_progression`
        evaluated on the two planes.
    alpha_fit_bar, beta_fit_bar : float
        The fit's own one-sigma uncertainties.  Keyword-only, no default, and
        ``None`` raises: the bars cannot arrive by omission.  These and :func:`chi2`
        are the only numbers a caller supplies; the route bars are computed here
        from the frozen declarations.
    chi2, dof : float, int
        The fit's chi-squared and its residual degrees of freedom.  Required,
        because v6:777-778 mandates "dof and chi-squared printed with every fit".

    Pass condition, and the repair
    ------------------------------
    For each of alpha and beta, ``|fit - route| <= sqrt(bar_fit^2 + bar_route^2)``
    is agreement.  Agreement on both is ``PASS-AGREEMENT`` and is the only eligible
    state.  A disagreement on either is ``FAIL-DISAGREEMENT`` -- the repair at
    ``docs/design/c_gate_amendments.md:267-272``, where the frozen text's second
    branch ("or disagreement reported as a failure of the referral") is a pass and
    is here a fail, with the reporting duty carried by ``reason``.

    Returns a dict with ``state``, ``eligible``, ``reason``, an ``agreement``
    sentence, a row per quantity (``fit``, ``fit_bar``, ``route``, ``route_bar``,
    ``delta``, ``combined_bar``, ``ratio``, ``agrees``, ``unit``), and ``chi2``,
    ``dof``, ``chi2_per_dof``, ``separation_m``, ``bar_coverage``,
    ``sigma_complex_rel``.
    """
    for name, value in (("alpha_fit_bar", alpha_fit_bar), ("beta_fit_bar", beta_fit_bar)):
        if value is None:
            raise TypeError(
                "verdict: %s is required and has no default -- C6's bars must be stated, and the "
                "fit's own sigma is the only bar a caller supplies (%s; %s)"
                % (name, C6_CITATION, C6_REPAIR_CITATION))
    if chi2 is None or dof is None:
        raise TypeError(
            "verdict: chi2 and dof are required and have no default -- C6 requires 'dof and "
            "chi-squared printed with every fit' (prereg_pulse_reflection_v6.md:777-778)")
    dof = int(dof)
    if dof <= 0:
        raise ValueError("verdict: dof must be positive, got %r -- a fit with no residual "
                         "degrees of freedom has no chi-squared to report" % (dof,))

    rows = {}
    for name, fit_value, fit_bar, route_value, route_bar, unit in (
            ("alpha", alpha_fit, alpha_fit_bar, alpha_route, alpha_route_bar(), "m^-1"),
            ("beta", beta_fit, beta_fit_bar, beta_route, beta_route_bar(), "rad/m")):
        fitted = _number(name + "_fit", fit_value)
        fitted_bar = _number(name + "_fit_bar", fit_bar)
        measured = _number(name + "_route", route_value)
        measured_bar = _number(name + "_route_bar", route_bar)
        combined = combined_bar(fitted_bar, measured_bar)
        delta = fitted - measured
        comparable = (math.isfinite(fitted) and math.isfinite(measured)
                      and math.isfinite(fitted_bar) and math.isfinite(measured_bar)
                      and fitted_bar > 0.0 and measured_bar > 0.0)
        rows[name] = {
            "fit": fitted,
            "fit_bar": fitted_bar,
            "route": measured,
            "route_bar": measured_bar,
            "delta": delta,
            "combined_bar": combined,
            "ratio": (abs(delta) / combined) if comparable else float("nan"),
            "agrees": bool(abs(delta) <= combined) if comparable else None,
            "unit": unit,
        }

    missing = [n for n, r in rows.items()
               if not (math.isfinite(r["fit"]) and math.isfinite(r["route"])
                       and math.isfinite(r["fit_bar"]) and math.isfinite(r["route_bar"]))]
    degenerate = [n for n, r in rows.items()
                  if n not in missing and (r["fit_bar"] <= 0.0 or r["route_bar"] <= 0.0)]
    disagree = [n for n, r in rows.items() if r["agrees"] is False]

    if missing:
        state = "FAIL-NO-MEASUREMENT"
        reason = ("no measurement to compare: %s not finite -- a gate cannot be discharged by a "
                  "number that does not exist, and this one fails closed "
                  "(docs/kb/CORE/00_invariants.md 8)" % (", ".join(missing),))
    elif degenerate:
        state = "INDETERMINATE"
        reason = ("a bar on %s is zero: zero width is a claim of infinite precision that no "
                  "measurement supports, so agreement cannot be read from it "
                  "(docs/kb/CORE/00_invariants.md 9)" % (", ".join(degenerate),))
    elif disagree:
        state = "FAIL-DISAGREEMENT"
        reason = "; ".join(
            "%s: |%.6g - %.6g| = %.6g %s exceeds the combined bar %.6g %s (%.3g bars)"
            % (n, rows[n]["fit"], rows[n]["route"], abs(rows[n]["delta"]), rows[n]["unit"],
               rows[n]["combined_bar"], rows[n]["unit"], rows[n]["ratio"])
            for n in disagree)
        reason += (" -- the referral is unqualified: report the disagreement as a failure of the "
                   "referral, which is a fail of C6 and not a discharge of it (%s)"
                   % (C6_REPAIR_CITATION,))
    else:
        state = "PASS-AGREEMENT"
        reason = "; ".join(
            "%s: |%.6g - %.6g| = %.6g %s <= combined bar %.6g %s (%.3g bars)"
            % (n, r["fit"], r["route"], abs(r["delta"]), r["unit"], r["combined_bar"],
               r["unit"], r["ratio"])
            for n, r in rows.items())

    statements = []
    for name, r in rows.items():
        verdict_word = {True: "agree", False: "do NOT agree", None: "not comparable"}[r["agrees"]]
        statements.append("%s: fitted %.6g, route %.6g, delta %.6g, combined bar %.6g -> %s"
                          % (name, r["fit"], r["route"], r["delta"], r["combined_bar"],
                             verdict_word))
    if state == "PASS-AGREEMENT":
        agreement = ("alpha and beta both agree with routes independent of the referral, inside "
                     "the combined bars: " + "; ".join(statements))
    elif state == "FAIL-DISAGREEMENT":
        agreement = ("the fitted propagation constant is NOT qualified by an independent route: "
                     + "; ".join(statements))
    else:
        agreement = "no agreement statement can be made: " + "; ".join(statements)

    return {
        "state": state,
        "eligible": state == "PASS-AGREEMENT",
        "reason": reason,
        "agreement": agreement,
        "alpha": rows["alpha"],
        "beta": rows["beta"],
        "chi2": float(chi2),
        "dof": dof,
        "chi2_per_dof": float(chi2) / dof,
        "separation_m": PLANE_SEPARATION_M,
        "bar_coverage": BAR_COVERAGE,
        "sigma_complex_rel": SIGMA_COMPLEX_REL,
    }


def format_report(results, header=None):
    """Render :func:`verdict` dicts as the printed table C6:775-778 asks for.

    On the page for every result: the fitted value and its bar, the independent
    route and its bar, the delta, the combined bar, the comparison as a number,
    the chi-squared with its dof (v6:777-778), the state, and the agreement
    sentence -- so that a reader can see whether the bar is doing any work.
    """
    lines = []
    if header:
        lines.append(header)
    for r in results:
        for name in ("alpha", "beta"):
            q = r[name]
            lines.append("  %-5s fitted %-13.6f +/- %-9.3g  route %-13.6f +/- %-9.3g  "
                         "delta %-11.3g combined %-9.3g %-12s %s"
                         % (name, q["fit"], q["fit_bar"], q["route"], q["route_bar"],
                            q["delta"], q["combined_bar"], "(%.3g bars)" % q["ratio"],
                            "%s [%s]" % (q["unit"],
                                         {True: "agree", False: "DISAGREE",
                                          None: "n/a"}[q["agrees"]])))
        lines.append("        chi2 %.6g on dof %d (chi2/dof %.6g); separation %.3g m; "
                     "bar coverage k = %.3g; sigma %.3g relative per plane"
                     % (r["chi2"], r["dof"], r["chi2_per_dof"], r["separation_m"],
                        r["bar_coverage"], r["sigma_complex_rel"]))
        lines.append("  state %s%s" % (r["state"], "" if r["eligible"] else " (not eligible)"))
        lines.append("      %s" % (r["reason"],))
        lines.append("      %s" % (r["agreement"],))
    return "\n".join(lines)
