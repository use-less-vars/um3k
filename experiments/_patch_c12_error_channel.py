"""Additive patch for emfit/c12_inversion.py: declared systematic + curvature.

Never hand-edits: every replacement asserts the anchor occurs exactly once.  The cov_a
loop (lines 519-538) is never touched, and with no new keywords the function's arithmetic
is unchanged.  Run: python3 experiments/_patch_c12d.py
"""

from __future__ import annotations

raise RuntimeError(
    "_patch_c12_error_channel.py is DEPRECATED (see 563fe53). "
    "It contains an obsolete s4 exponent and would silently revert "
    "the s4->s3 fix if its anchors matched. It currently does not "
    "(8/9 anchors stale), but a single anchor refresh would. This "
    "abort exists so that refresh fails loudly. Do not 'fix' the anchors."
)

import pathlib

TARGET = pathlib.Path(__file__).resolve().parents[1] / "emfit" / "c12_inversion.py"

text = TARGET.read_text()


def _replace(old: str, new: str, label: str) -> None:
    global text
    assert text.count(old) == 1, (label, text.count(old))
    text = text.replace(old, new, 1)


# (1) the three refusal codes, next to C12_CONDITIONING_ABOVE_BOUND ---------------------
OLD = '''C12_THIRD_PLANE_NOT_INDEPENDENT = "C12_THIRD_PLANE_NOT_INDEPENDENT"

REFUSAL_CODES: Tuple[str, ...] = (
'''
NEW = '''C12_THIRD_PLANE_NOT_INDEPENDENT = "C12_THIRD_PLANE_NOT_INDEPENDENT"

# ADDITIVE vocabulary for the declared-systematic path.  ``REFUSAL_CODES`` above stays
# exactly seven codes and is unchanged: the two-plane gate's vocabulary is frozen, and a
# declared systematic is a different claim, refused with its own three codes.
C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR = "C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR"
C12_DECLARED_SYSTEMATIC_INCONSISTENT = "C12_DECLARED_SYSTEMATIC_INCONSISTENT"
C12_PREDICTION_UNCERTAINTY_NOT_DECLARED = "C12_PREDICTION_UNCERTAINTY_NOT_DECLARED"

DECLARED_SYSTEMATIC_REFUSAL_CODES: Tuple[str, ...] = (
    C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR,
    C12_DECLARED_SYSTEMATIC_INCONSISTENT,
    C12_PREDICTION_UNCERTAINTY_NOT_DECLARED,
)

REFUSAL_CODES: Tuple[str, ...] = (
'''
_replace(OLD, NEW, "refusal codes")

OLD = '''        if code not in REFUSAL_CODES:
            raise ValueError(f"{code!r} is not one of REFUSAL_CODES")
'''
NEW = '''        if code not in REFUSAL_CODES and code not in DECLARED_SYSTEMATIC_REFUSAL_CODES:
            raise ValueError(
                f"{code!r} is not one of REFUSAL_CODES or "
                "DECLARED_SYSTEMATIC_REFUSAL_CODES"
            )
'''
_replace(OLD, NEW, "vocabulary check")

# (3a) ThirdPlanePrediction: the three statements and the flag fields -------------------
OLD = '''    measurement against a prediction is estimation, and this gate does not do it.
    """
'''
NEW = '''    measurement against a prediction is estimation, and this gate does not do it.

    ``cov_predicted`` is the AMPLITUDE CHANNEL CONDITIONAL ON THE DECLARED BETA (and on
    the declared systematic being ABSORBED BY THE ESTIMATE).  It is NOT the prediction
    uncertainty and must never be presented as such: it omits the phase path by which the
    declared scalar moves the third plane, so on its own it understates the prediction by
    the whole of that path.  The prediction uncertainty is ``cov_error``, which exists only
    when a systematic is declared; with no systematic the flags below say so and
    :meth:`prediction_uncertainty_covariance` refuses rather than returning the amplitude
    channel under another name.
    """
'''
_replace(OLD, NEW, "ThirdPlanePrediction docstring")

OLD = '''    reference_plane: str
    status: str = field(init=False, default="PREDICTION_ONLY_NOT_ESTIMATION")
'''
NEW = '''    reference_plane: str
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
        """
        if self.cov_error is None:
            raise C12InversionRefused(
                C12_PREDICTION_UNCERTAINTY_NOT_DECLARED,
                "this result carries only the amplitude channel conditional on the declared "
                "beta; the prediction uncertainty exists only when a systematic is declared",
            )
        return self.cov_error
'''
_replace(OLD, NEW, "ThirdPlanePrediction fields")

