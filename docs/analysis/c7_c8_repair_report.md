# C7/C8 test repair - one defect in a fixture, one defect the door still has

## 1. What this report is, and what it is not

### 1.1 Scope

This records a **test-side** repair to `tests/test_c7_c8_source_reflection.py`: the C8 forward
model, which shared both a symbol and an expression with the reduction it was used to test, and
C7's missing statement of the rule its own acceptance door does not have. No production file is
edited by either turn that produced it - `emfit/terminated_source.py` and
`emfit/source_reflection.py` are byte-identical to `HEAD` (`git status` reports the test file as
the only modified file of the two, §5) - so nothing here amends a gate, a bar or a grade.

### 1.2 What it discharges

**Nothing.** C7 and C8 keep exactly the grades the governing report gives them: both are
**CONDITIONAL TRUTH** at `docs/analysis/v7_assignment_report.md:1166-1167`, C7's default stays
at **PEC** (`:665`), and neither is passed by any arm, old or new. The C8 repair makes the C8
arms *non-vacuous* - they can now fail - which is a statement about the test, not about the
gate. The C7 arm presents the input a refusal is owed for and states the rule that is absent;
it does not supply it.

### 1.3 Labels

**CODE** - read from the tree at the cited line. **ALGEBRA** - derived here from the premises
stated beside it. **MODEL-SYNTHETIC** - a declared or simulated quantity. **MEASURED** - a value
obtained from the physical apparatus. No **MEASURED** value appears in this document, because no
campaign has been run: MEASURED occurs only as a statement of absence. Every number quoted below
was measured by running this tree in-container (§5), and every one is labelled MODEL-SYNTHETIC or
ALGEBRA accordingly.

## 2. The C8 defect and its repair

### 2.1 The three couplings (CODE, before the repair)

The old fixture inverted the reduction and then inverted the reduction again:

* `zof` (`tests/test_c7_c8_source_reflection.py:81-83`) and `gz` (`:86-88`) were built on
  `c1.Z0_SECTION_OHM`, the same module attribute `emfit/source_reflection.py` reads at call time
  in three places - `:537` (`denominator = z + c1.Z0_SECTION_OHM`), `:542` (the singularity
  refusal) and `:543` (the returned `(z - c1.Z0_SECTION_OHM)/denominator`).
* The fixture's own reference impedance was that same constant,
  `Z0 = c1.Z0_SECTION_OHM` (`:60`): one symbol, two sides of the comparison.
* `LOAD_PAIR = pair(ANA * zof(G_LOAD), ANA)` (`:125`) made `V/I` identically `zof(G_LOAD)`, so
  the reduction's `gz` recovered the declared `G` by construction and the round trip
  `gz(zof(G)) == G` hid either half: a wrong `Z0` in `zof` cancelled against the same wrong `Z0`
  in `gz`, and a wrong `Z0` in the reduction cancelled against both.

### 2.2 The repair (CODE, this tree)

* `_pair_from_gamma` (`tests/test_c7_c8_source_reflection.py:119-142`) builds each pair by
  travelling-wave superposition on a declared reflection - `v = amp*(1 + gamma)`,
  `i = amp*(1 - gamma)/z0` - and never forms an impedance.
* The reference impedance is an independent LITERAL, `Z0 = 48.0237405` (`:74`), transcribed
  from `emfit/pulse_probe_pairing.py:211` and sharing no symbol with `c1.Z0_SECTION_OHM`.
* `LOAD_PAIR = _pair_from_gamma(G_LOAD, Z0)` (`:168`).
* Where an arm needs an impedance it forms it **once**, in the expectation, from the declared
  `gamma` (`Z0*(1 + G_LOAD)/(1 - G_LOAD)`, a16) - a different expression from the one the
  reduction inverts.

### 2.3 The demonstration - and the whole argument is one pair of numbers

