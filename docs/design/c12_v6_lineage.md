# C12 v6 — lineage and supersession of the governed coverage record

Status: branch `sparams/one-port-contract`, **C12 gate OPEN**. Date: 2026-12-08.

This note supersedes `artifacts/c12_governed/coverage_v5_te_review.json` **as the reviewed record for the
prospective-band work**. It supersedes it at exactly one level — *which file is the current record*. It
does not rewrite, re-emit, move or delete a single byte of v5, and it does not touch the canonical
artefact `artifacts/c12_governed/coverage.json`. Nothing here is promoted to canonical, and no gate is
closed by this note.

Every number below is measured. Where an attribution is inferred rather than measured it is labelled
**INFERRED** at the point of use.

Related record left unedited by this note: `docs/design/c12_v6_spec.md` is the declaration of intent,
committed before any v6 code existed. It is deliberately not updated here, so that it keeps that
property.

## 1. Status of the three governed artefacts

The three files are distinct and are not interchangeable. In particular the existence of v6 does not
change the status of either predecessor.

| Path | Status | sha256 | Bytes |
| --- | --- | --- | --- |
| `artifacts/c12_governed/coverage.json` | **CANONICAL. Not superseded. Bytes untouched.** Pinned as `SHA_CANONICAL` at `tests/test_c12_nearnull_tolerance.py:354` | `a230971340047080935fba396199da0a5a77de670fcf25b486395cdc810a32f6` | 57,557 B |
| `artifacts/c12_governed/coverage_v5_te_review.json` | **SUPERSEDED as the reviewed record, RETAINED. Bytes untouched.** | `38c06c2cc73844a7262654f14e21e93916b88650aa1e1287077eecbcc75df2bb` | 68,257 B |
| `artifacts/c12_governed/coverage_v6_prospective_band.json` | **Current REVIEWED record for the prospective-band work.** | working-tree file `eff7d101234a102b428c386f4502d7ae70c26afa58e8d6a83e81fd1f63302b17`; canonical payload `cefb34a133dfaa849f9187e49cdddd7271e35db9a7a309f7fe55028d33a4f83c` | 74,619 B |

v6 shape: 12 top-level keys, 9 tolerance cells.

**Canonical payload sha256** is defined as the sha256 of the payload with `wall_time_s` popped, then
re-serialised with `indent=2, sort_keys=False` plus a trailing newline. It was measured identical across
two independent runs of the generator.

## 2. Why v6 exists

The governing ruling requires the prospective tolerance to be normalised on the **PREDECLARED** `p_ref`:
the band must be computed from `F_ref`, `p_ref`, `n_trials` and `k`, and must never depend on the measured
`sd_y`.

The v5 record contains **no prospective cell at all**, because no inflation factor had been frozen at the
time v5 was emitted. v6 adds that cell. That is the whole of the change in intent.

Adding a prospective cell **does not promote anything to canonical** and **does not close the C12 gate**.

## 3. Regeneration history, with the proof

The v6 artefact was committed at `6bd663d` with `wall_time_s` = `9.996251814067364`
(committed file sha256 recorded as the truncated prefix `6376b02d…` — only those eight leading hex characters
are recorded. The remaining characters were not measured and are not reconstructed here, and the committed
blob itself was not re-hashed in the preparation of this note).

A subsequent change to `experiments/c12_governed_coverage.py` — call it **FIX-1** — made one console
print line `None`-safe. At a DEGENERATE cell `se_inflation_factor` is `None`, and the old
`f"{f_infl:.6f}"` raised

```
TypeError: unsupported format string passed to NoneType.__format__
```

It now uses the existing `n/a` idiom.

The artefact was then regenerated. Working-tree `wall_time_s` = `8.990119273075834`, file sha256
`eff7d101234a102b428c386f4502d7ae70c26afa58e8d6a83e81fd1f63302b17`.

**Measured:** a tracked `git diff` of that one path between `6bd663d` and the working tree shows **exactly
one changed line — `wall_time_s` — and no other byte.**

**Consequence, stated explicitly:** FIX-1 changed zero payload bytes. Therefore the canonical payload sha
`cefb34a1…` must be identical for the committed file and for the working-tree file — that identity is a
deduction from the measured one-line diff above, not a second hash of the committed blob — and the difference
between the two file shas (`6376b02d…` and `eff7d101…`, both quoted as truncated prefixes) is accounted for by
the timed field alone. This is why **the canonical payload sha, not the file sha, is the reproducibility
invariant**: the file sha necessarily moves whenever a run takes a different length of time, and carries no
information about the payload.

## 4. The v5 → v6 delta, as measured

