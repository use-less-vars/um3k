# C12 v6 — adjudication record of the theory-engineering review

Status: branch `sparams/one-port-contract`, **C12 gate OPEN**. Date: 2026-12-08.

This note records the six adjudications returned by the theory-engineering review of the v6 governed
coverage record. It is one of three documents about that record, and it supersedes none of them:

| Document | What it holds |
| --- | --- |
| `docs/design/c12_v6_lineage.md` | lineage, regeneration history, the measured v5 → v6 delta, the prospective cell |
| `docs/design/c12_v6_q3_provenance.md` | the evidence behind Q3: the two draw sets, their digests, their disjointness |
| this file | the review's rulings, and the limits each ruling attaches to itself |

It adds no artefact, alters no byte of any governed file, promotes nothing to canonical and closes
nothing: **the C12 gate remains OPEN.** The review stated that its rulings rest on a report supplied to
it, and that it did not independently inspect commits `2a71105` or `42a9adb`; rulings that depend on
those commits are therefore recorded here as the review's position, not as re-verified fact.

**Numbering, stated once.** The `Q1`..`Q6` below belong to the **v6** review. They are not the closed v5
round's `Q1`..`Q6` dispositions (`docs/design/c12_v5_te_dispositions_and_blockers.md`), and not the
Round-3 numbering. The existing ruling states both the collision and the rule that follows from it, in
`docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md`: at `:18`, "This is not pedantry.
The earlier, closed v5 theory-review round already uses the numbers Q1..Q6"; at `:21`, "Q1..Q6
dispositions are **NOT** the rulings in this file." A bare "Q5" is unresolvable without naming its round,
so every reference below names one.

## Q1 — three record roles, named unambiguously

**Ruling: ACCEPT.** Three roles must be distinguishable without inference:

| Role | Artefact | sha256 | Bytes |
| --- | --- | --- | --- |
| CANONICAL | `artifacts/c12_governed/coverage.json` | `a230971340047080935fba396199da0a5a77de670fcf25b486395cdc810a32f6` | 57,557 |
| LATEST REVIEWED RECORD | `artifacts/c12_governed/coverage_v6_reviewed.json` | `eff7d101234a102b428c386f4502d7ae70c26afa58e8d6a83e81fd1f63302b17` | 74,619 |
| ELIGIBLE FOR THE CURRENT PROSPECTIVE-BAND ANALYSIS | the latest reviewed record only — it is the sole artefact carrying a `PROSPECTIVE` `band_status` | — | — |

> **SUPERSEDED 2026-12-11 (TE ruling on DR-72):** this role table records the state as of its own date; the CANONICAL role now holds the v7 record, `artifacts/c12_governed/coverage.json`, 76,558 B, sha256 `b3528876957c71b53bdd39fd6a8478b82fa877759009bc77a402d046d287ec7e` (v6 reviewed `eff7d101…` plus the three labelled retired-term diagnostics and the extended `sources.mu_stated`), and `SHA_CANONICAL` now carries that digest. v4 `a2309713…` remains the historical anchor under `coverage_v4_all_branches.json`. The three roles are still three distinct roles and no role was merged. Nothing above is edited. See `docs/design/defect_register.md` DR-72.

Three constraints, each of which the record must be readable as satisfying:

1. A consumer must never infer that the latest reviewed record automatically replaces the canonical
   record. `docs/design/c12_v6_lineage.md` section 1 states the three artefacts' status; that section is
   the operative statement, and it promotes nothing.
2. A promotion procedure — gate requirements plus a review decision — is required eventually. It is
   **not** a prerequisite to continuing the current work, and nothing in this round depends on it having
   been written.
3. This adjudication **authorises no C12 gate promotion**. The canonical record is unchanged at the
   digest above and the gate remains OPEN.

## Q2 — the removed proposal-only bands

**Ruling: ACCEPT, and no v6.1 will be produced.**

The removed values were produced from a dispersion estimate that is unavailable, and a band cannot be
computed from an unavailable dispersion. Keeping them as live numerics would have implied a valid
interval where none exists — a stronger and false claim. The field is therefore retained as an explicit
`null` together with its reason, which is the weaker and true claim, and it reads as one.

