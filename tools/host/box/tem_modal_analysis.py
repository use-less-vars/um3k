"""TEM modal analysis of a saved boxstudy cross-section dump (committed driver).

This is the promoted, self-contained version of the two-wave TEM-projection
study recorded in ``temp/box_width/tem_projection_report.md``.  It reproduces
that report's headline numbers from the saved plane dumps, offline, with
numpy/scipy only.

The TEM transverse profile solve and the projection are NOT re-implemented
here: they come from ``tools/host/box/tem_project.py``
(``laplace_tem``, ``project``, ``two_wave_fit``, ``phase_beta``,
``alpha_of``).  This module only adds the case geometry, the per-station E/H
projection, the synthetic data constructors and the report-shaped tables.

Subcommands
-----------
    synthetic   synthetic validation: end-to-end round trip, |R| recovery,
                omitted-constant bias sweep, non-orthogonal contamination table
    fits        PEC two-wave fits: old window, full line, 25-window grid
    impedance   H projection leg: |A_H|/|A_E| flatness, Z_c -> beta/k0 - 1
    ripple      lambda/2 ripple bound on |A_H|/|A_E| (PEC and PML)
    decay       amplitude decay of |A_E| and |A_H| along the whole line
    selftest    fast consistency checks; needs no dump
    all         every numeric subcommand except selftest (default)

Usage
-----
    python3 tools/host/box/tem_modal_analysis.py all
    python3 tools/host/box/tem_modal_analysis.py decay
    python3 tools/host/box/tem_modal_analysis.py selftest
    python3 tools/host/box/tem_modal_analysis.py --window-sweep 6:42:3

The dumps are large (~60-105 MB) and are not part of the repository; override
the paths with ``--pec-dump`` / ``--pml-dump``.  Nothing here writes files.

The dump is read one station slab at a time (``--reader stream``, the default,
``--slab`` rows per slab): ``np.load`` cannot mmap an ``.npz``, so the legacy
``--reader npzload`` path holds every member it touches in memory at once.
"""

from __future__ import annotations

import argparse
import os
import sys
import zipfile

import numpy as np

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
try:                                            # normal package import
    from tools.host.box import tem_project as tp
except ImportError:                             # run from inside the directory
    import tem_project as tp

#: Yee cell, m (the run's mesh: 0.2666... mm).
CELL = 2.6666666666666664e-04
#: The exact fundamental-mode wavenumber of the run, rad/m (5.8278 GHz).
K0 = tp.K0_DEFAULT
#: Free-space impedance, ohm.
ETA0 = 376.730313668

PEC_DEFAULT = os.path.join(_ROOT, "temp/box_width/dump_box_base_pec.npz")
PML_DEFAULT = os.path.join(_ROOT, "temp/sheet-large/host_runs/dump_box_base.npz")

#: The two windows of the study, m.  W1 = "previous window", W2 = full line.
W1 = (0.068533333333333333, 0.1048)
W2 = (0.0048, 0.1128)

#: Cross-section geometry per case: (ny, nz, k_strip, strip node range in y).
GEOM = {
    "pec": dict(ny=48, nz=33, k_strip=6, strip=(18, 30)),
    "pml": dict(ny=60, nz=33, k_strip=6, strip=(24, 36)),
}

#: Station rows held in memory at once by the streaming reader (``--slab``).
SLAB_DEFAULT = 16
#: Window starts per swept length in ``--window-sweep``.
NSWEEP = 5
#: Dump readers: ``stream`` (memory-bounded, default) and ``npzload`` (legacy).
READERS = ("stream", "npzload")
READER_DEFAULT = "stream"


# --------------------------------------------------------- 0. the dump reader
def _npy_header(fp):
    """Read one ``.npy`` header off an open binary stream; leave it at the data.

    Only the header is consumed: the payload stays on disk, so the caller can
    ``seek``/``read`` the station rows it wants.  Returns
    ``(shape, dtype, fortran_order)``.
    """
    version = np.lib.format.read_magic(fp)
    if version == (1, 0):
        shape, fortran, dtype = np.lib.format.read_array_header_1_0(fp)
    elif version == (2, 0):
        shape, fortran, dtype = np.lib.format.read_array_header_2_0(fp)
    else:                                   # (3, 0) headers of recent numpy
        shape, fortran, dtype = np.lib.format._read_array_header(fp, version)
    return tuple(int(n) for n in shape), np.dtype(dtype), bool(fortran)


def _read_exact(fp, nbytes):
    """Read exactly ``nbytes`` bytes (a zip stream may return short reads)."""
    out = []
    while nbytes > 0:
        chunk = fp.read(nbytes)
        if not chunk:
            raise ValueError("short member: wanted %d more bytes" % nbytes)
        out.append(chunk)
        nbytes -= len(chunk)
    return b"".join(out)


