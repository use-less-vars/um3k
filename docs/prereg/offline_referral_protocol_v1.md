# Pre-registration — offline referral protocol v1: retrospective referral diagnostic on the existing PEC-arm captures

**Status: FILED. FROZEN. NOT EXECUTED — nothing in this document has been run against a record.** No referred
reflection coefficient, no pair comparison and no attenuation estimate appears anywhere below, and none was
computed while this file was written. Every number here is either (i) a frozen constant quoted with its line in
`tools/host/pulse-reflection/run_pulse.py`, (ii) a closed-form arithmetic result from those constants with the
arithmetic shown, or (iii) a stored field quoted from the result json with its key name.

| Item | Value |
|---|---|
| Document version | **v1** |
| Supersedes | none — first member of this series. |
| Class of document | **Diagnostic protocol.** It governs a retrospective analysis of records that already exist; it does not govern a run. |
| Freeze | **this text, as of filing.** Any later change is a **v2 file**, never an edit to this one. |
| Execution | **none.** No run, no solve, no simulation, no host driver invocation is authorised by this file. |
| Approval | pending theory-engineer review. |
| Filing | `docs/prereg/`, beside `prereg_pulse_reflection_v4.md` and `prereg_pulse_reflection_v5.md`. |
| Authority for vocabulary and for the underlying physics | `docs/design/port_termination_design_note.md` (1140 lines, sections §1, §6, §9, §10). Where this file needs one of its results it cites the section and does not restate the derivation. |

---

## 1. Status and scope

**This is a retrospective diagnostic on existing records. It is not a preregistered validation result.** The
records it operates on were captured before this protocol was written, for a different purpose, under a
different protocol (`prereg_pulse_reflection_v3.md`), and that control **failed its own gate** on the record
that is on disk: `tools/host/pulse-reflection/out/pulse_pec_result.json` carries `"status": "control-failed"`,
`stations_ok: 2` of 4, `cells_ok: [120, 200]`, `lo: 0.8`, `hi: 1.25`, `sign: -1`,
`passed: false`. Nothing in this file re-scores, withdraws or softens that verdict, and nothing here reads a
verdict off it.

**It is not a PML result.** The PML arm exists on disk (`pulse_pml_capture.npz`,
`pulse_pml_result.json`) and **is not used** by this protocol. Not one clause below consumes a PML number, and
no outcome of this diagnostic may be quoted as evidence for or against the absorbing layer.

**What it can establish, and only this.** Whether the *wave-referral method itself* — re-extract a complex
amplitude by a phase-referenced single-bin DFT, refer it over a known distance by `exp(+2 alpha d)` and
`exp(+i 2 beta d)`, and test the result against a reflection whose value is known by construction — is
**viable** on a uniform-line case, i.e. whether the referral **architecture** produces a consistent,
reproducible statement at all. The output of a successful diagnostic is a statement about the *architecture*
and nothing more.

**What it cannot establish, in any outcome.**

* It **cannot validate the new source termination.** There is no terminated configuration on disk: no capture,
  no result json, no number from a `port_impl = 2` run exists anywhere in the tree.
* It **cannot measure `Gamma_src`**, and cannot bound it beyond what §4's magnitude clause states about a bare
  PEC face at cell 440.
