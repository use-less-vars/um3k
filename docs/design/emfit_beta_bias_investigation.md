# The microstrip ε_eff mismatch: state of the investigation

Snapshot written 26 Nov, after ~15 hours of debugging on branch `sparams/one-port-contract`.
Audience: the theory engineer. Everything below is measured, not assumed; where a claim was
retracted it is marked as such, because the retractions are the most valuable content here.

---

## 1. The problem

Our solver (emfit) reports **ε_eff = 3.5655** for our microstrip line. Two independent references
disagree with it:

| source | ε_eff | emfit is off by |
|---|---|---|
| emfit (production) | **3.5655** | — |
| openEMS, same geometry | 3.4870 | +2.25 % in ε_eff (+1.12 % in β) |
| Kirschning–Jansen closed form (no lid) | 3.5038 | +1.76 % in ε_eff (+0.88 % in β) |

The line: 1.6 mm substrate, εr = 4.4, 3.2 mm strip, 7.2 mm air above, PEC lid at 8.8 mm, cell
0.2667 mm, PML 6 cells on all four sides, PEC on zmin/zmax, f0 = 5.827786408 GHz.

The question that consumed several days: **is emfit wrong, or is the reference wrong?**
It turned out that neither framing was answerable directly, because no reference is exact —
openEMS's own answer moves with its lateral box size:

| openEMS lateral clearance | ε_eff |
|---|---|
| 4.8 mm | 3.4848 |
| 6.4 mm | 3.4970 |
| 12.8 mm | 3.5021 |
| 20.0 mm | 3.5025 |

and Kirschning–Jansen has no lid at all, while our model and the openEMS model both do. So we
needed a test where the correct answer is known exactly, independently of microstrip theory.

---

## 2. The arbiter test: εr = 1

Fill the whole domain with vacuum. A homogeneous medium supports only a TEM wave, so
**ε_eff ≡ 1.000000 exactly**, whatever the strip geometry or the box does. This removes the
reference from the argument entirely: the answer is 1, by construction.

| code | ε_eff | β/k₀ | β error |
|---|---|---|---|
| truth | 1.000000 | 1.000000 | 0 |
| emfit | **1.0337** | 1.01671 | **+1.67 %** |
| openEMS | 1.0056 | 1.00280 | +0.28 % |

emfit has a real, reproducible **+1.67 % error in β** in the simplest case that exists, and
openEMS is **6× better** on the same test. From that point the burden was on emfit, and the
microstrip disagreement became a question of whether the same mechanism explains both numbers.

---

## 3. What has been ruled out, and how

Each of these was a plausible hypothesis. Each is now dead, with the test that killed it.

| hypothesis | test | result | verdict |
|---|---|---|---|
| the two codes model different geometry | cell-by-cell comparison of the two meshes | identical: PML 4 sides, PEC zmin/zmax, 1.6 mm substrate (6 cells), 7.2 mm air (27), lid at 8.8 mm, strip 3.2 mm = 12 cells | **dead** |
| the PEC lid raises ε_eff | compare openEMS-with-lid against K–J-without-lid | lidded 3.4870 is *below* uncovered 3.5038; a lid can only raise ε_eff | **dead** |
| material assembly wrong (arithmetic vs harmonic averaging) | audit of `emfit/materials.py` | `m_eps = ε·ε₀·(Ã_e/L_e)` with dual interface = exact area-weighted integral | **dead (correct)** |
| grid dispersion (Yee) | standard 1-D estimate at this resolution | ≈0.009 %, i.e. 40× too small, and the sign does not match the observation | **dead** |
| backward-wave contamination in the data | synthetic recovery, see §4 | a two-wave fit recovers β exactly (0.000 %) for ρ up to 0.04 at all 64 phases | **dead (my retracted hypothesis)** |
| bug in the estimator / fitter | synthetic known-answer recovery at the exact production stations | 0.000 % error in every synthetic case | **dead** |
| source too close to the xmin PML | move the source 20 cells further in, rerun | 13 % of the bias removed, see §6 | **mostly dead** |

That is a lot of elimination and very little left standing. What is left is the subject of §5–§7.

---

## 4. The method that broke the logjam: known-answer recovery

