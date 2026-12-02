#!/usr/bin/env python3
"""Pulse-reflection driver -- the experiment registered in
prereg_pulse_reflection_v2.md (frozen 2026-12-02, committed before this file).

It runs a Ricker pulse TWICE on the IDENTICAL 440x60x33 mesh -- once with the
production xmax PML layer built ("pml"), once with that layer simply not built
("pecref", the control) -- and reads |Gamma| at the xmax boundary in the TIME
domain, as A_ref / A_inc at four stations.  Incident and reflection are
separated IN TIME at every station, so there is no spatial fit, no two-wave fit
and no alpha anywhere in this driver: that separation IS the experiment.

READ THE DOC BEFORE TOUCHING THIS FILE: every constant, window, estimator step
and decision rule is fixed by the prereg (sections 3, 4, 6 and 8); the numbers
below are TRANSCRIBED from it, and a disagreement is REPORTED, never repaired
by editing either side.  CHUNK 1 OF 4: constants, section 6 and self-test (a)
only -- solves nothing, imports no solver at module level, writes no file, and
every other flag refuses non-zero so a premature run cannot look like a solve.
Chunk map at the end of the file.
"""

import argparse
import math
import sys

# ---------------------------------------------------------------------------
# FROZEN CONSTANTS -- prereg section named beside each; nothing computed here.
# ---------------------------------------------------------------------------

CELL = 2.6666666666666667e-04        # s3: 1.6e-3 m / n_sub, n_sub = 6
DT_FROZEN = 5.084199652082656e-13    # s3: resolved config -- ASSERTED, never recomputed
NX, NY, NZ = 440, 60, 33             # s3: resolved_box()
N_PML, N_SUB, N_STRIP = 6, 6, 12     # s3: PML cells per x face, substrate, strip
IX_PORT = 7                          # s3: source cell index in x
PML_FACE_CELL = 434                  # s3/s6: inner face of the production xmax layer
PEC_FACE_CELL = 440                  # s7/7b: bare PEC face the control arm sees
NSTEPS = 3200                        # s5: whole record analysed, no warm-up skip
F_PULSE = 5.83e9                     # s4: MS_F_PULSE_GHZ, NOT the CW tone 5.827786408e9
V_P = 2.97546e8                      # s3: cross-reference only (check (iv))
BETA_CW = 123.0633                   # s3: cross-reference only (check (iv))
STATIONS = (18, 60, 120, 200)        # s6: x cells; 200 is the last admissible one
SEARCH_HALF = 280                    # s8 steps 2-3: +/- search window half-width
ARM_PML, ARM_PEC = "pml", "pecref"   # s7: arms differ ONLY in the xmax layer
ARMS = (ARM_PML, ARM_PEC)            # s7
OUT_DIR = "tools/host/pulse-reflection/out"   # s14: repo-root relative

# ---------------------------------------------------------------------------
# pure arithmetic -- no I/O, no numpy, no solver
# ---------------------------------------------------------------------------


def spc():
    """Steps per cell = CELL / (V_P * DT_FROZEN) -- s3, 1.7628."""
    return CELL / (V_P * DT_FROZEN)


def ricker_ref(t, t0, fmax):
    """(1 - 2a^2)exp(-a^2), a = pi*fmax*(t - t0) -- s4, as studies.py drives it.

    REFERENCE COPY FOR SELF-TESTS ONLY: the solver has its OWN implementation in
    emfit/evolve.py; this one exists so the estimator can be tested without
    importing it.  A mismatch between the two is a BUG, not a second opinion.
    """
    a = math.pi * float(fmax) * (float(t) - float(t0))
    return (1.0 - 2.0 * a * a) * math.exp(-a * a)


def ricker_shape(f=F_PULSE, dt=DT_FROZEN):
    """Every step-count of the wavelet -- s4, in STEPS, from f and dt alone."""
    t0_steps = 2.0 / f / dt
    support_half = 2.5 / (math.pi * f) / dt     # the |a| <= 2.5 support edge
    return dict(t0_steps=t0_steps,              # 2/f: the peak
                period_steps=1.0 / f / dt,      # 1/f
                zero_crossing_steps=1.0 / (math.sqrt(2.0) * math.pi * f) / dt,
                side_lobe_steps=math.sqrt(1.5) / (math.pi * f) / dt,
                side_lobe_amp=(1.0 - 2.0 * 1.5) * math.exp(-1.5),
                support_half_steps=support_half,             # 268.47
                support_end_steps=t0_steps + support_half)   # 943.22