Patch the constant production reads, `c1.Z0_SECTION_OHM`, by 1 % (`48.0237405` -> `48.503977905`)
and do **not** rebuild the pair (a16, MODEL-SYNTHETIC input, ALGEBRA expectation):

* the recovered Gamma moves `4.914961957791814e-03` = `4914.96` bars of the `1e-6` floor, the
  impedance the test forms from it moves `0.799` ohm, and the verdict is
  **FAIL-DISAGREEMENT**, not eligible;
* the OLD fixture on the SAME mutation moves `1.7e-16` (measured `1.665e-16`).

That pair is the argument: the old test was blind to a 1 % error in a constant it shared with
the code it was testing. a17 closes the other half - a sign flip in the current wave returns
`Gamma = 0` where the standard is `0.35`, a drift of the whole standard.

## 3. The C7 defect, and what a test can and cannot do about it

### 3.1 Two guards, not one (CODE, `emfit/terminated_source.py`)

`_consume_source` (def `:444`, returns `:478-485`) makes four ordered refusals. The
**magnitude** guard is `:454-456` (`_blank`/`_finite` on `magnitude_measured`). The **bar**
guard is `:464-467`:

`if not _finite(magnitude_bar) or float(magnitude_bar) <= 0.0:` -> `SOURCE_HAS_NO_UNCERTAINTY`

Any finite positive float passes; nothing else does. A first reading that treats `:464-467` as
the magnitude rule is wrong - it is the uncertainty's rule, and it is the whole of C7's door for
the number C7 is finally judged against.

### 3.2 The bar the fixture carries is the algebra floor (CODE)

