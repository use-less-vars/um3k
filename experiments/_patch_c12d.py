"""experiments/_patch_c12d.py -- make the strong-direction ratio a PER-BIN statistic.

WHY
---
The 4-trial table printed the same ``var/lam_max`` in every bin while ``lambda_max``
varies by 2.8x across bins: the printed column was the pooled-over-bins statistic while
the denominators were per bin.  At N = 4000 that ambiguity is not acceptable, so:

  * each bin's empirical covariance and variance ratio use THAT BIN'S OWN trials
    (>= PER_BIN_MIN_TRIALS = 2000, where a variance is resolvable to ~2 percent);
  * the aggregate strong-direction ratio is the MEDIAN over the 32 bins, with its 16th
    and 84th percentiles, and the same in SIGMA space (sigma = sqrt(var ratio));
  * below 2000 trials the pooled numbers are kept but labelled POOLED_FALLBACK, so a
    small plumbing run can never be mistaken for a per-bin measurement;
  * the header states the PREREGISTERED band.  The band itself is NOT touched:
    a measured FAIL that is understood is a result; a moved goalpost is not.

Every replacement asserts ``OLD.count == 1`` before writing, and the file is re-parsed
after the write.  Nothing else is changed.
"""

from __future__ import annotations

import ast
import pathlib

PATH = pathlib.Path(__file__).with_name("c12_nonlinear.py")
SRC = PATH.read_text(encoding="utf-8")

EDITS = []

# ---------------------------------------------------------------------------
# 1. the new constant
# ---------------------------------------------------------------------------
OLD = """STRONG_VAR_BAND = (0.5, 2.0)         # empirical / first-order variance, strong direction
"""
NEW = """STRONG_VAR_BAND = (0.5, 2.0)         # empirical / first-order variance, strong direction
PER_BIN_MIN_TRIALS = 2000            # below this a per-bin variance ratio is not resolvable
"""
EDITS.append((OLD, NEW))

# ---------------------------------------------------------------------------
# 2. per-bin ratios and the median/percentile aggregate
# ---------------------------------------------------------------------------
OLD = """    ratio_strong = float(np.mean((e_strong ** 2) / lam_max[None, :]))
    ratio_null = float(np.mean((e_null ** 2) / lam_min[None, :]))
"""
NEW = """    # PER-BIN, each bin's own trials against that bin's own lambda: pooling the ratio
    # across bins mixes denominators that differ by 2.8x on this fixture and reports a
    # number no bin actually has.  The pooled form is kept ONLY as the fallback for
    # N < PER_BIN_MIN_TRIALS, where a per-bin variance is not resolvable, and is labelled
    # POOLED_FALLBACK whenever it is used.
    ratio_strong_bins = np.mean(e_strong ** 2, axis=0) / lam_max
    ratio_null_bins = np.mean(e_null ** 2, axis=0) / lam_min
    per_bin_mode = bool(trials >= PER_BIN_MIN_TRIALS)
    if per_bin_mode:
        ratio_strong = float(np.median(ratio_strong_bins))
        ratio_strong_p16 = float(np.percentile(ratio_strong_bins, 16.0))
        ratio_strong_p84 = float(np.percentile(ratio_strong_bins, 84.0))
        ratio_null = float(np.median(ratio_null_bins))
    else:
        ratio_strong = float(np.mean(ratio_strong_bins))
        ratio_strong_p16 = math.nan
        ratio_strong_p84 = math.nan
        ratio_null = float(np.mean(ratio_null_bins))
"""
EDITS.append((OLD, NEW))

# ---------------------------------------------------------------------------
# 3. export the new quantities
# ---------------------------------------------------------------------------
OLD = """        "ratio_strong": ratio_strong,
        "ratio_null": ratio_null,
"""
NEW = """        "ratio_strong": ratio_strong,
        "ratio_null": ratio_null,
        "ratio_strong_bins": ratio_strong_bins,
        "ratio_null_bins": ratio_null_bins,
        "ratio_strong_p16": ratio_strong_p16,
        "ratio_strong_p84": ratio_strong_p84,
        "ratio_sigma_strong": float(math.sqrt(ratio_strong)) if ratio_strong > 0 else math.nan,
        "per_bin_mode": per_bin_mode,
"""
EDITS.append((OLD, NEW))

