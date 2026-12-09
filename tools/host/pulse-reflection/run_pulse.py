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
by editing either side.  CHUNK 4 OF 4: the constants, section 6, self-test
(a), section 8's estimator with self-test (b), the two arms' plumbing with
self-test (c), and now the SOLVE -- one arm per invocation, the RAW per-step
station trace, s14's capture npz, and self-test (d) on the recorder itself.
This chunk also holds the ANALYSIS: --analyse reads that npz back and
re-derives every number from it with no new solve -- the capture load and pair
check, s9 STEP 0's control gate, s9's R1/R2/R3 ladder, s11's A_inc report and
s14's pulse_summary.json.
Chunk map at the end of the file.

AMENDED, STILL PRE-DATA: prereg_pulse_reflection_v3.md (A1-A5) supersedes
s8 steps 2-3 and s8 step 8 and clarifies s8 step 7 -- the +/-280 peak SEARCH
is GONE (fixed windows on the frozen s6 predictions), the midpoint floor is
WITHDRAWN in favour of two DERIVED floors placed outside every packet
support, and every |Gamma| now carries a resolution limit.  v2 remains
binding on every clause v3 does not list.
"""

import argparse
import contextlib
import json
import math
import os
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
R1_GAMMA = 0.0316                    # s9: R1's -30 dB ratio; A3's resolution rule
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


def ricker_pp():
    """The Ricker's own peak-to-peak: 1 - (-0.4463) = 1.4463 -- s4, in peak units.

    This is the NORMALISER of A3's analytic cross_leak bound, and it is the
    number the s8 step-4 window reads whenever the window holds both side
    lobes (A1 (c)): a displacement |d| <= 268 - 131.5 = 136.5 steps leaves the
    window's peak-to-peak EXACTLY here, which is what makes the ratio
    invariant to a small arrival error.
    """
    return 1.0 - ricker_shape()["side_lobe_amp"]


def quiet_windows(preds=None, nsteps=NSTEPS):
    """A2's two DERIVED quiet floors -- outside EVERY packet support, both arms.

    PRE  = [0, floor(t_inc_min - support_half - SEARCH_HALF)]
    POST = [ceil(t_ref_max + support_half + SEARCH_HALF), nsteps - 1]

    t_inc_min is taken over the STATIONS (t_inc carries no arm dependence) and
    t_ref_max over BOTH ARMS, so ONE pair of windows serves both records: the
    PEC arm is the later one by 21.153 steps (s7), and a per-arm POST edge
    would put the pml record's window 21 steps inside its own margin.
    Rounding is AWAY from the packets (floor for PRE, ceil for POST) so the
    guard can only grow.  support_half (268.47) is the |a| <= 2.5 edge and
    SEARCH_HALF (280) is s8's declared arrival tolerance, so the margin per
    side is 548.47 steps -- NOT one amplitude window: the WITHDRAWN s8-step-8
    midpoint window needed 4 * amp_half() = 1072 steps of separation and cell
    200 has 824.9 (A2 (i)), which is why it is gone rather than retuned.

    preds is an OPTIONAL override used only by self-test (8) to prove the
    construction; a default call always scans both arms.  Raises ValueError --
    never returns a zero-length floor -- if either window would be empty, so a
    change to NSTEPS or to section 6's table cannot silently produce a floor
    over no samples at all.
    """
    rows = list(preds) if preds is not None else predictions()
    t_inc_min = min(float(r["t_inc"]) for r in rows)
    t_ref_max = max(float(r["t_ref"]) if "t_ref" in r
                    else max(float(r["t_ref_pml"]), float(r["t_ref_pec"]))
                    for r in rows)
    half = ricker_shape()["support_half_steps"]
    pre_hi = int(math.floor(t_inc_min - half - SEARCH_HALF))
    post_lo = int(math.ceil(t_ref_max + half + SEARCH_HALF))
    if pre_hi < 0:
        raise ValueError(
            "A2 PRE window is empty: t_inc_min %.3f - support_half %.4f -"
            " SEARCH_HALF %d puts its last step at %d < 0"
            % (t_inc_min, half, SEARCH_HALF, pre_hi))
    if post_lo > nsteps - 1:
        raise ValueError(
            "A2 POST window is empty: t_ref_max %.3f + support_half %.4f +"
            " SEARCH_HALF %d puts its first step at %d, past the last step"
            " %d of a %d-step record (need nsteps >= %d)"
            % (t_ref_max, half, SEARCH_HALF, post_lo, nsteps - 1, nsteps,
               post_lo + 1))
    return dict(pre_lo=0, pre_hi=pre_hi, pre_n=pre_hi + 1,
                post_lo=post_lo, post_hi=nsteps - 1, post_n=nsteps - post_lo,
                t_inc_min=t_inc_min, t_ref_max=t_ref_max,
                support_half=half, guard=SEARCH_HALF)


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
    280 is a DECLARED ARRIVAL TOLERANCE -- under v2 it sized the s8-step-2/3
    peak SEARCH, which A1 REMOVES: the window is centred on the PREDICTED
    arrival and no search happens at all, because the prediction is good to
    0.0695 steps (chunk-1 self-test) and a search in a quiet window would only
    maximise noise.  SEARCH_HALF now survives ONLY as the guard that pushes
    A2's quiet floors clear of every support, and it still must never be used
    as a window width: a 280 window is no longer the support, and a 268 search
    box would exclude a declared-legal arrival.  So the windows below are 268
    wide.
    """
    n = int(round(float(t_pred)))
    lo, hi = n - amp_half(), n + amp_half()
    if lo < 0 or hi > nsteps - 1:
        raise ValueError(
            "s8 window around arrival %.3f steps ([%d, %d], +/-%d) does not fit"
            " inside a %d-step record (need nsteps >= %d)"
            % (float(t_pred), lo, hi, amp_half(), nsteps, hi + 1))
    return n, lo, hi


def cross_leak_analytic(p, nsteps=NSTEPS, a_inc_pp=None):
    """A3's cross_leak -- ANALYTIC BOUND, from ricker_ref() and s6 only, no data.

    The reflected window opens (t_ref - amp_half()) - t_inc steps after the
    incident PEAK, so the incident packet's own tail is still inside it and
    sets a floor under the reflected peak-to-peak whether the field is quiet or
    not.  That floor is computed in closed form from the frozen s6 times and
    s4's wavelet, normalised by the station's measured A_inc_pp when it is
    known (so it is directly comparable with floor_pre / floor_post), else by
    the wavelet's own ricker_pp().

    A row WITHOUT a resolved 't_ref' (a raw s6 row, both arms present) takes the
    EARLIER of the two reflections, so the bound covers both arms at once.
    """
    t_inc = float(p["t_inc"])
    t_ref = (float(p["t_ref"]) if "t_ref" in p
             else min(float(p["t_ref_pml"]), float(p["t_ref_pec"])))
    _n, lo, hi = arrival_window(t_ref, nsteps)
    seg = np.array([ricker_ref(n * DT_FROZEN, t_inc * DT_FROZEN, F_PULSE)
                    for n in range(lo, hi + 1)])
    pp = float(seg.max() - seg.min())
    norm = ricker_pp() if a_inc_pp is None else float(a_inc_pp)
    return (pp / norm) if norm > 0.0 else None


