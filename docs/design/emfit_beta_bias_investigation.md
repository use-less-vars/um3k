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

- If vacuum β → k₀ as distance from the source grows **and** microstrip ε_eff settles near 3.50,
  the whole dispute was a near-field artefact and emfit's number was right. The fix is then
  methodological: fit β only over a verified-clean station band — where "clean" means small
  rms/\|A\| *and* small \|B/A\| *and* β stable under a shift of the window — instead of one fit over a
  contaminated 25 mm span.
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
