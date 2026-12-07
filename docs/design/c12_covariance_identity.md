# C12 covariance identity — which of the two covariances in the inversion result is the prediction uncertainty, and does the evidence support calling it one

**Status: MODEL/SYNTHETIC, DESIGN RECORD, REPORT ONLY.** Nothing here is a validation, a gate
result, or a fix. No verdict moves. The subject is a naming-and-identity question about two
matrices that `emfit/c12_inversion.py` already puts on one result object, and about what the
committed numbers on those matrices may be quoted as meaning.

Tags: `MODEL/SYNTHETIC`, `REPORT_ONLY`, `cov_predicted`, `cov_error`, `amplitude-channel`,
`trial-0-projection`, `near-null`, `no-physical-validation`.

**The question.** A `ThirdPlanePrediction` carries `cov_predicted` and, when a systematic is
declared, `cov_error`. Both are `(n, 2, 2)` real covariances of the *same* quantity — the
third-plane phasor prediction error in the `(Re, Im)` layout. Which one is "the prediction
uncertainty", and can the second be used as if it were the first?

**The answer.** `cov_predicted` is not the prediction uncertainty, and the module says so in
its own words; `cov_error` is, and the same module refuses to hand out the first under the
second's name. On the fixture the two matrices have the *same* elements to within 0.5 %
relative, and yet their eigenframes differ by **68.01 deg** and the empirical second moment
disagrees with `cov_predicted` by **3.5x** in trace. The identity that matters is therefore
*not* "the two matrices are the same matrix"; it is "one of them is a conditional channel and
the other is the unconditional one, and a 4.9e-3 relative element difference is enough to move
the near-null direction in a way that carries no information".

**What is open, up front.** (i) The axis question is answered — the prediction uncertainty is
`cov_error`, and its near-null direction agrees with the realisation to `~0.1` deg. The near-null
MAGNITUDE claim this record originally opened with is **WITHDRAWN**: the gap is not twelve decades
but 2.87, and it was a direction artefact of comparing `eigvalsh(cov_error)[0]` with an empirical
variance measured along a different vector. Section 3.2 states the reason, the corrected numbers
and the rule; the withdrawn sentence stays visible there so that this record is not mistaken for
one that never made the claim. What remains open along that axis is the 745x under-prediction
of the first-order covariance; the curvature-coefficient question that stood beside it (§3.2,
item 2) is **closed** by the theory review, which accepted the committed coefficient (§5.2).
(ii) The `4.8576215724893445e-03` element deviation between the two
builds of `cov_predicted` is currently *unexplained in kind* — it is measured, reported, and
consistent with the trial-dependent amplitude path, but the fixture does not isolate which
factor moves it. (iii) The near-null **eigenvalue** of both declared matrices is at the round-off
floor (`~1.4e-18`), so `eigvalsh[0]` — and every diagnostic built by dividing by it, such as the
whitening of section 5 — is a statement about the floor, not about physics. A variance *along a
named direction* is a different functional and is **not** at the floor: along `C_emp`'s near-null
vector `v`, `v^T cov_error v` is `1.945964e-09` and `v^T cov_predicted v` is `1.421496e-04`, nine
and five orders above the eigenvalue. Section 3.2 evaluates those and says which statements they
license. (iv) The whitened-shape diagnostic
in section 5 is **not** a calibrated coverage result and is not offered as one.

## 1. Two matrices, one quantity, two different conditionings

`cov_predicted` is defined at `emfit/c12_inversion.py:361-368`: it is "the AMPLITUDE CHANNEL
CONDITIONAL ON THE DECLARED BETA (and on the declared systematic being ABSORBED BY THE
ESTIMATE). It is NOT the prediction uncertainty and must never be presented as such: it omits
the phase path by which the declared scalar moves the third plane, so on its own it understates
the prediction by the whole of that path." The same docstring names the other one: "The
prediction uncertainty is ``cov_error``, which exists only when a systematic is declared"
(`:365-366`).

The refusal is executable, not rhetorical (`:385-398`): `prediction_uncertainty_covariance()`
raises `C12_PREDICTION_UNCERTAINTY_NOT_DECLARED` when `cov_error is None`, with the reason "that
covariance is not this one, and returning it here would present a conditional quantity as an
unconditional one" (`:388-390`). So the codebase already holds the position this record
documents. What it does not yet hold in one place is the *numerical* basis for keeping the two
apart, which is what sections 3-5 supply.

The channel split is visible in the field defaults (`:379-383`): `conditional_on_declared_beta`
defaults `True` and `error_channel` defaults `"AMPLITUDE_CHANNEL_CONDITIONAL_ON_DECLARED_BETA"`.

## 2. The two constructions, and why they cannot be the same matrix

`cov_predicted` is a sandwich of the *total* amplitude covariance through a phasor carrier
(`emfit/c12_inversion.py:849-852`):

```
jacobian = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
cov_predicted[k] = jacobian @ split.cov_a[k] @ jacobian.T
```

with `cov_a[k] = cov_a_data[k] + cov_a_beta[k]` (`:675-676`) — the data covariance of the split
plus the supplied-`beta` covariance pushed through `amplitude_sensitivity`. `cov_error` is a
*different* sum (`:917-923`): an outer product of a rank-one scalar-error vector `a_error`
(`:914-916`), plus the DATA covariance only —

```
# cov_a_beta is deliberately NOT used here: its content is exactly S block S^T,
# i.e. the (J_A S c) term of a_error, so including it would double count the one declared scalar.
cov_error[k] = np.outer(a_error, a_error) + jacobian @ split.cov_a_data[k] @ jacobian.T
```

The layout helper `_real_action` (`:143-154`) is shared by both, "so a sign cannot be written one
way here and another way there" (`:148-150`). Two consequences follow that are structural, not
numerical. First, `cov_error` is rank one plus a data term; `cov_predicted` is a full sandwich of
a 4x4. Second, `cov_predicted` depends on the trial's *measured* `forward`/`backward` amplitudes
(they enter the carrier), while `cov_error`'s first term depends on `beta` and the declared scalar
only through `a_error`. The `emfit/c12_inversion.py:651` pointer that
`experiments/c12_jacobian.py:26-28` carries for the same decomposition is **stale**: `:651` is an
allocation (`cov_a = np.empty((n, 4, 4))`); the construction is at `:849-852`, the decomposition
into `cov_a_beta`/`cov_a_data` contributions at `:675-676` and `:917-923`. A reader following that
pointer lands on unrelated code, and the point of the citation there is precisely the
decomposition, so the pointer should be re-aimed (not done here; this record changes no code).

## 3. The measurement: same elements, rotated frames, different scale

Fixture: 32 bins, 4000 pre-registered draws, seed 20240117 (`experiments/c12_nonlinear.py:116-117`).
The three matrices are the committed fixture's own: `cov_predicted` and `cov_error` from
`predict_third_plane(...)` in `experiments/c12_null_axis_stability.py:254-256`, and `C_emp` as the
UNCENTRED second moment `einsum("tni,tnj->nij", errors, errors) / trials`
(`experiments/c12_spectrum_report.py:129-133`), rebuilt by that script's `_draws()` (`:242-243`)
and accepted only after its reproduction check passes (`experiments/c12_null_axis_stability.py:245-246`).

The committed artefact `experiments/c12_null_axis_stability.json` already carries the angles:

| pair | median chord angle | committed key path |
| --- | --- | --- |
| `cov_error` vs `C_emp` | 0.10349225906325801 deg | `axis_cross_angles.cov_error_vs_empirical.chord_deg.median` |
| `cov_predicted` vs `cov_error` | 68.01390981492953 deg | `axis_cross_angles.cov_predicted_vs_cov_error.chord_deg.median` |
| `cov_predicted` vs `C_emp` | 68.1176569735209 deg | `axis_cross_angles.cov_predicted_vs_empirical.chord_deg.median` |
| declared build vs trial-0 build of `cov_predicted` | 0.00016682956053280638 deg | `draw_cov_predicted_check.near_null_angle_between_the_two_builds_deg.median` |

Those five numbers are already quoted in `docs/design/c12_spectrum_report.md:253-264` and
`docs/design/c12_null_statistic_decision.md:66-68`; this record adds no new angle. What it adds is
the scale comparison the angles leave open — an angle says the frames differ, not how the two
matrices compare in size — recomputed in one run from the same fixture. Every `cov_predicted`
figure below is the **declared-split build**, with the draws' own trial-0 build given under the
table so the distinction cannot be lost again:

| quantity (median over 32 bins) | `cov_error` vs `C_emp` | `cov_predicted` vs `C_emp` | `cov_predicted` vs `cov_error` |
| --- | --- | --- | --- |
| `tr(A)/tr(B)` | 1.006849532560476 | 0.28512377690272944 | 0.2832289499127157 |
| `lam_max(A)/lam_max(B)` | 1.009406775887655 | 0.2858413259394675 | 0.283228949912714 |
| `||A-B||_F / ||B||_F` | 0.010109501643072723 | 1.0005272055650603 | 1.000410843390784 |

**Build, stated once and not to be left implicit again.** Every `cov_predicted` figure in sections 3
and 5 is the **declared-split build** — `cov_predicted` as returned by
`c12_spectrum_report._declared_state()` (`experiments/c12_null_axis_stability.py:254-256`). The
draws carry their *own* trial-0 build (`c12_spectrum_report._draws()`, projected through
`c12_nonlinear._trial`, `experiments/c12_nonlinear.py:293-297`), which differs because its carrier
comes from the trial's true `beta` rather than the declared one: `4.8576215724893445e-03` relative
elementwise, the deviation recorded as `draw_cov_predicted_check.max_rel_dev_elementwise`. Through
that build the same per-bin median-of-ratios are trace `0.2861655552968989`, `lam_max`
`0.28688572604073026`, relF `1.0006783140116187`, against `0.28512377690272944` /
`0.2858413259394675` / `1.0005272055650603` above; as a ratio-of-medians the trace ratio is
`0.28513757169866205` (declared) versus `0.2861794286119424` (draws). The difference is the
*build*, not a resampling and not a different estimator — which is why the same statistic may be
reported twice and differ in the fourth digit with neither run wrong.

Read as three separate statements:

1. `cov_error` is `C_emp` to 1 %: trace ratio `1.0068`, principal eigenvalue ratio `1.0094`, and a
   relative Frobenius distance of `0.0101` where a pure rescaling by `1.0068` would already give
   `0.0068`. The extra is the 0.103 deg frame rotation. This is the error-propagation agreement
   that `docs/design/c12_uncertainty_derivation_roadmap.md:73-77` summarises as "declared
   `cov_error` against the 4000-draw second moment ... per-bin empirical covariance model/emp
   1.0094, principal angle 0.103 deg, `cov95` 0.9539, `chi2_strong` 0.991, 32 of 32 bins in scope"
   — and it goes on to say exactly what it cannot test: "tests the ERROR PROPAGATION given the
   declaration and cannot test the magnitude entering it" (`:76-77`).
2. `cov_predicted` is a *quarter* the size (declared-split build, as in every figure here):
   trace ratio `0.2851`, i.e. `C_emp` carries `3.5072487144456987` times the predicted trace in the
   median bin. That reciprocal is the same *definition family* as the "empirical/predicted trace
   ratio near 3.3" that `experiments/c12_jacobian.py:12-14` reports from
   `experiments/c12_nl_diag.py` — but the two are **not like-for-like**, and the earlier text of
   this item said they were. The committed `3.3377334463015664` (`experiments/c12_nl_diag.json`,
   `d3.deciding.trace_ratio_declared_scale`) is defined at `experiments/c12_nl_diag.py:300-302` as
   `trace_emp / trace_pred` **summed over all bins** on the N=4000 nonlinear-coverage run, whereas
   `3.5072` here is a **per-bin median** on the spectrum fixture: the two differ in aggregation
   *and* in fixture. Aggregated the same way, the ratio-of-sums on this fixture is
   `3.43785558412283` against `3.3377`, a 3.0 % residual that is the run difference and not a
   definitional one. The range over bins is `[0.18198405771172452, 0.39495564868267297]` for the
   per-bin ratio — the factor is *not* one number. If `experiments/c12_jacobian.py:12-14` needs a
   figure, it should quote the committed `3.3377`; nothing there requires this fixture to be
   rebuilt.
3. `cov_predicted` is nonetheless as *far* from `C_emp` as `C_emp` is from zero: `relF = 1.0005`.
   That is the signature of a rotation, not a scale error: rescaling by the measured `0.2851` would
   give `0.7142`, a rotation of equal-norm matrices at 68 deg would give `sqrt(2) = 1.4142`, and the
   fixture sits between them at `1.0005`. Since the two 2x2 eigenframes are orthonormal, one
   rotation angle describes both axes — measured, the largest-eigenvector angles equal the
   near-null ones to every printed digit (`68.1176569735209` vs `64.38921375418879` over bins for
   `cov_predicted` vs `C_emp`), so the frame is rotated *as a frame*.

The eigen-spectra, same run, median over bins: `cov_predicted` `[1.3755815063409838e-18,
1.6508595148830268e-04]`, condition number `1.2000442209359688e+14`; `cov_error`
`[1.3823577699190182e-18, 5.828434208207849e-04]`, condition `4.214930786427758e+14`; `C_emp`
`[1.4534273703926297e-06, 5.77516052185846e-04]`, condition `397.34666627352414`. Centring `C_emp`
at the mean error moves its near-null eigenvalue to `9.712485393609276e-07` — the same decade, so
the uncentred convention is not what creates the contrast. Two numbers in this record carry the
name "centred" and they are not interchangeable: `9.712485393609276e-07` is the smaller eigenvalue of
the centred matrix `C_emp - outer(m, m)`, while `9.71305495735481e-07` is that same centred matrix
evaluated along `v`, the near-null direction of the *uncentred* `C_emp` — the denominator of every
`mod_over_cent` ratio in section 3.2. The `5.864e-05` relative gap between them is the same identity as in the
withdrawal above, applied where it is small: `sin^2(theta) * lambda_max` with the `0.01799736771732348` deg tilt
between the centred and uncentred near-null vectors and `lambda_max = 5.77516052185846e-04` predicts
`5.698e-11` against an observed `5.696e-11`, `4.5e-04` relative. Centring is therefore not a
relabelling: it moves the vector, and the eigenvalue of the centred matrix is not the moment of the
centred matrix along `v`. These spectra are what `eigvalsh` returns and nothing more: the `lam_min`
column (`1.3755815063409838e-18`, `1.3823577699190182e-18`, `1.4534273703926297e-06`) is **not** a
variance along `C_emp`'s near-null direction and must not be compared across matrices as if it
were — the comparison that did so is withdrawn in section 3.2. Evaluated along that one named
direction the same matrices give `1.945964e-09` (`cov_error`, 745x below the empirical) and
`1.421496e-04` (`cov_predicted`, 60-143x above it), not fourteen orders of magnitude apart. The
two declared matrices agree with `C_emp` to 1 % in the dominant direction, so the disagreement
between `cov_predicted` and `C_emp` is a *frame* disagreement (section 3, item 3).

### 3.1 A withdrawn set of figures, and why they were wrong

