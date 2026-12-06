# C12 declared systematics: derivation roadmap

Status: all three scalars are DECLARED, none is derived (docs/design/c12_beta_supplier_spec.md
section 4). This page records, for each, what would derive it, to what accuracy that
derivation is worth declaring, and what must exist before it can be attempted. No value here
is measured and none is a claim about a structure.

The three enter the declared covariance as (with `u_k = beta_k d`)

    Cov(x[2i+1], x[2j+1]) = u_i u_j [ s_d^2 + s_c^2 + s_r^2 exp(-|f_i-f_j|/L) ]

| scalar | constant | declared | term | rank | derived by | stage |
|:--|:--|:--|:--|:--|:--|:--|
| `s_d` thickness / propagation length | `SIGMA_D_REL` | 1.0e-3 | `s_d^2 u u^T` | 1 (fully correlated) | measured separation with an uncertainty | first physical acquisition |
| `s_r` reference-plane placement / discretisation | `SIGMA_REL_DISC` | 1.0e-4 | `s_r^2 rho(f_i,f_j) u_i u_j` | full (OU kernel) | element-size convergence sweep + remount repeatability | mesh half: now (software only) |
| `s_c` class / connector reproducibility | `SIGMA_REL_CLASS` | 1.0e-2 | `s_c^2 u u^T` | 1 (fully correlated) | model-vs-reference comparison + connector repeatability | last; after a reference below the target exists |

### (a) `s_d` — thickness / propagation length

Physical effect: the observable is a phase `beta d`, so a relative error in the propagation
length is a relative error in the phase, identical on every bin — one common factor, which is
why it is a rank-1 outer product and never a per-bin diagonal (spec section 4(a)). Derivation:
measure the separation actually spanned by the two estimation planes, with an uncertainty
stated as an uncertainty, against a mechanical reference (micrometre / CMM on the fixture, or
the same length recovered from a short-open-load on the same fixture); the field that must
carry it already exists unused (`emfit/two_plane_acquisition.py:141`,
`separation_uncertainty: LengthUncertainty | None`), so the derivation is that routine filling
it rather than the supplier inventing a number. Accuracy worth declaring: ~1e-3 is bulk
metrology on a millimetre-scale separation and is the level at which a measured `d` is
worth more than the declared guess; below ~1e-4 the figure would be dominated by fixture
thermal expansion and by where the connector's reference plane is defined, not by the
measurement, so 1e-4 is not a target. Stage: first physical acquisition — nothing software-side
can pin it, and today the value is UNKNOWN.

### (b) `s_r` — reference-plane placement / discretisation

Physical effect: the part of the recovered phase that belongs to where the planes were placed
and how the field was resolved there rather than to the structure; it is smooth in frequency,
hence the OU kernel `rho = exp(-|f_i - f_j|/L)` with `L` declared as `0.25*(f_hi-f_lo)` (spec
section 4(b)). Derivation, in two halves: (i) an element-size convergence sweep at one
frequency, halving until the beta spread is below the target — `Mode2D.residual`
(`emfit/mode2d.py:656`) is a normalised eigenpair residual and not an error bound, so it
cannot become `s_r` without that sweep; (ii) remount repeatability, re-identifying plane
positions over repeated mounts and taking the spread of the recovered phase. Accuracy worth
declaring: 1e-4 is defensible for the convergence half because a smooth 2D eigensolve's
discretisation error falls fast under refinement; it is not defensible below ~1e-5, which is
the solver's own tolerance floor, and the placement half will be limited by mechanical
repeatability, not by mesh. Stage: the convergence sweep is software-only and can be run
against the existing `solve_modes` route now; the placement half needs the first physical
fixture. Today both are UNKNOWN and the value is a declaration.

### (c) `s_c` — class / connector reproducibility

Physical effect: the unknown distance between the 2D cross-section model and the structure it
stands in for, plus run-to-run reproducibility of the connector/reference launch — one unknown
fact, fully correlated across the band, rank-1 (spec section 4(c)); it dominates, carrying ~99
percent of the declared variance (`1e-2^2` of `1.005037312740e-02^2`). Derivation: a
model-vs-reference comparison — the same structure through two independent routes (the 2D
eigenvalue route against a second solver or a closed form) and a connector reproducibility
study (repeated mate/demate, or several connectors of one class) giving a per-connection
variance. Accuracy worth declaring: one percent is a judgement and a comparison can defend it
to a factor of about two, not to 1e-4, because the reference carries a systematic at the same
scale — the closed-form reference already drifts with strip width across four widths and one
solver (evidence/strip_width), so it cannot serve as sub-1-percent truth. Stage: last of the
three; it needs a reference that is itself below the target, i.e. after the fixture exists and
after the reference-drift question is settled. Today: UNKNOWN, declared at 1e-2.

### What this implies for C12

Today's declaration is ONE scalar, `S_U = sqrt(1e-3^2 + 1e-2^2 + 1e-4^2) = 1.005037312740e-02`,
and it is rank one: the truth draws a single correlated vector and never the three terms
separately (`experiments/c12_scalars.py`, part 1), so no analysis in C12 can separate them and
none pretends to. Everything C12 has shown is conditional on that single number being right:
the covariance matching (declared `cov_error` against the 4000-draw second moment to the
3.1e-9 finite-difference floor; against per-bin empirical covariance model/emp 1.0094,
principal angle 0.103 deg, `cov95` 0.9539, `chi2_strong` 0.991, 32 of 32 bins in scope) tests
the ERROR PROPAGATION given the declaration and cannot test the magnitude entering it. The
curvature carries a declared `2 s^4 b b^T + 3 s^4 (a c^T + c a^T) + 15 s^6 c c^T` (a, b, c the
per-bin cubic coefficients of `e(u) = a u + b u^2 + c u^3`) and is never
fitted: fitting it would absorb the magnitude question into the model and destroy the
first-order test that is the point. So every C12 error bar is exactly as good as `s_c`, the
one-percent judgement, and the roadmap above is what would make it something else — mesh half
of `s_r` now, `s_d` at first acquisition, `s_c` last. Until then the status stands:
MODEL/SYNTHETIC, no physical validation, no gate pass, and the preregistered coverage band in
`experiments/c12_nonlinear.py` still fails and must stay failing.
