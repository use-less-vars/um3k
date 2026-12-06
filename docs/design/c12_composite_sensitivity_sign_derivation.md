# C12 composite sensitivity — sign derivation

**Scope.** `emfit/c12_inversion.py:901-918` states that the amplitude part of the production
error slope is `+J_A (S @ c)` because `amplitude_sensitivity` is a NEGATED map derivative and
`dA_hat/du = -(S @ c)/s_k`; the reviewer's proposed intermediate is `dG/du = -(c/s_k)`. This
note derives the sign of the production relation from the code's own definitions, records the
machine check that was written to confirm it, and states exactly what that check did and did
not establish.

**Result.** The derivation is carried out in full below (§2) and is exact at `u = 0`. The
machine check that was to confirm it **failed**: six gated checks (`C_A`, `C_B.1`, `C_B.3`,
`C_D.1`, `C_D.3`, `C5`) report non-zero exact rational residuals, and the script exits 1. Per
the run rules of this task the script was **not** modified to make the checks pass, and the
verdict is therefore

> **NOT ESTABLISHED.**

**STATUS NOTE, added after run 2 — supersedes the verdict line above.** The verdict is now
**DERIVED UNDER RESTRICTION**; see §7. Run 1's failures were diagnosed as the two harness defects
of §3.2, were repaired there (`_draw` now honours `x = beta d`; `C_B.1`'s `d_m_dg` pairing is
aligned), and run 2 passes every gated check with exact rational zeros and exit code 0. The
paragraphs below are preserved as the run-1 record.

The failures are localised in §3.2 to two defects in the *harness* (a draw generator that
violates the production link `x = beta d`, and a reversed index pairing in `C_B.1`), not to the
algebra of §2. That localisation is recorded here for the owner of the script; it is a
diagnosis, not a check, and it does **not** upgrade the verdict. A corrected harness must be
re-run before the sign is claimed as established.

---

## 1. Symbols

Every symbol below is defined in the production code; the `file:line` is the **definition**, not
a use.

| Symbol | Definition site | What it is |
|---|---|---|
| `M` | `emfit/c12_inversion.py:194` (`real_layout_matrix`) | real `4x4` acting on `(Re A+, Im A+, Re A-, Im A-)`; embeds `_complex_pair_matrix` `:169`, `_interleaved` `:156`, `_real_action` `:142` |
| `x` | `emfit/c12_inversion.py:195` (docstring "at `x = beta d`") | the phase; `x = beta * d` with `beta` declared and `d` the record separation. **The only way anything enters `M`.** |
| `dM/dx` | `emfit/c12_inversion.py:213` (`real_layout_derivative`) | formal `cos' = -sin`, `sin' = +cos` applied to the same matrix |
| `S` | `emfit/c12_inversion.py:241` (`amplitude_sensitivity`), body `:257-265` | `4x2`; `:260` `dM/dRe G =` explicit zero `4x4`; `:261` `dM/dIm G = (d/d_m) * real_layout_derivative(x)`; `:263` `S[:,0] = -M^-1 (dM/dRe G) A`; `:264` `S[:,1] = -M^-1 (dM/dIm G) A` |
| `v`, `A_hat` | `emfit/c12_inversion.py:169-183` | `M A_hat = v`, `v = (A+ + A-, A+ e^{-jx} + A- e^{+jx})` |
| `G` | `emfit/gamma_supply.py:617` (`G: np.ndarray`) | `(2n,)` real interleaved supply; `Re G_k == 0.0` exactly, `Im G_k = beta_k d_m` (built as `stacked[1::2] = beta * d_m` in `experiments/c12_chain.py:211-212`, passed as `G=stacked` `:221`) |
| `g_im` | `emfit/c12_inversion.py:872` (`magnitude = abs(beta[k]) * d_m`) | `beta_k d_m = Im G` |
| `block` | `emfit/gamma_supply.py:318` (`cov_product_g`), `:384-393`; used at `emfit/c12_inversion.py:855` | per-bin `2x2`; `u = b*d` `:384`, `odd_block` `:391`, `cov[1::2,1::2] = odd_block` `:393` ⇒ `block_k = s_k^2 G G^T` |
| `pivot` | `emfit/c12_inversion.py:856` (`:460` in the sibling path) | `argmax(diag(block))`; `block[0,0] == 0` ⇒ pivot `== 1` always |
| `c` (code name `factor`) | `emfit/c12_inversion.py:863` | `block[:, pivot] / sqrt(block[pivot, pivot])` `= s_k * G` exactly |
| `s_k` (code name `declared_scalar`) | `emfit/c12_inversion.py:900` | `||c|| / (|beta| d_m)`; equals `S_U` at `tests/test_c12_error_channel.py:103` |
| `a_error` | `emfit/c12_inversion.py:913` | the production slope that consumes the sign |
| `u` (reviewer) | **no code symbol** | the *relative* scalar on the product: `G_truth(u) = G(1+u)`, hence `x_truth = x(1+u)`. Nearest code object is `declared_scalar[k]`. Fixtures: `experiments/c12_chain.py` LEG1 `beta_true=(beta*d_m+eps)/d_m`; `experiments/c12_joint.py:123-128` (`_jac_u`, truth at `beta*(1+-eps)`); `tests/test_c12_error_channel.py:346` arm 7 FD `mult = 1+-h` |

