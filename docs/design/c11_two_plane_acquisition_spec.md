# C11 - synchronised two-plane single-field acquisition: specification

| field | value |
|---|---|
| status | **NOT PASSED**. **BUILT** and independently audited; the conformance corrections are at `:219` and the module and test file named below exist. This row read "**NOT PASSED**, **NOT BUILT** - no module, no test file, no admitted record" until it was corrected in place, because a status line that contradicts the tree misleads the next audit; the correction is recorded in `docs/handover/status_defect_register.md`. Still no admitted record, so still **NOT PASSED** |
| authorising ruling | `docs/design/te_rulings_v8.md:52` "Choose **(i), build C11**."; `:72` "Build and specify the two-plane synchronized single-field acquisition path against the six R6 requirements. Provide its independent software-test evidence." |
| what the ruling withholds | `docs/design/te_rulings_v8.md:74` "does **not** authorise a physical acquisition campaign or establish that C11 has passed"; `:58` same; green tests do not pass the gate (`:72`) |
| authoritative requirements | `docs/design/te_rulings_v7b.md:8` (R6 heading) through `:22` (the sixth bullet), **and** the binding constraints at `:23-40`. The requirement list does not end at `:22`: `:23-34` forbids conflating the three architectures A/B/C, `:35-36` states B and C are not the same capability, `:37-38` requires a *second* gate for separation, `:39-40` requires the relation to `emfit/ports.py:681` |
| dependent, not authorised | C12 (`docs/design/te_rulings_v8.md:56`, `:74`; `docs/analysis/v7b_architecture_decision.md:250`) |
| module | `emfit/two_plane_acquisition.py` (written, 631 lines; corrected from "not written", see `docs/handover/status_defect_register.md`) |
| tests | `tests/test_c11_two_plane_acquisition.py` (written, 1111 lines, 53 arms; corrected from "not written", see `docs/handover/status_defect_register.md`) |

**Scope boundary, in three sentences.** C11 is an admittance contract on a record: it admits or refuses a synchronised two-plane single-field record against the six R6 bullets and reports the declared properties of an admitted record. It performs no inversion - no `Z0`, no reflection coefficient, no forward/backward split, no estimate of `alpha` or `beta` from the data. Everything it reports is either read off the record's declarations or computed from supplied inputs whose provenance is itself declared (`docs/analysis/v7b_architecture_decision.md:249`, `:253-254`).

## What C11 is not

1. **It forms no `Z0` and no Gamma.** The C11 row says so directly: "nothing already frozen" is a dependency, and "no `Z0`, no Gamma is formed" is the exclusion (`docs/analysis/v7b_architecture_decision.md:249`). C11 does not inherit C2's `Z0`-definition question, because "a two-plane acquisition forms no `Z0` at all, so the definition spread has no entry point there" (`:253-254`).
2. **It does not estimate `alpha` or `beta` from the record.** That is C6 (`emfit/independent_alpha.py:1`). C11 may **accept** a *supplied* `beta` model, carrying declared provenance, for the bullet-6 band computation. **Supplied is not derived**: C11 is entitled to use a declared model and to refuse one whose provenance is blank (`BETA_MODEL_HAS_NO_PROVENANCE`), but it never fits, extracts, or infers a propagation constant from the trace. The two-plane record is *evidence of geometry and synchronisation*, not a propagation measurement.
3. **It does not split forward from backward.** `A+/A-` separation is C12 (`docs/analysis/v7b_architecture_decision.md:250`). "A two-plane acquisition gate does not by itself qualify a reflection estimator. If forward/backward separation is the intended route to Gamma, a second, separate gate must qualify that separation" (`docs/design/te_rulings_v7b.md:37-38`).
4. **It does not discharge C1.** "C11 does not discharge C1. C1 keeps its meaning: paired V/I or E/H at one plane (R6)" (`docs/analysis/v7b_architecture_decision.md:258`). C1's meaning is fixed at `docs/design/te_rulings_v7b.md:13-14` and is unchanged by anything C11 admits.
5. **It does not discharge C7.** "C7 remains unpassed" (`docs/design/te_rulings_v8.md:48`, `:70`); the uncertainty supplier C7 needs is outstanding and is scheduled into measurement qualification, not into C11 (`:70`, `:89`).

## The module and its test file

Every capability gate in this tree is one module whose docstring opens `Gate Cn -- <what it decides>`, verified at line 1 of each existing module:

| gate | module | header line | quoted opening |
|---|---|---|---|
| C1 | `emfit/pulse_probe_pairing.py` | `:1` | "Gate C1 -- synchronised V and I at one station plane, and the ratio that forms Gamma." |
| C5 | `emfit/settle.py` | `:1` | "Gate C5 -- the settle / record-length criterion, measured and not assumed." |
| C6 | `emfit/independent_alpha.py` | `:1` | "Gate C6 -- propagation constant qualified by routes independent of the referral." |
| C7 | `emfit/terminated_source.py` | `:1` | "Gate C7 -- an opt-in terminated-port source whose shift is bounded before the run." |
| C8 | `emfit/source_reflection.py` | `:1` | "Gate C8 -- the source reflection at the port plane, measured and not inferred." |

C11 follows it: module `emfit/two_plane_acquisition.py`, header docstring opening

    Gate C11 -- an admitted two-plane record, and the declared properties it must carry.

