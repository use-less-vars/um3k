# Disputed facts check — `docs/prereg/prereg_pulse_reflection_v6.md`

Artefact under test: `docs/prereg/prereg_pulse_reflection_v6.md`, 1082 lines,
sha256 `9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2` (verified at read time,
unmodified). All quotes are verbatim from that file unless marked otherwise. Line numbers are `grep -n`
/ `awk NR` of that file. Secondary source quoted where the prereg cites it: `evidence/phase_budget/SUMMARY.md`.

---

## Q1(a) — occurrences of the exact string `GHz`

**ANSWER:** 13 occurrences on 12 lines (line 573 carries two). Lines: **464, 470, 477, 572, 573, 574,
576, 646, 648, 649, 756, 877**.

**EVIDENCE** — `grep -o "GHz" docs/prereg/prereg_pulse_reflection_v6.md | wc -l` → `13`;
`grep -c "GHz" ...` → `12`. Each line (wrapped sentences shown with their continuation line):

- `464`: "trusted to a degree needs a time reference good to 0.48 ps at f = 5.83 GHz, about one time step (dt ="
- `470`: "Conversions, stated once, from the frozen configuration (f_pulse = 5.83 GHz, DT_FROZEN =" (cont. `471` "5.084199652082656e-13 s = 0.508420 ps):")
- `477`: "| Pair (GHz) | Nominal relative phase (deg) | T_beta,ij (deg) | deg per step | T_beta (ps) | T_beta (steps) | v1 status |"
- `572`: "(SUMMARY.md §4): 60 GHz, gain 0.5127, 6.89 round trips, 10 525 steps, allowed residual tan(T_beta) 2.97%;"
- `573`: "120 GHz, 0.6839, 12.12 round trips, 18 506 steps, 3.97%; 200 GHz, 0.6902, 12.42 round trips, 18 964"
- `574`: "steps, 2.08%; 18 GHz, gain 1.2104, **no decay**. Against the 3200-step record in use these are **3.3x to"
- `576`: "and cannot serve 18 GHz under this account at all."
- `646`: "tabulated 1.067072. The tabulated value is the internally consistent one (360 x 5.83 GHz x 0.508420 ps)"
- `648`: "- **18–60 has never been evaluated.** SUMMARY.md §4's settle analysis covers the 60, 120 and 200 GHz"
- `649`: "operating points and records at 18 GHz only gain 1.2104 with no decay. The 18–60 row is carried solely"
- `756`: "18506 / 18964 steps at the 60 / 120 / 200 GHz operating points), the window actually available converted to"
- `877`: "18964 steps at 60 / 120 / 200 GHz). A record shorter than that has no settled window at that point, and no"

## Q1(b) — the frequency or frequencies the document actually uses

**ANSWER:** The document declares **one** pulse frequency, `f_pulse = 5.83 GHz`, and states it as the frozen
configuration's value. The same unit is attached to four further numerals used as "operating points" / pair
labels: **18, 60, 120, 200 GHz**. No second or alternative `f_pulse` value occurs; the only other
frequency-adjacent item is "the CW alternative of Part 1 §6.6" (line 766), which carries no number.

**EVIDENCE:** `470` (above); `464` "…at f = 5.83 GHz…"; `473`–`474` "1 degree of phase   = 1 / (360 * f_pulse) = 0.476463 ps" / "phase per time step = 360 * f_pulse * dt  = 1.067072 degrees"; `884` "1.067072 deg at dt 5.084199652082656e-13 s and f_pulse 5.83e9 (Part 1 §6.2)"; `990` "…f_pulse 5.83e9"; `766` "If the length is not there, state the required length and either shorten the claim or move to the CW".

## Q1(c) — in the document's own usage, what is "18"?

