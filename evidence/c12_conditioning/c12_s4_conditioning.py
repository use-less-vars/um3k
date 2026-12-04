#!/usr/bin/env python3
"""S4 conditioning arithmetic: the exact two-plane split matrix of the port.

Model (emfit/ports.py:681-724, travelling_waves):

    M = [[1, 1], [a, b]],   a = exp(-g),  b = exp(+g),
    g = alpha_d + 1j*pi*x_frac,   alpha_d = alpha*d,  x_frac = beta*d/pi

    kappa        = sigma_max(M) / sigma_min(M)
    amplification= 1 / sigma_min(M)
    det_abs      = |b - a|

Everything printed here also goes to .scratch/c12_s4_conditioning.txt.
Run from the workspace root:  python3 .scratch/c12_s4_conditioning.py
"""

import math
import os
import sys
from fractions import Fraction

import numpy as np

OUT_PATH = os.path.join(".scratch", "c12_s4_conditioning.txt")
_out = open(OUT_PATH, "w", encoding="utf-8")


def emit(line=""):
    text = str(line)
    print(text)
    _out.write(text + "\n")
    _out.flush()


def hr(title):
    emit("")
    emit("=" * 78)
    emit(title)
    emit("=" * 78)


# ---------------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------------
def split_matrix(alpha_d, x_frac):
    """The exact two-plane split matrix and its two entries a, b."""
    g = complex(alpha_d, math.pi * x_frac)
    a = np.exp(-g)
    b = np.exp(+g)
    M = np.array([[1.0, 1.0], [a, b]], dtype=complex)
    return a, b, M


def conditioning(alpha_d, x_frac):
    """(kappa, amplification, det_abs) for the model at (alpha_d, x_frac)."""
    a, b, M = split_matrix(alpha_d, x_frac)
    with np.errstate(divide="ignore", invalid="ignore"):
        sigma = np.linalg.svd(M, compute_uv=False)
        kappa = float(sigma[0] / sigma[1])
        amplification = float(1.0 / sigma[1])
    det_abs = float(abs(b - a))
    return kappa, amplification, det_abs


def rel_err(got, want):
    """Relative error |got-want|/|want|, with the zero-expectation guard."""
    if want == 0.0:
        return 0.0 if got == 0.0 else math.inf
    return abs(got - want) / abs(want)


ALPHA_D = [0.0, 0.01, 0.05, 0.10, 0.20]
X_FRAC = [0.10, 0.25, 0.50, 0.75, 0.90, 0.99, 1.00]

KAPPA_REF = 2.414213562373095          # K = kappa(alpha_d=0, x_frac=0.25)
KAPPA_XF010_REF = 6.313751514675043    # kappa(alpha_d=0, x_frac=0.10)
TOL_CTRL = 1.0e-12
TOL_DET = 1.0e-15

FAILURES = []


def check(name, got, want, tol, quoted_as):
    """An assert plus a printed PASS/FAIL line; a failure is recorded, not hidden."""
    err = rel_err(got, want)
    ok = err <= tol
    label = "PASS" if ok else "FAIL"
    emit(f"  [{label}] {name}: got={got:.17g} want={want:.17g} "
         f"rel_err={err:.3e} tol={tol:.0e} ({quoted_as})")
    try:
        assert ok, (f"{name}: got={got!r} want={want!r} rel_err={err!r} "
                    f"> tol={tol!r}")
    except AssertionError as exc:
        FAILURES.append(f"{name}: {exc}")
    return ok


# ---------------------------------------------------------------------------
# (3) the table
# ---------------------------------------------------------------------------
hr("(3) TABLE: kappa, amplification, det_abs over alpha_d x x_frac "
   "(6 significant figures)")
emit("  alpha_d  x_frac      kappa        amplification      det_abs")
for alpha_d in ALPHA_D:
    for x_frac in X_FRAC:
        kappa, amplification, det_abs = conditioning(alpha_d, x_frac)
        emit(f"  {alpha_d:5.2f}   {x_frac:4.2f}   {kappa:>12.6g}   "
             f"{amplification:>12.6g}   {det_abs:>12.6g}")

