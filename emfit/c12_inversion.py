"""Gate C12 -- forward/backward separation on an admitted two-plane record.

C12 is the SECOND gate that ``docs/design/te_rulings_v7b.md:37-38`` demands: a two-plane
acquisition gate does not by itself qualify a reflection estimator, so the separation
that would carry that estimator is qualified separately, here.

What this module does: given an admitted C11 record and a supplied propagation constant
it reports the pair ``(A+, A-)`` at the near plane, ``Gamma = A- / A+`` there, the
conditioning of the split, the two covariance contributions kept separate, and the two
distances that the record and the supplier each name.  The 2x2 is not copied a third
time: the split is :func:`emfit.ports.travelling_waves`, as spec section 3 directs.

What this module does NOT do, in words, because the words are the contract:

* It is a second gate, and it PASSES NO PHYSICAL VALIDATION.  Nothing it reports is
  MEASURED, and a passing split is not evidence that a physical reflection coefficient
  is right.
* The propagation constant is MODEL/SYNTHETIC.  It arrives in a
  :class:`emfit.gamma_supply.GammaSupply`, which is built from a supplied model and
  declares a covariance for it; C12 estimates no beta and invents none.
* ``alpha`` is CONSTRAINED TO ZERO BY THE MODEL and losslessness is NOT PHYSICALLY
  VALIDATED: ``alpha_treatment`` is fixed to ``"CONSTRAINED_ZERO_BY_MODEL"`` and
  ``losslessness_physically_validated`` is fixed to ``False`` on every object this
  module returns.  The supplier's ``lossy_claimed = False`` means "no lossy claim is
  made", never "losslessness demonstrated".
* The TWO-PLANE RESIDUAL IS PROHIBITED AS VALIDATION.  The system is square, so its
  algebraic residual is bounded by roughly ``cond2 * eps`` BY CONSTRUCTION and carries no
  correctness information whatever; the quantity exists only under the name
  ``roundoff_residual_rel``, and a caller who asks for a validation verdict from
  two-plane data is refused with ``C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION``.  No code
  path here returns a verdict, and ``validation_status`` is fixed to
  ``"NOT_ASSESSED_NO_INDEPENDENT_OBSERVATION"``.
* The ONLY AUTHORISED INDEPENDENT CHECK is a THIRD plane, used for PREDICTION ONLY and
  never for estimation: :func:`predict_third_plane` propagates ``(A+, A-)`` and their
  covariance forward and compares them with a third sample when the record carries one,
  and nothing it returns can flow back into :func:`split_record`.

A ``GammaSupplyRefused`` raised by the supplier is never caught, wrapped or re-coded
here; it propagates unchanged (spec section 8).  The seven codes below are this gate's
whole vocabulary and no eighth one exists without amending the note.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass, field
from numbers import Real
from typing import Tuple

import numpy as np

from emfit.gamma_supply import GammaSupply, GammaSupplyRefused
from emfit.ports import travelling_waves
from emfit.two_plane_acquisition import derived_separation_m


# DECLARED, NOT DERIVED: the amplification at which this gate refuses to separate a pair.
# Spec section 4 fixes the number and derives nothing from it.  Its only meaning is the
# one stated there: cond2(M) = 1.0e3 corresponds to |sin(beta d)| = 2e-3, so the gate
# refuses when the split's denominator is that small.
COND_MAX = 1.0e3

# DECLARED convention, not derived: the resolvability floor on |A+|, in units of its own
# standard deviation (spec section 5).  It travels on every output object.
RATIO_FLOOR_SIGMAS = 3.0

# DECLARED: how close to an estimation plane a third plane may sit before it is that same
# plane.  Expressed relative to the recorded separation d, the only length here that
# makes the number dimensionless.
THIRD_PLANE_INDEPENDENCE_REL_TOL = 1.0e-9


# The whole refusal vocabulary of this gate, in the order spec section 8 fixes.  A
# C12InversionRefused accepts nothing outside this tuple, and the supplier's vocabulary
# is disjoint from it: no code here begins with GAMMA_ or SUPPLIER_, and none of the
# supplier's eleven appears below.
C12_CONDITIONING_ABOVE_BOUND = "C12_CONDITIONING_ABOVE_BOUND"
C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ = "C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ"
C12_DATA_SHAPE_MISMATCH = "C12_DATA_SHAPE_MISMATCH"
C12_NO_DATA_UNCERTAINTY = "C12_NO_DATA_UNCERTAINTY"
C12_RATIO_NOT_RESOLVABLE = "C12_RATIO_NOT_RESOLVABLE"
C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION = "C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION"
C12_THIRD_PLANE_NOT_INDEPENDENT = "C12_THIRD_PLANE_NOT_INDEPENDENT"

# ADDITIVE vocabulary for the declared-systematic path.  ``REFUSAL_CODES`` above stays
# exactly seven codes and is unchanged: the two-plane gate's vocabulary is frozen, and a
# declared systematic is a different claim, refused with its own four codes.  The
# fourth, ``C12_DECLARED_DIRECTION_SIGN_INCOHERENT``, states the dependency the
# factorisation at :823-831 has on the SIGN of the product vector G and is raised by
# ``DeclaredSystematic.from_supply``, before any covariance reaches the consumer.
C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR = "C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR"
C12_DECLARED_SYSTEMATIC_INCONSISTENT = "C12_DECLARED_SYSTEMATIC_INCONSISTENT"
C12_PREDICTION_UNCERTAINTY_NOT_DECLARED = "C12_PREDICTION_UNCERTAINTY_NOT_DECLARED"
C12_DECLARED_DIRECTION_SIGN_INCOHERENT = "C12_DECLARED_DIRECTION_SIGN_INCOHERENT"

DECLARED_SYSTEMATIC_REFUSAL_CODES: Tuple[str, ...] = (
    C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR,
    C12_DECLARED_SYSTEMATIC_INCONSISTENT,
    C12_PREDICTION_UNCERTAINTY_NOT_DECLARED,
    C12_DECLARED_DIRECTION_SIGN_INCOHERENT,
)

REFUSAL_CODES: Tuple[str, ...] = (
    C12_CONDITIONING_ABOVE_BOUND,
    C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ,
    C12_DATA_SHAPE_MISMATCH,
    C12_NO_DATA_UNCERTAINTY,
    C12_RATIO_NOT_RESOLVABLE,
    C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION,
    C12_THIRD_PLANE_NOT_INDEPENDENT,
)


class C12InversionRefused(Exception):
    """C12's refusal: one of :data:`REFUSAL_CODES`, plus prose naming the trigger.

    The code is a fixed vocabulary member (an unknown code is a programming error and
    raises ``ValueError``); the detail names the bin, plane, value or request
    responsible.  This mirrors ``emfit.gamma_supply.GammaSupplyRefused``
    (``emfit/gamma_supply.py:198-214``) and is deliberately a DIFFERENT type, so no
    consumer can mistake a supplier refusal for a gate refusal or the other way round.
    """

    def __init__(self, code: str, detail: str = "") -> None:
        if code not in REFUSAL_CODES and code not in DECLARED_SYSTEMATIC_REFUSAL_CODES:
            raise ValueError(
                f"{code!r} is not one of REFUSAL_CODES or "
                "DECLARED_SYSTEMATIC_REFUSAL_CODES"
            )
        self.code = code
        self.detail = detail
        super().__init__(code, detail)

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}" if self.detail else self.code


# ----------------------------------------------------------------------
# the interleaved real layout (spec section 5)
# ----------------------------------------------------------------------
def _real_action(w: complex) -> np.ndarray:
    """The 2x2 real matrix by which multiplication by ``w`` acts on an (Re, Im) pair.

    ``w (u + j v) = (Re w u - Im w v) + j (Im w u + Re w v)``, so the block is
    ``[[Re w, -Im w], [Im w, Re w]]``.  One helper serves both the amplitude Jacobians
    and the phasor Jacobians, so a sign cannot be written one way here and another way
    there.
    """
    value = complex(w)
    return np.array(
        [[value.real, -value.imag], [value.imag, value.real]], dtype=float
    )


def _interleaved(complex_matrix) -> np.ndarray:
    """The real map on interleaved pairs that a complex matrix induces, block by block."""
    matrix = np.asarray(complex_matrix, dtype=complex)
    size = int(matrix.shape[0])
    real = np.zeros((2 * size, 2 * size), dtype=float)
    for row in range(size):
        for column in range(size):
            real[2 * row:2 * row + 2, 2 * column:2 * column + 2] = _real_action(
                matrix[row, column]
            )
    return real


def _complex_pair_matrix(x: float) -> np.ndarray:
    """The 2x2 complex map ``(A+, A-) -> (v1, v2)`` at ``x = beta d``.

    It IS the two equations, written once: ``v1 = A+ + A-`` and
    ``v2 = A+ exp(-j x) + A- exp(+j x)``, i.e. first row ``(1, 1)`` and second row
    ``(exp(-j x), exp(+j x))``.  ``M`` is never typed out in real form; the real 4x4
    below is derived from this matrix.
    """
    return np.array(
        [[1.0 + 0.0j, 1.0 + 0.0j], [cmath.exp(-1j * x), cmath.exp(1j * x)]],
        dtype=complex,
    )


def _complex_derivative_matrix(x: float) -> np.ndarray:
    """``dM/dx``: ``[[0, 0], [-j exp(-j x), +j exp(+j x)]]``."""
    return np.array(
        [
            [0.0 + 0.0j, 0.0 + 0.0j],
            [-1j * cmath.exp(-1j * x), 1j * cmath.exp(1j * x)],
        ],
        dtype=complex,
    )


def real_layout_matrix(x: float) -> np.ndarray:
    """The real 4x4 ``M`` acting on ``(Re A+, Im A+, Re A-, Im A-)`` at ``x = beta d``.

    Derived, not typed: it is :func:`_complex_pair_matrix` embedded pair by pair, so the
    rows it produces are a consequence of the two equations and not a second statement
    of them.  With ``c = cos x`` and ``s = sin x`` those rows are

        ``[ 1, 0, 1,  0]``
        ``[ 0, 1, 0,  1]``
        ``[ c, s, c, -s]``
        ``[-s, c, s,  c]``

    which ``tests/test_c12_inversion.py`` measures against exactly these four rows, to
    ``1e-15`` relative, alongside a cross-check that this matrix maps ``v`` to
    ``(A+, A-)`` as the complex 2x2 does.
    """
    return _interleaved(_complex_pair_matrix(x))


def real_layout_derivative(x: float) -> np.ndarray:
    """The real 4x4 ``dM/dx`` at ``x = beta d``, derived from the complex derivative.

    With ``c = cos x`` and ``s = sin x`` the rows are

        ``[ 0,  0, 0,  0]``
        ``[ 0,  0, 0,  0]``
        ``[-s,  c, -s, -c]``
        ``[-c, -s,  c, -s]``
    """
    return _interleaved(_complex_derivative_matrix(x))


def conditioning(x: float) -> float:
    """``cond2(M) = sqrt((1 + |cos x|) / (1 - |cos x|))``, from spec section 4.

    ``M^H M`` has eigenvalues ``2 (1 - |cos x|)`` and ``2 (1 + |cos x|)``, so this is the
    2-norm condition number of the split: the factor by which a relative perturbation of
    the data can be amplified into ``(A+, A-)``.  It depends on ``beta d mod pi`` only.
    At ``|cos x| == 1`` the expression is infinite and returned as such: no finite
    conditioning can be stated where the split does not exist.
    """
    abs_cos = abs(math.cos(x))
    if abs_cos >= 1.0:
        return math.inf
    return math.sqrt((1.0 + abs_cos) / (1.0 - abs_cos))


def amplitude_sensitivity(x: float, d: float, d_m: float, amplitudes) -> np.ndarray:
    """The 4x2 real sensitivity ``S`` of ``A`` to the two components of ``G``, one bin.

    ``A = M^-1 v``, so differentiating ``M A = v`` gives ``dA = -M^-1 (dM) A``.  ``G``
    enters ``M`` only through ``x = beta d``: ``Re G`` does not enter it at all, while
    ``Im G = beta d_m`` gives ``dx/dIm G = d / d_m``.  Hence

        ``S[:, 0] = -M^-1 (dM/dRe G) A``    with ``dM/dRe G`` an explicit zero 4x4
        ``S[:, 1] = -M^-1 (d/d_m) (dM/dx) A``

    The first column is therefore EXACTLY zero, and that zero is COMPUTED by the matrix
    product rather than skipped: spec section 5 requires the covariance contract to be
    exercised, not assumed, and forbids optimising the zero column away.

    ``amplitudes`` is ``(Re A+, Im A+, Re A-, Im A-)``.  Returns ``float64`` ``(4, 2)``.
    """
    matrix = real_layout_matrix(x)
    inverse = np.linalg.inv(matrix)
    amplitude_vector = np.asarray(amplitudes, dtype=float).reshape(4)
    derivative_re = np.zeros((4, 4), dtype=float)
    derivative_im = (float(d) / float(d_m)) * real_layout_derivative(x)
    sensitivity = np.empty((4, 2), dtype=float)
    sensitivity[:, 0] = -inverse @ derivative_re @ amplitude_vector
    sensitivity[:, 1] = -inverse @ derivative_im @ amplitude_vector
    return sensitivity


# ----------------------------------------------------------------------
# the output objects
# ----------------------------------------------------------------------
@dataclass(frozen=True, eq=False)
class TwoPlaneSplit:
    """The split at the near plane, with both uncertainty contributions kept apart.

    Compared by identity, because the fields hold numpy arrays.  Plane 1 is the NEAR
    plane and is THE reference plane for ``A+`` and ``A-`` (spec section 2); it is named
    in ``reference_plane`` so it cannot be moved silently.  ``gamma`` is the reflection
    coefficient AT THAT PLANE only.

    Fields:

    ``freq_hz`` (n,) the bins the split was formed at, in the order of the trace columns;
    ``beta`` (n,) the supplied propagation constant CONSUMED at each bin, in 1/m.  It is
    carried because :func:`predict_third_plane` needs it to place a third plane and
    nothing else on this object determines it;
    ``a_plus``, ``a_minus`` (n,) complex, at the reference plane;
    ``gamma`` (n,) complex, ``A- / A+`` at the reference plane;
    ``cov_a`` (n, 4, 4) the TOTAL real covariance of ``(Re A+, Im A+, Re A-, Im A-)``,
    i.e. ``cov_a_data + cov_a_beta``; the two contributions are reported separately
    below and are never fused into one claim;
    ``cov_a_data`` (n, 4, 4) ``J cov_v J^T`` with ``J = M^-1``, from the caller's
    declared data covariance only;
    ``cov_a_beta`` (n, 4, 4) ``S cov_G_bin S^T``, from the supplier's declared product
    covariance only, carrying the transport factor ``(d / d_m)^2``;
    ``cov_gamma`` (n, 2, 2) the delta-method real covariance of ``(Re Gamma, Im Gamma)``;
    ``cond2`` (n,) ``sqrt((1 + |cos x|) / (1 - |cos x|))`` at each bin, never above
    ``COND_MAX`` on an object that exists;
    ``roundoff_residual_rel`` (n,) ``||M A - v|| / ||v||`` per bin.  It is bounded by
    roughly ``cond2 * eps`` BY CONSTRUCTION, it carries NO correctness information, and
    it is NEVER a validation measurement: the two-plane system is square, so a wrong
    beta, noise and a wrong physical model are all absorbed into the amplitudes and the
    residual stays at round-off regardless;
    ``separation_m`` the RECORD's derived separation, which governs the split;
    ``supplier_d_m`` the thickness the supplier's product is taken over;
    ``separation_ratio`` ``separation_m / supplier_d_m``, reported and never reconciled,
    never refused and never forced to one;
    ``reference_plane`` the name of the plane ``A+``, ``A-`` and ``Gamma`` belong to;
    ``supply_label`` the supplier's label, carried verbatim (MODEL/SYNTHETIC);
    ``ratio_floor_sigmas`` the declared floor on ``|A+|`` in units of its own standard
    deviation, travelling with the answer.

    Three fields are constant on every object, are NOT constructor arguments, and raise
    ``TypeError`` if passed: ``alpha_treatment`` is always
    ``"CONSTRAINED_ZERO_BY_MODEL"``, ``losslessness_physically_validated`` is always
    ``False``, and ``validation_status`` is always
    ``"NOT_ASSESSED_NO_INDEPENDENT_OBSERVATION"``.  The last is the only value a
    two-plane input may ever take (spec section 6).
    """

    freq_hz: np.ndarray
    beta: np.ndarray
    a_plus: np.ndarray
    a_minus: np.ndarray
    gamma: np.ndarray
    cov_a: np.ndarray
    cov_a_data: np.ndarray
    cov_a_beta: np.ndarray
    cov_gamma: np.ndarray
    cond2: np.ndarray
    roundoff_residual_rel: np.ndarray
    separation_m: float
    supplier_d_m: float
    separation_ratio: float
    reference_plane: str
    supply_label: str
    ratio_floor_sigmas: float
    alpha_treatment: str = field(init=False, default="CONSTRAINED_ZERO_BY_MODEL")
    losslessness_physically_validated: bool = field(init=False, default=False)
    validation_status: str = field(
        init=False, default="NOT_ASSESSED_NO_INDEPENDENT_OBSERVATION"
    )


@dataclass(frozen=True, eq=False)
class ThirdPlanePrediction:
    """A third plane used for PREDICTION ONLY: the one authorised independent check.

    Nothing here is an estimate and nothing here may be fed back: the amplitudes and
    their covariance were formed from two planes, and this object only propagates them
    forward with ``v(zeta) = A+ exp(-j beta zeta) + A- exp(+j beta zeta)`` (spec section
    6).  ``predicted`` is that phasor per bin and ``cov_predicted`` its real 2x2
    covariance, propagated from ``cov_a`` through the same phasors.

    ``measured`` and ``prediction_error`` (``measured - predicted``) are populated only
    when the record THE CALLER HELD carries a third trace row; C11's ``TwoPlaneRecord``
    refuses a third row by construction, so an admitted record never carries one and
    both are ``None`` there.  ``cov_measured`` is the caller's optional declared
    covariance of the measured third phasor, CARRIED and never consumed: weighting a
    measurement against a prediction is estimation, and this gate does not do it.

    ``cov_predicted`` is the AMPLITUDE CHANNEL CONDITIONAL ON THE DECLARED BETA (and on
    the declared systematic being ABSORBED BY THE ESTIMATE).  It is NOT the prediction
    uncertainty and must never be presented as such: it omits the phase path by which the
    declared scalar moves the third plane, so on its own it understates the prediction by
    the whole of that path.  The prediction uncertainty is ``cov_error``, which exists only
    when a systematic is declared; with no systematic the flags below say so and
    :meth:`prediction_uncertainty_covariance` refuses rather than returning the amplitude
    channel under another name.

    ``cov_error`` is a FIRST-ORDER covariance and is not a complete one unless the caller asked
    for the second-order term.  What it carries is the data (receiver) noise plus the one declared
    scalar entering twice: through the truth-side phase motion and through the estimate-side
    amplitude absorption.  The second-order curvature block exists in the builder but runs only
    when the caller passes ``curvature=``; ``cov_error_includes_declared_curvature`` (default
    ``False``) is the field that says which of the two cases this object is.  While that flag is
    ``False`` the covariance under-predicts the variance along the empirical near-null direction
    by a factor measured at ~745x in the current C12 configuration, and the shortfall is carried
    by the deterministic O(u^2) curvature and not by any stochastic channel, so a ``False`` flag
    must never be quoted as a calibrated full prediction uncertainty.
    """

    freq_hz: np.ndarray
    zeta_m: float
    predicted: np.ndarray
    cov_predicted: np.ndarray
    measured: np.ndarray | None
    prediction_error: np.ndarray | None
    cov_measured: np.ndarray | None
    reference_plane: str
    conditional_on_declared_beta: bool = True
    cov_error: np.ndarray | None = None
    cov_error_includes_declared_curvature: bool = False
    error_channel: str = "AMPLITUDE_CHANNEL_CONDITIONAL_ON_DECLARED_BETA"
    status: str = field(init=False, default="PREDICTION_ONLY_NOT_ESTIMATION")

    def prediction_uncertainty_covariance(self):
        """The uncertainty of the PREDICTION, ``(n, 2, 2)`` real.

        Refuses while the result is only the amplitude channel conditional on the declared
        beta: that covariance is not this one, and returning it here would present a
        conditional quantity as an unconditional one.

        What is returned is the FIRST-ORDER covariance: the data noise plus the one declared
        scalar through both the truth-side phase motion and the estimate-side amplitude
        absorption.  The second-order curvature block exists but is computed only when the caller
        passed ``curvature=`` to the builder, and ``cov_error_includes_declared_curvature``
        records which case this result is (``False`` by default).  When that flag is ``False``
        the matrix is not a complete prediction uncertainty: along the empirical near-null
        direction it under-predicts the realised variance by a factor measured at ~745x in the
        current C12 configuration.  Such a matrix may be reported as the first-order channel, and
        must not be quoted as a calibrated full prediction uncertainty.
        """
        if self.cov_error is None:
            raise C12InversionRefused(
                C12_PREDICTION_UNCERTAINTY_NOT_DECLARED,
                "this result carries only the amplitude channel conditional on the declared "
                "beta; the prediction uncertainty exists only when a systematic is declared",
            )
        return self.cov_error


# ----------------------------------------------------------------------
# the declarations a prediction uncertainty is stated in
# ----------------------------------------------------------------------
@dataclass(frozen=True, eq=False)
class DeclaredSystematic:
    """The ONE declared relative systematic scalar, per bin, as the covariance of the
    propagation product G (= beta*d_m).

    The supplier's declared systematic (``emfit/gamma_supply.py:165-178``) is exactly one
    relative magnitude per bin, entering the product through the thickness, the class term
    and the discretisation term alike.  Its per-bin block of ``cov_product_G`` is therefore
    RANK ONE, and this class carries that block rather than a magnitude: the rank-1
    factorisation is done by the consumer, sign-definitely and without an eigendecomposition,
    and refused if it does not hold.

    ``beta_link`` states what the SAME scalar does to the propagation constant,
    ``d(beta) = beta_link * beta * u``, with ``0.0`` meaning beta is held fixed (the
    amplitude channel only).  ``beta_link`` is declared, never fitted.

    ``product_covariance`` is ``(n, 2, 2)`` real: one declared covariance of ``G`` per bin.
    The split does NOT store its ``bin_index``, so this object is built from the supply by
    :meth:`from_supply`, which takes that index explicitly; a consumer holding only a split
    must be handed the covariance, never asked to find the bins again.
    """

    product_covariance: np.ndarray
    beta_link: float = 1.0
    label: str = "DECLARED_RELATIVE_SCALAR"

    @classmethod
    def from_supply(cls, supply, bin_index) -> "DeclaredSystematic":
        """The per-bin slicing of ``supply.cov_product_G`` that :func:`split_record` uses.

        Exactly the slicing at ``:533-536``: for each ``k``,
        ``product_covariance[k] = supply.cov_product_G[2*i:2*i+2, 2*i:2*i+2]`` with
        ``i = int(bin_index[k])``.
        DIRECTION COHERENCE, checked HERE because it cannot be checked downstream.  The
        consumer's factorisation (``:823-831``) is
        ``factor = block[:, pivot] / sqrt(block[pivot, pivot])`` with
        ``pivot = argmax(diag(block))``; the square root is POSITIVE, so ``factor`` comes
        out as ``+S_U*G`` when the pivot component of the signed product ``G`` is positive
        and as ``-S_U*G`` when it is negative.  Only the first case is the model: the
        amplitude term of the error slope is ``J_A (S @ factor)``, so a negative pivot
        component flips its sign against BOTH the ``j_beta`` term and the ``cov_a_beta``
        the split built from the unscaled ``G``.  The consumer's magnitude check at
        ``:841-846`` cannot see this: it requires only ``|beta| * d_m > 0``.  On every
        supply this module builds ``G = [0, beta*d_m]`` (``:211-212`` of
        ``experiments/c12_chain.py``), so the pivot is the imaginary component and a
        negative pivot component is exactly ``beta < 0`` or ``d_m < 0``, which
        ``emfit/gamma_supply.py:298-310`` already refuses upstream -- this check makes
        that dependency explicit instead of leaving it unstated.
        """
        covariance = np.asarray(supply.cov_product_G, dtype=float)
        signed = np.asarray(supply.G, dtype=float).reshape(-1)
        index = np.asarray(bin_index, dtype=int).reshape(-1)
        blocks = np.empty((int(index.size), 2, 2), dtype=float)
        for k in range(int(index.size)):
            i = int(index[k])
            block = covariance[2 * i:2 * i + 2, 2 * i:2 * i + 2]
            pivot = int(np.argmax(np.diag(block)))
            pivot_signed = float(signed[2 * i + pivot])
            if pivot_signed < 0.0:
                raise C12InversionRefused(
                    C12_DECLARED_DIRECTION_SIGN_INCOHERENT,
                    f"bin {k}: the signed product G has {pivot_signed!r} at its pivot "
                    f"component {pivot}, so the pivot-column factorisation returns "
                    "-|factor| instead of factor and flips the sign of the amplitude term "
                    "of the error slope against the j_beta term and against cov_a_beta",
                )
            blocks[k] = block
        return cls(product_covariance=blocks)


@dataclass(frozen=True, eq=False)
class DeclaredCurvature:
    """Declared second- and third-order coefficients of the prediction error e(k; u) in
    the declared scalar u, per bin, as real 2-vectors (Re, Im).

    NOT fitted here: whoever can rerun the inversion at perturbed supply measures them and
    declares them.  ``second`` and ``third`` are ``(n, 2)``; ``sigma_u`` is the scalar
    magnitude ``s`` the coefficients are stated for, ``s > 0``, which is what makes the
    orders comparable across declarations.
    """

    second: np.ndarray
    third: np.ndarray
    sigma_u: float


# ----------------------------------------------------------------------
# the gate
# ----------------------------------------------------------------------
def split_record(
    record,
    supply,
    *,
    cov_v,
    freq_hz=None,
    request_validation_verdict: bool = False,
) -> TwoPlaneSplit:
    """Split an admitted two-plane record into ``(A+, A-)`` and ``Gamma`` at plane 1.

    ``d`` is the RECORD's separation, ``derived_separation_m(record.planes)``: the record
    governs the split and the supplier's ``d_m`` enters only the covariance transport
    (spec section 5, adjudication 2).  The two distances are both reported, with their
    ratio.

    ``cov_v`` is the caller's declared ``(n, 4, 4)`` real covariance of
    ``(Re v1, Im v1, Re v2, Im v2)`` per bin.  It is REQUIRED: absent, the call is
    refused with ``C12_NO_DATA_UNCERTAINTY``, because a split with no uncertainty is a
    number without a claim.  A complex covariance is refused with
    ``C12_DATA_SHAPE_MISMATCH``: the layout is real interleaved, and a complex covariance
    would need a pseudo-covariance to be a complete second-order description.

    ``freq_hz`` selects the bins.  ``None`` means the supplier's own axis, and then its
    length must equal the trace's column count.  A caller-supplied axis must name
    SUPPLIED bins verbatim: a frequency outside the half-open band ``[f_lo, f_hi)``, or
    inside it but not one of the supplied bins, is refused with
    ``C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ``.  The supplier interpolates nothing and
    neither does this gate.

    ``request_validation_verdict`` exists only to be refused: at ``True`` the call always
    raises ``C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION``, because no code path in this
    module returns a verdict from two planes.

    Raises :class:`C12InversionRefused` with this gate's codes.  Any
    ``GammaSupplyRefused`` raised by the supplier propagates unchanged, and so does any
    ``TwoPlaneRecordRefused`` raised by C11's separation helper.
    """
    if request_validation_verdict:
        raise C12InversionRefused(
            C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION,
            "no validation verdict can be formed from two planes: the system is square, "
            "its algebraic residual is bounded by round-off by construction, and noise, "
            "a wrong beta and a wrong physical model are all absorbed into the "
            "amplitudes",
        )
    if not isinstance(supply, GammaSupply):
        raise TypeError(
            "supply must be an emfit.gamma_supply.GammaSupply, got "
            f"{type(supply).__name__}"
        )
    d = float(derived_separation_m(record.planes))

    trace = getattr(record, "trace", None)
    if (
        not isinstance(trace, np.ndarray)
        or not np.iscomplexobj(trace)
        or trace.ndim != 2
        or trace.shape[0] < 2
    ):
        raise C12InversionRefused(
            C12_DATA_SHAPE_MISMATCH,
            "trace must be a complex (2, n) array, row 0 the near plane and row 1 the far "
            f"plane; got {type(trace).__name__} with dtype "
            f"{getattr(trace, 'dtype', 'no dtype')} and shape "
            f"{getattr(trace, 'shape', 'no shape')}",
        )
    bins_in_trace = int(trace.shape[1])
    if bins_in_trace < 1:
        raise C12InversionRefused(
            C12_DATA_SHAPE_MISMATCH,
            f"trace has {bins_in_trace} columns, so there is no bin to split",
        )
    near = np.asarray(trace[0], dtype=complex)
    far = np.asarray(trace[1], dtype=complex)

    if cov_v is None:
        raise C12InversionRefused(
            C12_NO_DATA_UNCERTAINTY,
            "no data covariance was declared: a split reported without the covariance of "
            "the data it was formed from is a number without a claim",
        )
    if not isinstance(cov_v, np.ndarray) or np.iscomplexobj(cov_v):
        raise C12InversionRefused(
            C12_DATA_SHAPE_MISMATCH,
            "cov_v must be a real (n, 4, 4) array in the interleaved layout; got "
            f"{type(cov_v).__name__} with dtype "
            f"{getattr(cov_v, 'dtype', 'no dtype')}",
        )
    if cov_v.shape != (bins_in_trace, 4, 4):
        raise C12InversionRefused(
            C12_DATA_SHAPE_MISMATCH,
            f"cov_v has shape {cov_v.shape}, expected ({bins_in_trace}, 4, 4) to match "
            f"{bins_in_trace} trace columns and the interleaved (Re v1, Im v1, Re v2, "
            "Im v2) layout",
        )
    data_covariance = np.asarray(cov_v, dtype=float)

    supply_freq = np.asarray(supply.freq_hz, dtype=float)
    f_lo, f_hi = supply.band
    if freq_hz is None:
        if int(supply_freq.size) != bins_in_trace:
            raise C12InversionRefused(
                C12_DATA_SHAPE_MISMATCH,
                f"the supplier carries {int(supply_freq.size)} bins and the trace has "
                f"{bins_in_trace} columns: every trace column needs exactly one supplied "
                "bin",
            )
        freq = np.array(supply_freq, dtype=float)
        bin_index = np.arange(bins_in_trace, dtype=int)
    else:
        selected = np.asarray(freq_hz, dtype=float)
        if selected.ndim != 1 or int(selected.size) != bins_in_trace:
            raise C12InversionRefused(
                C12_DATA_SHAPE_MISMATCH,
                f"freq_hz has shape {selected.shape}, expected ({bins_in_trace},) to "
                "match the trace columns",
            )
        freq = np.array(selected, dtype=float)
        bin_index = np.empty(bins_in_trace, dtype=int)
        for k in range(bins_in_trace):
            requested = float(freq[k])
            if not (f_lo <= requested < f_hi):
                raise C12InversionRefused(
                    C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ,
                    f"bin {k} requests {requested!r} Hz, outside the supplier's half-open "
                    f"band [{f_lo!r}, {f_hi!r}) Hz",
                )
            matches = np.flatnonzero(supply_freq == requested)
            if int(matches.size) == 0:
                raise C12InversionRefused(
                    C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ,
                    f"bin {k} requests {requested!r} Hz, which is inside the supplier's "
                    f"band [{f_lo!r}, {f_hi!r}) Hz but is not one of its supplied bins: "
                    "the supplier interpolates nothing and neither does this gate",
                )
            bin_index[k] = int(matches[0])

    beta = np.asarray(supply.beta, dtype=float)[bin_index]
    x = beta * d
    cond2 = np.array([conditioning(float(value)) for value in x], dtype=float)
    above = np.flatnonzero(cond2 > COND_MAX)
    if int(above.size) != 0:
        worst = int(above[0])
        raise C12InversionRefused(
            C12_CONDITIONING_ABOVE_BOUND,
            f"bin {worst} at {float(freq[worst])!r} Hz has cond2 = "
            f"{float(cond2[worst])!r} at beta*d = {float(x[worst])!r}, above the "
            f"declared bound COND_MAX = {COND_MAX!r}: the split's denominator is too "
            "small for the pair to be separated",
        )

    # The split itself, from the one free statement of the two equations in this tree.
    plus, minus = travelling_waves(near, far, d, beta)

    d_m = float(supply.d_m)
    n = bins_in_trace
    cov_a_data = np.empty((n, 4, 4), dtype=float)
    cov_a_beta = np.empty((n, 4, 4), dtype=float)
    cov_a = np.empty((n, 4, 4), dtype=float)
    cov_gamma = np.empty((n, 2, 2), dtype=float)
    gamma = np.empty(n, dtype=complex)
    roundoff = np.empty(n, dtype=float)
    product_covariance = np.asarray(supply.cov_product_G, dtype=float)

    for k in range(n):
        x_k = float(x[k])
        matrix = real_layout_matrix(x_k)
        inverse = np.linalg.inv(matrix)
        a_plus = complex(plus[k])
        a_minus = complex(minus[k])
        a_vector = np.array([a_plus.real, a_plus.imag, a_minus.real, a_minus.imag])
        v_vector = np.array(
            [near[k].real, near[k].imag, far[k].real, far[k].imag], dtype=float
        )

        cov_a_data[k] = inverse @ data_covariance[k] @ inverse.T

        sensitivity = amplitude_sensitivity(x_k, d, d_m, a_vector)
        supplied = int(bin_index[k])
        block = product_covariance[
            2 * supplied:2 * supplied + 2, 2 * supplied:2 * supplied + 2
        ]
        cov_a_beta[k] = sensitivity @ block @ sensitivity.T
        cov_a[k] = cov_a_data[k] + cov_a_beta[k]

        numerator = float(np.linalg.norm(matrix @ a_vector - v_vector))
        denominator = float(np.linalg.norm(v_vector))
        # An all-zero phasor pair has no scale to be relative to and its split is exactly
        # zero, so its round-off residual is exactly zero rather than 0/0.
        roundoff[k] = numerator / denominator if denominator > 0.0 else 0.0

        abs_plus = abs(a_plus)
        if abs_plus == 0.0:
            raise C12InversionRefused(
                C12_RATIO_NOT_RESOLVABLE,
                f"bin {k} at {float(freq[k])!r} Hz has A+ = 0, so Gamma = A- / A+ does "
                f"not exist; the floor is |A+| > {RATIO_FLOOR_SIGMAS!r} sigma(|A+|)",
            )
        direction = np.array([a_plus.real, a_plus.imag], dtype=float) / abs_plus
        var_abs = float(direction @ cov_a[k][0:2, 0:2] @ direction)
        # A negative variance can only be round-off on a declared positive semidefinite
        # covariance; reading it as zero makes the floor a floor and never widens it.
        sigma_abs = math.sqrt(var_abs) if var_abs > 0.0 else 0.0
        if abs_plus <= RATIO_FLOOR_SIGMAS * sigma_abs:
            raise C12InversionRefused(
                C12_RATIO_NOT_RESOLVABLE,
                f"bin {k} at {float(freq[k])!r} Hz has |A+| = {abs_plus!r} and "
                f"sigma(|A+|) = {sigma_abs!r}: |A+| <= "
                f"{RATIO_FLOOR_SIGMAS!r} sigma(|A+|), so the ratio cannot be resolved "
                "and a large Gamma would be an artefact of the floor rather than a "
                "measurement",
            )
        gamma[k] = a_minus / a_plus

        jacobian = np.empty((2, 4), dtype=float)
        jacobian[:, 0:2] = _real_action(-a_minus / (a_plus * a_plus))
        jacobian[:, 2:4] = _real_action(1.0 / a_plus)
        cov_gamma[k] = jacobian @ cov_a[k] @ jacobian.T

    return TwoPlaneSplit(
        freq_hz=freq,
        beta=np.array(beta, dtype=float),
        a_plus=np.asarray(plus, dtype=complex),
        a_minus=np.asarray(minus, dtype=complex),
        gamma=gamma,
        cov_a=cov_a,
        cov_a_data=cov_a_data,
        cov_a_beta=cov_a_beta,
        cov_gamma=cov_gamma,
        cond2=cond2,
        roundoff_residual_rel=roundoff,
        separation_m=d,
        supplier_d_m=d_m,
        separation_ratio=d / d_m,
        reference_plane="PLANE_1_NEAR_PLANE",
        supply_label=supply.label,
        ratio_floor_sigmas=RATIO_FLOOR_SIGMAS,
    )


def predict_third_plane(
    split,
    record,
    zeta_m,
    cov_v3=None,
    systematic=None,
    curvature=None,
) -> ThirdPlanePrediction:
    """Propagate a two-plane split to a third plane, for PREDICTION ONLY.

    ``v(zeta) = A+ exp(-j beta zeta) + A- exp(+j beta zeta)`` per bin, with its real 2x2
    covariance propagated from ``cov_a`` through the same phasors (the delta method of
    spec section 5, applied to this second function of ``A``).  ``beta`` is the CONSUMED
    propagation constant carried on the split; the third plane contributes nothing to
    it.

    A third plane that coincides with an estimation plane is not an independent
    observation and is refused with ``C12_THIRD_PLANE_NOT_INDEPENDENT``: within
    ``THIRD_PLANE_INDEPENDENCE_REL_TOL * d`` of ``0`` or of ``d``, i.e. of the near or
    the far plane.

    ``cov_v3`` is an optional declared real ``(n, 2, 2)`` covariance of the measured
    third phasor per bin.  It is CARRIED on the result and never consumed here: weighting
    a measurement against a prediction is estimation, and this gate does not estimate.
    A third plane used to ESTIMATE is a different, deferred capability (spec section 6).

    ``split`` is neither mutated nor influenced: every array read from it is only read,
    and a third sample can change nothing in an object that has already been formed.

    ``cov_predicted`` is the AMPLITUDE CHANNEL CONDITIONAL ON THE DECLARED BETA (and on
    the declared systematic being absorbed by the estimate).  It is NOT the prediction
    uncertainty and must never be presented as such: it carries no phase path.

    ``systematic`` is an optional :class:`DeclaredSystematic`.  When it is supplied, ONE
    more array is built from the module's own routines -- ``cov_error``, the covariance of
    the PREDICTION ERROR under that declared scalar -- and the result says so in
    ``error_channel`` and ``conditional_on_declared_beta``.  When it is ``None`` nothing
    else changes: ``cov_error`` stays ``None`` and the flags name the amplitude channel.

    ``curvature`` is an optional :class:`DeclaredCurvature`, added to ``cov_error`` as the
    declared second- and third-order terms.  It is meaningless without ``systematic`` and
    is refused there.  Both are DECLARED, never fitted: this gate does not estimate.
    """
    if isinstance(zeta_m, bool) or not isinstance(zeta_m, Real):
        raise ValueError(
            f"zeta_m must be a finite length in metres, got {zeta_m!r}"
        )
    zeta = float(zeta_m)
    if not math.isfinite(zeta):
        raise ValueError(
            f"zeta_m must be a finite length in metres, got {zeta_m!r}"
        )
    d = float(split.separation_m)
    tolerance = THIRD_PLANE_INDEPENDENCE_REL_TOL * d
    if abs(zeta) <= tolerance or abs(zeta - d) <= tolerance:
        raise C12InversionRefused(
            C12_THIRD_PLANE_NOT_INDEPENDENT,
            f"the third plane at {zeta!r} m coincides with an estimation plane of a "
            f"record whose separation is {d!r} m (within "
            f"{THIRD_PLANE_INDEPENDENCE_REL_TOL!r} * d = {tolerance!r} m): a coincident "
            "plane is not an independent observation",
        )

    beta = np.asarray(split.beta, dtype=float)
    n = int(beta.size)
    theta = beta * zeta
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    predicted = (
        np.asarray(split.a_plus, dtype=complex) * forward
        + np.asarray(split.a_minus, dtype=complex) * backward
    )
    cov_predicted = np.empty((n, 2, 2), dtype=float)
    cov_error = None
    includes_curvature = False
    declared_scalar = None
    if curvature is not None and systematic is None:
        raise C12InversionRefused(
            C12_PREDICTION_UNCERTAINTY_NOT_DECLARED,
            "curvature was declared without the declared systematic it is stated in: the "
            "two are one declaration and neither is fitted here",
        )
    if systematic is not None:
        declared_systematic = systematic
        product_covariance = np.asarray(declared_systematic.product_covariance, dtype=float)
        if (
            np.iscomplexobj(declared_systematic.product_covariance)
            or product_covariance.shape != (n, 2, 2)
        ):
            raise C12InversionRefused(
                C12_DATA_SHAPE_MISMATCH,
                "systematic.product_covariance must be a real (n, 2, 2) array; got dtype "
                f"{getattr(declared_systematic.product_covariance, 'dtype', 'no dtype')} "
                f"and shape {getattr(declared_systematic.product_covariance, 'shape', 'none')}",
            )
        d_m = float(split.supplier_d_m)
        a_plus_s = np.asarray(split.a_plus, dtype=complex)
        a_minus_s = np.asarray(split.a_minus, dtype=complex)
        cov_error = np.empty((n, 2, 2), dtype=float)
        declared_scalar = np.empty(n, dtype=float)
    if curvature is not None:
        s_curv = float(curvature.sigma_u)
        second = np.asarray(curvature.second, dtype=float)
        third = np.asarray(curvature.third, dtype=float)
        if not (s_curv > 0.0):
            raise C12InversionRefused(
                C12_PREDICTION_UNCERTAINTY_NOT_DECLARED,
                f"curvature.sigma_u must be a positive scalar, got {curvature.sigma_u!r}",
            )
        if second.shape != (n, 2) or third.shape != (n, 2):
            raise C12InversionRefused(
                C12_DATA_SHAPE_MISMATCH,
                f"curvature.second has shape {second.shape} and curvature.third "
                f"{third.shape}, expected ({n}, 2) for both",
            )
    for k in range(n):
        jacobian = np.hstack(
            [_real_action(forward[k]), _real_action(backward[k])]
        )
        cov_predicted[k] = jacobian @ split.cov_a[k] @ jacobian.T
        if systematic is not None:
            # ---- the declared scalar, rank one, no eigendecomposition -----------------
            block = product_covariance[k]
            pivot = int(np.argmax(np.diag(block)))
            if not (float(block[pivot, pivot]) > 0.0):
                raise C12InversionRefused(
                    C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR,
                    f"bin {k}: the declared covariance of G has no positive diagonal entry "
                    f"(diagonal {np.diag(block)!r}), so it states no scalar magnitude",
                )
            factor = block[:, pivot] / math.sqrt(float(block[pivot, pivot]))
            block_scale = max(1.0, float(np.abs(block).max()))
            if float(np.abs(block - np.outer(factor, factor)).max()) > 1.0e-9 * block_scale:
                raise C12InversionRefused(
                    C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR,
                    f"bin {k}: the declared covariance of G is not rank one, and this path "
                    "models exactly ONE declared relative scalar, not one systematic per "
                    "channel",
                )
            magnitude = abs(float(beta[k])) * d_m
            if not (magnitude > 0.0):
                raise C12InversionRefused(
                    C12_DECLARED_SYSTEMATIC_INCONSISTENT,
                    f"bin {k}: |beta| * d_m = {magnitude!r} is not positive, so the "
                    "declared relative magnitude is not defined at this bin",
                )
            # ---- the module's OWN amplitude sensitivity, same arguments as :532 -------
            amplitudes = np.array(
                [
                    a_plus_s[k].real,
                    a_plus_s[k].imag,
                    a_minus_s[k].real,
                    a_minus_s[k].imag,
                ],
                dtype=float,
            )
            sens = amplitude_sensitivity(float(beta[k]) * d, d, d_m, amplitudes)
            reproduced = sens @ block @ sens.T
            stored = np.asarray(split.cov_a_beta[k], dtype=float)
            stored_scale = max(1.0, float(np.abs(stored).max()))
            if float(np.abs(reproduced - stored).max()) > 1.0e-8 * stored_scale:
                raise C12InversionRefused(
                    C12_DECLARED_SYSTEMATIC_INCONSISTENT,
                    f"bin {k}: the recomputed amplitude sensitivity does not reproduce the "
                    "split's stored cov_a_beta, so this split was not formed from this "
                    "declared systematic",
                )
            declared_scalar[k] = float(np.linalg.norm(factor)) / magnitude
            # ---- the ERROR sensitivity: e = truth - prediction ------------------------
            # The truth moves with beta only: de_truth/du = J_beta * beta * s.  The estimate
            # moves with the declared scalar along dA_hat/du, and the error SUBTRACTS that
            # motion: de_pred/du = -J_A * dA_hat/du.  ``amplitude_sensitivity`` is the
            # NEGATED map derivative, sens = -M^-1 (dM/dG) A, so dA_hat/du = -(S @ c)/s and
            # -J_A dA_hat/du = +J_A (S @ c): the two minus signs cancel and the amplitude
            # term enters with a PLUS sign.  Getting this sign wrong reproduces the
            # plus-sign diagnostic object, which the nonlinear MC rejects.
            v_beta = 1j * zeta * (
                a_minus_s[k] * backward[k] - a_plus_s[k] * forward[k]
            )
            j_beta = np.array([v_beta.real, v_beta.imag], dtype=float)
            a_error = j_beta * (
                float(declared_systematic.beta_link) * declared_scalar[k] * float(beta[k])
            ) + jacobian @ (sens @ factor)
            # cov_a_beta is deliberately NOT used here: its content is exactly S block S^T,
            # i.e. the (J_A S c) term of a_error, so including it would double count the one
            # declared scalar.  Only the DATA covariance enters separately.
            cov_error[k] = (
                np.outer(a_error, a_error)
                + jacobian @ split.cov_a_data[k] @ jacobian.T
            )
            # Units: a_error already carries ONE factor of s (de_truth/du =
            # J_beta*beta*s; sens@factor is already a 1-sigma amplitude motion);
            # second/third are Taylor coefficients per unit u (e''(0)/2, e'''(0)/6).
            # With e = a_error*z + b*(s*z)^2 + c*(s*z)^3, z ~ N(0,1):
            # Var = a a^T + 2 s^4 b b^T + 15 s^6 c c^T + 3 s^3 (a c^T + c a^T),
            # the 2 being 3-1 from centring and the 15 being E[z^6].
            if curvature is not None:
                b_k = second[k]
                c_k = third[k]
                cov_error[k] += (
                    2.0 * s_curv ** 4 * np.outer(b_k, b_k)
                    + 3.0 * s_curv ** 3 * (np.outer(a_error, c_k) + np.outer(c_k, a_error))
                    + 15.0 * s_curv ** 6 * np.outer(c_k, c_k)
                )
                includes_curvature = True
    if declared_scalar is not None:
        smallest = float(declared_scalar.min())
        largest = float(declared_scalar.max())
        if not (smallest > 0.0) or largest / smallest > 1.0 + 1.0e-9:
            raise C12InversionRefused(
                C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR,
                "the declared systematic must be one scalar magnitude, gate D: across the "
                f"{n} bins it runs from {smallest!r} to {largest!r}",
            )

    trace = getattr(record, "trace", None)
    carries_third = (
        isinstance(trace, np.ndarray) and trace.ndim == 2 and trace.shape[0] >= 3
    )
    measured = None
    error = None
    if carries_third:
        if int(trace.shape[1]) != n:
            raise C12InversionRefused(
                C12_DATA_SHAPE_MISMATCH,
                f"the record's third trace row has {int(trace.shape[1])} samples and the "
                f"split has {n} bins",
            )
        measured = np.asarray(trace[2], dtype=complex)
        error = measured - predicted

    cov_measured = None
    if cov_v3 is not None:
        if (
            not isinstance(cov_v3, np.ndarray)
            or np.iscomplexobj(cov_v3)
            or cov_v3.shape != (n, 2, 2)
        ):
            raise C12InversionRefused(
                C12_DATA_SHAPE_MISMATCH,
                "cov_v3 must be a real (n, 2, 2) array in the interleaved (Re, Im) "
                f"layout; got {type(cov_v3).__name__} with dtype "
                f"{getattr(cov_v3, 'dtype', 'no dtype')} and shape "
                f"{getattr(cov_v3, 'shape', 'no shape')}",
            )
        cov_measured = np.asarray(cov_v3, dtype=float)

    if systematic is None:
        conditional_on_declared_beta = True
        error_channel = "AMPLITUDE_CHANNEL_CONDITIONAL_ON_DECLARED_BETA"
    else:
        conditional_on_declared_beta = False
        error_channel = "JOINT_ERROR_WITH_DECLARED_SYSTEMATIC"
    return ThirdPlanePrediction(
        freq_hz=np.array(split.freq_hz, dtype=float),
        zeta_m=zeta,
        predicted=predicted,
        cov_predicted=cov_predicted,
        measured=measured,
        prediction_error=error,
        cov_measured=cov_measured,
        reference_plane=split.reference_plane,
        conditional_on_declared_beta=conditional_on_declared_beta,
        cov_error=cov_error,
        cov_error_includes_declared_curvature=includes_curvature,
        error_channel=error_channel,
    )


__all__: tuple[str, ...] = (
    "COND_MAX",
    "RATIO_FLOOR_SIGMAS",
    "THIRD_PLANE_INDEPENDENCE_REL_TOL",
    "REFUSAL_CODES",
    "C12_CONDITIONING_ABOVE_BOUND",
    "C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ",
    "C12_DATA_SHAPE_MISMATCH",
    "C12_NO_DATA_UNCERTAINTY",
    "C12_RATIO_NOT_RESOLVABLE",
    "C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION",
    "C12_THIRD_PLANE_NOT_INDEPENDENT",
    "C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR",
    "C12_DECLARED_SYSTEMATIC_INCONSISTENT",
    "C12_PREDICTION_UNCERTAINTY_NOT_DECLARED",
    "DECLARED_SYSTEMATIC_REFUSAL_CODES",
    "C12InversionRefused",
    "TwoPlaneSplit",
    "ThirdPlanePrediction",
    "DeclaredSystematic",
    "DeclaredCurvature",
    "conditioning",
    "real_layout_matrix",
    "real_layout_derivative",
    "amplitude_sensitivity",
    "split_record",
    "predict_third_plane",
    # Re-exported so a consumer can catch the supplier's refusal at the same import site
    # it propagates from.  This module never catches it, wraps it or re-codes it.
    "GammaSupply",
    "GammaSupplyRefused",
)