**ANSWER:** In the prereg's own usage **"18" is a frequency**: it is written "18 GHz" every time it stands
alone (574, 576, 649) and otherwise only as the left member of the pair label "18–60" / "Pair (GHz)".
**No passage of the prereg calls 18 a station or a cell index.** `grep -nE "station[s]? [0-9]"
docs/prereg/prereg_pulse_reflection_v6.md` → **0 hits**. The only cell indices the document names are
"IX_PORT 7, PEC_FACE_CELL 440, PML_FACE_CELL 434" (line 220).

**EVIDENCE (the different wording in the cited frozen source, reported as fact, not reconciled):**
`evidence/phase_budget/SUMMARY.md:118` header — "| station | gain per round trip | round trips to 1 % | steps needed (1 % settled) | allowed residual `tan(T_beta)` |"; `:123` row — "| 18 | 1.2104 | — | (grows; no decay) | — |"; `:126` — "Cell 18 does not decay at all in the stored record, which is independent corroboration of".
So the prereg writes "18 GHz" where the source it cites writes "station 18" / "Cell 18": the chain
disagrees with itself about the unit of "18". The prereg's own rule at `657`–`659`: "**Rule for discrepancies.**
Where this Part 1 disagrees with a frozen predecessor about a number, the predecessor governs and this file is
wrong: report the disagreement rather than reconcile it in prose."

## Q1(d) — does `1.2104` occur?

