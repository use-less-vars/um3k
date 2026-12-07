---
status: current
layer: root
pinned_commit: ac89c4fb98e9240ea90b60831c5289a76ee62e6a
pinned_at: 2026-12-07
byte_budget: 20480
last_verified: 2026-12-07
reads_when: when you are about to drive openEMS from Python on the host box, or to cite an openEMS API call, port class or solver step run
supersedes: null
superseded_by: null
---

# openEMS 0.37 Python API — operator manual

What this is: how to drive the openEMS FDTD solver from Python 3.12 on the host box, the way this
repository actually drives it. Every non-obvious claim carries a `file:line` citation; anything that
could not be checked from inside this container is under UNVERIFIED. The only driver is
`temp/sheet-large/host_runs/openems_bench.py`, which is HOST-ONLY: `temp/` is gitignored, the file is not
in this repository, and a `find` over the host on 2026-12-07 returns nothing, so it is unrecoverable.
Claims that rested on it are kept and labelled HOST-ONLY. Citation roots are the repository root.

## 1. Which interpreter, and why it matters

The bindings are a compiled, prefix-installed package on the host, not a container dependency:
`logs/openems_env_check.log:1` records `CSXCAD /opt/openems/lib/python3.12/dist-
packages/CSXCAD/__init__.py` and `:2` records `openEMS import ok`. So: CPython 3.12, dist-packages under
`/opt/openems`. Nothing in this container can import it, and the HOST-ONLY driver's docstring states
plainly that it has never been executed here — this box kills a process after a few seconds and one run
is minutes to hours.

The import triple, in this order, is HOST-ONLY (the driver's `:181-183` as banked; unverifiable here, the
logs record run output only, never an import): `from CSXCAD import ContinuousStructure`, `from openEMS
import openEMS as openems_mod`, `from openEMS.ports import MSLPort`. Order matters because
`infra/openems/reference/__init__.py:7` does `import CSXCAD` first, so a broken CSXCAD surfaces as a
CSXCAD ImportError even when you only wanted openEMS; that file (`:19`) re-exports only the solver
class, so port classes come from `openEMS.ports` directly.

Version: `infra/openems/reference/__init__.py:9-17` reads `__version__` from `importlib.metadata` and
falls back to `infra/openems/reference/__fallback_version__.py:1` (`'0.37.0'`) — which is why the tree
calls it 0.37. Print `openEMS.__version__` on the host before quoting a version.

To find the installed tree, read `openEMS.ports.__file__`, which the probe run recorded as
`/opt/openems/lib/python3.12/dist-packages/openEMS/ports.py` (`logs/openems_probe7.log:60`);
`dir(openEMS.ports)` at `logs/openems_probe7.log:61` lists `C0`, `CheckNyDir`, `MSLPort`, `LumpedPort`,
`Port`, `UI_data`, `utilities` and the other port classes.

Ports hang off the *solver*, not off CSXCAD: `dir(fdtd)` with 'Port' gives the nine `AddXxxPort` methods
(`logs/openems_probe7.log:58`), while `dir(CSXCAD)` with 'Port' is empty (`:59`) and `CSXCAD.MSLPort` is
reported ABSENT (`:57`).

## 2. The minimum working skeleton

Runnable on the host. Calls marked `# VERIFY` are unproven here (§UNVERIFIED); the rest are read off
`openEMS.pyx` and `ports.py` in the reference subset.

