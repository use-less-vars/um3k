"""experiments/_patch_c12c.py -- the THIRD patch to experiments/c12_chain.py.

Three edits, each pre-registered here, each anchor asserted to occur EXACTLY ONCE before
anything is written (nothing is written if any assert fails):

 (a) BLINDNESS is split into the two claims one number was conflating.  The s = 1.00 row
     has no beta error, so its prediction error is pure round-off and
     (relative error / round-off) is O(1) THERE BY CONSTRUCTION; that row was driving the
     single min-over-all-rows statistic and falsifying a claim that held on every other
     row.  The row stays in the table.  Two verdicts replace the one:
     BLIND_BASELINE_AT_FLOOR and BLIND_PERTURBATIONS_RESOLVED.
 (b) LEG 1b shrinks to a pointer at experiments/c12_nonlinear.py (the systematic
     calibration moved there and became a nonlinear Monte Carlo).
 (c) WITHDRAWN block in the log header plus a 'withdrawn_results' key in the JSON: four
     numbers from an earlier revision are recorded as withdrawn, with the cause.  They are
     recorded, never deleted and never recomputed.

Idempotent: if the patch is already applied it says so and writes nothing.
"""

from __future__ import annotations

import pathlib
import sys

PATH = pathlib.Path(__file__).with_name("c12_chain.py")


def _index_once(text, anchor, label):
    count = text.count(anchor)
    assert count == 1, f"{label}: anchor occurs {count} times, expected exactly 1"
    return text.index(anchor)


def replace_once(text, old, new, label):
    i = _index_once(text, old, label)
    return text[:i] + new + text[i + len(old):]


def splice(text, start, end, new, label):
    """Replace text between the two markers (both kept, the span between them replaced)."""
    i = _index_once(text, start, label + " start")
    j = _index_once(text, end, label + " end")
    assert j > i, f"{label}: end marker precedes start marker"
    return text[: i + len(start)] + new + text[j:]


# ---------------------------------------------------------------------------
# (c) the withdrawn numbers, as a module constant (also printed in the header)
# ---------------------------------------------------------------------------

OLD_ANCHORS = "ANCHOR_COND2_MAX = {0.8: 1.131408, 1.0: 1.483957, 1.2: 2.382397}\n"

NEW_ANCHORS = OLD_ANCHORS + '''
# WITHDRAWN: four numbers from an earlier revision of this file.  They are RECORDED here
# (log header and JSON) and never recomputed, because a withdrawal that deletes its own
# evidence is not a withdrawal.  The cause is a denominator error: that revision divided
# the third-plane prediction error by a covariance built from ``cov_a_data`` ALONE.  The
# third trace row is the NOISELESS truth, so the prediction error is the noisy split's
# AND the supplier's 1 percent class systematic, which ``cov_a_data`` (SIGMA_V only) does
# not describe: the denominator was ~1.5e6 times too small.  Leg 2 below divides by
# ``cov_predicted`` straight from ``predict_third_plane``.
WITHDRAWN_RESULTS = {
    "status": "WITHDRAWN",
    "R": 2.9255e8,
    "coverage_horizon_delta": 2.08e-9,
    "third_plane_whitened_variance": 0.499215,
    "cause": (
        "the denominator was built from cov_a_data ALONE (~1.5e6 times too small): the "
        "third row is the noiseless truth, so the prediction error carries the "
        "supplier's 1 percent class systematic as well, and cov_a_data holds SIGMA_V "
        "only"
    ),
    "reason": (
        "these four numbers are NOT results of this file.  They came from a revision "
        "whose R and coverage horizon divided the third-plane prediction error by a "
        "cov_a_data-only covariance.  Superseded by leg 2, whose denominator is "
        "cov_predicted straight from predict_third_plane (no cov_v3).  Recorded here so "
        "the withdrawal stays visible; never deleted, never recomputed."
    ),
}
'''

# ---------------------------------------------------------------------------
# (a) the blindness verdict, split in two
# ---------------------------------------------------------------------------

OLD_BLIND_MIN = "LEG2_BLIND_MIN = 1.0e6\n"

NEW_BLIND_MIN = (
    "LEG2_BLIND_MIN = 1.0e6               # HISTORICAL: the single all-rows threshold\n"
    "LEG2_BLIND_MIN_PERTURBED = 1.0e14    # amended: min over the rows with |s-1| > 0\n"
    "LEG2_FLOOR_TOL = 100.0               # s = 1.00 row: rel err <= LEG2_FLOOR_TOL cond2 eps\n"
    "ANCHOR_FLOOR_REL_TOL = 1.0e-3        # s = 1.00 row: rel err == ANCHOR_THIRD_REL_ERR\n"
)

