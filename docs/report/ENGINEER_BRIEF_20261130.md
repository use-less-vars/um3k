# Engineer brief -- 30 November 2026

Operator-run physics, `sparams/one-port-contract`. This is the first consolidated report since the theory discussions and the long production solves. It is written to be read cold: what we measured, what we now believe, what we refuse to claim, and what is running as you read this.

## 1. The one-sentence state of play

We have a guarded measurement of a 28.672 ppm excess propagation constant in a fixed physical box, a textbook calculation that accounts for 96.3% of it if that excess is a discretisation artefact, and a long run in flight that decides whether it moves with the cell size or not.

## 2. Where we were when we last spoke

A 3D box ladder with a microstrip feed had produced, at the finest settled rung, a guarded excess of **+28.672 ppm** at cell `h = 0.2666667 mm`, with a second guard length giving **+29.177 ppm**. Those two numbers bracketed the measurement as `beta_meas` in [+28.68, +29.7] ppm. Everything below the 4.8 mm clearance rung was unmeasured. The PML was neither validated nor falsified, and I said so then and say so now.

That was the state: a number, defensible as a measurement, with no attribution at all. It could have been the code, the mesh, the box, or physics.

## 3. The theory discussion, and what came out of it

I took the 28.672 ppm to the theory side with one question: **is there a known, classical, calculable effect that predicts roughly this number at this resolution, without new physics?**

There is. Classical Yee dispersion on that grid gives **+29.765 ppm exact** (leading order +29.762), with `S = 0.99/sqrt(3) = 0.571576766498` and `k0*h = 0.03257103`. That is **96.3% of the measurement**, leaving 3.7% unexplained -- a 1.1 ppm gap against a measurement bracketed to about 1 ppm.

I want to be extremely clear about the epistemic status, because this is the kind of number that gets misquoted downstream: **this is a candidate identification at the 3.7% level, not a confirmation.** Three reasons, all of which stand:

1. Nothing on disk varies the cell size while holding the box fixed. The agreement is with a calculation for *a grid*, compared against *a measurement in that grid*, with no independent variation of the variable that supposedly causes it. Without that, a match is a coincidence with a mechanism attached.
2. The agreement is between two estimators of the same simulated field (CE2 vs TEM, 0.006 ppm apart). Estimator agreement is **repeatability**, not accuracy, and not independent confirmation of anything. I have been strict about this internally and it belongs in the record.
3. In 3D you cannot escape Yee dispersion by tuning the Courant factor: `S` sits within 1% of the `c*dt/dx <= 1/sqrt(3)` ceiling here. The cell size `h` is the only lever that moves it. Which is exactly why the run now in flight exists.

So the theory discussion converted a naked number into a **falsifiable prediction**: if the excess is Yee dispersion, halving `h` must quarter it.

## 4. The decisive test now running

The question, fixed in writing before the run:

> The guarded PEC-wall row reads +28.672 ppm at `h = 0.2666667 mm`; what does the SAME physical box read at `h/2 = 0.1333333 mm`?

No re-parameterisation, no rescaling: the box is held at the same physical size with twice the resolution. Predictions, pre-declared and arithmetically independent of each other:

| hypothesis | prediction | meaning if it wins |
|---|---|---|
| **R1 -- invariant** | **+29.765 ppm** | The excess belongs to the fixed physical box, not to `h`. `h^2` scaling is ruled out. |
| **R2 -- quartered** | **+7.441 ppm** | Consistent with `h^2` numerical dispersion. The reference reading is (mostly) a discretisation artefact. |
| **R3 -- neither** | anything else | Both distances printed, no claim made. |

The two predictions are **22.324 ppm apart**; the decision band is **+/-5 ppm**, so the bands do not overlap and the answer is decidable. This matters: a band wider than 11 ppm would make the test decorative.

### 4.1 The run as launched

