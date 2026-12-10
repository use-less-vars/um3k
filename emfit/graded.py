"""The graded reflection record: one complex number, published as two numbers.

What "graded" means here
------------------------
This module builds the single graded quantity an artefact publishes as ``S11``.
The record it returns carries **one complex reflection**, obtained from **one
estimator** -- a two-wave station fit at a phase constant supplied by the
caller, :func:`emfit.ports.fit_at_fixed_beta` with ``n_wave=2`` -- moved to the
graded plane by :func:`emfit.ports.reflection_at_plane`.  ``beta`` is an input
of the record, not a fitted parameter: it is echoed in
``beta_used_rad_per_m`` together with ``beta_provenance``, so the reader always
knows which phase constant the graded number was de-embedded with and where it
came from.

The published pair is *derived from that one complex number and from nothing
else*.  ``magnitude`` is the modulus of ``gamma_graded`` and ``phase_deg`` is
its argument in degrees; both are read straight out of the same dictionary that
holds the graded complex value (see ``build_graded_record``), so it is
structurally impossible for the magnitude and the phase to come from different
estimators, different planes or different datasets.  A free-beta two-wave fit,
a one-wave station fit, a beta scan or any other estimator's answer belongs in
``diagnostics``, which is empty on construction and additive only: nothing
under it is ever graded, and nothing in it can reach ``magnitude`` or
``phase_deg``.

Field names are frozen: a pre-registration document locks them, so they are not
to be renamed or restructured.  A caller adds keys *inside* ``diagnostics`` and
nowhere else.
"""

from __future__ import annotations

import math

import numpy as np

from .ports import fit_at_fixed_beta, reflection_at_plane

__all__ = [
    "GRADED_ESTIMATOR_ID",
    "S11_GRADED_ROLE",
    "build_graded_record",
    "build_s11_graded_block",
]

#: Identity of the one estimator the graded record is allowed to hold: a
#: two-wave station fit at a caller-supplied (fixed) phase constant.
GRADED_ESTIMATOR_ID = "two_wave_fixed_beta"

#: Fewest stations the graded record will be built from.  A two-wave fit is
#: numerically possible on four; five leaves a residual with something to judge.
_MIN_STATIONS = 5

#: The role a freeze-dependent graded block states about itself, so a published
#: block cannot be read for the diagnostic single-wave one beside it.
S11_GRADED_ROLE = "GRADED - freeze-dependent"


def _reflection_fields(gamma: complex) -> dict:
    """One complex reflection as the record's four scalar fields.

    ``arg_deg`` lies in ``(-180, 180]``: the modulo is folded onto the half-open
    range, so a reflection exactly on the negative real axis reads ``+180``
    rather than ``-180``.
    """
    gamma = complex(gamma)
    abs_gamma = float(abs(gamma))
    arg_deg = float(math.degrees(math.atan2(gamma.imag, gamma.real)))
    if arg_deg <= -180.0:
        arg_deg = 180.0
    return {
        "re": float(gamma.real),
        "im": float(gamma.imag),
        "abs": abs_gamma,
        "arg_deg": arg_deg,
    }


