# The passivity bound at the station planes: mechanism on the available evidence, reproduction outstanding

2026-11-09

## Status, in plain words

The warning being chased was a passivity report of the form `|S11|^2 + |S21|^2 = 0.251886 + 1.092917 = 1.344803`. Two things came out of today's work.

The first is that the specific number 1.344803 cannot have been produced by the command it was attributed to. The assert that emits that message lives in the `microstrip` study path (`emfit/studies.py:4599`, inside `_run_microstrip`), and `run_build_A.py` never goes through that path. The number's parameters are unknown, and no banked artefact reproduces it.

The second is a mechanism, identified from code and from three artefacts, that explains sums above 1 at the planes we do use: at extraction planes at or near a load, the transmitted magnitude is inflated by the wave split at the load's own cross-section. That is an inference from three artefacts, not a reproduction.

The honest status is **UNRESOLVED**: mechanism identified on the available evidence, reproduction outstanding. Nothing in this document says the passivity warning is resolved, fixed, or closed, and it should not be cited that way.

## 1. What was actually run, and what the script can and cannot do

The requested command was

```
python3 evidence/termination/run_build_A.py --s21-plane-col 51 --nsteps 4800 --mem-ceiling-mb 480 \
    --out evidence/termination/build_A_p51_n4800.json
```

`--nsteps` did not exist on that script before today. Its step count was the literal `2400` in the kwargs dictionary at `evidence/termination/run_build_A.py:510`. The flag was added today (integer, default 2400, documented in the parser), so the default behaviour of the script is byte-identical to what it was; the flag is the only way to move the step count and it moves nothing else. The command above was then run with `--nsteps 4800` and, because that finished inside the pre-set budget, again with `--nsteps 9600`.

The measured values at the plane-51 column are:

| nsteps | \|S11\| | \|S21\| | \|S11\|^2+\|S21\|^2 | wall |
|---|---|---|---|---|
| 2400 | 0.32586326001662264 | 0.7617054231929281 | 0.6863820159501787 | 80.0 s |
| 4800 | 0.3269916220080929 | 0.7633934713495123 | 0.6896931129625421 | 151.4 s |
| 9600 | 0.32700073686627196 | 0.7626004925210631 | 0.6884889931044529 | 296.5 s |

All three are well below 1. The full record, with the raw output lines, is in `evidence/termination/build_A_convergence_p51.txt`; the artefacts are `evidence/termination/build_A_p51_n4800.json` and `build_A_p51_n9600.json`.

`|S11|` settles by 4800 steps (the 4800 to 9600 change is 9.1e-6). `|S21|` does not: it moves 0.7617054 to 0.7633935 to 0.7626005, non-monotonically, so no limit is established from three points. Whether more steps would settle it is unknown, but it would not change the conclusion below, because none of these sums is anywhere near 1.

## 2. Reachability: the assert cannot speak for build_A

The passivity assert is at `emfit/studies.py:4599` and prints

```
passivity bound violated between the station planes:
|S11|^2 + |S21|^2 = {:.6f} + {:.6f} = {:.6f} ...
```

It sits inside `_run_microstrip` (function head `emfit/studies.py:4336`). That function is registered as the `microstrip` study at `emfit/studies.py:5707` (`run=_run_microstrip`) and is dispatched only from `emfit/cli.py:243` and `emfit/webapp.py:425`.

`run_build_A.py` does not go through the study registry. It imports `emfit.studies` and calls `microstrip_wave(...)` directly; the call is visible in the run log as `res = studies.microstrip_wave(**loaded_kwargs,`. It therefore cannot emit that message at all, at any step count, for any flag values.

So the triple 1.344803 did not come from build_A. Attributing it to the plane-51 command was wrong, and reproducing it under that command is not possible even in principle.

## 3. The triple itself

`0.251886 + 1.092917 = 1.344803`, equivalently `|S11| = 0.501884`, `|S21| = 1.045427`.

That triple appears in no file in the tree (a full-tree grep, including `.scratch/` and `.thoughtmachine/`, returns zero hits), and none of the 73 banked JSON records carrying s11/s21 values matches either addend to 1e-6. The scan, the quoted assert, the reachability list and the study parameter surface are recorded in `evidence/termination/passivity_triple_scan.txt`.

The parameters that produced 1.344803 are therefore **unknown**. This is not a rounding or transcription problem that can be argued away: a record with `|S11| = 0.501884` does not exist in the evidence set.

One caveat worth recording here rather than discovering later: squaring the two six-decimal magnitudes gives `0.501884^2 + 1.045427^2 = 1.3448051617850003`, which is 2 in the last place above the stated 1.344803. The stated total is consistent with full-precision magnitudes that print as those six decimals, so the target magnitudes are known to about six decimals and no better. Any bisection should aim at the printed values, not at a five-micro-unit-exact product.

## 4. The frame verdict: where each magnitude is referred

`result` at the assert (`emfit/studies.py:4595`) is the `MicrostripWave` instance returned by `microstrip_wave(...)` (`emfit/studies.py:4408-4426`), dataclass declared at `emfit/studies.py:1402` and constructed at `:4050`.

**`result.gamma`** - declared `gamma: complex` at `emfit/studies.py:1608`, set at `:4064` as `gamma=complex(fit_two.gamma),`. It is B/A of the two-wave station fit, referred to `z = 0` of the fit span, which is the first station plane; the docstring at `:1452-1454` calls it "the reflection coefficient at ``z = 0`` ... abs(gamma) is the standing-wave diagnostic". The separately reported `gamma_port` (`:4069`) and `gamma_plane` (`:4089`) are different fields, and the assert uses `gamma`.

**`result.s21`** - declared `s21: complex` at `emfit/studies.py:1615`, set at `:4071`, with its plane pair in `s21_planes` (`:1617`, `:4073`). Two branches:

- `s21_plane` unset: `s21_planes = (station_x[0], station_x[-1])` (`emfit/studies.py:3685`) and `s21` is `a2/a1` between the two station planes. Same cross-section pair as `gamma`; this is the case the assert was written for.
- `s21_plane` set (resolution at `emfit/studies.py:2965-2990`): `s21_planes = (x_port, x_cut)` with `x_cut = ix_extract * cell`, and `s21 = raw_s21 / reference.forward_ratio(x_port, x_cut)` (`emfit/studies.py:3352`) or `line_s21(...)` (`emfit/studies.py:1242`, called at `:3354`). The transmission is now measured from the port plane to the cut column.

The artefacts confirm this is the live path, not a reading of dead code. `build_A_50ohm.json` records `s21.planes_m = [0.0032, 0.0204]` - port plane at 3.2 mm, cut column 51 at 20.4 mm - while the station fit spans 0.0104-0.0200 m. `build_A_p51_n4800.json` records `s21.plane_index: 51`, `s21.deembed_distance_m: 0.0072`, and for s11 the basis string "gamma_port, the reflection moved to the port plane (`emfit/studies.py:3266`, declared at `:1607`). Plane-independent: it does not move when the extraction plane moves."

So yes: **when the extraction plane is named, `result.s21` moves to that plane while the reflection stays referred to the port/station origin.** The two magnitudes in the sum are referred to different cross-sections.

**Verdict: DIFFERENT FRAMES whenever `--s21-plane-col`, `--s21-plane-index` or `s21_plane` is set; SAME FRAME only on the station-span branch.**

What that implies: the sum of squares at `emfit/studies.py:4599` is not a passivity test at a site where the extraction plane has been named. Power conservation compares a reflection and a transmission referred to the *same* cross-section; adding `|gamma|^2` at the station origin to a port-to-cut transfer ratio measures nothing physical. No step count, mesh refinement or convergence sweep can make that sum valid, and the convergence table in section 1 is consistent with that: the sum is stable, small, and unrelated to the recorded >1 values.

**The `emfit/modal.py:746` case is different and is not this defect.** There, `passivity = float(np.abs(s11) ** 2 + np.abs(s21) ** 2)` combines that module's own s11 (near station, at `reference_distance`) with its own s21 (near-pair split propagated to the far end, `emfit/modal.py:742-746`). One author, one pair, one frame. Its tolerance is `passivity_tolerance = 1e-9` (`emfit/modal.py:632`) and its `passive` property follows from that. It should not be lumped in with the study-path assert.