Before this step, every diagnostic I ran produced numbers that three different estimators agreed
on to 0.0016 %, and I was treating that agreement as evidence of correctness. It is not: it only
proves the estimators share an implementation.

The step that actually decided matters was to **manufacture data whose answer is known** and push
it through the production estimator unchanged. I synthesised V(x) at the exact 95 production
stations and fed it to `logs/portsolve3.solve_global` and `emfit/ports.fit_beta`
(`emfit/ports.py:861`, signature `fit_beta(z, v, n_wave=1) -> BetaFit`):

| synthetic input | recovered β error |
|---|---|
| pure forward wave | **0.000 %** (residual ~1e-25) |
| forward + backward, ρ ≤ 0.04, all 64 (ρ,ψ) pairs | **0.000 % in every case** |
| backward wave, one-wave fitter | −0.30 % at ρ=0.005 … −0.55 % at ρ=0.009 (wrong sign) |
| forward + evanescent source term | near end biased negative, dβ/dx positive (wrong sign) |

Two conclusions, both important. First: a coherent backward wave is absorbed *exactly* by the
two-wave model, so it cannot manufacture a 1.66 % error. Second: production **already** fits two
waves — `portsolve3.solve_global` and `emfit/ports.fit_beta` both default to `n_wave=2`. So
"fit two waves" was never a fix; it was already being done.

> **Therefore the +1.67 % is in the field data, not in the fit.**

That single sentence redirected the entire investigation. Until it was established we kept trying
to improve the estimator, and every attempt failed for a boring reason: there was nothing wrong
with it.

---

## 5. The lever-arm effect: why a 1 % phase error becomes a 1.7 % β error

With the estimator exonerated, the question became *what shape* the field has. The model-free
way to ask is the local wavenumber, β_local(x) = −d(arg V)/dx, no fit involved at all.

On the vacuum dump (`dump_epsr1_planes.npz`):

| x | β_local (rad/m) | vs k₀ = 122.13 |
|---|---|---|
| 5.07 mm | 135.51 | **+10.9 %** |
| … | monotone decay | |
| 29.6 mm | 122.55 | +0.34 % |

A linear fit to β_local(x) gives a slope of −204 rad/m² with r² = 0.43 (far half: −79 rad/m²,
r² 0.52) — so the decay is not linear, it is exponential-like.

Now the number that matters. Integrating β_local over the whole line, **the total accumulated phase
error across 25.07 mm is −0.0641 rad, i.e. 1.02 % of one cycle.** The baseline is only
**0.49 λ₀** long. A one-percent systematic in phase, measured over half a wavelength, comes out
the other end as a **1.66 % error in β**. The β error is not a big effect; it is a small effect
amplified by a short lever arm.

I then tried to model the residual properly — quadratic and cubic chirp fits, three different
parameterisations. Every one made β *worse* (1.8 %, 7.3 %, 10.2 % away from k₀ instead of 1.66 %)
and the chirp parameter was degenerate (−56.8, −278.3, −638.8 against s/2 = −102.0). There is no
chirp to fit. The honest reading is that the baseline is too short to reject the contamination,
and no amount of model-building fixes a lever arm.

---

## 6. What the contamination follows: the source, not the boundaries

Next suspect was the xmin PML: the source sits at cell 7, only 6 cells of PML away. I ran the same
problem with the source moved 20 cells further in (`dump_epsr1_srcfar.npz`, 18,495,427 bytes).

β_global went from **+1.6635 % to +1.4475 %**. Only 13 % of the bias removed. So the PML is
largely innocent — but the run bought the cleanest result of the day, because the right comparison
is not at equal *x*, it is at **equal distance from the source**:

| cells from source | production β/k₀ | srcfar β/k₀ |
|---|---|---|
| 21 | 1.013105 | 1.012100 |
| 31 | 1.011265 | 1.010716 |
| 51 | 1.008431 | 1.008289 |
| **61** | **1.006916** | **1.006913** |
| 81 | 1.003441 | 1.003671 |

The two configurations agree to ~5e-5 when measured at equal source distance, and the error
travels with the source. **The bias is a pure function of distance from the source.**

