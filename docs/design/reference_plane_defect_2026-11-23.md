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

> **RETRACTED 2026-11-23 — falsified by code read.**
> The claim below, that `z0_model` participates in the s21 normalisation, is
> false. `z0_model` is assigned once at `emfit/studies.py:4766` from the
> closed-form `Microstrip` object built at `:4264`, and its only readers are
> the report/provenance paths at `:1783`, `:5834`, `:5890`, `:5988` and
> `:6299`. The s21 path takes its impedance from
> `zc = complex(station_fit.z0)` at `:4328` and its phase from the fitted
> `beta` produced by `fit_beta(...)` at `:4110`-`:4111`. The observed
> load-free span shortfall (6.57 % / 4.26 %) is therefore **not** a
> normalisation defect, and the numerical coincidence
> `z0_model / zc_fit = 0.932578` vs the observed `0.934312` carries no
> evidential weight. This block and sections 6.1-6.3 supersede the section's
> original text, which asserted a normalisation defect in `z0_model`; the
> retracted claim is recorded inside the retraction itself so that the record
> of the error survives its correction.

### 6.1 What the code actually does

`s21` is formed from water amplitudes that are split with the fitted
characteristic impedance, not with the closed-form model:

- `a = 0.5 * (v + zc * i) * exp(+gamma * x)` for the forward wave,
- `b = 0.5 * (v - zc * i) * exp(-gamma * x)` for the backward wave,

with `zc = complex(station_fit.z0)` and `station_fit` produced by
`fit_station_impedance(...)` from the station voltages and currents of the
same run. `z0_model` never enters this expression.

### 6.2 What is actually wrong, and what is now open

The load topology is settled, and it is favourable: the 50 ohm load is a
**series** element, not a shunt.  `emfit/studies.py:3194` builds the strip's
`E_x` edges at the load column, `:3201` removes them from the perfect-conductor
set (`pec[edges] = False`) and `:3208` bridges exactly those edges with
`sigma[edges] += 1.0 / (edges.size * float(load.value))`, with no path to
ground.  The strip runs on into a six-cell PML on the far wall (`:3296`,
`:3305`), so the element sits in an otherwise matched line.  The series forms
`|S11| = R/(2*Z0+R)` and `|S21| = 2*Z0/(2*Z0+R)` are therefore the correct
ones, and the ruling's target has the right shape.

What is not settled is `Z0` itself:

| estimator | value (declared) | value (lumped) |
|---|---|---|
| station fit `zc` (cut-plane record) | 51.710522587 + 3.852421259j | 51.965350467 + 3.945124066j |
| closed-form `z0_model` (reports only) | 48.098655 | 48.098655 |
| inverted from the load-plane reflection, series model | 58.11 | 58.95 |

Two candidate explanations were tested and **both eliminated**:

- *Station selection.*  `fit_beta` (`emfit/ports.py:861`) and
  `fit_station_impedance` (`emfit/ports.py:1429`) both refuse fewer than four
  stations, so every legal window was refitted.  Over the subsets `0..6`,
  `1..6`, `2..6`, `3..6`, `1..5` and `2..5`, `Re zc` spans only **51.30-52.20**
  and `beta` only 229.3-231.1 rad/m (+-0.8 %), while the reference plane moves
  from 4.800 mm to 15.733 mm.  The fit is subset-robust, and station 0's known
  2.1-2.4 % contamination does not cause the gap.
- *A scaled voltage/current pair in one arm.*  Refuted.  Across the two
  cut-plane records `|v|` and `|i|` differ between arms by the same uniform
  factor (about 1/55, a unit convention), and the per-station
  `Re(v*conj(i))/|i|**2` agrees at all seven stations to within **1.2 %**.  The
  earlier 2.01x pair (28.628544 vs 57.582452) is the **port-plane** `z0_abs` of
  the *load-free span* record, that is, the already-documented near-field
  contamination of the port plane; and a per-station `z0_power` is a local
  impedance on a standing wave (30-80 ohm here), not `Z0`.  Neither was ever
  evidence of a normalisation defect.

The disagreement that remains is real and constant.  The load-plane reflection
is 0.300803 (declared) / 0.297806 (lumped), the two arms agreeing to 1.0 %,
against a series prediction of 0.32590 / 0.32482 at the fitted `zc` - about
**8 % low**, outside the entire subset spread.  The falsifiable target
`2*Z0/(2*Z0+50)` therefore evaluates to **0.6735** at the fitted `zc` and to
**0.6992** at `Z0 = 58.11`, so the target itself is uncertain by 3.8 %.

`|Gamma|` is not independent of `zc`.  `b/a` is
`(v - zc*i)/(v + zc*i)`, so it consumes the very `zc` the fit produced; for a
fixed `(v, i)` at the load plane there is exactly one `zc` that reconciles the
measured ratio with the series prediction, and it is 58.1.  The one absolute
impedance in the problem is the 50 ohm constant in the code.  The fitted `zc`
is the derived quantity, and it is the one on trial.

### 6.3 The experiment that decides it

`|Gamma|` becomes independent of `zc` only when read from the **standing-wave
envelope**, `|Gamma| = (Vmax - Vmin)/(Vmax + Vmin)`, which uses `|v(x)|` alone.
With `R = 50` exact, `Z0 = 50*(1 - |Gamma|)/(2*|Gamma|)` then follows with no
fitted impedance anywhere in the chain.