The tests are `tests/test_c11_two_plane_acquisition.py`. **`tests/test_c11_*.py` does not exist** - `ls tests/test_c11_*` returns "No such file or directory" (0 matches), against 133 `test_*.py` files in `tests/`. The naming convention C11 must join is `test_c1_pulse_probe_pairing.py`, `test_c3_synthetic_gamma.py`, `test_c5_settle_window.py`, `test_c6_independent_beta_alpha.py`, `test_c7_c8_source_reflection.py`.

## The declared data model

| type | field | units | R6 bullet | notes |
|---|---|---|---|---|
| `Plane` | `label` | - | 1 | distinguishes the two planes in every refusal detail |
| | `position_m` | m | 1, 5 | position along the propagation coordinate; bullet 5's separation is the difference of the two |
| | `stencil_indices` | grid index | 1, 4 | the explicit stencil locations bullet 4 demands |
| | `stencil_weights` | dimensionless | 4 | must sum to 1; `len` must equal `len(stencil_indices)` |
| | `spatial_step_m` | m | 1, 4 | converts stencil width to metres for bullet 1; the same value on both planes |
| `TwoPlaneRecord` | `component` | - | 2 | one label for the whole record; there is no per-plane component field, so "the same component at both planes" is structural |
| | `planes` | - | 1 | exactly two, in the order near, far |
| | `trace` | component units | 2, 3 | complex array of shape `(2, sample_count)`; row `k` is plane `k` |
| | `time_step_s` | s | 3 | one value - a per-plane step is not representable |
| | `time_origin_s` | s | 3 | one value |
| | `sample_count` | - | 3 | one value - the two rows index the same instants |
| | `skew_s` | s | 3 | residual sample-timing skew between the rows |
| | `skew_bound_s` | s | 3 | declared bound; required when `skew_s != 0` |
| | `skew_corrected` | - | 3 | the recorded trace is the corrected one; required when `skew_s != 0` (amended in, see 6.7) |
| | `separation_m` | m | 5 | DECLARED, and cross-checked against the difference of `position_m`; the reported value is always the derived one |
| | `separation_uncertainty` | - | 5 | a `LengthUncertainty`; `None` is the refusal path |
| `LengthUncertainty` | `width` | m | 5 | strictly positive; zero is not a declaration |
| | `basis` | - | 5 | non-blank prose naming the provenance route; a type proves the claim, not the basis (`docs/design/te_rulings_v8.md:32`) |
| | `units` | - | 5 | fixed to `"m"`; any other string is refused |
| `DistinguishabilityBand` | `f_lo_hz` | Hz | 6 | lower bound from the declared amplification budget |
| | `f_hi_hz` | Hz | 6 | upper bound from `beta(f) * separation = pi` |
| | `beta_model_basis` | - | 6 | provenance of the SUPPLIED `beta` model; never derived here |
| | `amplification_budget` | dimensionless | 6 | declared input for the lower bound; no silent default |
| `TwoPlaneRecordRefused` | `code` | - | all | one of the codes in the table below; follows `BarRefused(SourceReflectionRefused)` at `emfit/source_reflection.py:347` |
| | `detail` | - | all | names the plane, index, or value that triggered it |

**Field note, not an omission.** `separation_m` and `separation_uncertainty` both appear on the record because bullet 5 is a statement about the record, while the *admitted* separation is always recomputed from the two `position_m` values; the declared field exists so that a contradiction is detectable rather than silent. No field is silently added beyond this table; anything else C11 needs is in section 11.

## The six R6 bullets

### 6.1 "two distinct, geometrically defined measurement planes;"

Verbatim at `docs/design/te_rulings_v7b.md:17` (bullet 1 of the six introduced at `:15-16`).

- **Demand.** Exactly two planes, each geometrically defined by (i) a position in metres along the propagation coordinate and (ii) the interpolation stencil that maps it onto the record's spatial grid. A plane with no geometric definition is not a plane.
- **Criterion.** `separation = |position_m[1] - position_m[0]|`; `half_width[k] = 0.5 * (max(stencil_indices[k]) - min(stencil_indices[k])) * spatial_step_m`. Admit iff `separation > half_width[0] + half_width[1]`. Two planes whose stencils overlap are one plane sampled twice.
- **Refusals.** `PLANES_ARE_NOT_DISTINCT`; `PLANE_HAS_NO_GEOMETRIC_DEFINITION`.
- **Label.** CODE - a logical criterion on declared geometry; no measured quantity enters it.
- **Arms.** `test_admit_two_distinct_planes`; `test_refuse_planes_are_not_distinct_overlapping_stencils`; `test_refuse_plane_has_no_geometric_definition_empty_stencil`; `test_refuse_plane_has_no_geometric_definition_nonfinite_position`.

### 6.2 "the same measured field component at both planes;"

Verbatim at `docs/design/te_rulings_v7b.md:18`.

- **Demand.** One component label, identical at both planes; the trace is that one component at two planes. "Single-field" is a **measurement-scope constraint** - one component repeated at two planes - not a vector state and not a scalar approximation.
- **Contrast.** With C1's *paired* quantities at *one* plane - "paired V/I or E/H at one plane" (`docs/design/te_rulings_v7b.md:13-14`); and with a full vector measurement, "All six field components over the full grid" (`docs/RUNBOOK_HOST_SOLVES.md:156`). The concrete instance in this tree is voltage-only: `emfit/ports.py:681` is "two planes, voltage only, needs `beta` supplied" (`docs/analysis/capability_map_v1.md:169`).
- **Criterion.** `component` is a single non-blank string, and `trace.shape[0] == 2`. A record carrying a per-plane component pair, or a third vector axis, is refused.
- **Refusals.** `FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES`; `RECORD_MIXES_FIELD_COMPONENTS`.
- **Label.** CODE.
- **Arms.** `test_admit_single_field_component`; `test_refuse_field_component_differs_between_planes`; `test_refuse_record_mixes_field_components`.

