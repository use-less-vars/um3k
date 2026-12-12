#!/usr/bin/env python3
"""Numerical check of the two identifiability claims of the host-measurement note.

MODEL / SYNTHETIC: this script MEASURES NOTHING and imports nothing from the solver.
Every number it prints is computed here, in double precision, from the closed-form
algebra of the note.  Nothing here is a claim about Z0 (note C.6).

WHAT IS TESTED (all references are
docs/prereg/prereg_host_measurement_campaign_v1_identifiability.md):

  Claim 1 - the launch/measurement box is a Moebius map with six real parameters,
  e00, P = e10*e01, e11 complex, i.e. three complex unknowns, and the four-real
  reading is the restriction e11 = 0 (note B.2, lines 110-134; C.1 table, lines
  185-211).  Tested by counting the rank of the real Jacobian with e11 free and
  with e11 pinned to 0.

  Claim 2 - with one free short-plane offset per length, gamma -> lambda*gamma
  with T_k -> T_k/lambda leaves every observation through (5) bit-identical, so
  only the ratio alpha/beta survives and beta is unidentifiable at EVERY N (note
  C.2, lines 212-243, eqs 7-8; C.7, lines 321-330).  With ONE COMMON offset the
  offset is a pure gauge, (P, e11) -> (P x, e11 x), x = exp(-2 gamma delta), and
  beta IS identifiable (note C.3, lines 244-266, eq 9; R5 in C.1).

THE MODEL IMPLEMENTED (note B.4, lines 158-172, eqs 5-6):

    z_k     = -exp(-2 (alpha + j beta) T_k)                  eq (7), T_k = L_k + delta_k
    Gamma_k = e00 + P z_k / (1 + e11 z_k)                    eq (5)
    Gamma_DUT = (Gamma_k - e00) / (P - e11 (Gamma_k - e00))  eq (6)

i.e. one complex observation per shorted length, 2N reals, against the real
parameter vector [Re e00, Im e00, Re P, Im P, (Re e11, Im e11), alpha, beta,
delta_0 ... delta_{N-1}].  This is the note's Moebius form of the cascade
source -> [launch box] -> [line T_k] -> [PEC short] -> back; the matrix cascade
M_k = L D(T_k) S is the same object written multiplicatively, and (5) is the
form the note uses for its count, so it is the form checked here.

CONSTANTS: note G (lines 796-849) - beta = 232.79891853803187 rad/m and
gamma_re = -0.32357301 from evidence/termination/build_A_50ohm_p51_plane.json;
the note's G.1 uses alpha = +0.32357301 Np/m with exp(-2 alpha T) < 1 (a passive
line), so alpha is positive in eq (7) and the register's sign is gamma_re.
Box values and the eq (5)/(6) round-trip target are the note's G.4 numbers.
Geometry: port 3.2 mm, far wall 24.8 mm, cell 0.4 mm (G), admissible short
columns 51..55 = 20.4 mm .. 22.0 mm (C.5, lines 283-300), so L_0 = 20.4 mm and
dL = one cell.  For N > 5 the family extends past 22.0 mm; the rank and the
symmetry do not depend on where the arc sits, only the conditioning does (C.5).

THE SECOND GAUGE, AND THE BOUNDED FIT
  With free offsets the null space of the real Jacobian is TWO dimensional: the beta scaling
  of C.2 and the common-plane shift of C.3 (read as a shift, T_k -> T_k + CELL, rather than
  as a rescaling of delta).  Both are constructed explicitly and their Jacobian residuals are
  printed in CHECK (i-d), in both offset modes, because the two modes differ and this script
  does not assume which way: with a shared offset the shift is null and the beta scaling is
  not.
  The bounded version of C.2 (|delta_k| restricted to a cell) is tested by a projected
  multi-start fit in CHECK (ii-a).  The result is reported whether or not bounding collapses
  the spread; if it does not, that is the finding.

  CHECK (i-e) carries the same statement to the DUT plane: the DUT reflection
  Gamma_DUT = -exp(-2 gamma T_DUT) is invariant when the DUT plane is gauged with the line
  (T_DUT -> T_DUT/lambda) and is NOT when the plane is held at its declared T0, which is what a
  beta error does to a published DUT prediction.  Both cases are measured, not asserted.

USAGE
  python3 tools/analysis/identifiability_check.py           full run (4-6 minutes)
  python3 tools/analysis/identifiability_check.py --quick   same code paths, N = 2..3, 2 starts
  python3 tools/analysis/identifiability_check.py --only=dut    CHECK (i-e) alone (seconds)
  python3 tools/analysis/identifiability_check.py --only=null   CHECK (i-d) alone (seconds)

EXIT CODES
  0  both claims survive       1  claim 2 falsified (free offsets DID recover beta)
  2  claim 2 over-stated (shared offsets failed to recover beta)
  3  both failed               4  the model self-check (G.4) failed, nothing else is trusted
  5  a structural check failed: claim 1 (box rank / eq 6 round trip), the two null
     directions, the bounded fit left the box it was given, or the MOVING DUT plane was not
     gauge invariant
  64 --only=NAME with an unknown NAME: a usage line is printed and nothing is run
"""

import math
import sys
import time

import numpy as np

# ---------------------------------------------------------------- constants

CELL = 0.4e-3                     # m, mesh cell (note G.2)
L0 = 20.4e-3                      # m, shortest admissible short column (note C.5)
DL = CELL                         # m, column spacing (note C.5, G.2)
PORT_X = 3.2e-3                   # m (note G)
FAR_WALL_X = 24.8e-3              # m (note G)

ALPHA_TRUE = 0.32357301           # Np/m, note G.1 (register gamma_re = -0.32357301)
BETA_TRUE = 232.79891853803187    # rad/m, note G (line.beta)
E00_TRUE = complex(0.05, 0.02)    # note G.4
P_TRUE = complex(0.90, -0.10)     # note G.4
E11_TRUE = complex(0.10, 0.03)    # note G.4

FD_REL = 1.0e-6                   # central-difference step, relative
TOL_REL = 1.0e-9                  # rank tolerance, relative to s_max
REC_TOL = 1.0e-6                  # "recovered beta" means |dbeta|/beta < this
DEG_TOL = 1.0e-3                  # "beta not recovered" means the starts scatter by > this
FLAT_TOL = 1.0e-10                # a genuine flat direction fits the data to below this

# A constructed null direction must show ||J v|| / (||J||_F ||v||) below this.  CHECK (i-d)
# measures that ratio on the ANALYTIC Jacobian of eq (5)-(7) (`jacobian_analytic`), whose only
# error is double-precision rounding: the constructed null directions come out at
# r = 1.7e-19..6.8e-18 (free mode) and 1.2e-17..2.5e-17 (shared mode), worst over every config
# 6.9e-18.  1e-13 leaves five orders of headroom over that floor.
#
# It is deliberately NOT a tolerance a difference quotient can meet: the same directions
# measured on the script's central difference (h_j = FD_REL (|theta_j| + 1)) give
# r = 1.5e-11..8.4e-11 (free) and 8.1e-11..4.8e-10 (shared), and the best the central difference
# achieves on its own roundoff V-curve is 3.3e-12 at h = 1e-5 (measured over h = 1e-3..1e-7:
# 5.6e-9, 5.6e-11, 3.3e-12, 1.3e-9 at 1e-3, 1e-4, 1e-5, 1e-7).  The finite-difference residual
# is therefore printed in CHECK (i-d) as the floor of that measurement, never compared with
# this threshold; the threshold tests the model, and every value is printed beside it.
NULL_RTOL = 1.0e-13

# Note C.2, verbatim: 'Restricting |delta_k| to a cell turns the exact degeneracy into a
# weakly conditioned problem'.  The cell is note G.2's 0.4 mm, i.e. this is the note's own
# number and not a choice made here.  The offsets are carried in CELLS, so the box is
# |delta_k| <= BOX_CELLS.
BOX_CELLS = 1.0

# CHECK (i-e), the DUT reflection.  The two DUT lengths and the four beta errors (the gauge lam
# of note C.2) are the ones the document cites; gamma is the script's own truth (ALPHA_TRUE,
# BETA_TRUE through base_theta/unpack), so no constant is invented here.
DUT_LENGTHS = (20.0e-3, 21.6e-3)      # m, the two DUT planes
DUT_LAMBDAS = (1.01, 1.05, 1.37, 1.40)

