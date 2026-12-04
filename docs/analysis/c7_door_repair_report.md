# C7's door: the algebra floor is refused as an uncertainty

**Status:** repair landed in three files (`emfit/terminated_source.py`,
`emfit/source_reflection.py`, `tests/test_c7_c8_source_reflection.py`). The C7/C8
suite is green. No git operation was performed. No solver was run; every number
below is closed-form on declared literals.

**One-line verdict:** C7's source door now classifies a `magnitude_bar` in four
named steps and refuses a bar at or below `ALGEBRA_FLOOR = 1e-6` with its own
refusal reason (`SOURCE_BAR_IS_THE_FLOOR`), requiring a basis that is not the
number restated and a unit that is exactly `|Gamma|`. The single width in this
tree that survives that rule is C1's **declared Type B** propagation on Z
(0.2037474753929583 ohm) carried through `dGamma/dZ` — a declaration, not a
measurement certificate.

---

## 0. Verification (verbatim)

`pyproject.toml:62` already sets `addopts = "-q"`, so an explicit second `-q`
(i.e. `-qq`) **suppresses pytest's final summary line in this environment**;
runs therefore pass only `-p no:warnings`.

Full file:

```
$ cd /workspace && python -m pytest tests/test_c7_c8_source_reflection.py -p no:warnings
.............................                                            [100%]
29 passed in 4.39s
EXIT=0
```

C7 a11 only:

```
$ cd /workspace && python -m pytest tests/test_c7_c8_source_reflection.py -p no:warnings -k "c7_a11"
..                                                                       [100%]
2 passed, 27 deselected in 0.41s
EXIT=0
```

No failures, no xfail, no skips: the strict-xfail that documented the missing
rule is gone (see D5, a11).

---

## D1. The defect

Before the repair, `_consume_source` (`emfit/terminated_source.py`) validated the
source width with a single guard — the guard that stood at the bar's validation
site before this repair (today `emfit/terminated_source.py:530-531`):

```python
if not _finite(magnitude_bar) or float(magnitude_bar) <= 0.0:
    raise SourceNotMeasured(
        SOURCE_HAS_NO_UNCERTAINTY.format(magnitude_bar=magnitude_bar))
```

That is the whole rule. Three consequences, and they are not the same defect:

1. **The floor was a legal uncertainty.** A bar of exactly `1e-6` — the very
   number C8's arms were written against, and the resolution of the algebra on a
   noiseless closed-form record (`|dGamma| <= 7.9e-17` for analytic phasors,
   `1.121e-16` for a real pair whose mirror terms cancel exactly:
   `emfit/source_reflection.py:84`, `:101`) — passed the door. A bar at the floor
   says nothing about any instrument. It is a point claim wearing a bar's
   clothes, and it licensed the claim "R_src's effect is bounded to within the
   resolution of the arithmetic", which no measurement supports.
2. **Wrong fault reported.** A caller who supplied `1e-6` had supplied a bar;
   the door told them they had supplied "no usable bar"
   (`SOURCE_HAS_NO_UNCERTAINTY`, `:300-303`), which points at the wrong fix and
   invites them to widen the number to *any* positive value — precisely the
   licence the repair removes.
3. **No claim content required.** Nothing asked *where* the width came from or
   *what* it was measured in, so a bare `0.05` — or a "basis" that merely
   restated the number — was as good as a justified one.

The measured cost of (1), kept as history in the a11 docstring
(`tests/test_c7_c8_source_reflection.py:1464-1470`): with the floor as the bar,
the same step graded

```
shift = 9.742394384796536e-03 = 9742.394385 bars of 1e-6  ->  FAIL-DISAGREEMENT
```

— a licensed claim turned into a failure by the *kind* of number the bar was, not
by any measurement.

---

## D2. The ruling, and every changed anchor

### The ruling

A width is a claim. C7's door therefore classifies a `magnitude_bar` in four
steps, in the order the frozen requirement names them, and each step has its own
refusal name so that the message names the actual fault:

| Step | Guard | Refusal constant | What it means |
|---|---|---|---|
| 1 | `emfit/terminated_source.py:529-536` | `SOURCE_HAS_NO_UNCERTAINTY` (`:300-303`) | absent, non-numeric (`bool`/`str`/`bytes` included), non-finite, or `<= 0` |
| 2 | `emfit/terminated_source.py:541-544` | `SOURCE_BAR_IS_THE_FLOOR` (`:305-313`) | a number, but at or below `ALGEBRA_FLOOR = 1e-6` (`:218`) — a numerical safeguard, not an uncertainty |
| 3 | `emfit/terminated_source.py:546-550` | `SOURCE_BAR_HAS_NO_BASIS` (`:315-320`) | no basis, a non-string basis, a blank basis, or a basis that only restates the number |
| 4 | `emfit/terminated_source.py:552-558` | `SOURCE_BAR_HAS_NO_UNITS` (`:322-326`) | no unit, or a unit whose `strip()` is not exactly `MAGNITUDE_BAR_UNITS = "\|Gamma\|"` (`:223`) |
| — | `emfit/terminated_source.py:560-564` | `SOURCE_NOT_QUALIFIED` (`:328-332`) | C8's own `state != PASS-AGREEMENT` or `eligible is not True` |

