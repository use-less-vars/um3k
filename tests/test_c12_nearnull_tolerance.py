"""Gate C12 software tests: the near-null acceptance TOLERANCE, not a verdict.

Seven arms.  Arms 1 and 2 pin the arithmetic of the worst-case standard error and of the
band built from it.  Arm 3 pins the variance identity that the whole bound rests on, on a
LITERAL dataset, so it cannot flake.  Arm 4 is the structural arm: the tolerance module
must be unable to see the observation, which is what makes the tolerance independent of
the record instead of fitted to it.  Arms 5 and 6 pin the two numbers the design decision
turns on -- the admissible band CONTAINS the recorded coverage, and the inadmissible
independence width EXCLUDES it.

NO PASS/FAIL VERDICT IS ASSERTED ANYWHERE, and none may be added: passing this file says
the tolerance is computed as documented, never that the declared model is calibrated.  The
gate stays OPEN.  See ``docs/design/c12_nearnull_tolerance.md`` and
``docs/design/c12_known_limitations.md``.

CONVENTIONS (constants restated here so the test does not lean on the implementation for
its own definitions; provenance in each comment)
-------------------------------------------------
    P_PRIMARY   = 0.8797710515240392     S8 exact cubic median over 32 bins
    P_LIMITING  = 0.8797616593431027     pure-quadratic limiting check, never the primary
    OBSERVED    = 0.8855234375           near-null coverage of the curvature pairing
    N_DRAWS     = 4000                   seed 20240117, per-draw block perturbations
    N_BINS      = 32                     bins per draw, dependent within a draw

NO MONTE CARLO, NO FITTED COEFFICIENT: arms 1-6 are closed-form comparisons over the
module's own functions. Arm 7 is the end-to-end arm: it reads the governed record and runs
``experiments/c12_nearnull_band_check.py``, so it is the only arm that touches the filesystem.
"""

import inspect
import json
import math
import pathlib
import subprocess
import sys

import pytest

import emfit.c12_nearnull_tolerance as tol

#: The declared model's exact prediction for the curvature pairing (S8, exact cubic median).
P_PRIMARY = 0.8797710515240392
#: The pure-quadratic limiting prediction.  A CHECK on the exact-prediction machinery only.
P_LIMITING = 0.8797616593431027
#: The recorded near-null coverage, a SENSITIVITY number, never a gate result.
OBSERVED = 0.8855234375
#: Draws in the record: independent of one another, each carrying one perturbation.
N_DRAWS = 4000
#: Bins per draw: dependent within a draw, all perturbed together.
N_BINS = 32

#: Parameter names that would let a "pure" function see the record.
_PATH_LIKE_NAMES = frozenset(
    {"path", "paths", "file", "files", "filename", "filepath", "pathlike", "source_path"}
)

#: Paths for arm 7 only, resolved from this file so the arm runs from any working directory
#: (``parents[1]`` is the repo root because this file lives in ``tests/``).
REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
COVERAGE_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage.json"
BAND_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "nearnull_band.json"
BAND_SCRIPT = REPO_ROOT / "experiments" / "c12_nearnull_band_check.py"


def test_1_worst_case_se_is_the_closed_form_sqrt_p_one_minus_p_over_n():
    """Arm 1: ``worst_case_se`` is ``sqrt(p (1 - p) / n_draws)`` and nothing else."""
    expected = math.sqrt(P_PRIMARY * (1.0 - P_PRIMARY) / N_DRAWS)
    assert math.isclose(tol.worst_case_se(P_PRIMARY, N_DRAWS), expected, rel_tol=1e-15)


