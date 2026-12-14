# Run plan -- mode-convergence campaign, stage 2 (2026-12-13)

| Field | Value |
| --- | --- |
| Title | Run plan -- mode-convergence campaign, stage 2 (2026-12-13) |
| Date | 2026-12-13 |
| Status | PLANNED -- awaiting review, NOT FROZEN (2a authorised and launched, 2b registered only, 3 authorised and pending launch) |
| Campaign | `tools/host/mode_convergence` (box convergence of `emfit.mode2d.solve_modes_mixed`) |
| Authorises | STAGE 1 (already in the grid since commit `8b3801c`) and STAGE 2a (2 records, opt-in flag); stage 2b is registered, not released |
| Records covered | 14 (10 from stage 1, 2 from stage 2a launched, 2 registered in stage 2b) |
| Solver-physics change | none |

## Purpose and authority

This is the run plan the 2026-12-13 ruling asked for before any further
acquisition: it names the cases, their cost, their retention, the gate that can
refuse them and the invocation that resumes them. It authorises STAGE 1 and
STAGE 2a and nothing else: stage 2b is registered here so that its prediction
precedes any decision, but no run of it is released. It does not authorise a
solver-physics change, and it does not authorise any publication claim.

The document is **not frozen**. It is registered as a plan so that a later result
can be checked against a prediction made before the run started; numbers may be
corrected only by errata to this file, never by editing a prediction after the
fact.

## What is measured

The physical cross-section is held fixed while the computational box grows:
`eps_r` = **4.4**, substrate **1.6** mm, strip **3.2** mm, f = **6.0** GHz, so
k0 = **125.750701317** rad/m and lambda0 = **49.96540966670676** mm. A case is a
`W x H` box in mm with the substrate on the bottom wall and the strip centred in
x. Both closures are carried everywhere: `open` and `pec_box`.

The cell size is dx = **0.4** mm for every case except the refinement families
(dx = 0.2, 0.16 and 0.1333 mm), which exist only where they are named below. The
measured quantity is beta of the target mode, and what a stage buys is the
**width** axis: how beta moves when the box gets wider at fixed cell size.

Banked at the time of writing: **58** records, **56** `ok` and **2**
`skipped_budget`. The two refused ones are dx = **0.1333** mm at W = 6.4 mm,
H = 8.8 mm; they need `--max-gb 15` and are NOT part of either stage below.

## Stage 1

Ten records, already in the grid since commit `8b3801c`, both closures: the
H = **16.0** mm axis plus the W = **25.6** mm H-series, all at dx = **0.4** mm.
Predicted total **33907.8 s = 9.4 h** for all ten records, of which **30433.6 s =
8.5 h** is still un-settled as of 2026-12-13 (measured with `--plan`); see
*Launch* for the 1.45x correction the two H = 16.0 mm records need. Driver:

```
cd /workspace/tools/host/mode_convergence
python3 run_mode_convergence.py --only H16.0mm --only W25.6mm_H
```

Stage 1 exists so the open closure's H limit and `dH_resid` are measured rather
than transferred from `pec_box`, and so the H interaction term gets a second
separation (H1 = 8.8 / H2 = 16.0 next to H1 = 4.0 / H2 = 8.8). No new code: the
records are part of a bare run.

## Stage 2a -- AUTHORISED and LAUNCHED: second width at H = 4.0 mm

Two records: W = **19.2** mm, H = **4.0** mm, dx = **0.2** mm, one per closure.
They are emitted only under the new opt-in flag `--stage2-second-width`
(default OFF), so a bare `python3 run_mode_convergence.py` is unchanged at **68**
cases (~7 h). With the flag the grid is **72** cases.

Why W = 19.2 mm. Every dx = 0.2 mm case in the grid sits at W = 6.4, 9.6 or
12.8 mm, or at H = 8.8 mm with W = 6.4 / 19.2 / 25.6 mm. A mesh refinement at a
width other than 6.4 or 12.8 mm is therefore not measured today: the only
refinements above H = 4.0 mm are the two-point W = 12.8 / H = 8.8 pair and the
three-point W = 6.4 / H = 8.8 spacing family. W = 19.2 mm is also **beyond** the
b/W fit range (W <= 12.8 mm), so this pair puts a measured point where that fit
only extrapolates, at roughly **2x** less cost than the same pair at W = 25.6 mm.
It is a second POINT, not a fit.

