# Q3 - Windowed re-fit: the far window is the right one, alpha is real decay, and the window choice is worth 2.9e-3 in eps_eff

**Branch** `sparams/one-port-contract` - **code** `bdf2774` (`tools/host/c9/refit_windows.py`, `estimator_benchmark.py` lowgam stage) - **data** `tools/host/c9/out/refit_windows.csv`, `out/estimator_benchmark_lowgam.csv`

---

## 0. Verdict

1. **Q2 is answered, and the answer changed again.** The 0.10-0.17 % gap between the far-window beta and the whole-record beta is **not** far-window bias. At the backward amplitudes the captures actually show (|Gamma| = 2e-5 ... 2.3e-4) the far-window estimator's beta bias is **<= 44 ppm** - thirty times smaller than the gap it was accused of. The gap is the **whole-record fit being contaminated by the near-port region**, which pushes beta up by +0.13 ... +0.22 rad/m in all six boxes regardless of clearance. **The far window is the trustworthy one; `study_beta` is biased high by ~1426 ppm.**

2. **alpha is real decay in the recorded field**, not a standing-wave artefact. It is measured at 597 sigma in the base box, and it is independently recovered to 1.6 % from the residual of a lossless model that cannot fit the data.

3. **Its mechanism is lateral leakage into the side PML.** alpha collapses 10x from n_clean 18 to 30 and is at the noise floor by 45. Moving the far-end PML out by 40 cells changes alpha by 1.5 %, which excludes the far absorber.

4. **Loud consequence.** The choice of fitting window moves beta by 1426 ppm, i.e. eps_eff by **2.85e-3** - larger than the entire "excess eps_eff over 1" that downstream work has been arguing about. No eps_eff statement at the 1e-3 level survives until the window is settled.

---

## 1. What was run

`tools/host/c9/refit_windows.py` (new) takes the six Campaign A captures - xbase and the variants xpad40, pml12, nc30, nc45, nc60 - and re-fits each over six nested windows, all anchored at the far end (cutoff cell 423, last station 405):

| n_win | 100 | 150 | 200 | 250 | 300 | 406 |
|---|---|---|---|---|---|---|
| span (mm) | 26.67 | 39.73 | 53.07 | 66.40 | 79.73 | 108.0 |

Four estimators per cell:

- `far` - `far_window.fit_far`, the same estimator used for the numbers previously quoted;
- `line1`, `line2` - `emfit.ports.fit_line(..., n_wave=1|2)`, least squares with the backward wave present;
- `beta2` - `fit_beta(..., n_wave=2)`, the lossless diagnostic that `study_beta` uses.

144 rows to `out/refit_windows.csv`. The inputs are the six distinct npz captures; three further copies under `regress/` are byte-identical duplicates and were skipped.

The driver reproduces three independent numbers exactly: `far` at n_win = 150 is bit-identical to a fresh `far_window.fit_far` call; `beta2` at n_win = 406 reproduces `study_beta` for all six boxes; and shifting the station x-origin leaves beta and alpha unchanged to 3.6e-12 and 1.9e-10.

---

## 2. alpha vs window (line2 estimator, 1/m)

| box | 100 | 150 | 200 | 250 | 300 | 406 |
|---|---|---|---|---|---|---|
| xbase (nc18) | 0.7206 | 0.7464 | 0.7547 | 0.7669 | 0.7880 | 0.9322 |
| xpad40 (nc18) | 0.7562 | 0.7580 | 0.7629 | 0.7714 | 0.7916 | 0.9341 |
| pml12 (nc18) | 0.6590 | 0.6788 | 0.6860 | 0.6972 | 0.7192 | 0.8738 |
| nc30 | 0.0700 | 0.0751 | 0.0824 | 0.0930 | 0.1164 | 0.2372 |
| nc45 | -0.0071 | -0.0004 | 0.0135 | 0.0326 | 0.0652 | 0.1869 |
| nc60 | 0.0139 | 0.0327 | 0.0556 | 0.0848 | 0.1196 | 0.2305 |

