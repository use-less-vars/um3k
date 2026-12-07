"""Gate C12 software tests: WHICH EXPONENT the declared-curvature moments carry.

One exponent is at issue in the curvature block of ``emfit/c12_inversion.py:944-952``.  With
``a_error`` ALREADY carrying one factor of ``sigma_u`` and ``second``/``third`` the caller's
Taylor coefficients per unit ``u``, the variance of ``e(u) = a_error z + b (s z)^2 + c (s z)^3``
under ``z ~ N(0, 1)`` is

    a a^T + 2 s^4 b b^T + 15 s^6 c c^T + 3 s^3 (a c^T + c a^T)

so the CROSS term carries ``s**3``, not ``s**4``.  The code wrote ``s**4`` (one factor of
``s`` too many); the line was corrected under review, and
``experiments/c12_curvature_certificate.py`` prints the numbers behind that reading.

Five arms.  Arm 1 pins the convention on a synthetic cubic with known coefficients, where the
closed form and the quadrature are independent computations.  Arm 2 pins the one place the two
exponents CANNOT be told apart -- ``sigma_u = 1`` -- so a later edit cannot mistake "the
variants agree" for "the exponent does not matter".  Arm 3 is the end-to-end arm: the block
the PUBLIC code adds to ``cov_error`` is compared with the quadrature variance of the real
error map, at a tolerance set by the measured cubic-truncation floor rather than by taste.
Arm 4 removes the last assumption: ``a_error`` is rebuilt here from public split fields and
checked against a 5-point stencil, so "already carries one factor of s" is measured, not
asserted.  Arm 5 is the structural arm: the certificate must still print no verdict token.

NO PASS/FAIL VERDICT IS ASSERTED ANYWHERE, and none may be added: pinning an exponent in a
declared nuisance model certifies arithmetic, never calibration.  The gate stays OPEN.

CONVENTIONS (restated here so the test does not lean on the implementation for its own
definitions; provenance in each comment)
-------------------------------------------------
    s = sigma_u = sqrt(SIGMA_D_REL^2 + SIGMA_REL_CLASS^2 + SIGMA_REL_DISC^2) = 1.0050373e-02
    Var[e]      = a a^T + 2 s^4 b b^T + 15 s^6 c c^T + 3 s^3 sym(a c^T)
    E[z^4] = 3, E[z^6] = 15, odd moments vanish

NO MONTE CARLO AND NO FITTED COEFFICIENT: every arm is a closed-form or a deterministic
quadrature comparison over the modules' own functions, so no seed is fixed and no margin is
tuned except the truncation floor that arm 3 measures for itself.
"""

import math
import pathlib
import subprocess
import sys

import numpy as np