* It **cannot remove the need for the direct reverse-illumination measurement** (the design note's V2b). A pass
  here says the referral machinery works on a line whose far end is a known short; it says nothing about a
  source whose own termination is the unknown. §6 states why the known-reflector test nevertheless needs no
  reverse launch, and what that argument does *not* cover.

**Why the freeze discipline applies to a document that is not a validation prereg.** This file specifies the
analysis **before its own answer is seen** — the records exist, but no referred quantity has been extracted
from them under these operators, and none is quoted here. Two consequences follow and both are binding:

1. Every threshold in §4 is derived from **established** uncertainties (frozen constants, stored per-station
   resolution limits, the design note's beta figure) and **not** from the data it will be applied to. No
   threshold was chosen after looking at a referred value, because none exists yet.
2. A protocol written after its answer can always be made to fit it. This file exists so that the answer, when
   it comes, is a *result* under a fixed rule rather than a narrative constructed around it.

---

## 2. The data it operates on

### 2.1 Exact inputs

| Item | Path | Identity |
|---|---|---|
| Complex-capable capture (the only capture read) | `tools/host/pulse-reflection/out/pulse_pec_capture.npz` | 105472 bytes, sha256 `e8e7042a7208afa559ab6fb52bbfbbd05c0938d2c038d8928254288aa8ebf38d` (matches `captures.pecref.sha256` in the result json) |
| Stored estimator record (read for the per-station `resolution` limits **only**) | `tools/host/pulse-reflection/out/pulse_pec_result.json` | `stations.pecref[i]`, `control` — read-only |
| Frozen constants | `tools/host/pulse-reflection/run_pulse.py` (`:45-61`, `s3/s4/s6/s8`) | read-only |
| Physics vocabulary | `docs/design/port_termination_design_note.md` §1, §6, §9, §10 | read-only |
| **Not read** | `pulse_pml_capture.npz`, `pulse_pml_result.json`, any `port_impl = 2` artefact (none exists) | — |

Capture contents, verified in-container:

| Key | dtype / shape | Value |
|---|---|---|
| `rec` | float64 `(3200, 4)` | the four station traces, per-step |
| `cells` | int64 `(4,)` | `[18, 60, 120, 200]` |
| `dt` | float64 `()` | `5.084199652082656e-13` |
| `f_pulse` | float64 `()` | `5.83e9` |
| `arm` | `<U6` | `pecref` |
| `walls` | `<U4 (3,)` | `['xmin', 'ymin', 'ymax']` — **no `xmax` entry** (see §6, caveat) |
| `nsteps`, `n_pml`, `n_strip` | int | `3200`, `6`, `12` |
| `nx`, `ny`, `nz` | int | `440`, `60`, `33` |

Result-json per-station keys, all 20 of them, stated once so that §4 can say precisely which of them the
criteria do **not** touch: `A_inc_pp`, `A_ref_pp`, `cell`, `corr`, `cross_leak`, `energy_agree`,
`energy_ratio`, `floor_limited`, `gamma`, `gamma_db`, `inc_hi`, `inc_lo`, `ref_hi`, `ref_lo`, `resolution`,
`sign`, `suspect`, `t_inc`, `t_ref`, `x_mm`.

**The one json field this protocol consumes** is `resolution`, defined in the driver's `estimate_record` as
`max(floor_pre, floor_post, cross_leak)` and carried in |Gamma| units. It is an established input — a stored
per-station limit on what the recorded arm could resolve — and it is used in §4 (A1's uncertainties, A5's
tolerance) **without recomputation and without reinterpretation**. `floor_limited` is likewise
`not (gamma + resolution < 0.0316)`. The recorded `t_inc`/`t_ref` are consulted only to confirm the arrival
model of §3.1 (they are `2181.899…` at cell 18, i.e. the frozen `t_ref_pec`), never as measurements.

### 2.2 Geometry and frozen constants

| Quantity | Value | Provenance |
|---|---|---|
| `CELL` | `2.6666666666666667e-04` m | `run_pulse.py` frozen constants |
| `DT_FROZEN` | `5.084199652082656e-13` s | same |
| grid | `NX, NY, NZ = 440, 60, 33` | same |
| `N_PML`, `N_SUB`, `N_STRIP` | `6`, `6`, `12` | same |
| `IX_PORT` | `7` | same — the launch plane index |
| `PEC_FACE_CELL` | `440` | same, commented "s7/7b: bare PEC face the control arm sees" |
| `PML_FACE_CELL` | `434` | same |
| `NSTEPS` | `3200` | same |
| `F_PULSE` | `5.83e9` Hz | same |
| `V_P` | `2.97546e8` m/s | same |
| `BETA_CW` | `123.0633` rad/m | same; **0.7548 percent above the vacuum-c beta of the same tone** (design note §1: `123.0633 / 122.14137 = 1.007548`), cause UNATTRIBUTED |
| `spc()` | `CELL / (V_P * DT_FROZEN)` = **1.7627553** steps per cell | driver docstring rounds to 1.7628 |
| Ricker support half-width | `2.5 / (pi * f) / dt` = **268.47** steps | driver `ricker_shape()`; `support_end` 943.22, side lobe `-0.4463`, peak-to-peak `1.4463` |
| `STATIONS` | `(18, 60, 120, 200)` | driver |
| `SEARCH_HALF` | `280` | driver (legacy window half-width; **not** used here, see §3.2) |
| `R1_GAMMA` | `0.0316` | driver |

Frozen arrival table (`FROZEN_TABLE` in the driver), stated in steps, reproduced only to define indices:

| cell | `x_mm` | `t_inc` | `t_ref_pml` | `t_ref_pec` | `separation` |
|---|---|---|---|---|---|
| 18 | 4.800 | 694.1 | 2160.7 | 2181.9 | 1466.6 |
| 60 | 16.000 | 768.2 | 2086.7 | 2107.9 | 1318.5 |
| 120 | 32.000 | 873.9 | 1980.9 | 2002.1 | 1107.0 |
| 200 | 53.333 | 1015.0 | 1839.9 | 1861.1 | 824.9 |

The prediction is self-tested in the driver to **0.0695 steps**.

### 2.3 What is stored and what is not — and what each absence costs

This table is the load-bearing part of §2. It is written before the analysis so that every missing input is
on record with the clause it weakens, and so that no clause can later be excused by an absence nobody wrote
down.

| # | Input the method would need | Stored? | What the method substitutes | Criterion it renders undeterminable, or weakens |
|---|---|---|---|---|
| i | The incident **waveform** (or a template) at each station | **No** | The §3.3 operator applied to a **synthesised Ricker** from the driver's `ricker_shape()` — the s4 shape, not a measured incident field | **A4 weakens** (the incident phase reference is a model, not a record) and **A1's attribution weakens**: an A1 failure cannot be assigned to the referral alone when the reference itself is modelled |
| ii | `V` and `I` at the stations (port quantities) | **No** — only a summed `Ez` column per station | A **field amplitude** statement only | **A2 weakens**: one detector gain per station cannot be separated from attenuation, so `A0` and `alpha` share whatever gain scale exists. No impedance cross-check is possible at all, by construction |
| iii | A **sub-step arrival picker**, or stored sub-step arrival times | **No** — the driver has no hilbert/interp/parabolic/matched-filter picker (grep: none; design note §9 records "picker NOT BUILT"), and the frozen table is a **prediction**, not a measurement | The frozen prediction plus the design note's **±4-step** main-lobe agreement on record (§1) | **A4 → Unresolved**, a priori. The timing term is 8.5366 deg differential against beta tolerances of 1.19–2.27 deg; §3.1/§4-A4 give the arithmetic. This single absence is why this diagnostic cannot return a phase *pass* |
| iv | A stored **cell-18 two-lobe decomposition**, or the "~39-step" figure behind the design note's overlapping-return row (§10) | **No** — the note records a degenerate two-lobe fit at ~78 steps residual 0.245 and states the ~39-step figure is **not stored** | Nothing. Cell-18 contamination cannot be **corrected**, only **tested** | **A5** and, through it, the 18-60 pair. If A5 fails, cell 18 is excluded with its reason and 18-60 is not evaluated |
| v | Complex **legacy** amplitudes (a stored `gamma` as a phasor, or `A_inc`/`A_ref` as complex) | **No** — only `A_inc_pp` / `A_ref_pp` (peak-to-peak scalars) and the stored `resolution` | Nothing — the protocol **re-extracts** from `rec` | **No criterion is rendered undeterminable by this**, but comparability is lost and the protocol says so: its numbers are **not** comparable by construction to the recorded `gamma` field, which came from a `max-min` peak-to-peak ratio over ±268-step windows |
| vi | A **2-D / near-field** model of the station response | **No** | The 1-D two-way referral model of §3.4 | **A1's interpretation only**: an A1 failure must be read as "the 1-D referral model does not describe these records", never as "alpha is wrong" |
| vii | A per-station **noise-only** record (background arm), to measure the floors | **No** — the floors survive only as the collapsed scalar `resolution` | `resolution` taken **as given** | Weakens **A1**: the weights `u_i` are inherited, not measured here; no independent noise check exists |

Two further absences are noted for completeness and do **not** affect any clause: there is no stored
per-station source amplitude or power normalisation (nothing in §3.4 needs an absolute scale, because `A0` and
`A2` anchor on a unit-modulus reflector), and there is no second capture of this arm to repeat the extraction
against (so no run-to-run scatter can be quoted; §4's criteria do not require one).

---

## 3. Method

### 3.1 Time base and geometry

For station at cell `x`, the distance to the reflecting face and back is

```
d(x) = (PEC_FACE_CELL - x) * CELL          cells: 422, 380, 320, 240
                                            metres: 0.11253333, 0.10133333, 0.08533333, 0.064
t_ref_pec(x) - t_inc(x) = 2 * (PEC_FACE_CELL - x) * spc()   steps: 1487.8, 1339.7, 1128.2, 846.1
```

The identity is exact in the driver's `predictions()` (`t_inc = t0 + (cell-7)*spc`,
`t_ref_pec = t0 + (440-7)*spc + (440-cell)*spc`) and is the reason a **two-way** referral is the correct
referral: the reflected packet traverses `d` out and `d` back, not `440 - x` one way.

Phase accumulated over one cell, one way, at `F_PULSE`: `beta_cw * CELL = 0.0328169 rad = 1.88027 deg`;
**round trip 3.76054 deg per cell**. Phase rotation per **step of arrival timing error**:
`2 pi F_PULSE DT_FROZEN = 0.018624 rad = 1.06707 deg`. These two numbers set the scale of everything in §4:
a one-step timing error is worth more than a quarter of a cell of propagation, and four steps are worth two
cells.

### 3.2 Windowing, fixed a priori

Each operator runs over the window

```
W = ceil(support_half + 4) = ceil(268.47 + 4) = 273 steps each side
samples  n in [ round(t_pred) - 273 , round(t_pred) + 273 ]   (547 samples, inclusive)
```

`t_pred` is the **frozen prediction** `t_ref_pec(x)`, and the window is centred on it — there is **no search**
for the packet. The `+4` is the design note's ±4-step main-lobe agreement on record, taken as the largest
displacement the model admits and therefore the amount of slack the window must carry; `support_half` is the
Ricker's own analytic half-support (268.47), so the window strictly contains the whole waveform plus that
slack.

Three clauses, all absolute:

1. The window is **never widened** to capture energy, **never shifted** onto a visible peak, and **never
   re-centred** after a first extraction. Re-centring is exactly the tuning §5 forbids; the note records that
   re-centring on this predictor is bit-identical anyway, so no benefit is being given up by forbidding it.
2. The window may **not** be narrowed either: a narrower window changes the phase reference and is a different
   operator, hence a v2 (§8).
3. Contamination is checked arithmetically, not by eye: the smallest incident-to-return separation in this
   configuration is **846.1 steps** (cell 200) against `2W = 546`, so the reflected window cannot reach the
   incident packet or the `t_ref_pml` packet at any station. No station requires a shorter window.

### 3.3 The complex amplitude: one operator, no free parameters

**O1 (the operator of record).** A single-bin DFT at the pulse frequency over `W`, phase-referenced to the
predicted arrival:

```
O1( x ; t_pred ) = sum_{n in W}  c[n] * exp( -i * 2 pi * F_PULSE * (n - t_pred) * DT_FROZEN )
```

with `c[n]` the station trace (`rec[:, i]`) and a **rectangular** weight. The window is the whole support, so
a **pure** time shift of the packet moves the phase by exactly `2 pi F dt` and changes the magnitude not at
all — the operator is magnitude-invariant to timing by construction, which is what allows §4's phase and
magnitude clauses to be separated at all.

Why this operator, stated as reasons and not as preference:

* it has **one line and no free parameters** — no taper width, no band, no fit order — so it cannot be tuned;
* `F_PULSE` is the Ricker's **spectral peak**, so the single bin sits where the packet's energy is;
* it is **reproducible** bit-for-bit from the frozen constants and the stored `dt`/`f_pulse` in the npz.

What it costs, stated with equal force: a single-bin DFT forfeits the **broadband SNR** a matched filter would
collect, and its phase is **model-dependent** on the s4 Ricker shape carried through §2.3(i). Both costs are
already visible in §4 as the A4 Unresolved and the A1 attribution caveat; neither is discovered later.

**O2 (stability probe only).** The same bin and window with a **Ricker taper** in place of the rectangular
weight. O2 is used **only** by A5 (cell-18 admissibility) and is **never** reported as a second result, never
averaged with O1, and never used to rescue an O1 outcome.

### 3.4 Referral: phase and magnitude, separately

With `ratio(x) = O1(reflected window) / O1(incident window)`:

```
referred phase      psi(x) = wrap( arg ratio(x) + 2 * beta_cw * d(x) - pi )        target 0
referred magnitude  m(x)   = |ratio(x)| * exp( +2 * alpha_hat * d(x) )             target 1
```

The `- pi` removes the **known** reflector: the bare PEC face is a short, so `Gamma = -1` and the known
referred phase is `pi`. Both quantities are reported and they are **never combined** into one figure (§3.7).

Absolute referred phase per station, the quantity the referral has to buy back exactly (nominal, from
`2 beta_cw d(x)`), with the beta budget of §4 attached:

| cell | `d` (m) | nominal referred phase | beta tolerance (`0.007548 x nominal`) |
|---|---|---|---|
| 18 | 0.11253333 | 1586.947 deg | 11.978 deg |
| 60 | 0.10133333 | 1429.004 deg | 10.786 deg |
| 120 | 0.08533333 | 1203.372 deg | 9.083 deg |
| 200 | 0.064 | 902.529 deg | 6.812 deg |

These absolute figures are **reported with the result, not tested**: at 1586.9 deg the nominal phase wraps 4.4
times, and only the *difference* between two stations can be formed without a wrap ambiguity (§4-A4).

### 3.5 The attenuation problem, and how it is handled without pretending

**No attenuation constant is established anywhere in this project.** The design note's §10 travelling-wave row
records `alpha` as **NOT ESTABLISHED**, degenerate with `q_echo`; the "0.939 over cells 18 → 200" figure in
§1 is an **upper bound contaminated by near-field decay**, not an attenuation constant. So `alpha` cannot be
quoted into §3.4 from the literature or from the earlier analysis, and a referral that assumed a value would
be assuming the thing under test.

**Resolution taken: fit `alpha` jointly with an effective reference amplitude, anchored by the known
reflector.** Write `ln |ratio_i| = ln A0 + 2 alpha d_i + r_i`, fit `(ln A0, alpha)` by weighted least squares
with the §2.3 weights `u_i = resolution_i / |ratio_i|`, and report `alpha_hat`, `SE(alpha_hat)`, `dof`,
residuals. `A0` exists for exactly one reason: the absolute incident amplitude is not stored (§2.3 i), so
without it the fit would have to assume a normalisation. The **anchor is `|Gamma_PEC| = 1`** — a bare PEC face
reflects all of it — which is what makes `A0` identifiable as "1" up to the fit, and is why **A2** tests
`|A0_hat - 1| <= 2 SE`.

**This buys exactly 2 free parameters against 4 stations, i.e. 2 residual degrees of freedom, and the file
states plainly what that does and does not mean:**

* a **pass does not establish `alpha`.** `alpha_hat` is a **consistency parameter** — degenerate with any
  distance-proportional detector response and with the design note's `q_echo` degeneracy. It may be quoted as
  "the slope these four stations require", never as "the line's attenuation constant".
* if the fit consumes the freedom — i.e. A3 fails, or the residuals carry no information — the check **cannot
  discriminate** and the outcome is **Unresolved**, not a weak pass.
* with cell 18 excluded (§3.6) there are 3 stations and **1 residual dof**, and A3 then forces Unresolved.

### 3.6 Pairs: which differences are primary, and why

Station pairs (differences, so that the unknown absolute phase and the unknown absolute amplitude cancel):

| pair | nominal referred phase difference | beta tolerance | timing term at 8 steps | tolerance in steps | status |
|---|---|---|---|---|---|
| **60–120** | 225.632 deg | **1.703 deg** | 8.5366 deg | 1.596 | **primary** |
| **120–200** | 300.843 deg | **2.271 deg** | 8.5366 deg | 2.128 | **primary** |
| 18–60 | 157.943 deg | **1.192 deg** | 8.5366 deg | 1.117 | **conditional on A5** |

`60-120` and `120-200` are primary because both stations' first returns are extracted without the near-field
overlap recorded for cell 18. **`18-60` is evaluated only if A5 passes**; if A5 fails, cell 18 is
**excluded with its reason on record** (never silently dropped), and A3's dof clause is re-evaluated against
`N = 3`. The materiality is stated here rather than discovered in the report: excluding cell 18 leaves
1 residual dof, which **forces Unresolved** — 18-60's admission decides whether a Measured outcome is
reachable at all.

### 3.7 The four reported quantities

Reported **separately, always, and never combined into one figure**: (1) the **magnitude referral**
(`m(x)`, `alpha_hat`, `SE`, `dof`, residuals); (2) the **phase referral** (`psi`, per pair and absolute with
its wrap count); (3) the **propagation correction applied** (`2 alpha d` and `2 beta d` per station, in
nepers and degrees); (4) the **residual** (the chi-square of A1 and the per-station log residuals). The design
note's rule is carried across unchanged: no single number summarises these.

---

## 4. Acceptance criteria, and the four-state mapping

Each criterion carries a decision rule, a threshold, and the provenance of the threshold. No threshold
contains a number read from the records under test.

**A1 — magnitude-model consistency (fit quality).** Fit `(ln A0, alpha)` as §3.5. With
`r_i = ln|ratio_i| - (ln A0_hat + 2 alpha_hat d_i)` and `u_i = resolution_i / |ratio_i|`,
`chi2 = sum_i (r_i / u_i)^2`. **Rule: PASS iff `chi2 / dof <= 3`, with `dof = N - 2 = 2`.** Provenance: the
stored per-station `resolution` limits (the same field A3 of the earlier protocol defined) as the weights, and
a **2-sigma convention** applied to a 2-dof chi-square, labelled as a convention and not derived. Approximation
on record: `resolution` is an absolute uncertainty in |Gamma| units and is used as a **relative** uncertainty
on `|ratio|`, which assumes the referral factor `exp(2 alpha_hat d)` is O(1); the report states the assumption
beside the number.

**A2 — anchor consistency.** **Rule: PASS iff `|A0_hat - 1| <= 2 SE(A0_hat)`.** Provenance: `|Gamma_PEC| = 1`
**by construction** (bare PEC face at cell 440, `-1` sign at all four stations on the record) plus the 2-sigma
convention. This is the one criterion here whose target value is known from physics rather than from a fitted
quantity, which is why it is the architecture's real falsifier.

**A3 — degrees-of-freedom sufficiency.** **Rule: PASS iff `N - 2 >= 2`, i.e. `N >= 4`.** If cell 18 is
excluded under A5, `N = 3`, `dof = 1`, and the criterion **cannot pass**: the outcome is **Unresolved** and no
magnitude bound is quoted. Provenance: arithmetic on the parameter count of §3.5.

**A4 — phase referral.** Per pair `(i, j)`, with `phi_i = wrap(psi(x_i))`:

```
PASS iff  | wrap(phi_i - phi_j) |  <=  sqrt( T_beta,ij^2 + (omega * dt_pair)^2 )
```

with `T_beta,ij` the beta tolerance of §3.6 (1.703 deg and 2.271 deg on the primary pairs) and `dt_pair` the
**peak-to-peak** timing uncertainty between the two stations. **Decision rule that governs before any measured
value is looked at: if `omega * dt_pair` exceeds `T_beta,ij`, the criterion is UNRESOLVED regardless of the
measured value**, because the tolerance is then dominated by a timing term the records cannot reduce.

On these records it does, and this is **arithmetic, not a result**: the design note's ±4-step main-lobe
agreement gives `dt_pair = 8` steps, so `omega dt_pair = 8 * 1.06707 = 8.5366 deg` against
`T_beta = 1.703` and `2.271` deg — a factor of **3.8×** and **5.0×** over budget (the requirement would be
1.596 and 2.128 steps, i.e. **4.0× to 5.0× tighter** than the ±4-step agreement those records carry; at the
third pair 1.117 steps, 3.6× tighter). **A4 is therefore Unresolved on these records a priori**, and the
measured pair differences will still be reported with their budget beside them, because a number reported
inside a stated budget is informative and a number reported as a pass would not be. Provenance of
`T_beta,ij` = `nominal * 0.007548`, where the 0.7548 percent is the design note's §1 figure for `BETA_CW`
above the vacuum-c beta of the same tone (`123.0633 / 122.14137 = 1.007548`); evaluated instead at
`F_PULSE = 5.83e9` the same ratio is 0.7165 percent, so the figure carried is the **larger, more conservative**
of the two and the Unresolved verdict does not depend on which is used.

**A5 — cell-18 admissibility.** **Rule: PASS iff `||ratio_18|(O1) - |ratio_18|(O2)| <= resolution_18 / |ratio_18|`.** If it fails, cell 18 is **EXCLUDED, with the reason on record** — not dropped, not quietly
weighted down, not re-extracted with a third operator. Provenance: the stored `resolution` for cell 18 (the
limit on what that arm could resolve) and `O2` as defined in §3.3. A5 exists because §2.3(iv) means the
near-field contamination at cell 18 **cannot be corrected** from what is stored — the only available
statement is whether the extraction survives a change of taper, which is a stability test, not a correction.

### Four-state mapping

The result is a **per-criterion state vector** — A1, A2, A3, A4, A5 each carry their own state — from which
the following labels are read. **There is no single combined verdict.**

| Condition | Label | What may be said |
|---|---|---|
| A1, A2, A3 all PASS and A4 PASS (unreachable on these records, see A4) | **Measured** | `alpha_hat ± SE` and the four referred magnitudes/phases may be quoted — **architecture only**, never as a measurement of `Gamma_src` |
| A1, A2, A3 PASS, `alpha_hat > 2 SE` | **Measured** (slope) | the slope is resolvable from zero over the 182-cell span; still `alpha_hat` as a consistency parameter (§3.5), not an attenuation constant |
| A1, A2, A3 PASS, `alpha_hat <= 2 SE` | **Upper-bounded** | quote `alpha < alpha_hat + 2 SE` as a bound on travelling-wave attenuation over the **182-cell span** (cells 18 → 200), and **never relabel it** a measured attenuation constant |
| **A1 or A2 FAILS** | **Failed** | the referral model does **not** describe these records; **no bound on `|Gamma_src|` may be quoted from this diagnostic**, and no clause of it may be cited as support for the terminated configuration |
| **A3 FAILS** (dof < 2), or **A4 UNRESOLVED**, or A5 excludes cell 18 and A3 then fails | **Unresolved** | the records cannot decide; report the per-criterion states, the numbers with their budgets, and the missing input from §2.3 that caused it |

**Both `Failed` and `Unresolved` are results.** `Failed` is the informative one for the architecture: it says
the 1-D two-way referral does not describe a uniform line with a known short at the far end, which is
information about the *method* and would have to be settled before any terminated-port referral is attempted.
`Unresolved` is the expected outcome on these records and is stated here, before the analysis, so that it
cannot be presented afterwards as a surprise or quietly upgraded.

### What the criteria do not use

Stated as a closed list, so that no later reading can find a number here that came from the record:

* the legacy estimator's windows `inc_lo`, `inc_hi`, `ref_lo`, `ref_hi` — **not inputs** to any clause;
* the legacy peak-to-peak amplitudes `A_inc_pp`, `A_ref_pp` — **not inputs**;
* the recorded `gamma` values at all four stations — **not inputs**; no threshold in §4 contains a number read
  from them, so no criterion can be satisfied by reproducing them;
* `corr`, `energy_ratio`, `energy_agree`, `suspect`, `sign` — read for provenance statements only, never in a
  threshold;
* the PML arm — never read (§1).

The only record fields in any threshold are `resolution` (A1, A5 weights/tolerances) and the frozen
predictions (A4's `d`, and the window centres). Everything else in §4 comes from the frozen constants, the
design note, or the 2-sigma convention.

---

## 5. Prohibitions

Binding on the authors of this diagnostic **and on the engineer who requested it**. These are not style
guidance; a violation invalidates the outcome rather than qualifying it.

1. **No tuning until the stations agree.** No window width, band, operator, taper, taper width, taper exponent
   or pair set may be varied to improve agreement. A first extraction is the extraction.
2. **No renegotiating a criterion after the first result.** A threshold in §4 may not move because a measured
   value is near it, and a state may not be relabelled because the vector looks unsatisfying.
3. **A failed criterion is reported as failed.** It is not re-run with a different window, band or operator,
   and it is not replaced by a nearby criterion that passes.
4. **Any deviation actually taken is recorded in the report with its reason, BEFORE the result it affects is
   quoted.** "We changed the window and it agreed" is not admissible; "the window was changed for reason R,
   recorded before the number, and the outcome under the filed window is also reported" is.
5. **Phase and magnitude are never combined**, and the four quantities of §3.7 are never collapsed into one
   number or one figure.
6. **`alpha_hat` is never called an attenuation constant**, and an Upper-bounded outcome is never quoted
   without the word "bound" and the 182-cell span.

---

## 6. The known reflector — why no reverse launch is needed

**The existing forward PEC-arm capture already contains the return from the bare PEC face at cell 440, with
`|Gamma| = 1` by construction.** The evidence is in the frozen record and is not inferred from the outcome:

* `PEC_FACE_CELL = 440` in the driver, commented "the bare PEC face the control arm sees";
* the driver's `predictions()` puts this station's reflected arrival at
  `t0 + (440 - 7) * spc + (440 - x) * spc`, and the recorded `t_ref` at cell 18 is `2181.899457…`, i.e. the
  frozen `t_ref_pec = 2181.9` to four decimals;
* the recorded `sign` is `-1` at all four stations, consistent with a short.

**Therefore the known-reflection referral test needs NO reverse launch and runs on records that already
exist.** Nothing has to be launched, solves nothing, measures nothing new. This is why the diagnostic can come
**first**: the referral machinery can be exercised against a reflector whose value is known before any
terminated-port geometry is attempted, and the cost of finding out that the architecture does not work is a
read of files on disk rather than a simulation campaign.

**Caveat recorded honestly, because it is the one soft joint in this section.** The npz `walls` tuple for this
arm is `['xmin', 'ymin', 'ymax']` — **it carries no `xmax` entry**, unlike the PML arm's
`['xmin', 'xmax', 'ymin', 'ymax']`. The attribution of the first return to the cell-440 face therefore rests on
`PEC_FACE_CELL`, the driver comment, and the s6 time model — **not** on the wall list, which cannot corroborate
it. The falsifier is **A4 itself**: if the first return were not the far-face return, the referred phase would
not come out at `pi` (i.e. `psi` would not be near zero after `2 beta d` is removed). A4 is Unresolved on these
records for the timing reason given in §4, so **this caveat is not closed by this diagnostic** and is carried
forward to whatever does close it. It is stated here rather than left to be discovered in review.

**What this does not cover.** The design note's reverse-illumination measurement (V2b) is the **reverse-geometry
variant** of this same test — illuminate a known wall from the far end to characterise the *source* side. It
is **not needed for the known-reflector check** described above, because that check is satisfied by the forward
return from a known short. V2b remains required for the terminated-port case, and nothing in this file
substitutes for it, shortens it, or is evidence about it.

---

## 7. Reporting — what the result record must contain

When this protocol is executed, the record must carry, in one place:

1. the **per-criterion state vector** (A1, A2, A3, A4, A5 — PASS / FAIL / UNRESOLVED, each with the number it
   was compared against and that number's provenance);
2. the **four quantities of §3.7 separately**, never combined;
3. `alpha_hat`, `SE(alpha_hat)`, `dof`, and the per-station residuals, plus the cell-18 decision (included,
   or excluded under A5 with the two `|ratio_18|` values that decided it);
4. **the operator and window actually used**, named (`O1` rectangular / `O2` Ricker taper), with `W = 273` and
   the window centres, so that a reader can reproduce the extraction without reading the code;
5. the **input sha256s** — capture `e8e7042a…` and the constants' commit — so the record is pinned;
6. the label from §4's mapping, and an explicit statement of which label was **not** reached and why;
7. any deviation taken, with its reason, placed **before** the result it affects (§5.4).

A record missing (1) or (2) is not a result under this protocol, whatever else it contains.

---

## 8. Change control

* This file is **frozen as of filing**. It is not edited — not to add a criterion, not to correct a threshold,
  not to record an outcome.
* Any change is a **`offline_referral_protocol_v2.md`**, filed beside this one. A v2 must state, per changed
  clause, **which v1 clause it supersedes** and **why the change is not a renegotiation** — i.e. what new
  information arrived that was not available at filing. "The first result disagreed with it" is not new
  information; a mis-stated constant or an arithmetic error is, and is to be named as such.
* An outcome computed under v1 stands as the v1 outcome even if v2 is later filed; v2 does not retroactively
  re-score it.
* Where a v2 is silent, this file binds.
