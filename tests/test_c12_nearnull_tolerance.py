"""Gate C12 software tests: the near-null acceptance TOLERANCE, not a verdict.

Eleven arms.  Arms 1 and 2 pin the arithmetic of the worst-case standard error and of the
band built from it.  Arm 3 pins the variance identity that the whole bound rests on, on a
LITERAL dataset, so it cannot flake.  Arm 4 is the structural arm: the tolerance module
must be unable to see the observation, which is what makes the tolerance independent of
the record instead of fitted to it.  Arms 5 and 6 pin the two numbers the design decision
turns on -- the admissible band CONTAINS the recorded coverage, and the inadmissible
independence width EXCLUDES it.

Arms 8-11 were added when the CANONICAL ARTEFACT was repointed, repointed again by the
MEAN-LAW FIX, and repointed a THIRD time by ruling R3 (all three band branches stored):
``coverage.json`` no longer holds the superseded s^4 bytes (``0cd75e9a...``), nor the pre-fix
s^3 bytes (``e46e1594...``), nor the mean-fix bytes (``c3d34c2e...``) but the R3 bytes
(``a2309713...``, byte-identical to ``coverage_v4_all_branches.json``).  Arm 8 pins the
superseded s^4 copy as the historical record, arm 9 pins the canonical name as the CURRENT
bytes and ASSERTS that the mean-fix bytes survive unchanged under the v3 name and the pre-fix
bytes under the v2 name, arm 10 pins the FROZEN band artefact (NOT re-derived) and shows BOTH
observations inside it, arm 11 bounds the sensitivity of the tolerance to the movement of
``p_primary`` between the versions, and arm 12 pins that EVERY block's record stores the band
of all THREE branches, not the strong branch alone.  Each repointing changed the constants
this file pins; each superseded value is marked below.

NO PASS/FAIL VERDICT IS ASSERTED ANYWHERE, and none may be added: passing this file says
the tolerance is computed as documented, never that the declared model is calibrated.  The
gate stays OPEN.  See ``docs/design/c12_nearnull_tolerance.md`` and
``docs/design/c12_known_limitations.md``.

CONVENTIONS (constants restated here so the test does not lean on the implementation for
its own definitions; provenance in each comment)
-------------------------------------------------
    P_PRIMARY            = 0.8797735417416143   S8 cubic median, CURRENT canonical (s^3)
    P_PRIMARY_HISTORICAL = 0.8797710515240392   same quantity, SUPERSEDED bytes (s^4)
    P_LIMITING           = 0.8797616593431027   pure-quadratic check, never the primary
    OBSERVED             = 0.8853046875         near-null coverage, CURRENT canonical (s^3)
    OBSERVED_HISTORICAL  = 0.8855234375         near-null coverage, SUPERSEDED bytes (s^4)
    N_DRAWS     = 4000                   seed 20240117, per-draw block perturbations
    N_BINS      = 32                     bins per draw, dependent within a draw

NO MONTE CARLO, NO FITTED COEFFICIENT: arms 1-6 are closed-form comparisons over the
module's own functions. Arms 7-11 are the artefact arms: they read the governed records (and
arm 7 also runs ``experiments/c12_nearnull_band_check.py``), so they are the only arms that
touch the filesystem.
"""

import hashlib
import inspect
import json
import math
import pathlib
import subprocess
import sys

import pytest

import emfit.c12_nearnull_tolerance as tol

#: The declared model's exact prediction for the curvature pairing (S8, exact cubic median) in
#: the CURRENT canonical artefact (s^3 curvature cross term).  WAS 0.8797710515240392 before the
#: repointing; that superseded value is kept below as P_PRIMARY_HISTORICAL.
P_PRIMARY = 0.8797735417416143
#: The same quantity in the SUPERSEDED s^4 bytes: a historical record, not the live reference.
P_PRIMARY_HISTORICAL = 0.8797710515240392
#: The pure-quadratic limiting prediction (``scaled_chi2_one_dof``).  A CHECK on the
#: exact-prediction machinery only; it was NEVER the primary reference.
P_LIMITING = 0.8797616593431027
#: The recorded near-null coverage in the CURRENT canonical artefact: a SENSITIVITY number, never
#: a gate result.  WAS 0.8855234375 before the repointing.
OBSERVED = 0.8853046875
#: The recorded near-null coverage in the SUPERSEDED s^4 bytes.
OBSERVED_HISTORICAL = 0.8855234375
#: ``P_PRIMARY - P_PRIMARY_HISTORICAL``, measured: the movement the repointing introduced.
P_PRIMARY_MOVEMENT = 2.490217575035203e-06
#: Draws in the record: independent of one another, each carrying one perturbation.
N_DRAWS = 4000
#: Bins per draw: dependent within a draw, all perturbed together.
N_BINS = 32

