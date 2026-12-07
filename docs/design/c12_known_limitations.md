# C12 — known limitations of the near-null coverage record

Status: MODEL/SYNTHETIC, REPORT ONLY (`docs/design/c12_spectrum_report.md:11-15`).

## 1. Purpose, and what this document is not

Purpose: one place where the C12 near-null coverage record says what it cannot support, each
limitation carrying the bytes that constrain it and the consequence for a quotation. Not a
verdict, a retraction, a plan or a gate result; every number below was read from the cited
artefact or line rather than recomputed from narrative. No recorded number is claimed wrong — a
limitation is a scope, not a correction — and nothing here moves a verdict.

## 2. The limitations

### L1. The non-degenerate near-null coverage is a SENSITIVITY number

`stage_declared` passes no `curvature=`, excluding the s^4 block while `mu = b s^2` is
curvature-order, so the curvature-included pairing is labelled a sensitivity, not the primary
(`experiments/c12_governed_coverage.py:414-415`; `experiments/c12_phase_path_probe.py:189-194`).
Governed `0.0000000000` against sensitivity `0.8855234375`
(`evidence/logs/c12_governed_coverage.log:107`).
The omission is not cosmetic: the first-order covariance under-predicts the variance along the
empirical near-null direction `v` by a factor `745` (uncentred; `499` against the centred moment)
(`docs/design/c12_covariance_identity.md:246-249`), so the near-null sigma is not a defensible
half-width without the curvature block.
That factor is a variance-scale finding and says nothing about coverage probability; it must not be
offered as an explanation of the coverage residual (L10).
CONSEQUENCE: quoting 0.8855234375 as "the C12 near-null coverage" quotes a sensitivity.

`[series superseded by the s^3 curvature correction, commit 563fe536; current observation 0.8853046875 in artifacts/c12_governed/coverage.json]` The rules on this page are unchanged, but its two numbers are the HISTORICAL s^4 record: `0.8855234375` (observation) and `0.8797710515240392` (p_primary) were both repointed by that correction. Occurrences below carry that historical reading unless annotated otherwise.

### L2. The governed near-null axis is degenerate, so its 0.0 asserts nothing

`sigma_median` `1.181472556522794e-09` against `m_median` `0.000699287781906489`; coverage `0.0`
against that axis's exact prediction `8.176164496276339e-07` (keys
`s8_exact_model_coverage/cubic/A` in `artifacts/c12_governed/coverage.json`).
CONSEQUENCE: the `0.0` reads "no test was possible", never "the model disagrees".

### L3. The curvature implementation is not independently certified

The review accepts the curvature formula for the stated cubic Gaussian model and marks the
implementation, as a complete prediction covariance, NOT YET INDEPENDENTLY CERTIFIED
(`docs/design/c12_covariance_identity.md:476`).
CONSEQUENCE: L1's axis rests on uncertified code; "curvature-corrected result" overstates it.

### L4. No band is in force on the near-null axis

