# Route C model specification v1 — part 1 of 2

**Status of this document.**

- **Specification only.** Sections 1–4 of a model for the Route C estimator. Sections 5–8 are not written
  (see the closing section). Nothing here is implemented, and no estimator of this form exists in the tree.
- **No result is reported.** No solve was run to produce this file, no record was fitted, and no gate —
  C1…C10 or G1 — is evaluated, marked passed, failed or scheduled here.
- **No capability is claimed.** Where a capability is needed and does not exist, it is marked
  **NOT ESTABLISHED** against the register that already records it
  (`docs/design/port_termination_design_note.md:1077-1090` §9, `:1120-1140` §10;
  `docs/analysis/capability_map_v1.md` §2).
- **No bound** on `alpha`, on `Gamma_src`, or on any PML-arm quantity appears in this document, and no PML
  claim of any kind is made in it. `Gamma_src` is referred to only as a symbol whose value is
  NOT ESTABLISHED (`port_termination_design_note.md:1130`).
- **Route C's status is unchanged and is not reviewed here.** Verbatim from
  `docs/prereg/prereg_pulse_reflection_v6.md:597-599`: "**PROPOSED BY THE IMPLEMENTER. NOT YET REVIEWED by
  the theory engineer.**" This document specifies what a Route C estimator would be and what it cannot
  decide. It does not endorse the route, and it does not select it.
- **Uncommitted.** Working-tree file; not staged.

**Provenance convention.** Every number below is one of three kinds, and the kind is stated in place:

| tag | meaning |
|---|---|
| **[DER]** | arithmetic shown in this document, from frozen constants quoted with their source line |
| **[Q]** | quoted from a file, cited `path:line` |
| **[NE]** | NOT ESTABLISHED — no source supplies it, and no value is invented for it |

---

## Notation

| symbol | meaning | units |
|---|---|---|
| `x_s` | station position on the line axis, cell index; `s ∈ {18, 60, 120, 200}` | cell |
| `x_p`, `x_b` | port plane; reflector plane (both on the same axis) | cell |
| `v` | propagation speed used to convert a delay to a distance | cells/step |
| `s` | `v` written the other way up: `CELL / (V_P · DT_FROZEN)` = 1.7627552605 | steps/cell |
| `dt` | `DT_FROZEN`, one solver step | s |
| `n` | step index, `t_n = n · dt` | — |
| `omega0` | `2 pi F_PULSE` | rad/s |
| `omega0 dt` | phase per step, `360 · F_PULSE · dt` = 1.067071823 | deg/step |
| `a+`, `a-` | complex forward / backward travelling-wave amplitude at a plane (v6 §4.2) | declared by norm. |
| `Gamma_loc(x_s)` | `a-(x_s) / a+(x_s)`, the local reflection coefficient at the station | — |
| `Gamma_b` | reflection coefficient of the termination at `x_b` | — |
| `tau_s` | round-trip delay from station `s` to the reflector and back to `s` | steps |
| `p(n)`, `q(n)` | the incident arrival and its quadrature, both real, same station | record units |
| `u~(n)` | `p(n) + j q(n)`, the analytic template | record units |
| `c_s` | complex template scale for station `s`, `c_s = a_s + j b_s` | — |
| `D_s` | the identified complex ratio, Eq. (2.13) | — |
| `kappa` | record-to-volts map, Eq. (2.12) | V per record unit |
| `Z0` | modal impedance of the cross-section | ohm |

Sign and time conventions are those of v6 §5.1 (`prereg_pulse_reflection_v6.md:382-392`): time convention
`exp(+j omega t)`; `+x` is the direction of propagation of `a+`; `gamma = alpha + j beta` with `alpha > 0`
for a decaying wave. A delay `tau` therefore contributes the factor `exp(-j omega tau)`, not
`exp(+j omega tau)`. Eq. (2.3) is the check that this section's algebra agrees with v6's referral algebra.

---

## 1 Statement of the problem

### 1.1 The two questions the model must be able to answer

The estimator is not specified here in the abstract. It is specified against two questions that a record
either answers or does not, and each is written so that a record can falsify it.

- **Q1 (amplitude).** Is the magnitude of the complex ratio of the returning packet to the incident packet
  at station `s` determined by the record to a stated precision, and by how much does that magnitude differ
  from the value the arm's termination implies?
- **Q2 (phase).** Is the complex ratio's phase determined at station `s` to a stated precision, and is the
  phase difference between two stations consistent with a single propagation law between them?

Q1 and Q2 are separate because, as §4 shows, they are answered by the same fit but not to the same
precision — one of them is identified exactly and the other is not, for a single tone. A specification that
answered them as one question would conceal that.

### 1.2 What the existing records contain

Three record families exist. They are not interchangeable, and the model below is written for the first.