The returned dict (`:569-576`) is unchanged, down to
`"magnitude_bar": float(magnitude_bar)` at `:572`: the rule decides, the record
reports.

### Exact messages (verbatim, `{}` are the format fields)

```
SOURCE_HAS_NO_UNCERTAINTY  (:300-303)
C7: source_measurement carries no usable bar (magnitude_bar={magnitude_bar!r}).
A source reflection quoted without an uncertainty is a point claim, and the frozen
requirement asks for three things of which the uncertainty is one (...)
```

```
SOURCE_BAR_IS_THE_FLOOR  (:305-313)
C7: source_measurement's magnitude_bar={magnitude_bar!r} is at or below the algebraic
resolution floor ALGEBRA_FLOOR={floor!r}, so no measurement uncertainty was supplied.
The floor is the resolution of the algebra on a noiseless record, NOT a measurement
uncertainty, and a bar at the floor is a point claim wearing a bar's clothes. Supply an
independently supported bar STRICTLY greater than the floor, with its basis and units
-- C1's declared propagation, section_impedance_bar() = 0.2037474753929583 ohm on Z,
carried through dGamma/dZ = 2*Z0/(Z + Z0)^2, is the one such input that exists in
this tree (emfit/pulse_probe_pairing.py:213-229, 330-350)
```

```
SOURCE_BAR_HAS_NO_BASIS  (:315-320)
C7: source_measurement's magnitude_bar={magnitude_bar!r} carries no basis
(magnitude_bar_basis={basis!r}). A bar is a claim about a measurement, and a claim
has to be stated: the basis names the independent input the width comes from. A
restated number is not a basis -- a bar written out again in words is still a bare
number
```

```
SOURCE_BAR_HAS_NO_UNITS  (:322-326)
C7: source_measurement's magnitude_bar={magnitude_bar!r} carries no usable unit
(magnitude_bar_units={units!r}, expected {expected!r}). A width without a unit is a
number that can be misread as ohms or as radians; a |Gamma| bar is dimensionless and
must say so
```

### Why the floor gets its own name

- **Because the fault is different, and the fix is different.** Step 1's fix is
  "supply a bar at all"; step 2's fix is "supply a bar that comes from something
  other than the arithmetic". Folding step 2 into step 1 tells a caller who did
  supply a number that they supplied none, and the only edit that message invites
  is widening the number to any positive value — the exact licence being closed.
- **Because the refusal is a boundary, and boundaries are tested as text.** The
  suite pins both the constant and the raise site as normalised source text
  (`tests/test_c7_c8_source_reflection.py:1520-1529`, `:1542-1545`), so an edit to
  an operand or to the sense of the comparison fails an arm instead of slipping
  past. A single merged guard could not be pinned that way.
- **Because the message can then be actionable.** `SOURCE_BAR_IS_THE_FLOOR` names
  what the floor *is* (resolution of a noiseless algebra), what it is *not* (an
  uncertainty), and which input in this tree does exist instead — C1's declared
  propagation, with its value (0.2037474753929583 ohm) and its citation
  (`emfit/pulse_probe_pairing.py:213-229`, `330-350`), plus the propagation law
  `dGamma/dZ = 2*Z0/(Z + Z0)^2`. The refusal is a route, not a wall.

### Changed anchors (file:line, all verified on this tree)

`emfit/terminated_source.py`

| Anchor | Change |
|---|---|
| `:210-218` | `#:` docstring declaring `ALGEBRA_FLOOR = 1e-6` — "the resolution of the algebra on a noiseless closed-form record ... it is NOT a measurement uncertainty", pinned equal to C8's floor by the suite so the two cannot drift |
| `:220-223` | `MAGNITUDE_BAR_UNITS = "\|Gamma\|"` — dimensionless, and still declared |
| `:300-303` | `SOURCE_HAS_NO_UNCERTAINTY` kept, now strictly the absence/non-number fault |
| `:305-313` | **new** `SOURCE_BAR_IS_THE_FLOOR` |
| `:315-320` | **new** `SOURCE_BAR_HAS_NO_BASIS` |
| `:322-326` | **new** `SOURCE_BAR_HAS_NO_UNITS` |
| `:447-448` | `_NUMBER_CHARS = frozenset("0123456789+-.eE_ ")` |
| `:451-462` | **new** `_restated_number()` — a basis that is a number written again is not a basis; the test is deliberately narrow so every real basis survives |
| `:500-515` | `_consume_source` docstring rewritten to state the four-step classification and the floor rule |
| `:529-558` | the four guards (one numeric/bool/str guard, one floor guard, one basis guard, one unit guard), each raising its own name |
| `:569-576` | return dict unchanged |