### 6.3 "a common time grid and time origin;"

Verbatim at `docs/design/te_rulings_v7b.md:19`.

- **Demand.** One time axis for both planes: one sample interval, one origin, one length. The two rows index the same instants.
- **A skew is not an annotation.** A residual sample-timing skew between the planes becomes a phase term `omega * delta_t` on any cross-plane ratio: "A skew `delta_t` gives a single phase `phi = omega*delta_t` (on V2)" (`docs/analysis/v7b_architecture_decision.md:555-556`). It cannot be absorbed later, because "a two-plane difference cannot bound a *systematic* error common to both planes" (`:644-645`). The tree already prices a one-sample slip: "a one-sample time-origin slip at 4.39 bars" (`emfit/pulse_probe_pairing.py:67`).
- **Criterion.** `time_step_s`, `time_origin_s` and `sample_count` are single values, not per-plane ones (structural). If `skew_s == 0`, nothing further is required. If `skew_s != 0`, then `skew_bound_s` must be present and finite with `abs(skew_s) <= skew_bound_s`, **and** a correction must be documented - the record must carry the corrected trace, not a claim that a correction is possible.
- **Refusals.** `TIME_GRIDS_DIFFER`; `SKEW_IS_UNDECLARED`; `SKEW_IS_DECLARED_AND_UNCORRECTED`.
- **Label.** CODE.
- **Arms.** `test_admit_common_time_grid`; `test_refuse_time_grids_differ`; `test_refuse_skew_is_undeclared`; `test_refuse_skew_is_declared_and_uncorrected`; `test_admit_declared_skew_within_bound_and_corrected`.

### 6.4 "consistent spatial sampling and documented stencil locations;"

Verbatim at `docs/design/te_rulings_v7b.md:20`.

- **Demand.** Both planes sample the same spatial grid, and each plane's stencil is documented: explicit sample indices and explicit weights, weights summing to one, every index inside the record.
- **Criterion.** `planes[0].spatial_step_m == planes[1].spatial_step_m`; `len(stencil_indices) == len(stencil_weights)` and `len > 0`; `abs(sum(stencil_weights) - 1.0) <= 8 * np.finfo(float).eps`; every index in `range(sample_count)`.
- **Refusals.** `SPATIAL_SAMPLING_INCONSISTENT`; `STENCIL_LOCATIONS_UNDOCUMENTED`; `STENCIL_WEIGHTS_DO_NOT_SUM_TO_ONE`; `STENCIL_OUTSIDE_RECORD`.
- **Label.** CODE. The summation tolerance is ALGEBRA (machine epsilon times a small factor covering the summation order), not a measured quantity, and it is not a tunable: it is stated as an expression, not a bare float.
- **Arms.** `test_admit_documented_stencils`; `test_refuse_spatial_sampling_inconsistent`; `test_refuse_stencil_locations_undocumented`; `test_refuse_stencil_weights_do_not_sum_to_one`; `test_refuse_stencil_outside_record`.

### 6.5 "a known plane separation with its uncertainty;"

Verbatim at `docs/design/te_rulings_v7b.md:21`.

- **Demand 1, derivation.** The separation is derived from the two plane positions (`separation = |position_m[1] - position_m[0]|`). A separately supplied `separation_m` that disagrees with the positions is a **contradiction, not an override**: it is refused, never used to replace the derived value. The comparison is made within the declared uncertainty - `abs(declared - derived) <= separation_uncertainty.width` - not within an arbitrary tolerance, because an arbitrary tolerance would be exactly the role confusion R1 forbids.
- **Demand 2, declaration.** A `LengthUncertainty` with a strictly positive `width` and a non-blank `basis`. Nothing in this tree declares a separation uncertainty today: `docs/analysis/v7b_architecture_decision.md:237-238` and `:649-652` both record that the separation's uncertainty is not declared anywhere, and `emfit/independent_alpha.py:128` supplies `PLANE_SEPARATION_M = 12.0e-3` as a bare constant.
- **Refusals.** `SEPARATION_HAS_NO_UNCERTAINTY`; `SEPARATION_UNCERTAINTY_IS_NOT_DECLARED`; `SEPARATION_UNCERTAINTY_HAS_NO_BASIS`; `SEPARATION_CONTRADICTS_PLANE_POSITIONS`; `BAR_HANDED_TO_C11_IS_A_GAMMA_BAR`; `LENGTH_UNCERTAINTY_UNITS_ARE_NOT_METRES`.
- **Label.** CODE for every refusal; the width in any fixture is MODEL/SYNTHETIC.

#### 6.5.1 An uncertainty is not a tolerance, and a length bar is not a Gamma bar

This is C11's strongest link to the R1 ruling, so it is stated as a requirement, not a preference.

