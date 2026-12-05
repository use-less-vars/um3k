# TE review v9 request - the C12 design package: the six architecture questions answered, and the rulings C12 needs before it can be specified

| field | value |
|---|---|
| status | **DESIGN PACKAGE ONLY, revision 2**: no C12 module, no test file, no admitted record, no gate passed |
| revision | **REVISION 2**, answering `docs/design/te_rulings_v9.md`. Five corrections were returned (`V9.1` to `V9.5` there) and all five are applied; `## Revision log` at the end of this document lists each one, what it changed and where it landed. No number in sections 2, 5 and 6 was recomputed, no implementation was started, and the ruling this package was submitted under (`docs/design/te_rulings_v8.md:74`) is unchanged |
| governing input | `docs/design/te_rulings_v9.md`: the architecture is accepted and most of the design with it, **C12 implementation stays unauthorised**, and the C12 specification is frozen only once this revision is accepted |
| authorising ruling | `docs/design/te_rulings_v8.md:56` "After C11, the six architecture questions become the required C12 design package". "They must be answered before C12 implementation and qualification."; `docs/design/te_rulings_v8.md:74` "After C11, submit the six architecture questions as the C12 design package." "Resolve the equations, independent alpha/beta supply, conditioning, synthetic truth tests, and uncertainty propagation before implementing and qualifying C12." |
| what the ruling withholds | C12 implementation and qualification are **not** authorised: the five items at `docs/design/te_rulings_v8.md:74` must be resolved first. `docs/design/te_rulings_v8.md:58` "This does **not** authorise a physical acquisition campaign"; `:74` "before implementing and qualifying C12" |
| building on | `docs/design/c11_two_plane_acquisition_spec.md`. C11 is **BUILT** and **INDEPENDENTLY AUDITED**: the module `emfit/two_plane_acquisition.py` and the test file `tests/test_c11_two_plane_acquisition.py` exist, the audit conformance corrections are recorded at `docs/design/c11_two_plane_acquisition_spec.md:219-229`, and the test file holds 53 arms (`def test_` count in `tests/test_c11_two_plane_acquisition.py`, 53 matches, counted this turn). C11 is still **NOT PASSED** (`docs/design/c11_two_plane_acquisition_spec.md:274`). Note the same specification carried four stale status statements: its front-matter row "NOT PASSED, **NOT BUILT**" (`:5`), its module and test rows reading "(not written)", and its closing bullet "not built, and not started" (`:274`), all contradicting its own audit section at `:219` and the module and test file that exist. Those were corrected in place, visibly, in that document, and the corrections are recorded in `docs/handover/status_defect_register.md`; a status line that contradicts the tree misleads the next audit even when another document says otherwise |
| questions answered | Q1 route (`docs/design/te_rulings_v7b.md:133-134`); Q2 equations (`:135`); Q3 alpha/beta supply (`:136`); Q4 conditioning (`:137-138`); Q5 synthetic truth tests (`:139`); Q6 uncertainty propagation (`:140`). Q1 to Q6 are answered in this instalment (sections 2 to 7), **as design answers and not as satisfied states**: five of the six are answered as decisions, and Q3 is answered AS A REQUIREMENT only, its supplier being absent and blocking (section 4, and `V9.5`) |
| carried forward | the five open questions of the C11 specification: Q1 derived versus supplied separation (`docs/design/c11_two_plane_acquisition_spec.md:261`), Q2 which resolvability limit (`:263`), Q3 the amplification expression (`:265`), Q4 what provenance a length uncertainty may carry (`:267`), Q5 is `separation_m` a field at all (`:269`). All five are carried into section 10, each with what it blocks for C12; none of them is closed by this package |
| labels | four only, per R12 (`docs/design/te_rulings_v7b.md:116-118`): **CODE**, **ALGEBRA**, **MODEL/SYNTHETIC**, **MEASURED**. MEASURED appears in this document only as a statement of absence |
| arithmetic provenance | every number in sections 2, 4 and 5 is pasted from the output of `evidence/c12_conditioning/c12_s4_conditioning.py`, stored beside it at `evidence/c12_conditioning/c12_s4_conditioning.txt`; the same two files exist under `.scratch/`, which the repository does not track, and the copies under `evidence/` are byte-identical and are the ones a reviewer should run. Sections 6 and 7 introduce no new computation: their figures are either quoted from section 5, or taken from the tree's declared constants cited in section 4, or derived in a line labelled ALGEBRA. The one exception is the `0.7` factor of the falsifiability bar in section 6, which is a test-design choice and not a measurement. Where the text labels a line ALGEBRA it shows the one-line derivation and computes nothing else in prose |

## 0. What this package is

The six architecture questions are answered here as design decisions. Each answer carries its consequence for what C12 must eventually be, and each is marked **DETERMINED** (the algebra settles it and no ruling is needed), **PROPOSED** (a position this document takes and asks the reviewer to ratify), **ANSWERED AS A REQUIREMENT** (the requirement on the input is stated in full and no ruling is needed, but no object in the tree satisfies it, so the answer specifies the interface and does not supply the thing) or **OPEN** (undecidable from the tree, put to the reviewer with candidates). Q3 alone carries the fourth mark. Revision 1 used only the first three and marked Q3 answered in the front matter while marking it OPEN in section 4, which cannot both be true; `V9.5` returned that contradiction, and revision 2 fixes it here, in the front matter and in section 4.

| question | one-line answer | status | section |
|---|---|---|---|
| Q1 which route | architecture C only, not "both" | PROPOSED | 2 |
| Q2 the equations | `A+ = (v1 b - v2)/(b - a)`, `A- = (v2 - v1 a)/(b - a)` with `b - a = 2 sinh(gd)`, ratio referred to the near plane, and `emfit/ports.py:681` is the `alpha = 0` special case | DETERMINED | 3 |
| Q3 alpha and beta supply | the supplier interface is SPECIFIED, as a five-item contract; no object in the tree satisfies it, so its availability is OPEN and blocking | ANSWERED AS A REQUIREMENT; SUPPLIER OPEN AND BLOCKING | 4 |
| Q4 conditioning | `kappa` is bounded by a declared `K`, the band is set by the low-edge requirement, and a lossy line is better conditioned near the half-wave point | DETERMINED | 5 |
| Q5 synthetic truth tests | three grades of synthetic truth; the tree reaches grade 2, which is the ceiling a software-only test can reach; five mutations, one of which is vacuous unless it is written as an inequality | PROPOSED | 6 |
| Q6 uncertainty propagation | two contributions reported separately and never merged, `dA = M^-1 dv + (dM^-1/dG) v dG`; the gamma contribution is a COVARIANCE carried from the supplier's declared 2x2 of `(Re G, Im G)` through the joint 4x4 of `(A+, A-)` to the 2x2 of the ratio, and not a scalar; the separation enters only as the product `G = gd`, so a separation error is exactly a relative gamma error and cannot be estimated separately | DETERMINED in structure, OPEN in inputs | 7 and 7.1 |

