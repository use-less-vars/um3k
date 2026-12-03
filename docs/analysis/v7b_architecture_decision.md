# v7b - Architecture decision report: the three measurement architectures

## 1. Scope and labels

The architecture decision report required by `docs/design/te_rulings_v7b.md` (R6, the six questions, the
expected return) is complete through §10, §11 having been appended after review as an addendum that reconciles
the observation models. Nothing here is a gate verdict: no gate is passed, no
measurement campaign is authorised. File-and-line evidence for existing claims was taken from the tree as
recorded in `docs/analysis/v7_assignment_report.md` (B1, B2, C) and the provenance note at `83ae20b`.

**Labels (R12).** CODE - read from the tree at the cited line. ALGEBRA - derived here from the premises
stated beside it. MODEL/SYNTHETIC - a declared or simulated quantity. MEASURED - a value obtained from the
physical apparatus. No MEASURED value appears in this document because no campaign has been run, so MEASURED
occurs only as a statement of absence.

## 2. The three architectures

R6 requires the three to be distinguished throughout and never conflated. This section states each as an
equation, names what it consumes and emits, and points at the tree where it already exists.

| | A. One-plane V/I | B. Two-plane one-way | C. Two-plane split |
|---|---|---|---|
| data | V and I at one plane | V at two planes | V at two planes + gamma |
| equation | `Z = sum_k V_k conj(I_k) / sum_k I_k conj(I_k)` | `alpha = -Re(ln(V2/V1))/d`, `beta = -Im(ln(V2/V1))/d` | `[V1; V2] = [[1, 1], [a, b]] [A+; A-]` |
| free parameters | 2 real (Re Z, Im Z) | 2 real (alpha, beta) | 4 real (A+, A-) |
| emits | Z; a reflection only via a declared Z0 | alpha, beta; no A+/A-, no reflection | A+ and A-, hence A-/A+ |
| premise | the pair is one mode at that plane (C1) | the segment carries the assumed one-way wave | one-way formulation, plus gamma supplied from outside |
| in tree | `emfit/pulse_probe_pairing.py:85-88`, `:566`, `:615`; `emfit/ports.py:1429` | `emfit/independent_alpha.py:181`, `:221` | `emfit/ports.py:681` (alpha = 0 special case) |

### 2.1 A. One-plane V/I

CODE: the band-limited least-squares ratio
`Z = sum_k V_k conj(I_k) / sum_k I_k conj(I_k)` is stated at `emfit/pulse_probe_pairing.py:85-88`, formed at
`:566` (`_band_ratio`) and `:615` (`sample_impedance`); the time-domain counterpart is
`emfit/ports.py:1429 fit_station_impedance`. A reflection follows only through a declared `Z0`
(`Gamma = (Z - Z0)/(Z + Z0)`), which is what R6 means by "licenses impedance and, after qualification, local
Gamma". Two limits already recorded, not re-derived here: `Z0` is a declaration, not a measurement (report
section C(c)); and the production record supplies V alone, the current being synthesised from a declared
`Z0` in a test harness (report section C(e)).

The two real dimensions A discards (absolute level and overall phase) are exactly what `power_current_check`
tests: CODE at `emfit/ports.py:1737`, ratio `Re(V conj(I)) / (I conj(I) Re(z0))`, equal to 1 for a pure mode
and departing by at most `((1+G)/(1-G))**2 - 1` for a passive reflection ratio `G`. This is A's internal
residual, and it is a residual on mode purity, not on the value of `Z0`.

### 2.2 B. Two-plane one-way

