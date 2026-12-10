P1 - spatial 2beta residual test: VERDICT (estimator v2.1, amended re-run)

    check_id: P1-spatial-2beta
    check_version: v2.1
    recorded: 2026-12-10 (run timestamp 2026-12-10T03:11:08Z)
    branch: sparams/one-port-contract

This file is the results document for the amended P1 run. It pairs with the
frozen pre-registration `docs/analysis/p1_spatial_2beta_prereg.md` (sections 1-19,
frozen at commit 2f11c37) and with the dated AMENDMENT appended to that document
on 2026-12-10 (that document, line 332 onward). It is not a restatement of the
pre-registration and it does not replace it.

All field names below are quoted exactly as the estimator emits them in its
receipt, so that every number here can be found mechanically in
`evidence/p1_spatial_2beta_v2/receipt.json`.

## 0. Standing - read this before any number

- The first P1 run was VOIDED. Its record is `evidence/p1_spatial_2beta/`,
  committed as c689e4a. That record is unchanged and is NOT withdrawn; it
  remains the record of what that run produced.
- This file records a different run, of a corrected estimator version, on the
  same capture with the same frozen flags and the same decision rules.
- Nothing here re-opens, re-interprets or supersedes the void record, and no
  number from the void record may be quoted as a result.
- Estimator: `tools/host/c9/spatial_2beta.py`
  sha256 58e398b884ecbe04bba23f043cc3f2a28d8cb4a1c2a092459ab12b70581d716a,
  71,294 B, 1,430 lines.
- Input: `tools/host/c9/out/pulse_pml_capture.npz`
  sha256 0181496b2dff443c33cd881d5d6e7101d67720659cfdb4bfa078094818121880.
- Canonical command, reproduced verbatim in the receipt field `command`:

      python3 tools/host/c9/spatial_2beta.py --selftest --run tools/host/c9/out/pulse_pml_capture.npz --sha256 0181496b2dff443c33cd881d5d6e7101d67720659cfdb4bfa078094818121880 --sensitivity-floor 9.087335e-6 --sigma-far 2.4e-4 --a-near 3.0e-2 --kappa-noise 200.0 --n-draws 1000

## 1. Why the first run was void

The residual is a fractional residual, |u| = |v/model - 1|. The estimator fits
the far window with the unwrapped phase line phi(x) = a_f + b_f*x and takes
phi0 = a_f as the phase intercept of the model. The code dropped phi0 when it
built the model used for the division, so the residual it computed was

    u = exp(+1j*phi0)*(1+eps) - 1        i.e.    |u| = 2*|sin(phi0/2)| + O(eps)

that is: a number that does not depend on x at all. On the real capture
phi0 = 8.803630032 rad, and 2*|sin(phi0/2)| = 1.904317. The observed far-window
|u| was flat at 1.904317. The amplitudes were never wrong - |v/model| = 1.0008
and angle(v/model) was constant at 2.5205 rad across the window - which is why
the fabricated flat residual was read, at the time, as a model failure rather
than as a code failure.

The selftests could not see this: the synthetic field they residualise has
phi0 = 0 by construction, so the dropped term was identically zero in every
synthetic case. The defect was in the code, not in the section-13 gate text.

## 2. What the amendment changed

Seven defects are enumerated and dated in the pre-registration's AMENDMENT
(sections A.2 to A.7): the dropped phase intercept; an inverted decay-length
sign; gate 5 not gating the new boundary selftest; four missing section-16
receipt fields; section 13's bin condition hand-ruled instead of machine-ruled;
section-15 gates printed against non-primary captures; and kappa boundary
saturation not flagged.

No frozen parameter moved (A.9). The selftest floors came out BIT-IDENTICAL to
the frozen values - LEAKAGE_FLOOR_JOINT_PPM = 9.526860e-01 and
SENSITIVITY_FLOOR_PPM = 9.087335e+00 - so the freezing authority of the original
run is unaffected and no re-freeze was required.