### 1.1 Symbol collisions

| Collides | Distinction that must be held |
|---|---|
| **`u`** | In `cov_product_g` (`gamma_supply.py:384`, `u = b*d`) `u` is the **ABSOLUTE** product `beta_k d_m`. The reviewer's `u` is the **RELATIVE** scalar of the product (the multiplicative perturbation `declared_scalar[k]`). **These are different quantities with the same letter**; the whole derivation is about the relative one while the code's `u` is the absolute one. |
| `c` | pivot-column factor (`:863`) vs `cos x` in the `:197-207` docstrings |
| `s` / `s_k` | declared scalar (`:900`) vs `sin x` vs the local name `sensitivity` |
| `x` | phase `beta d` vs the interleaved product vector in the `gamma_supply.py` docstrings |
| `G` | `GammaSupply.G`, the interleaved `2n`-vector, vs the reviewer's `dG/du`; there is **no** matrix-level `G` in `c12_inversion.py` |
| `S` | `amplitude_sensitivity`, a `4x2` per bin — not a matrix over bins, not a diagonal scaling; the tests call the same scalar `S_U` / `s_k` |
| `g` | `GammaSupply.g = 1j*beta` vs the reviewer's `g = Im G` |

`"composite sensitivity"` appears **nowhere** in `emfit/` (grep: 0 hits). The object is the
`a_error` slope at `:913` and `jac_u` in `experiments/c12_joint.py`.

---

## 2. The derivation, step by step

Everything below uses only the definitions in §1. No small-angle, first-order or
large-`d_m` approximation is made anywhere.

**1. The estimator equation.** `M(x) A_hat = v` with `M` from `:194` and `v` from `:169-183`,
`x = beta d`. The estimator always solves with `M(x)` at the **declared** `beta`.

**2. The two G-columns of `dM/dG`.** `dM/dRe G = 0` exactly (`:260`): `Re G` never enters `M`.
`dM/dIm G = (d/d_m) M'(x)` (`:261`): because `x = beta d` while `Im G = beta d_m`, the link is
`dx/dIm G = d/d_m`.

**3. `S` is the plain Jacobian `dA_hat/dG`.** Differentiate `M A_hat = v` at **fixed** `v`:
`0 = (dM/dG) A_hat + M dA_hat/dG`, so `dA_hat/dG = -M^-1 (dM/dG) A_hat`, which is exactly
`:263-264`. The phrase "NEGATED map derivative" is a statement about the sign of
`-M^-1 (dM/dG) A`; it is not a sign trick. Column 0 is exactly zero.

**4. The block, the pivot, the factor.** `cov_product_g` builds
`block_k = u_k^2 (sigma_d^2 + sigma_c^2 + sigma_r^2) e1 e1^T` with `u_k = Im G` (`:384-393`),
i.e. `block_k = s_k^2 G G^T`. `block[0,0] == 0`, so `pivot = argmax(diag) = 1` always
(`:856`), hence

    c = block[:,1] / sqrt(block[1,1]) = s_k G          (exactly)

