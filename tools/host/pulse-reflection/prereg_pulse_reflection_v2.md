---
# Pre-registration v2: pulse-reflection measurement of the PML xmax boundary

Frozen: 2026-12-02. Supersedes prereg_pulse_reflection.md (v1) in ONE respect
only: the control arm of section 7, and the new section 7b that explains why.
Every other section, number, table row, threshold and decision rule in v1 is
carried over byte for byte and remains binding.

Status: v1 is committed and was committed before any run; this v2 is committed
BEFORE any pulse record exists either. No result is reinterpreted here.

Reason for the amendment: v1 specified the control arm as a fully neutralised
closed PEC box, which the port's own backward-going wave contaminates. That was
a design error caught by reading the solver's source injection site, not by
looking at any data. The derivation is section 7b.
---

# Pre-registration: pulse-reflection measurement of the PML boundary (xmax face)

Frozen: 2026-12-02.
Status: committed before any run; no result exists yet.
Scope: one experiment, two arms, time-domain only.
Supersedes nothing; the CW/phasor path is NOT re-analysed here.

## 1. Why the CW path cannot answer this

Interior alpha recovered from drive-on station phasors is an ESTIMATOR ARTEFACT, not
absorption: a station phasor integrates the source state only up to the delayed time
T - x/vp, so a growing transient maps onto a spatial decay g/vp.
Proof: tools/host/pml-validation/alpha_bias_check.py derives g/vp from the energy log
alone and gets 4.976 / 4.974 / 4.973 1/m where the reported alpha is
5.756 / 5.773 / 5.778 1/m -> ratios 0.8644 / 0.8616 / 0.8607, the same 14 percent
shortfall at all three absorbers; the TAIL variant returns a mirror-image SIGN FLIP
(measured slope -26.54 against the naive -30.00), which confirms the mechanism.
Consequence: the only statement that survives is the UPPER BOUND |Gamma| <= ~1e-2 from
the two-wave fit; -40.7 dB must not be quoted as a reflectivity.
Way out: measure in the time domain, separating the incident and reflected pulses in
TIME instead of fitting interfering phasors.

## 2. The question, stated once

A Ricker pulse is launched at the port, travels to the far (xmax) boundary and returns.
What is the amplitude ratio of the returning pulse to the launched pulse, measured at
the same station, at that boundary?

Answerable without any model fit: the two pulses are separated in time by more than
twice the pulse width at every station used.

## 3. Fixed configuration

| quantity | value | source |
|---|---|---|
| cell size | 2.6666666667e-4 m | 1.6e-3 m / n_sub, n_sub = 6 |
| dt | 5.084199652082656e-13 s | resolved config |
| steps per cell | 1.7628 | cell / (vp * dt) |
| vp | 2.9755e8 m/s | omega / beta, beta 123.0633 rad/m at 5.827786408 GHz |
| nx, ny, nz | 440, 60, 33 | resolved_box() |
| total cells | 871200 | nx * ny * nz |
| n_pml | 6 per face in x | resolved_box() |
| n_strip | 12 | resolved_box() |
| n_sub | 6 | resolved_box() |
| n_clean | 6 | resolved_box() |
| eps_r | 1.0 (vacuum fill) | resolved_box() |
| ix_port | 7 (source cell index in x) | resolved_box() |
| PML inner face on xmax | cell 434 | nx - n_pml |
| outer domain edge on xmax | cell 440 | nx |
| PML grading order | 2 | layer factory |
| PML thickness_cells | 6 (per face in x) | layer factory |
| PML target | 1e-4 | layer factory |
| mean absorption | 1.5354 Np/cell | np_per_cell in run_s1_pml.py |
| wall absorption | 4.606 Np/cell | 3 * mean, np_per_cell |
| f0 of CW companion runs | 5.827786408 GHz | existing CW study |
| threads | 4 | OMP / MKL / BLAS capped |

The mesh is taken UNTOUCHED from resolved_box() via cfg_from_resolved() in
tools/host/pml-validation/run_s0_pecbox.py; this experiment adds only excite='pulse',
f_pulse, frame_callback and nsteps.

## 4. Excitation

emfit/studies.py drives the Ricker as a SOFT current on the port E_z column:

    drive_now = drive * ricker(n * dt, 2.0 / f_pulse, f_pulse)
    ricker(t, t0, f) = (1 - 2 * a**2) * exp(-a**2),   a = pi * f * (t - t0)