def estimate_record(rec, preds=None, arm=ARM_PML):
    """Section 8's estimator on ONE raw 4-station record -- arithmetic only.

    rec is (nsteps, 4): one RAW voltage per step per station, in STATIONS order;
    chunk 3's recorder produces exactly that.  preds defaults to this ARM's s6
    rows (s8 step 3: the reflection time belongs to the arm).

    Per station: A_pp = max - min over the +/-amp_half() INCIDENT and REFLECTED
    windows (s8 step 4), |Gamma| = A_ref/A_inc and its 20*log10 as an AMPLITUDE
    ratio (step 5), the sign of the mean-removed inner product plus that
    product's normalised correlation (step 6), the energy ratio and its square
    root beside |Gamma| with the "suspect" flag step 7 declares, and A2's two
    DERIVED quiet floors, PRE and POST, placed outside every packet support of
    BOTH arms.  s8 step 8's midpoint window is WITHDRAWN: it needs 1072 steps
    of separation and cell 200 has 824.9, so it would measure that station's
    own side lobe.  Each station also carries A3's analytic cross_leak, its
    resolution limit = max(floor_pre, floor_post, cross_leak) and the
    floor_limited flag that rule sets.  Floors are peak-to-peak RELATIVE to
    A_inc_pp, and an empty window reports None with a zero sample count --
    never a fabricated zero.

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

    # A2's two quiet floors are DERIVED ONCE for the whole record: PRE ends
    # before the FIRST incident support, POST starts after the LAST reflected
    # support of EITHER arm, and quiet_windows() REFUSES to return an empty
    # one.  Both arms therefore share one pair of floors.
    qw = quiet_windows(nsteps=nsteps)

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

        # A2's quiet floors -- all peak-to-peak, all relative to A_inc_pp, both
        # placed OUTSIDE every packet support of BOTH arms.
        pre = x[qw["pre_lo"]:qw["pre_hi"] + 1]
        post = x[qw["post_lo"]:qw["post_hi"] + 1]
        floor_pre = (float(pre.max() - pre.min()) / a_inc) if pre.size else None
        floor_post = ((float(post.max() - post.min()) / a_inc)
                      if post.size else None)

        # A3: the incident packet's ANALYTIC leakage into THIS station's
        # reflected window, and the resolution limit the two floors plus that
        # leak set.  None of the three is a measured quantity.
        cleak = cross_leak_analytic(p, nsteps, a_inc)
        parts = [q for q in (floor_pre, floor_post, cleak) if q is not None]
        resolution = max(parts) if parts else None
        # A3 RULE: R1 (|Gamma| < 0.0316) may be claimed ONLY if the measurement
        # PLUS its resolution still sits under R1's own threshold; otherwise
        # the station is FLOOR-LIMITED and its |Gamma| is an UPPER BOUND, never
        # a measurement.  Derived from s9's threshold, no new constant.
        floor_limited = (resolution is None
                         or not (gamma + resolution < R1_GAMMA))

        out.append(dict(
            cell=cell, x_mm=float(p.get("x_mm", cell * CELL * 1e3)),
            t_inc=t_inc, t_ref=t_ref, n_inc=n_inc, n_ref=n_ref,
            inc_lo=inc_lo, inc_hi=inc_hi, ref_lo=ref_lo, ref_hi=ref_hi,
            A_inc_pp=a_inc, A_ref_pp=a_ref,
            gamma=gamma, gamma_db=gamma_db, gamma_db_units="amplitude dB",
            sign=sign, corr=corr,
            energy_ratio=energy_ratio, amp_from_energy=amp_from_energy,
            energy_agree=energy_agree, suspect=suspect,
            floor_pre=floor_pre, floor_pre_n=int(pre.size),
            floor_post=floor_post, floor_post_n=int(post.size),
            floor_pre_window=(qw["pre_lo"], qw["pre_hi"]),
            floor_post_window=(qw["post_lo"], qw["post_hi"]),
            cross_leak=cleak, cross_leak_basis="ANALYTIC BOUND, ricker_ref()",
            resolution=resolution, floor_limited=floor_limited))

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
        suspect=sum(1 for s in out if s["suspect"]),
        # A3: the record's resolution limit is its WORST station's, and s9's
        # "3 or more stations" rule means an R1 claim is floor-limited unless
        # at least three stations are individually resolvable.
        cross_leak=max((s["cross_leak"] for s in out
                        if s["cross_leak"] is not None), default=None),
        resolution=max((s["resolution"] for s in out
                        if s["resolution"] is not None), default=None),
        r1_stations_clean=sum(1 for s in out if not s["floor_limited"]),
        floor_limited=(sum(1 for s in out if not s["floor_limited"]) < 3))

    return dict(arm=preds[0].get("arm", arm), nsteps=nsteps,
                amp_half=amp_half(), search_half=SEARCH_HALF,
                quiet_windows=qw, r1_gamma=R1_GAMMA,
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
    # A2 WITHDRAWS s8 step 8's midpoint window: it needed S >= 4*amp_half() =
    # 1072 steps of separation, cell 200 has 824.9 (s6), and there it instead
    # reads that station's own -0.446 side lobe (0.297 of A_inc_pp).  The two
    # floors that replace it sit OUTSIDE every support of BOTH arms, so nothing
    # is excluded here and nothing is retuned -- every station is gated.
    qw = out["quiet_windows"]
    for s in out["stations"]:
        print("INFO  (4) cell %3d PRE [%d, %d] %.3e | POST [%d, %d] %.3e |"
              " cross_leak %.3e of A_inc_pp"
              % (s["cell"], s["floor_pre_window"][0], s["floor_pre_window"][1],
                 s["floor_pre"] or 0.0, s["floor_post_window"][0],
                 s["floor_post_window"][1], s["floor_post"] or 0.0,
                 s["cross_leak"] or 0.0))

    # The 1e-3 target was UNREACHABLE for the withdrawn window and is routine
    # for the derived ones, and both halves of that are arithmetic: a window
    # placed edge-to-edge with a packet reads the source's own shoulder (2.2%
    # of peak at the |a| = 2.5 edge, still 1.1% sixteen steps beyond it,
    # because ricker_ref() is truncated nowhere), while a window 548.47 steps
    # clear of the support reads ricker_ref() at a = 5.11, i.e. of order 1e-11
    # of peak.  Nothing here is a tuned tolerance: the gate below is the
    # <1e-3 criterion the withdrawn window could not meet at ANY station.

    f_pre = max(s["floor_pre"] or 0.0 for s in out["stations"])
    f_post = max(s["floor_post"] or 0.0 for s in out["stations"])
    have = all(s["floor_pre"] is not None and s["floor_post"] is not None
               for s in out["stations"])
    report("(4) PRE & POST floors < 1e-3",
           have and f_pre < 1e-3 and f_post < 1e-3,
           "PRE [%d, %d] worst %.2e, POST [%d, %d] worst %.2e of A_inc_pp"
           " (%s / %s below R1 3.16e-2)"
           % (qw["pre_lo"], qw["pre_hi"], f_pre, qw["post_lo"], qw["post_hi"],
              f_post, _db_below_r1(f_pre), _db_below_r1(f_post)))
    unit = 1.0 / (math.pi * F_PULSE * DT_FROZEN)
    print("INFO  (4) the floors are DERIVED, not chosen: PRE ends at"
          " floor(%.3f - %.4f - %d) = %d and POST starts at ceil(%.3f + %.4f"
          " + %d) = %d of %d.  At step 0 the source is %.2e of peak"
          " (a = %.4f/%.4f = %.4f), so both floors are numerically zero -- but"
          " NOT bitwise 0.0: cell %d's PRE ends %d steps before its own"
          " arrival, where ricker_ref() is still %.1e."
          % (qw["t_inc_min"], qw["support_half"], qw["guard"], qw["pre_hi"],
             qw["t_ref_max"], qw["support_half"], qw["guard"], qw["post_lo"],
             NSTEPS,
             ricker_ref(0.0, ricker_shape()["t0_steps"] * DT_FROZEN, F_PULSE),
             ricker_shape()["t0_steps"], unit,
             ricker_shape()["t0_steps"] / unit,
             preds[0]["cell"], int(round(preds[0]["t_inc"])) - qw["pre_hi"],
             abs(ricker_ref(qw["pre_hi"] * DT_FROZEN,
                            preds[0]["t_inc"] * DT_FROZEN, F_PULSE))))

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

    # (8) A2 and A3 as NUMBERS, on BOTH arms: the derived PRE/POST windows must
    # clear every support (that is what makes them quiet by construction rather
    # than by tuning), and the analytic cross_leak must clear R1 at every
    # station (it is the incident packet's own tail inside the reflection
    # window, so it floors every |Gamma| that station could ever measure).
    qw8 = quiet_windows()
    half8 = qw8["support_half"]
    inc8 = [float(p["t_inc"]) for a in ARMS for p in arm_predictions(a)]
    ref8 = [float(p["t_ref"]) for a in ARMS for p in arm_predictions(a)]
    pre_slack = min(inc8) - half8 - qw8["pre_hi"]
    post_slack = qw8["post_lo"] - (max(ref8) + half8)
    report("(8a) PRE & POST clear every support, both arms",
           pre_slack >= 0.0 and post_slack >= 0.0,
           "PRE hi %d is %.3f steps before the earliest support start %.3f;"
           " POST lo %d is %.3f steps after the latest support end %.3f"
           " (support = t +/- %.3f, 8 packets over 2 arms)"
           % (qw8["pre_hi"], pre_slack, min(inc8) - half8, qw8["post_lo"],
              post_slack, max(ref8) + half8, half8))
    leak = {}
    for a in ARMS:
        for p in arm_predictions(a):
            leak[(a, int(p["cell"]))] = cross_leak_analytic(p)
        print("INFO  (8b) %-6s cross_leak: %s of A_inc_pp"
              % (a, " ".join("%d %.2e" % (c, leak[(a, c)]) for c in sorted(
                  cell for arm, cell in leak if arm == a))))
    worst8 = max(leak.values())
    report("(8b) cross_leak < R1 at every station, both arms",
           worst8 < R1_GAMMA,
           "worst %.2e (%.1f dB of A_inc_pp), %s below R1 3.16e-2"
           % (worst8, 20.0 * math.log10(worst8), _db_below_r1(worst8)))

    failed = sum(1 for _n, ok in rows if not ok)
    print("selftest (b): %d check(s), %d failed" % (len(rows), failed))
    return rows


# ---------------------------------------------------------------------------
# cli -- --selftest checks; --arm VERIFIES ITS SETUP and stops (chunk 4 solves)
# ---------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(
        description="Pulse-reflection measurement of the xmax PML boundary"
                    " (prereg_pulse_reflection_v2.md).  Chunk 4 of 4: the"
                    " frozen constants, section 6 predictions, self-test (a),"
                    " the section 8 estimator with self-test (b), the two arms'"
                    " plumbing with self-test (c), and the SOLVE with self-test"
                    " (d) on the recorder -- --arm writes one arm's capture"
                    " npz; --analyse re-derives R1/R2/R3 from an existing"
                    " capture pair, without solving.")
    p.add_argument("--arm", choices=ARMS, default=None,
                   help="solve ONE arm (s7) and write its capture npz")
    p.add_argument("--all", action="store_true",
                   help="solve BOTH arms, sequentially, one npz each")
    p.add_argument("--setup", action="store_true",
                   help="chunk 3a's check only: both cfgs, the guards and the"
                        " arm diff; no grid, no layer, no step; exits 3")
    p.add_argument("--tag", metavar="TAG", default=None, help="artefact tag")
    p.add_argument("--out", metavar="DIR", default=OUT_DIR,
                   help="artefact directory (default %s)" % OUT_DIR)
    p.add_argument("--smoke", action="store_true",
                   help="wiring only: %d steps, npz named _smoke" % SMOKE_NSTEPS)
    p.add_argument("--nsteps", type=int, default=NSTEPS,
                   help="record length in steps (frozen %d)" % NSTEPS)
    p.add_argument("--f-pulse", dest="f_pulse", type=float, metavar="HZ",
                   default=F_PULSE, help="Ricker f (frozen %.4e Hz)" % F_PULSE)
    p.add_argument("--threads", type=int, default=4, help="OMP/MKL (s3: 4)")
    p.add_argument("--analyse", nargs="?", const="all", default=None,
                   metavar="PATH", help="re-derive from the capture pair in PATH"
                                        " (bare --analyse: the --out dir)")
    p.add_argument("--selftest", action="store_true",
                   help="frozen-table, prediction and section 8 estimator"
                        " checks; no solve, no emfit")
    p.add_argument("--capture-signals", dest="capture_signals",
                   action="store_true",
                   help="ALSO record the 11 raw study quantities per step"
                        " (C9/V1 instrument capture; see"
                        " tools/host/c9/PREREG_V1_CAPTURE.md)")
    p.add_argument("--variant", choices=sorted(VARIANT_BOXES), default=None,
                   help="a declared DIAGNOSTIC box (default: the frozen box);"
                        " a variant run refuses the frozen --out dir")
    p.add_argument("--force", action="store_true", help="overwrite artefacts")
    args = p.parse_args(argv)

    # A variant is a diagnostic, so it may not land in the frozen run's own
    # directory: the V1 record there must stay the frozen record.
    if args.variant is not None and (
            os.path.abspath(args.out) == os.path.abspath(OUT_DIR)):
        print("run_pulse.py: --variant %s is a declared diagnostic box and may"
              " not be written into the frozen configuration's output"
              " directory (%s, the frozen run's own) -- give it its own"
              " --out.  Nothing was run." % (args.variant, args.out),
              file=sys.stderr)
        return 2

    if args.selftest:
        ok_a = selftest_predictions() == 0
        rows_b = selftest_estimator()
        ok_b = bool(rows_b) and all(ok for _n, ok in rows_b)
        rows_c = selftest_arms()
        ok_c = bool(rows_c) and all(ok for _n, ok in rows_c)
        rows_d = selftest_recorder()
        ok_d = bool(rows_d) and all(ok for _n, ok in rows_d)
        rows_e = selftest_analysis()
        ok_e = bool(rows_e) and all(ok for _n, ok in rows_e)
        rows_f = selftest_refusal()
        ok_f = bool(rows_f) and all(ok for _n, ok in rows_f)
        # The banner's count is DERIVED from this list, never typed: a group
        # added above must not leave "n/n" claiming a number it does not have.
        groups = [ok_a, ok_b, ok_c, ok_d, ok_e, ok_f]
        ok = all(groups)
        print("%s  (chunk 4: s6 recomputed from the constants + the s8"
              " estimator on synthetic records + the two arms' plumbing + the"
              " raw recorder and its npz payload + the analysis of a capture"
              " pair and the R1/R2/R3 verdict + call_study's tolerance of"
              " studies' own station-fit refusal)"
              % ("SELFTEST %d/%d PASS" % (sum(groups), len(groups))
                 if ok else "SELFTEST FAILED"))
        return 0 if ok else 1

    # --analyse READS a capture pair; --arm/--all WRITE one.  `is not None`
    # keeps a bare --arm/--all out of the analysis branch entirely.
    if args.analyse is not None and (args.arm is not None or args.all):
        print("run_pulse.py: --analyse re-derives FROM a capture; --arm/--all"
              " solve and WRITE one -- pick one mode.", file=sys.stderr)
        return 2
    if args.analyse is not None:
        if args.analyse == "all":
            args.analyse = args.out
        try:
            return analyse_pair(args)
        except (CaptureRefused, OSError) as exc:
            print("run_pulse.py: %s" % exc, file=sys.stderr)
            return 2

    # --setup is chunk 3a's body, unchanged: it builds both cfgs, holds them to
    # s3 and says so -- and then STOPS with 3, because a setup run must not exit
    # like a solve.
    if args.setup:
        args.arm = args.arm or "all"
        return press_setup(args)

    # --arm and --all are the SOLVE, and exactly one of them names the run.
    if args.all and args.arm is not None:
        print("run_pulse.py: --arm %s and --all ask for different runs -- pick"
              " one." % args.arm, file=sys.stderr)
        return 2
    arms = list(ARMS) if args.all else ([args.arm] if args.arm else [])
    if not arms:
        print("run_pulse.py: nothing to do -- --arm {pml,pecref} or --all solves"
              " and writes the capture npz, --setup only verifies the cfgs,"
              " --selftest checks, --analyse re-derives from a capture pair.",
              file=sys.stderr)
        return 2
    status = 0
    for arm in arms:
        status = run_arm(arm, args) or status
    return status


# ---------------------------------------------------------------------------
# s7's two arms -- ONE attribute apart, and NOTHING below solves: the layer
# factory records what studies ASKED for and builds what s7 says the arm gets,
# so the two runs are one swap apart instead of one edit apart.
# ---------------------------------------------------------------------------

#: s7: the two arms differ in ONE place -- whether the production xmax layer is
#: built.  studies.py:3330 asks for ("xmin", "xmax", "ymin", "ymax") +
#: (("zmax",) if n_top else ()), and studies.py:3339 hands that tuple to PML(),
#: so ARM_WALLS[ARM_PML] is what studies asks for UNAIDED (this box has n_top 0,
#: hence no zmax entry).  The control is that tuple with xmax TAKEN AWAY and
#: NOTHING else moved -- not the thickness, not the order, not the target.
ARM_WALLS = {
    ARM_PML: ("xmin", "xmax", "ymin", "ymax"),
    ARM_PEC: ("xmin", "ymin", "ymax"),
}
PML_TARGET = 1e-4      # studies.py:3339: the target prod1's layer was built at
PML_ORDER = 2          # studies.py:3339: the grading order it was built at

#: Every layer the installed factory built, in call order -- one record per
#: call.  Module-level, so chunk 3b can print what studies ACTUALLY asked for
#: rather than what this driver remembers asking for.
PML_RECORDS = []


def arm_walls(arm):
    """s7's wall tuple for *arm* -- the ONLY difference between the two runs.

    Raises rather than defaulting: an arm this file does not know is not
    "probably the control", it is a typo that would run the same arm twice and
    then report the difference between a run and itself.
    """
    if arm not in ARM_WALLS:
        raise ValueError("arm must be one of %r, got %r"
                         % (sorted(ARM_WALLS), arm))
    return ARM_WALLS[arm]


def _real_pml():
    """``emfit.pml.PML``, imported at CALL time -- never at module level.

    studies.py:56 does ``from emfit.pml import PML``; this is the class the
    factory falls back to when no caller injects one.  Lazy, because emfit needs
    the compiled kernel and self-test (c) and --arm must run without it.
    """
    from emfit.pml import PML
    return PML


def pml_factory(walls, target=PML_TARGET, *, real=None, records=None):
    """A stand-in for ``emfit.pml.PML`` that FORCES *walls* and *target*.

    Signature-identical to ``PML`` (grid, thickness_cells=20, order=2,
    target=1e-4, axes=("x","y"), cc=None, walls=None, audit=None), because
    studies.py:56 imports the NAME and studies.py:3339 calls it: a factory that
    does not accept every argument the caller passes is an immediate TypeError,
    not a subtle error.  Same hook as run_s1_pml.install_layer (which
    substitutes ``target``) and run_s0_pecbox.neutralise_emfit_layer (which
    substitutes ``walls=()``); this one substitutes BOTH, because s7's control is
    "the xmax layer is simply not built" and not "the layer is flattened" -- the
    walls that remain are REAL absorbing layers.

    thickness_cells, order, axes, cc and audit are forwarded UNTOUCHED: a driver
    that quietly moved a second argument would be measuring its own edit.  The
    request is RECORDED (into *records*, default PML_RECORDS) before the real
    factory is called, so the record survives a build that raises.

    The real factory is resolved LAZILY, at call time, so importing this module
    stays free of emfit; a caller that already holds it (arm_layer does) injects
    it as *real*, and self-test (c) injects a stand-in.
    """
    forced = tuple(walls)
    forced_target = abs(float(target))
    if records is None:
        records = PML_RECORDS

    def factory(grid, thickness_cells=20, order=2, target=1e-4,
                axes=("x", "y"), cc=None, walls=None, audit=None):
        asked = dict(thickness_cells=int(thickness_cells), order=int(order),
                     target=float(target), axes=tuple(axes),
                     walls=None if walls is None else tuple(walls),
                     cc_is_None=cc is None, audit=audit)
        real_pml = real if real is not None else _real_pml()
        layer = real_pml(grid, thickness_cells=asked["thickness_cells"],
                         order=asked["order"], target=forced_target,
                         axes=asked["axes"], cc=cc, audit=audit, walls=forced)
        # What the layer came back with, getattr-guarded: a stand-in in a
        # self-test carries none of it, and nothing below depends on it.
        sigma = getattr(layer, "sigma_max", None)
        record = dict(asked=asked, forced_walls=forced,
                      forced_target=forced_target,
                      realised_walls=tuple(getattr(layer, "walls", ()) or ()),
                      sigma_max=(dict((k, float(v)) for k, v in sigma.items())
                                 if hasattr(sigma, "items") else None))
        records.append(record)
        print("layer  forced walls %r (studies asked %r), target %r (asked %r),"
              " thickness_cells %d, order %d, axes %r"
              % (forced, asked["walls"], forced_target, asked["target"],
                 asked["thickness_cells"], asked["order"], asked["axes"]))
        sys.stdout.flush()
        return layer

    return factory


@contextlib.contextmanager
def arm_layer(arm, target=PML_TARGET, *, studies=None, records=None):
    """Install *arm*'s layer factory on ``studies.PML`` for the duration.

    studies.py:56 binds ``PML`` as a module-global and studies.py:3339 calls that
    name, so the swap is exactly one attribute -- and it is restored in a
    ``finally``, because a solve that raises must not leave the module wearing
    this run's arm (run_s1_pml.py restores the original from a finally, for the
    same reason).  The ORIGINAL callable is handed to the factory as its real
    builder: the layer is the REAL one with one wall tuple taken away, never a
    stand-in and never a flattened layer.

    *studies* defaults to ``emfit.studies``, imported HERE and not at module
    level: that import needs the compiled kernel, and self-test (c) must run
    without it -- which is why the module is a parameter at all (the fake it
    passes in is the whole point of the hook).  Yields the installed factory.
    """
    if studies is None:
        import emfit.studies as studies
    original = studies.PML
    factory = pml_factory(arm_walls(arm), target, real=original,
                          records=records)
    studies.PML = factory
    try:
        yield factory
    finally:
        studies.PML = original


# ---------------------------------------------------------------------------
# the cfgs: prod1's RESOLVED box + s4's pulse + this arm's layer, and the
# guards that hold them to s3
# ---------------------------------------------------------------------------

#: tools/host/pml-validation holds the ONE source of truth for the box:
#: run_s0_pecbox.resolved_box() calls boxstudy._resolve("base"), which is the
#: call prod1's own launcher made.  Nothing is transcribed here when that call
#: works; S0_DIR is only where the module lives.
_HERE = os.path.dirname(os.path.abspath(__file__))
S0_DIR = os.path.join(os.path.dirname(_HERE), "pml-validation")

#: prod1's box as a FROZEN COPY, for the paths that must run WITHOUT the
#: compiled kernel (--selftest, and --arm's setup on a bare python3).
#: Transcribed from boxstudy._resolve("base") -- _GEOM["base"], NX 440,
#: X_FIRST 18 -- and NOT read by the solve: build_cfg() resolves the box by
#: CALLING that function, and check_mesh()/check_dt() hold this copy to
#: NX/NY/NZ/IX_PORT/CELL/DT_FROZEN exactly as they hold the resolved one.
#: Same device, for the same reason, as run_s0_pecbox.PRODUCTION_MESH.
RESOLVED_BOX_FROZEN = dict(
    variant="base",
    cell=CELL, dt=DT_FROZEN, eps_r=1.0,
    n_sub=N_SUB, n_strip=N_STRIP, n_clean=18,
    n_pml=N_PML, n_ref=1, n_line=433, n_air=27, n_top=0,
    nx=NX, ny=NY, nz=NZ, ix_port=IX_PORT,
    x_first=18, x_last=423, n_stations=406,
    stations=STATIONS,      # s6's station cells; capture_payload() reads THIS
    warm=2400, acc=1350,
)

# --- declared diagnostic variants of the frozen box (C9/V1 mode-loss) ---
# These are NOT the frozen configuration and must never be confused with it.
# Each entry is the frozen box with ONE named physical change, declared here
# so a variant run cannot be an ad-hoc box.  check_mesh_variant() accepts a
# box only if it equals one of these dicts exactly, and the ordinary
# check_mesh() gate is untouched, so a variant cannot pass as the frozen run.
#
# The builder's rules (studies.py:3148-3150) tie the counts together, so a
# variant that moves one of them MUST carry the others it implies, or it is
# not a box at all:
#   nx = n_pml + n_ref + n_line      (n_ref = 1)
#   ny = 2*n_pml + n_strip + 2*n_clean
#   ix_port = n_pml + n_ref,  j_centre = n_pml + n_clean + n_strip//2
# The station cells (x_first 18 .. x_last 423, n_stations 406) are HELD in
# all five, so a variant is measured on the same cells as V1.
#   pml12   absorber 6 -> 12 cells on all four faces.  n_pml 12 forces
#           nx 446 and ny 72 (2*12 + 12 + 2*18), ix_port 13, j_centre 36.
#           n_clean 18, n_line 433 and the station cells are held, so it
#           isolates absorber THICKNESS.  nx grows with n_pml, so the xmax
#           absorber's inner face (434) and the far window are unchanged.
#           The feed plane moves with n_pml, so the first station sits 5
#           cells from it instead of 11 -- a near-source offset only.
#   nc30    lateral clearance 18 -> 30 cells: ny 60 -> 84, j_centre 30 ->
#           42, n_pml and nx unchanged.  Isolates how far the ymin/ymax
#           absorbers sit from the strip at constant thickness.
#   nc45    the same knob, 18 -> 45 cells: ny 60 -> 114, j_centre 30 -> 57.
#   nc60    the same knob, 18 -> 60 cells: ny 60 -> 144, j_centre 30 -> 72.
#           nc30/nc45/nc60 are one sweep in clearance alone, so the three
#           together say whether a drift is a trend in the absorber's
#           distance to the strip rather than a one-off at 30.
#   xpad40  n_line 433 -> 473: nx 440 -> 480, so 51 clean cells stand
#           between the last station (cell 423) and the xmax absorber
#           instead of 11.  Isolates how close the far window runs to the
#           termination.
# RESOLVED_BOX_FROZEN carries no j_centre; run_arm refuses to type one, so
# each variant declares its own.
VARIANT_BOXES = {
    "pml12": dict(RESOLVED_BOX_FROZEN, variant="pml12", n_pml=12, nx=446,
                  ny=72, ix_port=13, j_centre=36),
    "nc30": dict(RESOLVED_BOX_FROZEN, variant="nc30", n_clean=30, ny=84,
                 j_centre=42),
    "nc45": dict(RESOLVED_BOX_FROZEN, variant="nc45", n_clean=45, ny=114,
                 j_centre=57),
    "nc60": dict(RESOLVED_BOX_FROZEN, variant="nc60", n_clean=60, ny=144,
                 j_centre=72),
    "xpad40": dict(RESOLVED_BOX_FROZEN, variant="xpad40", n_line=473, nx=480,
                   j_centre=30),
    # C6's MEDIUM rung: cell is DT_FROZEN's cell EXACTLY halved
    # (2.6666666666666667e-04 -> 1.3333333333333333e-04), so the grid is twice
    # as fine on all three axes and every count below is the frozen box's
    # doubled.  Its ``dt`` field is a DECLARATION TO VERIFY, NOT an input:
    # solve_kwargs() strips this driver's "resolved" section, so
    # microstrip_wave() never receives dt -- it re-derives
    # dt = cfl_dt(grid)*dt_scale from the grid's own cell widths
    # (emfit/studies.py:3356-3357) -- and check_variant_dt() holds this
    # declaration to the CFL number that re-derivation must produce.  Unlike
    # the five boxes above, this rung does NOT hold the station cells: they
    # move with the grid to (36, 120, 240, 400), n_stations with them.
    "k12nc60": dict(RESOLVED_BOX_FROZEN, variant="k12nc60", eps_r=1.0, n_top=0,
                    cell=1.3333333333333333e-04, dt=2.542099826041281e-13,
                    n_sub=12, n_pml=12, n_strip=24, n_clean=60, n_ref=2,
                    n_air=54, n_line=866, nx=880, ny=168, nz=66, ix_port=14,
                    k_strip=12, j_centre=84, y_half=0.009600000000000001,
                    x_first=36, x_last=846, n_stations=811,
                    stations=(36, 120, 240, 400)),
}

#: The two cfg sections that are NOT ``microstrip_wave`` kwargs: the layer this
#: arm declares, and the resolved numbers it never sees (nx/ny/nz/ix_port/cell/
#: dt).  Both are stripped before the solve -- see solve_kwargs().
CFG_SECTIONS = ("pml", "resolved")

#: The notes build_cfg() has printed about the box source: five cfgs in one
#: self-test must not print the same NOTE five times.
BOX_SOURCE = []


def _s0():
    """run_s0_pecbox -- resolved_box(), cfg_from_resolved(), expected_shape()."""
    if S0_DIR not in sys.path:
        sys.path.insert(0, S0_DIR)
    import run_s0_pecbox
    return run_s0_pecbox


def _resolve_box(resolved=None, frozen=None, variant=None):
    """(box, source) -- boxstudy's resolved box when it can be called, else the copy.

    resolved_box() needs the compiled kernel (it imports boxstudy, which imports
    emfit.studies), so on a plain python3 the FROZEN copy is used -- and the
    fallback is PRINTED rather than hidden: a guard run against a copy is still
    a guard, but it must not be mistakable for a run against the resolver.

    A ``variant`` names a DECLARED DIAGNOSTIC box (VARIANT_BOXES) and comes
    first: it is never boxstudy's resolved box, and the source string carries
    the name that produced it so a log cannot read like the frozen run's.
    """
    if variant is not None:
        return dict(VARIANT_BOXES[variant]), "declared variant %s" % variant
    if frozen is not None:
        return dict(frozen), "caller-supplied copy"
    if resolved is not None:
        return dict(resolved), "caller-supplied box"
    try:
        return dict(_s0().resolved_box()), "boxstudy._resolve('base')"
    except (ImportError, RuntimeError, OSError) as exc:
        note = ("NOTE   build_cfg: resolved_box() is not callable here (%s: %s)."
                "  The box comes from RESOLVED_BOX_FROZEN -- the same copy"
                " run_s0_pecbox.PRODUCTION_MESH keeps for the same reason --"
                " and check_mesh()/check_dt() hold it to NX/NY/NZ/IX_PORT/CELL/"
                "DT_FROZEN exactly as they would hold the resolved one."
                % (type(exc).__name__, exc))
        if note not in BOX_SOURCE:
            BOX_SOURCE.append(note)
            print(note)
        return dict(RESOLVED_BOX_FROZEN), "frozen copy"


def _frozen_note(name, exc):
    """Say ONCE that a run_s0_pecbox function was replaced by this file's copy."""
    note = ("NOTE   build_cfg: run_s0_pecbox.%s() is not callable here (%s: %s)."
            "  THIS FILE's TRANSCRIBED copy is used -- the module imports"
            " plane_voltage, which imports emfit.ports at module level, so"
            " without the kernel it cannot be imported at all -- and"
            " check_mesh() holds the copy to NX/NY/NZ/IX_PORT/CELL/DT_FROZEN"
            " exactly as it holds the module's."
            % (name, type(exc).__name__, exc))
    if note not in BOX_SOURCE:
        BOX_SOURCE.append(note)
        print(note)