def amp_half():
    """Half-width of the s8 step-4 window in steps = the support, rounded.

    The +/-268 windows ARE the |a| <= 2.5 support: no window is hand-tuned.
    """
    return int(round(ricker_shape()["support_half_steps"]))


def predictions():
    """Section 6's four station predictions, in STEPS.  Rounded only at print."""
    s, t0 = spc(), ricker_shape()["t0_steps"]
    out = []
    for cell in STATIONS:
        out.append(dict(
            cell=cell, x_mm=cell * CELL * 1e3,
            t_inc=t0 + (cell - IX_PORT) * s,
            t_ref_pml=(t0 + (PML_FACE_CELL - IX_PORT) * s
                       + (PML_FACE_CELL - cell) * s),
            t_ref_pec=(t0 + (PEC_FACE_CELL - IX_PORT) * s
                       + (PEC_FACE_CELL - cell) * s),
            separation=2.0 * (PML_FACE_CELL - cell) * s))
    return out


#: Field order of FROZEN_TABLE -- s6's table, TRANSCRIBED digit for digit.
FROZEN_FIELDS = ("cell", "x_mm", "t_inc", "t_ref_pml", "t_ref_pec",
                 "separation")
FROZEN_TABLE = (
    (18, 4.800, 694.1, 2160.7, 2181.9, 1466.6),
    (60, 16.000, 768.2, 2086.7, 2107.9, 1318.5),
    (120, 32.000, 873.9, 1980.9, 2002.1, 1107.0),
    (200, 53.333, 1015.0, 1839.9, 1861.1, 824.9),
)
#: Section 6 prints one decimal on every step count and three on x_mm, so these
#: are the TRANSCRIPTION's precision, not physics.
TOL_STEPS = 0.1
TOL_MM = 0.01


# ---------------------------------------------------------------------------
# selftest (a): recompute section 6 from the constants, hold it to the table
# ---------------------------------------------------------------------------

def selftest_predictions():
    """(a) -- the point of chunk 1: does the frozen table REPRODUCE?

    Every row is recomputed from the constants and compared field by field.  A
    mismatch is reported and counted, never "fixed" by adjusting a constant.
    """
    failures = [0]
    checks = [0]

    def report(name, ok, detail):
        checks[0] += 1
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
        if not ok:
            failures[0] += 1

    rows = predictions()
    report("(a) station count", len(rows) == len(FROZEN_TABLE),
           "%d computed vs %d frozen, cells %s"
           % (len(rows), len(FROZEN_TABLE), [r["cell"] for r in rows]))
    for row, frozen in zip(rows, FROZEN_TABLE):
        want, cell = dict(zip(FROZEN_FIELDS, frozen)), row["cell"]
        report("(a) station %d cell" % cell, cell == want["cell"],
               "computed %d vs frozen %d" % (cell, want["cell"]))
        for key, tol in (("x_mm", TOL_MM), ("t_inc", TOL_STEPS),
                         ("t_ref_pml", TOL_STEPS), ("t_ref_pec", TOL_STEPS),
                         ("separation", TOL_STEPS)):
            report("(a) station %d %s" % (cell, key),
                   abs(row[key] - want[key]) <= tol,
                   "computed %.6f vs frozen %.6f (dev %+.4f, tol %g)"
                   % (row[key], want[key], row[key] - want[key], tol))

    # (i) THE DECLARED SIGNATURE: the control's plane sits 6 cells further out,
    # so its reflection returns (440-434)*spc*2 steps LATER at EVERY station.
    delta_want = (PEC_FACE_CELL - PML_FACE_CELL) * spc() * 2.0
    deltas = [r["t_ref_pec"] - r["t_ref_pml"] for r in rows]
    report("(i) PEC-PML reflection delay",
           all(abs(d - delta_want) < 1e-9 for d in deltas),
           "want %.6f steps at every station; got %s"
           % (delta_want, " / ".join("%.6f" % d for d in deltas)))

    # (ii) NON-OVERLAP: the +/-280 search windows must be disjoint too, so the
    # binding requirement is separation > 2*SEARCH_HALF = 560 (section 6 (a)).
    need, seps = 2.0 * SEARCH_HALF, [r["separation"] for r in rows]
    worst = min(seps)
    report("(ii) separation > 2*SEARCH_HALF", all(s > need for s in seps),
           "need > %.0f; min %.2f at cell %d, margin %+.2f steps"
           % (need, worst, rows[seps.index(worst)]["cell"], worst - need))

    # (iii) the amplitude window IS the wavelet support (section 8 step 4).
    ah = amp_half()
    report("(iii) amp_half == 268 and < SEARCH_HALF",
           ah == 268 and ah < SEARCH_HALF,
           "amp_half %d, SEARCH_HALF %d, support_half %.4f steps"
           % (ah, SEARCH_HALF, ricker_shape()["support_half_steps"]))

    # (iv) cross-reference only: the tone must land on the CW constant (s3, s4).
    beta = 2.0 * math.pi * F_PULSE / V_P
    rel = abs(beta - BETA_CW) / BETA_CW
    report("(iv) 2*pi*F_PULSE/V_P ~ BETA_CW", rel < 5e-3,
           "beta %.6f vs %.6f rad/m, rel %.6f (tol 5e-3)"
           % (beta, BETA_CW, rel))

    # (v) the wavelet's formal end (s4, s5): |a| <= 2.5 support ends at step 943.
    shape = ricker_shape()
    end = shape["support_end_steps"]
    report("(v) Ricker support ends at step 943 +- 2", abs(end - 943.0) <= 2.0,
           "t0 %.2f + support %.2f = %.2f steps"
           % (shape["t0_steps"], shape["support_half_steps"], end))

    print("selftest: %d check(s), %d failed" % (checks[0], failures[0]))
    return 0 if failures[0] == 0 else 1