in emfit/evolve.py, with f_pulse = 5.83e9 Hz (module default MS_F_PULSE_GHZ = 5.83,
which coincides with the CW companion tone).

| quantity | value |
|---|---|
| t0 = 2 / f_pulse | 3.4305317324e-10 s = 674.74 steps |
| peak | amplitude 1.0 at t0 |
| zero crossings | a = 1/sqrt(2), i.e. t0 -/+ 75.9 steps |
| negative side lobes | -0.446 at a = sqrt(1.5), i.e. t0 -/+ 131.5 steps |
| amplitude at abs(a) = 2.5 | -0.0222, i.e. 2.2 percent; reached at step 943 |
| tail below 2e-3 | reached only near abs(a) = 3.01, i.e. step 998 |

The drive is self-limiting, so there is NO drive-off hack here, unlike the CW runs.

## 5. Record length

nsteps = 3200, n_warm = 0 (forced by studies.py on the pulse path).
Why 3200: the latest predicted reflection arrival is 2182 steps (PEC arm, station 18);
its +280 search window closes at 2462, which leaves 738 steps of quiet that must be
visibly quiet, while the earliest arrival is 694. The drive numbers are distinct: the
Ricker support |a| <= 2.5 ENDS at step 943, the formal end of the wavelet; the excitation
is left in place after that with NO drive cut, and its amplitude is below 2e-3 of peak
from step 998 onward. Neither number is used as a cut or a gate.
The analysed window is the WHOLE record; there is no warm-up skip.

## 6. Stations

The observable is the per-station line-integral voltage (edge_path_voltage,
emfit/ports.py) at a single y column, recorded EVERY step by frame_callback. The library
allocates a per-step history for the pulse path but consumes it in place and does not
return it, so the recorder is ours (see emfit/studies.py around line 3547 and the sweep
at line 4715).

Four stations, cells 18, 60, 120, 200, i.e. x = 4.800, 16.000, 32.000, 53.333 mm.

| c | x [mm] | to face [cells] | inc [step] | PML ref [step] | PEC ref [step] | sep [steps] |
|---|---|---|---|---|---|---|
| 18 | 4.800 | 416 | 694.1 | 2160.7 | 2181.9 | 1466.6 |
| 60 | 16.000 | 374 | 768.2 | 2086.7 | 2107.9 | 1318.5 |
| 120 | 32.000 | 314 | 873.9 | 1980.9 | 2002.1 | 1107.0 |
| 200 | 53.333 | 234 | 1015.0 | 1839.9 | 1861.1 | 824.9 |

Column key: c = station cell; to face = dist to PML face [cells]; inc = predicted
incident arrival; PML ref = predicted PML-arm reflection; PEC ref = predicted PEC-arm
reflection; sep = separation [steps].

Model, with t0 = 674.74 steps and spc = steps per cell = 1.7628:

    t_inc = t0 + (c - ix_port) * spc
    t_ref = t0 + (c_wall - ix_port) * spc + (c_wall - c) * spc
    sep   = 2 * (434 - c) * spc

with c_wall = 434 (PML arm, layer inner face) or 440 (PEC arm, outer domain edge).
Two consequences fix the design:
(a) the +/-268 amplitude windows have half-width 268.477 steps, so non-overlap of the
measured windows needs 536.95, while the +/-280 search windows must ALSO be disjoint and
need 560; the binding requirement is therefore 560, and all four stations exceed it, the
closest at 824.9 steps, so no station beyond cell 200 is admissible;
(b) the PEC arm must arrive 12 * spc = 21.15 steps LATER than the PML arm at EVERY
station - a falsifiable geometric signature, not a fitted parameter.

The y column is the STRIP-CENTRE edge column, resolved by the same index rule that
run_s1_pml.py applies in its StationCapture - not chosen by hand. The resolved integer
index MUST be written into the capture npz and printed in the run log for BOTH arms, and
an assert must require the two arms to resolve the SAME index. No y value is therefore
selected after seeing data; any change to the rule is a new pre-registration.

## 7. Two arms

Both arms run the identical mesh, dt, pulse, stations and nsteps. They differ in
exactly ONE thing: the list of walls handed to the PML factory.