def test_2_se_scales_as_inverse_sqrt_n_and_the_band_is_symmetric():
    """Arm 2: quadrupling the draws halves the SE; the band is symmetric and linear in k."""
    se_1x = tol.worst_case_se(P_PRIMARY, N_DRAWS)
    se_4x = tol.worst_case_se(P_PRIMARY, 4 * N_DRAWS)
    # sqrt(4N)/sqrt(N) = 2, so the SE falls by sqrt(2) when the draws quadruple.
    assert math.isclose(se_1x / se_4x, 2.0, rel_tol=1e-12)

    lo, hi, halfwidth = tol.near_null_band(P_PRIMARY, N_DRAWS, k=2.0)
    assert math.isclose(lo + hi, 2.0 * P_PRIMARY, rel_tol=1e-15)
    assert math.isclose(P_PRIMARY - lo, hi - P_PRIMARY, rel_tol=1e-15)
    # Linear in k by construction: k = 2 is exactly twice k = 1.
    assert math.isclose(
        halfwidth, 2.0 * tol.near_null_band(P_PRIMARY, N_DRAWS, k=1.0)[2], rel_tol=1e-15
    )


def test_3_the_bound_is_an_algebraic_identity_on_a_literal_dataset():
    """Arm 3: ``Var(Y) == p (1 - p)`` for a [0, 1] draw fraction, with NO randomness.

    The dataset is a LITERAL, not a draw from a generator: nine fully-inside draws and
    three fully-outside draws, so the per-draw fraction is 0 or 1 and the population
    variance IS ``p (1 - p)``.  Every quantity below is dyadic, so the identity holds
    bitwise and the arm cannot flake -- there is no seed to fix and no margin to tune.
    """
    draws = (1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0)
    p_empirical = sum(draws) / len(draws)
    assert p_empirical == 0.75

    # Var(Y) and p(1 - p) are the SAME number here, exactly, not approximately.
    variance_population = sum((y - p_empirical) ** 2 for y in draws) / len(draws)
    assert variance_population == p_empirical * (1.0 - p_empirical)

    # The bound is a statement about Var(Y), so the empirical side uses ddof=0.  The record's
    # own sd(Y) uses ddof=1, which can exceed the bound on a finite sample; that is why the
    # bound is an envelope and never quoted as an estimate of that number.
    empirical_se = math.sqrt(variance_population / len(draws))
    assert tol.worst_case_se(p_empirical, len(draws)) >= empirical_se


def test_4_the_module_cannot_see_the_record():
    """Arm 4: no I/O, no record reference, no path-like parameter -- the tolerance is prior.

    This is the structural half of "fixed independently of the measured coverage": a module
    that cannot read the observation cannot have been fitted to it, whatever its arithmetic.
    """
    source = pathlib.Path(inspect.getsourcefile(tol)).read_text(encoding="utf-8")
    for forbidden in ("open(", "np.load", "json.load", "Path(", "artifacts"):
        assert forbidden not in source, f"tolerance module references {forbidden!r}"

    public_functions = [
        obj
        for name, obj in vars(tol).items()
        if not name.startswith("_")
        and inspect.isfunction(obj)
        and obj.__module__ == tol.__name__
    ]
    assert len(public_functions) == len(tol.__all__)
    for function in public_functions:
        for parameter in inspect.signature(function).parameters.values():
            assert parameter.name not in _PATH_LIKE_NAMES
            assert "Path" not in str(parameter.annotation)
            assert "str" not in str(parameter.annotation)


def test_5_the_admissible_band_contains_the_recorded_coverage():
    """Arm 5: regression pin -- the k = 2 worst-case band contains 0.8855234375.

    NON-REJECTION ONLY: being inside the band is not a pass and certifies no curvature.
    """
    lo, hi, _ = tol.near_null_band(P_PRIMARY, N_DRAWS, k=2.0)
    assert lo <= OBSERVED <= hi

    z = tol.recorded_z(OBSERVED, P_PRIMARY, N_DRAWS)
    assert 1.0 <= z <= 1.25

    # The pure-quadratic limiting prediction also contains the observation.  It is a check on
    # the exact-prediction machinery, never this record's primary reference.
    lo_lim, hi_lim, _ = tol.near_null_band(P_LIMITING, N_DRAWS, k=2.0)
    assert lo_lim <= OBSERVED <= hi_lim