class DumpStream:
    """Memory-bounded reader for a boxstudy ``.npz`` plane dump.

    An ``.npz`` is a zip of ``.npy`` members, so ``np.load`` cannot mmap it:
    every member it touches is decompressed whole (for the K=12 dump that is
    ~100 MB per field component).  This reader takes each member's own ``.npy``
    header (so the per-component Yee cross-section comes from the file, never
    from the assumed geometry) and then pulls only the station rows asked for.
    The resident cost is one slab of ``--slab`` stations, not one member.
    """

    def __init__(self, path, block="plane", slab=SLAB_DEFAULT):
        self.path = path
        self.block = block
        self.slab = max(1, int(slab))
        self._zip = zipfile.ZipFile(path)
        self._lay = {}
        self._small = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self._zip.close()

    def _member(self, name):
        return self.block + "_" + name

    def has(self, name):
        return self._member(name) + ".npy" in self._zip.namelist()

    def _layout(self, name):
        """(shape, dtype, data offset in the member, bytes per station row)."""
        key = self._member(name)
        if key not in self._lay:
            with self._zip.open(key + ".npy") as fp:
                shape, dtype, fortran = _npy_header(fp)
                offset = fp.tell()
            if fortran and len(shape) > 1:
                raise ValueError("%s member is Fortran-ordered" % key)
            rowbytes = int(np.prod(shape[1:], dtype=np.int64)) * dtype.itemsize
            self._lay[key] = (shape, dtype, offset, rowbytes)
        return self._lay[key]

    def header(self, name):
        """(shape, dtype) of member ``<block>_<name>``, parsed, not loaded."""
        shape, dtype, _, _ = self._layout(name)
        return shape, dtype

    def shape(self, name):
        return self._layout(name)[0]

    def load(self, name):
        """Read a whole (small) member: scalars, station coordinates."""
        key = self._member(name)
        if key not in self._small:
            shape, dtype, offset, _ = self._layout(name)
            if int(np.prod(shape, dtype=np.int64)) > 65536:
                raise ValueError("refusing to load %s whole (%s)" % (key, shape))
            with self._zip.open(key + ".npy") as fp:
                fp.seek(offset)
                buf = _read_exact(fp, int(np.prod(shape, dtype=np.int64))
                                  * dtype.itemsize)
            self._small[key] = np.frombuffer(buf, dtype=dtype).reshape(shape)
        return self._small[key]

    def rows(self, name, i0=0, i1=None):
        """Stations ``i0:i1`` of one member: exactly one slab-sized read."""
        shape, dtype, offset, rowbytes = self._layout(name)
        n = shape[0]
        i0 = max(int(i0), 0)
        i1 = n if i1 is None else min(int(i1), n)
        if i1 <= i0:
            return np.empty((0,) + shape[1:], dtype=dtype)
        with self._zip.open(self._member(name) + ".npy") as fp:
            fp.seek(offset + i0 * rowbytes)
            buf = _read_exact(fp, (i1 - i0) * rowbytes)
        return np.frombuffer(buf, dtype=dtype).reshape((i1 - i0,) + shape[1:])

    def slabs(self, n):
        """Yield ``(i0, i1)`` station blocks of ``self.slab`` rows covering n."""
        a = 0
        while a < n:
            b = min(a + self.slab, n)
            yield a, b
            a = b

    def info(self):
        """What ``tem_project.load_dump`` reports, minus the field arrays."""
        x = np.asarray(self.load("station_x"))
        return {"x": x, "index": np.arange(x.size),
                "f": float(np.asarray(self.load("f")).ravel()[0]),
                "dt": float(np.asarray(self.load("dt")).ravel()[0]),
                "n_samples": int(np.asarray(self.load("n_samples")).ravel()[0]),
                "paths": self.path}


def stream_amplitudes(stream, prof, want_h=False, kernel="einsum"):
    """Per-station A_E (and A_H) accumulated one station slab at a time.

    The arithmetic is the one in ``prep``/``prep_eh`` -- the same linear
    combination of the same cross-section samples, contracted with the same TEM
    profile and divided by the same norm -- applied to blocks of stations; only
    the number of stations resident at once differs.
    """
    p_y = np.asarray(prof["e_y"])
    p_z = np.asarray(prof["e_z"])
    e_y = p_y.ravel()
    e_z = p_z.ravel()
    # Each projection keeps the kernel its own legacy path uses, so a slab gives
    # the same bits as the whole array: tp.project contracts with einsum, the
    # prep_eh H branch with a plain matmul (they differ by ~1e-16 relative).
    den_proj = float(np.sum(np.abs(p_y) ** 2) + np.sum(np.abs(p_z) ** 2))
    den_dot = float(e_y @ e_y + e_z @ e_z)
    f = float(np.asarray(stream.load("f")).ravel()[0])
    dt = float(np.asarray(stream.load("dt")).ravel()[0])
    corr = np.exp(+1j * np.pi * f * dt) if dt else 1.0
    n = stream.shape("Ey")[0]
    A_E = np.empty(n, dtype=complex)
    A_H = np.empty(n, dtype=complex) if want_h else None
    for i0, i1 in stream.slabs(n):
        m = i1 - i0
        Ey = np.asarray(stream.rows("Ey", i0, i1), dtype=complex)
        Ez = np.asarray(stream.rows("Ez", i0, i1), dtype=complex)
        if kernel == "einsum":        # tp.project: the kernel prep uses
            A_E[i0:i1] = (np.einsum("yx,syx->s", np.conj(p_y), Ey) +
                          np.einsum("yx,syx->s", np.conj(p_z), Ez)) / den_proj
        else:                         # prep_eh's legacy whole-array kernel
            A_E[i0:i1] = (Ey.reshape(m, -1) @ e_y +
                          Ez.reshape(m, -1) @ e_z) / den_dot
        if want_h:
            Hy = np.asarray(stream.rows("Hy", i0, i1), dtype=complex)
            Hz = np.asarray(stream.rows("Hz", i0, i1), dtype=complex)
            A_H[i0:i1] = corr * (Hz.reshape(m, -1) @ e_y -
                                 Hy.reshape(m, -1) @ e_z) / den_dot
    return A_E, A_H, f, dt


# ------------------------------------------------------------------ plumbing
def sel(x, win):
    """Boolean station mask for the closed window ``win`` = (x0, x1)."""
    return (x >= win[0] - 1e-12) & (x <= win[1] + 1e-12)


def quarters(x):
    """Four disjoint quarter masks of the station range, in x order."""
    q = np.linspace(x.min(), x.max(), 5)
    out = []
    for k in range(4):
        last = (k == 3)
        out.append((x >= q[k] - 1e-12) &
                   ((x <= q[k + 1] + 1e-12) if last else (x < q[k + 1] - 1e-12)))
    return out


def prep(tag, dump, cell=CELL, refine=2, reader=READER_DEFAULT,
         slab=SLAB_DEFAULT):
    """TEM profile + dump + per-station projection onto the TEM mode.

    ``reader="stream"`` projects one station slab at a time and keeps only the
    station vector ``A``; ``reader="npzload"`` is the legacy path, which holds
    every field member of the dump at once.  ``p`` is ``tp.project``'s dict on
    the legacy path and just ``{"A": A}`` on the streaming one (nothing here
    uses its other entries).
    """
    g = GEOM[tag]
    prof = tp.laplace_tem(g["ny"], g["nz"], g["k_strip"], g["strip"][0],
                          g["strip"][1], cell, refine)
    if reader == "npzload":
        data = tp.load_dump(dump, x_window=None)
        p = tp.project(data, prof)
        x = np.asarray(data["x"], dtype=float)
        return prof, data, x, np.asarray(p["A"], dtype=complex), p
    with DumpStream(dump, slab=slab) as stream:
        data = stream.info()
        A, _, _, _ = stream_amplitudes(stream, prof)
    return prof, data, data["x"], A, {"A": A}