CODE: `emfit/independent_alpha.py:181 alpha_from_amplitude_ratio` and `:221
beta_from_phase_progression`; two closed forms over one complex ratio, no fit anywhere in either. Written as
one line, B emits `alpha = -Re(ln rho)/d` and `beta = -Im(ln rho)/d` from `rho = V2/V1` (ALGEBRA: identical
to the code's log-magnitude and principal phase, since `ln rho = ln|rho| + j arg rho`). B consumes 4 real
data and emits 2, discarding the absolute level and overall phase of `V1`; it never forms A+ or A-, so it
"is not, by itself, a forward/backward wave splitter" (R6).

### 2.3 C. Two-plane split

MODEL/SYNTHETIC premise, from R6: `[V1; V2] = [[exp(-gamma x1), exp(+gamma x1)], [exp(-gamma x2),
exp(+gamma x2)]] [A+; A-]`, `gamma = alpha + j beta`. With the near plane at `x1 = 0` and `x2 = d` this is
`[V1; V2] = [[1, 1], [a, b]] [A+; A-]` with `a = exp(-gamma d)`, `b = exp(+gamma d)`, so
`A+ = (V1 b - V2)/(b - a)` and `A- = (V2 - V1 a)/(b - a)`; a local voltage-wave reflection ratio is `A-/A+`
(ALGEBRA, and the same algebra R6 states).

CODE: C already exists in the tree as `emfit/ports.py:681 travelling_waves(v1, v2, d, beta)`, whose
docstring carries the same two-line inverse and the identity `b - a == 2j sin(beta d)` (`:696`), and
`emfit/ports.py:727 reflection(v_plus, v_minus)` forms `v_minus/v_plus`. Its `beta` is cast to float
(`:708`), so the shipped splitter is the `alpha = 0` special case of C - see section 3(b).

### 2.4 B and C are not the same capability

The cleanest statement of the boundary is algebraic. Put `G = A-/A+` at the near plane and `rho = V2/V1`.
Under C's model `rho = exp(-gamma d) (1 + G exp(+2 gamma d))/(1 + G)`, so B's two outputs recover the line's
propagation constant only in the special case `G = 0`, where `rho = exp(-gamma d)` exactly (ALGEBRA).

For `G` not zero, B is biased by

`alpha_B - alpha = -(1/d) ln |(1 + G exp(2 gamma d))/(1 + G)|`,
`beta_B - beta = -(1/d) arg((1 + G exp(2 gamma d))/(1 + G))` (modulo `2 pi/d`),

first order in `G`, hence first order in the reflected wave B assumes away (ALGEBRA). Consequences, each
already latent in the tree and in R6:

* B cannot detect its own violation: it has no residual on the one-way premise, and `ROUTE_LIMITS`
  (`emfit/independent_alpha.py:111-119`) says as much - the bar is the declared per-plane noise propagated
  through the closed form and "cannot bound a systematic error common to both planes". (CODE + ALGEBRA)
* C cannot be credited from one two-plane record on its own. Per frequency C's unknowns are `A+` (2 real),
  `A-` (2 real) and `gamma` (2 real) = 6 real against 4 real data, so two real directions are unconstrained:
  `gamma` must come from outside the record, or from a dispersion model tying frequencies together.
  (ALGEBRA)
* The three candidate suppliers of `gamma` all fail today. (i) B's own ratio: not independent - it is the
  same two plane voltages, so `(B, C)` together is a reparameterisation, not a split measurement
  (ALGEBRA). (ii) A declared constant: a declaration, with the same status as A's `Z0` (CODE). (iii) An
  independent solve from geometry: the tree computes modal quantities for impedance definitions
  (`emfit/modal.py:56-68`, `emfit/mode2d.py:2402`) but no call site couples any of them to a pulse record
  (report section C(c)). MEASURED: absent.
* Therefore a two-plane acquisition gate does not by itself qualify a reflection estimator; forward/backward
  separation needs its own gate, as R6 requires. (R6, restated)

**Two further premises of the shipped splitter belong here, because they constrain B's route as well.**

* `beta` from a phase progression is known only modulo `2 pi/d`; the tree's spacing guard keeps
  `beta_max d` below a fraction of `pi`, which is what fixes the branch (CODE `emfit/independent_alpha.py:126-129`,
  citing `emfit/ports.py:1267-1284`; ALGEBRA for the modulo). (CODE + ALGEBRA)
* The two declarations the route is built on are: plane separation `12.0e-3` m, and per-plane noise of
  0.1 % on amplitude and 1 mrad on phase, "declared rather than measured - nothing in this module reads it
  back from data" (CODE `emfit/independent_alpha.py:128` and `:130-133`). The separation carries no stated
  uncertainty. MEASURED: absent for both.

### 2.5 Non-equivalence in one table

| question | A | B | C |
|---|---|---|---|
| needs a current channel | yes | no | no |
| needs two planes | no | yes | yes |
| needs gamma independently | no | no | yes |
| emits a reflection directly | no | no | yes (`A-/A+`) |
| internal residual on its own premise | yes (`ports.py:1737`) | none | none (exact when gamma is right) |
| singular anywhere | no | no | yes, at `d = n lambda_g/2` |

## 3. Architecture C against the tree

This section answers one question about C: how much of it already exists, on what premises, and what anything
built on it would inherit. It is a census and an error analysis, not a verdict.

**(a) What the tree contains.** CODE: `emfit/ports.py:681 travelling_waves(v1, v2, d, beta)` inverts
`v1 = A+ + A-`, `v2 = A+ exp(-j beta d) + A- exp(+j beta d)` and returns `(A+, A-)` at probe 1; the docstring
carries the inverse and the identity `b - a == 2j sin(beta d)` (`:696`). `emfit/ports.py:727 reflection`
forms `v_minus/v_plus` and refuses a zero forward wave. `emfit/ports.py:710-717` refuses probes a multiple of
a half wavelength apart (`|sin(beta d)| <= 1e-12 max(1, |x|)`) instead of returning noise, and
`emfit/ports.py:1267-1284 suggest_probe_spacing` picks a separation below that limit. All three are analytic
primitives: the module's own header states that nothing there touches the stepper (`emfit/ports.py:39-40`).

**(b) What `alpha != 0` costs.** The moved premise first, then what follows from it.

* `beta` is real and `alpha` is dropped (`emfit/ports.py:708`, float cast): the weights are `exp(-j beta d)`
  and `exp(+j beta d)` where C's equations want `exp(-gamma d)` and `exp(+gamma d)`. The reconstruction is
  exact iff `alpha d = 0`, and otherwise the error is first order in `alpha d`, amplified as in section 4.
  (ALGEBRA)

ALGEBRA, first order in `eps = alpha d`. Put `x = beta d`, `a_s = exp(-j x)`, `b_s = exp(+j x)`, so the
shipped weights give `Â+ = (V1 b_s - V2)/(b_s - a_s)` and `Â- = (V2 - V1 a_s)/(b_s - a_s)`. Substituting the
true `V1 = A+ + A-`, `V2 = A+ exp(-gamma d) + A- exp(+gamma d)` with `gamma = alpha + j beta`:

| quantity | first order in `eps = alpha d` |
|---|---|
| `Â+` | `A+ (1 + eps exp(-j x)/(2j sin x)) - A- (eps exp(+j x)/(2j sin x))` |
| `Â-` | `A- (1 + eps exp(+j x)/(2j sin x)) - A+ (eps exp(-j x)/(2j sin x))` |

Two readings. `eps -> 0` reproduces the exact split of section 2.3, as it must. And in a one-way record
(`A- = 0`) the relative bias of `Â+` is `eps/(2 sin x)` in magnitude: `eps/2` at `x = pi/2`, unbounded as
`x -> n pi`. So the drop is a bias, not a noise. It does not average out of repeated records, and its size
relative to the accuracy sought is set by `alpha d` together with the operating point. No number is quoted:
`alpha` on a capture is MEASURED, and MEASURED is absent.

Note what the interface settles: the lossy case is not merely unhandled, it is unrepresentable. CODE: `:708`
casts `beta` to float, so a complex propagation constant cannot be passed to the shipped function at all, and
no caller in the tree passes one (part (c)).

**(c) Who reaches it.** CODE, census of the tree with `.scratch` and `.git` excluded.

| caller | call | what it supplies |
|---|---|---|
| `emfit/modal.py:807` | `travelling_waves(v[0], v[-1], d, beta)` | the modal station fit's `beta` |
| `emfit/modal_harness.py:146` | `split_forward_backward(v1, v2, d, beta)` | a wrapper, `float()` casts |
| `tools/modal_beta_probe.py` | via `split_forward_backward` | an iterated trial `beta` |
| `tools/modal_splitfix.py:37` | via `split_forward_backward` | a trial-`beta` sweep |
| `tests/test_ports.py:209`, `:217`, `:230`, `:244`, `:262`, `:270`, `:384` | direct | declared `d`, `beta` |
| `tests/test_evolve_loads.py:176-177` | direct | `K * DX`, `BETA1` |
| `tests/test_port_parallel_plate.py:210-211` | direct | a fitted `beta` per port |
| `tests/test_c3_synthetic_gamma.py:220` | direct | declared `beta`, `d` |

Every one of them supplies `d` and `beta`; none supplies `gamma`. CODE: nothing on the pulse path calls the
splitter. `tools/host/pulse-reflection/` contains no reference to `travelling_waves` or `reflection(`;
`run_pulse.py` imports `emfit.pml` (`:916`) and `emfit.studies` (`:994`) at call time only, and touches
`emfit.ports` solely through the `run_s0_pecbox` -> `plane_voltage` chain its own note describes
(`:1082-1083`). No pulse-path module takes, or needs, a forward/backward split today.

**(d) What the C3 artefact covers.** CODE: `tests/test_c3_synthetic_gamma.py` is the only C3 artefact, and
its sole `emfit` import is `from emfit.ports import DftAccumulator, reflection, travelling_waves` (`:75`). The
record is built in the file from the travelling-wave solution at two probes and fed through those primitives
unmodified (`:30-36`). What it asserts about the splitter:

* separation recovers a declared pair - case (iii), `v_minus = 0.25 exp(2.1j)`, asserts
  `assert abs(abs(est.gamma) - 0.25) <= mag` (T6); case (ii), `v_minus = exp(0.7j)`, asserts
  `assert abs(abs(est.gamma) - 1.0) <= mag` (T5);
* the refusal path - `with pytest.raises(ValueError, match="half wavelengths")` (`:606-607`);
* one operating point only - `lambda = 4 m`, `d = 1 m = lambda/4`, `theta = pi/2` and `sin(theta) == 1`
  exactly (`:38-40`, T7), which is the best-conditioned point of section 4.

Mutation coverage is real, and it is coverage of the *estimator*, not of the splitter. CODE: the `MUTATIONS`
dict holds M0 the control, M1 the null splitter `(v1, 0)`, M2a and M2b scale errors, M3 the two outputs
swapped, M4 the imaginary part dropped, M5 a `beta` re-fitted from the record; each takes an unmutated result
and returns `(v_plus, v_minus)`, scored against a truth declared before any measurement (T0). None of them
perturbs `d`, `beta` or the weights inside `travelling_waves`, and every record in the file is lossless, so
the bias of part (b) is untested there and untestable through that interface.

**(e) What remains absent.** Three statements, each an absence rather than a defect, because the shipped
function does not claim the lossy case. No caller supplies an independently sourced `gamma` to a split
(part (c)). No test exercises the splitter with `alpha d != 0` (part (d)). No captured record has been put
through it: MEASURED, absent. So the tree contains C's algebra and its refusal, on synthetic lossless
records, and nothing more.

## 4. Conditioning of the two-plane inversion

Take `M = [[1, 1], [a, b]]` with `a = exp(-gamma d)`, `b = exp(+gamma d)` and, for the conditioning alone,
`gamma = j beta` (real `beta`, no attenuation).

* `det M = b - a = 2j sin(beta d)`, so the inversion is singular exactly when `beta d = n pi`, i.e.
  `d = n lambda_g/2`: the two planes see the same equation twice and no split exists (ALGEBRA; the same
  identity and the same refusal are in CODE at `emfit/ports.py:681-701` and `:710-717`).
* `M M^H = [[2, 2 cos(beta d)], [2 cos(beta d), 2]]`, so the singular values are `2 cos(beta d/2)` and
  `2 sin(beta d/2)` in magnitude, and the relative-error condition number is
  `kappa = max(|tan(beta d/2)|, |cot(beta d/2)|)`, with absolute amplification
  `1/sigma_min = 1/(2 min(|cos(beta d/2)|, |sin(beta d/2)|))` (ALGEBRA).
* `kappa = 1` at `beta d = pi/2`, i.e. `d = lambda_g/4`, and it diverges at `beta d = n pi`; it is symmetric
  about `pi/2`, so a short separation is as badly conditioned as a near-half-wave one (ALGEBRA).

| beta d / pi | kappa | absolute amplification |
|---|---|---|
| 0.10 | 6.314 | 3.196 |
| 0.25 | 2.414 | 1.307 |
| 0.50 | 1 | 0.7071 |
| 0.75 | 2.414 | 1.307 |
| 0.90 | 6.314 | 3.196 |
| 0.99 | 63.66 | 31.83 |

* Reading the table: over the band, `kappa` spans nearly two orders of magnitude for a fixed separation. The band
  on which the two planes "remain distinguishable" (R6's sixth bullet) is therefore set by `beta d`, not by
  the noise level: at `0.1 pi` a relative measurement error is multiplied by about 6.3, at `0.5 pi` by 1.
  (ALGEBRA)
* This is where A, B and C pull apart on one acquisition geometry. B's closed forms want a small `beta d`
  (well-resolved phase), C's inversion wants `beta d` near `pi/2`; no separation serves both. That is a
  statement the equations settle, not a recommendation. (ALGEBRA)
* The statement does not transfer out of C. A forms no matrix, so "condition number" has no referent there
  (report section C(d)); B's routes are closed forms over one ratio each, so their precision is error
  propagation through `-ln(r)/d` and `-arg(rho)/d`, which is C6's business, not conditioning. (ALGEBRA)
* No bar is proposed here. A bar would need the band, the separation with its uncertainty, and the noise
  model; two of the three are declared only (`emfit/independent_alpha.py:128`, `:130-133`) and the
  separation's uncertainty is not declared at all (CODE). MEASURED: absent.

## 5. The gate structure this implies

R6 requires a separate named gate for synchronised two-plane single-field acquisition, and a second,
separate gate if forward/backward separation is pursued. Naming them `C11` (acquisition) and `C12`
(separation) for reference only: the names are internal to this report and pending TE ratification, and no
such gate has been written, specified in full, or run.

| gate | subject | depends on | does not depend on | status |
|---|---|---|---|---|
| C11 | two-plane single-field acquisition: the six R6 bullets | nothing already frozen | C1; C2 (no `Z0`, no Gamma is formed) | not built |
| C12 | forward/backward separation `A+/A-` against known synthetic pairs | C11; a gamma supplier with a stated uncertainty; the band from section 4 | C2 for the ratio itself; C3 as frozen | not built |
| C3 (frozen) | the ports channel splitter on a `(V, I)` pair | - | does not migrate: its question lands on A's band ratio (`emfit/pulse_probe_pairing.py:566`) or on B's two closed forms | unchanged |

* Why C11 does not inherit C2: C2 asks which `Z0` definition forms `Gamma`. A two-plane acquisition forms
  no `Z0` at all, so the definition spread has no entry point there (ALGEBRA on the equations of section 1).
* Why C12 does not inherit C2 either: `A-/A+` is already a reflection ratio and needs no `Z0`; a `Z0` enters
  only when that ratio is turned into an impedance. What C12 inherits instead is section 4's conditioning
  and the missing independent `gamma` of section 2.
* C11 does not discharge C1. C1 keeps its meaning: paired V/I or E/H at one plane (R6).
* No gate in this table passes. Nothing in this document authorises an acquisition.

## 6. The D_s estimator specification

v7's E1 specified `Var ~ sigma^2 / sum_n w_n |s_n|^2` for `D_s`. That is a one-parameter scalar covariance. As a
real-valued linear model it is one special case of a 2x2 covariance, and the record the tree defines does not
meet its conditions. Section 6 states the general form, instantiates it on the code-defined record and settles
carrier against band-effective. All numbers: `.scratch/v7b_s6_ds_estimator.py`, `sigma = 1`, `w_n = 1`, 4 s.f.

### 6.1 The model and its covariance (ALGEBRA)

* `b_n = Re(D s_n) + e_n` with `s_n = p_n + i q_n`, so `b_n = X_n beta + e_n`, `X_n = [p_n, -q_n]`,
  `beta = [Re D, Im D]^T`: two real parameters, one row per sample. (ALGEBRA)
* `beta_hat = (X' W X)^-1 X' W b`, `Cov = sigma^2 (X' W X)^-1`. The estimator's whole content is four weighted
  moments: `Spp = sum w p^2`, `Sqq = sum w q^2`, `Spq = sum w p q`, `Sw = sum w`. (ALGEBRA)
* `X' W X = [[Spp, -Spq], [-Spq, Sqq]]`, `det = Spp Sqq - Spq^2`,
  `mu± = (Spp + Sqq)/2 ± sqrt(((Spp - Sqq)/2)^2 + Spq^2)`, `kappa = mu_max/mu_min`. (ALGEBRA)
* Amplitude and phase are not the estimator's axes: the eigen-direction is `theta = atan2(-2 Spq, Spp - Sqq)/2`
  from the `Re D` axis, the well-determined combination `Re(D e^-i theta)`, the ill-determined one
  `Im(D e^-i theta)`. With `rho = Spq/sqrt(Spp Sqq)`, `sigma_|D|^2 = (ReD^2 s_Re^2 + ImD^2 s_Im^2 +
  2 ReD ImD rho s_Re s_Im)/|D|^2` and `sigma_arg = s_perp/|D|`, `s_perp` the root variance orthogonal to the
  `(Re D, Im D)` direction. (ALGEBRA)
* Reduction, exact: `Spq = 0` **and** `Spp = Sqq` give `X' W X = Spp I`, `det = Spp^2`, `kappa = 1`, no
  preferred direction, `Cov = (sigma^2/Spp) I`. Since `sum w |s|^2 = Spp + Sqq = 2 Spp` there, this is
  `(2 sigma^2 / sum w |s_n|^2) I`: E1's form is that case at half its variance, `sigma` 0.7071 of the correct
  one, and exact only under both conditions. (ALGEBRA)
* Outside them the scalar form has no meaning, not a small error. Worst-direction ratio
  `sigma_scalar/sigma_true = sqrt(mu_min/(Spp(1+g)))`, `g = Sqq/Spp`: 0.7071 at `(g, rho) = (1, 0)`, 0.1581 at
  `(1, 0.9500)`, 0.5774 at `(0.5000, 0)`. (ALGEBRA)

### 6.2 The record the estimator runs on (CODE)

`emfit/studies.py:4017-4018` drives the solver with `drive * ricker(n*dt, 2.0/f_pulse, f_pulse)`;
`emfit/evolve.py:64-73` is that `ricker`, `a = pi*fmax*(t - t0)`, returning `(1 - 2 a^2) exp(-a^2)`. Constants:
`tools/host/pulse-reflection/run_pulse.py:46` `DT_FROZEN = 5.084199652082656e-13`, `:52` `NSTEPS = 3200`, `:53`
`F_PULSE = 5.83e9`, `t0 = 2/f_pulse` (`studies.py:4013-4016`). Reproduced whole: no envelope fitted, no window.

| quantity | value |
|---|---|
| `t0 = 2/f_pulse` | 3.4305e-10 s = 674.7437 steps |
| peak sample | 0.999983 at n = 675 |
| `s_0` | -5.580e-16 |
| `s_3199` | -1.219e-237 |
| samples with `abs(s_n) >= 1e-3` | 674 of 3200 |
| `max abs(Im s_n)` | 0.0000e+00 |
| array dtype | float64 |

### 6.3 Quadrature: determined, not assumed (CODE, MODEL/SYNTHETIC)

* The template is REAL. `evolve.py:71-73` returns `(1 - 2a^2) exp(-a^2)` from a real `a`; the drive at
  `studies.py:4017-4018` multiplies it by a real amplitude; the array is `float64` with
  `max abs(Im s_n) = 0.0000e+00` over all 3200 samples. (CODE)
* So in the sample basis `q_n = 0` identically: `Spp = 100.94`, `Sqq = 0.0000`, `Spq = 0.0000`, `Sw = 3200`,
  `det = 0.0000`, rank 1, `kappa` infinite. Only `Re D` is identifiable, `sigma_ReD = 1/sqrt(Spp) = 9.9531e-2`;
  `Im D` carries no information, so `arg D` is unidentifiable in this basis and `|D|` collapses to `|Re D|`.
  (ALGEBRA on the code's array)
* A condition on the acquisition, not a recommendation: rank 2 needs a record carrying a second, linearly
  independent template — a carrier-bearing source, or two source waveforms with a shared unknown `D`. (ALGEBRA)
* The same array in its own DFT bins is rank 2, and that quadrature is not structural: `ricker(t - t0)` is real
  and even in `(t - t0)`, so the spectrum's only phase is the linear one of the arrival at `t0`. Over the 33
  non-negative bins with `abs(S) >= 1e-4 max abs(S)` (DC excluded): `Spp = Sqq = 8.0755e4`, `Spq = -1.4609`,
  `g = 1.0000`, `rho = -1.8090e-5`, `det = 6.5214e9`, `kappa = 1.0000`, `sigma_ReD = sigma_ImD = 3.5190e-3`,
  semi-axes 3.5189e-3 / 3.5190e-3. One array, two bases, two different ranks: which basis the fit runs on is a
  specification choice and must be stated. (MODEL/SYNTHETIC, ALGEBRA)

### 6.4 The scalar form's error, as a number (ALGEBRA, MODEL/SYNTHETIC)

* Isotropic case it assumes: `sigma_scalar/sigma_true = 0.7071` exactly, so E1 understates `sigma` by 1.4142.
  On the record's exact Hilbert pair (`Spq = -2.6645e-15`, `Spp = Sqq = 100.94`): per-component
  `Cov = 9.9061e-3` against `sigma^2/sum w|s|^2 = 4.9531e-3`. (MODEL/SYNTHETIC)
* Sample basis: 0.0000 — the form reports 9.9531e-2 where the truth along `Im D` is unbounded; degenerate, so
  the meaningful number is the one above. Bin basis: 0.7071, the same `sqrt(2)`. (ALGEBRA)

### 6.5 The test that decides it (ALGEBRA)

* Statistic `rho_hat = Spq/sqrt(Spp Sqq)`, `g_hat = Sqq/Spp`, from the four moments. Null: `rho = 0` (the two
  normal equations decouple) and `g = 1` (equal power in the two halves) — exactly the reduction's conditions,
  so the test is of the scalar form's admissibility, not of data quality. (ALGEBRA)
* Pass region for a future implementation: `abs(rho_hat) <= 0.05` and `abs(g_hat - 1) <= 0.05` on a declared
  sample set with `w_n` stated. The record's bin basis passes (`rho_hat = -1.8090e-5`, `g_hat = 1.0000`); its
  sample basis cannot be tested (`0/0`). A pass licenses the shape, not the scale: the winning case still
  carries the 0.7071, and the most it licenses is `2 sigma^2/sum w|s|^2`, never `sigma^2/sum w|s|^2`.
  (ALGEBRA)
* This record is MODEL/SYNTHETIC: section 6 specifies the test and runs nothing. No measured record exists in
  the tree to run it on. MEASURED: absent.

### 6.6 Carrier against band-effective (ALGEBRA, MODEL/SYNTHETIC)

Extend to `b_n = Re((D0 + D1 (omega_n - omega0)) s_n)`, `omega0 = 2 pi F_PULSE`, on the bin basis; the
four-column design is rank 4, `cond = 13.91` with `domega` scaled by its own rms. `sigma_D0 = 3.5792e-3` (worst
direction, `abs(D0) = 1`); `sigma_D1 = 2.7941e-13` per rad/s; design moment `dw_rms = 4.6846e10` rad/s; first
design moment `<domega>_{|s|^2} = 2.3387e9` rad/s `= 0.0499 dw_rms`. Hence `sigma_D1/abs(D1) = 0.1309` at
`abs(D1) = 0.10 abs(D0)/dw_rms`, and 1.309 at `0.01`. (ALGEBRA)

* `abs(D_bar - D0) = abs(D1) <domega>_{|s|^2} = 0.0499 abs(D1) dw_rms`; at the 10 per cent variation that is
  4.989e-3 `abs(D0)`, i.e. 1.3948 times `sigma_D0`. (ALGEBRA)
* Naming conclusion: the record fixes the coefficient at the carrier and cannot separate it from a
  band-effective value, so the measurand must be named `D_s(omega0)` at 5.83 GHz, and any band-effective number
  must be quoted with the `D1` and the weighting it was formed under. (ALGEBRA, MODEL/SYNTHETIC)

### 6.7 What section 6 is

* CODE: the template, its constants, its dtype (`evolve.py:64-73`, `studies.py:4017-4018`, `run_pulse.py:46`,
  `:52`, `:53`).
* ALGEBRA: the 2x2 covariance, `det`, `kappa`, the eigen-directions, the reduction, the `sqrt(2)`, the test
  statistic, the `D0/D1` design.
* MODEL/SYNTHETIC: every number above — arithmetic on the code's own array, one synthetic record, no noise draw.
* MEASURED: absent. No measured record was read, and none is claimed.

## 7. Synthetic truth: what would independently establish A+ and A-

Section 6 settled the covariance of `D_s` on the tree's own record. Section 7 asks the prior question: what
evidence would establish the two outputs the split architecture exists for — `A+` and `A-` — and what that
evidence would be worth. It is a specification of tests, not a report that they were run: nothing in this
section was executed against the tree. Numbers: `.scratch/v7b_s7_synthetic_truth.py`, `sigma = 1`, `w = 1`, 4 s.f.

### 7.1 Three grades of truth, and the grade the tree has (CODE)

* GRADE 1, self-consistency: the truth is the estimator's own forward model. Lossless, and it can only catch an
  implementation bug against a stated model — a wrong model passes it.
* GRADE 2, forward model: the truth is an independently derived closed form of the same physics, a second
  algebra rather than the estimator's code path. It catches specification/implementation divergence, and cannot
  catch an error the two derivations share.
* GRADE 3, independent standard: the truth comes from outside both — a characterised material or canonical
  geometry with a known `D`, or an independent instrument. It is the only grade that can establish a physical
  claim, and it needs a measured record.
* The tree reaches GRADE 2 and no higher. `tests/test_c3_synthetic_gamma.py` declares its Arm B truth from closed
  forms in the file itself (`:108-110`, "magnitude and phase, `math` only, never the splitter"), builds its
  record in the file (`N = 2000`, `dt = 500/(F0 N)`, no noise, no solver), and its mutations `test_t10`..
  `test_t14` are output-only: they take an unmutated `Estimate` and return `(v_plus, v_minus)` (`:326-327`). The
  file's own docstring is right about its scope — it licenses the splitter's algebra on a lossless declared
  record, it is not a standard for the lossy case, and it does not reach `D_s`.
* Label consequence: any statement of the form "`A+` and `A-` are established" is MODEL/SYNTHETIC at GRADE 2 or
  below unless it cites a GRADE 3 standard. This is a labelling rule; it recommends no acquisition.

### 7.2 The construction: inject, split, invert, recover (ALGEBRA, MODEL/SYNTHETIC)

Two planes, one-way model: `v1 = A+ + A-`, `v2 = A+ e^-gd + A- e^+gd`, with `gd = (alpha + i beta) d`,
`x = beta d`, `eps = alpha d`. Inversion, exact: `A+ = (v1 e^+gd - v2)/(e^gd - e^-gd)`,
`A- = (v2 - v1 e^-gd)/(e^gd - e^-gd)`. Inject `(A+, A-) = (1, 0.3)`, `x = pi/2`, `eps = 0`: recovery to
`5.5511e-17`, the float64 floor. The construction is lossless, so a bar at `1e-12` clears it by four decades and
only if the algebra is literally right — there is no tolerance slack in which a defect can hide.

The falsifiable half is the lossy case. Drop `alpha` from the forward model while the data carry it:

| `eps = alpha d` | rel bias `A+` | `eps/(2 sin x)` | ratio | rel bias `A-` |
|---|---|---|---|---|
| 0.01 | 6.4830e-3 | 5.0000e-3 | 1.2965 | 2.1609e-2 |
| 0.05 | 3.2076e-2 | 2.5000e-2 | 1.2830 | 1.0692e-1 |
| 0.10 | 6.3357e-2 | 5.0000e-2 | 1.2671 | 2.1119e-1 |
| 0.20 | 1.2385e-1 | 1.0000e-1 | 1.2385 | 4.1282e-1 |
| 0.50 | 2.9404e-1 | 2.5000e-1 | 1.1762 | 9.8014e-1 |
| 1.00 | 5.7380e-1 | 5.0000e-1 | 1.1476 | 1.9127e+0 |

* Predicted one-way relative bias: `eps abs(e^-ix - r e^+ix) / (2 sin x)`, `r = A-/A+` — that is, `eps/(2 sin x)`
  times a mix factor in `[1-r, 1+r]` = `[0.7000, 1.3000]` here. The local slope at `eps = 1e-3` is
  `6.4980e-4 / 1e-3 = 0.6498`, the predicted `(1+r)/(2 sin x) = 0.6500`; the table's ratio falls to 1.1476 at
  `eps = 1` because the linearisation saturates there. (ALGEBRA, MODEL/SYNTHETIC)
* The inequality, written so that it fails if the bias is absent: `rel bias A+ >= 0.7000 eps/(2 sin x)` at every
  `eps` in the table. A forward model that silently carries `alpha` returns `~1e-16` and misses that bound by 13
  to 15 decades; the measured ratios, 1.1476 to 1.2965, clear it. A test that only asks for "recovered to
  `1e-12`" passes vacuously in both cases and distinguishes nothing; this one cannot. (MODEL/SYNTHETIC)
* The construction also fixes the sign convention: `v1` is exchange-symmetric in `(A+, A-)`, and only the
  `e^-gd` / `e^+gd` asymmetry says which output is `A+`. (ALGEBRA)

### 7.3 Five mutations, their injection points and their signatures (ALGEBRA, MODEL/SYNTHETIC)

Every mutation is injected inside the forward model or at the splitter's declared inputs (`d`, `beta`). None is
applied to the estimator's output: an output-side mutation cannot separate a wrong answer from a wrong test,
which is exactly the limitation of the c3 mutations in 7.1.

| # | mutation | injected at | expected signature | detects |
|---|---|---|---|---|
| M1 | `d -> d + c dt`, one sample spacing, nothing else changed | splitter's declared separation | `2 pi f_pulse dt = 1.8624e-2` rad of phase; one-way rel bias `1.1779e-2` in `A+` at `eps = 0.05`, against `9.3120e-3` from `dphi/(2 sin x)`, ratio 1.2650 | an undeclared or rounded `d`, and any bar loose enough to admit a 1 per cent geometry error |
| M2 | `A- -> -A-` | forward model | recovered `A- = -0.3`, error `6.0000e-1 = 2 abs(A-)`, phase error exactly `pi` | a sign or conjugation convention error, invisible to any magnitude-only bar |
| M3 | `alpha` dropped from the forward model | forward model | local slope of rel bias against `eps` is `0.6498` against the predicted `0.6500`; with `alpha` present it is `~1e-16/eps` | lossless-versus-lossy ambiguity; must be run at `eps <= 0.01`, where the table is linear |
| M4 | quadrature removed: `q_n` dropped, `Im s = 0` assumed | forward model, on the real baseband record | `det = 0`, rank 1, `sigma_ReD = 9.9531e-2`, `Im D` unbounded | silent rank collapse; the required signature is a loud refusal on a rank guard, never a recovered pair |
| M5 | noise only, `D = 0`, `sigma = 1` | forward model (the noise draw) | spread must match `sigma^2 (X'WX)^-1`: `abs(sd_hat/pred - 1) <= 3/sqrt(2R) = 6.7082e-2` at `R = 1000`, `3.3541e-2` at `R = 4000` | an under- or over-stated covariance — the only one of the five that tests the uncertainty claim rather than the point estimate |

* Mapping, stated once: M1 detects a geometry/`d` error, M2 a sign convention, M3 lossless-versus-lossy, M4 rank
  and identifiability, M5 the covariance scale. These are five distinct failures; no one of them substitutes for
  another, and none is detected by a residual that reports only "close". (MODEL/SYNTHETIC)
* M4's signature is deliberately an assertion of refusal. On the tree's record `b_n = Re(D) p_n` identically, so
  every `Im D` fits equally well (7.4); a test that asks for recovery there asks for a number the record does not
  contain. (ALGEBRA, on the section 6 array)

### 7.4 Known complex D, and identifiability as a property of the acquisition (ALGEBRA, MODEL/SYNTHETIC)

* Rank 2, the case where a phase claim is even expressible. Synthetic design, 33 rows, template halves drawn iid
  `N(0, 1)`: inject `D = 0.8 e^(i 0.7)`, recover `abs(Dhat - D) = 2.4825e-16` and
  `abs(arg Dhat - arg D) = 3.3307e-16` rad. Per 6.1, `s_Re = 0.1598`, `s_Im = 0.1514`, `rho = -0.02438`, hence
  `sigma_abs(D) = 0.1545` and `sigma_arg = s_perp/abs(D) = 0.1960` rad. The assertion is two-sided: `arg Dhat`
  inside a stated multiple of `sigma_arg`, and `sigma_arg` itself inside a declared bar. A phase quoted without
  its `sigma_arg` is not a claim about a phase. (MODEL/SYNTHETIC)
* Rank 1, the tree's real baseband record. `s_n` is real, so `b_n = Re(D) p_n` identically: the residual is
  invariant to `Im D`, `max_phi abs(RSS(phi) - RSS(0)) = 0` exactly in float64, `det = 0`, rank 1,
  `sigma_ReD = 9.9531e-2`. The correct assertion is therefore an assertion of failure — the estimator refuses,
  or reports `arg D` unidentifiable — not one of recovery. (ALGEBRA, MODEL/SYNTHETIC)
* Identifiability is a property of the acquisition, not of the estimator and not of data quality: it is the rank
  of `X'WX`, which needs two linearly independent template halves or a carrier-bearing source (6.3). Recorded as
  a condition. (ALGEBRA)

### 7.5 What none of it establishes (labels)

* Grade: every test in 7.2 to 7.4 is GRADE 1 or GRADE 2. None is a standard. Running all five mutations on
  synthetic records cannot move `A+`, `A-` or `D_s` out of MODEL/SYNTHETIC.
* Shared-physics errors survive all of it: if the split model is wrong for the structure, data and model are
  wrong together and every mutation above still behaves as tabulated. The same holds for a wrong `alpha` or
  `beta`, for a noise model that is not Gaussian at the declared `sigma`, and for a record whose template is not
  the tree's ricker at the tree's `t0`.
* Section 6 is untouched: the 0.7071, the `9.9531e-2`, and the carrier naming at 5.83 GHz stand as written
  there.
* MEASURED: absent. No measured record was read. Every number in section 7 is arithmetic on an injected pair,
  on one synthetic design, or on section 6's own array.

### 7.6 What section 7 is

* CODE: `tests/test_c3_synthetic_gamma.py:108-110`, `:326-327` and its docstring, read for the grade
  classification of 7.1. Nothing in section 7 was run against the tree.
* ALGEBRA: the inversion, the `eps/(2 sin x)` prediction and its mix factor, the local slope, the rank guard's
  condition, `sigma_arg`, the noise-spread bound.
* MODEL/SYNTHETIC: every number — one injected pair `(1, 0.3)`, one 33-row synthetic design, `R` noise draws,
  and section 6's array.
* MEASURED: absent.

## 8. Viability of the two-plane forward/backward route (route C)

This section answers one question: **if** everything the route needs were supplied,
what would it be worth, and what would still be missing? It is written in three
registers that are never mixed — (i) MATHEMATICALLY (what the algebra determines),
(ii) PRACTICALLY (what would have to exist for an acquisition to use it), and
(iii) AUTHORISED (what this document, or anything in the tree, currently permits).
Register (iii) is empty for every sentence in this section. Nothing here is a claim
that route C is achieved, and nothing here passes or partly passes any gate (§5).

### 8.1 What the route measures, and what it is allowed to know

Route C is the two-plane splitter at `emfit/ports.py:681`
(`travelling_waves(v1, v2, d, beta)`). One call, one frequency, two complex inputs,
two complex outputs. Counted out in real numbers per frequency:

| slot | symbols | real numbers | status |
| --- | --- | --- | --- |
| measured | `v1`, `v2` | 4 | record (does not exist yet) |
| unknown | `A+`, `A-` | 4 | the object of the measurement |
| declared known | `alpha`, `beta`, `d` | 3 (`beta`, `d` enter only as `beta*d`) | licence, not measurement |

The pair `(A+, A-)` is therefore determined exactly and only because `alpha`, `beta`
and `d` are *supplied*. There is no surplus equation in this count, so no record of
this form can ever check its own declared inputs — the inputs are load-bearing, and
every sensitivity in §8.2 is a statement about what happens when a load-bearing input
is wrong. This is the arithmetic content of §2.4 (iii); it is not a detail of the code.

Identifiability conditions, each carrying its own back-reference:

- **Rank.** The inversion is a 2x2 solve and needs a record that carries in-phase and
  quadrature content at the frequency in question. A baseband record that is rank 1
  leaves the pair undetermined no matter how many samples it has (§6.3, §7.4). This
  is a property of the record, not of the algebra.
- **Naming.** The quantity recovered is `D_s(omega0)` — a single-frequency value at a
  named carrier. A record whose carrier is not pinned to `omega0` returns a
  band-effective number, which is a different quantity (§6.6; 1 GHz of carrier
  uncertainty over 1 ps is 6.2832e-3 rad of phase, §8.2/S2).
- **Spacing.** The determinant is `b - a = 2j sin(beta*d)` (`emfit/ports.py:696`), so the
  inversion is singular at `d = n*lambda_g/2`; the code refuses that case
  (`emfit/ports.py:710-717`) and `suggest_probe_spacing` sizes it away (`:1267-1284`). The
  condition is algebraic, not procedural (§4).
- **Loss.** With `alpha = 0` the transform is lossless and exact; with `alpha > 0` the
  forward/backward weights are unequal, the bias is first order in `eps = alpha*d`,
  and it is unbounded as `beta*d -> n*pi` (§3(b)). The lossy case is a different
  problem, not a correction — the float cast at `emfit/ports.py:708` cannot even
  represent it (§3(b)).

### 8.2 Sensitivity, channel by channel

Setup for S1-S5, all MODEL/SYNTHETIC and first order: an injected pair with
`r = A-/A+ = 0.3`, `alpha = 0` except in S4, additive amplitude sigma `= 1` except in
S3, a TEM `beta = 122.188 rad/m` at 5.83 GHz, one sample period `c*dt = 1.5242e-4 m`.
Numbers from `.scratch/v7b_s8_sensitivity.py`. Amplitudes are quoted as fractions of
`|A+|`. `x = beta*d` throughout.

**S1 — Probe-separation error.** Writing `delta_d` for the separation error, the
coefficient per radian of `beta*delta_d` is `|r e^{ix} - e^{-ix}| / (2 sin x)`,
verified against direct evaluation to the digits printed:

| `x` | 0.1pi | 0.25pi | 0.5pi | 0.75pi | 0.9pi |
| --- | --- | --- | --- | --- | --- |
| `A+` | 1.258108 | 0.738241 | 0.650000 | 0.738241 | 1.258109 |
| `A-` | 4.193693 | 2.460804 | 2.166667 | 2.460804 | 4.193696 |

`delta_d = 50 um` at `x = pi/2` is 6.1094e-3 rad, i.e. 3.9711e-3 of `|A+|`; one
sample period is 0.01862392 rad, the same step used for M1 in §7.3. The backward
amplitude carries 3.3x the forward coefficient everywhere, so the backward wave is
the reported quantity's weak point, not the forward one. Minimum is at `x = pi/2`,
but the minimum is shallow (0.650 vs 1.258: a factor of 1.94 across the whole table).

**S2 — Sample-timing skew between the two planes.** A skew `delta_t` gives a single
phase `phi = omega*delta_t` (on V2). Per radian of `phi`:

| `x` | `dA+/dphi` | `dA-/dphi` |
| --- | --- | --- |
| 0.5pi | `+0.350000j` | `-1.166667j` |
| 0.1pi | `-2.000494 + 0.350000j` | `+6.668314 - 1.166666j` |

At `x = pi/2` the channel is purely a rotation; away from it the coefficient acquires
a large real part, so a skew then changes magnitudes too, not just phase. Sizes:
1 ps is 0.036631 rad, i.e. 1.2820e-2 of `|A+|` forward and 4.2734e-2 backward;
10 ps is 0.36631 rad, i.e. 1.2749e-1 and 4.2498e-1. The backward amplitude is 3.333x
more sensitive than the forward one. `phi = omega*delta_t` is one number only at the
named carrier (§8.1, Naming); band-effective it is a linear-in-`omega` phase ramp, which
aliases into the propagation factor (§6.6).

**S3 — Additive noise.** With independent equal per-plane noise `sigma_V` the output
standard deviation is `sigma_V * sqrt(2)/|b-a| = sigma_V / (sqrt(2) |sin x|)`:

| `x` | 0.1pi / 0.9pi | 0.25pi | 0.5pi |
| --- | --- | --- | --- |
| `sigma_A± / sigma_V` | 2.288246 | 1.000000 | 0.707107 |
| `|b-a|` | 0.618034 | 1.414214 | 2.000000 |
| `1/sigma_min` (§4) | 3.196227 | 1.306563 | 0.707107 |

The two right-hand rows are not the same quantity and are shown separately: `1/sigma_min`
is the worst-direction matrix amplification (§4), `sqrt(2)/|b-a|` is the per-component
output scaling. Both are minimised at `x = pi/2`. Between `0.1pi` and `pi/2` the
per-component scaling improves by 3.24x (2.2883 -> 0.7071) in amplitude, i.e. 10.5x
in variance, and the worst-direction amplification by 4.52x; that is the whole reward
for the geometry. Averaging helps: `1/sqrt(N)` for `N` independent records, and `sigma_ReD = sigma/sqrt(Spp)`
on the `D_s` side, with `Spp` per §6.1; which moment sets it is left open (§7.5).

**S4 — Attenuation error (`alpha` wrong or omitted).** `alpha` is never measured
(§8.3); it enters as `eps = alpha*d`. One-way, the relative bias is
`eps/(2 sin x) = (alpha/beta) * x/(2 sin x)`:

| `x` | 0.1pi | 0.25pi | 0.5pi | 0.75pi | 0.9pi |
| --- | --- | --- | --- | --- | --- |
| bias, units of `alpha/beta` | 0.508320 | 0.555360 | 0.785398 | 1.666081 | 4.574883 |

Two-way, at `r = 0.3`, the per-unit-`eps` coefficient is 1.258108 / 0.738241 /
0.650000 / 0.738241 / 1.258108 at the same five `x`. The structure is not a small
correction: the bias grows monotonically without bound as `x -> pi`, and it is
already at the same order as the S1 channel at `x = 0.9pi`. **This is the one channel
where the geometry trade bites:** conditioning (`kappa`, §4; noise, S3) is best at
`x = pi/2`, while the attenuation bias (S4) is best as `x -> 0`. They pull in
opposite directions, so the separation is a constrained choice made against an
unknown `alpha`, not a free parameter to be set for convenience.

**S5 — Declared `beta` error (and the ambiguity if it is not declared).** Under the
licence `beta` is *supplied*, so there is no `2*pi` residue; the residue is
`delta_beta * d`, i.e. `delta_x = d * (delta_beta/beta)`, the same structure as S1
with `delta_d` replaced by `d*(delta_beta/beta)`. At the tree's declared separation
`d = 12.0e-3 m` (`emfit/independent_alpha.py:128`), `beta*d = 1.466253 rad
(= 0.46671 pi)`: inside the `pi/2` window, close to it. `delta_beta/beta = 1e-3` gives
`delta_x = 1.4663e-3` and 9.5306e-4 of `|A+|`; `1e-2` gives 9.5304e-3; at `d = 4 mm`
the same two cases are 3.1769e-4 and 3.1769e-3. The coefficient is `0.65 * delta_beta * d`
— a longer separation buys conditioning and multiplies the declared-`beta` error. If
`beta` is **not** supplied the licence is void: `beta` must come from the record, i.e.
from route B's ratio, which is not independent of `A+/A-` (§2.4 (i)), and the count
reads 6 real unknowns (`A+`, `A-`, `beta*d`, `alpha*d`) against 4 real data per
frequency — the pair is *not* determined at all, not merely badly determined.

**Summary.**

| channel | leading-order coefficient | BIAS / NOISE | reducible by averaging? |
| --- | --- | --- | --- |
| S1 placement `delta_d` | 0.650 per rad at `x = pi/2` (3.97e-3 per 50 um) | BIAS | no — systematic, and it moves with the geometry |
| S2 timing skew | 0.35 (`A+`) / 1.17 (`A-`) per rad at `x = pi/2`; 1.28e-2 / 4.27e-2 per ps | BIAS | no — systematic per acquisition; only measuring the skew removes it |
| S3 additive noise | `sigma_V/(sqrt2 sin x)`: 0.7071 at `x=pi/2`, 2.2883 at 0.1pi | NOISE | yes — `1/sqrt(N)`; `D_s` side `sigma/sqrt(Spp)` |
| S4 attenuation `eps` | `eps/(2 sin x)`: 0.508-4.575 `alpha/beta` | BIAS | no — it is a wrong input, not a fluctuation |
| S5 declared `beta` | `0.65 * delta_beta * d`: 9.53e-4 at 1e-3, `d = 12 mm` | BIAS | no — unless `beta` is improved |

Three of the five channels are systematic and none is reduced by more data. The route
cannot be optimised; at best it can be *chosen*, and only against an unknown `alpha`.

### 8.3 The three suppliers this route needs, and where the tree stands

Route C needs three things supplied from outside itself. Each is absent, and each
absence is a code-level fact, not a preference.

1. **An independent `alpha`.** The route exists and is exercised on nothing but
   synthetic fixtures: `alpha_from_amplitude_ratio` (`emfit/independent_alpha.py:181`)
   turns a near/far plane ratio into `alpha = -ln(|v_far|/|v_near|)/d`, and its only
   callers are `tests/test_c6_independent_beta_alpha.py:125`, `:380` and `:463`.
   `ROUTE_LIMITS` (`emfit/independent_alpha.py:111-119`) says why: the production
   record of `tools/host/pulse-reflection/` "carries no station- or plane-resolved
   voltages", so the route cannot be discharged from this repository's artefacts, and a
   two-plane difference cannot bound "a *systematic* error common to both planes (probe
   placement, ...)" — which is S1 and S4. The splitter has no `alpha` parameter at all
   (`travelling_waves(v1, v2, d, beta)`, `emfit/ports.py:681`), so attenuation enters
   only by declaration or by error; without this supplier S4's bias is not merely
   large — it is unpriced.
2. **An independent `beta`.** The declared value at `emfit/independent_alpha.py:128`
   (`12.0e-3 m`) and the per-plane noise at `:130-133` (0.1% amplitude, 1 mrad phase)
   are *declarations*, and the separation carries **no stated uncertainty** (`:123-128`;
   `_separation`, `:161-169`, refuses to run without one) — the exact quantity S1 needs.
   Every `beta` that enters a split comes from a declaration or from an iterated trial
   value inside route B's own loop (`emfit/modal.py:807`, `emfit/modal_harness.py:146`,
   reached from `tools/modal_splitfix.py:37`), i.e. from route B's ratio, which is not
   independent (§2.4 (i)). Without this supplier S5 applies, and S1-S4 cannot even be
   written in the declared form, because `beta` and `d` are exactly the inputs.
3. **A quadrature-bearing record.** The full-pulse path never calls the splitter
   (`tools/host/pulse-reflection/` names neither `travelling_waves` nor `reflection`,
   §3(c)), and the only `gamma`-bearing record the tree builds is a *real* baseband
   ricker (`emfit/evolve.py:64-73`, driven by `emfit/studies.py:4017-4018`), whose rank
   is 1 (§6.3). Until it exists, noise level, geometry and record count are irrelevant.

### 8.4 Verdict, in the three registers

**(i) MATHEMATICALLY — yes, conditionally and only as algebra.** Given `(alpha, beta, d)`
as declared inputs, two complex plane readings determine the forward and backward
amplitudes at one frequency, exactly in the lossless case and to first order in
`eps = alpha*d` otherwise, provided `beta*d` is not at `n*pi` and `|b-a|` is kept away
from its zeros. The conditioning is `kappa = max(|tan(x/2)|, |cot(x/2)|)`, unity at
`x = pi/2` and 6.314 at `0.1pi` (§4). This is a statement about a 2x2 solve. It says
nothing about any record that exists, and it is *not* conditional on anything being
measured, which is exactly why it is the weakest of the three registers.

**(ii) PRACTICALLY — CONDITIONAL, and the conditions are unmet.** Route C would be
worth building **ONLY IF** all four of the following held: (a) an independently
measured `alpha` with a stated uncertainty — for S4; (b) an independently measured
`beta` with a stated uncertainty — for S5, and because (c) `d` must be declared with
an uncertainty, which today it is not (`emfit/independent_alpha.py:128-133`); (d) a
rank-2, `omega0`-named, quadrature-bearing record — for identifiability at all
(§8.3.3, §6.3). The condition is not "the route needs better numbers" but "the route
needs three measurements that do not exist and a geometry that cannot be optimised".
Since (a)-(d) are all unmet this is **not** a viability claim; it is the definition of
the work an acquisition gate would have to exist before it could be assessed.

**(iii) AUTHORISED — nothing.** No gate is passed, partly passed, or moved. C11
(acquisition) and C12 (separation) are this document's own names, pending
ratification by TE, and neither is built (§5). The argument of §2.4 is why C is a
different capability, not a stronger version of B and not a refinement of it, and the
geometry cannot be co-optimised: B wants small `beta*d`, C's conditioning wants
`beta*d = pi/2`, and §8.2/S4 adds a third pull toward small `x` — no `x` satisfies all
three, so the two routes cannot share one acquisition geometry by construction.

An honest closing line for §8: the most dangerous single channel is **S4**. S1, S2 and
S5 are each exercised against an error whose order of magnitude is stated rather than
measured, and S3 is noise. S4 depends on `alpha`, which appears nowhere in the tree as a measured value
and which enters without bound as `beta*d -> n*pi`; it is simultaneously the largest
lever, the least known input, and the one that sets the geometry.

## 9. What this document has not established

Per §7's four-label discipline: **CODE** (verified in the tree), **ALGEBRA** (derived
here), **MODEL/SYNTHETIC** (invented inputs), **MEASURED** (an actual record). MEASURED
is absent throughout, with the single local exception noted in §7.1 — a synthetic
fixture file, not a measurement.

