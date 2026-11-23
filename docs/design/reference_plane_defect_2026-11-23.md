# Reference plane, not port gauge: the modal prediction is FALSIFIED

**The modal port/cut decomposition was implemented and measured, and it made the two arms disagree MORE, not
less**: **25.40 %** on |s21_modal| against the **22.77 %** it was meant to cure.  What it did deliver is a
reframing: the defect is the reference plane the transmission is divided by, plus a *separate* normalisation by
the model impedance.

Date: 2026-11-23.  Status: prediction falsified; two independent defects isolated; cure proposed, NOT
implemented, pending a ruling -- no code was changed for this file.  Follows
`docs/design/port_gauge_offset_rejected_2026-11-23.md` (sections 4 and 8), whose recommendation "take `a_port`
from a modal projection, not from a per-column V/I ratio" is exactly the patch measured here.

## 0. The claim in one paragraph

The 22.77 % sheet/lumped disagreement on |S21| was attributed to the port gauge, i.e. to where the port current is
sampled.  Splitting that gauge into modal forward/backward amplitudes leaves the disagreement at 25.40 %, slightly
worse, because `s21_modal` is (forward amplitude at the cut plane)/(forward amplitude at the port plane) and so
inherits whatever the port plane is; on a clean plane the two arms' fields agree to 0.003 % (`modal_gamma_cut`).
The defect is the reference plane, not the gauge; a second, independent defect normalises with the model
impedance instead of the impedance the field carries.

## 1. Context, and the prediction tested

A sheet-source arm and a lumped-port arm of the same **119x60x33** (235,620 cell) microstrip line were compared; the
pre-existing extraction measured a **22.77 %** disagreement in |s21| across the two arms when `s21_plane="cut"`.  A
prior patch added modal forward/backward decomposition at the port plane and at the cut plane, on the hypothesis that
the disagreement came from the port gauge; prediction: the two arms' |s21_modal| would then agree.

## 2. What the modal patch measured

Cut plane, 3600 steps, one series-50 ohm load at cell 104:

| key | sheet | lumped |
| --- | --- | --- |
| `s21_modal` | 1.3173174647+0.5992023099j (\|.\|=1.44719) | 1.0539262054+0.4703122649j (\|.\|=1.15410) |
| `modal_forward_port` | 1066.749032 | 73530.457524 |
| `modal_backward_port` | 449.505740 | 47616.514853 |
| `modal_forward_cut` | 1543.792149 | 84861.732399 |
| `modal_backward_cut` | 537.281422 | 29533.233645 |
| `modal_ae_over_ah_port` | 2.215645 | 3.438510 |
| `modal_ae_over_ah_cut` | 2.023868 | 2.024900 |
| `modal_gamma_cut` | 0.348027 | 0.348016 |
| `s21_abs` | 1.1719429961 | 0.9545873497 |
| `s21_arg` | 0.0698386691 | -0.0367715755 |
| `passivity_sum` | 1.4561165884 | 0.9960322166 |
| `z0_abs` | 59.646805 | 90.764859 |

- (i) The |s21_modal| arm gap is **25.40 %**, slightly WORSE than the **22.77 %** it was meant to cure.  The
  prediction is falsified.
- (ii) Both arms now read |s21_modal| > 1 (**1.44719** / **1.15410**) on a single passive series load: non-passive
  in both arms.  The pre-existing `s21_abs` is not both > 1 (see §9).
- (iii) `modal_gamma_cut` agrees across the arms to **3e-5** (0.003 %): the modal machinery is consistent and the two
  arms' fields are identical on a clean plane.
- (iv) `modal_ae_over_ah_port` is **2.215645** in one arm and **3.438510** in the other, both far from 1 and
  arm-dependent, so the port plane is not a travelling wave in EITHER arm.
- (v) `s21_modal` = (forward amplitude at the cut plane)/(forward amplitude at the port plane), so it inherits the
  port plane's contamination directly.

