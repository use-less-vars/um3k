---
status: current
layer: registry
pinned_commit: ac89c4fb98e9240ea90b60831c5289a76ee62e6a
pinned_at: 2026-12-07
byte_budget: 25600
last_verified: 2026-12-07
reads_when: when a citation names a decision id, or a row must be added or marked SUPERSEDED
supersedes: null
superseded_by: null
---

# REGISTRY/decisions.md — the index that replaces a phantom

`docs/design/decisions.md` **does not exist** and is cited 585 times across 63
files; 7+ banners name it as the successor to older logs. This file is the
reconstruction: an *index* of the decision record, not a second copy of it. The
authority stays in `docs/design/dispatch_log.md`; nothing is moved.

**Designation (owner, 2026-12-12):** `docs/design/defect_register.md` is
authoritative for defect state only; no general project-wide decision register
is currently designated — a reversible designation, revisitable if a proper
decision register is created later.

**Registry cap (owner, 2026-12-12):** under the R9 owner designation of
2026-12-12 the `registry` layer cap in `PINS.budgets` rises from 30,720 B to
31,744 B (31 KiB), because this file's growth crossed it; no other cap moves.

## How to read it

| column | meaning |
|---|---|
| `id` | the decision id as the source spells it (no renumbering — the corpus cites these strings) |
| `row` | the row/section in the source that carries it |
| `status` | `LIVE`, `SUPERSEDED <successor id>`, or `closed` |
| `pointer` | the path a reader must open to see the actual text |

## Append-only rules

1. Rows are **added**, never rewritten. A superseded decision keeps its row and
   gains `SUPERSEDED <successor id>`; deleting the row would silently break the
   585 citations this file exists to serve.
2. A row's `pointer` must be a tracked path at HEAD; `measured`-style blob
   evidence is not required here because the pointer *is* the evidence.
3. This file is exempt from nothing: it is in `REGISTRY/`, so A1 applies.

## Status of this index

Reconstruction is Stage 3 work (`scripts/generate_open_defects.py` produces the
defects half from `docs/design/defect_register.md`). Until then this file holds
the schema, the rules, and only the rows decided inside `docs/kb` itself — the
`docs/design/`-derived rows still pending generation, because a guessed row is
worse than no row.

`pointer` names the KB file that carries the reasoning for a decision taken
inside this tree, since no `docs/design/` row backs it.

| id | row | status | pointer |
|---|---|---|---|
| KB-1 | the section below | LIVE | `tests/test_kb_integrity.py` |
| KB-2 | the section below | LIVE | `docs/kb/PROCEDURE.md` section 6 |
| KB-3 | the section below | LIVE | `docs/kb/PROCEDURE.md` section 6 |
| KB-4 | the section below | LIVE | `server/poc_app.py` |
| ADR-004 | the section below | LIVE | `docs/design/3d_ntff_te_spec.md` |
| ADR-005 | the section below | LIVE | `server/poc_app.py` |
| ADR-006 | the section below | LIVE | `server/um3k_context.py` |
| ADR-007 | the section below | LIVE | `docs/design/GEN13_HANDOFF.md` |
| ADR-008 | the section below | LIVE | `emfit/studies.py` |
| ADR-009 | the section below | LIVE | `server/poc_app.py` |
| ADR-010 | the section below | LIVE | `tests/test_huygens_fields.py` |

## KB-1 — a fabricated `pinned_commit` is a failed header

**Decision.** `pinned_commit` is 40 lowercase hex written by
`scripts/repin_kb.py`, or `null` in the bootstrap state only
(`PINS.newest_commit_date` null *and* the header's own `status` `current` —
PROCEDURE section 3). A placeholder that *looks* like a sha is not a placeholder:
it occupies the key that names committed content, so it is a candidate pin, and
A1 rejects it as neither 40 lowercase hex nor null. The rule fired for the first
time against the very commit that introduced it.