An earlier internal audit of this record reported a different five-number set for the same matrix
pairs: trace ratio `0.991458` for `cov_error` vs `C_emp`, `83.506` for `cov_predicted` vs `C_emp`,
relative Frobenius distances `5.72e-2` and `5.69`, and a `lam_max` ratio `3.4987`. None of the five
can be reproduced. A 156-candidate definition battery on this fixture — five matrix statistics
(`tr`, `lam_min`, `lam_max`, Frobenius, `sqrt(det)`), four aggregations (median of per-bin ratios,
ratio of medians, ratio of sums, ratio of means), each statistic also reciprocated, four `relF`
normalisations, across all three matrix pairs — produced no candidate within six-digit agreement of
any of them. The closest candidates are 18 % away (`83.506`; nothing in the battery is nearer than
the `68.234` deg chord angle), 38 % (`5.69`), 74 % (`5.72e-2`), 0.012 % (`3.4987`; nearest is the
reciprocal of the declared build's `lam_max` ratio-of-medians, `3.498274971185337`) and 0.060 %
(`0.991458`; nearest `0.9908628295049754`). A nearest neighbour at 0.01-0.06 % is not a
reproduction of a figure quoted to six digits, and where a candidate *is* that close it is a
different quantity (a reciprocal, a different statistic), so it is not offered as the source.

Two figures from that audit did reproduce and are kept, both `cov_error` vs `C_emp` on the
declared build: the principal angle `0.1035` deg (committed median `0.10349225906325801` deg,
`7.5e-5` relative) and the `lam_max` ratio `1.00923` (`1.0092246243455492` as a ratio-of-medians,
`5.4e-6` relative).

The withdrawn five never entered a tracked file: a literal grep finds zero hits for every one of
them across `docs/`, `emfit/`, `experiments/` and `tests/`, and `4.857622` cannot match its
committed form `4.8576215724893445e-03`. They are recorded here only so that nobody re-derives them
from an old note. This subsection is a correction of our own reporting, not of the data: the
figures in sections 3 and 5 stand, and the reproduction check behind them still passes.

### 3.2 A second withdrawal: the "twelve decades" gap was a direction artefact

**WITHDRAWN.** The text this record opened with, and which stood in the section above until now,
read:

> The near-null VARIANCE, where the model predicts round-off (`1.3823577699190182e-18`) and the
> realisation carries `1.4534273703926297e-06`, twelve decades apart. That twelve-decade gap, not
> the 68 deg, is the defect worth chasing.

It is withdrawn because those two numbers are not the same functional of the same object.
`1.3823577699190182e-18` is `eigvalsh(cov_error)[0]`, the Rayleigh quotient along `cov_error`'s
**own** smallest eigenvector; `1.4534273703926297e-06` is the empirical second moment along a
**different** vector, the empirical near-null direction `v` of `C_emp`. Those two directions are
`0.10349225906325801` deg apart, and in a matrix with condition `4.214930786427758e+14` that tilt
is not small: `q - lambda_min = sin^2(theta) * lambda_max` is the exact mechanism, it reproduces
both observed values to machine precision (worst residual `6.2e-16` relative over the 32 bins),
and it moves the quadratic form by about nine decades by itself. Most of the twelve decades were
the amplification factor of a near-singular matrix, not a discrepancy of the model.

The apples-to-apples comparison, both sides evaluated along the one named direction `v`, is:
`v^T cov_error v` median `1.945964e-09` against the empirical `1.453427e-06` — a factor **745,
i.e. 2.87 decades**, not twelve. Per bin that ratio runs min `1.290e-03`, q25 `1.311e-03`, median
`1.335e-03`, q75 `1.346e-03`, max `1.384e-03`: the under-prediction holds in **every** bin, so it
is neither a median artefact nor a tail. Along the same direction `v^T cov_predicted v` is
`1.421496e-04`, 60-143x **above** the empirical value (median ratio `9.78e+01`): the two model
matrices **bracket** the realisation rather than both falling short of it, which is a different
statement from the withdrawn one. The eigenvalue carries no direction information here at all —
`cov_predicted` and `cov_error` share their smallest eigenvalue to within 0.5 %
(`1.3755815063409838e-18` vs `1.3823577699190182e-18`) while their forms along `v` differ by
`7.31e+04`, so a record that quotes `eigvalsh[0]` is quoting a property of the conditioning rather
than of the quantity.

Two findings belong to this correction. The first corrects this record's own denominator; the second retires the coefficient question the earlier text raised.

1. **The under-prediction is a hard cancellation plus the committed second-order term, and it closes against the CENTRED moment.** Along `v` the two first-order channels very nearly annihilate: the truth-side phase term is `+1.1966e-02`, the estimate-side absorbed-amplitude term is `-1.1922e-02`, and the residual is `4.4113e-05`, whose square is the `1.945964e-09` above; the data-noise term along `v` is `~1.4e-18` and contributes nothing. So the first-order model over-cancels by `27.3x` in amplitude and `499x` in variance (`2.70` decades) against the CENTRED moment, or `745x` (`2.87` decades) against the uncentred one. Both are true statements about different quantities, and the one that belongs in a record about a covariance is the first.

   The quantity the realisation carries on top of that cancellation is the deterministic second-order (`O(u^2)`) curvature, and the coefficient that closes it is the one already committed (`emfit/c12_inversion.py:944-951`), `2 * s^4 * b b^T` with `s = 1.005037e-02`, which along `v` is `2 * s^4 * q_b^2 + 6 * s^4 * q_a q_c + 15 * s^6 q_c^2`, dominated by the first term, with `q_a = 4.389190482022687e-03`, `q_b = 6.92668637689045`, `q_c = -2.1122317237312673`. Measured against the CENTRED empirical near-null moment `9.713055e-07` that gives `mod/centred = 1.0072989426816643`, `1.0061`-`1.0094` over all 32 bins; measured against the uncentred `1.453427e-06` it gives `0.6732581559975818`. The two quotients are not in conflict, and the reason needs no data: `3 s^4 q_b^2`, the `u^2`-only term, equals `s^4 q_b^2 + 2 s^4 q_b^2`, and with `E[b u^2] = b s^2 = m` the first piece is exactly the bias energy `m^2` and the second exactly the centred variance. The `1.010` of the empirical value that this subsection used to quote was therefore the UNCENTRED second moment agreeing with `3 s^4 q_b^2` by construction, and is withdrawn as evidence of a closure; the closure is `1.0073` against the centred moment.

   The bias is not small and has to be tracked separately. Along `v`, `m = 6.943499e-04` and `m^2 = 4.821e-07`, which is `33.16` per cent of the uncentred near-null moment (`0.3316390484573092`; per-bin ratio first, median over bins, definition recorded inside `artifacts/c12_phase_probe/centred.json`). No covariance contains it, because it is a mean offset and not a fluctuation. It is also `0.70` of the centred near-null spread, `sqrt(9.713055e-07) = 9.8555e-04`, so the near-null prediction error on this fixture is **not** zero-mean -- a shape fact with a direct consequence for any coverage statistic built on a centred matrix, carried in section 5.1.

   One coefficient explains both the mean and the centred variance, which is a stronger closure than either alone: `m_pred = b_proj s^2 = 6.996646e-04` against the measured mean `6.943499015334223e-04`, ratio `1.0077`, sign agreeing in every bin (`32/32`); and that same block along `v`, `9.785677017797382e-07`, against the measured centred `9.71305495735481e-07`, ratio `1.0073`. The residual `0.77` per cent on the mean is not a third-order *mean* term, because there is none: under the declared symmetric law `u = s z` with `z ~ N(0, 1)`, `E[u^3] = 0` exactly, so `q_c` contributes exactly zero to `E[e(u)]`, and it is `q_b s^2` that carries the mean. What `3 * q_c * s^4 = -6.465e-08` with `q_c = -2.1122317237312673` is, is the quartic moment `q_c E[u^4] = q_c * 3 s^4` -- the Gaussian fourth-moment weight `E[z^4] = 3` on the cubic coefficient, a fourth-order quantity that never enters the mean; at `-9.3e-05` of `m` it sits two orders below the residual and accounts for none of it either way.

2. **The coefficient question this subsection used to record is answered, and the answer is
   'not a defect'.** The earlier text asked whether the module's curvature combination should
   carry `3 s^4` where it carries `2 s^4`, because the combination gives `0.673`-`0.675` of the
   empirical value in every bin, `1.48x` low. That reading used the uncentred moment. Against
   the CENTRED moment the same combination gives `1.0072989426816643`, `1.0061`-`1.0094` over
   the 32 bins -- the closure of item 1 -- while `0.6732581559975818` is the identical ratio
   computed against the uncentred moment. Those two quotients differ by `1.4964`, which is the
   centring factor of the DATA and not a property of the models: `1 + m^2 / Var` =
   `1 + 4.821e-07 / 9.713055e-07` predicts `1.4963` against an observed `1.4964`. The two MODEL
   variants differ by `1.5006` in every bin — the `u^2`-only `3 s^4 q_b^2` against the
   committed block along `v` — and that is `3/2` to `4e-04`, because `3 s^4 / 2 s^4` is exactly
   `3/2` and the `4e-04` is the `6 s^4 q_a q_c` cross term the committed block carries and the
   `u^2`-only term does not (`q_a > 0`, `q_c < 0`). That `1.4964` and `1.5006` nearly coincide
   is an accident of this fixture and not a signature of anything: the bias share is
   `0.3316390484573092`, and `1 / (1 - 0.3316390484573092)` is `1.4962`. `2 s^4` is the
   variance of `b u^2` about its own mean, `3 s^4 - s^4`; `3 s^4` is its uncentred second
   moment. The committed coefficient is therefore correct on two independent grounds: the
   moment derivation of item 1, which uses no data, and the 4000-draw measurement, which closes
   to 0.7 per cent in every one of the 32 bins. **No coefficient is changed by this record and
   none should be.** The theory review has confirmed the derivation and **retired its
   provisional retention**: `2 s^4 b b^T` is **accepted** as the centred quadratic
   contribution, under the stated single-Gaussian-input model (section 5.2, ruling R1). That
   acceptance covers this coefficient and this formula for the declared cubic-Gaussian model;
   it does not independently certify every other term in the covariance implementation, and
   section 6 keeps that limit.

   The third-order terms are carried in the same committed block and are not optional: `3 s^4 (a c^T + c a^T)` and `15 s^6 c c^T` in the covariance, and `3 * q_c * s^4` -- which is the quartic moment `q_c E[u^4] = q_c * 3 s^4 = -6.465e-08`, the Gaussian fourth-moment weight `E[z^4] = 3` on the cubic coefficient, a fourth-order quantity that does not enter the mean at all, since the cubic mean `q_c E[u^3]` is exactly zero under the declared symmetric law. What the block omits is `d u^4`, which would contribute `12 s^6 b d^T` and `96 s^8 d d^T` to the covariance and `3 s^4 d` to the mean; that omission is the only truncation left, and it is what the acceptance band of section 5 measures. What would overturn the closure is a non-Gaussian or folded `u`, so that `E[u^3] != 0` -- a single symmetric law is what makes every odd moment here vanish -- or a `DeclaredCurvature` defined as `(1/2) d^2e/du^2` rather than as the raw `u^2`/`u^3` coefficients; the docstring and the finite-difference fit both say raw, so neither applies.

**The rule this cost us.** A quadratic form may only be compared with a quadratic form evaluated
along the *same named direction*, and an eigenvalue must never be compared with an empirical
variance measured along a different vector — in a near-singular matrix the two differ by the
condition number times the squared tilt, which is what turned 2.87 decades into twelve.

## 4. `cov_predicted` is not trial-constant, and the record that says it is

`experiments/c12_spectrum_report.py:99-104` documents its own convention: "``cov_predicted`` is
the declared split's, the same in every trial, kept from trial 0 as that file does." The first
clause is a modelling choice and is fine; the second is a *description of this file's projection*,
and it is the sentence a reader will quote as "the matrix does not vary across trials". It does
vary: section 2 shows the carrier uses the trial's measured amplitudes, and the committed
artefact measures the consequence — `draw_cov_predicted_check.matrices_bitwise_equal` is `false`
with `max_rel_dev_elementwise` `0.0048576215724893445` and `max_abs_dev` `8.248260101647448e-07`
between the declared-split build and the draws' own build of the same first-order quantity. Two
different draws of the same fixture therefore produce matrices differing by 0.5 % relative — so
`experiments/c12_nonlinear.py`'s bit-identity between the cov_predicted default and the declared
systematic (`:842`, `:895`) is a *construction* identity (both amounts to the same sandwich), not
evidence of trial constancy. Keeping trial 0's matrix, as the spectrum report does, is a
defensible reporting convention; presenting it as "the same in every trial" is not.

The size of the effect is worth stating, because it cuts both ways: that 0.5 % element deviation
moves the near-null direction by only `1.1658498136715695e-04` deg in bin 0 (the committed median
over bins is `0.00016682956053280638` deg). So the trial dependence is real but harmless for the
*angle*, and the 68 deg discrepancy of section 3 cannot be explained by it — which is the point.
The same reasoning is what withdrew the earlier claim that the direction is unreadable
(`docs/design/c12_spectrum_report.md:3-9`): a 1e-15 relative perturbation rotates the near-null
direction by 2.3e-14 deg, so the direction *is* resolvable while the near-null *eigenvalue* is not.

## 5. Whitening: what the identity claim collapses to when you actually divide by the matrix

The identity "these are covariances of the same 2-vector" invites the standard check: whiten the
errors by each candidate, `z = L^{-1} e` with `A = L L^T`, and look at `z^T z` against its `chi2`
with 2 degrees of freedom (`mean 2`, `P(z^T z <= 3.841458820694124) = 0.95`). Median over bins of
the per-bin mean, same run:

| whitening matrix | `mean z^T z` | `median z^T z` | fraction `z^T z <= 3.841458820694124` |
| --- | --- | --- | --- |
| `cov_error` | 1.0542889388121685e+12 | 7.694264618626025e+10 | 0.002 |
| `cov_predicted` | 3.625831119161491e+14 | 1.6980231134778738e+14 | 0.0 |
| `C_emp` (uncentred) | 2.000000000000007 | 0.5380795451482293 | 0.8671249999999999 |
| `C_emp` centred | 2.4964473819539554 | 0.5737854487978757 | 0.8395 |

Three readings, in decreasing order of how much they are worth. (i) The two declared matrices
explode by 12-14 orders of magnitude, because their near-null eigenvalue is at the round-off floor:
whitening by them says nothing about the error along that axis other than "the model claims it is
zero" (this is a property of the whitening operation, which divides by `lam_min`; it is not a
measurement of the variance along the near-null direction, which section 3.2 evaluates at 745x
and not at 1e12x), and the honest summary is that `cov_predicted` and `cov_error` are *numerically
unwhitenable* on this fixture. (ii) Whitening by `C_emp` returns `mean z^T z = 2.000000000000007`
for the uncentred matrix by identity, not by validation — with 4000 draws the trace identity holds
to round-off, so this column is a check on the arithmetic and nothing else. (iii) The informative
number is the coverage: `0.8671` against a nominal `0.95`, i.e. the self-whitened per-bin errors
exceed the 95 % `chi2` quantile 13.3 % of the time instead of 5 %. That says the per-bin 2-vector
error is not isotropic Gaussian; it is consistent with the near-null direction being far better
determined than a Gaussian with that covariance would be. It is **not** offered as a coverage
result: the same fixture's pre-registered coverage band
(`NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE`) is a separate, still-failing claim
(`docs/design/c12_spectrum_report.md:11-15`), and nothing here moves it. Section 5.1 asks the same question along one named direction, where the divisor is a
variance and not the round-off eigenvalue, and gets a shape answer consistent with the `745x` and
`499x` of section 3.2 rather than with the `1e12` of the table above.

