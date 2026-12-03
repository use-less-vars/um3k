# System-engineering mapping of the v6 capability gates, part 1

Status: analysis document. Supersedes nothing. Part 1 of 2.

This maps the ten capability gates `C1`..`C10` of
`docs/prereg/prereg_pulse_reflection_v6.md` (gates at `:675-846`, closing rule at
`:848-851`) onto items 2-6 of `docs/handover/se_brief_v6.md`: item 2 input/output
data; item 3 automated tests and retained evidence, i.e. for each gate the runnable
artefact that would constitute its acceptance test and whether it exists today; item 4
dependencies; item 5 provenance and versioning; item 6 independence from the Route C
estimator. Item 1 of the brief (code components per gate) is **not** repeated: it is
delivered in `docs/analysis/capability_map_v1.md`, cited throughout by section and
line anchor rather than re-derived.

Scope limits, because they are load-bearing. **No gate is marked passed** — nothing
here records or implies that any of `C1`..`C10` has been satisfied, tested, run or
measured. **No capability is claimed** — this states what data a gate would need, what
runnable artefact would accept it, and what that artefact must print; it does not
state that such data or artefact exists. **Every "exists today?" answer is empirical**
against the tree read here; where a file or symbol was searched for and not found the
answer is written `NOT FOUND` rather than inferred. **No number is invented** — every
constant below is quoted from a source named in §5.1 with its anchor, and where a
number was needed and absent the gap is recorded as a gap. **Git-independent** — this
was written and checked without invoking git (the container has no git binary), and
all commit identifiers quoted are quoted from other documents, not re-read (§5.2).

---

## 0 How to read this

Three state words, not interchangeable. **SOFTWARE state** asks whether a runnable
artefact exists that takes the gate's declared input, prints the gate's declared
output, and exits with a verdict. A gate in SOFTWARE state "exists" or "is built" — an
engineering fact about this repository, and it can be true while the physics behind it
is wrong. **MEASUREMENT state** asks whether a record has been acquired that satisfies
`prereg_pulse_reflection_v6.md` §8: paired probes per station plane, the incident
waveform as launched with its launch step index, the full settle length, the window
definition in samples, `dt` / `f_pulse` / solver settings with the commit, and a noise
and repeatability characterisation. **PHYSICAL state** asks whether the capability the
gate names has been demonstrated on that eligible record, under a stated bound, with
the bound's coverage named — and only PHYSICAL state licenses a physical claim.

The order is strict: SOFTWARE can exist with no MEASUREMENT, MEASUREMENT can exist
with no PHYSICAL result, and no amount of SOFTWARE moves a gate to PHYSICAL. That is
the brief's closing architecture rule in the prereg's words at `:848-851`: passing a
software test must not automatically mark a physical measurement capability as
validated, and neither may be reported as a physical result. So "the artefact exists"
means SOFTWARE and nothing else, and "NOT FOUND" is also a SOFTWARE statement — it
does not mean the capability is absent, only that nothing in the tree would currently
demonstrate it.

The consequence that matters is that a gate may pass its acceptance artefact and
license nothing. `C1`'s artefact, written this week, would check that a synchronised
`V` and `I` at one plane return the closed-form impedance inside a pre-declared
complex bound; if that passed on a synthetic case, `C1` would be in SOFTWARE state and
would still license no `Gamma` on any real record, because the licence `C1` grants
(`Gamma = (V - Z0 I)/(V + Z0 I)`) is a licence to compute on records meeting §8, and
no such record was found. Read §1 for what data a gate needs, §2 for whether anything
could consume it, and read neither as evidence about the physics. Where the prereg
states a dependency in §12 this document records the edge and the prereg's reason, and
marks contested status separately (§3.2).

---

## 1 Data requirements, per gate

Each subsection gives the input record(s) acceptance consumes; whether such a record
exists today and where the nearest producer is; the output and where it would be
stored; the smallest recorder or artefact change making the input obtainable, with its
code site; and what the gate does not license. Code anchors are those established in
`docs/analysis/capability_map_v1.md`, which read the modules directly; cited, not
re-verified.

One cross-cutting fact, stated once: the pulse capture path records **voltages only**.
The recorded quantity is an `E_z` sum, the pulse record is shape `(3200, 4)` in raw
field units with no `H` component and no current (`run_pulse.py:1634`; capture class
`:1586-1606`, per `capability_map_v1.md`). Currents exist on the continuous-wave path —
`plate_current` on `H`, `studies.py:4084-4085`, accumulated `:4293` — but that is a
different path from the one producing the pulse records the campaign is about. Where a
gate below needs a current, nothing the pulse path writes satisfies it.

### 1.1 C1 — synchronised V and I at one plane (`:675-692`)

**Input record.** One record carrying, at the *same* plane and on the *same* time base,
a voltage sample and a current sample, plus the plane's position and the record's time
origin. The gate is explicit that it must be one plane and that the samples must be
synchronised; it licenses `Gamma = (V - Z0 I)/(V + Z0 I)` and nothing else.

**Exists today?** `NO`. The pulse path writes voltage only (`run_pulse.py:1634`); the
nearest current producer is `plate_current` on `H` (`studies.py:4084-4085`,
accumulated `:4293`), which belongs to the continuous-wave driver. No record pairs a
voltage and a current at one plane on one time base: `NOT FOUND`.

**Output and storage.** A complex impedance per sample or window inside a pre-declared
complex bound, with the bound's coverage named (prereg §9). The array would live in
`tools/host/<study>/out/`, which `.gitignore:52` (`tools/host/*/out/`) excludes, with a
small text criterion table committed per `tools/host/sparse-probe/.gitignore:1-4`
(§5.3).

**Smallest change, and where it attaches.** A second accumulator beside the `E_z` sum
at `run_pulse.py:1634`, integrating `H` around a contour at the same station plane and
written with an identical time axis. A recorder change, not a physics change: the
accumulation exists in `plate_current` and can be lifted. It does **not** give a
qualified `I` — qualifying it is what `C1` is for, so the change produces an input, not
the gate's result. **Does not license** cross-plane probes, a different stencil width,
or any constant reconstructed without the launch at the recorded time origin
(`:675-692`; phase reference pinned by §10.2 to step 0 of the run id).

### 1.2 C2 — modal impedance definition, cross-section, sensitivity (`:694-709`)

**Input record.** One `C1`-qualified record (the `V`, `I` pair) **plus** the `Z0`
definition to be used and the cross-section over which it is defined. Acceptance is a
two-value comparison: `|Gamma|` computed twice, once per candidate `Z0`, with the shift
`d|Gamma|/dZ0` as a complex bar.

**Exists today?** `PARTIAL`, and the partiality is the point. Two non-identical `Z0`
definitions are in the tree — `modal.py:61-68` and `modal.py:254-259`, giving `64.3839`
and `66.4084`, a 3.06% gap (`capability_map_v1.md`) — so the two candidates exist as
numbers. What does not exist is any call site applying a `Z0` to a travelling-wave
decomposition: `ports.py:681` (`travelling_waves`) is two-plane and **voltage-only**,
needing `beta` and not `Z0`, and no caller applying `Z0` to it was found. `Z0` is thus
not established as a value anywhere in the code, only as two competing formulas —
precisely the situation the gate exposes.

**Output and storage.** Two `|Gamma|` values keyed to their `Z0` definition, their
difference, and `d|Gamma|/dZ0` as a complex bar; array in `out/`, criterion table in
`evidence/`.

**Smallest change.** None on the recorder side — `C2` inherits `C1`'s record. The change
is analytical: one module call taking the `C1` pair and a `Z0` selector over the two
admissible values from `modal.py:61-68` and `:254-259`, so both values and their
difference come from one code path instead of two hand-run scripts. **Does not license**
any `Gamma` whose `Z0` is unnamed, and therefore any comparison of two `Gamma` values
produced under different implicit definitions.

### 1.3 C3 — local separation against a known synthetic Gamma (`:711-727`)

**Input records.** Two families. (a) Synthetic records with a **known** `Gamma`: the
gate names three cases — `Gamma = 0`, `|Gamma| = 1` with known phase, intermediate — and
requires them reported **separately**. (b) A record carrying the incident waveform as
launched, because §8 makes that an eligibility condition and the gate excludes
separation on a record whose incident waveform was never recorded.

**Exists today?** `PARTIAL`. Separation machinery exists as `ports.py:676-760`, and
there are three *non-identical* decompositions rather than one — `modal.py:470-494`
(exact, not fitted, yields an `eta_eff`), `ports.py:681` (two-plane, voltage-only, needs
`beta`, no `Z0`), and the v6 §4.2 form (needs `Z0`) — per `capability_map_v1.md` and
`docs/design/route_c_model_spec_v1.md` §1.3. What does not exist is **either** a
synthetic-truth harness feeding a known `Gamma` through any of them **or** a captured
record carrying the incident waveform as launched; both `NOT FOUND`.
`tools/host/pml-validation/run_s0_pecbox.py` de-embeds a wall `Gamma` through a two-wave
`fit_line` fit and is the nearest thing to a known-truth check, but its own `README.md`
states under "What a closed box does not prove" that it says nothing about a travelling
component; it is not a `C3` artefact.