# The MOVING DUT plane is an invariance and must be EXACT: a row fails if the modulus moves by
# more than DUT_RTOL relative or the phase by more than DUT_PHASE_TOL degrees.  The measured
# values are bit-identical (0.000e+00, 0.0000 deg) at every lam and both lengths, so 1e-12 leaves
# twelve orders of headroom and still catches any real defect in the bookkeeping.
DUT_RTOL = 1.0e-12                    # relative
DUT_PHASE_TOL = 1.0e-9               # degrees

# True under --quick: same checks and same columns, N restricted to 2..3 and 2 starts.
QUICK = False

# --only=NAME runs one check alone and exits with that check's verdict (None: the whole suite).
ONLY = None


# ---------------------------------------------------------------- model

def make_cfg(n, e11_free, offset_mode):
    """offset_mode: 'free' = one unknown short-plane offset per length (R3/R4/R6);
    'shared' = one declared short plane for the whole family (R1/R2/R5)."""
    assert offset_mode in ("free", "shared")
    return {"n": int(n), "e11_free": bool(e11_free), "offset_mode": offset_mode}


def param_names(cfg):
    names = ["e00_re", "e00_im", "P_re", "P_im"]
    if cfg["e11_free"]:
        names += ["e11_re", "e11_im"]
    names += ["alpha", "beta"]
    if cfg["offset_mode"] == "free":
        names += ["delta_%d" % k for k in range(cfg["n"])]
    else:
        names += ["delta"]
    return names


def index(cfg):
    return {nm: j for j, nm in enumerate(param_names(cfg))}


def base_theta(cfg):
    """A nominal parameter vector: the note's G.4 box, the note's G alpha/beta, and
    offsets inside one cell (C.2's bounded version).  Offsets are carried in CELLS."""
    vals = [E00_TRUE.real, E00_TRUE.imag, P_TRUE.real, P_TRUE.imag]
    if cfg["e11_free"]:
        vals += [E11_TRUE.real, E11_TRUE.imag]
    vals += [ALPHA_TRUE, BETA_TRUE]
    if cfg["offset_mode"] == "free":
        vals += [0.5 * math.sin(2.3 * k + 0.7) for k in range(cfg["n"])]
    else:
        vals += [0.32]
    return np.array(vals, dtype=float)


def unpack(theta, cfg):
    i = index(cfg)
    e00 = complex(theta[i["e00_re"]], theta[i["e00_im"]])
    P = complex(theta[i["P_re"]], theta[i["P_im"]])
    e11 = complex(theta[i["e11_re"]], theta[i["e11_im"]]) if cfg["e11_free"] else 0j
    alpha = theta[i["alpha"]]
    beta = theta[i["beta"]]
    L = L0 + DL * np.arange(cfg["n"])
    if cfg["offset_mode"] == "free":
        u = np.array([theta[i["delta_%d" % k]] for k in range(cfg["n"])])
    else:
        u = np.full(cfg["n"], theta[i["delta"]])
    T = L + u * CELL                       # metres; eq (7)
    return e00, P, e11, alpha, beta, T, L, u


def gamma_in(theta, cfg):
    """z_k of eq (7): the short's reflection transported from its own plane, -1, to
    the launch box's line-side reference plane."""
    _, _, _, alpha, beta, T, _, _ = unpack(theta, cfg)
    return -np.exp(-2.0 * (alpha + 1j * beta) * T)


def gamma_meas(theta, cfg):
    """eq (5)."""
    e00, P, e11, _, _, _, _, _ = unpack(theta, cfg)
    z = gamma_in(theta, cfg)
    return e00 + P * z / (1.0 + e11 * z)


def observables(theta, cfg):
    """Stacked real observations, [Re Gamma_0..Re Gamma_{N-1}, Im ...]: 2N reals."""
    g = gamma_meas(theta, cfg)
    return np.concatenate([g.real, g.imag])


def dut_from_meas(gmeas, e00, P, e11):
    """eq (6)."""
    d = gmeas - e00
    return d / (P - e11 * d)


def dut_reflection(gam, T):
    """The DUT reflection referred to the launch box plane: the DUT's own reflection -1 at its
    plane transported back over the DUT's length T, i.e. eq (7) of the DUT itself,

        Gamma_DUT = -exp(-2 (alpha + j beta) T),

    which is the z that eq (6) returns (SELF-CHECK 0 / SELF-CHECK 1 round trip).  Additive: no
    existing function is touched by this one."""
    return -np.exp(-2.0 * gam * T)


# ---------------------------------------------------------------- jacobian / rank

def fd_steps(theta):
    return FD_REL * (np.abs(theta) + 1.0)


def jacobian(theta, cfg, steps=None):
    """Central differences of the 2N real observations wrt the real parameter vector."""
    if steps is None:
        steps = fd_steps(theta)
    J = np.empty((2 * cfg["n"], theta.size), dtype=float)
    for j in range(theta.size):
        tp = theta.copy()
        tm = theta.copy()
        tp[j] += steps[j]
        tm[j] -= steps[j]
        J[:, j] = (observables(tp, cfg) - observables(tm, cfg)) / (2.0 * steps[j])
    return J


def jacobian_analytic(theta, cfg):
    """Analytic Jacobian of the 2N stacked real observations wrt the real parameters.

    Closed form of eq (5) with z_k of eq (7).  With g = alpha + j beta, w_k = 1/(1 + e11 z_k)
    and d_k = dGamma_k/dz_k = P w_k^2,
        dGamma/dRe e00 = 1,           dGamma/dIm e00 = 1j,
        dGamma/dRe P   = z w,         dGamma/dIm P   = 1j z w,
        dGamma/dRe e11 = -P w^2 z^2,  dGamma/dIm e11 = -1j P w^2 z^2,
        dGamma/dalpha  = -2 T z d,    dGamma/dbeta   = -1j 2 T z d,
        dGamma/ddelta_k = -2 g CELL z_k d_k   (T_k = L_k + CELL delta_k, so dz_k/ddelta_k
                                               = -2 g CELL z_k),
    every column stacked [Re over k, Im over k].  Exact up to rounding, so no truncation error
    and no step-size roundoff curve: this is what lets CHECK (i-d) resolve a null residual below
    1e-13, which the central-difference `jacobian()` above cannot (its floor is 3.3e-12 at best).
    The central difference stays the Jacobian of the rank tables and of the fits, so their
    published numbers do not move; this one is used by CHECK (i-d) only.
    """
    i = index(cfg)
    n = cfg["n"]
    _, P, e11, alpha, beta, T, _, _ = unpack(theta, cfg)
    gam = alpha + 1j * beta
    z = gamma_in(theta, cfg)
    w = 1.0 / (1.0 + e11 * z)
    d = P * w * w                      # dGamma/dz
    J = np.empty((2 * n, theta.size), dtype=float)

    def put(j, dg):
        dg = np.asarray(dg, dtype=complex)
        J[:n, j] = dg.real
        J[n:, j] = dg.imag

    one = np.ones(n, dtype=complex)
    put(i["e00_re"], one)
    put(i["e00_im"], 1j * one)
    put(i["P_re"], z * w)
    put(i["P_im"], 1j * z * w)
    if cfg["e11_free"]:
        dE = -P * w * w * z * z
        put(i["e11_re"], dE)
        put(i["e11_im"], 1j * dE)
    dA = -2.0 * T * z * d              # dGamma/dalpha
    put(i["alpha"], dA)
    put(i["beta"], 1j * dA)
    dT = -2.0 * gam * CELL * z * d     # dGamma/ddelta_k
    if cfg["offset_mode"] == "free":
        for k in range(n):
            col = np.zeros(n, dtype=complex)
            col[k] = dT[k]
            put(i["delta_%d" % k], col)
    else:
        put(i["delta"], dT)
    return J


def svd_of(J):
    return np.linalg.svd(J, full_matrices=True)


def rank_at(s, tol_rel):
    smax = s[0] if s.size else 0.0
    return int(np.sum(s > tol_rel * smax))


def null_basis(Vh, s, p, tol_rel):
    """Rows of Vh whose singular value is below the tolerance."""
    smax = s[0] if s.size else 0.0
    keep = [j for j in range(p) if j >= s.size or s[j] <= tol_rel * smax]
    return Vh[keep, :]


def containment(v, Vn):
    """Relative residual of the least-squares projection of v onto span(Vn)."""
    nv = np.linalg.norm(v)
    if nv == 0.0 or Vn.shape[0] == 0:
        return float("nan")
    coef = Vn @ v
    proj = Vn.T @ coef
    return float(np.linalg.norm(v - proj) / nv)


