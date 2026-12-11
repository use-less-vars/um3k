# AUDIT R7 — run_pulse.py (2674 lines, read-only)

Quoted code is verbatim from `tools/host/pulse-reflection/run_pulse.py`.

## R1 — R1 rule text + labelled all-station secondary count — **PASS**
- L2472 `r1_n = sum(1 for s in stations if (s.get("gamma") or 0.0) + (s.get("resolution") or 0.0) < R1_GAMMA)`
- L2484 `if r1_n >= R1_NEED:`  (L2271 `R1_NEED, R2_NEED, R2_GAMMA, SPREAD_MAX = 3, 3, 0.3162, 2.0`)
- L2474 `sec_n = sum(1 for s in stations if abs(s.get("gamma") or 0.0) < R1_GAMMA)`
- L2477-2478 `"secondary_note": "|Gamma| < R1_GAMMA over all stations, "` / `"no resolution added: reporting only"`
- L2617-2619 print `reason:` clauses and `counts:` (json.dumps of the dict, so the secondary count IS printed).
Note: the secondary label reads "reporting only", not "stricter"; the s9 quote L2391 omits the resolution term but is printed beside L2400 `A4.r1_floor` (`gamma + resolution < 0.0316`), which is what L2472 counts.

## R2 — s14 artefact names, asserted token map, smoke, ladder dropped — **PASS**
- L2089 `ARM_FILE_TOKEN = {ARM_PML: "pml", ARM_PEC: "pec"}`
- L2128-2130 `if (CAPTURE_STEM[arm] != "pulse_%s_capture" % ARM_FILE_TOKEN[arm]` / `or arm_from_capture_name(capture_name(arm))[0] != arm` / `or arm_from_capture_name(capture_name(arm, True))[0] != arm):` → raises at L2134, run at import L2138.
- L2097-2098 `The _smoke suffix on the same stem is a DRIVER EXTENSION -- s14 defines no`
- L2091 `SUMMARY_STEM = "pulse_summary"     # s14's combined summary; pulse_ladder.json is GONE`
- L2532 `return "pulse_%s_result%s.json" % (ARM_FILE_TOKEN[arm], "_smoke" if smoke else "")`
- Only name builders: L1656-1657, L2090, L2102, L2107, L2532 — every arm token comes from ARM_FILE_TOKEN, so no path can emit `pulse_pecref`.
Note: L1656 `"pulse_%s_capture%s.npz"` re-spells the stem instead of calling `capture_name()`; that duplication is pinned only by selftest (d5) L1943-1946, not by the import assert.

## R3 — --analyse dispatch — **PASS**
- L797 `p.add_argument("--analyse", nargs="?", const="all", default=None,`
- L826 `if args.analyse is not None and (args.arm is not None or args.all):` → L829 `return 2`
- L830-832 `if args.analyse is not None:` / `if args.analyse == "all":` / `args.analyse = args.out`

## R4 — energy ratio must never gate — **UNCLEAR**
- L429 `energy_ratio = (e_ref / e_inc) if e_inc > 0.0 else None`; L436 `suspect = not (1.0 / ENERGY_AGREE <= energy_agree <= ENERGY_AGREE)`
- Only uses: L492 `suspect=sum(1 for s in out if s["suspect"]),`, L2333-2336 note `" ... -- REPORTED, never gating (v3 A5)"`, L2346 row key, L2376 printed column, L2568 descriptive keep. `decide()` L2460-2493 contains no energy/suspect term.
- Reading A (operative half): the ratio never touches a verdict token, exit code or claim → PASS.
- Reading B: R4 also demands A4's reason beside the printed number; L2362 prints `(E-ratio column: INFORMATION ONLY, v3 A5)` and L2334 cites A5 — the DC argument (`|Gamma|` and the sign are DC-immune, `sum v^2` is not) exists only at L425-427 (comment) and L660-661 (selftest print), never beside the column.

## R5 — factor-2 spread override before the level rules — **PASS**
- L2479 `fired, why = spread_override(agg)`; L2481-2483 `if fired:` … `return "R3", [RULES["s9.spread"], RULES["s9.R3"]], detail` — both precede L2484 `if r1_n >= R1_NEED:` and L2488 `if r2_n >= R2_NEED:`.
- L2428 `if spread > SPREAD_MAX:` with L488 `spread=(g_hi / g_lo) if g_lo > 0.0 else None,   # s9: > 2 forces R3`; the quoted clause printed as the reason contains "REGARDLESS of level" (L2398-2399).

## R6 — A_inc tolerance = v2 s11's 10 percent, cited, misplaced-bullet finding — **UNCLEAR**
- L2277 `A_INC_REL_MAX = 0.10`, preceded by the verbatim bullet L2272-2276 incl. `-- "NOT used, declared now" --`; L2405-2407 `"s11.a_inc": "A_inc disagreeing between the two arms by more than 10 percent: ...`; L2433 `assert A_INC_TOL == A_INC_REL_MAX`; L2451 `good = rel is not None and rel <= tol`; printed with the clause L2612-2614.
- Reading A: tolerance is the prereg's 10 percent, no invented factor 2 → PASS.
- Reading B: the bullet's own consequence is not applied — `a_inc_ok` only annotates (L2590, L2596-2597, L2612) and L2518-2519 states `The prereg is silent on the order of the s11 A_inc agreement ...`, so a ratio is still quoted from two arms that disagree by >10 percent.