**Defects.** During the b2 pass 3 the tree carried
`pinned_commit: 3f7c1a2b...` in a header — a value dressed as a placeholder while
sitting in the provenance key. Its leading characters are hex, so a reader
skimming the header reads a commit; the gate read "neither 40 lowercase hex nor
null" and went red. Nothing else in the tree would have caught it: A2 compares a
digest it is handed and cannot see that the value is invented, and A10 asks only
whether whatever it is given is an ancestor of HEAD. The procedure caught its
own first commit, which is what it exists to do — a rule that has never rejected
anything has never been tested.

reverted_by: <unknown - not recoverable; pass-3 record not in this session>

No commit is named there: the pass-3 record that would name it is not in this
session [UNCITED]
why: the revert was observed with the tree already clean, and the pass-3 transcript does not carry the commit it reverted, so any sha written here would be a guess dressed as provenance.

**Rejected.** Keeping the value and calling it a placeholder in a body line,
which leaves the header lying to every reader who never reaches the body.
Rounding it up to a plausible 40-hex string, which converts one visible failure
into an invisible one. Loosening A1 to accept a truncated sha prefix, so that a
fabrication can stand wherever a commit belongs.

**Mutation-proof.** The fault was injected on purpose, caught by the assertion
that now documents it, and reverted: re-running the gate against the fabricated
header reproduces the red. The transcript of that pass is
`docs/kb/ARCHIVE/superseded/kb_mutation_transcript_pass1.txt`.

## KB-2 — a pin covers a canonical form; A10 keys on a commit hash

**Decision.** `PINS.files[].sha256` is the sha256 of a file's canonical form —
its bytes with the values of exactly `pinned_commit`, `pinned_at` and
`last_verified` replaced by `<canonical>`, every other byte as written
(`scripts/kb_canonical.py`, imported by both `scripts/repin_kb.py` and A2).
`PINS.newest_commit` is the full 40-character HEAD sha at re-pin time; A10
requires it to be an ancestor of HEAD, inside 14 days on its own committer date,
at pin..HEAD distance under 20, failing at 50. `newest_commit_date` is written
and asserted by nothing.

**Defects.** A2 demanded `sha256(HEAD blob)` and `sha256(working bytes)` equal
one pin while `repin` rewrote three front-matter values in the working tree:
dirty tree failed the working side, committing moved the HEAD blob and failed
the HEAD side, re-pinning was dirty again — no fixed point. And A10 demanded
`newest_commit_date` string-match `git log -1 --format=%cI HEAD`, satisfiable
only while `repin`'s output was uncommitted, while A4 demands
`git status --porcelain -- docs/kb` empty: at most one could be green.

**Rejected.** Re-pinning after the header patch, which stays dirty and breaks
A4. Trusting only the HEAD blob, which lets a dirty-tree edit through. Dropping
header files from `PINS.files[]`, which gives up pinning on exactly the files
most likely to be hand-edited. Keying A10 on the date string, unsatisfiable
alongside A4 as above.

## KB-3 — a pin is a computed digest, never a quoted one

**Decision.** `PINS.files[].sha256` is written by `scripts/repin_kb.py` from
`git show HEAD:<path>` and by nothing else. A2 checks it twice (HEAD blob and
working tree, both in canonical form) and now also checks **coverage**: every
markdown file under `docs/kb` plus `tests/COLLECTED.txt` must appear in
`PINS.files[]`, so a file that was never listed is red instead of silently
unpinned. The pin set is a ratchet, it only grows; `tests/COLLECTED.txt` gets a
`test_manifest` cap in `PINS.budgets` and A3 enforces it.

**Defects.** The Stage 1b pass found `PINS.files[]` carrying four entries whose
`sha256` was `null` on all four while five files needed pins —
`docs/kb/CORE/00_invariants.md` was absent from the list entirely. The tree had
never been re-pinned, so every digest that could be quoted from it was a
fabrication, and the old A2 could not see the missing file at all: it iterated
the entries present. A hand-typed or copied digest is the same failure one step
later, and it is exactly what a canonical-form comparison catches and a review
does not.

