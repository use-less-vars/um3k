# Offline referral diagnostic — PEC arm, protocol v1 (result record)

**Protocol executed:** `docs/prereg/offline_referral_protocol_v1.md`, sha256
`ac66af0a073520ac0bd011a4589c6dc7b12ae2e339f6198718d017c460575fc5` (re-verified at run time from the file itself).

**Script:** `tools/host/pulse-reflection/analyze_offline_referral.py`
**Machine-readable record:** `tools/host/pulse-reflection/out/offline_referral_result.json`

**Execution.** python 3.12.15, numpy 2.5.4, pure arithmetic over fixed stored inputs; no RNG; no solves invoked (0), no simulation invoked (0), no host driver invoked (0), no venv, **no PML artefact read**.

**Inputs (hashes as read at run time).**

| input | path | sha256 (prefix) |
|---|---|---|
| capture (PEC arm) | `tools/host/pulse-reflection/out/pulse_pec_capture.npz` | `e8e7042a7208…ebf38d` (105472 B, `rec` 3200×4, dt 5.084199652082656e-13 s, f 5.83 GHz, cells 18/60/120/200, walls xmin/ymin/ymax) |
| resolution scalars | `tools/host/pulse-reflection/out/pulse_pec_result.json` | `bd3a0e58eca4…ecbf3c` (only `stations.pecref[i].resolution` consumed) |
| frozen tables / constants | `tools/host/pulse-reflection/run_pulse.py` @ `9dd19258d3c3efe5e27627f890d626308f82bd69` | CELL 2.6666666666666667e-4, DT_FROZEN, NX/NY/NZ 440/60/33, BETA_CW 123.0633, STATIONS 18/60/120/200 |

*Recorded so it cannot be mistaken for a passed control:* the stored `pulse_pec_result.json` carries `status = "control-failed"` with `stations_ok = 2 / 4`. That diagnostic does not re-score, withdraw or soften it; this record is an offline re-analysis of the same capture, nothing more.

---

## (a) State vector — per-criterion, no combined verdict (protocol §4)

| # | quantity measured | value | threshold | quoted rule | **state** |
|---|---|---|---|---|---|
| **A1** | fit quality, χ²/dof | **6.6263** (dof 1, χ² 6.62634) | 3.0 | `PASS iff chi2/dof <= 3, dof = N-2` | **FAIL** |
| **A2** | anchor consistency, \|A0_hat − 1\| | **13.4925** | 5.245455 (= 2·SE(A0_hat), SE = 2.62273) | `PASS iff \|A0_hat − 1\| <= 2 SE(A0_hat)` | **FAIL** (2.57× threshold) |
| **A3** | dof sufficiency | **1** (N = 3 in fit) | 2 | `PASS iff N - 2 >= 2, i.e. N >= 4` | **FAIL** |
| **A4** | phase referral, per pair | see (b)/pair table | per-pair tolerance (T_β ⊕ ω·dt_pair) | decision rule of §4-A4 governs before the measured value | **UNRESOLVED** (a priori on every pair: ω·dt_pair = 8.5366° > T_β = 1.703° / 2.271° / 1.192°) |
| **A5** | extraction stability, \|\|Δ\|ratio_18\|\| | **0.189593** | 0.002017 (= res₁₈/\|ratio₁₈\|) | tolerance = resolution/\|ratio\| | **FAIL** (94.0× tolerance) |

