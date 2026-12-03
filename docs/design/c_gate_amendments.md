# C-gate amendments — the R3 gate-design rule, the vacuous `C3` case (i), and the rebuilt case — 2026-12-03

Read-only analysis plus prose, in the manner of `docs/design/z0_quasistatic_ladder_2026-11-05.md`. No source
change, no host run, no commit, and no edit to the frozen prereg `docs/prereg/prereg_pulse_reflection_v6.md`
(sha256 `9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2`, 1082 lines, 74 800 B — unchanged by
this document, which only reads it). Three files touched: this one, one line appended to
`docs/kb/CORE/00_invariants.md` (entry 13), and entries `E3`, `E4` and `E5` in
`docs/handover/erratum_register.md`: `E3` records §3's finding, `E4` §5's verdicts, and `E5` the two
settle-cost section references that `C5` carries. The KB edit moves that file past its `PINS.json` pin;
re-pinning is `scripts/repin_kb.py`, which runs at commit time and was not run here.

**Postscript, 2026-12-03.** The rebuild this document specifies was implemented after it was written, at commit
`1689bea`, as `tests/test_c3_synthetic_gamma.py`: 15 tests (T0–T14) over its 4 arms and 5 mutations, green in
about half a second, importing `numpy`, `pytest` and `emfit.ports`, no solver and no artefact. It CONFIRMS §3 and
§4 — it measures exactly the closed forms below — and revises neither; §1, §4 and §6's status lines stand as written.

## 1. What this document is, and what it is not

It records four things:

1. the gate-design rule the theory review puts as R3 (`docs/handover/te_review_v7_request.md:80`);
2. the finding that `C3` case (i) does not discriminate, in the two forms that carry an impedance;
3. a rebuilt case (i) that does discriminate, with its numbers computed in closed form;
4. the retroactive audit of `C4`–`C10` that statement (iv) of the rule demands.

It does **not**:

- edit the frozen prereg, in any byte;
- assert that any gate passes. No `C3` synthetic harness exists in any form
  (`docs/analysis/se_mapping_v1.md:832`, and §7.5 of the same file), and nothing here creates one — this is a
  specification, not an implementation, and it has not been run against `emfit/` (as of 2026-12-03; see the
  postscript at the head of this document);
- ratify R3. Ratification is a filing act, not an analysis. This document treats the rule as operative and
  says why in §2: §7 already carries its conclusion at `prereg_pulse_reflection_v6.md:848-852`, so the rule
  is the frozen text's own epistemology stated generally, not a new constraint imported from outside;
- adjudicate `C1` and `C2`. Both sit outside the audit scope R3 (iv) asks for; `C1` is cited in §5 only as
  the exemplar of a gate that already satisfies the rule, and `C2`'s acceptance test is a printing
  requirement (`:700-703`), which is neither a pass nor a fail of the rule as stated.

## 2. The rule

`docs/handover/te_review_v7_request.md:80` puts it as four statements, drawn from
`docs/analysis/se_mapping_v1.md:818`:

> (i) no acceptance test may be built from the estimator's own constants; (ii) a null case must declare its
> truth independently of the estimator; (iii) a test that passes for every value of a parameter does not test
> that parameter; (iv) if ratified, the rule applies retroactively to `C1`–`C10`.

The authority *inside* the frozen text is §7's closing rule, verbatim
(`prereg_pulse_reflection_v6.md:848-852`):

> **Closing rule.** A passing code test is not a validated measurement. Every acceptance test above is a
> procedure plus a stated pass condition, and a gate passes only when that procedure runs on a record and the
> outcome is reported — record named, numbers printed, bars attached. A green unit test proves the code path
> executes; it proves nothing about what the instrument measures. No gate in this section is passed by
> argument, by inheritance, or by review alone.

The last sentence is the operative one for gate design. A gate whose pass condition is satisfied for every
value of the parameter it is meant to qualify is passed by argument: the argument that the procedure ran.
Statements (i)–(iii) are that sentence made checkable. Statement (iv) makes the check retroactive, which is
what §5 does.

## 3. The finding: `C3` case (i) does not discriminate

### 3.1 The text

`prereg_pulse_reflection_v6.md:716-721`, verbatim:

