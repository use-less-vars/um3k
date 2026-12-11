# Decision queue

This file is the single page the owner reads on return: every live decision in the project, sorted by **who** has to move, so ten blockers are not discovered one at a time. The one rule that makes it useful: every item names WHO must decide (owner / theory engineer / nobody — just do the work), WHAT it unblocks, and the COST of deciding wrong; items are ordered by how much they unblock, not by severity.

Register citations are by defect id, not line number: the entries' own line anchors are stale in places (DR-70 amendment 1 exists for exactly that reason). Quotations are verbatim from `docs/design/defect_register.md` unless another file is named.

## 0. The short version

- **DR-46 — pick the JSON null convention (A1).** Answering it makes six in-tree artefacts readable by a strict parser at all, and installs the schema-version key the DR-43 gap needs to tell "key absent because the file predates the schema" from "key null because the record has no published |S21|".
- **DR-70 — produce the ruling's original bytes (A2).** The only item in this file that needs a file only the owner can supply; the moment it exists, the last OPEN item that is *purely* provenance closes, and invariant 24 stops being violated by this project's own filings.
- **Campaign B R1 and R2 (B1).** Ruling these two turns eight null verdicts from "eight passes" into "eight non-events", i.e. it decides whether Campaign B's acceptance check ever executed on a producing run.
- **Campaign B R6 (B1).** Decides which estimator ranking is operative; today Q2 and Q3 rank the same three estimators in opposite order, so every downstream estimator claim is unbacked until it is ruled.
- **The C12 near-null band (B2) plus the withheld C12 implementation authorisation (B3).** Together they say whether the C12 near-null gate can have a threshold at all; nothing in C12 is executable while both stand.
- **DR-58 and DR-62 (C1, C2).** These are not decisions and no ruling can discharge them: an independent Z0 and an independent port reflection are measurements, and until they exist DR-57's power budget cannot be closed by any amount of deciding.

## A. Waiting on the owner

### A1. DR-46 — the JSON convention for a non-finite `gamma_plane`

- **The question.** When a record's `gamma_plane` is not finite, does the writer omit the block, emit `null`, or keep writing bare `NaN` and declare the file non-strict — and which schema-version key lets a reader tell which convention a file follows?
- **Options.** Verbatim from the register: "a decision on the convention (omit the block / emit `null` / keep `NaN` and declare the file non-strict) plus a schema-version key so a reader can tell which convention a file follows."
  - **A.** Omit the `gamma_plane` block entirely.
  - **B.** Emit `null` for the four leaves.
  - **C.** Keep `NaN` and declare the file non-strict.
  - **Sub-question (i), stated in the register:** a schema-version key.
  - **Sub-question (ii), stated by this queue and not enumerated in the register — needs framing:** whether the six affected artefacts are regenerated under the chosen convention or marked legacy. Options not stated in the repo.
- **What it unblocks.** Every consumer of `evidence/termination/`; the DR-43 gap's "honest fix is a schema/version key, not a guess about which nulls are old"; DR-46's own gate (1) "a null-or-omission convention is chosen instead of bare `NaN`" and gate (2) "no reader may treat a bare-NaN record as strict JSON — every consumer either fails loudly or is fixed."
- **Blast radius.** Measured this pass: **6 of 87 artefacts in `evidence/termination/` carry a bare `NaN`** — `build_A_50ohm.json`, `build_A_50ohm_nsub6_p76.json`, `build_A_n_default_p51.json`, `build_A_p51_n4800.json`, `build_A_p51_n9600.json`, `gate_gate_build_A_p51.json`. The same file already carries that same quantity under three different conventions, and not by accident: the loaded `gamma_plane` writer at `evidence/termination/run_build_A.py:5230-5235` emits a bare `NaN`, the loaded `s11_at_plane` block at `:5209-5229` routes the same quantity through `finite_or_none(...)` and emits `null` with a basis string and `valid`/`invalid_reason`, and the twin record's `s11` block at `:3486-3498` omits the key and says why — its basis string, at `:3491-3497`, is the sentence the register's stale `:2626-2630` anchor points at, and it explains the twin's omission, not the loaded writer at all. Choose "omit" and those six records lose four leaves; choose "declare non-strict" and every strict consumer must be exempted by hand.
- **Cost of it staying open.** Six records are unreadable by any strict JSON parser — a parser gets "nothing at all", not a partial record.

### A2. DR-70 — the ruling's own bytes

