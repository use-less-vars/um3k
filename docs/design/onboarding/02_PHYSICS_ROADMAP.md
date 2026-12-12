# 02 — Physics: what the solver does, and what is actually verified

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** `emfit` is a finite-integration-technique (FIT) time-domain
Maxwell solver — a grid, Hodge-star material matrices, a leapfrog stepper with a
Courant (CFL) step, absorbers, ports, cavity eigensolves. Below: what it physically
solves, the numbers a test or printed study actually locks down (with conditions),
and the two objects assembled but wired to nothing. Work in progress lives in
`06_CURRENT_WORK.md`.

---

## 1. What it physically solves

```
C e = -d/dt (M_mu h)          C^T h = d/dt (M_eps e) + j
```

`C` is the discrete curl, `G` the discrete gradient, `S` the discrete divergence,
`e`/`h` the edge/node field vectors, `M_eps`/`M_mu` the Hodge stars — the only
place a length or an area enters.

**Check these two first:** `C @ G == 0` (curl of a gradient is zero) and
`S @ C == 0` (divergence of a curl is zero), asserted exactly in
`tests/test_operators.py:35` and `:42`. They are *metric-free* — statements about
incidence (which edge bounds which face), not about cell size, material or
grading — so they hold on **any** mesh, uniform or graded, coarse or fine. They
also fail loudly on the error class that actually bites here: an index map or a
sign error, which a dB-threshold test passes happily. Check topology before you check numbers.

Where things live: mesh `emfit/grid.py`; board → mesh `emfit/raster.py:330`; Hodge
stars `emfit/materials.py`; CFL and leapfrog `emfit/evolve.py`; absorbers
`emfit/pml.py`, `abc.py`; ports and modes `emfit/ports.py`, `modalport.py`,
`mode_profile.py`; eigensolve `emfit/eigen.py`; scattering/near-to-far
`emfit/scatter.py`, `nearfield.py`, `mie.py`; circuits `emfit/spice.py`, `coupling.py`
(§7); studies `emfit/studies.py`.

(The E13 near-to-far-field dispute is open; see `06_CURRENT_WORK.md`.)

---

## 2. CFL is code in five places, and the bound is already min-based

`docs/design/latex_structure.md` lists a *planned* `sec_energy.tex` chapter on "the
CFL bound"; that is an inventory of intended chapters, not evidence about code.

- **Definition** — `emfit/evolve.py:74`, `cfl_dt(grid, *, c=C0, safety=0.99)`,
  exported in `__all__` at `:57`: `safety / (c · sqrt(Σ_axis 1/d_axis²))`. Its
  docstring carries the sentence that makes grading tractable — the leapfrog bound
  is set by the **shortest edge**, so a graded grid must use the **minimum** width,
  not the maximum.
- **Used at** `evolve.py:495` (`FITStepper` default when `dt is None`);
  `evolve.py:750` (`RickerSource`/`PointSource` compute `dt_max` and **refuse** a
  larger step — "refused here rather than left to diverge"); `raster.py:490` (board
  path); `scatter.py:310`; `studies.py:510`.
