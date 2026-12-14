# Erratum — `pec_box` cumulative interaction anchor at W = 25.6 mm (v1)

| Field | Value |
| --- | --- |
| Erratum | v1 — `docs/design/erratum_2026_12_14_pec_cumulative_interaction_anchor.md` |
| Date | 2026-12-14 |
| Issued under | TE ruling of 2026-12-14, mode-convergence round 6, question Q6 |
| Quantity | cumulative interaction term, `pec_box` closure, H1 = 4.0 mm, H2 = 8.8 mm, dx = 0.4 mm, cumulative from the W = 6.4 mm anchor, evaluated at W = 25.6 mm |
| Quoted (superseded) value | −0.48864534210471 rad/m |
| Corrected value | −0.2489244077027024 rad/m |
| Difference (corrected − quoted) | +0.2397209344020076 rad/m |
| Original text | preserved; this erratum does not edit it |
| Downstream consumers | none found (section 5) |
| Verdicts changed | none |
| Status | correction ACCEPTED by the TE (round-6 ruling, Q6(a)) |

This erratum is issued under Q6 of the TE ruling of 2026-12-14 (`docs/design/te_ruling_2026_12_14_mode_convergence_round6.md`). It corrects one number and nothing else.

## 1. Definition of the quantity

For a closure, with β(W, H) the resonant wavenumber (rad/m) of the case record at width W and height H:

    M(W1, W2; H1, H2) = β(W2, H2) − β(W1, H2) − β(W2, H1) + β(W1, H1)

The cumulative interaction term at W is M between the anchor width W1 = 6.4 mm and W2 = W, with H1 = 4.0 mm, H2 = 8.8 mm, at dx = 0.4 mm. It telescopes: the sum of M over any partition of [6.4, W] equals M(6.4, W; 4.0, 8.8).

## 2. Source records

Four `pec_box` case records of the second-width record set at dx = 0.4 mm, with the β values they carry:

| W (mm) | H (mm) | β (rad/m) |
| --- | --- | --- |
| 6.4 | 4.0 | 218.10538941902993 |
| 25.6 | 4.0 | 232.69746116309793 |
| 6.4 | 8.8 | 222.28581295463565 |
| 25.6 | 8.8 | 236.62896029100094 |

The four records, workspace-relative, in the order of the table above:

- `tools/host/mode_convergence/out/cases/pec_box__W6.4mm_H4.0mm_dx0.4mm.json`
- `tools/host/mode_convergence/out/cases/pec_box__W25.6mm_H4.0mm_dx0.4mm.json`
- `tools/host/mode_convergence/out/cases/pec_box__W6.4mm_H8.8mm_dx0.4mm.json`
- `tools/host/mode_convergence/out/cases/pec_box__W25.6mm_H8.8mm_dx0.4mm.json`

Each carries `result.beta` equal to the tabulated value, `spec.closure` = `pec_box`, `spec.dx_mm` = 0.4 and `status` = `ok`; they are the same records compared in `tools/host/mode_convergence/analyse_interaction.py`.

## 3. Calculation

    β(25.6, 8.8) − β(6.4, 8.8) = 236.62896029100094 − 222.28581295463565 = 14.34314733636529
    β(25.6, 4.0) − β(6.4, 4.0) = 232.69746116309793 − 218.10538941902993 = 14.59207174406800
    M(6.4, 25.6; 4.0, 8.8) = 14.34314733636529 − 14.59207174406800 = −0.24892440770271

The last line is the corrected value to the printed digits; the measured cumulative array of the interaction record carries −0.2489244077027024 rad/m, and the telescoping residual of that record is 0.0 exactly.

## 4. Why the quoted value is inconsistent

The measured cumulative ladder for `pec_box` at dx = 0.4 mm (cumulative values, rad/m, by W in mm):

| W (mm) | cumulative (rad/m) |
| --- | --- |
| 9.6 | +2.0191521785428107 |
| 12.8 | +1.7794313294589301 |
| 16.0 | +1.0375763033249825 |
| 19.2 | +0.4188487520380022 |
| 25.6 | −0.2489244077027024 |

Increments between successive widths: [6.4, 9.6] +2.0191521785428107; [9.6, 12.8] −0.2397208490838806; [12.8, 16.0] −0.7418550261339476; [16.0, 19.2] −0.6187275512869803; [19.2, 25.6] −0.6677731597407024 rad/m.

The quoted sub-rectangles [6.4, 12.8] = +1.77943132945893 and [12.8, 19.2] = −1.36058260142093 rad/m sum to +0.41884872803800 rad/m, which matches the measured cumulative at W = 19.2 mm (+0.4188487520380022) to 2.4e-8 rad/m. The discrepancy is therefore localised in the final interval: the quoted cumulative at W = 25.6 mm implies an increment of −0.48864534210471 − 0.41884872803800 = −0.90749407014271 rad/m over [19.2, 25.6] mm, where the measurement gives −0.6677731597407024 rad/m.

## 5. Downstream consumer review (Q6(b))

An audit of the record found no consumer of the quoted value other than a comparison target. `tools/host/mode_convergence/analyse_interaction.py` holds the quoted figure (the `EXPECTED_CUMULATIVE` entry for `pec_box`) and prints the difference against the measured cumulative; `artifacts/interaction_term.json` carries it as an input record only. No derived quantity, verdict or test depends on it: the tail ratio, the monotonicity statement and the documented cumulative array all run off the measured values. There is therefore nothing to recompute under Q6(b), and no verdict changes.

## 6. What changes and what does not

The cumulative interaction term for `pec_box` at W = 25.6 mm is −0.2489244077027024 rad/m; −0.48864534210471 must not be quoted. Subsequent citations quote the corrected value and this erratum. Nothing else changes: no measured record was edited; no definition, estimator, criterion or claim changed; no solver registration is required, because this is an arithmetic correction.

## 7. Origin of the quoted value

The record preserves no derivation that reproduces −0.48864534210471. The round-5 query (`docs/design/te_query_round5_interaction_term_2026_12_14.md`, "Disclosed discrepancy") stated that the earlier figure carried "the first interval with the wrong sign". That explanation does not reproduce: the first recorded increment is +2.0191521785428107 rad/m, and flipping its sign would move the cumulative by 4.0383043570856214 rad/m, not by 0.2397209344020076 rad/m. No single recorded interval sign flip reproduces the quoted value (the available changes are 2 x |increment|: 4.0383, 0.4794, 1.4837, 1.2375, 1.3355 rad/m). For completeness only: the required change, +0.2397209344020076, lies within 8.5e-8 rad/m of |increment [9.6, 12.8]| = 0.2397208490838806 rad/m. No mechanism is asserted, and none should be inferred from that near-coincidence.
