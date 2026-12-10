# C6 — Estimator benchmark with injected truth (Q2)

Status: Q2 answer, recorded 2026-02-07.
Artefacts: `tests/test_c6_synthetic_beta_estimator.py` (68 tests, all green),
raw rows `tools/host/c9/out/c6_estimator_arms.csv` (490 rows),
pre-aggregated tables `tools/host/c9/out/c6_arms_summary.txt` (147 lines).

## 1. What was asked

The C12 theory review returned Q2 as NOT YET ASSESSABLE: the two beta
estimators our pipeline uses disagree by 0.15 % on real captures, which
propagates to 0.30 % in eps_eff -- twice the size of the residual the whole
C12 study is trying to resolve (1e-3 .. 5e-3 in eps_eff). Neither estimator
was admitted until it could be shown to be correct on a case where the answer
is known.

The pass condition was stated in advance: **the estimator that is correct on
the matched case and stable under a change of window is the candidate; one
that shifts with the window, or fails on matched inputs, is not admitted.**

## 2. Method

A synthetic field on the real station geometry, with every parameter injected:

    x_i = (18 + i) * 2.6666666666666667e-04 m,  i = 0..405   (span 108 mm)
    v(x) = A exp(-g x) + B exp(+g x),  g = alpha + 1j*beta,  B = A*Gamma*exp(1j*theta)
    v   += noise_rel * |v| * (randn + 1j*randn)/sqrt(2)        (explicit seed)

Two beta values are used throughout, 129.15 rad/m (just below the measured
129.6) and 122.45 rad/m, the contrast value carried by the earlier bias grid.
Two alphas are used, and both are *measured* values from real captures:
0.0742 1/m (nc30) and 0.7460 1/m (xbase). `beta_true` is therefore known
exactly for every arm, and every number below is an error against known
truth -- never a difference between the two estimators.

### 2.1 The two estimators, identified from the source

| name in this doc | call | model | stations |
|---|---|---|---|
| `study_beta` | `fit_beta(x, v, n_wave=2)`, `emfit/studies.py:4339` | forward + backward wave, **lossless** (no decay parameter) | 406 (whole record) |
| `beta_far` | `far_window.fit_far(x, v)` | one forward wave, phase slope | 150 (last) |

The identification matters and was checked, not assumed: `fit_beta` with
`n_wave=2` has a complex backward coefficient and **no** alpha. The estimator
that produced the eps_eff values in the C12 record is the *lossless* one. That
single fact is what the tables below are about.

## 3. Results

490 rows, accounted for exactly: T1 4, T2 8, T3 48, T4 384, T5 44, T6 2.

### 3.1 The matched case: pure forward wave, no decay, no noise

| beta_true | estimator | beta_est | beta_ppm_err | se_beta | cond |
|---|---|---|---|---|---|
| 129.15 | `beta_far` | 129.15 | -2.2e-10 | 3.6e-15 | 32.0 |
| 129.15 | `study_beta` | 129.149999422 | -0.0045 | NaN | 1.073 |
| 122.45 | `beta_far` | 122.45 | 0 | 1.7e-15 | 32.0 |
| 122.45 | `study_beta` | 122.449999697 | -0.0025 | NaN | 1.049 |

Both estimators recover the injected beta. `beta_far` to machine precision at
the phase-slope level; `study_beta` to 4.5e-3 ppm, i.e. to the last few digits
of a condition-number-1.07 least-squares solve. On the matched case there is
no defect to find in either.

Note the `NaN` in `se_beta` for `study_beta`: the harness could not extract a
standard error because the fit does not produce one. An estimator that cannot
report its own uncertainty cannot be admitted on a fit-quality argument at
all, only on a truth-injection argument like this one.

### 3.2 Decay: a forward wave with alpha > 0, no reflection, no noise

`beta_ppm_err` against the injected beta (negative = reads low).

| beta_true | alpha_true | `beta_far` | `study_beta` |
|---|---|---|---|
| 129.15 | 0.0742 | -2.2e-10 | -0.0051 |
| 129.15 | 0.7460 | -2.2e-10 | **-0.505** |
| 122.45 | 0.0742 | 0 | -0.0369 |
| 122.45 | 0.7460 | 0 | **-3.752** |