and `||c|| = s_k g_im`, so `declared_scalar = ||c||/magnitude` (`:900`) recovers `s_k`.

**5. What `u` actually does.** The supplier scalar is a systematic on the **product**. The truth
moves — `G_truth = G(1+u)`, hence `x_truth = x(1+u)` — while the **declaration is held fixed** at
the declared `beta` (the estimator always divides by `M(x)`). Therefore

    dA_hat/du = (dA_hat/dG)(dG_dec/du) + (dA_hat/dv)(dv/du)
              = S * 0                 + M^-1 v'(0).

**6. The data term.** Rows 1-2 of the phasor data carry no phase, and the far datum moves as
`d (1+u)`, so `v'(0) = x M'(x) A`. Substituting

    dA_hat/du = M^-1 x M'(x) A
              = M^-1 (d/d_m) M'(x) A * (beta d_m)
              = -S[:,1] g_im
              = -(S c)/s_k                                (since c = s_k G)

**Closed form.** `v'(0) = x M'(x) A`, `dA_hat/du = M^-1 x M'(x) A = -(S c)/s_k`. This is an
identity between derivatives, exact at `u = 0`; for finite `u` the linearisation leaves an
`O(u^2)` term (equivalently `O(u (A_hat - A))`).

---

## 3. The machine check

`experiments/c12_sign_derivation_check.py` (551 lines) checks §2 against the code's quantities at
8 independent exact-rational draws, seed `20240517`. Machine-readable output:
`experiments/c12_sign_derivation_check.json`.

**Engine, stated honestly.** `sympy` is not installed in the execution container and there is no
network, so there is no symbolic reduction here — the algebra of §2 is carried by this note. The
script uses exact rational arithmetic (`fractions.Fraction`), an exact Gauss-Jordan solve, and
dual numbers through the phasors. `cos x` and `sin x` are drawn as **independent** rationals (a
stronger trap than a consistent pair). Floating point appears **only** in the four mirror checks,
which ask a different question — whether this exact model reproduces
`emfit.c12_inversion`'s matrices.

### 3.1 Captured stdout, verbatim

Command: `cd /workspace && timeout 900 python experiments/c12_sign_derivation_check.py; echo EXIT_CODE=$?`

```text
[PASS] C0 block[0,0] == 0, so pivot == argmax(diag) == 1
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C1 c == s_k * G (pivot-column factorisation, :863)
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C1b s_k == ||c|| / (|beta| d_m)   (:900)
        expect zero: max |residual| over 8 exact rational draws = 0
[FAIL] C_A  dA_hat/du + (S @ c)/s_k == 0   [production claim, :901-918]
        expect zero: max |residual| over 8 exact rational draws = 1177/42
[FAIL] C_B.1  S is the PLAIN Jacobian dA_hat/dG:  M S + (dM/dG) A == 0
        expect zero: max |residual| over 8 exact rational draws = 1465/374
[PASS] C_B.2  the DECLARATION does not move: dG_dec/du == 0, so S dG_dec/du == 0
        expect zero: max |residual| over 8 exact rational draws = 0
[FAIL] C_B.3  the data term alone equals -(S @ c)/s_k
        expect zero: max |residual| over 8 exact rational draws = 1177/42
[PASS] C_C  dG/du = -(c/s_k):  FALSE, the actual derivatives are +G (truth) and 0 (declaration)   (reported, not gated)
        expect nonzero: max |residual| over 8 exact rational draws = 5
        -(c/s_k) equals: -5/2  (= -Im G = -5/2)
        |dG_truth/du - (-(c/s_k))| = |2G|: 5
        |dG_dec/du  - (-(c/s_k))| = |G|: 5/2
        dG/du is: +G for the truth's product (G_truth = G(1+u)); 0 for the declared product; never -(c/s_k) = -G
[FAIL] C_D.1  (dA_hat/du - S @ G) + 2 (S @ c)/s_k == 0
        expect zero: max |residual| over 8 exact rational draws = 1177/42
[PASS] C_D.2  dA_hat/du != S @ G (the naive rule is not accidentally right)
        expect nonzero: max |residual| over 8 exact rational draws = 2033/42
[FAIL] C_D.3  measured factor (S @ G)/(dA_hat/du) == -1 wherever non-zero
        expect zero: max |residual| over 8 exact rational draws = 293/32
[FAIL] C5  (d/d_m) Im G == x   (the code's dx/dIm G composed with Im G = beta d_m)
        expect zero: max |residual| over 8 exact rational draws = 37/8
[PASS] C6  dual-number data rate == x (dM/dx) A  (two routes agree before the solve)
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C3  S[:,0] == 0 and c[0] == 0
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] mirror M == c12_inversion.real_layout_matrix: max |diff| 0.000e+00
[PASS] mirror dM/dx == c12_inversion.real_layout_derivative: max |diff| 0.000e+00
[PASS] mirror dM/dx == float central difference of M: max |diff| 2.184e-11
[PASS] mirror S == c12_inversion.amplitude_sensitivity: max |diff| 0.000e+00

gated checks: FAILURES PRESENT
verdict: NOT ESTABLISHED
written: /workspace/experiments/c12_sign_derivation_check.json
EXIT_CODE=1
```

