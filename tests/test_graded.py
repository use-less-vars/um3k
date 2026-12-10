"""The graded S11 record: one estimator, one complex number, two published numbers.

The record must recover a known load reflection end to end, must publish a
magnitude that no re-de-embedding can manufacture, must echo the beta it was
given (and show when that beta is wrong), and must survive a round trip through
JSON.  The last test pins the validation that keeps a meaningless record from
being built at all.

The ``s11_graded`` block is pinned the same way: it states that it is the
graded (freeze-dependent) number and not the diagnostic one beside it, it
cites the artefact its beta was read from, it holds the graded record
unchanged, and it takes that beta from the artefact and from nowhere else --
so a wrong freeze moves the numbers that depend on it and nothing else.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from emfit.frozen_beta import (
    DEFAULT_FROZEN_BETA_PATH,
    FrozenBetaError,
    build_frozen_beta_payload,
    load_frozen_beta,
    write_frozen_beta,
)
from emfit.graded import (
    GRADED_ESTIMATOR_ID,
    S11_GRADED_ROLE,
    build_graded_record,
    build_s11_graded_block,
)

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


# ---------------------------------------------------------------------------
# The ``s11_graded`` block: the graded record, its role statement, and the one
# artefact its beta may come from.  Every artefact below is written under
# ``tmp_path``; ``docs/prereg/frozen_beta_engine.json`` is never created,
# written or read for its numbers.
# ---------------------------------------------------------------------------
def _frozen_artefact(tmp_path, beta: float = TONE_BETA,
                     name: str = "frozen_beta_engine.json"):
    """Write a stand-in freeze under ``tmp_path`` and load it back.

    The geometry carries the two lever points the block reads its planes off
    (station centroid and load plane) plus the shape keys the freeze records,
    so the artefact is self-consistent while living entirely under ``tmp_path``.

    The key set is exactly the frozen geometry contract
    (:data:`emfit.frozen_beta.REQUIRED_GEOMETRY_KEYS`) -- no ``load_free`` and no
    ``steps``: the load state stays out of the fingerprint, and the artefact's
    spelling of the step count is ``n_steps``.
    """
    geometry = {
        "h_m": 1.6e-3,
        "w_m": 3.2e-3,
        "eps_r": 4.4,
        "cell_m": TONE_CELL,
        "n_steps": 2400,
        "station_window_m": [10.4e-3, 20.0e-3],
        "n_stations": 9,
        "x_centroid_m": X_MID,
        "x_load_m": X_LOAD,
        "load_column": 55,
        "f0_hz": 4.9e9,
    }
    path = tmp_path / name
    write_frozen_beta(
        path,
        beta_engine_rad_per_m=beta,
        U_beta_P_rad_per_m=0.512345,
        provenance={
            "beta_engine": "P1 free two-wave fit (stand-in)",
            "U_beta_P": "MAX(sigma_beta P1, 0.5 |beta(P1) - beta(P3)|)",
        },
        geometry=geometry,
    )
    return load_frozen_beta(path), geometry


def _block(tmp_path, beta: float = TONE_BETA,
           name: str = "frozen_beta_engine.json", **kwargs):
    """``build_s11_graded_block`` on the tone data and a ``tmp_path`` freeze."""
    frozen, geometry = _frozen_artefact(tmp_path, beta=beta, name=name)
    z, v, _ = _synthetic()
    block = build_s11_graded_block(
        z, v, frozen=frozen,
        x_from=geometry["x_centroid_m"], x_to=geometry["x_load_m"], **kwargs)
    return block, frozen, geometry, (z, v)


def test_s11_graded_block_states_its_role_and_the_artefact_it_read(tmp_path):
    """The block says it is the graded number and cites the freeze it used.

    ``role`` must be :data:`S11_GRADED_ROLE` and must not claim the diagnostic
    wording of the single-wave block beside it; the path, fingerprint and
    geometry must be the artefact's own; and the frozen record must keep the
    eleven keys :func:`build_graded_record` publishes, no more and no fewer.
    """
    block, frozen, geometry, _ = _block(
        tmp_path, provenance_extra={"fit_plane": "x_centroid_m",
                                    "graded_plane": "x_load_m"})

    assert block["role"] == S11_GRADED_ROLE
    assert "DIAGNOSTIC" not in block["role"]
    assert set(block) == {"role", "path", "geometry_fingerprint", "geometry",
                          "beta_provenance", "record"}

    assert block["path"] == str(frozen.path)
    assert Path(block["path"]).parent == tmp_path
    assert block["geometry_fingerprint"] == frozen.geometry_fingerprint
    assert block["geometry"] == geometry

    provenance = block["beta_provenance"]
    assert provenance["artefact_path"] == str(frozen.path)
    assert provenance["geometry_fingerprint"] == frozen.geometry_fingerprint
    assert provenance["U_beta_P_rad_per_m"] == frozen.U_beta_P_rad_per_m
    assert provenance["artefact_provenance"] == frozen.provenance
    assert "frozen beta artefact" in provenance["source"]
    # the caller's own labels are merged in and cannot reach the fit
    assert provenance["fit_plane"] == "x_centroid_m"
    assert provenance["graded_plane"] == "x_load_m"

    record = block["record"]
    assert set(record) == {
        "estimator", "beta_used_rad_per_m", "beta_provenance", "fit_plane_m",
        "graded_plane_m", "gamma_fit_plane", "gamma_graded", "magnitude",
        "phase_deg", "fit", "diagnostics"}
    assert record["estimator"] == GRADED_ESTIMATOR_ID
    assert record["beta_used_rad_per_m"] == TONE_BETA
    assert record["beta_provenance"] == provenance


def test_the_block_holds_the_graded_record_of_the_frozen_beta(tmp_path):
    """The wrapped record is the unwrapped one, number for number.

    Nothing is recomputed on the way into the block: the record equals a
    direct :func:`build_graded_record` call at the artefact's beta and the
    artefact's planes, survives a JSON round trip, and still recovers the load
    reflection it was synthesised from.
    """
    block, frozen, geometry, (z, v) = _block(tmp_path)
    direct = build_graded_record(
        z, v, beta=frozen.beta_engine_rad_per_m,
        x_from=geometry["x_centroid_m"], x_to=geometry["x_load_m"],
        beta_provenance=block["beta_provenance"])

    assert block["record"] == direct
    assert json.loads(json.dumps(block)) == block

    record = block["record"]
    assert record["beta_used_rad_per_m"] == frozen.beta_engine_rad_per_m
    assert record["fit_plane_m"] == geometry["x_centroid_m"]
    assert record["graded_plane_m"] == geometry["x_load_m"]

    _, _, gamma_load = _synthetic()
    truth_abs = abs(gamma_load)
    assert abs(record["magnitude"] - truth_abs) <= 1e-10 * truth_abs


def test_a_different_frozen_beta_moves_only_what_depends_on_it(tmp_path):
    """A wrong freeze changes the numbers it multiplies and nothing else.

    Both blocks are fitted to the same stations on the same two planes, so the
    estimator, the planes and the fit structure must agree exactly; only
    ``beta_used_rad_per_m``, the graded complex number and the pair read out of
    it may move -- and the beta reported is the artefact's, never the data's.
    """
    wrong_beta = 1.0456 * TONE_BETA
    good = _block(tmp_path, name="good.json")[0]["record"]
    wrong = _block(tmp_path, beta=wrong_beta, name="wrong.json")[0]["record"]

    assert good["estimator"] == wrong["estimator"] == GRADED_ESTIMATOR_ID
    assert good["fit_plane_m"] == wrong["fit_plane_m"]
    assert good["graded_plane_m"] == wrong["graded_plane_m"]
    for key in ("n_wave", "n_stations", "span_m"):
        assert good["fit"][key] == wrong["fit"][key]

    assert good["beta_used_rad_per_m"] == TONE_BETA
    assert wrong["beta_used_rad_per_m"] == wrong_beta
    assert wrong["beta_used_rad_per_m"] != good["beta_used_rad_per_m"]
    assert wrong["gamma_graded"] != good["gamma_graded"]
    assert wrong["magnitude"] != good["magnitude"]
    assert wrong["phase_deg"] != good["phase_deg"]
    assert abs(wrong["magnitude"] / good["magnitude"] - 1.0) > 1e-3
    assert wrong["fit"]["residual"] > good["fit"]["residual"]


def test_the_block_reads_only_the_artefact_it_was_given(tmp_path):
    """Nothing is read from or written to the repository's pre-registration.

    ``docs/prereg/frozen_beta_engine.json`` is the freeze the published run
    uses; a block built from a ``tmp_path`` artefact must neither create it nor
    touch it, and must cite the artefact it was actually handed.
    """
    default_existed = DEFAULT_FROZEN_BETA_PATH.exists()
    before = (DEFAULT_FROZEN_BETA_PATH.stat()
              if default_existed else None)

    block, frozen, _, _ = _block(tmp_path)

    after = (DEFAULT_FROZEN_BETA_PATH.stat()
             if DEFAULT_FROZEN_BETA_PATH.exists() else None)
    assert (before is None) == (after is None)
    if before is not None:
        assert (after.st_mtime_ns, after.st_size) == (
            before.st_mtime_ns, before.st_size)

    assert Path(block["path"]) != DEFAULT_FROZEN_BETA_PATH
    assert block["path"] == str(frozen.path)
    assert block["geometry_fingerprint"] != ""


# ---------------------------------------------------------------------------
# The geometry contract fails closed at WRITE time, not only at load: a writer
# cannot produce an artefact that every reader would refuse.  The eleven-key
# contract and its refusal messages live in ``emfit/frozen_beta.py``; pinned
# here because the ``s11_graded`` block's freeze is written from this geometry.
# ---------------------------------------------------------------------------
def test_a_payload_refuses_a_geometry_outside_the_contract(tmp_path):
    """A missing required key and a load-state key are both refused at build time.

    Without this, ``write_frozen_beta`` would happily write a geometry that
    :func:`load_frozen_beta` then refuses -- an artefact that exists but can
    never be read, which is exactly the "freeze in name only" this module
    refuses everywhere else.  Each failure names the offending key.
    """
    geometry = dict(_frozen_artefact(tmp_path)[1])

    missing = dict(geometry)
    del missing["n_steps"]
    with pytest.raises(FrozenBetaError) as excinfo:
        build_frozen_beta_payload(
            beta_engine_rad_per_m=TONE_BETA, U_beta_P_rad_per_m=0.512345,
            provenance={"beta_engine": "stand-in", "U_beta_P": "stand-in"},
            geometry=missing)
    message = str(excinfo.value)
    assert "n_steps" in message, "the missing required key must be named"
    assert "missing" in message

    loaded = dict(geometry, load_free=True)      # the load state is NOT geometry
    with pytest.raises(FrozenBetaError) as excinfo:
        build_frozen_beta_payload(
            beta_engine_rad_per_m=TONE_BETA, U_beta_P_rad_per_m=0.512345,
            provenance={"beta_engine": "stand-in", "U_beta_P": "stand-in"},
            geometry=loaded)
    message = str(excinfo.value)
    assert "load_free" in message, "the offending load-state key must be named"
    assert "unexpected" in message

    # ... and the write path refuses too, before it creates anything on disk.
    target = tmp_path / "never_written.json"
    with pytest.raises(FrozenBetaError, match="n_steps"):
        write_frozen_beta(
            target, beta_engine_rad_per_m=TONE_BETA, U_beta_P_rad_per_m=0.512345,
            provenance={"beta_engine": "stand-in", "U_beta_P": "stand-in"},
            geometry=missing)
    assert not target.exists(), "a refused geometry must never reach the disk"

