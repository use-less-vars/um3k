# Capability census: C1-C12 as built, tested and audited

This document is the current status reference for capability gates C1 to C12 of the electromagnetic solver project. It supersedes `docs/analysis/capability_map_v1.md`, which is retained only for history.

For each capability it records, in separate fields, what is implemented, what has been tested in software, what has been independently audited, what evidence grade the evidence supports, what the gate acceptance status is, and what remains outstanding.

An implemented capability and an accepted capability are different things. Nothing in this document is a claim of correctness, and no gate is presented here as passed.

## C1–C6 capability census, every cell citation-backed

Read at HEAD of the working tree (no host shell; reads inside the sandbox, `git_read` for history).

**Bare line anchors in this census are read against the document last named in full, which in the C12 entries is the TE review request, and every anchor to that document names a line of revision 4, the 623-line revision, and none is to be read against an earlier revision of it.** The request document carries its own identity, commit and digest in `docs/handover/te_review_v9_request.manifest`, rather than in itself.

Columns follow the ruling that requires them: `docs/design/te_rulings_v10.md:125`
("## 4. One additional requirement: capability census") → `:133` Implementation status,
`:134` Software-test status, `:135` Independent audit status, `:136` Evidence grade,
`:137` Gate acceptance, `:138` Outstanding dependencies. `:130` states the reason:
"An implemented capability and an accepted capability are different things." `:140` adds:
"C7 and C8 must not be labelled NOT BUILT simply because their gates remain unpassed."

### 0. Names and anchors

`docs/prereg/prereg_pulse_reflection_v6.md` §7 "Capability gates" opens at `:666`; gate headings and the
requirement / acceptance-test lines (the latter two taken from `docs/analysis/capability_map_v1.md:57-68`,
whose ranges agree with `docs/analysis/v7_assignment_report.md:442-446` and `:602`):

| Gate | Heading (v6) | Requirement | Acceptance test |
|---|---|---|---|
| C1 | `:675` Synchronised V and I at one station plane | `:677` | `:681` |
| C2 | `:694` Modal impedance: definition, cross-section, and sensitivity | `:696` | `:700` |
| C3 | `:711` Local wave separation against a KNOWN synthetic Gamma | `:713` | `:716` |
| C4 | `:729` Phase precision, bias and uncertainty reported apart | `:731` | `:734` |
| C5 | `:750` Settle and record-length criterion | `:752` | `:755` |
| C6 | `:769` Propagation-constant qualification (Level 2 prerequisite only) | `:771` | `:775` |

v7's audit reads the same clauses with slightly wider ranges: C1 `:677-684`, C2 `:700-703`, C3 `:716-720`,
C4 `:734-741`, C5 `:755-761`, C6 `:771-778` (`v7_assignment_report.md:442-446`, `:602`).

### 1. C1

- **Implementation — BUILT.** `emfit/pulse_probe_pairing.py`, 904 L at HEAD; `section_impedance_bar()` `:330`,
  `BAR_COVERAGE = 3.0` `:229`, `SIGMA_COMPLEX_REL = 1.0e-3` `:225` (flagged "declared, not derived" in commit
  `6a01cb1`). Audit line: `v7_assignment_report.md:432` lists the pair `emfit/pulse_probe_pairing.py` + test at
  "885 / 471 L" — those sizes are the audit's snapshot; at HEAD the files are 904 L and 530 L.
- **Software tests — BUILT.** `tests/test_c1_pulse_probe_pairing.py`, 530 L, 10 `def test_` (`:142`–`:479`,
  T0…T9); the docstring `:22-45` declares the same ten arms.
- **Independent audit — `INDEPENDENT TRUTH`, two caveats** (`v7_assignment_report.md:442`). Bar
  `k√2 σ Z0 = 0.2037474753929583 Ω = 0.4243 %`; 1.3× current → 54.4 bars, one-sample origin slip → 4.38 bars,
  both FAIL (`:442`). Caveats recorded in B1: `Z0` is written into the test record (`:76-77`), so the ratio is
  invariant to it; the noise σ is declared rather than derived.
- **Evidence grade — NONE ASSIGNED.** No document attaches an evidence grade to C1 (see §7.2).
- **Gate acceptance — NOT PASSED**, on the global statement, not a per-gate ruling (§7.1).
- **Dependencies.** Prereg edges, verbatim at `docs/analysis/se_mapping_v1.md`: `C1 -> C2` `:554`,
  `C1 -> C3` `:555`, `C1 -> C4` `:557`, `C1 -> C9` `:560`, `C1 -> C7` `:561`, `C1..C4 -> C8` `:563`.
  C1 consumes no other gate's output.

### 2. C2

- **Implementation — NONE.** No `emfit` module implements the gate. Ingredients that no call site applies:
  `emfit/modal.py:56-68` (three `Z0` definitions; the spread 64.3839 vs 66.4084 Ω = 3.06 %),
  `emfit/mode2d.py:2402` `mode_z0_from_power`, `emfit/ports.py:1737` `power_current_check`
  (`v7_assignment_report.md:433`; `capability_map_v1.md:60`).