R1 held that "the distinction between an acceptance tolerance and an uncertainty bar is semantic, not numerical. Both can be positive, finite widths in the same units, and no defensible threshold separates them. Encoding the distinction in separate types is the correct fix" (`docs/design/te_rulings_v8.md:30`) - and added the limitation that "a type proves what a value *claims to represent*. It does not prove that the stated basis is true, independent, or defensible" (`:32`). Commit `29fd161` encoded that split as two nominal types (`:86`).

The existing types are pinned to `|Gamma|`: `MAGNITUDE_BAR_UNITS = "|Gamma|"` (`emfit/source_reflection.py:364`), `AcceptanceBar` and `UncertaintyBar` are `NamedTuple`s whose `units` field defaults to it (`:475-506`), and every factory refuses any other unit string (`:467-471`, stations `:509` and `:529`, floor refusal `:541-543`). **That refusal is doing its job, not obstructing C11**: a metre-valued quantity is not a claim about `|Gamma|`, and reusing the type would be the same category error R1 repaired in the other direction.

Two facts force C11 to declare its own type rather than widen an existing one. First, widening `UncertaintyBar` would weaken a type C7 depends on. Second, the units check lives in the **factory, not in the type**: `UncertaintyBar` is a bare `NamedTuple` whose `units` field defaults, and the module says of itself that "a hand-built `UncertaintyBar(1e-6, basis)` never passes through the factory and the floor must still hold" (`emfit/source_reflection.py:499-501`). A hand-built `UncertaintyBar(w, basis, "m")` is therefore constructible and would sail past a check that only asked for a unit string. C11 therefore declares `LengthUncertainty` with `units` fixed to `"m"`, and its door checks **both the nominal type and the unit string**:

- an `UncertaintyBar` or `AcceptanceBar` arrives -> `BAR_HANDED_TO_C11_IS_A_GAMMA_BAR` (by type, before any value is read);
- a `LengthUncertainty` whose `units` is not `"m"` (only reachable by a hand-built or mutated object) -> `LENGTH_UNCERTAINTY_UNITS_ARE_NOT_METRES`.

The round-trip requirement is bidirectional and must include a hand-built bar, not only a factory-built one: C7's factory refuses metres, C11 refuses `|Gamma|` bars, and neither type is accepted by the other's door. Arms: `test_refuse_bar_handed_to_c11_is_a_gamma_bar_factory_built`, `test_refuse_bar_handed_to_c11_is_a_gamma_bar_hand_built`, `test_refuse_length_uncertainty_units_are_not_metres`, `test_round_trip_c7_factory_refuses_metres`, `test_round_trip_c11_refuses_gamma_bars`.

### 6.6 "the frequency band over which the two planes remain distinguishable."

Verbatim at `docs/design/te_rulings_v7b.md:22`.

- **Demand.** The band is **computed** from declared inputs and can never be asserted. It is a conditioning statement, and the tree has already ruled on what sets it.
- **What sets it.** "The band on which the two planes 'remain distinguishable' (R6's sixth bullet) is therefore set by `beta d`, **not by the noise level**: at `0.1 pi` a relative measurement error is multiplied by about 6.3, at `0.5 pi` by 1. (ALGEBRA)" (`docs/analysis/v7b_architecture_decision.md:227-229`). A noise-threshold lower bound would be a weaker criterion than the one the tree already derives, and is therefore **not** used here.
- **Upper bound, resolvability/unambiguity.** The frequency at which `beta(f) * separation` reaches `pi`. Already stated in code: "A wave is resolvable over it while `beta * d < pi`", citing `emfit/ports.py:886-889` and `:1267-1284` (`emfit/independent_alpha.py:123-127`).
- **Lower bound, declared amplification budget.** C11 computes the amplification of a relative measurement error in the cross-plane phase into a relative error in `beta` across frequency, and the lower bound is the frequency at which that amplification first falls within the declared `amplification_budget`. The budget is a declared input and has no default.
- **Three distinct thresholds, never interchanged.** `pi` is C11's resolvability limit. `0.25*pi` is the **splitter's** conditioning requirement - `suggest_probe_spacing` keeps `beta_max * d <= fraction * pi` with `fraction = 0.25` because "`sin(beta d)` degrades near multiples of `pi`" (`emfit/ports.py:1267-1284`) - and is therefore **C12's business**. The amplification budget is C11's lower bound. Inheriting the wrong one would corrupt the C12 specification, and this paragraph is the fence between them.
- **Refusals.** `BAND_NOT_COMPUTABLE`; `BAND_IS_EMPTY`; `BAND_WAS_ASSERTED_NOT_COMPUTED`; `AMPLIFICATION_BUDGET_IS_NOT_DECLARED`; `BETA_MODEL_HAS_NO_PROVENANCE`.
- **Label.** MODEL/SYNTHETIC for the band; ALGEBRA for the amplification expression.
- **Self-check, performed rather than asserted.** With `x = beta * separation`, the architecture report states the conditioning as `kappa = max(|tan(x/2)|, |cot(x/2)|)`, "unity at `x = pi/2` and 6.314 at `0.1pi`" (`docs/analysis/v7b_architecture_decision.md:670-671`). Evaluated: `x = 0.1 pi` -> `|tan| = 0.1584`, `|cot| = 6.3138`, `kappa = 6.3138`; `x = 0.5 pi` -> `1.0000` and `1.0000`, `kappa = 1.0000`; `x = 0.9 pi` -> `6.3138`, matching the table row at `:223`. **Both quoted factors are reproduced**: about 6.3 and 1. The correspondence is exact for `kappa`; that `kappa` *is* the quantity the sentence at `:228` names ("a relative measurement error is multiplied by") is stated at `:227-229` but not derived there, so section 11 carries the question rather than a claim.
- **Arms.** `test_admit_band_is_computed`; `test_band_upper_bound_is_pi_over_beta`; `test_band_lower_bound_moves_with_the_declared_budget`; `test_band_amplification_reproduces_6_3138_and_1`; `test_refuse_band_not_computable`; `test_refuse_band_is_empty`; `test_refuse_band_was_asserted_not_computed`; `test_refuse_amplification_budget_is_not_declared`; `test_refuse_beta_model_has_no_provenance`.

