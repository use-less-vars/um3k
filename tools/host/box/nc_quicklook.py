#!/usr/bin/env python3
"""nc_quicklook.py -- one line of feedback per box3d dump, while a sweep is running.

usage:  python3 tools/host/box/nc_quicklook.py DUMP.npz

It answers two questions and nothing else:
  * is S_x flat along the line (i.e. does the run look like a propagating wave
    that is not leaking or ringing), quoted as peak-to-peak % over the feed-free
    part of the span?  Anything approaching 100 % is a standing wave or a broken
    run, not a tolerance matter.
  * does the phase along the line already give a beta close to k0?  Quoted as
    the excess (beta/k0 - 1)*1e6 in ppm, the same convention as
    box_width_verdict.py and flux_est.py, so it can be read against the
    recorded +6074.9 / +1859.3 / +653.4 / +392.2 ppm anchors.

WHY IT IS CHEAP, AND WHY IT PROJECTS.  This is a smoke test that runs in seconds
next to a solve that runs for an hour; it must be cheap and it must not pretend to
the accuracy of the estimators that decide anything.  The fitted amplitude is

    a(x) = < E_z(x,:), w > / < w, w >      w = E_z at the LAST station,

i.e. the field projected onto the transverse profile measured at the far end of
the line.  The projection is what makes the number usable at all: a plain
unweighted sum of E_z over the cross-section nearly cancels for the propagating
mode (E_z has both signs across the guide) and is left dominated by a near field
that decays by a factor ~600 along the line, so its phase slope is meaningless.
Measured against the two recorded dumps present in temp/box_width (nc18 and nc36
are not on disk), plain sum vs the flux-weighted anchor:

    nc24  -48,391 ppm  (anchor +1859.3)   ->  projection  +2,048 ppm
    nc30  -81,250 ppm  (anchor  +653.4)   ->  projection    +693 ppm

The projection lands within ~200 ppm of the flux-weighted anchor; the sum is two
orders of magnitude out.  This is still not the authority -- the authoritative
numbers come from

  * tools/host/box/box_width_verdict.py  (variable-projection fit of a single
    complex exponential on a half-wavelength window), and
  * temp/box_width/flux_est.py           (flux-weighted reciprocity amplitude),

and a disagreement between this line and those two is informative: it means the
window/weighting matters for that dump and this line must not be quoted.

CONVENTIONS -- all read off the dump, none assumed:
  * plane_station_x is in METRES (multiplied by 1e3 here, printed in mm).
  * phasors are S[f] = sum_n exp(-2j*pi*f*n*dt) v[n] with the time convention
    Re(V exp(+j*omega t)) (plane_convention, written by boxstudy itself).  A
    wave travelling towards +x therefore carries exp(-j*beta*x), so
        beta = -d(arg a)/dx
    with a positive beta for a forward wave.
  * S_x(x) = (1/2) Re[ sum_A E_y H_z* - sum_B E_z H_y* ] watts.  The dump's
    entries are mesh line integrals (E.dl on primal edges, H.dl on dual faces),
    so this is already a flux in watts with no area weight, and the two products
    sit on one lattice each (E_y/H_z on (ny, nz+1), E_z/H_y on (ny+1, nz)) --
    no interpolation.  See the header of temp/box_width/flux_est.py.
  * k0 = 2*pi*f0/c0 with f0 = 5827786408.327289 Hz -> 122.1413713 rad/m, the
    value box_width_verdict.py prints for every one of these runs.

MEMORY.  The station planes are (n_stations, ny, nz+1) complex128: at ny 216 a
single plane is ~70 MB, so the file is read with mmap_mode='r' and CHUNK
stations at a time (a few MB per array), never in one piece.
"""

import sys

import numpy as np