Both removed values are named rather than dropped silently: `band_2sd_proposal_only[0]` and
`band_2sd_proposal_only[1]`, each `0.8797735417416143`, on the cell
`AXIS-A / Sigma=cov_err (first-order, no curvature block) / near-null(j=0)`. They are not lost. They
survive in the byte-retained v5 record `artifacts/c12_governed/coverage_v5_te_review.json` (sha256
`38c06c2cc73844a7262654f14e21e93916b88650aa1e1287077eecbcc75df2bb`, 68,257 bytes), and
`docs/design/c12_v6_lineage.md` section 5 lists them with their old values.

The substantive defect the removal repairs is worth naming, because it is why the removal is an
improvement and not a loss: the v5 band was `[0.8797735417416143, 0.8797735417416143]`, of width zero. A
band of width zero reads as perfect knowledge, whereas the cell's `deff_status` was already
`NOT_ESTIMABLE`. In v6 the same cell carries `sd_coverage = null`, `band_2sd_proposal_only = null`,
`band_prospective_2sd = null`, `se_inflation_factor_declared = null`, `outcome = "DEGENERATE"` and
`deff_status = "NOT_ESTIMABLE"`, with a reason string that says in words that the null means unavailable
and not zero.

The mechanism that types a null rather than leaving it blank is recorded per cell: `band_status` is 8 ×
`PRECLARED_TOLERANCE_UNAVAILABLE` and 1 × `PROSPECTIVE`, `band_reason` is non-null in 9 of 9 cells, and
the eight non-prospective strings begin `predeclared tolerance unavailable: no standard-error inflation
factor`. An absent band and an unavailable band are therefore distinguishable by a reader without
external knowledge.

## Q3 — the one-cell PASS, with prospective status unverified

**Ruling: accept with conditions.** The review supplied the sentence this result may be reported with,
and this is the only one:

> One eligible cell satisfied the recorded model-side coverage tolerance using an independently
> established, reference-normalised inflation factor.

The sentence above is the review's, reported in its 2026-12-08 amended form: *predeclared* reads
*recorded*. That amendment is the ruling of that date, not an editorial preference.

**F_ref and F_obs are distinct quantities and must never be interchanged.** F_ref =
`5.62287795568153`, declared and frozen from the pilot and carried into the artefact as
`se_inflation_factor_declared`. F_obs = `5.6254085199849655`, measured on the evaluation draws and
published on the same cell as `se_inflation_factor` and `design_effect`. Publishing both on the cell is
what makes the distinction auditable instead of implicit.

Three numerically close factors exist in this tree and are kept apart rather than collapsed:

| Value | Where it is, as measured | Normalisation |
| --- | --- | --- |
| `5.6296895085774485` | `artifacts/c12_nearnull_pilot/summary.json`, `_provenance.caveats`; absent from the v6 artefact | observed-coverage binomial SE — descriptive, retained in history |
| `5.62287795568153` | `se_inflation_factor_declared` on all nine v6 tolerance cells; `cells['A/strong(j=1)']['se_inflation_factor']` in the pilot summary | `p_ref` — the admissible frozen factor |
| `5.6254085199849655` | `se_inflation_factor` and `design_effect` on the AXIS-A strong cell of the v6 artefact | the evaluation cell's own measured factor |

The first and second are "NOT interchangeable" in the caveat's own words and differ by
`0.0068115528959182825` (`1.2099e-3` relative). The second and third differ by `0.0025305643034352343`
(`4.5005e-4` relative). The caveat also fixes what may be done with them: the observed-coverage value is
compared against and never substituted into the `p_ref` table, and the evaluation run's observed coverage
never modifies the factor. The governing rule is stated in
`docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md:38`:

> GOVERNING NORMALISATION FOR THE PROSPECTIVE TOLERANCE IS THE PREDECLARED REFERENCE PROBABILITY p_ref,
> NOT THE OBSERVED COVERAGE p_hat

**Scope limits, which are part of the ruling.** This result establishes no physical accuracy. It
establishes nothing about any other cell. The B-axis cells are not eligible for the prospective band
and are unaffected by it. It is not a C12 gate pass.

### Q3 provenance: what is committed, and what is not