Conclusion: the modal split cured the gauge question and, in doing so, located the defect at the reference plane, not the gauge.

## 3. Sanity check on the cut plane

A forward wave should read |a_e/a_h| near `zc/z0_power` (approximately 1.07 for this geometry, but see §9); the cut
plane reads **2.024** in both arms, which is the standing-wave ratio |1+gamma|/|1-gamma| for |gamma| = **0.348**
(**2.07**).  So the cut-plane reading is the expected standing wave, identical in both arms -- not an error.

Geometry constants (mode plane on the same 119x60x33 mesh: h = 1.6e-3, w = MS_W = 3.2e-3, eps_r = 4.4,
n_sub = 6, k_strip = 6, iy_strip_centre = j_centre = 30, n_clean = 18, n_air = 27):

| quantity | value |
| --- | --- |
| `v_mode` | 9.6980722399 |
| `i_mode` | 0.2062265521 |
| `z0_power` | 47.0263025848 |
| `eta_eff` | 199.6995441939 |
| `power` | 1.0 |
| `electric_norm` | 399.3990883877 |
| `magnetic_norm` | 0.0100150454 |
| v_mode * i_mode | 2.0000 (i.e. 1 W) |
| peak \|h_y\| / peak \|e_z\| | 0.0050075227 |

## 4. The station-pair measurement, with no port plane

v and i fitted at 7 station planes, node columns 18/32/45/59/73/86/100 of the same run, giving travelling-wave
amplitudes A = (v + zc*i)/2 * exp(+gamma*x) with the trace current taken positive, as `emfit/studies.py:4464`
does for station arrays:

| fitted quantity | sheet arm | lumped arm |
| --- | --- | --- |
| `zc` | 51.57599007600265+3.8126535021434034j | 51.94393805995951+4.020753706464681j |
| `beta` | 230.32360608971825 | 230.77552567542133 |
| `gamma_v` | 0.0032510312+0.0003276992j | -0.0005868941+0.0034730216j |

The two arms' fitted impedances agree to **0.7 %**.

## 5. The load-free span result

Station planes only (span 0.0048 m to 0.0266667 m, node columns 18 to 100, no port plane, provenance recorded as
`null` on the `SPAN_S21_UNMEASURED` path):

| key | sheet | lumped | arm gap |
| --- | --- | --- | --- |
| \|s21\| | 0.9343123253387774 | 0.9573798337006384 | **2.41 %** |
| `power_ratio_mean` | 0.9998208466517561 | 0.9996806593368143 | 0.014 % |
| `eps_eff` | 3.553955562668989 | 3.5651109385990654 | 0.31 % |
| `fit_residual` | 0.022818412489720896 | 0.021736143846399093 | 4.86 % |
| `gamma_abs` | 0.0033291589611115766 | 0.0038457633378597834 | 14.4 % |
| `passivity_sum` | 0.8729506045793418 | 0.9165909358723129 | 4.76 % |
| `z0_abs` | 28.62854444000808 | 57.58245152164417 | 2.01x |

The load-free span gap is **2.41 %**, not 22.77 %; the passivity verdict on both records is `pass` (assessed).
`power_z0_port` (sheet) = 28.57367974342262.  Over all 21 station pairs the two arms' |a_j/a_i| disagree by under
**2 %** for every pair that excludes station 0 (best 4->5 **0.002 %**, 4->6 **0.033 %**, 5->6 **0.035 %**, 2->3
**0.417 %**), while every 0->j pair is **2.13-2.44 %**: station 0 is the contaminated one.

## 6. Two independent defects, separated

**Defect 1 (reference plane).**  The port plane at station 0 is in the near field of the launched mode and is not a
travelling wave in either arm (`modal_ae_over_ah_port` 2.215645 / 3.438510), so using it as the denominator of the
transmission injects a large, arm-dependent error; the clean planes at stations 3-6 agree to hundredths of a percent.

