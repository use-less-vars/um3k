"""C12 -- tests for emfit/gamma_supply.py, the MODEL/SYNTHETIC beta supply.

What these tests are for: every property the module CLAIMS is measured here, on this
tree, with expected values written out -- the covariance against an independent
re-implementation of the spec section 4 formula, the interleaved layout entry by entry,
the half-open band and its edge-exclusion margin, the eleven refusal codes of spec
section 6 (each one exercised), the closedness of that vocabulary, the absence of any
sigma default, the declared table of spec section 4, and one arm driven by the REAL
emfit.mode2d solver rather than a stub.

Test integrity: expected values only; no deleted assertions; no `in` used for `==`; no
skips, xfails or conditional skips; no loosened tolerances.  The two tolerances that
appear below are stated where they are used and are justified there: 1.0e-15 relative for
the covariance reference (a floating-point round-off budget, measured at 2.3e-16 on this
tree) and 1.0e-12 relative for the k0^2 - beta^2 spread of the real-mode2d arm (measured
at 1.8e-15 on this tree).

Nothing here is a measured record.  The supply under test is MODEL/SYNTHETIC and every
number in it is either computed by a solver in this tree or declared in the module.
"""

from __future__ import annotations

import dataclasses
import hashlib
import inspect
import math

import numpy as np
import pytest

from emfit import gamma_supply as gs
from emfit import mode2d as m2
from emfit.mode2d import C0


# ----------------------------------------------------------------------
# fixtures shared by the arms below
# ----------------------------------------------------------------------
F_LO = 1.0e9
F_HI = 1.1e9
D_M = 1.0e-3

#: A record identity of the documented C11 form, ``rec-`` plus 32 hex characters
#: (docs/handover/te_review_v9_request.md:274).  No real C11 record identity exists in
#: this tree, so this is a SYNTHETIC string of that form used only to make the overlap
#: refusal fire -- it names no record and is not evidence that one exists.
SYNTHETIC_RECORD = "rec-" + hashlib.sha256(b"synthetic-only-c12-test").hexdigest()[:32]


class _Mode:
    """The two attributes :func:`emfit.gamma_supply.beta_band` reads off a mode."""

    def __init__(self, beta, residual=1.0e-12, candidate_residuals=()):
        self.beta = beta
        self.residual = residual
        self.candidate_residuals = candidate_residuals


def _stub_solve(beta_fn=None, residual_fn=None):
    """A stand-in solver: one mode per frequency, with no emfit.mode2d in the way."""
    if beta_fn is None:
        beta_fn = lambda f: 20.0 + 1.0e-9 * (f - F_LO)  # noqa: E731 - a stub, named below
    if residual_fn is None:
        residual_fn = lambda f: 1.0e-12  # noqa: E731

    def solve(freq_hz):
        return _Mode(beta_fn(freq_hz), residual_fn(freq_hz))

    return solve


def _supply(**overrides):
    """The reference supply: 9 requested bins, margin 1, so 7 supplied bins."""
    kwargs = dict(
        solve=_stub_solve(),
        f_lo_hz=F_LO,
        f_hi_hz=F_HI,
        n_freq=9,
        d_m=D_M,
        sigma_d_rel=2.0e-3,
        sigma_rel_disc=3.0e-4,
        sigma_rel_class=1.5e-2,
        residual_tolerance=1.0e-8,
        edge_margin_bins=1,
        derivation_source="tests/test_c12_beta_supplier.py stub solver",
        lineage=frozenset(),
    )
    kwargs.update(overrides)
    return gs.build_gamma_supply(**kwargs)


def _interleaved(beta, d_m):
    """The interleaved product vector a declared ``beta`` and thickness produce."""
    stacked = np.zeros(2 * int(np.asarray(beta).size), dtype=float)
    stacked[1::2] = np.asarray(beta, dtype=float) * d_m
    return stacked


def _expect_refusal(code, thunk):
    """Run ``thunk`` and require ``GammaSupplyRefused`` carrying exactly ``code``."""
    with pytest.raises(gs.GammaSupplyRefused) as excinfo:
        thunk()
    assert excinfo.value.code == code, (excinfo.value.code, code)
    assert isinstance(excinfo.value.detail, str)
    assert excinfo.value.detail.strip() != ""
    assert str(excinfo.value).startswith(code + ": ")
    return excinfo.value


