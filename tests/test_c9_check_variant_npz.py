"""C9/V1: a variant capture is certified by its KEYS, not by its name.

``run_pulse.py --variant NAME --capture-signals`` writes one npz whose
payload is a frozen contract: 12 keys from ``CAPTURE_KEYS``, the 24 keys
``capture_signal_payload()`` adds, and ``variant_box`` -- a json STRING
describing the box that was actually run.  ``check_variant_npz.py``
certifies one such file offline.

Every test here builds its own tiny synthetic npz under ``tmp_path``
(shapes (3, 4) and (2,)): no solve runs, no emfit, no compiled kernel,
nothing touches the repo, and the driver is imported only to hold the key
table to ``run_pulse.CAPTURE_KEYS`` itself rather than to a copy.
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np

# Neither `tools/host/c9` nor `tools/host/pulse-reflection` is a package
# (the latter's name carries a hyphen), so both are imported by putting
# their directory on sys.path.  Derived from this file, never hardcoded.
_ROOT = Path(__file__).resolve().parents[1]
for _DIR in (_ROOT / "tools" / "host" / "c9",
             _ROOT / "tools" / "host" / "pulse-reflection"):
    if str(_DIR) not in sys.path:
        sys.path.insert(0, str(_DIR))

import check_variant_npz  # noqa: E402  (needs the sys.path lines above)
import run_pulse  # noqa: E402  (ditto; the key TABLE's only witness)

_DIMS = (446, 72, 1)
_UNSET = object()


def _box(dims=_DIMS, variant="pml12"):
    """pml12's declared box, whittled to what a reader of it needs."""
    return {"variant": variant, "nx": dims[0], "ny": dims[1],
            "nz": dims[2], "n_pml": 12, "cell": 2.0e-6}


def _payload(dims=_DIMS, box=_UNSET, box_text=None):
    """The 37-key payload run_pulse.py:2252-2261 builds, made tiny."""
    payload = {
        "rec": np.zeros((3, 4)),
        "cells": np.array([1, 2, 3]),
        "dt": np.float64(1.5e-12),
        "f_pulse": np.float64(3.0e9),
        "arm": np.array([1, 1, 1]),
        "walls": np.array([0, 1, 1]),
        "nsteps": np.int64(3),
        "n_pml": np.int64(12),
        "n_strip": np.int64(6),
        "nx": np.int64(dims[0]),
        "ny": np.int64(dims[1]),
        "nz": np.int64(dims[2]),
    }
    payload.update(
        cap=np.zeros(2),
        cap_names=np.array(["V_port", "I_gnd"]),
        n_open=np.int64(0),
        n_stations=np.int64(2),
        station_cells=np.array([1, 2]),
        ix_port=np.int64(13),
        j_centre=np.int64(36),
        k_strip=np.int64(6),
        y_half=np.float64(6.4e-3),
        band_lo=np.float64(2.0e9),
        band_hi=np.float64(4.0e9),
        n_bins=np.int64(25),
        capture_geometry_agree=np.bool_(True),
        study_f0=np.float64(3.0e9),
        study_beta=np.float64(100.0),
        study_eps_eff=np.float64(3.42),
        study_v_stations=np.zeros(2, dtype=complex),
        study_i_stations=np.zeros(2, dtype=complex),
        study_v_port=np.complex128(3 + 4j),
        study_i_ground_truncated=np.complex128(1 + 1j),
        study_z0=np.float64(101.0),
        study_station_fit_z0=np.float64(101.5),
        study_station_fit_sigma=np.float64(1.8),
        study_station_fit_formed=np.bool_(True),
    )
    if box_text is not None:
        payload["variant_box"] = box_text
    else:
        payload["variant_box"] = json.dumps(
            _box(dims) if box is _UNSET else box, sort_keys=True)
    return payload


def _write(dir_path, name="capture.npz", drop=(), extra=None,
           box=_UNSET, box_text=None, dims=_DIMS):
    """Write one synthetic capture npz into dir_path; return its path."""
    dir_path = Path(dir_path)
    dir_path.mkdir(parents=True, exist_ok=True)
    path = dir_path / name
    payload = _payload(dims=dims, box=box, box_text=box_text)
    for key in drop:
        payload.pop(key, None)
    payload.update(extra or {})
    np.savez(path, **payload)
    return path


def _rendered(report):
    """The human report as text (render() must also return None)."""
    buf = io.StringIO()
    assert report.render(buf) is None
    return buf.getvalue()


def test_a_correct_variant_capture_is_certified(tmp_path):
    path = _write(tmp_path)
    report = check_variant_npz.check(path, *_DIMS)
    assert report.ok is True, report.notes
    assert report.notes == []
    assert report.n_keys == 37
    assert report.missing == []
    assert report.unexpected == []
    assert report.variant_box_ok is True
    assert report.variant == "pml12"
    assert report.box_dims == _DIMS
    assert report.expected_dims == _DIMS
    assert report.dims_ok is True
    # reported, never asserted by check(): the run facts as they are
    assert report.dt == 1.5e-12
    assert report.rec_shape == (3, 4)
    assert report.cap_shape == (2,)
    assert "OVERALL: OK" in report.summary_line()


