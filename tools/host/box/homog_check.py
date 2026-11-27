#!/usr/bin/env python3
"""Homogeneous-fill check: measured beta/k0 of a box dump against the exact answer.

DECLARED RULE (pre-registered, so nobody picks a winner after the fact):
the verdict uses the STRIP-CENTRE column (--iy) over the OPERATIVE window
(257:393 by default).  Every other column is reported as SPREAD, not as a
verdict.  The pass gate is |relerr| <= 1.0e-03.

The fill makes the mode TEM in a uniform medium, so for ANY strip width and
position the exact answer is beta/k0 = sqrt(eps_fill) = sqrt(4.4) = 2.0976177.
k0 is the MEASURED one, k0 = 2*pi*plane_f/c0 -- not a hardcoded constant.

The estimator is copied VERBATIM from the estimator of record
(temp/sheet-large/host_runs/box_verdict.py) and the fitter is
tools/host/fit/portsolve3.py, unchanged.  Shape of the record:
    HOMOG SUMMARY: column iy=<I> window=<LO>:<HI> beta_over_k0=<V> exact=<E> ...
    HOMOG RESULT: beta_over_k0 = <V>  exact = <E>  relerr = <R>  RESULT: PASS
Exit code is 0 either way; the verdict lives in the text.
"""
from __future__ import annotations

import argparse
import math
import os
import re
import sys

import numpy as np