# ----------------------------------------------------------------------
# (1) the covariance is symmetric and positive semidefinite -- by construction
# ----------------------------------------------------------------------
def test_covariance_is_symmetric_and_psd_over_random_draws():
    """A sum of PSD kernels is PSD, so no projection is needed and none is permitted.

    The module declares the three terms as ``s_d^2 u u^T``, ``s_c^2 u u^T`` and the
    Schur product ``s_r^2 rho(f_i, f_j) u u^T`` with ``rho`` an OU kernel; each is PSD,
    their sum is PSD.  This arm measures that on 32 draws over four band lengths,
    including the ``n = 3`` floor of spec section 3 item 5.
    """
    rng = np.random.default_rng(20261205)
    draws = 0
    for n in (3, 4, 7, 11):
        for _ in range(8):
            freq = np.sort(rng.uniform(F_LO, F_HI, n))
            beta = rng.uniform(5.0, 500.0, n)
            d = rng.uniform(1.0e-5, 1.0e-1)
            s_d = rng.uniform(0.0, 5.0e-3)
            s_r = rng.uniform(0.0, 5.0e-4)
            s_c = rng.uniform(0.0, 2.0e-2)
            corr_len = rng.uniform(1.0e5, 1.0e9)
            cov = gs.cov_product_g(freq, beta, d, s_d, s_r, s_c, corr_len)
            assert cov.shape == (2 * n, 2 * n)
            assert cov.dtype == np.float64
            # Symmetric EXACTLY, not merely to a tolerance: every entry is a sum of the
            # same three products in the same order at (i, j) and (j, i).
            assert np.array_equal(cov, cov.T)
            largest = float(np.max(np.abs(cov)))
            smallest = float(np.min(np.linalg.eigvalsh(cov)))
            assert smallest >= -gs.PSD_TOLERANCE * largest
            draws += 1
    assert draws == 32


# ----------------------------------------------------------------------
# (2) the covariance against an independent reference formula
# ----------------------------------------------------------------------
def test_covariance_matches_independent_reference_formula():
    """Spec section 4, re-implemented here in nested loops from the prose formula.

    ``Cov(x[2i+1], x[2j+1]) = u_i u_j [ s_d^2 + s_c^2 + s_r^2 exp(-|f_i - f_j| / L) ]``
    with ``u_k = beta_k d``, and every Re side exactly ``0.0``.
    """
    supply = _supply()
    n = supply.n_freq
    assert n == 7
    u = supply.beta * supply.d_m
    s_d = supply.sigma_d_rel
    s_r = supply.sigma_rel_disc
    s_c = supply.sigma_rel_class
    corr_len = supply.corr_len_hz
    cov = supply.cov_product_G
    checked = 0
    for i in range(n):
        for j in range(n):
            rho = math.exp(
                -abs(float(supply.freq_hz[i]) - float(supply.freq_hz[j])) / corr_len
            )
            reference = (u[i] * u[j]) * (s_d * s_d + s_c * s_c + s_r * s_r * rho)
            got = cov[2 * i + 1, 2 * j + 1]
            if reference == 0.0:
                assert got == 0.0
            else:
                assert abs(got - reference) <= 1.0e-15 * abs(reference), (
                    i,
                    j,
                    got,
                    reference,
                )
            assert cov[2 * i, 2 * j] == 0.0
            assert cov[2 * i, 2 * j + 1] == 0.0
            assert cov[2 * i + 1, 2 * j] == 0.0
            checked += 1
    assert checked == n * n


# ----------------------------------------------------------------------
# (3) the zero blocks: alpha(f) := 0 by the constraint, not by measurement
# ----------------------------------------------------------------------
def test_real_block_zero_and_cross_blocks_are_exactly_zero():
    supply = _supply()
    cov = supply.cov_product_G
    assert np.all(cov[0::2, :] == 0.0)
    assert np.all(cov[:, 0::2] == 0.0)
    assert np.all(supply.G[0::2] == 0.0)
    real = supply.real_product_G()
    assert real.shape == (supply.n_freq,)
    assert np.all(real == 0.0)
    assert supply.lossy_claimed is False
    docstring = gs.GammaSupply.real_product_G.__doc__ or ""
    assert "a constant zero, by the constraint, not by measurement" in docstring


# ----------------------------------------------------------------------
# (4) the interleaved layout, entry by entry
# ----------------------------------------------------------------------
def test_interleave_layout_is_re_then_im():
    supply = _supply()
    n = supply.n_freq
    assert supply.G.shape == (2 * n,)
    for k in range(n):
        assert supply.G[2 * k] == 0.0
        assert supply.G[2 * k + 1] == supply.beta[k] * supply.d_m
    assert np.array_equal(supply.G[1::2], supply.beta * supply.d_m)
    assert np.array_equal(supply.g, 1j * supply.beta)
    assert np.array_equal(np.asarray(supply.g).real, np.zeros(n))


# ----------------------------------------------------------------------
# (5) no lossy claim is authorisable
# ----------------------------------------------------------------------
def test_lossy_refused_on_nonzero_alpha_and_on_lossy_claimed():
    supply = _supply()
    _expect_refusal(
        gs.LOSSY_CASE_NOT_AUTHORISED,
        lambda: dataclasses.replace(supply, lossy_claimed=True),
    )
    with_real_part = supply.g + 1.0e-9
    assert not np.array_equal(with_real_part, 1j * supply.beta)
    _expect_refusal(
        gs.LOSSY_CASE_NOT_AUTHORISED,
        lambda: dataclasses.replace(supply, g=with_real_part),
    )
    G_with_real = np.array(supply.G, dtype=float)
    G_with_real[0] = 1.0e-9
    _expect_refusal(
        gs.LOSSY_CASE_NOT_AUTHORISED,
        lambda: dataclasses.replace(supply, G=G_with_real),
    )


