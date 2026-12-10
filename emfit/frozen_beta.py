"""The frozen phase constant: one beta, fixed once, refused if it is not there.

What is frozen here, and why
----------------------------
:mod:`emfit.graded` de-embeds a graded reflection at a phase constant supplied by
the caller.  The pre-registration fixes that constant -- ``beta_engine`` [rad/m] --
together with its uncertainty ``U_beta_P`` [rad/m], as the free two-wave fit of the
production load-free run, and fixes it **before any loaded result exists**.  After
that point ``beta_engine`` is used in exactly two places, the de-embedding and the
predicted port-plane phase, and it is **never refit per loaded check**: a beta fit
per loaded check would choose the de-embedding against the very data the check
grades, so the graded number would no longer be evidence.

This module is the code enforcement of that freeze.  One artefact, at one fixed
path (:data:`DEFAULT_FROZEN_BETA_PATH`), holds the number.  It is written once, by
:func:`write_frozen_beta`, from numbers the P1/P2/P3 controls produced; it is read
by :func:`load_frozen_beta`, which either returns the frozen value or raises.  There
is no default beta, no analytic fallback, no fitted substitute, no tolerance on the
geometry and no auto-created file: a loaded run that cannot find the artefact is
refused with :class:`MissingFrozenBetaError`, and a loaded run whose geometry is not
the geometry the freeze was taken on is refused with :class:`FrozenBetaError` naming
both fingerprints.  Refusing to run is the deliverable; a plausible-looking beta
standing in for a frozen one would be exactly the failure this file exists to
prevent.

The geometry is bound to the freeze by a contract and a digest
--------------------------------------------------------------
:data:`REQUIRED_GEOMETRY_KEYS` declares the EXACT key set a frozen geometry must
state -- substrate and strip, cell, step count, station window and count, the two
lever points, the load column and the frequency -- and :func:`load_frozen_beta`
refuses a geometry that is missing any of them or carries anything else.  It
contains nothing about the load state, because the load-free twin and the loaded run
must share one fingerprint (see the constant's own docstring: that is the trap).
:func:`geometry_fingerprint` then hashes a canonicalised copy of that mapping with
sha256.  A caller that supplies its geometry to :func:`load_frozen_beta` must match
the stored digest **exactly**: there is no "close enough", because a grid that
differs by one cell is a different dispersion and therefore a different phase
constant.  A caller that supplies no geometry triggers no digest comparison -- the
artefact is returned unchecked on that axis -- and that path is deliberate, not an
oversight.

Field names are frozen: a pre-registration document locks them, so they are not to
be renamed or restructured.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

__all__ = [
    "DEFAULT_FROZEN_BETA_PATH",
    "FROZEN_BETA_SCHEMA",
    "FrozenBeta",
    "FrozenBetaError",
    "MissingFrozenBetaError",
    "REQUIRED_GEOMETRY_KEYS",
    "build_frozen_beta_payload",
    "geometry_fingerprint",
    "load_frozen_beta",
    "write_frozen_beta",
]

#: Identity of the artefact layout.  A reader refuses any other value: a freeze
#: taken under a different schema is not the same declaration.
FROZEN_BETA_SCHEMA = "frozen_beta_engine/1"

#: The one place the frozen beta may live, derived from this file so that no
#: absolute path is baked in: ``<repo_root>/docs/prereg/frozen_beta_engine.json``.
DEFAULT_FROZEN_BETA_PATH = (
    Path(__file__).resolve().parents[1] / "docs" / "prereg" / "frozen_beta_engine.json"
)

#: The graded **lever** is not a module constant: it is read off the frozen artefact's
#: own stored geometry as the one-way distance ``x_load - x_c`` (station centroid to
#: load column) doubled, in the operand order of the pre-registration's generator,
#: ``tools/host/microstrip_load_prereg_numbers.py:524-529`` and ``:1025``:
#: ``X_C`` = 15.2 mm, ``X_LOAD = LOAD_COLUMNS[0] * CELL = 55 * (1.6e-3 / 4)``,
#: ``LEVER_FIT_TO_LOAD = X_LOAD - X_C`` and
#: ``DEG_PER_RAD_PER_M = degrees(1) * 2.0 * LEVER_FIT_TO_LOAD``.  A beta error
#: ``U_beta`` moves the graded phase by ``U_beta * that``; every consumer goes through
#: :attr:`FrozenBeta.phase_deg_per_m_per_rad_per_m`.  For the published geometry the
#: factor is 0.7792226013779199 deg per (rad/m), which IS ``math.degrees`` output and
#: sits 3 ulp ABOVE ``math.degrees(0.0136)`` = 0.7792226013779195.  The whole gap is the
#: operand: ``X_LOAD`` is one ulp above 0.022, so the lever is 0.013600000000000004 and
#: not 0.0136.  (The generator evaluates it in the order ``57.29577951308232 * 2.0 *
#: lever`` rather than ``degrees(2 * lever)``; here both orders land on the same
#: double, so the order is quoted for fidelity and is not a second cause.)  The
#: equality is pinned in the tests, not asserted here, so a drift is a test failure
#: with a name.

#: Length of a sha256 hex digest, used to sanity-check a stored fingerprint.
_SHA256_HEX_LEN = 64

#: The DECLARED key set of a frozen geometry: these eleven keys, and nothing else.
#:
#: The contract covers GEOMETRY + FREQUENCY + NUMERICAL CONFIGURATION only -- substrate
#: and strip (``h_m``, ``w_m``, ``eps_r``), the cell (``cell_m``), the numerical
#: configuration that produced the numbers (``n_steps``), the station window and count
#: (``station_window_m``, ``n_stations``), the two lever points (``x_centroid_m``,
#: ``x_load_m``, ``load_column``) and the frequency (``f0_hz``).  A geometry is refused
#: unless its key set is EXACTLY this: by :func:`_validate_geometry_contract` on load
#: (the stored geometry and the caller's expected one) and by
#: :func:`build_frozen_beta_payload` at WRITE time, so a writer can never produce an
#: artefact that every reader would refuse.
#:
#: It must contain NOTHING about the LOAD STATE -- no ``load_free``, no ``port_note``, no
#: description of a load of any kind (the lever points name a load PLANE; they do not
#: describe a load).  The load-free twin (P1) and the loaded graded run must share ONE
#: fingerprint: the freeze is taken on the twin and cited by the run it freezes for, so
#: hashing the load state would leave the twin unable to match that run -- the digests
#: would differ by exactly the thing the comparison exists to ignore.
#:
#: The spellings are the ARTEFACT's, deliberately, and not any upstream spelling:
#: ``n_steps`` is not the study kwarg ``nsteps``, and ``f0_hz`` is neither the study
#: kwarg ``f_target`` nor the run artefact's key ``f_hz``.  The mapping from a run's
#: inputs to these eleven names happens at ONE site -- the code that builds the payload
#: -- and nowhere else, so a spelling cannot be quietly hashed instead of translated.
REQUIRED_GEOMETRY_KEYS = ("h_m", "w_m", "eps_r", "cell_m", "n_steps", "station_window_m", "n_stations", "x_centroid_m", "x_load_m", "load_column", "f0_hz")


class FrozenBetaError(RuntimeError):
    """A frozen beta artefact exists in name only: it is unusable and refused.

    Raised for a malformed or inconsistent artefact, for a payload that does not
    state a real phase constant and a real uncertainty, for an overwrite of an
    existing freeze, and for a geometry that is not the geometry of the freeze.
    """


class MissingFrozenBetaError(FrozenBetaError):
    """The artefact is absent: a graded/loaded run is refused rather than guessed.

    This is the refusal the freeze exists for.  The artefact is produced only after
    the P1/P2/P3 controls; this loader never creates it, so a run that reaches this
    exception has no beta and must not proceed.
    """


#: Which frozen-geometry key(s) each INPUT of a run feeds -- the translation the
#: contract above demands happen at ONE site.
#:
#: The left column is the run's own spelling (millimetres, integer counts, the load's
#: position); the right column is the artefact's (the derived doubles the fingerprint
#: is taken over).  One input can feed more than one artefact key -- ``n_sub`` fixes
#: the cell, ``load_position_m`` fixes both the load plane and its column -- which is
#: exactly why the translation is written down instead of being implied: a key that
#: no input feeds would be a key the run cannot state.
RUN_INPUT_TO_GEOMETRY_KEYS = {
    "h": ("h_m",),
    "w_m": ("w_m",),
    "eps_r": ("eps_r",),
    "n_sub": ("cell_m",),
    "n_steps": ("n_steps",),
    "x_first": ("station_window_m", "x_centroid_m"),
    "x_last": ("station_window_m", "x_centroid_m"),
    "n_stations": ("n_stations", "x_centroid_m"),
    "load_position_m": ("x_load_m", "load_column"),
    "f0_hz": ("f0_hz",),
}


def _run_input(inputs: Mapping[str, Any], name: str) -> Any:
    """Read ``name`` out of a run's inputs, or refuse naming the key(s) it feeds.

    There is no default.  A geometry key the run did not state is refused, never
    filled in from a constant, because a filled-in value would digest as though the
    run had stated it.
    """
    if name not in inputs or inputs[name] is None:
        raise FrozenBetaError(
            f"the run states no {name!r}, which feeds the frozen geometry key(s) "
            f"{list(RUN_INPUT_TO_GEOMETRY_KEYS[name])}: those keys cannot be derived "
            f"from the run's inputs and are never defaulted, so the geometry is "
            f"refused rather than guessed")
    return inputs[name]


def geometry_from_run_inputs(inputs: Mapping[str, Any], /) -> dict:
    """Translate a run's own inputs into the frozen geometry, key for key.

    The returned mapping is exactly :data:`REQUIRED_GEOMETRY_KEYS` -- the eleven
    artefact names -- derived only from what the run states, and validated by
    :func:`_validate_geometry_contract` before it is returned, so it can never be a
    geometry that every reader would refuse.  The derived values are, each quoting
    the library line whose derivation it mirrors:

    * ``cell_m = h / n_sub`` -- ``emfit/studies.py:3129`` (``cell = float(h) / n_sub``)
    * ``station_window_m = [x_first, x_last]``, and ``x_centroid_m`` the mean of the
      ``n_stations`` positions ``wanted = np.linspace(float(x_first), float(x_last),
      n_stations)`` -- ``emfit/studies.py:3394``.  The library names no centroid; the
      mean of an arithmetic window is that window's midpoint in exact arithmetic, and
      the two are bit-identical at the published window (``10.4e-3``..``20.0e-3``, 9
      stations -> ``0.0152`` by either route), which is not claimed in general.
    * ``load_column = floor(load_position_m / cell_m + 0.5)`` -- ``emfit/studies.py:3230``
      (``ix_load = int(np.floor(float(load.position) / cell + 0.5))``), the column
      nearest the stated load plane.

    Those three are restated rather than imported because the translation has to be
    computable from a run's inputs alone, before and without a solve, and this function
    is the single site allowed to do it -- so it cites the derivation it mirrors instead
    of inventing a convention.

    ``f0_hz`` is taken AS STATED, and that is forced rather than preferred: the
    analysed tone is snapped to a bin of the record length (``emfit/studies.py:2622``,
    ``f0 = max(1, int(round(float(f_target) * span))) / span``), and the record length is
    ``n_steps * dt`` -- so a snapped tone would differ between the P1 2400-step run and
    the P3 4800-step run, two runs that must share ONE frozen geometry, since
    ``n_steps`` is itself one of the eleven frozen keys.  A freeze bound to a snapped
    tone therefore could not cover both rungs, so the frozen ``f0_hz`` is the tone the
    run ASKS FOR, which is what ``frozen_geometry_inputs`` passes.  Nothing is binned,
    snapped or fitted here.

    Args:
        inputs: The run's inputs, positionally only, keyed by the names of
            :data:`RUN_INPUT_TO_GEOMETRY_KEYS` (``h``, ``w_m``, ``eps_r``, ``n_sub``,
            ``n_steps``, ``x_first``, ``x_last``, ``n_stations``,
            ``load_position_m``, ``f0_hz``).

    Returns:
        The eleven-key geometry, ready to be passed as ``geometry=`` to
        :func:`load_frozen_beta` or as ``geometry=`` to
        :func:`build_frozen_beta_payload`.

    Raises:
        FrozenBetaError: If any input is missing (the message names the input and
            the artefact key(s) it feeds), if ``n_sub``/``h`` do not make a finite
            positive cell, or if ``n_stations < 2`` (a mean of one station is not a
            window).
    """
    h_m = float(_run_input(inputs, "h"))
    w_m = float(_run_input(inputs, "w_m"))
    eps_r = float(_run_input(inputs, "eps_r"))
    n_sub = int(_run_input(inputs, "n_sub"))
    n_steps = int(_run_input(inputs, "n_steps"))
    x_first = float(_run_input(inputs, "x_first"))
    x_last = float(_run_input(inputs, "x_last"))
    n_stations = int(_run_input(inputs, "n_stations"))
    load_position_m = float(_run_input(inputs, "load_position_m"))
    f0_hz = float(_run_input(inputs, "f0_hz"))

    if n_sub < 1:
        raise FrozenBetaError(
            f"the run states n_sub = {n_sub}, which feeds the frozen geometry key "
            f"'cell_m': cell_m = h / n_sub needs a positive substrate count")
    cell_m = h_m / n_sub
    if not math.isfinite(cell_m) or cell_m <= 0.0:
        raise FrozenBetaError(
            f"the run's h = {h_m!r} and n_sub = {n_sub} give cell_m = {cell_m!r}, "
            f"which is not a finite positive cell: the frozen geometry keys 'h_m' "
            f"and 'cell_m' cannot be stated, so the geometry is refused")
    if n_stations < 2:
        raise FrozenBetaError(
            f"the run states n_stations = {n_stations}, which feeds the frozen "
            f"geometry keys ['n_stations', 'x_centroid_m']: a station window needs at "
            f"least two stations for a centroid")
    if not math.isfinite(load_position_m):
        raise FrozenBetaError(
            f"the run states load_position_m = {load_position_m!r}, which feeds the "
            f"frozen geometry keys ['x_load_m', 'load_column']: a non-finite load "
            f"plane cannot be frozen")

    span = x_last - x_first
    stations = [x_first + index * span / (n_stations - 1)
                for index in range(n_stations)]
    x_centroid_m = sum(stations) / n_stations
    load_column = int(math.floor(load_position_m / cell_m + 0.5))

    geometry = {
        "h_m": h_m,
        "w_m": w_m,
        "eps_r": eps_r,
        "cell_m": cell_m,
        "n_steps": n_steps,
        "station_window_m": [x_first, x_last],
        "n_stations": n_stations,
        "x_centroid_m": x_centroid_m,
        "x_load_m": load_position_m,
        "load_column": load_column,
        "f0_hz": f0_hz,
    }
    # The derived mapping is held to the same declared contract as a stored one:
    # a translation that states the wrong key set is refused here, at the one site
    # that translates, rather than by every reader afterwards.
    _validate_geometry_contract(
        geometry, "the geometry derived from this run's inputs")
    return geometry


def _canonicalise(value: Any, where: str) -> Any:
    """Return ``value`` in the digest form: floats as their ``repr``, keys kept.

    ``bool`` is checked before ``int`` so that ``True`` never becomes ``1``.  A
    numpy scalar is converted to its Python type first, so ``np.float64(0.5)`` and
    ``0.5`` digest identically.  A string passes through unchanged, which is what
    makes the canonicalised form -- the form the digest is taken over -- digest to
    the same value as the geometry it was made from.  Anything else raises
    :class:`FrozenBetaError`
    naming ``where`` and the offending type, because a digest taken over a value
    that has no canonical form would not be a digest of anything.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return repr(float(value))
    if isinstance(value, float):
        return repr(float(value))
    if isinstance(value, int):
        return int(value)
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        canonical: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise FrozenBetaError(
                    f"geometry field {where!r} has a non-string key "
                    f"{key!r} of type {type(key).__name__}: a digest needs string keys")
            canonical[key] = _canonicalise(item, f"{where}.{key}")
        return canonical
    if isinstance(value, (list, tuple)):
        return [_canonicalise(item, f"{where}[{index}]")
                for index, item in enumerate(value)]
    raise FrozenBetaError(
        f"geometry field {where!r} has unsupported type {type(value).__name__}: "
        f"a digest is taken over numbers, booleans, strings, sequences and mappings "
        f"only, so this geometry cannot be fingerprinted")