### 6.7 Declarations this specification was amended to carry

Three declarations proved necessary once the checks were made mechanical, and they are recorded here rather than left implicit in the code:

- `TwoPlaneRecord.skew_corrected` (bool, default `False`). `SKEW_IS_DECLARED_AND_UNCORRECTED` cannot be raised without it: a record whose trace has been corrected and a record that merely declares a bound are otherwise the same object. The field states that the recorded trace is the corrected one.
- `beta_model_validity_hz` (an admit input, not a record field). The frequency range over which the supplied `beta` model is asserted. The band is computed only inside it; a band that would need the model outside its declared range is refused with `BAND_NOT_COMPUTABLE` rather than extrapolated.
- `separation_m = None` (the field already exists). `None` means *not supplied*: no cross-check against the derived separation is performed, and the admitted separation is still the derived one. Whether the field should exist at all remains open question Q5.

Neither of the first two adds a physical claim. All three are declarations, and each is refused when blank, non-finite, or absent.

## Refusal codes

| code | bullet | trigger | justification |
|---|---|---|---|
| `PLANE_HAS_NO_GEOMETRIC_DEFINITION` | 1 | non-finite position, empty stencil, or non-positive `spatial_step_m` | "geometrically defined" (`te_rulings_v7b.md:17`) is not satisfied by a name |
| `PLANES_ARE_NOT_DISTINCT` | 1 | overlap of the two stencils in metres | two overlapping stencils are one plane sampled twice |
| `FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES` | 2 | a per-plane component pair is supplied | the record type carries one component, so this is refused at construction (`:18`) |
| `RECORD_MIXES_FIELD_COMPONENTS` | 2 | `trace` first axis is not 2 | a vector axis is a different measurement scope (`RUNBOOK_HOST_SOLVES.md:156`) |
| `TIME_GRIDS_DIFFER` | 3 | per-plane step, origin or length | "a common time grid and time origin" (`:19`) |
| `SKEW_IS_UNDECLARED` | 3 | `skew_s != 0` with no bound, or `abs(skew_s) > skew_bound_s` | an unpriced skew is a phase error (`AD:555-556`) |
| `SKEW_IS_DECLARED_AND_UNCORRECTED` | 3 | bound present, trace not the corrected one | a declared defect that was not removed is still in the data |
| `SPATIAL_SAMPLING_INCONSISTENT` | 4 | the two `spatial_step_m` differ | one record, one grid (`:20`) |
| `STENCIL_LOCATIONS_UNDOCUMENTED` | 4 | empty or mismatched index/weight lists | "documented stencil locations" (`:20`) |
| `STENCIL_WEIGHTS_DO_NOT_SUM_TO_ONE` | 4 | `abs(sum - 1) > 8*eps` | an interpolator that does not conserve a constant is not an interpolator |
| `STENCIL_OUTSIDE_RECORD` | 4 | an index outside `range(sample_count)` | a stencil that reads outside the record reads nothing |
| `SEPARATION_HAS_NO_UNCERTAINTY` | 5 | `separation_uncertainty is None` | mirrors `SOURCE_HAS_NO_UNCERTAINTY` (`te_rulings_v8.md:68`) |
| `SEPARATION_UNCERTAINTY_IS_NOT_DECLARED` | 5 | width zero or negative | zero width is a claim of infinite precision, not a declaration |
| `SEPARATION_UNCERTAINTY_HAS_NO_BASIS` | 5 | blank `basis` | `te_rulings_v8.md:32`: the type does not prove the basis |
| `SEPARATION_CONTRADICTS_PLANE_POSITIONS` | 5 | `abs(declared - derived) > width` | a supplied separation is a cross-check, not an override |
| `BAR_HANDED_TO_C11_IS_A_GAMMA_BAR` | 5 | nominal type is `UncertaintyBar`/`AcceptanceBar` | `|Gamma|` units cannot state a length (`source_reflection.py:364`) |
| `LENGTH_UNCERTAINTY_UNITS_ARE_NOT_METRES` | 5 | `units != "m"` on a `LengthUncertainty` | the unit string is the only field a hand-built bar can corrupt |
| `BAND_NOT_COMPUTABLE` | 6 | a required declared input is absent | a computed band is the bullet (`:22`) |
| `BAND_IS_EMPTY` | 6 | `f_lo_hz >= f_hi_hz` | an empty band names no frequency |
| `BAND_WAS_ASSERTED_NOT_COMPUTED` | 6 | a supplied `DistinguishabilityBand` with no derivation inputs | the difference between reporting and computing |
| `AMPLIFICATION_BUDGET_IS_NOT_DECLARED` | 6 | budget absent | no silent default for a criterion (`AD:227-229`) |
| `BETA_MODEL_HAS_NO_PROVENANCE` | 6 | blank `beta_model_basis` | supplied is not derived (`AD:242-245` discipline) |

