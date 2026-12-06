"""READ-ONLY diagnostic: can the sign of the declared-systematic direction `factor`
flip relative to the product vector `G` (G = [0, beta*d_m])?

For every row of a small grid this script

  * builds the real supply / record / split exactly as `tests/test_c12_error_channel.py`
    does (same conventions, same constructors),
  * recovers `factor` from the declared (2, 2) block with the module's OWN pivot rule
    (`pivot = argmax(diag(block))`, `factor = block[:, pivot] / sqrt(block[pivot, pivot])`)
    and reports whether it equals `+S_U*G` or `-S_U*G` bin by bin,
  * computes the model's amplitude cross term      v_model[k] = J_A[k] @ (S[k] @ factor[k])
  * computes an INDEPENDENT finite-difference cross term from the DATA: the far plane is
    moved to d*(1 +/- h), the split is re-run at the DECLARED d, and the recovered
    amplitudes are central-differenced,
        v_fd[k] = -S_U * J_A[k] @ (dAhat/du)[k],
    which is the same object with no reference to `factor` at all,
  * reports  rel = max_k ||v_model - v_fd|| / max_k ||v_fd||  (denominator printed) and
    the same with `factor` negated, i.e. whether flipping sign(factor) alone repairs it.

The test's own reference (`_reference(+-1)`) is NOT used for the sign verdict: it takes
`factor` from the same pivot rule, so it is sign-blind by construction.
"""

import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from emfit.c12_inversion import (  # noqa: E402
    C12InversionRefused,
    DeclaredSystematic,
    _real_action,
    amplitude_sensitivity,
    split_record,
)
import emfit.gamma_supply as gs  # noqa: E402
from emfit.gamma_supply import GammaSupply, cov_product_g  # noqa: E402
from emfit.two_plane_acquisition import (  # noqa: E402
    LengthUncertainty,
    Plane,
    TwoPlaneRecord,
)

F_LO_HZ = 4.8e9
F_HI_HZ = 5.2e9
N_FREQ = 32
TEM_VELOCITY_M_PER_S = 2.0e8
BETA_PER_HZ = 2.0 * math.pi / TEM_VELOCITY_M_PER_S
SEPARATION_M = 12.0e-3
SUPPLIER_D_M = 10.0e-3
SPATIAL_STEP_M = 1.0e-3
DT_S = 1.0e-11
ZETA_M = 24.0e-3
CORR_LEN_HZ = 0.25 * (F_HI_HZ - F_LO_HZ)
SIGMA_D_REL = 1.0e-3
SIGMA_REL_DISC = 1.0e-4
SIGMA_REL_CLASS = 1.0e-2
SIGMA_V = 1.0e-9
A_PLUS = 0.8 - 0.35j
A_MINUS = 0.25 - 0.11j
S_U = math.sqrt(SIGMA_D_REL ** 2 + SIGMA_REL_CLASS ** 2 + SIGMA_REL_DISC ** 2)
H_FD = 1.0e-6


def _freq(n=N_FREQ):
    return np.linspace(F_LO_HZ, F_HI_HZ, int(n), endpoint=False)


def _supply(freq, beta, d_m):
    n = int(beta.size)
    stacked = np.zeros(2 * n, dtype=float)
    stacked[1::2] = beta * d_m
    cov = cov_product_g(
        freq, beta, d_m, SIGMA_D_REL, SIGMA_REL_DISC, SIGMA_REL_CLASS, CORR_LEN_HZ
    )
    return GammaSupply(
        freq_hz=freq,
        beta=beta,
        d_m=d_m,
        g=1j * beta,
        G=stacked,
        cov_product_G=cov,
        derivation_class=gs.DERIVATION_CLASS_ANALYTIC_MODEL,
        derivation_source="_diag_sign_sweep.py, declared model",
        lineage=frozenset(),
        independence_basis=gs.INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY,
        shared_channels_checked=None,
        cross_covariance=None,
        product_form=gs.PRODUCT_FORM_DIAGONAL_PRODUCT,
        freq_bin_correlation=gs.FREQ_BIN_CORRELATION_CORRELATED_BINS,
        label=gs.LABEL_MODEL_SYNTHETIC,
        lossy_claimed=False,
        band=(F_LO_HZ, F_HI_HZ),
        sigma_d_rel=SIGMA_D_REL,
        sigma_rel_disc=SIGMA_REL_DISC,
        sigma_rel_class=SIGMA_REL_CLASS,
        corr_len_hz=CORR_LEN_HZ,
    )


