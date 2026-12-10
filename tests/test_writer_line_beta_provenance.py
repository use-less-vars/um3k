"""The writer's ``line`` block: which fit beta and which uncertainty it quotes.

Two numbers in ``evidence/termination/run_build_A.py``'s ``line`` block are the
prereg's frozen inputs -- ``beta`` from the two-wave fit and ``sigma_beta`` from
the curvature estimate -- and neither is a field of ``MicrostripWave``, so the
record has to say where it read each one.  Both artefact writers (the loaded one
and the one ``twin_artefact`` builds) therefore emit four keys:

    line.beta_two_wave        the two-wave fit's beta, or "ABSENT"
    line.beta_two_wave_basis  BETA_TWO_WAVE_BASIS
    line.sigma_beta           sigma_beta_of(record)
    line.sigma_beta_basis     SIGMA_BETA_BASIS

What is asserted here: (a) ``sigma_beta_of`` reads ``station_fit.sigma_beta``
and turns every absence -- no fit, a None, a nan -- into ``None`` instead of
raising or writing a bare ``NaN``; (b) the twin record's ``line`` block carries
all four keys, the two basis strings are the module constants themselves (not
copies that could drift), and ``beta_two_wave`` is the twin's own number; (c)
the superseded ``sigma_beta_from_curvature`` entry is gone from that block; (d)
the basis strings name the estimators they are about -- ``fit_beta`` with
``n_wave=2`` for beta, ``sigma_beta_from_curvature`` for the uncertainty -- so a
record that started quoting ``loss_fit_two`` would fail here.

NOT asserted: the same four keys on the LOADED record.  That ``line`` block is
built inline inside ``main()`` (``run_build_A.py:5158``) with no extracted
builder, so reaching it means parsing argv and running the FDTD solve; there is
no cheap stub of the seam because there is no seam.  The twin path is asserted
instead, and it is the same expression written twice in one file, so the twin's
block is the comparable evidence.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

_MODULE_PATH = (Path(__file__).resolve().parents[1]
                / "evidence" / "termination" / "run_build_A.py")


def _load_run_build_a():
    """Import ``evidence/termination/run_build_A.py`` from its path."""
    spec = importlib.util.spec_from_file_location(
        "run_build_A_line_beta", _MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run_build_A = _load_run_build_a()

# The same synthetic line ``test_writer_station_phasors.py`` builds: beta from
# 5 GHz on an effective index near 2.5, eight stations over 15.4 mm, A the
# forward wave and B the reflected one.  No solver is involved anywhere below.
BETA = 2.0 * np.pi * 5.0e9 / 2.0e8
X_M = np.array([1.0, 3.2, 5.4, 7.6, 9.8, 12.0, 14.2, 16.4]) * 1e-3
A = 0.73 + 0.11j
B = 0.21 - 0.34j
Z0 = 47.5 + 1.8j

#: Deliberately NOT equal to ``beta``: ``line.beta`` and ``line.beta_two_wave``
#: are two keys quoting two fits, so a writer that copied one into the other
#: would still pass a fixture where they happened to agree.
BETA_TWO_WAVE = BETA * 1.001
SIGMA_BETA = 1.234

#: The arguments the twin's record describes.  Only the keys ``describe_kwargs``
#: and ``pml_metadata`` read are present, at the values the Run A line uses
#: (h 1.6 mm / n_sub 4 = the 0.4 mm cell, six PML columns).
TWIN_KWARGS = {
    "h": 1.6e-3, "n_sub": 4, "n_air": 3, "n_top": 2, "n_clean": 1,
    "n_line": 54, "n_pml": 6, "nsteps": 100, "excite": "cw",
}


def _twin(*, sigma_beta=SIGMA_BETA, beta_two_wave=BETA_TWO_WAVE):
    """A load-free ``MicrostripWave``-shaped stand-in for ``twin_artefact``."""
    u = X_M - X_M[0]
    fwd = A * np.exp(-1j * BETA * u)
    bwd = B * np.exp(1j * BETA * u)
    return SimpleNamespace(
        station_x=X_M,
        v_stations=fwd + bwd,
        i_stations=fwd / Z0 - bwd / Z0,
        beta=BETA,
        beta_model=BETA * 0.99,
        beta_two_wave=beta_two_wave,
        station_fit=SimpleNamespace(beta=BETA, sigma_beta=sigma_beta),
        z0=Z0,
        eps_eff=2.5,
        eps_eff_model=2.4,
        gamma=0.01 + 1j * BETA,
        loss_fit=None,
        loss_fit_two=None,
        s21=0.9 + 0.1j,
        s21_raw=0.9 + 0.1j,
        gamma_port=0.05 - 0.2j,
        s21_planes=[1.0e-3, 16.4e-3],
        s21_plane_index=None,
        s21_provenance=None,
        deembed_distance=1.0e-3,
        loaded_without_reference=False,
        geometry={
            "cell": 0.4e-3, "nx": 62, "ny": 10, "nz": 8, "loads": [],
            "station_cells": [3, 8, 13, 18, 23, 28, 33, 50],
            "station_fit_cells": [3, 8, 13, 18, 23, 28, 33],
            "station_fit_n": 7, "load_station_excluded": True,
            "s21_plane_index": None, "s21_plane_requested": None,
        },
        summary=lambda: "twin summary",
    )


def _twin_line(twin):
    """The ``line`` block of the twin record ``twin_artefact`` builds."""
    reference = SimpleNamespace(station_x=X_M,
                                gamma=0.01 + 1j * BETA,
                                zc=Z0)
    artefact = run_build_A.twin_artefact(
        twin, reference,
        twin_kwargs=dict(TWIN_KWARGS),
        meta={"label": "A"},
        loaded_path=Path("/tmp/build_A_50ohm_v3.json"),
        artefact_path=Path("/tmp/build_A_50ohm_v3_twin.json"),
        wall_s=1.0, peak_mb=2.0)
    return artefact["line"]


def test_sigma_beta_of_reads_the_station_fits_sigma_beta():
    record = SimpleNamespace(station_fit=SimpleNamespace(sigma_beta=1.234))
    assert run_build_A.sigma_beta_of(record) == pytest.approx(1.234)


def test_sigma_beta_of_quotes_no_number_when_the_fit_carried_none():
    # None is the library's default when the caller had no uncertainty to pass,
    # nan is what a refused curvature estimate could hand over: both are "no
    # number", and both must stay None rather than reach json.dumps as NaN.
    assert run_build_A.sigma_beta_of(
        SimpleNamespace(station_fit=SimpleNamespace(sigma_beta=None))) is None
    assert run_build_A.sigma_beta_of(
        SimpleNamespace(station_fit=SimpleNamespace(sigma_beta=float("nan")))) is None


def test_sigma_beta_of_does_not_raise_on_a_record_with_no_station_fit():
    assert run_build_A.sigma_beta_of(SimpleNamespace()) is None
    # A station fit that never received the field is the same answer, not an
    # AttributeError: an older record is readable, it just carries no number.
    assert run_build_A.sigma_beta_of(
        SimpleNamespace(station_fit=SimpleNamespace(beta=BETA))) is None


def test_the_twin_line_block_carries_both_numbers_and_their_bases():
    twin = _twin()
    line = _twin_line(twin)

    assert {"beta_two_wave", "beta_two_wave_basis",
            "sigma_beta", "sigma_beta_basis"} <= set(line)
    # The constants THEMSELVES, so a record cannot quote a drifted copy.
    assert line["beta_two_wave_basis"] is run_build_A.BETA_TWO_WAVE_BASIS
    assert line["sigma_beta_basis"] is run_build_A.SIGMA_BETA_BASIS
    # The twin's own two-wave beta and its fit's own uncertainty -- read off the
    # record, not restated from a constant.
    assert line["beta_two_wave"] == pytest.approx(twin.beta_two_wave)
    assert line["beta_two_wave"] != pytest.approx(twin.beta)
    assert line["sigma_beta"] == pytest.approx(twin.station_fit.sigma_beta)


def test_the_twin_line_block_no_longer_carries_the_curvature_entry():
    line = _twin_line(_twin())
    assert "sigma_beta_from_curvature" not in line
    # Deleted, not renamed into nothing: the key that replaced it is present.
    assert "sigma_beta" in line


def test_the_two_basis_strings_name_the_estimators_they_are_about():
    assert "fit_beta" in run_build_A.BETA_TWO_WAVE_BASIS
    assert "n_wave=2" in run_build_A.BETA_TWO_WAVE_BASIS
    assert "sigma_beta_from_curvature" in run_build_A.SIGMA_BETA_BASIS