def symmetry_vector(theta, cfg):
    """Tangent to gamma -> lambda*gamma, T_k -> T_k/lambda, box fixed (note C.2).
    In the delta-in-cells coordinates: d delta_k = -T_k / CELL."""
    i = index(cfg)
    _, _, _, alpha, beta, T, _, _ = unpack(theta, cfg)
    v = np.zeros(theta.size)
    v[i["alpha"]] = alpha
    v[i["beta"]] = beta
    if cfg["offset_mode"] == "free":
        for k in range(cfg["n"]):
            v[i["delta_%d" % k]] = -T[k] / CELL
    else:
        v[i["delta"]] = -T[0] / CELL
    return v


def gauge_vector(theta, cfg):
    """Tangent to the common-offset gauge, (P, e11) -> (P x, e11 x), x = exp(-2 gamma delta)
    with T_k -> T_k + CELL for every k: dP = 2 gamma CELL P, de11 = 2 gamma CELL e11,
    d delta_k = +1 (cells), e00, alpha and beta untouched.

    This is note C.3 eq (9) read as a SHIFT of the declared plane, not as a rescaling of its
    distance, and it is a null direction of the whole real Jacobian in BOTH offset modes: in
    'shared' mode because the single delta moves every T_k at once, in 'free' mode because
    every delta_k can move by the same cell."""
    i = index(cfg)
    _, P, e11, alpha, beta, _, _, _ = unpack(theta, cfg)
    gam = alpha + 1j * beta
    v = np.zeros(theta.size)
    dP = 2.0 * gam * CELL * P
    v[i["P_re"]] = dP.real
    v[i["P_im"]] = dP.imag
    if cfg["e11_free"]:
        dE = 2.0 * gam * CELL * e11
        v[i["e11_re"]] = dE.real
        v[i["e11_im"]] = dE.imag
    if cfg["offset_mode"] == "free":
        for k in range(cfg["n"]):
            v[i["delta_%d" % k]] = 1.0
    else:
        v[i["delta"]] = 1.0
    return v


# ---------------------------------------------------------------- damped least squares

TRUST_DELTA = 1.0   # trust radius, in Marquardt-scaled step units


def lm_fit(data, theta0, cfg, free_mask=None, maxit=2500, lam0=1e-2, box=None):
    """Levenberg-Marquardt on the stacked real residual.

    Three details matter and each one was forced by an earlier draft that produced a
    WRONG answer, so none of them is decoration:
      * Marquardt column scaling, so that alpha (0.32), beta (233) and the offsets
        (0.3 cells) are treated on the same footing instead of letting the beta
        column dominate the step;
      * the damped normal equations are solved by minimum-norm least squares, so a
        rank-deficient Jacobian (the whole point here) yields the shortest step along
        the flat direction instead of a crash or a jump;
      * a trust region on the scaled step, ||z|| <= TRUST_DELTA, enforced by inflating
        lambda until the step fits.  Without it the first Gauss-Newton step is huge in
        beta (the phase 2*beta*T is ~9700 rad, so the cost is violently oscillatory in
        beta) and the iteration ran away to beta ~ 1e13 with rms 0.15 -- i.e. a false
        "beta not recovered".  One scaled unit is ~25 rad/m in beta, far below the
        ~157 rad/m spacing of the phase-wrap minima, so the iteration can still walk
        from 0.65*beta_true to beta_true (a few steps) but never jumps a wrap.
    """
    theta = theta0.copy()
    p = theta.size
    if free_mask is None:
        free_mask = np.ones(p, dtype=bool)
    fi = np.where(free_mask)[0]
    lam = lam0
    r = observables(theta, cfg) - data
    cost = 0.5 * float(r @ r)
    # Marquardt column scaling, FROZEN at the starting point.  Recomputing it every
    # iteration is what let an earlier draft run away: once alpha has grown large every
    # column norm collapses, so a fixed trust radius buys an unbounded physical step and
    # beta drifted to 1e8 (with exp() overflow warnings) instead of just failing.  Frozen,
    # one scaled unit is a fixed physical step (~23 rad/m in beta here).
    scale = np.linalg.norm(jacobian(theta0, cfg)[:, fi], axis=0)
    scale[scale == 0.0] = 1.0
    it = 0
    for it in range(1, maxit + 1):
        J = jacobian(theta, cfg)[:, fi]
        Js = J / scale
        b = np.concatenate([-r, np.zeros(fi.size)])
        nz = float("inf")
        for _ in range(45):
            A = np.vstack([Js, math.sqrt(lam) * np.eye(fi.size)])
            z, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
            nz = float(np.linalg.norm(z))
            if nz <= TRUST_DELTA:
                break
            lam *= 10.0
        if nz > TRUST_DELTA:      # no step inside the trust region: stuck
            break
        full = np.zeros(p)
        full[fi] = z / scale
        tn = theta + full
        if box is not None:                 # projected step: clamp to the declared box
            tn = np.minimum(np.maximum(tn, box[0]), box[1])
        rn = observables(tn, cfg) - data
        cn = 0.5 * float(rn @ rn)
        if not math.isfinite(cn):
            lam *= 4.0
            if lam > 1e16:
                break
            continue
        if cn < cost:
            dec = cost - cn
            theta, r, cost = tn, rn, cn
            lam = max(lam * 0.3, 1e-15)
            if cost <= 1e-30 or dec <= 1e-15 * max(cost, 1e-300):
                break
        else:
            lam *= 4.0
            if lam > 1e16:
                break
    return theta, cost, it, lam


def rms_residual(theta, data, cfg):
    r = observables(theta, cfg) - data
    n = cfg["n"]
    c = (r[:n] + 1j * r[n:])
    return float(np.sqrt(np.mean(np.abs(c) ** 2)))


def make_starts(cfg, nstarts, seed=20260101):
    """Deterministic perturbed starts: beta multiplicatively off, box by ~25 %,
    offsets anywhere in a cell."""
    rng = np.random.default_rng(seed)
    base = base_theta(cfg)
    i = index(cfg)
    facs = [0.80, 0.90, 1.10, 1.20, 0.65, 1.35, 1.00, 1.30][:nstarts]
    starts = []
    for fac in facs:
        th = base.copy()
        for re_nm, im_nm, val in (("e00_re", "e00_im", E00_TRUE),
                                  ("P_re", "P_im", P_TRUE),
                                  ("e11_re", "e11_im", E11_TRUE)):
            if re_nm in i:
                s = 1.0 + 0.25 * rng.standard_normal()
                th[i[re_nm]] = (val * s).real
                th[i[im_nm]] = (val * s).imag
        th[i["alpha"]] = ALPHA_TRUE * max(0.2, 1.0 + 0.6 * rng.standard_normal())
        th[i["beta"]] = BETA_TRUE * fac
        if cfg["offset_mode"] == "free":
            for k in range(cfg["n"]):
                th[i["delta_%d" % k]] = rng.uniform(-0.8, 0.8)
        else:
            th[i["delta"]] = rng.uniform(-0.8, 0.8)
        starts.append(th)
    return starts


# ---------------------------------------------------------------- formatting

def fe(x):
    return "%9.3e" % x


def banner(txt):
    print()
    print("=" * 100)
    print(txt)
    print("=" * 100)


# ---------------------------------------------------------------- self-check of the model

def check_model():
    """The note's own G.4 round trip: (5) then (6) must return the input."""
    banner("SELF-CHECK 0 - the observation equation of note B.4 / G.4")
    e00, P, e11, gin = E00_TRUE, P_TRUE, E11_TRUE, complex(0.3, -0.4)
    gmeas = e00 + P * gin / (1.0 + e11 * gin)
    back = dut_from_meas(gmeas, e00, P, e11)
    print("  eq (5) with the note's G.4 numbers : %.8f%+.8fj   (note prints 0.28165934 - 0.34738825j)"
          % (gmeas.real, gmeas.imag))
    print("  eq (6) round trip                  : %.8f%+.8fj   (note prints 0.30000000 - 0.40000000j)"
          % (back.real, back.imag))
    err = abs(back - gin)
    print("  |eq (6) round-trip error|          : %s" % fe(err))
    # G.2 / C.5 numbers, from the same alpha and beta
    print("  2 beta dL (note G.2)               : %.6f rad = %.3f deg   (note prints 0.186239, 10.671)"
          % (2.0 * BETA_TRUE * DL, math.degrees(2.0 * BETA_TRUE * DL)))
    print("  exp(2 alpha dL) - 1 (note G.2)     : %s   (note prints 2.589e-4)"
          % fe(math.exp(2.0 * ALPHA_TRUE * DL) - 1.0))
    cfg1 = make_cfg(1, True, "shared")
    th1 = base_theta(cfg1)
    th1[index(cfg1)["delta"]] = (21.6e-3 - L0) / CELL
    print("  |z| at T = 21.6 mm (note G.1)    : %.6f   (note prints 0.986119)"
          % abs(gamma_in(th1, cfg1)[0]))
    ok = err < 1e-14
    print("  -> %s" % ("PASS" if ok else "FAIL"))
    return ok