**Output and storage.** `Gamma_loc(x_s)` per station plane, printed separately per
synthetic case with the known value beside the recovered one; case definitions and
recovered values in a committed text table under `evidence/`, arrays in `out/`. The
captured half needs an eligible record per §8.

**Smallest change.** On the synthetic side, a generator writing records in the shape the
capture path writes (`(3200, 4)`, raw field units), so the separation code sees the array
layout it will see in production — a harness that bypasses the record layout does not
test the recorder. On the captured side, the §1.1 recorder change plus the launched
waveform itself as a new array in the same file. **Does not license** separation on a
record whose incident waveform was not recorded, or where one of the two waves is too
small to separate (`:711-727`).

### 1.4 C4 — phase bias and uncertainty kept apart (`:729-747`)

**Input records.** (a) Synthetic records carrying a **fractional delay** whose value is
known, processed with *the picker the campaign intends to use*. (b) Real single-tone
records, which the gate says require a mandatory image-bias correction; the prereg names
`3.8879` degrees and a mean `2.4747` (`:729-747`).

**Exists today?** `NO` for the campaign picker. A search of `tests/` (131 files) found no
phase-picker acceptance test; `tests/test_demo_picker.py` is an HTTP / web-app
demonstrator picker test, unrelated to waveform phase picking. `capability_map_v1.md`
classifies the `C4` code as NOT BUILT. The nearest phase machinery is
`tools/host/pml-validation/alpha_bias_check.py` with `plane_voltage.py` — adjacent in
subject (bias), not a fractional-delay picker.

**Output and storage.** Per synthetic delay: estimated delay, bias between estimate and
truth, uncertainty as a separate quantity, and bias-corrected uncertainty against the
strictest admitted `T_beta` — `1.5960` steps peak-to-peak for 60-120 and `1.1171` if
18-60 is re-admitted (`:729-747`; the re-admission decision is an open item in §13 and is
not made here). Committed table (delay, bias, uncertainty, threshold, verdict) plus the
synthetic array in `out/`.

**Smallest change.** A synthetic generator with a known fractional delay, one picker
implementation, and a driver printing bias and uncertainty as separate columns. The
load-bearing constraint is that the picker must be the one the campaign intends: the gate
is a statement about *that* picker, so a placeholder produces a passing artefact that
answers a question nobody asked. **Does not license** reading solver reproducibility as
phase accuracy (`:729-747`): deterministic solvers reproduce, and reproducibility is not
accuracy — §9 makes the same point generally.

### 1.5 C5 — settle length, available window, truncation residual (`:750-767`)

**Input records.** The run's full record and its declared settle length. The prereg names
three settle lengths in steps — `10525`, `18506`, `18964` — and requires the available
window and a truncation residual with a bar printed alongside (`:750-767`).

**Exists today?** `NO`. No call site in the read modules prints a settle length, an
available window, or a truncation residual; `capability_map_v1.md` classifies the `C5`
code as NOT BUILT and the printing site is `NOT FOUND`. The line where `run_pulse.py`
fixes its run length was not determined in this session and is `NOT CHECKED` rather than
guessed; the module constants at `run_pulse.py:56` (`STUDENTS`) and `:59` (`ARM_PEC`) fix
the run topology and are the nearest anchors read.

**Output and storage.** Per run: settle length in steps, available window in samples (§8
makes the window definition in samples an eligibility condition), truncation residual
with its bar; committed table per run under `evidence/`, residual array in `out/`.

**Smallest change.** A reporting block at the end of the pulse driver emitting the three
quantities plus the window definition in samples into the run manifest. Cheapest gate in
the set in SOFTWARE terms — bookkeeping the run already holds internally and does not
write. **Does not license** using whatever window the run happens to provide, or silent
shrinking of the window to make a residual look small (`:750-767`).

### 1.6 C6 — propagation-constant qualification, Level 2 prerequisite (`:769-785`)

**Input records.** Two independent routes not passing through the referral record —
`beta` from two-plane phase progression, `alpha` from transmission or from a calorimetric
measurement — plus the referral record supplying the fitted `alpha_hat` they are compared
against. Every fit must print its degrees of freedom and its `chi2`.

**Exists today?** `PARTIAL`, and the partiality is a defect rather than a gap. `beta` is
fitted only **jointly** with `alpha`: `ports.py:861` (`fit_beta`) and the joint `alpha` +
`beta` fit at `ports.py:1001-1007` / `:1058` (`fit_line`). A joint fit is precisely what
`C6` forbids as evidence, because it cannot show which route constrained which
parameter. No `alpha` from an independent route was found. `capability_map_v1.md` records
a cross-reference mismatch between the `C6` gate text and the `G`-`gamma` notation as
defect D3.

**Output and storage.** `alpha_hat` from the referral record, `alpha` from the independent
route, `beta` from two-plane phase progression, and `dof` and `chi2` for every fit;
committed table per fit, fit curves in `out/`. The prereg names the record the gate is
aimed at refusing: a joint `alpha`-from-reflection-only fit reported as
`alpha_hat = -16.015911 ± 0.907628` m^-1 with `chi2/dof = 6.62634` on `dof = 1` against
`dof = 2` for the alternative (`:769-785`) — the gate exists to force that comparison
into the open.

**Smallest change.** Split the joint fit at `ports.py:1001-1007` (`fit_line`) so `alpha`
and `beta` are separately printable, and return `dof` and `chi2` from the fit rather than
logging them. The independent `alpha` route is a larger change: nothing in the tree
measures transmission or calorimetric loss. **Does not license** Level 1 (`:769-785`), or
the joint reflection-only `alpha` fit.

### 1.7 C7 — opt-in terminated-port source with a defensible R_src (`:788-800`)

**Input records.** A record from a source with a resistive termination whose `R_src` is
stated as a number with a physical basis and an uncertainty, plus a twin record from the
default perfect-electric-conductor source. The default must remain PEC.

**Exists today?** `NO`. No `port_impl` was found and no `R_src` symbol exists in `emfit/`
(`capability_map_v1.md`). A resistive edge *does* exist — `evolve.py:1-31` and the load
realisation at `studies.py:3242` via the `m_sigma` branch (`evolve.py:130`, `:509-512`) —
so the physical ingredient is present and the port abstraction exposing it as a source
parameter is not.

**Output and storage.** `R_src` with its bar and basis, the PEC-twin run, and the shift in
`|Gamma|` between the two; parameter set and shift table committed under `evidence/`,
both arrays in `out/`.

**Smallest change.** A source-model parameter threaded into the driver, consuming the
existing `m_sigma` branch and defaulting to PEC when absent so an unmodified run is
behaviourally unchanged; the twin-run requirement then costs one extra invocation rather
than a second code path. **Does not license** `R_src = 0`, a "matched" source asserted
without a physical basis, or quoting a `Gamma` before `C8` exists (`:788-800`).

### 1.8 C8 — direct measurement of source reflection at the port plane (`:802-815`)

**Input records.** A run with the source active, sampled by the `C1` probe pair at the
port plane.

**Exists today?** `NO`. It depends on `C1`'s synchronised pair (§1.1, not built) and an
active source with a stated `R_src` (§1.7, not built). No code site performing this
measurement was found: `NOT FOUND`.

**Output and storage.** The source reflection at the port plane as a directly measured
complex quantity, so source mismatch becomes its own correction term rather than a
residual; value and bar in a committed table, array in `out/`.

**Smallest change.** Composes out of §1.1 and §1.7 with no new physics: given a
synchronised pair at the port plane and a source with known `R_src` driving, the
measurement is `(V - Z0 I)/(V + Z0 I)` at the port plane with the source on. **Does not
license** inverting a fit residual to obtain the source reflection (`:802-815`) — the
gate's purpose is to replace that inversion with a measurement.

### 1.9 C9 — PEC control re-passed under the new instrument (`:817-830`)

**Input records.** A record from a PEC-terminated arm produced by the **new** instrument
(the `C1` pair), with the frozen control numbers printed alongside as context only.

**Exists today?** `PARTIAL`, and the partiality is a trap. Control machinery exists:
`run_pulse.py:2437` defines `CONTROL_LO`, `CONTROL_HI`, `CONTROL_SIGN`, `CONTROL_NEED` as
`0.80`, `1.25`, `-1`, `3`, and `control_gate` at `:2442-2449` compares against them. That
machinery enforces a control on the frozen arm; it does **not** re-measure the control
under a new instrument, which is what `C9` requires (`capability_map_v1.md`: PARTIAL). An
inherited control is not evidence, so the existing gate's pass or fail carries no `C9`
weight in either direction.

**Output and storage.** `|Gamma| = 1` and phase `= pi` re-measured on the PEC arm under
the new instrument with bars, and the frozen control numbers beside them labelled as
context; committed table pairing the two, each labelled, array in `out/`.

**Smallest change.** Re-express `control_gate` (`run_pulse.py:2442-2449`) so it *prints*
the measured control values and their bars instead of only comparing them to thresholds,
and drive it from the `C1` pair rather than the voltage-only path. The threshold constants
stay; what changes is that the numbers become visible. **Does not license** reusing the
frozen control as evidence, or reporting the control as a measurement result (`:817-830`).

