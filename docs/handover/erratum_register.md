# Erratum register — `docs/prereg/prereg_pulse_reflection_v6.md`

**Artefact under register:** `docs/prereg/prereg_pulse_reflection_v6.md`, 1082 lines, 74 800 B,
sha256 `9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2`.
Measured at read time and re-measured after this file was written; unchanged both times.

**Standing of this file.** This is a register of defects in a FILED AND FROZEN document. **Nothing here is
fixed.** The frozen text is read-only and was not modified, not by one byte, in the course of producing this
register. Every correction lands in a future v7.

**Method.** Every entry below was verified against the artefact itself (`grep -n` / `awk NR` / `sha256sum` /
`wc -c` / `test -e` / `find`), not against any summary — including any summary that may be wrong. Where a claim
supplied to the author of this register was found to be mis-stated, the correction is recorded in that entry and
flagged **[CORRECTED]**. Where verification failed, the item is marked **UNVERIFIED**. Line numbers are those of
the frozen prereg unless another file is named. `/workspace` only; no simulations, no host runs, no code changes.

---

## E1 — BROKEN CITATION (§1.3)

**The defect.** §1.3 runs from line 58 to line 71. Its frozen-predecessor table row for the v1 result record is
line 64, verbatim:

```
64:| `docs/report/offline_referral_result_v1.md` (+ `.json`) | the executed v1 analysis and its criterion outcomes | **Frozen. Not re-scored, not re-interpreted.** Cited in §2 only for numbers it already states. |
```

The parenthetical `(+ `.json`)` asserts a sibling JSON of the same stem in the same directory.

**[CORRECTED — wording of the incoming claim].** The literal string `docs/report/offline_referral_result_v1.json`
does **not** occur in the prereg: `grep -c -F 'docs/report/offline_referral_result_v1.json'` → `0`. What §1.3
actually does is cite the `.md` and imply a sibling `.json` by the `(+ `.json`)` parenthetical. The defect is
real; the description "§1.3 cites `docs/report/offline_referral_result_v1.json`" over-states it, and the
distinction matters for what v7 must change (see the second half of this entry).

**Verification — paths and sizes.**

| Path | Exists? | Bytes | sha256 |
|---|---|---|---|
| `docs/report/offline_referral_result_v1.md` | **YES** | **13 056** | `f7910c3845ac2305ec5e51a1bb4ff73cf2c0bd04fd25caae0e51a0f74d80af8f` |
| `docs/report/offline_referral_result_v1.json` | **ABSENT** | — | — |
| `evidence/referral_diagnostic/offline_referral_result_v1.json` | **YES** | **35 499** | `e306052a7df93d54f54a1181e20317c1db37b122208655d6f70aa5f35240d2aa` |
| `evidence/referral_diagnostic/SUMMARY.md` | YES | 2 461 | — |
| `tools/host/pulse-reflection/out/offline_referral_result.json` | YES | 35 499 | `e306052a…40d2aa` (**byte-identical** to the evidence copy) |

`test -e docs/report/offline_referral_result_v1.json` → false. `find . -name '*offline_referral_result*'` over
the whole workspace returns exactly three paths: the two JSONs above and the `.md`. There is no JSON in
`docs/report/` at all.

**Which JSON the `.md` itself names.** `docs/report/offline_referral_result_v1.md:7`, verbatim:
"**Machine-readable record:** `tools/host/pulse-reflection/out/offline_referral_result.json`". So the result
record and its machine-readable companion are **not** directory siblings; they are related by content. The
`evidence/referral_diagnostic/` copy is a byte-identical archiving of that same file. v7 therefore has three
defensible options — name `tools/host/pulse-reflection/out/offline_referral_result.json` (the path the record
itself names), name `evidence/referral_diagnostic/offline_referral_result_v1.json` (the path the rest of the
evidence tree uses), or drop the `(+ `.json`)` — and only one of them should be chosen.

**Second citation of the same stem — NOT defective.** §2.1 Provenance, lines 143–144, verbatim:

```
143:Provenance: commit `94753f2`; `evidence/referral_diagnostic/SUMMARY.md` and
144:`.../offline_referral_result_v1.json`; criterion rules from protocol v1.
```

Line 144 uses an elision, not a wrong path, and the `.../` resolves to `evidence/referral_diagnostic/` carried
from the previous line — which is exactly where the JSON lives. **This line resolves correctly and is outside
the erratum.** Only line 64 is cited for correction. Recorded so that v7 does not "fix" a line that is right.

