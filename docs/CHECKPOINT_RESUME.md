# Checkpoint and resume

Status: current. Written 2026-12-01. Scope: mid-run state for host solves -- `emfit/checkpoint.py`
(storage), the resume hooks in `emfit/studies.py` (wiring), the `--ckpt-*` flags in
`tools/host/box/boxstudy.py` (CLI), and the launcher patch `tools/host/box/ckpt_launcher.patch`
applied by `tools/host/box/apply_ckpt_patch.sh`. Policy is in `docs/RUNBOOK_HOST_SOLVES.md`; this
document describes the mechanism and, in section 10, the evidence for it -- read section 10 before
trusting a long solve to this. Checkpointing is **off by default**: with no `--ckpt-dir`, every
store method is a no-op, no directory is created, behaviour is unchanged.

## 1. Turning it on

`boxstudy.py` directly:

| Flag | Default | Meaning |
|---|---|---|
| `--ckpt-dir DIR` | none (off) | where checkpoint pairs are written |
| `--ckpt-every N` | 250 | write a checkpoint every N steps |
| `--ckpt-keep K` | 2 | keep the newest K pairs, delete older |
| `--resume` | off | continue from the newest valid checkpoint |

At the store level `every=0` is a no-op and `keep<=0` keeps everything; the CLI refuses values
below 1 when `--ckpt-dir` is given, and refuses `--resume` without `--ckpt-dir` at startup (exit 1).

Through the patched launcher the same settings come from the environment:

| Variable | Default | Meaning |
|---|---|---|
| `CKPT_DIR` | unset (off) | `--ckpt-dir`; unset leaves argv byte-identical |
| `CKPT_EVERY` | 250 | `--ckpt-every` |
| `CKPT_KEEP` | 2 | `--ckpt-keep` |
| `CKPT_RESUME` | unset | `1` adds `--resume`; `1` without `CKPT_DIR` is fatal (exit 2) |

The patched launcher prints the checkpoint state in the preamble, appends to the reduce file instead
of truncating it on resume, moves a stale `<dump>.part.npz` aside to `.part.npz.rejected-<UTC>`
instead of solving over it, and names `CKPT_DIR` + `CKPT_RESUME=1` in its interrupted message.

## 2. What a checkpoint is

Two files per checkpoint in `--ckpt-dir`, for tag `box_<tag>` (tag from the variant and the geometry
overrides): `box_<tag>-step%08d.npz` (arrays, plus the fingerprint as a string) and
`box_<tag>-step%08d.json` (step index, total steps, tag, fingerprint hash, stored names).

Plain `np.savez`, never compressed: compressing a 5.5-million-cell state at every save is minutes of
run time spent to save disk. The production grid (880 x 96 x 66 = 5,575,680 cells) is roughly 520 MB
per pair by arithmetic, measured in the pilot. A checkpoint carries the step counter, accumulators
and counts, stepper time and index, ramp/guard position, the energy-budget state, and the invariants
that make those arrays mean something.

## 3. The fingerprint: what "the same run" means

Before a checkpoint is adopted, `_ckpt_fingerprint()` is compared with the manifest's copy. It
covers: variant; `nx, ny, nz`; `n_pml, n_ref, n_line, n_strip, n_clean, n_clean_y, n_sub, n_air,
n_top`; `cell`, `dt`, `h` (12 significant figures); the three permittivities; the fill permittivity;
the source (`lumped`), `f0`, the station span and count; the dump-plane flag; `warm`, `guard`,
`acc`, `nsteps`; and `pec_walls`.

Two exclusions are deliberate. `--ckpt-dir`, `--ckpt-every` and `--ckpt-keep` are not in it: moving
a directory or changing the interval does not change the experiment. And `--split-pml` is passed to
the solver but is **not** in the fingerprint, because it is reporting only; if it ever becomes
physics it must be added, or two different experiments will share a resume path.

