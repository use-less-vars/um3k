# TE review v9 request - the C12 design package: the six architecture questions answered, and the rulings C12 needs before it can be specified

| field | value |
|---|---|
| status | **DESIGN PACKAGE ONLY**: no C12 module, no test file, no admitted record, no gate passed |
| authorising ruling | `docs/design/te_rulings_v8.md:56` "After C11, the six architecture questions become the required C12 design package". "They must be answered before C12 implementation and qualification."; `docs/design/te_rulings_v8.md:74` "After C11, submit the six architecture questions as the C12 design package." "Resolve the equations, independent alpha/beta supply, conditioning, synthetic truth tests, and uncertainty propagation before implementing and qualifying C12." |
| what the ruling withholds | C12 implementation and qualification are **not** authorised: the five items at `docs/design/te_rulings_v8.md:74` must be resolved first. `docs/design/te_rulings_v8.md:58` "This does **not** authorise a physical acquisition campaign"; `:74` "before implementing and qualifying C12" |
| building on | `docs/design/c11_two_plane_acquisition_spec.md`. C11 is **BUILT** and **INDEPENDENTLY AUDITED**: the module `emfit/two_plane_acquisition.py` and the test file `tests/test_c11_two_plane_acquisition.py` exist, the audit conformance corrections are recorded at `docs/design/c11_two_plane_acquisition_spec.md:219-229`, and the test file holds 53 arms (`def test_` count in `tests/test_c11_two_plane_acquisition.py`, 53 matches, counted this turn). C11 is still **NOT PASSED** (`docs/design/c11_two_plane_acquisition_spec.md:274`). Note the same specification carried four stale status statements: its front-matter row "NOT PASSED, **NOT BUILT**" (`:5`), its module and test rows reading "(not written)", and its closing bullet "not built, and not started" (`:274`), all contradicting its own audit section at `:219` and the module and test file that exist. Those were corrected in place, visibly, in that document, and the corrections are recorded in `docs/handover/status_defect_register.md`; a status line that contradicts the tree misleads the next audit even when another document says otherwise |
| questions answered | Q1 route (`docs/design/te_rulings_v7b.md:133-134`); Q2 equations (`:135`); Q3 alpha/beta supply (`:136`); Q4 conditioning (`:137-138`); Q5 synthetic truth tests (`:139`); Q6 uncertainty propagation (`:140`). Q1 to Q6 are answered in this instalment (sections 2 to 7) |
| carried forward | the five open questions of the C11 specification: Q1 derived versus supplied separation (`docs/design/c11_two_plane_acquisition_spec.md:261`), Q2 which resolvability limit (`:263`), Q3 the amplification expression (`:265`), Q4 what provenance a length uncertainty may carry (`:267`), Q5 is `separation_m` a field at all (`:269`). All five are carried into section 10, each with what it blocks for C12; none of them is closed by this package |
| labels | four only, per R12 (`docs/design/te_rulings_v7b.md:116-118`): **CODE**, **ALGEBRA**, **MODEL/SYNTHETIC**, **MEASURED**. MEASURED appears in this document only as a statement of absence |
| arithmetic provenance | every number in sections 2, 4 and 5 is pasted from the output of `evidence/c12_conditioning/c12_s4_conditioning.py`, stored beside it at `evidence/c12_conditioning/c12_s4_conditioning.txt`; the same two files exist under `.scratch/`, which the repository does not track, and the copies under `evidence/` are byte-identical and are the ones a reviewer should run. Sections 6 and 7 introduce no new computation: their figures are either quoted from section 5, or taken from the tree's declared constants cited in section 4, or derived in a line labelled ALGEBRA. The one exception is the `0.7` factor of the falsifiability bar in section 6, which is a test-design choice and not a measurement. Where the text labels a line ALGEBRA it shows the one-line derivation and computes nothing else in prose |

## 0. What this package is

The six architecture questions are answered here as design decisions. Each answer carries its consequence for what C12 must eventually be, and each is marked **DETERMINED** (the algebra settles it and no ruling is needed), **PROPOSED** (a position this document takes and asks the reviewer to ratify) or **OPEN** (undecidable from the tree, put to the reviewer with candidates).

| question | one-line answer | status | section |
|---|---|---|---|
| Q1 which route | architecture C only, not "both" | PROPOSED | 2 |
| Q2 the equations | `A+ = (v1 b - v2)/(b - a)`, `A- = (v2 - v1 a)/(b - a)` with `b - a = 2 sinh(gd)`, ratio referred to the near plane, and `emfit/ports.py:681` is the `alpha = 0` special case | DETERMINED | 3 |
| Q3 alpha and beta supply | no supplier in the tree is adequate; the question blocks C12 | OPEN | 4 |
| Q4 conditioning | `kappa` is bounded by a declared `K`, the band is set by the low-edge requirement, and a lossy line is better conditioned near the half-wave point | DETERMINED | 5 |
| Q5 synthetic truth tests | three grades of synthetic truth; the tree reaches grade 2, which is the ceiling a software-only test can reach; five mutations, one of which is vacuous unless it is written as an inequality | PROPOSED | 6 |
| Q6 uncertainty propagation | two terms reported separately, `dA = M^-1 dv + (dM^-1/dg) v dg`; the separation enters only as the product `gd`, so a separation error is exactly a relative gamma error and cannot be estimated separately | DETERMINED in structure, OPEN in inputs | 7 |

Sections 8 to 12 then do the work a design package owes a reviewer: a provisional refusal sketch (section 8), the blocking list (section 9), the five open questions of the C11 specification carried into C12 (section 10), the rulings requested gathered into one table (section 11), and an explicit statement of what is not claimed (section 12).

Nothing in this package is implemented: there is no C12 module, no C12 test file, and no record admitted by any C12 code. Nothing in this package is measured: MEASURED occurs below only where the text says that a MEASURED quantity is absent. No gate has passed, and this package cannot pass one, because a design document is not an object a gate can admit or refuse.

## 1. What C12 is, and the gate boundary

C12 is **forward/backward separation**: from an admitted two-plane record and an independently qualified propagation constant, recover `A+` and `A-` and hence a local voltage-wave ratio. It is the capability the second gate of `docs/design/te_rulings_v7b.md:37-38` requires ("a second, separate gate must qualify that separation").

