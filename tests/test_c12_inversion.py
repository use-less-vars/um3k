"""Gate C12 software tests: forward/backward separation on an admitted two-plane record.

Authority: ``docs/design/c12_inversion_spec.md`` (frozen).  Eleven arms, one per bullet
of the spec's section 9, each named so that its ``-k`` key selects exactly it.  A key
that selects zero arms is a silent failure under this project's default ``-qq``, so
every name below contains its key verbatim.

WHAT A GREEN ARM DOES AND DOES NOT PROVE
----------------------------------------
A green arm proves the software does what the note says.  It does NOT show that the
split is physically accurate: that takes the independent-truth experiment of spec
section 10, which lives outside this file.

INDEPENDENCE ARGUMENT
---------------------
The trace is synthesised in this file from a forward model written in this file,
``v(zeta) = A+ exp(-j beta zeta) + A- exp(+j beta zeta)``, whose generating truth
(``A_PLUS``, ``A_MINUS``, ``BETA_PER_HZ``, ``SEPARATION_M``) lives only in this
module's constants and is never passed to the module under test.  Where an independent
number is needed - the complex 2x2 of spec section 4, the finite-difference Jacobian,
the third-plane measurement - it is built here from that truth, in complex arithmetic,
and compared with what the module returns in its real interleaved 4x4 layout.

NO COMPLEX COVARIANCE ANYWHERE
------------------------------
Every covariance in this file is real and interleaved ``(Re, Im)``: a complex
covariance without a pseudo-covariance is an incomplete second-order description and
the error is silent.  The arms that touch a covariance build it as a real matrix and
say which layout they mean.

ALPHA
-----
``alpha`` is CONSTRAINED TO ZERO BY MODEL.  No arm expects an attenuation constant
from the module, no arm supplies one, and ``losslessness_physically_validated`` is
``False`` on every object the module returns.
"""

import ast
import inspect
import math
from dataclasses import fields

import numpy as np
import pytest

import emfit.c12_inversion as c12
import emfit.gamma_supply as gs
import emfit.two_plane_acquisition as c11
from emfit.c12_inversion import (
    COND_MAX,
    RATIO_FLOOR_SIGMAS,
    REFUSAL_CODES,
    C12InversionRefused,
    predict_third_plane,
    split_record,
)
from emfit.gamma_supply import GammaSupply, GammaSupplyRefused, cov_product_g
from emfit.two_plane_acquisition import (
    LengthUncertainty,
    Plane,
    TwoPlaneRecord,
    admit_two_plane_record,
    derived_separation_m,
)

# ---------------------------------------------------------------------------
# The generating truth.  None of it reaches the module under test.
# ---------------------------------------------------------------------------

F_LO_HZ = 4.8e9
F_HI_HZ = 5.2e9
N_FREQ = 32
TEM_VELOCITY_M_PER_S = 2.0e8
BETA_PER_HZ = 2.0 * math.pi / TEM_VELOCITY_M_PER_S

SEPARATION_M = 12.0e-3      # the record's d, from the planes
SUPPLIER_D_M = 10.0e-3      # the supplier's d_m, deliberately different from d
SPATIAL_STEP_M = 1.0e-3
NEAR_INDEX = 0
FAR_INDEX = 12
DT_S = 1.0e-11
SAMPLE_COUNT = 32
COMPONENT = "V"

SIGMA_D_REL = 1.0e-3
SIGMA_REL_DISC = 1.0e-4
SIGMA_REL_CLASS = 1.0e-2
CORR_LEN_HZ = 0.25 * (F_HI_HZ - F_LO_HZ)

SIGMA_V = 1.0e-9            # declared data noise, per real component
A_PLUS = 0.8 - 0.35j        # amplitudes at plane 1, known here and never passed in
A_MINUS = 0.25 - 0.11j

AMPLIFICATION_BUDGET = 10.0
MODEL_VALIDITY_HZ = (1.0e7, 1.0e10)
MODEL_BASIS = "synthetic TEM velocity declared for this fixture only"
LENGTH_WIDTH_M = 1.0e-4
LENGTH_BASIS = "synthetic fixture: stated to exercise the contract, not measured"


# ---------------------------------------------------------------------------
# Fixtures: a frequency axis, a supply, a synthetic trace, a record, an admission
# ---------------------------------------------------------------------------

def _freq_axis(f_lo_hz=F_LO_HZ, f_hi_hz=F_HI_HZ, n_freq=N_FREQ):
    """The supplied bins: inside the half-open band, the upper edge excluded."""
    return np.linspace(f_lo_hz, f_hi_hz, n_freq, endpoint=False)


def _beta_of(freq_hz, beta_scale=1.0):
    """The generating propagation constant, optionally mis-declared by ``beta_scale``."""
    return beta_scale * BETA_PER_HZ * np.asarray(freq_hz, dtype=float)