OLD_PRE_REG = (
    "  ``BLINDNESS`` = min over rows of (third-plane relative error / round-off residual), with\n"
    "  every residual also checked against ``100 cond2 eps`` and ``1e-12``.\n"
)

NEW_PRE_REG = (
    "  ``BLINDNESS`` -- AMENDED, and the amendment is stated before the run.  The original\n"
    "  statistic was min over rows of (third-plane relative error / round-off residual),\n"
    "  with every residual also checked against ``100 cond2 eps`` and ``1e-12``.  That ONE\n"
    "  number conflated two different claims, and the ``s = 1.00`` row -- which has NO beta\n"
    "  error, so its prediction error is pure round-off and its ratio is O(1) BY\n"
    "  CONSTRUCTION -- drove the minimum and falsified a claim that held on every other\n"
    "  row.  The row stays in the table; the verdict is SPLIT into the two claims:\n"
    "    BLIND_BASELINE_AT_FLOOR      -- the ``s = 1.00`` row: relative error at the\n"
    "      round-off floor, i.e. ``<= 100 cond2 eps`` AND equal to the arm's measured\n"
    "      ``ANCHOR_THIRD_REL_ERR`` within ``1e-3`` relative.\n"
    "    BLIND_PERTURBATIONS_RESOLVED -- every row with ``|s-1| > 0``: min of (relative\n"
    "      error / round-off residual) ``>= 1e14``, i.e. the residual stays at round-off\n"
    "      while the prediction error is resolved far above it.\n"
)

OLD_BLIND_BLOCK_START = "    # --- blindness\n"
OLD_BLIND_BLOCK_END = "    # --- linearity (defect 4)"

NEW_BLIND_BLOCK = """    # --- blindness (AMENDED: two claims, two verdicts, one table)
    # The s = 1.00 row carries NO beta error: its prediction error is pure round-off, so
    # (relative error / round-off) is O(1) there BY CONSTRUCTION and must not be read as a
    # blindness failure.  The row stays in the table above; the verdict is split.
    worst_roundoff = max(item["roundoff"] for item in rows)
    worst_bound = max(item["bound"] for item in rows)
    bound_ok = all(item["roundoff"] <= item["bound"] for item in rows)
    blind_all = min(item["blind"] for item in rows if math.isfinite(item["blind"]))

    eps = float(np.finfo(float).eps)
    baseline = by_scale[1.0]
    floor_ok = baseline["relative_error"] <= LEG2_FLOOR_TOL * baseline["cond2"] * eps
    anchor_ok = abs(baseline["relative_error"] - ANCHOR_THIRD_REL_ERR) <= (
        ANCHOR_FLOOR_REL_TOL * ANCHOR_THIRD_REL_ERR
    )
    baseline_ok = (
        worst_roundoff <= 1.0e-12 and bound_ok and floor_ok and anchor_ok
    )

    perturbed = [
        item["blind"]
        for item in rows
        if abs(item["scale"] - 1.0) > 0.0 and math.isfinite(item["blind"])
    ]
    blind_perturbed_min = min(perturbed)
    perturbed_ok = blind_perturbed_min >= LEG2_BLIND_MIN_PERTURBED
    blind_ok = baseline_ok and perturbed_ok

    _say(f"BLIND_MAX_RESIDUAL      {worst_roundoff:.4e}   bound 100*cond2*eps "
         f"{worst_bound:.4e}   {'within' if bound_ok else 'EXCEEDS'}")
    _say(f"BLIND_MIN_ERR_OVER_RO   {blind_all:.4e}   HISTORICAL single statistic over ALL "
         f"rows (the s = 1.00 floor row included): REPORTED, not a verdict, its O(1) "
         f"value is by construction")
    _say(f"BLIND_BASELINE_AT_FLOOR rel err(s=1.00) {baseline['relative_error']:.6e}   "
         f"bound {LEG2_FLOOR_TOL * baseline['cond2'] * eps:.6e} "
         f"{'within' if floor_ok else 'EXCEEDS'}   anchor {ANCHOR_THIRD_REL_ERR:.6e} "
         f"{'MATCH' if anchor_ok else 'MISMATCH'} (rel tol {ANCHOR_FLOOR_REL_TOL:.0e})")
    _say(f"BLIND_PERTURBED_MIN     {blind_perturbed_min:.4e}   min over the "
         f"{len(perturbed)} rows with |s-1| > 0   required >= "
         f"{LEG2_BLIND_MIN_PERTURBED:.1e}")
    _verdict("BLIND_BASELINE_AT_FLOOR", baseline_ok,
             f"rel err {baseline['relative_error']:.3e} <= bound "
             f"{LEG2_FLOOR_TOL * baseline['cond2'] * eps:.3e}, anchor "
             f"{'MATCH' if anchor_ok else 'MISMATCH'}")
    _verdict("BLIND_PERTURBATIONS_RESOLVED", perturbed_ok,
             f"err/roundoff >= {blind_perturbed_min:.3e} on {len(perturbed)} rows")

"""

