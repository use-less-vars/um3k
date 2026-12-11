# C12 governed artefact -- measured lineage v1 -> v4, and the claims it overtakes

| field | value |
|---|---|
| status | **MEASUREMENT RECORD, NOT A RULING.** It overtakes `docs/handover/te_conformance_c12_s3_return.md` by naming it, not by editing it: that file stays byte-exact. Five findings are put to the TE as **F5-F9**, and none of them is decided here |
| measured at | commit `9a8c334` (2026-12-07). All seven files in `artifacts/c12_governed/` are tracked and unmodified at that commit |
| why it exists | the earlier return's section 7 describes an artefact generation that no longer exists, and four further numbers in it do not survive recomputation. Its findings F1-F4 are **not** retracted; F1's own figures are re-verified correct below |
| arithmetic provenance | every number is pasted from a measurement run over the JSON itself at `9a8c334` - `json.load`, `repr()`, `hashlib.sha256`. Nothing is quoted from memory and nothing is copied from the document this overtakes |
| a limit, disclosed | two long path listings were truncated at the tool's output limit. The v1->v2 changed-leaf list was re-enumerated in full before any value was quoted from it; one substring-union **count** is exact while its path listing was not printed in full. Both are stated where they occur |

## 0. What overtook section 7, and when

Section 7 was **accurate when it was written**. The artefact it describes is the one committed at `0a8c9e3`. It was then overtaken twice, and the same file was regenerated under each ruling:

| commit | what it did | effect on section 7 |
|---|---|---|
| `941e1e7` | retired the spurious mean term `3 c_k s^4` (ruling R1) | `coverage.json` was replaced by v3; section 7's `sha256` and byte count became false for that path |
| `8b1934f` | stored the band verdict for all three branches (ruling R3) | `coverage.json` was replaced by v4; two artefact generations now exist that section 7 does not name at all |

So section 7 was true for the artefact of `0a8c9e3` and false from `941e1e7` onward. It is not edited. A point-in-time exchange that is rewritten to match a later conclusion stops being evidence of anything, which is the rule `docs/handover/README.md` states and the reason this file exists as a separate record.

## 1. The four generations, measured

| gen | file | bytes | `sha256` | flat leaf count | what changed it |
|---|---|---|---|---|---|
| v1 | `coverage_v1_curvature_s4_superseded.json` | 58726 | `0cd75e9afce5f639195493a55e46c034c4a32e05b0641b13926eac6584dba67b` | 1072 | the original governed run, under the superseded `s^4` curvature channel |
| v2 | `coverage_v2_curvature_s3.json` | 58734 | `e46e1594f0130585d7f4aab3889417fb48284ccdfb2c693cd5e2551aaeae0a81` | 1072 | `0a8c9e3`: the exponent correction, `s^4` -> `s^3` |
| v3 | `coverage_v3_mean_bonly.json` | 56468 | `c3d34c2ec3dd2a767bfa0ae19a4ce3ae26b1b3108224c1e56d4402c5b7eeb78e` | 1033 | `941e1e7` (R1): retraction of the mean term |
| v4 | `coverage_v4_all_branches.json` | 57557 | `a230971340047080935fba396199da0a5a77de670fcf25b486395cdc810a32f6` | 1051 | `8b1934f` (R3): band verdicts for all three branches |
| current | `coverage.json` | 57557 | `a230971340047080935fba396199da0a5a77de670fcf25b486395cdc810a32f6` | - | byte-identical copy of v4 |
| v7 | `coverage.json` | 76558 | `b3528876957c71b53bdd39fd6a8478b82fa877759009bc77a402d046d287ec7e` | 1257 | `c816087`: three labelled `retired_term_sensitivity[diagnostic_NOT_a_governing_test]` blocks (24 leaves) + extended `sources.mu_stated`; CURRENT CANONICAL — first record whose content cannot be compared to its predecessor by digest alone because `wall_time_s` is inside the hashed bytes |
| band | `nearnull_band.json` | 2244 | `e99fdec166cec1352a300b079972a5c05ef44b73399214c38419193de38dad76` | - | untouched since the tolerance proposal `956c08a`; see F7 |
| prov | `coverage_v2_provenance.json` | 128603 | `efc565f2213a742242f514e998ded7d4b7d9af5cfc4f49425b1373b869be27fc` | - | rewritten twice; still carries the `v2` filename |