**What C12 consumes.**

1. A record admitted by C11, satisfying the six R6 bullets at `docs/design/te_rulings_v7b.md:17-22`: two distinct geometrically defined planes, the same measured field component at both, a common time grid and origin, consistent spatial sampling with documented stencils, a known plane separation with its uncertainty, and the frequency band over which the planes remain distinguishable.
2. A gamma supply carrying a stated uncertainty, a declared validity band and a provenance string (section 4 is the requirement on it).
3. A declared conditioning budget with no default value (section 5).
4. A declared noise model with provenance.

**What C12 emits.**

1. `A+` and `A-` as complex amplitudes at a named reference plane, at a named carrier frequency.
2. The ratio `A-/A+` at that same plane.
3. A 2x2 covariance for `(Re A+, Im A+)` from the data term alone.
4. A separately reported covariance contribution from the gamma supply, never merged into item 3.
5. A conditioning figure, `kappa` or the amplification, named so a reader knows which of the two it is (section 5).

**What C12 must not do.** It forms no `Z0`. It forms no impedance. It claims no C1 (C1 keeps its meaning: paired V/I or E/H at one plane, `docs/design/te_rulings_v7b.md:13-14`). It claims no C7. It does not reopen C2's definition question, because a wave-amplitude ratio needs no `Z0`. It does not claim architecture B, which is C6's (`docs/design/te_rulings_v7b.md:35-36`: B and C are not the same capability, and the alpha/beta ratio route "must not be credited with forward/backward separation or local reflection measurement").

C12 does not inherit C2. The architecture report states the reason in one sentence: "`A-/A+` is already a reflection ratio and needs no `Z0`; a `Z0` enters only when that ratio is turned into an impedance" (`docs/analysis/v7b_architecture_decision.md:255-256`).

C12's passing is conditional on an external gamma. A two-plane record alone can never pass it: the record supplies four real numbers per frequency and the split needs six (section 2), so no processing of the record by itself closes the system. That is what the counting in section 2 says, and it is a property of the estimand, not a gap in this specification. The consequence is that a C12 pass would be a conditional claim of the form "given gamma", and the gamma's own qualification is a separate object with its own provenance.

## 2. Question 1: which route?

**ANSWER, PROPOSED: architecture C only, and not "both".** The question is the first of the six at `docs/design/te_rulings_v7b.md:133-134`, "Is the intended route a two-plane one-way propagation measurement, a two-plane forward/backward wave decomposition, or both?"

Three reasons, in order of force.

B and C are not the same capability, and this is a ruling already made: `docs/design/te_rulings_v7b.md:35-36` states it in terms and quotes the constraint that the alpha/beta ratio route "must not be credited with forward/backward separation or local reflection measurement". So "both" would not be one capability specified twice; it would be two capabilities, and the tree already names the second one. C6 is B: `emfit/independent_alpha.py` implements `alpha = -ln|V2/V1|/d` and `beta = -arg(V2/V1)/d`, which is B's ratio route (`docs/design/te_rulings_v7b.md:28-29`). Answering "both" would therefore re-open a capability that already has a module, a gate name and a test file, and would put C12 in the position of claiming B's outputs beside its own.

Combining them is not additive. With `d` and the two plane voltages fixed, B's two outputs `(alpha, beta)` are a bijection with the same four real numbers C starts from: the record is the pair `(v1, v2)` of complex numbers, and B reads a modulus ratio and a phase difference off exactly that pair. Presenting both is a reparameterisation of one record, not two measurements. The architecture report says the same thing in the same terms, of B and C together: it "is a reparameterisation, not a split measurement" (`docs/analysis/v7b_architecture_decision.md:89-91`).

The counting that forces the dependence. Per frequency the model is

    v1 = A+ + A-
    v2 = A+ exp(-gd) + A- exp(+gd)

which has 4 real data (`v1`, `v2` complex) and 6 real unknowns (`A+` complex, `A-` complex, `g = alpha + j beta` complex). ALGEBRA: 4 real equations, 6 real unknowns, so `6 - 4 = 2` real directions are unconstrained, and `g` must come from outside the record. The architecture report carries the identical count: "6 real against 4 real data, so two real directions are unconstrained: `gamma` must come from outside the record, or from a dispersion model tying frequencies together" (`docs/analysis/v7b_architecture_decision.md:86-87`).

**Candidate supplies of gamma.** Each row is a class of answer to Q3 as well, since Q3 is the question that "which route" leaves standing.

| supply | what it supplies | independent of the record | what it needs | consequence for the tree |
|---|---|---|---|---|
| (i) B's own ratio from the same two planes | `alpha` and `beta` from `ln` and `arg` of `V2/V1` | **NO**: it is the same two plane voltages, so INDEPENDENCE FAILS (`docs/analysis/v7b_architecture_decision.md:89-91`) | nothing new | C12 would be feeding on its own data; the split would be a joint model fit and the result a reparameterisation. Refused |
| (ii) a declared constant or a declared model | a numeric `beta(f)` (and `alpha(f)`), with a validity band | yes, in the weak sense that it is not read from the record | a provenance string and a band | admissible, and it makes every C12 result a conditional claim "given gamma". Same status as an impedance reference declaration, not a measurement |
| (iii) an independent modal or geometric solve per frequency | `beta(f)` from geometry and material, band by band | yes genuinely: different data, different code path | its own convergence study, its own uncertainty, its own provenance string | the only candidate that could ever be MEASURED; at present any such supplier would be MODEL/SYNTHETIC, and MEASURED alpha or beta is absent from the tree (`docs/analysis/v7b_architecture_decision.md:709-710`) |
| (iv) a dispersion model tying frequency bins together | a functional form for `beta(f)` over the band | yes, form-conditional | a declared validity band and the parameters that fit it | admissible only if declared as a model with a band; it converts a per-frequency supply into a cross-frequency constraint and must be reported as such |

**IDENTIFIABILITY is not INDEPENDENCE.** The two are routinely conflated, and the confusion would put a gamma estimated from the record into a slot that the specification intends for a gamma supplied from outside it.