- The rank-1 result is about a **code-defined baseband record**, not an object; it
  describes what the tree's own pulse record can carry (§6.2, §6.3).
- No physical `alpha` or `beta` appears anywhere in the tree: only declared constants
  and iterated trial values (§2.4, §3(c); `emfit/independent_alpha.py:128-133`).
- `D_s` has never been estimated from a propagation record (§6.5).
- The full-pulse path never reaches the splitter (§3(c)).
- The C3 artefact is GRADE 2 and its mutations are output-only (§7.1, §3(d)).
- **No sensitivity number in §8.2 is validated against a solver record** — no solver
  was run for §8; the numbers come from an injected pair and a declared TEM `beta`.
- C11 and C12 are this document's own names, pending TE ratification, and unbuilt (§5).
- §2.5's non-equivalence result is unaffected by anything added in §6-§8.

**Label triple for this section.** CODE for every citation; ALGEBRA for §8.1, the S1
identity, and the S3 and S4 forms; MODEL/SYNTHETIC for the injected `r = 0.3`, the
`sigma = 1` convention, the TEM `beta` and the M1 step; MEASURED absent.

## 10. Re-derivation of the two withheld results (R8, R9)

Correspondence appendix: it derives nothing new. It records where each withheld result
stands, and names the number that replaces it. No label moves; MEASURED stays absent.

