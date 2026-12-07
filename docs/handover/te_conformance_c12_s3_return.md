# TE conformance return - C12 curvature cross-term, s^4 -> s^3, and the governed regeneration under it

| field | value |
|---|---|
| status | **CONFORMANCE RETURN, NOT A GATE CLAIM.** The conditions of the accepted disposition are executed, the correction is committed separately from the regeneration, and four findings are put to the TE for adjudication. No gate has passed and the C12 near-null gate stays **OPEN** |
| governing input | the TE disposition on the C12 curvature cross-term: **ACCEPT WITH CONDITIONS, exponent `s^3`**. The exponent, the mixed normalization that produces it, and the four conditions on how the correction is to be landed are taken from that disposition and are not re-derived here |
| what the disposition authorised | the correction of the exponent in the curvature channel; a certificate that measures the algebra and returns no verdict; a regeneration of the governed artefact into a **NEW** version with the old one preserved byte for byte; and the honest labelling of the acceptance tolerance as an engineering tolerance |
| what the disposition withheld, and is therefore not done | no change to the tolerance *method* (`k = 2` upper standard errors, fixed from `p`, `N`, `k` alone); no re-instantiation of the acceptance band after seeing the new observation; no overwrite of the historical governed artefact; no edit to the three stale consumers of the old convention (finding **F3**), each of which was left untouched on purpose; and no gate acceptance |
| labels | four only: **CODE**, **ALGEBRA**, **MODEL/SYNTHETIC**, **MEASURED**. MEASURED appears in this document only as a statement of absence: no physical `alpha`, `beta` or curvature has been measured anywhere in this work |
| arithmetic provenance | every number in sections 3, 4 and 7 is pasted from output of `experiments/c12_curvature_certificate.py` or `experiments/c12_governed_coverage.py`, the latter recorded at `evidence/logs/c12_governed_coverage_s3.log`. A number introduced for the first time in prose is labelled ALGEBRA and carries its one-line derivation. Nothing here is quoted from memory |
| expansion convention | the error channel is expanded in the gradient perturbation, whose scale is `s = 1.005037312740e-02` on the fixture used throughout. Because `a_error` already carries one factor of `s` while `second` and `third` are expressed per unit `u`, the expansion is **mixed-normalization**, and the cross-term exponent is `s^3` and not `s^4`. Section 1 states this in full, because it is the single fact that decides the whole family of stale-`s^4` sweeps |
| what this document is not | not a design package, not a specification, not a review request. It is a return against conditions already ruled on, and it exists so that the four findings in section 8 can be adjudicated without re-reading the code |

## 0. The commits this return describes

**The correction and the regeneration are separate commits, because the disposition required the code correction to be committed on its own before the governed artefact was regenerated under it.** A single commit carrying both would make it impossible to verify that the artefact was produced by the corrected code and not beside it.

| what | commit | content |
|---|---|---|
| the tolerance proposal | `956c08a` | 6 files, 1073 insertions. The predeclared two-upper-standard-error band, frozen, and the near-null gate deliberately left OPEN |
| the certificate harness | `a110cc0` | 1 file, 524 insertions. Write-free, deterministic, and it returns no verdict: it prints measured residuals and contains no PASS or FAIL token |
| the correction | `563fe53` | 4 files, 437 insertions, 61 deletions: `emfit/c12_inversion.py`, `experiments/c12_curvature_certificate.py`, `tests/test_c12_curvature_certification.py` (new), `tests/test_c12_error_channel.py` |
| the regeneration | `0a8c9e3` | 11 files, 6613 insertions, 280 deletions. The new governed artefact, the historical one kept byte-exact, the provenance record, and the new log |

This document is not in any of them. It is written after the work it describes, and it makes no claim about its own bytes.

## 1. The convention, and the one distinction that decides the whole stale-`s^4` sweep

**The cross term is `3 s^3 (a c^T + c a^T)` in `a_error` units, and `6 s^4 (A c^T + c A^T)` in `u`-derivative units. Both are correct. They differ because the operand differs, and a sweep that does not distinguish the two unit systems will produce false positives.**

The error channel is expanded with the perturbation measured by its own scale `s`. The three components are stored in **different normalizations**: `a_error` carries one factor of `s`, while `second` and `third` are declared per unit `u`. When the variance of the channel is assembled from these mixed operands, each moment of the standard normal contributes with the exponent it actually carries, and no others:

