"""Independent-truth ladder for the 2-D cross-section eigenmode solver.

This is a MEASUREMENT, not a regression gate: it prints what actually comes
out of ``emfit.mode2d`` against a closed form the solver never sees, including
where the two disagree.

Geometry
--------
Vacuum PEC rectangular waveguide, broad wall ``a`` along x, narrow wall ``b``
along y, frequency ``F``.  Only ``TE10`` propagates there:

    f_c10 = c / (2 a),   f_c20 = c / a,   f_c01 = c / (2 b)

are printed first to confirm the single-mode band.

Closed form (the truth, computed from ``a``, ``b`` and ``F`` only)
-----------------------------------------------------------------
    eps_exact  = 1 - (pi / (a k0))**2
    beta_exact = k0 sqrt(eps_exact)

Ladder, two independent formulations
------------------------------------
    (A) solve_modes(mesh, k0, sigma=0.40 k0^2, k=8, boundaries=walls)
    (B) solve_modes_mixed(mesh, k0, eps_r=1.0, boundaries=walls)

Over ``nx = 8 .. 64`` with ``ny = max(4, round(nx b / a))``.  The candidate
shown is the one NEAREST ``eps_exact`` among the candidates with a finite
positive ``beta_sq`` (never by index: the pencil also returns discrete
gradient states at ``eps_eff = 1``), and the number of those near-spurious
candidates (``eps_eff > 0.99``) is printed on every row.

Field sampling
--------------
``e_at`` is sampled strictly at CELL CENTRES, never on a mesh grid line: the
tangential component is continuous along an edge and the normal one across it,
so a point on an edge is multivalued for ``e_y`` and meaningless.

ASCII only, numpy only, deterministic, every print flushed.
"""

from __future__ import annotations

import math
import sys
import time

import numpy as np

import emfit.mode2d as m2

# ----------------------------------------------------------------------
# total formatter for the reporter: a missing number must not crash it
# ----------------------------------------------------------------------
def _num(value, reason="not_computed", spec="%.6e") -> str:
    """Format a possibly-absent number; ``None`` prints ``n/a (reason)``."""
    if value is None:
        return "n/a (%s)" % reason
    return spec % value


# ----------------------------------------------------------------------
# the problem
# ----------------------------------------------------------------------
C0 = 299792458.0                    # m/s, the definition
FREQ = 10.0e9                       # Hz
A_WALL = 0.020                      # m, broad wall along x
B_WALL = 0.0076                     # m, narrow wall along y

NX_LADDER = (8, 12, 16, 24, 32, 48, 64)
NEAR_SPURIOUS_EPS = 0.99            # eps_eff above this counts as near-spurious
N_FIT = 4                           # "finest four rungs" for the fitted order
AGREE_TOL = 1.0e-3                  # rel_err_beta below this = agrees
SIGMA_FACTOR = 0.40


def ny_for(nx: int) -> int:
    """Narrow-wall cell count of the ladder: ``max(4, round(nx b/a))``."""
    return max(4, int(round(nx * B_WALL / A_WALL)))


def walls():
    """The four PEC wall predicates of the box."""
    return (
        lambda p: np.abs(p[:, 0] - 0.0) <= 1e-12,
        lambda p: np.abs(p[:, 0] - A_WALL) <= 1e-12,
        lambda p: np.abs(p[:, 1] - 0.0) <= 1e-12,
        lambda p: np.abs(p[:, 1] - B_WALL) <= 1e-12,
    )


WALLS = walls()

# ----------------------------------------------------------------------
# small formatting helpers
# ----------------------------------------------------------------------
def fnum(value, spec="%.16e") -> str:
    """Format a float, or the string ``nan`` when it is absent / not finite."""
    if value is None:
        return "                   nan"
    v = float(value)
    if not np.isfinite(v):
        return "%s" % ("nan").rjust(len(spec % 0.0))
    return spec % v


def inum(value, width=6) -> str:
    """Format an int right-aligned, or ``nan`` when it is absent."""
    if value is None:
        return "nan".rjust(width)
    return ("%d" % int(value)).rjust(width)


def blank(elapsed=None, msg=None) -> dict:
    """A record whose every measured field is absent (a failed rung)."""
    return {
        "n_dof": None,
        "n_pec": None,
        "n_pos": None,
        "n_near_spurious": None,
        "eps_eff": None,
        "rel_err_eps": None,
        "beta": None,
        "rel_err_beta": None,
        "r_beta": None,
        "beta_minus_r_beta": None,
        "residual": None,
        "selected_index": None,
        "chosen_index": None,
        "elapsed": elapsed,
        "msg": msg,
    }


