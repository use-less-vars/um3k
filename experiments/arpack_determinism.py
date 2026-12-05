"""Probe: is the shift-invert ARPACK solve in ``emfit.mode2d`` deterministic?

The failure mode this probe exists for: ``eigsh(..., sigma=..., which="LM")``
with ``v0=None`` draws its start vector from an OS-entropy-seeded Generator,
so two runs over the *same* matrix pencil may take different Lanczos paths and
-- at the machine-precision ``tol`` the module uses -- one of them may fail to
converge at all, or land on a different candidate.  The fix under test is the
fixed-seed start vector plus the escalating-``ncv``/``maxiter`` retry ladder in
``emfit.mode2d._eigsh_shift_invert``.

Geometry is the parallel-plate truth ladder (broad wall ``a``, narrow wall
``b``, 10 GHz, ``sigma = 0.40 k0^2``, ``k = 8`` walls), evaluated at every rung
``nx = 8 ... 64``.  Each rung is solved TWICE from scratch and the two
eigenvalue sets are compared relative to ``1e-12``; the finest rung is also
compared against the analytic ``TE10`` propagation constant to catch a
"deterministically wrong" answer (a stable run that has silently changed which
eigenvalue it reports would still be identical run-to-run).

Exit status is always 0 -- the verdict is carried by the printed lines, so a
detached launch into a log file is self-describing:

    DETERMINISM=PASS|FAIL
    ANALYTIC_SEQUENCE_CONSISTENT=yes|no
"""
from __future__ import annotations

import time

import numpy as np

import emfit.mode2d as m2

C0 = 299792458.0                    # m/s
FREQ = 10.0e9                       # Hz
A_WALL = 0.020                      # m, broad wall along x
B_WALL = 0.0076                     # m, narrow wall along y
NX_LADDER = (8, 12, 16, 24, 32, 48, 64)
SIGMA_FACTOR = 0.40
K = 8
N_FIT = 4                           # finest rungs used for the fitted order

BETA_EXACT = 138.75032453177562     # sqrt((pi/a)^2 - ... ) TE10 of the box
EPS_EXACT = 0.4382780132894889
DET_TOL = 1.0e-12                   # run-to-run agreement demanded
# The analytic criterion is a SEQUENCE criterion, not a "hit the exact TE10
# value" criterion: (a) the fitted order of rel_err_beta against h = 1/nx must
# lie in ORDER_WINDOW, and (b) the finest rung's rel_err_beta must be at or
# below FINEST_REL_ERR_TOL.  The absolute value is NOT an independent test of
# the physics: the truth ladder's own decider for this rung family is
# rel_err_beta = 7.932369e-05 at nx=48 (experiments/truth_ladder.log), so the
# band expected at nx = 48..64 is 1e-5..1e-4, not 1e-5.  Demanding 1e-5 at
# nx=64 (as this probe first did) fails a solver that reproduces the committed
# ladder to 15 digits.
ORDER_WINDOW = (1.8, 2.2)           # admissible fitted order of rel_err_beta
FINEST_REL_ERR_TOL = 1.0e-4         # rel_err_beta demanded at the finest rung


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
K0 = 2.0 * np.pi * FREQ / C0
SIGMA = SIGMA_FACTOR * K0 * K0


def rel_max(a, b) -> float:
    """``max |a - b| / |a|`` elementwise; ``inf`` on a shape mismatch."""
    a = np.asarray(a, dtype=float).ravel()
    b = np.asarray(b, dtype=float).ravel()
    if a.shape != b.shape:
        return float("inf")
    if a.size == 0:
        return 0.0
    return float(np.max(np.abs(a - b) / np.maximum(np.abs(a), 1e-300)))


def repro_line(res) -> str:
    """17-significant-digit dump of one solve, for out-of-band replay."""
    cand = np.asarray(res.candidates, dtype=float)
    parts = ["%.17g" % float(v) for v in cand[:, 0]]
    return ("REPRO nx=%d n_dof=%d beta_sq=%.17g eps_eff=%.17g beta=%s "
            "residual=%.17g chosen=%d candidates=[%s]"
            % (nx_of[0], res.n_dof, float(res.beta_sq), float(res.eps_eff),
               ("%.17g" % float(res.beta)) if res.beta is not None else "None",
               float(res.residual), int(res.chosen), ", ".join(parts)))


nx_of = [0]  # box for repro_line


