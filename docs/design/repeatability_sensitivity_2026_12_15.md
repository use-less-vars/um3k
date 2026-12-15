# Baseline-vs-repeat derived-quantity sensitivity study (2026-12-15) - record

Read-only record of the restricted baseline-versus-repeat derived-quantity sensitivity study authorised by the TE round-7 ruling.  Every number below was read from, and checked against, the committed analysis table
`docs/design/repeatability_sensitivity_2026_12_15.csv` (77 data rows) with python3.  Nothing here is rounded.

## 1. Authorisation

1.1 This is the work the TE round-7 ruling of 2026-12-15 accepted under question Q6: "A restricted, READ-ONLY baseline-versus-repeat DERIVED-QUANTITY SENSITIVITY STUDY is ACCEPTED."  The ruling is filed as
`docs/design/te_ruling_2026_12_15_repeatability_round7.md` and is the authority; it is recorded in section 17.1 of `docs/design/analysis_mode_convergence_second_width_2026_12_13.md` and in errata entry 10 of `tools/host/mode_convergence/README.md`.

1.2 The ruling rejected the three-sample proposal, because r1, r2 and r3 are bit-identical: section 17.1 states, quoting the ruling, "Do not treat the three bit-identical repeat generations as a 3x statistical sample."  Each derived quantity is therefore
computed twice - from the committed baseline records and from r1 - and the difference is reported as a baseline-to-repeat-generation sensitivity. The r2 and r3 columns carry the same inputs and give the same derived values as r1; they add no spread.

1.3 The method is the ruling's: compute the derived quantity from the baseline records, compute it once from a canonical repeat generation (r1), report the change, and record that r2 and r3 carry the same inputs.  The input hashes and the exact calculation
version are preserved and committed with it.

## 2. Calculation version

| artefact | lines | sha256 |
|---|---|---|
| `tools/host/mode_convergence/sensitivity_repeat.py` | 709 | `cd57d8c71734ef84dd0d436e51bd0843afaa36e527f95551558607f6612c16f0` |
| `docs/design/repeatability_sensitivity_2026_12_15.csv` (77 data rows) | 78 | `f89a88d6018e2cf12c258c7348f5459d7978815983ccea5210b9144627ecde49` |
| `docs/design/repeatability_sensitivity_2026_12_15_inputs.csv` (120 data rows) | 121 | `403ce783a52ecb7a9b0b08559a89ddb8b4eb765e2ea9203cf9c9f4ffe346b1a1` |

2.1 Reproduction: `cd /workspace && python3 tools/host/mode_convergence/sensitivity_repeat.py`, with no arguments.  The script is deterministic, uses the standard library only, writes exactly the two CSV files above and nothing else.  The three artefacts
listed here are committed together in commit `1e8fe45` on branch `ui/revive`.

2.2 The script asserts the eight dx-step baselines of section 11 bit-exactly (comparison on `repr` of the float) and exits non-zero on any mismatch.  The run recorded here passed all eight.

## 3. Inputs

3.1 Baseline records: `tools/host/mode_convergence/out/cases/*.json`.  Repeat generations: `tools/host/mode_convergence/out/repeat/2026_12_14/{r1,r2,r3}/cases/*.json`.  The script reads exactly 34 baseline records: the 30 case keys of the repeat selection (the
r1 key set) plus the 4 uniform-fill control-box records at dx = 0.1333 mm.

3.2 The two unsolved baseline records `open__W6.4mm_H8.8mm_dx0.1333mm.json` and `pec_box__W6.4mm_H8.8mm_dx0.1333mm.json` (status `skipped_budget`, result null) are never read: neither is in the selection.

3.3 The 30 selected keys are the repeat driver's selection (`tools/host/mode_convergence/run_repeatability.py`, `selection_tuples`):

- group A, 10 keys: dx 0.4 mm, H 4.0 mm, eps_r 4.4, W in {6.4, 9.6, 12.8, 16.0, 19.2} mm, both closures;
- group B, 8 keys: dx 0.4 mm, H 8.8 mm, eps_r 4.4, W in {6.4, 9.6, 12.8, 19.2} mm, both closures;
- group C, 4 keys: dx 0.2 mm, H 4.0 mm, eps_r 4.4, W in {6.4, 12.8} mm, both closures;
- group D, 8 keys: uniform-fill control box W 6.4 mm, H 2.4 mm, dx in {0.4, 0.2} mm, both closures, eps_r in {1, 4.4}.

