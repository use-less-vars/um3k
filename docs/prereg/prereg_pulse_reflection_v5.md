# Pre-registration v5 — pulse-reflection control: matched source termination + first-return estimator

**Status: PROPOSED. FROZEN. Awaiting theory-engineer approval. NOT EXECUTED — nothing in this document has
been run.** No terminated configuration exists: there is no capture, no result json and no number from a
`port_impl = 2` run anywhere below. Every figure is (i) quoted from the existing record with its path, (ii)
closed-form from the frozen constants, or (iii) marked **NOT ESTABLISHED** with the test that establishes it.

**Status of the instrument, before anything is quoted.** Nothing has been run since commit `a9bf8b4`, and no
tracked file but the design note has changed since it, so the frozen constants behind every number below
(`run_pulse.py:45-61`) are the ones that commit carries. The one control run that exists **FAILED its gate**:
two of the four stations fell inside the magnitude band, both are in the table below with their numbers, and
that record is **not withdrawn, not re-scored and not edited** here. The instrument is therefore **unproven**,
**no cross-arm outcome is claimed** anywhere in this document, and this file governs a **future** run: it
reports none and predicts none. The failing station pattern is evidence about the **instrument** — about what
the source and the estimator did — and **not** about the PML, from which nothing follows in either direction.
The incident amplitude was **bit-identical across the two arms** (worst relative difference **0.0000**,
`pulse_summary.json` → `a_inc.worst_rel_diff`), so the cross-arm comparison the design rests on remains
legitimate even though the control failed: what is missing is a passing control, not a valid ratio between the
arms. **A fresh control run is required before any PML-arm result is scored.**

Authority: `docs/design/port_termination_design_note.md` (980 lines, uncommitted working-tree state). Its §1
(the recurrence behind `q_echo`, and the arrival-time discriminator), §5 (R_src, E1/E2 and E3), §6 (`q_echo`
versus `Gamma_src`, and V2b by reverse illumination), §9 (V1..V6, the background protocol, **G1**, and the
capability prerequisites) and §10 (open items) are the authoritative content. Where this file needs one of
their results it **cites the section and does not restate the derivation**; where it states a number, that
number is quoted from the section it names or computed here from the frozen constants with the arithmetic
shown. Where this file departs from that authority the departure is named in place.

| Item | Value |
|---|---|
| Document version | **v5** |
| Supersedes | **v4** (`docs/prereg/prereg_pulse_reflection_v4.md`). **v4 is unmodified: it stands at its committed state, byte-identical to the blob committed at `a9bf8b4`, and remains the record of what was filed.** Nothing in it is edited, withdrawn, re-scored or softened by this filing, and v5 is a **new file, not an edit to v4** (v2 §14: "Amendments require a new file, not an edit"). **What happened, stated plainly because the first attempt was the wrong instrument:** the second review round was **first drafted as in-place edits to v4**. An amendment written over the filed text cannot afterwards be told apart from a protocol adjusted to its outcome, so those edits were **never committed and are not in v4**; v4 was left as filed and the amended text is filed **here**, which is why this file exists. The record therefore shows v4 exactly as filed and v5 as a dated supersession, not v4 silently rewritten. Where v5 is silent, v4 binds, then v3 (`tools/host/pulse-reflection/prereg_pulse_reflection_v3.md`), then v2, then v1. |
| Incorporates | **the second theory-review round**: rulings **R1–R6** and **Additions A/B**, recorded in the amendment record below as A1–A8, one clause per line. |
| Amendment grounds | **No simulation has been run under v4.** The last commit is `a9bf8b4` and nothing has been launched since it: no capture, result json or log in `tools/host/pulse-reflection/out/` postdates that commit. **No data exists.** That directory holds the failed control's `pecref` and `pml` arms and nothing else — there is no `port_impl = 2` capture, no terminated-port trace and no reverse-geometry record anywhere. **The frozen constants are unchanged.** `run_pulse.py:45-61` carries no uncommitted change and no commit has touched it since `a9bf8b4`. **Nothing in v4 has been scored.** The one control run failed its gate — `"status": "control-failed"`, `"instrument": "unproven"`, `"pml_outcome_claimed": false`, 2 of 4 stations inside the band — so no outcome under v4 was computed, quoted or accepted and no criterion in it was exercised against a record. **It follows, and is stated as the operative fact: v5 is filed BEFORE any run whose outcome it will score.** |
| v3's verdict | **Stands. FAILED.** The PEC-referenced control returned **2 of 4** stations inside [0.80, 1.25] with sign −1. That verdict is not revisited, not re-scored and not softened here. |
| Record of the failure | `tools/host/pulse-reflection/out/pulse_summary.json`: `"status": "control-failed"`, `"instrument": "unproven"`, `"pml_outcome_claimed": false`, `"control": {"stations_ok": 2, "cells_ok": [120, 200], "lo": 0.8, "hi": 1.25, "need": 3, "sign": -1, "passed": false}` |
| Frozen at | **this text, as of filing.** Any later change is a **v6 file**, never an edit to this one. Stated once, here: **this row is the freeze rule that governs this file.** |
| Approval | none. This file requires theory-engineer approval before any code is written against it. |
| Execution | none, and none may be launched until P1..P6 (§3) are reported and G1 (§5) is evaluated. |
| Filing | v1..v3 live in `tools/host/pulse-reflection/`; v4 and v5 are filed in `docs/prereg/`, v5 beside the v4 it supersedes. Same document family, one series. |

The failed control's own numbers, cell by cell, from the `pecref` entries of that json — the numbers v5 has to
beat without touching a single one of the criteria:

| Station (cell) | \|Gamma\| (`gamma`) | sign | inside [0.80, 1.25] | A_inc_pp | A_ref_pp |
|---|---|---|---|---|---|
| 18 | 1.257174976186466 | −1 | no — high by 0.0072 | 1432.1524919160142 | 1800.4662749199028 |
| 60 | 0.7530295997727323 | −1 | no — low by 0.047 | 1400.360599604269 | 1054.5129818575062 |
| 120 | 0.8836791538905524 | −1 | yes | 1370.3473918169345 | 1210.947423736914 |
| 200 | 0.9136310198676598 | −1 | yes | 1345.0253042373683 | 1228.8568404581963 |

Capture provenance of that run, retained as the baseline this protocol is measured against: `nsteps` 3200, `dt`
5.084199652082656e-13, sha256 `e8e7042a…` (pecref) / `f11f7c6b…` (pml), cross-arm `A_inc` worst relative
difference **0.0000** (`pulse_summary.json` → `a_inc.worst_rel_diff`).

### Amendment record — v4 → v5

One clause per line. Each row names what the second theory-review round changed against v4 and where in this
file it binds; the body below is v4's text carried over unchanged apart from these clauses.

