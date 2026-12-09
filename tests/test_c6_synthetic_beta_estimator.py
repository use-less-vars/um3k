#!/usr/bin/env python3
"""Q2 instrument: the two beta estimators against synthetic fields with KNOWN beta.

TE question Q2 asks whether the ~0.15 % ``beta`` disagreement between the two
estimators the extraction pipeline uses is an estimator defect or real physics.
This module is the INSTRUMENT, not the verdict: it injects ``beta`` and
``alpha``, runs BOTH estimators on the same field, and records what each one
returns.  The measured bias lives in the CSV and in the printed table; only the
invariants stated below are asserted.

THE TWO ESTIMATORS (identification verified in ``test_fit_beta_has_no_decay``
and by reading the source, not assumed):

  ``study_beta``  ``emfit.ports.fit_beta(x, v, n_wave=2)``
      The WHOLE-RECORD estimator.  Called at ``emfit/studies.py:4339``
      (``fit_two = fit_beta(station_x, v_stations, n_wave=2)``,
      ``beta = float(fit_two.beta)``) over all 406 stations.  LOSSLESS model:

          v(z) = A exp(-j beta z) + B exp(+j beta z)

      -- forward + backward wave, NO decay parameter.  ``emfit/ports.py``
      ``_fit_at(z, v, beta, n_wave)`` is always called with its default
      ``alpha=0.0``, and ``BetaFit`` carries ``beta, forward, backward, gamma,
      residual, n_stations, n_wave, span`` -- no ``alpha``, no gamma-decay.
      Its ``alpha_est`` column is therefore ``nan`` by construction.

  ``beta_far``    ``far_window.fit_far(x, v)``
      Forward-only phase slope over the last 150 stations:
      ``v(x) = A exp(-alpha x) exp(-i beta x)``, ``beta = -d(phi)/dx`` and
      ``alpha = -d(log|v|)/dx`` by two independent straight-line fits.

MODEL GENERATOR (numpy only, identical conventions to
``tools/host/c9/estimator_benchmark.py:build_field``):

    x_i = (18 + i) * 2.6666666666666667e-04 m,   i = 0..405   (span 0.108 m)
    g   = alpha + 1j * beta
    B   = A * Gamma * exp(1j * theta),  Gamma = gam_abs * exp(1j theta_deg)
    v   = A exp(-g x) + B exp(+g x)
    noise: v += noise_rel * |v| * (randn + 1j randn) / sqrt(2), seeded

ARMS (every arm runs BOTH estimators and records BOTH results):

    1   pure forward: Gamma = 0, alpha = 0, noise = 0
    2   pure forward with decay: Gamma = 0, alpha in {0.074, 0.746}, noise = 0
    3   backward wave: alpha = 0, |Gamma| in {0.01, 0.05, 0.10}, theta in
        {0, 90, 180, 270}, noise = 0
    4   noise at record level: alpha in {0, 0.746}, Gamma in {0, 2.3e-4},
        noise_rel in {1e-5, 1e-4, 1e-3}, 8 seeds each
    5   window sensitivity, pure forward: study_beta at n_win
        100/150/200/250/300/406 on both x[:n] (head) and x[-n:] (tail), and
        beta_far at 100/150/200/250/300 on both the tail (its own definition)
        and the head (a symmetry check: nothing in far_window restricts the
        window to the tail, so head and tail must return the same beta)
    6   noise calibration on the REAL capture
        ``tools/host/c9/out/pulse_pml_capture.npz``: the per-station relative
        residual |v - model|/|v| of the smooth two-wave model (rms and 95th
        percentile).  This is the number that makes arm 4 honest.

COLUMNS written to ``tools/host/c9/out/c6_estimator_arms.csv`` (one row per
arm x estimator x field)::

    arm, estimator, beta_true, alpha_true, gam_abs, theta_deg, noise_rel, seed,
    n_win, win_slice, beta_est, beta_ppm_err, alpha_est, residual_rms,
    resid_p95, se_beta, cond

    beta_ppm_err  = 1e6 * (beta_est / beta_true - 1)
    residual_rms  = sqrt(mean((|v - model| / |v|)^2)) over the stations the
                    estimator saw, with the estimator's OWN model rebuilt from
                    its fitted parameters -- so the number means the same thing
                    for both estimators (``far_window`` reports its misfit as
                    rms(log|v|) and is not directly comparable).
    resid_p95     = 95th percentile of the same per-station relative residual.
    se_beta       = the estimator's own standard error.  ``fit_far`` reports
                    one; ``fit_beta``'s ``BetaFit`` has NO standard error field,
                    so ``study_beta`` rows carry ``nan`` here rather than a
                    number invented in this file.
    cond          = conditioning number of the design matrix the estimator
                    effectively solves.  study_beta: ``cond([exp(-j b z),
                    exp(+j b z)])`` at the fitted beta (2 columns, 406 rows).
                    beta_far: ``cond([1, x - mean(x)])`` of its phase-slope
                    regression (2 columns, the window).  The two are both
                    "design condition numbers" but they are NOT the same matrix,
                    so compare them within an estimator, not across.
    seed          = -1 on the noise-free arms: no random draw was taken, so the
                    seed is inert there and is written as -1 rather than a
                    number that looks like it did something.

ASSERTION TIERS

  TIER 1 -- real invariants, never weakened to make the file pass:

    * pure forward, Gamma = 0, alpha = 0, noise = 0: |beta_ppm_err| < 1.0 for
      BOTH estimators at BOTH betas.
    * determinism: the same seed twice gives bit-identical beta, for both.
    * pure-forward ``study_beta`` is independent of ``n_win`` to < 1 ppm (it is
      a two-wave fit on a one-wave field; if it is NOT, that alone is the Q2
      answer).  A Tier 1 failure is left failing, or marked xfail/skip WITH THE
      MEASURED NUMBER IN THE REASON STRING -- it is never relaxed.

  TIER 2 -- recorded, generous bounds: arms 2-4 assert only
  |beta_ppm_err| < 1e5, which catches a catastrophic break without encoding a
  bias value that is not known yet.

Runnable standalone (writes the CSV and prints a compact table); the writing
path imports nothing but numpy and the standard library::

    python3 tests/test_c6_synthetic_beta_estimator.py
    python3 -m pytest tests/test_c6_synthetic_beta_estimator.py -q
"""