`line2` agrees with `far` to better than 1 % in every one of the 36 cells, so nothing below depends on the choice between these two.

Two things to read off:

- alpha rises monotonically with window length in **every** box. That is not physical decay accumulating; it is the two-wave model being forced to compromise over regions that behave differently. The shortest window is the cleanest.
- The ordering between boxes is stable at every window: the three nc18 boxes sit at 0.66-0.76, nc30 at 0.070, nc45 near 0, nc60 at 0.033.

Reference numbers from the `far` estimator at n_win = 150, i.e. the values previously quoted: 0.746013240593, 0.756948741474, 0.677666396833, 0.0742164209343, -0.002069298648, 0.0290987661261.

---

## 3. beta vs window (line2, rad/m)

| box | 100 | 150 | 200 | 250 | 300 | 406 |
|---|---|---|---|---|---|---|
| xbase | 129.6214 | 129.6252 | 129.6270 | 129.6358 | 129.6540 | 129.8105 |
| xpad40 | 129.6181 | 129.6200 | 129.6244 | 129.6339 | 129.6526 | 129.8097 |
| pml12 | 129.4172 | 129.4187 | 129.4219 | 129.4322 | 129.4527 | 129.6415 |
| nc30 | 128.9252 | 128.9349 | 128.9479 | 128.9684 | 128.9977 | 129.1516 |
| nc45 | 128.8974 | 128.9152 | 128.9350 | 128.9604 | 128.9869 | 129.1172 |
| nc60 | 128.9546 | 128.9697 | 128.9828 | 128.9968 | 129.0061 | 129.1022 |

The 100 / 150 / 200 columns in the base box are 129.6214 / 129.6252 / 129.6270 - a spread of **14 ppm** across a doubling of the window length. Over the same cells the fit's own sigma is 4e-4 ... 1.3e-3 rad/m (4-10 ppm). So the pure-propagation region is a clean, consistent two-wave field with beta reproducible to ~10 ppm.

The whole-record value, 129.8105, differs from it by **+1426 ppm**, which is about nine times the whole-record sigma (0.0085 rad/m). That is a systematic, not a fluctuation.

The same statement holds in every box. Adding the near-port stations (n_win 150 -> 406) raises beta by:

| box | delta beta (rad/m) | relative (ppm) |
|---|---|---|
| xbase | +0.1853 | +1430 |
| xpad40 | +0.1897 | +1460 |
| pml12 | +0.2228 | +1723 |
| nc30 | +0.2167 | +1680 |
| nc45 | +0.2021 | +1566 |
| nc60 | +0.1325 | +1027 |

That range, 1027-1723 ppm, i.e. 0.10-0.17 %, is exactly the discrepancy that was recorded as Q2. It is present in every box, at three different clearances and two different PML positions, so it is a property of the near-port region - not of the clearance, and not of the far window.

---

## 4. The backward amplitude, and why the standing-wave story dies

At n_win = 150 the fitted backward amplitude is 2.0e-5 ... 2.3e-4, i.e. -94 to -73 dB. The largest over all 36 cells is 1.14e-3 (pml12, full record).

That cannot manufacture a 0.75 /m decay. From section 6, `FAR150`'s alpha fabrication at |Gamma| = 3e-4 is +/-0.0056 /m in the worst phase (theta = 0 or 180) and +/-0.0024 in quadrature; at 1e-4 it is +/-0.0019 +/-0.0008. At the 2.3e-4 we actually measure the fabrication is about 0.0043 /m - **0.6 % of the 0.746 measured**.

A decay of 0.746 /m is roughly 175x the largest thing a standing wave at that amplitude can fake. The decay is in the recorded field.

---

## 5. A cross-check that does not go through the estimator at all

