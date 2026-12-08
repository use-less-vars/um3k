# Port termination design note

Design note A of five. Verification plan B is section 9.

Scope: one change to the pulse driver's port boundary. The source behaves today as an open circuit to
anything returning from the line; the change puts an explicit matched conductance across the port gap so
that it does not.

Nothing here is implemented. No number in this note comes from a run of the terminated configuration,
because no such run exists. Values marked **INFERRED** are derived from measured records and carry the
assumptions beside them. Values marked NOT ESTABLISHED are collected in section 10 with the test that
establishes them.

## Revision log

This revision is surgical. It changes what the note claims and what supports it; it does not change the
design decision. The station set {18, 60, 120, 200}, the pass window [0.80, 1.25], the sign requirement -1
and the 3-of-4 majority are carried over unchanged from the failed control, and that control stays **FAILED**.
Five refinements are made, tagged **[A]**..**[E]** at the point of use:

| # | Refinement | Where |
|---|---|---|
| A | The measured echo ratio is renamed **q_echo** := \|a_2\|/\|a_1\| and identified as a **lower bound**: `q_echo = \|Gamma_src\| * \|Lambda\|` with `\|Lambda\| <= 1`. So `q_echo <= 0.05` does **not** establish `\|Gamma_src\| <= 0.05`. The reflection itself is measured in a **PML-terminated** run with no far-end reflector, added as test **V2b**. | 1, 6, 9, 10 |
| B | A new subsection **G1 -- final PEC control acceptance** follows V1..V6. V1..V6 are preconditions only; **G1 is the only thing that licenses a PML claim.** | 9 |
| C | "The two estimators agree within 5 percent" is replaced by two field-derived estimators **E1** (spectral ratio) and **E2** (power-current), plus **E3**, an independent **analytic upper-bound check** and not a third estimator, with the **shared blind spot** that makes E1/E2 agreement necessary but not sufficient. E3 catches a scale error in one direction only: it does not close that blind spot, and the three together do not establish a two-sided uncertainty interval for Z0. | 5, 9, 10 |
| D | The legacy 1.3e-4 noise figure stops being a threshold or an expectation. A **background measurement protocol** replaces it, with a derived resolution limit (`u_est/3`) and a 5x-background rule; below that the output is an honest upper bound. | 1, 6, 9, 10 |
| E | Four statements are corrected, and these are **internal corrections found by audit, not new reviewer requests**. **E3 becomes a one-sided anchor**: the gate is `Z0_measured <= E3 * 1.02`, where the 2 percent is **estimator slack only** -- numerical noise and fit bias -- and a shortfall of `Z0_measured` **below** E3 is **reported as fringing**, never used to reject. E3 is a **parallel-plate** value that omits fringing, fringing adds capacitance per unit length, and fringing therefore **lowers** the measured Z0: an anchor derived by leaving out a known physical effect can bound the answer from **one side only**, so a one-sided gate is the correct form and a two-sided one would reject a correct measurement for a known modelling omission. **E2's peak-vs-RMS convention is pinned** -- `Z0 = 2P/\|I\|^2` with `P = 0.5 Re(V I*)`, `V` and `I` as **peak** phasors -- and a **synthetic self-test** (known real Z0, both estimators, acceptance excluding `2*Z0` and `Z0/2`, run at two scale factors) becomes a **precondition of V1**, because `emfit/ports.py:1792-1793` returns `power / \|I\|^2` and that expression is off by **exactly a factor of 2** under the wrong pairing: a factor-of-two result there is a convention bug, never a physics result. **The claim that the PML arm showed nothing above 1.3e-4 is false and is replaced by the measured record**: the `pml` entries of `tools/host/pulse-reflection/out/pulse_pec_result.json` give 1.2116640459398601e-04, 6.963493068569975e-05, 9.590187789136865e-05 and **4.298473623242897e-04** with signs -1, -1, -1, **+1**; the cell-200 value is **3.31x** the legacy 1.3e-4 figure and about **11x its own reported resolution**, and its cause is **NOT ESTABLISHED**. **The propagation speed is corrected to 1.7628 steps/cell**, the value of `spc()` at `tools/host/pulse-reflection/run_pulse.py:68-70` (`CELL / (V_P * DT_FROZEN)` = 1.7627553); at that v the implied reflector sits at cell **1.45** (cell 200) and cell **1.44** (cell 120) with a constant **5.6-cell** offset, which moves every intermediate number and **none of the conclusions**. | 1, 5, 9, 10 |

The scope statement at the top of this note holds unchanged: no number here comes from a run of the
terminated configuration, because no such run exists. Where a value is needed and no record supplies it, the
text says NOT ESTABLISHED rather than filling the gap with a plausible number.

## 1. Problem

**The failed control.** Four stations, {18, 60, 120, 200}. Pass criterion: |Gamma| inside [0.80, 1.25], sign
-1, at 3 of the 4 stations. The control returned:

| Station (cell) | measured \|Gamma\| | sign | inside [0.80, 1.25] |
|---|---|---|---|
| 18 | 1.257174976186466 | -1 | no, high by 0.0072 |
| 60 | 0.7530295997727323 | -1 | no, low by 0.047 |
| 120 | 0.8836791538905524 | -1 | yes |
| 200 | 0.9136310198676598 | -1 | yes |

Two of four pass. Three are needed. The control is FAILED.

**The pairing is established, not assumed.** The four values above are the `gamma` fields of the `pecref`
entries in `tools/host/pulse-reflection/out/pulse_pec_result.json`, cell by cell: 18 -> 1.257174976186466,
60 -> 0.7530295997727323, 120 -> 0.8836791538905524, 200 -> 0.9136310198676598. Each entry carries its own
`sign` field and all four are -1. The `control` block of the same json is consistent with the verdict above:
`stations_ok: 2`, `cells_ok: [120, 200]`, `lo: 0.8`, `hi: 1.25`, `need: 3`, `sign: -1`, `passed: false`.
An earlier draft of this note printed these as anonymous "station slots as reported" and disclaimed the
pairing; that hedge is **withdrawn**. The pairing is read off the record, every number below is identified by
cell, and nothing in this note rests on an unattributed slot index.

The half-spread of the four numbers is 0.252, half of 1.2572 - 0.7530; section 6 uses that as its scale.

**Sign and arrival are exonerated.** The main lobe of every station's matched-filter record sits within +-4
steps of the prediction, and re-centring the analysis window leaves each station's amplitude bit-identical.
So the amplitudes are wrong for a reason that is neither timing nor windowing. What is left is the content
of the record.

**Echo-train evidence.** The PEC-referenced arm carries a second return in every record. In the two long
records it is fully resolved:

| Record | first return | second return | separation |
|---|---|---|---|
| pecref, cell 200 | -0.907 | -0.695 | 700 steps |
| pecref, cell 120 | -0.878 | -0.697 | 418 steps |
| pecref, cell 18 | first return | ~39 steps behind (not reproducible from the capture; see the note below) | unresolved, one lobe |
| PML arm, all stations | (incident only; see 1 for the cell-200 residual that is NOT floor-limited) | no resolved second return; see the floor note below | - |

