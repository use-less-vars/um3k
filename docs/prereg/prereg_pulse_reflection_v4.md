# Pre-registration v4 — pulse-reflection control: matched source termination + first-return estimator

**Status: PROPOSED. FROZEN. Awaiting theory-engineer approval. NOT EXECUTED — nothing in this document has
been run.** No terminated configuration exists: there is no capture, no result json and no number from a
`port_impl = 2` run anywhere below. Every figure is (i) quoted from the existing record with its path, (ii)
closed-form from the frozen constants, or (iii) marked **NOT ESTABLISHED** with the test that establishes it.

Authority: `docs/design/port_termination_design_note.md` (745 lines). Its §5 (R_src and E1/E2/E3), §6
(q_echo vs Gamma_src, V2b), §9 (V1..V6, the background protocol, **G1**) and §10 (open items) are the
authoritative content and are reused here unchanged and uncorrected. Nothing in this file contradicts them.

| Item | Value |
|---|---|
| Document version | **v4** |
| Supersedes | `tools/host/pulse-reflection/prereg_pulse_reflection_v3.md` (v3). Where v4 is silent, v3 binds, then v2, then v1 — v2 §14: "Amendments require a new file, not an edit." |
| v3's verdict | **Stands. FAILED.** The PEC-referenced control returned **2 of 4** stations inside [0.80, 1.25] with sign −1. That verdict is not revisited, not re-scored and not softened here. |
| Record of the failure | `tools/host/pulse-reflection/out/pulse_summary.json`: `"status": "control-failed"`, `"instrument": "unproven"`, `"pml_outcome_claimed": false`, `"control": {"stations_ok": 2, "cells_ok": [120, 200], "lo": 0.8, "hi": 1.25, "need": 3, "sign": -1, "passed": false}` |
| Frozen at | this text. Any later change is a **v5 file**, never an edit to this one. |
| Approval | none. This file requires theory-engineer approval before any code is written against it. |
| Execution | none, and none may be launched until P1..P6 (§3) are reported and G1 (§5) is evaluated. |
| Filing | v1..v3 live in `tools/host/pulse-reflection/`; v4 is filed in `docs/prereg/` per its dispatch. Same document family, one series. |

The failed control's own numbers, cell by cell, from the `pecref` entries of that json — the numbers v4 has to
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

## 1. Inherited unchanged from the failed control

Every row below is carried over **verbatim** from the failed control and is **NOT renegotiable in v4**. The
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

