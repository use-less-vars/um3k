# Addendum: the V1 mode is lossy and slow

Date: 2026-12-08. Extends `te_review_c9_v1_first_numbers.md` (same artefact, same branch,
same audience) with measurements of the spatial structure of the guided mode at f0, taken
from the 406 station phasors already stored in the capture. No solve was repeated. It adds
four further questions, Q8-Q11, to the seven already on the table.

## 0. Provenance and method

Data: `tools/host/c9/out/pulse_pml_capture.npz`, the finished 3200-step FDTD run
(193.9 s on the operator's host), npz opened read-only.
Analysis: `tools/host/c9/probe_dispersion.py` and `tools/host/c9/probe_spatial_profile.py`.

Transform: X(f) = sum_n x[n] exp(-2j*pi*f*n*dt), dt = 5.0841996520826561e-13 s, evaluated
off-grid at f0 = 6146493477.5326862 Hz. Phase convention is the outgoing wave, phase
decreasing in x, so beta = -d(phi)/dx.

Two safeguards, stated plainly.

- The transform reproduces the stored study phasor for station cell 18: |ratio| - 1 =
  -1.554e-15, phase error -3.1e-14 deg. The transform and the time axis are not in question.
- The 406 station positions are contiguous cells 18 to 423 at dx = 2.6666666666666667e-04 m
  (x = 4.8 mm to 112.8 mm). That axis is NOT stored in the file. It was reconstructed and
  then cross-checked by reproducing the four stored station phasors from the four stored
  time series, |ratio| - 1 between 9.9e-16 and 4.2e-15. The reconstruction is consistent
  with the stored data; it is not read from it.

## 1. The phase slope settles; the source region does not

Local phase slope (adjacent-cell phase step / dx), mean and sd by region:

| cells | mean beta_local rad/m | sd rad/m |
|---|---|---|
| 18-67 | 132.626226 | 3.182057 |
| 68-167 | 130.000777 | 0.195178 |
| 168-317 | 129.656257 | 0.034337 |
| 323-422 | 129.625478 | 0.033769 |

Two straight-line phase fits, phi = phi0 - beta*x:

| window | cells | beta rad/m | se rad/m | resid rms deg | max resid deg |
|---|---|---|---|---|---|
| far | 274-423 | 129.625592238 | 4.051062e-04 | 0.003260 | 0.007993 at 415 |
| near | 18-67 | 131.975011048 | 1.464776e-01 | 0.223757 | 0.791312 at 18 |

beta_near exceeds beta_far by 1.81 percent (computed 1.812465).

The far window is a straight line to 3.3e-03 deg rms over 150 cells: in the far region the
field is a single coherent travelling wave.

Excursions of the local slope from beta_far are not scattered. All 20 of the largest lie in
cells 18-37; 6 exceed 5 percent, 30 exceed 1 percent, and the mean absolute relative
deviation over all 405 steps is 3.716932e-03. The deviation is spatially organised and
confined to the source region.

Unwrapping is unambiguous: the largest adjacent-cell phase step is 2.201952106 deg at cell
18, no step exceeds 90 deg, and 2 unwrap corrections are applied over the 406-cell span,
total phase span -805.052289 deg.

## 2. What that does to the derived quantities

eps_eff = (c*beta/(2*pi*f0))^2, the study's own definition.

| estimator | beta rad/m | eps_eff |
|---|---|---|
| far window (274-423) | 129.625592238 | 1.012530994 |
| all 406 stations | 129.802023542 | 1.015289149 |
| stored study value | 129.806783904 | 1.015363620 |
| near window (18-67) | 131.975011048 | 1.049567159 |

Vacuum reference at f0: beta = omega/c = 128.820977573 rad/m.

INFERENCE, from the numerics and not from a reading of the study's source code: the stored
study beta agrees with the all-406 fit to 3.7e-5 relative (computed 3.6674e-05) but sits
0.1396 percent above the far-window fit (computed 0.139586 percent, denominator
study_beta). The stored beta is therefore probably dominated by the source-contaminated part
of the line. beta_far - study_beta = -1.811916652e-01 rad/m.

## 3. The anomaly: the mode attenuates and the recorded structure holds no loss

|V| against x is exponential over the far window. ln|V| = a - alpha*x fits with
alpha_far = 0.746013 1/m (se 1.694e-03) and ln-residual rms 2.380e-04, i.e. 2.4e-04 in ln
over 150 cells. For comparison, alpha_near = 2.073909 1/m and the all-406-station alpha is
0.925588 1/m.

Over that window, L = 150*dx = 0.040000 m, so the amplitude falls by alpha_far*L =
0.029840530, that is 2.939970 percent. The implied Q = beta_far/(2*alpha_far) = 86.878882.

Model as recorded: eps_r = 1.0 for the dielectric, and no intentionally lossy material is
present. The conductor model was not checked in this session, so on the recorded premises
the only absorber along the line is the absorbing boundary.

A second fact from the same fit: the phase velocity omega/beta_far is 0.6207 percent below
c, while beta_far itself exceeds omega/c by 0.6246 percent; the two figures differ because
they are reciprocals of one another, and it is the velocity deficit that describes how fast
the wave travels. Computed values: beta_far/(omega/c) = 1.006245991, beta excess 0.624599
percent, velocity deficit 0.620698 percent.

OBSERVATION, explicitly not a mechanism: (eps_eff_far - 1)/2 = 6.265497e-03 and
alpha_far/beta_far = 5.755139e-03, a ratio of 0.918545 (0.92). The real and imaginary parts
of the propagation constant depart from their vacuum values by amounts of the same order,
which is what one would expect if the mode's fields overlapped a lossy region. That is a
hypothesis to be tested, not a finding. Note that a pure vacuum-guided mode should have
alpha = 0 and beta = omega/c exactly.

## 4. The line is well matched, with an upper bound only

After detrending |V| by exp(-alpha_far*x), the residual over cells 150-423 varies between
0.999314 and 1.002263 of its mean, peak-to-peak 2.949e-03, and has no interior local maximum
or minimum above 1e-4 of the mean. The residual is monotone or curved rather than
oscillatory, so no standing wave is resolvable; 1.475e-03 (half the peak-to-peak fraction,
computed 1.4745e-03) is an UPPER BOUND on any reflection coefficient, not a measurement of
one.

## 5. Questions for the theory engineer

Q8. A lossless vacuum structure yields alpha = 0.746 1/m and a phase velocity 0.62 percent
below c at f0. Is a mode whose fields overlap the absorbing boundary admissible for a Z0
measurement at all, and if not, what convergence criterion must the box satisfy before a Z0
may be quoted?

Q9. Is "alpha tends to zero and eps_eff tends to one as the transverse box grows" an
acceptable way to certify a frozen configuration, and what tolerance counts as converged -
noting that the frozen box is meant to be immovable, so any change has to be justified as a
diagnostic that leaves the frozen record untouched.

Q10. Should the reported phase constant be the far-window fit rather than a fit over all
stations, given the measured bias in beta of 0.14 percent and in eps_eff of 0.28 percent
(computed 0.139586 percent and 0.279757 percent)?

Q11. The near-field bend extends over roughly 50 cells (13 mm), and the furthest instrument
plane is 193 cells (51 mm) from the port. Is that separation sufficient, or should the
instrument plane move further out, or the line be lengthened?

## 6. Predictions this makes, and how they would be falsified

Four numbered predictions, offered as acceptance conditions for the diagnostic run. P3 is
the informative outcome, not the inconvenient one.

1. P1: enlarging the transverse box, or moving the absorbing boundary further from the line,
   reduces alpha monotonically toward zero.
2. P2: the same change reduces eps_eff monotonically toward one.
3. P3: if alpha is unchanged by that change, the absorber is not the boundary and there is a
   lossy element in the model that has not been located.
4. P4: the source-region bend should be unaffected by transverse changes, since it is a
   property of the feed.

## 7. What is deliberately not in this document

- No Z0 is quoted anywhere.
- No comparison is made with the frozen E3 anchor of the brief's Q2.
- No choice is made between the two estimator families of Q4.
- The phase constant is not certified here.
- Nothing here certifies or condemns the frozen box.

The narrowest defensible claim, in one sentence: in the existing capture the far part of the
line behaves as a single coherent travelling wave whose phase constant is 129.6256 rad/m
with a standard error of 4.05e-04 rad/m (3.1e-06 relative) and whose amplitude decays at
0.746 per metre, in a structure recorded as lossless.