```
716:**Acceptance test.** Three synthetic cases, each with closed-form incident and reflected templates laid on
717:the same step grid: (i) pure forward, Gamma = 0; (ii) pure standing, |Gamma| = 1 at a known phase; (iii) an
718:intermediate |Gamma| at a known phase. Pass condition: recovered magnitude and phase land inside bounds
719:declared before the test, and the three recoveries are reported separately — a pooled statistic hides
720:exactly the case that fails.
```

`C3` is the gate v1 never passed and "the cheapest gate in the document" (`:713-714`). Its licence is
"Reading forward and reflected amplitudes separately at a plane that satisfies C1, and reporting Gamma_loc(x_s)
from a record" (`:722-723`); it explicitly does not license separation on a record whose incident waveform was
never recorded, or where one wave is so small that both probes are forward-wave dominated (`:725-727`). The
finding below is narrower than the licence: it concerns only case (i), and only the question of what case (i)
can discriminate.

### 3.2 The algebra, in the three forms the code offers

Three implementations exist; `se_mapping_v1.md:795-810` is the per-gate table of which form each gate imports.

**Form (c), the one the licence names.** The record carries `V` and `I` at one plane and the split is
`(V ∓ Z0 I)/2`, `Z0` a number supplied before the test runs. For a forward-only record the recorded ratio is
one number, `V/I = eta_rec`, so

```
Gamma_rec = (eta_rec - Z0) / (eta_rec + Z0)
```

which is what `se_mapping_v1.md` §7.2 records. It is identically zero exactly when `Z0 = eta_rec` — the
self-consistent case, in which it passes for *any* `Z0` — and non-zero in proportion to the impedance error
otherwise, in which case the verdict is a statement about `Z0`'s accuracy (statement about `C2`'s subject) and
not about separation.

Numerically, with the estimator's own constant for the line of record, `z0_power` — `emfit/modal.py:262-268`,
`z0_power = self.v_mode / self.i_mode` — equal to `47.364066848187235 + j1.6449807931078728`, and the
independently derived quasistatic `Z0 = 48.0237405` (`docs/design/z0_quasistatic_ladder_2026-11-05.md:335`,
quoted as `Z0_inf = 48.02 ohm (window 48.004–48.028)` at `:350`, reproduced at `:490` as
"48.0237405 against 48.023741"):

| synthesis uses | `Z0` in the split | `Gamma_rec` | `|Gamma_rec|` | `arg Gamma_rec` |
|---|---|---|---|---|
| `z0_power` (self-consistent) | `47.364067 + j1.644981` | `0` exactly | `0` | undefined |
| independent quasistatic | `48.0237405` | `-0.006616 + j0.017359` | `1.8577e-2` | `+1.9349` rad |

Both rows are vacuous as tests of separation: the first passes for every impedance, the second reports the
impedance difference and would report the same number for a perfectly separating estimator.

**Form (a), the `z0_power` variant.** By §7.1 the split is `(V ∓ z0_power I)/2`, so the algebra is the row
above with `z0_power` in place of `Z0`. It is in fact worse than form (c), not better:
`emfit/modal.py:470` `modal_forward_backward(a_e, a_h)` returns `0.5*(a_e + a_h), 0.5*(a_e - a_h)` and
`modal_station_phasors` returns `v = a_e*mode.v_mode`, `i = a_h*mode.i_mode` with `z0_power = v_mode/i_mode`.
Put the two together: `(V ∓ z0_power*I)/2` collapses to `v_mode*a_f` and `v_mode*a_b`. The impedance never
appears as a free number — it is already inside `v_mode` and `i_mode` — so in this form the impedance is not a
parameter the test can even vary. What §7.4 says in its favour is a different point: the cross-section clause
of `C2` is satisfied by construction when the mode is placed on the sampled plane (`se_mapping_v1.md:814`).

**Form (b), the one with no impedance.** `emfit/ports.py:681` `travelling_waves(v1, v2, d, beta)`, returning at
`:723`

```
(v1*exp(+jx) - v2) / (exp(+jx) - exp(-jx)),   (v2 - v1*exp(-jx)) / (exp(+jx) - exp(-jx))
```

with `x = beta*d`, refusing `sin(beta d)` near zero (relative `1e-12`, `:700-702`). Solving `v1 = 1`,
`v2 = exp(-j*phi)` with `phi = beta_true*d` and a declared `beta_hat*d = theta`:

