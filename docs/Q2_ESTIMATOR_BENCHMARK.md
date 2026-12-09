# Q2 — Which beta estimator is admissible?

*A synthetic benchmark of the three estimators used on this line, at the geometry the campaign actually uses. No solves were run; cost was ~6 min of container CPU.*

## 0. Verdict

| estimator | what it is | beta bias over the plausible domain | admissible? |
|---|---|---|---|
| `study_beta` = `fit_beta`, n_wave=2 | two-wave least squares, **lossless** design | -0.0 to -1.6 ppm at alpha <= 0.074; worst -23.7 ppm at alpha = 1.02, \|G\| <= 0.2 | **yes, for beta.** Its `alpha` output means nothing and its `residual` is not a misfit test. |
| `fit_line`, n_wave=2 | two-wave least squares, alpha and beta refined **jointly** | machine zero in alpha; beta exact to 0.0 in the selftest | **yes** — the reference estimator |
| `beta_far` = `fit_far` | forward-only phase slope plus a separate log-amplitude slope; no backward wave at all | 294 to 25596 ppm at alpha = 0; up to 31586 ppm at alpha = 1.02 | **no** |

Consequences:

1. The 1000-1700 ppm gap between `beta_far` and `study_beta` on the same solves is **not** a bug in either fit and **not** statistical. It is the forward-only estimator's standing-wave bias.
2. `beta_far` cannot distinguish a reflection from attenuation. Given a purely lossless field it will still report an attenuation constant.
3. Conditioning was never the issue: at 406 stations over 2.22 wavelengths the two-wave fit is essentially perfectly conditioned.
4. **Every far-window `alpha` and `beta` value in the earlier pulse campaign was produced by an estimator that this benchmark disqualifies.** They should be recomputed with `fit_line(n_wave=2)` before anyone reasons from them. That recomputation needs no new solves — the 406-station complex field is already stored in every npz.

## 1. What was benchmarked, and why

The campaign fits a complex voltage record at 406 stations to obtain a propagation constant. Three different functions were used for this at various times, and they do not fit the same model. On the same solve they disagree by 1000-1700 ppm in beta — 0.10 to 0.17 %, which is 20 to 70 times the mesh convergence being claimed. A disagreement that large between two fits of the same data must be one of three things: statistical noise, an implementation bug, or a model misspecification. This benchmark separates those three causes by giving each estimator data whose exact answer is known.

The geometry is the campaign's own: 406 stations, `x_i = (18+i) * 2.6666666666666667e-04` m, span 0.108 m, which is **2.22 wavelengths** at beta ~ 129 rad/m. The field is `v(x) = A exp(-(alpha + i beta) x) + B exp(+(alpha + i beta) x)` with `B = A * Gamma` and `Gamma = |G| exp(i theta)` referred to x = 0. Noise, where used, is complex circular Gaussian with a relative sigma.

The point of a synthetic benchmark is that it measures **bias** — an estimator's systematic error against a known truth. Campaign data can only ever measure **disagreement** between estimators. That distinction is the entire reason the 1000-1700 ppm gap could not previously be attributed to a cause.

The benchmark imports the real functions — `emfit.ports.fit_beta`, `emfit.ports.fit_line`, and `fit_far` from `tools/host/c9/far_window.py`. It is not a reimplementation, so a result here is a result about the production code.

## 2. The source finding: `fit_beta` fits a LOSSLESS model

Quoted from the code, not inferred. `_fit_design` takes attenuation as an optional parameter defaulting to zero (`emfit/ports.py:804-805`), and its own docstring says so outright (lines 813-815):

> `alpha` defaults to zero so that every existing caller gets the lossless design to the last bit.

`fit_beta` never passes `alpha`. All four of its `_fit_at` calls leave it at the default: line 934 (the 2048-point coarse scan), line 947 (inside `minimize_scalar`), line 951 (final residual and amplitudes), line 956 (the n_wave=1 polish acceptance test). `_polish_one_wave` (lines 833-858) works with pure `exp(+/- i beta z)` and is n_wave=1 only. So the model `fit_beta` minimises is two travelling waves of **constant amplitude**.

`fit_line` is different. It starts from the lossless fit (lines 1132-1133, with the comment *"take alpha = 0 there: the loss is the small parameter of the correction"*) but then refines alpha and beta **jointly** by Levenberg-Gauss-Newton.

