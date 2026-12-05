# TE rulings v9 - the review of the C12 design package: what is accepted, what is returned for correction, and what C12's specification will be frozen against

| field | value |
|---|---|
| status | **GOVERNING**. This document records the reviewer's ruling on `docs/handover/te_review_v9_request.md` and is the input the revised package answers |
| the document reviewed | `docs/handover/te_review_v9_request.md` at commit `48592cc`, 378 lines |
| what it authorises | a revision of the design package, and nothing else |
| what it withholds | C12 implementation and qualification stay unauthorised; the C12 specification is not frozen until the revision is accepted |
| what it supersedes | nothing. `docs/design/te_rulings_v8.md` stands, its R4 is the ruling that required the package, and its requirements are unchanged. Where the two differ, v8 governs the requirement and v9 governs the answer to it |
| labels | four only, per R12 (`docs/design/te_rulings_v7b.md:116-118`): **CODE**, **ALGEBRA**, **MODEL/SYNTHETIC**, **MEASURED**. MEASURED appears here only as a statement of absence |
| identifiers | `V9.1` to `V9.5` are the five returns for correction. `RQ1` to `RQ8` keep the package's own names so the two documents can be read side by side |

## 0. The verdict

**The architecture is accepted. Most of the design is accepted. Implementation does not start. The package goes back for correction on five points, after which the C12 specification is frozen.**

Five of the eight questions are accepted without qualification or with a clarification that the package can absorb: RQ1, RQ5, RQ7 and RQ8 are accepted, and RQ2 and RQ3 are accepted with additions. RQ6 is accepted in structure and its covariance is returned for revision. RQ4 is returned for correction, and one of the two halves of the package's own finding is wrong and must be retracted rather than softened.

Nothing in this ruling authorises work on C12. The package's own section 12 is correct on that point and remains correct: no gate has passed, and none can pass on a document.

## 1. The rulings on RQ1 to RQ8

| `RQ` | ruling |
|---|---|
| RQ1 which route | **ACCEPT**, architecture C only. The multi-plane variant is **DEFERRED, not permanently rejected**, and would need its own gate |
| RQ2 what a supplier must carry | **ACCEPT WITH ADDITIONS**: a covariance contract, and independence made machine-checkable. See `V9.2` |
| RQ3 the conditioning budget | **ACCEPT WITH ADDITION**: relative `kappa` is the frozen budget, the absolute amplification is also reported, and the uncertainty runs on the absolute scale. See `V9.3` |
| RQ4 the spacing heuristic | **RETURN FOR CORRECTION**. See `V9.1` |
| RQ5 the synthetic grade ceiling | **ACCEPT**. Grade 2 is the ceiling a software-only test can reach, and is never a physical validation |
| RQ6 the uncertainty claim | **ACCEPT THE STRUCTURE, REVISE THE COVARIANCE**. See `V9.4` |
| RQ7 `emfit/ports.py:681` | **ACCEPT**, with a condition on where the equivalence arm may be exercised. Section 3 below |
| RQ8 the three-or-more-plane route | **ACCEPT WITH CLARIFICATION**: deferred, not rejected. See the RQ1 and RQ8 rows of section 1 and the package's section 11 |

A decision on RQ2 and RQ6 is what converts the package into a specification, and after this ruling both of those decisions exist in the form of the corrections below. The package's claim that the other six can be ratified without further work is correct, and four of them are ratified here.

## 2. The five returns for correction

### V9.1: RETRACT THE CRITICISM OF THE DOCSTRING

Recorded change. This heading named the criticism of the docstring until revision 3 of the C12 review package. `docs/design/te_rulings_v10.md` ratifies the interpretation and retracts the criticism of the docstring, not the docstring, so the heading now says what the ruling does.

**The package is arithmetically wrong about the docstring, and the wrong half must be removed, not weakened.** Its section 5 and its RQ4 row both read the shipped docstring's "an eighth of a guide wavelength" as the flaw and propose that it be "corrected" to a quarter.

ALGEBRA: `lambda_g = 2 pi / beta`, and the helper returns `fraction * pi / beta_max` with `fraction = 0.25`, which is `pi/(4 beta_max) = lambda_g/8` exactly. The docstring and the code agree. A quarter of a guide wavelength would require `fraction = 0.5`. The docstring's "eighth" STANDS and needs no correction.

**What survives, and is accepted.** The rule is ONE-SIDED: it bounds the singular end and says nothing about the low-frequency end, where `kappa = cot(x/2)` diverges, so no choice of `d` makes the split well conditioned "up to `beta_max`" as the docstring's first line claims. The package's numbers stand: at `5.83e+09` Hz the rule returns `0.0064277971` m at `kappa = 2.4142136`, and refuses the tree's own declared `12.0e-3` m, which sits at `kappa = 1.1104153`, by a factor `1.8668915`. Refusing the better geometry is a real property of the heuristic.