# ---------------------------------------------------------------------------
# (4) positive controls
# ---------------------------------------------------------------------------
hr("(4) POSITIVE CONTROLS")

emit("")
emit("(i) alpha_d = 0: kappa == max(|tan(x/2)|, |cot(x/2)|), x = pi*x_frac, "
     f"tol {TOL_CTRL:.0e}")
for x_frac in X_FRAC:
    x = math.pi * x_frac
    t = math.tan(x / 2.0)
    analytic = max(abs(t), abs(1.0 / t))
    kappa = conditioning(0.0, x_frac)[0]
    check(f"(i) x_frac={x_frac:.2f}", kappa, analytic, TOL_CTRL,
          "max(|tan(x/2)|,|cot(x/2)|)")

emit("")
emit(f"(ii) alpha_d = 0, x_frac = 0.25: kappa == {KAPPA_REF!r} "
     f"(tol {TOL_CTRL:.0e})")
kappa = conditioning(0.0, 0.25)[0]
check("(ii) kappa(0,0.25)", kappa, KAPPA_REF, TOL_CTRL, "quoted expectation")

emit("")
emit(f"(iii) alpha_d = 0, x_frac = 0.10: kappa == {KAPPA_XF010_REF!r} "
     f"(tol {TOL_CTRL:.0e})")
kappa = conditioning(0.0, 0.10)[0]
check("(iii) kappa(0,0.10)", kappa, KAPPA_XF010_REF, TOL_CTRL, "quoted expectation")

emit("")
emit(f"(iv) alpha_d = 0: det_abs == 2*|sin(x)|, x = pi*x_frac, "
     f"tol {TOL_DET:.0e}")
for x_frac in X_FRAC:
    x = math.pi * x_frac
    want = 2.0 * abs(math.sin(x))
    det_abs = conditioning(0.0, x_frac)[2]
    check(f"(iv) x_frac={x_frac:.2f}", det_abs, want, TOL_DET, "2*|sin(x)|")

emit("")
emit(f"(v) alpha_d = 0.10, x_frac = 1.00: det_abs == 2*sinh(0.1) "
     f"(tol {TOL_DET:.0e})")
want = 2.0 * math.sinh(0.1)
det_abs = conditioning(0.10, 1.00)[2]
check("(v) det_abs(0.10,1.00)", det_abs, want, TOL_DET, "2*sinh(0.1)")

emit("")
if FAILURES:
    emit(f"!! CONTROL FAILURES ({len(FAILURES)}):")
    for f in FAILURES:
        emit(f"!!   {f}")
else:
    emit("ALL CONTROLS PASSED (i..v)")

# ---------------------------------------------------------------------------
# (5) TEM arithmetic
# ---------------------------------------------------------------------------
hr("(5) TEM ARITHMETIC (8 significant figures)")
C_LIGHT = 2.99792458e8
F_HZ = 5.83e9
F_SEP_PI = math.pi
FRACTION = 0.25            # suggest_probe_spacing default (emfit/ports.py:1267)
D_MEAS = 12.0e-3

beta_fs = 2.0 * F_SEP_PI * F_HZ / C_LIGHT
xf_meas = beta_fs * D_MEAS / math.pi
kappa_meas = conditioning(0.0, xf_meas)[0]
d_suggest = FRACTION * math.pi / beta_fs
xf_suggest = beta_fs * d_suggest / math.pi
kappa_suggest = conditioning(0.0, xf_suggest)[0]
ratio = D_MEAS / d_suggest