## 5. Plane 50 versus plane 51: the load's own column

This is the evidence the mechanism rests on. Three artefacts, one configuration apart, all 50 ohm:

| artefact | \|S11\| | \|S21\| | sum | note |
|---|---|---|---|---|
| tracked `evidence/termination/build_A_50ohm.json` at commit f7c7dc1 (2026-11-01) | 0.21961548616463294 | 1.1051853963312406 | 1.2696657220271694 | geometry ny=206, y_extent 38.8 mm, n_strip=2, cells 280984, `s21_plane` "cut" |
| `evidence/termination/build_A_50ohm_p50_plane.json` | 0.325863 | 1.106043 | 1.329518 | extraction moved to plane 50 |
| today's plane-51 run | 0.32586326001662264 | 0.7617054231929281 | 0.6863820159501787 | `--s21-plane-col 51` |

The observation, stated plainly: **extraction at the load's own column yields `|S21|` just above 1.10, and moving the plane one column past the load drops it to 0.76.** A 45 percent drop from one column of mesh is not physics moving. It is the wave split at the load's own cross-section counting the load's own scattered field as part of the transmitted wave: the measurement plane sits on the lumped element, the recorded "forward" amplitude there contains the element's near field, and the ratio is inflated accordingly. Move one column downstream and the split is clean again.

This is the leading explanation for the recorded sums above 1 at load-adjacent planes. It is an inference from three artefacts, coherent with the code path in section 4 but not yet a demonstration: in particular it does **not** reproduce 1.344803, and it does not by itself explain the magnitude 1.61 seen at 100 ohm.

A bookkeeping note so the tracked artefact is not misread: the working-tree copy of `evidence/termination/build_A_50ohm.json` has since been overwritten by a plane-51 run recording `|S11| 0.325863`, `|S21| 0.761705`, sum 0.686382, with `meta.command_line` naming `--s21-plane-col 51`. The first row of the table above is the committed file at f7c7dc1, not the working-tree copy.

## 6. The records that already exceed 1

Fourteen banked records carry a sum above 1, so this is not a single anomaly. Highest first:

| record | sum | \|S11\| | \|S21\| |
|---|---|---|---|
| build_B_100ohm_v3c | 1.612203 | 0.473884 | 1.177980 |
| build_B_100ohm_v2 | 1.587879 | - | - |
| build_B_100ohm_v3d | 1.581855 | - | - |
| build_B_100ohm | 1.434874 | - | - |
| build_A_50ohm_cal | 1.373574 | - | - |
| build_A_50ohm_v3 | 1.366211 | - | - |
| build_A_50ohm_v3b_s11fix | 1.363411 | - | - |
| build_A_50ohm_v2 | 1.351245 | - | - |
| build_A_50ohm_p50_plane | 1.329518 | 0.325863 | 1.106043 |
| gate_gate_build_A_p50 | 1.329518 | - | - |
| build_E_50ohm_v2 | 1.146537 | - | - |
| build_E_50ohm_v3d | 1.118872 | - | - |
| build_E_50ohm_v3c | 1.108757 | - | - |
| build_E_50ohm | 1.082300 | - | - |

The pattern is that `|S21| > 1` clusters at planes at or near a load, which is where the section 5 mechanism bites. The dashes are records whose individual addends were not transcribed here; the sums were read from their artefacts during the scan that produced `evidence/termination/passivity_triple_scan.txt`, and no number in this table is estimated.

None of these is 1.344803, and none of them is claimed to be explained quantitatively yet.

## 7. What changed in code today, and what deliberately did not

Changed: one flag on `evidence/termination/run_build_A.py` - `--nsteps` (integer, default 2400), plus the comment naming it at the point of use, with `"nsteps": 2400` replaced by `"nsteps": int(args.nsteps)`. Nothing else in the script was touched, and the default path is unchanged.

Deliberately not changed: the assert at `emfit/studies.py:4599` was left exactly as it is.

The reason is that a frame verdict is a statement about what the numbers mean, not a measurement of what is wrong. A guard that refuses to let a non-passive pair through is doing its job when the pair is genuinely non-passive, and there are fourteen records above 1 whose provenance is not settled. Downgrading a physics guard on the strength of a code reading would remove the only detector we have for a real passivity failure, before we know whether one is happening.

What measurement would justify changing it: a run on the **station-span branch** (`s21_plane` blank, so both magnitudes are referred to the same cross-section) whose sum exceeds 1 by more than the step-count spread measured in section 1 (about 1e-3 in the sum), together with a demonstration that the excess does not shrink with mesh refinement. If such a run exists, the guard is reporting a real failure and the fix belongs in the physics, not in the assert. If instead every >1 sum is accompanied by a named extraction plane, the frame verdict explains them and the assert should be narrowed with a comment naming both frames - but only once that has been *measured* on a load-adjacent case, not assumed from the code path.

## 8. What would settle this

To reproduce 1.344803, the run needed is the one path that can emit the message: the `microstrip` study (`emfit/studies.py:5707`, via `emfit/cli.py:243`, or the web app at `emfit/webapp.py:425`), with

- a load placed **between** the station planes, and
- `s21_plane` left **blank**, so both magnitudes come from the station span,

then bisect the knobs recorded in the study's parameter surface (`emfit/studies.py:5621-5655`: `nsteps` default `MS_NSTEPS` 2400, `f0`, `npml`, `load_kind` default "none", `load_at_mm` default 15.2, `load_value` default 100.0, `s21_plane` default "") until the recorded magnitudes reach `|S11| = 0.501884` and `|S21| = 1.045427`.

Two honest cautions about that sweep. Six of the seven knobs are continuous or wide, so a blind bisection over them is a search in a large space; the productive order is the one suggested by section 5 - start with `load_value` and `load_at_mm` near the values that put a load at or just inside the station span, because that is where `|S21| > 1` is actually recorded, and treat `nsteps` as the last knob, since section 1 shows it moves the sum by at most about 4e-3. And if the sweep reaches the station-span branch at a load-adjacent plane and the sum is still above 1, the outcome is not a reproduction but a real passivity finding, which is a different (and more serious) document.

Until such a run exists, the status of this item is **UNRESOLVED**: the mechanism is identified on the available evidence, the reproduction is outstanding, and the passivity warning must not be recorded as resolved, fixed or explained away.

## Addendum: the structure C plane sweep - new measurements, and two retractions

Sections 1 to 8 were written from records that already existed in the repository. This addendum records a measurement that did not exist when they were written - one structure, one mesh, one step count, and the extraction plane moved a cell at a time until the numbers ran out - and it withdraws two claims made during the analysis behind section 6, in place, with the corrected numbers beside them.

### (a) The decisive measurement for structure C

The experiment is `evidence/termination/run_build_A.py --structure C --nsteps 2400` with a single knob varied: `--s21-plane-col`, over 50, 51, ..., 61 - twelve runs, roughly 38 s each (289168 cells, peak RSS 358.2 to 360.5 MB), written to `temp/C_plane_p{50..61}.json`. Those files live under `temp/`, which is gitignored; the stored values are transcribed here so that the measurement survives the scratch directory.

What makes the sweep trustworthy: the run at column 51 reproduces `artifacts/build_C_stub.json`'s `s21.magnitude` = 0.6361234402945529 **bit-identically**. That record's `meta.argv` carries no plane override, and the default-plane branch selects the load's own downstream neighbour, so its default plane was column 51 - the col51 run is the banked pipeline with the probe named explicitly, not a modified one.

| plane col | s21.magnitude | s11.passivity.power_sum | clearance_cells |
|---|---|---|---|
| 50 | 1.2575815002636619 | 2.3141726626594767 | 0 |
| 51 | 0.6361234402945529 | 1.1373144641462516 | 1 |
| 52 | 0.6072966638347678 | 1.101470670758913 | 2 |
| 53 | 0.5892133091198228 | 1.0798337564980058 | 3 |
| 54 | 0.5780434905761058 | 1.0667957098514826 | 4 |
| 55 | 0.5712767090909636 | 1.0590185112038755 | 5 |
| 56 | 0.5676138134741584 | 1.0548468741007508 | 6 |
| 57 | 0.5094519586102878 | 0.9922027309859325 | 7 |
| 58 | 0.25715069704647714 | 0.7987879138455631 | 8 |
| 59 | 0.042628414027335394 | 0.7344786145365599 | 9 |
| 60 | 0.0017188781224340827 | 0.7326643873960739 | 10 |
| 61 | 1.4856442310534976e-05 | 0.7326614330747879 | 11 |