OLD_RETURN_BLIND = '        "blind_min_err_over_roundoff": blind_min,\n'
NEW_RETURN_BLIND = (
    '        "blind_min_err_over_roundoff": blind_perturbed_min,\n'
    '        "blind_min_err_over_roundoff_all_rows": blind_all,\n'
    '        "blind_baseline_at_floor": bool(baseline_ok),\n'
    '        "blind_baseline_rel_err": baseline["relative_error"],\n'
    '        "blind_baseline_bound": LEG2_FLOOR_TOL * baseline["cond2"] * eps,\n'
    '        "blind_baseline_anchor_match": bool(anchor_ok),\n'
    '        "blind_perturbations_resolved": bool(perturbed_ok),\n'
    '        "blind_perturbed_min": blind_perturbed_min,\n'
    '        "blind_perturbed_rows": len(perturbed),\n'
)

# ---------------------------------------------------------------------------
# (c) the WITHDRAWN block in the log header
# ---------------------------------------------------------------------------

OLD_HEADER_TAIL = (
    '    _say("VERDICT_FLAG      never passed: no call below requests a validation verdict")\n'
    "    _say()\n"
)

NEW_HEADER_TAIL = (
    '    _say("VERDICT_FLAG      never passed: no call below requests a validation verdict")\n'
    '    _say()\n'
    '    _say("WITHDRAWN  four numbers from an earlier revision are NOT results of this file")\n'
    '    _say(f"  R                        {WITHDRAWN_RESULTS[\'R\']:.4e}")\n'
    '    _say(f"  COVERAGE_HORIZON_DELTA   "\n'
    '         f"{WITHDRAWN_RESULTS[\'coverage_horizon_delta\']:.2e}")\n'
    '    _say(f"  third-plane whitened variance  "\n'
    '         f"{WITHDRAWN_RESULTS[\'third_plane_whitened_variance\']:.6f}")\n'
    '    _say(f"  CAUSE  {WITHDRAWN_RESULTS[\'cause\']}")\n'
    '    _say("  superseded by leg 2, whose denominator is cov_predicted straight from")\n'
    '    _say("  predict_third_plane.  Recorded, never deleted, never recomputed.")\n'
    "    _say()\n"
)

# ---------------------------------------------------------------------------
# (b) LEG 1b -> a pointer
# ---------------------------------------------------------------------------

LEG1B_START = "\n\ndef _leg1b_systematic(supply, bins):\n"
LEG1B_END = (
    "# ---------------------------------------------------------------------------\n"
    "# LEG 2: blindness, linearity, and the coverage horizon\n"
)