Sections 8 to 12 then do the work a design package owes a reviewer: a provisional refusal sketch (section 8), the blocking list (section 9), the five open questions of the C11 specification carried into C12 (section 10), the rulings requested gathered into one table (section 11), and an explicit statement of what is not claimed (section 12).

Nothing in this package is implemented: there is no C12 module, no C12 test file, and no record admitted by any C12 code. Nothing in this package is measured: MEASURED occurs below only where the text says that a MEASURED quantity is absent. No gate has passed, and this package cannot pass one, because a design document is not an object a gate can admit or refuse.

## 1. What C12 is, and the gate boundary

C12 is **forward/backward separation**: from an admitted two-plane record and an independently qualified propagation constant, recover `A+` and `A-` and hence a local voltage-wave ratio. It is the capability the second gate of `docs/design/te_rulings_v7b.md:37-38` requires ("a second, separate gate must qualify that separation").

**What C12 consumes.**

1. A record admitted by C11, satisfying the six R6 bullets at `docs/design/te_rulings_v7b.md:17-22`: two distinct geometrically defined planes, the same measured field component at both, a common time grid and origin, consistent spatial sampling with documented stencils, a known plane separation with its uncertainty, and the frequency band over which the planes remain distinguishable.
2. A gamma supply carrying the five items of section 4: a validity band, a per-frequency uncertainty, a declared 2x2 real covariance of the product `G = gd`, structured lineage as a set of source-record identities, and a label. A free-text provenance string on its own is not a supplier (`V9.2`).
3. A declared conditioning budget with no default value (section 5).
4. A declared noise model with a derivation class and a named source.

**What C12 emits.**

1. `A+` and `A-` as complex amplitudes at a named reference plane, at a named carrier frequency.
2. The ratio `A-/A+` at that same plane.
3. The real 2x2 covariance of `(Re A+, Im A+)` from the data term alone, obtained as the block that the complex covariance `M^-1 C_v M^-H` induces under a STATED circularity assumption, and not by quoting the complex covariance as though it were the real one (section 7.1(c)).
4. A separately reported gamma contribution, being the real 2x2 covariance of `(Re A+, Im A+)` induced by the supplier's declared 2x2 of `(Re G, Im G)` through the joint 4x4 of `(A+, A-)`, never merged into item 3 and never reduced to a scalar (section 7.1).
5. The joint real 4x4 covariance of `(A+, A-)` under each contribution, and the 2x2 of the ratio `A-/A+` derived from it, because the ratio is the reported estimand and its uncertainty is not either amplitude's (section 7.1(d) and (e)).
6. The magnitude and argument uncertainties of the ratio, obtained from the polar form of that 2x2 and not from its diagonal entries (section 7.1(f)).
7. Two conditioning figures, the relative `kappa` and the absolute `1/sigma_min`, both named, because they measure different things and a budget that quotes one without the other is not a statement about volts (section 5, and `V9.3`).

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
| (ii) a declared constant or a declared model | a numeric `beta(f)` (and `alpha(f)`), with a validity band | yes, in the weak sense that it is not read from the record | a label, a derivation class, a lineage set and a band | admissible, and it makes every C12 result a conditional claim "given gamma". Same status as an impedance reference declaration, not a measurement |
| (iii) an independent modal or geometric solve per frequency | `beta(f)` from geometry and material, band by band | yes genuinely: different data, different code path | its own convergence study, its own uncertainty, and its own lineage as the set of geometry and material records it was solved from | the only candidate that could ever be MEASURED; at present any such supplier would be MODEL/SYNTHETIC, and MEASURED alpha or beta is absent from the tree (`docs/analysis/v7b_architecture_decision.md:709-710`) |
| (iv) a dispersion model tying frequency bins together | a functional form for `beta(f)` over the band | yes, form-conditional | a declared validity band and the parameters that fit it | admissible only if declared as a model with a band; it converts a per-frequency supply into a cross-frequency constraint and must be reported as such |

**IDENTIFIABILITY is not INDEPENDENCE.** The two are routinely conflated, and the confusion would put a gamma estimated from the record into a slot that the specification intends for a gamma supplied from outside it.

ALGEBRA: with `N` planes at known distinct positions, the data are `2N` real numbers against the same 6 real unknowns. The redundancy is `2N - 6`. At `N = 2` it is `-2`, so the system is underdetermined and no inversion exists without an external `g`. At `N = 3` it is `0`: exactly determined, and nonlinear in `g`, so possibly with multiple solutions and with no residual to rank them. At `N = 4` it is `+2`: two real redundancies and therefore a residual that can be reported.

So a third or fourth plane converts gamma from supplied to estimated, and buys a consistency residual that two planes can never have. But an estimated gamma is identified from the same record, which is NOT independence: the estimate and the split would then share their errors, and the operation would be a joint model fit rather than an inversion. That is offered here as a **named alternative**, DEFERRED rather than refused, and not a recommendation. It would need its own gate name, its own conditioning analysis and its own authorisation, and this package does not recommend it. `V9` records the deferral in terms and keeps the route open, which is the difference between a route that was considered and set aside and one that was closed.

**Ruling requested.** Ratify that C12 is architecture C only, that "both" is refused for the three reasons above, and that the third-or-fourth-plane variant is a separate capability requiring a new gate name rather than an extension of C12. RULED (`docs/design/te_rulings_v9.md`, RQ1 and RQ8): C only is accepted, and the multi-plane variant is DEFERRED, NOT REJECTED, with its own gate.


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
4. **The first-order bias in `alpha d` is therefore a property of the interface.** The architecture report carries the expansion: with `eps = alpha d`, `A_hat+ = A+ (1 + eps exp(-j x)/(2j sin x)) - A- (eps exp(+j x)/(2j sin x))`, and in a one-way record the relative bias of `A_hat+` is `eps/(2 sin x)` in magnitude, `eps/2` at `x = pi/2`, unbounded as `x -> n pi` (`docs/analysis/v7b_architecture_decision.md:139-150`, ALGEBRA). Since the function cannot be handed `alpha`, this bias cannot be removed by any caller, only computed afterwards. It is a property of the frozen interface.

**Five candidate dispositions for `emfit/ports.py:681`.**

| disposition | what it costs | consequence |
|---|---|---|
| leave untouched, give C12 its own module | a second copy of the same inverse in the tree | the shipped surface stays frozen, C12 is free to carry complex `gamma` and its own guards. **PROPOSED** |
| extend it to accept complex `beta` | breaks a float contract with nine call sites | a frozen-surface edit with a wide blast radius, for a gain C12 can obtain in its own module |
| add a sibling inside the same frozen module | enlarges a module whose header states it touches nothing else (`emfit/ports.py:39-40`) | keeps the algebra adjacent, but still edits the frozen surface |
| move it | breaks every call site | refactor risk with no capability gain |
| C12 imports it and refuses `alpha != 0` | C12 could never express a lossy line | the `alpha d` bias becomes unremovable by construction, not by oversight |