### 5.1 The same question along a named direction: ±1σ coverage with and without the mean

Section 5's whitening divides by a near-round-off eigenvalue, so it reports the floor. The
direction-resolved version divides by nothing: bin by bin, it asks in which fraction of draws the
squared projection of the error onto an eigenvector of `C_emp` falls inside the declared model's own
variance along that same vector (`experiments/c12_joint.py:156-158`,
`experiments/c12_scalars.py:111-121`), with the frame's centring as built at
`experiments/c12_joint.py:269-272` and `experiments/c12_scalars.py:251-254`. Two treatments of the
error vector are compared, as drawn and with the per-bin mean error subtracted. On the strong
component they agree; on the near-null one they do not:

| treatment | `j = 0` (near-null) | `j = 1` (strong) | pooled |
| --- | --- | --- | --- |
| error as drawn | 0.184375 | 0.682703125 | 0.4335390625 |
| per-bin mean error subtracted | 0.0230546875 | 0.682671875 | 0.35286328125 |

The strong component is stable at `0.6827` either way, which is what a model with a correct strong
axis should do. The near-null component is not: `0.184375` becomes `0.0230546875` once the mean is
removed, an `8.0x` drop (`7.997289054557777`). The larger number is not the better agreement: the
mean error along `v` is `6.943499e-04`, `15.7x` the model's near-null half-width `4.4113e-05`, and
leaving it in the compared quantity changes what the interval is measuring. The remaining `0.023`
against a nominal `0.68` for ±1σ is what a model short by `22.3x` in width (`499x` in variance,
the square root of section 3.2) must give at this order. This is the same under-prediction seen
through a coverage fraction, a shape statement about a synthetic fixture and nothing more: it is not
a calibrated coverage result, the pre-registered band of section 5 is neither recomputed nor moved,
and the bias-removed row is one of the artefact's unratified correction variants, recorded as a
measurement question — no committed statistic was changed to produce it.