`FLOOR = 1e-6` (`tests/test_c7_c8_source_reflection.py:76`) is the resolution of a noiseless
closed-form algebra. `benign_set` (`:172`) defaults `magnitude_bar` to it, so
`C7_SOURCE = benign_set()[1]` (`:783`) carries `magnitude_bar == 1e-06` on every C7 arm, with its
own state `PASS-AGREEMENT` and eligible - measured, §5. Meanwhile
`emfit/source_reflection.py:287-294` declares `FLOOR_IS_NOT_A_BAR` ("`1e-6` is the resolution
floor of the algebra on a noiseless closed-form record, NOT an instrument bar"): a string no code
compares against anything. The tree asserts with one hand and admits with the other. A bar of
`1e-6` against a 48-ohm section says "known to numerical exactness", which is exactly the input
C7 exists to refuse.

### 3.3 What a test can do - and the arm that does it (CODE, this turn)

Production alone can refuse that input, so `test_c7_a11_floor_bar` does the three other things a
test can: present it, pin the boundary, and state the missing rule loudly.

1. **The number.** `C7_SOURCE.magnitude_bar == 1e-6 == FLOOR`; graded with the floor quoted as
   the claim's own bar, the item carries shift `9.742394384796536e-03` = `9742.39` bars and the
   grade **FAIL-DISAGREEMENT**, not eligible - read off the object, not typed in. The same shift
   passes at the `0.05` the arms declare: only the number it was judged against differs.
2. **The boundary.** `0.0`, `-1e-6`, NaN and `inf` are each refused through
   `SOURCE_HAS_NO_UNCERTAINTY`, and `1e-6` is **admitted**. Both halves are asserted; the
   admission's message says in one sentence that the admission is the defect, so a green arm is
   never read as endorsement.
3. **The missing rule, as a STRICT xfail.** `test_c7_a11_floor_bar_must_refuse_the_floor` is
   `pytest.mark.xfail(strict=True)`: a bar at or below the floor must be refused, the reason
   naming the amendment and citing `emfit/source_reflection.py:287-294`. It is deliberately a
   separate test - were blocks 1, 2 and 4 inside the xfail body, a real regression in the door
   would report as an expected failure. When the amendment lands the body passes, strict xfail
   turns the XPASS into a **FAILURE**, and the next reader is told to come back and convert it.
4. **The mutation.** The door is read as text (`inspect.getsource` of `_consume_source`,
   whitespace normalised): the comparison at `:465`, its `raise SourceNotMeasured(`, a single
   `<= 0.0` and a single `SOURCE_HAS_NO_UNCERTAINTY` in the function, plus the stored
   `"magnitude_bar": float(magnitude_bar)` - so `:478-481` (storage) is pinned as distinct from
   `:464-467` (the rule), and an edit to the door breaks the arm instead of slipping by.

### 3.4 The amendment this report does NOT make (CODE decision, left open)

The rule C7 needs is a classification: a `magnitude_bar` at or below the algebra floor is **no**
uncertainty and must be refused where the other three classifications live, at `:464-467`. It is
not made here, and the reason is not diffidence: it invalidates the bar of all ten existing C7
arms, which consume `C7_SOURCE` and its `1e-6`, and it changes what a grade means for the gate.
That is a reviewer's decision, not a test edit - so the test file states the rule and the
production file keeps the defect.

## 4. What did not change, and the residuals

### 4.1 Two float bounds that moved with the fixture (MODEL-SYNTHETIC)

* a2: `offset.delta_magnitude` bound `2e-16` -> `4.5e-16`, measured `2.220446e-16` (one ulp).
* a12: analytic-pair `abs(gamma - gz(z))` bound `1.2e-16` -> `2.3e-16`, measured `1.570e-16`
  (worst of the three cases, at `z = 312.8j`).

Neither is a weaker claim: the arms claim "inside the `1e-6` floor" and "at the float floor", and
both bounds are quoted at the ulp of the quantity measured, with every measured value under
`2` ulp. The pair is now superposed rather than built from an impedance, which moves the last bit
and nothing else.

### 4.2 The residual that is NOT closed (CODE)

a12's real-signal arms (`realpair`, `:144`) and a13 still build a pair from an impedance and
compare against `gz(z)`, so those envelope-bias comparisons still share the Moebius map with the
reduction: an error common to both would cancel there, and the biases they assert
(`5.078418e-03` and the rest) are properties of the envelope measured through that shared map.
The C8 repair does not touch this. It is reported as open, not as repaired.

### 4.3 One sentence on the governing report's anchor (CODE, read-only)

`docs/analysis/v7_assignment_report.md:755` cites `terminated_source.py:478-481` for the C7 bar
defect, which is where the admitted bar is **stored** and not where it is **admitted** - the rule
is `:464-467` - and the report's own appended erratum at `:1259-1264` already corrects the anchor
and leaves the finding unchanged, so the citation is recorded here as corrected in place and the
governing report is not edited.

## 5. Provenance and reproduction

In-container, Python `3.12.15`, pytest `9.2.0`, workspace `/workspace`, no solver and no
`emfit.studies` import in any arm:

```
python -m pytest tests/test_c7_c8_source_reflection.py -p no:cacheprovider --tb=no -q -o addopts=
```
`28 passed, 1 xfailed, 2 warnings in 1.16-1.27 s`, exit `0`, run twice with identical results.
C8 arms alone (`-k test_a`): `17 passed, 12 deselected`, exit `0`. Collected: `29 tests`.

Counts: C8 arms `15` -> `17`; whole file `25` -> `27` in the C8 turn and `28 passed + 1 xfailed`
(`29` items) after this one; C7 arms `10` -> `11`, plus the strict xfail.

File: `tests/test_c7_c8_source_reflection.py`, `1496` lines, sha256
`a1d5fa9cb92a34b6e62476a169595844823a2e922acf9b0c869de073d0fb089b`. Untouched, and verified
clean against `HEAD`: `emfit/terminated_source.py` (`ba8b10e0…238d4c1`),
`emfit/source_reflection.py` (`5f5efc20…dca092e6`).

Labels in this document: CODE, ALGEBRA, MODEL-SYNTHETIC; **MEASURED is absent** - no value here
came from the apparatus, and none is proposed as if it had.

Nothing in this report passes, or contributes to passing, any gate.
