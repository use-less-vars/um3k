# Rule 26 evidence: the phase lever, the operand, and why no instance ordinal is claimed

| Field | Value |
| --- | --- |
| Recorded by | The agent, reading the tree at `04896f1` |
| Date | 2026-12-11 |
| Governs | `docs/kb/CORE/00_invariants.md`:34 — the rule the code calls Rule 26 |
| Authority | Every claim below is a `path:line` read from the tree, or a fact of `git log` / `git ls-tree`. Nothing here is reconstructed from a summary. Where the record does not settle a question, this file says so and does not fill the gap with a number. |
| Filed because | The rule's defining line names two commits and no instance count. This is the evidence block for those two commits, and it states which of the rule's own claims the commit record cannot support. |

## 1. Which line the rule is

`docs/kb/CORE/00_invariants.md` writes its rules as bare ordinals — the `1` through `16`, then `24`, then `26` that open their lines — never as the string `Rule NN`. Rule 26 is line 34 of that file, its last line, quoted here in full so that the rest of this document is checkable against it:

> 26 A hard-coded literal that restates a quantity the system derives is not an independent computation; a restatement that silently stops describing what it restates is worse than no test, because it stays green while the truth moves. Tie it to the owner -- the driver's own parser, kwargs or artefact -- and when literal and derivation DISAGREE, treat that as evidence, not a typo: read the number off the artefact that owns it, never reconcile the two by hand. The phase lever was a constant until the geometry was asked for it; the gap was ulps, and the fingerprint has no tolerance for ulps. (dcc8689, e508f6e)

The string `Rule 26` occurs twice across `emfit/`, `tests/`, `tools/`, `experiments/` and `docs/` — both in `tests/test_frozen_beta.py`, at `:1235` (section header 15, "Rule 26, turned on this file") and `:1274` ("the fix is `RUN_INPUTS` or the run's defaults -- never this assertion (Rule 26)") — and nowhere in `docs/`. The rule is named by its readers and defined by an ordinal, so a search for its name finds code and not the rule.

## 2. The quantity it is about

The graded phase lever, in degrees per (rad/m), is the one-way distance from the station centroid to the load column, doubled:

    degrees(1) * 2.0 * (x_load - x_c)

- The pre-registration's generator derives it from its own operands: `tools/host/microstrip_load_prereg_numbers.py`:529 reads `LEVER_FIT_TO_LOAD = X_LOAD - X_C` with the trailing comment `# 6.8 mm  -- the graded lever`, and `:1025` reads `DEG_PER_RAD_PER_M = math.degrees(1.0) * 2.0 * LEVER_FIT_TO_LOAD`.
- The frozen-beta loader recomputes it from the artefact's stored geometry instead of reading any constant: `emfit/frozen_beta.py`:654-681, the read-only property `phase_deg_per_m_per_rad_per_m`, whose body at `:681` is `return math.degrees(1.0) * 2.0 * (x_load_m - x_centroid_m)`. A missing geometry key is a `FrozenBetaError` that names the absent key (`:672-680`), never a `KeyError`.
- For the published geometry the figure is `0.7792226013779199`, pinned bit-for-bit at `tests/test_frozen_beta.py`:561, `:575`, `:576` and `:602`.

Two different literals were available to stand in for that derivation, and the rule covers both.

**(a) The one-way lever where the doubled lever belongs — a stray factor of two.** The tree's testimony that this happened is the test file itself: the section header at `tests/test_frozen_beta.py`:499-501 states that these tests pin "the absence of a hard-coded 6.8 mm / 13.6 mm lever", and `:593-598` pins the factor bit-for-bit "so that any future move of the lever -- including a stray factor of two, which is exactly how this constant was wrong once -- fails here instead of silently rescaling every phase tolerance".

**(b) The doubled 13.6 mm lever written as the rounded decimal `0.0136` where the generator's own one-way `LEVER_FIT_TO_LOAD` is `0.006800000000000002` and doubling it gives `0.013600000000000004`.** This one is 3 ulp and the whole gap is the operand, not the function and not the order of multiplication: `X_LOAD = 55 * (1.6e-3 / 4)` has `repr` `0.022000000000000002`, exactly one ulp above `22.0e-3` (asserted at `:548-550`); `math.degrees(0.0136)` is `0.7792226013779195`, and its distance from the published figure is asserted to be exactly `3.0 * ULP` at `:617`. `math.degrees(2.0 * (X_LOAD - X_C))` lands on the same double as the published lever (`:623`), and both differ from `math.degrees(0.0136)` (`:624`) — so the 3 ulp are the operand's, which is why reading the number off the owner is the only repair the rule allows.

**No identifier for literal (a) survives at `04896f1`.** A search of `emfit/`, `tests/`, `tools/`, `experiments/` and `docs/` for `_ONE_WAY_M` returns zero hits, and for `ONE_WAY` zero hits; `one_way` appears only as four dict-key and format-string occurrences in the generator (`:1099`, `:1100`, `:1665`, `:1668`), where it labels a value the generator derives. The literal is therefore described by the tests and named by nothing: this file can say precisely *what* was hard-coded and by *what factor* it was wrong, and cannot name it, because the tree no longer contains it.

## 3. What the two commits actually changed

