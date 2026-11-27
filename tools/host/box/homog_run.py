#!/usr/bin/env python3
"""THE ONE COMMAND: run the homogeneous-fill box, then check it against sqrt(4.4).

    python3 tools/host/box/homog_run.py                     # preflight, run, analyse
    python3 tools/host/box/homog_run.py --reuse             # analyse an existing dump
    python3 tools/host/box/homog_run.py --preflight-only    # just the kernel check

Order: (1) preflight, (2) skip the FDTD if --reuse and the npz exists,
(3) the copied driver's own entry point boxstudy.main(['--variant','homog',
'--npz-out',NPZ]) -- the run is NOT re-implemented here -- (4) homog_check's
main on the same npz, (5) the final HOMOG RESULT line, printed last.

The venv site-packages are found automatically (_bootstrap_site puts them on
sys.path at import, so PYTHONPATH is not required); preflight exits 2 if the
compiled kernel cannot be imported (emfit/evolve.py refuses to fall back).
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
for _p in (_HERE, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_NPZ = os.path.join(_ROOT, "temp", "sheet-large", "host_runs",
                           "dump_box_homog.npz")
REMEDY = ("export PYTHONPATH=%s/.venv/lib/python3.12/site-packages"
          % _ROOT)


def _bootstrap_site():
    """Put the venv site-packages on sys.path so PYTHONPATH is not needed."""
    cands = [p for p in (os.environ.get("PYTHONPATH") or "").split(":")
             if p.strip()]
    cands.append(os.path.join(_ROOT, ".venv", "lib", "python3.12",
                              "site-packages"))
    cands.extend(sorted(glob.glob(os.path.join(
        _ROOT, ".venv", "lib", "python*", "site-packages"))))
    cands.append(os.path.join(_ROOT, ".venv", "Lib", "site-packages"))
    for p in cands:
        p = os.path.abspath(p)
        if not os.path.isdir(p) or p in sys.path:
            continue
        sys.path.append(p)
        shown = p[len(_ROOT) + 1:] if p.startswith(_ROOT + os.sep) else p
        print("[bootstrap] + %s" % shown, flush=True)


_bootstrap_site()


def preflight(expect):
    """True iff the compiled kernel is importable. Never raises."""
    import platform
    print("[preflight] python %s" % platform.python_version(), flush=True)
    try:
        import numpy as np
        print("[preflight] numpy %s" % np.__version__, flush=True)
    except BaseException as exc:                                # noqa: BLE001
        print("[preflight] numpy IMPORT FAILED: %s: %s"
              % (type(exc).__name__, exc), flush=True)
        print("[preflight] REMEDY: %s" % REMEDY, flush=True)
        return False
    print("[preflight] repo root %s" % _ROOT, flush=True)
    print("[preflight] expect sqrt(eps_fill) = %.10g" % expect, flush=True)
    try:
        import emfit.evolve as E
    except BaseException as exc:                                # noqa: BLE001
        print("[preflight] emfit.evolve IMPORT FAILED: %s: %s"
              % (type(exc).__name__, exc), flush=True)
        print("[preflight] REMEDY: %s" % REMEDY, flush=True)
        return False
    try:
        import emfit_core as _kc
        print("[preflight] emfit_core module: %s"
              % (getattr(_kc, "__file__", None) or "?"), flush=True)
    except BaseException as exc:                                # noqa: BLE001
        print("[preflight] emfit_core module path UNAVAILABLE: %s: %s"
              % (type(exc).__name__, exc), flush=True)
    k = getattr(E, "_KERNEL", None)
    kpath = getattr(k, "__file__", None) if k is not None else None
    print("[preflight] emfit_core: %s (%s)"
          % (type(k).__name__ if k is not None else "none", kpath or "?"),
          flush=True)
    # The real engine identity lives in engine_report() (the module has no
    # STEP_ENGINE and the pybind11 kernel object has __name__, not name, so the
    # old two-getattr form always printed '?'). Purely informational: every
    # failure is swallowed so this line can never change the verdict.
    try:
        try:
            eng = str(E.engine_report()["step_engine"])
        except BaseException:                                   # noqa: BLE001
            eng = str(E._ACTIVE_STEP)
    except BaseException:                                       # noqa: BLE001
        eng = "?"
    print("[preflight] step engine: %s" % eng, flush=True)
    if k is None:
        print("[preflight] the kernel object is missing (emfit/evolve.py"
              " refuses to fall back)", flush=True)
        print("[preflight] REMEDY: %s" % REMEDY, flush=True)
        return False
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--npz", default=DEFAULT_NPZ, help="dump path (default %s)"
                   % DEFAULT_NPZ)
    p.add_argument("--npz-out", default=None, help="alias of --npz for the run")
    p.add_argument("--reuse", action="store_true",
                   help="skip the FDTD if the npz already exists")
    p.add_argument("--preflight-only", action="store_true",
                   help="only run the preflight: print PREFLIGHT: OK/FAIL and exit")
    p.add_argument("--expect", type=float, default=None,
                   help="exact beta/k0 (default sqrt(MS_EPS_R), fallback sqrt(4.4))")
    a = p.parse_args(argv)
    npz = os.path.abspath(a.npz_out or a.npz)

    import homog_check as C
    if a.expect is None:
        expect, _src = C._expect_default()
    else:
        expect = float(a.expect)

    ok = preflight(expect)
    print("PREFLIGHT: %s" % ("OK" if ok else "FAIL"), flush=True)
    if not ok:
        raise SystemExit(2)
    if a.preflight_only:
        return 0

    if a.reuse and os.path.exists(npz):
        print("[run] --reuse and %s exists (%d bytes): FDTD SKIPPED"
              % (npz, os.path.getsize(npz)), flush=True)
    else:
        if a.reuse:
            print("[run] --reuse given but %s does not exist: running" % npz,
                  flush=True)
        print("[run] boxstudy.main(['--variant','homog','--npz-out',%r])"
              % npz, flush=True)
        import boxstudy as B
        rc = B.main(["--variant", "homog", "--npz-out", npz])
        print("[run] boxstudy.main returned %r" % (rc,), flush=True)
        if rc not in (0, None):
            print("[run] the driver FAILED; not analysing a stale dump",
                  flush=True)
            return int(rc)
    if not os.path.exists(npz):
        print("[run] no dump at %s -- nothing to analyse" % npz, flush=True)
        return 2

    rc = C.main(["--npz", npz, "--expect", repr(expect), "--iy", "29"])
    print("[run] homog_check.main returned %r" % (rc,), flush=True)
    print("HOMOG RUN DONE: %s" % npz, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