> **SUPERSEDED 2026-12-11 (TE ruling on DR-72):** the `current` row above records the state as of its own date. `coverage.json` is now the v7 record, 76,558 B, sha256 `b3528876957c71b53bdd39fd6a8478b82fa877759009bc77a402d046d287ec7e` (v6 reviewed `eff7d101…` plus the three labelled retired-term diagnostics and the extended `sources.mu_stated`), so it is no longer byte-identical to v4 `a2309713…` / 57,557 B; that file is unchanged and remains the historical anchor under `coverage_v4_all_branches.json`. The leaf-count arithmetic just below is a v1..v4 statement and is unaffected. Nothing above is edited. See `docs/design/defect_register.md` DR-72.

Leaf counts satisfy the diffs: `1072 - 39 = 1033` and `1033 + 18 = 1051`.

### The three transitions

| transition | added | removed | numeric leaves changed | effect on the two verdict inputs |
|---|---|---|---|---|
| v1 -> v2 | 0 | 0 | **210** | `p_primary` 0.8797710515240392 -> 0.8797735417416143 (|delta| 2.490217575035203e-06); observation 0.8855234375 -> 0.8853046875 (|delta| 2.1874999999993427e-04) |
| v2 -> v3 | 0 | **39** | **20** (2 strings + 18 `bias_m` leaves) | **none**: both inputs bit-identical; see F5 |
| v3 -> v4 | **18** | 0 | **0** (only `wall_time_s` differs) | none; the 18 additions are categorical strings; see F8 |

`wall_time_s` is excluded from every "changed" count above and is reported here instead: 3.186223339056596 (v1), 2.023026841983665 (v2), 3.487774298992008 (v3), 5.598239780054428 (v4). This is the known F2 property: the driver writes a timer into the artefact, so no two runs can share a `sha256`.

## 2. Section 7, claim by claim

| # | section 7 says | measured at `9a8c334` | status |
|---|---|---|---|
| 1 | `coverage.json` = `e46e1594...`, 58734 B, "current; byte-identical to the v2 file below" | `a2309713...`, 57557 B, byte-identical to `coverage_v4_all_branches.json` | **overtaken**; `e46e1594...` is now `coverage_v2_curvature_s3.json`, two generations back |
| 2 | `coverage_v2_curvature_s3.json` = `e46e1594...`, 58734 B | same | holds |
| 3 | `coverage_v1_curvature_s4_superseded.json` = `0cd75e9a...`, 58726 B, byte-exact | same | holds |
| 4 | `nearnull_band.json` = `e99fdec1...`, "the frozen band, untouched" | same | holds as to bytes; the file's own self-description is stale - see F7 |
| 5 | `coverage_v2_provenance.json` = `1c3a4212...`, 96085 B | `efc565f2...`, 128603 B | **overtaken**; it has been rewritten twice and carries both supersession annotations in place |
| 6 | `z` = 1.0760965118497758 (current), 1.118635651213058 (historical) | both reproduce **exactly**, but by a formula the row does not imply | **misleading as printed** - see F6 |
| 7 | "53 passing across the five C12 test files" | **62 passed in 4.41 s across six files** | **overtaken**; the sixth file is `test_c12_curvature_certification.py`, added by the correction itself |
| 8 | the table names five artefacts | seven exist | **incomplete**; `coverage_v3_mean_bonly.json` and `coverage_v4_all_branches.json` are unmentioned |
| 9 | "The verdict inputs, both inside the frozen predeclared band" | observation 0.8853046875 inside `[0.8694864052771173, 0.8900556977709612]`, margin to the upper edge 0.004751010270961142 | holds |
| 10 | F1: the movement is "five orders below" the halfwidth | 3.616 orders | **overstated**; conclusion unaffected - see F9 |