| # | Change | What it now says | Where |
|---|---|---|---|
| **A1** | **G1 made conjunctive, with an explicit sign prohibition** | Every station must satisfy **both** `|Gamma|` inside [0.80, 1.25] **and** sign −1; the two are never traded, and magnitude, sign and joint counts are printed separately. An all-inverted set is recorded as a **polarity or convention defect in the instrument** — never as a physics result — and still **FAILS**. The sign is **never reversed**, not globally, not per station, not post hoc. | §5 |
| **A2** | **E3 demoted to a one-sided check, with its blind spot stated** | E3 is **not a third estimator** and **not the other side of a band**: it is a parallel-plate analytic **upper bound** (fringing omitted), read as `Z0_measured ≤ E3 × 1.02` with the 2 % being **estimator slack only**. The blind spot is stated rather than left for the reader — a **joint LOW bias shared by E1 and E2** passes a one-sided upper-bound check by construction — so E1, E2 and E3 together establish **no two-sided interval**, a fringing correction is **never** turned into a lower bound, and the acceptance language is downgraded accordingly. | §3 P1, and the paragraph following it |
| **A3** | **V2b is a reverse-illumination measurement** | `Gamma_src` is measured with the cell-7 termination **in place and passive** and its ordinary excitation **disabled**, by injecting a known mode **from the line side toward the termination** and separating incident from reflected at probe planes referred to the port plane. The forward geometry **cannot** do this and is not an alternative: there nothing returns toward the source plane, so the source's own termination is never exercised. | §3 P2 |
| **A4** | **The echo-recurrence constraint; `q_echo` on the PEC arm only** | `q_echo = |a_2|/|a_1|` is named `q_echo` and **never** `Gamma_src`; it is a **lower bound**, `q_echo = |Gamma_src|·|G(2d)|` with `|Lambda| ≤ 1`, and in the PEC arm the far-end reflection **cancels** because both returns carry exactly one wall bounce. The PML arm has **no echo train**, hence **no `q_echo`**: the ratio test is **PEC-arm only** and must not be listed as arm-symmetric, cross-arm, or one arm corroborating the other. | §4 items 9 and 13, §5 V2 |
| **A5** | **The amplitude discriminator demoted; arrival time preregistered** | Attribution is settled by **arrival time against station position**, with three candidate laws and their slopes — **+3.526** port plane, **−3.526** far plane, **0** no reflection — fixed **before any record exists**. Amplitude decay becomes **supporting evidence only** and is admissible solely after the line's own **0.939 over 182 cells** is divided out; it is never the sole basis at any station. The ~21-step separation of the two reflection candidates is recorded in advance as an **expected null** for timing alone, which is why the geometry-change discriminator is required. | §6, "The arrival-time discriminator" |
| **A6** | **Unresolved readings named, and the stored fit made conditional** | The cell-60 echo spacing is carried as **three distinct readings** — **231** matched filter, **224** envelope peak-pick, **236** an older unvalidated figure — reported as three, **never averaged**, with 236 setting nothing. Cell 18 is **unresolved on this protocol's own terms** and reported as an upper bound, not resolved by a reading. A **stored two-lobe fit is required only if** a window or a fit seed uses that separation; nothing else consumes it. | §4 items 11 and 12 |
| **A7** | **Capability prerequisites, stated as blockers rather than risks** | Six capabilities are named, each a thing the tool has or has not. A protocol built on a missing one **does not fail — it does not run**, which is why this document cannot be executed today. | §3, "Capability prerequisites" |
| **A8** | **The status clause** | **PROPOSED, FROZEN, NOT EXECUTED**: nothing in this file has been run, the existing control run **FAILED its gate**, the instrument is therefore **unproven**, **no cross-arm outcome is claimed** anywhere, and the failing station pattern is evidence about the **instrument** — not about the PML, from which nothing follows in either direction. | Header |

One item below is **not** a review-round change: v5 additionally settles the referral-pair tolerance the freeze
rule requires, and finds it **NOT ESTABLISHED** — a required check whose tolerance is unset, with V2b's outcome
capped at an unresolved upper bound until it is (§3).

One **correction** is likewise not a review-round change, and is recorded rather than silently repaired: the
header's account of how v4 and this file relate. The amended text was first drafted as in-place edits to v4;
those edits were never committed and are not in v4, which stands at its committed state, so the header states
what happened rather than leaving a reader to reconstruct it from history. Nothing else was altered: **the body
is v4's text line for line**, plus the amendment rows above, the referral-tolerance block in §3, and the header
rows that name this file v5.

## 1. Inherited unchanged from the failed control

Every row below is carried over **verbatim** from the failed control and is **NOT renegotiable in v5**. The
table exists so that "the goalposts moved" can be checked by reading instead of by trusting.

| # | Inherited item | Value carried over | Anchor |
|---|---|---|---|
| I1 | Station set | cells **{18, 60, 120, 200}** — no station added, dropped or replaced | `run_pulse.py:56` `STATIONS = (18, 60, 120, 200)`; v2 §6 |
| I2 | Pass window | \|Gamma\| inside **[0.80, 1.25]** | `pulse_summary.json` `control.lo` 0.8, `control.hi` 1.25 |
| I3 | Sign | **−1** at every station | `control.sign` −1; all four `pecref` `sign` fields −1 |
| I4 | Count | at least **3 of the 4** stations satisfy **both** conditions | `control.need` 3, `control.n_stations` 4 |
| I5 | Arm symmetry | both arms use the **identical** source and the **identical** termination | design note §7 point 4; v2 §7 |
| I6 | Cross-arm A_inc | agreement tolerance **0.10**; a larger disagreement voids the comparison, it does not get a correction | `pulse_summary.json` `a_inc.tol` 0.1 |
| I7 | PML licence | **no PML outcome** of any kind unless the control gate passes | `pulse_summary.json` `rules["s9.step0"]`; v2 §9 STEP 0 |
| I8 | Scoring form | \|Gamma\| reported **per station**, the four compared — never averaged into one number | v2 §8 step 9 |

Nothing in §2 changes any row of this table. §2 changes what is *launched*, what is *stored*, and what is
*fitted*; I1..I8 are the criteria those changes must still be scored against, unchanged.

## 2. Declared deviations from v3

