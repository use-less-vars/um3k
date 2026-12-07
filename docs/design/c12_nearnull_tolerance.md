# C12 — a near-null acceptance tolerance fixed by the sampling design, not the record

Status: PROPOSED, awaiting theory review. No threshold is installed here, no verdict moves, and
the C12 near-null gate stays OPEN (`docs/design/c12_known_limitations.md`, section 5).

## 1. What this note fixes, and what it does not

The record holds one near-null coverage number — `0.8853046875` in the CURRENT canonical artefact
(`artifacts/c12_governed/coverage.json`, s^3 curvature cross term) and `0.8855234375` in the
SUPERSEDED s^4 bytes it replaced, preserved verbatim at
`artifacts/c12_governed/coverage_v1_curvature_s4_superseded.json` — and one open question: how far
from the declared model's exact prediction may such a number sit before the difference deserves to
be read as a disagreement? The prediction is `0.8797735417416143` in the current artefact and
`0.8797710515240392` in the superseded one. Until a tolerance answers that question independently
of the measured coverage, it cannot be answered at all (`docs/design/c12_known_limitations.md`,
section 5). This note supplies that tolerance, in closed form, and nothing else.

It fixes the width of the sampling uncertainty of the recorded coverage estimate, derived from
the sampling design alone (`emfit/c12_nearnull_tolerance.py`; tests
`tests/test_c12_nearnull_tolerance.py`, eleven arms, no verdict asserted in any of them).

It does not fix: whether the declared cubic model is right; whether the curvature code
implementing it is certified; whether the estimate is "calibrated"; or the gate. No PASS and no
FAIL is installed, `0.6827` is not retired, no artefact is rewritten by this note, no experiment
is edited.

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
Popoviciu). The SCOPE of that inequality is part of the claim, so it is stated exactly: it bounds
the variance of the PER-DRAW fraction `Y_t` — one number in `[0, 1]` per draw — and it says
nothing at all about the 32 bins inside a draw, whose dependence is the entire reason the naive
width fails (section 4). Combined with independence ACROSS the 4000 draws — and with nothing
else, no assumption within a draw — it gives `Var(p_hat) = Var(Y)/N <= p (1 - p)/N`, hence

    SE(p_hat) <= SE_worst = sqrt(p (1 - p) / N)
                           = sqrt(0.8797710515240392 * 0.1202289484759608 / 4000)
                           = 0.00514232312346097

(`emfit/c12_nearnull_tolerance.py::worst_case_se`). The arithmetic above is on the SUPERSEDED
`p_primary`, because the band in force was frozen on it (section 4). Evaluated instead on the
current canonical `p_primary`, the same formula gives `0.0051422771461928805`, a difference of
`4.60e-08` in the standard error — the whole effect of the repointing on this note (section 4).

FIRST, this bound assumes nothing about within-draw correlation: it holds for every such
structure, positive or negative, known or unknown, so none is estimated, declared or tuned. The
32-bin dependence that invalidates the naive binomial width cannot invalidate this one. The only
independence assumed is BETWEEN draws, which is a property of the generating loop
(`SeedSequence([NL_SEED, trial])`), not of the bins.

SECOND, the width is a function of `p` and `N` only. Neither is a free parameter of the test: `p`
comes from the declared model, `N` from the frozen record
(`artifacts/c12_phase_probe/errors_n4000.npz`, seed 20240117). The band is `p ± k SE_worst`
(`near_null_band`), with the sole free symbol `k = 2` stated at the call site.

### This is an engineering tolerance, not a 95 % test

`k = 2` names two UPPER-BOUND standard errors. It is not two standard deviations of any known
distribution, and this note claims nothing beyond the bound itself. It is NOT a distribution-free
95 % confidence interval: no coverage level is computed anywhere here, and `SE_worst` is a
variance envelope, not a quantile, so `p ± 2 SE_worst` is not a `1 - alpha` confidence interval
for any `alpha`. It is NOT a 95 % test either: because `SE_worst` is merely an upper bound on the
true standard error, `2 SE_worst` is not the `1.96`-sigma cut of anything, and the false-rejection
rate of the rule "reject if the coverage falls outside the band" is NOT established as 5 %. Fixing
that rate at 5 % would need a separate distributional or concentration argument for the true
sampling law of `p_hat` — no such argument is made, and the conservative direction of the bound
does not by itself give one (a bound on a standard error is not a bound on a tail). What IS
asserted here is weaker and exact: a PRE-DECLARED, two-upper-standard-error ENGINEERING
TOLERANCE, fixed from `p`, `N` and `k` alone and applied unchanged to whatever the record reports.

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

