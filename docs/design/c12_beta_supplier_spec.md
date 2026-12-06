# C12 lossless beta supplier: specification

Frozen: 2026-12-05
Supersedes the implied general lossy gamma supplier: yes

## 1. Status and scope

Authorised: this specification. Once frozen, a software-only implementation of a lossless
MODEL/SYNTHETIC beta supplier for C12, with its own tests.
Not authorised: any lossy extension, any non-zero alpha, any physical acquisition, any C12
gate pass, or any reading of a supplied beta as measured propagation data. The supplier
carries all five items of the admission bar (docs/handover/te_review_v9_request.md:207-211)
and its label is MODEL/SYNTHETIC. The gamma supplier route remains OPEN AND BLOCKING for
any physical reading (docs/design/te_rulings_v10.md:220): this document narrows the route,
it does not discharge it.

## 2. The model

The constraint is alpha(f) := 0 for every f in the declared band. Then

    gamma(f) = alpha(f) + i beta(f) = i beta(f)
    g(f)     = gamma(f)           = i beta(f)
    G(f)     = g(f) d             = i beta(f) d

so for each bin k, with u_k := beta_k d,

    Re G_k = 0    (identically, by the constraint, not by measurement)
    Im G_k = u_k

Re G is zero BY THE CONSTRAINT. Every number in this supply is therefore the conditional
statement "no attenuation in the section", and the object must carry
`lossless_claimed: bool = False` so nothing downstream can read a measured attenuation out
of it; any non-zero alpha, or `lossy_claimed` True, is refused (section 6). Code that reads
Re G reads a constant zero, and the accessor docstring must say so in those words. Layout
is interleaved: x is the stacked real vector of length 2 n_freq with x[2k] = Re G_k = 0 and
x[2k+1] = Im G_k = u_k; `cov_product_G` is its covariance under the declared model, shape
(2 n_freq, 2 n_freq), dimensionless.

## 3. The beta source and its validity band

beta comes from the 2D eigenvalue route: `solve_modes(mesh, k0_from_freq(f_k), sigma,
eps_r=..., mu_r=1.0, boundaries=..., k=..., guard=...)` returning a `Mode2D`
(emfit/mode2d.py:1034-1044), with `k0_from_freq` at emfit/mode2d.py:1026; the supplier reads
`Mode2D.beta` and `Mode2D.beta_sq` (emfit/mode2d.py:646-654). Bins where `beta_sq <= 0` are
not supplied: `beta` is `None` at and below cutoff (emfit/mode2d.py:646-653).

The band is the half-open interval `[f_lo, f_hi)` declared by the caller, with `n_freq`
uniform bins inside it, and may be claimed only while all of these hold:

1. One tracked mode. A single mode is followed across every bin by mode index and curve
   continuity, with no crossing and no new candidate entering as the tracked one.
2. Residual tolerance. `Mode2D.residual` (emfit/mode2d.py:656, field at :728) is at most
   `1e-8` on every bin, and `candidate_residuals` (:739) is carried so it can be audited.
3. Band-edge exclusion margin. The outermost bin at each end is excluded, so no supplied bin
   sits within one bin width of `f_lo` or `f_hi`.
4. Real material only. `eps_r` and `mu_r` are real and `mu_r = 1.0`. The pencil is real and
   symmetric, the solve is `eigsh` on a real pencil and never a complex one
   (emfit/mode2d.py:33-35), and every material input is cast to `float`
   (emfit/mode2d.py:416-420), so a complex input would be silently truncated rather than
   refused; the supplier therefore validates reality itself before the call. No complex
   material input is ever passed.
5. A uniform bin grid with `f_hi > f_lo` and at least three supplied bins.

Where the tracked mode is not identifiable the bin is NOT supplied and the supplier refuses
with `SUPPLIER_BAND_EDGE_UNIDENTIFIABLE`: it does not extrapolate, does not interpolate
across a gap, and does not fall back to another candidate.

## 4. The synthetic error model

Notation: `s_d = sigma_d_rel`, `s_c = sigma_class_rel`, `s_r = sigma_rel_disc`,
`u_k = beta_k d`. The declared covariance is, for all i, j in the supplied bins,

    Cov(x[2i],   x[2j])   = 0
    Cov(x[2i],   x[2j+1]) = 0
    Cov(x[2i+1], x[2j+1]) = u_i u_j [ s_d^2 + s_c^2 + s_r^2 exp(-|f_i-f_j| / L) ]