```
Gamma_rec = ( exp(-j*phi) - exp(-j*theta) ) / ( exp(+j*theta) - exp(-j*phi) )
```

which vanishes identically when `theta = phi`, and at first order in `delta = theta - phi` is
`|Gamma| ~ |delta| / (2 |sin theta|)`. This form is **not** vacuous: `beta` enters as an inter-plane phase the
record carries independently of the estimator's algebra (`se_mapping_v1.md:824`). But note what it is
non-vacuous *about*: it is a test of the declared propagation constant, i.e. a statement about `C6`'s subject,
exactly as forms (a) and (c) report on `C2`'s. Passing it licenses that the splitter reproduces a declared
phase, not that separation works on a record.

### 3.3 Verdict

As written, `C3` case (i) has no version that both (a) can be implemented with the code in the tree and (b)
discriminates separation:

- forms (c) and (a) violate R3 (i) — the null is built from the impedance the estimator itself uses — and,
  when the impedance is declared independently, violate (ii)'s intent: the truth of the case is then a
  statement about `Z0`, not about `Gamma = 0`;
- form (b) satisfies (ii) but its pass/fail varies with `beta`, not with the separator.

The demonstration that this is not a pedantic distinction: an estimator hard-wired to return
`(v_plus, v_minus) = (v1, 0)` — no separation performed at all — reproduces `Gamma_rec = 0` **exactly**, and
therefore passes case (i) in every form, including form (b) at `delta = 0`. A case that the null splitter
passes is a case that certifies nothing. This is `E3` in `docs/handover/erratum_register.md`.

## 4. The rebuilt case (i)

Two arms, in form (b) only — the impedance forms cannot be repaired without importing `C2`'s subject into
`C3`'s acceptance. The rebuild keeps `C3`'s own clause: bounds declared before the test runs. It is implemented
at commit `1689bea`, as `tests/test_c3_synthetic_gamma.py` — see the postscript at the head of this document.

### 4.1 Arm A — matched, regression only, explicitly non-evidential

Declared `beta_true*d = beta_hat*d = theta`, `theta = pi/2`. Truth: `Gamma = 0` exactly, `v_plus = 1` exactly.
Every estimator in this family recovers `0` when `theta = phi`, including the null splitter. **Arm A is
retained and labelled non-evidential**: it can only catch regressions in the arithmetic, and it may never be
cited as evidence that separation works. It also fixes the grid and the refusal path
(`sin(theta) != 0`; `theta = pi/2` sits at the maximum of `|sin|`, the best-conditioned point).

### 4.2 Arm B — declared mismatch, the falsifying arm

The test declares both the truth (`phi = theta - delta`) and the estimator's input (`theta`); the truth is
therefore independent of the estimator's algebra, satisfying (ii). Chosen values: `theta = pi/2` exactly and
`delta = 0.01` rad, both exact in binary only through the declared constants — the numbers below are the
closed form evaluated, not a fit.

| quantity | closed form | value | a passing estimator must reproduce |
|---|---|---|---|
| `Gamma_rec` | `(1 - exp(+j*delta)) / (1 + exp(+j*delta))` | `5.0000416670833376e-3 ∠ -pi/2` | `|Gamma| = tan(delta/2) = 5.000042e-3`, `arg = -1.5707963267948952` |
| `v_plus` | `(1 + exp(+j*delta)) / 2` | `0.9999875000260416 ∠ +0.005` | `|v_plus| = cos(delta/2) = 0.99998750`, `arg = +delta/2 = +0.005` rad |
| `v_minus` | `(1 - exp(+j*delta)) / 2` | `4.999979166692708e-3 ∠ -1.565796326794895` | magnitude as `Gamma_rec * |v_plus|`; phase `-pi/2 + delta/2` |

`Gamma_rec = -j*tan(delta/2)` at `theta = pi/2`, so `arg Gamma_rec = -pi/2` in the algebra; evaluated it is
`-1.5707963267948952`, `1.33e-15` from `-pi/2`, and that remainder is the round-off of the evaluation, not a
property of the case — the quantity the harness bars at `1e-14` (`tests/test_c3_synthetic_gamma.py:442`). The
`delta/2` phase rides on `v_plus` and `v_minus` and cancels in the ratio. Declared bars, fixed before the run:
magnitude and phase of both `v_plus` and `Gamma_rec` within `1e-6` absolute of the closed form.