from __future__ import annotations

import csv
import dataclasses
import inspect
import os
import sys

import numpy as np

import pytest

# ---------------------------------------------------------------------------
# imports: REPO (three levels up from tools/host/c9) and tools/host/c9 itself
# ---------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, os.pardir))
C9_DIR = os.path.join(REPO, "tools", "host", "c9")
for _path in (REPO, C9_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from emfit import ports as PORTS             # noqa: E402  (path set up above)
import far_window as FW                      # noqa: E402

# ---------------------------------------------------------------------------
# station axis and injected truth
# ---------------------------------------------------------------------------
CELL_M = 2.6666666666666667e-04              # m
X_FIRST_CELL = 18.0                          # run_pulse.py RESOLVED_BOX_FROZEN
N_STATIONS = 406
FAR_N = 150                                  # far_window.FAR_N

X = (X_FIRST_CELL + np.arange(N_STATIONS, dtype=float)) * CELL_M

AMPLITUDE = 1.0                              # A
BETA_TRUE = (129.15, 122.45)                 # rad/m, both occur in the real data
ALPHA_DECAY = (0.074, 0.746)                 # 1/m, both MEASURED in the captures
GAM_ABS = (0.01, 0.05, 0.10)
THETA_DEG = (0.0, 90.0, 180.0, 270.0)
NOISE_REL = (1e-5, 1e-4, 1e-3)
NOISE_GAM_ABS = (0.0, 2.3e-4)
NOISE_SEEDS = (0, 1, 2, 3, 4, 5, 6, 7)
N_WIN_STUDY = (100, 150, 200, 250, 300, 406)
N_WIN_FAR = (100, 150, 200, 250, 300)
NO_SEED = -1                                 # no random draw was taken

REAL_CAPTURE = os.path.join(C9_DIR, "out", "pulse_pml_capture.npz")
CSV_PATH = os.path.join(C9_DIR, "out", "c6_estimator_arms.csv")

TIER1_PPM = 1.0                              # Tier 1 bound on |beta_ppm_err|
TIER1_WINDOW_PPM = 1.0                       # Tier 1 bound on the n_win spread
TIER2_PPM = 1.0e5                            # Tier 2 break detection only

COLUMNS = ("arm", "estimator", "beta_true", "alpha_true", "gam_abs", "theta_deg",
           "noise_rel", "seed", "n_win", "win_slice", "beta_est", "beta_ppm_err",
           "alpha_est", "residual_rms", "resid_p95", "se_beta", "cond")

NAN = float("nan")


# ---------------------------------------------------------------------------
# the field generator
# ---------------------------------------------------------------------------
def build_field(beta, alpha=0.0, gam_abs=0.0, theta_deg=0.0, noise_rel=0.0,
                seed=NO_SEED, x=None):
    """``v(x) = A exp(-g x) + B exp(+g x)``, ``g = alpha + 1j beta``.

    ``B = A Gamma exp(1j theta)`` with ``Gamma = gam_abs * exp(1j theta_deg)``,
    so ``gam_abs`` is ``|Gamma|`` and ``theta_deg`` is ``arg(Gamma)`` in degrees.
    ``noise_rel > 0`` adds ``noise_rel * |v| * (randn + 1j randn) / sqrt(2)``
    from ``numpy.random.default_rng(seed)`` -- an explicit, recorded seed.
    """
    if x is None:
        x = X
    g = complex(float(alpha), float(beta))
    theta = np.deg2rad(float(theta_deg))
    gamma = float(gam_abs) * complex(np.cos(theta), np.sin(theta))
    a = complex(AMPLITUDE, 0.0)
    v = a * np.exp(-g * x) + (a * gamma) * np.exp(g * x)
    if float(noise_rel) > 0.0:
        if int(seed) < 0:
            raise ValueError("noise_rel > 0 needs an explicit non-negative seed")
        rng = np.random.default_rng(int(seed))
        z = (rng.standard_normal(x.size)
             + 1j * rng.standard_normal(x.size)) / np.sqrt(2.0)
        v = v + float(noise_rel) * np.abs(v) * z
    return np.asarray(v, dtype=complex)


# ---------------------------------------------------------------------------
# the two estimators, each rebuilt so its OWN model can be differenced against v
# ---------------------------------------------------------------------------
def _relative_residual(v, model):
    """Per-station ``|v - model| / |v|``: (rms, 95th percentile)."""
    amp = np.abs(v)
    tiny = np.finfo(float).tiny
    rel = np.abs(v - model) / np.maximum(amp, tiny)
    return (float(np.sqrt(np.mean(rel ** 2))),
            float(np.percentile(rel, 95.0)))


def estimate_study_beta(x, v):
    """``emfit.ports.fit_beta(x, v, n_wave=2)`` -- the whole-record estimator."""
    x = np.asarray(x, dtype=float)
    v = np.asarray(v, dtype=complex)
    fit = PORTS.fit_beta(x, v, n_wave=2)
    design = np.column_stack((np.exp(-1j * fit.beta * x),
                              np.exp(+1j * fit.beta * x)))
    amps, *_ = np.linalg.lstsq(design, v, rcond=None)
    rms, p95 = _relative_residual(v, design @ amps)
    return dict(estimator="study_beta", beta=float(fit.beta), alpha=NAN,
                se_beta=NAN, residual_rms=rms, resid_p95=p95,
                cond=float(np.linalg.cond(design)),
                gamma_abs=float(abs(fit.gamma)))


def estimate_beta_far(x, v):
    """``far_window.fit_far(x, v)`` -- forward-only phase slope over the window."""
    x = np.asarray(x, dtype=float)
    v = np.asarray(v, dtype=complex)
    fit = FW.fit_far(x, v)
    design = np.column_stack((np.ones_like(x), x - float(np.mean(x))))
    cond = float(np.linalg.cond(design))
    if not fit.get("ok", False):
        return dict(estimator="beta_far", beta=NAN, alpha=NAN, se_beta=NAN,
                    residual_rms=NAN, resid_p95=NAN, cond=cond, gamma_abs=NAN)
    model = (np.exp(fit["logA"]) * np.exp(1j * fit["phi0"])
             * np.exp(-(fit["alpha"] + 1j * fit["beta"]) * x))
    rms, p95 = _relative_residual(v, model)
    return dict(estimator="beta_far", beta=float(fit["beta"]),
                alpha=float(fit["alpha"]), se_beta=float(fit["se_beta"]),
                residual_rms=rms, resid_p95=p95, cond=cond,
                gamma_abs=NAN)


def estimate_both(x, v):
    """Both estimators on the same (x, v); returns (study_row, far_row)."""
    return estimate_study_beta(x, v), estimate_beta_far(x, v)


# ---------------------------------------------------------------------------
# row construction
# ---------------------------------------------------------------------------
def _ppm(beta_est, beta_true):
    """``1e6 * (beta_est / beta_true - 1)``; nan when either side is unusable."""
    if beta_true is None or beta_est is None:
        return NAN
    try:
        bt = float(beta_true)
        be = float(beta_est)
    except (TypeError, ValueError):
        return NAN
    if not (np.isfinite(bt) and np.isfinite(be)) or bt == 0.0:
        return NAN
    return 1.0e6 * (be / bt - 1.0)


def _make_row(arm, result, beta_true, alpha_true, gam_abs, theta_deg,
              noise_rel, seed, n_win, win_slice):
    row = dict(arm=str(arm), estimator=result["estimator"],
               beta_true=float(beta_true), alpha_true=float(alpha_true),
               gam_abs=float(gam_abs), theta_deg=float(theta_deg),
               noise_rel=float(noise_rel), seed=int(seed), n_win=int(n_win),
               win_slice=str(win_slice), beta_est=float(result["beta"]),
               alpha_est=float(result["alpha"]), se_beta=float(result["se_beta"]),
               residual_rms=float(result["residual_rms"]),
               resid_p95=float(result["resid_p95"]),
               cond=float(result["cond"]))
    row["beta_ppm_err"] = _ppm(row["beta_est"], row["beta_true"])
    return row


# ---------------------------------------------------------------------------
# arms 1-4: record-level fields (cached: one fit_beta call per field)
# ---------------------------------------------------------------------------
_RECORD_CACHE = {}


def record_cell(beta, alpha, gam_abs, theta_deg, noise_rel, seed):
    """Both estimators on the full 406-station record: (study_row, far_row)."""
    key = (float(beta), float(alpha), float(gam_abs), float(theta_deg),
           float(noise_rel), int(seed))
    if key not in _RECORD_CACHE:
        v = build_field(beta, alpha, gam_abs, theta_deg, noise_rel, seed)
        _RECORD_CACHE[key] = estimate_both(X, v)
    return _RECORD_CACHE[key]


def _record_rows(arm, beta, alpha, gam_abs, theta_deg, noise_rel, seed):
    study, far = record_cell(beta, alpha, gam_abs, theta_deg, noise_rel, seed)
    return [_make_row(arm, study, beta, alpha, gam_abs, theta_deg, noise_rel,
                      seed, N_STATIONS, "full"),
            _make_row(arm, far, beta, alpha, gam_abs, theta_deg, noise_rel,
                      seed, N_STATIONS, "full")]


def arm1_rows(beta=None):
    """1. pure forward: Gamma = 0, alpha = 0, noise = 0."""
    betas = BETA_TRUE if beta is None else (beta,)
    rows = []
    for b in betas:
        rows.extend(_record_rows("1_pure_forward", b, 0.0, 0.0, 0.0, 0.0, NO_SEED))
    return rows


def arm2_rows(beta=None):
    """2. pure forward with decay: Gamma = 0, alpha in {0.074, 0.746}."""
    betas = BETA_TRUE if beta is None else (beta,)
    rows = []
    for b in betas:
        for a in ALPHA_DECAY:
            rows.extend(_record_rows("2_decay", b, a, 0.0, 0.0, 0.0, NO_SEED))
    return rows


def arm3_rows(beta=None):
    """3. backward wave: alpha = 0, |Gamma| x theta, noise = 0."""
    betas = BETA_TRUE if beta is None else (beta,)
    rows = []
    for b in betas:
        for ga in GAM_ABS:
            for th in THETA_DEG:
                rows.extend(_record_rows("3_backward", b, 0.0, ga, th, 0.0,
                                         NO_SEED))
    return rows


def arm4_rows(beta=None):
    """4. noise at record level: alpha x Gamma x noise_rel x 8 seeds."""
    betas = BETA_TRUE if beta is None else (beta,)
    rows = []
    for b in betas:
        for a in (0.0, ALPHA_DECAY[-1]):
            for ga in NOISE_GAM_ABS:
                for nr in NOISE_REL:
                    for sd in NOISE_SEEDS:
                        rows.extend(_record_rows("4_noise", b, a, ga, 0.0, nr, sd))
    return rows


# ---------------------------------------------------------------------------
# arm 5: window sensitivity, pure forward
# ---------------------------------------------------------------------------
_WINDOW_CACHE = {}


def window_cell(beta, n_win, which):
    """Both estimators on a pure-forward record slice.

    ``which`` is ``"head"`` (``x[:n]``) or ``"tail"`` (``x[-n:]``); which one was
    used is recorded in the row's ``win_slice`` column.
    """
    key = (float(beta), int(n_win), str(which))
    if key not in _WINDOW_CACHE:
        v = build_field(beta)                       # Gamma = 0, alpha = 0, no noise
        sl = slice(0, int(n_win)) if which == "head" else \
            slice(N_STATIONS - int(n_win), N_STATIONS)
        _WINDOW_CACHE[key] = estimate_both(X[sl], v[sl])
    return _WINDOW_CACHE[key]


def arm5_rows(beta=None):
    """5. window sensitivity: study_beta head+tail, beta_far head+tail."""
    betas = BETA_TRUE if beta is None else (beta,)
    rows = []
    for b in betas:
        for n in N_WIN_STUDY:
            for which in ("head", "tail"):
                study, _far = window_cell(b, n, which)
                rows.append(_make_row("5_window", study, b, 0.0, 0.0, 0.0, 0.0,
                                      NO_SEED, n, which))
        for which in ("tail", "head"):
            for n in N_WIN_FAR:
                _study, far = window_cell(b, n, which)
                rows.append(_make_row("5_window", far, b, 0.0, 0.0, 0.0, 0.0,
                                      NO_SEED, n, which))
    return rows


# ---------------------------------------------------------------------------
# arm 6: noise calibration on the real capture
# ---------------------------------------------------------------------------
_REAL_CACHE = {}


def real_capture_rows():
    """6. per-station relative residual of the smooth two-wave model, real data.

    The station phasors and the station axis come from
    ``tools/host/c9/refit_windows.py``'s own ``load_capture`` (which in turn
    takes the geometry from ``far_window.derive_station_cells``) -- reused, not
    re-derived.  Returns ``(rows, reason)``; ``reason`` is None on success and
    the rows carry ``nan`` residuals when the capture cannot be loaded.
    """
    if "rows" in _REAL_CACHE:
        return _REAL_CACHE["rows"], _REAL_CACHE["why"]
    rows = []
    why = None
    rec = None
    try:
        import refit_windows as RW                 # noqa: PLC0415 - lazy by design
        rec, why = RW.load_capture(REAL_CAPTURE, verbose=False)
    except Exception as exc:                       # noqa: BLE001 - reported, not hidden
        why = "%s: %s" % (type(exc).__name__, exc)
    if rec is None:
        why = why or "capture not usable"
        for name in ("study_beta", "beta_far"):
            rows.append(dict(arm="6_noise_calibration", estimator=name,
                             beta_true=NAN, alpha_true=NAN, gam_abs=NAN,
                             theta_deg=NAN, noise_rel=NAN, seed=NO_SEED,
                             n_win=N_STATIONS, win_slice="full", beta_est=NAN,
                             beta_ppm_err=NAN, alpha_est=NAN, residual_rms=NAN,
                             resid_p95=NAN, se_beta=NAN, cond=NAN))
        _REAL_CACHE.update(rows=rows, why=why)
        return rows, why

    x = np.asarray(rec["x"], dtype=float)
    v = np.asarray(rec["V"], dtype=complex)
    study, far = estimate_both(x, v)               # study_beta on all 406 stations
    rows.append(_make_row("6_noise_calibration", study, NAN, NAN, NAN, NAN, NAN,
                          NO_SEED, int(x.size), "full"))
    # beta_far sees the last FAR_N stations, exactly as the pipeline calls it.
    _s, far_win = estimate_both(x[-FAR_N:], v[-FAR_N:])
    rows.append(_make_row("6_noise_calibration", far_win, NAN, NAN, NAN, NAN, NAN,
                          NO_SEED, FAR_N, "tail"))
    _REAL_CACHE.update(rows=rows, why=None)
    return rows, None


def real_reduced_residual():
    """The arm-6 number that makes arm 4 honest (rms per-station relative residual)."""
    rows, _why = real_capture_rows()
    for row in rows:
        if row["estimator"] == "study_beta":
            return float(row["residual_rms"])
    return NAN


# ---------------------------------------------------------------------------
# TIER 1 -- structural verification: fit_beta(n_wave=2) has NO decay parameter
# ---------------------------------------------------------------------------
def test_fit_beta_has_no_decay():
    """``fit_beta`` takes only (z, v, n_wave) and ``BetaFit`` has no alpha.

    If this ever fails the two estimators are not the pair Q2 assumes: a decay
    parameter in the whole-record fit would change the interpretation of the
    whole module, so this fails loudly rather than being adjusted.
    """
    params = list(inspect.signature(PORTS.fit_beta).parameters)
    assert params == ["z", "v", "n_wave"], (
        "fit_beta signature changed to %r: a decay parameter would make the "
        "whole-record estimator lossy, which changes what Q2 is asking" % (params,))

    fields = [f.name for f in dataclasses.fields(PORTS.BetaFit)]
    decay_like = [f for f in fields if "alpha" in f.lower() or "decay" in f.lower()]
    assert not decay_like, (
        "BetaFit grew a decay field %r: fit_beta(n_wave=2) is then NOT the "
        "lossless forward+backward model Q2 assumes" % (decay_like,))

    # Operational check of the same fact: on a field that really decays
    # (alpha = 0.746 1/m) a lossless two-wave model cannot absorb the decay, so
    # its misfit must be visibly non-zero even with zero noise.
    v = build_field(BETA_TRUE[0], alpha=ALPHA_DECAY[-1])
    study = estimate_study_beta(X, v)
    assert study["residual_rms"] > 1.0e-3, (
        "the two-wave fit reproduced a decaying field to %.3e, i.e. it does "
        "absorb the decay somewhere -- re-check the identification"
        % study["residual_rms"])


# ---------------------------------------------------------------------------
# TIER 1 -- real invariants
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("beta", BETA_TRUE)
def test_tier1_pure_forward_is_exact(beta):
    """Pure forward, no decay, no noise: both estimators recover beta exactly."""
    study, far = record_cell(beta, 0.0, 0.0, 0.0, 0.0, NO_SEED)
    for result in (study, far):
        ppm = _ppm(result["beta"], beta)
        assert np.isfinite(ppm), (result["estimator"], beta, result["beta"])
        assert abs(ppm) < TIER1_PPM, (
            "%s on a pure forward field at beta = %r returned %.15g "
            "(%.6e ppm)" % (result["estimator"], beta, result["beta"], ppm))


def test_tier1_determinism_same_seed_bit_identical():
    """The same seed twice gives a bit-identical beta from both estimators."""
    kw = dict(alpha=ALPHA_DECAY[-1], gam_abs=NOISE_GAM_ABS[-1], theta_deg=90.0,
              noise_rel=NOISE_REL[-1], seed=5)
    v_a = build_field(BETA_TRUE[0], **kw)
    v_b = build_field(BETA_TRUE[0], **kw)
    assert np.array_equal(v_a, v_b), "the generator is not reproducible"

    # Bypass the cache on purpose: the point is to run the estimators twice.
    s_a = estimate_study_beta(X, v_a)
    s_b = estimate_study_beta(X, v_b)
    assert s_a["beta"] == s_b["beta"], (s_a["beta"], s_b["beta"])

    f_a = estimate_beta_far(X[-FAR_N:], v_a[-FAR_N:])
    f_b = estimate_beta_far(X[-FAR_N:], v_b[-FAR_N:])
    assert f_a["beta"] == f_b["beta"], (f_a["beta"], f_b["beta"])


@pytest.mark.parametrize("beta", BETA_TRUE)
def test_tier1_pure_forward_study_beta_is_window_invariant(beta):
    """A two-wave fit on a one-wave field must not care where the window opens.

    If this is NOT true the window dependence is itself the Q2 answer, and the
    measured spread goes into the failure message rather than being relaxed.
    """
    rows = [r for r in arm5_rows(beta) if r["estimator"] == "study_beta"]
    assert rows, "arm 5 produced no study_beta rows"
    ppm = [r["beta_ppm_err"] for r in rows]
    assert all(np.isfinite(ppm)), (beta, ppm)
    spread = max(ppm) - min(ppm)
    assert spread < TIER1_WINDOW_PPM, (
        "pure-forward study_beta moves by %.6f ppm across n_win %r: spread "
        "%.6f ppm over windows %r (head/tail); its beta_ppm_err per window is "
        "%s" % (spread, N_WIN_STUDY, spread,
                [(r["n_win"], r["win_slice"]) for r in rows],
                ["%+.6f" % p for p in ppm]))


# ---------------------------------------------------------------------------
# TIER 1 -- promoted measurements: bounds tight enough to be claims
# ---------------------------------------------------------------------------
REFLECT_IMMUNITY_PPM = 0.05                  # MEASURED max 0.0077 ppm -> 6x slack
DECAY_EXACT_PPM = 1.0e-6                     # MEASURED max 2.2e-10 ppm -> ~4500x
DECAY_BIAS_RATIO = 3.0                       # MEASURED ratio 7.4 (3.752 / 0.505)


@pytest.mark.parametrize("beta", BETA_TRUE)
def test_tier1_study_beta_is_reflection_immune(beta):
    """study_beta absorbs a backward wave into B, so |Gamma| = 0.10 costs it ~0.

    Locks in the MEASURED 0.0077 ppm worst case over theta in {0, 90, 180, 270}
    (arm 3 at alpha = 0, noise = 0, |Gamma| = 0.10).  The 0.05 ppm bound is 6x
    that measurement: a real check on the lossless two-wave model, not a
    tautology, and it is what makes study_beta's reflection immunity a claim
    rather than a Tier 2 recording.
    """
    worst = 0.0
    worst_at = None
    for theta in THETA_DEG:
        study, _far = record_cell(beta, 0.0, GAM_ABS[-1], theta, 0.0, NO_SEED)
        ppm = _ppm(study["beta"], beta)
        assert np.isfinite(ppm), (beta, theta, study["beta"])
        if abs(ppm) > worst:
            worst, worst_at = abs(ppm), theta
    assert worst < REFLECT_IMMUNITY_PPM, (
        "study_beta moved by %.6e ppm on a pure two-wave field at |Gamma| = %r, "
        "beta = %r, theta = %r: measured 0.0077 ppm, bound %.4g ppm -- its "
        "reflection immunity (absorbs Gamma into B) no longer holds"
        % (worst, GAM_ABS[-1], beta, worst_at, REFLECT_IMMUNITY_PPM))


@pytest.mark.parametrize("beta,alpha", [(b, a) for b in BETA_TRUE
                                        for a in ALPHA_DECAY])
def test_tier1_beta_far_is_exact_under_decay(beta, alpha):
    """beta_far reads phase only, so a decaying forward wave costs it nothing.

    Locks in the MEASURED <= 2.2e-10 ppm at alpha in {0.074, 0.746} with
    Gamma = 0 and noise = 0 (the alpha values are the two MEASURED in the
    captures).  The 1e-06 ppm bound is ~4500x the measurement.  This is the
    property that embeds beta_far's decay exactness in the suite instead of
    leaving it as a Tier 2 recording.
    """
    v = build_field(beta, alpha=alpha)
    far = estimate_beta_far(X[-FAR_N:], v[-FAR_N:])
    ppm = _ppm(far["beta"], beta)
    assert np.isfinite(ppm), (beta, alpha, far["beta"])
    assert abs(ppm) < DECAY_EXACT_PPM, (
        "beta_far is not exact under decay: beta = %r, alpha = %r returned "
        "%.15g (%.6e ppm), bound %.0e ppm; measured <= 2.2e-10 ppm"
        % (beta, alpha, far["beta"], ppm, DECAY_EXACT_PPM))


def test_tier1_study_beta_decay_bias_is_beta_dependent():
    """study_beta's decay bias grows 7.4x with beta -- the dispersion blocker.

    At alpha = 0.746 (measured) with noise = 0, |beta_ppm_err| is MEASURED at
    0.505 ppm for beta_true = 129.15 and 3.752 ppm for beta_true = 122.45: a
    ratio of 7.4 for a 5.5 % change of beta.  A bias that grows with beta has
    exactly the shape a dispersion measurement looks for, so THIS ASSERTION IS
    WHAT BLOCKS study_beta FROM ANY Q4 DISPERSION RUN -- it keeps the 3.752 vs
    0.505 ppm pair in the suite as a claim (3x bound, against a measured 7.4x)
    so that the block cannot be quietly outlived by a future change.
    """
    alpha = ALPHA_DECAY[-1]
    ppm = {}
    for beta in BETA_TRUE:
        study, _far = record_cell(beta, alpha, 0.0, 0.0, 0.0, NO_SEED)
        ppm[beta] = abs(_ppm(study["beta"], beta))
    biased, reference = BETA_TRUE[1], BETA_TRUE[0]      # 122.45, 129.15
    ratio = ppm[biased] / max(ppm[reference], np.finfo(float).tiny)
    assert ratio > DECAY_BIAS_RATIO, (
        "study_beta's decay bias at alpha = %r is only %.6f ppm at beta = %r "
        "vs %.6f ppm at beta = %r (ratio %.4f, expected > %.1f from the "
        "measured 3.752 vs 0.505 ppm).  If this collapses toward 1 the bias is "
        "NOT beta-dependent -- the block on using study_beta for the Q4 "
        "dispersion measurement must then be re-derived, never silently dropped"
        % (alpha, ppm[biased], biased, ppm[reference], reference, ratio,
           DECAY_BIAS_RATIO))


# ---------------------------------------------------------------------------
# TIER 2 -- recorded, generous bounds (a catastrophic break, not a bias)
# ---------------------------------------------------------------------------
def _assert_tier2(rows, label):
    assert rows, "%s produced no rows" % label
    for row in rows:
        ppm = row["beta_ppm_err"]
        assert np.isfinite(ppm), (label, row["estimator"], row["beta_est"])
        assert abs(ppm) < TIER2_PPM, (
            "%s %s beta_ppm_err = %.6f exceeds the %.0e break bound"
            % (label, row["estimator"], ppm, TIER2_PPM))


@pytest.mark.parametrize("beta,alpha", [(b, a) for b in BETA_TRUE
                                        for a in ALPHA_DECAY])
def test_arm2_decay_recorded(beta, alpha):
    """2. pure forward with decay: recorded, Tier 2 only."""
    _assert_tier2(_record_rows("2_decay", beta, alpha, 0.0, 0.0, 0.0, NO_SEED),
                  "arm2 beta=%r alpha=%r" % (beta, alpha))


@pytest.mark.parametrize("beta,gam_abs,theta",
                         [(b, g, t) for b in BETA_TRUE for g in GAM_ABS
                          for t in THETA_DEG])
def test_arm3_backward_recorded(beta, gam_abs, theta):
    """3. backward wave: recorded, Tier 2 only."""
    _assert_tier2(_record_rows("3_backward", beta, 0.0, gam_abs, theta, 0.0,
                               NO_SEED),
                  "arm3 beta=%r |Gamma|=%r theta=%r" % (beta, gam_abs, theta))


@pytest.mark.parametrize("beta,alpha,gam_abs,noise_rel",
                         [(b, a, g, n) for b in BETA_TRUE
                          for a in (0.0, ALPHA_DECAY[-1])
                          for g in NOISE_GAM_ABS for n in NOISE_REL])
def test_arm4_noise_recorded(beta, alpha, gam_abs, noise_rel):
    """4. noise at record level, 8 seeds: recorded, Tier 2 only."""
    rows = []
    for sd in NOISE_SEEDS:
        rows.extend(_record_rows("4_noise", beta, alpha, gam_abs, 0.0,
                                 noise_rel, sd))
    _assert_tier2(rows, "arm4 beta=%r alpha=%r |Gamma|=%r noise=%r"
                  % (beta, alpha, gam_abs, noise_rel))


# ---------------------------------------------------------------------------
# arm 5 (beta_far side) and arm 6
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("beta", BETA_TRUE)
def test_arm5_beta_far_windows_are_finite(beta):
    """5. beta_far over its window sweep (head and tail) gave a number every time."""
    rows = [r for r in arm5_rows(beta) if r["estimator"] == "beta_far"]
    assert len(rows) == 2 * len(N_WIN_FAR), (beta, len(rows))
    assert {r["win_slice"] for r in rows} == {"head", "tail"}, \
        (beta, sorted({r["win_slice"] for r in rows}))
    for row in rows:
        assert np.isfinite(row["beta_est"]), (beta, row["n_win"])
        assert np.isfinite(row["se_beta"]), (beta, row["n_win"])


def test_arm6_real_capture_reduced_residual():
    """6. The real capture's per-station model residual is measured, not assumed."""
    rows, why = real_capture_rows()
    study = [r for r in rows if r["estimator"] == "study_beta"][0]
    if not np.isfinite(study["residual_rms"]):
        pytest.skip("real capture unavailable (%s): %s -- arm-6 residual is NaN"
                    % (REAL_CAPTURE, why))
    assert np.isfinite(study["residual_rms"])
    assert np.isfinite(study["resid_p95"])
    assert 0.0 <= study["residual_rms"] < 1.0, study["residual_rms"]


# ---------------------------------------------------------------------------
# CSV emission and the printed table -- no pytest machinery below this line
# ---------------------------------------------------------------------------
ARMS = (("1_pure_forward", arm1_rows),
        ("2_decay", arm2_rows),
        ("3_backward", arm3_rows),
        ("4_noise", arm4_rows),
        ("5_window", arm5_rows),
        ("6_noise_calibration", real_capture_rows))


def all_rows():
    """Every row of every arm, in arm order."""
    rows = []
    for name, factory in ARMS:
        produced = factory()
        if isinstance(produced, tuple):
            produced = produced[0]   # arm 6 returns (rows, reason)
        rows.extend(produced)
    return rows


def _fmt(value):
    """CSV field: ``nan`` for unusable floats, ``%.17g`` otherwise."""
    if value is None:
        return ""
    try:
        fv = float(value)
    except (TypeError, ValueError):
        return ""
    if not np.isfinite(fv):
        return "nan"
    return "%.17g" % fv


def write_csv(rows, path=CSV_PATH):
    """One row per arm x estimator x field; returns the path written."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(COLUMNS),
                                extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (row[k] if k in ("arm", "estimator", "win_slice")
                                 else _fmt(row.get(k))) for k in COLUMNS})
    return path


def _median(values):
    vals = [v for v in values if v is not None and np.isfinite(v)]
    return float(np.median(vals)) if vals else NAN


def print_table(rows):
    """Compact per-arm table plus the two arms that need their detail shown."""
    print("")
    print("=" * 118)
    print("C6 SYNTHETIC BETA ESTIMATORS - %d rows (beta in rad/m, ppm = "
          "1e6*(beta_est/beta_true - 1))" % len(rows))
    print("=" * 118)
    print("  %-20s %-11s %5s %12s %12s %12s %9s %11s %11s"
          % ("arm", "estimator", "n", "ppm_min", "ppm_median", "ppm_max",
             "med_cond", "med_resid", "med_resid p95"))
    print("  " + "-" * 114)
    keys = []
    for row in rows:
        key = (row["arm"], row["estimator"])
        if key not in keys:
            keys.append(key)
    for key in keys:
        grp = [r for r in rows if (r["arm"], r["estimator"]) == key]
        ppm = [r["beta_ppm_err"] for r in grp if np.isfinite(r["beta_ppm_err"])]
        print("  %-20s %-11s %5d %12s %12s %12s %9.3f %11.4e %11.4e"
              % (key[0], key[1], len(grp),
                 "%+.4f" % min(ppm) if ppm else "nan",
                 "%+.4f" % _median(ppm) if ppm else "nan",
                 "%+.4f" % max(ppm) if ppm else "nan",
                 _median([r["cond"] for r in grp]),
                 _median([r["residual_rms"] for r in grp]),
                 _median([r["resid_p95"] for r in grp])))

    print("")
    print("ARM 5 DETAIL - pure forward (Gamma=0, alpha=0), study_beta vs window")
    print("  %-8s %-5s %-6s %16s %12s %16s"
          % ("beta", "n_win", "slice", "study_beta", "ppm", "cond"))
    for row in rows:
        if row["arm"] != "5_window" or row["estimator"] != "study_beta":
            continue
        print("  %-8.2f %-5d %-6s %16.9f %+12.6f %16.6f"
              % (row["beta_true"], row["n_win"], row["win_slice"],
                 row["beta_est"], row["beta_ppm_err"], row["cond"]))
    print("  %-8s %-5s %-6s %16s %12s %16s"
          % ("beta", "n_win", "slice", "beta_far", "ppm", "cond"))
    for row in rows:
        if row["arm"] != "5_window" or row["estimator"] != "beta_far":
            continue
        print("  %-8.2f %-5d %-6s %16.9f %+12.6f %16.6f"
              % (row["beta_true"], row["n_win"], row["win_slice"],
                 row["beta_est"], row["beta_ppm_err"], row["cond"]))

    print("")
    print("ARM 6 - REAL CAPTURE %s" % REAL_CAPTURE)
    _r, why = real_capture_rows()
    if why:
        print("  load failed: %s -- residual recorded as NaN" % why)
    for row in rows:
        if row["arm"] != "6_noise_calibration":
            continue
        print("  %-11s n=%-4d beta_est=%-16.9f residual_rms=%.6e  p95=%.6e"
              % (row["estimator"], row["n_win"], row["beta_est"],
                 row["residual_rms"], row["resid_p95"]))


def main(argv=None):
    """Write ``tools/host/c9/out/c6_estimator_arms.csv`` and print the table."""
    rows = all_rows()
    path = write_csv(rows)
    print_table(rows)
    print("")
    print("wrote %d rows -> %s" % (len(rows), path), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