# ----------------------------------------------------------------------
# (6) an absent covariance is refused, at construction AND at consumption
# ----------------------------------------------------------------------
def test_no_uncertainty_is_refused_when_covariance_is_absent():
    supply = _supply()
    exc = _expect_refusal(
        gs.GAMMA_HAS_NO_UNCERTAINTY,
        lambda: dataclasses.replace(supply, cov_product_G=None),
    )
    assert "zero covariance is a different claim" in exc.detail


def test_no_uncertainty_is_refused_at_the_point_of_consumption():
    """The constructor already refuses ``None``, so this arm reaches the consumer check.

    ``GammaSupply.product_covariance`` re-states the predicate where a consumer actually
    asks for the number (spec section 6 lists it as a point-of-consumption check), and
    :class:`GammaSupply` is frozen, so the only way to reach that branch without touching
    the source is ``object.__setattr__`` -- which is exactly the state a serialiser or a
    ``__dict__`` rewrite could produce.  The object is not used again after this arm.
    """
    supply = _supply()
    object.__setattr__(supply, "cov_product_G", None)
    _expect_refusal(gs.GAMMA_HAS_NO_UNCERTAINTY, supply.product_covariance)


# ----------------------------------------------------------------------
# (7) the half-open band and the edge-exclusion margin
# ----------------------------------------------------------------------
def test_band_edges_are_half_open_and_the_outer_bins_excluded():
    banded = gs.beta_band(
        _stub_solve(),
        f_lo_hz=F_LO,
        f_hi_hz=F_HI,
        n_freq=9,
        residual_tolerance=1.0e-8,
        edge_margin_bins=1,
    )
    assert banded.n_freq_requested == 9
    assert banded.edge_margin_bins == 1
    assert banded.n_freq == 7
    assert banded.band == (F_LO, F_HI)
    assert banded.residual_tolerance == 1.0e-8
    width = F_HI - F_LO
    expected = F_LO + width * (np.arange(1, 8) / 9.0)
    assert np.array_equal(banded.freq_hz, expected)
    assert np.all(banded.freq_hz >= F_LO)
    assert np.all(banded.freq_hz < F_HI)
    assert banded.freq_hz[0] > F_LO
    assert banded.freq_hz[-1] < F_HI
    assert len(banded.excluded_bins) == 2
    assert [item[0] for item in banded.excluded_bins] == [0, 8]
    assert banded.excluded_bins[0][1] == F_LO
    assert banded.excluded_bins[1][1] == F_LO + width * (8.0 / 9.0)
    assert "f_lo" in banded.excluded_bins[0][2]
    assert "f_hi" in banded.excluded_bins[1][2]
    assert len(banded.residuals) == 7
    assert len(banded.candidate_residuals) == 7

    supply = _supply()
    assert supply.n_freq == 7
    assert supply.band == (F_LO, F_HI)
    assert np.array_equal(supply.freq_hz, expected)

    # A band the supplied axis does not fit in -- inside out, and both shifts.
    _expect_refusal(
        gs.GAMMA_BAND_MISMATCH,
        lambda: dataclasses.replace(supply, band=(F_LO, F_LO - 1.0)),
    )
    _expect_refusal(
        gs.GAMMA_BAND_MISMATCH,
        lambda: dataclasses.replace(supply, band=(F_LO + 5.0e7, F_HI)),
    )
    _expect_refusal(
        gs.GAMMA_BAND_MISMATCH,
        lambda: dataclasses.replace(supply, band=(F_LO, F_LO + 2.0e6)),
    )
    _expect_refusal(
        gs.GAMMA_BAND_MISMATCH,
        lambda: dataclasses.replace(supply, band=(F_LO, F_HI, 1.0)),
    )
    # 4 requested bins with a margin of 1 leaves 2 supplied, below the floor of 3.
    _expect_refusal(gs.GAMMA_BAND_MISMATCH, lambda: _supply(n_freq=4))
    # A non-increasing supplied axis is not a grid over the band.
    shuffled = np.array(supply.freq_hz, dtype=float)
    shuffled[3], shuffled[4] = shuffled[4], shuffled[3]
    _expect_refusal(
        gs.GAMMA_BAND_MISMATCH,
        lambda: dataclasses.replace(supply, freq_hz=shuffled),
    )


