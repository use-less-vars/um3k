"""experiments/c12_diag.py -- PURE DIAGNOSTIC.  Prints numbers only, asserts nothing.

Builders copied from experiments/c12_chain.py (which reproduces the anchors exactly);
emfit/ and tests/ are neither modified nor bypassed.
"""

import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import emfit.c12_inversion as c12
import emfit.gamma_supply as gs
from emfit.c12_inversion import (
    _real_action,
    amplitude_sensitivity,
    predict_third_plane,
    split_record,
)
from emfit.gamma_supply import GammaSupply, cov_product_g
from emfit.two_plane_acquisition import (
    LengthUncertainty,
    Plane,
    TwoPlaneRecord,
    admit_two_plane_record,
)

F_LO_HZ = 4.8e9
F_HI_HZ = 5.2e9
N_FREQ = 32
TEM_VELOCITY_M_PER_S = 2.0e8
BETA_PER_HZ = 2.0 * math.pi / TEM_VELOCITY_M_PER_S
SEPARATION_M = 12.0e-3
SUPPLIER_D_M = 10.0e-3
SPATIAL_STEP_M = 1.0e-3
NEAR_INDEX = 0
FAR_INDEX = 12
DT_S = 1.0e-11
SIGMA_D_REL = 1.0e-3
SIGMA_REL_DISC = 1.0e-4
SIGMA_REL_CLASS = 1.0e-2
CORR_LEN_HZ = 0.25 * (F_HI_HZ - F_LO_HZ)
SIGMA_V = 1.0e-9
A_PLUS = 0.8 - 0.35j
A_MINUS = 0.25 - 0.11j
ZETA_M = 2.0 * SEPARATION_M
MODEL_BASIS = "synthetic TEM velocity declared for this fixture only"
LENGTH_BASIS = "synthetic fixture: stated to exercise the contract, not measured"


def _freq_axis():
    return np.linspace(F_LO_HZ, F_HI_HZ, N_FREQ, endpoint=False)


def _beta_of(freq_hz, beta_scale=1.0):
    return beta_scale * BETA_PER_HZ * np.asarray(freq_hz, dtype=float)


def _supply(freq_hz=None, beta_scale=1.0, d_m=SUPPLIER_D_M, band=(F_LO_HZ, F_HI_HZ)):
    freq = _freq_axis() if freq_hz is None else np.asarray(freq_hz, dtype=float)
    beta = _beta_of(freq, beta_scale)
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
        derivation_source="tests/test_c12_inversion.py generator, a declared model",
        lineage=frozenset(),
        independence_basis=gs.INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY,
        shared_channels_checked=None,
        cross_covariance=None,
        product_form=gs.PRODUCT_FORM_DIAGONAL_PRODUCT,
        freq_bin_correlation=gs.FREQ_BIN_CORRELATION_CORRELATED_BINS,
        label=gs.LABEL_MODEL_SYNTHETIC,
        lossy_claimed=False,
        band=band,
        sigma_d_rel=SIGMA_D_REL,
        sigma_rel_disc=SIGMA_REL_DISC,
        sigma_rel_class=SIGMA_REL_CLASS,
        corr_len_hz=CORR_LEN_HZ,
    )


def _phasor(freq_hz, zeta_m, beta_scale=1.0):
    theta = _beta_of(freq_hz, beta_scale) * zeta_m
    return A_PLUS * np.exp(-1j * theta) + A_MINUS * np.exp(1j * theta)


def _trace():
    freq = _freq_axis()
    near = np.full(freq.size, A_PLUS + A_MINUS, dtype=complex)
    far = _phasor(freq, SEPARATION_M)
    return np.vstack([near, far])


def _plane(label, position_m, index, step_m=SPATIAL_STEP_M):
    return Plane(
        label=label,
        position_m=position_m,
        stencil_indices=(index,),
        stencil_weights=(1.0,),
        spatial_step_m=step_m,
    )


def _record(trace=None, separation_m=SEPARATION_M):
    data = _trace() if trace is None else trace
    rows = int(data.shape[1])
    return TwoPlaneRecord(
        component="V",
        planes=(
            _plane("near", 0.0, NEAR_INDEX),
            _plane("far", separation_m, FAR_INDEX),
        ),
        trace=data,
        time_step_s=DT_S,
        time_origin_s=0.0,
        sample_count=int(rows),
        skew_s=0.0,
        skew_bound_s=None,
        separation_m=separation_m,
        separation_uncertainty=LengthUncertainty(width=1.0e-4, basis=LENGTH_BASIS),
        skew_corrected=False,
    )


def _beta_model(f_hz):
    return BETA_PER_HZ * f_hz


def _admit(record):
    return admit_two_plane_record(
        record,
        beta_model=_beta_model,
        beta_model_basis=MODEL_BASIS,
        beta_model_validity_hz=(1.0e7, 1.0e10),
        amplification_budget=10.0,
    )


def _cov_v(bins, sigma=SIGMA_V):
    return np.array([(sigma ** 2) * np.eye(4, dtype=float) for _ in range(int(bins))])


