# C6 mesh-convergence plan - pre-registration (DRAFT, not locked)

Status: DRAFT. This document is not locked and no run may be launched under it until the theory engineer has reviewed sections 8 and 12. A pre-registration that is not yet locked is a proposal, not a gate.

## 1. What this document gates

This document gates one claim only: that the movement of eps_eff between clearance rungs is resolved above discretisation error, rather than being a property of the grid it was measured on. To gate that claim it fixes, in advance, three mesh levels, the estimator, the acceptance threshold, the falsifier, the evidence that may not be reused, and the decisions that remain open. It authorises nothing else. In particular it does not authorise any electromagnetic run beyond the coarse and medium levels defined in section 3.

## 2. Why the question is open

The stored C6 residual spans 1471 to 2340 ppm over the nc30, nc45 and nc60 series. A window objection has been raised against that number: the same estimator moves by 2031 to 3470 ppm across windows. The two ranges do not agree, and neither range is by itself a statement about convergence, because no cell size in either series has been shown to be small enough for the residual to be mesh independent. Until the residual is shown to be stable under refinement, both ranges remain equally consistent with a physical effect and with a discretisation artefact. That is the question this plan addresses, and it is the only question it addresses.

## 3. The three levels

| Level | cell (m) | n_sub | n_pml | n_strip | n_clean | ny | nz | nx | stations | span (mm) | dt (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| coarse (K = 6) | 2.6666666666666667e-04 | 6 | 6 | 12 | 30 | 84 | 33 | 440 | 18..423 (406) | 108.000 | 5.084199652082656e-13 |
| medium (K = 12) | 1.3333333333333333e-04 | 12 | 12 | 24 | 60 | 168 | 66 | 880 | 36..846 (811) | 108.000 | 2.542099826041281e-13 |
| fine (K = 24) | 6.6666666666666667e-05 | 24 | 24 | 48 | 120 | 336 | 132 | 1760 | 72..1692 (1621) | 108.000 | 1.271049913020640e-13 |

Level fine is pre-registered and is NOT to be run. It is listed so that the ladder has a defined top rung and so that nobody later runs it without noticing it was excluded on a stated cost.

Every row satisfies ny = 2*n_pml + n_strip + 2*n_clean, which gives 84 for the coarse level, 168 for the medium level and 336 for the fine level. nz and nx scale with K in the same proportion, and the station window spans 108.000 mm at every level. The coarse row's ny = 84 is the value the existing nc30 variant already carries, so this table is self-checked against a record rather than asserted.

## 4. The cost

The wall-clock figures below are the ones already on record. They are quoted, not recomputed.

- Medium level: 24323 s measured (solve mesh-k12-nc18, 6 h 45 m).
- Coarse level: about 1300 s projected, about 22 min, from 8x fewer cells and about 0.43x the steps of the medium run.
- Fine level: about 108 h projected, about 4.5 days. Not run.

The coarse and fine figures are projections and are labelled as such; they assume cost scales as cells x steps. The medium figure is a measurement. It must not be quoted as a projection, and the coarse figure must not be quoted as a measurement.

## 5. What is held fixed

Only the discretisation changes between the levels. The following are held at identical values at every level, so that a difference between levels can be attributed to cell size and to nothing else.

- The computational box.
- The PEC strip, twelve cells wide, 3.2 mm in physical units.
- The clearance, 8.0 mm, quoted at n_clean = 30.
- The relative permittivity, eps_r = 1.
- The PML thickness, n_pml cells at each level, as encoded in the level table.
- The port width, 1.86667 mm.
- The station window, 4.800 to 112.800 mm, a span of 108.000 mm.
- The physical duration of the recorded signal.
- The analysis tone, defined in section 6.

Only the discretisation changes. None of the items in this list may be adjusted between levels, and an adjustment to any one of them voids the comparison.

## 6. The tone

The analysis tone is the Campaign B value, f0 = 5.827786408327 GHz. It is to be read from the record of each run, not typed from this document into a command line: the number here is a check, not an input.

The Campaign A value, 6.1464934775 GHz, is 5.47 percent high relative to the Campaign B tone and is inadmissible for this study. A run analysed at the Campaign A tone may not be entered into the ladder, however convenient it is.

## 7. The estimator

This is study_beta = fit_beta(n_wave=2): the same estimator, applied to the same station window, with the same n_wave, at every level. It is the estimator already used for the stored C6 series and defined at emfit/studies.py:4337-4339 and emfit/studies.py:4495-4496. No second estimator is introduced, and no estimator is chosen after the numbers are seen.

That estimator is the lossless whole-record fit, the one Q2 disqualified as an estimator of truth. It is used here because it is the only estimator both meshes shared a code path for, and because a mesh comparison asks whether the same estimator moves with the mesh, not whether it is unbiased. Every result drawn from this ladder must restate that a stable estimator can still be a biased one.

A study that changes the estimator between levels measures the estimator, not the mesh.

## 8. Acceptance threshold

Threshold: 147 ppm in ppm of 1, being 0.1 x 1471 ppm, where 1471 ppm is the smallest residual in the stored series. The factor 0.1 is a convention adopted here and not a quantity derived from the data, and it is fixed before any run is launched.

The criterion is a difference, not a level: convergence is demonstrated only if the coarse-to-medium change in study_beta, expressed in ppm of 1, is at or below 147 ppm. If the change exceeds 147 ppm, the residual is not admissible as a physical result and this plan has failed its own test. The criterion is not to be relaxed after the medium run in order to pass it.

## 9. The falsifier

If coarse and medium disagree at n_clean = 30 by 147 ppm or more, then the rung-to-rung movement of eps_eff is not resolved above discretisation error, and the clearance ladder is withdrawn as a convergence claim. The only salvageable claim in that case is section 5 of c12_clearance_plateau.md: the single-step collapse from n_clean 18 to 60 is 10190.535 to 11050.636 ppm, at least 69 times the threshold, and it survives a discretisation movement of the size this ladder would then have measured.

The threshold is the trigger. The collapse is what survives the failure, not what defines it. A falsifier that can be argued away after the fact is not a falsifier.

## 10. Prior evidence, not admissible

Six pieces of existing evidence bear on this question. None of them is admissible under this pre-registration, for the reasons given.

- The 2x halving that already exists (solve mesh-k12-nc18, 24323 s, cell 1.3333333333333333e-04 m, nx 880 ny 120 nz 66, stations 36..846). It is geometrically a true halving: the cell ratio is exactly 2.000, the cell count is exactly 8x, the PML is held in physical units (ny 120 = 2*12 + 24 + 2*36), and the station window is the same physical window, 4.800 to 112.800 mm in both. It reported eps_eff = 1.015062597471909. Note that it is the n_clean 18 point at 2x mesh, that is 36 cells of 1.3333333333333333e-04 m and ny 120; the medium rung of section 3 is the n_clean 30 point on the same mesh, 60 cells and ny 168. The two share a mesh and differ in clearance, 4.800 mm against 8.000 mm, so neither substitutes for the other. The existing run is also inadmissible as a member of this ladder, for the reason in the next bullet.
- The tone mismatch. The 2x run is at 5.827786408327 GHz; the only coarse record that carries numbers, tools/host/c9/out/pulse_pml_capture.npz, is at 6.1464934775 GHz, 5.47 percent away. The apparent delta, -296.5 ppm of 1 and -1.96 percent of eps_eff-1, cannot be attributed to the mesh. The frequency-matched coarse record does not exist.
- The solves/legacy/box3d__base.json manifest. It carries no betas. The source log and the 79 MB npz behind it have been deleted, so its number can be neither re-derived nor re-examined.
- The 623902515-byte npz. It has been deleted, its verdict is null, and a null verdict is not evidence in either direction.
- The +6074.86 ppm control. It is not in the repository, so it cannot be re-run, inspected or cited.
- The --window-mm 68.5333333:104.8 and 514:786 invocations. Neither describes the stored stations 36..846, so records produced under them are not measurements over the window this study uses.

The consequence is not that the 2x run is wrong. The consequence is that none of these records can carry the convergence claim, and a plan that leaned on them would be reporting its conclusion before the measurement.

## 11. Prerequisites

Before any rung is run, the following must be in place.

1. Wall-clock budget: about 22 min for the coarse level and 6 h 45 m for the medium level. The coarse rung must be completed and checked before the medium rung is launched. Neither figure includes queueing.
2. The sha256 of run.log for each run, recorded and stored alongside that run, so that the record can be shown to be the record.
3. The analysis tone taken from each run's own record and checked against 5.827786408327 GHz, not assumed.
4. The coarse dump checked for ny = 84 and a station span of 108.000 mm before any beta is measured from it. A dump that fails either check is discarded, not corrected.
5. A written note of which rung was run, on which machine and when, made before the numbers are looked at.

## 12. Open decisions

Four decisions remain open. They are listed here so that they are answered on the record and before the runs, not after them.

1. Whether the 0.1 factor in section 8 is the right rule at all. The alternatives put on the table were an absolute 195 ppm and the 150 ppm repeatability of the existing series. 147 ppm is close to both, and the choice between them is a choice about what the study claims, not a numerical detail.
2. Whether the disqualified estimator may be used as a cross-check. The answer changes what counts as agreement, so it must be answered before the medium run.
3. Whether n_clean stays at 30 as pre-registered or drops to 18. The effect is 3.5 to 5.4 times larger at n_clean 18 than at 60, so it is far easier to resolve there, but 18 is the wrong rung for the question being asked. The cost figures in section 4 are quoted at 30.
4. Whether a fourth rung exists. If the coarse-to-medium change sits near 147 ppm, the answer to the question will depend on the fine level, which this pre-registration does not authorise.

## 13. What may not be claimed

No part of this document may be cited as evidence that the C6 residual is converged. Until the medium run has been made and the coarse-to-medium change has been compared with the threshold in section 8, the residual remains a number on a grid. Nothing in sections 10 or 11 may be quoted as prior confirmation, and no result from a level not run under this pre-registration may be presented as part of the ladder. If the study is not run, the correct statement is that the question remains open, not that the residual is physical.
