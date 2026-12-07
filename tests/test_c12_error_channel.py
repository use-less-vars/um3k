"""Gate C12 software tests: the DECLARED-SYSTEMATIC error channel.

Nine arms.  Six, one per property of ``predict_third_plane(..., systematic=...,
curvature=...)`` as implemented in ``emfit/c12_inversion.py``.  Arm 7 pins the
DIRECTION of the rank-1 factor against an INDEPENDENT finite difference, because
the ``_reference`` of arm 2 is sign-blind by construction: it rebuilds ``factor``
from the same pivot rule it is meant to test.  Arms 8 and 9 prove that the guard
which makes that direction explicit is live, and silent on the default fixture.
This file is
SELF-CONTAINED: it imports nothing from ``experiments/`` and it modifies nothing.
The fixture is built with the same emfit APIs ``tests/test_c12_inversion.py``
uses (``GammaSupply`` + ``cov_product_g`` + ``split_record``), copied here rather
than invented, so a change to the fixture conventions shows up in one place.

WHAT THE ARMS ARE FOR
---------------------
Arm 2 is the one that matters.  The composition once carried the amplitude term
of the error slope with a MINUS sign, and the result was not merely wrong, it was
silently the WRONG REFERENCE OBJECT: it reproduced the plus-sign diagnostic
``M2`` to 2e-9 while the nonlinear Monte Carlo puts that object 2.96 sigma /
35.3 deg away from the truth.  Every other check passed.  Arm 2 therefore asserts
BOTH directions - agreement with the minus-sign reference ``M2e`` AND disagreement
with the plus-sign object ``M2`` - so that flipping the sign again fails loudly
instead of quietly passing.

CONVENTIONS (the same ones the module uses, restated so the test does not lean on
the implementation for its own definitions)
--------------------------------------------
    J_A[k]    = hstack([_real_action(exp(-1j beta zeta)), _real_action(exp(+1j beta zeta))])
    j_beta[k] = real 2-vector of  1j zeta (a_minus exp(+1j theta) - a_plus exp(-1j theta))
    reference = einsum('nij,njk,nlk->nil', J, Sigma, J)   for J = concatenate([-J_A, j_beta],
                                                                             axis=2)
    Sigma     = blkdiag(cov_a_data[k], s**2)

NO MONTE CARLO, NO FITTED COEFFICIENT, NO FILE I/O: the whole file runs in well
under a second.
"""

import math

import numpy as np
import pytest
from dataclasses import replace