**Ruling already on record (verified).** `docs/handover/v6_review_packet.md:95` (entry D1) states: "§1.3 lists
`docs/report/offline_referral_result_v1.md` "(+ `.json`)". The `.md` exists (13,056 B); **`docs/report/offline_referral_result_v1.json`
is ABSENT**. A JSON of that name lives at `evidence/referral_diagnostic/offline_referral_result_v1.json`. Cite
the evidence path or drop the ".json"." The same finding is registered as erratum E1 in
`docs/handover/te_review_v6_request.md:55` (item M2). This register's own byte count (13 056 B) agrees with D1.

**UNVERIFIED.** The brief states that "a theory reviewer has already ruled that v7 must name the actual paths and
must not continue to cite a non-existent one." A *request* for that ruling (`te_review_v6_request.md:55`) and a
review packet's finding in the same sense (`v6_review_packet.md:95`) are on record and were found. **No document
recording a returned theory ruling was found** in `docs/handover/`, and no authorship line in either file
establishes who ruled. The substance of the ruling is consistent with the artefact; its provenance is
**UNVERIFIED**.

---

## E2 — UNIT DEFECT: STATION INDEX LABELLED AS FREQUENCY

This is the substantive entry. The claim under test is that the prereg attaches the unit GHz to four numerals
that are station indices in the frozen data. Verified clause by clause.

### E2(a) — The prereg declares exactly one pulse frequency

Line 470, with its continuation at 471, verbatim:

```
470:Conversions, stated once, from the frozen configuration (f_pulse = 5.83 GHz, DT_FROZEN =
471:5.084199652082656e-13 s = 0.508420 ps):
```

