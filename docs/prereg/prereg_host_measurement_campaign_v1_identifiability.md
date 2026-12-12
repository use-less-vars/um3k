# Identifiability of method 2 (the known-short port reflection)

Analysis note on `docs/prereg/prereg_host_measurement_campaign_v1.md` (621 lines).

**Status.** Analysis note. Not a protocol, not a preregistration, not frozen. No run was executed to produce it and no
number below is a measurement: every number is either read from a banked artefact, computed in closed form from a
banked value, or counted from the text. It answers the request the protocol makes of its own reviewer in section
5.2(a) -- 'This document has not done that algebra' -- and nothing else.

**Amended 2026-12-12 (see J).** Two claims below are corrected by measurement: the null space contains **two**
independent gauge directions, not one (C.2) -- so `beta` is unidentifiable at every `N` = 1..9 -- and a cell bound on
the per-length offsets does not restore identifiability (C.2, section F.2). The TOTAL nullity is not 2 at every `N`:
with one free offset per length the small-`N` systems are underdetermined, so it falls 7, 6, 5, 4, 3, 3, 2, 2, 2 over
`N` = 1..9 and reaches the 2-dimensional gauge span only from `N` = 7 (C.2, J.1). The measurement is
`tools/analysis/identifiability_check.py` (commit `80c1657`), whose local log of record is
`.scratch/identifiability_run4.log` (479 lines, 39,162 bytes, EXIT 0, script runtime 449.01 s, pure ASCII, produced by
`python3 tools/analysis/identifiability_check.py` from the workspace root). Everything else below stands, and no old
text has been deleted.

**What the note does.** It writes the error model of method 2 down as a model, counts its unknowns, and asks whether
the matrix in section 9.1 determines them. It then checks the model against the code and against the one banked
artefact for this geometry. Where the text and the tree disagree, the tree is quoted line by line.

**What the note does not do.** It does not choose a plane, does not propose a fifth estimator, does not quote a port
reflection, and does not edit any file. It does not dispute the purpose of method 2. It disputes three specific
sentences in the text and one row of the matrix, and it says what would have to be true for those sentences to hold.

---

## A. Scope, inputs, and the short answer

### A.1 The question

Method 2 (protocol section 5) is the campaign's route to a port reflection that needs neither beta nor Z0. The route
is: measure a known termination at more than one length, and solve for the launch error. The protocol states this as
an aim and explicitly leaves the algebra undone. The question this note answers is the one the protocol says must be
answered before section 9.1 is frozen:

> Given the error model the protocol describes, how many independent shorted lengths are required, and does the
> matrix it proposes supply them?

### A.2 Inputs actually read

| Input | What was taken from it |
|---|---|
| `docs/prereg/prereg_host_measurement_campaign_v1.md` | sections 3, 5, 6, 8, 9, 10, 11, 12, 13, quoted verbatim where cited |
| `evidence/termination/build_A_50ohm_p51_plane.json` | the whole record: geometry, `line`, `s11`, `s11.station_phasors`, `s11_at_plane`, `s21`, `meta` |
| `emfit/studies.py` | the load stamping and its position guard (3190-3266), the station selection (2420), the module constants and their docstrings (1185-1225), the extraction-plane ordering guard (4611-4619) |
| `evidence/termination/run_build_A.py` | the flag semantics in its module docstring (line 88 and the flag table) |
| `emfit/ports.py`, `emfit/graded.py`, `emfit/frozen_beta.py` | `_two_wave_fit` outputs, `deembed_reflection`, `build_s11_graded_block` and why it is blocked |
| `docs/design/modal_port_wiring_design_2026-11-03.md` | what `--launch` is, so that the name is not proposed for reuse |

The artefact `evidence/termination/build_A_50ohm_p51_plane.json` is the only banked record of this exact geometry and
it is used throughout as the numerical ground for the closed-form checks in section G.

### A.3 Method and its limits

