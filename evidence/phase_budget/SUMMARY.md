# Phase budget — derived timing/phase requirements per station pair

**Status:** derived arithmetic over stored numbers. **0 solves, 0 simulations, no host run.**
Nothing frozen was touched; this document supplies the derived table that prospective protocol v2 requires.

**Provenance.** Regenerate with `python3 evidence/phase_budget/phase_budget.py` (offline, system python3,
no venv, no solver). Machine-readable output and the per-input provenance map: `phase_budget.json`.
Inputs: `pulse_pec_capture.npz` (`dt`, `f_pulse`, `rec`), `run_pulse.py` (`DT_FROZEN:47`, `F_PULSE:52`),
`docs/prereg/offline_referral_protocol_v1.md` (§3.6 table, A4 rule, `dt_pair` definition),
`evidence/referral_diagnostic/offline_referral_result_v1.json`, and for the modal impedance
(§5) `evidence/termination/NOTE.md:35` and `evidence/bank_quasistatic_z0_ladder.py`.

---

## 0. Corrections and clarifications to previously stated numbers

Both are sourced; both are recorded here because earlier prose (including my own) used them wrongly.

**(i) The sample interval and operating frequency.**
`dt = 5.084199652082656e-13 s` (**0.508420 ps**), `f_pulse = 5.83e9 Hz`, from the
`pulse_pec_capture.npz` keys of the same name, asserted equal to `run_pulse.py:47` `DT_FROZEN`
and `:52` `F_PULSE`. This is **not** the CW tone 5.827786408e9 Hz; those are different quantities.

**(ii) "8.5366° per sample step" is wrong by a factor of 8.**
Per **one** sample step, `omega*dt = 1.067072°`. The figure 8.5366° is `omega*dt_pair` for
`dt_pair = 8` steps — a **peak-to-peak** disagreement of eight steps. Protocol `:347` prints exactly
`8 * 1.06707 = 8.5366`. Scaling anything from 8.5° as though it were a per-step quantity overstates
the phase wall by 8x. **Consequences:** the v1 A4 verdict is unchanged, because the protocol already
used the figure correctly as a peak-to-peak `dt_pair` of 8 steps (§3.6, `:341`, `:344-348`); but any
argument built on "8.5° per step" is wrong and is withdrawn.

Conversions at this operating point: 1° = 0.476463 ps; 1 ps = 2.098800°; round-trip phase per cell
3.76054°.

**(iii) The `T_beta` to pair mapping.** It exists only in the protocol §3.6 table (`:289-292`):
**60-120 → 1.703°**, **120-200 → 2.271°**, **18-60 → 1.192°** (cross-checked against
`nominal*0.007548`, residuals ≤ 1.3e-4). The **strictest** value therefore belongs to the
**conditional** pair 18-60, which was **not evaluated** after the cell-18 exclusion — not to a
primary pair.

---

## 1. Per-pair timing requirement

`dT_max = T_beta / omega`; `dT_max[ps] = T_beta[deg] * 0.476463`; `dT_max[steps] = T_beta[deg] / 1.067072`.

| Pair | T_beta (deg) | source | phase err / step (deg) | dT_max (ps) | dT_max (steps) | required peak-to-peak (steps) |
|---|---:|---|---:|---:|---:|---:|
| **60-120** (primary) | 1.703 | protocol `:289-292` (`nominal*0.007548`, `:353`) | 1.067072 | **0.8114** | **1.5960** | **1.5960** |
| **120-200** (primary) | 2.271 | same | 1.067072 | **1.0820** | **2.1283** | **2.1283** |
| 18-60 (**NOT evaluated**; A5 failed) | 1.192 | same | 1.067072 | 0.5679 | 1.1171 | 1.1171 |

Worked arithmetic:
- 60-120: `1.703° * 0.476463 ps/° = 0.8114 ps`; `0.8114 / 0.508420 = 1.5960 steps`;
  `8 / 1.5960 = 5.01x` over the on-record 8-step (±4) agreement.
- 120-200: `2.271 * 0.476463 = 1.0820 ps` → `2.1283 steps` (3.76x over the record).
- 18-60: `1.192 * 0.476463 = 0.5679 ps` → `1.1171 steps` (7.16x over the record).

