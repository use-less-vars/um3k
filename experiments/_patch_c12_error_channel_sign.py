"""One-token sign fix for emfit/c12_inversion.py: the amplitude term of ``a_error`` ADDS.

The prediction error is e = truth - prediction.  The truth moves with beta only,
de_truth/du = J_beta * beta * s.  The estimate moves with the declared scalar along
dA_hat/du, and the error SUBTRACTS that motion, de_pred/du = -J_A * dA_hat/du.  Since
``amplitude_sensitivity`` is the NEGATED map derivative, sens = -M^-1 (dM/dG) A, we have
dA_hat/du = -(S @ c)/s, so -J_A dA_hat/du = +J_A (S @ c): the two minus signs cancel and
the amplitude term enters with a PLUS sign.  (Measured, not argued: S@c is parallel to the
finite-difference jac_u block at ratio exactly -s_k, and the nonlinear MC prefers this
object at lambda ratio 1.010 / 0.09 deg against 2.96 / 35.3 deg for the old sign.)

Only the composition of ``a_error`` and the comment at that site change.  Nothing else in
the file is touched: not the cov_predicted arithmetic, not the cov_a loop, not the
refusals, not the curvature term.  Run: python3 experiments/_patch_c12d2.py
"""

from __future__ import annotations

import pathlib

TARGET = pathlib.Path(__file__).resolve().parents[1] / "emfit" / "c12_inversion.py"

text = TARGET.read_text()


def _replace(old: str, new: str, label: str) -> None:
    global text
    count = text.count(old)
    assert count == 1, (label, count)
    text = text.replace(old, new, 1)


# (1) the physics comment at the site -------------------------------------------------
OLD_COMMENT = '''            # ---- the ERROR sensitivity: both paths, OPPOSITE signs --------------------
'''
NEW_COMMENT = '''            # ---- the ERROR sensitivity: e = truth - prediction ------------------------
            # The truth moves with beta only: de_truth/du = J_beta * beta * s.  The estimate
            # moves with the declared scalar along dA_hat/du, and the error SUBTRACTS that
            # motion: de_pred/du = -J_A * dA_hat/du.  ``amplitude_sensitivity`` is the
            # NEGATED map derivative, sens = -M^-1 (dM/dG) A, so dA_hat/du = -(S @ c)/s and
            # -J_A dA_hat/du = +J_A (S @ c): the two minus signs cancel and the amplitude
            # term enters with a PLUS sign.  Getting this sign wrong reproduces the
            # plus-sign diagnostic object, which the nonlinear MC rejects.
'''
_replace(OLD_COMMENT, NEW_COMMENT, "the error-sensitivity header comment")

# (2) the one token: subtract -> add --------------------------------------------------
OLD_SIGN = '''            a_error = j_beta * (
                float(declared_systematic.beta_link) * declared_scalar[k] * float(beta[k])
            ) - jacobian @ (sens @ factor)
            # cov_a_beta is deliberately NOT used here: its content is exactly S block S^T,
            # i.e. the (J_A S c) term of a_error, so including it would double count the one
            # declared scalar.  Only the DATA covariance enters separately.
'''
NEW_SIGN = '''            a_error = j_beta * (
                float(declared_systematic.beta_link) * declared_scalar[k] * float(beta[k])
            ) + jacobian @ (sens @ factor)
            # cov_a_beta is deliberately NOT used here: its content is exactly S block S^T,
            # i.e. the (J_A S c) term of a_error, so including it would double count the one
            # declared scalar.  Only the DATA covariance enters separately.
'''
_replace(OLD_SIGN, NEW_SIGN, "the a_error amplitude sign")

TARGET.write_text(text)
print("patched emfit/c12_inversion.py: a_error amplitude term now ADDS (+ jacobian @ (sens @ factor))")