# ----------------------------------------------------------------------
# (8) an unidentifiable bin stops the driver -- no extrapolation, no interpolation
# ----------------------------------------------------------------------
def test_edge_refuse_stops_at_an_unidentifiable_band_edge_bin():
    """The driver refuses at the first bad bin and never solves past it.

    Four arms, each with a call counter: a bad residual at bin 0 (the band edge) refuses
    after exactly 1 solve call; a bad residual at the last bin refuses after 9 calls, with
    no tenth, extrapolated call; ``beta`` absent at bin 0 refuses; a bad interior bin
    refuses there, with no interpolation across the gap.
    """
    calls = {"n": 0}

    def solve_bad_first(freq_hz):
        calls["n"] += 1
        return _Mode(20.0, residual=1.0e-3 if calls["n"] == 1 else 1.0e-12)

    exc = _expect_refusal(
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        lambda: gs.beta_band(
            solve_bad_first,
            f_lo_hz=F_LO,
            f_hi_hz=F_HI,
            n_freq=9,
            residual_tolerance=1.0e-8,
            edge_margin_bins=1,
        ),
    )
    assert calls["n"] == 1
    assert "band-edge bin 0" in exc.detail
    assert repr(F_LO) in exc.detail

    calls_last = {"n": 0}

    def solve_bad_last(freq_hz):
        calls_last["n"] += 1
        return _Mode(20.0, residual=1.0e-3 if calls_last["n"] == 9 else 1.0e-12)

    exc_last = _expect_refusal(
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        lambda: gs.beta_band(
            solve_bad_last,
            f_lo_hz=F_LO,
            f_hi_hz=F_HI,
            n_freq=9,
            residual_tolerance=1.0e-8,
            edge_margin_bins=1,
        ),
    )
    assert calls_last["n"] == 9
    assert "band-edge bin 8" in exc_last.detail

    absent = {"n": 0}

    def solve_beta_absent(freq_hz):
        absent["n"] += 1
        return _Mode(None)

    exc_absent = _expect_refusal(
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        lambda: gs.beta_band(
            solve_beta_absent,
            f_lo_hz=F_LO,
            f_hi_hz=F_HI,
            n_freq=9,
            residual_tolerance=1.0e-8,
            edge_margin_bins=1,
        ),
    )
    assert absent["n"] == 1
    assert "beta is None" in exc_absent.detail

    interior = {"n": 0}

    def solve_bad_interior(freq_hz):
        interior["n"] += 1
        return _Mode(20.0, residual=1.0e-3 if interior["n"] == 6 else 1.0e-12)

    exc_interior = _expect_refusal(
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        lambda: gs.beta_band(
            solve_bad_interior,
            f_lo_hz=F_LO,
            f_hi_hz=F_HI,
            n_freq=9,
            residual_tolerance=1.0e-8,
            edge_margin_bins=1,
        ),
    )
    assert interior["n"] == 6
    assert "interior bin 5" in exc_interior.detail

    # A non-positive tracked beta refuses the same way, and nothing else does.
    _expect_refusal(
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        lambda: _supply(solve=_stub_solve(beta_fn=lambda f: 0.0)),
    )
    _expect_refusal(
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        lambda: _supply(solve=_stub_solve(beta_fn=lambda f: -1.0)),
    )


# ----------------------------------------------------------------------
# (9) the label is MODEL/SYNTHETIC and nothing else
# ----------------------------------------------------------------------
def test_label_must_be_model_synthetic():
    supply = _supply()
    assert supply.label == "MODEL/SYNTHETIC"
    assert supply.lossy_claimed is False
    assert gs.ADMISSIBLE_LABELS == frozenset({"MODEL/SYNTHETIC"})
    for wrong in ("MEASURED", "MODEL", "SYNTHETIC", "CODE", "ALGEBRA", ""):
        _expect_refusal(
            gs.SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC,
            lambda wrong=wrong: dataclasses.replace(supply, label=wrong),
        )


# ----------------------------------------------------------------------
# (10) the overlap refusal, on a non-empty lineage
# ----------------------------------------------------------------------
def test_overlap_refusal_fires_on_a_supplied_non_empty_lineage():
    overlapping = _supply(lineage=frozenset({SYNTHETIC_RECORD}))
    assert overlapping.lineage == frozenset({SYNTHETIC_RECORD})
    exc = _expect_refusal(
        gs.GAMMA_LINEAGE_OVERLAPS_RECORD,
        lambda: overlapping.assert_no_record_overlap(SYNTHETIC_RECORD),
    )
    assert SYNTHETIC_RECORD in exc.detail

    other = _supply()
    _expect_refusal(
        gs.GAMMA_LINEAGE_OVERLAPS_RECORD,
        lambda: overlapping.combined_product_covariance(
            other, record_identity=SYNTHETIC_RECORD
        ),
    )
    _expect_refusal(
        gs.GAMMA_LINEAGE_OVERLAPS_RECORD,
        lambda: other.combined_product_covariance(
            overlapping, record_identity=SYNTHETIC_RECORD
        ),
    )

    disjoint_identity = "rec-" + hashlib.sha256(b"disjoint-c12-test").hexdigest()[:32]
    assert disjoint_identity != SYNTHETIC_RECORD
    assert other.assert_no_record_overlap(disjoint_identity) is None
    with pytest.raises(gs.IndependenceNotAuthorised) as excinfo:
        other.combined_product_covariance(other, record_identity=disjoint_identity)
    assert excinfo.value.basis == "RECORD_IDS_DISJOINT_ONLY"
    assert excinfo.value.detail.strip() != ""
    # Not a twelfth code: IndependenceNotAuthorised is not a GammaSupplyRefused.
    assert not isinstance(excinfo.value, gs.GammaSupplyRefused)