def _cov_v(bins):
    return np.array([(SIGMA_V ** 2) * np.eye(4, dtype=float) for _ in range(int(bins))])


_PLANES = (
    Plane("near", 0.0, (0,), (1.0,), SPATIAL_STEP_M),
    Plane("far", SEPARATION_M, (12,), (1.0,), SPATIAL_STEP_M),
)


def _record(freq, beta, a_plus, a_minus, mult=1.0):
    near = np.full(freq.size, a_plus + a_minus, dtype=complex)
    theta = beta * SEPARATION_M * float(mult)
    far = a_plus * np.exp(-1j * theta) + a_minus * np.exp(1j * theta)
    return TwoPlaneRecord(
        component="V",
        planes=_PLANES,
        trace=np.vstack([near, far]),
        time_step_s=DT_S,
        time_origin_s=0.0,
        sample_count=int(freq.size),
        skew_s=0.0,
        skew_bound_s=None,
        separation_m=SEPARATION_M,
        separation_uncertainty=LengthUncertainty(width=1.0e-4, basis="diag-fixture"),
        skew_corrected=False,
    )


def _amplitudes(split, n):
    out = np.empty((n, 4), dtype=float)
    for k in range(n):
        out[k] = (split.a_plus[k].real, split.a_plus[k].imag,
                  split.a_minus[k].real, split.a_minus[k].imag)
    return out


def _factors(blocks, n):
    factors = np.zeros((n, 2), dtype=float)
    pivots = set()
    for k in range(n):
        block = blocks[k]
        pivot = int(np.argmax(np.diag(block)))
        pivots.add(pivot)
        factors[k] = block[:, pivot] / math.sqrt(float(block[pivot, pivot]))
    return factors, sorted(pivots)


def _one_row(label, a_plus=A_PLUS, a_minus=A_MINUS, beta_scale=1.0,
             d_m=SUPPLIER_D_M, n=N_FREQ):
    freq = _freq(n)
    beta = beta_scale * BETA_PER_HZ * freq
    supply = _supply(freq, beta, d_m)
    cov = _cov_v(n)
    split = split_record(_record(freq, beta, a_plus, a_minus, 1.0), supply, cov_v=cov)
    systematic = DeclaredSystematic.from_supply(supply, np.arange(n, dtype=int))
    blocks = np.asarray(systematic.product_covariance, dtype=float)
    factors, pivots = _factors(blocks, n)

    G_im = np.asarray(supply.G, dtype=float)[1::2]
    ratio = factors[:, 1] / (S_U * G_im)
    plus = int(np.sum(ratio > 0.0))
    minus = int(np.sum(ratio < 0.0))

    # the model's cross term, and the independent finite-difference cross term
    theta = beta * ZETA_M
    j_a = np.empty((n, 2, 4), dtype=float)
    for k in range(n):
        j_a[k] = np.hstack([_real_action(np.exp(-1j * theta[k])),
                            _real_action(np.exp(1j * theta[k]))])
    sp = split_record(_record(freq, beta, a_plus, a_minus, 1.0 + H_FD), supply, cov_v=cov)
    sm = split_record(_record(freq, beta, a_plus, a_minus, 1.0 - H_FD), supply, cov_v=cov)
    fd = (_amplitudes(sp, n) - _amplitudes(sm, n)) / (2.0 * H_FD)
    amp = _amplitudes(split, n)

    v_model = np.empty((n, 2), dtype=float)
    v_fd = np.empty((n, 2), dtype=float)
    for k in range(n):
        sens = amplitude_sensitivity(float(beta[k]) * SEPARATION_M, SEPARATION_M, d_m, amp[k])
        v_model[k] = j_a[k] @ (sens @ factors[k])
        v_fd[k] = -S_U * (j_a[k] @ fd[k])

    denom = float(np.max(np.linalg.norm(v_fd, axis=1)))
    num = float(np.max(np.linalg.norm(v_model - v_fd, axis=1)))
    num_flip = float(np.max(np.linalg.norm(-v_model - v_fd, axis=1)))
    rel = num / denom
    rel_flip = num_flip / denom

    print(f"{label:<22s} sign(ImG)={int(np.sign(G_im[0])):+d} sign(beta)={int(np.sign(beta[0])):+d} "
          f"pivot={pivots} factor=+S_U*G in {plus}/{n} (-{minus})  "
          f"||v_fd||max={denom:.6e}")
    print(f"{'':<22s}   rel(model, FD) = {num:.6e}/{denom:.6e} = {rel:.6e}   "
          f"rel(-model, FD) = {num_flip:.6e}/{denom:.6e} = {rel_flip:.6e}   "
          f"-> {'FD agrees' if rel <= 1.0e-3 else ('FD DISAGREES (flip repairs)' if rel_flip <= 1.0e-3 else 'FD DISAGREES')}")
    return {"label": label, "rel": rel, "rel_flip": rel_flip, "plus": plus,
            "minus": minus, "denom": denom, "n": n,
            "sign_beta": int(np.sign(beta[0])), "sign_G": int(np.sign(G_im[0]))}