## The band is a model, not a property

Under the four-label discipline (`docs/analysis/v7b_architecture_decision.md:11-14`) the band carries **MODEL/SYNTHETIC** and nothing else. It states the frequency interval over which the *declared* propagation model and the *declared* amplification budget say a ratio formed across the declared separation is conditioned. It is not a measured property of the two planes, it is not a property of the apparatus, and it is not a claim that any frequency in it was ever observed.

Consequences, all binding:

- `DistinguishabilityBand` carries no MEASURED variant, and the label is a literal - a caller cannot pass a different one.
- The band must never appear in a report row beside a MEASURED value without its own label; `docs/analysis/v7b_architecture_decision.md:830` shows the correct posture ("no claim that C12 is met").
- Every input to the band is declared: the `beta` model (with provenance), the separation (derived from declared positions), the amplification budget. A band computed from the *record's own* cross-plane ratio would be a different object - a measured ratio dressed as a model - and is therefore not the C11 object. If a future requirement wants that, it needs its own name.
- The two constants in the tree that the band borrows its shape from are themselves declarations, not established physics: `SIGMA_COMPLEX_REL = 1.0e-3` says of itself "declared, and *underived*: the number is **proposed, not derived**" (`emfit/independent_alpha.py:130-142`) and `BAR_COVERAGE = 3.0` is a coverage factor, not a measured spread (`:144-147`). C11 introduces no new constant of that kind: the budget is a caller's declaration.

## Independent software-test evidence

**The independence argument.** The record used in every ADMIT arm is synthesised inside the test from a forward model written inside the test - `trace[1] = trace[0] * exp(-(alpha + 1j*beta) * separation)` - so the test knows the generating truth. The module under test never receives it: the admit call takes only the record and the declared inputs C11 is entitled to (the component label, the two planes, the time declarations, the skew declaration, the `LengthUncertainty`, the supplied `beta` model, the budget). The helper that builds the record returns the record alone; no generator parameter is reachable from it. One arm asserts this by negation: `test_admit_call_has_no_alpha_or_beta_parameter` asserts the admit signature has no `alpha`, no `beta`, no `separation`, no `d` parameter, so the generating truth cannot be smuggled in as a keyword.

**Arms per bullet** are named in 6.1-6.6. Every bullet has at least one ADMIT and at least two REFUSE arms; bullet 5 and bullet 6 have the round-trip and arithmetic arms listed in 6.5.1 and 6.6.

**Structural guards - how, precisely.** These are checks on the module, not sentences about it, and they run as ordinary tests with no skips:

1. `test_structural_public_surface_has_no_inversion_symbol`. `set(emfit.two_plane_acquisition.__all__)` is compared against a literal list frozen in the test. Then no name in `__all__` and no `def` name in the module's AST may match `(?i)^(z0|gamma|reflection|reflection_coefficient|forward|backward|split|invert|inversion|impedance|fit_|solve_|estimate_)`.
2. `test_structural_module_imports_nothing_that_inverts`. `ast.parse` of `Path(emfit.two_plane_acquisition.__file__).read_text()`; collect every `Import`/`ImportFrom`; assert none of `numpy.linalg`, `scipy.optimize`, `emfit.ports`, `emfit.independent_alpha`, `emfit.modal_harness` is imported, and that the set of imported top-level modules is a subset of the frozen allow-list `{__future__, dataclasses, math, numbers, numpy, typing}`.
3. `test_structural_module_forms_no_z0_constant`. An `ast` walk refuses: any `Assign`/`AnnAssign` at module level whose value is a `BinOp`/`Call` containing `sqrt`; any numeric literal within 1e-12 of the free-space impedance; any identifier matching `(?i)(z0|eta0|mu0|eps0)`. `mu0`/`eps0` cannot enter a module that computes no impedance.
4. `test_structural_public_functions_return_declared_types_only`. Every public function's `return` annotation is in the frozen set `{bool, float, Plane, TwoPlaneRecord, LengthUncertainty, DistinguishabilityBand, tuple[float, float], None}`; a function returning an array of amplitudes, or a complex ratio, fails by construction.
5. `test_structural_no_fitting_call`. No `ast.Call` in the module has a function attribute in `{curve_fit, leastsq, lstsq, pinv, solve, inv, polyfit}` - the mechanical form of "performs no inversion" and "does not estimate `beta`".

Guard 1 is the check on the exported surface, 2-5 on the source. Together they make "C11 forms no `Z0`, forms no reflection coefficient, and performs no inversion" a property a test can fail on, not an intention.

#### Conformance corrections after an independent audit

An independent read-only audit compared the shipped guards against the five items above, and against this section's own tolerance and labelling rules, and found divergences. They are corrected here in the open rather than silently, because this section is the yardstick the arms are measured against: a yardstick that describes code it does not match is worse than no yardstick at all. The words above are left standing; each item below supersedes the specific sentence it names.