### 1.10 C10 — PML validation against a known load over a stated band (`:832-846`)

**Input records.** Records of a known load over a **stated band**, with the instrument the
preceding gates qualify. The gate is gated behind `C1`-`C9` because the boundary residual
is measured *with* that instrument; a residual measured with an unqualified instrument
does not measure the boundary.

**Exists today?** `PARTIAL`, and the partiality is documented by its own author.
`tools/host/pml-validation/` contains `README.md`, `run.sh`, `run_s0_pecbox.py`,
`run_s1.sh`, `run_s1_pml.py`, `plane_voltage.py`, `alpha_bias_check.py`, and `out/` and
`evidence/`. Its `README.md` describes **Stage 0** as a closed PEC box printing three
gates — `||Gamma_wall| - 1| <= 0.02`, `residual_one_wave <= 9.5e-3`,
`||phase_deg_wall| - 180| <= 30 deg` — with artefacts `out/stage0_result.json` and
`out/planes_stage0.npz` (both under the gitignored `out/`), de-embedding `Gamma_wall`
through a two-wave `fit_line` fit. The same `README.md` states under "What a closed box
does not prove" that Stage 0 says nothing about a travelling component, and that Stage 1
is the PML stage. A Stage 1 driver exists (`run_s1.sh`, `run_s1_pml.py`); whether it has
produced evidence, and of what, is **not assessed here** — a PHYSICAL question outside
this part. What is `NOT FOUND` is the `C10` artefact proper: a known-load validation over
a **stated band** with bars. One asymmetry worth recording because it is easy to misread:
the Stage 0 gate `||Gamma_wall| - 1| <= 0.02` looks like `C9`'s control and is not, because
it is measured through a fit-based de-embedding rather than with a `C1`-qualified pair.

**Output and storage.** `|Gamma|` and phase against the known load across the stated band
with bars and the band stated, plus the boundary residual; numbers in `out/` (gitignored),
summary text in `evidence/`, per the existing PML-validation convention.

**Smallest change.** Nothing on the recorder side beyond `C1`'s pair reaching this path;
the analytical change is to state the band explicitly in the driver and print the residual
**per band point** rather than as one figure, so a claim outside the band is visibly
unsupported. **Does not license** any PML claim outside the stated band, any claim carried
over from frozen runs (prereg `P-3`), or using an unvalidated boundary to justify a
truncation inside a measurement run (`:832-846`; prohibition `P-8`).

### 1.11 Summary, §1

| Gate | Input record | Exists today | Blocking ingredient |
|---|---|---|---|
| C1 | synchronised `V`, `I` at one plane | NO | `I` at the same plane; pulse path voltage-only (`run_pulse.py:1634`) |
| C2 | `C1` pair + named `Z0` | PARTIAL | two `Z0` formulas exist (`modal.py:61-68`, `:254-259`); no call site applies either |
| C3 | synthetic known `Gamma` + record with launched incident waveform | PARTIAL | no synthetic-truth harness; no launched-waveform array |
| C4 | synthetic fractional-delay records + real tones | NO | no campaign phase picker |
| C5 | full record + declared settle length | NO | nothing prints settle window or truncation residual |
| C6 | independent `beta` and `alpha` routes + referral record | PARTIAL | only a joint `alpha`+`beta` fit exists (`ports.py:1001-1007`) |
| C7 | R_src-sourced record + PEC twin | NO | no `port_impl`, no `R_src` symbol |
| C8 | source-active run through the `C1` pair | NO | depends on C1 and C7 |
| C9 | PEC arm on the new instrument | PARTIAL | existing control inherited, not re-measured |
| C10 | known load over a stated band | PARTIAL | Stage 0 closed-box control only; Stage 1 not assessed |

---

## 2 Acceptance artefacts, per gate

For each gate: the runnable artefact that would constitute its acceptance test, whether
it exists today, and what it must print for a reader who was not present to audit it. Two
conventions: an artefact is named by *file* only if the file exists, a proposed file
carrying a `proposed:` marker and its directory, so a proposal cannot be mistaken for a
finding; and "must print" is derived from the gate text — where the gate names a quantity
(`dof`, `chi2`, a bar, a threshold, a `P` identifier) that quantity is required in the
print, and where the gate says two cases are reported **separately**, one block covering
both fails.

The two homes are `tests/` (131 files, none named after any gate — searched, `NOT FOUND`)
and `tools/host/` (subdirectories `anchor/`, `attribution/`, `box/`, `c1-audit/`,
`deflation-smoke/`, `fit/`, `m3a-smoke/`, `mode_plot/`, `phaselag-subsets/`,
`pml-validation/`, `pulse-reflection/`, `run-tests/`, `sparse-probe/`). The distinction
matters: a `tests/` file runs under the project test runner and guards against regression,
while a `tools/host/` script is a study driver whose output is evidence. `C4`, `C5` and
`C10` are naturally the second kind; `C1` and `C2` the first.

### 2.1 C1 (`:675-692`)

**Artefact.** `proposed: tests/test_c1_v_i_one_plane.py`. **Exists today?** `NOT FOUND`.
No file matching a gate name exists in `tests/`; `tools/host/c1-audit/` exists as a
directory but its contents were not read, so any `C1` driver inside it is `NOT CHECKED`
rather than absent.

**Must print.** A closed-form travelling-wave case whose `V` and `I` are known
analytically; the recovered complex impedance as a real and imaginary pair; the
pre-declared complex bound with its coverage; and a pass/fail verdict not dependent on a
value chosen after the run. The prereg names `48.0237405` ohm as the value the ratio must
return for that case, so the print must show the recovered value beside that number and
the residual between them; whether `48.0237405` appears anywhere in the code was
`NOT CHECKED` in `capability_map_v1.md` §11 and remains `NOT CHECKED`. The plane and the
stencil width must also print, because the gate licenses neither a cross-plane geometry
nor a different stencil width.

### 2.2 C2 (`:694-709`)

**Artefact.** `proposed: tests/test_c2_dual_z0.py`. **Exists today?** `NOT FOUND`. The two
candidate values the test needs exist in code (`modal.py:61-68`, `:254-259`), so the
inputs exist; the test does not.

**Must print.** `|Gamma|` twice, each labelled with the `Z0` definition it used so the two
cannot be confused; their difference with its sign; and `d|Gamma|/dZ0` as a complex bar.
The gate states that a single `|Gamma|` with no definition fails by construction, so a
print in which the `Z0` label is absent or implied fails regardless of the numbers.

### 2.3 C3 (`:711-727`)

**Artefact.** `proposed: tools/host/c1-audit/run_c3_synthetic_truth.py` for the synthetic
half, plus a captured-record half with no home today. **Exists today?** `NOT FOUND`. The
nearest executable thing is `tools/host/pml-validation/run_s0_pecbox.py`, a closed-box
control de-embedding a wall reflection through a `fit_line` two-wave fit, whose `README.md`
disclaims what a closed box proves; not a `C3` artefact.

**Must print.** Three blocks, one per synthetic case (`Gamma = 0`, `|Gamma| = 1` with known
phase, intermediate), each labelled; the known `Gamma` beside the recovered
`Gamma_loc(x_s)` per station plane; the error per plane. The three cases must be reported
**separately**, so a single averaged error line across them is a failing artefact even if
the numbers are good.

### 2.4 C4 (`:729-747`)

**Artefact.** `proposed: tools/host/fit/run_c4_phase_bias.py`, driven by synthetic
fractional-delay records. **Exists today?** `NOT FOUND`.
`tools/host/pml-validation/alpha_bias_check.py` is the nearest existing bias check and is
about `alpha`, not a phase picker; `capability_map_v1.md` classifies `C4` as NOT BUILT. The
campaign picker does not exist, so an artefact would have to contain it rather than call
it.

**Must print.** Per delay: true delay, estimated delay, bias (estimate minus truth), and
uncertainty as a **separate** column; then the bias-corrected uncertainty beside the
strictest admitted `T_beta` and the band that threshold came from (`1.5960` steps
peak-to-peak for 60-120, `1.1171` if 18-60 is admitted), the two printed as two because
§13 leaves re-admission open. For real tones the print must show the image-bias correction
applied, with `3.8879` degrees and mean `2.4747`. A print showing only a residual, without
bias and uncertainty separated, fails: §9's rule is that a bias is not an uncertainty.

### 2.5 C5 (`:750-767`)

**Artefact.** `proposed: tools/host/pulse-reflection/report_c5_settle.py` — a reporting
script over an existing run directory, not a new solver driver. **Exists today?**
`NOT FOUND`.

**Must print.** Per run: the declared settle lengths `10525`, `18506`, `18964` steps; the
settle length actually used; the available window in samples with its definition; and the
truncation residual with its bar. Declared and actual must both appear, because the gate
forbids using "whatever window the run provides" without saying so, and a print showing
only the actual value hides the difference the gate wants visible.

### 2.6 C6 (`:769-785`)

