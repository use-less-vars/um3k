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

## 15. Round three: what the pre-registered test returned

*Added 26 November, after both long dumps returned. §13.4 was written before these numbers existed and is not amended below. Where my own pass criterion turns out to have been badly set, that is recorded as a defect in the criterion, not used as a licence to move it.*

### 15.1 What ran

Two runs, identical in everything the question did not need to change: cell 2.6666666666666667e-4 m; cross-section n_sub 6, n_air 27, n_top 0 (PEC lid), n_strip 12, n_clean 18, n_pml 6, ny 60, nz 33; port n_ref 1, ix_port 7, lumped current source across the strip width; warm 2400 then accumulate 1350, 3750 steps in total; dt 5.084199652082656e-13 s, which is exactly 0.99*dx/(c*sqrt(3)); f0 5.827786408 GHz; same estimator settings throughout (two-wave fit, V observable, cell as above, n_strip 12).

| case | eps_r | nx | stations | span | wall clock |
|---|---|---|---|---|---|
| vacuum | 1.0 | 440 | 406, cells 18...423 | 108.0 mm = 2.10 lambda0 | 1752.5 s |
| microstrip | 4.4 | 417 | 383, cells 18...400 | 101.9 mm = 3.74 lambda_g | 1719.2 s |

Production is nx 119 with 95 stations at cells 18...112. The same station cells therefore sit 321 (vacuum) and 298 (microstrip) cells further from the first node of the xmax matched layer. That distance is the only thing these two runs were built to change.

### 15.2 D1, microstrip: the field follows the boundary, not the source

Same x, same station set, same solver, same fitter; only the distance to the far boundary differs. Equal-x epsilon_eff:

| window (cells) | x span | production | long | ratio long/prod | difference |
|---|---|---|---|---|---|
| 18...40 | 4.8-10.7 mm | 3.756478 | 3.752810 | 0.999024 | -0.098 % |
| 18...78 | 4.8-20.8 mm | 3.572587 | 3.580257 | 1.002147 | +0.215 % |
| 18...112 | 4.8-29.9 mm | 3.561504 | 3.548516 | 0.996353 | -0.365 % |
| 58...112 | 15.5-29.9 mm | 3.599540 | 3.537842 | 0.982859 | -1.714 % |
| 88...112 | 23.5-29.9 mm | 3.727564 | 3.545537 | 0.951167 | **-4.883 %** |

The deficit grows monotonically as x approaches the production boundary. §13.4 fixed the D1 decision in advance: a ratio below 0.997 with the deficit increasing with x means E2 is supported. That is what happened, in exactly that form, on the pre-registered window set. **E2 supported. LABEL B.** The far-end anomaly is the boundary being approached, and production's 3.56 to 3.81 climb was that approach.

The same experiment on vacuum, recorded for completeness (no decision was pre-registered for this case):

| window (cells) | production | long | ratio | difference |
|---|---|---|---|---|
| 18...40 | 1.043653 | 1.043692 | 1.000037 | +0.004 % |
| 18...78 | 1.022521 | 1.022219 | 0.999705 | -0.030 % |
| 18...112 | 1.016635 | 1.016697 | 1.000061 | +0.006 % |
| 58...112 | 1.008431 | 1.010476 | 1.002028 | +0.203 % |
| 88...112 | 1.003441 | 1.009007 | 1.005547 | +0.555 % |

In the last 25 mm the boundary moves the vacuum reading by +0.555 % and the microstrip reading by -4.883 %: opposite sign, and a factor 8.8 in magnitude. The boundary is therefore not a common-mode effect and cannot be removed by a single correction factor. It is a local distortion of the phase slope, and it depends on the cross-section.

### 15.3 The far windows, as pre-registered

Two-wave fit, the windows exactly as §13.4 named them:

| case | window | cells | value | abs(B/A) | rms percent |
|---|---|---|---|---|---|
| vacuum | V_mid | 107...257 | beta/k0 = 1.007310 | 0.0028 | 1.6635 |
| vacuum | V_outer | 257...423 | beta/k0 = 1.006264 | 0.0065 | 2.4433 |
| vacuum | V_all | 18...423 | beta/k0 = 1.007779 | 0.0066 | 5.2207 |
| microstrip | M_mid | 107...257 | eps_eff = 3.559387 | 0.0124 | 6.052 |
| microstrip | M_outer | 257...393 | eps_eff = 3.557270 | 0.0007 | 8.300 |
| microstrip | M_outer2 | 257...400 | eps_eff = 3.558311 | 0.0083 | 8.799 |
| microstrip | M_all | 18...400 | eps_eff = 3.555598 | 0.0038 | 16.442 |
| microstrip | production | 18...112 | eps_eff = 3.561504 | 0.0016 | 2.2845 |

Window-shift stability, the second half of the vacuum E2 criterion, on bands whose start is moved by plus or minus 25 cells:

