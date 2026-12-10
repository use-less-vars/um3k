#!/usr/bin/env python3
"""inspect_field.py - raw complex field amplitudes from a C9 pulse-capture npz.

WHAT THIS IS
    A model-free measurement instrument for a FUTURE, not-yet-written
    pre-registered study.  For each SPEC -- KEY (a 1-D array) or KEY:COL
    (column COL of a 2-D array) -- it prints the direct discrete-time
    Fourier transform

        X(f) = dt * sum_{n=0}^{N-1} x[n] * exp(-2j*pi*f*n*dt)

    evaluated by plain complex summation, and for a pair of equal-length
    arrays it prints the amplitude ratio plus the branch-ambiguous
    propagation-constant candidates that follow from that one ratio.

    That formula is this tool's sign convention, and every run's header repeats
    it because it decides the SIGN of a measured phase step: a producer that
    accumulates phasors as sum x[n]*exp(+2j*pi*f*n*dt) reports the NEGATED
    phase for the same signal, in which case a phase difference from that
    producer and arg(X_B/X_A) from this tool differ in sign while their
    magnitudes agree.  Reconciling the two conventions is the caller's job.
    This tool states only its own.

WHAT THIS IS NOT, AND MUST NEVER BECOME
    * It is not a second estimator for any criterion that has already been
      evaluated and closed.  It reports raw complex amplitudes only.  There is
      no difference, ratio, deviation, ppm, residual norm, tolerance,
      threshold or pass/fail quantity between two DIFFERENT records anywhere
      in this file, and no code path here opens two records to compare them.
      A future pre-registered study may consume these numbers; this file does
      not decide anything about them.
    * It resolves no phase branch.  For a --pair run it prints every
      candidate beta_k = (arg(X_B/X_A) + 2*pi*k) / separation for k = -3..3
      and states that no candidate is preferred.  It does not unwrap across
      frequency, fit a line across frequencies, or extrapolate.
    * It writes nothing.  The archive is opened read-only with
      numpy.load(path, allow_pickle=False); no file, directory, temp file or
      cache is created for writing, and output goes to stdout/stderr only.

NO FFT, EVER
    The DTFT above is the definition.  No numpy.fft, no scipy, no scipy.fft,
    and no Goertzel/CZT shortcut: plain summation only.  That is enforced at
    runtime as well as by convention -- _assert_no_fft() is called once at
    module import time and raises RuntimeError if an FFT implementation is
    loaded in the process (`--self-test` check guard_rejects_fft proves it).

EXIT CODES
    0  success
    2  usage or data error (bad arguments, missing key, wrong rank,
       non-finite data, unreadable archive, refusal cases)
    3  self-test failure
    Nothing else.  Foreseeable usage errors are reported on stderr prefixed
    "inspect_field: error: " and never as a traceback.
"""

from __future__ import annotations

import argparse
import math
import sys

import numpy as np

__all__ = ["dtft", "geometric_sum", "run_self_test", "main"]


# ---------------------------------------------------------------------------
# no-FFT guard
# ---------------------------------------------------------------------------

#: Module names whose presence would mean the transform was delegated to a
#: library FFT implementation.  numpy.fft and scipy.fft both land in sys.modules
#: under these exact names, so the guard sees them whether or not they were
#: imported by this file.
_BANNED_MODULES = ("scipy", "scipy.fft", "numpy.fft")


def _assert_no_fft(modules=None):
    """Raise RuntimeError if any FFT implementation is loaded.

    MODULES is a name -> object mapping and defaults to the live sys.modules,
    so the same function both polices this process at import time and can be
    tested with an injected mapping (see the guard_rejects_fft self-test).
    """
    mapping = sys.modules if modules is None else modules
    present = [name for name in _BANNED_MODULES if name in mapping]
    if present:
        raise RuntimeError(
            "inspect_field evaluates the DTFT by direct summation and refuses "
            "to run in a process where an FFT implementation is loaded: "
            + ", ".join(present)
        )


# End of the import block: police the process once, at import time.
_assert_no_fft()


# ---------------------------------------------------------------------------
# the transform itself
# ---------------------------------------------------------------------------

