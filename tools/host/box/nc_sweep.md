# nc_sweep -- the lateral-clearance (n_clean) sweep, restartable

Three files: `nc_sweep.sh` (the sweep itself), `nc_quicklook.py` (one line of
feedback per finished dump) and this document. Nothing has been run yet.

The driver is tracked here in `tools/host/box/`; everything it writes -- specs,
logs, markers and dumps -- lands in the gitignored `temp/box_width/` tree.

## 1. What this tests

The recorded clearance anchors, all at strip 12 / n_pml 6 / eps_r 1.0, flux-weighted
beta/k0 from `temp/box_width/verdict_ny.txt` and `verdict_nc36.txt`:

| clearance | n_clean | excess ppm |
|---|---|---|
| 4.800 mm | 18 | +6074.9 |
| 6.400 mm | 24 | +1859.3 |
| 8.000 mm | 30 |  +653.4 |
| 9.600 mm | 36 |  +392.2 |

The excess falls steeply but has not reached zero by 9.6 mm, and between 30 and 36
cells it only halves. Two readings fit that:

(a) it decays to 0 and 36 cells was still on the tail; or
(b) it decays onto a residue -- a floor that more lateral room cannot remove.

> **WITHDRAWN 2026-11-29 — provenance only, do not quote.** The projection in the next
> paragraph is built on the *unguarded* clearance ladder and is void: nothing here measures a
> lateral decay length, and no extrapolated residue (`+188 ppm`) is quotable. Re-measured with
> the turn-on transient guarded out (`n_guard = 1350`), the beta excess is flat across this
> same 4.8-9.6 mm range (`+28.672 / +28.678 / +28.683 / +28.681 ppm`, spread 0.011 ppm).
> Replacement authority: `temp/box_width/clearance/VERDICT.md` sect. 5 row 4. The paragraph is
> kept verbatim so the withdrawn claim can be audited.

The working projection carried over from the earlier clearance analysis (not
re-derived here) is excess ~ exp(-2c/d) with a lateral decay length d ~ 2.52-3.0 mm
and an asymptote near +188 ppm; at c = 12 mm that says ~238 ppm, i.e. still four to
five times the 50 ppm target. The three points 12 / 16 / 20 mm separate (a) from
(b): (a) keeps falling by orders of magnitude, (b) flattens onto the floor.

25.6 mm (n_clean 96) is listed in `CLEANS` but commented out: ~1.7 h more, and it
barely sharpens that discrimination.

## 2. The exact solve command

Every point is issued as this, with only `<N>` (and therefore ny) changing:

```
python3 tools/recorded_run.py --spec temp/box_width/host_sweep/specs/box3d-stripw-12-nc<N>.json -- \
    python3 /home/jojo/PycharmProjects/EE/tools/host/box/boxstudy.py --variant base --strip-cells 12 \
            --n-clean <N> --npz-out /home/jojo/PycharmProjects/EE/temp/box_width/dump_box_base_nc<N>.npz
```

That is verbatim the shape of the recorded command in `temp/box_width/ny_sweep.log:15`
(written by `tools/host/box/ny_sweep.sh`); the only addition is the generated
`--spec`, which `recorded_run.py` refuses to start without. Fixed by the variant and
by passing no flags: eps_r 1.0, n_pml 6, nx 440, nz 33, nsteps 3750 (warm 2400 +
acc 1350), cell 2.6666667e-4 m, dt 5.084199652082656e-13 s, f0 5827786408.327289 Hz,
stations 406 over 4.8000..112.8000 mm. `boxstudy.py` derives ny from `--n-clean`
itself and only rejects n_clean < 1, so 45 / 60 / 75 are accepted; the pre-registered
ny gate is bypassed via `nclean_override`.

## 3. Millimetres to cells

One clearance cell is 0.2666667 mm per side and **two** rows of ny:

```
ny = 2*n_pml + n_strip + 2*n_clean = 12 + 12 + 2*n_clean = 24 + 2*n_clean
clr_mm = n_clean * 0.2666667
cells  = nx*ny*nz = 440*ny*33
```

| n_clean | clearance | ny | cells | dump |
|---|---|---|---|---|
| 45 | 12.0 mm | 114 | 1,655,280 | ~143 MiB |
| 60 | 16.0 mm | 144 | 2,090,880 | ~180 MiB |
| 75 | 20.0 mm | 174 | 2,526,480 | ~218 MiB |
| (96) | 25.6 mm | 216 | 3,136,320 | ~271 MiB -- commented out |

Anchors, same mapping: 18 -> 4.8 mm / ny 60, 24 -> 6.4 mm / ny 72, 30 -> 8.0 mm /
ny 84, 36 -> 9.6 mm / ny 96.

## 4. Cost

Projected at 1.95e-3 s/cell -- the median of seven measured runs at this nx/nz and
3750 steps; the measured band is 1.531 s/cell (`w12pml12`, ny 72) to 2.282 s/cell
(`nc30`, ny 84):

| n_clean | clearance | cells | projected | |
|---|---|---|---|---|
| 45 | 12.0 mm | 1,655,280 | 3228 s | 54 min |
| 60 | 16.0 mm | 2,090,880 | 4077 s | 68 min |
| 75 | 20.0 mm | 2,526,480 | 4927 s | 82 min |

The three active points total **12,232 s ~ 3.4 h** nominal (2.7 h at the fast rate,
4.0 h at the slow rate). `n_clean 96` would add 6116 s (102 min).

