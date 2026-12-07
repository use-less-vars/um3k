# C12 — a near-null acceptance tolerance fixed by the sampling design, not the record

Status: PROPOSED, awaiting theory review. No threshold is installed here, no verdict moves, and
the C12 near-null gate stays OPEN (`docs/design/c12_known_limitations.md`, section 5).

## 1. What this note fixes, and what it does not

The record holds one near-null coverage number, `0.8855234375`, and one open question: how far
from the declared model's exact prediction `0.8797710515240392` may such a number sit before the
difference deserves to be read as a disagreement? Until a tolerance answers that independently of
the measured coverage, it cannot be answered at all (`docs/design/c12_known_limitations.md`,
section 5). This note supplies that tolerance, in closed form, and nothing else.

It fixes the width of the sampling uncertainty of the recorded coverage estimate, derived from
the sampling design alone (`emfit/c12_nearnull_tolerance.py`; tests
`tests/test_c12_nearnull_tolerance.py`, six arms, no verdict asserted in any of them).

It does not fix: whether the declared cubic model is right; whether the curvature code
implementing it is certified; whether the estimate is "calibrated"; or the gate. No PASS and no
FAIL is installed, `0.6827` is not retired, no artefact is rewritten, no experiment is edited.

## 2. The statistic and the sampling design it is built on

The measured quantity is the fraction of the 32 bins falling inside their own 1-sigma interval,
averaged over 4000 draws. Per draw `t` and bin `k` the indicator is
`Z_tk = 1[(proj_tk - m_k)^2 <= sigma_k^2]` (`experiments/c12_governed_coverage.py:774`), the
per-draw fraction is `Y_t = mean_k Z_tk` (:780), the reported coverage is `p_hat = mean_t Y_t`
(:781), and `N = 4000`.

The design, not this note, decides which dependence exists:

* ACROSS draws the `Y_t` are independent: draw `t` gets its own child stream,
  `SeedSequence([NL_SEED, trial])`, and its own Gaussian draw
  (`experiments/c12_nonlinear.py:282-283`). The variance of a mean needs only this.
* WITHIN a draw the 32 indicators are DEPENDENT: one perturbation,
  `draw = chol @ rng.standard_normal(...)` at `experiments/c12_nonlinear.py:283`, moves all 32
  bins together — 128000 indicators, not 128000 independent trials
  (`docs/design/c12_known_limitations.md`, L5).

So the estimand is `p = E[Y]` on `[0, 1]`, its within-draw correlation unknown in sign and size.

## 3. The tolerance, and why it is not tuned

For any variable supported on `[0, 1]` with mean `p`, `Var(Y) <= p (1 - p)` (Bhatia-Davis /
Popoviciu); with independence across draws `Var(p_hat) = Var(Y)/N <= p (1 - p)/N`, hence

    SE(p_hat) <= SE_worst = sqrt(p (1 - p) / N)
                           = sqrt(0.8797710515240392 * 0.1202289484759608 / 4000)
                           = 0.00514232312346097

(`emfit/c12_nearnull_tolerance.py::worst_case_se`).

FIRST, this bound assumes nothing about within-draw correlation: it holds for every such
structure, positive or negative, known or unknown, so none is estimated, declared or tuned. The
32-bin dependence that invalidates the naive binomial width cannot invalidate this one.

SECOND, the width is a function of `p` and `N` only. Neither is a free parameter of the test: `p`
comes from the declared model, `N` from the frozen record
(`artifacts/c12_phase_probe/errors_n4000.npz`, seed 20240117). The band is `p ± k SE_worst`
(`near_null_band`), with the sole free symbol `k = 2` stated at the call site.

### The post-hoc objection

The objection: a band chosen after the coverage is seen is a fitted acceptance region.

1. THE WIDTH IS FORCED BY THE DESIGN, NOT CHOSEN. `p` and `N` are fixed before the coverage is
   computed, so a reader who wants `k = 1` or `k = 3` recomputes the band from the formula on this
   page without touching the module. The module cannot see the observation at all: no I/O, no
   constant, no path-like argument, asserted structurally by arm 4 of the test file.
2. THE DEPENDENCE THAT MATTERS IS VERIFIABLE, NOT ASSUMED. That the 32 bins share one
   perturbation is readable in the generating loop itself (`experiments/c12_nonlinear.py:283`),
   which is why the naive width is inadmissible rather than merely inconvenient: it reverses the
   answer (section 4).
3. FALSIFICATION IS A REPLICATION, NOT A RE-CHOICE. A non-rejection is attacked by recomputing
   the same formula on an independent seed and asking whether the coverage lands inside the same
   band again; re-choosing the width after seeing a new number is the failure mode, not the fix.

## 4. The numbers

Every value below came out of `emfit/c12_nearnull_tolerance.py` at full double precision (single
run of `tests/test_c12_nearnull_tolerance.py`: `6 passed in 0.11s`); the inputs are the record's.