**Artefact.** `proposed: tests/test_c6_propagation_constant.py` for separating the fit,
with the independent-route comparison belonging in `tools/host/fit/` once an independent
route exists. **Exists today?** `NOT FOUND` as a `C6` artefact; the nearest code is
`ports.py:861` (`fit_beta`) and `ports.py:1001-1007` / `:1058` (`fit_line`), which perform
the joint `alpha` + `beta` fit the gate refuses as evidence.

**Must print.** Both parameters with uncertainties from separately labelled fits; `dof`
and `chi2` for **every** fit, as the gate requires; and, once an independent `alpha` route
exists, the fitted `alpha_hat` beside it with the difference and its bar. The named refusal
case (`alpha_hat = -16.015911 ± 0.907628` m^-1, `chi2/dof = 6.62634`, `dof = 1` against
`dof = 2`) is the record this artefact must be able to reproduce and then decline to treat
as evidence.

### 2.7 C7 (`:788-800`)

**Artefact.** `proposed: tests/test_c7_r_src.py` for the parameter plumbing plus a
`tools/host/` twin-run pair that actually runs. **Exists today?** `NOT FOUND`. No `R_src`
symbol exists in `emfit/`, so no artefact could name one.

**Must print.** `R_src` as a number, its physical basis in words, and its uncertainty as a
bar; confirmation that the default is PEC; and the shift in `|Gamma|` between the PEC twin
and the terminated run as a complex quantity. Acceptance is explicitly the twin
comparison, so a print showing only the terminated run's `|Gamma|` fails.

### 2.8 C8 (`:802-815`)

**Artefact.** `NOT FOUND`; the artefact composes from §2.1 and §2.7 and would be the `C1`
ratio evaluated on the port plane with the source active.

**Must print.** The source reflection at the port plane as a measured complex value with a
bar, plus the identity of the probe pair and its plane, so a reader can tell it was
measured rather than inverted out of a fit residual — the inversion the gate forbids.

### 2.9 C9 (`:817-830`)

**Artefact.** `proposed: tools/host/pulse-reflection/run_c9_control.py`, driven by the `C1`
pair on a PEC arm; the existing threshold comparison at `run_pulse.py:2442-2449` is
machinery, not the artefact. **Exists today?** `NOT FOUND` as an artefact of this kind;
what exists is `run_pulse.py:2437` (`CONTROL_LO`, `CONTROL_HI`, `CONTROL_SIGN`,
`CONTROL_NEED` = `0.80`, `1.25`, `-1`, `3`) and `control_gate` at `:2442-2449`, which
enforces a control on the frozen arm. A pass or fail from that gate is not `C9` evidence in
either direction.

**Must print.** `|Gamma| = 1` and phase `= pi` as *re-measured* values with bars under a
header naming the new instrument; then the frozen control numbers in a block explicitly
labelled as context. A print that does not distinguish the two blocks fails even if both
agree.

### 2.10 C10 (`:832-846`)

**Artefact.** `PARTIAL`. What exists is the Stage 0 driver
`tools/host/pml-validation/run_s0_pecbox.py` with its `README.md`-documented three gates
and its `out/stage0_result.json` / `out/planes_stage0.npz` artefacts, plus a Stage 1 driver
`run_s1.sh` / `run_s1_pml.py`. What is `NOT FOUND` is the `C10` artefact proper: a
known-load validation across a stated band printing `|Gamma|` and phase per band point with
bars.

**Must print.** The load's known value; `|Gamma|` and phase at each band point with bars;
the band stated with its covered points enumerated, so an extrapolation is visibly outside
it; and the boundary residual attributed to the boundary rather than to the instrument.
`P-8` forbids any PML claim before `C10` and `P-3` forbids carrying a claim over from
frozen runs, so the print must not present Stage 0's numbers as if they were this.

### 2.11 Summary, §2

| Gate | Runnable artefact | Exists today | Nearest existing thing |
|---|---|---|---|
| C1 | `tests/test_c1_v_i_one_plane.py` (proposed) | NOT FOUND | `tools/host/c1-audit/` (contents NOT CHECKED) |
| C2 | `tests/test_c2_dual_z0.py` (proposed) | NOT FOUND | `modal.py:61-68`, `:254-259` supply both `Z0` |
| C3 | `tools/host/c1-audit/run_c3_synthetic_truth.py` (proposed) | NOT FOUND | `run_s0_pecbox.py` (disclaims travelling component) |
| C4 | `tools/host/fit/run_c4_phase_bias.py` (proposed) | NOT FOUND | `tools/host/pml-validation/alpha_bias_check.py` |
| C5 | `tools/host/pulse-reflection/report_c5_settle.py` (proposed) | NOT FOUND | none |
| C6 | `tests/test_c6_propagation_constant.py` (proposed) | NOT FOUND | `ports.py:861`, `:1001-1007`, `:1058` (joint fit) |
| C7 | `tests/test_c7_r_src.py` + twin-run pair (proposed) | NOT FOUND | `evolve.py:1-31`, `studies.py:3242` (resistive edge, not a source) |
| C8 | composes from C1 + C7 | NOT FOUND | none |
| C9 | `tools/host/pulse-reflection/run_c9_control.py` (proposed) | NOT FOUND | `run_pulse.py:2437`, `:2442-2449` (inherited control) |
| C10 | known-load band validation | PARTIAL | `tools/host/pml-validation/` (Stage 0; Stage 1 driver present) |

No file in `tests/` is named after any of `C1`..`C10`, and `tests/` holds 131 files. That is
a negative finding about naming and location, recorded as such rather than as a statement
about what the tests do.

---

## 3 Dependencies

This section answers brief item 4. It records the edges the prereg itself states, then
two things the prereg does not settle: whether the ordering is contested (§3.2) and
which gates are independent of each other in data terms (§3.3). Neither is a schedule:
the prereg states the gates come before the campaign, and it does not state that the
gate order is a work order.

### 3.1 Edges stated in the prereg

Format: `A -> B` followed by the one thing `B` needs from `A`. Each edge is a data or
physics reason, not a preference.

- `C1 -> C2` : with no `Gamma` from `C1` there is nothing for either candidate `Z0` to be applied to, so the two-`Z0` disagreement has no observable to separate it.
- `C1 -> C3` : separation yields `Gamma_loc(x_s)`, which is the only quantity a single station plane supplies; no plane pair, no separated wave.
- `C2 -> C3` : a `Gamma` value has to be **known** before it can be checked against a synthetic truth, and knowing it means having the `Z0` that defines it.
- `C1 -> C4` : the picker needs a defined time origin, which comes from the `C1` plane pair together with the `prereg` §10.2 rule fixing the reference to step 0 of the run.
- `C3 -> C4` : a phase bias measured on unseparated waves is a bias in their sum, not in either wave, so `C4` inherits whatever `C3` leaves wrong.
- `C3 -> C5` : the truncation residual is defined post-separation — a settled-window residual computed before separation is a residual of the superposition.
- `C1 -> C9` : the PEC control has to be re-passed under the **new** instrument, and that instrument is the `C1` plane pair.
- `C1 -> C7` : acceptance for `C7` is a `|Gamma|` shift against a PEC twin, which needs a `Gamma`.
- `C4 -> C7` : the same acceptance needs a qualified phase, because the shift is a complex comparison, not a magnitude-only one.
- `C1..C4 -> C8` : source reflection is measured with the `C1` pair on a source whose `R_src` is stated, so `C8` stands on the first four gates rather than on a new instrument.
- `C5 -> C6` : an `alpha` fitted on a truncated record measures the truncation as attenuation, so `C6`'s fit is only interpretable on a record `C5` has cleared.
- step-8 records -> `C6` : `C6` compares `alpha_hat` against routes independent of the referral record; the independent routes are the step-8 milestone outputs.
- `C1..C9 -> C10` : the boundary residual is measured with the instrument the earlier gates qualify, so `C10` closes the set rather than standing beside it.
- `C6 -> C10` (transitive) : `C10`'s residual is read through the propagation constant `C6` supplies; recorded separately because the prereg states it separately.

Two properties are attached to this list and should not be lost when it is quoted.
First, the prereg places the gates **before** the campaign: they are preconditions on
what data may be used, not deliverables of the campaign. Second, the sequence is **not
a schedule** — no edge above states that `B` cannot start, only that `B` cannot be
*accepted* without `A`.

### 3.2 Contested status

`docs/handover/se_brief_v6.md` records that the gate ordering was contested between two
senior reviewers, and places that contest out of scope for the brief. This part did not
obtain those reviews. Therefore: no edge in §3.1 is labelled disputed on evidence, no
reviewer's position is attributed or reconstructed, and the status of the contest is
recorded as **NOT CHECKED** (reason: the reviews were not available). What follows is
not a resolution.

What can be said without the reviews is that the edges are of two kinds, and they fail
differently when reordered. Some are **data** edges, where `B` consumes a number `A`
produces — `C1 -> C2` and step-8 records -> `C6` are of this kind, and reordering them
leaves `B` with nothing to read. Others are **attribution** edges, where `B` could
compute a number without `A` but could not attribute it — `C3 -> C4` and `C5 -> C6` are
of this kind, and reordering them yields a plausible number carrying the wrong cause.
That distinction is offered only as a way to locate a dispute (a disagreement about an
attribution edge is a disagreement about cause, not about plumbing); it does not
identify which edges, if any, were contested.