| case | start 232 | start 257 | start 282 | largest change |
|---|---|---|---|---|
| vacuum beta/k0 | 1.006265 | 1.006264 | 1.006409 | 0.0145 % |
| microstrip eps_eff | 3.557575 | 3.558311 | 3.557908 | 0.021 % |

### 15.4 The vacuum decision, applied as written

E1 (near-source contamination only) required on W_outer: deviation at most 0.10 %, abs(B/A) at most 0.005, rms at most 0.5 %, and W_mid agreeing with W_outer to 0.10 %. It fails two of those clauses outright: rms is 2.4433 % and abs(B/A) is 0.0065. E1 is excluded.

E2 (an additional systematic independent of source distance) required on W_outer: deviation greater than 0.10 % while the band-start shift changes beta by less than 0.03 %. Deviation is 0.626 % and the largest start-shift change is 0.0145 %. Both clauses are met. **E2 passes.**

One number must be recorded against this, because it sits on the boundary: W_mid reads 1.007310 and W_outer 1.006264, a difference of 0.1039 %, which is 0.0039 % beyond the 0.10 % that the inconclusive clause names as evidence of drift. I read the shift test as the operative one, because it moves the band by 25 cells and the drift there is 0.0145 %, twice inside its threshold, whereas the mid-to-outer comparison moves it 150 cells. The 0.10 % is slow drift over a long displacement, not instability. That reading is written down here so it can be challenged, and the alternative reading is: E2 inconclusive by 0.004 %. Either way E1 is excluded, and neither reading reproduces a beta that approaches k0.

### 15.5 The plateau test: no plateau, S3

§13.4 defined a plateau P as existing only if epsilon_eff is stable from W_mid to W_outer to 0.3 %, with abs(B/A) at most 0.005 and rms at most 0.5 % on W_outer.

| clause | required | measured | verdict |
|---|---|---|---|
| stability W_mid to W_outer | at most 0.3 % | 0.0595 % | pass |
| abs(B/A) on W_outer | at most 0.005 | 0.0007 | pass |
| rms on W_outer | at most 0.5 % | 8.300 % | **fail, by 16.6x** |

No plateau exists by that definition. §13.4 then fixes the label: no plateau means **S3**, and §13.1 says S3 means the number is unknown and stays unknown.

The rms clause was set tighter than any configuration this estimator has ever produced, production included (2.2845 %). Stated plainly: the threshold was wrong when I wrote it, and it could not have been met. It is not waived. Two consequences are recorded instead.

First, the 0.06 % spread across W_mid, W_outer and M_outer2 was stable and I was about to call it P = 3.556 +/- 0.002 and hence S2. §13.4 forbids that: §13.2 already says that stability of a biased estimator is repeatability, not accuracy, and a fit whose own residual is 8.3 % is not a measurement of a two-wave field at the 0.06 % level. The plateau is withdrawn before it was ever committed to this document.

Second, the counterfactual is recorded so it cannot be used silently later: had the rms clause been set at any value this estimator has ever achieved, the outcome would have been S2 with P = 3.556 +/- 0.002, openEMS 3.4870 reading 2.0 % low. That is what the data would say under a looser criterion. It is not the result, and it is not quoted as one.

### 15.6 Three facts that survived, and are not explained

**The vacuum arbiter still fails.** beta/k0 = 1.006264 on the far band, flat to 0.0145 % under window shifts and to 0.0004 in local slope beyond x = 55 mm, and it never approaches 1.000000. The arbiter that was supposed to be the one clean absolute test is off by +0.63 % and is stable about it.

**There is no standing wave anywhere in the far half.** Zero interior maxima of abs(V) in all four far halves; ripple max/min is 1.101 (vacuum long), 1.470 (microstrip long), 1.016 and 1.061 (production). abs(V) falls monotonically. So the far-end corruption in §15.2 is not a reflection with a phase, which is what E2's simplest reading would predict. The production local beta at cell 112 is 240.98 rad/m against 228.76 in the long dump: the boundary distorts the local phase slope, it does not create a second wave.

**Both lines attenuate in a lossless structure.** OLS of ln abs(V) against x: vacuum long 1.67272 Np/m (r2 0.9936), microstrip long 5.71056 Np/m (r2 0.972), production 1.91096 and 2.57995. PEC walls, tan_delta 0, eps_r real: the exact alpha is zero. Over the long lines that is 16 % and 43 % of the amplitude gone, alpha/beta = 1.36 % and 2.48 %. Numerical loss cannot be a single global damping either, because the two cases differ by 3.4x on the same mesh.

**The fit residual is U-shaped, not exponential.** Absolute residual is smallest at the centre of the span and rises toward both ends (vacuum 0.0025 to 0.108 and 0.0946; microstrip 0.0110 to 0.213 and 0.315). Its phase slope from a linear fit is -166.564 rad/m (vacuum long, se 1.03) and -276.303 rad/m (microstrip long, se 1.37) against fitted betas of 122.9 and 230.4. A constant-beta error would be absorbed by least squares; a U shape means the phase error is a chirp that the constant-beta two-wave model cannot represent. The residual amplitude does not fit an exponential (r2 between 1.9e-5 and 3.4e-2), so a decay constant must not be quoted for the residual.