emit(f"  c                       = {C_LIGHT:.8g} m/s")
emit(f"  f                       = {F_HZ:.8g} Hz")
emit(f"  beta_fs = 2*pi*f/c       = {beta_fs:.8g} rad/m")
emit(f"  d                       = {D_MEAS:.8g} m")
emit(f"  x_frac = beta_fs*d/pi    = {xf_meas:.8g}")
emit(f"  kappa at that x_frac     = {kappa_meas:.8g}")
emit(f"  d_suggest = 0.25*pi/beta_fs = {d_suggest:.8g} m")
emit(f"  x_frac at d_suggest      = {xf_suggest:.8g}")
emit(f"  kappa at d_suggest       = {kappa_suggest:.8g}")
emit(f"  12.0e-3/d_suggest        = {ratio:.8g}")
emit("")
emit(f"  rule check: beta_fs*d          = {beta_fs * D_MEAS:.8g} rad")
emit(f"  rule check: 0.25*pi            = {FRACTION * math.pi:.8g} rad")
verdict = ("SATISFIES" if beta_fs * D_MEAS <= FRACTION * math.pi
           else "VIOLATES")
emit(f"  d = 12.0e-3 m {verdict} the rule beta_max*d <= 0.25*pi "
     f"(beta_max*d = {beta_fs * D_MEAS / math.pi:.8g} pi)")

# ---------------------------------------------------------------------------
# (6) closed form
# ---------------------------------------------------------------------------
hr("(6) CLOSED FORM")
K = KAPPA_REF
x_lo = 2.0 * math.atan(1.0 / K)
x_hi = math.pi - 2.0 * math.atan(1.0 / K)

emit(f"  kappa budget K          = {K:.16g}")
emit(f"  admissible x = beta*d under max(|tan(x/2)|,|cot(x/2)|) <= K:")
emit(f"    x_lo = 2*atan(1/K)    = {x_lo:.16g} rad = {x_lo / math.pi:.8g} * pi")
emit(f"    x_hi = pi - 2*atan(1/K)= {x_hi:.16g} rad = {x_hi / math.pi:.8g} * pi")

xf_lo = x_lo / math.pi
xf_hi = x_hi / math.pi
f_lo_ratio = xf_lo / FRACTION
f_hi_ratio = xf_hi / FRACTION
emit("")
emit("  separation fixed at d_suggest = 0.25*pi/beta_max  =>  "
     "x = (pi/4)*(f/f_max),")
emit("  so x in [x_lo, x_hi]  <=>  f/f_max in [x_lo/(0.25*pi), x_hi/(0.25*pi)]:")
emit(f"    f/f_max lower = {f_lo_ratio:.17g}  = rational "
     f"{Fraction(f_lo_ratio).limit_denominator(10 ** 6)}")
emit(f"    f/f_max upper = {f_hi_ratio:.17g}  = rational "
     f"{Fraction(f_hi_ratio).limit_denominator(10 ** 6)}")
kappa_at_lo = conditioning(0.0, xf_lo)[0]
kappa_at_hi = conditioning(0.0, xf_hi)[0]
emit(f"    kappa at f/f_max lower = {kappa_at_lo:.17g}  (want K = {K:.17g}, "
     f"rel_err = {rel_err(kappa_at_lo, K):.3e})")
emit(f"    kappa at f/f_max upper = {kappa_at_hi:.17g}  (want K = {K:.17g}, "
     f"rel_err = {rel_err(kappa_at_hi, K):.3e}; <= K: {kappa_at_hi <= K})")
emit("")
emit("  single fixed d = 12.0e-3 m, x_frac(f) = 2*f*d/c:")
f_025 = 0.25 * C_LIGHT / (2.0 * D_MEAS)
f_075 = 0.75 * C_LIGHT / (2.0 * D_MEAS)
emit(f"    f where beta(f)*d/pi first reaches 0.25 = {f_025:.8g} Hz")
emit(f"    f where beta(f)*d/pi first reaches 0.75 = {f_075:.8g} Hz")

_out.close()

if FAILURES:
    print("\nEXITING NONZERO: control failures recorded above.", file=sys.stderr)
    sys.exit(1)
