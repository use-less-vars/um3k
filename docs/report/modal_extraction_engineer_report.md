# Modal extraction of ε_eff — status report for the engineer

Audience: whoever continues this work. This is a handover, not a paper. It says
what to trust, what not to trust, what is known to be broken, what has already been
ruled out (so it is not re-tried), and what to do next.

The full error budget with every traceable number is in
`docs/design/modal_extraction_measurement.md`. Read that for the evidence; read this
for the situation.

---

## 1. Situation in one paragraph

The 2D cross-section eigensolve is finished and converges cleanly to
**ε_eff = 3.490 ± 0.004**. The 3D FDTD route concludes **3.51 – 3.56**. Two routes
external to our own 2D solve agree with each other to 0.04 % on a band of
**3.497 – 3.504**, which puts our 2D 0.2–0.4 % low and our 3D chain 0.6–1.1 % high.
Every candidate driver of that gap has been measured, and all of them are either too
small or pointing the wrong way. The gap therefore sits in the 3D extraction model
itself, and the reason it cannot be closed today is simple: **the 3D pipeline has
never been checked against a known answer with a dielectric in the box.** That is
the whole remaining problem, and one short run tests it.

---

## 2. Trust this

| Item | Value | Why it is trustworthy |
|---|---|---|
| 2D ε_eff | **3.490 ± 0.004** | true eigensolve, three independent convergence axes, discretisation order *measured* not assumed |
| substrate order | p = 2, `a = 0.166832 /mm²`, `ε∞ = 3.377113` | fitted, residuals ≤ 7.5e-5 |
| air-gap extrapolation | `3.50627 − 0.069998·dz + 0.002565·dz²` | quadratic supported by the data |
| external band | 3.497 – 3.504 | openEMS lateral asymptote 3.5025; Kirschning–Jansen 3.5038; agree to 0.04 % |
| estimator agreement | 21 – 52 ppm | phase-LSQ vs two-wave, same window and column |
| hard-coded `k0` | error 0.0000566 ppm | checked against the dump plane frequency; concern closed |
| column choice | 3 ppm | strip interior, verified against the field |
| lateral-box sensitivity | 93.5 % of the bias removed 60 → 96 | measured directly on vacuum |

Method-level conclusions worth reusing:

* **Anything reported as a bare σ from `portsolve3.solve_global` is ~5× optimistic.**
  Jackknife/formal = 4.2 – 5.4. Inflate, or use the jackknife directly.
* **Do not pick the fit window by residual rms.** The minimum-rms window is never
  the operative one, and moving to it shifts β by only ~360 ppm while the *reported
  error* swings by a factor of several. RMS is a bad selector; β is robust.
* **A matched pair beats a raw number.** Microstrip divided by the vacuum run in the
  same box divides out the enclosure and is far more stable across lateral widths
  than either raw value.

---

## 3. Do not trust this

* **The absolute value from the 3D chain.** It is the subject of the report, not a
  result. 3.51–3.56 depending on defensible choices.
* **Any ppm figure derived from `box_verdict.txt` excess rows.** Those rows are
  **percentages**. `excess_base = +0.607486 %` is **6075 ppm**, not 607 ppm. Reading
  them as ppm makes every absolute figure ten times too small and makes a perfectly
  consistent estimator family look self-inconsistent. This error cost a full
  investigation cycle and nearly produced a wrong published claim.
* **`openEMS, same geometry = 3.4870`.** It is our own run and it is **not
  reproducible from the lateral sweep in its own source document** (4.8→3.4848,
  6.4→3.4970, 12.8→3.5021, 20.0→3.5025; 3.4870 appears nowhere in it, and our
  clearance is the 6.4 mm row). Stale mislabel. Use the sweep, not the row.
* **Bare `3.503` figures.** Those are our own 2D linear-LSQ and air-free
  extrapolations, *not* Kirschning–Jansen's 3.5038. They have been confused before.
* **The `beta_phase` / `beta_ph_ls` columns.** Unweighted raw-median slope
  estimators. They sit ~3075 ppm off the certified values and are not competitors
  in the same class — do not use them to argue that the instrument scatters.
* **`box_lid` as a correction.** It moves the wrong sign (see §4).

---

## 4. The one unexplained number, and every driver already eliminated

Residual: **our 3D chain reads ~0.7–1.0 % high in ε_eff** relative to the external
band, which is itself corroborated by two independent routes.

The direction matters more than the size. Pipeline A is a **closed PEC box**; a PEC
wall can only *raise* ε_eff, so a closed-box answer should sit on the near side of
an open-case band if it deviates at all. Ours sits on the **far** side. That assigns
the burden to Pipeline B, not to the physics.

| Candidate driver | Measured size | Status |
|---|---|---|
| Lateral box | +6075 ppm at ny=60 → **+392 ppm at ny=96** | measured, 93.5 % removed; residual is 0.08 % in ε_eff |
| Additivity of box + lid | +2848 ppm remains, i.e. **47 % survives both recedings** | box is reduced, not eliminated — but see next row |
| Vertical lid | **+2456 ppm, and the WRONG SIGN** | unusable as a correction; `L1 = 1.4043`; `box_lid` rms 3.53 % is above the 2 % gate so it is formally unfit — the exclusion rests on the raw delta and its direction |
| Estimator definition | 21 – 52 ppm | eliminated |
| Column choice | 3 ppm | eliminated |
| Hard-coded `k0` | 0.0000566 ppm | eliminated |
| Long-run control (`epsr1_long`) | 0.000 ppm, bit-for-bit equal to `box_base` | rerunning longer adds nothing |
| Fit window | 598 – 3714 ppm in β = 0.12 – 0.75 % in ε_eff | **the honest resolution limit**, same order as the effect itself |
| Fit residual (model mismatch) | 1.33 – 3.53 % vacuum vs **5.5 – 8.2 % microstrip** | **NOT eliminated — this is the live suspect** |

