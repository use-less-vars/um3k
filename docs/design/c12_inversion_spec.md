# C12 - forward/backward separation on an admitted two-plane record: specification

Scope: the second gate the ruling demands. A contract on a supplied beta and a
caller-declared data covariance; not an acquisition gate, not a beta estimator, and not a
validation of physical accuracy.

C12 is the WORKSTREAM, not a single module. It comprises the labelled MODEL/SYNTHETIC beta supply (`emfit/gamma_supply.py`, frozen spec `docs/design/c12_beta_supplier_spec.md`) and this gate (`emfit/c12_inversion.py`, this note). The two parts are told apart by their vocabularies, never by the label: no supplier code carries a `C12_` prefix (they are `GAMMA_*` or `SUPPLIER_*`, `emfit/gamma_supply.py:103-128`) and every code of this gate does. In particular the supplier's sentence 'the whole refusal vocabulary of C12' and 'no twelfth code exists' (`emfit/gamma_supply.py:114-115`) is a statement about its own eleven codes, not about this gate's seven (section 8).

## 1. Context: what C11 hands over

C11 admits or refuses a two-plane record and inverts nothing. Its module docstring calls it "an admittance contract on a record, not an inversion.  Nothing in this module forms a characteristic impedance, a reflection coefficient, a forward/backward split, or an estimate of a propagation constant" (`emfit/two_plane_acquisition.py:1-5`), and `docs/design/c11_two_plane_acquisition_spec.md:13` says "It performs no inversion - no `Z0`, no reflection coefficient, no forward/backward split, no estimate of `alpha` or `beta` from the data."

The record hands over three things and only three. `planes`, ordered: "exactly two, in the order near, far" (`emfit/two_plane_acquisition.py:133`, `c11_two_plane_acquisition_spec.md:51`). `trace`, complex `(2, sample_count)`: "row `k` is plane `k`" (`emfit/two_plane_acquisition.py:134`, `:52`). The separation, from `derived_separation_m(planes)` (`emfit/two_plane_acquisition.py:208-214`): "A separately declared ``separation_m`` on the record is a cross-check and never an override" (`:211-212`).

Beta and its covariance come from the supplier, never from here: it returns "a frozen, validated bundle of the propagation constant ``beta``, the product ``G = i beta d`` in the interleaved real layout of the C12 contract, and the DECLARED model covariance of that product" (`emfit/gamma_supply.py:5-7`), under `alpha(f) := 0` by constraint (`:27-28`), with a frozen eleven-code vocabulary (`:59-62`, `:103-128`; "no twelfth code exists", `:114-115`) and no gate of its own (`:13-14`).

C12 is that second gate: "A two-plane acquisition gate does not by itself qualify a reflection estimator. If forward/backward separation is the intended route to Gamma, a second, separate gate must qualify that separation" (`docs/design/te_rulings_v7b.md:37-38`, quoted at `c11_two_plane_acquisition_spec.md:19`).

## 2. Conventions (frozen)

Time factor `exp(+j omega t)`; forward, along `+z`, is `exp(-j beta z)` with `beta > 0`. That is the tree's convention: "propagation along ``z`` as ``exp(-j beta z)``, and the ansatz E = e_t(x, y) exp(-j beta z)" (`emfit/mode2d.py:12-15`), matched by `travelling_waves` (`emfit/ports.py:688-696`) and by `fit_beta`, where "Only positive ``beta`` is ever searched, so the returned value is unambiguously the forward wave" (`emfit/ports.py:879-881`).

Plane 1 is the NEAR plane and is THE reference plane for `A+` and `A-`; plane 2 lies `d` further, `d > 0`, `d = derived_separation_m(planes)`, never a declared separation field. The answer is the pair `(A+, A-)` at plane 1, and `Gamma = A- / A+` is the reflection coefficient AT PLANE 1 only. The reference plane is named in the output object, so it cannot be moved silently.

## 3. A contract, not a third copy of the 2x2 (frozen)

The 2x2 exists twice: `emfit/ports.py:681` `travelling_waves` and `emfit/modalport.py:335` `ModalPort.forward_backward`. C12 adds no third copy; it calls `ports.travelling_waves(v1, v2, d, beta)`, chosen because that function is the free statement of exactly this system (`ports.py:688-696`) and because it carries a degeneracy guard: `ValueError` "[w]hen ``sin(beta d)`` vanishes to within a relative ``1e-12``" (`ports.py:701-703`). `forward_backward` is not reused: it is a method on a modal port, it locates its plane internally at `xp = getattr(cc.grid, axis)[index]` (`modalport.py:347`), and its only degeneracy check is `d1 == d2` (`:350-353`).