**Rejected.** Trusting a digest a report quotes, ``pinned at abc123`` style,
without recomputing it. Letting A2 iterate only over the entries present, which
is how a file escapes pinning by never being added. Hand-editing `PINS.json` to
match a self-computed hash, which PROCEDURE section 11 already names as no
escape hatch.

## KB-4 — `server/poc_app.py::run_web` is proposed for deletion

**Decision.** The single-structure Trame page `run_web` (`server/poc_app.py:5922`)
is marked `[proposed-delete]` in its docstring. `main()` dispatches every web path
to `run_web_vis` (`:13404`, `:13450`); nothing calls `run_web`, so it is
unreachable legacy kept only because other comments still cite its line numbers.
Deletion is proposed, not taken: it needs an owner ruling, and the citations that
name it rewired first.

**Defects.** Dead code that is quoted as "the shipped behaviour" is worse than
dead code. A dozen comments in `poc_app.py` cite `run_web`'s line numbers as the
authority for `run_web_vis`'s behaviour, so a reader cannot tell which page is
live, and the legacy page keeps absorbing edits meant for the shell.

**Rejected.** Deleting it in the same pass that marks it, which would leave those
citations pointing at nothing in the commit that was supposed to clarify them.

## Settled entries moved to `decisions_archive.md`

`EV-4` (evidence), `KN-5` (knowledge) and `PB-4` (the executed PROCEDURE.md /
RUNBOOK.md split) are settled entries, not live work, so they now live verbatim
in `docs/kb/REGISTRY/decisions_archive.md` under the same ids. That file holds
their full text; this paragraph is the pointer to it, not a summary of it.

### PB-3 [proposed] - split tests/COLLECTED.txt when it crosses the warn tier
- Trigger: docs/kb/PINS.json test_manifest byte size crosses warn 122,880 B (fail tier is 153,600 B; crossing warn prints a warning and never fails).
- Action: split tests/ into tests/solver/, tests/ui/, tests/cross/, each with its own pinned manifest.
- Gate: `pytest --collect-only -q | wc -l` equals the sum of the three manifests' row counts.
- Not now: a large diff for a low-information change, and it must not interleave with the P2 poc_app split.
- Owner: whoever lands P2.

### P0-boot [proposed] - boot to a page that has something on it
- Problem: default boot loads DEFAULT_STRUCTURE build_A_50ohm, whose evidence file is a legacy single-plane dump with no time axis and no geometry keys, so the first screen prints "geometry: not drawn" and "no timeline on this page". The only volume-carrying artefact in the tree is artifacts/reference_sim_volume.npz (46 keys, 40 MB, schema emfit.vis/2), and it is not referenced by structures.json (3 entries, two of them record-only with null paths).
- Proposal: make the reference volume the boot example - either as a fourth structures.json entry marked example, or through an explicit --input default - so a new user sees a rendered volume and a timeline on first load.
- Blocker: the volume is gitignored (*.npz) and absent from HEAD:artifacts, so the wiring cannot land before the artefact does. The ruling to ship it once, with the regeneration script scripts/run_reference_sim.py, is recorded; the commit needs an explicit gitignore exception for that single path, because the agent's git tool surface has no force-add.
- Not yet done because it must not interleave with the Stage 1b repin or the P2 split.

### TI-1 [proposed] - test_poc_mode_picker is order-dependent
- Symptom: test_poc_mode_picker fails when run in a batch with the other poc test files and passes when run alone. Observed while fixing the three viewer defects; not caused by those edits, and it reproduces on an unmodified checkout.
- Class: test isolation, not product behaviour. Something in the batch mutates module-level state the test depends on.
- Not fixed now: it is a rabbit hole with no product behaviour attached. Log it and fix it when the P2 split gives the poc tests their own fixtures.
- Owner: whoever lands P2.

## ADR-004 — Non-linear FIT and modal excitation

**Decision.** Three lock-ins, taken together because splitting them produces a
kernel that cannot be extended later without a rewrite.

