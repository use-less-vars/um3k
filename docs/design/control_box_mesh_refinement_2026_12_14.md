# Control-box mesh refinement, tag 2026_12_14 — input (ii) of T_id

Source of every number below: the COMMITTED `artifacts/mode_convergence_result_v2.json`, block `B7_calibration` (`rows`, `max_abs_rel_dev`, `worst`), sha256 `77a08b28f0973fed56adef64889efe274ae08c854c12679c13d8d968254ad94f` (31099 bytes).
No solver was run for this note. Every value is read from, or computed from, the committed records by python3; nothing is rounded and nothing is computed by hand. Arithmetic is limited to `step = beta(dx fine) - beta(dx coarse)` and to the ratios and differences printed in the tables.

## Provenance

- `artifacts/mode_convergence_result_v2.json` is produced by `tools/host/mode_convergence/analyse_convergence_v2.py` from `tools/host/mode_convergence/out/table.csv` and `tools/host/mode_convergence/out/cases/*.json` (its own `meta.script` and `meta.inputs`), and its `meta` states the campaign is closed at 72 records on disk, 70 used, 12 calibration records.
- The 12 calibration records are ALSO committed individually as `artifacts/mode_convergence_cases/<key>.json` (`open`/`pec_box` x `eps1_uniform`/`eps4.4_uniform` x dx 0.4/0.2/0.1333 mm, W = 6.4 mm, H = 2.4 mm, `status: ok`). Checked: for all 12, the record's `result.beta` equals the `beta` in `B7_calibration.rows`, and `result.k0 * sqrt(spec.eps_r)` equals the row's `exact` (this is also what `meta.calibration_precision_note` says `exact` is: `k0*sqrt(eps_r)`, k0 read from each record, never hardcoded).
- `max_abs_rel_dev` recomputed from the rows as `max |(beta - exact)/exact|` reproduces the stored `4.1484050521469134e-11` exactly; each row's stored `rel_dev` is reproduced by that expression.

## The four dx ladders and their two steps

Step = beta(dx fine) - beta(dx coarse); a NEGATIVE step means the coarse mesh over-predicts. All values in rad/m, full precision as stored/computed.

| closure | eps_r | beta(0.4) | beta(0.2) | beta(0.1333) | step 0.4 -> 0.2 | step 0.2 -> 0.1333 |
|---|---:|---:|---:|---:|---:|---:|
| `open` | 1.0 | 125.75070131725828 | 125.75070131754124 | 125.75070131188424 | 2.829665390891023e-10 | -5.657000201608753e-09 |
| `open` | 4.4 | 263.77689640996897 | 263.77689640982356 | 263.7768964113312 | -1.454054654459469e-10 | 1.507657998445211e-09 |
| `pec_box` | 1.0 | 125.75070131700963 | 125.75070131863761 | 125.75070131845965 | 1.6279813053188263e-09 | -1.779625335984747e-10 |
| `pec_box` | 4.4 | 263.7768964099342 | 263.776896409285 | 263.7768964113439 | -6.492086868092883e-10 | 2.058925474557327e-09 |

Same steps as relative quantities, divided by the FINER-mesh beta of each step:

| closure | eps_r | step 0.4 -> 0.2 / beta(0.2) | step 0.2 -> 0.1333 / beta(0.1333) |
|---|---:|---:|---:|
| `open` | 1.0 | 2.2502183775068193e-12 | -4.4985834214780086e-11 |
| `open` | 4.4 | -5.512441287505106e-13 | 5.7156559916990725e-12 |
| `pec_box` | 1.0 | 1.2946101200610497e-11 | -1.4152011220024153e-12 |
| `pec_box` | 4.4 | -2.461203750771086e-12 | 7.805556523595452e-12 |

### Calibration rows as stored (input (iii) is the max of the last column)

| key | dx [mm] | beta | exact | beta - exact | rel_dev |
|---|---:|---:|---:|---:|---:|
| `open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform` | 0.1333 | 125.75070131188424 | 125.75070131710089 | -5.216648446548788e-09 | -4.1484050521469134e-11 |
| `open__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform` | 0.1333 | 263.7768964113312 | 263.7768964099547 | 1.3765202311333269e-09 | 5.218501884994421e-12 |
| `open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform` | 0.2 | 125.75070131754124 | 125.75070131710089 | 4.403517550599645e-10 | 3.501783691444756e-12 |
| `open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform` | 0.2 | 263.77689640982356 | 263.7768964099547 | -1.311377673118841e-10 | -4.971541067344784e-13 |
| `open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform` | 0.4 | 125.75070131725828 | 125.75070131710089 | 1.573852159708622e-10 | 1.251565313930057e-12 |
| `open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform` | 0.4 | 263.77689640996897 | 263.7768964099547 | 1.4267698134062812e-11 | 5.409002201575817e-14 |
| `pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform` | 0.1333 | 125.75070131845965 | 125.75070131710089 | 1.3587566627393244e-09 | 1.0805161708903698e-11 |
| `pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform` | 0.1333 | 263.7768964113439 | 263.7768964099547 | 1.389196313539287e-09 | 5.266557960331131e-12 |
| `pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform` | 0.2 | 125.75070131863761 | 125.75070131710089 | 1.536719196337799e-09 | 1.2220362830921404e-11 |
| `pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform` | 0.2 | 263.776896409285 | 263.7768964099547 | -6.6972916101804e-10 | -2.538998563305429e-12 |
| `pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform` | 0.4 | 125.75070131700963 | 125.75070131710089 | -9.126210898102727e-11 | -7.25738369847298e-13 |
| `pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform` | 0.4 | 263.7768964099342 | 263.7768964099547 | -2.0520474208751693e-11 | -7.779481254059243e-14 |