> **SUPERSEDED 2026-12-11 (TE ruling on DR-72):** the `status` column records a point-in-time verdict at the commit named in this section's heading, and it is now itself stale - row 1 especially: the canonical `coverage.json` is not `a2309713…` any more either, it is the v7 record, 76,558 B, sha256 `b3528876957c71b53bdd39fd6a8478b82fa877759009bc77a402d046d287ec7e` (v6 reviewed `eff7d101…` plus the three labelled retired-term diagnostics and the extended `sources.mu_stated`). `a2309713…` / 57,557 B is unchanged and remains the historical anchor under `coverage_v4_all_branches.json`, and `e46e1594…` / 58,734 B is still `coverage_v2_curvature_s3.json`. No row is edited. See `docs/design/defect_register.md` DR-72.

**F1's own figures survive re-measurement unchanged**: `p_primary` 0.8797735417416143, movement 2.490217575035203e-06 absolute / 2.8305291140477576e-06 relative, the pure `chi2_1` reference 0.8797616593431027, and the identity of `p_primary` as `s8_exact_model_coverage.cubic.A_sens.p.median` (the mapping is also recorded in `nearnull_band.json` under `key_paths.p_primary`).

## 3. F5 - the mean-term retraction could not have moved the verdict, and is inert on every verdict input

**Measured.** v2 and v3 agree bit-for-bit on `p.median`, on all 32 `p_per_bin` values, on the observation, on `sd_coverage`, `sd_Y`, `naive_binomial`, `design_effect`, `reference`, `z` and `band_2sd_proposal_only`, and on every leaf of the `S7_independence_and_tolerance` tolerance tree. The retraction moved nothing that the band test consumes.

**What it did move.** It removed 39 leaves - the 13 `mu_stated` diagnostic leaves across 3 axes - rewrote two provenance strings, and re-derived 18 `bias_m` leaves. Those moved by about `6.4e-08` absolute: at the A-SENS near-null branch, 0.000699174047169216 -> 0.0006992382918278847, relative `9.2e-05`.

**The two rewritten strings are the evidence that the term was wrong, and they are the durable part of the change:**

- `S7_independence_and_tolerance.estimators.bias`: `m(v) = (b.v) s^2 + 3 (c.v) s^4` -> `m(v) = (b.v) s^2`
- `sources.mu_stated`: now reads `RETIRED: no mean, E[u^3]=0; 3 c_k s^4 quartic moment not E[e]; superseded by mu_k=b_k s^2; never reinstate` (followed by a pointer to the derivation document)

The algebra is the point and it stands on its own: `mu_k = b_k s^2 + 3 c_k s^4` puts a quartic moment into a **mean**. For a symmetric perturbation `E[u^3] = 0`, so no third-moment term can enter a mean at any order. Retiring it was correct regardless of its numerical size.

**An inference, labelled as one.** That the retraction *could not in principle* have moved `p_primary` follows from what was retracted: `mu_stated` is a stated mean prediction carried for the mean-mismatch diagnostic, while `p` is a model-side coverage of the declared cubic model. The invariance is **measured**; the structural reason for it is inferred from the block labels and from the fact that only that block was removed. It is checkable by reading the driver's coverage path, which this record did not do.

**The rule this establishes, and it is the same species as the earlier return's section 6.** A correction whose numerical effect on the verdict is exactly zero is not evidence about the verdict, and must never be cited as having improved it. Section 6 makes this point about a test that could not fail; this is the code-side version of the same trap. R1 must be cited as *retracting a wrong term*, never as *moving the gate*.

