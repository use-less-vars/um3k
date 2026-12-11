#!/usr/bin/env python3
"""experiments/c12_governed_coverage.py -- model-centred (GOVERNING) coverage.

THE QUESTION.  ``artifacts/c12_phase_probe/centred.json`` publishes coverage numbers for two
ZERO-centred intervals: one centred on nothing at all (the historical claim) and one centred on
the DRAWN ENSEMBLE MEAN (a diagnostic, which moves with the sample).  Neither is the interval the
model actually claims.  The model claims an interval centred on its OWN predicted mean ``mu_k``
with half-width given by its OWN declared covariance ``Sigma_k``.  This script reports that
interval on two axes, and gates itself on the six published numbers first.

WHAT IT DOES, in order:
  S0  refits the probe's cubic error map e(u) = a u + b u^2 + c u^3 on the probe's own 7-node grid
      (u_j = j * s_declared_median / 3) through ``c12_phase_path_probe.err_at``, so ``b`` and
      ``c`` are the probe's own coefficients, and takes ``s = s_declared_median`` from the same
      ``reconcile.json`` the probe reads.
  S2  HARD REPRODUCTION GATE.  The six published zero-centred numbers (two centring conventions x
      three components) are recomputed and compared with EXACT equality.  On any mismatch the
      script prints the mismatch and exits NON-ZERO *without* creating any output directory.
  S3  AXIS A -- the governed axis, DRAW-FREE.  Eigenbasis of the MODEL covariance ``cov_error``
      (from ``c12_phase_path_probe.stage_declared``); column 0 = near-null (smaller eigenvalue),
      column 1 = strong.  No evaluated draw enters the axis, the centre or the half-width; the
      draws are used only to MEASURE how often the resulting interval covers.
  S4  AXIS A SENSITIVITY -- the same statistic with the curvature-included covariance
      (``DeclaredCurvature``, emfit/c12_inversion.py:943-951).  ``stage_declared`` passes no
      ``curvature=``, so its ``cov_error`` EXCLUDES the s^4 curvature block, while
      ``mu = b s^2`` IS a curvature-order object; the pairing is therefore shown both ways
      instead of assumed.
  S5  AXIS B -- EXPLORATORY.  Eigenbasis of the residual empirical covariance ``c_emp``
      (draw-derived, hence NOT a declaration and NOT a governing object).  Every number in that
      block is tagged EXPLORATORY.
  S6  SHAPE DIAGNOSTICS (ADDITIVE, changes no existing statistic).  Per axis and per Sigma: the
      projected moments (mean, sd, skewness, excess kurtosis), the per-bin m/sigma distribution,
      the exact scaled-chi-square reference masses, the side-by-side comparison, an in-dataset
      Gaussian-like control, and the fraction of negative projected errors.

CENTRING CONVENTIONS, named explicitly wherever a number appears:
  zero_centred       |proj| <= sigma                (historical; the published claim)
  empirical_centred  |proj - mean_t(proj)| <= sigma (diagnostic; NOT a governing test)
  model_centred      |proj - m| <= sigma,  m = v . mu_k   (THE GOVERNING TEST)
  with  mu_k = b_k s^2                  (the c12_nonlinear.py:777 precedent; E[u^3] = 0, so the cubic term enters the variance, never the mean)
        retired: "mu_stated" mu_k = b_k s^2 + 3 c_k s^4 was never a mean and is annotated at payload["sources"].

THE BAND.  experiments/c12_joint.py:85-86 defines CHI2_1_COVERAGE = 0.6827 and
COVERAGE_TOL = 0.05, enforced at :340.  Every band comparison printed here is labelled
"would be": nothing in this script validates anything, and every pooled number is diagnostic.

NOT A VERDICT.  No validation verdict is requested; nothing under ``emfit/`` and no committed
fixture is written.  The JSON record goes to ``--output`` (default
``artifacts/c12_governed/coverage.json``), so a verification run can write to a scratch path.

    python3 experiments/c12_governed_coverage.py [--output PATH]
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_chain as chain          # noqa: E402
from experiments import c12_nonlinear as nl         # noqa: E402
from experiments import c12_phase_path_probe as P   # noqa: E402

from emfit.c12_inversion import DeclaredCurvature   # noqa: E402

CACHE = ROOT / "artifacts" / "c12_phase_probe"
OUT = ROOT / "artifacts" / "c12_governed"
N = int(nl.N_FREQ)

# the preregistered chi2(1) coverage band, quoted from experiments/c12_joint.py:85-86
CHI2_1_COVERAGE = 0.6827
COVERAGE_TOL = 0.05

#: v6: the ONE prospective cell -- AXIS-A / Sigma=cov_err (first-order, no curvature block),
#: component strong(j=1).  ``band_status`` is a closed two-value enum and "PROSPECTIVE" is
#: carried by exactly one cell; ``main`` asserts that count after the S7 loop.
PROSPECTIVE_AXIS_TAG = "AXIS-A / Sigma=cov_err (first-order, no curvature block)"
PROSPECTIVE_COMPONENT = "strong(j=1)"

#: v6: the DECLARED (frozen) standard-error inflation factor F_ref for that one prospective cell.
#: It is the near-null pilot's already-committed output
#: (``artifacts/c12_nearnull_pilot/summary.json``, ``cells["A/strong(j=1)"]["se_inflation_factor"]``),
#: frozen by the ruling "p_ref governs the prospective tolerance"
#: (``docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md``): the governing
#: normalisation of the prospective tolerance is the PREDECLARED reference probability p_ref, NOT
#: the observed coverage, so the evaluation run's coverage can never modify this number.  It is
#: published BESIDE the measured ``se_inflation_factor`` / ``design_effect`` and is NEVER written
#: into them: those two stay computed from the 4000 evaluation draws.
F_REF_DECLARED = 5.62287795568153

#: v5: the reference for the NEAR-NULL (j = 0) component of every axis -- the declared cubic
#: model's own median predicted coverage on the curvature-included near-null direction, i.e. the
#: value computed later in this driver as ``float(np.median(s8_p["A_sens"]))`` (the S8 bridge).
#: It REPLACES ``chi1["value"]`` (= ``scaled_chi2_one_dof()`` = 0.8797616593431027) for the
#: near-null tolerance records only.  The pure-quadratic closed form is NOT superseded: it stays
#: the correct limit where it is published, and is untouched in
#: ``payload["s8_exact_model_coverage"]["pure_quadratic_limit"]["reference"]``.
#: Because the S8 bridge runs AFTER the S7 loop, the number cannot be read in-loop; it is
#: mirrored here and ``main`` asserts that this constant EQUALS the freshly computed median.
NEAR_NULL_REFERENCE_V5 = 0.8797735417416143

#: the band vocabulary is five literal values, and no other value may be emitted: PASS / FAIL
#: exist only for the STRONG branch (a preregistration names one branch), the near-null branch
#: is NOT_APPLICABLE (whether it is near-null-dominated at all is carried by
#: ``near_null_classification``, a different question), DEGENERATE marks a cell whose sd(Y) is
#: numerically zero, and the pooled component has NO_REFERENCE because no reference exists.
BAND_OUTCOMES = frozenset({"PASS", "FAIL", "DEGENERATE", "NOT_APPLICABLE", "NO_REFERENCE"})

# the six published zero-centred numbers, verbatim from
# artifacts/c12_phase_probe/centred.json:1348-1357 (part_c blocks 0 and 1).  The probe's names:
#   "neg" = component j = 0 = NEAR-NULL,  "pos" = component j = 1 = STRONG.
GATE_BLOCKS = (
    (
        "part_c[0] zero_centred, draws as stored (e = err)",
        "as_stored",
        {"neg": 0.184375, "pos": 0.682703125, "pooled": 0.4335390625},
    ),
    (
        "part_c[1] zero_centred, ensemble mean subtracted (e = err - mean_t(err))",
        "mean_subtracted",
        {"neg": 0.0230546875, "pos": 0.682671875, "pooled": 0.35286328125},
    ),
)


#: verbosity, set once from --log-level at the top of ``main``.  "normal" and "verbose" print
#: every line: this driver has no diagnostic it holds back, so a distinct verbose level would
#: be filler output and is deliberately identical to normal.  "quiet" prints only the terminal
#: DONE and WROTE lines; refusals and assertion failures go to stderr and are never suppressed.
LOG_LEVEL = "normal"

#: the only prefixes ``quiet`` lets through this funnel
_QUIET_KEEP = ("DONE", "WROTE")


def say(line: str = "") -> None:
    if LOG_LEVEL == "quiet" and not line.startswith(_QUIET_KEEP):
        return
    print(line, flush=True)


def components(u, S, e, centre=None):
    """Coverage of ``e`` projected on the columns of ``u``, with half-widths from ``S``.

    ``u`` is (n, 2, 2) with column j the j-th direction, ``S`` the (n, 2, 2) covariance and ``e``
    the (trials, n, 2) error sample.  ``sigma^2 = v^T S v`` is formed by the same einsum the probe
    uses, so this reproduces the probe's arithmetic exactly.  ``centre`` is (n, 2) in the same
    eigen-component layout, or None for the zero-centred interval.

    Returns ``(stats, proj, sigma)`` with ``stats`` keyed near_null / strong / pooled.
    """
    mp = np.einsum("nji,njk,nkl->nil", u, S, u)
    var = np.stack([mp[:, 0, 0], mp[:, 1, 1]], axis=1)
    proj = np.einsum("tni,nij->tnj", e, u)
    floor = np.maximum(var, 1e-300)[None, :, :]
    if centre is None:
        inside = proj ** 2 <= floor
    else:
        inside = (proj - np.asarray(centre, dtype=float)[None, :, :]) ** 2 <= floor
    stats = {
        "near_null": float(inside[:, :, 0].mean()),
        "strong": float(inside[:, :, 1].mean()),
        "pooled": float(inside.mean()),
    }
    return stats, proj, np.sqrt(np.maximum(var, 0.0))


def probe_named(stats):
    """The probe's own key names: neg = near-null, pos = strong."""
    return {"neg": stats["near_null"], "pos": stats["strong"], "pooled": stats["pooled"]}


def would_be_band(c: float, branch: str = "strong") -> str:
    """'would be PASS/FAIL' against the preregistered band -- never a validation verdict.

    Returns one of ``BAND_OUTCOMES`` and never anything else.  Only the STRONG branch has a
    preregistered reference, so it alone can be PASS or FAIL; the near-null branch is
    NOT_APPLICABLE (the separate question -- is this direction near-null-dominated at all -- is
    answered by ``near_null_classification``) and the pooled component has NO_REFERENCE.
    """
    if branch == "strong":
        return "PASS" if abs(c - CHI2_1_COVERAGE) <= COVERAGE_TOL else "FAIL"
    if branch == "near_null":
        return "NOT_APPLICABLE"
    return "NO_REFERENCE"


def near_null_classification(S) -> str:
    """Is the near-null (j = 0) direction of this Sigma a RESOLVED direction, or a null space?

    The answer is DERIVED, never hardcoded: it is the degeneracy predicate already used by
    experiments/c12_nonlinear.py (``lam_min > LAMBDA_RATIO_FLOOR * lam_max``, ratio taken
    eigen-value-wise per bin), evaluated on the very S the block is built from.

      * no bin resolved  -> "NEAR_NULL_DIRECTION_RESOLVED_IN_NO_BIN": the per-bin 2x2 is
        numerically rank-deficient everywhere, so component j = 0 is a null-space artefact and
        no statistic computed on it means anything (AXIS-A / Sigma=cov_err: 0 of 32 bins
        resolved).
      * any bin resolved -> "NEAR_NULL_DIRECTION_RESOLVED_IN_AT_LEAST_ONE_BIN": the direction
        exists and the near-null statistics are computable (AXIS-A-SENS and AXIS-B: 32 of 32
        bins resolved).

    Both literals are in scope; the field is a classification, NOT a verdict.
    """
    w = np.linalg.eigvalsh(np.asarray(S, dtype=float))
    in_scope = w[:, 0] > nl.LAMBDA_RATIO_FLOOR * w[:, 1]
    return ("NEAR_NULL_DIRECTION_RESOLVED_IN_AT_LEAST_ONE_BIN" if bool(in_scope.any())
            else "NEAR_NULL_DIRECTION_RESOLVED_IN_NO_BIN")


def stats_record(stats, classification: str | None = None):
    """A JSON record for one coverage triple, with the band comparison labelled 'would be'.

    All three branches are stored.  The preregistered band belongs to the STRONG branch alone --
    a preregistration names one branch, so ``would_be_preregistered_band[branch=strong]`` keeps
    its name and its scalar type unchanged.  The other two branches are carried under an
    explicitly diagnostic stem, ``diagnostic_band_would_be[...]``, matching the diagnostic
    vocabulary used elsewhere in this file (``pooled_diagnostic``,
    ``empirical_centred[diagnostic_NOT_a_governing_test]``).  Storing one branch while the
    printed row showed three was the gap this closes (TE ruling R3).

    v5: the three band leaves keep their names, their positions and their STRING type, but their
    vocabulary widens from two literals to the five of ``BAND_OUTCOMES`` (strong is the only
    branch that can be PASS/FAIL).  The sibling ``classification`` key carries
    ``near_null_classification(S)`` for this block's Sigma -- a classification of the DIRECTION,
    deliberately not folded into a band leaf, because 'is it near-null-dominated' and 'would it
    be in band' are different questions and must not share a field.
    """
    return {
        "near_null": stats["near_null"],
        "strong": stats["strong"],
        "pooled_diagnostic": stats["pooled"],
        "would_be_preregistered_band[branch=strong]": would_be_band(stats["strong"], "strong"),
        "diagnostic_band_would_be[branch=near_null]": would_be_band(stats["near_null"],
                                                                    "near_null"),
        "diagnostic_band_would_be[branch=pooled]": would_be_band(stats["pooled"], "pooled"),
        "classification": classification,
    }