Echoes of the same single value: `464` "trusted to a degree needs a time reference good to 0.48 ps at f = 5.83 GHz,
about one time step (dt ="; `884` "1.067072 deg at dt 5.084199652082656e-13 s and f_pulse 5.83e9 (Part 1 §6.2)";
`990` "number — one step is 1.067072 deg at dt 5.084199652082656e-13 s and f_pulse 5.83e9". Used symbolically at
`473`/`474` and named without a value at `865`.

Exhaustive checks: `grep -c 'GHz'` → 13 occurrences on 12 lines (listed in full under E2(b) below), of which
exactly **three** attach to the pulse frequency (`464`, `470`, `646`), one is a table header (`477`) and the
remaining **nine lines** attach the unit to 18/60/120/200. `grep -n -e '5[.]82'` → **0** matches: the CW tone
(5.827786408e9 Hz in `evidence/phase_budget/SUMMARY.md:22`) is never numbered in the prereg; the only mention of
it is unnumbered, `766` "move to the CW". So: **one** declared pulse frequency, **5.83 GHz**. Verified against the
frozen configuration in `tools/host/pulse-reflection/run_pulse.py:53`: "F_PULSE = 5.83e9  # s4: MS_F_PULSE_GHZ, NOT
the CW tone 5.827786408e9".

### E2(b) — Every line where GHz is attached to 18/60/120/200 rather than to the pulse frequency

Ten occurrences on nine lines: **477, 572, 573 (two), 574, 576, 648, 649, 756, 877**. Quoted verbatim:

- `477` — "| Pair (GHz) | Nominal relative phase (deg) | T_beta,ij (deg) | deg per step | T_beta (ps) | T_beta (steps) | v1 status |"
  (table header; its data rows at `479`–`481` are `| 60–120 | …`, `| 120–200 | …`, `| 18–60 | …`)
- `572` — "  (SUMMARY.md §4): 60 GHz, gain 0.5127, 6.89 round trips, 10 525 steps, allowed residual tan(T_beta) 2.97%;"
- `573` — "  120 GHz, 0.6839, 12.12 round trips, 18 506 steps, 3.97%; 200 GHz, 0.6902, 12.42 round trips, 18 964"
- `574` — "  steps, 2.08%; 18 GHz, gain 1.2104, **no decay**. Against the 3200-step record in use these are **3.3x to"
- `576` — "  and cannot serve 18 GHz under this account at all."
- `648` — "- **18–60 has never been evaluated.** SUMMARY.md §4's settle analysis covers the 60, 120 and 200 GHz"
- `649` — "  operating points and records at 18 GHz only gain 1.2104 with no decay. The 18–60 row is carried solely"
- `756` — "18506 / 18964 steps at the 60 / 120 / 200 GHz operating points), the window actually available converted to"
- `877` — "18964 steps at 60 / 120 / 200 GHz). A record shorter than that has no settled window at that point, and no"

The three occurrences NOT in this list are the pulse frequency (`464`, `470`, `646`); `646` reads "tabulated
1.067072. The tabulated value is the internally consistent one (360 x 5.83 GHz x 0.508420 ps)".

### E2(c) — What the prereg's own cited source calls those same numbers

The prereg attributes the four bullets at `571`–`576` to "SUMMARY.md §4" (`572`). In
`evidence/phase_budget/SUMMARY.md` §4 (heading start line 99), the table header is line 118, verbatim:

```
118:| station | gain per round trip | round trips to 1 % | steps needed (1 % settled) | allowed residual `tan(T_beta)` |
```

and the row for 18 is line 123, verbatim:

```
123:| 18 | 1.2104 | — | (grows; no decay) | — |
```

(preceded by `120:| 60 | 0.5127 | 6.89 | **10 525** | 2.97 % |`, `121:| 120 | 0.6839 | 12.12 | **18 506** | 3.97 % |`,
`122:| 200 | 0.6902 | 12.42 | **18 964** | 2.08 % |`).

**What the source calls them: stations, and cells.** The column header is "station". The document title
(`SUMMARY.md:1`) is "Phase budget — derived timing/phase requirements per **station pair**". And the sentence
about cell 18, `SUMMARY.md:126` (continuing from `125`), verbatim:

```
125:The stored record is **3200 steps**, i.e. a 1 %-settled window needs **3.3x to 5.9x the record
126:length**. Cell 18 does not decay at all in the stored record, which is independent corroboration of
127:its A5 exclusion.
```

So the source uses **both** words for the same object: "station 18" in the table, "Cell 18" in the prose, and
`SUMMARY.md:38` "the **conditional** pair 18-60, which was **not evaluated** after the **cell-18 exclusion**".
The prereg writes "18 GHz" where the source it cites writes "station 18" / "Cell 18".

### E2(d) — The fact: those four numbers are station indices / cell indices. The unit label is wrong. No number is wrong.

Stated plainly, as fact, with independent verification from three frozen artefacts:

1. `tools/host/pulse-reflection/run_pulse.py:56`, verbatim:
   "STATIONS = (18, 60, 120, 200)        # s6: x cells; 200 is the last admissible one".
   The frozen configuration defines 18/60/120/200 as a tuple of **x cells**. This is the decisive line.
2. `docs/prereg/offline_referral_protocol_v1.md` (frozen) §3.4, line 249 header and rows 251–254, verbatim:
   "| cell | `d` (m) | nominal referred phase | beta tolerance (`0.007548 x nominal`) |" followed by
   "| 18 | 0.11253333 | 1586.947 deg | 11.978 deg |", "| 60 | 0.10133333 | 1429.004 deg | 10.786 deg |",
   "| 120 | 0.08533333 | 1203.372 deg | 9.083 deg |", "| 200 | 0.064 | 902.529 deg | 6.812 deg |".
   The column header is "cell"; each row carries a distinct physical distance and a distinct referred phase.
   Same file, line 165: "d(x) = (PEC_FACE_CELL - x) * CELL          cells: 422, 380, 320, 240" — i.e.
   440−18=422, 440−60=380, 440−120=320, 440−200=240 cells. A frequency does not have a distance to a reflector.
3. `docs/report/offline_referral_result_v1.md` (the frozen v1 record): line 15 states the stored capture has
   "cells 18/60/120/200", and line 17 states the frozen constants include "STATIONS 18/60/120/200".

**Conclusion of fact:** the same four numbers — 18, 60, 120, 200 — are station indices / cell indices in the
frozen data, and the prereg's "GHz" label on them is a **unit error**. **The numbers are unchanged and no number
is wrong.** Only the unit label is wrong. A v7 correction replaces "N GHz" with "station N" (or "cell N") and
changes no numeral, no gain, no round-trip count, no step count, no tolerance and no gate.

**Corroborating internal inconsistency in the prereg itself.** The prereg already uses the correct word
elsewhere for the same object: `135` "cell 18: abs(ratio)(O1) = 1.3102184 vs (O2) = 1.1206251, difference
0.189593 vs 0.002017 | **FAIL**, 94.0x; **cell 18 excluded from the fit**"; `139` "A5 station exclusion"; `133`
"dof = 1 (two fitted parameters, **four stations**)"; and `219` "Positions are recorded in **cell index (primary
key)** and metres (CELL = 2.6666666666666667e-4 m)". The GHz usage is confined to §6 and to the Part 2 gates
that quote §6 — the prereg is not uniformly wrong, it is wrong only where §6 attaches a unit.

