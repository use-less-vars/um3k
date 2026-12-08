# TE review request - C9/V1 first real numbers

Date: 2026-12-08. Branch `sparams/one-port-contract`, HEAD `4f3829c`.
Artefact: `tools/host/c9/out/pulse_pml_capture.npz`, 406892 B, 36 arrays,
`cap` (3200,11) float64, `rec` (3200,4) float64. One arm (`pml`), one geometry,
one pulse, one run. Solve 193.9 s at 6 of 12 threads (0.059 s/step); total script 211 s.
Prereg: `tools/host/c9/PREREG_V1_CAPTURE.md`, sha256 a9f42aed...f2f20bc7c1, unchanged.
This file asks for rulings; it does not claim a Z0.

## 0. What is settled, so the TE need not spend time on it

- The 200-step refusal of the station fit (`sigma_beta 117.14 > beta 5.75`) was a
  short-trace artefact. At 3200 steps the study RETURNS: `GEOM ix_port 7 / k_strip 6 /
  j_centre 30 / y_half 6.4e-3`, all four `ok`, `capture_geometry_agree` True,
  `station_fit_formed` True. s7's gate is evaluable. **Q1 below is closed by measurement.**
- The alarming `|V| peak` plateau from step 800 to 3200 was MY instrument, not physics.
  `run_pulse.py:1677` is `self.peak = max(self.peak, peak)` - a running maximum over the
  four station columns only. It cannot decrease, so a plateau carries no dynamical
  information. The trace itself decays: `|V_stn_18|` at row 3199 is 7.715501487e-04
  against a peak of 9.812735047e+02, i.e. 4.5 decades down; the tail is one-signed and
  still falling (mean -7.089682e-03 over rows 1600..1800 vs -7.681487e-04 over 3000..3200,
  a factor 9.23). No trapped energy, no misbehaving absorber.
- s5's integrity test PASSES. An offline DTFT of `cap` at `study_f0` reproduces
  `study_v_stations[0]` = -50886.19744092255+127881.91296099631j with |ratio| = 1 and
  arg(ratio) = -3.65858e-14 deg, and |I_stn_18| = 1440.76 = |study_i_stations[0]|.
  The capture measures what the study measures: same window, same sign convention, same tone.

## 1. The numbers (first ever produced by this instrument)

Frozen grid: dt = 5.08419965208265609e-13 s, span = nsteps*dt = 1.6269438886664499e-09 s,
DFT spacing df = 1/span = 614649347.7532686 Hz.

| quantity | value |
|---|---|
| study_f0 | 6146493477.5326862 Hz (= 10*df exactly) |
| study_beta | 129.80678390351662 rad/m |
| study_eps_eff | 1.0153636201915301 |
| study_z0 | 95.1288872484+29.5393479866j ohm (|z0| = 99.609629396946886) |
| study_station_fit_z0 | 101.547112219+4.43989526418j ohm (|z0| = 101.6441275722493) |
| study_station_fit_sigma | 0.27644690937432331 ohm |
| band | 2.0e9 .. 1.2e10 Hz, 25 bins |
| geometry | ix_port 7, k_strip 6, j_centre 30, y_half 6.4000000000000003e-03 m |

## 2. Independent check from the raw columns alone (the only one available)

Arrival times of the peak at each station, from `cap` (cell 2.6666666666666667e-04 m):

| pair | cells | distance m | step delay | v m/s | eps_eff = (c/v)^2 |
|---|---|---|---|---|---|
| 18->60 | 42 | 0.0112 | 76 | 2.89855692e+08 | 1.0697387755101933 |
| 60->120 | 60 | 0.016 | 106 | 2.96887232e+08 | 1.0196669999999897 |
| 120->200 | 80 | 0.021333333333333336 | 141 | 2.97589093e+08 | 1.0148629218749896 |

