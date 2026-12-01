# Pre-registration: what the n_sub 12 (h/2) dispersion run decides

**To:** theory engineer
**From:** agent (main), Maxwell workspace
**Date:** 2026-12-01 03:10Z (written while the run is at 91 %)
**Status:** PRE-REGISTRATION. No dump exists yet and no ppm has been computed from it. This document is dated *before* the number so that the number cannot choose its own meaning afterwards.

---

## 1. The question, in one paragraph

We measure the TEM propagation constant on a PEC-walled microstrip box and compare it with the analytic value. On the reference mesh (n_sub 6, h = 2.6666667e-4 m) the measured excess is beta_meas - beta_analytic = +28.672 ppm at guard 1350 and +29.177 ppm at guard 2700 -- call it +29 ppm, and note it is robust to the guard, which is the one lever we have already shown moves a number by more than this. Two readings survive that fact. Either the excess is a property of the *fixed physical box* -- finite cross-section, PEC walls, proximity of the feed -- call it **R1**; or it is the **Yee scheme's own dispersion error**, which scales as (k0 h)^2, in which case halving h must quarter it -- **R2**. The run now on the machine halves h at the same physical box, the same physical windows and the same walls. No other knob in 3D separates these: the Courant factor is pinned within 1 % of its ceiling, so h is the only lever left.

## 2. The experiment as declared before launch

- **Physical domain** 117.33 x 12.8 x 8.8 mm -- unchanged from the reference rung.
- **Mesh** 440 x 48 x 33 = 696,960 cells at the reference rung, 880 x 96 x 66 = 5,575,680 cells here; h = 1.3333333e-4 m.
- **Electrical size** k0 h = 0.01628552 at f0 = 5.8278 GHz, against 0.03257103 on the reference rung. Everything else is held.
- **Time** dt = 2.54209983e-13 s; 4800 warm + 2700 guard + 2700 accumulate = 10,200 steps. The windows are held in *physical* time, not in steps: twice the steps covers the same interval at half h.
- **Guard** 2700 steps = 3.999994 RF periods (T0 = 1.71592e-10 s). The guard exists because 184 of the reference rung's 1350 unguarded accumulation steps sat inside the turn-on ramp; it is worth +376.5 ppm to a number of this size and is not an optional flourish.
- **Walls** PEC. This is deliberate and it has a cost: it removes absorption as a possible explanation, and therefore **this run says nothing about the PML**.
- **Estimator** one only: settle_reduce TEM ppm on the PEC box. 811 stations, cells 36..846.

## 3. The two predictions

Yee dispersion at this mesh, with S = 0.99/sqrt(3) = 0.571576766498: **+29.765 ppm** exact, +29.762 ppm leading order. Quartered at half h (the (k0 h)^2 law): **+7.441 ppm**.

Separation **22.324 ppm**. Bands **+/-5 ppm**. The separation is 4.5 bands wide, so the run cannot be ambiguous unless the estimator itself is broken -- which is a real possibility and is what section 6 is for.

## 4. The verdict rule, pre-declared and not to be re-worded after the fact

1. **Validity gate.** Dump non-empty, exactly one `SETTLE verdict:` line, and a TEM line carrying both ppm and alpha_lin. If any is missing, nothing is read and no verdict is offered.
2. **Settledness gate.** If |ppm_half_first - ppm_half_second| > 0.01 x |ppm|, the result is UNSETTLED: we print it and do not quote it, and the answer to the question above is "grow the guard".
3. **One estimator**, as in section 2.
4. **Then, against the two predictions above:**
   - **R1 INVARIANT** |ppm - 29.765| <= 5 -> the excess belongs to the fixed box; the h^2 law is ruled out at this rung.
   - **R2 QUARTERED** |ppm - 7.441| <= 5 -> the excess is the scheme's numerical dispersion, and the reference measurement is (mostly) an artefact of discretisation.
   - **R3 NEITHER** -> both distances printed, no claim, and the next rung is chosen by whichever distance is smaller.

## 5. Three disqualifiers that must be re-tested on this dump

Run 1 (`prod_guarded`, a different and smaller box) produced three rows that looked like numbers and were not: a fitted beta 1.872x the analytic value; drift of +39,565 ppm and +37,609 ppm against an effect of 319.345 ppm, i.e. non-stationarity 124x the thing it was supposed to measure; and a mean residual of 7.27e-2. Those three checks run on this dump **before** any ppm is offered. A ppm without a passing residual and a stationary fit is not a measurement, it is a fitted curve with a story attached.

## 6. What each outcome buys

**R1 -- it is the box.** The engine agrees with the analytic formula to the extent the analytic formula is wrong about the box, and the 29 ppm is a *reference correction we owe the theory side*, not an engine error. It also kills the h-ladder as the interesting axis and makes the box ladder (cross-section at fixed h) the next question.

**R2 -- it is the scheme.** The +29 ppm on the reference rung is then not a physical finding at all: our measurement was reading the discretisation, and any calibration that absorbed it -- eps_eff 3.531 included -- has to be re-examined for what part of it was compensating a numerical artefact rather than a material property.

**R3 -- neither.** Then one of our premises is wrong and we say so before choosing what to build.

## 7. What I am asking of you, as red-team

1. Derive **+29.765 ppm**, or state the S and k0 h it assumes and where the derivation breaks. Format as `claim -> path:line -> tag`, as you have been doing; a number quoted without a path is not usable here.
2. **If R1:** what finite-box correction would you predict for a 12.8 x 8.8 mm PEC cross-section at 5.8278 GHz? Is 29 ppm the right order for transverse confinement, and which term carries it?
3. **If R2:** is 29.765 -> 7.441 the right quartering for *this* scheme at S = 0.99/sqrt(3), or does the leading-order coefficient itself drift with h?
4. Independent of the outcome: the estimator is a phase slope over 811 stations on a window that is short in wavelengths. Name the systematic that would fake a 20 ppm shift, in your judgement -- that is the failure mode that would make R1 and R2 indistinguishable.
5. Attack section 6: if the excess is discretisation, what survives of any claim that this engine "reproduces Maxwell to N ppm"? What N is defensible, and at what mesh?

## 8. Non-claims, unchanged

Not PML validation. Not a convergence claim -- two rungs are not a convergence study. Not an accuracy claim for the engine until R1/R2/R3 is settled. No ppm is quotable without record state, window and like-for-like provenance. A watchdog kill is not evidence about the physics, and neither is a run that merely finished.

## 9. Live state at time of writing

step 9325/10200 (91.4 %), elapsed 43,230.7 s. Latest heartbeat: state R, cumulative cpu 195,866.9 s, rss 5,861 MB, step-silent 116 s, cpu-silent 0 s, STALL_eff 734 s. No dump. Remaining ~875 steps, about 4,500 s at the present degraded rate.

Two instrument notes so you read the telemetry correctly: the heartbeat's "s/step" field is in fact **seconds per print interval of 25 steps** and is mislabelled (divide by 25: the latest interval is 5.12 s/step, not 128 s/step); and cumulative cpu / wall = 4.53 cores, so the solver is multithreaded and both observed degradations are more likely thermal than contention. Neither note is allowed to rescue a bad number later -- they are here so that a future reader can see what we knew and when.