For the recommended disposition (own module, shipped function untouched) a **cross-check arm** is required: at `alpha = 0`, C12's inversion must reproduce `travelling_waves` on a shared fixture to a relative `1e-15`, so the two copies cannot silently diverge. That arm is a test of agreement between two implementations of the same algebra, not a measurement and not a gate. RULED (`docs/design/te_rulings_v9.md`, the RQ7 bullet of its section 3) with a condition on WHERE it may run: on DECLARED WELL-CONDITIONED fixtures only, never near a singular point, because near `beta d = n pi` both implementations lose the same digits and their agreement there is a property of the fixtures rather than evidence about either.

**One prior document exists and is not ratified.** `docs/design/route_c_model_spec_v1.md` already in the tree is a specification-only sketch of a Route C estimator. Its written sections are `## 1 Statement of the problem` (`:62`), `## 2 Model equations` (`:136`), `## 3 Parameter set: fixed versus free` (`:344`) and `## 4 Identifiability` (`:431`); no section 5 heading exists in the file, so sections 1 to 4 of a planned eight are written. It claims no gate. It is not ratified, and where the two documents differ this one governs for C12.

## 4. Question 3: what supplies alpha and beta?

**ANSWERED AS A REQUIREMENT; THE SUPPLIER IS OPEN AND BLOCKING.** This is the question that stops C12 (`docs/design/te_rulings_v7b.md:136`), and the two halves of that sentence are different things. The INTERFACE can be specified, and the contract below is that specification: it is a complete statement of what a supplier must carry. What is absent is an object that satisfies it, since nothing in the tree carries more than the first item, and that absence blocks C12. Revision 1 marked this section OPEN while its front matter claimed all six questions answered, which cannot both be true; `V9.5` returned the contradiction and this paragraph is the correction.

**What the tree actually has.** A plane separation declared as a bare constant, `12.0e-3` m, carrying no stated uncertainty (`docs/analysis/v7b_architecture_decision.md:103-106`, CODE `emfit/independent_alpha.py:128`). A declared per-plane noise of 0.1 % on amplitude and 1 mrad on phase, which says of itself that it is "declared rather than measured" and that "nothing in this module reads it back from data" (`docs/analysis/v7b_architecture_decision.md:103-105`, CODE `emfit/independent_alpha.py:130-133`). A coverage factor `k = 3` that is a convention of the C1 propagation rather than a certificate (`docs/analysis/c7_door_repair_report.md:269`, "`k = 3` is the coverage factor"). And no measured alpha or beta anywhere: "No physical `alpha` or `beta` appears anywhere in the tree: only declared constants and iterated trial values" (`docs/analysis/v7b_architecture_decision.md:709-710`). MEASURED, for both quantities, is absent.

**The formal requirement on a supplier, raised from four items to five by `V9.2`.** A supplier admissible for C12 must carry, as a list:

1. A `beta(f)` over a declared validity interval, and an `alpha(f)` as well if the lossy case is claimed, since the two are not separable from a declared `beta` alone.
2. A per-frequency uncertainty, and a covariance ACROSS frequency wherever the model ties bins together, in which case the correlation is part of the supply and not a reporting detail.
3. **A declared 2x2 real covariance of the product `G = gd`,** carrying the `alpha`/`beta` correlation, with the separation uncertainty folded into the product rather than declared beside it. This is the item revision 1 lacked. Section 7 shows that `d` and `g` enter the inversion only as the product, so a supplier that states a variance for `g` and a variance for `d` separately has stated two numbers the inversion cannot use, and the covariance of the product is the only form in which a separation uncertainty can reach C12. A diagonal covariance in `(alpha d, beta d)` is a special case and must be declared as one, in those terms.
4. **Structured lineage, being the set of source-record identities the numbers were derived from, together with the derivation class.** A free-text provenance string is not admissible in its place: a string can be composed to satisfy whatever reading is applied to it, and a check that reads prose is not a check. The set is what turns independence into a test rather than a judgement (section 8, `GAMMA_HAS_NO_LINEAGE`).
5. A label. Since MEASURED is absent today, any supplier that exists now is CODE, ALGEBRA or MODEL/SYNTHETIC, and the label must say which. MODEL/SYNTHETIC is admissible for a labelled software test and never as a measured input.

The change from four items to five is not a renumbering. Item 3 is new, item 4 replaces a free-text string with a set, and those two additions decide whether the uncertainty of section 7 can be computed at all.

**The circularity that must be refused in code, not disrecommended.** A gamma derived from these same two planes is B's ratio (`docs/design/te_rulings_v7b.md:28-29`), it is the same data C12 inverts, and it must raise a refusal at the point of consumption. A comment saying "do not do this" is not a refusal. Revision 1 wrote the check as a test on a provenance string, which is unenforceable, because a supplier can write any string and a check that pattern-matches prose tests the writer's vocabulary rather than the supplier's independence. `V9.2` requires the test to be a SET OPERATION: the supplier carries the identities of the records its numbers derive from, C12 carries the identity of the record it is about to invert, and the refusal fires when the two sets intersect (section 8, `GAMMA_LINEAGE_OVERLAPS_RECORD`). That test can fail, and it can be shown to fail by supplying an overlapping set.

**Ruling requested.** What must a gamma supplier carry, and be able to show, before C12 may consume one: is the list above the admission bar, and is a MODEL/SYNTHETIC labelled supplier admissible for a software-only synthetic truth test in the way R2 allows for an uncertainty (`docs/design/te_rulings_v8.md:68`)? RULED (`V9.2`): the list is the admission bar, raised to five items by the covariance and by the lineage set, and MODEL/SYNTHETIC is admissible for a labelled software test and never as a measured input, so a physical reading of a C12 result stays conditional on the supplier's own qualification.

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

Two readings, with the numbers. At `x/pi = 1.00` the condition number falls `1.63312e+16`, `200.012`, `40.0584`, `20.1173`, `10.2386` as `alpha d` goes `0.00`, `0.01`, `0.05`, `0.10`, `0.20`. At `x/pi = 0.50` it rises `1`, `1.01005`, `1.05127`, `1.10517`, `1.2214` over the same ladder. So the worst case over a band is set by the BAND EDGE, and at both tabulated edges loss IMPROVES it: the `x/pi = 0.10` column reads `6.31375`, `6.31094`, `6.24483`, `6.05334`, `5.45935`, so every rung with `alpha > 0` is better conditioned than the lossless rung at the same abscissa, and the `x/pi = 0.90` column is its mirror. Near the half-wave point the improvement is fourteen orders of magnitude at the first rung, `1.63312e+16` against `200.012`. Loss therefore narrows the conditioning over a band rather than shifting it: it improves the worst case and degrades the best case, which reads `1` at `alpha = 0` against `1.2214` at `alpha d = 0.20`. Revision 1 said the opposite of the first half, namely that loss made the edge worse, and its own table contradicts it; the correction is applied here and logged.