- **Software tests — NONE.** No `tests/test_c2*` file exists (`ls tests | grep -c c2` → 0).
- **Independent audit — `NOT BUILT`** (`v7_assignment_report.md:443`: "n/a — nothing computes it").
  `docs/design/c_gate_amendments.md:37` and `:308` decline to score C2 on the ground that it is a
  printing/reporting requirement; there is no artefact to audit.
- **Evidence grade — NONE ASSIGNED.**
- **Gate acceptance — NOT PASSED** (global statement, §7.1).
- **Dependencies.** Needs `C1 -> C2` (`se_mapping_v1.md:554`); feeds `C2 -> C3` `:556`; independent of C4
  (`:602`).

### 3. C3

- **Implementation — NO DEDICATED MODULE.** The gate is carried by the test plus shipped primitives only:
  `tests/test_c3_synthetic_gamma.py:75` "`from emfit.ports import DftAccumulator, reflection, travelling_waves`"
  and nothing else from `emfit`; `travelling_waves` is defined at `emfit/ports.py:681`. `v7_assignment_report.md:434`
  records exactly this ("the only `emfit` import is `emfit.ports` (`:75`)").
- **Software tests — BUILT.** `tests/test_c3_synthetic_gamma.py`, 781 L, 15 `def test_` (`:410`–`:710`,
  T0…T14). The docstring `:1-45` declares **two arms, not one**: Arm A (matched, `Γ = 0`) is
  "**explicitly non-evidential**"; Arm B (`δ = 0.01` rad declared mismatch) "is the falsifying arm", with
  mutations M1–M5 at `test_t10`–`test_t14`. Declared bars are zero-argument constants
  `MAG_BAR = 1e-6`, `PHASE_BAR = 1e-6`, `RESIDUAL_BAR = 1e-9` (`:88-90`).