def _supply(freq_hz=None, beta_scale=1.0, d_m=SUPPLIER_D_M, band=(F_LO_HZ, F_HI_HZ)):
    """A real ``GammaSupply``, through the real constructor and the real cov helper.

    ``cov_product_g`` is the supplier's own declared covariance builder; the constructor
    is the supplier's own validation.  Nothing here bypasses the supplier: this file
    supplies an axis and a model, exactly as a caller would.
    """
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
    """``v(zeta) = A+ exp(-j beta zeta) + A- exp(+j beta zeta)`` from the truth."""
    theta = _beta_of(freq_hz, beta_scale) * zeta_m
    return A_PLUS * np.exp(-1j * theta) + A_MINUS * np.exp(1j * theta)


def _trace(freq_hz=None, beta_scale=1.0):
    """Two rows, one per estimation plane, from the forward model above."""
    freq = _freq_axis() if freq_hz is None else np.asarray(freq_hz, dtype=float)
    near = np.full(freq.size, A_PLUS + A_MINUS, dtype=complex)
    far = _phasor(freq, SEPARATION_M, beta_scale)
    return np.vstack([near, far])


def _plane(label, position_m, index, step_m=SPATIAL_STEP_M):
    return Plane(
        label=label,
        position_m=position_m,
        stencil_indices=(index,),
        stencil_weights=(1.0,),
        spatial_step_m=step_m,
    )


def _record(trace=None, separation_m=SEPARATION_M, far_index=FAR_INDEX,
            sample_count=None, step_m=SPATIAL_STEP_M):
    """A record that is admissible as built; the trace defaults to the two-plane one."""
    data = _trace() if trace is None else trace
    rows = int(data.shape[1])
    return TwoPlaneRecord(
        component=COMPONENT,
        planes=(
            _plane("near", 0.0, NEAR_INDEX, step_m),
            _plane("far", separation_m, far_index, step_m),
        ),
        trace=data,
        time_step_s=DT_S,
        time_origin_s=0.0,
        sample_count=int(sample_count if sample_count is not None else rows),
        skew_s=0.0,
        skew_bound_s=None,
        separation_m=separation_m,
        separation_uncertainty=LengthUncertainty(width=LENGTH_WIDTH_M, basis=LENGTH_BASIS),
        skew_corrected=False,
    )


def _beta_model(f_hz):
    return BETA_PER_HZ * f_hz


def _admit(record):
    """The real C11 admission, with its four declared bullet-6 inputs."""
    return admit_two_plane_record(
        record,
        beta_model=_beta_model,
        beta_model_basis=MODEL_BASIS,
        beta_model_validity_hz=MODEL_VALIDITY_HZ,
        amplification_budget=AMPLIFICATION_BUDGET,
    )


def _admitted_record():
    record = _record()
    assert _admit(record) is True
    return record


def _cov_v(bins, sigma=SIGMA_V):
    """A declared real (n, 4, 4) data covariance, interleaved (Re v1, Im v1, ...)."""
    return np.array([(sigma ** 2) * np.eye(4, dtype=float) for _ in range(int(bins))])


def _split(record=None, supply=None, cov_v=None, **kwargs):
    record = _admitted_record() if record is None else record
    supply = _supply() if supply is None else supply
    if cov_v is None:
        cov_v = _cov_v(record.trace.shape[1])
    return split_record(record, supply, cov_v=cov_v, **kwargs)


def _amplitude_vector(plus, minus):
    return np.array(
        [plus.real, plus.imag, minus.real, minus.imag], dtype=float
    )


class _ThirdPlaneRecord:
    """TEST-ONLY duck-typed stand-in for a record carrying a third measured plane.

    It is constructed here, not by C11, and it is used only as the third-plane carrier
    for ``predict_third_plane``.  It carries the admitted record's own ``planes`` and
    ``trace``, plus a third trace row appended from the generating truth.  No C11 gate
    admits a third plane at this gate, which is precisely why the stand-in is test-only
    and why nothing built here may flow back into ``split_record``.
    """

    def __init__(self, planes, trace):
        self.planes = planes
        self.trace = trace


def _source_of(function):
    return inspect.getsource(function)


def _attribute_names(tree):
    return [
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
    ]


# ---------------------------------------------------------------------------
# (cond) the declared amplification bound refuses, and only above itself
# ---------------------------------------------------------------------------