### 4.3 The non-vacuity check — mutations that must turn Arm B red

An acceptance case is only as good as the mutations it rejects. Each row is a change to the estimator, not to
the truth; every one of them must fail Arm B. `M1` is the mutation that passes the case as currently written.

| # | mutation | Arm A (matched) | Arm B (declared `delta`) |
|---|---|---|---|
| M1 | hard-wired splitter `(v_plus, v_minus) = (v1, 0)` | **passes** (truth is 0) | **fails**: `|Gamma| = 0` against `5.000042e-3` |
| M2a | constant scale error on both recovered waves, `v_plus -> c*v_plus`, `v_minus -> c*v_minus` | ratio green, **level fails** (`|v_plus| = c*cos(delta/2) != 0.99998750`) | **fails on the absolute-level arm only**: the ratio `Gamma` is scale-invariant and stays `5.000042e-3`, while `|v_plus| = c*cos(delta/2) != 0.99998750` |
| M2b | the same scale error on the forward wave only, `v_plus -> c*v_plus` | ratio green, **level fails** | **fails on both sub-verdicts**: `Gamma -> Gamma/c`, so `|Gamma| = 4.950536e-3` against `5.000042e-3` (measured `4.950536304041187e-3`; the closed form over `c` is `4.950536304042908e-3`) |
| M3 | outputs swapped, `v_plus <-> v_minus` | **fails**: `|Gamma| = 5.873e14` (see below) | **fails**: `|Gamma| = 1/tan(delta/2) = 199.99833333055554`; `200.0` is that number rounded |
| M4 | imaginary part dropped (real-only split) | passes | **fails**: `arg Gamma_rec = 0` against `-pi/2` |
| M5 | `beta` taken from the estimator rather than declared | passes | **fails** (the test supplies `theta`; an estimator that re-fits `beta` from `(v1, v2)` is not the object under test and must be excluded from this arm by construction, not by tolerance) |

The Arm A column is the *ratio* verdict unless a level is named: Arm A carries its truth `|v_plus| = 1` (§4.1),
so `M2a`, `M2b` and `M3` redden its level verdict too, while `M1`, `M4` and `M5` leave Arm A fully green — the
regression arm doing its only job. Arm A is still non-evidential: the NULL SPLITTER passes it (`E3`).

**Correction, 2026-12-03.** Two entries above said otherwise and are corrected in place: the Arm A column read
`passes` throughout — true of the ratio verdict, not the level — and `M3`'s Arm B value read `200.0`, the
rounding of `1/tan(delta/2)`. `M3` fails Arm A too: the swap hands `reflection()` a `v_plus` of `1.7e-15`, not
a refusal (`emfit/ports.py:739-741` rejects only an *exactly* zero forward wave), so `|Gamma| = 5.873e14` and
nothing raises. Authority: `tests/test_c3_synthetic_gamma.py`, commit `1689bea`: 15 tests (T0–T14) over its 4
arms and 5 mutations, green in about half a second.

`M2a` is why Arm B carries an absolute-level assertion and not only a ratio: a ratio-only test is blind to a
constant scale factor on the recovered forward wave. That lesson is on record at
`docs/design/GEN13_HANDOFF.md:23` — "A closed-box test will never catch a constant scale factor. Only an
absolute-level test against an analytic reference caught it." The analogue inside `docs/kb/CORE/00_invariants.md`
is invariant 8 under `## Epistemics`; the file contains no NTFF-tagged section, and the KB line added for this
finding (entry 13) sits in the same `## Epistemics` block.

### 4.4 What Arm B licenses, and what it does not

It licenses: "the splitter reproduces a declared `0.5%` wave ratio and its phase to `1e-6`, given a `beta`
declared to `1e-6`, on a synthetic record with no noise". That is a resolution floor for the algebra — it is
the strongest statement a synthetic case can make, and it is what `C3` is for.

It does not license: any statement about a captured record, any statement about `Z0`, or the reading that a
passing `C3` demonstrates separation on real data. `:725-727` already says the last of these; §2's closing rule
says all three.

## 5. Retroactive audit of `C4`–`C10` against R3 (i)–(iii)

