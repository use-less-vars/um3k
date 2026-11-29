# Briefing for a waveguide expert: what our solver measures, what we have proved, and six questions

We run a time-domain Maxwell solver (FDTD) for a strip-loaded parallel-plate guide and use it to extract the complex modal propagation constant of the fundamental mode along the line, with the eventual aim of a one-port S-parameter contract. We have pushed the propagation-constant extraction down to the few-hundred-ppm level and have hit a wall: the answer is dominated by an effect we can measure precisely but cannot yet explain physically. This document states exactly what we have established (with confidence grades), what we suspect, and what we need an outside expert's judgement on. Every number below is measured with the estimator described in Section 2 unless it is explicitly labelled otherwise; where we are weak we say so.

## 1. The physical problem and the discretisation

- Parallel-plate guide with a central thin strip, homogeneous `eps_r = 1.0`, `f0 = 5827786408.33 Hz`, `lambda0 = 51.4419 mm`, `k0 = 122.1413713 rad/m`.
- Because `eps_r = 1`, the unperturbed parallel-plate TEM mode has `beta = k0` **exactly**, with no material dispersion. Everything reported as a "ppm excess" is therefore the perturbation of that TEM mode by (a) the strip and (b) the transverse truncation of the domain. This framing matters: the quantity under discussion is a perturbation of a known-exact reference, not an absolute propagation constant.
- Two meshes:

| name | dx = dy = dz | dt | cells | n_strip | n_clean | n_pml | ny | nz | nx |
|---|---|---|---|---|---|---|---|---|---|
| h/1 (coarse) | 2.6667e-4 m | - | 871,200 | 12 | 18 | 6 | 60 | 33 | - |
| h/2 = K12 (fine) | 1.3333e-4 m | 2.5421e-13 s | 6,969,600 | 24 | 36 | 12 | 120 | 66 | 880 |

- The K12 run sits at 99.0 % of the cubic 3D CFL limit: `S = c*dt/dx = 0.5715768` against `1/sqrt(3) = 0.5773503`.
- Steady state at a single frequency: the dumps are complete complex phasors `(Ex,Ey,Ez,Hx,Hy,Hz)` on one transverse plane per station along `x`. **There are no time frames** in the analysis - this is a frequency-domain analysis of a time-domain run.
- Usable line: `x = 4.8` to `112.8 mm`, 406 stations at h/1 and 811 at h/2, spacing `dx`. The first 10-15 mm after the feed is port/PML contaminated; all quoted numbers use `x >= 20 mm` unless stated otherwise.
- Sign and phase convention: the stored phasor is the true phasor with time dependence `exp(+j*omega*t)`; the Poynting flux at a mid-line station is positive and equal to `+1.95e10 W`, so the field travels as `exp(-j*beta*x)` and therefore **`beta = -d(arg a)/dx`**. We spent a long time tripping over this sign, and state it for the record.

## 2. How we extract beta, and the estimator we now believe in

- The **naive estimator** (behind most historical numbers) is: sum `Ez` over a range of transverse index `k`, unwrap the phase along `x`, linear fit the slope. This is the estimator we **no longer trust**; Section 4 shows why with the killer numbers.
- The **new estimator** is modal amplitude by reciprocity with flux weighting. At each station,

```
a(x) = (1/N) * INT ( E_t^dump x H_t^mode* + E_t^mode* x H_t^dump ) . xhat dA
N    = 2 * INT ( E_t^mode x H_t^mode* ) . xhat dA
```

  with the mode field from a 2D Laplace/TEM eigensolve at `refine=2`. Then `beta = -d(arg a)/dx` and `alpha = -d(ln|a|)/dx`, by linear least squares over the window. Reproducing it requires no interpolation: `Ey` with `Hz` and `Ez` with `Hy` are co-located in this dump's staggering, so the transverse Poynting sum is exact on the dumped lattices.
- **Self-test of the estimator** (synthetic data, run in the same code): an exact single mode returns `+0.000000 ppm` and `alpha = 0.041700 Np/m`, exactly as injected. With a **1 % residual reflection** the single-exponential fit returns **+1329.9 ppm** while a two-wave fit on the same data returns **+28.2 ppm**.
- Consequence, stated plainly: **no single-exponential ppm figure is trustworthy unless the reflected-to-forward amplitude ratio in that same window is below roughly `2e-4`.** Our measured `|A-/A+|` in these dumps is `3e-3` and above, so by our own criterion most single-exponential numbers in this project carry an unquantified reflection bias.

