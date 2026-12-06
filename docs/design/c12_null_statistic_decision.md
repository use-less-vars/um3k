# C12 near-null displacement statistic — pre-registration, what is and is not resolvable, and the decision to keep it

**Status: MODEL/SYNTHETIC, DECISION RECORD, REPORT ONLY.** Nothing here is a validation or a gate
result. This record moves no verdict; it decides what a pre-registered statistic may and may not be
quoted as meaning. The only number it defends is already in
`experiments/c12_nonlinear.json`, and it is defended as *pre-registered*, not as *calibrated*.

Subject: the statistic reported at `experiments/c12_nonlinear.json` `/aggregate/null_mean_displacement`
= **0.01778550148922898**, also at `/headline/null_mean_displacement` and
`/verdicts/OUT_OF_SCOPE_NONLINEAR/mean_displacement`.

## a) What was pre-registered, and on what axis

The script is `experiments/c12_nonlinear.py`; its own docstring carries the pre-registration, and says
so at line 15: `SPEC (kept here so it survives; this docstring is the pre-registration)`. Constants are
under the comment `# This script's own pre-registered constants.` (`:115`): `NL_TRIALS = 4000` (`:116`),
`NL_SEED = 20240117` (`:117`). The JSON records `n_trials` = 4000, `seed` = 20240117.

The axis. `_directions` (`:304-307`) is an explicit eigen-decomposition of the first-order 2×2 per bin,
returning ascending eigenvalues and vectors (`w, v = np.linalg.eigh(cov_predicted)`); in `_aggregate`
(`:321-325`) the near-null axis is taken as

```
w, v      = _directions(cov_predicted)
lam_max   = w[:, 1]
lam_min   = w[:, 0]
u_max     = v[:, :, 1]
u_min     = v[:, :, 0]
```

`_project` (`:310-312`) is `np.einsum("tni,ni->tn", errors, vectors)` — `e . u` per (trial, bin). The
projection is `:331  e_null = _project(errors, u_min)`.

The scope. `:366  null_in_scope = lam_min > LAMBDA_RATIO_FLOOR * lam_max`, with
`LAMBDA_RATIO_FLOOR = 1.0e-6` (`:119`). On this fixture every bin is out of scope:
`/aggregate/null_in_scope_bins` = 0 and `/aggregate/null_out_of_scope_bins` = 32. The statistic is
therefore the whole fixture, not a subsample of it.

The statistic. `:377  null_disp = np.abs(e_null[:, ~null_in_scope])` and
`:405  "null_mean_displacement": float(null_disp.mean()) if null_disp.size else math.nan,` — the mean
of `|e . u_min|` over all (trial, out-of-scope bin). 4000 trials × 32 bins, no clipping, no eigenvalue
floor, no tuning.

Which matrix supplies the axis — verified, not assumed. The pre-registration says *first-order
covariance*; the code passes `cov_predicted`. That the axis actually used is `cov_predicted`'s near-null
and not something else is established by measurement, not by reading: in
`experiments/c12_null_axis_stability.json`, `axis_cross_angles.recorded_vs_cov_predicted.chord_deg.median`
= 0.00016682956053280638 deg, while `axis_cross_angles.recorded_vs_cov_error.chord_deg.median` =
68.01374406544147 deg and `axis_cross_angles.recorded_vs_empirical.chord_deg.median` =
68.11749122403282 deg. The recorded null axis is `cov_predicted`'s, up to the two-build deviation of
1.67e-4 deg identified in `draw_cov_predicted_check` (`near_null_angle_between_the_two_builds_deg.median`
= 0.00016682956053280638, `matrices_bitwise_equal` = false, `max_rel_dev_elementwise` =
0.0048576215724893445).

The pre-registered value stands at 0.01778550148922898. Nothing in this record changes it and nothing in
this record changes the code that produces it.

## b) What was learned afterwards

Five measurements, all from `experiments/c12_null_axis_stability.json` and
`experiments/c12_spectrum_report.json`. These are the *later* analysis; section (a) is what was
pre-registered, and the distinction is the point of this record.

1. **The declared model holds two different near-null directions, 68 deg apart.**
   `axis_cross_angles.cov_predicted_vs_cov_error.chord_deg.median` = 68.01390981492953.
   One of them (`cov_error`) agrees with the empirical near-null to
   `axis_cross_angles.cov_error_vs_empirical.chord_deg.median` = 0.10349225906325801 deg; the other
   (`cov_predicted`) does not: `axis_cross_angles.cov_predicted_vs_empirical.chord_deg.median` =
   68.1176569735209 deg. The statistic projects on the second one.

