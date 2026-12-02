# v6 review packet — `docs/prereg/prereg_pulse_reflection_v6.md`

**Verified state (HEAD `2331942`):** 1,082 lines, 74,800 B, sha256 `9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2`; `git diff --name-only` on this path → **0 changed paths** (working tree == HEAD). Companion files: `docs/prereg/prereg_pulse_reflection_v5.md` (513 L), `offline_referral_protocol_v1.md` (485 L), `prereg_pulse_reflection_v4.md` (251 L).
**The document says of itself:** PROPOSED / FROZEN AT FILING / NOT EXECUTED / NO DATA COLLECTED; Part 2 = §7–§13 of this same file (§1.2); one artefact, one freeze (header table).
**Authority rule:** the document governs. Where this packet and the document differ, the document wins; every difference found is listed in §D. `ABSENT` marks a value or artefact that does not exist.

WARNING: the 'Step 5' ordering table below is superseded — see the NOTE at the end of this file and docs/handover/v6_order_comparison.md. Do not rely on it.

## Step 1 — Handover / onboarding docs

| Question | Finding |
|---|---|
| `docs/handover/` | **ABSENT** before this packet (`ls: cannot access 'docs/handover'`) — created by this file only |
| Internal onboarding doc for the §7 gates (a "system engineer" starter) | **ABSENT** — no file outside the prereg names C1–C10 (whole-repo grep for gate vocabulary: single hit, `tools/host/c1-audit/spectrum_report.py`) |
| "handover" / "onboard" documents on disk | present but none is a gate on-ramp: `docs/te_briefing.md` (142 L, briefing for an *external* waveguide expert, 6 questions), `docs/CHECKPOINT_RESUME.md`, `docs/RUNBOOK_HOST_SOLVES.md`, `docs/design/onboarding/03_KNOWN_BUGS.md`, `docs/design/GEN12_HANDOFF_STATE.md`, `reports/2026-11-14_22-09-01_Onboarding_pack_for_Gen_13___curated_reading___96_.md` |
| Net | a new engineer has no document that says "start here, gates C1–C10 are what you must build". This packet is the closest thing; it is a review aid, not a substitute for §7. |

## Step 2 — Identity and section map (line numbers are authoritative)

| § | Line | Content |
|---|---|---|
| 1 | 27 | Status and scope — §1.1 prospective (28), §1.2 naming: one file, two version numbers (46), §1.3 frozen predecessors (58), §1.4 scope (76) |
| 2 | 106 | What was retired and why (the v1 magnitude-referral estimator) |
| 3 | 209 | Definitions and reference planes |
| 4 | 271 | Level 1 — local wave separation at one plane |
| 5 | 376 | Level 2 — referral to a common plane |
| 6 | 459 | Phase measurement and the phase gate |
| 7 | 666 | **Capability gates** — C1 675, C2 694, C3 711, C4 729, C5 750, C6 769, C7 788, C8 802, C9 817, C10 832, `**Closing rule.**` 848 |
| 8 | 854 | Acquisition requirements — eligibility screen table 856–895 |
| 9 | 896 | Uncertainty reporting |
| 10 | 926 | Resolution of the five ambiguities — 10.1 932, 10.2 946, 10.3 959, 10.4 973, 10.5 985 |
| 11 | 997 | **Prohibitions** — P-7 1002, P-8 1005, P-9 1008, P-10 1012, P-11 1015 (P-1…P-6 stand in Part 1 §2.4) |
| 12 | 1021 | **Milestone sequence** — items 1028, 1030, 1031, 1033, 1035, 1037, 1039, 1041, 1044, 1046 |
| 13 | 1054 | What this document cannot do + *Open items requiring theory review* (2 items, from 1075) |

Counts re-derived: 10 `### C` headings, 10 §12 numbered items, 5 P-bullets in §11 (P-7…P-11) + 6 inherited (P-1…P-6). **Naming caveat:** the header metadata table has a `Part 2` row but no `Part 1` row; "Part 1" is only defined by §1.2 (Part 1 = §1–§6 of this file). Every "Part 1 §x.y" cross-reference therefore resolves inside this file, not to `prereg_pulse_reflection_v5.md`.

## Step 3 — Capability gates C1–C10 (`## 7`, L666)

Each gate carries exactly four labelled fields — `Requirement.` / `Acceptance test.` / `Passing licenses.` / `Passing does NOT license.` — uniformly, 10/10. There is no "Observable acceptance test" label.