Every value below came out of `emfit/c12_nearnull_tolerance.py` at full double precision; the
inputs are the record's. Rows marked HIST are the values in the SUPERSEDED artefact and are the
ones the frozen band was built on; rows marked NOW are the current canonical artefact.

| quantity | value | key |
|---|---|---|
| `p_primary`, exact cubic median, HIST (s^4) | `0.8797710515240392` | R1 |
| `p_primary`, exact cubic median, NOW (s^3) | `0.8797735417416143` | R1 |
| `SE_worst(p_primary, 4000)`, on the HIST `p` | `0.00514232312346097` | M1 |
| `SE_worst(p_primary, 4000)`, on the NOW `p` | `0.0051422771461928805` | M1 |
| k = 2 band, low endpoint (FROZEN) | `0.8694864052771173` | M2 |
| k = 2 band, high endpoint (FROZEN) | `0.8900556977709612` | M2 |
| frozen k = 2 half-width, on the HIST `p` | `0.01028464624692194` | M2 |
| recorded observation, HIST (s^4); gap to the frozen `p` | `0.8855234375`; `0.005752385975960728` | R2 |
| recorded observation, NOW (s^3); gap to the frozen `p` | `0.8853046875`; `0.005533635975960793` | R2 |
| `recorded_z` vs the FROZEN `p`, HIST observation | `1.118635651213058` | M3 |
| `recorded_z` vs the FROZEN `p`, NOW observation | `1.0760965118497758` | M3 |
| `p_limiting`, pure quadratic (`scaled_chi2_one_dof`) | `0.8797616593431027` | R3 |
| `recorded_z`, limiting (check only) | `1.1204243167505175` | M3 |
| limiting k = 2 band (check only) | `0.8694766662904568 .. 0.8900466523957485` | M2 |
| Hoeffding 95 % band (hw `0.02147347041733688`) | `0.8582975811067024 .. 0.901244521941376` | M4 |
| independence band (hw `0.00181808577582582`) | `0.8779529657482134 .. 0.8815891372998651` | M5 |

M1-M3: `worst_case_se`, `near_null_band`, `recorded_z` in `emfit/c12_nearnull_tolerance.py`,
`N = 4000`, `k = 2`; the frozen k = 2 half-width is `0.01028464624692194` and, recomputed on the
current `p_primary`, `0.010284554292385761`. M4: `hoeffding_halfwidth(4000, alpha=0.05)` =
`sqrt(ln(2/0.05)/8000)`. M5: `independence_halfwidth(0.8797710515240392, 4000, 32, k=2)`,
INADMISSIBLE, see below.

R1: the S8 exact cubic median over the 32 bins of the A_sens block, emitted at
`artifacts/c12_governed/coverage.json` -> `s8_exact_model_coverage.cubic.A_sens.p.median`; NOW at
`evidence/logs/c12_governed_coverage_s3.log`, HIST at `evidence/logs/c12_governed_coverage.log:300`;
and the preregistration target named by `docs/design/c12_known_limitations.md` L4 (lines 44-46).
Three scoping facts, all load-bearing:

* `p_primary` IS the model-exact coverage of the DECLARED cubic error model on the A_sens axis: it
  is computed from the model's own `mu` and `Sigma`, not fitted to the observed coverage, which is
  what makes the tolerance usable as an acceptance reference at all.
* It DOES consume the declared-curvature channel (`DeclaredCurvature`,
  `emfit/c12_inversion.py:943-957`), so it is NOT curvature-independent. The s^3 vs s^4
  cross-term correction moved it by `2.490217575035203e-06` absolute, `2.8305291140477576e-06`
  relative, and the tolerance inherits that dependence: a non-rejection is a non-rejection of the
  declared model INCLUDING its declared curvature, not evidence about the curvature channel on its
  own. Arm 11 bounds the consequence (below).
* It is DISTINCT from the pure-`chi2_1` limiting value `0.8797616593431027`
  (`scaled_chi2_one_dof()`), which was NEVER the primary reference: that number is a CHECK on the
  exact-prediction machinery (R3), and the two differ by `1.19e-05`, two orders above the
  repointing movement.

R2: `0.8855234375` with gap `5.7523859759607276e-03` at
`evidence/logs/c12_governed_coverage.log:304` (HIST), and `0.8853046875` with gap
`5.533635975960793e-03` at `evidence/logs/c12_governed_coverage_s3.log` (NOW). Both are
SENSITIVITY numbers (L1), in both versions of the record. R3: `0.8797616593431027`, reproduced to
`1.1102230246251565e-16` at `evidence/logs/c12_governed_coverage.log:297`; a CHECK on the
exact-prediction machinery, never the primary reference (L4).

Four readings and one warning.