# ---------------------------------------------------------------- CHECK (i): rank

def check_rank():
    banner("CHECK (i) - real Jacobian rank vs N   [central differences, h_j = 1e-6 (|theta_j|+1);"
           " rank tolerance %0.0e relative to s_max]" % TOL_REL)
    rows = []
    for offset_mode in ("free", "shared"):
        for e11_free in (True, False):
            label = "%s offsets, %s map" % (offset_mode, "full Moebius (6 real)" if e11_free
                                            else "e11 = 0      (4 real)")
            print()
            print("  %s" % label)
            print("  %-3s %-4s %-4s %-18s %-6s %-11s %-11s %-10s %-8s %-8s %-8s %s"
                  % ("N", "p", "m", "rank(tol)/nullity", "..", "s_max", "s_min", "s_min/s_max",
                     "rk1e-6", "rk1e-9", "rk1e-12", "null || (I-P)v_sym || / ||v_sym || (gauge)"))
            for n in n_values():
                cfg = make_cfg(n, e11_free, offset_mode)
                th = base_theta(cfg)
                J = jacobian(th, cfg)
                U, s, Vh = svd_of(J)
                p, m = th.size, 2 * n
                rk = rank_at(s, TOL_REL)
                Vn = null_basis(Vh, s, p, TOL_REL)
                vs = symmetry_vector(th, cfg)
                cs = containment(vs, Vn)
                cg = containment(gauge_vector(th, cfg), Vn) if offset_mode == "shared" else float("nan")
                smin = s[-1] if s.size else 0.0
                print("  %-3d %-4d %-4d %-18s %-6s %-11s %-11s %-10s %-8d %-8d %-8d %s (%s)"
                      % (n, p, m, "%d/%d" % (rk, p - rk), "", fe(s[0]), fe(smin),
                         fe(smin / s[0] if s[0] else 0.0),
                         rank_at(s, 1e-6), rank_at(s, 1e-9), rank_at(s, 1e-12),
                         fe(cs), "n/a" if offset_mode == "free" else fe(cg)))
                rows.append((offset_mode, e11_free, n, p, m, rk, p - rk, s[0], smin, cs, cg))
    return rows


def check_rank_tolerance():
    banner("HOSTILE CHECK H2 - is the null space a rank-tolerance artefact?")
    cases = (("shared", True, 2), ("free", True, 3)) if QUICK else (
        ("shared", True, 7), ("free", True, 9), ("shared", False, 7))
    for offset_mode, e11_free, n in cases:
        cfg = make_cfg(n, e11_free, offset_mode)
        th = base_theta(cfg)
        J = jacobian(th, cfg)
        U, s, Vh = svd_of(J)
        srt = np.sort(s)[::-1]
        print("  %s offsets, %s, N=%d: singular values (descending)" %
              (offset_mode, "full map" if e11_free else "e11=0", n))
        print("    " + " ".join("%.3e" % v for v in srt))
        print("    s_min/s_max = %s ; s_second_smallest/s_max = %s ; ratio s_second/s_min = %s"
              % (fe(srt[-1] / srt[0]), fe(srt[-2] / srt[0] if srt.size > 1 else float("nan")),
                 fe(srt[-2] / srt[-1] if srt.size > 1 and srt[-1] else float("inf"))))
        print("    rank at tol 1e-3 / 1e-6 / 1e-9 / 1e-12 / 1e-15 : %d / %d / %d / %d / %d"
              % (rank_at(s, 1e-3), rank_at(s, 1e-6), rank_at(s, 1e-9), rank_at(s, 1e-12), rank_at(s, 1e-15)))


def check_degenerate_points():
    banner("HOSTILE CHECK H1 - is the null vector an artefact of the chosen parameter point?")
    print("  free offsets, full Moebius map: nullity and symmetry-vector containment at four points")
    print("  %-34s %-4s %-8s %-8s %-14s %s"
          % ("point", "N", "rank", "nullity", "containment", "||J v_sym||/||J||_F/||v_sym||"))
    for n in ((2, 3) if QUICK else (4, 7)):
        for tag, mutate in (
            ("nominal (offsets +/-0.5 cell)", lambda th, cfg: th),
            ("all offsets zero", lambda th, cfg: _zero_offsets(th, cfg)),
            ("all offsets zero, e11 = 0 box", lambda th, cfg: _zero_e11(_zero_offsets(th, cfg), cfg)),
            ("offsets at +0.5 cell (same sign)", lambda th, cfg: _flat_offsets(th, cfg, 0.5)),
        ):
            cfg = make_cfg(n, True, "free")
            th = mutate(base_theta(cfg), cfg)
            J = jacobian(th, cfg)
            U, s, Vh = svd_of(J)
            rk = rank_at(s, TOL_REL)
            Vn = null_basis(Vh, s, th.size, TOL_REL)
            vv = symmetry_vector(th, cfg)
            align = np.linalg.norm(J @ vv) / (np.linalg.norm(J, 'fro') * np.linalg.norm(vv))
            print("  %-34s %-4d %-8d %-8d %s   %s"
                  % (tag, n, rk, th.size - rk, fe(containment(vv, Vn)), fe(align)))


def _zero_offsets(th, cfg):
    i = index(cfg)
    for k in range(cfg["n"]):
        th[i["delta_%d" % k]] = 0.0
    return th


def _flat_offsets(th, cfg, u):
    i = index(cfg)
    for k in range(cfg["n"]):
        th[i["delta_%d" % k]] = u
    return th


def _zero_e11(th, cfg):
    if cfg["e11_free"]:
        i = index(cfg)
        th[i["e11_re"]] = 0.0
        th[i["e11_im"]] = 0.0
    return th


# ---------------------------------------------------------------- CHECK (i-b): null vector

def check_null_vector():
    n_here = 3 if QUICK else 7
    banner("CHECK (i-b) - the null vector, labelled by parameter (free offsets, full map, N=%d)"
           % n_here)
    cfg = make_cfg(n_here, True, "free")
    th = base_theta(cfg)
    J = jacobian(th, cfg)
    U, s, Vh = svd_of(J)
    p = th.size
    rk = rank_at(s, TOL_REL)
    Vn = null_basis(Vh, s, p, TOL_REL)
    names = param_names(cfg)
    print("  p = %d, m = %d, rank = %d, nullity = %d" % (p, 2 * cfg["n"], rk, p - rk))
    vs = symmetry_vector(th, cfg)
    cs = containment(vs, Vn)
    print("  containment of the exact symmetry vector in the numerical null space: %s" % fe(cs))
    print("  ||J v_sym|| / (||J||_F ||v_sym||)  = %s   (0 iff v_sym is a null vector of J)"
          % fe(np.linalg.norm(J @ vs) / (np.linalg.norm(J, 'fro') * np.linalg.norm(vs))))
    # the SVD null basis vector, oriented so its beta entry is positive
    v0 = Vn[0].copy()
    if v0[index(cfg)["beta"]] < 0:
        v0 = -v0
    print()
    print("  %-10s %14s %14s %14s %14s" % ("parameter", "v/||v||", "v/v_beta", "v/v_alpha", "analytic"))
    ib = index(cfg)["beta"]
    ia = index(cfg)["alpha"]
    for j, nm in enumerate(names):
        print("  %-10s %14.8f %14.8f %14.8f %14.8f"
              % (nm, v0[j] / np.linalg.norm(v0),
                 v0[j] / v0[ib], v0[j] / v0[ia] if v0[ia] else float("nan"),
                 vs[j] / vs[ib]))
    print()
    print("  Ratio fixed by the direction: alpha/beta = %.10f  (= %s Np/m / %s rad/m)"
          % (v0[ia] / v0[ib], "%.8f" % ALPHA_TRUE, "%.8f" % BETA_TRUE))
    print("  Register value alpha/beta           = %.10f" % (ALPHA_TRUE / BETA_TRUE))
    print("  delta entries in the v/v_beta normalisation are -T_k/beta: T_0/beta = %s m/cell-units"
          % fe(-v0[index(cfg)["delta_0"]] / v0[ib]))
    print("  i.e. the symmetry moves every offset by T_k/beta per unit relative change of beta,")
    print("  so beta can move by 1 %% while every offset stays inside %.3f cells."
          % _cell_budget(cfg, th))
    return cfg, th, v0, vs