`s11.magnitude` is 0.85595644331594 and `ac.AC-3.achieved.s11_abs` is 0.8556215403477728 on all twelve files, and `s11.passivity.tolerance` is 0.276 on all twelve, so the plane is the only thing that changes across the table. `ac.AC-6.achieved.plane_clearance.clearance_cells` is `plane_col - 50`, the distance from the node that carries the lumped element, and `ac.AC-6.achieved.last_clean_plane` is 55 on every file: nx 62 and n_pml 6, so 62 - 6 - 1 = 55.

### (b) What it shows

1. **In the clean region the sum exceeds 1 at every plane.** Columns 51 to 55 are outside the element node and outside the absorber, and the sum falls monotonically from 1.1373144641462516 to 1.0590185112038755 - an improvement of 6.9 per cent over four cells, and still 5.9 per cent above unity at the last of them. Bucket C is therefore not the artefact of a one-cell clearance that a marginally larger clearance would repair: the whole usable window is above 1, and it comes down only slowly.
2. **The sum does fall below 1 - but only inside the absorber.** Column 56 and beyond are at and inside the +x PML, which begins in the column after `last_clean_plane` 55, i.e. at column 56, the plane 55 itself being nx - n_pml - 1 = 62 - 6 - 1. There the decay is no longer the line's: the cell-to-cell `dln|S21|/dx` rises 16 -> 270 -> 11877 per metre, column 56 is still 1.0548468741007508, and the crossing happens at column 57 (0.9922027309859325), the sum tending to |S11|^2 = 0.7326614330747879 exactly at column 61. "Move the plane until the sum passes" is thus answerable only by measuring inside the PML, which is not a measurement of the device; the usable window is about five cells wide and cannot close a 5.9 per cent excess.
3. **|S21| has not converged at any usable plane.** In the clean region the cell-to-cell `dln|S21|/dx` runs from 116 down to 16 per metre and is nowhere near constant, while the de-embedding the record can supply removes only `line.gamma_re` = 0.797 per metre (0.3236 per metre on the other record examined). The clean-region limit of 16 per metre agrees with the 15.7 per metre measured independently in structure A, so this is a property of the extraction and not of structure C.

Identity check, on all twelve files: `s11.passivity.power_sum` equals `s11.magnitude^2 + s21.magnitude^2` exactly, maximum absolute difference 0.0. The stored sum contains no third term, no cross term and no hidden normalisation - it is the two magnitudes and nothing else.

### (c) Two retractions

**Retracted: the 5.7e-4 residual.** An intermediate note recorded that `s11.passivity.power_sum` missed `|S11|^2 + |S21|^2` by 5.7e-4, and proposed that a third term - radiated or absorbed - was being dropped from the sum. That was a field-selection error in the recomputation, not in the record: the stored sum uses `s11.magnitude`, the two-wave field, while the recomputation used `ac.AC-3.achieved.s11_abs`, the one-wave field. With the right field the identity is exact - structure C 0.73266103 + 0.40465343 = 1.13731446, control 0.10618728 + 0.58019515 = 0.68638202. Withdrawn in full.

**Retracted: frame mixing as the explanation.** A note proposed that the excess came from mixing a two-wave `|S11|` with a one-wave `|S21|`. Re-mixing the frames moves the sums by at most 3.5 per cent and leaves every one of them above unity: structure C 1.1367 -> 1.0907, col51 1.1516 -> 1.1055, col55 1.0713 -> 1.0217, with the opposite-sign branch worse. A correction that changes the answer by 3.5 per cent when the answer needs to change by 5.9 per cent, and in the wrong direction, is not the explanation. Withdrawn.

Neither retraction touches the artefact of section 5. The plane sitting on the load's own column really does corrupt the magnitudes there; that is measured, reproducible and unchanged. What is withdrawn is the claim that it explains *everything* - specifically, that it explains the excess in the clean region, where no element sits on the probe at all.

### (d) Why an offline plane move is impossible

Two independent reasons, each with its own measurement, so neither has to be taken on trust.

The stored propagation constant cannot supply the ratio. `line.gamma_re` gives 0.3236 and 0.7969 per metre on the records examined, and the measured clean-region decay is about 16 per metre: what the record supplies is short of what is needed by a factor near 20 to 50. A de-embedding built on `gamma_re` would move the sum in the fourth decimal place and leave the 5.9 per cent excess where it is.

A scalar multiplication cannot repair a value taken on the element node. Across the one cell from column 50 to column 51, `|Gamma|` falls from 0.3183560235 to 0.0439082521 - a ratio of 7.25 - whereas genuine `exp(-2 alpha dx)` at 15.6 per metre is 0.585. The step from 50 to 51 lies inside the element's near field; it is not a short propagation interval, and no scale factor derived from a propagation interval reproduces it.

A record whose plane sits on the load column therefore needs a **re-run** with the plane moved, not arithmetic applied to the stored numbers.

### (e) The status of section 7 and section 8, and why naming both frames is too weak

Section 7 set the condition for changing the assert in these words:

> a run on the **station-span branch** (`s21_plane` blank, so both magnitudes are referred to the same cross-section) whose sum exceeds 1 by more than the step-count spread measured in section 1 (about 1e-3 in the sum), together with a demonstration that the excess does not shrink with mesh refinement.

That condition is **still unmet**. Every run in this addendum names an extraction plane; none is on the station-span branch, and none comes with a mesh-refinement sequence. The assert at `emfit/studies.py:4599` therefore stays exactly as it is - the sweep did not buy the licence section 7 asked for.

Section 8 remains **UNRESOLVED**: the reproduction of 1.344803 is still outstanding. Its proposed remedy, narrowing the assert with a comment naming both frames, is too weak, because naming both frames is a statement about *phase* referents while the defect measured here is the *amplitude* at the node that carries the element - `|a_cut|` inflated by 1.452x, `|b_cut|` by 10.53x, and their ratio `|b/a|` by 7.25x, at column 50 against its neighbours. A comment naming two frames would describe a record that is still wrong, and would do so in the shape of a fix.

### (f) Bucket C status: OPEN

Three distinct sums belong to bucket C, and they are not interchangeable:

- 1.1373144641462516 at plane 51 in structure C (`temp/C_plane_p51.json`);
- 1.1522076047816343 at plane 51 in the `arm_D_col51` twin;
- 1.0718734534083438 at plane 55 in the `arm_D_col55` twin.

Beside them sits a tolerance-vintage inconsistency that makes the stored verdicts non-comparable: `artifacts/build_C_stub.json` carries `s11.passivity.tolerance` 4e-09 with status FAIL_PASSIVITY, while the twins carry tolerance 0.276 and the verdict passive-coherent, for the same class of sum. Until the tolerance vintage is unified, a stored verdict is not a comparable statement, and bucket C cannot be closed on stored verdicts at all.

### (g) What must not be concluded

Not that structure C violates passivity. The excess has been shown to fall monotonically as the plane moves and to vanish only inside the absorber, which says the extraction is at fault, not the physics.

Not that the true `|S21|` is the column-50 value 1.2575815002636619. That is the node-corrupted number, 1.98 times the column-51 value, and the retraction in (c) removes the only argument that once made it look attractive.

And no extrapolation of the 116-to-16 per metre sequence to a converged sum: the clean-region decay is not constant and the window is five cells, so a limit fitted through it would be a statement about the fit and not about the line.

### (h) Code changed because of this