| contribution to the variance | factor in `a_error` units | where the number comes from |
|---|---|---|
| linear against linear | order 1 | `E[z^2] = 1`, and `a_error` already carries its own `s` |
| linear against cubic (the cross term) | `3 s^3` | one `s` from `a_error`, two from the third-order component, times the fourth moment `E[z^4] = 3` |
| quadratic against quadratic | `2 s^4` | `E[z^4] = 3`, minus the `1` already accounted for by the mean, i.e. `3 - 1 = 2` centring |
| cubic against cubic | `15 s^6` | `E[z^6] = 15` |

ALGEBRA: each row is the moment of the standard normal that multiplies the product of the two component orders, and the `s` power is the sum of the `s` powers carried by those two operands. The linear component carries one `s`; the quadratic carries two; the cubic carries three. A linear-against-cubic product therefore carries `1 + 3 = 4` factors of the perturbation in the `u` normalization, but only `3` in `a_error` units, because one of them is already inside `a_error`. That single bookkeeping step is the entire content of the correction.

**The two unit systems, side by side, so that neither is mistaken for the other:**

| unit system | the operand | the correct cross term | the shipped consumer |
|---|---|---|---|
| `a_error` (s-carrying) | the error channel, perturbation already scaled | `3 s^3 (a c^T + c a^T)` | `emfit/c12_inversion.py`, **corrected** at `563fe53` from `s^4` |
| `u`-derivative | the gradient of the model in `u`, no `s` folded in | `6 s^4 (A c^T + c A^T)` | `experiments/c12_governed_coverage.py`, where `a_lin = coef[0]`; **already correct**, unchanged |

**The second row is why the governed driver's `s^4` was never a defect.** It consumes the linear coefficient `coef[0]` directly, so the missing factor of `s` is supplied by the moment rather than by the operand. Any future sweep for stale `s^4` must therefore classify each site by the normalization of its operand before it changes anything. A sweep keyed on the string `s**4` alone would have "fixed" the driver and introduced the defect it was looking for.

## 2. The source diff

The correction touches one functional line in the shipped module and the machinery that measures it. It is 437 insertions against 61 deletions across four files, and the insertions are dominated by the certificate's refactor rather than by the exponent itself.

| file | what changed |
|---|---|
| `emfit/c12_inversion.py` | the curvature cross-term exponent, `s^4` -> `s^3`, in the `a_error` assembly. This is the whole behavioural change. Module digest after the change: `a4de9cfb5b6f94aab06ae4d26e2073fd125c64a0cbaf7595f9426cf3edeed633` |
| `experiments/c12_curvature_certificate.py` | restructured from a script with an unimportable `main()` into a set of importable functions - `build_fixture`, `forward_err`, `Moments`, `moment_variance`, `curvature_block`, `closed_form_variance`, `_rebuild_a_error`, `_outer_batch`, `_sym_batch` - so that the test can measure the same objects the report prints. A new **EXPANSION AND UNITS** section states the convention of section 1 in the certificate itself. Still write-free, still deterministic, still zero PASS or FAIL tokens |
| `tests/test_c12_curvature_certification.py` | new. Five arms, 0.68 s |
| `tests/test_c12_error_channel.py` | the pre-existing curvature assertion corrected from `s^4` to `s^3`. See section 6, which is a finding in its own right and not a routine test update |

No other file in the tree was touched. In particular the governed driver, the phase probe and the covariance-identity document were deliberately left alone; section 8 finding **F3** records each of them and the reason.

## 3. The certificate output

The certificate measures the algebra along four independent legs. Each leg prints a residual; none of them returns a verdict, and a reader who wants a verdict must supply the threshold, which is the point.

**L1, the exponent, against an independent quadrature.** A synthetic cubic is integrated against a 20-node Gauss-Hermite rule, which knows nothing about the closed form.

| form tested | relative residual |
|---|---|
| `s^3` | **2.682801e-16** |
| `s^4` | **1.499586e-04** |

The two forms are separated by twelve orders of magnitude, so this leg discriminates. **It discriminates only because the fixture's `sigma_u = 1.005037312740e-02` is not 1**: at `s = 1` the two forms are `np.array_equal`, because the only thing distinguishing them is one power of a scale that has been set to unity. A future fixture that normalizes `s` to 1 would silently destroy the discriminating power of this leg.

**L2, the finite-difference truncation floor.** Second and third differences of the same function, so that the algebraic legs below are not read as claiming more precision than the discretization supports.