def dtft(values, f, dt):
    """X(f) = dt * sum_{n=0}^{N-1} values[n] * exp(-2j*pi*f*n*dt).

    Direct complex summation over the supplied samples, n indexing the array
    from 0.  The phase reference is n=0 of the array handed in.
    """
    x = np.asarray(values)
    n = np.arange(x.size, dtype=np.float64)
    return complex(dt * np.sum(x * np.exp(-2j * np.pi * (f * dt) * n)))


def geometric_sum(delta, n, dt):
    """sum_{k=0}^{n-1} exp(1j*2*pi*delta*k*dt), from the closed form.

    delta == 0 returns exactly n (the branch that would divide by zero is
    taken first, so the general branch is never reached with a zero
    denominator).
    """
    if delta == 0.0:
        return complex(float(n), 0.0)
    denominator = math.sin(math.pi * delta * dt)
    if denominator == 0.0:
        raise ZeroDivisionError(
            "geometric_sum: delta=%r is a multiple of 1/dt=%r, so the closed "
            "form is singular" % (delta, 1.0 / dt)
        )
    magnitude = math.sin(math.pi * delta * n * dt) / denominator
    phase = math.pi * delta * (n - 1) * dt
    return complex(magnitude * math.cos(phase), magnitude * math.sin(phase))


def _rel(got, want):
    """|got - want| / |want|, exact equality giving 0.0 and a zero want inf."""
    if got == want:
        return 0.0
    if want == 0:
        return float("inf")
    return abs(got - want) / abs(want)


# ---------------------------------------------------------------------------
# self-test: exact-analytic checks, no randomness, relative tolerance 1e-12
# ---------------------------------------------------------------------------

#: Relative tolerance for every analytical check below.  Not adjusted per
#: check: one value, 1e-12, for all of them.
RELTOL = 1e-12

# Fixed self-test constants.  dt = 1e-12 s with N = 4096 gives a DFT bin
# spacing 1/(N*dt) = 2.44140625e8 Hz, so the frequencies below are either
# clearly inside a bin (off-grid) or exactly on one (the control).
ST_N = 4096
ST_DT = 1e-12
ST_BIN = 1.0 / (ST_N * ST_DT)         # 2.44140625e8 Hz
ST_F0 = 1.3e9                          # 5.32... bins -> off-grid
ST_A = 2.5
ST_PHI = 0.7
ST_F1 = 1.3e9
ST_F2 = 1.3e9 + 3.7e7                  # delta = 3.7e7 Hz, off-grid
ST_A1 = 1.5
ST_A2 = 0.25
ST_C = 0.75
ST_K_ON = 5                            # on-grid control bin
ST_K_ON2 = 7                           # a different on-grid bin


def _st_axis():
    return np.arange(ST_N, dtype=np.float64)


def _check_single_exponential_offbin():
    """A single off-grid exponential is recovered exactly at its own frequency."""
    n = _st_axis()
    x = ST_A * np.exp(1j * (2.0 * np.pi * ST_F0 * n * ST_DT + ST_PHI))
    got = dtft(x, ST_F0, ST_DT)
    want = ST_A * ST_N * ST_DT * complex(math.cos(ST_PHI), math.sin(ST_PHI))
    rel = _rel(got, want)
    # Proof that the case really is off-bin: the record spans a non-integer
    # number of cycles, and the DTFT magnitude at the NEAREST grid bin is
    # materially below A*N*dt (scalloping).  Both are analytic, not tuned.
    pos = ST_F0 * ST_N * ST_DT
    nearest = round(pos)
    offset = abs(pos - nearest)
    f_nearest = nearest / (ST_N * ST_DT)
    rel_at_nearest = abs(dtft(x, f_nearest, ST_DT)) / (ST_A * ST_N * ST_DT)
    imag_frac = abs(want.imag) / (ST_A * ST_N * ST_DT)
    ok = (rel <= RELTOL and offset > 0.1 and rel_at_nearest < 0.99
          and imag_frac > 1e-3)
    detail = (
        "|X(f0)-A*N*dt*exp(i*phi)|/|A*N*dt*exp(i*phi)| = %.3e (<= %.0e); "
        "off-grid: f0*N*dt = %.6f cycles, %.6f from the nearest bin; "
        "|X(f_nearest)|/(A*N*dt) = %.6f (< 0.99); |Im|/(A*N*dt) = %.6f (> 1e-3)"
        % (rel, RELTOL, pos, offset, rel_at_nearest, imag_frac)
    )
    return ok, detail