## 3. What we have established, with confidence grades

| # | claim | number | method | confidence |
|---|---|---|---|---|
| 1 | The mesh does not cause the excess | refining h/1 -> h/2 at otherwise identical geometry moves the answer by **-208.9 ppm (-3.3 %)**; 8.0x more cells bought 3 % | same geometry, two meshes, same estimator | high |
| 2 | Classical numerical dispersion does not cause it | exact Yee discrete dispersion along the guide axis at K12 is **+7.44 ppm** (`S = 0.5715768`, `omega*dt = 9.3084431e-3 rad`), scaling as 1/4 per mesh halving, i.e. second order; ~800x too small and the wrong mesh signature | closed-form arithmetic, no solver | high |
| 3 | The strip width is almost irrelevant | doubling it (3.2 mm -> 6.4 mm at the same 19.2 mm domain width and same 4.8 mm clearance) moves the excess by **81 ppm** (+4692 vs +4773 ppm) | two dumps, one variable | high |
| 4 | The excess is dominated by the transverse truncation, i.e. by how close the PML is to the strip | factor **14** collapse over 4.8 mm of extra clearance (table in 3a below) | clearance arm, h/1, all else fixed | high — **RETRACTED 2026-11-29**: the clearance arm was measured unguarded; re-measured with the turn-on transient guarded out, the excess is flat over this same 4.8-9.6 mm range (spread 0.011 ppm). Replacement authority: `temp/box_width/clearance/VERDICT.md` |
| 5 | That collapse is exponential with a measurable length scale | `alpha(c) = 0.998 + 0.643*exp(-2c / 2.52 mm)`, i.e. **`d_e = 2.52 mm = 0.049 lambda0`**; confirmed at two clearance values not used in the fit (predicted 1.0487 vs measured 1.0387 at c = 8.0 mm; predicted 1.0124 vs measured 1.0007 at c = 9.6 mm) | 4-point clearance sweep, geometric fit | high for alpha; **medium-low for beta** (see row 6) — **RETRACTED 2026-11-29**: the 4 points were measured unguarded, so the fitted `d_e = 2.52 mm` is a fit to the transient, not to truncation. Replacement authority: `temp/box_width/clearance/VERDICT.md` |
| 6 | The same exponential form for beta has a non-zero offset | `A = 1.49e5 ppm`, `C = +188 ppm` with `d_e` fixed at 3.0 mm, residuals (-8, -246, -126, 0) ppm; point-pair local length scales 2.85, 3.32 and 5.45 mm, so the beta decay is slower than the alpha decay and may not be a single exponential | same 4 points, least squares | medium - **this is one of the questions for the expert** — **RETRACTED 2026-11-29**: fitted to the unguarded 4 points, which are transient-dominated; the offset/non-exponential structure is not a measured property. Replacement authority: `temp/box_width/clearance/VERDICT.md` |
| 7 | The closed PEC box is our cleanest single number | **-46.4 ppm** (feed-free, flux estimator), `alpha = 0.9040 Np/m`; a closed metal box has no radiation channel and `eps_r = 1`, so its true excess must be a strip-only perturbation | PEC-sidewall dump, 48 cells wide | medium-high that -46 ppm is close to right; the alpha on the same dump is impossible (row 9) |
| 8 | Reactive and dissipative loading are comparable | `dbeta = k0*ppm/1e6`; raw `dbeta/alpha` wanders over **78x** across the family, but after subtracting a constant background `alpha0 = 0.904 Np/m` it collapses to **0.509 ... 1.060, a factor 2.1, with no trend** in width, clearance, lid height or mesh. For a wall loading with `|E| ~ exp(-(alpha + i*dbeta)*x)` this ratio is `Re Zs / (-Im Zs)` of the boundary impedance perturbation, so ~1 means the reactive and resistive parts are equal | ratio table over 11 dumps | medium |
| 9 | **We cannot explain alpha on a closed PEC box. This is our most serious loose end.** | `alpha = 0.904 Np/m` = 8 % amplitude loss over 106 mm, feed-free, closed PEC walls, `eps_r = 1`, no material loss; confirmed by two independent estimators (0.782 vs 0.799 Np/m, 2 % apart). Best explanation is that the observable is at fault: the transverse Poynting integral `Sx(x)` varies by **25-53 % peak-to-peak** along `x`, implying a beating component of 5.6-10.6 % local amplitude, i.e. 19-35x the reflection our own two-wave fit reports (`|A-/A+| ~ 3e-3`) and inconsistent with the `< 1 %` propagating higher-order content a direct transverse-profile comparison allows | two estimators, flux-ripple diagnostic | confidence in the diagnosis: low-medium; confidence that **0.904 Np/m is not physical: high** |
| 10 | Consistency between estimators is good where we can check it | historical `+5855.9 ppm` (naive Ez-sum, K12) vs new flux estimator `+6047.5 ppm` on the same dump: 3 % agreement; same two estimators agree to 3 % on the coarse box | cross-estimator comparison | high |