`beta2` fits a **lossless** model with a free backward amplitude. It has no alpha column. If the field were a decaying exponential plus a standing wave, it would fit: the decay would be reproduced as the interference of two lossless waves. It does not fit.

| cell | beta2 residual | line2 residual |
|---|---|---|
| xbase / n_win 150 | 8.4234e-3 | 2.4173e-4 |

35x worse. And the size of the residual is exactly the size alpha predicts: for an exponential plus a tiny backward wave, the least-squares residual of the lossless model is alpha * span / sqrt(12). Inverting, alpha = residual * sqrt(12) / span:

| box | line2 alpha | alpha from beta2 residual | ratio |
|---|---|---|---|
| xbase | 0.7464 | 0.7345 | 0.984 |
| xpad40 | 0.7580 | 0.7456 | 0.984 |
| pml12 | 0.6788 | 0.6681 | 0.984 |
| nc30 | 0.0751 | 0.0745 | 0.991 |
| nc45 | -0.0004 | 0.0140 | not meaningful (null) |
| nc60 | 0.0327 | 0.0365 | 1.116 |

Two estimators with different designs - one with a free alpha and a backward column, one with neither - agree on the decay to 1.6 % in all six boxes. That is not something a fitting artefact does.

---

## 6. The lowgam benchmark

The earlier benchmark stage sampled |Gamma| = 0.02 ... 0.2, two to three orders of magnitude above what the captures show, and the conclusion "far-window alpha is not admissible" was drawn there. The new `lowgam` stage samples the range we are actually in: |Gamma| in {0, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3} x theta in {0, 90, 180, 270} x beta in {129.15, 122.45} x alpha in {0, 0.074, 0.746}. 144 cells x 12 estimators = 1728 rows, 200 s.

Maximum error over the whole stage:

| estimator | max abs alpha err (1/m) | max beta err (ppm) |
|---|---|---|
| FAR100 | 0.0571 | 466 |
| FAR150 | 0.0188 | 145 |
| FAR200 | 0.0136 | 111 |
| FAR250 | 0.00904 | 70 |
| FAR300 | 0.00624 | 51 |
| LINE2_100 | 6.9e-15 | 0 |
| LINE2_150 | 6.5e-15 | 0 |
| LINE2_200 | 2.9e-15 | 0 |
| LINE2_250 | 3.8e-15 | 0 |
| LINE2_300 | 5.2e-16 | 0 |
| LINE2_full | 6.1e-16 | 0 |
| N2_full | no alpha column | 3.80 |

Three readings:

- The two-wave joint fit with free alpha is **exact to machine precision** at every window from 100 to 406. Its error on synthetic data is not a bias at all; what remains on real data is statistical. A windowed `line2` number therefore needs no bias correction.
- `FAR150` is unbiased enough **for beta** at our |Gamma|: <= 44 ppm at |Gamma| = 3e-4, against a 1426 ppm effect. It is **not** generally admissible as an alpha instrument - at the top of the sampled range its fabrication is comparable to the window drift it would be used to measure - but against the 0.746 it measures on nc18 the fabrication is 0.6 %.
- The whole-record lossless `N2_full` is unbiased for beta to 3.8 ppm on synthetic data. So `study_beta`'s 1426 ppm gap to the far window is **not** estimator error on a two-wave field. It has to come from the near-port field not being that field.

Explicit numbers at beta = 129.15, alpha = 0.746, i.e. the real-data slice:

| estimator | |Gamma| | alpha fabrication (1/m) | beta bias (ppm) |
|---|---|---|---|
| FAR150 | 1e-4 | +/-0.001875 (th 0/180), +/-0.000816 (th 90/270) | +/-6.3 (th 0/180), +/-14.5 (th 90/270) |
| FAR150 | 3e-4 | +/-0.005624 (th 0/180), +/-0.002448 (th 90/270) | +/-19.0 (th 0/180), +/-43.5 (th 90/270) |
| LINE2_150 | 1e-4 | <= 9e-16 | 0 exactly |
| LINE2_150 | 3e-4 | <= 9e-16 | 0 exactly |