### E2(e) — INFERENCE (not a document statement; for the reviewer to ratify)

**This subsection is an implementer inference. It is not a quote and it is not a statement of the document. It
is recorded here for a reviewer to ratify or reject.**

- **Verified premise.** The settle lengths the prereg cites for the same labels rise monotonically with the
  label. `572`–`573`, verbatim: "10 525 steps" (60), "18 506 steps" (120), "18 964 steps" (200). Strictly
  increasing in the label: 10 525 < 18 506 < 18 964. The fourth label, 18, has no finite value: "18 GHz, gain
  1.2104, **no decay**" (`574`), which the source states as "(grows; no decay)" (`SUMMARY.md:123`).
- **The inference.** Read the four labels as **distances from the source**, a monotone settle requirement is the
  expected ordering. Read them as **frequencies at fixed geometry**, no such ordering is explained: nothing in
  the geometry, and nothing in the source's own stated basis, makes a fixed station need monotonically longer to
  settle at a higher frequency. The inference therefore **favours the station reading**.
- **What verification supports.** The label order does coincide with distance-from-source order. With the source
  at `IX_PORT 7` (`run_pulse.py:49`) and stations at cells 18/60/120/200 (`run_pulse.py:56`), the path lengths
  are 11, 53, 113 and 193 cells — increasing in the label, as the inference requires (`protocol_v1:170` gives the
  driver's own `t_inc = t0 + (cell-7)*spc`).
- **What verification does NOT support, recorded so the reviewer is not misled.** (i) The source's stated driver
  of the settle cost is the **gain per round trip** against a round trip of fixed length — `SUMMARY.md:116` "one
  source round trip = `2*(440-7)*spc = 1526.58` steps" — not distance. (ii) Distance **to the reflector** runs the
  other way: `protocol_v1:166` gives 0.11253333, 0.10133333, 0.08533333, 0.064 m for 18, 60, 120, 200, i.e.
  decreasing in the label. The ordering argument is therefore **supporting, not decisive**; it is not offered as
  proof. (iii) A cleaner, non-ordering observation is available from the same table: the gain per round trip
  takes four **different** values at one geometry (0.5127 / 0.6839 / 0.6902 / 1.2104 at `SUMMARY.md:120`–`123`,
  reproduced at `572`–`574`). Four different gains is natural for four different **positions**; at one fixed
  geometry it is unexplained for four **frequencies**. The reviewer may prefer this as the corroboration.
- **Standing.** Neither the ordering nor the gain-spread observation is stated anywhere in the frozen prereg. The
  document does not argue for either. It is offered only as an inference consistent with E2(d)'s verified fact,
  and it is **not a document statement**.

### E2(f) — Consequence for the record

The exclusion of the 18–60 pair rests on a settle/decay argument about a **station**, not about a frequency.
Chain, verbatim:

- `SUMMARY.md:126` — "Cell 18 does not decay at all in the stored record, which is independent corroboration of
  its A5 exclusion."
- `SUMMARY.md:38` — "…the **conditional** pair 18-60, which was **not evaluated** after the **cell-18 exclusion**
  — not to a primary pair."
- `protocol_v1:295`–`298` — "`60-120` and `120-200` are primary because both stations' first returns are extracted
  without the near-field overlap recorded for cell 18. **`18-60` is evaluated only if A5 passes**; if A5 fails,
  cell 18 is **excluded with its reason on record**…"
- `prereg:648`–`651` — "- **18–60 has never been evaluated.** SUMMARY.md §4's settle analysis covers the 60, 120
  and 200 GHz / operating points and records at 18 GHz only gain 1.2104 with no decay. The 18–60 row is carried
  solely / because protocol v1 listed the pair; its 1.1171 steps is not a measured requirement and the pair
  cannot / be treated like the others."

**No quantitative result changes.** Every number in the chain — 1.2104, 94.0x, dof 1, 1.1171 steps, 1.192 deg —
stands exactly as filed. The defect is a mislabel on the *subject* of the argument: the argument is about
**station 18** not decaying, and reading "18 GHz" as a frequency would make the argument about a tone that the
frozen data never produced. **Every "N GHz" phrase listed in E2(b) is dimensionally wrong and must be corrected
in v7**; the correction is a wording correction, not a numerical one.

### E2(g) — Internal textual tension found during verification (recorded, not adjudicated)

Two passages characterise the "strictest" pair differently. Both verbatim:

```
556:difference. *Requirement:* Δt = **1.5960 steps peak-to-peak** for 60–120, the strictest applicable pair
557:(120–200 needs 2.1283; 18–60's 1.1171 is not evaluated). *Status:* the picker does not exist — protocol
```

(from §6.6, ROUTE A; the phrase "the strictest applicable pair" is at line 556)

```
1079:   evaluated it (Part 1 §6.9), so its 1.192 deg — 1.1171 steps peak-to-peak — is carried but unused. It is
1080:   the strictest T_beta of the three pairs, and re-admitting it tightens the phase gate materially for a
```

(from "Open items requiring theory review", item 2; the phrase "the strictest T_beta of the three pairs" is at
line 1080).

Both statements are true of what each names: 18–60 carries the smallest T_beta of the three pairs (1.192 deg
against 1.703 and 2.271 deg — `protocol_v1:291`–`293`, `prereg:479`–`481`), while 60–120 is the strictest pair
that is actually *applicable*, 18–60 being conditional and never evaluated. **Read with "applicable" as
excluding the conditional pair, the two sentences are not contradictory.** But the wording invites the
misreading: §6.6 asserts "the strictest" of a set in one breath and names a stricter member of that set in the
next (`557` "18–60's 1.1171 is not evaluated"), and the open item's "of the three pairs" is a different set from
§6.6's "applicable". **This register does not adjudicate whether v7 should reword; it records the tension and
the reading under which it dissolves.** Note also that `557` states 18–60's timing term as "1.1171" where
`479`–`481` gives T_beta in steps as 1.1171 and the tolerance in degrees as 1.192 — the two are the same
requirement in different units (`479`–`481` table columns), not a second discrepancy.

---

## E3 — VACUOUS ACCEPTANCE CASE: `C3` case (i) (§7)

**The defect.** `C3`'s acceptance test reads, verbatim (`:716-718`):

```
716:**Acceptance test.** Three synthetic cases, each with closed-form incident and reflected templates laid on
717:the same step grid: (i) pure forward, Gamma = 0; (ii) pure standing, |Gamma| = 1 at a known phase; (iii) an
718:intermediate |Gamma| at a known phase. Pass condition: recovered magnitude and phase land inside bounds
```

Case (i) cannot discriminate separation. An estimator that performs no separation at all and returns
`v_plus = v1`, `v_minus = 0` reproduces `Gamma = 0` **exactly** and passes case (i) in every form the code
offers — including the form with no impedance in it, at a matched `beta`. The gate v1 never passed, and "the
cheapest gate in the document" (`:713`–`:714`), therefore admits a case that a null splitter passes, while
the licence it grants is "Reading forward and reflected amplitudes separately at a plane that satisfies C1,
and reporting Gamma_loc(x_s) from a record" (`:722`–`:723`).

**Verification — the three forms, and what each reports on.** `emfit/ports.py:681`
(`travelling_waves(v1, v2, d, beta)`, returned at `:723`), `emfit/ports.py:700`–`:702` (the refusal at
`sin(beta d)` near zero, relative `1e-12`), `emfit/modal.py:470` (`modal_forward_backward`), and the
`z0_power` property at `emfit/modal.py:262`–`:268`. `se_mapping_v1.md:795`–`:810` is the per-gate table of
which form each gate imports; `:818` carries the vacuity result for all three, `:826` its summary sentence,
`:824` the reason form (b) differs, and `:832` (with §7.5) that no `C3` harness exists in any form.

| form | split | `Gamma_rec` for a forward-only record | vanishes identically when | verdict |
|---|---|---|---|---|
| (c) | `(V -+ Z0 I)/2`, `Z0` declared | `(eta_rec - Z0)/(eta_rec + Z0)` | `Z0 == eta_rec` | passes for any `Z0`; otherwise reports `Z0` |
| (a) | `(V -+ z0_power I)/2` | the same with `z0_power` | `z0_power == eta_rec` | ditto; and `z0_power = v_mode/i_mode` is already inside `v_mode`, so the impedance is not a free parameter at all |
| (b) | `travelling_waves`, no impedance | `(exp(-j phi) - exp(-j theta))/(exp(+j theta) - exp(-j phi))` | `theta == phi` | **not vacuous**, but its verdict is a statement about the declared `beta`, i.e. about `C6`'s subject |

Numbers for form (c), from the estimator's own constant for the line of record (`z0_power` =
`47.364066848187235 + j1.6449807931078728`) against the independent quasistatic
`Z0 = 48.0237405` (`docs/design/z0_quasistatic_ladder_2026-11-05.md:335`, `:350`, `:490`): self-consistent
`Z0` gives `Gamma_rec = 0` exactly; the independent `Z0` gives `-0.006616 + j0.017359`, i.e. `|Gamma_rec| =
1.8577e-2`, which is a statement about the impedance and would be unchanged by a perfect separator. At first
order in form (b), `|Gamma| ~ |delta| / (2 |sin theta|)` with `delta = theta - phi`.