(the separations are read off the pecref records themselves -- 700 and 418 steps are the two-lobe spacing in `out/pulse_pec_capture.npz` at cells 200 and 120, and ~39 steps is this note's own reading of the unresolved cell-18 pair; the cell-60 readings are three different measurements of different things and are not to be merged -- about **231 steps** by matched filter, about **224 steps** by envelope peak-pick, and **236 steps** as the older unvalidated figure that appears in the prereg, not here, with no averaging of the three into a definitive number; the cell-18 ~39-step figure is NOT reproducible -- a two-lobe least-squares fit on that station is degenerate (~78 steps, residual 0.245) and no artefact stores 39 -- so it is a soft reading of an unresolved pair, not a measurement)

Both returns are inverted, and the second is inverted in the same sense as the first. The two arms differ
only in what sits at the far end, so the far end is not the source of the echo. The source end is. Cell 18
cannot settle the question alone because its two arrivals overlap into one lobe.

**The PML arm was never "nothing above 1.3e-4".** Earlier drafts of this note claimed the PML arm showed
nothing above 1.3e-4 after the incident, and compared other numbers against that. The claim is **false against
the run's own result file**: the `pml` entries of `tools/host/pulse-reflection/out/pulse_pec_result.json`
carry the four residuals below, all four with `floor_limited: false` and `suspect: false`.

| Station (cell) | PML-arm residual (`gamma`) | `sign` | that station's own `resolution` | residual / resolution | `A_ref_pp` |
|---|---|---|---|---|---|
| 18 | 1.2116640459398601e-04 | -1 | 3.7949183445646177e-06 | 31.9x | 0.17352876827578106 |
| 60 | 6.963493068569975e-05 | -1 | 6.898612173846189e-06 | 10.1x | 0.09751401328842821 |
| 120 | 9.590187789136865e-05 | -1 | 1.5072439941555598e-05 | 6.4x | 0.13141888823878317 |
| 200 | **4.298473623242897e-04** | **+1** | 3.761321204382642e-05 | 11.4x | 0.578155579285858 |

The cell-200 residual is **3.31 times** the legacy 1.3e-4 figure (4.298473623242897e-04 / 1.3e-04 = 3.3065), the
**largest of the four**, of **positive** sign where the other three are negative, and about **11 times its own
reported resolution** of 3.761321204382642e-05. **It is therefore not noise by the record's own criterion**,
and its cause is **NOT ESTABLISHED**. The amplitude evidence is worth recording and cannot settle it. It does
not scale with distance the way a fixed far-end reflection should: propagation across these same 182 cells
accounts for at most about 12 percent of the spread (section 1's own 0.939 one-way decay, squared for the
return trip), whereas the four span a factor of 6.2, and one fixed reflector returns one sign at every station,
not -1/-1/-1/+1. But those are the wrong quantities to decide it with: a residual return and a travel-loss
artefact are degenerate under one ratio, and the degeneracy is structural rather than a shortage of records
(section 6). The discriminator that is not degenerate is arrival time -- a return arrives, a loss deforms --
and it is set out below the geometric test as a preregistered measurement rather than argued here over
magnitudes.

That record is one more reason **not** to relax V4: the anomaly sits in the very arm a looser threshold would be
justified from, and any limit loose enough to admit 4.298473623242897e-04 admits everything in the table above.
Nothing below depends on the answer: section 9 measures each run's own background instead of inheriting a
number, and the 1.3e-4 figure -- **legacy `v1`**, a different source, launch and window -- is used here as
**neither a threshold nor an expectation**.

**Geometric test.** With v = **1.7628** steps/cell -- `spc()` at
`tools/host/pulse-reflection/run_pulse.py:68-70`, `CELL / (V_P * DT_FROZEN)` = 1.7627553, rounded to 1.7628 in
its own docstring -- the round trip to the launch plane predicts:

| Station | predicted | measured | residual |
|---|---|---|---|
| cell 200 | **680.4** steps | 700 steps | +19.6 |
| cell 120 | **398.4** steps | 418 steps | +19.6 |

A second propagating mode would put the echo at the *same* delay at every station, because the spurious
delay would belong to the mode and not to the geometry. That is not what is measured. The delay scales with
station distance, so the reflector is a fixed plane at the near, launch end of the line.

The residuals are equal, not proportional. An equal residual is a fixed *distance* offset, not a mode.
Dividing the measured one-way delays by v puts the reflector at cell 1.45 (from the 200 record) and cell 1.44
(from the 120 record): the two stations agree to about 0.01 cell, and the 19.6-step residual is a constant
5.6-cell offset between the plane the 680.4/398.4 prediction assumed and the plane the delays imply. This is
arithmetic on two delays and v, not an independent measurement of the reflector's position, and it is only
as good as v: a 1 percent error in v moves the implied position by about 2 cells at cell 200. At the earlier,
rounded v = 1.764 the same arithmetic gave 681/399 steps, planes at cell 1.6 and 1.5, and a 5.4-cell offset;
correcting v to the code's value moves every one of those numbers and **none of the conclusions** -- the equal
residual, the single fixed plane and the failure of the mode hypothesis all stand. It is offered to show that
one fixed plane explains both stations, which is where the mode hypothesis fails.

**Discriminating the residual: arrival time, not amplitude.** No amplitude argument can separate the
candidates, and the reason is structural rather than a shortage of records: a return that decays with distance
and a loss that grows with distance enter one ratio (section 6), and the four amplitudes of the table above
span a factor of 6.2 whichever of them is true. Arrival time separates them, because each candidate has its
own law in the station position and the laws differ in the **sign** of their slope. With `s = spc = 1.7628`
steps/cell (`run_pulse.py:68-70`), measured from the incident packet's own arrival at the same station:

```
return from the port plane       t = t0 + 2 * s * (x - 7)              slope  +2s = +3.526 steps/cell
return from the far plane        t = t0 + 2 * s * (W - x)              slope  -2s = -3.526 steps/cell
excess delay of a loss artefact  t = t0, no arrival of its own          slope   0
```

A two-parameter fit -- offset and slope -- therefore decides by the sign of one coefficient, and a loss
artefact is not a return at all: it has no arrival to time, it deforms the packet that carries it. Nothing in
that decision uses an amplitude, a pulse shape or a background.

The record already carries the first of those verdicts, and section 1's recurrence rests on it. The first
return's separation from the incident falls from **1466.6 steps** at cell 18 to **825.0 steps** at cell 200
(`FROZEN_TABLE`, `run_pulse.py:185-192`), a fall of `2 * s * 182` = **641.6 steps** across the 182-cell span,
which is 3.5255 steps/cell -- 2s, with a negative sign. Both readings are reproduced by a reflector at cell
434: `2 * s * (434 - 18)` = 1466.6 and `2 * s * (434 - 200)` = 825.0. So the first return pays the
station-to-wall round trip -- the `|Gamma_far|` term of `a_1` in section 1's recurrence -- and the sign of its
slope settles that geometry without any amplitude being used.

The pair that `q_echo` is taken from has the opposite signature, and that is what identifies it. The measured
spacings, 418 steps at cell 120 and 700 at cell 200, sit 19.6 steps above the port-to-station round trip
`2 * s * (x - 7)` = 398.4 and 680.4: a **positive** slope of 2s against the first return's negative one, so
the two returns in the ratio differ by a trip to the port plane and not by another wall bounce.

One candidate shares the near-plane slope and is therefore not removed by it: a spacing that carries both
trips,

```
t = t0 + 2 * s * (W - 7) + 2 * s * (x - 7)     slope +2s, offset 2 * s * (W - 7) = 1505.4 steps
```

which differs from the near-plane law by that constant and by nothing else, so the test against it is the
**offset** and not the slope. 1505.4 steps is 5.9 times the 253.8-step scale implied by
`run_pulse.py:288-293`'s own "a twelfth of an amplitude window" remark for its 21.1531-step figure
(21.1531 * 12 = 253.8), and the measured spacings sit at 39 to 680 steps, not at 1544 to 2186. Preregistered,
that is the discriminator: fit the offset and the slope of every candidate arrival at all four stations and
read three numbers -- the sign of the slope (port return, far return, or none), the offset against 1505.4
steps, and the residual per station.

Three things must be removed or stated before that fit means anything, and none of them is optional. The **arm
signature** `2 * (440 - 434) * s` = **21.1531 steps** is a constant offset between the PEC and PML arms at
every station (`run_pulse.py:231-238`, restated at `:292-293`): it has to be removed per arm before any timing
fit, and because it is constant it cannot mimic a slope. The **reflector plane must be fitted, not assumed**:
the 19.6-step residual of the geometric test is a 5.6-cell offset between the plane the 680.4/398.4 prediction
assumed and the plane the delays imply, and a fit that assumes cell 7 or cell 434 carries that offset into
every number it produces. And the **beta is not established**: `BETA_CW` = 123.0633 rad/m
(`run_pulse.py:55`) is 0.7548 percent above the vacuum-c beta at the CW tone, `omega / c` = 122.14137
(123.0633 / 122.14137 = 1.007548), which is `v_phi` = 2.9754656e8 m/s and `V_P` 0.755 percent below c, cause
**UNATTRIBUTED**. Distances converted with `spc` therefore carry a 0.755 percent systematic: 4.8 steps on the
641.6-step trend and 11.4 steps on 1505.4, inside the separations this test needs, but a systematic and not a
noise term.

One structural limit remains, and it is why this is preregistration rather than a result. The fit needs a
**matched-filter arrival picker with sub-step resolution**, and the driver has none: the recorder sums `E_z`
over the substrate column at one `y` and writes one value per station per step,
`pl_ez[js, j_centre, :n_sub].sum(axis=1)` into `rec = np.zeros((nsteps, js.size))` (`run_pulse.py:1619`,
`:1634`). Every arrival figure in this note is read off such a summed trace, which is why the tool's own remark
is phrased as a fraction of an amplitude window (`:288-293`) and not as a resolution. The discriminator is
fixed here, before any picker exists, so that building one cannot later be reported as having confirmed
anything.

**The echo ratio, and what it is not.**

| Station | first return | second return | q_echo |
|---|---|---|---|
| cell 200 | -0.907 | -0.695 | 0.766 |
| cell 120 | -0.878 | -0.697 | 0.794 |

**The recurrence behind the ratio.** Write `A` for the amplitude the source launches at the port plane and
`G(n)` for the one-way propagation factor over `n` cells of line measured from that plane: `G` is
multiplicative, `G(0) = 1` and `|G| <= 1`, because no passive length of line returns more than it
carries. The port plane is
cell 7 (`IX_PORT`, `tools/host/pulse-reflection/run_pulse.py:49`) and the far reflector is cell 434 in the PML
arm and cell 440 in the PEC arm (`PML_FACE_CELL`, `PEC_FACE_CELL`, `:50-51`). With `d` the distance from the
port plane to a station and `Wd` the distance from the port plane to the reflector, both in cells, the
arrivals at one station are

```
a_0 = A * G(d)                                          incident
a_1 = A * G(Wd) * Gamma_far * G(Wd - d)                 first return: one wall bounce
a_2 = A * G(Wd) * Gamma_far * G(Wd) * Gamma_src * G(d)  second return: wall bounce, then source bounce
a_3 = a_2 * Gamma_src * G(Wd) * Gamma_far * G(Wd)       and the bounce pairs repeat
```

Three ratios follow, and they are not the same ratio:

```
|a_1 / a_0| = |Gamma_far| * |G(2 * (Wd - d))|           station <-> wall round trip
|a_2 / a_1| = |Gamma_src| * |G(2 * d)|                  port <-> station round trip
|a_3 / a_2| = |Gamma_src * Gamma_far| * |G(2 * Wd)|     port <-> wall round trip
```

The pair the table above reports is `a_1` and `a_2` -- both columns are returns -- and their separation is what
identifies the segment each one paid. A pair that differed by a wall bounce would be separated by the
port-to-wall round trip, `2 * Wd * spc` = 1505.4 steps at every station, whereas the recorded separations are
700 steps at cell 200 and 418 at cell 120; the port-to-station round trip, `2 * (x - 7) * spc`, predicts 680.4
and 398.4, a constant 19.6-step residual at both. That is the geometric test above read in the other
direction: the test located the reflector, and it also names the segment the second return paid. So `Lambda`
is the round trip between the port plane and the *station*, `|G(2d)|`, and the port-to-wall round trip is not
in `q_echo` at all -- it enters only from `|a_3/a_2|` onward, where the train has become a geometric series.

With `|Gamma_far| = 1` at the PEC end the relation is therefore

```
q_echo = |a_2| / |a_1| = |Gamma_src| * |Lambda|,     |Lambda| = |G(2 * d)| <= 1
```

and the lower-bound conclusion below is unchanged. What the derivation adds is that the deficit is not one
unknown constant: `|G(2d)|` falls as the station moves away from the port, so one fixed reflection reads
smaller the further out it is measured. The two records above show exactly that -- 0.7938 at cell 120 against
0.7663 at cell 200, from the table's own amplitudes to four digits -- and it is why measuring the ratio at more
than one station discriminates at all (section 6, mitigation (b)).

Two limits belong here rather than only in the run list. The recurrence needs a far reflector: the wall bounce
is what brings the packet back, and with the far end absorbing there is no second return and no ratio to take.
`q_echo` is therefore a **PEC-arm quantity**, and V2's ratio test cannot be run in the PML arm at all -- that
arm has one return per station, which is a different estimator (V2b, section 6). And the train yields the
product `|Gamma_src| * |Lambda|` and nothing finer: no ratio among the arrivals separates the reflection from
the propagation that multiplies it, so no number of fitted arrivals recovers `|Gamma_src|` from the echo train
alone.

That ratio is an **INFERRED ECHO AMPLITUDE RATIO**, called **q_echo** from here on and defined per station as

```
q_echo := |a_2| / |a_1|
```

It is not an energy fraction and not a directly measured source reflection coefficient. It is a ratio of two
matched-filter amplitudes from one record, and it inherits every assumption of the arrival decomposition that
produced them. The second echo has crossed the line twice more than the first, so it has paid extra
round-trip propagation loss, and that loss multiplies the same ratio the reflection does:

```
q_echo = |Gamma_src| * |Lambda|,        |Lambda| <= 1
```

where `Gamma_src` is the source-plane reflection coefficient and `Lambda` collects everything the second return
pays that the first did not. The recurrence above fixes what that is: the two returns differ by a trip from the
station back to the port plane and out again, so `Lambda` is the round-trip propagation factor over the
port-to-station distance -- `|G(2d)|` in the notation above -- together with any other amplitude-dependent loss
the second pass carries. Because `|Lambda| <= 1`,

```
q_echo <= |Gamma_src|
```

so **q_echo is a lower bound on the reflection, not an estimate of it.** The direction matters and is easy to
get backwards: an observed `q_echo <= 0.05` is consistent with a `|Gamma_src|` as large as `0.05 / |Lambda|`,
and `|Lambda|` is not measured. **q_echo <= 0.05 therefore does not establish |Gamma_src| <= 0.05**, and a
claim of that shape would be unsupported exactly where it matters. Section 6 states the measurement that does
establish it: a **PML-terminated** run with no reflector at the far end, where a returning wave sees the source
plane and nothing else. That measurement is test V2b in section 9.

**Travel-loss bound and implied value.** The incident packet falls from A_inc_pp 1432.152 at cell 18 to
1345.025 at cell 200: a ratio of 0.939, about 6 percent over 182 cells, and the decay is mostly near-field.
The true source reflection is therefore at or above q_echo, and the implied value -- bearing in mind that
q_echo understates it rather than overstating it -- is approximately **0.78-0.80, INFERRED**. The correction
is small; its exact size depends on where along the line the 6 percent is spent, which the incident packet
alone does not settle. That loss is an open item in section 10, and bounding it is part of the acceptance
in section 9.

An inferred source reflection near 0.8 with sign -1 is strong enough to act on. It says the source plane is
not merely imperfectly matched. It is close to a reflecting wall.

### Classification under the C9 sequencing ruling

The control recorded in section 1 is **Experiment A** of the C9 sequencing ruling, recorded in
`docs/design/c12_v6_adjudication.md` (Q5): an acquisition-chain diagnostic, run with the current,
uncorrected chain.

It is **not** a governed C9 verdict in either direction. It neither passes nor fails C9. It carries no C9
weight in either direction, and it must not be cited as a C9 failure. What it establishes is what the
acquisition chain does when driven: echo trains in every PEC-referenced record, no resolved second return
in the PML arm, and a delay that scales with station distance while the residual stays constant.

**Experiment B**, the governed C9 measurement, has not been performed. It requires two things first: the
correction of the launch-plane termination identified in section 1, and an independent verification of the
calibration/reference plane. The driver artefact that Experiment B specifies does not exist in this tree.

The sequencing is (b) — repair and verify first — because of what section 1 establishes: if the echo train
belongs to the near, launch end of the line, then a failed amplitude there is not attributable to the
physics under test. A measurement taken before the chain is shown not to contaminate the record would
measure the instrument instead.

## 2. What the source is today

**A soft edge current in amperes.** The driver writes a current onto the port's strip column and hands it to
the stepper as `j`. `emfit/studies.py:3719-3723`, inside the wider source block `:3715-3726`:

```python
def _drive_lumped(value):
    """The port column's soft current -- silent on the sheet arm."""
    if sheet_source is not None:
        return
    current[port_edges] = value * launch_profile
```

`port_edges` is built at `emfit/studies.py:3434-3435`, inside the `:3432-3435` band that also builds
`port_column` and the `LumpedPort`, from `column_path` over the strip:

```python
port_edges = np.unique(np.concatenate(
    [column_path(cc, ix_port, int(j), 0, k_strip) for j in range(j0, j1 + 1)]))
```

The drive is documented as `drive: Source amplitude [A].` at `emfit/studies.py:2955`. The waveform at
`emfit/studies.py:4017-4024` drives `ricker(n * dt, 2.0 / f_pulse, f_pulse)`, and `emfit/studies.py:4024`
hands the vector to the stepper as `current`, which `emfit/evolve.py:89-90` receives as the `j` argument of
`step_explicit`: the `+j` term of Ampere's law.

**Consequence in transmission-line terms.** This is an **ideal current source**: infinite internal
impedance. In a transmission-line picture an infinite-impedance source in shunt with the line is an **open
circuit** to a returning wave. The wave is not absorbed and the current it induces is re-launched. That is
the mechanism behind the echo train in section 1, and it is why there is a train at all rather than a single
reflection.

**The codebase says so in one place.** `emfit/modalport.py:1-19` is accurate and current:

> "``inject`` writes a **soft source** on the profile. It does not terminate the guide. There is no
> absorbing port in this codebase, so a wave travelling back down the line reflects off the port plane (or
> off whatever PEC or PML the caller has there) exactly as it would with no port at all."

**And the opposite in another place.** `emfit/ports.py:1-31` still gives, as its reason for not terminating
anything:

> "That needs a *resistive* termination on a mesh edge, and :class:`emfit.evolve.FITStepper` only knows how
> to pin PEC constraints -- there is no resistive edge in the discrete model to divide by."

That statement is **stale**. Section 4 shows a resistive edge exists, is already used for lumped loads, and
needs no new machinery. The paragraph's *conclusion* (two probes instead of a termination) survives, because
a two-probe decomposition is still the right way to read a wave off the line. Only the premise is wrong.
This is a documentation defect to fix, and it is **not a blocker**: it changes no code path and no result.

**The nominal 50 ohms is a label.** `emfit/ports.py:201` carries `z0: float = 50.0` on `LumpedPort`. Its
own docstring says what the field is for: `z0` "is carried for the caller (turning a travelling wave into
power, say); nothing here **divides by** it, because the two-probe decomposition does not need an impedance"
(`emfit/ports.py:185-188`). It is a placeholder, not a property of this line, and **must not be used as the
termination value**. Section 5 says what is used instead.