The module does have a genuine attenuation path — `_two_wave_fit` (line 1393) and `_amplitude_covariance` (line 1418) both receive `alpha` — but `fit_beta` does not use it.

`fit_far` (`tools/host/c9/far_window.py:107`) is a different animal again. It unwraps the phase, fits a straight line to it, and independently fits a straight line to `log|v|`, taking `beta` from one slope and `alpha` from the other. Its model has **one** travelling wave. There is no backward-wave column at all, so a standing wave has nowhere to go and lands in the slopes. See section 6.

So the three estimators misspecify in three different ways: lossless two-wave (`study_beta`), lossy two-wave (`fit_line`), and lossy one-wave with no interference term (`beta_far`).

## 3. Selftest: the harness itself is exact

Before any grid, at alpha = 0, |G| = 0.05, theta = 60 deg, beta = 129.15, no noise:

| estimator | relative beta error | alpha error | residual |
|---|---|---|---|
| `fit_line` n_wave=2 (`LINE2_full`) | 0.0 | -2.14e-16 (machine zero) | 1.867e-17 |
| `fit_beta` n_wave=2 (`N2_full`) | 6.716567e-09 | n/a (lossless model) | 2.744e-08 |
| `fit_beta` n_wave=1 (`N1_full`) | 1.1136e-04 | n/a (lossless model) | — |
| `fit_far`, 150 stations (`FAR150`) | 6.932e-03 | reports **+0.0733 /m on a lossless field** | — |

`fit_line` reproduces the field to machine precision, which is what makes it the reference. `fit_beta` lands on its Brent floor of about 6.7e-9 — a convergence floor, not a model error, and the reason the selftest gate is 1e-6 rather than 1e-9. `fit_far` is already wrong in the third significant digit at a 5 % reflection.

## 4. Result 1 — `study_beta` is essentially unbiased in beta

beta_true = 129.15. Beta error in ppm for `fit_beta` n_wave=2 over all 406 stations:

| alpha_true | at \|G\| = 0 | range over \|G\| <= 0.2, theta in {0, 90, 180, 270} |
|---|---|---|
| 0 | -0.0 | -0.0 to 0.0 |
| 0.074 | -0.0 | -0.0 |
| 1.02 | -0.9 | -0.4 to -1.6 |

beta_true = 122.45: alpha = 0 gives about 0.0 in every cell; alpha = 1.02 gives -7.0 at |G| = 0 and spans -23.7 to +12.2 across the grid.

Over the entire physically plausible domain — reflections up to 20 %, attenuation up to 1.02 /m, both wavelengths, all reflection phases — the lossless two-wave estimator's beta bias is **at most about 24 ppm**. The effect under study is 1000-1700 ppm. The lossless-model misspecification is therefore negligible for beta, by a factor of 40 or better.

The caveat is real and must travel with the estimator. Because the model has no attenuation, (a) the returned `alpha` is not a measurement of loss, and (b) the `residual` measures how much the data's amplitude tapers, not whether the fit converged. Section 8 turns that defect into a diagnostic.

## 5. Result 2 — `beta_far` is badly biased, and the bias tracks the reflection

