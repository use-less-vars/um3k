# C12: TE ruling — p_ref governs the prospective tolerance

Record of the theory engineer's ruling that the PREDECLARED reference probability governs the
C12 prospective tolerance, and that the observed coverage does not.

| Field | Value |
| --- | --- |
| Recorded by | The agent, from the theory engineer's instruction |
| Date recorded | 2026-12-08 |
| Governs | The AXIS-A strong factor emitted by `experiments/c12_nearnull_pilot.py` into `artifacts/c12_nearnull_pilot/summary.json`, and the observed-coverage binomial SE that `experiments/c12_deff_core.py` reports as `naive_binomial` and consumes as `design_effect`. |
| Authority | The theory engineer's own copy. This file is a record of it, not the ruling itself. |

## How this ruling is cited

**The theory engineer did not number this ruling, and this file does not number it either.** It
must be cited by its title, or by this path, never by a bare `Qn`.

This is not pedantry. The earlier, closed v5 theory-review round already uses the numbers Q1..Q6
for its own dispositions, in `docs/design/c12_v5_te_dispositions_and_blockers.md`; a bare "Q5"
would therefore point at two different rulings and could not be resolved by a reader. Those
Q1..Q6 dispositions are **NOT** the rulings in this file.

## The other items of this exchange are not restated here

The 2026-12-08 exchange carried other items besides this ruling. They are **not** restated,
paraphrased or summarised in this file, because this file is the record of this ruling only and is
not the record of the round. They were returned separately, and the only record of them in this
tree is the untracked working document `.thoughtmachine/working_docs/c12_v5_te_rulings.json`,
section `te_ruling_round3_verbatim` (headed "# TE ROUND 3 — Q1–Q4 RULINGS, VERBATIM
(2026-12-08)"). That document is a working aid, not a committed record: it is not in a clean
checkout. Anyone needing those items must go there, or to the ruling as returned — not to this
file.

The text below is the ruling verbatim.

## TE ruling: p_ref governs the prospective tolerance; observed coverage does not

GOVERNING NORMALISATION FOR THE PROSPECTIVE TOLERANCE IS THE PREDECLARED REFERENCE PROBABILITY p_ref, NOT THE OBSERVED COVERAGE p_hat.

`F_ref = sqrt( K * Var_pilot(Y) / (p_ref*(1-p_ref)) )`

Conversion: `F_ref = F_phat * sqrt( p_hat*(1-p_hat) / (p_ref*(1-p_ref)) )`

Admissible frozen factor for AXIS-A strong = 5.62287795568153.

5.6296895085774485 remains valid under empirical p_hat normalisation; NOT the factor for the
reference-normalised prospective tolerance; retained in history; value superseded for the
governed table.

No new pilot required solely for the conversion if pilot variance estimate, branch, axis, N, K
unchanged.

Prospective SE = `F_ref * sqrt(p_ref*(1-p_ref)/(N*K))`; evaluation run's observed coverage must
never modify F_ref.

Both B cells stay INELIGIBLE/non-prospective, descriptive diagnostics only, never governed
PASS/FAIL, bands never predeclared acceptance bands.

C12 remains OPEN.

## What this record settles, and where it lands in the tree

**1. Which of the two numbers is governed.** The AXIS-A strong cell of
`artifacts/c12_nearnull_pilot/summary.json` emits `se_inflation_factor` = 5.62287795568153,
dividing sd(coverage) by the binomial SE taken at the PREDECLARED reference p_ref. That is the
admissible frozen factor. 5.6296895085774485, which the deff pilot recorded on its
observed-coverage denominator, remains a valid measurement of the same sd(coverage) under a
different normalisation: it is retained in history, it is recomputed and printed for comparison,
and it is never substituted into the p_ref table. Neither value is deleted from the tree, and the
two are not interchangeable — only one of them governs.

**2. The descriptive denominator inside the extracted oracle, and why this record carries the
note.** `c12_deff_core.tolerance_records` divides the same sd(coverage) by
`sqrt(cov*(1-cov)/(n_trials*n_indicators))`, where `cov` is the cell's own OBSERVED coverage.
Under this ruling that divisor is descriptive, not prospective: it is the normalisation the deff
pilot recorded, it is what makes the bit-exact reconciliation of the recorded 5.6296895085774485
possible, and it is not the prospective normalisation. **No comment saying so was added to
`experiments/c12_deff_core.py`, and that module is deliberately left byte-identical.** The reason
is recorded, not assumed: `experiments/c12_deff_pilot.py` records
`core.file_sha256(experiments/c12_deff_core.py)` in its artefact provenance, under
`provenance_hashes`, and the recorded value 62502e5fe63d610b7076300ed038a669237f8e129739273c6744120fcc58818c
in `artifacts/c12_deff_pilot/summary.json` is the digest of the current bytes of that file — so
any edit, comment or not, invalidates a recorded digest of the frozen extracted-v4 oracle. The
note therefore lives here, in the governed record, and the arithmetic-carrying module is
untouched: `--verify-frozen` still reproduces the deff pilot bit-exactly.

**3. Both AXIS-B cells.** They were already non-prospective before this ruling: their direction
AND their covariance come from the draws being measured, so their factors are measured but
ineligible for predeclaration, and they carry no acceptance band of any kind. This ruling does
not change that; it restates it as part of the governed record. Neither B cell is a governed
PASS/FAIL, and no band belonging to either B cell is described anywhere as a predeclared
acceptance band.

**4. What the conversion does not cost.** Because the ruling converts rather than re-measures, no
new pilot run is required solely for the p_hat to p_ref conversion while the pilot variance
estimate, the branch, the axis, N and K are unchanged.

## What this record does not do

- It does not close C12. The gate remains OPEN, no PASS/FAIL verdict is asserted anywhere in this
  tree, and nothing here is an acceptance.
- It does not promote any factor to canonical status, does not authorise any regeneration under
  `artifacts/c12_governed/`, and creates no v6 artefact.
- It does not delete, re-derive or re-measure 5.6296895085774485, and it does not weaken the
  bit-exact reconciliation of that recorded value.
- It does not authorise a pilot run: per the ruling, none is required solely for the conversion
  under the conditions stated above.
- It does not edit `experiments/c12_deff_core.py`, and it does not extend the closed Q1..Q6
  dispositions record, which is scoped to the earlier v5 theory review.
- It does not record, paraphrase or vouch for the other items of the 2026-12-08 exchange.
