"""Compare two directories of run outputs, ARRAY BY ARRAY.

MEASURED, not assumed: on this repo's numpy (2.5.4) ``np.savez`` stamps
every archive member with the DOS epoch (1980-01-01), so re-saving the
same arrays is BYTE-IDENTICAL and an ``.npz`` digest reproduces within one
machine and one numpy.  This module still does not rest on that: the
digest is an accident of one zip writer, it does not survive a numpy
upgrade or a different archiver, and when it differs it names no key.

What it does instead: for ``.npz`` it compares the sorted key lists, then
per common key the shape, the dtype and finally the VALUES with
``np.array_equal`` -- EXACT, no tolerance, because a tolerance would hide
exactly the drift we are hunting.  ``.json``/``.jsonl`` files are parsed
and compared leaf by leaf, each difference reported by dotted path;
anything else is compared byte for byte.

Two consequences worth knowing: ``-0.0 == 0.0`` and ``NaN != NaN`` under
``np.array_equal``, so a key holding NaN is reported in words and
re-compared with ``equal_nan=True`` rather than silently passing or
failing.

It decides nothing about physics: it says whether two runs wrote the same
numbers, never whether those numbers are right.  Standard library + numpy
only, so it runs on a plain ``python3`` with no compiled kernel.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

__all__ = ["ArrayResult", "FileResult", "Report", "compare_dirs", "main"]

#: dtype.kind characters that can be subtracted as numbers.
_NUMERIC_KINDS = "biufc"
#: dtype.kind characters that can hold NaN.
_INEXACT_KINDS = "fc"

#: Print widths for the per-key line (kept so every line stays < 100 cols).
_W_KEY = 24
_W_SHAPE = 20
_W_DTYPE = 12


class ArrayResult:
    """One npz key, compared.

    ``shape_a``/``dtype_a`` are None when the key is absent from that side;
    ``max_abs_diff`` is None when it cannot or need not be computed (equal
    arrays, non-numeric dtypes, empty arrays, a shape mismatch).
    """

    def __init__(self, key, shape_a, shape_b, dtype_a, dtype_b,
                 identical, max_abs_diff=None, note=""):
        self.key = key
        self.shape_a = shape_a
        self.shape_b = shape_b
        self.dtype_a = dtype_a
        self.dtype_b = dtype_b
        self.identical = identical
        self.max_abs_diff = max_abs_diff
        self.note = note


class FileResult:
    """One file name, compared.

    ``notes`` holds what differed in words; ``arrays`` holds the per-key
    results for an npz (and is empty otherwise).
    """

    def __init__(self, name, kind):
        self.name = name
        self.kind = kind
        self.identical = True
        self.notes = []
        self.arrays = []
        self.keys_a = []
        self.keys_b = []
        self.only_a = []
        self.only_b = []
        self.size_a = None
        self.size_b = None

    def differ(self, note):
        """Record a difference in words (and clear ``identical``)."""
        self.identical = False
        self.notes.append(note)


class Report:
    """The result of comparing two directories."""

    def __init__(self, a, b, files, results):
        self.a = a
        self.b = b
        self.files = files
        self.results = results

    @property
    def n_differing(self):
        return sum(1 for res in self.results if not res.identical)

    @property
    def identical(self):
        return self.n_differing == 0

    def summary_line(self):
        """One line: the verdict over all files."""
        n = len(self.results)
        if self.identical:
            return "OVERALL: IDENTICAL (%d files)" % n
        return "OVERALL: DIFFERS (%d of %d files differ)" % (
            self.n_differing, n)

    def render(self, stream=None):
        """Print the human report; returns None."""
        out = sys.stdout if stream is None else stream
        print("compare_runs.py  A=%s  B=%s" % (self.a, self.b), file=out)
        for res in self.results:
            _render_file(res, out)
        print("----", file=out)
        print(self.summary_line(), file=out)
        return None


def _short(text, width):
    text = str(text)
    if len(text) > width:
        text = text[:width - 3] + "..."
    return text


def _shape_text(res):
    if res.shape_a is not None and res.shape_a == res.shape_b:
        return str(res.shape_a)
    return "%s vs %s" % (res.shape_a, res.shape_b)


def _dtype_text(res):
    if res.dtype_a is not None and res.dtype_a == res.dtype_b:
        return str(res.dtype_a)
    return "%s vs %s" % (res.dtype_a, res.dtype_b)


def _render_file(res, out):
    print("---- %s (%s) ----" % (res.name, res.kind), file=out)
    if res.kind == "npz":
        same_set = set(res.keys_a) == set(res.keys_b)
        print("  keys  %d vs %d  same order-independent set: %s"
              % (len(res.keys_a), len(res.keys_b),
                 "YES" if same_set else "NO"), file=out)
        for arr in res.arrays:
            print("  %-*s %-*s %-*s %s"
                  % (_W_KEY, _short(arr.key, _W_KEY),
                     _W_SHAPE, _short(_shape_text(arr), _W_SHAPE),
                     _W_DTYPE, _short(_dtype_text(arr), _W_DTYPE),
                     "EQUAL" if arr.identical else "DIFFERENT"), file=out)
            if arr.note:
                print("      %s" % arr.note, file=out)
        bad = sum(1 for arr in res.arrays if not arr.identical)
        if res.identical:
            print("  OVERALL: IDENTICAL", file=out)
        else:
            print("  OVERALL: DIFFERENT (%d key%s)"
                  % (bad, "" if bad == 1 else "s"), file=out)
    elif res.kind == "json":
        print("  parsed: %s" % ("EQUAL" if res.identical else "DIFFERENT"),
              file=out)
        for note in res.notes:
            print("      %s" % note, file=out)
    else:
        if res.identical:
            print("  bytes: EQUAL (%s bytes)" % (res.size_a,), file=out)
        else:
            print("  bytes: DIFFERENT (%s vs %s bytes)"
                  % (res.size_a, res.size_b), file=out)
        for note in res.notes:
            print("      %s" % note, file=out)


def _kind_of(name):
    lower = name.lower()
    if lower.endswith(".npz"):
        return "npz"
    if lower.endswith(".json") or lower.endswith(".jsonl"):
        return "json"
    return "bytes"


def _has_nan(arr):
    return arr.dtype.kind in _INEXACT_KINDS and bool(np.isnan(arr).any())


def _compare_array(key, a, b):
    """Compare one npz key: shape, then dtype, then values (exact)."""
    if a.shape != b.shape:
        return ArrayResult(key, a.shape, b.shape, a.dtype, b.dtype, False,
                           None, "shape %s vs %s" % (a.shape, b.shape))
    nan = _has_nan(a) or _has_nan(b)
    equal = (np.array_equal(a, b, equal_nan=True) if nan
             else np.array_equal(a, b))
    diff = None
    if not equal and a.dtype.kind in _NUMERIC_KINDS and a.size:
        diff = float(np.max(np.abs(a.astype(np.complex128)
                                   - b.astype(np.complex128))))
    if a.dtype != b.dtype:
        note = "dtype %s vs %s" % (a.dtype, b.dtype)
        if not equal:
            note += "; values differ too"
        return ArrayResult(key, a.shape, b.shape, a.dtype, b.dtype, False,
                           diff, note)
    if not equal:
        note = "values differ"
        if nan:
            note += " (contains NaN; compared with equal_nan=True)"
        if diff is not None:
            note += ", max|a-b| %r" % (diff,)
        return ArrayResult(key, a.shape, b.shape, a.dtype, b.dtype, False,
                           diff, note)
    note = ""
    if nan:
        note = "contains NaN; compared with equal_nan=True, equal"
    return ArrayResult(key, a.shape, b.shape, a.dtype, b.dtype, True, None,
                       note)


def _compare_npz(res, path_a, path_b):
    """Compare two npz archives key by key (never file digests)."""
    with np.load(path_a, allow_pickle=False) as npz_a:
        data_a = {key: npz_a[key] for key in npz_a.files}
    with np.load(path_b, allow_pickle=False) as npz_b:
        data_b = {key: npz_b[key] for key in npz_b.files}
    res.keys_a = sorted(data_a)
    res.keys_b = sorted(data_b)
    for key in sorted(set(data_a) | set(data_b)):
        if key not in data_b:
            res.only_a.append(key)
            res.differ("key %r only in A" % (key,))
            res.arrays.append(ArrayResult(
                key, data_a[key].shape, None, data_a[key].dtype, None,
                False, None, "key only in A"))
        elif key not in data_a:
            res.only_b.append(key)
            res.differ("key %r only in B" % (key,))
            res.arrays.append(ArrayResult(
                key, None, data_b[key].shape, None, data_b[key].dtype,
                False, None, "key only in B"))
        else:
            arr = _compare_array(key, data_a[key], data_b[key])
            res.arrays.append(arr)
            if not arr.identical:
                res.differ("key %r differs: %s" % (key, arr.note))


def _json_diff(a, b, path, out):
    """Append one note per differing leaf, by dotted path."""
    where = path or "<root>"
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            sub = "%s.%s" % (path, key) if path else str(key)
            if key not in a:
                out.append("%s: missing in A, B has %r" % (sub, b[key]))
            elif key not in b:
                out.append("%s: missing in B, A has %r" % (sub, a[key]))
            else:
                _json_diff(a[key], b[key], sub, out)
        return
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append("%s: length %d vs %d" % (where, len(a), len(b)))
        for i in range(min(len(a), len(b))):
            _json_diff(a[i], b[i], "%s[%d]" % (path, i), out)
        return
    if type(a) is not type(b):
        out.append("%s: TYPE %s vs %s (%r vs %r)"
                   % (where, type(a).__name__, type(b).__name__, a, b))
    elif a != b:
        out.append("%s: %r vs %r" % (where, a, b))


def _load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _compare_json(res, path_a, path_b):
    """Compare two parsed json files leaf by leaf."""
    if res.name.lower().endswith(".jsonl"):
        _compare_jsonl(res, path_a, path_b)
        return
    try:
        a = _load_json(path_a)
        b = _load_json(path_b)
    except (OSError, ValueError) as exc:
        res.differ("unreadable: %s" % (exc,))
        return
    out = []
    _json_diff(a, b, "", out)
    for note in out:
        res.differ(note)


def _compare_jsonl(res, path_a, path_b):
    """Compare two jsonl files line by line (first differing line named)."""
    try:
        lines_a = path_a.read_text(encoding="utf-8").splitlines()
        lines_b = path_b.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        res.differ("unreadable: %s" % (exc,))
        return
    if len(lines_a) != len(lines_b):
        res.differ("line count %d vs %d" % (len(lines_a), len(lines_b)))
    for i in range(min(len(lines_a), len(lines_b))):
        try:
            a = json.loads(lines_a[i])
            b = json.loads(lines_b[i])
        except ValueError as exc:
            res.differ("line %d unreadable: %s" % (i + 1, exc))
            continue
        out = []
        _json_diff(a, b, "", out)
        for note in out:
            res.differ("line %d: %s" % (i + 1, note))


def _compare_bytes(res, path_a, path_b):
    """Compare two files byte for byte, reporting both lengths."""
    try:
        bytes_a = path_a.read_bytes()
        bytes_b = path_b.read_bytes()
    except OSError as exc:
        res.differ("unreadable: %s" % (exc,))
        return
    res.size_a = len(bytes_a)
    res.size_b = len(bytes_b)
    if bytes_a != bytes_b:
        res.differ("bytes differ (%d vs %d bytes)"
                   % (res.size_a, res.size_b))


def _compare_file(name, dir_a, dir_b):
    """Compare one file name across the two directories."""
    path_a = dir_a / name
    path_b = dir_b / name
    res = FileResult(name, _kind_of(name))
    present_a = path_a.is_file()
    present_b = path_b.is_file()
    if present_a != present_b:
        res.differ("only in A" if present_a else "only in B")
        return res
    if res.kind == "npz":
        _compare_npz(res, path_a, path_b)
    elif res.kind == "json":
        _compare_json(res, path_a, path_b)
    else:
        _compare_bytes(res, path_a, path_b)
    return res


def compare_dirs(dir_a, dir_b):
    """-> Report for two directories of run outputs."""
    for path in (dir_a, dir_b):
        if not Path(path).is_dir():
            raise FileNotFoundError("not a directory: %s" % (path,))
    a = Path(dir_a)
    b = Path(dir_b)
    names = {p.name for p in a.iterdir() if p.is_file()}
    names |= {p.name for p in b.iterdir() if p.is_file()}
    files = sorted(names)
    results = [_compare_file(name, a, b) for name in files]
    return Report(dir_a, dir_b, files, results)


def main(argv=None):
    """CLI: 0 identical, 1 differs, 2 usage error or missing directory."""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print("usage: compare_runs.py DIR_A DIR_B", file=sys.stderr)
        return 2
    try:
        report = compare_dirs(args[0], args[1])
    except FileNotFoundError as exc:
        print("compare_runs.py: %s" % (exc,), file=sys.stderr)
        return 2
    report.render(sys.stdout)
    return 0 if report.identical else 1


if __name__ == "__main__":
    sys.exit(main())