### 3.3 Genuinely independent

Independence here means data and physics independence — neither gate's record or
conclusion is needed by the other. It says **nothing** about priority, effort, or order
of work.

- `C4` & `C7` : phase-bias qualification and source reflection share no record; a phase bias does not depend on `R_src`.
- `C4` & `C5` : the picker and the settle residual read different parts of a record and neither consumes the other's output.
- `C2` & `C4` : the two-`Z0` question is a static normalisation choice; the phase picker is a timing question.
- `C7` & `C9` : the PEC arm is `C7`'s default state, so `C9` inherits it rather than depending on `C7`'s result.
- `C5` & `C7` : settle length and source reflection are measured on different configurations.
- `C3` synthetic half & `C10` Stage 0 : the closed box has no travelling component, so `C10`'s Stage 0 exercises none of `C3`'s separation.

The consequence is narrow but real: `C4`, `C5` and `C7` are the gates where software
work could proceed without any measurement at all. The result of that work is still
only SOFTWARE state, in the sense of §0 — it would not move any gate toward PHYSICAL.

---

## 4 Independent of the Route C estimator

This section answers brief item 6. The question is deliberately narrow: would any gate
become unachievable if the Route C estimator cannot deliver? Three classes, defined by
what a gate's instrument *is*, not by how hard the gate is.

### 4.1 Class A — gates that need no estimator at all

- `C1` : closed-form `Gamma = (V - Z0 I)/(V + Z0 I)` at one plane, from synchronised `V` and `I`.
- `C2` : both candidate `Z0` are frozen constants (`modal.py:61-68`, `:254-259`); the gate compares two closed-form results.
- `C5` : settle length is read off the recorded window as a residual trend, no model of the waveform's scale is involved.
- `C7` : the `|Gamma|` shift acceptance is a comparison of two closed-form results against a PEC twin.
- `C8` : composes `C1` with a stated `R_src`; still closed-form.

### 4.2 Class B — gates whose instrument is the Route C estimator

**Empty.** On the prereg's own text, no gate names Route C, a waveform-scale
decomposition, or any function of `(a, b, tau)` as its instrument. What the gates do
name is: a plane pair and `Z0` (`C1`, `C2`), a synthetic truth (`C3`), a phase reference
fixed to step 0 (`C4`), a settle window (`C5`), a propagation-constant fit (`C6`), a
twin run (`C7`), a stated source impedance (`C8`), a PEC control (`C9`), and a
known-load band (`C10`). Route C appears in the prereg as a proposal, not as a gate
instrument.

The spec is explicit about why an empty class is the honest answer rather than a
convenient one — `docs/design/route_c_model_spec_v1.md` §4.2: for the estimator `r`, the
directional derivative in `tau` satisfies

```
dr/dtau = omega0 [ b dr/da - a dr/db ]
```

so the Jacobian has rank 2 of 3, with null direction
`(da, db, dtau) = (-omega0 b delta, +omega0 a delta, delta)`. The invariants are `|c|` and
`arg(c) - omega0 tau`. Consequently `(arg c_s, tau_s)` are **not separately identifiable
from a single tone**, while `|D_s|` and `arg D_s` **are** identified. §4.3 records that
finite bandwidth breaks the degeneracy only weakly and that conditioning is **NOT
ESTABLISHED**; §4.6 lists seven degeneracies, each with the entry "exists today? no".

Two consequences. First, no gate becomes unachievable if Route C cannot deliver — the
class is empty, so there is nothing to lose. Second, `C3` and `C4` would have been
*convenient* under Route C — a separated, scale-resolved waveform is exactly what a
synthetic truth and a phase picker would like — and both have their own instruments
instead. Which one is preferred, and the cross-check disposition behind that choice, is
part 2's territory; so is the `C2`/`C3` trace.

### 4.3 Class C — gates that touch the estimator but do not rest on it

All ten gates are in this class in the weak sense that a Route C result could be
compared against them. The informative part is which are *nearest*.

- `C3` is nearest : it supplies a **known** `Gamma` as input, where Route C would estimate one from an unknown record — the gate is protected precisely because its input is known.
- `C4` is next nearest : `tau` here is measured against a phase reference fixed by §10.2 to step 0 of the run, whereas Route C's `tau` is not separable from `arg c_s` on a tone (§4.2), so the two are not the same quantity even when both are called delay.
- `C6` is unaffected : it reads a two-plane phase progression, i.e. transmission and calorimetric quantities, not an estimated reflection.
- `C9`, `C10` are unaffected : both are comparisons against a known state (PEC twin, known-load band), not estimates.
- `C1`, `C2`, `C5`, `C7`, `C8` are class A and appear here only because a Route C comparison could be staged against them.

---

## 5 Provenance and versioning

This section answers brief item 5. It records what would pin a run, what pins one
today, and what does not. **No analyser-version field was found anywhere** in the tree
searched — not in evidence directories, not in driver output, not in the environment
capture.

### 5.1 What pins a run, and where it stands today

Four things would pin a run. For each, the current state:

1. **Commit SHA.** Not read here: the container has no git binary (§5.2), so every SHA in this document is quoted from another document, not observed. Quoted: `c43e034` as HEAD, `f0c3096` as the commit of `docs/analysis/capability_map_v1.md`, `92d294a` as the commit of `docs/design/route_c_model_spec_v1.md`.
2. **sha256 of the driver.** Precedent exists: `tools/host/sparse-probe/evidence/` carries per-run `npz.sha256` files. For the pulse path there is no equivalent — the driver `tools/host/pulse-reflection/run_pulse.py` (136 KB) has no accompanying sha256 file: **NOT FOUND**.
3. **Frozen constants, with locations.** Quoted, each with its anchor: `48.0237405` ohm at `:675-692`; `64.3839` and `66.4084` ohm at `modal.py:61-68` and `:254-259`, a 3.06% gap; `1.5960` and `1.1171` steps peak-to-peak at `:729-747`; `3.8879` deg and `2.4747` at `:729-747`; `10525` / `18506` / `18964` steps at `:750-767`; `-16.015911 +/- 0.907628` m^-1 with `6.62634` and dof 1 vs 2 at `:769-785`; `0.80` / `1.25` / `-1` / `3` at `run_pulse.py:2437`; `0.02` / `9.5e-3` / `30 deg` in the `tools/host/pml-validation/` README.
4. **Environment.** Partially present: `evidence/*/env.json` records `C1_*` environment variables and thread pinning.

### 5.2 The git gap

The container has no git binary, so no SHA could be read and every commit identifier in
this document is quoted. The operational consequence is larger than the documentation
inconvenience: **a run cannot record its own SHA from inside the container**, so the SHA
must be captured host-side, by a line the driver cannot emit. Whether the sparse-probe
`env.json` carries a SHA is **NOT CHECKED**; the pulse-path equivalent is **NOT FOUND**.

The remedy is cheap — one host-side `rev-parse` line written into the run directory
beside `env.json`. The consequence of skipping it is not cheap: a commit reference is an
`prereg` §8 eligibility condition, so a record without one is ineligible by the prereg's
own text rather than by any judgement here.

### 5.3 Evidence is retained in-repo, because `out/` is ignored

The retained evidence sits inside the repository rather than in an ignored output tree:
`.gitignore:52` covers `tools/host/*/out/`, and `tools/host/sparse-probe/.gitignore:1-4`
is a comment block with `:5` covering `out/`. What is retained is `README.md` plus
per-run directories holding `env.json`, `c1_table.txt`, `run.log.txt` (a byte copy, named
`.txt` because `*.log` is ignored) and `npz.sha256`, with `ladder/` and
`sparse/rung01_sparse_report.json` alongside.

The implication is structural, and it is why §2's printability requirement is written as
a requirement rather than as a preference: an artefact whose only output lands in `out/`
leaves no in-repo record of its run, so the artefact does not, by itself, produce
evidence.

### 5.4 What is not pinned today

Recorded as gaps, not as plans: no analyser-version field anywhere; no pulse-driver
sha256; no in-container SHA capture; `env.json` coverage of constants **NOT CHECKED**
beyond the environment and thread-pinning fields; and no gate-named test artefact to
carry any of it (§2.11).

---

## 6 What this part does not do

- It does not pass any gate and claims no capability: no entry in §1 or §2 marks a gate as run, tested, measured or validated, and no data in the tree was shown to meet `prereg` §8.
- It does not rule on the contested ordering: §3.1 lists the edges the prereg states, §3.2 records the contest as **NOT CHECKED** with the reviews unavailable, and no reviewer position is attributed.
- It does not dispose of Route C and does not estimate, schedule, recommend or prioritise anything: §4 records only whether each gate *needs* the estimator.

Part 2 will carry the `C2`/`C3` dependency trace in detail and a Route C disposition
appendix, including the §4.2 degeneracy and the §4.6 degeneracy list against the gate
set.


---

## 7 The `C2`/`C3` trace, at the level of the decomposition