The sweep found a reporting defect of its own. `ac.AC-6.achieved.plane_clearance` reported `ok` = true for planes 56 to 61 - planes inside the absorber - with `temp/C_plane_p61.json` holding `plane_clearance.ok` = true beside `last_clean_plane` = 55 and `inside_xmax_pml` = true, a clearance record asserting clearance over a region it had itself marked as absorber. Fixed in commit `f6b8a66` by adding the `PLANE_IN_ABSORBER` status and by replacing the `nx - 1` default bound with `last_usable_column(nx, n_pml)` = `nx - n_pml - 1`. The change is report-only: every physics value in the twelve files, `s21.magnitude` and `s11.passivity.power_sum` included, is bit-identical before and after.

### (i) The old default plane was the load column: twelve records that name no plane at all

The examination was extended from three records to every archive in the tree whose sum can be computed, in `evidence/` and `artifacts/`. Forty-two files carry a sum above unity. They split into two populations, and the split is not where the earlier notes put it.

**Population 1 - the plane is the load column.** Fourteen records under `evidence/termination/`, all with a recorded plane equal to the recorded load column: column 50 on the 54- and 64-column lines, column 75 on the 79-column line. Their sums run from 1.0823004166898729 to 1.6122027966777375. Several distinct structures and two load values are represented, so this is not one geometry misbehaving.

The provenance settles what kind of event this was. Each archive stores its own `meta.argv`, and of those fourteen **exactly two name a plane**: `build_A_50ohm_p50_plane.json` and `gate_gate_build_A_p50.json`, both carrying `--s21-plane-col 50`. Those two are also the only two of the fourteen whose `ac.AC-6.achieved.plane_sweep_diagnostic` is true. The other twelve name no plane option at all, and all twelve land on the load column. The on-load plane was therefore not an operator's diagnostic choice - it was what the code shipped as the default, for every line length and every structure in the set. The writer did not flag these runs as sweeps because no one had swept them.

**Population 2 - the plane is one to five cells past the load column.** Only the structure C / arm D family appears here, with sums 1.0718734534083438 to 1.1522076047816343. Nothing in this addendum clears them; they are the subject of (f) and remain open.

A third group sits outside both: records where the plane is not recorded at all (`NA`), including the pulse-excited archives and the oldest schema. A test built on moving a recorded plane cannot reach them, and they are left explicitly untested rather than counted as cleared.

**The re-run experiment.** The recorded `meta.argv` was replayed with `--out` the only change, so that the current default - the load column plus one - applies:

| record | plane | `s11.magnitude` | `s21.magnitude` | sum of squares |
|---|---|---|---|---|
| `build_E_50ohm` stored | 75 | 0.23612273634698594 | 1.013186295836005 | 1.0823004166898729 |
| `build_E_50ohm` re-run | 76 | 0.29695101670715723 | 0.7077244559578816 | 0.5890538118842938 |
| `build_E_50ohm_v2` stored | 75 | 0.3549094983549645 | 1.0102359777545176 | 1.1465374827721986 |
| `build_E_50ohm_v2` re-run | 76 | 0.29695101670715723 | 0.7077244559578816 | 0.5890538118842938 |
| `build_B_100ohm_v3c` stored | 50 | 0.47388432093505184 | 1.1779798160620845 | 1.6122027966777375 |
| `build_B_100ohm_v3c` re-run | 51 | 0.47388432093505184 | 0.6599819440907997 | 0.6601425161539467 |

None of these archives carries an `s11.passivity` block, so no stored verdict exists to have been wrong: the sums above are the identity of (b) evaluated on the stored magnitudes. One cell of displacement takes all three below unity, and in every case the whole of the change is in `s21.magnitude`.

**Correction to a reading made earlier in this session.** The first version of this table attributed the change in `s11.magnitude` from 0.3549094983549645 to 0.29695101670715723 to the plane move. That is wrong, and the archives say so plainly. `build_E_50ohm_v3c` stores `s11.magnitude` = 0.29695101670715723 **at plane 75, on the load column**, with no plane option in its argv; the re-run reaches the same value at plane 76. The |S11| figure is therefore plane-invariant, exactly as its own basis string claims, and the apparent change is an estimator vintage, not a displacement. `build_B_100ohm_v3c` makes the point independently: its `s11.magnitude` is 0.47388432093505184 on both sides of the move, bit-identical.

The consequence is a sharpening, not a weakening. The excess is carried **entirely by `s21.magnitude`**. |S11| never enters it except as an unchanged square, so the defect named in section 5 - an amplitude ratio taken at the node that carries the element - is the whole of the effect, with no contribution from the reflection coefficient.

**`build_E_50ohm` and `build_E_50ohm_v2` disagree, and the disagreement is a vintage artefact.** The two archives record identical geometry and identical options; only `--out` differs between them. Yet they store sums of 1.0823004166898729 and 1.1465374827721986, 5.9 per cent apart, with `s11.magnitude` differing in the second digit. Replayed with current code both produce 0.5890538118842938, and all three fields are bit-identical between them. Whatever separated those two archives was the writer, not the physics, and any argument that had been built on their difference was built on nothing.

**`build_B_100ohm_v3c` is structure A.** Its replay warns that the filename names arm B while the run is arm A, and it is right to: the recorded argv contains no `--structure` at all. The arm letters are ladder rungs, as recorded elsewhere, and not structures.

**What this does not establish.** Not that every sum above unity in the tree is of this kind - population 2 is not, and stays open. Not that the corrected figures are validated S-parameters: no archive in the collection states its S-parameter reference impedance, so a sum of squares below unity is a consistency check passed and not a calibration achieved. And not a licence to alter the assert at `emfit/studies.py:4599`: the condition in (e) is untouched, because every run in this section names an extraction plane and none is a station-span-branch run.

One open item in the dispatch log can now be closed against a record rather than a suspicion. Item J of `termination-v3-a-2026-11-02` reports `|S21|` as 1.1299 and unexplained. Among the fourteen examined here, the only record whose `s21.magnitude` rounds to 1.1299 is `build_A_50ohm_v3.json` - 1.1299418599696962 - and it sits at plane 50, the load column, the default, with no plane named. Item H of the same row, that passivity is violated and that it is impossible for the element, is the same class of record seen from the other side.

### (j) Nine of the twelve, replayed: every sum returns below unity, and the scatter in |S11| is a writer vintage

The twelve records that name no extraction plane in `meta.argv` (§(i)) all landed on the load's own column. Each was replayed from its own recorded `meta.argv` with `--out` the only change, which lets the current default policy put the plane one cell downstream.

| record | plane | \|S11\| stored → replayed | \|S21\| stored → replayed | \|S11\|²+\|S21\|² stored → replayed |
|---|---|---|---|---|
| `build_A_50ohm_cal` | 50 → 51 | 0.339282 → 0.325565 | 1.121812 → 0.764418 | 1.373574 → 0.690328 |
| `build_A_50ohm_v2` | 50 → 51 | 0.332738 → 0.325863 | 1.113791 → 0.761705 | 1.351250 → 0.686382 |
| `build_A_50ohm_v3b_s11fix` | 50 → 51 | 0.341397 → 0.325863 | 1.116628 → 0.761705 | 1.363411 → 0.686382 |
| `build_B_100ohm` | 50 → 51 | 0.351786 → 0.473884 | 1.145042 → 0.659982 | 1.434874 → 0.660143 |
| `build_B_100ohm_v2` | 50 → 51 | 0.474119 → 0.473884 | 1.167515 → 0.659982 | 1.587879 → 0.660143 |
| `build_B_100ohm_v3c` | 50 → 51 | 0.473884 → 0.473884 | 1.177980 → 0.659982 | 1.612203 → 0.660143 |
| `build_E_50ohm` | 75 → 76 | 0.236123 → 0.296951 | 1.013186 → 0.707724 | 1.082300 → 0.589054 |
| `build_E_50ohm_v2` | 75 → 76 | 0.354909 → 0.296951 | 1.010236 → 0.707724 | 1.146537 → 0.589054 |
| `build_E_50ohm_v3c` | 75 → 76 | 0.296951 → 0.296951 | 1.010236 → 0.707724 | 1.108757 → 0.589054 |

Every replayed sum is below unity, 1.0823–1.6122 → 0.5891–0.6903, on a move of one cell.