`fit_far` over 150 stations (the campaign's window), beta_true = 129.15, alpha_true = 0.074. Beta error in ppm:

| \|G\| | theta=0 | theta=90 | theta=180 | theta=270 |
|---|---|---|---|---|
| 0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 0.005 | 296.5 | 632.0 | -297.4 | -631.0 |
| 0.01 | 592.0 | 1264.9 | -595.8 | -1261.0 |
| 0.02 | 1180.1 | 2533.8 | -1195.8 | -2518.1 |
| 0.05 | 2923.7 | 6363.0 | -3021.3 | -6265.4 |
| 0.10 | 5768.7 | 12818.8 | -6159.2 | -12428.6 |
| 0.15 | 8553.7 | 19362.5 | -9432.9 | -18484.7 |
| 0.20 | 11297.9 | 25988.7 | -12862.4 | -24428.7 |

Three things to read off this table.

First, **the bias is almost exactly linear in |G|**, and the sign structure is diagnostic: theta and theta+180 give equal magnitudes with opposite signs, and theta+90 and theta+270 do the same at roughly twice the magnitude. That is the signature of a standing wave — the interference term's contribution to the phase slope is proportional to the reflection's amplitude and varies sinusoidally with its phase.

Second, **the sign flips with beta**, which is physically required and is a trap. At beta_true = 122.45, alpha = 0, the same estimator gives -346.4 / 334.7 / 346.5 / -334.8 at |G| = 0.005; -3460.7 / 3344.0 / 3470.5 / -3353.5 at |G| = 0.05; -13847.8 / 13424.9 / 14036.8 / -13543.5 at |G| = 0.20. The theta=0 cell has moved from +296 ppm to -346 ppm across a 5.4 % change in beta. The reason is that theta is referred to x = 0 while the window sits at x ~ 0.027-0.108 m, so the phase that governs the interference is theta + 2 beta x_window, which advances by more than a full turn between the two cases. **The bias is a function of the reflection's phase at the window, not at the origin.** Any attempt to relate a measured bias back to a reflection phase must re-reference theta to the window; reusing theta across different beta is simply wrong.

Third, the magnitude. At a reflection of order one percent — unremarkable for a strip structure — the bias is already 600-1300 ppm. At five percent it is 3000-6400 ppm. There is no part of this domain in which the forward-only estimator supports a 100 ppm measurement.

The dependence on true attenuation is weak by comparison: the alpha = 0 rows are 294.4 / 622.4 / -295.4 / -621.4 at |G| = 0.005 and 11218.9 / 25595.9 / -12759.7 / -24060.3 at |G| = 0.20, within a few percent of the alpha = 0.074 rows above. **The bias is driven by the reflection, not by the loss.**

## 6. Result 3 — `beta_far` fabricates attenuation out of a standing wave

This is the most consequential result in the benchmark. The field here is **lossless**: alpha_true = 0, so the true attenuation is exactly zero. What `fit_far` reports, in 1/m:

| \|G\| | theta=0 | theta=90 | theta=180 | theta=270 |
|---|---|---|---|---|
| 0 | 2.7e-16 | 2.7e-16 | 2.7e-16 | 2.7e-16 |
| 0.005 | **8.040e-02** | -3.816e-02 | -8.025e-02 | 3.801e-02 |
| 0.01 | **1.610e-01** | -7.647e-02 | -1.603e-01 | 7.586e-02 |
| 0.02 | **3.225e-01** | -1.535e-01 | -3.201e-01 | 1.511e-01 |
| 0.05 | **8.109e-01** | -3.880e-01 | -7.957e-01 | 3.728e-01 |
| 0.10 | **1.6375** | -7.890e-01 | -1.5769 | 7.281e-01 |
| 0.20 | **3.3395** | -1.6209 | -3.0983 | 1.3764 |

A **half-percent reflection at theta near zero produces an apparent attenuation of 0.080 /m on a lossless line.** Two percent produces 0.32 /m. The artefact is linear in |G| and can take either sign.

For contrast, `fit_line(n_wave=2)` returns an alpha error of machine zero — at most 8.3e-16 over all 160 cells of both grids — at every |G|, every theta and every alpha_true. The joint lossy two-wave fit recovers attenuation exactly. The information is in the data; the forward-only estimator discards it by dropping the backward-wave column.

Why this matters concretely. The earlier pulse campaign fitted far windows and reported `alpha_far` = 0.746013241 / 0.756948741 / 0.677666397 / 0.074216421 / -0.002069299 / 0.029098766 /m across six box variants. Those six numbers span two orders of magnitude, from clearly lossy to marginally negative, across boxes whose only stated difference is lateral clearance. The table above shows that a sub-percent reflection generates values in precisely that range, with either sign, depending on where the standing wave falls in the window. **A physical attenuation constant does not depend on lateral boundary clearance. An interference artefact does.** That is now the leading hypothesis for the `alpha_far` column, and it is testable at zero solve cost (section 12).

What this does **not** establish must be said plainly. It does not establish that the boxes are lossless. A real strip on real substrate has small loss, and the campaign's `alpha_far` is the sum of that loss and this artefact; the two are not separable without fitting the actual 406-station complex field with a two-wave lossy model. The benchmark establishes only that the forward-only number cannot be read as loss.

## 7. Result 4 — conditioning is not a problem

An earlier worry was that fitting alpha and beta together on a short span is ill-conditioned: the two design columns become nearly parallel when the span is much less than a wavelength, and the fit then trades one against the other. That worry is correct in general and does not apply here. At 406 stations over 2.22 wavelengths, `fit_line` n_wave=2 reports `beta_sigma` between **2.1e-18 and 8.7e-17** and an alpha-beta correlation `rho` of **+/-0.000**, at every cell of both grids and every |G| and theta.

The docstring warning in `emfit/ports.py` about near-parallel columns refers to spans that are "a small fraction of a wavelength". 2.22 wavelengths is not that. On this geometry the two-wave fit is the well-conditioned choice, and the campaign has no conditioning problem to work around.

## 8. Result 5 — `fit_beta`'s residual is a pure loss diagnostic

The lossless model's residual turns out to be useful rather than merely disqualifying. For `fit_beta` n_wave=2:

| alpha_true | residual across all \|G\| and theta |
|---|---|
| 0 | 1.4e-9 to 4.4e-8 (Brent floor) |
| 0.074 | 2.20e-03 to 2.42e-03 |
| 1.02 | 3.02e-02 to 3.36e-02 |

The residual is essentially independent of the reflection and depends only on the attenuation. It drifts by less than 6 % across the entire reflection range from |G| = 0 to |G| = 0.2, which is what makes it usable as a loss diagnostic. The arithmetic identifies it exactly: for a uniform amplitude taper across a span, the rms deviation of a straight line from the taper is `alpha * span / sqrt(12)`.

- 0.074 x 0.108 / 3.4641 = **2.3071e-03**, measured 2.3126e-03
- 1.02 x 0.108 / 3.4641 = **3.1798e-02**, measured 3.186e-02

Both agree to about 0.4 %. Inverted at |G| = 0 the same formula recovers the loss: 2.3126e-03 x sqrt(12) / 0.108 = 0.0742 /m against a true 0.074, a 0.2 % error. The ~2.3e-3 residual seen on campaign data is therefore neither a convergence failure nor a reflection artefact: it is the signature of an end-to-end amplitude taper of about 0.8 % over the 0.108 m span, i.e. alpha ~ 0.074 /m of **bulk** loss. That is a diagnostic worth keeping. **For `study_beta`, `residual * sqrt(12) / span` is a direct estimate of alpha that involves no phase at all**, and being reflection-blind it is immune to everything in sections 5 and 6.

## 9. Result 6 — noise is two orders of magnitude too small to explain the gap

beta_true = 129.15, alpha_true = 0.074, 8 seeds per cell, **theta = 0 column** (theta = 180 is the sign mirror of it: every bias flips sign, the sd is unchanged). Mean/sd of beta error in ppm, population sd as printed by the report script:

| rel. sigma | N2, \|G\|=0 | N2, \|G\|=0.05 | N2, \|G\|=0.1 | FAR, \|G\|=0 | FAR, \|G\|=0.05 | FAR, \|G\|=0.1 |
|---|---|---|---|---|---|---|
| 1e-05 | -0.01/0.07 | -0.02/0.10 | 0.02/0.06 | -0.05/0.41 | 2923.73/0.32 | 5768.61/0.31 |
| 4e-05 | 0.02/0.32 | -0.05/0.22 | -0.00/0.40 | -0.31/1.76 | 2923.48/1.31 | 5769.14/1.93 |
| 4e-04 | -1.53/4.13 | 0.65/2.83 | -0.35/2.58 | -0.96/9.12 | 2916.11/18.05 | 5764.01/9.20 |
| 1e-03 | 0.58/9.73 | 1.19/7.97 | -1.58/8.18 | 9.23/21.97 | 2921.62/27.04 | 5770.68/23.94 |

The campaign's measured `rms_log` was 4.4e-05 to 2.4e-04, so the 4e-04 row is the realistic one: `study_beta` has a standard deviation of a few ppm and `beta_far` of order ten to twenty. Against a 1000-1700 ppm effect that is a factor of 100 to 300. **The gap is systematic, and no amount of averaging will shrink it.**

A second observation confirms the diagnosis independently. `beta_far`'s **mean** is essentially invariant as the input noise rises by two orders of magnitude — 2923.73, 2923.48, 2916.11, 2921.62 — while its scatter at |G| = 0.05 grows from 0.32 to 27.04. A statistical error has to scale with the noise level; this offset does not move at all. It is a bias, not a spread.

## 10. The gap, explained

`rel_ppm = (beta_far - study_beta) / study_beta x 1e6`, from the earlier pulse campaign's own records:

| box | n_clean | beta_far | alpha_far | study_beta | rel_ppm |
|---|---|---|---|---|---|
| frozen | 18 | 129.625592238 | 0.746013241 | 129.80678390351662 | -1395.9 |
| xpad40 | 18 | 129.619952902 | 0.756948741 | 129.80591843292746 | -1432.6 |
| pml12 | 18 | 129.419217912 | 0.677666397 | 129.63713667725719 | -1681.0 |
| nc30 | 30 | 128.935256120 | 0.074216421 | 129.15061200940264 | -1667.5 |
| nc45 | 45 | 128.915713316 | -0.002069299 | 129.11657444597901 | -1555.7 |
| nc60 | 60 | 128.971639572 | 0.029098766 | 129.10159367132800 | -1006.6 |

Read section 5's table at alpha = 0.074 in the theta = 180 column, the one with the right sign. |G| = 0.01 gives -595.8 ppm, too small; |G| = 0.02 gives -1195.8 ppm, inside the band; |G| = 0.05 gives -3021.3 ppm, too large. The observed band of -1006.6 to -1681.0 ppm therefore corresponds to |G| between roughly 0.017 and 0.028 at theta = 180, or between 0.008 and 0.013 at theta = 270. **A reflection of order one percent reproduces the entire observed spread — correct sign, correct wavelength, the campaign's own window.**

This is a consistency check on the bias explanation, **not a measurement of any reflection in the structure.** What it establishes is that the explanation is quantitatively sufficient: it requires nothing large or unusual, merely a reflection of the size a strip structure would ordinarily have. The structure's actual reflection is not determinable from this argument and is not claimed here.

The same mechanism accounts for the anomaly in the `alpha_far` column (section 6): nc30 reports 0.0742 /m and nc45 reports -0.0021 /m. Section 6's table gives 0.080 /m at |G| = 0.005 with theta ~ 0, and -0.038 /m with theta ~ 90. Same box class, different clearance, different standing-wave phase, different apparent "loss".

## 11. What this settles, and what it does not

Settled:

1. `study_beta` is admissible as a beta estimator, to within roughly 24 ppm over the whole plausible domain. The lossless-model caveat is documented in section 4: it is not a threat to the 1000-1700 ppm comparison, but it does disqualify `study_beta`'s `alpha` output and its naive `residual` reading.
2. `beta_far` is not admissible. Its beta bias is 294-31586 ppm over the domain tested, and its alpha is not a measurement of loss at all — it reports 0.080 /m on a lossless field.
3. Conditioning is not a problem on this geometry. A 406-station record over 2.22 wavelengths supports a joint alpha-beta fit with `rho` ~ 0.
4. Statistical noise is ruled out as the cause of the cross-estimator gap, by two orders of magnitude.
5. The cross-estimator gap has a named, quantified cause: the forward-only phase slope in the presence of a reflection of order one percent.
6. The lossless estimator's residual is a usable, phase-blind loss diagnostic, `residual x sqrt(12) / span`, accurate to 0.2 % in the benchmark.

Not settled, and not claimed:

1. **That beta is validated.** This benchmark measures estimator bias on synthetic data. It says nothing about whether the campaign's fields are physical, or about the true propagation constant of any structure.
2. **What the true reflection is.** Section 10 bounds what the bias *requires*, not what the structure *has*.
3. **Whether any box is certified.** The clearance question stays open until it is re-analysed with an admissible estimator.
4. **That the boxes are lossless.** Section 6 shows `alpha_far` cannot be read as loss; it does not show that loss is absent.
5. **Any absolute value of epsilon_eff.** Nothing here bears on the absolute normalisation.

## 12. Next step, and its price

Recompute the far-window analysis with `fit_line(n_wave=2)` on the **existing** solve artefacts. The full 406-station complex field is already stored in every npz, and the estimator costs microseconds per window. This replaces the disqualified column with one whose selftest is machine-exact (1.867e-17) and which returns alpha, beta, beta_sigma, rho and the reflection amplitude **together** — so the interference can be looked at instead of inferred.

**Zero additional solve cost.** Until that is done, no far-window number from the earlier campaign should be quoted.

---

*Reproduce:* `python3 tools/host/c9/estimator_benchmark.py --selftest`, then `--stage bias`, `--stage beta2`, `--stage noise` (~6 min total, `--resume` supported); tables via `python3 tools/host/c9/estimator_benchmark_report.py`.