_ROOT = pathlib.Path(__file__).resolve().parents[1]
for _p in (str(_ROOT), str(_ROOT / "experiments")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import c12_curvature_certificate as cert  # noqa: E402

#: The report, run as a subprocess by arm 5 only.
CERT_SCRIPT = _ROOT / "experiments" / "c12_curvature_certificate.py"

#: Safety factor on the truncation floor arm 3 measures: the comparison is a DEMONSTRATION
#: that the corrected exponent is the right ORDER, not a fit to its residual.
FLOOR_SAFETY = 5.0

#: The cubic-truncation floor, recomputed inside arm 3 (the value the certificate reports at
#: h = s/24 is 3.911784e-04); pinned here only to catch a silent change of ordering of size.
FLOOR_REFERENCE = 3.911784e-04

#: Lazily built once: the fixture costs a production fit and must not be rebuilt per arm.
_CACHE: dict = {}


def _fixture():
    """The real fixture of the certificate, built at most once per process."""
    if "fix" not in _CACHE:
        _CACHE["fix"] = cert.build_fixture()
    return _CACHE["fix"]


def _a_error(fix):
    """``a_error`` rebuilt from public fields (the L3 machinery), at most once per process."""
    if "a_error" not in _CACHE:
        _CACHE["a_error"] = cert._rebuild_a_error(fix["split"], fix["systematic"])
    return _CACHE["a_error"]


def _quadrature(fix):
    """Quadrature variance of the REAL error map over ``u = s z``, at most once per process."""
    if "var_quad" not in _CACHE:
        z, w = cert._nodes()
        evals = np.stack([cert.forward_err(fix, cert.S_U * float(zi)) for zi in z], axis=0)
        mean = np.einsum("i,ink->nk", w, evals)
        second_moment = np.einsum("i,ink,inl->nkl", w, evals, evals)
        _CACHE["var_quad"] = second_moment - np.einsum("nk,nl->nkl", mean, mean)
    return _CACHE["var_quad"]


def test_1_the_moments_carry_s_cubed_and_not_s_to_the_fourth():
    """Arm 1: the closed form with exponent 3 IS the quadrature variance; exponent 4 is not.

    Synthetic cubic with known ``A, b, c``: the closed form and the 20-node Gauss-Hermite
    moments are independent computations, so agreement at ``2.7e-16`` is arithmetic and not a
    shared assumption.  At ``s != 1`` the wrong exponent is off by ``1.5e-04``, i.e. eight
    orders of magnitude above the agreement, so the arm separates the two readings.
    """
    s = cert.S_U
    a_error = s * cert.LINEAR
    var_ref = cert.moment_variance(s).var

    var_s3 = cert.closed_form_variance(a_error, cert.QUADRATIC, cert.CUBIC, s, 3)
    var_s4 = cert.closed_form_variance(a_error, cert.QUADRATIC, cert.CUBIC, s, 4)

    rel_s3 = cert._rel_error(var_s3, var_ref)
    rel_s4 = cert._rel_error(var_s4, var_ref)
    assert rel_s3 <= 1e-12, f"exponent 3 off the quadrature by {rel_s3:.6e}"
    assert rel_s4 >= 1e-6, f"exponent 4 indistinguishable at rel {rel_s4:.6e}"

    # The exponent-3 block is what the certificate's own closed form encodes, and the variance
    # is that block plus a a^T -- no extra term may be hiding the difference.
    assert np.array_equal(
        var_s3,
        cert._outer_batch(a_error, a_error)
        + cert.curvature_block(a_error, cert.QUADRATIC, cert.CUBIC, s, 3),
    )
    # The two exponents differ by exactly one factor of s on the cross term, measured.
    ratio = cert._frob(
        cert.curvature_block(a_error, cert.QUADRATIC, cert.CUBIC, s, 4)
        - 2.0 * s ** 4 * np.outer(cert.QUADRATIC, cert.QUADRATIC)
        - 15.0 * s ** 6 * np.outer(cert.CUBIC, cert.CUBIC)
    ) / cert._frob(
        cert.curvature_block(a_error, cert.QUADRATIC, cert.CUBIC, s, 3)
        - 2.0 * s ** 4 * np.outer(cert.QUADRATIC, cert.QUADRATIC)
        - 15.0 * s ** 6 * np.outer(cert.CUBIC, cert.CUBIC)
    )
    assert math.isclose(ratio, s, rel_tol=1e-12), f"cross-term ratio {ratio:.12e} vs s {s:.12e}"


def test_2_at_sigma_u_one_the_two_exponents_are_the_same_matrix_exactly():
    """Arm 2: at ``sigma_u = 1`` the two readings coincide BITWISE -- not merely closely.

    This is the reason the exponent needs a certificate at all: the fixture's ``s`` is
    ``1.005e-02``, so any unit-scale sanity check at ``s = 1`` sees no difference.  Pinned
    exactly (no tolerance) so that "the variants agree" can never be read as "the exponent is
    immaterial".
    """
    a_error = cert.LINEAR.copy()
    block_s3 = cert.curvature_block(a_error, cert.QUADRATIC, cert.CUBIC, 1.0, 3)
    block_s4 = cert.curvature_block(a_error, cert.QUADRATIC, cert.CUBIC, 1.0, 4)
    assert np.array_equal(block_s3, block_s4)

    full_s3 = cert.closed_form_variance(a_error, cert.QUADRATIC, cert.CUBIC, 1.0, 3)
    full_s4 = cert.closed_form_variance(a_error, cert.QUADRATIC, cert.CUBIC, 1.0, 4)
    assert np.array_equal(full_s3, full_s4)

    # And BOTH are the quadrature variance at s = 1, so the coincidence is not two wrong answers
    # agreeing with each other.
    var_ref = cert.moment_variance(1.0).var
    assert cert._rel_error(full_s3, var_ref) <= 1e-12


def test_3_the_public_cov_error_block_is_the_s_cubed_block_at_the_truncation_floor():
    """Arm 3: end to end -- the block the PUBLIC prediction adds to ``cov_error``.

    The block is read as ``pred_curv.cov_error - pred_plain.cov_error``, never recomputed from
    the module's formula, so the arm sees what callers get.  It is compared with the quadrature
    variance of the REAL error map over ``u = s z``.

    The tolerance is MEASURED, not chosen: ``forward_err`` finite differences reproduce
    ``2 * second`` only to the floor left by the quartic term the caller's cubic fit does not
    carry (the certificate's L2), so no comparison against a cubic can be tighter than that
    floor.  A safety factor is applied and both numbers are reported in the assertion message.
    """
    fix = _fixture()
    a_error = _a_error(fix)
    block_code = np.asarray(fix["pred_curv"].cov_error, dtype=float) - np.asarray(
        fix["pred_plain"].cov_error, dtype=float
    )

    var_quad = _quadrature(fix)
    empirical = var_quad - np.einsum("nk,nl->nkl", a_error, a_error)

    b_k = np.asarray(fix["second"], dtype=float)
    c_k = np.asarray(fix["third"], dtype=float)
    block_s3 = cert.curvature_block(a_error, b_k, c_k, cert.S_U, 3)
    block_s4 = cert.curvature_block(a_error, b_k, c_k, cert.S_U, 4)

    # The public block IS the exponent-3 block (to rounding), and is NOT the exponent-4 one.
    rel_public_vs_s3 = cert._rel_error(block_code, block_s3)
    rel_public_vs_s4 = cert._rel_error(block_code, block_s4)
    assert rel_public_vs_s3 <= 1e-12, (
        f"public block differs from the s**3 block by rel {rel_public_vs_s3:.6e}"
    )
    assert rel_public_vs_s4 >= 1e-3, (
        f"public block matches the s**4 block to rel {rel_public_vs_s4:.6e}"
    )

    # The truncation floor: h = s/24 second difference of the real map vs 2 * second.
    h = cert.S_U / 24.0
    d2 = (
        cert.forward_err(fix, h) - 2.0 * cert.forward_err(fix, 0.0) + cert.forward_err(fix, -h)
    ) / h ** 2
    floor = cert._rel_error(d2, 2.0 * b_k)
    tolerance = FLOOR_SAFETY * floor
    # The floor is a property of the cubic fit, so it may not drift by orders of magnitude.
    assert math.isclose(floor, FLOOR_REFERENCE, rel_tol=0.1), (
        f"truncation floor moved to {floor:.6e} from {FLOOR_REFERENCE:.6e}"
    )

    rel_s3 = cert._rel_error(block_s3, empirical)
    rel_s4 = cert._rel_error(block_s4, empirical)
    assert rel_s3 <= tolerance, (
        f"s**3 block vs quadrature: rel {rel_s3:.6e} > {tolerance:.6e} "
        f"(floor {floor:.6e} x {FLOOR_SAFETY})"
    )
    assert rel_s4 >= 0.1, (
        f"s**4 block vs quadrature is only rel {rel_s4:.6e} away -- the arm would not separate "
        f"the two readings (floor {floor:.6e})"
    )


def test_4_a_error_from_public_fields_is_the_s_scaled_derivative_of_the_real_map():
    """Arm 4: ``a_error`` already carries one factor of ``s`` -- measured, not assumed.

    ``a_error`` is REBUILT here from the public fields of the split and of the declared
    systematic (the certificate's copy of ``c12_inversion.py:930-936``) and compared with a
    symmetric 5-point stencil of the real error map in ``u``.  Agreement with ``s * de/du`` at
    ``~1e-10`` and disagreement with ``de/du`` at ``~1/s`` is what makes the one-factor
    substitution legitimate; without the contrast the first comparison would be uninformative.
    """
    fix = _fixture()
    a_error = _a_error(fix)

    h = cert.S_U / float(cert.STENCIL_K)
    g_2p = cert.forward_err(fix, 2.0 * h)
    g_p = cert.forward_err(fix, h)
    g_m = cert.forward_err(fix, -h)
    g_2m = cert.forward_err(fix, -2.0 * h)
    de_du = (-g_2p + 8.0 * g_p - 8.0 * g_m + g_2m) / (12.0 * h)

    rel_scaled = cert._rel_error(cert.S_U * de_du, a_error)
    rel_unscaled = cert._rel_error(de_du, a_error)
    assert rel_scaled <= 1e-8, f"a_error vs s * de/du: rel {rel_scaled:.6e}"
    assert rel_unscaled >= 1.0, f"a_error vs de/du is only rel {rel_unscaled:.6e} away"
    # Neither number alone shows the substitution: the two MUST differ by a large factor.
    assert rel_unscaled > 1e9 * rel_scaled


def test_5_the_certificate_prints_no_verdict_token():
    """Arm 5: the report runs clean and issues no verdict word, by design.

    The certificate is evidence, never a gate: a stray ``PASS``/``FAIL`` brought in by a later
    edit would be a real defect, not a stricter reading.  The report is run as a subprocess so
    the arm sees exactly what an operator sees.
    """
    first = subprocess.run(
        [sys.executable, "-B", str(CERT_SCRIPT)],
        cwd=str(_ROOT),
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert first.returncode == 0, (
        f"exit {first.returncode}\nSTDOUT:\n{first.stdout}\nSTDERR:\n{first.stderr}"
    )
    combined = first.stdout + first.stderr
    assert "PASS" not in combined
    assert "FAIL" not in combined