Statement (iv) applies the rule backwards. "Truth independent" is (ii); "varies with the parameter" is (iii);
"estimator's constants" is (i). A gate that fails (iii) cannot fail at all: its pass condition is satisfied for
every value of the quantity it qualifies, so its licence is unearned.

| gate | (ii) truth declared independently? | (iii) does the pass condition vary with the qualified parameter? | (i) built from the estimator's constants? | verdict |
|---|---|---|---|---|
| `C4` | **yes** — a known sub-step delay injected by the test (`:734-741`) | yes at the declared bar (`T_beta` 1.5960 steps, or 1.1171 if 18–60 is admitted) | **weak** — (b)'s "propagated or scattered uncertainty" may be the picker's own resampling | passes (ii); weak on (i) in the uncertainty half |
| `C5` | **yes** — settle lengths 10525/18506/18964 steps from Part 1 §6.2 (`:755-759`) | **no in the second branch** — "or the residual is bounded below the tolerance the gate is being asked to judge" lets the claimant set both numbers | **no**, unless the residual comes from the same fit | fails (iii) as written |
| `C6` | **yes** — alpha/beta from routes independent of the referral (`:775-778`) | **no** — both branches of the pass condition are passes | no | **fails (iii) outright**: the gate cannot fail |
| `C7` | none — no numeric truth is declared (`:793-795`) | **no** — "justified" is satisfiable for every `R_src` | no | fails (iii): a reporting checklist, not a discrimination |
| `C8` | **yes** — a known termination at the port plane (`:807-809`) | **no** — the pass condition is that three things are *printed* | risk: a "known" termination computed by the same library is (i) in disguise | fails (iii) as written |
| `C9` | **yes** — the short is a physical standard, `|Gamma| = 1`, `phase = pi` (`:822-824`) | **no for magnitude** — see below | no | fails (iii)/(i) for magnitude calibration |
| `C10` | **yes** — a known load (`:838-840`) | **no unless the tolerance is frozen before the run** | no | passes (ii); (iii) only conditional |

Notes, one per gate, with the minimal repair each needs.

**`C4`.** The delay is injected by the test and the picker does not supply it, so (ii) is satisfied — this is
the best-formed gate in the section. The weakness is in (b): if the "scattered uncertainty" is taken over
resamplings of one synthetic record, the scatter measures the picker's own jitter and the test reports on a
quantity it chose. Minimal repair: take the scatter over independent realisations with noise from a declared,
external source; and declare one injected delay whose fractional part the picker's grid cannot represent
exactly, so that the bias is forced to be non-zero and the `1.5960`-step bar has something to bite on.

**`C5`.** The first branch ("the window is at or beyond the settle length") is a hard, independent
discrimination and satisfies the rule. The second branch is the violation: "bounded below the tolerance the
gate is being asked to judge" is satisfiable for any window whose residual is known, simply by naming a
tolerance above it, and the claimant names the claim. Minimal repair: the tolerance must be frozen from the
intended claim before the run, per operating point; and the residual must be computed from an extended-window
difference (window versus `2x` window), never from the fit being validated.

**`C6`.** Verbatim (`:775-778`): "Pass condition: agreement inside the combined bars, or disagreement reported
as a failure of the referral". Both alternatives are passes. The gate therefore passes for every value of the
fitted `alpha_hat` — R3 (iii) in its plainest form. The bars themselves are independent, so the repair is
small: make the second branch a **fail** of `C6` (a disagreement is information that the referral is
unqualified, not a discharge of the gate), leaving the reporting duty as the fail message rather than the pass
condition.

**`C7`.** "Pass condition: both runs printed, `R_src` justified, shift bounded and reported as its own term"
(`:793-795`). "Justified" is an argument, and `:852` forbids passing by argument. Every value of `R_src` admits
a justification, so the gate passes for every `R_src` and tests it not at all. The shift term is at least a
measurable quantity. Minimal repair: declare a bar for the PEC-versus-terminated shift *before* the run and
require the shift to fall inside it — i.e. require `R_src` to matter less than the bar for the claim being
made. `R_src`'s own value is then `C8`'s subject, and `C7` becomes a reporting gate, which is what it is.