3.4 The provenance table `..._inputs.csv` carries one row per (case key, generation), 30 x 4 = 120 rows, with the file sha256, spec hash, timestamp and beta of each input record.

## 4. Sign convention

4.1 This study uses `gap := beta(pec_box) - beta(open)`, the sign convention of section 17.1 Q6 and README errata entry 10(e).

4.2 The older analysis scripts use the NEGATIVE convention `beta(open) - beta(pec_box)`.  The two conventions must not be mixed: a gap from this table is not comparable in sign with a gap from those scripts without an explicit sign change.

## 5. Input identity: what differs between baseline and repeat

5.1 The record FILES differ in raw bytes in 30 of 30 keys: every key carries 4 distinct file sha256 values across the four generations, the per-run fields being `timestamp`, `wall_s` and `rss_mb_highwater`.  Within a key the `spec_hash` is identical across the
four generations in 30 of 30 keys.

5.2 `result.beta` is bit-identical across the four generations for 25 of the 30 keys.  Five keys differ, all at dx 0.4 mm: `open__W12.8mm_H4.0mm_dx0.4mm`, `open__W6.4mm_H8.8mm_dx0.4mm`, `open__W9.6mm_H8.8mm_dx0.4mm`, `pec_box__W6.4mm_H8.8mm_dx0.4mm`,
`pec_box__W9.6mm_H8.8mm_dx0.4mm`.

5.3 r2 and r3 reproduce r1 exactly on all 30 keys: `r2_equals_r1` and `r3_equals_r1` are true on every determined row of the table.  The study is a baseline-versus-ONE-repeat-generation sensitivity, not a three-sample statistic, and every value computed from
r2 or r3 equals the value computed from r1.

5.4 The five-record difference is the inter-session reproducibility observation of `docs/design/repeatability_result_2026_12_14.md` and README errata entry 10.  This study does not attribute its cause (section 12.2).

## 6. Row inventory

6.1 The analysis table holds 77 data rows in 16 columns: `quantity_id, kind, closure, eps, dx_mm, H_mm, W_mm, widths_mm, baseline, r1, r2, r3, change, r2_equals_r1, r3_equals_r1, note`.  Rows by kind: `record_beta` 30, `control_gap` 6, `closure_gap` 11,
`width_diff` 6, `width_step` 16, `dx_step` 4, `dx_step_undetermined` 4.

6.2 Every float is serialised with `repr` and round-trips exactly.  `change := value(r1) - value(baseline)`.  The `note` column carries `rel_change = change / baseline` and the r2 and r3 offsets from baseline for every row with a numeric baseline; for a row
whose repeat inputs do not exist it carries the reason text.

6.3 Over the 77 rows: 55 have `change` exactly `0.0`, 16 have a non-zero `change`, 6 have `change` equal to `NOT DETERMINED`.  That is 71 determined rows and 6 rows without repeat evidence.

## 7. `record_beta` (30 rows): the individual beta values

7.1 25 of the 30 rows have `change` exactly `0.0`; 5 are non-zero (section 5.2).  The largest absolute change is 4.717719548352761e-10 rad/m at `open__W9.6mm_H8.8mm_dx0.4mm` (baseline 243.7698952586891 rad/m, r1 243.76989525916088 rad/m).  The largest relative
change over these 30 rows is 1.9353167229063736e-12, at the same key.

## 8. `control_gap` (6 rows): closure gap on the uniform control box

8.1 Geometry: uniform-fill control box W 6.4 mm, H 2.4 mm, eps_r in {1, 4.4} by dx in {0.4, 0.2, 0.1333} mm.  Baseline is `beta(pec_box) - beta(open)` on that box.

| quantity_id | baseline | change (r1 - baseline) |
|---|---|---|
| `control_gap__eps1__dx0.4mm` | -2.4864732495188946e-10 | 0.0 |
| `control_gap__eps1__dx0.2mm` | 1.0963674412778346e-09 | 0.0 |
| `control_gap__eps1__dx0.1333mm` | 6.575405109288113e-09 | NOT DETERMINED |
| `control_gap__eps4.4__dx0.4mm` | -3.4788172342814505e-11 | 0.0 |
| `control_gap__eps4.4__dx0.2mm` | -5.385913937061559e-10 | 0.0 |
| `control_gap__eps4.4__dx0.1333mm` | 1.2676082405960187e-11 | NOT DETERMINED |

