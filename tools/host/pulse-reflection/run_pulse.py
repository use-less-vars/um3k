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
by editing either side.  CHUNK 2 OF 4: the constants, section 6, self-test
(a), and section 8's estimator with self-test (b) -- solves nothing, imports no
solver at module level, writes no file, and every other flag refuses non-zero
so a premature run cannot look like a solve.
Chunk map at the end of the file.
"""

import argparse
import math
import sys

import numpy as np   # arithmetic only: no solver is imported at module level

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
# section 8 estimator -- a peak-to-peak amplitude ratio and NOTHING else: no
# filtering, no Hilbert transform, no fit, no phase de-embedding, no alpha, no
# exponential model anywhere below, and no averaging across stations for the
# primary number (s8 step 9).
# ---------------------------------------------------------------------------

#: s8 step 7: sqrt(energy ratio) must agree with |Gamma| within this factor,
#: else the station is REPORTED as suspect.  A declared rule, not a tolerance.
ENERGY_AGREE = 1.25


def arm_predictions(arm):
    """s6's rows with THIS arm's reflection time resolved to the key 't_ref'.

    s8 step 3 takes n_ref from "the predicted reflection for THAT arm", so the
    arm is an INPUT and never an assumption: the two arms differ by 21.15 steps
    at every station, a twelfth of an amplitude window.
    """
    if arm not in ARMS:
        raise ValueError("arm must be one of %r, got %r" % (list(ARMS), arm))
    key = "t_ref_pml" if arm == ARM_PML else "t_ref_pec"
    return [dict(row, t_ref=row[key], arm=arm) for row in predictions()]


def arrival_window(t_pred, nsteps):
    """The s8 step-4 amplitude window: round(t_pred) +/- amp_half(), INCLUSIVE.

    TWO DIFFERENT HALF-WIDTHS LIVE IN SECTION 8 AND NEITHER MAY DO THE OTHER'S
    JOB.  amp_half() = 268 is DERIVED from the wavelet (s4: |a| = 2.5 is first
    reached 268.47 steps out, capping the support), so it is the AMPLITUDE
    window and its peak-to-peak IS the wavelet's peak-to-peak.  SEARCH_HALF =
    280 is a DECLARED ARRIVAL TOLERANCE -- s8 steps 2-3 search that box for the
    true peak -- and must not be used as a window width: a 280 window is no
    longer the support, and a 268 search box would exclude a declared-legal
    arrival.  So the windows below are 268 wide, and 280 appears only where an
    arrival is displaced by the full declared tolerance.
    """
    n = int(round(float(t_pred)))
    lo, hi = n - amp_half(), n + amp_half()
    if lo < 0 or hi > nsteps - 1:
        raise ValueError(
            "s8 window around arrival %.3f steps ([%d, %d], +/-%d) does not fit"
            " inside a %d-step record (need nsteps >= %d)"
            % (float(t_pred), lo, hi, amp_half(), nsteps, hi + 1))
    return n, lo, hi


def estimate_record(rec, preds=None, arm=ARM_PML):
    """Section 8's estimator on ONE raw 4-station record -- arithmetic only.

    rec is (nsteps, 4): one RAW voltage per step per station, in STATIONS order;
    chunk 3's recorder produces exactly that.  preds defaults to this ARM's s6
    rows (s8 step 3: the reflection time belongs to the arm).

    Per station: A_pp = max - min over the +/-amp_half() INCIDENT and REFLECTED
    windows (s8 step 4), |Gamma| = A_ref/A_inc and its 20*log10 as an AMPLITUDE
    ratio (step 5), the sign of the mean-removed inner product plus that
    product's normalised correlation (step 6), the energy ratio and its square
    root beside |Gamma| with the "suspect" flag step 7 declares, and the quiet
    floors: s8 step 8's own gap window, plus the PRE and POST windows asked for
    in this build.  Floors are peak-to-peak RELATIVE to A_inc_pp, and an empty
    window reports None with a zero sample count -- never a fabricated zero.

    Refuses (ValueError, with the numbers in the message) when a window leaves
    the record, when a station's two windows overlap, or when the incident
    window is flat so that no ratio exists.
    """
    v = np.asarray(rec, dtype=float)
    if v.ndim != 2:
        raise ValueError("record must be 2-D (nsteps, %d), got shape %r"
                         % (len(STATIONS), v.shape))
    nsteps = int(v.shape[0])
    if v.shape[1] != len(STATIONS):
        raise ValueError("record must have %d station columns %r, got %d"
                         % (len(STATIONS), list(STATIONS), v.shape[1]))
    if preds is None:
        preds = arm_predictions(arm)
    if len(preds) != len(STATIONS):
        raise ValueError("need %d station predictions, got %d"
                         % (len(STATIONS), len(preds)))

    # The POST floor starts after the LAST predicted arrival of this record
    # (s5's declared quiet tail), so it is placed once, not per station.
    post_lo = int(math.ceil(max(float(p["t_ref"]) for p in preds) + amp_half()))

    out = []
    for k, p in enumerate(preds):
        cell = int(p["cell"])
        t_inc, t_ref = float(p["t_inc"]), float(p["t_ref"])
        n_inc, inc_lo, inc_hi = arrival_window(t_inc, nsteps)
        n_ref, ref_lo, ref_hi = arrival_window(t_ref, nsteps)
        if not (inc_hi < ref_lo or ref_hi < inc_lo):
            raise ValueError(
                "station %d: incident window [%d, %d] and reflected window"
                " [%d, %d] overlap -- s8 separates the pulses in TIME; an"
                " overlapping pair cannot be measured peak-to-peak"
                % (cell, inc_lo, inc_hi, ref_lo, ref_hi))

        x = v[:, k]
        inc, ref = x[inc_lo:inc_hi + 1], x[ref_lo:ref_hi + 1]
        a_inc = float(inc.max() - inc.min())        # s8 step 4: peak-to-peak
        a_ref = float(ref.max() - ref.min())
        if not a_inc > 0.0:
            raise ValueError("station %d: incident window %d..%d is flat, so"
                             " |Gamma| is undefined" % (cell, inc_lo, inc_hi))
        gamma = a_ref / a_inc                       # s8 step 5, amplitude ratio
        gamma_db = 20.0 * math.log10(gamma) if gamma > 0.0 else None

        inc0, ref0 = inc - inc.mean(), ref - ref.mean()   # s8 step 6: DC removed
        dot = float(inc0 @ ref0)
        norm = math.sqrt(float(inc0 @ inc0) * float(ref0 @ ref0))
        corr = (dot / norm) if norm > 0.0 else 0.0
        sign = -1 if dot < 0.0 else 1

        # s8 step 7 is written as sum(v^2) over the windows, so it is applied to
        # the RAW segments: |Gamma| and the sign above are DC-immune (max-min,
        # mean-removed dot product) and this cross-check deliberately is not.
        e_inc, e_ref = float(inc @ inc), float(ref @ ref)
        energy_ratio = (e_ref / e_inc) if e_inc > 0.0 else None
        amp_from_energy = (math.sqrt(energy_ratio)
                           if energy_ratio is not None else None)
        if amp_from_energy is None or not gamma > 0.0:
            energy_agree, suspect = None, True
        else:
            energy_agree = amp_from_energy / gamma
            suspect = not (1.0 / ENERGY_AGREE <= energy_agree <= ENERGY_AGREE)

        # Quiet floors -- all peak-to-peak, all relative to A_inc_pp.
        pre = x[0:inc_lo]              # ends at round(t_inc) - amp_half()
        post = x[post_lo:]             # after the last arrival + amp_half()
        mid_c = (n_inc + n_ref) // 2   # s8 step 8: midway between the arrivals
        mid_lo, mid_hi = mid_c - amp_half(), mid_c + amp_half()
        mid = (x[mid_lo:mid_hi + 1]
               if mid_lo >= 0 and mid_hi <= nsteps - 1 else x[0:0])
        # A gap floor is only a floor if its window really sits in the gap: with
        # S = t_ref - t_inc, the midpoint window needs S >= 4 * amp_half() =
        # 1072 steps.  Cell 200's S is 824.9 (s6), so its gap window OVERLAPS
        # both amplitude windows and measures the wavelet's own -0.446 side
        # lobe (-19.5 dB), not quiet.  Flagged, never silently reported as one.
        mid_clear = bool(mid.size) and ((ref_lo > inc_hi and mid_lo > inc_hi
                                         and mid_hi < ref_lo)
                                        or (inc_lo > ref_hi and mid_lo > ref_hi
                                            and mid_hi < inc_lo))

        out.append(dict(
            cell=cell, x_mm=float(p.get("x_mm", cell * CELL * 1e3)),
            t_inc=t_inc, t_ref=t_ref, n_inc=n_inc, n_ref=n_ref,
            inc_lo=inc_lo, inc_hi=inc_hi, ref_lo=ref_lo, ref_hi=ref_hi,
            A_inc_pp=a_inc, A_ref_pp=a_ref,
            gamma=gamma, gamma_db=gamma_db, gamma_db_units="amplitude dB",
            sign=sign, corr=corr,
            energy_ratio=energy_ratio, amp_from_energy=amp_from_energy,
            energy_agree=energy_agree, suspect=suspect,
            floor_mid=(float(mid.max() - mid.min()) / a_inc)
                      if mid.size else None,
            floor_mid_n=int(mid.size), floor_mid_lo=mid_lo, floor_mid_hi=mid_hi,
            floor_mid_clear=mid_clear,
            floor_pre=(float(pre.max() - pre.min()) / a_inc)
                      if pre.size else None,
            floor_pre_n=int(pre.size),
            floor_post=(float(post.max() - post.min()) / a_inc)
                       if post.size else None,
            floor_post_n=int(post.size)))

    # Aggregate: reported BESIDE the per-station numbers, never instead of them
    # (s8 step 9).  gamma >= 0 by construction (a ratio of peak-to-peaks), so
    # mean/median |Gamma| are mean/median gamma and the sign travels separately.
    gammas = [s["gamma"] for s in out]
    g_lo, g_hi = min(gammas), max(gammas)
    neg = sum(1 for s in out if s["sign"] < 0)
    pos = len(out) - neg
    majority = -1 if neg > pos else (1 if pos > neg else 0)   # 0 = no majority
    agg = dict(
        n_stations=len(out),
        gamma_mean=float(np.mean(gammas)),
        gamma_median=float(np.median(gammas)),
        gamma_min=g_lo, gamma_max=g_hi,
        spread=(g_hi / g_lo) if g_lo > 0.0 else None,   # s9: > 2 forces R3
        sign_negative=neg, sign_positive=pos,
        sign_majority=majority,
        sign_agree=(neg if majority < 0 else (pos if majority > 0 else 0)),
        suspect=sum(1 for s in out if s["suspect"]))

    return dict(arm=preds[0].get("arm", arm), nsteps=nsteps,
                amp_half=amp_half(), search_half=SEARCH_HALF,
                stations=out, aggregate=agg)


# ---------------------------------------------------------------------------
# selftest (b): section 8's estimator on SYNTHETIC records built from section 6
# ---------------------------------------------------------------------------

def _db_below_r1(rel):
    """How far a relative floor sits below s9's R1 threshold, in dB."""
    if rel is None:
        return "n/a"
    if rel <= 0.0:
        return "underflow (0.0)"
    return "%.1f dB" % (20.0 * math.log10(0.0316 / rel))