### 15.7 What round three licenses, and what it does not

LABEL B in §13.4 carries one authorisation and no others: design exactly one targeted experiment under §13.3. It is §17. It is not a licence to adjust windows, which §13.4 closes by saying there is no fourth round on windows.

What is now excluded by measurement: that the far-end anomaly is a function of source distance (D1), that the production value 3.5655 is a measurement of the line, that the two-wave least-squares residual is small enough for a 0.06 % window spread to mean anything, and that alpha is zero.

What is not excluded by anything measured so far: that the estimator itself, or the V observable it is fed, is the reason beta on a homogeneous line sits at 1.0063 instead of 1.0000. That is the question §17 asks, and it has an exact answer.

---

## 16. Pre-registered re-analysis: does beta depend on allowing the decay?

*Written 26 November, before the fit was run. No new run, no new knob: the same four dumps, the same station cells, the same observable, one extra real parameter. It is pre-registered anyway, because §13.2 binds re-analyses no less than experiments.*

### 16.1 Why this is the next question, and why it is not a new experiment

§15.6 records three things at once: the mode decays where the exact solution cannot (alpha/beta of 1.36 % and 2.48 %), the two-wave residual is U-shaped with a residual phase slope of -166 to -276 rad/m, and the residual amplitude is not exponential. The estimator that publishes epsilon_eff models the field as a sum of two constant-amplitude waves. If the field in the dump is a sum of two decaying waves, the constant-amplitude model is misspecified, and a misspecified least-squares fit puts its error wherever it is cheapest. Whether the phase is where it is cheapest is a question with a number attached, and the number is already on disk.

### 16.2 Competing explanations, stated before the fit

E-M1, phase and amplitude are separable. The decay is real but additive; beta does not depend on whether the model carries alpha, because the phase information is local and the amplitude freedom absorbs the envelope.

E-M2, the constant-amplitude model trades decay against interference. Allowing alpha changes beta, because what the current fit reports as a small second wave is the decaying envelope being represented by a constant-amplitude backward wave.

They are mutually exclusive in the numeric sense fixed in §16.4.

### 16.3 Two models, same data

M1, current and unchanged: V(x) = A exp(-i beta x) + B exp(+i beta x), A and B complex, beta real; four real parameters. This is the fit that produced every number in §15.

M2, new: V(x) = A exp(-(alpha + i beta) x) + B exp(+(alpha + i beta) x), the same four plus alpha; five real parameters, and M1 is the special case alpha = 0.

Windows: V_outer (cells 257...423) and M_outer2 (cells 257...400) exactly as named in §15.3, plus V_all (18...423) and M_all (18...400). Same loader, same station cells, same V observable, same weights as the production fit. Only the model changes.

### 16.4 Pass and fail, fixed now

For each window, report beta(M1), beta(M2), alpha(M2), rms(M1), rms(M2), and abs(B/A) in both models.

- R1 if, on BOTH V_outer and M_outer2, the relative change in beta, (beta(M2) - beta(M1)) / beta(M1), is 0.05 % or less in absolute value. Meaning: the decay does not couple into the phase; alpha stays a separate defect belonging to T2 in §13.5.
- R2 if, on EITHER window, that change is 0.20 % or more in absolute value. Meaning: the published beta values are a function of the model, and no number from M1 may be quoted again until the model question is settled.
- R3, between 0.05 % and 0.20 %: inconclusive. Both models are reported side by side and no conclusion is drawn.
- The sign of the change is reported and is never used to choose a label. 0.05 % is six times below the fitted beta's own standard error on the microstrip windows (sigma 0.68 rad/m on beta 230.4 rad/m, 0.30 %), so R1 is a claim of decoupling relative to a declared sensitivity, not a claim of exactness.
- One signature is recorded but is not decisive: under E-M2, rms(M2) should fall well below rms(M1) on the same window, because the envelope was the misfit; under E-M1 it should barely move. A large change in beta with no improvement in rms is a contradiction between the two signatures and must be reported as one, not resolved by preferring the number one likes.

### 16.5 What each outcome licenses

R1: alpha is a real, separate, unexplored effect; the estimator is not misspecified in the way that matters; the experiment in §17 stands unchanged and is analysed with M1 as planned.

R2: the PPW run of §17 must be analysed with M2, with the M1 numbers quoted for reference only, and the statement epsilon_eff = 3.556 acquires a second, independent reason to be withheld.

Neither outcome can certify a value. Neither window has a known answer; only §17 does. This section decides what the estimator is sensitive to, not what the line is.

---

## 17. The one experiment round three authorises: known-answer recovery on the discretised parallel-plate guide

*Written 26 November, before the run. This is the single targeted experiment that LABEL B in §13.4 authorises, admitted under §13.3. Its pass and fail bands in §17.5 are fixed now and are not revisable once data exists.*