`emfit/source_reflection.py`

| Anchor | Change |
|---|---|
| `:287-289` | `#:` note + `ALGEBRA_FLOOR = 1e-6` — "It is NOT an uncertainty; `emfit/terminated_source.py` refuses a bar at or below it" |
| `:291-303` | `FLOOR_IS_NOT_A_BAR` rewritten: the floor is stated as refused by C7's door; C1's propagation (8.485281e-03 at a short, 1.245449e-03 at `\|Gamma\| = 0.35`) is stated as a **TYPE B** input a caller *may* declare as a basis (declared 0.1 % per-probe amplitude noise at k = 3, not a measured certificate); `c1_bar_ohm`/`c1_bar_gamma` are still reported beside every measurement and are still never C8's gate bar |
| `:444-450` | two **trailing, defaulted** fields on `GammaMeasurement`: `magnitude_bar_basis: str \| None = None` (`:449`), `magnitude_bar_units: str \| None = None` (`:450`), with a comment saying why they are trailing and defaulted and that C8's own door does not read them |
| `verdict` (def at `:565`) | C8's `verdict()` untouched: `:565-620` is the interior this claim rests on — the bar is required non-`None` and non-negative (`:596-608`), and neither basis nor units is read |

`tests/test_c7_c8_source_reflection.py`

| Anchor | Change |
|---|---|
| `:30-45` | module docstring: C8's bars are still the 1e-6 algebra floor "— which C7's door therefore REFUSES (c7_a11): the C7 block below consumes a source record carrying a declared TYPE B bar" |
| `:176-177` | `benign_set(magnitude_bar=FLOOR, phase_bar=FLOOR, ...)` **unchanged** (see D3) |
| `:789-830` | new C7 fixture block: `C1_BAR_OHM` (`:811`), `C7_SOURCE_BASIS` (`:813-819`), `_c1_bar_gamma()` on the literal `Z0` (`:822-824`), `_C7_LOAD = benign_set()[1]` (`:827`), `C7_SOURCE` (`:828-830`) |
| `:318-320` | `_fields` pin: `len(sr.GammaMeasurement._fields) == 28` and `_fields[-2:] == ("magnitude_bar_basis", "magnitude_bar_units")` |
| `:967-1072` | a4: nine `getattr` reads pinned (`:1060-1063`), the Type B width cross-checked three ways (`:983-988`), and the new refusals asserted — floor, floor/2, basis `None`/"   "/`"0.008485281374238573"`, units `None`/`""`/`"ohm"` (`:1014-1024`) |
| `:1436-1556` | a11 rewritten as `test_c7_a11_floor_bar` in four blocks, with the pre-repair grading kept as prose history (`:1464-1470`) |
| `:1559-1646` | **new** `test_c7_a11_floor_bar_must_refuse_the_floor`, a plain test (no xfail) sweeping the boundary in five blocks: the floor and every width below it, one hair above it, basis and unit, non-numbers, and the one admitted input |

---

## D3. Why the fixture was rewired at `C7_SOURCE`, not inside `benign_set`

`benign_set()` (`tests/test_c7_c8_source_reflection.py:176-177`) is **C8's**
fixture: three declared standards, `magnitude_bar = phase_bar = FLOOR`. It is
consumed at eight call sites inside the C8 arms — `:220` (a2), `:262`, `:268`,
`:292`, `:307`, `:308`, `:311` (a3) and `:420` (a7) — by **three** of the
seventeen C8 arms, not by all seventeen. The other arms that reach a bar do not
go through it: nine arms hand the floor literal to `sr.verdict` themselves, at
thirteen call sites (`:274`, `:303`; `:345`; `:356`, `:362`, `:367`; `:395`;
`:410`, `:415`; `:429`; `:459`; `:652`; `:698`), and the remaining seven (a1,
a10–a15) never call `sr.verdict` at all.

Pointing `benign_set` at a Type B bar would have bought **nothing** for C8 and
cost a great deal:

1. **C8's own door would not have got any stricter.** `verdict()` reads the bar
   as a float and refuses only `None` (`:596-599`) and negative values
   (`:606-608`); it reads neither `magnitude_bar_basis` nor `magnitude_bar_units`
   (see the comment at `:444-448`). Widening the fixture would have changed
   numbers, not rules.
2. **It would have moved the numbers of every arm that reads it, and their
   printed pages.**
   `delta_magnitude_bars` / `delta_phase_bars` are bar-*counts* derived from
   `magnitude_bar` (`GammaMeasurement:430-433`); six assertions in the file read
   them, and `sr.format_report()` pages pinned in a3 (`:307-311`) would print a
   different width (`1.245449e-03` instead of `1.000000e-06`). The C8 arms were
   written against the floor; a floor is what they are *about*.