def prep_eh(tag, dump, cell=CELL, refine=2, reader=READER_DEFAULT,
            slab=SLAB_DEFAULT):
    """Per-station projections of E and of H onto the same TEM transverse pair.

    For +x propagation with ``exp(-j beta x)``: ``H = (1/Z_c) x_hat x E``, i.e.
    ``H_y = -E_z/Z_c`` and ``H_z = +E_y/Z_c``.  Projecting H onto
    ``(-e_z, +e_y)`` with the SAME normalisation therefore gives
    ``A_H = A_E / Z_c`` for a pure forward wave.  The dump's H lives at
    ``t^(n-1/2)`` and carries ``exp(-j pi f dt)``; that factor is removed here.
    """
    if reader != "npzload":
        g = GEOM[tag]
        prof = tp.laplace_tem(g["ny"], g["nz"], g["k_strip"], g["strip"][0],
                              g["strip"][1], cell, refine)
        with DumpStream(dump, slab=slab) as stream:
            data = stream.info()
            A_E, A_H, f, dt = stream_amplitudes(stream, prof, want_h=True,
                                                kernel="matmul")
        return prof, data, data["x"], A_E, A_H, f, dt
    prof, data, x, _, _ = prep(tag, dump, cell, refine, reader, slab)
    raw = np.load(dump, allow_pickle=True)
    f = float(np.asarray(raw["plane_f"]).ravel()[0])
    dt = float(np.asarray(raw["plane_dt"]).ravel()[0])
    e_y = prof["e_y"].ravel()
    e_z = prof["e_z"].ravel()
    den = float(e_y @ e_y + e_z @ e_z)
    Ey = np.asarray(data["Ey"], dtype=complex).reshape(x.size, -1)
    Ez = np.asarray(data["Ez"], dtype=complex).reshape(x.size, -1)
    Hy = np.asarray(data["Hy"], dtype=complex).reshape(x.size, -1)
    Hz = np.asarray(data["Hz"], dtype=complex).reshape(x.size, -1)
    corr = np.exp(+1j * np.pi * f * dt) if dt else 1.0
    A_E = (Ey @ e_y + Ez @ e_z) / den
    A_H = corr * (Hz @ e_y - Hy @ e_z) / den
    return prof, data, x, A_E, A_H, f, dt


def synth_stations(x, prof, beta=K0, R=0.0, off=0.0, cont=0.0, dbeta=0.0):
    """Synthetic station fields: ``A(x) e_TEM`` plus an optional contaminant.

    ``A(x) = exp(-j beta x) + R exp(+j beta x) + off``; the contaminant is a
    TEM-shaped field with a y-ramp (so it is deliberately NOT orthogonal to
    ``e_TEM``) travelling at ``beta + dbeta`` with projected amplitude ``cont``.
    """
    A = np.exp(-1j * beta * x) + R * np.exp(+1j * beta * x) + off
    Ey = A[:, None, None] * prof["e_y"][None]
    Ez = A[:, None, None] * prof["e_z"][None]
    if cont:
        ny = prof["ny"]
        f_y = prof["e_y"] * ((np.arange(ny) + 0.5) / ny)[:, None]
        f_z = prof["e_z"] * ((np.arange(ny + 1) / ny))[:, None]
        g = (cont * np.exp(-1j * (beta + dbeta) * x))[:, None, None]
        Ey = Ey + g * f_y[None]
        Ez = Ez + g * f_z[None]
    return Ey, Ez


def proj_A(Ey, Ez, prof):
    """Scalar mode amplitude A(x) of synthetic station fields."""
    return np.asarray(tp.project({"Ey": Ey, "Ez": Ez}, prof)["A"], dtype=complex)


def _row(label, f, R=None, kind="M1"):
    # ``two_wave_fit`` returns se_ppm/abs_ratio/resid_rms, ``phase_beta`` the
    # corresponding phase_se_ppm/phase_rms_rad and no |a-/a+|: accept either.
    se = f["se_ppm"] if "se_ppm" in f else f["phase_se_ppm"]
    rr = f["resid_rms"] if "resid_rms" in f else f["phase_rms_rad"]
    ratio = ("%.2e" % f["abs_ratio"]) if "abs_ratio" in f else "-"
    return ("   %-8s %-4s %+13.4e %9.3e %11s %10s %10.2e"
            % (label, kind, f["ppm"], se, ratio,
               ("%.2e" % R) if R is not None else "     -", rr))