| family | what is recorded | shape / units | planes available | what is absent |
|---|---|---|---|---|
| **pulse reflection** (the family this model is for) | one summed `E_z` column per station per step, raw field units, undemodulated, voltage only: `v = pl_ez[js, j_centre, :n_sub].sum(axis=1)` — a sum over the `n_sub` substrate node layers at one `y` row (`tools/host/pulse-reflection/run_pulse.py:1634`, recorder class `:1586-1606`) | `(NSTEPS, 4)` = `(3200, 4)`, four stations (`run_pulse.py:52`, `:56`) | 4 stations, cells 18/60/120/200; 200 is the last admissible cell (`:56`) | no `H`, therefore no current; no `Z0`; nothing frequency-resolved |
| **CW single-tone cavity** | `V` and `I` at one plane, single tone, via the standing-wave de-embedding `gamma_port` (`emfit/studies.py:4517-4519`) | one complex `Gamma` per plane | one reference plane, moved by a de-embedding | not a time-domain split; a reflection and a resistive loss are not separable by it (`port_termination_design_note.md:1087`) |
| **modal, single tone** | `a_e`, `a_h` and hence a forward/backward split at a probe plane (`emfit/modal.py:440-470`) | complex phasors at one frequency | per probe plane | single tone; the split rests on the placed mode's own `h_y = -e_z/eta_eff`, not on a caller's `Z0` (`emfit/modal.py:470` docstring) |

Two facts about the pulse family bound everything that follows. First, the recorder's sum is the discrete
counterpart of a line integral of `E_z` across the strip-to-ground gap, but the integration path is not
stated anywhere in the recorder; v6's convention **C-2** requires it to be (`prereg_pulse_reflection_v6.md`
§4.5, C-2). Second, the four stations are not equally usable today: the cell-18 record carries a second
return whose spacing is unresolved — a two-lobe fit on that record is degenerate, about 78 steps at
residual 0.245, and no artefact stores the ~39-step reading — so the cell-18 second-return spacing is
NOT ESTABLISHED (`port_termination_design_note.md:1133`). Station 18 is therefore a measured outcome at the
present accuracy, not an available measurement point.

### 1.3 Three decompositions already in the tree, and why the model must pick one

The question "does the returning amplitude need `Z0`?" has no answer independent of which decomposition is
used, because the three in existence treat `Z0` differently:

| # | decomposition | where | needs `Z0`? | needs `I`? | needs `beta`? |
|---|---|---|---|---|---|
| a | single-plane `E`/`H` modal split, exact not fitted | `emfit/modal.py:470` | no — uses the placed mode's `eta_eff` | yes (`a_h`) | no (carried by the mode) |
| b | two-plane, voltage-only travelling-wave solution | `emfit/ports.py:676-760` (`travelling_waves`) | no: "the two-probe decomposition does not need an impedance" (`emfit/ports.py:185-188`) | no | yes — `beta d` enters explicitly, and `b - a = 2j sin(beta d)` refuses the degenerate case |
| c | single-plane `V`/`I` with an attributed `Z0` | `prereg_pulse_reflection_v6.md` §4.2 (`:278-294`) | yes, `a± = (V ± Z0 I)/2` in the chosen normalisation | yes, same plane, same instants (L1-A) | no |

Route C on the existing pulse record is **none of these**. It is a fourth: a **time-windowed
waveform-scale decomposition**, which separates the two waves in time rather than in the `V`/`I` plane or
across two planes, and which therefore needs neither `I`, nor `Z0`, nor `beta` (§2.7). Because it is a
fourth, no property of (a), (b) or (c) transfers to it by default — including the factor conventions of
§2.8. This is the reason the model has to name its decomposition rather than say "the usual one".

### 1.4 What Route C is, quoted

> "fit the reflected record as a scaled, delayed copy of the incident record from the same run (or of a
> template built from it) in the complex domain; the scale factor is the complex ratio, the delay a fitted
> parameter with a fitted uncertainty, the residual a goodness of fit — phase, delay and error bar from one
> fit." — `docs/prereg/prereg_pulse_reflection_v6.md:589-593`

The model below is a formal statement of that sentence for the pulse record, with the properties the
sentence asserts tested in §2 and §4 rather than assumed. Two of them are load-bearing and are examined
there: that the delay is "independently interpretable", and that the phase and the delay are consistent.
§4.2 shows that for a single tone they are not independently identified; the consistency is a check against
an external geometric prediction, not an internal one.

### 1.5 Boundary of this half

Sections 1–4 specify the model and establish what it can and cannot determine. They do not specify the
estimator's construction, its validation programme, its uncertainty budget, its acceptance criteria, or its
output contract. Those are sections 5–8.

---

## 2 Model equations

### 2.1 The record as two travelling waves

Over the band in which the line carries one mode, the recorded voltage at station `s` is the sum of a
forward and a backward contribution:

```
V_s(t) = V_s+(t) + V_s-(t)                                                    (2.1)
```

Eq. (2.1) is linearity plus the single-mode assumption; it is the premise of the whole model, not a derived
result. It is exact for the field if one mode is present, and it is the only equation here that is not
algebra on the frozen constants. Its failure mode — a second mode, or a return with a different transverse
profile — is what §2.6's cancellation is conditional on.

### 2.2 Referral between planes

With the termination at `x_b` carrying `Gamma_b`, the backward wave at station `s` is the forward wave that
reached the termination, was reflected, and returned:

```
a-(x_s, t) = Gamma_b · a+(x_s, t - tau_s),        tau_s = 2 (x_b - x_s) / v             (2.2)
```

For a single tone `a+(x_s, t) = A exp(j omega0 t)` — the `exp(+j omega t)` convention of v6 §5.1:

```
Gamma_loc(x_s) = a-(x_s) / a+(x_s) = Gamma_b · exp(-j omega0 tau_s)                       (2.3)
```

**Consistency check against v6.** In (2.3), `exp(-j omega0 tau_s) = exp(-2 j beta (x_b - x_s))` with
`beta = omega0 / v`. v6's forward referral is `Gamma(x_s) = Gamma(x_0) exp(+2 gamma (x_s - x_0))`
(`prereg_pulse_reflection_v6.md:383`); putting `x_0 = x_b` and `gamma = j beta` gives
`exp(2 j beta (x_s - x_b)) = exp(-2 j beta (x_b - x_s))`, identical to (2.3). [DER] The same relation with
`alpha > 0` gives `|Gamma_loc(x_s)| = |Gamma_b| exp(-2 alpha (x_b - x_s))`, the attenuation of the backward
wave on its way back. The value of `alpha` for this line is NOT ESTABLISHED.

### 2.3 The template model

The returning packet at station `s` is modelled as a complex scalar multiple of the incident packet at the
same station, displaced in time:

```
r_s(n) = Re{ c_s · u~(n - tau_s) } + e_s(n)                                              (2.4)
```

`u~` is built from the incident arrival of the *same* run, one-sided spectrum under `exp(+j omega t)`, so
that a delay appears as `exp(-j omega tau)`. Eq. (2.4) asserts three things and no more: (i) the return is
proportional to the incident waveform at the same station, not merely similar to it; (ii) the
proportionality is a single complex number; (iii) the departure from that model is `e_s(n)`, whose
statistics are NOT ESTABLISHED (§3.2). Assertion (i) is the model's substantive physical content: it fails
if the return is dispersed relative to the incident packet, and it fails if the return carries a different
transverse profile. Nothing in the pulse record tests it today.

### 2.4 The quadrature real form

A residual cannot be formed from complex arithmetic on real samples. With `u~ = p + j q`, `c_s = a_s + j b_s`
and `Re{(a + jb)(p + jq)} = a p - b q`:

```
r_s(n) = a_s · p(n - tau_s) - b_s · q(n - tau_s) + e_s(n)                                (2.5)
```

`p` is the incident arrival window; `q` is its quadrature (the same samples shifted 90 deg, obtained from
the one-sided spectrum). Eq. (2.5) is the equation a fit would actually evaluate. Its structure matters for
§4: `a_s` and `b_s` enter **linearly**, `tau_s` enters **nonlinearly** as an argument of `p` and `q`. The
polar form follows by `|c_s| = sqrt(a_s^2 + b_s^2)` and `arg c_s = atan2(b_s, a_s)`:

```
c_s = |c_s| exp(j arg c_s)                                                               (2.6)
```

### 2.5 The delay-geometry relation, and the arm signature

Eq. (2.2)'s delay is affine in the station coordinate:

```
tau_s = 2 (x_b - x_s) / v = 2 s (x_b - x_s) / s_cell ,   d tau / d x_s = -2/v = -2 s      (2.7)
```

The magnitude of the slope is `|d tau / d x_s| = 2 s = 3.525511` steps/cell (quoted as 3.526 at three
decimals in the preregistered arrival-time laws, `port_termination_design_note.md:160-177`). [DER] Its sign
is negative because a station further from the reflector has a shorter round trip. Eq. (2.7) is the only
place a length enters the model, and `v` is the only quantity that converts steps into cells or metres.

**The arm signature.** The two arms differ only in the `xmax` layer (`run_pulse.py:59`): the PML's inner
face is at cell 434 and the PEC face at 440 (`run_pulse.py:44-58`), a separation of 6 cells, so the round
trip differs by 12 cells. [DER]

```
12 cells × s = 12 × 1.7627552605 = 21.153063 steps     (= 21.1531 at 4 d.p.; :180 of the design note)   (2.8)
21.153063 steps × 1.067071823 deg/step = 22.571838 deg                                    [DER]          (2.9)
```

`run_pulse.py:125` states the same offset as "21.153 steps" (3 d.p.); `port_termination_design_note.md:180`
states it as `2 · (440 - 434) · s` = 21.1531 steps (4 d.p.). Both are roundings of (2.8); there is no
discrepancy to report, and the reader should not read the 4th decimal as independent precision.

What (2.8) means structurally: the signature is a **constant** offset in `tau_s`, identical at every
station, so it is a common phase factor in (2.3). It cannot mimic a slope in `x_s`, and it cancels from any
inter-station *difference* of `arg D_s` (§2.7). It does not cancel from an individual conversion of
`arg D_s` into `arg Gamma_loc`, where it is 22.571838 deg — 13.3 × the 1.703 deg `T_beta` of the 60–120
pair (`prereg_pulse_reflection_v6.md:479`). [DER]