| Gate | Requirement (compressed) | Acceptance test (compressed) |
|---|---|---|
| **C1** L675 | Every station plane presents V(t) and I(t) (or E and H) from the same run, same step grid, same time origin; one field alone is not a station. | Closed-form single travelling wave sampled at one plane with both probes on identical grids, form V/I; pass if the complex ratio returns the sampled cross-section's impedance (48.0237405 Ω quasistatic, line of record) inside a bound declared **before** the test, carried as a bar not a point. |
| **C2** L694 | Z0 used to form Γ must come from the same cross-section the probes sampled, and its definition (power-current / power-voltage / quasistatic) must be named — two definitions give two Γ. | Compute \|Γ\| twice from one record, once per candidate impedance, print both plus the induced \|Γ\| shift from the Part 1 §4 sensitivity expression at the reported Z0, shift as a complex bar; a single \|Γ\| with no definition named fails by construction. |
| **C3** L711 | Local wave separation demonstrated against a **known synthetic Γ** before any record is analysed — the gate v1 never passed; cheapest gate in the document. | Three synthetic cases on one step grid — pure forward (Γ=0), pure standing (\|Γ\|=1, known phase), intermediate \|Γ\| at known phase; pass if recovered magnitude and phase land inside pre-declared bounds, and the three recoveries are reported **separately** (a pooled statistic hides the failing case). |
| **C4** L729 | Phase accuracy demonstrated on synthetic fractional-delay records before any record phase is quoted; bias and uncertainty reported as two separate numbers. | Inject a known sub-step delay, run the intended picker, report (a) mean offset = bias and (b) propagated or scattered uncertainty; pass if bias-corrected uncertainty < per-pair T_beta of the strictest admitted pair — 1.5960 steps p-p for 60–120 (1.1171 if 18–60 is admitted) — with the image-bias correction (3.8879 deg mean; meandering 2.4747 deg) applied and printed for real-tone records; an interpolation step is never an error bar. |
| **C5** L750 | The analysis window must be settled to a stated fraction of its asymptotic value, and the truncation residual estimated and reported — never assumed zero. | Print the settle lengths (10 525 / 18 506 / 18 964 steps at 60 / 120 / 200 GHz), the window actually available in steps and time, and the truncation residual with its bar; pass if the window ≥ settle length for that operating point **or** the residual is bounded below the tolerance being judged, stated as an explicit comparison. |
| **C6** L769 | Level 2 requires a propagation constant qualified by a route **independent of the reflection record being referred**: α and β each measured with uncertainty, not jointly fitted from the same data. | Report α and β from independent routes (two-plane phase progression for β; transmission or calorimetric route for α) with bars, then compare fitted α̂ against them; pass on agreement inside combined bars, or disagreement reported as failure of the referral; dof and χ² printed with every fit. Not a Level 1 prerequisite. |
| **C7** L788 | A terminated-port source is **opt-in**; its R_src must be justified by a number, a physical basis and an uncertainty. Default remains PEC. | Print R_src with a bar and its physical basis, and run the same case with the PEC default, printing the shift in \|Γ\|; pass if both runs are printed, R_src justified, and the shift bounded and reported as its own term. |
| **C8** L802 | Source reflection at the port plane is measured **directly**, with uncertainty — never inferred from a fit residual. | Drive the source into a known termination at the port plane and measure the reflected wave there with the C1 probe pair; report magnitude and phase with bars and name the defining record; pass if measurement, bars and record are all printed. |
| **C9** L817 | The PEC control — \|Γ\| = 1, phase = π — must be **re-passed under the new acquisition path**; it is not inherited from the frozen runs. | Run the short-circuit control on the new path, report \|Γ\| and phase with bars against ideal values, print the frozen runs' control numbers beside it **as context only**; pass if the new numbers meet the declared bars and the comparison is printed as a comparison. |
| **C10** L832 | Any absorbing-boundary claim requires the boundary's reflection validated against a known load over a stated band with uncertainty; gated behind C1–C9 because the residual is measured with the instrument those gates qualify. | Place a known load, run the domain with the absorbing boundary in place, report residual reflection per frequency across the stated band with bars; pass if the residual stands below the tolerance the intended claim needs, stated per frequency and band-wide. |

**Closing rule (L848, verbatim sense):** "A passing code test is not a validated measurement" — every acceptance test is a procedure plus a stated pass condition, and a gate passes only when that procedure runs on a record with the outcome reported (record named, numbers printed, bars attached). No gate is passed by argument, inheritance or review alone.