**ANSWER:** Yes — **2 occurrences**, lines **574** and **649**. It is a value of a **gain** (the prereg's word);
it sits in the Route B "Settle / truncation" bullet whose list is attributed to SUMMARY.md §4, and the source's
column for it is "gain per round trip". The prereg itself never adds "per round trip".

**EVIDENCE:** `574` "steps, 2.08%; 18 GHz, gain 1.2104, **no decay**. Against the 3200-step record in use these are **3.3x to" ; `649` "operating points and records at 18 GHz only gain 1.2104 with no decay. The 18–60 row is carried solely".

## Q1(e) — does `no decay` occur?

**ANSWER:** Yes — **`no decay` = 2** (lines **574**, **649**), both verbatim above. **`no decay of` = 0**,
**`no decay at` = 0**, **`not decay` = 0**, **`does not decay` = 0**. The reviewer's gloss "the pulse does not
decay within the record" does **not** occur in the prereg; the nearest text in the chain is the source's
"Cell 18 does not decay at all in the stored record" (SUMMARY.md:126).

**EVIDENCE:** `for p in "no decay" "no decay of" "no decay at" "not decay" "does not decay"; do grep -c -- "$p" docs/prereg/prereg_pulse_reflection_v6.md; done` → `2 0 0 0 0`.

---

## Q2 — §6.9

**ANSWER:** The stated reason is **(ii) a settle/decay failure**, conjoined with a provenance reason
("carried solely because protocol v1 listed the pair"; "1.1171 steps is not a measured requirement"), i.e.
(ii)+part of (iv). It is **not** (i) the tighter timing precision requirement: §6.6 names 60–120 "the strictest
applicable pair" and lists "18–60's 1.1171 is not evaluated". One contrary sentence exists and is quoted below
(§Open items, `1079`–`1080`: "It is the strictest T_beta of the three pairs") — both are in the artefact.

**EVIDENCE — §6.9 verbatim, lines 637–663** (heading to the next heading, `666`):

```
637: ### 6.9 Note on sources
638:
639: - **T_beta and nominal phases** (1.703 / 2.271 / 1.192 deg; 225.632 / 300.843 / 157.943 deg) are quoted
640:   from protocol v1 §3.6, against which v1's criteria were written; they also appear in
641:   `evidence/phase_budget/SUMMARY.md`. Where the two differ in presentation, v1 governs here.
642: - **Steps/ps conversions and the three-convention arithmetic** (0.7980 / 1.5960 / 3.1919 steps; 0.4057 /
643:   0.8114 ps; 0.8515 / 1.703 deg) are SUMMARY.md §1–§3. They are re-derived in §6.2 only to show the
644:   arithmetic, which reproduces the quoted values at the quoted precision.
645: - **Rounding artefact.** Using the rounded 1 deg = 0.476463 ps gives 1.06719 deg per step rather than the
646:   tabulated 1.067072. The tabulated value is the internally consistent one (360 x 5.83 GHz x 0.508420 ps)
647:   and is adopted; the difference is 1.1e-4 relative and moves no step count at the quoted precision.
648: - **18–60 has never been evaluated.** SUMMARY.md §4's settle analysis covers the 60, 120 and 200 GHz
649:   operating points and records at 18 GHz only gain 1.2104 with no decay. The 18–60 row is carried solely
650:   because protocol v1 listed the pair; its 1.1171 steps is not a measured requirement and the pair cannot
651:   be treated like the others.
652: - **The 8.5366 deg figure** is v1's timing term for arrival-time picking (eight steps at 1.067072
653:   deg/step). It is **not a bound** on Route B, whose relative timing term vanishes by construction (§6.6);
654:   it appears here only to explain A4 and to show why G-phi is stricter.
655: - **Image-bias figures** (N = 547 samples = 1.6214 cycles, abs(D)/N = 0.06781 = -23.37 dB, bias up to
656:   3.8879 deg, mean 2.4747 deg) are SUMMARY.md §4; the ratio 3.8879 / 1.703 = 2.28 is computed here.
657: - **Rule for discrepancies.** Where this Part 1 disagrees with a frozen predecessor about a number, the
658:   predecessor governs and this file is wrong: report the disagreement rather than reconcile it in prose. No
659:   such disagreement was found in drafting, but the rule is recorded because a discrepancy found later must
660:   have a defined resolution.
661: - **Unverified in Part 1.** SUMMARY.md §5 ("Probe count and the role of the modal impedance") bears on §4.4
662:   and is **not** relied on here; it is left to Part 2's capability criteria, which must cite it directly if
663:   they use it.
```

Decisive sentences: `648`–`651` as above. Contrary-in-form sentence, `1079`–`1080`:
"It is the strictest T_beta of the three pairs, and re-admitting it tightens the phase gate materially for a
band the existing evidence never covered." And §6.6 `557`–`558`: "Δ*t* = **1.5960 steps peak-to-peak** for 60–120, the strictest applicable pair (120–200 needs 2.1283; 18–60's 1.1171 is not evaluated)".

---

## Q3 — the settle gate (C5)

**ANSWER:** C5 requires a settled analysis window plus an estimated, reported truncation residual, and its
acceptance test prints settle lengths **only for the 60 / 120 / 200 GHz operating points**; **no settle length
is stated for 18**. The document nowhere says a station cannot be settled and nowhere calls a record unsettled
at a named station: `unsettled` = **0**, `cannot be settled` = **0**; the only unsettledness statement is
conditional (`877` "A record shorter than that has no settled window at that point"). The one "cannot" sentence
about 18 (`576`) is about **Route B**, not about C5.

**EVIDENCE — C5 in full, lines 750–767:**
```
750: ### C5 — Settle and record-length criterion
752: **Requirement.** The analysis window must be settled to a stated fraction of its asymptotic value, and the
753: truncation residual must be estimated and reported; it is never assumed zero.
755: **Acceptance test.** For the record in hand, print the settle lengths Part 1 §6.2 already carries (10525 /
756: 18506 / 18964 steps at the 60 / 120 / 200 GHz operating points), the window actually available converted to
757: steps and to time, and an estimate of the residual left by truncation with its bar. Pass condition: the
758: window is at or beyond the settle length for that operating point, or the residual is bounded below the
759: tolerance the gate is being asked to judge — stated as an explicit comparison.
761: **Passing licenses.** Treating the record's tail as settled for the quantity being fitted, for the
762: operating point named.
764: **Passing does NOT license.** Using whatever window the run happens to provide; reporting a settled-looking
765: fit without the residual number; or shrinking the window silently when the required length is unavailable.
766: If the length is not there, state the required length and either shorten the claim or move to the CW
767: alternative of Part 1 §6.6.
```
Related (`863`, `876`–`878`): "| Full settle length | C5 needs a settled window and a truncation residual | total steps run; settle computation per operating point | record NOT ELIGIBLE if shorter than settle |"; "**Settle length.** Part 1 §6.2 already states what settling costs at each operating point (10525 / 18506 / 18964 steps at 60 / 120 / 200 GHz). A record shorter than that has no settled window at that point, and no amount of fitting repairs it."

---

## Q4 — Route B numbers (§6.6)

**ANSWER:** `10 525` is the steps-to-1%-settled figure for the **60 GHz** operating point (gain 0.5127, 6.89
round trips, allowed residual tan(T_beta) 2.97%); `18 964` is for **200 GHz** (gain 0.6902, 12.42 round trips,
2.08%); `18 506` (between them) is for **120 GHz**. `3,200` with a comma does **not** occur; "3200-step record"
does (`574`).

**EVIDENCE — `571`–`576` verbatim:**
```
571: - **Settle / truncation.** The absorber must decay below the allowance before truncation. Costs in steps
572:   (SUMMARY.md §4): 60 GHz, gain 0.5127, 6.89 round trips, 10 525 steps, allowed residual tan(T_beta) 2.97%;
573:   120 GHz, 0.6839, 12.12 round trips, 18 506 steps, 3.97%; 200 GHz, 0.6902, 12.42 round trips, 18 964
574:   steps, 2.08%; 18 GHz, gain 1.2104, **no decay**. Against the 3200-step record in use these are **3.3x to
575:   5.9x too long**: Route B needs a longer record (or a different, argued truncation) before it can pass,
576:   and cannot serve 18 GHz under this account at all.
```
Source wording (`evidence/phase_budget/SUMMARY.md:125`): "The stored record is **3200 steps**, i.e. a 1 %-settled window needs **3.3x to 5.9x the record length**."

---

## Q5 — Z0's role in C3

**ANSWER:** **Yes.** C3 recovers the local wave separation, and the definition of that quantity is
`a+ = (V + Z0 I) / 2`, `a- = (V - Z0 I) / 2`, `Gamma_loc = a-/a+` — Z0 is inside it, and §4.3 states "Gamma
depends on Z0". **C3's own gate text contains zero occurrences of "Z0"** (`awk 'NR>=711&&NR<=748' | grep -i z0`
→ no match), so C3 constrains the quantity but names no impedance requirement; the impedance requirements sit in
§4.4 and gate C2.

**EVIDENCE — §4.2 (279–294), relevant lines verbatim:** `283` "    a+ = (V + Z0 I) / 2          a- = (V - Z0 I) / 2";
`289`–`294` "**Rule: pick one normalisation and require consistency everywhere.** v2 chooses the first. Consequences are to be respected, not re-derived: (1) **Gamma = a-/a+ is invariant** under the choice, the sqrt(Z0) cancelling — a reported Gamma that depends on which normalisation the code used is a bug, never a property of the line; (2) **|a+|^2, power and anything from squared amplitudes are not invariant** — they are computed in the declared normalisation, or converted first, with the factor 1/(2 Z0) written explicitly in the code at the point of crossing; (3) mixing the two inside one calculation is prohibited."

**§4.3 L1-D (311–313):** "**L1-D (falsifiability).** With Z0 fixed externally, Level 1 has no free parameters and its output cannot be tuned toward acceptability. If Z0 is treated as free the degeneracy returns immediately (Gamma depends on Z0) — hence §4.4: Z0 is *named and characterised*, its sensitivity *reported*, never fitted away."

**§4.4 (334–344):** "**Z0-1** Every reported Gamma_loc names the Z0 used: value, definition (Z_PV / Z_PI / Z_VI), provenance." / "**Z0-2** The **sensitivity band dGamma/dZ0 is reported**, obtained by varying Z0 over its own stated uncertainty and — separately — over the spread between definitions where the choice is contested. A reporting requirement, not optional hardening." / "**Z0-3** Z0 is either fixed externally or estimated, never both at once; if estimated, the estimation is a separate step whose output and uncertainty are recorded **before** any Gamma is computed, and L1-D applies in full." / "**Z0-4** … **Z0 may never be obtained by fitting the very records it will separate** — that reintroduces the v1 circularity through the side door (§5.4)."

**C3 in full (711–727):** "### C3 — Local wave separation against a KNOWN synthetic Gamma / **Requirement.** Local wave separation must be demonstrated against a known synthetic Gamma before any record is analysed. This is the gate v1 never passed, and it is the cheapest gate in the document. / **Acceptance test.** Three synthetic cases, each with closed-form incident and reflected templates laid on the same step grid: (i) pure forward, Gamma = 0; (ii) pure standing, |Gamma| = 1 at a known phase; (iii) an intermediate |Gamma| at a known phase. Pass condition: recovered magnitude and phase land inside bounds declared before the test, and the three recoveries are reported separately — a pooled statistic hides exactly the case that fails. / **Passing licenses.** Reading forward and reflected amplitudes separately at a plane that satisfies C1, and reporting Gamma_loc(x_s) from a record. / **Passing does NOT license.** Inferring that separation will work on a record whose incident waveform was never recorded (§8), or on a record where one of the two waves is so small that both probes are forward-wave dominated — separation being possible is not separation being conditioned."

---

## Q6 — the Route A "picker not built" claim

**ANSWER:** `NOT BUILT` **does occur** in the prereg — **3 occurrences**, lines **134, 538, 558** — and in every
one it is inside a quotation attributed to v1 line 145. It also occurs at
`docs/prereg/offline_referral_protocol_v1.md:145`, i.e. `v1:145` genuinely is that file's line 145. So both
reviewers' citations are supportable in their own referents: the string is in the prereg at 134/538/558, and it
is at line 145 of the v1 protocol file.

**EVIDENCE:** `grep -c "NOT BUILT" docs/prereg/prereg_pulse_reflection_v6.md` → `3`.
`134`: "| **A4** | abs(wrap(phi_i - phi_j)) <= sqrt(T_beta,ij^2 + (omega dt_pair)^2) | never evaluable: the sub-step picker its dt_pair presupposes did not exist (protocol v1:145, "picker NOT BUILT") | **Unresolved a priori** — re-read in §6.5 as *not evaluated* |"
`538`: "  v1:145 records "picker NOT BUILT". A4's own input was absent, and the v1 result correctly labels it"
`558`: "v1:145 records "picker NOT BUILT"; this is the route v1 presupposed and never built, and v2 records it as"
`docs/prereg/offline_referral_protocol_v1.md:145` (tail of the row): "… (grep: none; design note §9 records "picker NOT BUILT"), and the frozen table is a **prediction**, not a measurement | …"

---

## Q7 — `travelling_waves` callers

**ANSWER:** Callers outside `emfit/ports.py` itself (search excludes `.worktrees/`, `.scratch/`,
`artifacts/`, `solves/`): `emfit/modal_harness.py:146`, `emfit/modal.py:807`, `tests/test_ports.py` (209, 217,
230, 244, 254, 256, 262, 270, 384), `tests/test_evolve_loads.py` (176, 177), `tests/test_port_parallel_plate.py`
(210, 211). **No caller applies a Z0 division or multiplication to the returned values** before use as
amplitudes — `grep -i z0` over the three test files returns only unrelated contexts (`LumpedPort(...z0...)`,
Touchstone `z0=75.0`, `fit_station_impedance` fields), and neither production call site touches an impedance.
The docstring **states no unit for the returned values**; it states `d` in metres and calls the inputs "probe
voltages".

**EVIDENCE** — definition and docstring, `emfit/ports.py:681`–`704`: `681` "def travelling_waves(v1, v2, d, beta):" / `682` "    """Split two probe voltages into forward and backward waves at probe 1." / `684` "    Convention: probe 2 sits a distance ``d`` (metres) **further along the" / `693`–`694` "        v_plus  = (v1 * b - v2) / (b - a)" / "        v_minus = (v2 - v1 * a) / (b - a)".
Module statement on Z0, `emfit/ports.py:185`–`188`: "``z0`` is carried for the caller (turning a travelling wave into power, say); nothing here divides by it, because the two-probe decomposition does not need an impedance."
Call sites (one line of context each): `emfit/modal_harness.py:146` "    vp, vm = travelling_waves(complex(v1), complex(v2), float(d), float(beta))"; `emfit/modal.py:807` "    v_plus, v_minus = travelling_waves(v[0], v[-1], d, beta)"; `tests/test_ports.py:209` "    p, m = travelling_waves(v1, v2, d, beta)"; `tests/test_ports.py:217` "    ps, ms = travelling_waves(np.full(3, v1, dtype=complex), v2s, d, betas)"; `tests/test_ports.py:230` "    p, m = travelling_waves(v1, v2, d, beta)"; `tests/test_ports.py:244` "    p, m = travelling_waves(v1, v2, d, beta)"; `tests/test_ports.py:254` "        travelling_waves(1.0, 1.0, np.pi, 1.0)"; `tests/test_ports.py:256` "        travelling_waves(1.0, 1.0, np.pi + 1e-13, 1.0)"; `tests/test_ports.py:262` "    p, m = travelling_waves(v1, v2, 1.0, np.pi + 1e-6)"; `tests/test_ports.py:270` "    assert np.isfinite(travelling_waves(v1, v2, spacing, beta_max)[0])"; `tests/test_ports.py:384` "    s11 = reflection(*travelling_waves(near1, near2, d, beta))"; `tests/test_evolve_loads.py:176` "    v_pa = travelling_waves(s[0], s[1], K * DX, BETA1)"; `:177` "    v_pb = travelling_waves(s[2], s[3], K * DX, BETA1)"; `tests/test_port_parallel_plate.py:210` "    v_plus_a, v_minus_a = travelling_waves(v_a1, v_a2, d_a, beta_a)"; `:211` "    v_plus_b, v_minus_b = travelling_waves(v_b1, v_b2, d_b, beta_b)".
Not callers: `emfit/ports.py:22/35/67/750`, `emfit/animate.py:30`, `emfit/modal.py:53/98/679/783`, `emfit/modal_harness.py:29/142`, `tools/modal_beta_probe.py:12` (docstring/`__all__` references). Excluded-from-scope duplicates that also contain the identical call sites: whole vendored trees `temp/box_width/provenance/watchdog_tests/assertfix/root/emfit/…` and the mirrored `probes/p3_scratch/tests/…` (same lines as `tests/…`).

## Q8 — stale docstring references

**ANSWER:** Both are present, once each, and both are stale: `emfit/animate.py` line 30 still contains
`emfit/ports.py:19` (count `1`) and `emfit/modal_harness.py` line 29 still contains `emfit/ports.py:663`
(count `1`). The cited lines do not hold the function: `emfit/ports.py:19` is a docstring line
"    v2 = v_plus exp(-j beta d) + v_minus exp(+j beta d)" and `emfit/ports.py:663` is "        self.n_samples += 1";
the definition is at `681`. **Not fixed**, per instruction.

**EVIDENCE:** `sed -n '30p' emfit/animate.py` → "and ``travelling_waves`` at ``emfit/ports.py:19``).  Together those give the";
`sed -n '29p' emfit/modal_harness.py` → "  :func:`emfit.ports.travelling_waves` (``emfit/ports.py:663``), the house";
`grep -c "ports\.py:19" emfit/animate.py` → `1`; `grep -c "ports\.py:663" emfit/modal_harness.py` → `1`;
`sed -n '19p;663p' emfit/ports.py` → as quoted.