| # | v3 (as frozen) | v5 (this protocol) | Reason | Consequence / admissibility |
|---|---|---|---|---|
| D1 | launch is a **soft edge-current source** — infinite internal impedance, i.e. an **open circuit to a returning wave** (`emfit/studies.py:3719-3723`, `emfit/modalport.py:15-17`) | launch becomes a **matched source termination**: the same soft current in parallel with a shunt conductance `1/R_src` spread over `port_edges`, opt-in as **`port_impl = 2`** | an infinite-impedance source re-launches every returning wave; the pecref record's 1.257/0.753/0.884/0.914 is a **source artefact**, not a boundary measurement (design note §1, §2, §3) | results are **not interchangeable** with legacy soft-source artefacts. Every npz and json carries `port_impl` and `R_src` (design note §8). A result that cannot name its port implementation is admissible for nothing here. |
| D2 | estimator is a **broad-window peak-to-peak ratio**: max−min over ±268 steps around a predicted arrival, sign from the whole-window inner product (v2 §8 steps 4–6) | estimator becomes an **arrival decomposition of the FIRST return**: least squares onto shifted copies of the station's own incident template; reports `Gamma_first = \|a_1\|/A_inc`, `sign(a_1)`, and `q_echo` (§4) | a ±268 window cannot separate two packets; one number cannot say which arrival it measured | \|Gamma_first\| is a **modelled** amplitude with a residual gate (§4 step 10) and an UNRESOLVED-ARRIVAL rule (§4 step 11). A station that does not clear those is reported unresolved, never fitted. |
| D3 | recorder stores **voltages only** — `rec` of shape (3200, 4) (design note §5, last paragraph of the estimator section) | recorder **gains a port-current series** `i`, shape (3200, 4), same stations, same step numbering | E1/E2 in P1 are a ratio of V to I at the same steps; the v3 capture carries no current at all | this is a **required extension and a work item, not an assumption**. P1 and P4 cannot be satisfied until it exists (design note §10, "The port current recorder extension"). |
| D4 | no impedance anywhere: nothing divides by `z0`; the "50 ohm" is a carried label (`emfit/ports.py:201` `z0: float = 50.0`; `emfit/studies.py:1228` `MS_Z0_NOMINAL = 50.0`) | **Z0 is measured** over the pulse band by E1/E2 with E3 as a one-sided scale anchor, then R_src is the band-weighted fit (design note §5) | the label is a placeholder with no relation to this line; the design note computes E3 ≈ 101.78 ohm, roughly twice it | the 50-ohm label is **never** the termination value, never an acceptance and never a sanity check on the measured Z0. The measured value carries its uncertainty **and** its E1−E2 spread or it is not a report. |
| D5 | incident packets bit-comparable with legacy artefacts | incident packets are **not** bit-comparable with v3 | a shunt conductance at the port edges **is** a source with finite internal impedance: the current divides between R_src and the line, so the **delivered amplitude necessarily drops** even though the ratio Gamma is unaffected (design note §3, point 1) | the v3-vs-v4 incident comparison is **SHAPE-ONLY, after a free scale factor**: least-squares residual ≤ **5 %** of packet peak, in-band FFT magnitude within **2 %** after the same scale (design note §9 V3). The **absolute** amplitude drop versus v3 is reported as a declared deviation. Absolute identity is **not** required — requiring it would be physically wrong. |
| D6 | v3 A1 **withdrew** the ±268/±280 peak search: `p_inc = round(t_inc)` from the closed-form prediction, no search | arrival **is located**, by matched-filtering the record against the launch profile and taking the peak (§4 step 3) | the decomposition needs a template-referenced origin; the template is cut from the record itself, so its position cannot be taken on faith | `t_inc` is a **measured** integer step and is reported. A_inc keeps v3's ±268 **peak-to-peak definition** so the quoted number stays comparable to the baseline table above. |
| D7 | v3 A4 gates measurability on the derived `resolution` (max of PRE floor, POST floor, analytic cross_leak) against R1 = 0.0316 | reportability is governed by the **measured** background of P5 (5× rule) and the derived limit **u_est/3** from P6 | the v3 floors are analytic and were never measured on a terminated record; the legacy 1.3e-4 is a v1 number (design note refinement D) | v3's `resolution` stays in the json as a **cross-check number only**. It sets no threshold here, and neither does the legacy 1.3e-4. |

## 3. Preconditions P1..P6

**Every row carries the same clause: if violated, STOP and report — do not run the control.** A precondition is
not a result and passing one licenses no PML statement (design note §9, opening).

| ID | Precondition | Numeric acceptance | If violated |
|---|---|---|---|
| **P1** | **Z0 established.** Measure the modal characteristic impedance over the pulse band with E1 (spectral ratio) and E2 (power-current) in the **PML-arm geometry with the legacy source** — terminating first would make the measurement circular — with E3 (analytic anchor ≈ 101.78 ohm) as a one-sided scale check | (a) E1 vs E2 within **5 %** across the pulse band, **two-sided**; (b) `Z0_measured ≤ E3 × 1.02` — **one-sided, 2 % estimator slack only, not a fringing allowance**; (c) the **synthetic estimator self-test** passes: `I = 1` (peak), `V = Z0·I` at one bin through the real phasor accumulation, **both** estimators returning that Z0 to within **1 %** and **not** `2·Z0` and **not** `Z0/2`, at scale factors 1 and 2 (a factor-of-two failure is a **convention bug, never a physics result**) | **STOP** and escalate. If E1 and E2 disagree the mode is not quasi-TEM in the sense the termination requires; if `Z0_measured` exceeds E3 by more than 2 % the scale is wrong in the one way E1/E2 agreement cannot see. No R_src is quoted from either number alone. |
| **P2** | **Source reflection, by reverse illumination.** **V2b** is a **reverse-illumination** measurement of `Gamma_src` (design note §6, §9 V2b): the DUT termination at cell 7 stays **in place and passive**, its ordinary excitation is **disabled**, a known mode is injected **from the line side toward the termination**, and the incident and reflected packets are separated at probe planes and referred to the port reference plane, giving `Gamma_src = A_out / A_in`. The forward geometry cannot do this job and is not an alternative to it: there the source launches from the port **toward the far end** and the PML absorbs what arrives, so nothing returns toward the source plane at all and the source's own termination is never exercised | `\|Gamma_src\| ≤ 0.05` at cells **60, 120, 200** (cell 18 is reported under V5, not folded in), **and** each value ≥ **5× that run's measured background** (P5). Where the return sits **below** the measured background the honest outcome is the upper bound `not resolved: r < X`, recorded **as an upper bound** — that is acceptable and is not a pass | **STOP** if a **resolved** return exceeds 0.05: the source is not matched and the control would be measuring the source again. An unresolved upper bound above 0.05 does not pass; it stops the run and is reported as unresolved. |
| **P3** | **Incident packet, shape-only** (D5) | least-squares residual ≤ **5 %** of packet peak after a single free scale factor; in-band FFT magnitude within **2 %** after the same scale, band `f_pulse/2` to `2·f_pulse`; the fitted scale factor and the absolute amplitude drop vs v3 both reported | **STOP**: if the pulse shape changes with the termination, the source is not linear-resistive and every downstream ratio is a comparison of two different experiments. |
| **P4** | **Port-current recorder present and self-consistent** (D3) | series `i` exists at all four stations with the same step numbering as `rec`; over the **incident-only** window the recorded **V/I agrees with E1 within 5 %** at each station (the same tolerance P1 already owns — no new constant); the sign convention follows the travelling wave: `sign(Σ V·I)` over the incident window is **positive**, i.e. V and I in phase for a forward wave with `Re(Z0) > 0` | **STOP** if the series is absent (a missing recorder is a work item, not a licence to substitute a modelled current) or if V/I departs from E1 beyond 5 %. A **negative** `Σ V·I` is a **convention defect** that stops the run — it is never fixed by flipping a sign by hand. |
| **P5** | **Background measured BEFORE any threshold is chosen** | the pre-arrival segment of **every** station in **both** arms (8 station-records) plus the **post-incident tail of the V2b run**, each reported in absolute units **and** relative to `A_inc`; every window non-empty under the inherited derivation (`quiet_windows`, `run_pulse.py:117-163`; the v3 reference case is PRE `[0, 145]` = 146 samples, POST `[2731, 3199]` = 469 samples) | **STOP** if any window is empty (a floor over no samples is not a background) or if any threshold reaches the report before these numbers are on the page. A background chosen after seeing a residual is a post-hoc threshold and voids the run (§7). |
| **P6** | **Synthetic injected reflection** — a **KNOWN** reflection put through the same recording path and recovered | primary: inject a scaled, shifted copy of that station's **own** incident template into a copy of its record at the station's predicted PEC arrival, at `a_inj/A_inc = 0.05` and `0.005`, all four stations. Acceptance: `\|recovered/known − 1\| ≤ 0.05` at **≥ 3 of 4** stations for the 0.05 injection (the 5 % tolerance this protocol already owns); `u_est` := the **worst-station absolute recovered-versus-known discrepancy in the ratio**, recorded as the estimator's uncertainty. Secondary, supporting only: a deliberate partially conducting load at the far end — admissible as a cross-check, but its expected reflection is **NOT ESTABLISHED** from the discretisation unless established independently, and it may **not** set `u_est` while that is so | **STOP** if P6 cannot produce a value for `u_est`. **`u_est` from P6 is the only thing allowed to set the PML acceptance threshold (§6)** — no legacy figure, no analytic floor, no eyeballed noise level substitutes for it. |