The forward reference at `:730-733` promised the `C2`/`C3` dependency trace in detail. This section is that trace. It supersedes the forward reference: what `:730-733` described as outstanding is either written below or is recorded below as **NOT CHECKED**. §8 carries the Route C disposition appendix the same sentence promised.

The trace is not a re-reading of the gate texts, which §1 already did. It is a statement about *what instrument each gate's algebra imports*, which is the level at which `C2` and `C3` constrain each other. Every claim below is either quoted from an artefact with its anchor or is arithmetic on quoted numbers.

### 7.1 Two estimators exist, not three

`docs/design/route_c_model_spec_v1.md` §1.3 lists three wave-separation decompositions. `capability_map_v1.md` is
not a second source: it already enumerates two (`:168`), so the two documents do not disagree — only the earlier gloss did:

- (a) the single-plane `E`/`H` modal split, `emfit/modal.py:470` (`modal_forward_backward`), body `:489-491`;
- (b) the two-plane voltage-only solve, `emfit/ports.py:681` (`travelling_waves`), body `:705-724`;
- (c) the single-plane `V`/`I` split with an attributed `Z0`, written at `prereg` `:283`.

Read at the level of the algebra, (a) and (c) are the same estimator. The identity is stated by the module itself, not inferred here:

- `modal.py:52-53`: "``V = (a_f + a_b) v_mode`` and ``I = (a_f - a_b) i_mode``".
- `modal.py:461-467` (`modal_station_phasors`) forms exactly those two products, returning `v = a_e * mode.v_mode`, `i = a_h * mode.i_mode` and `z0_power = mode.z0_power`.
- `modal.py:470-491` returns `0.5 * (a_e + a_h), 0.5 * (a_e - a_h)` (`:491`).

Substituting `a_E = V / v_mode` and `a_H = I / i_mode`:

```
a_f = (a_E + a_H)/2 = (V + (v_mode/i_mode) I) / (2 v_mode)
```

and `v_mode/i_mode` is the quantity the module reports as `z0_power` (`modal.py:254-259`). Hence

```
Gamma_(a) = (V - z0_power I) / (V + z0_power I)   =   Gamma_(c)  with  Z0 := z0_power
```

up to the overall scalar `1/(2 v_mode)`, which cancels in the ratio. Decomposition (a) is therefore decomposition (c) with the impedance supplied by the placed mode instead of by the caller.

**Correction C-1.** The statement in `route_c_model_spec_v1.md` §1.3 that (a) "needs no `Z0`" is true of the signature — `modal_forward_backward(a_e, a_h)` takes no `z0` argument — and false of the algebra, where the impedance is present as `v_mode/i_mode`. What (a) does not do is name a `Z0` at the call site. It does not thereby avoid depending on one.

**Correction C-2.** §1.3 of this document follows the spec in calling the three "three non-identical decompositions". That phrasing is recorded here as too generous: two estimators exist — impedance-at-one-plane, in explicit (c) and implicit (a) form, and two-plane-without-impedance (b). A cross-check between (a) and (c) is a cross-check between two writings of one estimator, not between two estimators.

### 7.2 The impedance sensitivity of the modal split is first order

For a record carrying a pure forward wave whose own voltage-to-current ratio is `eta_rec`, the ratio the split returns is

```
Gamma = (eta_rec - Z0) / (eta_rec + Z0),        dGamma/dZ0 at eta_rec = Z0  =  -1/(2 Z0).
```

Two consequences, both arithmetic on numbers quoted from the tree and neither a measurement:

- The impedance is not a degenerate direction. With the two frozen `Z0` values at `modal.py:61-68` — `64.3839` and `66.4084` ohm, a 3.06% gap — a record carrying one definition and a mode built on the other returns `|Gamma| = (66.4084 - 64.3839)/(66.4084 + 64.3839) = 0.0154787`. The first-order coefficient is `-1/(2 x 64.3839) = -7.76592e-3` per ohm.
- The `d|Gamma|/dZ0` band that `route_c_model_spec_v1.md` §2.7 records as identically empty is empty for the Route C form only, i.e. for a Gamma formed as a ratio of fitted amplitudes in which no impedance appears at all. For (a) and for the `:283` form the band is non-empty and first order. This is consistent with §2.7's own reading and does not contradict it; it fixes which form the statement applies to.

**Structural gap.** `C2`'s acceptance test requires `|Gamma|` computed twice from one record, once per candidate impedance (`:700-703`). `modal_forward_backward` has no argument to switch (`:470`), so the test cannot be run *through it* as written: the choice is made upstream in the mode's construction, and the only quantity that reports it is `PlaneMode.z0_power` (`:254-259`). Whether the mode profile's internal `eta_eff` (`modal.py:211-216`, `:229`) equals either frozen number, and where `eta_eff` is assigned, is **NOT CHECKED** — only its use was read.

### 7.3 Which decomposition each gate text presupposes

The middle column quotes the instrument the gate's own words name. The right column records which algebra that instrument is, where the text determines it, and `undetermined` where the text leaves it open. `undetermined` is a finding, not a placeholder: it means the gate can be satisfied by more than one of (a), (b), (c) with different imports.

| Gate | What the text names as its instrument | Algebra imported |
| --- | --- | --- |
| `C1` | "a voltage sample and a current sample at one plane", synchronised (`:677-679`); licence is `Gamma = (V - Z0 I)/(V + Z0 I)` (`:686-687`) | (c), explicitly |
| `C2` | "the impedance used to form Gamma", with power-current, power-voltage or quasistatic named (`:696-698`) | (c) or (a); not (b), where no impedance is used |
| `C3` | acceptance: three synthetic cases with "closed-form incident and reflected templates laid on the same step grid" (`:716-721`); requirement and licence: "a plane that satisfies `C1`" (`:723-724`) | undetermined by the acceptance test; (c) by the licence |
| `C4` | "the picker the campaign intends to use" (`:734-741`) | undetermined; a time-domain picker, not a decomposition |
| `C5` | settle length, available window, truncation residual (`:752-759`) | none |
| `C6` | "two-plane phase progression for beta, a transmission or calorimetric route for alpha" (`:775-778`) | (b)'s imported quantity; no decomposition named |
| `C7` | "the shift in `\|Gamma\|`" between terminated and PEC-default runs (`:793-795`) | undetermined |
| `C8` | "measure the reflected wave at that plane with the `C1` probe pair" (`:807-809`) | (c), explicitly |
| `C9` | "`\|Gamma\|` and phase with bars" on the short-circuit control (`:822-824`) | undetermined |
| `C10` | "the very instrument those gates qualify" (`:834-836`), reported per frequency across a band (`:838-840`) | (c) by the cross-reference; single-frequency phasors, so (a) or (b) serve equally |

Two observations follow from the table alone. First, `C1`, `C8` and the licence half of `C3` name (c); no gate names (a) or (b); and four gates name no decomposition. Second, the two gates that import an impedance are `C2` and — through its licence — `C3`, and the one gate that imports a propagation constant is `C6`. That is the whole of the dependency structure at this level.

### 7.4 What `C3` needs from `C2`, case by case

**Case (c), the form the licence names.** The synthetic record carries `V` and `I` at one plane; the split is `(V -+ Z0 I)/2`. `Z0` must be a number before the test can run, so the test imports an impedance. For a *synthetic* record that number can be declared by the test itself. For a *captured* record it must be the section's own, which is `C2`'s subject. The edge `C3 -> C2` therefore exists for captured records and not for the synthetic case, and `C3`'s acceptance test — which is synthetic (`:716-721`) — does not inherit `C2`.

**Case (a).** By §7.1 the split is `(V -+ z0_power I)/2`, so the same conclusion holds with `z0_power` in place of `Z0`, and one clause of `C2` bites harder: "the impedance used to form Gamma must come from the SAME cross-section the probes sampled" (`:696-698`). In (a) the impedance *is* a property of the placed mode, so that clause is satisfied by construction when the mode is placed on the plane the probes sampled, and violated by construction otherwise. It is not avoided; it is relocated into the mode placement. Nothing is owed to `C2` that is not owed in case (c).

**Case (b).** `travelling_waves(v1, v2, d, beta)` takes no impedance, and the solve (`:693-694`, `:721-724`) uses `beta` and `d` only. `C3` in this form is therefore testable against a synthetic truth with a declared `beta`, with no impedance anywhere, and the edge it inherits is `C3 -> C6`, not `C3 -> C2`. Two of its own properties bound the test: the refusal at `sin(beta d)` near zero (`:700-702`, `:696`), which excludes the half-wavelength spacings where `b - a` vanishes, and the docstring's assumption that only the dominant mode is present on a uniform line between the planes.

**A vacuity result that applies to all three.** `C3` case (i) is a pure forward wave, `Gamma = 0` (`:716-721`). In case (c) the recovered ratio for a forward-only record is `(eta_rec - Z0)/(eta_rec + Z0)` as in §7.2. That is identically zero exactly when the synthesis uses the same impedance as the estimator — in which case the case passes for *any* `Z0` and tests nothing about it — and is non-zero in proportion to the impedance error otherwise, in which case the verdict is a statement about the impedance's accuracy, i.e. about `C2`'s subject, and cannot be read as a statement about separation. Case (a) is the same statement with `z0_power`. Case (b) has the same structure with a different imported quantity: solving `v1 = 1`, `v2 = exp(-j beta_true d)` with a declared `beta_hat` gives