**Consequence for v7 — recorded, not adopted.** A case (i) that survives the null splitter must declare its
truth independently of the estimator and must assert a non-zero difference the null splitter cannot produce.
A worked rebuild (form (b) only, `theta = pi/2` exactly, declared `delta = 0.01` rad, closed forms
`|Gamma| = tan(delta/2) = 5.000042e-3` at `arg = -pi/2` and `|v_plus| = cos(delta/2) = 0.99998750`, plus the
five mutations that must turn it red) is specified in `docs/design/c_gate_amendments.md` §4. **This register
does not adjudicate whether v7 should adopt that rebuild, nor whether `C3` is repairable in the two
impedance forms at all**; it records that case (i) as filed is passed by an estimator that does not separate.

**Second observation, same structure — recorded, not adjudicated.** Case (ii), `|Gamma| = 1` at a known
phase, asserts a magnitude that no *common* scale error on the two channels can move (`Gamma` is a ratio), so
it too fails to test magnitude calibration; a *differential* per-channel gain error does move it. This is
observed here only because it bounds how much of `C3` case (i)'s repair can be claimed for the gate as a
whole.

**[CORRECTED — wording of the incoming claim].** The incoming claim located the rule's home in "the section
[of the invariants file] that houses the NTFF guard". `docs/kb/CORE/00_invariants.md` has no NTFF section:
`grep -c NTFF docs/kb/CORE/00_invariants.md` -> `0`. The nearest in-file analogue is invariant 8 under
`## Epistemics` ("A passing test may only prove no exception"), and the NTFF lesson itself is at
`docs/design/GEN13_HANDOFF.md:23`. The rule was landed as entry 13 under `## Epistemics`, where that file's
other epistemics entries already sit.

