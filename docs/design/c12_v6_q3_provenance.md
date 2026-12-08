# C12 v6 — Q3, provenance of the pilot draws and the evaluation draws

Status: branch `sparams/one-port-contract`, **C12 gate OPEN**. Date: 2026-12-08.

This note supports exactly one adjudication: Q3 of the 2026-12-08 review of the v6 record, which asks
whether the design-effect pilot and the coverage evaluation read **independent draw sets**. It records the
provenance that answers the question; it is not a second lineage note and it supersedes nothing. The
lineage, the delta and the supersession argument are in `docs/design/c12_v6_lineage.md`.

Every number below is measured on the working tree. Nothing is promoted to canonical, no artefact byte is
changed, and no gate is closed.

## 1. What this note answers

The v6 record rests on a pilot that was run separately and frozen first; the v5 record does not. What v5
records is narrower than *no pilot existed*: it cites no pilot at all — the word does not occur in the file,
and its 20-key tolerance cells carry no declared-factor key — and its `se_inflation_factor`,
`5.6254085199849655` on `AXIS-A / Sigma=cov_err / strong(j=1)`, is `sd_coverage` (`0.007318112293282956`)
divided by the binomial standard error at v5's **own observed coverage** (`0.683484375`, giving
`0.0013009032619203476`), i.e. a factor measured on the same 4000 draws whose coverage it sizes. Both
artefacts name the same source: `artifacts/c12_phase_probe/errors_n4000.npz`, `n_trials` 4000, `seed`
20240117. The answer to Q3 is therefore narrow and checkable: **two draw sets exist, their seed roots are
distinct, and they share zero draw rows.** Sections 2–4 give the evidence; section 5 states the ordering and
what is still not claimed; section 6 states what is not evidenced.

## 2. The two draw sets, as measured

| Draw set | Path | sha256 | `n_trials` | `seed_root` |
| --- | --- | --- | --- | --- |
| pilot | `artifacts/c12_deff_pilot/state.npz` | `325a9094c1e438843b99f5e3379f5fa81b04461573267f44ee31580a2f15ad7f` | 20,000 | 20261207 |
| evaluation | `artifacts/c12_phase_probe/errors_n4000.npz` | `ddbcf29325bcb9ee13563b17cd8be2766d0bd07132563e26689ca59eb87c5991` | 4,000 | 20240117 |

The table is transcribed from the pilot summary, not from memory: `artifacts/c12_nearnull_pilot/summary.json`
(sha256 `d5b6031a61996260f5192b24a1b2be85e2c4c1c6acc0a8d287dd27bfcb9d5132`, 14,953 B), keys
`_provenance.pilot_draws` and `_provenance.evaluation_draws`. The pilot entry additionally records
`n_trials_in_file` 20000, `k = {"near-null(j=0)": 32, "strong(j=1)": 32, "pooled": 64}` and
`chunks = {"size": 2000, "count": 10}`.

The evaluation entry records its own role in the same file, verbatim: `"used_for": "disjointness assertion
only (never measured in the default mode)"`. That is the whole of the evaluation draws' involvement in Q3.

## 3. The pilot's structure, as recorded

* Run configuration, from `artifacts/c12_deff_pilot/run.log:4`:
  `CONFIG       n_trials 20000  chunk 2000  seed_root 20261207  out_dir artifacts/c12_deff_pilot`.
* Draw generator, from `artifacts/c12_deff_pilot/run.log:5`: `experiments/c12_nonlinear._trial,
  SeedSequence([20261207, t]); chol (32, 32) jitter 0.0e+00`. The pilot therefore re-uses the declared
  model's trial generator with a seed root of its own, rather than a fresh generator.
* Per-cell factor, `cells['A/strong(j=1)']['se_inflation_factor']` = `5.62287795568153`. The near-null and
  pooled cells record `None` — the DEGENERATE rule of the lineage note, section 4(iii), applied inside the
  pilot artefact as well.
* Chunk structure, `chunk_spread['A/strong(j=1)']`: ten factors, one per chunk, `f_chunk_sd`
  `0.04326378482918843`, `f_chunk_min` `5.563579565887439`, `f_chunk_max` `5.698254402697392`. The ten
  values are `5.5769073010892685`, `5.629748703172006`, `5.670766169427891`, `5.612630616739759`,
  `5.698254402697392`, `5.620257116720293`, `5.661048843443084`, `5.563579565887439`, `5.583541905020684`,
  `5.61403066020037`.

The chunk spread is recorded here because it is the only published measure of how much the factor moves
between the ten chunks of the same run. It is a description of this pilot, not a variance estimate for any
future one.

## 4. The disjointness assertion: how it was made, and its limit

`_provenance.disjointness` records `pilot_seed_root` 20261207, `evaluation_seed_root` 20240117,
`seed_roots_distinct` `true`, `n_shared_draw_rows` `0`, and the method verbatim: `"row-wise blake2b-128
digests of both errors arrays, intersected"`.

**What that establishes.** The two arrays have no row in common, checked by digest rather than by seed
argument alone, and the seeds are distinct. Independence is a construction property first — the RNG stream
is keyed by the seed root — and the digest intersection is the check that the construction did what it
says.

**What it does not establish.** A zero row intersection says nothing about how close two derived
statistics can come; it is not a bound on any correlation between a pilot quantity and an evaluation
quantity. Nor does it say the pilot's 20,000 draws are enough: the pilot's own relative Monte Carlo
uncertainty is a separate recorded quantity, and it is not re-derived here.

## 5. Ordering, reproduction, and what is NOT claimed