```
Gamma_recovered = ( exp(-j beta_true d) - exp(-j beta_hat d) ) / ( exp(+j beta_hat d) - exp(-j beta_hat d) ),
```

which vanishes identically when `beta_hat d = beta_true d` and at first order in the mismatch `delta = (beta_hat - beta_true) d` is `|Gamma| ~ |delta| / (2 |sin(beta_hat d)|)`. Case (i) in form (b) is therefore a test of the declared propagation constant, and — unlike (a) and (c) — a *non-vacuous* one, because `beta` enters through an inter-plane phase that the record carries independently of the estimator's algebra.

**The answer, stated once.** `C3` needs from `C2` exactly what `C2` says, in the two forms that contain an impedance, and nothing at all in the form that does not — where it needs the analogous qualification of `beta` from `C6` instead. What `C3` never obtains from either is a null case that discriminates separation from impedance accuracy, because a synthetic null built from the estimator's own constants is satisfied by construction. The only `C3` case (i) that discriminates is one whose synthesis declares its impedance (or its `beta`) independently of the estimator — and such a case reports on that declared quantity.

### 7.5 What this section does not establish

- It does not rule on which decomposition the campaign should use; it records which algebra each gate's text imports.
- It does not establish `eta_eff`'s relation to the two frozen `Z0` numbers (§7.2, **NOT CHECKED**).
- It does not establish that a `C3` synthetic harness exists in any form: §1.3 records both halves `NOT FOUND`, and nothing read here changes that.
- It does not revisit `capability_map_v1.md`'s gate states, which stand as recorded there.

---

## 8 Two proposed generalisations, tested against the model algebra

This section is the Route C disposition appendix. It tests two proposals for escaping the `route_c_model_spec_v1.md` §4.2 degeneracy, in which a single tone leaves `(arg c_s, tau_s)` inseparable while `|D_s|` and `arg D_s` remain identified. Both proposals were tested as rank statements against the model's own equations, and the numbers below are model algebra on a declared synthetic template. **They are not campaign estimates**: the campaign template is not fixed in the spec (§2.9 lists it **NOT ESTABLISHED**), so the singular values below are illustrative of order only. The rank results themselves do not depend on the illustration.

### 8.1 What the test is, and what a rank result says

The model is `r_s(n) = Re{c_s u~(n - tau_s)} + e_s(n)` (§2.3, eq. 2.4), used in the one-packet form `r = a p(n - tau) - b q(n - tau)` (§2.4, eq. 2.5). For a real parameter vector `theta`, identifiability is the rank of the Jacobian `J = dr/dtheta` at the operating point: a direction `dtheta` with `J dtheta = 0` leaves the prediction unmoved, so no estimator reading only `r` can resolve it. §4.2's result is exactly this statement — `dr/dtau = omega0 (b dr/da - a dr/db)` (eq. 4.1) makes the `tau` column a real-linear combination of the `a` and `b` columns, rank 2 of 3, null direction `da = -omega0 b delta`, `db = +omega0 a delta` (eq. 4.3), with `d|c| = 0` and `d(arg c) = +omega0 delta`.

Three limits of the test are stated before it is used. It is a statement about **identifiability**, not about uncertainty: a full-rank but badly conditioned problem is identified and useless, which is why §4.3's "second order in fractional bandwidth" and "conditioning **NOT ESTABLISHED**" are separate findings from the rank. It is a statement about the **model**, so a property of the model's algebra cannot be repaired by adding observations the model relates to the existing ones. And it is **local**: rank at an operating point says nothing about a domain where the linearisation fails.

Rank was counted as the number of singular values above `1e-9` times the largest, with Jacobians formed by central differences of the model's own prediction. All computations are of the published equations; no repository code was executed and no simulation was run.

### 8.2 Candidate B — add the current channel at the same plane

The proposal is that a second observation channel, the modal current at the same plane, supplies linearly independent constraints on the reflected packet and so breaks the degeneracy. The model of the observation, in which `Z0` is a known constant, a fixed `p(n)` is the incident packet and `a p(n - tau) - b q(n - tau)` is the reflected one, is

```
V(n)      = p(n) + a p(n - tau) - b q(n - tau)
Z0 I(n)   = p(n) - ( a p(n - tau) - b q(n - tau) )
```

Differentiating, every column of `J_I` is `-1/Z0` times the corresponding column of `J_V`, exactly and at every bandwidth: the parameters enter `I` only through the same reflected packet, because in a single-mode line the current is an affine function of the voltage at the plane, with the incident packet as the constant term. The stacked Jacobian is therefore `[J_V ; -J_V/Z0]`, whose column space is that of `J_V`.

Measured on the model, with the carrier at `1.067071823` deg/step (`route_c_model_spec_v1.md` §2.5) and a gaussian-envelope template:

| Template | `J_V` rank, `(a, b, tau)` | stacked `V`,`I` rank | `max abs(J_I + J_V/Z0) / max abs(J_V)` |
| --- | --- | --- | --- |
| tone (`1/(W sigma) = 0`) | 2 of 3 | 2 of 3 | `1.1e-11` |
| `sigma = 400` steps (`1/(W sigma) = 0.134`) | 3 of 3 | 3 of 3 | `1.0e-11` |
| `sigma = 40` steps (`1/(W sigma) = 1.34`) | 3 of 3 | 3 of 3 | `1.2e-11` |

The proportionality residual is finite-difference noise. **Candidate B gains no rank at any bandwidth**, and the failure is not a narrowband accident: a tone is where the *existing* degeneracy is exact, and the added channel is redundant both inside and outside that limit.

What the added channel does buy is a uniform variance reduction and nothing else. The normal matrices are proportional:

```
J_stacked^T J_stacked = (1 + 1/Z0^2) J_V^T J_V,        1 + 1/64.3839^2 = 1.00024124
```

so every eigenvalue of the normal matrix is scaled by the same factor — measured as `[1.00024124, 1.00024124]` on the two non-null directions and a numerical zero on the third, at all three templates. No single parameter combination improves relative to any other, and the null direction is untouched. With equal noise on the two channels this is at most a `sqrt(2)` reduction in every uncertainty; it is not identifiability. The distinction matters because "two linearly independent observations" is true in the *statistical* sense — independent noise realisations — and false in the *rank* sense, and only the second is what the degeneracy is about.

### 8.3 Making `Z0` a fourth unknown does not rescue Candidate B

If the impedance is not known but carried as a parameter, the model above gains a column `dI/dZ0 = -I/Z0`, which is not a multiple of any voltage column because it has support over the incident packet as well as the reflected one. The rank follows:

| Template | rank, `V` and `I`, `(a, b, tau, Z0)` | singular values |
| --- | --- | --- |
| tone | 3 of 4 | `55.018, 54.540, 9.278e-3, 4.096e-8` |
| `sigma = 400` | 4 of 4 | `18.831, 18.830, 1.376e-2, 3.200e-3` |
| `sigma = 40` | 4 of 4 | `7.471, 3.886, 3.770e-2, 1.205e-3` |

The `tau` direction remains null at a tone because the null direction of the `(a, b, tau)` block is null for `I`'s rows as well — they are the voltage rows scaled — and an extra column cannot remove a null direction of the columns already there. So `Z0` as an unknown is identifiable from `(V, I)` at a tone while `tau` is not, and adding the unknown does not touch the quantity the degeneracy is about. At finite bandwidth all four are identified; that is bandwidth's doing, not the channel's.

### 8.4 The generalisation, corrected

The proposal as stated — a second observation channel supplies linearly independent constraints, and rank gain requires two stations sharing an unknown, or dispersion, or a genuinely different observable — is correct in one half and too generous in the other.

**Correct.** A rank gain requires the added dependence to have a component outside the span of the existing dependence. "A fixed scalar multiple of the existing dependence" is a sufficient condition for *no* gain, which is what Candidate B is; it is not the general condition, since any non-proportional dependence adds rank by definition.

**Too generous.** Sharing an unknown across stations is not by itself a rank gain, and the two-station case can be measured. With `tau_s = 2 (x_b - x_s)/v` and parameters `(a1, b1, a2, b2, v, x_b)`:

| Template | rank | singular values | smallest / largest |
| --- | --- | --- | --- |
| tone | 4 of 6 analytically; 5 of 6 counted at `1e-9` | `132.86, 55.012, 54.692, 54.532, 4.620e-6, 2.926e-8` | `2.2e-10` |
| `sigma = 400` | 6 of 6 | `45.748, 18.828, 18.828, 18.828, 1.623, 1.033e-2` | `2.26e-4` |
| `sigma = 40` | 6 of 6 | `16.833, 7.470, 5.853, 3.886, 3.190, 2.85e-2` | `1.70e-3` |