ALGEBRA: with `N` planes at known distinct positions, the data are `2N` real numbers against the same 6 real unknowns. The redundancy is `2N - 6`. At `N = 2` it is `-2`, so the system is underdetermined and no inversion exists without an external `g`. At `N = 3` it is `0`: exactly determined, and nonlinear in `g`, so possibly with multiple solutions and with no residual to rank them. At `N = 4` it is `+2`: two real redundancies and therefore a residual that can be reported.

So a third or fourth plane converts gamma from supplied to estimated, and buys a consistency residual that two planes can never have. But an estimated gamma is identified from the same record, which is NOT independence: the estimate and the split would then share their errors, and the operation would be a joint model fit rather than an inversion. That is offered here as a **named alternative**, not a recommendation. It would need its own gate name, its own conditioning analysis and its own authorisation, and this package does not recommend it.

**Ruling requested.** Ratify that C12 is architecture C only, that "both" is refused for the three reasons above, and that the third-or-fourth-plane variant is a separate capability requiring a new gate name rather than an extension of C12.


## 3. Question 2: the equations

**DETERMINED.** The model is C's, in the form the ruling already states: `[V1; V2] = [[exp(-gamma x1), exp(+gamma x1)], [exp(-gamma x2), exp(+gamma x2)]] [A+; A-]` with `gamma = alpha + j beta` (`docs/design/te_rulings_v7b.md:32-33`). Taking the near plane at `x1` and the far plane at `x2 = x1 + d`, with `a = exp(-gd)`, `b = exp(+gd)` and `g = alpha + j beta`, the exact inversion is

    A+ = (v1 b - v2) / (b - a)
    A- = (v2 - v1 a) / (b - a)

and `b - a = 2 sinh(gd)`, NOT `2j sin(beta d)`. ALGEBRA: `b - a = exp(gd) - exp(-gd) = 2 sinh(gd)`; the shipped `2j sin(beta d)` is the `alpha = 0` special case, since `sinh(j x) = j sin x`. The general determinant `2 sinh(gd)` is nonzero for any `alpha > 0` even at `beta d = pi`, which is the whole reason section 5 has a lossless singular end and no lossy one.

**The measurand needs a reference plane, or it is not a quantity.** `A+` and `A-` are the complex amplitudes at the NEAR plane, and the ratio is formed at the near plane. ALGEBRA: at the far plane the amplitudes are `A+ exp(-gd)` and `A- exp(+gd)`, so the far-plane ratio is the near-plane ratio multiplied by `exp(+2gd)`. C12 must therefore report the reference plane, the carrier frequency and `d`, and a ratio quoted without them is not a claim.

**The required relationship to `emfit/ports.py:681`**, which `docs/design/te_rulings_v7b.md:39-40` demands be written down ("its equations, conditioning and physical assumptions must be derived explicitly, and its relationship to `emfit/ports.py:681` established"). The function verbatim, `emfit/ports.py:681-724`:

```python
def travelling_waves(v1, v2, d, beta):
    """Split two probe voltages into forward and backward waves at probe 1.

    Convention: probe 2 sits a distance ``d`` (metres) **further along the
    direction of propagation** than probe 1, the line between them is uniform,
    and only the dominant mode is present, so

        ``v1 = v_plus + v_minus``
        ``v2 = v_plus exp(-j beta d) + v_minus exp(+j beta d)``

    With ``a = exp(-j beta d)`` and ``b = exp(+j beta d)``::

        v_plus  = (v1 * b - v2) / (b - a)
        v_minus = (v2 - v1 * a) / (b - a)

    and ``b - a == 2j sin(beta d)``.

    Raises
    ------
    ValueError
        When ``sin(beta d)`` vanishes to within a relative ``1e-12``: probes an
        exact multiple of a half wavelength apart see the same equation twice
        and no split exists.
    """
    v1 = np.asarray(v1, dtype=complex)
    v2 = np.asarray(v2, dtype=complex)
    d = np.asarray(d, dtype=float)
    beta = np.asarray(beta, dtype=float)
    v1, v2, d, beta = np.broadcast_arrays(v1, v2, d, beta)
    x = beta * d
    sin = np.sin(x)
    tol = 1.0e-12 * np.maximum(1.0, np.abs(x))
    bad = np.abs(sin) <= tol
    if np.any(bad):
        worst = float(np.ravel(x[bad])[0])
        raise ValueError(
            f"probes are {worst / np.pi:g} half wavelengths apart "
            f"(beta*d = {worst:g}): sin(beta*d) vanishes there, so the forward "
            f"and backward waves cannot be separated -- move the probes, or "
            f"pick a frequency where beta*d is not a multiple of pi")
    a = np.exp(-1j * x)
    b = np.exp(+1j * x)
    denom = b - a
    return (v1 * b - v2) / denom, (v2 - v1 * a) / denom
```

Four consequences follow, and they are the substance of the relation R6 asks for.

1. **It is the same algebra with `g = j beta`.** The docstring's model at `:688-689` is C's model with `gamma` set to `j beta`; the inverse at `:693-694` is C's inverse with `a = exp(-j beta d)`, `b = exp(+j beta d)`. Nothing else differs: no sign convention, no reference plane (`:682` "at probe 1", which is the near plane), no geometry.
2. **The float cast makes the lossy case unrepresentable, not merely unhandled.** `beta = np.asarray(beta, dtype=float)` (`emfit/ports.py:708`) and `d = np.asarray(d, dtype=float)` (`:707`) mean a complex `gamma` cannot be passed without discarding its imaginary or real part; the interface has no place to put `alpha`. This is stronger than a missing branch: there is no value of the arguments that expresses a lossy line.
3. **Its determinant identity is exact only on its own premise.** `and ``b - a == 2j sin(beta d)`` ` (`:696`) is true for real `beta`, and false for complex `gamma` (section 3, first paragraph). For a shipped analytic primitive that is the right narrowness; for C12 it would be a wrong statement of the inverse's determinant.
4. **The first-order bias in `alpha d` is therefore a property of the interface.** The architecture report carries the expansion: with `eps = alpha d`, `Â+ = A+ (1 + eps exp(-j x)/(2j sin x)) - A- (eps exp(+j x)/(2j sin x))`, and in a one-way record the relative bias of `Â+` is `eps/(2 sin x)` in magnitude, `eps/2` at `x = pi/2`, unbounded as `x -> n pi` (`docs/analysis/v7b_architecture_decision.md:139-150`, ALGEBRA). Since the function cannot be handed `alpha`, this bias cannot be removed by any caller, only computed afterwards. It is a property of the frozen interface.