def test_a_missing_key_is_a_finding_and_is_named(tmp_path):
    path = _write(tmp_path, drop=("study_v_port",))
    report = check_variant_npz.check(path, *_DIMS)
    assert report.ok is False
    assert report.missing == ["study_v_port"]
    assert report.n_keys == 36
    assert "study_v_port" in _rendered(report)


def test_an_extra_key_is_a_finding_and_is_named(tmp_path):
    path = _write(tmp_path, extra={"gamma": np.zeros(2)})
    report = check_variant_npz.check(path, *_DIMS)
    assert report.ok is False
    assert report.unexpected == ["gamma"]
    assert report.missing == []
    assert "gamma" in _rendered(report)


def test_an_absent_variant_box_is_a_finding(tmp_path):
    path = _write(tmp_path, drop=("variant_box",))
    report = check_variant_npz.check(path, *_DIMS)
    assert report.ok is False
    assert report.variant_box_ok is False
    assert "variant_box" in report.missing
    assert report.variant is None
    assert report.box_dims is None
    assert report.dims_ok is False


def test_a_variant_box_that_is_not_json_is_a_finding(tmp_path):
    path = _write(tmp_path, box_text="{not json at all")
    report = check_variant_npz.check(path, *_DIMS)   # must not raise
    assert report.ok is False
    assert report.variant_box_ok is False
    assert report.box_dims is None
    assert report.dims_ok is False
    assert any("not json" in note for note in report.notes), report.notes


def test_a_variant_box_that_is_json_but_not_an_object_is_a_finding(
        tmp_path):
    path = _write(tmp_path, box_text=json.dumps([1, 2, 3]))
    report = check_variant_npz.check(path, *_DIMS)
    assert report.ok is False
    assert report.variant_box_ok is False
    assert report.variant is None
    assert report.box_dims is None
    assert any("not an object" in note for note in report.notes)


def test_box_dims_that_disagree_with_the_run_are_a_finding(tmp_path):
    path = _write(tmp_path, dims=(446, 72, 2))
    report = check_variant_npz.check(path, 446, 72, 1)
    assert report.ok is False
    assert report.variant_box_ok is True
    assert report.box_dims == (446, 72, 2)
    assert report.expected_dims == (446, 72, 1)
    assert report.dims_ok is False
    assert any("box dims" in note for note in report.notes)


def test_the_key_table_is_the_production_payload():
    keys = check_variant_npz.EXPECTED_KEYS
    assert len(keys) == len(set(keys)), "a name is listed twice"
    assert len(keys) == 37, len(keys)
    assert keys[-1] == "variant_box"
    # the driver's own table, in its own order, opens the payload
    n_capture = len(run_pulse.CAPTURE_KEYS)
    assert keys[:n_capture] == tuple(run_pulse.CAPTURE_KEYS)
    for name in run_pulse.CAPTURE_KEYS:
        assert name in keys, name


def test_main_certifies_and_convicts_with_a_verdict_line(tmp_path, capsys):
    good = _write(tmp_path)
    argv = [str(good), "--nx", "446", "--ny", "72", "--nz", "1"]
    assert check_variant_npz.main(argv) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[-1] == "VERDICT capture.npz OK"

    bad = _write(tmp_path, name="bad.npz", extra={"gamma": np.zeros(2)})
    argv = [str(bad), "--nx", "446", "--ny", "72", "--nz", "1"]
    assert check_variant_npz.main(argv) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[-1] == "VERDICT bad.npz BAD"


def test_main_returns_2_for_a_missing_file_and_for_a_bad_argv(
        tmp_path, capsys):
    missing = tmp_path / "nope.npz"
    assert check_variant_npz.main(
        [str(missing), "--nx", "446", "--ny", "72", "--nz", "1"]) == 2
    assert "nope.npz" in capsys.readouterr().err

    good = _write(tmp_path)
    assert check_variant_npz.main([str(good), "--nx", "446"]) == 2
    assert check_variant_npz.main(
        [str(good), "--nx", "446", "--ny", "72", "--nz", "one"]) == 2
    assert "usage" in capsys.readouterr().err


def test_a_file_that_is_not_an_npz_is_a_finding_not_a_traceback(tmp_path):
    path = tmp_path / "garbage.npz"
    path.write_bytes(b"not a zip archive at all\n")
    report = check_variant_npz.check(path, *_DIMS)
    assert report.ok is False
    assert report.n_keys is None
    assert any("unreadable" in note for note in report.notes), report.notes
    assert "OVERALL: BAD" in _rendered(report)


def test_every_rendered_line_fits_in_99_columns(tmp_path):
    reports = [check_variant_npz.check(_write(tmp_path), *_DIMS)]
    reports.append(check_variant_npz.check(
        _write(tmp_path / ("d" * 60), drop=("variant_box", "cap", "dt"),
               extra={"a_rather_long_unexpected_key_name": np.zeros(2)}),
        *_DIMS))
    garbage = tmp_path / ("g" * 60) / "garbage_rather_long_name.npz"
    garbage.parent.mkdir(parents=True, exist_ok=True)
    garbage.write_bytes(b"not a zip archive at all\n" * 40)
    reports.append(check_variant_npz.check(garbage, *_DIMS))
    for report in reports:
        lines = _rendered(report).splitlines()
        assert lines
        for line in lines:
            assert len(line) <= 99, line