def _cfg_from_box(box):
    """run_s0_pecbox.cfg_from_resolved(box), with a TRANSCRIBED fallback."""
    try:
        return _s0().cfg_from_resolved(box)
    except ImportError as exc:
        _frozen_note("cfg_from_resolved", exc)
    cell = float(box["cell"])
    return dict(
        h=cell * int(box["n_sub"]),            # = T.H, derived not typed
        w=cell * int(box["n_strip"]),
        eps_r=float(box["eps_r"]),
        n_sub=int(box["n_sub"]), n_strip=int(box["n_strip"]),
        n_clean=int(box["n_clean"]), n_pml=int(box["n_pml"]),
        n_ref=int(box["n_ref"]), n_line=int(box["n_line"]),
        n_air=int(box["n_air"]), n_top=int(box["n_top"]),
        x_first=float(box["x_first"]) * cell,
        x_last=float(box["x_last"]) * cell,
        n_stations=int(box["n_stations"]),
        nsteps=int(box["warm"]) + int(box["acc"]),
        n_warm=int(box["warm"]),
        plane_capture=True,
    )


def _expected_shape(cfg):
    """run_s0_pecbox.expected_shape(cfg), with a TRANSCRIBED fallback."""
    try:
        return tuple(_s0().expected_shape(cfg))
    except ImportError as exc:
        _frozen_note("expected_shape", exc)
    return (cfg["n_pml"] + cfg["n_ref"] + cfg["n_line"],
            2 * cfg["n_pml"] + cfg["n_strip"] + 2 * cfg["n_clean"],
            cfg["n_sub"] + cfg["n_air"] + cfg["n_top"])


def build_cfg(arm, resolved=None, *, frozen=None, verbose=False):
    """One arm's cfg: prod1's box + s4's pulse + the layer THIS arm declares.

    Everything physical comes from ``run_s0_pecbox.cfg_from_resolved()``, so the
    mesh has ONE source of truth and this file carries no second copy of it.
    Added to that dict, and nothing else:

      excite "pulse" (studies.py:2759), f_pulse F_PULSE (studies.py:2763 -- s4's
        5.83e9, the MS_F_PULSE_GHZ number and NOT the 5.827786408e9 CW tone),
        nsteps NSTEPS (s5: 3200).  n_warm stays prod1's 2400 here and is forced
        to 0 by studies.py:3362 on the pulse path: the wavelet IS the record, so
        there is no ramp to discard.
      "pml" -- the layer this arm DECLARES (walls, thickness_cells, order,
        target).  NOT a microstrip_wave kwarg: it is what arm_layer() installs
        and what the factory's records are held to.
      "resolved" -- the numbers the box resolved to that microstrip_wave never
        sees (nx, ny, nz, ix_port, cell, dt), so the guards and arm_diff can hold
        this cfg to s3 without re-deriving anything.

    There is deliberately NO "arm" key: the two cfgs must differ in exactly ONE
    place (see arm_diff), and a second spelling of the same fact would make that
    two.  Raises ValueError for an unknown arm -- never a silent default.
    """
    if arm not in ARMS:
        raise ValueError("arm must be one of %r, got %r" % (list(ARMS), arm))
    box, source = _resolve_box(resolved, frozen)
    cfg = _cfg_from_box(box)
    cfg["excite"] = "pulse"
    cfg["f_pulse"] = float(F_PULSE)
    cfg["nsteps"] = int(NSTEPS)
    cfg["pml"] = dict(walls=arm_walls(arm), thickness_cells=N_PML,
                      order=PML_ORDER, target=PML_TARGET)
    cfg["resolved"] = dict(nx=int(box["nx"]), ny=int(box["ny"]),
                           nz=int(box["nz"]), ix_port=int(box["ix_port"]),
                           cell=float(box["cell"]), dt=float(box["dt"]))
    if verbose:
        res = cfg["resolved"]
        print("cfg    %-6s from the %s: %d x %d x %d = %d cells, ix_port %d,"
              " cell %.6e m, dt %.6e s, nsteps %d, n_warm %d (-> 0 on the"
              " pulse path), f_pulse %.4e Hz, layer walls %r"
              % (arm, source, res["nx"], res["ny"], res["nz"],
                 res["nx"] * res["ny"] * res["nz"], res["ix_port"],
                 res["cell"], res["dt"], cfg["nsteps"], cfg["n_warm"],
                 cfg["f_pulse"], cfg["pml"]["walls"]))
    return cfg


def solve_kwargs(cfg):
    """cfg WITHOUT its two driver-only sections: the microstrip_wave kwargs."""
    return dict((k, v) for k, v in cfg.items() if k not in CFG_SECTIONS)


def check_kwargs(cfg, studies=None):
    """Every key of solve_kwargs(cfg) is a REAL ``microstrip_wave`` parameter.

    A key the signature does not accept is a TypeError twenty minutes into a
    solve, so it is worth the millisecond here.  Needs emfit.studies and
    therefore the compiled kernel: it is NOT part of self-test (c), and a caller
    that cannot import it reports the check as UNEXERCISED, never as passed.
    Returns the number of kwargs it checked.
    """
    import inspect
    if studies is None:
        import emfit.studies as studies
    params = inspect.signature(studies.microstrip_wave).parameters
    kwargs = solve_kwargs(cfg)
    unknown = sorted(k for k in kwargs if k not in params)
    if unknown:
        raise ValueError(
            "cfg carries %r, which microstrip_wave() does not accept (its"
            " parameters are %r): a solve would die on a TypeError"
            % (unknown, sorted(params)))
    return len(kwargs)


#: Relative tolerance on dt.  DT_FROZEN is boxstudy's own cfl number and the
#: other way of getting it (0.99*cell/(c0*sqrt(3))) lands on the same float for
#: this box, so this tolerance is rounding, not physics.
DT_RTOL = 1e-12


def check_mesh(cfg):
    """Assert cfg IS the frozen s3 mesh -- named values, never a bare assert.

    TWO statements, both required: the RESOLVED numbers must be s3's, and the
    BUILDER's own rules must give the same shape from the cfg the solve will
    actually be called with (run_s0_pecbox.expected_shape, i.e. studies.py:3148-
    3150: nx = n_pml+n_ref+n_line, ny = 2*n_pml+n_strip+2*n_clean, nz = n_sub+
    n_air+n_top).  A cfg whose counts disagreed with its own resolved block would
    pass one of these and fail the other.  Returns the shape it asserted.
    """
    res = cfg["resolved"]
    got = (res["nx"], res["ny"], res["nz"])
    if got != (NX, NY, NZ):
        raise ValueError(
            "resolved mesh (nx, ny, nz) = %r is not s3's %r: %d x %d x %d = %d"
            " cells, the prereg froze %d cells"
            % (got, (NX, NY, NZ), got[0], got[1], got[2],
               got[0] * got[1] * got[2], NX * NY * NZ))
    shape = _expected_shape(cfg)
    if shape != (NX, NY, NZ):
        raise ValueError(
            "the builder's own rules give %r for this cfg, not s3's %r"
            " [n_pml %r + n_ref %r + n_line %r -> nx; 2*n_pml %r + n_strip %r +"
            " 2*n_clean %r -> ny; n_sub %r + n_air %r + n_top %r -> nz]"
            % (shape, (NX, NY, NZ), cfg["n_pml"], cfg["n_ref"], cfg["n_line"],
               cfg["n_pml"], cfg["n_strip"], cfg["n_clean"], cfg["n_sub"],
               cfg["n_air"], cfg["n_top"]))
    for name, have, want in (("ix_port", res["ix_port"], IX_PORT),
                             ("n_sub", cfg["n_sub"], N_SUB),
                             ("n_pml", cfg["n_pml"], N_PML),
                             ("n_strip", cfg["n_strip"], N_STRIP)):
        if have != want:
            raise ValueError("%s is %r, s3 froze %r -- REPORT it, do not"
                             " re-freeze the constant" % (name, have, want))
    return got


