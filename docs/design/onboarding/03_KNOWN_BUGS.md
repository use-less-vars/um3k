# 03 — Known bugs, and claims that turn out to be ghosts

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** This file answers two questions — what is actually broken
here, and what have people claimed is broken that is not? The first answer is
dominated by one entry, DR-47: no `@state.change` listener anywhere is executed
by the test suite, so a green suite says nothing about the UI. Read that before
you believe any other green test in this pack. The rest is one table and three
recorded ghosts — confident claims of *absence* that are false. The open-defect
census is `06_CURRENT_WORK.md`; this file digests `docs/design/defect_register.md`
and never outranks it.

---

## 1. DR-47 — no listener runs, so a green suite says nothing about the UI

**`docs/design/defect_register.md`:952** (v1 cited `:931`; register line numbers
drift as amendments are appended). Opened 2026-11-13. OPEN, severity HIGH.

**The mechanism.** `tests/test_poc_playback.py` has a shared `_boot_app` fixture
that replaces `server.start`. `server.start` is what calls
`protocol.port_callback`, so that callback never runs, `state.is_ready` stays
`false`, and trame's `State.flush()` **refuses to dispatch** while the state is
not ready.

The consequence is not "some tests are weak". It is: no `@state.change`
listener, anywhere in the application, is executed by the test suite. Not the
solve button. Not the mode picker. Not the frame slider. Not the plane selector.

**Two pieces of evidence, independent of each other.**

1. `tests/test_poc_mode_picker.py` calls `srv.state.ready()` **explicitly** —
   an author already discovered that the state must be declared ready before
   anything dispatches, and patched it locally instead of in the shared fixture.
2. `tests/test_poc_playback.py::test_solve_button_reloads_the_page` asserts that
   the *string* `_start_watch` occurs inside the solve press's closure. That is
   a source-text assertion, not a behavioural one — the honest admission that
   the test cannot observe the effect, so it reads the code instead. It is
   load-bearing *because* the strong tests are inert: it once caught a real
   regression where an edit deleted the `_start_watch()` call and made
   `_start_watch → _watch_solve → _poll_solve → apply_page` unreachable.

**What closes it — two gates, both required.** Fix: call `state.ready()` in the
**shared** fixture, add a listener registry, and record the re-baselined test
count in the commit body.

Gate 1. The fixture must produce a state in which `flush()` actually dispatches,
and the count of previously green tests whose verdict changes must be recorded in
that commit, each one named with its reason.

Gate 2. At least one test per interactive control must assert that the listener
**fired**, demonstrated by an observable effect — a changed field, a changed
page, a captured call. Not `assert "_start_watch" in inspect.getsource(...)`.

Until both gates are met, treat any claim of the form "the UI is tested" as
unverified.

**The two rulings a reader will otherwise get wrong**, quoted verbatim as
`docs/design/decision_queue.md` records them (`:73`, `:92`):

> "**Campaign B is NOT CLOSED by this ruling.**"

> "**C12 near-null gate: OPEN. C12 implementation: NOT AUTHORISED.**"

Both are routinely read as closing something they do not close — DR-47's lesson
applied to paperwork: a question answered is not a defect closed. Campaign B and
C12 are explained in `06_CURRENT_WORK.md`.

## 2. The register runs to DR-72, not to DR-47

It holds **DR-14 … DR-72** plus amendments; DR-1 to DR-13 are held outside this
tree, so their absence is not a gap (`:3-6`). The highest id at `7a1534d` is:

**DR-72 — "the canonical near-null coverage artefact has not been regenerated
since the driver changed four times, so the arm 9 byte pin certifies a record the
driver no longer reproduces"** (`:1604`). The base entry reads OPEN (`:1608`);
the amendment at `:1628` records it **CLOSED 2026-12-11** on a TE ruling. By the
register's convention it is the amendment, not the base `status:` line, that
carries the closure — the base line stands unedited.

Open at head, by pointer only, since their narratives are `06_CURRENT_WORK.md`'s
census: **DR-69** (the A12 citation gate cannot pass at head), **DR-70**
(reopened on provenance; it cannot be closed as framed), **DR-71** (a c9
far-window estimator treats the 406-station axis as invariant, and a rung added
six hours later made that invariant false).

Two rules about the register, quoted from it (`:11-14`):

- **It is amended, never rewritten.** "Entries are append-only: a wrong statement
  is corrected beside it, never deleted."
- **It is authoritative over every summary, including this file.** Where this
  file and the register disagree, this file is wrong and should be fixed.

Status is `OPEN`, `CLOSED` or `RESERVED`, and "A defect is only `CLOSED` when the
"what closes it" line has actually been done and is cited on that line."

## 3. The rest of the defect set, compressed

