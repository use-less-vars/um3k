# c9 - lateral clearance (box width) sweep: pulse far-window results

## What was measured

The pulse-reflection run (`tools/host/pulse-reflection/run_pulse.py`, driven by
`tools/host/c9/run_c9_variant.sh`) with only the lateral clean-cell count
`n_clean` varied. Boxes:

- frozen `440x60x33` - `n_clean` 18, `n_pml` 6
- xpad40 `480x60x33` - `n_clean` 18, x extended
- pml12 `446x72x33` - `n_pml` 12, `n_clean` 18 (a TWO-VARIABLE test, port plane
  moved `ix_port` 7 -> 13)
- nc30 `440x84x33` - `n_clean` 30
- nc45 `440x114x33` - `n_clean` 45
- nc60 `440x144x33` - `n_clean` 60

`n_pml` stays 6 except in pml12. Cell size `2.6666666666666667e-04` m in every
box. `study_f0` = `6146493477.532686` Hz. Free-space light line
`beta0 = omega/c = 128.8210` rad/m.

## The estimator

`tools/host/c9/far_window.py` fits `exp(-i*beta*x)*exp(-alpha*x)` to the
recorded station voltages over the last 150 stations (station idx `256..405` = x
cells `274..423` = x `73.066667..112.800000` mm), which is the identical
physical window in all six boxes. It uses the npz's own station axis (cells
`18..423`, contiguous, proved from `emfit/studies.py:3384-3386` plus
`run_pulse.py:1050`) rather than the full-record fit, so it is not contaminated
by the near-port or the absorber face. `eps_eff = (beta*c/omega)^2` by
definition, so `eps_eff = 1` is exactly the light line.

## Results

| box | ny | n_clean (clearance) | beta_far (rad/m) | alpha_far (1/m) | Q | eps_eff(far) | excess over 1 |
|---|---|---|---|---|---|---|---|
| frozen 440x60x33 | 60 | 18 | 129.625592238 | 0.746013241 | 86.88 | 1.012530994 | +1.2531e-2 |
| xpad40 480x60x33 | 60 | 18 | 129.619952902 | 0.756948741 | 85.62 | 1.012442896 | +1.2443e-2 |
| pml12 446x72x33 (2-var) | 72 | 18 | 129.419217912 | 0.677666397 | 95.49 | 1.009309500 | +9.3095e-3 |
| nc30 440x84x33 | 84 | 30 | 128.935256120 | 0.074216421 | 868.64 | 1.001775010 | +1.7750e-3 |
| nc45 440x114x33 | 114 | 45 | 128.915713316 | -0.002069299 | see note | 1.001471353 | +1.4714e-3 |
| nc60 440x144x33 | 144 | 60 | 128.971639572 | 0.029098766 | 2216.10 | 1.002340459 | +2.3405e-3 |

`beta_far` minus the same file's own global `study_beta`, in percent: frozen
-0.139586, xpad40 -0.143264, pml12 -0.168099, nc30 -0.166748, nc45 -0.155566,
nc60 -0.100660.

`beta0 = 128.8210` rad/m. Expressed against `beta0`: frozen is 0.6245 % above
the light line, nc30 0.0887 %, nc45 0.0735 %, nc60 0.1169 %.

Fit quality: rms phase residual 0.0022 to 0.0102 degrees; rms log|v| residual
4.4e-05 to 2.4e-04. Formal standard errors: `beta_far` se 2.76e-04 to
1.27e-03 rad/m; `alpha_far` se 3.17e-04 to 1.71e-03 1/m.

NOTE on nc45 Q: `alpha_far`(nc45) is negative (-0.002069299 1/m, se 8.645e-04,
i.e. 2.4 sigma below zero), so `Q = beta/(2*alpha)` is meaningless for that row
(-31149.6). Read nc45 as alpha consistent with zero, not as a negative
attenuation constant.

## What this closes

- The frozen box's `eps_eff` excess of +1.25e-2 is dominated by a
  lateral-boundary effect, not by the physics of the strip. Whole-box global
  `study` scalars overstate the anomaly in exactly the same direction and by the
  same order.
- That lateral effect saturates between `n_clean` 18 and 30. The step 18 -> 30
  removes ~86 % of the `eps_eff` excess (1.2531e-2 -> 1.7750e-3) and ~90 % of
  `alpha_far` (0.746 -> 0.0742 1/m).
- Going further 30 -> 45 -> 60 does NOT deliver a further monotone reduction.
  The three points `n_clean` 30/45/60 sit in the band 1.47e-3 to 2.34e-3 in
  `eps_eff` excess with non-monotone alpha (-0.00207, +0.0291, +0.0742
  order-by-`n_clean`: 0.0742, -0.00207, +0.0291). The scatter among them
  (~0.9e-3 in `eps_eff`) is comparable to their own size.
- Therefore widening the box is not a route to the remaining ~1.5e-3.
  `n_clean` 30 is already at the asymptote for this quantity; nc45 and nc60 buy
  no measurable improvement at 1.9x and 2.4x the cell count.
- The earlier xpad40 hypothesis (extending the box in x past the last station)
  is eliminated: 51 clean cells instead of 11 past the last station moves
  `eps_eff` by 0.7 % of the anomaly.
- The remaining excess of ~1.5e-3 and the remaining alpha of order 0.03 1/m are
  NOT produced by the lateral-absorber mechanism we identified, because that
  mechanism is fully exhausted by `n_clean` 30. Their cause (real structure
  dispersion from the finite-thickness strip / wall loading, versus another
  numerical effect) is an open question and is a theory question, not a sweeping
  question.

## Cost

nc45 full solve 363.5 s, nc60 full solve 500.8 s, both on the operator host,
single batch run of 932 s covering all 10 artefacts with exit 0. All six npz
reported VALID.

## NOT concluded here - explicitly out of scope

No Z0 is quoted. No comparison against E3. No choice between E1 and E2. beta is
NOT declared validated. 1.475e-03 is NOT reported as a measured |Gamma|. The
frozen box is neither certified nor condemned. eps_eff(far) ~ 1.0018 is NOT
asserted to be the physical answer. No functional form (exponential vs power law
in clearance) is fitted or claimed from three points.

Every number above was produced by `tools/host/c9/far_window.py` on 2026-12-09
from artefacts under `tools/host/c9/out/`. Regenerate with:
`python3 tools/host/c9/far_window.py <npz paths>`.