#: The band vocabulary, restated here for the same reason as the constants above: the test does
#: not lean on the implementation for its own definitions.  v5 widened it from two literals to
#: five, because "the preregistered band would say X" is answerable only for the branch the
#: preregistration names (the strong one) -- the near-null branch is NOT_APPLICABLE, the pooled
#: component has NO_REFERENCE, and a cell whose sd(Y) has collapsed is DEGENERATE.  Membership is
#: asserted, never a particular literal: the canonical artefact this file pins is still the v4
#: one, whose values (PASS / FAIL) are a SUBSET of this set.
BAND_OUTCOME_VOCABULARY = frozenset(
    {"PASS", "FAIL", "DEGENERATE", "NOT_APPLICABLE", "NO_REFERENCE"}
)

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

#: The artefact copies the repointing separates.  The v2 name no longer means "the bytes the
#: canonical name replaced": it now holds the PRESERVED PRE-FIX content, untouched by the mean-law
#: fix and kept as the historical record.
COVERAGE_V2_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage_v2_curvature_s3.json"
#: The FROZEN mean-law-fix record.  It WAS the companion of the canonical bytes; since ruling R3
#: it is the historical record only, and its bytes are pinned (arm 9) so a rewrite cannot hide.
COVERAGE_V3_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage_v3_mean_bonly.json"
#: The byte-identical companion of the CURRENT (R3) canonical bytes, written beside ``coverage.json``
#: so that a regeneration cannot destroy the pinned copy the way it did the previous one.
COVERAGE_V4_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage_v4_all_branches.json"
SUPERSEDED_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage_v1_curvature_s4_superseded.json"

#: sha256 of the governed bytes, pinned so that a silent rewrite fails an arm instead of a reader.
SHA_CANONICAL = "a230971340047080935fba396199da0a5a77de670fcf25b486395cdc810a32f6"
#: The mean-law-fix digest, SUPERSEDED as the canonical bytes by ruling R3.  The bytes survive
#: unchanged as ``coverage_v3_mean_bonly.json`` and arm 9 pins them there.
SHA_MEAN_FIX = "c3d34c2ec3dd2a767bfa0ae19a4ce3ae26b1b3108224c1e56d4402c5b7eeb78e"
#: The PRE-FIX canonical digest.  The bytes it names are not gone: they survive unchanged as
#: ``coverage_v2_curvature_s3.json``, and arm 9 pins them there, so the preservation is proven.
SHA_PRE_MEAN_FIX = "e46e1594f0130585d7f4aab3889417fb48284ccdfb2c693cd5e2551aaeae0a81"
SHA_SUPERSEDED = "0cd75e9afce5f639195493a55e46c034c4a32e05b0641b13926eac6584dba67b"
SHA_BAND = "e99fdec166cec1352a300b079972a5c05ef44b73399214c38419193de38dad76"

#: The FROZEN k = 2 band endpoints, as emitted from the superseded ``p_primary``.  They were NOT
#: re-derived when the artefact was repointed: the band is the pre-declared artefact.
BAND_LO = 0.8694864052771173
BAND_HI = 0.8900556977709612