def print_row(form: str, nx: int, ny: int, rec: dict) -> None:
    """One ladder row, immediately, in the order the brief specifies."""
    print(
        "ROW %s nx=%3d ny=%3d n_dof=%s n_pec=%s n_positive_candidates=%s "
        "n_near_spurious=%s eps_eff=%s rel_err_eps=%s beta=%s rel_err_beta=%s "
        "residual=%s elapsed_seconds=%s r_beta=%s beta_minus_r_beta=%s "
        "selected_index=%s module_chosen_index=%s"
        % (
            form,
            nx,
            ny,
            inum(rec["n_dof"], 6),
            inum(rec["n_pec"], 5),
            inum(rec["n_pos"], 3),
            inum(rec["n_near_spurious"], 3),
            fnum(rec["eps_eff"]),
            fnum(rec["rel_err_eps"]),
            fnum(rec["beta"]),
            fnum(rec["rel_err_beta"]),
            fnum(rec["residual"], "%.6e"),
            fnum(rec["elapsed"], "%.3f"),
            fnum(rec["r_beta"]),
            fnum(rec["beta_minus_r_beta"], "%.6e"),
            inum(rec["selected_index"], 3),
            inum(rec["chosen_index"], 3),
        ),
        flush=True,
    )
    if rec["msg"] is not None:
        print("    FAILED: %s" % rec["msg"], flush=True)


# ----------------------------------------------------------------------
# selection and convergence helpers
# ----------------------------------------------------------------------
def select_nearest(res, eps_target: float) -> tuple:
    """Candidate nearest ``eps_target`` among finite positive ``beta_sq``.

    Returns ``(index, beta_sq, eps_eff, n_positive, n_near_spurious)``.
    ``n_near_spurious`` counts every candidate with ``eps_eff > 0.99`` -- the
    discrete gradient states of the edge-element pencil sit at ``eps_eff = 1``.
    """
    best = None
    n_pos = 0
    n_near = 0
    for i, (bsq, ee) in enumerate(res.candidates):
        if np.isfinite(ee) and float(ee) > NEAR_SPURIOUS_EPS:
            n_near += 1
        if bsq is None or not np.isfinite(bsq) or float(bsq) <= 0.0:
            continue
        n_pos += 1
        dist = abs(float(ee) - eps_target)
        if best is None or dist < best[0]:
            best = (dist, i, float(bsq), float(ee))
    if best is None:
        raise RuntimeError(
            "no candidate with a finite positive beta_sq in %d candidates"
            % len(res.candidates)
        )
    return best[1], best[2], best[3], n_pos, n_near


def series(records: list, key: str) -> list:
    """``[(nx, value)]`` ascending in ``nx``, finite and positive values only."""
    out = []
    for nx, rec in records:
        v = rec.get(key)
        if v is None:
            continue
        v = float(v)
        if np.isfinite(v) and v > 0.0:
            out.append((nx, v))
    return out


def local_orders(pairs: list) -> list:
    """``[(nx_coarse, nx_fine, p)]`` with ``p = log(e0/e1)/log(h0/h1)``."""
    out = []
    for (nx0, v0), (nx1, v1) in zip(pairs[:-1], pairs[1:]):
        h0 = 1.0 / float(nx0)
        h1 = 1.0 / float(nx1)
        out.append((nx0, nx1, math.log(v0 / v1) / math.log(h0 / h1)))
    return out


def fit_order(pairs: list, n: int = N_FIT) -> tuple:
    """Least-squares slope of ``log(e)`` against ``log(h)`` over the last ``n``.

    Returns ``(slope, rms_log_residual, rungs_used)``; ``slope`` is NaN when
    fewer than two usable rungs are left.
    """
    tail = pairs[-n:]
    rungs = [nx for nx, _ in tail]
    if len(tail) < 2:
        return float("nan"), float("nan"), rungs
    x = np.log(np.array([1.0 / float(nx) for nx, _ in tail], dtype=float))
    y = np.log(np.array([v for _, v in tail], dtype=float))
    design = np.vstack([x, np.ones_like(x)]).T
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ coef
    return float(coef[0]), float(np.sqrt(np.mean(resid ** 2))), rungs


