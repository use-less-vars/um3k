# Q3 - the clearance plateau is withdrawn: the quoted ladder came from the disqualified estimator, and neither window flattens

**Branch** `sparams/one-port-contract` - **code** `080a8ba` (`tools/host/c9/eps_eff_table.py`) - **data** `tools/host/c9/out/eps_eff_table.csv`, 144 rows - **supersedes** the plateau reading in `docs/Q3_WINDOWED_REFIT.md` section 8

---

## 0. Verdict

1. **The quoted ladder is now traced to an estimator, and that estimator is the disqualified one.** `eps_eff` = 1.00512 / 1.00459 / 1.00436 at n_clean = 30 / 45 / 60 is reproduced to the last quoted digit by `beta2` at n_win = 406: 1.00512426137 / 1.00459453144 / 1.00436142842. That is a lossless two-wave fit over the whole 406-station record, which is the same estimator `study_beta` uses and which `docs/analysis/c6_estimator_benchmark.md` disqualified for dispersion work. The quoted triple is **not** reproduced by `line2`/406 (1.00513939405 / 1.00460500512 / 1.00437121141, which would have been written 1.00514 / 1.00460 / 1.00437) and not by `far`/406 (1.00509938485 / 1.00457510409 / 1.00434423082, which would have been written 1.00510 / 1.00457 / 1.00434). Provenance settled.

2. **The quote mixed two estimators and two windows.** The global triple is `beta2`/406, the far triple 1.00178 / 1.00147 / 1.00234 is `far`/150 (1.00177500959 / 1.00147135317 / 1.0023404589). Two estimators and two different station windows were presented as one ladder family. Neither triple was labelled.

3. **Neither window produces a plateau, so the verdict no longer depends on which estimator one trusts.** The monotonicity is a property of the **window**, not of the estimator. At n_win = 406 every estimator present is monotone decreasing across n_clean 30 -> 45 -> 60 (`far` -755.154 ppm total span, `beta2` -762.833, `line2` -768.183, `line1` -767.460). At n_win = 150 every estimator is non-monotone, falling then rising (`far` -303.656 then +869.106, `beta2` -305.558 then +846.516, `line2` -305.508 then +846.536, `line1` -303.787 then +869.149). Changing the estimator moves the **level** of the ladder by about -2000 to -3470 ppm; it does not change the **shape**. Whatever the clearance dependence is, it is not estimator noise.

4. **The residual structure is 2.65 to 10 times the estimator's measured accuracy.** On synthetic data with injected truth, `far` reproduces beta to within +/-19.0 ppm at |Gamma| = 3e-4 for phase theta = 0/180 and +/-43.5 ppm for theta = 90/270; eps_eff goes as beta squared, so those double to +/-38 ppm and +/-87 ppm. Against the pessimistic bound of +/-87 ppm the successive differences in section 3, 230.873 to 869.149 ppm, are a factor of 2.65 to 10.0. A plateau claim would require successive differences inside +/-87 ppm across three levels. None of the four estimators achieves that in either window, and the smallest successive difference any of them produces is 230.873 ppm.

5. **Withdrawn:** "the clearance scan supports a plateau in eps_eff at n_clean >= 30", and the companion claim that alpha plateaus (see section 6). **Supported and unchanged:** lateral clearance has a large effect on eps_eff at small clearance. Moving from n_clean = 18 to n_clean = 60 lowers eps_eff by 10190 to 11051 ppm. That collapse is the strongest single statement the clearance scan makes and it survives every estimator: the excess over 1 shrinks by a factor of 3.52 to 5.43 depending on which pair is used.

---

## 1. Where the numbers come from

`tools/host/c9/eps_eff_table.py` computes eps_eff = (beta * c / (2*pi*f0))^2 with c = 299792458.0 m/s and one f0 per capture, and writes 144 rows to a CSV that is regenerable and therefore not committed. Four estimators times six windows times six boxes: `far`, `line1`, `line2`, `beta2` at n_win = 100 / 150 / 200 / 250 / 300 / 406, over the six Campaign A captures. Every cell has exactly six rows.