Measured by `experiments/c12_delta_v5_v6.py`; output at
`artifacts/c12_delta/c12_v5_to_v6_delta_recomputed.json`, sha256
`96eb1eb36c1fb757246bc3f27ca0dbb2fb8da0e010d84f703ee71e044f72c5d6`, 84,682 B.

| Quantity | Count |
| --- | --- |
| OLD (v5) leaves | 1,197 |
| NEW (v6) leaves | 1,233 |
| common | 1,195 |
| changed | 14 |
| added | 38 |
| removed | 2 |
| entries (14 + 38 + 2) | 54 |
| band flips | 0 |
| UNCLASSIFIED entries | none |

**Caveat on the zero-flip result.** A 0-flip outcome is *not* an artefact of the bracket/indexing bug.
Applying the base rule, 27 leaves per file are flip-eligible, and none of them changed; under the
whole-key rule the count would be 0. The zero is a property of the data, not of the comparison.

The four categories reconcile exactly to 54:

| # | Category | Leaves | Notes |
| --- | --- | --- | --- |
| (i) | v6 feature, added | 37 | `band_prospective_2sd` 10, `band_status` 9, `band_reason` 9, `se_inflation_factor_declared` 9 |
| (ii) | Q4 rename, changed | 9 | predicted 6; the artefact's count of 9 governs |
| (iii) | CODE DRIFT, not a v6 feature | 7 | all on one DEGENERATE cell; see below |
| (iv) | volatile | 1 | `wall_time_s` |

**(i) v6 feature — 37 added, 0 changed.** `band_prospective_2sd` contributes 10 leaves: 8 cells
contribute a single `null` leaf, and the prospective cell contributes `[0]` and `[1]`. `band_status`
contributes 9, `band_reason` 9, `se_inflation_factor_declared` 9. There are **zero *changed* leaves in this
category**: all 20 pre-existing keys of every cell are byte-identical apart from the leaves counted under
(iii).

**(ii) Q4 rename — 9 changed.** Both literals are in the Q4 family:

| Old literal | New literal | Axis | Count |
| --- | --- | --- | --- |
| `NOT_NEAR_NULL_DOMINATED` | `NEAR_NULL_DIRECTION_RESOLVED_IN_NO_BIN` | `A_model_covariance_eigenbasis_GOVERNED` | 3 (3 centrings) |
| `NOT_NEAR_NULL_DOMINATED` | `NEAR_NULL_DIRECTION_RESOLVED_IN_AT_LEAST_ONE_BIN` | `A_sensitivity_covariance_with_declared_curvature`, `B_empirical_residual_covariance_eigenbasis_EXPLORATORY` | 6 (3 centrings each) |

A prediction of 6 was made before the delta was measured. The artefact returned 9 and the artefact's count
is the one recorded here.

**(iii) CODE DRIFT — 7 leaves, not a v6 feature.** All seven are on the single DEGENERATE cell
`AXIS-A … Sigma=cov_err (first-order, no curvature block) / near-null(j=0)`:

* 4 changed: `sd_coverage` `0.0` → `null`, and an extended `reason` string. Each occurs twice — once in
  the tolerance cell, once at
  `S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err`.
* 2 removed.
* 1 added.

Attribution: the cause is the "NULL MEANS UNAVAILABLE, NOT A MEASURED ZERO" change landing after the v5
emission. **INFERRED** — this attribution could not be confirmed against git history from inside the
worker sandbox, which has no git binary.

**(iv) volatile — 1.** `wall_time_s` `2.940501416916959` → `8.990119273075834`.

**UNCLASSIFIED entries: none.**

## 5. v6 is NOT a strict superset of v5

**v6 is not a strict superset of v5.** Two leaves present in v5 do not exist in v6.

| Removed leaf | Old value |
| --- | --- |
| `S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_2sd_proposal_only[0]` | `0.8797735417416143` |
| `S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_2sd_proposal_only[1]` | `0.8797735417416143` |

That cell now carries `band_2sd_proposal_only = null` — the single added leaf of category (iii) — together
with `sd_coverage = null`, `outcome = "DEGENERATE"`, `deff_status = "NOT_ESTIMABLE"`. In one sentence: one
list-valued field became null-valued on one cell.

This was checked for downstream breakage. There is no unguarded `[0]`/`[1]` indexing anywhere:

* `tests/test_c12_tolerance_record.py:119-122` guards with `band is not None and len(band) == 2` inside
  the ESTIMABLE arm;
* `tests/test_c12_tolerance_record.py:79` and `:146` assert `is None`;
* `experiments/c12_v5_preview.py:225` tests `band is None` (the `:223` line immediately above it is the
  assignment `band = rec["band_2sd_proposal_only"]`, not the test);
* print sites go through `band_text()` / `repr`.