### 10.1 R8 — the withdrawn conditioning pair (`142`, `6.69e-3`)

The pair `142` / `6.69e-3` — named only here, and only as withdrawn; neither occurs
anywhere else in this document — came from a Gaussian-envelope surrogate and is withdrawn as conditioning
for the acquisition. It is not reproducible as a property of the waveform, because
conditioning is not a property of the waveform: it is a property of (waveform, basis).

| basis | matrix | `kappa` | source |
| --- | --- | --- | --- |
| Gaussian envelope surrogate (withdrawn; never computed on the real template) | surrogate | `142` (withdrawn) | R8 |
| sample basis, actual template, 3200 samples | rank 1, `det = 0`; `Spp = 100.94`, `Sqq = Spq = 0` | infinite | §6.3 |
| DFT-bin basis, actual template, 33 bins | `Spp = Sqq = 8.0755e4`, `Spq = -1.4609`, `det = 6.5214e9` | `1.0000` | §6.3, §6.5 |

Three answers for one waveform — infinite, `142`, `1.0000` — so the number R8 asked for
exists only once the acquisition basis is declared: a real baseband record gives the sample
basis and rank 1, a carrier-referenced I/Q record gives the bin basis and is isotropic on
this template. The replacement for `142` is therefore not one number but the pair
(basis, `kappa`): (sample, infinite) for the record the tree can produce today, (DFT-bin,
`1.0000`) for the record a two-plane acquisition would have to produce. `6.69e-3` is
superseded the same way — its singular-value ratio is basis-bound too — by quantities that
are reproducible: `sigma_ReD = 9.9531e-2` (§6.3) and `sigma_scalar/sigma_true = 0.7071` (§6.4).