# ----------------------------------------------------------------------
# (11) lineage: empty is admissible, absent is refused
# ----------------------------------------------------------------------
def test_lineage_empty_is_admissible_and_absent_is_refused():
    empty = _supply(lineage=frozenset())
    assert empty.lineage == frozenset()
    assert empty.derivation_class == "ANALYTIC_MODEL"
    assert empty.assert_no_record_overlap(SYNTHETIC_RECORD) is None

    _expect_refusal(
        gs.GAMMA_HAS_NO_LINEAGE,
        lambda: dataclasses.replace(empty, lineage=None),
    )
    _expect_refusal(
        gs.GAMMA_HAS_NO_LINEAGE,
        lambda: dataclasses.replace(empty, lineage=()),
    )
    _expect_refusal(
        gs.GAMMA_HAS_NO_LINEAGE,
        lambda: dataclasses.replace(empty, lineage={SYNTHETIC_RECORD}),
    )
    # The empty set and the absent field are different outcomes, not one outcome twice.
    assert isinstance(empty, gs.GammaSupply)
    assert _catch_code(lambda: dataclasses.replace(empty, lineage=None)) == (
        gs.GAMMA_HAS_NO_LINEAGE
    )
    assert _catch_code(lambda: _supply(lineage=frozenset())) is None


def _catch_code(thunk):
    """The refusal code ``thunk`` raises, or ``None`` when it raises nothing."""
    try:
        thunk()
    except gs.GammaSupplyRefused as exc:
        return exc.code
    return None


# ----------------------------------------------------------------------
# (12) the remaining codes: shape, symmetry, spectrum, finiteness
# ----------------------------------------------------------------------
def test_remaining_refusal_codes_shape_symmetry_spectrum_finiteness():
    supply = _supply()
    n = supply.n_freq
    cov = supply.cov_product_G
    assert np.array_equal(supply.product_covariance(), cov)

    _expect_refusal(
        gs.GAMMA_COV_SHAPE_MISMATCH,
        lambda: dataclasses.replace(supply, cov_product_G=np.zeros(2 * n)),
    )
    _expect_refusal(
        gs.GAMMA_COV_SHAPE_MISMATCH,
        lambda: dataclasses.replace(supply, cov_product_G=np.zeros((2 * n, 2 * n + 1))),
    )
    _expect_refusal(
        gs.GAMMA_COV_SHAPE_MISMATCH,
        lambda: dataclasses.replace(supply, cov_product_G=[[0.0] * (2 * n)] * (2 * n)),
    )
    _expect_refusal(
        gs.GAMMA_COV_SHAPE_MISMATCH,
        lambda: dataclasses.replace(supply, beta=supply.beta[:-1]),
    )
    _expect_refusal(
        gs.GAMMA_COV_SHAPE_MISMATCH,
        lambda: dataclasses.replace(supply, G=supply.G[:-1]),
    )
    _expect_refusal(
        gs.GAMMA_COV_SHAPE_MISMATCH,
        lambda: dataclasses.replace(supply, g=supply.g[:-1]),
    )

    asymmetric = np.array(cov, dtype=float)
    asymmetric[1, 3] += 1.0e-3
    assert not np.array_equal(asymmetric, asymmetric.T)
    _expect_refusal(
        gs.GAMMA_COV_NOT_SYMMETRIC,
        lambda: dataclasses.replace(supply, cov_product_G=asymmetric),
    )

    # Symmetric, finite, positive diagonal, and still not a covariance: min eig = -1.
    indefinite = np.zeros((2 * n, 2 * n), dtype=float)
    indefinite[0, 0] = 1.0
    indefinite[0, 1] = 2.0
    indefinite[1, 0] = 2.0
    indefinite[1, 1] = 1.0
    for k in range(2, 2 * n):
        indefinite[k, k] = 1.0
    assert np.array_equal(indefinite, indefinite.T)
    assert np.all(np.diag(indefinite) > 0.0)
    assert float(np.min(np.linalg.eigvalsh(indefinite))) == -1.0
    _expect_refusal(
        gs.GAMMA_COV_NOT_PSD,
        lambda: dataclasses.replace(supply, cov_product_G=indefinite),
    )

    nan_cov = np.array(cov, dtype=float)
    nan_cov[1, 1] = np.nan
    _expect_refusal(
        gs.GAMMA_COV_NOT_FINITE,
        lambda: dataclasses.replace(supply, cov_product_G=nan_cov),
    )
    negative_diagonal = np.array(cov, dtype=float)
    negative_diagonal[1, 1] = -1.0
    _expect_refusal(
        gs.GAMMA_COV_NOT_FINITE,
        lambda: dataclasses.replace(supply, cov_product_G=negative_diagonal),
    )
    # A beta that is not a positive propagating constant.  The replacement carries a
    # consistent g and G as well, because the lossless constraint is checked BEFORE the
    # beta axis: a beta changed on its own is already refused as LOSSY_CASE_NOT_AUTHORISED
    # (g no longer equals 1j * beta), which is a different -- and correct -- complaint.
    negative_beta = np.array(supply.beta, dtype=float)
    negative_beta[2] = -1.0
    _expect_refusal(
        gs.LOSSY_CASE_NOT_AUTHORISED,
        lambda: dataclasses.replace(supply, beta=negative_beta),
    )
    _expect_refusal(
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        lambda: dataclasses.replace(
            supply,
            beta=negative_beta,
            g=1j * negative_beta,
            G=_interleaved(negative_beta, supply.d_m),
        ),
    )
    # A non-finite beta is reached through the covariance builder, not through the
    # constructor: ``g`` must equal ``1j * beta`` exactly, and ``1j * nan`` is never
    # array-equal to itself, so the constructor reports the non-finite beta as the lossy
    # claim it would imply.  Both outcomes are asserted rather than assumed.
    nan_beta = np.array(supply.beta, dtype=float)
    nan_beta[2] = np.nan
    _expect_refusal(
        gs.LOSSY_CASE_NOT_AUTHORISED,
        lambda: dataclasses.replace(supply, beta=nan_beta),
    )
    infinite_beta = np.array(supply.beta, dtype=float)
    infinite_beta[2] = np.inf
    _expect_refusal(
        gs.GAMMA_COV_NOT_FINITE,
        lambda: gs.cov_product_g(
            supply.freq_hz,
            infinite_beta,
            D_M,
            2.0e-3,
            3.0e-4,
            1.5e-2,
            supply.corr_len_hz,
        ),
    )
    nan_freq = np.array(supply.freq_hz, dtype=float)
    nan_freq[1] = np.nan
    _expect_refusal(
        gs.GAMMA_COV_NOT_FINITE,
        lambda: gs.cov_product_g(
            nan_freq,
            supply.beta,
            D_M,
            2.0e-3,
            3.0e-4,
            1.5e-2,
            supply.corr_len_hz,
        ),
    )