def build_graded_record(z, v, *, beta, x_from, x_to, beta_provenance=None) -> dict:
    """Build the graded S11 record from station positions and phasors.

    ``z`` are the station positions [m] and ``v`` the complex phasors measured
    there.  ``beta`` is the phase constant [rad/m] the fit is made at -- supplied
    by the caller, never fitted here -- and ``beta_provenance`` is an opaque
    note saying where it came from (stored verbatim; ``None`` when unknown).
    The fit's reflection is obtained on the plane ``x_from`` [m] and moved to
    the graded plane ``x_to`` [m].

    ``magnitude`` and ``phase_deg`` are **aliases of the fields of
    ``gamma_graded``**: they are read out of that dictionary, not recomputed
    from the forward and backward amplitudes, not taken from a second fit and
    not de-embedded a second time.  A reader who wants to know what was graded
    can therefore look at exactly one complex number.

    The fit plane is honoured exactly: :func:`emfit.ports.fit_at_fixed_beta`
    refers ``gamma`` to the origin of the array it is handed, so the stations
    are shifted by ``x_from`` before the fit, which puts that origin on the
    plane this record names.  Because the shift only rescales the model's two
    columns by constants, the residual is untouched by it.

    Returns:
        A JSON-shaped ``dict`` with the pre-registered field names: ``estimator``,
        ``beta_used_rad_per_m``, ``beta_provenance``, ``fit_plane_m``,
        ``graded_plane_m``, ``gamma_fit_plane``, ``gamma_graded``,
        ``magnitude``, ``phase_deg``, ``fit`` and ``diagnostics``.

    Raises:
        ValueError: If ``beta`` is not finite and positive, if ``x_from`` or
            ``x_to`` is not finite, if fewer than five stations remain after
            flattening, or if any phasor in ``v`` is not finite.
    """
    z = np.asarray(z, dtype=float).ravel()
    v = np.asarray(v, dtype=complex).ravel()

    beta = float(beta)
    if not math.isfinite(beta) or beta <= 0.0:
        raise ValueError(
            f"beta must be finite and positive [rad/m], got {beta!r}")
    x_from = float(x_from)
    x_to = float(x_to)
    if not math.isfinite(x_from):
        raise ValueError(f"x_from must be finite [m], got {x_from!r}")
    if not math.isfinite(x_to):
        raise ValueError(f"x_to must be finite [m], got {x_to!r}")
    if z.size < _MIN_STATIONS:
        raise ValueError(
            f"a graded record needs at least {_MIN_STATIONS} stations, got "
            f"{z.size}")
    if not np.all(np.isfinite(v)):
        raise ValueError(
            "v must be finite: a non-finite station phasor carries no "
            "reflection coefficient")

    # The stations are shifted so that the fit's own reference plane -- the
    # origin of the array -- is the plane this record says it is.
    fit = fit_at_fixed_beta(z - x_from, v, beta, n_wave=2)

    gamma_fit_plane = _reflection_fields(fit.gamma)
    gamma_graded = _reflection_fields(
        reflection_at_plane(fit.gamma, beta, x_from, x_to))

    # The published pair, and the whole point of this module: the magnitude and
    # the phase ARE the graded complex number -- its modulus and its argument --
    # read out of the one dictionary that holds it.  Do not recompute them.
    magnitude = gamma_graded["abs"]
    phase_deg = gamma_graded["arg_deg"]

    return {
        "estimator": GRADED_ESTIMATOR_ID,
        "beta_used_rad_per_m": beta,
        "beta_provenance": beta_provenance,
        "fit_plane_m": x_from,
        "graded_plane_m": x_to,
        "gamma_fit_plane": gamma_fit_plane,
        "gamma_graded": gamma_graded,
        "magnitude": magnitude,
        "phase_deg": phase_deg,
        "fit": {
            "residual": float(fit.residual),
            "n_wave": int(fit.n_wave),
            "n_stations": int(fit.n_stations),
            "span_m": float(fit.span),
            "forward_abs": float(abs(fit.forward)),
            "backward_abs": float(abs(fit.backward)),
        },
        "diagnostics": {},
    }


def build_s11_graded_block(z, v, *, frozen, x_from, x_to,
                           provenance_extra=None) -> dict:
    """Wrap the graded record as the ``s11_graded`` block of a run artefact.

    The phase constant comes **only from the frozen artefact** ``frozen``
    (an :class:`emfit.frozen_beta.FrozenBeta`, read by
    :func:`emfit.frozen_beta.load_frozen_beta`): it is taken from
    ``frozen.beta_engine_rad_per_m`` and **never from the fit**, so no fit of
    the loaded data can choose the de-embedding it is graded with.  This
    function holds no numerics of its own -- ``z``, ``v``, ``x_from`` and
    ``x_to`` are handed to :func:`build_graded_record`, which does the fit and
    the de-embedding, and whose eleven frozen keys are returned unchanged
    under ``record``.

    ``provenance_extra`` is merged into the reported ``beta_provenance`` only;
    it cannot reach the fit.

    Returns:
        A JSON-able ``dict``: ``role`` (:data:`S11_GRADED_ROLE`), ``path`` and
        ``geometry_fingerprint`` of the artefact the beta was read from, its
        ``geometry``, the ``beta_provenance`` mapping, and ``record`` -- the
        :func:`build_graded_record` output, unmodified.
    """
    beta_provenance = {
        "source": ("frozen beta artefact (emfit.frozen_beta.load_frozen_beta); "
                   "never the fit"),
        "artefact_path": str(frozen.path),
        "geometry_fingerprint": str(frozen.geometry_fingerprint),
        "U_beta_P_rad_per_m": float(frozen.U_beta_P_rad_per_m),
        "artefact_provenance": dict(frozen.provenance),
    }
    if provenance_extra:
        beta_provenance.update(dict(provenance_extra))

    return {
        "role": S11_GRADED_ROLE,
        "path": str(frozen.path),
        "geometry_fingerprint": str(frozen.geometry_fingerprint),
        "geometry": dict(frozen.geometry),
        "beta_provenance": beta_provenance,
        "record": build_graded_record(
            z, v,
            beta=float(frozen.beta_engine_rad_per_m),
            x_from=x_from, x_to=x_to,
            beta_provenance=beta_provenance),
    }