- **A second, independent implementation** — `Maxwell.cfl_dt(self, safety=1.0)` at
  `maxwell.py:79`, finest width per axis, "a bounding-box bound for non-uniform
  grids"; `maxwell.py:68` sets `self.dt = safety * self.cfl_dt()` with `safety =
  0.95`. Two implementations, **different default safeties (0.99 vs 0.95)** ; name
  which one a wall time came from.
- **What sets the step on a real board** — `raster.py:57`: the finest cell on every
  axis, which on a stackup is usually a dielectric z cell. The reference board's
  thinnest mid-plane gap is 0.135 mm, so `cells_per_dielectric=2` gives a 0.0675 mm
  z cell against a 1 mm lateral cell, and the step is z-limited. Hence refining the
  **lateral** axes buys memory, not time. The converse is also recorded: here,
  doubling `cells_per_dielectric` *does* halve `dt`.
- **Escape hatch** — `dt_scale`, at `studies.py:3365` as `dt = cfl_dt(grid) *
  dt_scale`. Halve it to cure a suspected marginal instability before re-meshing.
- **Discussed, not computed** — `pml.py:678`: CFL caps `dt` while `sigma_max` grows
  like `1/d`, and a trapezoidal update can turn negative and ring at Nyquist, which
  is why an `exp` form is used. `tests/test_abc.py` fixes the other constant:
  `dt = 2.394e-11 s`, 900 steps, 320×16×1 duct.

---

## 3. Verified numbers, with the condition attached

A number with no condition is a rumour. Each row is test-asserted unless it says
*study*.

| Quantity | Value | Condition | Locked by |
|---|---|---|---|
| Relative energy drift | `1.298e-15` (assert < 1e-6) | 12×10×8, 2000 steps | `tests/test_energy.py::test_energy_exact_conservation` |
| Drift, six PEC walls | exact (assert < 1e-10) | same stepper | `::test_pec_conservation` |
| CFL sharpness | bounded at `1.01×` `cfl_dt`; diverges at `1.02×`, growth `6.7e122` | same 12×10×8 run | `::test_cfl_bound_is_sharp` |
| Wavefront speed | `0.904 c` | 40×6×6, λ ≈ 10 cells | `::test_wave_propagates_at_c` |
| Cavity modes, coarse | mean `1.213 %`, max `1.390 %` | 1.0×0.7×0.5 m box, 10×7×5, 762 free edges, 6 modes | `tests/test_cavity.py` |
| Cavity modes, fine | mean `0.615 %`, max `0.711 %` | same box, 14×10×7, 2355 free edges | `tests/test_cavity.py` |
| Mur-1 absorption | `-49.57` / `-49.58 dB` (assert < -40) | 320×16×1 PEC duct, dx 7.5 mm, dt `2.394e-11 s`, 900 steps, TE10 2 GHz pulse | `tests/test_abc.py::test_mur_absorbs_outgoing_pulse` |
| Mur-1 theory floor | `-49.24 dB` | `\|v_ph−c\|/(v_ph+c)`, `v_ph = 1.00693 c` — a *dispersion* floor, not a boundary error | `docs/OUTLINE.md` |
| PML vs Mur, test duct | `-65.47` vs `-26.50 dB`, margin `38.97 dB` (assert ≥ 10) | pytest duct geometry | `tests/test_pml.py` |
| PML, normal incidence | `-79.09 dB` vs Mur `-49.58 dB` | *study* — two-run difference, same near-end absorber both runs | `python -m emfit run duct --set termination=pml` |
| PML sizing | ~1 λ → `-52 dB`, ~2 λ → `-79 dB`; 20 vs 40 cells/λ agree to `0.6 dB`; stalls near `-45 dB` past ~1.5 Np/cell | *study* | same, inverted by `cells_for_wavelength` |
| Referee floor | `5.364e-4` | at Γ = 0; the referee's own extraction limit | `bias_floor.floor_gamma0`, `docs/design/session_open_gen11.md:30` |
| Eigensolver guard | `NotImplementedError` above `max_dense = 3000` free edges | anything finer than 2355 free edges | `emfit/eigen.py:176`, `tests/test_cavity.py` |

Read three rows together. `-49.58 dB` is the guide's **dispersion floor**, 0.35 dB
from the `-49.24 dB` continuum prediction — no absorber tuning improves it, only a
finer grid. `-79.09 dB` is a **comparison, not an absolute** (two runs, subtracted),
so the single-run `-49.57 dB` is not a PML error bar. Both move with cells per
wavelength; quote that too.

---

## 4. Built but not wired — the same pattern, twice

**`M_sigma` is assembled and never consumed.** Built at `emfit/materials.py:372`,
attached to `FITSystem` at `emfit/maxwell.py:59`, and touched by one consuming line,
`emfit/evolve.py:830` (`m_sigma=system.M_sigma.diag`), inside an adapter for a
`FITSystem`. Consequence: **no conductivity, no loss, no skin depth, no eddy
currents** in the stepper. `docs/OUTLINE.md:81` records this as open item M6.

**`FITSystem` is constructed nowhere.** Defined at `emfit/maxwell.py:30`; a
whole-tree grep of `*.py` for the name returns the definition, its `__all__` entry
(`:24`), its own `__repr__` (`:102`) and a docstring in `evolve.py:819`. No call
site. The assembled-system stage is **"only a shape"** — the live path builds the
stars and hands them straight to `FITStepper`. Joint consequence: `M_sigma`'s only
consumer sits inside that unconstructed adapter, so the two facts are one fact.

The pattern recurs: material built, then not wired. A name in `__all__`, a dataclass
with fields, a docstring describing an adapter — none is evidence of a live path
`[INFERRED]`. Grep call sites first; three recorded "ghosts" are that error.

---

## 5. What is genuinely not solved

- **Large eigensolves.** `resonances()` keeps the dense path (`scipy.linalg.eigh`)
  with a `max_dense = 3000` free-edge stop raising `NotImplementedError`
  (`emfit/eigen.py:122`, `:176`) — ~2.4× the largest validated grid, far from the
  10^5 target. ARPACK shift-invert is a recorded dead end: with `sigma = 0` `eigsh`
  mixes null vectors into the physical ones, and escalating `sigma` returns a window
  *above* the fundamental. The stated fix is gradient deflation.
- **Eigensolver runtime is not smooth in grid size**: 40×40 `0.09 s`, 60×60 `64 s`
  (~700× for 2.25× the grid). Never quote a `modes`/`cavity` wall time without it.
- **No loss or dispersion** in the stepper (§4): validated accuracy is
  lossless-metal accuracy.
- **Open regions are first order.** Mur-1 is exact at normal incidence in the 1-D
  limit and degrades at oblique incidence and low frequency; the broadband answer is
  the PML. One validation is *impossible* here: a parallel-plate TEM case needs
  `E = Ey`, but with `nz = 1` and PEC z-walls `Ey` is forced to zero, and a
  y-uniform `Ez` violates the PEC y-walls.
- **Graded lateral meshing** — design only, §6.

---

## 6. The graded-meshing question — design only

`emfit.raster.build_grid` meshes both lateral axes with **one** spacing; the question
was what "graded" should mean for them. **Status: DESIGN ONLY.** No `emfit/` file was
edited; no graded grid was built or run. One throwaway module,
`tests/test_graded_meshing.py`, was written, run, then **deliberately deleted** so no
failing test was left claiming a capability that does not exist — quoted as evidence
that grading works, that filename is not evidence. The front of work is now
`docs/design/decision_queue.md`; see `06_CURRENT_WORK.md`. The CFL bound is already
min-based (§2), so nothing about the time step has to change for lateral grading —
and grading buys memory, not time.

---

## 7. Circuit co-simulation — present, not prominent

`emfit/spice.py` carries the circuit state and ports (`SpiceState`, `SpicePort`,
`initial_state`, `step`); `emfit/coupling.py` is where the field and circuit solves
meet (`run_network`). Structural point: `coupling.py` imports `SpicePort` from
`.spice` at module level, unconditionally — so the circuit layer is **not an
optional extra**: importing `emfit.coupling` requires `spice.py` to import cleanly.
Making co-simulation optional is not a one-line change.

---

## 8. The honest summary

The field solve, mesh layer, stability bound, absorbers and port extraction are
implemented, measured and cited to the line, and §3's numbers are locked by
executable tests — a stronger claim than "documented".

Quote a number with its grid, step count and frequency, or do not quote it; and grep
call sites before trusting a name. Read `03_KNOWN_BUGS.md` before you believe
anything green: a green suite says nothing about the UI.