# ----------------------------------------------------------------------
# (13) the refusal vocabulary is closed, and every code is exercised
# ----------------------------------------------------------------------
def test_refusal_vocabulary_is_closed_and_all_eleven_codes_are_exercised():
    named = [
        gs.GAMMA_HAS_NO_UNCERTAINTY,
        gs.GAMMA_HAS_NO_LINEAGE,
        gs.GAMMA_LINEAGE_OVERLAPS_RECORD,
        gs.LOSSY_CASE_NOT_AUTHORISED,
        gs.GAMMA_COV_SHAPE_MISMATCH,
        gs.GAMMA_COV_NOT_SYMMETRIC,
        gs.GAMMA_COV_NOT_PSD,
        gs.GAMMA_COV_NOT_FINITE,
        gs.GAMMA_BAND_MISMATCH,
        gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
        gs.SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC,
    ]
    assert len(named) == 11
    assert gs.REFUSAL_CODES == tuple(named)
    for code in named:
        assert code == code
        assert isinstance(code, str)
    assert gs.GAMMA_HAS_NO_UNCERTAINTY == "GAMMA_HAS_NO_UNCERTAINTY"
    assert gs.GAMMA_HAS_NO_LINEAGE == "GAMMA_HAS_NO_LINEAGE"
    assert gs.GAMMA_LINEAGE_OVERLAPS_RECORD == "GAMMA_LINEAGE_OVERLAPS_RECORD"
    assert gs.LOSSY_CASE_NOT_AUTHORISED == "LOSSY_CASE_NOT_AUTHORISED"
    assert gs.GAMMA_COV_SHAPE_MISMATCH == "GAMMA_COV_SHAPE_MISMATCH"
    assert gs.GAMMA_COV_NOT_SYMMETRIC == "GAMMA_COV_NOT_SYMMETRIC"
    assert gs.GAMMA_COV_NOT_PSD == "GAMMA_COV_NOT_PSD"
    assert gs.GAMMA_COV_NOT_FINITE == "GAMMA_COV_NOT_FINITE"
    assert gs.GAMMA_BAND_MISMATCH == "GAMMA_BAND_MISMATCH"
    assert gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE == "SUPPLIER_BAND_EDGE_UNIDENTIFIABLE"
    assert gs.SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC == "SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC"

    vocabulary = set(gs.REFUSAL_CODES)
    assert len(vocabulary) == 11
    published = [
        name
        for name, value in vars(gs).items()
        if isinstance(value, str) and value in vocabulary
    ]
    assert len(published) == 11

    # An unknown code is a programming error, not a data condition: ValueError.
    with pytest.raises(ValueError):
        gs.GammaSupplyRefused("A_TWELFTH_CODE", "invented")
    with pytest.raises(ValueError):
        gs.GammaSupplyRefused(gs.INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY, "basis")

    supply = _supply()
    n = supply.n_freq
    cov = np.array(supply.cov_product_G, dtype=float)
    asymmetric = cov.copy()
    asymmetric[1, 3] += 1.0e-3
    indefinite = np.zeros((2 * n, 2 * n), dtype=float)
    indefinite[0, 0] = 1.0
    indefinite[0, 1] = 2.0
    indefinite[1, 0] = 2.0
    indefinite[1, 1] = 1.0
    for k in range(2, 2 * n):
        indefinite[k, k] = 1.0
    nan_cov = cov.copy()
    nan_cov[1, 1] = np.nan
    overlapping = _supply(lineage=frozenset({SYNTHETIC_RECORD}))

    cases = (
        (
            gs.GAMMA_HAS_NO_UNCERTAINTY,
            lambda: dataclasses.replace(supply, cov_product_G=None),
        ),
        (gs.GAMMA_HAS_NO_LINEAGE, lambda: dataclasses.replace(supply, lineage=None)),
        (
            gs.GAMMA_LINEAGE_OVERLAPS_RECORD,
            lambda: overlapping.assert_no_record_overlap(SYNTHETIC_RECORD),
        ),
        (
            gs.LOSSY_CASE_NOT_AUTHORISED,
            lambda: dataclasses.replace(supply, lossy_claimed=True),
        ),
        (
            gs.GAMMA_COV_SHAPE_MISMATCH,
            lambda: dataclasses.replace(supply, cov_product_G=np.zeros((2 * n, 2 * n + 1))),
        ),
        (
            gs.GAMMA_COV_NOT_SYMMETRIC,
            lambda: dataclasses.replace(supply, cov_product_G=asymmetric),
        ),
        (
            gs.GAMMA_COV_NOT_PSD,
            lambda: dataclasses.replace(supply, cov_product_G=indefinite),
        ),
        (
            gs.GAMMA_COV_NOT_FINITE,
            lambda: dataclasses.replace(supply, cov_product_G=nan_cov),
        ),
        (
            gs.GAMMA_BAND_MISMATCH,
            lambda: dataclasses.replace(supply, band=(F_LO, F_LO - 1.0)),
        ),
        (
            gs.SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
            lambda: _supply(solve=_stub_solve(beta_fn=lambda f: 0.0)),
        ),
        (
            gs.SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC,
            lambda: dataclasses.replace(supply, label="MEASURED"),
        ),
    )
    seen = []
    for code, thunk in cases:
        seen.append(_expect_refusal(code, thunk).code)
    assert len(seen) == 11
    assert len(set(seen)) == 11
    assert sorted(seen) == sorted(gs.REFUSAL_CODES)