### 2.6 The record-to-voltage map, and the constant that is eliminated

Write `V_s(t_n) = kappa · r_s(n)`. Under the assumption that the recorder's sum over `n_sub` node layers is
a left-Riemann approximation to the gap integral with spacing `CELL`:

```
kappa = -1 / CELL   (sign set by the integration path, strip to ground, and the recorder's sign)          (2.10)
```

**`kappa` is NOT ESTABLISHED as a value or as a unit fact about this solver.** The recorder documents no
integration path (`run_pulse.py:1586-1606`, `:1634`), and v6's C-2 requires one to be stated before a
single-plane `E` sample may be called a voltage (`prereg_pulse_reflection_v6.md` §4.5). [NE]

The model does not need it. Because `kappa` is a real scalar, identical for every station and every step, it
multiplies the incident and the returning packet at a station equally and cancels from `c_s`:

```
c_s(kappa r) = c_s(r) ,   |D_s| and arg D_s independent of kappa                          (2.11)
```

The price of the cancellation is exact and must be stated with it: the model then says nothing about the
**absolute** amplitude of either packet, and the cancellation holds only while both packets share one
transverse profile — a different profile has a different `kappa` and (2.11) fails. The single-mode premise
of (2.1) and the `kappa`-cancellation are therefore the same assumption, seen once in the field and once in
the recorder.

### 2.7 The bridging identity, and where `Z0` goes

Define the number the fit identifies:

```
D_s  :=  c_s · exp(-j omega0 tau_s)                                                        (2.12)
```

`D_s` is the complex ratio of the returning phasor to the incident phasor at station `s`, so (2.3) gives the
bridging identity between the model and the three decompositions of §1.3:

```
D_s = Gamma_loc(x_s) = V_s- / V_s+ = a_s- / a_s+     (v6 §4.2 normalisation cancels in the ratio)
                                                                                        (2.13)
```

The last equality uses v6's own invariance statement: `Gamma = a-/a+` is invariant under the normalisation
choice because the `sqrt(Z0)` cancels (`prereg_pulse_reflection_v6.md:290-291`), whereas `|a+|^2` and
anything formed from squared amplitudes are not (`:292-294`). Three consequences, each of which is a
statement about this estimator and not a claim about the line:

- **`Z0` does not appear in (2.13).** It is therefore *not* the case that the returning amplitude "needs
  `Z0`": for Q1 the answer is no, and the sensitivity band `dGamma/dZ0` that v6's **Z0-2**
  (`:335-337`) requires of a Level 1 report is **identically empty** for this estimator. That is a
  degenerate band, not a passing one, and it is conditional on the single-mode / scalar-multiple premise
  of (2.1), (2.4) and (2.11).
- **What `Z0` *is* needed for** is the step from a ratio to a power. Converting `|D_s|^2` into a power
  ratio requires the declared normalisation, because `|a±|^2` and power are not invariant (`:292-294`);
  and `Z0`'s numerical value for this cross-section remains NOT ESTABLISHED
  (`port_termination_design_note.md:1124`).
- **`beta` does not appear in (2.13) either**, but only because `tau_s` stays on the left of (2.12) as a
  symbol. The moment `arg D_s` is converted into `arg Gamma_loc(x_s)` — or `tau_s` in steps into a
  distance — `v`, and hence `beta`, is required, and `beta` is NOT ESTABLISHED for this line
  (`port_termination_design_note.md:185-190`).

### 2.8 Sampling convention, peak vs RMS, factor of two, conjugation

Four convention hazards, each stated as the equation that shows what happens if it is got wrong.

- **Samples, not a peak and not an RMS.** `D_s` is defined on the sampled record; no peak is located and no
  RMS is formed, so no peak/RMS factor of two enters `D_s`. The driver's existing amplitude estimator —
  `A_pp = max - min` over a window, `|Gamma| = A_ref / A_inc` (`run_pulse.py:351-372`) — is a *different*
  estimator on the same record, and Route C inherits none of its window or factor conventions. [Q]
- **The one place a 2 can enter** is a conversion from a squared amplitude to a power, which requires
  `1/(2 Z0)` written explicitly (v6 `:292-294`), and there is no other.
- **Conjugation.** Building `u~` from the wrong side of the spectrum gives `u~*`, hence `c_s*`, hence
  `arg c_s -> -arg c_s` with `|c_s|` unchanged:

```
u~ -> u~*  =>  c_s -> c_s*  =>  |D_s| unchanged , arg D_s negated                        (2.14)
```

  The failure is invisible in magnitude and flips the phase, exactly as C-1's inverted-current symptom
  flips `Gamma` to `1/Gamma` (`prereg_pulse_reflection_v6.md:348-350`). It can only be excluded by a
  known-answer test in which the sign of the delay is known in advance, and such a test does not exist
  today (§4.6).
- **Sign of the delay.** Under `exp(+j omega t)` a positive `tau` is a factor `exp(-j omega tau)`, so a
  later arrival has a more negative phase. Eq. (2.9) inherits that sign: adding the arm signature to the
  PML arm's delay makes its phase *lower* by 22.571838 deg, not higher.

