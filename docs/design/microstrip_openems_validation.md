# openEMS microstrip cross-check: what is settled

Stock-take. Branch `sparams/one-port-contract`. This note records what was measured, against what, and what is still open, in a form that can be read without access to the host-side data roots (which are named at the end).

Read together with `openems_referee_spec_2026-11-10.md` and `beta_dispersion_comparison_2026-11-07.md`; where the numbers disagree, this note is the later measurement.

## 1. The question that had to be split in two

Two things kept being confused: (a) does our port model and beta extraction reproduce a known propagation constant, and (b) how much of any disagreement is the model and how much is the finite size of the box. Every earlier round in which "the number moved" could be blamed on either one was therefore uninformative, however reassuring the digits looked.

## 2. Test article

| item | value |
|---|---|
| substrate | eps_r = 4.4, h = 1.6 mm |
| strip | w = 3.2 mm (w/h = 2.0), zero thickness |
| strip plane | z = 1.6 mm |
| reference frequency | 5.827786408 GHz |

## 3. Reference value (independent, closed form)

| model | eps_eff | beta [rad/m] |
|---|---|---|
| Hammerstad, quasi-static, open microstrip | 3.343938 | -- |
| Kirschning-Jansen, dispersive, at 5.8278 GHz | 3.503776 | 228.6288 |

The second row is the target. It describes an *open* microstrip: air above, no cover, no lateral walls. The FDTD has a PEC lid and PML side walls, so exact agreement is not expected. The question is the size and the sign of the difference.

## 4. Measured

| case | lateral clearance | cell | eps_eff | beta [rad/m] | vs 3.503776 |
|---|---|---|---|---|---|
| c4.8 mm | 3.0 h per side | h/6 | 3.47110 | 227.560 | -0.933 % |
| c4.8 mm | 3.0 h per side | h/12 | 3.48488 | 228.012 | -0.539 % |
| c12.8 mm | 8.0 h per side | h/6 | 3.49429 | 228.319 | -0.271 % |

The extraction is one code path for all three: same probe placement rule, same single common reference impedance from the two-port fit, same phase unwrapping. Nothing was tuned per case.

## 5. Geometry and boundary conditions as built

Taken from openEMS's own output, not from the builder scripts: the CSX dump `debugCSX.xml` (rectilinear grid and primitives) and `run_stdout.log` (FDTD operator statistics and the PML extension ranges).

| | c4.8 mm case | c12.8 mm case |
|---|---|---|
| FDTD cells | 170 x 91 x 34 = 525 980 | 170 x 151 x 34 |
| box x | 0 .. 45.0667 mm | 0 .. 45.0667 mm |
| box y | -6.400 .. +6.400 mm | -14.400 .. +14.400 mm |
| box z | 0 .. 8.800 mm | 0 .. 8.800 mm |
| base cell | 266.666667 um | 266.666667 um |
| strip-edge mesh | 66.667 um (h/24) for abs(y) <= 1.8 mm | same |
| xmin, xmax | PML, 7 cells | PML, 7 cells |
| ymin, ymax | PML, 7 cells | PML, 7 cells |
| zmin | PEC (ground) | PEC (ground) |
| zmax | PEC (lid) | PEC (lid) |

Watch the naming trap: 12.8 mm is the *width of the box* in the first column and the *lateral clearance* in the second. The two runs are a clean single-variable experiment on lateral clearance only. Vertical clearance is 8.8 - 1.6 = 7.2 mm = 4.5 h in both cases, closed by a PEC lid; there is no absorber on z at all.

The lateral absorber is 7 cells = 1.867 mm thick, so its inner face sits at +-4.533 mm, i.e. 2.93 mm = 1.83 h from the strip edge, in the narrow case, and at +-12.533 mm, i.e. 10.93 mm = 6.83 h, in the wide case.

Cost, for scale: operator build 1.31 s, operator size 24.08 MiB, 294 voltage excitations, excitation length 2278 timesteps, cap 200 000 timesteps. These runs are minutes, not hours.

## 6. Error budget

Both truncation axes move eps_eff in the same direction, upwards, towards the closed form:

- finer cell, same box: 3.47110 -> 3.48488 = +0.397 %
- wider box, same cell: 3.47110 -> 3.49429 = +0.668 %

