# C6 mesh-convergence plan - pre-registration (LOCKED)

Status: LOCKED. The theory engineer reviewed this document in draft and returned a conditional acceptance with six decisions. Those decisions are applied throughout, the resulting text is locked, and only the coarse level of section 3 is authorised under it. A pre-registration that is locked is a gate: no threshold, estimator, window or level in it may be moved after a number has been seen, and any change requires a new or explicitly amended pre-registration.

The six decisions, and where each one landed. The tone mechanism is accepted, so section 6 now separates the pulse parameter from the analysis bin the record determines. The record lengths are accepted as declared, with verification of what the solver actually used, so section 3 and section 11 now require the record to be read rather than the plan to be trusted. The acceptance statistic is corrected from study_beta to eps_eff, because at a fixed analysis frequency a relative change in beta appears at twice that relative size in eps_eff, so section 8 now compares eps_eff with eps_eff. The disqualified estimator is admitted for mesh sensitivity only, and what a result from it can and cannot mean is written into section 7. The four open decisions are closed in section 12: n_clean stays 30, there is no fourth rung, and there is no near-threshold discretion. Only the coarse level is authorised until its record has been checked.

## 1. What this document gates

This document gates one claim only: that the movement of eps_eff between clearance rungs is resolved above discretisation error, rather than being a property of the grid it was measured on. To gate that claim it fixes, in advance, two mesh levels, the estimator, the acceptance statistic, the falsifier, the evidence that may not be reused, and the decisions that were open at review. It authorises nothing else.

Three limits of the claim are fixed here and are not negotiable once a number has been seen. First, the study examines n_clean = 30 only. It cannot establish mesh independence for every point of the n_clean 30/45/60 ladder; extending it to other clearances needs additional matched mesh evidence at those clearances, which this document does not authorise. Second, two levels are compared, so what is measured is the movement between those two resolutions under the specified estimator, not an asymptotic convergence order. Third, the coarse level is authorised under this document as soon as it is locked, and the medium level is not: the medium level may be launched only after the completed coarse record has been checked against every prerequisite in section 11. Level fine in section 3 is pre-registered and is not authorised at all.

## 2. Why the question is open

The stored C6 residual spans 1471 to 2340 ppm over the nc30, nc45 and nc60 series. A window objection has been raised against that number: the same estimator moves by 2031 to 3470 ppm across windows. The two ranges do not agree, and neither range is by itself a statement about convergence, because no cell size in either series has been shown to be small enough for the residual to be mesh independent. Until the residual is shown to be stable under refinement, both ranges remain equally consistent with a physical effect and with a discretisation artefact. That is the question this plan addresses, and it is the only question it addresses.

## 3. The three levels