**What E1, E2 and E3 do, and do not, establish.** E1 and E2 are the two independent estimators of Z0. E3 is
**not a third estimator** and it is **not the other side of a two-sided band**: it is an independent analytic
**upper-bound check** on the scale — a parallel-plate value with fringing omitted, which is why it bounds from
above only (design note §5, §9 V1) — and P1(b) above reads it in that one direction and only that one. The
blind spot this leaves is stated here rather than left for the reader to find: **a joint LOW bias shared by E1
and E2** — one normalisation error in a quantity neither estimator derives independently — makes the two agree
perfectly and still passes a one-sided upper-bound check, because a pair that has both come out low sits below
E3 by construction. Three-way agreement therefore does **not** eliminate common-mode error, and E1, E2 and E3
together do **not** establish a two-sided uncertainty interval for Z0 or for R_src. Two consequences follow as
prohibitions. **A fringing correction is never turned into a lower bound** in order to close the band:
fringing is the known reason E3 sits above the measurement, and treating it as a bias to be subtracted would
manufacture a two-sided interval out of a one-sided check with no measurement behind the new side. **And the
acceptance language is downgraded accordingly**: passing E1, E2 and E3 is reported as the two estimators
agreeing in band and the measured scale sitting below its analytic bound, never as "validated to within X",
because no Z0 and no R_src in this document has been shown to lie within anything two-sided.

**What V2b measures, and what must agree before it is quoted.** Three probe planes are used (design note §6):
`A_in` at the plane nearer the launch, where the inbound packet is largest; `A_out` at the plane nearer the
port, where the outbound packet has travelled least; both referred to the port reference plane, which is what
makes their ratio a reflection coefficient rather than a transmission. The third plane **over-determines** the
decomposition, and it is the one that tests the assumption underneath the pair: a single travelling wave
agrees after de-propagation at all three planes, a mixture does not — the same third probe is what checks the
propagation constant the referral is made with. The referral itself is the fallible step, so the **probe-pair
independence check is a precondition on reporting any `Gamma`, not a diagnostic reported afterwards**: the
`Gamma_src` obtained from the **(18, 60)** referral and the one obtained from the **(60, 120)** referral must
agree **within a tolerance declared in writing before the reverse-geometry run**, and where they do not, **no
`Gamma` is reported at all** at that station — not with a caveat, not as a spread to be read, and not as an
upper bound. That tolerance is not fixed by the design note and is not guessed at here; it falls under the
freeze rule below, which requires it in writing before the run.

**That tolerance, worked out — and found not to exist as a number.** The check is a precondition, so its tolerance
has to be a number before the run. The arithmetic below is why this file cannot write one honestly, and what it
does instead.

The port reference plane is cell **7** (`IX_PORT`, `run_pulse.py:50`) and one cell is **1.7628** steps (`spc()`,
`run_pulse.py:68-70`). The two referrals span these distances:

| Referral | Probe planes (cells) | Distance to the port (cells) | Travel (steps) |
|---|---|---|---|
| **(18, 60)** | 18, 60 | 18 − 7 = **11**; 60 − 7 = **53** | 11 × 1.7628 = **19.3908**; 53 × 1.7628 = **93.4284** |
| **(60, 120)** | 60, 120 | 60 − 7 = **53**; 120 − 7 = **113** | 53 × 1.7628 = **93.4284**; 113 × 1.7628 = **199.1964** |

So (18, 60) de-propagates **19.3908 + 93.4284 = 112.8192 steps** (11 + 53 = **64 cells**) and (60, 120)
**93.4284 + 199.1964 = 292.6248 steps** (53 + 113 = **166 cells**). The cell-60 leg is common to both referrals and
**cancels** in their comparison, so the disagreement between them is driven by a **differential de-propagation of
113 − 11 = 102 cells = 179.8056 steps**, and that is the only distance the tolerance has to be about.

**The only scale available for it, and exactly what it is.** `BETA_CW` = 123.0633 rad/m (`run_pulse.py:55`) is
**0.7548 %** above the vacuum-c beta `omega / c` = 122.14137 (123.0633 / 122.14137 = 1.007548), i.e. `V_P` 0.755 %
below c, cause **UNATTRIBUTED** (design note §1). Stated plainly: **that 0.755 % is an upper-bound-style scale on a
systematic that attaches to every distance converted with `spc()`, carried from the same §1 check that fixes which
point the reflector plane is** (that check leaves a 19.6-step residual and a 5.6-cell plane offset) — **it is not
an independent estimate of the referral's beta, and this file does not treat it as one.** Applied on the design
note's own convention (0.755 % × 641.6 = 4.8 steps; × 1505.4 = 11.4 steps) it mis-assigns **0.00755 × 179.8056 =
1.3575 steps** of the differential separation.

