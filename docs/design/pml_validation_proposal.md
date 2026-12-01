# PML reflection validation — PROPOSAL FOR REVIEW, not an approved plan

## 1. Question

Is the absorbing layer actually absorbing? Every number the engine has produced sits
behind a PML: the driver at studies.py:2903-2905 launches into a box whose four lateral
faces and (when `n_top`) top face are one matched layer (studies.py:3326-3327), and the
far end answers "how much came back". That boundary has never been tested against a
known reflection. The only reflection the repo reports (|S11| = 0.0075) is
port-referenced and contains the lumped port's own mismatch, so it cannot separate
absorber from source. Until a known-Gamma termination has been measured, every S-metric
and every "alpha is leakage, not copper" statement rests on an untested assumption.

## 2. Why the existing number cannot answer it

`studies.py:2869-2876`: the two-wave station fit finds `abs(gamma) = 0.0075`
(|S11| = -42.52 dB) with fit residual 0.0095, stable to a thousandth at 3600/4800 steps.
(The same number is quoted as -42.52 dB and VSWR 1.0151:1 in
evidence/board_poc/A_microstrip.json.) It is PORT-REFERENCED, therefore:

1. It is referred to the first station / the port plane, not to the far termination.
2. The lumped source's own plane is defined only by the gap it drives, so a source
   mismatch and a termination mismatch are colinear in the fit.
3. The code says so itself: "What reflects is the port lump plus the 6-cell absorber
   that terminates the far end, and at this level the absorber's residual is the larger
   of the two" (evidence/board_poc/A_microstrip.json, `|S11| at the measured plane`).
4. A single scalar cannot be split into two contributors without an independent handle.

Consequence: measure Gamma at a de-embedded plane in the uniform span, i.e. inside the
line, not at the source. Only that isolates the TERMINATION. The fit that does it already
exists (section 3); what does not exist is a termination whose Gamma is known.

## 3. What is required, and what already exists

| Required | Already implemented at |
|---|---|
| incident/reflected separation | `emfit/ports.py:681 travelling_waves`, `:727 reflection`; two-wave B/A is the reflection coefficient (`studies.py:1470-1474`, "abs(gamma) is the standing-wave diagnostic") |
| fit of gamma + beta + alpha from a station series | `ports.py:861 fit_beta`, `:1058 fit_line` (n_wave=2), `:1578 sigma_beta_from_curvature` |
| de-embedding to a chosen plane | `ports.py:1673 deembed_reflection`; `studies.py:1551-1554 gamma_port` |
| uniform span at 1-cell station spacing | production: `plane_station_cells` 18..423, step 1 (prod1/r.npz); stations are rint(linspace) onto node layers, `boxstudy.py:607-620` |
| complex E and H phasors per plane | `plane_Ex/Ey/Ez/Hx/Hy/Hz`, (406, 60/61, 33/34) complex128 in prod1/r.npz; writer `studies.py:2323-2341` |
| a way to close a wall instead of absorbing on it | PEC is the cell-complex default on all six faces, `operators.py:271-311`; the mask is taken before the layer is built |
| a driver that swaps the layer without editing emfit | precedent `boxstudy.py:1316` / `:1679` (`S.PML = _pml_pec`), `_pml_pec` at `boxstudy.py:571-600` |
| VSWR / dB reporting | `evidence/termination/analyze_constrained_fit.py:259` |

Split: the FIT, the de-embedding and the PEC closure are existing code. The missing
pieces are (a) a ~10-line post-processing adapter that rebuilds V per plane from
`plane_Ez` — `fit_line` needs only `(z, v)`, and `v`/`i` are EMPTY in plane-capture mode
(prod1/r.npz) — plus (b) a driver-level wall list. Neither is kernel work.

## 4. The reference answers (known-answer anchors)

| Termination | Exact expected Gamma | Where it follows from |
|---|---|---|
| PEC wall | **-1 exactly**, |Gamma| = 1.0000 | tangential E pinned to zero on every edge of that face (`operators.py:292-311`); "Selecting all six walls closes the domain into a cavity" (`:276`). Lossless pinning => total reflection, no approximation enters |
| ideal PML | **0 exactly** | matched impedance by construction, round-trip = `target**2` in the continuum (`pml.py:47-58`); the ONLY residual is profile discretisation plus whatever the outer wall passes |

