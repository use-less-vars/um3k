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
| C | "The two estimators agree within 5 percent" is replaced by three explicit estimators **E1** (spectral ratio), **E2** (power-current) and **E3** (analytic scale anchor), with the **shared blind spot** that makes E1/E2 agreement necessary but not sufficient. | 5, 9, 10 |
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

(the separations are read off the pecref records themselves -- 700 and 418 steps are the two-lobe spacing in `out/pulse_pec_capture.npz` at cells 200 and 120, and ~39 steps is this note's own reading of the unresolved cell-18 pair; the cell-60 matched-filter analysis' 236-step figure appears in the prereg, not here; the cell-18 ~39-step figure is NOT reproducible -- a two-lobe least-squares fit on that station is degenerate (~78 steps, residual 0.245) and no artefact stores 39 -- so it is a soft reading of an unresolved pair, not a measurement)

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
reported resolution** of 3.761321204382642e-05. **It is therefore not noise by the record's own criterion**, and
it does not scale with distance the way a fixed far-end reflection should: propagation across these same 182
cells accounts for at most about 12 percent of spread (section 1's own 0.939 one-way decay, squared for the
return trip), whereas the four span a factor of 6.2, and one fixed reflector returns one sign at every station,
not -1/-1/-1/+1. Whether it is a residual return, a near-field artefact of the last admissible station, or
something else is **NOT ESTABLISHED** in cause.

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

**The echo ratio, and what it is not.**

| Station | first return | second return | q_echo |
|---|---|---|---|
| cell 200 | -0.907 | -0.695 | 0.766 |
| cell 120 | -0.878 | -0.697 | 0.794 |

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

where `Gamma_src` is the source-plane reflection coefficient and `Lambda` collects everything the second pass
pays that the first did not -- propagation over two more line traversals, and any other amplitude-dependent
loss on the return path. Because `|Lambda| <= 1`,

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

**Three estimators: two measurements and one anchor.**

| # | Estimator | What it is | Source |
|---|---|---|---|
| E1 | spectral ratio | V(omega)/I(omega) of the **forward-travelling** part of the incident pulse, per frequency bin | V from `emfit/ports.py:79` `edge_path_voltage` / `emfit/ports.py:114` `probe_voltage`; I from `emfit/ports.py:395` `plate_current` |
| E2 | power-current | Z0 = 2P/\|I\|^2 from the same station's power and current phasors, under the convention pinned below | `emfit/ports.py:1737` `power_current_check`; `z0_power` documented at `emfit/modal.py:570-571`, field declared at `:581` |
| E3 | analytic anchor | the quasi-static strip value (d/w) * eta0 / sqrt(eps_eff) -- **not a measurement** | constants below |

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
agreement as a validation of the absolute value. That is what E3 is for.

**E3 is a scale anchor.** It is the quasi-static strip value, from the geometry as the driver defines it and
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
about the measured value. And E3 is a **scale anchor, not a measurement**: it is not accurate to 5 percent
and is not used to certify one; it is used to catch a wrong scale, which is the one failure E1 and E2 cannot
see.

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
   the run: that is the scale error the E1/E2 agreement cannot detect (the blind spot above). The shortfall of
   `Z0_measured` **below** E3 is part of E3's modelling uncertainty -- reported per frequency, with the fringing
   offset as its inferred cause -- and it never rejects.

The report carries **Z0(f) across the band**, a **single value** for use as R_src (the band-weighted fit at
the end of this section), the **uncertainty** on that single value, and the **estimator spread** -- the E1-E2
difference -- as a number of its own. A single value without the spread is not an acceptable report; it would
hide exactly the disagreement the three estimators exist to expose.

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

**Measuring `Gamma_src` directly: V2b.** The degeneracy disappears when the far end stops reflecting, which is
the PML arm. There the returning packet at a station is the source reflection and nothing else, so the
estimator is

```
r_src(station) := ( |a_echo| / |A_inc| ) / P(station)
```

with `A_inc` the incident amplitude at that station, `a_echo` the fitted returning packet, and `P(station)`
the **measured one-way propagation factor** from the source plane to that station. `P(station)` has to be
divided out: without it a fixed reflection looks station-dependent, because the return traverses the line
twice while the incident packet traverses it once, so the bare ratio carries `P` against `P`.

`P(station)` is measured from the incident packet's own decay between stations -- the same record that gives
section 1's 0.939 -- not assumed. Two conditions follow, and the second is what makes the number usable:

* **Station-to-station consistency.** A fixed reflection gives the same `r_src` at every station once
  `P(station)` is divided out. A spread that grows with distance means `P(station)` is not resolved, and the
  numbers are then not a reflection measurement whatever their size.
* **Resolution.** `r_src` must clear 5x that run's measured background (the protocol in section 9). Below
  that the output is the honest upper bound `not resolved: r < X`, never a pass.

**Target.** |Gamma_src| <= **0.05**: the first return contaminated by less than 5 percent of its own
amplitude. The scale to compare against is 0.25, the half-spread of the four |Gamma| of section 1 that made
the control fail. A residual at 0.05 is a fifth of that, and inside the 0.0072 by which the worst station
missed the window. That is the argument for the number and the only one offered: the target is set by what
the existing pass criterion needs, not by what the discretisation might achieve.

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