### 10.2 R9 — the rejected variance form

`Var ~ sigma^2 / sum_n w_n |s_n|^2` is replaced by `Cov = sigma^2 (X' W X)^-1` with
`X_n = [p_n, -q_n]`: given closed-form at §6.1, instantiated on the tree's own array at §6.3,
propagated to the 2-D region and to `sigma_|D|` / `sigma_arg D` at §6.4, with the
quadrature-independence test specified at §6.5 and carrier-vs-band-effective settled at §6.6.
Two results follow that the rejected form cannot produce: (i) it is exactly half the correct
per-component variance under its own isotropy assumption (`0.7071`), i.e. wrong by
construction, not merely approximate; (ii) on the current real record the 2-D region
degenerates to rank 1, so `Im D` carries no uncertainty because it carries no information —
a distinction a single scalar cannot express.

### 10.3 Labels and status

CODE for every citation; ALGEBRA for the per-component reduction and the (basis, `kappa`)
reading; MODEL/SYNTHETIC for the template and both bases; MEASURED for nothing. This
appendix derives no new result, adds no test, and moves no gate.

## 11. Addendum: observation models reconciled (TE rulings a, c, d)

### 11.1 Self-correction of §10.1

**Inadmissible, and withdrawn.** Rank is invariant under an invertible change of basis when the model AND the
noise covariance are transformed consistently (`Cov e = Sigma` -> `Cov(T e) = T Sigma T'`, `det T != 0`), so
`rank(T X) = rank X` and the whitened conditioning cannot move. A rank-1 and a rank-2 result on the SAME array
are therefore two models, not one model in two bases; §10.1's `(waveform, basis)` table is SUPERSEDED as the
explanation of the rank difference. Narrowly, §10.1's withdrawal of the surrogate conditioning pair as a
universal value STANDS; only the re-coordinatisation claim is retracted here.

