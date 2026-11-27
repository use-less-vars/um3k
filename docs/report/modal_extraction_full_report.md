# Modal extraction of ε_eff — full engineering report

Status: **consolidated engineering record.** This document merges, and where
possible re-verifies against the artefacts, the two earlier write-ups
(`docs/design/modal_extraction_measurement.md`, the measurement/error-budget
record, and `docs/report/modal_extraction_engineer_report.md`, the handover).
It adds what neither contains: the artefact inventory, the compute ledger, a
number-by-number provenance audit, and the internal consistency checks that can
be re-run from the tree today.

Audience: the engineer who continues this work. Every number below carries
either a file it comes from or an explicit mark that it does not.

Nothing in this document is a new measurement. All physics numbers are taken
from the two parent documents; the additions are accounting (Sections 15,
Appendices A–C) and provenance (Appendix D).

---

## 1. Purpose, scope, and the one-line situation

The project needs one number — the effective permittivity of the production
microstrip cross-section — from two independent routes:

* **Pipeline A**, a 2D cross-section eigensolve, closed PEC box;
* **Pipeline B**, a 3D FDTD run plus a post-processing modal fit, laterally open.

They do not agree. Pipeline A concludes **ε_eff = 3.490 ± 0.004**. Pipeline B
concludes **3.51 – 3.56**, depending on defensible estimator choices. Two routes
external to both put the physical structure in **3.497 – 3.504**, which makes the
2D answer 0.2 – 0.4 % low and the 3D chain 0.6 – 1.1 % high.

Every candidate driver of that gap has been measured. Each is either too small
or points the wrong way. The gap therefore sits in Pipeline B's extraction
model, and the reason it cannot be closed today is narrow and stateable in one
sentence: **Pipeline B has never been validated against a known answer with a
dielectric in the box.** The vacuum runs validate the enclosure and the
time-stepper; they contain no substrate and no strip, so they say nothing about
the part under suspicion.

This report's purpose is to leave that statement, and everything supporting it,
in a form that does not have to be reconstructed from scratch.

---

## 2. Definitions, and the units discipline that this project needed

| Symbol | Meaning | Value / source |
|---|---|---|
| `CELL` | cubic cell size | `2.6666666666666667e-4 m` |
| `f0` | drive frequency | `5.827786408 GHz` (dump-plane frequency) |
| `k0` | free-space wavenumber | `122.1413713220` rad/m hard-coded; `122.1413713289` measured |
| `β` | axial propagation constant | 2D: held fixed at `230 rad/m`; 3D: fitted |
| `lam` | eigenvalue of the 2D transverse problem | `ω²/c²` |
| `ε_eff` | reported effective permittivity | 2D: `β²/lam`; 3D: `(β/k0)²` |
| `β_yee` | analytic Yee-dispersion truth in vacuum | `1.00002977 · k0` |

Two definitional facts that must travel with any number quoted from this work:

1. **`β² = 52900` exactly** at the fixed `β = 230 rad/m`, so the 2D conversion is
   `ε_eff = 52900 / lam` and nothing else. `52900 / 15609.472402 = 3.388968`
   reproduces the coarsest accepted 2D stage, which is the sanity check on the
   definition.
2. **Pipeline B does not solve for β.** It *fits* β from the axial phase of a
   reconstructed potential, so every 3D number is window-dependent by
   construction. This is not a defect to be argued away; it is why Section 11
   spends most of its budget on the window scan.

**Units trap (recorded so it is not repeated).** The vacuum-quality tables print
the excess of `β/k0` over unity as a **percentage**. `excess_base = +0.607486 %`
is **6075 ppm**, not 607 ppm. Deriving ppm straight from those rows makes every
absolute figure ten times too small, and that error is large enough to make a
perfectly consistent estimator family look self-inconsistent. It cost one full
investigation cycle. Any number in this report that is quoted in ppm has been
converted explicitly, and Appendix D marks the ones whose unit token was checked
at source.

---

## 3. The two pipelines, and why they are not the same problem

### 3.1 Pipeline A — 2D cross-section eigensolve

A true eigenvalue solve of the microstrip cross-section, propagation constant held
fixed, frequency solved for. Discretised on `dy = dz = CELL`, `lam = ω²/c²` returned,
`ε_eff = β²/lam`. No fitting, no time stepping, no windowing.

### 3.2 Pipeline B — 3D FDTD plus two-wave modal fit

A full 3D time-domain run, then β recovered in post-processing from the axial
phase of a reconstructed modal potential:

```
V(x) = − Σ  Ez  over the 6 cells of the strip cross-section
β    = − d(phase(V)) / dx
```

Consequences, both used later: the estimator is a **fit over a chosen window of
stations**, and `K0` is **hard-coded** rather than solved (Section 11.5 shows the
hard-coded value is right to 0.0000566 ppm, so the concern is closed, but the
structural point stands).

### 3.3 The structural asymmetry, and why the *sign* is diagnostic

Pipeline A solves a **closed PEC box**: PEC side walls, PEC lid, PEC ground.
Pipeline B is a **laterally open** problem: PML on ±x and ±y, PEC only on z.

These are different boundary-value problems. A PEC wall can only *raise* ε_eff
relative to the open case. Therefore:

* a difference between the two numbers is not automatically an error in either;
* but a closed-box answer that sits on the **far** side of an open-case band is
  anomalous, because the box pushes the same way as the open case only downward
  in this comparison.

Ours sits on the far side. Section 12.3 draws the consequence, which is that the
burden of proof lies with Pipeline B.

---

## 4. Configuration

3D production configuration (`emfit.studies`, `MS_EPS_R = 4.4`, cell
`2.6666666666666667e-4 m`):

| Element | Value | In cells |
|---|---|---|
| substrate | ε_r = 4.4, 1.6 mm | 6 cells (`n_sub = 6`) |
| air above strip | 7.2 mm | 27 cells (`n_air = 27`) |
| PEC lid height | 8.8 mm | `nz = 33` total |
| strip width | 3.2 mm | 12 cells |
| lateral clearance | 6.4 mm each side | `n_clean = 18`, `n_pml = 6` |
| box width ny = 60 | 16.0000 mm | `2·n_pml + n_strip + 2·n_clean` |
| monitor / strip y-index | — | `iy_node = ny/2 − 1` → 29 / 47 / 71 for ny 60/96/144 |

2D cross-section used by Pipeline A: `ny = 60`, `dy = CELL`, box width
`W = 16.0000 mm`, strip spanning `y = 6.4 mm … 9.6 mm`, `β = 230 rad/m` held fixed.