## E4 — VACUOUS PASS CONDITIONS: `C5`–`C9` CANNOT FAIL (§7)

**The defect.** Five of §7's ten gates carry a pass condition satisfied for every value of the quantity the
gate qualifies, so no record can fail them and the licence each grants is unearned: `C5` (`:761-762`), `C6`
(`:780-781`), `C7` (`:797`), `C8` (`:811-812`), `C9` (`:826-827`). `C4` (`:734-741`) and `C10` (`:838-840`) are
**not** filed here: `C4`'s pass condition varies with the injected sub-step delay, and `C10`'s varies with the
residual unless its tolerance is restated once the residual is known. `C1` (`:681-684`) is the in-section
counter-example, with an external truth and a bar declared before the number.

**`C5` — the second branch lets the claimant set both numbers (`:755-759`).** Verbatim:

```
757:steps and to time, and an estimate of the residual left by truncation with its bar. Pass condition: the
758:window is at or beyond the settle length for that operating point, or the residual is bounded below the
759:tolerance the gate is being asked to judge — stated as an explicit comparison.
```

The first branch — the window at or beyond the settle length — is a hard, independent discrimination and
satisfies the rule. The second branch is the defect: "bounded below the tolerance the gate is being asked to
judge" is satisfiable for any window whose residual is known, simply by naming a tolerance above it, and the
claimant names the tolerance. Weaker than outright vacuity, and filed as such: the gate does discriminate
whenever its first branch is the one used.

**`C6` — both alternatives are passes (`:775-778`).** Verbatim:

```
777:fitted alpha_hat against them. Pass condition: agreement inside the combined bars, or disagreement reported
778:as a failure of the referral; dof and chi-squared printed with every fit, as Part 1 §5.2 already requires.
```

Agreement is a pass, and a disagreement reported as the gate itself instructs is also a pass, so the gate
passes for every value of the fitted `alpha_hat`. This is the plainest instance in the section.

**`C7` — a reporting checklist (`:793-795`).** Verbatim:

```
793:**Acceptance test.** For any run using a terminated source, print R_src with a bar and the physical basis
794:for that value; run the same case with the PEC default and print the shift in |Gamma| between them. Pass
795:condition: both runs printed, R_src justified, shift bounded and reported as its own term.
```

"Justified" is an argument, and `:848-852` states that "No gate in this section is passed by argument, by
inheritance, or by review alone"; every value of `R_src` admits a justification, so the gate passes for every
`R_src` and tests it not at all. No numeric truth is declared either, so the independent-truth half is missing
with the varying-verdict half.

**`C8` — a printing requirement (`:807-809`).** Verbatim:

```
807:**Acceptance test.** Drive the source into a known termination at the port plane and measure the reflected
808:wave at that plane with the C1 probe pair; report magnitude and phase with bars and name the record. Pass
809:condition: the measurement, its bars, and its defining record are all printed.
```

The condition is met by printing three items, whatever the measurement was; the known termination never has to
be matched, so the gate passes for every measured `Gamma`.

**`C9` — the short tests phase, not magnitude (`:822-824`).** Verbatim:

```
822:**Acceptance test.** Run the short-circuit control on the new path and report |Gamma| and phase with bars
823:against the ideal values; print the frozen runs' control numbers beside it as context only. Pass condition:
824:the new numbers meet the declared bars, and the comparison is printed as comparison.
```

At a short, `V = 0` exactly, so `Gamma = -1` for **every** value of the current-channel scale factor `s`: the
control passes for a mis-scaled current channel while the licence it grants (`:826-827`) claims "the
instrument's absolute magnitude and phase calibration at the port plane". Phase is genuinely tested — an
absolute phase error moves `phase = pi` — so the defect is confined to the magnitude half, and this is the
weakest of the five as filed.

**The standard the five are measured against (`:848-852`).** Verbatim:

```
848:**Closing rule.** A passing code test is not a validated measurement. Every acceptance test above is a
849:procedure plus a stated pass condition, and a gate passes only when that procedure runs on a record and the
850:outcome is reported — record named, numbers printed, bars attached. A green unit test proves the code path
851:executes; it proves nothing about what the instrument measures. No gate in this section is passed by
852:argument, by inheritance, or by review alone.
```

**Source of the findings.** `docs/design/c_gate_amendments.md` §5 (`:220-228` the table, `:232-288` the
per-gate notes). Its `C6` verdict (`:224`) is "**fails (iii) outright**: the gate cannot fail"; its verdicts
for `C5`, `C7`, `C8` and `C9` are successively weaker, and this entry keeps that gradation rather than
flattening five gates into one word. The repairs §5 proposes (`:239-244`, `:246-251`, `:253-258`, `:260-265`,
`:267-274`) are **recorded, not adopted** — this register records defects.

**The `C6` repair already landed — recorded, not adjudicated.** `emfit/independent_alpha.py` (494 lines) makes
`C6` runnable and failable. Its docstring carries `C6_CITATION` (`:101-103`, pointing at `:769-786` with the
acceptance test at `:775-778`), `C6_REPAIR_CITATION` (`:106-108`) and `ROUTE_LIMITS` (`:111-117`), which ends
"the gate is made runnable and failable, not passed". `tests/test_c6_independent_beta_alpha.py` (491 lines)
holds 8 arms, all passing (`8 passed in 0.82s`); arm T4 (`:263-295`) transcribes the frozen pass table
literally and returns PASS for all four combinations of the two agreement flags, while the module returns
`FAIL-DISAGREEMENT` for the same worlds — the frozen text's defect, reproduced as a test. `ROUTE_LIMITS`
records that the production record carries no station- or plane-resolved voltages, so `C6` is discharged on no
record in this repository and none is claimed here.