**The gate's indifference to the mean law is itself a finding, and it is recorded here rather than left implicit.** The near-null
gate's outcome does not depend on whether the mean law is correct: the retraction was measured to move no verdict input at any bit.
A gate that returns the same answer whether one of its inputs is right or wrong is not testing that input. This is the
completeness-claim problem at the level of the artefact, and the statement it licenses is narrow but useful: **the near-null result
is a statement about coverage under the declared covariance, and is not a statement about the mean law.** Any future claim of the
form "the mean law is validated by the near-null gate" is false, and this paragraph is the reason. Ruled correct as stated.

## 4. F6 - there are two `z` conventions, and section 7's `z` is not reproducible from the numbers printed beside it

Both numbers in that table are exact. They are exact answers to two different questions, and the row shows the inputs of one while quoting the output of the other.

| convention | formula | value | where it lives |
|---|---|---|---|
| artefact's own | `(obs - 0.8797616593431027) / 0.005019464424194281` | **1.104306692598403** | stored as `z` in the tolerance node; reference is the pure `chi2_1` value, scale is the empirical `sd_coverage` |
| frozen-band | `(obs - 0.8797710515240392) / 0.00514232312346097` | **1.0760965118497758** | section 7's F1 row; reference is the **v1-era** `p_primary`, scale is the predeclared `se_worst` |
| frozen-band, current centre | `(obs - 0.8797735417416143) / 0.00514232312346097` | **1.0756122525927732** | recomputed from the row as printed |

The third row is not a third convention. It is what the printed row's own two numbers yield, and it is listed only to size the disagreement.

The defect is narrow and it is not an arithmetic error: the `p_primary` column prints 0.8797735417416143 while the `z` beside it is computed against 0.8797710515240392. A reader who recomputes `z` from the two numbers in the same row gets 1.0756122525927732 and disagrees with the printed value in the fourth significant figure. The printed `z` is the better-founded quantity for a predeclared band test - the band is frozen around the earlier centre, so the frozen-band convention is the one the test actually uses - but the row does not say so.

**Consequence for every future citation:** a `z` from this work is meaningless unless it carries its `(reference, scale)` pair. Three defensible values exist for one observation, differing by 2.6 %.

**Ruling taken (F6): the row-as-printed convention is authoritative.** The resolved value is **1.0756122525927732**. The convention
is `z = (observation - p_primary_as_printed) / se_worst`, where `se_worst = halfwidth / k = 0.00514232312346097` and
`p_primary_as_printed` is the centre that appears in the same row. It is chosen because it is the only convention that does not
require reconstructing which generation the centre came from. The printed **1.0760965118497758** is preserved as historical: it is
`z` against the v1-era centre 0.8797710515240392, which was correct when the band was frozen and is no longer the centre printed in
any current row. The artefact's own stored **1.104306692598403** (`chi2_1` reference against the empirical `sd_coverage`) is **not**
superseded by this ruling; it answers a different question and remains the artefact's documented quantity. The 2.6 % spread is not
roundoff and is resolved by convention selection, never by averaging or by preferring the value that reads better. The verdict is
unaffected: membership of the frozen band is decided by the edges, not by the magnitude of `z`, and all three values describe the
same observation against the same edges.

## 5. F7 - `nearnull_band.json` is provenance-stale: it describes v1

This is the file that anchors the frozen band, and its own record of its input is two generations out of date.

| field | value | whose |
|---|---|---|
| `source_artefact.sha256` | `0cd75e9afce5f639195493a55e46c034c4a32e05b0641b13926eac6584dba67b` | **v1**, the superseded generation |
| `source_artefact.path` | `artifacts/c12_governed/coverage.json` | a path that no longer holds those bytes |
| `p_primary` | 0.8797710515240392 | v1's value |
| `observed` | 0.8855234375 | v1's observation |
| `recorded_z` | 1.118635651213058 | v1's observation against v1's `p_primary` and `se_worst` |