`max_abs_rel_dev` over these 12 rows = `4.1484050521469134e-11`, worst row `open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform` (identical to the stored `worst` block). That row's absolute deviation `|beta - exact|` is `5.216648446548788e-09` rad/m; the two measures (relative and absolute) are NOT compared here.

## Largest and smallest step

Over the eight steps in the table above, computed by python3 on the absolute value:

- Largest: `open`, eps_r = 1.0, dx 0.2 -> 0.1333, `|step|` = `5.657000201608753e-09` rad/m.
- Smallest: `open`, eps_r = 4.4, dx 0.4 -> 0.2, `|step|` = `1.454054654459469e-10` rad/m.

Three of the eight steps have `|step|` greater than `1.507657998445211e-09` rad/m (one each in the `open`/eps_r=1.0, `pec_box`/eps_r=1.0 and `pec_box`/eps_r=4.4 ladders; none in `open`/eps_r=4.4). The largest is `3.7521773555027713` times `1.507657998445211e-09` rad/m.

## Cross-checks run

All checks below were executed in python3 against the committed JSON; all passed.

1. **12 rows = 2 closures x 2 eps_r x 3 dx.** Rows carry `key`, `dx_mm`, `eps_r`, `beta`, `exact`, `rel_dev`; distinct `closure` values `{open, pec_box}`, distinct `eps_r` `{1.0, 4.4}`, distinct `dx_mm` `{0.1333, 0.2, 0.4}`, 12 rows, one row per (closure, eps_r, dx); every key carries the prefix `W6.4mm_H2.4mm`. Matches `B7_calibration.n_records` = 12.
2. **Against `docs/design/analysis_mode_convergence_second_width_2026_12_13.md`:438.** The quoted "(ii) ... absolute delta-beta 1.454e-10 rad/m for dx 0.4 -> 0.2 and 1.508e-9 rad/m for 0.2 -> 0.1333" is the `open` / eps_r = 4.4 ladder in magnitude, rounded to 4 significant figures: my full-precision values are `-1.454054654459469e-10` rad/m for 0.4 -> 0.2 (formats as `1.454e-10`) and `1.507657998445211e-09` rad/m for 0.2 -> 0.1333 (formats as `1.508e-09`). The quoted line gives magnitudes, so no sign is claimed there; the stored steps are negative for 0.4 -> 0.2 and positive for 0.2 -> 0.1333.
3. **Against the gitignored `tools/host/mode_convergence/out/mesh_vs_width.md` (H = 2.4 mm, W = 6.4 mm).** Exact agreement, bit-for-bit, on all four rows: lines 25 and 26 (`open`, eps_r = 4.4) print beta 263.77689640996897 / 263.77689640982356 with Delta `-1.454054654459469e-10`, and beta 263.77689640982356 / 263.7768964113312 with Delta `1.507657998445211e-09`; lines 97 and 98 (`pec_box`, eps_r = 4.4) print beta 263.7768964099342 / 263.776896409285 with Delta `-6.492086868092883e-10`, and beta 263.776896409285 / 263.7768964113439 with Delta `2.058925474557327e-09`. Those four steps are exactly the four derived here from the committed JSON. The eps_r = 1.0 ladders do NOT appear in that artefact at all, for a stated reason: `tools/host/mode_convergence/analyse_second_width.py` `load()` keeps only the majority substrate eps_r (`if eps != substrate: continue`, header line "substrate eps_r: **4.4** (majority over the ok records; eps_r values present: 1.0, 4.4)"), and it reads the per-case record files under `tools/host/mode_convergence/out/` (gitignored), not `artifacts/mode_convergence_result_v2.json`. That artefact's `Delta-beta/beta [%]` column divides by beta(dx COARSE), a different convention from the relative columns above.
4. **max |rel_dev|.** Confirmed `4.1484050521469134e-11`, worst row `open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform` (beta 125.75070131188424, exact 125.75070131710089, stored rel_dev -4.1484050521469134e-11). Matches the design record's rounded "4.148e-11".

## What this note is and is not

- It is the committed-record basis for input (ii) of `T_id` for the uniform-fill control box (W = 6.4 mm, H = 2.4 mm, both closures, eps_r = 1.0 and 4.4): the eight steps above, derived from `artifacts/mode_convergence_result_v2.json` `B7_calibration` and cross-checked against the 12 committed case records. No other committed artefact states these steps at full precision; the only other place they appear is the gitignored `out/mesh_vs_width.md`, which additionally omits both eps_r = 1.0 ladders.
- It does NOT propose, freeze or bound `T_id`. The packet for the round-7 TE query will ask how the three inputs (i) repeatability, (ii) this mesh-convergence evidence, (iii) calibration-control resolution combine; nothing here chooses between them or states which is binding.
- The earlier design record quoted only the `open` / eps_r = 4.4 ladder, as a rounded pair of magnitudes. The other three ladders are not smaller: three of their steps exceed `1.507657998445211e-09` rad/m in magnitude: `pec_box`/eps_r=1.0 step 0.4 -> 0.2 at `1.6279813053188263e-09` rad/m, `pec_box`/eps_r=4.4 step 0.2 -> 0.1333 at `2.058925474557327e-09` rad/m, and `open`/eps_r=1.0 step 0.2 -> 0.1333 at `-5.657000201608753e-09` rad/m (`|step|` = `5.657000201608753e-09` rad/m). The third of those is the largest step in the set, `3.7521773555027713` times the largest quoted value.
- The steps are differences of stored betas, not convergence-order estimates; no mesh order is asserted here, and no claim is made about how the steps extrapolate to dx -> 0.
- The values are for the uniform-fill control box only. Nothing here says anything about mesh refinement at other widths, heights or eps_r values.
