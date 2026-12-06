# C12 spectrum report — what the declared covariance's near-null looks like, and what the third-order map does there

> **Correction (added later).** The claim made in this note that the predicted near-null
> **direction** is not a readable direction (in *The spectrum contrast* and in *Limits, stated
> plainly*) is **WITHDRAWN**: the direction is numerically resolvable — 2.3e-14 deg median
> rotation under a 1e-15 relative perturbation — and it is the near-null **eigenvalue** that is
> not. The 68 deg model-vs-empirical separation below is therefore a real model discrepancy, not
> numerical noise. See *Correction (added later): the near-null DIRECTION is resolvable* at the end
> of this note. That section is an addition; no other text here was changed.

**Status: MODEL/SYNTHETIC, REPORT ONLY.** Nothing in this note is a validation, a gate result,
or a fix. `request_validation_verdict` is never passed by anything it describes, and the
pre-registered coverage-band line in `experiments/c12_nonlinear.py`
(`NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE`) still **FAILS** and is left failing.
No number here moves it.

## What the script is

`experiments/c12_spectrum_report.py` (output `experiments/c12_spectrum_report.json`) adds two
things the existing record does not state: the eigenvalue spectrum of the **declared-systematic**
error covariance `cov_error` (`predict_third_plane(..., systematic=DeclaredSystematic...)`) next to
the spectrum of the **empirical** per-bin error covariance `C_emp`, and the shape of the
third-order error map in the direction that is empirically flattest.

It draws nothing new. It re-runs the 4000 pre-registered draws itself (`c12_nonlinear._trial`,
seed 20240117) in 20.7 s and rebuilds `C_emp` with the same expression as
`c12_nonlinear._aggregate`; the rebuilt per-bin `empirical_lambda_max` / `empirical_lambda_min`
reproduce the values recorded in `experiments/c12_nonlinear.json` to a maximum relative deviation
of **0.000e+00** (tolerance 1e-12). Its independent cubic refit on the same 13-node grid returns
`|b|s_u^2/(|a|s_u)` median **3.007e+00**, the same value `c12_nonlinear.py` prints — i.e. the two
files are computing the same maps. No state file is written.