### 2.9 What the model does not fix, in symbols

Each symbol below is used by an equation above and has no value in this repository:

| symbol | used by | status | what would fix it |
|---|---|---|---|
| `v` (equivalently `beta`) | (2.2), (2.3), (2.7), (2.9) | NOT ESTABLISHED (`port_termination_design_note.md:185-190`) | a measured `beta` for this cross-section and band |
| `x_b` | (2.2), (2.7) | NOT ESTABLISHED: the reflector plane must be fitted, not assumed (`:182-185`) | a fit of the plane against measured delays |
| `tau_s` | (2.2), (2.4), (2.12) | NOT ESTABLISHED, per station | `v` and `x_b` jointly, or an independent arrival measurement |
| `kappa` | (2.10) | NOT ESTABLISHED (value and units) | a stated gap integration path in the recorder |
| `alpha` | (2.2), §2.2 | NOT ESTABLISHED, no bound claimed | a two-plane or two-station loss measurement |
| `e_s(n)` statistics | (2.4), (2.5) | NOT ESTABLISHED | the background protocol (`port_termination_design_note.md:1132`) |
| `Gamma_b` | (2.2), (2.3) | the PEC arm's `|Gamma_b| = 1` by construction (§3.5); the PML arm's value NOT ESTABLISHED | a terminated run, which does not exist |
| `Gamma_src` | §4.7 | NOT ESTABLISHED (`port_termination_design_note.md:1130`) — no value, no bound, quoted here as a symbol only | V2b by reverse illumination, which is BLOCKED (`:1090`) |

---

## 3 Parameter set: fixed versus free

### 3.1 Fixed by the frozen configuration

These enter the model as constants. None is fitted and none is at the model's disposal.

| quantity | value | source | role |
|---|---|---|---|
| `CELL` | 2.6666666666666667e-4 m | `run_pulse.py:44-58` | `s`, `x_s` in metres |
| `DT_FROZEN` | 5.084199652082656e-13 s | `run_pulse.py:44-58` | step index to time |
| `F_PULSE` | 5.83e9 Hz | `run_pulse.py:53` | `omega0` |
| `NSTEPS` | 3200 | `run_pulse.py:52` | record length |
| `STATIONS` | (18, 60, 120, 200) cells | `run_pulse.py:56` | the four `x_s`; 200 is the last admissible |
| `N_SUB` | 6 | `run_pulse.py:44-58` | the recorder's layer count, §2.6 |
| `N_PML`, `PML_FACE_CELL`, `PEC_FACE_CELL` | 6, 434, 440 | `run_pulse.py:44-58` | the arm signature (2.8) |
| `IX_PORT` | 7 | `run_pulse.py:44-58` | port plane `x_p` |
| `s` | 1.7627552605 steps/cell [DER] | `CELL/(V_P·DT_FROZEN)`; `spc()` at `run_pulse.py:68-70`; quoted 1.7627553 at `port_termination_design_note.md:110` | the only steps-to-cells conversion |
| `omega0 dt` | 1.067071823 deg/step [DER] | `360·F_PULSE·DT_FROZEN`; reproduces `prereg_pulse_reflection_v6.md:474` exactly | a delay error to a phase error |

`V_P` = 2.97546e8 m/s is carried in the driver as a **cross-reference only** (`run_pulse.py:54`) and is
used in `s` solely because `spc()` uses it there; it is not a measured propagation speed of this line and no
model equation above treats it as one.

### 3.2 Free parameters

| parameter | count | status | how obtained | if wrong |
|---|---|---|---|---|
| `Re D_s`, `Im D_s`, `s = 1…4` | **8** | FITTED | linear least squares in `(a_s, b_s)` at the fitted `tau_s` of (2.5); no nonlinear parameter in this block | a wrong `u~` normalisation shows as a real scale on `|D|` and is invisible in `arg D`; a wrong conjugation flips `arg` (2.14) |
| noise scale `sigma_s`, `s = 1…4` | 4 | ESTIMATED, from a disjoint window, **not fitted jointly** | the pre-arrival floor `PRE = [0, floor(t_inc_min - support_half - SEARCH_HALF)]` (`run_pulse.py:117-163`), which by construction lies outside every packet support | an over-stated floor under-states the weight of the return; an under-stated one over-weights a contaminated window |
| `tau_s`, `s = 1…4` | **0** free | DECLARED / NOT ESTABLISHED | not fitted: see §4.2 | if fitted as three parameters per station, the fit reports an unidentifiable direction as a measurement |
| `v`, `x_b` | **0** free | NOT ESTABLISHED | would be obtained from the slope and intercept of `tau_s` against `x_s` (§4.4) — and it is `tau_s` that is not identified | a wrong `v` rotates every converted phase; a wrong `x_b` offsets it |
| `kappa` | eliminated | NOT ESTABLISHED (value) | cancels, (2.11) | nothing, while one mode; a mode-converted return breaks the cancellation silently |
| `Z0` | absent | NOT ESTABLISHED | not used by (2.13) | nothing in `Gamma_loc`; everything in any power ratio |
| `Gamma_b` | 1 for the PEC arm | by construction (§3.5) | geometry | see §3.5 |