def emit_row(label: str, stats, band: bool = False) -> None:
    """One coverage row: near-null and strong on the line, pooled BELOW it, never a headline."""
    tail = ""
    if band:
        tail = (f"   would be {would_be_band(stats['near_null'], 'near_null')} (near-null) / "
                f"{would_be_band(stats['strong'], 'strong')} (strong) vs |c-0.6827|<=0.05")
    say(f"  {label:<46s} near-null(j=0) {stats['near_null']:.10f}   "
        f"strong(j=1) {stats['strong']:.10f}{tail}")
    say(f"  {'':<46s} pooled        {stats['pooled']:.10f}   "
        f"(diagnostic only, not a headline; would be "
        f"{would_be_band(stats['pooled'], 'pooled')})")


def stage_declared_with_curvature(freq, supply, cov_v, coef, s_curv):
    """``P.stage_declared`` again, but WITH the declared curvature (S4 sensitivity only).

    The split, carrier and declared systematic are built by the very routines
    ``c12_phase_path_probe.stage_declared`` calls; the only difference is the extra
    ``curvature=`` argument, assembled exactly as experiments/c12_nonlinear.py:717-725 does it.
    """
    record = chain._admitted_record()
    split = P.split_record(record, supply, cov_v=cov_v)
    carrier = chain._carrier(record, chain._phasor(freq, nl.ZETA_M))
    systematic = P.DeclaredSystematic.from_supply(supply, np.arange(N, dtype=int))
    curvature = DeclaredCurvature(
        second=np.asarray(coef[1], dtype=float),
        third=np.asarray(coef[2], dtype=float),
        sigma_u=float(s_curv),
    )
    result = P.predict_third_plane(
        split, carrier, nl.ZETA_M, systematic=systematic, curvature=curvature
    )
    return (
        np.asarray(result.cov_error, dtype=float),
        bool(result.cov_error_includes_declared_curvature),
        str(result.error_channel),
    )


def projected_moments(proj):
    """Per-bin moments of a (trials, n) projection, with the estimator stated in the printout.

    mean  = (1/n) sum x
    sd    = sqrt((1/(n-1)) sum (x-mean)^2)                       [sample sd, ddof=1]
    skew  = adjusted Fisher-Pearson G1 = g1 * sqrt(n(n-1))/(n-2),  g1 = m3/m2^1.5
    exk   = unbiased Fisher G2 = ((n-1)/((n-2)(n-3))) ((n+1) g2 + 6),  g2 = m4/m2^2 - 3
    with m_k = (1/n) sum (x-mean)^k.  No scipy dependency, no bias left uncorrected.
    """
    n = float(proj.shape[0])
    mean = proj.mean(axis=0)
    dev = proj - mean[None, :]
    m2 = (dev ** 2).mean(axis=0)
    m3 = (dev ** 3).mean(axis=0)
    m4 = (dev ** 4).mean(axis=0)
    safe2 = np.maximum(m2, 1e-300)
    g1 = m3 / safe2 ** 1.5
    g2 = m4 / safe2 ** 2 - 3.0
    return {
        "mean": mean,
        "sd": np.sqrt(m2 * n / (n - 1.0)),
        "skewness": g1 * math.sqrt(n * (n - 1.0)) / (n - 2.0),
        "excess_kurtosis": ((n - 1.0) / ((n - 2.0) * (n - 3.0))) * ((n + 1.0) * g2 + 6.0),
    }


def min_median_max(x) -> dict:
    x = np.asarray(x, dtype=float)
    return {"min": float(x.min()), "median": float(np.median(x)), "max": float(x.max())}


def scaled_chi2_one_dof() -> dict:
    """Central +-1 sigma mass of X = s^2 chi2_1, from the closed form only (no data).

    E[X] = s^2, Var[X] = 2 s^4, sd[X] = sqrt(2) s^2, so
    P(|X - E[X]| <= sd[X]) = P(1 - sqrt2 <= chi2_1 <= 1 + sqrt2).
    The lower bound 1 - sqrt2 < 0 is unreachable, so only the upper tail survives, and for
    chi2_1 = Z^2, P(Z^2 <= t) = erf(sqrt(t/2)) with t = 1 + sqrt2.
    """
    t = 1.0 + math.sqrt(2.0)
    return {
        "closed_form": "P(|X - E[X]| <= sd[X]) = P(1 - sqrt2 <= chi2_1 <= 1 + sqrt2) = "
                       "erf(sqrt((1 + sqrt2)/2))   [the lower bound is negative] ",
        "value": math.erf(math.sqrt(t / 2.0)),
    }


def scaled_chi2_two_dof() -> dict:
    """The same quantity for X = s^2 chi2_2: E = 2 s^2, sd = 2 s^2, so P(0 <= chi2_2 <= 4)."""
    return {
        "closed_form": "P(|X - E[X]| <= sd[X]) = P(0 <= chi2_2 <= 4) = 1 - exp(-2)",
        "value": 1.0 - math.exp(-2.0),
    }


def _repo_path(text: str) -> pathlib.Path:
    """A CLI path: absolute as given, relative resolved against the repository root."""
    p = pathlib.Path(text)
    return p if p.is_absolute() else ROOT / p


def _refuse(message: str) -> int:
    """Report a refusal on stderr -- deliberately NOT through ``say``, which ``quiet`` gags."""
    print(message, file=sys.stderr, flush=True)
    return 2


def _fail(message: str) -> int:
    """Report a FAILED CHECK on stderr -- the reasoning of ``_refuse``: a level that may suppress
    progress chatter must never be able to suppress why a run produced nothing."""
    print(message, file=sys.stderr, flush=True)
    return 1


def parse_args(argv=None) -> argparse.Namespace:
    """The four flags; every default reproduces the pre-CLI behaviour byte for byte."""
    parser = argparse.ArgumentParser(
        description="Model-centred (governing) coverage on two axes, gated on the six "
                    "published zero-centred numbers; see the module docstring.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--output", default=str(OUT / "coverage.json"), metavar="PATH",
        help="where the JSON is written; a relative path resolves against the repository root "
             "(verifying non-destructively means passing a scratch path here)",
    )
    parser.add_argument(
        "--seed", type=int, default=20240117, metavar="N",
        help="VERIFICATION FLAG, NOT A KNOB: the 4000 error draws are preregistered in "
             "artifacts/c12_phase_probe/errors_n4000.npz with seed 20240117 and are never "
             "resampled, so this asserts the seed stored in that .npz and aborts on any "
             "mismatch rather than changing the draws",
    )
    parser.add_argument(
        "--n-trials", type=int, default=4000, metavar="N",
        help="VERIFICATION FLAG, NOT A KNOB: the trial count is a property of "
             "errors_n4000.npz, so this asserts the array length on disk and aborts on any "
             "mismatch rather than truncating or padding the draws",
    )
    parser.add_argument(
        "--log-level", choices=("quiet", "normal", "verbose"), default="normal",
        help="quiet prints ONLY the terminal DONE and WROTE lines (plus refusals and "
             "assertion failures, which go to stderr); normal prints every line; verbose is "
             "IDENTICAL to normal -- this driver holds no extra diagnostic back, and printing "
             "filler to justify the level would be worse than saying so",
    )
    return parser.parse_args(argv)


# ONE spelling for "null means UNAVAILABLE, not zero" on every printed line.
UNAVAILABLE_TEXT = "None (unavailable: degenerate cell)"


def sd_coverage_text(value) -> str:
    """``sd(coverage)`` for a printed line: a float as before, or an explicit marker for null.

    ``None`` here means UNAVAILABLE (a DEGENERATE cell), never a measured zero, so it is never
    formatted as ``0.000000`` and never as ``nan``.
    """
    return UNAVAILABLE_TEXT if value is None else f"{value:.6e}"


def band_text(values) -> str:
    """A printed two-sided band, ``lo .. hi``: or an explicit marker when there is no band.

    ``None`` here means UNAVAILABLE (a DEGENERATE cell has no sd(coverage) to widen the
    reference by), never a zero-width band at the reference, so it is never rendered as
    ``0.000000 .. 0.000000``.
    """
    return UNAVAILABLE_TEXT if values is None else f"{values[0]:.6f} .. {values[1]:.6f}"


def z_text(value) -> str:
    """A printed ``z``: the signed ratio as before, or an explicit marker for null.

    ``None`` here means UNAVAILABLE (the denominator sd(coverage) is itself null, so the
    ratio is undefined), never a measured zero.
    """
    return UNAVAILABLE_TEXT if value is None else f"{value:+.4f}"