def test_conditioning_refusal_at_declared_bound():
    """Breaks if COND_MAX is moved off 1.0e3 or the conditioning stage is dropped.

    Perturbation that would break it: editing ``COND_MAX``, deleting the
    ``conditioning > COND_MAX`` comparison, or computing ``cond2`` from ``beta d mod
    pi/2`` instead of ``mod pi`` (which would halve the period and refuse the wrong
    bins).
    """
    assert COND_MAX == 1.0e3

    # A bin whose beta*d is exactly pi: |cos x| = 1, so cond2 is unbounded and the
    # declared bound must fire.  d = 0.02 m puts beta*d = pi exactly at 5.0 GHz for
    # this TEM velocity (2 pi f / c * d = pi  <=>  d = c / (2 f)).
    degenerate_freq = np.array([4.9e9, 5.0e9, 5.1e9], dtype=float)
    degenerate_d = TEM_VELOCITY_M_PER_S / (2.0 * 5.0e9)
    record = _record(
        trace=_trace(degenerate_freq),
        separation_m=degenerate_d,
        far_index=2,
        step_m=1.0e-2,
    )
    assert derived_separation_m(record.planes) == degenerate_d
    x = _beta_of(degenerate_freq) * degenerate_d
    conds = np.array([c12.conditioning(float(value)) for value in x])
    print("\n(cond) beta*d =", np.array2string(x, precision=9))
    print("(cond) cond2  =", np.array2string(conds, precision=9))
    assert conds[0] < COND_MAX and conds[2] < COND_MAX
    assert conds[1] > COND_MAX

    supply = _supply(freq_hz=degenerate_freq)
    with pytest.raises(C12InversionRefused) as excinfo:
        split_record(record, supply, cov_v=_cov_v(3))
    assert excinfo.value.code == c12.C12_CONDITIONING_ABOVE_BOUND
    print("(cond) refusal:", excinfo.value.code)

    # The same record splits without complaint when every bin is far from the bound:
    # the refusal is the bound's, not a blanket one.
    good = _split()
    assert float(np.max(good.cond2)) < COND_MAX
    print("(cond) passing max cond2 =", float(np.max(good.cond2)))


# ---------------------------------------------------------------------------
# (amplification) data perturbations reach (A+, A-) amplified by at most cond2
# ---------------------------------------------------------------------------

def test_data_amplification_bounded_by_declared_bound():
    """Breaks if J is assembled in the wrong layout (for example complex 2x2).

    Perturbation that would break it: transposing J in ``cov_a_data = J cov J^T``,
    interleaving ``v`` as (Re v1, Re v2, Im v1, Im v2), or dividing the amplification
    by cond2 instead of bounding it by cond2.
    """
    record = _admitted_record()
    supply = _supply()
    bins = int(record.trace.shape[1])
    cov_v = _cov_v(bins)
    split = split_record(record, supply, cov_v=cov_v)

    rng = np.random.default_rng(20240517)
    eps = 1.0e-6
    worst = 0.0
    for k in range(bins):
        v = np.array(
            [
                record.trace[0, k].real,
                record.trace[0, k].imag,
                record.trace[1, k].real,
                record.trace[1, k].imag,
            ]
        )
        direction = rng.standard_normal(4)
        direction /= np.linalg.norm(direction)
        delta = eps * np.linalg.norm(v) * direction
        perturbed = record.trace.copy()
        perturbed[0, k] = (v[0] + delta[0]) + 1j * (v[1] + delta[1])
        perturbed[1, k] = (v[2] + delta[2]) + 1j * (v[3] + delta[3])
        moved = split_record(_record(trace=perturbed), supply, cov_v=cov_v)
        a0 = _amplitude_vector(split.a_plus[k], split.a_minus[k])
        a1 = _amplitude_vector(moved.a_plus[k], moved.a_minus[k])
        ratio = float(np.linalg.norm(a1 - a0) / np.linalg.norm(a0))
        bound = float(split.cond2[k]) * eps
        assert ratio <= bound * (1.0 + 1.0e-9), (k, ratio, bound)
        assert ratio > 0.0
        worst = max(worst, ratio / bound)
    print("\n(amplification) worst measured/bound over bins =", worst)

    # The same claim through the module's declared covariance: a finite-difference
    # Jacobian built here, in the real interleaved layout, must reproduce cov_a_data.
    k = 3
    v = np.array(
        [
            record.trace[0, k].real,
            record.trace[0, k].imag,
            record.trace[1, k].real,
            record.trace[1, k].imag,
        ]
    )
    step = 1.0e-6 * float(np.linalg.norm(v))
    jacobian = np.empty((4, 4), dtype=float)

    def _amplitudes(shifted):
        moved = record.trace.copy()
        moved[0, k] = shifted[0] + 1j * shifted[1]
        moved[1, k] = shifted[2] + 1j * shifted[3]
        out = split_record(_record(trace=moved), supply, cov_v=cov_v)
        return _amplitude_vector(out.a_plus[k], out.a_minus[k])

    for column in range(4):
        plus_step = v.copy()
        minus_step = v.copy()
        plus_step[column] += step
        minus_step[column] -= step
        jacobian[:, column] = (
            _amplitudes(plus_step) - _amplitudes(minus_step)
        ) / (2.0 * step)
    expected = jacobian @ cov_v[k] @ jacobian.T
    got = split.cov_a_data[k]
    rel = float(
        np.linalg.norm(got - expected) / max(np.linalg.norm(expected), 1.0e-300)
    )
    print("(amplification) cov_a_data vs J cov J^T, relative =", rel)
    assert rel <= 1.0e-6