```python
import os
import numpy as np
from CSXCAD import ContinuousStructure           # bench:181
from openEMS import openEMS as oems              # bench:182

h, w, x_end, cell = 0.0016, 0.0032, 0.045, 0.0016 / 6      # bench log:45
CSX = ContinuousStructure()                                # bench:389
sub = CSX.AddMaterial("substrate", epsilon=4.4)            # bench:602
sub.AddBox(start=[0.0, -0.02, 0.0], stop=[x_end, 0.02, h])
CSX.AddMetal("ground").AddBox(start=[0.0, -0.02, 0.0], stop=[x_end, 0.02, 0.0])   # bench:604
strip = CSX.AddMetal("strip")                              # bench:611 -- keep the OBJECT
strip.AddBox(start=[0.0, -w / 2, h], stop=[x_end, w / 2, h])       # bench:618

mesh = CSX.GetGrid()                                       # bench:625
mesh.SetDeltaUnit(1.0)                                     # bench:626, 1 unit = 1 m
mesh.AddLine("x", np.arange(0.0, x_end + cell / 2, cell))   # bench:628
mesh.AddLine("y", np.arange(-0.02, 0.02 + cell / 2, cell))  # bench:629
mesh.AddLine("z", np.arange(0.0, 0.0088 + cell / 2, cell))  # bench:630
# duplicate lines are refused by CSXCAD: union them as unique(round(x, 12)) (bench:198, 200)

fdtd = oems(NrTS=200000, EndCriteria=1e-5)      # openEMS.pyx:77-112, bench:401
fdtd.SetCSX(CSX)                                # openEMS.pyx:523; without it: "CSX is not set!"
fdtd.SetBoundaryCond(['PML_6', 'PML_6', 'PML_6', 'PML_6', 'PEC', 'PEC'])   # SIX, not 8
fdtd.SetGaussExcite(0.5 * 12e9, 0.5 * 12e9)     # openEMS.pyx:257, bench:578
# no SetPML() exists in 0.37: the absorber is requested through the 'PML_6' strings above

p1 = fdtd.AddMSLPort(1, strip, [0.008, -w / 2, h],
                     [0.008 + cell, w / 2, 0.0], "x", "z", excite=1)      # openEMS.pyx:425
p2 = fdtd.AddMSLPort(2, strip, [0.0330666667, -w / 2, h],
                     [0.0330666667 - cell, w / 2, 0.0], "x", "z", excite=0)
# axis only, never "-x": the direction is the sign of (stop - start) (ports.py:325, bench:291)
# z must differ too: strip top = h, ground = 0 (ports.py:327-328, bench:302-303)
# excite= is the ONLY drive: ports.py:401-408 adds the excitation inside the constructor

sim = os.path.abspath("openems_out/sim_c4.8mm_dielectric")   # absolute, see section 7
os.makedirs(sim, exist_ok=True)                              # bench:679-680
fdtd.Run(sim, cleanup=False, verbose=2)                      # openEMS.pyx:655, 694

freq = np.unique(np.concatenate([np.linspace(1e6, 12e9, 801), [6e9]]))   # bench:702
for port in (p1, p2):
    port.CalcPort(sim, freq)                                 # ports.py:186, bench:704
inc = np.asarray(p1.uf_inc, dtype=complex)                   # bench:705
keep = np.abs(inc) > 1e-6 * float(np.max(np.abs(inc)))        # bench:706
s11 = np.asarray(p1.uf_ref, dtype=complex) / inc              # bench:711, ports.py:196-197
s21 = np.asarray(p2.uf_ref, dtype=complex) / inc              # bench:712
```

## 3. Gotchas that actually bit us

| symptom (verbatim where quoted) | cause | fix |
| --- | --- | --- |
| `Exception: AddMSLPort: CSX is not set!` | the solver holds no geometry link (`openEMS.pyx:433-434`) | `fdtd.SetCSX(CSX)` before any `AddXxxPort` (`openEMS.pyx:523`); `AddExtension()` does not set it (`bench:402-404`) |
| `Exception: Invalid boundary condition size!` | the docstring says `(8,)` but the code demands `len(BC)==6` (`openEMS.pyx:323` vs `:325-327`, echoed at `logs/openems_probe7.log:33-46`) | pass exactly six entries, e.g. `['PML_6','PML_6','PML_6','PML_6','PEC','PEC']` |
| `AttributeError: SetPML` | 0.37 has no `SetPML`; `openEMS.pyx` has no such method, only `SetBoundaryCond` | request the absorber as the `'PML_n'` string form (`openEMS.pyx:335-338`); accepted candidate 0 at `logs/openems_bench_run1.log:33` |
| `Exception: Start coordinate must not be equal to stop coordinate` | `(start != stop).all()` is required (`ports.py:327-328`) | give the propagation axis a one-cell offset (`bench:303`) |
| `Exception: Excitation direction must not be equal to propagation direction` | `exc_ny != prop_ny` (`ports.py:331-332`) | pass an orthogonal axis, e.g. `prop_dir='x'`, `exc_dir='z'` |
| `Exception: At least 5 lines in propagation direction required!` | the port needs 6+ mesh lines along its axis (`ports.py:352-354`) | refine the mesh around the port |
| `ValueError: port 1: a probe named "port_ut_1A" already exists ...` | probe files are named after the probe, so duplicate names corrupt each other (`ports.py:122-128`) | unique `port_nr`, or a distinct `PortNamePrefix` |
| `Exception: Unable to enable port! No excitation found!` | a port built with `excite=0` cannot be switched on later (`ports.py:149-150`) | create it with `excite=1` |
| `Exception: Port Z_ref should not be None!` | `CalcPort` ran for a class that never set `Z_ref` (`ports.py:215`) | pass `ref_impedance=` explicitly (`ports.py:213-214`) |
| `Warning: Unused primitive (type: Box) detected in property: strip!` | openEMS dropped a box that spans no cell interior (`logs/openems_bench_run1.log:127-130`) | check the sheet sits on a mesh line; not proven fatal (§UNVERIFIED) |
| `AssertionError: Unknown keyword arguments` from the constructor | `__cinit__` accepts only its listed kwargs (`openEMS.pyx:77-112`) | use `NrTS`, `EndCriteria`, `MaxTime`, `OverSampling`, `TimeStep`, ... only |