**Five candidate dispositions for `emfit/ports.py:681`.**

| disposition | what it costs | consequence |
|---|---|---|
| leave untouched, give C12 its own module | a second copy of the same inverse in the tree | the shipped surface stays frozen, C12 is free to carry complex `gamma` and its own guards. **PROPOSED** |
| extend it to accept complex `beta` | breaks a float contract with nine call sites | a frozen-surface edit with a wide blast radius, for a gain C12 can obtain in its own module |
| add a sibling inside the same frozen module | enlarges a module whose header states it touches nothing else (`emfit/ports.py:39-40`) | keeps the algebra adjacent, but still edits the frozen surface |
| move it | breaks every call site | refactor risk with no capability gain |
| C12 imports it and refuses `alpha != 0` | C12 could never express a lossy line | the `alpha d` bias becomes unremovable by construction, not by oversight |

For the recommended disposition (own module, shipped function untouched) a **cross-check arm** is required: at `alpha = 0`, C12's inversion must reproduce `travelling_waves` on a shared fixture to a relative `1e-15`, so the two copies cannot silently diverge. That arm is a test of agreement between two implementations of the same algebra, not a measurement and not a gate.

**One prior document exists and is not ratified.** `docs/design/route_c_model_spec_v1.md` already in the tree is a specification-only sketch of a Route C estimator. Its written sections are `## 1 Statement of the problem` (`:62`), `## 2 Model equations` (`:136`), `## 3 Parameter set: fixed versus free` (`:344`) and `## 4 Identifiability` (`:431`); no section 5 heading exists in the file, so sections 1 to 4 of a planned eight are written. It claims no gate. It is not ratified, and where the two documents differ this one governs for C12.

## 4. Question 3: what supplies alpha and beta?

**OPEN, and blocking.** This is the question that stops C12 (`docs/design/te_rulings_v7b.md:136`).

**What the tree actually has.** A plane separation declared as a bare constant, `12.0e-3` m, carrying no stated uncertainty (`docs/analysis/v7b_architecture_decision.md:103-106`, CODE `emfit/independent_alpha.py:128`). A declared per-plane noise of 0.1 % on amplitude and 1 mrad on phase, which says of itself that it is "declared rather than measured" and that "nothing in this module reads it back from data" (`docs/analysis/v7b_architecture_decision.md:103-105`, CODE `emfit/independent_alpha.py:130-133`). A coverage factor `k = 3` that is a convention of the C1 propagation rather than a certificate (`docs/analysis/c7_door_repair_report.md:269`, "`k = 3` is the coverage factor"). And no measured alpha or beta anywhere: "No physical `alpha` or `beta` appears anywhere in the tree: only declared constants and iterated trial values" (`docs/analysis/v7b_architecture_decision.md:709-710`). MEASURED, for both quantities, is absent.

**The formal requirement on a supplier.** A supplier admissible for C12 must carry, as a list: (1) a `beta(f)` over a declared validity interval, and an `alpha(f)` as well if the lossy case is claimed, since the two are not separable from a declared `beta` alone; (2) a per-frequency uncertainty, or a covariance across frequency if the model ties bins together, in which case the correlation is part of the supply and not a reporting detail; (3) a provenance string naming where the numbers come from; (4) a label. Since MEASURED is absent today, any supplier that exists now is CODE, ALGEBRA or MODEL/SYNTHETIC, and the label must say which.

**The circularity that must be refused in code, not disrecommended.** A gamma whose provenance reads "computed from these two planes" is B's ratio (`docs/design/te_rulings_v7b.md:28-29`), it is the same data C12 inverts, and it must raise a refusal at the point of consumption. A comment saying "do not do this" is not a refusal; a supplier carrying that provenance must be rejected by a check that can fail.

**Ruling requested.** What must a gamma supplier carry, and be able to show, before C12 may consume one: is the four-item list above the admission bar, and is a MODEL/SYNTHETIC labelled supplier admissible for a software-only synthetic truth test in the way R2 allows for an uncertainty (`docs/design/te_rulings_v8.md:68`)?

## 5. Question 4: conditioning

**DETERMINED**, and this package adds to what the architecture report already had (`docs/analysis/v7b_architecture_decision.md:202`, `:532`).

The inversion is the solution of `M w = v` with `M = [[1, 1], [a, b]]`, `w = (A+, A-)`, `v = (v1, v2)`.

**Lossless case.** At `alpha = 0`, `x = beta d`, the closed form is `kappa = max(|tan(x/2)|, |cot(x/2)|)`, and the absolute amplification of the data error into `w` is `1/sigma_min`. These are two DIFFERENT numbers measuring two different things: `kappa` is a relative error bound and `1/sigma_min` an absolute one. At `x = pi/4` they are `2.41421` and `1.30656` respectively, so a budget must state which of the two it bounds. (Pasted from `evidence/c12_conditioning/c12_s4_conditioning.txt`, table row `alpha_d = 0.00`, `x_frac = 0.25`.)

**Lossy case, which is this package's own result.** With `g = alpha + j beta` the determinant is `2 sinh(gd)`, so the two planes are NOT degenerate at `beta d = n pi` when `alpha > 0`, and the conditioning near the singular end improves by many orders of magnitude while the deterministic optimum gets slightly worse.

| `alpha d` \ `x/pi` | 0.10 | 0.25 | 0.50 | 0.75 | 0.90 | 0.99 | 1.00 |
|---|---|---|---|---|---|---|---|
| 0.00 | 6.31375 / 3.19623 | 2.41421 / 1.30656 | 1 / 0.707107 | 2.41421 / 1.30656 | 6.31375 / 3.19623 | 63.6567 / 31.8323 | 1.63312e+16 / 8.16562e+15 |
| 0.01 | 6.31094 / 3.19468 | 2.41421 / 1.3065 | 1.01005 / 0.710633 | 2.41421 / 1.3065 | 6.31094 / 3.19468 | 60.6614 / 30.3333 | 200.012 / 100.002 |
| 0.05 | 6.24483 / 3.15825 | 2.41422 / 1.30494 | 1.05127 / 0.724554 | 2.41422 / 1.30494 | 6.24483 / 3.15825 | 33.916 / 16.9442 | 40.0584 / 20.0104 |
| 0.10 | 6.05334 / 3.05242 | 2.41438 / 1.30013 | 1.10517 / 0.741508 | 2.41438 / 1.30013 | 6.05334 / 3.05242 | 19.191 / 9.56066 | 20.1173 / 10.0209 |
| 0.20 | 5.45935 / 2.7205 | 2.41681 / 1.28203 | 1.2214 / 0.773749 | 2.41681 / 1.28203 | 5.45935 / 2.7205 | 10.1139 / 4.98164 | 10.2386 / 5.0425 |