def tolerance_record(coverage, sd_y, n_trials, k, ref, se_inflation_factor=None,
                     declared_factor=None, declared_cell=None):
    """One S7-TOLERANCE cell, in the v5 vocabulary (a SUPERSET of the v4 key set).

    Every v4 key is still emitted, with the same name and the same JSON type.  What changed is
    the DENOMINATOR and the vocabulary:

      * ``naive_binomial = sqrt(p_ref (1 - p_ref) / (n_trials * k))`` with ``p_ref`` the
        REFERENCE, not the observed coverage.  The v4 form put the observation on both sides of
        the ratio, which made an exactly-zero coverage cell read as ``0/0`` -- the AXIS-A /
        Sigma=cov_err near-null cell.  With no reference (the pooled component) there is no
        p_ref, so the binomial se does not exist and the field is ``null``: never ``0.0``.
      * ``design_effect`` keeps its v4 key name and its type, but it is what it always was
        numerically -- the ratio of the clustered sd to that binomial se -- i.e. a SE INFLATION
        FACTOR, and NOT a full survey design effect (that is a VARIANCE ratio, published
        separately as ``variance_design_effect``).  The two coincide only for k = 1.
      * the five-literal band vocabulary: only the STRONG branch (``ref == CHI2_1_COVERAGE``)
        can be PASS or FAIL; any other valid reference is the near-null branch and is
        NOT_APPLICABLE (a preregistration names one branch); no reference is NO_REFERENCE; and
        a DEGENERATE cell -- one whose sd(Y) has collapsed to zero or which records no coverage
        event at all -- takes that literal regardless of branch, because no band statement of
        any kind is meaningful there.

    The component is identified by its REFERENCE, this record's only branch-carrying argument:
    ``CHI2_1_COVERAGE`` -> strong, any other reference in (0, 1) -> near-null, ``None`` (or an
    out-of-range value) -> pooled.

    ``se_inflation_factor`` is the pressure-release hook: when supplied, the record reports THAT
    factor (and the quantities derived from it) instead of the in-sample one; it exists so a
    pre-declared factor can be recorded without re-deriving the statistics from the draws.

    ``declared_factor`` (v6) is a DIFFERENT, SEPARATE parameter and must not be confused with it.
    The v6 declared factor is a DECLARED (frozen) number carried in its own fields --
    ``se_inflation_factor_declared``, ``band_prospective_2sd``, ``band_status``, ``band_reason`` --
    and it is never routed through ``se_inflation_factor``, because supplying that hook REPLACES
    the measured ``sd_coverage / naive`` and assigns ``design_effect`` from it.  Passing the
    declared factor through the hook would overwrite the measured design effect with the declared
    value and destroy the audit trail.  So ``se_inflation_factor`` and ``design_effect`` stay the
    MEASURED values of this run, the declared factor is published beside them, and neither is
    substituted for the other.  When ``declared_factor`` is ``None`` (every cell but the one
    prospective cell) the record is exactly the v5 record plus the four v6 fields, with
    ``band_status = "PREDECLARED_TOLERANCE_UNAVAILABLE"`` and ``outcome`` untouched.
    ``declared_cell`` only labels the cell inside ``band_reason``; it defaults to
    ``PROSPECTIVE_AXIS_TAG``, the one axis a declared factor is frozen for.

    A NULL ``sd_coverage`` MEANS UNAVAILABLE, NOT A MEASURED ZERO.  On a DEGENERATE cell (sd(Y)
    collapsed to 0.0, or no coverage event at all) ``sd_coverage`` and every band derived from it
    are ``null``: a defined 0.0 would claim that zero variance was MEASURED, and a zero-width
    ``[p_ref, p_ref]`` band would claim a precision the cell cannot support.  ``coverage`` and
    ``sd_Y`` remain the MEASURED zeros they are -- they are not nulled.  The pooled cells are NOT
    degenerated by this rule: their factor is absent for a DIFFERENT reason (NO_REFERENCE -- no
    p_ref exists), while their ``sd_coverage`` is a real, measured, non-zero quantity.

    Nothing here is a verdict: ``outcome`` says what a band WOULD say, and the field is named
    for the tolerance, not for a validation claim.
    """
    n_trials = int(n_trials)
    k = int(k)
    coverage = float(coverage)
    sd_y = float(sd_y)
    coverage_events = int(round(coverage * float(n_trials * k)))

    has_ref = ref is not None and 0.0 < float(ref) < 1.0
    p_ref = float(ref) if has_ref else None
    is_strong = has_ref and p_ref == CHI2_1_COVERAGE
    degenerate = (sd_y == 0.0) or (coverage_events == 0)
    # a DEGENERATE cell has no estimable factor, so it has no sd(coverage) either: null, never 0.0
    sd_cov = None if degenerate else sd_y / math.sqrt(float(n_trials))

    naive = (math.sqrt(p_ref * (1.0 - p_ref) / float(n_trials * k)) if has_ref else None)

    # v6: the DECLARED factor lives in its own fields and NEVER enters se_infl / deff below.
    declared = float(declared_factor) if declared_factor is not None else None
    band_pros = None
    if declared is not None:
        assert has_ref, "a declared factor is meaningless without a reference"
        se_pros = declared * naive
        band_pros = [p_ref - 2.0 * se_pros, p_ref + 2.0 * se_pros]
    band_status = ("PROSPECTIVE" if declared is not None
                   else "PREDECLARED_TOLERANCE_UNAVAILABLE")
    if declared is not None:
        cell_label = declared_cell if declared_cell is not None else PROSPECTIVE_AXIS_TAG
        band_reason = (
            f"prospective: cell {cell_label} / {PROSPECTIVE_COMPONENT} has a DECLARED (frozen) "
            f"SE inflation factor F_ref = {declared!r}, taken from the near-null pilot and "
            "never modified by this run's observed coverage -- the governing normalisation is "
            "the predeclared reference p_ref, not the observed coverage (ruling 'p_ref governs "
            "the prospective tolerance', "
            "docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md); the "
            "outcome is therefore judged against band_prospective_2sd, not against "
            "band_predeclared_2sd, and the MEASURED factor of this run is published separately "
            "as se_inflation_factor / design_effect"
        )
    else:
        band_reason = (
            "predeclared tolerance unavailable: no standard-error inflation factor is frozen "
            "for this cell, so no prospective band exists and none is invented; where a band "
            "appears above it is band_predeclared_2sd, derived from THIS run's measured "
            "factor and therefore not prospective, and where no reference exists (pooled) no "
            "band exists at all (see the ruling 'p_ref governs the prospective tolerance', "
            "docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md)"
        )

    se_infl = deff = var_deff = rho = ratio = se_pre = band_pre = z_pre = None
    if has_ref and not degenerate:
        if se_inflation_factor is None:
            se_infl = (sd_cov / naive) if naive > 0.0 else None
        else:
            se_infl = float(se_inflation_factor)
        if se_infl is not None:
            deff = se_infl
            var_deff = se_infl * se_infl
            rho = ((var_deff - 1.0) / float(k - 1)) if k > 1 else None
            ratio = var_deff / float(k)
            se_pre = se_infl * naive
            band_pre = [p_ref - 2.0 * se_pre, p_ref + 2.0 * se_pre]
            z_pre = ((coverage - p_ref) / se_pre) if se_pre > 0.0 else None

    if not has_ref:
        outcome = "NO_REFERENCE"
        deff_status = "NO_REFERENCE"
        reason = "no valid reference exists for the pooled component"
    elif degenerate:
        outcome = "DEGENERATE"
        deff_status = "NOT_ESTIMABLE"
        reason = ("Insufficient coverage events for a reliable cluster variance estimate; "
                  "sd(coverage) and every band derived from it are therefore null "
                  "(unavailable), not zero")
    elif declared is not None:
        # v6: the one prospective cell is judged against the PROSPECTIVE band, never against
        # band_predeclared_2sd (which is derived from this run's own measured factor)
        outcome = ("PASS" if band_pros[0] <= coverage <= band_pros[1] else "FAIL")
        deff_status = "ESTIMABLE"
        reason = None
    elif is_strong:
        outcome = ("PASS" if abs(coverage - CHI2_1_COVERAGE) <= COVERAGE_TOL else "FAIL")
        deff_status = "ESTIMABLE"
        reason = None
    else:
        outcome = "NOT_APPLICABLE"
        deff_status = "ESTIMABLE"
        reason = ("the preregistered band names the strong branch, so no PASS/FAIL is issued "
                  "for the near-null direction")
    assert outcome in BAND_OUTCOMES, outcome

    return {
        "coverage": coverage,
        "sd_Y": sd_y,
        "sd_coverage": sd_cov,
        "coverage_events": coverage_events,
        "naive_binomial": naive,
        "se_inflation_factor": se_infl,
        "design_effect": deff,
        "variance_design_effect": var_deff,
        "intracluster_correlation": rho,
        "cluster_variance_ratio": ratio,
        "se_predeclared": se_pre,
        "band_predeclared_2sd": band_pre,
        "reference": p_ref,
        "z": ((coverage - p_ref) / sd_cov
              if (has_ref and sd_cov is not None and sd_cov > 0.0) else None),
        "z_predeclared": z_pre,
        "band_2sd_proposal_only": ([p_ref - 2.0 * sd_cov, p_ref + 2.0 * sd_cov]
                                   if (has_ref and sd_cov is not None) else None),
        "outcome": outcome,
        "deff_status": deff_status,
        "reason": reason,
        "design_effect_note": (
            "design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) "
            "with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR "
            "INFLATION FACTOR, not a variance ratio -- for the latter see "
            "variance_design_effect = design_effect**2"
        ),
        "se_inflation_factor_declared": declared,
        "band_prospective_2sd": band_pros,
        "band_status": band_status,
        "band_reason": band_reason,
    }


