#!/usr/bin/env python3
"""C3 -- READ-ONLY preview of the v5 S7-TOLERANCE record, cell by cell, against the v4 artefact.

WHY THIS FILE EXISTS.  ``tolerance_record`` changed the DENOMINATOR of the design effect (the v4
form put the observed coverage on both sides of the ratio, so a cell whose sd(Y) had collapsed
read as 0/0) and widened the band vocabulary from two literals to five.  The numbers that must NOT
move are the reference-independent ones -- ``coverage``, ``sd_Y``, ``sd_coverage`` -- and the only
way to show that they did not move is to recompute them and compare bit-for-bit with the frozen
v4 record at ``artifacts/c12_governed/coverage.json``.

WHAT THIS FILE IS NOT.  It is not the driver and it writes nothing: no file, no artefact, no
directory.  ``c12_governed_coverage.main`` would rewrite ``artifacts/c12_governed/coverage.json``,
so it is never called here -- only its module-level ``tolerance_record`` is imported and called.
The v4 artefact is opened READ-ONLY, and the only other input is the preregistered draw cache.

THE TWO FLAGS ARE VERIFICATION FLAGS, NOT KNOBS.  ``--n-trials`` and ``--seed`` assert the values
already stored in ``artifacts/c12_phase_probe/errors_n4000.npz``; a mismatch aborts with an
explanation instead of truncating the draws or resampling them.

WHAT IS PRINTED, in the driver's order (AXIS-A, AXIS-A-SENS, AXIS-B) and per component
(near-null j=0, strong j=1, pooled), exactly as ``c12_governed_coverage.py``'s S7-TOLERANCE loop
does:

  1. EVERY field of the v5 record, at full precision via ``repr()`` (so a float is read
     round-trip-exactly and a ``None`` is visibly ``None``), plus a key-set check against the v4
     cell;
  2. a side-by-side against the stored v4 cell: MATCH / MISMATCH on the three
     reference-independent quantities, and the v4 ``naive`` / ``design_effect`` / ``band`` printed
     beside their v5 successors so the DENOMINATOR change is visible rather than asserted;
  3. a summary table over all nine cells.

Exit status is 0 when every reference-independent quantity matches bit-exactly and 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_deff_core as core              # noqa: E402
from experiments import c12_governed_coverage as GOV      # noqa: E402

#: the preregistered draw cache -- the ONLY error draws any cell here is computed from
ERRORS_NPZ = ROOT / "artifacts" / "c12_phase_probe" / "errors_n4000.npz"

#: the FROZEN v4 record this preview checks against; opened read-only, never written
COVERAGE_JSON = ROOT / "artifacts" / "c12_governed" / "coverage.json"

#: the three quantities that carry NO reference and NO branch, so v5 must reproduce v4 exactly
REFERENCE_INDEPENDENT = ("coverage", "sd_Y", "sd_coverage")


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="READ-ONLY preview of the v5 S7-TOLERANCE record.  Writes nothing.",
    )
    parser.add_argument(
        "--n-trials", type=int, default=4000, metavar="N",
        help="VERIFICATION FLAG, NOT A KNOB: the trial count is a property of "
             "errors_n4000.npz, so this asserts the array length on disk and aborts on any "
             "mismatch rather than truncating or padding the draws",
    )
    parser.add_argument(
        "--seed", type=int, default=20240117, metavar="N",
        help="VERIFICATION FLAG, NOT A KNOB: the 4000 error draws are preregistered in "
             "errors_n4000.npz with this seed and are never resampled, so this asserts the seed "
             "stored in that .npz and aborts on any mismatch rather than changing the draws",
    )
    return parser.parse_args(argv)


def _refuse(message):
    print(f"REFUSED: {message}", file=sys.stderr)
    return 2


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)

    blob = np.load(ERRORS_NPZ)
    err = np.asarray(blob["errors"], dtype=float)
    n_trials = int(err.shape[0])
    seed = int(blob["seed"])
    if args.n_trials != n_trials:
        return _refuse(
            f"--n-trials {args.n_trials} != {n_trials}, the length of the 'errors' array in "
            f"{ERRORS_NPZ.relative_to(ROOT)}.  The trial count is a property of that file, not a "
            f"free parameter of this preview: nothing is truncated or padded."
        )
    if args.seed != seed:
        return _refuse(
            f"--seed {args.seed} != {seed}, the seed stored in "
            f"{ERRORS_NPZ.relative_to(ROOT)}.  The 4000 error draws are PREREGISTERED in that "
            f".npz and this preview samples nothing, so the seed can only be asserted, not set."
        )

    record = json.loads(COVERAGE_JSON.read_text())
    v4 = record["S7_independence_and_tolerance"]["tolerance"]

    axes, meta = core.declared_axes()
    axes = tuple(axes) + (core.empirical_axis(err),)
    mu_bonly = meta["mu_bonly"]

    print("C3 v5 S7-TOLERANCE PREVIEW -- READ-ONLY, writes nothing")
    print(f"   draws  {n_trials} trials, seed {seed} ({ERRORS_NPZ.relative_to(ROOT)})")
    print(f"   v4     {COVERAGE_JSON.relative_to(ROOT)} [frozen, read-only]")
    print(f"   refs   near-null {GOV.NEAR_NULL_REFERENCE_V5!r}  "
          f"strong {GOV.CHI2_1_COVERAGE!r}  pooled None")
    print("   the three reference-independent quantities must match v4 BIT-EXACTLY: "
          f"{', '.join(REFERENCE_INDEPENDENT)}")

    table = []
    mismatches = 0
    for axis in axes:
        inside = core.model_centred_inside(axis["u"], axis["S"], err, mu_bonly)["inside"]
        v4_axis = v4[axis["tag"]]
        print(f"\n{'=' * 100}")
        print(f"AXIS {axis['key']}   tag {axis['tag']!r}   prospective {axis['prospective']}")
        print(f"   sigma source: {axis['sigma_source']}")
        print(f"   note: {axis['note']}")

        for j, cname, ref in ((0, "near-null(j=0)", GOV.NEAR_NULL_REFERENCE_V5),
                              (1, "strong(j=1)", GOV.CHI2_1_COVERAGE),
                              (None, "pooled", None)):
            Z = inside[:, :, j] if j is not None else inside.reshape(n_trials, -1)
            Y = Z.mean(axis=1)
            rec = GOV.tolerance_record(float(Y.mean()), float(Y.std(ddof=1)), n_trials,
                                       Z.shape[1], ref)
            v4_cell = v4_axis[cname]

            print(f"\n--- {axis['key']} / {cname}   ({Z.shape[1]} indicators per draw, "
                  f"reference {ref!r})")
            print("    v5 record, EVERY field at full precision:")
            for key, value in rec.items():
                print(f"      {key:<28} {value!r}")

            absent = [key for key in v4_cell if key not in rec]
            added = [key for key in rec if key not in v4_cell]
            print(f"    v4 keys preserved: {len(v4_cell) - len(absent)}/{len(v4_cell)}"
                  f"{'' if not absent else '   MISSING ' + repr(absent)}")
            print(f"    v5 keys added: {added!r}")

            verdicts = []
            for key in REFERENCE_INDEPENDENT:
                same = rec[key] == v4_cell[key]
                verdicts.append(f"{key} {'MATCH' if same else 'MISMATCH'}")
                if not same:
                    mismatches += 1
            print("    reference-independent: " + "   ".join(verdicts))

            print(f"    DENOMINATOR  v4 naive_binomial {v4_cell['naive_binomial']!r}")
            print(f"                 v5 naive_binomial {rec['naive_binomial']!r}")
            print(f"    FACTOR       v4 design_effect   {v4_cell['design_effect']!r}")
            print(f"                 v5 se_inflation   {rec['se_inflation_factor']!r}")
            print(f"                 v5 variance_deff  {rec['variance_design_effect']!r}")
            print(f"    BAND         v4 {v4_cell['band_2sd_proposal_only']!r}")
            print(f"                 v5 proposal {rec['band_2sd_proposal_only']!r}   "
                  f"predeclared {rec['band_predeclared_2sd']!r}")
            print(f"                 v5 outcome {rec['outcome']!r}   "
                  f"deff_status {rec['deff_status']!r}   reason {rec['reason']!r}")

            table.append((axis["key"], cname, v4_cell["naive_binomial"],
                          rec["naive_binomial"], v4_cell["design_effect"],
                          rec["se_inflation_factor"], rec["outcome"], rec["deff_status"]))

    print(f"\n{'=' * 100}")
    print("SUMMARY TABLE  (v4 -> v5; the factor is the SE INFLATION FACTOR, a ratio of SEs)")
    print(f"{'axis':<8} {'component':<14} {'v4 naive':>24} {'v5 naive':>24} "
          f"{'v4 factor':>12} {'v5 factor':>12}  outcome / deff_status")
    for (axis_key, cname, v4_naive, v5_naive, v4_f, v5_f, outcome, status) in table:
        print(f"{axis_key:<8} {cname:<14} {v4_naive!r:>24} {v5_naive!r:>24} "
              f"{v4_f!r:>12} {v5_f!r:>12}  {outcome} / {status}")

    print(f"\nreference-independent MISMATCHES: {mismatches} (0 required)")
    print("NOTHING WAS WRITTEN: no artefact, no directory, no log.")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