1. Non-linear materials evolve B, not M_mu. The kernel gains a
   `nonlinear_magnetic_dofs` index list; cells outside it keep the existing
   linear path and its cost. Cells inside it are advanced by a local Newton
   iteration, or by a lookup table where the constitutive law is monotonic in
   |B|. Simple saturation is an admissible first increment; it is not full
   hysteresis and must never be described as such.

2. Modal excitation injects J_s and M_s together (Huygens equivalent
   currents), reusing the NTFF machinery already validated in this repository.
   E-only injection is forbidden: it launches a mode whose complementary
   equivalent current is missing, so the launch error does not shrink with
   mesh refinement.

3. Duties are separated: `mode_profile.py` (2-D eigenmode solver) →
   `ModeProfile` (data contract, no FIT types inside it) → `ModalSource`
   (3-D injection). The 2-D solver does not import the 3-D kernel; the
   injector does not solve for a profile.

**Defects.** What this entry fixes: (a) a linear-only material model, which
cannot represent a saturating core at all; (b) an excitation path that injects
the electric field alone, whose error is not bounded by refinement; (c) a
missing seam between the 2-D mode solver and the 3-D kernel, which is why the
two have been rewritten against each other. Known limits accepted on purpose:
the Newton path is local per cell, so it does not capture hysteretic memory;
the lookup table is only admissible for monotonic laws; and the modal launch is
validated for the modes that `mode_profile.py` can actually solve.

**Rejected.** Evolving M_mu instead of B (ill-conditioned at saturation and it
puts the Newton residual on the wrong variable). E-only modal injection, for
the reason in Decision 2. A single monolithic solver that both finds the mode
and injects it, because it makes the launch untestable in isolation. Full
hysteresis in this increment, because it needs a state variable the kernel has
nowhere to keep yet.

**Provenance.** The architectural ruling recorded here is the host's, taken on
advice; no simulation, test or command has been executed against it, so no
VERIFIED-BY-RUN tag can honestly be asserted [UNCITED]
why: the ruling arrived as chat text and was never written to disk, so any VERIFIED-BY-RUN or measured tag written here would cite a run that does not exist. A full-tree search on 2026-11-18 for `ModalSource`, `nonlinear_magnetic_dofs` and `hysteresis` returns no file, and the only theory-engineering artefacts on disk are `docs/design/3d_ntff_te_spec.md` (NTFF formulas, cited in Decision 2) and `docs/design/theory_round2_memo.md`. If the arbitration memo is to be citable it must be committed as a file.

## ADR-005 — a cut that draws one stored plane says which plane

**Decision.** y and z have no station axis: the page captures nine
x-stations (`server/poc_app.py:8289`) and a y/z cut draws one of them
(`build_cut_sheets` `:9120`, slices `:9173` and `:9181`), no `np.interp`
or `interp1d`. So the cut row says one stored x-plane of the captured
stations and their count, from the layout and not written as nine, on the
planes branch only; on the volume branch `n_st` is the |E| volume's own nx
(`_cut_text`, `:9031`), and a snapped millimetre reads nearest saved
station, not the value asked for (`_station_text` `:5769`, `:8734`,
`:11824`).

**Defects.** The row ended "one sample each, no interpolation", so many
planes went unsaid and a y/z cut read as resampled; and the 1.2 mm snap
from 10.4 mm (`:8731-8732`) printed a station's x unlabelled. The first
closed in `45a75a0`; the second is open.

**Rejected.** Interpolating between stations so the label becomes true, which
invents fields no solve produced. Or a bare millimetre, the snap unspoken.

## ADR-006 — boot draws the volume only where there is no plane stack

**Decision.** `volume_layer` (`server/um3k_context.py:104`, default `False`)
records that the page carries `e_abs_volume`, independent of `plane_stack`
by construction (`:157`, docstring `:102-103`). `volume_layer_shown`
(`:109`) is the effective switch, `volume_layer and policy`, `policy` being
`stations <= 1` unless the operator moved the switch (`:160`). `plane_stack`
(`:113`) is a plain bool, `stations > 1` (`:169`), False with no captured
stack. So a boot page draws the volume; a page holding a plane stack does
not.