- **The question.** Can the owner produce the ruling file as the reviewer actually issued it, so the in-tree transcription can be verified line by line?
- **Options.** Not stated in the repo in the form of alternatives: the register says only that "the fifth thing it needed — the reviewer's own bytes, compared line by line — was never in reach". Cannot be framed as a menu without the bytes.
- **What it unblocks.** Closes DR-70 (its four other acts are done: a ruling artefact is in-tree, the four ruling-derived blocks of §10.1 are tagged, `[RULING: …]` is in the vocabulary with an artefact to point at). Satisfies invariant 24 (`docs/kb/CORE/00_invariants.md`:33), that a document quoting a ruling "must be verified against the ruling's original bytes, not against a relay or a summary".
- **Blast radius.** DR-70 rests on one thing only: "that the artefact's bytes are the ruling's bytes". Without it, the bar's immovability rests on the document's own say-so — and this is the item flagged as **the only one in this file that needs bytes only the owner has**.
- **Cost of it staying open.** Every artefact and report that cites the filed ruling is, by the repo's own invariant, unverified.

### A3. DR-34 — which of two AC-7 records is the live one

- **The question.** Which AC-7 record is authoritative for that graded state, and does the older one get a supersession field?
- **Options.** Verbatim: "One live AC-7 per graded state, with the mesh it was scored on (`w_m`, `n_strip`) carried in the same block and a supersession field on the older one." (Register marks it `[PROPOSED here, not stated by the source]`; the alternative — keep both, no supersession field — is the status quo, not an enumerated option.)
- **What it unblocks.** Any report that quotes an AC-7 verdict for that state; DR-34's two records are "3.1 % apart in β and opposite in verdict, both labelled AC-7".
- **Blast radius.** One of two published verdicts is wrong and the label does not say which; picking the wrong one silently reverses an acceptance result.
- **Cost of it staying open.** A verdict is quoted from whichever file the reader happened to open.

## B. Waiting on the theory engineer

### B1. Campaign B — the ten requested rulings, R1 to R10

- **The question.** Will the theory engineer rule on the ten requests in section 12 of the closure request?
- **Options.** The file states its own status verbatim: "**AWAITING RULING.** Ten requests, R1 to R10, section 12. Nothing in this package is authorised by it; it asks." The ten, one line each:
  - **R1** — is the accepted frequency 5.827786408327289e9 Hz (5.827786408 GHz), the unit name being a slip, so no factor of 1e9 enters any computation?
  - **R2** — are the eight null verdicts eight non-events rather than eight passes, so Campaign B's acceptance check did not execute on any producing run?
  - **R3** — are the eight surviving runs eight configurations rather than eight measurements, so their agreement cannot validate any one of them?
  - **R4** — the retention rule: its text, its enforcement point, and its binding point.
  - **R5** — may the refit be cited only as what one estimator reported across eight configurations at one recovered frequency, the clearance trend (+16189 / +15460 / +15056 / +7556 / +5230 ppm) being inadmissible because `n_win` co-varies with `n_clean`?
  - **R6** — which estimator ranking is operative, given Q2 disqualifies `beta_far` at 294 to 31586 ppm and clears the two-wave estimator at 1.6 ppm while Q3 admits `beta_far` at 44 ppm or better in the |Gamma| band the captures occupy and reports the whole-record estimator biased by about 1426 ppm?
  - **R7** — is a zero-solve-cost recompute on existing captures authorised, and must it be pre-registered before it runs?
  - **R8** — is Rule 23 adopted as a standing requirement, is a rule enough or is a machine-readable per-run receipt also required, and are the C6 negative and the Campaign B partial closure the mechanism working rather than two regressions?
  - **R9** — how is the capacity wall resolved (registry layer 30,713 B of 30,720 B; `docs/kb/REGISTRY/decisions.md` 24,564 B of 24,576 B; the index row alone 24,641 B, 65 B over the per-file budget and 70 B over the layer), and what is to be done about `docs/design/decision_register.md`, which `decisions.md:15-20` names as the authority it indexes and which is absent repo-wide at `33a4e8d`?
  - **R10** — may drafting of the successor pre-registration begin before R1–R9 are ruled, and must it be frozen before any execution it governs?
- **What it unblocks.** Campaign B's closure; the retention rule; the estimator ranking every later claim depends on; whether a successor pre-registration may be drafted.
- **Blast radius.** R2 alone converts eight recorded "null" verdicts into eight non-events; R6 reverses which of three estimators is preferred (a 1426 ppm description versus an "undetermined pending the 2*beta residual test" description); R9 (b) reaches whether the knowledge-base decision register has an authority at all.
- **Cost of it staying open.** Every Campaign B number stays quotable without the verdict that would license or forbid it.

### B2. The C12 near-null acceptance tolerance is still PROPOSED

