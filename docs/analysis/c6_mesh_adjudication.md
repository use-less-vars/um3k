# C6 mesh-convergence campaign — theory-reviewer adjudication

**Status: CLOSED WITH NEGATIVE RESULT.** No convergence claim. No physical-dispersion claim. No gate pass.

## 1. The ruling

> **RULING: ACCEPT THE NEGATIVE RESULT. CLOSE THE CURRENT C6 PRE-REGISTERED CAMPAIGN.**
>
> The scientific acceptance criterion was not met. No further run is authorized under the existing pre-registration.

## 2. The decisive result

| quantity | value |
|---|---|
| `study_eps_eff` coarse (n_clean 30) | `1.005141615171335` |
| `study_eps_eff` medium (n_clean 60) | `1.0048987025453386` |
| `Delta_mesh` measured | `242.912626 ppm` |
| `Delta_mesh` declared limit T | `147 ppm` |
| excess over T | `95.912626 ppm` |
| verifier tally | 27 of 28 PASS, exit code 1 |

There is no near-threshold discretion in the locked plan; the result is an unambiguous FAIL against its registered criterion.

## 3. Structural checks are accepted, and do not rescue the result

The 27 successful checks establish that the submitted record corresponds to the declared experiment: geometry, timestep, duration, frequency, station span, hashes and preservation. The single failed check is the actual scientific acceptance statistic. These are different categories of evidence. A structurally valid experiment can produce a negative scientific result.

## 4. What may be claimed

The one approved claim statement:

> At the predeclared estimator and the common analysis frequency, the two-level mesh condition was not satisfied: the medium rung differs from the coarse rung by 242.9 ppm against a declared 147 ppm limit.

Nothing stronger follows. This result does not establish mesh convergence, second-order convergence, physical dispersion, or the accuracy of the effective-permittivity estimator. The individual epsilon values remain recorded numerical results, not validated physical quantities.

## 5. Disposition — option (a), close the route as failed

The reviewer chose option (a): close the current route as failed under its own pre-registration.

| Item | Disposition |
|---|---|
| Locked plan `docs/design/c6_mesh_convergence_plan.md` | Preserve unchanged |
| Coarse record | Retain |
| Medium record | Retain |
| Failed execution attempts (two OOM kills, exit 137) | Retain |
| 147 ppm criterion | Retain unchanged |
| Fine K=24 rung | Not authorized |
| Repeat or exploratory run under this plan | Not authorized |
| C6 convergence claim | Not established |

A future investigation is possible, but it must have a new scientific question and a new locked pre-registration. It cannot retroactively relax the 147 ppm criterion or reuse the old plan as permission to continue. The reviewer particularly discourages designing a new criterion simply to obtain a pass: the new study should investigate why the present refinement movement occurred and what engineering conclusion is actually needed.

## 6. Operational changes accepted, independent of the science

The runner changes committed as cd84c1f are accepted as operational improvements: dead-attempt debris is preserved and archived; a manifest claiming a completed, verified record whose npz is missing now causes refusal; the memory warning is better aligned with observed host behaviour. None of them changes the scientific outcome or the acceptance criterion.

## 7. Where the evidence is

| artefact | path | sha256 |
|---|---|---|
| locked plan (unchanged) | `docs/design/c6_mesh_convergence_plan.md` | `2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d` |
| medium capture record | `evidence/c6_mesh/medium_k12_nc60_nacc6750/pulse_pml_capture.npz` | `ba20fddda43fd3b8460e0bb7426e471d819919de30af56f3c7dbbeac62f5eeb1` |
| coarse capture record | `evidence/c6_mesh/coarse_k6_nc30_nacc3375/pulse_pml_capture.npz` | `ea88f60d1d596faf178831e259d2b1aed2b4f87fca083178d558d5a1d9f6561f` |
| verifier | `tools/host/c9/verify_c6_medium_record.py` | `77582818eccd31ba359b04aed7539de456e974d82753c05fd0de14ea60988bba` |
| driver | `tools/host/pulse-reflection/run_pulse.py` | `964954d5ee8e881373d40366fe541086fc8c973f955f4792d49585fa7f7a2ef8` |

The evidence tree is self-contained: re-running the verifier against these committed copies (including the coarse rung from the evidence directory) reproduces 27/28 and the identical 242.912626 ppm. Nothing in this repository claims convergence.

_Recorded from the theory-reviewer adjudication of the C6 medium-rung submission; the submission itself is a separate document and is not reproduced here._
