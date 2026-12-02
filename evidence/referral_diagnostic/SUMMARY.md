# referral_diagnostic — SUMMARY (index card)

**What this is.** A retrospective **offline** diagnostic on stored PEC-arm captures, governed by the frozen preregistration
`docs/prereg/offline_referral_protocol_v1.md`, sha256 `ac66af0a073520ac0bd011a4589c6dc7b12ae2e339f6198718d017c460575fc5`
(as printed by the analysis script at run time). It re-analyses an existing capture; it computes no new field solution.

## Per-criterion state vector (protocol §4 — no combined verdict)

| # | criterion | measured | threshold | state |
|---|---|---|---|---|
| A1 | fit quality, χ²/dof (dof = N−2 = 1) | 6.6263385856745955 | 3.0 | **FAIL** |
| A2 | anchor consistency, \|A0_hat − 1\| | 13.492478743805925 | 5.245455002554774 (= 2·SE, SE = 2.622727501277387) | **FAIL** |
| A3 | residual degrees of freedom (N = 3 in fit) | 1 | 2 (rule: N ≥ 4) | **FAIL** |
| A4 | phase referral, per pair | 60–120: 46.7179° (tol 8.7048°); 120–200: −6.3880° (tol 8.8335°); 18–60: −69.9936° (tol 8.6194°, **not evaluated**) | per-pair tolerance (T_β ⊕ ω·dt_pair) | **UNRESOLVED** (ω·dt_pair = 8.5366° exceeds T_β on every pair, so the rule decides a priori) |
| A5 | extraction stability, \|\|Δ\|ratio₁₈\|\|\| | 0.189593 | 0.002017 (= res₁₈/\|ratio₁₈\|) | **FAIL** (94.0× tolerance) |

**Overall labels:** **Failed** (triggered by A1, A2) and **Unresolved** (triggered by A3, A4, A5).
`Measured`, `Measured (slope)` and `Upper-bounded` are not reached.

**No alpha bound and no |Gamma_src| bound may be quoted from this diagnostic.** alpha-hat = −16.015911 m⁻¹ (SE 0.907628 m⁻¹, χ²/dof 6.62634) is reported **as information only** — it is **not an attenuation constant and not a bound**, because the mapping rows that would license quoting one require A1/A2/A3 to PASS.

**This diagnostic cannot establish:** (i) validation of the source termination; (ii) Gamma_src, or any bound on it; (iii) anything about the PML arm — no PML artefact was read.

## Pointers
- Script: `tools/host/pulse-reflection/analyze_offline_referral.py` — **re-runnable offline; needs no solver** (0 solves, 0 simulations, no host driver, no network, no venv; system `python3` + numpy).
- Report: `docs/report/offline_referral_result_v1.md`
- Machine-readable record: `offline_referral_result_v1.json` (this directory; byte-identical copy of the gitignored run output, sha256 `e306052a7df93d54f54a1181e20317c1db37b122208655d6f70aa5f35240d2aa`).
