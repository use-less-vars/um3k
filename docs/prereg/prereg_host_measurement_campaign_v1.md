# Host measurement campaign — protocol and preregistration (DRAFT, unfrozen)

**Status: DRAFT v1. NOT FROZEN. NOT HASHED. NO ACQUISITION AUTHORISED. NOTHING HAS BEEN RUN UNDER THIS TEXT.**

| Field | Value |
|---|---|
| Document version | Draft **v1** of the host measurement campaign protocol ("this text") |
| Class | Prospective pre-registration for a measurement campaign. Rules fixed **before** any acquisition. |
| Status | **DRAFT — unfrozen.** Filing and freeze are separate acts; this text is the proposal, not the freeze. |
| Dated | 2026-12-12 |
| Authority | Constrains what may be **claimed** from the campaign. Authorises no run of anything. |
| Bears on | **DR-57, DR-58, DR-62 only** — verbatim from the work item's `Bears on` row |
| Work item | `docs/design/work_item_2026_12_12_host_measurement_campaign.md`, status **NOT STARTED** |
| Host access | **Not granted, not requested.** `host_bash` is operator-granted and has not been granted. |
| Execution | **None.** No campaign run, no new capture, no result exists under this text. |
| Freeze | On freeze, this text as filed. Any later change is a **v2-style file**, never an edit to this one. |
| Blocking gate | §3.4 — theory-engineer review before any acquisition; §13 lists the questions that must be answered first |
| Numbers | Two sources only: a named artefact with a key, or the code that emits it. A number with neither is written `UNVERIFIED`. |

This file fixes, before any data exists, **how two disputed numbers would be measured and how a measurer would be
caught being wrong**. It answers *how the answer will be graded*, not *what the answer is*. The campaign it governs
has not been run: there is no capture, no fit, no partial dataset and no result, and the work item that commissioned
it records "NOT STARTED".

## 1. Status and scope

### 1.1 What this document is, and what it may be cited for

1. It is a **protocol and a pre-registration**: the independent methods, the reference planes, the raw capture
   requirements, the uncertainty treatment and the stop conditions — the five items the reviewer named as the floor,
   quoted verbatim in the work item: "including the independent methods, reference planes, raw capture requirements,
   uncertainty treatment and stop conditions".
2. It is **not** a ruling. It decides no physics question, nominates no winner between the disputants, and carries no
   authority beyond the campaign it describes. Citing it as a resolution of DR-57, DR-58 or DR-62 would be a
   misreading of its first line.
3. It is **draft**, so every prohibition in §12 binds only after freeze (§11), and the freeze is conditional on
   theory-engineer review (§3.4, §13).
4. It is **not hashed** and carries no `content_sha256`. A draft that changes cannot be pinned; §11 says when and how
   the pin is taken.

### 1.2 Scope: the two independent routes, and nothing narrower

The requirement is quoted from the reviewer's words as filed in the work item, and is not paraphrased here:

> The queue specifies an independent Z0 route and an independent port-reflection route as prerequisites
> to resolving the power-budget dispute.

and

> it needs its own locked measurement protocol before acquisition, including the independent methods,
> reference planes, raw capture requirements, uncertainty treatment and stop conditions.

The scope of this campaign is therefore exactly two measurements:

- **M-Z0**: an estimate of the characteristic impedance at the cross-section under dispute (w = 3.2 mm, h = 1.6 mm,
  ε_r = 4.4, as `docs/design/decision_queue.md:125` states the question) that shares no assumption with the four
  estimators already in use (§4);
- **M-GAMMA**: an estimate of the port reflection by a route that shares no assumption with either of the two
  disputants in DR-62 (§5).

Everything else this campaign touches — the run matrix, the emitter changes, the retention rule — exists to make those
two measurements admissible. Neither measurement is a physics change (§1.3), and neither settles the power budget on
its own: DR-57 is *unblocked* by them, not closed.

### 1.3 Non-scope, stated as prohibitions rather than as omissions

1. **No solver-physics change.** No update coefficient, no material model, no absorbing boundary, no dispersion
   correction is altered by this campaign. If a measurement disagrees with the solver, the disagreement is reported
   (§8.2); it is not repaired inside the campaign.
2. **No retrospective justification.** Quoted verbatim from the theory ruling, R10 in
   `docs/design/te_ruling_2026_12_11_campaign_b_r1_r10_and_c12_authorisation.md:43`: "No run may be justified
   retrospectively by the successor document." Any run executed before this text is frozen is invisible to it, and may
   not be cited under it afterwards.
3. **No C12 work.** The C12 driver, its near-null gate and its branch assignments are untouched (§12). C12 is not
   among the three defects this campaign bears on.
4. **No threshold and no acceptance verdict.** This text sets no pass/fail limit on any physical quantity. It fixes
   *tolerances on fit quality and on manifest integrity* — gates a measurement must pass to be a measurement at all —
   and nothing else. A campaign number that lands near a disputed value is a number, not a verdict.
5. **No DR-46 artefact.** The owner's JSON null convention
   (`docs/design/owner_ruling_2026_12_12_dr46_json_null_convention.md`) is binding and is not reopened, extended or
   re-interpreted here. §3.3 states the code-level form.
6. **No DR-60 work.** DR-60 is not in the work item's `Bears on` row, which names DR-57, DR-58 and DR-62 only, so it
   is not in scope; and §2.3 records what is and is not available in the tree if someone proposes to reach for it.

## 2. The two disputes, stated as measurable questions

### 2.1 DR-58 — what number would settle Z0, and what "independent" has to mean

**The question, as the queue states it** (`docs/design/decision_queue.md:123-125`): what is Z0 at w = 3.2 mm, h = 1.6
mm, ε_r = 4.4, measured by a method that shares no assumption with the four estimators in use? The queue's own heading
records the state of play as "four estimators, 27 % spread", and its blast-radius line adds the fact that matters most
here: "Four estimators from one pair of runs spread 27 %, and two of them are the same estimator".