The file is internally consistent **with v1 and with nothing later**. Section 7's row 4 reads "the frozen band, untouched", and the bytes are indeed untouched - which is exactly why this happened: nothing rewrote it when the artefact under it moved twice.

**Does it matter for the verdict? No, and the reason is arithmetic rather than charitable.** The edges are functions of `(p_primary, N, k)` alone: `band_lo` 0.8694864052771173, `band_hi` 0.8900556977709612, `halfwidth` 0.01028464624692194 = `k * se_worst` with `se_worst` 0.00514232312346097 and `k = 2`, `n_draws = 4000`. `p_primary` has moved once, by 2.490217575035203e-06, which is 2.421296285013685e-04 of the halfwidth; recomputing the edges around the current centre would move them by that same 2.49e-06, against a present margin to the binding upper edge of 4.751010270961142e-03. **The observation's membership of the band is invariant to the staleness by a factor of 1908.**

**What must not happen.** This file must not be regenerated. Its predeclared character is the only property that makes it a test of anything, and re-instantiating it around the current centre after seeing the observation is precisely what the disposition withheld. The choice between leaving it in place with this record as its note, and re-issuing it under an explicit ruling with the superseded file preserved byte-exact, is the TE's. It is not taken here.

**Ruling taken (F7): the file stays as it is.** It has **not** been regenerated, and must not be, because rewriting the provenance
after the observation was seen is re-instantiation through the back door: the band's pre-declared character is the only property
that makes it a test, and a provenance edit that touches the same file at the same time erodes it while appearing harmless. Its
edges are valid and pre-declared; its provenance string is stale; both are true at once, and this record is the note that
reconciles them. A provenance-only amendment stated explicitly as not re-instantiation is deferred to the TE rather than taken
here, because that route risks slow erosion of the discipline. Re-issuing under a new file that names this one is appropriate only
if the band itself is ever amended.

## 6. F8 - sixteen of the eighteen new band leaves are guaranteed `FAIL` and carry no information

v4's only new content is 18 categorical strings, `diagnostic_band_would_be[branch=...]` for 3 axes x 3 surviving block keys x 2 branches. Their values are **16 `FAIL` and 2 `PASS`**.

**Measured provenance.** The comparison uses the module constants `CHI2_1_COVERAGE = 0.6827` and `COVERAGE_TOL = 0.05` - the fixed preregistered `chi2_1` band, quoted from `experiments/c12_joint.py:85-86`. That band is data-independent: no standard error, no halfwidth and no empirical `sd` enters it.

**The consequence is arithmetic, not opinion.** On the A-SENS model-centred near-null block the coverage is 0.8853046875, and `|0.8853046875 - 0.6827| = 0.2026046875 > 0.05`, so the comparison returns `FAIL`. It cannot return anything else for a near-null branch, because 0.6827 is the **strong-branch** reference. The two `PASS` leaves are both `zero_centred` / `pooled`, at 0.7245390625 and 0.72362109375, which happen to sit within 0.05 of the wrong constant.

So 16 of 18 are guaranteed, and the 2 that are not are coincidences of a comparison that does not apply. Nothing is misrepresented in words - the leaves are named `diagnostic_band_would_be` and the artefact's own `preregistered_band.label` reads "would be -- no verdict is issued here". The problem is a different one: a governed artefact that returns `FAIL` sixteen times is a tripwire for readers and for automated sweeps, and a later reader who greps for `FAIL` will find a failed gate that is not there.

**Question for the TE, not decided here.** Was R3's intent (a) a uniform statement of what the *preregistered* band would say for every branch, vacuity included - in which case this record stands as the note and nothing should change; or (b) a per-branch band - in which case the two branches that have no such band must say so rather than borrow the strong branch's, and v5 would have to change, with its own provenance duties. The two readings are indistinguishable from the committed artefact.