def _cell_budget(cfg, th):
    """Largest |dbeta|/beta that keeps every offset inside one cell, under the symmetry."""
    _, _, _, _, _, T, L, u = unpack(th, cfg)
    best = np.inf
    for k in range(cfg["n"]):
        slack = CELL - abs(u[k] * CELL)          # metres of headroom before leaving the cell
        if L[k] > 0:
            best = min(best, slack / L[k])
    return best


# ---------------------------------------------------------------- CHECK (i-c): data-level symmetry

def check_symmetry_data():
    banner("CHECK (i-c) - the symmetry at the level of the data, not the Jacobian")
    print("  map (alpha,beta,T_k) -> (lambda alpha, lambda beta, T_k/lambda) leaves (5) invariant.")
    print("  %-3s %-8s %-24s %-24s %s"
          % ("N", "lambda", "max|Gamma(theta')-Gamma|", "max rel (exact 0 expected)", "beta' / beta"))
    worst = 0.0
    for n in (1, 4, 7, 9):
        cfg = make_cfg(n, True, "free")
        th = base_theta(cfg)
        lam = 1.37
        tp = th.copy()
        i = index(cfg)
        e00, P, e11, alpha, beta, T, L, u = unpack(th, cfg)
        tp[i["alpha"]] = alpha * lam
        tp[i["beta"]] = beta * lam
        Tn = T / lam
        for k in range(n):
            tp[i["delta_%d" % k]] = (Tn[k] - L[k]) / CELL
        d = np.max(np.abs(gamma_meas(tp, cfg) - gamma_meas(th, cfg)))
        scale = np.max(np.abs(gamma_meas(th, cfg)))
        worst = max(worst, d / scale)
        print("  %-3d %-8.2f %-24s %-24s %.6f"
              % (n, lam, fe(d), fe(d / scale), tp[i["beta"]] / beta))
    print("  worst relative change over N in 1,4,7,9: %s  (floating-point noise only)" % fe(worst))
    return worst


# ---------------------------------------------------------------- CHECK (i-e): the DUT reflection

def wrap_deg(d):
    """A phase difference in degrees, folded into (-180, +180]; a gauge needs no folding."""
    d = math.fmod(d, 360.0)
    if d > 180.0:
        d -= 360.0
    elif d <= -180.0:
        d += 360.0
    return d


def check_dut_reflection():
    """CHECK (i-e): what a beta error does to the DUT reflection.

    The gauge of note C.2, lam: (alpha, beta, T_k) -> (lam alpha, lam beta, T_k/lam), carries a
    plane T with it as gamma -> lam gamma, T -> T/lam.  Gamma_DUT = -exp(-2 gamma T_DUT) is the
    DUT reflection referred to the launch box plane (dut_reflection, i.e. the z eq (6) returns).

    MOVING: the DUT plane is gauged too, T_DUT -> T_DUT/lam, so the exponent is unchanged and
            Gamma_DUT cannot move.  That is the invariance the note claims; anything else here
            is a bug and fails the run.
    PINNED: the DUT plane is held at its declared T0 while gamma -> lam gamma, so a beta error of
            lam becomes a real error in the predicted DUT reflection.  That is the damage.

    Both cases are computed from the script's own truth (alpha, beta out of base_theta/unpack),
    never read from a table, and PINNED is printed as measured - no target, no tolerance.
    """
    banner("CHECK (i-e) - what a beta error (the gauge lam) does to the DUT reflection")
    cfg = make_cfg(1, True, "shared")
    _, _, _, alpha, beta, _, _, _ = unpack(base_theta(cfg), cfg)
    gam = alpha + 1j * beta
    print("  Gamma_DUT = -exp(-2 gamma T_DUT), gamma = alpha + j beta; the beta error is the gauge")
    print("  lam of note C.2: (alpha, beta, T_k) -> (lam alpha, lam beta, T_k/lam).")
    print("  alpha = %.8f Np/m, beta = %.8f rad/m, alpha/beta = %.10f  (the script's own truth)"
          % (alpha, beta, alpha / beta))
    print("  MOVING : the DUT plane is gauged too, T_DUT -> T_DUT/lam.  This is the INVARIANCE: the")
    print("           beta error is a pure gauge and Gamma_DUT must not move at all.")
    print("  PINNED : the DUT plane held at its declared T0 while gamma -> lam gamma.  This is the")
    print("           DAMAGE: a beta error of lam then moves the predicted DUT reflection.")
    ok = True
    wrel, wrel_tag = 0.0, ""
    wph, wph_tag = 0.0, ""
    for t0 in DUT_LENGTHS:
        g0 = dut_reflection(gam, t0)
        print()
        print("  --- DUT plane at T0 = %.3f mm   Gamma_DUT(lam=1) = %.8f%+.8fj"
              % (t0 * 1e3, g0.real, g0.imag))
        print("      |Gamma_DUT| = %.9f ; arg Gamma_DUT = %.6f deg"
              % (abs(g0), math.degrees(np.angle(g0))))
        print("  %-6s %-15s %-13s %-15s %-13s %s"
              % ("lam", "MOVING |G| rel", "MOVING deg", "PINNED |G| rel", "PINNED deg",
                 "verdict"))
        for lam in DUT_LAMBDAS:
            gm = dut_reflection(lam * gam, t0 / lam)   # MOVING: the plane is gauged with the line
            gp = dut_reflection(lam * gam, t0)         # PINNED: the plane stays at its T0
            rmv = abs(gm) / abs(g0) - 1.0
            rpn = abs(gp) / abs(g0) - 1.0
            dmv = wrap_deg(math.degrees(np.angle(gm) - np.angle(g0)))
            dpn = wrap_deg(math.degrees(np.angle(gp) - np.angle(g0)))
            good = abs(rmv) <= DUT_RTOL and abs(dmv) <= DUT_PHASE_TOL
            ok = ok and good
            for rv, dv in ((rmv, dmv), (rpn, dpn)):
                if abs(rv) > abs(wrel):
                    wrel, wrel_tag = rv, "T0 = %.3f mm, lam = %.2f" % (t0 * 1e3, lam)
                if abs(dv) > abs(wph):
                    wph, wph_tag = dv, "T0 = %.3f mm, lam = %.2f" % (t0 * 1e3, lam)
            print("  %-6.2f %-15s %-+13.4f %-15s %-+13.4f %s"
                  % (lam, fe(rmv), dmv, fe(rpn), dpn, "ok" if good else "FAIL"))
    print()
    print("  worst over all rows: |Gamma_DUT| relative change %s at %s" % (fe(wrel), wrel_tag))
    print("  worst over all rows: phase change %+.4f deg at %s" % (wph, wph_tag))
    print("  MOVING is the invariance and must be exact: a row fails above %s relative or %s deg."
          % (fe(DUT_RTOL), fe(DUT_PHASE_TOL)))
    print("  PINNED is the damage, printed as measured: no target and no tolerance is applied.")
    print("  -> %s" % ("PASS" if ok else "FAIL"))
    return ok


# ---------------------------------------------------------------- CHECK (ii): recovery

