# Waves demo — second-pass recon (measurements only)

Scope: read-only recon. No solve run, no code changed, no install, no network.
Interpreter used for reads: `/usr/local/bin/python3` (numpy 2.5.4, matplotlib 3.11.2).
Note: `/workspace/.venv/bin/python` has **no numpy in this container**
(`ModuleNotFoundError: No module named 'numpy'`), so scripts must use
`/usr/local/bin/python3`.

---

## 1. Existing field dumps on disk — yes, usable ones are committed

`structures.json` is 5 496 bytes. Every `field_dump` / `sparams` / `multifreq`
path in it, with existence and size (`stat`):

| structure id | path | exists | bytes |
|---|---|---|---|
| `build_A_50ohm` | `evidence/termination/build_A_50ohm_p51_ghostwave_fields.npz` | yes | 12 934 031 |
| `build_B_100ohm` | `artifacts/vis_dump_B_100ohm.npz` | yes | 10 178 455 |
| `live_run` | `artifacts/live_run.npz` | yes | 54 801 648 |
| `reference_sim` | `artifacts/reference_sim_volume.npz` | yes | 40 407 762 |
| `build_A_50ohm` sparams | `evidence/termination/build_A_50ohm_p51_phasors.json` | yes | 18 216 |
| `build_A_50ohm` multifreq | `evidence/termination/build_A_50ohm_multifreq_summary.json` | yes | 7 548 |

`build_A_50ohm_100ohm` and `build_A_series_R` have `field_dump: null` — no artefact.

### Exact npz contents (measured with `numpy.load`)

`evidence/termination/build_A_50ohm_p51_ghostwave_fields.npz` — 11 keys, **complex phasors, not a time series**:

    e              (906144,)          float64   min=-96.7545   max=96.7545
    h              (886676,)          float64   min=-0.70546   max=0.745318
    plane_ez       (9, 213, 22)       complex128
    plane_hy       (9, 213, 22)       complex128
    plane_ey       (9, 212, 23)       complex128
    plane_hz       (9, 212, 23)       complex128
    nstep 2399 | nx 62 | ny 212 | nz 22 | cell_m 0.0004

`artifacts/vis_dump_B_100ohm.npz` — 38 keys, schema `emfit.wavedude/2`:

    ez_ycut        (1500, 62, 22)     float32   min=-165.308   max=90.4282
    ez_xcut_near   (150, 212, 22)     float32   min=-86.7299   max=48.8508
    ez_xcut_far    (150, 212, 22)     float32   min=-72.9426   max=44.4659
    t_ns 0.00076263 .. 1.14394 | nt 1500 | nsteps 1500 | load_ohm 100
    strip_w_mm 3.2 | xcut_near_mm 20.4 | xcut_far_mm 22.0 | dump_stride 1

`artifacts/live_run.npz` — 43 keys, schema `emfit.vis/2`, **full 2400-step time series**:

    ez_ycut        (2400, 62, 22)     float32   min=-149.895   max=90.4282
    ez_xcut_near   (2400, 212, 22)    float32   min=-87.6411   max=48.8202
    ez_xcut_far    (2400, 212, 22)    float32   min=-79.6065   max=45.9753
    load_t_ns (2400,) | load_v | load_i | nt 2400 | nt_x 2400 | load_ohm 50

`artifacts/reference_sim_volume.npz` — 46 keys, schema `emfit.vis/2`, `structure_id "A"`, `load_ohm 50`:

    ez_ycut        (2400, 62, 22)     float32   min=-149.895   max=90.4282
    ez_xcut_near   (240, 212, 22)     float32   min=-87.2905   max=47.4746
    ez_xcut_far    (240, 212, 22)     float32   min=-79.1704   max=44.6187
    e_abs_volume   (24, 62, 212, 22)  float32   min=0          max=158.716
    e_abs_volume_step_index (24,) min=1 max=2301 | e_abs_volume_stride 100

### Other `.npz` under `artifacts/` that are field dumps (129 npz in tree total, 60 outside `.venv`)

    artifacts/volume_s59.npz      57 758 504 B  46 keys
        ez_ycut (2400, 62, 22) f32, ez_xcut_near/far (240, 212, 22) f32,
        e_abs_volume (41, 62, 212, 22) f32 min=0 max=164.8
    artifacts/vis_dump_1500.npz   10 178 358 B  36 keys, ez_ycut (1500, 62, 22)
    artifacts/_probe_dump.npz         12 202 B  36 keys, ez_ycut (4, 8, 5) — toy smoke dump
    artifacts/load_trace_A.npz / _D.npz, smoke_A.npz / smoke_B.npz — not field planes