3. **It would have made the module's own prose false.** `FLOOR_IS_NOT_A_BAR`
   (`emfit/source_reflection.py:291-303`) and the module docstring state that
   C8's bars are still the 1e-6 floor. That statement has to stay true, because it
   is the reason the two gates disagree.
4. **One gate's door rule must not repaint another gate's evidence.** The repair
   belongs at the one place C7 reads a source.

So the rewire is at `C7_SOURCE` (`:827-830`), built with `_replace` from the
genuine C8 record `benign_set()[1]`: the measurement, the provenance, the state
and the eligibility are the C8-built ones — only the width triple changed. Blast
radius: one C7 fixture (`C7_SOURCE`) instead of C8's own `benign_set`, which
three arms read directly and whose width the module's prose declares. The a11
docstring (`:1445-1453`) and the fixture comment (`:792-810`) both say this in
place.

The C8 loose door is still demonstrated inside the test: `test_c7_a11_floor_bar_must_refuse_the_floor:1640-1645` takes a record **as C8 itself builds
it** (`benign_set()[1]`, floor width, no basis, no unit), shows it is a real
record, and shows C7 refuses it. The disagreement is asserted, not described.

---

## D4. The Type B bar — the numbers, and exactly what they are not

### Where it comes from

C1 declares a bar on the **section impedance**, not on `|Gamma|`:

```
DeltaZ = k * sqrt(2) * 1.0e-3 * Z0
       = 3 * sqrt(2) * 1.0e-3 * 48.0237405
       = 0.2037474753929583 ohm
```

(`1.0e-3` is the declared 0.1 % **per-probe** relative amplitude noise; `sqrt(2)`
combines the two probes of the V/I pair; `k = 3` is the coverage factor. Source:
`emfit/pulse_probe_pairing.py:213-229`, `330-350`, reported as
`c1.section_impedance_bar()`.)

Carried to a bar on `|Gamma|` through the reflection slope:

```
dGamma/dZ = 2*Z0/(Z + Z0)^2
magnitude_bar = |dGamma/dZ| * DeltaZ     at the record's OWN z_measured
```

At this record's load (`z_measured = (71.77666643833271-36.88644858732049j)`,
`|Gamma| = 0.35`):

```
magnitude_bar = 0.0012454493815962314   (|Gamma|, dimensionless)
              = 1245.4493815962314 x ALGEBRA_FLOOR
```

At a short the same law gives `8.485281e-03` (0.8485 %) — the other end of the
range for this system. Both values are stated in
`emfit/source_reflection.py:296-300`.

### What it is, said plainly

> **This is a DECLARED TYPE B input, not a measured certificate.** It is not
> C7's residual, not C8's measured disagreement, not an instrument calibration,
> and not the algebra floor. It is a *declaration made before the run* — 0.1 %
> per-probe amplitude noise at `k = 3` — propagated through a closed-form slope.
> **No instrument-verified bar on `|Gamma|` exists anywhere in this tree.** The
> only independently declared width is C1's bar on Z, and C7's door admits it as
> a caller's *basis*, not as evidence that `R_src` was measured.

The fixture's own basis string says exactly this, in the record
(`C7_SOURCE_BASIS`, `:813-819`): "TYPE B, declared before the run and never
fitted to it ... Not a measured certificate, not this gate's residual, and not
the 1e-6 algebra floor".

### How the number is pinned (three independent ways)

1. **Test-side algebra on the file's LITERAL `Z0`** (`:78`, `:811`, `:822-824`).
   `_c1_bar_gamma()` shares no symbol with either production module, so the
   production propagation cannot agree with this file by construction.
2. **Agreement with the propagation C8 reports beside the same measurement**
   (`c1_bar_gamma`): `rel=1e-15` for a4 (`:983-985`) and `rel=1e-12` for a11
   (`:1488-1489`). Measured: both are `0.0012454493815962314`, since it is the
   same `z_measured` — the cross-check is a real identity, not a tautology of
   copied constants.
3. **Clearance from the floor it must clear:** `> 1e3 * FLOOR` (`:986`, `:1490`),
   measured at 1245.4 floors.

Plus the claim content: `magnitude_bar_basis == C7_SOURCE_BASIS` and
`magnitude_bar_units == c7.MAGNITUDE_BAR_UNITS == "|Gamma|"` (`:987-988`,
`:1491-1492`).

---

## D5. Per-arm: bar, state, reason — before and after