**What the run does establish.** `C0`, `C1`, `C1b`, `C3`, `C6` pass as exact zeros: the pivot is
always the Im component; `c = s_k G` exactly; `declared_scalar` recovers `s_k`; `S`'s Re column
and `c[0]` are exact zeros; and the dual-number data rate equals `x M'(x) A` exactly. The four
mirror checks pass at `0` and `2.184e-11`, so the exact model is the production model. `C_B.2`
passes but is a **tautology** (`lambda p: [F(0) * p["s_k"]]`): it *asserts* that the declaration
does not move rather than testing it, and must not be cited as evidence. `C_C`'s non-gated
pass is genuine but algebraically immediate given the passing `C1` (`c = s_k G` ⇒ `-(c/s_k) = -G
≠ +G` and `≠ 0`).

**What the run does not establish.** The five identities that constitute the actual claim —
`C_A`, `C_B.3` (= `C_A` restated), `C_D.1`, `C_D.3` and the structural link `C5` — are **not**
confirmed. `C_B.1`, which was to certify that `S` is the plain Jacobian, also fails.

### 3.2 Failure localisation (non-gated diagnostic — **not** a check)

Recorded so the script's owner can act; it does not alter the verdict. Two harness defects were
identified by read-only instrumentation (`importlib` of the script; the script itself was **not**
edited):

1. **`_draw` violates the production link.** `x`, `beta` and `d` are drawn as three independent
   rationals, so `x = beta d` — the identity asserted at `emfit/c12_inversion.py:195` and
   required verbatim by step 2 of §2 — holds at **1 of 8** draws (`draw 3: x=3, beta*d=3`; e.g.
   `draw 1: x=2/5` vs `beta*d=65/16`). `C_A`/`C_B.3`/`C_D.1` residual then equals
   `M^-1 (x - beta d) M'(x) A`, and `C5`'s residual equals `x - beta d` exactly. At a point with
   `x = beta d` honoured, `C_A`, `C5` and `C_D.3` are exact zeros.
2. **`C_B.1` pairs the wrong columns.** `build_point` stores
   `d_m_dg = [dM/dIm G, dM/dRe G]`, but `C_B.1` indexes it with `j` in the order `(0, 1)` while
   `S`'s columns are `(Re G, Im G)`. The pairing is reversed, so `C_B.1` fails at **every**
   point, consistent or not (residual `308/225` at a fully consistent point); with the indices
   aligned it is exact zero.

Both defects are in the check, not in the algebra of §2, and neither is a refutation. They are
also **not** a confirmation: the corrected harness has not been run, so the verdict stands as
**NOT ESTABLISHED**. Correcting the script was out of scope for this run.

---

## 4. VERDICT: **NOT ESTABLISHED**

> **This is the verdict after run 1 only.** It is superseded by §7: after the two harness repairs
> of §7.2, run 2 passes every gated check and the verdict is **DERIVED UNDER RESTRICTION** (the
> restriction list is repeated in §7.5). The paragraph and list below are kept unedited as the
> run-1 record.

