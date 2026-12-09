# System engineer brief

Onboarding note for an LLM acting as system engineer on this workspace. Read
this, then read `tools/host/c9/RESULTS_WIDTH_SWEEP.md`. Everything here is
either a measured fact or a named source location; nothing here is a physics
conclusion.

## What this repo is

A 3D FDTD Maxwell solver aiming to compute, correctly and demonstrably, pulse
reflection/transmission and effective material parameters of a strip-loaded
waveguide, and then to show the fields. Correct physics first, visuals second.
Over-claiming is the known failure mode of the previous agent: prefer the
narrowest defensible claim, name the source line you actually read, mark
inferences as inferences, and let the artefact beat the prediction.

## Where things live

- `tools/host/` - host-run study scripts (`tools/host/c9/` = the current
  clearance sweep, `tools/host/pulse-reflection/run_pulse.py` = the pulse
  driver, `tools/host/box/` = older box tooling).
- `tools/host/c9/out/` - run artefacts (npz + logs); IS visible from inside the
  workspace container.
- `tests/` - pytest suites; `tests/test_c9_far_window.py` and
  `tests/test_c9_variant_boxes.py` are the current relevant ones.
- `build/cpp` - the compiled kernel `.so`.
- `docs/` - notes.

## Running things - hard-won facts, do not rediscover

- Plain `python3` is 3.12.15 and HAS numpy. `.venv/bin/python3` is 3.13 WITHOUT
  numpy and the repo `.so` is a cpython-312 build - using the venv silently
  fails on the kernel. Use `PYTHONPATH=/workspace/build/cpp` with plain
  `python3`.
- The shell is `/bin/sh` (dash). No brace expansion, no `${PIPESTATUS}`, no
  bashisms.
- The sandbox runner destroys its container on tool-call return, ignores
  `mem_limit` (512 MiB cgroup) and caps a single command at ~120 s. Long solves
  must run on the operator's host, as a restartable script with visible
  progress, started by the operator.
- Worker/agent turns are cut at ~120 s regardless of the timeout requested. One
  narrow job per turn; run first, talk second.
- In git tooling, read-a-file takes `path=` (not `file_path=`); commits are
  selective per path, never `-A`.

## Known traps in the data

- `capture_payload()` in `run_pulse.py` (~line 1937-1954) writes the npz
  header's `n_pml` and `n_strip` from the module CONSTANTS `N_PML`/`N_STRIP`,
  not from the resolved box. Any non-frozen npz therefore has an untrustworthy
  `n_pml` header (pml12's header says 6 while the box used 12). The field data
  is fine; the header is not. Read geometry from the variant box definition, not
  the header.
- Station axis: cells 18..423, contiguous, `x_cell(i) = 18+i`, derived from
  `emfit/studies.py:3384-3386` and `run_pulse.py:1050`. The clip in that formula
  never binds in any box used so far.
- The two smoke variants are always CAPTURE_INVALID (200 steps, no study
  return). That is expected, not a failure.
- Full runs print `f_pulse 5.830000e+09` Hz while
  `study_f0 = 6146493477.532686` Hz (a 5.4 % difference). Whether these are
  meant to be the same quantity has NOT been established. Do not assume it.

## Forbidden, until the theory engineer rules

Quote a Z0. Compare against E3. Choose E1 over E2. Declare beta validated.
Report 1.475e-03 as a measured |Gamma|. Certify or condemn the frozen box.
Assert that eps_eff(far) near 1.0018 is the physical answer.

## Open questions

- Is the residual `eps_eff` excess of ~1.5e-3 physical structure dispersion
  (finite-thickness strip, wall loading) or still numerical? Theory question.
- What is the `f_pulse` vs `study_f0` 5.4 % discrepancy?
- An older box3d eigenmode sweep exists under `solves/`
  (20261127T180218Z-box3d-stripw-12-pml12, -nc24, -nc30, and
  20261128T131243Z-box3d-stripw-12-nc45) and already includes nc45. It has NOT
  yet been cross-checked against the pulse numbers. An independent eigenmode
  measurement of the same saturation curve would be strong corroboration - do
  this next.