### 3a. The clearance arm (row 4 in detail)

| strip-to-PML clearance | excess (ppm) | alpha (Np/m) |
|---|---|---|
| 4.8 mm | +6256.4 | 1.6408 |
| 6.4 mm | +2032.5 | 1.1782 |
| 8.0 mm | +780.0 | 1.0387 |
| 9.6 mm | +435.4 | 1.0007 |

Factor 14 collapse of the excess over 4.8 mm of extra clearance, with the same estimator and one variable changed. — **RETRACTED 2026-11-29**: this table and caption were measured unguarded; the collapse was the turn-on transient, and with the transient guarded out the excess is flat at `+28.68 ppm` with a `0.011 ppm` spread over this same 4.8-9.6 mm. Replacement authority: `temp/box_width/clearance/VERDICT.md`

## 4. Why we stopped trusting the naive estimator

- **Carrier choice alone moves the answer by thousands of ppm.** On one and the same window (`x` 49.33-100.67 mm, K12): summing `Ez` below the strip (`k < 12`) gives **+5480 ppm**, over the full height (`k < 66`) gives **-121 ppm**, above the strip (`k = 12..65`) gives **+4583 ppm**. The upper and lower lobes carry opposite phase error and cancel when summed over the full height.
- **Sliding a 1.0 lambda0 window** along the line gives, at centres 25..95 mm: +10766, +9046, +7181, +6545, +6771, +5480, +6533, +6783 ppm. The phase-fit standard error in the same windows is 60-170 ppm, so the wandering is **30x the noise**: it is a systematic, not statistics.
- **Sliding one half-wavelength window** (`n*lambda0/2 = 25.72 mm`) gives start-to-start standard deviations of 293 / 322 / 103 / 527 / 493 / 1172 ppm on six different dumps, and pooling 84 windows across the family gives mean +4308 ppm, sd 2845 ppm, min -968, max +8838.
- Conclusion: **a half-wavelength window cannot resolve a 30 ppm effect on any dump we have.** Answering 30 ppm requires a full-line average, which is 4.2 half-wavelengths of averaging.

## 5. Provenance correction

A number that had been our "known-good calibration case" for several rounds - **+29.382 ppm** - turns out to have been computed on a **PEC-sidewall** dump (`dump_box_base_pec.npz`) by `verify_run.py` `part12()` W2 row, over the full 406-station line `x` 0.0048-0.1128 m, from an unwrapped-phase slope, with se 35.3 ppm.

- It was never a property of the PML-walled box family, which sits at `+6.1e3 ppm` under both estimators.
- Under the new flux estimator that same PEC dump gives **+8.5 ppm full-line and -46.4 ppm feed-free**, consistent with +29 ppm inside its own error bar.
- An earlier reference comparison used a dump set that contained aliased/duplicated files and 7 mislabelled variants; those comparisons are void.

This is our mistake, not the solver's, and the expert should know that our bookkeeping has had bugs.

## 6. Six questions for the expert