**What a number would have to be.** A single real number, in ohms, at a named reference plane, with a stated
uncertainty and a stated method, produced by an estimator that is not one of the four. A number without its plane is
not comparable with anything: `emfit/ports.py:1436-1440` records why in the `StationFit.reference_plane` docstring —
"with a reflection present `z0` is *not* plane independent: a quarter wavelength away a short looks like an open".

**The four estimators, as the tree names them, each with the assumption it cannot escape.** The queue does not
enumerate its four by name; the four candidate emitters in the tree are listed below, and the mapping from the
register's count to these names is this document's reading, not a quoted list.

| # | Emitter | What it computes | The assumption it cannot escape |
|---|---|---|---|
| 1 | `emfit/microstrip.py`, function `z0_eps_eff` | Hammerstad–Jensen closed form for Z0 and ε_eff | A quasi-static, infinitely thin-strip, closed-form geometry model. It has no field solution in it and cannot see the mesh, the box or the metal thickness. |
| 2 | `emfit/quasistatic.py`, function `z0_eps_eff` | Numeric quasi-static solve, `Z0 = sqrt(eps_eff) / (C0 C')`, banked through `evidence/bank_quasistatic_z0_ladder.py` | The **same** quasi-static family as #1: static capacitance per unit length, no radiation, no dispersion, no finite-frequency term. This is the pair the register means by "two of them are the same estimator". |
| 3 | `emfit/mode2d.py`, function `mode_z0_from_power` | A 2-D mode solve, Z0 from modal power and current | A 2-D reduction: the mode is assumed separable from the launch and from the load, and the power normalisation assumes the mode carries the whole field. |
| 4 | `emfit/ports.py`, `StationFit.z0`; the power-based variant is `PlaneMode.z0_power`, a property in `emfit/modal.py` (line 254) | Z0 from the field record itself: `A_V / A_I` of a two-wave fit (`emfit/ports.py:1377-1386`). The station fit yields `z0` and has no `z0_power` field | A **two-wave** model: the record is assumed to be one forward and one backward wave at the fitted β with nothing else present. It is plane-dependent and β-dependent by construction (`z0_sigma_beta` exists precisely because of that, `emfit/ports.py:1393`). |

**What "independent" must mean for this campaign.** Not "different code" and not "different author". It means: **the
new estimator's error budget does not contain the dominant error term of any of the four.** Concretely, an admissible
M-Z0 estimator must not use (i) a reflected wave, (ii) a de-embedding distance, (iii) a quasi-static capacitance, or
(iv) a power normalisation of the mode. Re-running any of the four on new data does not produce independence; it
produces a fifth copy of one of them.

### 2.2 DR-62 — two disputants, and the trap in calling a third route a third route

**The question** (`docs/design/decision_queue.md:131-133`): what is the port reflection, measured by a third route
that shares no assumption with either of the two in dispute? The queue's blast-radius line records the exact shape of
the dispute, verbatim: "The two estimators agree exactly at the cut plane and disagree by 45 % at the port". A 45 %
error in |S11| moves |S11|² by roughly a factor of two — enough, as the queue says, "to turn a deficit into a pass".

**The trap, stated plainly, because the queue's own option list walks into it.** The queue offers, as one candidate
third route, "the V/I fit anchored at a station far enough from the launch that the fit is insensate to it". A
far-station V/I station fit is **not a third route**. It is estimator #4 of §2.1, one of the two in dispute, evaluated
on a different subset of the same stations: same model, same β, same plane dependence, same two-wave assumption.
Moving the window changes *where* the disputed number is taken, not *which assumption* it rests on. This document
therefore declines to treat a far-station station fit as independent, and §13 asks the theory engineer to rule on that
refusal rather than assume it.

**What is left.** A route whose error model does not contain the launch, the de-embedding, or β as an unknown. §5
develops two candidates and marks both as candidates; neither is chosen here.

### 2.3 Why no existing artefact settles either dispute

1. **The published records carry magnitudes, not the amplitudes that would make them refittable in a new way.**
   `s11.station_phasors` publishes the complex station inputs — `v_re`, `v_im`, `i_re`, `i_im`, `x_m`, `js`, `fit_x`,
   `fit_selected`, `beta_used`, `beta_one`, `beta_two`, `deembed_distance_m` — but the fitted amplitudes are not
   written anywhere. `emfit/ports.py` `StationFit` has no `A_V`, `B_V`, `A_I`, `B_I` fields; its fields are `z0`,
   `z0_sigma_stat`, `z0_sigma_beta`, `z0_sigma_total`, `phase_deg`, `gamma_v`, `gamma_i`, `mode_consistency_residual`,
   `beta`, `sigma_beta`, `reference_plane`, `n_stations`, `residual_v`, `residual_i`, `residual_v_stations`,
   `residual_i_stations`. §3.1 is the fix, and §4.1 the reason it is a prerequisite rather than a convenience.
2. **No known-termination run exists.** `evidence/termination/run_build_A.py` exposes no flag that terminates the far
   end in anything but the absorbing boundary; the parser defines 33 flags in total. The 22 this protocol reasons about
   are `--out`, `--load-at-mm`, `--n-line`, `--load-ohm`, `--netlist`, `--label`, `--mem-ceiling-mb`, `--wall-limit-s`,
   `--with-twin`, `--s21-plane-index`, `--s21-plane-col`, `--dry-run`, `--s11-settling`, `--measure-z-eff`,
   `--ms-x-window`, `--launch`, `--flux-projection`, `--nsteps`, `--refine`, `--n-warm`, `--dump-load-edges`,
   `--dump-fields`. The other eleven are listed here for completeness and are used by no run in this campaign:
   `--dump-stride`, `--force-python`, `--no-volume`, `--pulse-freq-ghz`, `--selftest`, `--structure`, `--vis-dump`,
   `--volume-frames`, `--volume-stride`, `--xcut-far-mm`, `--xcut-near-mm`. Every existing γ at a far end is a γ into
   a PML, which is to say into an unknown.