**V1 -- Z0 calibration.** Measures the modal characteristic impedance over the pulse band with the three
estimators of section 5: E1 (spectral ratio) and E2 (power-current) as measurements, E3 (analytic anchor) as
the scale check, in the PML-arm geometry with the legacy source. Acceptance: **E1 vs E2 within 5 percent
across the band (two-sided)**, and **`Z0_measured <= E3 * 1.02` (one-sided, 2 percent estimator slack)** --
E3 is a parallel-plate value with fringing omitted, so it bounds from above only and a shortfall below it is
reported, not rejected. The section 5 E2 convention and its synthetic self-test are preconditions: a
factor-of-two failure in that self-test is a convention bug, not a V1 result. If E1 and E2 disagree the mode is
not quasi-TEM in the sense this termination requires; if `Z0_measured` exceeds E3 by more than the 2 percent
slack the scale is wrong in the one way E1/E2 agreement cannot see (section 5's shared blind spot). Either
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

**V2b -- Direct source reflection, PML-terminated far end.** Measures the reflection the terminated source
presents, in the PML arm with **no reflector at the far end**, so the only packet returning to a station is
the source's own. Estimator, per station (section 6):

```
r_src(station) := ( |a_echo| / |A_inc| ) / P(station)
```

with `P(station)` the measured one-way propagation factor to that station divided out. Without it a fixed
reflection looks station-dependent, and would be rejected for the wrong reason. Acceptance: `|Gamma_src| <=
**0.05**` at cells **60, 120 and 200**; cell 18 is reported under V5 rather than folded in here.

Two reporting requirements, either of which can turn the acceptance into an upper bound:

* **Station-to-station spread**, as a number of its own. A spread that grows with station distance means
  `P(station)` is not resolved, and the three values are then not three measurements of one reflection.
* **Resolution.** The value is a measurement only if `r_src` is at least **5x that run's measured
  background** (protocol below). Otherwise the output is the honest upper bound `not resolved: r < X`, with
  `X` the 5x background, and **no pass or fail is recorded** -- an unresolved upper bound is not a pass.

Retained: the full 3200-step PML-arm records at all four stations, the fitted `a_echo` and `A_inc` per station,
`P(station)` with its fit, `r_src` with `u_est` per station, the background in absolute units and relative to
`A_inc`, and the derived resolution limit.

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

A ratio is **reportable only at `r >= 5x` that run's measured background.** Below that the output is the honest
upper bound `not resolved: r < X`, with `X` the 5x background, and no pass or fail is recorded. **The legacy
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

| Test | Metric | Threshold | Stops the run? |
|---|---|---|---|
| V1 | E1 vs E2; `Z0_measured` vs E3 | E1 vs E2 within 5 percent in band (two-sided); `Z0_measured <= E3 * 1.02` (one-sided) | yes, escalate |
| V2 | q_echo = \|a_2\|/\|a_1\|, cells 60/120/200 | <= 0.05, series decays | yes |
| V2b | r_src, PML-terminated, cells 60/120/200 | \|Gamma_src\| <= 0.05 and >= 5x background | yes; below 5x background, an upper bound and no pass or fail |
| V3 | incident packet, time and spectrum | 5 percent residual, 2 percent in band | yes |
| V4 | terminated PML return | above the run's derived resolution limit | yes; below the resolution limit, an upper bound and no pass or fail |
| V5 | cell 18 a_1 stability, 1-packet vs 2-packet fit | 2 percent | yes |
| V6 | A_inc, PEC arm vs PML arm | identical | yes |
| G1 | \|Gamma_first\| at 18/60/120/200 | inside [0.80, 1.25], sign -1, 3 of 4 | accepts or refuses the result |

## 10. Open items (NOT ESTABLISHED)

| Item | Status | What establishes it |
|---|---|---|
| The numeric value of Z0 for this line and band | NOT ESTABLISHED | V1 run after the section 5 synthetic self-test passes: E1 and E2 agreeing within 5 percent across the band (two-sided), and `Z0_measured` no more than 2 percent above E3 (one-sided) |
| The cause of the PML arm's cell-200 residual, 4.298473623242897e-04 -- 3.31x the legacy 1.3e-4, 11x its own reported resolution, and of opposite sign to the other three stations | NOT ESTABLISHED | a background measurement for that arm in that configuration (section 9's protocol) and V2b's station-to-station consistency |
| The discrete accuracy of an equally-spread shunt conductance as a modal load | NOT ESTABLISHED | V2 and V2b |
| The residual source reflection `Gamma_src` after termination (`q_echo` from V2 is a lower bound only) | NOT ESTABLISHED | V2b, PML-terminated, reported per station with its assumptions (section 6) |
| The travelling-wave loss between stations, currently degenerate with `q_echo` | NOT ESTABLISHED | bound from the incident packet's decay (section 1), plus V2b's station-to-station consistency |
| The background level of a station record, and the resolution limit `r` on a reflection ratio | NOT ESTABLISHED | the background protocol of section 9: the pre-arrival portion of every station record, the post-incident tail of V2b, and the synthetic-injection test for `u_est` |
| Whether the CW family's refused station-impedance fit shares this cause | NOT ESTABLISHED | a later test, explicitly out of scope here |
| The cell-18 second-return spacing, ~39 steps: at that station the first and second returns are unresolved, the figure is a reading rather than a measurement (a two-lobe least-squares fit on the record is degenerate, ~78 steps at residual 0.245, and no artefact stores 39) | NOT ESTABLISHED | a stored two-lobe fit for that record carrying its own residual; no conclusion in this note depends on it |
| The port current recorder extension | NOT ESTABLISHED, work item | implementing the (3200, 4) current series of section 5 |
| The stale `emfit/ports.py:1-31` docstring | NOT ESTABLISHED, documentation defect | correcting the "no resistive edge" premise; no code change, not a blocker |

The first row comes first because everything in section 5 depends on it: until Z0 is measured, R_src has no
value and no other test can run.

The last two rows are not physics but work, listed so they cannot be mistaken for assumptions. The recorder
extension is a prerequisite for V1. The docstring fix is a correction and should be made whatever becomes of
this design.