Both are EXACT, not approximate, which is what makes them calibrations rather than
plausibility checks. This is the TE engineer's point: "a measurement algorithm that
produces a plausible S21 is not necessarily correct". A reflection algorithm that
reports 1.0000 for a short and falls as the absorber thickens has been tested against
truth; one that reports a plausible 0.0075 has not.

Not offered as anchors: PMC / open (NOT PRESENT in emfit — only a first-order Mur ABC,
`emfit/abc.py`; "PMC" occurs only as a reference-case label in tools/host/mode_plot) and
the dielectric-interface Gamma (textbook `(eta2-eta1)/(eta2+eta1)`, not code — eps_r=4.4
lives at `studies.py:1184`, nothing computes a Gamma from it).

## 5. The ladder

Cost basis: 1.744e6 cell-steps/s (measured: 871,200 cells x 3750 steps in 1873.8 s).
Every figure below is an ESTIMATE derived from that anchor, nsteps = 3750, and
`nx = n_pml + n_ref + n_line` (`studies.py:3148`), `ny = 2*n_pml + n_strip + n_clean_lo +
n_clean_hi` (`:3149`), nz = 33. Production is nx=440, ny=60, nz=33 = 871,200 cells
(consistent with the run log's `cells=871200`).

**POST-HOC CORRECTION (added after the run; the figures above are left as written).**
Measured on the host, the full Stage-0 solve (3750 steps, 871,200 cells, audit off, no
checkpoints) takes **140.9 s**, i.e. **2.32e7 cell-steps/s** -- **13.3x faster** than the
1.744e6 cell-steps/s constant this section is built on (OLD: 1873.8 s / 1.744e6 ---
NEW: 140.9 s / 2.32e7). The 1.744e6 constant is valid only for the audit-on /
checkpoint-on PYTHON path, not for the compiled-kernel path these runs take. Read every
ESTIMATE and every table entry in this section (and the Stage totals below) with that
factor: divide by 13.3 for the host wall clock. The ratios BETWEEN stages are unaffected.

**Stage 0 — calibration, EXACT answer |Gamma| = 1.0000.** Closed PEC box: no layer on any
face, same excitation, same f, same mesh, fit in the span between the source and the far
wall. Reachable today with **zero emfit change but not zero code change**: passing
`n_pml = 0` is refused (`studies.py:3091-3093`, "n_pml must be at least 1"), so the box
must keep `n_pml >= 1` and the LAYER must be neutralised from the driver — a wall list
with the wanted faces removed, exactly the mechanism `--pec-walls` already uses for
ymin/ymax (`boxstudy.py:571-600`). Cost: 871,200 x 3750 = 3.267e9 cell-steps /
1.744e6 = **1874 s ESTIMATE** (identical geometry to production; a closed cavity may need
more steps to settle — see 9.5).

**Stage 1 — the layer.** Restore the xmax layer; everything else frozen; step
`n_pml` 6 / 12 / 20 / 30. Falsifiable prediction: measured reflection must FALL as
`n_pml` grows; a residual that does not fall is a broken layer, not a thin one.
Analytic content: `sigma_max ∝ 1/d` (`pml.py:47-58`), so the total one-way attenuation is
fixed at `-ln|target| = 9.2103 Np` regardless of thickness, and the per-cell average is
9.2103/n_pml: **6 -> 1.535, 12 -> 0.768, 20 -> 0.461, 30 -> 0.307 Np/cell** (arithmetic
from the stated constants). Peak (order 2) is `sigma_max` = 3x the mean: **4.60, 2.30,
1.38, 0.92 Np/cell**. `pml.py:426-429` names ~1.5 Np/cell as where attenuation "stops
helping" and the measured floor "stalls near -45 dB". So the production 6-cell layer is
over-driven, and -42.5 dB sitting near a -45 dB floor is consistent with that (a
hypothesis, not established). Only n_pml >= 20 keeps the peak under the named ceiling.

| n_pml | nx | ny | cells | cell-steps | ESTIMATE |
|---|---|---|---|---|---|
| 6 (production) | 440 | 60 | 871,200 | 3.267e9 | 1874 s |
| 12 | 446 | 72 | 1,059,696 | 3.974e9 | 2279 s |
| 20 | 454 | 88 | 1,318,416 | 4.944e9 | 2835 s |
| 30 | 464 | 108 | 1,653,696 | 6.201e9 | 3556 s |

Stage 1 total **10,544 s = 2.93 h ESTIMATE**; Stages 0+1 **12,418 s = 3.45 h ESTIMATE**.

**Stage 2 — frequency.** Same configuration, three to five frequencies across the band
that matters, because a matched layer is matched at one frequency only (the sigma profile
is graded in space, not in wavelength). ESTIMATE at n_pml=20: 5 x 2835 =
**14,175 s = 3.94 h**. Stages 0-2 total **26,592 s = 7.4 h ESTIMATE**.

**Stage 3 — deferred, named not planned:** the S21 cut plane and the load it replaces.

Only two things can move these numbers: the station-span adapter of A2 (no run cost) and
whether Stage 0 needs a longer record to settle (9.5).

## 6. Acceptance criteria

| Criterion | Pass | Fail means |
|---|---|---|
| Stage 0 |Gamma| | within tolerance of 1.0000 (tolerance = open item 9.1) | a reflection estimator that cannot return -1 on a short |
| Stage 0 fit residual | at or below the values quoted for the production fit (`studies.py:2869-2876`: 0.0095) | a good |Gamma| from a bad fit is a coincidence, not a measurement |
| Stage 0 phase | Gamma phase within tolerance of pi | |Gamma| alone can be right for the wrong reason |
| Stage 1 monotonicity | residual falls 6 -> 12 -> 20 -> 30 | a residual flat in n_pml is a broken layer |
| Stage 1 level | at n_pml = 30, |Gamma| at or below the tabulated -63 dB to -79 dB band (`pml.py:32-37`), accepting the band's own caveat that its cells/λ is not this geometry's | the layer is not delivering the profile it claims |
| Stage 2 stability | the Stage 1 conclusion holds at every frequency tested | the absorber is frequency-selective and the S-metric is band-limited |

**NULL RESULT (must be stated in advance).** If the layer turns out to be fine at
n_pml = 6 — Stage 0 returns 1.0000 and Stage 1 shows the 6-cell residual at or below
its analytic expectation — the correct conclusion is: the assumption behind the existing
S-metrics was justified and the port-referenced 0.0075 can then be attributed to the port
lump with confidence. That is a result worth having, and it must not be spun as a
disappointment. A validation that can only succeed by finding a bug is not a validation.

## 7. What would need code, and what it costs in review burden

- **Nothing in the C++/FIT core.** The PML is a pointwise multiplicative decay with no
  auxiliary fields and no change to the curl operators (`pml.py:1-30`); PEC is a boolean
  edge mask (`operators.py:271-311`). No kernel physics is involved anywhere in this
  ladder.
- **Python, small, driver-level:** (i) the wall list handed to the layer — the capability
  is already in `emfit.pml` (`walls=`, "a layer can be opened on one side only",
  `pml.py:444-457`) and `microstrip_wave` does not expose it because the list is hardcoded
  (`studies.py:3326-3327`); the precedent for patching it from a driver without touching
  emfit is `boxstudy.py:1316/1679` + `_pml_pec` (`:571-600`). Review burden: reading one
  monkeypatch and one print of the realised wall set.
- **Python, small, post-processing only:** the A2 adapter (V per plane from `plane_Ez`),
  no solver change, no review of physics.
- Single-ended/asymmetric x PML, if wanted later: a `walls=` argument, not new physics.
- **Post-hoc wall-clock correction (see the note in 5).** This section's cost basis was
  1.744e6 cell-steps/s, which gives 1873.8 s for the 3.267e9 cell-steps of the default
  run. MEASURED on the host: **140.9 s = 2.32e7 cell-steps/s, 13.3x faster** (audit off,
  no checkpoints). The 1.744e6 constant holds only for the audit-on / checkpoint-on
  Python path. Old 1873.8 s -> new 140.9 s; nothing else in this section changes.

## 8. What this does NOT validate

Bluntly: not the S21 extraction, not the cut plane and the load it implies, not the strip
dispersion (beta is 4.07% off Hammerstad-Jensen, evidence/board_poc/A_microstrip.json),
not the port's own mismatch, not amplitude settling (n_warm/guard), not mode purity, and
nothing 3-D about the device. It answers one question — does a known reflection come back
as itself — and it answers it only for the termination it tests.

## 9. Open questions for the TE engineer

1. **Tolerance on Stage 0 |Gamma| = 1.0000.** Recommended: | |Gamma| - 1 | <= 0.02 (2%),
   justified by the existing synthetic-record result, where a genuine B/A = 0.3447 was
   recovered as 0.34465 (0.01% error,
   evidence/termination/build_A_50ohm_twin_p51_s11fix.json) — a 2% gate is then ~200x
   looser than demonstrated performance and still catches a sign or weighting error.
   Aperture to be agreed, not assumed.
2. **Must Stage 1 reproduce the analytic sigma bound, or merely be monotone?**
   Recommended: monotone is the PASS/FAIL criterion; the tabulated dB values
   (`pml.py:32-37`) are reported alongside as context, because their cells/λ is not this
   geometry's and treating them as a spec would be a false precision.
3. **Primary frequency: must it be the production 5.827786 GHz?** Recommended: yes for
   Stage 0 and Stage 1 (it is the frequency every production claim was made at, and
   `plane_f` in the dump fixes it); Stage 2 varies it. Note the drive is snapped to an
   integer cycle count of the record (`studies.py:2915`), so the realised frequency is a
   property of the record, not of the request.
4. **Asymmetric-x-PML driver change: authorised now or deferred?** Recommended: deferred.
   Stage 0 needs only a neutralised layer and Stage 1 only the existing four-wall list;
   single-ended x is a separate capability with its own test.
5. **Is a closed-box Stage 0 acceptable as the calibration, given it constrains the fit to
   a pure standing wave?** Recommended: yes, and it is the strongest available anchor —
   a pure standing wave is the easiest case for a two-wave fit, so passing it proves the
   estimator's sign and normalisation; it does NOT prove it in the presence of a
   travelling component, which is why Stage 1 is required and not optional.

## 10. Ledger

The homogeneous-vacuum Yee dispersion test (+28.7 ppm candidate explanation) remains an
OPEN validation item, carried from the briefing and not re-verified in this recon. It is
not dropped because checkpointing closed, and it is not covered by anything above: this
proposal validates a boundary condition, that item validates the interior scheme. Two
separate ledger lines.

## 11. Addendum -- corrections from implementation

Implementation falsified parts of this proposal. They are recorded here rather than edited
in the sections above, so that each correction stays visible next to the claim it replaces.

1. **A closed box needs more than a wall-list override, and the proposal's mechanism does
   not exist.** `emfit/pml.py:191-194` refuses an empty wall list ("a layer that damps no
   wall damps nothing"), so `walls=()` cannot close the box. The implemented route is
   build-then-flatten: build the layer exactly as `microstrip_wave` asks for it, then zero
   `sigma_e` and `sigma_m`. That is bit-exact, because every damping multiplier becomes
   `exp(-0*dt/EPS0) = 1.0` and `damp_e` / `damp_h` are no-ops (`pml.py:689-694`), while all
   six faces keep the PEC default studies already sets at `studies.py:3182`. `n_pml = 0`
   is still refused (`studies.py:3091-3093`) and is still not used.

2. **The station-voltage convention named in section 3 was not faithful to production.**
   The longbox precedent does not carry over: production takes the centre-column line
   integral with no `dz` (`studies.py:2495` / `:2510`, via `column_path` at `ports.py:253`),
   and the adapter rebuilds exactly that. The difference is measurable, not cosmetic: on
   prod1 the column `j = 30` gives |Gamma| = 0.001990 against 0.002124 at both `j = 24` and
   `j = 36`.

3. **A consequence the proposal did not state: `fit_line` refers gamma to z = 0, so
   de-embedding to the wall is `gamma * exp(2(alpha + j*beta)*L)`.** |Gamma| is invariant
   under a sign flip of V, the wall phase is not, so the acceptance gate must include the
   phase and not the magnitude alone.

4. **A phase tolerance is now in the gates (+-30 deg) and it is not in the section 9 list.**
   It is an implementation choice, flagged for TE sign-off exactly as the |Gamma| tolerance
   of 9.1 is: |phase_deg_wall| within 30 deg of 180 at the de-embedded wall.

5. **The Stage 0 cavity is bigger than the proposal assumed.** Because `n_pml = 0` is
   refused, the cavity INCLUDES the former 6-cell layer border, so the de-embedding wall
   sits at the full 440-cell length, 0.117333 m, and not at the inner edge of the old layer.
   Anyone comparing Stage 0 against a Stage 1 run must know that the cavity got bigger.

6. **De-risking evidence, recorded as a smoke check and not as a result.** A 48 x 60 x 33,
   400-step wire-up solve returned |Gamma_wall| = 1.000074, phase 179.994 deg and a two-wave
   residual of 6.1e-05 before the production run was launched. That is a smoke check of the
   wiring, NOT the Stage 0 result, which is still outstanding.

The harness lives at `tools/host/pml-validation/` (`run.sh --selftest`, `run.sh --load
<dump> ...`, `run.sh` for the Stage 0 solve). Stage 1 is unaffected by all six points above
and remains mandatory.

## 12. Addendum 2 -- the reference configuration was transcribed, and that is its own defect

1. **The mesh was hand-assembled and the gate refused to solve on the host.** The Stage 0
   driver was first written with a mesh typed out from a log, and its mesh assert refused to
   run: ny came out 42 where production is 60. Four counts were wrong at the same time:
   `n_ref` 2 against 1, `n_line` 432 against 433, `n_air` 21 against 27, `n_top` 6 against 0,
   and `eps_r` 4.4 against prod1's actual 1.0. In addition `expected_shape()` used ONE
   `n_clean` term where the strip sits `n_clean` cells off the PML inner face on both sides
   (`studies.py:3115-3117`, `boxstudy.py:953-955`), and that is what actually moved ny:
   2*6 + 12 + 18 = 42 against the real 2*6 + 12 + 2*18 = 60.

2. **The lesson is a rule for every validation harness in this repo, not a note about one
   file.** A harness that transcribes its own reference configuration has already failed at
   being a reference: the transcription is an unvalidated second implementation of the very
   thing being validated, and its errors look exactly like results. Geometry must be
   resolved by calling the same code path the validated run calls. Stage 0 now calls
   `boxstudy._resolve("base", smoke=False)`, the same call prod1's launcher made
   (`tools/host/box/test_ckpt_scale.sh:569-571`, `run.env` line `box_source=boxstudy_GEOM_base`),
   and the counts are copied from `_GEOM["base"]` (`boxstudy.py:148-151`) rather than
   recomputed.

3. **The gate is five cross-checks, not one assert, and each prints both sides.** Box
   dimensions (`(nx, ny, nz)` = 440, 60, 33); cell count (871200); plane dump shape
   (406, 61, 33), i.e. `n_stations` x `ny+1` x `nz`; the frozen copy against the resolved
   counts; and the realised dump shape against prod1's actual file
   `temp/ckpt_scale/prod1/r.npz`. Why: a wrong mesh must not be able to reach a solve, and
   especially must not reach one silently. A silent solve on the wrong geometry would have
   returned a plausible |Gamma| on the wrong box and nothing downstream would have known.

4. **Corrected smoke, recorded explicitly as a wiring check and not a result.** Full
   440 x 60 x 33 over 300 steps returned |Gamma_wall| = 1.7205, wall phase -50.7 deg,
   two-wave residual 0.2321, solver 17.3 s, peak RSS 877 MB, realised `plane_Ez`
   (406, 61, 33) equal to prod1's. All three verdicts FAIL by design: 300 steps is the ramp,
   and the record never contains the tone the gate assumes. What it proves is narrower and
   still worth having: mesh resolution, layer flattening and dump shape are correct at
   production size.

5. **This supersedes point 6 of section 11.** The earlier 48 x 60 x 33, 400-step smoke that
   returned |Gamma_wall| = 1.000074 did prove the layer flattening and the fit path, and
   that still stands, but it ran on the wrong transcribed configuration and not at
   production size, so it must not be cited as production-scale evidence.

6. **The default configuration now uses `eps_r` = 1.0, prod1's actual value, not 4.4.** The
   PEC anchor |Gamma| = 1 is independent of `eps_r` for a lossless medium, so Stage 0 is not
   weakened by this choice, but Stage 1 must use the same configuration or the two stages
   are not comparable.

7. **The printed throughput estimate is probably conservative, and one measurement does not
   settle it.** The 1.744e6 cell-steps/s constant implies about 1873 s for the default run,
   but the corrected container smoke came in an order of magnitude faster, so the printed
   estimate is probably conservative. It must not be revised on the strength of one
   container measurement; the host run settles it. Peak RSS 877 MB is recorded here so that
   a full run is known to need more than 1 GB. **Settled:** the host measured 140.9 s for
   the full Stage-0 solve = 2.32e7 cell-steps/s, 13.3x the 1.744e6 constant, which holds
   only for the audit-on / checkpoint-on Python path. The estimate is revised as recorded
   in the post-hoc correction in section 5; it is not rewritten in place.