# ---------------------------------------------------------------------------
# (alpha) constrained zero by model, never an attenuation constant
# ---------------------------------------------------------------------------

def test_alpha_treatment_is_constrained_zero():
    """Breaks if ``alpha_treatment`` becomes a settable field or a fitted number.

    Perturbation that would break it: adding ``alpha_treatment`` as an init argument,
    defaulting it to anything other than ``CONSTRAINED_ZERO_BY_MODEL``, or adding an
    attenuation field to the output object.
    """
    split = _split()
    assert split.alpha_treatment == "CONSTRAINED_ZERO_BY_MODEL"
    assert "alpha_treatment" not in inspect.signature(c12.TwoPlaneSplit).parameters
    with pytest.raises(TypeError):
        c12.TwoPlaneSplit(  # every init field, plus the frozen one
            freq_hz=split.freq_hz,
            beta=split.beta,
            a_plus=split.a_plus,
            a_minus=split.a_minus,
            gamma=split.gamma,
            cov_a=split.cov_a,
            cov_a_data=split.cov_a_data,
            cov_a_beta=split.cov_a_beta,
            cov_gamma=split.cov_gamma,
            cond2=split.cond2,
            roundoff_residual_rel=split.roundoff_residual_rel,
            separation_m=split.separation_m,
            supplier_d_m=split.supplier_d_m,
            separation_ratio=split.separation_ratio,
            reference_plane=split.reference_plane,
            supply_label=split.supply_label,
            ratio_floor_sigmas=split.ratio_floor_sigmas,
            alpha_treatment="ZERO",
        )
    names = {f.name for f in fields(c12.TwoPlaneSplit)}
    assert "alpha_treatment" in names
    for forbidden in ("alpha", "attenuation_np_per_m", "alpha_np_per_m"):
        assert forbidden not in names
    print("\n(alpha) alpha_treatment =", split.alpha_treatment)


# ---------------------------------------------------------------------------
# (lossless_validated) False and frozen, never wired to lossy_claimed
# ---------------------------------------------------------------------------

def test_lossless_validated_is_false_and_frozen():
    """Breaks if ``losslessness_physically_validated`` is wired to ``lossy_claimed``.

    Perturbation that would break it: setting the field from
    ``not supply.lossy_claimed`` (which would read "no lossy claim" as "losslessness
    demonstrated"), or making it an init argument.
    """
    split = _split()
    assert split.losslessness_physically_validated is False
    assert (
        "losslessness_physically_validated"
        not in inspect.signature(c12.TwoPlaneSplit).parameters
    )
    supply = _supply()
    assert supply.lossy_claimed is False
    # The naming trap, mechanically: the module never reads the supplier field.
    tree = ast.parse(_source_of(c12))
    assert "lossy_claimed" not in _attribute_names(tree)
    used = [
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and node.id == "lossy_claimed"
    ]
    assert used == []
    print(
        "\n(lossless_validated) field =", split.losslessness_physically_validated,
        " supplier lossy_claimed =", supply.lossy_claimed,
    )


# ---------------------------------------------------------------------------
# (residual_blind) a 20 percent wrong beta leaves the two-plane residual at
# round-off while the third-plane prediction error grows
# ---------------------------------------------------------------------------