* FROZEN, AND NOT REGENERATED. The k = 2 band in the table predates the repointing:
  `artifacts/c12_governed/nearnull_band.json` was emitted from the SUPERSEDED `p_primary` and still
  carries it (`p_primary = 0.8797710515240392`, `source_artefact.sha256 = 0cd75e9a…`). It is
  applied UNCHANGED to the regenerated observation, `0.8853046875`. Re-deriving it now would make
  it a band chosen after the number it judges, which is exactly the failure mode section 3 rules
  out; keeping it is the pre-declared choice, and both observations fit it.
* INSIDE, THEN AND NOW. The superseded observation sits inside that band at `1.118635651213058`
  worst-case standard errors; the current one sits inside it at `1.0760965118497758`. The true
  standard error is at most `SE_worst`, so those are the LARGEST SE counts the gaps can carry:
  "about one worst-case SE", a NON-REJECTION in both versions.
* CONSISTENT. The current gap is `1.0756122525927732` draw-clustered standard errors against the
  record's own `sd_coverage` (L5) and `1.0756218696770903` against the recomputed `SE_worst`
  `0.0051422771461928805`; the superseded gap was `1.146747839029109` against
  `0.005016260576371323`. In both versions the recorded scatter is at most `SE_worst`, exactly as
  the envelope requires, so the bound cannot be said to understate it.
* WEAKER CHECK. Hoeffding's `0.02147347041733688` is `2.087915315878133` times the k = 2 band and
  contains both observations — a check on the band, never a replacement for it.
* WARNING. The independence width (`0.00181808577582582`, half of the k = 2 figure) EXCLUDES both
  observations: its band stops at `0.8815891372998651`, far below `0.8855234375` and
  `0.8853046875`. It is inadmissible because the 32 bins of a draw share one perturbation
  (`experiments/c12_nonlinear.py:283`), and it is `5.65685424949238` = `sqrt(32)` times narrower
  than the admissible half-width; the record's own naive `0.0008899248525954647` (L5, L10) is
  that same fiction at `k = 1`.

### The sensitivity of the verdict to the repointing

The frozen band is retained, so the only question the repointing raises is whether the tolerance's
answer depended on the two digits that moved. It did not, and both bounds are absolute:

* ON THE PARAMETER. `|Δp| = 2.490217575035203e-06`, which is `2.42e-04` of the `1.0285e-02`
  half-width — three orders of magnitude below the quantity it would have to disturb.
* ON THE WIDTH. The induced shift of the half-width is `k |dSE/dp| |Δp|` with
  `dSE/dp = (1 - 2p) / (2 N SE)` for `SE = sqrt(p (1 - p) / N)`, which is `9.2e-08` — below
  `1e-06`, and equal to the measured difference of the two half-widths,
  `0.01028464624692194 - 0.010284554292385761`.

Arm 11 of the test file asserts exactly these two bounds; the frozen band is unchanged and the
verdict is insensitive to the repointing.

## 5. What this establishes, and what it does not

Establishes: at the recorded sampling design BOTH the superseded and the current canonical
near-null coverage are not rejected against the declared model's exact prediction by a pre-declared
two-worst-case-standard-error engineering tolerance, and that tolerance was fixed without looking
at the coverage.

Does not establish (each limitation is on record and is not restated here): that the curvature
implementation producing the prediction is certified (L3); that anything generalises beyond one
seed, one fixture, one separation and one label-only criterion (L6); that `cov_predicted` is
build-stable at the level a claim would need (L8); or anything about the annotated null-statistic
displacement (L9). It certifies no curvature, no calibration and no physical validity, and it does
not close the gate: a non-rejection is the whole result, no power statement is offered because no
alternative was specified, and nothing is said about the model being right. Two further
non-claims are load-bearing enough to repeat: the band is an ENGINEERING TOLERANCE, not a 95 %
interval and not a 5 %-level test (section 3), and `p_primary` is not curvature-independent — it is
the declared model's predicted coverage, declared curvature included (R1).

## 6. Status

PROPOSED, awaiting theory review. No threshold is installed, no band is in force on the near-null
axis, and section 4 of `docs/design/c12_known_limitations.md` keeps its force — in particular
`0.8855234375` and `0.8853046875` are both quoted only as SENSITIVITY numbers (L1). The canonical
repointing that produced the second number is recorded in
`artifacts/c12_governed/coverage_v2_provenance.json` (section `canonical_repointing`); the
superseded bytes remain at
`artifacts/c12_governed/coverage_v1_curvature_s4_superseded.json`. The KB gate's two recorded reds,
`test_a10_staleness` and `test_A12_citations_resolve`, are untouched here and remain red
(`tests/test_kb_integrity.py:839`, `tests/test_kb_integrity.py:1030`).