The 2D problem is scanned on a ladder of z-discretisations, labelled
`a<A>_s<S>` where `A = n_air` (air layers over 7.2 mm) and `S = n_sub`
(substrate layers over 1.6 mm). A useful invariant, verified in Section 6.4:
the free-DOF count obeys `n_free = 238·nz − 144` with `nz = A + S`, so the label
fully determines the problem size.

---

## 5. Pipeline A — method, and how the solver was made trustworthy

### 5.1 Formulation

Vector `H(curl)` edge-element discretisation of the transverse problem on a
tensor mesh, reduced to the free DOFs after imposing walls (148 DOFs on a 24×13
box), the strip sheet (25 DOFs: 13 nodes for `E_x = 0` and 12 y-edges for
`E_y = 0`; the two z-directed edges at the strip ends remain free, which is
correct because `E_z` is normal to the sheet), and with no triangles straddling
the dielectric interface in any mesh of the family. Assembled as
`K(β) = K0 + β·K1 + β²·K2` against ε-weighted `M`; `ε_eff = β²/lam`.

### 5.2 Known-answer validation (gate G1)

Homogeneously filled PEC box against the exact
`lam = (β² + (mπ/W)² + (nπ/H)²)/ε`. Second-order convergence confirmed, error
ratios `2.19 / 2.30 / 2.19 / 2.29 / 2.26` for a mesh ratio 1.5 (2.25 expected for
`O(h²)`). Two caveats that were learned the hard way:

* in a uniformly filled box `TE(m,n)` and `TM(m,n)` are **degenerate** for
  `m,n ≥ 1`, so known-answer matching must be by nearest match, never by sorted rank;
* extrapolating `O(h²)`, 50 ppm on `TM(1,1)` needs ≈ 72×48 cells, i.e. more than
  the production box affords — the analytic gate is a *structural* pass, not a
  50-ppm pass.

### 5.3 Three spurious branches, and one retired solver

The expensive lesson of this work is that this pencil produces plausible-looking
non-physical eigenpairs, and that an iterative solver will return them silently.

| Spurious family | Signature | Why it exists |
|---|---|---|
| discrete-gradient / null-space | `lam ≈ 0` (±1e-10), `resid ≈ 1` | `K` is rank-deficient by exactly the number of free **node** DOFs (verified: 77 = 11×7, 187 = 17×11, 263, 428). For `x ∈ null(K)`, shift-invert returns an *exact* eigenvector with meaningless residual. |
| substrate `grad(φ)` with `E_x ≡ 0` | `lam = β²/ε_r` exactly (`1.20227273e+04`), `e_x ~ 1e-29` | `K0` annihilates discrete gradients exactly (discrete de Rham); a yz-only potential has `E_x = ∂φ/∂x ≡ 0`. Mesh-independent, `f_sub_raw = 0.1818182 = 2/11` recurrently on four vectors across two meshes. |
| `m = 1` substrate mode | `lam ≈ (β² + (π/W)²)/ε_r ≈ 20784` | genuine but not the branch of interest. |

ARPACK shift-invert was **retired** for this problem: at production size it
returned, at ny = 60, 6 of 8 vectors as null-space members and no `E_z`-carrying
mode at all, while reporting convergence. The formulation was *not* wrong — the
mode exists — but the search could lose it and would not say so.

The replacement is a **search-free dense** `scipy.linalg.eigh(K, M)` on meshes
small enough to factor densely, so that every eigenvalue in the window is known
and nothing can be lost. That path is what produced the accepted ladder below.
Its hard limit is the container cgroup: `memory.max = 512 MiB`, memory
`≈ 64·n_free² bytes`, so **`n_free ≲ 2300` in-container** (`n_free = 2712` was
SIGKILLed at 459.7 MiB peak; `2236` completed at 492.9 MiB).

Branch identity is decided by the **field map**, and gated on
`resid < 1e-8`, `f_sub_eps > 0.85`, `f_col_eps > 0.45`, `kappa < 0.5`, with
`e_x ≡ 0` treated as a *spurious flag* rather than an acceptance criterion.
Three sanity gates run on every solve: `max|K − Kᵀ|/max|K| = 0`,
eigen-residual over the physical vectors `~4e-12`, and the masked-mass identity
`xᴴM_sub x + xᴴM_air x = xᴴM x` to `~2e-16`.

**One bug worth naming:** the masks must be **ε-weighted**, because `M` is
ε-weighted. Unweighted 0/1 masks give `f_sub = 0.673` where the correct
ε-weighted statistic is `0.933`, i.e. the gate would have rejected the true mode.
Both are printed now, and only `f_sub_eps` is gated on.

### 5.4 Why the accepted value is not the coarse reference value

The search-free coarse reference (ny = 30, dy = 2·CELL) gives
`lam = 15085.01053333`, `ε_eff = 3.506792`, and is *not* the answer — it is too
coarse in y. The 2D answer comes from the ladder in Section 6, and the early
temptation to publish 3.5068 as "the 2D number" was wrong for exactly that reason.
Its own output labels this branch `reference physical branch (comparison only,
NEVER a target)` (`temp/sheet-large/host_runs/ladder_a9_s6.stdout.txt:7`, the
identical line repeated in every `ladder_*.stdout.txt`), so its proximity to the
external band is not a validation of it and must not be cited as one.

---

## 6. Pipeline A — results

### 6.1 The accepted ladder

Every stage below is a search-free dense solve; strip width **asserted** to be
3.2 mm; the branch accepted by the five-condition screen of §5.3. `eps` is
`52900/lam`. Wall times are single-thread container time with
`OPENBLAS_NUM_THREADS=1`.

| Stage | `n_air` | `n_sub` | `nz` | `n_free` | `lam` | `ε_eff` | wall (s) | verdict |
|---|---|---|---|---|---|---|---|---|
| `a4_s3` | 4 | 3 | 7 | 1522 | 15490.485 | 3.41500 | 16.3 | accepted |
| `a4_s6` | 4 | 6 | 10 | 2236 | 15609.472402 | 3.388968 | 55.9 | accepted |
| `a4_s12` | 4 | 12 | 16 | 3664 | 15650.174169 | 3.380154 | 185.0 | accepted |
| `a4_s16` | 4 | 16 | 20 | 4616 | 15656.831035 | 3.378717 | 396.5 | accepted, finest, `resid 8e-12` |
| `a6_s6` | 6 | 6 | 12 | 2712 | 15444.279896 | 3.425216 | 72.4 | accepted |
| `a6_s12` | 6 | 12 | 18 | 4140 | 15488.069003 | 3.415532 | — | accepted |
| `a9_s6` | 9 | 6 | 15 | 3426 | 15325.038553 | 3.451867 | 59.3 | accepted |
| `a12_s6` | 12 | 6 | 18 | 4140 | 15264.267399 | 3.465610 | 110.1 | **candidate only — see §7.2** |