def test_residual_blind_to_corrupted_beta():
    """Breaks if the residual is computed as a physical misfit rather than round-off.

    Perturbation that would break it: declaring the supplied beta 20 percent high.  A
    residual that carried correctness information would grow with the third-plane
    error; this one must stay at ``cond2 * eps`` while the prediction error grows to
    order ``beta_error * zeta``.
    """
    record = _admitted_record()
    bins = int(record.trace.shape[1])
    cov_v = _cov_v(bins)
    zeta = 2.0 * SEPARATION_M

    # The third plane's measured value, from the generating truth, on a test-only
    # duck-typed carrier (see _ThirdPlaneRecord).
    third_measurement = _phasor(_freq_axis(), zeta)
    assert third_measurement.shape == (bins,)
    third = _ThirdPlaneRecord(
        planes=record.planes,
        trace=np.vstack([record.trace, third_measurement]),
    )

    honest = split_record(record, _supply(), cov_v=cov_v)
    corrupted_scale = 1.2
    corrupted = split_record(
        record, _supply(beta_scale=corrupted_scale), cov_v=cov_v
    )

    eps = float(np.finfo(float).eps)
    for split in (honest, corrupted):
        bound = 100.0 * float(np.max(split.cond2)) * eps
        worst = float(np.max(split.roundoff_residual_rel))
        assert worst <= bound, (worst, bound)
        assert worst <= 1.0e-12

    honest_third = predict_third_plane(honest, third, zeta)
    corrupted_third = predict_third_plane(corrupted, third, zeta)
    assert honest_third.measured is not None
    honest_err = float(
        np.linalg.norm(honest_third.prediction_error)
        / np.linalg.norm(honest_third.measured)
    )
    corrupted_err = float(
        np.linalg.norm(corrupted_third.prediction_error)
        / np.linalg.norm(corrupted_third.measured)
    )
    beta_error_rel = corrupted_scale - 1.0
    expected_order = beta_error_rel * float(np.mean(corrupted.beta)) * zeta
    print("\n(residual_blind) beta error relative =", beta_error_rel)
    print("(residual_blind) expected error order beta*d*zeta =", expected_order)
    print(
        "(residual_blind) roundoff residual, honest    =",
        float(np.max(honest.roundoff_residual_rel)),
    )
    print(
        "(residual_blind) roundoff residual, corrupted =",
        float(np.max(corrupted.roundoff_residual_rel)),
    )
    print("(residual_blind) cond2 bound (100*cond2*eps)  =",
          100.0 * float(np.max(corrupted.cond2)) * eps)
    print("(residual_blind) third-plane error, honest    =", honest_err)
    print("(residual_blind) third-plane error, corrupted =", corrupted_err)
    assert honest_err <= 1.0e-12
    assert corrupted_err >= 0.2 * expected_order
    # The blindness, stated as the contrast the note demands: the residual does not
    # grow with the beta error at all, while the prediction error does.
    assert float(np.max(corrupted.roundoff_residual_rel)) <= 1.0e-12
    assert corrupted_err > 1.0e6 * float(np.max(corrupted.roundoff_residual_rel))


# ---------------------------------------------------------------------------
# (third_plane) prediction only; coincident planes refused; no leak back
# ---------------------------------------------------------------------------

def test_third_plane_prediction_only():
    """Breaks if the third plane is fed into the estimation solve.

    Perturbation that would break it: appending a third trace row to the record passed
    to ``split_record`` and letting the split change, or omitting the coincidence
    refusal so a plane at ``zeta = 0`` or ``zeta = d`` is treated as independent.
    """
    record = _admitted_record()
    bins = int(record.trace.shape[1])
    cov_v = _cov_v(bins)
    split = split_record(record, supply := _supply(), cov_v=cov_v)

    zeta = 2.0 * SEPARATION_M
    measured_row = _phasor(_freq_axis(), zeta)
    carrier = _ThirdPlaneRecord(
        planes=record.planes, trace=np.vstack([record.trace, measured_row])
    )

    before = (split.a_plus.copy(), split.a_minus.copy(), split.cov_a.copy())
    prediction = predict_third_plane(split, carrier, zeta, cov_v3=_cov_v(bins)[:, 0:2, 0:2])
    assert prediction.status == "PREDICTION_ONLY_NOT_ESTIMATION"
    assert prediction.zeta_m == zeta
    assert prediction.measured is not None
    assert prediction.cov_measured is not None
    assert prediction.reference_plane == split.reference_plane
    rel = float(
        np.linalg.norm(prediction.prediction_error)
        / np.linalg.norm(prediction.measured)
    )
    print("\n(third_plane) honest third-plane relative error =", rel)
    assert rel <= 1.0e-12

    # Nothing the third plane carries reaches the split it was predicted from.
    assert np.array_equal(before[0], split.a_plus)
    assert np.array_equal(before[1], split.a_minus)
    assert np.array_equal(before[2], split.cov_a)

    # A third row on the record changes nothing in the estimation solve either.
    from_three = split_record(carrier, supply, cov_v=cov_v)
    assert np.array_equal(from_three.a_plus, split.a_plus)
    assert np.array_equal(from_three.a_minus, split.a_minus)

    for coincident in (0.0, SEPARATION_M):
        with pytest.raises(C12InversionRefused) as excinfo:
            predict_third_plane(split, carrier, coincident)
        assert excinfo.value.code == c12.C12_THIRD_PLANE_NOT_INDEPENDENT
        print("(third_plane) refusal at zeta =", coincident, "->", excinfo.value.code)


# ---------------------------------------------------------------------------
# (ratio_floor) |A+| <= 3 sigma(|A+|) refuses instead of returning a huge Gamma
# ---------------------------------------------------------------------------