### 17.1 The primary question

Is the +0.63 % excess of measured beta over k0 on a homogeneous vacuum line produced by the extraction - the estimator and the V observable it is fed - or by the transverse discretisation of a finite-width strip on this mesh?

### 17.2 Why one geometry has an exact answer and the other does not

For a microstrip in vacuum the exact continuum answer is beta = k0 at any width, because the medium is homogeneous and the mode is TEM. But that answer is a property of the continuum, not of the mesh. The discretised strip is not exactly TEM and nothing in this document bounds how far its beta sits from k0. The microstrip therefore cannot arbitrate its own case: +0.63 % and +0.000 % are both unrefuted by it.

Let the strip span the whole usable y width instead. Then the field carries no y dependence: E_z and H_y vary with x alone, every row carries an identical field, the curl equations for that pair decouple, and the discrete system collapses exactly onto the one-dimensional Yee line. Its propagation constant is closed-form and can be written down in advance:

beta_yee = (2/dx) * asin( (dx/(c dt)) * sin(pi f0 dt) )

With the mesh these runs actually use, dx = 2.6666666666666667e-4 m and dt = 5.084199652082656e-13 s (exactly 0.99 of dx/(c sqrt 3)), at f0 = 5.827786408 GHz:

| quantity | value |
|---|---|
| c dt / dx, the Courant number | 0.5715767664977266 |
| its product with sqrt 3 | 0.9899999999999949, so dt is exactly 0.99 of the 3-D diagonal limit |
| k0 | 122.14137132204472 rad/m |
| beta_yee | 122.14500689753774 rad/m |
| beta_yee / k0 | 1.0000297653076404, that is +29.8 ppm |

Under P2 the expected reading is beta/k0 = 1.000030; under P1 it is 1.006264. They are 0.62 % apart while the measurement being tested resolves 0.0145 % (§15.3). The separation is 43 times the resolution, which is what makes this worth one 29-minute run rather than another window study.

### 17.3 One caveat, stated before the run

The reduction to the one-dimensional line is exact only if the transverse structure is trivial. The builder refuses n_clean below 1 (`emfit/studies.py:3057`, and again at `:3090`), so the widest strip that does not touch the lateral matched layer is n_strip 46 with n_clean 1: ny stays 60, one clear cell on each side, the matched layer untouched, and the V column sits 23 cells from either strip edge. Edge fringing therefore perturbs the ideal answer by an amount this document does not bound analytically. That is why the thresholds in §17.5 are 0.05 % and 0.30 % and not 1 ppm: they sit at least an order of magnitude above any plausible fringing effect at a sample 23 cells from an edge across a 1.6 mm gap, and 10 to 12 times below the effect being tested.

### 17.4 The run

Identical to the vacuum long run in every respect except the strip cross-section. One thing must change with it: `w` is checked against n_strip times cell and the builder raises when they disagree by half a cell or more (`emfit/studies.py:3105-3112`), so w has to be passed as 1.2266666666666667e-2 m. Beyond that guard the strip width feeds only the modal mode-plane solve and the closed-form reference (`studies.py:3544`, `:3565`, `:3697`, `:4265`); it never enters the FDTD update or a port normalisation.

| parameter | vacuum long run | this run |
|---|---|---|
| eps_r | 1.0 | 1.0 |
| n_strip | 12 | 46 |
| n_clean | 18 | 1 |
| w | 3.2 mm | 12.2666666667 mm |
| nx / ny / nz | 440 / 60 / 33 | 440 / 60 / 33 |
| n_pml / n_ref | 6 / 1 | 6 / 1 |
| stations | 406, cells 18 to 423 | unchanged |
| warm / acc | 2400 / 1350 | unchanged |
| source | lumped current across the strip width | unchanged |
| dump | dump_epsr1_long.npz | dump_ppw_long.npz |
| estimator | two-wave on V, cell, n_strip 12 | same, with n_strip 46 |

Cell, dt, f0, port plane, PEC ground, PEC lid and lateral matched layers are all unchanged. Wall clock near 1750 s on the evidence of the vacuum run's own log. Foreground, one progress line every 25 of the 3750 steps with elapsed time and estimate, restartable by relaunching the same command, output under temp/sheet-large/host_runs/.

### 17.5 Predictions and decision, fixed now

P1, the extraction is responsible. beta/k0 measures 1.0063 +/- 0.002, the same +0.63 % as the vacuum microstrip run, so the deviation from beta_yee is at least 0.30 %. Under P1 the signature already recorded in §15.6 must reappear on a field with no transverse structure at all: abs(B/A) above 0.005, rms above 2 %, a U-shaped residual, and a decay of order 1.7 Np/m that the geometry cannot produce.

P2, the discretised cross-section is responsible. beta/k0 measures 1.00003 +/- 0.0005, so the deviation from beta_yee is at most 0.05 %, with abs(B/A) at most 0.002, rms at most 0.5 %, and alpha at most 0.2 Np/m.