The gated machine check did not pass (six failures, exit code 1), so the sign is not established
by the check. The derivation of §2, if accepted, would carry the restriction list below;
it is recorded here as the *claim* whose verification is outstanding, not as a result.

1. **Pivot / Im component only.** The Re half is `0 == 0`: `Re G` is identical zero
   (`LOSSY_CASE_NOT_AUTHORISED`), `dM/dRe G = 0`, `S[:,0] = 0`, `c[0] = 0`.
2. **The declared block must be rank one with a positive pivot component** (`c = s_k G`);
   otherwise `:865-871` and `:462-465` refuse.
3. **`M` invertible, `x` not in `pi Z`** (`|cos x| < 1`): the conditioning gate.
4. **`beta > 0` and `d_m > 0`** so `magnitude = |beta| d_m > 0` (`:872-878`).
5. **A derivative identity at `u = 0`**, with an `O(u^2)` remainder for finite `u`.
6. **`beta > 0` only**; a negative `beta` would move the sign of `magnitude` and is refused at
   `:873`.

---

## 5. Relation to the reviewer's proposed route

Stated precisely, without editorialising.

The reviewer's identity `dA_hat/du = S * dG/du`, with `dG/du = -(c/s_k)`, is a **one-term chain**:
it treats `A_hat` as a function of `G` alone. `A_hat` also depends **explicitly** on the data,
through `M A_hat = v`, and it is the **data** that moves with `u` — the truth's phase moves while
the estimator's `M` stays at the declared `beta`. Under the code's own parametrisation the
declaration's `G` is **invariant** under `u`, so `dG/du = 0` for the declaration and the
reviewer's required premise is therefore **not merely unproven but false**; the truth's product
has `dG_truth/du = +G`, so `-(c/s_k) = -G` is the *negative* of the truth's derivative and is
neither of the two derivatives that exist.

That part of the relation is supported by checks that passed: `C1` (`c = s_k G` exactly, hence
`-(c/s_k) = -G`) and the non-gated `C_C` (`+G` vs `-G` off by `2G`; `0` vs `-G` off by `G`). The
`S dG_dec/du = 0` step rests on `C_B.2`, which passes only as a tautology (§3.1) and should be
re-tested rather than cited.

The stronger claim — that the sign is then established **exactly** at `u = 0` with an `O(u^2)`
remainder, a stronger result than the proof requested — is exactly what `C_A`, `C_B.3`, `C_D.1`,
`C_D.3` and `C5` were to certify, and they did **not**. As of this run it is **NOT ESTABLISHED**.
The structure is recorded in §2 so that a corrected harness can test it; §2 is an argument, not a
verified result.

---

## 6. What this does not establish

- **Not the finite-`u` magnitude.** Only a derivative at `u = 0` (and, per §4, not even that).
  The finite-`u` behaviour is the FD fixtures' job: `tests/test_c12_error_channel.py:346` arm 7
  and `experiments/c12_joint.py:123` (`_jac_u`).
- **Nothing about the `beta_link` channel**, and nothing about cross-bin correlations — `S` is
  per-bin.
- **Nothing about the Re component**: it is `0 == 0` by construction and proves nothing.
- **Nothing about the sign itself, as of this run.** The gated check failed; §3.2 explains why
  that failure is a harness defect, and a harness defect is not a proof.
- **Nothing about any code path other than the `a_error` slope** at `:913`.

**Entry points for a reader:** `emfit/c12_inversion.py:901-918` (comment), `:913` (`a_error`),
`tests/test_c12_error_channel.py:346`, `experiments/c12_joint.py:123` and `:213-216`,
`experiments/c12_error_channel.py:240-244`.

---

## 7. Run 2: the harness repaired, and the verdict

Added after §1-§6 were written. Nothing above is withdrawn: §3.1 and §4 record **run 1** as it
happened, and this section records what was changed, **run 2**, and the verdict that follows from
it. The repairs below are confined to the *harness*; not one assertion, tolerance, gating flag or
check was altered, weakened or removed, and the run-2 residuals are exact zeros rather than
"small".

### 7.1 What run 1 actually failed on

Six gated checks (not five): `C_A`, `C_B.1`, `C_B.3`, `C_D.1`, `C_D.3`, `C5`, script exit code 1.
They split cleanly into the two harness defect classes of §3.2 and into nothing else:

| Defect class | Checks it explains | Why |
|---|---|---|
| `_draw` violated `x = beta d` | `C_A`, `C_B.3`, `C_D.1`, `C_D.3`, `C5` | the residual is exactly `(x - beta d) * M^-1 (dM/dx) A` (`C5`'s is exactly `x - beta d`), so it measures an inadmissible input |
| reversed `d_m_dg` index pairing | `C_B.1` | `S[:,0]` (Re `G`) was paired with `dM/dIm G`, so `C_B.1`'s `j = 0` residual reduced to `(dM/dIm G) A` alone |

`C0`, `C1`, `C1b`, `C3`, `C6` and the four float mirror checks passed in run 1 and were never
touched.

### 7.2 Exactly what was changed, and why

Three edits, all in `experiments/c12_sign_derivation_check.py`. Each is a harness repair of the
kind §3.2 diagnosed; the algebra each check tests is untouched.

1. **`_draw` now honours `x = beta * d`** (`emfit/c12_inversion.py:195`). `beta` and `d` are
   drawn as before from the same `random.Random(SEED)` stream; `x` is no longer drawn
   independently, it is computed as `beta * d`. This is the production link that step 2 of §2
   needs for `dx/dIm G = d/d_m`. `cos x` and `sin x` remain **independent** draws, so the
   identities are still being asked to hold off the true `(cos x, sin x)` pair. The docstring was
   extended to say so.
2. **`build_point` stores `d_m_dg` in the same column order as `sensitivity`**: index `j` of
   `d_m_dg` pairs with `S[:, j]`, i.e. `j = 0` is `dM/dRe G` (an explicit zero `4x4`) and `j = 1`
   is `dM/dIm G`. `C_B.1`'s expression was **not** touched; only the stored order was aligned with
   it. The pair is now written in the same `(Re G, Im G)` order that §1's table uses for `S`'s
   columns.
3. **`C_B.2`'s note string** now says, in the run output itself, that the check is
   **TAUTOLOGICAL** and must not be cited as evidence. Only the note text changed: the
   assertion (`lambda p: [F(0) * p["s_k"]]`) and its gated status are exactly as they were.

No other file was touched by the repair. Note one deliberate non-change: the point built inside
`mirror_checks` still sets `x = 0.7` with `beta * d = 12e-3`, so it too violates `x = beta d`.
This is inert and was left alone — the four mirror checks read only `M`, `dM/dx` and `S`, which
are functions of the phase and of `d/d_m` and do not consume that invariant; changing it would
alter nothing that is compared.

### 7.3 Two controls: the repaired checks still bite

A harness repair is worthless if it also removes the check's ability to fail. Both defects were
therefore re-injected **in memory** (`importlib` of the script, monkeypatching `_draw` and
`build_point`; the file on disk was not touched) and the checks re-run:

- `x = beta*d + 1/3` at every draw → exactly `C_A` (`1315/756`), `C_B.3` (`1315/756`), `C_D.1`
  (`1315/756`), `C_D.3` (`1/4`) and `C5` (`1/3`, i.e. the injected offset itself) fail;
  `C0`, `C1`, `C1b`, `C_B.1`, `C_B.2`, `C_D.2`, `C6`, `C3` still pass.
- `d_m_dg` put back in run 1's reversed order → `C_B.1` alone fails (`12389/1530`); every other
  gated check passes.

Each defect explains exactly its own set of failures and nothing else, and neither repair
disarmed a check that was doing work.

### 7.4 Captured stdout, verbatim (run 2)

Command: `cd /workspace && python experiments/c12_sign_derivation_check.py; echo EXITCODE=$?`

```text
[PASS] C0 block[0,0] == 0, so pivot == argmax(diag) == 1
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C1 c == s_k * G (pivot-column factorisation, :863)
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C1b s_k == ||c|| / (|beta| d_m)   (:900)
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C_A  dA_hat/du + (S @ c)/s_k == 0   [production claim, :901-918]
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C_B.1  S is the PLAIN Jacobian dA_hat/dG:  M S + (dM/dG) A == 0
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C_B.2  the DECLARATION does not move: dG_dec/du == 0, so S dG_dec/du == 0
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C_B.3  the data term alone equals -(S @ c)/s_k
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C_C  dG/du = -(c/s_k):  FALSE, the actual derivatives are +G (truth) and 0 (declaration)   (reported, not gated)
        expect nonzero: max |residual| over 8 exact rational draws = 9/2
        -(c/s_k) equals: -7/8  (= -Im G = -7/8)
        |dG_truth/du - (-(c/s_k))| = |2G|: 7/4
        |dG_dec/du  - (-(c/s_k))| = |G|: 7/8
        dG/du is: +G for the truth's product (G_truth = G(1+u)); 0 for the declared product; never -(c/s_k) = -G
[PASS] C_D.1  (dA_hat/du - S @ G) + 2 (S @ c)/s_k == 0
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C_D.2  dA_hat/du != S @ G (the naive rule is not accidentally right)
        expect nonzero: max |residual| over 8 exact rational draws = 6575/252
[PASS] C_D.3  measured factor (S @ G)/(dA_hat/du) == -1 wherever non-zero
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C5  (d/d_m) Im G == x   (the code's dx/dIm G composed with Im G = beta d_m)
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C6  dual-number data rate == x (dM/dx) A  (two routes agree before the solve)
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] C3  S[:,0] == 0 and c[0] == 0
        expect zero: max |residual| over 8 exact rational draws = 0
[PASS] mirror M == c12_inversion.real_layout_matrix: max |diff| 0.000e+00
[PASS] mirror dM/dx == c12_inversion.real_layout_derivative: max |diff| 0.000e+00
[PASS] mirror dM/dx == float central difference of M: max |diff| 2.184e-11
[PASS] mirror S == c12_inversion.amplitude_sensitivity: max |diff| 0.000e+00

gated checks: ALL PASS
verdict: DERIVED UNDER RESTRICTION
written: /workspace/experiments/c12_sign_derivation_check.json
EXITCODE=0
```

Machine-readable output regenerated at `experiments/c12_sign_derivation_check.json`
(`gated_pass: true`, `verdict: "DERIVED UNDER RESTRICTION"`).

### 7.5 VERDICT: **DERIVED UNDER RESTRICTION**

Every gated check passes in run 2, at 8 exact-rational draws that honour `x = beta d`, with exact
rational residuals of `0` (no tolerance is involved: `fractions.Fraction` zero). The sign of
§2 is therefore established, under these restrictions:

1. **Pivot / `Im G` component only.** The Re half is identically `0 == 0`: `Re G` is
   `LOSSY_CASE_NOT_AUTHORISED`, `dM/dRe G = 0`, `S[:,0] = 0`, `c[0] = 0`.
2. **The declared block must be rank one with a positive pivot component** (`c = s_k G`);
   otherwise `:865-871` and `:462-465` refuse.
3. **`M` invertible: `x` not in `pi Z`** (`|cos x| < 1`), the conditioning gate.
4. **`beta > 0` and `d_m > 0`**, so `magnitude = |beta| d_m > 0` (`:872-878`).
5. **An exact derivative identity at `u = 0`**, with an `O(u^2)` remainder for finite `u`.

Two limits on how far this reaches, stated so the verdict is not over-read:

- **`C_B.2` is still a tautology** and is *not* part of the evidence. It asserts the declared-`G`
  invariance by construction (`0 * s_k`) instead of testing it; the run-2 log says so at the
  check itself. The invariance is a structural statement about the estimator (it always divides
  by `M` at the declared `beta`), not something this harness can falsify. It remains a
  re-testing target, not a citation.
- **Nothing here is about finite `u`.** The identity is exact at `u = 0`; the finite-`u` magnitude
  is the FD fixtures' job (`tests/test_c12_error_channel.py:346` arm 7,
  `experiments/c12_joint.py:123`). §5's refutation of the reviewer's `dG/du = -(c/s_k)` is
  unaffected by run 2 and now rests on `C1` (gated) plus the non-gated `C_C` (off by `2G` / `G`).

The derivation of §2 is thereby confirmed by the machine check as stated; it was **not** confirmed
by run 1, whose failures were harness defects and are recorded as such above.