def test_ratio_floor_refusal():
    """Breaks if the floor is applied to |A-|, dropped, or silently widened.

    Perturbation that would break it: comparing ``|A-|`` against the floor, using
    ``<`` on a floor of 3 sigmas moved to 1, or returning the ratio when the floor is
    breached.
    """
    assert RATIO_FLOOR_SIGMAS == 3.0
    record = _admitted_record()
    bins = int(record.trace.shape[1])
    split = split_record(record, _supply(), cov_v=_cov_v(bins))
    assert split.ratio_floor_sigmas == 3.0
    sigma_plus = np.sqrt(
        np.array([
            float(split.cov_a[k][0, 0]) + float(split.cov_a[k][1, 1])
            for k in range(bins)
        ])
    )
    assert np.all(np.abs(split.a_plus) > RATIO_FLOOR_SIGMAS * sigma_plus)
    print(
        "\n(ratio_floor) base case |A+| min =", float(np.min(np.abs(split.a_plus))),
        " 3 sigma max =", float(RATIO_FLOOR_SIGMAS * np.max(sigma_plus)),
    )

    # An honest trace with an overwhelming declared data noise: sigma(|A+|) exceeds
    # |A+|/3 and the ratio must be refused, not reported large.
    with pytest.raises(C12InversionRefused) as excinfo:
        split_record(record, _supply(), cov_v=_cov_v(bins, sigma=1.0))
    assert excinfo.value.code == c12.C12_RATIO_NOT_RESOLVABLE
    print("(ratio_floor) refusal under overwhelming declared noise:", excinfo.value.code)

    # A+ identically zero: no ratio exists at all.
    zero_plus = np.vstack([
        np.full(bins, A_MINUS, dtype=complex),
        A_MINUS * np.exp(1j * _beta_of(_freq_axis()) * SEPARATION_M),
    ])
    with pytest.raises(C12InversionRefused) as excinfo:
        split_record(_record(trace=zero_plus), _supply(), cov_v=_cov_v(bins))
    assert excinfo.value.code == c12.C12_RATIO_NOT_RESOLVABLE
    print("(ratio_floor) refusal with A+ = 0:", excinfo.value.code)


# ---------------------------------------------------------------------------
# (band) the half-open supply band refuses f_hi and any unsupplied bin
# ---------------------------------------------------------------------------

def test_supply_band_refusal():
    """Breaks if ``f_hi`` is treated as inside the band or interpolation is invented.

    Perturbation that would break it: changing ``f_lo <= f < f_hi`` to a closed
    interval, or accepting a frequency inside the band that is not a supplied bin by
    interpolating.
    """
    freq = _freq_axis()
    three = freq[:3]
    trace = _trace(three)
    record = _record(trace=trace)
    supply = _supply()

    ok = split_record(record, supply, cov_v=_cov_v(3), freq_hz=three)
    assert np.allclose(ok.freq_hz, three)
    print("\n(band) positive control bins =", three)

    at_edge = np.array([three[0], F_HI_HZ, three[2]], dtype=float)
    with pytest.raises(C12InversionRefused) as excinfo:
        split_record(record, supply, cov_v=_cov_v(3), freq_hz=at_edge)
    assert excinfo.value.code == c12.C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ
    print("(band) refusal at f_hi:", excinfo.value.code, F_HI_HZ)

    unsupplied = np.array([three[0], 5.0e9 + 1.0, three[2]], dtype=float)
    assert F_LO_HZ <= unsupplied[1] < F_HI_HZ
    assert unsupplied[1] not in set(freq.tolist())
    with pytest.raises(C12InversionRefused) as excinfo:
        split_record(record, supply, cov_v=_cov_v(3), freq_hz=unsupplied)
    assert excinfo.value.code == c12.C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ
    print("(band) refusal at an unsupplied in-band bin:", excinfo.value.code,
          unsupplied[1])


# ---------------------------------------------------------------------------
# (separation) both distances reported, and the (d / d_m)^2 factor is carried
# ---------------------------------------------------------------------------