### V9.1b The ceiling must not become an acceptance criterion

For `K = 1 + sqrt(2)` the `kappa` band is `[pi/4, 3pi/4]`. The helper's ceiling is `beta d <= pi/4`. Imposed together, the feasible set is the single point `beta d = pi/4`, and a capability whose feasible set is one point is not a capability.

**Resolution: the helper's ceiling is a spacing recommendation for a caller who has declared no band. It is not an admission test and not an acceptance criterion for C12.** C12's band comes from its own declared `K`, with BOTH edges derived from that `K` and computed on the actual matrix.

### V9.1c The lossless closed form does not survive loss

`kappa = max(|tan(x/2)|, |cot(x/2)|)` and its inversion `x in [2 atan(1/K), pi - 2 atan(1/K)]` are lossless identities. At `alpha > 0` the matrix is no longer of that form, so a lossy band must be computed from the matrix numerically, per frequency. A lossy band obtained by evaluating the lossless formula is not the band of the lossy model.

### V9.2 The supplier must carry a covariance, and independence must be machine-checkable

Three additions to the package's list.

1. **A covariance contract for the complex propagation quantity**, carrying the `alpha`/`beta` correlation, and the across-frequency correlation wherever the model ties bins together. A per-frequency variance with no correlation is a special case and must be declared as one.
2. **Independence must be checkable by machine**, through structured lineage or source-record identity. A free-text provenance string is not checkable: a string can be composed to satisfy whatever reading is applied to it, and a check that reads prose is not a check. C12 must refuse a supplier whose source records intersect the record it is about to invert, and that refusal must be a set test that can fail.
3. **MODEL/SYNTHETIC is admissible for a labelled software test and never as a measured input.** A physical reading of a C12 result stays conditional on the supplier's own qualification, which is a separate object with its own provenance.

### V9.3 The relative budget is frozen, and the absolute figure is also reported

`kappa` is the declared acceptance budget. It has NO DEFAULT and it is FROZEN BEFORE GRADING, so that a result cannot be graded against a budget chosen after the fact.

Two additions. `1/sigma_min`, the absolute amplification, must be reported beside it. And the uncertainty arithmetic must be run on the absolute noise scale and the full covariance, not on `kappa` alone: `kappa` bounds a relative error and cannot produce a volt.

### V9.4 The covariance is insufficient as a scalar, and the reason is exact

**The scalar is not merely coarse, it is a special case that happens to be the isotropic one.** ALGEBRA: `|dA/dg|^2 sigma_gamma^2` is what a declared covariance `Sigma_G = sigma^2 I` produces, that is `alpha` and `beta` uncorrelated and of equal weight. It is the identical error R9 already refused on the data side, where `sigma^2 / (sum_n w_n |s_n|^2)` was rejected in favour of `sigma^2 (X'WX)^-1`; the package already argues that the refused scalar understates by `sqrt(2)`, and the gamma term carries exactly the same structure and needs exactly the same treatment.

The required chain, which the package's section 7 must carry:

- **(a)** a DECLARED 2x2 real covariance of `(Re G, Im G)` with `G = g d`, carrying the `alpha`/`beta` correlation, with the separation uncertainty folded into the product rather than reported beside it;
- **(b)** the full real covariance of the two complex plane observations, 4x4, with the cross-plane block DECLARED and not defaulted, because a common-mode receiver error is not independent across planes;
- **(c)** an explicit statement of whether a quoted complex covariance is complex-only, whether the pseudo-covariance is zero, and how the real covariance follows from it;
- **(d)** propagation to the JOINT covariance of `(A+, A-)`, both amplitudes, not the covariance of `A+` alone;
- **(e)** the covariance of the ratio `A-/A+` derived from that joint covariance;
- **(f)** magnitude and phase uncertainty reported through the polar form of that 2x2 and NEVER through its diagonal entries, which are the variances of the real and imaginary parts and are not the variances of the modulus or the argument unless the point lies on an axis of the ellipse;
- **(g)** a statement that the data term and the gamma term may be added only when their cross-covariance vanishes, which is the same condition `V9.2` makes machine-checkable.

