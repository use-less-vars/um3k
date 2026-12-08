# C12 — how a tolerance declaration earns the word *prospective*

Status: branch `sparams/one-port-contract`, **C12 gate OPEN**. Date: 2026-12-08.

This note exists because one word was carrying more than the evidence could bear. The v6 record stores
`band_status = "PROSPECTIVE"` on one tolerance cell, and the phrase *prospective tolerance* was being read
off that field. A theory-engineering ruling of 2026-12-08 held that a commit-metadata ordering does not
establish prospectivity. This note records the standard that ruling sets, the vocabulary that replaces the
single word, and what a future record must carry for the word to be earned. It governs **future** records
and re-reads the frozen one; it rewrites neither.

Nothing here is promoted, no gate is closed, and no artefact byte is changed.

## 1. Three claims that must not be conflated

**1.1 Earlier commit, later run.** Commit A publishes a tolerance, commit B runs the evaluation. This
establishes that the tolerance was present in the repository before the evaluation *commit*. It does not
establish that the tolerance was fixed before the evaluation *data existed*: the draw set may have been
generated, inspected or cached first. Git history orders repository changes, not scientific decisions and
data generation. **A seed is not a timestamp**: two seed roots that differ, or that differ in value, say
nothing about which draw set came first.

**1.2 Declared before the draws.** The stricter claim, and the standard adopted here: the declaration is
demonstrably fixed before the evaluation draws are generated, and is immutable once they exist.

**1.3 Analysis plan sealed blind.** A declaration made *after* the draws were generated but *before* their
outcomes were examined is defensible as a prospective analysis plan under a blinded protocol. It is not
predeclared-before-data. The distinction is preserved rather than collapsed. The stricter standard is
adopted for EMFIT because it is easier to explain, audit and defend.

## 2. The ordering that has to hold

```
t_pilot  <  t_declaration  <  t_evaluation_draws  <  t_evaluation
```

| # | Event | Evidence required |
| --- | --- | --- |
| 1 | Pilot completed | pilot configuration, seed root, output digest |
| 2 | Tolerance frozen | declaration naming the factor, the reference probability, the formula, `N`, `K`, and the cells it applies to |
| 3 | Declaration sealed | immutable commit, or a signed and timestamped record |
| 4 | Evaluation draws generated | run record carrying the RNG seed, the generator identity and version, and the digest of the draw artefact |
| 5 | Evaluation performed | run manifest referencing the **exact declaration digest** |

Only this chain supports the word. A record that can produce events 1, 2, 3 and 5 but not 4 cannot close
it, because event 4 is the event that places the data after the decision. Where possible the execution
system enforces the ordering itself rather than leaving a reader to reconstruct it from timestamps
afterwards; section 6 states what that requires.

## 3. Vocabulary

| Value | Meaning |
| --- | --- |
| `PREDECLARED` | tolerance demonstrably frozen **before evaluation-draw generation** |
| `BLINDED_ANALYSIS_PLAN` | frozen **after** draw generation but **before** evaluation outcomes were accessed |
| `POST_HOC` | selected or modified **after** access to evaluation outcomes |

Only `PREDECLARED` supports the unqualified phrase *prospective tolerance*. `PROSPECTIVE` is **retired as a
status value**: it names an intention, not an evidence state, and that ambiguity is what produced this note.
The value `PREDECLARED_TOLERANCE_UNAVAILABLE` is unaffected by this retirement — it describes a cell with no
declared factor at all, is not a member of this vocabulary, and remains in use.

## 4. Applied to the C12 v6 record

The one cell with a declared factor is `AXIS-A / Sigma=cov_err (first-order, no curvature block) /
strong(j=1)`. Its chronology, quoted from `git log` and not re-derived here:

| Time (+0000) | Commit | What it puts in the repository |
| --- | --- | --- |
| 2026-12-07 16:05:53 | `8b1934f` | `artifacts/c12_governed/coverage.json`, a coverage record whose `sources.draws` is `artifacts/c12_phase_probe/errors_n4000.npz`, `n_trials` 4000, seed 20240117 — **the draw set this band judges** |
| 2026-12-07 23:16:08 | `695d3e5` | the pilot freeze: the only commit carrying the factor `5.62287795568153` |
| 2026-12-08 14:48:35 | `6bd663d` | the v6 artefact that constructs the band from that factor |

**The required ordering fails for this band, and it fails by inversion, not by silence.** The evaluation draw
set was in use and its coverage recorded at 16:05:53; the declaration's earliest possible timestamp is
23:16:08, **7 hours 10 minutes later**. `t_declaration < t_evaluation_draws` does not hold.