**What that does to the referred `|Gamma_src|`, and where the argument stops.** The de-propagation is a **pure phase
rotation of a travelling wave**: referring an amplitude by a distance `d` multiplies it by `exp(−i·beta·d)`, of
modulus **1**. One guided wavelength at `BETA_CW` is `2·pi / (123.0633 × V_P × dt)` = **337.5 steps**, so the
differential separation carries 179.8056 / 337.5 = **0.533 wavelengths** = **3.347 rad** = **191.8 degrees** of
phase, and a 0.755 % error in beta is 0.755 % of that: **0.0253 rad = 1.45 degrees** (the same 1.3575 steps, at
0.01862 rad per step). **On `|Gamma_src|` the effect is exactly zero, and not merely small**: a common modulus-1
factor cancels in the ratio `A_out / A_in` whatever its phase, so under the very assumption the check exists to
test, a beta error **cannot** produce a magnitude disagreement and **the beta scale cannot set a magnitude tolerance
at all** — it bounds a phase, and the phase is not what the two referrals are being compared on. What breaks the
argument if the assumption is wrong: wherever a referred packet is not a single travelling wave — evanescent
content, or a mixture at the cell-18 plane, which is **11 cells = 19.3908 steps** from the port and inside the near
field the design note §6 refuses to vouch for — the de-propagation factor is complex rather than unit-modulus, the
common factor stops cancelling, and a phase error then enters `|Gamma_src|` at roughly the relative second-wave
amplitude times that phase error. **The second-wave amplitude is unmeasured**, at cell 18 and at the other
stations, so the size of the effect is set by an unmeasured near field and not by the 0.755 %.

**So the tolerance is NOT ESTABLISHED, and the check stays REQUIRED.** This is the header's third category — a
number recorded as **NOT ESTABLISHED** together with the test that establishes it — and no number is manufactured to
fill the row. The check is unchanged in force: it remains a **precondition on reporting any `Gamma`**, a condition
the run must meet rather than a diagnostic reported afterwards (§3 P2, §7). What would establish the tolerance, in
the order it would be done:

1. **A known reflection put through both referrals.** Reverse-illuminate a **PEC wall at the far end** — a return of
   `|Gamma|` = **1** by construction — and refer it through *both* probe pairs exactly as V2b will; the two referred
   values are then compared against a known `|Gamma|`, and the tolerance is that measured disagreement with a margin
   stated before the run. P6 does **not** establish it on its own: P6 writes a known return into the record at the
   station, downstream of the probe planes, so it tests the estimator and not the referral.
2. **A beta established rather than scaled.** The 0.755 % is a scale, not a measurement, and its cause is
   UNATTRIBUTED; a beta resolved over the referral distances — from the third probe plane the decomposition already
   carries, or from a dispersion fit — would replace the scale with a number and let the differential phase above be
   converted instead of estimated.
3. **A measured near field at cell 18**, or the explicit decision to drop cell 18 from the referral comparison —
   the cheaper of the two, and what §6's near-field caveat already points at.

**Consequence, fixed here rather than discovered at reporting time.** Until one of those establishes it, **V2b's
outcome is capped at an unresolved upper bound at every station**: `Gamma_src` is **not quoted as a number**, each
station is reported as `not resolved: r < X — referral-pair agreement not established`, **P2 is not markable as
passed**, and P2 is evaluable only as an **upper-bound statement**. The P2 STOP clause is unchanged: an unresolved
upper bound above 0.05 still stops the run and is still reported as unresolved. This is not a caveat attached to a
number — it is the outcome the run can produce. **The P2 row in §3 is read through this block**: until the
tolerance is established, its acceptance column is satisfied only by the upper-bound statement described here.

**The near-field caveat, carried rather than dropped.** The closest probe is cell 18, **11 cells** from the
port plane — 11 × 1.7628 = **19.4 steps** of travel — which sits inside the region where the incident packet
decays mostly by near field (design note §1, §6). V2b therefore takes its amplitudes from the far stations and
refers them inward, and it makes no claim about a measurement taken inside the port's own near field: the
propagating-mode assumption the referral rests on is **untested at that distance**, which is the second reason
cell 18 is reported under V5 rather than folded into this acceptance.

**FREEZE RULE.** No **terminated-port campaign** and no **PML campaign** starts until two things are explicit
and frozen in writing: (i) the **reverse-illumination excitation geometry** — where the drive is written, which
columns the probe planes occupy, the plane every amplitude is referred to, and the tolerance the two referrals
must agree within — **and that tolerance is NOT ESTABLISHED: it is the required check set out above, and
establishing it is itself part of what this freeze rule freezes** — and (ii) the **arrival-time discrimination
protocol** of §6, with its candidate set, its
fitted parameters and the way the per-arm signature is removed before any timing fit. Any later change to
either is an **amendment to this document, recorded before the run**, and never after: a protocol adjusted once
the records exist is a different test fitted to its own outcome, and the honest response to needing the
adjustment is to stop and amend, not to proceed and explain. This clause is what makes "preregistered" in the
header an operative word — the two items above are fixed by text that predates the records they will be judged
against.

### Capability prerequisites — why this document cannot be run today

The rows above assume six capabilities. None of them is an assumption about the physics; each is a thing the
tool either has or does not, and a protocol built on a missing one does not fail — **it does not run**. Each is
marked **BLOCKED** (absent) or **DEGRADED** (present in a form that answers a different question), and the
marks are the reason no campaign may start against this text.

| Capability | What this protocol requires of it | State today |
|---|---|---|
| Matched source termination with a defined `R_src` | that the port returns a known fraction of what reaches it, so that V2b has a reflection to measure and E1/E2 have a normalisation | **BLOCKED.** `v2` is a declared version only: no symbol `R_src` or `port_impl` exists anywhere in `emfit/`, `src/` or `tools/` (design note §6, §9) |
| Port-current recorder | that V and I are recorded at the same steps, which P1 (through E1 and E2) and P4 both require | **BLOCKED.** the recorder stores `rec`, shape (nsteps, n_stations), of a summed `E_z` column (`run_pulse.py:1619`, `:1634`); the current series of D3 does not exist |
| Time-domain incident/reflected split | that the two packets crossing a probe plane are separated **by direction**, which is V2b's whole decomposition | **DEGRADED.** what exists is a single-tone cavity standing wave de-embedded to the port plane, `gamma_port` (`emfit/studies.py:4517-4519`), whose magnitude the plane shift cannot change (`:4521-4523`); that is not a time-domain split and cannot separate a reflection from a resistive loss |
| Matched-filter arrival picker with sub-step resolution | that an arrival is timed to better than the **21.1531-step** arm signature (design note §1) | **BLOCKED.** the driver has no picker, only the summed trace above (`run_pulse.py:1619`, `:1634`) |
| Arrival-time / path-length fit | that the discriminator of §6 can be evaluated at all | **BLOCKED.** nothing in the driver or the study path fits a delay against station position; the geometric test of design note §1 is arithmetic on two delays done by hand |
| A port position that can be moved to the far end | that V2b can illuminate the line from the far side, which is the only geometry that measures `Gamma_src` | **BLOCKED.** `microstrip_wave` (`emfit/studies.py:2709`) takes no argument for where the port is, and `ix_port` is a local at `:3158` |