Selftest gates S0, S2a, S2b, S4, S5, S6 and S6b all PASS (receipt field
`selftest_numbers`). S6b is the new gated selftest for the kappa-boundary case:
it pins kappa at the grid edge and requires the estimator to return
B_INCONCLUSIVE with gamma_abs_boundary_only, which it does.

## 3. Pipeline verification - the load-bearing number

The concern with any re-run is that it might be measuring something other than
what c6 measured. That is checked directly, like for like: the far-window RMS of
|u| over the same 150 stations (256..405), from the same fit.

    far_window_rms_abs_u  = 2.447534722391883e-04
    c6 section 3.6        = 2.446e-04
    far_window_rms_ratio  = 0.9993729517388079        (0.06 %)

Two routes to the same statistic agree to 0.06 %. This is the number that
certifies the estimator evaluates the quantity c6 evaluates. It is a diagnostic
field (`far_window_rms_diagnostic_only: true`) and is not a gate.

## 4. Section 13's bin condition - passed, and what "passed" is worth

The frozen section 13 requires that the residual's magnitude in the near bin and
in the far bin reproduce the c6 reference figures to within a factor band of 1.5.
This is now machine-checked (`bin_reproduction` in the receipt), with the
criterion, the references and the bin-to-reference mapping copied verbatim from
section 13 and from the void record c689e4a - the mapping was NOT chosen after
seeing the numbers.

    near_ref 2.97e-2   near_bin_mean_abs_u 2.5348500979138565e-02  near_ratio 1.1716669172840892
    far_ref  2.4e-4    far_bin_mean_abs_u  1.6909848263434448e-04  far_ratio  1.419291268975912
    band_factor 1.5    near_ok true   far_ok true   ok true

The far bin is inside the band by 5.4 %. That is a thin margin and it is
reported as such, not as a comfortable pass.

DISCLOSED: the references are c6 residual-RMS figures (2.97e-2 over the whole
record, 406 stations; 2.4e-4 over the far window, 150 stations) while the bins
are mean|u| over different station sets. The comparison is therefore a factor
band over partly UNLIKE statistics, and a pass on it is weak evidence. The
like-for-like check in section 3 above is the check that actually certifies the
pipeline. Section 13's letter was satisfied; its intent is served by section 3,
not by section 4.

## 5. Result (a) - the residual is concentrated at the port: A_HOLDS

    q_ratio = 149.90377550549468        Q_HOLD = 10.0        Q_FAIL = 3.0

Bin means of |u| across 4.8 mm .. 112.8 mm:

    bin 0.0048..0.025  m   n=76    mean 2.5348500979138565e-02
    bin 0.025..0.05    m   n=94    mean 4.826509662077442e-03
    bin 0.05..0.075    m   n=94    mean 6.731535502561815e-04
    bin 0.075..0.1128  m   n=141   mean 1.6909848263434448e-04

Four decades of monotone decay away from the port. (The void run's corresponding
far-window figure was flat at 1.904 - see section 1.)

Result (a) is A_HOLDS, returned by the frozen decision procedure without a
tie-break.

## 6. Result (b) - a line is there, it is not big enough: B_DETECTED_BUT_INSUFFICIENT

    gamma_abs          3.421743753572897e-04        (= Gamma+)
    sigma_gamma        5.7395034068709613e-05       (~5.96 sigma)
    p                  0.000999000999000999         (= null resolution floor, 1/1001)
    p99_null           1.500362e-04
    null_median        5.204411895218745e-05
    n_draws 1000        null_seed 20261
    gamma_neg          1.9400680386591354e-04
    kappa_hat          80.70274180764721 1/m
    kappa_at_boundary  false
    kappa_bracket      [75.38781950776725, 88.12472855547146]
    rms_resid_joint    1.140366182179786e-03
    rms_resid_one_term 8.63409163219434e-03
    decay_length_m     1.3078923730030282e-02

Reading, in the order the frozen decision rule reads it:

- The line is DETECTED. p is at the resolution floor of a 1000-draw null, and the
  null's own 99th percentile is 1.500362e-04, i.e. the observed 3.42e-04 is more
  than twice the null's 99th percentile. This is not a marginal detection.
- kappa is INTERIOR: the profile is bracketed at [75.38781950776725,
  88.12472855547146] and kappa_at_boundary is false. This is materially different
  from the void run, where kappa pinned at 20.000007528186824 and the amplitude
  was therefore undetermined. Here the amplitude IS determined. That is why this
  run's outcome string means something and the void run's did not.
- The amplitude is too small to be the explanation. Gamma+ = 3.421743753572897e-04
  sits 4.17x below T_RELEVANCE = 1.426e-03. The whole-record versus far-window
  discrepancy that motivates the test recomputes to ppm_vs_far 1397.807809832566
  ppm (beta_whole 129.80678390351662, beta_far 129.6255922383317; ppm_vs_whole
  1395.856670477166). A line of order 342 ppm is not the carrier of a 1398 ppm
  discrepancy. Hence INSUFFICIENT - not "absent", and not "the answer".

b_outcome as emitted: B_DETECTED_BUT_INSUFFICIENT. b_bound: null.

b_reason, verbatim: "Gamma+ 3.421744e-04 < T_RELEVANCE 1.426000e-03 but p 0.0010 < P_CUT 0.01: a line IS detected against the noise-only null, just below the relevance threshold. Gamma+ 3.421744e-04, sigma_gamma 5.739503e-05, p 0.0010, sensitivity_floor 9.087335e-06, T_RELEVANCE 1.426000e-03, P_CUT 0.01"

## 7. The void record carries an identically named outcome. It is not this one.

The void run also printed B_DETECTED_BUT_INSUFFICIENT, with gamma_abs
1.414713e-03. That number is disowned: kappa was pinned at the boundary there,
so the amplitude was undetermined and the label was returned by a code path that
could not distinguish "small" from "unfittable". The amended estimator returns
B_INCONCLUSIVE in that situation, and selftest S6b gates exactly that behaviour.

The two strings are therefore the same label on two different, non-comparable
situations. Do not quote the void run's number, and do not read the agreement of
the labels as corroboration of anything.

## 8. What this file does NOT say

- It does NOT say the near-port model is biased. The wording that is licensed is
  the one section 4.7 of c6 already uses: an observed whole-record versus
  far-window discrepancy, associated with near-port model mismatch. Bias is a
  claim about a truth we do not have.
- It does NOT identify a physical cause. It measures a residual decomposition on
  one capture.
- It does NOT validate the field solver, the port model, or any external EM
  result. There is no external reference anywhere in this check. Everything here
  is internal number-work: a fit, a residual, a null distribution, and a
  threshold fixed in advance. Nothing is externally validated by it.
- It does NOT license a post-hoc interpretation - see section 9.

## 9. Section 13 gap - no interpretation is licensed for this pair

Section 13 pre-committed interpretations for (a) holds WITH
B_HOLDS_AT_RECORD_SENSITIVITY, and separately for B_FAILS_REFLECTION_REOPENED.
It did not pre-commit an interpretation for the pair actually obtained:
(A_HOLDS, B_DETECTED_BUT_INSUFFICIENT).

That gap is recorded here rather than filled. The pair is reported as itself.
Composing an interpretation now, after seeing the numbers, would be precisely the
post-hoc move section 17 forbids. Any interpretation of this pair is a new dated
decision to be taken and recorded, not a reading of the frozen text.

## 10. Open caveats - unresolved, carried forward

1. gamma_neg is 1.9400680386591354e-04, i.e. 57 % of gamma_abs. In a basis of one
   travelling reflection off the far port the -2beta side should be essentially
   empty - the reflected wave populates +2beta only. A companion at 57 % says
   that part of this residual is not one clean travelling reflection. What it is
   instead is not decided by this run. Open theory question.