**The five positive controls that check the script**, because a table nobody checked is decoration. (i) at `alpha_d = 0`, `kappa` against `max(|tan(x/2)|, |cot(x/2)|)` at seven abscissae, relative errors `1.407e-16`, `3.679e-16`, `2.220e-16`, `1.839e-16`, `2.813e-16`, `2.232e-16`, `0.000e+00`; (ii) `kappa(0, 0.25)` against `2.414213562373095`, relative error `3.679e-16`; (iii) `kappa(0, 0.10)` against `6.313751514675043`, relative error `0.000e+00`; (iv) `det_abs` against `2|sin(x)|` at seven abscissae, relative error `0.000e+00` in every case; (v) `det_abs(0.10, 1.00)` against `2 sinh(0.1)`, relative error `6.927e-16`. The script prints `ALL CONTROLS PASSED (i..v)`. These are arithmetic checks on a model, not a measurement.

**The band C12 may report on.** `kappa <= K`, with `K` a DECLARED input and no default. ALGEBRA: `max(|tan(x/2)|, |cot(x/2)|) <= K` inverts to `x in [2 atan(1/K), pi - 2 atan(1/K)]`, pasted from the scratch output as `x_lo = 0.7853981633974484` rad `= 0.25 pi` and `x_hi = 2.356194490192345` rad `= 0.75 pi` at `K = 2.414213562373095`, that is `K = 1 + sqrt(2)`, giving exactly `[pi/4, 3pi/4]`. With the tree's declared `12.0e-3` m separation the band is `3.1228381e+09` Hz to `9.3685143e+09` Hz, and the declared `5.83e+09` Hz carrier sits inside it at `kappa = 1.1104153` (scratch sections (5) and (6), pasted). Three riders, from `V9.3` and `V9.1c`. `K` has no default and is FROZEN BEFORE GRADING, so a result cannot be graded against a budget chosen after the fact. The inversion quoted above is the LOSSLESS one, so at `alpha > 0` the band is bracketed numerically, as the paragraph below sets out. And `1/sigma_min` is reported BESIDE `kappa` at every abscissa, never in place of it, because `kappa` bounds a relative error and cannot produce a volt.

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

Four things follow, and the fourth is a retraction of this package's own reading.

1. **The rule is one-sided.** It is a ceiling against the singular end only: it bounds `beta_max * d <= fraction * pi`, and says nothing about the other end.
2. **No choice of `d` can make the split well conditioned "up to `beta_max`".** ALGEBRA: `kappa = cot(x/2)` grows without bound as `beta d -> 0`, so a band with a lower edge is required, and that lower edge is the sixth R6 bullet's business (the band over which the planes remain distinguishable, `docs/design/te_rulings_v7b.md:22`), not the spacing heuristic's. The docstring's "up to ``beta_max``" therefore overstates what the rule delivers.
3. **At 5.83 GHz the rule returns `d_suggest = 0.0064277971` m, where `kappa = 2.4142136`, while the tree's own declared `12.0e-3` m sits at `kappa = 1.1104153`**, and the rule would refuse that separation, being `1.8668915` times larger (`12.0e-3/d_suggest` in the scratch output, and its own rule check prints that `d = 12.0e-3 m VIOLATES the rule`). The heuristic refuses the better geometry.

4. **The docstring's "eighth of a guide wavelength" is CORRECT, and revision 1 was wrong to call it the flaw. RETRACTED (`V9.1`).** ALGEBRA: `lambda_g = 2 pi / beta`, so `fraction * pi / beta_max` with `fraction = 0.25` is `pi/(4 beta_max) = lambda_g/8` exactly. The docstring and the code agree, and a quarter of a guide wavelength would need `fraction = 0.5`. Revision 1 asked for the docstring to be "corrected" to a quarter, which was an arithmetic error on this package's side; it is retracted in full here rather than softened. **The docstring's "eighth" stands, and no correction to it is requested.**

**The ceiling must not become an acceptance criterion, and a lossy band is not the lossless band. Two consequences that belong here rather than in section 11, because both are properties of section 5's arithmetic.**

**First, the ceiling and the band are not two constraints on the same object.** ALGEBRA: for `K = 1 + sqrt(2)` the band is `[pi/4, 3pi/4]`, and the helper's ceiling is `beta d <= pi/4`. Imposed together, the feasible set is the single point `beta d = pi/4`, and a capability whose feasible set is one point is not a capability. **Ruled (`V9.1b`): the helper's ceiling is a spacing recommendation for a caller who has declared no band. It is not an admission test and not an acceptance criterion for C12.** C12's reportable band comes from its own declared `K`, with BOTH edges derived from that `K`.

**Second, the lossless closed form does not survive loss.** `kappa = max(|tan(x/2)|, |cot(x/2)|)` and its inversion into `[2 atan(1/K), pi - 2 atan(1/K)]` are identities at `alpha = 0`. At `alpha > 0` a different matrix is being factored, so a lossy band must be bracketed NUMERICALLY, by bisection on `kappa(x; alpha d)` computed from the matrix itself, one bracket per side of the minimum, and the result is neither the lossless band nor centred on `pi/2` unless the loss is very small. ALGEBRA, from the table above at `alpha d = 0.20`: the ladder is `5.45935`, `2.41681`, `1.2214`, `2.41681`, `5.45935` over `x/pi` of `0.10`, `0.25`, `0.50`, `0.75`, `0.90`. Monotonicity on each side is OBSERVED on the tabulated grid and is not proven here, so a bisection must verify that each bracket contains a sign change rather than assume it.

This is a finding about the heuristic and not a recommendation to change it, since `emfit/ports.py` is a frozen-surface module (`docs/analysis/v7b_architecture_decision.md:124-130`).

**Ruling requested, restated after `V9.1`.** Is the reading ratified that (a) the shipped rule is a ONE-SIDED ceiling and stays one, (b) its docstring's "eighth of a guide wavelength" is CORRECT and needs no correction, revision 1's reading of it being retracted above, (c) the ceiling is NOT an acceptance criterion for C12, so that it may not be imposed together with the band from `K` and collapse that band to a point, and (d) C12's band comes from a declared `K` with both edges computed on the actual matrix, numerically when `alpha > 0`? And is C11's Q2 answered by that reading, namely that `beta * separation = pi` and `beta_max * d <= 0.25 * pi` serve different purposes, the first an unambiguity limit and the second a one-sided conditioning ceiling?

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