**Escalated (F8), with a recommendation of per-branch.** Two readings of R3 are indistinguishable from the committed artefact.
Under **(a) uniform vacuous diagnostic**, the artefact reports for every branch what the single preregistered strong-branch band
would say; the 16 `FAIL` leaves are then correct cross-reference, and the remedy is a relabel rather than a regeneration - for
instance separate `..._strong_band_reference_only` and `..._branch_band` keys. Under **(b) per-branch band**, each branch is
compared against its own reference, in which case the present leaves are a category mismatch displayed as a failure and v4 must be
superseded by a v5 computed per branch. The recommendation is (b), on the principle that a governed artefact should not report a
category mismatch as a test failure. The reason the two branches cannot share one band is arithmetic and measured: the strong
branch's reference is `0.6827`, while the near-null reference is the frozen centre `0.8797710515240392` (see F7); a single band
cannot be within 0.05 of both. Either path requires regenerating the artefact and therefore a supersede-and-repin cycle. **This
record states which was chosen only after the TE rules, and states nothing before then.**

## 7. F9 - one exponent word is too strong by 1.4 orders; the conclusion is not

F1 argues the `p_primary` movement is negligible and calls it "five orders below the halfwidth". Measured: `2.490217575035203e-06 / 1.028464624692194e-02 = 2.421296285013685e-04`, whose `log10` is `-3.616`.

So it is **3.6 orders**, not five. No conclusion depends on the word: the movement is 1/1908 of the present margin to the binding edge, and the band would have to be wrong by three orders of magnitude, not five, for the movement to matter. The exponent is still vast. But in a document whose authority rests on "nothing here is quoted from memory", an exponent that the numbers do not support is worth correcting rather than tolerating, and this record corrects it while leaving the argument intact.

**Held for the same TE pass.** This needs no independent decision - the corrected exponent is stated and the argument is unchanged
- but it is recorded here so that it is not lost to a tool-budget boundary, which is how the earlier "not started" note about the
certificate came to be wrong.

## 8. Test state at `9a8c334`

Six files match `tests/test_c12_*.py`. Running that selection: **62 passed in 4.41 s**. No failures, no errors, no skips, no xfails were reported at that selection. Per-file counts were not captured in this measurement and are not asserted here.

All seven files in `artifacts/c12_governed/` were hashed before and after that run and are **identical**: these tests do not mutate the governed artefacts. That is worth recording as a standing property, because a test suite that rewrites the thing it is testing would invalidate its own evidence.

## 9. What the TE is asked

F1-F4 stand as put by the earlier return and are not restated. Their numbers have been re-measured and hold.

**Closed by ruling in this round.** F5: R1 is to be cited as the retraction of a physically wrong term and never as movement of the
gate; the gate's indifference to the mean law is recorded as a completeness-claim observation. F6: the row-as-printed convention
(`z` against the `p_primary` printed in the same row) is authoritative, value 1.0756122525927732, with 1.0760965118497758 preserved
as historical. F9: the corrected exponent is 3.616 orders, argument unaffected.

**Three items remain open, and are sent as one packet.**

| # | question | recommendation |
|---|---|---|
| **F7** | the band file: leave it in place under this record, amend its provenance under an explicit ruling that this is not re-instantiation, or re-issue it under a new file that names it? | **leave**; the pre-declaration discipline matters more than provenance freshness for a file whose edges are correct |
| **F8** | was R3's intent a uniform vacuous diagnostic, or a per-branch band? Either answer forces a regeneration and a supersede-and-repin cycle. | **per-branch**; a governed artefact should not report a category mismatch as a test failure |
| **R5** | the wording still pending from the previous round | carried forward unchanged; its text is not restated here, because it was not re-read when this record was written |

**Not decided here, and not decided by this record: the C12 near-null gate. It remains OPEN.** No threshold is installed, no verdict
is issued, and nothing in this document should be read as a gate claim.