- **Independent audit — `CONDITIONAL TRUTH` (case i non-evidential; ii/iii conditional)**
  (`v7_assignment_report.md:444`). Also on record: `docs/design/c_gate_amendments.md:63` ("The finding: C3
  case (i) does not discriminate"), verdict `:145`, rebuilt case `:160`; `docs/handover/erratum_register.md:275`
  "E3 — VACUOUS ACCEPTANCE CASE: `C3` case (i)".
- **Evidence grade — NONE ASSIGNED.**
- **Gate acceptance — NOT PASSED** (global statement, §7.1).
- **Dependencies.** Needs `C1` (`:555`) and `C2` (`:556`) — "a `Γ` value has to be **known** before it can be
  checked against a synthetic truth"; feeds `C3 -> C4` `:558` and `C3 -> C5` `:559`.

### 4. C4

- **Implementation — NONE.** Own greps this turn: `sub_step|matched_filter|fractional` under `emfit/` → 0 hits;
  `3.8879` under `emfit/` and `tools/host/pulse-reflection/` → 0 hits. The absence is recorded in the tree's own
  words by the referral analyser,
  `tools/host/pulse-reflection/analyze_offline_referral.py:802`: "no sub-step arrival picker and no stored
  sub-step arrivals; the frozen table is a prediction, which is why A4 is Unresolved a priori (protocol 2.3 iii)".
- **Software tests — NONE.** No `tests/test_c4*` file.
- **Independent audit — `NOT BUILT`** (`v7_assignment_report.md:445`). Note carefully what the amendment
  document's "yes" means: `docs/design/c_gate_amendments.md:243` scores the **repaired gate text** as failable
  and `:253` calls it the best-formed gate. That is a statement about the gate text, not about an artefact;
  there is still no implementation and no verdict to audit.
- **Evidence grade — NONE ASSIGNED.**
- **Gate acceptance — NOT PASSED** (global statement, §7.1).
- **Dependencies.** Needs `C1` (`:557`) for a defined time origin and `C3` (`:558`); it is a prerequisite of
  `C4 -> C7` (`:562`). Independent of C5 (`:601`), C2 (`:602`), C7 (`:600`).

### 5. C5

- **Implementation — BUILT.** `emfit/settle.py`, 435 L: `FROZEN_SETTLE` `:111` (carries 10525 steps for the
  60-station point), `settle_steps()` `:131`, `measure_gain()` `:158`, `truncation_residual()` `:198`,
  `load_capture()` `:260`, `verdict()` `:291`, `format_report()` `:406`.
- **Software tests — BUILT.** `tests/test_c5_settle_window.py`, 279 L, 12 `def test_`. The docstring declares
  **five** arms (T1…T5, `:9-16`); the file carries twelve tests, T1 ×2, T2 ×2, T3 ×4, T4 ×2, T5 ×2 (`:59`–`:264`).
  So "declared arms = 5, tests = 12" — the docstring is an arm list, not a test count.
- **Independent audit — `CONDITIONAL TRUTH` (branch 1 hard, branch 2 arranged)**
  (`v7_assignment_report.md:446`). The real record in hand is 3200 steps and FAILS against 10525 / 18506 / 18964;
  the audit records that both synthetic arms inject the geometry the rule inverts (`:446`).
- **Evidence grade — NONE ASSIGNED.**
- **Gate acceptance — NOT PASSED** (global statement, §7.1).
- **Dependencies.** Needs `C3` (`:559`, residual defined post-separation); feeds `C5 -> C6` (`:564`).
  Independent of C7 (`:604`) and C4 (`:601`).

### 6. C6

- **Implementation — BUILT.** `emfit/independent_alpha.py`, 503 L: `ROUTE_LIMITS` `:111`,
  `PLANE_SEPARATION_M = 12.0e-3` `:128`, `alpha_from_amplitude_ratio()` `:190`,
  `beta_from_phase_progression()` `:230`, `_plane_noise_bar()` `:280`, `alpha_route_bar()` `:298`,
  `beta_route_bar()` `:307`. First committed at `2bb8be5` 2026-12-03 01:55 ("M2: gate C6 implemented and
  failable").
- **Software tests — BUILT.** `tests/test_c6_independent_beta_alpha.py`, 491 L, 8 `def test_` (`:154`–`:452`,
  T1…T8) — matches the docstring's declared eight arms (`:24-31`). The docstring `:19-23` records the frozen
  defect (v6 `:777-778` turns a disagreement into a pass) and the repair it tests
  (`c_gate_amendments.md:245`, `:270-272`), and `:39-42` records the limit: the production record of
  `tools/host/pulse-reflection/` "carries no station- or plane-resolved voltages, so C6 cannot be discharged on
  it from the artefacts in this repository".
- **Independent audit — `INDEPENDENT TRUTH`, three caveats** (`v7_assignment_report.md:602`; verdict prose `:634`).
- **Evidence grade — NONE ASSIGNED.**
- **Gate acceptance — NOT PASSED** (global statement, §7.1).
- **Dependencies.** Needs `C5` (`:564`) and the step-8 milestone records (`:565`); `C6 -> C10` transitive (`:567`).

### 7. Cross-cutting findings

#### 7.1 Gate acceptance for C1–C6 has no per-gate row anywhere

No document in `docs/` assigns a status word to C1, C2, C3, C4, C5 or C6 individually. The only per-gate status
table, `docs/handover/te_conformance_v9_return.md:145-155`, carries rows for **C7** (`:149`, UNPASSED), **C8**
(`:150`, "NOT PASSED, audit grade CONDITIONAL TRUTH"), **C11** (`:151`), **C12** (`:152`) and the gamma supplier —
no C1…C6 row. The covering statement is global and quotable:

- `docs/design/te_rulings_v8.md:76` and `:91`: "No gate has passed. No measurement or physical capability is established."
- `docs/handover/te_conformance_v9_return.md:7` (Status row): "No gate has passed. No implementation is authorised.
  No claim in this document is an acceptance"; repeated at `:155`.
- `docs/handover/te_review_v9_request.md:54` and `:537`; `docs/design/c11_two_plane_acquisition_spec.md:273`;
  `docs/design/te_rulings_v9.md:19`.

So the defensible cell value is **NOT PASSED — sourced to the global ruling, not to a gate-specific finding**,
and the absence of a per-gate row for C1–C6 is itself a gap a census must not paper over.

#### 7.2 Evidence grade: the column is required and empty

- Required: `docs/design/te_rulings_v10.md:136` ("Evidence grade."), restated in F7 at `:191`.
- Applied to a capability gate exactly once, and only as an *audit* grade: `te_conformance_v9_return.md:150`
  ("NOT PASSED, audit grade CONDITIONAL TRUTH"), `:73`.
- The word "evidence grade" otherwise appears only at `docs/design/session_close_gen5.md:162` (claim-ledger row
  `C26` "at evidence grade E1"). **Namespace collision to flag:** the tiers `E1…E5, X, UNKNOWN` belong to the
  claim ledger and its claim ids `C1…C26` (`docs/design/pipeline_map.md:9-11`, pointing at `soundness.md`), with
  the reconciled distribution `E1 37 / E2 0 / E3 58 / E4 3 / E5 28` (`pipeline_map.md:29`,
  `docs/design/d52b_acceptance.md:258`). Those "C1…C26" are **claims, not capability gates**; a census that
  writes "C1 — E1" would be reusing a tier that belongs to a different object.
- `docs/design/d52b_acceptance.md:34` records "pre-existing tier vocabulary | none: zero hits for tier or evidence
  grade as concepts" in the C++ criterion documents — i.e. no earlier scale was inherited.
- Net: **every C1…C6 evidence-grade cell is NONE ASSIGNED, and no scale exists to assign one from.** The honest
  cell value names the ruling that demands the column rather than inventing a grade.

#### 7.3 `capability_map_v1.md` is a code snapshot that predates three of the six builds

The summary table's column header is "Code state at `c43e034`" (`capability_map_v1.md:57`). That commit is
2026-12-02 23:31:19 ("handover: verify the disputed facts; register two errata in the frozen v6"), and the map
file's own last commit is `269f6c6` 2026-12-03 00:09. The builds came later:

| file | first commit | date |
|---|---|---|
| `emfit/settle.py` (C5) | `d12c6f4` | 2026-12-03 01:29 |
| `emfit/independent_alpha.py` (C6) | `2bb8be5` | 2026-12-03 01:55 |
| `emfit/pulse_probe_pairing.py` (C1) | present before `f9e3b0b` (02:51) | — |

`git ls-tree c43e034 emfit/settle.py` returns empty, i.e. the file did not exist at the snapshot. Therefore the
map's **C5 "NOT BUILT (code)"** and its **C1/C3/C6 "PARTIAL"** cells describe an older tree, not HEAD. This is the
same defect class already registered for C7/C8 at `docs/handover/status_defect_register.md:34`
("Its C7 and C8 rows read NOT BUILT although `emfit/terminated_source.py` and `emfit/source_reflection.py`
exist"), and the vocabulary that register asks for is at `:41` ("NOT STARTED, BUILT, AUDITED and PASSED").

#### 7.4 `se_mapping_v1.md` §1.11 contradicts the tree on existence

`docs/analysis/se_mapping_v1.md:348` ("### 1.11 Summary, §1") carries an "Exists today" column: C1 **NO** (`:353`),
C4 **NO** (`:356`), C5 **NO** (`:357`), C6 **PARTIAL** (`:358`) — all four now have code in the tree. Its
dependencies (§3, `:541`–`:612`) and acceptance artefacts (§2, `:365`–`:540`) remain the best per-gate source and
are used above; its existence column should not be quoted without the date.

#### 7.5 Declared arms versus test counts

| Gate | test file | declared arms (docstring) | `def test_` count | consistent? |
|---|---|---|---|---|
| C1 | `tests/test_c1_pulse_probe_pairing.py` | 10 (T0…T9, `:22-45`) | 10 | yes |
| C3 | `tests/test_c3_synthetic_gamma.py` | 2 arms (A non-evidential, B falsifying) + M1…M5 (`:1-45`) | 15 (T0…T14) | yes, if "arms" ≠ "tests" |
| C5 | `tests/test_c5_settle_window.py` | 5 (T1…T5, `:9-16`) | 12 | yes, if "arms" ≠ "tests" |
| C6 | `tests/test_c6_independent_beta_alpha.py` | 8 (T1…T8, `:24-31`) | 8 | yes |
| C2, C4 | — | — | 0 | no file exists |

To a single "software-test status" cell: C1 BUILT (10 tests), C2 NONE, C3 BUILT (15 tests, 2 declared arms),
C4 NONE, C5 BUILT (12 tests over 5 declared arms), C6 BUILT (8 tests).

## C7-C12 capability census

C7..C12 FACT SHEET (every count run in-container this turn; docs/, emfit/, tests/ read-only)

METHOD: `wc -l` and `grep -c '^def test_'` on the named files; prose claims carry doc:line. 
FRAME: no single file tracks C1..C12 - docs/design/c11_two_plane_acquisition_spec.md:257 "There is therefore **no single file tracking C1..C12**".

=====================================================================
C7 - terminated-port source
=====================================================================
name: "Opt-in terminated-port source with a defensible R_src" (docs/analysis/capability_map_v1.md:65)
module: emfit/terminated_source.py - 838 lines, 0 `def test_`
tests: no dedicated file. C7 lives inside tests/test_c7_c8_source_reflection.py: C7 block = 14 arms at
  :896 :934 :963 :983 :1007 :1050 :1184 :1222 :1272 :1356 :1417 :1477 :1546 :1676
  (names: c7_a1, c7_a2, r2_ac_and_unc_bars_are_two_types, r2_c7_refuses_the_acceptance_role_by_name, c7_a3..c7_a11_floor_bar_must_refuse_the_floor)
gate state: "C7: UNPASSED." docs/design/te_rulings_v10.md:216; docs/handover/te_conformance_v9_return.md:149
standing rule: docs/design/te_rulings_v8.md:88 "C7 stays unpassed and must be reported as unpassed in every status line"
audit label: CONDITIONAL TRUTH - "the shift bar is real; the `R_src` it consumes is C8's" (docs/analysis/v7_assignment_report.md:1166; section verdict :663)
BLOCKER (verbatim, docs/analysis/c7_door_repair_report.md D6 "What this does NOT establish"):
  :382-384 "1. **C7 still measures nothing.** It consumes a C8 record and grades a difference of two runs. The repair hardened a *door*; it produced no evidence about any source."
  :385-388 "2. ... A discharge of C7 needs C8 discharged first, and no instrument-verified bar on `|Gamma|` exists in this tree. Nothing above says otherwise."
  (briefing pointed at ":385-388"; the block is :380-389, item 2 sits :385-388 - confirmed)
what was built: two nominal types source_reflection.AcceptanceBar / UncertaintyBar, verdict() emfit/source_reflection.py:785,
  terminated_source.ShiftBar :383-397, _consume_source :527-628; refusal order pinned :517 (c7_door_repair_report.md:507-509).
refusal codes verified in-module: SOURCE_HAS_NO_UNCERTAINTY defined emfit/terminated_source.py:309, raised :570 :583 :590;
  NO_SOURCE_MEASUREMENT :292 raised :555; SOURCE_BAR_IS_THE_FLOOR :315 raised :597; SOURCE_BAR_IS_AN_ACCEPTANCE_BAR raised :578.
stale-audit note: v7_assignment_report.md:658-660 calls _consume_source "terminated_source.py:444-486" and says it "requires `magnitude_bar` to be positive and finite and nothing else" - that is the PRE-repair door; the post-repair door carries the role guard :571-578 and the floor guard :595-597. The v7 text is unchanged; the defect it names is closed in the tree.

=====================================================================
C8 - direct measurement of source reflection
=====================================================================
name: "Direct measurement of source reflection at the port plane" (capability_map_v1.md:66)
module: emfit/source_reflection.py - 1101 lines, 0 `def test_`
tests: C8 block in tests/test_c7_c8_source_reflection.py = 17 arms (a1..a17) at
  :197 :230 :277 :352 :381 :406 :440 :459 :484 :501 :523 :540 :576 :607 :639 :660 :713. 17+14 = 31 = the file total.
gate state: NOT PASSED - te_rulings_v10.md:217 states the gate state and the audit label in one sentence, and this census keeps them apart: the gate state belongs here and the audit label stands in its own line below. (te_conformance_v9_return.md:150 "NOT PASSED, audit grade CONDITIONAL TRUTH")
audit label: CONDITIONAL TRUTH - "independent in kind, but the `Gamma` it consumes is self-generated" (v7_assignment_report.md:1167; section verdict :693)
BLOCKER (verbatim, v7_assignment_report.md):
  :690 "Nothing in the tree measures a source. `NO_RECORD_AVAILABLE` (`:278-287`) is explicit" - load_trace_A/_D are V/I pairs of 2400 samples carrying none of C1's seven CAPTURE_SCHEMA keys; expected reflection exists only as `load_ohm = 50.0` (the module's own forbidden provenance); evidence/termination/* off the same solver stack; "A14 (`:512`) asserts the absence."
cross-ref: docs/analysis/c7_c8_repair_report.md:15-19 "**Nothing.** C7 and C8 keep exactly the grades the governing report gives them: both are **CONDITIONAL TRUTH** at `docs/analysis/v7_assignment_report.md:1166-1167` ... neither is passed by any arm, old or new."
known defects carried: v7 :693-694 "A12 is known-failing at HEAD and A13 contradicts its own recipe."

=====================================================================
C9 - PEC control re-pass
=====================================================================
name: "PEC control re-pass under the NEW instrument" (capability_map_v1.md:69; map state PARTIAL)
module: none. `ls tests/ | grep -i c9` -> zero matches this turn; no emfit c9 module.
  v7_assignment_report.md:702 "Nothing implements it: no `test_c9*` file, no module. A grep for the whole C9 vocabulary across `tests/` and `emfit/` returns one line, `tests/test_abc.py:285` (`test_pec_control_reflects`)" - a dB wall-echo regression test, "not |Gamma| and phase", not on the C1 probe pair.
audit label: NOT BUILT (v7_assignment_report.md:1168; section verdict :716)
GATE-STATE GAP: no ruling document states a C9 state. `grep C9|C10 docs/design/te_rulings_v10.md` -> zero hits this turn. The only two statements are capability_map_v1.md:69 PARTIAL (keys on code presence: run_pulse.py:59, :883-885, :2437, :2442-2449, :2461) and v7_assignment_report.md:1168 NOT BUILT (keys on an acceptance test). REPORT BOTH; they answer different questions, and no document reconciles the word "PARTIAL" against "NOT BUILT".
retro-audit row: docs/design/c_gate_amendments.md:248 C9 "fails (iii)/(i) for magnitude calibration"; short-cannot-be-the-control argument :325-347 (quoted v7 :706-712).

=====================================================================
C10 - PML validation
=====================================================================
name: "PML validation" (capability_map_v1.md:70; map state PARTIAL, anchors pml.py:121, :167-194)
modules: emfit/pml.py (boundary + sizing arithmetic). Tests present but NOT the acceptance test:
  tests/test_pml.py 442 lines / 11 arms (docstring: "Tests for the matched lossy layer in :mod:`emfit.pml`");
  tests/test_pml_audit.py 182 lines / 2 arms (AbsorbedWork). `ls tests/ | grep -i c10` -> zero matches this turn.
audit label: NOT BUILT (v7_assignment_report.md:1169; verdict :742)
BLOCKER (verbatim, v7_assignment_report.md): :725-726 "no `test_c10*` file, no validation run, and `emfit/pml.py` is the boundary and its sizing arithmetic (`cells_for_wavelength`, `:774`), not a validation of it";
  :727-731 the pass condition needs a stated band and a stated tolerance and the prereg states neither (grep over the 1082-line prereg finds no band; docs/pml_notes.md:58 fixes one tone DUCT_F0 = 2.0 GHz);
  :742-744 "and unlike C2 and C4 in B1, the requirement it is not built to is itself not fully stated, so the defect is in the prereg text as well as in the tree. That is reported here, not repaired: the prereg is frozen."
standing PML claim that P-8 forbids: :737-741 "~-52 dB at one free-space wavelength, ~-79 dB at two, mesh independent to 0.6 dB" - no known load, no bar, no band, normal incidence, measured by the same library.
GATE-STATE GAP: same as C9 - zero C9/C10 hits in te_rulings_v10.md; only map :70 PARTIAL vs v7 :1169 NOT BUILT. Retro-audit row c_gate_amendments.md:249 "passes (ii); (iii) only conditional".

=====================================================================
C11 - two-plane acquisition
=====================================================================
name: "two-plane single-field acquisition" over six R6 bullets (docs/design/c11_two_plane_acquisition_spec.md; briefed name "two-plane acquisition")
module: emfit/two_plane_acquisition.py - 631 lines
tests: tests/test_c11_two_plane_acquisition.py - 1111 lines, 53 `def test_` (verified this turn)
declared arm count: 53 - spec :249 "Arm count after these corrections: **53** ... (47 as first committed, plus five positive controls)"; also docs/handover/status_defect_register.md:21, docs/handover/te_review_v9_request.md:11, te_conformance_v9_return.md:159. The 52 previously declared is corrected at spec :249 and recorded status_defect_register.md:28.
implementation state: BUILT - `emfit/two_plane_acquisition.py`, 631 lines, and the 53-arm test file recorded above. Built says nothing about audited, and neither says anything about passed.
audit state: INDEPENDENTLY AUDITED, WITH FOUR STATED LIMITATIONS - a read-only audit whose corrections are recorded in the line below; its four limitations are listed next. An audit is not a pass.
gate state: NOT PASSED - te_rulings_v10.md:218 gives all three states in one sentence, and this census keeps them apart because they are three different facts. te_conformance_v9_return.md:151; spec :274 "**C11 is not passed.** It is built and independently audited ... The earlier "not built, and not started" was stale and is corrected here."
audit: an independent READ-ONLY audit; its conformance corrections recorded spec :219-247 (request cites :219-229, conformance :159 cites :219 to :247). The audit fixed, in the open: guard 1 order-sensitivity, guard 2 relative-import and dynamic-import holes, guard 3 dual numeric window with a stated known limit, guard 4 name-set pin, guard 5 two offender lists; plus the unreachable component stage (:247 region).
audit limitations: the audit is not a clean outcome, and four limitations of it stand. (i) guard 3's numeric window is a tripwire and not a proof: a `Z0` quoted to four or fewer significant figures escapes both windows, and no threshold can refuse `377` without also refusing innocuous literals of that magnitude. (ii) guard 5 does not claim to defeat deliberate evasion: `getattr(np.linalg, "solve")(...)` evades both of its lists, so what it establishes is that the forms a careful author writes by accident will fail, and not that no inversion can be reached. (iii) the component stage of the admission gate cannot fire through the public path, since `TwoPlaneRecord.__post_init__` refuses both component faults first and the record is frozen, so `FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES` and `RECORD_MIXES_FIELD_COMPONENTS` are constructor-owned codes and the ordering claim covers five admission stages and not six. (iv) three assertion sites assert a property of the test's own fixture rather than a behaviour of the gate: they are kept and labelled `# fixture precondition, not evidence` and listed in `NOTES` under `VACUOUS-BY-DESIGN`, and for that reason they are not evidence of the gate. The same four are recorded in te_review_v9_request.md section 13, and none of the four is repaired.
audit LABEL from the 4-name set: none. The v7 table is titled "The ten gates" and stops at C10 (v7_assignment_report.md:1156-1169), so C11 carries no INDEPENDENT/CONDITIONAL TRUTH label.
BLOCKERS: te_conformance_v9_return.md:151 capacity column "an admitted record; five open questions carried at docs/design/c11_two_plane_acquisition_spec.md:261 to :269" - CORRECTED: one of the five has since been closed, so four are carried, being the questions at spec :261, :265, :267 and :269; the second of the five, spec :263, is closed, and the closing is "Q2 is the exception: section 5's reading is ratified by `docs/design/te_rulings_v10.md`, so Q2 is recorded here as closed, with the reasoning that closed it, rather than as still awaiting a reviewer.", the closure being ratified in te_rulings_v10.md:76-95; the count of four is this census's own count over the spec's five questions at :261, :263, :265, :267 and :269, one of which (:263) is closed, and no ruling document states the count; gamma supplier "OPEN AND BLOCKING" te_rulings_v10.md:220. Unpassed is not a test result: te_rulings_v8.md:58, :72 (quoted spec :274).

=====================================================================
C12 - forward/backward separation
=====================================================================
name/definition: te_review_v9_request.md:58 "C12 is forward/backward separation: from an admitted two-plane record and an independently qualified propagation constant, recover A+ and A- and hence a local voltage-wave ratio"
build state: NO module, NO test file, NO admitted record, NO gate passed.
  :5 "DESIGN PACKAGE ONLY, REVISION 4: no C12 module, no test file, no admitted record, no gate passed"
  :54 "Nothing in this package is implemented: there is no C12 module, no C12 test file, and no record admitted by any C12 code."
  verified this turn: `ls emfit/ | grep -i 'two_plane|c12|forward'` -> only two_plane_acquisition.py; `ls tests/ | grep -i c12` -> zero matches.
gate state: "C12: DESIGN ONLY; SPECIFICATION NOT FROZEN." te_rulings_v10.md:219; te_conformance_v9_return.md:152
authorisation: implementation unauthorised - te_rulings_v8.md:56, :74 (cited te_review_v9_request.md:9-10)
depends on: C11-admitted record (te_rulings_v7b.md:17-22), the five-item gamma supply, a declared conditioning budget, a declared noise model (te_review_v9_request.md:62-65); gamma supplier OPEN AND BLOCKING te_rulings_v10.md:220; the four carried-forward C11 open questions (spec :261, :265, :267 and :269, :263 having been closed and ratified at te_rulings_v10.md:76-95), C11's second question having been closed by te_review_v9_request.md section 10.
proposed arms (none written): five mutations M1-M5 at :400-406 (M1 geometry, M2 sign/conjugation, M3 alpha dropped, M4 quadrature removed, M5 noise only - "the only mutation that tests the uncertainty claim"); three C12-only arms at :408; all must carry a grade label (:384).
audit label from the 4-name set: none (v7 table predates C12).

=====================================================================
CONTRADICTIONS / STALENESS FOUND (all must be reported, none repaired here)
=====================================================================
1. capability_map_v1.md is stale on C7 and C8: rows :65/:66 read NOT BUILT ("no `R_src`, no `port_impl`") while emfit/terminated_source.py, emfit/source_reflection.py and a 31-arm test file exist - status_defect_register.md:34 (D2), c11 spec :255, te_conformance_v9_return.md:211 (F7).
2. capability_map_v1.md has NO C11 and NO C12 row: verified `grep -n "C11|C12"` -> zero hits this turn; map is 505 lines, C1 at :59 to C10 at :68 (status_defect_register.md:32-34; spec :255-256).
3. No single file tracks C1..C12 (spec :257). C11/C12 status lives in v7b_architecture_decision.md:249-250 ("not built" - stale for C11) and te_rulings_v8.md:89, per spec :258-259.
4. C9/C10 carry no gate-state line in any ruling document (zero hits in te_rulings_v10.md); map says PARTIAL, the v7 audit says NOT BUILT. Both quoted above.
5. Two documents disagree in KIND about C7's current door strength: v7_assignment_report.md:658-660 describes the pre-repair _consume_source (:444-486, "positive and finite and nothing else"); the repair report (:508, :517) describes the post-repair :527-628 with role and floor guards. The v7 text was not updated.
6. The word "grade" names two unrelated axes in this tree (see evidence_grade_scale): numeric GRADE 1/2/3 for synthetic-evidence strength, and the audit labels INDEPENDENT TRUTH / CONDITIONAL TRUTH / VACUOUS / NOT BUILT. No document assigns a GRADE 1/2/3 to C7, C8, C9, C10 or C11 individually.
7. Arm-count claims that are file totals, not per-gate: c7_door_repair_report.md:516 "1769 lines and reports **31 passed**" is the whole file (C7 and C8 together); the C8-only figure is "seventeen C8 arms" (:215-216). te_review_v9_request.md at revision 4 carries no 1769/31 totals (the string 1769 occurs zero times in it).

ADDENDUM to census_c7_c12 - line-number confirmations and one more staleness item

CONFIRMED by grep (not by counting sed output): docs/analysis/v7_assignment_report.md table header :1158, rows C1 :1160, C2 :1161, C3 :1162, C4 :1163, C5 :1164, C6 :1165, C7 :1166, C8 :1167, C9 :1168, C10 :1169; "Two gates carry **INDEPENDENT TRUTH**" :1171; "No gate above is marked passed ... The labels are audit labels about" :1177 with "acceptance tests, not results" :1178. Label-set definition :949-951 ("and no others"). Section verdicts: C6 :634, C7 :663, C8 :693, C9 :716, C10 :742. B2 section heads: C6 :608, C7 :638, C8 :667, C9 :696, C10 :718; B2 "What B2 licenses and does not" :745-755.

ONE MORE STALENESS ITEM: the v7 report's own artefact table gives pre-repair per-gate figures for C7/C8 -
  :593 "| C7 | `emfit/terminated_source.py`, `tests/test_c7_c8_source_reflection.py` (`:556-1229`) | 695 L / 10 arms"
  :594 "| C8 | `emfit/source_reflection.py`, `tests/test_c7_c8_source_reflection.py` (`:1-556`) | 855 L / 15 arms"
Current tree (verified this turn): terminated_source.py 838 L, source_reflection.py 1101 L, and the C7/C8 arms are 14 and 17, with the C8 block running :197-:713 and the C7 block :896-:1676 - so the v7 line-range split at `:556` no longer matches the file and its per-gate arm counts are two and two low. Use the file:line anchors in the census body, not these. The same table's C9 row :595 "none ... `tests/test_abc.py:285` is a 1-D duct PEC control, not a port-plane measurement" and C10 row :596 "none" agree with the current tree.
The label-bearing per-gate tables are :442-446 (C1-C5) and :602-606 (C6-C10); C7 there reads "**partly** - the bound is external; the `R_src` it consumes is C8's, and C8's measured \u0393 is self-generated" (:603), C8 "**in kind** ... **not in value**" (:604).

## Evidence grade scale

EVIDENCE-GRADE SCALE - located, quoted, and bounded

PRIMARY LOCATION: docs/handover/te_review_v9_request.md (623 lines; the C12 design package, revision 4), Q5 "synthetic truth tests", :380-413, ratified at :526.

DEFINITION :384 (verbatim): "**A synthetic test is evidence about the code and about the model, and it is never evidence about the line.** We build the record, so the answer is known before the estimator runs, and the comparison that follows tests our arithmetic against our own construction. Whether that comparison carries any physical content depends entirely on where the known answer came from, and the three grades below differ in exactly that and in nothing else. Every arm proposed here must therefore be labelled with its grade, because the grade is the whole of what the arm can claim."

TABLE (header :386-387): `| grade | where the known answer comes from | what a pass establishes | what a pass cannot touch |`
  GRADE 1 (:388): "the estimator's own forward model" | "that there is no implementation bug against a stated model" | "a wrong model, which generator and estimator share and therefore reproduce exactly"
  GRADE 2 (:389): "an independent closed form of the same physics" | "that specification and implementation have not diverged" | "an error both derivations share"
  GRADE 3 (:390): "an outside standard, being characterised material, a canonical geometry or an independent instrument" | "a physical claim about the hardware path" | "nothing within its stated uncertainty"
WORKED DISTINCTION :394: the same record is GRADE 1 "when the inversion under test is the module's own algebra" and GRADE 2 "when checked against a closed form derived independently of the module, the shared `g` then being the only thing the two paths hold in common. Neither version touches the physical line, and neither can be reported as though it did."

CEILING RULE :392 (verbatim, middle sentences elided): "**The tree reaches GRADE 2 as a ceiling and not as a result, and C12 has achieved no grade at all.** GRADE 1 and GRADE 2 are software facts about a module and both are achievable here; GRADE 3 needs a characterisation standard that no part of this tree holds, so an arm at that grade cannot be written or run here. ... MEASURED is absent: this section states a test design and reports no record, no run and no gate outcome."

RATIFIED: RQ5 requested :412, RATIFIED :526 "| RQ5 | that GRADE 2 is the accepted ceiling for C12's software evidence | yes, and no arm at grade 1 or grade 2 may be reported as a physical validation. **ACCEPT** |" (the reviewer's refusal alternative, :526 last column: "requiring a grade-3 standard before C12 may be specified, which would block the capability indefinitely since no such standard exists in the tree").
Ratified again: docs/design/te_rulings_v10.md:208 "12. Grade 2 as the software-only evidence ceiling." (v10 in flux, read-only here).
Enforced in the return: docs/handover/te_conformance_v9_return.md:140 "| E5 grade 2 is not a physical validation, and grade 3 is out of reach here | ENFORCED | B:272, B:274, B:404 |"
Summary row of the package's own table: :49 "three grades of synthetic truth; the tree reaches grade 2, which is the ceiling a software-only test can reach".

SCOPE - what the scale does and does not cover:
  * Applies explicitly to C12's arms (the package is C12's design) and stands tree-wide ("The tree reaches GRADE 2 as a ceiling and not as a result, and C12 has achieved no grade at all").
  * It assigns NO grade to C7, C8, C9, C10 or C11 individually - no document does. Searched; the only per-capability labels in the tree are the audit labels below.
  * GRADE 3 is not merely unattained, it is unreachable here: no characterisation standard exists in the tree (:392), so an arm at that grade "cannot be written or run here".

SECOND, UNRELATED VOCABULARY - do not conflate (same word "grade" is used for both in the C8 status row, te_conformance_v9_return.md:150 "audit grade CONDITIONAL TRUTH"):
  docs/analysis/v7_assignment_report.md (title "The v7 assignment: implementer's report, part A1"; :3 "Status: analysis document") B1/B2 anti-vacuity audit, label set fixed at :949-951 "**INDEPENDENT TRUTH**, **CONDITIONAL TRUTH**, **VACUOUS**, **NOT BUILT** - and no others". §7.1 "The ten gates" table :1156-1169:
    C1 INDEPENDENT TRUTH (:1160) | C2 NOT BUILT (:1161) | C3 CONDITIONAL TRUTH (:1162) | C4 NOT BUILT (:1163) | C5 CONDITIONAL TRUTH (:1164) | C6 INDEPENDENT TRUTH (:1165) | C7 CONDITIONAL TRUTH (:1166) | C8 CONDITIONAL TRUTH (:1167) | C9 NOT BUILT (:1168) | C10 NOT BUILT (:1169)
    Distribution :1171-1173 "Two gates carry **INDEPENDENT TRUTH** (C1, C6), four carry **CONDITIONAL TRUTH** (C3, C5, C7, C8), four carry **NOT BUILT** (C2, C4, C9, C10), and **VACUOUS** is carried by none: the definition in B1 is met by nothing in this tree, which is a finding about the tree, not a clean score."
    Explicit status of these labels :1178 "The labels are audit labels about acceptance tests, not results" and :1175-1176 "No gate above is marked passed".
    These labels are about the *acceptance test's* independence, not about the strength of a synthetic known answer; they neither use nor imply GRADE 1/2/3.

THIRD VOCABULARY - source labels (per-number, not per-arm): docs/analysis/c7_c8_repair_report.md:25-27 "**CODE** - read from the tree at the cited line. **ALGEBRA** - derived here from the premises stated beside it. **MODEL-SYNTHETIC** - a declared or simulated quantity. **MEASURED** - a value obtained from the physical apparatus. No **MEASURED** value appears in this document". Same axis as the scale's "evidence about the line", stated per quantity rather than per arm.

ANSWER TO "does the repo have an evidence-grade scale": YES - one, three numbers, in the C12 package (te_review_v9_request.md :384-392), ratified as RQ5 (:526) and as v10 ruling 12 (:208). It is a software-evidence ceiling, not a per-capability score, and nothing in the tree grades C7..C11 against it.

## Provenance

The tables and status blocks above were assembled without paraphrase from a stored working payload for revision 4 of the TE 
review request. The grade definitions were written from the project's own evidence record. No per-capability grade was assigned 
in this assembly step and no capability is asserted as passed; quoted gate wording is verbatim, including wording that disclaims the result.