Each cell is `kappa` / `amplification`, pasted from the table in `evidence/c12_conditioning/c12_s4_conditioning.txt` section (3), whose own columns also carry `det_abs`.

Two readings, with the numbers. At `x/pi = 1.00` the condition number falls `1.63312e+16`, `200.012`, `40.0584`, `20.1173`, `10.2386` as `alpha d` goes `0.00`, `0.01`, `0.05`, `0.10`, `0.20`. At `x/pi = 0.50` it rises `1`, `1.01005`, `1.05127`, `1.10517`, `1.2214` over the same ladder. So the worst case over a band is set by the low-`x` end, where loss makes the number slightly worse, and a lossy line is the better-conditioned one near the half-wave point, by fourteen orders of magnitude at the first rung.

**The five positive controls that check the script**, because a table nobody checked is decoration. (i) at `alpha_d = 0`, `kappa` against `max(|tan(x/2)|, |cot(x/2)|)` at seven abscissae, relative errors `1.407e-16`, `3.679e-16`, `2.220e-16`, `1.839e-16`, `2.813e-16`, `2.232e-16`, `0.000e+00`; (ii) `kappa(0, 0.25)` against `2.414213562373095`, relative error `3.679e-16`; (iii) `kappa(0, 0.10)` against `6.313751514675043`, relative error `0.000e+00`; (iv) `det_abs` against `2|sin(x)|` at seven abscissae, relative error `0.000e+00` in every case; (v) `det_abs(0.10, 1.00)` against `2 sinh(0.1)`, relative error `6.927e-16`. The script prints `ALL CONTROLS PASSED (i..v)`. These are arithmetic checks on a model, not a measurement.

**The band C12 may report on.** `kappa <= K`, with `K` a DECLARED input and no default. ALGEBRA: `max(|tan(x/2)|, |cot(x/2)|) <= K` inverts to `x in [2 atan(1/K), pi - 2 atan(1/K)]`, pasted from the scratch output as `x_lo = 0.7853981633974484` rad `= 0.25 pi` and `x_hi = 2.356194490192345` rad `= 0.75 pi` at `K = 2.414213562373095`, that is `K = 1 + sqrt(2)`, giving exactly `[pi/4, 3pi/4]`. With the tree's declared `12.0e-3` m separation the band is `3.1228381e+09` Hz to `9.3685143e+09` Hz, and the declared `5.83e+09` Hz carrier sits inside it at `kappa = 1.1104153` (scratch sections (5) and (6), pasted).

**The shipped spacing heuristic, which is the concrete answer to C11's Q2** (`docs/design/c11_two_plane_acquisition_spec.md:263`). Verbatim, `emfit/ports.py:1267-1283`:

```python
def suggest_probe_spacing(beta_max, fraction=0.25) -> float:
    """A probe spacing that keeps the split well conditioned up to ``beta_max``.

    ``sin(beta d)`` degrades near multiples of ``pi``; keep ``beta_max * d`` at
    ``fraction * pi`` or below.  The default puts ``d`` at an eighth of a guide
    wavelength.

    Parameters
    ----------
    beta_max : float
        Largest phase constant of interest [rad/m].
    fraction : float
        Fraction of ``pi`` allowed at ``beta_max``.
    """
    if not float(beta_max) > 0.0:
        raise ValueError(f"beta_max must be positive, got {beta_max!r}")
    return float(fraction * np.pi / beta_max)
```

Three things follow.

1. **The rule is one-sided.** It is a ceiling against the singular end only: it bounds `beta_max * d <= fraction * pi`, and says nothing about the other end.
2. **No choice of `d` can make the split well conditioned "up to `beta_max`".** ALGEBRA: `kappa = cot(x/2)` grows without bound as `beta d -> 0`, so a band with a lower edge is required, and that lower edge is the sixth R6 bullet's business (the band over which the planes remain distinguishable, `docs/design/te_rulings_v7b.md:22`), not the spacing heuristic's. The docstring's "up to ``beta_max``" therefore overstates what the rule delivers.
3. **At 5.83 GHz the rule returns `d_suggest = 0.0064277971` m, where `kappa = 2.4142136`, while the tree's own declared `12.0e-3` m sits at `kappa = 1.1104153`**, and the rule would refuse that separation, being `1.8668915` times larger (`12.0e-3/d_suggest` in the scratch output, and its own rule check prints that `d = 12.0e-3 m VIOLATES the rule`). The heuristic refuses the better geometry.

This is a finding about the heuristic and not a recommendation to change it, since `emfit/ports.py` is a frozen-surface module (`docs/analysis/v7b_architecture_decision.md:124-130`).

**Ruling requested.** Is the quarter-`pi` fraction to remain a ceiling, with C12's band coming from a declared `K` and a declared lower edge, or is the heuristic to be corrected to a quarter guide wavelength, its own docstring's "eighth" being the flaw? And is C11's Q2 answered by that reading, namely that `beta * separation = pi` and `beta_max * d <= 0.25 * pi` serve different purposes, the first an unambiguity limit and the second a one-sided conditioning ceiling?

## 6. Question 5: synthetic truth tests

**PROPOSED.** Answer to `docs/design/te_rulings_v7b.md:139`.

**A synthetic test is evidence about the code and about the model, and it is never evidence about the line.** We build the record, so the answer is known before the estimator runs, and the comparison that follows tests our arithmetic against our own construction. Whether that comparison carries any physical content depends entirely on where the known answer came from, and the three grades below differ in exactly that and in nothing else. Every arm proposed here must therefore be labelled with its grade, because the grade is the whole of what the arm can claim.