**`C8`.** The truth is independent (a known termination), which satisfies (ii) as far as it goes; the pass
condition is that "the measurement, its bars, and its defining record are all printed" (`:807-809`), which is a
printing requirement and passes for every measured `Gamma`. Minimal repair: declare the termination's expected
reflection and a bar before the run, and require `|Gamma_measured - Gamma_standard|` inside it. If the
termination's expected value is computed by the same library that will later be measured, the gate is (i) in
disguise and the termination must be characterised by an independent route.

**`C9`.** The structural form is `C3` (i)'s, and the number is worth stating: at a short, `V = 0` exactly, so
`Gamma = (V - s*Z0*I)/(V + s*Z0*I) = -1` for **every** value of the current-channel scale factor `s`. The
control therefore cannot detect a mis-scaled current probe, yet passing it "licenses ... trusting the
instrument's absolute magnitude and phase calibration at the port plane" (`:822-824`) — a magnitude
calibration it never measured. Phase is genuinely tested: an absolute phase error moves `phase = pi`. Minimal
repair: add a second control whose `|Gamma|` is not unity (an offset short or a characterised load) so that
magnitude calibration must reproduce a value other than `1`; `|Gamma| = 1` is invariant to a common scale
error in both channels, which is exactly the error the licence claims.

**`C10`.** The known load is an independent truth, so (ii) is satisfied, and the gate is correctly gated behind
`C1`–`C9` because the residual is measured with the very instrument those gates qualify (`:834-836`). The rule
bites on "the tolerance the intended claim needs" (`:838-840`): if the claim may be restated after the residual
is known, the tolerance is chosen after the number and the gate passes for every boundary. Minimal repair:
freeze the tolerance per frequency and band-wide before the run, tied to the specific claim the run exists to
support, with restatement of the claim after the residual known treated as a new run.

**`C1`, for contrast (outside audit scope).** `:681-684` names the quasistatic `48.0237405 ohm` reference from
Part 1 §4.4 and requires the bound to be "declared before the test runs, carried as a bar and not as a point".
That is a gate that already satisfies all three statements: the truth is external, the bar precedes the
number, and the verdict varies with the quantity under test. It is cited here so that the audit is not read as
saying the section contains no gate that can pass. `C2`'s acceptance (`:700-703`) is a printing requirement —
both numbers and the shift printed — and is not scored against the rule.

## 6. What this document does not establish

- No harness was written and no test was run. §4 is a specification with closed-form numbers, checked by
  arithmetic only; the numbers in §3.2 and §4.2 were computed from the closed forms, not from `emfit/`. As of
  2026-12-03 §4 is superseded in that respect: `tests/test_c3_synthetic_gamma.py` (commit `1689bea`) runs
  §4.1–§4.3 and reproduces the closed forms through `emfit.ports`; §3.2 remains arithmetic only.
- `eta_rec` is quoted from the banked `z0_power` of the line of record and `48.0237405` from
  `docs/design/z0_quasistatic_ladder_2026-11-05.md`; their relation is not re-derived here, and §7.2 of
  `se_mapping_v1.md` records the same relation as **NOT CHECKED**.
- It does not rule on which decomposition the campaign should use, does not revisit `C2`, and does not
  re-score `docs/kb`'s gate states.
- It records a finding about `C3` case (i) and an audit of `C4`–`C10` against a rule that has been filed as a
  review question (`te_review_v7_request.md:80`), not answered. Both are filed in
  `docs/handover/erratum_register.md` — the `C3` finding as `E3`, §5's verdicts as `E4` — as is the
  settle-cost section reference §5's `C5` row reproduces from `:755` (`E5`). If R3 is rejected, §3 stands as
  a finding about vacuity and §5's verdicts lose their named standard but not their substance.

---

## Correction, 2026-12-03: the `C9` note (:288-295) and its citations

Appended, not edited in place. The `C9` row (`:248`) and the `C9` note (`:288-295`) stand as written, the
frozen prereg `docs/prereg/prereg_pulse_reflection_v6.md` is untouched (sha256
`9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2`, 1082 lines, 74800 B, read this turn), and
nothing above the rule that introduces this section has changed. Each item is a correction of record and
carries the number that proves it.

