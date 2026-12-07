# C12 v5 — dispositions of the theory review on Q1–Q6, and the two gating blockers

## 1. Status of this document

- **Document type: governance record, not a result.** It transcribes the theory review's rulings on the six open questions put to it before any governed v5 regeneration, and it records the two items that must be resolved before a governed v5 run may exist. No evaluation was run to produce it.
- **Nothing was executed, regenerated or re-seeded.** No driver was run; no file under `artifacts/` was created, modified or opened for regeneration; no test, code or experiment file was changed. The only files this record adds or alters are this one and a bold erratum inserted at the head of `docs/design/c12_r3_per_branch_preregistration.md`.
- **No verdict follows.** Verbatim from the ruling: "No gate pass follows from these rulings." The C12 gate is OPEN. This document does not close it, move it, or assert any coverage property of the declared model.
- **Every number here is transcribed or measured, never derived anew.** Ruled numbers are quoted from the ruling that fixed them. Numbers produced during fact-finding are labelled as measurements and carry the path they were measured on.

## 2. Source and standing of the dispositions

The rulings answer Q1–Q6 as they are stated in `docs/design/c12_r3_per_branch_preregistration.md`, section 7 (its heading: "Open questions put to the theory review before any regeneration"). They are transcribed in the order they were delivered. Nothing below is paraphrased into a stronger claim than the ruling itself.

Overall disposition, verbatim: "ACCEPT WITH CONDITIONS. The proposed v5 structure is sound, with one important governance distinction: the frozen R4 tolerance must remain intact, while any new per-branch tolerance must be explicitly identified as such."

That distinction organises this record. Two classes of material are kept apart:

- **v5 record structure** — the outcome vocabulary, the null fields and their reasons, the branch-classification block, the arithmetic corrections. Ruled on here, and binding on the v5 record.
- **the new per-branch R3 tolerance** — the half-widths, and the design effect that scales them. Verbatim: "do not use these values to rewrite the frozen R4 band. They belong to the separately identified per-branch tolerance record." The single frozen R4 band stays frozen, and verbatim: "Preserve its bytes and provenance. The new branch-specific tolerances are separately versioned R3 material, not a replacement or retroactive alteration of R4."

Two consequences for the R3 document itself, both recorded above rather than as silent edits to its body:

- Its section 7, question Q2, presents the design effect as "estimated from a prior run of the same declared model". That framing is false (section 9(a) below), and a bold erratum at the head of that document states the correction and points here.
- Its section 6 declares a four-valued outcome vocabulary. Section 3 below records a five-valued one, with DEGENERATE as its own value; the outcome-count assertion that section makes needs the deliberate amendment that section already declares.

## 3. Disposition of Q1 — axis A is DEGENERATE, not NOT_APPLICABLE

Ruling: "DEGENERATE, not NOT_APPLICABLE." The outcome vocabulary is five-valued, and each value is defined, verbatim:

- PASS = "Applicable test satisfies its declared tolerance"
- FAIL = "Applicable test does not satisfy its declared tolerance"
- DEGENERATE = "Test is defined, but degeneracy prevents a meaningful calibration verdict"
- NOT_APPLICABLE = "The test does not apply to this item"
- NO_REFERENCE = "No valid reference exists for the requested comparison"

For axis A, verbatim: "emit outcome = DEGENERATE; preserve the draw-free reference probability; preserve sd_coverage = null and design_effect = null with their reasons documented; do NOT emit PASS/FAIL or a meaningful coverage z-score."

The distinction the ruling draws, verbatim: "Do not use a numeric zero for a missing or undefined standard deviation. Zero and unavailable are different statements."

That sentence is also a defect statement about the record as it stands, not only a rule for v5: the stored AXIS-A near-null cell carries `sd_coverage` 0.0 with `design_effect` null, which is the exact numeric-zero form the ruling forbids for an undefined quantity. In v5 that cell emits `null` in both fields, with the reason recorded in the block; the draw-free reference probability is preserved because the degeneracy is a fact about the covariance, not about the reference.

Consequence for the R3 document: its section 6 plan for the `band` leaves, which widens the vocabulary to {PASS, FAIL, NOT_APPLICABLE, NO_REFERENCE} and requires every leaf value in {PASS, FAIL}, is superseded by the five-valued vocabulary above. Five values change what a leaf may say; the leaf count is untouched by this ruling.