**Q1 - clearance rule.** For a strip-loaded parallel-plate guide at this aspect ratio, what transverse clearance (in `lambda0`) and what PML thickness would you demand before believing a propagation constant to 100 ppm? We measure a loading decay length of `2.52 mm = 0.049 lambda0` and an extrapolated open-guide residual of about `+188 ppm`. Is a 0.05 `lambda0` decay length what you would expect for this mode family, or does it tell you our absorber is behaving like a much thinner wall than we think? *What would change what we do next: if you say the expected decay length is much shorter, then our measured 2.52 mm is describing the absorber, not the mode, and the clearance rule has to be rebuilt around absorber thickness rather than distance.* — **RETRACTED 2026-11-29**: the `2.52 mm` decay length and `+188 ppm` residual this question rests on were measured unguarded, and the decay was the turn-on transient — guarded, the excess is flat at `+28.68 ppm` with a `0.011 ppm` spread over 4.8-9.6 mm, so no decay length is measured and none is quotable. Replacement authority: `temp/box_width/clearance/VERDICT.md`

**Q2 - is the residual real?** If the open-guide excess genuinely sits at a few hundred ppm rather than zero, is that physically sensible for a thin strip in a parallel-plate guide at `eps_r = 1`, or should a thin centred strip perturb the TEM mode far less than 100 ppm? We have no independent theory number for "what should the strip do" and would rather have yours than ours. *What would change what we do next: a credible analytic estimate (perturbation theory or otherwise) in the 0-100 ppm range would tell us that the entire few-thousand-ppm family is truncation, and that the remaining work is a clearance study rather than a solver investigation.*

**Q3 - the impedance ratio.** After subtracting a constant background we find `dbeta/alpha` between 0.51 and 1.06 across ten configurations. Read as `Re Zs / (-Im Zs)` of the wall perturbation, that says the reactive and resistive parts of the loading are comparable. Is that the signature you would expect from a PML wall interacting with an evanescent tail, or does it look more like a genuine distributed radiation loss? *What would change what we do next: if a PML-loaded evanescent tail should give a ratio far from 1 (strongly reactive or strongly resistive), then our 0.5-1.1 is pointing at a different mechanism and we stop tuning clearance.*

**Q4 - the impossible alpha.** A closed PEC box, `eps_r = 1`, no material loss, PEC-mask strip, measures `0.904 Np/m` along `x` over 106 mm, confirmed by two estimators. Where would you look first? Our own suspicion is our Poynting observable (25-53 % `Sx` ripple against a `3e-3` reflection), but if you can see a physical mechanism we have missed, that would be worth more to us than our own diagnosis. *What would change what we do next: any physical mechanism would send us back to the solver; endorsement of the observable diagnosis lets us fix the estimator and re-derive every alpha and the beta that shares it.*

**Q5 - definition of the modal amplitude.** For this geometry, which do you consider the defensible definition of the modal amplitude: reciprocity with a flux normalisation (what we now use), an energy-norm projection, or a 2D Laplace/TEM eigenfunction projection? Where do the three disagree in principle, and is there a test you would insist on before trusting any of them to 100 ppm? *What would change what we do next: if you insist on a cross-check between two definitions on every dump, we will publish both columns everywhere and treat a discrepancy above 100 ppm as a failure of the extraction, not of the physics.*

**Q6 - the convergence protocol.** What sequence of experiments would you demand before accepting a 100 ppm claim from a code like this? We have: mesh refinement (done, 3 % effect), PEC vs PML walls, clearance sweep (in progress), and a synthetic self-test with an injected 1 % reflection. Name what is missing. *What would change what we do next: the missing item becomes the next work package, and the 100 ppm claim gets deferred until it is done.*

## 7. What we would like to be able to claim afterwards

- `beta/k0` within a stated few-hundred-ppm bound, with the bound defended by measurement rather than by assertion.
- A clearance and PML-thickness rule we can apply to any geometry in this family without re-litigating the truncation every time.
- An explanation of the measured `alpha` that does not require the material to be lossy - either a fix to the observable, or a physical mechanism we had missed.
- A validated modal-amplitude definition that we can reuse for the one-port S-parameter work without further debate.

## 8. Where the evidence lives

Internal repository paths - the expert will not have these; they are listed so our own numbers can be audited line by line.

| path | contents |
|---|---|
| `temp/box_width/flux_est.py` | the new estimator, includes a `selftest` target |
| `temp/box_width/flux_calibration.txt` | 232 lines: anchor provenance and per-dump results for every family member |
| `temp/box_width/geometry_table.txt` | 267 lines: geometry-attributed table, correlations, and the `dbeta/alpha` table |
| `temp/box_width/dump_box_base_sub12.npz` | the K12 dump, 623,902,515 bytes |
| `temp/sheet-large/host_runs/dump_box_base.npz` | the h/1 control dump |