---

## 7. Mechanism of alpha: lateral leakage, with a discriminating test

alpha falls by 10x from n_clean 18 to 30, is at the noise floor by 45 (alpha/sigma = 0.5) and only 2.6 sigma at 60. Signal-to-noise at n_win = 150: xbase 597 sigma, nc30 157 sigma, nc60 32 sigma, nc45 0.5 sigma.

Under the hypothesis that the strip mode's evanescent tail reaches the side PML, the leakage rate falls as exp(-2 * gamma_lat * d) with d the clearance. Fitting through alpha(18) = 0.746 and alpha(30) = 0.074 gives gamma_lat about 360 /m, an e-folding of about 10 cells for the field, and predicts

alpha(45) about 0.004 /m, alpha(60) about 2e-4 /m.

Both are inside the +/-0.03 /m noise floor. nc45 and nc60 therefore **cannot** confirm or refute the hypothesis - they only show that the leakage is gone by then. The hypothesis is stated as such, with its prediction on record.

The discriminating datum is xpad40, which moves the **far-end** PML out by 40 cells and leaves everything else alone. If alpha came from the far absorber, alpha would change. It changes by 1.5 % (0.7580 against 0.7464). The far-end absorber is excluded; what remains is the sides.

---

## 8. The plateau, restated

The earlier position (TE brief, first and second errata) was "no plateau is established" for n_clean. That was written while alpha was being dismissed as an artefact. With alpha measured by an estimator that is unbiased at machine precision on synthetic data, and with a mechanism that predicts its collapse, the clearance scan **does** support a plateau in alpha at n_clean >= 30:

| n_clean | 18 | 30 | 45 | 60 |
|---|---|---|---|---|
| alpha (1/m) | 0.746 | 0.075 | -0.000 | 0.033 |
| noise floor | +/-0.03 | +/-0.03 | +/-0.03 | +/-0.03 |

This is a change of position, and it is justified by the estimator benchmark and by the lossless-model inversion, not by preference.

Note that the beta column does **not** plateau: 129.15 / 129.12 / 129.10 at nc30 / nc45 / nc60, and 129.63 at nc18. It is still moving, and near the port it is still contaminated.

---

## 9. Consequence for eps_eff

eps_eff is defined as (beta * c / omega)^2. A relative change in beta of 1426 ppm gives a relative change in eps_eff of 2 * 1426e-6 = **2.85e-3**.

The excess of eps_eff over 1 that the downstream argument has been about is quoted at the 1e-3 ... 5e-3 level. The choice of fitting window - far window against whole record - is therefore **larger than the effect itself**. Every eps_eff statement at that level, in any earlier document, is dominated by an unstated free parameter: where the fit starts.

The far window is the correct choice. It is uncontaminated by the launch region, its beta is reproducible to 10 ppm across a doubling of the window, and its estimator bias is <= 44 ppm at the amplitudes present.

---

## 10. What is NOT claimed

- **Not** that beta is validated. It is measured precisely *inside a numerical experiment*, and Campaign A is not a physical measurement.
- **No** reflection coefficient, characteristic impedance or |Gamma| as a physical quantity. The |Gamma| in this document is a fit residual of a numerical PML, nothing more.
- **Not** that the lateral-leakage mechanism is proven. Section 7 is a hypothesis with a prediction that the existing boxes cannot test.
- **Not** that the box is frozen, and **not** that the box-width question is closed.
- **No** eps_eff value as validated. Any Campaign A eps_eff also carries the 6.1465 GHz against 5.83 GHz normalisation caveat from Q1.
- **Not** that the window effect is understood in mechanism. It is localised to the near-port region by six boxes; it is not explained.
- **No** claim of physical dispersion.