The residual more than doubles exactly where the answer is unknown. The microstrip
field has a square-root singularity at the strip edges and the 6-cell averaging
window cannot represent it. A fit that cannot represent its own field returns a
biased β, and nothing in the present data bounds that bias.

**Stated plainly: there is no case anywhere in this project in which Pipeline B is
validated with a dielectric in the box.** The vacuum runs validate the enclosure and
the time-stepper; they contain no substrate and no strip, so they say nothing about
the part under suspicion.

---

## 5. What to do next

**Step 1 (do this first, it is decisive).** Homogeneous-dielectric stripline: a
zero-thickness strip centred between two grounds in uniform ε_r. Exact TEM answer
for **any** strip width:

```
β/k0 = √ε_r      ε_eff = ε_r
```

At ε_r = 4.4 that is **2.09762**. Gate: reproduce it to better than **0.1 %**.

Two reasons this is the right test and the vacuum runs are not:

1. it exercises strip, dielectric and extraction **together**;
2. the earlier parallel-plate test (`ppw_long`) was voided because its *lateral*
   boundary was PEC, which cannot represent a y-uniform TEM mode at all — the box
   runs use PML laterally, so that objection does not apply.

Interpretation is pre-declared, so the result cannot be rationalised afterwards:

* **If it fails > 0.1 %** → the bias is a property of the estimator. Replace the
  fitted window with the certified phase-LSQ already in `phase_lsq.py`, and/or
  widen the transverse averaging window. Do not touch the physics.
* **If it passes** → the estimator is exonerated and the residual is in the
  enclosed-microstrip modelling. The investigation moves there, and the 2D value
  becomes the answer of record.

Note this needs a small geometry variant — strip on the mid-plane between two
grounds, rather than sitting at the substrate/air interface. It is more than a
config flag. The driver is not yet written.

**Step 2 (only if Step 1 passes).** Isolate the strip singularity: repeat the
stripline at two strip widths. The exact answer is width-independent, so any
width-dependence is a pure discretisation artefact, and its size is the error bar
the microstrip inherits.

---

## 6. Already ruled out — do not re-run these

Cancelled deliberately, with reasons, so nobody spends machine time twice:

| Run | Why not |
|---|---|
| `ms_lid` (~2 h) | the lid's measured effect is +2456 ppm in the **wrong direction**, and the microstrip is more confined than vacuum so the effect can only be smaller there (≤ 0.05 % in ε_eff, moving away from 2D) |
| `a18_s6`, `a12_s12`, `a27_s6` | the 2D limit is already converged on two axes; these stages add nothing |
| longer vacuum runs | `epsr1_long` is bit-for-bit identical to `box_base` in both windows |

---

## 7. Traps for whoever continues

* **Units.** Before comparing two numbers from tool text output, find the unit token
  on the axis, header or row label and quote it in your note. If two figures disagree
  by almost exactly a power of ten, check units before building a hypothesis.
* **Stale reference rows.** An external/reference number is only usable if it is
  reproducible from the artefact that generated it. Grep for the sweep and confirm
  the row is in it. The strongest-looking evidence in this analysis was a mislabel.
* **Ratios survive unit errors; absolutes do not.** Internal consistency among
  derived ratios will happily validate a wrong absolute for a long time.
* **Do not select windows by rms** (§2).
* **Do not quote formal σ** from a plain residual LSQ (§2).
* **Long post-processing tasks get soft-timed-out.** Have them write results to files
  and report summaries, not to stream findings.
* **Never apply a correction whose run moved the wrong sign.** The lid run did.

---

## 8. Artefacts and reproduction

Budget and evidence: `docs/design/modal_extraction_measurement.md`.

Working artefacts live in `temp/sheet-large/host_runs/` (gitignored):

| File | Purpose |
|---|---|
| `ysweep_ms.py` / `.txt` | lateral sweep, sections A–E, 995 lines |
| `phase_lsq.py` / `.txt` | certified weighted phase LSQ, gates G1–G4b, 484 / 215 lines |
| `window_scan.py` / `.txt` | 34 windows × 6 dumps × 2 waveforms |
| `run_ladder.sh` | 2D ladder driver, NSTAGE = 9, md5 `e198898b…`, skips completed stages, external `[alive]` watchdog at 10 s |

Reproduction constants: `k0 = 122.141371329 rad/m`; Yee truth `β/k0 = 1.00002977`;
operative window cells 257..393 (n = 137); full station range 18..423 (n = 406);
`dx = 2.666667e-4 m`; strips verified from the field at ny60 `iy 24..36`,
ny96 `iy 42..54`, ny144 `iy 66..78`.

Repository state at time of writing: branch `sparams/one-port-contract`,
HEAD `a569b62`. `emfit/modal.py`, `emfit/studies.py` and `tests/test_studies.py`
carry pre-existing uncommitted modifications that are **not** part of this work and
were not touched by it.

---

## 9. What this report does NOT claim

* Not claimed: "2D and 3D disagree by 1.1 %, therefore one is wrong." §4 assigns a
  burden; it does not declare a winner on the strength of a disagreement.
* Not claimed: that the enclosure explains the residual. It was measured; it does not.
* Not claimed: that the mismatch is finite-difference dispersion. No run in this
  budget tested that.
* Not claimed: any vertical-convergence statement for Pipeline B beyond one unfit
  run plus a sign argument.
* Not claimed: a corrected ε_eff for the 3D chain. No correction is applied, because
  the source of the bias is not yet identified.

---