| Level | cell (m) | n_sub | n_pml | n_strip | n_clean | ny | nz | nx | stations | span (mm) | n_acc | dt (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| coarse (K = 6) | 2.6666666666666667e-04 | 6 | 6 | 12 | 30 | 84 | 33 | 440 | 18..423 (406) | 108.000 | 3375 | 5.084199652082656e-13 |
| medium (K = 12) | 1.3333333333333333e-04 | 12 | 12 | 24 | 60 | 168 | 66 | 880 | 36..846 (811) | 108.000 | 6750 | 2.542099826041281e-13 |
| fine (K = 24) | 6.6666666666666667e-05 | 24 | 24 | 48 | 120 | 336 | 132 | 1760 | 72..1692 (1621) | 108.000 | 13500 | 1.271049913020640e-13 |

Level fine is pre-registered and is NOT to be run. It is listed so that the ladder has a defined top rung and so that nobody later runs it without noticing it was excluded on a stated cost.

Every row satisfies ny = 2*n_pml + n_strip + 2*n_clean, which gives 84 for the coarse level, 168 for the medium level and 336 for the fine level. nz and nx scale with K in the same proportion, and the station window spans 108.000 mm at every level. The coarse row's ny = 84 is the value the existing nc30 variant already carries, so this table is self-checked against a record rather than asserted.

The record length is set by the accumulation count, not by the step count. The accumulation count n_acc is the number of samples of the recorded signal over which the analysis bin is defined, that is the step count less whatever warm-up the driver discards; the values in the table are the intended values, and section 11 requires the value the solver actually used to be read from the completed record. Because dt halves as n_acc doubles, the analysed duration is preserved: 3375 x 5.084199652082656e-13, 6750 x 2.542099826041281e-13 and 13500 x 1.271049913020640e-13 all give 1.7159173825778e-9 s, agreeing to within 1.9e-14 relative. Since the analysis frequency is a discrete bin of that duration (section 6), the three levels share a common analysis bin. Those products are arithmetic on the declared dt values. They are recorded here as an expectation, not as a verification, and they are not to be reported as though they had been read from a run.

## 4. The cost

The wall-clock figures below are the ones already on record. They are quoted, not recomputed.

- Medium level: 24323 s measured (solve mesh-k12-nc18, 6 h 45 m).
- Coarse level: about 1300 s projected, about 22 min, from 8x fewer cells and about 0.43x the steps of the medium run.
- Fine level: about 108 h projected, about 4.5 days. Not run.

The coarse and fine figures are projections and are labelled as such; they assume cost scales as cells x steps. The medium figure is a measurement. It must not be quoted as a projection, and the coarse figure must not be quoted as a measurement. The coarse figure in particular is a projection made before the run; once the coarse run exists, its duration is what its own log says, and the projection is retired rather than restated.

## 5. What is held fixed

Only the discretisation changes between the levels. The following are held at identical values at every level, so that a difference between levels can be attributed to cell size and to nothing else.

- The computational box.
- The PEC strip, twelve cells wide, 3.2 mm in physical units.
- The clearance, 8.0 mm, quoted at n_clean = 30.
- The relative permittivity, eps_r = 1.
- The PML thickness, n_pml cells at each level, as encoded in the level table.
- The port width, 1.86667 mm.
- The station window, 4.800 to 112.800 mm, a span of 108.000 mm.
- The physical duration of the recorded signal, 1.7159173825778e-9 s within 1.9e-14 at every level.
- The analysis frequency: one common value, 5.827786408327 GHz as verified from each record. Both levels are evaluated at that same fixed frequency; it is never re-derived per level, and the pulse parameter is never substituted for it.

Only the discretisation changes. None of the items in this list may be adjusted between levels, and an adjustment to any one of them voids the comparison.

## 6. The analysis frequency

Two distinct frequencies are in play and they must not be confused. The excitation carries a pulse-frequency parameter, 5.83 GHz, which sets the shape of the source wavelet; it is not a measurement of anything the run produces. The analysis frequency is a discrete bin of the recorded span, obtained by rounding a nominal 6.0 GHz target to an integer number of cycles across the record, and it is 5.827786408327 GHz at the record lengths declared in section 3.

Campaign A and Campaign B use the same nominal pulse-frequency parameter and the same default analysis-frequency target. Their recorded time spans differ, causing the default frequency-bin selection to produce different analysis frequencies. Campaign A's 6.1464934775 GHz is therefore a different analysis bin, not evidence of a different physical excitation frequency. It is inadmissible for this matched mesh comparison because the comparison requires a common analysis frequency.

The analysis frequency is to be read from the record of each run, not typed from this document into a command line: the number here is a check, not an input. It is never replaced by the pulse parameter, 5.83 GHz, merely because 5.83 GHz is the quantity the source is specified by.

## 7. The estimator

This is study_beta = fit_beta(n_wave=2): the same estimator, applied to the same station window, with the same n_wave, at every level. It is the estimator already used for the stored C6 series and defined at emfit/studies.py:4337-4339 and emfit/studies.py:4495-4496. No second estimator is introduced, and no estimator is chosen after the numbers are seen.

The study measures mesh sensitivity of the declared study_beta extraction procedure. It does not establish that the extracted propagation constant is unbiased or physically correct.

That estimator is the lossless whole-record fit, the one Q2 disqualified as an estimator of truth. It is used here because it is the only estimator both meshes shared a code path for, and because a mesh comparison asks whether the same estimator moves with the mesh, not whether it is unbiased. Every result drawn from this ladder must restate that a stable estimator can still be a biased one.

A study that changes the estimator between levels measures the estimator, not the mesh.

No secondary or diagnostic estimator is part of this pre-registration. A far-window comparison was considered and is not adopted here. If one is reported at all it is descriptive only, it cannot rescue a failed primary comparison, and it would first have to be frozen by amendment, with its physical window and its fitting procedure fixed, before the run it describes.

## 8. Acceptance threshold

Threshold: Delta_mesh = 147 ppm, where Delta_mesh = 10^6 x |eps_eff,medium - eps_eff,coarse| and both eps_eff values are taken at the one common analysis frequency of section 6. The factor 0.1 is a convention adopted here and not a quantity derived from the data, and it is fixed before any run is launched: 147 ppm is 0.1 x 1471 ppm, where 1471 ppm is the smallest residual in the stored series.

The comparison is made directly in eps_eff, not in study_beta. At a fixed analysis frequency eps_eff = (beta/k0)^2, so a relative change in beta appears at twice that relative size in eps_eff: a 147 ppm movement in study_beta would be about 294 ppm in eps_eff, roughly 20 percent of the smallest residual in the stored series rather than the 10 percent that the factor 0.1 is meant to buy. Comparing eps_eff to eps_eff removes that factor of two from the argument. A comparison in study_beta with a threshold near 73.5 ppm would have been equivalent and was considered; the direct comparison in eps_eff is preferred because it carries no conversion.

The criterion is a difference, not a level. The two-level mesh-sensitivity criterion is satisfied only if Delta_mesh is at or below 147 ppm and is not satisfied if it is above 147 ppm. If it is not satisfied, the residual is not admissible as a physical result and this plan has failed its own test. The threshold is not to be relaxed after the medium run in order to pass it, and 147 ppm is not to be restated as 150 ppm or as 195 ppm once the numbers are seen.

## 9. The falsifier

If Delta_mesh at n_clean = 30 exceeds 147 ppm, then the rung-to-rung movement of eps_eff is not resolved above discretisation error, and the clearance ladder is withdrawn as a convergence claim. In that case the declared mesh-sensitivity criterion was not satisfied. The only salvageable claim in that case is section 5 of c12_clearance_plateau.md: the single-step collapse from n_clean 18 to 60 is 10190.535 to 11050.636 ppm, at least 69 times the threshold, and it survives a discretisation movement of the size this ladder would then have measured.

The threshold is the trigger. The collapse is what survives the failure, not what defines it. A falsifier that can be argued away after the fact is not a falsifier.

## 10. Prior evidence, not admissible

Six pieces of existing evidence bear on this question. None of them is admissible under this pre-registration, for the reasons given.

- The 2x halving that already exists (solve mesh-k12-nc18, 24323 s, cell 1.3333333333333333e-04 m, nx 880 ny 120 nz 66, stations 36..846). It is geometrically a true halving: the cell ratio is exactly 2.000, the cell count is exactly 8x, the PML is held in physical units (ny 120 = 2*12 + 24 + 2*36), and the station window is the same physical window, 4.800 to 112.800 mm in both. It reported eps_eff = 1.015062597471909. Note that it is the n_clean 18 point at 2x mesh, that is 36 cells of 1.3333333333333333e-04 m and ny 120; the medium rung of section 3 is the n_clean 30 point on the same mesh, 60 cells and ny 168. The two share a mesh and differ in clearance, 4.800 mm against 8.000 mm, so neither substitutes for the other. The existing run is also inadmissible as a member of this ladder, for the reason in the next bullet.
- The analysis-frequency mismatch. The 2x run is analysed at 5.827786408327 GHz; the only coarse record that carries numbers, tools/host/c9/out/pulse_pml_capture.npz, is analysed at 6.1464934775 GHz, 5.47 percent away, because a shorter span puts the default target in a different bin (section 6). The apparent delta, -296.5 ppm of 1 and -1.96 percent of eps_eff-1, cannot be attributed to the mesh when the two records were not evaluated at a common analysis frequency. The frequency-matched coarse record does not exist.
- The solves/legacy/box3d__base.json manifest. It carries no betas. The source log and the 79 MB npz behind it have been deleted, so its number can be neither re-derived nor re-examined.
- The 623902515-byte npz. It has been deleted, its verdict is null, and a null verdict is not evidence in either direction.
- The +6074.86 ppm control. It is not in the repository, so it cannot be re-run, inspected or cited.
- The --window-mm 68.5333333:104.8 and 514:786 invocations. Neither describes the stored stations 36..846, so records produced under them are not measurements over the window this study uses.

The consequence is not that the 2x run is wrong. The consequence is that none of these records can carry the convergence claim, and a plan that leaned on them would be reporting its conclusion before the measurement.

## 11. Prerequisites

Before any rung is run, the following must be in place; and before any study_beta or eps_eff is extracted from a completed rung, the record itself must be checked.

1. Wall-clock budget: about 22 min projected for the coarse level and 6 h 45 m measured for the medium level. The coarse rung must be completed and checked before the medium rung is launched. Neither figure includes queueing, and the coarse figure is a projection that the coarse run's own log replaces.
2. The sha256 of run.log for each run, recorded and stored alongside that run, so that the record can be shown to be the record.
3. The geometry of the dump checked against section 3 before anything is measured from it: ny and nz as tabulated, and a station window spanning 108.000 mm. A dump that fails either check is discarded, not corrected.
4. The record verified from itself, and the verification recorded, before any extraction: the effective accumulation count the solver actually used; the actual physical duration of the record under the solver's own sample-count convention; the actual dt; and the analysis frequency read from the completed record together with its difference from the declared 5.827786408327 GHz. The analysis frequency must not be calculated from the planned accumulation count and then reported as though it had been verified from the run.
5. A written note of which rung was run, on which machine and when, made before the numbers are looked at.

## 12. Decisions closed at review

These four questions were open in the draft. They are answered here, on the record and before the runs, and no result reopens them.

1. Whether the 0.1 factor in section 8 is the right rule at all. It stands, as a predeclared convention of engineering and not a theorem and not a measured property. The alternatives on the table were an absolute 195 ppm and the 150 ppm repeatability of the existing series; neither replaces 147 ppm, and 147 ppm is not to be restated as either of them after the numbers are seen. What the factor is applied to is fixed by section 8: the comparison is made in eps_eff, so that the factor of two between study_beta and eps_eff cannot silently halve the criterion.
2. Whether the disqualified estimator may be used as a cross-check. It may, for this question only. Its disqualification was as an estimator of physical truth, which does not prevent its consistent use to test numerical sensitivity to mesh refinement. Section 7 states the limit of what a result from it can mean, and every report of such a result must repeat that limit.
3. Whether n_clean stays at 30 as pre-registered or drops to 18. It stays at 30. The effect is larger at n_clean 18 and therefore easier to resolve, but the objective is the residual at the clearance the present claim rests on, and 18 would answer a different and easier question. The 18 point may be investigated later; it does not replace the registered comparison. The cost figures in section 4 are quoted at 30.
4. Whether a fourth rung exists. It does not, under this pre-registration. If the coarse-to-medium change sits near 147 ppm, the answer will not be available from this study: level fine is pre-registered and not authorised, and running it would need a new or explicitly amended pre-registration.

Two levels do not establish an asymptotic convergence order. They establish movement between those two resolutions under the specified estimator. If the criterion is met, the correct statement is that the two-level mesh-sensitivity criterion was satisfied, and never that second-order convergence has been demonstrated. If it is not met, the correct statement is that the declared mesh-sensitivity criterion was not satisfied. There is no tolerance band, no near-threshold discretion, and no post-hoc move of the threshold in either direction.

## 13. What may not be claimed

No part of this document may be cited as evidence that the C6 residual is converged. Until both the coarse and the medium records exist and Delta_mesh has been compared with the threshold in section 8, the residual remains a number on a grid. Nothing in sections 10 or 11 may be quoted as prior confirmation, and no result from a level not run under this pre-registration may be presented as part of the ladder. If the study is not run, the correct statement is that the question remains open, not that the residual is physical. Two resolutions compared at one clearance do not establish a convergence order, and nothing here establishes mesh independence at n_clean 45 or at n_clean 60, or across the 30/45/60 ladder. Even a satisfied criterion may be quoted only as the two-level mesh-sensitivity criterion being satisfied at n_clean = 30, under the estimator and the analysis frequency of sections 6 and 7, by the amount Delta_mesh of section 8.
