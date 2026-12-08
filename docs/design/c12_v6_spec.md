# C12 v6 - declaration of intent

**Status: DECLARATION ONLY.** This document is committed **before any v6 code exists**. It
creates no artefact, asserts no verdict, and closes nothing. It states what v6 must do, and makes
no claim whatsoever about the contents of any v6 artefact, because at the time of this commit
there is no v6 artefact to describe. Every number quoted below is taken from the record it is
attributed to; nothing here is derived from a v6 run.

| Field | Value |
| --- | --- |
| Scope | The v6 sibling of the S7-TOLERANCE tolerance table |
| Authority | The TE ruling `docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md` |
| Current record | `artifacts/c12_governed/coverage_v5_te_review.json` (68,257 B), the current REVIEWED record for this table, untouched by this document. The canonical artefact remains `artifacts/c12_governed/coverage.json` (sha-pinned as `SHA_CANONICAL`, `tests/test_c12_nearnull_tolerance.py:354`) |
| Supersedes | Nothing. v5 remains the current record until step (f) below |
| Gate state | `C12 remains OPEN` |

## What v6 is

v6 is a **new sibling artefact**, not an edit and not a repoint. It is written through the
generator's **existing single `--output` knob**
(`experiments/c12_governed_coverage.py:349-353`, default `artifacts/c12_governed/coverage.json`);
v6 introduces **no new flag** and no second write path.

Every prior version of this table was already a new filename, and the directory shows it:
`coverage_v1_curvature_s4_superseded.json`, `coverage_v2_curvature_s3.json`,
`coverage_v3_mean_bonly.json`, `coverage_v4_all_branches.json`, `coverage_v5_te_review.json`.
v6 continues that pattern under a new `--output` path.

Two existing files are **out of bounds** for the v6 run:

* `artifacts/c12_governed/coverage.json` is sha-pinned by
  `tests/test_c12_nearnull_tolerance.py:354` (`assert hashlib.sha256(raw).hexdigest() ==
  SHA_CANONICAL`). It must not be regenerated, repointed or overwritten.
* `artifacts/c12_governed/nearnull_band.json` is frozen and pinned. It must not be regenerated
  or overwritten.

Neither file may be produced as a side effect of the v6 run. The v6 run's only output is the one
`--output` path it is given.

## The one prospective cell

v6 carries **exactly one prospective cell**: `AXIS-A / Sigma=cov_err (first-order, no curvature
block)` / `strong(j=1)`.

Its declared factor is the ruling's admissible frozen factor:

```
F_ref = 5.62287795568153
```

That is the value recorded under `cells["A/strong(j=1)"]["se_inflation_factor"]` in
`artifacts/c12_nearnull_pilot/summary.json`, and it is stated verbatim at line 44 of the ruling
as `Admissible frozen factor for AXIS-A strong = 5.62287795568153.`

The formula it comes from, and the prospective standard error v6 must use, are the ruling's
(lines 40 and 53):

```
F_ref          = sqrt( K * Var_pilot(Y) / (p_ref*(1-p_ref)) )
Prospective SE = F_ref * sqrt( p_ref*(1-p_ref) / (N*K) )
```

with the normalisation the ruling's line 38 fixes:
`GOVERNING NORMALISATION FOR THE PROSPECTIVE TOLERANCE IS THE PREDECLARED REFERENCE PROBABILITY
p_ref, NOT THE OBSERVED COVERAGE p_hat.` For this cell `p_ref` is the preregistered chi2(1)
coverage, `0.6827` (`experiments/c12_governed_coverage.py:79`), and the evaluation run's observed
coverage must never modify `F_ref` (ruling line 54).