`dcc8689` — "frozen-beta: derive the phase lever from the artefact geometry, not a constant", 2026-12-10 22:19:49 UTC — touches 2 files, **1335 insertions and 0 deletions**: `emfit/frozen_beta.py` and `tests/test_frozen_beta.py`. **Both files are absent at `dcc8689^`**: `git ls-tree dcc8689^ emfit/` lists 57 entries and no `frozen_beta.py`, and `git ls-tree dcc8689^ tests/test_frozen_beta.py` returns nothing at all. So `dcc8689` is the commit in which the loader and its lever first exist, and it creates both of them already deriving the lever from geometry.

**The consequence, stated plainly: no commit in this history deletes a lever literal.** The change the commit subject names is not a diff that removed a constant; it is the introduction of code that derives. The transition from "a constant" to "the geometry" happened in the working session that produced the module, and the commit record does not contain it. The rule's clause *"The phase lever was a constant until the geometry was asked for it"* is therefore **not evidenced by any diff in this tree**. What the tree does evidence is that the constant existed and was wrong by a factor of two (the test's own words at `:593-598`) and that no trace of it survives (the searches in §2). This file records that gap rather than closing it with a reconstruction.

`e508f6e` — "frozen_beta: the run asserts the freeze was taken on ITS geometry", 2026-12-10 23:35:32 UTC — touches 3 files, 568 insertions and 4 deletions: `emfit/frozen_beta.py`, `evidence/termination/run_build_A.py` and `tests/test_frozen_beta.py`. This is the rule's second half, *tie it to the owner*: the run now hands the loader its own geometry instead of calling it bare. Its evidence is `tests/test_frozen_beta.py`:1234-1240 and `:1264-1290` — `RUN_INPUTS`'s restatement of Run A's inputs is compared against the driver speaking for itself, by importing `evidence/termination/run_build_A.py` by path (`:1245-1261`) and reading its own `build_parser()`, `build_kwargs` and `frozen_geometry_inputs` (`:1285-1290`), with the repair rule written out at `:1272-1274`: "If the two disagree, the restatement has gone stale and the fix is `RUN_INPUTS` or the run's defaults -- never this assertion (Rule 26)."

**Scope limit.** This record does not claim what `tools/host/microstrip_load_prereg_numbers.py` looked like when it was added in `6fd37f3`. It claims what is checkable at `04896f1` and in the two commits the rule names.

## 4. What now prevents it

- **The lever is a property of the freeze, not a knob.** `emfit/frozen_beta.py`:654-681 defines it as a `@property` with no setter, and a frozen instance refuses assignment: `tests/test_frozen_beta.py`:586-587 raises `FrozenInstanceError` on `frozen.phase_deg_per_m_per_rad_per_m = 1.0`.
- **Both lever points are moved in turn** (`:627-649`): a freeze on `x_load_m = 23.0e-3` and a freeze on `x_centroid_m = 0.016` each carry *their own* lever, so neither a module-level 6.8 mm / 13.6 mm constant nor a factor-of-two slip can pass (`:630-632`).
- **The factor of two is asserted in both directions** (`:652-665`): the product must equal `degrees(1) * 2.0 * (x_load - x_c) * U` and must not equal the twice-too-large lever's product.
- **The fingerprint has no tolerance for ulps**, which is the rule's last clause made mechanical. One ulp in `x_load_m` — the rounded decimal `22.0e-3` in place of `55 * (1.6e-3 / 4)` — moves the fingerprint, and moves it by exactly that one key (`:1227-1231`). The loader refuses such an artefact and names both digests (`:810-830`) while still accepting the right geometry on the same artefact, so a loader that simply refuses everything cannot pass (`:820-822`).
- **The arithmetic is pinned, not approximated**: `repr` equality on the published figure in three places (`:561`, `:575`, `:602`), and the 3-ulp statement asserted as exactly `3.0 * ULP` (`:617`).

## 5. What this file does not show

- **There is no committed freeze artefact.** `docs/prereg/frozen_beta_engine.json` is the path the test module's own docstring says the freeze lives at (`tests/test_frozen_beta.py`:5, and `:12-13` anticipates its absence), and no file of that name exists anywhere in the tree. Every artefact in that module is created under `tmp_path` (`:527`, `:794`). So the lever is read off *whatever* artefact the loader is given, and no line in this file shows a real run's lever.
- **The pre-commit history of the constant is not recoverable from the tree**, for the reason given in §3.
- **No instance count**, for the reason given in §6.

## 6. Why no instance ordinal is claimed

The rule's line names two commits and no count, and no enumeration of Rule 26 instances exists: the string `Rule 26` appears twice, both in `tests/test_frozen_beta.py`, and the definition carries a bare `26` with no list beside it.

This section is here because a count was asked for. During this campaign the agent relayed a list of "prior three instances" to the theory engineer, and the request came back as "the fourth documented instance". That list was not Rule 26's — it belonged to a different rule in the same invariant register — and the agent had already corrected that misattribution elsewhere in the campaign before the question was framed. So the honest answer is that **the tree does not carry the ordinal, and an ordinal supplied to satisfy the question would be exactly the failure the rule describes**: a restatement that stops describing what it restates while staying green.

Building the enumeration is a separate act: one line per rule, in the register, naming each instance and its commit. It does not exist. Until it does, Rule 26 cites the two commits and this file is the evidence for them.
