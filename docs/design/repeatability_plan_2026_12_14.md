# Repeatability run plan (input (i) of T_id)

## 1. Why this run exists

The round-6 TE ruling (`docs/design/te_ruling_2026_12_14_mode_convergence_round6.md`) binds `T_id` — the absolute tolerance in rad/m used to judge whether two computed propagation constants differ — to three inputs: (i) numerical repeatability, (ii) numerical convergence with mesh refinement, (iii) calibration-control resolution. No floor is invented for any of the three.

Inputs (ii) and (iii) exist in committed records. Input (i) does not: no case of this campaign has ever been solved twice, so numerical repeatability has never been measured.

This document is the committed run plan for measuring (i) that the ruling requires before any further acquisition. It sets no `T_id` value and freezes none.

## 2. What is measured

For a case key k, `beta^(0)_k` is `result.beta` in the committed baseline record `tools/host/mode_convergence/out/cases/<key>.json`, and `beta^(r)_k` is `result.beta` of repeat r, r = 1..3, each repeat written to its own fresh output directory.

Reported per case:

- `|beta^(r)_k - beta^(0)_k|` for each repeat r, the max pairwise `|beta^(r)_k - beta^(r')_k|` among the three repeats, and the relative form of the larger of the two over `beta^(0)_k`;
- the same comparisons applied to `result.beta_sq`, `result.eps_eff`, `result.residual` and `result.curl_abs`;
- equality of the discrete choices `result.chosen` and `result.n_candidates`, and equality of the record's `spec_hash` and `mode2d_dense_max`.

Aggregated over the selection S (section 4): the max over k of the max over r of `|beta^(r)_k - beta^(0)_k|`, in rad/m, and the corresponding maximum relative value.

A second arm repeats three structured cases with the BLAS thread-count variables `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` and `NUMEXPR_NUM_THREADS` all set to the same value — once to 1 and once to 4 — against the baseline default environment. The three cases are fixed as `pec_box__W6.4mm_H4.0mm_dx0.4mm` (n_dof 572, baseline `wall_s` 0.552 s), `open__W6.4mm_H8.8mm_dx0.4mm` (n_dof 1435, 7.288 s) and `open__W6.4mm_H4.0mm_dx0.2mm` (n_dof 2567, 63.296 s), so one thread setting costs about 71 s and the whole arm about 2.5 minutes.

## 3. What is expected, and what a result of zero means

The eigensolver is deterministic by construction: `emfit/mode2d.py` line 187 sets `_ARPACK_SEED = 0` and pins the ARPACK start vector, because with `v0=None` scipy draws the residual vector from a Generator seeded from OS entropy. All 72 committed records carry `mode2d_dense_max = 1000000000` (read at line 3 of each record), so every campaign solve took the dense `scipy.linalg.eig` path — the driver raises the dense cap — and no iterative solve is involved.

An exact re-run is therefore expected to reproduce beta bit-for-bit. A measured spread of 0 is a DETERMINISM statement, not an accuracy statement, and it does not by itself justify any tolerance for comparing distinct meshes or distinct boxes.

The thread-count arm probes the only floating-point-level variation that the code neither pins nor records. Prior evidence from a different capture (`docs/design/d52b_claim_inventory.md`, line 105) reports that BLAS threads 1 vs 4 moved beta^2 by 8.13e-11 relative; that number has not been re-measured on this campaign and is not an input to this run.

## 4. Selection S (30 cases)

S is a cost-bounded subset of the committed 72-record grid. It spans both closures (open, pec_box), widths 6.4..19.2 mm, both box heights (4.0 mm, 8.8 mm), two grid steps (dx 0.4 mm and 0.2 mm) and n_dof from 572 to 5127. It deliberately excludes the most expensive grid points: the two n_dof ~ 11k cases (baseline `wall_s` 10601 s and 11423 s) are not repeated. eps_r = 4.4 except in the uniform-fill control box, which pairs eps_r = 1.0 and 4.4 (key suffixes `__eps1_uniform` / `__eps4.4_uniform`). Sizes and costs below are read from the committed baseline records.

Group A — dx 0.4 mm, H 4.0 mm, eps_r 4.4 (10 cases): pec_box and open at each W.

| W mm | n_dof pec_box | wall_s pec_box | n_dof open | wall_s open |
|---|---|---|---|---|
| 6.4 | 572 | 0.552 | 643 | 0.794 |
| 9.6 | 876 | 2.019 | 963 | 2.882 |
| 12.8 | 1180 | 5.724 | 1283 | 14.162 |
| 16.0 | 1484 | 12.402 | 1603 | 16.654 |
| 19.2 | 1788 | 23.436 | 1923 | 35.047 |