**Defects.** P0-boot above records the symptom: the default structure's
evidence file is a legacy single-plane dump, so the first screen printed
"geometry: not drawn". Always-on paints an unreconciled field over stacked
planes; never-on leaves the first screen empty.

**Rejected.** Making `volume_layer` depend on `plane_stack`, which the
docstring at `:102-103` rejects: a vis dump carries no `plane_ez` stack, and
a plane-stack page need not carry a volume.

## ADR-007 — a container that disagrees with the host is settled by the host

**Decision.** When the same solve runs one way inside the agent's container and
another way on the host, the **host is the source of truth**. The container is a
convenience for editing and for cheap checks; it is not an instrument whose
disagreement is evidence about the model. The earlier claim that the sandbox was
SIGTERMing long solves is **RETRACTED**. No mechanism was named and nothing in
the tree identifies a producer for that signal, so none is written here as fact;
the two candidates that remain untested are a cgroup pid/memory limit killing the
process group, and a seccomp profile denying the large `mmap` (or the thread
count) a solve asks for. The process remedy does not depend on which is true:
**do not debug the sandbox.** A disagreement is reported as a disagreement and
the run is repeated on the host. Commit `0433237` hinted at this and was right;
its wording is kept rather than sharpened.

**Defects.** A solve that died inside the container and completed on the host was
being recorded as a solver failure, which puts a harness artefact into a record
of the solver's behaviour and sends the next session to the wrong file. A named
signal with no producer is the same failure one step earlier: it reads as
provenance and cannot be checked.

**Rejected.** Treating the container as the reference environment because it is
what failed reproducibly — reproducibility of a harness is not reproducibility of
the physics. Naming a signal and stopping there. And tuning a solve to survive a
limit nobody has shown exists, which shapes the model around an invented defect.

**Provenance.** The retraction is the record; the mechanism is unnamed on
purpose. The arm C run that mattered was eventually made on the host, and it is
the host result that any later entry cites.

## ADR-008 — an |S21| is published only from a named cut plane

**Decision.** Three lock-ins, taken together because each one alone leaves a way
to print a number no estimator produced.

1. `|S21|` is published only when the record names the plane it was taken on:
   `s21_provenance` (e.g. `cut_plane@20.400mm`) is the licence, and `None` there
   means the record has no transmission to publish (`s21_measurement`,
   `evidence/termination/run_build_A.py:2563-2588`).
2. The **station-span fallback is not publishable.** A ratio of
   `forward_wave_amplitude` at the first and last probe is not an S21 on one
   cross-section; `emfit/studies.py:4137-4153` says so in its own comment
   ("NOT publishable (DR-43)") and leaves `s21_provenance` `None`. It stays in
   the record as an unmeasured *reason*, never as a magnitude.
3. Unmeasured is `None` / `PASSIVITY_NOT_ASSESSABLE`, never a number and never
   `False`. `published_s21_magnitude` (`:2591-2600`) returns `None`, and
   `passivity_record` (`:2603-2628`) writes the NOT_ASSESSABLE record with a null
   `power_sum` and the same key set, so no reader has to guess which branch wrote
   the file.

**Defects.** AC-3 and AC-5 read `abs(res.s21)` unconditionally, so on a run that
named no cut plane they scored the station-span ratio as if it were a
transmission: the banked probe artefact records
`ac.AC-3.achieved.s21_abs = 1.0245790898163003` (1.0246) and the identical value
in `ac.AC-5.achieved.s21_abs` — a ratio summed as power against a two-wave
`|S11|`, i.e. a **passivity failure invented by mixing two estimators** on a
passive network; AC-3 then read a hard `pass: false` for a measurement that was
never taken. Closed in `a4cf2d4`: `ac_block` now asks `s21_measurement` once
(`:3046-3049`) and every `|S21|` key it writes goes through it.