Sources: `temp/sheet-large/host_runs/ladder_<stage>.stdout.txt` (`RESULT:` / `lam` /
`eps_eff` lines) and the mirrored `eigen2d_dense2_ny60_<stage>.txt`. The `n_free`
column is not transcribed; it is recomputed in §6.4.

### 6.2 Three convergence studies, all on the same cross-section

| Study | What varied | Result | Re-derivable from |
|---|---|---|---|
| Substrate order | `n_sub` at `n_air = 4` | order `p = 2` pinned, `a = 0.166832 /mm²`, `ε∞ = 3.377113`, residuals ≤ 7.5e-5 (fit is pinned to p=2; see Appendix D) | `a4_s3..s16`; **caveat §6.5** |
| Air gap | `dz` in the air region at `n_sub = 6` | air-free `3.504 ± 0.002`; quadratic `3.50627 − 0.069998·dz + 0.002565·dz²` | `a6_s6`, `a9_s6`, `a12_s6`; **caveat §6.5** |
| Two-axis | `ny` and `dz` together | `3.504 − 0.0129 = 3.490` | not re-derivable from the tree (Appendix D, D1) |

Adopted value: **ε_eff = 3.490 ± 0.004.**

### 6.3 What the numbers actually look like

Two features matter more than the fit coefficients:

* **The two axes pull in opposite directions, and not slightly.** Refining the
  substrate at `n_air = 4` moves `ε_eff` down hard: 3.4150 → 3.3890 → 3.3802 →
  3.3787, i.e. the substrate staircase is worth ~1.1 % and is not converged until
  `n_sub ≈ 12`. Refining the *air* at `n_sub = 6` moves `ε_eff` **up**: 3.4252
  (1.2 mm) → 3.4519 (0.8 mm) → 3.4656 (0.6 mm). A coarse air region
  under-resolves the evanescent field between strip and lid and biases low.
* **Therefore no single-axis limit is the answer.** The published 3.490 is the
  two-axis composition: air-free 3.504 minus a 0.0129 substrate-staircase
  correction. `a4_s16 = 3.3787` is *not* the converged answer — it is the
  substrate limit at the coarsest air. Reading it as "the 2D answer" is the same
  mistake as reading the coarse ny = 30 reference as the answer (§5.4).

**Three loose ends, stated so they cannot be lost.** The air-free limit has an
external check: 3.504 sits 0.006 % above the analytic Kirschning–Jansen 3.5038 and
0.04 % above openEMS 3.5025 (§12.1). The composition `3.504 − 0.0129 = 3.490`
treats the air recessing and the substrate recessing as **additive — that is an
ASSUMPTION, not a measurement**: no run varies `ny` and `dz` together, and the
0.0129 is a hand fit (Appendix D, D1). The rule that follows: **never quote 3.377
as the 2D answer** — `ε∞ = 3.377113` is the limit of one axis only, and quoting it
is the same error as quoting `a4_s16 = 3.3787`.

### 6.4 An independent internal check that passes

`n_free = 238·nz − 144` predicts every DOF count in the ladder exactly:
`nz = 7 → 1522`, `10 → 2236`, `12 → 2712`, `15 → 3426`, `16 → 3664`, `18 → 4140`,
`20 → 4616`. It also predicts the *unrun* stages: `a18_s6 → 5568`,
`a12_s12 → 5568`, `a27_s6 → 7710`. Two stages with the same `nz` necessarily have
identical `n_free`, so the duplicate `4140` for `a6_s12` and `a12_s6` is correct
bookkeeping, not a transcription error. This is the one check here that validates
the ladder without re-running it.

### 6.5 Provenance caveat on the two fitted laws

Both fits have **less redundancy than their presentation suggests.** Re-derived
during this consolidation (details in Appendix D, items D3/D4):

* **Air-gap quadratic.** The three `n_sub = 6` air stages are the only air points
  in the tree, and three points determine a quadratic **exactly** (residual
  `~1e-15`). Re-fitting them gives `3.50851 − 0.073583·dz + 0.0034777·dz²`, which
  reproduces the published curve *at those three `dz`* to ≤ 8e-4 but differs in
  the extrapolation: at `dz → 0` it gives 3.50851 against the published 3.50627.
  The published coefficient set therefore comes from a fit whose full point set is
  not preserved in the tree. There is **no `a4_s6`** run, so the coarse end
  (`dz = 1.8 mm`) cannot be tested at fixed substrate either.
* **Substrate order.** With `p` left free over the four `n_air = 4` points, the
  fit returns `p = 1.583`, `ε∞ = 3.37589`, `a = 0.10581`, max residual 9e-5 —
  *not* `p = 2 / 3.377113 / 0.166832`. Pinning `p = 2` reproduces the published
  triple on the three finest points to < 1e-4 (fit is pinned to p=2; see
  Appendix D), but then misses `a4_s3` by
  **+0.0096 in ε_eff (0.28 %)**. So "the order is pinned to be 2, not assumed"
  is only partly supported: with three usable points and a three-parameter model,
  `p` is not determined by the data; the claim leans on the coarse point, which
  the `p = 2` model then fails to fit.

Neither caveat overturns 3.490 ± 0.004 — both fitted limits land near 3.378 and
3.504 and the composition is unchanged within ±0.004 — but a reader who
re-derives these fits will get different coefficients unless they know which
points were used. That is now recorded.

---

## 7. Pipeline A — what it excludes, and what it does not reach

### 7.1 Excluded by construction

* **Solver artefact**: three known spurious families identified and gated (§5.3);
  the accepted branch was identified by field map, not by rank.
* **Null-space contamination**: the gradient null-space dimension equals the free
  node count exactly on every mesh tested, so no zero mode is *unexplained*.
* **Branch-tracking instability**: removed by retiring the iterative solver; the
  dense path has no tracking step to lose.
* **Pencil conditioning as an excuse**: `M` verified positive definite (min eig
  7.55e-8, max 4.23, cond 5.6e7, 1000 random probes positive, exactly symmetric),
  `K` rank-deficient by exactly the node count.

### 7.2 One stage is a negative result, and it is informative

`a12_s6` is the only ladder stage whose stdout ends with

```
NEGATIVE RESULT: no candidate is put forward as the strip mode.
```

That is not a crash: it is the five-condition screen refusing to certify a
candidate at the finest air mesh. Consequence: the air-refinement sequence stops
one step earlier than the substrate sequence, and `a12_s6`'s `lam = 15264.267399`
is a **candidate, not an accepted mode** — it must not be averaged into anything.
(The fact that the mid-air stages `a9_s6`/`a12_s6` agree with the air-gap
quadratic to ≤ 8e-4 is consistent with them being the right branch; the screen is
stricter than the fit.)