# ----------------------------------------------------------------------
# (14) no sigma default: the caller states its declaration at the call site
# ----------------------------------------------------------------------
def test_no_sigma_defaults_caller_must_pass_all_three():
    cov_params = inspect.signature(gs.cov_product_g).parameters
    build_params = inspect.signature(gs.build_gamma_supply).parameters
    for sigma in ("sigma_d_rel", "sigma_rel_disc", "sigma_rel_class"):
        assert sigma in cov_params
        assert sigma in build_params
        assert cov_params[sigma].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert build_params[sigma].kind is inspect.Parameter.KEYWORD_ONLY
    for function in (gs.cov_product_g, gs.build_gamma_supply):
        for name, parameter in inspect.signature(function).parameters.items():
            assert parameter.default is inspect.Parameter.empty, (function.__name__, name)
    assert "corr_len_hz" not in build_params

    supply = _supply()
    with pytest.raises(TypeError):
        gs.cov_product_g(supply.freq_hz, supply.beta, D_M, 2.0e-3, 3.0e-4)
    with pytest.raises(TypeError):
        gs.build_gamma_supply(
            _stub_solve(),
            f_lo_hz=F_LO,
            f_hi_hz=F_HI,
            n_freq=9,
            d_m=D_M,
            sigma_d_rel=2.0e-3,
            sigma_rel_disc=3.0e-4,
            residual_tolerance=1.0e-8,
            edge_margin_bins=1,
            derivation_source="tests/test_c12_beta_supplier.py stub solver",
            lineage=frozenset(),
        )


# ----------------------------------------------------------------------
# (15) the declared error model IS the specification table
# ----------------------------------------------------------------------
def test_declared_error_model_is_the_specification_table():
    assert gs.DECLARED_SIGMA_D_REL == 1.0e-3
    assert gs.DECLARED_SIGMA_REL_DISC == 1.0e-4
    assert gs.DECLARED_SIGMA_REL_CLASS == 1.0e-2
    assert gs.DECLARED_CORR_LEN_FRACTION == 0.25
    assert gs.DECLARED_RESIDUAL_TOLERANCE == 1.0e-8
    assert gs.MIN_SUPPLIED_BINS == 3
    assert gs.SYMMETRY_TOLERANCE == 1.0e-12
    assert gs.PSD_TOLERANCE == 1.0e-12

    assert gs.LABEL_MODEL_SYNTHETIC == "MODEL/SYNTHETIC"
    assert gs.DERIVATION_CLASS_ANALYTIC_MODEL == "ANALYTIC_MODEL"
    assert gs.INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY == "RECORD_IDS_DISJOINT_ONLY"
    assert gs.PRODUCT_FORM_DIAGONAL_PRODUCT == "DIAGONAL_PRODUCT"
    assert gs.FREQ_BIN_CORRELATION_CORRELATED_BINS == "CORRELATED_BINS"

    supply = _supply()
    assert supply.corr_len_hz == 0.25 * (F_HI - F_LO)
    assert supply.sigma_d_rel == 2.0e-3
    assert supply.sigma_rel_disc == 3.0e-4
    assert supply.sigma_rel_class == 1.5e-2
    assert supply.d_m == D_M
    assert supply.derivation_source == "tests/test_c12_beta_supplier.py stub solver"
    assert supply.derivation_class == "ANALYTIC_MODEL"
    assert supply.independence_basis == "RECORD_IDS_DISJOINT_ONLY"
    assert supply.shared_channels_checked is None
    assert supply.cross_covariance is None
    assert supply.product_form == "DIAGONAL_PRODUCT"
    assert supply.freq_bin_correlation == "CORRELATED_BINS"
    assert supply.label == "MODEL/SYNTHETIC"
    assert supply.lossy_claimed is False
    assert supply.band == (F_LO, F_HI)