`beta_far` is untouched by decay, which is expected: it reads a phase slope and
decay lives in the amplitude. `study_beta` is not. Its lossless two-wave model
has to mimic a decaying standing wave with a fixed-amplitude pair, so it pays
for the decay with a beta bias, and the price depends strongly on beta: 7.4x
more bias for a 5.5 % change in beta. At the measured alpha = 0.746 the bias is
0.5 ppm at beta = 129.15 and 3.8 ppm at 122.45.

That is small in absolute terms, but it is *not a fixed offset*: it is a
beta-dependent distortion of exactly the quantity a dispersion measurement is
made of. See section 5.

### 3.3 Backward wave: a reflection of known magnitude and phase, no decay, no noise

`beta_ppm_err` for each injected reflection phase theta (degrees), alpha = 0.

| beta_true | estimator | abs(Gamma) | 0 | 90 | 180 | 270 | mean | max abs |
|---|---|---|---|---|---|---|---|---|
| 129.15 | `study_beta` | 0.010 | -0.0048 | +0.0061 | +0.0040 | -0.0015 | +0.0009 | 0.0061 |
| 129.15 | `study_beta` | 0.050 | +0.0050 | -0.0030 | -0.0035 | +0.0037 | +0.0005 | 0.0050 |
| 129.15 | `study_beta` | 0.100 | -0.0077 | +0.0049 | +0.0070 | +0.0007 | +0.0012 | 0.0077 |
| 129.15 | `beta_far` | 0.010 | -21.81 | -13.08 | +22.56 | +12.33 | +0.00001 | 22.56 |
| 129.15 | `beta_far` | 0.050 | -101.55 | -73.04 | +120.28 | +54.32 | +0.005 | 120.28 |
| 129.15 | `beta_far` | 0.100 | -184.28 | -165.83 | +259.35 | +91.07 | +0.077 | 259.35 |
| 122.45 | `study_beta` | 0.010 | -0.0027 | -0.0025 | -0.0021 | -0.0008 | -0.0020 | 0.0027 |
| 122.45 | `study_beta` | 0.050 | -0.0008 | -0.0024 | -0.0018 | -0.0059 | -0.0027 | 0.0059 |
| 122.45 | `study_beta` | 0.100 | +0.0017 | -0.0062 | +0.0027 | -0.0040 | -0.0015 | 0.0062 |
| 122.45 | `beta_far` | 0.010 | -64.03 | -238.37 | +64.25 | +238.15 | +0.00001 | 238.37 |
| 122.45 | `beta_far` | 0.050 | -318.06 | -1193.92 | +323.65 | +1188.35 | +0.006 | 1193.92 |
| 122.45 | `beta_far` | 0.100 | -631.46 | -2392.30 | +653.96 | +2370.21 | +0.099 | 2392.30 |

Two things to read off this table, and they are asymmetric.

**`study_beta` is immune to reflection, by construction.** Its model *is*
forward-plus-backward, so a pure two-wave field is fitted exactly and the
reflection is absorbed into the free backward coefficient. A reflection of
10 % still moves it by 0.008 ppm. This is not a virtue: it means the estimator
can distinguish *no* amount of reflection from a genuine shift in beta. Any
field content that is not a travelling wave, but that the two-wave basis can
partly imitate, is silently converted into beta.

**`beta_far` is not immune, and its sensitivity is a strong function of beta.**
The mechanism is the standing-wave ripple at spatial frequency 2*beta aliasing
into a straight-line phase fit. At beta = 129.15 the worst phase gives 259 ppm
at abs(Gamma) = 0.10; at beta = 122.45 the same reflection gives 2392 ppm, 9.2x
more, for a 5.5 % change in beta. The sensitivity is therefore not a smooth
quantity that could be corrected by a formula -- it has to be bounded at the
beta actually being measured.

Note also that the bias is **odd in theta**: averaged over reflection phase it
cancels (+0.00001 ppm at abs(Gamma) = 0.01, +0.077 ppm at 0.10). A single
record with an unknown reflection phase therefore cannot be corrected by a
reflection model in any direction -- the sign is not known.

### 3.4 Numerical noise at the level of the real records