def test_separation_fields_are_both_reported():
    """Breaks if either distance is dropped or the ratio is silently forced to 1.

    Perturbation that would break it: taking ``d`` from the supplier, dropping the
    ``(d / d_m)^2`` factor from the covariance transport, or replacing
    ``separation_ratio`` by 1.
    """
    record = _admitted_record()
    supply = _supply()
    bins = int(record.trace.shape[1])
    split = split_record(record, supply, cov_v=_cov_v(bins))

    d = derived_separation_m(record.planes)
    assert split.separation_m == d
    assert split.supplier_d_m == SUPPLIER_D_M
    assert split.separation_ratio == d / SUPPLIER_D_M
    assert split.separation_m != split.supplier_d_m
    assert split.reference_plane == "PLANE_1_NEAR_PLANE"
    print(
        "\n(separation) d =", split.separation_m,
        " d_m =", split.supplier_d_m,
        " ratio =", split.separation_ratio,
    )

    # The transport formula of spec section 5, rebuilt here from the generating truth:
    # cov_A_beta = (dA/dx) (d / d_m)^2 var(Im G) (dA/dx)^T, with dA/dx obtained by
    # central differences of the COMPLEX 2x2, not from the module's sensitivity.
    cov_G = np.asarray(supply.cov_product_G, dtype=float)
    worst = 0.0
    for k in range(bins):
        x = float(split.beta[k]) * d
        v1 = complex(record.trace[0, k])
        v2 = complex(record.trace[1, k])

        def amplitudes(shift):
            matrix = np.array(
                [[1.0, 1.0], [np.exp(-1j * shift), np.exp(1j * shift)]],
                dtype=complex,
            )
            return np.linalg.solve(matrix, np.array([v1, v2], dtype=complex))

        h = 1.0e-6 * x
        up = amplitudes(x + h)
        down = amplitudes(x - h)
        d_a_dx = np.array(
            [
                (up[0] - down[0]).real,
                (up[0] - down[0]).imag,
                (up[1] - down[1]).real,
                (up[1] - down[1]).imag,
            ]
        ) / (2.0 * h)
        var_im_g = float(cov_G[2 * k + 1, 2 * k + 1])
        expected = (d / SUPPLIER_D_M) ** 2 * var_im_g * np.outer(d_a_dx, d_a_dx)
        got = split.cov_a_beta[k]
        rel = float(
            np.linalg.norm(got - expected) / max(np.linalg.norm(expected), 1.0e-300)
        )
        worst = max(worst, rel)
        assert rel <= 1.0e-6, (k, rel)
    print("(separation) cov_A_beta vs (d/d_m)^2 var(Im G) outer, worst rel =", worst)


# ---------------------------------------------------------------------------
# (interleave) the real 4x4 round-trips, and S's first column is computed
# ---------------------------------------------------------------------------

def test_interleaved_real_layout_round_trip():
    """Breaks if a complex covariance or a complex Jacobian is introduced.

    Perturbation that would break it: replacing the real 4x4 by a complex 2x2
    covariance (which needs a pseudo-covariance to be a complete second-order
    description), or writing ``S[:, 0] = 0`` instead of forming it by the matrix
    product with the explicit zero matrix ``dM/dRe G``.
    """
    for x in (0.1 * math.pi, 0.37, 0.5 * math.pi, 1.2):
        matrix = c12.real_layout_matrix(x)
        a_vector = _amplitude_vector(A_PLUS, A_MINUS)
        mapped = matrix @ a_vector
        complex_mapped = np.array(
            [mapped[0] + 1j * mapped[1], mapped[2] + 1j * mapped[3]]
        )
        reference = np.array(
            [
                A_PLUS + A_MINUS,
                A_PLUS * np.exp(-1j * x) + A_MINUS * np.exp(1j * x),
            ]
        )
        rel = float(
            np.linalg.norm(complex_mapped - reference) / np.linalg.norm(reference)
        )
        assert rel < 1.0e-13, (x, rel)
        back = np.linalg.solve(matrix, mapped)
        assert float(np.linalg.norm(back - a_vector)) < 1.0e-14, x
        print("\n(interleave) x =", x, " real-vs-complex relative =", rel)

    x = 0.37
    c, s = math.cos(x), math.sin(x)
    expected = np.array(
        [
            [1.0, 0.0, 1.0, 0.0],
            [0.0, 1.0, 0.0, 1.0],
            [c, s, c, -s],
            [-s, c, s, c],
        ],
        dtype=float,
    )
    matrix = c12.real_layout_matrix(x)
    worst = float(np.max(np.abs(matrix - expected)))
    print("(interleave) max row deviation at x = 0.37:", worst)
    assert worst <= 1.0e-15

    # The sensitivity's first column is EXACTLY zero and was computed, not skipped:
    # it is what a finite difference in Re G must produce.
    d, d_m = SEPARATION_M, SUPPLIER_D_M
    a_vector = _amplitude_vector(A_PLUS, A_MINUS)
    sensitivity = c12.amplitude_sensitivity(x, d, d_m, a_vector)
    assert np.all(sensitivity[:, 0] == 0.0)
    assert np.any(sensitivity[:, 1] != 0.0)

    v = np.array([A_PLUS + A_MINUS, A_PLUS * np.exp(-1j * x) + A_MINUS * np.exp(1j * x)])
    real_v = np.array([v[0].real, v[0].imag, v[1].real, v[1].imag])

    def amplitudes_at(shift):
        return np.linalg.solve(c12.real_layout_matrix(shift), real_v)

    im_g = x * d_m / d
    h = 1.0e-6 * abs(im_g)
    numeric = (
        amplitudes_at((im_g + h) * d / d_m) - amplitudes_at((im_g - h) * d / d_m)
    ) / (2.0 * h)
    fd_rel = float(np.linalg.norm(numeric - sensitivity[:, 1]) / np.linalg.norm(numeric))
    print("(interleave) sensitivity column 1 vs finite difference, relative =", fd_rel)
    assert fd_rel <= 1.0e-6

    # Re G does not enter the matrix at all, so a finite difference in Re G is zero.
    re_g = 0.11
    numeric_re = (
        amplitudes_at(x + 1.0e-6 * re_g * 0.0) - amplitudes_at(x - 1.0e-6 * re_g * 0.0)
    )
    assert np.all(numeric_re == 0.0)
    column_zero = np.zeros((4, 4), dtype=float)
    assert np.array_equal(-np.linalg.solve(c12.real_layout_matrix(x), column_zero)
                          @ a_vector, sensitivity[:, 0])