**The underlying defect is a pairing, and the theory review has now ruled on it.** In the statistic as committed the
frame `Sigma` is centred — the `outer(mean_e, mean_e)` subtraction at
`experiments/c12_joint.py:269-272` — while the error being tested is not: `errs` enters the
projection untouched, and `mean_e` is only printed (`experiments/c12_joint.py:275-276`). The test
thus asks whether `e` falls inside an interval scaled by the variance of `e - Ee`, which is a
different question whenever the mean is comparable to the spread — and on the near-null axis it is,
`m / sigma = 0.70` (§3.2, item 1). Correcting that changes the value of a preregistered
statistic, so it was put to the theory review rather than implemented, and the review has ruled
(section 5.2). The preregistered pairing is **preserved unchanged** as the historical
preregistered result, with its exact pairing disclosed; the mean-subtracted figure
(`0.0230546875` / `0.682671875` / `0.35286328125`) is reported **alongside** it and explicitly
labelled a *diagnostic, not a replacement preregistered result*. Every quoted figure must name
the centring convention of both the errors and the covariance. Neither interpretation passes
the near-null criterion; the strong axis is a control and its stability does not rescue the
near-null result. No gate threshold may be calibrated against either interpretation until the
governing coverage quantity and its centring convention are formally specified. Nothing in
`emfit/` computes a coverage or Whiting statistic at all, so this is a property of the
reporting layer in `experiments/` only.

### 5.1a Provenance and status of the six numbers in the table above

The six coverage numbers of section 5.1 are produced by `experiments/c12_phase_centred_probe.py`,
block `part_c_coverage_chi2_1`, and stored at `artifacts/c12_phase_probe/centred.json:1348-1357`.
The draws are the cached `artifacts/c12_phase_probe/errors_n4000.npz` -- 4000 trials x 32 bins x 2
components, seed 20240117 -- and are reused, not resampled. The script citations in the paragraph
that introduces the table (`experiments/c12_joint.py:156-158`, `experiments/c12_scalars.py:111-121`,
`experiments/c12_joint.py:269-272`, `experiments/c12_scalars.py:251-254`,
`experiments/c12_joint.py:275-276`) name scripts that do not emit these six values; the only
attribution in this record that was already correct is the provenance paragraph that names
`experiments/c12_phase_centred_probe.py` and the artefact `artifacts/c12_phase_probe/centred.json`.
The values themselves are unchanged by this correction.

The statistic is zero-centred, `inside = proj ** 2 <= np.maximum(var, 1e-300)[None, :, :]` with
`var = diag(u^T S u)`. The two rows are therefore **not** two interval definitions: both centre on
zero, and the second de-means the errors before projecting (`err_b = err - mean_e`). They are one
interval under two treatments of the sample mean.

The axis is `eigh(c_emp)` with `c_emp = emp - mean_e mean_e^T`, so the direction is estimated from
the same 4000 draws it is then tested on. Under the governing ruling of section 5.3 that makes every
number in the table **EXPLORATORY**, not a gate result. Their values are not altered and they are
not to be represented as tests of the governing interval.

`7.997289054557777` is not a measurement. It is the ratio of the two inside-fractions,
`0.184375 / 0.0230546875`, which is `23600 / 2951` exactly. Denominators: 128000 for each component
(4000 x 32), 256000 pooled. Note also that `0.682703125` equals `c12_scalars.json:35` and `:85`
`cov_pos` exactly, and `0.4335390625` equals `c12_joint.json:506` `chi2_1_coverage_pooled` exactly,
so neither of those is a unique fingerprint of this artefact; `0.184375` and `0.0230546875` are
unique to `centred.json`. Discriminate on the nine-digit values, not on the round ones.

### 5.2 The theory review's ruling on the two questions this record opened

Two questions in this record were referred to the theory review rather than settled here: whether
the committed curvature block carries the right coefficient (`2 s^4` where an uncentred second
moment would give a `3 s^4` combination, §3.2, item 2), and which of the two treatment pairings is
the preregistered coverage quantity (§5.1). Both have been ruled on, and the rulings are recorded
here because the sections above refer to them.

* **R1 — the coefficient: ACCEPT.** `2 * s^4 * b b^T` *is* the centred quadratic contribution,
  for the stated centred covariance under the stated single-Gaussian-input model, and the
  provisional retention of `2 s^4` that this record once carried is retired. The closed form
  the review accepts is
  `Cov(e) = s^2 a a^T + 2 s^4 b b^T + 3 s^4 (a c^T + c a^T) + 15 s^6 c c^T`, with
  `Var(u^2) = 3 s^4 - s^4 = 2 s^4`; no independence between phase and amplitude is needed for
  it, because all components share the same scalar input. The acceptance covers this
  coefficient and this formula for the declared model; it does not independently certify any
  other term of the covariance implementation, and section 6 keeps that limit.
* **R2 — the preregistered pairing is preserved, and calibration is blocked.** The committed
  pairing stands unchanged as the historical preregistered result, quoted with its pairing
  disclosed. The mean-subtracted figures of section 5.1 (`0.0230546875` / `0.682671875` /
  `0.35286328125`) are reported beside it and labelled a diagnostic, not a replacement
  preregistered result. No gate threshold may be calibrated against either pairing until the
  governing coverage quantity and its centring convention are formally specified; that ruling
  blocks calibration, not the reporting of measurements already made.
* **R3 — the distinction the record must not blur.** If the intended claim is coverage of the
  raw prediction error `e`, a centred covariance alone is insufficient to describe its
  distribution when the bias is nonzero: the mean must be included in the prediction interval
  or other coverage construction. If the intended claim is coverage of the centred fluctuation
  `e - Ee`, the errors must be centred consistently. Those are different claims, and reporting
  them under one name is what this section exists to prevent. Separately, every reported
  coverage figure must name the centring convention of both the errors and the covariance: a
  figure that names only one of the two is not reportable, for the committed figure and for the
  diagnostic alike.

The dispositions, stated as the review gave them and not combined:

| question | disposition |
| --- | --- |
| quadratic covariance coefficient `2 s^4` | ACCEPT |
| curvature covariance formula | ACCEPT, for the stated cubic Gaussian model |
| curvature implementation as complete prediction covariance | NOT YET INDEPENDENTLY CERTIFIED |
| centred vs uncentred coverage pairing | PRESERVE PREREGISTERED RESULT, REPORT BOTH |
| coverage threshold calibration, strong axis | **RESOLVED (reference convention only)**: Gaussian `0.6827 +- 0.05` band retained unchanged (R4); this fixes which reference the axis is read against, it is not an empirical pass |
| coverage threshold calibration, near-null axis | **STILL BLOCKED**: `0.6827` retired as reference; a band must be preregistered separately against the declared model's exact prediction `0.87977105152403923`, not against the pure-quadratic limit `0.879761659343` (R4, section 5.3); the prediction itself is the HISTORICAL s^4 value, superseded by the s^3 curvature correction, commit 563fe536, current `0.8797735417416143` |
| first-order-plus-disclosure gate baseline | UNCHANGED |
| physical validation / C12 gate pass | NOT ESTABLISHED |

The closing statement is recorded because it names what is actually open now: "The coefficient question is closed. The remaining statistical issue is not algebra anymore: it is deciding whether the experiment is claiming coverage of the raw error, including bias, or of the centred random fluctuation. Those are different claims, and the report must not blur them."

### 5.3 The governing quantity, and the governed recomputation