(An earlier note of mine claimed srcfar was "slightly worse than production". That was an artefact
of comparing the two runs at equal x, where srcfar is *closer* to its own source. Retracted.)

---

## 7. Two anatomies, and they disagree in sign

Fit β over only those stations with index ≥ X, i.e. throw away the near-source stations one at a
time and see what happens.

**Vacuum** (`dump_epsr1_planes.npz`):

| X (first station kept) | n | x_first | β (rad/m) | β/k₀ | rms/\|A\| |
|---|---|---|---|---|---|
| 18 | 95 | 4.80 mm | 124.173 | 1.01664 | 1.304 % |
| 38 | 75 | 10.13 mm | 123.517 | 1.01127 | 0.681 % |
| 58 | 55 | 15.47 mm | 123.171 | 1.00843 | 0.326 % |
| 78 | 35 | 20.80 mm | 122.781 | 1.00524 | 0.126 % |
| 88 | 25 | 23.47 mm | 122.562 | **1.00344** | **0.066 %** |

The data becomes a genuinely clean single wave (rms 0.066 %) and β is still +0.34 % high and still
falling. It has not reached k₀ anywhere inside the line.

**Microstrip** (`dump_A_lumped_nc18_planes.npz`) — the opposite direction:

| X | n | ε_eff | \|B/A\| | rms/\|A\| |
|---|---|---|---|---|
| 18 | 95 | 3.5615 | 0.0016 | 2.28 % |
| 38 | 75 | 3.5583 | 0.0012 | 2.36 % |
| 58 | 55 | 3.5995 | 0.0103 | 1.63 % |
| 78 | 35 | 3.6706 | 0.0154 | 0.51 % |
| 98 | 15 | **3.8096** | 0.0164 | 0.13 % |

ε_eff **climbs** as near-source stations are dropped, the backward-wave amplitude grows **tenfold**
to 1.6 %, and the residual falls to 0.13 %. Extrapolated to the end of the line this gives
**ε_eff ≈ 3.85–3.88**, i.e. *further* from both references, not closer.

Far-half slopes: vacuum **−63.7** rad/m², microstrip **+876.1** rad/m². Opposite signs, which by
the test we agreed in advance rules out a uniform grid/stepping artefact. (Caveat: the microstrip
slope has only r² = 0.47, a short lever arm and a large |B/A|, so it is much weaker evidence than
the vacuum number.)

The implied local β of the microstrip line varies by **3.4 %** (230.5 → 238.4 rad/m) across 25 mm,
while each local fit is individually clean. A uniform line cannot do that.

---

## 8. Current picture

**Vacuum.** The contamination is the source's own near field. It decays with distance from the
source, is independent of where the boundaries are, and is still worth +0.2 % at 24 mm. The far
end of the line is trustworthy; the near end is not.

**Microstrip.** Opposite behaviour and worse. ε_eff climbs monotonically as we move away from the
source and away from both references; |B/A| grows tenfold; the local wavenumber varies by 3.4 %.
The far stations are **not** trustworthy — this is the signature of a reflection or a mode
mismatch at the xmax end, or a second propagating component, not of physics.

**Therefore the published 3.5655 sits in the transition zone between a contaminated near end and a
corrupted far end.** That is exactly why it resisted explanation: it is not a clean measurement of
anything, and no single-window fit of a 25 mm span could have produced a stable answer.

And there are **two defects, not one**:

1. a near-source contamination common to both cases, whose magnitude and *sign* depend on the case;
2. a far-end corruption specific to the microstrip (or a second mode).

---

## 9. What is running right now

`temp/sheet-large/host_runs/longline.py`, identical mesh to production, longer line, two cases:

| | vacuum | microstrip |
|---|---|---|
| eps_r | 1.0 | 4.4 |
| nx × ny × nz | 440 × 60 × 33 | 417 × 60 × 33 |
| total cells | 871,200 (3.70× production) | 825,660 (3.50× production) |
| stations | 406, 4.80 → 112.80 mm | 383, 4.80 → 106.67 mm |
| span | 2.10 λ₀ | 4.15 λ_g |
| source → first station | 11 cells | 11 cells |
| source → last station | 416 cells | 393 cells |

Falsifiable predictions, stated before the numbers exist:

- If vacuum β → k₀ as distance from the source grows **and** microstrip ε_eff settles on a
  window-shift-stable plateau, then the near-source contamination was the dominant defect and the
  fix is methodological: fit β only over a verified-clean station band — where "clean" means small
  rms/|A| *and* small |B/A| *and* β stable under a shift of the window — instead of one fit over a
  contaminated 25 mm span. **This does not by itself vindicate the published number**: see §13.1,
  which splits this branch into the three mutually exclusive outcomes it actually contains.
  Vindicating the solver is not vindicating the value.
- If microstrip keeps climbing past 3.85 while vacuum converges, there is a genuine far-end defect.
  No estimator work will fix it; the geometry or the PML must change.
- If neither happens, the contamination is not distance-driven at all and the model in §8 is wrong.
  Report that honestly rather than fitting it.

---

## 10. Retractions — the most useful part of this document

1. **"Three independent estimators agree to 0.0016 %, therefore the extraction is correct."**
   Wrong. Agreement proves a shared implementation, not clean data. Identical error in all three
   is exactly what a shared blind spot looks like. The same trap appeared earlier as "ten no-load
   runs agree to 5e-5".
2. **"The residual is backward-wave contamination."** Dead: synthetic recovery shows a two-wave
   fit absorbs ρ = 0.04 at 0.000 % error.
3. **"Moving the source off the PML will fix the bias."** It removed 13 %. It did, however,
   produce the equal-source-distance comparison that identified the real dependence.

**Methodological lesson.** Agreement between estimators is worthless as evidence. Only two things
counted here: *recovery of a known answer*, and *displacement of the suspected cause to see whether
the symptom follows it*. Both are cheap and both should have been the first thing done rather than
the last.

---

## 11. Parked, but not forgotten

- **Performance.** 3750 steps × 235,620 cells = 455 s ≈ 1.93 ms/cell, roughly 100× too slow for
  design work. This blocks any parameter sweep and is why every experiment above had to be
  hand-run on a 12-core workstation.
- **Z₀ inconsistency (DR-43).** `power_z0_port = 28.605` vs `power_z0_array ≈ 51.6` vs
  `station_fit_z0 = 51.57 + 3.78j` — a 1.80× disagreement, almost certainly the cause of
  |S21|² = 0.875 (non-passive). Independent of the β question; likely in the port normalisation
  rather than the extraction.

---

## 12. Appendix: exact configuration

- f0 = 5.827786408 GHz, λ₀ = 51.4419 mm, k₀ = 122.13 rad/m.
- cell 0.266667 mm; n_pml 6; n_ref 1; ix_port 7 (= 1.8667 mm).
- n_sub 6, n_air 27, n_top 0, n_strip 12, n_clean 18 ⇒ ny 60, nz 33.
- production: nx 119, 235,620 cells, stations at cells 18..112 (95 stations, 4.80 → 29.867 mm).
- `longline.py` arithmetic: nx = nx_last_cell + 17, n_line = nx − 7, x_last = nx_last_cell,
  n_stations = nx_last_cell − 17, X_FIRST = 18, ix_port = 7.
- estimator: `emfit/ports.py:861 fit_beta(z, v, n_wave=1) -> BetaFit`; production uses n_wave = 2
  via `portsolve3.solve_global`.
- dumps: vacuum `dump_epsr1_planes.npz`; far-source `dump_epsr1_srcfar.npz`; microstrip
  `dump_A_lumped_nc18_planes.npz`; long runs `dump_epsr1_long.npz`, `dump_ms44_long.npz`.

## 13. Correction and decision protocol

*Added 26 November, after review, before the two long runs returned. The purpose is to fix the interpretation in advance, so that no outcome can be renegotiated once the numbers exist.*

### 13.1 Correction to the first prediction of §9

§9's first bullet read: *"If vacuum β → k₀ as distance from the source grows and microstrip ε_eff settles near 3.50, the whole dispute was a near-field artefact and emfit's number was right."*

That is ambiguous and is withdrawn, because "3.50" and "emfit's number" are two different numbers: production reports **3.5655**, while 3.50 is what the *competing* references give (openEMS 3.4870, Kirschning–Jansen 3.5038). One measurement cannot vindicate both. The words "emfit's number was right" are removed because they cannot be made definite, and the branch is split into three mutually exclusive outcomes. The plateau value P is defined in §13.4.

