# tools/host -- host-side drivers, tracked here so they cannot vanish

`temp/` and `logs/` are **gitignored**: the originals can be edited or deleted
at any time, so these tracked copies are the record. If they disagree, this
directory wins until someone re-syncs deliberately.

    box/boxstudy.py        box-size study driver (variants base wide lid ms96 ms144 ms240 homog)
    box/trackA_energy.py   the production track-A runner boxstudy drives (imported as `T`)
    fit/portsolve3.py      global beta solver used to post-process the recorded V(x)

Source -> tracked copy, md5 prefix (12 hex):
| source (gitignored) | tracked copy | bytes | src md5 | copy md5 |
|---|---|---|---|---|
| `temp/sheet-large/host_runs/boxstudy.py` | `tools/host/box/boxstudy.py` | 24423 | 94ab18c5cb5b | c42eabe55ebd |
| `temp/sheet-large/host_runs/trackA_energy.py` | `tools/host/box/trackA_energy.py` | 61393 | eefb6e627c99 | eefb6e627c99 |
| `logs/portsolve3.py` | `tools/host/fit/portsolve3.py` | 26670 | 86989b4b3a18 | 86989b4b3a18 |
## What changed, and why

boxstudy.py (copy differs from its source on purpose):
1. `_ROOT = "/workspace"` replaced by `_repo_root(_HERE)`: walks up from the
   file until a dir with BOTH `emfit/__init__.py` and `solvefs/` (SystemExit
   otherwise). A tracked tool must not hardcode one checkout path.
2. New `_GEOM["homog"]`: production box (ny=60, nz=33) with `eps_top=4.4` and
   `eps_r=4.4`; `_resolve()` propagates `eps_top` (default 1.0 = no fill).
3. `_set_fill()` / `_mm`: sums the fill into the *callable* substrate before
   `material_matrices` runs (`np.where(arr > 1.0, arr, fill)` on the same
   array, one call). studies.py:3321 freezes m_eps into the compiled kernel,
   so a post-hoc eps edit would be silently ignored. Loud `[FILL]` banner and
   min/max print come from here; `S.material_matrices` is restored in `finally`.
4. `--fill-eps` CLI override, mirroring `--eps-r` (default None, positive check).
5. `_smoke()` iterates `sorted(_GEOM)` (it was a stale 4-name tuple) and
   arms/disarms the fill per variant.

trackA_energy.py, portsolve3.py: **byte-identical to their sources** (md5 match
above). trackA_energy resolves its own root as 4x dirname(__file__), which is
still /workspace from tools/host/box/; portsolve3.py does no sys.path work.

## How to run

    PYTHONPATH=/workspace/.venv/lib/python3.12/site-packages \
      python3 tools/host/box/boxstudy.py --smoke          # build-only, ~10 s
    PYTHONPATH=... python3 tools/host/box/boxstudy.py --variant homog --npz-out ...

PYTHONPATH is required (emfit/evolve.py refuses the Python fallback while an
unimportable `emfit_core` .so sits on disk). A filled box has an exact answer: beta/k0 = sqrt(4.4) = 2.0976176. The
closed-form reference `_banner` prints does NOT apply to it.