8.2 The four dx 0.4 mm and dx 0.2 mm rows use records present in all three repeat generations and have `change` exactly `0.0`.  The two dx 0.1333 mm rows need a control record that exists only in the baseline: their `r1`, `r2`, `r3`, `change`, `r2_equals_r1`
and `r3_equals_r1` are `NOT DETERMINED` and their baseline is filled.

## 9. `closure_gap` (11 rows): the eps_r 4.4 pairs of the selection

9.1 Each row pairs the `open` and `pec_box` records of one non-uniform geometry of the selection.  8 rows have `change` exactly `0.0`; the 3 non-zero rows, all at dx 0.4 mm:

| quantity_id | baseline | r1 | change |
|---|---|---|---|
| `closure_gap__eps4.4__dx0.4mm__H4mm__W12.8mm` | -13.354412969118584 | -13.35441296904051 | 7.807443580531981e-11 |
| `closure_gap__eps4.4__dx0.4mm__H8.8mm__W6.4mm` | -30.91338952755285 | -30.9133895274513 | 1.0155076779483352e-10 |
| `closure_gap__eps4.4__dx0.4mm__H8.8mm__W9.6mm` | -13.332770844487271 | -13.332770844682813 | -1.9554136088117957e-10 |

9.2 Every non-zero closure-gap change is at or below 1.9554136088117957e-10 rad/m in magnitude.

## 10. `width_diff` (6 rows) and `width_step` (16 rows): PARTIAL width ladders

10.1 The width ladders available in the 30-case selection are PARTIAL: eps_r 4.4 only, dx 0.2 mm and 0.4 mm only, H 4.0 mm and 8.8 mm only, W in {6.4, 9.6, 12.8, 16.0, 19.2} mm only.  Wherever a ladder is named in this record it is a PARTIAL width ladder.

10.2 `width_diff` is `beta(W_max) - beta(W_min)` for each (closure, eps_r, dx, H) group: 6 rows, 4 with `change` exactly `0.0` and 2 non-zero.

| quantity_id | baseline | r1 | change |
|---|---|---|---|
| `width_diff__open__eps4.4__dx0.4mm__H8.8mm` | -15.539762954429506 | -15.539762954047404 | 3.821014615823515e-10 |
| `width_diff__pec_box__eps4.4__dx0.4mm__H8.8mm` | 13.810318788826123 | 13.810318789106674 | 2.8055069378751796e-10 |

10.3 `width_step` is the adjacent-width step `beta(W_next) - beta(W_prev)` in ascending width within the same PARTIAL ladder: 16 rows, 10 with `change` exactly `0.0` and 6 non-zero.

| quantity_id | baseline | r1 | change |
|---|---|---|---|
| `W:open_dx0.4_H4.0_9.6to12.8` | -2.980117908819608 | -2.9801179088976824 | -7.807443580531981e-11 |
| `W:open_dx0.4_H4.0_12.8to16` | -0.8461530474037033 | -0.8461530473256289 | 7.807443580531981e-11 |
| `W:open_dx0.4_H8.8_6.4to9.6` | -9.429307223499393 | -9.42930722264552 | 8.538734164176276e-10 |
| `W:open_dx0.4_H8.8_9.6to12.8` | -3.8587088517736845 | -3.8587088522454565 | -4.717719548352761e-10 |
| `W:pec_box_dx0.4_H8.8_6.4to9.6` | 8.151311459566188 | 8.151311460122969 | 5.567812877416145e-10 |
| `W:pec_box_dx0.4_H8.8_9.6to12.8` | 3.4445875169263616 | 3.444587516650131 | -2.7623059395409655e-10 |

10.4 The largest absolute change of any quantity in this study is 8.538734164176276e-10 rad/m, at `W:open_dx0.4_H8.8_6.4to9.6`.

## 11. `dx_step` (4 rows) and `dx_step_undetermined` (4 rows)

