# TE query - the governed driver's near-null mean still carries `3 c_k s^4`, and no test in the tree sees it

| field | value |
|---|---|
| status | **QUERY, NOT A FINDING.** One expression is put up for a provenance ruling. Nothing is asserted to be defective, no gate moves, and the C12 near-null gate stays **OPEN** |
| the ask | one question, stated in the next section: does `mu_stated = b_k s^2 + 3 c_k s^4` (`experiments/c12_governed_coverage.py:315-321`) stay in the governed driver as an evidence variant, or is `3 c_k s^4` retired from it as a mean term - and, either way, what happens to the two objects that carry the same term, the byte-pinned governed artefact and the S7 `bias_m` record |
| evidence base | the driver source as committed; the governed artefact `artifacts/c12_governed/coverage.json` (`e46e1594f0130585d7f4aab3889417fb48284ccdfb2c693cd5e2551aaeae0a81`); the run log `evidence/logs/c12_governed_coverage_s3.log`; the byte-pins in `tests/test_c12_nearnull_tolerance.py`; and four texts that already rule on this term (section 3) |
| what was executed for this document | `pytest tests/test_c12_*.py` (61 tests, exit 0) and `sha256sum` over the eleven governed and probe artefacts, before and after, byte-identical. **The governed driver was not run.** No artefact was regenerated, rewritten or reformatted |
| labels | **CODE** read from the committed source; **ALGEBRA** a one-line derivation carried in place; **MEASURED** a number pasted from a recorded artefact or log; **INFERENCE** a reading this document supplies and does not verify |
| superseded numbers | kept in place and annotated, never deleted, following `docs/handover/te_conformance_c12_s3_return.md` section 10.3 ("It does not rewrite it, so both texts stay in the audit trail"). Section 6 applies that convention to one figure that circulated earlier in this work |
| what this document is not | not a defect report, not a regeneration request, not a gate claim. It is one question with the arithmetic that decides what either answer costs |

## The ask

**One ruling is requested, on one expression, and it is a provenance question rather than an arithmetic one.**

`experiments/c12_governed_coverage.py:315-321` builds *two* variants of the near-null projection mean and runs *both* through the same component machinery:

| variant | expression at `:315-321` | provenance string carried into the artefact (`:1169-1172`) |
|---|---|---|
| `mu_bonly` | `second * s_curv ** 2` | `"mu_bonly"`, cited to the `c12_nonlinear.py:777` precedent |
| `mu_stated` | `mu_bonly + 3.0 * third * s_curv ** 4` | `"mu_stated"`, described at `:39-41` as the probe's stated prediction |

The second variant is `b_k s^2 + 3 c_k s^4`. Under the law the tree declares - one shared dimensionless scalar `u = s z`, `z ~ N(0, 1)`, all odd moments vanishing - `E[u^3] = 0` exactly, so `c_k` contributes exactly zero to `E[e_k(u)]`, and `3 s^4` is `E[u^4]`, the *fourth* moment. Three separate texts in this tree already say so (section 3), one of them the driver's own declared-law block at `:909-915`.

**The question.** Does `mu_stated` get corrected to the declared mean `b_k s^2`, retiring `3 c_k s^4` from the driver's mean entirely - or is it retained as an evidence variant whose whole purpose is to let the size of the residue be read off the artefact? And, on either branch, what is to happen to the two objects that carry the same term:

1. the governed artefact `artifacts/c12_governed/coverage.json`, which `tests/test_c12_nearnull_tolerance.py:322` asserts **byte-exactly** against the record's contents; and
2. the S7 `bias_m` record (`:608-609`, `:693-695`), whose formula is `m(v) = (b.v) s^2 + 3 (c.v) s^4` - the same third-order term, in the same driver, under the same declaration.

The three are bundled because they cannot be answered separately. A ruling on the mean that does not say what happens to `bias_m` leaves the driver internally undecided about the same term in two places, and a ruling that does not say what happens to the byte-pin makes the observable consequence of the edit a test failure rather than a measured number.

## 1. Scope, inputs, and what was executed

Nothing in this document required a run. Every number below is either read from the committed source, pasted from the recorded artefact, or pasted from the recorded log. The single exception is the difference arithmetic in section 4 and the ratio arithmetic in section 6, which is labelled ALGEBRA at the point of use.

| input | identifier at the time of this query | role here |
|---|---|---|
| `experiments/c12_governed_coverage.py` | 1222 lines; four commits total (section 7) | the producer of every number in sections 2, 4, 5, 8 |
| `artifacts/c12_governed/coverage.json` | 58 734 B, `e46e1594...0a81`, 1598 lines | the MEASURED residue table of section 4 |
| `evidence/logs/c12_governed_coverage_s3.log` | 732 lines | the printed verdicts of section 5, quoted verbatim |
| `tests/test_c12_nearnull_tolerance.py` | 412 lines, eleven arms | the byte-pin and the artefact-contract assertions of sections 8 and 9 |
| `experiments/c12_phase_centred_probe.py` | 220 lines | the *origin* of the retired term, now corrected (section 3) |
| `docs/design/c12_covariance_identity.md`, `docs/handover/te_query_c12_centred_probe_moments.md` | committed | the rulings of section 3 |

Executed, and nothing else:

| command | result |
|---|---|
| `python3 -m pytest tests/test_c12_*.py -q` | exit 0, 61 test dots, no failures; the summary line is suppressed by the repository's pytest configuration |
| `sha256sum` over the eleven files under `artifacts/c12_governed/` and `artifacts/c12_phase_probe/`, before and after the test run | identical both times (`sha256sum -c` clean), i.e. the suite does not rewrite a governed artefact |

**The governed driver was not executed, by design.** Its artefact carries `"wall_time_s"` (`:1194`), so a re-run cannot reproduce a digest (`te_conformance_c12_s3_return.md` F2); a query whose whole subject is a recorded residue should not manufacture a second record of it.

## 2. What the driver computes, and where the two variants sit

[CODE] The driver's model-centred coverage statistic is `|proj - m| <= sigma`, with `m = v.mu_k` (docstring `:39-41`). The `mu_k` is a *centre*: it enters the comparison as the value the projection is measured against, so a non-zero `mu_k` moves every deviation in the block, not one of them.

| step | site | what it does |
|---|---|---|
| the two centres | `:315-321` | builds `mu_bonly` and `mu_stated`, and the `mu_variants` tuple in that order - `mu_bonly` **first**, `mu_stated` **second** |
| the announcement | `:322-323` | prints both medians, so the reader sees at once what the two variants are |
| the sweep | `:346-348` | loops over `mu_variants` and runs **both** through `components(centre=m)` |
| the per-block result | `axis_block` (`:327`), called at `:383`, `:407`, `:426` | `A_model_covariance_eigenbasis_GOVERNED`, `A_sensitivity_covariance_with_declared_curvature`, `B_empirical_residual_covariance_eigenbasis_EXPLORATORY` |