| grade | where the known answer comes from | what a pass establishes | what a pass cannot touch |
|---|---|---|---|
| 1 | the estimator's own forward model | that there is no implementation bug against a stated model | a wrong model, which generator and estimator share and therefore reproduce exactly |
| 2 | an independent closed form of the same physics | that specification and implementation have not diverged | an error both derivations share |
| 3 | an outside standard, being characterised material, a canonical geometry or an independent instrument | a physical claim about the hardware path | nothing within its stated uncertainty |

**The tree reaches GRADE 2 and no higher.** GRADE 1 and GRADE 2 are software facts about a module and both are available now; GRADE 3 needs a characterisation standard that no part of this tree holds, so an arm at that grade cannot be written or run here. MEASURED is absent: this section states a test design and reports no record, no run and no gate outcome.

**The construction is the estimator's forward model run in reverse, and that is exactly what leaves its grade ambiguous until the closed form is named.** MODEL/SYNTHETIC. Choose `A+` and `A-` at the near plane, transform them to the two planes with `a = exp(-gd)` and `b = exp(+gd)`, write `v1 = A+ + A-` and `v2 = a A+ + b A-`, invert with the section 3 expressions, and compare the recovered pair against the chosen values. A record built this way has an exact known answer and no noise, so its residual is a pure implementation check. The step that injects `g` and the step that inverts with `g` being the same `g` is what makes the arm GRADE 1 when the inversion under test is the module's own algebra; the same record checked against a closed form derived independently of the module is GRADE 2, the shared `g` then being the only thing the two paths hold in common. Neither version touches the physical line, and neither can be reported as though it did.

**An arm that asserts only that the pair comes back to `1e-12` passes when the test's own generator silently drops `alpha`.** The generator then produces a lossless record, the estimator inverts it exactly, and the two agree to the last digit the comparison looks at, so the bar is satisfied by the defect rather than in spite of it. The bar has to be falsifiable on a lossy record, which means an INEQUALITY and not a tolerance: `rel bias(A+) >= 0.7 * eps / (2 sin x)`, with `eps = alpha d` and `x = beta d`. ALGEBRA: the first-order relative bias of `A+` in a one-way record is `eps / (2 sin x)`, so at `eps = 0.01` and `x = pi/2` that is `0.01 / 2 = 5e-3` and the bar at the `0.7` factor is `3.5e-3`; a generator that drops `alpha` returns a bias at the round-off floor, near `1e-16`, and misses the bar by `3.5e-3 / 1e-16 = 3.5e13`, about thirteen orders of magnitude. That arm distinguishes a dropped `alpha` from a faithful one, which is the claim; the recovery-to-`1e-12` arm does not distinguish them at all.

**Five mutations are proposed, and each is paired with the check that must catch it rather than with the residual.** The pair matters because four of the five leave a self-consistent record whose residual is at the floor.

| mutation | where it is injected | expected signature, and what must catch it |
|---|---|---|
| M1 geometry | the record's geometry, `d -> d + c*dt` for one sample period `dt` | the recovered `alpha` shifts and the ratio acquires a phase ramp; the geometry cross-check must catch it and the residual must not, because a wrong `d` inverted consistently is self-consistent |
| M2 sign or conjugation | the record, `A- -> -A-` | invisible to any magnitude-only bar, so it is caught only by a complex comparison or an `arg` check; an arm that compares magnitude alone is blind to it by construction |
| M3 `alpha` dropped | the estimator's forward model | run at `eps <= 0.01`, where the first-order expansion holds, so that the signature is the inequality above and not an unpredictable nonlinear displacement |
| M4 quadrature removed | the record, so the two planes carry a rank-1 measurement | a REFUSAL on the rank guard, and never a recovered pair; an arm that asserts a recovered pair here is testing the bug it means to catch |
| M5 noise only | the record, with no defect injected | the only mutation that tests the uncertainty claim rather than the point estimate, and it passes when the empirical scatter of repeated draws matches the reported data covariance within its own sampling error |

**Three further arms belong to C12 alone, because C12 supplies `g` where C11 estimated it.** The first perturbs the SUPPLIED gamma by the uncertainty it declares and asserts that the reported gamma-term variance equals the first-order prediction `|dA/dg|^2 sigma_gamma^2` that section 7 derives. The second re-runs M1 and M2 with the separation at fault rather than the record, so the failure is injected on the input side and the arm shows that the geometry cross-check still catches it when `d` is an argument rather than an attribute of the record. The third feeds a rank-1 record and asserts a refusal, in the same form as M4 but exercised through the public path.

**The independence arm C11 runs cannot simply be copied, because C12 takes `g` as an input and so cannot assert the absence of a gamma parameter.** What it asserts instead is structural: the module never DERIVES gamma from the trace, so there is no fitting call on the trace and no cross-plane ratio formed outside the inversion. This is the analogue of C11's guard 5, and it is a structural assertion about the code path rather than a numerical one, which is why it is checked by reading the call graph as much as by calling a test.

**Ruling requested.** Is GRADE 2 the accepted ceiling for C12's software evidence, that is, does the reviewer accept that C12 will be green at grade 2 and unpassed until a grade-3 standard exists, and that no arm at grade 1 or grade 2 may be reported as a physical validation?

## 7. Question 6: uncertainty propagation

**DETERMINED** in structure, **OPEN** in inputs. Answer to `docs/design/te_rulings_v7b.md:140`.

**C12 carries two uncertainty sources that must be reported separately, because one is reducible by averaging and the other is not.** The first comes from the record and falls as more of the record is averaged. The second comes from the supplied `g` and does not fall at all, being a property of an input rather than of a measurement. A single reported number would let a reader average away the part that cannot be averaged, and preventing that is the whole purpose of this section.

ALGEBRA: `dA = M^-1 dv + (dM^-1/dg) v dg`, the data term and the gamma term in that order. The first is linear in the record's error, the second is linear in the supplied gamma's error, and no step of the derivation mixes them, which is why they are carried and reported as two separate objects rather than as one budget.