| difference | relative residual |
|---|---|
| second (d2) | **3.911784e-04** |
| third (d3) | **4.149671e-04** |

These are a floor, not an error. Legs that agree to better than this are agreeing within the truncation the fixture itself imposes.

**L3, `a_error` against two stencils in `u`.** This leg measures the normalization of section 1 rather than the exponent.

| comparison | relative residual | reading |
|---|---|---|
| `a_error` against a 5-point stencil in `u` | **9.472025e-11** | `a_error` is the gradient to within `1e-10`, i.e. it is a correctly formed first-order object in its own units |
| `a_error` against `de/du` directly | **9.849879e+01** | the two differ by a factor `1/s`. ALGEBRA: a pure scale mismatch of `1/s` produces a relative deviation of `1/s - 1`, and `1/1.005037312740e-02 - 1 = 98.49879` against a measured `98.49879`, agreement to seven significant figures |

The second row is the measurement that makes section 1 checkable rather than asserted: the operand really does carry exactly one factor of `s`, and it carries no other.

**L4, the public output only.** Nothing internal is touched; the leg reads the shipped block and compares it to each analytic form.

| quantity | value |
|---|---|
| max abs(public block - analytic s^3) | **3.801060e-20** |
| max abs(public block - analytic s^4) | **1.107603e-06** |
| norm(cross_s4) / norm(cross_s3) | **1.005037312740e-02** |

The third row is the cleanest statement in the whole package. ALGEBRA: the ratio of the two candidate cross terms is `s^4/s^3 = s`, and the measured ratio is `1.005037312740e-02`, which is `s` to every digit the fixture fixes. The exponent correction is therefore not an inference about an intermediate quantity: it is visible in the ratio of two norms of the public output.

## 4. The negative control

The disposition made this a hard condition, on the grounds that a test which cannot fail is not evidence. It was executed as a self-restoring subprocess: the module was reverted to `s_curv ** 4` in a throwaway copy, the suite was run, and the original bytes were restored and re-verified by `sha256`.

| step | outcome |
|---|---|
| revert to `s_curv ** 4` | the suite reports `..F..`; arm 3 fails with `public block differs from the s**3 block by rel 1.175405e+00`; return code 1 |
| restore | `sha256` verified back to `a4de9cfb5b6f94aab06ae4d26e2073fd125c64a0cbaf7595f9426cf3edeed633`; suite green again; throwaway deleted |

The failure message is the one arm 3 of section 5 is designed to produce, and it produces it by comparing public output against the analytic `s^3` block, not by comparing a constant to a constant.

## 5. An honest limitation about the test's coverage

**Only one arm in five is coupled to the shipped exponent. This is stated here rather than left to be discovered.**

| arm | what it exercises | coupled to the shipped exponent? |
|---|---|---|
| 1 | the certificate's own exponent-parameterised copy | no: it takes the exponent as an argument, so it passes under either |
| 2 | the moments of that copy | no, same reason |
| 3 | **end to end, public output against the analytic `s^3` block** | **yes**: this is the arm that fails in section 4 |
| 4 | the closed-form variance of that copy | no, same reason |
| 5 | the structural report | no: it contains no assertions |

The consequence is that a reversion of the shipped exponent would be caught by exactly one assertion, so arm 3 is load-bearing and must not be weakened or made conditional. It is worth stating plainly that four of five arms are a regression net around the *certificate*, not around the *module*.

## 6. The old test was pinning the bug, and it was a transcription rather than an independent derivation

**This is the finding that most changes how the correction should be read, and it is not a routine test update.**

The pre-existing assertion `tests/test_c12_error_channel.py::test_curvature_is_declared_and_additive` failed against the corrected module with a deviation of **101.33788996027587**, which is of the order of `1/s` rather than of `s`, so it is consistent with the two forms being separated by the scaling the convention differs by. It failed because it had been written by copying the implementation term for term: the same order of terms, the same coefficients, the same symmetrised-outer idiom, and its own local `a` re-implementing `a_error`.

| what was believed | what is the case |
|---|---|
| the repository held two independent derivations that agreed, and the correction breaks the agreement | the repository held one derivation and a test that transcribed it. There was no second witness to lose |

The test's docstring, expected value and assertion message were corrected to `s^3`. **The tolerance was not loosened**: it remains `1.0e-5`, and the corrected assertion now passes at **9.292e-09**, seven orders inside it.