1. **Guard 1 is order-sensitive, not set-valued** (supersedes "`set(emfit.two_plane_acquisition.__all__)` is compared against a literal list"). The committed arm asserts `tuple(c11_module.__all__) == FROZEN_SURFACE` against an ordered literal. A set comparison cannot catch a permutation of the same twelve names, and that is precisely the way a frozen surface would drift.
2. **Guard 2 had two holes, both now closed.** First, relative imports were recorded under an inert sentinel and therefore reached neither the allow-list nor the banned list, so `from .ports import fit_beta` passed both assertions. A relative import is an import from `emfit` written differently; any `ImportFrom` with a non-zero `level` is now an offender on its own list, whatever its target. Second, `__import__("numpy.linalg")` is an `ast.Call` and is invisible to a walk of `Import`/`ImportFrom`. It is therefore guard 5 that owns it, via a second list (item 5). This is recorded so that neither guard is assumed to cover it, and so that a future reader does not conclude from a green guard 2 that dynamic imports are covered.
3. **Guard 3's numeric window** (supersedes "any numeric literal within 1e-12 of the free-space impedance"). The arm refuses on the union of two windows: `abs(v - Z0) <= 1e-12` **or** `abs(v - Z0) <= 1e-6 * Z0`, and the same pair for `mu0`. The absolute term is the frozen claim and survives as a disjunct; the relative term catches a literal quoted to the precision an author would actually use, and it catches `376.7303` and `376.73` alike. **Known limit, stated rather than papered over:** a `Z0` quoted to four or fewer significant figures escapes both windows - `376.7` is `8.0e-5` relative away and `377.0` is `7.2e-4` away. No threshold can refuse `377` without also refusing innocuous literals of that magnitude, so this guard is a tripwire and not a proof. Its complements are guard 1, which forbids the symbol existing as a name or an export at all, and guard 5, which forbids the inversion a `Z0` would be formed to serve. The limit is asserted in the test module's `NOTES`.
4. **Guard 4 is additionally pinned.** Beyond the annotation set, the set of public function names must equal exactly the four C11 functions, so a new public function cannot be added without facing the annotation check.
5. **Guard 5 carries two lists.** The seven fitting and inversion names, and a separate dynamic-import list of `__import__`, `importlib` and `import_module`, each with its own offender list so that a failure names its own category instead of reporting a generic non-empty list. `getattr(np.linalg, "solve")(...)` evades both. The guard does not claim to defeat deliberate evasion; it claims to fail on the forms a careful author writes by accident, which is what an accidental reintroduction of inversion would be.

**The component stage cannot fire.** The gate's checks run in the fixed order geometry, component, time, stencils, separation, band, and the first offender wins. A later reachability audit found that the *component* stage is unreachable for any record built through the public constructor: `TwoPlaneRecord.__post_init__` refuses both component faults first, and the record is frozen, so no public path produces a record that reaches the stage. `FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES` and `RECORD_MIXES_FIELD_COMPONENTS` are therefore constructor-owned codes. The stage is retained as defence in depth against a record built by bypassing `__post_init__`, but it is not counted as admission-stage coverage, and the empirical ordering claim below covers five stages and not six. This is stated here because a reader of the twenty-two-code list would otherwise overestimate what `admit_two_plane_record` itself can detect.

**Positive controls.** Five arms now prove that each guard is able to fail, because a guard that cannot fail is not evidence but decoration. Each control substitutes a mutated module source, asserts that the substitution actually landed before calling the guard - so an arm cannot pass by never applying its mutation - asserts the guard raises `AssertionError`, and then asserts the live source was restored, so a patched helper cannot leak into later arms and quietly make them vacuous. Which clause fired, per control:

| control | guard | assertion that fired |
|---|---|---|
| reordered `__all__` | 1 | the ordered-tuple comparison, at index 8 - order sensitivity, not the name scan |
| `from .ports import fit_beta` | 2 | the relative-import list, not the allow-list |
| `__import__('numpy.linalg')` | 5 | the dynamic-import list, not the fitting-call list |
| module-level `Z0_LOCAL = 376.7303` | 3 | the numeric window, reached before the identifier scan |
| `np.polyfit(a, b, 1)` | 5 | the fitting-call list |

Guard 1's control swaps the live `__all__` attribute rather than the source text, because that clause reads the imported module object and not the source; a source-only control for it is impossible in-process, and the helper restores the attribute before the arm returns. This exception is stated because it is the one control that touches a live object rather than a string.

**The order is proved, not intended.** One arm, `test_fixed_order_earliest_stage_wins`, carries a five-rung ladder: a record with faults in every stage refuses on geometry, then with the geometry fault removed on time, then stencils, then separation, then band. Removing one fault at a time and observing the code advance is what establishes that the first offender wins rather than that the checks merely exist. The component stage is excluded from the ladder because it cannot be reached, per the paragraph above.

**Tolerances corrected.** Four arms asserted at a relative margin of `1e-9` where the expected values are closed forms evaluated from exact rational and `atan` expressions; all four now assert at `1e-12` and pass. Two arms asserted the amplification factor against the quoted `6.314` at `abs=1e-3`; they now assert at `abs=5.0e-4`, half an ulp at the third decimal of the quoted figure, and pass with an actual difference of `2.485e-4`. An attempt at `5e-5` was refused by the run rather than accommodated by rewriting the expectation: it is half an ulp at the *fourth* decimal, and the expected literal is not quoted to four. The refused value is recorded so that a later reader does not spend a turn repeating it.