def selftest_estimator():
    """(b) -- does the s8 estimator recover a KNOWN |Gamma| from s6's arrivals?

    Every synthetic record is built from the SAME frozen prediction table the
    real run uses (ricker_ref(t, t_inc * dt, F_PULSE) for the incident packet, a
    scaled copy at t_ref * dt for the reflection, on a 3200-step axis), so what
    is tested is the estimator as it will be applied, not a convenient stand-in.
    Returns the named PASS/FAIL rows it printed.
    """
    rows = []

    def report(name, ok, detail):
        rows.append((name, bool(ok)))
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))

    def synth(scale, dc=0.0, arm=ARM_PML, nsteps=NSTEPS, reflection=True):
        """(nsteps, 4) record from s6's table and s4's wavelet -- no invention."""
        preds = arm_predictions(arm)
        t = np.arange(nsteps) * DT_FROZEN
        rec = np.zeros((nsteps, len(preds)), dtype=float)
        for k, p in enumerate(preds):
            col = np.array([ricker_ref(tt, p["t_inc"] * DT_FROZEN, F_PULSE)
                            for tt in t])
            if reflection:
                col = col + float(scale) * np.array(
                    [ricker_ref(tt, p["t_ref"] * DT_FROZEN, F_PULSE)
                     for tt in t])
            rec[:, k] = col
        return rec + float(dc), preds

    # (1) -40 dB: a copy of 1e-2 must come back as 1e-2 and -40.0 dB.
    rec, preds = synth(1e-2)
    out = estimate_record(rec, preds)
    for s in out["stations"]:
        rel = abs(s["gamma"] - 1e-2) / 1e-2
        db = s["gamma_db"]
        report("(1) -40 dB cell %d gamma/dB" % s["cell"],
               rel <= 0.02 and abs(db + 40.0) <= 0.2,
               "%.8e vs 1e-2 (rel %+.2e, tol 2e-2) / %+.5f dB vs -40.0"
               " (dev %+.5f, tol 0.2)" % (s["gamma"], rel, db, db + 40.0))

    # (2) -20 dB and -5 dB the same way.
    for level, scale in ((-20.0, 1e-1), (-5.0, 10.0 ** (-5.0 / 20.0))):
        rec, preds = synth(scale)
        out = estimate_record(rec, preds)
        for s in out["stations"]:
            rel = abs(s["gamma"] - scale) / scale
            db = s["gamma_db"]
            report("(2) %.0f dB cell %d gamma/dB" % (level, s["cell"]),
                   rel <= 0.02 and abs(db - level) <= 0.2,
                   "%.8e vs %.8e (rel %+.2e) / %+.5f dB vs %.1f (dev %+.5f)"
                   % (s["gamma"], scale, rel, db, level, db - level))

    # (3) an INVERTED copy: |Gamma| stays 1, the sign must go to -1 everywhere.
    rec, preds = synth(-1.0)
    out = estimate_record(rec, preds)
    signs = [s["sign"] for s in out["stations"]]
    report("(3) inverted copy: sign -1 x4", all(x == -1 for x in signs),
           "signs %s; aggregate majority %+d, agreeing %d/4"
           % (signs, out["aggregate"]["sign_majority"],
              out["aggregate"]["sign_agree"]))
    worst = max(abs(s["gamma"] - 1.0) for s in out["stations"])
    report("(3) inverted copy: |Gamma| = 1", worst <= 0.02,
           "worst deviation %.2e (tol 2e-2); |Gamma| %s"
           % (worst, " ".join("%.6f" % s["gamma"] for s in out["stations"])))

    # (4) NO reflection: |Gamma| must sit under 1e-3, and the quiet floors are
    # read against the 1e-3 target they CANNOT meet (see the two NOTEs below).
    rec, preds = synth(0.0, reflection=False)
    out = estimate_record(rec, preds)
    worst_g = max(s["gamma"] for s in out["stations"])
    report("(4) no reflection: |Gamma| < 1e-3", worst_g < 1e-3,
           "worst |Gamma| over 4 stations %.2e, %s below R1 3.16e-2"
           % (worst_g, _db_below_r1(worst_g)))
    # s8 step 8's gap window is a FLOOR only where it really sits in the gap:
    # its midpoint centre needs S = t_ref - t_inc >= 4*amp_half() = 1072 steps,
    # and cell 200's S is 825 (s6), so ITS window straddles both amplitude
    # windows and reads the wavelet's own side lobe.  That station is PRINTED
    # and EXCLUDED, never counted as quiet; the gate is the clear stations'.
    clear = [s for s in out["stations"] if s["floor_mid_clear"]]
    dirty = [s for s in out["stations"] if not s["floor_mid_clear"]]
    for s in dirty:
        print("NOTE  (4) cell %d is NOT a gap floor and is EXCLUDED above: its"
              " s8-step-8 window [%d, %d] (+/-%d) overruns the incident"
              " [%d, %d] and the reflected [%d, %d] windows -- separation"
              " %.1f < 4*%d = %d steps -- so it reads %.4f (%.1f dB of"
              " A_inc_pp), the wavelet's own side lobe, not quiet."
              % (s["cell"], s["floor_mid_lo"], s["floor_mid_hi"], amp_half(),
                 s["inc_lo"], s["inc_hi"], s["ref_lo"], s["ref_hi"],
                 s["t_ref"] - s["t_inc"], amp_half(), 4 * amp_half(),
                 s["floor_mid"] or 0.0,
                 20.0 * math.log10(s["floor_mid"])
                 if (s["floor_mid"] or 0.0) > 0.0 else float("-inf")))

    # A 1e-3 gap floor is NOT REACHABLE, and the reason is arithmetic: the
    # +/-amp_half() window is placed edge-to-edge against the supports, so its
    # nearest edge sits S/2 - amp_half() steps from an arrival -- 16.5 steps
    # PAST the |a| = 2.5 support edge at cell 120 -- where this analytic Ricker
    # (emfit.evolve.ricker, truncated nowhere) is still 1.14% of its peak.  The
    # clear stations are therefore held to the CLOSED FORM of the very window
    # they measure (an identity to 1e-9, not a tolerance), and the 1e-3 target
    # is PRINTED with the number that misses it.
    worst_rel, f_mid = 0.0, 0.0
    for s in clear:
        p = [q for q in preds if q["cell"] == s["cell"]][0]
        seg = np.array([ricker_ref(n * DT_FROZEN, p["t_inc"] * DT_FROZEN,
                                   F_PULSE)
                        for n in range(s["floor_mid_lo"],
                                       s["floor_mid_hi"] + 1)])
        want = float(seg.max() - seg.min()) / s["A_inc_pp"]
        got = s["floor_mid"] or 0.0
        f_mid = max(f_mid, got)
        worst_rel = max(worst_rel, abs(got - want) / want if want > 0.0
                        else abs(got - want))
    report("(4) gap floors == closed form of the window",
           bool(clear) and worst_rel <= 1e-9,
           "cells %s recover the source tail to %.1e (tol 1e-9); worst floor"
           " %.2e (%s of A_inc_pp), MISSES the 1e-3 target by %.1fx"
           % ([s["cell"] for s in clear], worst_rel, f_mid,
              _db_below_r1(f_mid), f_mid / 1e-3))

    f_post = max(s["floor_post"] or 0.0 for s in out["stations"])
    report("(4) POST floor < 1e-3", f_post < 1e-3,
           "POST floor %.2e (%s of A_inc_pp) over the %d-step tail starting"
           " %d steps after the LAST arrival"
           % (f_post, _db_below_r1(f_post),
              out["stations"][0]["floor_post_n"], amp_half()))
    f_pre = max(s["floor_pre"] or 0.0 for s in out["stations"])
    print("NOTE  (4) the PRE window floor is %.4f (%.1f dB of A_inc_pp), NOT the"
          " <1e-3 target: it ends at round(t_inc) - %d steps, exactly the s4"
          " |a| = 2.5 support edge, where the Ricker is still at %.4f of peak --"
          " that shoulder, not estimator noise, is what a PRE window measures."
          % (f_pre, 20.0 * math.log10(f_pre) if f_pre > 0 else float("-inf"),
             amp_half(), abs((1.0 - 2.0 * 2.5 ** 2) * math.exp(-2.5 ** 2))))
    t_last = max(float(p["t_ref"]) for p in preds)
    edge = abs(ricker_ref((int(math.ceil(t_last + amp_half()))) * DT_FROZEN,
                          t_last * DT_FROZEN, F_PULSE))
    print("NOTE  (4) the POST floor passes only because this record has NO"
          " reflection at all: a real record's POST window starts %d steps"
          " after the last REFLECTED arrival, where the same analytic tail"
          " stands at %.4f of A_inc_pp -- the PRE shoulder again, and the same"
          " 1e-3 target missed."
          % (amp_half(), edge / float(out["stations"][0]["A_inc_pp"])))

    # (5) a DC offset of 1e3 x the incident peak: max-min and mean-removed dots
    # must both survive it.
    rec0, preds = synth(1e-1)
    dc = 1e3 * float(np.max(np.abs(rec0)))
    out0 = estimate_record(rec0, preds)
    out1 = estimate_record(rec0 + dc, preds)
    move = max(abs(b["gamma"] - a["gamma"]) / a["gamma"]
               for a, b in zip(out0["stations"], out1["stations"]))
    signs_ok = all(a["sign"] == b["sign"]
                   for a, b in zip(out0["stations"], out1["stations"]))
    report("(5) DC 1e3 x peak: gamma moves < 1%", move < 0.01 and signs_ok,
           "DC %.1f; worst relative move %.2e (tol 1e-2), signs %s -> %s"
           % (dc, move, [a["sign"] for a in out0["stations"]],
              [b["sign"] for b in out1["stations"]]))
    print("NOTE  (5) s8 step 7's energy cross-check is NOT DC-immune by"
          " construction (sum v^2 on raw windows): station 18 reads %.4f ->"
          " %.4f, %.0f -> %.0f dB of |Gamma|, flagging %d -> %d suspect."
          % (out0["stations"][0]["amp_from_energy"],
             out1["stations"][0]["amp_from_energy"],
             20.0 * math.log10(out0["stations"][0]["amp_from_energy"]),
             20.0 * math.log10(out1["stations"][0]["amp_from_energy"]),
             out0["aggregate"]["suspect"], out1["aggregate"]["suspect"]))

    # (6) non-overlap and containment, for EVERY station of BOTH arms.
    for arm in ARMS:
        preds = arm_predictions(arm)
        gaps = []
        for p in preds:
            _ni, inc_lo, inc_hi = arrival_window(p["t_inc"], NSTEPS)
            _nr, ref_lo, ref_hi = arrival_window(p["t_ref"], NSTEPS)
            gaps.append(max(ref_lo - inc_hi - 1, inc_lo - ref_hi - 1))
        report("(6) %s windows disjoint" % arm, all(g > 0 for g in gaps),
               "min gap %d steps between the +/-%d windows (cells %s, sep %s)"
               % (min(gaps), amp_half(), [p["cell"] for p in preds],
                  " ".join("%.1f" % (float(p["t_ref"]) - float(p["t_inc"]))
                           for p in preds)))
        ok, worst_dev = True, 0.0
        for p in preds:
            for key in ("t_inc", "t_ref"):
                t = float(p[key])
                _n, lo, hi = arrival_window(t, NSTEPS)
                worst_dev = max(worst_dev, abs(t - _n))
                ok = ok and (lo <= t <= hi)
                for shift in (-SEARCH_HALF, SEARCH_HALF):
                    # s8 steps 2-3: the arrival is only known to +/-SEARCH_HALF,
                    # so every window must still fit if it landed on that edge.
                    try:
                        arrival_window(_n + shift, NSTEPS)
                    except ValueError:
                        ok = False
        report("(6) %s arrival inside window+/-%d" % (arm, SEARCH_HALF), ok,
               "worst |t_true - centre| %.3f steps, window +/-%d; fits at both"
               " +/-%d edges (NB SEARCH_HALF %d exceeds the window by %d steps)"
               % (worst_dev, amp_half(), SEARCH_HALF, SEARCH_HALF,
                  SEARCH_HALF - amp_half()))

    # (7) the refusal paths must raise cleanly, never return a silent number.
    try:
        estimate_record(np.zeros((1500, len(STATIONS))), arm=ARM_PML)
    except ValueError as exc:
        report("(7) undersized record refuses", True, "ValueError: %s" % exc)
    except Exception as exc:                       # noqa: BLE001 -- wrong type
        report("(7) undersized record refuses", False,
               "raised %s, not a clean ValueError: %s"
               % (type(exc).__name__, exc))
    else:
        report("(7) undersized record refuses", False,
               "returned a number for a record too short to hold the windows")
    bad = [dict(p) for p in arm_predictions(ARM_PML)]
    for p in bad:
        p["t_ref"] = float(p["t_inc"]) + 100.0
    try:
        estimate_record(np.zeros((NSTEPS, len(STATIONS))), bad)
    except ValueError as exc:
        report("(7) overlapping windows refuse",
               "overlap" in str(exc).lower(), "ValueError: %s" % exc)
    except Exception as exc:                       # noqa: BLE001 -- wrong type
        report("(7) overlapping windows refuse", False,
               "raised %s, not a clean ValueError: %s"
               % (type(exc).__name__, exc))
    else:
        report("(7) overlapping windows refuse", False,
               "returned a number for windows that overlap")

    failed = sum(1 for _n, ok in rows if not ok)
    print("selftest (b): %d check(s), %d failed" % (len(rows), failed))
    return rows