**Citation rule.** That ruling was **not numbered**. It must be cited by its title ("p_ref governs
the prospective tolerance") or by its path,
`docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md`, and **never by a bare
`Qn`**: the v5 theory-review round already uses `Q1..Q6` for a different set of dispositions, in
`docs/design/c12_v5_te_dispositions_and_blockers.md`. A bare "Q5" would be unresolvable.

No cell other than this one may be marked prospective. In particular both AXIS-B cells stay
INELIGIBLE/non-prospective, descriptive diagnostics only, never governed PASS/FAIL, their bands
never predeclared acceptance bands (ruling lines 56-57); and AXIS-A-SENS is not covered by the
frozen factor, so no factor is frozen for it here.

## Measured and declared must both be published

The v5 builder is `experiments/c12_governed_coverage.py:409`
`def tolerance_record(coverage, sd_y, n_trials, k, ref, se_inflation_factor=None)`. Inside
`if has_ref and not degenerate:` it contains, at `:466-472`, exactly this:

```python
    if has_ref and not degenerate:
        if se_inflation_factor is None:
            se_infl = (sd_cov / naive) if naive > 0.0 else None
        else:
            se_infl = float(se_inflation_factor)
        if se_infl is not None:
            deff = se_infl
```

That is, when `se_inflation_factor` is supplied it **replaces** the measured `sd_cov / naive`, and
`design_effect` is then assigned **from** `se_inflation_factor`, not computed from the draws.

**The hazard this creates.** Anything that passes the predeclared factor through the existing
`se_inflation_factor` argument would **OVERWRITE the measured design effect with the declared
value** and destroy the audit trail: the artefact would then publish one number, labelled both
"measured" and "declared", and the measurement would be gone with no record that it ever existed.

**The rule v6 must obey.** In v6, `se_inflation_factor` and `design_effect` remain the **MEASURED**
values, computed from the draws exactly as v5 computes them. The declared factor is carried in a
**separate field** and is never written into either of them. Both numbers are published side by
side, and neither is substituted for the other. For AXIS-A / `strong(j=1)` the measured value is
`5.6254085199849655`, which is *not* the declared `5.62287795568153`; the two differ and both must
appear.

The same separation applies to the superseded `p_hat` normalisation: `5.6296895085774485` (ruling
lines 46-48) is the deff pilot's observed-coverage figure, recorded in
`artifacts/c12_deff_pilot/summary.json` as the `design_effect` of the `strong(j=1)` component of
`AXIS-A / Sigma=cov_err (first-order, no curvature block)`, retained in history and
compare-never-substitute; it is not the factor for the governed table, and it must not reappear as
the declared value.

## The v6 field additions

v6 adds **exactly four** per-cell fields, and no others. Every one of the 9 cells carries the v5
20 keys in their existing order, then these four.

| Field | Type | Definition |
| --- | --- | --- |
| `se_inflation_factor_declared` | `float \| null` | The declared frozen factor `F_ref`, published beside — never in place of — the measured `se_inflation_factor` and `design_effect`. Non-null **only** on the one prospective cell (`AXIS-A / Sigma=cov_err (first-order, no curvature block)` / `strong(j=1)`), where it is `5.62287795568153`. Null on every other cell, because no factor is frozen for any of them. |
| `band_prospective_2sd` | `[lo, hi] \| null` | The two-sided 2-SE prospective band, `lo, hi = p_ref - 2*SE_prospective, p_ref + 2*SE_prospective` with `SE_prospective = F_ref * sqrt(p_ref*(1-p_ref)/(N*K))` (ruling line 53) and `F_ref = se_inflation_factor_declared`. Non-null **only** on the one prospective cell; null everywhere else. It is not to be confused with the v5 `band_predeclared_2sd`, which is derived from the MEASURED factor and stays as v5 emitted it. |
| `band_status` | enum: `PROSPECTIVE` \| `PREDECLARED_TOLERANCE_UNAVAILABLE` | Which of the two band regimes the cell is in. `PROSPECTIVE` on exactly the one prospective cell. `PREDECLARED_TOLERANCE_UNAVAILABLE` on the other 8. The enum is closed: no third value. |
| `band_reason` | `str` | Why the cell has the band status it has. **Never null**, on any cell. On the 8 non-prospective cells it must contain, verbatim and greppable, the literal phrase `predeclared tolerance unavailable`; on the one prospective cell it names `F_ref`, the cell, and cites the ruling by title or path (never by a bare `Qn`). |

**`outcome` is unchanged as a vocabulary.** It keeps the five literals `PASS`, `FAIL`,
`DEGENERATE`, `NOT_APPLICABLE`, `NO_REFERENCE`. **No sixth outcome value may be added**, because
`BAND_OUTCOMES` at `experiments/c12_governed_coverage.py:98` is a closed
`frozenset({"PASS", "FAIL", "DEGENERATE", "NOT_APPLICABLE", "NO_REFERENCE"})` and a test asserts
that closure. It follows that "there is no predeclared tolerance for this cell" cannot be
expressed as an outcome. It is expressed as a **field**: `band_status =
PREDECLARED_TOLERANCE_UNAVAILABLE`, with a `band_reason` that contains the literal phrase
`predeclared tolerance unavailable`. That phrase is the greppable handle, and it is a value of
`band_reason`, not of `outcome`.

**How `outcome` is judged in v6.**

* The one prospective cell: `outcome` is judged against **`band_prospective_2sd`** — the
  prospective band — not against `band_predeclared_2sd`.
* Every other cell: the v5 `outcome` is preserved unchanged. That includes the three pooled cells,
  which v5 marked `NO_REFERENCE` because no `p_ref` exists; no band of any kind may be invented
  for them, and they do not acquire one.

## The Q4 rename

The near-null classification carries two literals. They are emitted from **exactly one** code site,
`experiments/c12_governed_coverage.py:196`:

```python
return "NEAR_NULL_DOMINATED" if bool(in_scope.any()) else "NOT_NEAR_NULL_DOMINATED"
```

In the v5 artefact the two literals appear at **exactly 9 sites**, every one of them as the
**value of a `classification` field inside an `axes.*` block** — never as a key, never in prose,
never anywhere else:

* `NOT_NEAR_NULL_DOMINATED`: 3 sites, one per instrument block of `AXIS-A / Sigma=cov_err
  (first-order, no curvature block)`.
* `NEAR_NULL_DOMINATED`: 6 sites — one per instrument block of `AXIS-A-SENS /
  Sigma=cov_err+curvature`, and one per instrument block of `AXIS-B (EXPLORATORY) / Sigma=c_emp`.

The v6 rename changes the **label strings only**, at that one code site, so that the labels name
what is actually being reported rather than reading as a verdict about the component. **Meaning is
preserved exactly**: the predicate `bool(in_scope.any())`, its inputs, its direction, and the
mapping from predicate outcome to label are unchanged; only the string text changes. Both literals
remain in scope and the field remains a classification, not a verdict.

**No test impact is claimed or expected**: no test asserts on either literal. The rename therefore
touches no assertion — and the fact that the strings are unasserted is recorded here, so that a
future reader does not mistake their absence from the test suite for coverage of them.

## Invariants that the v6 delta tooling must honour

The v4→v5 delta (`experiments/c12_delta.py`) hardcodes its filenames — `OLD_JSON =
GOVERNED_DIR / "coverage.json"` and `NEW_JSON = GOVERNED_DIR / "coverage_v5_te_review.json"`
(lines 49-50) — so it **cannot be reused as-is** for v5→v6. v6 needs a **parametrised copy**. The
copy must honour all four of the following; each is a correctness condition, not a style
preference.

1. **The bracket rule.** The leaf base key is `leaf base key = keys[-1].split('[', 1)[0]` —
   computed from the **true key tuple**, not from the joined path. The reason is concrete: dict
   keys legitimately contain brackets. The artefact has keys such as
   `diagnostic_band_would_be[branch=near_null]` and
   `would_be_preregistered_band[branch=strong]`, where the bracket is part of the **key**, not a
   list index. Using the whole last key instead of its base silently scores **ZERO band flips**
   while looking entirely correct — the run succeeds, prints a flip count of 0, and the 18-flip
   v4→v5 set (`c12_delta.py:58`) would have been missed. This is the completeness-claim rule
   **"grep is not completeness"** operating at the level of **field access**: finding that a field
   exists is not finding that every access to it was counted.
2. **List elements append `[i]`.** A list element's path segment is `"<parent>[i]"`, so that
   `band_predeclared_2sd[0]` and `band_2sd_proposal_only[0]` are distinguishable leaves. Note that
   such a leaf's **base** is the number-free field name, which is why numeric band endpoints can
   never be scored as band flips.
3. **`old` / `new` are `repr()` of the Python value**, with the literal `ABSENT` for a path that
   exists on only one side (`encode_value` returns `None` for absent, `encode_type` returns the
   literal string `ABSENT`). Raw values are never compared: `"ESTIMABLE"` must appear as
   `"'ESTIMABLE'"`, inner quotes included.
4. **The flatten refuses a list directly inside a list.** Raising `ValueError` is required, not
   optional: the child path segment would otherwise be built from `path[-1]` — the previous
   *element* — rather than from the key path, silently emitting a wrong path. Refusing to emit a
   wrong path is the only acceptable behaviour.

## Preconditions, in order

These are ordered; the order is part of the specification.

1. **(a) Guard `experiments/c12_nearnull_band_check.py:219` against `None` AND zero, before
   anything repoints.** The line is
   `z_record_sd = (observed - p_primary) / float(sd_coverage)`, with
   `sd_coverage = _pull(record, OBSERVED_ROW_KEY + (SD_COVERAGE_FIELD,))` at `:212`. `_pull`
   passes a JSON null straight through as `None` (it only rewrites *absent* paths into
   `KeyError`), so a **null raises `TypeError`** and a literal **`0.0` raises
   `ZeroDivisionError`**. The guard must handle **both**. The defect is **LATENT, not currently
   firing**: `OBSERVED_ROW_KEY` is `("S7_independence_and_tolerance", "tolerance", "AXIS-A-SENS /
   Sigma=cov_err+curvature", "near-null(j=0)")` and `SOURCE_PATH` is
   `artifacts/c12_governed/coverage.json`, where that cell is non-degenerate (`sd_coverage =
   0.005019464424194281`). It becomes live the moment anything repoints the check at an artefact
   whose near-null cell is degenerate — which is why the guard lands **first**, before any
   repointing.
2. **(b) Declare.** This document.
3. **(c) Implement** the four fields, the measured/declared separation, the `outcome` judging rule
   and the Q4 label rename.
4. **(d) Generate** v6 under a **new filename**, through the existing `--output` knob.
5. **(e) Diff v5 → v6** with a **parametrised copy** of `experiments/c12_delta.py`, honouring all
   four invariants above.
6. **(f) Supersede v5** with a lineage note, recording which file is current and why, without
   rewriting or deleting v5's bytes.
7. **(g) TE adjudication.** The renamed labels, the four fields and the one prospective cell go to
   the theory engineer as a reviewed set.

## No new pilot is required

Ruling lines 50-51, verbatim:

```
No new pilot required solely for the conversion if pilot variance estimate, branch, axis, N, K
unchanged.
```

All five of those quantities are unchanged: the pilot variance estimate, the branch (strong), the
axis (AXIS-A), `N` and `K` are the same inputs the pilot already used. The **pilots are already
committed**, and each directory is attributed to its own driver. `artifacts/c12_deff_pilot/` is
produced by `experiments/c12_deff_pilot.py`, which runs over the frozen extracted-v4 oracle
`experiments/c12_deff_core.py`, whose digest the pilot records under `provenance_hashes` — so the
oracle must never be edited, not even in a comment. `artifacts/c12_nearnull_pilot/` is produced by
`experiments/c12_nearnull_pilot.py` (39,020 B) — so the conversion is arithmetic on an existing
measurement, not a measurement.

The factor `F_ref = 5.62287795568153` above **is the near-null pilot's output**: recorded at
`cells["A/strong(j=1)"]["se_inflation_factor"]` in `artifacts/c12_nearnull_pilot/summary.json`.

**Correction, stated plainly.** An earlier assumption in this work — that a further pilot run must
precede v6 — was **mistaken**, and the mistake was a misreading of *which* cell is short of
information. The strong cell is the **ESTIMABLE** one: it has a factor, and the factor is now
frozen. It is the **near-null** cell that is **DEGENERATE / NOT_ESTIMABLE** — in the v5 artefact
`coverage 0.0`, `sd_coverage 0.0`, `outcome DEGENERATE`, `deff_status NOT_ESTIMABLE` — and no
pilot can convert a degenerate cell into a prospective one. So the pilot run the earlier
assumption called for would not have helped, and is not required.

## What v6 does not do

* It does **not** promote any factor, field or label to canonical status.
* It does **not** assert a verdict. `outcome` records what a band says; it is not an acceptance of
  the estimator anywhere.
* It does **not** close a gate. **`C12 remains OPEN`** (ruling line 59) — before v6, after v6, and
  independent of anything v6 emits.
* It does **not** make any second cell prospective, and does **not** extend
  `PREDECLARED_TOLERANCE_UNAVAILABLE` into an outcome value or a third band regime.
* It does **not** regenerate, repoint or overwrite `coverage.json`,
  `artifacts/c12_governed/nearnull_band.json`, or any v1..v5 sibling.
* It does **not** substitute the declared factor for the measured one anywhere, and does **not**
  delete `5.6296895085774485` from the tree.