## 4. Disposition of Q2 — ACCEPT WITH CONDITIONS, and the condition is not met

Ruling: "ACCEPT WITH CONDITIONS." The form is `h = k*SE` with `SE = sqrt(D p (1-p) / n)`, where `D` is the design effect. The conditions, verbatim:

"A design effect estimated from a prior run of the same declared model is not inherently circular. It can be a legitimate pilot estimate, provided: 1. The pilot draws are independent of the v5 evaluation draws. 2. The estimator and clustering unit are explicitly defined. 3. The relevant branch and reference convention are fixed. 4. The S7 values existed before the v5 evaluation and are not selected or adjusted in response to its outcomes. 5. The value of n is defined consistently with the design-effect calculation."

And, verbatim: "In particular, distinguish a per-draw cluster statistic from 32 independent bin-level observations. The formula must use the corresponding effective sampling unit."

Governance distinction, verbatim: "This is not the original Bhatia-Davis upper-bound method. The original method used the distribution-free bound D<=1. An estimated D is a pilot-based variance estimate, not a guaranteed upper bound. The tolerance remains an engineering tolerance, not a distribution-free confidence interval or a 95% test."

The acceptance is conditional on precisely those five items, verbatim: "I accept the S7 design effect as a predeclared input for the new per-branch R3 tolerance if those independence and provenance conditions are met."

The half-widths may be retained: A_sens `0.0100389288483886`, B `0.0100628504521204` — and, verbatim, "do not use these values to rewrite the frozen R4 band." They belong to the separately identified per-branch R3 tolerance record, which is not R4 and does not alter it.

**The premise of the answer does not hold.** The design effect that Q2 accepted is not an independent pilot estimate. It is computed in-sample, in one loop body, from the same frozen 4000 draws whose coverage it scales (section 9(a)). Condition 1 — "The pilot draws are independent of the v5 evaluation draws" — is therefore not met, and the ACCEPT does not transfer to the S7 design effect as it is actually computed. That is why the S7 design-effect provenance is the first of the two blockers in section 9, and why the R3 document carries an erratum at its head.

## 5. Disposition of Q3 — ACCEPT; the primary reference is 0.8797735417416143

Ruling: "ACCEPT. p_primary = 0.8797735417416143." The v4 value 0.8797616593431027 "is not the correct primary reference for the declared cubic model." The mechanical z is recalculated against the corrected reference, and the relevant v5 S7 node and its pinned tests are updated in the same change. On the historical record, verbatim: "Retain the v4 value as historical evidence. Annotate R4 to explain that its earlier exact prediction referred to the previous s^4 implementation. Do not silently rewrite the historical ruling."

On the z on axis A, verbatim: "For Axis A, which receives DEGENERATE, do not turn z into a calibration verdict."

The artefact as it stands stores the superseded value as the near-null `reference` in all three tolerance tags — AXIS-A, AXIS-A-SENS and AXIS-B all hold 0.8797616593431027 — so both machine-readable near-null z values (1.104306692598403 on AXIS-A-SENS, 0.9215635627219941 on AXIS-B) are computed against the reference Q3 rejects. That is defect C2 of the R3 document, and this ruling is its repair: the reference is repointed, the two z values are recomputed from it, and neither becomes a calibration verdict on axis A.

## 6. Disposition of Q4 — ACCEPT; pooled emits NO_REFERENCE

Ruling: "ACCEPT. Pooled emits outcome NO_REFERENCE, verdict null." The reason, verbatim: "The branches have different reference distributions. There is no legitimate single reference against which to judge that pooled coverage."

The two readings 0.7245390625 and 0.72362109375 "must not survive as PASS, prospective PASS or 'would-be PASS' outcomes. They may survive only as explicitly unjudged descriptive numbers, if useful for lineage."

In v5 the pooled block therefore carries no `reference` and no `z`, and no verdict; the `design_effect` is still computed there and carries no outcome. The pooled row also inherits an inconsistency recorded in section 9(a): its naive denominator uses 64 indicators per draw, which within one draw are 32 bins × 2 components, that is two indicators per bin, so what one observation is differs between the pooled row and the near-null and strong rows. That matters only for pooled, which emits NO_REFERENCE.