**Ordering.** The pilot was frozen at commit `695d3e5` (2026-12-07 23:16:08 +0000, subject `C12: freeze the
design-effect pilot (TE route (a), pre-v5 lock)`, 3 files, 1155 insertions). The v6 artefact was emitted at
`6bd663d` (2026-12-08 14:48:35 +0000). The pilot therefore predates the artefact it supplies a factor to.
This is a statement about **commit metadata and timestamps**, quoted from the commits and not re-derived
here: a commit time is an input to this note, not a measurement it makes, and nothing in the draw bytes can
yield a timestamp. What makes the quoted ordering checkable is what each timestamp is attached to. `695d3e5`
contains three files — `artifacts/c12_deff_pilot/summary.json`, `experiments/c12_deff_core.py` and
`experiments/c12_deff_pilot.py` — and **not** the draw file: the bytes of `artifacts/c12_deff_pilot/state.npz`
live on the working tree, and the link between the frozen record and those bytes is the digest that summary
records and section 2 re-measures. `6bd663d` contains the v6 artefact. A reader testing the ordering
therefore re-reads the two commit times and re-hashes the draw file against section 2; there is no third
route, and none is implied.

**No new draws.** The pilot draw file is the one the freeze names, at the digest in section 2; the v6 record
consumes that frozen factor and does not generate a draw set of its own. The near-null and pooled cells
carry no factor rather than a freshly simulated one.

**Reproduction.** Re-check without re-running anything: hash the two draw files against section 2, then
read `_provenance.disjointness` and `_provenance.pilot_draws` out of the pilot summary and compare field by
field. A changed draw file shows up as a digest mismatch before any statistic is recomputed.

**What is NOT claimed.** This note does not claim the pilot is sufficient, optimal, or exchangeable with any
other pilot. It does not claim the factor is a design effect in the conventional variance sense — the
lineage note and the governing ruling keep that distinction. It does not promote the v6 artefact to
canonical, and it does not close the C12 gate.

## 6. What is not evidenced

The evidence above supports a narrow claim. These statements are **not** supported by it, and none is to be
read into sections 1–5.

* **That v5 had no pilot.** What is measurable is that v5 *cites* no pilot, carries no declared-factor key,
  and normalises its factor at its own observed coverage (section 1). That is a statement about what v5 does,
  not about what existed: the pilot was frozen at `695d3e5` (2026-12-07 23:16:08 +0000) about forty minutes
  **before** v5 was emitted at `561301` (2026-12-07 23:56:02 +0000), so a pilot was in the tree when v5 was
  emitted. The distinction — not used versus not existing — is kept, not collapsed.
* **That independence is quantified.** Zero shared rows under two distinct seed roots is a construction
  property plus a check. It is not a bound on any correlation between a pilot quantity and an evaluation
  quantity (section 4).
* **That the factor transfers.** `5.62287795568153` is admissible for `AXIS-A / Sigma=cov_err / strong(j=1)`
  in the near-null pilot and for no other cell: `_provenance.caveats[1]` records that a factor is per cell and
  per axis and is never copied to another cell. Nothing here licenses another axis, branch, `N` or `K`.
* **That the disjointness check was recomputed here.** Section 4 quotes `_provenance.disjointness` and the
  method string it records; the digest intersection was not re-run for this note. Section 5's reproduction
  route is how it is re-run.
* **That the draw bytes are in the repository's commits.** The freeze commit carries the pilot's summary and
  its two scripts, not the draw file (section 5); the digest is the only link from the frozen record to the
  bytes on the working tree.
* **That the ordering was re-derived from data.** It is quoted from commit metadata and checked against the
  digests of section 2, which is a different and weaker kind of statement than a measurement of when a file
  was written.

## 7. What the 2026-12-08 ruling changes

Sections 1-6 stand as written. One inference a reader could take from section 5 is now known to be
insufficient, and the ruling that exposed it is recorded here rather than by rewriting that section.

**Section 5's ordering claim remains true and remains narrow.** The pilot freeze `695d3e5` (2026-12-07
23:16:08 +0000) precedes the v6 artefact `6bd663d` (2026-12-08 14:48:35 +0000), and section 6 already
disowns the reading that this re-derives anything from data. What the ordering answers is *was the factor
in the repository before the artefact was emitted*, and only that. It does not answer *was the factor fixed
before the evaluation draws existed*, which is the question the word *prospective* requires.

**The answer is now measured, and it is inverted.** `artifacts/c12_governed/coverage.json` names
`artifacts/c12_phase_probe/errors_n4000.npz` as its draw set, with `n_trials` 4000 and seed 20240117 --
the same draws the band judges -- and it was committed at `8b1934f`, 2026-12-07 16:05:53, **7 h 10 min
before** the pilot freeze at `695d3e5`. The draws were consumed and their coverage recorded before the
declaration existed. `t_declaration < t_evaluation_draws` does not hold.

**What sections 2-4 still establish is not weakened.** Sections 2-4 are about *disjointness*: separate
artefact paths, distinct seed roots (`seed_roots_distinct` true), and `n_shared_draw_rows` 0 by row-wise
digest intersection. The ruling does not withdraw any of that, and the inversion does not touch it. What
fails is chronology, not independence: the factor was not fitted to these draws, but it was also not frozen
before them. Those are different failures and are kept apart here.

**The two limits, carried over from the status note.** `coverage.json` pins the draw *path, seed and trial
count* but no digest of the `.npz`; and the `.npz` is untracked -- `git log` over its path returns nothing
at all -- so neither which bytes were on disk at 16:05:53 nor when they were generated can be read from the
repository. This section therefore claims first recorded *use*, not byte identity and not generation time.

The framework this sits in -- the chain that must hold, the vocabulary that replaces the single word
`PROSPECTIVE`, and what a future record must carry -- is
`docs/design/c12_tolerance_declaration_status.md`. The interim reportable form for the one cell is *a PASS
against the recorded tolerance, with prospective status unverified*.
