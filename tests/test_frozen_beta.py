"""The frozen beta artefact: refused when absent, refused when it is not the freeze.

A pre-registration fixes exactly one phase constant, ``beta_engine``, and its
uncertainty ``U_beta_P``, before any loaded result exists, and forbids refitting beta
per loaded check.  ``docs/prereg/frozen_beta_engine.json`` is where that freeze lives.
The tests below pin the honesty of the enforcement rather than the arithmetic: the
absent artefact refuses the run and is not created, a flag that is not the boolean
``True`` is not a freeze, a zero or unstated uncertainty is not an uncertainty, a
geometry that is not the geometry of the freeze is refused with both digests named,
the digest is deterministic across insertion order and numpy scalars, and loading
never rewrites the artefact.  No network, no shared state: every file is under
``tmp_path``, and the one assertion about the real artefact's path is skipped rather
than faked if that file ever exists.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from emfit.frozen_beta import (
    DEFAULT_FROZEN_BETA_PATH,
    FROZEN_BETA_SCHEMA,
    REQUIRED_GEOMETRY_KEYS,
    RUN_INPUT_TO_GEOMETRY_KEYS,
    FrozenBetaError,
    MissingFrozenBetaError,
    build_frozen_beta_payload,
    geometry_fingerprint,
    geometry_from_run_inputs,
    load_frozen_beta,
    write_frozen_beta,
)

# ---------------------------------------------------------------------------
# Stand-in numbers.  ``TONE_BETA`` is the phase constant tests/test_graded.py and
# tests/test_ports.py find on the 3.2 mm microstrip tone (230.33285017781705 rad/m,
# the 4.9 GHz station fit).  ``U_BETA`` is a stand-in for what the P1 fit and the P3
# step-count twin would measure: it is NOT a claim from this pre-registration, and
# nothing here depends on its size beyond "finite and positive".
# ---------------------------------------------------------------------------
TONE_BETA = 230.33285017781705
U_BETA = 0.512345

#: A geometry mapping of exactly the DECLARED contract shape
#: (:data:`REQUIRED_GEOMETRY_KEYS`): every required key and nothing else, so loading
#: this geometry is the accepted case the refusal tests are contrasted against.  Floats,
#: ints and a 2-element list, so the canonicalisation is exercised by every round trip.
#: The two lever points are the pre-registration's own doubles
#: (``tools/host/microstrip_load_prereg_numbers.py:524-529``): the station centroid
#: ``X_C = sum(STATION_X) / len(STATION_X)`` = 0.0152 m, and the load column
#: ``X_LOAD = LOAD_COLUMNS[0] * CELL`` = ``55 * (1.6e-3 / 4)`` m.  ``X_LOAD`` is
#: written as that product and not as ``22.0e-3`` because the product is one ulp above
#: the rounded literal (0.022000000000000002), and that ulp is part of the lever.
#: ``f0_hz`` is the tone's nominal frequency; like ``U_BETA`` it is a stand-in, since
#: nothing here depends on it beyond "a frequency is recorded".
GEOMETRY = {
    "h_m": 1.6e-3,
    "w_m": 3.2e-3,
    "eps_r": 4.4,
    "cell_m": 0.4e-3,
    "n_steps": 2400,
    "station_window_m": [10.4e-3, 20.0e-3],
    "n_stations": 9,
    "x_centroid_m": 0.0152,
    "x_load_m": 55 * (1.6e-3 / 4),
    "load_column": 55,
    "f0_hz": 4.9e9,
}

PROVENANCE = {
    "beta_engine": "P1 free two-wave fit, load-free geometry, 2400 steps",
    "U_beta_P": "MAX(sigma_beta P1, 0.5 * |beta(P1) - beta(P3)|)",
}

#: Sentinel for "drop this key" in :func:`_with`.
_DROP = object()


def _kwargs(**overrides) -> dict:
    """A complete, valid set of payload keywords, with ``overrides`` applied."""
    kwargs = dict(
        beta_engine_rad_per_m=TONE_BETA,
        U_beta_P_rad_per_m=U_BETA,
        sigma_beta_rad_per_m=0.4,
        beta_P1_rad_per_m=TONE_BETA,
        beta_P3_rad_per_m=TONE_BETA + 0.2,
        F_P=0.0038,
        U_phase_repeat_deg=1.0,
        provenance=dict(PROVENANCE),
        geometry=dict(GEOMETRY),
    )
    kwargs.update(overrides)
    return kwargs


def _with(payload, **changes) -> dict:
    """A copy of ``payload`` with ``changes`` applied (``None``/``_DROP`` drops a key)."""
    edited = dict(payload)
    for key, value in changes.items():
        if value is _DROP:
            edited.pop(key, None)
        else:
            edited[key] = value
    return edited


def _artefact(directory, mutate=None):
    """Write a valid artefact into ``directory``, optionally mutated after building."""
    payload = build_frozen_beta_payload(**_kwargs())
    if mutate is not None:
        payload = mutate(payload)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "frozen_beta_engine.json"
    target.write_text(json.dumps(payload), encoding="utf-8")
    return target


# ---------------------------------------------------------------------------
# 1. The refusal: no artefact, no run.
# ---------------------------------------------------------------------------
def test_absent_artefact_refuses_the_loaded_run_and_creates_nothing(tmp_path):
    """A missing freeze raises ``MissingFrozenBetaError`` naming the path.

    The artefact is produced only after the P1/P2/P3 controls have run, so it is not
    this loader's business to make one: no fallback beta is offered, and the file must
    still be absent afterwards.
    """
    target = tmp_path / "not_yet_frozen.json"
    assert not target.exists()

    with pytest.raises(MissingFrozenBetaError) as excinfo:
        load_frozen_beta(target)

    message = str(excinfo.value)
    assert str(target) in message, "the refusal must name the path it looked at"
    assert "refused" in message, "the refusal must say the run is refused"
    assert "P1/P2/P3" in message, "the refusal must say when the artefact exists"
    assert not target.exists(), "the loader must not create the artefact"


def test_the_real_artefact_path_points_at_docs_prereg_and_is_unfrozen_today():
    """``DEFAULT_FROZEN_BETA_PATH`` is ``docs/prereg`` and, today, does not exist.

    No loaded run has been made under this pre-registration, so the freeze cannot
    have been taken.  If the file IS there, this assertion does not apply and the
    test skips rather than pretending otherwise.
    """
    assert DEFAULT_FROZEN_BETA_PATH.name == "frozen_beta_engine.json"
    assert DEFAULT_FROZEN_BETA_PATH.parent.name == "prereg"
    assert DEFAULT_FROZEN_BETA_PATH.parent.parent.name == "docs"
    assert DEFAULT_FROZEN_BETA_PATH.is_absolute()

    if DEFAULT_FROZEN_BETA_PATH.exists():
        pytest.skip(
            f"{DEFAULT_FROZEN_BETA_PATH} exists: the P1/P2/P3 controls have run under "
            f"this pre-registration, so 'not yet frozen' is no longer true")

    with pytest.raises(MissingFrozenBetaError):
        load_frozen_beta()


# ---------------------------------------------------------------------------
# 2. The happy path: write once, read back, every field unchanged.
# ---------------------------------------------------------------------------
def test_write_then_load_round_trips_every_field(tmp_path):
    """The payload written is the payload read: no field is rounded or replaced."""
    target = tmp_path / "nested" / "docs" / "frozen_beta_engine.json"
    payload = write_frozen_beta(target, **_kwargs())

    assert target.exists(), "write_frozen_beta creates missing parent directories"
    text = target.read_text(encoding="utf-8")
    assert text.endswith("\n"), "the artefact ends with a newline"
    assert text == json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    frozen = load_frozen_beta(target)
    assert frozen.beta_engine_rad_per_m == TONE_BETA
    assert frozen.U_beta_P_rad_per_m == U_BETA
    assert frozen.sigma_beta_rad_per_m == 0.4
    assert frozen.beta_P1_rad_per_m == TONE_BETA
    assert frozen.beta_P3_rad_per_m == TONE_BETA + 0.2
    assert frozen.F_P == 0.0038
    assert frozen.U_phase_repeat_deg == 1.0
    assert frozen.provenance == PROVENANCE
    assert frozen.geometry_fingerprint == geometry_fingerprint(GEOMETRY)
    assert frozen.path == str(target)
    assert frozen.raw == payload == json.loads(text)
    assert frozen.raw["schema"] == FROZEN_BETA_SCHEMA
    assert frozen.raw["frozen"] is True

    # The stored geometry is the plain numbers, not the digest form: the digest
    # beside it covers the canonical (repr-string) form, while the geometry a human
    # reads is native types, so its floats are JSON numbers and not quoted text.
    assert payload["geometry"]["cell_m"] == 0.4e-3
    assert isinstance(payload["geometry"]["cell_m"], float)
    assert payload["geometry"]["n_steps"] == 2400
    assert payload["geometry"]["n_stations"] == 9
    assert payload["geometry"]["station_window_m"] == [10.4e-3, 20.0e-3]
    assert load_frozen_beta(target, geometry=dict(GEOMETRY)).raw == payload


def test_optional_fields_are_stored_as_none_when_not_supplied(tmp_path):
    """Absent optional numbers are ``None`` in the file and ``None`` on load."""
    bare = dict(
        beta_engine_rad_per_m=TONE_BETA,
        U_beta_P_rad_per_m=U_BETA,
        provenance=dict(PROVENANCE),
        geometry=dict(GEOMETRY),
    )
    target = tmp_path / "frozen_beta_engine.json"
    payload = write_frozen_beta(target, **bare)
    for name in ("sigma_beta_rad_per_m", "beta_P1_rad_per_m", "beta_P3_rad_per_m",
                 "F_P", "U_phase_repeat_deg"):
        assert name in payload, f"{name} is a frozen field name: present, and None"
        assert payload[name] is None

    frozen = load_frozen_beta(target)
    assert frozen.sigma_beta_rad_per_m is None
    assert frozen.beta_P1_rad_per_m is None
    assert frozen.beta_P3_rad_per_m is None
    assert frozen.F_P is None
    assert frozen.U_phase_repeat_deg is None


# ---------------------------------------------------------------------------
# 3. ``frozen`` must be the boolean True -- not 1, not "true".
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("bad_flag", [False, "true", 1])
def test_frozen_flag_must_be_the_boolean_true(tmp_path, bad_flag):
    """``1`` and ``"true"`` only look frozen; both are refused, and distinctly.

    The message must be about the flag, not about a missing file: an artefact that
    says the freeze was not taken is a different failure from an artefact that is not
    there, and a run must be able to tell them apart.
    """
    target = _artefact(tmp_path, lambda payload: _with(payload, frozen=bad_flag))

    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target)

    assert type(excinfo.value) is FrozenBetaError
    message = str(excinfo.value)
    assert "'frozen'" in message
    assert repr(bad_flag) in message
    assert "no frozen beta artefact" not in message
    assert "P1/P2/P3" not in message


def test_a_refused_artefact_is_not_reported_as_missing(tmp_path):
    """The three failure faces stay distinct: missing, not-frozen, unreadable JSON."""
    missing = tmp_path / "absent.json"
    not_frozen = _artefact(tmp_path / "a", lambda payload: _with(payload, frozen=False))

    broken = tmp_path / "b" / "frozen_beta_engine.json"
    broken.parent.mkdir(parents=True)
    broken.write_text("{not json", encoding="utf-8")

    with pytest.raises(MissingFrozenBetaError):
        load_frozen_beta(missing)
    with pytest.raises(FrozenBetaError) as not_frozen_error:
        load_frozen_beta(not_frozen)
    with pytest.raises(FrozenBetaError) as unreadable_error:
        load_frozen_beta(broken)

    assert not isinstance(not_frozen_error.value, MissingFrozenBetaError)
    assert not isinstance(unreadable_error.value, MissingFrozenBetaError)
    assert "not valid JSON" in str(unreadable_error.value)


# ---------------------------------------------------------------------------
# 4. beta must be a real, finite, positive phase constant.
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("bad_beta", [0.0, -1.0, -TONE_BETA, float("nan"), float("inf")])
def test_build_refuses_a_beta_that_is_not_a_phase_constant(bad_beta):
    """Zero, negative, NaN or infinite beta never becomes a payload."""
    with pytest.raises(FrozenBetaError, match="beta_engine_rad_per_m"):
        build_frozen_beta_payload(**_kwargs(beta_engine_rad_per_m=bad_beta))


@pytest.mark.parametrize("bad_beta", [0.0, -1.0, float("nan")])
def test_load_refuses_an_artefact_whose_beta_is_not_a_phase_constant(tmp_path, bad_beta):
    """The same values in the file are refused, so an edited artefact cannot run."""
    target = _artefact(
        tmp_path, lambda payload: _with(payload, beta_engine_rad_per_m=bad_beta))
    with pytest.raises(FrozenBetaError, match="beta_engine_rad_per_m"):
        load_frozen_beta(target)


# ---------------------------------------------------------------------------
# 5. An unstated or zero uncertainty is not an uncertainty.
# ---------------------------------------------------------------------------
def test_an_unstated_uncertainty_is_refused(tmp_path):
    """``U_beta_P`` has no default: it is required by the API and by the file.

    ``build_frozen_beta_payload`` declares it a required keyword, so leaving it out
    is a ``TypeError`` rather than a silently defaulted zero; passing ``None``, or
    reading an artefact without the field, is the ``FrozenBetaError`` case.
    """
    without = _kwargs()
    del without["U_beta_P_rad_per_m"]
    with pytest.raises(TypeError):
        build_frozen_beta_payload(**without)

    with pytest.raises(FrozenBetaError, match="U_beta_P_rad_per_m"):
        build_frozen_beta_payload(**_kwargs(U_beta_P_rad_per_m=None))

    target = _artefact(
        tmp_path, lambda payload: _with(payload, U_beta_P_rad_per_m=_DROP))
    with pytest.raises(FrozenBetaError, match="U_beta_P_rad_per_m"):
        load_frozen_beta(target)


@pytest.mark.parametrize("bad_u", [0.0, -0.5, float("nan")])
def test_a_zero_or_unreal_uncertainty_is_refused(tmp_path, bad_u):
    """A zero uncertainty would collapse the tolerance, so it is refused outright."""
    with pytest.raises(FrozenBetaError, match="U_beta_P_rad_per_m"):
        build_frozen_beta_payload(**_kwargs(U_beta_P_rad_per_m=bad_u))

    target = _artefact(
        tmp_path, lambda payload: _with(payload, U_beta_P_rad_per_m=bad_u))
    with pytest.raises(FrozenBetaError, match="U_beta_P_rad_per_m"):
        load_frozen_beta(target)


# ---------------------------------------------------------------------------
# 6. Geometry: exact digest match, no tolerance, and one deliberately unchecked path.
# ---------------------------------------------------------------------------
def test_a_geometry_mismatch_is_refused_naming_both_digests(tmp_path):
    """A different geometry refuses the run and shows both fingerprints."""
    target = _artefact(tmp_path)
    stored = geometry_fingerprint(GEOMETRY)
    other_geometry = dict(GEOMETRY, cell_m=0.5e-3)
    other = geometry_fingerprint(other_geometry)
    assert other != stored

    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target, geometry=other_geometry)

    message = str(excinfo.value)
    assert stored in message, "the frozen digest must be in the message"
    assert other in message, "the caller's digest must be in the message"
    assert "different geometry" in message
    assert "refused" in message

    # a one-cell difference in the station window is just as different
    nudged = dict(GEOMETRY, station_window_m=[10.8e-3, 20.0e-3])
    with pytest.raises(FrozenBetaError):
        load_frozen_beta(target, geometry=nudged)


def test_a_matching_geometry_loads_and_an_omitted_one_is_unchecked(tmp_path):
    """The match is exact string equality; omitting geometry compares nothing.

    The unchecked path is deliberate: a caller that cites the artefact without
    declaring a geometry is not silently given a pass, it is simply not compared --
    and the digest is still returned so the caller can publish it.
    """
    target = _artefact(tmp_path)
    matching = load_frozen_beta(target, geometry=dict(GEOMETRY))
    assert matching.beta_engine_rad_per_m == TONE_BETA
    assert matching.geometry_fingerprint == geometry_fingerprint(GEOMETRY)

    unchecked = load_frozen_beta(target)
    assert unchecked.geometry_fingerprint == matching.geometry_fingerprint
    assert unchecked.beta_engine_rad_per_m == matching.beta_engine_rad_per_m


# ---------------------------------------------------------------------------
# 7. The fingerprint: deterministic, order-independent, numpy-aware, closed.
# ---------------------------------------------------------------------------
def test_fingerprint_is_order_independent_and_value_sensitive():
    """Insertion order cannot move the digest; a changed value must move it."""
    forward = {"cell_m": 0.4e-3, "n_steps": 2400, "h_m": 1.6e-3}
    backward = {"h_m": 1.6e-3, "n_steps": 2400, "cell_m": 0.4e-3}
    assert geometry_fingerprint(forward) == geometry_fingerprint(backward)

    changed = dict(forward, n_steps=2401)
    assert geometry_fingerprint(changed) != geometry_fingerprint(forward)

    digest = geometry_fingerprint(forward)
    assert len(digest) == 64
    assert digest == digest.lower()
    assert all(character in "0123456789abcdef" for character in digest)

    # documented: int 1 and float 1.0 are different geometry statements, so they
    # may -- and here do -- digest differently.  Neither is coerced into the other.
    assert geometry_fingerprint({"n_steps": 1}) != geometry_fingerprint({"n_steps": 1.0})


def test_fingerprint_treats_numpy_scalars_as_their_python_values():
    """``np.float32``/``np.float64`` of an exactly representable float match it."""
    assert geometry_fingerprint({"cell_m": np.float32(0.25)}) == \
        geometry_fingerprint({"cell_m": 0.25})
    assert geometry_fingerprint({"cell_m": np.float64(0.25)}) == \
        geometry_fingerprint({"cell_m": 0.25})
    assert geometry_fingerprint({"n_steps": np.int64(2400)}) == \
        geometry_fingerprint({"n_steps": 2400})
    # ``load_free`` is NOT a contract key, so the boolean case is exercised on a plain
    # nested flag rather than on a key the contract dropped.
    assert geometry_fingerprint({"nested": {"flag": np.bool_(True)}}) == \
        geometry_fingerprint({"nested": {"flag": True}})

    # nested mappings and sequences are canonicalised recursively
    nested = {"window": {"edges": [0.25, 20.0], "n_steps": 2400}}
    reordered = {"window": {"n_steps": 2400, "edges": [0.25, 20.0]}}
    assert geometry_fingerprint(nested) == geometry_fingerprint(reordered)


@pytest.mark.parametrize("bad", [{1, 2}, object(), b"bytes", 3.5 + 0j])
def test_fingerprint_refuses_a_value_it_cannot_canonicalise(bad):
    """An unsupported type is refused by key and type, never guessed at."""
    with pytest.raises(FrozenBetaError) as excinfo:
        geometry_fingerprint({"cell_m": 0.4e-3, "odd": bad})

    message = str(excinfo.value)
    assert "odd" in message, "the offending key is named"
    assert type(bad).__name__ in message, "the offending type is named"


def test_fingerprint_refuses_an_empty_geometry():
    """An empty mapping would digest to a constant, which would match anything."""
    with pytest.raises(FrozenBetaError) as excinfo:
        geometry_fingerprint({})
    assert "empty" in str(excinfo.value)


# ---------------------------------------------------------------------------
# 8. A freeze is taken once.
# ---------------------------------------------------------------------------
def test_write_refuses_to_replace_an_existing_freeze(tmp_path):
    """An existing artefact is kept byte for byte unless ``overwrite=True``."""
    target = tmp_path / "frozen_beta_engine.json"
    first = write_frozen_beta(target, **_kwargs())
    before = target.read_bytes()

    with pytest.raises(FrozenBetaError) as excinfo:
        write_frozen_beta(target, **_kwargs(U_beta_P_rad_per_m=2.0 * U_BETA))

    message = str(excinfo.value)
    assert str(target) in message
    assert "not re-taken" in message
    assert target.read_bytes() == before, "a refused write must not touch the file"
    assert load_frozen_beta(target).U_beta_P_rad_per_m == U_BETA
    assert first["U_beta_P_rad_per_m"] == U_BETA

    # overwrite=True is the deliberate, documented exception
    second = write_frozen_beta(
        target, overwrite=True, **_kwargs(U_beta_P_rad_per_m=2.0 * U_BETA))
    assert second["U_beta_P_rad_per_m"] == 2.0 * U_BETA
    assert load_frozen_beta(target).U_beta_P_rad_per_m == 2.0 * U_BETA


# ---------------------------------------------------------------------------
# 9. Provenance and geometry must say something.
# ---------------------------------------------------------------------------
def test_build_refuses_empty_provenance_or_empty_geometry():
    """An unauditable freeze (no origin) or an unbound one (no geometry) is refused."""
    with pytest.raises(FrozenBetaError) as excinfo:
        build_frozen_beta_payload(**_kwargs(provenance={}))
    assert "provenance" in str(excinfo.value)

    with pytest.raises(FrozenBetaError) as excinfo:
        build_frozen_beta_payload(**_kwargs(geometry={}))
    assert "geometry" in str(excinfo.value)


@pytest.mark.parametrize("bad_provenance", [{"note": 1}, {1: "x"}, "P1", None])
def test_build_refuses_a_provenance_that_is_not_strings(bad_provenance):
    """Provenance is ``str -> str``: a number or a bare string is not a citation."""
    with pytest.raises(FrozenBetaError, match="provenance"):
        build_frozen_beta_payload(**_kwargs(provenance=bad_provenance))


def test_payload_is_json_shaped_and_copied_not_aliased():
    """The returned mapping is JSON-serialisable and detached from the inputs."""
    provenance = dict(PROVENANCE)
    geometry = dict(GEOMETRY)
    payload = build_frozen_beta_payload(
        **_kwargs(provenance=provenance, geometry=geometry))

    provenance["beta_engine"] = "edited after the build"
    geometry["n_steps"] = 1
    assert payload["provenance"]["beta_engine"] == PROVENANCE["beta_engine"]
    assert payload["geometry"]["n_steps"] == 2400

    reloaded = json.loads(json.dumps(payload))
    assert reloaded == payload
    assert reloaded["frozen"] is True


# ---------------------------------------------------------------------------
# 10. The phase lever the frozen uncertainty is multiplied by.  It is DERIVED from the
# artefact's own stored geometry, so what these tests pin is the generator's own
# arithmetic and the absence of a hard-coded 6.8 mm / 13.6 mm lever.
# ---------------------------------------------------------------------------
#: The station grid of the pre-registration: 9 evenly spaced stations, 10.4 mm ..
#: 20.0 mm (``tools/host/microstrip_load_prereg_numbers.py:524-525``).
N_STATIONS = 9
STATION_X_M = tuple(
    GEOMETRY["station_window_m"][0]
    + index * (GEOMETRY["station_window_m"][1] - GEOMETRY["station_window_m"][0])
    / (N_STATIONS - 1)
    for index in range(N_STATIONS)
)

#: ``X_C``, ``X_LOAD`` and the conversion factor in the generator's own doubles
#: (``:527-529`` for the geometry, ``:1025`` for
#: ``DEG_PER_RAD_PER_M = math.degrees(1.0) * 2.0 * LEVER_FIT_TO_LOAD``).
X_C = 0.0152
X_LOAD = 55 * (1.6e-3 / 4)
LEVER_DEG_PER_RAD_PER_M = math.degrees(1.0) * 2.0 * (X_LOAD - X_C)

#: One ulp of the lever's doubles, for the 3-ulp statement below.
ULP = math.ulp(LEVER_DEG_PER_RAD_PER_M)


def _frozen_on(directory, geometry):
    """Freeze ``geometry`` into ``directory`` and return the artefact read back."""
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "frozen_beta_engine.json"
    payload = build_frozen_beta_payload(**_kwargs(geometry=dict(geometry)))
    target.write_text(json.dumps(payload), encoding="utf-8")
    return load_frozen_beta(target, geometry=dict(geometry))


def test_the_published_geometry_is_the_generators_own_floats():
    """``x_centroid_m`` is the station mean; ``x_load_m`` the load-column product.

    Both are the generator's doubles, not rounded decimal literals: the 9 evenly
    spaced stations 10.4 mm .. 20.0 mm average to exactly 0.0152, and the N = 55
    column is ``55 * (1.6e-3 / 4)`` = 0.022000000000000002, one ulp ABOVE the rounded
    ``22.0e-3``.  A lever derived from the rounded literal lands 1 ulp low.
    """
    assert len(STATION_X_M) == N_STATIONS
    assert sum(STATION_X_M) / len(STATION_X_M) == X_C == 0.0152
    assert repr(sum(STATION_X_M) / len(STATION_X_M)) == "0.0152"
    assert GEOMETRY["x_centroid_m"] == X_C

    assert 55 * (1.6e-3 / 4) == X_LOAD
    assert GEOMETRY["x_load_m"] == X_LOAD
    assert repr(X_LOAD) == "0.022000000000000002"
    assert X_LOAD != 22.0e-3, "the rounded literal is a different double"
    assert X_LOAD - 22.0e-3 == math.ulp(22.0e-3)  # exactly one ulp


def test_the_preregistered_lever_is_the_generators_own_expression():
    """Verbatim: ``degrees(1) * 2.0 * (55 * (1.6e-3 / 4) - 0.0152)`` = 0.7792226013779199.

    This is ``DEG_PER_RAD_PER_M`` from ``tools/host/microstrip_load_prereg_numbers.py:1025``
    with ``LEVER_FIT_TO_LOAD = X_LOAD - X_C`` (:529), evaluated in that operand order.
    The figure is therefore ``math.degrees`` output, not an approximation of it.
    """
    lever = math.degrees(1.0) * 2.0 * (55 * (1.6e-3 / 4) - 0.0152)
    assert lever == 0.7792226013779199
    assert repr(lever) == "0.7792226013779199"


def test_the_phase_lever_is_the_preregistered_constant(tmp_path):
    """``phase_deg_per_m_per_rad_per_m`` is the generator's 0.7792226013779199.

    The lever is ``2 * (x_load - x_c)`` read off the artefact's own geometry, so a beta
    error ``U_beta`` moves the graded phase by ``U_beta * this`` degrees -- which is
    the phase term of the tolerance.  The lever is a property of the freeze, so it is
    read-only.
    """
    frozen = load_frozen_beta(_artefact(tmp_path))

    assert repr(frozen.phase_deg_per_m_per_rad_per_m) == "0.7792226013779199"
    assert frozen.phase_deg_per_m_per_rad_per_m == LEVER_DEG_PER_RAD_PER_M
    assert isinstance(frozen.phase_deg_per_m_per_rad_per_m, float)

    # the sanity check: an uncertainty of U_beta moves the graded phase by this much
    phase_uncertainty_deg = (
        frozen.U_beta_P_rad_per_m * frozen.phase_deg_per_m_per_rad_per_m)
    assert phase_uncertainty_deg == pytest.approx(
        math.degrees(1.0) * 2.0 * (X_LOAD - X_C) * U_BETA, rel=1e-15)
    assert phase_uncertainty_deg > 0.0

    with pytest.raises(dataclasses.FrozenInstanceError):
        frozen.phase_deg_per_m_per_rad_per_m = 1.0


def test_the_phase_lever_is_exactly_the_pre_registered_float(tmp_path):
    """``phase_deg_per_m_per_rad_per_m == 0.7792226013779199``, bit for bit.

    The derivation: the lever is ``2 * (x_load - x_c)`` with ``x_load_m`` =
    ``55 * (1.6e-3 / 4)`` and ``x_centroid_m`` = 0.0152, so the conversion factor is
    ``degrees(1) * 2.0 * 0.006800000000000002``.  Pinned as a literal so that any
    future move of the lever -- including a stray factor of two, which is exactly how
    this constant was wrong once -- fails here instead of silently rescaling every
    phase tolerance.
    """
    frozen = load_frozen_beta(_artefact(tmp_path))

    assert frozen.phase_deg_per_m_per_rad_per_m == 0.7792226013779199
    assert repr(frozen.phase_deg_per_m_per_rad_per_m) == "0.7792226013779199"


def test_math_degrees_of_the_rounded_lever_is_three_ulp_low():
    """``math.degrees(0.0136)`` is 0.7792226013779195: 3 ulp BELOW the pre-registered one.

    It is the same function, so the 3 ulp are pure operand: ``X_LOAD = 55 * (1.6e-3/4)``
    is one ulp above 0.022, so the lever is 0.013600000000000004 and not 0.0136.  Read
    the other way round: the pre-registered 0.7792226013779199 is *not* an inflated
    quote, it is what ``math.degrees`` returns for the generator's real lever.
    """
    assert repr(math.degrees(0.0136)) == "0.7792226013779195"
    assert math.degrees(0.0136) == 0.7792226013779195
    assert math.degrees(0.0136) < LEVER_DEG_PER_RAD_PER_M
    assert LEVER_DEG_PER_RAD_PER_M - math.degrees(0.0136) == 3.0 * ULP
    assert 2.0 * (X_LOAD - X_C) != 0.0136, "the lever is one ulp above 13.6 mm"

    # documented: the operand is the whole cause.  Handing ``math.degrees`` the doubled
    # lever instead of writing the factor of two in front lands on the same double, so
    # the 3 ulp come from ``X_LOAD``, not from the order of the multiplication.
    assert math.degrees(2.0 * (X_LOAD - X_C)) == LEVER_DEG_PER_RAD_PER_M
    assert math.degrees(2.0 * (X_LOAD - X_C)) != math.degrees(0.0136)


def test_the_phase_lever_follows_the_stored_geometry(tmp_path):
    """A freeze on another geometry carries that geometry's lever: nothing is hard-coded.

    Both lever points are moved in turn, so neither a module-level 6.8 mm / 13.6 mm
    constant nor a factor-of-two slip can pass: the property has to be the artefact's
    own ``2 * (x_load_m - x_centroid_m)``.
    """
    published = _frozen_on(tmp_path / "published", GEOMETRY)
    assert published.geometry["x_load_m"] == X_LOAD
    assert published.geometry["x_centroid_m"] == X_C
    assert published.phase_deg_per_m_per_rad_per_m == LEVER_DEG_PER_RAD_PER_M

    moved_load = dict(GEOMETRY, x_load_m=23.0e-3)
    on_moved_load = _frozen_on(tmp_path / "load", moved_load)
    assert on_moved_load.phase_deg_per_m_per_rad_per_m == (
        math.degrees(1.0) * 2.0 * (23.0e-3 - X_C))
    assert on_moved_load.phase_deg_per_m_per_rad_per_m != LEVER_DEG_PER_RAD_PER_M

    moved_centroid = dict(GEOMETRY, x_centroid_m=0.016)
    on_moved_centroid = _frozen_on(tmp_path / "centroid", moved_centroid)
    assert on_moved_centroid.phase_deg_per_m_per_rad_per_m == (
        math.degrees(1.0) * 2.0 * (X_LOAD - 0.016))
    assert on_moved_centroid.phase_deg_per_m_per_rad_per_m != LEVER_DEG_PER_RAD_PER_M


def test_the_phase_lever_is_the_lever_factor_and_not_twice_it(tmp_path):
    """``U_beta * lever`` is the one-way lever doubled, not doubled twice.

    Both directions are asserted: the product must equal
    ``degrees(1) * 2.0 * (x_load - x_c) * U`` and must not equal the twice-too-large
    lever's product, so a lever that grew or shrank by a factor of two cannot pass.
    """
    frozen = load_frozen_beta(_artefact(tmp_path))
    lever = frozen.phase_deg_per_m_per_rad_per_m
    uncertainty = frozen.U_beta_P_rad_per_m

    phase_uncertainty_deg = uncertainty * lever
    assert phase_uncertainty_deg == pytest.approx(
        math.degrees(1.0) * 2.0 * (X_LOAD - X_C) * uncertainty, rel=1e-15)
    assert phase_uncertainty_deg != pytest.approx(
        math.degrees(1.0) * 4.0 * (X_LOAD - X_C) * uncertainty, rel=1e-15)
    assert phase_uncertainty_deg != pytest.approx(
        math.degrees(1.0) * (X_LOAD - X_C) * uncertainty, rel=1e-15)


# ---------------------------------------------------------------------------
# 11. Schema drift, and an artefact that edited itself.
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "bad_schema", ["frozen_beta_engine/2", "frozen_beta/1", "", 1, _DROP])
def test_schema_drift_is_refused(tmp_path, bad_schema):
    """Only this schema is read: an unknown or absent one is refused, not guessed."""
    target = _artefact(tmp_path, lambda payload: _with(payload, schema=bad_schema))

    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target)

    assert "schema" in str(excinfo.value)
    assert not isinstance(excinfo.value, MissingFrozenBetaError)


@pytest.mark.parametrize("bad_fingerprint", ["", "   ", _DROP, "abc", "0" * 63])
def test_a_missing_or_empty_fingerprint_is_refused(tmp_path, bad_fingerprint):
    """An artefact that is not bound to a geometry cannot be matched against one."""
    target = _artefact(
        tmp_path, lambda payload: _with(payload, geometry_fingerprint=bad_fingerprint))
    with pytest.raises(FrozenBetaError, match="geometry_fingerprint"):
        load_frozen_beta(target)


def test_an_artefact_whose_geometry_disagrees_with_its_own_digest_is_refused(tmp_path):
    """The published digest must be the digest of the geometry published beside it."""
    def edit_geometry(payload):
        geometry = dict(payload["geometry"])
        # A VALUE inside the required keys is moved, not the key set: changing the key
        # set would be refused by the contract check ('unknown key'), and this test is
        # about the artefact disagreeing with its own published digest.
        geometry["n_steps"] = 1200              # a different, unrecorded freeze
        return _with(payload, geometry=geometry)

    target = _artefact(tmp_path, edit_geometry)
    stored = json.loads(target.read_text(encoding="utf-8"))["geometry_fingerprint"]

    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target)

    message = str(excinfo.value)
    assert "inconsistent" in message
    assert stored in message


# ---------------------------------------------------------------------------
# Loading is a read: the artefact is never rewritten.
# ---------------------------------------------------------------------------
def test_load_never_rewrites_the_artefact(tmp_path):
    """Bytes before and after a good load, a matched load and a refused load agree."""
    target = _artefact(tmp_path)
    before = target.read_bytes()

    load_frozen_beta(target)
    load_frozen_beta(target, geometry=dict(GEOMETRY))
    with pytest.raises(FrozenBetaError):
        load_frozen_beta(target, geometry=dict(GEOMETRY, n_steps=4800))
    with pytest.raises(MissingFrozenBetaError):
        load_frozen_beta(tmp_path / "elsewhere.json")

    assert target.read_bytes() == before
    assert not (tmp_path / "elsewhere.json").exists()


# ---------------------------------------------------------------------------
# 12. The stored geometry is numbers a human reads; the digest still matches.
# ---------------------------------------------------------------------------
def test_the_written_geometry_holds_json_numbers_not_quoted_strings(tmp_path):
    """The artefact stores ``0.0004``, not ``"0.0004"``: a reviewer must be able to read it.

    The digest is taken over the canonical (repr-string) form, but the geometry
    published beside it is the plain numbers: the frozen artefact is a document a
    human reads, and a number rendered as text misrepresents it as a string.
    """
    target = tmp_path / "frozen_beta_engine.json"
    write_frozen_beta(target, **_kwargs())

    text = target.read_text(encoding="utf-8")
    payload = json.loads(text)

    cell_m = payload["geometry"]["cell_m"]
    assert isinstance(cell_m, float), "the float field must parse as a JSON number"
    assert cell_m == 0.4e-3
    assert isinstance(payload["geometry"]["n_steps"], int)
    assert isinstance(payload["geometry"]["n_stations"], int)
    assert payload["geometry"]["station_window_m"] == [10.4e-3, 20.0e-3]

    # ... and it is a bare number in the file, not the quoted repr of one
    assert f'"cell_m": {0.4e-3!r}' in text
    for value in (0.4e-3, 10.4e-3, 20.0e-3, 22.0e-3):
        assert f'"{value!r}' not in text, (
            f"a quoted {value!r} would mean the digest form leaked into the stored "
            f"geometry")


@pytest.mark.parametrize(
    "geometry",
    [
        dict(GEOMETRY, cell_m=1 / 3, eps_r=6.009904733588),
        dict(GEOMETRY, station_window_m=[10.4e-3, 1 / 3], x_centroid_m=1 / 3),
    ],
)
def test_a_natively_stored_geometry_still_passes_the_digest_self_check(
        tmp_path, geometry):
    """A native geometry whose digest agrees with it loads: awkward floats survive.

    The point of this test is the ACCEPTED case: both parametrisations are the full
    contract key set (only the awkward values differ), so nothing here is refused for
    a missing or unknown key -- what is pinned is that a natively stored geometry whose
    published digest agrees with it passes the artefact's own digest self-check.

    A JSON float round-trips to the same ``repr``: ``json.dumps`` writes the shortest
    round-trip ``repr`` and ``json.load`` reads back the identical double, so the
    digest over the canonical form is unchanged by the trip through the file.  The
    values here (0.4e-3, 1/3, 6.009904733588) are the ones that would expose it if
    that were not true, so a stored-geometry change cannot break the self-check
    silently.
    """
    for value in (0.4e-3, 1 / 3, 6.009904733588):
        assert repr(json.loads(json.dumps(value))) == repr(float(value))

    target = tmp_path / "frozen_beta_engine.json"
    write_frozen_beta(target, **_kwargs(geometry=dict(geometry)))

    frozen = load_frozen_beta(target)
    assert frozen.geometry_fingerprint == geometry_fingerprint(geometry)
    assert frozen.raw["geometry"] == geometry
    assert load_frozen_beta(
        target, geometry=dict(geometry)).geometry_fingerprint == \
        frozen.geometry_fingerprint


# ---------------------------------------------------------------------------
# 13. The reviewer's mandate: the geometry contract is enforced on the way in, and on
# BOTH sides -- the artefact's stored geometry and the caller's expected one.  These
# tests exist because a digest alone cannot say what was digested.
# ---------------------------------------------------------------------------
def test_the_reviewers_geometry_mismatch_refuses_a_deliberately_wrong_geometry(tmp_path):
    """THE REVIEWER'S CASE: an almost-right geometry is refused; the right one loads.

    A freeze is only a freeze if loading it with a geometry that is *nearly* the
    published one fails.  ``h_m = 1.7e-3`` (substrate taken 0.1 mm thicker) and
    ``x_load_m = 22.0e-3`` (the lever point written as its rounded decimal instead of
    ``55 * (1.6e-3 / 4)``, which is one ulp higher) are the two mistakes a careful
    reader of the pre-registration would actually make, and both are plausible enough
    to have passed unnoticed under a "close enough" comparison.

    Both must be refused with :class:`FrozenBetaError` whose message names BOTH
    digests, and the CORRECT geometry on that SAME artefact must still be accepted -- so
    this test cannot be satisfied by a loader that simply refuses everything.
    """
    target = _artefact(tmp_path)
    stored = geometry_fingerprint(GEOMETRY)

    wrong_thickness = dict(GEOMETRY, h_m=1.7e-3)
    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target, geometry=wrong_thickness)
    message = str(excinfo.value)
    assert not isinstance(excinfo.value, MissingFrozenBetaError)
    assert stored in message, "the frozen digest must be named"
    assert geometry_fingerprint(wrong_thickness) in message, \
        "the caller's digest must be named"
    assert "'h_m'" in message, "the differing key must be named"
    assert repr(1.7e-3) in message and repr(1.6e-3) in message, \
        "both values must be shown, so a reviewer sees what moved"

    wrong_lever = dict(GEOMETRY, x_load_m=22.0e-3)
    assert 22.0e-3 != X_LOAD, "the rounded literal is a different double"
    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target, geometry=wrong_lever)
    message = str(excinfo.value)
    assert stored in message
    assert geometry_fingerprint(wrong_lever) in message
    assert "'x_load_m'" in message
    assert repr(22.0e-3) in message and repr(X_LOAD) in message

    # ... and the CORRECT expected geometry on the SAME artefact is ACCEPTED.
    accepted = load_frozen_beta(target, geometry=dict(GEOMETRY))
    assert accepted.geometry_fingerprint == stored
    assert accepted.geometry == dict(GEOMETRY)
    assert accepted.beta_engine_rad_per_m == TONE_BETA


def test_an_unknown_geometry_key_is_refused_by_name(tmp_path):
    """An unknown key is REFUSED, not ignored, on either side of the comparison.

    Unknown keys are the quiet failure mode: the digest covers whatever mapping it is
    given, so a typo'd key (``nsteps`` -- the spelling the code path itself uses) would
    be hashed into the stored geometry and compared against nothing in the expected one,
    and the two mappings would then differ in a way neither digest explains.  The key
    set is therefore checked first, and the offending key is named.
    """
    def add_key(payload):
        geometry = dict(payload["geometry"])
        geometry["nsteps"] = 2400                  # the code path's own spelling
        return _with(payload, geometry=geometry)

    stored_target = _artefact(tmp_path / "stored", add_key)
    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(stored_target)
    message = str(excinfo.value)
    assert "nsteps" in message, "the unknown key is named"
    assert "unexpected" in message
    assert "inconsistent" not in message, \
        "an unknown key is not a digest disagreement: it is refused before the digest"

    expected_target = _artefact(tmp_path / "expected")
    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(expected_target, geometry=dict(GEOMETRY, nsteps=2400))
    message = str(excinfo.value)
    assert "nsteps" in message
    assert "unexpected" in message
    assert "different geometry" not in message, \
        "refused by the key-set contract, not by the digest comparison"


def test_a_missing_geometry_key_is_refused_by_name(tmp_path):
    """A missing required key is refused by name, on either side of the comparison.

    A dropped key shrinks the digest silently: the stored geometry would digest a
    shorter mapping, and an expected geometry stating fewer keys would be compared on a
    subset and could pass against a freeze taken on a different configuration.  Both are
    refused by name, and the message repeats the keys the contract requires.
    """
    def drop_h_m(payload):
        geometry = dict(payload["geometry"])
        del geometry["h_m"]
        return _with(payload, geometry=geometry)

    stored_target = _artefact(tmp_path / "stored", drop_h_m)
    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(stored_target)
    message = str(excinfo.value)
    assert "'h_m'" in message, "the missing key is named"
    assert "missing" in message
    assert "inconsistent" not in message, \
        "a missing key is refused before the self-check, not blamed on the digest"

    expected = dict(GEOMETRY)
    del expected["h_m"]
    target = _artefact(tmp_path / "expected")
    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target, geometry=expected)
    message = str(excinfo.value)
    assert "'h_m'" in message
    assert "missing" in message


def test_the_phase_lever_refuses_a_geometry_without_a_lever_point(tmp_path):
    """A lever point absent from the geometry is a ``FrozenBetaError``, not a ``KeyError``.

    Built with :func:`dataclasses.replace` on a LOADED artefact because the loader now
    refuses such an artefact first -- a geometry without ``x_load_m``/``x_centroid_m`` is
    not the contract key set, so :func:`load_frozen_beta` never returns one.  This is the
    only way to reach the property with a lever point missing, and it must hold for a
    consumer that catches ``FrozenBetaError``: a raw ``KeyError`` would escape that
    handler and surface as a crash instead of a refusal.
    """
    frozen = load_frozen_beta(_artefact(tmp_path))

    for absent_key in ("x_load_m", "x_centroid_m"):
        geometry = dict(GEOMETRY)
        del geometry[absent_key]
        stripped = dataclasses.replace(frozen, geometry=geometry)
        with pytest.raises(FrozenBetaError) as excinfo:
            stripped.phase_deg_per_m_per_rad_per_m
        assert not isinstance(excinfo.value, KeyError), \
            "a KeyError would slip past a caller that catches FrozenBetaError"
        message = str(excinfo.value)
        assert absent_key in message, "the absent key is named"
        assert "lever" in message


def test_the_contract_carries_no_load_state_key():
    """The contract is geometry + frequency + step count, and NO load state.

    The P1 load-free twin and the loaded graded run must share ONE fingerprint: the
    freeze is taken on the load-free run and cited by the loaded one, so hashing the
    load state would make the twin unable to match the very run it freezes for -- the
    digest would differ by exactly the thing the comparison exists to ignore.  Hence
    ``load_free``, ``port_note`` and anything else load- or port-shaped stay out; only
    the two lever points name a load at all.
    """
    assert "load_free" not in REQUIRED_GEOMETRY_KEYS
    assert "port_note" not in REQUIRED_GEOMETRY_KEYS
    for key in REQUIRED_GEOMETRY_KEYS:
        lowered = key.lower()
        assert "port" not in lowered, (
            f"{key!r} describes the port state of a run, not the geometry")
        if "load" in lowered:
            assert key in ("x_load_m", "load_column"), (
                f"{key!r} is not a lever point: the contract must not hash load state")

    # ... and the geometry every other test builds is exactly that contract, so the
    # accepted case and the declared key set cannot drift apart.
    assert set(GEOMETRY) == set(REQUIRED_GEOMETRY_KEYS)
    assert len(REQUIRED_GEOMETRY_KEYS) == len(set(REQUIRED_GEOMETRY_KEYS))


# ---------------------------------------------------------------------------
# 14. The run's own inputs -> the eleven artefact names.  ``geometry_from_run_inputs``
# is the ONE translation the contract's docstring demands, and these tests pin that it
# translates rather than guesses: every required key is DERIVED, nothing is defaulted,
# and a missing input is refused by name together with the key(s) it feeds.
# ---------------------------------------------------------------------------
#: The inputs Run A actually states, at its own defaults -- ``build_kwargs``' ``h`` /
#: ``n_sub`` / ``nsteps`` (1.6 mm / 4 / 2400), the load at 20 mm, and the library
#: constants the runner never passes (``MS_W``, ``MS_EPS_R``, ``MS_X_FIRST``,
#: ``MS_X_LAST``, ``MS_N_STATIONS``, ``MS_F_TARGET``; ``emfit/studies.py:1182-1203``).
RUN_INPUTS = {
    "h": 1.6e-3,
    "w_m": 3.2e-3,
    "eps_r": 4.4,
    "n_sub": 4,
    "n_steps": 2400,
    "x_first": 10.4e-3,
    "x_last": 20.0e-3,
    "n_stations": 9,
    "load_position_m": 0.02,
    "f0_hz": 6.0e9,
}


def test_the_run_inputs_translate_onto_exactly_the_declared_key_set():
    """Ten inputs in, the eleven artefact names out -- derived, not copied.

    Every derived value is pinned as its own statement: the cell is ``h / n_sub``, the
    centroid is the mean of the window's own ``n_stations`` positions, the load column
    is the column nearest the stated plane, and ``x_load_m`` is the plane the run
    STATES (0.02 m at the default 20 mm) rather than the column it rounds to.
    """
    geometry = geometry_from_run_inputs(dict(RUN_INPUTS))

    assert set(geometry) == set(REQUIRED_GEOMETRY_KEYS)
    assert geometry["h_m"] == 1.6e-3
    assert geometry["w_m"] == 3.2e-3
    assert geometry["eps_r"] == 4.4
    assert geometry["n_steps"] == 2400 and isinstance(geometry["n_steps"], int)
    assert geometry["n_stations"] == 9 and isinstance(geometry["n_stations"], int)
    assert geometry["f0_hz"] == 6.0e9

    # the cell is the quotient, to the last bit: refines with n_sub, not with h
    assert geometry["cell_m"] == 1.6e-3 / 4 == 0.4e-3
    assert repr(geometry["cell_m"]) == "0.0004"

    # the window is the stated pair, and the centroid is the mean of the stations the
    # pre-registration's own formula places in it (X_FIRST + i*(X_LAST-X_FIRST)/(N-1))
    assert geometry["station_window_m"] == [10.4e-3, 20.0e-3]
    assert geometry["x_centroid_m"] == X_C == 0.0152
    assert repr(geometry["x_centroid_m"]) == "0.0152"
    assert geometry["x_centroid_m"] == sum(STATION_X_M) / len(STATION_X_M)

    # the load: stated plane, nearest column
    assert geometry["x_load_m"] == 0.02
    assert geometry["load_column"] == 50
    assert geometry["load_column"] == int(math.floor(0.02 / (1.6e-3 / 4) + 0.5))


def test_the_translation_returns_a_fresh_mapping_each_call():
    """No shared state: the window list is built per call, not aliased module-wide."""
    first = geometry_from_run_inputs(dict(RUN_INPUTS))
    second = geometry_from_run_inputs(dict(RUN_INPUTS))
    assert first == second
    assert first is not second

    first["station_window_m"].append(1.0)
    assert geometry_from_run_inputs(dict(RUN_INPUTS))["station_window_m"] == \
        [10.4e-3, 20.0e-3]


def test_every_required_key_is_fed_by_a_stated_run_input():
    """The declared map covers the contract exactly, and names only real keys.

    A required key no input feeds would be a key the run cannot state; an artefact key
    named on the right that the contract does not carry would be a typo hashed into
    the digest.  Both are refused here, structurally.
    """
    fed = {key for keys in RUN_INPUT_TO_GEOMETRY_KEYS.values() for key in keys}
    assert fed == set(REQUIRED_GEOMETRY_KEYS)
    for keys in RUN_INPUT_TO_GEOMETRY_KEYS.values():
        for key in keys:
            assert key in REQUIRED_GEOMETRY_KEYS, (
                f"{key!r} is fed by a run input but is not a contract key")
    # the inputs the map declares are exactly the inputs the translation reads
    assert set(RUN_INPUT_TO_GEOMETRY_KEYS) == set(RUN_INPUTS)
    assert set(geometry_from_run_inputs(dict(RUN_INPUTS))) == fed


def test_the_cell_moves_with_the_substrate_count_and_carries_the_column_with_it():
    """``n_sub`` 4 -> 8 halves the cell; the column at 20 mm doubles, the window does not.

    This is what ``--refine 2`` does to the mesh, so it is the reason ``cell_m`` and
    ``load_column`` are in the fingerprint at all: they are derived from an input the
    run can change.
    """
    refined = geometry_from_run_inputs(dict(RUN_INPUTS, n_sub=8))

    assert refined["cell_m"] == 1.6e-3 / 8 == 0.2e-3
    assert refined["load_column"] == 100
    assert refined["x_load_m"] == 0.02, "the plane is stated, not re-derived"
    assert refined["x_centroid_m"] == X_C, "the station window does not move"
    assert "n_sub" not in refined, "n_sub is an input, not a contract key"
    assert geometry_fingerprint(refined) != geometry_fingerprint(
        geometry_from_run_inputs(dict(RUN_INPUTS)))


# The derived geometry of Run A's defaults is what the artefact builder accepts, and it
# is what the loader accepts back: the translation produces a loadable contract, not
# merely the right key names.

def test_a_geometry_derived_from_run_inputs_round_trips_through_the_artefact(tmp_path):
    """Freeze the derived geometry, read it back, and refuse a nudged step count."""
    geometry = geometry_from_run_inputs(dict(RUN_INPUTS))
    target = tmp_path / "frozen_beta_engine.json"
    payload = write_frozen_beta(target, **_kwargs(geometry=dict(geometry)))

    assert payload["geometry"]["station_window_m"] == [10.4e-3, 20.0e-3]
    assert payload["geometry"]["load_column"] == 50

    frozen = load_frozen_beta(target, geometry=dict(geometry))
    assert frozen.geometry_fingerprint == geometry_fingerprint(geometry)
    assert frozen.geometry == payload["geometry"]

    # a run that doubled --nsteps states a different geometry, and is refused by name
    longer = geometry_from_run_inputs(dict(RUN_INPUTS, n_steps=4800))
    with pytest.raises(FrozenBetaError) as excinfo:
        load_frozen_beta(target, geometry=longer)
    assert "'n_steps'" in str(excinfo.value)


@pytest.mark.parametrize("missing", sorted(RUN_INPUT_TO_GEOMETRY_KEYS))
def test_a_missing_run_input_is_refused_naming_the_key_it_feeds(missing):
    """No input has a default: an absent one refuses, and says what it would have fed.

    The artefact key has to be named too, because that is what the reader needs to know
    the freeze is now unprovable: "no 'n_sub'" alone does not say that ``cell_m`` is the
    key that went with it.
    """
    inputs = dict(RUN_INPUTS)
    del inputs[missing]

    with pytest.raises(FrozenBetaError) as excinfo:
        geometry_from_run_inputs(inputs)

    message = str(excinfo.value)
    assert repr(missing) in message, "the missing input is named"
    for key in RUN_INPUT_TO_GEOMETRY_KEYS[missing]:
        assert key in message, f"the artefact key {key!r} it feeds is named"
    assert "never defaulted" in message


def test_a_run_input_stated_as_none_is_refused_like_an_absent_one():
    """``None`` is "not stated", not zero: a load-free call cannot state a plane."""
    with pytest.raises(FrozenBetaError) as excinfo:
        geometry_from_run_inputs(dict(RUN_INPUTS, load_position_m=None))
    message = str(excinfo.value)
    assert repr("load_position_m") in message
    assert "x_load_m" in message and "load_column" in message


@pytest.mark.parametrize(
    "bad",
    [
        {"n_sub": 0},
        {"n_sub": -4},
        {"h": 0.0},
        {"h": float("nan")},
        {"n_stations": 1},
        {"n_stations": 0},
        {"load_position_m": float("nan")},
    ],
)
def test_a_degenerate_input_is_refused_naming_the_key_it_feeds(bad):
    """A cell that is not positive, or a one-station window, is not a geometry.

    A zero or negative cell would make ``load_column`` a division by zero or a negative
    column, and a single-station window has no span to average -- so both are refusals,
    and each names the artefact key it would have filled.
    """
    with pytest.raises(FrozenBetaError) as excinfo:
        geometry_from_run_inputs(dict(RUN_INPUTS, **bad))

    message = str(excinfo.value)
    name = next(iter(bad))
    assert name in message, "the offending input is named"
    assert any(key in message for key in RUN_INPUT_TO_GEOMETRY_KEYS[name]), \
        "the artefact key the input feeds is named"


def test_the_translation_takes_its_inputs_positionally_and_has_no_defaults():
    """``geometry_from_run_inputs(inputs, /)``: no keyword, no omitted-argument path.

    A keyword form would invite ``geometry_from_run_inputs(h=..., n_sub=...)`` behind
    the one stated mapping; an omitted argument would need a default, and a defaulted
    geometry key would digest as though the run had stated it.
    """
    with pytest.raises(TypeError):
        geometry_from_run_inputs()
    with pytest.raises(TypeError):
        geometry_from_run_inputs(inputs=dict(RUN_INPUTS))
    assert geometry_from_run_inputs(dict(RUN_INPUTS))["h_m"] == 1.6e-3


# ---------------------------------------------------------------------------
# 15. Two inputs whose STATED form and PUBLISHED form are not the same number.  Both
# are pinned rather than smoothed over, because the fingerprint has no tolerance: a
# freeze published on the pre-registration's doubles is not matched by a run that
# states the same plane in millimetres, or at Run A's default 20 mm at all.
# ---------------------------------------------------------------------------
def test_run_as_default_load_plane_is_column_50_not_the_preregistered_55():
    """Run A loads at 20 mm => column 50; the pre-registration's lever is column 55.

    ``x_centroid_m`` matches the pre-registration exactly, but ``x_load_m`` does not:
    the published lever point is column 55 (22 mm), while Run A's default load sits at
    20 mm (column 50, ``--load-at-mm`` 20.0).  A freeze taken on ``GEOMETRY`` is
    therefore NOT the geometry of a default Run A, and this test says so instead of
    leaving it to be discovered by a refused graded block.
    """
    geometry = geometry_from_run_inputs(dict(RUN_INPUTS))

    assert geometry["x_centroid_m"] == GEOMETRY["x_centroid_m"] == X_C
    assert geometry["x_load_m"] == 0.02
    assert geometry["x_load_m"] != GEOMETRY["x_load_m"]
    assert geometry["load_column"] == 50
    assert GEOMETRY["load_column"] == 55

    differing = [key for key in REQUIRED_GEOMETRY_KEYS if geometry[key] != GEOMETRY[key]]
    assert differing == ["x_load_m", "load_column", "f0_hz"], (
        "the substrate, the cell, the window, the centroid and the step count agree; "
        "the lever's load plane and the tone are the stand-ins' own values")
    assert geometry_fingerprint(geometry) != geometry_fingerprint(GEOMETRY)


def test_the_preregistered_load_plane_is_one_ulp_above_22_millimetres():
    """``X_LOAD`` is the column product; ``22.0 * 1e-3`` is a different double.

    The published ``x_load_m`` is ``55 * (1.6e-3 / 4)`` = 0.022000000000000002, one ulp
    ABOVE the rounded literal 0.022 that a millimetre argument produces.  Both select
    column 55 -- ``0.022 / cell`` is 54.99999999999999, which rounds to 55 -- so the
    plane is the same to a micrometre, but the two mappings do NOT digest alike.  The
    translation is faithful: it reports the plane the run states, and it is the caller
    that must state the column product when the freeze was taken on it.
    """
    at_22_mm = geometry_from_run_inputs(dict(RUN_INPUTS, load_position_m=22.0 * 1e-3))
    on_the_column = geometry_from_run_inputs(dict(RUN_INPUTS, load_position_m=X_LOAD))

    assert on_the_column["x_load_m"] == X_LOAD == 55 * (1.6e-3 / 4)
    assert repr(on_the_column["x_load_m"]) == "0.022000000000000002"
    assert at_22_mm["x_load_m"] == 22.0e-3 == 0.022
    assert repr(at_22_mm["x_load_m"]) == "0.022"
    assert X_LOAD - 22.0e-3 == math.ulp(22.0e-3), "exactly one ulp apart"

    # the same column either way, so the ulp moves no plane ...
    assert at_22_mm["load_column"] == on_the_column["load_column"] == 55
    # ... but it does move the fingerprint, and by exactly that one key
    differing = [key for key in REQUIRED_GEOMETRY_KEYS
                 if at_22_mm[key] != on_the_column[key]]
    assert differing == ["x_load_m"]
    assert geometry_fingerprint(at_22_mm) != geometry_fingerprint(on_the_column)


# ---------------------------------------------------------------------------
# 15. Rule 26, turned on this file.  ``RUN_INPUTS`` restates the inputs of Run A;
# a restatement that silently stops describing the run is a hard-coded literal
# pretending to be an independent computation.  So it is tied to the run itself --
# the driver's own parser, its own ``build_kwargs``, its own
# ``frozen_geometry_inputs`` -- and no default is re-typed here.
# ---------------------------------------------------------------------------
RUN_BUILD_A_SCRIPT = (Path(__file__).resolve().parents[1]
                      / "evidence" / "termination" / "run_build_A.py")


def _run_build_a_module():
    """Import the driver by path, as ``tests/test_dr43_pulse_writer.py:61-80`` does.

    By path and not by package: ``run_build_A`` is a script, and loading the file
    reads ITS defaults instead of a copy of them.  Cheap -- its top-level imports
    are standard library only, and ``if __name__ == "__main__":`` keeps ``main()``
    from running on import.
    """
    evidence_dir = RUN_BUILD_A_SCRIPT.parent
    if str(evidence_dir) not in sys.path:
        sys.path.insert(0, str(evidence_dir))
    spec = importlib.util.spec_from_file_location("run_build_A_frozen_inputs",
                                                 RUN_BUILD_A_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("run_build_A_frozen_inputs", module)
    spec.loader.exec_module(module)
    return module


def test_the_restated_run_inputs_are_the_runers_own_defaults():
    """``RUN_INPUTS`` is the run at its defaults -- derived, then compared.

    The right-hand side is the run speaking for itself: ``build_parser()``
    (``run_build_A.py:4135``, built "so the driver's real defaults can be read
    without being restated") parsed with no argv, ``build_kwargs``
    (``run_build_A.py:2209``) assembling the dict the solver is handed, and
    ``frozen_geometry_inputs`` (``run_build_A.py:2543``) re-keying that dict for
    ``geometry_from_run_inputs``.  If the two disagree, the restatement has gone
    stale and the fix is ``RUN_INPUTS`` or the run's defaults -- never this
    assertion (Rule 26).

    One default is not on the command line, so it is repeated as the driver makes
    it rather than pasted: ``--load-ohm`` parses as ``None``
    (``run_build_A.py:4175``) and the load arm's value is resolved AFTER the parse
    by ``args.load_ohm = STRUCTURES[structure]["load_ohm"]``
    (``run_build_A.py:4455``), which is what ``build_kwargs`` reads
    (``run_build_A.py:2287``).  The same lookup, not the same number.
    """
    ra = _run_build_a_module()

    args = ra.build_parser().parse_args([])
    # Resolved after parsing, exactly as ``main`` does it (run_build_A.py:4455);
    # ``build_kwargs`` cannot read the parser's ``None`` (run_build_A.py:2287).
    args.load_ohm = ra.STRUCTURES[args.structure]["load_ohm"]

    as_run = ra.frozen_geometry_inputs(ra.build_kwargs(args))

    assert set(as_run) == set(RUN_INPUTS)
    differing = {key: (RUN_INPUTS[key], as_run[key])
                 for key in sorted(RUN_INPUTS) if RUN_INPUTS[key] != as_run[key]}
    assert differing == {}, (
        "RUN_INPUTS no longer describes the run at its own defaults "
        "(restated, run's): " + repr(differing))
    # ... and the freeze then sees one geometry, not two that happen to round alike.
    assert (geometry_fingerprint(geometry_from_run_inputs(as_run))
            == geometry_fingerprint(geometry_from_run_inputs(RUN_INPUTS)))