def _native(value: Any) -> Any:
    """Return ``value`` as plain Python types: numbers stay numbers, tuples become lists.

    Used for the geometry the artefact *stores*, which a human has to read: a
    ``np.float64(0.4e-3)`` is stored as ``0.0004`` and never as the ``"0.0004"``
    string the digest is taken over.  Mappings and sequences are copied -- not
    aliased from the caller's mapping -- and numpy scalars become their Python type,
    so the copy is JSON-serialisable and independent of the mapping it came from.
    """
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, Mapping):
        return {key: _native(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_native(item) for item in value]
    return value


def geometry_fingerprint(fields: Mapping[str, Any]) -> str:
    """Return the sha256 hex digest of a geometry mapping, as lowercase hex.

    The digest is over ``json.dumps(canonical, sort_keys=True,
    separators=(",", ":"), ensure_ascii=False)`` in UTF-8, where ``canonical`` is
    :func:`_canonicalise` of ``fields``.  Sorting the keys makes the digest
    independent of insertion order; floats enter as ``repr(float(v))`` and ints stay
    ints, so ``1`` (int) and ``1.0`` (float) MAY differ -- deliberately, since the
    two are different geometry statements.

    The digest is taken over ``fields`` as given: the required key set is declared in
    :data:`REQUIRED_GEOMETRY_KEYS` and enforced by :func:`load_frozen_beta` (on the
    stored geometry and on the caller's expected geometry), not here, so this function
    stays a pure digest that can fingerprint any mapping.

    Raises:
        FrozenBetaError: If ``fields`` is not a mapping, is empty, or holds a value
            with no canonical form (the message names the key and the type).  An
            empty geometry cannot be compared against, so it is refused rather than
            digested into a constant.
    """
    if not isinstance(fields, Mapping):
        raise FrozenBetaError(
            f"geometry must be a mapping of field names to values, got "
            f"{type(fields).__name__}")
    if not fields:
        raise FrozenBetaError(
            "geometry is empty: an empty geometry cannot be compared against, so it "
            "is refused rather than digested into a constant")
    canonical = _canonicalise(fields, "geometry")
    text = json.dumps(
        canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _validate_geometry_contract(geometry: Any, where: str) -> None:
    """Refuse a geometry that is not exactly the declared contract, by key.

    A mapping is refused when it is missing any key of
    :data:`REQUIRED_GEOMETRY_KEYS` or carries one that is not in it.  Both failures
    name the offending keys, because both weaken the same comparison: a missing key
    drops out of the digest, and an unexpected one is a typo that would otherwise be
    hashed without ever being checked against the contract.

    Raises:
        FrozenBetaError: If ``geometry`` is not a mapping, or its key set is not
            exactly :data:`REQUIRED_GEOMETRY_KEYS`.
    """
    if not isinstance(geometry, Mapping):
        raise FrozenBetaError(
            f"{where} must be a mapping of geometry fields, got "
            f"{type(geometry).__name__}: the freeze is bound to the declared key set "
            f"{list(REQUIRED_GEOMETRY_KEYS)}, so it is refused")

    missing = [key for key in REQUIRED_GEOMETRY_KEYS if key not in geometry]
    if missing:
        raise FrozenBetaError(
            f"{where} is missing required geometry key(s) {missing}: the declared "
            f"contract is {list(REQUIRED_GEOMETRY_KEYS)}, and a geometry that does not "
            f"state all of them cannot be compared against, so it is refused")

    unexpected = sorted(key for key in geometry if key not in REQUIRED_GEOMETRY_KEYS)
    if unexpected:
        raise FrozenBetaError(
            f"{where} carries unexpected geometry key(s) {unexpected}: the declared "
            f"contract is {list(REQUIRED_GEOMETRY_KEYS)}. An unknown key is refused "
            f"rather than ignored -- a typo'd key would otherwise silently drop out of "
            f"the comparison and weaken it.")


def _differing_geometry_keys(stored: Any, expected: Any) -> list[str]:
    """Name every required key on which ``stored`` and ``expected`` disagree.

    Values are compared in their canonical (digest) form, so a disagreement here is
    exactly a disagreement the fingerprint saw: ``1`` (int) and ``1.0`` (float) are
    reported as different, as they are in the digest.  Both sides must already have
    passed :func:`_validate_geometry_contract`; the returned strings carry the two
    values, not only the digests, so a refusal says what actually moved.
    """
    differences: list[str] = []
    for key in REQUIRED_GEOMETRY_KEYS:
        if key not in stored or key not in expected:
            continue  # refused by the contract check before this is reached
        if _canonicalise(stored[key], f"geometry.{key}") != \
                _canonicalise(expected[key], f"geometry.{key}"):
            differences.append(f"{key!r} (frozen {stored[key]!r}, expected {expected[key]!r})")
    return differences


def _required_positive(value: Any, name: str) -> float:
    """Return ``value`` as a finite, strictly positive float, or refuse.

    Used for ``beta_engine`` and for ``U_beta_P``: a zero or negative uncertainty is
    not an uncertainty, and a missing number is never defaulted, so both are refused
    by name rather than substituted.
    """
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise FrozenBetaError(
            f"{name} must be a number, got {value!r} of type {type(value).__name__}: "
            f"it is never defaulted") from None
    if not math.isfinite(number):
        raise FrozenBetaError(f"{name} must be finite [rad/m], got {number!r}")
    if number <= 0.0:
        raise FrozenBetaError(
            f"{name} must be strictly positive [rad/m], got {number!r}: a zero or "
            f"negative value is not a real phase constant and not an uncertainty")
    return number


def _optional_finite(value: Any, name: str) -> float | None:
    """Return ``value`` as a finite float, ``None`` when not supplied, or refuse."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise FrozenBetaError(
            f"{name} must be a number or None, got {value!r} of type "
            f"{type(value).__name__}") from None
    if not math.isfinite(number):
        raise FrozenBetaError(f"{name} must be finite when supplied, got {number!r}")
    return number


def _string_mapping(value: Any, name: str) -> dict:
    """Return a copied ``str -> str`` mapping, refusing anything else or empty."""
    if not isinstance(value, Mapping):
        raise FrozenBetaError(
            f"{name} must be a non-empty mapping of strings, got "
            f"{type(value).__name__}")
    if not value:
        raise FrozenBetaError(
            f"{name} is empty: a freeze with no stated origin cannot be audited, so "
            f"it is refused")
    copied: dict[str, str] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not isinstance(item, str):
            raise FrozenBetaError(
                f"{name} must map strings to strings, got key {key!r} "
                f"({type(key).__name__}) -> {item!r} ({type(item).__name__})")
        copied[key] = item
    return copied


def build_frozen_beta_payload(
    *,
    beta_engine_rad_per_m: float,
    U_beta_P_rad_per_m: float,
    sigma_beta_rad_per_m: float | None = None,
    beta_P1_rad_per_m: float | None = None,
    beta_P3_rad_per_m: float | None = None,
    F_P: float | None = None,
    U_phase_repeat_deg: float | None = None,
    provenance: Mapping[str, str],
    geometry: Mapping[str, Any],
) -> dict:
    """Validate the frozen numbers and return the JSON-shaped artefact payload.

    ``beta_engine_rad_per_m`` and ``U_beta_P_rad_per_m`` are required and must be
    finite and strictly positive; they are never defaulted.  The optional fields are
    stored as ``None`` when not supplied and must be finite when they are;
    ``F_P`` must also lie in ``[0, 1)``, being a load-free ``|Gamma|``.
    ``provenance`` must be a non-empty mapping of strings (where the numbers came
    from: the P1/P2/P3 controls) and ``geometry`` a non-empty mapping of the frozen
    configuration, which is digested into ``geometry_fingerprint``.  The digest
    covers the *canonical* form of the geometry (floats as their ``repr`` strings,
    see :func:`geometry_fingerprint`), while the stored ``geometry`` is a detached
    copy in plain Python types -- floats stay JSON numbers -- because the frozen
    artefact is a document a human and a reviewer read, and a number rendered as
    text would misrepresent it as a string.  :func:`load_frozen_beta` re-canonicalises
    the geometry it reads back and refuses the artefact unless that digest equals the
    published one, so the two forms cannot drift apart unseen.

    Raises:
        FrozenBetaError: On any missing, non-numeric, non-finite, non-positive or
            out-of-range value, on an empty ``provenance`` or ``geometry``, on a
            geometry whose key set is not exactly
            :data:`REQUIRED_GEOMETRY_KEYS`, and on a geometry value that has no
            canonical form.
    """
    beta_engine = _required_positive(beta_engine_rad_per_m, "beta_engine_rad_per_m")
    u_beta = _required_positive(U_beta_P_rad_per_m, "U_beta_P_rad_per_m")

    f_p = _optional_finite(F_P, "F_P")
    if f_p is not None and not (0.0 <= f_p < 1.0):
        raise FrozenBetaError(
            f"F_P must lie in [0, 1) when supplied -- it is a load-free |Gamma| -- "
            f"got {f_p!r}")

    if not isinstance(geometry, Mapping):
        raise FrozenBetaError(
            f"geometry must be a non-empty mapping, got {type(geometry).__name__}")
    if not geometry:
        raise FrozenBetaError(
            "geometry is empty: the freeze would bind to no configuration, so it is "
            "refused")

    # FAIL CLOSED AT WRITE TIME.  The same contract every reader enforces is enforced
    # here, so a writer cannot produce an artefact that loading would refuse: a
    # geometry that is not exactly the declared key set is refused now, by key, rather
    # than written out and rejected by the first reader.
    _validate_geometry_contract(geometry, "the geometry to be frozen")

    # Digest next: it validates the VALUES (a value with no canonical form is refused
    # there, by key and by type) and publishes the digest of the canonical form, which
    # is not the form stored below.
    fingerprint = geometry_fingerprint(geometry)
    stored_geometry = _native(geometry)

    return {
        "schema": FROZEN_BETA_SCHEMA,
        "frozen": True,
        "beta_engine_rad_per_m": beta_engine,
        "U_beta_P_rad_per_m": u_beta,
        "sigma_beta_rad_per_m": _optional_finite(
            sigma_beta_rad_per_m, "sigma_beta_rad_per_m"),
        "beta_P1_rad_per_m": _optional_finite(
            beta_P1_rad_per_m, "beta_P1_rad_per_m"),
        "beta_P3_rad_per_m": _optional_finite(
            beta_P3_rad_per_m, "beta_P3_rad_per_m"),
        "F_P": f_p,
        "U_phase_repeat_deg": _optional_finite(
            U_phase_repeat_deg, "U_phase_repeat_deg"),
        "provenance": _string_mapping(provenance, "provenance"),
        "geometry": stored_geometry,
        "geometry_fingerprint": fingerprint,
    }


def write_frozen_beta(path=None, *, overwrite=False, **payload_kwargs) -> dict:
    """Freeze the numbers once: write the artefact and return the payload written.

    The payload comes from :func:`build_frozen_beta_payload` -- so the geometry
    contract (:data:`REQUIRED_GEOMETRY_KEYS`) is enforced here too, at write time, since
    a refusal there happens before anything is written -- and is written as UTF-8
    JSON with ``indent=2`` and sorted keys plus a trailing newline, so the file is
    diffable and its bytes are a function of its contents only.  Missing parent
    directories are created; an existing artefact is **not** replaced.

    Args:
        path: Target file; defaults to :data:`DEFAULT_FROZEN_BETA_PATH`.
        overwrite: Replace an existing artefact.  Only for a freeze that was never
            valid -- a freeze is not re-taken because a later run disliked it.
        **payload_kwargs: Passed to :func:`build_frozen_beta_payload`.

    Raises:
        FrozenBetaError: If the target exists and ``overwrite`` is not ``True`` (the
            message names the path and says a freeze is not re-taken), or if the
            payload is refused.
    """
    target = Path(DEFAULT_FROZEN_BETA_PATH if path is None else path)
    if target.exists() and not overwrite:
        raise FrozenBetaError(
            f"a frozen beta artefact already exists at {target}: a freeze is not "
            f"re-taken, so it is not overwritten. Pass overwrite=True only to replace "
            f"a freeze that was never valid.")
    payload = build_frozen_beta_payload(**payload_kwargs)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    target.write_text(text, encoding="utf-8")
    return payload


@dataclass(frozen=True)
class FrozenBeta:
    """The frozen phase constant and its published uncertainty.

    ``beta_engine_rad_per_m`` is the one phase constant a graded reflection may be
    de-embedded with; ``U_beta_P_rad_per_m`` is its uncertainty.  ``geometry`` is the
    stored geometry the freeze was taken on, which is what the phase lever is read
    off.  ``path`` is where the artefact was read from and ``raw`` the payload exactly
    as parsed, so a run can cite both.
    """

    beta_engine_rad_per_m: float
    U_beta_P_rad_per_m: float
    sigma_beta_rad_per_m: float | None
    beta_P1_rad_per_m: float | None
    beta_P3_rad_per_m: float | None
    F_P: float | None
    U_phase_repeat_deg: float | None
    geometry_fingerprint: str
    geometry: dict
    provenance: dict
    path: str
    raw: dict

    @property
    def phase_deg_per_m_per_rad_per_m(self) -> float:
        """Phase lever [deg per (rad/m)]: ``degrees(1) * 2.0 * (x_load - x_c)``.

        The lever is derived from this artefact's own stored geometry -- the one-way
        distance ``x_load_m - x_centroid_m``, station centroid to load column,
        doubled -- in the operand order of the pre-registration's generator
        (``tools/host/microstrip_load_prereg_numbers.py:1025``), so a beta error
        ``U_beta`` moves the graded phase by ``U_beta * this`` degrees.  For the
        published geometry (``x_load_m = 55 * (1.6e-3 / 4)``, ``x_centroid_m =
        0.0152``) that is 0.7792226013779199, which IS ``math.degrees`` output and 3
        ulp ABOVE ``math.degrees(0.0136)`` = 0.7792226013779195; the whole gap is the
        operand, ``X_LOAD`` being one ulp above 0.022 (lever 0.013600000000000004, not
        0.0136), evaluated in the generator's order ``57.29577951308232 * 2.0 *
        lever``.  Nothing is hard-coded: a freeze taken on another geometry yields
        that geometry's lever.  Read-only: the lever is a property of the frozen
        configuration, not a knob a caller may set.
        """
        try:
            x_load_m = self.geometry["x_load_m"]
            x_centroid_m = self.geometry["x_centroid_m"]
        except KeyError as absent:
            raise FrozenBetaError(
                f"frozen beta at {self.path} carries no geometry key "
                f"{absent.args[0]!r}: the phase lever is read off 'x_load_m' and "
                f"'x_centroid_m', so this artefact states no lever and the run is "
                f"refused") from None
        return math.degrees(1.0) * 2.0 * (x_load_m - x_centroid_m)


def _artefact_positive(raw: Mapping[str, Any], name: str, path: Path) -> float:
    """Read a required positive number out of a parsed artefact, or refuse."""
    if name not in raw:
        raise FrozenBetaError(
            f"frozen beta artefact at {path} carries no {name!r}: the freeze is "
            f"incomplete and a loaded run is refused")
    return _required_positive(raw[name], f"{name} in {path}")


def _artefact_optional(raw: Mapping[str, Any], name: str, path: Path) -> float | None:
    """Read an optional number out of a parsed artefact, ``None`` when absent."""
    if name not in raw or raw[name] is None:
        return None
    return _optional_finite(raw[name], f"{name} in {path}")


def load_frozen_beta(path=None, *, geometry=None) -> FrozenBeta:
    """Load the frozen phase constant, refusing anything that is not a real freeze.

    With ``geometry`` supplied, the caller's :func:`geometry_fingerprint` must equal
    the stored digest **exactly**; with ``geometry`` omitted there is no comparison
    and the artefact is returned unchecked (the deliberate "unchecked" path).  The
    file is read and never written, created or touched.

    Args:
        path: Artefact to read; defaults to :data:`DEFAULT_FROZEN_BETA_PATH`.
        geometry: The geometry the caller is about to run, to be matched against the
            geometry the freeze was taken on.

    Returns:
        The frozen values, the fingerprint, the provenance, the path and the raw
        payload.

    Raises:
        MissingFrozenBetaError: If the artefact does not exist.  This is the refusal
            of a graded/loaded run: the artefact is produced only after the P1/P2/P3
            controls and is never created here.
        FrozenBetaError: If the artefact is unreadable or not valid JSON, is not a
            JSON object, has no ``schema`` or a different one, has ``frozen`` that is
            not the boolean ``True``, lacks a finite and strictly positive
            ``beta_engine_rad_per_m`` or ``U_beta_P_rad_per_m``, or lacks a
            non-empty/self-consistent ``geometry_fingerprint``; or if ``geometry`` was
            supplied and its digest differs (the message names both digests).
    """
    target = Path(DEFAULT_FROZEN_BETA_PATH if path is None else path)
    if not target.exists():
        raise MissingFrozenBetaError(
            f"no frozen beta artefact at {target}: a graded/loaded run is refused "
            f"because beta_engine was never frozen. The artefact is produced only "
            f"after the P1/P2/P3 controls; it is not created here and no fitted or "
            f"analytic beta stands in for it.")

    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise FrozenBetaError(
            f"frozen beta artefact at {target} is unreadable: {exc}") from exc
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise FrozenBetaError(
            f"frozen beta artefact at {target} is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise FrozenBetaError(
            f"frozen beta artefact at {target} must be a JSON object, got "
            f"{type(raw).__name__}")

    if "schema" not in raw:
        raise FrozenBetaError(
            f"frozen beta artefact at {target} carries no 'schema': the layout of "
            f"the freeze cannot be identified, so it is refused")
    if raw["schema"] != FROZEN_BETA_SCHEMA:
        raise FrozenBetaError(
            f"frozen beta artefact at {target} declares schema {raw['schema']!r}, "
            f"this code reads {FROZEN_BETA_SCHEMA!r}: schema drift is refused, since a "
            f"freeze taken under another layout is not the same declaration")

    frozen = raw.get("frozen")
    if frozen is not True:
        raise FrozenBetaError(
            f"frozen beta artefact at {target} has 'frozen' = {frozen!r} "
            f"({type(frozen).__name__}), not the boolean True: a value that only "
            f"looks frozen is not a freeze, so the run is refused")

    beta_engine = _artefact_positive(raw, "beta_engine_rad_per_m", target)
    u_beta = _artefact_positive(raw, "U_beta_P_rad_per_m", target)

    stored = raw.get("geometry_fingerprint")
    if not isinstance(stored, str) or not stored.strip():
        raise FrozenBetaError(
            f"frozen beta artefact at {target} carries no usable "
            f"'geometry_fingerprint' (got {stored!r}): the freeze would not be bound "
            f"to a geometry, so it is refused")
    if len(stored) != _SHA256_HEX_LEN or any(c not in "0123456789abcdef" for c in stored):
        raise FrozenBetaError(
            f"frozen beta artefact at {target} carries geometry_fingerprint "
            f"{stored!r}, which is not a lowercase sha256 hex digest")

    # The stored geometry must be the DECLARED geometry: a digest over a mapping that
    # names nothing can be matched by a mapping that names nothing, so the key set is
    # checked here and not left to the digest to imply.
    stored_geometry = raw.get("geometry")
    _validate_geometry_contract(stored_geometry, f"the geometry stored in {target}")

    # Self-consistency of the artefact itself, independent of any caller: the
    # published digest must be the digest of the geometry it is published with.
    recomputed = geometry_fingerprint(stored_geometry)
    if recomputed != stored:
        raise FrozenBetaError(
            f"frozen beta artefact at {target} is inconsistent: it publishes "
            f"geometry_fingerprint {stored!r} beside a geometry whose digest is "
            f"{recomputed!r}. One of the two was edited after the freeze, so the "
            f"artefact is refused.")

    if geometry is not None:
        # The EXPECTED geometry is held to the same contract as the frozen one: an
        # expected geometry that states fewer keys would otherwise be compared on a
        # subset and could pass against a freeze taken on a different configuration.
        _validate_geometry_contract(geometry, "the caller's expected geometry")
        computed = geometry_fingerprint(geometry)
        if computed != stored:
            differing = "; ".join(_differing_geometry_keys(stored_geometry, geometry))
            raise FrozenBetaError(
                f"frozen beta at {target} belongs to a different geometry: its "
                f"geometry_fingerprint is {stored!r} but the expected geometry digests "
                f"to {computed!r}. The required keys that differ are: "
                f"{differing or 'none named individually, so the disagreement is in the '}"
                f"{'key set or in a value no required key holds'}. "
                f"A loaded run against this geometry is refused -- a difference in ANY "
                f"required key is a refusal, not a warning: there is no tolerance and "
                f"no partial match, because a grid that differs by a cell carries a "
                f"different phase constant.")

    return FrozenBeta(
        beta_engine_rad_per_m=beta_engine,
        U_beta_P_rad_per_m=u_beta,
        sigma_beta_rad_per_m=_artefact_optional(
            raw, "sigma_beta_rad_per_m", target),
        beta_P1_rad_per_m=_artefact_optional(raw, "beta_P1_rad_per_m", target),
        beta_P3_rad_per_m=_artefact_optional(raw, "beta_P3_rad_per_m", target),
        F_P=_artefact_optional(raw, "F_P", target),
        U_phase_repeat_deg=_artefact_optional(raw, "U_phase_repeat_deg", target),
        geometry_fingerprint=stored,
        geometry=dict(stored_geometry),
        provenance=dict(raw.get("provenance") or {}),
        path=str(target),
        raw=raw,
    )