**Answer:** three committed dumps already hold a full 2400-frame `ez_ycut`
(`live_run.npz`, `reference_sim_volume.npz`, `volume_s59.npz`), each with two
x-cut planes; `vis_dump_B_100ohm.npz` holds 1500 frames of a 100 Ω load. The
only *phasor* dump is the ghostwave one (9 stations, no time axis).

---

## 2. Solve runtime — MEASURED, not estimated

All from `evidence/termination/build_A_convergence_p51.txt` (identical
configuration, only `--nsteps` changed, 289 168 cells):

- `:16` — `2400 | ... | 80.0 wall s | 309.6 peak MB | build_A_n_default_p51.json`
- `:17` — `4800 | ... | 151.4 | 308.9`
- `:18` — `9600 | ... | 296.5 | 308.6`
- `:25` — verbatim raw line: `n4800 exit=0 elapsed=151 s`
- `:29` — verbatim raw line: `n9600 exit=0 elapsed=297 s`
- `:44` — *"Cost is linear in steps at about 0.031 s per step and peak RSS is flat at 308-310 MB"*

Cross-check: `evidence/termination/build_A_n_default_p51.txt:16`
`label=A cells=289168 wall=80.0s peak_rss=309.6MB |s21|=0.761705423 ...`
and `:18` `# wall_seconds: 80`.

Defaults that bracket it:
- `--nsteps` default **2400** — `evidence/termination/run_build_A.py:4118`
- `DEFAULT_NSTEPS = 2400` — `emfit/config.py:79`
- `DEFAULT_N_LINE = 54  # -> nx = n_pml 6 + n_ref 2 + 54 = 62 columns` — `emfit/config.py:82`
- grid measured in the artefact: `nx 62, ny 212, nz 22` = **289 168 cells**, `cell_m 0.0004`, `dt 7.6263e-13 s`

Two honesty caveats:
- The 80 s number is a **dump-free** run. A `--vis-dump` run additionally
  writes a 54.8 MB npz (`live_run.npz` is exactly that). **The wall time of a
  dump-carrying run is UNKNOWN** — no recorded measurement exists. Bracket:
  80 s + npz write.
- `--mem-ceiling-mb` **default 2000 is REFUSED here** (512 MB cgroup):
  `build_A_n_default_p51.txt:5` `REFUSED: --mem-ceiling-mb 2000.0 MB is above
  the container limit 512.0 MB`, `:6 # exit_code: 2`. Every successful run
  passed `--mem-ceiling-mb 480`.

---

## 3. Geometry — the strip is a numpy boolean edge mask; a notch is a mask edit

`emfit/studies.py:3181-3190` (inside `microstrip_wave`, defined at `:2709`):

```python
# --- PEC: the six walls plus the thin strip sheet ------------------------
pec = np.array(cc.pec_edge_mask(), dtype=bool)
strip = np.zeros(cc.n_edges, dtype=bool)
x_cells = np.arange(ix_port, nx)                  # ex edges run along x
j_points = np.arange(j0, j1 + 1)
strip[cc.idx_ex(x_cells[:, None], j_points[None, :], k_strip)] = True
x_points = np.arange(ix_port, nx + 1)             # ey edges run along y
j_cells = np.arange(j0, j1)
strip[cc.idx_ey(x_points[:, None], j_cells[None, :], k_strip)] = True
pec |= strip
```

API shape: **a flat `np.zeros(cc.n_edges, dtype=bool)` mask, filled by
fancy-indexing `cc.idx_ex` / `cc.idx_ey` over numpy index ranges.** No
rectangles list, no external geometry file, no CAD import. (`emfit/microstrip.py`
is purely analytic — `class Microstrip` at `:304` computes `z0`/`eps_eff` from
Hammerstad-Jensen; it builds no mesh.)

Where everything is, `emfit/studies.py:3159-3163`:

```python
ix_port = n_pml + n_ref          # node layer of the port plane
k_strip = n_sub                  # node layer of the strip (z = h)
j0 = n_pml + n_clean_lo          # first y point layer (SHIFT-IMPL)
j1 = j0 + n_strip                # one past the last one
j_centre = j0 + n_strip // 2
```

**Plainly: a notch is a local edit, not new infrastructure.** Cutting a short
run out of `x_cells` / `x_points` (studies.py:3184,3187) leaves the strip mask
with a hole along the propagation direction. Nothing else in the setup knows
the name of those arrays.

Stronger: the pattern already exists in the same function — the series-R load
is *documented as a cut in the sheet*, `emfit/studies.py:3192-3196`:

> *"A ``series_r`` load frees the ``E_x`` edges of its node column, so the
> strip is really interrupted there and the two halves talk only through the
> element (and the fringing across the cut, which is part of the model)."*