**The gamma term does not shrink with more records or with more averages, because it is a property of the supplied `g`.** ALGEBRA: differentiate `M A = v` at fixed `v`, giving `(dM/dg) A + M (dA/dg) = 0`, hence `dA/dg = -M^-1 (dM/dg) A`, with `dM/dg = [[0, 0], [-d a, +d b]]` for `a = exp(-gd)` and `b = exp(+gd)`. Every factor in that expression is deterministic once `g` and `d` are declared, so averaging cannot touch it; only a better gamma can.

**The data term is the 2x2 covariance of R9 and explicitly not the scalar that R9 rejected.** R9 requires `sigma^2 (X'WX)^-1` and not `sigma^2 / (sum_n w_n |s_n|^2)`, which is the isotropic special case. ALGEBRA: the rejected scalar is that special case and understates `sigma` by `sqrt(2) = 1.4142`, so a budget built from it is optimistic by that factor in each component before any geometry enters. Propagating the accepted form gives `Cov(A) = M^-1 Cov(v) M^-H`, and the worst-direction bound on it carries `1/sigma_min`, the absolute amplification that section 5 already tabulates beside `kappa`. Section 5 and this section therefore speak the same language: the same `sigma_min` bounds the deterministic error and the statistical one, and a reader may move a number between the two paragraphs without rescaling it.

**The finding, which is the part of this section that is not bookkeeping: in this model `d` and `g` appear only as the product `gd`, so a separation error is exactly a relative gamma error.** ALGEBRA: `g d (1 + eps) = (g (1 + eps)) d`, so `d -> d (1 + eps)` and `g -> g (1 + eps)` multiply the same product by the same factor, and nothing else in the inversion sees either `d` or `g` on its own. The two perturbations act on the record through one and the same operator, so no test on a two-plane record can tell them apart. A separation uncertainty therefore cannot be separately estimated from such a record: it must be SUPPLIED, and C12 must either fold it into the stated uncertainty of the product `gd` or report it as inseparable from a relative gamma error, and it must never report the two as independent contributions. This is the link from the C11 open questions on derived versus supplied separation, on the provenance a length uncertainty may carry, and on the amplification expression, to C12's uncertainty claim, and it is why section 4's requirement on a gamma supplier has to state the uncertainty of the product and not the uncertainty of each factor.

**The finding does not extend to every systematic, and reading it that way would over-read it: a sample-timing skew is not degenerate with gamma.** ALGEBRA: a skew `delta_t` on one plane produces a differential phase `phi = omega * delta_t` on that plane alone, entering as a complex factor on `v1` or `v2` rather than as a common scale on `g`, so no rescaling of `g` reproduces it. It must therefore be declared and corrected in the record and never propagated as a gamma uncertainty, because a systematic common to both planes cannot be bounded from the record itself. That is the C11 requirement on a common time grid and a common time origin doing work, and it is why that requirement is not bookkeeping.

**The declared noise model is `0.1` per cent on amplitude and `1` mrad on phase, declared and underived, therefore MODEL/SYNTHETIC.** C12 must refuse a noise model that carries no provenance string, mirroring C11's refusals, so that a declared figure can never be read as a characterised one. A MEASURED noise model is absent from the tree, so the value of the data term in a first C12 report is a property of a declared input and not of the instrument.

**The report shape is five items, and the fifth is a rule rather than a quantity.**

1. The point estimate `A`, with the reference plane, the carrier frequency and the labels of section 1.
2. The data covariance, `M^-1 Cov(v) M^-H`, from the accepted R9 form.
3. The gamma covariance, `|dA/dg|^2 sigma_gamma^2`, reported separately and never merged into item 2.
4. The combined covariance and its worst direction, with the bound named as `kappa` or as the amplification so that a reader knows which of the two is quoted (section 5).
5. The rule that any statement about the magnitude or the argument of the ratio goes through the eigen-decomposition of the combined covariance and never through a scalar, because a scalar cannot represent an ellipse whose axes are not aligned with `Re` and `Im`.

**Ruling requested.** Is a two-term report, with the separation folded into the uncertainty of the product `gd`, acceptable as C12's uncertainty claim, and is a refusal required when a record declares a separation uncertainty but no statement of the uncertainty of that product?

## 8. What C12 must refuse, as a provisional sketch

**PROPOSED, and explicitly not a specification.** A capability whose inputs arrive from outside it needs a boundary that can fail, and the refusals listed here are that boundary. This is a sketch: the full refusal table, with conditions, messages and tests, belongs to the C12 specification, which is not written, and nothing on this page is authorised for implementation.

| `code` | the condition it names | why it cannot be a warning |
|---|---|---|
| `RECORD_NOT_ADMITTED_BY_C11` | the record does not satisfy the six requirements C11 admits against | an unadmitted record has no defined plane positions, so every later number is unlocated |
| `GAMMA_HAS_NO_UNCERTAINTY` | the supplied `g` carries no stated uncertainty | section 7 reports the gamma term as a separate covariance, so an uncertainty-free `g` makes one of the two required items uncomputable, and a default would silently invent it |
| `GAMMA_HAS_NO_PROVENANCE` | the supplied `g` carries no provenance string | without it a reader cannot tell a declared constant from a measured value, and the label discipline of this document collapses |
| `GAMMA_OUTSIDE_VALIDITY_BAND` | the carrier, or the band requested, falls outside the interval the supplier declares | a constant extrapolated past its own band is a different physical claim from the one that was qualified |
| `CARRIER_NOT_NAMED` | no carrier frequency, or no reference plane, is named | the ratio is a function of both, so an unnamed one is not a quantity; section 3 carries the reference-plane argument |
| `RANK_DEFICIENT_RECORD` | the record carries no quadrature content, so the two planes do not determine two independent equations | this is M4 of section 6, and its only honest outcome is a refusal rather than a recovered pair |
| `CONDITIONING_EXCEEDS_DECLARED_BUDGET` | the operating point violates the declared `K` | `K` has no default (section 5), so there is nothing to compare against unless the caller declares one |
| `DECLARED_GAMMA_IS_THE_RECORDS_OWN_RATIO` | the provenance of the supplied `g` says it was computed from these same two planes | this is the circularity described in section 4, and it must be refused in code rather than discouraged in prose |