- **The question.** Is the near-null acceptance tolerance accepted as a band, so a threshold can be installed and a verdict emitted?
- **Options.** Not enumerated in the repo as a menu. The note fixes values (`0.8797735417416143` near-null reference, `0.6827` strong-branch reference) and describes `0.8797616593431027` as a limiting diagnostic and `0.6828223736769359` as a model-side prediction, "neither is a reference against which any outcome is emitted" — but it proposes no alternatives for the TE to choose among, so: options not stated in the repo — needs framing.
- **What it unblocks.** The C12 near-null gate stays OPEN until this is accepted: the note says "No threshold is installed here, no verdict moves, and the C12 near-null gate stays OPEN (`docs/design/c12_known_limitations.md`, section 5)."
- **Blast radius.** Install the band and `0.8855234375` / `0.8853046875` stop being SENSITIVITY numbers only — a near-null verdict becomes emittable, and with it an acceptance result that today cannot be produced.
- **Cost of it staying open.** The near-null axis has no in-force band, so no run on it can pass or fail.

### B3. C12 implementation is withheld

- **The question.** When does the theory engineer authorise C12 implementation?
- **Options.** Not enumerated: the ruling states the withholding and the condition ("one final, narrowly scoped revision of the C12 package"), not a list of alternatives. Options not stated in the repo — needs framing.
- **What it unblocks.** Every C12 implementation task; quoted verbatim from `docs/design/te_rulings_v10.md`: "I do not authorise C12 implementation yet."
- **Blast radius.** Everything downstream of C12 — the governed v5 run, the coverage artefacts and the arm 9 pin — is unauthorised work until this line is superseded.
- **Cost of it staying open.** C12 work can be prepared but not executed; effort accumulates against a possibly different ruling.

### B4. The C12 v5 gating blocker 9(b) — tau

- **The question.** What numerical threshold tau is to be used, with the provenance Q5 demands?
- **Options.** Not enumerated as alternatives; the document states of the two gating items: "The two items that must be resolved before the governed v5 run are the S7 design-effect provenance and the numerical threshold tau." It records tau as "ratified by the theory engineer … together with the conditions the ratification attached", i.e. decided-but-not-instantiated — the blocker is provenance, not the number.
- **What it unblocks.** Generation of the governed C12 v5 record and its full artefact diff, provenance and test output going to theory review.
- **Blast radius.** A tau without the demanded provenance makes the v5 acceptance decision unauditable; with it, "none of the six rulings above has to be re-argued at that point".
- **Cost of it staying open.** No governed v5 run can be generated.

### B5. DR-35 — arbitrating ε_eff / β per record

- **The question.** Which extraction produces the β a document is allowed to quote for a given geometry?
- **Options.** Verbatim: "One arbitrated β per record from a **load-free** extraction, with an admissibility test on ε_eff against `[eps_eff_static, eps_r]` before the value is allowed into any artefact field named `beta`. Until then, no document may quote \"the β for this geometry\" without naming which extraction produced it." (Register marks it `[PROPOSED here, not stated by the source]`.)
- **What it unblocks.** The loaded siblings of one cross-section currently "carry physically impossible ε_eff at both bounds"; every β claim in every document becomes attributable.
- **Blast radius.** β moves the de-embedding, the normalisation and the DR-57 budget; picking the wrong extraction changes published ε_eff and hence reported impedance.
- **Cost of it staying open.** No β number in the tree can be defended, and every quotation of one is unlabelled.

## C. Not decisions — measurements that must be run

### C1. DR-58 — Z0 is not pinned (four estimators, 27 % spread)

- **The question.** What is Z0 at w = 3.2 mm, h = 1.6 mm, ε_r = 4.4, measured by a method that shares no assumption with the four estimators in use?
- **Options.** Verbatim: "A Z0 measured at this cross-section by a method that does not share an assumption with any of the four above — a load-free run's forward-wave decay and phase, or a third closed form converged at w = 3.2 mm, h = 1.6 mm, ε_r = 4.4 — and a stated ruling that the `|s21|` inversion is inadmissible until the load's real transmission is known."
- **What it unblocks.** "every de-embedding, every normalisation and the DR-57 budget inherits an unpinned constant" — this is the pump-priming measurement for DR-57 and DR-63.
- **Blast radius.** Four estimators from one pair of runs spread 27 %, and two of them are the same estimator; moving Z0 moves every published impedance, every de-embedded reflection and the passivity sum's normalisation.
- **Cost of it staying open.** Every impedance in the tree is quoted against an unpinned constant.

### C2. DR-62 — the port reflection is disputed by 45 %