Existing knobs:
- **strip width** — `n_strip: int = MS_N_STRIP` (`studies.py:2720`), cells;
  `w` in metres must agree or it raises (`:3139-3146`,
  *"the mesh is built from n_strip and ``w`` sizes nothing in this grid"*, `:3132`).
- **strip length** — `--n-line` (`run_build_A.py:3987`), cells along the line.
- **gap / discontinuity** — already first-class: `--load-at-mm` default 20.0
  (`:3982`), `--load-ohm` (`:3992`), `--netlist` (`:4000`), i.e. a `Load`
  object placed at an x column.
- **mesh refinement** — `--refine` (`:4125`) scales `n_strip`, `n_line`, etc.

---

## 4. Minimal command for one solve with dumps

```
/usr/local/bin/python3 evidence/termination/run_build_A.py \
    --out artifacts/waves_demo/run.json \
    --n-line 54 --load-ohm 50 \
    --nsteps 2400 \
    --mem-ceiling-mb 480 \
    --vis-dump artifacts/waves_demo/waves.npz \
    --dump-fields
```

(`--dump-fields` is a flag; `--vis-dump` takes a PATH — `nargs="?"`,
`const=STRUCTURE_DUMP_SENTINEL`, `run_build_A.py:4170-4171`.)

What each does:
- **`--dump-fields`** — `run_build_A.py:4158-4168`: *"keep the last time step's
  E and H fields and the plane-capture phasor blocks off the solver and write
  them to `<stem>_fields.npz` beside the artefact."* The four plane keys are
  **absent unless plane capture is on**, which the library reads from
  `EMFIT_PLANE_CAPTURE` (help text, `:4163-4166`). Output filename:
  `<--out stem>_fields.npz`.
- **`--vis-dump`** — `run_build_A.py:4170-4181`: *"also write an emfit-vis
  time-series .npz ... holding Ez on the j=j_centre z-cut along the line and
  on two x-cuts through it, with the frame indices and the mm/ns axes. This is
  a SECOND, independent product: --dump-fields still writes its own snapshot,
  and both can be asked for in the same run."* Output filename = the path you
  give it (no suffix added). It **forces pulse excitation** (`:914`, `:919`).
- `--dump-stride N` — `:4182`, default **1** (every step); raised
  automatically with a warning if the file would blow the size budget.

Defaults that bite:
- `--mem-ceiling-mb` default **2000** → **exit 2 REFUSED** in a 512 MB cgroup.
  This is the single default that makes the command *fail*, not just slow.
- `--dump-stride 1` (default) is what makes the 54.8 MB npz; cost, not failure.
- `--with-twin` (`:4030`) would double the solve — off by default.
- `--nsteps 2400` is already the measured 80 s configuration.

The wrapper already encapsulates all of this:
`scripts/run_reference_sim.py` forwards `--nsteps` (`:277`), `--vis-dump`
(`:278`), `--out` always explicit (`:280-283`). `python3 scripts/run_reference_sim.py`
with no arguments is what regenerates `artifacts/reference_sim_volume.npz` and
`artifacts/reference_sim_run.json` (defaults documented `:86`).

**Not run** (read-only instruction).

---

## 5. GIF / render pieces

`emfit/animate.py:152`:

```python
def steady_state_gif(slice_ez, *, dx, dy, f0, n_frames=36, fps=12,
```

Physics-free: it takes a **complex phasor** plus `dx, dy, f0` — no RCS, no
study object — and it builds a signed `imshow` with a diverging cmap and a
colorbar (`:211-214`), then saves a GIF via `PillowWriter` through a temp file
and returns bytes (`:225-232`). But it is **not** an iterable-of-frames sink:
it *synthesises* the frames by rotating the phasor (`frame_arrays(ez,
n_frames=n)`, `:204`; `def frame_arrays(slice_ez, *, n_frames=36, sign=+1)`
at `:102`). Feeding it a time series would need `frame_arrays` bypassed.

The `emfit/studies.py:960-1020` helper is **hard-wired to the RCS study**: it
takes `result: ScatterResult`, reads `st = result.setup`, overlays the cylinder
via `_scatter_overlay(ax, result.cc, result.mask, centre, result.a)` (`:993`),
and titles with `result.ka` / `result.ppw` (`:loc. cit.`). Not reusable as-is.

`scripts/export_playback_video.py` (327 lines):
- inputs: `--npz` (default `artifacts/volume_s59.npz`), `--out`, `--array`
  (default `ez_ycut`), `--frames` 60, `--fps` 24, `--scale` 6, `--cmap
  RdBu_r`, `--clim`, `--label/--no-label`.
- it reads **the field dump directly** — `with np.load(args.npz, ...) as npz:`
  (`:195`), `data = npz[args.array]` (`:197`) — **not** a video-frame cache.