The general lesson, offered because it will recur: a test that is written by transcribing the implementation it tests cannot detect an error in that implementation, and its agreement is evidence about typing speed rather than about the algebra. The certificate of section 3 is the answer to that failure mode - it re-derives from quadrature and from stencils, not from the module.

## 7. The regenerated artefact

The governed artefact was regenerated from the corrected commit `563fe53`, into a new version, with the historical bytes preserved.

| artefact | `sha256` | bytes | status |
|---|---|---|---|
| `artifacts/c12_governed/coverage.json` | `e46e1594f0130585d7f4aab3889417fb48284ccdfb2c693cd5e2551aaeae0a81` | 58734 | current; byte-identical to the v2 file below |
| `artifacts/c12_governed/coverage_v2_curvature_s3.json` | `e46e1594f0130585d7f4aab3889417fb48284ccdfb2c693cd5e2551aaeae0a81` | 58734 | the named version of the current result |
| `artifacts/c12_governed/coverage_v1_curvature_s4_superseded.json` | `0cd75e9afce5f639195493a55e46c034c4a32e05b0641b13926eac6584dba67b` | 58726 | historical, **byte-exact**, superseded and not erased |
| `artifacts/c12_governed/nearnull_band.json` | `e99fdec166cec1352a300b079972a5c05ef44b73399214c38419193de38dad76` | unchanged | the frozen band, untouched |
| `artifacts/c12_governed/coverage_v2_provenance.json` | `1c3a42123f389d6e8b0827ba4f1acd672a66c3f634500f8e7b9b8410a030ef7d` | 96085 | 14 sections, every internal claim checked against the artefacts it names |
| `evidence/logs/c12_governed_coverage_s3.log` | `ea774f51f09d7134fd045b9d653d4f016d8dff965dbb01afc1f56d5375adf080` | new | the run that produced the current artefact |
| `evidence/logs/c12_governed_coverage.log` | `525de18c1cf5e1946626a5257b5506f64f3a99ab1ae5a76b80015c64774557fd` | untouched | the historical run log |

The verdict inputs, both inside the frozen predeclared band `[0.8694864052771173, 0.8900556977709612]`:

| | observed coverage | `p_primary` | `z` |
|---|---|---|---|
| historical, under `s^4` | 0.8855234375 | 0.8797710515240392 | 1.118635651213058 |
| current, under `s^3` | 0.8853046875 | 0.8797735417416143 | **1.0760965118497758** |

Test state: 53 passing across the five C12 test files - `test_c12_nearnull_tolerance.py` 11 (was 7, plus four new arms), `test_c12_curvature_certification.py` 5, `test_c12_error_channel.py` 9, plus the inversion and beta-supplier files.

## 8. The four findings the TE must adjudicate

### F1 - `p_primary` is curvature-dependent, so the second branch of the disposition applies

The disposition asked that `p_primary` be identified rather than assumed. It has been. **`p_primary` is `s8_exact_model_coverage.cubic.A_sens.p.median`**, the model-exact coverage of the declared cubic model on the `A_sens` axis, which consumes the curvature channel and therefore moves when the exponent moves.

| quantity | historical | current | movement |
|---|---|---|---|
| `p_primary` | 0.8797710515240392 | 0.8797735417416143 | abs 2.490217575035203e-06, rel 2.8305291140477576e-06 |

It is **distinct** from `scaled_chi2_one_dof()` = 0.8797616593431027, the pure `chi2_1` reference. That reference was never the primary and was not substituted for it.

**The decision taken, which is a proposal and is reversible:** the **frozen** predeclared band was kept and applied to the new observation. Re-instantating a band *after* seeing the new observation would destroy its predeclared character, which is the only property that makes it a test of anything.

The decision is defended analytically rather than by appeal to the outcome. ALGEBRA: with `SE = sqrt(p (1 - p) / N)` and `N = 4000`, `p` near 0.8798, the movement of `p` by `2.49e-06` moves the standard error by well under `1e-6`, against a halfwidth of `1.028464624692194e-02`. The shift is five orders below the quantity it would have to perturb. **The verdict cannot turn on this movement**, and the band would have to be wrong by five orders of magnitude for it to do so.

Verdict invariance, stated explicitly: both the historical and the current observation sit inside the frozen band.

### F2 - the governed driver is not byte-reproducible, by construction, and governance should stop testing for it