What C12 contributes is the CONTRACT around that call: a conditioning refusal at a declared amplification bound (section 4). Two guards therefore exist. The weaker one lives in `ports.py` at relative `1e-12` and is not this gate's requirement; C12's bound fires first, at a declared amplification of 1.0e3, and is never to be confused with it.

## 4. Conditioning, with the arithmetic shown (frozen)

With `x = beta d`, the map from `(A+, A-)` to `(v1, v2)` is `M = [[1, 1], [exp(-j x), exp(+j x)]]`, `det M = 2j sin x`. Both columns have norm `sqrt(2)`; their inner product has modulus `2|cos x|`; so `M^H M = [[2, 1 + exp(2jx)], [1 + exp(-2jx), 2]]`, whose eigenvalues are `2(1 - |cos x|)` and `2(1 + |cos x|)`, hence

    cond2(M) = sqrt((1 + |cos x|) / (1 - |cos x|)).

Identity with the tree's number, not a new convention: `(1 + |cos x|) / (1 - |cos x|)` is `cot^2(x/2)` when `cos x >= 0` and `tan^2(x/2)` when `cos x < 0`, so `cond2 = max(|tan(x/2)|, |cot(x/2)|)` exactly, which is the `kappa` the C11 spec already quotes (`c11_two_plane_acquisition_spec.md`, the 6.6 self-check: unity at `x = pi/2`, `6.3138` at `0.1 pi`). This note derives the same function; it introduces no second conditioning number.

Frozen consequences: best conditioning `cond2 = 1` at `x = pi/2`; blow-up as `x` approaches any multiple of `pi`; periodicity in `x` with period `pi`; dependence on `beta d mod pi` only, never on frequency separately; and a relative perturbation of the data amplified by at most `cond2` into the relative perturbation of `(A+, A-)`.

`COND_MAX = 1.0e3` is DECLARED, NOT DERIVED; exceeding it raises `C12_CONDITIONING_ABOVE_BOUND`. What the number means: `cond2 = 1e3` gives `|cos x| = (1e6 - 1)/(1e6 + 1)`, so `1 - |cos x| = 2e-6`, and since `1 - |cos x| = x^2/2` near the multiple, `|sin x| = sqrt(4e-6) = 2e-3`. The gate refuses when the split's denominator is that small.

The house spacing rule `suggest_probe_spacing(beta_max, fraction=0.25)` (`emfit/ports.py:1267-1271`) puts `x = 0.25 * pi` = `pi/4`, where the formula gives `cond2 = sqrt(2.7071/0.2929) = 2.414`. That `0.25 * pi` requirement is fenced to C12 by the C11 spec ("is therefore **C12's business** ... this paragraph is the fence between them", `c11_two_plane_acquisition_spec.md:149`), so C12 inherits it deliberately; the same formula reproduces the quoted factor of 6.3138 at `x = 0.1 pi` (`:151-152`, which prints `|cot| = 6.3138`).

## 5. Uncertainty: two contributions, kept separate (frozen)

All covariance arithmetic is in REAL INTERLEAVED layout. Complex covariance is not used and must not be: it needs a pseudo-covariance to be a complete second-order description, and getting that silently wrong is easy.

Layout. Unknown `A = (Re A+, Im A+, Re A-, Im A-)`; data `v = (Re v1, Im v1, Re v2, Im v2)`; `M` rewritten in the same layout as a real 4x4, so `A = M^-1 v` and `J = M^-1`.

(1) Data. The caller declares the 4x4 real covariance of `v`; absent, C12 raises `C12_NO_DATA_UNCERTAINTY`. Then `cov_A_data = J cov_v J^T`.

(2) Supplied beta. The supplier declares a `(2n, 2n)` covariance over `(Re G, Im G)` interleaved per bin (`emfit/gamma_supply.py:34-35`), so a per-frequency split takes one 2x2 block. With `x = Im G` and, from differentiating `M A = v`, `dA/dx = -M^-1 (dM/dx) A` where `dM/dx = [[0, 0], [-j exp(-j x), +j exp(+j x)]]` in real form, the 4x2 real sensitivity is `S = [0 | ds]`, `ds = dA/dx`, and `cov_A_beta = S cov_G_bin S^T`.

The first column of `S` is EXACTLY zero, because `G` enters `M` only through `x = Im G`; that zero is COMPUTED by the matrix product, never skipped. The covariance contract is exercised, not assumed, and an implementer must not "optimise away" the zero column.

