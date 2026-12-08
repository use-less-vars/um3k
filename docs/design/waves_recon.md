# waves recon — can this workspace produce a stub-notch field demo?

Reconnaissance only. Nothing was created, modified, run or deleted except this file.
All findings verified by command or file read inside this container; the container
workspace root is the repo root (Python 3.12.15, no network, no git binary).

---

## 1. SOLVER AVAILABILITY

**openEMS is NOT available in this container.** It is not importable and no binary
exists. It is installed only in a *separate, opt-in docker image* that is not the
runtime this repo uses.

Commands run and their real output:

```
$ which openEMS
openEMS NOT FOUND
$ which python3
/usr/local/bin/python3
$ python3 -c 'import CSXCAD; print(CSXCAD.__file__)'
ModuleNotFoundError: No module named 'CSXCAD'
$ python3 -c 'import openEMS; print(openEMS.__file__)'
ModuleNotFoundError: No module named 'openEMS'
$ .venv/bin/python -c 'import CSXCAD; print(CSXCAD.__file__)'
ModuleNotFoundError: No module named 'CSXCAD'
$ .venv/bin/python -c 'import openEMS; print(openEMS.__file__)'
ModuleNotFoundError: No module named 'openEMS'
$ pip list | grep -i -E 'openems|csxcad|trame|vtk|pyvista|matplotlib|numpy|pillow|imageio'
ImageIO                   2.38.1
imageio-ffmpeg            0.7.0
matplotlib                3.11.2
numpy                     2.5.4
pillow                    13.0.0
$ ls /usr/bin | grep -i -E 'openems|csx'      -> none in /usr/bin
$ ls /usr/local/bin | grep -i -E 'openems|csx' -> none in /usr/local/bin
```

Refinement on the visualisation side-packages (important, easy to get wrong):

```
$ pip list | grep -i -E '^(trame|vtk|pyvista)'   -> NONE in the system interpreter
$ .venv/bin/python -V                            -> Python 3.13.5   (NOT 3.12)
$ ls -d .venv/lib/*/                             -> .venv/lib/python3.12
$ .venv/bin/python -c 'import pyvista'           -> ModuleNotFoundError
$ python3 -c "import sys; sys.path.insert(0,'.venv/lib/python3.12/site-packages'); import pyvista; print(pyvista.__version__)"
pyvista OK 0.49.3
$ python3 ... import vtk; vtk.vtkVersion.GetVTKVersion()
vtk OK 9.7.2
$ python3 ... import trame
ModuleNotFoundError: No module named 'trame'
```

So: **pyvista 0.49.3 and VTK 9.7.2 ARE installed** (in
`.venv/lib/python3.12/site-packages`, reachable only by adding that path to
`sys.path` — `.venv/bin/python` is a 3.13 interpreter pointed at a 3.12
site-packages, i.e. the venv is version-mismatched and its own interpreter cannot
import its own packages). **`trame` itself is NOT installed anywhere** — the only
`trame` directory on disk is `/workspace/.venv/lib/python3.12/site-packages/pyvista/trame`,
which is pyvista's own trame *bridge*, not the Trame framework.

Where openEMS *is* defined: `docker/openems/Dockerfile` — a `debian:bookworm-slim`
image that apt-installs `openems`, `libcsxcad0`, `python3-openems`
(`docker/openems/Dockerfile:16-25`). Its own header says it is not the runtime:
"EXPERIMENTAL REFERENCE SOLVER -- not the main runtime ... Nothing in the EE
toolchain imports it" (`docker/openems/Dockerfile:1-6`). Build/run commands are in
`docker/openems/README.md:12-33` (`docker build -t openems:bookworm docker/openems`).

There is **no `docker` binary check made here** and no docker socket evidence
gathered — whether docker is usable is UNKNOWN at this container level. The
authoring note in `docker/openems/build_A_referee.py:19-24` records that openEMS
"cannot be run in the environment where this file was written: no docker binary,
no /var/run/docker.sock, host shell banned, network banned".

Copy of the openEMS *Python bindings source* is vendored (source only, needs the
CSXCAD C++ module which is absent): `infra/openems/reference/__init__.py:7`
(`import CSXCAD`), plus `utilities.py`, `ports.py`, `nf2ff.py`, `automesh.py`.

**Conclusion:** (a) is not achievable via openEMS here. The repo's own solver is a
pure-Python/numpy 2-D FIT/FDTD stack in `emfit/` (§2), which *is* importable.

---

## 2. THE SOLVE PATH

There are two distinct solve paths. **The live one is `emfit/`, not openEMS.**