def main() -> int:
    print("ARPACK SHIFT-INVERT DETERMINISM PROBE", flush=True)
    print("k0=%.17g sigma=%.17g (%.2f k0^2) k=%d rungs=%s"
          % (K0, SIGMA, SIGMA_FACTOR, K, list(NX_LADDER)), flush=True)
    print("beta_exact=%.17g eps_exact=%.17g det_tol=%.1e" %
          (BETA_EXACT, EPS_EXACT, DET_TOL), flush=True)
    print("criterion_sequence: order in [%.1f, %.1f] AND "
          "finest_rung_rel_err_beta <= %.1e" %
          (ORDER_WINDOW[0], ORDER_WINDOW[1], FINEST_REL_ERR_TOL), flush=True)
    print("note: the independent truth-ladder decider at nx=48 is "
          "rel_err_beta=7.932369e-05, so this rung family is expected to sit "
          "in the 1e-5..1e-4 band at nx=48..64", flush=True)
    print("-" * 78, flush=True)

    rungs = []          # (nx, ny, rel_err_beta, note)
    all_solved = True
    worst_det = 0.0

    for nx in NX_LADDER:
        nx_of[0] = nx
        ny = ny_for(nx)
        t0 = time.perf_counter()
        try:
            mesh = m2.box_mesh(A_WALL, B_WALL, nx, ny)
        except Exception as exc:  # noqa: BLE001 - a failed rung is a datum
            print("rung nx=%d ny=%d MESH-FAIL %s: %s"
                  % (nx, ny, type(exc).__name__, exc), flush=True)
            rungs.append((nx, ny, float("nan"), "mesh-fail"))
            all_solved = False
            continue

        runs = []
        err = None
        for _ in range(2):
            try:
                runs.append(m2.solve_modes(mesh, K0, SIGMA, k=K,
                                           boundaries=WALLS))
            except Exception as exc:  # noqa: BLE001 - a failed rung is a datum
                err = "%s: %s" % (type(exc).__name__, exc)
                runs.append(None)
        elapsed = time.perf_counter() - t0

        if err is not None:
            print("rung nx=%d ny=%d n_nodes=%d t=%.2fs SOLVE-FAIL %s"
                  % (nx, ny, mesh.n_nodes, elapsed, err), flush=True)
            rungs.append((nx, ny, float("nan"), "solve-fail"))
            all_solved = False
            continue

        r1, r2 = runs
        d_beta_sq = abs(float(r1.beta_sq) - float(r2.beta_sq)) / max(
            abs(float(r1.beta_sq)), 1e-300)
        d_cand = rel_max(np.asarray(r1.candidates)[:, 0],
                         np.asarray(r2.candidates)[:, 0])
        d_eps = abs(float(r1.eps_eff) - float(r2.eps_eff)) / max(
            abs(float(r1.eps_eff)), 1e-300)
        worst = max(d_beta_sq, d_cand, d_eps)
        worst_det = max(worst_det, worst)
        rel_err_beta = abs(float(r1.beta) - BETA_EXACT) / BETA_EXACT
        rungs.append((nx, ny, rel_err_beta, "ok"))
        print("rung nx=%2d ny=%2d n_dof=%5d t=%6.2fs"
              " beta_sq=%.17g eps_eff=%.17g dB=%.3e dCand=%.3e dEps=%.3e"
              " rel_err_beta=%.3e solved=both"
              % (nx, ny, r1.n_dof, elapsed, float(r1.beta_sq),
                 float(r1.eps_eff), d_beta_sq, d_cand, d_eps, rel_err_beta),
              flush=True)
        print(repro_line(r1), flush=True)

    print("-" * 78, flush=True)

    slope = float("nan")            # fitted order; nan unless >= 2 rungs solved
    ok = [(nx, e) for nx, _ny, e, note in rungs
          if note == "ok" and np.isfinite(e)]
    if len(ok) >= 2:
        use = ok[-N_FIT:] if len(ok) >= N_FIT else ok
        xs = np.log(np.array([1.0 / nx for nx, _ in use], dtype=float))
        ys = np.log(np.array([e for _, e in use], dtype=float))
        slope = float(np.polyfit(xs, ys, 1)[0])
        print("CONVERGENCE_ORDER=%.3f (rel_err_beta vs h=1/nx, rungs %s)"
              % (slope, [nx for nx, _ in use]), flush=True)
    else:
        print("CONVERGENCE_ORDER=nan (not enough solved rungs)", flush=True)

    fine = [e for nx, _ny, e, note in rungs if nx == NX_LADDER[-1] and note == "ok"]
    order_ok = bool(np.isfinite(slope)
                    and ORDER_WINDOW[0] <= slope <= ORDER_WINDOW[1])
    finest_ok = bool(fine) and bool(np.isfinite(fine[0])) \
        and fine[0] <= FINEST_REL_ERR_TOL
    print("order_in_window=%s (window [%.1f, %.1f])"
          % ("yes" if order_ok else "no", ORDER_WINDOW[0], ORDER_WINDOW[1]),
          flush=True)
    print("finest_rung_rel_err_beta=%.6e (tol %.1e)"
          % (fine[0] if fine else float("nan"), FINEST_REL_ERR_TOL), flush=True)
    print("worst_run_to_run_rel=%.6e (tol %.1e)" % (worst_det, DET_TOL), flush=True)

    determinism = all_solved and worst_det <= DET_TOL
    print("DETERMINISM=%s" % ("PASS" if determinism else "FAIL"), flush=True)
    # both conditions of the header criterion, and only those
    sequence_ok = order_ok and finest_ok
    print("ANALYTIC_SEQUENCE_CONSISTENT=%s" % ("yes" if sequence_ok else "no"),
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