import emfit.c12_inversion as c12
import emfit.gamma_supply as gs
from emfit.c12_inversion import (
    C12_DECLARED_DIRECTION_SIGN_INCOHERENT,
    C12_DECLARED_SYSTEMATIC_INCONSISTENT,
    C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR,
    C12_PREDICTION_UNCERTAINTY_NOT_DECLARED,
    C12InversionRefused,
    DeclaredCurvature,
    DeclaredSystematic,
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

# ---------------------------------------------------------------------------
# The fixture constants: identical to tests/test_c12_inversion.py
# ---------------------------------------------------------------------------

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
COMPONENT = "V"
ZETA_M = 24.0e-3            # the third plane, independent of 0 and of d

SIGMA_D_REL = 1.0e-3
SIGMA_REL_DISC = 1.0e-4
SIGMA_REL_CLASS = 1.0e-2
CORR_LEN_HZ = 0.25 * (F_HI_HZ - F_LO_HZ)

SIGMA_V = 1.0e-9
A_PLUS = 0.8 - 0.35j
A_MINUS = 0.25 - 0.11j

AMPLIFICATION_BUDGET = 10.0
MODEL_VALIDITY_HZ = (1.0e7, 1.0e10)
MODEL_BASIS = "synthetic TEM velocity declared for this fixture only"
LENGTH_WIDTH_M = 1.0e-4
LENGTH_BASIS = "synthetic fixture: stated to exercise the contract, not measured"

# the ONE declared scalar, read off the supplier's own constants, never hardcoded
S_U = math.sqrt(SIGMA_D_REL ** 2 + SIGMA_REL_CLASS ** 2 + SIGMA_REL_DISC ** 2)

TOL_EXACT = 1.0e-12
TOL_REFERENCE = 1.0e-8      # the reference's own jac_u is finite-difference


# ---------------------------------------------------------------------------
# Fixture construction: copied from tests/test_c12_inversion.py
# ---------------------------------------------------------------------------

def _freq_axis(f_lo_hz=F_LO_HZ, f_hi_hz=F_HI_HZ, n_freq=N_FREQ):
    return np.linspace(f_lo_hz, f_hi_hz, n_freq, endpoint=False)


def _beta_of(freq_hz, beta_scale=1.0):
    return beta_scale * BETA_PER_HZ * np.asarray(freq_hz, dtype=float)


def _supply(freq_hz=None, d_m=SUPPLIER_D_M, band=(F_LO_HZ, F_HI_HZ), beta_scale=1.0):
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
        derivation_source="tests/test_c12_error_channel.py generator, a declared model",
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


def _phasor(freq_hz, zeta_m):
    theta = _beta_of(freq_hz) * zeta_m
    return A_PLUS * np.exp(-1j * theta) + A_MINUS * np.exp(1j * theta)


def _trace(freq_hz=None):
    freq = _freq_axis() if freq_hz is None else np.asarray(freq_hz, dtype=float)
    near = np.full(freq.size, A_PLUS + A_MINUS, dtype=complex)
    return np.vstack([near, _phasor(freq, SEPARATION_M)])


def _plane(label, position_m, index, step_m=SPATIAL_STEP_M):
    return Plane(
        label=label,
        position_m=position_m,
        stencil_indices=(index,),
        stencil_weights=(1.0,),
        spatial_step_m=step_m,
    )


def _record(trace=None, separation_m=SEPARATION_M):
    data = _trace() if trace is None else np.asarray(trace)
    return TwoPlaneRecord(
        component=COMPONENT,
        planes=(
            _plane("near", 0.0, NEAR_INDEX),
            _plane("far", separation_m, FAR_INDEX),
        ),
        trace=data,
        time_step_s=DT_S,
        time_origin_s=0.0,
        sample_count=int(data.shape[1]),
        skew_s=0.0,
        skew_bound_s=None,
        separation_m=separation_m,
        separation_uncertainty=LengthUncertainty(width=LENGTH_WIDTH_M, basis=LENGTH_BASIS),
        skew_corrected=False,
    )


def _beta_model(f_hz):
    return BETA_PER_HZ * f_hz


def _cov_v(bins, sigma=SIGMA_V):
    return np.array([(sigma ** 2) * np.eye(4, dtype=float) for _ in range(int(bins))])


def _admitted_record():
    record = _record()
    assert admit_two_plane_record(
        record,
        beta_model=_beta_model,
        beta_model_basis=MODEL_BASIS,
        beta_model_validity_hz=MODEL_VALIDITY_HZ,
        amplification_budget=AMPLIFICATION_BUDGET,
    ) is True
    return record


class _ThirdPlaneRecord:
    """TEST-ONLY duck-typed stand-in for a record carrying a third measured plane.

    No C11 gate admits a third plane, and ``TwoPlaneRecord`` refuses a three-row trace
    outright, so the carrier is constructed here: it exposes ``planes`` and a ``trace``
    whose third row is the generating truth at ``zeta``.  Nothing built here flows back
    into ``split_record``.
    """

    def __init__(self, planes, trace):
        self.planes = planes
        self.trace = trace


# ---------------------------------------------------------------------------
# The module's own conventions, restated here
# ---------------------------------------------------------------------------

_CACHE = {}


def _fixture():
    """The split, the declared systematic, and the carrier (built once)."""
    if _CACHE:
        return _CACHE
    supply = _supply()
    record = _admitted_record()
    freq = np.asarray(supply.freq_hz, dtype=float)
    beta = np.asarray(supply.beta, dtype=float)
    split = split_record(record, supply, cov_v=_cov_v(freq.size))
    # a carrier that DOES carry a third row: v(0), v(d), v(zeta)
    carrier = _ThirdPlaneRecord(
        planes=record.planes,
        trace=np.vstack([_trace(freq), _phasor(freq, ZETA_M)]),
    )
    systematic = DeclaredSystematic.from_supply(supply, np.arange(freq.size, dtype=int))

    n = int(freq.size)
    theta = beta * ZETA_M
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    j_a = np.empty((n, 2, 4), dtype=float)
    for k in range(n):
        j_a[k] = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
    dv_dbeta = 1j * ZETA_M * (
        np.full(n, A_MINUS, dtype=complex) * backward
        - np.full(n, A_PLUS, dtype=complex) * forward
    )
    j_beta = np.stack([dv_dbeta.real, dv_dbeta.imag], axis=1)

    _CACHE.update(
        supply=supply,
        record=record,
        split=split,
        carrier=carrier,
        systematic=systematic,
        n=n,
        beta=beta,
        j_a=j_a,
        j_beta=j_beta,
        product_covariance=np.asarray(systematic.product_covariance, dtype=float),
    )
    return _CACHE


def _rank_one_factors(blocks):
    """The pivot-column rank-1 factor of each declared (2, 2) block, as the module does."""
    factors = np.empty(blocks.shape[0:2][:1] + (2,), dtype=float)
    for k in range(blocks.shape[0]):
        block = blocks[k]
        pivot = int(np.argmax(np.diag(block)))
        assert float(block[pivot, pivot]) > 0.0
        factors[k] = block[:, pivot] / math.sqrt(float(block[pivot, pivot]))
    return factors


def _declared_scalars(blocks=None, supply=None):
    """``s_k`` per bin: pivot-column factorisation, divided by |beta_k| d_m."""
    f = _fixture()
    blocks = f["product_covariance"] if blocks is None else np.asarray(blocks, dtype=float)
    supply = f["supply"] if supply is None else supply
    factors = _rank_one_factors(blocks)
    magnitude = np.abs(np.asarray(supply.beta, dtype=float)) * float(supply.d_m)
    return np.linalg.norm(factors, axis=1) / magnitude, factors


def _reference(sign):
    """``a a^T + J_A cov_a_data J_A^T`` with the error slope's amplitude column ``-sign``.

    ``sign = -1`` is ``M2e``: the error is ``truth - prediction`` and the estimate moves
    with the declared scalar along ``dA/du = -(S c)/s``, so the two minus signs cancel and
    the amplitude term of the slope enters with a PLUS sign, ``+J_A (S c)``.  ``sign = +1``
    is ``M2``, the plus-sign diagnostic object the nonlinear MC rejects.
    """
    f = _fixture()
    j_a, j_beta, split, beta, n = (
        f["j_a"], f["j_beta"], f["split"], f["beta"], f["n"]
    )
    scalars, factors = _declared_scalars()
    beta_link = float(f["systematic"].beta_link)
    d_m = float(f["supply"].d_m)
    slope = np.empty((n, 2), dtype=float)
    for k in range(n):
        amplitudes = np.array(
            [split.a_plus[k].real, split.a_plus[k].imag,
             split.a_minus[k].real, split.a_minus[k].imag],
            dtype=float,
        )
        sens = amplitude_sensitivity(
            float(beta[k]) * SEPARATION_M, SEPARATION_M, d_m, amplitudes
        )
        slope[k] = (
            j_beta[k] * (beta_link * scalars[k] * float(beta[k]))
            - sign * (j_a[k] @ (sens @ factors[k]))
        )
    data_term = np.einsum(
        "nij,njk,nlk->nil", j_a, np.asarray(split.cov_a_data, dtype=float), j_a
    )
    return np.einsum("ni,nj->nij", slope, slope) + data_term


def _rel_dev(covariance, model):
    """``max_k ||cov - model|| / max_k ||model||`` over the per-bin Frobenius norms."""
    covariance = np.asarray(covariance, dtype=float)
    model = np.asarray(model, dtype=float)
    numerator = float(np.max(np.linalg.norm(covariance - model, axis=(1, 2))))
    denominator = float(np.max(np.linalg.norm(model, axis=(1, 2))))
    return numerator / denominator


def _error_slope_a(blocks=None):
    """``a[k]``: the error's sensitivity to the declared scalar, rebuilt in the test.

    ``a[k] = j_beta[k] (beta_link s_k beta_k) + J_A[k] (S[k] @ c[k])`` with ``S`` the
    module's own ``amplitude_sensitivity`` and ``c[k]`` the pivot-column factor.  The
    PLUS sign on the second term is the convention of the reference ``M2e``; it is
    written here, not read back from the module.
    """
    f = _fixture()
    split, beta, d_m = f["split"], f["beta"], float(f["supply"].d_m)
    j_a, j_beta, n = f["j_a"], f["j_beta"], f["n"]
    scalars, factors = _declared_scalars(blocks)
    beta_link = float(f["systematic"].beta_link)
    a = np.empty((n, 2), dtype=float)
    for k in range(n):
        amplitudes = np.array(
            [split.a_plus[k].real, split.a_plus[k].imag,
             split.a_minus[k].real, split.a_minus[k].imag],
            dtype=float,
        )
        sens = amplitude_sensitivity(float(beta[k]) * SEPARATION_M, SEPARATION_M, d_m, amplitudes)
        a[k] = (
            j_beta[k] * (beta_link * scalars[k] * float(beta[k]))
            + j_a[k] @ (sens @ factors[k])
        )
    return a


def _code_of(call):
    """The refusal code the call raises, or ``NO_REFUSAL``."""
    try:
        call()
    except C12InversionRefused as exc:
        return exc.code
    return "NO_REFUSAL"


def _curvature_coefficients():
    """Fixed, non-zero, bin-varying second- and third-order coefficients."""
    f = _fixture()
    k = np.arange(f["n"], dtype=float)
    second = np.stack([3.0e-4 * (1.0 + 0.1 * k / f["n"]), np.full(f["n"], -2.0e-4)], axis=1)
    third = np.stack([np.full(f["n"], -1.0e-5), 4.0e-5 * (1.0 + 0.05 * k / f["n"])], axis=1)
    return second, third


# ---------------------------------------------------------------------------
# 1. the default path is the amplitude channel, and says so
# ---------------------------------------------------------------------------

def test_default_is_conditional_and_flagged():
    """No declared systematic: the amplitude channel, flagged conditional, no cov_error."""
    f = _fixture()
    split, carrier, j_a, n = f["split"], f["carrier"], f["j_a"], f["n"]

    predicted = predict_third_plane(split, carrier, ZETA_M)
    independent = np.einsum("nij,njk,nlk->nil", j_a, split.cov_a, j_a)
    deviation = _rel_dev(predicted.cov_predicted, independent)

    assert deviation <= TOL_EXACT, f"cov_predicted vs independent J_A cov_a J_A^T: {deviation:.3e}"
    assert predicted.conditional_on_declared_beta is True
    assert predicted.error_channel == "AMPLITUDE_CHANNEL_CONDITIONAL_ON_DECLARED_BETA"
    assert predicted.cov_error is None
    assert predicted.cov_error_includes_declared_curvature is False
    assert predicted.predicted.shape == (n,)
    assert _code_of(predicted.prediction_uncertainty_covariance) == (
        C12_PREDICTION_UNCERTAINTY_NOT_DECLARED
    )
    print(f"[1] max_k||cov_predicted - J_A cov_a J_A^T|| / max_k||...|| = {deviation:.3e}")


# ---------------------------------------------------------------------------
# 2. THE REGRESSION GUARD: the amplitude term of the error slope ADDS
# ---------------------------------------------------------------------------

def test_amplitude_term_adds_not_subtracts():
    """The error slope's amplitude column enters with a PLUS sign: -J_A, not +J_A.

    Both directions are asserted.  Agreement with the minus-sign reference alone is not
    enough: the defect this guards against reproduced the plus-sign object ``M2`` to
    2e-9 while the nonlinear MC rejects that object at 2.96 sigma / 35.3 deg.
    """
    f = _fixture()
    predicted = predict_third_plane(
        f["split"], f["carrier"], ZETA_M, systematic=f["systematic"]
    )

    assert predicted.cov_error is not None
    assert predicted.conditional_on_declared_beta is False
    assert predicted.error_channel == "JOINT_ERROR_WITH_DECLARED_SYSTEMATIC"

    dev_minus = _rel_dev(predicted.cov_error, _reference(-1.0))   # the TRUE object, M2e
    dev_plus = _rel_dev(predicted.cov_error, _reference(+1.0))    # the WRONG object, M2

    assert dev_minus <= TOL_REFERENCE, (
        f"cov_error must match the minus-sign reference M2e: {dev_minus:.3e}"
    )
    assert dev_plus > 1.0e-1, (
        "cov_error reproduced the plus-sign object M2 "
        f"(rel dev {dev_plus:.3e}): the amplitude term of the error slope has the wrong "
        "sign again"
    )
    print(
        f"[2] rel dev to M2e (minus) = {dev_minus:.3e} (<= {TOL_REFERENCE:g}) | "
        f"rel dev to M2 (plus) = {dev_plus:.3e} (> 1e-01)"
    )


# ---------------------------------------------------------------------------
# 3. the declared systematic is ONE scalar, recovered exactly
# ---------------------------------------------------------------------------

def test_declared_scalar_is_recovered():
    """The per-bin block recovers the declared ``S_U``, with zero spread across bins."""
    f = _fixture()
    scalars, _factors = _declared_scalars()

    recovered = float(np.max(np.abs(scalars / S_U - 1.0)))
    spread = float(scalars.max() - scalars.min())

    assert f["n"] > 1
    assert recovered <= TOL_EXACT, f"max|s_k / S_U - 1| = {recovered:.3e}"
    assert spread <= TOL_EXACT, (
        f"per-bin spread of s_k = {spread:.3e} (one scalar, not one per bin)"
    )
    print(f"[3] max|s_k/S_U - 1| = {recovered:.3e} | spread = {spread:.3e}")


# ---------------------------------------------------------------------------
# 4. no double counting of cov_a_beta
# ---------------------------------------------------------------------------

def test_no_double_counting():
    """``cov_error = a a^T + J_A cov_a_data J_A^T``: the beta term sits inside ``a`` only."""
    f = _fixture()
    split, j_a, n = f["split"], f["j_a"], f["n"]
    predicted = predict_third_plane(
        f["split"], f["carrier"], ZETA_M, systematic=f["systematic"]
    )
    a = _error_slope_a()

    expected = np.empty((n, 2, 2), dtype=float)
    for k in range(n):
        expected[k] = np.outer(a[k], a[k]) + j_a[k] @ split.cov_a_data[k] @ j_a[k].T

    deviation = _rel_dev(predicted.cov_error, expected)
    decomposition = _rel_dev(
        split.cov_a,
        np.asarray(split.cov_a_data, dtype=float)
        + np.asarray(split.cov_a_beta, dtype=float),
    )

    assert decomposition <= TOL_EXACT, (
        f"split.cov_a != cov_a_data + cov_a_beta: {decomposition:.3e}"
    )
    assert deviation <= TOL_EXACT, (
        f"cov_error != a a^T + J_A cov_a_data J_A^T: {deviation:.3e} "
        "(cov_a_beta added a second time?)"
    )
    print(
        f"[4] max rel dev cov_error vs a a^T + J_A cov_a_data J_A^T = {deviation:.3e} | "
        f"cov_a decomposition = {decomposition:.3e}"
    )


# ---------------------------------------------------------------------------
# 5. the declared curvature is declared, and additive
# ---------------------------------------------------------------------------

def test_curvature_is_declared_and_additive():
    """``delta = 2 s^4 bb^T + 3 s^3 (a c^T + c a^T) + 15 s^6 cc^T``, exactly."""
    f = _fixture()
    split, carrier = f["split"], f["carrier"]
    systematic = f["systematic"]
    second, third = _curvature_coefficients()

    plain = predict_third_plane(split, carrier, ZETA_M, systematic=systematic)
    curved = predict_third_plane(
        split, carrier, ZETA_M,
        systematic=systematic,
        curvature=DeclaredCurvature(second=second, third=third, sigma_u=S_U),
    )

    assert plain.cov_error_includes_declared_curvature is False
    assert curved.cov_error_includes_declared_curvature is True

    a = _error_slope_a()          # the SAME sign convention as arm 2
    s = S_U
    expected = (
        2.0 * s ** 4 * np.einsum("ni,nj->nij", second, second)
        + 3.0 * s ** 3 * (
            np.einsum("ni,nj->nij", a, third) + np.einsum("ni,nj->nij", third, a)
        )
        + 15.0 * s ** 6 * np.einsum("ni,nj->nij", third, third)
    )

    delta = np.asarray(curved.cov_error, dtype=float) - np.asarray(plain.cov_error, dtype=float)
    deviation = _rel_dev(delta, expected)

    assert float(np.max(np.abs(delta))) > 0.0
    # ``delta`` is a difference of two (n, 2, 2) arrays of scale ||cov_error|| ~ 7e-4, so
    # its own round-off floor is eps * ||cov_error|| / ||delta|| ~ 1e-6; the assertion sits
    # one decade above that floor and nine decades below the O(1) an additive-term defect
    # would produce.
    assert deviation <= 1.0e-5, (
        "curvature increment != 2 s^4 bb^T + 3 s^3 (ac^T + ca^T) + 15 s^6 cc^T: "
        f"{deviation:.3e}"
    )
    print(
        f"[5] max rel dev of the curvature increment = {deviation:.3e} | "
        f"max_k||delta|| = {float(np.max(np.linalg.norm(delta, axis=(1, 2)))):.3e}"
    )


# ---------------------------------------------------------------------------
# 6. the three refusals are distinct, and carry their codes
# ---------------------------------------------------------------------------

def test_refusals_are_distinct():
    """Rank-2 block, a block that is not this split's, and a scalar that is not ONE."""
    f = _fixture()
    split, carrier, n = f["split"], f["carrier"], f["n"]
    blocks = f["product_covariance"]

    # (a) a block that is not rank one
    rank_two = np.array(blocks, dtype=float)
    rank_two[0] = rank_two[0] + 0.01 * np.eye(2)
    code_rank_two = _code_of(
        lambda: predict_third_plane(
            split, carrier, ZETA_M,
            systematic=DeclaredSystematic(product_covariance=rank_two),
        )
    )

    # (b) rank one, but not the block this split was built from
    scaled = 1.5 * np.asarray(blocks, dtype=float)
    code_scaled = _code_of(
        lambda: predict_third_plane(
            split, carrier, ZETA_M,
            systematic=DeclaredSystematic(product_covariance=scaled),
        )
    )

    # (c) one bin says its scalar is 2 % larger: every block is still rank one, but the
    # bins no longer agree on ONE scalar, so the split is rebuilt from that supply
    covariance = np.array(f["supply"].cov_product_G, dtype=float)
    covariance[0:2, 0:2] = covariance[0:2, 0:2] * 1.02 ** 2
    supply_two_scalars = replace(f["supply"], cov_product_G=covariance)
    split_two_scalars = split_record(f["record"], supply_two_scalars, cov_v=_cov_v(n))
    systematic_two_scalars = DeclaredSystematic.from_supply(
        supply_two_scalars, np.arange(n, dtype=int)
    )
    code_two_scalars = _code_of(
        lambda: predict_third_plane(
            split_two_scalars, carrier, ZETA_M, systematic=systematic_two_scalars
        )
    )
    per_bin = np.array(
        [covariance[2 * k:2 * k + 2, 2 * k:2 * k + 2] for k in range(n)], dtype=float
    )
    scalars, _factors = _declared_scalars(per_bin, supply=supply_two_scalars)
    spread_ratio = float(scalars.max() / scalars.min())

    assert code_rank_two == C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR, code_rank_two
    assert code_scaled == C12_DECLARED_SYSTEMATIC_INCONSISTENT, code_scaled
    assert code_two_scalars == C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR, code_two_scalars
    assert spread_ratio > 1.0 + 1.0e-9
    print(
        f"[6] rank-2 -> {code_rank_two} | block*1.5 -> {code_scaled} | "
        f"per-bin scalar spread {spread_ratio:.6f} -> {code_two_scalars}"
    )



# ---------------------------------------------------------------------------
# 7. the model cross term against a finite difference that is NOT sign-blind
# ---------------------------------------------------------------------------

H_FD = 1.0e-6            # the far-plane datum is moved to d*(1 +/- h); the split uses d
FD_REL_MAX = 1.0e-6      # the agreement the model has to reach with that difference
FD_FLIP_MIN = 1.9        # and the distance a flip of `factor` has to produce (~2.0)
FD_FLIP_MAX = 2.1


def _fd_trace(a_plus, a_minus, beta_scale=1.0, mult=1.0):
    """The two-plane trace with the far-plane datum at ``d*mult``.

    ``mult`` moves the DATA only: the record still declares ``separation_m = d`` and the
    split still runs at ``d``, so the difference below is a derivative with respect to the
    datum, not a re-declaration of the geometry.
    """
    freq = _freq_axis()
    theta = _beta_of(freq, beta_scale) * SEPARATION_M * float(mult)
    near = np.full(freq.size, a_plus + a_minus, dtype=complex)
    far = a_plus * np.exp(-1j * theta) + a_minus * np.exp(1j * theta)
    return np.vstack([near, far])


def _fd_amplitudes(split):
    """``(n, 4)`` real recovery: Re/Im of ``A+`` then Re/Im of ``A-``."""
    return np.stack(
        [split.a_plus.real, split.a_plus.imag, split.a_minus.real, split.a_minus.imag],
        axis=1,
    )


def _fd_arm(a_plus, a_minus, beta_scale=1.0):
    """``v_model`` vs ``v_fd``: the SAME cross term, one of them computed without ``factor``.

    ``v_model[k] = J_A[k] (S[k] @ c[k])`` with ``c`` the pivot-column factor of the
    declared block.  ``v_fd[k] = -S_U * J_A[k] @ (dA_hat/du)[k]``, where ``dA_hat/du`` is
    central-differenced from the RECORD: the far-plane datum is moved to ``d(1 +/- h)`` and
    the split is re-run at the DECLARED ``d``.  ``v_fd`` contains no reference to ``c`` and
    none to the pivot rule, so a flip of ``c`` against ``G`` cannot hide inside it.

    Returns ``(rel, rel_flip, denominator)`` with ``denominator = max_k ||v_fd[k]||``.
    """
    supply = _supply(beta_scale=beta_scale)
    beta = np.asarray(supply.beta, dtype=float)
    n = int(beta.size)
    cov = _cov_v(n)
    split = split_record(
        _record(trace=_fd_trace(a_plus, a_minus, beta_scale)), supply, cov_v=cov
    )
    up = split_record(
        _record(trace=_fd_trace(a_plus, a_minus, beta_scale, 1.0 + H_FD)), supply, cov_v=cov
    )
    down = split_record(
        _record(trace=_fd_trace(a_plus, a_minus, beta_scale, 1.0 - H_FD)), supply, cov_v=cov
    )
    differential = (_fd_amplitudes(up) - _fd_amplitudes(down)) / (2.0 * H_FD)
    amplitudes = _fd_amplitudes(split)

    systematic = DeclaredSystematic.from_supply(supply, np.arange(n, dtype=int))
    factors = _rank_one_factors(np.asarray(systematic.product_covariance, dtype=float))
    d_m = float(supply.d_m)
    v_model = np.empty((n, 2), dtype=float)
    v_fd = np.empty((n, 2), dtype=float)
    for k in range(n):
        j_a = np.hstack(
            [
                _real_action(np.exp(-1j * beta[k] * ZETA_M)),
                _real_action(np.exp(1j * beta[k] * ZETA_M)),
            ]
        )
        sens = amplitude_sensitivity(
            float(beta[k]) * SEPARATION_M, SEPARATION_M, d_m, amplitudes[k]
        )
        v_model[k] = j_a @ (sens @ factors[k])
        v_fd[k] = -S_U * (j_a @ differential[k])

    denominator = float(np.max(np.linalg.norm(v_fd, axis=1)))
    rel = float(np.max(np.linalg.norm(v_model - v_fd, axis=1))) / denominator
    rel_flip = float(np.max(np.linalg.norm(-v_model - v_fd, axis=1))) / denominator
    return rel, rel_flip, denominator


_FD_FIXTURES = (
    ("default", A_PLUS, A_MINUS, 1.0),
    ("A+ negated", -A_PLUS, A_MINUS, 1.0),
    ("A- rotated by 1j", A_PLUS, 1j * A_MINUS, 1.0),
    ("beta scaled 0.2", A_PLUS, A_MINUS, 0.2),
)


def test_model_cross_term_matches_an_independent_difference():
    """TWO-SIDED: the model agrees with the FD, AND the sign-flipped model is ~2.0 away.

    ``_reference`` in this file is sign-blind: it rebuilds ``factor`` from the same pivot
    rule it is meant to test, so a flip of ``factor`` against ``G`` would move both sides
    together and it would still pass.  This arm takes ``v_fd`` from the data instead.
    Negating ``factor`` alone sends ``v_model`` to ``-v_model``, so
    ``rel(-model, FD) = 2 ||v_model|| / ||v_fd|| -> 2.000000``; asserting that number too
    is what makes the arm unable to pass vacuously.
    """
    print("\n[7] model cross term vs an independent finite difference")
    for label, a_plus, a_minus, beta_scale in _FD_FIXTURES:
        rel, rel_flip, denominator = _fd_arm(a_plus, a_minus, beta_scale)
        print(
            f"    {label:<18s} rel(model, FD) = {rel:.6e} <= {FD_REL_MAX:g} | "
            f"rel(-model, FD) = {rel_flip:.6f} | ||v_fd||max = {denominator:.6e}"
        )
        assert denominator > 0.0, f"{label}: the finite difference is identically zero"
        assert rel <= FD_REL_MAX, (
            f"{label}: model vs independent FD = {rel:.3e} > {FD_REL_MAX:g}"
        )
        assert FD_FLIP_MIN <= rel_flip <= FD_FLIP_MAX, (
            f"{label}: the sign-flipped model sits {rel_flip:.6f} from the FD, expected "
            f"~2.0 in [{FD_FLIP_MIN}, {FD_FLIP_MAX}]: the arm is not discriminating"
        )


# ---------------------------------------------------------------------------
# 8. the guard that makes the direction SIGN explicit is live
# ---------------------------------------------------------------------------

class _DuckSupply:
    """TEST-ONLY carrier: the two attributes ``DeclaredSystematic.from_supply`` reads.

    It exists so a rank-1 block can be handed to ``from_supply`` DIRECTLY, bypassing
    ``GammaSupply`` and ``cov_product_g``: the supplier refuses a non-positive beta axis
    (``SUPPLIER_BAND_EDGE_UNIDENTIFIABLE``), so the incoherent case cannot be stated
    through it at all.  Nothing here is a supply the pipeline would accept.
    """

    def __init__(self, cov_product_g, G):
        self.cov_product_G = cov_product_g
        self.G = G


def test_a_negative_pivot_component_of_G_is_refused():
    """Same rank-1 block, sign of the signed product ``G`` flipped: REFUSED, not fitted.

    The block is exactly rank one with a positive pivot entry, so the pivot rule and the
    rank-1 check at ``emfit/c12_inversion.py:823-838`` both pass it, and the consumer's
    magnitude check at ``:841-846`` only requires ``|beta| * d_m > 0``, which is blind to
    the sign.  ``factor = block[:, pivot] / sqrt(block[pivot, pivot])`` has a positive
    denominator, so a negative ``G`` at the pivot yields ``-|factor|`` and the amplitude
    cross term of the error slope flips against the ``j_beta`` term and against the
    ``cov_a_beta`` the split was built with.
    """
    n = 3
    component = np.array([0.0, -S_U], dtype=float)     # pivot (index 1) is NEGATIVE
    blocks = np.array([np.outer(component, component) for _ in range(n)], dtype=float)
    covariance = np.zeros((2 * n, 2 * n), dtype=float)
    signed = np.zeros(2 * n, dtype=float)
    for k in range(n):
        covariance[2 * k:2 * k + 2, 2 * k:2 * k + 2] = blocks[k]
        signed[2 * k:2 * k + 2] = component

    assert int(np.argmax(np.diag(blocks[0]))) == 1
    assert float(blocks[0][1, 1]) > 0.0
    assert C12_DECLARED_DIRECTION_SIGN_INCOHERENT in c12.DECLARED_SYSTEMATIC_REFUSAL_CODES

    with pytest.raises(C12InversionRefused) as excinfo:
        DeclaredSystematic.from_supply(
            _DuckSupply(covariance, signed), np.arange(n, dtype=int)
        )
    assert excinfo.value.code == C12_DECLARED_DIRECTION_SIGN_INCOHERENT, excinfo.value.code

    # Control: the SAME blocks with the sign of G flipped are accepted and slice exactly,
    # so the refusal is about the DIRECTION and not about the block.
    accepted = DeclaredSystematic.from_supply(
        _DuckSupply(covariance, -signed), np.arange(n, dtype=int)
    )
    assert np.array_equal(np.asarray(accepted.product_covariance, dtype=float), blocks)
    print(
        f"\n[8] G negative at pivot -> {excinfo.value.code} | same block, G flipped -> "
        "accepted"
    )


# ---------------------------------------------------------------------------
# 9. the guard is silent on the default fixture
# ---------------------------------------------------------------------------

def test_the_direction_guard_does_not_fire_on_the_default_fixture():
    """``beta > 0`` and ``d_m > 0`` are enforced upstream, so the declared case is coherent.

    The imaginary component of the interleaved ``G = [0, beta*d_m]`` is the pivot on every
    bin here and it is positive; ``from_supply`` returns exactly the blocks the fixture
    already holds, and the declared-systematic path still produces ``cov_error``.
    """
    f = _fixture()
    supply = f["supply"]
    image = np.asarray(supply.G, dtype=float)[1::2]
    assert np.all(image > 0.0), image

    systematic = DeclaredSystematic.from_supply(supply, np.arange(f["n"], dtype=int))
    assert np.array_equal(
        np.asarray(systematic.product_covariance, dtype=float), f["product_covariance"]
    )
    predicted = predict_third_plane(f["split"], f["carrier"], ZETA_M, systematic=systematic)
    assert predicted.cov_error is not None
    print(f"\n[9] default fixture: min(Im G) = {float(np.min(image)):.6e} > 0, no refusal")