def _check_two_exponential_closed_form():
    """Two exponentials: the leakage of the second is the closed-form series."""
    n = _st_axis()
    x = (ST_A1 * np.exp(1j * 2.0 * np.pi * ST_F1 * n * ST_DT)
         + ST_A2 * np.exp(1j * 2.0 * np.pi * ST_F2 * n * ST_DT))
    delta = ST_F2 - ST_F1
    g = geometric_sum(delta, ST_N, ST_DT)
    got = dtft(x, ST_F1, ST_DT)
    want = ST_A1 * ST_N * ST_DT + ST_A2 * ST_DT * g
    rel = _rel(got, want)
    leak = dtft(ST_A2 * np.exp(1j * 2.0 * np.pi * ST_F2 * n * ST_DT), ST_F1, ST_DT)
    want_leak = abs(ST_A2) * ST_DT * abs(
        math.sin(math.pi * delta * ST_N * ST_DT) / math.sin(math.pi * delta * ST_DT)
    )
    rel_leak = _rel(abs(leak), want_leak)
    ok = rel <= RELTOL and rel_leak <= RELTOL
    detail = (
        "numeric vs A1*N*dt + A2*dt*G(delta): rel = %.3e (<= %.0e); "
        "|leakage| = %.17g vs |A2|*dt*|sin(pi*delta*N*dt)/sin(pi*delta*dt)| = "
        "%.17g, rel = %.3e (<= %.0e); delta = %.17g Hz"
        % (rel, RELTOL, abs(leak), want_leak, rel_leak, RELTOL, delta)
    )
    return ok, detail


def _check_dc_plus_exponential():
    """A DC term plus an exponential: the DC leaks in as a closed-form series."""
    n = _st_axis()
    x = ST_C + ST_A * np.exp(1j * 2.0 * np.pi * ST_F0 * n * ST_DT)
    got = dtft(x, ST_F0, ST_DT)
    want = ST_A * ST_N * ST_DT + ST_C * ST_DT * geometric_sum(-ST_F0, ST_N, ST_DT)
    rel = _rel(got, want)
    ok = rel <= RELTOL
    detail = (
        "numeric vs A*N*dt + C*dt*G(-f0): rel = %.3e (<= %.0e); "
        "C = %.17g, A = %.17g, f0 = %.17g Hz" % (rel, RELTOL, ST_C, ST_A, ST_F0)
    )
    return ok, detail


def _check_grid_alignment_control():
    """On-grid tones: exact recovery, and exactly zero closed-form leakage."""
    n = _st_axis()
    f_on = ST_K_ON * ST_BIN
    x = ST_A * np.exp(1j * (2.0 * np.pi * f_on * n * ST_DT + ST_PHI))
    got = dtft(x, f_on, ST_DT)
    want = ST_A * ST_N * ST_DT * complex(math.cos(ST_PHI), math.sin(ST_PHI))
    rel = _rel(got, want)
    # Second on-grid tone at a different bin, observed at f_on: the geometric
    # series spans a whole number of cycles, so the leakage is analytic zero.
    delta = (ST_K_ON2 - ST_K_ON) * ST_BIN
    g = geometric_sum(delta, ST_N, ST_DT)
    rel_closed = abs(g) / ST_N
    leak = dtft(ST_A2 * np.exp(1j * 2.0 * np.pi * (ST_K_ON2 * ST_BIN) * n * ST_DT),
                f_on, ST_DT)
    rel_numeric = abs(leak) / (abs(ST_A2) * ST_N * ST_DT)
    ok = rel <= RELTOL and rel_closed <= RELTOL and rel_numeric <= RELTOL
    detail = (
        "on-grid recovery rel = %.3e (<= %.0e); closed-form leakage |G|/N = "
        "%.3e (<= %.0e); numeric on-grid leakage/(A2*N*dt) = %.3e (<= %.0e); "
        "bins %d and %d of %.17g Hz"
        % (rel, RELTOL, rel_closed, RELTOL, rel_numeric, RELTOL,
           ST_K_ON, ST_K_ON2, ST_BIN)
    )
    return ok, detail


