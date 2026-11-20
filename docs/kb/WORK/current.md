---
status: current
layer: work
pinned_commit: d08e8308a804376466bae99f2103a3d8499e30e6
pinned_at: 2026-11-20
byte_budget: 10240
last_verified: 2026-11-20
reads_when: when picking up the termination work in flight, or asking what is open before dispatching the next arm
supersedes: null
superseded_by: null
---

# WORK/current.md — what is in flight, and what is closed

This is the in-flight note for the termination build. The decisions it points at
are in `docs/kb/REGISTRY/decisions.md`; this file is the state, not the argument.

## Closed, with the commit that closed it

- **D-1 Fix (AC-3/AC-5 read).** The two acceptance criteria that quoted an
  `|S21|` now ask the one place that decides whether a record *has* one. Landed
  in `a4cf2d4`. Reasoning and the rejected alternatives are in ADR-008; the short
  version is that AC-3/AC-5 were scoring the station-span ratio as a transmission
  and publishing `1.0246` as `s21_abs` for a passive network.
- **D-2a Fix (first live frame).** Play started on steps no field had reached
  yet, which reads as a dead button. `server/poc_app.py` now has
  `first_live_frame()` (`~:1049`) and `_first_live_position()`, computed once per
  load in `load_vis()` and cached as `first_live_frame` on the loaded record; boot
  (`state.frame`) and the first Play press both start on the first frame whose
  max `|E|` clears `FIRST_LIVE_EPS = 1e-6`. The timeline is **not** cropped:
  `frame_max`, the slider and the frame count are the dump's own, and `PREV` still
  reaches the empty steps. On `artifacts/probe/C_probe.npz` the first live frame is
  ~100 and the peak is at 300, so Play used to begin on ~100 blank steps that read
  as a dead button. Landed in `767b13f`.
- **D-2b Label — not a defect, no edit.** The `Step 1` label was raised as an
  off-by-one in the visualiser dump and **closed as not a defect: the label is
  correct as written, so no edit was made to the dump, the reader or the label,
  and none should be.** There is no commit for this half. The player is a
  different matter and *was* fixed — `D-2a` above; see the section below.
- **D-3 Fix (retuned-tone banner).** The S-Parameters panel now discloses that a
  pulse-excited stub's S-parameters are for the **retuned** tone, quoting the
  record's declared `5.827786408 GHz` against the actual `6.009904734 GHz`, and is
  hidden by style when there is nothing to say. Landed in `767b13f`; the reasoning
  and the rejected alternatives are in ADR-009.
- **D-4 Fix (record locator).** A dump named `vis_run_<stem>.npz` had no reachable
  sidecar spelling in `_record_candidates`, so it resolved to no record at all.
  The `vis_run_<stem>.json` spelling was added **after** the exact same-stem
  candidate and **before** the sweeps, so it can never outrank a sibling. Landed in
  `767b13f`. Without it the banner above could never have fired for the user's own
  probe dump.
- **Coverage for `767b13f`.** `tests/test_poc_record_locator_and_banner.py`,
  29 tests, 0.48 s, covering the banner literal, the ordering contract, and
  `first_live_frame` / `_first_live_position`. `tests/test_poc_playback.py`
  (95 tests, all passing) does **not** reference any of this behaviour, so it is no
  evidence the feature works — only that nothing broke.

## The `Step 1` label — no off-by-one, and the label must not be changed

**The player was fixed (`D-2a`, `767b13f`); the label was not, and must not be.**
Two separate things: the fix decides *where Play starts*, the label decides *what
the frame index means*, and only the first of them was ever wrong.

`evidence/termination/run_build_A.py:1326` records `n = int(stepper.n)`; the
callback is installed as `microstrip_wave(frame_callback=recorder)` (`:4029`) and
the library calls it **immediately after** `stepper.step`
(`emfit/studies.py:3583-3584`), and `stepper.n` is incremented inside `step`
itself (`emfit/evolve.py:575`). So `n` is the count of **completed** steps, and
`frame_index[fi] = n` (`:1350`) writes 1 for the first frame, never 0. The reader
reconstructs `t = frame_index * dt` (`:1941`), so array position 0 *is* step 1 at
`t = 1*dt`.

Position 0 reads as empty on a pulse run because the drive at `0*dt` is
`ricker(0) ~ 0` — that is the source, not the index. The `Step 1` label on the
page is correct. **Do not change it.** An "off-by-one fix" here would shift every
frame against its own time axis and break the `t_axis` check that currently
passes.

## Open

- **Arm D has not been run.** It needs a named cut-plane selection that the
  driver does not offer: `--s21-plane-col` takes an integer
  (`run_build_A.py:2144-2208`) and the default policy is `ix_load + 1`
  (`:2176-2177`), which the library invalidates as `plane_beyond_load`
  (`emfit/studies.py:4059-4076`). No option names the load's own column.
- **AC-5 `None` vs `False`.** `ac_block` writes `None` for an unmeasured `|S21|`
  (AC-3 Kleene at `run_build_A.py:3216-3218`, AC-5 at `:3242`);
  `evidence/termination/grade_2b.py:322-323` and `:375` write `bool(...)` and so
  report `False`. The grader and the artefact disagree about a null verdict.
- **Two `|S11|` estimators.** AC-3 grades `gamma_port` (`:3019`), AC-6 grades
  `gamma_plane` (`:3051`, `:3288-3291`). They disagree wherever the plane one is
  invalidated, and nothing in the `|S11|` key says which one it is.
- **Arm C's host result is the citable one.** The container/host disagreement is
  ADR-007: host is the source of truth, the SIGTERM claim is retracted, and the
  sandbox is not to be debugged.

## Open questions

1. Should `|S11|` carry its own provenance key the way `|S21|` does, so
   `gamma_port` and `gamma_plane` cannot be read as the same number?
2. Is `grade_2b.py`'s `bool(...)` a deliberate "an unmeasured criterion fails" or
   an oversight against the artefact's three-valued `pass`? The two cannot both
   be right, and the ADR records the disagreement rather than picking.
3. Does arm D need a `--s21-plane at-load` name, or is the operator expected to
   compute the load's node column and pass the integer?