What is committed, and measured. The pilot is separately frozen and separately digested: pilot draws at
`artifacts/c12_deff_pilot/state.npz`, sha256
`325a9094c1e438843b99f5e3379f5fa81b04461573267f44ee31580a2f15ad7f`, 10,241,042 bytes, 20,000 trials, seed
root 20261207, chunked 10 × 2,000; evaluation draws at `artifacts/c12_phase_probe/errors_n4000.npz`,
sha256 `ddbcf29325bcb9ee13563b17cd8be2766d0bd07132563e26689ca59eb87c5991`, 2,048,514 bytes, 4,000 trials,
seed root 20240117. The pilot summary records `seed_roots_distinct` `true` and `n_shared_draw_rows` `0`,
obtained by "row-wise blake2b-128 digests of both errors arrays, intersected", and records the evaluation
draws' role as `"disjointness assertion only (never measured in the default mode)"`. The pilot freeze is
commit `695d3e5` (2026-12-07 23:16:08 +0000); the v6 artefact is emitted at commit `6bd663d` (2026-12-08
14:48:35 +0000). The pilot's factor is stable across its ten chunks: `f_chunk_sd` `0.04326378482918843`,
minimum `5.563579565887439`, maximum `5.698254402697392`.

**The gap, stated plainly.** No committed file asserts, in words, that the pilot configuration, factor
and normalisation were frozen before the evaluation run. The search behind that negative claim: no file
under `docs/` from an earlier commit names the pilot seed `20261207` at all — the only `docs/` files that
do name it are the two written this round. The TE disposition that admitted the pilot is recorded in one
place only, the untracked working document `.thoughtmachine/working_docs/c12_v5_te_rulings.json`, and the
committed note that points to it disowns that document in its own words: "That document is a working aid,
not a committed record: it is not in a clean checkout"
(`docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md:30`–`:31`). The ordering
therefore rests on commit metadata and timestamps and **not** on a committed pre-registration. The word
`prospective` remains in the record as a **stored field value**, and is read as a status the band has
**not established**. On the theory-engineering ruling of 2026-12-08 the word is retired as a status value:
it survives as the frozen artefact's own bytes, not as this document's endorsement. The interim reportable
form for this cell is *a PASS against the recorded tolerance, with prospective status unverified*, and the
standard that replaces the single word is `docs/design/c12_tolerance_declaration_status.md`.

**A second, narrower caveat.** The claim that the run never used its own measured factor holds for the
prospective band only. The same record publishes `band_predeclared_2sd` =
`[0.6680637754134341, 0.6973362245865659]`, which is derived from this run's own measured factor, and the
eight non-prospective `band_reason` strings say so explicitly.

**Disposition.** The question was put to the theory-engineering review and answered on 2026-12-08: a
commit-metadata ordering is **not** sufficient to sustain the word `prospective`. Three claims were
separated, and only the second supports it. (i) An earlier commit with a later run shows only that the
tolerance was in the repository before the evaluation *commit*, not before the evaluation *data existed*.
(ii) Genuinely prospective means declared before the evaluation draws are *generated*, and immutable once
they exist. (iii) A declaration made after the draws existed but before their outcomes were examined is a
prospective analysis plan under a blinded protocol, not predeclared-before-data. The chain that must hold
is `t_pilot < t_declaration < t_evaluation_draws < t_evaluation`, with evidence required per event. The
framework, the vocabulary that replaces the single word, and what a future record must carry are in
`docs/design/c12_tolerance_declaration_status.md`; that note, not this adjudication, governs future
records.

Applied here, the chain **fails by inversion**. `artifacts/c12_governed/coverage.json` names
`artifacts/c12_phase_probe/errors_n4000.npz` as its draw set, with `n_trials` 4000 and seed 20240117 --
the same draws this band judges -- and it was committed at `8b1934f`, 2026-12-07 16:05:53, which is 7 h
10 min *before* the pilot freeze at `695d3e5`, 23:16:08, the only commit carrying the factor, and 22 h
before the v6 artefact at `6bd663d`. The draws were consumed and their coverage recorded before the
declaration existed. Two limits hold that finding to what it is. `coverage.json` pins the draw *path, seed
and trial count* but no digest of the `.npz`, so which bytes were on disk then is unpinned. And the `.npz`
is untracked -- `git log` over its path returns nothing at all -- so its generation time is unreadable from
the repository. The claim is about first recorded *use*, not about which bytes were present.