**What is established, exactly.** That the draw set had been consumed and recorded before the factor was
frozen. Two things are *not* established and must not be read in: `coverage.json` pins the draw *path, seed
and `n_trials`* but no digest of the `.npz`, so which bytes sat on disk at 16:05:53 is unpinned; and
`artifacts/c12_phase_probe/errors_n4000.npz` has **no commit history at all** — the file is untracked and a
`git log` over its path returns nothing — so its generation time cannot be read from the repository. The
only digest pin for those bytes is the one the pilot summary took at `695d3e5`
(`ddbcf29325bcb9ee13563b17cd8be2766d0bd07132563e26689ca59eb87c5991`), which is itself *after* the first
recorded use.

**Consequence for the record's wording.** The one-cell result is reported as **a PASS against the recorded
tolerance, with prospective status unverified** — the theory-engineering review's own phrasing for the
interim. What the PASS establishes is that `0.683484375` lies inside `band_prospective_2sd`. It establishes
no prospectivity and no physical accuracy.

**Which of the three values applies is NOT decided here.** `PREDECLARED` is excluded by the chronology.
`BLINDED_ANALYSIS_PLAN` appears excluded as well: the committed `coverage.json` of 16:05:53 records coverage
outcomes computed from the same draws, i.e. outcomes were accessed before the declaration existed.
`POST_HOC` is the remaining term, but its wording — *selected or modified* after access to outcomes — does
not describe a factor taken from a disjoint pilot (`n_shared_draw_rows` 0, distinct seed roots;
`docs/design/c12_v6_q3_provenance.md` sections 2-4), which is exactly what the disjointness work
established. Assigning one of the three is a governed question; it is escalated and not decided in this
note.

## 5. What the frozen v6 record stores, and what may not be changed

`artifacts/c12_governed/coverage_v6_reviewed.json` stores `band_status = "PROSPECTIVE"` on exactly that one
cell and `PREDECLARED_TOLERANCE_UNAVAILABLE` on the other eight. Its bytes are pinned twice over, by a
canonical-payload digest and a raw-byte digest, in `tests/test_c12_v6_reviewed.py`. **It is not re-emitted,
re-copied or edited to match this note**, and the retirement of `PROSPECTIVE` does not reach back into it.
What changes is how the stored value is *read*: not as a status the band has, but as a status it has not
established. A snapshot is a record of bytes, not a description of them.

The v6 schema declares `band_status` a closed two-value enum
(`docs/design/c12_v6_spec.md:127`; emitted at `experiments/c12_governed_coverage.py:507`-`508`, asserted
closed at `:1272`-`:1277`). That closure describes **v6 as emitted**, and v6 is frozen, so the spec is left
standing. The vocabulary above governs the next record, which must not reuse v6's field semantics without
applying section 6.

## 6. What a future record must carry for `PREDECLARED`

A record may carry `PREDECLARED` only if it stores, machine-readably:

* **the declaration**: the cells and axis it applies to, the factor, the reference probability, the formula,
  `N` and `K`, plus the digest of the declaration and the commit that seals it;
* **the draw provenance**: seed root, generator identity **and version**, the draw artefact path and its
  digest, and the time or commit at which the draws were generated;
* **the linkage**: a run manifest naming the declaration digest it used;
* **the ordering check**: the declaration digest must be an *ancestor* of the draw-generation record. The
  emitter refuses `PREDECLARED` when that check cannot be performed, and never infers the status from the
  commit time of the evaluation, from a seed value, or from the fact that two commits differ in order.

A record that carries the declaration and the evaluation but not the draw generation can report its PASS;
it cannot report `PREDECLARED`.

## 7. Named gaps, and why the code is not changed here

1. **`PROSPECTIVE` is still emitted.** `experiments/c12_governed_coverage.py:507`-`508` selects between
   `PROSPECTIVE` and `PREDECLARED_TOLERANCE_UNAVAILABLE` and cannot produce any value of this vocabulary.
   No record should be emitted from it and presented as carrying a declaration status until it can. The
   change is deliberately not made now for two reasons: there is no successor record to emit, and the
   replacement value for *this* band awaits the label ruling of section 4 — writing an enum member for an
   undecided label would encode the guess this note exists to prevent.
2. **The evaluation draw artefact has no commit history.** `artifacts/c12_phase_probe/errors_n4000.npz` is
   untracked, so no future reader can bound when it was generated. A record that consumes an untracked draw
   set cannot satisfy section 6, whatever the timestamps say.
3. **No test enforces any of this.** The vocabulary is a documented requirement, not a guarded one. That is
   stated here rather than implied, and it is the gap a v7 would close first.

## 8. What is NOT claimed

* This note does not establish that the v6 tolerance was fitted to the evaluation outcomes. The factor came
  from a disjoint pilot; that is measured.
* It does not decide which of `PREDECLARED` / `BLINDED_ANALYSIS_PLAN` / `POST_HOC` names this band.
* It does not invalidate the containment result: `0.683484375` is inside `band_prospective_2sd`.
* It does not change, re-emit or re-copy any artefact, and it closes no gate.
* It does not claim the pilot was inadequate, or that a later record with a proper declaration chain would
  reach a different verdict on this cell. Untested.