## Step 4 — Repository inventory (what the gates would have to run on)

| Artefact | Size | State |
|---|---|---|
| `emfit/` (solver library) | 46 top-level `.py`, 34,064 L | self-describes as "Finite Integration Technique (FIT)" (`emfit/__init__.py:1`); largest `emfit/studies.py` 7,097 L; `mode2d.py` 2,550; `ports.py` 1,918; `modal.py` 1,014; `evolve.py` 840; `pml.py` 808 |
| `tools/host/pulse-reflection/` | `run_pulse.py` 2,838 L, `analyze_offline_referral.py` 833 L, `run_pulse.sh` 140 L | the v1/protocol-v1 path; `out/` holds `pulse_pec_capture.npz`, `pulse_pml_capture.npz`, `pulse_{pec,pml}_result.json`, `offline_referral_result.json`, `pulse_summary.json`, `run_pulse.log`; local preregs v1 258 L, v2 317 L, v3 126 L (superseded by `docs/prereg/`) |
| `tools/host/c1-audit/` | `c1_audit.py`, `spectrum_report.py`, `pecbox_variant.py`, `pecbox_run.sh`, `run.sh` + `out/`, `out_v2/`, `out_pec_v2/` | only place in the repo whose name matches a v6 gate (C1) |
| `tools/host/pml-validation/` | `run_s0_pecbox.py`, `plane_voltage.py`, `alpha_bias_check.py` + `evidence/`, `out/`, `README.md` | nearest thing to a C10 harness; no known-load residual table against a stated band |
| `tools/host/box/` | `boxstudy.py`, `trackA_energy.py` (the only `n_guard` consumers), `box_width_verdict.py`, `box_extract_selftest.py` | diagnostic + production drivers for the β work; per `docs/te_briefing.md` §5a production never passes `n_guard` |
| `evidence/` | 244 files | subdirs `referee/` (port_it/port_ut/it/ut trees, `s11_extraction.json`), `referral_diagnostic/`, `phase_budget/`, `matrix_audit/`, `h_refine/`, `strip_width/`, `box_sweep/`, `rung_c/`, `showcase/`, `board_poc/`, `logs/` |
| `evidence/phase_budget/` | `SUMMARY.md` + `phase_budget.json` + `phase_budget.py` | derived timing/phase budget, "0 solves, 0 simulations" — the one frozen artefact the gates cite for C4/C5 numbers |
| `docs/` | 250 files | `prereg/` 5, `design/` 173, `report/` 33, `kb/` 18, `figures/` 19, `infra/` 2 |

**Coverage finding:** no artefact is named after C1–C10 and none states a gate pass condition, a declared bar, or a record name per §7. In §7's own terms (Closing rule) **zero gates are passed**: `ABSENT` — every one of the ten. The frozen v1/β material (`evidence/`, `docs/report/`) predates this text and is cited, not re-scored.

## Step 5 — §12 milestone sequence vs proposed TE order

§12 (L1021–1053) is 10 numbered items and states its own provenance: "*No round-4 sequencing ruling was recovered from the repository*"; the sequence is "the implementer's own mapping onto the gates of §7, offered as a plan of work". Independent check: repo-wide grep for `round-4` under `docs/` and `evidence/` returns **only** that sentence plus unrelated `round(4.8/h)` arithmetic → the claim is corroborated (`ABSENT`: no round-4 ruling on disk).

