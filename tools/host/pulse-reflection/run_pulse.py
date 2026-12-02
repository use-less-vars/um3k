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

AMENDED, STILL PRE-DATA: prereg_pulse_reflection_v3.md (A1-A5) supersedes
s8 steps 2-3 and s8 step 8 and clarifies s8 step 7 -- the +/-280 peak SEARCH
is GONE (fixed windows on the frozen s6 predictions), the midpoint floor is
WITHDRAWN in favour of two DERIVED floors placed outside every packet
support, and every |Gamma| now carries a resolution limit.  v2 remains
binding on every clause v3 does not list.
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
#            peak-to-peak windows, the arm-B sign check, and A2's two DERIVED
#            PRE/POST floors (s8 step 8's midpoint window is WITHDRAWN) with
#            A3's analytic cross_leak and the resolution/floor_limited rule.
#   chunk 3  the two solve arms (s7): mesh via resolved_box() /
#            cfg_from_resolved(), excite='pulse', the per-step station
#            recorder, the capture npz of s14.
#   chunk 4  --analyse: re-derive every number from that npz with NO new solve,
#            plus section 9's decision rule.
# ---------------------------------------------------------------------------