Records that share a geometry replay bit-identically whatever their vintage: the three 100-ohm records give `s11 = 0.47388432093505184` and `s21 = 0.6599819440907997`; the three structure-E records give `0.29695101670715723` and `0.7077244559578816`; the two 50-ohm `--n-line 54` records give `0.32586326001662264` and `0.7617054231929281`. The stored values in those same groups scatter by up to 3 % on |S21| and up to 40 % on |S11|; the replay does not scatter at all.

That last |S21| is worth noting on its own: `0.7617054231929281` is bit-identical to the value in the published `build_A_50ohm_p51_plane.json` operator diagnostic. The one-cell move therefore reproduces a deliberate diagnostic exactly, from an archive that never asked for a plane.

Retraction (8). §(i) and the headline above it said |S11| is plane-invariant. That is too strong. On the 50-ohm family one cell costs 2.1–4.6 % of |S11|; on the 100-ohm and E families it costs 0.05 % and 0 %; and on two records, `build_B_100ohm` and `build_E_50ohm`, the stored |S11| is 34.7 % and 25.8 % below the replayed value, which no plane move can explain. The three E records are decisive: identical geometry, identical plane, stored |S11| 0.236123, 0.354909 and 0.296951, of which only the last reproduces. |S11| scatters with the writer vintage, not with the plane. What survives is the weaker and still sufficient claim: |S21| falls by 29.9–44.0 % on every one of the nine, and with |S11| held at its reproducible value the sums stay s21-dominated (the 50-ohm family at plane 50: 0.3259² + 1.1138² = 1.3467, against 0.6864 one cell on).

Three of the twelve were not replayed: `build_A_50ohm_v3`, `build_B_100ohm_v3d` and `build_E_50ohm_v3d`, all `--with-twin`. Each was killed by SIGTERM before writing an artefact, `build_A_50ohm_v3` on both attempts. The only correlate is `--with-twin`, which runs a second, load-free solve in the same process, so its resident set is roughly double the 410.1 MB measured for its non-twin sibling — against a 512 MB cgroup limit (`/sys/fs/cgroup/memory.max` = 536870912). That is a hypothesis, not a measurement: one non-twin record was also killed once and then succeeded on retry with an unchanged argv.

A second environment fact belongs here because it bounds every replay in this document. The recorded argv pass `--mem-ceiling-mb 2000`, and this container refuses it: `REFUSED: --mem-ceiling-mb 2000.0 MB is above the container limit 512.0 MB, so the trip could never fire before the container is killed`. 480 was substituted. No argv in this archive can be replayed verbatim in a 512 MB container, and the pre-flight check that says so (`run_build_A.py:4380-4384`) is doing its job.

### (k) AC-6 now passes nothing that carries a load, and that is the honest answer

Tracing the refusal in (j) turned up a third defect, and it is a shape rule rather than a numerical one. With a lumped load present:

- the extraction plane must be at or downstream of the load's column — `run_build_A.py:2403-2411` refuses the upstream case, and until now that refusal cited `emfit/studies.py:2979`, which is a comment about `None` coercion; the rule it was trying to cite is at `emfit/studies.py:4055-4064`;
- `s11_at_plane`, which is what `gamma_plane` is, is valid only when the plane's column is at or upstream of the load's column, otherwise `invalid_reason = "plane_beyond_load"` and `gamma_plane` is `nan`;
- `plane_clearance_record` requires at least one cell of clearance, so `PLANE_CLEAR` begins at load + 1.

So the admissible set is `[load, nx)`, and the only column in it where a reflection at the plane exists is the load's own column. AC-6's conjunction contains `math.isfinite(gamma_plane)`. The clearance clause and the gamma clause therefore have disjoint domains: with a load, AC-6 has no passing configuration. That is now an executable statement — `test_a_loaded_run_has_no_ac6_passing_plane` walks `load_column` in {40, 50, 75} times `plane_offset` in 0..5 and asserts the gate refuses every one.

It has been true since the default plane policy moved the plane past the load; before that, that same clause is what let the defective plane pass. Both sides are on record: `build_A_50ohm_cal` at plane 50 stored `AC-6.pass = true` (the hole), and `temp/C_plane_p51.json` at plane 51 stored `pass = false` with `gamma_plane_recorded = false` (the clause). The gate change of `03f45e8` therefore broke nothing that was working: it closed a wrong pass and made a pre-existing failure visible.

Visible is the operative word. `03f45e8` left the reason for an unavailable gamma implicit, so `pass = false` on a clean plane reads like a bug. The artefact now says why:

    "gamma_plane_recorded": false,
    "gamma_plane_unavailable_reason": "plane_beyond_load",
    "plane_clearance": {"status": "PLANE_CLEAR", "ok": true, ...}

Confirmed on a live run of the command that produces `s21 = 0.6361234402945529`; that value is bit-identical to the pre-change run, so the addition is physics-neutral, and `--help` is unchanged at 17571 B.

Not taken, deliberately. The gamma clause is a coarse proxy for "a reflection coefficient was recorded", and `s11.magnitude` is recorded on every run; conditioning the clause on `plane_clearance.status == "PLANE_CLEAR"` would restore a passing configuration in one line. That changes an acceptance criterion, so it is recorded here as a recommendation and left to the owner of the criterion. What must not happen is the other repair: moving the default plane back onto the load's column to satisfy the clause, which would satisfy it by reinstating the defect.

### (l) The `modal_sparams` over-unity sum is an unused-path defect, and the earlier framing of it is retracted

**Retraction (9).** Earlier in this investigation the `modal_sparams` sum was
described as "the second gate defect" and "the largest remaining unexplained
over-unity class". The arithmetic is right and the attribution is wrong: no
shipped code calls that function.

The algebra, for the record. `emfit/modal.py:744` is

    s21 = complex(transmission(v_plus, v_plus_far, d, beta))

and `emfit/ports.py:768` is `return (v_to / v_from) * np.exp(1j * beta * d)` --
the line delay is divided out and nothing else. There is no `(1 - |Gamma|^2)`
factor and no impedance weighting anywhere on the path. On a uniform length of
line the ratio therefore reads 1 whatever the reflection is, and
`modal.py:746` (`passivity = |S11|**2 + |S21|**2`) sums to `1 + |S11|**2`. The
module states this itself at `emfit/modal.py:651-661` and calls the resulting
`False` correct: "the reflection belongs to the port, not to the length of line
between the reference planes". So it is a documented limitation of a routine
that answers a narrower question than passivity, not a silent defect.

What makes the earlier framing wrong is reach. `grep -rn 'modal_sparams'
--include=*.py emfit/ tools/ evidence/` returns exactly two lines, both in the
module itself: `emfit/modal.py:110` (the `__all__` string) and `:685` (the
`def`). The only call site anywhere in the tree is
`.scratch/logs/s10118_basis.py:408` (`spar = M.modal_sparams(sp.v, sp.i, xs,
f0=F0)`), and that script reduces the result to a magnitude in a diagnostics
dict. `docs/design/pipeline_map.md:65` already says so -- "Second, **unused**
path: `emfit/modal.py` `modal_sparams`:685 / `ModalSparams`:596" -- and
repeats it at `:173` ("implemented, unused"). The shipped transmission is
`emfit/studies.py:line_s21` (`:1264`, called at `:2101`, `:4114`, `:4152`),
whose final step is `s21 = raw_s21 / reference.forward_ratio(x_port, x_cut)` at
`:4112`; that is the path every replay in (c) and (i) exercises.

The number that prompted the claim, `power_sum = 1.0866206065911888` with
`s11 = 0.2943137893323877` and `s21 = 1.0`, comes from
`temp/te_sparams_audit.json`, which records `"call": "modal_sparams(v, i, x_m,
f0=5827786408.327286)  # emfit/modal.py:685"` applied to the station phasors
stored in `evidence/termination/build_A_50ohm.json`. It is a hand-run audit, not
a shipped verdict: `grep -l 'modal_sparams' artifacts/*.json` is empty, i.e. no
artefact carries such a block. Nothing in (a)-(k) depends on it, and the nine
replays stand.

Two latent defects in the same function are recorded here so that they are not
rediscovered, and deliberately not fixed -- the path is unused and the fix
belongs with whoever wires it in:

- **`alpha` is applied on one side of a split that was made without it.**
  `modal.py:742` propagates the backward wave with
  `np.exp((1j * beta + float(alpha)) * d)`, and the comment at `:740` says what
  is left of the ratio is `exp(-j beta d - alpha d)`. The split that produced
  `v_minus` is `travelling_waves` (`emfit/ports.py:681`), which takes no `alpha` and
  inverts the lossless model (`a = exp(-1j*x)`, `b = exp(+1j*x)`, `:721-722`).
  The two models coincide only at `alpha = 0`.
- **`passivity` at `:746` can sum two different reference planes.** When
  `reference_distance` is non-zero, `:730-732` moves `S11` upstream with
  `deembed_reflection` (`emfit/ports.py:1702-1704`, `gamma * exp(-2j*beta*distance)`)
  while `S21` at `:744` is still the ratio across `d`. `emfit/ports.py:1692-1695`
  says the de-embedded magnitude *grows*, so `passivity > 1` is reachable from
  the de-embedding alone, by a mechanism unrelated to the uniform-line one.

### (m) Owner ruling on AC-6: the gamma clause is waived on a clear plane, and (k) is superseded

**This block is an owner ruling, not a recommendation, and it supersedes block (k) by letter.** What (k) asserts at `:298` - that "AC-6 now passes nothing that carries a load" - and the `:306` paragraph that derives it, "with a load, AC-6 has no passing configuration", with the test `test_a_loaded_run_has_no_ac6_passing_plane` that pinned it, no longer hold and are withdrawn. The rest of (k) stands: the history at `:308` (the plane-50 hole that `03f45e8` closed, and the pre-existing failure that closing it exposed), the report keys added at `:310-316`, and the note at `:318` that the step was left to the owner of the criterion - this block is that owner taking the step. Block (e) at `:207-209` also stands: the passivity assert at `emfit/studies.py:4599` is not changed by this ruling, and no line of it moves.

(i) **The criterion changed; the arithmetic did not.** `|S11|^2 + |S21|^2` and its tolerance sit exactly where they were, and no magnitude is now combined, weighted, rescaled or compared differently. What changes is which of AC-6's own conditions have to hold at the same time.

(ii) **Why the old conjunction could not pass on any loaded run.** (k) quoted the two domains itself at `:306`: the admissible set of extraction planes is "`[load, nx)`", and "only column with a reflection is load's own". The clearance clause passes only on the second half of that set - `PLANE_CLEAR` needs `clearance_cells = plane_col - load_column >= 1` (`:173`), a plane strictly beyond the load. The gamma clause passes only on the first: `gamma_plane` is finite only where `b_cut / a_cut` is a reflection coefficient, and one column past the load it is not, so a loaded run leaves it `nan` with `s11_at_plane_invalid_reason == "plane_beyond_load"` (`emfit/studies.py:4055-4070`, the rule quoted in (k) at `:310-316`). Set against each other, clearance passes on `(load, nx)` and gamma passes on `{load}`, so the intersection is empty and AC-6 refused every plane of every loaded run by construction. That is a defect in the conjunction and not a measurement result - the two clauses were testing the same geometry from opposite sides.

(iii) **What replaced it, and why it is not a loophole.** The gamma clause exists to stop a plane that carries no reflection from being scored as though it carried one; on a loaded run the clearance clause already refuses exactly that plane, for exactly that reason. So `ac6_pass` takes a keyword-only `gamma_unavailable_reason`, and the waiver is bounded twice over:

- **Reason-gated.** A missing gamma is waived when clearance is ok and the reason is precisely `plane_beyond_load`, or absent - no reason recorded, which the same rule treats as beyond the load; `"depth_truncated"`, an empty string, or a reason this code does not know still refuses.
- **Plane-scoped.** Only `PLANE_CLEAR` can waive. A plane inside the absorber and a run with no plane at all are refused exactly as before.
- **Single-read binding.** The reason is bound once from `(res.geometry or {}).get("s11_at_plane_invalid_reason")` and feeds both the verdict and the new report key `gamma_plane_requirement` (`waived:plane_clear`, `waived:no_plane`, `required`), so an artefact cannot report "waived" on a run the gate refused.

**The two live runs, numbers verbatim.** Both are `evidence/termination/run_build_A.py --structure C --nsteps 2400 --mem-ceiling-mb 480`, differing only by the plane.

- `temp/ac6_waiver.log` / `temp/ac6_waiver.json`, default plane 51: `|s21| = 0.636123440` at 47.5181 deg, `|s11| = 8.559564e-01`, passivity `1.137314464146` against `s11.passivity.tolerance` = `0.276` (the log and the verdict string render that same float as `2.8e-01`; status `ok`), clearance `PLANE_CLEAR` with clearance_cells 1 - and AC-6 **pass true**, `gamma_plane_recorded = false`, `gamma_plane_unavailable_reason = "plane_beyond_load"`, `gamma_plane_requirement = "waived:plane_clear"`. 289168 cells, wall 104.2 s, peak RSS 349.1 MB; repeated end to end into `temp/ac6_waiver2.log` / `.json` with identical numbers, wall 137.1 s.
- `temp/ac6_waiver_onload.log` / `temp/ac6_waiver_onload.json`, same command plus `--s21-plane-col 50`, the load's own column: clearance `PLANE_ON_ELEMENT` with clearance_cells 0, `gamma_plane_recorded = true`, `gamma_plane_requirement = "required"`, AC-6 **pass false**, and the plane-50 failure measured again - `|s21| = 1.257581500` at -4.0404 deg, passivity `2.314172662659`, `FAIL_PASSIVITY`. 289168 cells, wall 102.7 s, peak RSS 359.0 MB. The waiver did not travel to the plane it was not written for.

So the waiver only ever restores a verdict the clearance clause has already earned. The absence it waives is the one the run states in words, on the default plane (`run_build_A.py:4589/4618`):

"s11_at_plane is unavailable (valid = False): the extraction plane is node column 51 (x = 0.0204 m), strictly beyond the load's column 50 (x = 0.02 m). One column past the load the element is behind the probe, so the two travelling waves are the transmitted wave and what the far end returns - neither is the element's reflection, and b_cut/a_cut there is not a reflection coefficient, so gamma_plane is left nan. The S21 measured on this plane, and every s11 quantity referred to the port, are unaffected."

**Two test expectations changed on this ruling, and on no other authority.** Both live in `tests/test_run_build_A_plane.py` and are named here by their old names:

- `test_ac6_pass_refuses_a_clear_plane_whose_gamma_is_unavailable` asserted `is False`; it is now `test_ac6_pass_waives_the_gamma_clause_on_a_clear_plane`, asserting `is True`.
- `test_a_loaded_run_has_no_ac6_passing_plane` asserted `is False` across load_column `{40, 50, 75}` by plane_offset `0..5`; it is now `test_a_loaded_run_passes_only_at_the_first_clear_plane`, asserting `is (plane_offset != 0)` over the same grid - one passing plane per load column, the first clear one.

Two further records, so the count is not understated: one assertion inside the unchanged `test_ac6_pass_keeps_the_conditions_it_always_had` flipped (a clear plane with an infinite gamma, `is False` to `is True`), and two tests were added, `test_ac6_pass_waives_only_the_understood_absence` and `test_ac6_pass_still_refuses_a_plane_that_clears_nothing_with_a_good_gamma`.

**Tally on the amended tree: `38 + 39 passed`.** The 38 is `tests/test_run_build_A_plane.py` alone, reproduced after the edit.

### (n) Section 8, answered

§8 named one run and one branch: the `microstrip` study, a load between the station planes, `s21_plane` blank. That run has now been made. Six findings, all from the registered study path (`emfit/studies.py:5970-6083`, `run=_run_microstrip` at `:6082`) driven through `get("microstrip")` → `coerce(...)` → `study.run(values, FigureSink())`, which is the same entry point as `emfit/cli.py:243`.

