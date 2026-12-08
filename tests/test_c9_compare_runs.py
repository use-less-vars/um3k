"""C9/V1: two runs are the same run when their ARRAYS are, not their files.

An `.npz` is a ZIP archive whose members carry a write timestamp, so two
archives holding the SAME arrays can still differ in bytes -- and a digest
check then calls a re-run a regression, while a tolerance (np.allclose)
calls every regression a re-run.  compare_runs.py refuses both: it compares
the sorted key lists, then per common key shape, dtype and finally the
values with np.array_equal -- exactly, no tolerance.

The first test below PROVES the premise rather than assuming it.  On this
numpy (2.5.4) np.savez stamps every member with the DOS epoch, so a plain
re-save is byte-IDENTICAL -- the test asserts that, then restamps one
archive, so "different bytes, same arrays" is demonstrated, not claimed.
The rest pin the three ways a key can differ (shape, dtype, values --
including one ULP of drift), the keys and leaves and files that exist on
one side only, the non-float arrays (strings and ints), the json dotted
paths, the byte fallback, and the CLI exit codes.  Every test builds its
own directories under tmp_path; nothing touches the repo, no solver runs,
no emfit, no network.
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

# `tools/host/c9` is not a package, so compare_runs is imported by putting
# its directory on sys.path.  Derived from this file, never hardcoded.
_C9_DIR = Path(__file__).resolve().parents[1] / "tools" / "host" / "c9"
if str(_C9_DIR) not in sys.path:
    sys.path.insert(0, str(_C9_DIR))

import compare_runs  # noqa: E402  (needs the sys.path line above)


def _write_npz(dir_path, name="run.npz", **arrays):
    """Write one npz into dir_path (created if needed); return its path."""
    dir_path.mkdir(parents=True, exist_ok=True)
    path = dir_path / name
    np.savez(path, **arrays)
    return path


def _write_json(dir_path, name, payload):
    """Write one json file into dir_path (created if needed)."""
    dir_path.mkdir(parents=True, exist_ok=True)
    path = dir_path / name
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def _restamp(path, date_time):
    """Rewrite an npz with the given ZIP member stamp; same payload."""
    with zipfile.ZipFile(path) as src:
        members = [(info.filename, src.read(info.filename))
                   for info in src.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as dst:
        for name, payload in members:
            info = zipfile.ZipInfo(name, date_time=date_time)
            info.compress_type = zipfile.ZIP_STORED
            dst.writestr(info, payload)
    return path


def _rendered(report):
    """The human report as text (render() must also return None)."""
    buf = io.StringIO()
    assert report.render(buf) is None
    return buf.getvalue()


def _file(report, name):
    for res in report.results:
        if res.name == name:
            return res
    raise AssertionError("no file %r in the report" % (name,))


def _array(res, key):
    for arr in res.arrays:
        if arr.key == key:
            return arr
    raise AssertionError("no array %r in file %r" % (key, res.name))


def test_identical_arrays_are_identical_even_when_the_files_differ(
        tmp_path):
    rec = np.arange(12, dtype=np.float64).reshape(4, 3)
    cap = np.linspace(0.0, 1.0, 5)
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    path_a = _write_npz(dir_a, rec=rec, cap=cap)
    # numpy 2.5.4 stamps every npz member with the DOS epoch, so a plain
    # re-save is byte-identical -- asserted here, not assumed, because the
    # rest of this test is worthless if the two FILES are the same file.
    path_b = _write_npz(dir_b, rec=rec, cap=cap)
    assert path_a.read_bytes() == path_b.read_bytes()
    # Stamped the way two machines' archives really are: another write time.
    path_b = _restamp(path_b, (2020, 6, 1, 12, 0, 0))
    assert path_a.read_bytes() != path_b.read_bytes(), (
        "premise not met: identical arrays should still be different bytes")

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.files == ["run.npz"]
    assert report.identical is True
    assert report.n_differing == 0
    text = _rendered(report)
    assert "keys  2 vs 2  same order-independent set: YES" in text
    assert "rec" in text and "cap" in text
    assert "DIFFERENT" not in text
    assert "OVERALL: IDENTICAL (1 files)" in text


def test_one_ulp_of_drift_is_a_difference(tmp_path):
    base = np.array([1.0, 2.0, 3.0])
    drift = base.copy()
    drift[1] = np.nextafter(drift[1], np.inf)
    assert drift[1] != base[1]  # premise: one ULP is a real difference
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_npz(dir_a, rec=base)
    _write_npz(dir_b, rec=drift)

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    assert report.n_differing == 1
    arr = _array(report.results[0], "rec")
    assert arr.identical is False
    assert arr.max_abs_diff is not None
    assert arr.max_abs_diff > 0.0
    assert "values differ" in arr.note
    text = _rendered(report)
    assert "rec" in text
    assert "DIFFERENT" in text
    assert "OVERALL: DIFFERS (1 of 1 files differ)" in text


def test_a_dtype_change_is_a_difference(tmp_path):
    wide = np.array([1.0, 2.0, 3.0], dtype=np.float64)
    narrow = np.array([1.0, 2.0, 3.0], dtype=np.float32)
    assert list(wide) == list(narrow)  # premise: the VALUES are the same
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_npz(dir_a, rec=wide)
    _write_npz(dir_b, rec=narrow)

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    arr = _array(report.results[0], "rec")
    assert arr.identical is False
    assert "dtype" in arr.note
    assert "float64" in arr.note and "float32" in arr.note
    assert "DIFFERENT" in _rendered(report)


def test_a_shape_change_is_a_difference(tmp_path):
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_npz(dir_a, rec=np.zeros((2, 3)))
    _write_npz(dir_b, rec=np.zeros((3, 2)))

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    arr = _array(report.results[0], "rec")
    assert arr.identical is False
    assert "shape" in arr.note
    assert arr.shape_a == (2, 3)
    assert arr.shape_b == (3, 2)
    assert "DIFFERENT" in _rendered(report)


def test_a_key_present_in_only_one_file_is_a_difference(tmp_path):
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_npz(dir_a, rec=np.zeros(3), extra=np.zeros(2))
    _write_npz(dir_b, rec=np.zeros(3))

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    res = report.results[0]
    assert res.keys_a == ["extra", "rec"]
    assert res.keys_b == ["rec"]
    assert res.only_a == ["extra"]
    assert res.only_b == []
    assert "extra" in " ".join(res.notes)
    assert any(arr.key == "extra" and arr.identical is False
               for arr in res.arrays)
    text = _rendered(report)
    assert "extra" in text
    assert "same order-independent set: NO" in text


def test_non_float_arrays_are_compared_too(tmp_path):
    labels = np.array(["e_x", "h_y", "h_z"])
    counts = np.array([1, 2, 3])
    assert labels.dtype.kind == "U"  # premise: a string array...
    assert counts.dtype.kind == "i"  # ...and an int array
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_npz(dir_a, labels=labels, counts=counts)
    _write_npz(dir_b, labels=labels.copy(), counts=counts.copy())

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is True
    assert _array(report.results[0], "labels").identical is True
    assert _array(report.results[0], "counts").identical is True

    # One character of one label changes -> a difference, and there is no
    # max|a-b| to quote for a string, so the note must be words only.
    changed = np.array(["e_x", "h_y", "h_w"])
    _write_npz(dir_b, labels=changed, counts=counts.copy())
    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    labels_res = _array(report.results[0], "labels")
    assert labels_res.identical is False
    assert labels_res.max_abs_diff is None
    assert _array(report.results[0], "counts").identical is True
    assert "labels" in _rendered(report)


def test_json_leaves_are_reported_by_path(tmp_path):
    good = {"resolved": {"nx": 440, "ny": 60}, "tag": "smoke"}
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_json(dir_a, "payload.json", good)
    _write_json(dir_b, "payload.json", good)

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is True
    assert report.results[0].kind == "json"
    assert "parsed: EQUAL" in _rendered(report)

    changed = {"resolved": {"nx": 441, "ny": 60}, "tag": "smoke"}
    _write_json(dir_b, "payload.json", changed)
    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    res = report.results[0]
    assert res.identical is False
    text = _rendered(report)
    assert "resolved.nx" in text
    assert "parsed: DIFFERENT" in text


def test_a_file_in_one_directory_only_is_a_difference(tmp_path):
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_npz(dir_a, rec=np.zeros(3))
    _write_npz(dir_b, rec=np.zeros(3))
    _write_json(dir_a, "only_here.json", {"k": 1})

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    assert report.n_differing == 1
    res = _file(report, "only_here.json")
    assert res.identical is False
    assert "only in A" in " ".join(res.notes)
    text = _rendered(report)
    assert "only_here.json" in text
    assert "OVERALL: DIFFERS (1 of 2 files differ)" in text


def test_byte_files_are_compared(tmp_path):
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    dir_a.mkdir(parents=True)
    dir_b.mkdir(parents=True)
    (dir_a / "notes.txt").write_bytes(b"pulse ok\n")
    (dir_b / "notes.txt").write_bytes(b"pulse OK\n")

    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is False
    res = report.results[0]
    assert res.kind == "bytes"
    assert res.size_a == 9 and res.size_b == 9  # same length, not same bytes
    assert "bytes: DIFFERENT (9 vs 9 bytes)" in _rendered(report)

    (dir_b / "notes.txt").write_bytes(b"pulse ok\n")
    report = compare_runs.compare_dirs(dir_a, dir_b)
    assert report.identical is True
    assert "bytes: EQUAL (9 bytes)" in _rendered(report)


def test_cli_exit_codes(tmp_path, capsys):
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"
    _write_npz(dir_a, rec=np.zeros(3))
    _write_npz(dir_b, rec=np.zeros(3))
    listing_a = sorted(p.name for p in dir_a.iterdir())
    listing_b = sorted(p.name for p in dir_b.iterdir())

    assert compare_runs.main([str(dir_a), str(dir_b)]) == 0
    assert "OVERALL: IDENTICAL" in capsys.readouterr().out

    _write_npz(dir_b, rec=np.ones(3))
    assert compare_runs.main([str(dir_a), str(dir_b)]) == 1
    assert "OVERALL: DIFFERS" in capsys.readouterr().out

    assert compare_runs.main([str(dir_a), str(tmp_path / "nope")]) == 2
    assert "not a directory" in capsys.readouterr().err
    assert compare_runs.main([]) == 2

    # main only reads: neither listing picked up a single new file.
    assert sorted(p.name for p in dir_a.iterdir()) == listing_a
    assert sorted(p.name for p in dir_b.iterdir()) == listing_b


def test_compare_dirs_refuses_a_missing_directory(tmp_path):
    dir_a = tmp_path / "run_a"
    _write_npz(dir_a, rec=np.zeros(3))
    missing = tmp_path / "run_b_missing"
    not_a_dir = tmp_path / "not_a_dir.npz"
    not_a_dir.write_bytes(b"x")

    with pytest.raises(FileNotFoundError):
        compare_runs.compare_dirs(dir_a, missing)
    with pytest.raises(FileNotFoundError):
        compare_runs.compare_dirs(missing, dir_a)
    # a path that exists but is a FILE is not a directory either
    with pytest.raises(FileNotFoundError):
        compare_runs.compare_dirs(dir_a, not_a_dir)