**Three further arms belong to C12 alone, because C12 supplies `g` where C11 estimated it.** The first perturbs the SUPPLIED gamma by the covariance it declares and asserts that the reported gamma covariance equals the first-order prediction of section 7.1, which is a 2x2 per amplitude and a joint 4x4 over the pair, and NOT the scalar `|dA/dg|^2 sigma_gamma^2` that revision 1 carried: the scalar is the isotropic special case, so an arm written against it passes on any implementation that ignores the `alpha`/`beta` correlation, which is the defect the arm exists to catch. The arm must therefore draw from a DECLARED covariance with a NON-ZERO `alpha`/`beta` correlation, and fail on an implementation that treats it as diagonal. The second re-runs M1 and M2 with the separation at fault rather than the record, so the failure is injected on the input side and the arm shows that the geometry cross-check still catches it when `d` is an argument rather than an attribute of the record. The third feeds a rank-1 record and asserts a refusal, in the same form as M4 but exercised through the public path.

**The independence arm C11 runs cannot simply be copied, because C12 takes `g` as an input and so cannot assert the absence of a gamma parameter.** What it asserts instead is structural: the module never DERIVES gamma from the trace, so there is no fitting call on the trace and no cross-plane ratio formed outside the inversion. This is the analogue of C11's guard 5, and it is a structural assertion about the code path rather than a numerical one, which is why it is checked by reading the call graph as much as by calling a test.

**Ruling requested.** Is GRADE 2 the accepted ceiling for C12's software evidence, that is, does the reviewer accept that C12 will be green at grade 2 and unpassed until a grade-3 standard exists, and that no arm at grade 1 or grade 2 may be reported as a physical validation?

## 7. Question 6: uncertainty propagation

**DETERMINED** in structure, **OPEN** in inputs. Answer to `docs/design/te_rulings_v7b.md:140`.

**C12 carries two uncertainty sources that must be reported separately, because one is reducible by averaging and the other is not.** The first comes from the record and falls as more of the record is averaged. The second comes from the supplied `g` and does not fall at all, being a property of an input rather than of a measurement. A single reported number would let a reader average away the part that cannot be averaged, and preventing that is the whole purpose of this section.

ALGEBRA: `dA = M^-1 dv + (dM^-1/dg) v dg`, the data term and the gamma term in that order. The first is linear in the record's error, the second is linear in the supplied gamma's error, and no step of the derivation mixes them, which is why they are carried and reported as two separate objects rather than as one budget.

**The gamma term does not shrink with more records or with more averages, because it is a property of the supplied `g`.** ALGEBRA: differentiate `M A = v` at fixed `v`, giving `(dM/dg) A + M (dA/dg) = 0`, hence `dA/dg = -M^-1 (dM/dg) A`, with `dM/dg = [[0, 0], [-d a, +d b]]` for `a = exp(-gd)` and `b = exp(+gd)`. Every factor in that expression is deterministic once `g` and `d` are declared, so averaging cannot touch it; only a better gamma can. Section 7.1 works in the product `G = g d`, where the same derivative reads `dM/dG = [[0, 0], [-a, +b]]`; the two differ by the factor `d`, as they must, and the covariance the supplier declares is that of the product.

**The data term is the 2x2 covariance of R9 and explicitly not the scalar that R9 rejected.** R9 requires `sigma^2 (X'WX)^-1` and not `sigma^2 / (sum_n w_n |s_n|^2)`, which is the isotropic special case. ALGEBRA: the rejected scalar is that special case and understates `sigma` by `sqrt(2) = 1.4142`, so a budget built from it is optimistic by that factor in each component before any geometry enters. Propagating the accepted form gives `Cov(A) = M^-1 Cov(v) M^-H`, and the worst-direction bound on it carries `1/sigma_min`, the absolute amplification that section 5 already tabulates beside `kappa`. Section 5 and this section therefore speak the same language: the same `sigma_min` bounds the deterministic error and the statistical one, and a reader may move a number between the two paragraphs without rescaling it.

**The finding, which is the part of this section that is not bookkeeping: in this model `d` and `g` appear only as the product `gd`, so a separation error is exactly a relative gamma error.** ALGEBRA: `g d (1 + eps) = (g (1 + eps)) d`, so `d -> d (1 + eps)` and `g -> g (1 + eps)` multiply the same product by the same factor, and nothing else in the inversion sees either `d` or `g` on its own. The two perturbations act on the record through one and the same operator, so no test on a two-plane record can tell them apart. A separation uncertainty therefore cannot be separately estimated from such a record: it must be SUPPLIED, and C12 must either fold it into the stated uncertainty of the product `gd` or report it as inseparable from a relative gamma error, and it must never report the two as independent contributions. This is the link from the C11 open questions on derived versus supplied separation, on the provenance a length uncertainty may carry, and on the amplification expression, to C12's uncertainty claim, and it is why section 4's requirement on a gamma supplier has to state the uncertainty of the product and not the uncertainty of each factor.

**The finding does not extend to every systematic, and reading it that way would over-read it: a sample-timing skew is not degenerate with gamma.** ALGEBRA: a skew `delta_t` on one plane produces a differential phase `phi = omega * delta_t` on that plane alone, entering as a complex factor on `v1` or `v2` rather than as a common scale on `g`, so no rescaling of `g` reproduces it. It must therefore be declared and corrected in the record and never propagated as a gamma uncertainty, because a systematic common to both planes cannot be bounded from the record itself. That is the C11 requirement on a common time grid and a common time origin doing work, and it is why that requirement is not bookkeeping.

**The declared noise model is `0.1` per cent on amplitude and `1` mrad on phase, declared and underived, therefore MODEL/SYNTHETIC.** C12 must refuse a noise model that declares neither a derivation class nor the source it was taken from, mirroring C11's refusals, so that a declared figure can never be read as a characterised one. A MEASURED noise model is absent from the tree, so the value of the data term in a first C12 report is a property of a declared input and not of the instrument.

**The report shape is seven items, and the seventh is a rule rather than a quantity.**

1. The point estimate `A`, with the reference plane, the carrier frequency and the labels of section 1.
2. The data term: the real 2x2 covariance of `(Re A+, Im A+)` induced by `M^-1 C_v M^-H` under a STATED circularity assumption, and not the complex covariance quoted as though it were the real one (section 7.1(c)).
3. The gamma term: the real 2x2 covariance of `(Re A+, Im A+)` induced by the supplier's declared 2x2 of `(Re G, Im G)` through the joint 4x4 of `(A+, A-)`, never reduced to a scalar and never merged into item 2 (section 7.1(a) to (d)).
4. The joint real 4x4 covariance of `(A+, A-)` under each contribution, and the 2x2 of the ratio `A-/A+` derived from it, because the ratio is the reported estimand and its uncertainty is neither amplitude's (section 7.1(e)).
5. The magnitude and argument uncertainties of the ratio, from the polar form of that 2x2 and never from its diagonal entries (section 7.1(f)).
6. Two conditioning figures, the relative `kappa` and the absolute `1/sigma_min`, both named, because they measure different things and a figure that quotes one without the other is not a statement about volts (section 5).
7. The rule that the two contributions are added only when their cross-covariance vanishes, and are otherwise reported side by side with no combined figure at all, because a combined figure would be a claim about a cross term that was never computed (section 7.1(g)).