The whole of §4 is a **specification** of an estimator, not a description of one that exists; §5's gate, §6's
claim rule and every row above are downstream of these six, and five of the six are absent rather than
approximate. That is the standing reason this file is a preregistration and not a report.

## 4. The first-return estimator

Specified so that two independent implementations agree. All step arithmetic is on the frozen grid
(`run_pulse.py:45-61`: `CELL`, `DT_FROZEN`, `F_PULSE`, `NSTEPS`, `STATIONS`); no resampling, no filtering, no
Hilbert transform, no smoothing. Float64 throughout, no detrending.

1. **Inputs.** The raw 3200-step record of one station in one arm, the port-current series of P4, and the
   frozen constants. Nothing else is read, and nothing from the other station's record is used.
2. **Template length.** `support_half = 2.5/(π·f_pulse)/dt = 268.471992` steps — the `|a| ≤ 2.5` support edge,
   computed in the repo at `run_pulse.py:87` and returned as `support_half_steps` at
   `run_pulse.py:93` (commented `# 268.47`). **S = ceil(268.471992) = 269 steps.** Note that `amp_half()` at
   `run_pulse.py:97-102` *rounds* to **268** — that is v3's ±268 amplitude window, and it drops one step of the
   tail. v5 uses **269** for the template (the whole support must be inside it) and **268** for A_inc (step 5),
   so the reported quantity stays comparable with the failed control's.
3. **Locate the incident arrival.** Matched-filter the record against the launch profile — the Ricker
   `(1−2a²)e^{−a²}`, `a = π·f_pulse·(t − 2/f_pulse)` (`run_pulse.py:73-81`; as driven at
   `emfit/studies.py:4017-4018`) sampled on the frozen step grid — and take `t_inc = argmax_k |c[k]|` over the
   whole record, an integer step index. Ties resolve to the **lowest** index. A parabolic sub-step estimate is
   reported beside it; if the sub-step refinement moves the peak by more than 1 step, the station is **flagged
   and not fitted**.
4. **A_inc.** `A_inc := max(v) − min(v)` over `[t_inc − 268, t_inc + 268]` — v3's exact peak-to-peak definition
   (v2 §8 step 4, `amp_half()`), so the number is comparable with the baseline table above. Reported in raw
   units and normalised to the launch peak.