# ---------------------------------------------------------------------------
# 4. the printed (ii) block
# ---------------------------------------------------------------------------
OLD = """    _say("(ii) EMPIRICAL covariance of e, its eigenvalues, and the ratio PER DIRECTION")
    _say("    bin   emp_lam_max    emp_lam_min   emp_ratio    var/lam_max  var/lam_min")
    for k in range(agg["bins"]):
        ew = agg["emp_w"][k]
        _say(f"    {k:3d}  {ew[1]:12.5e}  {ew[0]:12.5e}  "
             f"{(ew[0] / ew[1] if ew[1] > 0 else 0.0):11.3e}  "
             f"{agg['ratio_strong']:11.4e}  {agg['ratio_null']:11.4e}")
    _say(f"    POOLED var/lam_max (strong direction) = {agg['ratio_strong']:.6e}"
         f"   band {STRONG_VAR_BAND}")
    _say(f"    POOLED var/lam_min (null direction)   = {agg['ratio_null']:.6e}"
         "   first-order prediction is exactly 1")
"""
NEW = """    _say("(ii) EMPIRICAL covariance of e, its eigenvalues, and the ratio PER DIRECTION")
    if agg["per_bin_mode"]:
        _say(f"    PER-BIN: each bin's own {trials} trials against that bin's OWN lambda")
        _say("    (no pooling across bins; a per-bin variance here is good to ~2 percent)")
    else:
        _say(f"    POOLED_FALLBACK: N = {trials} < {PER_BIN_MIN_TRIALS}, so a per-bin "
             "variance ratio is NOT resolvable")
        _say("    (the two ratio columns below are POOLED over bins, not per-bin numbers)")
    _say("    bin   emp_lam_max    emp_lam_min   emp_ratio    var/lam_max  var/lam_min")
    for k in range(agg["bins"]):
        ew = agg["emp_w"][k]
        rs = agg["ratio_strong_bins"][k] if agg["per_bin_mode"] else agg["ratio_strong"]
        rn = agg["ratio_null_bins"][k] if agg["per_bin_mode"] else agg["ratio_null"]
        _say(f"    {k:3d}  {ew[1]:12.5e}  {ew[0]:12.5e}  "
             f"{(ew[0] / ew[1] if ew[1] > 0 else 0.0):11.3e}  {rs:11.4e}  {rn:11.4e}")
    if agg["per_bin_mode"]:
        _say(f"    MEDIAN over {agg['bins']} bins, strong direction: var/lam_max = "
             f"{agg['ratio_strong']:.6e}"
             f"   16th {agg['ratio_strong_p16']:.6e}"
             f"   84th {agg['ratio_strong_p84']:.6e}")
        _say(f"    SIGMA SPACE: sigma_ratio = sqrt(var/lam_max) = "
             f"{agg['ratio_sigma_strong']:.6e}"
             f"   16th {math.sqrt(agg['ratio_strong_p16']):.6e}"
             f"   84th {math.sqrt(agg['ratio_strong_p84']):.6e}")
    else:
        _say(f"    POOLED_FALLBACK var/lam_max (strong direction) = "
             f"{agg['ratio_strong']:.6e}"
             f"   band [{STRONG_VAR_BAND[0]:g}, {STRONG_VAR_BAND[1]:g}]")
    _say(f"    MEDIAN over {agg['bins']} bins, null direction: var/lam_min = "
         f"{agg['ratio_null']:.6e}   first-order prediction is exactly 1")
"""
EDITS.append((OLD, NEW))

# ---------------------------------------------------------------------------
# 5. the pre-registered band, stated in the header
# ---------------------------------------------------------------------------
OLD = """    _say(f"LABEL      {RADIAL_LABEL}")
"""
NEW = """    _say(f"LABEL      {RADIAL_LABEL}")
    _say(f"PREREGISTERED_STRONG_BAND  var ratio in "
         f"[{STRONG_VAR_BAND[0]:g}, {STRONG_VAR_BAND[1]:g}]  "
         f"|coverage95 - 0.95| <= {STRONG_COVERAGE_TOL}  "
         "(declared before the N=4000 run; not to be moved afterwards)")
"""
EDITS.append((OLD, NEW))

# ---------------------------------------------------------------------------
# 6. the JSON aggregate names the statistic actually reported
# ---------------------------------------------------------------------------
OLD = """            "ratio_strong_pooled": agg["ratio_strong"],
"""
NEW = """            "ratio_strong_median_over_bins": agg["ratio_strong"],
            "ratio_strong_p16": agg["ratio_strong_p16"],
            "ratio_strong_p84": agg["ratio_strong_p84"],
            "ratio_sigma_strong": agg["ratio_sigma_strong"],
            "ratio_statistic": (
                "PER_BIN_MEDIAN_OVER_BINS"
                if agg["per_bin_mode"]
                else "POOLED_FALLBACK_N_LT_2000"
            ),
"""
EDITS.append((OLD, NEW))


def main():
    text = SRC
    for index, (old, new) in enumerate(EDITS, start=1):
        count = text.count(old)
        assert count == 1, f"edit {index}: OLD occurs {count} times, expected exactly 1"
        text = text.replace(old, new)
        print(f"edit {index}: applied ({len(old)} -> {len(new)} chars)")
    ast.parse(text)
    PATH.write_text(text, encoding="utf-8")
    print(f"PATCHED {PATH} {len(SRC)} -> {len(text)} chars, ast OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