**Two effects, kept apart.** (i) The *fixture width* `1e-6 -> 0.0012454493815962314`
in every arm, forced by the new door. (ii) The *shift bar each claim declares*,
which the repair did not touch in a1..a10. Effect (i) is consumed-and-reported
only: the five grading rules (`emfit/terminated_source.py:655-694`) read
`gamma_pec`, `gamma_terminated`, `shift`, `shift_bar` and nothing else; the source
width is carried at `:710` and printed at `:767`. Effect (ii) is what moves a
state. Every arm pins its expected state and numbers by assertion and the suite is
green, so each measured value below equals a pin that predates the repair — with
the single exception of a11, whose pin is the one this repair changed.

The `shift`/`shift_in_bars` figures are the arm's own printed output
(`pytest -s`, `C7 ...` lines).

| Arm | Bar graded against | State (measured) | Before → After | Cause |
|---|---|---|---|---|
| `c7_a1` | none — no grading happens | — | — → — | structural: the bar is keyword-only with no default, and a whole-signature positional call is a `TypeError` |
| `c7_a2` | none | — | — → — | structural: a frozen `ShiftBar`, a bare float is `SHIFT_BAR_IS_A_CLAIM` |
| `c7_a3` | `0.0` (and `0.05` for the blank-basis refusals) | `INDETERMINATE`, `shift=9.742394e-03`, `shift_in_bars=inf` | unchanged | zero-width bar: "a claim of infinite precision no measurement supports" |
| `c7_a4` | `0.05` | `PASS-AGREEMENT`, `shift=9.742394e-03`, `0.195` bars, `eligible=True` | state unchanged; `source_magnitude_bar` `1e-6 -> 1.245449e-03` (reported) | consumed-and-reported: the width is read, cross-checked, printed — never graded on. This arm now also carries the nine-`getattr` read-set pin and the new refusal assertions |
| `c7_a5` | `0.05` with two equal-`Gamma` records | `INDETERMINATE`, `shift=0.0` | unchanged | rule 3: a zero shift is the arithmetic cancelling, not agreement |
| `c7_a6` | none — every call refuses | — | — → — | run-refusals only (`NO_RUN`, `RUN_IS_NOT_A_RUN`, `RUN_HAS_NO_RECORD`, `RUN_HAS_NO_GAMMA`, kind swap) |
| `c7_a7` | `0.05`, `1.0`, `shift`, `shift*1.000001`, `shift*0.999999`, `0.0` | all four states reached: `PASS-AGREEMENT` at `bar == shift` (`1.000` bars) and `shift*1.000001`; `FAIL-DISAGREEMENT` at `shift*0.999999`; `FAIL-NO-MEASUREMENT` on poisoned `Gamma`; `INDETERMINATE` on `shift==0`, on `2e-17`, and on a zero-width bar | unchanged | one step, all four states it can reach, exactly one of them eligible |
| `c7_a8` | `0.05` (seven gradings) | `PASS-AGREEMENT` in all seven, `shift` unchanged to a measured residue of `2.776e-17` | unchanged | characterisation: a common error cancels in the difference (\|e\| = 5.0e-02, 5.1x the shift, moves nothing) |
| `c7_a9` | `1e-6` — a **shift** bar, not the door's source bar | `FAIL-DISAGREEMENT`, `shift=1.749818e-02`, `17498.177` bars | unchanged | phase sensitivity: `2\|G\|sin(dphi/2)` breaks a bar that the magnitude-only difference (`5.551115e-17`) sails past. **The door's new rule is about the source record's `magnitude_bar` and does not touch this literal** (see D6) |
| `c7_a10` | `0.05`, `shift*0.5`, `0.0` | `PASS-AGREEMENT` / `FAIL-DISAGREEMENT` / `INDETERMINATE` | states unchanged; the page now renders `source bar = 1.245449e-03` (the assertion is `("%.6e" % agree.source_magnitude_bar) in page`, so it follows the fixture) | the page prints the consumed width; a rendering is not a measurement |
| `c7_a11_floor_bar` | **before:** the fixture's floor, `1e-6`. **after:** the claim's own `0.05` | **before:** `FAIL-DISAGREEMENT` at `shift = 9.742394384796536e-03` = `shift_in_bars = 9742.394385` bars of `1e-6`, `eligible=False`. **after:** `PASS-AGREEMENT`, `shift` unchanged at `9.742394e-03`, `0.195` bars of `0.05`, `eligible=True` | `FAIL-DISAGREEMENT -> PASS-AGREEMENT` | two changes, and both matter: the **door rule** makes the old grading unproducible (a source record with a floor-wide bar cannot reach the comparison at all — it raises `SOURCE_BAR_IS_THE_FLOOR`), and the **arm now grades the bar the claim actually declares** (`0.05`), which the same step always met. The pre-repair numbers are kept in the docstring as measured history and asserted nowhere, because they can no longer be produced |

Supporting detail for a11 (all measured this run):

- the width the arm consumes: `0.0012454493815962314` — floor `1e-06`, C1's bar on
  Z `0.2037474753929583` ohm, `|Gamma| = 0.35`;