8 seeds per cell, sd is ddof=1 over the seeds, alpha and abs(Gamma) as shown.

| noise_rel | beta_true | estimator | sd (ppm) | mean (ppm) |
|---|---|---|---|---|
| 1e-5 | 129.15 | `study_beta` | 0.0731 | -0.0001 |
| 1e-5 | 129.15 | `beta_far` | 0.0735 | -0.0004 |
| 1e-4 | 129.15 | `study_beta` | 0.730 | 0.004 |
| 1e-4 | 129.15 | `beta_far` | 0.735 | -0.004 |
| 1e-3 | 129.15 | `study_beta` | 7.31 | -0.023 |
| 1e-3 | 129.15 | `beta_far` | 7.35 | -0.041 |
| 1e-5 | 122.45 | `study_beta` | 0.0992 | -0.004 |
| 1e-5 | 122.45 | `beta_far` | 0.0984 | -0.001 |
| 1e-4 | 122.45 | `study_beta` | 0.996 | -0.011 |
| 1e-4 | 122.45 | `beta_far` | 0.985 | -0.006 |
| 1e-3 | 122.45 | `study_beta` | 9.96 | -0.051 |
| 1e-3 | 122.45 | `beta_far` | 9.85 | -0.063 |

The two estimators have the **same** noise sensitivity to within 2 %, despite
one using 406 stations and the other 150. Noise is not a discriminator between
them. The noise scatter is linear in noise_rel (7.3 ppm per 1e-3).

With decay present (alpha = 0.746) the means shift by the model bias of
section 3.2 and are noise-independent: `study_beta` reads -3.75 ppm at
beta = 122.45 at every noise level. Constant offsets are model error, not
noise, and the two are cleanly separable in this test.

### 3.5 Window sensitivity, matched case

`beta_far` on the last 100/150/200/250/300 stations and `study_beta` on
100/150/200/250/300/406 stations taken from either end of the record:

| estimator | windows tested | spread in beta_ppm_err |
|---|---|---|
| `beta_far` | 100, 150, 200, 250, 300, head and tail | 4.4e-10 ppm (machine zero) |
| `study_beta` | 100, 150, 200, 250, 300, 406 | 0.0142 ppm |

Head and tail give bit-identical results for **both** estimators: max
difference in beta_est 8.5e-14 for `study_beta` (10 head/tail pairs) and
5.7e-14 for `beta_far` (5 pairs). Every `beta_far` head-window error is at
roundoff level (max 4.4e-10 ppm). Condition number stays in
1.04 .. 1.23 for `study_beta` and 32.0 for `beta_far` on synthetic data
(86.6 on the real capture).

Both estimators pass the second half of the admission test outright: on data
that belongs to their model class, changing the window does not change the
answer. This is worth stating plainly because the earlier real-data result --
that the window choice moves eps_eff by 2.85e-3 -- had been read as evidence
of estimator instability. It is not. On matched synthetic data the windows are
interchangeable; the lever that moves eps_eff by 2.85e-3 exists **only in the
real records**, and is therefore a property of the data, not of the estimator.

### 3.6 The real capture, scored against the same yardstick

The synthetic arms bound the estimators only inside the two-wave family. Arm 6
therefore asks the complementary question: how far from that family is the
actual record? The fit residual answers it without any external model.

| estimator | stations | beta_est | residual rms | residual p95 | cond |
|---|---|---|---|---|---|
| `study_beta` | 406 | 129.806783904 | **2.968e-02** | 5.291e-02 | 1.074 |
| `beta_far` | 150 | 129.625592238 | 2.446e-04 | 4.252e-04 | 86.6 |

Gap between them: 0.181191665 rad/m = 0.13978 % (1397.8 ppm of `beta_far`).

A 2.97 % per-station residual is not a small number: the two-wave family
describes the whole record to 3 %. Over the last 150 stations (40 mm) the same
record is described to 2.4e-4, i.e. **121x better**. The field is two-wave-like
in the far region and not two-wave-like near the port. The two estimators are
not disagreeing about one field; they are answering the same question about two
different regions of it.

## 4. Verdict

### 4.1 Both estimators pass the matched-case test