## 7. Disposition of Q5 — ACCEPT the form; the value of tau and its provenance are the second blocker

Ruling: "ACCEPT the eigenvalue-ratio form, subject to fixing ordering and threshold prospectively." The ordering is fixed, verbatim: "Define 0 <= lambda_min <= lambda_max." The criterion is `r = lambda_min/lambda_max <= tau`, or equivalently `kappa = lambda_max/lambda_min >= 1/tau`. On the ordering as proposed in the question, verbatim: "The proposed expression lambda_1/lambda_0 >= tau is acceptable only if lambda_1 is explicitly the larger eigenvalue and lambda_0 the smaller."

tau must be, verbatim: "fixed before the governed evaluation; justified by the declared model or numerical/physical resolution requirement; independent of the evaluation draws; applied consistently to both branches." And: "Do not choose tau by looking at which classification makes the v5 result pass."

Two separations the ruling requires, verbatim: "Also distinguish branch classification from coverage eligibility. A direction can be classified as near-null-dominated and still receive DEGENERATE under R5. The classification does not override the covariance-degeneracy ruling."

On the state of the criterion, verbatim: "I approve the criterion's form, but not an unspecified numerical value of tau. The branch_classification block should not be emitted as governed until that value and its provenance are fixed."

The `branch_classification` block is therefore not a governed v5 block, whatever else the record contains. Section 9(b) states what a value must satisfy and what has been measured towards it.

## 8. Disposition of Q6 — ACCEPT; the references are fixed, and R4 is annotated rather than reinterpreted

Governing references for v5, from the ruling: near-null cubic model, corrected s^3 = `0.8797735417416143`; pure-quadratic limiting diagnostic = `0.8797616593431027`; strong Gaussian branch = `0.6827`; the strong branch's model-specific prediction = `0.6828223736769359`.

Verbatim: "The strong branch retains 0.6827. The model's own draw-free prediction is useful as a diagnostic, but it does not replace the established Gaussian reference convention." And: "R4 must be annotated, not silently reinterpreted." And: "the single frozen R4 band stays frozen. Preserve its bytes and provenance."

The standing of the four numbers is exactly this: one reference per branch emits an outcome, 0.8797735417416143 on the near-null branch and 0.6827 on the strong branch. 0.8797616593431027 is retained as a limiting diagnostic and 0.6828223736769359 as a model-side prediction; neither is a reference against which any outcome is emitted. R4's own text cites a third near-null value, 0.87977105152403923 (defect C1 of the R3 document). The ruling fixes which value governs; the annotation is the mechanism, and R4's bytes are not rewritten to carry it.

## 9. The two gating blockers before any governed v5 run

Verbatim from the consolidated disposition: "The two items that must be resolved before the governed v5 run are the S7 design-effect provenance and the numerical threshold tau." Neither is a disagreement about the model. The first is a provenance fact about a number the record already stores; the second is a number that does not exist on disk at the precision a threshold requires.

### 9(a) The S7 design effect is computed in-sample; condition 1 of Q2 is not met

**What the code does** — `experiments/c12_governed_coverage.py:877-884`, reproduced as printed:

```python
    Z = (inside[:, :, j] if j is not None else inside.reshape(n_trials, -1))
    Y = Z.mean(axis=1)
    cov = float(Y.mean())
    sd_y = float(Y.std(ddof=1))
    sd_cov = sd_y / math.sqrt(float(n_trials))
    naive = (math.sqrt(cov * (1.0 - cov) / (n_trials * Z.shape[1]))
             if 0.0 < cov < 1.0 else 0.0)
    deff = (sd_cov / naive) if naive > 0.0 else None
```

`cov`, `sd_y`, `sd_cov`, `naive` and `deff` are computed in one loop body from one `Z`, sliced from one `inside`, which at `experiments/c12_governed_coverage.py:870-884` is built from one `err` and one `sigma`. There is one load of the draw file in the whole file (`experiments/c12_governed_coverage.py:345-347`), and the driver refuses to resample (`experiments/c12_governed_coverage.py:356-362`), verbatim: "the 4000 error draws are PREREGISTERED in that .npz (seed 20240117, reused from the phase probe, no resampling ...) ... This flag exists to ASSERT the expected seed, not to set it." No second draw set, no pilot array and no earlier-run import exists to supply `sd_y`.