`0.6827` is retired there; a band must be pre-registered against `0.8797710515240392`, the
declared model's exact prediction `[superseded by the s^3 curvature correction, commit 563fe536;
current value 0.8797735417416143]`, not the pure-quadratic limit `0.879761659343`
(`docs/design/c12_covariance_identity.md:479`).
CONSEQUENCE: the band at `docs/design/c12_null_statistic_decision.md:200-234` is a proposal only,
so a near-null PASS or FAIL has no admissible reference to stand on today.

### L5. The surviving gap is small against the sampling uncertainty of the measured coverage

Coverage `0.8855234375` sits `5.7523859759607276e-03` above the exact prediction
`0.8797710515240392` for the same pairing (`evidence/logs/c12_governed_coverage.log:304`).
`[superseded by the s^3 curvature correction, commit 563fe536: current observation 0.8853046875
against current prediction 0.8797735417416143, artifacts/c12_governed/coverage.json]`
The 32 bins are not independent across draws: each of the 4000 draws perturbs all 32 bins of a
block together, so the per-bin indicators are not 128000 independent trials and the naive
binomial width `0.0008899248525954647` is not this coverage's sampling uncertainty. The record's
own draw-clustered sd, `sd_coverage` `0.005016260576371323`, is the sample sd of the 4000
per-draw block means over `sqrt(4000)` (`artifacts/c12_governed/coverage.json`, key
`S7_independence_and_tolerance` -> `AXIS-A-SENS / Sigma=cov_err+curvature` -> `near-null(j=0)`).
Against it, the gap is `1.146747839029109` clustered standard errors, about one.
CONSEQUENCE: quote the gap as a residual of order one clustered SE, compatible with finite-sample
variation at this sample size and not evidence of miscalibration; and never quote the
naive-binomial width, the reference's bin spread or the convention bridge as this gap's sampling
uncertainty (L10).

### L6. One seed, one fixture, and a label that only labels

32 bins, 4.8-5.2 GHz, zeta = 2d = 24 mm, the 1 % class term, and `NEAR_NULL_LABEL_RATIO = 1e-2`
only labels a resolved near-null direction, issuing no verdict
(`docs/design/c12_spectrum_report.md:34-37`).
CONSEQUENCE: nothing here generalises to another separation, class term or bin count; those are
untested rather than fine, and the label is not a tuned selection rule.

### L7. The near-null eigenvalue, and anything dividing by it, describes the round-off floor

Both declared eigenvalues sit at `~1.4e-18`, so `eigvalsh[0]` and diagnostics dividing by it
describe the floor; variance along a named direction does not, and the section 5 whitening is not
a calibrated coverage result (`docs/design/c12_covariance_identity.md:37-44`).
CONSEQUENCE: the `1.4e-18` floor and the `4.2e14` condition number are conditioning facts, not
physical results, and the whitening cannot be cited for or against coverage.

### L8. The two-build deviation is unexplained in kind

`4.8576215724893445e-03` is the element deviation between the two builds of `cov_predicted`, and
the fixture does not isolate which factor moves it
(`docs/design/c12_covariance_identity.md:34-37`, `docs/design/c12_spectrum_report.md:259-268`).
CONSEQUENCE: a claim needing `cov_predicted` build-stable is unsupported at the `4.9e-03` level.

### L9. The null-statistic displacement is kept and annotated, not explained

`0.01778550148922898` is retained under a mandatory interpretation note naming its axis as the
near-null eigenvector of the first-order `cov_predicted`
(`docs/design/c12_null_statistic_decision.md:167-181`).
CONSEQUENCE: quoting the displacement without that note misquotes it, even with correct digits.

### L10. The `745` factor is a variance-scale number and is not a coverage explanation

The `745` of L1 (`docs/design/c12_covariance_identity.md:246-249`) compares predicted VARIANCES
along the near-null direction; it is a statement about sigma^2, not about coverage probability.
Coverage depends on that same sigma and on the bias `m`, so no ratio of variances, and no factor
`745`, implies any particular coverage offset, and the recorded gap `5.7523859759607276e-03` is
neither explained nor contradicted by it. Three scale comparisons must not be read as this gap's
sampling uncertainty: the naive binomial width `0.0008899248525954647` assumes 128000 independent
indicators and is INVALID here (L5), so the `6.46x` ratio built on it is withdrawn; the
reference's bin spread `9.851928e-06` and the `9.3921810392361138e-06` distance between the two
reference conventions describe the exact model's bin-to-bin and convention-to-convention
variation, neither of which is a sampling error of the measured coverage. The one admissible
sampling scale on record is the draw-clustered sd `0.005016260576371323`, against which the gap
is `1.146747839029109` standard errors (L5).
CONSEQUENCE: the variance-scale finding and the coverage gap are separate records; quoting the
first as an explanation of the second, or any of these three ratios as the second's noise,
misstates both. Section 5 of this document is where the gap itself is dispositioned.

## 3. What is explicitly not a limitation

- The exact-prediction machinery: the pure-quadratic self-test reproduces
  `erf(sqrt((1+sqrt2)/2)) = 0.8797616593431027` to `1.1102230246251565e-16` against a `1e-12` bar
  (`evidence/logs/c12_governed_coverage.log:297`).
- Reproduction: REPRODUCED (exact equality on all six) in `artifacts/c12_governed/coverage.json`;
  and a fresh from-scratch 4000-trial run of `experiments/c12_nonlinear.py` against the current
  `emfit/` reproduced the 01:45 acceptance artefact with exactly three lines differing and all
  three of them timings: `elapsed_s` 19.619 -> 26.397, `per_trial_s` 0.0049 -> 0.0066, and the
  `per_trial_s` string in `headline_lines`; `experiments/c12_nonlinear_state.npz` is
  byte-identical by sha256
  `4057b59287cc7dcac65044b26d17e7e7f15b33de0b060ffa60305ff263578fa5`
  (`evidence/logs/c12_nonlinear_acceptance.log`; the acceptance bytes are preserved at
  `evidence/c12_pre_fix/c12_nonlinear.json`, the re-run's own output at
  `experiments/c12_nonlinear.json`).
  Provenance: the acceptance artefact was generated at 01:45, AFTER the third-plane covariance fix
  landed (`emfit/c12_inversion.py` as of commits `3a839e6` and `2b56c0e`), so its numbers already
  used the fixed covariance; the only later change to that file is the docstring and declaration
  edit of `17ede40` (21 inserted lines, no code), and the re-run above shows those lines are
  numerically inert.
  The declared-systematic (beta/phase) channel is numerically ACTIVE, not nominal:
  `production_path.measurements[*].median_principal_angle_deg` in `experiments/c12_nonlinear.json`
  reads 68.1177 / 0.10349 / 0.13214 for default, systematic, systematic+curvature — an
  amplitude-only object sits 68 deg from the measured covariance, while the beta-channel object
  sits 0.10349 deg from it.
- The near-null direction, which the record separates from the unresolvable eigenvalue
  (`docs/design/c12_spectrum_report.md:3-9`), and the strong axis, resolved for the reference
  convention and not by empirical pass (`docs/design/c12_covariance_identity.md:478`).

## 4. Standing prohibitions

Rules of quotation, not preferences; they hold until a document supersedes them.

1. Never quote `0.8855234375` without the SENSITIVITY label (L1).
2. Never install a band, and never retire `0.6827` towards one, on the near-null axis (L4).
3. Never cite the withdrawn twelve-decade-to-2.87 variance claim or the 23.76 % / 2.6e-14 deg
   drift block; both are withdrawn in place, visibly
   (`docs/design/c12_covariance_identity.md:227-246`, `docs/design/c12_spectrum_report.md:240-246`).
4. Never present `cov_predicted` as a validated covariance; the code refuses that reading
   (`docs/design/c12_covariance_identity.md:56-59`).
5. Never report the KB gate as green. The two recorded reds in the most recent full-suite run are
   `test_a10_staleness` and `test_A12_citations_resolve`: A12's red is a count of unresolved
   `path:line` citations against a frozen allowance (`tests/test_kb_integrity.py:1030`,
   `_A12_KNOWN_STALE = 125`), so adding citations can move it and no ruling retires either test.
6. Never report `NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE` as anything but failing
   (`docs/design/c12_spectrum_report.md:14`).

## 5. The theory review's ruling on the residual

Escalated as one open question: why does the curvature-included pairing put near-null coverage
`5.7523859759607276e-03` above the declared model's exact prediction for that same pairing
(`0.8797710515240392`), when the identical construction lands the strong axis on its reference
(`0.683484375` against `0.6828223736769359`) and reproduces the pure-quadratic limit to `1e-16`?

The review did not adopt that framing and answered neither comparison. Its disposition on this
axis, recorded verbatim:

> The first-order covariance omits the dominant near-null variance contribution. With curvature
> included, the measured near-null coverage differs from the declared cubic-model prediction by
> 0.0057524, approximately 1.15 draw-cluster standard errors under the recorded sampling design.
> This does not establish a cubic-model inadequacy; the discrepancy is compatible with
> finite-sample variation. It also does not constitute a gate pass.
Recorded verbatim as the review's disposition on the escalated question.

So the residual is not settled by measurement; it is settled by refusing to read it against a
scale that is not its sampling uncertainty. Three consequences. First, the primary reference on
this axis is the declared model's exact prediction `0.8797710515240392` (L4), and
`0.879761659343` is demoted to a pure-quadratic limiting check of the exact-prediction machinery
(section 3, first bullet), not a calibration reference. Second, the strong axis landing on its
reference (`0.683484375` against `0.6828223736769359`) is a control on that machinery, not a
resolution of near-null calibration: the strong axis is resolved for the reference convention and
not by empirical pass (`docs/design/c12_covariance_identity.md:478`), and a control passing does
not certify the axis carrying the residual. Third, the only admissible sampling scale for the gap
is the draw-clustered sd, against which the gap is `1.146747839029109` standard errors (L5):
small, not resolved, and not by itself a pass.

The gate stays OPEN. It opens on one event only: a near-null acceptance tolerance fixed
independently of the measured coverage and of this record, with the governed evaluation then run
against that tolerance. `0.8855234375` is a SENSITIVITY number (L1) and is never a gate result;
no threshold is installed by this document, and none is implied by the review's ruling.