Why H = 4.0 mm. Every mesh-correction fit in the analysis is an H = 4.0 mm fit,
so a refinement pair at H = 4.0 mm asks the one question this stage exists for
-- **is the mesh correction width-dependent?** -- without entangling it with the
H dependence that stage 1 measures separately.

Dry-run predictions, registered here before the run (cost model
wall = 28.90 s * (n_dof/1603)^3, RAM = n_dof^2 * 16 * 6 bytes):

| key | n_dof | RAM pred [GB] | wall pred [s] | verdict at --max-gb 12 |
| --- | --- | --- | --- | --- |
| `open__W19.2mm_H4.0mm_dx0.2mm` | 7687 | 5.28 | 3186.9 | ok |
| `pec_box__W19.2mm_H4.0mm_dx0.2mm` | 7416 | 4.92 | 2861.6 | ok |

Sum of the two wall predictions: **6048.5 s = 1.68 h**. Both records pass the
default gate with no override (largest peak prediction 5.28 GB against 12 GB).

## Stage 2b -- REGISTERED, NOT LAUNCHED: the same width at H = 8.8 mm

Two further records: W = **19.2** mm, H = **8.8** mm, dx = **0.2** mm, one per
closure, from the same opt-in flag. They are registered above so that their
prediction is on record before any decision to spend the time, and they are
**not released**: this document authorises no run of them.

| key | n_dof | RAM pred [GB] | wall pred [s] | verdict at --max-gb 30 |
| --- | --- | --- | --- | --- |
| `open__W19.2mm_H8.8mm_dx0.2mm` | 16951 | 25.69 | 34173.0 | ok |
| `pec_box__W19.2mm_H8.8mm_dx0.2mm` | 16584 | 24.59 | 32001.1 | ok |

Sum of the two wall predictions: **66174.1 s = 18.4 h**, and that is a **floor**:
the wall model is unbiased below ~9000 dof but under-predicts by about **1.45x**
above it, and these two cases are 16951 and 16584 dof, so the honest planning
number is nearer **27 h**. They also need `--max-gb 30`; the default 12 GB gate
records them as `skipped_budget`.

Trigger to launch 2b: only if the stage 1 + stage 2a analysis shows that the
mesh correction **above H = 4.0 mm is width-dependent**. If the correction is
width-independent at H = 4.0 mm, the stage 1 H axis already fixes its H
behaviour and 2b stays unspent.

## Stage 3 -- AUTHORISED, PENDING LAUNCH: the mesh correction measured at the widest width

Two records: W = **25.6** mm, H = **4.0** mm, dx = **0.2** mm, one per closure,
from a separate opt-in flag `--stage3-widest-refinement`. The dx correction
measured so far moves across the widths already on record by more than the
separation between the two closures' material routes -- spread **0.3287** rad/m
for `open` and **0.4407** rad/m for `pec_box`, against a route separation of
**0.250827919** -- so the existing records do not yet resolve the mesh
systematic. W = 25.6 mm is the widest box in the grid and the width at which the
measured correction has travelled furthest (`open` -0.9409 -> -0.6121 rad/m,
`pec_box` -0.0661 -> -0.5068 rad/m over the widths on record), which makes this
the largest remaining systematic the campaign can close with two cases. The pair
is independent of stage 2: it refines dx at a width already measured at
dx = 0.4 mm, so it does not wait on the 2b trigger and is unaffected by whether
that trigger ever fires.

| key | cells | n_dof | RAM pred [GB] | wall pred [s] | verdict at --max-gb 12 |
| --- | --- | --- | --- | --- | --- |
| `open__W25.6mm_H4.0mm_dx0.2mm` | 2560 | 10247 | 9.39 | 7549.0 | ok |
| `pec_box__W25.6mm_H4.0mm_dx0.2mm` | 2560 | 9912 | 8.78 | 6832.5 | ok |

