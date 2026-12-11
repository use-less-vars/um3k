
## Step 1+2 - one author for "which families are drawn" (2026-02-19)

STEP 2 edits in `server/poc_app.py` (old line -> new line), all verified by
`assert src.count(old) == 1` and `py_compile` after the write:

| # | final line | old | new |
|---|-----------|-----|-----|
| E1 | 15385-15388 | `    state.mode = "ycut"` | same + 3 comment lines + `    state.show_other_family = False` |
| E2 | 15795-15808 | (inserted before `def _swap_scalar_bar`) | `def _visible_families(mode: str) -> frozenset:` - derives the other family, reads `state.show_other_family`, returns `frozenset((mode, other))` / `frozenset((mode,))` |
| E3 | 16061 | `        actor.visibility = state.mode == "xcut"` (`_draw_mode_picture`) | `        actor.visibility = "xcut" in _visible_families(state.mode)` |
| E4 | 16128 | `            actor.visibility = state.mode == "xcut"` (`_draw_mode_quiver`) | `            actor.visibility = "xcut" in _visible_families(state.mode)` |
| E5 | 16483 | `            visible = entry["family"] == mode` (S07 sheet loop) | `            visible = entry["family"] in _visible_families(mode)` |
| E6 | 16531 | `                    mode_entry.get("family") == mode` (S08) | `... in _visible_families(mode)` |
| E7 | 16547 | `                    and quiver_entry.get("family") == mode` (S09) | `... in _visible_families(mode)` |
| E8 | 15836 | `                    if item["family"] == mode` (`_swap_scalar_bar` sheet pick) | `... in _visible_families(mode)` |

E8 was NOT in the planned site list: STEP 1(b) asks for ZERO occurrences of
`["family"] == mode` in the file, and `_swap_scalar_bar`'s mapper pick was the
second one. With `state.show_other_family` False it is a strict no-op; once the
flag is flipped (step 4) the pick becomes first-match across both families and
must be revisited together with the plane bar.

Unchanged on purpose: the coercion `mode = "xcut" if mode == "xcut" else "ycut"`
(now 16439) and the single write `state.mode = mode` (now 16461, inside `_show`).

STEP 1: `tests/test_vis_single_family.py` (new, source-level, never imports
poc_app): (a) one `_visible_families` reading the flag + the `False` default,
(b) no `["family"] == mode` / `get("family") == mode` anywhere, `state.mode = mode`
once and inside `_show`, coercion intact, (c) the six write sites ask membership
and live in their functions, (d) three field pictures with explicit `clim`
(dump builders share `(vmin, vmax)`, mode picture keeps its own), (e) one
`show_scalar_bar=(family == "ycut")`.

Teeth proof (scratch copy only, `probes/p2_scratch/`, removed afterwards):
`if state.show_other_family:` -> `if False:` => 1 failed, 4 passed;
`entry["family"] in _visible_families(mode)` -> `entry["family"] == mode` =>
2 failed, 3 passed. Pristine scratch copy: 5 passed.

Suites: test_vis_single_family 5 passed, test_vis_extent_and_markers 9 passed,
test_global_clim 3 passed, test_local_view_spike 17 passed.

## Step 3 - the sheet loop paints each sheet's OWN family's frame (2026-02-19)

`_show`'s loop over `sheets.items()` used to resolve the frame index once, above
the loop, from the PRIMARY family: a sheet of the second family was then painted
from the primary's position. The loop now resolves `sheet_index` per sheet -
`timeline.layer_index(<that sheet's family>)` - and every frame pick
(`min(sheet_index, ...)`, two of them: the scalars uploaded and the number the
profile row reports) clamps the SAME per-sheet index. `plane_index` no longer
appears inside the loop; it stays the primary's frame for the sim-time label and
the |E| layer. The two `continue`s are the only two reasons a sheet may be
skipped (family not on screen; dump holds no frame), each the whole body of a
named guard.

New pins in `tests/test_vis_single_family.py`, all source-level (the module needs
a GL context and cannot be imported here), the loop sliced out of `_show` by AST
(`_sheet_loop_code`): (f) the per-sheet family is read and `timeline.layer_index(`
is asked, with no private `["family"] == mode`; (g) no `plane_index` in the loop
and exactly two `min(sheet_index,` picks; (h) exactly two `continue`s, guarded by
`if not visible:` and `if array.shape[0] == 0:`.