- the door's refusal of the floor is asserted as text (`:1520-1529`): the constant,
  `"ALGEBRA_FLOOR"`, `"1e-06"`, `"NOT a measurement uncertainty"`,
  `"0.2037474753929583"`, `"dGamma/dZ"`;
- the boundary is pinned from both sides (`:1589-1598`): `FLOOR`, `FLOOR/2`,
  `FLOOR*1e-3`, `1e-9`, `5e-324` are all refused; `FLOOR*(1+1e-12)` is admitted and
  graded (`PASS-AGREEMENT`, `0.195` bars) — that width is a different rule's
  business, not the floor's;
- the claim content is pinned (`:1600-1615`): twelve non-bases refused
  (`None`, `""`, `"   "`, `"\t\n "`, `"1e-6"`, `"0.008485281374238573"`,
  `" 0.00848 "`, `"6"`, `7`, `0.0085`, `True`, `["C1's bar"]`, `b"C1's bar"`),
  thirteen non-units refused (`"ohm"`, `"Ohm"`, `"ohms"`, `"rad"`, `"|gamma|"`,
  `"1"`, `1`, `0.5`, `True`, `["|Gamma|"]`, …), while padded
  `"  |Gamma|  "` is admitted (the gate strips, then requires the token exactly);
- the non-numbers are pinned separately (`:1617-1622`): `0.0`, `-0.0`, `-1e-6`,
  `-1.0`, `nan`, `±inf`, `None`, `True`, `False`, `"0.05"`, `b"0.05"`,
  `complex(0.05, 0.0)`, `object()`, `[0.05]`, `{"bar": 0.05}` all raise
  `SOURCE_HAS_NO_UNCERTAINTY`.

---

## D6. What this does NOT establish

1. **C7 still measures nothing.** It consumes a C8 record and grades a difference
   of two runs. The repair hardened a *door*; it produced no evidence about any
   source.
2. **Every grade in the C7 block is conditional on a declared input.** The width
   is 0.1 % per-probe amplitude noise at `k = 3`, declared, never measured. A
   discharge of C7 needs C8 discharged first, and no instrument-verified bar on
   `|Gamma|` exists in this tree. Nothing above says otherwise.
3. **The door cannot tell a true declared bar from a plausible-sounding false
   one.** `_restated_number` refuses a basis that is the number written again; it
   cannot referee prose. The door raises the *cost* of a bar with no basis, it
   does not make a fabricated basis impossible.
4. **C8's door is now the looser of the two, and that is a defect on C8's side.**
   `verdict()` (def at `emfit/source_reflection.py:565`; `:565-620` is the
   interior this claim rests on) admits `magnitude_bar = 0.0`
   (graded `INDETERMINATE`, never refused) and `magnitude_bar = 1e-6` (a
   `PASS-AGREEMENT` can be licensed at the floor), and reads neither
   `magnitude_bar_basis` nor `magnitude_bar_units`. The two gates disagree by
   design and in that order — but the asymmetry is now explicit, asserted at
   `tests/...:1640-1645`, and owed a repair.
5. **The arms' own shift bars are the same defect one level up.** a1..a10 declare
   `0.05`, `0.0`, `1.0`, `shift`, `shift*1.000001`, `shift*0.999999`, `1e-6` as
   bare float literals whose `basis` is test prose. **Next item:** the shift bar
   has no unit and its basis does not name an independent input, so C7's
   *comparison* bar is exactly as unjustified as C7's source bar used to be.
6. **No solver, no instrument, no new physical claim.** Every number here is
   closed-form on declared literals; the suite runs in-container with no solver
   and no record.

---

## Change inventory

| File | Lines touched | Nature |
|---|---|---|
| `emfit/terminated_source.py` | `:210-223` (floor + unit), `:305-326` (three new refusal texts), `:447-462` (`_restated_number`), `:500-558` (docstring + four guards), return dict untouched | production rule |
| `emfit/source_reflection.py` | `:287-303` (floor note, `FLOOR_IS_NOT_A_BAR` rewritten), `:444-450` (two trailing defaulted fields) | declaration + record surface; C8's verdict untouched |
| `tests/test_c7_c8_source_reflection.py` | `:30-45` (docstring), `:318-320` (`_fields` pin), `:789-830` (C7 fixture), `:967-1072` (a4), `:1436-1646` (a11 + new boundary test) | pins |

## D7 — `SIGMA_COMPLEX_REL` carries its status: declared, and *underived*

**The flag.** The tree already has a way of saying that a number is a judgement rather than a
result, and it says it at the number's own site of declaration, in prose:

> The number is **proposed, not derived**; the operator should rule on it.
> — `reports/2026-10-26_13-52-03_Design_pass_1__modal_port_pipeline_ownership__and_.md:182`