# ------------------------------------------------------- 1. synthetic checks
def cmd_synthetic(dump, cell=CELL, refine=2, reader=READER_DEFAULT,
                  slab=SLAB_DEFAULT):
    """The estimator's floor and its bias, on data with a KNOWN beta."""
    prof, data, x, A_real, _ = prep("pec", dump, cell, refine, reader, slab)
    m = sel(x, W1)
    xm = x[m]
    print("== synthetic validation (exact TEM profile, %d-station W1 window)" % m.sum())
    Ey, Ez = synth_stations(x, prof)
    print("   end-to-end projection round-trip error (R=0): %.3e relative"
          % (np.abs(proj_A(Ey, Ez, prof) - np.exp(-1j * K0 * x)).max()
             / np.abs(A_real).mean()))
    print("   %-8s %-4s %13s %9s %11s %10s %10s"
          % ("case", "mdl", "ppm error", "se ppm", "|R| recov", "|R| true", "resid rad"))
    for R in (0.0, 0.01, 0.03, 0.10):
        Ey, Ez = synth_stations(x, prof, R=R)
        Am = proj_A(Ey, Ez, prof)[m]
        for off in (False, True):
            print(_row("R=%.2f" % R, tp.two_wave_fit(xm, Am, K0, offset=off),
                       R, "M2" if off else "M1"))
        print(_row("R=%.2f" % R, tp.phase_beta(xm, Am, K0), R, "PHS"))

    print("  -- truth = exp(-jk0x) + 0.010*exp(0.7j) (constant, no reflection):")
    c0 = 0.010 * np.exp(0.7j)
    Ey, Ez = synth_stations(x, prof, off=c0)
    Am = proj_A(Ey, Ez, prof)[m]
    for off in (False, True):
        f = tp.two_wave_fit(xm, Am, K0, offset=off)
        print("     %-3s ppm=%+.1f se=%.1f |a-/a+|=%8.2e |c|/|a+|=%8.2e resid=%.2e"
              % ("M2" if off else "M1", f["ppm"], f["se_ppm"], f["abs_ratio"],
                 abs(f["offset_c"]) / abs(f["a_p"]), f["resid_rms"]))

    print("  -- M1 bias vs the PHASE of an omitted constant (0.5 eps dbeta rule):")
    print("     %10s %12s %12s %14s"
          % ("|c|/|a+|", "M1 min ppm", "M1 max ppm", "M2 max|ppm|"))
    for cc in (3e-3, 6.19e-3, 1.45e-2):
        b1, b2 = [], []
        for ph in np.linspace(0.0, 2 * np.pi, 9)[:-1]:
            Ey, Ez = synth_stations(x, prof, off=cc * np.exp(1j * ph))
            Am = proj_A(Ey, Ez, prof)[m]
            b1.append(tp.two_wave_fit(xm, Am, K0, offset=False)["ppm"])
            b2.append(tp.two_wave_fit(xm, Am, K0, offset=True)["ppm"])
        print("     %10.1e %+12.0f %+12.0f %14.2e"
              % (cc, min(b1), max(b1), max(abs(v) for v in b2)))

    ny = prof["ny"]
    ry = ((np.arange(ny) + 0.5) / ny)[:, None]
    rz = (np.arange(ny + 1) / ny)[:, None]
    ov = float(np.sum(prof["e_y"] ** 2 * ry) + np.sum(prof["e_z"] ** 2 * rz)) / \
        float(np.sum(prof["e_y"] ** 2) + np.sum(prof["e_z"] ** 2))
    print("  -- non-orthogonal contaminant: overlap <f,e>/<e,e> = %.4f" % ov)
    print("     %8s %8s %10s %10s %10s"
          % ("eps_proj", "dbeta", "M1 ppm", "M2 ppm", "PHS ppm"))
    for eps in (3e-3, 1.3e-2):
        for db in (0.0, 12.0, 27.0, 60.0):
            Ey, Ez = synth_stations(x, prof, cont=eps / ov, dbeta=db)
            Am = proj_A(Ey, Ez, prof)[m]
            print("     %8.1e %8.1f %+10.1f %+10.1f %+10.1f"
                  % (eps, db,
                     tp.two_wave_fit(xm, Am, K0, offset=False)["ppm"],
                     tp.two_wave_fit(xm, Am, K0, offset=True)["ppm"],
                     tp.phase_beta(xm, Am, K0)["ppm"]))


# ------------------------------------------------------------- 2. the fits
def cmd_fits(dump, cell=CELL, refine=2, reader=READER_DEFAULT,
             slab=SLAB_DEFAULT):
    """PEC two-wave fits: the old window, the full line, and a 25-window grid."""
    prof, data, x, A, p = prep("pec", dump, cell, refine, reader, slab)
    print("== PEC two-wave fits: %d stations, x %.5f..%.5f m, k0 = %.10f rad/m"
          % (x.size, x.min(), x.max(), K0))
    print("   %-22s %-3s %4s %13s %9s %8s %9s %10s %8s"
          % ("window", "mdl", "n", "beta", "ppm", "se", "|a-/a+|", "resid", "cond"))
    for name, win in (("W1 0.068533-0.1048", W1), ("W2 0.0048-0.1128", W2)):
        mm = sel(x, win)
        for off in (False, True):
            f = tp.two_wave_fit(x[mm], A[mm], K0, offset=off)
            print("   %-22s %-3s %4d %13.6f %+9.1f %8.1f %9.2e %10.2e %8.1f"
                  % (name, "M2" if off else "M1", f["n"], f["beta"], f["ppm"],
                     f["se_ppm"], f["abs_ratio"], f["resid_rms"], f["cond"]))
            if off:
                print("       |c|/|a+| = %.3e" % (abs(f["offset_c"]) / abs(f["a_p"])))
        pb = tp.phase_beta(x[mm], A[mm], K0)
        print("   %-22s %-3s %4d %13.6f %+9.1f %8.1f %9s %10.2e %8s"
              % (name, "PHS", int(mm.sum()), pb["beta"], pb["ppm"],
                 pb["phase_se_ppm"], "-", pb["phase_rms_rad"], "-"))

    print("\n   sub-window grid (M1), rows = length, cols = start:")
    lengths = np.array([6.0, 12.0, 18.0, 24.0, 36.0]) * 1e-3
    starts = np.linspace(W2[0], W2[1] - lengths.max(), 5)
    print("   %7s %8s %4s %13s %9s %8s %9s %10s"
          % ("L mm", "start mm", "n", "beta", "ppm", "se", "|a-/a+|", "resid"))
    rec = []
    for L in lengths:
        for s in starts:
            mm = sel(x, (s, s + L))
            if mm.sum() < 8:
                continue
            f = tp.two_wave_fit(x[mm], A[mm], K0)
            rec.append((L, s, f))
            print("   %7.1f %8.1f %4d %13.6f %+9.1f %8.1f %9.2e %10.2e"
                  % (1e3 * L, 1e3 * s, f["n"], f["beta"], f["ppm"], f["se_ppm"],
                     f["abs_ratio"], f["resid_rms"]))
    ppm = np.array([f["ppm"] for _, _, f in rec])
    rat = np.array([f["abs_ratio"] for _, _, f in rec])
    se = np.array([f["se_ppm"] for _, _, f in rec])
    st = np.array([s for _, s, _ in rec])
    Ls = np.array([L for L, _, _ in rec])
    print("   grid: n=%d ppm mean %+.1f sd %.1f min %+.1f max %+.1f median se %.1f"
          % (ppm.size, ppm.mean(), ppm.std(), ppm.min(), ppm.max(), np.median(se)))
    print("   grid: |a-/a+| min %.2e median %.2e max %.2e"
          % (rat.min(), np.median(rat), rat.max()))
    k = st > 0.010
    print("   away from port (start>10mm): n=%d mean %+.1f sd %.1f min %+.1f max %+.1f"
          % (k.sum(), ppm[k].mean(), ppm[k].std(), ppm[k].min(), ppm[k].max()))
    k2 = k & (Ls >= 0.012)
    print("   away from port and L>=12mm: n=%d mean %+.1f sd %.1f"
          % (k2.sum(), ppm[k2].mean(), ppm[k2].std()))
    print("   corr(ppm,|a-/a+|)=%.3f  corr(ppm,start)=%.3f"
          % (np.corrcoef(ppm, rat)[0, 1], np.corrcoef(ppm, st)[0, 1]))