The numerical result is untouched: `0.683484375` lies inside `band_prospective_2sd`. It is reported as
**a PASS against the recorded tolerance, with prospective status unverified**. Which of `PREDECLARED` /
`BLINDED_ANALYSIS_PLAN` / `POST_HOC` names this band is **not** decided here and is escalated:
`PREDECLARED` is excluded by the inversion; `BLINDED_ANALYSIS_PLAN` appears excluded because outcomes were
recorded at 16:05:53, before the declaration; and `POST_HOC` -- *selected or modified* after access to
outcomes -- fits poorly for a factor drawn from a disjoint pilot with `n_shared_draw_rows` 0.

The full provenance record, including the pilot's chunk structure, is in
`docs/design/c12_v6_q3_provenance.md`.

## Q4 — the seven unrelated changes, and the two sub-deltas

**Ruling: accept with conditions, and no clean-base regeneration.** The 54-leaf delta must be partitioned
into sub-deltas so that a reader can separate a repair from features. It is not correct to describe all
54 leaves as prospective-band changes.

The review's own wording gives the split as 47 + 7. That total is right and the substance is the review's;
the partition recorded here differs in one leaf, because the volatile `wall_time_s` leaf is runtime
metadata and not a feature: **46 feature changes + 7 nullability repairs + 1 volatile change = 54.** The
requirement the ruling states, that the repair be distinguishable from the features, is met more sharply
by 46/7/1. No ruling depends on which grouping is written down.

The seven repair leaves are all on the single DEGENERATE cell `AXIS-A / Sigma=cov_err (first-order, no
curvature block) / near-null(j=0)`; the prefix `…/summary/…` below abbreviates
`S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err`, the mirror
of `S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)`.

| # | leaf | old value | new value |
| --- | --- | --- | --- |
| 1 | `near-null(j=0)/sd_coverage` | `0.0` | `null` |
| 2 | `…/summary/…/sd_coverage` | `0.0` | `null` |
| 3 | `near-null(j=0)/reason` | `Insufficient coverage events for a reliable cluster variance estimate` | the same sentence extended: `…; sd(coverage) and every band derived from it are therefore null (unavailable), not zero` |
| 4 | `…/summary/…/reason` | as row 3 | as row 3 |
| 5 | `near-null(j=0)/band_2sd_proposal_only[0]` | `0.8797735417416143` | absent |
| 6 | `near-null(j=0)/band_2sd_proposal_only[1]` | `0.8797735417416143` | absent |
| 7 | `near-null(j=0)/band_2sd_proposal_only` | absent | `null` |

For all seven: introducing commit `1cf91e7` (2026-12-08 01:47:58 +0000), subject "c12: Q2 -- a null
sd_coverage MEANS UNAVAILABLE, not a measured zero", whose changed files are exactly
`experiments/c12_governed_coverage.py`, `experiments/c12_v5_preview.py` and
`tests/test_c12_tolerance_record.py`. Why they belong in v6: a null dispersion means unavailable and not a
measured zero; the correction landed after the v5 artefact had been emitted at `561301` (2026-12-07
23:56:02 +0000), so v6 is the first artefact in the tree to carry it. Regression test:
`tests/test_c12_tolerance_record.py`, created in the same commit, which asserts `is None` for
`sd_coverage`, `band_2sd_proposal_only`, `z`, `design_effect`, `se_inflation_factor` and
`variance_design_effect` on a degenerate cell, and asserts `rec["outcome"] == "DEGENERATE"`.

The cell carries seven changed leaves and not eleven because it also gains `band_prospective_2sd` =
`null`, `band_reason`, `band_status` and `se_inflation_factor_declared` = `null`, which are general v6
schema additions applied to every cell, not part of the repair.

Separately, and not part of the repair: the label rename in category (ii). `NOT_NEAR_NULL_DOMINATED`
splits 3 + 6 = 9, with 3 on `A_model_covariance_eigenbasis_GOVERNED` becoming
`NEAR_NULL_DIRECTION_RESOLVED_IN_NO_BIN` and 6 on `A_sensitivity_covariance_with_declared_curvature` and
`B_empirical_residual_covariance_eigenbasis_EXPLORATORY` becoming
`NEAR_NULL_DIRECTION_RESOLVED_IN_AT_LEAST_ONE_BIN`. Counted inside the artefact independently of the
delta tool: the new true-direction literal appears 6 times, the new false-direction literal 3 times, the
old literal 0 times. Nothing in category (ii) is a payload defect and nothing in it is a v6 feature.