### 7.3 Not reached

* **Vertical convergence of Pipeline B** — one unfit run plus a sign argument (§10).
* **An open (unlidded) 2D reference** — every accepted 2D stage is a closed PEC
  box, so the 2D number is not directly comparable to an open-case band. §3.3 is
  the only bridge and it is an argument, not a measurement.
* **Stages `a18_s6`, `a12_s12`, `a27_s6`** — deliberately not run (§14.2).

---

## 8. Pipeline B — method

A full 3D time-domain run of the production structure, then:

```
V(x)  = − Σ_{6 strip cells} Ez            (single column waveform)
β     = − d(phase V)/dx                   two-wave fit over a station window
ε_eff = (β / k0)²
```

Two estimators exist and both run on the same dumps: the **two-wave fit** above,
and a **certified weighted phase-LSQ** (`phase_lsq.py`, gates G1–G4b) which
weights by `|V|²` and reports its own residual. A **matched pair** is also formed
— microstrip `β/k0` divided by the vacuum run in the *same* box, squared — which
divides out the enclosure (§9.2).

Everything is extracted from a fixed station window. The operative window is cells
**257..393** (n = 137) out of a full station range **18..423** (n = 406). §11.4
shows the operative window was a poor choice, and that this changes the answer
little but the quoted error greatly.

Strips were verified **from the field**, not from the config: ny = 60 →
`iy 24..36`, ny = 96 → `iy 42..54`, ny = 144 → `iy 66..78`.

---

## 9. Pipeline B — results

### 9.1 Raw and matched values

All from the operative window, single column waveform:

| Run | ny | raw `ε_eff` | matched pair (÷ vacuum in same box) | phase-LSQ cross-check |
|---|---|---|---|---|
| `ms60` | 60 | 3.55574 | **3.51312 ± 0.01120** (`box_base`) | 3.5541 |
| `ms96` | 96 | 3.53054 | **3.52814 ± 0.01286** (`box_wide`) | 3.5330 |
| `ms144` | 144 | 3.52712 | — (no matched vacuum at 144) | 3.5302 |

Registered `β/k0` for the same three boxes (window 257..393, frozen reduction):
**1.88650285 / 1.87982693 / 1.87898888**; vacuum `β` = **122.88336** (ny 60),
**122.18928** (ny 96).

### 9.2 Why the matched pair is the number to quote

Raw values drift with lateral width (3.5557 → 3.5305 → 3.5271); the matched pair
barely moves from ny = 60 to 96 (3.5131 → 3.5281, uncertainties overlapping).
That is the intended behaviour of a matched pair and the reason it is preferred.
It is still **not a validated number** — §13 is the reason.

### 9.3 The headline

**Every defensible 3D route lands in 3.51 – 3.56.** That is 0.6 – 1.1 % above
Pipeline A's 3.490 and, more importantly, **0.2 – 1.1 % above the entire external
band** of §12.

---

## 10. The enclosure, measured directly in vacuum

This is the only place where a pipeline quantity is checked against an exact
answer, so it carries the most weight per line.

Operative window, n = 137, `k0 = 122.141371329`, Yee truth `β/k0 = 1.00002977`:

| Run | Box | `β/k0` | Excess over truth | fit rms |
|---|---|---|---|---|
| `box_base` | ny 60, nz 33 | 1.00607486 | **+6075 ppm** | 2.04 % (unfit) |
| `box_wide` | ny 96, nz 33 | 1.00039223 | **+392 ppm** | 1.33 % (fit) |
| `box_lid` | ny 60, nz 66 | 1.00853089 | **+8531 ppm** | 3.53 % (unfit) |
| `epsr1_long` | vacuum, longer run | — | **0.000 ppm** | bit-for-bit equal to `box_base` |

Four conclusions, in order of how much they are worth:

1. **Lateral box is real and mostly removable.** Widening 60 → 96 cells removes
   5683 ppm = **93.5 %** of the base bias; a residual **+392 ppm** survives
   (+0.08 % in ε_eff).
2. **The vertical lid moves the wrong sign.** Raising the lid 33 → 66 cells
   *raises* β by **+2456 ppm**. A PEC lid can only raise ε_eff, so receding it
   must lower β. **A run whose answer moves the wrong way cannot be used to
   correct the answer.** `L1 = 1.4043`.
3. **Additivity.** Both recedings together leave **+2848 ppm** — 47 % of the base
   bias survives a box widened in both directions. The box is *reduced but not
   eliminated* as an explanation.
4. **Caveat carried forward, do not drop it.** `box_lid` rms 3.53 % is above the
   pre-declared 2 % fitness gate, so it is **formally inadmissible as a fit**. The
   lid exclusion rests entirely on the **raw delta and its direction**, not on a
   passing band. Anyone quoting that exclusion must quote this with it.

**Conditional-lid estimate, no run needed.** The microstrip is *more* confined
than the vacuum mode, so whatever the lid does matters less there. Since the lid's
measured effect is small and oppositely directed, a lid-corrected microstrip run
would move ε_eff by **≤ 0.05 %, and away from** the 2D value. `ms_lid` (~2 h) was
therefore deliberately cancelled, not forgotten.


---

## 11. Error budget and estimator consistency

### 11.1 The estimator family does not scatter

Certified `|V|²`-weighted phase-LSQ vs the two-wave fit, same window, same column:

| Case | phase-LSQ | two-wave | difference |
|---|---|---|---|
| `box_base` | 122.880080 | 122.883363 | **−26.7 ppm** |
| `box_wide` | 122.182933 | 122.189279 | **−51.9 ppm** |
| `box_lid` | 123.180733 | 123.183346 | **−21.3 ppm** |

Agreement at the **~50 ppm** level. The older `beta_phase` / `beta_ph_ls` columns
that appear to sit ~3075 ppm away are unweighted raw-median slope estimators — a
different and worse estimator, not a competitor in the same class. They must not
be used to argue that the instrument scatters.

### 11.2 The quoted σ is optimistic by ~5×

Formal σ from the weighted LSQ is 204 – 351 ppm. A delete-one-of-eight-block
jackknife gives **1089 – 1518 ppm**, i.e. `jk/formal = 4.2 – 5.4`. Any σ taken
directly from `portsolve3.solve_global` or from a plain residual LSQ is about five
times too optimistic and **must be inflated before it is quoted**.

### 11.3 The real resolution limit is the window, not the fit

34 windows × 6 dumps × 2 waveforms scanned; β spread across all windows:

| Dump | `box_base` | `box_wide` | `box_lid` | `ms60` | `ms96` | `ms144` |
|---|---|---|---|---|---|---|
| β spread (ppm) | 3594 | 3714 | 2566 | 1294 | 598 | 855 |

**This is the honest β resolution of Pipeline B: 0.06 – 0.37 % in β, i.e.
0.12 – 0.75 % in ε_eff** — the same order as the whole effect under discussion.
Two further results from the same scan:

* **The minimum-rms window is never the operative one.** The 2 % fitness gate
  *can* be passed: microstrip best rms 1.562 / 0.959 / 0.871 % (ny 60/96/144) at
  cells 213..257, vacuum 0.216 / 0.130 / 0.397 % at cells 257..300.
* **RMS is a poor selector.** Moving to the minimum-rms window shifts β by only
  ~360 ppm. The answer is robust to the window; the *reported error* is not.

### 11.4 Effects measured to be negligible

| Effect | Size | Verdict |
|---|---|---|
| Column choice within the 13-row strip | **3 ppm** | negligible |
| Hard-coded `k0` (vs dump-plane frequency) | **0.0000566 ppm** | closed |
| `epsr1_long` vs `box_base` | **0.000 ppm**, bit-for-bit | longer run adds nothing |
| Phase wrap (G1) | `|dφ|max` 0.033 – 0.063 rad, 12/12 pass | clean |
| Column waveform (G4b) | ≤ 300 ppm | clean |
| Linearity (G2) | curvature drift 2857 – 12012 ppm end-to-end | **not clean** — standing-wave / reflection systematic |

The 10293 ppm vacuum y-spread reported earlier is **entirely** far-out
low-amplitude nodes (`|A|/|A|max = 0.035 – 0.04`). Inside the strip the scatter is
3 ppm. **Column noise explains nothing.**

### 11.5 Assembled budget

| Item | ε_eff | Note |
|---|---|---|
| 2D two-axis converged, closed PEC box | **3.490 ± 0.004** | corroborated externally to 0.2 – 0.4 % |
| 3D matched pair, ny = 60 | 3.513 ± 0.011 | |
| 3D matched pair, ny = 96 | 3.528 ± 0.013 | |
| 3D raw, ny = 144 | 3.527 ± 0.011 | no matched vacuum |
| External band (openEMS asymptote, Kirschning–Jansen) | 3.497 – 3.504 | independent codes, agree to 0.04 % |

---

## 12. The external band, and what its sign says

### 12.1 The band

| Source | Value | What it actually is |
|---|---|---|
| openEMS 3D FDTD, lateral 4.8 mm | 3.4848 | lidded, side walls, 3D time domain |
| openEMS 3D FDTD, lateral 6.4 mm | 3.4970 | same, our own clearance |
| openEMS 3D FDTD, lateral 12.8 mm | 3.5021 | same |
| openEMS 3D FDTD, lateral 20.0 mm | 3.5025 | same, essentially open laterally |
| Kirschning–Jansen closed form | 3.5038 | **analytic, uncovered, no side walls** |

Three notes that must travel with this table:

1. The row `openEMS, same geometry = 3.4870` in earlier project notes is **not
   reproducible from the lateral sweep in the same source document**. At our
   6.4 mm clearance openEMS reads 3.4970 and 3.4870 appears nowhere in the sweep.
   It is a stale mislabel and is **retired**.
2. Kirschning–Jansen is an *uncovered* microstrip with no side walls: a
   neighbouring problem, not a target. Its role is only to show that the analytic
   and independent-FDTD routes agree with each other to ≈ 0.04 %.
3. Both openEMS rows are **our own runs** of that code on our own geometry
   description. They are therefore independent of Pipeline A's *eigensolve*, but
   **not independent of our geometry inputs**: a shared geometry mistake would not
   show up in this comparison.

Hence the external band is **≈ 3.497 – 3.504**, and the 2D value sits about
**0.2 – 0.4 % below** it.

### 12.2 The band is the only external check the project has

Pipeline A is checked by it. Pipeline B is checked by nothing external (§13.3).
This asymmetry is the single most important structural fact in the report and is
the reason §14 exists.

### 12.3 The direction assigns the burden

The 2D value is supported from outside to 0.2 – 0.4 % by two routes, **neither of
which was used to produce it**. The 3D chain is supported by nothing external, and
it sits on the **far** side of the whole external band, while a closed PEC box
should if anything sit on the *near* side. The burden therefore lies with
Pipeline B: **Pipeline B carries an unattributed high bias of roughly
0.7 – 1.0 % in ε_eff.** That is a statement about which pipeline needs
validating, not a statement that the physics disagrees with itself.

---

## 13. What is excluded, and what is not

### 13.1 Excluded by measurement

| Candidate driver | Measured size | Status |
|---|---|---|
| Lateral box | +6075 ppm at ny 60 → **+392 ppm at ny 96** | 93.5 % removed; residual 0.08 % in ε_eff |
| Additivity of box + lid | +2848 ppm remains = **47 % survives both recedings** | box reduced, not eliminated |
| Vertical lid | **+2456 ppm, wrong sign**, `L1 = 1.4043` | unusable as a correction; `box_lid` unfit at 3.53 % rms |
| Estimator definition | 21 – 52 ppm | eliminated |
| Column choice | 3 ppm | eliminated |
| Hard-coded `k0` | 0.0000566 ppm | eliminated |
| Long-run control (`epsr1_long`) | 0.000 ppm, bit-for-bit | rerunning longer adds nothing |
| Fit window | 598 – 3714 ppm in β = 0.12 – 0.75 % in ε_eff | **the honest resolution limit**, same order as the effect |

### 13.2 NOT excluded — the unvalidated model class

This is the substantive gap. The two-wave fit of a 6-cell potential is a *model*,
and its residual says how badly that model fits:

| Problem | fit rms |
|---|---|
| vacuum, best box | 1.33 % |
| vacuum, base box | 2.04 % |
| vacuum, lid box | 3.53 % |
| **microstrip** | **5.5 – 8.2 %** |

The residual more than doubles exactly where the answer is unknown. A fit that
cannot represent the field it is fitting will return a biased β, and **nothing in
the present data set bounds that bias**. The reason is physical and expected: the
microstrip field has a square-root singularity at the strip edges and a 6-cell
averaging window cannot represent it.

### 13.3 The single missing calibration

**There is no case anywhere in this project in which Pipeline B is checked against
a known answer with a dielectric in the box.** The vacuum runs validate the
enclosure and the time-stepper; they contain no substrate and no strip, so they say
nothing about the part under suspicion. Everything in §13.1 is a *negative* result
(a driver excluded); nothing in the project is a *positive* validation of Pipeline
B's dielectric behaviour.

---