# ------------------------------------------------------------ 2b. sweep
def sweep_lengths(spec):
    """Window lengths (m) from ``LO:HI:STEP`` in mm, or a ``L1,L2,...`` list."""
    text = str(spec).strip()
    bad = SystemExit("--window-sweep: want LO_MM:HI_MM:STEP_MM or a comma "
                     "list of lengths in mm, got %r" % spec)
    if ":" in text:
        try:
            lo, hi, step = (float(v) for v in text.split(":"))
        except ValueError:
            raise bad
        if step <= 0.0 or hi < lo:
            raise SystemExit("--window-sweep: need LO <= HI and STEP > 0 in %r"
                             % spec)
        n = int(np.floor((hi - lo) / step + 1e-9)) + 1
        return [1e-3 * (lo + k * step) for k in range(n)]
    try:
        out = [1e-3 * float(v) for v in text.split(",") if v.strip()]
    except ValueError:
        raise bad
    if not out:
        raise SystemExit("--window-sweep: empty length list")
    return sorted(out)


def cmd_window_sweep(dump, spec, cell=CELL, refine=2, reader=READER_DEFAULT,
                     slab=SLAB_DEFAULT):
    """M1 / M2 / PHS per window over a length sweep, with a start grid.

    Every swept length is placed at the same ``NSWEEP`` evenly spaced starts
    inside the line (the convention of the 25-window grid in ``cmd_fits``), so
    the window start is a real variable of the sweep; the fixed-start
    (``W2[0]``) subset is then tabulated as a length sweep on its own.
    """
    lengths = sweep_lengths(spec)
    prof, data, x, A, _ = prep("pec", dump, cell, refine, reader, slab)
    lam0 = 2.0 * np.pi / K0
    starts = np.linspace(W2[0], max(W2[0], W2[1] - max(lengths)), NSWEEP)
    print("== window sweep on %d stations, x %.4f..%.4f mm, lambda0 = %.4f mm"
          % (x.size, 1e3 * x.min(), 1e3 * x.max(), 1e3 * lam0))
    print("   %d lengths %.2f..%.2f mm, %d starts %.2f..%.2f mm"
          % (len(lengths), 1e3 * min(lengths), 1e3 * max(lengths),
             starts.size, 1e3 * starts[0], 1e3 * starts[-1]))
    head = ("   %8s %7s %7s %4s %9s %9s %9s %9s %10s %9s %12s"
            % ("start mm", "L mm", "L/lam0", "n", "ppm_M1", "ppm_M2",
               "ppm_PHS", "se_PHS", "|a-/a+|", "alpha", "beta"))

    def _rows(recs):
        for r in recs:
            print("   %8.3f %7.3f %7.4f %4d %+9.1f %+9.1f %+9.1f %9.1f "
                  "%10.2e %+9.4f %13.6f"
                  % (1e3 * r["st"], 1e3 * r["L"], r["L"] / lam0, r["n"],
                     r["p1"], r["p2"], r["p3"], r["se3"], r["rat"],
                     r["alpha"], r["beta"]))

    print(head)
    recs = []
    for L in lengths:
        for st in starts:
            m = sel(x, (st, st + L))
            if m.sum() < 8:
                continue
            f1 = tp.two_wave_fit(x[m], A[m], K0)
            f2 = tp.two_wave_fit(x[m], A[m], K0, offset=True)
            pb = tp.phase_beta(x[m], A[m], K0)
            al = tp.alpha_of(x[m], A[m])
            recs.append(dict(st=x[m][0], L=x[m][-1] - x[m][0], n=int(m.sum()),
                             p1=f1["ppm"], p2=f2["ppm"], p3=pb["ppm"],
                             se3=pb["phase_se_ppm"], rat=f1["abs_ratio"],
                             alpha=al["alpha"], beta=f1["beta"]))
    _rows(recs)

    print("   -- %d windows:" % len(recs))
    for nm, key in (("M1", "p1"), ("M2", "p2"), ("PHS", "p3")):
        v = np.array([r[key] for r in recs])
        print("      ppm_%-3s mean %+8.1f sd %7.1f min %+8.1f max %+8.1f"
              % (nm, v.mean(), v.std(), v.min(), v.max()))
    st = np.array([r["st"] for r in recs])
    for nm, key in (("M1", "p1"), ("M2", "p2"), ("PHS", "p3")):
        v = np.array([r[key] for r in recs])
        print("      corr(ppm_%-3s, window start) = %+.3f"
              % (nm, np.corrcoef(v, st)[0, 1]))

    fixed = [r for r in recs if abs(r["st"] - W2[0]) < 1e-12]
    print("\n   fixed-start (%.1f mm) length sweep:" % (1e3 * W2[0]))
    print(head)
    _rows(fixed)


