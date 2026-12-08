"""Certify ONE ``--variant`` ``--capture-signals`` npz, key by key.

``run_pulse.py --variant NAME --capture-signals`` writes exactly ONE file,
the archive at ``np.savez(path, **payload)`` (run_pulse.py:2261), whose
payload is built in three steps: ``capture_payload()`` (2252), the
variant branch's ``capture_signal_payload()`` update (2256) and
``payload["variant_box"] = json.dumps(box, sort_keys=True)`` (2259).

What makes such a file certifiable, and what this module holds down:

* the key SET is exact -- 12 names from ``CAPTURE_KEYS``
  (run_pulse.py:2751-2752), 24 from ``capture_signal_payload()``
  (run_pulse.py:2035-2060) and ``variant_box``, 37 in all.  A missing
  name AND an extra name are both findings: a payload that grew without
  telling its readers is exactly what a frozen contract must refuse.
* ``variant_box`` is a STRING holding json (2259), so it comes back from
  ``np.load`` as a 0-d unicode array, never as a dict.  It must parse to
  a dict, and that dict's ``nx``/``ny``/``nz`` must be the three integers
  the box is claimed to have -- a "variant" that silently ran another box
  is the failure this whole file exists to catch.
* ``dt``, ``rec.shape`` and ``cap.shape`` are REPORTED, never asserted:
  they are properties of one run, not of the payload contract.

It checks the file, never the physics.  Standard library + numpy only, no
solve, no writes, and nothing is printed outside ``render``/``main``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

__all__ = ["EXPECTED_KEYS", "Report", "check", "main"]

#: run_pulse.py:2751-2752 -- chunk 3b's payload, in the order
#: capture_payload() builds it (run_pulse.py:1944-1955).
CAPTURE_KEYS = ("rec", "cells", "dt", "f_pulse", "arm", "walls", "nsteps",
                "n_pml", "n_strip", "nx", "ny", "nz")

#: run_pulse.py:2035-2060 -- capture_signal_payload()'s 24 keys, in order.
SIGNAL_KEYS = (
    "cap", "cap_names", "n_open", "n_stations", "station_cells", "ix_port",
    "j_centre", "k_strip", "y_half", "band_lo", "band_hi", "n_bins",
    "capture_geometry_agree", "study_f0", "study_beta", "study_eps_eff",
    "study_v_stations", "study_i_stations", "study_v_port",
    "study_i_ground_truncated", "study_z0", "study_station_fit_z0",
    "study_station_fit_sigma", "study_station_fit_formed")

#: run_pulse.py:2259 -- the variant branch's key, a json STRING (not a dict).
BOX_KEY = "variant_box"

#: The whole variant capture key set, VERBATIM: 12 + 24 + 1 = 37 names.
EXPECTED_KEYS = CAPTURE_KEYS + SIGNAL_KEYS + (BOX_KEY,)

#: Print widths, kept so every rendered line stays under 100 columns.
_W_PATH = 72
_W_NOTE = 90


def _short(text, width):
    """Truncate to width columns with "...", so no line runs long."""
    text = str(text)
    if len(text) > width:
        text = text[:width - 3] + "..."
    return text


def _yes_no(flag):
    """-> "OK"/"BAD" for one boolean finding."""
    return "OK" if flag else "BAD"


def _text_of(value):
    """The python str inside a 0-d string array, else None.

    ``variant_box`` was written as a python str, so ``np.load`` hands it
    back as a 0-d unicode array -- never as a dict and never as a str.
    Anything that is not string-typed is not the payload contract.
    """
    array = np.asarray(value)
    if array.ndim != 0 or array.dtype.kind not in "US":
        return None
    if array.dtype.kind == "S":
        return array.item().decode("utf-8", "replace")
    return str(array.item())


class Report:
    """One variant capture archive, certified.

    ``n_keys`` is the archive's member count, and ``None`` when the
    archive could not be read at all -- the one signal ``main`` turns into
    exit 2.  ``missing``/``unexpected`` are the key-set findings,
    ``variant_box_ok``/``dims_ok`` the two ``variant_box`` findings,
    ``variant``/``box_dims`` what the box actually said, ``dt``/
    ``rec_shape``/``cap_shape`` the reported (never asserted) run facts,
    ``notes`` the prose behind every finding, and ``ok`` the verdict over
    all of them.
    """

    def __init__(self, path, expected_dims):
        self.path = Path(path)
        self.expected_dims = tuple(int(v) for v in expected_dims)
        self.n_keys = None
        self.missing = []
        self.unexpected = []
        self.variant_box_ok = False
        self.variant = None
        self.box_dims = None
        self.dims_ok = False
        self.dt = None
        self.rec_shape = None
        self.cap_shape = None
        self.notes = []
        self.ok = False

    def summary_line(self):
        """One line: the verdict over every finding."""
        if self.ok:
            return "OVERALL: OK (%d keys)" % (len(EXPECTED_KEYS),)
        return ("OVERALL: BAD (%d missing, %d unexpected, variant_box %s,"
                " dims %s)"
                % (len(self.missing), len(self.unexpected),
                   _yes_no(self.variant_box_ok), _yes_no(self.dims_ok)))

    def render(self, stream=None):
        """Print the human report; returns None."""
        out = sys.stdout if stream is None else stream
        n_keys = "?" if self.n_keys is None else self.n_keys
        print("check_variant_npz.py  %s" % _short(self.path, _W_PATH),
              file=out)
        print("  keys          %s of %d expected"
              % (n_keys, len(EXPECTED_KEYS)), file=out)
        print("  variant_box   %s  variant %r"
              % (_yes_no(self.variant_box_ok), self.variant), file=out)
        print("  box dims      %r  expected %r  %s"
              % (self.box_dims, self.expected_dims,
                 _yes_no(self.dims_ok)), file=out)
        print("  reported      dt %r  rec %r  cap %r"
              % (self.dt, self.rec_shape, self.cap_shape), file=out)
        for key in self.missing:
            print("  missing       %s" % (key,), file=out)
        for key in self.unexpected:
            print("  unexpected    %s" % (key,), file=out)
        for note in self.notes:
            print("      %s" % _short(note, _W_NOTE), file=out)
        print("----", file=out)
        print(self.summary_line(), file=out)
        return None


def _inspect_box(report, npz, present):
    """Fill in variant_box's findings: a json dict whose dims are the box's."""
    if BOX_KEY not in present:
        report.notes.append("%s absent: this is not a variant capture"
                            % (BOX_KEY,))
        return
    text = _text_of(npz[BOX_KEY])
    if text is None:
        report.notes.append("%s is not a string (%s)"
                            % (BOX_KEY, npz[BOX_KEY].dtype))
        return
    try:
        box = json.loads(text)
    except ValueError as exc:
        report.notes.append("%s is not json: %s" % (BOX_KEY, exc))
        return
    if not isinstance(box, dict):
        report.notes.append("%s is json but not an object: %s"
                            % (BOX_KEY, type(box).__name__))
        return
    report.variant_box_ok = True
    report.variant = box.get("variant")
    dims = []
    for key in ("nx", "ny", "nz"):
        value = box.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            report.notes.append("%s has no integer %s: %r"
                                % (BOX_KEY, key, value))
            return
        dims.append(value)
    report.box_dims = tuple(dims)
    report.dims_ok = report.box_dims == report.expected_dims
    if not report.dims_ok:
        report.notes.append("box dims %r are not the %r this run is told"
                            % (report.box_dims, report.expected_dims))


def _inspect(report, npz):
    """Fill in every finding of an already-opened archive (see check)."""
    present = set(npz.files)
    report.missing = [k for k in EXPECTED_KEYS if k not in present]
    report.unexpected = sorted(present.difference(EXPECTED_KEYS))
    if report.missing:
        report.notes.append("%d of %d key(s) missing"
                            % (len(report.missing), len(EXPECTED_KEYS)))
    if report.unexpected:
        report.notes.append("%d key(s) outside the payload contract"
                            % (len(report.unexpected),))
    _inspect_box(report, npz, present)
    if "dt" in present:
        array = np.asarray(npz["dt"])
        report.dt = array.item() if array.size == 1 else None
    if "rec" in present:
        report.rec_shape = tuple(npz["rec"].shape)
    if "cap" in present:
        report.cap_shape = tuple(npz["cap"].shape)


def check(path, nx, ny, nz):
    """-> Report for ONE variant capture npz; never raises on a bad file."""
    report = Report(path, (nx, ny, nz))
    try:
        with np.load(path, allow_pickle=False) as npz:
            report.n_keys = len(npz.files)
            _inspect(report, npz)
    except Exception as exc:      # a bad file is a FINDING, not a crash
        report.n_keys = None
        report.ok = False
        report.notes.append("unreadable: %s: %s"
                            % (type(exc).__name__, exc))
        return report
    report.ok = not (report.missing or report.unexpected
                     or not report.variant_box_ok or not report.dims_ok)
    return report


#: The CLI's only shape; a box the runner cannot state is not certified.
_USAGE = "usage: check_variant_npz.py PATH --nx N --ny N --nz N"


def _parse(argv):
    """-> (path, (nx, ny, nz)), or None when argv is not usable."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0].startswith("-"):
        return None
    dims = {}
    rest = args[1:]
    for i in range(0, len(rest), 2):
        flag = rest[i]
        if flag not in ("--nx", "--ny", "--nz") or i + 1 >= len(rest):
            return None
        try:
            dims[flag[2:]] = int(rest[i + 1])
        except ValueError:
            return None
    if sorted(dims) != ["nx", "ny", "nz"]:
        return None
    return Path(args[0]), (dims["nx"], dims["ny"], dims["nz"])


def main(argv=None):
    """CLI: 0 certified, 1 a finding, 2 usage error or missing file."""
    parsed = _parse(argv)
    if parsed is None:
        print(_USAGE, file=sys.stderr)
        return 2
    path, dims = parsed
    if not path.is_file():
        print("check_variant_npz.py: no such file: %s" % (path,),
              file=sys.stderr)
        return 2
    report = check(path, *dims)
    if report.n_keys is None:
        print("check_variant_npz.py: cannot read %s: %s"
              % (path, report.notes[-1] if report.notes else "?"),
              file=sys.stderr)
        return 2
    report.render(sys.stdout)
    print("VERDICT %s %s" % (path.name, "OK" if report.ok else "BAD"))
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