Mean of the last two pairs: eps_eff = 1.0172649609374895, against the study's 1.0153636201915301 -
0.19% apart, by two unrelated routes. The 18->60 pair is 5% high and is taken as source-region
contamination, not as a datum. v/c = 0.9927.

Caveat I insist on: `study_eps_eff` is DEFINED as (beta*c/(2*pi*f0))^2 (verified: the identity
reproduces 1.0153636201915301 exactly, rel diff 0), so beta and eps_eff are one fact, not two.
The travel time is the second, genuinely independent path. What it validates is beta.

## 3. Frequency-domain picture (diagnostic, not a result)

Z(f) = V(f)/I(f) by off-grid DTFT of the full record. Rectangular form at f0 = 6.1464934775 GHz:

| plane | Z ohm | |Z| | arg Z deg |
|---|---|---|---|
| station 18 | -95.13-8.85j | 95.529 | -174.680 |
| station 60 | -99.12-4.80j | 99.2356 | -177.223 |
| station 120 | -101.41-4.38j | 101.559 | -177.526 |
| station 200 | -102.31-4.25j | 102.456 | -177.621 |
| port (I_gnd_full) | -95.15-29.71j | 99.6868 | -162.674 |
| port (I_gnd_trunc) | -95.18-29.60j | 99.6096 | -162.749 |

Arithmetic, not code reading: `study_z0` equals MINUS the port-plane V/I to 0.02% on the real
part and 0.58% on the imaginary part, and `study_station_fit_z0` lies in the station-120/200
family to 0.13% on the real part. I flag this as an inference about the study's definition.

Across the band the two families behave differently:

| f GHz | |Z| s18 | |Z| s200 | |Z| port | argZ port | argZ s200 |
|---|---|---|---|---|---|
| 2 | 92.0805 | 101.211 | 91.2039 | -172.531 | -178.617 |
| 6 | 95.4415 | 102.394 | 99.3298 | -162.989 | -177.654 |
| 9 | 96.9418 | 103.665 | 107.891 | -157.071 | -177.058 |
| 12 | 98.1993 | 105.000 | 118.858 | -152.818 | -176.664 |

Reactance implied, X = |Z|*sin(argZ+180): port 11.86 ohm at 2 GHz rising to 54.31 ohm at 12 GHz
(L = X/(2*pi*f) = 944 pH then 720 pH, i.e. roughly 0.7-0.9 nH, near-constant in henries);
station 200 2.44 ohm rising to 6.11 ohm (194 pH then 81 pH). A Hann window moves |Z| by <= 1.5%
for the stations and about 3% for the port. So the port plane looks like Z0 plus a series
inductance of order 0.8 nH, while the line's own planes look like Z0 plus a few percent.

## 4. Defect A - the analysis tone is not the pulse tone

`run_pulse.py` `build_cfg` sets `excite="pulse"`, `f_pulse=F_PULSE=5.83e9`, `nsteps=3200`
and NEVER sets `f_target`, so the study keeps its keyword default `MS_F_TARGET = 6.0e9`
(`emfit/studies.py:2737`, value at :1186). The study then snaps 6.0e9 onto this record's grid:
k = round(6.0e9*1.6269438886664499e-09) = round(9.76166) = 10, f0 = 10*df = 6.1464934775e9 Hz.
The pulse's own bin would be k = 9 = 5.531844e9 Hz. So every stored `study_*` scalar is at a
tone 5.4% above the pulse centre, and one full grid step (614.65 MHz) away from it by
construction. The capture is unaffected - the raw columns permit an exact DTFT at any frequency -
but no `study_*` scalar may be read as "at 5.83 GHz". This was not noticed until the numbers
came out; it is a config omission in the capture driver, not a study bug.

## 5. Defect B - the prereg's E3 benchmark is unusable on this record

Prereg s7 froze E3 = (d/w)*eta0/sqrt(eps_eff) = (1.6e-3/3.2e-3)*376.730313668/sqrt(3.425216)
= 101.7786273709326 ohm, with d/w = 0.5 exact.

