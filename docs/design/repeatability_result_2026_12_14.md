# Repeatability measurement, tag 2026_12_14 — input (i) of T_id

Command: `python3 -u tools/host/mode_convergence/run_repeatability.py --tag 2026_12_14`, run on the operator host on 2026-12-14.
Phases (UTC): r1 14:50:21Z-15:39:08Z, r2 15:39:08Z-16:15:22Z, r3 16:15:22Z-16:50:29Z, t1 16:50:29Z-16:51:46Z, t4 16:51:46Z-16:53:04Z.

Plan: `docs/design/repeatability_plan_2026_12_14.md`. Driver: `tools/host/mode_convergence/run_repeatability.py`. Both committed at `c66355f`.

Environment, recorded in `meta.json` for every phase: Linux-7.0.0-44-generic-x86_64-with-glibc2.39, python 3.12.3, numpy 1.26.4, scipy 1.11.4, cpu_count 12. The four BLAS thread environment variables (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`) were unset in the inherited environment for r1, r2 and r3, and set to 1 (t1) and to 4 (t4) inside the subprocess for the thread arm.

Raw artefacts are NOT committed: `tools/host/mode_convergence/out/repeat/2026_12_14/**` and the baseline records `tools/host/mode_convergence/out/cases/**` live on operator disk only (`.gitignore` line 52, `tools/host/*/out/`). This file and its `docs/design/repeatability_result_2026_12_14.csv` copy are the committed evidence.

Wall clock: r1 2926.5 s, r2 2173.1 s, r3 2106.5 s (t1 and t4 77.3 s each). The committed baseline campaign's own sum of `wall_s` over the same 30 cases is 2016.8 s, so the repeats were 4-45 % slower than the baseline campaign's `wall_s` — a load/warmth footnote about the host, not a property of the solve.

## Reading notes (what this does and does not show)

- 3 repeat phases ran the same 30-case selection; 90 of 90 comparisons carry a repeat record with `status: ok`.
- The three repeats agree with EACH OTHER bit-for-bit (the five differing cases and their magnitudes are identical in r1, r2 and r3; the remaining 25 cases are bit-identical to the baseline in all three).
- Against the committed baseline records: 25 / 30 cases bit-identical in beta; 5 / 30 differ, largest |delta beta| = 4.717720e-10 rad/m (1.935317e-12 relative) at `open__W9.6mm_H8.8mm_dx0.4mm`. The five differing cases and their |delta beta| (rad/m) are: `open__W12.8mm_H4.0mm_dx0.4mm` 7.807444e-11; `open__W6.4mm_H8.8mm_dx0.4mm` 3.821015e-10; `pec_box__W6.4mm_H8.8mm_dx0.4mm` 2.805507e-10; `open__W9.6mm_H8.8mm_dx0.4mm` 4.717720e-10; `pec_box__W9.6mm_H8.8mm_dx0.4mm` 2.762306e-10.
- In none of the 90 comparisons did `chosen`, `n_candidates`, `spec_hash` or `mode2d_dense_max` differ, and no repeat record has a status other than `ok`.
- The thread-count arm (3 cases, BLAS threads 1 vs 4) produced identical results for t1 and t4, and the same 1-of-3 differing case as r1/r2/r3 (max |delta beta| 3.821015e-10 rad/m at `open__W6.4mm_H8.8mm_dx0.4mm`).
- The baseline records were written on 2026-12-13 (e.g. `open__W9.6mm_H8.8mm_dx0.4mm` carries `timestamp: 2026-12-13T13:25:51Z`); the last change to `emfit/mode2d.py` is commit 99a9f5a5 of 2026-12-05, and no file under `emfit/` changed after the baseline campaign. The baseline records carry no host, python, numpy or scipy provenance fields, so the origin of the baseline-vs-repeat offset is NOT attributable from the records.
- Session correlation of the 5 differing records (observed, not explained): the 5 cases whose beta differs from the 2026-12-12 baseline are EXACTLY the 5 baseline records written outside the bulk production window. 25 of the 30 baseline records carry a timestamp inside 2026-12-12 15:44:43Z .. 18:44:51Z and agree with today's records bit-for-bit. The five exceptions, with their baseline record timestamps, are: open__W12.8mm_H4.0mm_dx0.4mm (2026-12-12T06:44:10Z), open__W6.4mm_H8.8mm_dx0.4mm (2026-12-12T22:36:10Z), pec_box__W6.4mm_H8.8mm_dx0.4mm (2026-12-12T22:50:36Z), open__W9.6mm_H8.8mm_dx0.4mm (2026-12-13T13:25:51Z), pec_box__W9.6mm_H8.8mm_dx0.4mm (2026-12-13T13:47:05Z). Each of those five was produced in a session other than the bulk one; all five of today's phases (r1, r2, r3, t1, t4) agree with the OLD bulk session to the last bit. So the offset tracks the producing session, not the case, and today's repeat-to-repeat spread is exactly zero. The mechanism is NOT attributed: no code change under `emfit/` occurred after 2026-12-12 06:04:44 (commit 807a5a37), which is itself earlier than the earliest of the five records (06:44:10Z), so all 30 baseline records were written with the same solver code as today; `spec_hash` and `n_dof` are identical in all 30. Environmental causes (memory alignment, thread settings, library versions) are hypotheses only and are NOT claimed.
- No provenance recorded in the baseline records: the JSON key inventory is identical in all 30 baseline records (key, mode2d_dense_max, note, predicted_gb, predicted_n_dof, predicted_wall_s, result{air_in, air_out, beta, beta_sq, chosen, curl_abs, eps_eff, eps_weighted, gap_rel, hs_m, k0, n_candidates, n_dof, n_edges, n_nodes, n_pec, ny, nz, residual, sub_in, sub_out, ws_m, y0_m}, rss_mb_highwater, spec{box_h_mm, box_w_mm, closure, dx_mm, eps_r, f_ghz, strip_w_mm, sub_h_mm}, spec_hash, status, timestamp, wall_s), and none of them carries any host, platform, python, numpy, scipy, cpu or thread field or string anywhere; `note` is the empty string in all 30. Today's repeat metadata was recorded separately: Linux-7.0.0-44-generic-x86_64-with-glibc2.39, python 3.12.3, numpy 1.26.4, scipy 1.11.4, cpu_count 12; the four BLAS thread variables unset for r1-r3, 1 for t1, 4 for t4.

---

The body below is the generated report `tools/host/mode_convergence/out/repeat/2026_12_14/repeatability.md`, reproduced verbatim.
# Repeatability report -- tag 2026_12_14

Baseline records: `tools/host/mode_convergence/out/cases/<key>.json` (read only, never written).

Repeat phases compared: r1, r2, r3 (3 phase(s), 30 case(s) each).
Thread-count arm: t1, t4, `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS` set to 1 and to 4 in the subprocess environment; 3 case(s) each.

Zero is printed as `0`; every non-zero difference is printed in `%.6e` form, so a spread below 1e-12 is never rounded to `0.0`.

## Aggregate

### r1

    r1 -- 30 of 30 case(s) carry a repeat record with a result
      max |beta_repeat - beta_baseline| (rad/m) : 4.717720e-10  [case open__W9.6mm_H8.8mm_dx0.4mm]
      max relative |dbeta| / beta_baseline      : 1.935317e-12  [case open__W9.6mm_H8.8mm_dx0.4mm]
      bit-identical betas (beta_repeat == beta_baseline) : 25 / 30
      chosen differs                            : none
      n_candidates differs                      : none
      spec_hash mismatch                        : none
      mode2d_dense_max mismatch                 : none
      repeat status other than ok               : none

### r2

    r2 -- 30 of 30 case(s) carry a repeat record with a result
      max |beta_repeat - beta_baseline| (rad/m) : 4.717720e-10  [case open__W9.6mm_H8.8mm_dx0.4mm]
      max relative |dbeta| / beta_baseline      : 1.935317e-12  [case open__W9.6mm_H8.8mm_dx0.4mm]
      bit-identical betas (beta_repeat == beta_baseline) : 25 / 30
      chosen differs                            : none
      n_candidates differs                      : none
      spec_hash mismatch                        : none
      mode2d_dense_max mismatch                 : none
      repeat status other than ok               : none

### r3

    r3 -- 30 of 30 case(s) carry a repeat record with a result
      max |beta_repeat - beta_baseline| (rad/m) : 4.717720e-10  [case open__W9.6mm_H8.8mm_dx0.4mm]
      max relative |dbeta| / beta_baseline      : 1.935317e-12  [case open__W9.6mm_H8.8mm_dx0.4mm]
      bit-identical betas (beta_repeat == beta_baseline) : 25 / 30
      chosen differs                            : none
      n_candidates differs                      : none
      spec_hash mismatch                        : none
      mode2d_dense_max mismatch                 : none
      repeat status other than ok               : none

### overall

    overall (r1, r2, r3) -- 90 of 90 case(s) carry a repeat record with a result
      max |beta_repeat - beta_baseline| (rad/m) : 4.717720e-10  [case open__W9.6mm_H8.8mm_dx0.4mm]
      max relative |dbeta| / beta_baseline      : 1.935317e-12  [case open__W9.6mm_H8.8mm_dx0.4mm]
      bit-identical betas (beta_repeat == beta_baseline) : 75 / 90
      chosen differs                            : none
      n_candidates differs                      : none
      spec_hash mismatch                        : none
      mode2d_dense_max mismatch                 : none
      repeat status other than ok               : none

## Per-case comparison

### r1

| key | n_dof | beta_base | beta_rep | dbeta_abs | dbeta_sq_rel | deps_eff | dresid | dcurl | chosen= | n_cand= | hash= | dense= | status | wall_s_rep |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| open__W6.4mm_H4.0mm_dx0.4mm | 643 | 253.21113527759368 | 253.21113527759368 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.798 |
| pec_box__W6.4mm_H4.0mm_dx0.4mm | 572 | 218.10538941902993 | 218.10538941902993 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.601 |
| open__W9.6mm_H4.0mm_dx0.4mm | 963 | 244.25638794400174 | 244.25638794400174 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 3.142 |
| pec_box__W9.6mm_H4.0mm_dx0.4mm | 876 | 224.23754870005331 | 224.23754870005331 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 2.482 |
| open__W12.8mm_H4.0mm_dx0.4mm | 1283 | 241.27627003518214 | 241.27627003510406 | -7.807444e-11 | -6.471769e-13 | 2.382539e-12 | 1.096012e-19 | 3.748482e-09 | True | True | True | True | ok | 8.987 |
| pec_box__W12.8mm_H4.0mm_dx0.4mm | 1180 | 227.92185706606355 | 227.92185706606355 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 7.145 |
| open__W16.0mm_H4.0mm_dx0.4mm | 1603 | 240.43011698777843 | 240.43011698777843 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 20.524 |
| pec_box__W16.0mm_H4.0mm_dx0.4mm | 1484 | 230.16981709079346 | 230.16981709079346 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 15.212 |
| open__W19.2mm_H4.0mm_dx0.4mm | 1923 | 240.20354139135597 | 240.20354139135597 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 32.507 |
| pec_box__W19.2mm_H4.0mm_dx0.4mm | 1788 | 231.49685945581805 | 231.49685945581805 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 26.569 |
| open__W6.4mm_H8.8mm_dx0.4mm | 1435 | 253.1992024821885 | 253.1992024818064 | -3.821015e-10 | -3.018208e-12 | 1.223555e-11 | 1.167644e-18 | 4.641976e-10 | True | True | True | True | ok | 14.678 |
| pec_box__W6.4mm_H8.8mm_dx0.4mm | 1316 | 222.28581295463565 | 222.28581295435509 | -2.805507e-10 | -2.524226e-12 | 7.887468e-12 | 1.153242e-18 | 3.748937e-09 | True | True | True | True | ok | 11.166 |
| open__W9.6mm_H8.8mm_dx0.4mm | 2139 | 243.7698952586891 | 243.76989525916088 | 4.717720e-10 | 3.870633e-12 | 1.454525e-11 | 1.291476e-19 | 4.621484e-09 | True | True | True | True | ok | 55.361 |
| pec_box__W9.6mm_H8.8mm_dx0.4mm | 2004 | 230.43712441420183 | 230.43712441447806 | 2.762306e-10 | 2.397446e-12 | 8.050893e-12 | 2.218898e-19 | 1.105445e-08 | True | True | True | True | ok | 50.802 |
| open__W12.8mm_H8.8mm_dx0.4mm | 2843 | 239.91118640691542 | 239.91118640691542 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 121.504 |
| pec_box__W12.8mm_H8.8mm_dx0.4mm | 2692 | 233.88171193112819 | 233.88171193112819 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 91.376 |
| open__W19.2mm_H8.8mm_dx0.4mm | 4251 | 237.65943952775899 | 237.65943952775899 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 368.712 |
| pec_box__W19.2mm_H8.8mm_dx0.4mm | 4068 | 236.09613174346177 | 236.09613174346177 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 329.766 |
| open__W6.4mm_H4.0mm_dx0.2mm | 2567 | 252.27026584344057 | 252.27026584344057 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 104.661 |
| pec_box__W6.4mm_H4.0mm_dx0.2mm | 2424 | 218.03932435235683 | 218.03932435235683 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 78.291 |
| open__W12.8mm_H4.0mm_dx0.2mm | 5127 | 240.61958970660027 | 240.61958970660027 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 919.118 |
| pec_box__W12.8mm_H4.0mm_dx0.2mm | 4920 | 227.51645320741522 | 227.51645320741522 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 598.969 |
| open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 379 | 125.75070131725828 | 125.75070131725828 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.200 |
| open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 379 | 263.77689640996897 | 263.77689640996897 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.195 |
| pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 324 | 125.75070131700963 | 125.75070131700963 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.120 |
| pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 324 | 263.77689640993418 | 263.77689640993418 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.121 |
| open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 1527 | 125.75070131754124 | 125.75070131754124 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 18.212 |
| open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 1527 | 263.77689640982356 | 263.77689640982356 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 14.766 |
| pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 1416 | 125.75070131863761 | 125.75070131863761 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 16.765 |
| pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 1416 | 263.77689640928497 | 263.77689640928497 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 13.710 |

### r2

| key | n_dof | beta_base | beta_rep | dbeta_abs | dbeta_sq_rel | deps_eff | dresid | dcurl | chosen= | n_cand= | hash= | dense= | status | wall_s_rep |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| open__W6.4mm_H4.0mm_dx0.4mm | 643 | 253.21113527759368 | 253.21113527759368 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.964 |
| pec_box__W6.4mm_H4.0mm_dx0.4mm | 572 | 218.10538941902993 | 218.10538941902993 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.570 |
| open__W9.6mm_H4.0mm_dx0.4mm | 963 | 244.25638794400174 | 244.25638794400174 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 4.811 |
| pec_box__W9.6mm_H4.0mm_dx0.4mm | 876 | 224.23754870005331 | 224.23754870005331 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 2.206 |
| open__W12.8mm_H4.0mm_dx0.4mm | 1283 | 241.27627003518214 | 241.27627003510406 | -7.807444e-11 | -6.471769e-13 | 2.382539e-12 | 1.096012e-19 | 3.748482e-09 | True | True | True | True | ok | 10.959 |
| pec_box__W12.8mm_H4.0mm_dx0.4mm | 1180 | 227.92185706606355 | 227.92185706606355 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 6.331 |
| open__W16.0mm_H4.0mm_dx0.4mm | 1603 | 240.43011698777843 | 240.43011698777843 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 20.444 |
| pec_box__W16.0mm_H4.0mm_dx0.4mm | 1484 | 230.16981709079346 | 230.16981709079346 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 14.031 |
| open__W19.2mm_H4.0mm_dx0.4mm | 1923 | 240.20354139135597 | 240.20354139135597 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 32.953 |
| pec_box__W19.2mm_H4.0mm_dx0.4mm | 1788 | 231.49685945581805 | 231.49685945581805 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 25.793 |
| open__W6.4mm_H8.8mm_dx0.4mm | 1435 | 253.1992024821885 | 253.1992024818064 | -3.821015e-10 | -3.018208e-12 | 1.223555e-11 | 1.167644e-18 | 4.641976e-10 | True | True | True | True | ok | 10.926 |
| pec_box__W6.4mm_H8.8mm_dx0.4mm | 1316 | 222.28581295463565 | 222.28581295435509 | -2.805507e-10 | -2.524226e-12 | 7.887468e-12 | 1.153242e-18 | 3.748937e-09 | True | True | True | True | ok | 8.944 |
| open__W9.6mm_H8.8mm_dx0.4mm | 2139 | 243.7698952586891 | 243.76989525916088 | 4.717720e-10 | 3.870633e-12 | 1.454525e-11 | 1.291476e-19 | 4.621484e-09 | True | True | True | True | ok | 39.052 |
| pec_box__W9.6mm_H8.8mm_dx0.4mm | 2004 | 230.43712441420183 | 230.43712441447806 | 2.762306e-10 | 2.397446e-12 | 8.050893e-12 | 2.218898e-19 | 1.105445e-08 | True | True | True | True | ok | 33.359 |
| open__W12.8mm_H8.8mm_dx0.4mm | 2843 | 239.91118640691542 | 239.91118640691542 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 112.137 |
| pec_box__W12.8mm_H8.8mm_dx0.4mm | 2692 | 233.88171193112819 | 233.88171193112819 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 84.066 |
| open__W19.2mm_H8.8mm_dx0.4mm | 4251 | 237.65943952775899 | 237.65943952775899 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 307.319 |
| pec_box__W19.2mm_H8.8mm_dx0.4mm | 4068 | 236.09613174346177 | 236.09613174346177 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 277.362 |
| open__W6.4mm_H4.0mm_dx0.2mm | 2567 | 252.27026584344057 | 252.27026584344057 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 72.089 |
| pec_box__W6.4mm_H4.0mm_dx0.2mm | 2424 | 218.03932435235683 | 218.03932435235683 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 56.972 |
| open__W12.8mm_H4.0mm_dx0.2mm | 5127 | 240.61958970660027 | 240.61958970660027 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 531.637 |
| pec_box__W12.8mm_H4.0mm_dx0.2mm | 4920 | 227.51645320741522 | 227.51645320741522 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 472.527 |
| open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 379 | 125.75070131725828 | 125.75070131725828 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.142 |
| open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 379 | 263.77689640996897 | 263.77689640996897 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.142 |
| pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 324 | 125.75070131700963 | 125.75070131700963 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.109 |
| pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 324 | 263.77689640993418 | 263.77689640993418 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.110 |
| open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 1527 | 125.75070131754124 | 125.75070131754124 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 12.750 |
| open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 1527 | 263.77689640982356 | 263.77689640982356 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 12.821 |
| pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 1416 | 125.75070131863761 | 125.75070131863761 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 10.801 |
| pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 1416 | 263.77689640928497 | 263.77689640928497 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 10.807 |

### r3

| key | n_dof | beta_base | beta_rep | dbeta_abs | dbeta_sq_rel | deps_eff | dresid | dcurl | chosen= | n_cand= | hash= | dense= | status | wall_s_rep |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| open__W6.4mm_H4.0mm_dx0.4mm | 643 | 253.21113527759368 | 253.21113527759368 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.758 |
| pec_box__W6.4mm_H4.0mm_dx0.4mm | 572 | 218.10538941902993 | 218.10538941902993 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.567 |
| open__W9.6mm_H4.0mm_dx0.4mm | 963 | 244.25638794400174 | 244.25638794400174 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 2.821 |
| pec_box__W9.6mm_H4.0mm_dx0.4mm | 876 | 224.23754870005331 | 224.23754870005331 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 2.154 |
| open__W12.8mm_H4.0mm_dx0.4mm | 1283 | 241.27627003518214 | 241.27627003510406 | -7.807444e-11 | -6.471769e-13 | 2.382539e-12 | 1.096012e-19 | 3.748482e-09 | True | True | True | True | ok | 7.407 |
| pec_box__W12.8mm_H4.0mm_dx0.4mm | 1180 | 227.92185706606355 | 227.92185706606355 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 6.051 |
| open__W16.0mm_H4.0mm_dx0.4mm | 1603 | 240.43011698777843 | 240.43011698777843 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 15.806 |
| pec_box__W16.0mm_H4.0mm_dx0.4mm | 1484 | 230.16981709079346 | 230.16981709079346 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 13.095 |
| open__W19.2mm_H4.0mm_dx0.4mm | 1923 | 240.20354139135597 | 240.20354139135597 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 28.655 |
| pec_box__W19.2mm_H4.0mm_dx0.4mm | 1788 | 231.49685945581805 | 231.49685945581805 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 24.254 |
| open__W6.4mm_H8.8mm_dx0.4mm | 1435 | 253.1992024821885 | 253.1992024818064 | -3.821015e-10 | -3.018208e-12 | 1.223555e-11 | 1.167644e-18 | 4.641976e-10 | True | True | True | True | ok | 10.924 |
| pec_box__W6.4mm_H8.8mm_dx0.4mm | 1316 | 222.28581295463565 | 222.28581295435509 | -2.805507e-10 | -2.524226e-12 | 7.887468e-12 | 1.153242e-18 | 3.748937e-09 | True | True | True | True | ok | 8.940 |
| open__W9.6mm_H8.8mm_dx0.4mm | 2139 | 243.7698952586891 | 243.76989525916088 | 4.717720e-10 | 3.870633e-12 | 1.454525e-11 | 1.291476e-19 | 4.621484e-09 | True | True | True | True | ok | 38.907 |
| pec_box__W9.6mm_H8.8mm_dx0.4mm | 2004 | 230.43712441420183 | 230.43712441447806 | 2.762306e-10 | 2.397446e-12 | 8.050893e-12 | 2.218898e-19 | 1.105445e-08 | True | True | True | True | ok | 33.840 |
| open__W12.8mm_H8.8mm_dx0.4mm | 2843 | 239.91118640691542 | 239.91118640691542 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 90.426 |
| pec_box__W12.8mm_H8.8mm_dx0.4mm | 2692 | 233.88171193112819 | 233.88171193112819 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 81.072 |
| open__W19.2mm_H8.8mm_dx0.4mm | 4251 | 237.65943952775899 | 237.65943952775899 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 304.930 |
| pec_box__W19.2mm_H8.8mm_dx0.4mm | 4068 | 236.09613174346177 | 236.09613174346177 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 279.186 |
| open__W6.4mm_H4.0mm_dx0.2mm | 2567 | 252.27026584344057 | 252.27026584344057 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 63.965 |
| pec_box__W6.4mm_H4.0mm_dx0.2mm | 2424 | 218.03932435235683 | 218.03932435235683 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 56.346 |
| open__W12.8mm_H4.0mm_dx0.2mm | 5127 | 240.61958970660027 | 240.61958970660027 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 522.729 |
| pec_box__W12.8mm_H4.0mm_dx0.2mm | 4920 | 227.51645320741522 | 227.51645320741522 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 465.211 |
| open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 379 | 125.75070131725828 | 125.75070131725828 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.141 |
| open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 379 | 263.77689640996897 | 263.77689640996897 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.143 |
| pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 324 | 125.75070131700963 | 125.75070131700963 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.105 |
| pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 324 | 263.77689640993418 | 263.77689640993418 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.104 |
| open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 1527 | 125.75070131754124 | 125.75070131754124 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 12.927 |
| open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 1527 | 263.77689640982356 | 263.77689640982356 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 13.030 |
| pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 1416 | 125.75070131863761 | 125.75070131863761 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 10.982 |
| pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 1416 | 263.77689640928497 | 263.77689640928497 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 10.997 |

## Thread-count arm

### threads = 1 (`tools/host/mode_convergence/out/repeat/2026_12_14/threads/t1`)

| key | n_dof | beta_base | beta_rep | dbeta_abs | dbeta_sq_rel | deps_eff | dresid | dcurl | chosen= | n_cand= | hash= | dense= | status | wall_s_rep |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pec_box__W6.4mm_H4.0mm_dx0.4mm | 572 | 218.10538941902993 | 218.10538941902993 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.574 |
| open__W6.4mm_H8.8mm_dx0.4mm | 1435 | 253.1992024821885 | 253.1992024818064 | -3.821015e-10 | -3.018208e-12 | 1.223555e-11 | 1.167644e-18 | 4.641976e-10 | True | True | True | True | ok | 10.763 |
| open__W6.4mm_H4.0mm_dx0.2mm | 2567 | 252.27026584344057 | 252.27026584344057 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 65.937 |

    t1 vs baseline -- 3 of 3 case(s) carry a repeat record with a result
      max |beta_repeat - beta_baseline| (rad/m) : 3.821015e-10  [case open__W6.4mm_H8.8mm_dx0.4mm]
      max relative |dbeta| / beta_baseline      : 1.509094e-12  [case open__W6.4mm_H8.8mm_dx0.4mm]
      bit-identical betas (beta_repeat == beta_baseline) : 2 / 3
      chosen differs                            : none
      n_candidates differs                      : none
      spec_hash mismatch                        : none
      mode2d_dense_max mismatch                 : none
      repeat status other than ok               : none

### threads = 4 (`tools/host/mode_convergence/out/repeat/2026_12_14/threads/t4`)

| key | n_dof | beta_base | beta_rep | dbeta_abs | dbeta_sq_rel | deps_eff | dresid | dcurl | chosen= | n_cand= | hash= | dense= | status | wall_s_rep |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pec_box__W6.4mm_H4.0mm_dx0.4mm | 572 | 218.10538941902993 | 218.10538941902993 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 0.565 |
| open__W6.4mm_H8.8mm_dx0.4mm | 1435 | 253.1992024821885 | 253.1992024818064 | -3.821015e-10 | -3.018208e-12 | 1.223555e-11 | 1.167644e-18 | 4.641976e-10 | True | True | True | True | ok | 10.985 |
| open__W6.4mm_H4.0mm_dx0.2mm | 2567 | 252.27026584344057 | 252.27026584344057 | 0 | 0 | 0 | 0 | 0 | True | True | True | True | ok | 65.773 |

    t4 vs baseline -- 3 of 3 case(s) carry a repeat record with a result
      max |beta_repeat - beta_baseline| (rad/m) : 3.821015e-10  [case open__W6.4mm_H8.8mm_dx0.4mm]
      max relative |dbeta| / beta_baseline      : 1.509094e-12  [case open__W6.4mm_H8.8mm_dx0.4mm]
      bit-identical betas (beta_repeat == beta_baseline) : 2 / 3
      chosen differs                            : none
      n_candidates differs                      : none
      spec_hash mismatch                        : none
      mode2d_dense_max mismatch                 : none
      repeat status other than ok               : none