K0 = 122.1413713          # rad/m at f0 = 5827786408.327289 Hz (c0 = 299792458)
X_FREE_MM = 20.0          # feed-free region: the port/feed sits below ~20 mm
CHUNK = 16                # stations per read; keeps each plane slice < ~8 MB
NEED = ("plane_Ey", "plane_Ez", "plane_Hy", "plane_Hz", "plane_station_x")


def read_line(path):
    """Return (x_mm, Sx_watts, a_complex) for every station, chunked."""
    z = np.load(path, mmap_mode="r", allow_pickle=False)
    if not hasattr(z, "files"):
        raise ValueError("%s is not an .npz" % path)
    missing = [k for k in NEED if k not in z.files]
    if missing:
        raise KeyError("missing key(s) %s (has %s)"
                       % (", ".join(missing), ", ".join(z.files)))
    x = np.asarray(z["plane_station_x"], dtype=float) * 1e3      # m -> mm
    n = x.size
    if n < 8:
        raise ValueError("only %d stations -- nothing to fit" % n)
    # Reference transverse profile: the field at the LAST station.  Projecting on
    # it isolates the propagating mode (see the note on the plain sum up top).
    w = np.asarray(z["plane_Ez"][-1], dtype=complex).ravel()
    ww = float(np.real(np.vdot(w, w)))
    if not np.isfinite(ww) or ww <= 0.0:
        raise ValueError("degenerate transverse profile at the last station")
    sx = np.empty(n, dtype=float)
    amp = np.empty(n, dtype=complex)
    for i0 in range(0, n, CHUNK):
        sl = slice(i0, min(i0 + CHUNK, n))
        ey = np.asarray(z["plane_Ey"][sl])
        hz = np.asarray(z["plane_Hz"][sl])
        ez = np.asarray(z["plane_Ez"][sl])
        hy = np.asarray(z["plane_Hy"][sl])
        if not (ey.shape == hz.shape and ez.shape == hy.shape):
            raise ValueError("plane shapes disagree: Ey %s Hz %s / Ez %s Hy %s"
                             % (ey.shape, hz.shape, ez.shape, hy.shape))
        sx[sl] = 0.5 * np.real(np.sum(ey * np.conj(hz), axis=(1, 2))
                               - np.sum(ez * np.conj(hy), axis=(1, 2)))
        amp[sl] = ez.reshape(ez.shape[0], -1) @ np.conj(w) / ww
    return x, sx, amp


def main(argv):
    if len(argv) != 2:
        print("usage: nc_quicklook.py DUMP.npz", file=sys.stderr)
        return 2
    path = argv[1]
    try:
        x, sx, amp = read_line(path)
    except Exception as exc:                     # noqa: BLE001 - one-line tool
        print("quicklook: %s: %s" % (path, exc), file=sys.stderr)
        return 2

    # peak-to-peak of S_x over the feed-free part of the span
    mask = np.isfinite(sx) & (x >= X_FREE_MM)
    if mask.sum() < 4:
        mask = np.isfinite(sx)
    s = sx[mask]
    mean = float(np.mean(s))
    p2p = 100.0 * float(np.ptp(s)) / abs(mean) if mean != 0.0 else float("nan")

    # full-line beta: -d(arg a)/dx on the unwrapped phase, all stations
    ok = np.isfinite(np.real(amp)) & np.isfinite(np.imag(amp))
    xf = x[ok]
    ph = np.unwrap(np.angle(amp[ok]))
    beta = -float(np.polyfit(xf, ph, 1)[0])      # x in mm -> beta in rad/mm
    beta *= 1e3                                  # -> rad/m
    ppm = (beta / K0 - 1.0) * 1e6

    print("%s  nst %d  x %.4f..%.4f mm  Sx p2p (x>=%.0f mm) %7.3f %%"
          "  beta/k0 %.8f  excess %+9.1f ppm  [Ez projected on the end"
          " profile, full line, k0=%.7f]"
          % (path.rsplit("/", 1)[-1], x.size, x[0], x[-1], X_FREE_MM, p2p,
             beta / K0, ppm, K0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