with `s_alpha_rel = 0` by section 2: no alpha term exists and none is invented.

(a) Thickness, `s_d`. One physical dimension, so FULLY CORRELATED across all bins: a rank-1
outer product `s_d^2 u u^T`, never a per-bin diagonal. This is how separation uncertainty
enters: the uncertainty of `d` reaches C12 folded into the product, not declared beside it.
`emfit/two_plane_acquisition.py:141` carries a `separation_uncertainty: LengthUncertainty
| None` field no current routine consumes; this supplier MAY adopt it when supplied, but must
then declare lineage accordingly, since an adopted measured dimension is not an analytic
model input. Default: not read.

(b) Discretisation, `s_r`. A smooth systematic in frequency, with the explicit OU kernel
`rho(f_i, f_j) = exp(-|f_i - f_j| / L)`, entering as `s_r^2 rho(f_i, f_j) u_i u_j`. That
kernel is PSD (it is the covariance of an OU process), so this term adds no PSD burden and
requires no projection.

(c) Model class, `s_c`. The unknown distance between the 2D cross-section model and the
structure it stands in for. ONE number, fully correlated across the band, a rank-1 outer
product `s_c^2 u u^T`, because it is a single unknown fact, not per-bin noise. It is the
dominant term in practice and it is DECLARED, NOT DERIVED.

The assembled `cov_product_G` is block structured: the Im-Im block is the bracket above, the
Re-Re block is exactly zero, and the Re-Im cross blocks are exactly zero. The alpha-beta
correlation is exactly zero BY THE LOSSLESS CONSTRAINT; that is the explicit
zero-correlation assumption the ruling requires to be declared, not assumed.

PSD argument: a sum of PSD kernels. The two rank-1 terms are PSD by construction; the
discretisation term is a Schur (Hadamard) product of a PSD kernel matrix with the PSD rank-1
matrix `u u^T`, and a Schur product of PSD matrices is PSD; the 2n embedding puts the Im-Im
block in place with zeros elsewhere, preserving PSD. No eigenvalue projection, clipping or
repair step is needed, and none is permitted.
Every value below is DECLARED: none has a derivation in the tree.

    term   value                basis                  completion test
    s_d    1.0e-3               declared, not derived measured thickness + uncertainty
    s_r    1.0e-4               declared, not derived mesh convergence sweep
    s_c    1.0e-2               declared, not derived model-vs-reference comparison
    L      0.25*(f_hi - f_lo)   declared, not derived error-vs-frequency structure

`Mode2D.residual` (emfit/mode2d.py:656) is a normalised eigenpair residual, not an error bound,
so it cannot become `s_r` without the convergence study: sweep element size at one frequency
and halve it until the beta spread is below `s_r`. `s_c` is one percent as a judgement, not a
computation. `L` assumes the smooth error varies on the band scale.

Form declarations, chosen because they are accurate rather than convenient:
    product_form         = DIAGONAL_PRODUCT
    freq_bin_correlation = CORRELATED_BINS

`DIAGONAL_PRODUCT` because the within-frequency 2 by 2 block is exactly diagonal, the special
case in `(alpha d, beta d)` that the contract requires to be declared as one
(docs/handover/te_review_v9_request.md:209). `CORRELATED_BINS` because the two rank-1 terms
make every cross-frequency entry non-zero, so `INDEPENDENT_BINS` would be false.

## 5. Lineage, independence and the label

`derivation_class` is `ANALYTIC_MODEL`. The lineage set is EMPTY, which is admissible for
that class and is not an absence: an empty set does not raise `GAMMA_HAS_NO_LINEAGE`, it
intersects nothing, and independence rests on the class and not on the set
(docs/handover/te_review_v9_request.md:272).

`independence_basis` is `RECORD_IDS_DISJOINT_ONLY`, which authorises NO combined figure. This
supplier declines to claim `SHARED_CHANNELS_DECLARED_DISJOINT`: the five channels
(CALIBRATION, CLOCK_OR_REFERENCE, MODEL_CLASS, GENERATOR, UPSTREAM_RECORD) have not been
checked against anything, and claiming they are disjoint would be a false statement about an
unchecked quantity.