CELL = 2.6666666666666667e-4
C0 = 299792458.0
HI_BETA = math.pi / CELL
N_SUB = 6
GATE = 1.0e-3

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
_MS_EPS_R_RE = re.compile(r"^\s*MS_EPS_R\s*=\s*([0-9]+(?:\.[0-9]*)?)", re.M)
_FIT = os.path.join(os.path.dirname(_HERE), "fit")
for _p in (_FIT, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import portsolve3 as P          # noqa: E402

K0 = None                       # set from the dump's own plane_f in main()


def load(path):
    with np.load(path) as z:
        have = set(z.files)
        need = ('plane_Ez', 'plane_station_cells', 'plane_station_x',
                'plane_f')
        miss = [k for k in need if k not in have]
        if miss:
            raise KeyError('%s: missing key(s) %s (have %s)'
                           % (path, miss, sorted(have)))
        Ez = np.asarray(z['plane_Ez'])
        cells = np.asarray(z['plane_station_cells']).astype(int)
        x = np.asarray(z['plane_station_x']).astype(float)
        f = float(z['plane_f'])
    return dict(Ez=Ez, cells=cells, x=x, f=f,
                k0=2.0 * math.pi * f / C0, ny1=Ez.shape[1], nk=Ez.shape[2],
                name=path.split('/')[-1])


def V_of(d, iy, n_sub=N_SUB):
    return -np.sum(d['Ez'][:, iy, :n_sub], axis=1) * CELL


def V_avg(d, lo, hi, n_sub=N_SUB):
    return -np.mean(np.sum(d['Ez'][:, lo:hi + 1, :n_sub], axis=2), axis=1) * CELL


def sub_idx(d, lo, hi):
    return np.where((d['cells'] >= lo) & (d['cells'] <= hi))[0]


def fit(x, v):
    return P.solve_global(x, v, float(x[0]), HI_BETA, grid=400)


def alpha_of(x, v):
    lv = np.log(np.abs(v))
    M = np.column_stack([x - x.mean(), np.ones_like(x)])
    sol, *_ = np.linalg.lstsq(M, lv, rcond=None)
    return -float(sol[0])


def beta_phase_pair(x, v):
    """Two fit-free cross-checks of the phase slope."""
    ph = np.unwrap(np.angle(v))
    raw = -float(np.median(np.diff(ph) / np.diff(x)))
    ls = -float(np.nanmedian(P.local_slopes(x, ph, 6)))
    return raw, ls


def row(tag, d, iy, v, lo, hi):
    idx = sub_idx(d, lo, hi)
    xs, vs = d['x'][idx], v[idx]
    r = fit(xs, vs)
    n = r['n']
    raw, ls = beta_phase_pair(xs, vs)
    return dict(tag=tag, iy=iy, n=n, cells='%d..%d' % (lo, hi),
                beta=float(r['beta']), ratio=float(r['beta']) / K0,
                alpha=alpha_of(xs, vs), amp=float(abs(r['A'])),
                rms=math.sqrt(r['resid'] / n) / abs(r['A']) * 100.0,
                ba=abs(r['B']) / abs(r['A']), bph=raw, bphls=ls)


def _expect_default():
    """(exact beta/k0, source). Cheap: the heavy emfit package is a last resort."""
    try:
        with open(os.path.join(_ROOT, 'emfit', 'studies.py'), 'r',
                  encoding='utf-8', errors='replace') as fh:
            txt = fh.read()
        m = _MS_EPS_R_RE.search(txt)
        if m:
            return math.sqrt(float(m.group(1))), 'emfit/studies.py:MS_EPS_R'
        print('[expect] no MS_EPS_R assignment in emfit/studies.py; trying the'
              ' import', flush=True)
    except Exception as exc:                                    # noqa: BLE001
        print('[expect] emfit/studies.py unreadable (%s: %s); trying the'
              ' import' % (type(exc).__name__, exc), flush=True)
    try:
        import emfit.studies as S
        return math.sqrt(float(S.MS_EPS_R)), 'emfit.studies.MS_EPS_R'
    except Exception as exc:                                    # noqa: BLE001
        print('[expect] emfit.studies unavailable (%s: %s); using the hard'
              ' fallback 4.4' % (type(exc).__name__, exc), flush=True)
        return math.sqrt(4.4), 'hard fallback 4.4'


def _iys(d, iy, spec):
    ny = d['ny1']
    if spec:
        out = [int(t) for t in str(spec).replace(',', ' ').split()]
    else:
        out = [iy - 1, iy, iy + 1]
    return [j for j in out if 0 <= j < ny]


def _print_row(r, expect):
    rel = r['ratio'] / expect - 1.0
    print('iy=%-3d n=%-4d cells=%-9s beta=%13.6f beta/k0=%11.8f relerr=%+11.4e'
          ' rms%%=%8.4f |B/A|=%.3e alpha=%11.5f beta_phase=%12.6f'
          ' (%+9.2e) beta_ph_ls=%12.6f (%+9.2e)'
          % (r['iy'], r['n'], r['cells'], r['beta'], r['ratio'], rel, r['rms'],
             r['ba'], r['alpha'], r['bph'], r['bph'] / K0 / expect - 1.0,
             r['bphls'], r['bphls'] / K0 / expect - 1.0), flush=True)


def main(argv=None):
    global K0
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--npz', required=True, help='dump npz (plane_* keys)')
    p.add_argument('--expect', type=float, default=None,
                   help='exact beta/k0 (default: sqrt(emfit.studies.MS_EPS_R),'
                        ' hard fallback sqrt(4.4) = 2.0976177)')
    p.add_argument('--window', type=str, default='257:393',
                   help='operative station-cell window LO:HI (default 257:393)')
    p.add_argument('--full', action='store_true',
                   help='also do the full 18:423 window')
    p.add_argument('--sub-iy', type=str, default=None,
                   help='comma/space list of y columns (default: strip centre'
                        ' and its two neighbours)')
    p.add_argument('--iy', type=int, default=29,
                   help='strip-centre y node -- THE VERDICT COLUMN (29 for ny=60)')
    a = p.parse_args(argv)

    if a.expect is None:
        expect, src = _expect_default()
    else:
        expect, src = float(a.expect), '--expect'
    lo, hi = [int(t) for t in a.window.split(':')]

    d = load(a.npz)
    K0 = d['k0']
    print('=' * 150, flush=True)
    print('homog_check  npz=%s' % a.npz, flush=True)
    print('  plane_Ez=%r  stations=%d  ny=%d  nk=%d'
          % (d['Ez'].shape, d['cells'].size, d['ny1'], d['nk']), flush=True)
    print('  measured f = %.12g Hz  ->  k0 = 2*pi*f/c0 = %.12f rad/m'
          % (d['f'], K0), flush=True)
    print('  k0 check: 2*pi*(f/c0) = %.12f compared with the hardcoded'
          ' 122.1413713220: rel %.1e' % (K0, K0 / 122.1413713220 - 1.0),
          flush=True)
    print('  expect  = %.10g (source: %s)   gate |relerr| <= %.1e'
          % (expect, src, GATE), flush=True)
    print('  verdict column iy=%d, operative window %d:%d; other columns are'
          ' spread, not verdicts.' % (a.iy, lo, hi), flush=True)
    if a.iy >= d['ny1']:
        raise SystemExit('--iy %d out of range for ny=%d' % (a.iy, d['ny1']))
    print('=' * 150, flush=True)

    iys = _iys(d, a.iy, a.sub_iy)
    print('-- columns (each on its own V(x)) ' + '-' * 100, flush=True)
    for j in iys:
        _print_row(row('iy', d, j, V_of(d, j), lo, hi), expect)

    print('-- strip-row y-averaged (cells %d..%d of the 12-cell strip) %s'
          % (a.iy - 5, a.iy + 6, '-' * 70), flush=True)
    _print_row(row('yavg', d, a.iy, V_avg(d, a.iy - 5, a.iy + 6), lo, hi),
               expect)

    if a.full:
        print('-- full window 18:423 (NOT the verdict) %s' % ('-' * 95),
              flush=True)
        for j in iys:
            _print_row(row('full', d, j, V_of(d, j), 18, 423), expect)

    r = row('verdict', d, a.iy, V_of(d, a.iy), lo, hi)
    rel = r['ratio'] / expect - 1.0
    print('HOMOG SUMMARY: column iy=%d window=%d:%d beta_over_k0=%.10g'
          ' exact=%.10g relerr=%.10g rms_pct=%.10g ba=%.10g gate=%.1e'
          % (a.iy, lo, hi, r['ratio'], expect, rel, r['rms'], r['ba'], GATE),
          flush=True)
    verdict = 'PASS' if abs(rel) <= GATE else 'FAIL'
    print('HOMOG RESULT: beta_over_k0 = %.10g  exact = %.10g  relerr = %.10g'
          '  RESULT: %s' % (r['ratio'], expect, rel, verdict), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
