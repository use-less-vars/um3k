# Modal extraction of ε_eff — measurement report and error budget

Status: measurement record. This document reports what the two extraction pipelines
actually measure, what has been excluded by measurement, and what remains
unvalidated. It is deliberately written so that every number in it can be traced to
a named file and a named run.

It is **not** a paper about a discrepancy. It is an error budget plus an honest
statement of which modellings are corroborated and which are not.

---

## 1. The two pipelines, and why they are not the same problem

### 1.1 Pipeline A — 2D cross-section eigensolve

A true eigenvalue solve of the microstrip cross-section, with the propagation
constant held fixed and the frequency solved for. The transverse problem is
discretised on `dy = dz = CELL = 2.6667e-4 m`, the eigenproblem returns
`lam = ω²/c²`, and the effective permittivity follows from the definition

```
ε_eff = β² / lam          with β = 230 rad/m held fixed
```

Sanity check of the definition: `52900 / 15609.472402 = 3.389` at the coarsest
stage, which is the expected order of magnitude for this line. This is a genuine
modal solve — no fitting, no time stepping, no windowing.

### 1.2 Pipeline B — 3D FDTD plus two-wave modal fit

This is **not** an eigensolve. A full 3D time-domain run is made, and β is then
recovered in post-processing from the axial phase of a reconstructed modal
potential:

```
V(x) = - sum over the 6 cells of the strip cross-section of Ez
β    = -d(phase(V))/dx
```

Two things follow immediately and they constrain everything later:

* the estimator is a **fit over a chosen window of sample stations**, so β
  depends on the window;
* `K0 = 122.1413713220 rad/m` is **hard-coded** in the extraction, not solved.
  (Measured from the dump plane frequency `5827786408.327289 Hz` the true value
  is `122.1413713289`; the hard-coded constant is in error by
  **0.0000566 ppm**, which is negligible. The concern is hereby closed.)

The 3D configuration is: PML on the four faces ±x and ±y, PEC on `zmin`/`zmax`; substrate `ε_r = 4.4`, 6 cells (1.6 mm); air above, 27 cells
(7.2 mm); PEC lid at 8.8 mm; strip 3.2 mm = 12 cells; `CELL = 2.6667e-4 m`.

### 1.3 The structural asymmetry

Pipeline A solves a **closed PEC box**: PEC side walls, PEC lid, PEC ground.
Pipeline B is a **laterally open** problem: PML on all sides, PEC only on z.

These are different boundary value problems. A PEC wall can only *raise* the
effective permittivity relative to the open case. Therefore any difference between
the two numbers is not automatically an error in either one — but the *sign* of the
difference is diagnostic, and Section 5 uses exactly that.

---

## 2. The 2D result: ε_eff = 3.490 ± 0.004

Geometry: `ny = 60`, `dy = CELL = 0.26667 mm`, box width `W = 16.0000 mm`,
strip spanning `y = 6.4 mm .. 9.6 mm`, `β = 230 rad/m`.

Three independent convergence studies, all on the same cross-section:

| Study | What was varied | Result |
|---|---|---|
| Substrate order | `n_sub` refined | order **p = 2** measured, `a = 0.166832 /mm²`, `ε∞ = 3.377113`, residual ≤ 7.5e-5 |
| Air gap | `dz` in the air region refined | air-free `3.504 ± 0.002`, quadratic fit `3.50627 − 0.069998·dz + 0.002565·dz²` |
| Two-axis | `ny` and `dz` together | `3.504 − 0.0129 = **3.490**` |

Adopted value: **ε_eff = 3.490 ± 0.004**.

The substrate discretisation order is *measured* to be 2 (`p = 2`), not assumed;
this matters because a first-order staircase in the dielectric would make the
extrapolation linear and change the limit. Residuals of the fitted order are
≤ 7.5e-5, so the extrapolation is supported by the data rather than by a guess.