f0 is not assumed. It is read from the capture itself: all 144 rows carry `f0_source = npz:study_f0`, and the value is 6146493477.5326862 Hz for the five captures and 6146493477.5327911 Hz for xpad40, a relative spread of 1.4e-13. So the analysis tone is verified per capture rather than typed in. The tone is 5.4 percent above the 5.83 GHz drive carrier, a setup defect recorded in `docs/analysis/c12_frequency_provenance.md`; it cancels from every comparison between boxes because all six share the same tone.

The three boxes with n_clean = 18 are not equivalent. `xbase` is the frozen reference box, `pml12` doubles the PML thickness, and `xpad40` leaves n_clean untouched and moves only the far-end absorber out by 40 cells. They are grouped by clearance, not by identity.

---

## 2. The provenance of the two quoted ladders

The review that the plateau discussion came from quoted both of these without naming an estimator or a window:

```
global:  1.00512   1.00459   1.00436
far:     1.00178   1.00147   1.00234
```

Against the six available pairs, at 5 decimals:

| pair | nc30 | nc45 | nc60 | global match |
|---|---|---|---|---|
| `beta2`/406 | 1.00512 | 1.00459 | 1.00436 | **all three exact** |
| `line2`/406 | 1.00514 | 1.00460 | 1.00437 | none |
| `far`/406 | 1.00510 | 1.00457 | 1.00434 | none |
| `far`/150 | 1.00178 | 1.00147 | 1.00234 | far triple exact, global no |
| `line2`/150 | 1.00177 | 1.00146 | 1.00231 | none |
| `beta2`/150 | 1.00177 | 1.00146 | 1.00231 | none |

So the global triple is `beta2`/406, exact at all three values, and the far triple is `far`/150, also exact at all three. There is no reading under which a single pair produced both.

The consequence is not cosmetic. `beta2`/406 is the whole-record lossless fit, whose residual on the real capture is 2.968 percent in rms amplitude, 121 times the far window's 2.446e-4, and whose beta sits 1397.8 ppm above the 150-station far-window beta on the same capture. It is the estimator that inflated beta by pulling in the launch region.

---

## 3. Monotonicity is set by the window, not by the estimator

The six pairs split cleanly, and not along estimator lines:

| pair | nc30 -> nc45 (ppm) | nc45 -> nc60 (ppm) | span (ppm) | pattern |
|---|---|---|---|---|
| `far`/150 | -303.656 | +869.106 | +565.449 | non-monotone |
| `line2`/150 | -305.508 | +846.536 | +541.028 | non-monotone |
| `line1`/150 | -303.787 | +869.149 | +565.363 | non-monotone |
| `beta2`/150 | -305.558 | +846.516 | +540.957 | non-monotone |
| `far`/406 | -524.281 | -230.873 | -755.154 | monotone decreasing |
| `beta2`/406 | -529.730 | -233.103 | -762.833 | monotone decreasing |
| `line2`/406 | -534.389 | -233.794 | -768.183 | monotone decreasing |
| `line1`/406 | -534.099 | -233.361 | -767.460 | monotone decreasing |

The spread within a window group is at most 22.6 ppm on any single step, while the difference between the two windows on the same step is 220 to 1100 ppm. The estimator is a 20-ppm question here. The window is a 1000-ppm question.

That reframes the whole dispute. The earlier reading was that `beta2` was suspect and `far` was trustworthy, so the far ladder could be believed. The ladder shape does not depend on that choice at all: at n_win = 150 all three estimators show the same 846 to 869 ppm upturn from n_clean 45 to 60, and at n_win = 406 all three show the same monotone decline. Both windows can be inspected, and they disagree about the sign of the curvature because they are fitting different regions of the field.

A further observation that matters for Q5: the near-port contamination is not a constant offset. It scales with clearance. The `far`/150 minus `beta2`/406 gap runs -2832.626 ppm at xbase, -2907.184 at xpad40, -3401.854 at pml12, -3349.252 at nc30, -3123.178 at nc45 and -2020.970 at nc60, a range of 1380.884 ppm. So "use the far window" is not a correction that can be applied as a fixed number.

---