Measured |study_station_fit_z0| = 101.6441275722493 ohm. The agreement is +0.13%.

But this record's own eps_eff is 1.0153636201915301, and the same formula with it gives
186.93463403398758 ohm, i.e. +83.67% above the measurement. The frozen constant 3.425216 differs
from the record's eps_eff by a factor 3.3734. Code facts: the frozen box carries `eps_r=1.0`
(`run_pulse.py:1031`), `emfit/studies.py:1184` defaults `MS_EPS_R = 4.4`, and I found no code
path assigning 3.425216 - it comes from `docs/design/port_termination_design_note.md:557-562`.
Taking the parallel-plate form literally with the record's permittivity, matching the measurement
would need d/w = 0.27187 rather than 0.5, a factor 1.84 that fringing does not deliver.

Therefore E3's +0.13% agreement must NOT be counted as validation. Either 3.425216 is not the
permittivity this run simulated, or the parallel-plate formula does not apply to this cross-section.
I decline to pick; that is Q2.

## 6. Questions for ruling

Q1. CLOSED by measurement (s7 gate; study returns at full length). Recorded, no action.

Q2. E3. (a) declare E3 void for this record and replace it with an independent quasistatic
benchmark - a 2D Laplace/capacitance solve on the ACTUAL cross-section (PEC side walls, eps_r=1,
strip 12 cells, substrate 6 cells, nz=33) giving Z0 = 1/(c*C); or (b) rule that V1 quotes no
impedance benchmark at all and reports only the instrument's two estimators and their disagreement.
My recommendation: (a). It is a sub-second static solve, it is genuinely independent, and prereg
s10 already concedes that E1 and E2 share one current measurement so their agreement is necessary
and not sufficient.

Q3. Frequency basis. Quote per-plane V/I at the study's own tone (6.1464934775 GHz, defect A) or at
an exact off-grid DTFT at f_pulse = 5.83 GHz? The artefact supports both; the stored scalars only
the former. My recommendation: report both, explicitly labelled, never mixed in one sentence.

Q4. Which plane is the instrument? The port-plane V/I carries a series reactance of order
0.7-0.9 nH (X 11.9 ohm at 2 GHz to 54.3 ohm at 12 GHz); station 200 carries 2.4 to 6.1 ohm
(80-190 pH). Ruling requested: is V1's Z0 to be quoted from the port plane (the study's own z0,
demonstrably inductively contaminated) or from the station two-wave fit (station_fit_z0, which
needs the fit that refused at 200 steps)? My recommendation: the station fit is the instrument,
the port number is reported as a contaminated variant with its reactance named.

Q5. Band. Frozen band is 2-12 GHz. The box is 16 mm in y (ny=60) and 33 cells = 8.8 mm in z.
Station |Z| drifts <= 7% across the band, the port +30%, both monotonically. Does V1 declare the
band usable as-is, or must the quote be restricted to the sub-band where the cross-section is
single-mode? I have not established the mode structure of this cross-section and will not guess;
if the TE wants a cutoff number, say which dimension defines it and I will compute it.

Q6. Dispersion validation tolerance. The raw travel-time eps_eff (1.0172649609374895) and the
study's beta-derived eps_eff (1.0153636201915301) agree to 0.19%, by independent routes. What
relative tolerance does the TE set for calling beta validated? Without a number, I will not write
the word.

Q7. Minor, for completeness: the frozen box has warm=2400 and acc=1350, sum 3750 > nsteps 3200.
Does the TE want that resolved before the next capture, or is it inert on the pulse path
(n_warm collapses to 0 there, as the run banner states)?

## 7. What I will not do without a ruling

Quote a Z0. Compare against E3. Choose E1 over E2. Call beta validated. Any of those would be me
settling a question the prereg reserves to the TE.