- box `880 x 96 x 66` = **5,575,680 cells**; `n_sub 12`, cell `1.3333333e-04 m`, `dt 2.54209983e-13 s`
- steps `4800 + 2700 + 2700` = **10,200**; the guard is **3.999994 RF periods** (`T0 = 1.71592e-10 s`) -- a physical settling time, not a step count copied from the coarser run. Halving the cell halves `dt`, so every count doubles.
- **811** phase stations across the strip; PEC walls in `y` (`ny 96`), `k_strip 12`.
- expected wall time **20,315 s (5 h 39 min)** at the idle-host constant, **30,825 s (8 h 34 min)** at the rate the host actually delivered. We quote the second.

### 4.2 What is already fixed about how it will be read

Declared before the run, and not open to re-wording afterwards:

1. **Validity.** Counts only if the dump exists and is non-empty, the solve log carries one `SETTLE verdict:` line, and the reducer printed a `TEM` line with a ppm and an `alpha_lin`.
2. **Settledness.** If the reducer's beta drift `|ppm_half_first - ppm_half_second|` exceeds `0.01 * |ppm|`, the record is **UNSETTLED**: the ppm is printed but *not quoted*, and the correct response is "grow the guard", not anything about dispersion.
3. **One estimator.** Compared with exactly three numbers, all `settle_reduce.py` TEM ppm on a PEC box: +28.672 and the two predictions. No CE2 or flux number is an input.
4. **Scope.** Both boxes are PEC-walled in `y`. This run says **nothing** about the PML, the absorber, or any absorption budget. It cannot see which part of a fixed-box excess is physical; it only separates "moves with `h`" from "does not".

## 5. Two production runs of the guard protocol, and what they cost

Separate from the dispersion question, we tested the guard itself on the production box (119 x 60 x 33 = 235,620 cells, guard 1350, window 3750..5099). Two runs of the same design, both authorised individually, both taking about eleven minutes. The recorder reports both faithfully because most of the elapsed time in this project went into them, and because the failure modes are instructive.

### 5.1 What the guard is worth, now quantified

The guard exists to keep the source turn-on out of the accumulator. The first run made that concrete, in numbers:

- the unguarded reference opens its accumulators at `n = 2400`, but the source ramp does not complete until `n = 2584`. So **184 of its 1350 samples -- 13.6% -- sit inside the turn-on**.
- guarding for 1350 steps moves the window to 3750, entirely clear of it.
- measured effect on the same estimator: `alpha_lin` **2.832827 -> 1.971943 Np/m** (-30.4%), amplitude taper **6.325% -> 4.257%**, deficit **12.250% -> 8.333%**.

That is the guard removing a spurious decay term of about 0.86 Np/m -- a turn-on transient being read as attenuation. It is the mechanism we claimed, quantified on a verified record, and it is the most solid positive result of the production runs.

### 5.2 And a hard limit that came out of the same record

The propagation constant from the production box is **not quotable**, and not marginally so:

- both rows read about **+872,000 ppm**, i.e. `beta_fit = 1.872 * beta_analytic`. A factor-level mismatch cannot host a 29 ppm effect.
- the estimator's own non-stationarity is **124x** the effect: `drift_ppm` (first half vs second half of the *same* window) is **+39,565** guarded and **+37,609** unguarded, against a guard effect of **319.345 ppm**. That is 0.008 of the instrument's internal scatter.
- `resid_mean = 7.27e-2`: the fit leaves 7.3% of the signal unexplained, i.e. the window does not contain one travelling wave.

Mechanism, consistent with all three: the production window is **25.07 mm = 0.49 lambda_0** at the measured 5.8278 GHz, opening about 12 cells downstream of the feed. Too short to resolve a phase slope, too close to exclude evanescent feed content. The production box was never a propagation instrument; it was authorised for the guard, and it delivered the guard result above and nothing about dispersion.

**We do not tabulate +319.345, +872065 or +871745.9 as propagation constants anywhere.**

### 5.3 The instrumentation was wrong twice, and both fixes are tested

Recorded because a correct engine that reports its own failures wrongly is worse than no engine:

- **Run 1 attempt 1** was killed at 89% by my own watchdog: the budget was `1.35x` an estimate derived from an optimistic cost constant (`3.5721e-07 s/cell/step`), while the host actually delivered about `5.42e-07`. A budget built from an estimate is a kill switch aimed at your own run. Replaced by a **stall detector** -- kill only when no *new step count* appears for 180 s -- with a generous absolute cap as backstop. Heartbeats and reprinted step counts deliberately do not count as liveness.
- **Run 1 attempt 2** completed the solve (5100 steps, residual `1.117e-13`, 694.92 s) and was then reported as "the solve did not pass its own assertions". It had passed nothing of the sort: my assertion helper iterated a `dict` and called `int('nx')`, and the resulting `ValueError` escaped as a traceback that the shell wrapper could not distinguish from a failed assertion.

Both are fixed, with tests: frozen child killed, stale step count with heartbeats still killed, slow-but-progressing child survives, absolute cap fires when only it can, and a 200-byte garbage dump at the final path is detected, named, moved aside (never deleted) and re-solved. The record from attempt 2 was salvaged, not recomputed: it passes every integrity assertion on replay (18,495,427 bytes, 28 keys, `plane_f` relative error exactly `0.000e+00`, 1350 samples, 95 stations cells 18..112, `plane_Ez` first axis 95, `plane_Ex` and `plane_Hx` present).

## 6. What we are NOT claiming

Stated plainly, because these are the errors that would destroy the result if we let them in:

1. **The PML is not validated.** Nothing here tests the absorber. A confirmed dispersion result would still not validate the PML. These are orthogonal.
2. **The 28.672 ppm is not attributed.** As of writing it is a measurement with a candidate explanation at the 3.7% level.
3. **Estimator agreement is not independent confirmation.** CE2 vs TEM agreement to 0.006 ppm is repeatability of one method family on one field.
4. **We have no repeat on disk** of either box, and no error bar from repeats. Where a number is quoted to three decimals, the third decimal is not defended.
5. **No claim below the narrowest measured rung.** Clearance below 4.8 mm is unmeasured, full stop.
6. **Settledness is not validity.** A settled record can still be wrong; a guard only removes transient contamination from a window.

## 7. What we gain from the run in flight, concretely

Having stated the problem as a naked unexplained number, this run converts it into one of three *decidable* statements:

- **If R1 (~+29.765):** the excess is a property of the fixed physical box, independent of the mesh. Numerical `h^2` dispersion is dead as the explanation. We would then be looking at a box-level systematic or a physical effect -- separable only by a second discriminator (different box, different clearance rung, or an independent estimator), which does not exist on disk yet.
- **If R2 (~+7.441):** the reference reading is mostly a discretisation artefact, quantitatively as Yee dispersion predicts. That is a *negative* result for new physics, and a strong positive result for the engine: it means we correctly predicted a 4x change in an artefact before measuring it.
- **If R3:** neither hypothesis survives, both distances get printed, and the honest statement is that we do not know what generates the excess.

All three outcomes are informative, which is the only reason an eight-and-a-half hour run is worth committing.

## 8. The real problem, said directly

The engine can now produce a verified, asserted, atomic record of a long 3D solve and reduce it. That is new and it is solid. What we do **not** have is any measurement whose accuracy is established independently of the code that produced it. Every number in section 3 comes from the same solver, the same reducer, and the same estimator family. A 96.3% agreement between a calculation and a measurement from the same lineage is suggestive, not decisive, and the difference between those two words is the whole of the remaining work.

## 9. Artefacts and acceptance criteria (for the record)

Records under `temp/box_width/`. Reference: `dump_box_base_pec_g1350.npz` (63,342,699 bytes, n_sub 6, `h = 0.2666667 mm`, guard 1350, ny 48). Production run: `prod_guarded/dump_prod_guarded.npz` (18,495,427 bytes, guard 1350, window 3750..5099, 28 keys). In flight: `dispersion/dump_box_base_sub12_pec_g2700.npz` (n_sub 12, guard 2700, 10,200 steps, 811 stations), renamed from `.part.npz` only after its assertions pass.

Discipline we hold ourselves to, since it has repeatedly caught real defects: settledness is not validity; repeatability is not accuracy; a fitted model is not a physical mechanism; estimator agreement is not independent confirmation; a working diagnostic configuration is not a validated production configuration; and a watchdog kill is not a solver assertion failure. A ppm number is quotable only with its record state, window, like-for-like provenance, and an honest statement of what is independent about it.