A record identity is `rec-` plus the first 32 hex characters of the SHA-256 of a canonical
serialisation of the six C11 admission fields (docs/handover/te_review_v9_request.md:274). The
overlap refusal `GAMMA_LINEAGE_OVERLAPS_RECORD`
(docs/handover/te_review_v9_request.md:484) is still implemented and tested even though an
empty set can never trigger it, so a future non-empty set meets a check shown to fail on one.

The label is MODEL/SYNTHETIC, admissible for software-only development and qualification and
never as a measured input (docs/handover/te_review_v9_request.md:211).

## 6. Refusal codes

| code | condition |
|:--|:--|
| `GAMMA_HAS_NO_UNCERTAINTY` | `cov_product_G` is `None` at the point of consumption |
| `GAMMA_HAS_NO_LINEAGE` | the lineage field is absent, as distinct from present and empty |
| `GAMMA_LINEAGE_OVERLAPS_RECORD` | the lineage set intersects `{record_identity}` |
| `LOSSY_CASE_NOT_AUTHORISED` | any alpha entry non-zero, or `lossy_claimed` is True |
| `GAMMA_COV_SHAPE_MISMATCH` | shape is not `(2 n_freq, 2 n_freq)`, or `n_freq` differs |
| `GAMMA_COV_NOT_SYMMETRIC` | asymmetry above `1e-12` relative to the largest entry |
| `GAMMA_COV_NOT_PSD` | smallest eigenvalue below `-1e-12` times the largest |
| `GAMMA_COV_NOT_FINITE` | any entry non-finite, or any diagonal entry negative |
| `GAMMA_BAND_MISMATCH` | requested band not inside the declared band, or not half-open |
| `SUPPLIER_BAND_EDGE_UNIDENTIFIABLE` | tracked mode not identifiable at a band-edge bin |
| `SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC` | label is anything else, `MEASURED` included |

Each code is a check that can fail, with a test built on a well-formed but wrong input.

## 7. What this does not do

No gate passes: this is a specification and a labelled synthetic supply.
It is not measured data: nothing here was acquired from a structure.
It is not physical validation: agreement with it tests software, not the world.
No lossy claim is made or permitted anywhere in the object. The conditional status carries
to whatever consumes it and does not weaken by repetition.

## 8. Completion tests

1. Covariance is symmetric and PSD: `python3 -m pytest tests/test_c12_beta_supplier.py -q -k psd`
2. Re block and Re-Im cross blocks are exactly zero: `-k real_block_zero`
3. A non-zero alpha, or `lossy_claimed=True`, is refused: `-k lossy_refused`
4. A missing covariance is refused at consumption: `-k no_uncertainty`
5. Interleaving holds, `x[2k]=Re`, `x[2k+1]=Im`: `-k interleave`
6. Band edges and the `f_hi` exclusion behave as section 3: `-k band_edges`
7. An unidentifiable band-edge mode refuses instead of extrapolating: `-k edge_refuse`
8. The label cannot be `MEASURED`: `-k label`
9. The overlap refusal fires on a supplied non-empty overlapping set: `-k overlap`
10. An empty lineage set raises no code, an absent field does: `-k lineage`

## 9. Scope with respect to C13

Lossy propagation is DEFERRED TO C13 and is not implemented here: any lossy case, any
lossy-metal case, and any bin whose propagating constant is not positive and real belong to
C13, which will arrive by an independent alpha route with its own gate structure, and nothing
in this document pre-authorises it or supplies it in part. C12's supplier is not the vehicle
and does not degrade gracefully into one — it refuses such bins rather than inventing a
propagation constant for them (`SUPPLIER_BAND_EDGE_UNIDENTIFIABLE`, emfit/gamma_supply.py:298-310,
raised whenever a supplied `beta` is at or below zero), so a lossy structure's C12 numbers are
not a weaker answer but no answer. The uncertainty fix this document carries is likewise JOINT
and not additive: the beta-driven and amplitude-driven errors enter through ONE rank-1
error-slope vector `a = J_beta (beta s) + J_A (S c)`, which carries the amplitude-beta
cross-covariance exactly, with `cov_error = a a^T + J_A cov_a_data J_A^T`. Beta's variance is
NOT added as a separate term and a separate `cov_a_beta` must NOT be added beside it: the
cross-covariance is already inside the rank-1 outer product, because one scalar perturbs the
truth's beta and the recovered amplitudes together, so an added cross term double counts it.