NEW_LEG1B = '''def _leg1b_systematic(supply, bins):
    """LEG 1b has MOVED.  This leg only points there and echoes its headline verdict.

    The systematic calibration of ``cov_predicted`` is now a NONLINEAR Monte Carlo in
    ``experiments/c12_nonlinear.py``: the supplier's beta error enters the trace through
    ``exp(-j beta zeta)``, so dividing the achieved error by a FIRST-ORDER propagated
    covariance assumed the very linearity it was testing.  Nothing is measured here, and
    no number in this file depends on the file it points at.
    """
    _say("-" * 78)
    _say("LEG 1b: moved to experiments/c12_nonlinear.py")
    _say("-" * 78)
    path = pathlib.Path(__file__).with_name("c12_nonlinear.json")
    _say(f"LEG1B_POINTER           {path}")
    _say("the NONLINEAR coverage Monte Carlo -- same fixture, same seed, the first-order")
    _say("cov_predicted as the CANDIDATE and the Monte Carlo as the REFERENCE -- lives there.")
    if not path.exists():
        _say("LEG1b NOT_YET_RUN")
        _say("   no verdict is taken here: leg 1b is not measured in this file any more")
        _say()
        return {"moved_to": path.name, "available": False, "headline": None}

    payload = json.loads(path.read_text(encoding="utf-8"))
    headline = payload.get("headline") or {}
    name = str(headline.get("verdict", "NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE"))
    passed = bool(headline.get("pass", False))
    _say(f"LEG1B_SOURCE            {path.name}  trials {payload.get('trials')}  "
         f"seed {payload.get('seed')}  elapsed_s {payload.get('elapsed_s')}")
    for line in list(payload.get("headline_lines") or [])[:6]:
        _say(f"  {line}")
    _verdict(name, passed, f"echoed from {path.name}, not measured here")
    _say(f"LEG1B_ELAPSED_S         0.0   (the Monte Carlo moved; this leg computes nothing)")
    _say()
    return {
        "moved_to": path.name,
        "available": True,
        "trials": payload.get("trials"),
        "seed": payload.get("seed"),
        "headline": headline,
        "pass": passed,
    }


'''

OLD_PAYLOAD_HEAD = "    payload = {\n"
NEW_PAYLOAD_HEAD = '    payload = {\n        "withdrawn_results": WITHDRAWN_RESULTS,\n'


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    if "BLIND_BASELINE_AT_FLOOR" in text:
        print("ALREADY_APPLIED  experiments/c12_chain.py carries the patch; nothing written")
        return 0

    original_len = len(text)

    # (c) constants + withdrawn record
    text = replace_once(text, OLD_ANCHORS, NEW_ANCHORS, "anchors/withdrawn")
    # (a) constants
    text = replace_once(text, OLD_BLIND_MIN, NEW_BLIND_MIN, "blind constants")
    # (a) pre-registration text
    text = replace_once(text, OLD_PRE_REG, NEW_PRE_REG, "pre-registration")
    # (a) the verdict block
    text = splice(text, OLD_BLIND_BLOCK_START, OLD_BLIND_BLOCK_END, NEW_BLIND_BLOCK,
                  "blindness block")
    # (a) what leg 2 returns
    text = replace_once(text, OLD_RETURN_BLIND, NEW_RETURN_BLIND, "leg2 return")
    # (c) the header block
    text = replace_once(text, OLD_HEADER_TAIL, NEW_HEADER_TAIL, "header tail")
    # (b) the leg 1b body -> pointer
    # the start marker already carries the ``def`` line, so the replacement is the body
    text = splice(text, LEG1B_START, LEG1B_END, "\n" + NEW_LEG1B.split("\n", 1)[1],
                  "leg1b body")
    # (c) the JSON key
    text = replace_once(text, OLD_PAYLOAD_HEAD, NEW_PAYLOAD_HEAD, "payload head")

    # --- post-conditions: the edits landed and nothing else vanished
    assert "BLINDNESS_CONFIRMED" not in text, "the old single verdict is still referenced"
    assert text.count("BLIND_BASELINE_AT_FLOOR") >= 2
    assert text.count("BLIND_PERTURBATIONS_RESOLVED") >= 2
    assert text.count("LEG2_BLIND_MIN_PERTURBED") >= 2
    assert text.count("ANCHOR_FLOOR_REL_TOL") >= 2
    assert text.count("WITHDRAWN_RESULTS") >= 3
    assert "LEG 1b: moved to experiments/c12_nonlinear.py" in text
    assert text.count("def _leg1b_systematic(supply, bins):") == 1
    assert text.count("LEG1B_POINTER") >= 1, "the pointer is in place"
    assert text.count("def _leg1_calibration(") == 1
    assert text.count("def _leg2(") == 1
    assert text.count("def _leg3(") == 1
    assert text.count("def _leg0_self_check(") == 1
    assert text.count("LEG1B_TRIALS") >= 1
    # the leg-1b Monte Carlo body is GONE from this file
    for gone in ("chol_odd", "LEG1B_CHI2_PER_DOF_A", "LEG1B_COVERAGE_1SIGMA",
                 "odd_block = np.asarray"):
        assert gone not in text, f"leg 1b body left behind: {gone}"

    PATH.write_text(text, encoding="utf-8")
    print(f"PATCHED  {PATH}  {original_len} -> {len(text)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