A mismatch surfaces differently in the two places it can reach. `emfit/checkpoint.py` raises
`CheckpointMismatch` from `load()`; the solver's path goes through `should_start() -> step_done() ->
_probe()`, which swallows it and reports "no usable checkpoint", so the driver announces it and runs
from step 0 instead of dying -- loud, but an announcement, not a crash: read the log. T2b accepts
that response, and fails only if the foreign state was adopted.

## 4. How a checkpoint is written

In order, in one directory: write `<...>.npz.tmp`, flush, `fsync`; write `<...>.json.tmp`, flush,
`fsync`; `os.replace()` the npz into place, then the json; `fsync` the directory; verify the pair;
prune older pairs to `--ckpt-keep`.

A kill anywhere in that sequence costs one interval at most: a `.tmp` file is never visible to the
step lookup, and a half-written pair fails verification. Pruning runs only after the new pair
verifies, so a bad write cannot delete the good previous generation; `--ckpt-keep` at or below 0
keeps everything. Verification: the json parses, the npz opens, every manifest name is present, and
the fingerprint hash matches the one stored in the npz.

The save happens after the frame callback for step `n` and before the `n < n_open` skip: an
accumulating run is checkpointed on the far side of the point where its accumulator advanced.

## 5. How a resume works

A fresh run wipes its tag first and says so (`FRESH run: DISCARDED every stale checkpoint of tag
box_<tag> ... Pass --resume to continue one instead`). With `--resume` nothing is wiped, and:

1. `should_start(nsteps)` scans for the newest valid pair and returns the step it completed.
2. If that step is at or past `nsteps`, the run is refused with exit 3 (section 6).
3. Arrays are restored **in place** with `np.copyto` after a per-name shape and dtype check; what
   does not fit is skipped and named in one line (`restored X name(s) [...], skipped Y [...]`).
4. The stepper is rebuilt: `stepper.time = _start * dt`, `stepper.n = _start`.
5. The loop runs from `_start` and saves at `_start + 1`, so the first new checkpoint is one step
   beyond the one resumed from.

If `should_start()` promised a step but `load()` returns nothing usable, `emfit/studies.py` prints
that the resume point was reported but no usable checkpoint came back, and starts at step 0: the run
loses the interval, it does not resume from a phantom. An empty or missing directory with `--resume`
is not an error either -- it announces that no usable checkpoint was found and runs from 0.

## 6. Refusals and exit codes

| Situation | Behaviour |
|---|---|
| `--resume` without `--ckpt-dir` | exit 1 at startup |
| `--ckpt-every` or `--ckpt-keep` below 1 with `--ckpt-dir` | refused at startup |
| `CKPT_RESUME=1` without `CKPT_DIR` (launcher) | `[usage] FATAL`, exit 2 |
| resume at or past `nsteps` | `RESUME refused: ...`, exit 3, no dump |
| resume with no usable checkpoint | announces it, runs from step 0, exit 0 |
| fingerprint mismatch | not adopted; announced, runs from step 0 |

Exit 3 is deliberate: resuming a finished run would execute zero steps and re-dump an unadvanced
state under a clean name. Asking for more steps changes `nsteps`, hence the fingerprint, so it needs
a fresh `--ckpt-dir`, not a resume. Resume is refused outright for four configurations whose state
the checkpoint does not hold: `excite='pulse'` (excitation history), a loaded `trace_v`,
`spice_port` (MNA state), and `poynting=True` (flux sums divided by a full `n_acc`).

## 7. Energy budget and absorbed work

The energy-budget handle is reached through the frame callback and its state is stored in the
checkpoint; restore raises `RuntimeError` if the handle is absent instead of silently restarting
from zero energy. Absorbed work (`AbsorbedWork`, `emfit/pml.py`) is reset at `n == n_open` -- step 0
for a fresh run, the resume point for a resumed one -- so with `audit=True` a resumed run's absorbed
bins cover `_start .. nsteps` only. The object self-declares that through its `steps` count: totals
partial, ratios still meaningful. An audit run is not refused, and is not a whole-record number.

## 8. The acceptance test

`bash tools/host/box/test_ckpt_resume.sh`

It refuses to run while a solve looks live on the host (`pgrep` on `dispersion_nsub12` and
`boxstudy`, excluding itself and its parent) unless `--force` is given -- for exactly the reason it
looks like. Geometry: 440 x 20 x 33 = 290,400 cells, 3750 steps, `--n-sub 6 --n-pml 2 --n-clean 4
--pec-walls --strip-cells 12`, about 300 MB per dump, four solves; tens of minutes, not seconds,
`CKPT_MAX_SECONDS` defaulting to 3600 per run.

- **T0**, prerequisite: two uninterrupted runs must dump bit-identical arrays. If they do not,
  everything after it stops -- byte-identity is unavailable as a criterion and T1 means nothing.
- **T1**, the only test that proves the feature: SIGKILL a run mid-flight, resume it, and the dumped
  arrays must equal the uninterrupted run's contents. Compared with `.tobytes()` per array, never as
  npz bytes, because `savez` stamps zip member times. A resume that started at step 0, or behind the
  kill, fails here.
- **T2a**: empty directory plus `--resume` must log that no usable checkpoint was found, exit 0, and
  produce the reference dump. **T2b**: a foreign-fingerprint checkpoint must not be adopted.
  **T2c**: resuming a finished run must exit 3 with `RESUME refused` and leave no stale dump.

This test is the evidence for gate row G2 of the runbook: the hash of the resumed dump beside the
hash of the uninterrupted dump of the same config, with the kill timestamp, in one file.

## 9. Cost

On the production grid: about 520 MB per pair, so `--ckpt-every 250` with `--ckpt-keep 2`
gives roughly 1.0 GB resident -- 41 writes over a 10,200-step run. Per-save wall time is unmeasured
on this machine; the interval assumes a save is a small fraction of 250 steps' work, and the pilot
(runbook section 4, item 3) supplies that number. If a save costs seconds, raise `--ckpt-every`
rather than pay a tax on every interval; disk is the cheap half, 1 GB for 13 hours.

## 10. What has been proven, and what has not

- **Storage layer: tested.** `tools/host/box/test_checkpoint.py` runs ten unit tests and passes
  10/10: roundtrip of complex128 and float64, disabled store touches nothing, every-N writes only
  the expected step, a stray `.tmp` is ignored, garbage npz without json is not a candidate, a
  truncated npz falls back, pruning keeps the newest pairs, fingerprint mismatch raises, `keep <= 0`
  keeps everything, `restore_arrays` writes in place. These test the file format and the lookup
  rules; none of them runs a solve.
- **Wiring: statically verified only.** The hooks in `emfit/studies.py`, the fingerprint contents,
  the save index, the stepper rebuild and the budget plumbing were read against the code, not
  exercised end to end.
- **Energy budget: tested against a stand-in** carrying the real attribute names and shapes, not a
  real `Budget` from a running solve.
- **T0, T1 and T2 exist as code and have never been executed anywhere.** No resumed solve has been
  compared with an uninterrupted one, on any configuration, small or production.

So the storage layer is in decent shape and the acceptance test is written, but "a resumed run is
the same run" is unproven: run `test_ckpt_resume.sh` on the host, keep its output, then close G2.

**A checkpoint restored incorrectly is worse than a lost run.** A lost run announces itself; a wrong
resume produces a well-formed number nobody can tell from a right one. Run the acceptance test on
the host before trusting a long solve to this.