# ----------------------------------------------------------------------
# (16) the REAL emfit.mode2d solver drives the supplier
# ----------------------------------------------------------------------
def test_real_mode2d_solver_drives_the_supplier():
    """No stub: a 2 m x 1 m PEC box, ``solve_modes`` per bin, the module's own covariance.

    Measured on this tree: with ``k0^2`` in (5, 7.5), ``sigma = 0.5`` and ``k = 6``, this
    box gives ``beta^2 = k0^2 - 2.470346513596`` to a relative spread of 1.8e-15, with
    ``Mode2D.residual`` around 2e-14 and about 0.02 s per solve.  ``sigma = 4.0`` fails
    the solver's own eligibility guard, which is why 0.5 is used.
    """
    wall_tol = 1.0e-12
    mesh = m2.box_mesh(2.0, 1.0, 5, 5)
    low = mesh.nodes.min(axis=0)
    high = mesh.nodes.max(axis=0)
    walls = (
        lambda nodes: nodes[:, 0] <= low[0] + wall_tol,
        lambda nodes: nodes[:, 0] >= high[0] - wall_tol,
        lambda nodes: nodes[:, 1] <= low[1] + wall_tol,
        lambda nodes: nodes[:, 1] >= high[1] - wall_tol,
    )

    def solve(freq_hz):
        return m2.solve_modes(mesh, m2.k0_from_freq(freq_hz), 0.5, boundaries=walls, k=6)

    f_lo = C0 * math.sqrt(5.0) / (2.0 * math.pi)
    f_hi = C0 * math.sqrt(7.5) / (2.0 * math.pi)
    banded = gs.beta_band(
        solve,
        f_lo_hz=f_lo,
        f_hi_hz=f_hi,
        n_freq=5,
        residual_tolerance=gs.DECLARED_RESIDUAL_TOLERANCE,
        edge_margin_bins=1,
    )
    assert banded.n_freq == 3
    assert len(banded.residuals) == 3
    for residual in banded.residuals:
        assert residual < gs.DECLARED_RESIDUAL_TOLERANCE

    supply = gs.build_gamma_supply(
        solve,
        f_lo_hz=f_lo,
        f_hi_hz=f_hi,
        n_freq=5,
        d_m=D_M,
        sigma_d_rel=gs.DECLARED_SIGMA_D_REL,
        sigma_rel_disc=gs.DECLARED_SIGMA_REL_DISC,
        sigma_rel_class=gs.DECLARED_SIGMA_REL_CLASS,
        residual_tolerance=gs.DECLARED_RESIDUAL_TOLERANCE,
        edge_margin_bins=1,
        derivation_source="tests/test_c12_beta_supplier.py: emfit.mode2d box_mesh/solve_modes",
        lineage=frozenset(),
    )
    assert supply.n_freq == 3
    assert supply.label == "MODEL/SYNTHETIC"
    assert np.array_equal(supply.freq_hz, banded.freq_hz)
    # Two independent runs of the real solver differ by the round-off of its own
    # iteration (measured at 1.7e-15 relative on this tree), so the two beta axes are
    # compared to a stated 1.0e-12 relative budget rather than bitwise.
    beta_agreement = float(
        np.max(np.abs(supply.beta - banded.beta) / np.abs(banded.beta))
    )
    assert beta_agreement <= 1.0e-12, beta_agreement
    assert np.all(np.diff(supply.beta) > 0.0)

    k0_squared = np.array(
        [m2.k0_from_freq(float(f)) ** 2 for f in supply.freq_hz], dtype=float
    )
    assert np.all(k0_squared > 5.0)
    assert np.all(k0_squared < 7.5)
    transverse = k0_squared - supply.beta ** 2
    assert np.all(transverse > 0.0)
    spread = float((transverse.max() - transverse.min()) / transverse.min())
    assert spread <= 1.0e-12, (transverse, spread)

    assert np.all(supply.real_product_G() == 0.0)
    assert np.array_equal(supply.G[1::2], supply.beta * D_M)
    cov = supply.product_covariance()
    assert cov.shape == (6, 6)
    assert np.array_equal(cov, cov.T)
    assert float(np.min(np.linalg.eigvalsh(cov))) >= -gs.PSD_TOLERANCE * float(
        np.max(np.abs(cov))
    )
    assert supply.corr_len_hz == 0.25 * (f_hi - f_lo)