The algebra below is exact linear-algebra and complex-arithmetic on the model as the protocol states it, at one
frequency. It assumes the launch is linear and time-invariant (protocol section 5.3's own first assumption). It does
not assume the launch box is small, reciprocal, lossless or scalar: those are exactly the restrictions that turn out
to be doing the work in the protocol's unknown count.

Limits, stated so they are not discovered later: (i) identifiability is a statement about exact noiseless data; a
weakly determined parameter can still be *estimated* with a large uncertainty, and this note distinguishes the two
where it matters; (ii) the fringe at a staircased termination is treated as an unknown multiplier, not modelled; (iii)
the transport factor is taken to be the single-mode one, and it is the protocol's own single-mode assumption, not an
extra one.

### A.4 The short answer, in five findings

1. **The launch box is a Moebius map with six real parameters, not a linear two-port with four.** The protocol's
   'a complex reflection plus a complex transmission' is the map restricted to a zero reverse-transmission term. The
   restriction is defensible; presenting it as the model is not, because the count of lengths is derived from it.
2. **A free short-plane offset per length makes beta unidentifiable at every N.** The symmetries are exact, not
   approximate: no number of shorted lengths recovers beta from a family of reflection measurements of the same
   termination. The protocol's minimum-N argument therefore cannot succeed as stated, however many lengths are run.
      [AMENDED 2026-12-12, see C.2 and J: the two constructed directions are null at every `N` = 1..9 -- `beta` scaling
   (`v_a`) and plane shift (`v_b`) -- so what survives is a 2-parameter family, not a 1-parameter gauge, and a cell
   bound on the offsets does not change it. The TOTAL nullity is not 2 at every `N`: with one free offset per length
   the small-`N` systems are underdetermined and it falls 7, 6, 5, 4, 3, 3, 2, 2, 2 over `N` = 1..9, reaching the
   2-dimensional gauge span only from `N` = 7.]
3. **The matrix in section 9.1 supplies one shorted length, not two**, and needs at least four under the protocol's
   own most favourable count and six under the general model. `M2` and `M3` are the same geometry at two step counts;
   `M5` is the intended second length and does not deliver one (section D, F4).
4. **The far-end PEC short the matrix specifies is not a short in this mesh.** The strip runs into the six-cell
   absorber on the far `x` wall and the mode is terminated by that layer, not by the metal behind it; the tree states
   this in its own words and refuses a load placed there. A short that is invisible is not a known termination.
5. **Two of the three sentences that carry the claim are false as written.** 'The two quantities in dispute are
   *cancelled*, not estimated' holds at the short's own plane and nowhere else: transporting the short's reflection to
   any plane the tool extracts at re-imports beta (and alpha), which is why section 6.2 rule 2 and section 3.2 cannot
   both be true. And the matrix's `M5` row names the wrong flag: `--n-line` does not change the distance from the port
   to a lumped termination.

What survives: the method is sound as a **calibration**, it does deliver a launch box that needs no Z0, and the
machinery to do it (a two-wave fit of the voltage at stations, which needs no current and no Z0) already exists and is
already over-determined. What does not survive is the counting, the termination, and the cost model that says two
extra runs suffice.

### A.5 What is not claimed

No claim that the campaign cannot produce a port reflection. No claim about the size of the fringe at a staircased
via. No claim that the port reflection is what the register should quote (that is section 13, Q3). No claim that any
number in this note is a measurement: sections G is closed-form arithmetic on banked values and is labelled as such.

---

## B. The measurement model, written down

### B.1 The chain, in the order the wave meets it

At the single frequency of the run (5.827786 GHz in the banked record), and with a single propagating mode at every
plane of interest, the chain from the source to the sampler is:

    source -> [launch error box] -> [line, length L, gamma = alpha + j beta] -> [known termination] -> back

The return trip multiplies by the same two factors in the reverse order, so the reflection seen at the launch box's
line-side port is

    Gamma_in = Gamma_T * exp(-2 gamma T)                                    (1)

where `Gamma_T` is the termination's voltage reflection coefficient **at its own plane**, and `T` is the electrical
distance from that plane to the box's line-side reference plane. `T` is a real length; it is unknown to sub-cell
accuracy, and section C.3 shows exactly what that costs.

### B.2 The launch box is a Moebius map

Any linear, time-invariant one-port network between the source and the line, observed only through the reflection it
presents, acts on a reflection at its line-side reference plane by a bilinear (Moebius) map:

    Gamma_meas = e00 + P * Gamma_in / (1 + e11 * Gamma_in)                  (2)

with `e00` the directivity term (the reflection the sampler sees with the line terminated in the box's own reference
impedance), `P = e10 * e01` the product of the two transmission terms, and `e11` the reverse term. Three complex
numbers, **six real unknowns**. Two structural facts follow immediately and are used later:

- `e10` and `e01` occur only as their product. **No one-port measurement of this kind can separate them**, at any
  number of lengths: the map is the observable, and the map contains the product.
- `P` and `e11` are not separately meaningful without a length convention: a shift of the reference plane by a
  distance `d` multiplies `Gamma_in` by `exp(-2 gamma d)`, which maps `(P, e11) -> (P x, e11 x)` with
  `x = exp(-2 gamma d)` and leaves `e00` alone. This is exactly the ambiguity of section C.3, seen at the launch end
  of the chain rather than the termination end.

The protocol's model is (section 5.2(a)): 'the launch error two-port contributes four real numbers at the single
frequency (a complex reflection plus a complex transmission, since it is a two-port at one frequency)'. Four real
numbers is the map (2) with `e11 = 0` and `P` taken to be a scalar transmission whose phase is referenced to the port
plane. That is a defensible restriction for a short, matched launch; it is **not** the general map, and the difference
matters here because `e11` is precisely the term that couples the (unknown) termination to the launch, and the
protocol's termination is a short, which maximises that coupling.

### B.3 The known termination, at its own plane and elsewhere

A PEC short imposes zero tangential electric field. For the single mode used to define the voltage, the reflected
voltage wave is the negative of the incident one, whatever the wave impedance is:

    Gamma_T = -1 at the short's plane, exactly, independent of Z0.          (3)

This is protocol section 3.2's claim and it is correct **at that plane**. The measurement is not made at that plane.
The tool extracts reflections at the port plane and at declared extraction planes; the short is at neither. Between
the short's plane and any extraction plane the wave travels the line, so the quantity the model needs is

    Gamma(T) = -exp(-2 gamma T) = -exp(-2 alpha T) * exp(-2 j beta T).       (4)

Two consequences, both quantified in section G with the banked `alpha` and `beta`:

- the magnitude is not 1: at `T` = 21.6 mm (port plane to the far wall) `|Gamma| = 0.986119`, a 1.39 % deficit;
- the phase is entirely a plane statement: at the same `T` the phase is -36.22 deg, and it is a beta-dependent
  number to first order.

So the known termination is known at one plane and must be *transported* to any other, and the transport is the only
place beta and alpha enter. Section C.4 makes the point sharp: the transport is not optional, because the short's own
plane is not a plane the tool can extract at.

### B.4 The observation equation and its inverse

Substituting (4) into (2), with `z = -exp(-2 gamma T)`:

    Gamma_meas = e00 + P z / (1 + e11 z)                                    (5)

Each run supplies one complex number (two reals). The inverse, which is what the campaign would actually publish,
is algebra, not a solver:

    Gamma_DUT = (Gamma_meas - e00) / (P - e11 (Gamma_meas - e00))          (6)

Equation (6) is verified numerically in section G.4 (round trip to machine precision). It is stated here because it
makes the elementary point that every parameter error in `(e00, P, e11)` lands directly on the published reflection;
there is no averaging that removes it.

### B.5 What kind of object the answer is

`Gamma_DUT` from (6) is a voltage reflection coefficient at a declared plane, normalised to the line's own `Z0`. The
*value* of a short's reflection does not depend on `Z0`, which is what makes (3) usable; the *meaning* of a reflection
coefficient does. So the calibration is Z0-free and the reported number is not, and section 5.4's refusal to claim the
register's number is load-bearing rather than modest. Any published reflection must therefore state its normalisation
as well as its plane; the protocol's section 6 catalogue states planes only.

---

## C. Identifiability

### C.1 The count

Let `N` be the number of distinct shorted lengths, each with one complex observation. Write `2N` for the real
observation count. The unknowns, under each reading of the model:

| Reading | Unknowns | Real unknowns | Minimum N | Matrix supplies |
|---|---|---|---|---|
| R1: `e11 = 0`, gamma declared, one common short offset | `e00`, `P`, offset | 2 + 2 + 1 = 5 | 3 | 1 |
| R2: full Moebius, gamma declared, one common offset | `e00`, `P`, `e11`, offset | 6 + 1 = 7 | 4 | 1 |
| R3: `e11 = 0`, gamma declared, one free offset per length | `e00`, `P`, N offsets | 4 + N | 4 | 1 |
| R4: full Moebius, gamma declared, one free offset per length | `e00`, `P`, `e11`, N offsets | 6 + N | 6 | 1 |
| R5: full Moebius, alpha and beta also to be found from these runs, one common offset | `e00`, `P`, `e11`, gamma (offset is a gauge) | 6 + 2 = 8 | 4 | 1 |
| R6: one free offset per length **and** beta unknown | as R4 + beta | -- | none | 1 |

'Matrix supplies 1' is not a slip: section 9.1 lists `M2` (2400 steps) and `M3` (4800 steps) as two rows, and they
are the same geometry at two step counts -- the protocol says so itself ('as M2, `--nsteps 4800`'). Two step counts
are a convergence test, not a second length. `M5` is the row that was meant to be the second length. Reading it
against the tree, it is not one (D, F4). **The matrix therefore supplies one length against a minimum of three, and
one against a minimum of six under the general model.** R5 is the cheapest of the rows that declare nothing: four
lengths, because a *common* offset is a gauge and not a counted unknown (C.3), and gamma comes from the same runs
rather than from the station fit.

The reading that the protocol itself adopts is ambiguous between R1 and R3: it says four real numbers for the box (R1)
and 'one unknown offset per length' (R3). R3 is the harsher of the two readings it takes simultaneously, and it is
harsher in the direction that matters, so it is the one carried forward. Under R3 the minimum is four lengths and the
protocol has one.

### C.2 Degeneracy 1: a free offset per length destroys beta at every N (R6)

This is the finding that the protocol's minimum-N argument does not survive, so it is proved rather than asserted.

Take the shorted lengths `L_k = L_0 + k * dL`, `k = 0..N-1`, and let the short for run `k` sit at an effective
electrical distance `T_k = L_k + delta_k`, with `delta_k` real and unknown (the protocol's 'where the short actually
sits, in the modal phase reference', plus the mesh quantisation of the via or wall). Then

    z_k = -exp(-2 (alpha + j beta) T_k).                                     (7)

Observation gives `|z_k| = exp(-2 alpha T_k)` and `arg z_k = -2 beta T_k`. Eliminating the unknown `T_k` between the
two gives, for each run, one relation and one free length:

    alpha / beta = ln|z_k| / arg z_k                                         (8)

so each run constrains only the **ratio** `r = alpha / beta`, and the length scale `T_k` trivially adjusts to whatever
`beta` is proposed. Precisely: for any `beta' > 0`, set `alpha' = r beta'` and `T_k' = (beta / beta') T_k`; then

    exp(-2 (alpha' + j beta') T_k') = exp(-2 (r beta' + j beta') (beta/beta') T_k) = exp(-2 (alpha + j beta) T_k),

so every `z_k`, and therefore every observation through (5), is **unchanged**. The transformation is exact, invertible
and available for every `N`. Hence: **beta is not identifiable from a family of measurements of the same termination,
at any number of lengths, and the minimum-N argument cannot fix it.** The same statement appears in the banked record:
`line.beta` and `line.beta_two_wave` carry the identical value 232.79891853803187, i.e. the beta on the register comes
from the spatial fit across stations, not from any reflection ratio.

[AMENDED 2026-12-12, see J. The conclusion above stands, but the degeneracy is **not** one-dimensional. Measured with
`tools/analysis/identifiability_check.py` (commit `80c1657`), the analytic Jacobian has **two** independent null
directions at every `N` from 1 to 9, in both the 6-real map and the `e11 = 0` (4-real) restriction, so `beta` is
unidentifiable at every `N`. The two are

    v_a = beta scaling:  (alpha, beta, T_k) -> (lam alpha, lam beta, T_k / lam)
    v_b = plane shift :  (P, e11) -> (P, e11) exp(2 gamma CELL),  T_k -> T_k + CELL

with dimensionless non-zero residuals `r = ||J v|| / (||J||_F ||v||)` of **4.798e-19** .. **7.045e-18** over the analytic
column of all 18 free-mode rows (CHECK (i-d), log lines 100-117: the smallest non-zero value is `r_a` at `N` = 1 full map, the
maximum `r_b` at `N` = 6, and `r_b` is exactly 0.000e+00 at `N` = 1 in both free modes, the only exact zeros in the
table), and `|cos(v_a, v_b)|` rising from 0.2123 at `N = 1` to 0.5773 at `N = 9`, so the two are independent, not
near-parallel. The geometry is therefore unidentifiable in a **2-parameter family**, not a 1-parameter one. The TOTAL
nullity is a separate number and is **not** 2 at every `N`: with one free offset per length the small-`N` systems are
underdetermined, so it falls 7, 6, 5, 4, 3, 3, 2, 2, 2 over `N` = 1..9 (ranks 2, 4, 6, 8, 10, 11, 13, 14, 15 against
p = 9, 10, ..., 17; log lines 38-47), reaching the 2-dimensional gauge span only from `N` = 7. `v_b` is the freedom
already identified in C.3, equation (9). The residual floor through central differences instead of the analytic
Jacobian is 1.5e-11 .. 4.8e-10 at `h = 1e-6` (3.3e-12 at its best step, `h = 1e-5`), which is why a
finite-difference-only version of this check wrongly failed the shared-offset case; the analytic-vs-FD cross-check
(`||J_fd - J_an||_F / ||J_an||_F` = 8e-11 .. 4.9e-10, ranks agreeing in all 36 rows) is what licenses the analytic
number.]

The bounded version of the same symmetry is what a campaign can actually rely on: `delta_k` is not arbitrary, it is a
mesh quantisation (0.4 mm) plus a fringe. Restricting `|delta_k|` to a cell turns the exact degeneracy into a weakly
conditioned problem in which beta is pinned by the requirement that all the offsets stay small. That is a **prior, not
a measurement**, and it must be declared as one, because its size is precisely the fringe the protocol already flags
as unresolved (5.3) and the quantisation the mesh already imposes.

[AMENDED 2026-12-12, see J. The paragraph immediately above is **superseded**: the bound is now tested and it does
not work. Restricting `|delta_k|` to one 0.4 mm cell does not collapse the multi-start spread of `beta` -- free
offsets, full map, `N = 7`: bounded spread 0.7442 against unbounded 0.7199, a factor 1.034; free offsets, `e11 = 0`,
`N = 7`: 0.7896 against 0.7825, a factor 1.009; free offsets, full map, `N = 9`: 0.7708 against 0.7397, a factor
1.042 -- while the fitted residual rises from 3.4e-7 to 6.7e-5 (6.7e-5, 1.3e-2 and 2.0e-6 in the three cases) and
individual fits leave 0 to 2 offsets pinned on the bound, 1 or more in most starts. The mechanism is that `v_a` acts
by **scaling** the offsets (`T_k -> T_k / lam`), not by translating them: at the `beta` errors observed (`lam` up to
about 1.37) the offset motion required is **13.5 to 14.6 cells** (13.5 at the shorter lever, 14.6 at the longer), so
a one-cell box cannot absorb it -- it merely makes the fit inadmissible at the true solution, and the optimiser
trades a small residual for a large `beta` wander and parks offsets on the wall. **A bound on `delta_k` is therefore
not a substitute for a declared plane.** The only thing that does make `beta` identifiable is one declared and fixed
short plane -- a shared offset -- which gives nullity 1 from `N >= 4` under the 6-real map (rank saturates at 8) and
from `N >= 3` under the `e11 = 0` 4-real map (rank saturates at 6), with `beta` recovered to between 1.6e-14 and
3.6e-13 from every start (3.611e-13 at shared full-map `N = 4`, 5.006e-14 at `N = 7`).]

### C.3 Degeneracy 2: a common offset is a gauge, and what it does not spoil (R1, R2, R5)

Assume instead that the offset is the same in every run (one via stamp at different columns, same local structure):
`T_k = L_k + delta` with `delta` unknown and common. Substitute into (5) with `z_k = -exp(-2 gamma L_k)`:

    Gamma_meas,k = e00 + P x z_k / (1 + e11 x z_k),   x = exp(-2 gamma delta)  (9)

so `(P, e11) -> (P x, e11 x)` with `e00` fixed leaves every observation unchanged. `delta` is therefore **a gauge**:
the calibration determines `(e00, P x, e11 x)` and never `delta` itself. Three things follow.

- **What is invariant.** The calibrated reflection of any device, from (6), is `Gamma_DUT / x = Gamma_DUT
  exp(+2 gamma delta)` -- i.e. the DUT's reflection referred to a plane shifted by `delta`. The calibration is exact
  *at the plane where the short actually is*, and that plane is declared, not measured. This is not a defect: a
  declared plane is what section 6 asks for. It does mean the short's plane must be a declared number (a column, on
  the 0.4 mm grid), not 'the wall'.