**Assertions that check the fixture, not the gate.** Three assertion sites assert a property of the test's own record - that a field the helper wrote is the field the helper wrote - rather than a behaviour of the gate. They are kept and labelled in place `# fixture precondition, not evidence`, and listed in `NOTES` under `VACUOUS-BY-DESIGN`, because the integrity rule forbids deleting an assertion to tidy a count: a labelled precondition is information, a deleted one is a hole.

Arm count after these corrections: **53** (this sentence read 52 until it was corrected against a collection of the test file; the correction is recorded in `docs/handover/status_defect_register.md`) (47 as first committed, plus five positive controls).

**Test-integrity rule, to be stated verbatim in the test module docstring.** Expected values only; no deleted assertions; no `in` used for `==`; no skips, xfails, or conditional skips; no loosened tolerances. Anything that cannot survive is moved to a `NOTES` list in the test module with the line `CANNOT MIGRATE WITHOUT WEAKENING` and the reason. A test that cannot be written without weakening is not written, and its absence is reported.

## Known documentation defect (reported, not patched)

`docs/analysis/capability_map_v1.md` is the de-facto census of the capability gates, and it runs from C1 (`:59`) to **C10 (`:68`)**, with **no C11 and no C12 row** - a search for `C11|C12` over the file returns nothing. It is also stale: it marks C7 "NOT BUILT - no `R_src`, no `port_impl`" (`:65`) and C8 "NOT BUILT" (`:66`) although `emfit/terminated_source.py:1` (C7), `emfit/source_reflection.py:1` (C8) and `tests/test_c7_c8_source_reflection.py` exist.

There is therefore **no single file tracking C1..C12**. C11/C12 status lives only in `docs/analysis/v7b_architecture_decision.md:249-250` (both "not built", and both described at `:242-245` as names "internal to this report and pending TE ratification") and in the v8 ruling's own consequence row at `docs/design/te_rulings_v8.md:89`. This specification does not patch the census; the defect is recorded here so that a later status change is not written into a stale table by habit.

## Open questions for the theory engineer

**Q1 - derived versus supplied separation.** C11 derives the separation from the two plane positions and refuses a contradicting declaration. `emfit/independent_alpha.py:128` supplies `PLANE_SEPARATION_M = 12.0e-3` as a constant and `:170-175` refuses only `None`. C11 is therefore stricter than C6. Should C6 be tightened to match, or C11 relaxed to accept a supplied constant? C11 does not silently override C6, and the two gates will disagree about where a separation comes from until this is ruled.

**Q2 - which resolvability limit.** C11 uses `beta * separation = pi` (`emfit/independent_alpha.py:123-127`). `emfit/ports.py:1267-1284` keeps `beta_max * d <= 0.25 * pi` for the splitter, because `sin(beta d)` degrades near multiples of `pi`. C11 reads these as serving different purposes - acquisition-side unambiguity versus splitter conditioning - and the question is closed: `docs/design/te_rulings_v10.md` ratifies the interpretation, and nothing in this specification now awaits ratification.

**Q3 - the amplification expression.** `docs/analysis/v7b_architecture_decision.md:227-229` quotes "about 6.3" at `0.1 pi` and 1 at `0.5 pi` with the label ALGEBRA but does not show the derivation. The self-check in 6.6 reproduces both factors from `kappa = max(|tan(x/2)|, |cot(x/2)|)` at `:670-671`. That is a reproduction of a condition number, not a derivation of the sentence's quantity; the two agree at the tested abscissae and nowhere else has been checked. Please confirm the intended expression before the lower bound is implemented, so that no code is written to a formula that merely happens to hit two points.

**Q4 - what provenance a length uncertainty may carry.** Bullet 5 requires "a known plane separation with its uncertainty" (`te_rulings_v7b.md:21`), while `docs/analysis/v7b_architecture_decision.md:237-238` and `:649-652` record that no separation uncertainty is declared anywhere in the tree. Before any measurement exists, is a MODEL/SYNTHETIC basis admissible for a length uncertainty at admission time, or must it be sourced the way C7's source uncertainty must be (`docs/design/te_rulings_v8.md:48`, `:70`)? C11 refuses a blank basis either way; the question is what a non-blank one is allowed to say.

**Q5 - is `separation_m` on the record a field at all?** The dictated data model carries both the declared separation and the two plane positions, and C11 uses the declared value only as a cross-check against the derived one. If the intention is that no separation may ever be supplied - not even for cross-checking - the field should be dropped and `SEPARATION_CONTRADICTS_PLANE_POSITIONS` retired with it. C11 as built admits `None` and performs no cross-check, per 6.7.

## What this document does not claim

- **No gate has passed.** `docs/analysis/v7b_architecture_decision.md:259`; `docs/design/te_rulings_v8.md:76`.
- **C11 is not passed.** It is built and independently audited, per the front matter and the conformance corrections at `:219`, and green software tests will not change the gate outcome (`docs/design/te_rulings_v8.md:72`, `:58`). The earlier "not built, and not started" was stale and is corrected here.
- **No measurement exists.** Nothing in this document is MEASURED; the tree records that no physical `alpha` or `beta` appears anywhere (`docs/analysis/v7b_architecture_decision.md:709-710`).
- **No physical capability is established** (`docs/design/te_rulings_v8.md:76`, `:89`).
- **C11 does not discharge C1** (`docs/analysis/v7b_architecture_decision.md:258`) and **does not discharge C7** (`docs/design/te_rulings_v8.md:48`, `:70`).
- **No campaign is authorised** (`docs/design/te_rulings_v8.md:74`).