def _check_guard_rejects_fft():
    """The no-FFT guard rejects injected FFT modules and passes the live one."""
    for name in ("numpy.fft", "scipy.fft", "scipy"):
        try:
            _assert_no_fft({name: object()})
        except RuntimeError:
            pass
        else:
            return False, "injected %r was NOT rejected" % (name,)
    try:
        _assert_no_fft({})
    except RuntimeError as exc:
        return False, "an empty mapping was rejected: %s" % (exc,)
    try:
        _assert_no_fft(sys.modules)
    except RuntimeError as exc:
        return False, "the live sys.modules FAILED the guard: %s" % (exc,)
    return True, ("numpy.fft, scipy.fft and scipy each rejected; an empty mapping "
                  "and the live sys.modules both pass")


#: (name, callable) in print order; each callable returns (ok, detail).
_SELF_TESTS = (
    ("single_exponential_offbin", _check_single_exponential_offbin),
    ("two_exponential_closed_form", _check_two_exponential_closed_form),
    ("dc_plus_exponential", _check_dc_plus_exponential),
    ("grid_alignment_control", _check_grid_alignment_control),
    ("guard_rejects_fft", _check_guard_rejects_fft),
)


def run_self_test():
    """Run every analytical check; return 0 when all pass, 3 otherwise."""
    passed = 0
    for name, check in _SELF_TESTS:
        ok, detail = check()
        if ok:
            passed += 1
        print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    total = len(_SELF_TESTS)
    print("SELF-TEST %d/%d PASSED (exact analytic checks, no randomness, "
          "relative tolerance %.0e)" % (passed, total, RELTOL))
    return 0 if passed == total else 3


# ---------------------------------------------------------------------------
# archive access (read-only, allow_pickle=False, never allow_pickle=True)
# ---------------------------------------------------------------------------

class _UsageError(Exception):
    """A foreseeable usage or data error: exit 2, one stderr line, no traceback."""


def _open_archive(path):
    try:
        return np.load(path, allow_pickle=False)
    except OSError as exc:
        raise _UsageError("cannot read npz %r: %s" % (path, exc))
    except ValueError as exc:
        raise _UsageError("cannot read npz %r with allow_pickle=False: %s"
                          % (path, exc))


def _fetch(handle, key, path):
    try:
        return handle[key]
    except KeyError:
        raise _UsageError("key %r is not in %r; use --list to see the available "
                          "keys" % (key, path))
    except ValueError as exc:
        raise _UsageError("key %r of %r needs pickle (object dtype) and is "
                          "refused: %s" % (key, path, exc))


def _scalar_seconds(handle, key, path):
    """The scalar stored under KEY as a positive finite float, or None."""
    if key not in handle.files:
        return None
    array = _fetch(handle, key, path)
    if array.shape != ():
        raise _UsageError("key %r is not a scalar (shape %s); pass --dt to "
                          "supply the timestep" % (key, (array.shape,)))
    try:
        value = float(array)
    except (TypeError, ValueError):
        raise _UsageError("key %r (dtype %s) is not a number; pass --dt to "
                          "supply the timestep" % (key, array.dtype))
    return value


def _resolve_dt(handle, path, dt_key, dt_override):
    """(dt, source) for this run: --dt wins over --dt-key."""
    if dt_override is not None:
        if not math.isfinite(dt_override) or dt_override <= 0.0:
            raise _UsageError("--dt must be a positive finite number of seconds, "
                              "got %r" % (dt_override,))
        return float(dt_override), "--dt override (wins over --dt-key)"
    value = _scalar_seconds(handle, dt_key, path)
    if value is None:
        raise _UsageError("no key %r in %r to supply dt; pass --dt or --dt-key"
                          % (dt_key, path))
    if not math.isfinite(value) or value <= 0.0:
        raise _UsageError("dt from key %r is %r; a positive finite number of "
                          "seconds is required (pass --dt)" % (dt_key, value))
    return value, "key %r from the npz" % (dt_key,)