# (2) the two frozen declarations, immediately after ThirdPlanePrediction ----------------
OLD = '''# ----------------------------------------------------------------------
# the gate
# ----------------------------------------------------------------------
def split_record(
'''
NEW = '''# ----------------------------------------------------------------------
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
        """
        covariance = np.asarray(supply.cov_product_G, dtype=float)
        index = np.asarray(bin_index, dtype=int).reshape(-1)
        blocks = np.empty((int(index.size), 2, 2), dtype=float)
        for k in range(int(index.size)):
            i = int(index[k])
            blocks[k] = covariance[2 * i:2 * i + 2, 2 * i:2 * i + 2]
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
'''
_replace(OLD, NEW, "declarations")

# (3b) the function: signature ---------------------------------------------------------
OLD = "def predict_third_plane(split, record, zeta_m, cov_v3=None) -> ThirdPlanePrediction:"
NEW = '''def predict_third_plane(
    split,
    record,
    zeta_m,
    cov_v3=None,
    systematic=None,
    curvature=None,
) -> ThirdPlanePrediction:'''
_replace(OLD, NEW, "signature")

# (3c) the function docstring ----------------------------------------------------------
OLD = '''    ``split`` is neither mutated nor influenced: every array read from it is only read,
    and a third sample can change nothing in an object that has already been formed.
    """
'''
NEW = '''    ``split`` is neither mutated nor influenced: every array read from it is only read,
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
'''
_replace(OLD, NEW, "function docstring")

# (3d) the body: one loop that builds cov_predicted AND, when declared, cov_error --------
OLD = '''    cov_predicted = np.empty((n, 2, 2), dtype=float)
    for k in range(n):
        jacobian = np.hstack(
            [_real_action(forward[k]), _real_action(backward[k])]
        )
        cov_predicted[k] = jacobian @ split.cov_a[k] @ jacobian.T
'''
NEW = '''    cov_predicted = np.empty((n, 2, 2), dtype=float)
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
            # ---- the ERROR sensitivity: both paths, OPPOSITE signs --------------------
            v_beta = 1j * zeta * (
                a_minus_s[k] * backward[k] - a_plus_s[k] * forward[k]
            )
            j_beta = np.array([v_beta.real, v_beta.imag], dtype=float)
            a_error = j_beta * (
                float(declared_systematic.beta_link) * declared_scalar[k] * float(beta[k])
            ) - jacobian @ (sens @ factor)
            # cov_a_beta is deliberately NOT used here: its content is exactly S block S^T,
            # i.e. the (J_A S c) term of a_error, so including it would double count the one
            # declared scalar.  Only the DATA covariance enters separately.
            cov_error[k] = (
                np.outer(a_error, a_error)
                + jacobian @ split.cov_a_data[k] @ jacobian.T
            )
            if curvature is not None:
                b_k = second[k]
                c_k = third[k]
                cov_error[k] += (
                    2.0 * s_curv ** 4 * np.outer(b_k, b_k)
                    + 3.0 * s_curv ** 4 * (np.outer(a_error, c_k) + np.outer(c_k, a_error))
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
'''
_replace(OLD, NEW, "body")

# (3e) the return object ---------------------------------------------------------------
OLD = '''    return ThirdPlanePrediction(
        freq_hz=np.array(split.freq_hz, dtype=float),
        zeta_m=zeta,
        predicted=predicted,
        cov_predicted=cov_predicted,
        measured=measured,
        prediction_error=error,
        cov_measured=cov_measured,
        reference_plane=split.reference_plane,
    )
'''
NEW = '''    if systematic is None:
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
'''
_replace(OLD, NEW, "return")

# (4) the additive exports -------------------------------------------------------------
OLD = '''    "C12_THIRD_PLANE_NOT_INDEPENDENT",
    "C12InversionRefused",
    "TwoPlaneSplit",
    "ThirdPlanePrediction",
'''
NEW = '''    "C12_THIRD_PLANE_NOT_INDEPENDENT",
    "C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR",
    "C12_DECLARED_SYSTEMATIC_INCONSISTENT",
    "C12_PREDICTION_UNCERTAINTY_NOT_DECLARED",
    "DECLARED_SYSTEMATIC_REFUSAL_CODES",
    "C12InversionRefused",
    "TwoPlaneSplit",
    "ThirdPlanePrediction",
    "DeclaredSystematic",
    "DeclaredCurvature",
'''
_replace(OLD, NEW, "__all__")

TARGET.write_text(text)
print("patched", TARGET, "lines", len(text.splitlines()))