### 2a. emfit — the project's own solver (importable, this is what runs)

Entry points:
- `emfit/__main__.py:12` — `python -m emfit`
- `emfit/cli.py:603` — `build_parser()`; CLI is `emfit/cli.py`
- `evidence/termination/run_build_A.py` (282,052 bytes, line 3960 starts its
  parser) — the *reference arm A* driver: microstrip, 50 Ω series load at
  `--load-at-mm` (default 20.0), `--nsteps` (default 2400), `--load-ohm`,
  `--n-line`, `--s21-plane-index`, `--dump-fields`, `--refine`.
  Single-solve-per-run; the operating tone is the artefact's CW bin.
- `scripts/run_reference_sim.py:542` — driver that *calls* `run_build_A.py` with
  priced flags for a 3-D |E| volume dump; writes `artifacts/reference_sim_volume.npz`
  by default and prints the viewer command
  (`scripts/run_reference_sim.py:565-570`, epilog).

How the model is built / where results go: `emfit/studies.py` holds the study
bodies; frequency-domain extraction (S11/S21 at a chosen tone) is `emfit/sparams.py`
(see `emfit/sparams.py:50-51` for the `s21_planes = (x_port, x_cut)` plane pair).
Results are JSON study records under `evidence/termination/` and `.npz` field dumps
under `artifacts/`.

### 2b. openEMS — authored but unexercised

- `docker/openems/smoke_solve.py` — the only openEMS script with *recorded
  successful output* (`docker/openems/README.md:39-64`). An empty air box with two
  50 Ω lumped ports; **not** a microstrip.
- `docker/openems/build_A_referee.py` — a real microstrip model (72×212×22 cells,
  εr 4.4, 3.2 mm strip, 50 Ω series termination,
  `docker/openems/build_A_referee.py:262-299`), **explicitly marked
  "STATUS: AUTHORED, UNEXERCISED"** (`:19-24`) and "Nothing in this file has ever
  been executed against openEMS" (`:23`).
- Field dumps: `docker/openems/build_A_referee.py` has **no** `AddDump` call; the
  openEMS port files (`port_ut_1` etc.) are ASCII time series, not field planes.

---

## 3. STRUCTURES

`structures.json` **exists** at the repo root: `./structures.json` (5496 B, 105 lines,
`schema: "emfit.structures/1"`, `generated_utc: 2026-11-09T00:17:45Z`).

Top-level keys: `schema`, `generated_utc`, `note`, `structures`.
Each `structures[]` entry: `id`, `label`, `status`, `field_dump{path,cells,run}`,
`sparams{path,cells,run}|null`, `multifreq{path}|null`, `mismatch`, `mismatch_note`,
`anchors{independent{z0_ohm,note}, circular{z0_ohm,note}}`, `notes`.
Ids seen: `build_A_50ohm`, `build_B_100ohm` (and further entries below the head).

Readers: `server/poc_app.py:160 STRUCTURES_FILE = "structures.json"`,
`load_structures()` at `server/poc_app.py:6451`, used at `:21272`.
Test: `tests/test_structures_registry.py:28 REGISTRY = ROOT / "structures.json"`.

**There is NO stub / stub-notch / notch / tuning-stub structure and NO stub-length
parameter in `structures.json`.** It is a catalogue of *artefact paths*, not a
geometry schema — it has no geometry fields at all.

**A stub already exists in the code, but as a quarter-wave network termination, not
a physical notch:** `emfit/studies.py:2574,2581,2684,3369,3795`,
`emfit/netlist.py:684`, `emfit/spice.py:452`, and the viewer text at
`server/poc_app.py:6345-6347` ("Quarter-wave short-circuited stub (netlist
load_stub.json)... at the analysed tone"). That is a *load impedance*, not a
shunt tuning stub on the line.

`grep -n 'notch' emfit scripts server` → **no hits. There is no notch geometry
anywhere in the codebase.**

Nearest physical-structure definitions are the study builders in
`emfit/studies.py` and the mesh/stack constants in
`evidence/termination/run_build_A.py` (N_LINE, cell 0.4 mm, εr 4.4, strip 3.2 mm,
substrate 1.6 mm — mirrored in `docker/openems/build_A_referee.py:262-293`).

---

## 4. FIELD DUMPS AND CUT PLANES

Dumps **do** exist, written by the emfit path (not openEMS):

- `emfit/studies.py:2341` — `written = np.savez(path, **payload)`; the study's
  field-dump writer (plane + volume payload).
- `emfit/checkpoint.py:456` — `np.savez(fh, **payload)` for the resumable
  step checkpoint (`<root>/<tag>-step00000200.npz`).