Decision, in this order and no other:

- deviation of beta from beta_yee at most 0.05 % means P2;
- deviation at least 0.30 % means P1;
- anything between means inconclusive, with no extension without new authorisation and no further window work.

Reported alongside and not decisive: alpha, abs(B/A), rms, and whether the residual is U-shaped. One combination must be flagged rather than smoothed: a P2 beta together with an alpha of order 1.7 Np/m would mean the loss is not transverse, which is a separate defect in the same class as §15.6 and would be reported as such.

### 17.6 My prediction, on the record

P1. In a homogeneous medium a microstrip is exactly TEM, so beta equals k0 at any width, and +0.63 % cannot be geometry-driven in the continuum limit. The counter-argument, and the reason this test is worth the run: the staircase edge of a 12-cell strip carries a field singularity, the discrete capacitance per unit length near that edge is resolved crudely, and the discrete product of L and C equals mu epsilon only in the one-dimensional limit. That argument is precisely what the parallel-plate case tests. If it holds, P1 is wrong and the mesh is the suspect.

### 17.7 What each outcome means for the numbers

P1: no epsilon_eff this tool has produced measures the line. Every published value is then a property of the extraction, the fix is in the extraction, and the mesh is not implicated.

P2: +0.63 % on beta at eps_r = 1 becomes a measured property of this cross-section at this cell size. It is the same order as the 2.0 % disagreement with openEMS, the mesh becomes the prime suspect, and mesh refinement returns to the table as an operator decision. It is paused by §13.6 and this document does not un-pause it.

---

## 18. Change log

- **v1** (26 Nov, commit `12340f2`): §1–§12 — the investigation as it stood: arbiter test, ruled-out table, known-answer recovery, lever arm, source dependence, two anatomies, current picture, predictions, retractions, parked items, exact configuration.
- **v2** (26 Nov): §13 added after review — §9's first prediction corrected and split (13.1); "settled to seven digits" formally withdrawn (13.2); experiment admission rule (13.3); predefined numeric pass/fail for both runs in flight, plus discriminator D1 (13.4); three-track separation (13.5); constraints (13.6). No measurement was redone and no number changed.
- **v3** (26 Nov): §15 added after both long runs returned - D1 gives E2 supported and LABEL B; the pre-registered plateau test fails on its own rms clause, so S3 (no plateau) rather than S2; the published 3.5655 is retracted as a measurement of the line and its replacement is not established; alpha, the absent standing wave and the U-shaped residual are recorded as unexplained. §16 added (pre-registered complex-gamma re-analysis, R1/R2/R3). §17 added (pre-registered parallel-plate known-answer test, P1/P2, thresholds 0.05 % and 0.30 %). Change log renumbered from 14 to 18 so that it stays last. No section from 1 to 13 altered.

## 19. Lateral box size: the y-boundary bias, measured (three vacuum + three microstrip runs)

### 19.1 Why

Section 4 left a 0.63 % anomaly (measured beta/k0 = 1.0063 in vacuum) that survived every
candidate explanation and was eventually attributed to the lateral (y) box being too tight
(n_clean = 18 cells between the strip edge and the PML). That attribution had never been
measured. This section measures it by receding the lateral boundary and watching the
extracted propagation constant converge.

### 19.2 Method

Single driver, `temp/sheet-large/host_runs/boxstudy.py`, one geometry family, one estimator.
Box width scales as `ny = 2*n_pml + n_strip + 2*n_clean` (n_pml = 6, n_strip = 12), so the
clearance is `n_clean`; the monitor node sits at `iy_node = n_pml + n_clean + 5`. Fixed:
nx = 440, nz = 33, 406 stations (cells 18..423), warm-up 2400 steps, accumulation 1350 steps.
`ms60` is bit-identical to `base` except for the substrate (`--eps-r 4.4`, module default
`emfit.studies.MS_EPS_R`), which makes it a direct A/B control.

Estimator: the frozen registered one (`box_verdict.py`, unmodified) -- voltage
`V(x) = -sum_{k=0..5} Ez(station, iy_node, k) * cell`, two-wave fit over window 257..393.
Two fit-free companions are recorded in the same pass: `bph` (slope of the unwrapped phase)
and `bphls` (local phase slope). Three estimators, so that no conclusion rests on the fit
alone.

### 19.3 Gate: does the new driver reproduce the production number?

The published record is `dump_ms44_long.npz` (383 stations, cells 18..400), re-derived here
to 3e-8 and matching line 452 exactly (eps_eff = 3.557270, rms 8.300 %).

`ms60` gives beta/k0 = 1.88650285 against the production run's 1.88607258: **+0.0228 %**,
i.e. 460 ppm in eps_eff, against a pre-registered gate of 0.05 %. Gate passed. The residual
is consistent with the different x-extent (406 vs 383 stations), which shifts the fit window.
Two vacuum anchors (`base`, `wide`) were reproduced to 1e-9 during the estimator port, so the
port itself is not in question.