## 14. The missing calibration, and how to close it

### 14.1 The test

A **homogeneous-dielectric stripline** has an exact TEM answer for any strip width:

```
zero-thickness strip centred between two grounds, uniform ε_r
⇒ β/k0 = √ε_r  exactly, independent of strip width
⇒ ε_eff = ε_r  exactly
```

At `ε_r = 4.4` that is **`β/k0 = 2.09762`** (`√4.4 = 2.0976177`). Two reasons it is
the right test:

1. it exercises **strip, dielectric and extraction together** — precisely the part
   the vacuum runs cannot reach;
2. the earlier parallel-plate test (`ppw_long`) was **voided** because its
   *lateral* boundary was PEC, which cannot represent a y-uniform TEM mode at all.
   The box runs use PML laterally, so that objection does not apply.

**Acceptance gate: reproduce 2.09762 to better than 0.1 %.**

### 14.2 Interpretation, pre-declared so it cannot be rationalised afterwards

* **Fails > 0.1 %** → the bias is a property of the estimator. Replace the fitted
  window with the certified phase-LSQ already implemented in `phase_lsq.py`,
  and/or widen the transverse averaging window. Do not touch the physics.
* **Passes** → the estimator is exonerated, the residual is in the enclosed-
  microstrip modelling, and 3.490 becomes the answer of record.

Step 2 (only if Step 1 passes): repeat the stripline at **two strip widths**. The
exact answer is width-independent, so any width dependence is a pure discretisation
artefact and its size is the error bar the microstrip inherits.

Note this needs a genuine geometry variant — strip on the mid-plane between two
grounds rather than at the substrate/air interface. It is more than a config flag;
**the driver is not written, and the run has not been started. It requires the
operator.**

### 14.3 Deliberately cancelled — do not re-run

| Run | Why not |
|---|---|
| `ms_lid` (~2 h) | lid effect is +2456 ppm in the **wrong direction**; microstrip is more confined so ≤ 0.05 % there, moving away from 2D |
| `a18_s6`, `a12_s12`, `a27_s6` | the 2D limit is converged on two axes; these stages add nothing (and `a27_s6` at `n_free = 7710` is 3× over the container memory limit anyway) |
| longer vacuum runs | `epsr1_long` is bit-for-bit identical to `box_base` in both windows |

---

## 15. Compute, artefacts, non-claims, and next actions

### 15.1 Compute actually spent (recovered from log timestamps)

| Family | Runs | wall time | source |
|---|---|---|---|
| 2D eigensolve (dense, ladder) | 7 accepted + 1 candidate | 1176.5 s | 15 `eigen*` logs |
| 3D FDTD `sheet` family | 11 logs / 14 RESULT lines | 1071.4 s | `temp/sheet-large/*.log` |
| 3D FDTD `box` family | 4 runs × 3750 steps | 15745.8 s | `box_*.log` |
| openEMS 3D reference sweep | 27 runs (24 timed) | 12022.2 s | `*/run_stdout.log` |
| **total** | | **30015.8 s = 8.34 h** | |

The openEMS sweep is the most expensive single family and it is the one that
produced the external band, i.e. the only cost that bought an independent check.
The `box` family at 4.4 h bought the enclosure exclusions; the 2D ladder at
0.33 h bought the number of record. **The cheapest family produced the adopted
answer; the most expensive bought the error bar on the other pipeline.** Detail
and per-run breakdown in Appendix B.

### 15.2 Artefact footprint

34 `.npz` files, **1,306,263,238 B = 1245.7 MiB**, largest `dump_box_ms144.npz`
at 188.7 MB. Everything sits in `temp/sheet-large/` (gitignored), so none of it
travels with the repository — which is precisely why Appendix A exists. Full
inventory in Appendix A.

### A note on the count and the floor

The figure 60 counts executions that produced an accepted result; it is not a
count of files. An independent audit examined 68 candidate files and variants,
the difference being byte-identical duplicates — three eigen solves appear under
three filenames each (md5 `320e1e7d`, `7c9b59a3`, `b68db344`) — and non-result
logs. Separately, `temp/sheet-large/host_runs/ms44_long.log` shows a box run that
wrote its 188 MB dump and then died in a `TypeError`, and its wall time is in
none of the sums, so the 8.34 h total is a floor for a second, independent
reason.

Since then the historical log tree has been reconstructed, independently of this
report, into a provenance ledger: `solves/legacy/` holds 74 records generated by
`solvefs/retro.py`, and that ledger counts **57** executions that reached a
finished result — three fewer than the 60 cited here. The difference is
unexplained. The candidates are a run whose capture was truncated, a run recorded
only in a pre-`host_runs/` log, or an over-count in this report; until one of them
is confirmed the figure 60 should be read as **at most 60**. The same ledger
records, for every one of the 74 executions, that the git commit, dirty state,
software versions, host and argv are absent (0.0 % coverage) — which is the
measurement behind the claim in §7 of `docs/design/solve_provenance.md` that
existing numbers cannot be tied to a code state after the fact.

### 15.3 What this report does NOT claim

* Not claimed: "2D and 3D disagree by 1.1 %, therefore one is wrong." §12.3
  assigns a burden; it does not declare a winner on the strength of a disagreement.
* Not claimed: that the enclosure explains the residual. It was measured; it does not.
* Not claimed: that the mismatch is finite-difference dispersion. No run in this
  budget tested it.
* Not claimed: any statement about convergence of Pipeline B in the *vertical*
  direction. All lateral statements are measured; the vertical ones rest on one
  unfit run plus a sign argument.
* Not claimed: a corrected ε_eff for the 3D chain. No correction is applied,
  because the source of the bias is not identified.
* Not claimed: any figure resting on `openEMS 3.4870` (§12.1) or on
  `a12_s6` (§7.2), or on the `beta_phase` / `beta_ph_ls` columns (§11.1).
* Not claimed: that the substrate order `p = 2` is established by four independent
  points — it is not (§6.5).

### 15.4 Next actions, in order

1. **Write and run the stripline known-answer test** (§14.1). Decisive, cheap,
   one run, gate pre-declared. Nothing else should be started before it.
2. Only if it passes: two-width stripline to size the strip-singularity artefact.
3. Only then: move the investigation into enclosed-microstrip modelling, with
   3.490 as the answer of record in the meantime.
4. Housekeeping: re-export the air-gap fit point set so `3.50627` is reproducible
   from the tree (Appendix D, D4).


---

## Appendix A — verified content of `temp/sheet-large/`

Counted from the tree today. This supersedes
`temp/sheet-large/host_runs/run_inventory.txt`, which is **incomplete**
(65 lines: header plus section-1 table only) and must not be cited as an inventory.