## 4. What would count as a plateau

A plateau claim needs three things at once. The clearance scan supplies none of them for `eps_eff`.

**First, a level constant within the uncertainty across at least three successive values of the swept parameter.** The three values are n_clean = 30, 45, 60. The successive differences are -534.389 to +869.149 ppm depending on which estimator and window is used, and the largest measured bias of the estimator in `eps_eff` is +/-87 ppm (section 0, item 4). No pair clears that bound, and the best pair misses it by a factor of 2.65.

**Second, an uncertainty smaller than the quantity the plateau is being used to support.** The quantity is `eps_eff - 1`, 4371 to 5139 ppm at these clearances. The clearance dependence is 541 to 768 ppm, which is 11 to 18 percent of the excess. A quantity still moving by a tenth to a fifth of its own magnitude is not at a plateau; it is at the precision where it can be measured.

**Third, an established value for every free parameter that competes with the swept one.** This is where the claim fails hardest, and it fails before any estimator is chosen. Changing the fitting window from the last 150 stations to the whole 406-station record moves the ladder level by -2030.753 to -3470.266 ppm. The clearance span at n_clean >= 30 is 540.957 to 768.183 ppm. The free parameter is therefore 2.64 to 6.41 times larger than the effect.

Until the window is settled, a trend measured over n_clean 30 -> 45 -> 60 is a small signal riding on an uncontrolled offset, and neither the monotone decline seen at n_win = 406 nor the upturn seen at n_win = 150 can be preferred on these data. Both are reproducible. Both are larger than the estimator's measured error. They disagree.

## 5. What the clearance scan does establish

One statement survives every estimator, every window and every box: **n_clean = 18 is too small for `eps_eff`, by an order of magnitude more than any question this audit is about.**

Moving from xbase (n_clean = 18) to nc60 (n_clean = 60) lowers `eps_eff` by 10190.535 ppm (`far`/150) to 11050.636 ppm (`line2`/406). On the excess over 1 that is a factor of 3.52 to 5.43. No prior statement that mixed an n_clean = 18 box into an absolute `eps_eff` comparison can be rescued by estimator choice, because the effect is 63 to 332 times the spread between estimators at a fixed window, and only 2.9 to 5.4 times the spread between windows.

The scan also establishes that the estimator family is not the problem. Within a fixed window the four estimators agree to 161 ppm or better over the twelve cells this audit uses: at n_win = 406 the worst of the six boxes is 160.804 ppm (pml12) and at n_win = 150 it is 30.718 ppm (nc60). At n_clean = 30, where the ladder is anchored, the spread is 40.289 ppm at n_win = 406 and 6.358 ppm at n_win = 150 - `far` gives 1.00509938485, `beta2` 1.00512426137, `line2` 1.00513939405 and `line1` 1.00513967351 at that cell. Across windows the same estimator disagrees with itself by 2031 to 3470 ppm, a factor of 13 to 113 on the fixed-window spread. Only the second question is still open.

## 6. The companion claim: `alpha` does not plateau either

`docs/Q3_WINDOWED_REFIT.md` section 8 claimed a plateau in `alpha` at n_clean >= 30, justified by two things: that `alpha` "is measured by an estimator that is unbiased at machine precision on synthetic data", and that a lateral-leakage mechanism predicts `alpha`'s collapse. The mechanism survives this audit. The plateau does not.

The values, from `far` at n_win = 150, in 1/m: 0.746013240593 / 0.756948741474 / 0.677666396833 at the three n_clean = 18 boxes, then 0.0742164209343 / -0.002069298648 / 0.0290987661261 at nc30 / nc45 / nc60. Against the +/-0.03 /m noise floor stated in the same document, the three values at n_clean >= 30 span 0.0763, which is 2.54 times the floor. One of them is **negative**, i.e. unphysical gain. A quantity that goes 0.074 -> -0.002 -> 0.029 has not stopped changing; it is at the floor, oscillating.