### 19.4 Results

| run | ny | clearance | beta (rad/m) | beta/k0 | eps_eff | alpha (Np/m) | rms % | sigma_beta | y-scatter |
|---|---|---|---|---|---|---|---|---|---|
| base (vacuum) | 60 | 18 | 122.88336 | 1.0060749 | — | 1.941 | 2.041 | 0.166 | — |
| wide (vacuum) | 96 | 36 | 122.18928 | 1.0003922 | — | 1.256 | 1.325 | 0.108 | 1501 ppm |
| ms60 | 60 | 18 | 230.42005 | 1.88650285 | 3.5589 | 7.757 | 8.184 | 0.678 | 52.4 ppm |
| ms96 | 96 | 36 | 229.60464 | 1.87982693 | 3.5337 | 5.459 | 5.831 | 0.482 | 52.8 ppm |
| ms144 | 144 | 60 | 229.50228 | 1.87898888 | 3.5306 | 5.166 | 5.528 | 0.457 | 272 ppm |

(`ms144`: 6056 s, dump 188,689,515 B. A `lid` variant with nz = 66 was also run for the
section 4 question; it is not part of the box law and is not quoted here.)

Changes in beta, under the three estimators:

| step | fitted | phase slope | local slope |
|---|---|---|---|
| 60 -> 96 | -0.3539 % | -0.4811 % | -0.3204 % |
| 96 -> 144 | -0.0446 % | -0.1049 % | -0.1757 % |
| **60 -> 144** | **-0.3983 %** | **-0.5855 %** | **-0.4955 %** |

The step shrinks by a factor 7.9 for a clearance growth of 1.67x. The vacuum box, for
comparison, shrinks its step by 15.5x over the same clearance ratio.

### 19.5 The convergence law, and the assumption it falsifies

A three-parameter law `R(c) = R_inf + A * c^-p` on R = beta/k0 fits the three microstrip
points exactly (3 points, 3 parameters, **0 degrees of freedom**):

    p    = 2.8246
    R_inf = 1.878729631
    eps_eff_inf = R_inf^2 = 3.5296
    R(c = 108) predicted = 1.878779  (+115 ppm over ms144)

Two honesty clauses attach to this number.

First, the exponent is an interpolation, not a measurement: with zero degrees of freedom the
functional form is an assumption. The pre-registered fourth point (ny = 240) is what would
turn p into a measured exponent.

Second, and worse, my pre-registered branch brackets were themselves derived from the
*vacuum* convergence exponent (which implies p ~ 3.95). The data returned
R(144) = 1.87898888, which lies **below** the lower edge of the P1 bracket (1.8792) by
2.11e-4, i.e. 0.021 % in beta/k0. So the pre-registered outcome is **P3**: the bias falls
faster than a c^-4 law permits. The correct reading is not that the box is worse than
hoped; it is that **the c^-4 exponent does not transfer from vacuum to the microstrip, and my
bracket was wrong because it assumed that it would.** The third point earned its 6056 s by
falsifying that assumption.

### 19.6 Verdict

**The lateral box is no longer the limiting error.**

- Registered number: eps_eff = 3.5306 at ny = 144; the fitted law puts the infinite-box limit
  137 ppm lower (3.5296).
- Estimator spread on the same correction: the three estimators disagree by 4000-5900 ppm per
  row, so eps_eff (true) sits in **3.517 - 3.531**.
- The box residual at ny = 144 (<= 137 ppm) is thus ~40x smaller than the estimator
  systematic (4000-5900 ppm). Further box enlargement buys nothing measurable.

Consequences:

- Line 452's eps_eff = 3.557270 is a *ny = 60* number and is biased high by **+0.80 %**
  (+1.16 % on the fit-free estimators' reading). It is left in place as the published record;
  the corrected value is 3.531.
- Against the references the gap narrows from +2.02 % to **+1.22 %** versus openEMS (3.4870)
  and from +1.53 % to **+0.74 %** versus Kirschning-Jansen (3.5038) -- or +0.86 % / +0.38 %
  at the low end of the estimator band. **The box explains ~0.8 percentage points of a ~2
  percentage point disagreement. Roughly 1.2 pp is genuine and remains unexplained.**

The section 4 vacuum anomaly behaves correctly under the same treatment: beta/k0 goes
1.0060749 -> 1.0003922 as the clearance doubles, i.e. the vacuum converges onto the Yee value
(1.00002977) from above, as a wall-loaded guide should.

### 19.7 One unregistered observation (reported, not claimed)

alpha falls monotonically with wall clearance: 7.757 -> 5.459 -> 5.166 Np/m, a drop of 33 %.
That is what wall loading of a lossy-ish mode would look like, and it is the first time alpha
in this project has moved in a physically interpretable direction. But it was **not**
pre-registered, and the residual rms (7.8 % at ny = 60) is of the same order as the effect
being discussed, so it is recorded here as an observation and not as a result.

### 19.8 What this section does not do

- It does not make the microstrip rows fit. Every microstrip row here, including ms144, has
  rms 5.5-8.2 % against this project's <= 2 % fitness gate. The *differences* between rows
  are credible (three independent estimators agree on sign and magnitude order); the
  *absolute* eps_eff inherits the unfit.
- It does not resolve the estimator systematic. That is now the dominant error in the whole
  microstrip chain and it is attacked (if at all) by improving the model along x, not by
  making the box bigger.

### 19.9 Section 17 is VOID (my defect)

The plane-parallel-plate test pre-registered in section 17 cannot work in this codebase, and
the run `dump_ppw_long.npz` is recorded as **VOID**. The lateral boundary is PEC and Ez is
tangential to it, so a y-uniform TEM mode is not representable at all. The dump shows exactly
that: at station 300, |Ez|^2 = 0 at both walls, maxima at iy = 7 and iy = 53, and 0.63 of the
peak at the centre -- an edge-loaded ridge mode, not a parallel plate. My section 17.3 caveat
that fringing would be "small" was wrong by a factor ~130. Nothing in section 17's outcome
survives; the test is withdrawn rather than reinterpreted.

## 20. The estimator, not the box: source near-field, model class, and a retraction

### 20.1 Question

Section 19 corrected eps_eff by 0.80 %, but every microstrip row still fitted at 5.5-8.2 % rms
against a <= 2 % fitness gate. Two hypotheses were on the table: **H1**, the lumped source leaks
power / radiates into a continuum that a two-wave model cannot represent; **H2**, the model is
missing a third discrete (evanescent) mode. Post-processing only -- no FDTD run -- on the
already-existing dumps.

### 20.2 Method, and an independent check of the reduction

Matrix pencil (Prony/ESPRIT class) on the complex along-x profile V(x), pure numpy, poles left
unconstrained. This is a deliberately different estimator from the registered nonlinear two-wave
fit, so before anything else it was checked against it: the reduction
`V(x) = -sum_{k=0..5} Ez(x, iy_node, k) * cell` re-implemented from `box_verdict.py` reproduces
the registered beta on all four dumps to **+0.03 / -0.02 / -0.00 / -0.01 ppm** (base, ms60, ms96,
ms144). The reduction and the fit window are therefore not the problem.

Two scripts: `temp/sheet-large/host_runs/estimator_probe.py` and `estimator_probe2.py`, with
output in the matching `.txt` files.

### 20.3 The 8 % residual is a model class, not missing physics -- but that does not rescue it

**Within the registered window (cells 257..393)**, two *unconstrained* complex poles describe
V(x) to **0.372 % rms on ms60**, against the registered fit's **8.184 %** -- a factor 22 with the
same number of modes. (`base` 0.031 %, `ms96` 0.385 %, `ms144` 0.380 %.) The principal pole
barely moves: ms60 beta 230.42005 -> 230.37672 (**-188 ppm**), alpha 7.757 -> 7.826 Np/m.

So the <= 2 % gate is passable after all, by relaxing the constraint -- and that is the whole
of the good news, because of what does the absorbing. The freed second pole comes out at
Re(gamma) = **-15.3 Np/m**, Im = -233.4: a *growing* wave, ordered wrong for a passive
structure, i.e. an unphysical companion. Its amplitude is only 0.6 % of the forward wave, but a
0.6 % term with a 15 Np/m trend is exactly what a decaying continuum looks like when it is
squeezed into two exponentials.

**Recorded consequence.** The standing caveat that every microstrip row fits at 5.5-8.2 % is a
property of the *constrained* estimator, not of the field. It must not be repeated as "the field
solver does not fit". It is also not evidence of correctness either way: an rms of 0.4 % here is
bought with an unphysical pole and therefore proves nothing about eps_eff.

### 20.4 The third mode (H2) is not a physical mode

M=3 on the registered window produces a pole that is not evanescent at all: beta/k0 ~ 1.99-2.02
with 30-43 % of the principal amplitude (ms60: Re gamma = +15.3, Im = +243.0, |A2/A1| = 0.43;
ms96: +11.0, +246.2, 0.30; ms144: +13.9, +245.0, 0.30). Its decay rate is not box-invariant
(15.3 / 11.0 / 13.9 Np/m across ny = 60/96/144), and admitting it **splits the principal pole**:
ms60 beta moves 230.377 -> 225.386 (-2.2 %), vacuum moves 122.949 -> 124.152 (+1.0 %).

On the full 406-station record there is no model order at which the principal pole is stable:
successive-M drift is 1e3-6e4 ppm all the way to M = 5 (ms60: 230.320, 237.005, 222.689,
227.017, 226.695 for M = 1..5). Classic near-degenerate-pole ill-conditioning. **H2 is not
supported and no 3-mode decomposition from this work is quotable.**

### 20.5 H1 is supported, by spatial signature rather than by fit quality

Four contiguous 101-station blocks, M=2 pencil per block, independent fits:

| variant | block 1 beta | block 2 | block 3 | block 4 | span (ppm) |
|---|---|---|---|---|---|
| base (vacuum) | 123.666 | 123.060 | 122.985 | 122.944 | -5836 |
| ms60 | 230.714 | 230.448 | 230.421 | 230.347 | -1591 |
| ms96 | 230.055 | 229.759 | 229.547 | 229.544 | -2218 |
| ms144 | 230.048 | 229.645 | 229.387 | 229.452 | -2590 |

In every variant the nearest block has the **highest** beta and the **lowest** alpha, alpha rises
monotonically outward, and |A2/A1| falls from 0.020-0.039 in block 1 to 0.005-0.011 in block 4.
A probe near-field must weaken with distance from the feed; this does, in all four geometries,
with the right ordering in eps_r. The drift is also far larger in vacuum than in the microstrip,
which is what a weakly guided mode's near field would do. **This is the H1 signature and it is
the reason the drift is not a bug.**

### 20.6 The section-19 box scaling survives, independently

The fifth block result is the important one. Taking only the **far block (stations 303..405)**, where
the near-field is weakest, and running M=2 there alone, the ny-deltas come out

| delta (ppm) | registered | far-block M=2 | full-record M=1 | difference |
|---|---|---|---|---|
| 60 -> 96 | -3538.8 | -3483.2 | -3204 | 56 ppm / 335 ppm |
| 96 -> 144 | -445.8 | -401.5 | -440 | 44 ppm / 6 ppm |
| 60 -> 144 | -3983.0 | -3883.2 | -3643 | 100 ppm / 340 ppm |

Two independent estimator/record choices land within **340 ppm** of the registered deltas (worst
case; the far-block values agree to 44-100 ppm).
The scaling is therefore not an artefact of the fit window, and the sign and ordering are
estimator-independent. d(60->144) = -3900 +/- 100 ppm stands. Box bias at ny = 60 is **0.39 % in
beta, 0.78 % in eps_eff**, as section 19.6 said.

What does *not* survive: the magnitude table. The same three deltas under the unconstrained
full-record M=2 pencil read -20430 / -1364 / -21766 ppm -- 5x too large, because that fit's
second pole carries 60 % of the amplitude on the full record (|A2/A1| = 0.5997 for ms60 versus
~1e-3 inside the window). Full-record M>=2 is actively harmful; the safe recipes are M <= 2 on
stations >= ~250, or M = 1 on the full record.

### 20.7 Retraction: the convergence law of section 19.5

`p = 2.8246`, `R_inf = 1.878729631` is an **exact three-point interpolation of the registered
estimator on the 137-sample window, and nothing more.** It is not a transferable law. Refitting
the same functional form to the same three geometries under a different (estimator, record) pair
gives p = 3.8193, R_inf = 1.897747, eps_eff_inf = 3.6014 -- a **+10122 ppm** shift in the
intercept.

That shift is not a script defect, and the control proves it: on `dump_ms44_long.npz`, M=2
restricted to cells 257..393 reproduces the published value to **-56 ppm**, while the same
estimator on the full 383 stations moves by -27011 ppm. Estimator effect inside the window ~56
ppm; record effect ~27 k ppm. The intercept is hostage to the near-field, so **section 19.6's
"box residual <= 137 ppm at ny = 144" is withdrawn.** The method's resolution along x is
100-300 ppm, not 137, and the honest statement is a bound at ~300 ppm (0.06 % in eps_eff).

### 20.8 What changes and what does not

- **eps_eff = 3.531 stands** (band 3.517-3.531 from the three estimators). The near-field bias on
the *differences* is bounded at 100-340 ppm, and the absolute value was always quoted to no
better than 0.15 %.
- **The comparison to the references stands**: +1.22 % versus openEMS 3.4870, +0.74 % versus
Kirschning-Jansen 3.5038; +0.86 % / +0.38 % at the low end of the band.
- **alpha is not attenuation.** It rises monotonically with x in all four runs, and it is
  1.4-2.0 Np/m in a vacuum box with no loss mechanism whatsoever. Any quoted alpha in this
  project so far is a model-class artefact, not dissipation.
- **The box is closed as a line of enquiry.** The limiting error is now the along-x extraction,
  and enlarging the box further cannot address it.
- **The box law's exponent** is not measured, was never measured, and would need both the fourth
  grid point (ny = 240) *and* a near-field-aware estimator to be measured. Recorded as such.

### 20.9 Open question handed to the theory review

Should the along-x extraction model be a **mode sum** at all? The evidence says the profile in
the measurement window is well described by two exponentials plus a decaying residual whose
spatial footprint is 100+ stations and whose weight scales with eps_r -- i.e. the aperture
near-field of the lumped source, not a bound mode. If so, the correct estimator is a
near-field-plus-guided-mode model (current-sheet / aperture field), which would set eps_eff
from the guided pole alone and leave the companion free with a *predicted* rather than a fitted
decay. That is a modelling decision, not a measurement, and it is put to the theory review
rather than assumed here.