- `emfit/huygens_fields.py:750` — `np.savez(...)` for the Huygens-surface fields.
- The dump *keys* are the "`ez_ycut`"/"`ez_xcut_near`"/"`e_abs_volume`" family:
  `scripts/run_reference_sim.py:486` reads `data["ez_ycut"].shape`;
  `scripts/export_playback_video.py:20` uses `--array ez_xcut_near`.
  `emfit/viz.py` contains **no** such key literals (grep returned nothing); the
  keys are produced in `emfit/studies.py`.
- Existing dumps on disk: `artifacts/vis_dump_B_100ohm.npz`,
  `evidence/termination/build_A_50ohm_p51_ghostwave_fields.npz`,
  `artifacts/live_run.npz` (54 MB), `artifacts/reference_sim_volume.npz`
  (gitignored per `reports/2026-11-17_21-07-05_...md:37`).

openEMS dump API: `infra/openems/reference/nf2ff.py:76-77` calls
`CSX.AddDump(...)` — that is vendored *bindings source*, never executed here.

**Named cut planes DO exist, and they are config-level first-class knobs:**
- `emfit/config.py:83-84` — `DEFAULT_XCUT_NEAR_MM = 20.4`, `DEFAULT_XCUT_FAR_MM = 22.0`,
  with docstring `emfit/config.py:18-19` mapping them to `run_build_A.py`'s
  `--xcut-near-mm` / `--xcut-far-mm`.