# ---------------------------------------------------------------------------
# cli -- only --selftest (and --help) do anything in chunk 1
# ---------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(
        description="Pulse-reflection measurement of the xmax PML boundary"
                    " (prereg_pulse_reflection_v2.md).  Chunk 1 of 4: frozen"
                    " constants, section 6 predictions, self-test (a).")
    p.add_argument("--arm", choices=("pml", "pecref", "all"), default="all",
                   help="arm(s) to run (s7); 'all' runs both, sequentially")
    p.add_argument("--tag", metavar="TAG", default=None, help="artefact tag")
    p.add_argument("--out", metavar="DIR", default=OUT_DIR,
                   help="artefact directory (default %s)" % OUT_DIR)
    p.add_argument("--smoke", action="store_true", help="wiring only")
    p.add_argument("--nsteps", type=int, default=NSTEPS,
                   help="record length in steps (frozen %d)" % NSTEPS)
    p.add_argument("--f-pulse", dest="f_pulse", type=float, metavar="HZ",
                   default=F_PULSE, help="Ricker f (frozen %.4e Hz)" % F_PULSE)
    p.add_argument("--threads", type=int, default=4, help="OMP/MKL (s3: 4)")
    p.add_argument("--analyse", metavar="PATH", default=None,
                   help="re-derive from a capture npz: no solve")
    p.add_argument("--selftest", action="store_true",
                   help="frozen-table and prediction checks; no solve, no emfit")
    p.add_argument("--force", action="store_true", help="overwrite artefacts")
    args = p.parse_args(argv)

    if args.selftest:
        ok = selftest_predictions() == 0
        print("%s  (chunk 1: section 6 recomputed from the constants)"
              % ("SELFTEST 1/1 PASS" if ok else "SELFTEST FAILED"))
        return 0 if ok else 1

    # NOTHING ELSE EXISTS YET, and a premature run must not look like a solve:
    # every remaining flag refuses here, with a distinct non-zero status.
    print("run_pulse.py: %s is NOT implemented in chunk 1 of 4.  This build"
          " holds the frozen constants, section 6's predictions and self-test"
          " (a) only -- it solves nothing and writes no file.  Use --selftest."
          % ("--analyse" if args.analyse else "--arm %s" % args.arm),
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

# ---------------------------------------------------------------------------
# CHUNK MAP -- chunk 1 of 4.  This file is EXTENDED below this line, never
# rewritten above it.  What comes next:
#   chunk 2  self-test (b): section 8's estimator on SYNTHETIC records built
#            with ricker_ref() -- known |Gamma| recovery, the +/-268
#            peak-to-peak windows, the arm-B sign check, the quiet-gap floor.
#   chunk 3  the two solve arms (s7): mesh via resolved_box() /
#            cfg_from_resolved(), excite='pulse', the per-step station
#            recorder, the capture npz of s14.
#   chunk 4  --analyse: re-derive every number from that npz with NO new solve,
#            plus section 9's decision rule.
# ---------------------------------------------------------------------------