**Second, harder: what §6.2-§6.3 called "the record" was the SOURCE TEMPLATE** (`emfit/evolve.py:64-73`) — a
Ricker pulse on the frozen grid, not a propagation record: a source waveform is not a record, it has no medium.
§9 conceded this in one line and §11 states it plainly.

### 11.2 The three formulations, explicitly

* (a) **Real-sample regression** `b_n = Re(D s_n)`, real `s_n`, design `[s_n, 0]`: assumes the quadrature
  column is zero, discarding phase by construction.
* (b) **One-sided complex DFT per bin** `R(omega0) = H(omega0) S(omega0)`: assumes LTI plus a declared source
  and nothing else. Conjugate symmetry makes the `-omega0` bin the conjugate mirror, so `(Re R, Im R)` is the
  COMPLETE complex datum — one-sided is legitimate, not an extra equation.
* (c) **Analytic-signal time domain** `s_a = s + j Hilbert(s)`, `r_a = h_a * s_a`, `H(omega0) = R_a/S_a` at
  phase reference `arg S_a(omega0)`: the same assumption set as (b), with quadrature column `Hilbert(s)_n` — a
  property of the DECLARED SOURCE, not of the unknown.

**Decisive: (b) and (c) are the same model** — same rank, same conditioning, necessarily; (a) is a different
model, not a coordinate change of it.

### 11.3 The demonstration (MODEL/SYNTHETIC, on the actual template)

Template `Spp = 100.9439`, `3200` samples, `674` above `1e-3`, `f = 5.8224e9 Hz` (the DTFT bin nearest 5.83
GHz). Declared truth `H = 0.6200 exp(-j omega tau)`, `tau = 7.3 ps`, `arg H = -0.2671 rad`.