## 4. Geometry and units

Everything is in metres and the drawing unit is set to 1.0 (`bench:626`), which is what makes `h =
0.0016` mean 1.6 mm. The port code reads the same unit back for its spatial derivatives through
`self.CSX.GetGrid().GetDeltaUnit()` (`ports.py:436`, also `:223` for `ref_plane_shift`).

The FIT side fixes the discretisation: cell = h / n_sub = 0.0016 / 6 = 0.000266667 m
(`logs/openems_bench_run1.log:45`). Port planes are snapped onto that mesh before use — 8.0 mm is
exactly 30 cells, 33.0 mm is 123.75 cells so port 2 lands at 124 cells = 33.0667 mm, and `beta`/`alpha`
divide by the actual separation 25.0667 mm, not the nominal 25 mm (`bench:381-386`, `bench:45`).

Port geometry has three separate roles for the same triplet (`bench:294-303`): the propagation-axis
delta sets the direction (its sign, `ports.py:325`) *and* the measurement plane, which sits at half that
delta from `start` (`ports.py:337`); the excitation-axis delta is the strip-to-ground span the voltage
probes read; and the metal patch itself has the excitation axis flattened (`ports.py:349`), so the z
extent never reaches the metal.

Each `MSLPort` creates three voltage probes `port_ut_<nr>A|B|C` (`ports.py:366-380`) and two current
probes `port_it_<nr>A|B` (`ports.py:382-399`); the run log confirms exactly ten probes for two ports
(`logs/openems_bench_run1.log:117-126`). The middle voltage probe is the measurement plane and the
current is the average of the two (`ports.py:426-433`).

## 5. Reading the output

Setup banner: `FDTD simulation size: 170x91x36 --> 556920 FDTD cells`
(`logs/openems_bench_run1.log:105`), `FDTD timestep is: 1.70398e-13 s; Nyquist rate: 244 timesteps
@1.20258e+10 Hz` (`:106`), excitation length 2803 timesteps (`:107`), cap 200000 = 71.35 excitation
lengths (`:108`).

Absorbers: four uniaxial PML extensions, one per lateral wall, ranges `[0,0,0]-[6,90,35]`,
`[163,0,0]-[169,90,35]`, `[7,0,0]-[162,6,35]`, `[7,84,0]-[162,90,35]`
(`logs/openems_bench_run1.log:91-102`) — 6 cells on ±x and ±y and none in z, because the z boundaries
are PEC (`:33`). Priority order is printed next (`:110-115`).

During the run: end-criteria evaluated every 244 timesteps (`:132`), thread count autotuned 1 → 2 → 3 →
2 and settled at two (`:133-140`), and progress lines of the form `[@        4s] Timestep: 1342 ||
Speed: 183.3 MC/s (3.039e-03 s/TS) || Energy: ~4.23e-13 (- 0.00dB)` (`:134`).

End of run: `Time for 200000 iterations with 556920.00 cells : 585.80 sec` (`:283`) and `Speed: 190.14
MCells/s` (`:284`) — cells × steps / time. A cap reached before the criterion is announced (`:281-282`):
not an error, but the S-parameters are truncated. When no criterion line is found the driver writes `n/a
(openEMS logged no criterion line in %s)` (`bench:695`).

## 6. Port post-processing