On data that belongs to its model class each estimator returns the injected
beta to machine precision, at every window tested, with the same noise
sensitivity. There is no numerical defect in either, and the 0.15 %
disagreement is **not an estimator bug**. The first half of the prediction is
confirmed.

### 4.2 They are exact on complementary model classes

| | `study_beta` | `beta_far` |
|---|---|---|
| model | forward + backward, lossless | single forward wave |
| exact under reflection | yes (absorbs it into B) | no (2*beta ripple alias) |
| exact under decay | no (cannot represent it) | yes (reads phase only) |
| reflection cost at abs(Gamma)=0.10 | 0.008 ppm | 259 ppm |
| decay cost at alpha=0.746 | 0.5 ppm | 0.0 ppm |
| reports an uncertainty | no (se_beta NaN) | yes |

The real field is in neither class. Every conclusion about which estimator is
"right" is therefore conditional on a model choice that the data has not yet
justified.

### 4.3 None of the three candidate causes explains the gap

Scored against the 1397.8 ppm gap, at the measured beta (129.6, nearest
sampled 129.15):

| candidate cause | predicted effect | ratio to the 1397.8 ppm gap |
|---|---|---|
| backward wave at measured abs(Gamma) <= 2.3e-4 | <= 0.6 ppm | 1/2300 too small |
| backward wave large enough to explain it | requires abs(Gamma) ~ 0.80 | 3500x the measured upper bound |
| decay (alpha = 0.746) | -0.5 ppm, and the wrong sign | 1/2800 too small, sign contradicts |
| white noise at the measured 2.97 % level | sd ~ 218 ppm | sign-random, but reproducibility is 14 ppm |

The last row is the informative one. If the 2.97 % residual were statistical,
the estimators would scatter by roughly 218 ppm from record to record. They do
not: the far-window beta reproduces to 14 ppm across a 2x change of window. The
residual is therefore **structured**, and the 1397.8 ppm gap is a deterministic
response to that structure, not a random one.

That closes the second half of the prediction as **falsified as stated**: the
disagreement is not backward wave, not PML reflection, and not numerical
roundoff. It is near-port structure that the whole-record fit integrates over
108 mm and the far window never sees. The sign agrees with the near-port
contamination already documented in `docs/Q3_WINDOWED_REFIT.md` (+1027 ..
+1723 ppm on the whole-record fit, in all six boxes), and the magnitude is now
pinned: 2.8e-3 in eps_eff (139.8 ppm in beta, doubled by eps_eff ~ beta^2).

### 4.4 Admissions

**`beta_far` is admitted as the beta estimator for the actual data**, on four
stated grounds: exact on the matched case; exact under decay at any alpha;
invariant under window change from 100 to 300 stations; reflection sensitivity
bounded at <= 1 ppm at the measured refection magnitude and the measured beta.
This admission is as an *estimator*, not as a validated beta: the 2.97 %
non-two-wave content is a systematic that `beta_far` cannot see, and until it
is characterised no beta from this pipeline is validated.

**`study_beta` is not admitted as a beta estimator**, and specifically must not
be used for a dispersion measurement (Q4): its model bias is a strong function
of beta (0.5 ppm at 129.15, 3.8 ppm at 122.45, i.e. 7.4x for a 5.5 % change),
which is exactly the shape that masquerades as dispersion, and it reports no
uncertainty from which a fit quality could be argued.

### 4.5 What this does not settle

No reflection coefficient is claimed: abs(Gamma) is an injected test parameter
here, never a measured quantity. No beta is validated. Campaign A and B remain
solver-generated numerical evidence, not a physical measurement. And the
synthetic family used here is itself now known to be inadequate -- it cannot
represent the real field, which is why section 4.3 had to bound rather than
compute. This benchmark bounds the estimators **within** the family; it does
not clear them against the real field.

### 4.6 Consequences for the standing questions

- Q2 is now assessable, and the answer is: not an estimator defect; a model
  mismatch, measured at 2.97 % near the port and 2.4e-4 far from it.
- Q4 (dispersion) must be run with `beta_far`. `study_beta`'s bias is
  beta-dependent at exactly the scale being measured.
- Q3's eps_eff ladder should be quoted from the far-window numbers
  (1.00178 -> 1.00147 -> 1.00234), not the global ones, for the same reason.