def check_recovery():
    banner("CHECK (ii) - synthetic recovery of beta from exact data, %d perturbed starts"
           % n_starts())
    print("  truth: alpha = %.8f Np/m, beta = %.8f rad/m, e00 = %s, P = %s, e11 = %s"
          % (ALPHA_TRUE, BETA_TRUE, E00_TRUE, P_TRUE, E11_TRUE))
    print("  offsets: u_k = 0.5 sin(2.3k+0.7) cells (a cell); lengths L_k = 20.4 + 0.4k mm")
    print("  beta recovered means |beta_fit - beta|/beta < %0.0e for EVERY start." % REC_TOL)
    print()

    results = {}
    for tag, n, e11_free, mode in (QUICK_RECOVERY if QUICK else (("free offsets, full map, N=7", 7, True, "free"),
                                   ("free offsets, full map, N=9", 9, True, "free"),
                                   ("free offsets, e11=0, N=7", 7, False, "free"),
                                   ("shared offset, full map, N=4", 4, True, "shared"),
                                   ("shared offset, full map, N=7", 7, True, "shared"),
                                   ("shared offset, e11=0, N=4", 4, False, "shared"))):
        cfg = make_cfg(n, e11_free, mode)
        th_true = base_theta(cfg)
        data = observables(th_true, cfg)
        starts = make_starts(cfg, n_starts())
        print("  --- %s   (p = %d, m = %d)" % (tag, th_true.size, 2 * n))
        print("  %-6s %-14s %-14s %-12s %-14s %-12s %-14s %s"
              % ("start", "beta_start", "beta_fit", "dbeta/beta", "alpha_fit", "alpha err",
                 "rms resid", "iters"))
        betas, alphas, errs, resids = [], [], [], []
        box_err = 0.0
        dut_err = 0.0
        for si, st in enumerate(starts):
            fit, cost, it, lam = lm_fit(data, st, cfg)
            e00, P, e11, alpha, beta, T, L, u = unpack(fit, cfg)
            e00t, Pt, e11t, at, bt, Tt, Lt, ut = unpack(th_true, cfg)
            rel = abs(beta - bt) / bt
            betas.append(beta)
            alphas.append(alpha)
            errs.append(rel)
            rr = rms_residual(fit, data, cfg)
            resids.append(rr)
            gm = gamma_meas(th_true, cfg)
            dut = dut_from_meas(gm, e00, P, e11)
            dut_err = max(dut_err, float(np.max(np.abs(dut - gamma_in(th_true, cfg)))))
            box_err = max(box_err, abs(e00 - e00t), abs(P - Pt), abs(e11 - e11t))
            print("  %-6d %-14.6f %-14.6f %-12s %-14.8f %-12s %-14s %d"
                  % (si, st[index(cfg)["beta"]], beta, fe(rel), alpha,
                     fe(abs(alpha - at) / at), fe(rr), it))
        spread = (max(betas) - min(betas)) / BETA_TRUE
        print("  beta: min %.6f max %.6f spread %.3e rel ; max |dbeta|/beta = %s ; max rms resid = %s"
              % (min(betas), max(betas), spread, fe(max(errs)), fe(max(resids))))
        print("  alpha/beta recovered: %s .. %s (truth %.10f)"
              % ("%.10f" % (min(alphas) / max(betas)), "%.10f" % (max(alphas) / min(betas)),
                 ALPHA_TRUE / BETA_TRUE))
        print("  max box error |e00|,|P|,|e11| (modulus) = %s ; max DUT-reflection error (eq 6) = %s"
              % (fe(box_err), fe(dut_err)))
        recovered = all(e < REC_TOL for e in errs)
        results[tag] = dict(recovered=recovered, max_err=max(errs), spread=spread,
                            max_resid=max(resids), betas=betas, cfg=cfg,
                            th_true=th_true, data=data, dut_err=dut_err)
        print("  -> beta %s from every start" % ("RECOVERED" if recovered else "NOT recovered"))
        print()
    return results


def check_profile(results):
    banner("HOSTILE CHECK H3 - the cost as a function of beta at a FROZEN box")
    print("  The box (e00, P, e11) is held at the fit's own value and beta is held at")
    print("  lambda*beta_fit; only alpha and the offsets are re-fitted.  If beta is")
    print("  unidentifiable the residual stays at floating-point zero for every lambda.")
    if QUICK:
        sweep = (("shared offset, full map, N=3", 3, True, "shared"),)
        lambdas = (0.95, 1.05)
    else:
        sweep = (("free offsets, full map, N=7", 7, True, "free"),
                 ("shared offset, full map, N=7", 7, True, "shared"))
        lambdas = (0.5, 0.8, 0.95, 1.0, 1.05, 1.25, 2.0)
    lambdas_free = tuple(x for x in lambdas if x != 1.0)
    for tag, n, e11_free, mode in sweep:
        cfg = make_cfg(n, e11_free, mode)
        th_true = base_theta(cfg)
        data = observables(th_true, cfg)
        fit, cost, it, lam = lm_fit(data, make_starts(cfg, 1)[0], cfg)
        i = index(cfg)
        mask = np.zeros(fit.size, dtype=bool)
        mask[i["alpha"]] = True
        if mode == "free":
            for k in range(n):
                mask[i["delta_%d" % k]] = True
        else:
            mask[i["delta"]] = True
        print()
        print("  --- %s (beta_fit = %.6f)" % (tag, fit[i["beta"]]))
        print("  %-12s %-14s %-16s %-16s %s" % ("beta/beta_true", "alpha_fit", "rms residual",
                                                "re-fitted beta?", "note"))
        for lam_b in lambdas:
            st = fit.copy()
            st[i["beta"]] = fit[i["beta"]] * lam_b
            fz, c, itz, lz = lm_fit(data, st, cfg, free_mask=mask)
            rr = rms_residual(fz, data, cfg)
            print("  %-12.3f %-14.8f %-16s %-16s %s"
                  % (lam_b, fz[i["alpha"]], fe(rr),
                     "no (frozen)", "flat" if rr < FLAT_TOL else "minimum"))
    print()
    print("  The same sweep with EVERY parameter free, which is what a physical fit does:")
    for tag, n, e11_free, mode in sweep:
        cfg = make_cfg(n, e11_free, mode)
        th_true = base_theta(cfg)
        data = observables(th_true, cfg)
        print("  --- %s" % tag)
        print("  %-12s %-14s %-16s %-14s" % ("beta/true", "beta_fit", "rms residual", "dbeta/beta"))
        for lam_b in lambdas_free:
            st = base_theta(cfg).copy()
            i = index(cfg)
            st[i["beta"]] = BETA_TRUE * lam_b
            fz, c, itz, lz = lm_fit(data, st, cfg)
            rr = rms_residual(fz, data, cfg)
            print("  %-12.3f %-14.6f %-16s %-14s"
                  % (lam_b, fz[i["beta"]], fe(rr),
                     fe(abs(fz[i["beta"]] - BETA_TRUE) / BETA_TRUE)))


def check_noise():
    banner("CHECK (ii-b) - the same recovery with additive complex noise on Gamma_meas")
    print("  noise: sigma per real component of Gamma_meas, unit-variance Gaussian, seed fixed.")
    for sigma in ((1e-4,) if QUICK else (1e-4, 1e-3)):
        rng = np.random.default_rng(20260102)
        print()
        print("  --- sigma = %s" % fe(sigma))
        cases = (("shared offset, full map, N=3", 3, True, "shared"),) if QUICK else (
            ("free offsets, full map, N=7", 7, True, "free"),
            ("shared offset, full map, N=4", 4, True, "shared"),
            ("shared offset, full map, N=7", 7, True, "shared"))
        for tag, n, e11_free, mode in cases:
            cfg = make_cfg(n, e11_free, mode)
            th_true = base_theta(cfg)
            gm = gamma_meas(th_true, cfg)
            nz = sigma * (rng.standard_normal(n) + 1j * rng.standard_normal(n))
            data = np.concatenate([(gm + nz).real, (gm + nz).imag])
            betas, errs, res = [], [], []
            for st in make_starts(cfg, 2 if QUICK else 4, seed=777):
                fit, cost, it, lam = lm_fit(data, st, cfg)
                beta = fit[index(cfg)["beta"]]
                betas.append(beta)
                errs.append(abs(beta - BETA_TRUE) / BETA_TRUE)
                res.append(rms_residual(fit, data, cfg))
            print("    %-30s beta in [%.4f, %.4f]  max rel err %s  spread %s  rms resid %s"
                  % (tag, min(betas), max(betas), fe(max(errs)),
                     fe((max(betas) - min(betas)) / BETA_TRUE), fe(max(res))))


# ---------------------------------------------------------------- main

# ---------------------------------------------------------------- quick mode, box, nulls

def n_values():
    return (2, 3) if QUICK else tuple(range(1, 10))


def n_starts():
    return 2 if QUICK else 8


QUICK_RECOVERY = (("free offsets, e11=0, N=2", 2, False, "free"),
                  ("shared offset, e11=0, N=3", 3, False, "shared"))


def box_bounds(cfg, cells=BOX_CELLS):
    """The admissible box is on the offsets only: |delta_k| <= cells (note C.2/C.3)."""
    p = len(param_names(cfg))
    lo = np.full(p, -np.inf)
    hi = np.full(p, np.inf)
    i = index(cfg)
    if cfg["offset_mode"] == "free":
        for k in range(cfg["n"]):
            lo[i["delta_%d" % k]] = -cells
            hi[i["delta_%d" % k]] = cells
    else:
        lo[i["delta"]] = -cells
        hi[i["delta"]] = cells
    return lo, hi


def null_rel_residual(J, v):
    """||J v|| / (||J||_F ||v||): zero iff v is a null vector of J."""
    nv = float(np.linalg.norm(v))
    nJ = float(np.linalg.norm(J, "fro"))
    if nv == 0.0 or nJ == 0.0:
        return float("nan")
    return float(np.linalg.norm(J @ v) / (nJ * nv))


