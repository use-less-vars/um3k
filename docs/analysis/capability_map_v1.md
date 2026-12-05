**SUPERSEDED.** This map is retained for history and must not be used as a status reference. Its summary column is dated `Code state at c43e034`, it carries no C11 or C12 row, and its C7 and C8 rows read NOT BUILT although both modules and their shared test file exist. The current census is `docs/analysis/capability_census.md`.

# Capability map v1 — prereg v6 §7 gates C1–C10 against the code at HEAD `c43e034`

Read-only factual annex. It maps each capability gate of
`docs/prereg/prereg_pulse_reflection_v6.md` §7 onto what the source tree contains at
HEAD `c43e034`, and nothing else.

**This document passes no gate and scores no gate.** Per the closing rule of v6 (`:848-851`),
"a passing code test is not a validated measurement"; the converse is also true and is the
reason this annex exists: *an absent code path is not a failed measurement, and a present one
is not a passed gate*. Every state below is a statement about source text, not about behaviour.
No code was executed to produce it.

---

## 0. State vocabulary

| State | Meaning, as used here |
|---|---|
| **EXISTS** | The code that performs the act the gate names is present, and I traced it to a driver I read. |
| **PARTIAL** | Part of what the requirement names is present and part is absent. The split is stated explicitly, with anchors, per gate. |
| **NOT BUILT** | No symbol or call performing the act was found by the searches listed in §10. "Not found" is not "proven absent outside the searched roots". |
| **NOT CHECKED** | Out of scope of this pass; listed in §11 so it can never be read as a pass. |

Two further conventions:

* Every anchor is `path:line` at `c43e034`. A line number is the line I read, not a range guess.
* Where a docstring and the code beneath it disagree, both are anchored and the disagreement is
  recorded in §5 rather than resolved here.

---

## 1. Sources read

| File | Lines | Role |
|---|---|---|
| `docs/prereg/prereg_pulse_reflection_v6.md` | 1082 | The gates. §7 heading `:666`, intro `:668-673`, gates `:675-846`, closing rule `:848-851`. |
| `emfit/ports.py` | 1918 | Ports, probe voltages, travelling-wave analysis, `beta`/line fits, station impedance, power-current check. |
| `emfit/evolve.py` | 840 | The time stepper (`step_explicit`), including the resistive-edge (`m_sigma`) branch. |
| `emfit/studies.py` | 7097 | The CW (`microstrip_wave`, `:2709`) and broadband study paths, station recording, load realisation, port drive. |
| `emfit/modal.py` | 1014 | Modal port modes, `z0_power`, station phasors, `modal_forward_backward`, two-plane modal pair. |
| `emfit/modalport.py` | 377 | Modal port (projection + soft source); its capability disclaimer `:1-19`. |
| `emfit/pml.py` | — | The absorbing layer; `_WALLS` `:121`, wall canonicalisation `:167-194`. |
| `emfit/sparams.py` | — | `check_passivity` `:342`. |
| `emfit/nearfield.py` | — | Checked for `R_src`: only `r_src` (a source radius vector) — not a resistance. |
| `tools/host/pulse-reflection/run_pulse.py` | 2838 | The pulse-reflection driver: arms, stations, raw recorder, control gate. |
| `docs/design/port_termination_design_note.md` | 1140 | Cross-checked §9 "Capability prerequisites" `:1077-1119`. |
| `docs/handover/erratum_register.md`, `docs/handover/disputed_facts_check.md` | — | Existing defect registers, cross-referenced in §5 rather than duplicated. |

**Path correction worth carrying into other documents:** the pulse driver is at
`tools/host/pulse-reflection/run_pulse.py`, **not** at the repository root. Several shorthand
citations in circulation say `run_pulse.py:<line>` without the directory.

---

## 2. Summary table