**Defect 2 (normalisation).**  Power is conserved across the load-free span to **0.014 %**, so a lossless span
must read |s21| = 1.0, yet the sheet arm reads **0.93431** (6.57 % low) and the lumped arm **0.95738** (4.26 %
low).  `z0_model/zc_fit` = 48.09865506799058 / 51.57599007600265 = **0.93262**, matching the sheet arm's 0.93431
to **0.2 %**, so the extraction normalises with `z0_model` = **48.09865506799058** rather than the impedance the
field carries.  Separately, `z0_abs` differs twofold between arms (**28.62854444000808** vs
**57.58245152164417**) though the fitted station impedance agrees to 0.7 %.

## 7. Proposed cure, NOT implemented

1. **Stop dividing by the port plane.**  Reference the transmission between two clean planes (the station pair, e.g.
   columns 86->100 or 73->100, which agree across arms to 0.03 %) and de-embed back to `x_port` by phase with the fitted `beta`.
2. **Port plane as launch plane only**, plus a warn-only near-field diagnostic that fires when |a_e/a_h| departs
   from approximately 1.07, or when the port ratio differs from the station fit by the observed factor
   (**28.6285 / 51.57599 = 0.555**; equivalently the station fit exceeds the port value by **1.80x**).
3. **Normalise with the fitted `zc`**, not `z0_model`.
4. **Falsifiable test of the cure**: rerun the cut-plane pair and check that |s21| lands near the physical
   `2*Z0/(2*Z0+50)` = **0.675** for this load in BOTH arms, instead of **1.1719** (sheet) and **0.9546** (lumped).

Code locations: default `s21_planes = (float(station_x[0]), float(station_x[-1]))` at `emfit/studies.py:4340`;
the cut branch overriding it to `(x_port, x_cut)` at `:4398`, inside `if ix_extract is not None:` at `:4381`;
`a_port = forward_wave_amplitude([v_port], [-i_trunc], [x_port], gamma_split, zc_split)[0]` with
`s21 = raw_s21 / reference.forward_ratio(x_port, x_cut)` at `:4425-4426`; the station-only path at `:4459`;
`deembed_distance` at `:4286`, feeding only `gamma_port` / `deembed_reflection` at `:4289`, never the transmission.

## 8. What this does NOT show

- It does not show that the field solver disagrees between arms: the fields agree to 0.02-0.4 % on clean planes (`modal_gamma_cut` to 0.003 %).
- It does not quantify the residual 2.41 % span gap beyond noting station 0 is still 2.1-2.4 % contaminated.
- It does not establish which of the two defects dominates the cut-plane error.
- It does not validate the proposed cure: the 0.675 target is a prediction, not a measurement.

## 9. Numbers recorded as given that do not close

- Section 2 (ii) says "both arms now read |s21| > 1", but only |s21_modal| is > 1 in both arms (1.44719 /
  1.15410).  The pre-existing `s21_abs` is > 1 only in the sheet arm (1.1719429961); the lumped `s21_abs` is
  0.9545873497 with `passivity_sum` 0.9960322166.
- Section 3's "approximately 1.07" does not follow from the constants recorded there: `zc_fit/z0_power` =
  51.57599007600265 / 47.0263025848 = 1.09675, `z0_model/z0_power` = 1.02280.
- `z0_model/zc_fit` recomputes to 0.932578, not 0.93262 (4e-5 apart); the 0.2 % match to 0.93431 holds either
  way (0.186 % recomputed).  `2*Z0/(2*Z0+50)` with Z0 = `zc_fit` gives 0.673527, not 0.675.
- `power_z0_port` (sheet) 28.57367974342262 differs in the last digits from the banked record's `z0_re`
  28.573679743422613.

## 10. Next

A ruling is needed before the extraction is changed -- this is a KB-affecting design decision: either confirm the
reference-plane reframing (defect 1) and the normalisation change (defect 2), which authorises section 7's cure, or
reject it and direct another approach.  Until then the modal patch stays uncommitted on disk as a diagnostic, the
pre-existing extraction is untouched, and every pre-existing output field was verified bit-identical in both arms.