| Proposed TE order (9 work steps + terminal C10) | §12 step | Gate | Delta vs §12 |
|---|---|---|---|
| **P1** Freeze v6 as filed; confirm it authorises no run (P-7) | 1 (L1028) | none | same — and §12 places **nothing** before step 1: no gate, no acquisition, no analysis precedes the freeze. Verified, no flag. |
| **P2** Probe pairing & synchronisation (both probes, one grid, one origin) | 2 (L1030) | C1 | same — C1 blocks every other gate (§8 makes a single-probe plane unusable) |
| **P3** Known-Γ synthetic harness, three cases reported separately | 4 (L1031) | C3 | **moved ahead of C2.** §12 puts C2 at step 3 and says C3 "depends on C1 and C2"; §7's C3 text uses only closed-form synthetic templates and names no impedance, so the C2 dependency is stricter than the gate text supports. C3 is also the gate the document calls cheapest and the one v1 never passed. |
| **P4** Impedance definition + cross-section + sensitivity pair | 3 | C2 | after C3, not before; needs only the C1 probe pair |
| **P5** Picker characterisation on synthetic fractional delays (bias ≠ uncertainty) | 5 (L1033) | C4 | same |
| **P6** Settle / window path with truncation residual | 6 (L1035) | C5 | same; §12 says C5 "depends on C3" — §7's C5 needs only the record in hand and the Part 1 §6.2 settle lengths, so C5 can run in parallel with P5. Not a defect, an over-constraint. |
| **P7** PEC control re-passed on the new path | 7 (L1037), split | C9 | **split out of §12 step 7.** C9 needs only the qualified probe pair and a short circuit — no terminated source, no R_src, no source-reflection measurement — so it can pass before any C7/C8 work. |
| **P8** Terminated source: R_src justified, then direct source-reflection measurement | 7, split | C7 → C8 | C8 before any Γ is quoted from such a run (§7 C7 "Passing does NOT license") |
| **P9** First eligible acquisition under §8, then independent-route α/β qualification → Level 2 referral | 8 (L1039) + 9 (L1041), merged | none → C6 | §12 keeps acquisition (8) and C6 (9) apart. The merge is editorial: C6 cannot run before records exist, so §12's order is forced, not optional. |
| **P10** Absorbing boundary validated against a known load over a stated band | 10 (L1046) | C10 | same, last in both — its residual is measured with the instrument C1–C9 qualify (§7 C10 says exactly this) |

Gate coverage check: each of C1–C10 appears exactly once in §12 (2→C1, 3→C2, 4→C3, 5→C4, 6→C5, 7→C9/C7/C8, 9→C6, 10→C10) — no gate omitted, none double-counted. §12's two "properties that matter more than its numbering" (L1050–1053) hold under the proposed order too: no campaign record precedes the gates (all instrument work is P1–P8), and a failing gate returns to its own step.

## D — Discrepancies and open flags

| # | Kind | Finding |
|---|---|---|
| D1 | broken reference | §1.3 lists `docs/report/offline_referral_result_v1.md` "(+ `.json`)". The `.md` exists (13,056 B); **`docs/report/offline_referral_result_v1.json` is ABSENT**. A JSON of that name lives at `evidence/referral_diagnostic/offline_referral_result_v1.json`. Cite the evidence path or drop the ".json". |
| D2 | missing metadata | header table has a `Part 2` row but no `Part 1` row; "Part 1" is defined only in §1.2 prose. Affects ~30 "Part 1 §x.y" cross-references, which are otherwise self-consistent. |
| D3 | scheme naming mismatch | v6 names the discretisation exactly **once**, in passing: L327 "the **FDTD** cross-section actually run"; "FIT" / "finite integration" occur **0 times** (`ABSENT`), and §7 says only "the instrument" (14 occurrences) / "the solver" (4). `emfit/__init__.py:1` self-describes the library as **FIT** ("Finite Integration Technique"), and `docs/te_briefing.md` calls it FDTD. The gates therefore never name the code they must run against, and the two names in circulation are not synonyms. |
| D4 | gate coverage | no code, evidence file or test names C1–C10; the only name-level match is the directory `tools/host/c1-audit/`. All ten gates: **unpassed / `ABSENT`**. |
| D5 | §12 provenance | §12's "no round-4 ruling recovered" claim is corroborated by this survey (see Step 5) — nothing to correct, recorded so it is not re-litigated. |
| D6 | §12 vs §7 dependency strength | §12 steps 4 and 6 assert dependencies (C3→C2, C5→C3) that the corresponding §7 gate texts do not require. Harmless but over-constraining; see Step 5 P3/P6. |
| D7 | numbering vs text | §7's gate count (10) and §12's item count (10) agree, but §12 step 7 bundles three gates while §7 §7 presents them as independent gates with independent pass conditions. Splitting costs nothing; bundling hides which of the three passed. |

## Commands used (all read-only)

`git_read` (`log`/`diff --name-only`, containerized mode; **`git` binary is absent from this container**) · `sha256sum`, `wc -l`, `ls`, `find`, `sed -n`, `grep -rn` (patterns: `onboard|handover|system engineer`, `round-4`, `fdtd|FIT`, `capability gate|gate C[0-9]`, `n_guard`) · `python3` for the JSON inventory. No file other than this one was created, modified or deleted; no solver, test or host run was executed.
NOTE: the Step 5 ordering table was built without the supplied order list and is SUPERSEDED by docs/handover/v6_order_comparison.md.