## Step 4 - the camera is framed for a SET of families (2026-02-19)

The reframe latch was a boolean: "the camera was framed for *something*". Switch
the second plane on and the first plane's framing quietly stays, half the field
outside the picture. `handles["camera_framed_for"]` now records the family SET of
the sheets actually ON this page - the same set the extents are unioned over - so
a page holding no sheet frames the empty set and is never re-framed by a flag it
does not draw. Three writes own it (bare board's empty set, successful reframe,
solve's reset), one read (the guard), and the guard still re-frames on
`mode_changed`, the one case a stale latch cannot cover.

Pins (i): no `handles["camera_framed"]` left, three writes / one read, the guard
mentions `mode_changed` and the latched set, and `framed_for` is derived from
`_visible_families(` over `sheets`.

## Step 5 - the plane legend describes the primary family, honestly (2026-02-19)

`_swap_scalar_bar` took the FIRST sheet whose family was VISIBLE. With the second
plane switched on that is not a decision at all - dict order decides it - so the
legend could describe a plane picked by insertion order. It now takes the PRIMARY
family's sheet (`item["family"] == mode`) with an explicit loop, not `next(...)`.
WHY that is right and not merely tidier: all three sheets carry the same field
over the same fixed `(vmin, vmax)`, so the numbers on the bar are identical
whichever sheet it reads from - the only thing the view varies is WHICH PLANE is
drawn, and that IS `mode`. The x-cut family owns two sheets (near, far) with
identical numbers; the first in `sheets` order wins deterministically, so the bar
does not flip mapper as the sliders move.

The latch is the SET, not the mode: `handles["bar_for"]` is written AFTER the bar
is standing (a rebuild that raises records nothing, so the next tick tries
again), and the no-sheet branch records the set too - "no bar is correct for
these families" is a settled answer, not a failure, and recording it stops a
rebuild every frame. The `_show` guard became
`if mode_changed or handles.get("bar_for") != bar_for:` for the same reason the
camera latch did: hiding the second family changes what is drawn WITHOUT changing
`mode`. The solve/page-swap call site (`_swap_scalar_bar(mode or state.mode)`) is
untouched - it stays unconditional, the function latches the set itself.

TITLE NOT CHANGED, deliberately: the bar's title is `PLANE_BAR_TITLE =
"Ez (Linear)"` via `plane_bar_args()`, and that string names no family, so it does
not become a lie when the plane changes. The only thing that was ever wrong was
WHICH actor the bar read from. Both bars are kept apart by title (the volume's is
a different key), so `scalar_bar_title` still pins the plane bar by name.

Pins (j)(k), source-level: `_swap_scalar_bar` has no `next(`, picks
`item["family"] == mode`, writes `handles["bar_for"]` exactly twice, and NOT in
the failing `except` branch; `_swap_scalar_bar(mode)` is called once, inside
`_show`, under a guard that names both `bar_for` and `mode_changed`; the boot
sheets still let exactly one family build the plane bar
(`show_scalar_bar=(family == "ycut")`). Step 2's sweep in (b) now reports only
family-vs-`mode` comparisons OUTSIDE `_swap_scalar_bar`, because that one asks
"which family is primary", not "is this family drawn?" - the visibility question
still has one author.

Teeth proof (scratch copy only, `probes/p5_scratch/`, removed afterwards), each
mutation in `server/poc_app.py` of the COPY:
* restore `entry = next((item for item in sheets.values() if item["family"] in
  _visible_families(mode)), None)` => 2 failed, 9 passed:
  `test_the_plane_legend_is_the_primary_family_s_own` ("the bar is still the FIRST
  sheet whose family is visible...") and
  `test_every_family_visibility_write_asks_the_helper` ("'_visible_families('
  appears 10 time(s)");
* restore the guard to `if mode_changed:` alone (and drop `bar_for`) => 2 failed,
  9 passed: `test_the_plane_legend_is_rebuilt_when_the_family_set_changes` ("the
  rebuild guard names nothing about the family SET...") and the same total pin
  ("appears 8 time(s)").
Pristine scratch copy: 11 passed.

Suites (after the step-5 edit): test_vis_single_family 11 passed,
test_poc_bare_board 7 passed, test_vis_extent_and_markers 9 passed,
test_global_clim 3 passed, test_local_view_spike 17 passed, test_step_time 54
passed. `python3 -m py_compile server/poc_app.py` clean.

## Step 6a - the sentence and the title describe every family on screen (2026-02-19)

The mode sentence had one author for its TEXT and two for its SHAPE. `_show`
picked between `_ycut_mode_label_text` and `_xcut_mode_label_text` with
`if mode == "ycut": ... else: ...`, so putting the second family into the
sentence meant editing an if/else inside a draw routine. `_mode_label_text(info,
mode, visible)` is now the ONE builder of that sentence: it joins
`[mode] + sorted(others)` - the primary family first, the rest in a fixed order
so the sentence does not reshuffle between frames - through a builders dict keyed
by family (`{"ycut": ..., "xcut": ...}`), each builder in its own `try/except`
that prints `"{family} sheet sentence skipped"` to stderr. A family that cannot
describe itself loses its CLAUSE, not the sentence: the sentence is a readout,
and a readout that vanishes is worse than one missing half. `_show` is the ONLY
writer, and it writes exactly
`state.mode_label = _mode_label_text(info, mode, _visible_families(mode))`; the
old ternary assignment is gone, so "which families does the sentence describe?"
is asked in one place and answered by the same helper the draw asks.

The picture title had the same defect with a worse symptom: `_sync_picture_title`
took no argument and knew only `state.mode`, so a page showing two sheets was
titled after one of them. It now takes the visible family SET as a REQUIRED
parameter - no default, because a caller that has not asked `_visible_families`
must not quietly get the old single-family title - and has three branches: no
picture yet -> the animation title; `len(visible) > 1` -> animation title + `" + "`
+ mode title; otherwise -> the mode title alone. Three call sites, all
`_sync_picture_title(_visible_families(...))`: `_clear_mode_picture`,
`_draw_mode_picture` and `_show`. The body is wrapped in `try/except` -> stderr
`"picture title kept"`: a title is decoration, and a decoration must never be the
reason a redraw dies.

Pins, source-level: `test_the_mode_sentence_is_written_in_one_place` counts the
`_mode_label_text` calls (0 is a failure with its own message - "it is the ONE
builder of the sentence, called by the one writer above") and requires that one
call to hand over a family set; `test_the_title_is_told_the_family_set` requires
the branch on `len(...) > 1`, the absence of a default for the set, and - in
`_show` - a call that passes `_visible_families(` rather than a mode.

Teeth proof (scratch copy only, `probes/p6_scratch/`, removed afterwards), one
mutation at a time in `server/poc_app.py` of the COPY, `py_compile`'d before the
run so no syntax error could masquerade as a red test:
* restore the old ternary label assignment in `_show` (build the sentence from
  `_ycut_mode_label_text` / `_xcut_mode_label_text`) => 17 passed, 2 failed:
  `test_the_mode_sentence_is_written_in_one_place` ("_mode_label_text is called 0
  time(s), expected once: it is the ONE builder of the sentence, called by the one
  writer above.") plus `test_every_family_visibility_write_asks_the_helper`
  ("'_visible_families(' appears 12 time(s) in code");
* `_sync_picture_title(_visible_families(mode))` ->
  `_sync_picture_title(frozenset({state.mode}))` at the `_show` call site =>
  17 passed, 2 failed: `test_the_title_is_told_the_family_set` ("the call at line
  16741 does not pass a family set:") plus the same counting pin (12 vs 13).

Documented side effect, worth knowing before reading a 6a failure as two bugs: the
counting pin reddens for ANY removed `_visible_families(` call, so a 6a mutation is
always 2 red tests, never 1 - and the second red is the total pin, not a second
claim about the sentence or the title.

## Step 6b - the reader gets the switch, and the switch repaints (2026-02-19)

The flag existed, the helper honoured it, and NOTHING in the page could move it:
`show_other_family` was written once at boot and by nobody else, so the second
family was unreachable. `_emit_vector_toggle` now emits a second box,
`v_model=("show_other_family", False)` labelled "Show Other Plane", immediately
after the "Show Vector Field" box - and BEFORE
`if not _plane_toggles_available(): return`, which is the one thing about this
placement that will look like a mistake to the next reader. That guard asks
whether a page can HIDE one of the two X-MARKERS (it holds iff `cut_redraw` is
bound, or the page carries an |E| volume layer). A family is not a marker: gating
this box on the guard would withhold the second SHEET on exactly the pages that
can draw it, which is the regression
`test_the_other_family_box_is_emitted_before_the_marker_guard` names. The label is
STATIC on purpose: `_emit_vector_toggle` runs ONCE at layout build (registered on
`ctx`, called from `um3k_panels`), so a label computed from `state.mode` at emit
time is baked at boot and goes stale on the first Mode-picker change - a control
that lies about the picture is worse than one that says what it does not show.
Whether the box should be re-emitted on `state.change("mode")` is an OPEN
question, recorded here as open.

The handler is `@state.change("show_other_family")` -> `_on_show_other_family`,
sitting beside `_on_show_load_plane` / `_on_show_port_plane`, and its body is
`_show(state.frame, state.mode, "family")` inside `try/except` -> stderr
"other family toggle skipped". It does NOT call `plotter.render()`, and that is
structural rather than an omission: `_show` ends in `_tick_render_and_push`, and
WHICH sheets are drawn is decided INSIDE the draw by `_visible_families`, together
with the camera bounds that must hold every visible sheet and the family the
colour bar describes - none of which a re-cut re-enters. `_on_show_quiver` needs a
render of its own only because it manipulates actors directly and never enters
`_show`; adding one here would be a SECOND draw per toggle.

The binding idiom is `v_model=("name", default)` - a tuple trame turns into a
state name - and the redraw hangs off `@state.change`, not off a v_model callback,
so the box only WRITES the flag and every writer of the flag takes one path. That
is worth recording because the plan for this step said `@ctrl.set`: the file's
real idiom for these three toggles is `@state.change`, and the code follows the
file.

Pins, source-level:
`test_the_other_family_box_is_emitted_before_the_marker_guard` requires the flag to
be bound exactly once, the label to be present in the CODE text, and the index of
the binding to precede the index of the guard STATEMENT over PROSE-STRIPPED code -
a comment beside the box names the guard in prose, which is why the compare cannot
be over raw source. `test_the_other_family_switch_repaints_the_scene` requires
exactly one `@state.change("show_other_family")` - counted by an AST decorator
census, because `_prose_free_source` strips the string literal that identifies it -
whose body reaches `_show(`.

Teeth proof (scratch copy only, `probes/p6_scratch/`, removed afterwards), same
rule as 6a - `py_compile` first, restored from a `.bak` between runs:
* delete the whole `_on_show_other_family` handler (comment, decorator, def,
  docstring, try/except) => 18 passed, 1 failed:
  `test_the_other_family_switch_repaints_the_scene` ("poc_app.py registers 0
  @state.change('show_other_family'): the box writes the flag and nothing else
  does, so exactly one handler may answer it - zero is a control that does
  nothing, and two would race for the same redraw.") - an AssertionError on the
  handler census, NOT an import or collection error;
* move the 19-line box block down behind `if not _plane_toggles_available():
  return` => 18 passed, 1 failed:
  `test_the_other_family_box_is_emitted_before_the_marker_guard`, failing ONLY on
  the index compare (`assert 796 < 685`), with the "exactly once" and label
  assertions still passing - the pin discriminates ORDERING, not presence.

All four mutations (6a x2, 6b x2) produced a failure; none was silent. Every run
started from a pristine copy measuring 19 passed, the scratch tree was deleted
afterwards, and the real tree was re-verified from `/workspace`: test_vis_single_family
19 passed, test_vis_extent_and_markers 9 passed.

## Status after step 6 - P2 COMPLETE, and what is still owed (2026-02-19)

P2's claim is closed: one author for "which families are drawn", every write site
asking it, per-sheet painting, a camera framed for the SET, a legend that names its
own family, a sentence and a title that describe what is on screen, and a control
that reaches the draw - each with a pin that was shown to fail when the property
was removed. THREE things are owed and are recorded as owed, not as work done:

* A REAL SCREEN. Nothing here was rendered or read back: this container has no GL
  context and no display, so every pin above is source-level (AST / text) and the
  suites never import `poc_app`. The host must confirm the second sheet, its
  camera framing, the sentence and the title on a live page.
* A dB / log colour option: `20log10(|Ez| / ceiling)` with a -40 dB floor,
  magnitude-only because `Ez` is signed and the bar bottoms at 0. Approved in
  principle, NOT started. It touches `clim`, the dump builders' shared `(vmin,
  vmax)` and the bar title, so it is its own step.
* The "two planes in a cross" oblique camera is undecided - the extents union
  answers where the camera must LOOK for a set of families, not whether the view
  should turn.