ALGEBRA, the identities the chain rests on: `M = [[1,1],[a,b]]` with `a = exp(-G)`, `b = exp(+G)`; `dM/dG = [[0,0],[-a,+b]]`; `dA/dG = -M^-1 (dM/dG) A`; `A` is holomorphic in `G`, so `dA/dGbar = 0` and a circular `G` gives a circular `A`; for holomorphic scalar `f` the real 2x2 Jacobian is `[[Re f, -Im f],[Im f, Re f]]`; the real 4x4 of a complex vector follows from its covariance `C` and pseudo-covariance `P` as `0.5 * [[Re(C+P), -Im(C-P)],[Im(C+P), Re(C-P)]]`; under `w = M^-1 v` the propagators are `C_w = M^-1 C_v M^-H` and `P_w = M^-1 P_v M^-T`; for `R = A-/A+`, `dR/dA- = 1/A+` and `dR/dA+ = -A-/A+^2`; and the polar first-order variances are `sigma_|R|^2 = u^T Sigma_R u` with `u = (Re R, Im R)/|R|` and `sigma_arg^2 = n^T Sigma_R n / |R|^2` with `n = (-Im R, Re R)/|R|`.

### V9.5 The status wording is contradictory and must be corrected

The package's section 0 states that all six questions are answered. Its section 4 marks Q3 OPEN and blocking. Both cannot hold, and a reader who finds the second after the first has no reason to trust either.

**The correct statement.** The supplier INTERFACE can be specified, and the package's own four-item contract is that specification. The EXISTENCE of an independently qualified supplier remains OPEN and BLOCKING, because nothing in the tree satisfies the contract. "Answered as a requirement" and "satisfied" are different states, and the front matter, section 0 and section 4 must each say which one is meant.

## 3. Requirements that are not corrections

**RQ7, the equivalence arm.** The `alpha = 0` cross-check of C12 against `travelling_waves` at a relative `1e-15` is accepted. The condition is WHERE it may be exercised: on declared well-conditioned fixtures only, and never near a singular point. Near `beta d = n pi` both implementations lose the same digits, so their agreement there is a property of the fixtures and not evidence about either implementation.

**RQ5, the grade ceiling, restated so it cannot be misread.** Grade 2 is the ceiling for the evidence a software-only test can produce here. A pass at grade 1 or grade 2 is never a physical validation, and no arm at either grade may be reported as one.

**RQ8 and RQ1, the multi-plane route.** Deferred, not rejected. The counting in the package's section 2 is what defers it: at `N = 3` the system is exactly determined and nonlinear in `g` with no residual to rank multiple solutions, and at `N = 4` two real redundancies exist and therefore a residual a two-plane record can never have. That is an argument for a separate capability with its own gate name, not an argument for foreclosing it.

## 4. What remains open and blocking after this ruling

The package's section 9 list stands, one item of it now specified in more detail than it was:

1. **A gamma supplier carrying all five items** of the contract in the package's section 4 as `V9.2` revises it: a band, a per-frequency uncertainty, a declared 2x2 real covariance of the product `G = g d`, structured lineage as a set of source-record identities, and a label. **OPEN, blocking.**
2. A declared noise model with provenance. **OPEN, blocking.**
3. A declared conditioning budget `K`, with no default and frozen before grading (`V9.3`). **OPEN, blocking.**
4. The uncertainty of the separation, settled at the level of the product `G`. Its treatment is now ruled (`V9.4`); the supplier that must declare it does not exist. **OPEN, blocking as an input.**
5. A record of rank 2. **OPEN, blocking, and a measurement rather than a declaration.**

## 5. What C12's frozen specification will contain once the revision is accepted

1. Architecture C only, with the multi-plane route deferred and named.
2. The two exact inversions with `2 sinh(gd)` as the determinant, the near-plane reference, and the written relationship to `emfit/ports.py:681`.
3. The five-item supplier contract of `V9.2`, with the covariance at the level of the product `G`.
4. The conditioning band from a declared `K` with both edges computed on the actual matrix, the absolute amplification reported beside the relative figure, and the shipped heuristic explicitly excluded from the acceptance tests (`V9.1b`).
5. The covariance chain of `V9.4`, from `Sigma_G` through the joint `Sigma_A` to `Sigma_R` and the polar report.
6. The refusal table of the package's section 8, with the lineage codes of `V9.2`.
7. Grade 2 as the stated evidence ceiling, with the five mutations and the three C12-only arms.

## 6. What this ruling does not authorise

1. No C12 module, no C12 test file, no C12 record.
2. No physical acquisition, and no campaign.
3. No promotion of any label: MEASURED remains absent from the tree for `alpha`, for `beta` and for the noise model, and no ruling can supply it.
4. No edit to the frozen surface `emfit/ports.py`. Its `travelling_waves` stays as it is, and its `suggest_probe_spacing` stays as it is, its docstring included (`V9.1`).
5. No relaxation of R12: a design document is CODE, ALGEBRA or MODEL/SYNTHETIC, and this one carries no number that is not arithmetic on a declared model.