Measured wall times this projection is built from: `w8` ny 56 1559 s, `base` ny 60
1517 s, `w16` ny 64 1890 s, `w24` ny 72 2090 s, `w12pml12` ny 72 1601 s, `nc24` ny 72
1830 s, `nc30` ny 84 2783 s, `wide nc36` ny 96 2740 s. Same-geometry repeats differ by
~13 % with machine load, so treat these as +-15 %.

**Unvalidated:** no run above ny 96 has ever been measured. The projection is linear
in cells and the script prints projected vs actual on every point; if a point runs
past 1.5x its projection the script re-projects the remainder at the measured rate.

## 5. Quick start

```
bash tools/host/box/nc_sweep.sh --plan          # print, execute nothing, write nothing

cd /home/jojo/PycharmProjects/EE
nohup bash tools/host/box/nc_sweep.sh > temp/box_width/host_sweep/nohup.out 2>&1 &

tail -f temp/box_width/host_sweep/sweep.log                 # the sweep's own narrative
tail -f temp/box_width/host_sweep/logs/nc45.log             # one point's raw solve output
cat temp/box_width/host_sweep/sweep_status.txt              # one line per finished run

kill -TERM "$(cat temp/box_width/host_sweep/sweep.pid)"     # stop
# resume = re-issue the SAME nohup line; finished points print SKIP (done)
```

## 6. Where things go

Everything below is relative to the repository root.

```
temp/box_width/dump_box_base_nc<N>.npz               the dumps, alongside the existing ones
temp/box_width/host_sweep/specs/                     generated spec JSON, one per point
temp/box_width/host_sweep/logs/<name>.log            full child stdout/stderr for that point
temp/box_width/host_sweep/logs/<name>.quicklook.txt  nc_quicklook.py output for that dump
temp/box_width/host_sweep/markers/<name>.done        the done marker
temp/box_width/host_sweep/sweep_status.txt           one line per finished run
temp/box_width/host_sweep/sweep.log                  the sweep narrative
temp/box_width/host_sweep/sweep.pid                  PID to stop
```

## 7. What "done" means, and resuming

A point is done when its dump is **non-empty AND** its marker exists. Re-running the
script is therefore a resume: finished points print `SKIP (done)` and cost nothing.

* **Dump without a marker** -- adopted, not re-run. A dump only appears once
  `boxstudy` wrote it at the end of a solve, so this is a finished run whose marker
  was lost; re-running would spend an hour reproducing something already on disk.
  The script writes the marker and runs quicklook. Delete the dump to force a real
  re-run.
* **A non-zero exit aborts the sweep.** A bad spec, a missing tool or an OOM is
  systematic, not point-specific, so the script stops rather than burning the
  remaining points. The failed point gets a status line but **no marker**, so
  re-running retries exactly that point.

## 8. Progress

The bar is driven by the solver's own line --

```
step 1275/3750  34.00%  elapsed 640.1 s  eta 1250 s
```

-- rewritten in place with a bar when stdout is a terminal, and printed as a plain
line every 60 s under `nohup`. `recorded_run.py` also relays `[progress] step N/3750`
every 10 s and `[alive] Ns`; those give the step count but no clock. Before the first
solver line appears (imports, spec check, grid build) the bar is driven by wall time
against the projection and is labelled **ESTIMATE**, so a projected number is never
mistaken for a measured one.

## 9. After the sweep

When every point is done the script prints the reduction command; it does **not** run
it:

```
python3 tools/host/box/box_width_verdict.py \
    --run nc45:12:6:temp/box_width/dump_box_base_nc45.npz \
    --run nc60:12:6:temp/box_width/dump_box_base_nc60.npz \
    --run nc75:12:6:temp/box_width/dump_box_base_nc75.npz \
    --out temp/box_width/verdict_clearance.txt
```

`nc_quicklook.py` is a smoke test only, and it was validated against the two recorded
dumps that are on disk before being handed over. It prints the peak-to-peak of S_x
over the feed-free part of the line, plus a full-line beta from the E_z field
projected onto the transverse profile at the last station. Against the flux-weighted
anchors it reads +2050.9 ppm at nc24 (+1859.3) and +696.1 ppm at nc30 (+653.4) --
within ~200 ppm. A plain unweighted cross-section sum of E_z, which is what a naive
first version of the script did, reads -48,391 and -81,250 ppm on the same dumps:
the propagating mode's E_z cancels across the guide and the sum is dominated by a
near field that decays ~600x along the line. The authority is still
`box_width_verdict.py` (variable-projection fit on a half-wavelength window) and
`temp/box_width/flux_est.py` (flux-weighted reciprocity); if nc_quicklook and those
disagree, nc_quicklook must not be quoted.

## 10. Caveats

* The projection is unvalidated above ny 96; the first finished run is the new
  calibration.
* Machine load moves wall time by ~13 %; do not run two sweeps at once, the rate was
  measured under load on one machine.
* Disk: 568 MB of dumps for the three active points (851 MB with n_clean 96), at
  the 90.5 bytes/cell measured on the nc24 (90.3 MiB) and nc30 (105.2 MiB) dumps.
* `git` must be on PATH -- `tools/recorded_run.py` refuses to launch (rc 2) without it.
* `--plan` writes nothing at all: no directories, no spec, no log, no pid file.
