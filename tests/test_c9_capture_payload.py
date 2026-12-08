"""PREREG_V1_CAPTURE.md s5: the study's phasors must survive to the npz.

The first full 3200-step run lost its whole trace here: `capture_signal_payload`
pushed `study_v_port` -- a COMPLEX scalar -- through `float()`, which raises
TypeError after the solve and before np.savez.  A complex ARRAY was no safer:
`float()`/`dtype=float` would have discarded its imaginary part with nothing
louder than a ComplexWarning.  s5 requires an offline DFT of `cap` to reproduce
these keys, and a DFT returns complex, so the imaginary part must survive the
payload, the save AND the load.  These tests hold that down without a solve.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np

# `tools/host/pulse-reflection` is not a package (the name carries a hyphen), so
# the driver is imported by putting its directory on sys.path.  Derived from
# this file, never hardcoded.
_PULSE_DIR = Path(__file__).resolve().parents[1] / "tools" / "host" / "pulse-reflection"
if str(_PULSE_DIR) not in sys.path:
    sys.path.insert(0, str(_PULSE_DIR))

import run_pulse  # noqa: E402  (needs the sys.path line above)

CAP_NAMES = [
    "V_stn_18", "V_stn_60", "V_stn_120", "V_stn_200", "V_port",
    "I_gnd_full", "I_gnd_trunc", "I_stn_18", "I_stn_60", "I_stn_120",
    "I_stn_200",
]
BAND = (2.0e9, 4.0e9, 25)

SCALAR_STUDY_KEYS = ("study_f0", "study_beta", "study_eps_eff", "study_z0",
                     "study_station_fit_z0", "study_station_fit_sigma")
VECTOR_STUDY_KEYS = ("study_v_stations", "study_i_stations", "study_v_port",
                     "study_i_ground_truncated")

EXPECTED_KEYS = {
    "cap", "cap_names", "n_open", "n_stations", "station_cells", "ix_port",
    "j_centre", "k_strip", "y_half", "band_lo", "band_hi", "n_bins",
    "capture_geometry_agree",
    "study_f0", "study_beta", "study_eps_eff", "study_v_stations",
    "study_i_stations", "study_v_port", "study_i_ground_truncated",
    "study_z0", "study_station_fit_z0", "study_station_fit_sigma",
    "study_station_fit_formed",
}


class _Fit:
    """studies.py's station-fit result object, whittled to the two keys read."""

    z0 = 101.5
    z0_sigma_total = 1.8


class _Recorder:
    """The frame_callback recorder, whittled to the attributes read."""

    js = np.array([18, 60, 120, 200])
    ix_port = 7
    j_centre = 30
    k_strip = 6
    y_half = 6.4e-3

    def __init__(self):
        self.cap = np.arange(55, dtype=float).reshape(5, 11)
        self.cap_names = list(CAP_NAMES)


class _Study:
    """A study that RETURNED, with complex phasors exactly as studies.py gives."""

    def __init__(self, station_fit_ok=True):
        self.geometry = {"f": 3.0e9, "n_warm": 0, "n_guard": 0, "ix_port": 7,
                         "k_strip": 6, "j_centre": 30, "y_extent": 6.4e-3}
        self.beta = 100.0
        self.eps_eff = 3.42
        self.v_stations = np.array([1 + 2j, 3 + 4j, 5 + 6j, 7 + 8j])
        self.i_stations = np.array([1 - 1j, 2 - 2j, 3 - 3j, 4 - 4j])
        self.v_port = np.complex128(3 + 4j)
        self.i_ground_truncated = np.complex128(1 + 1j)
        self.z0 = 101.0
        self.station_fit_ok = station_fit_ok
        self.station_fit = _Fit()


_UNSET = object()


def _payload(agree=False, study=_UNSET):
    if study is _UNSET:
        study = _Study()
    return run_pulse.capture_signal_payload(_Recorder(), study, BAND, agree)


def test_payload_carries_exactly_the_c9_key_set():
    payload = _payload()
    assert len(EXPECTED_KEYS) == 24
    assert len(payload) == 24, sorted(payload)
    assert sorted(payload) == sorted(EXPECTED_KEYS)


def test_v_port_is_the_studys_complex_scalar():
    payload = _payload()
    assert np.iscomplexobj(payload["study_v_port"]), payload["study_v_port"]
    assert payload["study_v_port"] == 3 + 4j
    assert complex(payload["study_v_port"]) == 3 + 4j


def test_v_stations_keep_their_imaginary_parts():
    payload = _payload()
    got = payload["study_v_stations"]
    assert np.iscomplexobj(got), got
    np.testing.assert_array_equal(np.imag(got), [2.0, 4.0, 6.0, 8.0])


def test_study_z0_stays_a_real_scalar():
    payload = _payload()
    assert not np.iscomplexobj(payload["study_z0"])
    assert isinstance(payload["study_z0"], np.floating)
    assert float(payload["study_z0"]) == 101.0


def test_round_trip_keeps_phasors_and_raises_no_complex_warning(tmp_path):
    exc = getattr(np, "exceptions", np)
    complex_warning = getattr(exc, "ComplexWarning", None)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        payload = _payload()
        path = tmp_path / "capture.npz"
        np.savez(path, **payload)
    offenders = [str(w.message) for w in caught
                 if complex_warning is not None
                 and isinstance(w.category, complex_warning)]
    assert offenders == [], offenders

    with np.load(path, allow_pickle=False) as loaded:
        for key in VECTOR_STUDY_KEYS:
            assert np.iscomplexobj(loaded[key]), key
            np.testing.assert_array_equal(np.imag(loaded[key]),
                                          np.imag(payload[key]))
            np.testing.assert_array_equal(loaded[key], payload[key])
        np.testing.assert_array_equal(
            np.imag(loaded["study_v_stations"]), [2.0, 4.0, 6.0, 8.0])
        assert complex(loaded["study_v_port"]) == 3 + 4j


def test_study_none_writes_a_blank_but_complete_study_block():
    payload = _payload(study=None)
    assert bool(payload["study_station_fit_formed"]) is False
    assert bool(payload["capture_geometry_agree"]) is False
    for key in SCALAR_STUDY_KEYS:
        assert np.all(np.isnan(np.asarray(payload[key], dtype=float))), key
    assert float(payload["band_lo"]) == 2.0e9
    assert float(payload["band_hi"]) == 4.0e9
    assert int(payload["n_bins"]) == 25
    for key in VECTOR_STUDY_KEYS:
        arr = np.asarray(payload[key], dtype=float)
        assert arr.shape == (1,), (key, arr.shape)
        assert np.all(np.isnan(arr)), key


def test_failed_station_fit_blanks_only_the_fit_keys():
    payload = _payload(study=_Study(station_fit_ok=False))
    assert bool(payload["study_station_fit_formed"]) is False
    assert np.isnan(float(payload["study_station_fit_z0"]))
    assert np.isnan(float(payload["study_station_fit_sigma"]))
    assert np.isfinite(float(payload["study_z0"]))
    assert float(payload["study_z0"]) == 101.0