Reproduces protocol `:348-350`.

---

## 2. Three conventions that must not be conflated

Flagged assumption: `T_beta` is read as a bound on **maximum permitted** timing uncertainty
(one-sided), because the A4 rule compares `omega*dt_pair` to it directly.

| Pair | (i) max permitted | (ii) standard uncertainty (T_beta as 2σ) | (iii) peak-to-peak |
|---|---|---|---|
| 60-120 | 1.5960 steps = 0.8114 ps = 1.703° | 0.7980 steps = 0.4057 ps = 0.8515° | 3.1919 steps if (i) is one-sided / **1.5960 steps** if `dt_pair` is peak-to-peak |
| 120-200 | 2.1283 steps = 1.0820 ps = 2.271° | 1.0641 steps = 0.5410 ps = 1.1355° | 4.2565 / **2.1283** |
| 18-60 | 1.1171 steps = 0.5679 ps = 1.192° | 0.5585 steps = 0.2839 ps = 0.596° | 2.2342 / **1.1171** |

**The operative numbers are the bolded peak-to-peak ones**, because protocol `:341` defines `dt_pair`
as the **peak-to-peak** timing uncertainty and the 8 steps that broke A4 are ±4 peak-to-peak
(`:145`, `:344-348`). Prospective protocol v2 must state this convention explicitly and must not
switch between the three readings without saying so.

---

## 3. Worst case, and the verdict on the "1.6 steps" proposal

Worst case over the **primary** pairs: **60-120, 1.5960 steps peak-to-peak = 0.8114 ps = 1.703°**
(18-60 would need 1.1171 but is not evaluated).

**Verdict: the 1.6-step proposal is about right (1.6 / 1.5960 = 1.003x, i.e. 0.3 % slack) — and it
was right by coincidence, not by derivation.** Per row:
- 120-200: 1.6 steps is **25 % conservative** (1.6 / 2.1283 = 0.752).
- 18-60: 1.6 steps is **1.43x too lax** (1.6 / 1.1171 = 1.432) — if that pair is ever admitted,
  the 1.6-step target fails it by 43 %.
- Against the record: 1.6 steps is **5.0x tighter** than the ±4-step agreement these captures carry.

So: no correction is needed in the direction of "too lax on the primaries", but the target must be
stated **per pair**, not as one universal number, and the conditional pair demands a tighter figure
if it is ever re-admitted.

---

## 4. Route A (arrival picking) versus route B (complex phasor)

**(a) Route A — sub-step pulse-peak arrival picking, phase inferred from picked arrival times.**
`dphase = omega * dT`. One step = 1.067072°. To meet the strictest primary `T_beta` (60-120) the
picker must deliver **1.5960 steps peak-to-peak (0.8114 ps)** — 5.0x tighter than the ±4-step
agreement the records actually carry. The grid is *not* the limiting factor (one carrier period is
171.5 ps = **337.3 samples**); what is hard is the *physical* claim that a picked peak tracks the
model to 1.6 steps. The picker does not exist — protocol `:145` records "picker NOT BUILT".

**(b) Route B — complex frequency-domain phasor at the operating frequency.**
No arrival time enters. Within one run every station shares one clock, so
`exp(+i*omega*(n1-n2)*dt)` is **exact arithmetic on integer steps**: the A4 timing term is
**identically zero**, and 8.5366° does **not** bound a phasor measurement.
**The phase wall was a property of peak picking, not of phase measurement as such.**

**But route B does not remove the problem — it moves it, and the new binding constraint is
settle/truncation.** Measured from `pulse_pec_capture.npz` `rec` (second-arrival peak / first-arrival
peak; one source round trip = `2*(440-7)*spc = 1526.58` steps, `spc` per protocol `:166-168`):

| station | gain per round trip | round trips to 1 % | steps needed (1 % settled) | allowed residual `tan(T_beta)` |
|---|---:|---:|---:|---:|
| 60 | 0.5127 | 6.89 | **10 525** | 2.97 % |
| 120 | 0.6839 | 12.12 | **18 506** | 3.97 % |
| 200 | 0.6902 | 12.42 | **18 964** | 2.08 % |
| 18 | 1.2104 | — | (grows; no decay) | — |