**Count: 8 fitted real parameters.** One complex number per station, four stations; the four noise scales
are estimated from a disjoint window and are nuisance, not fitted jointly, so they are not counted in the 8.

**Justification, one sentence.** `D_s = c_s exp(-j omega0 tau_s)` is the only combination of the template's
scale and its delay that the record constrains (§4.2), so `(Re D_s, Im D_s)` spans exactly the identifiable
subspace and any third parameter per station would report one unidentifiable direction as if it were a
measurement.

**Variant F1, for reference only.** If the delay law (2.7) were imposed rather than declared, `tau_s` would
become a function of two geometric quantities and the per-station pair would be `(Re c_s, Im c_s)` again —
still 2 per station — with 1 global parameter (`v`, with `x_b` fixed) or 2 (`v` and `x_b`, with the four
stations carrying 3 residual degrees of freedom of check). The count would be **9** or **10**. This variant
is not the base model and no result in this document depends on it: it requires `v` and `x_b`, and neither
exists (§2.9).

### 3.3 What is deliberately not free, and why

Every parameter that could absorb the effect under test is held out of the fit:

| held out | reason |
|---|---|
| `tau_s` | it is exactly degenerate with `arg c_s` for a tone (§4.2); fitting it would manufacture a number |
| `v`, `x_b` | they would let the fit choose its own geometry, and `x_b` is precisely what the arm comparison is meant to discriminate (`port_termination_design_note.md:182-185`) |
| `kappa` | it cancels; fitting it would only fit the recorder |
| `Z0` | v6's **Z0-3** / **Z0-4** forbid obtaining `Z0` from the very records it will separate (`prereg_pulse_reflection_v6.md:338-344`); this estimator does not need it at all |
| the template `u~` | it is taken from the same run's incident arrival, not reshaped; a fit free to reshape its template can absorb the return it is meant to detect (`docs/handover/te_review_v6_request.md:23`) |

### 3.4 The three `Z0` designations do not apply

v6 §4.4 defines `Z_PV`, `Z_PI`, `Z_VI` for the Level 1 separation (`prereg_pulse_reflection_v6.md:330-332`)
and requires every reported `Gamma_loc` to name the `Z0` used (**Z0-1**). For this estimator the
requirement is vacuous in the strict sense: no `Z0` is used, so no designation can be named. That is not a
satisfaction of Z0-1 and should not be reported as one; it is the statement that (2.13) contains no `Z0` in
the first place.

### 3.5 The PEC arm: `|Gamma_b| = 1` by construction

On the PEC arm the termination is a wall, so `|Gamma_b| = 1` by construction and (2.3) gives
`|Gamma_loc(x_s)| = exp(-2 alpha (x_b - x_s))`. [DER] Two things break that identity in this geometry, and
neither is inside this model's scope:

- **The wall is behind the layer that the arm comparison is about.** With the PML face at 434 and the PEC
  face at 440, the PEC arm's reflector plane is not the PML arm's, which is what (2.8) converts into a
  21.153063-step offset.
- **The line itself attenuates between stations**: the incident packet falls from `A_inc_pp` 1432.152 at
  cell 18 to 1345.025 at cell 200, a ratio of 0.939 over 182 cells, mostly near-field
  (`port_termination_design_note.md:293-298`). [Q] So an observed `|D_s|` below 1 on the PEC arm is not by
  itself a violation of `|Gamma_b| = 1`; the propagation term has to be divided out first, and how much of
  the 0.939 is spent where is itself an open item (`:1131`).

---

## 4 Identifiability

### 4.1 The identified combination

Eqs. (2.4)–(2.6) have three real unknowns per station: `|c_s|`, `arg c_s`, `tau_s`. `D_s` in (2.12)
depends on two combinations of them, and §4.2 shows the third is not determined. The model is therefore
written in `D_s`, and the mapping from the record is 2-to-1 in the sense that the identified number is a
product, not a pair.

### 4.2 The exact degeneracy, for a single tone

Take a single tone, `p = cos(omega0 t)`, `q = sin(omega0 t)`, and put `theta = omega0 (t - tau)`. Then
(2.5) reads `r = a cos(theta) - b sin(theta)` and

```
d r / d a  =  cos(theta)   =  p
d r / d b  = -sin(theta)   = -q
d r / d tau = omega0 ( a sin(theta) + b cos(theta) ) = omega0 ( b p + a q )
            = omega0 [ b (dr/da) - a (dr/db) ]                                          (4.1)
```

**`dr/dtau` is an exact linear combination of `dr/da` and `dr/db`, at every sample, with coefficients that
depend only on `(a, b)`.** Hence the three Jacobian columns are linearly dependent, the Fisher information
`J^T J` is singular, and its rank is 2 for 3 parameters. The null direction is obtained by setting
`dtau = delta`:

```
d a = -omega0 b delta ,   d b = +omega0 a delta   =>   d| c | = 0 ,  d(arg c) = +omega0 delta   (4.2)
```

which is the reparametrisation

```
( arg c_s , tau_s )  ->  ( arg c_s + omega0 delta , tau_s + delta )  ,  for every real delta   (4.3)
```

and `D_s = c_s exp(-j omega0 tau_s)` is invariant under it. Therefore, for a single tone:

| quantity | identified? | why |
|---|---|---|
| `|Gamma_loc(x_s)|` = `|D_s|` | **yes** | independent of `delta` in (4.3) |
| `arg D_s` (hence `arg V_s- / V_s+`) | **yes**, modulo the convention of §2.8 | (2.13) |
| `arg c_s` | **no** | (4.3) |
| `tau_s` | **no** | (4.3) |

This is the decisive structural result of the model, and it should be read against the sentence it bears
on: Route C is quoted as yielding "the phase plus an independently interpretable delay whose mutual
consistency is an internal check" (`prereg_pulse_reflection_v6.md:593-594`). For a tone there is no such
internal check — the two numbers cannot disagree, because they are one number. The consistency that can be
checked is against the external geometric prediction (2.7), which needs `v` and `x_b`, and neither is
established (§2.9).

**Consequence for the phase budget.** Converting `arg D_s` into `arg Gamma_loc(x_s)` requires `tau_s`;
`tau_s` would have to be known to 1.5960 steps for the 60–120 pair (`prereg_pulse_reflection_v6.md:479`,
2.1283 for 120–200, 1.1171 for 18–60 at `:480-481`), and 1.5960 steps is 1.703 deg at 1.067071823 deg/step
[DER], i.e. exactly the `T_beta` of that pair (`:479`). Route C therefore does not escape that budget; it
renames the delay uncertainty as the phase error, and the requirement lands on `tau_s` instead of on
`arg D_s`.

### 4.3 Finite bandwidth breaks the degeneracy only weakly

For a template that is not a tone, `dr/dtau = -Re{ c u~'(n - tau) }`, and the degeneracy of (4.1) holds
exactly only if `u~'` lies in the real span of `{Re u~, Im u~}` — true for `u~' = j omega0 u~`, i.e. for a
tone. For a finite-bandwidth template, `u~'` has a component outside that span and the information is
non-zero but second order: the residual information is the *energy* of that outside component, so it scales
as the square of the fractional bandwidth and the condition number of `J^T J` as its inverse square. [DER,
as a projection argument — not a computed value for this pulse]

The actual conditioning on this rig's template is NOT ESTABLISHED. It is obtained by evaluating the three
column inner products on the recorded incident window, which has not been done. Two things follow and are
not the same thing: (i) the degeneracy of §4.2 is exact for a tone and near-exact for a narrowband pulse,
so a fit that reports a delay and a phase as if they were independent measurements is reporting a
difference of two large nearly-cancelling numbers; (ii) the finite-bandwidth breaking is real, so the model
is not degenerate in principle — it is badly conditioned, by an amount nobody has measured here.

### 4.4 `(v, x_b)` from the delay slope and intercept

Imposing (2.7) on all four stations is an affine fit: slope `-2/v`, intercept `2 x_b / v`. With the
stations at 18/60/120/200 cells, `sum (x_s - mean)^2 = 18723.00` cell^2 and `sqrt = 136.8320` cells [DER],
so a per-station delay uncertainty `sigma_tau` gives `sigma_slope = sigma_tau / 136.8320` steps/cell, and

```
sigma_v / v = sigma_slope / |slope| = sigma_slope / (2 s)                                  (4.4)
```

If `sigma_tau` were 1.5960 steps, (4.4) gives `sigma_slope` = 0.011664 steps/cell and
`sigma_v / v` = 0.010280, i.e. just over 1 per cent. [DER] That number is arithmetic on an *assumed*
`sigma_tau` and is not a performance claim: it is there to show the lever arm is adequate for `v` and that
the binding term is the delay uncertainty itself, not the geometry. The intercept, hence `x_b`, inherits the
same delay uncertainty scaled by the lever arm and is the more exposed of the two, consistent with the
design note's finding that the reflector plane must be fitted rather than assumed
(`port_termination_design_note.md:182-185`).

But §4.2 applies per station: `tau_s` is identified only through the `omega0 delta_s` reparametrisation, one
arbitrary `delta_s` per station, so **no linear combination of the `tau_s` is identified for a tone**, and
the fit above is only meaningful to the extent §4.3's weak breaking is real and characterised. `v` and
`x_b` are therefore separable in principle and not separable today.

### 4.5 Separability summary