# -------------------------------------------------------- 3. H / impedance
def cmd_impedance(dump, cell=CELL, refine=2, reader=READER_DEFAULT,
                  slab=SLAB_DEFAULT):
    """The impedance leg: |A_H|/|A_E| constant implies Z_c = eta0 and beta = k0."""
    prof, data, x, A_E, A_H, f, dt = prep_eh("pec", dump, cell, refine, reader,
                                            slab)
    R = A_H / A_E
    aR = np.abs(R)
    print("== H projection / impedance-implied beta (PEC)")
    print("   f=%.6e Hz dt=%.6e s  pi*f*dt=%.9f rad (removed in prep_eh)"
          % (f, dt, np.pi * f * dt))
    print("   |A_H|/|A_E|: mean %.6e rel.sd %.3e min %.6e max %.6e"
          % (aR.mean(), aR.std() / aR.mean(), aR.min(), aR.max()))
    print("   arg(A_H/A_E): mean %+.3e rad sd %.2e rad"
          % (np.angle(R).mean(), np.angle(R).std()))
    zraw = 1.0 / np.median(aR)
    geom = float(np.cos(K0 * cell / 2.0))
    zcorr = zraw * geom
    print("   Z_c raw (1/median|R|) = %.5f ohm   eta0 = %.5f   rel %+.3e"
          % (zraw, ETA0, zraw / ETA0 - 1.0))
    print("   straddle-mean factor cos(beta*h/2) = %.9f  (h=%.4e m, beta*h/2=%.4e rad)"
          % (geom, cell, K0 * cell / 2.0))
    print("   Z_c corrected = %.5f ohm   rel vs eta0 %+.3e"
          % (zcorr, zcorr / ETA0 - 1.0))
    print("   beta/k0-1 from Z: raw %+.1f ppm, corrected %+.1f ppm  (beta = eta0 k0 / Z)"
          % ((ETA0 / zraw - 1.0) * 1e6, (ETA0 / zcorr - 1.0) * 1e6))
    for name, win in (("W1", W1), ("W2", W2)):
        mm = sel(x, win)
        fe = tp.two_wave_fit(x[mm], A_E[mm], K0)
        fh = tp.two_wave_fit(x[mm], A_H[mm], K0)
        print("   two-wave %s: A_E %+8.1f ppm (se %.1f) | A_H %+8.1f ppm (se %.1f)"
              % (name, fe["ppm"], fe["se_ppm"], fh["ppm"], fh["se_ppm"]))
    return x, A_E, A_H, aR


# ---------------------------------------------------------- 4. ripple bound
def cmd_ripple(pec_dump, pml_dump, cell=CELL, refine=2,
               reader=READER_DEFAULT, slab=SLAB_DEFAULT):
    """Bound the backward-wave content from the lambda/2 ripple of |A_H|/|A_E|."""
    print("== lambda/2 ripple bound on |A_H|/|A_E| (a backward wave beats at 2 beta)")
    out = {}
    for tag, dump in (("PEC", pec_dump), ("PML", pml_dump)):
        try:
            prof, data, x, A_E, A_H, f, dt = prep_eh(
                tag.lower(), dump, cell, refine, reader, slab)
        except (FileNotFoundError, KeyError) as exc:
            print("   %s: skipped (%s)" % (tag, exc))
            continue
        aR = np.abs(A_H / A_E)
        mm = sel(x, W2)
        XX = x[mm] - x[mm].mean()
        M = np.stack([np.ones_like(XX), np.cos(2 * K0 * XX),
                      np.sin(2 * K0 * XX)], axis=1)
        c = np.linalg.lstsq(M, aR[mm] / aR[mm].mean(), rcond=None)[0]
        amp = float(np.hypot(c[1], c[2]))
        out[tag] = (amp, x, aR, aR[mm])
        print("   %s: %d stations, eta0*|A_H/A_E| mean %.4f ohm, rel.sd %.3e"
              % (tag, x.size, ETA0 * aR.mean(), aR.std() / aR.mean()))
        print("      lambda/2 fit amplitude %.3e -> |a-/a+| <= %.3e ; "
              "beta bias 2 beta r^2 = %.2e ppm"
              % (amp, 0.5 * amp, 2 * (0.5 * amp) ** 2 * 1e6))
        # The straddle mean lows |A_H| by cos(beta*h/2), i.e. Z_meas = Z_true/cos,
        # so Z_true = Z_meas * cos and beta/k0 = eta0/Z_true = (eta0/Z_meas)/cos.
        # The factor therefore DIVIDES the raw ratio (this is the same
        # composition cmd_impedance() applies to zcorr = zraw * cos).
        cc = float(np.cos(K0 * cell / 2.0))
        print("      Z_c raw %.5f ohm -> beta/k0-1 %+.1f ppm ; corrected %+.1f ppm "
              "(cos(beta*h/2)=%.9f)"
              % (1.0 / np.median(aR), (ETA0 * np.median(aR) - 1.0) * 1e6,
                 (ETA0 * np.median(aR) / cc - 1.0) * 1e6, cc))
    if "PEC" in out and "PML" in out:
        print("   bound: PEC %.3e / PML %.3e (|a-/a+|), i.e. both far below the "
              "5.4e-03 the two-wave fit reports"
              % (0.5 * out["PEC"][0], 0.5 * out["PML"][0]))
    return out