The stored record is **3200 steps**, i.e. a 1 %-settled window needs **3.3x to 5.9x the record
length**. Cell 18 does not decay at all in the stored record, which is independent corroboration of
its A5 exclusion.

**Second binding term — real-tone image bias.** Window `N = 547` holds only **1.6214 carrier
cycles**; the image/tone separation is 3.243 cycles; `|D|/N = 0.06781` (**-23.37 dB**) giving a phase
bias of up to **3.8879°** (mean 2.4747° over 360 image phases) — **larger than every `T_beta` in the
table.** This term is deterministic and computable from the window alone, so it is a mandatory
**correction**, not a noise floor. Independent cross-check: the v1 run's own self-test returned
`max_abs_psi_deg = 0.645419` (`offline_referral_result_v1.json`, field
`self_test_NOT_a_protocol_result.no_attenuation_alpha_true_0.max_abs_psi_deg`).

**Third term — noise.** `sigma_phi ~ 1/SNR` for a single tone, so meeting the budgets needs
**SNR 33.6 (30.5 dB)** for 60-120, **25.2 (28.0 dB)** for 120-200, **48.1 (33.6 dB)** for 18-60.
Not measurable from the stored records: the solver is deterministic and there is no noise-only
record (protocol §2.3 vii).

**Which route.** Route B is the better candidate **narrowly**, and only after three validations:
1. A record long enough (or a CW driven run) to show the phasor stable to < 2 % between
   round-trip-spaced windows — i.e. settled, per the table above.
2. The residual image bias after correction, demonstrated on a synthetic tone of known phase.
3. A noise-only or repeat-run scatter measurement to support the 31-34 dB SNR claim.

Route A's blocker is a missing component plus a physical accuracy claim that no available record
supports. Route B's blockers are arithmetic and run-length prerequisites. **The milestone is
phase-referral accuracy, not loyalty to one particular estimator.**

---

## 5. Probe count and the role of the modal impedance

From `a+ = (V + Z0*I)/2`, `a- = (V - Z0*I)/2` (verified by substitution for any `Z0`):

- **One measurement plane** requires V **and** I (or E and H) at that plane **plus the modal
  impedance `Z0` of the cross-section** — and **no propagation constant**. The attenuation constant
  never appears. The `alpha`–`A0` degeneracy that sank the v1 exponential referral is therefore
  **avoidable by construction**, not merely by better fitting.
- **Two planes** require `exp(-2*gamma*l)`, i.e. **both `alpha` and `beta`**. That is precisely why
  v1 had to fit `alpha` jointly with `A0` (protocol §3.5; design note §10, `alpha` NOT ESTABLISHED).

**Repo `Z0` work cited.** `evidence/termination/NOTE.md:35` gives **`Z0 = 48.0237405 ohm`**, with
`A = 50/(2*Z0+50)`, sourced to "DR-37, the w = 3.2 mm rerun of the quasistatic ladder"
(`build_A_50ohm.superseded.json`: `anchor.z0_ohm`, `anchor.formula`, `anchor.derived_anchor_s11`);
ladder banked by `evidence/bank_quasistatic_z0_ladder.py` (`eps_eff = C'/C'_air`,
`Z0 = sqrt(eps_eff)/(C0*C')`). The field route `evidence/termination/analyze_vi_forensics.py` reads
complex `Z = v/i`, "no reference impedance is assumed", with `Z0_LIST = (39.5, 47.305815, 50.0, 55.0)`
as a sensitivity sweep.

**Conventions that must be fixed prospectively in protocol v2:**
1. The `a±` normalisation (the 1/2 above versus the power-normalised variant).
2. The sign of `I` relative to `+x` — flipping it swaps `a+` and `a-`.
3. Whether `Z0` means the quasistatic microstrip 48.0237 ohm or the **modal / power-current**
   impedance of the FDTD cross-section actually run (NX/NY/NZ 440/60/33, N_STRIP 12, N_SUB 6).
   These are different quantities and both exist in the repo.
4. V as a line integral of E across the gap; I as a closed H contour.

---

## 6. What this document does not establish

It is arithmetic, not measurement. It does not establish that any estimator attains these
requirements, does not validate route B, and does not license any `alpha`, `Gamma_src` or PML claim.
It replaces a guessed target with a derived one, per pair, with the convention stated.