What it does **not** do: it introduces **no eigenvalue floor** and no clipping anywhere (the one
threshold in the file, `NEAR_NULL_LABEL_RATIO = 1e-2`, only *labels* a bin "has a resolved
near-null direction" and was declared in the source before any number was read); it does **no
tuning**; it issues **no verdict**; it uses **one seed and one fixture** (32 bins, 4.8–5.2 GHz,
ζ = 2d = 24 mm, the 1 % class term), so it says nothing about other separations or other declared
supplies. And because the predicted covariance has condition number ≈ 4e14, the predicted
near-null **eigenvector** is itself at the edge of float eigenvector accuracy — a direction
computed in a gap that narrow carries no more digits than the spectrum does.

## The spectrum contrast

Median over the 32 bins: predicted `cov_error` condition number **4.215e+14**; empirical per-bin
condition number **3.973e+02**. That twelve-order gap is the whole reason the near-null direction
cannot be read off the predicted covariance: the predicted "null" is numerically flat to ~1e-18
while the measured spectrum has a genuine, resolvable floor twelve decades higher. Every statement
below about the near-null therefore uses the *empirical* near-null unit vector `u_n` (the
smallest-eigenvalue eigenvector of `C_emp`), and the predicted near-null is used only as a
comparison object, never as a definition.

## Order analysis along the empirical near-null

Refitting `e(u) = a u + b u² + c u³` on `u = j·s_u/3, j = -6..6` (the grid `c12_nonlinear.py`
already uses) and evaluating at `u = s_u = 1.005037e-02` along `u_n`, as fractions of the measured
displacement of the same bin (denominator: `mean_t |e_t_·u_n_|` over the 4000 draws of that bin):

| quantity at `u = s_u` | median over 32 bins | range |
|---|---|---|
| linear  `s_u·|a_·u_n_|` | 6.3456 % | max 6.6206 % |
| quadratic `s_u²·|b_·u_n_|` | **100.75 %** | min 100.70 % |
| cubic  `s_u³·|c_·u_n_|` | 0.31 % | max 0.40 % |
| cubic / quadratic | 3.065e-03 | [2.228e-03, 3.998e-03] |

Quadratic beats cubic in 32/32 bins. **Caveat that governs the reading:** these are evaluated *at*
`u = s_u` on a ±2σ grid; the fit is not supported as a description of the map beyond that grid,
and a cubic term that is 0.3 % of the quadratic at 1σ is not evidence about behaviour at, say, 10σ.

## Direction stability

Over all 496 bin pairs, the principal angle between the empirical near-null directions is
**4.551°** mean, 3.992° median, **12.824°** max, 0.377° min. The empirically flattest direction is
therefore a coherent, slowly varying direction across the band, not a per-bin accident of the
estimate — which is what makes reporting it as one direction meaningful at all.

## Does the declared curvature model have the right shape there?

Its sd along `u_n`, divided by the empirical sd along `u_n` (`sqrt(empirical λ_min)`), is
**8.213813e-01**, range [8.209827e-01, 8.220726e-01], within a factor 2 in 32/32 bins (a
descriptive count, not a verdict). So the declared curvature term reproduces the near-null
**scale** — about 18 % low — and does so very uniformly. **But its near-null direction is
elsewhere**: see the finding below. Scale agreement in a direction the model does not itself
predict is not shape agreement.

## The structural finding (read the direction labels)

Two numbers in this record are both called "measured displacement" and are **25.7× apart**. They
are measured along **different directions**; that is not an inconsistency, and quoting either one
without its direction produces a false contradiction.

* **1.778550e-02** — `aggregate.null_mean_displacement` in `experiments/c12_nonlinear.json`:
  the mean displacement measured along the **first-order predicted** near-null direction
  (`per_bin.null_eigenvector`, the near-null eigenvector of `cov_predicted`,
  `c12_nonlinear.py:304` `_directions`, exported at `:325`), whose eigenvalue there is
  ~1.2e-18.
* **6.925417e-04** — `summary.pooled_measured_displacement_empirical_null` in
  `experiments/c12_spectrum_report.json`: the mean over the 32 bins of the per-bin
  `mean_t |e_t_·u_n_|` over the 4000 draws, measured along the **empirical** near-null direction
  `u_n`.

The reason they differ is the finding itself: the predicted near-null and the empirical near-null
are **68.234° mean / 68.117° median / 72.505° max** apart — nearly perpendicular. At 68° off, the
predicted null is largely *inside* the strong subspace, which is exactly why the displacement
measured along it is large and why it cannot be attributed to near-null behaviour. The measured
near-null direction, and the quadratic dominance in it, exist but the first-order declared
covariance does not possess that direction: cond 4.2e14 means its "null" is undetermined, and the
direction float arithmetic happens to return is 68° away from the one the draws actually exhibit.

## Open question (not resolved here — for the theory engineer)

Two 68.1° numbers appear with near-identical value and are computed by different code on
(superficially) the same two 2-D frames, against the same `C_emp`:

* **68.1176569735209** — `production_path.measurements[conditional_amplitude_cov_predicted]
  .median_principal_angle_deg`, from `experiments/c12_nonlinear.py:669-670`
  (`dot = |Σ u_m[:, :, 1] · emp_u[:, :, 1]|`, median of `arccos`), exported at `:682`, printed at
  `:859`. This is the angle between the two **strong** (largest) eigenvectors: model =
  `cov_predicted`, empirical = `C_emp`.
* **68.11749122403282** — `summary.angle_to_first_order_null_median_deg` in
  `experiments/c12_spectrum_report.json`, from `experiments/c12_spectrum_report.py:282` using
  `_principal_angle_deg` at `:196`, on `u_n` (`emp_u[k, :, 0]`) versus
  `per_bin.null_eigenvector` (`experiments/c12_spectrum_report.py:250-251`). This is the angle
  between the two **near-null** (smallest) eigenvectors of the same two matrices.

In two dimensions an orthogonal frame is fixed by a single angle, so the strong-vs-strong angle and
the near-null-vs-near-null angle of the same matrix pair are geometrically the same angle, and the
two numbers agreeing to 1.7e-4 deg is consistent with them being one comparison computed twice.
They are nevertheless **not identical digits**, and whether that residual is numerical (the
predicted near-null eigenvector lives in a 1e-18 gap) or means the two code paths are comparing
different matrices was **not established here**. It is recorded as an open question rather than
settled, because settling it changes what the 68° statement is a statement about — the declared
covariance's strong direction, its null direction, or both.

## Limits, stated plainly

No eigenvalue floor and no clipping were introduced. No tuning: the single threshold is a label
declared in source, and no band, tolerance or verdict was moved. One seed (20240117), one fixture,
32 bins, 4000 trials — the per-bin empirical eigenvalues of a 2×2 covariance at N = 4000 carry
their own sampling error, which this note does not propagate. The predicted near-null eigenvector
sits in a 1e-18 gap and is used only for comparison. And nothing here is physical validation: it
characterises a synthetic model fixture.

## Correction (added later): the near-null DIRECTION is resolvable

*This section was appended to the note. Nothing above it was edited or deleted; the blockquote under
the title points here. Every number below is traced to a key path in a JSON on disk; the analysis
lives in `experiments/c12_null_axis_stability.py` / `experiments/c12_null_axis_stability.json`
(status `MODEL_SYNTHETIC_AXIS_STABILITY_REPORT_NOT_A_VALIDATION`, `no_verdict`: `REPORT_ONLY`).*

### The withdrawn claim

Two statements above are wrong and are withdrawn:

1. In **The spectrum contrast**: that "because the predicted covariance has condition number ≈ 4e14,
   the predicted near-null **eigenvector** is itself at the edge of float eigenvector accuracy".
2. In **Limits, stated plainly**: "The predicted near-null eigenvector sits in a 1e-18 gap and is used
   only for comparison."

Both say the predicted near-null *eigenvector* is numerically unusable. It is not. What is numerically
unusable is the predicted near-null *eigenvalue*. The two were conflated, and the conflation was
load-bearing: it was the only stated reason the 68° model-vs-empirical separation reported in this note
could be dismissed as float arithmetic rather than read as a discrepancy in the model.

The "1e-18 gap" figure is also quantitatively wrong. Condition numbers of the predicted covariance
across the 32 bins are `spectra.cov_predicted.cond` = min 76092702233870.39, median
120004422093596.88, max 161427361805089.1, so the ratio `lam_min / lam_max` = 1/cond lies between
6.19e-15 and 1.31e-14 — a gap near 1e-14, not 1e-18. (The median is also at
`/summary/cov_predicted_cond_median` = 120004422093596.88.)

### The measurement that settles it

Perturbation definition, `inputs.perturbation_definition`: `Sigma_perturbed = Sigma + delta * ||Sigma||_2 * E,
E symmetric with ||E||_2 = 1`; 8 draws per delta (`inputs.perturbation_draws_per_delta`), seed 20240117,
4000 trials, 32 bins.

The angle metric is `angle_metric.primary`: `theta_chord = 2*asin(||v1 -+ v2||/2), resolves to ~eps`.

Rotation of the near-null eigenvector at `delta = 1e-15`, pooled over bins (`chord_deg_pooled_median`):

| matrix | path | median (deg) | max (deg) |
|---|---|---|---|
| `cov_predicted` | `/perturbation_sweep/cov_predicted/1e-15/chord_deg_pooled_median` | 2.6227525799453625e-14 | 5.864653056920783e-14 (`/summary/chord_deg_pooled_max_at_delta_1e-15_cov_predicted`) |
| `cov_error` | `/perturbation_sweep/cov_error/1e-15/chord_deg_pooled_median` | 2.2935305976867488e-14 | 6.001058570880223e-14 (`/summary/chord_deg_pooled_max_at_delta_1e-15_cov_error`) |
| `empirical` | `/perturbation_sweep/empirical/1e-15/chord_deg_pooled_median` | 2.2935305976867488e-14 | 5.864653056920783e-14 (`/summary/chord_deg_pooled_max_at_delta_1e-15_empirical`) |

2.6e-14 deg is 4.6e-16 rad, i.e. about twice `epsilon_double` = 2.220446049250313e-16
(`/summary/epsilon_double`). That is not "accurate"; it is *resolved to the representation floor*. A
64° error would require the direction to be wrong by 1e15 times the perturbation response actually
measured.

The response is also linear in `delta`, not noise (`/summary/chord_deg_pooled_median_at_delta_<delta>_cov_predicted`):

| delta | median rotation (deg) | deg per unit delta |
|---|---|---|
| 1e-16 | 6.3611093629270335e-15 | 63.6 |
| 1e-14 | 2.611155975256817e-13 | 26.1 |
| 1e-12 | 2.619084988494126e-11 | 26.2 |
| 1e-06 | 2.6189619929666327e-05 | 26.2 |
| 1e-02 | 0.2626632553246998 | 26.3 |

Over eight decades the slope is constant at 26.2 deg per unit relative perturbation (~0.3% spread,
excluding the 1e-16 row where the perturbation itself is sub-eps and rounding dominates). A quantity
with a stable, finite, linear slope is resolved; a quantity at a noise floor is not.

### The second angle metric must not be used for this

`angle_metric.secondary` is `theta_acos = acos(|v1.v2|), floor sqrt(2 eps) = 1.207e-06 deg`;
`/summary/acos_floor_deg` = 1.2074182697257333e-06. The acos pooled median is **exactly 0.0** at every
delta ≤ 1e-8 for all three matrices (e.g. `acos_deg_pooled_median` = 0.0 and `acos_deg_pooled_max` =
1.2074182697257333e-06 in `/perturbation_sweep/cov_predicted/1e-15`), and first becomes nonzero only at
delta = 1e-06. As `angle_metric.why_both` puts it: "acos reports its own floor below sqrt(2 eps); a
sweep read through acos alone measures the metric, not the axis". Any statement sourced from acos that
the rotation is zero is an artifact of the metric. Use the chord number.

### Why the condition number does not reach the direction

For a symmetric matrix, a perturbation `dSigma` rotates an eigenvector by at most
`||dSigma||_2 / gap`. For these 2×2 matrices `gap = lam_max − lam_min`, and since
`lam_min/lam_max ≤ 1.31e-14` the gap *is* `lam_max` to fourteen digits. Substituting
`||dSigma||_2 = delta·||Sigma||_2` gives a bound of `delta·||Sigma||_2/lam_max` = O(delta), with no
condition-number factor in it. The measured slope, 26.2 deg = 0.457 rad per unit `delta`, sits just
under the `delta` coefficient of that bound — it obeys the bound rather than exceeding it, which is
what a resolved quantity looks like.

`cond` governs the *eigenvalues*: a perturbation moves `lam_min` by an amount set by `||dSigma||_2`, and
that amount is large compared with `lam_min` itself. That is the next subsection.

### What is genuinely unresolvable: the near-null eigenvalue

`spectra.<matrix>.lambda_min_over_eps_scale` — `lam_min` in units of `eps·||Sigma||_2`:

| matrix | median | min | max |
|---|---|---|---|
| `cov_predicted` | 37.53005782944278 | 27.898613822409118 | 59.18569711887368 |
| `cov_error` | 10.6849 | 10.3953 | 11.0052 |
| `empirical` | 1.13343e+13 | 1.01294e+13 | 1.23988e+13 |

`lam_min_rel_drift_median` at `delta = 1e-15`: 0.07498125989061329 (7.50%) for `cov_predicted`
(`/perturbation_sweep/cov_predicted/1e-15/lambda_min_rel_drift_median`, max 0.1702127659574468),
0.2376470588235294 (23.76%) for `cov_error`, 2.24747e-13 for `empirical`. At `delta = 1e-06` the
`cov_predicted` drift is 7.43324e+07.

So a perturbation that rotates the predicted near-null *direction* by 2.6e-14 deg changes the predicted
near-null *magnitude* by 7.5%, and the same perturbation changes `cov_error`'s near-null magnitude by
24%. The empirical matrix — the same statistic at 1.1e13 — drifts by 2e-13. The contrast is the whole
point: **direction resolved, magnitude not**.

### What this does to the numbers above

* **68.1176569735209 deg** — `axis_cross_angles.cov_predicted_vs_empirical.chord_deg.median` — is *not*
  numerical noise. Both axes entering it are determined to ~1e-14 deg, so the separation is fourteen
  orders of magnitude above the numerical resolution of either operand. It is a statement about the
  model's near-null direction, and it stands.
* **0.10349225906325801 deg** — `axis_cross_angles.cov_error_vs_empirical.chord_deg.median` — the
  declared systematic's near-null direction agrees with the empirical one to a tenth of a degree, while
  `cov_predicted` sits 68 deg away. The two matrices inside the model's own path are
  **68.01390981492953 deg** apart from each other
  (`axis_cross_angles.cov_predicted_vs_cov_error.chord_deg.median`). They are not interchangeable axes.
* **The residual in *Open question* is now traced.** The 1.7e-4 deg discrepancy between
  68.1176569735209 and 68.11749122403282 is
  `draw_cov_predicted_check.near_null_angle_between_the_two_builds_deg.median` =
  0.00016682956053280638 deg — the same digits as `axis_cross_angles.recorded_vs_cov_predicted.chord_deg.median`
  = 0.00016682956053280638. The two code paths build `cov_predicted` by different routes:
  `draw_cov_predicted_check.matrices_bitwise_equal` = false, `max_rel_dev_elementwise` =
  0.0048576215724893445, and the two builds' near-null axes differ by 1.67e-4 deg. The residual is a
  two-build deviation, **not** evidence that the two code paths compare different matrices.
  `axis_cross_angles.recorded_vs_cov_error.chord_deg.median` = 68.01374406544147 confirms the recorded
  axis is not `cov_error`'s.
* **What the 68° in *Open question* is a statement about**: both. A 2×2 orthogonal frame is fixed by one
  angle, so the strong-vs-strong and near-null-vs-near-null comparisons of `cov_predicted` against the
  empirical matrix are one geometric quantity computed twice — and the quantity is real.

### What does not change

Nothing downstream moves, and this correction moves no verdict. The status line at the top of this note
still holds: `NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE` still fails and is left failing, and
`request_validation_verdict` is still never passed. `null_mean_displacement` =
0.01778550148922898 (`experiments/c12_nonlinear.json` `/aggregate/null_mean_displacement`) is still
computed exactly as pre-registered, on exactly the axis pre-registered. What changes is only the
*description* of whether that axis is numerically readable. It is. Whether it is the *right* axis is a
different question — the statistic axes on `cov_predicted`'s near-null, and `cov_predicted`'s near-null
is the one that disagrees with the empirical one by 68 deg while `cov_error`'s agrees to 0.1 deg. That
question is taken up in `docs/design/c12_null_statistic_decision.md`.

