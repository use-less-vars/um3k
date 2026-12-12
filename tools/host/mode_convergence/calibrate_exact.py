#!/usr/bin/env python3
"""calibrate_exact.py -- absolute-error calibration on cases with an EXACT answer.

WHY
---
The converged microstrip number (~238 rad/m) sits ~1% above the Kirschning-
Jansen value 235.582678 rad/m.  Extrapolation-family arguments cannot settle a
1% disagreement; only the solver's own absolute error against a known answer
can.  This driver measures it, on the real ``build_geometry`` mesh and the real
``build_boundaries`` predicates -- only the permittivity changes.

TWO ANCHORS, because they answer different questions
----------------------------------------------------
A. UNIFORM FILL (``eps`` everywhere, both sides of z = hs), closures {open,
   pec_box}.  Exact answer by construction: a homogeneous cross-section
   supports a pure TEM mode between ground and strip, so

       beta = k0 sqrt(eps)   and   eps_eff = eps       (box- and mesh-exact)

   The discrete space contains that field EXACTLY (a constant y-directed field
   is a Whitney 1-form with coefficients = the edge y-projections), so the
   deviation from k0 sqrt(eps) measures the plumbing -- masks, assembly, the
   ``c D c^T`` elimination, the e_z reconstruction, the QZ solve -- and NOT the
   discretisation error of a curling mode.  That distinction is the point: it
   bounds how much of the real error can be blamed on the solve stack.

B. CURLING MODE -- TE10 IN A PEC BOX (``eps`` = 25 uniform, ``pec_box``).
   q(e_t) != 0, so this mode is NOT in the discrete space and DOES carry a
   genuine O((kh)^2) discretisation error.  Exact answer:

       beta^2 = k0^2 eps - (pi / W)^2      (W = box width, uniform-in-y mode)

   eps = 25 is chosen only so that TE10 propagates in a 6.4 mm box at 6 GHz
   (it needs k0 sqrt(eps) > pi/W), which keeps the box small enough for
   dx = 0.2 inside the 512 MiB container.  The strip is PEC in both closures
   and only its TANGENTIAL e_x edges are cut (``pec_edge_mask``: both
   endpoints on the SAME predicate), which this mode does not use, so the
   anchor is unaffected by it.

GUARD
-----
``solve_modes_mixed``'s mode guard rejects any candidate with
``eps_eff >= eps_max - 1e-6``.  Anchor A's exact mode has ``eps_eff == eps_max``
identically, so the guard rejects the physically correct answer; both anchors
are therefore solved with ``guard=False`` and the guard's verdict on the chosen
mode is reported per case (``guard_would_reject``).

THE GAP
-------
Every case also records the energy-weighted permittivity.  With a uniform fill
``eps_weighted == eps`` by construction, so the ``eps_eff``-vs-weighted gap
there is pure numerical content -- which is what the gap in the real runs is.

No file under ``emfit/`` is edited.  Nothing here is a new physics case: these
meshes are the small-box ones, seconds each.

    python3 tools/host/mode_convergence/calibrate_exact.py [--quick]
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import run_mode_convergence as R                          # noqa: E402  (bootstraps emfit)
from emfit import mode2d                                   # noqa: E402

C0 = R.C0
K0 = 2.0 * math.pi * R.F_GHZ * 1e9 / C0                    # 6 GHz vacuum wavenumber

BOX_W_MM = 6.4
BOX_H_MM = 2.4
CAL_EPS = (1.0, 2.0, 4.4)          # anchor A permittivities (dx = 0.4)
CAL_EPS_FINE = (4.4, 1.0)          # anchor A at dx = 0.2
CURLING_EPS = 25.0                 # anchor B: TE10 propagates in 6.4 mm at 6 GHz

OUT_JSON = os.path.join(R.REPO, "artifacts", "exact_calibration.json")


def say(msg):
    sys.stdout.write(str(msg) + "\n")
    sys.stdout.flush()


def exact_tem(eps_u):
    return K0 * math.sqrt(eps_u)


def exact_te10(eps_u, width_m):
    """beta^2 = k0^2 eps - (pi/W)^2, the uniform-in-y TE10 of a PEC box."""
    sq = K0 * K0 * eps_u - (math.pi / width_m) ** 2
    return (math.sqrt(sq) if sq > 0.0 else float("nan")), sq


def make_cal_spec(closure, eps_u, dx_mm):
    spec = R.make_spec(closure, BOX_W_MM, BOX_H_MM, dx_mm)
    spec["eps_r"] = float(eps_u)
    return spec


def solve(spec, eps_u):
    """One calibration solve, unguarded, plus the energy-weighted permittivity."""
    geo = R.build_geometry(spec, uniform_eps=eps_u)
    mesh = geo["mesh"]
    t0 = time.time()
    mode = mode2d.solve_modes_mixed(
        mesh, K0, sigma=1.0,
        eps_r=geo["eps_fun"], mu_r=1.0,
        boundaries=geo["boundaries"], k=8, dense=None, guard=False)
    wall_s = time.time() - t0

    eps_max = float(eps_u)
    rec = {
        "beta": float(mode.beta), "beta_sq": float(mode.beta_sq),
        "eps_eff": float(mode.eps_eff), "residual": float(mode.residual),
        "n_dof": int(mode.n_dof), "n_pec": int(mode.n_pec),
        "curl_abs": R.curl_abs(mode),
        "guard_would_reject": bool(mode.eps_eff >= eps_max - 1e-6),
        "wall_s": wall_s,
        "candidates": [(float(b2), float(e)) for b2, e in mode.candidates],
    }
    try:
        split = R.energy_split(spec, geo, mode, eps_sub=eps_u, eps_air=eps_u)
        rec["eps_weighted"] = float(split["eps_weighted"])
        rec["gap_rel"] = rec["eps_eff"] / rec["eps_weighted"] - 1.0
        rec["qf"] = {k: v for k, v in split.items() if k != "eps_weighted"}
    except Exception as exc:                              # never lose a solve
        rec["eps_weighted"] = float("nan")
        rec["gap_rel"] = float("nan")
        rec["split_error"] = "%s: %s" % (type(exc).__name__, R.truncate(exc, 160))
    rec["n_candidates"] = len(rec["candidates"])
    return rec


def nearest_candidate(cands, target_sq):
    """(beta, beta_sq, index) of the candidate closest to ``target_sq``."""
    if not cands:
        return float("nan"), float("nan"), -1
    arr = np.array([c[0] for c in cands], dtype=float)
    i = int(np.argmin(np.abs(arr - target_sq)))
    b2 = float(arr[i])
    return (math.sqrt(b2) if b2 > 0 else float("nan")), b2, i


def main(argv=None):
    quick = "--quick" in (argv if argv is not None else sys.argv[1:])
    rows = []
    say("k0 = %.9f rad/m   box = %.1f x %.1f mm   f = %.1f GHz"
        % (K0, BOX_W_MM, BOX_H_MM, R.F_GHZ))
    say("")

    # ---------------- anchor A: uniform fill, exact TEM --------------------
    plan = []
    for closure in R.CLOSURES:
        for e in CAL_EPS:
            plan.append((closure, e, 0.4))
    if not quick:
        for closure in R.CLOSURES:
            for e in CAL_EPS_FINE:
                plan.append((closure, e, 0.2))

    say("### anchor A -- uniform fill, exact TEM (beta = k0 sqrt(eps))")
    say("")
    say("| eps_r | closure | dx mm | n_dof | beta_measured | beta_exact | err % "
        "| eps_eff | eps_wtd | gap | guard_rejects | wall s |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for closure, e, dx in plan:
        spec = make_cal_spec(closure, e, dx)
        rec = solve(spec, e)
        b_ex = exact_tem(e)
        rec.update({"anchor": "tem", "eps_u": e, "closure": closure,
                    "dx_mm": dx, "beta_exact": b_ex,
                    "err_pct": 100.0 * (rec["beta"] / b_ex - 1.0),
                    "key": "tem__eps%g__%s__dx%gmm" % (e, closure, dx)})
        rows.append(rec)
        say("| %.1f | %s | %.1f | %d | %.6f | %.6f | %+.3e | %.9f | %.9f | %+.2e | %s | %.2f |"
            % (e, closure, dx, rec["n_dof"], rec["beta"], b_ex, rec["err_pct"],
               rec["eps_eff"], rec["eps_weighted"], rec["gap_rel"],
               "YES" if rec["guard_would_reject"] else "no", rec["wall_s"]))

    # ---------------- anchor B: TE10 in a PEC box --------------------------
    say("")
    say("### anchor B -- TE10 curling mode, eps_r = %.0f uniform, pec_box, "
        "exact beta^2 = k0^2 eps - (pi/W)^2" % CURLING_EPS)
    say("")
    say("| closure | dx mm | n_dof | TEM err % | TE10 beta_measured "
        "| TE10 beta_exact | TE10 err % | TE10 idx | wall s |")
    say("|---|---|---|---|---|---|---|---|---|")
    for dx in ((0.4,) if quick else (0.4, 0.2)):
        spec = make_cal_spec("pec_box", CURLING_EPS, dx)
        geo = R.build_geometry(spec, uniform_eps=CURLING_EPS)
        width_m = geo["ly"]
        b_ex, sq_ex = exact_te10(CURLING_EPS, width_m)
        rec = solve(spec, CURLING_EPS)
        b_me, _, idx = nearest_candidate(rec["candidates"], sq_ex)
        rec.update({"anchor": "te10", "eps_u": CURLING_EPS, "closure": "pec_box",
                    "dx_mm": dx, "width_m": width_m,
                    "beta_exact": b_ex, "beta_measured": b_me,
                    "err_pct": 100.0 * (b_me / b_ex - 1.0),
                    "tem_err_pct": 100.0 * (rec["beta"] / exact_tem(CURLING_EPS) - 1.0),
                    "key": "te10__eps25__pec_box__dx%gmm" % dx})
        rows.append(rec)
        say("| pec_box | %.1f | %d | %+.3e | %.6f | %.6f | %+.4f | %d | %.2f |"
            % (dx, rec["n_dof"], rec["tem_err_pct"], b_me, b_ex,
               rec["err_pct"], idx, rec["wall_s"]))

    # ---------------- summary --------------------------------------------
    def band(anchor, dx):
        vals = [r["err_pct"] for r in rows
                if r.get("anchor") == anchor and abs(r["dx_mm"] - dx) < 1e-9]
        if not vals:
            return None
        return min(vals), max(vals)

    say("")
    say("### measured bias (percent of exact beta)")
    for anchor in ("tem", "te10"):
        for dx in (0.4, 0.2):
            bb = band(anchor, dx)
            if bb:
                say("  %-5s dx=%.1f mm : %+.3e .. %+.3e  (%d case(s))"
                    % (anchor, dx, bb[0], bb[1], len([
                        r for r in rows if r.get("anchor") == anchor
                        and abs(r["dx_mm"] - dx) < 1e-9])))

    say("")
    say("total wall: %.1f s over %d solves"
        % (sum(r["wall_s"] for r in rows), len(rows)))
    payload = {"k0": K0, "box_wh_mm": [BOX_W_MM, BOX_H_MM], "cases": rows,
               "generated_by": "tools/host/mode_convergence/calibrate_exact.py"}
    try:
        os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
        tmp = OUT_JSON + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(payload, fh, indent=1, sort_keys=True)
        os.replace(tmp, OUT_JSON)
        say("wrote %s" % OUT_JSON)
    except Exception as exc:
        say("artifact write failed: %s: %s" % (type(exc).__name__, exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