1. **The named repair fails its own criterion (`:293-295`).** The note asks for "a second control whose
   `|Gamma|` is not unity (an offset short or a characterised load)". An offset short has `|Gamma| = 1`
   exactly -- for real `s` the numerator and denominator below have equal modulus, the denominator being
   minus the conjugate of the numerator -- and measuring it shows only roundoff: at `G = -exp(-j*pi/3)`
   under a current-channel scale `s = 1.01`, `|Gamma'| =
   1.0000000000000002`, a magnitude error of `2.220446049250313e-16`, while `arg Gamma' - arg Gamma` moves
   `8.595733e-03` rad. The parenthetical is therefore wrong for the magnitude half it exists to serve. The
   second control must be a characterised load whose `|Gamma|` departs from unity by more than the magnitude
   bar, that is `S(G) = |dGamma/ds|` at `s = 1`, which is `|G^2 - 1|/2` -- measured `0.0` at a short and
   `0.375` at `G = 0.5` -- so that a `2e-3` bar resolves a differential scale error of `2e-3/S = 5.3333e-03`
   to first order, the exact root of `|dGamma| = 2e-3` being `5.340453938584732e-03` at `G = 0.5`.

2. **"Phase is genuinely tested" (`:292`) is refuted by the same paragraph's algebra.** The note derives
   `Gamma = (V - s*Z0*I)/(V + s*Z0*I) = -1` for every `s`. Let `s` be complex, which is what a phase error on
   one probe is, and the short is blind to phase as well: a short is `Z = 0`, so `V = Z*I` is identically `0`
   and `s` never reaches the ratio, the exactness being the definition's and not a measurement's. Measured
   `|Gamma + 1|` is `0.0` for `s = 1.01`, `1 + 0.01j` and `-1.0`, and `6.049052656823771e-17` for
   `s = 3.7 - 2.1j`; with `V` merely small (`1e-3`) instead of zero, the same test moves by
   `4.1232022796044987e-07` and `4.164225246654397e-07` for the first two of those `s`, so the blindness is
   the ideal short's and not the ratio's. An error common to both phasors cancels: for `c = exp(j*0.01)` on
   both channels `|dGamma|` is `5.552318350700071e-17` at `|Gamma| = 0.5`, last-ulp noise, an exact zero in
   exact arithmetic. The short thus grades the reduction's phase CONVENTION against `phase = pi`
   (`docs/prereg/prereg_pulse_reflection_v6.md:819`), which the frozen text does require, but it grades no
   per-channel phase gain. Both halves of the licence at `:826-827` must therefore be carried by the second
   control, a stronger repair than `:293` asks for.

3. **The invariance clause (`:294-295`) is true but not specific.** "`|Gamma| = 1` is invariant to a common
   scale error in both channels" holds, and the same statement holds for every other `Gamma`: a common factor
   cancels in `Z = V/I`. For `c = 1.01` on both channels the measured residue is `0.0` at `|Gamma| = 0.5` and
   `4.577566798522237e-16` at `|Gamma| = 1` -- zero in exact arithmetic, the residue last-ulp noise that
   depends on the arithmetic and not on `G`. What the second control fixes is the DIFFERENTIAL scale of the
   current channel, not the common one; the common scale is invisible to every Gamma and is `C1`'s subject
   (`:681-684`), so it cannot be the basis of the licence.

4. **Citation drift in the row and in the note (`:248`, `:291`); recorded, not fixed.** The licence sentence
   quoted as `(:822-824)` is not there: `:822-824` is the acceptance test, whose pass condition is "the new
   numbers meet the declared bars", while the licence is at
   `docs/prereg/prereg_pulse_reflection_v6.md:826-827` and the ideal values it compares against
   (`|Gamma| = 1`, `phase = pi`) are at `:819`. The row's citation of `:822-824` for the declaration
   `|Gamma| = 1`, `phase = pi` is off by three lines in the same way. Both citations stand as written above;
   the correct locations are recorded here so that a reader checking the frozen text finds them.

Provenance: every number above was computed this turn with `python3` from `Z0 = 48.0237405` ohm and
`Gamma = (V - Z0*I)/(V + Z0*I)`, each control's record taken as `I = 1` with `V = Z*I` and
`Z = Z0*(1+G)/(1-G)`, the perturbation applied to the current channel alone (`I -> s*I`, the differential
scale) or to both channels (`V -> c*V` and `I -> c*I`, a common factor), with no source change and no host
run, and the frozen prereg was read only.