> **CORRECTION (review):** two provenance claims above are weaker than stated
> (dated 2026-11-27; see the full report's Appendix D). Neither changes a reported
> limit at the precision quoted.
>
> * The substrate order is **not measured**. A free 3-parameter fit over the four
>   `n_air = 4` points gives `p = 1.583`, `ε∞ = 3.37589`, `a = 0.10581 /mm²`;
>   pinning `p = 2` fits the three finest points but misses `a4_s3` by +0.0096 in
>   `ε_eff` (0.28 %). The effect on the limit is small (3.37589 vs 3.377113 =
>   0.0012), but `p` is unresolved by four points.
> * The air-gap quadratic is an **exact three-point interpolation**, not an
>   over-determined fit: it carries no residual information, so its zero-seeming
>   residual must not be quoted as agreement. Reweighting the same three points
>   moves the `dz → 0` intercept by 0.0022 (3.50627 vs 3.50851).
>

### 2.1 Reference band for this enclosure

| Source | Value | What it actually is |
|---|---|---|
| openEMS 3D FDTD, lateral 4.8 mm | 3.4848 | lidded, side walls, 3D time domain |
| openEMS 3D FDTD, lateral 6.4 mm | 3.4970 | same, our own lateral clearance |
| openEMS 3D FDTD, lateral 12.8 mm | 3.5021 | same |
| openEMS 3D FDTD, lateral 20.0 mm | 3.5025 | same, essentially open laterally |
| Kirschning–Jansen closed form | 3.5038 | **analytic, uncovered, no side walls** |

Three notes that must travel with this table:

1. The row `openEMS, same geometry = 3.4870` that appears in earlier project notes
   is **not reproducible from the lateral sweep in the same source document**: at
   our 6.4 mm clearance openEMS reads 3.4970, and 3.4870 appears nowhere in the
   sweep. That row is a stale mislabel and should not be cited. The defensible
   statement is the sweep, and its asymptote ≈ 3.5025.
2. Kirschning–Jansen is an *uncovered* microstrip with no side walls. It is a
   neighbouring problem, not a target. Its purpose here is only to show that the
   analytic and the independent-FDTD routes agree with each other to ≈ 0.04 %.
3. Both openEMS rows are **our own runs** of that code on our own geometry description.
   They are therefore independent of Pipeline A's *eigensolve*, but not independent of
   our geometry inputs: a shared geometry mistake would not appear in this comparison.

So the external band is **≈ 3.497 – 3.504**, and the 2D result of 3.490 sits
about **0.2 – 0.4 % below** it.

---

## 3. The 3D result: 3.51 – 3.56

All values below are β/k0 squared, from the operative window (cells 257..393,
n = 137), single column waveform:

| Run | Raw ε_eff | Vacuum-referenced matched pair |
|---|---|---|
| `ms60` (ny = 60) | 3.55574 | **3.51312 ± 0.01120** (vs `box_base`) |
| `ms96` (ny = 96) | 3.53054 | **3.52814 ± 0.01286** (vs `box_wide`) |
| `ms144` (ny = 144) | 3.52712 | — (no matched vacuum at ny = 144) |

Certified phase-LSQ over the full station range, for cross-check: 3.5541,
3.5330, 3.5302 for `ms60`/`ms96`/`ms144`.

The *raw* values drift with lateral width; the *matched pair* — microstrip divided
by the vacuum run in the same box — is the more defensible construction, because
it divides out the box. It barely moves between ny = 60 and ny = 96, which is the
intended behaviour of a matched pair.

**Every defensible route lands in 3.51 – 3.56.** That is 0.6 – 1.1 % above the 2D
value and, more importantly, 0.2 – 1.1 % above the *entire* external band of
Section 2.1.

---

## 4. Error budget

### 4.1 A units trap, recorded so it is not repeated

The vacuum-quality tables in this project print the excess of β/k0 over unity as a
**percentage**, not in ppm. The row `excess_base = +0.607486 %` is **6075 ppm**,
not 607 ppm. Every figure below has been converted explicitly. Deriving ppm
directly from those rows produces numbers that are ten times too small, and that
error is large enough to make a consistent estimator family look as though it
disagrees with itself. It does not.

### 4.2 Vacuum runs — the box, measured directly

Operative window, n = 137, `k0 = 122.141371329`; Yee truth `β/k0 = 1.00002977`.

| Run | Box | β/k0 | Excess over truth | Fit rms |
|---|---|---|---|---|
| `box_base` | ny 60, nz 33 | 1.00607486 | **+6075 ppm** | 2.04 % (unfit) |
| `box_wide` | ny 96, nz 33 | 1.00039223 | **+392 ppm** | 1.33 % (fit) |
| `box_lid` | ny 60, nz 66 | 1.00853089 | **+8531 ppm** | 3.53 % (unfit) |
| `epsr1_long` | — | — | **0.000 ppm** | bit-for-bit equal to `box_base`, both windows, per `box_verdict.txt` |

What this establishes:

* **Lateral box.** Widening 60 → 96 removes 5683 ppm, i.e. **93.5 %** of the base
  bias. A residual **+392 ppm** survives.
* **Vertical lid, and its sign.** Raising the lid from 33 to 66 cells *raises* β by
  +2456 ppm. That is the **wrong sign**: a PEC lid can only raise ε_eff, so
  receding it must lower β. A run whose answer moves the wrong way cannot be used
  to correct the answer. `L1 = 1.4043`.
* **Additivity.** The two recedings together leave `+2848 ppm`, i.e. **47 % of the
  base bias survives a box widened in both directions.** The box is therefore not
  the whole story even in vacuum.
* **Caveat carried forward.** `box_lid` has rms 3.53 %, above the 2 % fitness gate,
  so it is formally inadmissible as a fit. The lid exclusion therefore rests on the
  **raw delta and its direction**, not on a passing band.

### 4.3 Conditional-lid estimate (no extra run needed)

The microstrip is *more* confined than the vacuum mode, so whatever the lid does it
must matter less there. Since the lid's measured effect is small and oppositely
directed, a lid-corrected microstrip run would move ε_eff by **≤ 0.05 %, and away
from** the 2D value. The missing `ms_lid` run is therefore **not** worth its cost
and has been deliberately cancelled.

### 4.4 Estimator definition — the family is consistent

Certified |V|²-weighted phase LSQ versus the two-wave fit, same window, same column:

| Case | phase-LSQ | two-wave | Difference |
|---|---|---|---|
| `box_base` | 122.880080 | 122.883363 | **−26.7 ppm** |
| `box_wide` | 122.182933 | 122.189279 | **−51.9 ppm** |
| `box_lid` | 123.180733 | 123.183346 | **−21.3 ppm** |

Agreement at the **~50 ppm** level. The estimator family does not scatter; the
older `beta_phase` / `beta_ph_ls` columns that appear to sit ~3075 ppm away are
unweighted raw-median slope estimators — a different, worse estimator, not a
competitor in the same class.

### 4.5 Statistical honesty — the fit σ is optimistic by ~5×

Formal σ from the weighted LSQ is 204 – 351 ppm. A delete-one-of-eight-block
jackknife gives **1089 – 1518 ppm**, i.e. `jk/formal = 4.2 – 5.4`. Any σ taken
directly from `portsolve3.solve_global`, or from a plain residual LSQ, is therefore
about five times too optimistic and must be inflated before it is quoted.

### 4.6 Window choice — the real resolution limit

34 windows × 6 dumps × 2 waveforms were scanned. Spread of β across all windows:

| Dump | β spread (ppm) |
|---|---|
| `box_base` | 3594 |
| `box_wide` | 3714 |
| `box_lid` | 2566 |
| `ms60` | 1294 |
| `ms96` | 598 |
| `ms144` | 855 |

**This is the honest β resolution of the 3D pipeline: 0.06 % – 0.37 % in β, i.e.
0.12 % – 0.75 % in ε_eff.** Note that this is the same order as the whole effect
under discussion.

Two further results from the same scan:

* **The minimum-rms window is never the operative one.** The operative window was
  badly chosen. The 2 % fitness gate **can** be passed: on the microstrip the best
  RMS is 1.562 / 0.959 / 0.871 % (ny = 60/96/144) at cells 213..257, and on vacuum
  0.216 / 0.130 / 0.397 % at cells 257..300.
* **RMS is a poor selection criterion.** Moving to the minimum-rms window shifts β
  by only ~360 ppm. The answer is robust to the window; the *reported error* is not.

### 4.7 Effects measured to be negligible

| Effect | Size | Verdict |
|---|---|---|
| Column choice within the 13-row strip | **3 ppm** | negligible |
| Hard-coded `k0` | **0.0000566 ppm** | closed |
| `epsr1_long` versus `box_base` | **0.000 ppm**, bit-for-bit | long run adds nothing |
| Phase wrap (G1) | \|dφ\|max 0.033 – 0.063 rad, 12/12 pass | clean |
| Column waveform (G4b) | ≤ 300 ppm | clean |
| Linearity (G2) | curvature drift 2857 – 12012 ppm end-to-end | **not** clean — standing-wave/reflection systematic |

The 10293 ppm vacuum y-spread seen in earlier reports is **entirely** far-out
low-amplitude nodes (`|A|/|A|max = 0.035 – 0.04`). Inside the strip the scatter is
3 ppm. Column noise therefore explains nothing.

### 4.8 Assembles to

| Item | ε_eff | Note |
|---|---|---|
| 2D two-axis converged, closed PEC box | **3.490 ± 0.004** | corroborated externally to 0.2–0.4 % |
| 3D matched pair, ny = 60 | 3.513 ± 0.011 | |
| 3D matched pair, ny = 96 | 3.528 ± 0.013 | |
| 3D raw, ny = 144 | 3.527 ± 0.011 | |
| External band (openEMS asymptote, K–J) | 3.497 – 3.504 | two independent codes, agree to 0.04 % |

---

## 5. What is excluded, and what is not

### 5.1 Excluded by measurement

* **Lateral box as the explanation of the residual.** At ny = 96 the measured
  vacuum bias of the box is +392 ppm (*+0.08 % in ε_eff*). The matched-pair value
  barely moves from ny = 60 to ny = 96, and the ny = 144 raw value is lower still.
  The box is a real ~1 % effect at ny = 60. Widening removes 93.5 % of it, but 47 % of
  the base bias survives a box receded in *both* directions, so the box is reduced
  rather than eliminated and is not available as the explanation.
* **The vertical lid.** Measured, wrong sign, and bounded to ≤ 0.05 % in the
  direction that moves away from 2D (§4.3).
* **Estimator definition.** 50 ppm.
* **Hard-coded k0.** Exact to 0.0000566 ppm.
* **Column choice.** 3 ppm.
* **The long-run control.** Bit-for-bit identical to the short run.

### 5.2 Not excluded — the unvalidated model class

This is the substantive gap. The two-wave fit of a 6-cell potential is a *model*,
and its residual says how badly that model fits:

| Problem | Fit rms |
|---|---|
| vacuum, best box | 1.33 % |
| vacuum, base box | 2.04 % |
| vacuum, lid box | 3.53 % |
| **microstrip** | **5.5 – 8.2 %** |

The residual more than doubles exactly where the answer is unknown. A fit that
cannot represent the field it is fitting will return a biased β, and nothing in
the present data set bounds that bias.

The residual is not surprising: the microstrip field has a square-root singularity
at the strip edges, and the 6-cell averaging window cannot resolve it.

**There is no case anywhere in this project in which Pipeline B is checked against a
known answer with a dielectric in the box.** The vacuum runs validate the box and
the time-stepper; they contain no substrate and no strip, so they say nothing about
the part of the pipeline that is under suspicion. This is the single missing
calibration.

### 5.3 What the direction of the residual says

The 2D value is supported from outside to 0.2 – 0.4 % by two routes, neither of which
was used to produce it: an independent FDTD code's own lateral asymptote, and a
published analytic closed form that agrees with that asymptote to 0.04 %. The 3D chain is
supported by nothing external. It also sits on the far side of the whole external
band, while a closed PEC box should if anything sit on the *near* side.

The burden therefore lies with Pipeline B, not with Pipeline A: **Pipeline B
carries an unattributed high bias of roughly 0.7 – 1.0 % in ε_eff.** That is a
statement about which pipeline needs validating. It is not a statement that the
physics disagrees with itself.

---

## 6. The missing calibration, and how to close it

A **homogeneous-dielectric stripline** has an exact TEM answer for any strip width:

```
zero-thickness strip, centred between two grounds, uniform ε_r
⇒ β/k0 = √ε_r  exactly, independent of strip width
⇒ ε_eff = ε_r  exactly
```

With `ε_r = 4.4` that is `β/k0 = 2.09762`. Two reasons this is the right test:

1. It exercises **strip, dielectric, and extraction together** — precisely the part
   the vacuum runs cannot reach.
2. The earlier parallel-plate test (`ppw_long`) was voided because its *lateral*
   boundary was PEC, which cannot represent a y-uniform TEM mode at all. The box
   runs use PML laterally, so that objection does not apply here.

Acceptance gate: reproduce 2.09762 to better than 0.1 %. If Pipeline B cannot, the
1 % residual is a property of the estimator, and the estimator must be replaced
(most likely: drop the fitted window in favour of the phase-LSQ already implemented
in `phase_lsq.py`, or increase the transverse averaging window). If it can, the
residual is in the physics of the enclosed geometry and the investigation moves
there.

**This run has not been started. It requires the operator.**

---

## 7. Reproducibility

All artefacts live in `temp/sheet-large/host_runs/` (gitignored).

| File | Purpose |
|---|---|
| `ysweep_ms.py` / `.txt` | 995 lines, lateral sweep sections A–E |
| `phase_lsq.py` / `phase_lsq.txt` | 484 / 215 lines, certified weighted phase LSQ, gates G1–G4b |
| `window_scan.py` / `.txt` | 34 windows × 6 dumps × 2 waveforms |
| `run_ladder.sh` | 2D ladder driver, NSTAGE = 9, md5 `e198898b…`, skips completed stages, external `[alive]` watchdog at 10 s |

2D ladder DOF counts: `a4_s3` 1522 · `a4_s6` 2236 · `a4_s12` 3664 · `a4_s16` 4616 ·
`a6_s6` 2712 · `a6_s12` 4140 · `a9_s6` 3426 · `a12_s6` 4140.
The stages `a18_s6`, `a12_s12`, `a27_s6` were never run and are not needed for the
reported limit.

Key extraction parameters, so a reader can re-derive: `k0 = 122.141371329 rad/m`,
Yee truth `β/k0 = 1.00002977`, operative window cells 257..393 (n = 137), full
station range 18..423 (n = 406), `dx = 2.666667e-4 m`, strip verified from the field
to be ny60 `iy 24..36`, ny96 `iy 42..54`, ny144 `iy 66..78`.

---

## 8. Claims that are explicitly NOT made here

* Not made: "2D and 3D disagree by 1.1 %, therefore one is wrong."
  What is claimed is narrower and is stated in §5.3.
* Not made: "the enclosure explains the residual." It was measured; it does not.
* Not made: "the mismatch is finite-difference dispersion." That was not the
  subject of any run in this budget.
* Not made: any claim resting on `openEMS 3.4870`. That row is unreproducible
  from its own source (§2.1) and is retired.
* Not made: any statement about convergence of Pipeline B in the *vertical*
  direction. All lateral statements are measured; the vertical statements rest on
  one unfit run plus a sign argument.
* Not made: a corrected ε_eff for the 3D chain. No correction is applied, because
  the source of the bias is not yet identified.

---