2. decay_length_m = 1.3078923730030282e-02 m and 1/kappa_hat = 1.2391e-02 m agree
   to about 5.5 %. They are NOT the same quantity - one is the e-folding length of
   the binned residual magnitude, the other an arithmetic transform of the fitted
   kappa - and their agreement must not be presented as mutual confirmation of
   either.
3. The gauge disclosure in the pre-registration (A.12) still applies.
4. The band pass in section 4 is over partly unlike statistics.

## 11. Non-primary captures

- coarse: exit 0. The section-15 reproduction gates are PRIMARY-scoped - gate 4
  pins the primary capture's sha256 - so on coarse they print NOT APPLICABLE
  rather than a false VOID. Coarse output is descriptive only and carries no
  verdict. Capture sha256 ea88f60d1d596faf178831e259d2b1aed2b4f87fca083178d558d5a1d9f6561f.
- medium: exit 1, NOT_ANALYSED_BY_FROZEN_ESTIMATOR. The estimator refused to
  analyse it: "load_capture: study_v_stations has shape (811,), expected (406,) - refusing to analyse."
  Capture sha256 ba20fddda43fd3b8460e0bb7426e471d819919de30af56f3c7dbbeac62f5eeb1. A
  refusal is the correct outcome; no medium result exists.

## 12. File inventory

sha256 and byte size, computed on the artefacts as committed:

    2bd24096d2904b6bc7807e98171fac673218739e712de1b3bc30f29f58d465b5   9670  receipt.json
    2bd24096d2904b6bc7807e98171fac673218739e712de1b3bc30f29f58d465b5   9670  primary.json
    2a052f9e1590b6894e7f09ad9e911c62b6d9ab5411a8674c0d14331e58411a77  15285  primary.log
    9764be5cb49ac9d8d34f3297b0dd88d88281f1a753c34018eb6b82fdf2414e2f   9766  coarse.json
    3587a9cade79357af1ef6d785e96eba636d03036ae73a1a679959ef8d8cfe4a9  15412  coarse.log
    3e8ff943175b564dd5859242d13b20d546bf7e3b7e5dadf3f363b36663b4cda9    337  medium.json
    6aeff1fde8bc0e71b03910a330ed4058c5a6b27b638548e86556930cc9ad5e1c   3308  medium.log
    74610e962498aafda040b4e6ff7ca003a25ba87bac65e3933a2a199ca07d8e3b  34054  run.log

Provenance notes, so that nothing here has to be taken on trust:

- The estimator has no JSON writer. The `.json` files are the receipt block the
  script prints, extracted verbatim from the corresponding `.log`. `receipt.json`
  is a byte-identical copy of `primary.json` (identical sha256 above), not an
  independent artefact.
- The receipt field `output_path` reads
  "evidence/p1_spatial_2beta/pulse_pml_capture". That string is the script's
  hard-coded default (source line 1360) and names the VOID run's directory. The
  script writes no files, so nothing was written there; this run's artefacts are
  the files listed above. The field is a stale label, not a pointer, and it is
  recorded here as a known cosmetic defect of v2.1 rather than silently fixed.
  `evidence/p1_spatial_2beta/` shows no modification in git status against
  c689e4a, so no void artefact was touched.
- `run.log` is the transcript of the three invocations (primary, coarse, medium)
  from which the per-capture logs were taken.

## 13. Reproduction

    python3 tools/host/c9/spatial_2beta.py --selftest --run tools/host/c9/out/pulse_pml_capture.npz --sha256 0181496b2dff443c33cd881d5d6e7101d67720659cfdb4bfa078094818121880 --sensitivity-floor 9.087335e-6 --sigma-far 2.4e-4 --a-near 3.0e-2 --kappa-noise 200.0 --n-draws 1000

The run refuses to proceed if the capture sha256 differs, if the space axis or
the far-window fit does not reproduce to 9 digits, or if any selftest gate fails.