#: The two key paths the artefacts declare, restated here rather than imported from the emitter.
P_PRIMARY_KEY = "s8_exact_model_coverage.cubic.A_sens.p.median"
OBSERVED_KEY = (
    "S7_independence_and_tolerance.tolerance."
    "AXIS-A-SENS / Sigma=cov_err+curvature.near-null(j=0).coverage"
)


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
    """Arm 5: regression pin -- the k = 2 worst-case band contains the recorded 0.8853046875.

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


# ----------------------------------------------------------------------
# arms 8-11: the canonical repointing, the frozen band, and its sensitivity
# ----------------------------------------------------------------------
def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _at(node, dotted):
    """Walk a dotted key path, exactly as the emitting script renders it."""
    for key in dotted.split("."):
        node = node[key]
    return node


def test_8_the_superseded_artefact_still_holds_the_historical_record():
    """Arm 8: the s^4 bytes are preserved verbatim and still yield the historical numbers.

    The repointing replaced the BYTES UNDER THE CANONICAL NAME; it did not rewrite history.  The
    superseded copy is pinned by sha256 and by the two numbers the earlier documents quote, so
    every historical figure in ``docs/design/`` stays reproducible from the repository.
    """
    if not SUPERSEDED_JSON.is_file():
        pytest.skip(f"superseded copy absent: {SUPERSEDED_JSON.relative_to(REPO_ROOT)}")
    raw = SUPERSEDED_JSON.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA_SUPERSEDED

    record = json.loads(raw.decode("utf-8"))
    assert _at(record, P_PRIMARY_KEY) == P_PRIMARY_HISTORICAL
    assert _at(record, OBSERVED_KEY) == OBSERVED_HISTORICAL
    # The historical pair is NOT the live pair: the copy is a distinct record, not an alias.
    assert _at(record, P_PRIMARY_KEY) != P_PRIMARY
    assert _at(record, OBSERVED_KEY) != OBSERVED


def test_9_the_canonical_artefact_is_the_current_record():
    """Arm 9: ``coverage.json`` IS the CURRENT bytes, and yields the current canonical numbers.

    Repointed, not merged, and repointed by the mean-law fix and again by ruling R3: the canonical
    name now carries the R3 bytes, byte-identical to ``coverage_v4_all_branches.json``.  Neither
    earlier record is lost -- the mean-fix bytes are preserved unchanged under the v3 name and the
    pre-fix bytes under the v2 name, and BOTH preservations are ASSERTED here rather than assumed.
    Nothing below asserts that the records agree; they do not, and the last assertion is the
    measured size of the disagreement.
    """
    if not COVERAGE_JSON.is_file():
        pytest.skip(f"canonical record absent: {COVERAGE_JSON.relative_to(REPO_ROOT)}")
    raw = COVERAGE_JSON.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA_CANONICAL
    assert COVERAGE_V4_JSON.is_file(), f"pinned companion copy missing: {COVERAGE_V4_JSON.relative_to(REPO_ROOT)}"
    assert raw == COVERAGE_V4_JSON.read_bytes()

    # SUPERSEDED records survive unchanged under their own names: repointing did not rewrite history.
    # Plain asserts with NO is_file() guard on purpose -- a missing copy must FAIL this arm, not skip
    # it, or the preservation would be asserted only while it happens to hold.
    v3_raw = COVERAGE_V3_JSON.read_bytes()
    assert len(v3_raw) == 56468
    assert hashlib.sha256(v3_raw).hexdigest() == SHA_MEAN_FIX

    # The PRE-FIX canonical bytes still exist under the v2 name, unchanged.
    v2_raw = COVERAGE_V2_JSON.read_bytes()
    assert len(v2_raw) == 58734
    assert hashlib.sha256(v2_raw).hexdigest() == SHA_PRE_MEAN_FIX

    record = json.loads(raw.decode("utf-8"))
    assert _at(record, P_PRIMARY_KEY) == P_PRIMARY
    assert _at(record, OBSERVED_KEY) == OBSERVED
    # p_primary is NOT invariant across the repointing (rel 2.83e-06): reported, not assumed.
    assert P_PRIMARY != P_PRIMARY_HISTORICAL
    assert math.isclose(
        (P_PRIMARY - P_PRIMARY_HISTORICAL) / P_PRIMARY_HISTORICAL, 2.8305291140477576e-06, rel_tol=1e-12
    )


def test_12_every_block_stores_the_band_of_all_three_branches():
    """Arm 12: no branch's band is dropped from the artefact (ruling R3).

    The printed row has always shown all three branches; the artefact stored only the STRONG
    branch, so a reader of the record could not see the two diagnostic comparisons at all.  This
    arm walks EVERY block of EVERY axis and requires all three labelled keys, each holding exactly
    one of the five literals of ``BAND_OUTCOME_VOCABULARY``, and then counts the band leaves so
    that a regression to strong-only fails here (27 expected = 3 axes x 3 blocks x 3 branches)
    instead of passing silently.

    NO branch is asserted to be ``"PASS"``: the preregistration names the strong branch alone, so
    the near-null leaf is NOT_APPLICABLE and the pooled leaf NO_REFERENCE under v5, and even the
    strong leaf legitimately reads ``"FAIL"`` if it leaves the band.  The counts are unchanged by
    v5: the vocabulary widened, the leaves did not move.
    """
    if not COVERAGE_JSON.is_file():
        pytest.skip(f"canonical record absent: {COVERAGE_JSON.relative_to(REPO_ROOT)}")
    record = json.loads(COVERAGE_JSON.read_bytes().decode("utf-8"))

    labels = {
        "strong": "would_be_preregistered_band[branch=strong]",
        "near_null": "diagnostic_band_would_be[branch=near_null]",
        "pooled": "diagnostic_band_would_be[branch=pooled]",
    }

    axes = _at(record, "axes")
    assert len(axes) == 3, f"expected 3 axes, found {sorted(axes)}"
    for axis_name, axis in axes.items():
        # A coverage block is exactly a stored ``stats_record`` triple, so ``pooled_diagnostic``
        # is the discriminator.  An axis also carries dict-valued NON-blocks -- ``half_width_median``
        # (``near_null``/``strong`` only) and ``empirical_mean_minus_prediction[...]`` (residual
        # norms) -- and counting every dict child would pick those up and wrongly demand a band
        # from them.
        blocks = [
            name for name, value in axis.items() if isinstance(value, dict) and "pooled_diagnostic" in value
        ]
        assert len(blocks) == 3, f"{axis_name}: expected 3 coverage blocks, found {sorted(blocks)}"
        for block_name in blocks:
            block = axis[block_name]
            for branch, label in labels.items():
                assert label in block, (
                    f"{axis_name}/{block_name}: {branch} band missing ({label!r}); "
                    "the record stores the strong branch alone"
                )
                value = block[label]
                assert value in BAND_OUTCOME_VOCABULARY, (
                    f"{axis_name}/{block_name}: {label}={value!r} is not one of "
                    f"{sorted(BAND_OUTCOME_VOCABULARY)}"
                )

    def _count_band_leaves(node):
        total = 0
        if isinstance(node, dict):
            for key, value in node.items():
                if "[branch=" in key and (
                    "would_be_preregistered_band" in key or "diagnostic_band_would_be" in key
                ):
                    assert value in BAND_OUTCOME_VOCABULARY, (
                        f"{key}={value!r} is not one of {sorted(BAND_OUTCOME_VOCABULARY)}"
                    )
                    total += 1
                else:
                    total += _count_band_leaves(value)
        elif isinstance(node, list):
            for item in node:
                total += _count_band_leaves(item)
        return total

    assert _count_band_leaves(record) == 27, (
        "expected 27 band leaves (3 axes x 3 blocks x 3 branches), found "
        f"{_count_band_leaves(record)}"
    )


def test_10_the_frozen_band_is_not_rederived_and_contains_both_observations():
    """Arm 10: the band predates the repointing, was NOT regenerated, and both values fit.

    The band file still names the SUPERSEDED artefact in ``source_artefact.sha256`` and still
    carries the SUPERSEDED ``p_primary``; its endpoints are exactly ``near_null_band`` on THAT
    p_primary and NOT what the current canonical p_primary would produce.  The same unchanged
    band is then applied to both observations.  Inside is a NON-REJECTION for each; nothing is
    certified either way.
    """
    if not BAND_JSON.is_file():
        pytest.skip(f"frozen band absent: {BAND_JSON.relative_to(REPO_ROOT)}")
    raw = BAND_JSON.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA_BAND
    band = _load(BAND_JSON)

    # Still the artefact of the superseded bytes, NOT of the current canonical record.
    assert band["p_primary"] == P_PRIMARY_HISTORICAL
    assert band["source_artefact"]["sha256"] == SHA_SUPERSEDED
    assert band["n_draws"] == N_DRAWS
    assert band["k"] == 2.0

    # The frozen endpoints are the formula on the band's OWN p_primary, exactly ...
    assert [band["band_lo"], band["band_hi"]] == [BAND_LO, BAND_HI]
    lo, hi, _ = tol.near_null_band(band["p_primary"], band["n_draws"], k=band["k"])
    assert [lo, hi] == [BAND_LO, BAND_HI]

    # ... and they are NOT what the current canonical p_primary produces, at either endpoint, so
    # a reader cannot mistake this file for one regenerated after the repointing.
    lo_now, hi_now, _ = tol.near_null_band(P_PRIMARY, N_DRAWS, k=2.0)
    assert [lo_now, hi_now] != [BAND_LO, BAND_HI]
    assert lo_now != lo and hi_now != hi

    # ONE frozen band, TWO observations, both inside it.
    for observed in (OBSERVED_HISTORICAL, OBSERVED):
        assert BAND_LO <= observed <= BAND_HI

    # The same band, read in worst-case standard errors: history, then now.
    assert math.isclose(
        tol.recorded_z(OBSERVED_HISTORICAL, band["p_primary"], N_DRAWS),
        band["recorded_z"],
        rel_tol=1e-15,
    )
    assert math.isclose(
        tol.recorded_z(OBSERVED, band["p_primary"], N_DRAWS), 1.0760965118497758, rel_tol=1e-15
    )


def test_11_the_p_primary_movement_is_verdict_insensitive():
    """Arm 11: ``p_primary`` moved in the sixth significant digit; the tolerance cannot notice.

    The band was NOT re-chosen: the same frozen band is applied to the regenerated observation,
    and two bounds say why that is safe.  Both are stated as ABSOLUTE magnitudes, since the sign
    of a sensitivity is not the claim.

    * ON THE PARAMETER.  ``|dp| = 2.490217575035203e-06``, i.e. ``2.42e-04`` of the
      ``1.0285e-02`` half-width -- three orders of magnitude below the quantity it would have to
      disturb -- and below ``1e-05`` outright.
    * ON THE WIDTH.  The induced movement of the half-width is ``k |dSE/dp| |dp|`` with
      ``dSE/dp = (1 - 2p) / (2 N SE)`` for ``SE = sqrt(p (1 - p) / N)``, which is ``9.2e-08``:
      below ``1e-06``, and equal to the MEASURED difference of the two half-widths to first order.
    """
    delta_p = P_PRIMARY - P_PRIMARY_HISTORICAL
    assert math.isclose(delta_p, P_PRIMARY_MOVEMENT, rel_tol=1e-12, abs_tol=0.0)
    assert abs(delta_p) < 1e-5

    _, _, halfwidth_hist = tol.near_null_band(P_PRIMARY_HISTORICAL, N_DRAWS, k=2.0)
    # Three orders below the half-width: no verdict on a 1e-02 scale can turn on this movement.
    assert abs(delta_p) < 1e-3 * halfwidth_hist

    se_hist = tol.worst_case_se(P_PRIMARY_HISTORICAL, N_DRAWS)
    dse_dp = (1.0 - 2.0 * P_PRIMARY_HISTORICAL) / (2.0 * N_DRAWS * se_hist)
    induced = 2.0 * abs(dse_dp) * abs(delta_p)
    assert induced < 1e-6

    # The closed-form shift IS the measured one: first order is exact far below the bound above.
    _, _, halfwidth_now = tol.near_null_band(P_PRIMARY, N_DRAWS, k=2.0)
    measured = abs(halfwidth_now - halfwidth_hist)
    assert measured < 1e-6
    assert math.isclose(induced, measured, rel_tol=1e-6, abs_tol=1e-12)