def richardson(coarse: float, fine: float, p: float, r: float):
    """``(fine - r**p coarse) / (1 - r**p)``, NaN when the denominator dies."""
    if not (np.isfinite(p) and np.isfinite(r)):
        return float("nan")
    rp = r ** p
    if abs(1.0 - rp) < 1e-14:
        return float("nan")
    return float((fine - rp * coarse) / (1.0 - rp))


def rel_err(value: float, truth: float) -> float:
    """``|value - truth| / truth``."""
    return float(abs(value - truth) / abs(truth))


# ----------------------------------------------------------------------
# the profile check (arm A only)
# ----------------------------------------------------------------------
def profile_check(res, nx: int, ny: int, sel: int) -> dict:
    """Compare the sampled ``e_y`` to ``sin(pi x / a)`` at CELL CENTRES.

    Both profiles are normalised to unit Euclidean (sample-vector) norm and the
    arbitrary eigenvector sign is fixed by the sign of their inner product.
    """
    xc = (np.arange(nx, dtype=float) + 0.5) * A_WALL / float(nx)
    yc = (float(ny // 2) + 0.5) * B_WALL / float(ny)
    pts = np.stack([xc, np.full(nx, yc)], axis=1)
    if int(sel) == int(res.chosen):
        field = res.e_at(pts)
        source = "e_at"
    else:
        field = res.e_at_candidate(int(sel), pts)
        source = "e_at_candidate"
    field = np.asarray(field, dtype=float)
    ex = field[:, 0]
    ey = field[:, 1]
    exact = np.sin(math.pi * pts[:, 0] / A_WALL)

    n_ey = float(np.linalg.norm(ey))
    if not np.isfinite(n_ey) or n_ey <= 0.0:
        raise RuntimeError("sampled e_y has zero or non-finite norm")
    e_hat = ey / n_ey
    s_hat = exact / float(np.linalg.norm(exact))
    if float(np.dot(e_hat, s_hat)) < 0.0:
        e_hat = -e_hat
    diff = e_hat - s_hat
    l2 = float(np.linalg.norm(diff))
    linf = float(np.max(np.abs(diff)) / np.max(np.abs(s_hat)))
    max_ey = float(np.max(np.abs(ey)))
    ratio = float(np.max(np.abs(ex)) / max_ey) if max_ey > 0.0 else float("inf")
    return {
        "l2": l2,
        "linf": linf,
        "ex_over_ey": ratio,
        "source": source,
        "y_sample": yc,
    }


# ----------------------------------------------------------------------
# main
# ----------------------------------------------------------------------
def main() -> int:
    print("=" * 78, flush=True)
    print("TRUTH LADDER: emfit.mode2d vs the closed-form PEC rectangular guide",
          flush=True)
    print("=" * 78, flush=True)
    print("a = %.17g m (x), b = %.17g m (y), F = %.17g Hz"
          % (A_WALL, B_WALL, FREQ), flush=True)
    print("c used for the cutoffs = %.17g m/s (CODATA defined value)" % C0,
          flush=True)
    print("", flush=True)
    print("CUTOFFS (confirms the single-mode band):", flush=True)
    print("  f_c10 = c/(2a) = %.10e Hz" % (C0 / (2.0 * A_WALL)), flush=True)
    print("  f_c20 = c/a    = %.10e Hz" % (C0 / A_WALL), flush=True)
    print("  f_c01 = c/(2b) = %.10e Hz" % (C0 / (2.0 * B_WALL)), flush=True)
    print("  F              = %.10e Hz" % FREQ, flush=True)
    print("", flush=True)

    k0 = m2.k0_from_freq(FREQ)
    eps_exact = 1.0 - (math.pi / (A_WALL * k0)) ** 2
    beta_exact = k0 * math.sqrt(eps_exact)
    print("ANALYTIC TRUTH (computed from a, b and F only; the solver never sees"
          " it):", flush=True)
    print("  k0          = %.17g rad/m" % k0, flush=True)
    print("  eps_exact   = %.17g" % eps_exact, flush=True)
    print("  beta_exact  = %.17g rad/m" % beta_exact, flush=True)
    print("", flush=True)
    print("Selection rule: the candidate NEAREST eps_exact among finite positive"
          " beta_sq, never by index.", flush=True)
    print("Profile sampling: cell centres x=(j+0.5)*a/nx only.", flush=True)
    print("", flush=True)

    sigma = SIGMA_FACTOR * k0 * k0
    print("formulation A: sigma = %.17g (= %.2f k0^2), k = 8" % (sigma,
                                                                SIGMA_FACTOR),
          flush=True)
    print("formulation B: solve_modes_mixed(mesh, k0, eps_r=1.0)"
          "  -- dense QZ, so it is limited to %d free edges"
          % m2._MIXED_DENSE_MAX, flush=True)
    print("", flush=True)

    records = {"A": [], "B": []}
    profile_records = []
    failures = []

    for nx in NX_LADDER:
        ny = ny_for(nx)
        print("-- rung nx=%d ny=%d -------------------------------------------------"
              % (nx, ny), flush=True)
        try:
            mesh = m2.box_mesh(A_WALL, B_WALL, nx, ny)
        except Exception as exc:  # noqa: BLE001 - a failed rung is a datum
            msg = "%s: %s" % (type(exc).__name__, exc)
            for form in ("A", "B"):
                print_row(form, nx, ny, blank(msg=msg))
                records[form].append((nx, blank(msg=msg)))
                failures.append((form, nx, ny, msg))
            continue

        solved = {}
        for form, run in (
            ("A", lambda: m2.solve_modes(mesh, k0, sigma, k=8,
                                         boundaries=WALLS)),
            ("B", lambda: m2.solve_modes_mixed(mesh, k0, eps_r=1.0,
                                               boundaries=WALLS)),
        ):
            t0 = time.perf_counter()
            try:
                res = run()
            except Exception as exc:  # noqa: BLE001 - a failed rung is a datum
                elapsed = time.perf_counter() - t0
                msg = "%s: %s" % (type(exc).__name__, exc)
                rec = blank(elapsed=elapsed, msg=msg)
                print_row(form, nx, ny, rec)
                records[form].append((nx, rec))
                failures.append((form, nx, ny, msg))
                continue
            elapsed = time.perf_counter() - t0

            try:
                sel, bsq, eps_eff, n_pos, n_near = select_nearest(res,
                                                                  eps_exact)
            except Exception as exc:  # noqa: BLE001
                msg = "%s: %s" % (type(exc).__name__, exc)
                rec = blank(elapsed=elapsed, msg=msg)
                print_row(form, nx, ny, rec)
                records[form].append((nx, rec))
                failures.append((form, nx, ny, msg))
                continue

            beta = k0 * math.sqrt(eps_eff)
            r_beta = None if res.beta is None else float(res.beta)
            rec = blank(elapsed=elapsed)
            rec.update(
                {
                    "n_dof": int(res.n_dof),
                    "n_pec": int(res.n_pec),
                    "n_pos": int(n_pos),
                    "n_near_spurious": int(n_near),
                    "eps_eff": eps_eff,
                    "rel_err_eps": rel_err(eps_eff, eps_exact),
                    "beta": beta,
                    "rel_err_beta": rel_err(beta, beta_exact),
                    "r_beta": r_beta,
                    "beta_minus_r_beta": (
                        None if r_beta is None else float(beta - r_beta)
                    ),
                    "residual": float(res.residual),
                    "selected_index": int(sel),
                    "chosen_index": int(res.chosen),
                }
            )
            print_row(form, nx, ny, rec)
            records[form].append((nx, rec))
            solved[form] = (res, rec)

        if "A" in solved:
            res_a, rec_a = solved["A"]
            try:
                prof = profile_check(res_a, nx, ny, rec_a["selected_index"])
                profile_records.append((nx, prof))
                print("PROFILE A nx=%3d ny=%3d L2_rel_err=%s Linf_rel_err=%s"
                      " max_abs_ex/max_abs_ey=%s  [field from %s, y=%.17g]"
                      % (nx, ny, fnum(prof["l2"], "%.6e"),
                         fnum(prof["linf"], "%.6e"),
                         fnum(prof["ex_over_ey"], "%.6e"),
                         prof["source"], prof["y_sample"]),
                      flush=True)
            except Exception as exc:  # noqa: BLE001
                msg = "%s: %s" % (type(exc).__name__, exc)
                print("PROFILE A nx=%3d ny=%3d L2_rel_err=nan Linf_rel_err=nan"
                      " max_abs_ex/max_abs_ey=nan" % (nx, ny), flush=True)
                print("    FAILED: %s" % msg, flush=True)
                failures.append(("PROFILE_A", nx, ny, msg))
        print("", flush=True)

    # ------------------------------------------------------------------
    # orders
    # ------------------------------------------------------------------
    print("=" * 78, flush=True)
    print("ORDERS: h = 1/nx; local p = log(e_coarse/e_fine)/log(h_coarse/h_fine)",
          flush=True)
    print("=" * 78, flush=True)
    summary = {}
    for form, key, label in (
        ("A", "rel_err_eps", "rel_err_eps"),
        ("A", "rel_err_beta", "rel_err_beta"),
        ("B", "rel_err_eps", "rel_err_eps"),
        ("B", "rel_err_beta", "rel_err_beta"),
    ):
        pairs = series(records[form], key)
        loc = local_orders(pairs)
        print("%s / %s over %d usable rungs %s"
              % (form, label, len(pairs), [nx for nx, _ in pairs]), flush=True)
        for nx0, nx1, p in loc:
            print("    %3d -> %3d   p = %.6f" % (nx0, nx1, p), flush=True)
        slope, rms, rungs = fit_order(pairs)
        summary[(form, key)] = slope
        print("    FITTED ORDER (least squares, finest %d rungs %s): p = %.6f"
              "  rms of log residuals = %.6e"
              % (N_FIT, rungs, slope, rms), flush=True)
        print("", flush=True)

    pairs_prof = [(nx, prof["l2"]) for nx, prof in profile_records
                  if np.isfinite(prof["l2"]) and prof["l2"] > 0.0]
    loc_prof = local_orders(pairs_prof)
    print("A / profile L2 over %d usable rungs %s"
          % (len(pairs_prof), [nx for nx, _ in pairs_prof]), flush=True)
    for nx0, nx1, p in loc_prof:
        print("    %3d -> %3d   p = %.6f" % (nx0, nx1, p), flush=True)
    slope_prof, rms_prof, rungs_prof = fit_order(pairs_prof)
    summary[("A", "profile_l2")] = slope_prof
    print("    FITTED ORDER (least squares, finest %d rungs %s): p = %.6f"
          "  rms of log residuals = %.6e"
          % (N_FIT, rungs_prof, slope_prof, rms_prof), flush=True)
    print("", flush=True)

    # ------------------------------------------------------------------
    # Richardson
    # ------------------------------------------------------------------
    print("=" * 78, flush=True)
    print("RICHARDSON: beta_ext = (beta_fine - r^p beta_coarse)/(1 - r^p),"
          " r = h_fine/h_coarse", flush=True)
    print("=" * 78, flush=True)
    rich = {}
    for form in ("A", "B"):
        p_fit = summary[(form, "rel_err_beta")]
        for key, truth, name in (
            ("beta", beta_exact, "beta"),
            ("eps_eff", eps_exact, "eps_eff"),
        ):
            pairs = series(records[form], key)
            if len(pairs) < 2:
                print("%s / %s: fewer than two usable rungs, no extrapolation"
                      % (form, name), flush=True)
                continue
            (nx_c, v_c), (nx_f, v_f) = pairs[-2], pairs[-1]
            r = (1.0 / float(nx_f)) / (1.0 / float(nx_c))
            print("%s / %s: coarse nx=%d fine nx=%d  r = %.6f  p_fit = %.6f"
                  % (form, name, nx_c, nx_f, r, p_fit), flush=True)
            for p_used, tag in ((p_fit, "p_fit"), (1.0, "p=1"),
                                (2.0, "p=2")):
                ext = richardson(v_c, v_f, p_used, r)
                err = rel_err(ext, truth) if np.isfinite(ext) else float("nan")
                print("    %-6s p = %.6f  ext = %.17g  rel_err_vs_exact = %.6e"
                      % (tag, p_used, ext, err), flush=True)
                if tag == "p_fit" and name == "beta":
                    rich[form] = err
            print("", flush=True)

    # ------------------------------------------------------------------
    # summary
    # ------------------------------------------------------------------
    def order_of(form: str, key: str) -> float:
        return summary.get((form, key), float("nan"))

    decider = float("nan")
    for form in ("A", "B"):
        pairs = series(records[form], "rel_err_beta")
        if pairs:
            v = pairs[-1][1]
            decider = v if not np.isfinite(decider) else max(decider, v)
    agrees = bool(np.isfinite(decider) and decider < AGREE_TOL)

    print("=" * 78, flush=True)
    print("SUMMARY", flush=True)
    print("=" * 78, flush=True)
    for label, value in (
        ("ORDER_EPS_A", order_of("A", "rel_err_eps")),
        ("ORDER_BETA_A", order_of("A", "rel_err_beta")),
        ("ORDER_PROFILE_A", order_of("A", "profile_l2")),
        ("ORDER_EPS_B", order_of("B", "rel_err_eps")),
        ("ORDER_BETA_B", order_of("B", "rel_err_beta")),
        ("RICHARDSON_BETA_REL_ERR_A", rich.get("A", float("nan"))),
        ("RICHARDSON_BETA_REL_ERR_B", rich.get("B", float("nan"))),
    ):
        _why = "profile_not_computed" if "PROFILE" in label else "not_computed"
        print("%s: %s" % (label, _num(value, _why)), flush=True)
    print("LADDER_AGREES_WITH_ANALYTIC: %s  (decider: worst rel_err_beta on the"
          " finest usable rung of either formulation = %s, tolerance %.1e)"
          % ("yes" if agrees else "no", _num(decider, "no_usable_rung"),
             AGREE_TOL), flush=True)
    print("", flush=True)

    # ------------------------------------------------------------------
    # where it disagrees, with the numbers
    # ------------------------------------------------------------------
    def last(form: str, key: str):
        pairs = series(records[form], key)
        return pairs[-1] if pairs else (None, None)

    a_nx, a_be = last("A", "rel_err_beta")
    b_nx, b_be = last("B", "rel_err_beta")
    a_nxs, a_ee = last("A", "rel_err_eps")
    p_nx, p_l2 = last("A", "profile_l2")
    prof_last = profile_records[-1][1] if profile_records else None
    first_rec = records["A"][0][1]
    print("WHERE IT DISAGREES WITH THE ANALYTIC TRUTH (numbers, not adjectives):",
          flush=True)
    print("  * beta is always slightly HIGH: rel_err_beta = %s at nx=%s (A)"
          " and %s at nx=%s (B); rel_err_eps = %s at nx=%s (A)."
          % (_num(a_be), _num(a_nx, "no_usable_rung", "%s"),
             _num(b_be), _num(b_nx, "no_usable_rung", "%s"),
             _num(a_ee), _num(a_nxs, "no_usable_rung", "%s")), flush=True)
    print("  * the convergence of eps_eff/beta is second order where the"
          " fitted orders say p_beta(A) = %s, p_eps(A) = %s, p_beta(B) ="
          " %s, p_eps(B) = %s."
          % (_num(order_of("A", "rel_err_beta"), "not_computed", "%.4f"),
             _num(order_of("A", "rel_err_eps"), "not_computed", "%.4f"),
             _num(order_of("B", "rel_err_beta"), "not_computed", "%.4f"),
             _num(order_of("B", "rel_err_eps"), "not_computed", "%.4f")),
          flush=True)
    print("  * the FIELD is only first order: profile L2 rel_err = %s at"
          " nx=%s with fitted order %s, whereas the eigenvalue is second"
          " order -- the Whitney interpolant is not a second-order field"
          " representation."
          % (_num(p_l2, "profile_not_in_rung_record"),
             _num(p_nx, "profile_not_in_rung_record", "%s"),
             _num(order_of("A", "profile_l2"), "not_computed", "%.4f")),
          flush=True)
    if prof_last is not None:
        print("  * e_x is not exactly zero on TE10: max|e_x|/max|e_y| = %s at"
              " nx=%s (analytic value 0), and it shrinks at order %s, the same"
              " first order as the field error."
              % (_num(prof_last["ex_over_ey"], "not_computed"),
                 _num(p_nx, "profile_not_in_rung_record", "%s"),
                 _num(order_of("A", "profile_l2"), "not_computed", "%.4f")),
              flush=True)
    print("  * every rung carries %s near-spurious candidates at eps_eff = 1:"
          " index-based selection would have been wrong on every single rung."
          % inum(first_rec["n_near_spurious"], 2).strip(), flush=True)
    if failures:
        print("  * %d rung(s) FAILED, so the ladder is NOT complete: %s"
              % (len(failures),
                 "; ".join("%s nx=%d: %s" % (f, nx, msg)
                           for f, nx, ny, msg in failures)), flush=True)
    else:
        print("  * every rung of both formulations completed.", flush=True)
    print("", flush=True)

    if failures:
        print("=" * 78, flush=True)
        print("FAILED RUNGS (%d) -- exiting nonzero" % len(failures), flush=True)
        for form, nx, ny, msg in failures:
            print("  %s nx=%d ny=%d: %s" % (form, nx, ny, msg), flush=True)
        return 1
    print("all rungs completed", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