`CalcPort(sim_path, freq, ref_impedance=None, ref_plane_shift=None, signal_type='pulse')`
(`ports.py:186`) reads the probe files out of `sim_path` (`ports.py:212` → `ReadUIData` `ports.py:152` /
`:419`) and splits total into incident and reflected (`ports.py:230-233`). The first argument is the
*directory*, not the solver object (`bench:704`). `freq` must be an array: `ReadUIData` applies
`utilities.DFT_time2freq` per probe (`ports.py:27`, `:52`).

`Z_ref` for an `MSLPort` is not a number: `ReadUIData` sets `self.Z_ref = np.sqrt(Et*dEt/(Ht*dHt))`
(`ports.py:447`). Two consequences. First, the `Z_ref is None` guard (`ports.py:215`) passes. Second,
the time-domain incident/reflected series are built only `if type(self.Z_ref) in [int, float]`
(`ports.py:235`), so an MSL port gives you `uf_*`/`if_*` in the frequency domain but no
`ut_inc`/`ut_ref`. Pass `ref_impedance=50.0` to force the scalar path (`ports.py:213-214`).

The library fixes only `s11 = port[0].uf_ref / port[0].uf_inc` (`ports.py:196-197`); the `s21`
convention is ours (`bench:711-712`, same incident spectrum for both). `MSLPort` also leaves its own
local estimators on the object — `beta = sqrt(-dEt*dHt/(Ht*Et))` with a sign fixup (`ports.py:441-443`)
and the `Z_ref` above — built from a three-probe derivative at the measurement plane
(`ports.py:437-439`). That estimator is closer to our FIT station fit than an S21 phase difference, so
the driver records both (`bench:725-729`, `bench:733-747`).

## 7. Diagnosing `port post-processing failed: FileNotFoundError`

Every case in the recorded run failed this way, for all four configurations plus both air controls
(`logs/openems_bench_run1.log:1034-1043`), e.g. `c4.8mm_dielectric: n/a -- port post-processing failed:
FileNotFoundError: [Errno 2] No such file or directory: 'temp/sheet-
large/host_runs/openems_out/sim_c4.8mm_dielectric/port_ut_1A'`. The same relative-path shape recurs in
the side-car writes, e.g. `could not write temp/sheet-
large/host_runs/openems_out/bench_c4.8mm_dielectric.json` (`logs/openems_bench_run1.log:285`, `:496`,
`:760`, `:1021`). The root cause is **not** proven by the log; the leading hypothesis, and the checklist
that would confirm or kill it:

1.The path is relative while the run used a relative `--out-dir`. `Run()` converts its own argument with
  `os.path.abspath` (`openEMS.pyx:689`), calls `os.chdir(sim_path)` (`:694`) and never restores the old
  directory — so every later relative path resolves *inside* `sim_path`. Print `os.getcwd()` before and
  after `Run`. 2. `CalcPort` does no such conversion: it joins whatever it is given with the probe file
  name (`ports.py:186`, `:212`). Pass `os.path.abspath(...)` to both (`bench:679`, `bench:704`). 3.
  Confirm the probes exist in that directory: `port_ut_1A|B|C`, `port_it_1A|B` (`ports.py:366-399`,
  `logs/openems_bench_run1.log:117-126`). If they are absent, the run never wrote them — check that
  `Run` reached `Running FDTD engine...` (`logs/openems_bench_run1.log:131`) rather than returning
  early. 4. Confirm `cleanup=False`: `cleanup=True` deletes `port_ut*` and `port_it*` from `sim_path`
  before running, by name pattern (`openEMS.pyx:622-637`). 5. Confirm nothing else changed directory
  between `Run` and `CalcPort` — `Run` itself raises `RuntimeError: Current working directory is
  different from sim_path` if it is not the one it set (`openEMS.pyx:697-699`). 6. Re-run one case with
  an absolute `--out-dir` and a printed `os.getcwd()` pair. If the error disappears, the chdir
  explanation holds; if it persists, the probes were never written and the problem is upstream of post-
  processing.

## 8. Running long jobs

Do not attempt these in the container: the HOST-ONLY driver records that the container kills a process
after a few seconds and that the box takes minutes to hours, so the script has never run here. Budget
from the measurements: 200000 steps over 556920 cells took 585.80 s
(`logs/openems_bench_run1.log:283`); 388.08 s for the same cell count on another case (`:494`);
924120-cell cases took 610.68 s (`:758`) and 595.47 s (`:1019`). Cost is cells × steps, at roughly
190–310 MCells/s (`:284`, `:1020`).