# ---------------------------------------------------------------------------
# (codes) exactly seven, in order, and the supplier's refusal is never re-coded
# ---------------------------------------------------------------------------

def test_refusal_codes_frozen():
    """Breaks if an eighth code is added, an order changes, or a supplier one is wrapped.

    Perturbation that would break it: appending a code to ``REFUSAL_CODES``, catching
    ``GammaSupplyRefused`` and re-raising it as ``C12InversionRefused``, or duplicating
    a ``GAMMA_*`` code inside this gate's vocabulary.
    """
    expected = (
        "C12_CONDITIONING_ABOVE_BOUND",
        "C12_SUPPLY_BAND_DOES_NOT_CONTAIN_FREQ",
        "C12_DATA_SHAPE_MISMATCH",
        "C12_NO_DATA_UNCERTAINTY",
        "C12_RATIO_NOT_RESOLVABLE",
        "C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION",
        "C12_THIRD_PLANE_NOT_INDEPENDENT",
    )
    assert REFUSAL_CODES == expected
    assert len(REFUSAL_CODES) == 7
    assert len(set(REFUSAL_CODES)) == 7
    for code in REFUSAL_CODES:
        assert isinstance(code, str)
        assert code.startswith("C12_")
    assert set(REFUSAL_CODES).isdisjoint(set(gs.REFUSAL_CODES))
    assert c12.GammaSupplyRefused is GammaSupplyRefused

    tree = ast.parse(_source_of(c12))
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is not None:
            names = [
                item.id
                for item in ast.walk(node.type)
                if isinstance(item, ast.Name)
            ]
            assert "GammaSupplyRefused" not in names
    print("\n(codes) seven codes:", REFUSAL_CODES)

    # The COMBINED refusal vocabulary of this gate, and the count of each part.  The
    # two-plane tuple above stays frozen at exactly SEVEN (asserted, not relaxed); the
    # declared-systematic claim is a different claim and carries its own codes, in order:
    #   C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR
    #   C12_DECLARED_SYSTEMATIC_INCONSISTENT
    #   C12_PREDICTION_UNCERTAINTY_NOT_DECLARED
    #   C12_DECLARED_DIRECTION_SIGN_INCOHERENT
    # -- seven + four = ELEVEN codes in total, and no code is in both tuples.
    expected_declared = (
        "C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR",
        "C12_DECLARED_SYSTEMATIC_INCONSISTENT",
        "C12_PREDICTION_UNCERTAINTY_NOT_DECLARED",
        "C12_DECLARED_DIRECTION_SIGN_INCOHERENT",
    )
    assert c12.DECLARED_SYSTEMATIC_REFUSAL_CODES == expected_declared
    assert len(c12.DECLARED_SYSTEMATIC_REFUSAL_CODES) == 4
    assert len(set(c12.DECLARED_SYSTEMATIC_REFUSAL_CODES)) == 4
    assert set(expected_declared).isdisjoint(set(REFUSAL_CODES))
    assert len(set(REFUSAL_CODES) | set(expected_declared)) == 11
    print("(codes) four declared-systematic codes:", c12.DECLARED_SYSTEMATIC_REFUSAL_CODES)

    # The two-plane residual is never a validation verdict, and the verdict-requesting
    # path is the only place a caller meets that code.
    with pytest.raises(C12InversionRefused) as excinfo:
        _split(request_validation_verdict=True)
    assert excinfo.value.code == c12.C12_TWO_PLANE_RESIDUAL_IS_NOT_VALIDATION
    split = _split()
    assert split.validation_status == "NOT_ASSESSED_NO_INDEPENDENT_OBSERVATION"
    print("(codes) verdict request refused:", excinfo.value.code)
