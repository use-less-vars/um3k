# 01 — Architecture

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** This file answers "what is this code, in what layers, and how
does a mesh become a number on a screen". It names the module for every solver
stage, marks which are implemented and which exist only as a shape, describes the
one dict (`page`) the whole application is built around, and ranks the seams that
will cost a changer most. Physics numbers live in `02_PHYSICS_ROADMAP.md`; defect
narratives in `03_KNOWN_BUGS.md`.

---

## 1. What this project actually is

Two artefacts sit in this tree and they are not the same kind of thing.

One is **a solver**: `emfit`/UM3K ("Ultra Maxwell 3000"), an electromagnetic field
solver written in Python with an optional C++ kernel, a browser front end, and a
study layer. It computes fields. Its correctness is a physics question, answered
in `02_PHYSICS_ROADMAP.md`.

The other is **a governance apparatus** that builds the solver: a defect register,
a dispatch log, an evidence ledger, a decision queue, a self-verifying knowledge
base with a byte-budget gate, and per-generation handoffs. It computes nothing. It
decides what may be claimed about what the solver computed. That apparatus is
described in `05_GOVERNANCE.md`; this file is about the code only, and mentions the
apparatus once so that a reader does not mistake one artefact for the other.

## 2. The layers

| Layer | Where | Size (measured 2026-12-12) | Job |
|---|---|---|---|
| Solver library | `emfit/` | 57 modules, 1,943,835 B | mesh, operators, materials, stepping, ports, studies. Pure computation; no UI. |
| Bridge | `emfit/raster.py`, `emfit/copper.py`, `emfit/board.py` | 24,088 / — / 34,587 B | a `board` as a solver spec. Only place geometry meets physics. |
| Application | `server/` | 7 modules, 1,161,110 B | dumps -> `page` dict -> widgets |
| Study drivers | `evidence/termination/run_build_A.py` | 296,505 B | run a study, write the `dump` the app reads |

`server/` is **not** a package: there is no `__init__.py`. `poc_app.py`
(:83-96) tries the bare sibling imports and falls back to relative form on
`ModuleNotFoundError`, re-raising if the missing name is not one of its own four.
Both invocation styles therefore work — that try/except is load-bearing.

`emfit/studies.py` and `server/poc_app.py` are 39 % of the Python in the tree.

## 3. The pipeline, end to end, by module

A reader with no repo access should be able to follow one number from a board to a
label. This is that path, in order.

**1. Geometry** — `emfit/kicad.py` parses a `.kicad_pcb` into `class Board`
(:534): plain data (stackup, nets, tracks, vias, zones). Millimetres.

**2. Mesh** — `emfit/raster.py:build_grid` (:330) and `emfit/grid.py:class Grid`
(:33). A mesh here is only three vectors of node coordinates; a frozen dataclass.
Cell widths are `np.diff`. Non-uniform and graded meshes are allowed.

**3. Topology** — `emfit/operators.py:class CellComplex` (:42). Derived from the
grid, it builds the incidence matrices `G` (gradient), `C` (curl) and `S`
(divergence). Their entries are only -1/0/+1 and they contain no length at all, so
`C@G == 0` and `S@C == 0` hold exactly and refinement cannot break them. This is
the "metric-free" part.

**4. Metric** — `emfit/materials.py:material_matrices` (:241) returns two 1-D
arrays: `m_eps` (length = number of edges) and `m_mu` (length = number of faces).
These are the **Hodge star** matrices — every edge length, face area and dual area
lives here, and nowhere else. Numpy-diagonal, so there is nothing to invert.

**5. Assembled system** — `emfit/maxwell.py:class FITSystem` (:30) exists, holds
grid + complex + operators + material matrices + boundary mask, and **nothing in
the tree constructs it**: a whole-tree grep for `FITSystem(` finds only its own
`__repr__` (`maxwell.py:102`) and one docstring mention (`evolve.py:819`). This
stage is **only a shape**. Each study assembles by hand instead — `cc =
CellComplex(grid)`, then `m_eps, m_mu = material_matrices(grid, cc)`, then
`FITStepper(cc, m_eps, m_mu, dt=dt, pec=cc.pec_edge_mask())` (`studies.py:488-489`,
`:511`). That hand-assembly is where PEC and PML can disagree (see §7).