# ---------------------------------------------------------- 5. decay table
def cmd_decay(pec_dump, cell=CELL, refine=2, reader=READER_DEFAULT,
              slab=SLAB_DEFAULT):
    """Is the travelling-wave amplitude falling, globally and equally in E and H?

    alpha = -d(ln|A|)/dx per segment, in Np/m.  A decay seen identically by the
    E projection and the H projection cannot be an artefact of either
    projection; a decay whose alpha grows with x is not a constant dissipation.
    """
    prof, data, x, A_E, A_H, f, dt = prep_eh("pec", pec_dump, cell, refine,
                                            reader, slab)
    mA, mH = np.abs(A_E), np.abs(A_H)
    n = x.size
    print("== amplitude decay along the line (PEC dump, ALL %d stations)" % n)
    print("   f=%.6e Hz   x %.6f..%.6f m   h=%.6e m   k0=%.10f rad/m"
          % (f, x.min(), x.max(), cell, K0))
    for nm, m in (("|A_E|", mA), ("|A_H|", mH)):
        print("   %s  mean %.6e  min %.6e  max %.6e  min/max %.4f  rms/max %.4f"
              % (nm, m.mean(), m.min(), m.max(), m.min() / m.max(),
                 np.sqrt(np.mean(m ** 2)) / m.max()))
    print("   12 sampled stations: amplitudes and ratio to own mean")
    print("   %10s %7s %13s %13s %14s %14s"
          % ("x [mm]", "station", "|A_E|", "|A_H|", "|A_E|/<|A_E|>",
             "|A_H|/<|A_H|>"))
    for i in np.linspace(0, n - 1, 12).astype(int):
        print("   %10.4f %7d %13.6e %13.6e %14.5f %14.5f"
              % (1e3 * x[i], i, mA[i], mH[i], mA[i] / mA.mean(), mH[i] / mH.mean()))

    dA, dH = np.diff(np.log(mA)), np.diff(np.log(mH))

    def _run(d):
        best = cur = 0
        for v in d:
            cur = cur + 1 if v < 0 else 0
            best = max(best, cur)
        return best

    print("   log-decrement per station negative on: |A_E| %d/%d (%.1f%%), "
          "|A_H| %d/%d (%.1f%%)"
          % (int((dA < 0).sum()), dA.size, 100.0 * (dA < 0).mean(),
             int((dH < 0).sum()), dH.size, 100.0 * (dH < 0).mean()))
    print("   longest monotone-decreasing run: |A_E| %d steps (%.2f mm), "
          "|A_H| %d steps (%.2f mm)"
          % (_run(dA), 1e3 * (_run(dA) + 1) * cell,
             _run(dH), 1e3 * (_run(dH) + 1) * cell))

    segs = [("(i)   full line", 0.0048, 0.1128, True),
            ("(ii)  old window", W1[0], W1[1], True)]
    q = np.linspace(0.0048, 0.1128, 5)
    for k in range(4):
        segs.append(("(iii) quarter Q%d" % (k + 1), q[k], q[k + 1], k == 3))
    print("\n   alpha = -d(ln|A|)/dx per segment [Np/m]; drop = amplitude loss "
          "over the segment")
    print("   %-19s %4s %8s %8s %9s %7s %7s %9s %7s %7s %9s %7s"
          % ("segment", "n", "x0 mm", "x1 mm", "alpha_E", "se", "drop%",
             "alpha_H", "se", "drop%", "d(alpha)", "se"))
    rec = {}
    for nm, lo, hi, last in segs:
        m = (x >= lo - 1e-12) & ((x <= hi + 1e-12) if last else (x < hi - 1e-12))
        if m.sum() < 8:
            continue
        e = tp.alpha_of(x[m], mA[m])
        h = tp.alpha_of(x[m], mH[m])
        r = tp.alpha_of(x[m], mA[m] / mH[m])
        L = x[m].max() - x[m].min()
        print("   %-19s %4d %8.2f %8.2f %+9.4f %7.4f %+7.2f %+9.4f %7.4f "
              "%+7.2f %+9.4f %7.4f"
              % (nm, int(m.sum()), 1e3 * x[m].min(), 1e3 * x[m].max(),
                 e["alpha"], e["se"], 100 * (1 - np.exp(-e["alpha"] * L)),
                 h["alpha"], h["se"], 100 * (1 - np.exp(-h["alpha"] * L)),
                 h["alpha"] - e["alpha"], r["se"]))
        rec[nm] = (e, h, r)

    rr = mA / mH
    print("\n   |A_E|/|A_H| flatness over the full line: mean %.6e  "
          "(max-min)/mean %.3e  sd/mean %.3e"
          % (rr.mean(), (rr.max() - rr.min()) / rr.mean(), rr.std() / rr.mean()))

    L5, pc = 36.3e-3, 0.05
    need = -np.log(1.0 - pc) / L5
    a_old = rec["(ii)  old window"][0]["alpha"]
    print("   deposit: %.1f pc amplitude loss over %.1f mm needs alpha = %.4f Np/m"
          % (100 * pc, 1e3 * L5, need))
    print("   old-window fitted alpha_E = %.4f Np/m (se %.4f) -> %.2f pc over %.1f mm ; "
          "ratio to the requirement %.4f"
          % (a_old, rec["(ii)  old window"][0]["se"],
             100 * (1 - np.exp(-a_old * L5)), 1e3 * L5, a_old / need))
    for a in (a_old, need):
        print("   alpha = %.4f Np/m over the 108 mm line -> %.1f pc amplitude "
              "(factor %.4f), %.2f dB"
              % (a, 100 * (1 - np.exp(-a * 0.108)), np.exp(-a * 0.108),
                 8.686 * a * 0.108))
    m_o = sel(x, W1)
    print("   measured endpoint drop over the old window (%.2f -> %.2f mm): %.2f pc"
          % (1e3 * x[m_o][0], 1e3 * x[m_o][-1],
             100.0 * (1.0 - mA[m_o][-1] / mA[m_o][0])))
    cq = np.polyfit(x, np.log(mA), 2)
    a_at = lambda xx: -(2 * cq[0] * xx + cq[1])     # noqa: E731
    print("   ln|A_E| vs x is NOT a line: parabola c2 = %+.4f 1/m^2 (rms %.2e) -> "
          "local alpha %.3f Np/m at %.1f mm, %.3f at %.1f mm"
          % (cq[0], float(np.sqrt(np.mean((np.log(mA) - np.polyval(cq, x)) ** 2))),
             a_at(x[0]), 1e3 * x[0], a_at(x[-1]), 1e3 * x[-1]))

    print("\n   what that taper does to the two-wave fit (synthetic, exact TEM "
          "profile, W1):")
    print("   %10s %10s %9s %11s %11s" % ("alpha Np/m", "M1 ppm", "se",
                                          "|a-/a+|", "phase ppm"))
    m = sel(x, W1)
    for a in (0.0, a_old, need):
        env = np.exp(-a * (x - x.mean()))
        Ey = (env * np.exp(-1j * K0 * x))[:, None, None] * prof["e_y"][None]
        Ez = (env * np.exp(-1j * K0 * x))[:, None, None] * prof["e_z"][None]
        Am = proj_A(Ey, Ez, prof)
        f1 = tp.two_wave_fit(x[m], Am[m], K0)
        pb = tp.phase_beta(x[m], Am[m], K0)
        print("   %10.4f %+10.1f %9.1f %11.2e %+11.1f"
              % (a, f1["ppm"], f1["se_ppm"], f1["abs_ratio"], pb["ppm"]))
    env = np.exp(np.polyval(cq, x) - np.polyval(cq, x.mean()))
    Ey = (env * np.exp(-1j * K0 * x))[:, None, None] * prof["e_y"][None]
    Ez = (env * np.exp(-1j * K0 * x))[:, None, None] * prof["e_z"][None]
    Am = proj_A(Ey, Ez, prof)
    f1 = tp.two_wave_fit(x[m], Am[m], K0)
    f2 = tp.two_wave_fit(x[m], Am[m], K0, offset=True)
    pb = tp.phase_beta(x[m], Am[m], K0)
    print("   %10s %+10.1f %9.1f %11.2e %+11.1f   (M2 %+.1f ppm)"
          % ("MEASURED", f1["ppm"], f1["se_ppm"], f1["abs_ratio"], pb["ppm"],
             f2["ppm"]))
    print("   (MEASURED = the parabola of ln|A_E| actually measured over the "
          "full line)")
    return rec