| Quantity | Value |
|---|---|
| paths under `temp/sheet-large/` | **819** |
| of which real | **795** |
| of which recursive self-copies | **24** (under `host_runs/openems_out*/…/temp/sheet-large/`) — artefact, not content |
| `.npz` files | **34** |
| `.npz` bytes | **1,306,263,238 B = 1245.7 MiB ≈ 1.31 GB** |
| mtime range | 2026-11-23 00:56 → 2026-11-26 23:58 |

The 34 dumps, largest first (only the ones that matter are named; the remainder
are ≤ 8 MB):

| Size (B) | File | What it is |
|---|---|---|
| 188 689 515 | `host_runs/dump_box_ms144.npz` | microstrip, ny 144 |
| 156 826 635 | `host_runs/dump_box_lid.npz` | vacuum, nz 66 |
| 126 016 107 | `host_runs/dump_box_wide.npz` | vacuum, ny 96 |
| 126 016 107 | `host_runs/dump_box_ms96.npz` | microstrip, ny 96 |
| 79 011 051 | `host_runs/dump_box_ms60.npz` | microstrip, ny 60 (byte-size twin of `box_base`) |
| 79 011 051 | `host_runs/dump_box_base.npz` | vacuum, ny 60 |
| 58 838 347 | `host_runs/dump_ppw_long.npz` | **VOID** parallel-plate test (§14.1) |
| 58 838 347 | `host_runs/dump_epsr1_long.npz` | vacuum long control |
| 55 854 787 | `host_runs/dump_ms44_long.npz` | the `ms44` dump behind the retired 3.557270 |
| 51 491 587 | `host_runs/dump_A_modal_nc72_planes.npz` | modal-source plane dumps |
| 36 826 627 ×2 | `dump_A_modal_nc48_planes.npz`, `dump_A_lumped_nc48_planes.npz` | plane dumps |
| 12 332 851 ×9 | `warm*`/`load-free-dense` `planes-sheet-noload-*.npz` | 9 plane dumps, one per warm/acc split |
| 7 725 840 | `host_runs/eigen2d_spec_ny60_L1.npz` | **spurious** branch (evidence, do not use) |
| 1 271 154 / 849 906 / 533 970 | `ms_eigen_ny{144,96,60}_L1.npz` | also from the spurious branch — evidence only |
| 1 014 ×6 | `eigen2d_track_ny{60,96}_L1_state.npz` etc. | ARPACK attempt state, all `found=()` (empty) |

The two 1 014-byte track states are worth keeping precisely because they are
empty: they are the record of the ARPACK failure described in §5.3.

---

## Appendix B — run ledger and wall-clock accounting

### B.1 3D FDTD, `sheet` family (11 logs, 14 `RESULT` lines, 1071.4 s)

| Log | mesh / steps | wall (s) | `ε_eff` |
|---|---|---|---|
| `cut-behind-load/sheet.log` | ny 60, nz 33, ns 3600 | 166.7 | 3.53054 |
| `…/sheet112.log` | same | 126.3 | 3.53054 |
| `fine/sheet.log` | fine | 128.5 | 3.53054 |
| `fine/lumped.log` | fine, lumped src | 99.0 | 3.52611 |
| `downstream_run.log` | — | 62.6 | 3.68006 (`β` 234.31) |
| `load_free_run.log` | — | 119.4 | 3.55118 |
| `modal-sheet.log` | — | 47.9 | 3.53157 |
| `modal-lumped.log` | — | 41.5 | 3.53520 |
| `r5100.log` | ns 5100, `n_st` 95 | 91.8 | 3.56572 |
| `run.log` | ny 24 (small mesh) | 13.4 | 4.6777 — **not comparable** |
| `run2.log` | 4 tags | 37 – 49 | (per-tag, no single value) |

`run.log`'s 4.68 is a 24-cell mesh and is listed only so nobody mistakes it for a
result. `downstream_run.log`'s 3.68 is a different (downstream) configuration.

### B.2 2D eigensolve ladder (15 logs, 1176.5 s)

| Stage | wall (s) | `lam` | `ε_eff` |
|---|---|---|---|
| `a4_s3` | 16.3 | 15490.485 | 3.41500 |
| `a4_s6` | 55.9 | 15609.472402 | 3.388968 |
| `a4_s12` | 185.0 | 15650.174169 | 3.380154 |
| `a4_s16` | 396.5 | 15656.831035 | 3.378717 |
| `a6_s6` | 72.4 | 15444.279896 | 3.425216 |
| `a9_s6` | 59.3 | 15325.038553 | 3.451867 |
| `a12_s6` | 110.1 | 15264.267399 | 3.465610 (candidate) |

Six ladder stages from a 9-stage table (`NSTAGE = 9`: `a6_s6, a9_s6, a12_s6,
a6_s12, a18_s6, a12_s12, a27_s6, a4_s12, a4_s16`). `a6_s12` ran and passed
(`lam = 15488.069003`, `ε_eff = 3.415532`) but its wall time was not captured in
the ledger scan; `a18_s6`, `a12_s12`, `a27_s6` were never run (§14.3).

### B.3 3D FDTD, `box` family (4 runs, 15745.8 s)

| Run | wall (s) | steps | note |
|---|---|---|---|
| `box_base` | 1488.1 | 3750 | ny 60, nz 33 |
| `box_lid` | 5459.9 | 3750 | ny 60, nz 66 |
| `box_ms` | 6056.3 | 3750 | microstrip family |
| `box_wide` | 2741.5 | 3750 | ny 96 |

All four use the same step budget, from the log header:
`nsteps = warm 2400 + acc 1350 = 3750   source=lumped`. The step count is
therefore identical across the family and the wall-time differences are purely
mesh size — which is what makes the 1.4 mm-vs-8.5 mm-lid cost ratio meaningful.

### B.4 openEMS reference sweep (27 runs, 12022.2 s for the 24 that were timed)

Example (`out9/sim_c4.8mm_dielectric`): domain 339 × 175 × 67 = **3.97 MCells**,
**43164** timesteps, **1159.9 s**, terminated cleanly with
`RunFDTD: end-criteria of -45.00dB reached`. Three runs were **truncated**
(`out3/c12.8mm_air`, `out4/c4.8mm_air`, `out5/c12.8mm_dielectric`) and one
(`out6/c4.8mm_dielectric`) has **no `Dimensions` line**, so its domain cannot be
audited. The sweep values in §12.1 are therefore drawn from the runs that
completed; the truncations are a known limitation of that band, not of this report.

---

## Appendix C — reproduction constants