* (i) **Analytic/one-sided route.** `H_hat = 0.5980 - 0.1636j`; `|H|` error exactly `0`; `arg` error
  `0.0000e+00 rad`; predicted `sigma_arg = 4.6068e-4 rad` against a 400-realisation Monte Carlo std of
  `4.7401e-4`, bias `-1.6e-5`; predicted `sigma_|H| = 2.8562e-4` against MC `2.9444e-4`. Bin-exactness is not
  luck: the declared `H` was applied on the same grid and the record dies to `1e-237` at both ends, so there is
  no leakage.
* (ii) **The §6.3 regression on the SAME synthetic record.** `X'WX = [[100.9439, 0], [0, 0]]`, `det = 0`, rank
  1, `kappa` infinite, `Re D_hat = 0.5926` against a true `Re H = 0.5980`, `Im D` unestimable. It also MISFITS
  8.65% of the record's energy: on this record it is not merely under-determined, it is detectably WRONG.
* (iii) **Invariance check, the answer to the authority.** WITH the Hilbert column the time-domain design is
  `[[100.9439, -1.2e-15], [-1.2e-15, 100.9431]]`, rank 2, `kappa = 1.0000` — identical to the DFT-bin
  `kappa = 1.0000` of §6.3: same model, two consistent coordinates, same rank, same conditioning. The TWO-PLANE
  INVERSION matrix at `x = 1.466253` has `kappa = 1.1104`, a different object.
* (iv) **Caveat, recorded not hidden.** With a frequency-FLAT declared `D` both routes return `D` with residual
  ~0; with a phase slope across the band the two-column time fit leaves `0.3207`. That is the SCALAR-D LICENCE
  failing, not a rank statement, and is not evidence about rank.

### 11.4 Verdict

**(A), as the finding.** The phase information IS present in a real record; the rank-1 result is a property of
the real-sample regression, which sets the quadrature column to zero by construction — NOT an acquisition
deficiency.

Caveats, one line each: no propagation record exists, so this is MODEL/SYNTHETIC, not a demonstration on a
measured record; finite-record Hilbert edge effects; the `1/|S(omega0)|^2` SNR penalty on the ratio; the phase
reference is the declared source's; the residual `0.3207` of §11.3(iv) is a licence limit.

### 11.5 What this does not establish

No acquisition decision, no hardware proposal, no gate pass, no claim that C12 is met; `D_s(omega0)` remains the
named measurand, distinct from a band-effective estimate. Every sensitivity and bias number in §8 assumed the
scalar-D licence and is unaffected in its own register. CODE / ALGEBRA / MODEL-SYNTHETIC / MEASURED absent.

## 12. Acceptance for the two-plane route, and the tuple a conditioning number belongs to

### 12.0 What this section is

Two rulings asked for two things this document left implicit: (a) an acceptance specification
for the two-plane route, stated as items that can each be run and each be failed, and (c) the
definition of the tuple a conditioning number belongs to, so that a quoted `kappa` is a
property of a stated problem and not a number looking for one. This section answers both.

It **supersedes §8.4 (ii) as an acceptance specification**, and does not withdraw it as a
finding. The four conditions at §8.4 lines 675-684 — an independently measured `alpha` with
uncertainty, an independently measured `beta` with uncertainty, `d` declared with an
uncertainty (`emfit/independent_alpha.py:128`, which declares a length and no uncertainty in
it), and a rank-2 `omega0`-named quadrature-bearing record — remain true. They are **necessary
and not sufficient**, and they name *inputs* where an acceptance test needs a *test*: none of
the four can fail on its own evidence, and three of them can be satisfied by a number written
in a file. §12.1 keeps all four inside the six items below and adds the two that carry the
falsifying weight: propagation, and independent truth.

### 12.1 The six items

Each item is stated as what must be true, the artefact in this tree that would run it (a
verified citation, or `NOT BUILT` with the one thing missing), and the highest grade an
artefact in this tree reaches TODAY under §12.2.

| # | item | what must be true | artefact that would RUN it | reaches |
|---|------|-------------------|----------------------------|---------|
| 1 | independently known complex `A+` and `A-`, phase included | the two plane voltages are checked against amplitudes *and* a phase difference that were not produced by the reduction under test | `NOT BUILT` — the C3 record is generated through `emfit.ports.travelling_waves` and `reflection` themselves (`tests/test_c3_synthetic_gamma.py:34-36`, `emfit/ports.py:681`, `:727`), and the C6 planes by `np.exp(-(alpha + 1j * beta) * SEPARATION)` (`tests/test_c6_independent_beta_alpha.py:96`) | - |
| 2 | a lossy forward model carrying `alpha` | `alpha` enters a forward model that also carries the reflection, so that a change in `alpha` is distinguishable from a change in the source amplitude | `tests/test_c6_independent_beta_alpha.py:79`, `emfit/ports.py:1063`; the degeneracy it must break is stated at `emfit/ports.py:1078` | S (model only, no independent second reading) |
| 3 | predeclared accuracy and uncertainty | the bar is a frozen constant, takes no arguments, predates the record, and cannot be widened by a call site | `tests/test_c3_synthetic_gamma.py:410`, `emfit/independent_alpha.py:289`, `:298` | S |
| 4 | a `beta*d` range including ill-conditioned points | the record spans `x = beta*d` into the region where the split degrades, with the conditioning reported at each point it visits | `emfit/ports.py:712` (`:716`) refuses `x` at multiples of `pi`, and `tests/test_c3_synthetic_gamma.py:604` exercises the refusal — one point, refusal direction only | - |
| 5 | uncertainty propagation through `alpha`, `beta`, `d`, noise and timing | all five contributions reach the reported tolerance, with `d` and the sample timing among them | `NOT BUILT` — the only propagated bar is `BAR_COVERAGE * sqrt(2) * SIGMA_COMPLEX_REL / PLANE_SEPARATION_M` (`emfit/independent_alpha.py:286`): no `d`-uncertainty term, no timing term, and `d` is an exact divisor | — |
| 6 | independent synthetic truth, mutations applied INSIDE the forward model | the mutation moves the record's generator, not the estimator's return value | `NOT BUILT` — `tests/test_c3_synthetic_gamma.py:326-327` says the opposite in terms: each mutation is a change to the *estimator*, never to the truth | — |

**1 — the separation identity.** The truth on Arm B is declared from closed forms in the test
file and is independent of the estimator's *algebra*, which is what R3 (ii) asks; it is not
independent of the estimator's *tree*. What item 1 needs is a generator that shares no
expression with the reduction: a solver record, or an amplitude and a phase written down by
hand and turned into two planes by arithmetic the reduction does not contain.

**2 — the lossy forward model.** It exists for the fit path and is documented, including the
reason `alpha` is not identifiable from amplitude alone over a span (`emfit/ports.py:1078`).
What is missing is a second reading of `alpha` that does not come from the same record: the
two-plane routes (`emfit/independent_alpha.py:181`, `:221`) invert the identity that
`tests/test_c6_independent_beta_alpha.py:96` applies.

**3 — the bar.** The best-served item and still only S. `alpha_route_bar` and `beta_route_bar`
take no arguments on purpose (`emfit/independent_alpha.py:289`, `:298`) and the C3 bars are
checked for signature as well as value (`tests/test_c3_synthetic_gamma.py:410`). A frozen bar
is a frozen bar; it is not a verified accuracy until §12.2's M is reached.

**4 — the range.** The splitter refuses `sin(beta*d)` at its zeros (`emfit/ports.py:712`,
`:716`), which is correct behaviour for a component and the wrong shape for a conditioning
test: a range requires the ill-conditioned points to be carried and reported, not excluded.

**5 — propagation.** Five terms are named and one is computed. `d` enters as an exact divisor
(`emfit/independent_alpha.py:286`) over a constant with no uncertainty (`:128`), the declared
noise is explicitly "declared rather than measured -- nothing in this module reads it back from
data" (`:132`), and neither `jitter` nor `timing` nor a `d` uncertainty appears in the module or
in `tests/test_c6_independent_beta_alpha.py`.

**6 — mutations inside the model.** M0-M5 are estimator mutations by construction and by
comment (`tests/test_c3_synthetic_gamma.py:326-327`). They are a good test of an estimator and
cannot test the forward model, which is what item 6 is for: a mutation inside the generator
moves the truth, and a rig that cannot move the truth cannot show that the estimate is tied to
it.

### 12.2 Three grades

**S — software acceptance.** An executable test that provably FAILS under a named mutation. The
failure is a property of the code path, established by running it twice with the mutation on
and off.

**M — synthetic capability.** A known-truth synthetic record, generated independently, recovered
within its own propagated tolerance — the tolerance of item 5, not a bar chosen to fit the
residual.

**P — physical validation.** A measured record whose truth is known independently of the
measurement: a standard, a calibration, a second instrument.

No item in §12.1 reaches **P**, and none reaches **M**: the highest is S, and only on items 2 and
3; items 1, 4, 5 and 6 reach nothing. A PASS at S or M is **not evidence at P**. S is a statement about code; M
is a statement about a record this repository generated; P is the only one that is a statement
about the world. Against §8.4 (ii) the mapping is: (a) an independently measured `alpha` to items 2 and 5;
(b) an independently measured `beta` to items 4 and 5; (c) a declared `d` uncertainty to item
5; (d) a rank-2 `omega0`-named quadrature-bearing record to item 1. Two of the six items, 3
and 6, have NO counterpart among the four at all — a predeclared bar and a mutation inside
the generator were not part of §8.4 — and that absence, not the wording of the four, is
what makes them insufficient: (a)-(d) can all hold with items 3 and 6 empty and every grade
still at S.

### 12.3 The conditioning tuple

A conditioning number is a property of five things and means nothing without them:

1. **observation basis** — what the columns of the record are (DFT bins, a Hilbert column, two
   plane voltages, a time series);
2. **operator / design matrix** — the map from parameters to those observations, in that basis;
3. **parameterisation** — which quantities the columns are derivatives with respect to;
4. **noise covariance / whitening** — the metric in which rows and columns are measured;
5. **scaling** — the units the operator and the parameters are expressed in.

`kappa`, the singular values and the rank are **derived** from the tuple. They are not chosen,
and they cannot be compared across tuples.