**Ruled (`V9.4`).** The structure is accepted and the covariance was returned for revision; section 7.1 is that revision. The separation folds into the uncertainty of the product `G = g d` and is not reported beside it, the supplier carries a declared 2x2 real covariance of `(Re G, Im G)`, and a supplier that states a separation uncertainty but no covariance of the product is refused under the `V9.2` contract rather than admitted against a default. What RQ6 still waits on is not a ruling but a supplier: the contract now exists and nothing in the tree satisfies it (section 9).

### 7.1 The covariance contract

**The random variable is the product `G = g d`, not `g` and not `d`.** Section 7's finding says why: the model sees the two only as that product, so no record can separate their errors, and an object that no record can separate is a single random variable for the purposes of a report. Everything below is stated in `G`.

**Revision 1's scalar was the isotropic special case, and that is the same error R9 already refused.** ALGEBRA: `|dA/dg|^2 sigma_gamma^2` is what a declared covariance `Sigma_G = sigma^2 I` produces, that is `alpha` and `beta` of equal weight and uncorrelated. Substituting `Sigma_G = sigma^2 I` into the chain below gives `Sigma_A = sigma^2 |f|^2 I`, isotropic in `(Re, Im)` with the scalar as its single entry, which is the identical structure R9 refused on the data side when it rejected `sigma^2 / (sum_n w_n |s_n|^2)` in favour of `sigma^2 (X'WX)^-1`. Section 7's own paragraph records that the refused scalar understates by `sqrt(2) = 1.4142`; the gamma term carries the same structure and needs the same treatment, and the parallel is exact, which is why the chain is not optional.

**(a) A declared 2x2 real covariance of `(Re G, Im G)`, with the separation uncertainty folded in.** `G` is complex, so its error is a point in the real plane and its covariance is a real, symmetric 2x2 whose off-diagonal carries the `alpha`/`beta` correlation. That form is COMPLETE for a single complex quantity, which is why the contract is stated in it: for one variable the pair of a complex covariance and a pseudo-covariance is equivalent information, and the real 2x2 makes the `Re`/`Im` correlation impossible to omit by accident. A supplier that states one variance, or states an uncertainty on `g` and on `d` separately and expects the reader to combine them, does not satisfy this item; `Sigma_G = sigma^2 I` is the special case and must be declared as one (`V9.2`). The quantity is underived and therefore MODEL/SYNTHETIC unless a supplier qualifies it.

**(b) The full real 4x4 of the two plane observations, with the cross-plane block DECLARED and not defaulted.** Order the observations `(Re v1, Im v1, Re v2, Im v2)`; their covariance is 4x4, the two diagonal 2x2 blocks are each plane's own error, and the off-diagonal 2x2 block is the cross-plane correlation. That block is not zero by default. A local oscillator, a clock, a shared reference plane or a common receiver path gives both planes a common error component, and a common component is perfectly correlated rather than independent. The sign of the block decides whether averaging across planes helps or hurts, so leaving it to a default is leaving the direction of that effect to chance.

**(c) Complex covariance, pseudo-covariance, and how the real covariance follows.** The second-order description of a complex vector is two matrices, `C = E[(x - E x)(x - E x)^H]` and `P = E[(x - E x)(x - E x)^T]`, and the real covariance follows from both: `Sigma = 0.5 * [[Re(C+P), -Im(C-P)], [Im(C+P), Re(C-P)]]`. Under `w = M^-1 v` both propagate, as `C_w = M^-1 C_v M^-H` and `P_w = M^-1 P_v M^-T`, so a complex propagation moves the pseudo-covariance as well and a chain that carries only `C` carries only half the object. `P = 0` is CIRCULARITY: it is a property of the noise, it must be stated where it is used, and it is not implied by `M` being complex. Quoting `M^-1 C_v M^-H` on its own is never the promised real covariance: it is one of the two inputs to the identity above, and quoting it as the answer is the same substitution R9 refused, one level up.

**(d) Propagation to the joint covariance of `(A+, A-)`, through the sensitivity to `G`.** ALGEBRA: differentiate `M A = v` at fixed `v`, giving `dA/dG = -M^-1 (dM/dG) A` with `dM/dG = [[0, 0], [-a, +b]]`, `a = exp(-G)`, `b = exp(+G)`. Section 7's version of the same derivative, `dM/dg = [[0, 0], [-d a, +d b]]`, differs by the factor `d`, as it must, since `d/dg = d * d/dG`; that difference is exactly why the covariance is declared in `G` and not in `g`. The map is linear in `dG`, so this Jacobian is exact and no second-order term is dropped anywhere in the chain. `A` is holomorphic in `G`: it is built from `exp(+/-G)` and from the inverse of a matrix polynomial in the same, so `dA/dGbar = 0`, a circular `G` gives a circular `A`, and a non-circular `G` gives a non-circular `A`, which is why the pseudo-covariance has to be carried rather than assumed away. For holomorphic scalar `f`, the real 2x2 Jacobian acting on `(Re dG, Im dG)` is `[[Re f, -Im f], [Im f, Re f]]`. Then `Sigma_A = J Sigma_G J^T`, with `J` the real 4x2 obtained by stacking that block for `f+ = dA+/dG` and `f- = dA-/dG` in the column order `(Re A+, Im A+, Re A-, Im A-)`. Stacking is what makes the pair's correlation appear: propagating `A+` alone loses it, and the ratio of (e) needs it, because `A-` is what stands in the numerator.

**(e) The covariance of the ratio `A-/A+`, derived from that joint covariance.** ALGEBRA: `dR/dA- = 1/A+` and `dR/dA+ = -A-/A+^2`. Both are complex, each becomes a real 2x2 block by the rule of (d), and the real 2x4 `J_R` collects them in the SAME column order, giving `Sigma_R = J_R Sigma_A J_R^T`. Nothing here is diagonal in general: the cross block of `Sigma_A` between `A+` and `A-` enters `Sigma_R` with the weight `-A-/A+^3`, and dropping it is not a simplification but a different estimand.

**(f) Magnitude and argument through the polar form, never through the diagonal entries.** ALGEBRA: with `u = (Re R, Im R)/|R|`, `sigma_|R|^2 = u^T Sigma_R u`; with `n = (-Im R, Re R)/|R|`, `sigma_arg^2 = n^T Sigma_R n / |R|^2`. The diagonal entries of `Sigma_R` are the variances of the real and of the imaginary part. They are the modulus variance and the argument variance only when the point lies on an axis of the error ellipse, and not otherwise. A report that takes the square roots of the diagonal and labels them a magnitude uncertainty and a phase uncertainty is wrong by a rotation, and it is wrong in the direction that looks plausible, which is why this is a rule and not a remark.

**(g) The two contributions are added only when their cross-covariance vanishes.** The data term and the gamma term are two contributions to the same `Sigma_A`, and a single combined figure is a sum only when `Cov(data, gamma) = 0`. That condition is not a modelling preference: it is the statement that the supplied `G` was not derived from the record being inverted, which is precisely what the lineage check of sections 4 and 8 makes testable as a set of source-record identities. Where the check passes, the two covariances add and the combined figure is honest. Where it does not, or where it cannot be run at all because the supplier carries prose rather than identities, the two are reported side by side and no combined figure is issued.

**The chain is what section 1's emit list and section 7's seven-item report shape refer to, and the letters (a) to (g) are the ones `V9.4` uses, so the correspondence can be checked item by item.** Not one line of it is authorised for implementation.

## 8. What C12 must refuse, as a provisional sketch

**PROPOSED, and explicitly not a specification.** A capability whose inputs arrive from outside it needs a boundary that can fail, and the refusals listed here are that boundary. This is a sketch: the full refusal table, with conditions, messages and tests, belongs to the C12 specification, which is not written, and nothing on this page is authorised for implementation.

| `code` | the condition it names | why it cannot be a warning |
|---|---|---|
| `RECORD_NOT_ADMITTED_BY_C11` | the record does not satisfy the six requirements C11 admits against | an unadmitted record has no defined plane positions, so every later number is unlocated |
| `GAMMA_HAS_NO_UNCERTAINTY` | the supplied `g` carries no stated uncertainty | section 7 reports the gamma term as a separate covariance, so an uncertainty-free `g` makes one of the two required items uncomputable, and a default would silently invent it |
| `GAMMA_HAS_NO_LABEL_OR_CLASS` | the supplied `g` carries no label, or no declared derivation class, the four classes being declared constant, analytic model, fit to records and measurement | a free-text string in place of either does not satisfy this code, because a string can be composed to satisfy whatever reading is applied to it (`V9.2`); without the pair a reader cannot tell a declared constant from a fit from a measured value, and the label discipline of this document collapses |
| `GAMMA_OUTSIDE_VALIDITY_BAND` | the carrier, or the band requested, falls outside the interval the supplier declares | a constant extrapolated past its own band is a different physical claim from the one that was qualified |
| `CARRIER_NOT_NAMED` | no carrier frequency, or no reference plane, is named | the ratio is a function of both, so an unnamed one is not a quantity; section 3 carries the reference-plane argument |
| `RANK_DEFICIENT_RECORD` | the record carries no quadrature content, so the two planes do not determine two independent equations | this is M4 of section 6, and its only honest outcome is a refusal rather than a recovered pair |
| `CONDITIONING_EXCEEDS_DECLARED_BUDGET` | the operating point violates the declared `K` | `K` has no default (section 5), so there is nothing to compare against unless the caller declares one |
| `GAMMA_HAS_NO_LINEAGE` | the supplied `g` carries no set of source-record identities | `V9.2` requires lineage as a set and not as prose; with no set there is no test to run, so the independence of the gamma from the record about to be inverted is unestablished, and an unestablished independence is exactly what section 7.1(g) forbids a combined covariance to assume |
| `GAMMA_LINEAGE_OVERLAPS_RECORD` | the supplier's set of source-record identities intersects the identity set of the record about to be inverted | this is the circularity described in section 4, and a set intersection is a check that can fail, which is what `V9.2` asks for; revision 1 wrote it as a test on a provenance string, and a check that matches prose tests the writer's vocabulary rather than the supplier's independence |

**Each refusal is a check that can fail, not a comment, and a code with no failing test standing behind it is a wish.** There are nine codes and they do not fail in the same way. Five are settled by looking at the SURFACE of the input, since each names a field, a label or a set that is present or absent: `GAMMA_HAS_NO_UNCERTAINTY`, `GAMMA_HAS_NO_LABEL_OR_CLASS`, `GAMMA_HAS_NO_LINEAGE` and `CARRIER_NOT_NAMED`, with `RECORD_NOT_ADMITTED_BY_C11` delegated to C11's own six checks rather than re-implemented here. Three need the input EVALUATED: `GAMMA_LINEAGE_OVERLAPS_RECORD` is a set intersection, `RANK_DEFICIENT_RECORD` is a rank test on the plane data, and `CONDITIONING_EXCEEDS_DECLARED_BUDGET` is a `kappa` computed on the actual matrix. `GAMMA_OUTSIDE_VALIDITY_BAND` is the ninth and it is both, because the presence of a declared interval is a surface check while a carrier inside that interval with a requested band outside it is an evaluation. The last four are the ones with teeth: each needs a test that deliberately constructs a well-formed input which is nevertheless wrong, and only such a test shows that the check is there at all.

**No ruling is requested on the individual codes.** The ruling requested is on the principle only, that the boundary be enforced rather than documented, which is put as part of RQ2 in section 11, since what a supplier must carry and what must be refused when it does not are the same boundary seen from two sides.

## 9. What must exist before C12 can be specified

**BLOCKING**, five items, none of them satisfied today.

1. **A gamma supplier carrying the five items of section 4 as `V9.2` revises it**: a declared validity band over which `alpha(f)` and `beta(f)` are stated, a per-frequency uncertainty with the across-frequency correlation wherever the model ties bins together, a declared 2x2 real covariance of the product `G = gd` carrying the `alpha`/`beta` correlation and folding in the separation, lineage as a set of source-record identities with a derivation class, and a label. Nothing in the tree is such a supplier, and until one exists there is nothing to invert against, so this item unblocks the whole capability.
2. **A declared noise model carrying a derivation class and a named source.** It unblocks the data term of section 7 and the M5 mutation of section 6.
3. **A declared conditioning budget `K`.** It unblocks the reportable band and the refusal on conditioning.
4. **The uncertainty of the separation settled at the level of the product `G = gd`.** It unblocks the two-term report of section 7.1, and how it is treated is already ruled (`V9.4`); what is missing is a supplier that can declare the covariance of the product, and no further arithmetic will supply one.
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

The per-section rulings asked in sections 2 to 7 were consolidated here in revision 1, and this revision records the ruling each one received. The table carries the position taken, the ruling given in `docs/design/te_rulings_v9.md`, and the cost of the alternative; where the wording differs, that document governs the decision and this one governs the argument.

| `RQ` | the decision wanted | the position taken, and the ruling received | the alternative, and what it costs |
|---|---|---|---|
| RQ1 | that C12 is architecture C only, and that "both" is refused | C only, with the multi-plane route DEFERRED rather than rejected and needing its own gate. **ACCEPT** | C12 would then be claiming C6's capability beside its own, and would need two gate names |
| RQ2 | what a gamma supplier must carry | the five-item list of section 4 as `V9.2` revises it: a band, a per-frequency uncertainty with across-frequency correlation, the declared 2x2 real covariance of `G = gd`, lineage as a set of source-record identities with a derivation class, and a label. **ACCEPT WITH ADDITIONS** | a supplier admitted on its numeric content alone, which makes the reported uncertainty a guess, and a free-text provenance string doing the work of a lineage set, which makes independence a matter of vocabulary |
| RQ3 | that the conditioning budget is stated as a relative `kappa` bound rather than an absolute `1/sigma_min` bound | relative `kappa` as the frozen acceptance budget, with no default and frozen before grading, AND the absolute `1/sigma_min` reported beside it, with the uncertainty arithmetic on the absolute scale and the full covariance. **ACCEPT WITH ADDITION** | a budget stated only as an absolute bound, whose meaning changes with the abscissa, and a budget fixed after the result was seen, against which no result can be graded |
| RQ4 | whether the quarter-`pi` spacing heuristic stays a ceiling, with C12's band coming from `K` and a declared lower edge | the docstring's "eighth of a guide wavelength" is CORRECT and no correction to it is requested; the rule stays a one-sided ceiling, demoted to a recommendation for a caller with no declared band and explicitly not an acceptance criterion, with C12's band from its own `K` and BOTH edges computed on the actual matrix, numerically at `alpha` above zero. **RETURN FOR CORRECTION**, answered by `V9.1`, `V9.1b` and `V9.1c` | imposing the ceiling together with the band, which at `K = 1 + sqrt(2)` leaves the single point `beta d = pi/4` and so refuses every geometry but one, including the tree's own declared separation |
| RQ5 | that GRADE 2 is the accepted ceiling for C12's software evidence | yes, and no arm at grade 1 or grade 2 may be reported as a physical validation. **ACCEPT** | requiring a grade-3 standard before C12 may be specified, which would block the capability indefinitely since no such standard exists in the tree |
| RQ6 | that the uncertainty is reported as two terms, with the separation folded into the product `gd` | yes on structure, and the gamma term carried as the covariance chain of section 7.1(a) to (g), not as the scalar `sigma_gamma^2` times the squared magnitude of `dA/dG`, which is only the isotropic special case `Sigma_G = sigma^2 I`. **ACCEPT THE STRUCTURE, REVISE THE COVARIANCE** | requiring a separately estimated separation uncertainty, which section 7 shows a two-plane record cannot supply, so the alternative is not merely costly but impossible; and reporting the scalar, which passes on any implementation that ignores the `alpha`/`beta` correlation |
| RQ7 | the disposition of `emfit/ports.py:681` | that it stays frozen, and C12 gets its own module with a `1e-15` equivalence arm at `alpha = 0`, exercised on DECLARED WELL-CONDITIONED fixtures only and never near a singular point. **ACCEPT**, with that fixture condition | extension to a complex propagation constant, which edits a frozen surface used elsewhere for a gain C12 can obtain in its own module; and an equivalence arm run near `beta d = n pi`, where both implementations lose the same digits and agreement there is a property of the fixture |
| RQ8 | whether a three-or-more-plane route gets its own gate name or is recorded here as a rejected alternative | recorded as DEFERRED, not rejected, with its reason and with its own gate name reserved for it. **ACCEPT WITH CLARIFICATION** | that it resurfaces at each review as though it were an open option, and the counting in section 2 is what decides it, not preference |

**The two decisions this paragraph used to ask for now exist as rulings.** RQ2 is answered by `V9.2` and RQ6 by `V9.4`, and this revision applies both in sections 4, 7, 7.1 and 8. Beyond RQ6 the ruling accepts RQ1, RQ5, RQ7 and RQ8, the last with a clarification, and accepts RQ2 and RQ3 with additions; RQ4 is returned for correction. All eight are therefore settled on the page, and what remains is not a decision but an object: the supplier `V9.2` describes, which nothing in the tree satisfies (section 9).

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

## Revision log

Revision 1 of this document was submitted for review and returned with five rulings, `V9.1` to `V9.5`, of which `V9.1` carries two addenda, `V9.1b` and `V9.1c`. This revision applies every one of them in place, so the argument above is the post-ruling argument and not a revision 1 text with a corrigenda list bolted on. The table records where each ruling landed, and each line number names the sentence that carries it.

| ruling | what it required | applied at |
|---|---|---|
| `V9.1` | the one-sided spacing ceiling is withdrawn as an acceptance criterion and demoted to a recommendation, so C12's band is not intersected with it | line 250 |
| `V9.1b` | both edges of the band are computed on the actual matrix, with the lower edge evaluated numerically at `alpha` above zero, so no closed form is treated as authority for the band | line 254 |
| `V9.1c` | the lossless closed form does not survive the introduction of loss, which is why the numerical evaluation above is required rather than merely cheaper | line 256 |
| `V9.2` | the gamma supplier contract is raised from four items to five, the addition being lineage as a set of source-record identities carrying a derivation class, in place of a free-text provenance string | line 182 |
| `V9.3` | three riders attach to the acceptance budget: `kappa` is frozen before grading with no default, the absolute `1/sigma_min` is reported beside it, and the uncertainty arithmetic is done on the absolute scale with the full covariance | line 220 |
| `V9.4` | a new section 7.1 carries the covariance chain (a) to (g) in the ruling's own lettering, and the report shape goes from five items to seven, so that each link of that chain has a reported output | line 326 |
| `V9.4`, report shape | the emit list grows from five items to seven, and the two new items cite the links they report rather than describing them again | line 314 |
| `V9.5` | the question is answered as a requirement rather than deferred, so what it exposes is a missing supplier and not an open decision, and section 9 records that nothing in the tree supplies it | line 178 |
| self-found, arithmetic | revision 1 asserted a numerical bound that contradicted its own derivation twelve lines above it; the sentence now states what the derivation gives rather than the opposite | line 216 |
| self-found, encoding | one non-ASCII byte pair had corrupted `A_hat+` into a stray accented character in the middle of a formula; the document is now ASCII throughout, with zero em dashes | line 160 |

Three classes of edit are not given rows of their own, because they are consequences rather than corrections and each is visible where it lands: the citation repairs that follow from the new subsection 7.1, applied in section 1's emit list, and the code-name changes in section 8 that follow from `V9.2`, where the provenance code is renamed for what it actually tests, a label and a derivation class rather than a string, and the circularity check is split into a lineage-set test and an overlap test, and the vocabulary repairs where a provenance string was still named as a requirement rather than as something to refuse, applied in sections 1, 2 and 9. Section 11's table is rewritten in the same way, from a list of decisions requested into a list of rulings received.

A check script accompanies this revision and reports, in order: that the document is pure ASCII and carries no em dash; that the section headings are intact and in order; that every row of section 11's table agrees with the rulings recorded in `docs/design/te_rulings_v9.md`; that no surviving sentence asks for the docstring's `eighth of a guide wavelength` to be corrected, since `V9.1` rules that figure correct; that the scalar form of the gamma term appears only where it is being rejected and never as the reported form; that no surviving sentence makes a free-text provenance string the test of independence; that section 8 carries exactly nine code rows, that the two codes section 4 cites by name are among them, and that no code name still uses the provenance vocabulary `V9.2` retired; and that every line number above lands on the anchor it names.
