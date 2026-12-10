# P1 spatial-2beta run — verdict: VOID (frozen instrument failed its own reproduction gate)

The analysis was pre-registered and frozen at commit 2f11c37 (spec sha256 `1d65ba3a4f3caf29154963510df03cb44e4830a8d4a43a286aae791ca8e0e10d`, estimator sha256 `38e1dbcfca2e20a7836e4815ef35d199908a8b360f23ce3b65a930bee6428506`). The run executed and produced numbers. Section 13 of the specification voids the run, and section 17 forbids quoting any number from it. NO PHYSICS RESULT IS REPORTED HERE AND NONE MAY BE QUOTED FROM THIS RUN.

## Voiding reasons

1. **Section 13 bin gate.** Required: reproduce c6 §4.6's near `2.97e-2` and far `2.4e-4` within a factor 1.5. Measured bins mean |u|: `1.9267090763883559`, `1.908853601030773`, `1.9049739116381765`, `1.9042969414415616` — flat at ~1.9 across the whole 108 mm record, i.e. off from c6 by a factor ~64 near and ~7900 far. Verdict: VOID, because the pipeline is wrong, not the physics.

2. **Degenerate fit.** `kappa_hat = 20.000007528186824` on the PRIMARY and `20.000007528186824` on the coarse capture — identical to ten significant figures, and equal to the lower edge of the frozen 60-point log grid `[20, 2000]`. The evanescent basis is pinned at its boundary, so `gamma_abs` is a boundary solution and not a measurement of anything.

3. **Amplitude not determined.** PRIMARY `gamma_abs = 0.0014147132672460755` with `sigma_gamma = 0.034590793415792166`, i.e. the formal uncertainty is ~24x the value. The margin to the bar `T_RELEVANCE = 1.426e-3` is 0.8 percent, which is nine orders of magnitude below the noise on the quantity being compared to it.

4. **Required gates did not execute.** Section 15's gates 1, 3 and 5 have no PASS line in the record; `selftest_numbers` is emitted as `{}`. Section 16's `reproduction_gate` and `discrepancy_recompute` objects were not emitted at all, the latter meaning the section 12 `MUST print` requirement for `ppm_vs_far` / `ppm_vs_whole` is unfulfilled.

## What was never in question

The far-window fit DID reproduce c6 §3.6 exactly (`beta_far = 129.6255922383317` vs required `129.625592238`; `alpha_far = 0.746013240592649` vs required `0.746013241`; window indices 256..405 as frozen). So the capture, the axis derivation and the far-window model are not the suspect. The suspect is the residual definition and the near-port fit.

## The two near-miss numbers, explicitly disowned

`b_outcome = B_DETECTED_BUT_INSUFFICIENT` at `gamma_abs = 1.4147e-03` against a bar of `1.4260e-03`, and the coarse capture's `B_FAILS_REFLECTION_REOPENED` at `9.039272e-02`. The first is a boundary solution 0.8 percent under a threshold; the second is on a robustness capture which section 5 says is descriptive only and may never carry a verdict. Neither may be cited in c6, in a successor pre-registration, or anywhere else as evidence for or against reflections.

## Status of the medium capture

`load_capture: study_v_stations has shape (811,), expected (406,) - refusing to analyse.`

Recorded exactly as section 13 pre-declares: this is not a physics result, not a negative finding, and requires no amendment.

## Next step

A dated AMENDMENT under section 17 that (a) corrects the mismatch between the specification's section 13 bins and the quantity the estimator actually computes, and (b) fixes or justifies the kappa boundary behaviour, after which the run is repeated once. The void outcome of this run stands as recorded regardless of what the amendment concludes.
