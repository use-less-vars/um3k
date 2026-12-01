# tools/host/pml-validation -- Stage 0: the closed PEC box

Stage 0 of `docs/design/pml_validation_proposal.md`.  The production microstrip
box is rebuilt with **every face PEC and no PML at all** (the layer is built and
then flattened to zero conductivity *from the driver*, so nothing under
`emfit/` changes).  A wave launched into a cavity with no absorber must come
back with unit magnitude and inverted phase.

## Why PEC gives Gamma = -1

The plane dump carries the station line integrals `E.dl` from ground to strip;
`plane_voltage.py` sums cells `0..n_sub-1` of the single column `y = j_centre`
(no `dz`, exactly as the live `edge_path_voltage(column_path(...))` does) and
`emfit.ports.fit_line` fits `a*exp(-(alpha+1j*beta)z) + b*exp(+(alpha+1j*beta)z)`
on absolute `z`.  A PEC wall at `z = L` forces the tangential `E` to vanish
there, i.e. `v(L) = 0`; with `v = A(e^{-j beta z} + Gamma(L) e^{+j beta z})`
that is `Gamma(L) = -1` -- unit magnitude, phase 180 deg, **exactly**, with no
material, no loss and no absorber in the answer.  The harness de-embeds the
fitted reflection from the first station to the wall
(`Gamma_wall = Gamma_ref * exp(2(alpha + j beta) L)`) and compares it to that.

## Commands

    tools/host/pml-validation/run.sh --selftest          # 12 synthetic checks, ~2 s
    tools/host/pml-validation/run.sh --load temp/ckpt_scale/prod1/r.npz \
        --j-centre 30 --n-sub 6 --wall-x 0.11733333333333335 [--residual-spectrum]
    tools/host/pml-validation/run.sh --ringdown          # drive cut at n_warm
    tools/host/pml-validation/run.sh                     # the Stage-0 solve, ~140 s

`--residual-spectrum` (with `--load`, zero-cost) projects what the two-wave fit
left behind onto `exp(+1j*B*z)` for `B` in `0 .. 2*beta` -- a projection, not a
three-wave refit (`fit_line` refuses `n_wave` outside (1, 2)); its reading is
not one of the three gates.  `--ringdown` is the drive-cut energy-decay
discriminator: same box and steps, drive off at `n_warm`, energy CSV written
and flushed every step to `out/ringdown_energy.csv`, json to
`out/ringdown_result.json`.  Both run-times quoted above are MEASURED on the
host (140.9 s = 2.32e7 cell-steps/s for 3.267e9 cell-steps, audit off, no
checkpoints); the older ~31 min figure came from the 1.744e6 cell-steps/s
constant, which holds only for the audit-on / checkpoint-on Python path.

`run.sh` cds to the repository root from anywhere and resolves the interpreter
(numpy + `emfit.ports` required; `emfit.studies` required for a solve, which is
why the solve needs the project venv / `EMFIT_FORCE_PYTHON=1`).  Relative
paths -- including `--out`, `--planes` and `--load` -- are resolved against the
repository root, so the working directory never matters.  Exit 0 = all gates
passed, 1 = the run finished and a gate FAILED (a verdict, not a crash).

## Pass band

| gate | threshold | why |
|---|---|---|
| `| |Gamma_wall| - 1 |` | <= 0.02 | unit magnitude of a lossless short |
| `residual_one_wave` | <= 9.5e-3 | the fit is genuinely two-wave, not a degenerate one-wave fit |
| `|phase_deg_wall| - 180` | <= 30 deg | sign plus the de-embedding length |

Stage 0 passes only when all three pass on a dump from a **closed** box.  The
default artefacts are `out/stage0_result.json` and `out/planes_stage0.npz`
under this directory (gitignored), both printed and echoed into the JSON.

## What a closed box does *not* prove

A closed box proves **sign and normalisation only**: that the dump axes
`[station, y-node, z-cell]` are read the right way round, that the z-extent is
the substrate and not one cell more or less (selftest 5 prices that at 13 % in
`|Gamma|` against the 2 % gate), that the de-embedding phase is not
conjugated, and that the fit recovers a reflection of the right magnitude.
It says **nothing at all about a travelling component**: with no absorber in
the model there is no outgoing wave to absorb, so a perfectly matched
termination and a totally reflecting one are indistinguishable here.  Whether
the PML actually absorbs is Stage 1, and only Stage 1 can answer it.