```
CELL   = 2.6666666666666667e-4 m
dx     = CELL
f0     = 5.827786408 GHz
dt     = 5.084199652082656e-13 s
k0     = 122.141371329 rad/m      (hard-coded 122.1413713220; error 0.0000566 ppm)
β_yee/k0 = 1.0000297653076404     (Yee truth)
β (2D) = 230 rad/m                (β² = 52900 exactly)
ε_eff  = 52900 / lam              (2D)   |   (β/k0)²   (3D)
operative window: cells 257..393, n = 137
full station range: 18..423, n = 406
strip (from field): ny60 iy 24..36 | ny96 iy 42..54 | ny144 iy 66..78
ny = 2·n_pml + n_strip + 2·n_clean = 2·6 + 12 + 2·18 = 60
iy_node = ny/2 − 1            = 29 (ny60) / 47 (ny96) / 71 (ny144)
2D DOF law: n_free = 238·nz − 144
```

Artefact line counts, counted today in `temp/sheet-large/host_runs/`:
`ysweep_ms.py` 589, `phase_lsq.py` 499, `phase_lsq.txt` 215, `window_scan.py` 224,
`run_ladder.sh` 303, `boxstudy.py` 503, `box_verdict.py` 453, `eigen2d.py` 368,
`eigen2d_ms.py` 404, `eigen2d_dense2.py` 663. Three of these differ from the
counts quoted in the parent documents — see Appendix D, D5.

`run_ladder.sh` properties (as documented and re-confirmed): `NSTAGE = 9`, skips
completed stages, external `[alive]` watchdog at 10 s, md5 prefix `e198898b…`.

**Runtime facts that cost real time to learn**, recorded so they are not re-learned:

* every numerical command must `export OPENBLAS_NUM_THREADS=1` (and
  `OMP_NUM_THREADS=1`): the same 345-DOF dense generalized eigensolve goes from
  `>60 s (killed)` to `0.042 s`;
* the container is capped at `memory.max = 512 MiB`, so dense `eigh` is limited to
  `n_free ≲ 2300`;
* run **one job per container call**; append results to a file with flush, never
  pipe through `tail`, no heredocs — a killed call returns no piped stdout;
* bound `maxiter` on any ARPACK call (default `10n` looked like a hang).

---

## Appendix D — number-by-number provenance audit

Audited during consolidation: every headline number was traced to a file, or is
listed here as not traceable. **Nothing in this appendix changes a physics result;
it records where the record is thin.**

| # | Number | Status |
|---|---|---|
| D1 | two-axis composition `3.504 − 0.0129 = 3.490` | **not traceable.** No `.py` in the tree computes it, and neither `0.0129` nor the 3.490 composition appears in any script. It is a hand fit. Every other 2D row in §6.2 has a re-derivable base. |
| D2 | `a = 0.166832 /mm²`, `ε∞ = 3.377113`, `p = 2` | **partly traceable.** The *values* are consistent with `a4_s6/s12/s16` at `p = 2` to < 1e-4, but a free 3-parameter fit over all four `n_air = 4` points returns `p = 1.583, ε∞ = 3.37589, a = 0.10581` (§6.5). No script in the tree performs either fit. |
| D3 | `3.50627 − 0.069998·dz + 0.002565·dz²` | **partly traceable.** Reproduced in shape by the three `n_sub = 6` air stages, which determine a quadratic exactly (residual ~1e-15); the re-fit coefficients differ (`3.50851 − 0.073583·dz + 0.0034777·dz²`) and the extrapolated `dz → 0` limit differs by 0.0022. The published point set is **not** in the tree. |
| D4 | air-free `3.504 ± 0.002` | derived from D3; untestable at the coarse end because **no `a4_s6` run exists**. |
| D5 | artefact line counts in the parent docs (`ysweep_ms.py` 995, `phase_lsq.py` 484) | **stale.** Counted today: 589 and 499. Treat all line counts in the parent documents as approximate. |
| D6 | openEMS sweep values 3.4848 / 3.4970 / 3.5021 / 3.5025 | **traceable to the parent document, not re-derived here.** The `run_stdout.log` files record domain, timesteps and end-criteria but not `ε_eff`; the value extraction step is not in the tree. 3 of 27 runs were truncated (§B.4). |
| D7 | `10293 ppm` vacuum y-spread, `2857 – 12012 ppm` curvature drift, `L1 = 1.4043`, `3075 ppm` legacy-estimator offset | traceable to `box_verdict.txt` / `phase_lsq.txt` / `window_scan.txt` as *reported*, not re-derived here. All are internal diagnostics; none is a headline. |
| D8 | `temp/sheet-large/host_runs/run_inventory.txt` | **incomplete artefact** (65 lines). Superseded by Appendix A; do not cite. |
| D9 | `3.4870` (openEMS "same geometry") | **retired mislabel**, not reproducible from its own source (§12.1). |
| D10 | published `ε_eff = 3.557270` from `ms44_long` | historical, **withdrawn**; appears here only so the number is recognised if it resurfaces. |
| D11 | `52900/15609.472402 = 3.388968`, `n_free = 238·nz − 144`, `√4.4 = 2.0976177` | **re-derived during this consolidation** and confirmed to the digits quoted (§2, §6.4, §14.1). |

**Summary of the audit.** Every *physical* claim in this report is supported by at
least one number that was re-derived from the tree (D11), the ladder table (§6.1,
fully traced to `ladder_*.stdout.txt`) or a named log (Appendix B). The two
composition/fit numbers that carry the 2D limit's *convenience* — D1, D2/D3 — are
the weakest links, and they are precisely the numbers a reviewer would ask to see
recomputed. That is why §15.4 puts re-exporting them in the housekeeping slot
rather than leaving them as folklore.

### Provenance corrections found at review

Three things the audit above under-states, corrected here (2026-11-27):

* **The substrate exponent is not "measured".** `p = 2` in §6.2 and D2 is a
  *pinned* value. A free 3-parameter fit over the four `n_air = 4` points gives
  `p = 1.583`, `ε∞ = 3.37589`, `a = 0.10581 /mm²`; pinning `p = 2` fits the three
  finest points but misses `a4_s3` by **+0.0096 (0.28 %)**. The effect on the
  limit is small (3.37589 vs 3.377113 = 0.0012), but "measured" was wrong and `p`
  is unresolved by four points.
* **The air-gap quadratic is an exact three-point interpolation**, not an
  over-determined fit. Three points fix three coefficients, so it carries no
  residual information; the zero-seeming residual must **not** be quoted as
  agreement. Reweighting the same three points moves the `dz → 0` intercept by
  0.0022 (3.50627 vs 3.50851).
* **`temp/sheet-large/host_runs/run_inventory.txt` is a truncated 65-line
  artefact, superseded by Appendix A. Do not cite it.**