**What the code declares** — `experiments/c12_governed_coverage.py:710-713`: cluster mean "Y_t = (1/32) sum_k Z_tk (pooled: (1/64) over both components)"; sd_coverage "sd(Y)/sqrt(4000), sd(Y) the SAMPLE sd (ddof=1) of the 4000 Y_t"; naive "sqrt(p (1-p)/(4000*32))"; design_effect "sd(coverage)/naive".

**Sampling unit and n.** One observation is a (draw, bin) indicator `Z_tk`; n = 4000 × 32 = 128000 for the near-null and strong components and 4000 × 64 for pooled; the cluster is one draw; `n_trials` = 4000 and the seed 20240117 are both read from `artifacts/c12_phase_probe/errors_n4000.npz` (`experiments/c12_governed_coverage.py:345-347`) rather than passed in.

**The project already says so** — `docs/design/c12_covariance_identity.md:657-664`, verbatim: "That band would still not be a preregistered instrument. `sd(Y)` is estimated from the same 4000 draws whose coverage it is used to judge, so `z = +1.15` is measured against a scale the evaluation sample itself supplies: the tolerance and the thing being tolerated move together. A prospective near-null band needs a variance of `Y` computed without those draws -- either a model-side simulation of the same clustered design, drawing from the declared model rather than from the evaluation sample, or an independent pilot locked before the run it will judge. Until one of those exists, the `+-2 sd` width above is quoted for order of magnitude only, and no `z` on this axis is a gate statistic."

**Where that leaves the five conditions of Q2.** Condition 1 ("The pilot draws are independent of the v5 evaluation draws") is NOT met: there is one draw set and it is both the pilot and the evaluation. Condition 2 (estimator and clustering unit explicitly defined) is met, at `experiments/c12_governed_coverage.py:710-713` and `docs/design/c12_covariance_identity.md:651-653`. Condition 3 (branch and reference convention fixed) is met by the tolerance tags themselves and by section 8 above. Condition 4 ("The S7 values existed before the v5 evaluation and are not selected or adjusted in response to its outcomes") is met in form and empty in substance, because v5 reuses the same draws: existing before the evaluation does not make a value independent of it. Condition 5 (n defined consistently with the design-effect calculation) is met for the near-null and strong components and is open for pooled, per the two-indicators-per-bin point in section 6.

**What must exist before the governed run.** A variance of `Y` computed without the evaluation draws — verbatim from the same warning: "either a model-side simulation of the same clustered design, drawing from the declared model rather than from the evaluation sample, or an independent pilot locked before the run it will judge." Absent one of those, the design effect is an in-sample scale, the per-branch tolerance it sizes is not a prospective instrument, and no z computed against it is a gate statistic on that branch.

### 9(b) The numerical value of tau and its provenance

Q5 fixes the form of the criterion and withholds the value (section 7). Three facts stand between the form and a governed number.

**The spectrum is not a numeric leaf of the artefact, and it is not one matrix.** There are three distinct covariances, one per axis: `cov_err` (first-order declared, no curvature block), `eigh`'d at `experiments/c12_governed_coverage.py:478`; `cov_err_c` (curvature block included), built at `experiments/c12_governed_coverage.py:497` and `eigh`'d at `experiments/c12_governed_coverage.py:502`; and `c_emp` (empirical residual covariance), draw-derived (`experiments/c12_governed_coverage.py:367-374`). The artefact directory `artifacts/c12_governed/` holds seven files, all JSON: neither an eigenvalue nor a covariance array is a numeric leaf. The eigenvalues that are printed go through `%.6e` (`experiments/c12_governed_coverage.py:478-480`), which fixes 7 significant figures and cannot fix a 17-digit threshold. lambda_max therefore has to be computed from the declared covariance — deterministic and draw-free for axes A and A-SENS — before tau can be declared at all. For AXIS-B the ratio depends on the evaluation draws even when tau does not, because `c_emp` is computed from them.

**The measured spectra** (32 bins per axis, ascending eigenvalues; measured on the artefact path, nothing written):