def test_6_the_independence_width_excludes_the_recorded_coverage():
    """Arm 6: the naive binomial width is INADMISSIBLE here, and it decides the other way.

    The 32 bins of one draw share one perturbation, so the 128000 indicators are not
    independent trials and the width built on that fiction is roughly sqrt(32) times too
    small.  It does not merely shift the reading, it excludes the observation, which is why
    admissibility is not a matter of taste.
    """
    halfwidth = tol.independence_halfwidth(P_PRIMARY, N_DRAWS, N_BINS, k=2.0)
    assert halfwidth < 2.0 * tol.worst_case_se(P_PRIMARY, N_DRAWS)
    assert OBSERVED > P_PRIMARY + halfwidth


def _strip_stamps(payload):
    """Drop top-level keys naming a time or a stamp, so a re-run compares on content alone.

    The emitted payload has no such key today, so this is normally the whole payload.
    """
    return {k: v for k, v in payload.items() if "time" not in k and "stamp" not in k}


def test_7_band_check_script_against_governed_record(tmp_path):
    """Arm 7: the check script runs clean, twice, against the governed record it declares.

    The only arm that touches the filesystem: an INTEGRATION arm, asserting agreement with the
    record and never a threshold.  A clean checkout skips -- no record, no arm.
    """
    if not COVERAGE_JSON.is_file():
        pytest.skip(f"governed record absent: {COVERAGE_JSON.relative_to(REPO_ROOT)}")
    if not BAND_JSON.is_file() and not BAND_SCRIPT.is_file():
        pytest.skip("neither the emitted band nor the check script is present")

    # Both destinations are redirected into tmp_path, so the arm can never mutate repo state.
    out_json = tmp_path / "nearnull_band.json"
    check_log = tmp_path / "check.log"

    def run():
        cmd = [
            sys.executable,
            str(BAND_SCRIPT),
            "--out",
            str(out_json),
            "--log",
            str(check_log),
        ]
        return subprocess.run(
            cmd, cwd=REPO_ROOT, capture_output=True, text=True, check=False, timeout=180
        )

    first = run()
    assert first.returncode == 0, (
        f"exit {first.returncode}\nSTDOUT:\n{first.stdout}\nSTDERR:\n{first.stderr}"
    )
    # NO VERDICT IS ISSUED BY DESIGN: the script prints a band and says the gate stays OPEN, so a
    # stray verdict word would be a real defect brought in by an edit, not a stricter reading.
    combined = first.stdout + first.stderr
    assert "PASS" not in combined
    assert "FAIL" not in combined

    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["verdict"] == "none -- proposal only; gate OPEN, no threshold installed"
    assert payload["status"] == "PROPOSED, awaiting theory review"
    assert payload["generated_by"] == "experiments/c12_nearnull_band_check.py"
    # Nested under cross_checks; being inside is a NON-REJECTION, never a certificate.
    assert payload["cross_checks"]["inside_band"] is True

    # The log is APPEND-ONLY, so a re-run must tolerate itself: same JSON, one more log record.
    # No payload key carries a time or a stamp today; one added later is dropped, not chased.
    again = run()
    assert again.returncode == 0, f"re-run exit {again.returncode}\nSTDERR:\n{again.stderr}"
    assert _strip_stamps(json.loads(out_json.read_text(encoding="utf-8"))) == _strip_stamps(
        payload
    )

    # The deep link: the emitted observation IS the record's, read at the key path the artefact
    # itself declares, so the check cannot silently disagree with the record it consumes.
    node = json.loads(COVERAGE_JSON.read_text(encoding="utf-8"))
    for key in payload["key_paths"]["observed"].split("."):
        node = node[key]
    assert payload["observed"] == node
