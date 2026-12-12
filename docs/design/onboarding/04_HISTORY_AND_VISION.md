# 04 — History and vision

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this
came from", never as something you can check.*

**In one paragraph:** This file answers why the project looks the way it does. It
gives the epistemic posture (measurement is the only currency, and negative
knowledge is an asset), the physical shape that posture produced, a
generation-by-generation chronology from gen5 to gen14, the registry of claims
that were published and then withdrawn, the single number that expresses the
whole attitude (the referee floor), and the disagreements that are still open.
Structure is in `01_ARCHITECTURE.md`, physics in `02_PHYSICS_ROADMAP.md`, the
apparatus that enforces this posture in `05_GOVERNANCE.md`.

---

## 1. Epistemic posture: prose is a liability, measurement is the currency

Nothing in this project is "believed". Every written claim carries a status word,
and a number is either measured with a named command or a named artefact behind
it, or it is marked unverified. Prose is treated as the project's main source of
error, not as its memory.

The reason is lived, not philosophical. The project spent several generations
publishing numbers it later had to withdraw: the retracted-claims registry opens
by saying the replacement is the number of record and that a number is evidence
only if a named command or file reproduces it (`docs/kb/REGISTRY/ghosts.md:13-16`).

The governance apparatus — defect register, dispatch log, evidence ledger,
decision queue — is scar tissue from exactly that history, and it is described in
`05_GOVERNANCE.md`. The posture it encodes:

| Claim class | What it costs to retract |
|---|---|
| A positive measurement with a reproducing command | cheap: rerun and it changes |
| An explicit withdrawal (a ghost) | cheap: it is already marked |
| A claim that a thing exists | moderate: it can be opened |
| A claim that a thing is absent | expensive: nothing can be opened to refute it |

Negative knowledge is as valuable as positive. A known-false claim is an asset,
because it stops the next reader spending a session on it. Claims of absence are
the most expensive class because they cannot be checked by looking; the in-tree
invariants file states the rule directly — claims of absence are the cheapest to
make and the costliest to act on (`docs/kb/CORE/00_invariants.md:27`). Section 4
gives the worked case.

## 2. Why the project is shaped this way

Two artefacts are being built at once: a field solver, and a paperwork apparatus
that decides what may be said about it. The measured shape at the as-of commit:

| Piece | Measured | Meaning |
|---|---|---|
| `emfit/` | 57 modules, 1,943,835 B | the physics library |
| `server/` | 7 modules, 1,161,110 B | the browser front end |
| `server/poc_app.py` | 989,282 B in one file | the whole UI is one module |
| `emfit/studies.py` | 386,643 B in one file | the study layer is one module |
| `tests/` | 156 files, 2,123 `def test_` | a definition count, never a pass count |
| `docs/design/` | 211 files | hand-maintained document apparatus |

The apparent reasons, stated without judging them: the solver was built
core-first, one physical capability per step, so a library of many small modules
is what a decade of single-purpose additions looks like. The UI grew by feature
accumulation into one enormous application file rather than by layers. The test
suite is used as a fence, so it grew with every claim that had to be locked. The
document apparatus grew because the register, ledger and queue are the mechanism
by which a number becomes quotable, and that mechanism has to be written down.

Prose drifts from code here: the context module calls the application "441 KB"
(`server/um3k_context.py:17`) while the file measures 989,282 B.

## 3. Generations gen5 to gen14

A generation is a bounded work session with a session open, a close, and a
handoff to the next reader. Only what named documents support is listed; gaps are named, not filled.

| Gen | What it tried, closed, left open | Source |
|---|---|---|
| 5 | Error taxonomy and the supervisor failure mode; three standing rules left behind | `session_close_gen5.md:1` |
| 6 | Three failures of a number's warrant; a 28-entry error catalogue, two of them fabrications | `session_close_gen6.md:1`, `:340` |
| 7 | Closed AC-7, the termination criteria, at HEAD `ce16cdf` (2026-11-01) | `session_close_gen7.md:3` |
| 8 | `s11` estimator work at HEAD `52986ff` (2026-11-04); DR-19 recorded OPEN | `session_close_gen8.md:3` |
| 9 | No session-open or session-close document found; not established | — |
| 10 | The anchor collapse and the referee cross-check; physics-debug phase closed (2026-11-13) | `session_close_gen10.md:3-4` |
| 11 | Inherited the referee number and its caveats; named the 5.364e-4 floor | `session_open_gen11.md:30` |
| 12 | C++ kernel pinned, E12 VERIFIED at +0.4914 %, co-simulation wiring, UI playback | `GEN12_HANDOFF.md:41`, `:67` |
| 13 | Far-field transform validated to 0.18 %; speedup repinned at 1.37x | `GEN13_HANDOFF.md:16-17` |
| 14 | Authored pack v1. No `GEN14_HANDOFF.md` exists; gen14 is known here only through v1's own text | `docs/design/onboarding/00_README.md:51` |