Nothing breaks.

## 6. The prospective cell

The cell is `AXIS-A / Sigma=cov_err (first-order, no curvature block) / strong(j=1)`.

| Field | Value |
| --- | --- |
| measured coverage | `0.683484375` |
| `outcome` | `'PASS'` |
| verdict basis | containment in `band_prospective_2sd` `[0.6680703594521478, 0.6973296405478522]` |
| comparison band | `band_predeclared_2sd` `[0.6680637754134341, 0.6973362245865659]` |
| measured `se_inflation_factor` = `design_effect` | `5.6254085199849655` |
| `se_inflation_factor_declared` | `5.62287795568153` |

The verdict is insensitive to which of the two bands is used: the measured coverage lies inside both.

Artefact-wide facts, measured on the v6 file:

* `band_status` = 8 × `PREDECLARED_TOLERANCE_UNAVAILABLE` + 1 × `PROSPECTIVE`.
* `band_reason` is non-null in 9/9 cells.
* The phrase `predeclared tolerance unavailable` appears 8 times.
* The ruling path appears 9 times.
* No `Q4` or `Q5` string appears in any `band_reason`.
* Observed `outcome` values are `['DEGENERATE','NOT_APPLICABLE','NO_REFERENCE','PASS']`, all contained in
  `BAND_OUTCOMES`.
* The string `5.6296895085774485` is absent.
* Rename counting inside the artefact: new true-direction literal 6×, new false-direction literal 3×, old
  literal 0×.

### Why the PASS is trustworthy, and the limit of that claim

At this cell both the v5 branch and the prospective branch yield PASS, so agreement alone proves nothing.
A probe was therefore run at coverage `0.64` — inside v5's ±0.05 window, outside the prospective band:

| `declared_factor` | outcome |
| --- | --- |
| `None` | PASS |
| `5.62287795568153` | FAIL |

In both runs `se_inflation_factor` / `design_effect` / `variance_design_effect` stayed identical at
`5.590914275709306` / `5.590914275709306` / `31.25832243833011`. The new branch is therefore genuinely
reached, and nothing is clobbered. The probe was mirrored at `0.72` with the same result.

The outcome chain in `experiments/c12_governed_coverage.py:547-563` is:

```
if not has_ref        -> ...
elif degenerate       -> ...
elif declared is not None -> ...
elif is_strong        -> ...
else                  -> ...
```

followed by `assert outcome in BAND_OUTCOMES` at `:572`, outside the ladder range. The third branch —
`elif declared is not None` — is the one reached at this cell. Note that `elif degenerate` sits *above*
`elif declared`, which is precisely why FIX-1 (section 3) was needed.

## 7. Reproduction

```
python3 experiments/c12_governed_coverage.py --output artifacts/c12_governed/coverage_v6_prospective_band.json
```

About 9.4 s wall clock; the timed field is the only field expected to differ between runs.

The delta is reproduced by `experiments/c12_delta_v5_v6.py`. That tool refuses an `--out` path resolving to
either of its inputs.

Digests that are frozen, and were verified unchanged throughout this work:

| Path | sha256 |
| --- | --- |
| `artifacts/c12_governed/coverage.json` | `a230971340047080935fba396199da0a5a77de670fcf25b486395cdc810a32f6` |
| `artifacts/c12_governed/nearnull_band.json` | `e99fdec166cec1352a300b079972a5c05ef44b73399214c38419193de38dad76` |
| `experiments/c12_deff_core.py` | `62502e5fe63d610b7076300ed038a669237f8e129739273c6744120fcc58818c` |
| `experiments/c12_delta.py` | `96e0dd378c77aa778d6141e289996dbf1286adb3c17df5ceb5bb74ad3b185a62` |

`experiments/c12_delta.py` was deliberately **not** edited: its rationale text correctly describes the
v5/v4 side.

## 8. What is NOT claimed

* The **C12 gate remains OPEN**. No gate is closed by this note or by v6.
* **Nothing is promoted to canonical.** `coverage.json` keeps its status and its bytes.
* The prospective PASS is a **containment statement about one cell**. It is not an acceptance of the model.
* The near-null axis remains **PROPOSAL ONLY**, with no PASS and no FAIL.
* FIX-1 was a **print-line defect**, not a physics defect. It removed a crash on a `None` value; it changed
  no payload byte.
* No claim is made here about whether the declared model is correct, calibrated, or certified.

## 9. Test coverage

**No test asserts anything about the v6 artefact.**

`tests/test_c12_nearnull_tolerance.py` still pins `coverage.json`; its 12 tests pass. The v6 file is
currently guarded by **review, not by CI**. A regeneration that silently changed a v6 payload byte would
not be caught by the test suite as it stands.