11.1 Both kinds are steps between the uniform control-box records of one closure at one eps_r, W 6.4 mm, H 2.4 mm: `beta(dx_finer) - beta(dx_coarser)`.  `dx_mm` names the finer endpoint of the pair.

11.2 `dx_step`, 4 rows, dx 0.4 mm -> 0.2 mm, both closures and both eps_r; `change` is exactly `0.0` on all four.  `dx_step_undetermined`, 4 rows, dx 0.2 mm -> 0.1333 mm: the pair needs the baseline-only dx 0.1333 mm control record, so `r1`, `r2`, `r3` and
`change` are `NOT DETERMINED` and the baseline is filled.

| quantity_id | kind | baseline | change |
|---|---|---|---|
| `S:open_eps1.0_0.4to0.2` | dx_step | 2.829665390891023e-10 | 0.0 |
| `S:pec_box_eps1.0_0.4to0.2` | dx_step | 1.6279813053188263e-09 | 0.0 |
| `S:open_eps4.4_0.4to0.2` | dx_step | -1.454054654459469e-10 | 0.0 |
| `S:pec_box_eps4.4_0.4to0.2` | dx_step | -6.492086868092883e-10 | 0.0 |
| `S:open_eps1.0_0.2to0.1333` | dx_step_undetermined | -5.657000201608753e-09 | NOT DETERMINED |
| `S:pec_box_eps1.0_0.2to0.1333` | dx_step_undetermined | -1.779625335984747e-10 | NOT DETERMINED |
| `S:open_eps4.4_0.2to0.1333` | dx_step_undetermined | 1.507657998445211e-09 | NOT DETERMINED |
| `S:pec_box_eps4.4_0.2to0.1333` | dx_step_undetermined | 2.058925474557327e-09 | NOT DETERMINED |

11.3 The eight dx-step baselines above have absolute values from 1.454054654459469e-10 to 5.657000201608753e-09 rad/m, a span of a factor 38.90500390930414.  They are the same eight-step control-box record that section 17.2 of the analysis record points to.

## 12. Largest row-wise relative change

12.1 Computed over the 71 determined rows as `|change| / |baseline|`, the largest row-wise relative change is 1.2226160950661583e-10 at `W:open_dx0.4_H8.8_9.6to12.8` (baseline -3.8587088517736845 rad/m, change -4.717719548352761e-10 rad/m).  The largest among
the `record_beta` rows is 1.9353167229063736e-12 (section 7.1).  The two figures are relative to different baselines; neither is a bound.

12.2 The cause of the five-record baseline-versus-repeat offset is not attributed by this study.  It is an observed inter-session reproducibility difference; no accuracy bound, no standard deviation and no universal repeatability guarantee is derived from it
here.

## 13. The Q5 sensitivity-check rule applied to the derived quantities

13.1 The ruling requires a sensitivity check for any derived quantity whose margin is comparable to the affected records' session differences.  The largest observed session difference of the affected records is 4.717719548352761e-10 rad/m (section 7.1).
Taking one order of magnitude of that scale, a magnitude at or below 4.717719548352761e-09 rad/m, twelve rows of the table fall in the band.

13.2 Eight of them are rows for which the sensitivity check WAS performed here, each with `change` exactly `0.0`; they are demonstrably insensitive and per the ruling not reopened:

| quantity_id | baseline | change |
|---|---|---|
| `control_gap__eps1__dx0.4mm` | -2.4864732495188946e-10 | 0.0 |
| `control_gap__eps1__dx0.2mm` | 1.0963674412778346e-09 | 0.0 |
| `control_gap__eps4.4__dx0.4mm` | -3.4788172342814505e-11 | 0.0 |
| `control_gap__eps4.4__dx0.2mm` | -5.385913937061559e-10 | 0.0 |
| `S:open_eps1.0_0.4to0.2` | 2.829665390891023e-10 | 0.0 |
| `S:pec_box_eps1.0_0.4to0.2` | 1.6279813053188263e-09 | 0.0 |
| `S:open_eps4.4_0.4to0.2` | -1.454054654459469e-10 | 0.0 |
| `S:pec_box_eps4.4_0.4to0.2` | -6.492086868092883e-10 | 0.0 |