def check_mesh_variant(cfg, box):
    """Assert cfg IS the declared diagnostic variant ``box`` names.

    check_mesh()'s counterpart for --variant, and NOT a relaxation of it: the
    ordinary gate is left byte-identical and a variant run never passes
    through it, so the frozen run keeps exactly the guard it had.  Here the
    standard is the declared box itself -- exact dict equality with
    VARIANT_BOXES[name] first (an ad-hoc box is refused, however plausible
    its numbers), then the builder's own shape rules against that box, then
    the cfg's counts against the same box by name.  dt is check_dt(),
    UNCHANGED, for every box that declares DT_FROZEN -- and check_variant_dt()
    only for a box that declares a different dt, so the frozen path executes
    exactly the code it executed before that branch existed.  Returns the
    shape it asserted.
    """
    name = box.get("variant")
    if not isinstance(name, str) or name not in VARIANT_BOXES:
        raise ValueError(
            "the box's variant is %r, not one of the declared diagnostic"
            " variant boxes %r: a box that is not the frozen configuration"
            " must name a declared diagnostic variant"
            % (name, sorted(VARIANT_BOXES)))
    declared = VARIANT_BOXES[name]
    diff = [k for k in sorted(set(box) | set(declared))
            if box.get(k, _ABSENT) != declared.get(k, _ABSENT)]
    if diff:
        raise ValueError(
            "the box for the declared diagnostic variant %r is not the one"
            " this file declares: %r differ -- in hand %r, declared %r"
            % (name, diff, [box.get(k, "(absent)") for k in diff],
               [declared.get(k, "(absent)") for k in diff]))
    want = (int(box["nx"]), int(box["ny"]), int(box["nz"]))
    shape = _expected_shape(cfg)
    if shape != want:
        raise ValueError(
            "the builder's own rules give %r for this cfg, not the declared"
            " diagnostic variant %r box's (nx, ny, nz) %r [n_pml %r + n_ref %r"
            " + n_line %r -> nx; 2*n_pml %r + n_strip %r + 2*n_clean %r -> ny;"
            " n_sub %r + n_air %r + n_top %r -> nz]"
            % (shape, name, want, cfg["n_pml"], cfg["n_ref"], cfg["n_line"],
               cfg["n_pml"], cfg["n_strip"], cfg["n_clean"], cfg["n_sub"],
               cfg["n_air"], cfg["n_top"]))
    res = cfg["resolved"]
    got = (res["nx"], res["ny"], res["nz"])
    if got != want:
        raise ValueError(
            "cfg resolved (nx, ny, nz) = %r, the declared diagnostic variant"
            " %r box says %r: the cfg the solve runs and the declared"
            " diagnostic variant must be the same box" % (got, name, want))
    for field, have, w in (("n_pml", cfg["n_pml"], box["n_pml"]),
                           ("n_clean", cfg["n_clean"], box["n_clean"]),
                           ("n_sub", cfg["n_sub"], box["n_sub"]),
                           ("n_strip", cfg["n_strip"], box["n_strip"]),
                           ("n_air", cfg["n_air"], box["n_air"]),
                           ("n_top", cfg["n_top"], box["n_top"]),
                           ("n_line", cfg["n_line"], box["n_line"]),
                           ("n_ref", cfg["n_ref"], box["n_ref"]),
                           ("ix_port", res["ix_port"], box["ix_port"])):
        if have != w:
            raise ValueError(
                "%s is %r in the cfg, %r in the declared diagnostic variant"
                " %r box: the cfg the solve runs and the declared diagnostic"
                " variant must agree" % (field, have, w, name))
    for what, have, want in (
            ("nx = n_pml + n_ref + n_line",
             int(box["nx"]),
             int(box["n_pml"]) + int(box["n_ref"]) + int(box["n_line"])),
            ("ny = 2*n_pml + n_strip + 2*n_clean",
             int(box["ny"]),
             2 * int(box["n_pml"]) + int(box["n_strip"])
             + 2 * int(box["n_clean"])),
            ("nz = n_sub + n_air + n_top",
             int(box["nz"]),
             int(box["n_sub"]) + int(box["n_air"]) + int(box["n_top"])),
            ("ix_port = n_pml + n_ref",
             int(box["ix_port"]),
             int(box["n_pml"]) + int(box["n_ref"])),
            ("x_last - x_first + 1 = n_stations",
             int(box["n_stations"]),
             int(box["x_last"]) - int(box["x_first"]) + 1),
            ("j_centre = n_pml + n_clean + n_strip // 2",
             int(box["j_centre"]),
             int(box["n_pml"]) + int(box["n_clean"])
             + int(box["n_strip"]) // 2)):
        if have != want:
            raise ValueError(
                "the declared diagnostic variant %r box is not a box: %s"
                " gives %r, the box carries %r -- its counts and its shape"
                " must describe the same box" % (name, what, want, have))

    # dt: the FROZEN gate unchanged for every box that declares DT_FROZEN
    # (every box but C6's medium rung); only a box declaring a different dt
    # goes to check_variant_dt(), which holds it to the CFL number the solver
    # will derive from that box's own cell and to DT_FROZEN/2.
    if abs(float(box["dt"]) - DT_FROZEN) <= DT_RTOL * abs(DT_FROZEN):
        check_dt(cfg)
    else:
        check_variant_dt(box)
    return shape


def check_dt(cfg, dt_frozen=DT_FROZEN, rtol=DT_RTOL):
    """dt is the resolved CFL number, HELD to DT_FROZEN (s3) -- never recomputed."""
    dt = float(cfg["resolved"]["dt"])
    rel = abs(dt - float(dt_frozen)) / abs(float(dt_frozen))
    if rel > rtol:
        raise ValueError(
            "dt %.17e is not the frozen DT_FROZEN %.17e (rel %.3e > %g): the"
            " cell, the CFL factor or the box has moved since the prereg was"
            " frozen -- REPORT it, never re-freeze the constant"
            % (dt, float(dt_frozen), rel, rtol))
    return dt


def check_variant_dt(box, rtol=DT_RTOL):
    """A variant box's dt -- check_dt()'s counterpart for a box whose CELL moved.

    check_dt() is UNCHANGED and still holds the frozen box: this runs only for
    a declared box whose ``dt`` is not DT_FROZEN (check_mesh_variant() picks
    between the two), so the frozen path keeps exactly the guard it had.  Two
    independent statements, BOTH required:

    (a) the CFL number the SOLVER itself will derive from this box's own
        ``cell``.  The box's ``dt`` is a DECLARATION TO VERIFY, never an input:
        solve_kwargs() strips the "resolved" section, microstrip_wave() never
        receives dt, and it re-derives dt = cfl_dt(grid)*dt_scale from the
        grid's own cell widths (emfit/studies.py:3356-3357).  cfl_dt() is
        safety/(c*sqrt(sum_axis 1/d_axis^2)) (emfit/evolve.py:74-89); on the
        uniform cubic grid this box builds every d_axis is ``cell``, so the
        sum is three equal terms.  Neither emfit module is importable here
        (this file imports no solver at module level), so the expression is
        INLINED identically -- c0 is emfit.materials.C0.
    (b) DT_FROZEN/2 -- the rung this box declares.

    Returns dt.  A failure names which of the two checks failed.
    """
    c0 = 299792458.0                 # emfit.materials.C0, cfl_dt's default ``c``
    dt = float(box["dt"])
    cell = float(box["cell"])
    inv_sq = 3.0 / cell ** 2         # uniform cubic: 1/d^2 summed over x, y, z
    for what, want in (
            ("the CFL number the solver derives from this box's own cell,"
             " 0.99*cell/(c0*sqrt(3))",
             0.99 / (c0 * math.sqrt(inv_sq))),
            ("DT_FROZEN/2", DT_FROZEN / 2.0)):
        want = float(want)
        rel = abs(dt - want) / abs(want)
        if rel > rtol:
            raise ValueError(
                "the declared variant box's dt %.17e is not %s = %.17e"
                " (rel %.3e > %g): the cell, the CFL factor or the box has"
                " moved -- REPORT it, never re-freeze the constant"
                % (dt, what, want, rel, rtol))
    return dt


#: Sentinel for "this cfg has no such key at all" -- distinct from a key whose
#: value is None, which would otherwise read as "removed".
_ABSENT = object()


def _diff(a, b, path, out):
    """(dotted-key, a, b) for every LEAF that differs -- nested dicts recursed,
    a key present on only one side reported against _ABSENT."""
    for key in sorted(set(a) | set(b)):
        left = a.get(key, _ABSENT)
        right = b.get(key, _ABSENT)
        name = path + str(key)
        if isinstance(left, dict) and isinstance(right, dict):
            _diff(left, right, name + ".", out)
        elif left != right:
            out.append((name, left, right))
    return out


def _diff_text(diff):
    """The diff as one printable line -- tuples verbatim, not repr'd."""
    if not diff:
        return "no difference at all: the two arms are the SAME cfg"
    return "; ".join("%s: %r -> %r" % entry for entry in diff)


def arm_diff(cfg_a, cfg_b):
    """Every place two cfgs differ, as (dotted-key, a, b) -- leaves only.

    Sorted by key at every level, so the list is stable and the two arms may be
    diffed in either order (a and b swap, the key does not).
    """
    return _diff(cfg_a, cfg_b, "", [])


def check_arm_diff(cfg_a, cfg_b):
    """The arms must differ in EXACTLY ONE place, and it must be the walls.

    Raises ValueError otherwise: two changes make the runs' difference
    unattributable, and s7's whole claim is that the xmax layer is the one thing
    they do not share.  The resolved mesh, the grid spacing and dt are asserted
    EQUAL field by field as well -- the arms are two runs on ONE mesh, so a
    difference there is not a second knob, it is two different experiments.
    Returns the one-entry diff so the caller can print it.
    """
    diff = arm_diff(cfg_a, cfg_b)
    if len(diff) != 1:
        raise ValueError(
            "the two arms differ in %d place(s), not exactly 1 -- %s"
            % (len(diff), _diff_text(diff)))
    key, left, right = diff[0]
    want = (arm_walls(ARM_PML), arm_walls(ARM_PEC))
    have = (None if left is _ABSENT else tuple(left),
            None if right is _ABSENT else tuple(right))
    if not str(key).endswith("walls") or have != want:
        raise ValueError(
            "the arms' one difference is %s: %r -> %r, not the walls tuple"
            " %r -> %r" % (key, left, right, want[0], want[1]))
    for field in ("nx", "ny", "nz", "ix_port", "cell", "dt"):
        if cfg_a["resolved"][field] != cfg_b["resolved"][field]:
            raise ValueError(
                "the two arms resolved %s differently (%r vs %r): they must be"
                " the same mesh, the same spacing and the same dt"
                % (field, cfg_a["resolved"][field], cfg_b["resolved"][field]))
    return diff


# ---------------------------------------------------------------------------
# selftest (c): the two arms' PLUMBING -- the wall tuples, the swap, the
# one-place diff and the two guards, all WITHOUT emfit and without a step
# ---------------------------------------------------------------------------

def selftest_arms():
    """(c) -- does chunk 3a's plumbing hold s7 without the compiled kernel?

    Six things and nothing else: the wall tuples against studies.py:3330, the
    swap of ``studies.PML`` (installed, ONE record per call, restored on both
    the normal and the raising path), the one-place arm diff with a two-place
    NEGATIVE CONTROL, and the two guards that hold a cfg to s3 (mesh, dt).

    Everything that would need emfit gets a STAND-IN.  ``fake_pml`` is
    signature-identical to ``PML`` and records what it was handed, so these are
    checks of THIS file's forcing and not of a solver's agreement -- which is
    what "plumbing only" means: a check that needed the kernel could not run
    here at all, and would then be an UNEXERCISED that looks like a pass.
    """
    rows = []

    def report(name, ok, detail):
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
        rows.append((name, bool(ok)))

    class FakeLayer(object):
        """What a stand-in PML returns: the arguments it was actually given."""

        def __init__(self, walls, target, thickness_cells, order):
            self.walls = walls
            self.target = target
            self.thickness_cells = thickness_cells
            self.order = order
            #: One entry per wall, shaped like the real layer's dict: the
            #: factory copies it as floats, and nothing here reads the values.
            self.sigma_max = dict((w, 1.0) for w in walls)

    def fake_pml(grid, thickness_cells=20, order=2, target=1e-4,
                 axes=("x", "y"), cc=None, walls=None, audit=None):
        """PML's signature verbatim: a factory that does not match it is a
        TypeError at studies.py:3339, not something anyone would notice."""
        return FakeLayer(walls, target, thickness_cells, order)

    class FakeStudies(object):
        """The ONE attribute arm_layer touches -- and, later, the original.

        staticmethod, because ``studies.PML`` is called as a plain function
        (studies.py:3339): a bare function on the class would be bound, and the
        captured "original" would then be a bound method of the fake.
        """

        PML = staticmethod(fake_pml)

    # (c1) s7's ONE knob: studies.py:3330's tuple, and that tuple minus xmax.
    pml_walls, pec_walls = ARM_WALLS[ARM_PML], ARM_WALLS[ARM_PEC]
    want = ("xmin", "xmax", "ymin", "ymax")     # studies.py:3330 at n_top 0
    report("(c1) ARM_WALLS vs studies.py:3330",
           pml_walls == want
           and "xmax" not in pec_walls
           and [w for w in pml_walls if w in pec_walls] == list(pec_walls)
           and len(pec_walls) == len(pml_walls) - 1,
           "pml %r is studies' tuple; pecref %r drops xmax and moves nothing"
           % (pml_walls, pec_walls))

    # (c2) the swap itself, per arm -- installed, ONE record per call, the
    # forced walls REALISED, and studies.PML restored on the way out.  The call
    # below asks for a bogus walls tuple on purpose: what the caller asks for
    # must be recorded and must LOSE, or "forced" is not forced.
    for arm in ARMS:
        fake, records = FakeStudies(), []
        original = fake.PML
        with arm_layer(arm, records=records, studies=fake) as factory:
            installed = fake.PML is factory
            factory(None, thickness_cells=N_PML, order=PML_ORDER,
                    target=PML_TARGET, walls=("bogus",))
        rec = records[0] if len(records) == 1 else {}
        asked = rec.get("asked", {})
        report("(c2) %s: swap, one record, restore" % arm,
               installed and fake.PML is original and len(records) == 1
               and asked.get("thickness_cells") == N_PML
               and asked.get("order") == PML_ORDER
               and asked.get("walls") == ("bogus",),
               "installed %r, %d record(s), restored %r, asked"
               " thickness_cells %r order %r walls %r"
               % (installed, len(records), fake.PML is original,
                  asked.get("thickness_cells"), asked.get("order"),
                  asked.get("walls")))
        realised = tuple(rec.get("realised_walls") or ())
        report("(c2) %s: forced walls win" % arm,
               tuple(rec.get("forced_walls") or ()) == arm_walls(arm)
               and realised == arm_walls(arm)
               and ("xmax" in realised) == (arm == ARM_PML)
               and rec.get("forced_target") == PML_TARGET
               and sorted(rec.get("sigma_max") or ()) == sorted(realised),
               "forced %r (asked %r), realised %r, forced_target %r,"
               " sigma_max keys %r"
               % (rec.get("forced_walls"), asked.get("walls"), realised,
                  rec.get("forced_target"),
                  sorted(rec.get("sigma_max") or ())))

    # (c3) a solve that RAISES must not leave studies wearing this run's arm:
    # the restore is a finally, and a finally nobody has seen fire is a guess.
    fake = FakeStudies()
    original = fake.PML
    try:
        with arm_layer(ARM_PEC, records=[], studies=fake):
            raise RuntimeError("deliberate: arm_layer's raising path")
    except RuntimeError as exc:
        raised = exc
    else:
        raised = None
    report("(c3) restore on raise",
           raised is not None and fake.PML is original,
           "RuntimeError propagated %r, studies.PML back to the original %r"
           % (raised is not None, fake.PML is original))

    # (c4) the diff: EXACTLY one place, and it is the walls -- plus a two-place
    # negative control, because a checker that accepts everything would pass
    # (c4) vacuously and say nothing about the pair of cfgs.
    cfg_pml, cfg_pec = build_cfg(ARM_PML), build_cfg(ARM_PEC)
    diff = check_arm_diff(cfg_pml, cfg_pec)
    report("(c4) arm diff is the walls, once",
           len(diff) == 1 and diff[0][0].endswith("walls")
           and (tuple(diff[0][1]), tuple(diff[0][2]))
           == (pml_walls, pec_walls),
           "%d place -- %s" % (len(diff), _diff_text(diff)))
    bad = dict(cfg_pec, nsteps=cfg_pec["nsteps"] + 1)
    try:
        check_arm_diff(cfg_pml, bad)
    except ValueError as exc:
        refused = str(exc)
    else:
        refused = ""
    report("(c4) negative control: 2 places refused",
           len(arm_diff(cfg_pml, bad)) == 2 and "2 place" in refused,
           "arm_diff found %d place(s); check_arm_diff %s -- %s"
           % (len(arm_diff(cfg_pml, bad)),
              "refused" if refused else "ACCEPTED THEM",
              _diff_text(arm_diff(cfg_pml, bad))))

    # (c5) dt is HELD to DT_FROZEN, and a 0.1%% drift is REFUSED.  A guard
    # nobody has seen fail is not known to be a guard.
    shifted = dict(cfg_pml)
    shifted["resolved"] = dict(cfg_pml["resolved"], dt=DT_FROZEN * 1.001)
    try:
        check_dt(shifted)
    except ValueError as exc:
        refused_dt = str(exc)
    else:
        refused_dt = ""
    report("(c5) bad dt refused, DT_FROZEN returned",
           "DT_FROZEN" in refused_dt and check_dt(cfg_pml) == DT_FROZEN,
           "dt*1.001 %s; cfg dt %.17e == DT_FROZEN"
           % ("refused" if refused_dt else "ACCEPTED", check_dt(cfg_pml)))

    # (c6) the mesh: the resolved numbers AND the builder's own rules, both
    # refused when the box is one cell too wide.
    wide = build_cfg(ARM_PML, frozen=dict(RESOLVED_BOX_FROZEN, nx=NX + 1))
    try:
        check_mesh(wide)
    except ValueError as exc:
        refused_mesh = str(exc)
    else:
        refused_mesh = ""
    report("(c6) bad mesh refused, shape returned",
           "441" in refused_mesh and check_mesh(cfg_pml) == (NX, NY, NZ),
           "nx %d %s; cfg shape %r"
           % (NX + 1, "refused" if refused_mesh else "ACCEPTED",
              check_mesh(cfg_pml)))

    # (c7) the VARIANT dt gate and the box-driven capture provenance: k12nc60
    # declares a dt that is NOT DT_FROZEN, so check_mesh_variant() must route it
    # to check_variant_dt() -- and capture_payload() must file the BOX's station
    # cells, n_pml and n_strip, not this module's frozen literals.  ONE row, but
    # every property below is its own assertion with its own message, so a
    # failure names the property that broke rather than the group.
    parts = []          # (property, ok, message) -- in the order asserted

    def part(prop, ok, detail):
        parts.append((str(prop), bool(ok), str(detail)))

    vname = "k12nc60"
    vbox = dict(VARIANT_BOXES[vname])          # the declared box, COPIED
    vcfg = build_cfg(ARM_PML, resolved=vbox)   # the call run_arm makes

    # 1. the variant gate ACCEPTS this cfg and returns the variant's own shape.
    try:
        vshape = check_mesh_variant(vcfg, vbox)
    except ValueError as exc:
        vshape, vgate = None, str(exc)
    else:
        vgate = ""
    part("(c7.1) check_mesh_variant(k12nc60) shape",
         vshape == (880, 168, 66),
         "returned %r, the box says (880, 168, 66)%s"
         % (vshape, "" if not vgate else "; gate raised " + vgate))

    # 2. the value the gate VERIFIES is the value the builder PLACED in the cfg.
    vres = vcfg["resolved"]
    part("(c7.2) builder resolved dt == declared dt",
         vres["dt"] == vbox["dt"],
         "resolved dt %.17e, declared %.17e" % (vres["dt"], vbox["dt"]))
    part("(c7.2) builder resolved cell == declared cell",
         vres.get("cell") == vbox["cell"],
         "resolved cell %r, declared %.17e"
         % (vres.get("cell"), vbox["cell"]))

    # 3. check_variant_dt() ACCEPTS the declaration and returns it.
    try:
        vdt = check_variant_dt(vbox)
    except ValueError as exc:
        vdt, verd = None, str(exc)
    else:
        verd = ""
    part("(c7.3) check_variant_dt returns the declared dt",
         vdt == vbox["dt"],
         "returned %r, declared %.17e%s"
         % (vdt, vbox["dt"], "" if not verd else "; raised " + verd))

    # 4. a 0.1% drift is REFUSED, and the refusal names the CFL statement.
    try:
        check_variant_dt(dict(vbox, dt=vbox["dt"] * 1.001))
    except ValueError as exc:
        refused_cfl = str(exc)
    else:
        refused_cfl = ""
    part("(c7.4) dt*1.001 refused, the CFL check named",
         "CFL" in refused_cfl,
         "dt*1.001 %s" % ("refused: " + refused_cfl if refused_cfl
                          else "ACCEPTED -- the CFL statement did not fire"))

    # 5. DT_FROZEN is NOT this box's CFL number, so declaring it is refused.
    try:
        check_variant_dt(dict(vbox, dt=DT_FROZEN))
    except ValueError as exc:
        refused_frozen = str(exc)
    else:
        refused_frozen = ""
    part("(c7.5) DT_FROZEN refused as k12nc60's dt",
         bool(refused_frozen),
         "dt=DT_FROZEN %s"
         % ("refused: " + refused_frozen if refused_frozen
            else "ACCEPTED -- the frozen step is not this cell's CFL number"))

    # 6. the ROUTING predicate itself.  (c5) already holds check_dt() to
    # DT_FROZEN and refuses a 0.1% drift of the frozen cfg, so what is asserted
    # here is the BRANCH: every other declared box stays on check_dt, k12nc60
    # alone leaves it.
    stays_frozen = [k for k in sorted(VARIANT_BOXES) if k != vname
                    and not (abs(float(VARIANT_BOXES[k]["dt"]) - DT_FROZEN)
                             <= DT_RTOL * abs(DT_FROZEN))]
    part("(c7.6) routing: the other boxes keep check_dt",
         not stays_frozen,
         "%d box(es) with a dt that is not DT_FROZEN: %r"
         % (len(stays_frozen), stays_frozen))
    part("(c7.6) routing: k12nc60 leaves check_dt",
         not (abs(float(vbox["dt"]) - DT_FROZEN)
              <= DT_RTOL * abs(DT_FROZEN)),
         "|dt - DT_FROZEN| %.3e vs the tolerance %.3e"
         % (abs(float(vbox["dt"]) - DT_FROZEN),
            DT_RTOL * abs(DT_FROZEN)))

    # 7. the capture's PROVENANCE: the box's cells, n_pml and n_strip -- and
    # s3's literals only when there is no box at all (the synthetic cfgs of
    # (d)/(e)).  A fresh (2, 4) record: this is about the numbers beside it.
    vrec = np.zeros((2, 4), dtype=float)
    boxed = capture_payload(ARM_PML, vrec, vcfg, F_PULSE, box=vbox)
    bare = capture_payload(ARM_PML, vrec, vcfg, F_PULSE, box=None)
    part("(c7.7) boxed capture files the box's provenance",
         tuple(int(c) for c in boxed["cells"]) == (36, 120, 240, 400)
         and int(boxed["n_pml"]) == 12 and int(boxed["n_strip"]) == 24,
         "cells %r, n_pml %r, n_strip %r (want (36, 120, 240, 400), 12, 24)"
         % (tuple(int(c) for c in boxed["cells"]), int(boxed["n_pml"]),
            int(boxed["n_strip"])))
    part("(c7.7) box=None files s3's literals",
         tuple(int(c) for c in bare["cells"]) == tuple(STATIONS)
         and int(bare["n_pml"]) == N_PML and int(bare["n_strip"]) == N_STRIP,
         "cells %r, n_pml %r, n_strip %r (want %r, %r, %r)"
         % (tuple(int(c) for c in bare["cells"]), int(bare["n_pml"]),
            int(bare["n_strip"]), tuple(STATIONS), N_PML, N_STRIP))

    broken = [p for p in parts if not p[1]]
    report("(c7) variant dt gate, box provenance",
           not broken,
           "%d of %d properties held%s"
           % (len(parts) - len(broken), len(parts),
              "" if not broken else "; BROKEN " + "; ".join(
                  "%s -> %s" % (p[0], p[2]) for p in broken)))

    failed = sum(1 for _n, ok in rows if not ok)
    print("selftest (c): %d check(s), %d failed" % (len(rows), failed))
    return rows


# ---------------------------------------------------------------------------
# --arm: the SETUP of both arms, and NOTHING else -- no grid, no layer, no
# step, no file.  Chunk 3b puts the solve where the last exit code is.
# ---------------------------------------------------------------------------

def press_setup(args):
    """--arm's chunk 3a body: build both cfgs, hold them to s3, print the plan.

    Both cfgs are built even for ``--arm pecref``: s7's claim is an assertion
    about the PAIR (one place apart), so a single-arm build could not make it.
    No grid is allocated, no layer is BUILT, no step is taken and no file is
    written -- and the return code is 3, so "setup verified" can never be read
    as "solved".
    """
    arms = list(ARMS) if args.arm == "all" else [args.arm]
    print("=" * 78)
    print("SETUP  arm(s) %s -- chunk 3a: cfgs, guards and the arm diff."
          "  No grid, no layer, no step." % ", ".join(arms))

    cfgs = {}
    for arm in ARMS:
        cfgs[arm] = cfg = build_cfg(arm, verbose=True)
        check_mesh(cfg)
        check_dt(cfg)

    cfg0, res = cfgs[ARM_PML], cfgs[ARM_PML]["resolved"]
    diff = check_arm_diff(cfgs[ARM_PML], cfgs[ARM_PEC])
    print("  diff   %d place -- %s" % (len(diff), _diff_text(diff)))
    print("  guards ok: mesh %d x %d x %d == NX/NY/NZ (%d cells), ix_port %d,"
          " cell %.6e m, dt == DT_FROZEN (rel %.1e <= %g)"
          % (res["nx"], res["ny"], res["nz"], res["nx"] * res["ny"] * res["nz"],
             res["ix_port"], res["cell"],
             abs(res["dt"] - DT_FROZEN) / DT_FROZEN, DT_RTOL))

    # The kwarg signature and the studies.PML hook both need the compiled
    # kernel.  If it is here, EXERCISE them; if it is not, say so and do not let
    # an unrun check read as a passed one.
    try:
        n_kw = check_kwargs(cfg0)
        import emfit.studies as studies
        print("  kwargs %d/%d accepted by microstrip_wave(); studies.PML is %r"
              " and arm_layer() swaps exactly that attribute"
              % (n_kw, len(solve_kwargs(cfg0)), studies.PML))
    except (ImportError, RuntimeError) as exc:
        print("  NOTE   emfit is not importable here (%s: %s) -> the kwarg"
              " signature check and the studies.PML hook are UNEXERCISED (used"
              " by the solve, deferred to the host): this run verified the box,"
              " dt, the two wall tuples and the diff, and nothing else."
              % (type(exc).__name__, exc))

    if args.nsteps != NSTEPS or args.f_pulse != F_PULSE:
        print("  NOTE   --nsteps %d / --f-pulse %.6e are NOT the frozen %d /"
              " %.6e: chunk 3b honours them, but such a run is not the"
              " prereg's run, and the guards above hold the MESH and dt, not"
              " the record."
              % (args.nsteps, args.f_pulse, NSTEPS, F_PULSE))

    print("  plan   artefacts -> %s (tag %s, %s); stations %s; %d steps at"
          " f_pulse %.4e Hz; the solve runs %s"
          % (args.out, args.tag or "(auto)", "smoke" if args.smoke else "full",
             tuple(STATIONS), args.nsteps, args.f_pulse, ", ".join(arms)))
    print("setup verified -- no solve; --arm <pml|pecref> or --all runs it")
    return 3


# ---------------------------------------------------------------------------
# chunk 3b: the SOLVE -- the RAW per-step station recorder, one arm's run and
# s14's capture npz.  Nothing here is imported at module level: emfit is opened
# INSIDE run_arm, and (d) runs on stand-ins exactly as (c) does.
# ---------------------------------------------------------------------------

#: Steps a --smoke run takes.  What it proves is the WIRING -- the hook fires
#: every step and the npz has a real shape -- and 200 steps is far too short to
#: be s5's record, which is why a smoke capture is NAMED as one (capture_path).
SMOKE_NSTEPS = 200

#: One operator meter line every this many steps: s5's 3200 is 16 lines.
PROGRESS_EVERY = 200

#: A frame whose summed column voltage passes this has blown up.  prod1's own
#: amplitudes are O(1e-2) V, so this is not a tolerance on the physics -- it is
#: the line between a record and a NaN, and a diverged run REFUSES to be saved.
DIVERGENCE_MAX = 1.0e6


def capture_column_names(js):
    """The 11 column names of the C9/V1 capture, in studies.py:4068-4085 order."""
    js = np.asarray(js, dtype=int)
    return (["V_stn_%d" % int(ix) for ix in js]
            + ["V_port", "I_gnd_full", "I_gnd_trunc"]
            + ["I_stn_%d" % int(ix) for ix in js])


class RawRecorder(object):
    """V(t) at the s6 stations, RAW, inside the hook studies calls every step.

    ``frame_callback(stepper)`` runs immediately after every Yee step
    (studies.py:2813-2817, called at studies.py:4049-4050), so these frames are
    the solver's OWN: a recorder, not a second pass over the run.

    The arithmetic is studies.py:4140-4156 transcribed -- the plane slice
    ``stepper.e[cc.off_ez:cc.off_ez + cc.n_ez].reshape(cc.nxn, cc.nyn, cc.nz)``
    and the ground->strip column ``y = j_centre`` summed over ``z < n_sub``,
    which is what ``plane_voltage.plane_voltage()`` integrates out of that dump.
    The ONE deliberate difference from run_s1_pml.StationCapture: the phasor
    ``exp(-2j*pi*f0*n*dt)`` is NOT applied.  s6's separation is in TIME, so the
    trace is kept UNDEMODULATED -- folding a tone in here is irreversible, and a
    raw series can be re-read at any tone later.

    The row is ``stepper.n - 1`` (studies counts steps from 1, the record from
    0), and that is CHECKED, not assumed: one step of slip sits inside s8's
    +/-280 arrival window -- invisible, and wrong -- so a frame outside the
    record raises instead of wrapping into row 0.
    """

    def __init__(self, *, js, nsteps, n_sub, j_centre, every=PROGRESS_EVERY,
                 divergence_max=DIVERGENCE_MAX, capture=False, ix_port=None,
                 k_strip=None, y_half=None):
        import time
        self.js = np.asarray(js, dtype=int)
        if self.js.ndim != 1 or self.js.size == 0:
            raise ValueError("js must be a non-empty 1-d list of station x"
                             " cells, got %r" % (js,))
        self.nsteps, self.n_sub = int(nsteps), int(n_sub)
        self.j_centre = int(j_centre)
        self.every = max(1, int(every))
        self.divergence_max = float(divergence_max)
        self.rec = np.zeros((self.nsteps, self.js.size), dtype=float)
        self.capture = bool(capture)
        self.ix_port, self.k_strip = ix_port, k_strip
        self.y_half = None if y_half is None else float(y_half)
        self.cap, self.cap_names = None, ()
        self._cols, self._port_col, self._named = None, None, False
        if self.capture:
            missing = [nm for nm, v in (("ix_port", ix_port),
                                       ("k_strip", k_strip),
                                       ("y_half", y_half)) if v is None]
            if missing:
                raise ValueError(
                    "capture=True needs %s: the study's own columns are"
                    " defined by them (studies.py:3129-3165), so a capture"
                    " without them would measure a different plane"
                    % (", ".join(missing),))
            self.ix_port, self.k_strip = int(ix_port), int(k_strip)
            self.cap_names = capture_column_names(self.js)
            self.cap = np.zeros((self.nsteps, 2 * self.js.size + 3), dtype=float)
        self.frames, self.peak = 0, 0.0
        self._clock, self._t0 = time.time, None

    def __call__(self, stepper):
        cc = stepper.cc
        n = int(stepper.n) - 1
        if not 0 <= n < self.nsteps:
            raise IndexError(
                "frame for stepper.n %d -> row %d, but the record holds %d rows"
                " (0..%d): the hook is 1-based and the record is not, so a"
                " recorder that wrapped here would overwrite row 0"
                % (int(stepper.n), n, self.nsteps, self.nsteps - 1))
        pl_ez = stepper.e[cc.off_ez:cc.off_ez + cc.n_ez].reshape(
            cc.nxn, cc.nyn, cc.nz)
        v = pl_ez[self.js, self.j_centre, :self.n_sub].sum(axis=1)
        peak = float(np.max(np.abs(v))) if v.size else 0.0
        if not np.all(np.isfinite(v)) or peak > self.divergence_max:
            raise RuntimeError(
                "step %d summed to |V| %.6e over the station columns (all"
                " finite: %s): the run has diverged, so it is NOT recorded as"
                " data" % (n + 1, peak, bool(np.all(np.isfinite(v)))))
        self.rec[n] = v
        if self.capture:
            self._capture(stepper, cc, n)
        self.frames += 1
        self.peak = max(self.peak, peak)
        if (n + 1) % self.every == 0:
            self._meter(n + 1, float(getattr(stepper, "time",
                                            (n + 1) * float(stepper.dt))))

    def _capture(self, stepper, cc, n):
        """Row *n* of the 11-column C9/V1 capture -- studies.py:4068-4085.

        The column objects need ``cc``, and ``cc`` exists only once the solve has
        started, so they are built on the FIRST frame FROM THE SOLVER'S OWN
        CellComplex -- never from a second one, which could disagree with it
        silently.  Nothing is negated and no phasor is applied: sign and
        convention belong to the analysis (PREREG_V1_CAPTURE.md section 4).
        """
        import emfit.ports as ports
        if self._cols is None:
            self._cols = [ports.column_path(cc, int(ix), self.j_centre, 0,
                                            self.k_strip) for ix in self.js]
            self._port_col = ports.column_path(cc, self.ix_port, self.j_centre,
                                              0, self.k_strip)
        e, h = stepper.e, stepper.h
        k = self.js.size
        row = np.empty(2 * k + 3, dtype=float)
        for i, col in enumerate(self._cols):
            row[i] = ports.edge_path_voltage(e, col)
        row[k] = ports.edge_path_voltage(e, self._port_col)
        row[k + 1] = ports.plate_current(h, cc, self.ix_port, 0)
        row[k + 2] = ports.plate_current(h, cc, self.ix_port, 0,
                                         y_extent=self.y_half)
        for i, ix in enumerate(self.js):
            row[k + 3 + i] = 0.5 * (
                ports.plate_current(h, cc, int(ix) - 1, 0,
                                    y_extent=self.y_half)
                + ports.plate_current(h, cc, int(ix), 0,
                                      y_extent=self.y_half))
        if not np.all(np.isfinite(row)):
            raise RuntimeError(
                "step %d: the C9 capture row is not finite, so the run is NOT"
                " recorded as data" % (n + 1))
        self.cap[n] = row
        if not self._named:
            self._named = True
            print("CAPTURE %r -- %d columns x %d steps, %.1f MB"
                  % (tuple(self.cap_names), row.size, self.nsteps,
                     self.cap.nbytes / 1e6))
            sys.stdout.flush()

    def _meter(self, done, t_s):
        """The operator's line, every ``every`` steps -- progress, nothing else."""
        if self._t0 is None:
            self._t0 = self._clock()
        print("  step %5d/%d  t %.6e s  |V| peak %.6e  [%.0f s elapsed]"
              % (done, self.nsteps, t_s, self.peak, self._clock() - self._t0))
        sys.stdout.flush()


# ---------------------------------------------------------------------------
# studies' ONE post-solve refusal: the station-impedance fit it forms AFTER the
# last step, which its own record can refuse (sigma_beta > beta).  That costs
# the DIAGNOSTIC, not the trace, so the capture is still written.
# ---------------------------------------------------------------------------

#: studies.py:4560's own words, and the ONLY ValueError this driver tolerates: a
#: refusal carrying this mark, on a run whose hook saw every step, means all the
#: steps are there and only the station fit is missing.  Matched as a SUBSTRING
#: because the message goes on to quote the fit's own complaint.
STUDY_REFUSAL_MARK = "no station-impedance fit was formed"


def call_study(fn, recorder, nsteps):
    """Run *fn* -- ONE arm's solve -- and tolerate exactly ONE refusal from it.

    emfit.studies builds its station-impedance diagnostic AFTER the last step,
    and that fit can refuse the record it was just handed.  A refusal there
    costs the DIAGNOSTIC, never a step: ``recorder`` already holds the whole
    trace.  So it is tolerated -- but only when BOTH conditions hold, checked
    independently, because either one alone would be a lie:

      * ``recorder.frames == nsteps``: the per-step hook saw every step, so what
        is in hand IS the run and not a truncated one;
      * the ValueError carries ``STUDY_REFUSAL_MARK``: it is THAT refusal, not
        some other ValueError out of the same call.

    Everything else propagates untouched -- a ValueError with a different
    message, and any non-ValueError at all.  Returns the tolerated exception, or
    None when the call ran through.
    """
    try:
        fn()
    except ValueError as exc:
        if recorder.frames != nsteps:
            raise
        if STUDY_REFUSAL_MARK not in str(exc):
            raise
        return exc
    return None


def capture_path(arm, args):
    """s14's artefact: <out>/<capture_name(arm)> -- ONE spelling, defined once;
    a smoke one SAYS so in its name."""
    if arm not in ARM_WALLS:
        raise ValueError("arm must be one of %r, got %r"
                         % (sorted(ARM_WALLS), arm))
    return os.path.join(args.out, capture_name(arm, bool(args.smoke)))


def capture_payload(arm, rec, cfg, f_pulse, box=None):
    """The capture npz's arrays -- ONE definition, shared by the solve and (d).

    ``rec`` is the WHOLE raw record and nothing is derived from it here: chunk 4
    reads |Gamma| out of this file, so it carries the trace plus the numbers
    needed to place it -- never a result.

    The PROVENANCE keys -- the station cells, n_pml and n_strip -- come from the
    BOX the cfg was built from, never from this module's frozen literals: a
    declared variant whose absorber, strip or station cells differ from s3's
    would otherwise be filed under the FROZEN box's numbers, which is false
    provenance for a file chunk 4 reads.  ``box`` is optional only for the
    synthetic cfgs of self-tests (d) and (e), which carry no box at all; with no
    box, s3's literals ARE the answer.
    """
    res = cfg["resolved"]
    acc = box or {}
    return dict(
        rec=np.asarray(rec, dtype=float),
        cells=np.asarray(acc.get("stations") or STATIONS, dtype=int),
        dt=float(res["dt"]),
        f_pulse=float(f_pulse),
        arm=np.array(arm),
        walls=np.array(arm_walls(arm)),
        nsteps=np.int64(np.asarray(rec).shape[0]),
        n_pml=np.int64(int(acc.get("n_pml", N_PML))),
        n_strip=np.int64(int(acc.get("n_strip", N_STRIP))),
        nx=np.int64(res["nx"]), ny=np.int64(res["ny"]), nz=np.int64(res["nz"]),
    )


def capture_band(study):
    """(band_lo, band_hi, n_bins, source) from the study's OWN geometry dict.

    Never hardcoded here: studies.py:4819-4838 carries the grid it used.  The
    fallback is NaN, not the module default -- a reader must see that the return
    value is gone rather than a plausible constant (only a tolerated station-fit
    refusal loses it).
    """
    geo = getattr(study, "geometry", None) or {}
    try:
        return (float(geo["band_lo"]), float(geo["band_hi"]),
                int(geo["n_bins"]), "study.geometry")
    except (KeyError, TypeError, ValueError):
        return (float("nan"), float("nan"), -1, "UNAVAILABLE: no study return")


def geometry_agrees(study, ix_port, k_strip, y_half, j_centre):
    """(ok, rows) -- the pre-solve derivations vs what the study RETURNED.

    The capture needs y_half/ix_port/k_strip/j_centre per step, i.e. BEFORE the
    solve; the study reports them only AFTER it.  A disagreement means `cap` is
    referred to a different plane or extent than the study's own estimators
    (studies.py:4819-4822), which makes it void -- so it is checked and stored.
    """
    geo = getattr(study, "geometry", None) or {}
    rows = []
    for nm, mine, key in (("ix_port", ix_port, "ix_port"),
                          ("k_strip", k_strip, "k_strip"),
                          ("j_centre", j_centre, "j_centre"),
                          ("y_half", y_half, "y_extent")):
        theirs = geo.get(key)
        ok = (theirs is not None and mine is not None
              and math.isclose(float(mine), float(theirs), rel_tol=1e-12,
                               abs_tol=0.0))
        rows.append((nm, None if mine is None else float(mine),
                     None if theirs is None else float(theirs), bool(ok)))
    return all(r[3] for r in rows), rows


def capture_signal_payload(recorder, study, band, agree):
    """The C9/V1 extra keys -- the raw capture AND the study's own estimators.

    Nothing is derived from `cap` here: no DFT, no impedance, no sign.  The
    study's single-bin values ride alongside so a later reader can hold an
    offline DFT of `cap` to them (PREREG_V1_CAPTURE.md s5); if the two disagree,
    the capture is not measuring what the study measures.  A fit that failed
    degrades to a BLANK object (studies.py:4422-4432), hence the explicit
    `study_station_fit_formed` flag and NaN rather than an absent key.
    """
    def _f(v):
        """The study's own scalar, AS THE STUDY LEFT IT.

        Coercing through float() is what cost the first full run its data:
        `study_v_port` is a complex phasor, so float() raised TypeError after
        the 3200-step solve and before np.savez.  A 0-d value is unwrapped to a
        numpy scalar so a real stays np.float64 exactly as before, and a
        complex survives as np.complex128 instead of being silently halved.
        """
        if v is None:
            return np.float64(float("nan"))
        a = np.asarray(v)
        return a[()] if a.ndim == 0 else a

    def _arr(v):
        """A per-station vector, complex preserved (PREREG s5's DFT check)."""
        if v is None:
            return np.full(1, np.nan)
        a = np.asarray(v)
        if np.iscomplexobj(a):
            return np.asarray(a, dtype=complex)
        return np.asarray(a, dtype=float)

    geo = getattr(study, "geometry", None) or {}
    fit = getattr(study, "station_fit", None)
    formed = bool(study is not None
                  and getattr(study, "station_fit_ok", False)
                  and fit is not None)
    return dict(
        cap=np.asarray(recorder.cap, dtype=float),
        cap_names=np.array([str(nm) for nm in recorder.cap_names]),
        n_open=np.int64(int(geo.get("n_warm", 0)) + int(geo.get("n_guard", 0))),
        n_stations=np.int64(int(recorder.js.size)),
        station_cells=np.asarray(recorder.js, dtype=int),
        ix_port=np.int64(int(recorder.ix_port)),
        j_centre=np.int64(int(recorder.j_centre)),
        k_strip=np.int64(int(recorder.k_strip)),
        y_half=np.float64(float(recorder.y_half)),
        band_lo=np.float64(band[0]), band_hi=np.float64(band[1]),
        n_bins=np.int64(band[2]),
        capture_geometry_agree=np.bool_(bool(agree)),
        study_f0=_f(geo.get("f")),
        study_beta=_f(getattr(study, "beta", None)),
        study_eps_eff=_f(getattr(study, "eps_eff", None)),
        study_v_stations=_arr(getattr(study, "v_stations", None)),
        study_i_stations=_arr(getattr(study, "i_stations", None)),
        study_v_port=_arr(getattr(study, "v_port", None)),
        study_i_ground_truncated=_arr(getattr(study, "i_ground_truncated", None)),
        study_z0=_f(getattr(study, "z0", None)),
        study_station_fit_z0=_f(getattr(fit, "z0", None) if formed else None),
        study_station_fit_sigma=_f(getattr(fit, "z0_sigma_total", None)
                                   if formed else None),
        study_station_fit_formed=np.bool_(formed),
    )


def run_arm(arm, args):
    """ONE arm's real solve, then s14's capture npz.  Returns a process status.

    In order: name the artefact and refuse an existing one unless --force; build
    the cfg and hold it to s3; resolve the box's ``j_centre`` (it exists only in
    boxstudy's resolved box -- the FROZEN copy has no such key, and this run
    must not invent the column its voltage is read in); install the arm's layer
    on ``studies.PML`` for the duration; ride ``frame_callback``.  ONE callback
    means the record IS the run rather than a second pass over it.

    0 solved or skipped, 2 REFUSED before a single step was taken.  Nothing is
    analysed here: |Gamma| is chunk 4's, out of a file this writes.
    """
    import time

    path = capture_path(arm, args)
    nsteps = int(SMOKE_NSTEPS if args.smoke else args.nsteps)
    if os.path.exists(path) and not args.force:
        print("SKIP   %s exists -- --force overwrites it.  Nothing was run and"
              " nothing was written." % path)
        return 0

    box, source = _resolve_box(variant=args.variant)
    if "j_centre" not in box:
        print("run_pulse.py: the %s carries no j_centre, so the station columns"
              " the voltage is summed in are not known -- it is only in"
              " boxstudy's resolved box, and this driver will not type it."
              "  Nothing was run." % source, file=sys.stderr)
        return 2
    j_centre = int(box["j_centre"])
    variant = args.variant
    # A variant declares its own j_centre (the frozen copy has none to type),
    # so the column the voltage is read in is HELD to the box's own counts --
    # refused with both numbers rather than guessed.
    if variant is not None:
        want_col = (int(box["n_pml"]) + int(box["n_clean"])
                    + int(box["n_strip"]) // 2)
        if j_centre != want_col:
            print("run_pulse.py: the declared diagnostic variant %s declares"
                  " j_centre %d, but n_pml %d + n_clean %d + n_strip//2 %d"
                  " = %d is the column its voltage is read in -- the box and"
                  " the cfg disagree.  Nothing was run."
                  % (variant, j_centre, int(box["n_pml"]),
                     int(box["n_clean"]), int(box["n_strip"]) // 2, want_col),
                  file=sys.stderr)
            return 2
    cfg = build_cfg(arm, resolved=box, verbose=True)
    # ONE gate each: a variant run goes ONLY through check_mesh_variant (which
    # calls check_dt itself), a frozen run ONLY through check_mesh + check_dt.
    if variant is not None:
        check_mesh_variant(cfg, box)
        print("VARIANT %s -- a declared diagnostic box, NOT the frozen"
              " configuration:" % variant)
        for _k in sorted(set(box) | set(RESOLVED_BOX_FROZEN)):
            _old = RESOLVED_BOX_FROZEN.get(_k, _ABSENT)
            _new = box.get(_k, _ABSENT)
            if _new == _old:
                continue
            if _old is _ABSENT:
                print("  %-12s (absent in frozen) -> %r" % (_k, _new))
            else:
                print("  %-12s %r -> %r" % (_k, _old, _new))
        print("  the frozen configuration is unchanged.")
    else:
        check_mesh(cfg)
        check_dt(cfg)
    cfg["nsteps"] = int(nsteps)
    cfg["f_pulse"] = float(args.f_pulse)

    # The capture's own plane, derived BEFORE the solve because the recorder
    # needs it per step: studies.py:3129 and 3165's own expressions, from the
    # same box, with n_clean_lo/n_clean_hi defaulting to n_clean (3122-3123).
    # It is CHECKED against result.geometry["y_extent"] after the solve, so a
    # wrong derivation is a loud failure rather than a quiet misplacement.
    _h = (float(box["h"]) if "h" in box
          else float(box["n_sub"]) * float(box["cell"]))
    _cell = _h / int(box["n_sub"])
    y_half = (0.5 * (int(box["n_strip"])
                     + int(box.get("n_clean_lo", box.get("n_clean", 18)))
                     + int(box.get("n_clean_hi", box.get("n_clean", 18))))
              * _cell)
    cap = bool(args.capture_signals)

    # BEFORE emfit is imported: the thread pools read these once, at load.
    for var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[var] = str(int(args.threads))
    try:
        import emfit.studies as studies
    except (ImportError, RuntimeError, OSError) as exc:
        print("run_pulse.py: emfit.studies is not importable here (%s: %s) --"
              " the solve needs the compiled kernel.  Nothing was run and no"
              " file was written." % (type(exc).__name__, exc), file=sys.stderr)
        return 2

    recorder = RawRecorder(js=(box.get("stations") if box else None) or STATIONS,
                           nsteps=nsteps, n_sub=int(cfg["n_sub"]),
                           j_centre=j_centre, capture=cap,
                           ix_port=int(cfg["resolved"]["ix_port"]) if cap else None,
                           k_strip=int(cfg["n_sub"]) if cap else None,
                           y_half=y_half if cap else None)  # js = per-variant sample cells; extraction formula untouched
    kwargs = solve_kwargs(cfg)
    kwargs["frame_callback"] = recorder
    res = cfg["resolved"]
    print("=" * 78)
    print("RUN    arm %s -- %d x %d x %d = %d cells, %d steps, f_pulse %.6e Hz,"
          " ix_port %d, j_centre %d, walls %r, %d thread(s), layer target %g at"
          " order %d"
          % (arm, res["nx"], res["ny"], res["nz"],
             res["nx"] * res["ny"] * res["nz"], nsteps, args.f_pulse,
             res["ix_port"], j_centre, arm_walls(arm), int(args.threads),
             PML_TARGET, PML_ORDER))
    if args.smoke:
        print("NOTE   --smoke: %d steps of WIRING, not s5's %d -- the npz is"
              " named _smoke for that reason." % (nsteps, NSTEPS))
    if nsteps != NSTEPS or float(args.f_pulse) != F_PULSE:
        print("NOTE   %d steps at %.6e Hz is NOT the frozen %d / %.6e: this"
              " record is not the prereg's run."
              % (nsteps, args.f_pulse, NSTEPS, F_PULSE))
    sys.stdout.flush()
    if cap:
        print("CAPTURE --capture-signals: the 11 raw study quantities are ALSO"
              " recorded per step (C9/V1, tools/host/c9/PREREG_V1_CAPTURE.md);"
              " ix_port %d, k_strip %d, y_half %.17g m"
              % (int(cfg["resolved"]["ix_port"]), int(cfg["n_sub"]), y_half))

    records, started, study_out = [], time.time(), []
    with arm_layer(arm, studies=studies, records=records):
        refusal = call_study(
            lambda: study_out.append(studies.microstrip_wave(**kwargs)),
            recorder, nsteps)
    elapsed = time.time() - started
    # A tolerated refusal raises AFTER the last step, so nothing was returned
    # and study is None: the trace is complete, the study's numbers are absent.
    study = study_out[0] if study_out else None

    # What studies ACTUALLY built, not what this driver remembers asking for,
    # and the hook's own count: both are checked BEFORE the file is written, so
    # a run that is not the arm it is filed as cannot become data.
    forced = tuple(records[-1]["forced_walls"]) if records else ()
    if forced != tuple(arm_walls(arm)):
        raise RuntimeError(
            "the layer studies built carried walls %r, not this arm's %r -- the"
            " run is not the arm it would be filed as, so it is NOT saved"
            % (forced, arm_walls(arm)))
    if recorder.frames != nsteps:
        raise RuntimeError(
            "the recorder saw %d frames of %d steps: the per-step hook did not"
            " run every step, so the trace is not the run and it is NOT saved"
            % (recorder.frames, nsteps))

    # The capture was derived BEFORE the solve, so it is held to what the study
    # actually built: a disagreement means `cap` is referred to a different plane
    # or extent than the study's own estimators, which makes it VOID -- said
    # loudly, once, and recorded in the file.
    agree = False
    if cap:
        agree, g_rows = geometry_agrees(
            study, int(cfg["resolved"]["ix_port"]), int(cfg["n_sub"]), y_half,
            j_centre)
        for nm, mine, theirs, ok in g_rows:
            print("GEOM   %-9s capture %-24.17g study %-24s %s"
                  % (nm, float("nan") if mine is None else mine,
                     "MISSING (no study return)" if theirs is None
                     else "%.17g" % theirs, "ok" if ok else "MISMATCH"))
        if not agree:
            print("!" * 78)
            print("! CAPTURE_INVALID: capture_geometry_agree is False -- the"
                  " captured columns are\n! NOT referred to the plane/extent"
                  " the study's own estimators use.  The file IS\n! written,"
                  " because the raw record is still the run, but `cap` must not"
                  " be\n! analysed as the study's quantities.")
            print("!" * 78)
        sys.stdout.flush()

    # A refusal is NOT silent: the capture is complete, so it is written, and
    # this says in one breath what is in it and what is not.
    if refusal is not None:
        print("NOTE   studies refused its station-impedance diagnostic on this"
              " arm:\n"
              "       %s: %s\n"
              "       the %d-step trace is COMPLETE (%d frames seen, |V| peak"
              " %.6e), so the\n"
              "       capture IS written -- what is MISSING is the station fit,"
              " not a step of\n"
              "       the run.  Anything that needs that fit is refused, not"
              " guessed."
              % (type(refusal).__name__, refusal, nsteps, recorder.frames,
                 recorder.peak))
        sys.stdout.flush()

    payload = capture_payload(arm, recorder.rec, cfg, args.f_pulse, box=box)
    band = (float("nan"), float("nan"), -1, "not captured")
    if cap:
        band = capture_band(study)
        payload.update(capture_signal_payload(recorder, study, band, agree))
    # VARIANT branch ONLY: a frozen run's key set stays exactly what it is.
    if variant is not None:
        payload["variant_box"] = json.dumps(box, sort_keys=True)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    np.savez(path, **payload)
    print("saved  %s  rec %r, |V| peak %.6e, %d frames, %.1f s"
          % (path, recorder.rec.shape, recorder.peak, recorder.frames, elapsed))
    print("       cells %r x, dt %.17e s, walls %r -- the WHOLE raw trace, no"
          " |Gamma| (chunk 4 reads it)" % (STATIONS, res["dt"], arm_walls(arm)))
    if cap:
        print("       cap %r float64 (%.1f MB), band %.6e..%.6e Hz / %d bins"
              " (%s), geometry_agree %s, y_half %.17g m"
              % (recorder.cap.shape, recorder.cap.nbytes / 1e6, band[0],
                 band[1], band[2], band[3], agree, y_half))
    sys.stdout.flush()
    return 0


# ---------------------------------------------------------------------------
# selftest (d): the RECORDER -- the hook's arithmetic, its indexing, its
# refusals and the payload, all on stand-ins, with no solver and no step
# ---------------------------------------------------------------------------

def selftest_recorder():
    """(d) -- does the raw recorder read the SAME cells studies does, every step?

    Five checks (d1)-(d5) and no solver: a stand-in stepper carrying what the
    hook is documented to have (``cc``, ``e``, ``n``, ``dt``) is enough to hold
    the plane slicing, the row index, the refusals and the npz payload.  As in
    (c), anything that would need the kernel is a STAND-IN: these are checks of
    THIS file's arithmetic, not of a solver's agreement.
    """
    rows = []

    def report(name, ok, detail):
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
        rows.append((name, bool(ok)))

    NXN, NYN, NZ = 8, 5, 4          # a tiny plane: the SLICES are what is tested
    OFF = 3                         # a NON-ZERO offset: ignoring it must fail
    N_SUB_, J_C = 2, 2
    JS = np.asarray([1, 3, 5, 7], dtype=int)

    class FakeCC(object):
        """The four attributes the plane slice is taken with."""
        nxn, nyn, nz = NXN, NYN, NZ
        n_ez = NXN * NYN * NZ
        off_ez = OFF

    class FakeStepper(object):
        def __init__(self, e, n):
            self.cc, self.e, self.n = FakeCC(), e, int(n)
            self.dt = DT_FROZEN
            self.time = float(n) * DT_FROZEN

    def plane(fill=0.0):
        """e with the pad AROUND the plane poisoned: a recorder that ignored
        off_ez/n_ez would read 1e9 and be caught, not flattered."""
        e = np.full(OFF + NXN * NYN * NZ + 2, 1.0e9)
        e[OFF:OFF + NXN * NYN * NZ] = float(fill)
        return e

    def put(e, ix, iy, iz, value):
        e[OFF + (ix * NYN + iy) * NZ + iz] = float(value)

    # (d1) the record's SHAPE and dtype at s5's length, and an empty station
    # list refused: a (3200, 0) record would satisfy every later check.
    full = RawRecorder(js=STATIONS, nsteps=NSTEPS, n_sub=N_SUB_, j_centre=J_C)
    try:
        RawRecorder(js=[], nsteps=4, n_sub=N_SUB_, j_centre=J_C)
        empty_refused = False
    except ValueError:
        empty_refused = True
    report("(d1) rec is (NSTEPS, len(STATIONS)) float64, empty js refused",
           full.rec.shape == (NSTEPS, len(STATIONS))
           and full.rec.shape == (3200, 4)
           and full.rec.dtype == np.float64
           and not full.rec.any() and full.frames == 0 and empty_refused,
           "rec %r %s, zeros before the first frame; js [] -> ValueError"
           % (full.rec.shape, full.rec.dtype))

    # (d2) RAW, not demodulated: a CONSTANT plane gives a FLAT series.  A phasor
    # would spin it (run_s1_pml's recorder does exactly that, on purpose); four
    # rows equal to n_sub*2.0 is what "undemodulated" means here, and the poison
    # at y != j_centre and z >= n_sub must not reach the sum.
    rec = RawRecorder(js=JS, nsteps=6, n_sub=N_SUB_, j_centre=J_C)
    e = plane(2.0)
    for ix in JS:
        for iy in range(NYN):
            for iz in range(NZ):
                if not (iy == J_C and iz < N_SUB_):
                    put(e, ix, iy, iz, 1.0e3)
    for n in (1, 2, 3, 4):
        rec(FakeStepper(e, n))
    report("(d2) raw column: no phasor, y == j_centre, z < n_sub only",
           np.array_equal(rec.rec[:4], np.full((4, 4), 2.0 * N_SUB_))
           and not rec.rec[4:].any() and rec.frames == 4,
           "4 constant frames -> 4 identical rows of %.1f; the rest still zero"
           % (2.0 * N_SUB_))

    # (d3) the CELLS: distinct values per station, plus decoys one cell outside
    # the column and on a station that is not in js -- an axis or an index error
    # moves the numbers, it does not merely blur them.
    rec = RawRecorder(js=JS, nsteps=2, n_sub=N_SUB_, j_centre=J_C)
    e = plane(0.0)
    want = []
    for k, ix in enumerate(JS):
        put(e, ix, J_C, 0, k + 1.0)
        put(e, ix, J_C, 1, 10.0 * (k + 1))
        want.append(11.0 * (k + 1))
        put(e, ix, J_C, N_SUB_, 500.0)          # z = n_sub: outside the column
        put(e, ix, (J_C + 1) % NYN, 0, 700.0)   # the wrong y
    put(e, 2, J_C, 0, 900.0)                    # a station NOT in js
    rec(FakeStepper(e, 1))
    report("(d3) station cells: exact per-cell column sums",
           np.array_equal(rec.rec[0], np.asarray(want, dtype=float)),
           "%r from distinct per-cell values; decoys at z=n_sub, y+1 and x=2"
           " contributed nothing" % (rec.rec[0].tolist(),))

    # (d4) the ROW index and the refusals: stepper.n = k writes row k-1, and a
    # frame outside the record raises (never wraps), as does a diverged one.
    rec = RawRecorder(js=JS, nsteps=3, n_sub=N_SUB_, j_centre=J_C)
    e = plane(1.0)
    rec(FakeStepper(e, 2))
    ok_row = (rec.rec[1].tolist() == [1.0 * N_SUB_] * 4
              and not rec.rec[0].any() and not rec.rec[2].any())
    refused = []
    for bad in (0, 4, 1000):
        try:
            rec(FakeStepper(e, bad))
        except IndexError:
            refused.append(bad)
    big = plane(0.0)
    put(big, int(JS[0]), J_C, 0, DIVERGENCE_MAX)
    put(big, int(JS[0]), J_C, 1, DIVERGENCE_MAX)
    try:
        rec(FakeStepper(big, 3))
        diverged_refused = False
    except RuntimeError:
        diverged_refused = True
    report("(d4) row = n-1; out-of-range and diverged frames refused",
           ok_row and refused == [0, 4, 1000] and diverged_refused
           and not rec.rec[0].any() and not rec.rec[2].any(),
           "stepper.n 2 -> row 1 only; n in %r -> IndexError; |V| > %g ->"
           " RuntimeError; nothing was written by any refusal"
           % (refused, DIVERGENCE_MAX))

    # (d5) the FILE: the 12 keys s14 needs, their values, and the name rule --
    # written and read back through np.savez/np.load, so the check holds the
    # artefact the reader opens and not a copy of the payload in memory.
    import tempfile

    class FakeArgs(object):
        out, smoke = OUT_DIR, False

    cfg = dict(resolved=dict(nx=NX, ny=NY, nz=NZ, ix_port=IX_PORT, cell=CELL,
                             dt=DT_FROZEN))
    payload = capture_payload(ARM_PML, full.rec, cfg, F_PULSE)
    keys = set(["rec", "cells", "dt", "f_pulse", "arm", "walls", "nsteps",
                "n_pml", "n_strip", "nx", "ny", "nz"])
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "pulse_pml_capture.npz")
        np.savez(path, **payload)
        with np.load(path) as back:
            ok_file = (
                set(back.files) == keys
                and back["rec"].shape == (NSTEPS, len(STATIONS))
                and np.array_equal(back["cells"], np.asarray(STATIONS))
                and float(back["dt"]) == DT_FROZEN
                and float(back["f_pulse"]) == F_PULSE
                and str(back["arm"]) == ARM_PML
                and tuple(str(w) for w in back["walls"]) == ARM_WALLS[ARM_PML]
                and int(back["nsteps"]) == NSTEPS
                and (int(back["n_pml"]), int(back["n_strip"]))
                == (N_PML, N_STRIP)
                and (int(back["nx"]), int(back["ny"]), int(back["nz"]))
                == (NX, NY, NZ))
    smoke_args = FakeArgs()
    smoke_args.smoke = True
    ok_name = (capture_path(ARM_PML, FakeArgs())
               == os.path.join(OUT_DIR, "pulse_pml_capture.npz")
               and capture_path(ARM_PEC, smoke_args)
               == os.path.join(OUT_DIR, "pulse_pec_capture_smoke.npz"))
    report("(d5) capture npz: 12 keys, values and the file-name rule",
           ok_file and ok_name,
           "%d keys round-trip through savez/load; pulse_<token>_capture.npz"
           " and pulse_<token>_capture_smoke.npz" % len(keys))

    failed = sum(1 for _n, ok in rows if not ok)
    print("selftest (d): %d check(s), %d failed" % (len(rows), failed))
    return rows


def selftest_analysis():
    """(e) -- --analyse turns a capture PAIR into R1/R2/R3, and refuses.
    NO solve: the REAL analyse_pair() on (b)'s synth idiom, in a temp dir."""
    rows = []

    def report(name, ok, detail):
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
        rows.append((name, bool(ok)))

    import io
    import tempfile

    def synth(arm, g, nsteps=NSTEPS, dt=DT_FROZEN, amp=1.0):
        """(nsteps, 4): amp-scaled incident packet at t_inc, g-copy at t_ref."""
        t = np.arange(nsteps) * dt
        preds = arm_predictions(arm)
        rec = np.zeros((nsteps, len(preds)), dtype=float)
        for k, p in enumerate(preds):
            inc = np.array([ricker_ref(tt, p["t_inc"] * dt, F_PULSE) for tt in t])
            ref = np.array([ricker_ref(tt, p["t_ref"] * dt, F_PULSE) for tt in t])
            rec[:, k] = float(amp) * inc + float(g) * ref
        return rec

    def write(cap, arm, g, nsteps=NSTEPS, dt=DT_FROZEN, amp=1.0):
        """One capture npz through capture_payload(): the file, not a stand-in."""
        box = dict(resolved=dict(nx=NX, ny=NY, nz=NZ, ix_port=IX_PORT,
                                 cell=CELL, dt=dt))
        np.savez(os.path.join(cap, capture_name(arm)),
                 **capture_payload(arm, synth(arm, g, nsteps, dt, amp), box,
                                   F_PULSE))

    def drive(pml_g, pec_g, pml_dt=DT_FROZEN, pec_dt=DT_FROZEN,
              pml_n=NSTEPS, pec_n=NSTEPS, drop=None, pml_amp=1.0, pec_amp=1.0):
        """-> (rc, stdout or the refusal text, file names, all json bodies)."""
        with tempfile.TemporaryDirectory() as root:
            cap, out = os.path.join(root, "cap"), os.path.join(root, "out")
            os.makedirs(cap)
            os.makedirs(out)
            write(cap, ARM_PML, pml_g, pml_n, pml_dt, pml_amp)
            if drop != ARM_PEC:
                write(cap, ARM_PEC, pec_g, pec_n, pec_dt, pec_amp)
            args = argparse.Namespace(analyse=cap, out=out, smoke=False,
                                      arm=None, all=False)
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    rc = analyse_pair(args)
                text = buf.getvalue()
            except (CaptureRefused, OSError) as exc:
                rc, text = 2, str(exc)     # main() prints this and returns 2
            names = sorted(os.listdir(out))
            chunks = []
            for name in names:
                with open(os.path.join(out, name)) as fh:
                    chunks.append(fh.read())
            return rc, text, names, "".join(chunks)

    # R7: the withdrawn MEASURED arrivals must appear nowhere, print or json;
    # what replaces them -- s6's frozen arrivals, their window BOUNDS and corr.
    GONE = ("meas_inc", "meas_ref", "d_ref", "t_inc^", "t_ref^")
    BOUNDS = ("t_inc", "t_ref", "inc_lo", "inc_hi", "ref_lo", "ref_hi", "corr")

    def withdrawn_absent(text, bodies):
        """True when no withdrawn measured-arrival key survives anywhere."""
        return [t for t in GONE if t in text or t in bodies] == []

    def bounds_carried(bodies):
        """True when s14's json carries the frozen arrivals and window BOUNDS."""
        return [k for k in BOUNDS if k not in bodies] == []

    def bounds_present(text, bodies):
        """... and the per-arm table PRINTS every one of them by name."""
        return bounds_carried(bodies) and [k for k in BOUNDS if k not in text] == []

    # (e1) a -60 dB reflection is R1: status 0, the verdict, s14's three json.
    rc, text, names, bodies = drive(1e-3, -1.0)
    want = sorted([result_name(ARM_PML, False), result_name(ARM_PEC, False),
                   summary_name(False)])
    report("(e1) pml -60 dB -> R1, rc 0, json written",
           rc == 0 and "verdict: R1" in text and names == want
           and withdrawn_absent(text, bodies) and bounds_present(text, bodies),
           "gamma 1e-3 at 4/4 stations -> \"verdict: R1\"; %d json: %s; no"
           " measured peak, bounds+corr printed and carried"
           % (len(names), ", ".join(names)))

    # (e2) -6.02 dB is above s9 R2's 0.3162 at all four stations: R2, and the
    # count the gate reads is printed rather than assumed.
    rc, text, names, bodies = drive(0.5, -1.0)
    report("(e2) pml -6 dB -> R2 at 4/4",
           rc == 0 and "verdict: R2" in text and '"r2_gamma": 4' in text
           and withdrawn_absent(text, bodies) and bounds_present(text, bodies),
           "gamma 0.5 > 0.3162 at 4 stations -> \"verdict: R2\", counts"
           " r2_gamma 4; no measured peak, bounds+corr printed and carried")

    # (e3) -20 dB clears neither gate: R3 is s9's own "otherwise", not a guess.
    rc, text, names, bodies = drive(0.1, -1.0)
    report("(e3) pml -20 dB -> R3, neither gate",
           rc == 0 and "verdict: R3" in text and '"r2_gamma": 0' in text
           and withdrawn_absent(text, bodies) and bounds_present(text, bodies),
           "gamma 0.1: 0/4 under R1 and 0/4 over R2 -> \"verdict: R3\"; no"
           " measured peak, bounds+corr printed and carried")

    # (e4) s9 STEP 0: |Gamma| 0.2 with sign -1 fails the control, so status 2
    # and NO R-number in any of the three json -- the outcome is not claimed.
    rc, text, names, bodies = drive(1e-3, -0.2)
    report("(e4) pec 0.2 -> control FAILED, rc 2, no R",
           rc == 2 and "control: FAILED" in text and len(names) == 3
           and RULES["s9.step0"] in text and RULES["s9.step0"] in bodies
           and not any(t in bodies for t in ("R1", "R2", "R3"))
           and withdrawn_absent(text, bodies) and bounds_carried(bodies),
           "instrument unproven -> rc 2, s9 STEP 0 QUOTED, %d json, none of"
           " them carrying R1/R2/R3" % len(names))

    # (e5) TWO RUNS ARE NOT A PAIR: one step more, and a dt that passes each
    # file's own tolerance but sits 1.8e-12 from its partner's.
    rc_n, text_n, names_n, _b = drive(1e-3, -1.0, pml_n=NSTEPS, pec_n=NSTEPS + 1)
    rc_t, text_t, names_t, _b = drive(1e-3, -1.0,
                                      pml_dt=DT_FROZEN * (1.0 + 0.9e-12),
                                      pec_dt=DT_FROZEN * (1.0 - 0.9e-12))
    report("(e5) pair check refuses nsteps and dt",
           rc_n == 2 and "nsteps %d vs %d" % (NSTEPS, NSTEPS + 1) in text_n
           and rc_t == 2 and "rel 1.800e-12 > 1e-12" in text_t
           and not names_n and not names_t,
           "nsteps 3200 vs 3201, and dt rel 1.800e-12 > 1e-12 -> rc 2, NOT"
           " a pair, no file written")

    # (e6) one npz missing: no pair, no analysis -- the arm is NAMED, rc 2.
    rc, text, names, _b = drive(1e-3, -1.0, drop=ARM_PEC)
    report("(e6) missing npz -> rc 2, nothing written",
           rc == 2 and "capture missing for arm(s) ['pecref']" in text
           and not names,
           "one npz deleted -> \"capture missing for arm(s) ['pecref']\","
           " rc 2, no file")

    # (e7) s11's remedy ON FILE: a >10% A_inc disagreement suppresses the
    # cross-arm RATIO only -- the verdict still comes out -- and s14's summary
    # records BOTH deviations: the energy clause's placement, and provenance.
    rc, text, names, bodies = drive(0.5, -1.0, pec_amp=1.2)
    report("(e7) summary: 2 deviations, A_inc ratio suppressed",
           rc == 0 and "control: PASSED" in text
           and "verdict: R2" in text and '"verdict": "R2"' in bodies
           and "NO cross-arm A_inc ratio" in text
           and "NO cross-arm A_inc ratio" in bodies
           and '"ratio_quoted": false' in bodies
           and DEVIATION in bodies and PROVENANCE_DEVIATION in bodies,
           "A_inc rel 0.18 > 0.10 -> ratio NOT quoted, verdict R2 kept; summary"
           " carries both deviations")

    failed = sum(1 for _n, ok in rows if not ok)
    print("selftest (e): %d check(s), %d failed" % (len(rows), failed))
    return rows


# ---------------------------------------------------------------------------
# selftest (f): the REFUSAL -- call_study()'s tolerance, and the three ways it
# must stay shut.  Stand-ins only: no solver, no emfit, no recorder.
# ---------------------------------------------------------------------------

def selftest_refusal():
    """(f) -- is studies' station-fit refusal the ONLY thing call_study tolerates?

    Four checks (f1)-(f4), all on stand-ins.  The stand-in study raises what the
    host smoke run raised AFTER its last step, and the stand-in recorder carries
    only the one attribute the guard reads -- ``frames``, the number of steps the
    per-step hook actually saw.  A tolerance that is too WIDE is worse than none
    (it would swamp a run the capture must not be filed against), so (f2)-(f4)
    are the three ways it must stay shut, and each of them passes only when the
    SAME exception OBJECT comes back out.
    """
    rows = []

    def report(name, ok, detail):
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
        rows.append((name, bool(ok)))

    # The refusal AS THE HOST RUN CARRIED IT, mark and all.  (f2) is then that
    # same text behind a short record and (f3) a DIFFERENT ValueError -- told
    # apart by the message alone, which is what the mark is for.
    refusal = ValueError(
        "no station-impedance fit was formed on this record (ValueError:"
        " sigma_beta (117.13) must be smaller than beta (5.75)) -- the record"
        " is labelled, not reported")
    other = ValueError("the record carries no j_centre column, so there is no"
                       " station to fit")
    crash = RuntimeError("the per-step hook did not run every step")
    nsteps = 7

    class StandIn(object):
        """The two attributes the guard and the detail strings use."""

        def __init__(self, frames):
            self.frames = int(frames)
            self.peak = 2.305101e-05

    def attempt(exc, frames):
        """ONE call_study() over a stand-in study that raises *exc*.

        -> (steps the stand-in took, what call_study returned, what came out).
        The stand-in ``fn`` counts itself, so no check can pass on a call that
        never happened.
        """
        seen = []

        def fn():
            seen.append(1)
            raise exc

        try:
            returned = call_study(fn, StandIn(frames), nsteps)
        except Exception as raised:
            return len(seen), None, raised
        return len(seen), returned, None

    calls, returned, raised = attempt(refusal, nsteps)
    report("(f1) station refusal, hook saw all %d steps" % nsteps,
           calls == 1 and raised is None and returned is refusal
           and str(returned) == str(refusal),
           "tolerated: the SAME ValueError came back, nothing propagated")

    calls, returned, raised = attempt(refusal, nsteps - 1)
    report("(f2) same refusal, hook missed a step",
           calls == 1 and returned is None and raised is refusal,
           "re-raised the SAME ValueError -- %d frames of %d is not the run"
           % (nsteps - 1, nsteps))

    calls, returned, raised = attempt(other, nsteps)
    report("(f3) other ValueError, hook saw every step",
           calls == 1 and returned is None and raised is other,
           "re-raised the SAME ValueError -- the MARK licenses, not the type")

    calls, returned, raised = attempt(crash, nsteps)
    report("(f4) RuntimeError, hook saw every step",
           calls == 1 and returned is None and raised is crash,
           "re-raised the SAME RuntimeError -- only ValueError is tolerated")

    failed = sum(1 for _n, ok in rows if not ok)
    print("selftest (f): %d check(s), %d failed" % (len(rows), failed))
    return rows


# ---------------------------------------------------------------------------
# chunk 4a: the ANALYSIS and s9's DECISION RULE.  s14's two capture npz go in,
# the verdict and s14's pulse_summary.json come out, and NO solve happens: this
# is arithmetic on files, and emfit is never imported here.
# ---------------------------------------------------------------------------

#: s14's names, and the ONLY spelling in this file.  The FILE token is not the
#: ARM token ('pecref' is 'pec' on disk), so the map is explicit and ASSERTED at
#: import (assert_capture_names, below): a name/arm mismatch must be impossible.
ARM_FILE_TOKEN = {ARM_PML: "pml", ARM_PEC: "pec"}
CAPTURE_STEM = dict((a, "pulse_%s_capture" % t) for a, t in ARM_FILE_TOKEN.items())
SUMMARY_STEM = "pulse_summary"     # s14's combined summary; pulse_ladder.json is GONE


def capture_name(arm, smoke=False):
    """s14: pulse_pml_capture.npz / pulse_pec_capture.npz.

    The _smoke suffix on the same stem is a DRIVER EXTENSION -- s14 defines no
    smoke artefact, and a 200-step wiring run must not be mistakable for s5's.
    """
    if arm not in CAPTURE_STEM:
        raise ValueError("arm must be one of %r, got %r" % (list(ARMS), arm))
    return "%s%s.npz" % (CAPTURE_STEM[arm], "_smoke" if smoke else "")


def summary_name(smoke=False):
    """s14: pulse_summary.json -- the _smoke suffix is the same DRIVER EXTENSION."""
    return "%s%s.json" % (SUMMARY_STEM, "_smoke" if smoke else "")


def arm_from_capture_name(name):
    """The (arm, smoke) a FILENAME claims, or (None, None) if it claims none."""
    base = os.path.basename(str(name))
    for arm in ARMS:
        for smoke in (False, True):
            if base == capture_name(arm, smoke):
                return arm, smoke
    return None, None


def assert_capture_names():
    """Hold the name table to s14 -- called ONCE, at import, below."""
    bad, stems = [], list(CAPTURE_STEM.values())
    if set(ARM_FILE_TOKEN) != set(ARMS) or set(CAPTURE_STEM) != set(ARMS):
        bad.append("keys %r are not ARMS" % (sorted(CAPTURE_STEM),))
    if len(set(stems)) != len(stems) or SUMMARY_STEM != "pulse_summary":
        bad.append("stems %r / summary %r are not s14's" % (stems, SUMMARY_STEM))
    for arm in ARMS:
        if (CAPTURE_STEM[arm] != "pulse_%s_capture" % ARM_FILE_TOKEN[arm]
                or arm_from_capture_name(capture_name(arm))[0] != arm
                or arm_from_capture_name(capture_name(arm, True))[0] != arm):
            bad.append("%s -> %r does not read back as itself"
                       % (arm, CAPTURE_STEM[arm]))
    if bad:
        raise ValueError("the capture-name table violates s14: " + "; ".join(bad))
    return dict(CAPTURE_STEM)


CAPTURE_NAMES = assert_capture_names()

#: chunk 3b's payload, EXACTLY: a missing key is a refusal here, not a KeyError
#: from inside the estimator.
CAPTURE_KEYS = ("rec", "cells", "dt", "f_pulse", "arm", "walls", "nsteps",
                "n_pml", "n_strip", "nx", "ny", "nz")


class CaptureRefused(Exception):
    """An ANALYSIS refusal: printed with the path and the field, status 2."""


def sha256_of(path):
    """s14's provenance: the file's own bytes, 1 MiB at a time."""
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_capture(path, arm=None):
    """Open ONE capture npz: s14's names, chunk 3b's 12-key payload.
    Absent/foreign/mismatched files raise CaptureRefused: path and field."""
    if not os.path.isfile(path):
        raise CaptureRefused(
            "capture %s does not exist: --analyse reads a solved arm's npz and"
            " this driver will not invent one.  Nothing was analysed." % path)
    try:
        npz = np.load(path, allow_pickle=False)
    except Exception as exc:                     # noqa: BLE001 -- any read error
        raise CaptureRefused("capture %s is not a readable npz (%s: %s)"
                             % (path, type(exc).__name__, exc))
    with npz:
        keys = set(npz.files)
        missing = [k for k in CAPTURE_KEYS if k not in keys]
        extra = sorted(keys - set(CAPTURE_KEYS))
        if missing or extra:
            raise CaptureRefused(
                "capture %s does not carry the recorder's %d keys: missing %r,"
                " unexpected %r -- it is not a capture this analysis can read"
                % (path, len(CAPTURE_KEYS), missing, extra))
        rec = np.asarray(npz["rec"], dtype=float)
        cells = tuple(int(c) for c in np.asarray(npz["cells"]).ravel())
        dt, f_pulse = float(npz["dt"]), float(npz["f_pulse"])
        file_arm = str(npz["arm"])
        walls = tuple(str(w) for w in np.asarray(npz["walls"]).ravel())
        nsteps = int(npz["nsteps"])
        counts = dict(n_pml=int(npz["n_pml"]), n_strip=int(npz["n_strip"]),
                      nx=int(npz["nx"]), ny=int(npz["ny"]), nz=int(npz["nz"]))
    if rec.shape != (nsteps, len(STATIONS)):
        raise CaptureRefused(
            "capture %s: rec is %r, but its nsteps is %d and s6 has %d stations,"
            " so the record must be %r -- the trace and its metadata are not the"
            " same run" % (path, rec.shape, nsteps, len(STATIONS),
                           (nsteps, len(STATIONS))))
    rel = abs(dt - DT_FROZEN) / DT_FROZEN
    if rel > DT_RTOL:
        raise CaptureRefused(
            "capture %s: dt %.17e is not the frozen DT_FROZEN %.17e (rel %.3e >"
            " %g) -- this record is not the prereg's run"
            % (path, dt, DT_FROZEN, rel, DT_RTOL))
    if cells != tuple(STATIONS):
        raise CaptureRefused(
            "capture %s: stations are %r, s6 froze %r -- the s8 windows would be"
            " placed at the wrong stations" % (path, list(cells), list(STATIONS)))
    claimed, smoke = arm_from_capture_name(path)
    if claimed is not None and arm is not None and claimed != arm:
        raise CaptureRefused("capture %s is named for arm %r but asked for as %r"
                             % (path, claimed, arm))
    want = claimed if claimed is not None else arm
    if want is None:
        if file_arm not in ARMS:
            raise CaptureRefused(
                "capture %s: its arm key is %r, not one of %r, and its filename"
                " claims no arm" % (path, file_arm, list(ARMS)))
        want = file_arm
    if file_arm != want:
        raise CaptureRefused(
            "capture %s: %s says arm %r but its `arm` key says %r -- a capture"
            " filed under the wrong arm is not data for it"
            % (path, "the filename" if claimed is not None else "the caller",
               want, file_arm))
    st = os.stat(path)
    return dict(path=path, name=os.path.basename(path), arm=want,
                smoke=bool(smoke), name_claimed=claimed is not None, rec=rec,
                cells=cells, dt=dt, f_pulse=f_pulse, walls=walls, nsteps=nsteps,
                bytes=int(st.st_size), mtime=float(st.st_mtime),
                sha256=sha256_of(path), **counts)


#: check_pair's fields, in the order it reports them: TWO RUNS ARE NOT A PAIR
#: JUST BECAUSE BOTH FILES EXIST.
PAIR_KEYS = ("nsteps", "cells", "n_pml", "n_strip", "nx", "ny", "nz")


def check_pair(a, b):
    """s7: the two arms are ONE experiment on ONE mesh -- or there is no ratio.
    Every PAIR_KEYS field must be EQUAL; dt must agree within DT_RTOL."""
    bad = ["%s %r vs %r" % (k, a[k], b[k]) for k in PAIR_KEYS if a[k] != b[k]]
    rel = abs(a["dt"] - b["dt"]) / DT_FROZEN
    if rel > DT_RTOL:
        bad.append("dt %.17e vs %.17e (rel %.3e > %g)"
                   % (a["dt"], b["dt"], rel, DT_RTOL))
    if bad:
        raise CaptureRefused(
            "the two captures are NOT a pair -- they disagree on %s.  s7's arms"
            " share the mesh, dt, stations and nsteps by construction, so one of"
            " these files is not the run it is filed as.  Refused."
            % "; ".join(bad))
    return dict(nsteps=a["nsteps"], dt=a["dt"], cells=list(a["cells"]),
                n_pml=a["n_pml"], n_strip=a["n_strip"], nx=a["nx"], ny=a["ny"],
                nz=a["nz"])


#: VALUES only: every clause quoted beside these numbers is quoted ONCE, in RULES.
CONTROL_LO, CONTROL_HI, CONTROL_SIGN, CONTROL_NEED = 0.80, 1.25, -1, 3
R1_NEED, R2_NEED, R2_GAMMA, SPREAD_MAX = 3, 3, 0.3162, 2.0
A_INC_REL_MAX = 0.10


def control_gate(rows_pec):
    """s9 STEP 0 -- the control gate: |Gamma| in [0.80, 1.25] AND sign -1 at 3+."""
    ok = [r for r in rows_pec if r["control_ok"]]
    return dict(passed=len(ok) >= CONTROL_NEED, stations_ok=len(ok),
                n_stations=len(rows_pec), need=CONTROL_NEED, lo=CONTROL_LO,
                hi=CONTROL_HI, sign=CONTROL_SIGN, cells_ok=[r["cell"] for r in ok],
                rule="s9 STEP 0: |Gamma| in [0.80, 1.25] with sign -1 at 3 or"
                     " more of the 4 stations")


def station_rows(est):
    """Every number s8, s9, A2, A3 and A4 ask to be printed, per station: s6's
    FROZEN arrivals t_inc/t_ref and s8's window BOUNDS, never a measured peak."""
    rows = []
    for s in est["stations"]:
        g, res, sign = float(s["gamma"]), s["resolution"], int(s["sign"])
        gpr = (g + res) if res is not None else None
        r1_ok = bool(gpr is not None and gpr < R1_GAMMA)
        r2_ok = bool(g > R2_GAMMA)
        ctl_ok = bool(CONTROL_LO <= g <= CONTROL_HI and sign == CONTROL_SIGN)
        notes = []
        if est["arm"] == ARM_PEC:
            if not ctl_ok:
                why = []
                if not CONTROL_LO <= g <= CONTROL_HI:
                    why.append("|Gamma| %.4f outside s9 STEP 0's [%.2f, %.2f]"
                               % (g, CONTROL_LO, CONTROL_HI))
                if sign != CONTROL_SIGN:
                    why.append("sign %+d where s9 STEP 0 requires -1" % sign)
                notes.append("; ".join(why))
        else:
            if not r1_ok:
                notes.append("FLOOR-LIMITED (A3/A4): gamma %.3e + resolution %s is"
                             " not < %.4f, so |Gamma| is an UPPER BOUND"
                             % (g, _num(res, "%.3e"), R1_GAMMA))
            if r2_ok:
                notes.append("|Gamma| %.4f > s9 R2's 0.3162" % g)
            if s["suspect"]:
                notes.append("s8 step 7's energy cross-check disagrees by %.3f x"
                             " -- REPORTED, never gating (v3 A5)"
                             % (s["energy_agree"] if s["energy_agree"] else 0.0))
        rows.append(dict(
            cell=int(s["cell"]), x_mm=float(s["x_mm"]),
            t_inc=float(s["t_inc"]), t_ref=float(s["t_ref"]),
            inc_lo=int(s["inc_lo"]), inc_hi=int(s["inc_hi"]),
            ref_lo=int(s["ref_lo"]), ref_hi=int(s["ref_hi"]),
            A_inc_pp=s["A_inc_pp"], A_ref_pp=s["A_ref_pp"],
            gamma=g, gamma_db=s["gamma_db"], sign=sign, corr=s["corr"],
            floor_pre=s["floor_pre"], floor_post=s["floor_post"],
            cross_leak=s["cross_leak"], resolution=res, g_plus_res=gpr,
            energy_ratio=s["energy_ratio"], energy_agree=s["energy_agree"],
            suspect=s["suspect"], floor_limited=s["floor_limited"],
            r1_ok=r1_ok, r2_ok=r2_ok, control_ok=ctl_ok,
            notes=notes or ["clean"]))
    return rows


def _num(x, fmt="%.4e"):
    """A None is PRINTED as n/a -- never as a fabricated zero."""
    return "n/a" if x is None else fmt % x


def print_arm(est, rows):
    """The per-arm table: one row per station, every number named in the brief."""
    qw = est["quiet_windows"]
    print("ARM %-6s %d stations, %d steps, amp_half %d, quiet floors PRE [%d, %d]"
          " POST [%d, %d]  (E-ratio column: INFORMATION ONLY, v3 A5)"
          % (est["arm"], len(rows), est["nsteps"], est["amp_half"], qw["pre_lo"],
             qw["pre_hi"], qw["post_lo"], qw["post_hi"]))
    print("  E-ratio is REPORTED, never claimed (A4): raw sum v^2 is not"
          " DC-immune, |Gamma| and sign are.")
    print("  cell     t_inc     t_ref    inc_lo    inc_hi    ref_lo    ref_hi"
          "       A_inc       A_ref     gamma       dB   sign      corr"
          "  floor_pre floor_post cross_leak       res     g+res   E-ratio  reason")
    for r in rows:
        print("  %4d %9.2f %9.2f %9s %9s %9s %9s %11.4e %11.4e %9.3e %+8.2f"
              " %+6d %9s %10.2e %10.2e %10.1e %9.2e %9.2e %9s  %s"
              % (r["cell"], r["t_inc"], r["t_ref"], _num(r["inc_lo"], "%d"),
                 _num(r["inc_hi"], "%d"), _num(r["ref_lo"], "%d"),
                 _num(r["ref_hi"], "%d"), r["A_inc_pp"], r["A_ref_pp"],
                 r["gamma"], r["gamma_db"] or 0.0, r["sign"],
                 _num(r["corr"], "%.4f"), r["floor_pre"] or 0.0,
                 r["floor_post"] or 0.0, r["cross_leak"] or 0.0,
                 r["resolution"] or 0.0, r["g_plus_res"] or 0.0,
                 _num(r["energy_ratio"], "%.4f"), "; ".join(r["notes"])))


"""p4b: the deciding half -- clause book, R1/R2/R3 ladder, A_inc gate, s14 json.
Reads only what p4a published; return 2 = control failed, no PML claim (s9 STEP 0)."""
import json
import os

# clause book, verbatim -- the code may not paraphrase a rule it decides under
RULES = {
    "s9.step0": "Arm B must return |Gamma| in [0.80, 1.25] with sign -1 at 3 or more "
                "of the 4 stations. If the control fails, NO outcome about the PML may "
                "be claimed: the report states that the instrument is unproven and "
                "stops there.",
    "s9.R1": "R1: |Gamma| < 0.0316 (-30 dB) at 3 or more stations",
    "s9.R2": "R2: |Gamma| > 0.3162 (-10 dB) at 3 or more stations",
    "s9.R3": "R3: otherwise (between -30 and -10 dB, or fewer than 3 stations "
             "agreeing) -> marginal; report the per-station spread, and the "
             "experiment is re-scoped, not reinterpreted.",
    "s9.count": "at 3 or more stations",
    "s9.spread": "Also: if the four stations disagree by more than a factor 2, the "
                 "outcome is R3 REGARDLESS of level, and the disagreement itself is "
                 "the finding.",
    "A4.r1_floor": "R1 may be claimed only where `gamma + resolution < 0.0316` -- "
                   "s9's own threshold, used twice, NO new constant.",
    "A5.energy": "Energy ratio sqrt(sum v^2 over ref window / sum v^2 over inc window) "
                 "is reported beside |Gamma| and must agree within a factor 1.25, else "
                 "the station is reported as suspect.",
    "s11.a_inc": "A_inc disagreeing between the two arms by more than 10 percent: the "
                 "arms are then not the same experiment. Report the disagreement and "
                 "do not quote a ratio from them.",
    "s11.a_inc.status": "the bullet sits in s11's list -- \"NOT used, declared now\" -- "
                        "which is where it is WRITTEN, not what it is",
}

# what was held fixed, carried into the summary rather than merely asserted
FROZEN_USED = {
    "NSTEPS": NSTEPS, "DT_FROZEN": DT_FROZEN, "DT_RTOL": DT_RTOL, "N_PML": N_PML,
    "N_STRIP": N_STRIP, "F_PULSE": F_PULSE, "STATIONS": list(STATIONS),
    "FROZEN_TABLE": [dict(zip(FROZEN_FIELDS, r)) for r in FROZEN_TABLE],
    "PML_TARGET": PML_TARGET, "PML_ORDER": PML_ORDER, "spread_max": SPREAD_MAX,
    "control_gate": {"lo": CONTROL_LO, "hi": CONTROL_HI, "sign": CONTROL_SIGN,
                     "need": CONTROL_NEED},
    "level_thresholds": {"R1_GAMMA": R1_GAMMA, "R2_GAMMA": R2_GAMMA,
                         "R1_NEED": R1_NEED, "R2_NEED": R2_NEED},
}

def spread_override(agg):
    """s9's factor-2 sentence, applied before any level. -> (fired, reason).
    An uncomputable spread is not a disagreement: reported, gates still decide."""
    spread, n = agg.get("spread"), agg.get("n_stations") or 0
    if spread is None:
        return False, "spread not computable at %d station(s): no factor-2 test" % n
    if spread > SPREAD_MAX:
        return True, "stations disagree by factor %.3f > %.3f (max/min)" % (spread, SPREAD_MAX)
    return False, "spread %.3f <= %.3f (max/min)" % (spread, SPREAD_MAX)

A_INC_TOL = 0.10
assert A_INC_TOL == A_INC_REL_MAX, "A_INC_TOL must be p4a's A_INC_REL_MAX"

def a_inc_agreement(stations_a, stations_b, tol=A_INC_TOL):
    """Report-only cross-arm A_inc check (s11). -> (ok, rows, worst).
    Nothing is decided here: s11 asks for the disagreement to be reported."""
    by_cell, rows, worst, ok = dict((s.get("cell"), s) for s in stations_b), [], None, True
    for sa in stations_a:
        sb = by_cell.get(sa.get("cell"))
        if sb is None:
            rows.append({"cell": sa.get("cell"), "x_mm": sa.get("x_mm"),
                         "A_inc_a": sa.get("A_inc_pp"), "A_inc_b": None,
                         "rel_diff": None, "ok": False,
                         "note": "station missing in second arm"})
            ok = False
            continue
        a, b = sa.get("A_inc_pp"), sb.get("A_inc_pp")
        mean = 0.5 * (abs(a) + abs(b)) if a is not None and b is not None else 0.0
        rel = (abs(a - b) / mean) if mean > 0.0 else None
        good = rel is not None and rel <= tol
        if rel is not None and (worst is None or rel > worst):
            worst = rel
        ok = ok and good
        rows.append({"cell": sa.get("cell"), "x_mm": sa.get("x_mm"), "A_inc_a": a,
                     "A_inc_b": b, "rel_diff": rel, "ok": good,
                     "clause": RULES["s11.a_inc"]})
    return ok, rows, worst

def a_inc_note(ok, worst):
    """s11's remedy: a >10% disagreement suppresses the RATIO, not the verdict."""
    if ok:
        return ("a_inc: agree at tol %.2f, worst rel diff %s -- one experiment, a"
                " cross-arm A_inc ratio is quotable"
                % (A_INC_TOL, _num(worst, "%.4f")))
    return ("a_inc: DISAGREE at tol %.2f, worst rel diff %s -- NO cross-arm A_inc"
            " ratio is quoted, and the PML verdict is unchanged.  s11: %s"
            % (A_INC_TOL, _num(worst, "%.4f"), RULES["s11.a_inc"]))

def decide(est, control_ok):
    """-> (verdict, reasons, detail). With control_ok False: descriptive only,
    no R-number, no threshold, no count -- s9 STEP 0 forbids any PML outcome."""
    agg, stations = est.get("aggregate") or {}, est.get("stations") or []
    detail = {"threshold": None, "count": None, "count_gate": RULES["s9.count"],
              "counts": {"r1_gamma_plus_resolution": None, "r2_gamma": None,
                         "secondary_gamma_only": None},
              "spread": agg.get("spread")}
    if not control_ok:
        detail["rules"] = ["s9.step0"]
        return "CONTROL-FAILED", [RULES["s9.step0"]], detail
    # R1 counts only where A4's floor holds: gamma + resolution < s9's threshold
    r1_n = sum(1 for s in stations if (s.get("gamma") or 0.0) + (s.get("resolution") or 0.0) < R1_GAMMA)
    r2_n = sum(1 for s in stations if abs(s.get("gamma") or 0.0) > R2_GAMMA)
    sec_n = sum(1 for s in stations if abs(s.get("gamma") or 0.0) < R1_GAMMA)
    detail["counts"] = {"r1_gamma_plus_resolution": r1_n, "r2_gamma": r2_n,
                        "secondary_gamma_only": sec_n,
                        "secondary_note": "|Gamma| < R1_GAMMA over all stations, "
                                          "no resolution added: reporting only"}
    fired, why = spread_override(agg)
    detail["spread_note"] = why
    if fired:
        detail["rules"] = ["s9.spread", "s9.R3"]
        return "R3", [RULES["s9.spread"], RULES["s9.R3"]], detail
    if r1_n >= R1_NEED:
        detail["threshold"], detail["count"] = R1_GAMMA, r1_n
        detail["rules"] = ["A4.r1_floor", "s9.R1"]
        return "R1", [RULES["A4.r1_floor"], RULES["s9.R1"]], detail
    if r2_n >= R2_NEED:
        detail["threshold"], detail["count"] = R2_GAMMA, r2_n
        detail["rules"] = ["s9.R2"]
        return "R2", [RULES["s9.R2"]], detail
    detail["rules"] = ["s9.R3"]
    return "R3", [RULES["s9.R3"]], detail

def _jsonable(obj):
    """numpy scalars, tuples, nested estimates -> plain json types."""
    if isinstance(obj, dict):
        return dict((str(k), _jsonable(v)) for k, v in obj.items())
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (str, bool)) or obj is None:
        return obj
    if isinstance(obj, int):
        return int(obj)
    try:
        return float(obj)
    except (TypeError, ValueError):
        return str(obj)

def build_ladder(arm, stations, agg, verdict, reasons, capture_meta):
    """Per-station ladder as data: descriptive rows plus the outcome above them."""
    return {"arm": arm, "capture": dict(capture_meta), "verdict": verdict,
            "reasons": list(reasons), "aggregate": _jsonable(agg),
            "stations": [_jsonable(s) for s in stations]}

DEVIATION = ("The v3 text places the energy-ratio sentence in A5, not A4; A4 carries "
             "only the gamma + resolution floor. Clauses are cited where v3 puts them.")
PROVENANCE_DEVIATION = (
    "s14 has the capture npz carry the targets and predictions; this recorder stores "
    "the raw record only, so the analyser RECOMPUTES both from the frozen s6 table "
    "(FROZEN_TABLE) instead of reading a stored copy -- stronger provenance, and a "
    "deviation from s14's file layout.")
DEVIATIONS = (DEVIATION, PROVENANCE_DEVIATION)

def build_summary(pair_ok, a_inc_report, control, verdict, reasons, per_arm,
                  capture_meta, driver_sha):
    return {"pair_ok": bool(pair_ok), "driver_sha256": driver_sha,
            "captures": dict((k, dict(v)) for k, v in capture_meta.items()),
            "control": _jsonable(control), "a_inc": _jsonable(a_inc_report),
            "verdict": verdict, "reasons": list(reasons),
            "per_arm": _jsonable(per_arm), "rules": dict(RULES),
            "frozen": _jsonable(FROZEN_USED), "deviation": DEVIATION,
            "deviations": list(DEVIATIONS)}

def result_name(arm, smoke):
    return "pulse_%s_result%s.json" % (ARM_FILE_TOKEN[arm], "_smoke" if smoke else "")

def _prov(path, rec):
    """Provenance for one capture: which file, what bytes, which arm."""
    meta = {"path": path, "sha256": sha256_of(path)}
    for key in ("arm", "nsteps", "dt", "smoke", "stamp", "git_sha"):
        if isinstance(rec, dict) and key in rec:
            meta[key] = _jsonable(rec[key])
    return meta

def _write_json(path, body):
    with open(path, "w") as fh:
        json.dump(_jsonable(body), fh, indent=2, sort_keys=True)
        fh.write("\n")
    return path

def _resolve_captures(analyse, out_dir, smoke):
    """Map the two capture files sitting in <analyse>/ onto their arms."""
    found, stray = {}, []
    for name in sorted(os.listdir(analyse)):
        path = os.path.join(analyse, name)
        if not os.path.isfile(path) or not name.endswith(".npz"):
            continue
        arm, was_smoke = arm_from_capture_name(name)
        if arm is None or was_smoke != bool(smoke):
            stray.append(name)
            continue
        found[arm] = path
    missing = [a for a in ARMS if a not in found]
    if missing:
        raise CaptureRefused("capture missing for arm(s) %s in %s" % (missing, analyse))
    return found

def _descriptive(rows):
    """Control-failed / report rows: describe the stations, decide nothing."""
    keep = ("cell", "x_mm", "t_inc", "t_ref", "inc_lo", "inc_hi", "ref_lo", "ref_hi",
            "gamma", "gamma_db", "resolution", "floor_limited", "sign", "A_inc_pp",
            "A_ref_pp", "energy_ratio", "energy_agree", "suspect", "cross_leak", "corr")
    return [dict((k, _jsonable(r.get(k))) for k in keep) for r in rows]

def analyse_pair(args):
    """(Re)analyse one capture pair. 0 = analysed, 2 = control failed."""
    smoke = bool(getattr(args, "smoke", False))
    captures = _resolve_captures(args.analyse, args.out, smoke)
    loaded = dict((arm, load_capture(captures[arm], arm)) for arm in ARMS)
    pair_detail = check_pair(loaded[ARM_PML], loaded[ARM_PEC])
    pair_ok = True
    capture_meta = dict((arm, _prov(captures[arm], loaded[arm])) for arm in ARMS)
    est = dict((a, estimate_record(loaded[a]["rec"], arm_predictions(a), a))
               for a in ARMS)
    rows = dict((arm, station_rows(est[arm])) for arm in ARMS)

    # s9 STEP 0 comes first: without the control there is no PML experiment
    control = control_gate(rows[ARM_PEC])
    control_ok = bool(control["passed"])
    control = _jsonable(control)
    control["clause"] = RULES["s9.step0"]
    a_inc_ok, a_inc_rows, a_inc_worst = a_inc_agreement(
        est[ARM_PML]["stations"], est[ARM_PEC]["stations"])
    a_inc = {"ok": a_inc_ok, "rows": _jsonable(a_inc_rows), "worst_rel_diff": a_inc_worst,
             "tol": A_INC_TOL, "clause": RULES["s11.a_inc"],
             "ratio_quoted": bool(a_inc_ok),
             "report": a_inc_note(a_inc_ok, a_inc_worst)}

    if not control_ok:
        print("control: FAILED -- instrument unproven in %s" % args.analyse)
        print("clause: %s" % RULES["s9.step0"])
        print(a_inc["report"])
        body = {"status": "control-failed", "instrument": "unproven",
                "control": control, "clause": RULES["s9.step0"], "a_inc": a_inc,
                "pml_outcome_claimed": False,
                "stations": dict((a, _descriptive(est[a]["stations"])) for a in ARMS),
                "captures": capture_meta,
                "rules": dict((k, RULES[k]) for k in ("s9.step0", "s11.a_inc")),
                "deviation": DEVIATION, "deviations": list(DEVIATIONS)}
        for arm in ARMS:
            _write_json(os.path.join(args.out, result_name(arm, smoke)), body)
        _write_json(os.path.join(args.out, summary_name(smoke)), body)
        return 2

    verdict, reasons, detail = decide(est[ARM_PML], control_ok)
    print("control: PASSED (%s)" % control.get("why", "3 or more stations"))
    print(a_inc["report"])
    print("verdict: %s" % verdict)
    for clause in reasons:
        print("  reason: %s" % clause)
    print("counts: %s" % json.dumps(detail["counts"], sort_keys=True))
    print("spread: %s" % detail.get("spread_note"))

    per_arm = {}
    for arm in ARMS:
        print_arm(est[arm], rows[arm])
        per_arm[arm] = build_ladder(arm, _descriptive(est[arm]["stations"]),
                                    est[arm]["aggregate"], verdict, reasons,
                                    capture_meta[arm])
        per_arm[arm]["rows"] = [_jsonable(r) for r in rows[arm]]
        _write_json(os.path.join(args.out, result_name(arm, smoke)), per_arm[arm])

    driver = os.path.join(args.analyse, "run_pulse.py")
    summary = build_summary(pair_ok, a_inc, control, verdict, reasons, per_arm,
                            capture_meta, sha256_of(driver) if os.path.exists(driver) else None)
    summary["pair"] = _jsonable(pair_detail)
    summary["decide_detail"] = _jsonable(detail)
    _write_json(os.path.join(args.out, summary_name(smoke)), summary)
    return 0


# ---------------------------------------------------------------------------
# CHUNK MAP -- chunk 3a of 4.  This file is EXTENDED below this line, never
# rewritten above it.  What comes next:
#   chunk 1  DONE: the frozen constants, section 6's predictions and
#            self-test (a) -- the table REPRODUCES from the constants.
#   chunk 2  DONE (above): section 8's estimator on SYNTHETIC records built
#            with ricker_ref() -- known |Gamma| recovery, the +/-268
#            peak-to-peak windows, the arm-B sign check, and A2's two DERIVED
#            PRE/POST floors (s8 step 8's midpoint window is WITHDRAWN) with
#            A3's analytic cross_leak and the resolution/floor_limited rule.
#   chunk 3a DONE (above): the two arms' PLUMBING and NOTHING else --
#            ARM_WALLS (studies.py:3330's tuple, and that tuple minus xmax),
#            arm_layer()'s one-attribute swap of studies.PML with the
#            pml_factory that FORCES walls+target, build_cfg() on prod1's
#            RESOLVED box (run_s0_pecbox.resolved_box(), FROZEN copy when the
#            kernel is absent), the cfg guards check_mesh()/check_dt()/
#            check_kwargs(), the ONE-place arm_diff(), and self-test (c).
#            press_setup() (now behind --setup) prints cfgs, guards, diff and
#            the plan, and exits 3.  No grid, no layer, no step, no file;
#            --analyse exits 2.
#   chunk 3b DONE (below): the SOLVE -- arm_layer() around studies.microstrip_
#            wave(), RawRecorder on studies' own frame_callback, s14's capture
#            npz (out/pulse_<token>_capture.npz) and self-test (d); press_setup()'s exit
#            3 is kept, behind its own --setup flag.
#   chunk 4  DONE (below): --analyse re-derives every number from that npz with
#            NO new solve -- capture load + pair check, the control gate, the
#            R1/R2/R3 ladder, the A_inc report, pulse_summary.json.
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    # The guard is the LAST statement: this file is extended in place, so
    # build_cfg(), selftest_arms() and press_setup() are defined BELOW main().
    # A guard printed any earlier would run main() before they exist.
    sys.exit(main())