3. **Every existing Z0 is one of the four.** `line.z0_re` / `line.z0_im` and `run.station_fit.z0_re` /
   `run.station_fit.z0_im` are the station-fit estimator (#4); the closed forms are #1 and #2. There is no fifth
   number in the tree to appeal to.
4. **DR-60 is not an escape hatch.** No DR-60 alpha extraction script or run mode exists in the tree: a grep for
   `DR-60` over `*.py` and `*.sh` returns no hits, and the identifier survives only in the defect register's own text.
   The nearest reducers (`tools/host/box/settle_reduce.py`, `tools/host/pml-validation/alpha_bias_check.py`) are not
   it. DR-60 is out of scope by §1.3, item 6 and unavailable besides.

## 3. Prerequisite code changes, gated

Both changes below are **prerequisites**: neither measurement in §4 or §5 can be made from the records that
exist today. They are additive, they are reviewed before they are made (§3.4), and neither may move a number
already published (§3.3).

### 3.1 Publish the station-fit amplitudes, per station

**What the emitter writes today.** `s11.station_phasors` carries, per station: `status`, `n`, `x_m`, `js`, `fit_x`,
`fit_selected`, `v_re`, `v_im`, `i_re`, `i_im`, `beta_used`, `beta_one`, `beta_two`, `deembed_distance_m`, `note`.
That is the **inputs** to the impedance fit and the β it was made at. The **outputs** — `A_V`, `B_V`, `A_I`, `B_I` —
are computed inside `emfit/ports.py` (`_two_wave_fit`, `_fit_at`) and dropped: `StationFit` has no field for them.
`z0`, `gamma_v`, `gamma_i` and the residuals are published only as summaries at one reference plane.

**The change.** Add a block that writes, per station set: `A_V`, `B_V`, `A_I`, `B_I` (each complex, as `_re`/`_im`
pairs in the emitter's existing style), `beta`, `sigma_beta`, `reference_plane`, `residual_v`, `residual_i`,
`residual_v_stations`, `residual_i_stations`, `mode_consistency_residual`, `z0_sigma_beta`, `z0_sigma_total`, and —
because the tree does not record them and this document will not guess — the `alpha` the fit was given and the
`sigma_beta` the caller passed: **`UNVERIFIED`** whether the current call site supplies `alpha` (default `0.0`) and
where `sigma_beta` comes from (`line.sigma_beta_from_curvature` exists and is the likely source). Publishing what was
passed makes the lossless-vs-lossy choice auditable instead of assumed.

**Why it is required.** Without the amplitudes, a forward-wave estimator (§4) has to re-derive them by a
least-squares refit of the published `v`, `i`, `x` at the published `beta_used`. That refit is deterministic and
reproducible, but it makes every downstream number depend on a second implementation agreeing with the first, and
there is no way for a reviewer to tell a disagreement in the fit from a disagreement in the refit. Publishing the
amplitudes removes that whole class of argument.

### 3.2 A known-termination far-end run mode

**What exists today.** None. `--with-twin` runs a load-free twin (the `loads` key is dropped rather than passed empty,
and `s21_plane` is `None`), but the twin's far end is the absorbing boundary, so the twin measures a forward wave and
no far-end return. There is no flag for a PEC short, no flag for a matched termination, and
`--load-ohm`/`--netlist`/`--load-at-mm` describe the **lumped load at a column**, not the line's far end. Whether
`--load-ohm 0` is even accepted is **`UNVERIFIED`**, and it would not be the same thing: a zero-ohm lumped stamp is a
numerical boundary condition on one column's edges, whereas the measurement in §5.1 needs a termination whose
reflection is known *for the mode*, exactly.

**The change.** A run mode that terminates the far end in a PEC short and records the termination in the artefact (a
new top-level or `run.` key; **not** inside `gamma_plane`, §3.3).

**Why a short, and why exactly.** A PEC short reflects the modal voltage with coefficient **−1 exactly**, independent
of β and of Z0 — for the single mode used to define the voltage: the tangential electric field is zero on the wall,
so the reflected
voltage wave is the negative of the incident one, whatever the wave impedance is. That is the whole reason this
campaign can produce a port reflection without knowing Z0 or β — the two quantities in dispute are *cancelled*, not
estimated. The claim is stated at the level of the modal voltage; it is not a claim that the field at the short
contains only the mode (§5.3).

### 3.3 What neither change may touch

1. **The physics path.** No update equation, coefficient, material assignment, PML profile or source term. Both
   changes are to what is *written* and to *which far-end condition is imposed*, not to how a field is advanced. A
   change that moves an existing γ is a physics change and is out of scope (§1.3, item 1).
2. **Existing artefact values.** No committed JSON is rewritten, re-emitted or corrected. New runs write new files; if
   a new block cannot be written, the artefact says so (`"status": "unavailable"` in the style `_station_phasor_block`
   already uses) rather than guessing a value.
3. **The DR-46 null convention.** `gamma_plane` currently carries exactly `abs`, `arg_deg`, `im`, `re`
   (`evidence/termination/build_A_50ohm_p51_plane.json`), and the owner's ruling
   `docs/design/owner_ruling_2026_12_12_dr46_json_null_convention.md` governs how a null leaf in that block is
   written. **No new key may be added inside `gamma_plane`** by this campaign: adding one changes the block whose null
   semantics are already pinned, and that is not a change a measurement protocol may make as a side effect.
4. **The station selection rule.** `_station_fit_selection` (`emfit/studies.py:2420`) drops any station on a load
   column, and refuses to drop when that would leave fewer than four stations that `emfit.ports.fit_station_impedance`
   requires. That rule is not modified; §4.3 uses it as written.
5. **`STATION_FIT`-era numbers.** `line.z0_re`, `line.z0_im`, `run.station_fit.z0_re`, `run.station_fit.z0_im`,
   `s11.magnitude`, `s11_at_plane.magnitude` keep the values they have.

### 3.4 The gate

**No acquisition begins until the theory engineer has reviewed this text and both changes in §3.1 and §3.2,
and the answers in §13 have been given.** The emitter change is code, and code is where a preregistration quietly
stops being one: a change made after the freeze to "just publish one more field" invalidates the freeze (§11)
unless it is filed as a v2-style text first.

## 4. Independent method 1 — Z0 from the forward wave inside the line

### 4.1 What is measured, and what is not

Not a new solver and not a new physics model. Two steps, in order:

1. **Re-analysis of records that already exist.** `s11.station_phasors` publishes complex `v` and `i` at every station
   (`v_re`/`v_im`, `i_re`/`i_im`, positions in `x_m`), and `beta_used` is the β the record itself used. A forward-wave
   estimator can be applied to those inputs *without a new run* — the amplitudes are recoverable by a least-squares
   fit at the published `beta_used`, or read directly once §3.1 lands.
2. **One load-free run, under the new block of §3.1.** The load-free configuration is where the forward wave is
   cleanest: no load to reflect, so `B_V ≈ 0` and the fit's two-wave degeneracy is a *diagnostic* rather than an
   input. The twin path (`--with-twin`) already produces this configuration and already writes `station_phasors` for
   the twin (`evidence/termination/run_build_A.py:3546`), so step 2 is a twin run with §3.1's block enabled — not
   a new run mode.

### 4.2 Why it shares no assumption with the four

The four of §2.1 each rest on one of: a quasi-static capacitance (#1, #2), a 2-D separability plus a power
normalisation (#3), or a two-wave decomposition with a plane reference (#4). The forward-wave estimator uses none of
them: no capacitance, no power normalisation, no reflected wave, no de-embedding, and no reference plane to be
referred to — Z0 is the ratio of the forward voltage amplitude to the forward current amplitude of one travelling
wave, which is plane independent *because* there is only one wave. β enters only as the fit's phase model, and the
estimator is insensitive to it to first order (a wrong β redistributes amplitude between `A_V` and `B_V`; with `B_V
≈ 0` there is nothing to redistribute it into).

That is an argument, not a proof, and two objections are live. First, it reuses `fit_station_impedance`, which is the
code of estimator #4: the *code* is shared even though the *assumption* is dropped. Second, it exists only in a
load-free configuration on a different mesh (the twin artefact `evidence/termination/build_A_50ohm_twin_p51.json`
carries `cells` = 335,808 against the loaded record's 289,168), so it is not a like-for-like substitution, it is a
measurement of a different problem instance. §13 asks the theory engineer to rule on whether that is independence
or a fifth copy.

### 4.3 Estimator definition and the gates it must pass

- **Estimator.** `Z0 = A_V / A_I` from `emfit/ports.py` `fit_station_impedance(x, v, i, beta, sigma_beta)` applied to
  the load-free record, with `x` = `s11.station_phasors.x_m`, `v`/`i` from `v_re`/`v_im` and `i_re`/`i_im`, and `beta`
  = the record's own `beta_used` for that run. Reported with `reference_plane`, `z0_sigma_stat`, `z0_sigma_beta`,
  `z0_sigma_total` as `StationFit` defines them.
- **Station admission.** The stations are those `_station_fit_selection` returns (`fit_selected` in the record). No
  station is added or dropped by hand, and no window is narrowed to improve the answer — `--ms-x-window` is fixed at
  freeze (§11) and its value is part of the run matrix.
- **Fit-residual gate.** A `z0` is admitted only if `residual_v` and `residual_i` are within the frozen tolerance (§10
  item 9) **and** `mode_consistency_residual` = `|gamma_i + gamma_v|` is small. The last is the gate that
  matters: `emfit/ports.py` states it is "the number to read before believing `z0` at all". A record that fails it is
  reported as failed, not averaged in.
- **Reflection gate.** `|gamma_v|` from the same fit must be consistent with a load-free line at the noise level of
  the fit. A twin whose `|gamma_v|` is not small has a PML return in it and its `z0` carries that return; the campaign
  reports the size of the return rather than subtracting it.

### 4.4 Cross-check by one further closed form

The mirror of the gate in §4.3 is a **cross-check, not a resolution**: one additional closed form for Z0 at w =
3.2 mm, h = 1.6 mm, ε_r = 4.4, converged at that cross-section (refinement shown, not asserted), and drawn from a
family that is neither `emfit/microstrip.py` nor `emfit/quasistatic.py`. The queue's own option list names the same
requirement ("a third closed form converged at w = 3.2 mm, h = 1.6 mm, ε_r = 4.4").

**This document does not identify that third form, and will not pretend to.** `emfit/quasistatic.py` `z0_eps_eff` is
powerful but it is the *same quasi-static family* as `emfit/microstrip.py z0_eps_eff`, so it cannot play this role;
the agreement of the two is a check of one of them, not a third opinion. Selecting and converging the third form is
one of the questions in §13. If none is selected, the cross-check is absent, and the campaign reports M-Z0 with
only its own internal gates.

### 4.5 What this method cannot see

Everything shared: the same solver, the same mesh family, the same material assignment, the same station extraction,
the same PML. A forward-wave Z0 that agrees with a closed form is evidence that the *extraction* is coherent, not that
the *solver* is right. If the mesh is wrong, or `ε_r` is applied on the wrong edges, or the station voltage is a
path integral over a path that is not the mode's, all of it is invisible here and invisible to the closed form too,
because the closed form never sees the field. §8.1, class 3 states the consequence.

## 5. Independent method 2 — the port reflection from a known far-end termination

### 5.1 The error model, in words

The measured port reflection is not the device's; it is the device's seen through an unknown launch. Write the chain
as three blocks in series: an unknown launch error two-port, the line under test, and a termination whose reflection
is known exactly (§3.2: −1 for a PEC short at the modal voltage). Two measurements are available — the reflection at
the port, and the reflection with the termination replaced or the line lengthened — and the unknowns of the launch are
common to both. The line's own β and Z0 appear as a propagation factor that multiplies through the product of the
*same* two reflections, so the pair of measurements determines the launch reflection without β or Z0 ever being known
separately: they cancel in the ratio, given the known termination. That is the whole of the method, and it is why the
termination has to be exactly known rather than merely small.

### 5.2 Two candidates. Both are candidates; neither is chosen here

**(a) Frequency-domain calibration with a known short at two or more line lengths.** Run the known-short configuration
at two or more values of `--n-line`, and solve the launch unknowns from the over-determined system. **The unknown
count**: the launch error two-port contributes four real numbers at the single frequency (a complex reflection plus a
complex transmission, since it is a two-port at one frequency); the short contributes one unknown offset per length
(where the short actually sits, in the modal phase reference). **This document has not done that algebra and will not
present a number as if it had.** The minimum number of standard runs follows from the unknown count less the equations
each run supplies, and **the reviewer must re-derive it before the run matrix of §9.1 is frozen**; the matrix is
written with the count that derivation is expected to produce, and is provisional on it. If the derivation asks for
more lengths than the matrix lists, the matrix is extended before freeze, not during execution.

**(b) Time-domain separation of incident and reflected pulses at one station.** Capture a short pulse at a single
station and separate the incident from the returning pulse in time. **Why it is attractive**: no β, no Z0 and no
de-embedding appear anywhere in it — the ratio of the two pulse amplitudes at one station is the reflection seen from
that station, and the launch is common to both. **Why it is not free**: it assumes the two pulses are separated in
time at that station (true only if the line is long enough relative to the pulse), and it assumes the sampled quantity
is proportional to the line voltage over the band the pulse occupies. It also needs a **time series at a station,
which the emitter does not currently write**: `s11.station_phasors` is a single-frequency phasor set, and
`--dump-fields` writes npz frames (`ez_ycut`, `ez_xcut_near`, `ez_xcut_far`, `frame_time_s`, `volume_e_abs`) rather
than a station time series. Whether any other tool in the tree dumps one is **`UNVERIFIED`**. Candidate (b) therefore
implies a third emitter change, and is listed here as a candidate on that understanding.

### 5.3 Assumptions, listed separately because they fail separately

For (a): that the launch error is **linear and time-invariant at the frequency measured**; that two lengths share the
same launch (a launch that changes with `--n-line` destroys the cancellation); that the PEC short is exactly −1 **for
the mode that is measured**; and that the short's evanescent, fringe content near the wall is either negligible at the
measurement plane or identical between runs, so it cancels in the ratio. An evanescent fringe at a PEC short is a real
effect and it is not zero: the short is exact for the propagating mode's voltage, and the field within a fraction of a
height of the wall is not one mode. The method's correctness rests on the fringe being *common* to both measurements,
not on its being absent; if the fringe differs between the two lengths, the cancellation fails silently.

For (b): that the pulses are temporally separable at the station used; that the station sample is proportional to line
voltage over the pulse band; that the termination is exact in the same sense as above; and that no dispersive tail
from the launch overlaps the returning pulse.

Both: that the load-free/PEC-short configuration does not change the launch, and that the mesh used for the short runs
resolves the wall (the short is a boundary condition on a staircased metal edge, and a one-cell short is not a short).

### 5.4 What is explicitly not claimed

No claim that either candidate is implemented today; no claim that either is accurate enough to settle a 45 % dispute;
no claim that the port reflection this campaign would report is the number the register should quote — that is a
ruling (§13). No claim that a PEC short on a staircased edge is a PEC short until the mesh is shown to resolve
it.

## 6. Reference planes

The dispute named in C2 is a plane statement, not a bookkeeping one: the two estimators "agree exactly at the cut
plane and disagree by 45 % at the port" (`docs/design/decision_queue.md:133`). A campaign that reports a single "port
reflection" without naming the plane at which it is defined therefore cannot, on its own evidence, be said to have
addressed DR-62. Every quantity in this protocol carries a plane, and the plane is part of the quantity's name.

### 6.1 The plane catalogue

| Tag | Plane | Where it is fixed in the artefact | Registered by |
|---|---|---|---|
| "P-CUT" | the cut/launch plane at the port column | `geometry.ix_port`; `s11_at_plane.plane_index` (= 51 in `build_A_50ohm_p51_plane.json`) | `s11_at_plane.basis`, `gamma_plane` |
| "P-PORT" | the port reference plane, P-CUT moved by a declared de-embed distance | `s11.deembed_distance_m`, `s11.basis` | `s11.magnitude`, `s11.phase_deg` |
| "P-STA" | the station-fit plane (centre of the V/I station window) | `line.station_fit_span_m`, `run.station_fit.span_m`, `line.station_fit_cells` | `line.z0_re`, `line.z0_im`, `StationFit.reference_plane` |
| "P-S21" | the through plane pair | `s21.planes_m` (= `[0.0032, 0.0204]`), `s21.plane_policy`, `geometry.s21_plane_index` | `s21` raw and de-embedded pairs |
| "P-LOAD" | the physical load plane | `--load-at-mm` (default 20.0) | the run matrix labels (§9.1) |
| "P-WALL" | the far-end termination wall | not a numeric key today — a run property, not an output | method 2 (§5) only |

### 6.2 Rules

1. No number is reported without its plane tag. A bare "Z0" or "S11" in any output of this campaign is a defect, not
   an abbreviation.
2. Estimation happens at the plane where the estimator is defined. Z0 from the forward wave is a P-STA quantity; the
   load-free decay is a P-S21/P-WALL quantity; the short-circuit reflection is a P-CUT quantity by construction,
   because the ratio in method 2 is formed where both runs are sampled.
3. Any change of plane is a separate, declared, counted step: a phase rotation by the declared distance with the
   declared `beta`, and with the plane-change term carried in the uncertainty budget (§8) rather than dropped. The
   rotation is exact only for one non-dispersive mode over the interval; where the artefact's own `beta_two_wave`
   differs from `beta` by more than the declared tolerance, the change of plane is refused rather than performed.
4. P-CUT → P-PORT is *given* by the tool (`deembed_distance_m`), so this campaign does not choose it; it is inherited,
   and therefore inherits whatever plane convention produced the 45 % spread. That is stated, not fixed.
5. The two methods are compared only after both are taken to a common declared plane, and the comparison is reported
   at two planes (P-CUT and P-STA) so that the comparison itself is visible as plane-dependent.

### 6.3 What the planes do not settle

Nothing here decides which plane the register should quote. It makes the choice explicit and movable; the choice is a
ruling (§13, Q3).

## 7. Raw capture and retention

### 7.1 The rule this protocol inherits verbatim

`docs/handover/te_review_campaign_b_closure_request.md` §8: "Before any run is executed, a retention manifest is
committed to the tree. The manifest lists every artifact the run will produce (dumps, logs, manifests, verifier
output), each with a content-describing hash (sha256 of the expected output shape, or a post-run sha256 with a pre-run
committed schema). The run may not be declared complete until every artifact in the retention manifest exists in the
tree and matches its hash. Missing artifact = failed run, not "we'll find it later"." Together with ruling requirement
6, "Mandatory preservation of raw arrays, run logs, manifests and hashes", this fixes the capture contract before any
flag is chosen.

### 7.2 What must be captured, per run

1. The run's own JSON artefact, unedited, including the arrays already present: `s11.station_phasors` (`x_m`, `js`,
   `v_re`, `v_im`, `i_re`, `i_im`, `fit_x`, `fit_selected`, `beta_used`, `beta_one`, `beta_two`, `deembed_distance_m`,
   `note`), `s21.raw_*`, `line.*`, `geometry.*`, `meta.wall_total_s`, `meta.peak_rss_mb`. These are the V/I samples
   the Z0 fit consumed; a Z0 without them is an assertion, not a measurement.
2. The run's log and the retention manifest row, with the sha256 of each artefact as produced. A `--with-twin`
   invocation produces **two** artefacts — `<stem>.json` and `<stem>_twin.json` (`run_build_A.py:58`) — and both are
   listed in the manifest; a manifest that names only the loaded half has already lost the load-free run.
3. The command line as issued, and the resolved flag values, so that "which far-end termination was in this run" is
   recoverable from the tree and not from memory.
4. Any field or edge dump produced by `--dump-fields` / `--dump-load-edges`, if used.

### 7.3 Capture hazards that must be closed before run 1

- `*.npz` is ignored at `.gitignore:66`, and `temp/` is ignored (recorded at `.gitignore:36` in the closure request).
  A dump written as `.npz` or under `temp/` is silently absent from the tree and the retention rule is violated
  without any error. Two acceptable closures: capture as JSON under `evidence/`, or add a narrow exemption beside the
  existing ones (`tests/data/*.npz`, `artifacts/reference_sim_volume.npz`, `evidence/c6_mesh/**/*.npz`). This is a
  declared decision made before the run, not a discovery after it.
- No tool in the tree is known to dump a *station time series* (UNVERIFIED). If none exists, point 1 above is
  satisfied by the phasor arrays at the fitted frequency only, and the campaign must say so: the Z0 fit is then
  reproducible at one frequency, not across the pulse band that method 2 relies on. This is the largest gap between
  what this protocol asks for and what the tree can currently emit.
- Whether the emitter passes `alpha` and `sigma_beta` into `fit_station_impedance(x, v, i, beta, sigma_beta=None,
  alpha=0.0)` (`emfit/ports.py:1508`) is UNVERIFIED; `line.sigma_beta_from_curvature` is present, which suggests
  `sigma_beta` is populated, but the call site was not inspected. If either is left at its default, `z0_sigma_total`
  is understated and §8 must treat it as a lower bound.

## 8. Uncertainty treatment

### 8.1 Three classes, reported separately, never as one sigma

1. **Statistical** — `StationFit.z0_sigma_stat`, from the fit residuals (`residual_v_stations`, `residual_i_stations`,
   `mode_consistency_residual`). This is the only class the tool computes end-to-end.
2. **Beta / curvature** — `StationFit.z0_sigma_beta`, fed by `line.sigma_beta_from_curvature`. It is a sensitivity of
   the fit to the propagation constant, not an uncertainty of `beta` itself.
3. **Model form** — not in the tool. Its empirical size is the inter-estimator spread the register records for DR-58
   (`docs/design/decision_queue.md:123`, "four estimators, 27 % spread"). This campaign does not assume that spread
   away and does not assume it persists; it *measures* the spread among the estimators it can run under one locked
   configuration and reports it as the model-form class.

### 8.2 Rules

- `z0_sigma_total` is reported and is explicitly labelled a lower bound: it combines classes 1 and 2 only, and class 3
  is known to be the largest of the three.
- No quadrature sum across classes unless independence is argued. Classes 1–3 are not independent: the same `beta`
  enters the fit and the plane rotation; the same mesh error enters the model-form spread and the decay rate.
- A ratio (method 2) carries the difference between the two runs' launch content as its own uncertainty term. The
  cancellation is exact only if the launch is identical; the declared uncertainty is therefore the measured difference
  of the two launches, and zero is not an admissible value for it unless two runs at the same configuration are shown
  to be bit-identical.
- Step sensitivity is taken from the ladder, not assumed: `evidence/termination/build_A_convergence_p51.txt` shows
  |S11| moving 1.1e-3 from 2400 to 4800 steps and 9.1e-6 from 4800 to 9600 (converged), while |S21| is non-monotonic
  (0.7617054 → 0.7633935 → 0.7626005, a 2.2e-3 band) and is therefore **not** settled at these settings. The
  transmission-side quantities of this campaign inherit that unsettled band; the reflection-side ones do not.
- Every reported quantity carries: value, plane tag (§6), the three class sizes, and which of them are bounds.

## 9. The run matrix and its cost

### 9.1 Matrix

Six invocations — eight FDTD runs, because M1 and M4 each run the line twice — and per invocation one log and one
retention-manifest row naming every artefact it produced. Every run is issued with `--out`, `--label`,
`--load-at-mm`, `--s21-plane-index`/`--s21-plane-col`, `--ms-x-window` (resolved value `10.4 20.0`, millimetres — the
library's own `x_first`/`x_last`, `emfit/studies.py:1201`), `--nsteps`, `--mem-ceiling-mb` and `--wall-limit-s` given
explicitly — no defaults are relied on.

| Run | Purpose | Configuration | nsteps | cells | est. wall (s) |
|---|---|---|---|---|---|
| M0 | self-test: does the harness reproduce the reference artefact's keys and summary line | `--load-ohm 50`, `--nsteps 2400` | 2400 | 289168 | 80.0 |
| M1 | method 1a: load-free forward-wave decay and phase | `--with-twin`, `--nsteps 2400` | 2400 | 335808 (twin) | 167.6 |
| M2 | method 2a: known short, length L | far-end PEC short, `--nsteps 2400` | 2400 | 289168 | 80.0 |
| M3 | method 2a at the second step count (step sensitivity of the ratio) | as M2, `--nsteps 4800` | 4800 | 289168 | 148.8 |
| M4 | method 1a at the second step count | as M1, `--nsteps 4800` | 4800 | 335808 (twin) | 324.0 |
| M5 | method 2b: known short at a second line length (cancels launch) | as M2, `--n-line` changed | 2400 | 289168 (UNVERIFIED) | 80.0 |

`--with-twin` is not a separate run of the line: it adds ONE extra FDTD run of the same line with the load taken out
(`evidence/termination/run_build_A.py:41`), written beside the loaded artefact as `<stem>_twin.json` (line 58), and
the invocation's `--wall-limit-s` budget is the whole process (line 55). M1 and M4 above are therefore quoted at the
cost of the **invocation**, loaded half included, and each writes two artefacts. A `--twin-only` switch would remove
the loaded half (~45 % of M1 and M4); it is not proposed here, because it is a code change beyond §3 and would need
its own authorisation.

### 9.2 Cost arithmetic

Rates are taken from the banked ladder, not invented. `evidence/termination/build_A_convergence_p51.txt` (289168
cells, loaded run): 80.0 s / 2400 steps = **0.0333 s/step**, 151.4 s / 4800 steps = 0.03154 s/step and 296.5 s / 9600 =
0.03089 s/step. The 2400-step rows are costed at 0.0333 s/step and the 4800-step rows at **0.031 s/step**, the rate the
4800- and 9600-step ladder rows agree on: where the ladder has a row at the row's own step count it is used, rather
than the 4800-step rate extrapolated down to 2400.
The twin configuration is larger (335808 cells) and has its own banked rate: `build_A_50ohm_twin_p51.json`,
`meta.wall_total_s` = 87.6365 s / 2400 = **0.0365 s/step**. Per run: loaded 2400 = 2400 × 0.0333 = **80.0 s** (the banked 2400-step value is 80.0 s); loaded 4800 = 148.8 s;
twin 2400 = 2400 × 0.0365 = 87.6 s; twin 4800 = 175.2 s. Per invocation: M0 = 80.0 s; M1 = loaded 80.0 + twin 87.6 =
**167.6 s**; M2 = 80.0 s; M3 = 148.8 s; M4 = loaded 148.8 + twin 175.2 = **324.0 s**; M5 = 80.0 s. Sum = 80.0 + 167.6 +
80.0 + 148.8 + 324.0 + 80.0 = **880.4 s ≈ 14.7 minutes** of compute for the whole matrix.

Two honesty notes on that figure. First, the rate is machine-dependent: the loaded 2400-step p51 run banked
`meta.wall_total_s` = 40.957 s = 0.0171 s/step, roughly half the ladder rate, so the ladder-derived budget is
conservative by about 2× against that run (80.0 s against 40.957 s) and not conservative at all against a slower host. Second, the budget is
compute only. Memory: the ladder peaks 309.6 MB at a declared `--mem-ceiling-mb 480`, and `build_A_50ohm.json` records
`meta.peak_rss_mb` = 368.34. The script's defaults are `WALL_LIMIT_S_DEFAULT = 1400.0` and `MEM_CEILING_MB_DEFAULT =
2000.0` (`run_build_A.py:139-140`), and a 2 GB default ceiling is not a ceiling — it is the absence of one. The
campaign therefore declares 1400 s and 480 MB explicitly on every invocation. The ceiling is per-process, so it must
hold for both halves of an M1/M4 invocation: the largest single invocation is 324 s, 23 % of the wall ceiling. The
authorised envelope is 2× the computed total, 1760.8 s ≈ **29 minutes**, which covers one honest repeat of any
single row **at the same, already-frozen settings** — same ceiling, same flags — without a fresh ruling: a repeat
changes no parameter, which is the only reason it is covered. A run at a raised ceiling, or with any changed flag, is
a new run, is not covered by this envelope, and needs a fresh ruling (§10 item 1, §13 Q5). Anything beyond that
envelope is a new request.

## 10. Stop conditions

Each is stated with the action taken when it triggers, fixed before any data exists.

1. **Wall or memory ceiling hit.** The run is failed; its partial artefact is retained and labelled failed; it is
   *not* re-run at a raised ceiling without a ruling (§13, Q5); the same-settings repeat §9.2 pre-authorises is not a
   raised-ceiling re-run and is unaffected by this stop. No silent re-runs.
2. **Reflection route unconverged.** If |S11| moves by more than 1.1e-3 between the two step counts of M2/M3 — the
   movement already observed in the ladder between 2400 and 4800 — the reflection route is declared unconverged and no
   reflection value is quoted, at any plane.
3. **Station fit under-determined.** `_station_fit_selection` (`emfit/studies.py:2420`) drops load-column stations and
   refuses to drop below 4 stations; if the selection returns fewer than 4 usable stations on a load-free or shorted
   run, no Z0 is reported from that run.
4. **Model-form spread not reduced.** If the spread among the estimators runnable under one locked configuration is
   not smaller than the 27 % already on the register (`docs/design/decision_queue.md:123`), DR-58 is not narrowed by
   this route and the campaign reports that as its result.
5. **Methods disagree beyond budget.** If the two independent methods disagree at the common plane by more than the
   sum of their declared budgets, the campaign reports the disagreement and stops. It does not choose a winner and it
   does not average them.
6. **Retention incomplete.** A missing artefact or a hash mismatch is a failed run (§7.1), not a footnote.
7. **Plane change refused.** If `beta_two_wave` and `beta` disagree beyond the declared tolerance over the de-embed
   interval, the change of plane is refused and the comparison is reported only at P-CUT (§6.2).
8. **Scope creep.** If any change outside §3's gated list turns out to be necessary, the campaign stops and escalates.
   A run is not justified after the fact by the document that needed it: "No run may be justified retrospectively by
   the successor document" (`docs/design/te_ruling_2026_12_11_campaign_b_r1_r10_and_c12_authorisation.md:43`).
9. **Fit residual above tolerance.** A station fit whose `residual_v` or `residual_i` exceeds **1e-3 relative** is a
   failed row: the row halts there, and its `z0` is not admitted, not averaged in and not quoted (§4.3). The value
   is proposed here and is settled at the §11 freeze; it is a stop on fit quality, not a threshold on a physical
   quantity (§1.3, item 4).

Corollary, stated as a stop condition in its own right: **the matrix in §9.1 is closed at freeze.** A row added after
results are visible is a new protocol.

## 11. Freeze and hash

The text is frozen by sha256 over the file bytes as committed. The freeze record — kept in the tree beside the runs —
fixes, at minimum: (a) this file's sha256 and line count; (b) the resolved value of every flag in §9.1, including the
`--n-line` value for M5; (c) the retention-manifest schema (§7.1); (d) the estimator list and the wrapper that runs
it, at file-and-line granularity; (e) the ceilings (1400 s, 480 MB) and the 2× envelope; (f) the plane tolerance of
§6.2 rule 3.

Amendments are a new version of this file with a diff and a reason committed *before* the affected run. Post-freeze
edits to this text, and post-run edits to §10, are prohibited (§12). The freeze does not assert that the protocol is
correct; it asserts that the protocol is the one that was executed.

## 12. Prohibitions

1. No run before the freeze record exists.
2. No run justified retrospectively by the document that motivated it (R10, quoted above).
3. No re-running a row to obtain a preferred number; no adding steps until two methods agree.
4. No changing an estimator, a plane, a tolerance, or a stop condition after results are visible.
5. No quoting `z0_sigma_total` as *the* uncertainty (§8.2), and no number without a plane tag (§6.2).
6. No fifth Z0 estimator, and no re-tuning of the four (`emfit/microstrip.py`, `emfit/quasistatic.py`,
   `emfit/mode2d.py mode_z0_from_power`, `emfit/ports.py StationFit.z0`) under this protocol.
7. No capture via `.npz` or `temp/` (§7.3), and no artefact that exists only on the operator's disk.
8. No code change outside §3's gated list, and no code change at all after M0 without a new freeze.
9. No claim that agreement between the two methods *resolves* DR-57, DR-58 or DR-62; only a TE ruling does that.
10. No treatment of a closed power budget as validation of the load model, or of the load model as validation of the
    budget: they are the same dispute seen from two ends (DR-57, `docs/design/decision_queue.md:139`, missing
    11.5–13.7 pp).
11. `host_bash` is not granted to this work item and is not used; no run is executed outside the container.

## 13. Questions for the TE

Each is answerable before the freeze, and each answer changes the protocol rather than the results.

**Q1 — Authorise §3?** The independent Z0 route and the independent port-reflection route both need code that does not
exist (a far-end termination switch, a PEC short, a load-free configuration). Recommendation: authorise §3 as a gated
prerequisite, since the queue names exactly these two routes as prerequisites
(`docs/design/work_item_2026_12_12_host_measurement_campaign.md`). A "no" means the campaign cannot start and the work
item stays NOT STARTED.

**Q2 — Is `--load-ohm 0` a known short?** Whether the flag accepts 0 Ω is UNVERIFIED. If it does not, method 2 needs a
boundary-condition short (M2–M5 all change). Recommendation: require a PEC boundary condition, not a zero resistor,
because a 0 Ω lumped element is a numerical limit, not a wall.

**Q3 — Which plane does the register quote?** P-CUT and P-PORT differ by the tool's own `deembed_distance_m`, and the
45 % is a plane-dependent statement. Recommendation: register quotes P-PORT with the P-CUT value adjacent and both
tagged, so that the disagreement is visible in the register rather than hidden in a convention.

**Q4 — Is the Z0 target a value or a spread?** DR-58 is a 27 % spread among four estimators. Recommendation: the
success criterion is that the spread under one locked configuration falls below the register's 27 %, and the campaign
is permitted to report that it did not.

**Q5 — Is the ≈29 minute envelope authorised?** Including one honest repeat of any single row at unchanged
settings. Confirm this distinction: a repeat at the same frozen ceiling is covered, a run at a raised ceiling is not
(§9.2, §10 item 1). A "no" means a stop on ceiling contact is a permanent failure of that row.

**Q6 — Is station time-series capture required?** No tool is known to dump one (UNVERIFIED, §7.3). Requiring it is a
scope increase ahead of the freeze and must be authorised as such.

**Q7 — Is DR-60 in scope?** The work item's `Bears on` row names DR-57, DR-58 and DR-62. A search of the Python and
shell trees for `DR-60` returns zero hits, so nothing in the code claims to address it; this protocol does not either,
and says so rather than leaving the omission implicit.