2. **The near-null direction is numerically resolvable.** Pooled median chord rotation of the near-null
   eigenvector under a `delta = 1e-15` relative perturbation:
   `/perturbation_sweep/cov_predicted/1e-15/chord_deg_pooled_median` = 2.6227525799453625e-14 deg
   (`cov_error` 2.2935305976867488e-14; `empirical` 2.2935305976867488e-14). It is linear in `delta`
   across eight decades (`/summary/chord_deg_pooled_median_at_delta_1e-12_cov_predicted` =
   2.619084988494126e-11; `..._1e-06_...` = 2.6189619929666327e-05; `..._1e-02_...` =
   0.2626632553246998), a constant 26.2 deg per unit relative perturbation (~0.3% spread). 68 deg is
   fourteen orders above that resolution, so item 1 is a real disagreement in the model, not float
   noise. (`angle_metric.why_both`: the `acos` metric floors at `/summary/acos_floor_deg` =
   1.2074182697257333e-06 deg and must not be used for this; its pooled median is exactly 0.0 at every
   delta ≤ 1e-8.)

3. **The near-null eigenvalue is not resolvable, and it is the denominator of the companion ratio.**
   `spectra.cov_predicted.lambda_min_over_eps_scale` median 37.53005782944278 [27.898613822409118,
   59.18569711887368]; `spectra.cov_error...` median 10.6849 [10.3953, 11.0052];
   `spectra.empirical...` median 1.13343e+13. Under `delta = 1e-15`,
   `/perturbation_sweep/cov_predicted/1e-15/lambda_min_rel_drift_median` = 0.07498125989061329 (7.50%),
   `cov_error` 0.2376470588235294 (23.76%), `empirical` 2.24747e-13. A perturbation that moves the
   direction by 2.6e-14 deg moves the magnitude by 7.5% (24% for `cov_error`) — direction resolved,
   magnitude not.