5. **Return region.** `R = [t_inc + 269, NSTEPS − 1]` — everything after the incident support edge. The
   station's predicted arrival from the frozen table (`predictions()`, `run_pulse.py:166-...`) is printed as a
   **window sanity check only**; it is never a search centre (v3 A1's rule survives in that form).
6. **Candidate arrivals.** Matched-filter `R` with the **same** template. Keep local maxima of `|c|` above a
   threshold **derived from P5's measured background** — the same filter run over the pre-arrival segments and
   the post-incident tail, threshold = 5× the largest background response — sorted by time, **at most 4**
   candidates kept. Fewer than one candidate means the station has no return to fit and is reported as such.
7. **Fit columns.** One column per located arrival: that station's **own recorded incident segment**
   (`[t_inc − 269, t_inc + 269]`, unit-peak normalised), shifted to `n_j`. Using the recorded segment, not the
   analytic Ricker, is what makes `a_j` a peak amplitude directly comparable with A_inc. A **constant column**
   is included in the basis so that a DC offset cannot masquerade as an arrival; its amplitude is reported and
   it is **not counted as an arrival** (v3 A5's DC concern, made arithmetic).
8. **Solve.** Ordinary least squares of `v` over `R` onto that basis; amplitudes `a_1 .. a_m` by arrival time,
   `a_1` the earliest. Below `m = 1` the station is unresolved.
9. **Report.** `Gamma_first = |a_1| / A_inc`; `sign(a_1)` taken from `a_1` itself (not from a window dot
   product); `q_echo = |a_2| / |a_1|` as a **separate diagnostic**. It is named **q_echo** and **never**
   `Gamma_src`: it is a lower bound on the source reflection, `q_echo = |Gamma_src|·|Lambda|` with
   `|Lambda| ≤ 1` (design note §1, §6, refinement A). In the PEC arm that bound has a physical form and is
   not a free factor: the far wall is the **reflector the ratio needs**, so `Lambda` is the round trip from the
   port out to the station and back, `|Lambda| = |G(2d)|` with `d` the port-to-station distance, and
   `q_echo = |Gamma_src|·|G(2d)|` — a **lower bound** on `|Gamma_src|` and only ever that (design note §1,
   "The recurrence behind the ratio"; §6). Two consequences follow. The **far-end reflection cancels** from the
   product: both returns carry exactly one wall bounce, so the wall's own `Gamma` divides out and what is left
   is a statement about the source, not about the far end. And the PML arm has **no echo train** to suppress,
   hence **no `q_echo`** at all: the ratio test is **PEC-arm only** and must not be listed as arm-symmetric or
   cross-arm (item 13).
10. **Residual-quality gate.** The model must explain the return region: `rms(v − Σ a_j T_j)` over `R` must be
    `≤ u_est · A_inc`, with `u_est` from P6. No new constant is introduced — the estimator is required to
    explain the record down to its own measured uncertainty. A station that fails is reported as
    **unresolved**, never fitted and never quoted as a ratio.
11. **UNRESOLVED-ARRIVAL rule.** With `Δ_min = ceil(S/2) = 135` steps — half the template support, below which
    the two main lobes overlap by more than the peak-to-side-lobe spacing of 131.5 steps
    (`run_pulse.py:91` `side_lobe_steps`) and the two-column problem becomes degenerate — if
    `n_2 − n_1 < 135` the station **cannot** separate the arrivals: `Gamma_first` is reported as an **upper
    bound** and marked unresolved. This is acceptable here for a stated reason: with a matched source `|a_2|`
    should be negligible, so the merging pathology that existed in the legacy record (cell 18's second return
    arrived about **39 steps** behind its first on the design note's §1 reading — a reading, not a measurement: no artefact stores that figure and a two-lobe fit on that station is degenerate) is itself a **diagnostic of residual source
    mismatch** — a finding, not a lost station.
    **Cell 18 is nevertheless unresolved on this protocol's own terms**, and is reported that way rather than
    resolved by the 39-step reading above: the design note records it unresolved (design note §1, §9 V5), the
    39 steps is a reading and not a measurement, and V5's one-packet-versus-two-packet stability check is what
    would have to establish it. A **stored two-lobe fit is required only if** a window or a fit seed uses that
    exact separation; nothing else in this document consumes it and no window is set from it.
12. **Both arms, one estimator — which is not the same as one test.** The PEC arm and the PML arm use the
    **same** template and the **same** estimator, step for step; **sharing the estimator is not sharing the
    test**, and item 13 states exactly where the two arms' tests diverge. A window alone cannot do this job: one
    packet's support is about **±268 steps**, while at cell 60 the echo spacing is carried as **three distinct
    readings** of the failed control's capture — **231** by matched filter, **224** by envelope peak-pick, and
    **236**, an older figure the design note does not validate (design note §1) — and under any of the three the
    second arrival sits inside any window that contains the first. **The three are reported as three and are
    never averaged**: they span 12 steps, wider than the sub-step resolution any of them claims, and a mean of
    three different methods is a number no method produced. The **236** reading is retained for completeness and
    sets nothing here.
13. **The ratio test is PEC-arm only.** `q_echo` requires a **far reflector**: in the PEC arm the two returns
    are separated by the port-to-station trip and their ratio is the product `|Gamma_src|·|G(2d)|` of item 9 — a
    **lower bound** on `|Gamma_src|` and only that. The far-end reflection itself **cancels**, because both
    returns carry one wall bounce. The PML arm has **no echo train**, so it has no `q_echo` and nothing for this
    ratio to measure: the test must **not** be listed as arm-symmetric, as a cross-arm comparison, or as one
    arm corroborating the other (design note §1, "The recurrence behind the ratio"; §6).

## 5. Gate G1 — final control acceptance

G1 is **exactly** the design note's gate (design note §9, "G1"), evaluated on the **PEC arm** with both arms
sharing an identical source and termination (I5). The criterion is inherited unchanged: stations
{18, 60, 120, 200}, `|Gamma|` inside **[0.80, 1.25]**, sign **−1**, at **3 of the 4** stations satisfying
**both**.

| Station (cell) | A_inc | a_1 | sign(a_1) | \|Gamma_first\| | inside [0.80, 1.25] | sign = −1 | station verdict |
|---|---|---|---|---|---|---|---|
| 18 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |
| 60 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |
| 120 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |
| 200 | to be measured | to be measured | to be measured | NOT ESTABLISHED | to be measured | to be measured | NOT ESTABLISHED |

**Overall verdict = PASS iff at least 3 of the 4 stations pass BOTH conditions.** Nothing else is added to the
rule and nothing is removed from it.

**The gate stays conjunctive; the report breaks it down.** Every station must satisfy **both** conditions —
`|Gamma|` inside [0.80, 1.25] **and** sign −1 — and the two are never traded against each other: a station with
a clean magnitude and the wrong sign fails, and one with the right sign and a magnitude outside the band fails.
There is no compensation in either direction and no averaging across stations (I8). The report therefore prints
**three counts separately** — stations passing **magnitude**, stations passing **sign**, and stations passing
**both**, the **joint** count that G1 actually reads — because the joint number alone does not say why it came
out where it did. The distinction is not bookkeeping. If **every** station comes out inverted, that pattern is
a **polarity or convention defect in the instrument** — the recorder's sign, P4's port-current convention, or
the referral sense of V2b — and it is recorded as exactly that, distinctly and in those words; it is **not**
recorded as a physics result about the source or the boundary. It still **FAILS** G1: the joint count is 0 of
4, the verdict is not softened to "inverted but otherwise consistent", and no PML statement follows from it.
**The sign is never reversed** — not **globally**, to make the set read as designed; not **per station**, to
rescue the ones that would then pass; and not **post hoc**, in an addendum or a footnote. A sign that has to be
flipped is evidence about the instrument, and the honest output of an inverted run is a failed control and a
fix to the recorder, never a negated table.

V1..V6 and P1..P6 are **preconditions and supporting evidence**. They do **not** substitute for G1, they do not
partially satisfy G1, and a perfect score on any of them licenses no PML statement. **G1 is the only thing that
licenses any PML statement.** This mapping is fixed now, before any number exists:

| Test | What it establishes | Substitutes for G1? |
|---|---|---|
| P1 / V1 | Z0 over the band, hence R_src, hence the normalisation of every ratio | no |
| P2 / V2b | the source reflection after termination, measured **by reverse illumination** — the number `q_echo` cannot give | no |
| P3 / V3 | the launch is the same wavelet up to a scale factor (D5) | no |
| P4 | the current series exists and is self-consistent | no |
| P5 | the background, hence what "resolved" means for this run | no |
| P6 | `u_est`, hence the PML acceptance threshold (§6) | no |
| V2 | echo-train suppression in the **PEC arm only** (`q_echo ≤ 0.05`, the series decaying) — supporting, a **lower bound** on the source reflection only. **Not available in the PML arm**, which has no echo train to suppress, so it is neither arm-symmetric nor cross-arm (§4 item 13) | no |
| V4 | the terminated PML arm still absorbs — evaluated **only** under §6, and only if G1 passes | no |
| V5 | cell 18's `a_1` stable to 2 % between a one-packet and a two-packet fit | no |
| V6 | `A_inc` identical between arms — a difference is a source-implementation defect | no |

## 6. The PML claim rule

**Only if G1 passes.** Then, per station, the first-return amplitude of the PML arm is reported:

| Condition at that station | Output |
|---|---|
| resolved, i.e. `r ≥ 5 ×` that run's **measured** background (P5) | a **number** — `r` with its uncertainty |
| not resolved | the honest upper bound `not resolved: < X`, `X` = 5× the measured background. No pass, no fail. |
| resolved and `r ≤ u_est/3` (`u_est` from P6) | the PML's return is below this instrument's derived resolution limit at that station |
| resolved and `r > u_est/3` at **any** station | the PML is **NOT** validated. The station is reported as a measurement, and the claim is refused on that station's evidence. |

Two hard statements about the numbers that may be used here:

* The legacy **1.3e-4** is a **v1 soft-source** figure — a different source, a different launch, a different
  window. It is **neither the v5 threshold nor the v5 expectation**, and it is not quoted as either.
* The observed cell-200 PML residual of **4.298473623242897e-04** (positive sign, where the other three are
  negative; **3.31×** the legacy 1.3e-4 and **11.4×** its own reported resolution of 3.761321204382642e-05) is a
  reason to be **stricter, not looser**. That residual is one of the four the failed run's json reports with
  `floor_limited: false` and `suspect: false`; its cause is NOT ESTABLISHED. A threshold loose enough to admit
  it admits every residual in the table (design note §1).

**A resolved PML return at ANY station is reported as a measurement, and the PML is NOT called validated on the
strength of the other stations.** Agreement is not a veto, and three clean stations do not outvote a fourth
that is not.

### The arrival-time discriminator — what replaces the amplitude argument

Whether a first PML-arm return is a wave **from the PML face** or a wave **from the PEC wall behind it** is
settled by **arrival time against station position**, not by amplitude. Write `x` for the station coordinate in
cells and `s = 1.7628` steps per cell (design note §1). Three candidate laws give three signatures, and each is
a straight line in `(x, t)` whose slope this document fixes **before any record exists**:

| Candidate | Law | Slope (steps/cell) |
|---|---|---|
| reflection at the **port plane** | `t = t0 + 2s(x − 7)` | **+2s = +3.526** |
| reflection at the **far plane** — a far-end reflector, i.e. what the PEC wall behind the PML would produce | `t = t0 + 2s(W − x)` | **−2s = −3.526** |
| a **loss artefact**, no reflection at all | `t = t0` | **0** |

A slope of **+3.526** says the port plane, **−3.526** says a reflector at the far end, **0** says the arrival
time is not a reflection at all. The fit is one straight line over the station set with `t0` and the slope both
free, and the fitted slope is compared with those three values rather than with anything read off the data.

**The amplitude argument is demoted, not deleted.** Amplitude decay had been read as evidence for one candidate
or the other; it is **supporting evidence only**, and admissible as such **solely with propagation
compensation** — the decay the line itself imposes over the same distance is **0.939 over 182 cells** (design
note §1) and must be divided out first. Uncompensated, an amplitude ratio mixes the reflection coefficient with
the line's own attenuation and settles nothing. It is **never the sole basis** for attribution at any station.

**The secondary discriminator.** Where timing does not separate the candidates, the discriminator that does not
depend on timing at all is a **geometry change with the launch held fixed**: change the **PML thickness**, or
**move the PML interface**, leaving the launch geometry identical. A return from the PML face moves with the
interface; a return from the PEC wall behind it moves with the wall — the two shift differently, so the
ambiguity is broken by construction rather than by precision.

**Two honest limits, recorded before the run rather than discovered after it.** First, the port-plane and
far-plane candidates are only about **21 steps** apart at the far end — `2·(440 − 434)·s = 21.1531` steps, a
**twelfth** of the **253.8-step** amplitude window the legacy estimator used — so **timing probably cannot
settle PML-face-versus-PEC-wall-behind** on its own. That is why the geometry change above is required, and why
a null result from the timing fit is written here as an **expected** outcome. Second, the arrival-time fit is
**built and validated against the PEC arm before it is used on the PML arm**: the PEC arm carries a return of
known origin, so a fit that cannot recover *its* law says nothing about the PML arm. The per-arm signature is
removed before any timing fit is attempted, as the freeze rule in §3 requires.

## 7. Stopping and reporting rules

1. **Declare before quoting.** Any deviation from this protocol is declared in the report **before** the number
   it affects is quoted. A deviation discovered after the fact is reported with the number it contaminated.
2. **A post-hoc threshold change voids the run.** Lowering a threshold, widening a window, narrowing the station
   set or re-scoring a station after seeing its value does not produce a worse verdict — it produces **no
   verdict**. The inherited criteria (I1..I8) may not be changed by this document or by any report of it.
3. **If G1 fails**, the report says the **instrument is unproven** and **STOPS**: no PML number of any kind, and
   no reinterpretation of the stations that did pass. "Only two of four failed" is not a partial result.
4. **Retention — every item listed, or the run is not evidence:**

| Item | Form |
|---|---|
| raw capture, **both** arms | `npz` with `sha256` printed in the report (the failed run's were `e8e7042a…` / `f11f7c6b…`) |
| result JSON | per-arm and the combined summary, unedited |
| analyser version | **NOT ESTABLISHED as a field**: the v3 analyser writes none (`DEVIATIONS`/`DEVIATION` strings at `run_pulse.py:2677-2684` are the only provenance in the json). Until a version field exists, the analyser is identified by the **`sha256` of `run_pulse.py`** plus the commit SHA |
| exact commit SHA | of the tree that ran, in the report, not a branch name |
| P1..P6 evidence | E1/E2 per-frequency and their difference, E3 comparison, the self-test output, V2b per station as `A_in`, `A_out`, the **probe planes** both were taken at and the values referred to the port plane, **both** referred `Gamma_src` numbers — from the (18, 60) referral and from the (60, 120) referral — **and their difference**, since agreement between them is the precondition on reporting either (§3), both incident packets + fitted scale + residual + FFTs, the 8 background numbers, and P6's injected/recovered pairs with `u_est` |

5. **Known provenance gap, stated rather than worked around.** `tools/host/pulse-reflection/out/` is gitignored —
   `/.gitignore:52` reads `tools/host/*/out/` — so **artefacts land in no commit**. The v3 result and both
   captures exist only on this host; their hashes are quoted above precisely because the files themselves cannot
   be committed. **Proposed fix, requiring operator approval and not decided here:** an explicitly tracked
   evidence directory beside the gitignored one (`tools/host/pulse-reflection/evidence/`, holding the result
   JSON, `u_est`, the background table, the P1..P6 outputs and the hashes of the retained npz), following the
   pattern already written down in `tools/host/sparse-probe/.gitignore:1-4` — "The small text artefacts that
   make a result checkable are copied into evidence/ instead, so a checkout carries the provenance and not the
   binaries." A `.gitignore` exception is the alternative. Either is a **repository change** and belongs to the
   operator; this protocol does not make it.

## 8. Non-goals

| Out of scope | Standing |
|---|---|
| CW driver migration to the termination | none. The CW family is not touched, not re-analysed, not migrated. |
| Production-driver changes | none. No production driver and no CW driver is changed in this step. |
| `v1` behaviour | unchanged, **default**, and **bit-identical**: `emfit/evolve.py:30-31` — "With ``m_sigma`` all zero the update reduces to the lossless line above *bit for bit*." |
| `v2` exposure | **opt-in only**. No silent migration of any existing driver, and no existing capture changes meaning because the capability exists. |
| Ordering | the **pulse port must be validated first** (G1). Nothing downstream is scoped on the strength of a design. |
| Criteria | no new station, no new window, no different pass count, no re-derived tolerance. |
| Claims | this document claims nothing about any PML. It contains no predicted PML number. |

## 9. What would falsify this protocol

| # | Falsifier | What dies with it |
|---|---|---|
| F1 | Z0 cannot be established under P1 (E1 vs E2 outside 5 % in band, or `Z0_measured > E3×1.02`, or the synthetic self-test returns `2·Z0`/`Z0/2`) | the whole first-return normalisation is unjustified: `Gamma_first = \|a_1\|/A_inc` would be a ratio to an amplitude nothing has calibrated, and **the control cannot be interpreted at all** |
| F2 | the incident packet's **shape** changes materially with the termination (P3 fails) | the matched-filter template is not shared between what was launched and what is fitted, and the two arms are not the same experiment |
| F3 | cells 60/120/200 refuse to yield a separable first return (all three hit the UNRESOLVED-ARRIVAL rule) | the estimator, not the boundary, is what is being measured: a station set that cannot separate arrivals cannot score G1, and G1 stays unpassed |
| F4 | P6's `u_est` is not small enough that `u_est/3` is a meaningful threshold — i.e. `u_est/3` sits at or below the P5 background, so no resolvable return could ever clear it | the PML claim is **not resolvable by this instrument** and a different test is needed; the honest output is an upper bound and a re-scope, not a looser threshold |
| F5 | cross-arm `A_inc` disagrees by more than **0.10** (I6) | the arms are two different experiments; no ratio is quotable from them, whatever it comes out to be |
| F6 | a resolved PML return above `u_est/3` at any station (§6) | the PML is not validated — a measurement, reported as one, not an anomaly to be explained away |