Seven stations, roughly a full standing-wave period apart, cannot do this: the
discrete reading gives `|Gamma|` of 0.246, and a parabola through the sampled
extrema 0.272, against 0.301 from the water split - a 9-10 % under-read that is
sampling error, not physics.  The required run is load-free with about **41
stations**, roughly 10 degrees of standing-wave phase between samples, reading
`|Gamma|` and `beta` off the envelope extrema.  It needs no new physics, one
solve, and it settles whether the fitted `zc` is 11 % low or the `Z0 = 58.11`
inversion is.

Cross-check on the same footing: a second run with `load.value` doubled to
100 ohm.  If the conductance stamp is linear in `R`, the reflection must land
on `R/(2*Z0+R)` for the same `Z0`; if it does not, the stamp is indicted.  The
stamp has no cell-size term at all (`:3208` divides by `edges.size * R` only),
while the resistive loss itself enters through `dt*sigma/eps` in
`emfit/evolve.py:509-512`, so a discretisation-dependent effective resistance
is exactly the thing to test.

Until both are done, no cure should be fitted: it would be fitted to a target
the evidence cannot yet choose between.

## 7. Proposed cure, NOT implemented

1. **Stop dividing by the port plane.**  Reference the transmission between two clean planes (the station pair, e.g.
   columns 86->100 or 73->100, which agree across arms to 0.03 %) and de-embed back to `x_port` by phase with the fitted `beta`.
2. **Port plane as launch plane only**, plus a warn-only near-field diagnostic that fires when |a_e/a_h| departs
   from approximately 1.07, or when the port ratio differs from the station fit by the observed factor
   (**28.6285 / 51.57599 = 0.555**; equivalently the station fit exceeds the port value by **1.80x**).
3. **Pin Z0 before normalising anything** — the target 2*Z0/(2*Z0+50) moves 0.6735 -> 0.6992 between the fitted zc and Z0 = 58.11, so the normalisation has nothing trustworthy to normalise to (see 6.2 and 6.3).
4. **Falsifiable test of the cure**: rerun the cut-plane pair and check that |s21| lands near the physical
   `2*Z0/(2*Z0+50)` for this load in BOTH arms, instead of **1.1719** (sheet) and **0.9546** (lumped).  That target
   is **0.6735** at the fitted `zc` and **0.6992** at `Z0 = 58.11`, so the test is only falsifiable once `Z0` is
   pinned (section 6.3): pin it first.

Code locations: default `s21_planes = (float(station_x[0]), float(station_x[-1]))` at `emfit/studies.py:4340`;
the cut branch overriding it to `(x_port, x_cut)` at `:4398`, inside `if ix_extract is not None:` at `:4381`;
`a_port = forward_wave_amplitude([v_port], [-i_trunc], [x_port], gamma_split, zc_split)[0]` with
`s21 = raw_s21 / reference.forward_ratio(x_port, x_cut)` at `:4425-4426`; the station-only path at `:4459`;
`deembed_distance` at `:4286`, feeding only `gamma_port` / `deembed_reflection` at `:4289`, never the transmission.

## 8. What this does NOT show

- It does not show that the field solver disagrees between arms: the fields agree to 0.02-0.4 % on clean planes (`modal_gamma_cut` to 0.003 %).
- It does not quantify the residual 2.41 % span gap beyond noting station 0 is still 2.1-2.4 % contaminated.
- It does not establish how much of the cut-plane error is the reference plane and how much is the unpinned `Z0`.
- It does not validate the proposed cure: the target `2*Z0/(2*Z0+50)` lies between **0.6735** and **0.6992**
  depending on which `Z0` you believe, so it is a prediction resting on an impedance that is not pinned, not a
  measurement.

## 9. Numbers recorded as given that do not close

- Section 2 (ii) says "both arms now read |s21| > 1", but only |s21_modal| is > 1 in both arms (1.44719 /
  1.15410).  The pre-existing `s21_abs` is > 1 only in the sheet arm (1.1719429961); the lumped `s21_abs` is
  0.9545873497 with `passivity_sum` 0.9960322166.
- Section 3's "approximately 1.07" does not follow from the constants recorded there: `zc_fit/z0_power` =
  51.57599007600265 / 47.0263025848 = 1.09675, `z0_model/z0_power` = 1.02280.
- `z0_model/zc_fit` recomputes to 0.932578, not 0.93262 (4e-5 apart); the 0.2 % match to 0.93431 holds either
  way (0.186 % recomputed).  `2*Z0/(2*Z0+50)` with Z0 = `zc_fit` gives 0.673527, not 0.675.  With the reflection-implied Z0 = 58.11 the target is 0.6992, so quoting 0.675 understates its spread.
- `power_z0_port` (sheet) 28.57367974342262 differs in the last digits from the banked record's `z0_re`
  28.573679743422613.
- The earlier claim that one arm stores a scaled voltage/current pair (the 2.01x `z0_abs` gap) is retracted:
  it is the port-plane value of a different record, and the station-level audit agrees to 1.2 %.

## 10. Next

The ruling of 2026-11-23 approved the reference-plane reframing (defect 1) together with a normalisation change that
was described as defect 2.  Defect 2 is retracted (section 6): the code already normalises with the fitted `zc`.
What that ruling could not settle, because the evidence did not exist yet, is which value of `Z0` the approved cure
should target.  That is now the only open decision: pin `Z0` with the two measurements in section 6.3 before any
extraction code is changed.  Until then the modal patch stays uncommitted on disk as a diagnostic, the
pre-existing extraction is untouched, and every pre-existing output field was verified bit-identical in both arms.