The theory review has now formally specified the quantity, which is what R2 made calibration
contingent on. The rulings are **R4** (the governing quantity) and **R5** (what the first-order
covariance's near-null degeneracy implies).

**R4 -- the governing quantity is coverage of the RAW prediction error, including bias.** The claim
to be tested is coverage of `e = truth - prediction`, bias included, by the interval
`I_k = [m_k - sigma_k, m_k + sigma_k]` with `m_k = v_k^T mu_k`, `mu_k = E[e_k] = b_k s^2`, and
`sigma_k^2 = v_k^T Sigma_k v_k`. Equivalently the event `|v_k^T (e_k - mu_k)| <= sigma_k`. Three
sub-rulings attach to it and each is load-bearing:

* The evaluation sample must not be allowed to correct its own bias. The mean is **not** to be
  estimated from the same 4000 draws and the errors then centred on that empirical mean for the
  governing test. An empirical-centred coverage is reported as a separate diagnostic and is never
  the governing number.
* The axis is fixed independently of the evaluation draws. A direction estimated from the same draws
  being tested yields an exploratory result, not an independent gate result. The governed axis is
  therefore the eigenbasis of the model covariance; the empirical eigenbasis is reported alongside
  it, labelled EXPLORATORY, and the two coverage fractions are never pooled into one number.
* `0.6827` is the Gaussian central probability within one standard deviation. For a non-Gaussian
  prediction-error distribution it is a calibration target, not a probability guaranteed by the
  covariance formula.

`experiments/c12_governed_coverage.py` computes this: one script, one run, its stdout kept verbatim
in `evidence/logs/c12_governed_coverage.log` and its machine-readable form in
`artifacts/c12_governed/coverage.json`. The run takes a few seconds -- `3.19 s` wall time in the
container this record was made in, which is the figure both files report. Both files carry that
clock, so re-running moves only the wall-clock lines -- the JSON's `wall_time_s` and eight
`elapsed` / `wall time` lines in the log -- while every reported number is unchanged. Nothing here
depends on the bytes; the numbers are what is cited. It gates itself first, recomputing the six
section 5.1 numbers and requiring exact equality, so the setup is provably the same one that
produced the record. All six reproduce bit-for-bit. The governing numbers, model-centred, with the
centring convention and the axis provenance named on every row:

| axis | covariance | `j = 0` near-null | `m / sigma` | `j = 1` strong | `m / sigma` |
| --- | --- | --- | --- | --- | --- |
| A, draw-free, governed | `cov_error`, first-order | 0.0000000000 | ~5.92e5 | 0.6834843750 | -8.645892e-03 |
| A-sens | `cov_error` + declared curvature | 0.8855234375 | 0.7070291 | 0.6835078125 | -- |
| B, EXPLORATORY | `c_emp`, draw-derived | 0.8843984375 | -- | 0.6809531250 | -- |

The A-sens row is a SENSITIVITY figure, not a governed result: its covariance includes the
curvature block, which is not certified. The gate baseline is the `cov_error` first-order row and is
unchanged. Every near-null number quoted on that axis inherits the label -- the measured
`0.8855234375`, the shape table below, and the exact prediction computed in this section -- and the
governed first-order `0.0000000000` is a degenerate-interval statement, not a calibration.

`[series superseded by the s^3 curvature correction, commit 563fe536; current observation 0.8853046875 in artifacts/c12_governed/coverage.json]` The observation `0.8855234375` and the exact prediction `0.87977105152403923` quoted in this section (including the shape and sampling-properties tables below) are the HISTORICAL s^4 record.

The three centring conventions on the near-null axis, so that no figure is quoted without its
convention:

| covariance | zero-centred | empirical-centred (diagnostic) | model-centred (governing) |
| --- | --- | --- | --- |
| `cov_error`, first-order | 0.0013359375 | 0.0000000000 | 0.0000000000 |
| `cov_error` + curvature | 0.7666953125 | 0.8851562500 | 0.8855234375 |
| `c_emp`, EXPLORATORY | 0.7663984375 | 0.8839765625 | 0.8843984375 |

The strong axis moves by only `3.015625e-03` over every cell the artefact records -- three
covariance choices crossed with the recorded treatments of the mean, from `0.6804921875` to
`0.6835078125` -- and all twelve lie inside the preregistered `0.6827 +- 0.05` band. That is what
a model with a correct strong axis should look like; no verdict is issued from it here.

**Why the near-null intervals look wrong and are not.** The apparent over-coverage is a shape
effect, not a mis-scale, and the variance reconciliation says so before any coverage is computed:

| quantity | value |
| --- | --- |
| `cov_error` near-null eigenvalue | 1.382358e-18 |
| implied first-order `sigma` | 1.181473e-09 |
| analytic `Var` along `cov_error`'s OWN near-null eigenvector, four-term closed form | 9.780751e-07 |
| `cov_error` + curvature near-null eigenvalue | 9.779300e-07 |
| `c_emp` near-null eigenvalue | 9.712485e-07 |
| ratio, curvature model / empirical | 1.006879 |
| quadratic share of that variance | 0.999930 |

The near-null channel is a pure `u^2` channel, and a Gaussian `u` through a quadratic gives a
scaled `chi2` with one degree of freedom. The measured projection matches that distribution on every
statistic to within `0.7 %` of its reference except the skewness, which departs by `+2.15 %`
(`2.889313` against `sqrt(8)`); one qualitative departure is that `0.0084609375` of the draws carry
the opposite sign, where the pure-quadratic idealisation predicts none. The strong axis is an
in-dataset control and exhibits none of this:

| statistic | near-null, measured (median over bins) | pure-quadratic limit (scaled `chi2_1`) | strong axis (control) |
| --- | --- | --- | --- |
| skewness | +2.889313 | `sqrt(8)` = 2.828427 | -0.03111930 |
| excess kurtosis | +12.04472 | 12 | +0.008443369 |
| `mean / sd` | 0.7070291 | `1/sqrt(2)` = 0.7071068 | -8.659773e-03 |
| fraction negative | 0.0084609375 | one-sided | 0.4931406250 |
| central `+-1 sd` mass | 0.8855234375 | `erf(sqrt((1 + sqrt(2))/2))` = 0.879761659343 | 0.6835078125 |

The pure-quadratic limit is a closed-form constant, and it is an approximation to the declared model
rather than the model's exact reference; the exact prediction is computed below in this section. The
model is fixed independently of the draws, and structurally rather than by coincidence: the
near-null eigenvector is orthogonal to the linear coefficient vector, `max |cos| = 3.242070e-09` on
the first-order covariance and `5.062369e-04` with curvature, while the strong axis is collinear
with it at `|cos| = 1.000000`. The four-term
decomposition `Var(v) = s^2 (a.v)^2 + 2 s^4 (b.v)^2 + 6 s^4 (a.v)(c.v) + 15 s^6 (c.v)^2` gives the
quadratic share as `0.999930`, `0.999624` and `0.999072` on the three axes, summing to 1 per bin.
Every parameter of the claimed distribution -- direction, covariance, `a`, `b`, `c`, `s`, `m` and
the four variance terms -- comes from the declared build or the deterministic cubic fit; none comes
from the 4000 evaluation draws, which supply only the coverage indicators. The exploratory axis is
the exception and carries no such claim, because its direction is draw-derived.

**The declared model's own prediction, computed exactly.** `0.879761659343` is the pure-quadratic
limit of this model family, not the prediction of the model the record declares. The declared
distribution is the full cubic, and the central `+-1 sigma` mass of its projection along a fixed
direction needs no approximation: solve the cubic for the roots of `(F(u) - m) = +- sigma`, cut the
line at those roots, and take the exact measure of each piece under the Gaussian `u` (`Phi`
differences -- no quadrature and no Monte Carlo). Driven with the curvature terms zeroed, the same
routine reproduces `erf(sqrt((1 + sqrt(2))/2))` to `1.110223e-16`, which is the check that the
measure, the centring and the `+-1 sigma` definition are the intended ones; an independent dense
midpoint Riemann sum over the same indicator agrees to `8.828549e-06`, which is that sum's own
`O(1/n)` error and not a discrepancy.

| covariance | near-null `p_k`, median over 32 bins | min | max |
| --- | --- | --- | --- |
| A-sens, `cov_error` + declared curvature | 0.87977105152403923 | 0.87976688563855787 | 0.87977673756682861 |
| A, `cov_error` first-order, governed | 8.1761644962763391e-07 | 7.648717419428408e-07 | 8.6944417243550731e-07 |
| B, `c_emp`, EXPLORATORY | 0.87926512521681399 | 0.87915393941267239 | 0.87933221933011474 |
| strong axis, `cov_error` + curvature (control) | 0.68282237367693588 | 0.68280659047122838 | 0.68283967809684576 |

Four things follow, and none of them is a calibration.

* The gap between the exact prediction and the `chi2_1` limit is `+9.392181e-06`, `0.163 %` of the
  measured discrepancy. It is a real correction and it is not the explanation: `0.8855234375` sits
  `5.752386e-03` above the exact prediction, and `99.837 %` of the gap survives it.
* The governed first-order row predicts `8.176164e-07` rather than exactly zero, while that
  direction's eigenvalue is `1.382358e-18`. The governed `0.0000000000` and the exact prediction
  agree in the only sense available to them: both are zero to the resolution of the interval. That
  is a statement about a degenerate interval and is not a calibration of anything.
* The strong-axis control predicts `0.68282237367693588`, which is `+1.223737e-04` from the Gaussian
  `0.6827`; as an approximation to the model, the Gaussian figure is good to four decimals there. The
  measured `0.6835078125` sits `+6.854388e-04` above the model, which is the size of the control
  axis's own discrepancy, and is why that axis is a control rather than a test.
* Across the whole admissible model family the exact reference spans `0.87926512521681399` to
  `0.87977105152403923`, a width of `5.059263e-04`. The measurement is at least `5.752e-03` above
  every point of that span, so no admissible choice of reference closes the near-null gap. The
  reference was never the weak link on this axis.

**R4 on the near-null reference.** The near-null axis is compared against the declared model's exact
prediction `0.87977105152403923`, **not** against the pure-quadratic limit `0.879761659343` and
**not** against `0.6827`. The existing `0.6827 +- 0.05` band is retired as an instrument for that
axis and retained, unchanged, for the Gaussian strong-axis test. The two axes are never pooled. The
measured near-null agreement is `0.0057524` from that reference (`0.0057618` from the limit), which
is encouraging and is **not a gate pass**: a near-null acceptance band must be preregistered against
the exact prediction, with its statistical tolerance justified and fixed independently of the
observed result. The old `+-0.05` band is not to be transplanted, because nothing in a Gaussian
band's confidence or sampling properties survives the change of reference. **That band does not yet
exist, and until it does the near-null coverage is not a gate result.**

What the sampling properties imply, stated as a proposal and not applied:

| axis | reference | `sd(coverage)`, clustered | naive binomial | design effect | `z` |
| --- | --- | --- | --- | --- | --- |
| near-null, + curvature | 0.87977105152403923 | 5.016261e-03 | 8.899249e-04 | 5.6367 | +1.1467 |
| near-null, `c_emp`, EXPLORATORY | 0.87977105152403923 | 5.031425e-03 | 8.937187e-04 | 5.6298 | +0.9197 |
| strong, first-order | 0.6827 | 7.318112e-03 | 1.300041e-03 | 5.6291 | +0.1072 |
| strong, + curvature | 0.6827 | 7.317844e-03 | 1.300015e-03 | 5.6290 | +0.1104 |
| strong, `c_emp`, EXPLORATORY | 0.6827 | 7.333398e-03 | 1.302809e-03 | 5.6289 | -0.2382 |

The strong rows keep the Gaussian `0.6827` for continuity with the retired band; the declared model's
exact strong-axis prediction is `0.68282237367693588`, `1.223737e-04` above it, which is `0.017` of
that axis's clustered `sd` and shifts no `z` in this block by more than `0.02`. Both near-null rows
are read against the exact prediction, as R4 requires.

The naive binomial over `4000 x 32 = 128000` indicators is wrong here because all 32 bins of a draw
share one perturbation; the clustered figure uses the per-draw cluster mean
`Y_t = (1/32) sum_k Z_tk` and `sd(Y)/sqrt(4000)`, which understates nothing. The design effect is
`~5.6`, so a `+-2 sd` near-null band would have a half-width near `1.003252e-02` -- a fifth of the
inherited `0.05`. A `+-0.05` band would accept almost anything and is not a credible instrument.

That band would still not be a preregistered instrument. `sd(Y)` is estimated from the same 4000
draws whose coverage it is used to judge, so `z = +1.15` is measured against a scale the evaluation
sample itself supplies: the tolerance and the thing being tolerated move together. A prospective
near-null band needs a variance of `Y` computed without those draws -- either a model-side
simulation of the same clustered design, drawing from the declared model rather than from the
evaluation sample, or an independent pilot locked before the run it will judge. Until one of those
exists, the `+-2 sd` width above is quoted for order of magnitude only, and no `z` on this axis is a
gate statistic.

**R5 -- the first-order near-null degeneracy is missing variance, and must be reported as such.**
An eigenvalue of `1.382358e-18` at the numerical floor with implied `sigma = 1.181473e-09` does not
establish that the prediction error has negligible variance in that direction. It establishes that
the first-order covariance model assigns effectively zero variance there, while the empirical
near-null projection has substantial nonzero variance, and the draw-free form below shows that
the omitted `2 s^4 b b^T` block supplies essentially all of it: the four-term closed form gives
`9.780751e-07` along that direction. The record must say: the
first-order covariance model is **degenerate or effectively null in this direction**; the empirical
and curvature-included variance along it is `9.7e-07` to `9.8e-07`; and the resulting `+-1 sigma`
coverage is **not a meaningful calibration test**. It must not be computed as a coverage failure
against a near-zero `sigma` and then described as ordinary undercoverage. The predictive interval is
degenerate because the covariance model is deficient in that direction.

A sharper form of the same finding needs no draws at all: along `cov_error`'s **own** near-null
eigenvector, the four-term closed form evaluates the variance to `9.780751e-07`, while `cov_error`
itself assigns that direction `1.382358e-18`. That is not an internal contradiction.
`cov_error` is deliberately first-order, and that direction is
its eigenvector by construction, so a vanishing variance along it is what the retained algebra should
give. What the number shows is that the first-order TRUNCATION OMITS THE NONLINEAR VARIANCE. The
discarded `O(s^4)` block, dominated by `2 s^4 b b^T`, evaluates to `9.780751e-07` along that
direction against the `1.382358e-18` the retained first-order block assigns it, a factor of
`7.075e+11`. It is dropped by construction, and it is dropped precisely where the model's own algebra
reports the channel null. The statement is about the truncation rather than about the algebra, and
it needs no draws.

**Two findings, neither of which passes C12.** They are distinct and must be recorded separately:

1. *Distributional calibration:* the near-null empirical projection is compared with the declared
   model's exact draw-free prediction `0.87977105152403923`, provisionally `0.8855234375` against
   that figure -- `0.0057524` high, of which `0.163 %` is what the model being cubic rather than
   quadratic explains -- with `z = +1.15`, where the tolerance `z` is read against is not yet
   preregistered.
2. *First-order covariance adequacy:* the first-order covariance fails to represent the observed
   near-null variance. Its numerical-floor eigenvalue is a missing-variance finding, not a
   successful null prediction.

Neither finding alone passes C12, and no acceptance-band change, gate-pass claim or
physical-validation claim follows from either. The disposition table of section 5.2 is superseded
for the strong axis only; its calibration row remains open for the near-null axis.

## 6. What this licenses, and what it does not

Licensed, because each is a statement about arithmetic on a synthetic fixture:

* `cov_predicted` and `cov_error` are two different matrices on the same result object, built by
  two different sums (section 2), and the module refuses to conflate them (`emfit/c12_inversion.py:385-398`).
* The near-null frame of `cov_predicted` is 68 deg from both `cov_error`'s and `C_emp`'s, and this
  is not a numerical artefact of the near-null floor: the direction is resolvable to ~1e-14 deg
  under 1e-15 perturbations (`docs/design/c12_spectrum_report.md:3-9`).
* `cov_error` reproduces `C_emp` to 1 % in trace, 0.94 % in the principal eigenvalue, with a
  0.103 deg frame rotation — conditional on the declared scalar being right
  (`docs/design/c12_uncertainty_derivation_roadmap.md:73-77`).
* `cov_predicted` understates the empirical variance by `3.5072x` in the median bin, exactly as
  its docstring's "on its own it understates the prediction by the whole of that path"
  (`emfit/c12_inversion.py:364-365`) predicts, and its disagreement with `C_emp` is a rotation
  (`relF = 1.0005`), not a magnitude error.
* Along the empirical near-null direction `v`, `cov_error` under-predicts the realised variance by
  745x (2.87 decades) against the uncentred near-null moment and by 499x (2.70 decades) against the
  same moment centred at the mean error — the squared mean error is 33.16 % of that moment and not
  the explanation — while `cov_predicted` over-predicts it by 97.8x uncentred and 146x centred, so
  the two bracket the realisation instead of both falling short (§3.2).
* The committed second-order term, `2 * s^4 * b b^T` with `s = 1.005037e-02` — which is
  `2 * s^4 * q_b^2` with `q_b = 6.92668637689045` along `v` — reproduces the CENTRED empirical
  near-null moment to `1.0073` of it (`1.0061`-`1.0094` over all 32 bins) — and the same
  coefficient `b` reproduces the near-null mean through `E[b u^2] = b s^2` to `1.0077`, so one
  coefficient closes both. The `1.0105` (`1.0093`-`1.0122`) that the `u^2`-only term
  `3 * s^4 * q_b^2` gives is that same model measured against the UNCENTRED moment, and the ratio
  between `3 s^4 q_b^2` and `2 s^4 q_b^2` is exactly `3/2`. The shortfall of the first-order covariance is
  therefore a second-order term and not a stochastic channel, and no coefficient is changed
  (§3.2, items 1 and 2).

Not licensed:

* Nothing here is a validation, a gate pass, or a physical statement. The fixture is synthetic and
  `MODEL/SYNTHETIC` status stands, per the same standing text as the neighbouring records.
* No coverage claim. Section 5's `0.8671` is a shape diagnostic, not a calibrated interval.
* No inference from a two-plane residual. This gate refuses that request outright
  (`emfit/c12_inversion.py:528-533`: "no validation verdict can be formed from two planes ... noise,
  a wrong beta and a wrong physical model are all absorbed into the amplitudes").
* No statement about the *eigenvalue* `lam_min` of either declared matrix as if it were a variance
  along any direction; at `1.4e-18` what is being reported is the floor (section 5, item i). The
  direction-resolved forms of §3.2 are licensed and are the ones to quote.
* No claim that `cov_error` calibrated the full prediction uncertainty. It is a first-order
  covariance: along the empirical near-null direction it under-predicts by 745x against the uncentred moment and 499x against the same moment centred at the mean error (§3.2), and
  `emfit/c12_inversion.py` now says so in the docstrings of `ThirdPlanePrediction` and
  `prediction_uncertainty_covariance`.
* No claim that the omitted `d u^4` term is negligible in general. The closure of §3.2 covers `a`,
  `b` and `c` on this fixture and nothing beyond; `12 s^6 b d^T`, `96 s^8 d d^T` and `3 s^4 d` are
  unmeasured here because no fourth-order coefficient is fitted.
* No coverage statement from the `experiments/` statistic, in either pairing. Section 5.1 shows
  the committed pairing and the mean-subtracted pairing differ by a factor of `8.0` on the
  near-null axis; the theory review has since ruled that the preregistered pairing is preserved
  and both figures reported (§5.2), and until the governing coverage quantity is formally
  specified no gate threshold may be calibrated against either. Neither pairing passes the
  near-null criterion.

## 7. Provenance and reproduction

Committed and unchanged: the angles (section 3 table 1) and the two-build deviation are key paths
in `experiments/c12_null_axis_stability.json`, produced by `experiments/c12_null_axis_stability.py`
(`:242-256`) under the status `MODEL_SYNTHETIC_AXIS_STABILITY_REPORT_NOT_A_VALIDATION`; the
eigenvalue families are recorded per bin by `experiments/c12_nonlinear.py:547-562`. No file in
`experiments/` and nothing in `emfit/` was modified to write this record, and no JSON artefact was
regenerated.

Recomputed for this record (sections 3 and 5, tables 2-3 and the eigenvalue medians): one run of an
audit-only script, not committed, that imports the committed helpers rather than re-deriving the
fixture — `c12_spectrum_report._draws()` for the 4000 draws and `_empirical(errors)` for `C_emp`,
`c12_spectrum_report._declared_state()` for `cov_predicted`/`cov_error`, then
`numpy.linalg.eigh` per bin, `numpy.linalg.cholesky` per bin for the whitening. It refused to report
unless the reproduction check passed, and it passed with `max_rel_dev_empirical_lambda_max` =
`max_rel_dev_empirical_lambda_min` = `0.0` against the committed per-bin values, in 29.5 s — so the
draws behind every number in this record are the pre-registered ones and not a resampling. The
sizes (`tr`, `lam_max`, `relF`, whitening) are medians over the 32 bins, each bin's own ratio
computed before the median; the spread is quoted where it matters (section 3, item 2).

The corrected numbers of section 3.2 come from a second audit-only script,
`experiments/c12_phase_path_probe.py` (`stage_reconcile`, `--n 4000`), which reuses the
pre-registered draw set rather than resampling and writes `artifacts/c12_phase_probe/reconcile.json`
(per bin and median). Two checks are attached to it: `cov_error` rebuilt from its two first-order
channels reproduces the committed matrix with worst relative deviation `0.0`, so the cancellation
is the committed construction and not a re-derivation; and the Rayleigh identity
`q - lambda_min = sin^2(theta) * lambda_max` is verified to `6.2e-16` relative worst case over the
32 bins, so the direction artefact of section 3.2 is explained and not merely asserted.

The centring, curvature and coverage numbers of sections 3.2 and 5.1 come from a third audit-only
script, `experiments/c12_phase_centred_probe.py`, which writes the report-only artefact
`artifacts/c12_phase_probe/centred.json` (32 per-bin rows plus a median block for each of N=400,
N=4000, the `record_check` scalars and eight coverage blocks). It reuses the pre-registered draws
from the cached error matrix rather than resampling, and it carries its own checks: the committed
median smaller eigenvalue of the centred `C_emp` is reproduced exactly (`record_check`, rel dev
`0.0`), and the uncentred median comes back as `1.4534273703926297e-06`, the figure already quoted
in section 3. Both `bias_share` scalars are per-bin ratio first and median second, and the
artefact's own note states that they differ from an earlier ad-hoc pair by `1.05e-4` on the
near-null axis and `8.48e-4` on the strong one, that earlier pair being quoted nowhere in the tree.
The coverage blocks are the preregistered statistic as the tree computes it, plus unratified
correction variants (the bias-removed and `cov_predicted` pairings) recorded as a measurement
question; no committed statistic, fixture or module was changed to produce them, and no committed
JSON was regenerated.

`cov_predicted` throughout is the **declared-split build** (`_declared_state()`), and saying so
resolves the one reproduction discrepancy this record has carried: rebuilt through the draws path
instead, the trace ratio as a ratio-of-medians is `0.2861794286119424`, not `0.28513757169866205`
— a `3.7e-3` relative difference due entirely to build choice (the two builds differ by
`4.8576215724893445e-03` relative elementwise), not to resampling and not to a different
estimator. A run that reports the second number under the first build's label is quoting the wrong
matrix. `cov_error` is not build-independent either: rebuilt on the trial-0 record and carrier it
moves `2.2605512048988637e-02` relative elementwise, and its trace ratio as a ratio-of-medians moves
from `1.0066910975471743` to `0.9997041445877852`. Every `cov_error` digit in this record is the
declared build.

The one number in this record that is *not* reproducible from a committed artefact is the
`1.1658498136715695e-04` deg bin-0 angle of section 4; it is the same quantity as the committed
median `0.00016682956053280638` deg and was computed by the same expression
(`experiments/c12_null_axis_stability.py:109-114`, chord metric, "principal angle between two unit
2-vectors, resolved down to ~eps (sign-free)"). If that sentence is to be quoted, quote the
committed median and not the bin-0 value.

## 8. Standing constraints from the theory review

Five constraints govern what may be done with this record. They are conditions on the next steps,
not commentary on the numbers above.

1. `null_mean_displacement` is left unchanged. Nothing in this record adjusts it and nothing should:
   where its interpretation is discussed it is annotated, never moved so that a discrepancy agrees.
2. The empirical-axis statistic remains exploratory and post-hoc. Where it is used it must name the
   different axis it uses, in the same sentence, and it is never presented as the preregistered
   statistic.
3. Any admissibility criterion of the form `k * epsilon * ||Sigma||_2` requires `k` to be
   preregistered, and is prospective only. It cannot be applied retroactively to certify the
   magnitude claim: in particular, the near-null magnitude finding of this record may not be
   declared admissible by choosing `k` after seeing the data.

4. No gate threshold may be calibrated against the `experiments/` coverage statistic until the
   governing coverage quantity and the centring convention are formally specified (section 5.2,
   ruling R2). That ruling blocks calibration, not the wording of what may be said about the
   fixture.
5. Every reported coverage figure must name the centring convention of both the errors and the
   covariance (section 5.2, ruling R3). A figure that names only one of them is not reportable.