def _split_spec(spec):
    """(KEY, COL) from SPEC, which is KEY or KEY:COL.

    COL is taken from after the LAST ':' and only when that tail is a string
    of ASCII digits; otherwise the whole SPEC is a KEY (so a key that itself
    contains a colon, but is not followed by digits, still works).
    """
    key, _, tail = spec.rpartition(":")
    if key and tail.isascii() and tail.isdigit():
        return key, int(tail)
    return spec, None


def _as_series(handle, spec, path, option="--series"):
    """(key, column, shape, values) for a validated SPEC series.

    A SPEC with a column takes arr[:, COL] of a 2-D array; a SPEC without one
    requires a 1-D array.  The SELECTED series must be finite and hold at
    least two samples.  OPTION names the flag in the usage message.
    """
    key, column = _split_spec(spec)
    array = np.asarray(_fetch(handle, key, path))
    if array.dtype.kind not in ("f", "i", "u", "c"):
        raise _UsageError("%r has dtype %s, which is not a real or complex "
                          "numeric series" % (key, array.dtype))
    if column is None:
        if array.ndim != 1:
            if array.ndim == 2:
                raise _UsageError(
                    "%s %r is a 2-D array of shape %s; select one column with "
                    "'%s:COL' where COL is 0..%d"
                    % (option, key, tuple(array.shape), key, array.shape[1] - 1))
            raise _UsageError("%r has shape %s; a series must be 1-D"
                              % (key, tuple(array.shape)))
        values = array
    else:
        if array.ndim != 2:
            raise _UsageError(
                "%s %r selects column %d, but %r has shape %s; column selection "
                "needs a 2-D array (use %r for the 1-D series)"
                % (option, spec, column, key, tuple(array.shape), key))
        if not 0 <= column < array.shape[1]:
            raise _UsageError(
                "%s %r is out of range for %r of shape %s; COL must be 0..%d"
                % (option, spec, key, tuple(array.shape), array.shape[1] - 1))
        values = array[:, column]
    if values.size < 2:
        raise _UsageError("%r has N=%d; at least 2 samples are required"
                          % (spec, int(values.size)))
    finite = np.isfinite(values)
    if not bool(np.all(finite)):
        index = int(np.flatnonzero(~finite)[0])
        raise _UsageError("%r is not finite at index %d (value %r)"
                          % (spec, index, values[index]))
    kind = values.dtype.kind
    return (key, column, tuple(array.shape),
            values.astype(np.complex128 if kind == "c" else np.float64))


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------

_BANNER = (
    "================================================================",
    "EXPLORATORY / NOT A REGISTERED COMPARISON",
    "This tool reports raw complex amplitudes. It implements no",
    "estimator, no criterion, and no cross-record comparison.",
    "================================================================",
)

_FINAL_LINE = "NO ACCEPTANCE STATISTIC was computed by this tool."

_PHASE_REF = "phase of X(f), referenced to n=0 of the supplied series"

_BRANCH_NOTE = "The branch is NOT resolved by this tool and no candidate is preferred."

_CONVENTION_LINE = (
    "transform  : X(f) = dt * sum_n x[n] * exp(-2j*pi*f*n*dt)"
)
_CONVENTION_WARN = (
    "convention : a producer accumulating exp(+2j*pi*f*n*dt) reports the "
    "NEGATED phase; confirm before reading arg(X_B/X_A) as +beta*d"
)


def _print_banner():
    for line in _BANNER:
        print(line)


def _print_final():
    print(_FINAL_LINE)


def _print_header(path, dt, source):
    print("npz        : %s" % (path,))
    print("dt         : %r s   [source: %s]" % (dt, source))
    print(_CONVENTION_LINE)
    print(_CONVENTION_WARN)


def _describe(array):
    """The min/max column for --list, or a short note for non-numeric keys."""
    if array.dtype.kind == "c":
        return "re [%r, %r] im [%r, %r]" % (
            complex(np.min(array.real)).real, complex(np.max(array.real)).real,
            complex(np.min(array.imag)).real, complex(np.max(array.imag)).real,
        )
    if array.dtype.kind in ("f", "i", "u", "b"):
        if array.shape == ():
            return "value %r" % (array.item(),)
        return "[%r, %r]" % (array.min().item(), array.max().item())
    if array.shape == ():
        return "value %r" % (array.item(),)
    return "non-numeric, no min/max"