`experiments/c12_governed_coverage.py:1194` writes `"wall_time_s": float(wall)` **into the artefact**. The wall time differs on every run, and its digit count varies, so the file's `sha256` changes on every run even when every other byte is identical.

| measurement | result |
|---|---|
| runs A, B and the committed artefact, deep-compared | equal, with **exactly one** differing path: `/wall_time_s` |
| observed artefact size across runs | 58734 and 58735 bytes, varying with the digit count |

This is recorded in `coverage_v2_provenance.json` under `reproducibility_limits`. The consequence for governance is not that the driver is unreproducible; it is that **the correct reproduction check is content equality modulo `wall_time_s`**, and a `sha256` equality check would report a false failure on every honest run. A checker that a correct pipeline can never pass is worse than no checker, because it trains its readers to ignore it.

### F3 - three stale consumers of the old convention were left untouched, deliberately, and each needs a decision

Each of these still encodes the superseded convention. None was changed, and the reason in each case is blast radius rather than doubt about the correction.

| site | what it carries | why it was left | what it needs |
|---|---|---|---|
| `experiments/c12_error_channel.py:14,248` | CHECK 4's hardcoded `s^4` assembly | writes nothing, but it is cited as evidence by `docs/design/c12_composite_sensitivity_sign_derivation.md:279`, so it now validates the superseded convention | a decision on whether a non-writing check may be corrected without a re-derivation of the document that cites it |
| `experiments/c12_phase_path_probe.py:318-322` | `6 s^4 qa qc` in `a_err` units, a factor `1/s` too large | it **writes** `artifacts/c12_phase_probe/`, whose cached `errors_n4000.npz` (`ddbcf29325bcb9ee13563b17cd8be2766d0bd07132563e26689ca59eb87c5991`) is an **input** to the governed pipeline and is imported by `c12_governed_coverage.py:69`. Editing the generator would desync the cached inputs from their source | a regeneration decision: correct the generator, regenerate the cache, and re-run the governed pipeline under the new cache. Not a one-line fix |
| `docs/design/c12_covariance_identity.md:263,295,448,580` and `docs/design/c12_uncertainty_derivation_roadmap.md:78` | the text `3 s^4 (a c^T + c a^T)` | these sites also publish **numeric closures** (`1.0072989426816643`, `9.785677017797382e-07`) computed from the document's own coefficients. A symbol-only substitution would leave those numbers unattributable to any derivation | a recompute decision, not a substitution |

**The unit discrimination of section 1 governs all three rows.** The correction is `3 s^3` only where the operand is `a_error`. In `u`-derivative units the correct form is `6 s^4`, and the governed driver's `s^4` is correct as written. A sweep that does not classify by normalization will damage the second case while fixing the first.

### F4 - the tolerance document was amended, and the amendment narrows what the band claims

`docs/design/c12_nearnull_tolerance.md` (234 lines) gained a section titled *This is an engineering tolerance, not a 95 % test*. It states, in terms, that the band is **not** a distribution-free 95 % confidence interval, that *a bound on a standard error is not a bound on a tail*, and that it is a **pre-declared two-upper-standard-error engineering tolerance, fixed from `p`, `N` and `k` alone**. The method was not re-derived, as the disposition required.

The distinction matters because `k = 2` alone gives no 5 % false-rejection rate without a distributional argument, and the tree does not supply one. What the band is entitled to claim is a defensible engineering threshold that was fixed before the observation was seen; what it is not entitled to claim is a test with a stated false-rejection probability.

## 9. What is not claimed

1. **No gate has passed.** The C12 near-null gate remains OPEN pending review of the regenerated result. This document does not close it.
2. **Nothing is MEASURED.** No physical `alpha`, `beta` or curvature has been measured. Every number here is CODE, ALGEBRA or MODEL/SYNTHETIC.
3. **The band is not a 95 % test**, for the reason in F4. It is a predeclared engineering tolerance.
4. **The certificate returns no verdict.** It prints residuals in four legs and contains no PASS or FAIL token. Thresholds are the reader's to supply.
5. **Four of the five test arms are not coupled to the shipped exponent** (section 5). Arm 3 is load-bearing and is the only one the negative control exercises.
6. **The governed artefact is not byte-reproducible**, and cannot be made so while the wall time is written into it (F2). Content reproducibility modulo `wall_time_s` is the claim that holds.
7. **Three consumers of the old convention are still stale** (F3), each with a stated blast radius, and none of them is fixed by this return.
