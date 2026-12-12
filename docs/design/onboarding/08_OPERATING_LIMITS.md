# 08 — Operating Limits

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** This file is the physical envelope of the machine that
produced this pack — the time, memory, CPU and container capacity any single task
here actually gets, the tools that are missing, and the two commands that start
the application. It matters because an outside reader asked to plan work on this
repo will otherwise propose things this machine cannot run.

---

## 1. The honest status of these numbers

Almost every number below was measured on the host by the agent platform that
produced this pack. **None of it is written down anywhere in the repository.**
A reader who searches the tree for a resource budget will not find one, and
nothing in the tree will *notice* if these numbers change. Each is therefore
tagged `[BRIEFING]`: handed to the author, not re-read from a file.

That asymmetry is itself a finding worth stating plainly: **this project
documents its physics meticulously and its own runtime not at all.** Sections
02 and 04 of this pack contain dB figures with named mesh, step count and
timestep; there is no equivalent table for the machine. Treat the numbers here
as the pack's softest layer.

## 2. The compute envelope

| Resource | Effective limit | Note |
|---|---|---|
| Wall clock per command | ~120 s `[BRIEFING]` | hard cut; long studies do not fit |
| Wall clock per worker turn | ~120 s `[BRIEFING]` | a full author-and-verify pass barely fits |
| Memory | 512 MiB cgroup `[BRIEFING]` | a *requested* limit is ignored |
| CPU | 50,000 / 100,000 quota `[BRIEFING]` | half a core, not a whole one |
| Container slots | 6 of 6 in use `[BRIEFING]` | a wedged container blocks all work |

The consequence in plain English: **this is a laptop-class budget, not a
workstation.** Nothing in this repository was ever tuned for throughput, and no
proposal that assumes parallelism, worker pools, or large in-memory arrays is
runnable here as written. A single dense covariance matrix, a batch sweep, or a
"run the suite in 16 shards" plan all fail on the same wall.

## 3. What that means for the numbers in `02_PHYSICS_ROADMAP.md`

The envelope and the physics meet at three places.

- **The eigensolver stops at 3000 unknowns.** `max_dense` defaults to 3000
  (emfit/eigen.py:122) and the solve raises `NotImplementedError` when the free
  edge count exceeds it (emfit/eigen.py:176). This is a deliberate cap, not a
  bug: above it the gradient null space would need ARPACK deflation that is
  not implemented.
- **Dense cost is brutal above that.** A 40x40 dense solve takes 0.09 s; a 60x60
  solve takes 64 s (quoted in `02_PHYSICS_ROADMAP.md`). Roughly 700 s of that
  curve's growth would consume the whole per-command budget `[INFERRED]`.
- **Time-domain runs cap at 4000 nsteps.** A campaign longer than a few thousand
  steps does not finish inside one command.

So dense systems beyond ~3000 unknowns, and campaigns of many thousands of
steps, are **outside the envelope**. That is a *limit*, not a defect — and it is
why the roadmap is shaped around small, well-conditioned verification cases
rather than scale. Reading the constraint explains the roadmap; it does not
undermine it.

## 4. Tooling gaps that bite immediately

- **There is no `git` binary in a worker container.** You are in one now: `git`
  cannot be run at all. History must be read through whatever the harness
  exposes, never by shelling out.
- **The "host bash" escape hatch is disabled.** Container execution is the only
  route; there is no fallback shell with a fuller toolchain.
- **There is no EGL, OSMesa or Xvfb**, so headless GL rendering is unavailable.
  The practical effect: only a real call into `Plotter.render()` segfaults, so
  plotting code is effectively untestable here and its bugs are invisible to the
  suite. Section `03_KNOWN_BUGS.md` depends on this fact.
- **A default silently degrades your evidence.** `pyproject.toml` sets
  `addopts = "-q"` (pyproject.toml:70), so invoking `pytest -q` yields `-qq` and
  the summary line disappears. You still get exit codes; you lose the counts.
  It is a live example of a default that quietly removes the evidence a reader
  would use to judge a run.

## 5. How to start the thing

Neither UI is a packaged application. Neither has an installer.

**Primary UI** — from the repo root, with `PYTHONPATH` set to `.`:

```
PYTHONPATH=. python3 server/poc_app.py
```

It serves on http://127.0.0.1:8080/ and does **not** auto-open a browser; you
navigate there yourself. The port is deliberate: 8000 is reserved for the
agent's own service (server/poc_app.py:162-164).

**Second UI** — undocumented, reachable as a module:

```
python -m emfit serve
```

It listens on port 8010 (emfit/__init__.py:43).