Sum of the two wall predictions: **14381.5 s = 239.7 min = 4.0 h**; largest
single case **7549.0 s**. Both cases are above 9000 modelled dof, where the wall
model was once thought to under-predict by 1.45x, but the last launch came in at
**7.53 h against 10.13 h predicted (factor 0.744)** -- the model ran pessimistic
on exactly that kind of grid -- so the 1.45x correction must **not** be stacked on
top of it. Quote the uncorrected **4.0 h** as the planning number; the
0.744-scaled figure is **10699.8 s = 3.0 h** and is the expected, not the planned,
duration. Peak RAM is **9.39 GB** under the n_dof^2 * 16 * 6 bytes model, so the
default **12 GB** gate admits both records and no `--max-gb` above the default is
required.

## Launch

Stage 1 plus stage 2a -- 17 cases, everything released by this document -- in one
invocation:

```
cd /workspace && python3 -u tools/host/mode_convergence/run_mode_convergence.py \
    --stage2-second-width \
    --only H16.0mm --only W25.6mm_H --only W19.2mm_H4.0mm_dx0.2mm
```

The three `--only` filters are substring matches on the case key and together
select **17** cases: `H16.0mm` takes the 8 records of the stage-1 H axis,
`W25.6mm_H` takes the 9 of the stage-1 W = 25.6 mm H-series (2 of which the
first filter already caught, so the union is 15), and `W19.2mm_H4.0mm_dx0.2mm`
takes exactly the two stage-2a rows, both closures, with nothing else matching
it; the two banked dx = 0.1333 mm records match none of the three filters and
stay parked -- they need `--max-gb 15` and belong to neither stage.

The dry run's union total, **39956.3 s = 11.1 h**, counts every selected case
whether or not it is already settled, so it is NOT the cost of the launch: of
the 17 selected cases **5 are already settled and skipped at zero cost**
(3474.2 s of prediction already paid), leaving **12 cases predicted at
36482.1 s = 10.13 h**. Two of those twelve exceed 9000 modelled dof
(`open__W25.6mm_H16.0mm_dx0.4mm`, 10303 dof / 7673.4 s, and
`pec_box__W25.6mm_H16.0mm_dx0.4mm`, 10016 dof / 7049.9 s -- 14723.3 s together),
where the wall model under-predicts by about 1.45x, so the realistic figure is
**43107.6 s = 12.0 h**. The largest single case is 7673.4 s and the largest
predicted peak RAM is 9.49 GB against the default 12 GB gate, so no budget flag
is needed.

The runner resumes at case boundaries: a record that is `ok` with a matching
`spec_hash` is skipped, so a killed run restarts by re-issuing the same command
and loses at most the in-flight case. The `~6.2 h` that stage 1 used to claim was
too optimistic because it was never a computed figure at all: it matches no
subset of the driver's predictions (stage 1's ten records total 33907.8 s, and
30433.6 s of that is still un-settled).

### Launch (stage 3)

Stage 3 alone -- the 2 records released by the Stage 3 section, and nothing else:

```
cd /workspace && python3 -u tools/host/mode_convergence/run_mode_convergence.py \
    --stage3-widest-refinement \
    --only W25.6mm_H4.0mm_dx0.2mm \
    --max-gb 12
```

The `--only` filter is a substring match on the case key and takes exactly those
two keys: `--plan` reports **selected 2 case(s), 0 already settled, 2 to run**.
`--max-gb 12` is the runner's default written out explicitly; the largest
predicted peak RAM in this pair is 9.39 GB, so the flag neither refuses nor
loosens anything, and the two banked dx = 0.1333 mm records that do need a raised
gate match neither the flag nor the filter and stay parked.

## Registration and retention

Every output lives under `tools/host/mode_convergence/out` (the driver's default
`<script>/out`; `--out` moves it):

* `cases/<key>.json` -- one ATOMIC record per case (tmp file + `os.replace`), so
  the study can be killed at any instant and resumed with no loss and no rework.
* `table.csv` and `table.md` -- flattened views of every record on disk,
  REWRITTEN after every case. They are derived; they are not the record.