```
cov_err  (AXIS-A, first-order)
  lambda_min  min 1.2197274440461925e-18 (bin 1)   median 1.3823577699190182e-18   max 1.5720931501039814e-18 (bin 31)
  lambda_max  min 5.1584806568522935e-04 (bin 0)   median 5.8284342082078489e-04   max 6.5558629230055431e-04 (bin 31)
  ratio       min 2.3082182e-15        (bin 19)   median 2.3725184e-15           max 2.4436502e-15        (bin 4)
  cond        median 4.214930786427758e14   (1/eps = 4.5036e15, so cond ~ 0.094/eps)

cov_err_c  (AXIS-A-SENS, curvature included)
  lambda_min  min 9.4651611322798873e-07 (bin 0)   median 9.7804245624388668e-07   max 9.8386173937630903e-07 (bin 26)
  lambda_max  min 5.1515677255017467e-04           median 5.8197197493646828e-04   max 6.5447893495374821e-04
  ratio       min 1.501389e-03        (bin 31)   median 1.680572e-03           max 1.837857e-03        (bin 0)

c_emp  (AXIS-B, draw-derived from the same frozen 4000 draws)
  lambda_min  min 9.4123343034294323e-07           median 9.7124853936092763e-07   max 9.7739889115970092e-07
  lambda_max  min 5.1135186848365170e-04           median 5.7744800531300182e-04   max 6.4933014548494814e-04
  ratio       min 1.503325e-03        (bin 31)   median 1.681984e-03           max 1.840678e-03        (bin 0)
```

The measurement path validates against the existing spectrum record: the recomputed `cov_err` spectrum matches `experiments/c12_spectrum_report.json` on all 32 bins for lambda_min, lambda_max and condition number at relative deviation 0.0.

**The lattice signature.** Every `cov_err` lambda_min is an exact integer multiple of 2^-66 = 1.3552527156068805e-20, with multipliers 92, 90, 92, 92, 96, 94, 96, 96, 96, 98, 98, 100, 98, 100, 102, 104, 102, 102, 106, 102, 106, 106, 106, 108, 106, 111, 109, 111, 112, 114, 113, 116. The median is 102 × 2^-66 = 1.3823577699190182e-18 exactly, and lambda_max sits on the same lattice. So the near-null eigenvalue of the first-order declared covariance is a floating-point subtraction residue on the exponent scale of lambda_max, at 10.68 × eps × lambda_max_median — not a variance. R5's qualitative claim has a hard numeric signature, which the record did not previously carry.

**The mechanism R5 named is confirmed numerically.** `cov_err_c`'s median near-null eigenvalue 9.7804245624388668e-07 agrees with R5's four-term closed-form variance along that direction, 9.780751e-07, to a relative difference of 3.34e-6. The omitted curvature block supplies essentially exactly the variance R5 said it supplies, which is what makes the axis-A degeneracy a statement about truncation rather than about the algebra.

**The insensitivity window.** The largest `cov_err` ratio is 2.4436502e-15; the smallest resolved ratio, on `cov_err_c` bin 31, is 1.501389e-03. Every tau in (2.4437e-15, 1.50139e-03) — twelve orders of magnitude — yields the identical classification for all 96 (axis, bin) cells. The count 96 is 3 constructions x 32 bins with ONE eigenvalue ratio per bin; "direction" is not an independent dimension of the classification.. Within that window tau cannot be tuned to a result, which is the strongest available answer to "Do not choose tau by looking at which classification makes the v5 result pass."

**RATIFIED: tau = 10^3 x eps_64 = 2.220446049250313e-13.** Superseding the earlier wording in this document, which called this "a candidate value, offered for ratification and not a decision": the theory engineer ratified it in the second ruling round. Quoted: "I accept: tau = 10^3 * eps_64 = 2.220446049250313e-13." and "tau is ratified. Route (a) is authorized. The gate remains OPEN."

**The conditions attached to the ratification, and how they are met.** Quoted: "One wording qualification: O(n*eps*||A||) establishes the scale of eigensolver error, not a rigorous universal constant of 1,000. Describe tau as a conservative numerical-degeneracy threshold, not a proven error bound. Record the matrix dimension, float precision and eigenvalue-ratio convention."