On the tone row, two directions are effectively null — `3.5e-8` and `2.2e-10` of the largest, the first being finite-difference residue on a template whose envelope is flat to `1e-12` across the record, the second the analytic null. The analytic count is 4 of 6: with a tone, each station's `tau` column lies in the span of that station's own `(a, b)` columns, so `v` and `x_b` can be absorbed by per-station nuisance changes and neither is identified. Two stations sharing an unknown are *necessary* and not sufficient. What restores rank is the finite-bandwidth template, i.e. §4.3's mechanism, and only then do the stations contribute — which is also what §4.4's leverage figure, `sqrt(18723.00) = 136.8320` cells, is a measure of.

**Restated, and this is the whole of the corrected generalisation:** in the single-mode model there are two complex unknowns per station at a plane, and both `V` and `I` are fixed linear functionals of them; no second channel at that plane can break the degeneracy, whatever its bandwidth. Rank is recovered only by a dependence the nuisance parameters cannot equally mimic — for the campaign, that is bandwidth, and after bandwidth, the station count. "A genuinely different observable" adds rank only where it is non-proportional, which the voltage/current pair is not.

### 8.5 Candidate A — one estimated parameter per station, no free amplitude

The proposal is that a picker which estimates only the reflected packet's arrival time per station has one parameter, and that the §4.2 degeneracy arose from leaving the reflected amplitude free, so a single estimated parameter is identified.

**The identifiability premise is confirmed.** With `c` eliminated the model is `r = a p(n - tau) - b q(n - tau)` with `a`, `b` fixed at declared values, and the Jacobian has one column, so rank 1 of 1; with `|c|` also free it is rank 2 of 2, measured directly. And the mechanism is not the degeneracy's inverse but an indifference to its null coordinate: a picker reading the envelope magnitude is invariant under `c -> c exp(j theta)`, since `|c|` and the envelope centre are untouched by a rotation of `c`, so the whole degeneracy direction is outside the picker's parameterisation. §4.2's null direction moves `arg c` and `tau` together while leaving `|c|` and `arg c - omega0 tau` fixed; an estimator that never touches `arg c` never meets it.

**The cost is relocated, not renamed, and the relocation is threefold.**

1. The quantity is not Route C's `tau`. It is the centre of a finite-bandwidth envelope — a group delay — whereas `arg D_s = arg c_s - omega0 tau_s` is a carrier-phase combination. §4.3 of this document already records the same distinction for `C4`'s `tau`, which is referenced to step 0 of the run (§10.2) rather than to the packet. The two are equal only for an envelope symmetric about its centre and a non-dispersive segment; neither is established.
2. A phase claim does not need an arrival time at all. `arg D_s` is already identified (§4.2), so the phase route is the ratio estimator, not a picker; the picker's value is on a *delay* claim — a velocity or inter-station phase progression — where the ratio estimator's `tau` is the thing that is not identified.
3. On a delay claim the budget is unchanged and the geometric term is only partly removable. `1.5960` steps peak-to-peak `= 1.703` deg at `1.067071823` deg/step (`:729-747`, spec §4.2). The arm signature — 12 cells at `1.7627552605` steps/cell `= 21.153063` steps `= 22.571838` deg, `13.3x` the budget (spec §2.5) — cancels in an inter-arm *difference* and does not cancel in any delay referred to a single plane.

**The premise Candidate A adds is a bias-transfer premise.** A picking bias curve measured on synthetic records transfers to a real record only if the synthetic template's envelope equals the recorded one within the budget. That transferability is **NOT ESTABLISHED**, and its failure mode is the template mismatch the one-packet model already carries: §2.6's cancellation holds only while both packets share one transverse profile, and "the single-mode premise and the kappa-cancellation are the SAME assumption". `kappa` itself does not need to be established for a picker, which is magnitude-scale invariant; the premise that does is the shape.

### 8.6 Disposition

| | parameters at one station | rank | identified | not identified | premise added | exists today |
| --- | --- | --- | --- | --- | --- | --- |
| Route C (§3.2) | `Re c`, `Im c`, `tau` (8 real at 4 stations) | 2 of 3 | `\|D_s\|`, `arg D_s` | `arg c_s`, `tau_s` separately | recorded incident template | estimator **NOT BUILT** |
| Candidate B | `a`, `b`, `tau` from `V` and `I` | 2 of 3; 3 of 4 with `Z0` free | same as Route C | same as Route C | a current at the plane | pulse path writes `V` only (`run_pulse.py:1634`) |
| Candidate A | `tau` alone, amplitude declared | 1 of 1 | `tau` (group delay) | — | bias-curve transfer; incident template | picker **NOT FOUND** (§1.4) |

Candidate B is disposed of as an identifiability argument: it is not one. Its only identifiable output is the pair Route C already delivers, at the same cost, so it delivers nothing new even before the record that would carry it is considered — and no pulse-path record carries a current (`capability_map_v1.md` §3.2, `run_pulse.py:1586-1606`, `:1634`). Candidate A's identifiability premise holds and its cost is a bias-transfer premise plus a group-delay-to-phase conversion, not the §4.2 degeneracy.

### 8.7 What this section does not establish

- It does not establish the campaign template's bandwidth. Every singular value above scales with it, and §2.9 lists the template **NOT ESTABLISHED**. Rank is unaffected; conditioning is what scales, and §4.3 already records conditioning **NOT ESTABLISHED** for the one-channel case. The numbers above extend that finding to the two-channel and two-station cases without settling it.
- It does not establish whether a current channel at a pulse-path station plane is obtainable cheaply, only that none exists (§1.1, `NOT FOUND`).
- It does not establish any picker's bias curve, because no campaign picker exists (§1.4).
- It does not test the case where the single-mode premise fails. That is the one regime in which `V` and `I` stop being proportional functionals of two unknowns — and it is the regime in which eq. 2.4 itself is not the model (§2.6, §4.7), so a channel added there would be evidence against the model rather than for the estimator.

---

## 9 What this part records, and what it does not

### 9.1 Corrections to earlier statements

Four, each recorded with its anchor. None changes a gate state.

1. **The `modal_forward_backward` body anchor.** The body is `:489-491`, with the `return` at `:491`. `capability_map_v1.md:171` cited `:492-494` and has been corrected to `:489-491` in place; §1.3 of this document's range is corrected here.
2. **The `prereg` §7 heading anchor.** The heading is at `:666`, with the intro paragraph running `:668-673`. `capability_map_v1.md:36` and `:465` cited `:667` and have been corrected to `:666` in place; this document's earlier repetition is corrected here. The gate headings the map cites — `C1` `:675` through `C10` `:832`, closing rule `:848-851` — were checked and are correct.
3. **"Three non-identical decompositions" (§1.3).** The gloss is the spec's, not the map's: `capability_map_v1.md` already enumerates two, so there is no map-side correction. Two estimators, one in implicit and explicit form (§7.1, C-1 and C-2).
4. **The forward reference at `:730-733`.** Superseded by §7 and §8. What it described as part 2's territory is either written here or recorded here as **NOT CHECKED** (§7.5, §8.7).

### 9.2 State of the record

Nothing in §7, §8 or §9 moves a gate. No gate is marked passed, tested, measured or validated; no capability is claimed; no record was shown to meet `prereg` §8. §7 is a statement about the algebra each gate's text imports, §8 is a statement about the rank of the model's own equations, and neither is evidence about the physics. The three state words of §0 keep their meanings: everything added here is **SOFTWARE**-adjacent reasoning at most, and the items marked **NOT FOUND** and **NOT ESTABLISHED** above remain exactly that.

### 9.3 What this part does not do

- It does not dispose of Route C. §8 tests two proposals for escaping its degeneracy and finds one without rank gain and one with an identifiability premise it does not itself supply; it does not decide whether Route C should be built, and it makes no estimate, schedule or priority.
- It does not adjudicate between the decompositions of §7.1 on engineering merit, and it does not rule on which `Z0` definition a campaign should name.
- It does not re-derive `capability_map_v1.md`'s gate states, `route_c_model_spec_v1.md`'s algebra, or this document's §§1-5. Where they conflict with §7 or §8, the corrections are the four listed in §9.1 and nothing else.
- It does not verify any citation against a committed state: the container has no git binary, and every commit identifier quoted anywhere in this document is quoted from another document (§5.2).

### 9.4 Staleness, recorded after this document was written

One statement above has been superseded in part. §1.3 and §2.11 record a `C3` synthetic-truth harness as **NOT FOUND**, and §7.4's vacuity result is stated as a property of the gate text; the harness now exists — `tests/test_c3_synthetic_gamma.py`, 15 arms, form (b) only — and it **confirms** §7.4 rather than revising it: the matched arm (`Gamma = 0`, `v_plus = 1`) passes for the null splitter `(v1, 0)` as well, so it is labelled non-evidential in the test file itself (`test_t2`), and the falsifying arm is a declared `delta = 0.01` rad mismatch, per the rebuild in `docs/design/c_gate_amendments.md` §4.1-4.3.

What the harness licenses is only §4.4's resolution floor — the splitter reproduces a declared 0.5% wave ratio and its phase to `1e-6`, given `beta` declared to `1e-6`, on a synthetic record with no noise — so nothing in §7 or §8 moves, no gate is marked passed or measured, and `C3`'s dependence on `C2`/`C6` for captured records is unchanged.