## 3. Proposed termination: physical picture

A **Norton source**: the ideal current generator that already exists, in parallel with a conductance 1/R_src
across the port gap. The conductance is the whole addition.

With R_src = Z0 of the propagating mode, the returning wave sees a matched load. In the continuous 1-D limit
Gamma_src = 0, the line stops being a cavity, and the first return becomes the only return.

Three consequences, stated here rather than left to be discovered.

**1. The launched amplitude roughly halves.** The source drives into R_src in parallel with the line, so the
current divides. This is accepted and declared in section 7. It is a scale factor on the incident packet,
not a change of shape, and section 9 makes that a test rather than an assumption.

**2. A single real conductance matches at one frequency only.** The residual is

```
Gamma(omega) = (Z0(omega) - R_src) / (Z0(omega) + R_src)
```

zero where R_src = Z0 and growing away from it. It must be reported **across the pulse band**, not assumed
flat and not quoted at one bin. The section 6 target applies to the worst frequency in the band, not to
f_pulse.

**3. This is a load, not an absorber.** It removes the reflection at the source plane. It does not shorten
the line or make the PEC arm behave like the PML arm. The PEC arm keeps its far-end reflection; what changes
is that the echo train stops being re-launched.

## 4. Proposed termination: discrete implementation

The news here is good. The discrete machinery already exists and is already used for lumped loads. No new
physics, no new stability analysis, no new solver path.

**The Ampere law is already trapezoidal in time.** `emfit/evolve.py:1-31` gives the scheme:

```
h^{n+1/2} = h^{n-1/2} - dt * (1/m_mu) * (C e^n)             Faraday
e^{n+1}   = [ (m_eps/dt - m_sigma/2) e^n + (C~ h^{n+1/2} - j) ]
            / (m_eps/dt + m_sigma/2)                         Ampere
e^{n+1}[PEC] = 0
```

and why it matters, in its own words: the per-edge amplification factor is `(1 - a/2) / (1 + a/2)` with `a =
dt m_sigma / m_eps`, "whose magnitude is strictly below one for every ``m_sigma >= 0``", whereas an explicit
`-dt m_sigma e^n` term would need `a < 2`. Any non-negative conductance is stable, at any size, at no
time-step penalty. The same docstring states the intent: `m_sigma` "represents distributed material
conductivity and, *equally*, a lumped circuit load -- a load is nothing but a conductance between two edges,
so the stepper never has to learn what a board is".

**The kernel and the update order.** `emfit/evolve.py:89-90`:

```python
def step_explicit(e, h, C, C_tilde, inv_m_mu, inv_m_eps, dt, loss_num=None,
                  loss_den=None, pml=None, pec_idx=None, j=None):
```

Order, as executed at `emfit/evolve.py:119-136` (abbreviated; the real code uses in-place steps that are
elementwise bit-identical):

```
h -= dt * inv_m_mu * (C @ e)         # h update
pml.damp_h(h, dt)                    # if pml
ce = C_tilde @ h                     # curl of h
ce = ce - j                          # if j
e  = (e * loss_num + ce) * loss_den  # loss application
pml.damp_e(e, dt)                    # if pml
e[pec_idx] = 0.0                     # PEC pin
```

The load enters at the loss application and only there. It does not touch the curl, the PML or the PEC pin.