Raw case records are **append-only**: they are never rewritten, and a mistake is
corrected by an errata entry or an added row, never by editing a stored number.
A run that is not registered here may not be retro-injected into the campaign
record afterwards; registration precedes the run.

## Resource gates and restart

The RAM gate compares `--max-gb` against the PREDICTED peak. The model
over-predicts the real peak by about **2.98x**, so the flag is set from the
prediction, not from the machine's memory:

* STAGE 2b: `--max-gb 30`, which is a measured-equivalent of about **9** GB.
  Without it the two H = 8.8 mm records are recorded as `skipped_budget` and the
  run continues on the rest -- nothing is silently dropped. Stage 1 and stage 2a
  need no override.
* the two banked dx = 0.1333 mm records (not in either stage): `--max-gb 15`.

Resume rule, as implemented: a record whose `status` is `ok` and whose
`spec_hash` matches the current spec is skipped; a `status=error` record is
skipped unless `--retry-errors` is given; a `status=skipped_budget` record is
re-tested against the CURRENT `--max-gb`, so raising the budget resumes exactly
those cases instead of re-planning them. A killed run loses at most the
in-flight case.

Restart invocation for stage 2a (the flag is required, or its keys do not exist
in the grid and `--only` finds nothing; re-issuing it is free, settled cases are
skipped):

```
cd /workspace/tools/host/mode_convergence
python3 run_mode_convergence.py --only W19.2mm_H4.0mm_dx0.2mm --stage2-second-width
```

`--only W19.2mm_H` would be too wide: as a substring filter it selects **10**
cases, not 2 -- the two stage-2a rows, the two unreleased stage-2b rows, and the
six W = 19.2 mm records at dx = 0.4 mm (four already settled and therefore
skipped, plus the two H = 16.0 mm stage-1 records). The longer key above matches
only the stage-2a pair.

Check the plan before spending the time: `--dry-run` prints the case table with
n_dof, RAM and wall predictions (meshes only, no writes) and `--plan` prints the
resume plan (settled / pending keys, read-only).

## What this buys and what it cannot buy

**Stage 2a buys** a measured dx correction at a second width, outside the b/W fit
range (W = 19.2 mm > 12.8 mm), for both closures, at the very height the mesh
correction was fitted at: the question "does the mesh correction at a wide box
behave like the one at W <= 12.8 mm" stops being transferred from another width
and becomes measured.

**Stage 2a cannot buy** an H dependence of that correction -- one height is one
point -- nor an infinite-width limit, a width limit with a credible uncertainty
band, or anything publishable; the extrapolants at W = 19.2 / 25.6 mm in the
analysis artifact are untouched by it.

**Stage 2b, if the trigger fires, buys** the H dependence at that second width:
a two-height pair (H = 4.0 / 8.8 mm) at W = 19.2 mm set against the stage-1 H
axis at W <= 12.8 mm, i.e. whether the H behaviour of the correction also moves
with width. It buys nothing beyond that -- still one width, still no fit, still
nothing publishable -- and it is worth its ~27 h only if 2a has already shown
the correction to be width-dependent.

## Out of scope

Everything listed here stays unreleased. The stage 3 pair is deliberately NOT on
this list: W = 25.6 mm / H = 4.0 mm dx = 0.2 mm is released by the Stage 3
section above, and only under its own opt-in flag.

* the W = **25.6** mm / H = **8.8** mm dx = 0.2 mm pair: it stays commented out
  in `build_case_specs` and is neither registered above nor authorised here --
  unlike stage 2b, which is registered but not released. This is not the stage 3
  pair: same width, but H = 8.8 mm, and it remains unreleased. The comment at
  that place records 2 cases at **~20-28 h EACH** and a requirement of
  `--max-gb 48` (45.6 GB modelled against 15.3 GB measured-equivalent).
* the two stage **2b** records: they exist in the grid under the flag and are
  registered above, but they are **not released** -- no run of them is authorised
  until the 2b trigger fires.
* any change to solver physics, to `emfit/`, or to the cost model.
* any edit to a stored case record, to `table.csv` or to `table.md`.
* re-running the banked 58 records: `--only` selects the stages, the resume rule
  protects the rest.