ARM 'pml' - the measurement. walls = ("xmin", "xmax", "ymin", "ymax"),
thickness_cells = n_pml = 6, order 2, target 1e-4: production, untouched.
n_top = 0 in this geometry, so there is no zmax layer in either arm.

ARM 'pecref' - the positive control. walls = ("xmin", "ymin", "ymax"). The xmax
layer is simply NOT BUILT. nx, the mesh, dt and every station index are
unchanged, because n_pml still builds those six cells of the grid and the cells
are simply left as vacuum. The xmax boundary is then the bare PEC domain face at
cell index 440. Nothing else is touched: no sigma surgery, no
neutralise_emfit_layer, no change to the other three walls.

DECLARED SIGNATURE: the control's reflecting plane sits 6 cells further out than
the production layer's inner face, at 440 instead of 434, so its reflection
returns exactly (440 - 434) * spc * 2 = 21.15 steps LATER at every station.
PEC analytic: |Gamma| = 1.000 with INVERTED sign. The control is a genuine
positive control: if the instrument cannot see a reflection of known size 1.0 at
a predicted time, a null in the PML arm means nothing.

## 7b. Why the control is NOT a closed PEC box (v1 error, retracted pre-run)

v1 specified the control as a fully neutralised closed PEC box, reusing Stage
0's neutralise_emfit_layer. That arm is contaminated and is retracted here,
before any pulse record exists.

The soft-current port sits at cell 7 - seven cells from the xmin face - and a
pulse launched from it radiates backwards as well as forwards. In a closed PEC
box that backward wave reflects at cell 0 with Gamma = -1 and reaches a station
at cell c after (7 + c) * spc, while the forward wave arrives at (c - 7) * spc.
The separation is therefore 14 * spc = 24.68 steps, INDEPENDENT of c, so it
lands inside the incident window at EVERY station, not only the near one.

Arithmetic at that delay, one step being 5.0842e-13 s and f_pulse = 5.83e9 Hz:
a = pi * f_pulse * 24.68 * dt = 0.22983 and Ricker(a) = 0.84839. The returning
copy is 0.848 of the incident peak, INVERTED, arriving 24.68 steps after it, so
the composite is close to a scaled derivative of the wavelet with peak-to-peak
about 0.17 of the clean 1.446. A_inc in that arm would therefore collapse to a
small fraction of the pml arm's A_inc while A_ref stayed large, the measured
ratio would be many times unity for a purely geometric reason, the control gate
would fail, and section 9 would force 'instrument unproven' - a null result
manufactured by the control's own geometry.

Dropping only the xmax layer keeps everything the closed-box idea was for (a
known |Gamma| = 1 reflection at a declared time, identical everything else) and
removes the artefact: in BOTH arms the backward wave is absorbed by the xmin
layer, one-way 9.2 Np, so its return is about 1e-16. A_inc is then the same
number in both arms and A_ref/A_inc is a boundary property. Equality of A_inc
between the arms is reported as a check, not used as a correction.

## 8. Estimator

No free choices. In order:

1. v(t) is the raw recorded signal; no filtering, smoothing, Hilbert transform or fit.
2. n_inc = round(predicted incident arrival); search [n_inc - 268, n_inc + 268] for
   max abs(v) -> p_inc.
3. n_ref = round(predicted reflection for THAT arm); search [n_ref - 280, n_ref + 280]
   for max abs(v) -> p_ref.
4. Amplitudes are PEAK-TO-PEAK over +/-268 steps around p_inc and p_ref:
   A = max(v) - min(v), so DC and slow drift cancel.
5. |Gamma| = A_ref / A_inc, also printed as 20 * log10 in dB.
6. Sign = sign of the normalised inner product of the two +/-268 segments; Arm B must
   report -1.
7. Energy ratio sqrt(sum v^2 over ref window / sum v^2 over inc window) is reported
   beside |Gamma| and must agree within a factor 1.25, else the station is reported as
   suspect.
8. Quiet-gap floor: peak-to-peak in the +/-268 window midway between the arrivals, in dB
   relative to A_inc. A -30 dB (0.0316) measurement requires that floor to be below
   0.0316 * A_inc; the floor is printed and GATES measurability, not physics.
9. Nothing is averaged across stations for the primary number: |Gamma| is reported per
   station and the four are compared.