- `emfit/config.py:155,158` fields, validated at `:229-242` (near must be < far).
- `scripts/run_reference_sim.py:232-233,304-307` pass them through.
- X-cut meaning: `xcut_near` = load/`S21` extraction plane, `xcut_far` = the
  stub-side extraction plane — `server/poc_app.py:17705,17715` ("``xcut_far_mm``
  the stub-side extraction plane"), and `emfit/studies.py:4659` records the
  provenance string `cut_plane@20.400mm`.
- **The Y-cut through the strip** is the `ez_ycut` frame family
  (`scripts/run_reference_sim.py:486`); its cadence is `--dump-stride`
  (`scripts/run_reference_sim.py:44-50`).

So: named cut planes exist for X (near/load plane and far/stub-side plane) and Y
(the y-cut frame family). There is no *notch-specific* cut plane.

---

## 5. VIEWERS AND RENDERERS

| Thing | Path | Entry command | Needs browser/GUI? | Status here |
|---|---|---|---|---|
| PoC web viewer (Trame + pyvista) | `server/poc_app.py` (21,363 lines) | `PYTHONPATH=. python3 server/poc_app.py` (`RUN.md:3`); serves `http://127.0.0.1:8080/`, opens no browser (`RUN.md:3`) | **YES — browser** (header: "Then open http://localhost:8080 in a browser", `server/poc_app.py:9`) | **CANNOT run**: `import trame` fails everywhere on disk (§1). Even with trame, a browser is unavailable here. |
| Video exporter (matplotlib Agg + ffmpeg) | `scripts/export_playback_video.py` | `python3 scripts/export_playback_video.py --array ez_xcut_near --frames 100 --out artifacts/playback_xcut.mp4` (`:19`, `:299`) | **NO** — docstring says matplotlib **Agg** backend + ffmpeg pipe (`:5-7`) | **Functional**: `numpy` 2.5.4, `matplotlib` 3.11.2, `PIL` 13.0.0, `imageio` 2.38.1 all import; ffmpeg present at `/usr/bin/ffmpeg` and via `imageio_ffmpeg.get_ffmpeg_exe()` -> `.../imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2`. Writes **MP4, not GIF**. |
| GIF writers (matplotlib `PillowWriter`) | `emfit/animate.py:159-231`, `emfit/studies.py:954-1012` (and `:1138`, `:6638`) | library functions, called from studies/webapp | NO — `PillowWriter` "needs no external encoder" (`emfit/animate.py:159`) | **Present but narrow**: `emfit/animate.py` writes `steady-state.gif`; `studies.py` writes `rcs-animation.gif` / `midplane-ez-steady-state.gif` from an *antenna/RCS midplane* study — not from a microstrip stub. |

`find artifacts -iname '*.gif'` -> **no GIF file exists anywhere under
`artifacts/`** (the only animated files on disk are the two MP4s in §6).

No standalone `matplotlib` still-image script writing the waves PNGs was found
(see §6).

---

## 6. EXISTING WAVE ARTEFACTS

All under `artifacts/`, sizes measured with `find -printf '%s'`:

| Path | Bytes |
|---|---|
| `artifacts/playback.mp4` | 9,207 |
| `artifacts/playback_xcut.mp4` | 8,831 |
| `artifacts/waves_still_box_K6_longcut.png` | 95,727 |
| `artifacts/waves_envelope_box_K6_longcut.png` | 167,754 |

Producers:
- `artifacts/playback.mp4` and `artifacts/playback_xcut.mp4` →
  `scripts/export_playback_video.py:299` (default `--out artifacts/playback.mp4`)
  and `:19` (documented example `--out artifacts/playback_xcut.mp4`).
- `artifacts/waves_still_box_K6_longcut.png` and
  `artifacts/waves_envelope_box_K6_longcut.png` → **UNKNOWN**. A repo-wide grep
  (`*.py`, `*.md`, `*.sh`) for `waves_still_box_K6_longcut`, `waves_envelope_box_K6`,
  `longcut`, `_K6` returned **no producer**. The names look like ad-hoc scratch
  output from a session, not a maintained script. Treat them as orphaned evidence:
  they prove *something* rendered waves once, but the producing code is not in the
  tree.

---

## 7. WHAT IS MISSING

| Piece | State |
|---|---|
| **1. Solve at a single chosen frequency** | **IMPLEMENTED** — but in `emfit`, not openEMS. `evidence/termination/run_build_A.py` + `emfit/sparams.py`; the tone is the CW bin and the run's own `--nsteps`/`--n-line` control it. openEMS solve-at-frequency: **AUTHORED, NEVER RUN** (`docker/openems/build_A_referee.py:19-24`). |
| **2. Field dump on a chosen cut plane** | **IMPLEMENTED** — X-cut planes named via `xcut_near_mm`/`xcut_far_mm` (`emfit/config.py:83-84,229-242`), Y-cut via the `ez_ycut` frame family (`scripts/run_reference_sim.py:486`), written by `emfit/studies.py:2341`. |
| **3. Render to a still image** | **PARTIAL** — matplotlib Agg rendering lives inside `scripts/export_playback_video.py` (frames are rendered, then piped to ffmpeg rather than saved as PNG). No maintained script produces a waves *still*; the two `waves_*_longcut.png` files have **no producer in the tree**. |
| **4. Animate to GIF** | **PARTIAL** — `PillowWriter` GIF code exists (`emfit/animate.py:189-231`, `emfit/studies.py:973-1012`) but is wired to the RCS/antenna midplane study (`rcs-animation.gif`, `midplane-ez-steady-state.gif`), **not** to a microstrip/notch field dump. The microstrip animation path that exists (`export_playback_video.py`) writes **MP4 only**. **No `.gif` file exists on disk** anywhere under `artifacts/`. |
| **5. The stub notch itself** | **DOES NOT EXIST** — zero `notch` hits in `emfit/`, `scripts/`, `server/`. `structures.json` has no geometry. The only "stub" is a quarter-wave *network load* (`server/poc_app.py:6345-6347`, `emfit/netlist.py:684`), not a shunt tuning stub cut into the line. |
| **6. openEMS as the engine** | **DOES NOT EXIST in this container** — no binary, no CSXCAD module, no `trame`/`vtk` for the viewer that would show it. |

### The one-line answer to the question that was actually asked

**Is there a working FDTD solver reachable from this container?** Yes — but it is
**`emfit`, the repo's own pure-Python/-numpy solver, not openEMS.** The single
command that runs one solve for one structure is:

```
python3 evidence/termination/run_build_A.py --load-ohm 50 --n-line 64 --nsteps 2400 \
    --out artifacts/my_run.json [--dump-fields] [--vis-dump artifacts/my_vis.npz]
```

(`evidence/termination/run_build_A.py:3960` starts that parser; `--out` at `:3978`,
`--load-ohm` at `:3992`, `--n-line` at `:3987`, `--nsteps` at `:4118`,
`--dump-fields` at `:4158`, `--vis-dump` at `:4170`.)
Wrapped by `python3 scripts/run_reference_sim.py` for the volume-dump case
(`scripts/run_reference_sim.py:542`).
**openEMS is NOT reachable here** — it needs `docker build -t openems:bookworm
docker/openems` (`docker/openems/README.md:13`), which needs docker, which this
container does not evidence.

**Bottom line.** A stub-notch field image/GIF is *not* runnable end-to-end here as
described. The emfit stack can solve and dump cut planes (pieces 1–2), and a
matplotlib+ffmpeg exporter can turn a dumped plane into MP4 (piece 3 partially,
piece 4 in the wrong format). What is absent is (i) any notch geometry, (ii) any
maintained still-image producer, and (iii) openEMS + a GUI viewer.