| # | v3 (as frozen) | v4 (this protocol) | Reason | Consequence / admissibility |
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
| **P2** | **Source reflection.** `\|Gamma_src\|` measured by **V2b** — the PML-terminated run with no far-end reflector, `r_src(station) = (\|a_echo\|/\|A_inc\|)/P(station)` (design note §6) | `\|Gamma_src\| ≤ 0.05` at cells **60, 120, 200** (cell 18 is reported under V5, not folded in), **and** each value ≥ **5× that run's measured background** (P5). Where the return sits **below** the measured background the honest outcome is the upper bound `not resolved: r < X`, recorded **as an upper bound** — that is acceptable and is not a pass | **STOP** if a **resolved** return exceeds 0.05: the source is not matched and the control would be measuring the source again. An unresolved upper bound above 0.05 does not pass; it stops the run and is reported as unresolved. |
| **P3** | **Incident packet, shape-only** (D5) | least-squares residual ≤ **5 %** of packet peak after a single free scale factor; in-band FFT magnitude within **2 %** after the same scale, band `f_pulse/2` to `2·f_pulse`; the fitted scale factor and the absolute amplitude drop vs v3 both reported | **STOP**: if the pulse shape changes with the termination, the source is not linear-resistive and every downstream ratio is a comparison of two different experiments. |
| **P4** | **Port-current recorder present and self-consistent** (D3) | series `i` exists at all four stations with the same step numbering as `rec`; over the **incident-only** window the recorded **V/I agrees with E1 within 5 %** at each station (the same tolerance P1 already owns — no new constant); the sign convention follows the travelling wave: `sign(Σ V·I)` over the incident window is **positive**, i.e. V and I in phase for a forward wave with `Re(Z0) > 0` | **STOP** if the series is absent (a missing recorder is a work item, not a licence to substitute a modelled current) or if V/I departs from E1 beyond 5 %. A **negative** `Σ V·I` is a **convention defect** that stops the run — it is never fixed by flipping a sign by hand. |
| **P5** | **Background measured BEFORE any threshold is chosen** | the pre-arrival segment of **every** station in **both** arms (8 station-records) plus the **post-incident tail of the V2b run**, each reported in absolute units **and** relative to `A_inc`; every window non-empty under the inherited derivation (`quiet_windows`, `run_pulse.py:117-163`; the v3 reference case is PRE `[0, 145]` = 146 samples, POST `[2731, 3199]` = 469 samples) | **STOP** if any window is empty (a floor over no samples is not a background) or if any threshold reaches the report before these numbers are on the page. A background chosen after seeing a residual is a post-hoc threshold and voids the run (§7). |
| **P6** | **Synthetic injected reflection** — a **KNOWN** reflection put through the same recording path and recovered | primary: inject a scaled, shifted copy of that station's **own** incident template into a copy of its record at the station's predicted PEC arrival, at `a_inj/A_inc = 0.05` and `0.005`, all four stations. Acceptance: `\|recovered/known − 1\| ≤ 0.05` at **≥ 3 of 4** stations for the 0.05 injection (the 5 % tolerance this protocol already owns); `u_est` := the **worst-station absolute recovered-versus-known discrepancy in the ratio**, recorded as the estimator's uncertainty. Secondary, supporting only: a deliberate partially conducting load at the far end — admissible as a cross-check, but its expected reflection is **NOT ESTABLISHED** from the discretisation unless established independently, and it may **not** set `u_est` while that is so | **STOP** if P6 cannot produce a value for `u_est`. **`u_est` from P6 is the only thing allowed to set the PML acceptance threshold (§6)** — no legacy figure, no analytic floor, no eyeballed noise level substitutes for it. |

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
   tail. v4 uses **269** for the template (the whole support must be inside it) and **268** for A_inc (step 5),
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
   `|Lambda| ≤ 1` (design note §1, §6, refinement A).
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
12. **Both arms, one estimator.** The PEC arm and the PML arm use the **same** template and the **same**
    estimator, step for step. A window alone cannot do this job: one packet's support is about **±268 steps**,
    while at cell 60 the legacy echo spacing was **236 steps** (a matched-filter reading of the cell-60 column of the failed control's capture,
    reproduced here at ~231 steps, not a stored decomposition; quoted, not re-derived here) — the second arrival sits inside any window that contains the
    first.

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

V1..V6 and P1..P6 are **preconditions and supporting evidence**. They do **not** substitute for G1, they do not
partially satisfy G1, and a perfect score on any of them licenses no PML statement. **G1 is the only thing that
licenses any PML statement.** This mapping is fixed now, before any number exists:

| Test | What it establishes | Substitutes for G1? |
|---|---|---|
| P1 / V1 | Z0 over the band, hence R_src, hence the normalisation of every ratio | no |
| P2 / V2b | the source reflection after termination — the number `q_echo` cannot give | no |
| P3 / V3 | the launch is the same wavelet up to a scale factor (D5) | no |
| P4 | the current series exists and is self-consistent | no |
| P5 | the background, hence what "resolved" means for this run | no |
| P6 | `u_est`, hence the PML acceptance threshold (§6) | no |
| V2 | echo-train suppression in the PEC arm (`q_echo ≤ 0.05`, series decays) — supporting, lower bound only | no |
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
  window. It is **neither the v4 threshold nor the v4 expectation**, and it is not quoted as either.
* The observed cell-200 PML residual of **4.298473623242897e-04** (positive sign, where the other three are
  negative; **3.31×** the legacy 1.3e-4 and **11.4×** its own reported resolution of 3.761321204382642e-05) is a
  reason to be **stricter, not looser**. That residual is one of the four the failed run's json reports with
  `floor_limited: false` and `suspect: false`; its cause is NOT ESTABLISHED. A threshold loose enough to admit
  it admits every residual in the table (design note §1).

**A resolved PML return at ANY station is reported as a measurement, and the PML is NOT called validated on the
strength of the other stations.** Agreement is not a veto, and three clean stations do not outvote a fourth
that is not.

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
| P1..P6 evidence | E1/E2 per-frequency and their difference, E3 comparison, the self-test output, V2b per station with `P(station)`, both incident packets + fitted scale + residual + FFTs, the 8 background numbers, and P6's injected/recovered pairs with `u_est` |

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