1. **The station-span branch fires the assert.** `load_kind` `series_r`, `load_value` 144.0, `load_at_mm` 20.0 - the load on the last station probe, column 50 - `s21_plane` blank, `nsteps` 2400, wall 38.8 s, peak RSS 208.3 MB. `study.run` raises, verbatim: "passivity bound violated between the station planes: |S11|^2 + |S21|^2 = 0.281784 + 1.093177 = 1.374961 is above 1, with |S11| = 0.530833 and |S21| = 1.045551; a passive network cannot return more power than it was handed, so a sum above 1 is a sign or a normalisation error in the wave split and not a measured excess". Unrounded: `|S11|` 0.5308330881677851, `|S21|` 1.0455511554099781, sum 1.3749609860728877.

2. **It does not shrink with the step count.** The same configuration at `nsteps` 4800: 0.283164 + 1.071642 = 1.354806 (`|S11|` 0.532131, `|S21|` 1.035202, wall 70.1 s). The sum moves 2.02e-2 between the two step counts and stays 3.5e-1 above unity. That also corrects the "about 1e-3 in the sum" spread quoted in §1 and §7: on this configuration the spread is twenty times larger, so the excess clears the measured spread by a factor of 18.6 and not by the factor of about 375 the quoted 1e-3 implied.

3. **The triple is not self-consistent at the six decimals it is printed to, which is stronger than the 2-ulp caveat in §3.** `0.501884^2` = 0.251887549456, which prints 0.251888 and not the recorded 0.251886; `1.045427^2` = 1.092917612329, which prints 1.092918 and not the recorded 1.092917. To print those addends the magnitudes would have to be at most 0.5018830 and 1.0454272. Both recorded addends are one unit low in the last place, in the same direction, while their sum `0.251886 + 1.092917 = 1.344803` is exact, so the two squares are consistent with each other and not with the two magnitudes printed beside them: at least one printed magnitude is itself rounded up. §3's conclusion stands - aim at the printed values and no finer - and what is added is that the recorded line was not rendered from the recorded pair.

4. **The nearest measured configuration reproduces the recorded |S21| and not the recorded |S11|.** The run in 1 gives `|S21|` 1.045551 against the recorded 1.045427, a difference of 1.2416e-4, or 1.19e-4 relative. Its `|S11|` is 0.530833, whereas a sum of 1.344803 with that run's own `|S21|^2` = 1.093177 needs `|S11|` = 0.501623 - 0.029210 lower, 5.82 per cent. Among the runs summarised in this block none produced both addends: the recorded `|S21|` belongs to a load-on-probe fold, while the recorded `|S11|` 0.501884 sits 6.5e-4 from 0.501230 (R = 100.756504 at 15.2 mm) and 3.4e-3 from 0.498521 (R = 100 at 17.6 mm), both interior-load folds whose `|S21|` is 0.548288 and 0.572054. The most economical shape for the recorded number is a splice of two records, not one run.

5. **What decides the sum is where the load sits, not which branch is used.** At fixed `load_value` 100: load at 10.4 mm (column 26, the first station probe) gives `|S11|` 0.991996, `|S21|` 0.534590, sum 1.269842; at 17.6 mm (column 47, interior) 0.498521, 0.572054, 0.575769; at 20.0 mm (column 50, the last station probe) 0.457992, 1.038334, 1.287894; at 15.2 mm (column 38, interior, R = 100.756504) 0.501230, 0.548288, 0.551851. Both span endpoints exceed 1; both interior points sit at 0.55 to 0.58. The geometry of the failure is therefore exactly §5's - a probe on the column that carries the element. The confirmation is inside the same records: the station fit has already discarded that column (`station_cells` `[26, 29, 32, 35, 38, 41, 44, 47, 50]`, `station_fit_cells` `[26, 29, 32, 35, 38, 41, 44, 47]`, `station_fit_n` 8, `load_station_excluded` true), but `s21_planes` still takes `(station_x[0], station_x[-1])` (`emfit/studies.py:4028`), so the assert sums a reflection from a fit that excludes the load column with a ratio read on it.

6. **The blank plane is not an escape, and the two estimators disagree on |S21| by 7.5 per cent at fixed physics.** On the blank-plane runs the record itself states that its `|S21|` cannot carry a passivity verdict: the span fallback is "a ratio across the whole probe span, not a single-plane S21, and it is summed against an |S11| from a different estimator ... No S-metric is published from it, and no passivity verdict can rest on it" (`emfit/studies.py:4137-4153`, DR-43), and the assert at `:4974` sums it anyway. Naming the plane does not remove the excess either: the same configuration with `s21_plane` `"cut"` raises the same assert with `|S11|` bit-identical at 0.5308330881677851 and `|S21|` 1.123707, sum 1.544500 - a factor 1.0747504806 on `|S21|`. On this configuration `"cut"` cannot move the probe off the load column, because the cut index *is* the load's column by construction (`cut_index = int(loads_used[0]["column"])`, `emfit/studies.py:3194`), and the record says so: `s21_provenance` `cut_plane@20.000mm`, 20.0 mm = column 50. What separates the two results is the estimator - station-span `a2/a1` against `raw_s21 / reference.forward_ratio(x_port, x_cut)` (`:4112`) - and it moves `|S21|` by 7.5 per cent with the reflection untouched.

So §8 is answered in part: the message is now reproduced on the one path that can emit it, the excess is a measured property of this extraction and not of the record-keeping, and it survives a doubled step count. The exact triple 1.344803 is still unreproduced, and finding 4 is the reason to stop describing it as a lost artefact of one run. §7's condition is met in letter, but only by a case whose probe sits on the element - which §e already declined to treat as a licence - so the assert at `emfit/studies.py:4974` stays where it is and §e stands unchanged.

Citation note, since nothing above it is edited: every line number in this block is current as of this turn. The assert is at `emfit/studies.py:4974`, `_run_microstrip` at `:4711`, the registry entry at `:5970-6083` with `run=_run_microstrip` at `:6082`, and the parameter surface §8 sends the reader to is at `:5990-6081`, not `:5621-5655`.

### (o) The 1.87x excess sits on the load's own node column

**This block supersedes block (n) on the passivity excess, and it was measured on the tree as it stood before `1f9820d`.** The seven runs below were made while the assert was still raising, deliberately: a run that now returns a record instead of an exception cannot produce a failing row to point at, so the evidence that localises the excess had to be taken from the tree that still refused to publish it. Nothing above this heading is edited; where (n) and (o) disagree, (o) is what the measurement says.

**One configuration, seven extraction choices, nothing else varied.** `load_kind` `series_r`, `load_value` 144.0, 0.4 mm cells, drive at f = 5827786408.327286 Hz, `nsteps` 2400, `nx` 62, port at node column 8. The default station span is (0.0104, 0.0200) m = columns 26..50 = 10.4..20.0 mm in 0.4 mm steps; the clean window is columns 51-55 (20.4..22.0 mm) and the absorber occupies 56-61, so column 51 is a measured column and not an extrapolation. Only `s21_plane` changes between rows.

| load (mm) | `s21_plane` | extraction column (mm) | \|S11\| | \|S21\| | sum |
|---|---|---|---|---|---|
| 20.0 | blank (span 26..50) | 50 (20.0) | 0.5308330881677851 | 1.0455511554099781 | 1.3749609860728877 |
| 20.0 | `"cut"` | 50 (20.0) | 0.5308330881677851 | 1.1237066067340296 | 1.5445003055114546 |
| 20.0 | `"51"` | 51 (20.4) | 0.5308330881677851 | 0.6004983137116462 | 0.6423819922642782 |
| 15.2 | blank (span 26..50) | 50 (20.0) | 0.599725436177741 | 0.4997178971237363 | 0.6093885755043507 |
| 15.2 | `"cut"` | 38 (15.2) | 0.599725436177741 | 1.0389853696908045 | 1.4391611972301193 |
| 15.2 | `"47"` | 47 (18.8) | 0.599725436177741 | 0.5148130732481334 | 0.6247030991857696 |
| 15.2 | `"51"` | 51 (20.4) | 0.599725436177741 | 0.5082764845485382 | 0.6180155835436021 |