Which `d`, and why a mismatch is reported rather than resolved. Two distances appear and they are not interchangeable. The split's `x = beta d` uses the RECORD's `d = derived_separation_m(planes)` (section 2). The supplier's product uses its own `d_m`, 'the thickness the product is taken over' (`emfit/gamma_supply.py:578`), so `Im G = beta d_m` and `var(beta) = var(Im G) / d_m^2`. Transporting the declared covariance into `(A+, A-)` therefore carries the factor `(d / d_m)^2`: `cov_A_beta = (dA/dx) (d / d_m)^2 var(Im G) (dA/dx)^T`. A disagreement between the two distances is NOT reconciled, NOT refused and NOT silently set to one; it is reported, as `separation_m`, `supplier_d_m` and `separation_ratio = d / d_m`, all three on the output object.

Cross-bin terms. The supplier declares correlated bins (`gamma_supply.py:155-157`) from an error model that is "an OU kernel in frequency" (`:167-169`). A per-frequency split uses one bin at a time, so cross-bin correlations are IRRELEVANT to a per-bin estimate and C12 does not pretend to use them; they matter only to something that combines bins later.

Ratio. `Gamma = A- / A+` at plane 1, with a delta-method 2x2 real covariance. When `|A+| <= 3 sigma(|A+|)`, C12 raises `C12_RATIO_NOT_RESOLVABLE`; the 3 is a DECLARED convention, not derived. The reference plane and the resolvability floor both travel with the output object.

## 6. The residual rule: a prohibition

> The two-plane system is square: two complex observations, two complex unknowns, and the fit is exact up to round-off. The algebraic residual of that fit is NOT a validation measurement and must NEVER be reported as one. Noise, a wrong beta and a wrong physical model are all absorbed into the amplitudes; a near-zero residual says nothing whatever about physical correctness.

Frozen consequences:

- the quantity may exist only under the name `roundoff_residual_rel`, documented as bounded by roughly `cond2 * eps` by construction, carrying no correctness information;
- no function may return a validation verdict derived from two planes;
- the output object carries `validation_status = "NOT_ASSESSED_NO_INDEPENDENT_OBSERVATION"`, the only value it may ever take for a two-plane input;
- a caller asking for a validation verdict from two-plane data gets `C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION`;
- the only authorised independent check is a THIRD observation plane used solely for prediction, never for estimation: `v(zeta) = A+ exp(-j beta zeta) + A- exp(+j beta zeta)`;
- a third plane coincident with either estimation plane gets `C12_THIRD_PLANE_NOT_INDEPENDENT`; a third plane used to ESTIMATE would be a different, deferred capability. At this gate the intended use is prediction only.

## 7. Alpha and losslessness, in words (frozen)

The supplier assumes `alpha(f) = 0` as a MODEL CONSTRAINT (`emfit/gamma_supply.py:27-28`, `:689-695`); that is not the claim that losslessness has been physically validated. Two output fields are frozen: `alpha_treatment = "CONSTRAINED_ZERO_BY_MODEL"` and `losslessness_physically_validated = False`, constant on every object and never settable. Naming trap: the supplier field `lossy_claimed = False` (`gamma_supply.py:593-594`) means "no lossy claim is made", NOT "losslessness demonstrated". C12 never returns an attenuation constant; there is nothing in it to return.

## 8. Refusal vocabulary (frozen: exactly seven, in this order)

- `C12_CONDITIONING_ABOVE_BOUND` - `cond2(M)` exceeds `COND_MAX` at a requested bin.
- `C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ` - a requested frequency lies outside the supplier's half-open band `[f_lo, f_hi)`.
- `C12_DATA_SHAPE_MISMATCH` - `trace` is not complex `(2, sample_count)`, or a declared covariance has the wrong shape.
- `C12_NO_DATA_UNCERTAINTY` - no 4x4 real data covariance was declared.
- `C12_RATIO_NOT_RESOLVABLE` - `|A+| <= 3 sigma(|A+|)`.
- `C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION` - a validation verdict was requested from two-plane data.
- `C12_THIRD_PLANE_NOT_INDEPENDENT` - the third plane coincides with an estimation plane.

`GammaSupplyRefused` propagates unchanged from the supplier: no supplier code is duplicated here and none is wrapped. No eighth code exists without amending this note.

## 9. Completion tests

Arms live in `tests/test_c12_inversion.py`; each arm name contains its key as a substring, so the command selects exactly that arm.

