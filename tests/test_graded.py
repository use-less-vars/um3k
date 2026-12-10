"""The graded S11 record: one estimator, one complex number, two published numbers.

The record must recover a known load reflection end to end, must publish a
magnitude that no re-de-embedding can manufacture, must echo the beta it was
given (and show when that beta is wrong), and must survive a round trip through
JSON.  The last test pins the validation that keeps a meaningless record from
being built at all.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from emfit.graded import GRADED_ESTIMATOR_ID, build_graded_record

# ---------------------------------------------------------------------------
# The tone geometry of tests/test_ports.py, restated here (not imported): a
# 0.4 mm cell, nine flux stations every third cell 10.4 to 20.0 mm, a load plane
# at 22.0 mm, the phase constant the station fit finds on that tone, and the 300
# ohm reactance of the cut.  Redefined locally so this file stands alone.
# ---------------------------------------------------------------------------
TONE_CELL = 0.4e-3
TONE_BETA = 230.33285017781705
TONE_Z0 = 48.685768
TONE_X_CUT = 300.0
X_MID = 15.2e-3
X_LOAD = 22.0e-3


def _tone_x() -> np.ndarray:
    """The nine station positions [m]: every third 0.4 mm cell, 10.4 to 20.0 mm."""
    return TONE_CELL * np.arange(26, 51, 3)


def _cut_reflection() -> complex:
    """Reflection the 300 ohm cut leaves on the load plane, ``Ze / (Ze + 2 Z0)``."""
    z_e = 1.0 / (1.0 / TONE_Z0 + 1j / TONE_X_CUT)
    return z_e / (z_e + 2.0 * TONE_Z0)


def _synthetic(beta: float = TONE_BETA):
    """Station positions, phasors, and the load reflection they were built from.

    ``v(x) = A exp(-j beta (x - x_c)) + B exp(+j beta (x - x_c))`` with
    ``B / A = Gamma_L exp(-2j beta (x_L - x_c))`` -- the standing wave the cut
    leaves on stations that sit between the port and the load.
    """
    gamma_load = _cut_reflection()
    x = _tone_x()
    u = x - X_MID
    gamma_mid = gamma_load * np.exp(-2j * beta * (X_LOAD - X_MID))
    v = np.exp(-1j * beta * u) + gamma_mid * np.exp(1j * beta * u)
    return x, v, gamma_load


def _finite_leaves(node):
    """Yield every numeric leaf of a JSON-shaped object, however deeply nested."""
    if isinstance(node, dict):
        for value in node.values():
            yield from _finite_leaves(value)
    elif isinstance(node, (list, tuple)):
        for value in node:
            yield from _finite_leaves(value)
    elif isinstance(node, bool):
        return
    elif isinstance(node, complex):
        yield from (node.real, node.imag)
    elif isinstance(node, (int, float)):
        yield node


def test_record_recovers_the_load_reflection_end_to_end():
    """Nine synthetic stations graded at the load plane give back that reflection.

    ``magnitude`` and ``phase_deg`` must be the modulus and the argument of the
    load reflection to relative 1e-10 -- and they must be *the same expression*
    as the fields of ``gamma_graded``, which is asserted by exact equality.
    """
    z, v, gamma_load = _synthetic()
    record = build_graded_record(
        z, v, beta=TONE_BETA, x_from=X_MID, x_to=X_LOAD)

    assert record["estimator"] == GRADED_ESTIMATOR_ID
    assert record["fit_plane_m"] == X_MID
    assert record["graded_plane_m"] == X_LOAD
    assert record["fit"]["n_wave"] == 2
    assert record["fit"]["n_stations"] == 9
    assert record["fit"]["residual"] < 1e-12

    truth_abs = abs(gamma_load)
    truth_deg = math.degrees(math.atan2(gamma_load.imag, gamma_load.real))
    assert abs(record["magnitude"] - truth_abs) <= 1e-10 * truth_abs
    assert abs(record["phase_deg"] - truth_deg) <= 1e-10 * abs(truth_deg)

    # the graded complex number is the load reflection itself, not a neighbour
    graded = complex(record["gamma_graded"]["re"], record["gamma_graded"]["im"])
    assert abs(graded - gamma_load) <= 1e-10 * truth_abs

    # and the published pair is an alias of that complex number's fields
    assert record["magnitude"] == record["gamma_graded"]["abs"]
    assert record["phase_deg"] == record["gamma_graded"]["arg_deg"]
    assert record["gamma_graded"]["abs"] == float(abs(graded))
    assert record["magnitude"] == math.hypot(
        record["gamma_graded"]["re"], record["gamma_graded"]["im"])


def test_grading_plane_rotates_the_phase_and_cannot_touch_the_magnitude():
    """Two graded planes: identical magnitude, phase differing by ``2 beta d``.

    The plane shift is a pure rotation, so no choice of graded plane can
    manufacture a magnitude -- and a phase difference that is not exactly the
    rotation would mean the transformation was doing something else.
    """
    z, v, _ = _synthetic()
    plane1, plane2 = X_LOAD, X_LOAD + 7.3e-3
    first = build_graded_record(
        z, v, beta=TONE_BETA, x_from=X_MID, x_to=plane1)
    second = build_graded_record(
        z, v, beta=TONE_BETA, x_from=X_MID, x_to=plane2)

    assert abs(second["magnitude"] - first["magnitude"]) <= 1e-15 * first["magnitude"]
    rotation_deg = math.degrees(2.0 * TONE_BETA * (plane2 - plane1))
    difference = second["phase_deg"] - first["phase_deg"]
    wrapped = (difference - rotation_deg + 180.0) % 360.0 - 180.0
    assert abs(wrapped) <= 1e-9


def test_beta_is_echoed_and_a_wrong_beta_cannot_hide():
    """``beta`` comes back exactly as it went in, and a wrong one is visible.

    A fixed-beta fit says nothing about the phase constant it was given, so the
    record must at least state it, and the residual must leave round-off when
    the supplied beta is not the one the data carries: that is what makes a
    wrong beta detectable from the record alone.
    """
    z, v, _ = _synthetic()
    provenance = "station fit on the 4.9 GHz tone, 9 stations"
    record = build_graded_record(
        z, v, beta=TONE_BETA, x_from=X_MID, x_to=X_LOAD,
        beta_provenance=provenance)

    assert record["beta_used_rad_per_m"] == TONE_BETA
    assert record["estimator"] == GRADED_ESTIMATOR_ID
    assert record["beta_provenance"] == provenance
    assert record["fit"]["residual"] < 1e-12

    wrong_beta = 1.0456 * TONE_BETA
    wrong = build_graded_record(
        z, v, beta=wrong_beta, x_from=X_MID, x_to=X_LOAD)

    assert wrong["beta_used_rad_per_m"] == wrong_beta
    assert wrong["fit"]["residual"] > 1e-6        # round-off is left behind
    assert wrong["fit"]["residual"] > 1.0e3 * record["fit"]["residual"] + 1e-6
    assert abs(wrong["magnitude"] / record["magnitude"] - 1.0) > 1e-3
    # the default provenance is present and None, never a missing key
    assert "beta_provenance" in wrong and wrong["beta_provenance"] is None


def test_record_is_json_serialisable_and_every_number_is_finite():
    """``json.dumps`` succeeds, reloads to the same values, and nothing is NaN."""
    z, v, _ = _synthetic()
    record = build_graded_record(
        z, v, beta=TONE_BETA, x_from=X_MID, x_to=X_LOAD,
        beta_provenance={"source": "station fit", "n_stations": 9})

    text = json.dumps(record)
    reloaded = json.loads(text)
    assert reloaded == record
    assert reloaded["magnitude"] == record["magnitude"]
    assert reloaded["phase_deg"] == record["phase_deg"]
    assert reloaded["gamma_graded"] == record["gamma_graded"]

    leaves = list(_finite_leaves(record))
    assert len(leaves) >= 20
    assert all(math.isfinite(value) for value in leaves)
    assert all(isinstance(record[key], float)
               for key in ("beta_used_rad_per_m", "fit_plane_m",
                           "graded_plane_m", "magnitude", "phase_deg"))
    # the diagnostics bag starts empty: alternatives are added there, never here
    assert record["diagnostics"] == {}


def test_validation_refuses_a_record_that_could_not_mean_anything():
    """Bad beta, four stations, or a NaN phasor: no record, and a clear error."""
    z, v, _ = _synthetic()
    for bad_beta in (0.0, -1.0, float("nan")):
        with pytest.raises(ValueError, match="beta"):
            build_graded_record(
                z, v, beta=bad_beta, x_from=X_MID, x_to=X_LOAD)

    with pytest.raises(ValueError, match="stations"):
        build_graded_record(
            z[:4], v[:4], beta=TONE_BETA, x_from=X_MID, x_to=X_LOAD)

    bad_v = v.copy()
    bad_v[3] = complex(float("nan"), 0.0)
    with pytest.raises(ValueError, match="finite"):
        build_graded_record(
            z, bad_v, beta=TONE_BETA, x_from=X_MID, x_to=X_LOAD)