| outcome | condition | what it means | published 3.5655 becomes |
|---|---|---|---|
| S1 | P ≤ 3.520 | the *solver* is vindicated: the near-field/far-field contamination was the whole defect | **retracted** — it was a window artefact, and we now agree with openEMS and Kirschning–Jansen |
| S2 | P > 3.520 | a real disagreement with both references survives a clean measurement | stands, and the question moves to the *model definition* (PEC lid at 8.8 mm, strip thickness, dispersion), not to the extraction |
| S3 | no stable plateau | neither — see label C, §13.4 | unknown, and stays unknown |

S1 is the good outcome, and it costs us the published value. That is the point of it.

### 13.2 Withdrawn: "physically settled to seven digits"

Withdrawn. The earlier agreement between three estimators to 0.0016 % — and between ten no-load runs to 5e-5 — established **repeatability under fixed measurement conditions**, not accuracy. A systematic error that is a function of geometry, window or source distance is identically present in every repetition and cancels out of any agreement statistic. The two were conflated, and the conflation is exactly what made a 1.67 % error look like a settled result.

Standing rule: no claim of the form "this value is correct / settled to N digits" may rest on agreement between runs, estimators or implementations. It must rest on either (a) recovery of a known answer, or (b) displacement of the suspected cause, with the symptom following or not following the displacement. §10 already said this; §13.2 makes it binding on the β question.

### 13.3 Admission rule for experiments

No further experiment is authorised unless it **discriminates between at least two explicitly stated competing explanations**. Every proposal must state, in writing and before it runs:

1. **one** primary question — one sentence, one unknown;
2. one **prediction per explanation**, mutually exclusive and numeric;
3. the **pass/fail threshold for each**, numeric, fixed before the data exist;
4. the **decision rule** — which label the outcome assigns, and what happens next.

An experiment that can only confirm is not an experiment. An experiment whose interpretation depends on the result is not an experiment. The rule applies to the operator, to the agent, and to any worker.

### 13.4 Predefined pass/fail for the two runs in flight

Fixed now. Nothing below may be changed once the numbers are visible.

**Vacuum, `dump_epsr1_long.npz`.** Primary question: *is the +1.67 % β bias entirely a function of distance from the source, or does a residual systematic survive at large source distance?*

Competing explanations: **E1** near-source contamination only; **E2** an additional systematic independent of source distance.

Bands, by source distance = cell index − 7, over the 406 stations at cells 18…423:

| band | source distance | cells | length |
|---|---|---|---|
| W_mid | 100–250 | 107…257 | 40.0 mm (0.78 λ₀) |
| W_outer | 250–416 | 257…423 | 44.3 mm (0.86 λ₀) |
| W_all | 11–416 | 18…423 | 108.0 mm (2.10 λ₀) |

Two-wave global fit, `portsolve3` settings identical to production (`--cell 2.6666666666666667e-4 --n-strip 12`, npz positional, V observable only):

- **PASS for E1** iff on W_outer: |β/k₀ − 1| ≤ **0.10 %**, and |B/A| ≤ **0.005**, and rms/|A| ≤ **0.5 %**, and the W_mid β agrees with the W_outer β to within **0.10 %**.
- **PASS for E2** iff on W_outer |β/k₀ − 1| > **0.10 %** while β is **window-shift stable**: moving the band start by ±25 cells changes β by < **0.03 %**.
- **INCONCLUSIVE** otherwise — in particular if W_mid and W_outer disagree by more than 0.10 %, which means β is still drifting and the line is simply too short. Inconclusive is reported as inconclusive. It does not licence a longer run except under §13.3.

**Microstrip, `dump_ms44_long.npz`.** Primary question: *is the climb of ε_eff tied to the far boundary, or is it a function of distance from the source, or a second component?*

Competing explanations: **E1** distance-from-source only; **E2** far-boundary contamination; **E3** a second propagating component.