**6a. Time domain** — `emfit/evolve.py:class FITStepper` (:438) leapfrogs the two
discrete Maxwell equations `C e = -d/dt(M_mu h)` and `C^T h = d/dt(M_eps e) + j`.
The step size comes from `cfl_dt` (`evolve.py:74`),
`safety / (c * sqrt(1/dx^2 + 1/dy^2 + 1/dz^2))`, and it uses the *minimum* width
per axis — which is why grading a mesh does not destabilise it.

**6b. Frequency domain** — `emfit/eigen.py:resonances` (:121) solves the same
system with `d/dt -> i omega` as a dense generalised eigenvalue problem, restricted
to the **free edges** (edges not pinned by a PEC wall). It hard-stops: above
`max_dense=3000` free edges it raises `NotImplementedError` (`eigen.py:176-182`)
rather than returning a polluted spectrum. Two studies call it (`studies.py:492`,
`:584`).

**7. Measurement** — `emfit/ports.py`: `LumpedPort` (:180) defines a port plane;
`DftAccumulator` (:564) accumulates discrete Fourier transforms at chosen
frequencies while the time loop runs; `fit_beta` (:861) fits the propagation
constant from two stations. Output: beta, eps_eff, Z0, |S11|, |S21|.

**8. Record** — the study writes a `dump`, an `.npz` archive.
`emfit/studies.py:_dump_bins` (:2242) writes it at :2341; the evidence driver
`run_build_A.py` writes its own at :473 and :1977 (`--vis-dump`, default
`evidence/vis_dump.npz`, :694).

**9. Load** — `server/poc_app.py:load_vis` (:5389) reads an `emfit.vis/2` archive
into a `page` dict. Default input is
`evidence/termination/build_A_50ohm_p51_ghostwave_fields.npz` (:110).

**10. Context and draw** — `PageContext` (`server/um3k_context.py:194`) wraps the
page; `server/um3k_panels.py` turns it into widgets
(`build_left_panel`/`build_center_panel`/`build_right_panel`, :16/:50/:406). How to
run it: `08_OPERATING_LIMITS.md`.

**What the chain actually reaches, today.** `emfit/raster.py:build` (:448) is the
documented product entry point (returns a `Coupon` of grid + complex + both
material matrices + `dt`), but no module under `emfit/` imports or calls it.
`docs/architecture.md` (6,660 B, its own mtime 2026-10-19) states that "the product
is `Board -> raster.build -> ports -> studies`, and it does not exist yet", and that
of the eight hooks a "narrow interface" would need, seven exist only as stand-in
module functions — there is no `ports.place`, so a port's position is a literal
inside a study. **Conflict:** that same document says no study accepts a `Board`,
but `studies.py:6942` registers `microstrip_board`, which takes a board file and
reads substrate height and permittivity out of its stackup. One study did close the
gap; the general chain did not. Unresolved; the two sources are
`docs/architecture.md` and `emfit/studies.py:6942`.

## 4. The page data shape

Everything the application knows about one thing it is showing is a **page**: a
plain dict with exactly seven keys — `path`, `info`, `planes`, `multifreq`,
`structure_id`, `record`, `is_vis` (`server/um3k_context.py:35`). `PageContext`
(:194) is the typed view, a frozen `Available` snapshot (`:87`) plus the loaded
values, rebuilt rather than mutated so a flag read and the draw after it cannot see
different data.

| Page shape | Built by | Has |
|---|---|---|
| A visualisation dump | `load_vis` (`poc_app.py:5389`) | board, planes, field volume |
| A dump with no volume | same | board, planes, `nt`, no `e_abs_volume` |
| A **bare board** | `_bare_board_page` (`:8810`) | board only, `path`/`planes`/`multifreq` = `None`, `is_vis` false |
| A builder page | `_builder_page` (`:8797`) | board reconstructed from a structure id |

The bare board is real, distinct, and often confused with the volume-less dump:
same *rendering* path, different *data* shape. The rule that makes it safe: **every
unknown is `NaN`, never a constant.** Draw sites test `isfinite()`, so an unknown
stays unknown and is not drawn; a zero would draw a board at the origin and a
plausible default would draw a wrong board that looks right.