**The invariance requirement.** An invertible reparameterisation applied consistently to the
model and to the covariance leaves the rank and the whitened singular values unchanged. So a
change in a reported conditioning number with no change in the tuple is an error in one
direction or the other: either a tuple item moved and was not stated, or the number was never a
conditioning number of that problem.

**Worked positive example (§11.3(iii)).** With the Hilbert column the time-domain design is

    [[100.9439, -1.2e-15], [-1.2e-15, 100.9431]]

rank 2, `kappa = 1.0000` — the same number as the DFT-bin `kappa = 1.0000` of §6.3. The two are
the same operator expressed in two observation bases, i.e. a reparameterisation the tuple
records, so the invariance requirement *permits* the equality; it does not require a different
number. The two-plane inversion matrix at `x = 1.466253` has `kappa = 1.1104`. That is a
different operator, a different parameterisation and a different scaling: a different number is
required, and the fact that both are "the conditioning of the same reduction" is not a licence
to quote one in place of the other.

**What a quoted number must carry.** The five tuple items, the rank, the singular values
themselves and not only their ratio, the matrix norm the ratio was taken in, and the point in
parameter space at which it was evaluated. "`kappa = 1.1104`, 2x2 two-plane inversion,
`x = 1.466253`, sigma_max/sigma_min in the 2-norm" is a number that can be wrong. A bare
`kappa` cannot be wrong, which is the same as being unable to be right. Nothing in §12.3
revives a withdrawn value: `142` and `6.69e-3` stay withdrawn as universal numbers and are not
conditionings of any tuple stated here.

### 12.4 Where the two known code defects land

Two defects already recorded in the tree are, in this specification, failures of named items.
The C8 rig synthesises each load pair with the exact inverse of the reduction it then tests —
`LOAD_PAIR = pair(ANA * zof(G_LOAD), ANA)` (`tests/test_c7_c8_source_reflection.py:125`) makes
`Z = V/I` return `zof(G_LOAD)` by construction, and `measure_gamma`
(`emfit/source_reflection.py:510`) then forms `(z - Z0)/(z + Z0)` from it at `:543`. That is
**items 1 and 6** failing in one line: the truth is not independent of the reduction, and the
mutation that would expose it would have to be inside the generator, which the rig does not
have. Separately, the C8 benign set is graded at `FLOOR = 1e-6`
(`tests/test_c7_c8_source_reflection.py:62`, taken as the default bar at `:129`) while
`emfit/source_reflection.py:288-294` states in terms that the same `1e-6` is "NOT an instrument
bar" and that the module "never uses it as the gate's bar" — a bar accepted at the value the
same tree forbids quoting is **item 3** failing. The C7 bar constructor accepts that same
floor on its own terms: `emfit/terminated_source.py:464-467` requires only that
`magnitude_bar` be present, finite and greater than zero, so `1e-6` validates there as well.
No repair is proposed here.

### 12.5 What §12 does not establish

§12 does not pass a gate, move a gate, or contribute to passing one. It does not make an
acquisition decision, name hardware, or report a measurement. It does not withdraw any finding
of §8, and it does not convert the four conditions of §8.4 (ii) into a viability claim.

The labels used in this document are **CODE** (what the tree does, established by reading and
running it), **ALGEBRA** (what a stated operator does, established by derivation),
**MODEL-SYNTHETIC** (what a self-consistent generated record does), and **MEASURED** (what a
record with independently known truth did). §12 is CODE, ALGEBRA and MODEL-SYNTHETIC.
**MEASURED is absent**, and absent for a stated reason rather than an unavailable one: the
production record of `tools/host/pulse-reflection/` carries no station- or plane-resolved
voltages (`emfit/independent_alpha.py:115-117`), which is why everything in the C6 test is
synthetic on purpose (`tests/test_c6_independent_beta_alpha.py:29-32`).

## 13. The noise model behind the quoted sensitivities (ALGEBRA, MODEL-SYNTHETIC)

### 13.0 What this section is

§11.3 quotes `sigma_arg = 4.6068e-4 rad` and `sigma_|H| = 2.8562e-4` as predicted and checks them
against a 400-realisation Monte Carlo, without stating the covariance either assumes. This section states
it, and states the one route on which it would be a different matrix. Numbers from
`tools/analysis/v7b_s13_noise_check.py`, transcript `docs/analysis/v7b_s13_noise_check.out` — untracked, since the repository's `*.out` ignore rule excludes it, and reproducible byte for byte by a deterministic rerun of the script, template
unchanged from §11.3 (`Spp = 100.9439`, `3200` samples, `f = 5.8224e9 Hz`, `H = 0.62 exp(-j omega tau)`).

### 13.1 The covariance the quoted numbers belong to

The declared noise is white and REAL on the record (`sigma = 1e-3`) and the design is real:

    X = [s, -Hilbert(s)]     X'X = [[100.9439227883124, 3.2e-15], [3.2e-15, 100.9431421062830]]

`det = 10189.597`, `kappa = 1.0000077339` (2-norm), off-diagonal `3.1e-17` relative; the covariance is
`sigma^2 (X'X)^-1`, not `sigma^2 I`:

| quantity, at `sigma = 1e-3` | value |
|---|---|
| `sigma` of `Re D` | `9.9531353752e-05` |
| `sigma` of `Im D` | `9.9531738633e-05` |
| `sigma` of `abs D` | `9.9531380556e-05` |
| `sigma` of `arg D` | `1.6053501908e-04` |
| `sigma_arg / (sigma_absD / 0.6200)` | `1.0000033` |

`rho(Re D, Im D) = 0` (the off-diagonal `3e-17` relative), so `|D|` and `arg D` are independent to five
digits. The last row is the identity `sigma_arg = sigma_|D|/|D|`, true to `1e-5`; its `3.3e-6` residual
is the size of the `3.9e-6` by which `sigma_Im` exceeds `sigma_Re`, both tracing to §13.4's deficit.

### 13.2 The route on which it would NOT be `sigma^2 I`

Applied to a noise-carrying record — the analytic-signal route — the map is `I + jH` and the covariance
becomes `sigma^2 (I+jH)(I+jH)^H = sigma^2 (2I - P + 2jH)` (with `P` the rank-2 projector onto the DC and
Nyquist bins, which `H` annihilates exactly): diagonal `2(1-1/N) sigma^2` (`1.999375` at
`N = 3200`), a factor 2 in variance and `sqrt(2) = 1.4135` in std, plus an imaginary block `2jH`. Its
spectrum is exact and degenerate: `4 sigma^2` at `1599` bins, `sigma^2` at the one-dof DC and Nyquist,
`0` at `1599`, rank `1601 = N/2 + 1` — because `3200` real samples are `1599` two-dof bins plus a DC and
a Nyquist, and those two have no quadrature partner, are scaled by 1 and not by 2, and are exactly the
source of the rank deficiency. The operator at `N_Z = 256` confirms it: `lambda = 4 sigma^2 (x127),
sigma^2 (x2), 0 (x127)`, rank `129`, max `|off-diagonal| = 1.2732 sigma^2`.

**This document does not take that route.** The Hilbert column acts on the DECLARED SOURCE, which is
known and noiseless; the noise never passes through `H`. The covariance of the estimate is therefore
the real-sample `sigma^2 (X'X)^-1` of §13.1, and `sqrt(2)` belongs only to an analytic record whose
noise was transformed with it. Applying it here would inflate every `sigma` in §11.3 and §8 by 41%.

### 13.3 The Monte Carlo as a test of §13.1

The MC injects the declared noise into the REAL record and runs the identical estimator `M = X'X`; it
tests §13.1 and nothing else. `se = 1/sqrt(2(N-1))` (`3.54%` at `N = 400`, `1.12%` at `N = 4000`).

| N (seed) | statistic | MC | predicted | ratio | `(ratio-1)/se` |
|---|---|---|---|---|---|
| `400` (`20261013`) | `std` of `abs D` | `9.7181e-05` | `9.9531e-05` | `0.9764` | `-0.67` |
| `400` | `std` of `arg D` | `1.6028e-04` | `1.6054e-04` | `0.9984` | `-0.04` |
| `4000` (`20261014`) | `std` of `abs D` | `9.8343e-05` | `9.9531e-05` | `0.9881` | `-1.07` |
| `4000` | `std` of `arg D` | `1.6082e-04` | `1.6054e-04` | `1.0018` | `+0.16` |

All four sit inside `1.1 se`; the biases are smaller — `-0.0094` and `+0.0138 sigma` on `abs D`, `-0.064`
and `+0.025 sigma` on `arg D` — and the MC form of the §13.1 identity returns `1.0226` and `1.0139`,
inside the two resolutions. §11.3's pair is one number and not two: `4.6068e-4 * 0.6200 = 2.856216e-4`
against `2.8562e-4` (`1.6e-9`), ratio `1.612912` against `1/0.62 = 1.612903`, both at `sigma = 2.8696e-3`.

### 13.4 What the quadrature deficit costs, numerically

The circular column is orthogonal to `s` in-sample to `2.7e-15` and gives `sum q^2 = 100.9439227883`,
equal to `Spp` to `1e-9`; the 8x-padded column gives `100.9431421063` (`|. - 100.9431| = 4.2e-05`,
§11.3's quadrature energy reproduced), so `(Spp - Sqq_ext)/Spp = 7.7338e-06`; padding converges by `x8`.
The pointwise `max|q_circ - q_ext| = 2.464e-03` (normalised `2.979e-03`) sits at the record's END: last
2% `2.464e-03`, first 2% `3.388e-05`, mean `2.386e-04`. The whole effect on §13.1 is `3.9e-06` in
`sigma`, a factor 2800 below what the larger MC resolves. §11.3 prints that entry as `-1.2e-15` against
`+3.2e-15` here; both are zero to `3e-17`, and the sign of a round-off term is not a quantity.

### 13.5 What §13 does not establish

`sigma = 1e-3` stays a declared number — as §12.5 records for `alpha` and `beta`, nothing in this tree
reads a noise level back from a record — and nothing here shows the noise is white, Gaussian or real,
only what follows if it is. No number in §11.3 changes: §13 supplies the covariance those predicted
`sigma`s were computed from. CODE, ALGEBRA, MODEL-SYNTHETIC; **MEASURED is absent**; no gate is touched.

Nothing in this document passes, or contributes to passing, any gate.