4. **The companion variance ratio is 3.6e14× the first-order prediction of unity.** `:340
   ratio_null_bins = np.mean(e_null ** 2, axis=0) / lam_min`; `:346` takes the per-bin median, and
   `:580` emits it as `"ratio_null_pooled": agg["ratio_null"]` =
   `/aggregate/ratio_null_pooled` = 361140602776215.1. Note two things a reader of the JSON needs: the
   key name says *pooled* but the value is the per-bin median (`/aggregate/ratio_statistic` =
   `PER_BIN_MEDIAN_OVER_BINS`), and its denominator is `lam_min` — item 3's unresolvable quantity.
   The first-order prediction of this ratio is exactly 1 (`:466`, printed "first-order prediction is
   exactly 1").

5. **The displacement magnitude itself departs from an exact model prediction of zero.** `:407
   "null_first_order_prediction": 0.0`, hard-coded, printed at `:506` as "(exactly zero)"; the measured
   mean is 0.01778550148922898 and the max is `/aggregate/null_max_displacement` = 0.08558503544659221.
   Compared with the same measurement taken along the *empirical* near-null axis, it is 25.7× larger:
   `/summary/pooled_measured_displacement_empirical_null` = 0.0006925416526618492 versus
   `/summary/pooled_measured_displacement_recorded_by_nl` = 0.01778550148922898 in
   `experiments/c12_spectrum_report.json` (ratio 25.681489944855628).

**Correction of the earlier correction.** An earlier reading of item 2 — that `cov_predicted`'s
near-null direction "cannot be read off" because `cond ≈ 4e14` — is withdrawn; it is corrected in
`docs/design/c12_spectrum_report.md`, appended section *Correction (added later): the near-null
DIRECTION is resolvable*. Exactly one thing was wrong there: the eigenvector was confused with the
eigenvalue. Item 1 depends on the direction being readable, and it is.

## c) The three claims, kept separate

These three are routinely run together. They have different truth values, and only the third is about
arithmetic.

**(i) "The magnitude is a calibrated prediction of the model's near-null mode." — NOT SUPPORTED, in
either direction.**
The model's statements about its own near-null magnitude are: displacement exactly `0.0` (`:407`), and
variance ratio exactly `1` (`:466`). The measurement is 0.01778550148922898 against the first, and
3.611406027762151e14 against the second. The first is a structural zero, so any nonzero measurement
"succeeds" against it and none can be calibrated by it. The second is enormous, but its denominator
`lam_min` carries a measured 7.50% (`cov_predicted`) / 23.76% (`cov_error`) relative drift at
`1e-15` and sits at only 37.53 / 10.68 `eps·||Sigma||_2` — so the ratio is not a number to quote to
digits, even though its order of magnitude survives the denominator's uncertainty by fourteen decades.
The honest formulation: **the statistic's magnitude is a measurement, and it is not a calibration of the
model's near-null magnitude.**

**(ii) "The statistic measures displacement along the near-null direction." — TRUE OF
`cov_predicted`, FALSE OF THE EMPIRICAL ONE.**
It projects on `cov_predicted`'s near-null (verified in (a)) and that axis is
68.1176569735209 deg from the empirical near-null. Had the same statistic been taken along
`cov_error`'s near-null it would be 0.10349225906325801 deg from the empirical one. So the statistic as
implemented measures a real displacement along a direction that is *not* the null direction of the data,
in a model that contains the direction that is.

**(iii) "So the axis must be numerically meaningless." — FALSE.**
2.6227525799453625e-14 deg at `delta = 1e-15`, linear, stable. The direction is resolved; the
disagreement in (ii) is a model discrepancy and must be read as one. This is the claim that makes (ii)
matter: if the axis were noise, (ii) would be an artifact; it is not noise.

Taken together, (i)–(iii) say something specific and uncomfortable: the statistic is *computable*,
*stable*, *pre-registered*, and it *uses the one of the model's two matrices whose near-null direction
is 68 deg away from the data's*. Nothing about that is numerically wrong. It is a choice made in code
that the record has to name.

## d) Decision

**The statistic is kept, unchanged. No code change, no re-computation, no re-labelling of the stored
value.** Reasons, in order of weight:

* It is pre-registered, and the pre-registration is the thing that gives it any standing. Editing the
  axis after seeing that it lands 68 deg from the empirical null would be the single most damaging move
  available here — it would convert a pre-registered measurement into a tuned one, and the 25.7×
  separation in item 5 would become unfalsifiable rather than informative.
* The value is correct as computed. `experiments/c12_nonlinear.json` already marks its status:
  `/verdicts/OUT_OF_SCOPE_NONLINEAR/quoted` = **false**, with the reason "the complement of
  lambda > 1e-6*lambda_max is where the first-order covariance has no predictive content; only the
  measured displacement magnitude is reported there". The record already declines to call it a
  prediction; this document agrees and makes the reason explicit.
* Changing the axis would silently move a number that other records quote. Item 5's 25.7× is a finding
  about the fixture; a re-axed statistic would erase it.

**Mandatory interpretation note.** Wherever 0.01778550148922898 is quoted, this text goes with it:

> Near-null mean displacement = 0.01778550148922898 (`experiments/c12_nonlinear.json`
> `/aggregate/null_mean_displacement`), pre-registered in `experiments/c12_nonlinear.py` (docstring
> `:15`) and computed exactly as pre-registered, without clipping, floor or tuning. It is the mean
> `|e . u_min|` over 4000 trials × 32 bins, with `u_min` = the near-null eigenvector of the
> **first-order `cov_predicted`**, all 32 bins out of scope (`/aggregate/null_in_scope_bins` = 0).
> It is a **measurement**, not a calibration: the first-order prediction at that location is exactly
> zero, and the model's own near-null direction is 68.1176569735209 deg from the empirical one
> (`experiments/c12_null_axis_stability.json`
> `axis_cross_angles.cov_predicted_vs_empirical.chord_deg.median`), while the model's other near-null
> direction (`cov_error`) is 0.10349225906325801 deg from it. The axis is numerically resolved
> (2.6227525799453625e-14 deg median rotation at `delta = 1e-15`); the near-null *eigenvalue* is not
> (7.50% drift at `delta = 1e-15`, 37.53 `eps·||Sigma||_2`). Do not quote this number as a prediction
> of the model's near-null mode, and do not quote it without the axis it was taken along.

**Permitted, if and only if relabelled.** A second statistic may be computed along the *empirical*
near-null axis — `mean |e . u_emp_min|` over the same (trial, bin) set, whose value already exists as
`/summary/pooled_measured_displacement_empirical_null` = 0.0006925416526618492 in
`experiments/c12_spectrum_report.json`. It carries the label **EXPLORATORY / POST-HOC, dated
2026-12-06** in any use, because it was chosen after seeing that the pre-registered axis lands 68 deg
from the empirical null. It is **not comparable** to 0.01778550148922898 as a like-for-like number: the
two differ by 25.7× precisely *because* the axes differ, so quoting the pair as "the statistic, before
and after" misrepresents what changed. It may be reported as a separate, post-hoc measurement and
nothing else.

**Rationale.** The value of keeping a known-mis-axed pre-registered statistic is that it keeps the
mis-axing visible. If it is deleted or re-axed, the 68 deg separation in item 1 becomes a note in a
stability report rather than a discrepancy attached to a number that the project quotes. If it is kept
with the interpretation note, every future reader of 0.01778550148922898 is told, in the same breath,
which matrix supplies its axis and that the other matrix in the same production path disagrees with the
data by a tenth of a degree while this one disagrees by 68.

## e) Admissibility criterion for near-null statistics in this project

Recorded as a criterion for *future* work. It is **not** applied retroactively: this record does not
re-open `experiments/c12_nonlinear.py`, does not change any stored number, and does not convert a past
omission into a past violation.

The criterion first proposed — "the eigenvector is stable under backward perturbation, therefore the
statistic is admissible" — **passed for every matrix here, including the one that is mis-specified**:
2.6227525799453625e-14 deg for `cov_predicted`, 2.2935305976867488e-14 for `cov_error`, 2.29e-14 for
`empirical`, all at `delta = 1e-15`. A test that every candidate passes discriminates nothing and is
**rejected** as an admissibility criterion. It is still a useful *sanity* check; it is not a gate.

The criterion that survives, in two parts — both must hold:

1. **Magnitude claims require a resolvable eigenvalue.** A near-null statistic may support a magnitude
   claim only if the near-null eigenvalue it divides by or compares to satisfies
   `lam_min > k · eps · ||Sigma||_2`, with `k` chosen before the measurement is looked at. The measured
   evidence for where that line lies on this fixture is
   `spectra.cov_predicted.lambda_min_over_eps_scale` = 37.53 [27.90, 59.19],
   `spectra.cov_error...` = 10.68 [10.40, 11.01], `spectra.empirical...` = 1.13e13, together with the
   `delta = 1e-15` drifts of 7.50% / 23.76% / 2.25e-13. Any `k` at or below ~10 admits `cov_error`'s
   eigenvalue as resolvable; a `k` of ~40 would not. This record declines to fix `k`, because fixing it
   here would be choosing a threshold after seeing the answer. It records the ranges and the drifts as
   the evidence a future choice has to be argued from.
2. **The record must name which matrix supplies the axis, and why.** Not "the first-order covariance",
   not "the covariance". The model in this production path holds at least two near-null directions
   (`cov_predicted` and `cov_error`), they are 68.01390981492953 deg apart
   (`axis_cross_angles.cov_predicted_vs_cov_error.chord_deg.median`), and only one of them is within
   0.1 deg of the data's. A statistic whose documentation does not say which matrix it projects on
   cannot be interpreted at all, regardless of how stable it is. An axis chosen for convenience, with
   the other candidate 68 deg away and known to agree with the data, is a mis-specification and must be
   labelled as one at the point of quoting.

Part 2 is the one that would have caught this statistic before it was run. Part 1 is the one that would
have caught the companion ratio.

## f) What this record does not do

* It does not change `experiments/c12_nonlinear.py`, its JSON, or any number in it.
* It does not move any verdict. `NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE` remains **false**
  (`experiments/c12_nonlinear.json` `/verdicts/NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE`), and
  `request_validation_verdict` is not passed by anything here.
* It does not validate the model, the fixture, or the physics. `experiments/c12_null_axis_stability.json`
  carries `status` = `MODEL_SYNTHETIC_AXIS_STABILITY_REPORT_NOT_A_VALIDATION` and `no_verdict` =
  `REPORT_ONLY` for exactly this reason; one seed (20240117), one fixture, 32 bins, 4000 trials, 8
  perturbation draws per delta, all of it synthetic.
* It does not decide whether `cov_predicted`'s near-null direction *should* be 68 deg from the data's.
  It records that it is, that the direction is numerically resolved to ~1e-14 deg, and that the model's
  other matrix is not. Diagnosing which of the two the model "means" is not done here.
* It does not propagate the per-bin sampling error of a 2×2 empirical covariance at N = 4000, which both
  the 68.1176569735209 and 0.10349225906325801 figures carry and neither this record nor the stability
  report removes.
* It does not fix `k` in criterion (e.1), and it does not re-litigate any earlier record on the strength
  of criterion (e.2).