# ---------------------------------------------------------------------------
# cli -- only --selftest (and --help) do anything in chunk 2
# ---------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(
        description="Pulse-reflection measurement of the xmax PML boundary"
                    " (prereg_pulse_reflection_v2.md).  Chunk 2 of 4: frozen"
                    " constants, section 6 predictions, self-test (a), the"
                    " section 8 estimator and self-test (b).")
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
                   help="frozen-table, prediction and section 8 estimator"
                        " checks; no solve, no emfit")
    p.add_argument("--force", action="store_true", help="overwrite artefacts")
    args = p.parse_args(argv)

    if args.selftest:
        ok_a = selftest_predictions() == 0
        rows_b = selftest_estimator()
        ok_b = bool(rows_b) and all(ok for _n, ok in rows_b)
        print("%s  (chunk 2: s6 recomputed from the constants + s8 estimator"
              " on synthetic records)"
              % ("SELFTEST 2/2 PASS" if (ok_a and ok_b) else "SELFTEST FAILED"))
        return 0 if (ok_a and ok_b) else 1

    # NOTHING ELSE EXISTS YET, and a premature run must not look like a solve:
    # every remaining flag refuses here, with a distinct non-zero status.
    print("run_pulse.py: %s is NOT implemented in chunk 2 of 4.  This build"
          " holds the frozen constants, section 6's predictions, the section 8"
          " estimator and self-tests (a) and (b) only -- it solves nothing and"
          " writes no file.  Use --selftest."
          % ("--analyse" if args.analyse else "--arm %s" % args.arm),
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

# ---------------------------------------------------------------------------
# CHUNK MAP -- chunk 2 of 4.  This file is EXTENDED below this line, never
# rewritten above it.  What comes next:
#   chunk 2  DONE (above): section 8's estimator on SYNTHETIC records built
#            with ricker_ref() -- known |Gamma| recovery, the +/-268
#            peak-to-peak windows, the arm-B sign check, the quiet-gap floor,
#            plus the PRE/POST floors and the clear/contaminated gap flag.
#   chunk 3  the two solve arms (s7): mesh via resolved_box() /
#            cfg_from_resolved(), excite='pulse', the per-step station
#            recorder, the capture npz of s14.
#   chunk 4  --analyse: re-derive every number from that npz with NO new solve,
#            plus section 9's decision rule.
# ---------------------------------------------------------------------------