- the sweep is generic: `plan_decimation(n_total, args.frames)` (`:206`), one
  `imshow` then `set_data` per frame, raw RGB24 piped into ffmpeg libx264
  (`:236-244`).
- **So a GIF is a sink swap, not new physics**: the same frame sweep with
  `PillowWriter` instead of the ffmpeg pipe (or simply `ffmpeg -i x.mp4 x.gif`).

Environment checks, run now:
- `/usr/bin/ffmpeg` exists — `ffmpeg version 7.1.5-0+deb13u1 Copyright (c) 2000-2026 the FFmpeg developers`
- headless Agg — `Agg OK: 3.11.2 Agg` (`/usr/local/bin/python3`)

---

## 6. Field dump → image: already working, two paths

- `scripts/export_playback_video.py:224` — `im = ax.imshow(data[indices[0]],
  origin="lower", extent=extent, aspect="equal", cmap=args.cmap, ...)`; animates
  a dumped plane (`ez_ycut` by default) straight out of any `emfit.vis/2` npz.
  **Proof it works:** `artifacts/playback.mp4` (9 207 B) and
  `artifacts/playback_xcut.mp4` (8 831 B) are on disk from Nov 18.
- `evidence/termination/render_fields.py:86` — `im = ax.imshow(field,
  origin="lower", aspect="equal", cmap="RdBu_r", ...)`; renders a **still PNG**
  of one `plane_ez` station (the complex plane, real part only — module
  docstring `:3-5`), Agg forced at `:71-72`, CLI `python
  evidence/termination/render_fields.py`, `DEFAULT_INPUT =
  "evidence/termination/build_A_50ohm_p51_ghostwave_fields.npz"` (`:46`),
  `DEFAULT_OUTDIR = "evidence/termination/figures"` (`:47`), loads the npz
  itself (`:52-62`). Not executed here (read-only rule).
- `emfit/viz.py:287` — `mesh = ax.pcolormesh(ue, ve, data.T, shading="flat", ...)`:
  generic plane helper.
- `emfit/demos.py:194` — `image = ax.imshow(ez.T, ...)`: in-demo still.
- `artifacts/diagnostics/mk1.py:11`, `mk2.py:9`, `mk3.py:9` — ad-hoc `imshow`
  of x/z planes (diagnostic scripts, not a supported entry point).

**Answer:** a callable, headless still-image renderer already exists for the
`plane_ez` dump (`render_fields.py`), and a callable headless *animated*
renderer exists for `ez_ycut`/`ez_xcut_*` (`export_playback_video.py`). What
does **not** exist is a PNG-still of `ez_ycut` — but that is one
`ffmpeg -frames:v 1` away, or ~5 lines in the exporter.

---

## RECOMMENDED CHEAPEST HONEST PATH

1. **No new solve is needed** for a waves demo. `artifacts/live_run.npz`,
   `artifacts/reference_sim_volume.npz`, `artifacts/volume_s59.npz` each carry
   `ez_ycut (2400,62,22)` + two x-cut planes; `vis_dump_B_100ohm.npz` has 1500
   frames at 100 Ω. Label from the npz's own `structure_id`/`load_ohm`/`nt`.
2. **Today, zero new code:** `python3 scripts/export_playback_video.py --npz
   <one of those> --array ez_ycut --frames 100 --out <x>.mp4` — this exact
   pipeline already produced `artifacts/playback.mp4`.
3. **GIF:** either `ffmpeg -i <x>.mp4 <x>.gif`, or swap the ffmpeg pipe at
   `export_playback_video.py:236-244` for `PillowWriter` (~5 lines).
4. **Still PNG of a plane:** `ffmpeg -i <x>.mp4 -frames:v 1 <x>.png`, or reuse
   `render_fields.py` for the `plane_ez` phasor dump as-is.
5. **A notch DOES need a new solve:** 2400 steps measured at **80.0 s**
   (`build_A_convergence_p51.txt:16`), linear at ~0.031 s/step; pass
   `--mem-ceiling-mb 480` or it exits 2. Add the npz write (~54.8 MB) on top —
   that total is UNKNOWN.
6. **Smallest new code, if a notch is wanted:** a hole in
   `x_cells`/`x_points` at `emfit/studies.py:3184-3187` — 3 lines, no new
   geometry infrastructure (the series-R load is already "a cut in the sheet").
7. **Honesty:** these dumps are unvalidated field snapshots of a composite of
   differing runs (`structures.json` `mismatch: true`, and the Build B dump is
   1500 of 2400 steps). Say that on the figure, not only in the caption.
8. Nothing here required a new solve to reach a labelled visual.