Both stop conditions go in the constructor: `oems(NrTS=200000, EndCriteria=1e-5)` (`openEMS.pyx:77-112`;
CLI defaults at `bench:879-903`). Engine options are passed through `Run(**kw)`, dashes replaced by
underscores — `verbose`, `numThreads`, `engine`, `disable_dumps`, `dump_statistics`, ...
(`openEMS.pyx:665-687`). `setup_only=True` builds the mesh and prints the banner without running
(`openEMS.pyx:655-660`, `:705-707`).

Before spending hours, do a bindings-only dry run: the driver's `--probe-only` path validates every call
and exits before `Run()` (`bench:683-685`, `logs/openems_probe7.log:111`), which is how the signatures
in section 1 were obtained.

## 9. openEMS vs our FIT: the cross-check contract

Stated in the summary table: openEMS `beta`, `eps_eff` and `alpha_oms` against the FIT reference 230.633
rad/m and 3.5656, tolerances 1 % on `beta` and `eps_eff` and a factor of 2 on `alpha`
(`logs/openems_bench_run1.log:1022-1031`, `:1045`). The FIT `alpha` of 0.4 /m is an upper bound from the
discrete energy budget, not a measurement, so an openEMS value below it is consistent and one near 0.2
/m settles the candidate (`:1029`, `:1046`). The two absorbers are deliberately *not* made to agree,
because a second code that agrees by construction proves nothing (`:34`); only guided-mode quantities
are compared, at the same tone and clearance, using the snapped separation of 25.0667 mm
(`bench:381-386`).

An air-filled case is the control: `eps_r = 1` must give `eps_eff ≈ 1` and `alpha ≈ 0`, and it is run
automatically unless `--no-air-check` is given (`bench:919-922`;
`logs/openems_bench_run1.log:1042-1043`). Internal consistency is gated on `1 - |s11|^2 - |s21|^2`, and
`eps_eff` outside 1..20 is annotated as untrustworthy rather than dropped (`bench:711-720`, `:748-751`,
`:805-806`).

A comparison where either side prints `n/a` is a failure, not a pass: in the recorded run the whole
openEMS column is `n/a` (`logs/openems_bench_run1.log:1027-1031`), so that run delivered no cross-check
at all — it measured the box, the timing, and the binding surface, nothing more.

## UNVERIFIED

- `/workspace/logs/ports_mslport.txt` and `/workspace/logs/ports_calcport.txt` do not exist; `logs/`
  holds only `openems_bench_run1.log`, `openems_env_check.log`, `openems_probe7.log`. Every ports.py
  claim above therefore comes from `infra/openems/reference/ports.py` (1576 lines), an upstream copy of
  `ports.py`, not from a dump of the installed build. - `/opt/openems` does not exist in this container,
  so the installed dist-packages could not be read. The probe log's `openEMS.ports.__file__`
  (`logs/openems_probe7.log:60`) is the only evidence of the installed path, and nothing proves the
  installed `ports.py` is byte-identical to the reference copy. - `CheckNyDir` rejecting `'-x'`:
  `CheckNyDir` is imported at `ports.py:22` from `CSXCAD.Utilities`, which is absent from the reference
  subset, so the rejection is asserted only by our driver's comment (`bench:291`) and by our practice —
  not by source. - `CSRectGrid` itself (`mesh.AddLine`, `mesh.SetDeltaUnit`) is not in the reference
  subset; the calls appear in use at `bench:626-630` and indirectly in `CSXCAD.pyx:314-338`
  (`DefineGrid` calls `grid.SetLines` / `grid.SetDeltaUnit`). Signatures unverified. - `ports.pyx` could
  not be inspected: `logs/openems_probe7.log:78` records that it is not derivable from
  `openEMS.ports.__file__`. - The `0.37` in the title rests on `__fallback_version__.py:1`, not on a
  printed `openEMS.__version__`; no log records the metadata version. - The `Unused primitive` warnings
  (§3) are recorded verbatim, but whether they are harmless for a zero-thickness sheet was not
  established. - The section 7 root cause is a hypothesis: no log records the working directory at
  failure. - Thread autotuning (`logs/openems_bench_run1.log:133-140`) is not characterised as a lever.