ROWS = [
    ("(a) default", {}),
    ("(b) A+ -> -A+", dict(a_plus=-A_PLUS)),
    ("(c) A- -> -A-", dict(a_minus=-A_MINUS)),
    ("(d) both negated", dict(a_plus=-A_PLUS, a_minus=-A_MINUS)),
    ("(e) A+ *= 1j", dict(a_plus=1j * A_PLUS)),
    ("(f) A- *= 1j", dict(a_minus=1j * A_MINUS)),
    ("(g) beta*0.2", dict(beta_scale=0.2)),
    ("(h) beta*5", dict(beta_scale=5.0)),
    ("(i) beta negated", dict(beta_scale=-1.0)),
    ("(j) d_m halved", dict(d_m=0.5 * SUPPLIER_D_M)),
    ("(k) extra frequency", dict(n=N_FREQ + 1)),
]


def main():
    np.set_printoptions(precision=6, suppress=False, linewidth=160)
    print("=" * 118)
    print("STEP 1  GRID SWEEP:  factor vs G, and the model cross term vs an independent FD")
    print(f"        fixture: N={N_FREQ}  d={SEPARATION_M}  d_m={SUPPLIER_D_M}  zeta={ZETA_M}  "
          f"S_U={S_U:.12e}  h_FD={H_FD:g}")
    print("=" * 118)
    done = []
    for label, kwargs in ROWS:
        try:
            done.append(_one_row(label, **kwargs))
        except C12InversionRefused as exc:
            print(f"{label:<22s} refused: {exc.code}")
            print(f"{'':<22s}   message: {exc}")
        except Exception as exc:  # noqa: BLE001 - report the exact type, never guess
            print(f"{label:<22s} refused: {type(exc).__name__}")
            print(f"{'':<22s}   message: {exc}")

    print("=" * 118)
    print("STEP 2  any disagreement?")
    print("=" * 118)
    bad = [r for r in done if not r["rel"] <= 1.0e-3]
    if not bad:
        print("  none: every row has rel(model, FD) <= 1e-3 -> factor == +S_U*G is right in all rows")
    else:
        for r in bad:
            print(f"  {r['label']}: rel={r['rel']:.6e}  rel(-model)={r['rel_flip']:.6e}  "
                  f"sign(beta)={r['sign_beta']:+d}  sign(Im G)={r['sign_G']:+d}  "
                  f"factor=+S_U*G in {r['plus']}/{r['n']}, -S_U*G in {r['minus']}/{r['n']}")
    print()
    print("STEP 3  (i) beta is DEFINED positive: experiments/c12_chain.py:162-163 "
          "TEM_VELOCITY=2.0e8, BETA_PER_HZ=2*pi/v; experiments/c12_chain.py:201-203 "
          "_beta_of = beta_scale*BETA_PER_HZ*f.")
    print("        No beta>0 validation exists in emfit: emfit/c12_inversion.py:841-846 only "
          "requires |beta|*d_m > 0 (SIGN-BLIND), and the pivot rule at")
    print("        emfit/c12_inversion.py:823-831 takes sqrt(block[pivot,pivot]) so a declared "
          "covariance can only ever yield a POSITIVE factor component.")
    print("        (ii) G = [0, beta*d_m] -> sign(G_pivot) = sign(beta*d_m) = -1 iff beta*d_m < 0.")


if __name__ == "__main__":
    main()