(that sentence is the "Why that tolerance" line of §8(a); the same section is replicated at
`docs/design/modalport_ownership.md:171`, and the flag is entered as register rows at
`docs/design/d52b_claim_inventory.md:121` — row A23, "YES — self-declared as proposed" — and
`docs/design/soundness.md:265` — row A23, "the document, explicitly **proposed, not derived**").
So the convention has two forms: the sentence at the number, and the row in a register that a
reviewer can audit. There is no code-level form of it anywhere in the tree; this section is
form (2) for the flag added in form (1) below.

**What was flagged.** `emfit/pulse_probe_pairing.py` builds C1's complex bar as
`k * sqrt(2) * sigma * Z0` (:350). Its `sigma` — `SIGMA_COMPLEX_REL = 1.0e-3`, "0.1 % on the
amplitude" — has never been measured or derived in this repository: no uncertainty budget for
the acquisition is recorded anywhere, and nothing reads the number back from data. It was
already described as "declared rather than measured", which states the *kind* of number but not
its standing. The declaration now says both, at the constant (:213-224):

```
#: Declared, and *underived*: the number is **proposed, not derived**, and
#: the operator should rule on it -- the flag this tree already carries for an underived number
#: (reports/2026-10-26_13-52-03_Design_pass_1__modal_port_pipeline_ownership__and_.md:182, at the
#: number itself, and in the registers that quote it, docs/design/d52b_claim_inventory.md:121 and
#: docs/design/soundness.md:265).  Nothing in this tree measures or derives 1.0e-3, and no
#: uncertainty budget for the acquisition is recorded anywhere, so the width is a DECLARED
#: property of the acquisition, not a measured one.  A campaign that quotes this sigma quotes
#: that status with it.
```

`SIGMA_COMPLEX_REL` keeps its value; no expression in the module changed.

**The three inputs do not share a status, and the bar inherits the weakest of them.** The same
paragraph now stands in `section_impedance_bar`'s docstring (:340-348), where the bar is formed:

| input | value | status | where it is evidenced |
|---|---|---|---|
| `SIGMA_COMPLEX_REL` | 1.0e-3 | **DECLARED, underived** | nothing measures it; this flag |
| `BAR_COVERAGE` (k) | 3.0 | **empirically supported** | 64 repetitions of the two planes: `alpha_route_bar() == approx(BAR_COVERAGE * alpha_spread, rel=0.35)` — `tests/test_c6_independent_beta_alpha.py:453` (docstring) and `:484-485` (the two assertions) |
| `sqrt(2)` | — | **structural, not empirical** | the bar is a ratio of two probes — `emfit/pulse_probe_pairing.py:227-228`, same words |

One declared input, one supported factor, one structural factor: the bar is **declared, not
measured**. Note the asymmetry is the point — the coverage factor is *not* a wish, and saying so
is what keeps the flag on `sigma` from reading as a blanket disclaimer over the whole bar.

**What this does not do.** It does not make 1.0e-3 defensible, and it does not move the bar. It
makes the number's status *visible and attributable*: a reader of the constant, and a reader of
the bar, cannot mistake it for a measured uncertainty, and the operator owns the ruling. Whether
the acquisition can support 1.0e-3 is a separate question, unanswerable from the artefacts in
this repository.

**The flag is not deletable.** `tests/test_c1_pulse_probe_pairing.py::test_t9_the_declared_
sigma_carries_its_underived_status` reads the module's own source (`inspect.getsource(c1)` with
`#`/`#:` markers stripped and whitespace normalised, so a reflow passes) and pins: the phrase
"proposed, not derived" exactly once, the ownership clause "the operator should rule on it"
exactly once, the flag *preceding* `SIGMA_COMPLEX_REL`'s assignment with nothing but further
`#:` lines between them, and the three statuses in the function's docstring. Provenance only: the
arm also asserts `c1.SIGMA_COMPLEX_REL == 1.0e-3` and `bar() == 0.2037474753929583`, so it
cannot be satisfied by changing the number.

Two runs, on the tree as left:

- flag present — `pytest tests/test_c1_pulse_probe_pairing.py -k t9` → **1 passed**;
- flag block deleted with a text edit — → **1 failed**, `AssertionError: the underived-number
  flag is not on exactly one declaration` (`assert 0 == 1`);
- block restored verbatim — → **1 passed**; `grep -c` finds the phrase once.

Both files together: `pytest tests/test_c1_pulse_probe_pairing.py tests/test_c7_c8_source_
reflection.py` → **39 passed**.

**One citation this moved.** `tests/test_c7_c8_source_reflection.py:817` quotes the C1
declarations as "emfit/pulse_probe_pairing.py:211, 216-220, 321-331". The insertions shift the
`SIGMA_COMPLEX_REL` block to :213-224 (value :225) and `section_impedance_bar` to :330-350; the
quoted string is report text, not an assertion, so nothing fails — but the citation is now stale
and should be updated when that file is next open. `:211` (Z0) and `:816`'s anchor still resolve
correctly.