## R7 — no argmax / peak-time column — **VIOLATION**
- L2303-2306 `for key, lo, hi in (("inc", s["inc_lo"], s["inc_hi"]),` / `("ref", s["ref_lo"], s["ref_hi"])):` / `seg = np.abs(rec[lo:hi + 1, k])` / `n = (lo + int(np.argmax(seg))) if seg.size else None`
- L2340-2341 `meas_inc=mi, meas_ref=mr,` / `d_ref=((mr - mi) if (mi is not None and mr is not None) else None),`
- L2365-2367 header `"  cell    t_inc  t_inc^      A_inc     t_ref   t_ref^      A_ref"` / `"   t_ref^-t_inc^    gamma ...`; L2371-2373 print `_num(r["meas_inc"], "%d")`, `_num(r["meas_ref"], "%d")`, `_num(r["d_ref"], "%d")`
- L2628 `per_arm[arm]["rows"] = [_jsonable(r) for r in rows[arm]]` → the three values also land in `pulse_<arm>_result.json` and, via L2527/2636, in `pulse_summary.json`.
- L2293-2295 justification: `The 'meas' peak times are an ARGMAX over the same frozen window and are` / `REPORTED ONLY: A1 withdrew s8 steps 2-3's search ...`
What the code does instead: it re-derives a per-station measured peak time by `np.argmax` over the frozen arrival window and prints/json-dumps it as `t_inc^`, `t_ref^`, `t_ref^-t_inc^` — the s8 search A1 withdrew. Its replacement set is also only half reported: the window bounds exist at L461-462 (`inc_lo=inc_lo, inc_hi=inc_hi, ref_lo=ref_lo, ref_hi=ref_hi`) but are dropped by the keep-list L2567-2568 and have no printed column (L2365-2367), and `corr` (L2343, L2568) has no printed column either.

## R8 — npz carries no targets; deviation documented in the summary — **VIOLATION** (npz half clean)
- Clean half: L1668-1679 payload keys `rec, cells, dt, f_pulse, arm, walls, nsteps, n_pml, n_strip, nx, ny, nz`; L2142-2143 `CAPTURE_KEYS = ("rec", "cells", "dt", "f_pulse", "arm", "walls", "nsteps",` `"n_pml", "n_strip", "nx", "ny", "nz")` — no target/predictions key added.
- Broken half: the summary's only record is L2516-2517 `DEVIATION = ("The v3 text places the energy-ratio sentence in A5, not A4; A4 carries "` `"only the gamma + resolution floor. Clauses are cited where v3 puts them.")`, emitted at L2528; nothing in `build_summary` (L2521-2529) or the summary body records that s14's target/predictions keys are absent and that the analyser recomputes them.

## R9 — control failure: refusal 2, token — **UNCLEAR**
- L2593-2608: prints L2594 `print("control: FAILED -- instrument unproven in %s" % args.analyse)`, writes body L2598-2600 `"status": "control-failed", "instrument": "unproven",` `"pml_outcome_claimed": False,` and L2608 `return 2`; selftest (e4) L2048-2050 asserts `rc == 2 and "control: FAILED" in text` and no R1/R2/R3 in any json — no traceback, no 0.
- Reading A: the demanded mechanics (2, not 0, not a traceback) hold → PASS.
- Reading B: R9 names the printed token `NOTHING MAY BE CLAIMED`; that string occurs nowhere in the 2674 lines (0 grep hits), the run says "instrument unproven" instead → VIOLATION. (Also flagging R9's internal tension: "0 = analysis completed (whatever the token, including NOTHING MAY BE CLAIMED)" vs the check demanding 2 here; the code chose 2.)

## R10 — one RULES block, ≤2 doc lines per function, prose ratio — **VIOLATION**
- One block: L2386 `RULES = {` … L2408 `}`, emitted L2527. But clause text has a second home at L2264-2277 (`#: s9 STEP 0, VERBATIM: ...` … `#: v2 s11, VERBATIM ...`), same clauses quoted outside the block.
- Measured prose (ast + tokenize): functions before L1943 — 53 functions, 288 docstring lines (251 non-blank), 126 comment lines, span 1713; functions after L1943 — 28 functions, 60 docstring lines (55 non-blank), 14 comment lines, span 593. File: 2674 lines / 2356 non-blank / 302 comment-only / 380 docstring+banner lines → **16.1 % docstring, 28.9 % with comments**, not 60 %.
- Two-line rule broken after L1943 by L1957 `selftest_analysis` (11 lines), L2160 `load_capture` (8), L2290 `station_rows` (8), L2241 `check_pair` (6), L2094 `capture_name` (5).

## Summary
VIOLATION: R7, R8 (deviation record), R10 (two-line rule). UNCLEAR: R4, R6, R9 (one reading each). PASS: R1, R2, R3, R5.