def _column_specs(key, array):
    """The usable column SPECs for a 2-D numeric array, or None."""
    if array.ndim != 2 or array.dtype.kind not in ("f", "i", "u", "c"):
        return None
    return "  %s  %s  shape=%s  ->  column SPECs: %s" % (
        key, array.dtype, tuple(array.shape),
        " ".join("%s:%d" % (key, col) for col in range(array.shape[1])))


def _series_header(spec, key, column, shape, n, dt, source):
    """One line naming exactly what was selected, printed before its numbers."""
    column_note = "" if column is None else " column=%d" % (column,)
    return ("series %s  array=%r shape=%s%s  N=%d  dt=%r s (source: %s)"
            % (spec, key, tuple(shape), column_note, n, dt, source))


def _render_list(handle, path, dt_key):
    rows = []
    for key in sorted(handle.files):
        array = _fetch(handle, key, path)
        rows.append((key, str(array.dtype), str(array.shape), _describe(array),
                     _column_specs(key, array)))
    dt = _scalar_seconds(handle, dt_key, path)
    _print_banner()
    print("npz        : %s" % (path,))
    print("arrays     : %d" % (len(rows),))
    print("")
    print("%-28s %-22s %-14s %s" % ("key", "dtype", "shape", "min / max"))
    print("%-28s %-22s %-14s %s" % ("-" * 28, "-" * 22, "-" * 14, "-" * 40))
    for key, dtype, shape, note, hints in rows:
        print("%-28s %-22s %-14s %s" % (key, dtype, shape, note))
        if hints is not None:
            print(hints)
    print("")
    if dt is None:
        print("dt         : (no scalar under key %r; pass --dt to supply it)"
              % (dt_key,))
    else:
        print("dt         : %r s   [source: key %r]" % (dt, dt_key))
    _print_final()
    return 0


def _render_series(handle, path, specs, freqs, dt_key, dt_override):
    dt, source = _resolve_dt(handle, path, dt_key, dt_override)
    series = [_as_series(handle, spec, path, "--series") for spec in specs]
    _print_banner()
    _print_header(path, dt, source)
    for spec, (key, column, shape, values) in zip(specs, series):
        print(_series_header(spec, key, column, shape, values.size, dt, source))
        print("index range: 0..%d   (N = %d)" % (values.size - 1, values.size))
        for f in freqs:
            x = dtft(values, f, dt)
            print("f = %r Hz" % (f,))
            print("    real        : %r" % (x.real,))
            print("    imag        : %r" % (x.imag,))
            print("    magnitude   : %r" % (abs(x),))
            print("    phase (deg) : %r   (%s)"
                  % (math.degrees(math.atan2(x.imag, x.real)), _PHASE_REF))
    _print_final()
    return 0