## Q5 — C9 sequencing: repair and verify the launch plane first

**Ruling: option (b).** The control is split in two, and the split is the substance of the ruling:

- **Experiment A** — an acquisition-chain diagnostic performed with the current, uncorrected chain. Raw
  data is preserved, contamination is reported honestly, and it may legitimately conclude that the chain
  is unsuitable for the measurement. It must **not** be presented as a governed physical C9 failure in
  either direction: it neither passes nor fails C9, carries no C9 weight, and must not be cited as a C9
  failure.
- **Experiment B** — the governed C9 measurement, performed only after the launch plane is corrected and
  the calibration/reference plane is independently verified.

The principle the ruling affirms, and which the split implements: preserve truthful failures, but a
failure must be attributable to the thing we intended to test.

The already-completed pre-registered pulse-reflection control is therefore **Experiment A** under this
ruling. Its outcome facts, without embellishment: `passed=false`, 2 of 4 stations inside the `|Gamma|`
band `[0.80, 1.25]` at sign -1 where 3 were required, `stations_ok` `2`, `instrument` `unproven`. The
diagnosis of why it failed is in `docs/design/port_termination_design_note.md` section 1 and is not
restated here. Experiment B has not been performed, and the artefact it requires does not exist in this
tree.

## Q6 — pinning the v6 payload digest

**Ruling: ACCEPT.** The deliverable is `artifacts/c12_governed/coverage_v6_reviewed.json`, a
byte-identical snapshot of the generator's output, created once and never regenerated. Two digests are
recorded, and they are different quantities:

| Quantity | Value | Size |
| --- | --- | --- |
| canonical scientific-payload sha256 | `cefb34a133dfaa849f9187e49cdddd7271e35db9a7a309f7fe55028d33a4f83c` | 74,583 B serialised |
| full-file raw byte sha256 | `eff7d101234a102b428c386f4502d7ae70c26afa58e8d6a83e81fd1f63302b17` | 74,619 B on disk |

The payload-digest rule, as implemented: parse the file as JSON preserving key order, drop exactly the
keys in the declared volatile set, re-serialise with `json.dumps(obj, indent=2, sort_keys=False)` plus a
trailing newline, encode UTF-8, and hash. It is not a sorted serialisation and not a raw-byte digest.

The exclusion list is declared and narrow: exactly one key, `wall_time_s`, volatile execution metadata
only. It is disjoint from every other top-level key. Scientific fields, references, tolerances, outcomes
and provenance are never excluded. The artefact's 12 top-level keys, in file order, are `script`,
`what_this_is`, `sources`, `component_convention`, `reproduction_gate`, `declared_channels_primary`,
`preregistered_band`, `axes`, `S6_shape_diagnostics`, `S7_independence_and_tolerance`, `wall_time_s` and
`s8_exact_model_coverage`.

`tests/test_c12_v6_reviewed.py` pins this in four arms: the reviewed payload digest
(`test_1_the_reviewed_payload_is_the_reviewed_payload`); the volatile-key set, its single membership and
its disjointness from every other top-level key
(`test_2_the_volatile_keys_are_execution_metadata_and_nothing_else`); the identity of the snapshot with
the generator output, as an early warning if a future regeneration moves the physics
(`test_3_the_snapshot_and_the_band_file_are_one_record`); and the raw bytes
(`test_4_the_reviewed_bytes_are_pinned_raw`). The fourth arm is stronger than the first and is safe
precisely because the snapshot is never regenerated.

Three limits are stated rather than left implicit. The test pins the snapshot and does not pin or require
the canonical `coverage.json`, which is not forced to become v6. A future correction produces a v7 with
its own digest, and the v6 fixture is never silently updated. And the test was authored in the same work
as the snapshot it pins, so it is a commitment device from here on rather than independent corroboration
of the numbers it records.

## What this part does not do

It closes no gate, promotes nothing to canonical, re-emits no artefact and supersedes no file. Every
number in it was measured on the working tree, except the commit identities, subjects, timestamps and
changed-file lists, which are quoted from `git log` and are labelled as such here because they are the one
class of fact this record carries on quotation rather than on measurement.