def check_null_vectors():
    """CHECK (i-d), defect 2: WHICH two directions are null, in both offset modes.

    v_a is the beta scaling of note C.2, v_b the common-plane shift of note C.3 eq (9) read
    as a shift (T_k -> T_k + CELL).  Both are candidates in both modes; nothing about which
    mode owns which null direction is assumed, the printed residuals decide.

    The residual is measured on the ANALYTIC Jacobian (`jacobian_analytic`): read through the
    central difference the question cannot be answered at all, because that measurement's own
    roundoff floor (1.5e-11..4.8e-10 at the production step, 3.3e-12 at its best step) is larger
    than the residual a true null direction has.  The central-difference value is printed beside
    every analytic one as the floor of the measurement, together with the relative difference
    between the two matrices.
    """
    banner("CHECK (i-d) - the two candidate null directions, both offset modes")
    print("  v_a = beta scaling : (alpha, beta, T_k) -> (lam alpha, lam beta, T_k/lam)  [note C.2]")
    print("  v_b = plane shift  : (P, e11) -> (P, e11) exp(2 gamma CELL), T_k -> T_k + CELL  [C.3 eq 9]")
    print("  r = ||J v|| / (||J||_F ||v||) is dimensionless and scale free in both the parameters and")
    print("  the observations, so one threshold holds across modes, N and parameter scalings.  A")
    print("  direction is null iff r <= %s.  `an` is the ANALYTIC Jacobian of eq (5)-(7): its only"
          % fe(NULL_RTOL))
    print("  error is rounding, so that column is the physical statement.  `fd` is the script's")
    print("  central difference at h_j = 1e-6 (|theta_j| + 1): the FLOOR of this measurement,")
    print("  printed so the two are never confused - an fd residual is not compared with the")
    print("  threshold: it is what r becomes when the Jacobian is read through a difference.")
    print("  dJ = ||J_fd - J_an||_F / ||J_an||_F is the cross-check that both are the same matrix.")
    print("  n_null counts the candidates that are null and can never exceed the nullity.")
    print("  %-6s %-6s %-3s %-4s %-5s %-4s %-11s %-11s %-11s %-11s %-10s %-6s %-9s %s"
          % ("offsets", "map", "N", "p", "rank", "nul", "r_a(an)", "r_a(fd)", "r_b(an)",
             "r_b(fd)", "|cos(a,b)|", "n_null", "dJ", "verdict"))
    ok = True
    ranks_agree = True
    for offset_mode in ("free", "shared"):
        for e11_free in (True, False):
            for n in n_values():
                cfg = make_cfg(n, e11_free, offset_mode)
                th = base_theta(cfg)
                Ja = jacobian_analytic(th, cfg)
                Jf = jacobian(th, cfg)
                U, s, Vh = svd_of(Ja)
                sf = np.linalg.svd(Jf, compute_uv=False)
                p = th.size
                rk = rank_at(s, TOL_REL)
                rk_fd = rank_at(sf, TOL_REL)
                ranks_agree = ranks_agree and (rk == rk_fd)
                nul = p - rk
                va = symmetry_vector(th, cfg)
                vb = gauge_vector(th, cfg)
                ra = null_rel_residual(Ja, va)
                rb = null_rel_residual(Ja, vb)
                ra_fd = null_rel_residual(Jf, va)
                rb_fd = null_rel_residual(Jf, vb)
                dJ = float(np.linalg.norm(Jf - Ja) / np.linalg.norm(Ja, "fro"))
                den = float(np.linalg.norm(va) * np.linalg.norm(vb))
                cosab = float(abs(va @ vb) / den) if den else float("nan")
                n_null = int(ra <= NULL_RTOL) + int(rb <= NULL_RTOL)
                good = (n_null <= nul) and (rk == rk_fd)
                if offset_mode == "free" or n == 1:
                    # N = 1: one shared offset and one free offset are the same single unknown, so
                    # the shared model IS the free model there and the asymmetry has nothing to
                    # measure.  Held to the free-mode requirement instead of skipped.
                    good = good and ra <= NULL_RTOL and rb <= NULL_RTOL and nul >= 2 and cosab < 0.9
                else:
                    good = good and rb <= NULL_RTOL and nul >= 1 and ra > 1e3 * rb
                ok = ok and good
                print("  %-6s %-6s %-3d %-4d %-5d %-4d %-11s %-11s %-11s %-11s %-10.4f %-6d %-9s %s"
                      % (offset_mode, "full" if e11_free else "e11=0", n, p, rk, nul,
                         fe(ra), fe(ra_fd), fe(rb), fe(rb_fd), cosab, n_null, fe(dJ),
                         "ok" if good else "FAIL"))
    print("  free mode wants both directions null (nul >= 2) and distinct (|cos| < 0.9); shared")
    print("  mode wants the plane shift null and the beta scaling NOT null, by more than 1e3 in r.")
    print("  Verdicts are taken on the analytic residual.  The fd column cannot be compared with the")
    print("  threshold because it cannot reach it: 1.5e-11..4.8e-10 at the production h = 1e-6 and")
    print("  3.3e-12 at its own best step h = 1e-5, both far above %s.  That gap is the whole"
          % fe(NULL_RTOL))
    print("  reason the previous version of this check failed a correct model in shared mode.")
    print("  At N = 1 the shared model IS the free model, so the shared row there is held to the")
    print("  free-mode requirement; the asymmetry is asked from N = 2 upwards.")
    print("  Analytic and central-difference ranks agree in every row: %s."
          % ("yes" if ranks_agree else "NO"))
    print("  -> %s" % ("PASS" if ok else "FAIL"))
    return ok


def check_box_parameters():
    """SELF-CHECK 1, defect 1: claim 1 is a RANK statement and is computed here, not asserted.

    The box columns are Re/Im e00, Re/Im P and, for the full map, Re/Im e11: six real
    parameters, four when e11 is pinned to 0.  The count and the eq (6) round trip are what
    claim 1 says; both are measured.
    """
    banner("SELF-CHECK 1 - claim 1 (six-real Moebius box; four-real = e11 = 0 restriction)")
    print("  Rank of the observation Jacobian restricted to the box columns, and the eq (6)")
    print("  round trip from those columns alone.  want = 6 with e11 free (2N >= 6), 4 for e11 = 0.")
    print("  `affine` is max|Gamma - (e00 + P z)|, which is 0 identically only when e11 = 0.")
    print("  %-6s %-3s %-5s %-5s %-5s %-5s %-11s %-11s %-11s %s"
          % ("map", "N", "rows", "cols", "rank", "want", "s_min", "s_max", "s_min/s_max",
             "eq6 err"))
    ok = True
    for n in ((3,) if QUICK else (3, 4, 7)):
        for e11_free in (True, False):
            cfg = make_cfg(n, e11_free, "free")
            th = base_theta(cfg)
            i = index(cfg)
            cols = [i["e00_re"], i["e00_im"], i["P_re"], i["P_im"]]
            if e11_free:
                cols += [i["e11_re"], i["e11_im"]]
            Jb = jacobian(th, cfg)[:, cols]
            U, s, Vh = svd_of(Jb)
            rk = rank_at(s, TOL_REL)
            want = 6 if e11_free else 4
            e00, P, e11, alpha, beta, T, L, u = unpack(th, cfg)
            z = gamma_in(th, cfg)
            gm = gamma_meas(th, cfg)
            rt = float(np.max(np.abs(dut_from_meas(gm, e00, P, e11) - z)))
            aff = 0.0 if e11_free else float(np.max(np.abs(gm - (e00 + P * z))))
            good = (rk == want) and rt < 1e-14 and aff < 1e-14
            ok = ok and good
            print("  %-6s %-3d %-5d %-5d %-5d %-5d %-11s %-11s %-11s %s"
                  % ("full" if e11_free else "e11=0", n, 2 * n, len(cols), rk, want,
                     fe(s[-1]), fe(s[0]), fe(s[-1] / s[0]), fe(rt)))
    print("  The e11 columns are what the full map adds over the four-real reading, so a rank")
    print("  short of 6 with e11 free would make claim 1 false; the singular values decide.")
    print("  -> %s" % ("PASS" if ok else "FAIL"))
    return ok