class _Carrier:
    """Test-only carrier for a third trace row: the real record refuses three rows."""

    def __init__(self, planes, trace):
        self.planes = planes
        self.trace = trace


def p(label, value):
    print(f"{label} {float(value):.6e}", flush=True)


def main():
    freq = _freq_axis()
    bins = int(freq.size)
    cov_v = _cov_v(bins)
    record2 = _record()
    carrier = _Carrier(
        record2.planes, np.vstack([record2.trace, _phasor(freq, ZETA_M)])
    )
    print(f"ADMIT {_admit(record2)!r}", flush=True)
    print(f"BINS {bins}", flush=True)

    for scale in (1.0, 0.8, 1.2):
        print(f"--- s={scale!r} ---", flush=True)
        supply = _supply(beta_scale=scale)
        split = split_record(record2, supply, cov_v=cov_v)

        # 1. bin 0 covariance budget
        p("MAXABS_COV_A_DATA_K0", np.max(np.abs(split.cov_a_data[0])))
        p("MAXABS_COV_A_BETA_K0", np.max(np.abs(split.cov_a_beta[0])))
        p("MAXABS_COV_A_K0", np.max(np.abs(split.cov_a[0])))
        p(
            "RATIO_BETA_OVER_DATA_K0",
            np.max(np.abs(split.cov_a_beta[0])) / np.max(np.abs(split.cov_a_data[0])),
        )

        # 2. the supplier's declared product uncertainty at bin 0
        sigma_u = math.sqrt(float(supply.cov_product_G[1, 1]))
        u = float(supply.beta[0]) * float(supply.d_m)
        p("SIGMA_U", sigma_u)
        p("U", u)
        p("SIGMA_U_OVER_U", sigma_u / u)

        # 3. amplitude sensitivity at x0 (declared beta at bin 0)
        x0 = float(supply.beta[0]) * SEPARATION_M
        a_vector = np.array([A_PLUS.real, A_PLUS.imag, A_MINUS.real, A_MINUS.imag])
        sensitivity = amplitude_sensitivity(x0, SEPARATION_M, SUPPLIER_D_M, a_vector)
        print(f"X0 {x0:.6e}", flush=True)
        print(f"AMPLITUDE_SENSITIVITY {x0:.6e}", flush=True)
        for row in sensitivity:
            print("  " + "  ".join(f"{v:.6e}" for v in row), flush=True)

        # 4. the declared third-plane covariance against the measured scale
        prediction = predict_third_plane(split, carrier, ZETA_M)
        per_bin = np.array(
            [math.sqrt(float(np.trace(prediction.cov_predicted[k]))) for k in range(bins)]
        )
        p("SQRT_TRACE_COV_PREDICTED_K0", per_bin[0])
        p("SQRT_TRACE_COV_PREDICTED_K1", per_bin[1])
        total = float(np.sum(per_bin ** 2))
        p("SQRT_SUM_TRACE_COV_PREDICTED", math.sqrt(total))
        measured = prediction.measured
        rms_measured = math.sqrt(float(np.mean(np.abs(measured) ** 2)))
        p("RMS_MEASURED", rms_measured)
        p("DECLARED_SIGMA_REL", math.sqrt(float(np.mean(per_bin ** 2))) / rms_measured)
        p(
            "DECLARED_SIGMA_REL_GLOBAL",
            math.sqrt(total) / math.sqrt(float(np.sum(np.abs(measured) ** 2))),
        )

        # 5. the realised bias against that declared sigma
        error = prediction.prediction_error
        p("REL_ERR", np.linalg.norm(error) / np.linalg.norm(measured))
        p("R_OVER_DECLARED", np.linalg.norm(error) / math.sqrt(total))

        # 6. the same total from cov_a alone and from cov_a_data alone
        beta = np.asarray(split.beta, dtype=float)
        theta = beta * ZETA_M
        for name, covariance in (
            ("COV_A", split.cov_a),
            ("COV_A_DATA", split.cov_a_data),
        ):
            acc = 0.0
            for k in range(bins):
                jacobian = np.hstack(
                    [
                        _real_action(np.exp(-1j * theta[k])),
                        _real_action(np.exp(1j * theta[k])),
                    ]
                )
                acc += float(np.trace(jacobian @ covariance[k] @ jacobian.T))
            p(f"SQRT_SUM_TRACE_FROM_{name}", math.sqrt(acc))
        acc_data = 0.0
        acc_both = 0.0
        for k in range(bins):
            jacobian = np.hstack(
                [
                    _real_action(np.exp(-1j * theta[k])),
                    _real_action(np.exp(1j * theta[k])),
                ]
            )
            acc_data += float(np.trace(jacobian @ split.cov_a_data[k] @ jacobian.T))
            acc_both += float(np.trace(jacobian @ split.cov_a[k] @ jacobian.T))
        p(
            "RATIO_FROM_COV_A_OVER_FROM_COV_A_DATA",
            math.sqrt(acc_both) / math.sqrt(acc_data),
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