**D1 — the discriminator, available with no new run.** The long dump's first 95 stations sit at the *same cell indices 18…112* (same x, 4.80 → 29.867 mm) as production, but are ~321 cells from the start of the xmax PML instead of 0. Same x, same station set, same solver, same fitter; only the boundary distance differs.

- E1 predicts the equal-x ε_eff **agrees** with production, ratio within **0.3 %**: under E1 the value depends on source distance alone, and the source distances are identical in the two dumps.
- E2 predicts the equal-x ε_eff is **lower** in the long dump, with the deficit growing as x approaches 29.867 mm: production's 3.56 → 3.81 climb was the boundary being approached, so moving the boundary away must pull the same-x values back.
- E3 predicts the equal-x values **agree** (as in E1) *and* that |B/A| grows with x in both dumps at a similar rate.

D1 decision, applied over x ≥ 20 mm (the last ~40 production stations):

- |ratio − 1| ≤ 0.3 % everywhere in that range ⇒ **E2 excluded**, far-end boundary innocent.
- ratio < 0.997 with the deficit increasing with x ⇒ **E2 supported**.
- anything else ⇒ inconclusive.

**Plateau test**, long dump only. Far band = source distance ≥ 250 cells (cells 257…393; the last station is 106.67 mm), giving 36.3 mm ≈ 1.34 λ_g.

- A plateau P exists iff ε_eff is stable from W_mid to W_outer to ≤ **0.3 %**, with |B/A| ≤ **0.005** and rms/|A| ≤ **0.5 %** on W_outer.
- If P exists, §13.1 applies: P ≤ 3.520 ⇒ **S1**; P > 3.520 ⇒ **S2**.
- If no plateau ⇒ **S3**.

**Decision labels.** **A** — a clean measurement region is found and is defensible under the criteria above. **B** — the far-end anomaly follows the boundary (D1 gives "E2 supported"); then, and only then, design exactly **one** targeted experiment under §13.3. **C** — neither: the window is not the problem. Stop adjusting windows and investigate field generation and propagation numerics. **There is no automatic fourth round.** This is round three.

One further anchor worth stating plainly: **the absolute reference for the microstrip number is the vacuum run, not openEMS.** εr = 1 admits only a TEM wave, so ε_eff ≡ 1.000000 exactly. Whatever convergence the vacuum run reaches bounds the credibility of every microstrip number extracted the same way. openEMS stays as an independent implementation and a sanity reference, not as a judge — its own lateral-size sweep moves by 0.5 % (4.8 → 3.4848, 20 → 3.5025), which is larger than several of the effects under discussion.

### 13.5 Three independent tracks

Separate problems. A clean β does **not** close the other two, and neither may be charged to the β investigation.

| track | question | status |
|---|---|---|
| **T1 — propagation constant** | is β, hence ε_eff, correct? | this investigation; long runs in flight; criteria in §13.4 |
| **T2 — power and energy** | does the line attenuate correctly, and does power balance? | unresolved; untouched by T1; does not inherit a β fix |
| **T3 — impedance and S-parameters** | why do the three Z₀ estimates disagree by 1.80×, and why is the transmitted power fraction 0.875 (non-passive)? | parked, DR-43; port normalisation, not extraction |

### 13.6 Constraints in force

- No kernel changes. No mesh refinement. Phase B paused.
- No new experiment without §13.3. No new knob, lever, window or parameter without a stated competing explanation it separates.
- Long solves run on the host, in the foreground, restartable, with visible progress — never as an unobservable background job.
- Every claim in this document must name its evidence class: known-answer recovery, displacement test, or agreement. Agreement alone is not evidence (§13.2).
- No source file, no test, no kernel touched by this document. It records measurement and reasoning only.

---

## 14. Change log

- **v1** (26 Nov, commit `12340f2`): §1–§12 — the investigation as it stood: arbiter test, ruled-out table, known-answer recovery, lever arm, source dependence, two anatomies, current picture, predictions, retractions, parked items, exact configuration.
- **v2** (26 Nov): §13 added after review — §9's first prediction corrected and split (13.1); "settled to seven digits" formally withdrawn (13.2); experiment admission rule (13.3); predefined numeric pass/fail for both runs in flight, plus discriminator D1 (13.4); three-track separation (13.5); constraints (13.6). No measurement was redone and no number changed.