## 9. Decision rule

STEP 0, CONTROL GATE. Arm B must return |Gamma| in [0.80, 1.25] with sign -1 at 3 or
more of the 4 stations. If the control fails, NO outcome about the PML may be claimed:
the report states that the instrument is unproven and stops there.

STEP 1, taken only if the control passes.

R1: |Gamma| < 0.0316 (-30 dB) at 3 or more stations -> the layer's reflection is below
-30 dB in this configuration, consistent with the existing upper bound, and the layer is
not the reason the CW record could not be fitted.

R2: |Gamma| > 0.3162 (-10 dB) at 3 or more stations -> the layer reflects more than 10
percent of the pulse in its own right; the earlier upper bound is wrong and must be
retracted explicitly.

R3: otherwise (between -30 and -10 dB, or fewer than 3 stations agreeing) -> marginal;
report the per-station spread, and the experiment is re-scoped, not reinterpreted.

Also: if the four stations disagree by more than a factor 2, the outcome is R3
REGARDLESS of level, and the disagreement itself is the finding.

## 10. Point prediction, registered in advance

Expect R1, with |Gamma| of order 1e-3 (-60 dB) and the four stations agreeing within a
factor 1.5.

Reasoning: 6 cells at a mean 1.5354 Np/cell give 9.2 Np of graded absorption, so the
residual is set by the discretisation mismatch at the layer interface, not by depth, and
a second-order graded profile should keep that mismatch small.

Falsifiable as registered: R2 would mean the reasoning is wrong; R3 landing in the -10 to
-20 dB range would mean the discrete layer is materially worse than its continuous
design.

## 11. NOT used, declared now

(a) The pulse run's own broadband bin / S11 output (a 25-bin sweep over 2-12 GHz on
every pulse run) is NOT used: it windows the whole record with a rectangle, its bin grid
is set by n_acc = nsteps = 3200 rather than the CW runs' n_acc, and a -20 dB
drive-relative gate drops most bins on a pulse.
(b) No alpha, no two-wave fit, no de-embedded gamma_face, no envelope pair spread (CW
experiment only).
(c) No spatial fit: stations are compared, never fitted to a decay.
(d) No sigma sweep in the baseline.

- A_inc disagreeing between the two arms by more than 10 percent: the arms are
  then not the same experiment. Report the disagreement and do not quote a
  ratio from them.

## 12. What a passing control plus an R1 result would establish

If the control passes and Arm A returns R1, then ESTABLISHED: the PML's own reflection at
this grid is below -30 dB over a 2.4 GHz-bandwidth pulse; the earlier upper bound is
corroborated by an independent time-domain method; and the estimator is validated against
a known 0 dB reflector on the same grid.

NOT established, and still open: interior attenuation, cavity mode structure, why the CW
two-wave fit failed, strip dispersion.

## 13. Declared next experiment (NOT run this session)

The same pulse against different absorber strengths, targets 1e-2 / 1e-4 / 1e-6 (mean
0.7677 / 1.5354 / 2.3031 Np per cell), with the SAME estimator and the same stations.

Pre-declared prediction: |Gamma| falls monotonically from the 1e-2 target to the 1e-6
target. If the strongest setting turns UP, the discrete layer has hit the grid's usable
sigma ceiling - a real, reportable limitation - and that is not changed physics.

This ladder must not be merged with the baseline or with the control.

## 14. Artefacts and reproducibility

Planned outputs under tools/host/pulse-reflection/out/: pulse_pml_capture.npz and
pulse_pec_capture.npz (raw per-step records plus dt, station cells, arm, target and the
derived predictions), pulse_<arm>_result.json and the combined pulse_summary.json.

Everything is re-derivable from the npz alone with
run_pulse.py --analyse out/pulse_<arm>_capture.npz, with NO new solve. Ordering is fixed:
this pre-registration is committed BEFORE run_pulse.py exists, and the driver plus its
synthetic-record self-tests are to be written against this document, never the reverse.

Standing hazard: out/ result files are gitignored and ephemeral, so any json metadata
that matters must be copied to a tracked path before the next run.

Run cost: about 450 s per arm at 3200 steps on the host (3200/3750 of the measured
3750-step CW rung), two arms, one command, sequential.

Frozen. Amendments require a new file, not an edit.