**Coefficients, and the existing resistor path.** `emfit/evolve.py:497-512` builds the coefficients once, at
construction:

```python
rate = self.m_eps / self.dt
half = 0.5 * ms
self.loss_num = rate - half
self.loss_den = 1.0 / (rate + half)
```

i.e. `loss_num = m_eps/dt - m_sigma/2` and `loss_den = 1/(m_eps/dt + m_sigma/2)`: exactly the two bracket
terms above. If `m_sigma` is absent or all zero both stay `None` and the lossless branch is taken.

A resistor is already realised this way:

* `emfit/studies.py:3242`: `sigma[edges] += 1.0 / (edges.size * float(load.value))`, under
  the comment "One element spread over the ``len(edges)`` parallel paths."
* `emfit/studies.py:3254`: `m_sigma = sigma if np.any(sigma) else None`
* `emfit/studies.py:3353`: `stepper_kwargs = {} if m_sigma is None else {"m_sigma":
  m_sigma}`

So a resistor between edges is a total conductance 1/R, divided evenly over the `edges.size` edges that
carry it, handed over as `m_sigma`.

**The source termination is that same expression.**

```python
sigma[port_edges] += 1.0 / (port_edges.size * R_src)
```

Total shunt conductance 1/R_src spread evenly over the port edges. The term goes into the existing `sigma`
array, through the existing `m_sigma` argument, consumed by the existing loss coefficients. That is the
whole change.

**With the term off, nothing moves.** `emfit/evolve.py:30-31`: "With ``m_sigma`` all zero the update reduces
to the lossless line above *bit for bit*." The legacy configuration is preserved by the arithmetic, not by
convention. That is what makes section 8's versioning safe.

**The one real discrete caveat.** The conductance is spread as an **equal share per edge**. That is a lumped
approximation to a modal load: it is exact only if the mode's field is uniform across the port
cross-section. For a non-uniform mode the shares should be mode-shape weighted, and an equal share
mis-terminates the edges where the mode is weak or strong. This is why R_src is established by measurement
(section 5) and why the residual is measured (section 6) rather than assumed small. If the approximation is
poor, V2 will say so.

**The eigensolver cannot check this.** `emfit/eigen.py:161-165` ignores `sigma`: it warns that "sigma is
ignored by the dense solver; the spectrum returned is the lossless one, and loss is modelled only by
FITStepper(m_sigma=...)". Validation has to be time-domain.

## 5. How R_src is established

**Not 50 ohms.** Section 2 rules out the placeholder. R_src is the **modal characteristic impedance of the
propagating mode of this line, over the pulse band**, and it is measured. The numeric value of Z0 for this
line and band: NOT ESTABLISHED. V1 (section 9) establishes it.

**Two estimators and one one-sided check -- not three estimators.**

| # | Item | What it is | Source |
|---|---|---|---|
| E1 | spectral ratio | V(omega)/I(omega) of the **forward-travelling** part of the incident pulse, per frequency bin | V from `emfit/ports.py:79` `edge_path_voltage` / `emfit/ports.py:114` `probe_voltage`; I from `emfit/ports.py:395` `plate_current` |
| E2 | power-current | Z0 = 2P/\|I\|^2 from the same station's power and current phasors, under the convention pinned below | `emfit/ports.py:1737` `power_current_check`; `z0_power` documented at `emfit/modal.py:570-571`, field declared at `:581` |
| E3 | analytic upper-bound check | the quasi-static strip value (d/w) * eta0 / sqrt(eps_eff) -- **not a measurement and not an independent estimator**; it constrains Z0 from above only | constants below |

E1 rests on what `h` holds. The `plate_current` docstring at `emfit/ports.py:~398-405` states it: `h` holds
magnetic *voltages* `H_y * dy` in amperes, so the sum of the `FY` unknowns bridging the `y` point layers at
one station is already a current, and `V / I` "is then the line impedance in volts per amp". No cell width is
missing and none is applied.

**E2 is defined under exactly one convention, pinned here:** Z0 = 2P / |I|^2 with P = 0.5 Re(V I*) and
`V`, `I` taken as **peak** phasors. `emfit/ports.py:1792-1793` returns `power = np.real(v * np.conj(i))` over
`power / |I|^2` (with `|I|^2` guarded per :1789-1791), i.e. `Re(V I*) / |I|^2`, and its own docstring at :1743
states `P = Re(V conj(I)) / 2 = |I|**2 Re(Z0) / 2`. Under that convention the returned value **is**
`2P / |I|^2 = Re(V / I) = Re(Z0)`; under the other pairing -- RMS phasors, or a peak-power quantity -- the same
expression returns `2 Re(Z0)`, and the mandated E1-vs-E2 5 percent test would fail for a non-physical reason.
What the code does **not** establish is the absolute scale the phasor producer gives `v` and `i`: the
accumulation docstring at :587 says a constant factor cancels in ratios and is left to the caller to normalise,
and that factor cancels between E1 and E2 (below) but not against a `P` obtained anywhere else.

**Synthetic self-test, a precondition of V1.** No field solve: build a synthetic forward-only pair with a known
real Z0 -- simplest is `I = 1` (peak) and `V = Z0 * I` at one bin -- pass it through the same phasor
accumulation the real path uses, and run **both** estimators on it. Acceptance: each returns that Z0 to within
1 percent, and **not** `2*Z0` and **not** `Z0/2`, at two common scale factors (1 and 2) so the check is
scale-invariant. A factor-of-two failure here is a **convention bug, never a physics result**, and neither
estimator touches real data until the self-test passes. E2 does not assume `V = Z0 I`; it tests it.

**The shared blind spot: E1 and E2 are not independent.** Put unknown calibration gains xi on the voltage
series and eta on the current series -- a wrong edgelength, a missing cell width, a mis-counted port
cross-section. Then

```
E1 = (xi V) / (eta I)        = (xi/eta) * Z0_true
E2 = 2 (xi eta P) / |eta I|^2 = (xi/eta) * Z0_true
```

The **same factor `xi/eta` multiplies both**, so E1 = E2 for *any* gain pair, including a wrong one. The
agreement test therefore verifies that the decomposition is internally consistent; it cannot see a common
scale error, and a common scale error is exactly what a mis-counted port cross-section produces. **E1 ~ E2
within 5 percent is necessary and not sufficient**, and the report must say so rather than presenting the
agreement as a validation of the absolute value. E3 is what checks the scale from outside that pair, and,
as the next paragraph states, it checks it from one side only.

**E3 is an analytic upper-bound check, not an independent estimator.** It is the quasi-static strip value,
from the geometry as the driver defines it and
the effective permittivity already gated for this cross-section:

```
E3 = (d / w) * eta0 / sqrt(eps_eff)
   = (1.6e-3 / 3.2e-3) * 376.730313668 / sqrt(3.425216)
   = 0.5 * 376.730313668 / 1.8507337
   = 101.78 ohm
```