**[CORRECTED — wording of the incoming claim].** The incoming claim said the `C6` finding had been "filed as
entry E3". It had not. `E3` (this file, `:275`) is the vacuous `C3` case (i), filed from
`docs/analysis/se_mapping_v1.md:818`; `grep -n 'C6' docs/handover/erratum_register.md` returned exactly one hit
before this entry was written — `:303`, a table cell inside `E3` remarking that `C3` form (b)'s verdict is a
statement about the declared `beta`, "i.e. about `C6`'s subject" — which is a remark about `C3`, not a finding
about `C6`'s pass condition. The `C6` defect is filed here for the first time.

---

## E5 — BROKEN CITATION: THE SETTLE COSTS ARE NOT IN §6.2 (§7 `C5`, §8)

**The defect.** Two passages send the reader to §6.2 for the settle costs, and §6.2 does not carry them:

```
755:**Acceptance test.** For the record in hand, print the settle lengths Part 1 §6.2 already carries (10525 /
756:18506 / 18964 steps at the 60 / 120 / 200 GHz operating points), the window actually available converted to
```

```
876:**Settle length.** Part 1 §6.2 already states what settling costs at each operating point (10525 / 18506 /
877:18964 steps at 60 / 120 / 200 GHz). A record shorter than that has no settled window at that point, and no
```

§6.2 (`:468`) is headed "The derived phase table"; its subject is the `T_beta` phase tolerance per pair
(`:477-481`) and the degree / ps / step conversions it is derived with (`:470-475`). It carries no settle
length, no gain, no round-trip count and no truncation residual: `grep -n -i settle` over the whole prereg
returns fifteen hits, none of them inside `:459-548`, i.e. in any part of §6 before §6.6. The document's only
settle costs are at `:571-576`, under §6.6, and they attribute themselves correctly — "Costs in steps
(SUMMARY.md §4)".

**Where the numbers actually live (verified).** `evidence/phase_budget/SUMMARY.md` §4 (`:99`) carries the
table at `:118-123`: 60 GHz gain 0.5127, 6.89 round trips, **10 525** steps; 120 GHz 0.6839, 12.12,
**18 506**; 200 GHz 0.6902, 12.42, **18 964**; 18 GHz gain 1.2104, no decay. The computation is
`evidence/phase_budget/phase_budget.py:94-113`: one source round trip is `2.0 * (440 - 7) * spc` = 1526.58
steps (`:97`), the gain per round trip is measured from the stored capture (`:105-106`), the round-trip count
is `log(0.01) / log(gain)` (`:107`), and the length is that count times the round-trip length (`:112`). Its
output `evidence/phase_budget/phase_budget.json:96-122` gives 10 524.6 / 18 505.9 / 18 963.8 steps — the
10 525 / 18 506 / 18 964 the prereg quotes, rounded — and `NaN` at 18 GHz (`:86-92`, gain above 1). **The
numbers are right; the section named is wrong**, in both places and in the same way.

**Substantive edge, stated so v7 does not read this as a typo.** The frozen text never states the rule that
produces the lengths it quotes. `grep -n 'log\|ln('` over the prereg returns nothing; `grep -n '1 %\|1%'`
returns nothing, so the 1 % decay allowance the lengths are computed for appears nowhere in the document;
`grep -n -i 'round trip'` returns only `:572-573`, the quoted counts. The criterion survives only
qualitatively — `:571` "The absorber must decay below the allowance before truncation" — while `C5`'s
requirement asks for settlement "to a stated fraction of its asymptotic value" (`:752-753`) and `:863` lists
"settle computation per operating point" as a record item. A claimant following `:755` literally looks in
§6.2, finds no length there, and cannot reconstruct the number without leaving the document.

**Repeated downstream — recorded, not corrected there.** `docs/design/c_gate_amendments.md:244` reproduces
the frozen attribution in its audit table ("settle lengths 10525/18506/18964 steps from Part 1 §6.2"), so the
wrong reference is carried there as an echo of `:755`. This entry is the correction that governs; no number
changes.

**Two correct uses of the same reference — recorded, not corrected.** `:738` cites "Part 1 §6.2, §6.3" for
"1.5960 steps peak-to-peak for 60–120", and `1.5960` is the `:479` row inside §6.2; `:884` cites "Part 1
§6.2" for "1.067072 deg", which is `:474`. Both are right. Only `:755` and `:876` are wrong.

---

## Closing statement

This register records defects **only**: the frozen text `docs/prereg/prereg_pulse_reflection_v6.md` was not
modified in any way, and its sha256 `9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2`
(1 082 lines, 74 800 B) was re-verified after this file was written, unchanged.