| Id (register line) | What it is | Why it matters | Status | Consequence now |
|---|---|---|---|---|
| **DR-46** `:913`, amd `:931` | `evidence/termination/run_build_A.py` wrote `gamma_plane.{re,im,abs,arg_deg}` **unconditionally**; with no plane, a bare `NaN` landed in six in-tree artefacts. | A bare `NaN` is a *value that looks like a value*: `json.load` succeeds, a comparison returns `False` rather than raising, so "we never measured it" reads as "we measured it and it was bad". | **CLOSED 2026-12-12** by owner ruling: `null` for the four leaves, `"schema_version": 2`, six records migrated with **no solve re-run**, originals byte-preserved in `evidence/termination/legacy_v1/`. | Any statement that those six files carry `NaN` is stale. The convention holds only because every leaf passes `finite_or_none`; `write_json` still defaults `allow_nan=True`. |
| **DR-45** `:891` | Documents carried dates **later than the newest commit** — 2026-11-14 against a 2026-11-12 tree. | A date later than the last commit describes something never committed, on a project whose method is provenance. Fixed once before (`be803fd`), so it is a process failure and recurs. | OPEN, partly corrected. Still wrong: `docs/design/visualizer_architecture.md`:7, `docs/design/lessons_learned_emfit_addendum.md`:28. | Head is now `7a1534d` (2026-12-12), so the register's "newest commit 2026-11-12" premise is a month stale and every date DR-45 lists is in the past. |
| **DR-44** `:871` | 49,352 B of untracked `docs/design/GEN12_HANDOFF.md` was overwritten in place during housekeeping. | Never in the object store, therefore **unrecoverable** — not "hard to find", gone. The 27,138 B file there now is the replacement from `bd2d9b9`. | OPEN, unrecoverable by construction. | The rule stands: `git status` a path before you write it; if untracked, rename a copy aside first. A directory being "not part of the project" is no protection. |
| **DR-40** `:725` | `_station_fit_selection` (`emfit/studies.py`:2347, called `:3529`) drops a station only when its column is *exactly* a load column, returns **all** stations — load included — when the filter would leave fewer than four, and reports `excluded = False`. | Not cosmetic because the severity is MEDIUM: a filter that turns itself off gives a screen that looks correct and a number computed over the wrong set, and no test catches it. | OPEN, latent — the register's word. | The docstring describes the opposite behaviour. Any figure taken through this fit inherits "untested". |
| **DR-43** `:826`, amd `:863` | The writer published a station-span amplitude ratio as `\|S21\|` and the passivity gate summed it against `\|S11\|`, giving ≈1.15 on a fixture passive by construction. | The best worked example of three claims kept separate: **VERIFIED-BY-RUN** (someone ran it and read the output), **FIXED-TESTED** (a test fails if the behaviour returns), **closed**. DR-43 is the first two. | FIXED-TESTED, **residual gap open**: `build_A_50ohm.json`, `build_E_50ohm.json`, `build_B_100ohm.json` carry no `s21.measured` / `s21.provenance` key at all, so "absent because the file predates the schema" and "null because nothing was published" are indistinguishable — and these are the three the termination grading reads. | A fix does not retroactively repair data already written. Never read a missing `s21.measured` key as a measured null. |
| **B-5** (not a DR) | `pytest --collect-only` **aborts** on `tests/test_abc.py`; `--ignore=tests/test_abc.py` gets past it. Chain: `tests/test_abc.py`:44 imports `emfit.evolve`; `emfit/evolve.py`:204 defines `_probe_kernel_files()`, `:255` calls it, `:260` raises `RuntimeError` — "emfit_core exists on disk but could not be imported". | The first thing that stops a new engineer, which is why it is here and not in the register. | OPEN. A stray compiled `emfit_core` shadows the pure-Python reference, so the import fails at **collection** time. | Verified at `7a1534d`: a `find` returns **five** copies — `build/cpp/`, `build/phase2/{o2,o2lto,o3}/`, `artifacts/cpp_build_e3/` — none under `.venv`, though the briefing listed one there. Confirm before deleting: `step_engine` is recorded in artefacts, so the wrong deletion changes which engine a study ran on. |

## 4. Ghosts — three claims of *absence*, all false

**The pattern lesson, in two sentences.** An absence is the cheapest claim to
make and the most costly to act on: nobody produces evidence for one, and acting
on one means work that turns out unnecessary or destructive. Nothing in this pack
is deleted because of a claim that a thing exists — and three claims that a thing
does *not* exist were each checked at `7a1534d`, and each was false.

**G-1 — "`_volume_quiver_mesh` does not exist; it is a phantom symbol."** False.
Defined at `server/poc_app.py`:15491, called at `:11649` and `:15607`, used
throughout `tests/test_poc_volume_arrows.py` (`:440`, `:470-471`, `:506-508`,
`:543`, `:557`, `:569`, `:952`, `:991`, `:1023`, `:1061`) and named in
`server/um3k_context.py`:98. Damage if believed: someone "removes dead code" that
two call sites and a test module depend on. v1's numbers here (`:9315`, `:6116`,
`:9431`) were all stale; `poc_app.py` has grown from 611,825 B to **989,282 B**.

**G-2 — "`tests/test_animation_volume.py` has an `xfail` / `finalizer` teardown
bug."** Half false, and the half that changed is the instructive one. There is
no teardown bug and **zero** `finalizer`; the only `skip`s are module-level
import guards — `pytest.importorskip` for `pyvista` (`:50`), `trame.app` (`:51`),
`trame.ui.vuetify3` (`:52-54`) — which fire on a missing dependency at import and
never on a failing teardown. But as of `7a1534d` the file **does** contain
exactly one `@pytest.mark.xfail(strict=True)` (`:2263`), so v1's supporting fact
"zero occurrences of `xfail`" is now false. It is not the claimed bug: it pins
**DR-48**, the cut label printing a cell centre while the drawn sheet sits half a
cell away, and it is expected to fail today — `strict=True` so a fix XPASSes into
a failure instead of quietly gaining a test nobody notices. A real teardown fault
did once live in this file and was repaired in `a588603`; that is a different
bug, so it is not evidence for the ghost either way. Damage if believed: someone
deletes the marker because "there is no xfail here", which hides DR-48.

**G-3 — "something in the tree uses `vi.Plane`."** False: zero matches for
`vi\.Plane` across every `.py` file in the tree at `7a1534d`. Damage if believed:
you go looking for a call that is not there instead of at the code that is.