---

## R2/R3 - one number, two roles

**The defect.** `|Gamma|` was carried as one width with two incompatible meanings: in the *acceptance* role it is the gate (|Gamma| must be at most the admissible value), in the *uncertainty* role it is the error bar (|Gamma| plus or minus that width). One field silently let a caller feed a gate value in as an error bar. The number then read as infinitely precise and the door graded it without complaint.

**The repair.** Two nominal types, never aliases: `source_reflection.AcceptanceBar` and `source_reflection.UncertaintyBar`, both `NamedTuple(width, basis, units)` with `units='|Gamma|'`. Neither is an `isinstance` of the other; each is built by a factory that refuses the wrong role, the wrong basis and the wrong units. `GammaMeasurement` grew from a triple to two named fields, `magnitude_bar_acceptance` and `magnitude_bar_uncertainty` (27 fields total), so a record *says* which role its number plays. `verdict(*, evidence, acceptance_bar, phase_bar, port_plane=None)` (`emfit/source_reflection.py:785`) refuses a positional, a `None`, an `UncertaintyBar` (`ACCEPTANCE_BAR_IS_AN_UNCERTAINTY`) and a bare number (`ACCEPTANCE_BAR_IS_A_NUMBER`). `terminated_source.ShiftBar(bar, basis, units='|Gamma|')` (`:383-397`) and `_consume_source` (`:527-628`) read **only** the uncertainty slot.

**Refusal order is part of the contract** (proven by AST walk, in this order): `NO_SOURCE_MEASUREMENT` < `SOURCE_HAS_NO_NUMBER` < `SOURCE_HAS_NO_BASIS` < `SOURCE_HAS_NO_UNCERTAINTY` < `SOURCE_BAR_IS_AN_ACCEPTANCE_BAR` < `SOURCE_BAR_IS_THE_FLOOR` < `SOURCE_BAR_HAS_NO_BASIS` < `SOURCE_BAR_HAS_NO_UNITS` < `SOURCE_NOT_QUALIFIED`. The *role* guard (`:571-578`) precedes the *width* guard (`:595`): an above-floor `AcceptanceBar` is refused **by name**, not by size, which is pinned behaviourally with a 1e3x above-floor acceptance bar. `ALGEBRA_FLOOR` stays admissible as an acceptance width and is refused by `declare_uncertainty_bar`: you may be *required* to be better than the floor, you may not *claim* the floor as your precision.

**C8 declares the floor as its acceptance bar.** Its record therefore carries `magnitude_bar_acceptance.width == ALGEBRA_FLOOR` and `magnitude_bar_uncertainty is None`, and the door refuses it with `SOURCE_HAS_NO_UNCERTAINTY`. That is the honest reading: a floor is a bound, not a measurement of precision. The C8 row of `test_c7_a11_floor_bar_must_refuse_the_floor` (`tests/test_c7_c8_source_reflection.py:1761`-`:1768`) was migrated on exactly this expectation value.

**Two internal names did not change, deliberately.** `terminated_source.MAGNITUDE_BAR_UNITS` stays a *local* constant (`:227`): importing it from `source_reflection` would be a second definition of the same literal, so the two are pinned equal by test instead (`"|Gamma|"` on both modules). And the dict returned by `_consume_source` still has the key literally `"magnitude_bar"`. That is an internal hand-off key between two functions in one module, not a record field; renaming it would touch no contract and no test.

**Test migration (no weakening).** `tests/test_c7_c8_source_reflection.py` grew to 1769 lines and reports **31 passed**. Every change is an expected-value or plumbing change: the C7 fixture now declares its uncertainty bar through `sr.declare_uncertainty_bar(...)`; `ShiftBar._fields` reads `("bar","basis","units")`; the hand-built bars inside the refusal tests use `sr.UncertaintyBar(A,B,C)` directly, which *bypasses* the factory on purpose so that the two-layer refusal (factory, then door) stays pinned; every refusal constant was obtained by running the code, none was guessed. The a4 `read_attrs` exact-set went 9 to 7 because the triple collapsed into one field. The a4 import-set pin gained `"emfit"`: `terminated_source` now imports the two bar types, so that module legitimately appears in its import graph. Two tests were added: `test_r2_ac_and_unc_bars_are_two_types` and `test_r2_c7_refuses_the_acceptance_role_by_name`. Nothing was deleted, skipped, or loosened; no `==` became a membership test.

**Regression.** All other affected suites stayed green: c1 10, c5 12, c6 8, recorded_run 8, solvefs 19, sparams 39, and a combined run of four files 61 passed. `tests/test_studies.py`: 79 of 82 green, zero failures, and three loaded-run tests exceed the per-command cap (more than 200 s each) and remain unverified. That file names no R2 vocabulary and `emfit/studies.py` imports none of the changed modules, so it cannot be affected by this change by construction.

---