- **The question.** What is the port reflection, measured by a third route that shares no assumption with either of the two in dispute?
- **Options.** Verbatim: "A port reflection measured by a third route that shares no assumption with either — e.g. an S11 taken from a load-free run's own far-end return, or the V/I fit anchored at a station far enough from the launch that the fit is insensate to it — plus a stated ruling on which of the two the register will quote."
- **What it unblocks.** The `|S11|` term of DR-57's budget and the `s11` side of DR-63's bound.
- **Blast radius.** "The two estimators agree exactly at the cut plane and disagree by 45 % at the port"; a 45 % error in |S11| moves |S11|^2 by roughly a factor of two — enough to turn a deficit into a pass.
- **Cost of it staying open.** No passivity or budget statement involving |S11| means anything.

### C3. DR-57 — the power budget does not close at the load

- **The question.** Does the budget close when both terms are formed on one plane by one estimator, or does a measurement account for the missing 11.5–13.7 pp?
- **Options.** Verbatim: "Re-form the budget from commensurable terms — `s11` and `s21` from the SAME plane and the SAME estimator (e.g. both modal amplitudes, or both V/I fits) — before any deficit is attributed to loss or to the load. Then: a power budget that closes to within the passivity tolerance at some plane, or a measurement that accounts for the missing 11.5–13.7 pp — the load's own V(t)/I(t) absorption against the S-parameter product on the same record, or the load-free decay test of DR-60."
- **What it unblocks.** DR-63's closure clause requires this by name ("Form the sum from commensurable terms (DR-57)"); so does any claim about where the missing power went.
- **Blast radius.** The deficit "survives moving the plane downstream"; attribute it to loss and DR-60 is re-stated as real attenuation, attribute it to the extraction and it is an energy-conservation defect. The two answers contradict each other and the register has already had to falsify candidate causes once (DR-59).
- **Cost of it staying open.** The one number that would say whether the solver conserves energy is unavailable.

### C4. DR-60 — the α ≈ 3 /m decay test is INCONCLUSIVE

- **The question.** Does a load-free run's |v| decay as exp(-alpha·x) with a single alpha ≈ 3 /m?
- **Options.** Verbatim: "If alpha ≈ 0 the hypothesis is falsified and the DR-57 deficit is an **energy-conservation defect in the extraction** rather than line loss; if alpha ≈ 3 /m the loss is real and both DR-57 and DR-58 are re-stated as one." Status recorded as INCONCLUSIVE: "a real, x-dependent amplitude loss is present (so not falsified), but the `alpha ≈ 3 /m` single-exp" fit does not hold.
- **What it unblocks.** The loss-versus-extraction fork inside DR-57; a joint restatement of DR-57 and DR-58 if the loss is real.
- **Blast radius.** If the loss is real, the lateral PML walls are absorbing and a whole class of "budget deficit" readings collapses into one line-loss explanation; if not, it is a defect in the split.
- **Cost of it staying open.** Neither branch of DR-57 can be eliminated, so neither can be pursued.

### C5. DR-19 — the settling artefact that separates the two reflection paths

- **The question.** Can one settling artefact be produced that carries both paths' inputs, so the graded `s11` and the load-plane `s11_at_plane` can be compared rather than asserted incompatible?
- **Options.** Verbatim, the record contents the register enumerates: "`v_cut, i_cut` (raw, at column 50); `a_cut, b_cut` (from `b_cut/a_cut`); `a_port, b_port` (from the station fit's `V', I'`); `gamma_plane`, `gamma_port` (both as recorded); `deembed_distance_m`, `deembed_gamma_used`, `beta_used`; The load's inverted impedance from each path". This is a measurement specification, not a choice among alternatives.
- **What it unblocks.** DR-19's own closure, and the evidential base for DR-62's third route and DR-25's one-beta-per-`s11` rule.
- **Blast radius.** Without it the two reflections stay "incompatible" by fiat; a reader cannot see which de-embedding produced which number.
- **Cost of it staying open.** DR-62's dispute has no record to be argued from.

### C6. DR-16 — the host runs that can move it to FIXED-TESTED

- **The question.** Do runs of A / E / B with `--with-twin` on the host pass both the magnitude and the transport criterion?
- **Options.** Not a menu: the status line states the condition verbatim — "It moves to **FIXED-TESTED** only on a host run of A / E / B with `--with-twin` in which the magnitude criterion **and** the transport criterion of (iii) both pass".
- **What it unblocks.** DR-16's status, and the twin-normalised path `--with-twin` needs to be usable at all for a graded run.
- **Blast radius.** If the transport criterion fails, the twin reference stays unusable and every twin-normalised |S21| claim inherits that.
- **Cost of it staying open.** A repaired path stays unverified, so nobody can quote a twin-normalised number.