| Gate | v6 heading (line) | Requirement | Acceptance test | Code state at `c43e034` | Principal anchors |
|---|---|---|---|---|---|
| **C1** | `:675` Synchronised V and I at one station plane | `:677` | `:681` | **PARTIAL** — `V(t)` recorded per step on the pulse path; `V` **and** `I` exist together only as single-tone DFT phasors in the CW path; no same-step `I` on the pulse path | `run_pulse.py:1634`; `studies.py:4084-4085`, `:4293`; `ports.py:1737`; `modal.py:470` |
| **C2** | `:694` Modal impedance: definition, cross-section, sensitivity | `:696` | `:700` | **PARTIAL** — three definitions exist numerically and their spread is printed; the `§4.4` `d|Gamma|/dZ0` sensitivity is not implemented, and no report prints `|Gamma|` twice (once per definition) | `modal.py:61-68`, `:254`; `studies.py:5591-5605`; `ports.py:1429` |
| **C3** | `:711` Local wave separation against a KNOWN synthetic Gamma | `:713` | `:716` | **PARTIAL** — a single-plane E/H split and a two-plane voltage-only construction exist as single-tone phasors; no `(V ∓ Z0 I)/2` with `Z0` as a free argument; no three-case synthetic self-test | `modal.py:470-491`, `:507`; `ports.py:681` |
| **C4** | `:729` Phase precision, bias and uncertainty reported apart | `:731` | `:734` | **NOT BUILT** — no sub-step arrival picker, no matched filter, no fractional-delay record builder, no image-bias constant in code | 0 hits for `sub_step`, `matched_filter`, `fractional`, `3.8879` under `emfit/`; nearest: `studies.py:674-680` |
| **C5** | `:750` Settle and record-length criterion | `:752` | `:755` | **NOT BUILT (code)** — the settle lengths exist only as prose (`v6:755-756`, `v6:876-877`) and in frozen evidence; no residual estimator in code | 0 hits for `10525` under `emfit/` and `tools/host/pulse-reflection/`; `studies.py:2847-2850` |
| **C6** | `:769` Propagation-constant qualification (Level 2 prerequisite only) | `:771` | `:775` | **PARTIAL** — two-plane `beta` fit exists; `alpha` is fitted **jointly with `beta` from the same record**, which is the circular construction the gate forbids | `ports.py:861`, `:1058`, `:1001-1007` |
| **C7** | `:788` Opt-in terminated-port source with a defensible `R_src` | `:790` | `:793` | **NOT BUILT** — no `R_src`, no `port_impl`; the drive is a soft impressed current with no series impedance; default remains PEC | `studies.py:3719-3723`; `run_pulse.py:59`, `:885`; 0 hits for `port_impl` |
| **C8** | `:802` Direct measurement of source reflection at the port plane | `:804` | `:807` | **NOT BUILT** — depends on the C1 probe pair plus a known termination; what exists is a phase-only plane shift of a magnitude measured elsewhere | `studies.py:4516-4519`, `:4521-4525` |
| **C9** | `:817` PEC control re-pass under the NEW instrument | `:819` | `:822` | **PARTIAL** — the PEC arm and a control gate exist, but the gate is a magnitude band plus a sign test on the V-only recorder, i.e. the frozen-style control on the *existing* instrument | `run_pulse.py:59`, `:883-885`, `:2437`, `:2442-2449`, `:2461` |
| **C10** | `:832` PML validation | `:834` | `:838` | **PARTIAL** — absorbing layer exists and is exercised by its own arm; validation against a known load per frequency with bars, using the C1 instrument, does not exist | `pml.py:121`, `:167-194`; `run_pulse.py:59`, `:883-885`; `studies.py:2847-2850` |

Counting the table: 0 EXISTS, 6 PARTIAL, 4 NOT BUILT. No gate is dischargeable on code presence
alone — which is the expected outcome, not a finding: v6 `:848-851` forbids exactly that reading.

---

## 3. The two instrument paths

The single most load-bearing fact in this map is that there are **two recording paths**, and the
gates are written against one of them.

### 3.1 CW tone path (`microstrip_wave`, `emfit/studies.py:2709`)

At the four station columns it records a **voltage** and a **current** in the same run:

* voltage — the substrate column sum of `E_z`;
* current — `plate_current(stepper.h, cc, ix, 0, y_extent=y_half)` at each station column, taken as
  the mean of the two adjacent `x` cells (`studies.py:4084-4085`; the same construction at
  `:4099-4101`, `:4128-4130`, and at the load plane `:2513-2514`).

`plate_current` (`ports.py:395`) sums the magnetic field around the plate loop and returns amperes;
its own docstring records that `y_extent` truncates the integral at the PML, so the number is a
model quantity, not a free-space current.

Both channels are then demodulated to a single DFT bin: `i_stations` is taken from the DFT spectrum
at `studies.py:4293` (the mirrored block at `:2093` does the same for the analysis path), and
`v_stations` likewise. Downstream they are consumed by `fit_station_impedance` (`ports.py:1429`)
and `power_current_check` (`ports.py:1737`, called at `studies.py:4702-4704`).

### 3.2 Pulse path (`run_pulse.py`)