**Label state:** `Failed` (triggered by A1, A2) and `Unresolved` (triggered by A3 dof 1 < 2, A4 a priori, A5's exclusion of cell 18 that reduced N to 3). Two rows of the mapping table are simultaneously satisfied; both are recorded in the table's order. `Measured`, `Measured (slope)` and `Upper-bounded` are **not reached** — therefore **no alpha bound and no \|Γ_src\| bound may be quoted from this diagnostic**.

---

## (b) The four §3.7 quantities, reported separately and never combined

### q1 — magnitude referral, per station

| cell | d (m) | \|ratio\| (O1) | res_i | magnitude correction (Np) | referred magnitude (m) | in fit |
|---|---|---|---|---|---|---|
| 18 | 0.11253333 | 1.3102184 | 0.00264265 | −3.60465 | 0.035634 | no (A5) |
| 60 | 0.10133333 | 0.5636074 | 0.00553011 | −3.24589 | 0.021943 | yes |
| 120 | 0.08533333 | 0.9575598 | 0.0269755 | −2.73338 | 0.062241 | yes |
| 200 | 0.06400000 | 0.9180279 | 0.259885 | −2.05004 | 0.118178 | yes |

(The referred magnitude depends on the sign convention of α — see ambiguity 1 — so it is *tabulated*, not quoted as a result.)

### q2 — phase referral, per station

| cell | arg(ratio) (deg) | 2βd applied (deg) | ψ = wrap(arg ratio + 2βd − 180) (deg) | ψ_nominal (deg) | wrap count |
|---|---|---|---|---|---|
| 18 | 4.0857 | 1586.9468 | **−28.9675** | 146.9468 | 4.4195 |
| 60 | −127.9781 | 1429.0042 | **41.0261** | 349.0042 | 3.6140 |
| 120 | 50.9363 | 1203.3720 | **−5.6917** | 123.3720 | 3.4842 |
| 200 | −1.8328 | 902.5290 | **0.6962** | 182.5290 | 2.5019 |

ψ is the reading under a single common phase reference per station (ambiguity 2); the phase part of the referral is exact (it depends on 2βd only, not on the taper).

### q3 — propagation correction applied

β_cw = 123.0633 rad/m; phase corrections 1586.9468 / 1429.0042 / 1203.3720 / 902.5290 deg (= 27.69745 / 24.94083 / 21.00280 / 15.75210 rad) at cells 18/60/120/200; magnitude corrections −3.60465 / −3.24589 / −2.73338 / −2.05004 Np.

### q4 — residual (fit of §3.5, r_i = ln\|ratio_i\| − (ln A0 + 2αd_i), u_i = res_i/\|ratio_i\|)

| cell | r_i | u_i | χ² contribution |
|---|---|---|---|
| 60 | −0.0011359 | 0.0098120 | 0.01340 |
| 120 | +0.0163853 | 0.0281711 | 0.33830 |
| 200 | −0.7091207 | 0.2830908 | **6.27464** |
| **total** | | | **χ² = 6.62634, dof 1** |

The whole χ² is carried by cell 200; cells 60 and 120 sit on the fitted line to well inside their resolution budgets. That is a statement about *where* the model fails, not a rescue of it: A1 is FAIL as specified.

---

## (c) Fitted parameters (protocol §3.5) — primary fit, N = 3

ln A0_hat = **2.673630** ± 0.180972 → **A0_hat = 14.492479**, SE(A0_hat) = **2.622728** (delta method, ambiguity 4)
α̂ = **−16.015911 m⁻¹**, SE(α̂) = **0.907628 m⁻¹**
χ² = 6.626339, **dof = 1**, **χ²/dof = 6.62634**
cov(ln A0, α) = [[0.0327507, −0.1640397], [−0.1640397, 0.8237882]]

For information only (so the exclusion cannot be read as manufacturing the failure), the same fit with all four stations: A0_hat = 0.0060852 ± 0.00046198, α̂ = 23.835188 ± 0.338972, dof 2, **χ²/dof = 1123.4582**. Both fits fail both A1 and A2.

**Mapping state:** the rows requiring A1/A2/A3 all PASS are unreachable. α̂ = −16.02 with 2·SE = 1.815 would sit far outside 2 SE, but that row is *not* reached, so it is reported as information and **no attenuation constant and no α bound is quoted**. These numbers are not comparable with the recorded `gamma` field (different estimator, complex legacy amplitudes absent — protocol 2.3 v), and that field is never used here.

---

## (d) Cell-18 exclusion and its effect on A3

A5 compares the cell-18 magnitude under the two prescribed windows: |ratio₁₈|(O1) = 1.3102184 vs |ratio₁₈|(O2, Ricker taper on its own window centre) = 1.1206251, so \|\|Δ\|ratio\|\|\| = **0.189593** against tolerance res₁₈/\|ratio₁₈\| = **0.002017** — a factor **94.0**. The near-field two-lobe contamination at the nearest station cannot be corrected from what is stored (protocol 2.3 iv), so:

* cell 18 is **EXCLUDED with its reason on record** — not re-extracted with a third operator, not down-weighted, not silently dropped;
* **N: 4 → 3, dof: 2 → 1**, so **A3 cannot pass** (rule needs N ≥ 4) and the magnitude outcome is *Unresolved* with no bound quoted (protocol 4-A3);
* the conditional pair **18–60 is not evaluated** (protocol 3.6); it is still tabulated with its budget.

### Pair table (A4; all UNRESOLVED)

| pair | status | Δψ nominal (deg) | measured Δψ referred (deg) | T_β (deg) | ω·dt_pair (deg) | tolerance (deg) | steps needed for T_β | state |
|---|---|---|---|---|---|---|---|---|
| 60–120 | primary | 225.6322 | 46.7179 | 1.703 | 8.5366 (dt_pair 8 steps) | 8.7048 | 1.596 | **UNRESOLVED** |
| 120–200 | primary | 300.8430 | −6.3880 | 2.271 | 8.5366 | 8.8335 | 2.128 | **UNRESOLVED** |
| 18–60 | conditional on A5 | 157.9426 | −69.9936 | 1.192 | 8.5366 | 8.6194 | 1.117 | **NOT EVALUATED** (state if evaluated: UNRESOLVED) |

The tolerance is never reached: the timing term ω·dt_pair = 8.5366° alone exceeds T_β on every pair, and the decision rule of §4-A4 governs *before* the measured value is looked at. Had it been reachable, 60–120 (46.72° vs 8.70°) would not have agreed.

---

## (e) Anchor consistency vs |Γ_PEC| = 1

The anchor clause takes \|Γ_PEC\| = 1 *by construction* (bare PEC face at cell 440), which predicts A0 = 1. The fit gives A0_hat = 14.49 ± 2.62, i.e. \|A0_hat − 1\| = 13.49 = **2.57 × 2 SE** → **A2 FAIL**. In plain terms: the incident/referenced amplitude scale is off by more than an order of magnitude from what a unit-reflection anchor demands, and the misfit is not removed by the cell-18 exclusion (all-four fit: A0_hat = 0.0061, i.e. in the opposite direction and even further in log terms). This is a *field-amplitude* statement only — no V/I exist at the stations, so no impedance cross-check and no claim about the physical reflector is available from this record.

---

## (f) Ambiguities recorded (5; none changes a verdict)

1. **Sign convention of α** (§3.4 refers by \|ratio\|·exp(+2αd) toward 1; §3.5's fit line is ln\|ratio_i\| = ln A0 + 2αd_i, whose slope carries the opposite sign for a passive line). *Reading taken:* §3.5 implemented verbatim, α̂ reported with its fitted sign, referred magnitude reported under both sign readings and neither quoted as a result. *No verdict effect:* fitting on ±2d leaves χ², dof, SE(α̂), SE(A0_hat) identical and only flips α̂'s sign; A4/A5 use magnitudes and phases only; the α-vs-2SE rows are unreachable.
2. **Common phase reference for the two windows** (§3.3 defines O1 with one t_pred; §3.4's target ψ = 0). *Reading taken:* one common phase reference per station with each window still centred on its own frozen arrival; invariant to which common time is chosen, since a common shift cancels in the ratio; it is the only reading under which §3.4's stated target 0 is achievable. *No verdict effect:* A1/A2/A3/A5 use magnitudes; A4 is UNRESOLVED a priori. The alternative reading adds 2βd (mod 360) to every ψ, i.e. 146.9 / 169.0 / 123.4 / 182.5 deg at cells 18/60/120/200 — stated so a reader can reconstruct it.
3. **O2's taper alignment** (§3.3 says "same bin and window with a Ricker taper"). *Reading taken:* Ricker peak aligned with **O2's own window centre** (a = πf(n − centre)dt), support half-width 268.472 steps ⇒ W = 273, window samples 547. This was the defect corrected before this record: an earlier draft centred the taper on the *common phase reference*, which is not O2's window centre. A5 changes magnitude under this choice (A5 measured value moves; the earlier mis-centred run gave 0.190946, this run 0.189593) but the state does not: both are ~94× the tolerance.
4. **SE(A0_hat)** — obtained by the delta method, SE(A0_hat) = A0_hat·SE(ln A0_hat); the protocol fixes the anchor test on A0 but the fit is linear in ln A0. *No verdict effect:* A2 fails by 2.57×, far beyond the difference between the two SE conventions.
5. **`round()` of the window centres** (frozen t_inc / t_ref_pec are non-integer steps). Round-half-up applied; the recorded roundings (694.1→694, 2181.9→2182, 768.2→768, 2107.9→2108, 874.x→874, 2002.x→2002, 1015.x→1015, 1861.x→1861) shift each window by < 1 step against a 273-step window. *No verdict effect:* contamination check holds regardless (smallest incident-to-return separation 846.1 steps at cell 200 > 2W = 546).

Also on record (§2.3 limits, verbose in the JSON): no incident waveform stored (the phase reference carries the s4 Ricker model, not a measured incident field); no V/I at the stations; no sub-step arrival picker (why A4 is Unresolved a priori); no cell-18 two-lobe decomposition; no complex legacy amplitudes; the referral is 1-D two-way with no near-field model of the station response; no noise-only record (weights are inherited `resolution` scalars, not measured here); a single capture, so no run-to-run scatter.

**Self-test, not a protocol result.** Synthetic O1-only inputs with a frozen-table-reproducible incident field: α_true = 0 → α̂ = 6.7e−8, ln A0_hat = −1.1e−8, max\|ψ\| = 0.645°; α_true = 0.5 m⁻¹ → α̂ = −0.49999993, ln A0_hat = −1.1e−8. The 0.645° floor is frozen-table rounding, not physics. This checks the arithmetic of the estimator only; it is not a measurement.

---

## (g) Bottom line

* The PEC-arm capture, analysed offline under the preregistered protocol, returns the state vector **A1 FAIL, A2 FAIL, A3 FAIL, A4 UNRESOLVED, A5 FAIL** → labels **Failed** (A1, A2) and **Unresolved** (A3, A4, A5).
* The architecture question is therefore **UNDECIDED at best — and informatively Failed**: the referral model does not describe these records (χ²/dof 6.63; anchor off by 13.49 against a 5.25 budget), and the phase referral is Unresolved *a priori* by the protocol's own timing rule.
* **This record cannot establish** the source-termination validation, cannot give **Γ_src** or any bound on it, and says **nothing** about the PML arm (never read) or any PML claim. No clause of this diagnostic may be cited as support for the terminated configuration, and no substitute exists here for the direct reverse-illumination measurement (design note V2b).