def check_bounded_recovery(res):
    """CHECK (ii-a), defect 3: does |delta_k| <= 1 cell restore beta (note C.2/C.3)?

    The same perturbed starts as CHECK (ii), fitted with the offsets projected onto the
    note's own cell (note G.2, 0.4 mm).  The spread is reported whatever it is; a start that
    ends pinned on the bound, or at its iteration limit, is printed as such and not hidden.
    """
    banner("CHECK (ii-a) - the bounded multi-start fit, |delta_k| <= 1 cell")
    print("  box: |delta_k| <= %.1f cell = %.4f mm (note C.2's remedy; cell 0.4 mm per note G.2)"
          % (BOX_CELLS, BOX_CELLS * CELL * 1e3))
    print("  If the bound restores identifiability the beta spread collapses; if it does not, the")
    print("  spread is the result.  `pinned` counts offsets sitting on the bound at the fit, and")
    print("  a pinned or iteration-limited start is a convergence failure, printed as one.")
    if QUICK:
        cases = (("free offsets, e11=0, N=2", 2, False, "free"),)
    else:
        cases = (("free offsets, full map, N=7", 7, True, "free"),
                 ("free offsets, e11=0, N=7", 7, False, "free"),
                 ("free offsets, full map, N=9", 9, True, "free"))
    ok = True
    out = {}
    for tag, n, e11_free, mode in cases:
        cfg = make_cfg(n, e11_free, mode)
        th_true = base_theta(cfg)
        data = observables(th_true, cfg)
        lo, hi = box_bounds(cfg)
        i = index(cfg)
        bt = unpack(th_true, cfg)[4]
        print()
        print("  --- %s   (p = %d, m = %d)" % (tag, th_true.size, 2 * n))
        print("  %-6s %-12s %-12s %-12s %-11s %-7s %s"
              % ("start", "beta_start", "beta_fit", "dbeta/beta", "rms resid", "pinned", "in box"))
        betas, errs, resids = [], [], []
        npin = 0
        for si, st in enumerate(make_starts(cfg, n_starts())):
            fit, cost, it, lam = lm_fit(data, st, cfg, box=(lo, hi))
            beta = fit[i["beta"]]
            u = unpack(fit, cfg)[7]
            rel = abs(beta - bt) / bt
            rr = rms_residual(fit, data, cfg)
            pinned = int(np.sum(np.abs(np.abs(u) - BOX_CELLS) < 1e-9))
            inb = bool(np.all(np.abs(u) <= BOX_CELLS + 1e-12))
            betas.append(beta)
            errs.append(rel)
            resids.append(rr)
            npin = max(npin, pinned)
            ok = ok and inb and math.isfinite(rr)
            print("  %-6d %-12.6f %-12.6f %-12s %-11s %-7d %s"
                  % (si, st[i["beta"]], beta, fe(rel), fe(rr), pinned, "yes" if inb else "NO"))
        spread = (max(betas) - min(betas)) / bt
        print("  beta: min %.6f max %.6f  relative spread %.4f ; max |dbeta|/beta %s ; max rms %s ;"
              " pinned %d" % (min(betas), max(betas), spread, fe(max(errs)), fe(max(resids)), npin))
        un = res.get(tag)
        if un is not None:
            fac = spread / un["spread"] if un["spread"] else float("inf")
            print("  the same config unbounded (CHECK ii): spread %.4f, max rms %s -> bounding"
                  " multiplies the spread by %s"
                  % (un["spread"], fe(un["max_resid"]), fe(fac)))
        out[tag] = dict(spread=spread, max_err=max(errs), max_resid=max(resids), pinned=npin, cfg=cfg)
    print()
    print("  A factor near 1 means the cell bound does nothing for the spread; a factor well below")
    print("  1 means it does.  Either answer is the result, and a start left pinned on the bound")
    print("  is the fitted box doing the work, not identifiability being restored.")
    print("  -> %s (box respected and every fit finite)" % ("PASS" if ok else "FAIL"))
    return ok, out


def main():
    t0 = time.time()
    print("identifiability_check.py - the two numeric checks behind the identifiability claim")
    print("model: Gamma_k = e00 + P z_k/(1 + e11 z_k), z_k = -exp(-2(alpha + j beta)T_k),")
    print("       T_k = L_k + delta_k, L_k = 20.4 + 0.4k mm; alpha, beta, e00, P, e11 from note G.")
    if QUICK:
        print("MODE: --quick - same code paths, N = 2..3, 2 starts, one profile config.")
    if not check_model():
        print("model self-check failed; refusing to report the rest.")
        return 4

    ok_claim1 = check_box_parameters()
    check_rank()
    ok_null = check_null_vectors()
    check_rank_tolerance()
    check_degenerate_points()
    check_null_vector()
    sym_err = check_symmetry_data()
    ok_dut = check_dut_reflection()
    res = check_recovery()
    ok_box, bound = check_bounded_recovery(res)
    check_profile(res)
    check_noise()

    banner("VERDICT")
    free_tags = [t for t in res if t.startswith("free")]
    shared_tags = [t for t in res if t.startswith("shared")]
    free_recovered = [t for t in free_tags if res[t]["recovered"]]
    shared_failed = [t for t in shared_tags if not res[t]["recovered"]]
    for t in free_tags:
        r = res[t]
        print("  free   : %-34s beta recovered=%s  max rel err %s  spread %s  max rms resid %s"
              % (t, r["recovered"], fe(r["max_err"]), fe(r["spread"]), fe(r["max_resid"])))
    for t in shared_tags:
        r = res[t]
        print("  shared : %-34s beta recovered=%s  max rel err %s  spread %s  max rms resid %s"
              % (t, r["recovered"], fe(r["max_err"]), fe(r["spread"]), fe(r["max_resid"])))

    print()
    sym_ok = sym_err < 1e-12
    print("  CLAIM 1 (6-real Moebius box, 4-real = e11=0 restriction): box rank and the eq (6)"
          " round trip measured in SELF-CHECK 1 -> %s" % ("PASS" if ok_claim1 else "FAIL"))
    print("  CHECK (i):   the two candidate null directions, both modes, measured in CHECK (i-d)"
          " -> %s" % ("PASS" if ok_null else "FAIL"))
    ok_free = (not free_recovered)
    ok_shared = (not shared_failed)
    print("  CHECK (ii):  free-offset case must NOT recover beta .......... %s"
          % ("PASS" if ok_free else "FAIL (claim falsified: beta was recovered)"))
    print("  CHECK (ii):  shared-offset case must recover beta ............ %s"
          % ("PASS" if ok_shared else "FAIL (beta was not recovered where it should be)"))
    print("  data-level symmetry worst relative change: %s (must be floating-point zero)" % fe(sym_err))
    print("  CHECK (i-e): the MOVING DUT plane must be gauge invariant (measured in CHECK (i-e))"
          " -> %s" % ("PASS" if ok_dut else "FAIL"))

    print()
    print("  runtime: %.2f s" % (time.time() - t0))
    structural_ok = ok_claim1 and ok_null and ok_box and sym_ok and ok_dut
    if not structural_ok:
        print("  EXIT 5 - a structural check failed: claim 1 %s, the null directions %s, the bounded"
              " fit %s, the data-level symmetry %s, the MOVING DUT invariance %s."
              % tuple("ok" if v else "FAILED"
                      for v in (ok_claim1, ok_null, ok_box, sym_ok, ok_dut)))
        return 5
    if ok_free and ok_shared:
        print("  EXIT 0 - both checks pass.")
        return 0
    if not ok_free and not ok_shared:
        print("  EXIT 3 - both checks fail.")
        return 3
    if not ok_free:
        print("  EXIT 1 - free-offset case DID recover beta: the note's C.2 is falsified.")
        return 1
    print("  EXIT 2 - shared-offset case failed to recover beta: C.3/R5 is over-stated.")
    return 2


ONLY_CHECKS = (("dut", "CHECK (i-e), the DUT reflection under the beta gauge", check_dut_reflection),
               ("null", "CHECK (i-d), the two candidate null directions", check_null_vectors))


def run_only(name):
    """--only=NAME: run one check on its own, so a single table costs seconds, not minutes.

    The check is the same function the full run calls, with the same code path and the same
    printed numbers; only the rest of the suite is skipped.  Exit 0 if that check passed, 5 if
    it failed, 64 for an unknown NAME (a usage line, nothing run).
    """
    table = dict((nm, (txt, fn)) for nm, txt, fn in ONLY_CHECKS)
    if name not in table:
        print("usage: %s [--quick] [--only=NAME]   NAME in {%s}"
              % ("identifiability_check.py", ", ".join(nm for nm, _, _ in ONLY_CHECKS)))
        print("  --only=NAME runs one check alone; with no --only the whole suite runs.")
        return 64
    txt, fn = table[name]
    print("identifiability_check.py - --only=%s: %s, and nothing else" % (name, txt))
    ok = bool(fn())
    print()
    print("  --only=%s -> %s" % (name, "PASS" if ok else "FAIL"))
    return 0 if ok else 5


if __name__ == "__main__":
    QUICK = "--quick" in sys.argv[1:]
    for arg in sys.argv[1:]:
        if arg.startswith("--only"):
            ONLY = arg[len("--only="):] if arg.startswith("--only=") else ""
    sys.exit(main() if ONLY is None else run_only(ONLY))