Two clocks live inside one dump: planes at many time steps, the field volume at
fewer and coarser ones. `_volume_player_plan` (`:14760`) is the ONE mapping from a
player position to the two indices it draws; it returns `None` when the volume was
recorded on the other axis, and the colour scale is per-frame. It is trustworthy
because it is tested as a pure function of `info`, not through the UI — which is
exactly why DR-47 cannot reach it.

## 5. Why the application is one enormous file

`server/poc_app.py` is **989,282 B, 21,363 lines**. The page model, the command
line, the dump readers, the widget tree and the event handlers are all in it.

It is one file because the page dict is one data shape with three views — the
command line builds a page, the UI draws it, the tests assert on it. Splitting the
file means splitting the shape, and every split point is a place where the views
could drift.

What that costs a changer: no type-checked boundary exists between "the page I
built" and "the widget that reads it", so a changed key is found by opening a dump
and looking. The trame layout is still built from on the order of 63 nested
closures, stated at `docs/design/UM3K_UI_ARCHITECTURE.md:28`. A closure that
captures a stale value compiles, imports and looks wired.

Note the drift inside the file itself: `um3k_context.py:17` calls `poc_app` "a 441
KB UI module"; it is 989,282 B. When prose and bytes disagree, the bytes win.

## 6. The seams, ranked by how much they will cost you

| # | Seam | Why it costs |
|---|---|---|
| 1 | The page dict | shared by command line, UI and tests. Any new key must be optional on every reader, or every dump on disk stops opening. Highest risk in the repo. |
| 2 | `server/poc_app.py` | 989 kB, one file, ~63 closures. Edits are hard to review and hard to test (DR-47). Make them small. |
| 3 | `emfit/studies.py` | 386 kB. Changing a default changes recorded results, hence artefacts, hence what the defect register is allowed to say. |
| 4 | The snap refusal | `MicrostripBoard.cropped_to_strip` (`board.py:480`) snaps the port and far planes inward onto the mesh and **raises** if no span is left (`:545-551`, "this mesh is too coarse for this line"). Do not soften it to a clamp; the clamp is the bug. |
| 5 | The mm -> m boundary | one conversion site. A second one is how a board comes out a thousand times too big and the mesh silently "works". |

## 7. How the tests are organised

`tests/` is 156 files holding 2,123 `def test_` definitions (a definition count, not
a pass count; see `00_README.md`). The strongest tests test **pure functions over
`info`**, not the app — `tests/test_animation_volume.py` is the pattern to copy.

**The caveat that matters more than the rest of this section:** the tests that boot
the application never let trame dispatch, so no `@state.change` listener runs and a
green suite says nothing about the UI (DR-47 — see `03_KNOWN_BUGS.md`).

## 8. Reading order for the code itself

1. `emfit/grid.py` (9,638 B, all of it) — what a mesh *is*.
2. `emfit/operators.py:42-120` — `CellComplex`: how topology is derived and why it
   carries no length.
3. `emfit/materials.py:1-60` — the Hodge stars, and the units on each.
4. `emfit/evolve.py:74-86` — `cfl_dt`, one line, and why it uses the minimum width.
5. `emfit/raster.py:330-360` — a region and a cell size becoming a mesh.
6. `server/um3k_context.py` (13,217 B, all of it, 269 lines) — the page shape.
7. `server/poc_app.py:8797-8830` — the bare-board and builder page constructors, in
   one screen.
8. `tests/test_animation_volume.py` — the player, as assertions.

## 9. What v1 got wrong, kept as a warning

v1's structure survives above; its numbers did not. Measured at `7a1534d` against
v1's text: `emfit/` is 57 modules / 1,943,835 B (v1: 43 / 1,423,908); `server/` is
7 modules / 1,161,110 B (v1: 3 / 644,501); `poc_app.py` is 989,282 B (v1 reports
611,825, and its own sibling doc still says 441 kB); `studies.py` is 386,643 B (v1:
335,308); `tests/` is 156 files / 2,123 definitions (v1: 93 / 1,146); `docs/design/`
is 211 files. Every line number v1 gave for `poc_app.py` had moved by thousands of
lines (`_bare_board_page` was `:3650`, is `:8810`; `_volume_player_plan` was
`:8851`, is `:14760`). v1's `_snap` no longer
raises — the refusal moved into `cropped_to_strip`. Not carelessness: a year of
drift. Treat every number in this pack the same way: they are true of one commit.