- Terminology. tau is a **conservative numerical-degeneracy threshold, not a proven error bound**. The eigensolver-error scale O(n·eps·||A||) supplies an order of magnitude, not a constant; the factor 10^3 is a chosen margin, not a derived bound. The numeric facts recorded above stand unchanged: every `cov_err` lambda_min is an exact multiple of 2^-66, the median sits at 10.68 x eps x lambda_max_median, and the classification plateau spans twelve orders of magnitude.
- Matrix dimension. Each `eigh` call acts on a 2 x 2 covariance for one frequency bin, and the record spans 32 bins. This document therefore records the dimension as 2 x 2 per bin across 32 bins; it does not assert which n enters O(n·eps·||A||), because the ruling does not say, and no value is claimed for it here.
- Float precision. IEEE-754 binary64, eps_64 = 2.220446049250313e-16.
- Eigenvalue-ratio convention. Eigenvalues ordered 0 <= lambda_min <= lambda_max, with r = lambda_min / lambda_max; a bin is near-null-dominated when r <= tau.

The classification tau produces is unchanged: axis A near-null-dominated in all 32 bins (ratio ~ 2.4e-15 << tau); AXIS-A-SENS not near-null-dominated in any of the 32 bins (ratio ~ 1.7e-3 >> tau); AXIS-B likewise not, with the caveat below.

**The caveat that must accompany any axis-B classification.** `c_emp` is computed from the frozen 4000 evaluation draws, so on AXIS-B the eigenvalue ratio depends on those draws even though tau does not. Axis B's classification is therefore a post-hoc confirmation, not a pre-registered prediction, and it can neither pass nor fail in a preregistered sense. The same holds for its tolerance scale. This is the reason the Q5 ruling withholds governance from the `branch_classification` block until the value and its provenance are fixed, and the reason a fixed tau alone does not make axis B prospective.

## 10. Defect C6 recorded, and what this document is not

**C6 — a documentation pairing error, recorded and not repaired.** The record prints an eigenvalue and an "implied sigma" as if one were the other's square and root. They are not:

- sqrt(1.3823577699190182e-18) = 1.1757371176921387e-09, a relative difference of -0.4854% from the quoted 1.181472556522794e-09;
- (1.181472556522794e-09)^2 = 1.3958774018165067e-18, 0.9685% above the quoted eigenvalue;
- no eigenvalue of `cov_err`, `cov_err_c` or the empirical covariances is within 1e-12 relative of either number; the nearest is 9.685e-3 away.

Mechanism, verified by reproducing the stored number bit-identically: the stored sigma is the median over the 32 bins of sqrt(u^T `cov_err` u) (`experiments/c12_governed_coverage.py:115-144`), while the quoted eigenvalue is the median of `eigvalsh`'s lambda_min; the two are stored as separate fields, `eigenvalue_median` and `sigma_median` (`experiments/c12_governed_coverage.py:1191-1194`). The gap is median-of-sqrt against sqrt-of-median, 0.49% in amplitude, compounded by the near-null eigenvector's Rayleigh quotient differing from `eigh`'s lambda_min by a median 1.92e-2 and a maximum 4.35e-2, which is what a condition number near 4.2e14 implies. The defect is therefore a failure to name which functional "implied sigma" denotes. It is not a computational error, the fix is to name the functional, and the pair stays printed as it stands: at `docs/design/c12_covariance_identity.md:553-554`, `docs/design/c12_covariance_identity.md:667`, `docs/design/c12_covariance_identity.md:681`, `docs/design/c12_covariance_identity.md:686`, at `docs/design/c12_known_limitations.md:34`, and in section 5 of the R3 document.

**What this document is not.** It is not a gate result and asserts no verdict. It is not a v5 pre-registration and does not fix the v5 block layout. It does not itself decide tau: tau was ratified by the theory engineer and is recorded here as a decided value, together with the conditions the ratification attached. It does not alter R4's bytes or reinterpret R4. It computes no coverage, no z and no tolerance of its own, and it does not make the `branch_classification` block governed.

**Next step.** Resolve 9(a) — an out-of-sample variance for the clustered design, or an independent pilot locked before the run it will judge — and 9(b) — a tau with the provenance Q5 demands. With both fixed, v5 can be generated, and the full artefact diff, the provenance and the test output go to the theory review. None of the six rulings above has to be re-argued at that point.
