"""The interior ideal short: a ``Load`` kind that PINS its column to ground.

A ``short`` is the third load kind besides ``series_r`` and ``shunt_c``.  It
occupies the same column ``shunt_c`` would bridge, but instead of loading the
strip-to-ground gap it removes the gap's E_z edges from the unknowns (the same
``e[PEC] = 0`` projection the conductor walls get), i.e. it holds the strip at
ground potential over the strip's whole width on that column.  Its ``value`` is
not a quantity and is neither read nor validated.

The record asserted below is the crude fast mesh used elsewhere in this file
family (``n_line=12``, ``cell=1.6 mm``, ``nsteps=600``).  On it an ideal short
must reflect almost everything: the port-side reflection coefficient must be
essentially unity and must sit far above every finite element's.
"""

from __future__ import annotations

import math
import warnings

import pytest

from emfit import studies
from emfit.board import LOAD_KINDS, Load

# The fast-mesh convention of tests/test_studies.py, stretched to 12 clean
# cells so that the load at 12.8 mm has free columns on both sides of it.
MESH = dict(
    n_sub=1,
    n_air=1,
    n_strip=2,
    n_clean=1,
    n_pml=2,
    n_top=0,
    n_ref=1,
    n_line=12,
    x_first=9.6e-3,
    x_last=17.6e-3,
    n_stations=5,
    nsteps=600,
)

LOAD_X = 12.8e-3
#: Column the load lands on: floor(12.8e-3 / 1.6e-3 + 0.5) = 8.
LOAD_COLUMN = 8


def test_short_is_a_load_kind():
    assert "short" in LOAD_KINDS
    load = Load(LOAD_X, "short", 0.0)
    assert load.kind == "short"
    assert load.position == pytest.approx(LOAD_X)
    assert load.value == 0.0


@pytest.mark.parametrize("value", [0.0, float("inf")])
def test_short_value_is_unused(value):
    """``value`` is not a quantity, so both spellings are accepted."""
    load = Load(LOAD_X, "short", value)
    assert load.kind == "short"


def test_short_position_still_validated():
    with pytest.raises(ValueError):
        Load(0.0, "short", 0.0)


def test_unknown_kind_still_rejected():
    with pytest.raises(ValueError):
        Load(LOAD_X, "shunt_l", 1.0)


@pytest.fixture(scope="module")
def free_wave():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return studies.microstrip_wave(**MESH)


@pytest.fixture(scope="module")
def reference(free_wave):
    return studies.LineReference.from_wave(free_wave)


def _loaded(reference, kind, value, plane):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return studies.microstrip_wave(
            **MESH,
            loads=(Load(LOAD_X, kind, value),),
            reference=reference,
            s21_plane=plane,
        )


@pytest.fixture(scope="module")
def short_wave(reference):
    return _loaded(reference, "short", 0.0, LOAD_COLUMN + 1)


def test_short_total_reflection(free_wave, short_wave):
    """The short reflects ~all of it, and hugely more than the bare line."""
    assert short_wave.station_fit_ok is True
    assert abs(short_wave.gamma_port) > 0.99
    assert abs(short_wave.gamma_port) > abs(free_wave.gamma_port) + 0.5
    # ... and the quarter-wave ripple of a terminated line is gone: the
    # reflection is flat, not the tininess of a matched line's ripple.
    assert abs(free_wave.gamma_port) < 0.6


def test_short_transmits_least(free_wave, reference, short_wave):
    """No finite element transmits less than the short."""
    s21_free = abs(free_wave.s21)
    assert abs(short_wave.s21) < s21_free
    for kind, value in (("series_r", 50.0), ("shunt_c", 1e-12)):
        other = _loaded(reference, kind, value, LOAD_COLUMN + 1)
        assert abs(short_wave.s21) < abs(other.s21)
        assert abs(short_wave.gamma_port) > abs(other.gamma_port)


def test_short_provenance_and_plane_past_load(short_wave):
    """One column past the short the on-plane record is honestly unavailable."""
    assert short_wave.s21_plane_index == LOAD_COLUMN + 1
    assert short_wave.s21_provenance == "cut_plane@14.400mm"
    assert math.isnan(abs(short_wave.gamma_plane))