**Defects, open.** (a) The artefact and the grader still disagree about what a
null `pass` is: `ac_block` writes AC-3 three-valued (Kleene — `False` when the
`|S11|` half has already failed, `None` when only the unmeasured `|S21|` half is
unknown, `:3216-3218`) and AC-5 as `None` (`:3242`), while
`evidence/termination/grade_2b.py` returns `bool(...)` at AC-3 (`:322-323`) and
AC-5 (`:375`) and therefore reports `False` where the run reports `None`. (b) Two
`|S11|` estimators are in play and only one is graded where the reader looks:
AC-3 grades `res.gamma_port` (`:3019`, the port-referred reflection a user quotes)
and AC-6 grades `res.gamma_plane` (`:3051`, `:3288-3291`), and they disagree on
exactly the planes where the plane one is invalidated. Naming which one an
`|S11|` came from is the same rule as Decision 1 and is not yet applied to it.
(c) Arm D cannot be run as scoped: `--s21-plane-col` exists
(`:2144-2208`) but the default policy is `ix_load + 1` (`:2176-2177`), the
column the library then invalidates as `plane_beyond_load`
(`emfit/studies.py:4059-4076`), and no option names the load's own column.

**Rejected.** Publishing the station-span ratio and relying on the reader to know
it is not an S21 — that is precisely what put 1.0246 in `AC-3.achieved`. Reporting
every unmeasured-`|S21|` case as `pass: null`, which turns a failure already
measured into a question mark. And substituting a proxy for a criterion the batch
cannot close.

## ADR-009 — a retuned tone is disclosed on the page, in the same units

**Decision.** `emfit.studies._quarter_wave_retune` may move the analysis tone; when
it does, the record carries `declared_tone_retuned` per netlist entry
(`geometry.load_netlist_quarter_wave[*]`, written at
`evidence/termination/run_build_A.py:357`), and **the page says so**.
`retuned_tone_banner` (`server/poc_app.py:6387`) renders the declared tone beside
the actual one for the record on screen, is bound into the S-Parameters panel
(`:19547-19555`), is refreshed whenever the dump changes (`:20107-20121`,
never raising), and is **hidden by style** when it has nothing to say —
`_RETUNED_BANNER_SHOWN` / `_RETUNED_BANNER_HIDDEN` (`:6375`), so a page with
nothing retuned shows no box at all. Committed in `767b13f`.

**Defects.** The values are not close enough to be mistaken for each other by
accident and were mistaken anyway: declared `5.827786408 GHz`
(`5827786408.327286 Hz`) against actual `6.009904734 GHz` (`6009904733.587513 Hz`
— `evidence/termination/netlists/load_stub.md:147`, `:251`). A reader shown
`|S11|`/`|S21|` at one tone with the other on the page has no way to tell, which
is a wrong number presented as a right one. The banner needed the **record
locator** fixed in the same commit: it reads the loaded record's own geometry, not
a value cached for a previous dump.

**Rejected.** A log line or a tooltip, which discloses to the operator and not to
the reader of the page. A permanent notice, which trains the reader to ignore the
one case that matters. Renaming the tone silently to the retuned value, which
removes the discrepancy by deleting the evidence of it.

**Forward.** Broadband excitation would make the retune unnecessary on the
netlists that need it; until then the disclosure is the contract.

## ADR-010 — the kernel rewrite is lifted on one exact gate

**Decision.** The No Kernel Rewrite policy is lifted: the C++ kernel may be
rewritten, conditional on one test staying green —
`tests/test_huygens_fields.py::test_flux_absolute_level_on_a_graded_grid`. If it
goes red, the policy returns.

**Defects.** The test is not a tolerance band: it asserts at `rtol=1e-15`, `1e-14`
and `1e-13` with `atol=0.0`, so there is no percentage to spend. It is collected
once — `pyproject.toml` sets `testpaths = ["tests"]`, so the `probes/` twin does not
run — and it pins the flux level only, not the kernel.

**Rejected.** Widening the assertion to a band, which retires the last exact check
on the level. Conditioning on the full suite, which fails for unrelated reasons and
so would never lift the policy.

**Provenance.** No file here states the policy verbatim; it lived in the handoff
narrative. Written against `d08e8308a804376466bae99f2103a3d8499e30e6`.