What the generations show: the work moved from building capability to auditing
it. History records the pivot as the point where an 8 % passivity excess survived
eleven explanations, after which features were added at a much lower rate
(`docs/HISTORY.md:43`), and the response was pre-registration plus a register of
negative results (`docs/HISTORY.md:44`).

**Why v2 exists.** v1 was authored at gen14 on 2026-11-16. This pack was written
at 2026-12-12, under a month later, because v1's "current front of work" had
already been superseded and every one of its line numbers was stale.

## 4. History as negative knowledge: the ghosts

A ghost is a claim that was published and later withdrawn or inverted. Nine are
on record; a ghost may be cited only as retracted, and the replacement is the
number of record (`docs/kb/REGISTRY/ghosts.md:13-16`). The registry exists so a dead end cannot be rediscovered as a new idea.

| Ghost | Published | Now |
|---|---|---|
| Speedup 1.81x | a 27.44 s run banked at gen11 | unreproducible; thermal noise swings timings ±15 %, so the pinned baseline is 34.74 s = 1.37x (`GEN13_HANDOFF.md:22`, `:16`) |
| Anchor 0.34465 | a reference value for `|S11|` | circular: derived from the machinery under test, so agreement was guaranteed ( `session_close_gen10.md:8`). Retracting it exposed a sibling, 0.345475, built the same way (`:12`) |
| Load ~47.2 ohm | a measurement of the load | moves 1.43 ohm with beta, so the comparator is the gap capacitance (`ghosts.md:75`) |

**The worked example, and the best available illustration of section 1.** v1
carried a ghost (its own G-2) saying that the animation-volume test file had an
`xfail`-marked teardown bug; v1 added that the file had no `xfail` at all, only
import-skip guards (`docs/design/onboarding/00_README.md:214-215`). Both readings
are now false. The file holds exactly one `@pytest.mark.xfail(...)` at
`tests/test_animation_volume.py:2263`, pinning DR-48, whose docstring says to
delete the marker when the two numbers agree (`:2297`). So "that file has an
xfail bug" is false, and "that file has no xfail" is also false. An absence claim
aged badly in both directions, which is what makes it the costly class: it was
never a claim about the file, it was a claim about a search.

## 5. The referee floor

The referee floor is 5.364e-4 at Gamma = 0
(`docs/design/session_open_gen11.md:30`). In plain English: it is the smallest
discrepancy the independent referee can distinguish from zero, arising from its
own arithmetic, not from solver error — the split at the measurement plane lands
on (1-c)/(1+c) rather than 0 (`docs/design/session_close_gen10.md:60`, `:70`).
Any claimed agreement finer than roughly 5e-4 is therefore the referee's own
arithmetic and not evidence. The earlier 1e-9 agreement gate was retracted for this reason (`:60`). The measured agreement that
does count is +0.4914 %, about three times the floor (`session_close_gen10.md:98`).
That one number is the clearest expression of the project's posture: a limit was
measured, accepted, and then used to grade later claims instead of being tuned
away.

## 6. Live conflicts

These are disagreements in the tree as it stands. They are recorded, not
resolved.

1. **Board to product chain.** `docs/architecture.md` says the narrow interface
   the board parser implies does not exist (`docs/architecture.md:13`), but the
   study layer now ships `microstrip_board`, which takes a board file
   (`emfit/studies.py:6942`). Unresolved as of the as-of commit.
2. **The register is amended, never rewritten, so one page can hold two states.**
   DR-72 is `OPEN` at `docs/design/defect_register.md:1608` and its appended
   amendment, which records the entry CLOSED on 2026-12-11, sits further down the
   same page at `:1628`. The house rule is "amend, never rewrite: do not edit the
   original prose" (`GEN13_HANDOFF.md:35`). Both lines are true statements about
   the same defect, a week apart.
3. **v1 versus v2.** v1 (`docs/design/onboarding/`, commit `46f5a2d`) and this
   pack disagree on many concrete details: file sizes, every line number, and the
   state of DR-46, DR-48 and the C++ artefacts. Where they disagree, v2 is the
   later measurement, but v1 remains the record of what was believed at gen14.
   Neither reading should be deleted.