The inputs: d = 1.6e-3 m substrate thickness and w = 3.2e-3 m strip width, so d/w = 0.5 exactly, from the
driver's own constants -- `tools/host/pulse-reflection/run_pulse.py:48` sets `N_PML, N_SUB, N_STRIP = 6, 6,
12` at `CELL = 2.6666666666666667e-04` (:45), i.e. six cells of substrate under twelve cells of strip; the
default cross-section agrees, `emfit/studies.py:1180,1182` with `MS_H = 1.6e-3` and `MS_W = 3.2e-3`, the
latter commented "w/h = 2". eta0 = 376.730313668 ohm, free space. eps_eff = 3.425216, the value carried as a
pre-declared gate target in `solves/20261127T105119Z-eigen2d-a6_s6-repro/MANIFEST.json`; its provenance is
that manifest and nothing stronger -- the field arrays it was reduced from are not in the solution
directory, and `emfit/eigen.py:161-165` warns that the eigensolver ignores `sigma` and returns the lossless
spectrum; the arrays behind the reduction are not retained, so eps_eff is taken at face value or not at
all.

Three things follow, and all three belong in the report. E3 **ignores fringing**, and fringing adds
capacitance per unit length, so fringing **lowers** the measured Z0: E3 bounds this line's impedance from
**above only**, and how far above at this w/h is NOT ESTABLISHED here. A measured Z0 well below E3 is a
fringing offset to be **reported**, not reconciled silently and not used to reject. E3 is about **101.8 ohm,
roughly twice** the 50-ohm placeholder of section 2, which is
consistent with section 2's ruling that the placeholder is not this line's impedance -- it is not evidence
about the measured value. And E3 is **not a measurement and not an independent estimator**: it is not
accurate to 5 percent and is not used to certify one; it is an independent analytic upper-bound check, and
the only errors it can catch are the ones that push `Z0_measured` **up**.

**What E3 does not do.** Because the check is one-sided it does not close the common-mode blind spot above,
and the three together do **not** establish a two-sided uncertainty interval for Z0. If E1 and E2 both
**underestimate** Z0 through a shared field-normalisation error -- the same `xi/eta` moving both, which is
exactly what a mis-counted port cross-section produces -- they agree perfectly with each other and
`Z0_measured` still sits below E3, so the upper-bound check passes and the blind spot survives untouched.
Agreement between E1 and E2 together with a passing upper-bound check is a consistency statement, not a
bounded uncertainty. The tempting repair is to widen E3 into a window by adding a fringing correction to the
parallel-plate formula, and it must not be done: fringing at this w/h has no defensible error bound in this
note, so a fringing-corrected figure would be one more estimate carrying an unquantified offset, not a
mathematical lower bound, and a window built on it would look like an interval while being nothing of the
kind. The direction below E3 therefore stays a reported shortfall rather than a bound; the honest route to a
two-sided statement is a direct measurement of the source reflection (V2b), not a wider analytic window.

**Acceptance.** Two conditions, on the PML-arm forward-only record of V1, both reported per frequency. Write
`Z0_measured` for the mean of E1 and E2 at that frequency.

1. **E1 vs E2**: agree within **5 percent across the pulse band**, **two-sided**. That pair is genuinely
   comparable -- one series pair, one normalisation -- so a difference in either direction is a defect. If
   they do not agree, the mode is not quasi-TEM in the sense this termination requires, and the decision
   escalates rather than proceeding on either number alone.
2. **E3 vs `Z0_measured`, one-sided**: `Z0_measured <= E3 * (1 + 0.02)`. The tolerance is **2 percent, for
   estimator slack only** -- numerical noise and fit bias -- and **not** an allowance for fringing. An anchor
   derived by deliberately omitting a known physical effect can only bound the answer from one side, so a
   one-sided gate is the correct form here: nothing physical pushes `Z0_measured` above E3, while a genuine
   measurement can sit far below it and still be right. A `Z0_measured` more than 2 percent **above** E3 stops
   the run: that is the scale error the E1/E2 agreement cannot detect (the blind spot above). Passing this gate
   says the scale is not too **high** and nothing more: it does not close the blind spot, and it does not
   turn the E1/E2 agreement into a two-sided interval (the paragraph above). The shortfall of
   `Z0_measured` **below** E3 is part of E3's modelling uncertainty -- reported per frequency, with the fringing
   offset as its inferred cause -- and it never rejects.

The report carries **Z0(f) across the band**, a **single value** for use as R_src (the band-weighted fit at
the end of this section), the **uncertainty** on that single value, and the **estimator spread** -- the E1-E2
difference -- as a number of its own. A single value without the spread is not an acceptable report; it would
hide exactly the disagreement the two measurements exist to expose.

**How a forward-only record is obtained.** The PEC arm cannot supply one: it carries a standing wave, and
standing-wave V divided by standing-wave I is not Z0. The PML arm can: the far end absorbs, so every station
sees a forward-only wave for the whole 3200-step record. So the calibration is done in the **PML arm
geometry**, with the **LEGACY source** first, so that Z0 is measured before anything is terminated. The
ordering matters; terminating first would make the measurement circular.

**The calibration needs a recorder extension.** E1 and E2 need port current and port voltage at the
same steps at the four stations. The current capture does not do that: it stores `rec` of shape (3200, 4),
voltages only. So a small recorder extension is required: an `i` series of shape (3200, 4) alongside `rec`,
at the same stations and step numbering. This is work, listed in section 10, not an assumption. V1 cannot
run until it exists.

**If Z0 is frequency dependent**, R_src minimises the band-weighted |Gamma(omega)|^2 over the pulse band,

```
R_src = argmin_R  integral_band W(omega) |(Z0(omega) - R) / (Z0(omega) + R)|^2 domega
```

and the residual is reported **per frequency**, not just at f_pulse. One number at f_pulse would hide
exactly the failure mode section 3 warns about.

## 6. How the source-plane reflection will be measured

**Two quantities, and only one of them is the acceptance.** Section 1 renamed the measured ratio and
section 9 uses it, so the distinction is fixed here rather than left to the reader:

```
q_echo(station) := |a_2| / |a_1|      from the arrival decomposition of the PEC arm record
Gamma_src       := the reflection the terminated source presents -- what the acceptance is about
```

Section 1 established the relation, and it is the whole reason the two are not interchangeable:

```
q_echo = |Gamma_src| * |Lambda|,   |Lambda| <= 1
q_echo <= |Gamma_src|
```

So, in the order the argument runs:

* **`q_echo <= 0.05` is supporting evidence.** It cannot establish `|Gamma_src| <= 0.05`; by the line above
  it is a lower bound on the reflection, and a lower bound under a target is not the target met. Section 9
  does not use it that way: V2 puts a floor under what any configuration must beat, and V2b carries the
  acceptance.
* **`|Gamma_src| <= 0.05` is established only in the PML-terminated geometry (V2b).** There is no far-end
  reflector to contribute a `|Lambda|` of its own, so the returning packet is the source reflection and
  nothing else.

**The degeneracy, stated honestly.** Extra round-trip loss and the reflection itself both shrink the second
echo, and `|Lambda| <= 1` is exactly the loss between the two arrivals. **The two are not separable from a
single ratio.** A claim of the form "`q_echo` is 0.05, therefore `Gamma_src` is 0.05" is wrong by whatever
the travel loss contributes, and wrong in the optimistic direction. Three mitigations, all of which go into
the report:

* **(a) Bound the travel loss** from the incident packet's own decay between stations.
  Section 1 gives 0.939 between cell 18 and cell 200, an upper bound on the mid-line loss per 182 cells
  because the measured decay is mostly near-field.
* **(b) Report the ratio at more than one station** and require consistency. A genuine
  Gamma_src gives the same ratio everywhere: the geometry of the extra round trip differs, the reflection
  coefficient does not. A travel-loss artefact grows with station distance.
* **(c) Before and after is the primary evidence.** Travel loss is unchanged by the
  termination; the reflection collapses and `q_echo` with it. The comparison across the change is therefore
  immune to the degeneracy, and the conclusion should rest on it. The absolute ratio is supporting evidence
  -- a lower bound, per section 1 -- reported with its assumptions; the acceptance itself is V2b's.

**Measuring `Gamma_src` directly: V2b, by reverse illumination.** The degeneracy above exists because in the
PEC arm a returning wave has bounced off two things, and one ratio cannot apportion the loss between them. V2b
removes the second thing, and it removes a second ambiguity with it: the line is illuminated **from the far
side**, so the source is passive -- illuminated, not launching -- while the reflection is formed, and the record
contains the terminated port's answer rather than something the port was in the middle of saying. In the
forward geometry the source drives while the wave returns, and the returning packet has already paid the line
twice before it is measured.

The estimator is a ratio of two waves crossing one plane. Write `b_0` for the packet launched at the far end,
`A_in = b_0 * G(L)` for its arrival at the port plane, with `L` the launch-to-port separation in cells and `G`
the one-way factor of the recurrence in section 1, and `A_out = A_in * Gamma_src` for the packet leaving the
port plane toward the stations. Then

```
Gamma_src = A_out / A_in
```

and both amplitudes are read on the same probes, at the same planes, in the same record, separated in time by
the round trip to the port. No fitted propagation factor is divided out, because the division is taken at one
plane: the propagation is the same on either side of it. Compare the forward version in section 9, which
divides an amplitude measured at a station by an incident amplitude measured 182 cells away and then divides
again by a `P(station)` fitted from the incident packet's own decay -- a denominator carrying the launch's
near-field decay as well as its propagation.

**Probe planes.** Two suffice and three are useful. `A_in` is read at the plane nearer the launch, where the
inbound packet is largest; `A_out` at the plane nearer the port, where the outbound packet has travelled
least; both are then referred to the port plane with the one-way factor, which is what makes the ratio a
reflection coefficient rather than a transmission. A third plane over-determines the pair, and it is the one
that tests the assumption underneath: if the outbound packet is a single travelling wave, the third plane
agrees after de-propagation, and if it is not, it does not. No plane "at the port" exists to be used -- the
port plane is cell 7 (`IX_PORT`, `tools/host/pulse-reflection/run_pulse.py:49`) -- so the reflection is
referred to it arithmetically, by the plane shift the microstrip path already performs in `deembed_reflection`
(`emfit/studies.py:4517-4519`), whose magnitude is invariant under that shift (`:4521-4523`) -- a phase-only
shift of unit modulus, which is exactly the operation the tolerance block below separates from a magnitude
referral.

**Which stations are paired, and what the check is.** The planes above fix where the amplitudes are read; the
referral check fixes which of them may be compared, and that ordering is recorded here before the check runs.
The primary pairs are **60-120 and 120-200**. **18-60 is included only if the first-return extraction at cell
18 can be demonstrated stable** despite the unresolved overlapping-return problem that section 10 records for
that station -- the degenerate two-lobe fit, and the ~39-step spacing that no artefact stores -- so 18-60 is
conditional on a demonstration that does not exist, and it is dropped rather than assumed if that
demonstration is not made. Each pair is reported with its four quantities **separately**: magnitude referral,
phase referral, propagation correction and residual. No combined figure stands in for the four, and the
method is **not tuned until the stations agree** -- a referral adjusted after the disagreement has been seen
is a fit to the answer, which the **freeze rule** below forbids.

**Status of that check: a retrospective diagnostic.** It runs on records that already exist. It is not a
preregistered validation result and not a PML result. A pass supports the **referral architecture** -- that the
probe pairs can be referred consistently, which is the tolerance question the block below sets out -- and it
does not validate the new source termination, does not speak for the absorbing boundary, and does not remove
the need for the direct V2b measurement. The method itself is frozen in a separate protocol document and is
not specified here; what is fixed here is the pair ordering, the four reported quantities and this status.

**Near-field caveat.** The port end has structure at the scale of the substrate: the strip's metal starts at
the port plane (`emfit/studies.py:3184`) and behind it is only the back absorber (`:2839-2840`). A probe closer
than a few substrate heights reads the fringing field together with the guided wave, and the closest station
this note uses, cell 18, is 11 cells from the port plane -- 11 * 1.7628 = 19.4 steps of travel -- inside the
region where section 1 already reports the incident packet decaying mostly by near field. V2b therefore takes
its amplitudes from the far stations and refers them inward; it makes no claim about a measurement taken
inside the port's own near field.

**A floor this geometry cannot go below.** The far end is an absorber, not a sink. The docstring that says the
matched layer returns only its own residual reflection gives that residual as the 0.0075 reported by
`abs(gamma)` (`emfit/studies.py:2846-2851`), which is 15 percent of the 0.05 acceptance (0.0075 / 0.05) and
floors both geometries: a port reflection at the acceptance level is only 6.7 times the absorber's own return
(0.05 / 0.0075), so the two have to be separated in time rather than assumed apart.

**Feasibility: a code change, not a run.** Nothing in the solver prevents illuminating the line from the far
end; a soft current is a soft current wherever it is written. What prevents it is the shape of the interface:
`microstrip_wave` (`emfit/studies.py:2709`) takes no argument for where the port is. The port plane is a local,
`ix_port = n_pml + n_ref` (`:3158`); the strip's metal is built from it (`:3184`, `:3187`), the port object and
its edges from it (`:3432-3435`), and the stations are clipped above it (`:3386`). A launch at the far end is
therefore a change to that builder and a change to which column the drive is written on -- work in the shared
port layer where section 8 puts the termination, not in the time loop. Neither the launch move nor the
termination exists today: no symbol `R_src` or `port_impl` appears anywhere in `emfit/`, `src/` or `tools/`.

**Freeze rule.** The estimator, the probe planes, the station set, both conditions below and the resolution
multiplier are fixed by this text before any reverse-geometry run exists, and the note's revision log records
the text they were fixed in. Any later change to them is a new test under a new name, not a re-analysis of
this one -- including a change that makes the answer pass.

Two conditions follow, and the second is what makes the number usable:

* **Station-to-station consistency.** Once both amplitudes are referred to the port plane, a fixed reflection
  gives the same `Gamma_src` at every station pair. A spread that grows with distance means the referral
  factor is not resolved, and the numbers are then not a reflection measurement whatever their size.
* **Resolution.** `Gamma_src` must clear 5x that run's measured background (the protocol in section 9). Below
  that the outcome is **Upper-bounded** or **Unresolved** in the sense of the four states below, never a pass.

**The tolerance the agreement condition needs is NOT ESTABLISHED.** The station-to-station condition above is a
precondition on reporting any `Gamma_src`, not a diagnostic read afterwards, so the agreement it demands has to
be a number in writing before the reverse-geometry run: it falls under the **freeze rule** above, which fixes
both conditions and the probe planes -- and a condition without its tolerance is not fixed. No such number
exists today, and the one scale available cannot supply one. `BETA_CW` = 123.0633 rad/m is **0.7548 percent**
above the vacuum-c beta (`omega / c` = 122.14137), cause UNATTRIBUTED (section 1), and that is the only scale on
the systematic that attaches to every distance converted with `spc()`. It cannot set a **magnitude** tolerance, and the reason is a separation this paragraph had not made: a
**phase** referral and a **magnitude** referral are different operations on different quantities, and only
the first of them is justified here.

For a uniform line with propagation constant `gamma = alpha + j * beta`, a probe a distance `L - x` from a
reflecting plane measures a reflection magnitude

```
|Gamma(x)| = |Gamma_ref| * exp(-2 * alpha * (L - x))
```

because the reflected wave travels probe-to-wall-and-back, so it carries the propagation loss twice, while
the phase part of `gamma` leaves the modulus alone. Here `L - x` is the probe-to-reflector distance -- this
section's `d` when the reflector is the port plane -- so the form above and section 1's `|G(2 * d)|` with
`|G| <= 1` are one statement, not two: section 1 already squares the 0.939 one-way decay "for the return
trip" on the same grounds. What is new is the consequence drawn from it. The **phase** correction to a
referral depends on `beta`; the **magnitude** correction depends on `alpha`; and a tolerance argued for one
says nothing about the other.

The referral this note performs is **phase only, of unit modulus**, `exp(-i * beta * d)`, and a unit-modulus
operation **cannot establish a magnitude tolerance at all** -- not a loose one, not a conservative one, none.
That, and not any supposed insensitivity of `|Gamma_src|` to `beta`, is the real reason the earlier attempt to
read a magnitude tolerance off the 0.7548 percent was invalid: it was reading a magnitude tolerance off a
phase factor. The `beta` scale bounds a phase, the phase is not what the two referrals are being compared on,
and a common modulus-1 factor **cancels** in `A_out / A_in` whatever its phase, so under the
single-travelling-wave assumption the check itself tests a beta error genuinely **cannot** move `|Gamma_src|`.
That last clause is a property of the unit-modulus referral, not a property of reflection magnitudes, and it
is not a licence to argue about them.

A **magnitude** referral is the second operation and it needs a different quantity: a propagation model with a
justified `alpha`, not a justified `beta`. This project does not have one. Section 10 records the
travelling-wave loss between stations as **NOT ESTABLISHED** and degenerate with `q_echo`, and the only figure
available for it, section 1's 0.939 between cells 18 and 200, is an upper bound contaminated by near-field
decay rather than a measured attenuation constant. So the magnitude referral is unjustified for a reason
**distinct** from the beta argument -- not that its scale is imprecise, but that the quantity it needs does
not exist here -- and the two are carried as separate findings. A sound phase referral says nothing about
whether a magnitude may be referred; a magnitude referral that is unavailable does not make the phase
referral unsound.

The verdict is unchanged, and in one respect it is stronger than this paragraph claimed before. `Gamma_src` is
a magnitude, so the number V2b would report sits on the wrong side of the split: every referral available
today is unit-modulus, the magnitude correction it also needs is not available, and a sound phase referral is
therefore no evidence at all that the magnitude may be referred. The station-to-station condition above is a
condition on the referred **magnitude**, so the machinery that exists cannot discharge the check it demands.
The estimator's division at one plane does not close this. Taking `A_out / A_in` at a single plane removes the
propagation from the ratio as measured there; referring that ratio to the port plane is the separate step that
needs `alpha`, and it is a round-trip referral, `exp(-2 * alpha * d)`, because the two packets travel the same
distance in opposite directions. What would break the cancellation with `beta` is a referred packet that is
not a single travelling wave -- evanescent content, or a mixture at the cell-18 plane, which the near-field
caveat above already refuses to vouch for -- and the second-wave amplitude there is **unmeasured**, so the
size of that effect is set by an unmeasured near field and not by the 0.7548 percent.

Three measurements would establish the tolerance, in the order they would be done: (1) a **known reflection
referred through both probe pairs** -- reverse-illuminate a **PEC wall at the far end**, a return of `|Gamma|` =
1 by construction, and refer it through the pairs V2b will use, (60, 120) and (120, 200), taking (18, 60) only under the cell-18
condition set out below the probe planes, the tolerance being that measured disagreement with a margin stated
before the run; the **synthetic-injection test of section 9 does not
establish it on its own**, because it writes a known return into the record at the station, **downstream of the
probe planes**, so it tests the estimator and not the referral; (2) a **beta established rather than scaled**
over the referral distances, from the third probe plane or a dispersion fit, replacing the 0.7548 percent scale
with a measured number; (3) a **measured near field at cell 18**, or the explicit decision to drop cell 18 from
the referral comparison, which is what the caveat above already points at.

Until one of those establishes it, **V2b's outcome is capped at every station**, and it has to be reported in
the right one of four states. A **quantified** upper bound is a legitimate terminal outcome; an unquantified
one is not a physical result, and reporting the second as the first is how an unresolved run gets read as a
pass. The four states, with what each means and what may be quoted for it:

| State | What it means | What the report quotes |
|---|---|---|
| **Measured** | a reflection value with a justified uncertainty | `Gamma_src = <value> +- <u>`, per station |
| **Upper-bounded** | a finite upper limit with a justified uncertainty | `\|Gamma_src\| < X`, with `X` and the uncertainty on `X` |
| **Unresolved** | no defensible value and no finite bound can be established | the reason, in the strings below |
| **Failed** | a measured value violates the acceptance criterion | `Gamma_src = <value>`, recorded as a failure |

**Upper-bounded is available only when the bound is quantified**, and quantified means it accounts for all
four things that stand between the record and the physical reflection: that run's measurement resolution, the
referral uncertainty, the instrument's calibration error, and the relevant noise floor. A bound built on three
of those is not a bound. **Where the referral uncertainty is unknown, even a below-threshold signal cannot be
converted into a numerical bound on the physical reflection**, and the honest report is the string `source
reflection not quantified -- instrument calibration insufficient to establish a defensible upper bound`. That
is where this note stands today, because the referral uncertainty is what the tolerance block above reports as
NOT ESTABLISHED. Each station is then reported as `not resolved: r < X -- referral-pair agreement not
established`, in which `X` is the run's resolution limit and is **not** offered as a bound on `|Gamma_src|`.

**Unresolved does not pass the port-validation gate.** It is a legitimate terminal outcome for one validation
attempt -- the attempt asked a question, and the answer was that the instrument could not reach it -- and it is
not a placeholder to be filled in by a later re-reading of the same records. It is nevertheless never reported
as a successful matching result, never as an upper bound, and never as a `|Gamma_src|` carrying a number. This
is not a caveat attached to a number; it is the outcome the run can produce.

**Target.** |Gamma_src| <= **0.05**: the first return contaminated by less than 5 percent of its own
amplitude. The scale to compare against is 0.25, the half-spread of the four |Gamma| of section 1 that made
the control fail; a residual at 0.05 is a fifth of that. The two margins by which the control actually failed
are not that scale and are not what the target is argued against: cell 18 sits 0.0072 **above** the upper edge
and cell 60 0.047 **below** the lower one, opposite directions and different amounts, so 0.05 is neither
inside either margin nor a tolerance read off them. That is the argument for the number and the only one
offered: the target is set by what the existing pass criterion needs, not by what the discretisation might
achieve.

**What this is and is not.** This is the independent measurement the theory engineer asked for: a number for
the source-plane reflection taken from the field record, not from the source's own book-keeping. It is
reported as an **inferred ratio with its assumptions**, not as an energy fraction. Not |Gamma|^2, not
absorbed power, not return loss in dB.

## 7. What changes for the experiment (declared deviations)

| # | Deviation | Status |
|---|---|---|
| 1 | The source boundary-value problem changes, so results are **not interchangeable** with legacy soft-source artefacts. | Declared; every terminated result carries `port_impl = 2` (section 8). |
| 2 | The launched amplitude halves, the source now driving into R_src in parallel with the line. | Declared, accepted. V3 checks the shape. |
| 3 | The pulse **should** be spectrally unchanged: a linear resistive element does not alter the source waveform. | To be **verified, not assumed**. V3. |
| 4 | Both arms use the identical new source and termination. | Requirement; asymmetry would make V6 meaningless. |
| 5 | Stations stay {18, 60, 120, 200}; pass criterion stays \|Gamma\| in [0.80, 1.25] with sign -1 at 3 of 4. | The bar is **not** lowered and the station set is **not** narrowed. |
| 6 | The previous control remains FAILED and its numbers are not re-used. | Its records stand as evidence for section 1; its verdict is not revisited. |

Point 5 is the one to check first. A source change accompanied by a wider window or a smaller station set
would prove nothing. Window, sign requirement and station set are unchanged from the failed control.

## 8. Opt-in API and versioning

| Version | Behaviour |
|---|---|
| `v1` | legacy soft current, no termination. Bit-identical to today. **Default.** |
| `v2` | soft current plus explicit matched source termination, R_src from section 5. |

`v1` stays the default. Legacy paths are not silently migrated to `v2`, and no existing capture changes
meaning because this capability exists.

Every capture npz and every result json must record the port implementation version that produced it. The
npz already carries `arm, walls, nsteps, n_pml, n_strip, nx, ny, nz, dt, f_pulse, cells`; two fields are
added:

| Field | Meaning |
|---|---|
| `port_impl` | 1 or 2 |
| `R_src` | termination resistance in ohms; absent or NaN for `v1` |

A result that cannot say which port implementation produced it is not admissible evidence for anything in
section 9.

The capability lives in the **shared port layer**, not in the pulse driver: the termination is a property of
the port, not of one excitation, and that placement is what lets the CW family adopt it later without a
second implementation. No production driver and no CW driver is changed in this step. The pulse driver gains
the opt-in path; everything else stays on `v1`.

## 9. Verification plan

Six precondition tests, their PML-terminated companion V2b, a background and resolution protocol, and one
acceptance gate G1. Each precondition states what it measures, the acceptance threshold, and the raw record
retained. **V1..V6 are preconditions: passing them licenses no claim about the termination.** The reflection
acceptance is V2b's; the gate the outcome hangs from is G1. All raw 3200-step records are retained, and first
and subsequent arrivals are reported **separately** in the result json, never merged into one number.

**What the next milestone is, and what it is not.** The next engineering milestone this note is aimed at is
**validated port and wave-measurement instrumentation**: a measurement chain that can record, separate and
refer the packets the tests below need, ready to support a controlled reflection experiment on the present
uniform line. It is **not** PML validation and must not be reported as one. Passing the instrumentation work
says the instrument works; it says nothing about the absorbing boundary. A defensible PML claim stays gated
behind two things, the new measurement chain existing and a new PEC control passing through it, and the
control that exists today remains **FAILED** -- unchanged by anything in this section, with no re-reading of
its existing records able to repair it. The smallest chain that works comes first: the operations V1 and V2b
need, on the uniform-line case this note already has, in the order section 6 fixes them, before any broader
instrumentation framework is proposed. A framework built ahead of a working chain has nothing to measure and
no way to be wrong.

**V1 -- Z0 calibration.** Measures the modal characteristic impedance over the pulse band with the estimators
of section 5: E1 (spectral ratio) and E2 (power-current) as the two measurements, and E3 as an independent
analytic **upper-bound check** rather than a third estimator, in the PML-arm geometry with the legacy source. Acceptance: **E1 vs E2 within 5 percent
across the band (two-sided)**, and **`Z0_measured <= E3 * 1.02` (one-sided, 2 percent estimator slack)** --
E3 is a parallel-plate value with fringing omitted, so it bounds from above only and a shortfall below it is
reported, not rejected. The section 5 E2 convention and its synthetic self-test are preconditions: a
factor-of-two failure in that self-test is a convention bug, not a V1 result. If E1 and E2 disagree the mode is
not quasi-TEM in the sense this termination requires; if `Z0_measured` exceeds E3 by more than the 2 percent
slack the scale is too high, in the one way E1/E2 agreement cannot see (section 5's shared blind spot); and
passing that check settles nothing in the other direction, because E1 and E2 both underestimating Z0 through a
shared normalisation would agree with each other and still sit below E3. V1 therefore delivers a one-sided
statement about scale, not a two-sided uncertainty interval for Z0. Either
failure stops the run and escalates; it does not proceed on either number. Retained: the extended (3200, 4)
voltage **and** current series at the four stations, per-frequency Z0 from E1 and from E2, their per-frequency
difference, and the position of `Z0_measured` relative to E3, above and below reported separately.

**V2 -- Echo-train suppression.** Measures the arrival decomposition of the PEC arm with the termination on,
at cells 60, 120 and 200, reporting |a_2|/|a_1| per station and per arrival pair. Acceptance: |a_2|/|a_1| <=
**0.05** at all three stations, **and** the whole echo series decays, not just the first pair; a record
whose third arrival exceeds its second is a failure even if the 2:1 ratio passed. Retained: the full
3200-step matched-filter record per station and the fitted amplitude of every arrival, reported separately.

**The ratio V2 reports is `q_echo`, not `Gamma_src`** (section 6): it is a lower bound on the reflection, so
V2 passing is **necessary and not sufficient**, and V2b is the test that measures the reflection itself.

**V2b -- Source reflection by reverse illumination, PML-terminated far end.** The line is illuminated from the
far end and the terminated source is passive, in the PML arm with **no reflector at the far end**, so the only
packet leaving the port plane is the port's own reflection and no fitted propagation factor is divided out
(section 6):

```
Gamma_src = A_out / A_in
```

with `A_in` and `A_out` the inbound and outbound packets read at the probe planes and both referred to the port
plane. Acceptance: `|Gamma_src| <= **0.05**` at cells **60, 120 and 200**; cell 18 is reported under V5 rather
than folded in here. The geometry is not built: it needs the drive written at the far end, which is port-layer
work (section 6, feasibility), so V2b is specified here and cannot run until that exists.

Two reporting requirements, either of which can turn the acceptance into an upper bound or an unresolved
outcome:

* **Station-to-station spread**, as a number of its own. A spread that grows with station distance means the
  referral to the port plane is not resolved, and the three values are then not three measurements of one
  reflection.
* **Resolution.** The value is a measurement only if `Gamma_src` is at least **5x that run's measured
  background** (protocol below). Otherwise the outcome is **Upper-bounded**, `r < X` with `X` the 5x
  background, and that only where the referral uncertainty is established; while it is not, the outcome is
  **Unresolved** (the four states of section 6). In neither case is **a pass or fail recorded**, and an
  unresolved outcome is not a pass.

Retained: the full 3200-step PML-arm records at all four stations, the fitted `A_in` and `A_out` per station
with the probe planes they were read at, `Gamma_src` with `u_est` per station, the background in absolute units
and relative to `A_in`, and the derived resolution limit.

**V3 -- The launched pulse is unchanged in shape and spectrum.** Measures, against the legacy incident
packet: (i) the terminated incident packet up to a single scale factor, fitted by least squares; (ii) the
FFT of the incident packet. Acceptance: least-squares residual <= **5 percent** of the packet peak; FFT
agreement within **2 percent** in band from f_pulse/2 to 2*f_pulse. Retained: both incident packets, the
fitted scale factor, the residual series, and both FFTs on the common band.

**V4 -- The terminated PML arm still absorbs.** Measures any return above the noise in the terminated PML
arm. Acceptance: nothing above **that run's own derived resolution limit** -- the rule is `r <= u_est/3`, with
`u_est` from the synthetic-injection test of the background protocol below, and anything that does not clear
it is reported as an upper bound rather than as a pass. The run's **measured background** is reported with the
result, in absolute units and relative to `A_inc`. The legacy 1.3e-4 is not the bar here and is not quoted as
one: it is a v1 figure, from a launch that no longer exists (section 1). **If it fails, the run stops.**
Retained: the full PML-arm record at all four stations, that run's measured background, `u_est`, and the
derived limit.

**V5 -- Cell 18 specifically.** Measures whether cell 18's first return is resolvable from any residual
echo, using the stability of its fitted amplitude as the discriminator; the fit is run once with one packet
and once with two. Acceptance: the fitted amplitude a_1 stable to within **2 percent** between the two fits.
Retained: cell 18's full record, both fits, both a_1 values.

**V6 -- A_inc is identical between the two arms.** Measures the incident packet peak-to-peak amplitude in
the PEC arm and in the PML arm, same source, same termination. Acceptance: identical; a difference is an
implementation defect in the source, not a property of the line, and it destroys the comparability section 7
requires. Retained: both full records and the quoted A_inc_pp from each.

### Background and resolution protocol

A reflection ratio is reportable only against a background measured in the same configuration, on the same
record. Three measurements define that background, and all three are retained:

* **The pre-arrival portion of every station record.** The steps before the incident packet reaches a station
  carry no signal by construction, so their rms is that station's background. Reported in absolute units **and
  relative to `A_inc`**, because the second is the scale the reflection ratio is quoted on.
* **The post-incident tail of the V2b run**, at each station, after the last fitted arrival. That is where a
  residual source reflection would keep ringing, so it is where a background claim has to hold.
* **The synthetic-injection test**, which fixes `u_est`: a packet of known amplitude is put through the same
  recording path and recovered, and `u_est` is the recovered-versus-known discrepancy. The derived resolution
  threshold is **`r <= u_est/3`**.

A ratio is **reportable only at `r >= 5x` that run's measured background.** Below that the outcome is
**Upper-bounded**, `r < X` with `X` the 5x background, where the referral uncertainty is established, and
**Unresolved** where it is not (section 6); no pass or fail is recorded in either case. **The legacy
`1.3e-4` is a v1 figure: it is neither the threshold nor the expectation here**, and it is not substituted for
any of the three measurements above.

### G1 -- Final PEC control acceptance

**G1 is the only thing that licenses a result from these two arms.** V1..V6 are preconditions; V2b measures the
reflection. The criterion is inherited **unchanged and is not renegotiable**: stations {18, 60, 120, 200},
`|Gamma|` inside **[0.80, 1.25]**, sign **-1**, at **3 of the 4** stations satisfying both. It is evaluated
from the first-return estimator

```
|Gamma_first| = |a_1| / A_inc
```

on the **PEC arm**, with both arms sharing an identical source and termination (section 7, point 4); otherwise
the comparison is between two different experiments.

| Station (cell) | A_inc | a_1 | sign(a_1) | \|Gamma_first\| | inside [0.80, 1.25] | sign = -1 | verdict |
|---|---|---|---|---|---|---|---|
| 18 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |
| 60 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |
| 120 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |
| 200 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |

**PASS iff at least 3 of the 4 stations satisfy both conditions.** If G1 fails, `pml_outcome_claimed` stays
**false**, the control stays **FAILED**, and no PML-arm number from that run is quoted as a result. No station,
window, sign or count is renegotiated to make it pass.

**The gate stays conjunctive; the report breaks it down.** Magnitude and sign are not separate gates and
their counts are never added: the same station must satisfy both, and the 3-of-4 majority is counted on
stations that do. The report must nevertheless state the two components separately, because a joint count
alone cannot say why the gate failed. For every G1 evaluation it states, as four separate findings: (i) how
many stations passed the magnitude window; (ii) how many passed the sign requirement; (iii) how many
passed both; and (iv) whether a sign failure is consistent across all stations or confined to some of them.
Item (iv) is not book-keeping. A systematic sign inversion at every station is the signature of a polarity
or reference-convention defect in the instrument, not of a physical defect in the termination, and the two
call for different work -- but it still fails the control, because what the control tests is the measurement
contract, and on a record with an inverted convention that contract has not passed. The sign is **never**
reversed to repair it: not globally, not per station, and not after the results have been seen. A suspected
convention defect is reported as a defect and fixed in the instrument, and the gate is then re-run;
correcting it in the analysis is forbidden, because a sign flipped after the numbers are known is
indistinguishable from a sign chosen to fit them.

| Test | Metric | Threshold | Stops the run? |
|---|---|---|---|
| V1 | E1 vs E2; `Z0_measured` vs E3 | E1 vs E2 within 5 percent in band (two-sided); `Z0_measured <= E3 * 1.02` (one-sided) | yes, escalate |
| V2 | q_echo = \|a_2\|/\|a_1\|, cells 60/120/200 | <= 0.05, series decays | yes |
| V2b | Gamma_src by reverse illumination, PML-terminated far end, probes referred to the port plane | \|Gamma_src\| <= 0.05 and >= 5x background | yes; below 5x background, Upper-bounded or Unresolved (section 6), no pass or fail |
| V3 | incident packet, time and spectrum | 5 percent residual, 2 percent in band | yes |
| V4 | terminated PML return | above the run's derived resolution limit | yes; below the resolution limit, an upper bound (state per section 6) and no pass or fail |
| V5 | cell 18 a_1 stability, 1-packet vs 2-packet fit | 2 percent | yes |
| V6 | A_inc, PEC arm vs PML arm | identical | yes |
| G1 | \|Gamma_first\| at 18/60/120/200 | inside [0.80, 1.25], sign -1, 3 of 4 | accepts or refuses the result |

### Capability prerequisites

The protocol above assumes six capabilities. None of them is an assumption about the physics; each is a thing
that either exists in the tool today or does not, and a protocol built on a missing one does not fail -- it does
not run.

| Capability | What the protocol assumes it does | State today |
|---|---|---|
| Matched source termination with a defined `R_src` | that the port returns a known fraction of what reaches it | SPECIFIED, NOT BUILT: `v2` is a declared version ("soft current plus explicit matched source termination", section 8), and `R_src` and `port_impl` are npz fields the record must carry (`:599-602`); no symbol `R_src` or `port_impl` exists anywhere in `emfit/`, `src/` or `tools/` |
| Port-current recorder | that V and I are recorded at the same steps, which E1 and E2 need (section 5, `:479-484`) | NOT BUILT: the recorder stores `rec`, shape (nsteps, n_stations), of a summed `E_z` column (`run_pulse.py:1619`, `:1634`); carried as a work item in section 10 |
| Time-domain incident/reflected split | that the two packets crossing a probe plane are separated by direction | PARTLY: what exists is a single-tone cavity standing wave de-embedded to the port plane, `gamma_port` (`emfit/studies.py:4517-4519`), whose magnitude the plane shift cannot change (`:4521-4523`); that is not a time-domain split and cannot separate a reflection from a resistive loss |
| Matched-filter arrival picker with sub-step resolution | that an arrival is timed to better than the 21.1531-step arm signature (section 1) | NOT BUILT: the driver has no picker, only the summed trace above (`run_pulse.py:1619`, `:1634`) |
| Arrival-time/path-length fit | that the discriminator of section 1 can be evaluated at all | NOT BUILT: nothing in the driver or the study path fits a delay against station position; the geometric test of section 1 is arithmetic on two delays done by hand |
| A port position that can be moved to the far end | that V2b can illuminate the line from the far side (section 6) | BLOCKED: `microstrip_wave` (`emfit/studies.py:2709`) takes no argument for where the port is, and `ix_port` is a local at `:3158` |

They are listed so that a protocol built on them cannot be mistaken for one that already runs. The first two
are section 5 and section 8 work items already named; the last four are new, and the third is the one most
easily mistaken for done, because a number called `gamma_port` already exists and answers a different question.

**Each capability needs its own acceptance test, and the test is a test of the physics.** A capability is not
delivered because the code that implements it exists, builds, and returns a number of the right shape: that is
a software result, and none of the six is a software result. Each gets its own acceptance test, stated on the
physical quantity the protocol will actually use, and none of them is the existence of the object that
implements it.

| Capability | Acceptance test (physical) | Statable today? |
|---|---|---|
| Matched source termination with a defined `R_src` | the measured reflection of the terminated port, by V2b, inside the stated bound at 3 stations -- not that `R_src` appears as an npz field | criterion yes, **discharge no** (below) |
| Port-current recorder | V and I at one station return a known Z0 through both E1 and E2 in the section 5 synthetic self-test, and then agree within 5 percent on the line -- not that the array has shape (3200, 4) | yes |
| Time-domain incident/reflected split | a known injected packet is recovered on the correct side of the split, with the other direction's residual below that run's resolution limit -- not that a number called `gamma_port` comes back | yes |
| Matched-filter arrival picker with sub-step resolution | two arrivals a known fraction of a step apart are recovered to better than the 21.1531-step arm signature, and the picked delay reproduces the geometric law of section 1 on measured records -- not that a picker returns a time | yes |
| Arrival-time/path-length fit | the fitted slope against station position resolves the sign that separates a decaying return from a growing loss, on a record whose answer is known in advance -- not that a fit converges | statable; cannot be passed until records exist |
| A port position that can be moved to the far end | a launch written at the far end, with the PEC wall retained there (`|Gamma|` = 1 by construction), returns the magnitude and arrival time the geometry predicts at the stations -- not that the port index is an argument | yes |

**One of these cannot be stated to a verdict today, and the reason is not the code.** The matched
termination's acceptance test is V2b, and V2b's outcome is capped by the tolerance block of section 6: the
criterion is a number in writing, while the referral uncertainty that would make a pass or a bound mean
anything is NOT ESTABLISHED. The test is therefore statable and not dischargeable, and that is the
**Unresolved** state of the four, not the same thing as the capability being unimplemented. The
arrival-time/path-length fit is statable and cannot be passed until there are measured records to run it on,
which is a sequencing constraint rather than an unknown; it is flagged so that a convergence of the fit is
never mistaken for the pass.

## 10. Open items (NOT ESTABLISHED)

| Item | Status | What establishes it |
|---|---|---|
| The numeric value of Z0 for this line and band | NOT ESTABLISHED | V1 run after the section 5 synthetic self-test passes: E1 and E2 agreeing within 5 percent across the band (two-sided), and `Z0_measured` no more than 2 percent above E3 (one-sided). The E3 check is one-sided and cannot make the pair's shared blind spot visible, so passing V1 leaves the two-sided uncertainty of Z0 open (section 5) |
| The cause of the PML arm's cell-200 residual, 4.298473623242897e-04 -- 3.31x the legacy 1.3e-4, 11x its own reported resolution, and of opposite sign to the other three stations | NOT ESTABLISHED | a background measurement for that arm in that configuration (section 9's protocol) and V2b's station-to-station consistency, plus the arrival-time fit of section 1, whose slope sign separates a return that decays with distance from a loss that grows with it |
| The discrete accuracy of an equally-spread shunt conductance as a modal load | NOT ESTABLISHED | V2 and V2b |
| The residual source reflection `Gamma_src` after termination (`q_echo` from V2 is a lower bound only) | NOT ESTABLISHED | V2b, PML-terminated, reported per station with its assumptions (section 6) |
| The travelling-wave loss between stations, currently degenerate with `q_echo` | NOT ESTABLISHED | bound from the incident packet's decay (section 1), plus V2b's station-to-station consistency |
| The background level of a station record, and the resolution limit `r` on a reflection ratio | NOT ESTABLISHED | the background protocol of section 9: the pre-arrival portion of every station record, the post-incident tail of V2b, and the synthetic-injection test for `u_est` |
| Whether the CW family's refused station-impedance fit shares this cause | NOT ESTABLISHED | a later test, explicitly out of scope here |
| The cell-18 second-return spacing, ~39 steps: at that station the first and second returns are unresolved, the figure is a reading rather than a measurement (a two-lobe least-squares fit on the record is degenerate, ~78 steps at residual 0.245, and no artefact stores 39) | NOT ESTABLISHED | a stored two-lobe fit for that record carrying its own residual; no conclusion in this note depends on it. Neither historical spacing is a general blocker for the new protocol; it becomes one only if that protocol uses the exact separation to position a measurement window or to seed a fit, and in that case a deterministic offline two-lobe analysis must be run and stored first, recording its template, its fitting interval, its residual and its fit conditioning -- a condition on that future use, not work owed now. |
| The port current recorder extension | NOT ESTABLISHED, work item | implementing the (3200, 4) current series of section 5 -- scope **V1 only**: E1 and E2 are quotients of V by I at one station, whereas V2b's `Gamma_src = A_out / A_in` is a ratio of two packet amplitudes read off the voltage record the capture already stores, at the probe planes (section 6), so the series is **not** a prerequisite for it |
| The stale `emfit/ports.py:1-31` docstring | NOT ESTABLISHED, documentation defect | correcting the "no resistive edge" premise; no code change, not a blocker |

The first row comes first because everything in section 5 depends on it: until Z0 is measured, R_src has no
value and no other test can run.

The last two rows are not physics but work, listed so they cannot be mistaken for assumptions. The recorder
extension is a prerequisite for V1. The docstring fix is a correction and should be made whatever becomes of
this design.