def _render_pair(handle, path, spec_a, spec_b, separation, freqs, dt_key, dt_override):
    if separation is None:
        raise _UsageError("--separation METRES is required with --pair")
    if not math.isfinite(separation) or separation <= 0.0:
        raise _UsageError("--separation must be a positive finite number of "
                          "metres, got %r" % (separation,))
    dt, source = _resolve_dt(handle, path, dt_key, dt_override)
    a = _as_series(handle, spec_a, path, "--pair")[3]
    b = _as_series(handle, spec_b, path, "--pair")[3]
    if a.size != b.size:
        raise _UsageError("--pair %r has N=%d and %r has N=%d; the two series "
                          "must be the same length" % (spec_a, a.size, spec_b, b.size))
    _print_banner()
    _print_header(path, dt, source)
    print("pair       : A=%s   B=%s" % (spec_a, spec_b))
    print("separation = %r m (supplied by the caller; NOT derived from the "
          "record)" % (separation,))
    print("index range: 0..%d   (N = %d)" % (a.size - 1, a.size))
    print(_BRANCH_NOTE)
    for f in freqs:
        xa = dtft(a, f, dt)
        xb = dtft(b, f, dt)
        if xa == 0:
            raise _UsageError("X_A(%r) is exactly zero, so X_B/X_A is undefined"
                              % (f,))
        ratio = xb / xa
        arg = math.atan2(ratio.imag, ratio.real)
        print("f = %r Hz" % (f,))
        print("    |X_B/X_A|       : %r" % (abs(ratio),))
        print("    arg(X_B/X_A) deg: %r" % (math.degrees(arg),))
        print("    beta candidates, beta_k = (arg(X_B/X_A) + 2*pi*k) / separation:")
        print("      %-3s %s" % ("k", "beta_k (rad/m)"))
        for k in range(-3, 4):
            beta = (arg + 2.0 * math.pi * k) / separation
            print("      %-3d %r" % (k, beta))
    _print_final()
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser():
    parser = argparse.ArgumentParser(
        prog="inspect_field.py",
        description=(
            "Raw complex amplitudes from a C9 pulse-capture npz, by direct DTFT "
            "summation. Exploratory only: this tool implements no estimator, no "
            "criterion and no cross-record comparison, and reports no "
            "acceptance statistic."
        ),
        epilog=(
            "modes (exactly one): --self-test | --list | --series ... | "
            "--pair A B\n"
            "exit codes: 0 success, 2 usage/data error, 3 self-test failure\n"
            "no FFT is used anywhere: the DTFT is a plain complex summation, and "
            "the process refuses to run with numpy.fft or scipy loaded\n"
            "every run against an npz writes nothing: the archive is opened "
            "read-only with allow_pickle=False"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        add_help=True,
    )
    parser.add_argument("--self-test", action="store_true",
                        help="run the exact-analytic self-test and exit "
                             "(0 when all checks pass, 3 otherwise)")
    parser.add_argument("--list", dest="list_mode", action="store_true",
                        help="print every key in the npz with dtype, shape and "
                             "min/max, plus any scalar dt; exit 0")
    parser.add_argument("--npz", metavar="PATH", default=None,
                        help="path to a pulse-capture .npz, opened read-only "
                             "with allow_pickle=False")
    parser.add_argument("--series", metavar="SPEC", action="append", default=[],
                        help="a series to transform at each --f; SPEC is either "
                             "KEY for a 1-D real or complex array, or KEY:COL "
                             "for column COL of a 2-D array (COL is 0-based; "
                             "--list prints the usable column SPECs); repeatable")
    parser.add_argument("--pair", metavar=("SPEC_A", "SPEC_B"), nargs=2, default=None,
                        help="two series of equal length, each SPEC written as "
                             "KEY or KEY:COL: prints X_B/X_A and the "
                             "branch-ambiguous beta candidates")
    parser.add_argument("--separation", metavar="METRES", type=float, default=None,
                        help="distance between the two --pair planes, in metres "
                             "(must be > 0); required with --pair")
    parser.add_argument("--f", metavar="HZ", type=float, action="append", default=[],
                        help="frequency in Hz; repeatable, required with --series "
                             "and --pair")
    parser.add_argument("--dt-key", metavar="NAME", default="dt",
                        help="npz key holding the scalar timestep (default: dt)")
    parser.add_argument("--dt", metavar="SECONDS", type=float, default=None,
                        help="explicit timestep in seconds; wins over --dt-key, "
                             "and the source used is printed")
    return parser


def _run(args):
    modes = [bool(args.self_test), bool(args.list_mode),
             bool(args.series), bool(args.pair)]
    if sum(modes) != 1:
        raise _UsageError("choose exactly one of --self-test, --list, "
                          "--series, --pair")
    if args.self_test:
        return run_self_test()

    if not args.npz:
        raise _UsageError("--npz PATH is required for this mode")

    freqs = list(args.f)
    if args.series or args.pair:
        if not freqs:
            raise _UsageError("--f HZ is required (repeatable) with --series/--pair")
        for f in freqs:
            if not math.isfinite(f):
                raise _UsageError("--f must be finite, got %r" % (f,))

    handle = _open_archive(args.npz)
    try:
        if args.list_mode:
            return _render_list(handle, args.npz, args.dt_key)
        if args.series:
            return _render_series(handle, args.npz, args.series, freqs,
                                  args.dt_key, args.dt)
        return _render_pair(handle, args.npz, args.pair[0], args.pair[1],
                            args.separation, freqs, args.dt_key, args.dt)
    finally:
        handle.close()


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except _UsageError as exc:
        print("inspect_field: error: %s" % (exc,), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