- **What is nearly invariant.** `|Gamma_DUT|` is invariant up to `exp(2 alpha delta)`: with `delta` = one 0.4 mm cell
  and the banked `alpha` = 0.32357301 Np/m that factor is 1 + 2.59e-4. That is 0.24 of the 1.1e-3 step-sensitivity
  band in section 8.2, so a one-cell plane ambiguity is invisible in magnitude and quoted phase is not.
- **What is spoiled.** `P` and `e11` individually, as numbers, inherit the ambiguity: reporting the launch
  transmission as a calibration constant means reporting `P x`, whose phase moves by 10.67 deg per cell. If the
  campaign quotes a launch box (and section 8.2 requires the launch difference to be carried in the budget), it must
  quote it at a declared plane with the gauge named.

[AMENDED 2026-12-12, see J. The 10.67 deg per cell above is what one cell of plane error costs at the fitted `beta`; it
is **not** the phase budget a bounded or pinned campaign inherits, and quoting it as one overstates that budget by
about a factor of two. Measured with `tools/analysis/identifiability_check.py` (commit `80c1657`), the publishable
statement is conditional on the plane prior:

- **If the DUT plane is allowed to move with the gauge (`lam`)**, `|Gamma_DUT|` and `arg Gamma_DUT` are **exactly**
  invariant: 0.000e+00 and 0.0 deg at `lam` = 1.01, 1.05, 1.37 and 1.40, at both 20.0 mm and 21.6 mm.
- **If instead the DUT plane is pinned at its declared `T0`**, the damage from a `beta` error `lam` is: `lam` = 1.01
  -> -1.29e-4 in magnitude and -5.34 deg in phase; `lam` = 1.05 -> -6.47e-4 and -26.68 deg (21.6 mm: -6.99e-4 and
  -28.81 deg); `lam` = 1.37 -> -4.78e-3 and +162.6 deg; `lam` = 1.40 -> -5.16e-3 and +146.59 deg (21.6 mm: -5.58e-3
  and +129.51 deg).
- **Therefore** `|Gamma_DUT|` is publishable to 0.56 % or better even at a 40 % `beta` error, while `arg Gamma_DUT`
  is publishable only if the plane is allowed to move -- i.e. only by granting exactly the freedom that destroys
  `beta`. In the pinned or bounded regime the phase budget is at most 5.19 deg at the document's longest lever
  `T` = 21.6 mm, from `|dbeta| / beta <= 0.9 %` and `0.009 * 2 * beta * T = 0.09051 rad` (4.80 deg at `T` = 20.0 mm).
  That budget is already exceeded at the smallest perturbation tested: the pinned-case phase damage at `lam` = 1.01
  (`T0` = 20.0 mm) is -5.34 deg, above the 4.80 deg the same lever allows, so the phase is destroyed at `lam` = 1.01,
  not only at large `lam`. The prior is doing all of the work: the exact gauge sits 13 to 15 cells outside a one-cell
  admissible band.
- **The co-scaling that damage rests on.** The ablation scales `alpha -> lam alpha` **and** `beta -> lam beta`, i.e.
  it holds the loss tangent `alpha / beta` fixed; that assumption is declared here and is not a measurement. Under it
  the pinned-plane magnitude damage is `exp(-2 alpha (lam - 1) T0)` = 0.9944 at `lam` = 1.40 and `T0` = 21.6 mm, i.e.
  the 0.56 % above (-5.576e-3 measured). If `alpha` were held fixed instead, the pinned-plane magnitude damage would
  be exactly **zero** and only the phase would move: the magnitude robustness is a statement about `alpha`, the phase
  sensitivity a statement about `beta`.
- **Consequence.** A magnitude-only published `Gamma_DUT` is legitimate. A phase claim is not, unless a defended
  plane prior exists.

### C.4 What the short family can and cannot supply

From C.2 and C.3: the short family cannot supply beta. Therefore beta (and alpha) must arrive from a measurement that
is not a reflection ratio -- the spatial two-wave fit across stations, which measures `beta` from the *x*-dependence
of the phasors and is the estimator that already runs (`StationFit`, `beta_used` published). That is a clean
division of labour and it is available:

- the fit needs only `v`, `beta` and `alpha` (the voltage two-wave fit), not `i`, and not `Z0`;
- the banked record publishes `v_re`, `v_im`, `i_re`, `i_im`, `js`, `x_m` and `beta_used` for all nine stations, so the
  two-wave amplitudes are reproducible from the artefact with no code change;
- for a shorted run the two waves are comparable in size (`|B/A|` about 0.99), which is the *best*-conditioned case
  for the decomposition, not the worst: the loaded run's `|B/A|` is 0.326 and the load-free run's near zero.

What the short family *does* supply is `(e00, P x, e11 x)` -- four to six reals, from `N` lengths at two reals each.
That is the whole of method 2, and it is worth having.

### C.5 Conditioning of the short family on this mesh

The lever arm of the family is the differential phase between the shortest and longest short:

    2 beta dL per 0.4 mm column = 0.186239 rad = 10.671 deg.                 (10)

Under the frozen station window (10.4 mm .. 20.0 mm, nine stations at 1.2 mm, per `MS_X_FIRST`, `MS_X_LAST`,
`MS_N_STATIONS`) a station must lie in *front* of the short, and the load-column guard requires the stamped column to
satisfy `ix_port < ix < nx - n_pml`, i.e. `8 < ix < 56` (3.6 mm .. 22.0 mm). The admissible columns that leave the
whole window in front of the short are therefore 51..55 (20.4 mm .. 22.0 mm): **five columns, 1.6 mm of travel,
0.74496 rad (42.68 deg) in total**, and the nearest short is 0.4 mm from the last station -- inside the fringe region
the protocol says must be negligible. Section E.3 prices the two ways out.

The family is also a one-dimensional spiral: as `L` grows by `dL` the point `z_k` rotates by `2 beta dL` and shrinks
by `exp(-2 alpha dL)`. Distinguishing `e11` from `e00` and `P` on such a family is a small-arc extrapolation, and the
condition number grows as the arc shrinks. That is the quantitative form of 'the launch box is nearly degenerate with
the termination', and it is why the report of a launch box must carry the arc length (the set of lengths) beside it.

### C.6 Where Z0 actually enters

- In (3): nowhere. The short's reflection is -1 for any `Z0`. This part of the protocol's claim is right.
- In (4): nowhere. The transport factor is the propagation factor of the line and contains no impedance.
- In (2): everywhere, through the reference impedance of the box's own ports. `e00`, `P`, `e11` are what they are
  *relative to* whatever impedance the launch's line-side port is defined against, so the six numbers are not
  Z0-free even when the calibration does not need Z0 to be evaluated. This is the precise sense in which method 2 is
  'independent of Z0': it estimates a launch box without knowing Z0, and it does not estimate Z0.
- On the extraction route the code offers: the cut-plane ratio `gamma_plane = b_cut / a_cut` is formed from wave
  amplitudes split by `_wave_amplitude`, using `zc`. That split is exact only if `zc` equals the line's true `Z0`;
  otherwise the measured reflection is a Moebius map of the true one and `Z0` has re-entered as a systematic. That
  re-entry is suppressed by `(1 - |Gamma|^2)`: a 5 % error in `zc` moves a short's `|Gamma|` (0.986) by about 0.07 %,
  inside the 1.1e-3 band, and it takes a strongly mismatched record -- the loaded one, `|Gamma|` = 0.326 -- to move
  the magnitude materially, at about 7 % of it. The voltage two-wave ratio `B_V / A_V` has no `zc` in it at all.
  **The protocol's plane catalogue points the short's reflection at the one available quantity that re-imports Z0**
  (`s11_at_plane`, registered against `gamma_plane`), when a Z0-free one can be recomputed from the same fit's
  published stations: `gamma_v = amp_v[1] / amp_v[0]` is formed inside `StationFit` (`emfit/ports.py:1590-1596`) and
  is not a published artefact key, so the Z0-free route is a recomputation from the published phasors (C.4), not a
  lookup in the file.

### C.7 The count the matrix must satisfy, stated as a rule

For the protocol's own most favourable reading (R3), the number of distinct shorted lengths must satisfy `2N >= 4 + N`,
i.e. **N >= 4**, and **N >= 6** under the general map (R4). Add one row for a redundant observation, which is the only
operational content of section 8.2's requirement that the launch difference be *measured* rather than assumed:
**N = 5 (R3) or N = 7 (R4)**. The matrix supplies N = 1.

[AMENDED 2026-12-12, see J and C.2. The rule above sizes a system whose `beta` arrives from the station fit (C.4); it
does not make `beta` identifiable and must not be read as if it did. What makes `beta` identifiable is one declared
and fixed short plane -- a shared offset -- which leaves nullity 1 from `N >= 4` (6-real map, rank saturating at 8)
or `N >= 3` (`e11 = 0` 4-real map, rank saturating at 6). No bound on `delta_k` substitutes for that declaration.]

---

## D. Findings against the text

Each finding gives the sentence, what the tree or the artefact shows, and the consequence. Findings are ordered by how
much of the campaign they move.

### F1. The far-end PEC short is behind the absorber, so it is not a short

**Text (3.2).** 'A run mode that terminates the far end in a PEC short'; and (9.1, M2) 'far-end PEC short'.

**Tree.** `emfit/studies.py`, module constants (1185-1225): 'The strip runs into the six-cell absorber on the far `x`
wall, so the guided mode is terminated by that layer and not by the metal behind it; the residual reflection of the
termination is all the line has.' The extents are set together at 3148-3150 -- `nx = n_pml + n_ref + n_line`,
`ny = 2 * n_pml + n_strip + n_clean_lo + n_clean_hi`, `nz = n_sub + n_air + n_top` -- and the port plane separately at
3158, `ix_port = n_pml + n_ref`, i.e. `nx = 8 + n_line` and `ix_port = 8` at the defaults. The strip sheet spans
`x_cells = arange(ix_port, nx)` for the `E_x` edges and `x_points = arange(ix_port, nx + 1)` for the `E_y` edges
(3184-3189), i.e. it is metal *through* the six absorber cells to the far wall -- cells 8..61 and node points 8..62 at
`n_line = 54`. The load-position guard (3230-3240) states the consequence in the code's own words: 'the absorber
occupies the last `n_pml` cells before the far wall, and a load inside it is not a load -- the layer removes the
outgoing wave before the reflection can travel back, so the extraction reports Gamma = 0 whatever the element is
(DR-65).'

**Consequence.** Making the far wall PEC does not produce a short at the far wall; it produces (at best) a short behind
2.4 mm of absorber of unstated transparency. The reflection would be neither -1 nor 0 and would not be known. Putting
the termination *inside* the interior (a column, not the wall) is the only place the model in section B holds, and the
interior is where the guard requires it to be anyway.

**Action.** `M2`-`M5` must specify an interior termination plane on the 0.4 mm column grid, and section 3.2's change
must be described as a termination boundary condition at a column (which the shunt path already exists for: the
`shunt_c` branch stamps the vertical edge path from the ground plane to the strip, `column_path(cc, ix_load, j, 0,
k_strip)`). A driven-PEC version of that path is the same class of change section 3.2 authorises -- 'which far-end
condition is imposed' -- and is not a change to the update equation, the material map or the PML profile, so section
3.3 item 1 is not touched. It also removes the residual-reflection contaminant the module docstring names, because
behind a short there is nothing left to absorb.

### F2. 'The two quantities in dispute are cancelled, not estimated' is true at one plane only

**Text (3.2).** 'That is the whole reason this campaign can produce a port reflection without knowing Z0 or beta -- the
two quantities in dispute are *cancelled*, not estimated.' **(5.1).** '... they cancel in the ratio, given the known
termination.'

**Model.** Z0 does cancel, in the sense of C.6. beta does not: the model's known termination at any extraction plane is
`-exp(-2 gamma T)` (equation 4), not -1, and `gamma` is the disputed quantity. Section 6.2 rule 2 then makes the
short's reflection a P-CUT quantity, which is exactly a plane at which (4) must be evaluated with a declared `beta`.
The two statements cannot both hold.

**Consequence.** Method 2 is Z0-free and beta-*dependent*, with beta supplied by the station fit (C.4). That is still
a good method. It is not 'the two quantities cancelled'.

**Action.** Restate the claim as: 'the short's reflection is exact at the short's plane, where neither beta nor Z0
appears; every transport of it to another plane is a declared counted step with beta and alpha (6.2 rule 3), and the
calibration therefore estimates a launch box that is referred to the short's plane.' Delete 'cancelled' from the
sentence that also names beta.

### F3. The unknown count is inconsistent with itself, and the minimum N it implies is larger than the matrix

**Text (5.2(a)).** 'four real numbers at the single frequency (a complex reflection plus a complex transmission ...)';
'the short contributes one unknown offset per length'; 'The minimum number of standard runs follows from the unknown
count'.

**Model.** Four reals is the `e11 = 0` restriction (B.2); the general map is six. Combined with one offset per length,
the count is `4 + N` (R3) or `6 + N` (R4), giving N >= 4 or N >= 6 -- not the N >= 2 the matrix is written with. The
general map also carries `e11`, which for a *short* termination is the worst term to drop (the short maximises
`|Gamma_in|`, hence the weight of the `e11 Gamma_in` product).

**Consequence.** The protocol says the matrix 'is written with the count that derivation is expected to produce'. The
derivation, done, produces a count the matrix does not meet.

**Action.** Adopt one reading explicitly, state it in 5.2(a), and extend the matrix to N >= 4 (restricted) or N >= 6
(general) *before* freeze, per 5.2(a)'s own instruction that 'If the derivation asks for more lengths than the matrix
lists, the matrix is extended before freeze, not during execution.'

### F4. `M5` names a flag that does not move the termination

**Text (9.1, M5).** 'known short at a second line length (cancels launch)', configuration 'as M2, `--n-line` changed',
cells '289168 (UNVERIFIED)'.

**Two independent defects.**

1. **Wrong knob.** `--n-line` sets the line's length; the termination's distance from the port is set by
   `--load-at-mm` (absolute millimetres). `run_build_A.py`'s docstring says it: '`--n-line` sets the line (54 -> 62
   columns ...), `--load-at-mm` sets the load's position (and therefore dL between two runs)'. The code confirms:
   `ix_load = int(floor(load.position / cell + 0.5))`, independent of `n_line`. So with a lumped interior termination
   and a fixed `--load-at-mm`, changing `--n-line` lengthens the dead stub *behind* the termination and the mesh, and
   leaves the electrical distance from the port to the termination unchanged -- the opposite of what the row needs.
   (For a far-wall termination `--n-line` *would* move it -- but F1 removes that termination.) The instruction the
   matrix row copies is the protocol's own: 5.2(a) says 'Run the known-short configuration at two or more values of
   `--n-line`', so the wrong knob is in the method text and not only in the 9.1 row.
2. **The cells figure cannot hold.** `cells = 212 * 22 * nx = 4664 * (8 + n_line)`, which is 289168 only at
   `n_line = 54` (`nx = 62`; `62 * 212 * 22 = 289168`). Any change to `n_line` changes `nx` and therefore the cell
   count: `n_line = 62` -- the value `run_build_A.py`'s own docstring names for Run A (54 -> 62 columns) -- gives
   `nx = 70` and 326480 cells, and the twin's `n_line = 64` gives `nx = 72` and 335808 (`335808 / 4664 = 72`).
   '289168 (UNVERIFIED)' is not merely unverified, it is arithmetically impossible for the row as described.

**Action.** `M5` becomes 'same mesh, termination at a second column', with `--load-at-mm` resolved to an explicit
column and `--n-line` held at M2's value; the cell count then equals M2's exactly and the row costs M2's cost. If a
longer line is wanted (section E.3, option B), then the cells figure and the cost must be recomputed, not inherited.

### F5. The `P-CUT` row of the plane catalogue is three-way inconsistent

**Text (6.1).** `P-CUT` is 'the cut/launch plane at the port column', fixed by '`geometry.ix_port`;
`s11_at_plane.plane_index` (= 51 in `build_A_50ohm_p51_plane.json`)'.

**Artefact.** `geometry.ix_port = 8`, cell 0.0004 m, so `ix_port` is **3.2 mm**. `s11_at_plane.plane_index = 51`, and
`s21.planes_m = [0.0032, 0.0204]`, so index 51 is **20.4 mm** -- one column *downstream* of the 50 ohm load at column
50 (20.0 mm). That is not a plane the guard permits: at `emfit/studies.py:4609-4626` an extraction node column
strictly beyond the load's column sets `s11_at_plane_valid = False` with `s11_at_plane_invalid_reason =
'plane_beyond_load'` and raises a `RuntimeWarning`, the comment citing DR-19 (`s11_at_plane` = 0.049 beside `s11` =
0.326) as the reason the quantity is reported unavailable rather than as a number. The banked record carries no
validity key at all, only `basis`, `plane_index` 51, `magnitude` 0.043908 and `phase_deg`, so it predates the guard:
today's code would refuse the quantity, and this 20.4 mm plane value could not be produced again.

So the same table cell names two planes 17.2 mm apart. And the third element, `P-PORT = P-CUT + deembed_distance_m`,
points the wrong way: `s11.phase_deg`'s own basis text says it 'belongs to the one-wave station fit at the port plane',
de-embedded by `d = 7.2 mm` from the first station at 10.4 mm to the port at 3.2 mm, i.e. `P-PORT = P-CUT - 7.2 mm` if
`P-CUT` is the first station. There is no reading of the row in which all three entries are the same plane, and the
sign of the de-embed is inverted relative to the code.

**Consequence.** Section 6's premise is that 'the plane is part of the quantity's name'. The catalogue is the one place
where a mis-tag would propagate into the register unchallenged, and as written it would tag a 20.4 mm quantity as a
3.2 mm one.

**Action.** Split the row: `P-CUT` = the port column (`ix_port`, 3.2 mm); `P-X51` = the declared extraction plane
(`plane_index`, 20.4 mm), which is what `s11_at_plane` and `gamma_plane` actually register; and fix the sign of
`P-PORT` against the emitter's basis text. This is a text fix, available before freeze.

### F6. Section 8.2's demand for a *measured* launch difference is operationally undefined as the matrix stands

**Text (8.2).** 'A ratio (method 2) carries the difference between the two runs' launch content as its own uncertainty
term. The cancellation is exact only if the launch is identical; the declared uncertainty is therefore the measured
difference of the two launches, and zero is not an admissible value for it unless two runs at the same configuration
are shown to be bit-identical.'

**Model.** The launch is the unknown. Given `N` observations and a just-determined system there is no redundancy, so
the difference has no estimator: it is zero by construction when the system is square, and it is the residual when the
system has one row to spare. 'Measured' therefore requires `N >= min N + 1` -- which is the concrete reason for the
extra row in C.7, and it is not visible in the text.

**Action.** Say so: at least one redundant length, and the launch-difference term is the residual of the over-determined
system, reported as a number.

### F7. The fringe requirement of 5.3 is stronger than the text allows, and the weaker branch is not sufficient

**Text (5.3).** 'an evanescent fringe ... is either negligible at the measurement plane or identical between runs, so
it cancels in the ratio. ... The method's correctness rests on the fringe being *common* to both measurements, not on
its being absent.'

**Model.** Let the fringe contribute a fixed complex factor `f` to the termination reflection, `Gamma_L = f z`. Then
the fit returns `P' = P f` and `e11' = e11 f` (the same algebra as the gauge in C.3, with `f` in place of `x`), and the
inverted DUT reflection is `Gamma_DUT / f`. Being common between the short runs makes `f` a *constant*, not a unity:
the published reflection is biased by `1/f` and the bias does not shrink with more lengths. Numerically, a 1 % fringe
amplitude error is a 1 % error on the published magnitude, which is about ten times the 1.1e-3 step-sensitivity band
the campaign sets as its own convergence tolerance. And the fringe cannot be 'common' in the strong sense across runs
that move the termination: a fringe is attached to its termination and travels with it.

**Consequence.** Only the *negligible* branch is sufficient. 'Identical between runs' is enough to make the error
separable and constant, not to remove it.

**Action.** Replace the disjunction with: 'the fringe at the termination must be negligible at the station plane, and
the standoff that makes it so must be a frozen number, not a hope'; add the standoff test of E.7. Note also that the
DUT is a cut with a lumped element and the calibration termination is a solid via, so the two fringes are not the same
structure even at the same column -- the residual is bounded by design, not cancelled by it, and section 5.4's refusal
to claim a PEC short on a staircased edge 'until the mesh is shown to resolve it' is exactly right.

### F8. No declared-plane complex reflection is published today, and the two numbers that exist must not be combined

**Text (3.1).** The change proposed is to publish `A_V`, `B_V`, `A_I`, `B_I`, `beta`, `sigma_beta`, `reference_plane`,
residuals, and the `alpha` and `sigma_beta` actually passed.

**Artefact.** `s11.magnitude` = 0.32586326001662264 is 'modulus of B/A from `fit_beta(n_wave=2)`, referred to z=0,
plane-invariant at alpha=0, not de-embedded'; `s11.phase_deg` = -101.4186 'belongs to the one-wave station fit at the
port plane, NOT to the magnitude beside it'. The artefact's own `basis` says this, and `s11.role` is 'DIAGNOSTIC - not
graded' with the graded quantity blocked on a `frozen_beta_engine.json` that is not in the tree. So the pair
`(s11.magnitude, s11.phase_deg)` is **not** one complex number and cannot be used as one: combining them would mix a
two-wave modulus at z=0 with a one-wave phase at 3.2 mm.

**What is available for method 2 today:** `s11.station_phasors` publishes `v_re`, `v_im`, `i_re`, `i_im`, `x_m`, `js`,
`beta_used` and `fit_selected` for all nine stations, so the voltage two-wave amplitudes and `B_V / A_V` can be
recovered from the file with no code change. What is *not* available is the same thing for a shorted run, because no
short run exists. So the dependency is real but narrow: method 2 needs (a) the section 3.1 amplitudes (or an equivalent
refit of the published `v`) and (b) one shorted run per length. Section 3.1's `reference_plane` field is what makes
the answer's plane unambiguous; without it the gauge in C.3 has no declared home.

### F9. The matrix contains no device measurement, so method 2 as written is a calibration with nothing to calibrate

**Text (9.1).** `M0` is 'self-test: does the harness reproduce the reference artefact's keys and summary line'
(`--load-ohm 50`). `M1`, `M4` are method 1. `M2`, `M3`, `M5` are shorts. Nothing in the matrix is a *device* measured
through the calibrated path at the calibrated plane.

**Consequence.** Method 2's output is `(e00, P x, e11 x)` plus the plane gauge. The port reflection the campaign exists
to produce is `Gamma_DUT` from equation (6) applied to a loaded run -- and that loaded run is `M0`, which is described
as a self-test, or the banked record, which was measured with a different station window in general. Either way the
step is not in the matrix and its propagation is not in the uncertainty budget.

**Action.** Add the DUT row explicitly (one loaded run at the calibration's own station window), or state that the
banked loaded record is the DUT row and that the calibration window equals the banked window -- which forces the
window choice of E.2 rather than leaving it free.

### F10. `sigma_beta` is not published, so two of the protocol's own stop conditions have no threshold

**Text (6.2 rule 3, 10 item 7).** A plane change is refused where `beta_two_wave` differs from `beta` by more than 'the
declared tolerance'; 8.1 class 2 is fed by `line.sigma_beta_from_curvature`.

**Artefact.** `line.sigma_beta_from_curvature` is `ABSENT`, and `beta_two_wave == beta` to the last digit. A tolerance
cannot be declared against an uncertainty that is not computed, and a stop condition whose threshold is undefined is
not a stop condition.

**Action.** Section 3.1 already lists `sigma_beta` among the fields to publish; that is the right fix and this note only
records that it is **load-bearing for method 2**, not decorative: the short's phase is `-2 beta T`, so
`d(phase)/d(beta) = -2 T = -43.2 mm` of phase per rad/m of beta error, and with no `sigma_beta` the transport term in
the budget is unbounded.

### F11. The cost model is not the binding constraint; the standoff is

**Text (9.2).** 880.4 s for the matrix, 1760.8 s authorised, and the honesty note that the banked loaded run recorded
0.0171 s/step against the ladder's 0.0333. The 880.4 s is quoted from section 9.2 and is not re-derived here: it does
not decompose into a step count times either of the two rates below.

**Arithmetic.** Two per-run rates are in the tree, and only two. **Ladder**: 80.0 / 2400 = 0.033333 s/step, from the
step ladder itself -- `build_A_n_default_p51.json` at 2400 steps is 79.9955 s of wall, `build_A_p51_n4800.json`
151.3872 s and `build_A_p51_n9600.json` 296.5068 s, all three at 289168 cells. **Banked**: `meta.wall_total_s` =
40.9575 over 2400 steps = 0.017066 s/step, from `build_A_50ohm_p51_plane.json`, a single solve at the same 289168
cells. The factor between them is 1.95. The ladder rate is the conservative one: its per-step cost falls as the step
count grows (0.0333, 0.0315, 0.0309 at 2400, 4800, 9600), so it over-predicts (160.0 s against 151.4 s measured at
4800 steps). Per extra mesh column the average-rate *bound* is `4664 * 2400 * 1.1e-7` = 1.23 s at 2400 steps; the two
loaded solves measure it lower. At 289168 cells (`n_line` 54) the solve is 40.9575 s and at 335808 (`n_line` 64, ten
columns more) it is 44.2870 s (`meta.wall_seconds_loaded` on each record), so ten added columns cost **3.33 s**, i.e.
0.33 s per column at 2400 steps. The 335808-cell record's `wall_total_s` = 87.6365 is *both* solves -- 44.2870 loaded
plus 42.7917 twin -- so it is a two-solve total, never a per-run cost, and it must not be differenced against a single
solve; on the ladder rate that grid is 80.0 x 335808 / 289168 = **92.9 s**, a marginal of 12.9 s. Wall time at that
fixed grid also varies by tens of per cent between records, which makes 0.33 s an order of magnitude rather than a
rate.

**Consequence.** The envelope is not what limits the design. What limits it is the geometric requirement that the
termination be far enough from the station window (F7) and still in front of the absorber (F1) -- and, under the
frozen window, there is no such place: five columns, the nearest 0.4 mm from a station. Of the two ways out (E.3), one
costs no compute at all and one costs **3.33 s** per run on the measured marginal (ten added columns), or **12.9 s**
on the ladder rate.

### F12. `--launch` is taken, and the name a new flag would want is not available

**Tree.** `--launch` selects `lumped` or `modal`, the *port excitation shape* (default `lumped`;
`docs/design/modal_port_wiring_design_2026-11-03.md`). It is not a termination switch, and section 3.2's 'there is no
flag for a PEC short' is right.

**Action.** A termination flag or value cannot be called `--launch`; and the excitation shape is itself a launch-model
property, so if the campaign ever varies `--launch`, that variation is a change to the launch box's *structure*, not to
its parameters, and the six numbers of (2) do not carry across it. Section 3.2 should say that the excitation shape is
frozen across all method-2 rows.

### F13. The banked record already shows the `alpha` term is not negligible, and the loss-free branch is 12x the band

**Arithmetic (section G.1).** At `T` = 21.6 mm the transport magnitude is `exp(-2 alpha T)` = 0.986119, i.e. 1.39 %.
A fit that passes `alpha = 0` (the loss-free branch exists and the call site's choice is marked UNVERIFIED in section
3.1) would then model the short's reflection as magnitude 1 and be wrong by 1.39 % -- roughly 12 times the 1.1e-3
step-sensitivity band. Even a 10 % error in `alpha` moves the magnitude by 1.4e-3.

**Action.** The `alpha` actually passed must be published (section 3.1 already asks) and the shorted runs must use the
loss-aware branch, with the loss term carried explicitly in the budget. This is the one place where the protocol's
'insensitivity to the disputed quantities' does not hold even at the short's own plane, because alpha is a property of
the *line*, not of the termination, and it is disputed in exactly the same way beta is.

---

## E. What a sufficient design looks like

Nothing here is a protocol; this section states the constraint set, prices two ways of meeting it, and names the
publications that must exist before any of it can run.

### E.1 The termination

An interior shunt boundary condition at a node column: the strip shorted to the ground plane over the substrate
thickness at one column, on the 0.4 mm grid. Reasons, in order of weight:

1. it is the only place the mode is a mode (F1: the far wall is behind the absorber, and behind it there is nothing to
   measure);
2. it is exact for the mode and free of `Z0` (equation 3), which is the entire point of the exercise;
3. the edge path it needs already exists -- the `shunt_c` branch stamps exactly the vertical path from the ground plane
   to the strip -- so the change is a boundary condition on a known edge set, not new geometry;
4. it makes the two-wave decomposition *better*, not worse: `|B/A|` near 0.99 against 0.326 for the loaded run;
5. the guard already permits it: `ix_port < ix < nx - n_pml`, i.e. columns 9..55.

The residual risk, stated because it is not removable by construction: a via short's fringe and a cut-with-element's
fringe are different local structures, so the calibration's `f` (F7) is not the DUT's `f`.

### E.2 The station window

One requirement does most of the work here: **the whole station window must lie in front of the nearest termination in
every run.** Then (i) the two-wave fit is the same estimator with the same beta on every row, (ii) no station ever
coincides with a termination column, so `_station_fit_selection` never fires and `station_fit_n` is constant, and (iii)
section 3.3 item 4's rule is untouched because it never has to act. The banked record shows the alternative: with the
window ending at 20.0 mm and the load at column 50, the last station *is* the load column, `load_station_excluded = 1`,
and the published fit is over 8 of 9 stations (`station_fit_span_m` = 0.0084). A campaign that varies the termination
column through the window would change which stations are used from row to row -- the estimator would differ between
runs for a reason that has nothing to do with the physics.

Two concrete windows meet the requirement (station spacing must be an integral number of columns: 9 stations over a
span of `8 * k * 0.4` mm, spacing `k` columns):

- `10.4 16.8` mm: 9 stations, cols 26..42 step 2, span 6.4 mm. Nearest station unchanged from the banked run (10.4 mm,
  18 cells from the port), so nothing near the launch moves; the far three stations are dropped.
- `8.0 14.4` mm: 9 stations, cols 20..36 step 2, span 6.4 mm. More room downstream, but the nearest station moves from
  18 to 12 cells from the port plane, where the launch's own evanescent field is unquantified in the tree (UNVERIFIED,
  and testable: compare `beta` from the two windows on a banked load-free run before spending anything).

Cost of either: `beta`'s lever shrinks from 8.4 mm to 6.4 mm, i.e. from 112.0 to 85.4 deg of phase across the window,
and `sigma_beta` grows by about 8.4/6.4 = 1.31 in the ideal case -- a number that must be published, not assumed
(F10).

### E.3 Termination positions, standoff, and lever arm

`dL` per column 0.4 mm; differential phase per column 0.186239 rad (10.671 deg); the admissible columns are 9..55 under
the guard, and the requirement is a standoff `s` between the last station and the nearest termination.

| Option | Mesh | Window | Termination columns | Standoff | Travel | Total differential phase | Cost per run (s), measured / ladder |
|---|---|---|---|---|---|---|---|
| A (window moves) | `n_line` 54, 289168 cells | `10.4 16.8` | 44..55 (17.6..22.0 mm) | 0.8..5.2 mm | 4.4 mm | 2.05 rad (117 deg) | 41.0 / 80.0 |
| A, with s >= 2 mm | as A | as A | 47..55 (18.8..22.0 mm) | 2.0..5.2 mm | 3.2 mm | 1.49 rad (85 deg) | 41.0 / 80.0 |
| B (mesh grows) | `n_line` 64, 335808 cells | `10.4 20.0` (frozen) | 51..65 (20.4..26.0 mm) | 0.4..6.0 mm | 5.6 mm | 2.61 rad (149 deg) | 44.3 / 92.9 |
| B, with s >= 2 mm | as B | as B | 56..65 (22.4..26.0 mm) | 2.4..6.0 mm | 3.6 mm | 1.68 rad (96 deg) | 44.3 / 92.9 |

Cost column: the first number is measured, the second is the ladder rate (0.033333 s/step, F11); both are 2400-step
runs. A is priced by `build_A_50ohm_p51_plane.json` at 289168 cells -- 40.9575 s, a single solve -- and B by
`build_A_50ohm_twin_p51.json` at 335808 cells, whose `wall_seconds_loaded` = 44.2870 s is the measured figure and
whose `wall_total_s` = 87.6365 s is *both* solves and is not used here. B's ladder figure is 80.0 x 335808 / 289168 =
92.9 s. The A -> B marginal is 3.33 s measured and 12.9 s on the ladder rate; the per-column bound of 1.23 s at 2400
steps (F11) times ten columns is 12.3 s, consistent with the ladder marginal.

Option A changes a resolved flag value and nothing else; option B changes the mesh and therefore the cell count, and
moves the far wall from 24.8 mm to 28.8 mm, which also *increases* the dead stub behind the termination (harmless, but
it is a different structure and the run is not comparable to the banked record in `s21`). A is preferred: fewer moving
parts, identical cost to `M2`, and the banked artefact remains comparable at the port end. B is the choice if the TE
will not move the station window, and it is affordable (F11).

Under A the DUT must be measured at A's window, so the banked loaded record is *not* the DUT row (F9); one loaded run
at the calibration window is added. Under B the banked window is kept, but the mesh differs from the banked record's,
so comparability with `build_A_50ohm_p51_plane.json` is broken anyway. Either way: +1 run.

### E.4 The rows

Minimum viable method 2 under the restricted reading (R3, N >= 4) with one redundant row:

| Row | Configuration | Columns | nsteps | wall (s), ladder / banked |
|---|---|---|---|---|
| S1 | short at column c1 | 44 (or 47) | 2400 | 80.0 / 41.0 |
| S2 | short at column c2 | 47 | 2400 | 80.0 / 41.0 |
| S3 | short at column c3 | 50 | 2400 | 80.0 / 41.0 |
| S4 | short at column c4 | 53 | 2400 | 80.0 / 41.0 |
| S5 | redundant: repeat of c1 at a second station window, or c5 = 55 | 55 | 2400 | 80.0 / 41.0 |
| S6 | step sensitivity at one short (replaces `M3`) | as S1 | 4800 | 160.0 / 81.9 |
| S7 | the DUT at the calibration window (replaces `M0`'s role) | load at 50 | 2400 | 80.0 / 41.0 |

Total **640.0 s** on the ladder rate, **327.66 s** on the banked rate: 19200 steps (five rows at 2400, S6 at 4800, S7
at 2400) at 0.033333 and 0.017066 s/step respectively, against the 1760.8 s envelope -- 36.3 % and 18.6 % of it,
leaving 1120.8 s and 1433.14 s of headroom. The general reading (R4, N >= 6, plus one redundant row) is seven lengths
plus S6 and S7 = 24000 steps = **800.0 s** on the ladder rate and **409.58 s** on the banked one, 45.4 % and 23.3 % of
the envelope. The 628.8 s this paragraph used to state was wrong: it priced S6 at 148.8 s, i.e. 4800 steps at 0.031
s/step, a third rate that no record in the tree supports. S6 is 160.0 s on the ladder rate and 81.9 s on the banked
one. **Cost is not the obstacle to an identifiable design; the obstacle is that the matrix as frozen does not contain
one.**

**Which rate.** The two rates are host-linked, not model-linked: the three ladder points are `python` 3.12.15 / glibc
2.41 / cwd `/workspace` / a 512 MiB cgroup, while the 40.9575 s and 44.2870 s records are `python` 3.12.3 / glibc 2.39
/ cwd `/home/jojo/PycharmProjects/EE`. Nothing in the tree says which host the campaign will run on, so this note
plans on the **ladder rate**, the slower of the two, and quotes the banked rate as a lower bound -- a cost model that
under-predicts is what gets an envelope blocked. What settles it is one measurement: a single timed 2400-step solve at
`n_line` 54 on the campaign host, recording `wall_call_s`. `build_A_n_default_p51.json` is exactly such a run (77.8674
s call, 79.9955 s total), so the first campaign row re-prices every row after it; if it lands near 41 s the matrix is
18.6 % of the envelope rather than 36.3 %.

Note that S5's second copy of a short at a *different window* is the cheapest direct test of section 8.2's 'measured
launch difference' (F6) and of the fringe requirement (F7) at the same time: if `f` and the launch are what the model
says they are, the recovered box agrees to within the residuals; if the window is inside the termination's fringe, it
will not.

### E.5 Publications required before run 1

Beyond section 3.1's list, all of which method 2 uses, four things must be fixed in the text:

1. the **normalisation** of the published reflection (voltage, at a named plane, with the line's own `Z0`), because
   section 6 tags planes only (B.5);
2. `sigma_beta` for the calibration window, since the short's phase is `-2 beta T` (F10);
3. the `alpha` actually passed to the fit, and the branch (loss-aware or loss-free), because the transport magnitude
   moves by 1.4 % (F13);
4. the **gauge**: the statement that the calibration refers to the termination's declared column and that the launch
   box is reported at that plane (C.3).

### E.6 Tests that would catch each failure, at design time

| Test | Cost (ladder / banked) | Catches |
|---|---|---|
| residual of the over-determined system, relative, against section 10 item 9's 1e-3 | free | model form (R1 vs R2): a misfit concentrated in `e11` says the map needs the term |
| the same short at two station windows (S5) | 80.0 s / 41.0 s | fringe in the window (F7); window-insensitivity of the launch |
| one short at two step counts (S6) | 160.0 s / 81.9 s | the run's own convergence, which section 10 item 2 requires anyway |
| the recovered box from two disjoint length subsets agreeing | free | the gauge (C.3) is the only freedom left; if they disagree, `beta` is not being supplied |
| the recovered `\|Gamma_DUT\|` vs the banked loaded record at the same plane | free | the DUT-row gap (F9) |

### E.7 What no design fixes

Three residuals, stated so that no reader mistakes the calibration for an exact result:

1. **The gauge.** `delta` is declared, not measured. A one-cell declaration error is 2.59e-4 in magnitude (below the
   1.1e-3 band) and 10.671 deg in phase (far above any phase tolerance). Phase statements at a plane are therefore
   only as good as the declared column.
   [AMENDED 2026-12-12, see C.3 and J: 10.671 deg is what one cell of plane error costs at the fitted `beta`. It is
   not the phase budget of a pinned or bounded campaign, which is at most 5.19 deg at `T` = 21.6 mm (4.80 deg at
   `T` = 20.0 mm) at the observed `beta` spread -- a budget the pinned case at `lam` = 1.01 already exceeds.]
2. **The fringe ratio `1/f`.** Bounded by standoff and by the mesh, not eliminated; the calibration termination and the
   DUT are different local structures (F7).
3. **`beta` and `alpha`.** They enter through the transport, so method 2 is Z0-free but not beta-free; the
   independence claimed in section 5.1 is independence from *Z0*, full stop.

---

## F. Verdict, and the decisions this note asks for

### F.1 On section 3.2's central claim

Correct at the short's plane, wrong at every other plane, and the campaign reports at other planes. The repair is one
sentence, and it does not weaken the method: what is cancelled is Z0, and what is transported with beta is the short's
reflection itself.

### F.2 On section 5.2(a)

The candidate should be retained and the counting should be replaced. As written, the count is internally
inconsistent (four reals is a restriction of a six-real map, combined with one offset per length), it implies
`N >= 4` or `N >= 6` rather than the two rows the matrix provides, and the free-offset reading it states explicitly
makes `beta` unidentifiable at any `N` (C.2) -- so a reviewer following its instruction would derive a larger matrix
and still not obtain an identifiable system. The repair is to (i) declare the restriction, (ii) declare the offset
model (common vs per-length), (iii) supply `beta` from the station fit and say so, and (iv) size the matrix from the
count that results.

[AMENDED 2026-12-12, see C.2 and J. Repair (ii) is not a free choice between two priors. With per-length offsets the
two constructed directions `v_a` and `v_b` are null at every `N` = 1..9, so `beta` is unidentifiable at every `N`,
and a cell bound on `delta_k` does not remove it -- the multi-start spread of `beta` is unchanged to within 0.9 % to
4.2 % (factors 1.009, 1.034, 1.042). The TOTAL nullity is not 2 at every `N`: with one free offset per length the
small-`N` systems are underdetermined and it falls 7, 6, 5, 4, 3, 3, 2, 2, 2 over `N` = 1..9, reaching the
2-dimensional gauge span only from `N` = 7 (J.1). With one declared short plane it is a 1-parameter family and
`beta` is recovered to between 1.6e-14 and 3.6e-13. The campaign design must therefore rest on a declared plane,
not on a bounded-delta prior.

### F.3 On section 9.1

`M2` is not a short (F1), `M3` is not a second length, `M5` names a flag that does not move the termination and quotes
a cell count its own configuration cannot produce (F4). Two of the three shorted rows do not do what their purpose
column says. The matrix needs: a termination that exists, at four or more columns, with one redundant row, plus the
DUT row.

### F.4 Questions to add to section 13

**Q8 -- Is the termination an interior shunt boundary condition?** The far wall is behind the six-cell absorber and the
tree says so in its own words; a far-wall short is a short behind an absorber of unstated transparency. Recommendation:
yes, interior, on the column grid, in the change section 3.2 already authorises.

**Q9 -- Which reading of the launch box governs the count: four reals or six?** The difference is `N >= 4` against
`N >= 6`. Recommendation: state four reals *as a declared restriction* with its justification, and size the matrix at
the restricted count plus a redundant row (five lengths).

**Q10 -- Is the short's plane a declared column or a measured quantity?** It cannot be measured (C.3); it is a declared
number and it fixes the plane of every published reflection. Recommendation: declared column, published, and stamped
into the artefact beside the termination description.

**Q11 -- May the station window move, and to what?** Required to keep the whole window in front of the termination and
still match the banked nearest station: `10.4 16.8`. Recommendation: yes, resolved value frozen at that pair, with
`sigma_beta` published for it.

**Q12 -- Is the DUT row authorised?** Method 2 as written calibrates and measures nothing. One loaded run at the
calibration window closes the gap (80.0 s on the ladder rate, 41.0 s measured; E.4).

### F.5 If the answers are no

Then method 2 is not executable as specified, and the honest conclusion is the one section 10 item 4 already
anticipates: the campaign reports that the route named in section 5 did not yield a number, and the register's 45 %
plane disagreement (C2, `decision_queue.md:133`) is not addressed by this campaign. Method 1 is unaffected by
everything in this note: it contains no reflection ratio, no termination model and no short (its own assumptions --
the forward wave inside the line -- are a separate question and are not examined here).

---

## G. Worked numbers, from the banked record only

All numbers in this section use `line.beta` = 232.79891853803187 rad/m, `line.gamma_re` = -0.32357301 (so alpha =
0.32357301 Np/m), cell 0.0004 m, port at 3.2 mm, far wall at 24.8 mm, from
`evidence/termination/build_A_50ohm_p51_plane.json`. No run was made; these are closed-form.

### G.1 The transport factor

| `T` (mm) | 2 alpha T | exp(-2 alpha T) | deficit | phase (deg) |
|---|---|---|---|---|
| 10.0 | 0.006471 | 0.993549 | -0.65 % | -86.77 |
| 17.2 | 0.011131 | 0.988931 | -1.11 % | 81.16 |
| 20.0 | 0.012943 | 0.987140 | -1.29 % | 6.46 |
| 21.6 | 0.013978 | 0.986119 | -1.39 % | -36.22 |
| 22.0 | 0.014237 | 0.985864 | -1.41 % | -46.89 |

Read three ways: (i) a short is not `-1` at the port plane, it is 0.986 at -36.22 deg; (ii) the phase is entirely a
plane statement, so tagging a short's reflection with a plane is not bookkeeping; (iii) the loss term is 1.39 % at the
longest lever, twelve times the campaign's own step-sensitivity band, so `alpha = 0` is not an admissible choice for
method 2 (F13).

### G.2 The cell grid as a phase ruler

`2 beta * 0.4 mm` = 0.186239 rad = 10.671 deg per column, and `exp(2 alpha * 0.4 mm)` = 1 + 2.589e-4. So one column of
plane ambiguity costs 10.67 deg of phase and 0.026 % of magnitude: exactly the asymmetry asserted in C.3.

### G.3 A cross-check of the two-wave anchor

An earlier draft claimed coherence at the 1e-4 level for the loaded record's `|B/A|` = 0.32586326001662264 against the
two-wave anchor at `Z0_anchor` = 47.5 ohm. **That claim is withdrawn**: the anchor it rests on is retracted as
non-independent, and its inversion does not reproduce -- `Z0 = R (1 - m) / (2 m)` at that `m` gives 51.719 ohm, not the
47.537 ohm the draft printed, which is the twin's own `zc_re_ohm` (47.53661998575833) and not an inversion at all. The
quoted 0.08 % was the twin's `zc` against 47.5, and 27 / 0.08 is 337, not the forty the draft states.

What the numbers support is weaker. The loaded `|B/A|` sits **5.5 %** below the twin-derived anchor
(0.3448275862068966 at `Z0` = 47.5 ohm) and **4.8 %** below the independent anchor 0.3423544 (`Z0` = 48.0237 ohm):
roughly five times inside the **27 %** inter-estimator spread the register records, and roughly fifty and forty times
outside the 1.1e-3 convergence band. So the observable is consistent with the anchor model to a few per cent and is
**not** shown coherent at 1e-4; nothing in method 2 rests on the finer claim.

The withdrawn version also resurrected a constant already retracted three times (`README.md:161-169`;
`evidence/termination/NOTE.md:32-37`; `docs/design/anchor_audit_2026-11-05.md:90-95,166-168`), which is itself a
reason to keep retraction state attached to every constant quoted here.

### G.4 The inverse of the observation equation round-trips

With `e00 = 0.05 + 0.02j`, `P = 0.9 - 0.1j`, `e11 = 0.1 + 0.03j`, `Gamma_in = 0.3 - 0.4j`, equation (5) gives
`0.28165934 - 0.34738825j` and equation (6) returns `0.30000000000000004 - 0.4j`. The inverse used in B.4 is therefore
right, and the sensitivity claim that follows from it (every parameter error lands directly on the published
reflection) is not an approximation.

---

## H. Failure map

| Assumption | How it fails | Symptom in a runnable quantity | Caught by |
|---|---|---|---|
| launch is linear, TI | a nonlinear or time-varying port | residual varies with launched amplitude, not with length | the residual test (E.6 row 1) |
| the launch is common to all lengths | the termination stub behind a moved termination changes the port's environment | the fitted box drifts monotonically with `L` | the redundancy row, or a split-half fit |
| the short is exactly -1 for the mode | the termination is a staircased via, not a plane | a constant complex bias in the box, unshrunk by `N` | only by design (standoff, mesh) and by comparing two via sizes |
| the fringe is negligible at the station plane | fringe inside the window | the box depends on the window | S5 (two windows, one short) |
| beta, alpha are known well enough to transport | `sigma_beta` unpublished; loss branch unrecorded | phase of the published reflection is unquantified | publishing `sigma_beta` and the `alpha` passed (F10, F13) |
| the mesh resolves the termination | a one-cell via is not a via | convergence of the box under mesh refinement, not under `nsteps` | section 10 item 2 does **not** catch this (it varies steps only); a mesh-refinement row would |
| one mode only between the planes | higher-mode content at the stations | residual structure in `v` at the near stations | residual stations term (section 3.1 publishes it) |

The fourth row is the one the protocol's own text already worries about and the one its matrix cannot test.

**The two numeric checks the note argues rather than measures are implemented now.**
`tools/analysis/identifiability_check.py` (1147 lines, numpy only, pure ASCII, exit 0, 449 s, commit `80c1657`)
forms the real Jacobian of the observation equation, takes its rank, nullity and null space against `N`, and runs the
synthetic multi-start recovery of `beta`, for both offset modes and both maps; the run log of record is
`.scratch/identifiability_run4.log` (479 lines, 39,162 bytes, EXIT 0, script runtime 449.01 s, pure ASCII, untracked
scratch). The check covers more than this note planned: the
**bounded** fit of C.2 (`|delta_k|`, one cell, CHECK ii-a) and **both** gauge directions rather than one (CHECK i-d),
with an analytic-versus-central-difference cross-check on the residual and on the rank, a rank-tolerance sweep (H2)
and a data-level symmetry test (i-c). The two rows above that the numbers now settle are 'the launch is common to all
lengths' and 'beta, alpha are known well enough to transport'; the results are in J.

---

## I. Provenance and reproduction

**Line references.** Protocol quotes are from `docs/prereg/prereg_host_measurement_campaign_v1.md` (621 lines):
section 3.1 at 173-190, 3.2 at 192-215, 3.3 at 217-232, 3.4 at 234; section 5.1-5.4 at 306-362; section 6 at 366-403;
section 8 at 446-472; section 9 at 475-527; section 10 at 528-559; section 13 at 590-621. Code references are
`emfit/studies.py` 1185-1225 (constants and their docstrings), 3190-3266 (load stamping and its guard), 2420 (station
selection), 4611-4619 (extraction-plane ordering), and `evidence/termination/run_build_A.py` line 88 with the flag
table.

**Reproducing the one artefact-derived identity.** `s11.station_phasors` in the banked record carries `v_re`, `v_im`,
`beta_used` and `x_m` for all nine stations, so a two-wave fit of `v(x)` at `beta_used` reproduces `B_V / A_V` without
touching any code. That is the quantity method 2 needs per run (C.4) and the reason section 3.1's publication of
`A_V`, `B_V` and `reference_plane` is a prerequisite rather than a convenience.

**Explicitly UNVERIFIED in this note.** (i) Whether a driven-PEC shunt at a column leaves every published number
untouched -- it is a boundary condition on a known edge set, but it is a change to the field advance at those edges and
must be shown not to move an existing gamma, per section 3.3 item 1. (ii) The transparency of the six-cell absorber at
the far wall: the tree asserts `Gamma = 0` behind it (DR-65) and no artefact publishes a residual reflection for it.
(iii) Whether a station 12 cells from the port plane is outside the launch's own evanescent field -- the reason
option A of E.3 keeps the nearest station where the banked run has it. (iv) `sigma_beta`, per F10.

**Nothing in this note was measured.** Sections G is closed-form arithmetic on values already banked, and every other
number is a count, a constraint from the code, or a quotation.

---

## J. Amendment record, 2026-12-12

**Reason, in one line.** A committed script now measures what this note could only argue, and it corrects two of the
note's claims while confirming the rest.

**Source of every number below.** `tools/analysis/identifiability_check.py` (1147 lines, numpy only, pure ASCII, exit
0, 449 s, commit `80c1657`), run log of record `.scratch/identifiability_run4.log` (479 lines, 39,162 bytes, EXIT 0,
script runtime 449.01 s, pure ASCII, untracked), produced by `python3 tools/analysis/identifiability_check.py` from
the workspace root. No row of J.2 now rests on anything outside that log, so no row is marked: the CHECK (i-e) rows
are its lines 274-299, the CHECK (ii-a) rows its lines 383-437, the rank, nullity and null-direction rows its lines
34-137, and the shared-offset rows its lines 61-83. Every number is read out of that log.

### J.1 Rank and nullity of the real Jacobian, one free offset per length

| N | 6-real map: rank / nullity | `e11 = 0` 4-real: rank / nullity |
|---|---|---|
| 1 | 2 / 7 | 2 / 5 |
| 2 | 4 / 6 | 4 / 4 |
| 3 | 6 / 5 | 6 / 3 |
| 4 | 8 / 4 | 8 / 2 |
| 5 | 10 / 3 | 9 / 2 |
| 6 | 11 / 3 | 10 / 2 |
| 7 | 13 / 2 | 11 / 2 |
| 8 | 14 / 2 | 12 / 2 |
| 9 | 15 / 2 | 13 / 2 |

The TOTAL nullity is **not** 2 at every `N`: it falls 7, 6, 5, 4, 3, 3, 2, 2, 2 in the 6-real map and 5, 4, 3, 2, 2,
2, 2, 2, 2 in the `e11 = 0` restriction over `N` = 1..9, because with one free offset per length the small-`N` systems
are underdetermined. What does hold at every `N` is that the two constructed directions `v_a` (beta scaling) and `v_b`
(plane shift) are null, which is what overturns the one-dimensional reading of C.2; the total nullity reaches that
2-dimensional gauge span only from `N` = 7 in the 6-real map and from `N` = 4 in the `e11 = 0` map.

### J.2 The corrected numbers

| Quantity | This note had it as | Measured | Where |
|---|---|---|---|
| total nullity, free offsets, 6-real map, `N` = 1..9 | 1 | 7, 6, 5, 4, 3, 3, 2, 2, 2 | C.2, J.1 |
| total nullity, free offsets, `e11 = 0`, `N` = 1..9 | 1 | 5, 4, 3, 2, 2, 2, 2, 2, 2 | C.2, J.1 |
| the null directions | one gauge | `v_a` beta scaling, `v_b` plane shift | C.2 |
| `r_a`, `r_b` (analytic Jacobian, 18 free-mode rows) | -- | 4.798e-19 .. 7.045e-18, `r_b` = 0.000e+00 at `N` = 1 | C.2 |
| `abs(cos(v_a, v_b))` at `N` = 1 / `N` = 9 | -- | 0.2123 / 0.5773 (0.5224 at `N` = 7) | C.2 |
| FD residual floor, `h` = 1e-6 / best `h` = 1e-5 | -- | 1.5e-11 .. 4.8e-10 / 3.3e-12 | C.2 |
| analytic vs FD Jacobian, relative Frobenius | -- | 8e-11 .. 4.9e-10, ranks agree 36 of 36 | C.2 |
| shared offset, 6-real map, rank saturation | `N >= 4` | rank 8, nullity 1 from `N` = 4 | C.3, J.3 |
| shared offset, `e11 = 0`, rank saturation | `N >= 3` | rank 6, nullity 1 from `N` = 3 | C.3, J.3 |
| `beta` recovery, shared offset | not measured | 3.611e-13 / 5.006e-14 / 1.599e-14 | C.2, J.3 |
| bounded spread factor, full map, `N` = 7 | 'weakly conditioned' | 0.7442 / 0.7199 = 1.034 | C.2, J.4 |
| bounded spread factor, `e11 = 0`, `N` = 7 | 'weakly conditioned' | 0.7896 / 0.7825 = 1.009 | C.2, J.4 |
| bounded spread factor, full map, `N` = 9 | 'weakly conditioned' | 0.7708 / 0.7397 = 1.042 | C.2, J.4 |
| bounded vs unbounded residual, same three | unchanged | 6.7e-5 / 1.3e-2 / 2.0e-6 | C.2, J.4 |
| offsets pinned on the bound, per start | none | 0 to 2, 1 or more in most starts | C.2, J.4 |
| `abs(Gamma_DUT)`, plane free, `lam` = 1.01 .. 1.40 | -- | 0.000e+00 (20.0 mm and 21.6 mm) | C.3 |
| `arg Gamma_DUT`, plane free, same points | -- | 0.0 deg | C.3 |
| `arg Gamma_DUT`, plane pinned, `lam` = 1.01/1.05/1.37/1.40 | 10.67 deg per cell | -5.34 / -26.68 / +162.6 / +146.59 deg | C.3 |
| pinned-regime phase budget | 10.67 deg per cell | 5.19 deg at `T` = 21.6 mm, 4.80 deg at 20.0 mm | C.3 |
| `abs(Gamma_DUT)` worst case, plane pinned | -- | -5.58e-3 at `lam` = 1.40, 21.6 mm | C.3 |

### J.3 What the numbers license

One declared and fixed short plane -- a shared offset -- is the **only** prior that makes `beta` identifiable:
nullity 1 from `N >= 4` in the 6-real map (rank saturates at 8) and from `N >= 3` in the `e11 = 0` map (rank
saturates at 6), with `beta` recovered to between 1.6e-14 and 3.6e-13 from every start. That is a statement about a
declaration, not about a small `delta`: the exact gauge sits 13 to 15 cells outside a one-cell admissible band.

### J.4 The bound does not rescue identifiability

Bounding `abs(delta_k)` at one 0.4 mm cell leaves the multi-start spread of `beta` unchanged to within 0.9 % to 4.2 %
(factors 1.009, 1.034, 1.042) while raising the fitted residual from 3.4e-7 to 6.7e-5 in the full-map `N` = 7 case,
from 9.9e-16 to 1.3e-2 in the `e11 = 0` case and from 4.7e-7 to 2.0e-6 at `N` = 9, and leaving 0 to 2 offsets pinned
on the bound per start, 1 or more in most starts. The mechanism is C.2's and is restated there: `v_a` scales the
offsets (`T_k -> T_k / lam`) rather than translating them, so at `lam` = 1.37 the required motion is 13.5 to 14.6
cells (13.5 at the shorter lever, 14.6 at the longer), a one-cell box cannot absorb it, the true solution becomes
inadmissible, and the optimiser buys a small residual with a large `beta` wander and parks offsets on the wall. A
bound on `delta` is not a substitute for a declared plane, and the campaign design must not rest on one.

### J.5 What is publishable, and the consequence for the register

- **Magnitude.** `abs(Gamma_DUT)` is publishable to 0.56 % or better even at a 40 % error in `beta`; the worst
  pinned-plane case in J.2 is -5.58e-3 (-5.576e-3 at `lam` = 1.40, `T0` = 21.6 mm). That number rests on a declared
  assumption: the ablation scales `alpha -> lam alpha` **and** `beta -> lam beta`, i.e. it holds the loss tangent
  `alpha / beta` fixed. Under it the pinned-plane magnitude damage is `exp(-2 alpha (lam - 1) T0)` = 0.9944, i.e.
  0.56 %. If `alpha` were held fixed instead, the pinned-plane magnitude damage would be exactly **zero** and only
  the phase would move -- the magnitude robustness is a statement about `alpha`, the phase sensitivity a statement
  about `beta`.
- **Phase.** `arg Gamma_DUT` is exactly invariant, 0.0 deg, if and only if the DUT plane is allowed to move with the
  gauge -- which is exactly the freedom that destroys `beta`. Pinned at its declared `T0`, the measured damage is
  -5.34 deg at `lam` = 1.01, -26.68 deg at 1.05, +162.6 deg at 1.37 and +146.59 deg at 1.40. The budget the phase
  gets is at most 4.80 deg at `T` = 20.0 mm, so the `lam` = 1.01 row already exceeds it: the phase is destroyed at
  the smallest perturbation tested, not only at large ones.
- **Consequence.** A magnitude-only published `Gamma_DUT` is legitimate and is what this campaign can defend. A phase
  claim is not, unless a defended plane prior exists; the prior is doing 100 % of the work.

**Nothing in J is a measurement of the campaign.** Every number is a property of the model's Jacobian or of a
synthetic noiseless fit of it, computed by the cited script.