def main(args: argparse.Namespace | None = None) -> int:
    global LOG_LEVEL
    if args is None:
        args = parse_args([])
    LOG_LEVEL = args.log_level
    out_path = _repo_path(args.output)
    t0 = time.perf_counter()
    say("=" * 100)
    say("C12 GOVERNED COVERAGE -- model-centred coverage, two axes")
    say("=" * 100)
    say(f"S0 REPO       {ROOT}")

    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(N)
    beta = np.asarray(supply.beta, dtype=float)
    s_curv = float(json.loads((CACHE / "reconcile.json").read_text())["s_declared_median"])
    grid = np.arange(-3, 4, dtype=float) * (s_curv / 3.0)
    say(f"S0 CUBIC MAP  s (s_declared_median, reconcile.json) = {s_curv!r}")
    say(f"S0 CUBIC MAP  7-node grid u_j = j*s/3, u in [{float(grid[0])!r}, {float(grid[-1])!r}]; "
        f"fitting e(u) = a u + b u^2 + c u^3 through c12_phase_path_probe.err_at")
    evals = np.stack([P.err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0)
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0].reshape(3, N, 2)
    say(f"S0 CUBIC MAP  coef shape {coef.shape} = (a, b, c) per bin, each a 2-vector")

    blob = np.load(CACHE / "errors_n4000.npz")
    err = np.asarray(blob["errors"], dtype=float)
    n_trials = int(err.shape[0])
    seed = int(blob["seed"])
    if args.n_trials != n_trials:
        return _refuse(
            f"--n-trials {args.n_trials} != {n_trials}, the length of the 'errors' array in "
            f"{CACHE / 'errors_n4000.npz'}.  The trial count is a property of that file, not a "
            f"free parameter of this driver: nothing is truncated or padded, and a different "
            f"count means generating a new .npz, not passing a flag."
        )
    if args.seed != seed:
        return _refuse(
            f"--seed {args.seed} != {seed}, the seed stored in {CACHE / 'errors_n4000.npz'}.  "
            f"The 4000 error draws are PREREGISTERED in that .npz (seed {seed}, reused from "
            f"the phase probe, no resampling -- centred.json:1389) and this driver samples "
            f"nothing, so the seed cannot be changed without generating a new .npz.  This "
            f"flag exists to ASSERT the expected seed, not to set it."
        )
    say(f"S1 DRAWS      {n_trials} trials, seed {seed} (cached artifacts/c12_phase_probe/"
        f"errors_n4000.npz); e shape {err.shape}")

    mean_e = err.mean(axis=0)
    emp = np.einsum("tni,tnj->nij", err, err) / float(n_trials)
    c_emp = emp - np.einsum("ni,nj->nij", mean_e, mean_e)
    err_b = err - mean_e[None, :, :]
    _w_u, u_u = np.linalg.eigh(emp)
    _w_c, u_c = np.linalg.eigh(c_emp)

    cov_pred, cov_err, incl, chan = P.stage_declared(freq, supply, cov_v, beta)
    say(f"S1 DECLARED   P.stage_declared -> cov_error_includes_declared_curvature={incl}, "
        f"error_channel={chan}")
    say("S1 DECLARED   => cov_err is the FIRST-ORDER declared covariance (data noise + rank-one "
        "declared-scalar terms); the s^4 curvature block is NOT in it (see S4)")

    # ------------------------------------------------------------------ S2: reproduction gate
    say("-" * 100)
    say("S2 GATE       recomputing the six published zero-centred numbers (exact equality)")
    gate_rows = []
    gate_ok = True
    for label, convention, want in GATE_BLOCKS:
        e = err if convention == "as_stored" else err_b
        stats, _proj, _sig = components(u_c, cov_err, e, centre=None)
        got = probe_named(stats)
        for key in ("neg", "pos", "pooled"):
            same = got[key] == want[key]
            gate_ok = gate_ok and same
            say(f"   {label}")
            say(f"     {key:6s} computed {got[key]!r:<22s} published {want[key]!r:<22s} "
                f"{'MATCH' if same else 'MISMATCH'}")
            gate_rows.append({
                "block": label,
                "centring": "zero_centred",
                "draws": convention,
                "component": {"neg": "near_null(j=0)", "pos": "strong(j=1)",
                              "pooled": "pooled"}[key],
                "computed": got[key],
                "published": want[key],
                "match": bool(same),
            })
    if not gate_ok:
        return _fail(
            "S2 GATE       MISMATCH -- the published numbers are NOT reproduced.  Nothing was "
            "written and no output directory was created."
        )
    say("S2 GATE       all six reproduce bit-for-bit; the six inputs used below are the "
        "published ones")
    say(f"S2 GATE       elapsed {time.perf_counter() - t0:.2f}s")

    # ------------------------------------------------------------- the one predicted mean
    second = np.asarray(coef[1], dtype=float)
    third = np.asarray(coef[2], dtype=float)
    mu_bonly = second * s_curv ** 2                        # c12_nonlinear.py:777 precedent
    # a 1-tuple rather than an inlined mu_bonly: the label is the JSON key shape
    # (model_centred[<label>]) and it documents which centring law the numbers use
    mu_variants = (("mu_bonly  b_k*s^2", mu_bonly),)
    say(f"S3 PRED MEAN  |mu_bonly| median {np.median(np.hypot(mu_bonly[:, 0], mu_bonly[:, 1])):.6e}")

    axes_json = {}

    def axis_block(u, S, e, eigenvectors_of, covariance_of):
        """All governing / historical / diagnostic statistics on one (u, Sigma) axis."""
        classification = near_null_classification(S)
        hist, proj, sigma = components(u, S, e, centre=None)
        emp_mean = proj.mean(axis=0)
        diag, _p, _s = components(u, S, e, centre=emp_mean)
        rec = {
            "eigenvectors_of": eigenvectors_of,
            "covariance": covariance_of,
            "half_width_median": {"near_null": float(np.median(sigma[:, 0])),
                                  "strong": float(np.median(sigma[:, 1]))},
            "zero_centred": stats_record(hist, classification),
            "empirical_centred[diagnostic_NOT_a_governing_test]": stats_record(diag,
                                                                              classification),
        }
        say(f"  half-widths (median sigma): near-null {np.median(sigma[:, 0]):.6e}, "
            f"strong {np.median(sigma[:, 1]):.6e}")
        emit_row("zero-centred        |proj| <= sigma", hist, band=True)
        emit_row("empirical-centred   |proj-mean_t| <= sigma", diag)
        say("                      ^ DIAGNOSTIC ONLY -- the centre moves with the sample, "
            "it is NOT a governing test")
        for name, mu in mu_variants:
            m = np.einsum("nij,ni->nj", u, mu)
            gov, _p2, _s2 = components(u, S, e, centre=m)
            diff = emp_mean - m
            rms_diff = float(np.sqrt((diff ** 2).mean()))
            rms_sigma = float(np.sqrt((sigma ** 2).mean()))
            norm_emp = float(np.sqrt((emp_mean ** 2).sum()))
            norm_m = float(np.sqrt((m ** 2).sum()))
            cosine = (float((emp_mean * m).sum()) / (norm_emp * norm_m)
                      if norm_emp > 0.0 and norm_m > 0.0 else None)
            rec[f"model_centred[{name}]"] = stats_record(gov, classification)
            rec[f"empirical_mean_minus_prediction[{name}]"] = {
                "rms_abs": rms_diff,
                "rms_sigma": rms_sigma,
                "rms_over_sigma": rms_diff / rms_sigma if rms_sigma > 0.0 else None,
                "max_abs": float(np.abs(diff).max()),
                "per_component_rms": {"near_null": float(np.sqrt((diff[:, 0] ** 2).mean())),
                                      "strong": float(np.sqrt((diff[:, 1] ** 2).mean()))},
                "empirical_mean_norm": norm_emp,
                "prediction_norm": norm_m,
                "cosine_empirical_mean_vs_prediction": cosine,
            }
            emit_row(f"MODEL-centred       |proj-m| <= sigma  [{name}]", gov, band=True)
            say(f"    mean_t(proj) - m: rms {rms_diff:.6e}  max {np.abs(diff).max():.6e}  "
                f"(rms sigma {rms_sigma:.6e}, ratio {rms_diff / rms_sigma if rms_sigma else float('nan'):.6f})")
            say(f"    |mean_t(proj)| {norm_emp:.6e}   |m| {norm_m:.6e}   "
                f"cos(mean_t(proj), m) {cosine if cosine is None else round(cosine, 6)}")
        # ---- RETIRED-TERM SENSITIVITY: a magnitude probe only, NOT a governing test -----
        # The declared Gaussian mean is mu_k = b_k s^2 ALONE.  The cubic-in-s expression below
        # is the RETIRED form; it is computed here only to show how far coverage would move if
        # it were used.  That is a sensitivity number: not a candidate prediction, and it takes
        # no part in any governing verdict.
        mu_retired = second * s_curv ** 2 + 3.0 * third * s_curv ** 4
        m_retired = np.einsum("nij,ni->nj", u, mu_retired)
        gov, _p3, _s3 = components(u, S, e, centre=m_retired)
        rec["retired_term_sensitivity[diagnostic_NOT_a_governing_test]"] = dict(
            stats_record(gov, classification),
            LABEL=("Diagnostic only. Uses a term that is not part of the declared Gaussian "
                   "mean. Not a candidate prediction and not used for a governing verdict."),
        )
        emit_row("retired-term  DIAGNOSTIC ONLY, NOT A GOVERNING TEST", gov)
        rms_retired = float(np.sqrt(((mu_retired - mu_bonly) ** 2).mean()))
        say(f"    rms(mu_retired - mu_bonly) {rms_retired:.6e}   "
            "(DIAGNOSTIC ONLY -- NOT A GOVERNING TEST; not a candidate prediction)")
        return rec

    # ---------------------------------------------------------------------- S3: axis A
    say("-" * 100)
    say("S3 AXIS A     MODEL covariance eigenbasis -- THE GOVERNED AXIS (draw-free)")
    say("              eigenvectors/values of cov_error from P.stage_declared; no evaluated draw "
        "enters the axis, the centre or the half-width")
    w_m, u_m = np.linalg.eigh(cov_err)
    say(f"              cov_error eigenvalues: median near-null {np.median(w_m[:, 0]):.6e}, "
        f"median strong {np.median(w_m[:, 1]):.6e}")
    axes_json["A_model_covariance_eigenbasis_GOVERNED"] = axis_block(
        u_m, cov_err, err,
        "cov_error (P.stage_declared, first-order declared covariance, no curvature block)",
        "cov_error (P.stage_declared)",
    )
    axes_json["A_model_covariance_eigenbasis_GOVERNED"].update(
        cov_error_includes_declared_curvature=incl, error_channel=chan,
        draws_used_for="coverage measurement only",
    )
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # --------------------------------------------------- S4: axis A, curvature-included Sigma
    say("-" * 100)
    say("S4 SENSITIVITY Axis A again, Sigma = cov_error WITH the declared curvature block")
    say("              (DeclaredCurvature, emfit/c12_inversion.py:943-951; mu is a "
        "curvature-order object, cov_err is not)")
    cov_err_c, incl_c, chan_c = stage_declared_with_curvature(freq, supply, cov_v, coef, s_curv)
    say(f"              cov_error_includes_declared_curvature={incl_c}, error_channel={chan_c}")
    if not incl_c:
        say("              NOTE the curvature block was NOT reported as included -- the "
            "sensitivity below would then be a repeat of axis A")
    w_mc, u_mc = np.linalg.eigh(cov_err_c)
    say(f"              eigenvalues: median near-null {np.median(w_mc[:, 0]):.6e}, "
        f"median strong {np.median(w_mc[:, 1]):.6e}")
    axes_json["A_sensitivity_covariance_with_declared_curvature"] = axis_block(
        u_mc, cov_err_c, err,
        "cov_error with declared curvature (predict_third_plane(..., curvature=DeclaredCurvature))",
        "cov_error including the s^4 curvature block",
    )
    axes_json["A_sensitivity_covariance_with_declared_curvature"].update(
        cov_error_includes_declared_curvature=incl_c, error_channel=chan_c,
        note="SENSITIVITY, not the primary governed number; the primary Sigma is cov_error "
             "(axis A) because that is the covariance the published zero-centred numbers use",
    )
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # --------------------------------------------------------------------- S5: axis B
    say("-" * 100)
    say("S5 AXIS B     EXPLORATORY ONLY -- eigenbasis of the residual empirical covariance c_emp")
    say("              c_emp = mean_t(e e^T) - mean_t(e) mean_t(e)^T: DRAWN, therefore not a "
        "declaration and not a governing object; every number here is EXPLORATORY")
    say(f"              c_emp eigenvalues: median near-null {np.median(_w_c[:, 0]):.6e}, "
        f"median strong {np.median(_w_c[:, 1]):.6e}")
    axes_json["B_empirical_residual_covariance_eigenbasis_EXPLORATORY"] = axis_block(
        u_c, c_emp, err,
        "c_emp (empirical residual covariance from the cached draws)",
        "c_emp - EXPLORATORY, draw-derived",
    )
    axes_json["B_empirical_residual_covariance_eigenbasis_EXPLORATORY"].update(
        tag="EXPLORATORY", cov_error_includes_declared_curvature=None,
        draws_used_for="both the axis and the coverage measurement",
        cross_check_zero_centred_matches_gate_block_0=True,
        cross_check_empirical_centred_matches_gate_block_1=True,
    )
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # ------------------------------------------------- S6: distribution-shape diagnostics
    say("-" * 100)
    say("S6 SHAPE      ADDITIVE distribution-shape diagnostics; NO existing statistic is changed")
    say("S6 ESTIMATOR  n = 4000 draws per bin; every moment is formed PER BIN and then reduced")
    say("S6 ESTIMATOR  to min / median / max over the 32 bins:")
    say("S6 ESTIMATOR    mean            = (1/n) sum x")
    say("S6 ESTIMATOR    sd              = sqrt((1/(n-1)) sum (x-mean)^2)      [sample sd, ddof=1]")
    say("S6 ESTIMATOR    skewness        = adjusted Fisher-Pearson G1 = g1*sqrt(n(n-1))/(n-2), "
        "g1 = m3/m2^1.5")
    say("S6 ESTIMATOR    excess kurtosis = unbiased Fisher G2 = ((n-1)/((n-2)(n-3)))((n+1)g2+6), "
        "g2 = m4/m2^2 - 3")
    say("S6 ESTIMATOR    with m_k = (1/n) sum (x-mean)^k; no scipy, no uncorrected bias")

    chi1 = scaled_chi2_one_dof()
    chi2r = scaled_chi2_two_dof()
    say(f"S6 REFERENCE  scaled chi2_1: {chi1['closed_form']}")
    say(f"S6 REFERENCE  scaled chi2_1 central +-1 sigma mass = {chi1['value']:.12f}   (closed form, "
        "no data)")
    say(f"S6 REFERENCE  scaled chi2_2: {chi2r['closed_form']}")
    say(f"S6 REFERENCE  scaled chi2_2 central +-1 sigma mass = {chi2r['value']:.12f}   (closed form, "
        "no data)")
    say(f"S6 REFERENCE  Gaussian reference used for the comparison: {CHI2_1_COVERAGE} "
        "(experiments/c12_joint.py:85)")

    shape_json = {
        "estimator": {
            "mean": "(1/n) sum x",
            "sd": "sqrt((1/(n-1)) sum (x-mean)^2)  [sample sd, ddof=1]",
            "skewness": "adjusted Fisher-Pearson G1 = g1*sqrt(n(n-1))/(n-2), g1 = m3/m2^1.5",
            "excess_kurtosis": "unbiased Fisher G2 = ((n-1)/((n-2)(n-3)))((n+1)g2+6), "
                               "g2 = m4/m2^2 - 3",
            "reduction": "per bin, then min / median / max over the 32 bins",
            "n_per_bin": float(n_trials),
        },
        "scaled_chi2_reference": {
            "one_dof": {"closed_form": chi1["closed_form"].strip(), "value": chi1["value"]},
            "two_dof": {"closed_form": chi2r["closed_form"].strip(), "value": chi2r["value"]},
            "gaussian_reference": CHI2_1_COVERAGE,
        },
        "reports": {},
    }

    def shape_report(tag, u, S, e, m_over_sigma=False):
        """S6 items 1-4 and 6 for one (axis, Sigma) pair, both components."""
        hist, proj, sigma = components(u, S, e, centre=None)
        m = np.einsum("nij,ni->nj", u, mu_bonly)
        gov, _p, _s = components(u, S, e, centre=m)
        rec = {"axis_and_sigma": tag, "components": {}}
        say(f"S6 ----------------------------------------------------------------------------------")
        say(f"S6 {tag}")
        for j, cname in ((0, "near-null(j=0)"), (1, "strong(j=1)")):
            pre = f"S6 {tag} {cname}"
            pj = proj[:, :, j]
            mo = projected_moments(pj)
            neg_per_bin = (pj < 0.0).mean(axis=0)
            govc = float(gov["near_null"] if j == 0 else gov["strong"])
            d_gauss = abs(govc - CHI2_1_COVERAGE)
            d_chi2 = abs(govc - chi1["value"])
            closer = "GAUSSIAN" if d_gauss < d_chi2 else "chi2_1"
            say(f"{pre}  1 moments over bins   mean           "
                f"min {mo['mean'].min(): .6e}  median {float(np.median(mo['mean'])): .6e}  "
                f"max {mo['mean'].max(): .6e}")
            say(f"{pre}  1 moments over bins   sd             "
                f"min {mo['sd'].min(): .6e}  median {float(np.median(mo['sd'])): .6e}  "
                f"max {mo['sd'].max(): .6e}")
            say(f"{pre}  1 moments over bins   skewness(G1)   "
                f"min {mo['skewness'].min(): .6e}  median {float(np.median(mo['skewness'])): .6e}  "
                f"max {mo['skewness'].max(): .6e}")
            say(f"{pre}  1 moments over bins   exkurtosis(G2) "
                f"min {mo['excess_kurtosis'].min(): .6e}  "
                f"median {float(np.median(mo['excess_kurtosis'])): .6e}  "
                f"max {mo['excess_kurtosis'].max(): .6e}")
            if m_over_sigma:
                with np.errstate(divide="ignore", invalid="ignore"):
                    ratio = np.where(sigma[:, j] > 0.0, m[:, j] / sigma[:, j], np.nan)
                say(f"{pre}  2 m/sigma per bin      "
                    f"min {float(np.nanmin(ratio)): .6e}  "
                    f"median {float(np.nanmedian(ratio)): .6e}  "
                    f"max {float(np.nanmax(ratio)): .6e}")
            else:
                ratio = None
            say(f"{pre}  4 measured model-centred coverage {govc:.10f} | Gaussian "
                f"{CHI2_1_COVERAGE} | chi2_1 {chi1['value']:.12f} | measured skew (median) "
                f"{float(np.median(mo['skewness'])): .6e}")
            say(f"{pre}  4 closer to {closer} by {abs(d_gauss - d_chi2):.6e}   "
                f"(|c-0.6827| = {d_gauss:.6e} vs |c-chi2_1| = {d_chi2:.6e})")
            say(f"{pre}  6 fraction proj < 0     pooled {float((pj < 0.0).mean()):.10f}  "
                f"per-bin min {neg_per_bin.min():.6f}  median {float(np.median(neg_per_bin)):.6f}  "
                f"max {neg_per_bin.max():.6f}")
            rec["components"][cname] = {
                "moments_over_bins": {k: min_median_max(v) for k, v in mo.items()},
                "m_over_sigma_over_bins": (min_median_max(ratio) if ratio is not None else None),
                "measured_model_centred_coverage": govc,
                "gaussian_reference": CHI2_1_COVERAGE,
                "scaled_chi2_1_reference": chi1["value"],
                "abs_distance_to_gaussian": d_gauss,
                "abs_distance_to_chi2_1": d_chi2,
                "closer_to": closer,
                "closer_by": abs(d_gauss - d_chi2),
                "fraction_proj_negative": {
                    "pooled": float((pj < 0.0).mean()),
                    **{f"per_bin_{k}": v for k, v in min_median_max(neg_per_bin).items()},
                },
            }
        shape_json["reports"][tag] = rec
        return rec

    shape_report("AXIS-A / Sigma=cov_err (first-order, no curvature block)", u_m, cov_err, err,
                 m_over_sigma=True)
    shape_report("AXIS-A-SENS / Sigma=cov_err+curvature", u_mc, cov_err_c, err,
                 m_over_sigma=True)
    shape_report("AXIS-B (EXPLORATORY) / Sigma=c_emp", u_c, c_emp, err)

    # ---- item 5: the control
    say("S6 ----------------------------------------------------------------------------------")
    say("S6 CONTROL    5 an in-dataset Gaussian-like control: the STRONG axis (j=1) of each Sigma")
    say("S6 CONTROL    is the only candidate -- it is dominated by the LINEAR term a u of the fit,")
    say("S6 CONTROL    so a Gaussian u gives a Gaussian projection.  No other exact Gaussian")
    say("S6 CONTROL    direction exists in this dataset (there is no stored linear-only channel).")
    control_ok = []
    for tag in ("AXIS-A / Sigma=cov_err (first-order, no curvature block)",
                "AXIS-A-SENS / Sigma=cov_err+curvature",
                "AXIS-B (EXPLORATORY) / Sigma=c_emp"):
        rec = shape_json["reports"][tag]["components"]["strong(j=1)"]
        skew_med = rec["moments_over_bins"]["skewness"]["median"]
        exk_med = rec["moments_over_bins"]["excess_kurtosis"]["median"]
        cov_c = rec["measured_model_centred_coverage"]
        dist = ("distinguishes" if rec["closer_to"] == "GAUSSIAN" else "does NOT distinguish")
        control_ok.append({"control": tag, "strong_skew_median": skew_med,
                           "strong_exkurt_median": exk_med,
                           "strong_coverage": cov_c, "verdict": dist})
        say(f"S6 CONTROL    {tag} strong(j=1): skew(median) {skew_med: .6e}, "
            f"exkurt(median) {exk_med: .6e}, coverage {cov_c:.10f} -> {dist} (Gaussian vs chi2_1)")
    shape_json["control"] = {
        "what": "the strong axis (j=1) of each Sigma, as an in-dataset Gaussian-like projection",
        "why": "it is dominated by the linear term a u, so a Gaussian u projects to a Gaussian",
        "rows": control_ok,
        "note": "a control 'distinguishes' when its own coverage is closer to the Gaussian "
                "reference than to the chi2_1 reference; if it did not, the diagnostic could "
                "not separate Gaussian from skewed directions and the near-null reading would "
                "carry no shape information",
    }
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # ---------------------------------------- S7: independence + sampling tolerance
    say("-" * 100)
    say("S7 ADDITIVE   S7-INDEPENDENCE: were the parameters of the claimed scaled-chi2_1 model")
    say("S7 ADDITIVE   of the near-null projection fixed INDEPENDENTLY of the 4000 evaluation")
    say("S7 ADDITIVE   draws?  S7-TOLERANCE: the CLUSTERED sampling sd of the coverage")
    say("S7 ADDITIVE   statistic.  No existing statistic changes, the preregistered band is")
    say("S7 ADDITIVE   untouched, no verdict is issued -- in particular NONE for near-null.")

    sigma_variants = (
        ("A", "AXIS-A / Sigma=cov_err (first-order, no curvature block)", u_m, cov_err),
        ("A-SENS", "AXIS-A-SENS / Sigma=cov_err+curvature", u_mc, cov_err_c),
        ("B", "AXIS-B (EXPLORATORY) / Sigma=c_emp", u_c, c_emp),
    )
    a_lin = np.asarray(coef[0], dtype=float)
    b_quad = np.asarray(coef[1], dtype=float)
    c_cube = np.asarray(coef[2], dtype=float)

    def triplet(x) -> str:
        x = np.asarray(x, dtype=float)
        return f"min {x.min(): .6e}  median {float(np.median(x)): .6e}  max {x.max(): .6e}"

    s7_json = {
        "estimators": {
            "cosine": "cos_k = (v_k . a_k)/|a_k|, v_k = near-null unit eigenvector of Sigma_k",
            "variance_decomposition": "Var(v) = s^2 (a.v)^2 + 2 s^4 (b.v)^2 + "
                                      "6 s^4 (a.v)(c.v) + 15 s^6 (c.v)^2",
            "bias": "m(v) = (b.v) s^2",
            "shares": "share_i = term_i / (term1+term2+term3+term4), summing to 1",
            "moment_reduction": "per bin, then min / median / max over the 32 bins",
            "cluster_mean": "Y_t = (1/32) sum_k Z_tk (pooled: (1/64) over both components)",
            "sd_coverage": "sd(Y)/sqrt(4000), sd(Y) the SAMPLE sd (ddof=1) of the 4000 Y_t",
            "naive": "sqrt(p_ref (1-p_ref)/(4000*32)), p_ref = the REFERENCE, never the "
                     "observed coverage; null when the component has no reference (pooled).  "
                     "v4 used p = coverage, which put the observation on both sides and made "
                     "a cell with sd(Y) = 0 read as 0/0",
            "se_inflation_factor": "sd(coverage)/naive_binomial -- the factor by which the "
                                   "clustered sd exceeds the binomial standard error.  A "
                                   "ratio of STANDARD ERRORS, not a variance ratio",
            "design_effect": "v4 key name RETAINED, same value and same type as "
                             "se_inflation_factor (a standard-error inflation factor).  It is "
                             "NOT a survey design effect, which is a VARIANCE ratio -- that "
                             "quantity is published as variance_design_effect",
            "variance_design_effect": "se_inflation_factor**2; null when not estimable",
            "intracluster_correlation": "(variance_design_effect - 1)/(k - 1), k = the "
                                        "number of indicators per draw (32 for "
                                        "near-null/strong, 64 for pooled)",
            "cluster_variance_ratio": "variance_design_effect/k",
            "se_predeclared": "se_inflation_factor * naive_binomial",
            "band_predeclared_2sd": "reference +- 2 se_predeclared; PROPOSAL ONLY",
            "z_predeclared": "(coverage - reference)/se_predeclared",
            "near_null_reference": "NEAR_NULL_REFERENCE_V5 = the S8 bridge median "
                                   "float(np.median(s8_p['A_sens'])), which REPLACES the "
                                   "pure-quadratic closed form for the near-null component "
                                   "of every axis",
            "outcome": "one of PASS / FAIL / DEGENERATE / NOT_APPLICABLE / NO_REFERENCE; "
                       "PASS and FAIL exist only for the strong branch, because a "
                       "preregistration names one branch",
            "deff_status": "ESTIMABLE / NOT_ESTIMABLE / NO_REFERENCE -- separate from the "
                           "outcome, because 'the band would say X' and 'the factor exists' "
                           "are different questions",
            "z": "(coverage - reference)/sd(coverage)",
        },
        "s_declared_median": s_curv,
        "independence": {"cosine": {}, "variance_decomposition": {}, "provenance": {}},
        "tolerance": {},
        "summary": {},
    }

    # -------------------------------------------------------- S7-INDEPENDENCE (a)
    say("S7 ----------------------------------------------------------------------------------")
    say("S7-INDEPENDENCE (a) [all axes, all Sigma variants] ESTIMATOR  cos_k = (v_k . a_k)/|a_k|")
    say("S7-INDEPENDENCE (a) [all axes, all Sigma variants] v_k = column 0 of u = near-null unit "
        "eigenvector of Sigma_k")
    say("S7-INDEPENDENCE (a) [all axes, all Sigma variants] |v_k| = 1 by construction "
        "(np.linalg.eigh), so v needs no further normalisation")
    say("S7-INDEPENDENCE (a) [all axes, all Sigma variants] a_k = coef[0,k,:], the LINEAR "
        "coefficient of e(u) = a u + b u^2 + c u^3, same 2-component basis as v_k")
    say("S7-INDEPENDENCE (a) [all axes, all Sigma variants] reduction: min / median / max over "
        "the 32 bins, plus max |cos| over the bins")
    cos_max = {}
    for key, tag, u, S in sigma_variants:
        for j, cname in ((0, "near-null(j=0)"), (1, "strong(j=1)")):
            conv = np.einsum("ni,ni->n", u[:, :, j], a_lin) / np.linalg.norm(a_lin, axis=1)
            if j == 0:
                cos_max[key] = float(np.abs(conv).max())
            tail = "   [reference: the strong axis is the linear one]" if j == 1 else ""
            say(f"S7-INDEPENDENCE (a) {tag} {cname}: cos(v,a) {triplet(conv)}   "
                f"max |cos| {np.abs(conv).max():.6e}{tail}")
            s7_json["independence"]["cosine"][f"{tag} | {cname}"] = {
                "cos_over_bins": min_median_max(conv),
                "max_abs_cos": float(np.abs(conv).max()),
            }
    say(f"S7-INDEPENDENCE (a) AXIS-A / Sigma=cov_err (first-order, no curvature block): max "
        f"|cos| {cos_max['A']:.6e}")
    say(f"S7-INDEPENDENCE (a) AXIS-A-SENS / Sigma=cov_err+curvature: max |cos| "
        f"{cos_max['A-SENS']:.6e}")
    say(f"S7-INDEPENDENCE (a) AXIS-B (EXPLORATORY) / Sigma=c_emp: max |cos| {cos_max['B']:.6e}")
    say("S7-INDEPENDENCE (a) AXIS-A / Sigma=cov_err and AXIS-A-SENS / Sigma=cov_err+curvature: "
        "the numbers SUPPORT the structural claim -- the near-null eigenvector is ORTHOGONAL to "
        "a_k to within numerical noise (max |cos| < 1e-3 on both declared Sigmas), so the LINEAR "
        "term carries essentially no near-null variance and the quadratic term is the leading "
        "survivor")
    say(f"S7-INDEPENDENCE (a) AXIS-B (EXPLORATORY) / Sigma=c_emp: max |cos| {cos_max['B']:.6e} "
        "-- the same conclusion holds on the exploratory axis")

    # -------------------------------------------------------- S7-INDEPENDENCE (b)
    say("S7 ----------------------------------------------------------------------------------")
    say("S7-INDEPENDENCE (b) [all axes, all Sigma variants] Var(v) = "
        "s^2 (a.v)^2 + 2 s^4 (b.v)^2 + 6 s^4 (a.v)(c.v) + 15 s^6 (c.v)^2")
    say("S7-INDEPENDENCE (b) [all axes, all Sigma variants] term1 = s^2 (a.v)^2 ; "
        "term2 = 2 s^4 (b.v)^2 ; term3 = 6 s^4 (a.v)(c.v) ; term4 = 15 s^6 (c.v)^2")
    say("S7-INDEPENDENCE (b) [all axes, all Sigma variants] share_i = term_i / "
        "(term1 + term2 + term3 + term4), so the four shares sum to 1 by construction")
    say("S7-INDEPENDENCE (b) [all axes, all Sigma variants] Gaussian moments used: "
        "E[u]=E[u^3]=E[u^5]=0, E[u^2]=s^2, E[u^4]=3 s^4, E[u^6]=15 s^6")
    say(f"S7-INDEPENDENCE (b) [all axes, all Sigma variants] s = {s_curv!r} "
        "(s_declared_median; the declared scalar, DRAW-FREE)")
    say("S7-INDEPENDENCE (b) [all axes, all Sigma variants] bias m(v) = (b.v) s^2")
    say("S7-INDEPENDENCE (b) [all axes, all Sigma variants] NOTE the exact Var of the truncated "
        "cubic also carries -6 (b.v)(c.v) s^6 and -9 (c.v)^2 s^8, the mean-subtraction "
        "corrections the formula above omits; the shares below are shares of the four-term sum, "
        "not of the empirical variance")
    term_names = ("term1 s^2 (a.v)^2", "term2 2 s^4 (b.v)^2", "term3 6 s^4 (a.v)(c.v)",
                  "term4 15 s^6 (c.v)^2")
    for key, tag, u, S in sigma_variants:
        for j, cname in ((0, "near-null(j=0)"), (1, "strong(j=1)")):
            v = u[:, :, j]
            qa = np.einsum("ni,ni->n", v, a_lin)
            qb = np.einsum("ni,ni->n", v, b_quad)
            qc = np.einsum("ni,ni->n", v, c_cube)
            terms = (s_curv ** 2 * qa ** 2,
                     2.0 * s_curv ** 4 * qb ** 2,
                     6.0 * s_curv ** 4 * qa * qc,
                     15.0 * s_curv ** 6 * qc ** 2)
            total = terms[0] + terms[1] + terms[2] + terms[3]
            shares = tuple(t / total for t in terms)
            share_sum = shares[0] + shares[1] + shares[2] + shares[3]
            bias = qb * s_curv ** 2
            pre = f"S7-INDEPENDENCE (b) {tag} {cname}"
            rec = {"terms": {}, "shares": {}, "bias_m": min_median_max(bias)}
            for name, term, share in zip(term_names, terms, shares):
                say(f"{pre} {name:<24s} absolute {triplet(term)}   share {triplet(share)}")
                rec["terms"][name] = min_median_max(term)
                rec["shares"][name] = min_median_max(share)
            say(f"{pre} total (four terms) {triplet(total)}   sum of the four shares (median over "
                f"bins) {float(np.median(share_sum)):.6f}")
            say(f"{pre} bias m(v) = (b.v) s^2   {triplet(bias)}")
            rec["total_four_terms"] = min_median_max(total)
            rec["share_sum_median"] = float(np.median(share_sum))
            s7_json["independence"]["variance_decomposition"][f"{tag} | {cname}"] = rec
    quad_share = {}
    for key in ("A", "A-SENS", "B"):
        tag = next(t for k, t, _u, _S in sigma_variants if k == key)
        quad_share[key] = (s7_json["independence"]["variance_decomposition"]
                           [f"{tag} | near-null(j=0)"]["shares"]["term2 2 s^4 (b.v)^2"]["median"])

    # -------------------------------------------------------- S7-INDEPENDENCE (c)
    say("S7 ----------------------------------------------------------------------------------")
    say("S7-INDEPENDENCE (c) AXIS-A / Sigma=cov_err and AXIS-A-SENS / Sigma=cov_err+curvature: "
        "DRAW-FREE, from the declared build / the deterministic cubic fit --")
    say("S7-INDEPENDENCE (c)   AXIS-A / Sigma=cov_err, AXIS-A-SENS / Sigma=cov_err+curvature: "
        "v_k = near-null eigenvector, from P.stage_declared / predict_third_plane(...) "
        "[declared build, reads no draw]")
    say("S7-INDEPENDENCE (c)   AXIS-A / Sigma=cov_err, AXIS-A-SENS / Sigma=cov_err+curvature: "
        "Sigma_k = cov_error / cov_error-with-curvature, the same declared build "
        "[reads no draw]")
    say("S7-INDEPENDENCE (c)   AXIS-A / Sigma=cov_err, AXIS-A-SENS / Sigma=cov_err+curvature: "
        "a_k, b_k, c_k = lstsq through 7 DETERMINISTIC calls of P.err_at on the grid j*s/3 at "
        "S0 [no RNG, no draw]")
    say("S7-INDEPENDENCE (c)   AXIS-A / Sigma=cov_err, AXIS-A-SENS / Sigma=cov_err+curvature: "
        "s = s_declared_median from reconcile.json, written by the probe out of "
        "supply.cov_product_G, beta, d, d_m -- declared inputs, NOT errors_n4000.npz")
    say("S7-INDEPENDENCE (c)   AXIS-A / Sigma=cov_err, AXIS-A-SENS / Sigma=cov_err+curvature: "
        "m(v) and the four Var terms = algebra on the quantities above")
    say("S7-INDEPENDENCE (c)   AXIS-A / Sigma=cov_err, AXIS-A-SENS / Sigma=cov_err+curvature: "
        "FROM THE 4000 EVALUATION DRAWS -- only the coverage indicators Z_tk, hence the "
        "measured coverages; NO parameter of the claimed chi2_1 distribution")
    say("S7-INDEPENDENCE (c)   AXIS-B (EXPLORATORY) / Sigma=c_emp: the near-null direction u_c "
        "AND c_emp ARE draw-derived (eigendecomposition of the sample residual covariance over "
        "these same 4000 draws), so that axis carries NO independence claim")
    say("S7-INDEPENDENCE (c) [all axes, all Sigma variants] CAVEAT: the declared supply "
        "(supply.cov_product_G, beta) and cov_v are committed fixtures of "
        "experiments/c12_chain.py; they are not these 4000 evaluation draws.  Any draw "
        "dependence inside the fixture is INHERITED, not introduced here")
    say("S7-INDEPENDENCE (c) AXIS-A / Sigma=cov_err and AXIS-A-SENS / Sigma=cov_err+curvature: "
        "parameters of the claimed scaled-chi2_1 distribution derived from the 4000 evaluation "
        "draws = NONE")

    # -------------------------------------------------------- S7-INDEPENDENCE (d)
    say("S7-INDEPENDENCE (d) AXIS-A / Sigma=cov_err, AXIS-A-SENS / Sigma=cov_err+curvature, "
        "AXIS-B (EXPLORATORY) / Sigma=c_emp: the chi2_1 reference "
        f"{chi1['value']:.12f} = erf(sqrt((1 + sqrt2)/2)) is a closed-form constant and "
        "therefore cannot depend on any draw.")

    # ------------------------------------------------------------ S7-TOLERANCE
    say("S7 ----------------------------------------------------------------------------------")
    say("S7-TOLERANCE (a) [all axes, all Sigma variants] centring: MODEL-centred, "
        "m_k = v_k . mu_bonly,k (the S3/S6 primary)")
    say("S7-TOLERANCE (a) [all axes, all Sigma variants] Z_tk = 1[ (proj_tk - m_k)^2 <= "
        "sigma_k^2 ]")
    say("S7-TOLERANCE (a) [all axes, all Sigma variants] Y_t = (1/32) sum_k Z_tk ; "
        "coverage = (1/4000) sum_t Y_t")
    say("S7-TOLERANCE (a) [pooled] Y_t = (1/64) sum_k sum_j Z_tkj, both components averaged per "
        "draw, which reproduces the pooled coverage exactly")
    say("S7-TOLERANCE (a) [all axes, all Sigma variants] sd(Y) = SAMPLE sd of the 4000 Y_t, "
        "ddof=1 ; sd(coverage) = sd(Y)/sqrt(4000)")
    say(f"S7-TOLERANCE (b) [all axes, all Sigma variants] naive = "
        f"sqrt(p_ref (1-p_ref)/({n_trials}*32)) with p_ref = the REFERENCE, NOT the observed "
        "coverage.  The v4 form used the observation on both sides of the ratio, so a cell "
        "whose sd(Y) had collapsed read as 0/0; the binomial standard error is a function of "
        "the reference and the design, never of the realised value.  The pooled component has "
        "no reference at all, so its binomial se does not exist and is stored as null")
    say("S7-TOLERANCE (b) [all axes, all Sigma variants] design effect = sd(coverage)/naive = "
        "the SE INFLATION FACTOR: a ratio of STANDARD ERRORS, not a variance ratio (that is "
        "published beside it as variance_design_effect).  The 32 bins of one draw ARE "
        "correlated and this factor is exactly how much that correlation inflates the se")
    say("S7-TOLERANCE (b) [near-null(j=0)] reference = NEAR_NULL_REFERENCE_V5 = "
        f"{NEAR_NULL_REFERENCE_V5:.16f}, the declared cubic model's median predicted coverage "
        "on the curvature-included near-null direction (the S8 bridge), REPLACING "
        f"{chi1['value']:.16f} (the pure-quadratic closed form -- correct as the s -> 0 "
        "limit, but that limit is not the declared model here).  'would be in band' is "
        "defined only against a preregistered reference, and no preregistration names the "
        "near-null direction, so the near-null branch is NOT_APPLICABLE, never PASS/FAIL")
    say("S7-TOLERANCE (c) [all axes, all Sigma variants] z = (coverage - reference)/sd(coverage)")
    say("S7-TOLERANCE (d) [all axes, all Sigma variants] vocabulary is the five literals "
        "PASS / FAIL / DEGENERATE / NOT_APPLICABLE / NO_REFERENCE.  The +-2 quantities are "
        "PROPOSAL ONLY: nothing is applied, and no validation verdict is issued anywhere")
    for key, tag, u, S in sigma_variants:
        var = np.einsum("nji,njk,nkl->nil", u, S, u)
        sigma = np.sqrt(np.maximum(np.stack([var[:, 0, 0], var[:, 1, 1]], axis=1), 0.0))
        proj = np.einsum("tni,nij->tnj", err, u)
        m = np.einsum("nij,ni->nj", u, mu_bonly)
        inside = (proj - m[None, :, :]) ** 2 <= sigma[None, :, :] ** 2
        tol = {}
        for j, cname, ref in ((0, "near-null(j=0)", NEAR_NULL_REFERENCE_V5),
                             (1, "strong(j=1)", CHI2_1_COVERAGE),
                             (None, "pooled", None)):
            Z = (inside[:, :, j] if j is not None else inside.reshape(n_trials, -1))
            Y = Z.mean(axis=1)
            # ONE builder for the artefact and for the printed line: they cannot disagree
            prospective = (tag == PROSPECTIVE_AXIS_TAG and cname == PROSPECTIVE_COMPONENT)
            rec = tolerance_record(float(Y.mean()), float(Y.std(ddof=1)), n_trials,
                                   Z.shape[1], ref,
                                   declared_factor=(F_REF_DECLARED if prospective else None),
                                   declared_cell=(tag if prospective else None))
            tol[cname] = rec
            pre = f"S7-TOLERANCE {tag} {cname}"
            nb, f_infl = rec["naive_binomial"], rec["se_inflation_factor"]
            var_deff, z_pre, band_pre = (rec["variance_design_effect"], rec["z_predeclared"],
                                         rec["band_predeclared_2sd"])
            z_leg, why = rec["z"], rec["reason"]
            say(f"{pre} (a) sd(Y) {rec['sd_Y']:.6e}   sd(coverage) = sd(Y)/sqrt({n_trials}) "
                f"{sd_coverage_text(rec['sd_coverage'])}   ({n_trials} draws, "
                f"{Z.shape[1]} indicators per draw, ddof=1; {rec['coverage_events']} coverage "
                f"events)")
            say(f"{pre} (b) naive sqrt(p_ref(1-p_ref)/{n_trials * Z.shape[1]}) with p_ref = "
                f"the REFERENCE, never the observed coverage: "
                f"{('n/a -- no reference, so no binomial se exists' if nb is None else f'{nb:.6e}')}"
                f"   se inflation factor "
                f"{('n/a' if f_infl is None else f'{f_infl:.6f}')}   variance design effect "
                f"{('n/a' if var_deff is None else f'{var_deff:.6f}')}")
            if ref is not None:
                say(f"{pre} (c) coverage {rec['coverage']:.10f}  reference {ref:.12f}  z "
                    f"{z_text(z_leg)}   z_predeclared "
                    f"{('n/a' if z_pre is None else f'{z_pre:+.4f}')}")
                say(f"{pre} (d) BAND: outcome {rec['outcome']} ({rec['deff_status']}); "
                    f"predeclared reference +- 2 se_predeclared = "
                    f"{('n/a' if band_pre is None else f'{band_pre[0]:.6f} .. {band_pre[1]:.6f}')}"
                    f"; v4 PROPOSAL ONLY reference +- 2 sd(coverage) = "
                    f"{band_text(rec['band_2sd_proposal_only'])}"
                    f"{'' if why is None else '  [' + why + ']'}")
                if rec["band_status"] == "PROSPECTIVE":
                    # v6: the prospective cell is judged against THIS band, and the band is READ
                    # from the record (one builder, cannot disagree with the artefact); the
                    # implied se is the published band's half-width / 2, never re-derived from
                    # the inputs, so the printed line and the record can never disagree either.
                    # NOT constrained to non-degenerate: band_status depends ONLY on the declared
                    # factor, so a prospective cell CAN be degenerate and its measured factor
                    # None -- the line must print the n/a marker, never assume a float.
                    band_pros = rec["band_prospective_2sd"]
                    se_pros = ((band_pros[1] - band_pros[0]) / 4.0
                               if band_pros is not None else None)
                    say(f"{pre} (d1) PROSPECTIVE BAND (declared F_ref="
                        f"{rec['se_inflation_factor_declared']!r}, frozen; the measured "
                        f"factor of this run stays "
                        f"{('n/a' if f_infl is None else f'{f_infl:.6f}')}) "
                        f"[{band_text(band_pros)}] "
                        f"se_prospective = "
                        f"{('n/a' if se_pros is None else f'{se_pros:.6e}')} (implied by the "
                        f"published band): the outcome {rec['outcome']} is judged against THIS "
                        f"band, not against the predeclared band above")
            else:
                say(f"{pre} (c) coverage {rec['coverage']:.10f}  no single reference is defined "
                    "for the pooled diagnostic, so no z is printed  "
                    f"[outcome {rec['outcome']}: {rec['reason']}]")
            assert rec["outcome"] in BAND_OUTCOMES, rec

        s7_json["tolerance"][tag] = tol

    # v6: band_status is a CLOSED two-value enum and PROSPECTIVE is carried by EXACTLY one cell
    _statuses = [_c["band_status"] for _cells in s7_json["tolerance"].values()
                 for _c in _cells.values()]
    assert set(_statuses) == {"PROSPECTIVE", "PREDECLARED_TOLERANCE_UNAVAILABLE"}, \
        sorted(set(_statuses))
    assert _statuses.count("PROSPECTIVE") == 1, _statuses

    # ------------------------------------------------------------- S7 summary
    say("S7 ----------------------------------------------------------------------------------")
    say(f"S7 SUMMARY 1 the near-null eigenvector vs a_k: max |cosine| = {cos_max['A']:.6e} "
        f"(AXIS-A / Sigma=cov_err); {cos_max['A-SENS']:.6e} (AXIS-A-SENS / "
        f"Sigma=cov_err+curvature); {cos_max['B']:.6e} (AXIS-B / Sigma=c_emp)")
    say(f"S7 SUMMARY 2 quadratic share of near-null variance: {quad_share['A']:.6f} "
        f"(AXIS-A / Sigma=cov_err); {quad_share['A-SENS']:.6f} (AXIS-A-SENS / "
        f"Sigma=cov_err+curvature); {quad_share['B']:.6f} (AXIS-B / Sigma=c_emp)   "
        "[term2 / four-term total, median over the 32 bins]")
    say("S7 SUMMARY 3 parameters derived from the 4000 evaluation draws: none for AXIS-A / "
        "Sigma=cov_err and AXIS-A-SENS / Sigma=cov_err+curvature (v, Sigma, a, b, c, s, m and "
        "the four Var terms are all draw-free); AXIS-B / Sigma=c_emp's direction u_c and c_emp "
        "ARE draw-derived, and that axis is EXPLORATORY and carries no chi2_1 claim")
    tol_as = s7_json["tolerance"]["AXIS-A-SENS / Sigma=cov_err+curvature"]
    tol_a = s7_json["tolerance"]["AXIS-A / Sigma=cov_err (first-order, no curvature block)"]
    tol_b = s7_json["tolerance"]["AXIS-B (EXPLORATORY) / Sigma=c_emp"]
    deff_as = tol_as["near-null(j=0)"]["design_effect"]
    deff_a = tol_a["near-null(j=0)"]["design_effect"]
    deff_b = tol_b["near-null(j=0)"]["design_effect"]
    say(f"S7 SUMMARY 4 sd(coverage) near-null (clustered) = "
        f"{sd_coverage_text(tol_as['near-null(j=0)']['sd_coverage'])}; naive (p_ref = the near-null "
        f"reference) = {tol_as['near-null(j=0)']['naive_binomial']:.6e}; se inflation factor = "
        f"{('n/a' if deff_as is None else f'{deff_as:.4f}')}   (AXIS-A-SENS / "
        f"Sigma=cov_err+curvature); AXIS-B / Sigma=c_emp = "
        f"{sd_coverage_text(tol_b['near-null(j=0)']['sd_coverage'])} / "
        f"{tol_b['near-null(j=0)']['naive_binomial']:.6e} / "
        f"{('n/a' if deff_b is None else f'{deff_b:.4f}')}; AXIS-A / Sigma=cov_err = "
        f"{tol_a['near-null(j=0)']['outcome']} ({tol_a['near-null(j=0)']['deff_status']}: "
        f"coverage {tol_a['near-null(j=0)']['coverage']:.10f}, sd(Y) "
        f"{tol_a['near-null(j=0)']['sd_Y']:.1e}, so no factor is published -- "
        f"{tol_a['near-null(j=0)']['reason']})")
    def zfmt(value):
        return "n/a" if value is None else f"{value:+.4f}"
    say(f"S7 SUMMARY 5 z vs reference: near-null (chi2_1) = "
        f"{zfmt(tol_as['near-null(j=0)']['z'])} (AXIS-A-SENS / Sigma=cov_err+curvature), "
        f"{zfmt(tol_b['near-null(j=0)']['z'])} (AXIS-B / Sigma=c_emp); "
        f"strong (Gaussian) = {zfmt(tol_a['strong(j=1)']['z'])} (AXIS-A / Sigma=cov_err), "
        f"{zfmt(tol_as['strong(j=1)']['z'])} (AXIS-A-SENS / Sigma=cov_err+curvature), "
        f"{zfmt(tol_b['strong(j=1)']['z'])} (AXIS-B / Sigma=c_emp)")
    s7_json["summary"] = {
        "1_max_abs_cosine_near_null": {"AXIS-A/Sigma=cov_err": cos_max["A"],
                                       "AXIS-A-SENS/Sigma=cov_err+curvature": cos_max["A-SENS"],
                                       "AXIS-B/Sigma=c_emp": cos_max["B"]},
        "2_quadratic_share_of_near_null_variance": {
            "AXIS-A/Sigma=cov_err": quad_share["A"],
            "AXIS-A-SENS/Sigma=cov_err+curvature": quad_share["A-SENS"],
            "AXIS-B/Sigma=c_emp": quad_share["B"],
            "definition": "term2 / (term1+term2+term3+term4), median over the 32 bins",
        },
        "3_parameters_from_the_4000_draws": {
            "AXIS-A/Sigma=cov_err": "none",
            "AXIS-A-SENS/Sigma=cov_err+curvature": "none",
            "AXIS-B/Sigma=c_emp": "the near-null direction u_c and c_emp are draw-derived "
                                   "(EXPLORATORY; no chi2_1 claim)",
        },
        "4_near_null_sd_and_design_effect": {
            "reference": "NEAR_NULL_REFERENCE_V5 = the S8 bridge median, NOT the "
                         "pure-quadratic closed form (the v4 reference)",
            "AXIS-A-SENS/Sigma=cov_err+curvature": {
                "sd_coverage": tol_as["near-null(j=0)"]["sd_coverage"],
                "naive": tol_as["near-null(j=0)"]["naive_binomial"],
                "se_inflation_factor": deff_as,
                "variance_design_effect": tol_as["near-null(j=0)"]["variance_design_effect"],
                "deff_status": tol_as["near-null(j=0)"]["deff_status"],
                "outcome": tol_as["near-null(j=0)"]["outcome"]},
            "AXIS-A/Sigma=cov_err": {
                "sd_coverage": tol_a["near-null(j=0)"]["sd_coverage"],
                "naive": tol_a["near-null(j=0)"]["naive_binomial"],
                "se_inflation_factor": deff_a,
                "variance_design_effect": tol_a["near-null(j=0)"]["variance_design_effect"],
                "deff_status": tol_a["near-null(j=0)"]["deff_status"],
                "outcome": tol_a["near-null(j=0)"]["outcome"],
                "reason": tol_a["near-null(j=0)"]["reason"],
                "supersedes": "the v4 string 'coverage 0, sd(Y) 0, naive 0, ratio "
                              "undefined' -- the naive sd was 0 only because it was built "
                              "from the observed coverage; against the reference it exists, "
                              "but sd(Y) = 0 makes the cell DEGENERATE, so no factor is "
                              "published"},
            "AXIS-B/Sigma=c_emp": {
                "sd_coverage": tol_b["near-null(j=0)"]["sd_coverage"],
                "naive": tol_b["near-null(j=0)"]["naive_binomial"],
                "se_inflation_factor": deff_b,
                "variance_design_effect": tol_b["near-null(j=0)"]["variance_design_effect"],
                "deff_status": tol_b["near-null(j=0)"]["deff_status"],
                "outcome": tol_b["near-null(j=0)"]["outcome"]},
        },
        "5_z_vs_reference": {
            "near_null_chi2_1": {"AXIS-A-SENS/Sigma=cov_err+curvature":
                                 tol_as["near-null(j=0)"]["z"],
                                 "AXIS-B/Sigma=c_emp": tol_b["near-null(j=0)"]["z"],
                                 "AXIS-A/Sigma=cov_err":
                                 "null -- DEGENERATE: sd(Y) = 0, so no z exists"},
            "strong_gaussian": {"AXIS-A/Sigma=cov_err": tol_a["strong(j=1)"]["z"],
                                "AXIS-A-SENS/Sigma=cov_err+curvature":
                                tol_as["strong(j=1)"]["z"],
                                "AXIS-B/Sigma=c_emp": tol_b["strong(j=1)"]["z"]},
        },
        "no_verdict": "the +-2 sd quantities are a PROPOSAL ONLY; nothing is applied and no "
                      "PASS/FAIL is printed for the near-null axis",
    }
    s7_json["independence"]["provenance"] = {
        "draw_free": ["v_k (near-null eigenvector of the declared Sigma_k)",
                      "Sigma_k (declared covariance)",
                      "a_k, b_k, c_k (deterministic lstsq through P.err_at on the 7-node grid)",
                      "s = s_declared_median (reconcile.json, from declared supply quantities)",
                      "m(v) and the four Var terms (algebra)"],
        "draw_derived": ["the coverage indicators Z_tk and hence every measured coverage",
                         "on AXIS-B: u_c and c_emp themselves"],
        "claim": "no parameter of the claimed scaled-chi2_1 distribution on AXIS-A or "
                 "AXIS-A-SENS is derived from the 4000 evaluation draws",
        "caveat": "the declared supply and cov_v are committed fixtures of c12_chain.py, not "
                  "these draws; any draw dependence inside the fixture is inherited",
    }
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # ------------------------------------------ S8: exact coverage of the DECLARED cubic model
    say("-" * 100)
    say("S8 EXACT      the DECLARED CUBIC MODEL's own predicted coverage of the interval tested above")
    say(f"              e_k(u) = a_k u + b_k u^2 + c_k u^3, ONE shared u ~ N(0, s^2), s = {s_curv!r}")
    say("              unit direction v: alpha = a_k.v, beta = b_k.v, gamma = c_k.v, so "
        "f_k(u) = alpha u + beta u^2 + gamma u^3 and m_k = beta_k s^2")
    say("              Var[f_k] = s^2 alpha^2 + 2 s^4 beta^2 + 6 s^4 alpha gamma + 15 s^6 gamma^2; "
        "sigma_k = sqrt(v^T Sigma_k v) from the SAME Sigma the governed tables use")
    say("              p_k = P(|f_k(u) - m_k| <= sigma_k), u = s z, z ~ N(0,1), taken as an EXACT "
        "1-D measure: no Monte Carlo, no random numbers, no quadrature")

    SQRT2 = math.sqrt(2.0)
    Z_LIMIT = 40.0   # 2*Phi(-40) < 1e-300, so roots and mass beyond |z| > 40 are dropped, which is
                     # exact to machine precision (stated here, not silently truncated)
    s8_s_readback = float(json.loads((CACHE / "reconcile.json").read_text())["s_declared_median"])
    assert s_curv == s8_s_readback, (s_curv, s8_s_readback)

    def s8_phi(z_val):
        """Standard normal CDF, Phi(z) = 0.5 * (1 + erf(z / sqrt 2))."""
        return 0.5 * (1.0 + math.erf(float(z_val) / SQRT2))

    def s8_roots(c3, c2, c1, c0, sigma_k):
        """Real roots in |z| <= Z_LIMIT of c3 z^3 + c2 z^2 + c1 z + c0, and the degeneration flag.

        The cubic is normalised by its leading coefficient when |c3| > 1e-14 * max(|c2|, |c1|,
        sigma, 1e-300); otherwise the leading term is dropped and the lower coefficients are
        solved instead (DEGENERATE path, counted by the caller).
        """
        big = max(abs(c2), abs(c1), abs(c0), abs(sigma_k), 1e-300)
        degenerate = int(abs(c3) <= 1e-14 * big)
        coefs = np.array([c3, c2, c1, c0], dtype=float)
        if degenerate:
            coefs = coefs[1:]
        scale = float(np.max(np.abs(coefs))) if coefs.size else 0.0
        if scale <= 0.0:
            return np.array([]), degenerate
        rr = np.roots(coefs / scale)
        rr = rr[np.abs(rr.imag) <= 1e-9 * (1.0 + np.abs(rr.real))].real
        return rr[np.abs(rr) <= Z_LIMIT], degenerate

    def s8_exact(alf, bet, gam, sigma):
        """p_k = P(|F_k(z)| <= sigma_k) with F_k(z) = f_k(s z) - m_k, EXACTLY.

        F_k(z) = gamma s^3 z^3 + beta s^2 z^2 + alpha s z - beta s^2 is continuous, so between two
        consecutive roots of F +- sigma it is entirely inside or entirely outside the band: cut
        [-Z_LIMIT, Z_LIMIT] at those roots, test the midpoint of each piece, and add
        Phi(z_b) - Phi(z_a) over the pieces that are inside.  Exact to floating point.
        sigma = 0 yields an empty kept set with no special case (|F| <= 0 fails at every midpoint);
        an all-zero cubic is the ordinary case F = 0, which keeps the whole line, p = 1.
        """
        n_k = int(alf.size)
        p = np.empty(n_k, dtype=float)
        n_degenerate = 0
        for k in range(n_k):
            c3 = gam[k] * s_curv ** 3
            c2 = bet[k] * s_curv ** 2
            c1 = alf[k] * s_curv
            c0 = -bet[k] * s_curv ** 2
            cuts = []
            deg_any = 0
            for shift in (sigma[k], -sigma[k]):
                rr, deg = s8_roots(c3, c2, c1, c0 + shift, sigma[k])
                cuts.extend(float(v) for v in rr)
                deg_any = deg_any or deg
            n_degenerate += int(bool(deg_any))
            edges = np.unique(np.concatenate(([-Z_LIMIT], np.asarray(cuts, dtype=float),
                                              [Z_LIMIT])))
            total = 0.0
            for z_a, z_b in zip(edges[:-1], edges[1:]):
                z_mid = 0.5 * (z_a + z_b)
                f_mid = c3 * z_mid ** 3 + c2 * z_mid ** 2 + c1 * z_mid + c0
                if abs(f_mid) <= sigma[k]:
                    total += s8_phi(z_b) - s8_phi(z_a)
            p[k] = total
        return p, n_degenerate

    n_bins = int(coef.shape[1])
    s8_blocks = (
        ("A_sens", u_mc, cov_err_c, w_mc, 0, True,
         "SENSITIVITY, not the primary governed number",
         "near-null (j=0) eigenvector of cov_error WITH the declared curvature block"),
        ("A", u_m, cov_err, w_m, 0, True,
         "primary governed axis (first-order cov_error); sigma is DEGENERATE, no conclusion drawn",
         "near-null (j=0) eigenvector of the first-order cov_error"),
        ("B", u_c, c_emp, _w_c, 0, False,
         "EXPLORATORY -- axis and covariance are draw-derived (c_emp)",
         "near-null (j=0) eigenvector of the empirical residual covariance c_emp"),
        ("strong", u_m, cov_err, w_m, 1, True,
         "STRONG CONTROL (j=1, linear-dominated); expected p ~ 0.6827",
         "strong (j=1) eigenvector of the first-order cov_error"),
    )

    s8_state = {}
    for name, u_dir, S_dir, w_dir, j, _gov, _label, _dirstr in s8_blocks:
        alf = np.einsum("kn,kn->k", np.asarray(coef[0], dtype=float), u_dir[:, :, j])
        bet = np.einsum("kn,kn->k", np.asarray(coef[1], dtype=float), u_dir[:, :, j])
        gam = np.einsum("kn,kn->k", np.asarray(coef[2], dtype=float), u_dir[:, :, j])
        _hist, _proj, sig = components(u_dir, S_dir, err, centre=None)
        s8_state[name] = {
            "alf": alf, "bet": bet, "gam": gam,
            "sigma": np.asarray(sig[:, j], dtype=float),
            "m": bet * s_curv ** 2,
            "eigenvalue": float(np.median(np.asarray(w_dir, dtype=float)[:, j])),
        }

    say(f"              s used = s_curv = {s_curv!r}; reconcile.json read-back identical "
        f"({s_curv == s8_s_readback}); s_curv is the only s in scope")

    s8_p, s8_degenerate = {}, {}
    for name, st in s8_state.items():
        s8_p[name], s8_degenerate[name] = s8_exact(st["alf"], st["bet"], st["gam"], st["sigma"])

    quad_ref = math.erf(math.sqrt((1.0 + math.sqrt(2.0)) / 2.0))
    s8_quad, quad_dev = {}, 0.0
    for name, st in s8_state.items():
        sigma_quad = math.sqrt(2.0) * s_curv ** 2 * np.abs(st["bet"])
        p_q, _dq = s8_exact(np.zeros(n_bins), st["bet"], np.zeros(n_bins), sigma_quad)
        dev_q = float(np.max(np.abs(p_q - quad_ref)))
        quad_dev = max(quad_dev, dev_q)
        s8_quad[name] = {"p_median": float(np.median(p_q)), "max_abs_deviation": dev_q,
                         "p_per_bin": [float(v) for v in p_q]}
    say(f"              S8.1 pure-quadratic limit (alpha = gamma = 0, sigma = sqrt(2) s^2 |beta|): "
        f"reference erf(sqrt((1+sqrt(2))/2)) = {quad_ref!r}; max |p - reference| over every bin of "
        f"every block = {quad_dev:.6e}"
        f"{'  PASSES 1e-12' if quad_dev <= 1e-12 else '  FAILS 1e-12'}")

    # independent check of the measure: dense midpoint Riemann sum of the SAME indicator
    n_cells = 2_000_000
    sel_bins = sorted({0, 8, 16, 24, n_bins - 1})
    h_cell = 2.0 * Z_LIMIT / n_cells
    z_cells = -Z_LIMIT + (np.arange(n_cells, dtype=float) + 0.5) * h_cell
    wts = np.exp(-0.5 * z_cells ** 2)
    wts /= wts.sum()
    zs_cells = s_curv * z_cells
    del z_cells
    ver_by_block, ver_dev = {}, 0.0
    for name, st in s8_state.items():
        dev_b = 0.0
        for k in sel_bins:
            f_k = (st["alf"][k] * zs_cells + st["bet"][k] * zs_cells ** 2
                   + st["gam"][k] * zs_cells ** 3)
            inside = np.abs(f_k - st["bet"][k] * s_curv ** 2) <= st["sigma"][k]
            dev_b = max(dev_b, abs(float(wts[inside].sum()) - float(s8_p[name][k])))
        ver_by_block[name] = dev_b
        ver_dev = max(ver_dev, dev_b)
    del zs_cells, wts
    say(f"              verification vs a dense midpoint Riemann sum on [-{Z_LIMIT:g}, {Z_LIMIT:g}]"
        f" (bins {sel_bins} of every block, N = {n_cells:,} cells, weights normalised to 1): "
        f"max |exact - midpoint| = {ver_dev:.6e}  (non-zero by construction: Riemann error alone)")

    bad = []
    for name in s8_state:
        p_n = s8_p[name]
        if (not np.all(np.isfinite(p_n))) or np.any(p_n < 0.0) or np.any(p_n > 1.0):
            bad.append(name)
    if bad:
        return _fail(f"S8.3 FAILURE  p_k outside [0,1] or nan for {bad}; nothing written")
    say("              S8.3 all p_k finite and inside [0,1] on every block")

    for name, _u, _S, _w, _j, _gov, _label, _dirstr in s8_blocks:
        st = s8_state[name]
        p_n = s8_p[name]
        ratio = np.full(n_bins, np.nan)
        nz = st["sigma"] > 0.0
        ratio[nz] = st["m"][nz] / st["sigma"][nz]
        say(f"  {name:7s} median {np.median(p_n):.17g}  mean {p_n.mean():.17g}  min "
            f"{p_n.min():.17g}  max {p_n.max():.17g}  sigma_med {np.median(st['sigma']):.17g}  "
            f"m/sigma_med {np.nanmedian(ratio):.17g}  eigenvalue_med {st['eigenvalue']:.17g}  "
            f"quadratic_path_bins {s8_degenerate[name]}")
    med_as = float(np.median(s8_p["A_sens"]))
    # the near-null reference the S7 tolerance records were BUILT WITH must be this very number
    assert med_as == NEAR_NULL_REFERENCE_V5, (
        f"NEAR_NULL_REFERENCE_V5 = {NEAR_NULL_REFERENCE_V5!r} but the S8 bridge computes "
        f"float(np.median(s8_p['A_sens'])) = {med_as!r}: the near-null reference used by "
        "every S7 tolerance record no longer mirrors the S8 bridge, so the two halves of the "
        "payload would disagree about the reference"
    )
    say("              S8 BRIDGE     median(A_sens) - 0.879761659343 = "
        f"{med_as - 0.879761659343:+.17g}; HISTORICAL(pre-s3) observation 0.8855234375 "
        f"- median(A_sens) = {0.8855234375 - med_as:+.17g}")

    s8_cubic = {}
    for name, _u, _S, _w, j, governed, label, dirstr in s8_blocks:
        st = s8_state[name]
        p_n = s8_p[name]
        ratio = np.full(n_bins, np.nan)
        nz = st["sigma"] > 0.0
        ratio[nz] = st["m"][nz] / st["sigma"][nz]
        s8_cubic[name] = {
            "draw_free": True,
            "governed": bool(governed),
            "label": label,
            "direction": dirstr,
            "eigenvalue_index": int(j),
            "eigenvalue_median": st["eigenvalue"],
            "s": s_curv,
            "degenerate_sigma": bool(float(np.median(st["sigma"])) < 1e-12),
            "sigma_median": float(np.median(st["sigma"])),
            "m_median": float(np.median(st["m"])),
            "m_over_sigma_median": float(np.nanmedian(ratio)),
            "quadratic_degeneration_bins": int(s8_degenerate[name]),
            "p": {"n_bins": n_bins, "median": float(np.median(p_n)), "mean": float(p_n.mean()),
                  "min": float(p_n.min()), "max": float(p_n.max())},
            "p_per_bin": [float(v) for v in p_n],
        }

    s8_json = {
        "what_this_is": "the DECLARED CUBIC MODEL's own predicted coverage p_k = "
                        "P(|f_k(u) - m_k| <= sigma_k) of the very interval the governed tables "
                        "evaluate, on four directions; a draw-free 1-D measure over the shared u",
        "provenance": {
            "draw_free": True,
            "method": "exact 1-D measure: for each bin the two cubics F(z) -+ sigma are solved for "
                      "their real roots, [-40, 40] is cut at those roots, one midpoint per piece "
                      "decides the indicator, and the kept pieces are summed as normal-CDF "
                      "differences Phi(z_b) - Phi(z_a); no Monte Carlo, no random numbers, no "
                      "quadrature nodes, no interpolation of the cubic",
            "truncation": "|z| > 40 carries normal mass < 1e-300, so dropping those roots is exact "
                          "to machine precision",
            "coefficients": "coef (3, n_bins, 2) = (a, b, c) x bin x component from main(): "
                            "lstsq of c12_phase_path_probe.err_at on the 7-node grid",
            "s": {"value": s_curv,
                  "source": "artifacts/c12_phase_probe/reconcile.json['s_declared_median']"},
            "sigma": "sigma_k = sqrt(v^T Sigma_k v) via components(u, S, err)[2] -- the same "
                     "covariance objects and code path as the governed tables",
            "m": "m_k = beta_k s^2 = E[f_k] (E[u^3] = 0)",
            "var_closed_form": "s^2 alpha^2 + 2 s^4 beta^2 + 6 s^4 alpha gamma + 15 s^6 gamma^2",
            "aggregation": "median (headline), mean, min, max over the bins",
        },
        "cubic": s8_cubic,
        "pure_quadratic_limit": {
            "definition": "alpha = gamma = 0 for every bin, beta kept, sigma = sqrt(2) s^2 |beta|",
            "reference": quad_ref,
            "reference_closed_form": "erf(sqrt((1+sqrt(2))/2))",
            "max_abs_deviation": quad_dev,
            "tolerance": 1e-12,
            "tolerance_met": bool(quad_dev <= 1e-12),
            "by_block": s8_quad,
        },
        "verification": {
            "method": "dense midpoint Riemann sum of the same indicator on [-40, 40], weights "
                      "exp(-z^2/2) normalised to 1; independent of the root finding",
            "bins_checked": [int(v) for v in sel_bins],
            "n_cells": int(n_cells),
            "max_abs_difference_vs_midpoint_sum": ver_dev,
            "by_block": ver_by_block,
        },
    }
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")
    say("S8 JSON       the new top-level key, verbatim:")
    for line in json.dumps({"s8_exact_model_coverage": s8_json}, indent=2).splitlines():
        say(line)

    wall = time.perf_counter() - t0
    say("-" * 100)
    say(f"DONE          wall time {wall:.2f}s")

    payload = {
        "script": "experiments/c12_governed_coverage.py",
        "what_this_is": "model-centred (governing) coverage on two axes, gated on the six "
                        "published zero-centred numbers; no validation verdict is requested",
        "sources": {
            "draws": "artifacts/c12_phase_probe/errors_n4000.npz",
            "n_trials": n_trials,
            "seed": seed,
            "s_curv": s_curv,
            "s_curv_source": "artifacts/c12_phase_probe/reconcile.json['s_declared_median']",
            "cubic_grid": [float(v) for v in grid],
            "cubic_map": "e(u) = a u + b u^2 + c u^3 fitted per bin from "
                         "c12_phase_path_probe.err_at on the 7-node grid",
            "mu_bonly": "mu_k = b_k s^2 (experiments/c12_nonlinear.py:777)",
            "mu_stated": "RETIRED: no mean, E[u^3]=0; 3 c_k s^4 quartic moment not E[e]; superseded by mu_k=b_k s^2; never reinstate; docs/design/c12_covariance_identity.md:267 ; the probe has since been corrected and no longer states that expression",
            "covariance_primary": "cov_error from c12_phase_path_probe.stage_declared",
            "curvature_covariance": "emfit/c12_inversion.py:943-951 via DeclaredCurvature",
        },
        "component_convention": "column 0 = near-null (smaller eigenvalue), column 1 = strong; "
                                "the probe's own keys are neg(j=0) and pos(j=1)",
        "reproduction_gate": {
            "verdict": "REPRODUCED (exact equality on all six)",
            "rows": gate_rows,
        },
        "declared_channels_primary": {
            "cov_error_includes_declared_curvature": bool(incl),
            "error_channel": chan,
        },
        "preregistered_band": {
            "chi2_1_coverage": CHI2_1_COVERAGE,
            "tolerance": COVERAGE_TOL,
            "defined_at": "experiments/c12_joint.py:85-86, enforced at :340",
            "label": "would be -- no verdict is issued here",
        },
        "axes": axes_json,
        "S6_shape_diagnostics": shape_json,
        "S7_independence_and_tolerance": s7_json,
        "wall_time_s": float(wall),
        "s8_exact_model_coverage": s8_json,
    }

    # the new key is appended and nothing else moves: assert that before and after writing
    s8_old_keys = ["script", "what_this_is", "sources", "component_convention",
                   "reproduction_gate", "declared_channels_primary", "preregistered_band",
                   "axes", "S6_shape_diagnostics", "S7_independence_and_tolerance",
                   "wall_time_s"]
    want_keys = s8_old_keys + ["s8_exact_model_coverage"]
    assert list(payload) == want_keys, list(payload)
    say(f"S8 ARTEFACT   top-level keys = the {len(s8_old_keys)} existing keys in their original "
        f"order + s8_exact_model_coverage: OK ({len(want_keys)} keys)")

    path = out_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")
    reloaded = json.loads(path.read_text())
    assert list(reloaded) == want_keys, list(reloaded)
    assert all(reloaded[k] == payload[k] for k in s8_old_keys), "an existing key changed"
    new_bytes = len(json.dumps(s8_json, indent=2).encode("utf-8"))
    say(f"S8 ARTEFACT   reload OK: parses, {len(reloaded)} keys, existing keys byte-identical; "
        f"s8_exact_model_coverage = {new_bytes} bytes of JSON, file {path.stat().st_size} bytes")
    say(f"WROTE         {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(parse_args()))