- **cond** (`pytest -k cond`) - `test_conditioning_refusal_at_declared_bound`: a bin whose `cond2` exceeds `1.0e3` raises `C12_CONDITIONING_ABOVE_BOUND`; breaks if the bound is moved or the check dropped.
- **amplification** (`pytest -k amplification`) - `test_data_amplification_bounded_by_declared_bound`: an injected relative data perturbation reaches `(A+, A-)` amplified by no more than `cond2`; breaks if `J` is used in the wrong layout.
- **alpha** (`pytest -k alpha`) - `test_alpha_treatment_is_constrained_zero`: `alpha_treatment` is `"CONSTRAINED_ZERO_BY_MODEL"` on every object; breaks if the field becomes settable.
- **lossless_validated** (`pytest -k lossless_validated`) - `test_lossless_validated_is_false_and_frozen`: `losslessness_physically_validated is False` and is not an init argument; breaks if it is wired to `lossy_claimed`.
- **residual_blind** (`pytest -k residual_blind`) - `test_residual_blind_to_corrupted_beta`: a badly wrong beta still leaves `roundoff_residual_rel` at round-off while the third-plane prediction error grows; breaks if the residual is computed as a physical misfit.
- **third_plane** (`pytest -k third_plane`) - `test_third_plane_prediction_only`: a third plane enters only as a prediction, and a coincident plane raises `C12_THIRD_PLANE_NOT_INDEPENDENT`; breaks if the third plane is fed into the estimation solve.
- **ratio_floor** (`pytest -k ratio_floor`) - `test_ratio_floor_refusal`: `|A+| <= 3 sigma(|A+|)` raises `C12_RATIO_NOT_RESOLVABLE` rather than returning a large `Gamma`; breaks if the floor is applied to `|A-|` or silently widened.
- **band** (`pytest -k band`) - `test_supply_band_refusal`: a frequency outside `[f_lo, f_hi)` raises `C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ`; breaks if `f_hi` is treated as inside the band.
- **separation** (`pytest -k separation`) - `test_separation_fields_are_both_reported`: with `d_m != d`, the output reports `separation_m`, `supplier_d_m` and `separation_ratio`, and `cov_A_beta` scales with `(d / d_m)^2`; breaks if either distance is dropped or the ratio is silently forced to 1.
- **interleave** (`pytest -k interleave`) - `test_interleaved_real_layout_round_trip`: the 4x4 real form maps `v` to `(A+, A-)` as the complex split does, and `S`'s first column is computed rather than skipped; breaks if complex covariance is introduced.
- **codes** (`pytest -k codes`) - `test_refusal_codes_frozen`: exactly the seven codes above, in order, and `GammaSupplyRefused` propagates unchanged; breaks if an eighth code is added.

Acceptance rule: every command above must select at least one arm and pass, and each arm must be capable of failing - the perturbation named in its entry must break it. An arm that cannot fail is not evidence.

## 10. The experiment that must come immediately after this note

A unit test proves the software does what this note says; it does not show the split is physically accurate. That takes an independent-truth experiment outside the unit tests: the analytic PEC rectangular-guide propagation constant `beta = sqrt(k0^2 - (m pi/a)^2 - (n pi/b)^2)` as truth; a `mode2d` convergence ladder (`solve_modes`, `emfit/mode2d.py:1034-1043`, over the mesh and PEC-edge machinery at `emfit/mode2d.py:388-406` and `:573-591`) showing the supplied beta converging to that truth; a synthetic split against known `(A+, A-)`; a noise-amplification check against `cond2`; and the residual-blindness demonstration - corrupt beta and add noise, and `roundoff_residual_rel` stays at round-off while the third-plane prediction error grows. This is where the component can FAIL, and the unit tests alone do not establish physical accuracy.

## Adjudications (frozen with this note)

1. The label C12 names a workstream, not one artifact. Resolved by the paragraph above section 1 and by the code prefixes: no supplier code begins `C12_`, every code of this gate does, and the supplier's 'no twelfth code exists' constrains its own eleven-code vocabulary only.
2. Which `d` governs when the supplier's `d_m` and `derived_separation_m(planes)` disagree. Resolved in section 5: the record's `d` governs the split, `d_m` governs only the covariance transport, the factor `(d / d_m)^2` is carried explicitly, and both distances plus their ratio are reported. Nothing is overridden and nothing is refused, because the two distances play different roles.
3. The conditioning number is the tree's `kappa`, derived here independently and identical to it (section 4). No second convention exists.