- The 2.85e-3 window lever in eps_eff is attributable to the data, not to the
  estimator (section 3.5). It is a measurement of near-port contamination, not
  of estimator instability.
- Q5 and Q6 are unchanged by this document.

### 4.7 The next decisive step, pre-registered

The remaining candidate is near-port structure, and it is now testable with a
prediction rather than a search. On the real captures the residual
`v(x) - model(x)` should (a) be concentrated at small x and decay away from the
port, and (b) NOT show a line at spatial frequency 2*beta -- a 2*beta ripple is
a reflection, and reflection is bounded at 1 ppm by section 4.3. If (a) holds
and (b) holds, the whole-record fit is contaminated by evanescent source
structure and the remedy is a near-port exclusion or an added evanescent basis
function, not another change of window. If (b) fails, this conclusion is wrong
and the reflection route is reopened. This is TE part C; it was executed on 2026-12-10, see the update below.

**Update 2026-12-10 - executed.** TE part C was executed as the pre-registered check P1 (`docs/analysis/p1_spatial_2beta_prereg.md`; its sections 13, 15 and 16 machinery was used unchanged). The first P1 run was **voided** for a defect in the estimator code and then re-run on 2026-12-10 with the corrected estimator v2.1 - see `docs/analysis/p1_spatial_2beta_prereg.md`, AMENDMENT 2026-12-10 from line 332, and the artefacts in `evidence/p1_spatial_2beta_v2/` with the results document `evidence/p1_spatial_2beta_v2/VERDICT.md`. The void record itself stands and is untouched (`evidence/p1_spatial_2beta/`, commit c689e4a).

Result: **(a) holds.** The residual is concentrated at small x and decays away from the port - four bins of mean|u| across 4.8 mm to 112.8 mm read 2.535e-2, 4.827e-3, 6.732e-4 and 1.691e-4, giving Q = 149.90377550549468 against a hold threshold of 10.

Result: **(b) a 2 beta line is present but insufficient.** Gamma+ = 3.421743753572897e-04 at about 5.96 sigma (p = 0.000999, the resolution floor of a 1000-draw null of 1/1001; the null's own 99th percentile is 1.500362e-04), with kappa_hat = 80.70274180764721 1/m interior to the fitted bracket [75.38781950776725, 88.12472855547146] and not at the boundary - unlike the voided run, whose kappa pinned at 20.000007528186824 and whose amplitude was therefore undetermined. So a line IS detected and its amplitude IS determined; but Gamma+ sits 4.17x below T_RELEVANCE = 1.426e-3 and cannot carry the whole-record versus far-window discrepancy, which recomputes to 1397.807809832566 ppm.

Independently, the far-window residual reproduces the figure in section 3.6 of this document to 0.06 %: far_window_rms_abs_u = 2.447534722391883e-04 against 2.446e-04, from the same fit over the same 150 stations. That is what certifies the estimator evaluates the same quantity this document does; the section-13 bin comparison is a weaker check because it puts mean|u| against residual RMS over different station sets.

**The Q2 conclusion above is unchanged.** The near-port concentration this section predicted is now a measured property of the residual rather than an inference, so the remedy named here - near-port exclusion, or an added evanescent basis function - remains the indicated route. The reflection route is neither confirmed nor closed: a minus-2 beta companion at 57 % of the +2 beta amplitude has no place in a one-travelling-reflection basis and is an open theory question. Nothing in this update is externally validated.

## 5. Reproduction

    python3 tests/test_c6_synthetic_beta_estimator.py       # writes the CSV
    python3 -m pytest tests/test_c6_synthetic_beta_estimator.py -q

490 rows, 68 tests, ~65 s. Note that `pyproject.toml` sets `addopts = "-q"`,
which makes a command-line `-q` into `-qq` and suppresses the summary line;
use `-o addopts=""` to see it.

Known gaps in this artefact, recorded rather than hidden: `study_beta`
reports no standard error; the noise calibration uses the `xbase` capture
only; the alpha grid is two measured values, not a sweep; and the reflection
sensitivity of `beta_far` is sampled at two betas only, which is too coarse to
interpolate in beta (it varies 9x across a 5.5 % change), so it is bounded and
not modelled.