### C7. The C12 v5 blocker 9(a) — the S7 design effect is computed in-sample

- **The question.** What is the out-of-sample variance for the clustered design?
- **Options.** Verbatim: "an out-of-sample variance for the clustered design, or an independent pilot locked before the run it will judge".
- **What it unblocks.** The governed v5 run: 9(a) and 9(b) are "the two items that must be resolved before the governed v5 run".
- **Blast radius.** The S7 design effect is "a provenance fact about a number the record already stores"; an in-sample variance understates the design effect and would license a tolerance at the wrong width.
- **Cost of it staying open.** v5 cannot be generated (with B4, this is the whole C12 v5 gate).

## D. Needs nobody

These are engineering-only. No decision is required, no permission is outstanding, and they are listed so that nobody waits for a ruling that is not coming.

- **DR-63 — repaired today, still OPEN, and it needs no ruling.** Its reporting half was repaired at commit `95470f4`: `_passivity_verdict` now refuses to sum an `|S21|` the record does not publish, and the board row's numbers are unchanged. The entry stays OPEN on its own closure clause, which requires **DR-57** (commensurable terms) and a **calibrated tolerance** — neither of which is a decision; one is C3 and the other is a measurement against a load whose absorbed power is known exactly. The gate stands: `passivity_status_str` remains no evidence of energy conservation.
- **DR-24** — split the two-wave modulus and the one-wave phase under separate keys, "so no reader can pair them". No external ruling needed; the register already states the proposal.
- **DR-25** — "One beta per `s11`, named in the basis string; a record must not mix the two fits."
- **DR-26** — "Record the distance actually used by each operation, with the field named for the operation."
- **DR-33** — "Retire the `through` label, and let the artefact's own load block state whether a load flag was defaulted — a run must not be identifiable as loaded only from a filename or from a diff against a sibling."
- **DR-56** — "`s21_abs` null (or absent) whenever `s21_provenance` is null … and every load-transmission claim re-stated from a record whose `s21_provenance` names the plane."
- **DR-61** — "A modal normalisation pinned at one plane (the port's) and applied unchanged at every cut … and `s21_abs` either null or re-formed from the forward wave alone."
- **DR-67** — either make `beta` and `beta_two_wave` genuinely independent estimates each carrying its estimator identity, or remove the duplicate row and label the survivor; correct the docstrings either way.
- **DR-71** — read `x_first`, `x_last`, `n_stations` from the record that supplies cell and n_pml, delete the `:196` override, and assert `box["x_first"]` / `box["x_last"]` — "one test, six boxes, no literals" (`k12nc60` becomes 36 and 846).
- Also needing no one's permission: the engineering-only entries DR-14, 20, 21, 22, 23, 27, 28, 29, 31, 32, 36, 37, 38, 39, 40, 44, 45, 47, 48, 49, 50, 51, 53, 54, 55 and 69. They are not in this queue because a decision is not what they are waiting on.

## How this file is maintained

An item leaves this file when it is decided, and the decision is recorded here with the identity of the ruling that made it — the file, the date and the identifier — so that this page is an index and never a second source of truth. Where the register is the authority for a fact, the register is quoted by defect id and the ruling is cited by its own identity, not summarised. Nothing is closed here: closing is the register's act.

## Unresolved by this pass

- **DR-16's closure text** was read only as a truncated status line; the "magnitude criterion **and** the transport criterion of (iii)" are quoted as they appear there, but criterion (iii) itself was not read. Its options are therefore not enumerated above.
- **Who physically holds the ruling's original bytes (A2)** is not stated in the repo. The register says "no copy of the ruling's original bytes was available in the tree or in the session that wrote it"; that the owner holds them is this brief's assertion, not a repo fact.
- **DR-46 sub-question (ii)** (regenerate the six artefacts or mark them legacy) is not enumerated in the register; it is stated here as an open sub-question, flagged as such.
- **DR-63's three cited sums** (`0.7246000108725493`, `0.7030519338284125`, `0.8729438073644319`) are not established as still `pass` at HEAD — the register's own amendment records that as an uncertainty, and the producer of the three `passivity_*` keys it quotes does not appear in `emfit/`, `experiments/`, `tools/`, `server/` or `tests/`.
- **R4, R9 and R10** have sub-options and sub-questions inside the request file that are quoted above only at the level of their question lines.
- **Item assignment between sections A and B is mine, not the repo's.** The register says who must act in only a few entries; where it does not, the owner / theory-engineer split above is this queue's reading and should be corrected rather than trusted.