# -------------------------------------------------------------- 6. selftest
def cmd_selftest(cell=CELL):
    """Consistency checks that need no dump.  Exit status 0 on success.

    Each check asserts a number this module's tables depend on, so a silent
    arithmetic or convention change breaks the self-test rather than the
    reported physics.
    """
    ok = True

    def check(name, got, want, tol):
        nonlocal ok
        good = abs(got - want) <= tol
        ok = ok and good
        print("   [%s] %-46s %+13.6e (want %+13.6e +- %.1e)"
              % ("PASS" if good else "FAIL", name, got, want, tol))

    prof = tp.laplace_tem(48, 33, 6, 18, 30, cell=cell, refine=2)
    x = 0.0048 + np.arange(406) * cell

    # 1. two-wave fit is exact on a pure, undamped, single travelling wave
    A = np.exp(-1j * K0 * x)
    f = tp.two_wave_fit(x, A, K0, offset=False)
    check("two_wave_fit ppm, pure forward wave", f["ppm"], 0.0, 1e-6)
    # 2. alpha_of recovers a known exponential decay
    a_true = 1.3
    al = tp.alpha_of(x, np.exp(-a_true * x))
    check("alpha_of Np/m, exp(-1.3 x)", al["alpha"], a_true, 1e-9)
    # 3. the projection is linear and exact on a pure TEM travelling wave
    Ey, Ez = synth_stations(x, prof)
    A2 = proj_A(Ey, Ez, prof)
    # tol is ~10 eps: the projection sums |e_TEM|^2 over the whole cross-section
    # (2 * 48 * 33 entries) for both the numerator and the norm, so the exact
    # round trip accumulates a few ulp per station on top of eps = 2.2e-16.
    check("projection round-trip, max rel error",
          float(np.abs(A2 - np.exp(-1j * K0 * x)).max()), 0.0, 1e-13)
    A3 = proj_A(2.0 * Ey, 2.0 * Ez, prof)
    check("projection linearity, max |A(2E)-2A(E)|",
          float(np.abs(A3 - 2.0 * A2).max()), 0.0, 1e-12)
    # 4. the deposited-decay arithmetic quoted in the report
    check("alpha needed for 5 pc over 36.3 mm",
          -np.log(1.0 - 0.05) / 36.3e-3, 1.4130, 1e-4)
    # 5. the quarter masks are disjoint and cover the station range
    qs = quarters(x)
    cover = int(sum(int(m.sum()) for m in qs))
    check("quarter masks: disjoint-and-covering station count",
          float(cover), float(x.size), 0.0)
    check("quarter masks: max stations shared by two masks",
          float(max(int((qs[i] & qs[j]).sum())
                    for i in range(4) for j in range(i + 1, 4))), 0.0, 0.0)
    # 6. the TEM profile solve itself
    check("laplace_tem relative residual", prof["residual"], 0.0, 1e-10)
    # 7. tem_project's own documented criterion
    st = tp.selftest(verbose=False)
    print("   [%s] tem_project.selftest(): pass=%s, floor %+.2e ppm, "
          "case B %+.1f ppm / Ey-only %+.1f ppm"
          % ("PASS" if st["pass"] else "FAIL", st["pass"], st["floor"]["ppm"],
             st["contaminated"]["ppm"], st["contaminated"]["ey_ppm"]))
    ok = ok and bool(st["pass"])

    print("[selftest] %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ---------------------------------------------------------------------- main
def _parser(argv=None):
    p = argparse.ArgumentParser(
        description="TEM modal analysis of a saved boxstudy plane dump")
    p.add_argument("what", nargs="?", default="all",
                   choices=("synthetic", "fits", "impedance", "ripple", "decay",
                            "selftest", "all"),
                   help="which table to produce (default: all)")
    p.add_argument("--pec-dump", default=PEC_DEFAULT)
    p.add_argument("--pml-dump", default=PML_DEFAULT)
    p.add_argument("--cell", type=float, default=CELL)
    p.add_argument("--refine", type=int, default=2,
                   help="grid refinement of the TEM solve (2 = the accuracy check)")
    p.add_argument("--reader", choices=READERS, default=READER_DEFAULT,
                   help="dump reader: stream (default) reads one station slab "
                        "at a time; npzload is the legacy whole-member path")
    p.add_argument("--slab", type=int, default=SLAB_DEFAULT,
                   help="station rows per slab for --reader stream (default 16)")
    p.add_argument("--window-sweep", default=None, metavar="LO:HI:STEP|L1,L2,..",
                   help="window lengths in mm: length sweep of M1/M2/PHS with "
                        "the window-start statistics (own table, replaces what)")
    return p


def main(argv=None):
    args = _parser(argv).parse_args(argv)
    if args.slab < 1:
        _parser(argv).error("--slab must be >= 1 station")
    if args.window_sweep is not None:
        cmd_window_sweep(args.pec_dump, args.window_sweep, args.cell,
                         args.refine, args.reader, args.slab)
        return 0
    if args.what == "selftest":
        return cmd_selftest(args.cell)
    if args.what in ("synthetic", "all"):
        cmd_synthetic(args.pec_dump, args.cell, args.refine, args.reader,
                      args.slab)
        print()
    if args.what in ("fits", "all"):
        cmd_fits(args.pec_dump, args.cell, args.refine, args.reader, args.slab)
        print()
    if args.what in ("impedance", "all"):
        cmd_impedance(args.pec_dump, args.cell, args.refine, args.reader,
                      args.slab)
        print()
    if args.what in ("ripple", "all"):
        cmd_ripple(args.pec_dump, args.pml_dump, args.cell, args.refine,
                   args.reader, args.slab)
        print()
    if args.what in ("decay", "all"):
        cmd_decay(args.pec_dump, args.cell, args.refine, args.reader, args.slab)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
