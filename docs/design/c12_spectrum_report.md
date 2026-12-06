# C12 spectrum report — what the declared covariance's near-null looks like, and what the third-order map does there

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