Three blocks times two variants gives the six records of section 4. **This is a paired experiment, not a comparison of two runs**: the draws, the bins, the sigma and the block definitions are identical between the two variants, so every difference in section 4 is attributable to the centre alone. That pairing is what makes the residue small enough to be readable, and it is also why a residue of zero in one block is informative rather than suspicious (section 4, first two rows).

## 3. The declared law, and the four texts that already rule on this term

The question in this document is not open in the tree. It has been answered four times, in four registers, and the answers agree.

| site | what it says | what it establishes |
|---|---|---|
| `experiments/c12_governed_coverage.py:909-915` (**CODE**, the driver's own S8 block) | `e_k(u) = a_k u + b_k u^2 + c_k u^3`, with **ONE shared** `u ~ N(0, s^2)`; and then `f_k(u) = alpha u + beta u^2 + gamma u^3`, `m_k = beta_k s^2` | the driver declares the mean with **no** third-order term. `:1007` implements it as `"m": bet * s_curv ** 2` |
| `docs/handover/te_query_c12_centred_probe_moments.md:21-27` (**ruling**) | "under the law the tree itself declares ... the mean of the near-null projection is `q_b s^2` **exactly** ... `3 s^4` is `E[u^4]`, the **fourth** moment, and attaching it to the cubic coefficient asks for `E[u^3]`, which the declaration sets to zero" | the term is retired as a mean term, under the declared law |
| `docs/design/c12_covariance_identity.md:267` and `:295` (**design ruling**) | "`E[u^3] = 0` exactly, so `q_c` contributes exactly zero to `E[e(u)]` ... What `3 * q_c * s^4` is, is the quartic moment `q_c E[u^4]` ... a fourth-order quantity that does not enter the mean at all" | the same, in the design record, with the numeric closure `-6.465e-08` |
| `experiments/c12_phase_centred_probe.py:32-41` (**CODE**) | "`E[u^3] = s^3 E[z^3] = 0` exactly: the cubic coefficient contributes nothing to the mean ... `qc` is a PARAMETER the return value does not use, deliberately ... so a reinstated cubic term cannot be written without changing this signature or the call" | the producer of the term has been corrected, and the correction is enforced structurally: `:43` returns `qb * s ** 2` |

**The contradiction is internal to one file.** The driver's S8 block (`:909-915`) declares `m_k = beta_k s^2` and implements exactly that at `:1007`; its near-null projection code (`:315-321`) adds `3 c_k s^4` to the same quantity. `te_query_c12_centred_probe_moments.md:227` in fact cites `experiments/c12_governed_coverage.py:909` as the **authority** for "ONE shared `u ~ N(0, s^2)`" - so the driver is cited, correctly, as the source of the law that its own `mu_stated` variant does not obey.

**Why the variant was there at all, read as INFERENCE.** The docstring at `:39-41` names `mu_stated` as "the probe's stated prediction". At the time the driver was written the probe *did* state `qb s^2 + 3 qc s^4` (`te_query_c12_centred_probe_moments.md` section 2.2, and `te_conformance_c12_s3_return.md` section 10.6 recording it as an open question). The driver therefore recorded both the tree's declared law and the neighbouring producer's then-current claim, and measured both. The probe's claim has since been corrected (`25887e1`, section 7); the driver's second variant has not. That is the whole of the provenance situation as this document can reconstruct it - no commit message states an intent, and section 11 records that as UNVERIFIED.

## 4. The measured residue

[MEASURED] All six records, pasted from `artifacts/c12_governed/coverage.json`. The `near-null` and `strong` columns are branch coverages under the pre-registered tolerance `|c - 0.6827| <= 0.05`; `pooled` is the pooled branch; `rms_over_sigma` is the projection residual in units of the block sigma.

| block | variant | near-null | strong | pooled | rms_over_sigma |
|---|---|---|---|---|---|
| A model covariance | `mu_bonly` | 0.0 | 0.683484375 | 0.3417421875 | 0.01937430600145268 |
| A model covariance | `mu_stated` | 0.0 | 0.683484375 | 0.3417421875 | 0.019365950328339907 |
| A-SENS sensitivity | `mu_bonly` | 0.8853046875 | 0.6831015625 | 0.784203125 | 0.019372781327881748 |
| A-SENS sensitivity | `mu_stated` | 0.885296875 | 0.6831015625 | 0.78419921875 | 0.01936442631232409 |
| B empirical residual | `mu_bonly` | 0.8843984375 | 0.680953125 | 0.78267578125 | 0.019450016520086256 |
| B empirical residual | `mu_stated` | 0.8843828125 | 0.6809453125 | 0.7826640625 | 0.019441628194844178 |

**The residue, as differences.** ALGEBRA: each cell below is the subtraction `mu_stated` minus `mu_bonly` of the two recorded values above it. No new arithmetic enters, and no value is rounded by this document.

| block | near-null | strong | pooled | rms_over_sigma |
|---|---|---|---|---|
| A model covariance | 0.0 | 0.0 | 0.0 | -8.3556731e-06 |
| A-SENS sensitivity | -7.8125e-06 | 0.0 | -3.90625e-06 | -8.3550156e-06 |
| B empirical residual | **-1.5625e-05** | -7.8125e-06 | -1.171875e-05 | -8.3883252e-06 |

Three observations, in order of usefulness to the ruling:

1. **The largest residue anywhere is `1.5625e-05` of coverage**, in the B near-null branch. Every other coverage difference is `0` or one half of that. The mean variant moves the near-null coverage of the empirical block by one and a half hundred-thousandths.
2. **The pooled difference is exactly the arithmetic mean of the two branch differences, in all three blocks** (MEASURED: `0`, `-3.90625e-06`, `-1.171875e-05`). Nothing in the driver forces this - the pooled coverage is computed from its own bin set - so its holding in all three blocks is a genuine internal consistency check on the table, and it is the check a reader should run first if any of these numbers is ever regenerated.
3. **In the A model-covariance block the centre difference changes no coverage count at all**, at any branch, while it still moves `rms_over_sigma` by `8.36e-06`. The mean term therefore has an effect that is invisible in the headline coverage statistics of the block where the model covariance is exact, and visible only in the residual.

INFERENCE, stated as such: `7.8125e-06 = 1/128000` and `1.5625e-05 = 2/128000`, and `128000 = 4000 draws x 32 bins` is exactly the cell count implied by the band proposal's own constants (`c12_nearnull_band_check.py`: `N_DRAWS = 4000`, `N_BINS = 32`). On that reading the whole residue is **one cell, and at most two cells**, out of 128000 - a flip of the single draw whose projection straddles its bin's coverage boundary. This document has not verified that reading from the driver's binning code, and section 11 carries it as UNVERIFIED.

## 5. The printed verdicts, and the storage gap

[MEASURED] The run log prints a verdict for **every** branch, and it prints them as text only. Quoted verbatim from `evidence/logs/c12_governed_coverage_s3.log`, one line per block and variant, all three blocks:

```
  MODEL-centred       |proj-m| <= sigma  [mu_bonly  b_k*s^2] near-null(j=0) 0.0000000000   strong(j=1) 0.6834843750   would be FAIL (near-null) / PASS (strong) vs |c-0.6827|<=0.05
                                                 pooled        0.3417421875   (diagnostic only, not a headline; would be FAIL)
  MODEL-centred       |proj-m| <= sigma  [mu_stated b_k*s^2+3c_k*s^4] near-null(j=0) 0.0000000000   strong(j=1) 0.6834843750   would be FAIL (near-null) / PASS (strong) vs |c-0.6827|<=0.05
                                                 pooled        0.3417421875   (diagnostic only, not a headline; would be FAIL)
```

```
  MODEL-centred       |proj-m| <= sigma  [mu_bonly  b_k*s^2] near-null(j=0) 0.8843984375   strong(j=1) 0.6809531250   would be FAIL (near-null) / PASS (strong) vs |c-0.6827|<=0.05
                                                 pooled        0.7826757813   (diagnostic only, not a headline; would be FAIL)
  MODEL-centred       |proj-m| <= sigma  [mu_stated b_k*s^2+3c_k*s^4] near-null(j=0) 0.8843828125   strong(j=1) 0.6809453125   would be FAIL (near-null) / PASS (strong) vs |c-0.6827|<=0.05
                                                 pooled        0.7826640625   (diagnostic only, not a headline; would be FAIL)
```

The A-SENS pair is at log lines `58`-`63` and reads the same way with `0.8853046875 / 0.6831015625 / 0.7842031250` and `0.8852968750 / 0.6831015625 / 0.7841992187`.

Two facts follow directly from the log, and neither needs any interpretation:

| fact | count |
|---|---|
| verdict tokens printed across the three blocks | **18** - `near-null`, `strong` and `pooled` for each of six records |
| verdict tokens that differ between `mu_bonly` and `mu_stated` | **0** |

Every block, in both variants, prints `would be FAIL (near-null) / PASS (strong)`, and every block prints `would be FAIL` for the pooled branch. The retired mean term does not change a single printed verdict: the near-null branch fails by roughly `0.20` against a `0.05` tolerance in the A-SENS and B blocks, and the residue is `1.6e-05`. Whatever else is uncertain here, the ruling is not verdict-consequential at the printed resolution.

[CODE] **The storage gap is real and is worth stating in the same breath.** `stats_record` (`:141-148`) stores `would_be_preregistered_band[branch="strong"]` and *only* that branch; `emit_row` (`:149-158`) prints all three. Consequences:

| branch | printed to the log | stored in `coverage.json` |
|---|---|---|
| `strong` | yes | yes - all six records carry `would_be_preregistered_band`, all six read `PASS` |
| `near-null` | yes | **no** |
| `pooled` | yes | **no** |

So an artefact-only reader sees six `PASS` records and cannot see from the artefact alone that the near-null branch fails in two of the three blocks - the finding lives in the log and in `artifacts/c12_governed/nearnull_band.json`, which reads the near-null row back out of the log-side record (`OBSERVED_ROW_KEY` targets the S7 tolerance row, `OBSERVED_EXPECTED = 0.8853046875`). This is pre-existing, it is not caused by anything in this query, and it is recorded here because it is the reason the residue in section 4 has to be read from the JSON while the verdicts in this section have to be read from the log.

## 6. Magnitude against the band - and a correction to one figure used earlier in this work

The tolerance is `|c - 0.6827| <= 0.05` (`CHI2_1_COVERAGE = 0.6827` at `:79`, `COVERAGE_TOL = 0.05` at `:80`, applied by `would_be_band` at `:136-138`). The band is therefore `[0.6327, 0.7327]`.

The nearest governing statistic to either edge is the B strong coverage, `0.6809531250` in `mu_bonly` and `0.6809453125` in `mu_stated`. Three distances matter, and only two of them are distances to an edge:

| distance | value | in units of the largest residue (`1.5625e-05`) |
|---|---|---|
| statistic to the band **centre** `0.6827` | `0.001746875` | 111.8 |
| statistic to the lower **edge** `0.6327` | `0.048253125` | **3088.2** |
| statistic to the upper edge `0.7327` | `0.051746875` | 3311.8 |

**Correction, kept in place rather than substituted.** An earlier reading in this work put the nearest governing statistic at "about `0.0017` from a band edge" on the B strong row. Measured against the band, that figure is the distance to the **centre**, not to an edge: `|0.680953125 - 0.6827| = 0.001746875`. The distance to the nearest edge is `0.048253125`, a factor of **27.62** larger. The conclusion the earlier reading was reaching for still holds and holds more strongly - the residue is several thousand times smaller than the margin to the nearest edge, not about a hundred - but the number as written was the wrong distance, and it is superseded here rather than deleted. ALGEBRA: `0.048253125 / 0.001746875 = 27.62` and `0.048253125 / 1.5625e-05 = 3088.2`, both exact because `1.5625e-05 = 2/128000`.

The honest summary of the magnitude, with no rounding up:

| quantity | value | relative scale |
|---|---|---|
| largest coverage residue, any branch | `1.5625e-05` | `1.77e-05` of the statistic it moves (`0.8844`) |
| largest `rms_over_sigma` residue | `8.388e-06` | `4.3e-04` of the statistic it moves (`0.01945`) |
| margin to the nearest band edge | `0.048253125` | `3088` x the largest coverage residue |
| verdicts changed | `0` | - |

The `rms_over_sigma` column deserves the emphasis it gets here: it is where the retired term moves the number *most*, in relative terms (`4.3e-04`, four hundred times the relative coverage residue), because the residual is what a wrong centre feeds directly while the coverage is quantised into 128000 cells. If the ruling is to retain the variant, that is the column that carries the evidence; if the ruling is to retire it, that is the column whose change a regeneration would have to justify.

## 7. Provenance: what changed, and what did not

[CODE from git history] The governed driver has **four** commits in its whole history, and not one of them is a mean correction:

| commit | when | content |
|---|---|---|
| `da45700` | 2026-12-06 18:11:52 | creates the driver, 634 lines, **already carrying both `mu` variants** |
| `3e930bb` | 2026-12-06 18:23:41 | the S7 section |
| `7cdde4cb` | 2026-12-06 22:26 | 264 insertions |
| `0a8c9e38` | 2026-12-07 01:17 | 2 insertions |

The three commits that retired `3 q_c s^4` as a mean term elsewhere in the tree **never touched the driver**:

| commit | when | what it corrected | files |
|---|---|---|---|
| `d859fb4` | 2026-12-06 | the moments derivation in the design record | docs |
| `25887e1` | 2026-12-07 03:00:17 | "c12: correct the probe's stated mean to the declared expectation" - `c12_phase_centred_probe.py` now returns `qb * s ** 2` from a signature that still takes `qc` | 3 files, +144 / -2 |
| `e8f7e7f` | 2026-12-07 03:37:48 | "docs: finish retiring the cubic term as a mean contribution" | 2 files, +10 / -2 |

Two consequences matter to the ruling, and neither is an inference:

1. **The residue is not a leftover from a partial patch.** `da45700` created the driver with `mu_bonly` first and `mu_stated` second, both labelled, both swept. The dual variant was the original design of the statistic, and the later corrections elsewhere did not create the discrepancy - they *identified* it, by settling what the declared mean is.
2. **The driver was deliberately left alone by the correction commits, and that decision is on the record.** `te_conformance_c12_s3_return.md:62`: "In particular the governed driver, the phase probe and the covariance-identity document were deliberately left alone." The driver's `s^4` there was a *curvature* exponent, not a mean term, and was correct as written (`:46-49`, `:206`). This document is a different `s^4` in the same file, and the earlier decision says nothing about it either way - which is exactly why it is being asked rather than assumed.

Also on the record, because it bears on where this question came from: `te_conformance_c12_s3_return.md` section 10.6 referred the probe's stated mean to the TE as an open question, and `25887e1` later answered it in the code. The driver's variant is the one site that question reached that was not in that document's scope.

## 8. Consumers: the blast radius if the term is retired

**Nothing in the tree consumes the mean variant's output by name.** A repository-wide search for `bias_m` finds a producer and artefacts only:

| role | site | detail |
|---|---|---|
| producer | `experiments/c12_governed_coverage.py:693-695` | `bias = qb * s_curv ** 2 + 3.0 * qc * s_curv ** 4`, stored as `"bias_m": min_median_max(bias)`; no verdict is attached |
| the estimator it belongs to | `:608-609` (S7) | variance decomposition `Var(v) = s^2 (a.v)^2 + 2 s^4 (b.v)^2 + 6 s^4 (a.v)(c.v) + 15 s^6 (c.v)^2` alongside bias `m(v) = (b.v) s^2 + 3 (c.v) s^4`, printed at `:673` |
| artefacts | `coverage.json`, `coverage_v1_curvature_s4_superseded.json`, `coverage_v2_curvature_s3.json` | six `bias_m` triplets each, at lines `703`, `760`, `817`, `874`, `931`, `988` |
| artefact diff record | `coverage_v2_provenance.json` | five `bias_m` old-to-new entries, e.g. `near-null(j=0).bias_m.median` `0.0006991192746505411 -> 0.000699174047169216` |
| tests | **none** | no test mentions `bias_m` |
| documents | **none** | no document under `docs/` mentions `bias_m` |

And **no test imports or references `experiments/c12_governed_coverage.py` at all**. The only coupling between the driver and the suite is the whole-file byte-pin on its artefact (`tests/test_c12_nearnull_tolerance.py:320-322`):

| assertion | site | behaviour on an edit |
|---|---|---|
| `SHA_CANONICAL` digest check | `:320` | fails |
| `assert raw == COVERAGE_V2_JSON.read_bytes()` | `:322` | fails |
| the superseded record's digest | `:301` | passes - the superseded record is not regenerated |
| the band record's digest | `:346` | passes - the band proposal is a separate artefact |

So the honest characterisation of the coupling is: **no test reads the expression, and no test would tell you the mean is wrong; one test would tell you loudly that the artefact changed.** The suite protects the record, not the algebra. That is the correct division of labour - an artefact pin is not a specification - but it does mean that retiring the term would present itself as a digest mismatch, and the digest mismatch is the *weakest* available evidence that something changed, because it cannot distinguish this edit from a `wall_time_s` tick (`te_conformance_c12_s3_return.md` F2).

Two further facts bound the blast radius, and one of them is uncomfortable:

1. The `bias_m` triplets in `coverage_v2_provenance.json` *did* move between the superseded and canonical governed artefacts (`median` `0.0006991192746505411 -> 0.000699174047169216`, a change of `5.5e-08`, and four more of the same order). Those diffs are recorded in the tree as the provenance of the curvature correction. **Attributing them to the `s^3` correction rather than to re-draw noise is an inference this document has not verified**, and section 11 carries it as UNVERIFIED. It matters here only in one direction: if a later edit is made to the `bias_m` formula, those five provenance entries become the record of two changes superimposed on one another, and no reader could separate them afterwards.
2. The estimator at `:608-609` states the bias with the third-order term **in the estimator's own published formula**, printed at `:673`. So the same term appears twice in one file, once as a coverage centre and once as a bias estimator. A ruling that touches one and not the other leaves the file inconsistent with itself in a way that a future reader will have to rediscover - which is precisely the cost `docs/design/c12_covariance_identity.md:297-300` ("The rule this cost us") records for the last time this family of questions was answered.

## 9. Artefact state at the time of this query

Eleven files, byte-identical before and after the test run. Two of them are the same record under two names, which is worth knowing before anyone treats them as independent evidence.

| file | bytes | sha256 |
|---|---|---|
| `artifacts/c12_governed/coverage.json` | 58 734 | `e46e1594f0130585d7f4aab3889417fb48284ccdfb2c693cd5e2551aaeae0a81` |
| `artifacts/c12_governed/coverage_v1_curvature_s4_superseded.json` | 58 726 | `0cd75e9afce5f639195493a55e46c034c4a32e05b0641b13926eac6584dba67b` |
| `artifacts/c12_governed/coverage_v2_curvature_s3.json` | 58 734 | `e46e1594...` - **byte-identical to `coverage.json`** |
| `artifacts/c12_governed/coverage_v2_provenance.json` | 96 085 | `1c3a42123f389d6e8b0827ba4f1acd672a66c3f634500f8e7b9b8410a030ef7d` |
| `artifacts/c12_governed/nearnull_band.json` | 2 244 | `e99fdec166cec1352a300b079972a5c05ef44b73399214c38419193de38dad76` |
| `artifacts/c12_phase_probe/centred.json` | 51 124 | `b71672f6d5d09745cff3524841b5ed5dfeefb04913cc18f444e7ac97e3cf7d12` |
| `artifacts/c12_phase_probe/reconcile.json` | 32 717 | `a508edd7f0d9b5e6b7d4297822ba7c2709bb33fa8431df5e7b2ab7243a014265` |
| `artifacts/c12_phase_probe/summary_n400.json` | 7 030 | `7f47c1b5afa1f184536a16b67f9d63053577c8831d8321e61d28892b36765638` |
| `artifacts/c12_phase_probe/summary_n4000.json` | 7 064 | `10e1f35c96aad9cf4b4c4cd95b130bc98c791ad5b31868eb57101afeb46d6a47` |
| `artifacts/c12_phase_probe/errors_n400.npz` | 205 314 | `378092a70f29bf4cd784abadf3f4bd7047e9ae7e819198d8420cebc001e254a2` |
| `artifacts/c12_phase_probe/errors_n4000.npz` | 2 048 514 | `ddbcf29325bcb9ee13563b17cd8be2766d0bd07132563e26689ca59eb87c5991` |

`coverage.json` and `coverage_v2_curvature_s3.json` sharing a digest is not a coincidence to be assumed benign: the canonical name and the versioned name are one record, and the byte-pin at `tests/test_c12_nearnull_tolerance.py:322` compares against the canonical path. An edit made under either name is an edit made under both.

**A second residue exists in this state, and it is not the one this document asks about.** `artifacts/c12_phase_probe/centred.json` carries both `m_pred_stated` and `m_pred_b_only` on every row, and on the first row they differ: `0.0006884860217412117` against `0.0006885325222160047`, a difference of `4.65e-08`. The probe source now returns the *identical* value for both (`:43` returns `qb * s ** 2`, and `:82` calls it), so a regeneration of that artefact would make the two columns equal. The artefact was written at 2026-12-06 17:52, before `25887e1` at 2026-12-07 03:00. The recorded conclusion: `centred.json` is a pre-correction artefact and its `m_pred_stated` column is a fossil, not a measurement. It is recorded here because it is the same question, recorded in a different file, and because a reader who finds that column and takes the difference for a live residue would be measuring a superseded run. No action is proposed for it in this query.

## 10. Verification record

What was checked, this session, for this document:

| check | result |
|---|---|
| `python3 -m pytest tests/test_c12_*.py -q` | exit 0, **61 tests**, six files: `test_c12_beta_supplier.py` (17), `test_c12_curvature_certification.py` (5), `test_c12_error_channel.py` (9), `test_c12_inversion.py` (11), `test_c12_nearnull_tolerance.py` (11), `test_c12_phase_centred_mean.py` (8) |
| the suite rewrites no artefact | all eleven `sha256` values identical before and after |
| the six records of section 4 | pasted from `coverage.json`, `1598` lines, `e46e1594...` |
| the eighteen verdicts of section 5 | pasted from `evidence/logs/c12_governed_coverage_s3.log` lines `38`-`44`, `58`-`64`, `77`-`83` |
| the arithmetic of sections 4 and 6 | subtraction and division of recorded values only, labelled ALGEBRA at the point of use |

What the check *does not* cover, stated so that the pass is not read as more than it is:

| still live in the tree | site | status |
|---|---|---|
| the `a_error`-units curvature cross term at `s^4` where the correct exponent is `s^3` | `experiments/c12_error_channel.py:14` (docstring) and `:245-253` (the assembly) | **open**, recorded as F3(a) in `te_conformance_c12_s3_return.md:196-206`; it "writes nothing, but it is cited as evidence by `docs/design/c12_composite_sensitivity_sign_derivation.md:279`" |
| the path probe's curvature diagnostic | `experiments/c12_phase_path_probe.py` | **closed** at `cef350c`, which changed `6.0 * s_curv ** 4 * qa * qc` to `** 3`; adjudicated in the same document's section 10 (verdict VALID, premise falsified) |
| the design-document numeric closures | `c12_covariance_identity.md:263, 295, 448, 580`, `c12_uncertainty_derivation_roadmap.md:78` | recorded as F3(c), "a recompute decision, not a substitution"; not re-audited here |
| **this query's term** | `experiments/c12_governed_coverage.py:315-321` and `:693-695` | **open, and not previously recorded as a finding of this kind** |

The last row is the point. The `s^4` sweeps that produced F3 classified sites by exponent and by unit system, and correctly cleared the governed driver twice: once because its `s^4` was a `u`-derivative curvature term (`te_conformance_c12_s3_return.md:46-49`), and once because the path probe's site was diagnostic-only (section 10.2). **Neither sweep was looking for a term whose defect is not its exponent but its moment.** `3 c_k s^4` is correct arithmetic for `c_k E[u^4]`; it is the *attachment* of a fourth moment to a first-order mean that the four rulings in section 3 retire. No string-keyed sweep can find that, which is why it survived all of them.

### 10.5 The sweeps this record rests on: what was counted, what was classified, and what was not seen

Section 10 records what was checked. This subsection records something narrower and more useful to a reader deciding how far to trust it: the two text sweeps the checks above depended on, the classification those sweeps produced site by site, the five things a sweep of this kind cannot see, and what would move the classification. It adds no new claim about the driver's behaviour, and it re-runs nothing.

#### 10.5.1 Two sweeps, and what each one counted

The form this document is about was searched for twice - once over Python, once over prose - and both sweeps were counted rather than estimated. [MEASURED] The counts below were taken this session with `find` over the working tree, excluding `build/`, `.venv/` and `node_modules/`.

| directory | `.py` files swept |
|---|---|
| `experiments/` | 30 |
| `emfit/` | 55 |
| `scripts/` | 5 |
| `tools/` | 69 |
| `tests/` | 140 |
| `src/` | 0 |
| repository root | 0 |
| **swept** | **299** |

The two zero rows are worth stating, because they rule out the two places a package would normally hide. They do **not** make 299 the whole Python surface, and the difference is large enough to record: 612 further `.py` files sit outside those five directories in the same working tree, at `.scratch/` (362), `probes/` (151), `evidence/` (20), `artifacts/` (20), `temp/` (18), `logs/` (10), `infra/` (9), `solvefs/` (6), `server/` (6), `kicad_support_project/` (3), `viz/` (2), `examples/` (2), `docker/` (2) and `prototypes/` (1). 299 + 612 = 911. [MEASURED] The swept set is the Python the repository ships; the unswept 612 are scratch space and run records that happen to carry Python - and `artifacts/` and `evidence/` are exactly where code adjacent to this record lives (10.5.3, blind spot 5).

| directory | `.md` files |
|---|---|
| `docs/` | 242 |
| `reports/` | 189 |
| **swept as text** | **431** |
| `evidence/` | 27 |
| `artifacts/` | 22 |
| `temp/` | 15 |
| `probes/` | 14 |
| `tools/` | 11 |
| repository root | 5 |
| `solves/` | 3 |
| `kicad_support_project/` | 2 |
| `docker/`, `emfit/`, `experiments/`, `schemas/`, `viz/` | 1 each |
| **total** | **666** |

The figure used earlier in this work for the prose sweep was 431, and it reconciles only as `docs/` plus `reports/`: 242 + 189. **The other 235 `.md` files were counted and not swept**, which is recorded here rather than rounded into the 431. [MEASURED] Five of the unswept files are at the repository root - `README.md`, `RESUME.md`, `RUN.md`, `decisions.md` and the untracked `AUDIT_R7.md` - which is where a reader would look first for a statement of intent about the driver; a further 27 are under `evidence/`, which is where the run records and their logs are.

#### 10.5.2 Site by site: the classification this document stands on

Sixteen sites carry the form. They do not carry the same thing, and the right-hand column is what this document asserts about each, with the label for the grounds of the assertion.

| # | site | what is there | classification |
|---|---|---|---|
| 1 | `experiments/c12_governed_coverage.py:319` | `mu_stated = mu_bonly + 3.0 * third * s_curv ** 4` | **defective, open** - this query [CODE] |
| 2 | `:693` | `bias = qb * s_curv ** 2 + 3.0 * qc * s_curv ** 4`, stored as `bias_m` at `:695` | **defective, open** - the same term at its second computational site [CODE] |
| 3 | `:609` | the published `"bias"` estimator string `m(v) = (b.v) s^2 + 3 (c.v) s^4` | **defective, open** - the labelling half of the same defect, and the half that reaches a reader who never opens the driver [CODE] |
| 4 | `:607-608` | the `"variance_decomposition"` string `Var(v) = s^2 (a.v)^2 + 2 s^4 (b.v)^2 + 6 s^4 (a.v)(c.v) + 15 s^6 (c.v)^2` | **correct-even, and must not be "corrected"**: these are the coefficients of a *variance*, where a second moment belongs [CODE, ALGEBRA] |
| 5 | `:320-321`, `:356-357` | the `mu_variants` label strings and `rec[f"model_centred[{name}]"]` | the mechanism by which the defect becomes an artefact key - neither correct nor defective in itself; see the correction under 11.1 [CODE] |
| 6 | `:673`, `:702` | the S7 print statements, which reproduce the `:609` string literally | narrative copies. A change at `:609` does **not** reach them; they are separate literals [CODE] |
| 7 | `:1171` | the provenance string `"mu_stated": "mu_k = b_k s^2 + 3 c_k s^4 (probe's stated prediction)"` | accurate **as provenance** - it says what the probe said, which is the fact that makes the variant traceable. Defective only if read as the declared law; it should be left standing by any correction (11.1) **[SUPERSEDED, annotated in place and not deleted: the reading above treats this string as a neutral historical note that a correction should leave alone. It is not neutral, and it is not accurate in the tense it is written in - the corrected classification follows.]** **Corrected classification: a stale citation of the same kind as `:319`.** The string records what the probe stated **before** `25887e1` (2026-12-07 03:00:17, section 7), and that historical fact is worth keeping - it is what makes the variant traceable. But it is written in the present tense, naming the probe's "stated prediction", and the probe no longer states it: `experiments/c12_phase_centred_probe.py:43` returns `qb * s ** 2`, and `:82` calls it under the comment "E[b u^2]; E[u^3]=0 so no cubic mean". In the present tense it asserts something false about the current tree, so it is **annotated** - not left standing, and not deleted. It is **not** a defect of the same severity as rows 1 and 2: nothing computes from it, and it moves no number. It is a provenance string that has gone stale [CODE] |
| 8 | `artifacts/c12_governed/coverage.json:134`, `:140`, `:195`, `:201`, `:256`, `:262` | the three `model_centred[mu_stated b_k*s^2+3c_k*s^4]` keys and the three `empirical_mean_minus_prediction[...]` keys | **artefact offsets, not source offsets.** Recorded explicitly because this document uses `:NNN` for both, and 11.1 cites these six numbers [MEASURED] |
| 9 | `artifacts/c12_governed/coverage.json:595-596` | the record's own copy of both estimator strings | artefact copy of rows 3 and 4; the same classification applies, at an artefact offset [MEASURED] |
| 10 | `experiments/c12_error_channel.py:247-248` | `2.0 * s ** 4` and `+ 3.0 * s ** 4 * (` | **open, F3(a)** - a different defect: an exponent, in `a_error` units, on a curvature cross term. Not this query [CODE] |
| 11 | `tests/test_c12_error_channel.py:534-540` | the expected block, `3.0 * s ** 3 * (` at `:536` | **correct** - and it disagrees with the module it tests, which is F3(a)'s disagreement, not this query's [CODE] |
| 12 | `emfit/c12_inversion.py:948`, `:953-957` | the `Var` comment at `:948`; `3.0 * s_curv ** 3 * (...)` at `:955` | **correct** - the reviewed exponent, carried in the module rather than in a document [CODE] |
| 13 | `experiments/c12_curvature_certificate.py:7-9` | `2.0 * s**4 * outer(b_k, b_k)` / `+ 3.0 * s**3 * (...)` at `:8`, annotated "the reviewed ruling" / `+ 15.0 * s**6 * ...` | **correct**, and self-documenting as a ruling [CODE] |
| 14 | `experiments/c12_phase_path_probe.py:318-320` | the curvature diagnostic; `:319` now reads `** 3` | **closed** at `cef350c`, adjudicated in `te_conformance_c12_s3_return.md` section 10. Its `:318` and `:320` are the variance's `s^4` and `s^6` and are correct-even; the companion finite-difference row at `:322` was not touched by that commit and is outside this query [CODE] |
| 15 | `experiments/c12_phase_centred_probe.py:84-86` | the `s^4` cross term at `:84-85`, and `fd = 3.0 * s_curv ** 4 * qb ** 2` at `:86` | **correct-even, deliberately.** `te_conformance_c12_s3_return.md:261` records that this file is untouched because its block is in `u`-derivative units, where `s^4` is the right form. Its `:43` already returns the corrected mean `qb * s ** 2` [CODE, per the earlier ruling] |
| 16 | `experiments/_patch_c12_error_channel.py:337-341` | the cov_error curvature block of the replacement text: `2.0 * s_curv ** 4` at `:338`, `3.0 * s_curv ** 4 * (...)` at `:339`, `15.0 * s_curv ** 6` at `:340` | **superseded, and inert.** The script is tracked, targets `emfit/c12_inversion.py`, and its replacement text carries the pre-`563fe53` exponent. Measured this session: eight of its nine `OLD` anchors no longer occur in that module (count 0 each, the first among them), so it fails closed on `_replace`'s `assert text.count(old) == 1` before its final `write_text` and writes nothing [MEASURED, CODE] |

Three notes on the table, because two of them are traps the table alone would not flag:

1. **Rows 3 and 4 are adjacent, and the document's own shorthand straddles both.** `:607-608` is correct and `:609` is defective, but they are two keys of one dict literal, and the table in section 8 cites the span `:608-609` for "the estimator it belongs to". A correction driven off that span lands on the correct line as readily as on the wrong one. This is recorded rather than repaired: the span appears in a section that is not being rewritten here, and a reader who acts on it needs to know it is a two-key span before it is a citation.
2. **Rows 8 and 9 are artefact offsets.** `:134`, `:140`, `:195`, `:201`, `:256`, `:262` and `:595-596` are lines of `artifacts/c12_governed/coverage.json` (1598 lines), not of any source file; the driver is 1222 lines and has no line 134 that is relevant here. Every other row but this one and row 9 is a source line. If a later edit renumbers the artefact, these offsets move and 11.1's citation of them moves with them.
3. **Row 16 is the only row where the form survives in executable-looking text that nothing imports.** It is inert today for a reason that is not a design decision - the anchors no longer match - which means the exponent it would write is one `AssertionError` away from being live again if the anchors were ever refreshed. Nothing in the suite references the script.

#### 10.5.3 Five blind spots

A sweep of this kind cannot see five things, and each one bounds a claim above:

1. **A file is not a site.** The sweep finds files that contain the form; it cannot tell whether a given occurrence is a mean term, a variance coefficient, a finite difference, or prose. The classification in 10.5.2 is hand work on top of a mechanical sweep, and the last paragraph of section 10 states the consequence: the defect here is not an exponent, so no string-keyed sweep could ever have found it.
2. **Non-text artefacts are unreadable to it.** `*.npz`, `*.png`, `*.pdf` and the JSON records' byte layout are opaque to a text search. `artifacts/c12_phase_probe/errors_n4000.npz` is 2 048 514 bytes of arrays (section 9); if a stored array were computed from the retired term, no sweep of source or prose would show it.
3. **235 of the 666 `.md` files were not swept** - everything outside `docs/` and `reports/`, including the five root files and all 27 under `evidence/` (10.5.1). A statement about intent made in a run note or a root-level file is outside the swept set by construction.
4. **The working tree is not the repository.** The sweeps read files on disk. `git status` lists roughly forty untracked entries at the time of this query, and several of them are Python: `artifacts/preflight_ringdown.py`, `artifacts/probe_beta.py`, `experiments/_patch_c12.py`, `experiments/_patch_c12b.py`. A site that exists only in an untracked file has no commit that recorded it and no history to date it; a site that exists only in a commit and not on disk is invisible to the sweep for the opposite reason.
5. **The 612 unswept Python files under `artifacts/`, `evidence/`, `temp/`, `probes/`, `.scratch/` and the rest** (10.5.1). Twenty of them are under `artifacts/` and twenty under `evidence/` - i.e. exactly the directories whose contents this document treats as evidence. Nothing in this record was derived from them, and no claim here excludes a site in them.

#### 10.5.4 What would move these classifications

Four things, none of which this query does:

1. **Retiring the term is three source sites, not one.** `:319` and `:693` compute it and `:609` publishes it; the printed literals at `:673` and `:702` reproduce it independently and would survive a change at `:609`; and the artefact keys at row 8 carry it (11.1). A ruling that names only `:319` leaves the file inconsistent with itself, and the next sweep re-finds the term in three places. The provenance string at `:1171` is a fourth site of a different kind: nothing computes from it, so it is neither retired nor left standing but **annotated** as the stale citation it is (row 7, 11.1).
2. **Every `:NNN` here is an offset at this commit.** The driver is 1222 lines and the artefact 1598. Any earlier edit renumbers every later citation, and the two pairs most exposed are the adjacent keys of rows 3 and 4 and the artefact offsets of row 8. The durable restatement of a citation is the quoted line, not the number.
3. **A regeneration moves row 8 and fails the pin.** `coverage.json` is byte-pinned at `tests/test_c12_nearnull_tolerance.py:320-322`; after a regeneration the six artefact offsets must be re-derived from the new file rather than trusted, even though the keys themselves do not change.
4. **Correcting F3(a) would move the same family of numbers** and is a separate ruling, at `experiments/c12_error_channel.py:248` with its expectation at `tests/test_c12_error_channel.py:536` already correct. Nothing in rows 10 and 11 is new, and this document proposes nothing there.

## 11. Items put to the TE, and what this document could not verify

### 11.0 A recommendation from the author of this query - a recommendation, and not a ruling

**This section is not the document's ruling and does not become one.** It records what the author would rule and why, so that the TE is choosing against a stated position and its stated price rather than being handed three options and no recommendation. Sections 11.1 to 11.3 stand as written, all three options remain open, and the choice among them is the TE's.

**Recommendation: retain the variant, but demote it out of the governing namespace and relabel it honestly - then regenerate and supersede.**

1. **The number is evidence, and evidence is worth keeping.** The paired variant is what makes the claim "the retired term moves no verdict" checkable by a future reader rather than merely asserted. It costs nothing to compute: it is already paired with the governing centre on the same draws, bins and sigma (section 2), so the difference is attributable to the centre alone. Deleting it to fix a labelling problem destroys the measurement that proves the labelling problem was harmless.
2. **What is actually wrong is the label, not the arithmetic.** `3 c_k s^4` is correct arithmetic for `c_k E[u^4]` (section 10). It is the *attachment* of a fourth moment to a first-order mean that the rulings in section 3 retire. So the defect is one of naming and placement.
3. **But the naming defect is load-bearing, because the name is what a reader trusts.** `docs/handover/te_query_c12_centred_probe_moments.md:227` cites the driver's own S8 block as the authority for the correct mean without noticing the contradiction 590 lines earlier (`:909` against `:319`). Three review rounds were each shown the correct half, and section 7 records that none of the three correction commits touched this site. A label is not decoration when it is the only thing distinguishing two stored records - and the correction under 11.1 shows that here the label is the artefact key, not a comment.
4. **Therefore: keep the computation, move it out of `model_centred`, and say what it is.** Move the retired variant to a key namespace that cannot be read as a second candidate for the governing answer - for example `retired_term_sensitivity[...]` rather than a peer inside `model_centred` - correct the docstring at `:39-41` so THE GOVERNING TEST attaches unambiguously to `mu_bonly`, and correct the S7 estimator string at `:609` to `m(v) = (b.v) s^2`, with the `:693` computation following it. Then regenerate and preserve the current artefact byte-exact under a superseded name, following the `coverage_v1_curvature_s4_superseded.json` precedent, and re-pin `SHA_CANONICAL`.
5. **The cost is one regeneration and one re-pin, and it is bounded and known.** No verdict moves (section 5), and the largest statistic movement anywhere is `1.5625e-05` of coverage (section 4). The re-pin is the whole of the risk: the digest mismatch cannot distinguish this edit from a `wall_time_s` tick, which is F2's point and is why a content-level comparison is the right check rather than a digest (section 8).

**The constraint that makes this a recommendation rather than a decision.** If the TE's view is that a retired mean variant should not remain in the code at all - because a stored number that requires prose to be safe is a trap regardless of how it is labelled - then option (a) is the answer, and the evidence above is the price of it. Both readings are defensible on the record above: retention buys a checkable measurement at the cost of a namespace that has to be kept honest, and retirement buys a file that cannot be misread at the cost of the measurement. Which of those a stored record is for is the TE's judgement, not this document's.

**`bias_m` is different in kind and should be corrected outright.** That number has no consumer and no paired comparison value - it is watched, not used (section 8) - so correcting its formula removes nothing that is currently doing work: there is no evidence to price and no namespace to demote.

### 11.1 The question, restated in the form a ruling can take

| option | what it means in the source | what it costs |
|---|---|---|
| **(a) retire** `3 c_k s^4` from `mu_stated` | `:316` becomes `mu_bonly`; the second variant collapses, or becomes a labelled alias kept for continuity with the six recorded records | the byte-pin fails and the artefact must be regenerated under a **new version name**, with the current one preserved byte-exact, as `0a8c9e3` did for `s^3`; `bias_m` must be ruled on in the same breath, or the file splits against itself |
| **(b) retain as an evidence variant** | no source change; the variant is documented as retained *because* it measures the size of the retired term | `coverage.json` keeps publishing a mean that the tree's own declaration contradicts, with a provenance string (`"mu_stated"`) that names where it came from but not that it is superseded; a future reader has to be told in prose that the second record is not a candidate answer |
| **(c) retain with a superseded annotation** | the repo's own convention (`te_conformance_c12_s3_return.md:251`: amend in place, "It does not rewrite it, so both texts stay in the audit trail") applied to the artefact's provenance strings and the docstring at `:39-41` | no byte-pin breaks if the change is confined to comment and docstring text; if a provenance string changes, the artefact changes and the pin fails **[SUPERSEDED, annotated in place and not deleted: see the correction under this table. The change is only *partly* confinable to comment and docstring text, because the expression is also the artefact's recorded key name.]** |

**Correction to option (c), kept in place rather than substituted.** The cell above is too generous, and the reason is not a matter of degree. [CODE] **The formula is not only in a comment: the variant's recorded key name in the artefact carries it.** The driver builds each record's key from the `mu_variants` label - the labels are the literal strings `"mu_bonly  b_k*s^2"` and `"mu_stated b_k*s^2+3c_k*s^4"` (`:320-321`), and the record is keyed by them at `:356`, `rec[f"model_centred[{name}]"] = stats_record(gov)`.

[MEASURED] So `artifacts/c12_governed/coverage.json` stores three records whose key is, verbatim at `:134`:

```
      "model_centred[mu_stated b_k*s^2+3c_k*s^4]": {
```

The same key stands at `:195` (A-SENS) and `:256` (B empirical residual), and the sibling `"empirical_mean_minus_prediction[mu_stated b_k*s^2+3c_k*s^4]"` at `:140`, `:201` and `:262`. **An annotation confined to comments and docstrings therefore leaves the artefact still advertising the expression as the name of a stored record** - which is exactly the reading option (c) is supposed to prevent. Option (c) is **partially** byte-free: it can correct the docstring at `:39-41` without touching the artefact, but it cannot change what the recorded key says without changing bytes, and therefore without breaking the pin at `tests/test_c12_nearnull_tolerance.py:320-322` (`SHA_CANONICAL` at `:320`, `assert raw == COVERAGE_V2_JSON.read_bytes()` at `:322`). The middle option is not as free as it looks: free in its docstring half, a full regeneration in its artefact half.

This document has no preference among the three, and states one constraint only: **[Superseded by section 11.0, which records a recommendation and its reasoning. Nothing is decided by it, and the choice among the three remains the TE's.]** **(b) without an annotation is the only option that costs nothing now and misleads later.** The residue is small enough that no verdict moves (section 5), so the ruling is about what the record says, not about what the numbers are.

### 11.2 What this document could not verify

| item | why it is unverified |
|---|---|
| whether `mu_stated` was intended as a declared-law variant or as a non-Gaussian mean term | **UNVERIFIED.** No commit message, docstring or comment states an intent beyond `:39-41`'s "the probe's stated prediction". Section 3's reading of that phrase is INFERENCE |
| whether the `bias_m` diffs in `coverage_v2_provenance.json` are attributable to the `s^3` correction | **UNVERIFIED.** The diffs are recorded; their cause is not established here, and would need a re-run to separate from draw noise |
| that a regenerated `centred.json` would show `m_pred_stated == m_pred_b_only` | **UNVERIFIED** as an artefact claim, though it follows immediately from `c12_phase_centred_probe.py:43` and `:82`. Regenerating it was out of scope |
| that the coverage deltas are literally one and two cells of 128000 | **UNVERIFIED.** `7.8125e-06 = 1/128000` is exact arithmetic, but the link to `N_DRAWS x N_BINS` is INFERENCE, not read from the driver's binning code |
| whether any consumer outside this repository reads `bias_m` or the second variant's record | **UNVERIFIED.** The search here was repository-wide |
| the exact wording of the log lines for the A-SENS block | **VERIFIED for lines 58-64 and quoted for A (38-44) and B (77-83)**; the A-SENS text is described rather than quoted in section 5 only to keep the quotation short, and its values are given in full |

### 11.3 What is not in question

Three things this document does not disturb, stated so that the ruling does not get read as reopening them:

1. **The driver's `s^4` curvature exponent is correct as written** (`te_conformance_c12_s3_return.md:46-49`, `:206`). This query is about a mean term, not an exponent.
2. **The near-null gate stays OPEN** and nothing here proposes a threshold. `c12_nearnull_band_check.py` remains `STATUS "PROPOSED, awaiting theory review"` with `VERDICT "none -- proposal only; gate OPEN, no threshold installed"`, and its `PROPOSED` band still returns no PASS or FAIL token from the artefact path (its own arm 7 in `tests/test_c12_nearnull_tolerance.py` asserts that absence).
3. **The six `would_be_preregistered_band` records all read `PASS`** in both variants, in all three blocks, before and after any ruling. That is the `strong` branch only; the near-null failures are printed and not stored (section 5).