The justification sentence goes with the claim. The benchmark in the same document's section 6 gives `far`'s `alpha` fabrication at |Gamma| = 3e-4 as +/-0.005624 /m (theta = 0/180) and +/-0.002448 /m (theta = 90/270), and at |Gamma| = 1e-4 as +/-0.001875 and +/-0.000816. That is not machine precision, and it is comparable to the scatter being read as a plateau. The machine-precision figure (<= 9e-16) belongs to LINE2_150, and `docs/analysis/c6_estimator_benchmark.md` has since shown that such exactness holds only inside the two-wave family, while the real capture sits 2.968 percent outside it. Neither estimator is unbiased at machine precision on this field.

What section 8 got right, and what stands: `alpha` collapses by a factor of 10 from n_clean = 18 to 30, `alpha`(30) = 0.0742 /m is 157 times its formal fit standard error, and the far-end absorber is excluded by xpad40 (which changes `alpha` by 1.5 percent while moving only the far PML). The decay at 30 cells of clearance is real. What is withdrawn is the claim that `alpha` has **stopped changing** beyond 30.

---

## 7. What this audit does not decide

- **The window.** `far` at n_win = 150 and `beta2` at n_win = 406 remain, respectively, the defensible and the disqualified choice for beta, on the grounds in `docs/analysis/c6_estimator_benchmark.md`; nothing here re-litigates that. What is decided is that "use the far window" cannot be applied as a constant correction, because the far-minus-whole-record gap is itself a function of clearance: -2832.626 ppm at xbase, -2907.184 at xpad40, -3401.854 at pml12, -3349.252 at nc30, -3123.178 at nc45, -2020.970 at nc60, a range of 1380.884 ppm.

- **Why the residual is structured.** The prediction registered in `docs/analysis/c6_estimator_benchmark.md` section 4.7 is untested: that the residual be concentrated near the port, that it decay away from the port, and that its spatial spectrum carry no line at 2*beta. A line at 2*beta would be a reflection, and a reflection large enough to explain the 1397.8 ppm beta gap would have to be |Gamma| about 0.80 - 3500 times the measured upper bound of 2.3e-4, which contributes at most 0.6 ppm. The reflection route is therefore closed unless part C reopens it, which is why the 2*beta test is pre-registered rather than optional.

- **Whether eps_eff converges.** Three clearance values that disagree by 541 to 768 ppm, under a window that moves them by 2031 to 3470 ppm, cannot answer it.

- **Mesh convergence.** Separate plan, `docs/design/c6_mesh_convergence_plan.md`. No level of it may be run before that plan is written and frozen.

## 8. Claims this forbids

- That `eps_eff` plateaus for n_clean >= 30. Withdrawn by this document.
- That `alpha` plateaus for n_clean >= 30. Withdrawn by section 6.
- That `eps_eff` is converged, and that any box is certified. Neither follows from a scan whose free parameter is larger than its effect.
- That the frozen box supports a physical dispersion claim. Campaign A and Campaign B are solver-generated numerical evidence, not a measurement of any material.
- Any `eps_eff` value quoted without its estimator, its window and its f0. Section 2 shows that omitting all three moves the number in the fourth significant digit, which is the digit every downstream argument used.
- "The far window gives the right eps_eff." The far window gives a defensible beta. `eps_eff` additionally needs a frequency, and the Campaign A analysis tone is a known setup defect: 6146493477.5326862 Hz, 5.4 percent above the 5.83 GHz drive carrier.

## 9. Records this touches

- This document, new. Code `080a8ba`, data `tools/host/c9/out/eps_eff_table.csv`.
- `docs/Q3_WINDOWED_REFIT.md` section 8: errata 4 must withdraw the `alpha` plateau claim and the justification sentence with it.
- Every document quoting 1.00512 / 1.00459 / 1.00436 must now carry "`beta2` at n_win = 406, a disqualified estimator", or be replaced by a labelled ladder from section 2.
- `tools/host/c9/out/eps_eff_table.csv` leaves `n_clean` empty for the three n_clean = 18 boxes, because those captures do not carry the key. A reader filtering on that column silently drops xbase, xpad40 and pml12, and xbase is the box that supplies the 10190 ppm collapse in section 5. The column should be derived from `ny` rather than read. Not yet fixed.