**Addends, so the sums are auditable without a rerun.** `|S11|^2` is `0.2817837674937475` at 20.0 mm and `0.35967059879858165` at 15.2 mm, identical in every row that shares the load position. `|S21|^2` is 1.0931772185791402 (20.0 blank), 1.262716538017707 (20.0 `"cut"`), 0.36059822477053066 (20.0 `"51"`), 0.24971797670576906 (15.2 blank), 1.0794905984315377 (15.2 `"cut"`), 0.26503250038718795 (15.2 `"47"`), 0.25834498474502043 (15.2 `"51"`).

**Provenance.** Harness `temp/decisive.py`, which drives the registered study through `coerce` and `run` and captures the raw `gamma`/`s21` phasors at full repr even when the assert fires; it needs `PYTHONPATH=/workspace:/workspace/.venv/lib/python3.12/site-packages`, because the script's own directory is `sys.path[0]` and the venv alone does not make `emfit` importable. The seven sources are `temp/ms_A_r144_x20p0_planeempty.json`, `temp/ms_B_r144_x20p0_planecut.json`, `temp/decisive_RUN3.json`, `temp/decisive_BASE15blank.json`, `temp/decisive_BASE15cut.json`, `temp/decisive_RUN1.json` and `temp/decisive_RUN2.json`, in that order.

1. **The reflection is not implicated; only the transmission moves.** Within a load position `gamma`, `gamma_port` and `|S11|` are bit-identical across every plane: `0.5308330881677851` for all three 20.0 mm rows, `0.599725436177741` for all four 15.2 mm rows, with `gamma_sq` `0.2817837674937475` and `0.35967059879858165` repeated exactly. Whatever the excess is, it enters through `|S21|` alone, and no re-derivation of the station fit or of `deembed_reflection` can remove it.

2. **The excess is on the load's own node column, and it is gone one cell later.** At 20.0 mm the load is column 50 and `|S21|` there is 1.1237066067340296; on column 51, 0.4 mm further on, it is 0.6004983137116462 - a factor 1.8713 across a single cell, with the reflection unchanged. The sum falls from 1.5445003055114546 to 0.6423819922642782 over that one cell. That is not a decay length, an absorber residual or a convergence artefact; it is what the wave split reads on a column whose boundary condition is the element itself.

3. **Downstream of the element the readings form a narrow band, not a decay.** For the 15.2 mm load the three off-element readings are 0.5148130732481334 at 18.8 mm, 0.4997178971237363 on the blank 20.0 mm span and 0.5082764845485382 at 20.4 mm - inside 3 per cent of one another, and not monotone in column order - against 1.0389853696908045 on column 38. **A caveat on comparing rows:** a named plane measures from the port plane, `s21_planes` = (0.0032, x_plane), while the blank row measures the station span (0.0104, 0.0200), so the named-plane `|S21|` values are not directly comparable with the blank one. What the rows share is the estimator, not the span; the comparison this block rests on is within a load position and between neighbouring planes.

4. **The blank span inherits the defect only through an endpoint.** At 20.0 mm the span ends *on* column 50, which is the load's own column, and the sum is 1.3749609860728877; at 15.2 mm the load sits at column 38, strictly inside the span, and the same blank fallback gives 0.6093885755043507. So the blank plane is not itself unsound - it is sound exactly when neither endpoint is the element.

5. **`s21_plane="cut"` can never dodge it.** The cut index *is* `int(loads_used[0]["column"])` (`emfit/studies.py:3208`), and the only restriction on a named plane is that it not be upstream of the cut (`emfit/studies.py:3233-3241`), so the name resolves to the load column by construction. The advice to name the plane and the advice to use the cut are the same instruction, and on a load-at-the-end configuration both land on the element.

**Reconciliation of the recorded triple, and the withdrawal of the splice reading.** 20.0 mm blank: `0.2817837674937475 + 1.0931772185791402 = 1.3749609860728877`, both addends from one run, `temp/ms_A_r144_x20p0_planeempty.json`. The 4800-step run reconciles the same way: `0.2831638571024863 + 1.0716421481760792 = 1.3548060052785655` (`temp/ms_C_r144_x20p0_nsteps4800.json`). Block (n)'s finding 4 - that the recorded number was most economically a splice of two records - is withdrawn: a single run reproduces it addend for addend, and the reason (n) could not find one is that it was looking for a configuration whose `|S11|` matched, when the number it was chasing is the blank span of a load sitting on the last station probe.

**Remediation, in `1f9820d`; code read and one run observed.** The assert is retired and the judgement moved into a pure helper, `_passivity_verdict(gamma, s21, *, probe_on_element: bool = False, tol: float = 1e-9)` (`emfit/studies.py:4770-4771`), whose `status_str` is one of `pass`, `fail:<repr of the sum>`, `not_assessable:probe_on_element` or `n/a:non_finite_bound` (`emfit/studies.py:4857-4865`), with `assessed` False for the last two. The caller (`emfit/studies.py:5182-5192`) adds `probe_requested_on_element`, `probe_shift_columns`, `s21_plane_index` and `s21_planes_mm` beside the verdict, warns with a `RuntimeWarning` when the status is `FAIL_PASSIVITY` (`emfit/studies.py:5200-5213`), and the record is published regardless (`emfit/studies.py:5704`) - the run keeps every number it measured instead of losing them to an exception. The default `tol` of 1e-9 is the slack the retired assert used, so no passing case changed verdict.

- **Probe placement (`emfit/studies.py:4879`, `:4904-4907`):** `_probe_plane` moves a *blank* span endpoint one column downstream when it would land on the element's own column, and never re-points a *named* plane - a named plane that sits on the element is returned untouched and warns (`emfit/studies.py:3300-3313`). `probe_on_element` is therefore True only when the probe was *asked* for on that column and could not be moved (`emfit/studies.py:3318`), and it travels into the record (`emfit/studies.py:4500`) and out through three new `MicrostripWave` fields (`emfit/studies.py:1709-1711`).
- **Observed, not merely read:** `temp/post15cut.log` / `.json` re-runs the 15.2 mm `"cut"` configuration on the current tree. `ASSERT_FIRED` False, metrics published, one `RuntimeWarning` - "the extraction plane is the lumped element's own column (node column 38, x = 0.0152 m) ... the passivity bound is reported as not assessable on this plane rather than quoted from it" - wall 53.9 s. The configuration that raised 1.4391611972301193 in `temp/decisive_BASE15cut.json` now records `not_assessable:probe_on_element`, which is the honest verdict: the check could not be made there, and it says so rather than passing by omission.
- **Prediction, not a measurement:** the corresponding 20.0 mm blank run is not re-run in this block. By construction it should now shift its last station from column 50 to 51 and read 0.6004983137116462 for `|S21|`, summing to 0.6423819922642782 with `probe_shift_columns` 1; the row that says so is the third line of the table above, taken on the pre-fix tree with the plane named. It is quoted as a prediction until someone runs it.

**What this leaves open.** The excess is now localised and it is not a normalisation error in the split: it is the split reading a column where the element's boundary condition *is* the plane, and it disappears one cell away. Still open: whether the on-element reading can be repaired rather than declared not assessable (a one-cell extrapolation of the line model, say), and what the `0.5090`-band spread of about 3 per cent between off-element planes is owed to - the three downstream readings differ by more than the 2400-step evidence in (n) finding 2 would suggest for a converged quantity.

**On block (n)'s citation of `emfit/studies.py:4974`.** After `1f9820d` that line is not the assert: it is a comment describing the load-free twin whose figures go to a throwaway sink. Block (n) is deliberately left unedited as the record of what was true when it was written, so this paragraph is the correction channel, and the resolution rule it exposes is worth stating: a cite that lands on an existing, non-blank line passes A12 even when the thing it designates has moved out from under it. The resolver can see that a target line is missing or blank; it cannot see that a line has changed meaning.

**Citation note.** Every number in this block was verified at commit `1f9820d`, by the runs named above and by reading the tree for the code claims, with the two labels "observed" and "prediction" kept apart on purpose. Line numbers drift: re-grep `_passivity_verdict`, `_probe_plane` and `passivity_record` before trusting any of them. Cites here are repo-relative (`emfit/studies.py:NNNN`) rather than bare basenames, so no basename index can resolve them to the wrong file - `ports.py` exists under `infra/openems/reference/` as well as under `emfit/`, and the passivity path is entirely the latter.