13.3 Four further rows in the band cannot be checked, because no dx 0.1333 mm control repeat record exists in the selection.  For these the recorded value stands as recorded, with no new classification:

| quantity_id | baseline | change |
|---|---|---|
| `control_gap__eps4.4__dx0.1333mm` | 1.2676082405960187e-11 | NOT DETERMINED |
| `S:pec_box_eps1.0_0.2to0.1333` | -1.779625335984747e-10 | NOT DETERMINED |
| `S:open_eps4.4_0.2to0.1333` | 1.507657998445211e-09 | NOT DETERMINED |
| `S:pec_box_eps4.4_0.2to0.1333` | 2.058925474557327e-09 | NOT DETERMINED |

13.4 The remaining two dx 0.1333 mm quantities (`control_gap__eps1__dx0.1333mm`, baseline 6.575405109288113e-09, and `S:open_eps1.0_0.2to0.1333`, baseline -5.657000201608753e-09) lie above the band and are untouched by this rule; their repeat inputs are absent
for the reason given in 13.3.

13.5 No universal floor results from this and no resolved/unresolved classification is made anywhere in this study.  README errata entry 10(e) (no `T_id` frozen, the floor stays open) and 10(f) (the permitted terms for the observed maximum) remain as recorded
and are not amended here.

## 14. What `NOT DETERMINED` means

14.1 The six `NOT DETERMINED` rows (section 6.3) are quantities whose repeat-generation input record is outside the repeat selection: the two dx 0.1333 mm uniform-box closure gaps and the four dx 0.2 mm -> 0.1333 mm uniform-box dx steps.  Their baseline is
filled from the committed baseline records; `r1`, `r2`, `r3`, `change`, `r2_equals_r1` and `r3_equals_r1` are `NOT DETERMINED`.

14.2 `NOT DETERMINED` is not a statement of insensitivity, of small change or of agreement: no repeat record exists, so no sensitivity was measured for these six quantities and none is inferred.

## 15. Scope limits

15.1 The 30-case selection contains no W = 25.6 mm record and no dx = 0.1333 mm repeat record.  There is therefore no complete W = 25.6 mm quantity and no dx = 0.1333 mm repeat sensitivity in this study.

15.2 This study does NOT revalidate the 72-record width-independence verdicts, nor the route C tail, nor any conclusion that draws on a record outside the 30-case selection.

15.3 The width ladders here are PARTIAL - eps_r 4.4, dx 0.2 mm and 0.4 mm, H 4.0 mm and 8.8 mm, W in {6.4, 9.6, 12.8, 16.0, 19.2} mm - and every width quantity in sections 10 and 13 is a PARTIAL width-ladder quantity.

15.4 The cause of the five-record baseline-versus-repeat offset is not attributed (section 12.2).

15.5 No noise floor is defined, none is raised, and no resolved/unresolved classification is made anywhere in this study.

15.6 Every row is a two-generation comparison, baseline against r1.  A zero `change` is a statement about this baseline record and this repeat generation for this quantity and geometry; it is not a repeat-to-repeat spread and not an uncertainty.

## 16. What this study does not do

16.1 This study modified no baseline record, no prior verdict, no frozen acceptance criterion and no committed artefact.  It adds the script and the two CSV tables of section 2 and this record, and edits nothing else.  Baseline values are preserved as recorded
and are never overwritten with repeat values.

16.2 No solver was run for this study; no further acquisition is performed or required by it; no solver-physics decision is taken here.  Every number is a baseline-to-repeat-generation sensitivity, and the record is read-only.

## 17. Durable pointers

17.1 Script: `tools/host/mode_convergence/sensitivity_repeat.py` (version and hash in section 2).

17.2 Tables: `docs/design/repeatability_sensitivity_2026_12_15.csv` (analysis) and `docs/design/repeatability_sensitivity_2026_12_15_inputs.csv` (input hashes and betas).

17.3 Authorisation and its binding conditions: section 17 (in particular 17.1 and 17.2) of `docs/design/analysis_mode_convergence_second_width_2026_12_13.md`, and the filed ruling `docs/design/te_ruling_2026_12_15_repeatability_round7.md`.

17.4 The repeatability observation this study builds on: `docs/design/repeatability_result_2026_12_14.md`, and errata entry 10 of `tools/host/mode_convergence/README.md`.