The mechanism is not mysterious, it was measured directly in our own FIT runs, whose lateral geometry is the same one these openEMS cases use: the two boxes differ only in clean lateral cells, 18 cells = 4.8 mm = 3.0 h (narrow) against 48 cells = 12.8 mm = 8.0 h (wide). The fraction of the lateral field energy that sits *inside* the absorber is 11.756 % at 3.0 h of lateral clearance and 0.972 % at 8.0 h. An absorber holding 11.8 % of the mode is not damping a negligible tail, it is clipping the mode. That is the dominant part of the 0.93 % deficit, and it is the reason the wide box is worth its cells.

It follows that both single-axis improvements that exist so far are still contaminated, in opposite senses: c12.8 at h/6 still carries the coarse cell, c4.8 at h/12 still carries the clipped tail.

## 7. A withdrawn coincidence

At one point this work claimed a validation: a 2-D quasi-static Laplace solve of the actual cross-section gave 3.470916 against the FDTD's 3.47110, agreeing to four digits. That agreement is worthless. The Laplace solve had PEC lateral walls, the FDTD had PML. Sweeping the wall distance shows the two curves crossing while moving in opposite directions: Laplace 3.558828 (3.0 h walls) -> 3.470916 (4.5 h) -> 3.419896 (8.0 h), while the FDTD moves 3.47110 -> 3.49429. They agree at one point because they intersect there, not because either is right. The Laplace numbers are retained only as a record of the cross-section solver.

An earlier coincidence of the same kind (a Laplace value of 3.564022 close to an old extraction of 3.566) is withdrawn for the same reason.

The transferable lesson: an agreement is evidence only when the two computations solve the same problem *and* the direction of any residual disagreement is bounded. Matching two curves without regard to sign is how a wrong number acquires four digits of confidence.

## 8. Open items

1. No run yet combines the wide box with the fine cell. That is the single measurement that would pin this down and it costs minutes. Until it exists, the quoted agreement rests on an extrapolation. A brute-force multiplicative extrapolation of the two measured axes gives 3.5081, i.e. 0.12 % *above* the closed form; that is probably an upper bound, because there is no reason the axes must compose multiplicatively.
2. The sign question is not settled analytically. The classical shielded-microstrip expectation is that a top cover *raises* eps_eff, because it removes air-side fringing capacitance and C_air falls faster than C. If that holds, the PEC lid at 4.5 h drives eps_eff above the open value, which would make 3.503776 a *floor* for this geometry rather than a target, and our best measurement at 3.49429 sits 0.27 % below that floor. The truncation deficit would then be larger than 0.27 %, not smaller. This is the sharpest open question and it is cheap to answer.
3. An old extraction of 3.566079 (emfit, "long box", 25 stations over 38.4 mm) is unexplained and lies 1.8 % above the closed form. Nothing in the current engine depends on it, but it should either be explained or formally retired. Related: the benchmark script still compares openEMS against those same constants (`FIT_BETA = 230.633`, `FIT_EPS_EFF = 3.5656`) at 1 % tolerance, so its verdict column will now flag a correct openEMS run as a disagreeing one. That comparison should be repointed at the closed form.

Item 2 cuts against the headline result, and it is the reason this note does not declare the number final.

## 9. What this licenses

- Beta is validated to about 0.3 % against an independent closed form, with the residual named, measured, and attributable to box truncation rather than to the extraction.
- The port model -- probe placement, one common reference impedance from a two-port fit, phase unwrapping -- is sound enough to carry the numbers: three different meshes and two different boxes, one code path, no per-case tuning, monotone convergence towards the closed form.
- The production configuration for future sheet runs is the wide box *and* the fine cell together. The narrow box was an economy that cost 0.7 %.

It does not license quoting eps_eff to better than about 0.3 % until item 1 has been run.

## 10. Provenance

All figures above were read from host-side data roots outside this repository (`temp/sheet-large/host_runs/openems_out4`, `openems_out5`, `openems_out7`) and from the extraction tool `logs/portsolve2.py`, whose selftest passes 13 of 13. The two lateral-PML energy shares quoted in section 6 are the reference constants `PML_REF = 11.756` and `PML_NC48 = 0.972` in `temp/sheet-large/host_runs/px_nc48.py`, whose inline comment records them as the lateral PML share at 8.0 versus 3.0 substrate heights.