`class RawRecorder` (`:1586`, docstring `:1587-1606`) records `rec` — a summed `E_z` column per
station, per step, raw, undemodulated: `v = pl_ez[self.js, self.j_centre, :self.n_sub].sum(axis=1)`
at `:1634`. The recorder carries only `stepper.e`. **There is no `H`, and therefore no current, in
the pulse capture at all.** Its docstring states the arithmetic is a transcription of
`studies.py:4140-4156`.

Consequence, stated plainly: C1's requirement is a *same-run, same-step* `V` and `I`. On the CW
path both exist (as one bin's phasors); on the pulse path only `V` exists. Any gate whose
acceptance test needs `I(t)` on a pulse record is not merely unpassed — it has no record to run on.

---

## 4. Gate-by-gate

Each entry quotes the requirement and the acceptance test from v6 (paraphrase in the heading, with
the anchor), then states what exists, what is missing, and the state.

### C1 — Synchronised V and I at one station plane (`v6:675-692`)

*Requirement* (`:677-679`): every station plane presents `V(t)` and `I(t)` — or `E` and `H` — from
the same run, same step grid, same time origin; a plane with one probe "is not a station".
*Acceptance* (`:681-684`): sample a closed-form travelling wave with both probes and form `V/I`;
pass if the complex ratio returns the section impedance of the very cross-section sampled
(quasistatic `48.0237405 ohm`), inside a declared complex bound carried as a bar.

**Exists.** (a) `V(t)` per step at four stations on the pulse path (`run_pulse.py:1634`;
`STATIONS = (18, 60, 120, 200)` at `:56`, with the comment that 200 is the last admissible cell).
(b) `V` and `I` in the same run at one tone on the CW path (`studies.py:4084-4085`, `:4293`).
(c) The nearest thing to the acceptance test: `power_current_check` (`ports.py:1737`) takes `v`,
`i` and a reference `z0` and returns the power-current impedance `Re(V I*)/|I|²` per station plus
its ratio to `Re(z0)`, and the driver prints mean, spread and worst station (`studies.py:5591-5605`).

**Missing.** `I(t)` on the pulse path — the pulse instrument records one field. And the acceptance
test as written is a single-plane synthetic test against a *declared* section impedance; what exists
is a multi-station consistency check against the model `z0` (`MS_Z0_NOMINAL`, `studies.py:3430-3432`),
with the spread printed but no pre-declared complex bound.

**State: PARTIAL.**

### C2 — Modal impedance: definition, cross-section, sensitivity (`v6:694-709`)

*Requirement* (`:696-698`): the impedance used to form Gamma must come from the same cross-section
the probes sampled, and its definition (power-current, power-voltage, quasistatic) must be named.
*Acceptance* (`:700-703`): compute `|Gamma|` twice from one record, once per candidate impedance,
and report the pair with the induced shift from the Part 1 §4 sensitivity expression, as a complex
bar. "A single `|Gamma|` with no definition named fails by construction."

**Exists.** The definition spread is real in the code and documented: `modal.py:61-68` states the
power-current, power-voltage and quasistatic figures read 64.3839 / 66.4084 ohm on the coarse
section — a 3.06 % gap — and `PlaneMode.z0_power` (`modal.py:254-259`) says explicitly that it is
*not* the electrostatic `ModeProfile.z0`. `fit_station_impedance` (`ports.py:1429`) returns `z0`
with a `sigma_stat` + `sigma_beta` band, and `power_current_check` prints the agreement ratio.

**Missing.** The sensitivity term. `grep` for `sensitivity` under `emfit/` returns only the
`alpha`-dependence of `z0_sigma` (`studies.py:1518-1523`, `:4450-4455`) — not `d|Gamma|/dZ0`. And
no report prints `|Gamma|` twice, once per definition, side by side: `gamma_v` is formed once from
the station fit (`ports.py:1517`) and de-embedded once (`studies.py:4516-4519`).

**State: PARTIAL.**

### C3 — Local wave separation against a KNOWN synthetic Gamma (`v6:711-727`)

*Requirement* (`:713-714`): local wave separation demonstrated against a known synthetic Gamma
before any record is analysed — "the gate v1 never passed, and it is the cheapest gate in the
document". *Acceptance* (`:716-721`): three synthetic cases on the same step grid — pure forward
`Gamma = 0`; pure standing `|Gamma| = 1` at known phase; an intermediate case — each recovery
reported separately.

**Exists.** Two separation constructions, both single-tone phasor methods:
(a) `travelling_waves` (`ports.py:681`) — two planes, **voltage only**, needs `beta` supplied, and
refuses the degenerate `sin(beta d) = 0`;
(b) `modal_forward_backward` (`modal.py:470`, body `:489-491`) — splits the electric and magnetic
projections at one plane as `a_f, a_b = 0.5 (a_e ± a_h)`, exact not fitted, resting on the placed
mode's `h_y = -e_z/eta_eff` and `magnetic_norm = electric_norm/eta²`; consumed by
`modal_station_phasors` (`:430ff`) and `modal_plane_pair` (`:507ff`).

**Missing.** A separation taking `Z0` as a *free argument* — no code path was found that forms
`(V ∓ Z0 I)/2` with `Z0` supplied by the caller; the `a±` split draws `a_e, a_h` from the placed
mode's own norms instead. And the acceptance test's substrate: no synthetic three-case builder,
no closed-form incident/reflected templates laid on a step grid (`fractional`/`template`-style
searches under `emfit/` return nothing relevant).

**State: PARTIAL.**

### C4 — Phase precision, bias and uncertainty reported apart (`v6:729-747`)

*Requirement* (`:731-732`): phase accuracy demonstrated on synthetic fractional-delay records
before any record phase is quoted, bias and uncertainty as two separate numbers.
*Acceptance* (`:734-741`): build records carrying a known sub-step delay, run *the picker the
campaign intends to use*, report the mean offset (bias) and the uncertainty; the interpolation
resolution "is never an error bar"; pass if the bias-corrected uncertainty beats the strictest
admitted pair's `T_beta` (1.5960 steps peak-to-peak for 60–120; 1.1171 for 18–60).

**Exists.** Nothing that satisfies it. The nearest code is `_duct_peak` (`studies.py:674-680`) — an
`argmax` of `|trace|` inside a half-window around an expected arrival, i.e. a peak picker at **step
resolution**, in an unrelated (duct) study, with no interpolation, no matched filter and no
bias/uncertainty decomposition.

**Missing.** Everything the acceptance test needs: a sub-step picker, a matched filter, a synthetic
fractional-delay record builder, and the image-bias correction the gate makes mandatory for
real-tone records. Searches under `emfit/` (47 files) return 0 hits for `sub_step`,
`matched_filter`, `fractional`, and for the constant `3.8879` the gate cites (`v6:742`).

**State: NOT BUILT.** Note that the pulse driver's timing numbers are therefore not
"quantified with a bar" anywhere in code; the driver's `estimate_record` (`:352`) works from
peak-to-peak windows of raw voltage, not from a picked arrival.

### C5 — Settle and record-length criterion (`v6:750-767`)

*Requirement* (`:752-753`): the analysis window settled to a stated fraction of its asymptotic
value, and the truncation residual estimated and reported — "never assumed zero".
*Acceptance* (`:755-759`): print the settle lengths Part 1 §6.2 carries (10525 / 18506 / 18964
steps at the 60 / 120 / 200 GHz operating points — see §5 D4 on the unit), the window available in
steps and in time, and an estimate of the truncation residual with its bar.

**Exists.** The numbers, as prose: `v6:755-756` and `v6:876-877`, and in frozen evidence
(`evidence/phase_budget/SUMMARY.md`, per the handover registers). A qualitative residual statement
survives in a docstring: `studies.py:2847-2850` — the absorber "takes the wave down before the wall
is reached and returns only its own residual reflection, which is the 0.0075 that `abs(gamma)`
reports".

**Missing.** Any code carrying those lengths (0 hits for `10525` under `emfit/` and under
`tools/host/pulse-reflection/`) and any truncation-residual estimator with a bar. The 0.0075 is a
number printed from a run, not a bounded residual with an uncertainty.

**State: NOT BUILT (code); prose only.**

### C6 — Propagation-constant qualification (`v6:769-785`)

*Requirement* (`:771-772`): Level 2 requires a propagation constant qualified by a route
independent of the reflection record being referred — "alpha and beta each measured with
uncertainty, not jointly fitted out of the same data".
*Acceptance* (`:775-779`): `beta` from two-plane phase progression, `alpha` from a transmission or
calorimetric route, each with a bar, then compare the fitted `alpha_hat` against them; `dof` and
`chi-squared` printed with every fit.
*Passing does NOT license* (`:783-785`) names the forbidden construction explicitly: "a joint fit of
alpha from a reflection-only record", with the frozen numbers `alpha_hat = −16.015911 ± 0.907628 m⁻¹`,
`chi2/dof 6.62634 on dof 1 against 3`.

**Exists.** `fit_beta` (`ports.py:861`) — two-plane phase progression for `beta`. `fit_line`
(`ports.py:1058`) — a **joint** Levenberg-Marquardt fit of `[Re A, Im A, (Re B, Im B), alpha, beta]`
on the analytic Jacobian, which reports `alpha_sigma`, `beta_sigma` and the correlation coefficient
`rho(alpha, beta)`, and whose docstring (`:1001-1007`) explains that fitting `alpha` any other way
would quote an uncertainty ignoring its correlation with `beta`. The code is candid about this;
the point for this map is that this route is the one C6 forbids, not the one it demands.

**Missing.** An `alpha` route independent of the referral record, wired with a bar and compared
against the fitted `alpha_hat`. `transmission` (`ports.py:745`) provides a two-plane amplitude
ratio that could serve; whether any study path uses it as a C6-style independent qualification is
**not checked** (§11).

**State: PARTIAL.**

### C7 — Opt-in terminated-port source with a defensible `R_src` (`v6:788-800`)

*Requirement* (`:790-791`): the terminated-port source is opt-in, its `R_src` justified by a number,
a physical basis and an uncertainty; "the default remains PEC".
*Acceptance* (`:793-796`): print `R_src` with a bar and its basis; run the same case with the PEC
default and print the shift in `|Gamma|` between them, as its own term.

**Exists.** The PEC default, and only that: `ARM_PEC = "pecref"` (`run_pulse.py:59`), with
`ARM_WALLS[ARM_PEC] = ("xmin", "ymin", "ymax")` (`:885`) — i.e. the reference arm keeps the `xmax`
PEC wall. The drive itself is a soft **impressed current** with no series impedance:
`_drive_lumped` (`studies.py:3719`, docstring "the port column's soft current") writes
`current[port_edges] = value * launch_profile` (`:3723`) into the Ampere slot.

**Missing.** Both halves of the gate: `R_src` (under `emfit/` the only matches are `r_src`, a source
radius vector in `nearfield.py`) and `port_impl` (0 hits across the 47 files searched), and the
paired PEC-default / terminated print with the `|Gamma|` shift. `docs/design/port_termination_design_note.md:1078`
already records the same state: "SPECIFIED, NOT BUILT".

**State: NOT BUILT.**

A related capability is genuinely present and should not be confused with `R_src`: the discrete
model *can* hold a resistive edge, `m_sigma`. `evolve.py` applies the trapezoidal loss branch
`e = (e·loss_num + ce)·loss_den` with `loss_num = m_eps/dt − 0.5 m_sigma`, `loss_den = 1/(m_eps/dt
+ 0.5 m_sigma)` (`:509-512`, applied `:130`), and `studies.py` realises a load as
`sigma[edges] += 1/(edges.size·load.value)` (`:3242`, threaded as `m_sigma` at `:3254`, `:3353`).
So a load *termination* exists; a source *resistance* does not. This is also why `ports.py:8-9`
("only knows how to pin PEC constraints", "there is no resistive edge in the discrete model to
divide by") is stale — see §5 D1.

### C8 — Direct measurement of source reflection at the port plane (`v6:802-815`)

*Requirement* (`:804-805`): the source reflection at the port plane measured directly, with
uncertainty, "never inferred from a fit residual".
*Acceptance* (`:807-810`): drive the source into a known termination at the port plane and measure
the reflected wave **at that plane with the C1 probe pair**; report magnitude and phase with bars
and name the record.

**Exists.** A de-embedding of a station-fit reflection to the port plane:
`x_port = ix_port·cell`, `deembed_distance = station_x[0] − x_port` (`studies.py:4514-4515`), then
`deembed_reflection(gamma_measured, beta, deembed_distance)` (`:4516-4517`), with an assertion that
the plane shift cannot change the magnitude (`:4521-4525`). The port plane is a node layer, "the
same plane the lumped port drives, so nothing has to be interpolated" (`:4511-4513`).

**Missing.** The measurement the gate asks for. This construction *moves* a reflection measured at a
station; it does not measure a source reflection at the port plane with a probe pair, and it cannot
— `ix_port` is a local of the study (`studies.py:3158`), so the port plane is not a place a station
probe exists, and the pulse path has no `I` channel at all (§3.2).

**State: NOT BUILT** (the prerequisite C1 pair is itself PARTIAL).

### C9 — PEC control re-pass under the NEW instrument (`v6:817-830`)

*Requirement* (`:819-820`): the PEC control — `|Gamma| = 1`, `phase = pi` — re-passed under the new
acquisition path; "not inherited from the frozen runs".
*Acceptance* (`:822-825`): run the short-circuit control on the new path, report `|Gamma|` **and
phase** with bars against the ideal values, and print the frozen control numbers beside it as
context only.

**Exists.** The control arm and a control gate:
`ARM_PML, ARM_PEC = "pml", "pecref"` with the comment "arms differ ONLY in the xmax layer"
(`run_pulse.py:59`), `ARM_WALLS` (`:883-885`), `CONTROL_LO, CONTROL_HI, CONTROL_SIGN, CONTROL_NEED
= 0.80, 1.25, −1, 3` (`:2437`), `control_gate` (`:2442-2449`, "s9 STEP 0: |Gamma| in [0.80, 1.25]
with sign −1 at 3 or more of the 4 stations"), and per-station `control_ok` (`:2461`).

**Missing.** Phase. The existing gate is a magnitude band plus a sign test computed from
`A_inc_pp`/`A_ref_pp` on the V-only recorder (`station_rows` `:2456ff`) — no phase value, no bars,
and a 0.80–1.25 band rather than `|Gamma| = 1 ± bar`. In v6's terms this is the frozen-style
control re-run on the existing instrument, which is precisely what `:820` and `:829-830` say cannot
be inherited as evidence for the new path.

**State: PARTIAL.**

### C10 — PML validation (`v6:832-846`)

*Requirement* (`:834-836`): any absorbing-boundary claim requires validation of the boundary's
reflection against a known load over a stated band, with uncertainty; no PML claim before it passes;
and the gate is "gated behind C1–C9 because the residual is measured with the very instrument those
gates qualify".
*Acceptance* (`:838-840`): place a known load, run with the absorbing boundary in place, report the
residual reflection **per frequency across the stated band with bars**.

**Exists.** The layer and its arm: `emfit/pml.py` (`_WALLS` `:121`, canonical wall sets `:167-194`),
the `pml` arm in the driver (`run_pulse.py:59`, `:883`), and the design statement in
`studies.py:2841-2850` — the top face is not a lid but `n_top` cells of matched layer, and the
guided mode is terminated by the absorber whose residual is the 0.0075 that `abs(gamma)` reports.

**Missing.** The validation. Nothing reports a residual reflection per frequency over a band with
bars against a known load, and by v6's own construction it cannot before C1–C9 qualify the
instrument that would measure it.

**State: PARTIAL.**

---

## 5. Defects found while mapping (documentation against code)

These are recorded, not resolved. None is a physics claim.

**D1 — stale capability claim in the ports module docstring.** `emfit/ports.py:8-9` says the stepper
"only knows how to pin PEC constraints" and "there is no resistive edge in the discrete model to
divide by". Both are stale at `c43e034`: `evolve.py:509-512`/`:130` implement the trapezoidal
`m_sigma` branch and `studies.py:3242`/`:3254`/`:3353` realise a load as a resistive edge. A reader
who trusts the docstring will conclude a load termination is impossible, contrary to §4 C7 above.

**D2 — a factor of two in a local variable, correct in the result.** `power_current_check`
docstring states `P = Re(V conj(I))/2` (`ports.py:1743`); the code computes
`power = np.real(v * np.conj(i))` with **no** ½ (`:1792`) and then `z0_power = power/|I|²` (`:1793`),
`ratio = power/(|I|² Re z0)` (`:1794`). The arithmetic is self-consistent because the power–current
impedance is `P/(|I|²/2) = 2P/|I|² = Re(V I*)/|I|²`: the missing ½ in the numerator cancels the ½
implied by the definition, so `z0_power` comes out as `Z_pi`, not `2 Z_pi`. The hazard is the name:
`power` in code is `2P`, and any future use of that local as a power would be out by a factor of
two. The docstring's own ½ is a description of the physics, not of the variable.

**D3 — cross-reference mismatch on `C6`.** `v6:401-404` (GATE G-gamma) forbids Level 2 "until the
capability identified as `C6` in Part 2 §7 (\"gamma qualification\") has passed"; Part 2's C6 heading
at `v6:769` is "Propagation-constant qualification (Level 2 prerequisite only)". The same section
prescribes the remedy — "If Part 2 renumbers, the cross-reference is corrected by a v7-style file,
never silently reinterpreted" (`v6:407-408`) — and no such correction exists at `c43e034`. The two
readings of G-gamma's condition are not equivalent: one forbids Level 2 until a gamma is
*qualified*, the other until a *propagation constant* is qualified by an independent route.

**D4 — the `GHz` unit defect (already registered; cross-referenced, not re-discovered).** Nine `GHz`
occurrences in v6 attach a frequency unit to numerals that are step counts or station-pair cell
indices: `:477` (table header "| Pair (GHz) |"), `:572-576`, `:648-649`, `:756`, `:877`. The three
correct occurrences are the pulse frequency itself (`:464`, `:470`, `:646`). This is already in
`docs/handover/erratum_register.md:118-127` and `docs/handover/disputed_facts_check.md:23-29`
(E2), including the same line list; it is repeated here only because C5's acceptance test (`:756`)
is one of the affected lines and a capability map that quoted it verbatim without a flag would
propagate the defect. **Nothing new is claimed here about D4.**

**D5 — a citation naming a file that does not exist at that path.** The source table at `v6:64`
cites `docs/report/offline_referral_result_v1.md` "(+ `.json`)". `docs/report/` contains
`offline_referral_result_v1.md` and no `.json` (glob); the JSON lives at
`evidence/referral_diagnostic/offline_referral_result_v1.json` and is cited correctly in §2.1
provenance at `v6:143-144`. The `(+ .json)` at `:64` is the stray.

**D6 — "no absorbing port" (adjudication, not an error claim).** `emfit/modalport.py:15-19` states
"there is no absorbing port in this codebase, so a wave travelling back down the line reflects off
the port plane". Read against the existence of `emfit/pml.py` and the `pml` arm, the sentence can
look contradicted. It is not the same claim: the volume absorber exists, a *reflection-free port
object* does not (see §4 C7's `_drive_lumped`). The wording is nevertheless the kind that survives
into a citation stripped of its context; flagged for the docstring owner, with no state attached.

---

## 6. Cross-check against `docs/design/port_termination_design_note.md` §9

That section (`:1077-1119`) already carries a six-row capability table with its own "State today"
column. Where the two overlap, this map **agrees** and adds line anchors:

| Design note row | Design note state | Agreement |
|---|---|---|
| Matched source termination with defined `R_src` | SPECIFIED, NOT BUILT; no `R_src`/`port_impl` symbol in `emfit/`, `src/`, `tools/` | Consistent with §4 C7. The design note's search covers `src/` and `tools/`; this pass searched `emfit/` only (§11). |
| Port-current recorder | NOT BUILT; recorder stores a summed `E_z` column (`run_pulse.py:1619`, `:1634`) | Consistent with §3.2. I anchored `:1634` (the sum) and `:1586-1606` (the class); `:1619` itself I did not open. |
| Time-domain incident/reflected split | PARTLY; only a single-tone cavity standing wave de-embedded to the port plane (`studies.py:4517-4519`) | Consistent with §4 C8. |
| Matched-filter arrival picker, sub-step | NOT BUILT | Consistent with §4 C4 (0 search hits). |
| Arrival-time/path-length fit | NOT BUILT | Consistent with §4 C4; I did not search for a delay-versus-station fit separately. |
| Port position movable to the far end | BLOCKED; `microstrip_wave` (`studies.py:2709`) takes no port-position argument, `ix_port` is a local at `:3158` | Confirmed: `def microstrip_wave` at `:2709`, `ix_port = n_pml + n_ref` at `:3158` as a local ("node layer of the port plane"). |

One difference of framing worth recording: the design note's second table requires that each
capability "gets its own acceptance test, stated on the physical quantity the protocol will actually
use, and none of them is the existence of the object that implements it". That is the same rule as
v6's closing rule (`v6:848-851`), and it is why the state vocabulary in §0 is deliberately about
*presence of source text* and never about passing.

---

## 7. What the states license, and what they do not

* **A `NOT BUILT` state is the strongest statement in this document**, because it rests on absence
  of a symbol or call in a bounded search (§10). It means a protocol step has nothing to run on. It
  does not mean the step is impossible or that anyone claimed it existed.
* **A `PARTIAL` state means a gate cannot be discharged as written**, even where a nearby existing
  construction looks like it. C3's `a±` split and C8's `gamma_port` are the two clearest cases: both
  return numbers of the right shape and answer a different question.
* **No state here should be cited as a gate outcome.** v6 `:848-851`: a gate passes "only when that
  procedure runs on a record and the outcome is reported — record named, numbers printed, bars
  attached".

---

## 8. Reads that would change the map

Recorded so a later reader knows what this pass did *not* settle:

1. If a study path uses `ports.transmission` (`:745`) as an independent `alpha` route with a bar
   compared against `alpha_hat`, C6 moves toward EXISTS.
2. If any `tools/` driver outside `tools/host/pulse-reflection/run_pulse.py` records a current
   channel on a pulse grid, C1's pulse-path half changes. Only that one driver was read here.
3. If `src/` carries a port implementation symbol, C7 changes. The design note's search says it does
   not; this pass did not search `src/`.

---

## 9. Reproduction

Read-only, no execution. Each state in §2 is backed by one of these:

| Claim | Check |
|---|---|
| V at four stations per step on the pulse path | `tools/host/pulse-reflection/run_pulse.py:56`, `:1586-1606`, `:1634` |
| V and I in one CW run, one tone | `emfit/studies.py:4084-4085`, `:4293`; `emfit/ports.py:395` |
| Power/current impedance check | `emfit/ports.py:1737-1795`; `emfit/studies.py:4702-4704`, `:5591-5605` |
| Three Z0 definitions and their 3.06 % gap | `emfit/modal.py:61-68`, `:254-259` |
| Single-plane E/H split | `emfit/modal.py:470-491`, `:430ff`, `:507ff` |
| No sub-step picker / matched filter | literal search under `emfit/` for `sub_step`, `matched_filter`, `fractional`, `3.8879`: 0 hits in 47 files |
| Settle lengths absent from code | literal search for `10525` under `emfit/` and `tools/host/pulse-reflection/`: 0 hits |
| `alpha` fitted jointly from the reflection record | `emfit/ports.py:1058`, `:1001-1007` |
| No `R_src` / `port_impl` | `R_src` → only `r_src` in `emfit/nearfield.py`; `port_impl` → 0 hits in `emfit/` |
| Resistive edge does exist in the stepper | `emfit/evolve.py:509-512`, `:130`; `emfit/studies.py:3242`, `:3254`, `:3353` |
| PEC control arm and control gate | `run_pulse.py:59`, `:883-885`, `:2437`, `:2442-2449`, `:2461` |
| PML layer and arm | `emfit/pml.py:121`, `:167-194`; `run_pulse.py:59`, `:883`; `emfit/studies.py:2847-2850` |
| Gates' own text and line numbers | `docs/prereg/prereg_pulse_reflection_v6.md:666-851` |

---

## 10. Search roots used

`emfit/` (47 files) for symbol scans; `tools/host/pulse-reflection/` (15 files);
`docs/report/` and `evidence/referral_diagnostic/` by glob; `docs/prereg/`, `docs/handover/`,
`docs/design/` by targeted read. Nothing outside these roots was searched. No test was run and no
model was executed; this annex makes no claim about behaviour, only about source text.

---

## 11. NOT CHECKED

Listed so that silence here is never read as a pass.

1. `src/` and any package outside `emfit/` and `tools/host/pulse-reflection/` — including the
   design note's claim that `R_src`/`port_impl` are absent there too.
2. Callers of `ports.transmission` (`:745`) and of `modal.modal_forward_backward` (`:470`) — the
   functions exist; which studies use them, and whether any use is a C6-style independent
   qualification, was not traced.
3. Whether the constant `48.0237405` ohm (C1's acceptance target, `v6:683`) appears anywhere in
   code. C1's state does not depend on it; the acceptance test's target being absent from code
   would be an additional fact, not a different state.
4. `run_pulse.py:1619` (cited by the design note for the recorder's `rec`); I anchored the class
   docstring, the reshape and the sum at `:1634`, not that line.
5. Any behaviour, numerics, or convergence — nothing was executed. In particular the 0.0075
   residual at `studies.py:2850` is quoted as a docstring statement, not reproduced.
6. `evidence/` beyond confirming that `evidence/referral_diagnostic/` holds `SUMMARY.md` and
   `offline_referral_result_v1.json`; the frozen numbers themselves were not re-read.

---

## 12. Provenance

Prepared read-only at HEAD `c43e034`. Written to `docs/analysis/capability_map_v1.md`; **left
uncommitted**. No file outside this one was created or modified, and `docs/analysis/` was created
for it. The prereg was not edited: the defects in §5 are recorded here rather than fixed there,
because a capability annex that silently repairs the document it maps would hide the repair from
the erratum register.