| quantity | value | key |
|---|---|---|
| `p_primary`, exact cubic median | `0.8797710515240392` | R1 |
| `SE_worst(p_primary, 4000)` | `0.00514232312346097` | M1 |
| k = 2 band, low endpoint | `0.8694864052771173` | M2 |
| k = 2 band, high endpoint | `0.8900556977709612` | M2 |
| recorded observation, and gap to primary | `0.8855234375`; `0.005752385975960728` | R2 |
| `recorded_z`, primary | `1.118635651213058` | M3 |
| `p_limiting`, pure quadratic | `0.8797616593431027` | R3 |
| `recorded_z`, limiting (check only) | `1.1204243167505175` | M3 |
| limiting k = 2 band (check only) | `0.8694766662904568 .. 0.8900466523957485` | M2 |
| Hoeffding 95 % band (hw `0.02147347041733688`) | `0.8582975811067024 .. 0.901244521941376` | M4 |
| independence band (hw `0.00181808577582582`) | `0.8779529657482134 .. 0.8815891372998651` | M5 |

M1-M3: `worst_case_se`, `near_null_band`, `recorded_z` in `emfit/c12_nearnull_tolerance.py`,
`N = 4000`, `k = 2`; the k = 2 half-width is `0.01028464624692194`. M4:
`hoeffding_halfwidth(4000, alpha=0.05)` = `sqrt(ln(2/0.05)/8000)`. M5:
`independence_halfwidth(0.8797710515240392, 4000, 32, k=2)`, INADMISSIBLE, see below. R1: the S8
exact cubic median over the 32 bins of the A_sens block, emitted at
`artifacts/c12_governed/coverage.json` ->
`s8_exact_model_coverage.cubic.A_sens.p.median`, printed at
`evidence/logs/c12_governed_coverage.log:300`, and the preregistration target named by
`docs/design/c12_known_limitations.md` L4 (lines 44-46).
R2: `0.8855234375` and the gap `5.7523859759607276e-03` at
`evidence/logs/c12_governed_coverage.log:304`, a SENSITIVITY number (L1). R3:
`0.8797616593431027`, reproduced to `1.1102230246251565e-16` at
`evidence/logs/c12_governed_coverage.log:297`; a CHECK on the exact-prediction machinery, never
the primary reference (L4).

Three readings and one warning.

* Inside. The observation sits inside the admissible k = 2 band, at `1.118635651213058`
  worst-case standard errors. The true standard error is at most `SE_worst`, so that is the
  LARGEST SE count the gap can carry: "about one worst-case SE", a NON-REJECTION here.
* Consistent. The same gap is `1.146747839029109` draw-clustered standard errors against the
  record's own `sd_coverage` `0.005016260576371323` (L5), smaller than `SE_worst`
  `0.00514232312346097` exactly as it must be: the recorded scatter is one realisation of a
  quantity the bound caps, so the bound cannot be said to understate it.
* Weaker check. Hoeffding's `0.02147347041733688` is `2.087915315878133` times the k = 2 band and
  also contains the observation — a check on the band, never a replacement for it.
* WARNING. The independence width (`0.00181808577582582`, half of the k = 2 figure) EXCLUDES the
  observation: its band stops at `0.8815891372998651`, far below `0.8855234375`. It is
  inadmissible because the 32 bins of a draw share one perturbation
  (`experiments/c12_nonlinear.py:283`), and it is `5.65685424949238` = `sqrt(32)` times narrower
  than the admissible half-width; the record's own naive `0.0008899248525954647` (L5, L10) is
  that same fiction at `k = 1`.

## 5. What this establishes, and what it does not

Establishes: at the recorded sampling design the measured near-null coverage is not rejected
against the declared model's exact prediction by a two-worst-case-standard-error tolerance, and
that tolerance was fixed without looking at the coverage.

Does not establish (each limitation is on record and is not restated here): that the curvature
implementation producing the prediction is certified (L3); that anything generalises beyond one
seed, one fixture, one separation and one label-only criterion (L6); that `cov_predicted` is
build-stable at the level a claim would need (L8); or anything about the annotated null-statistic
displacement (L9). It certifies no curvature, no calibration and no physical validity, and it does
not close the gate: a non-rejection is the whole result, no power statement is offered because no
alternative was specified, and nothing is said about the model being right.

## 6. Status

PROPOSED, awaiting theory review. No threshold is installed, no band is in force on the near-null
axis, and section 4 of `docs/design/c12_known_limitations.md` keeps its force — in particular
`0.8855234375` is still quoted only as a SENSITIVITY number (L1). The KB gate's two recorded reds,
`test_a10_staleness` and `test_A12_citations_resolve`, are untouched here and remain red
(`tests/test_kb_integrity.py:839`, `tests/test_kb_integrity.py:1030`).