**Each refusal is a check that can fail, not a comment, and a code with no failing test standing behind it is a wish.** Three of the eight are the ones with teeth: the other five are admission checks that a well-formed input passes by construction, whereas `RANK_DEFICIENT_RECORD`, `CONDITIONING_EXCEEDS_DECLARED_BUDGET` and `DECLARED_GAMMA_IS_THE_RECORDS_OWN_RATIO` can each be reached by an input that looks well formed, and only a test that supplies such an input shows that the check is there at all.

**No ruling is requested on the individual codes.** The ruling requested is on the principle only, that the boundary be enforced rather than documented, which is put as part of RQ2 in section 11, since what a supplier must carry and what must be refused when it does not are the same boundary seen from two sides.

## 9. What must exist before C12 can be specified

**BLOCKING**, five items, none of them satisfied today.

1. **A gamma supplier carrying a stated uncertainty, a declared validity band and a provenance string.** Nothing in the tree is such a supplier, and until one exists there is nothing to invert against, so this item unblocks the whole capability.
2. **A declared noise model with provenance.** It unblocks the data term of section 7 and the M5 mutation of section 6.
3. **A declared conditioning budget `K`.** It unblocks the reportable band and the refusal on conditioning.
4. **The uncertainty of the separation settled at the level of the product `gd`.** It unblocks section 7's two-term report, and settling it needs the ruling on RQ6 rather than more arithmetic.
5. **A record with rank 2, meaning quadrature content at both planes.** It unblocks every arm that is not a refusal.

**A MEASURED record is absent for all five, so every label available to a C12 artefact today is MODEL/SYNTHETIC at best, and this package cannot promote one by assertion.** Items 1 to 4 are declarations a caller can make; item 5 is a measurement, which is why item 5 is the one C12 cannot satisfy by being specified carefully.

**No ruling is requested here, because** every item on the list is an absence to be filled by work rather than a choice for the reviewer, the single exception being item 4, whose ruling is RQ6 in section 11.

## 10. The five open questions of the C11 specification, carried forward

**Carried, not closed.** This package does not discharge C11's open questions; it states each one's consequence for C12, so that none of them can be quietly dropped when C12 is specified.

| C11 question | reference | what it blocks for C12 |
|---|---|---|
| Q1 derived versus supplied separation | `docs/design/c11_two_plane_acquisition_spec.md:261` | the treatment of the `gd` uncertainty: section 7 sets out why the two are not separable from the record, so the ruling needed is RQ6 rather than a further derivation |
| Q2 which resolvability limit governs | `:263` | C12's reportable band: section 5's finding is the partial answer, namely that the shipped spacing rule bounds only the singular end while the low-frequency end is bounded by the band requirement, and the reviewer still has to ratify that reading |
| Q3 the amplification expression | `:265` | the lower bound on reported uncertainty: sections 5 and 7 keep the relative `kappa` and the absolute `1/sigma_min` distinct, so the question becomes which of the two a budget states, which is RQ3 |
| Q4 what provenance a length uncertainty may carry | `:267` | whether a MODEL/SYNTHETIC basis is admissible at admission: section 4's requirement on a gamma supplier inherits the same bar |
| Q5 whether `separation_m` is a record field at all | `:269` | no C12 consequence, and this one stops here: it is a C11-internal question about C11's own surface, inventing a C12 consequence for it would be a false coupling, and nothing in this package depends on the answer |

## 11. Requested rulings

The per-section rulings asked in sections 2 to 7 are consolidated here, with the position this document recommends and the cost of the alternative; where the wording differs, the section governs the argument and the table governs the decision.

| `RQ` | the decision wanted | what this package recommends | the alternative, and what it costs |
|---|---|---|---|
| RQ1 | that C12 is architecture C only, and that "both" is refused | C only | C12 would then be claiming C6's capability beside its own, and would need two gate names |
| RQ2 | what a gamma supplier must carry | the four-item list of section 4 | a supplier admitted on its numeric content alone, which makes the reported uncertainty a guess |
| RQ3 | that the conditioning budget is stated as a relative `kappa` bound rather than an absolute `1/sigma_min` bound | relative | a budget whose meaning changes with the abscissa, because the absolute quantity is the one that diverges, so two reports could not be compared |
| RQ4 | whether the quarter-`pi` spacing heuristic stays a ceiling, with C12's band coming from `K` and a declared lower edge | that it stays a ceiling, and that its docstring's "eighth of a guide wavelength" is corrected as the flaw | treating the heuristic as a spacing recommendation, which would refuse the tree's own declared geometry |
| RQ5 | that GRADE 2 is the accepted ceiling for C12's software evidence | yes | requiring a grade-3 standard before C12 may be specified, which would block the capability indefinitely since no such standard exists in the tree |
| RQ6 | that the uncertainty is reported as two terms, with the separation folded into the product `gd` | yes | requiring a separately estimated separation uncertainty, which section 7 shows a two-plane record cannot supply, so the alternative is not merely costly but impossible |
| RQ7 | the disposition of `emfit/ports.py:681` | that it stays frozen, and C12 gets its own module with a `1e-15` equivalence arm at `alpha = 0` | extension to a complex propagation constant, which edits a frozen surface used elsewhere for a gain C12 can obtain in its own module |
| RQ8 | whether a three-or-more-plane route gets its own gate name or is recorded here as a rejected alternative | recorded as a rejected alternative, with its reason | that it resurfaces at each review as though it were an open option, and the counting in section 2 is what decides it, not preference |

A decision on RQ2 and RQ6 is what converts this package into a specification, and the other six can be ratified without further work.

## 12. What this document does not claim

**This is a design package, and it claims nothing that a document could carry.**

1. No gate has passed, and none can pass on a document.
2. C12 is not started, not specified and not qualified, and no C12 module and no C12 test file exists.
3. Nothing here is MEASURED, and MEASURED appears only where the text says that a measured quantity is absent.
4. C11 is built and independently audited but NOT PASSED, so nothing here inherits a pass.
5. C11 does not discharge C1 and does not discharge C7, which retain their own meanings.
6. No campaign is authorised, and no acquisition is proposed.
7. Every number is arithmetic on a declared model or a value the tree itself declares, which is why every label in this document is CODE, ALGEBRA or MODEL/SYNTHETIC.

This is a design package submitted for review: its purpose is to obtain the rulings of section 11 before any C12 implementation is authorised, and it deliberately contains no implementation.
