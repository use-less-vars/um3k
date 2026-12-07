"""Gate C12 software tests: the DECLARED MEAN of the error map, ``E[e(u)] = q_b s^2``.

The declared law of the shared scalar is ``u = s z`` with ``z ~ N(0, 1)``, so
``E[u^2] = s^2`` and ``E[u^3] = s^3 E[z^3] = 0`` EXACTLY.  For the cubic expansion
``e(u) = q_a u + q_b u^2 + q_c u^3`` the mean is therefore

    E[e(u)] = q_b s^2

and the cubic coefficient ``q_c`` contributes nothing to it.  ``3 * q_c * s^4`` is the
weight the Gaussian FOURTH moment (``E[z^4] = 3``) puts on ``q_c``; it belongs to a
quartic moment, never to this mean.  ``experiments/c12_phase_centred_probe.py`` computes
the mean through ``predicted_mean()``, and the probe calls that helper.

Four arms, ordered by what they bite:

    Arm 1  the shipped helper on a NONZERO ``q_c``: the value is ``q_b s^2`` to machine
           precision.  ``q_c`` is chosen large enough that a reinstated cubic term would
           move the result by many orders of magnitude, so this arm cannot pass by the
           coefficient happening to be zero.
    Arm 2  ``q_c`` independence over four magnitudes of ``q_c`` (zero included as the
           control): bit-identical results, which is what "the cubic mean vanishes" means
           numerically.
    Arm 3  the real fixture, read from the governed record ``centred.json`` (read-only, not
           regenerated): every bin's own ``q_b``/``q_c`` put through the shipped helper
           reproduces the record's ``m_pred_b_only`` BIT-FOR-BIT, and the fixture's ``q_c``
           is measured to be nonzero in every bin, so the arm is not vacuous on real data.
           The discarded ``3 q_c s^4`` is quantified there at the fixture's own scale.
    Arm 4  the structural arm: in the shipped source the ``m_pred`` assignment is a bare
           call to the helper -- no additive term can be re-attached at the call site --
           the helper receives ``q_c`` as an argument, and its return expression mentions
           only ``q_b`` and ``s``.  Arms 1-3 pin the helper's value, arm 4 pins the one
           place that value is used, so together they cover the path the probe runs.

Only arithmetic is asserted here: this file gates the MEAN TERM of the declared model, and
says nothing about whether that model is calibrated.  The gate stays OPEN.
"""

import ast
import json
import pathlib
import sys

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from experiments import c12_phase_centred_probe as probe  # noqa: E402

#: The governed record this file reads (read-only; the probe writes it, this file never does).
CENTRED_JSON = _ROOT / "artifacts" / "c12_phase_probe" / "centred.json"

#: The run whose rows are pinned; 4000 draws is the run the design record quotes.
RUN_KEY = "4000"

#: A cubic coefficient far from zero, so a reinstated ``3 q_c s^4`` cannot hide under a
#: rounding: at ``s = 0.37`` it would shift the mean by ``3 * 7.0 * 0.37^4 = 0.398``.
SYNTHETIC_QC = -7.0
SYNTHETIC_QB = 2.5
SYNTHETIC_S = 0.37


def test_mean_on_a_nonzero_cubic_coefficient_is_qb_s2_to_machine_precision():
    """Arm 1: the shipped expression returns ``q_b s^2`` exactly, with ``q_c != 0``."""
    assert SYNTHETIC_QC != 0.0  # the arm's premise, asserted rather than assumed
    got = probe.predicted_mean(SYNTHETIC_QB, SYNTHETIC_QC, SYNTHETIC_S)
    want = SYNTHETIC_QB * SYNTHETIC_S ** 2
    assert got - want == 0.0  # bit-for-bit: not a tolerance, an identity
    # The term the correction removed, at this arm's own scale: it is NOT negligible here,
    # so "the arm would have caught it" is a measured statement and not a hope.
    reinstated = SYNTHETIC_QB * SYNTHETIC_S ** 2 + 3.0 * SYNTHETIC_QC * SYNTHETIC_S ** 4
    assert abs(reinstated - want) > 0.1


@pytest.mark.parametrize("qc", [0.0, -7.0, 1.0e-30, 3.75e5])
def test_mean_is_independent_of_the_cubic_coefficient(qc):
    """Arm 2: four magnitudes of ``q_c`` -- including zero as the control -- agree exactly."""
    control = probe.predicted_mean(SYNTHETIC_QB, 0.0, SYNTHETIC_S)
    assert control == SYNTHETIC_QB * SYNTHETIC_S ** 2
    assert probe.predicted_mean(SYNTHETIC_QB, qc, SYNTHETIC_S) == control


def test_mean_reproduces_the_recorded_fixture_prediction_bit_for_bit():
    """Arm 3: the real fixture's own coefficients through the shipped helper."""
    blob = json.loads(CENTRED_JSON.read_text())
    s = float(blob["s_curv"])
    rows = blob["runs"][RUN_KEY]["rows"]
    assert rows, "the governed record carries no rows for this run"
    # The premise the whole correction turns on, measured on the fixture rather than assumed:
    # the cubic coefficient is nonzero in EVERY bin, so no bin can pass this arm vacuously.
    assert all(r["qc"] != 0.0 for r in rows)
    for r in rows:
        assert probe.predicted_mean(r["qb"], r["qc"], s) == r["m_pred_b_only"]
    # Teeth: the term the correction removed is ~9e-05 of the mean at the fixture's own
    # scale, i.e. ~4e11 times the double-precision epsilon, so bit-equality above is a test.
    discarded = sorted(abs(3.0 * r["qc"] * s ** 4) for r in rows)[len(rows) // 2]
    mean_mag = sorted(abs(r["m"]) for r in rows)[len(rows) // 2]
    assert discarded / mean_mag > 1.0e-6


def _module_tree() -> ast.Module:
    return ast.parse(pathlib.Path(probe.__file__).read_text())


def test_call_site_hands_the_cubic_coefficient_to_the_helper():
    """Arm 4a: ``m_pred`` is a bare call to the helper, so no term can be added at the site."""
    values = [node.value for node in ast.walk(_module_tree())
              if isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "m_pred"]
    assert len(values) == 1, "exactly one m_pred assignment is expected in the probe"
    value = values[0]
    assert isinstance(value, ast.Call), f"m_pred is not a plain call: {ast.dump(value)}"
    assert isinstance(value.func, ast.Name) and value.func.id == "predicted_mean"
    assert not value.keywords
    assert [a.id for a in value.args if isinstance(a, ast.Name)] == ["qb", "qc", "s_curv"]


def test_helper_return_never_names_the_cubic_coefficient():
    """Arm 4b: the helper's return expression is ``qb``/``s`` only, whatever its arguments."""
    tree = _module_tree()
    funcs = [node for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name == "predicted_mean"]
    assert len(funcs) == 1
    returns = [node for node in ast.walk(funcs[0]) if isinstance(node, ast.Return)]
    assert len(returns) == 1
    assert {n.id for n in ast.walk(returns[0].value) if isinstance(n, ast.Name)} == {"qb", "s"}