Campaign B stores only scalars - every solve directory holds `MANIFEST.json` and `run.log`, no station data - so none of this can be re-derived for Campaign B from what is on disk. The re-estimation is Campaign A only, and no cross-campaign estimator comparison is possible from stored data.

---

## 11. Next step

Two candidates, in order:

1. **Re-run one Campaign B box recording station data**, so the same estimators can be applied to a second, independently executed solve. Everything above rests on one campaign and one code path. A second path agreeing with the first to 0.1 % on beta in the far window would make that beta trustworthy in a way nothing here is.
2. **Characterise the near-port contamination instead of avoiding it**: fit beta over a sliding window across the whole record and locate where it settles. That turns "the near-port region contaminates the fit" into a number, and would let a longer record be used again.

---

## ERRATA (later, fourth): section 8 is WITHDRAWN

Section 8 claimed that the clearance scan supports a plateau in `alpha` at n_clean >= 30. **That claim is withdrawn.** The mechanism in section 7 survives. The plateau does not.

The withdrawal is recorded with its evidence in `docs/analysis/c12_clearance_plateau.md`, section 6. In summary:

1. The values section 8 rests on are `alpha` = 0.0742164209343 / -0.002069298648 / 0.0290987661261 /m at n_clean = 30 / 45 / 60, from `far` at n_win = 150. Against the +/-0.03 /m floor that section 8 itself states, those three span 0.0763, which is 2.54 times the floor. One of them is negative, i.e. unphysical gain. A quantity that runs 0.074 -> -0.002 -> 0.029 is at the floor, oscillating. It has not stopped changing.

2. The justification sentence in section 8 - that `alpha` is "measured by an estimator that is unbiased at machine precision on synthetic data" - does not hold. Section 6 of this same document gives `far`'s own `alpha` fabrication as +/-0.005624 /m at |Gamma| = 3e-4 for theta = 0/180 and +/-0.002448 /m for theta = 90/270, the same order as the scatter section 8 read as a plateau. The machine-precision figure of <= 9e-16 belongs to LINE2_150, and `docs/analysis/c6_estimator_benchmark.md` has since shown that such exactness holds only inside the two-wave family, while the real capture sits 2.968 percent outside it.

3. Section 9 stands, and this errata strengthens it rather than weakening it. Section 9 argued that the choice of fitting window moves beta by 1426 ppm, hence `eps_eff` by 2.85e-3, which is larger than the entire excess over 1 that downstream work was arguing about, so that no `eps_eff` statement at the 1e-3 level survives until the window is settled. `docs/analysis/c12_clearance_plateau.md` confirms this from the other side: the far-minus-whole-record gap is not a constant, it runs from -2832.626 ppm at xbase to -2020.970 ppm at nc60, so the window cannot be settled by a single decision either.

What section 8 got right, and what this errata does not touch: `alpha` collapses by a factor of 10 from n_clean = 18 to 30; `alpha`(30) = 0.0742 /m is 157 times its formal fit standard error; and xpad40 excludes the far absorber by changing `alpha` by 1.5 percent while moving only the far PML out by 40 cells. The decay at 30 cells of clearance is real. Only the claim that it has stopped changing beyond 30 is withdrawn.

---

## Dated correction - 2026-12-10 - the "+1426 ppm" figure above is historical, not a recomputation

This section is appended. Nothing above it is edited. The +1426 ppm figure at line 74, and the values 129.8105 and 129.6252 it is derived from, are preserved exactly as written.

A later ledger document, `docs/analysis/c6_estimator_benchmark.md` (table at lines 194-199), records a DIFFERENT pair of betas for the same two estimators: `study_beta` 129.806783904 on 406 stations and `beta_far` 129.625592238 on 150 stations, and states their gap as 0.181191665 rad/m = 0.13978 % (1397.8 ppm of `beta_far`).

Recomputed exactly for that pair:

| quantity | value |
|---|---|
| beta_whole (`study_beta`, 406 stations) | 129.806783904 |
| beta_far (`beta_far`, 150 stations) | 129.625592238 |
| difference | 0.181191666 rad/m (0.181191665516619 rad/m if taken from the full-precision `BETA_WHOLE_LEDGER`; C6's quoted 0.181191665 is that value rounded) |
| ppm of beta_far (`1e6*(W-F)/F`) | 1397.807816 |
| ppm of beta_whole (`1e6*(W-F)/W`) | 1395.856677 |

Candidate pairs, and the ppm each yields under both conventions. `W1` = 129.806783904 (C6 line 196), `W2` = 129.8105 (this document, line 74 / column 406 above), `W3` = 129.80678390351662 (`BETA_WHOLE_LEDGER`); `F1` = 129.625592238 (C6 line 197), `F2` = 129.6252 (this document, the "150" column), `F3` = 129.6214 (the "100" column), `F4` = 129.6270 (the "200" column).

| pair | W | F | ppm, denominator = F | ppm, denominator = W |
|---|---|---|---|---|
| W1 / F1 | 129.806783904 | 129.625592238 | 1397.807816 | 1395.856677 |
| W1 / F2 | 129.806783904 | 129.6252 | 1400.837985 | 1398.878383 |
| W1 / F3 | 129.806783904 | 129.6214 | 1430.195199 | 1428.152662 |
| W1 / F4 | 129.806783904 | 129.6270 | 1386.932537 | 1385.011620 |
| W2 / F1 | 129.8105 | 129.625592238 | 1426.475735 | 1424.443801 |
| W2 / F2 | 129.8105 | 129.6252 | 1429.505991 | 1427.465421 |
| W2 / F3 | 129.8105 | 129.6214 | 1458.864046 | 1456.738862 |
| W2 / F4 | 129.8105 | 129.6270 | 1415.600145 | 1413.599054 |
| W3 / F1 | 129.80678390351662 | 129.625592238 | 1397.807812 | 1395.856673 |
| W3 / F2 | 129.80678390351662 | 129.6252 | 1400.837981 | 1398.878380 |
| W3 / F3 | 129.80678390351662 | 129.6214 | 1430.195196 | 1428.152658 |
| W3 / F4 | 129.80678390351662 | 129.6270 | 1386.932533 | 1385.011616 |

Reading that table: NO candidate pair reproduces 1426 ppm to within 0.05 ppm under either convention (the closest is W2 / F1 under the far denominator, 1426.475735 ppm, i.e. 0.476 ppm high). 1397.8 ppm is reproduced by exactly two entries, both under the far denominator: W1 / F1 at 1397.807816 ppm and W3 / F1 at 1397.807812 ppm. 1430 ppm is not reproduced to within 0.05 ppm by any entry either: the closest are W1 / F3 and W3 / F3 under the far denominator at 1430.195199 and 1430.195196 ppm, while the pair behind this document's own +1430 row (W2 / F2, far denominator, i.e. 129.8105 minus 129.6252 over 129.6252) is exactly 1429.505991 ppm and matches 1430 only as a rounded integer.

Consequently 1426 ppm is recorded as a HISTORICAL engineering relevance threshold, not an exact reproduction of the current primary capture's whole-record-versus-far-window discrepancy. It is not changed here, and it remains the frozen decision threshold used by `docs/analysis/p1_spatial_2beta_prereg.md`.

The practical consequence is nil for the P1 outcome. `Gamma+` = 3.421743753572897e-04 is approximately 4.09x smaller than the recomputed discrepancy and 4.17x smaller than the frozen threshold, so `B_DETECTED_BUT_INSUFFICIENT` is unchanged under either figure. (Both ratios are taken in the 1e-6 units in which `T_RELEVANCE` is stated: 1397.807816 / 342.174375 = 4.0851 and 1426.0 / 342.174375 = 4.1675.)

For the ruling on this correction see `docs/analysis/p1_te_adjudication.md`.