| pair | separable? | mechanism |
|---|---|---|
| `(Re D_s, Im D_s)` | **yes**, exactly, per station | linear in (2.5); orthogonal columns `p`, `q` for a tone |
| `(arg c_s, tau_s)` | **no**, exactly for a tone | (4.1)–(4.3); singular Fisher information, rank 2 of 3 |
| `(v, x_b)` | in principle; not today | affine fit of (2.7), slope vs intercept; needs identified `tau_s` |
| `kappa` vs `D_s` | **yes**, by elimination | (2.11); a common real factor |
| noise scale vs `D_s` | **yes** | disjoint pre-arrival window (`run_pulse.py:117-163`) |
| `D_s` vs the arm signature | **yes**, as a constant offset | (2.8) is `x_s`-independent, so it cancels from inter-station differences of `arg D_s` |
| `D_s` vs a mode-converted return | **no** | different transverse profile, different `kappa`, (2.11) fails and the failure is silent |

### 4.6 Each degeneracy, the observation that would break it, and whether it exists

| # | degeneracy / gap | breaking observation | exists today? |
|---|---|---|---|
| 1 | `(arg c_s, tau_s)`, §4.2 | a delay measured independently to well under 1.5960 steps, on a known-delay record first | **no.** "Matched-filter arrival picker with sub-step resolution" is NOT BUILT and "Arrival-time/path-length fit" is NOT BUILT (`port_termination_design_note.md:1088-1089`); the synthetic fractional-delay harness is gate C3, PARTIAL (`capability_map_v1.md` §2) |
| 2 | `(v, x_b)`, §4.4 | a reflector plane that can be moved while the launch geometry is unchanged | **no.** `microstrip_wave` (`emfit/studies.py:2709`) takes no port position and `ix_port` is a local (`:3158`); BLOCKED (`port_termination_design_note.md:1090`) |
| 3 | `|D_s|` vs power | a declared `a±` normalisation and a numerical `Z0` | **no.** `Z0` NOT ESTABLISHED (`:1124`); (2.13) needs neither, so only the power question is blocked |
| 4 | sign of `tau` / conjugation, §2.8 | known-answer injection with a delay whose sign is known | **no** in this form; the general synthetic harness is C3, PARTIAL |
| 5 | noise statistics, `e_s(n)` | the background protocol on the pre-arrival record | **no.** "The background level of a station record, and the resolution limit `r`" NOT ESTABLISHED (`:1132`) |
| 6 | one-return model of (2.4) | a second return resolved at the station | **no at cell 18.** The second-return spacing there is NOT ESTABLISHED (`:1133`); the one-vs-two-packet stability test V5 has not been run (`:1073`) |
| 7 | `kappa` (eliminated) | a stated gap integration path in the recorder | **no.** Recorder documents none (`run_pulse.py:1586-1606`) |

Item 1 is the one that decides how the model may be used: the only observation that would turn §4.2's
degeneracy into a measurement is precisely the capability the register records as absent, and gate C4 is
NOT BUILT in the capability map. That is a statement about what a Route C record can support today, not a
statement about the route's merits.

### 4.7 Where the one-packet model is expected to fail

Eq. (2.4) assumes one return. Two violations are visible in the records before any fit is attempted.

- **Overlapping arrivals at cell 200.** The incident/return separation at cell 200 is 824.9 steps
  (`run_pulse.py:184-190`, and `:130-132`), against 536.94 = 2 × 268.47 steps for disjoint ±268.47
  supports, leaving 287.96 steps between the two support edges [DER]. So the supports do not overlap, but
  the withdrawn s8-step-8 midpoint floor needed 4 × `amp_half()` = 1072 steps and does not fit
  (`:130-132`). The model therefore cannot separate the two packets by window selection at cell 200; it is
  written as one joint fit over the whole record for exactly this reason.
- **An echo train, if one exists.** With the far end at the PML face (434) the port-to-far-end-to-port round
  trip is `2 · (434 - 7) · s = 1505.3930` steps [DER], which is the spacing a second member of the echo
  train would have. At cell 200 the first return centres at 1839.9 steps (PML arm) and 1861.1 (PEC arm)
  (`run_pulse.py:184-190`), so a second member would centre at 3345.29 — past the last sample, 3199 — but
  its leading 268.47-step support edge would fall at 3076.82, inside the record by 122.18 steps [DER].
  Whether such a member exists at all depends on `Gamma_src`, which is NOT ESTABLISHED
  (`port_termination_design_note.md:1130`); nothing in this document asserts that it does. The consequence
  for the model is only that the residual `e_s(n)` of (2.4) is not white at the end of the record unless
  this is excluded, and §4.6 item 5 records that the noise statistics are not established.
- **A second return at cell 18** (§1.2), which is a violation of the one-return premise at a different
  station and at a different scale.

---

## What this half does not cover

Sections 1–4 give the model, its parameter set and its identifiability. The following are **pending and not
written**, and nothing above should be read as covering them:

- **§5** the estimator's construction — how `tau_s` is searched or profiled out, how (2.5) is solved, and
  what is done about §4.2.
- **§6** uncertainty — the `D_s` covariance from (2.5), the noise model of `e_s(n)`, and the propagation of
  each into `arg Gamma_loc`.
- **§7** validation — the synthetic fractional-delay cases, the bias curve over delay, and the combined
  statement required of any estimator on this record family. No bias figure, no uncertainty figure and no
  pass criterion is stated in this half.
- **§8** the output contract — what a report of this estimator must carry, and which claims it licenses.