Group B — dx 0.4 mm, H 8.8 mm, eps_r 4.4 (8 cases):

| W mm | n_dof pec_box | wall_s pec_box | n_dof open | wall_s open |
|---|---|---|---|---|
| 6.4 | 1316 | 8.688 | 1435 | 7.288 |
| 9.6 | 2004 | 31.895 | 2139 | 46.435 |
| 12.8 | 2692 | 73.753 | 2843 | 90.954 |
| 19.2 | 4068 | 255.764 | 4251 | 279.902 |

Group C — dx 0.2 mm, H 4.0 mm, eps_r 4.4 (4 cases):

| W mm | n_dof pec_box | wall_s pec_box | n_dof open | wall_s open |
|---|---|---|---|---|
| 6.4 | 2424 | 52.717 | 2567 | 63.296 |
| 12.8 | 4920 | 430.544 | 5127 | 507.014 |

Group D — uniform-fill calibration-control box, W 6.4 mm, H 2.4 mm (8 cases): the 4 records at dx 0.4 mm and the 4 at dx 0.2 mm, each level being both closures x eps_r 1.0 and 4.4. This is the box on which inputs (ii) and (iii) live, which is why it is included; the dx 0.1333 mm control records are not repeated for cost.

| dx mm | eps_r | n_dof pec_box | wall_s pec_box | n_dof open | wall_s open |
|---|---|---|---|---|---|
| 0.4 | 1.0 | 324 | 0.105 | 379 | 0.156 |
| 0.4 | 4.4 | 324 | 0.125 | 379 | 0.143 |
| 0.2 | 1.0 | 1416 | 10.904 | 1527 | 16.698 |
| 0.2 | 4.4 | 1416 | 12.080 | 1527 | 14.646 |

Cost per repeat, summing the baseline `wall_s` quoted from the committed records: group A 113.7 s (10 cases), group B 794.7 s (8), group C 1053.6 s (4), control at dx 0.4 mm 0.5 s (4), control at dx 0.2 mm 54.3 s (4) — 2016.8 s in total, about 2017 s. That is roughly 34 minutes per repeat and roughly 100 minutes for three repeats, plus about 2.5 minutes for the thread-count arm (about 71 s per thread setting). The machine is not shared and the run is serial (`--jobs 1`).

## 5. Procedure

Each repeat is a fresh output directory passed to the existing driver as `--out`. The driver's resume rule skips any case whose record already has status ok (`tools/host/mode_convergence/run_mode_convergence.py` lines 49-53, 678-680), so a repeat must never reuse `out/` or another repeat's directory: a shared directory would turn the repeat into a resume and produce no independent solve.

Exact command, run by the operator from the repository root:

    python3 -u tools/host/mode_convergence/run_repeatability.py --tag 2026_12_14

The script is restartable: re-running the same command skips any repeat directory whose 30 records already exist with status ok and resumes the rest. It prints per-phase progress and, from the baseline `wall_s` values, a phase time estimate. At the end it runs the analysis. Nothing in `emfit/` is edited and `tools/host/mode_convergence/out/cases/` is never written.

## 6. Outputs

All under `tools/host/mode_convergence/out/repeat/<tag>/` (gitignored):

- `r1/cases/<key>.json`, `r2/cases/<key>.json`, `r3/cases/<key>.json` — the three repeats, 30 records each; `threads/t1/cases/<key>.json` and `threads/t4/cases/<key>.json` for the thread-count arm;
- `meta.json` — host metadata: platform, python/numpy/scipy versions, cpu count, the thread environment in force, tag, timestamp;
- `repeatability.md` and `repeatability.csv` — the per-case comparison table and the aggregate lines.

## 7. What is NOT claimed

- Not an accuracy statement (agreement of one solve with itself says nothing about error against an exact solution) and not a convergence statement.
- No `T_id` value is proposed or frozen here.
- The two most expensive grid points are not repeated (n_dof 11016 and 11319; baseline `wall_s` 10601 s and 11423 s).
- Repeatability across machines, BLAS builds or library versions is not measured: single host, single environment.
- The baseline records are not modified.
- No solver-physics change is proposed.

## 8. Deviation policy

If any repeat record's `spec_hash` or `mode2d_dense_max` differs from its baseline record, or a repeat record has a status other than ok, the analysis reports that case explicitly and the case is flagged rather than silently dropped. The selection is fixed in the committed script and is not changed after seeing the first repeat.

Written 2026-12-14. Committed before any repeat solve was run.
