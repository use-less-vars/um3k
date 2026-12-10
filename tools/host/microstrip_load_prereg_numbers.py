#!/usr/bin/env python3
"""Truth-column generator for the microstrip loaded-line pre-registration.

WHY this file exists: every number the pre-registration quotes about the
series-R, shunt-C and load-free checks (M, Q, S, P) has to be recomputable by a
reader from the constants the repository actually holds.  So no electrical
constant below is typed in: they are pulled out of :mod:`emfit` at run time, the
geometry is checked against the study's own ``MS_*`` constants, and the tables
are the arithmetic that follows from the two.

WHY no solver runs here: the quantity the pre-registration needs is the
*analytic* de-embedding chain

    Gamma_load  --(rotate by exp(-2 j beta d))-->  Gamma_port

and that is closed-form algebra.  Running the FIT solver to produce a truth
column would make the truth depend on the instrument it is meant to grade, and
would cost seconds of wall clock for no information.  Runtime is a few tens of
milliseconds.

Usage::

    python tools/host/microstrip_load_prereg_numbers.py          # human tables
    python tools/host/microstrip_load_prereg_numbers.py --json   # one JSON object
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
import random
import re
import sys
from pathlib import Path

# WHY numpy for one solve and nothing else: table 8 asks what a wrong beta does
# to a 2-amplitude LINEAR least-squares fit (a design matrix of two complex
# exponentials), and hand-rolling that solve would be a second, un-audited
# implementation of the estimator.  numpy is already a dependency of emfit, so
# nothing new is pulled in; every other table stays pure arithmetic.
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    # WHY: the script has to import the repo's own emfit whether it is launched
    # from the repo root or by absolute path from anywhere else, and it must
    # never pick up a pip-installed namesake instead.
    sys.path.insert(0, str(_REPO_ROOT))

from emfit import studies as S  # noqa: E402
from emfit.evolve import cfl_dt  # noqa: E402
from emfit.grid import Grid  # noqa: E402
from emfit.microstrip import Microstrip  # noqa: E402
from emfit.pulse_probe_pairing import Z0_PROVENANCE  # noqa: E402

# ---------------------------------------------------------------------------
# the constants, pulled out of emfit (never typed)
# ---------------------------------------------------------------------------
# WHY a Microstrip built from the study's own MS_* constants: the closed form
# (Hammerstad-Jensen, zero strip thickness) is the project's primary analytic
# Z0, and building it from the study's constants means the pre-registration
# cannot quote a line the study does not actually mesh.
LINE = Microstrip(w=S.MS_W, h=S.MS_H, eps_r=S.MS_EPS_R)
EPS_EFF = LINE.eps_eff            # emfit.microstrip.z0_eps_eff(...)[1]
Z0_HJ = LINE.z0                   # emfit.microstrip.z0_eps_eff(...)[0], t = 0

# WHY f0 comes from the study and not from a literal: a microstrip run is never
# analysed at f_target, it is analysed at the DFT bin nearest it, and
# emfit.studies.snapped_tone is the ONE home of that rule.  Its input dt is the
# mesh's own CFL step, so the tone has to be re-derived the same way here or it
# would be a second, drifting copy of the same number.
_CELL = S.MS_H / S.MS_N_SUB
_GRID = Grid.uniform(
    S.MS_N_PML + S.MS_N_REF + S.MS_N_LINE,            # nx
    2 * S.MS_N_PML + S.MS_N_STRIP + 2 * S.MS_N_CLEAN,  # ny
    S.MS_N_SUB + S.MS_N_AIR + S.MS_N_TOP,              # nz
    (S.MS_N_PML + S.MS_N_REF + S.MS_N_LINE) * _CELL,
    (2 * S.MS_N_PML + S.MS_N_STRIP + 2 * S.MS_N_CLEAN) * _CELL,
    (S.MS_N_SUB + S.MS_N_AIR + S.MS_N_TOP) * _CELL,
)
_DT = cfl_dt(_GRID)
F0, _N_WARM, _N_ACC = S.snapped_tone(_DT, S.MS_NSTEPS, 0, S.MS_F_TARGET)
OMEGA = 2.0 * math.pi * F0
BETA = LINE.beta(F0)              # emfit.microstrip.Microstrip.beta
F_TARGET = S.MS_F_TARGET
BETA_AT_TARGET = LINE.beta(F_TARGET)


def _qs_n200() -> tuple[float, str]:
    """Quasistatic ladder rung n = 200 [ohm], parsed out of emfit's own record.

    WHY parsed and not computed: that number is a banked *solver* result (a 2-D
    Laplace ladder at rungs n = 100/200/400/800), and reproducing it means
    building a 200-cell cross-section and solving a sparse Laplace problem --
    a solve, not arithmetic, and outside a truth column that must stay under
    3 s.  emfit.pulse_probe_pairing carries the ladder (values and provenance)
    as a module constant, so the number is read out of emfit rather than typed
    here; nothing in this script invents it.
    """
    match = re.search(
        r"n=100/200/400/800\s*->\s*([0-9.]+)/([0-9.]+)/([0-9.]+)/([0-9.]+)",
        Z0_PROVENANCE,
    )
    if not match:
        raise SystemExit(
            "NOT FOUND: could not read the n=200 ladder rung out of "
            "emfit.pulse_probe_pairing.Z0_PROVENANCE"
        )
    return float(match.group(2)), Z0_PROVENANCE


Z0_QS, Z0_QS_PROVENANCE = _qs_n200()

# WHY min/max rather than an error bar: the two bracket ends are two different
# WAYS of getting Z0 (a closed form and an independent static solver), not two
# samples of one estimator, so the interval they span is an ignorance bracket.
Z0_LO, Z0_LO_TAG = (Z0_QS, "quasistatic ladder n=200") if Z0_QS < Z0_HJ else (
    Z0_HJ, "Hammerstad-Jensen closed form")
Z0_HI, Z0_HI_TAG = (Z0_HJ, "Hammerstad-Jensen closed form") if Z0_QS < Z0_HJ else (
    Z0_QS, "quasistatic ladder n=200")
Z0_BRACKET = ((Z0_LO, Z0_LO_TAG), (Z0_HI, Z0_HI_TAG))

# ---------------------------------------------------------------------------
# geometry: fixed by the pre-registration, cross-checked against emfit
# ---------------------------------------------------------------------------
H = S.MS_H
W = S.MS_W
EPS_R = S.MS_EPS_R
CELL = H / S.MS_N_SUB
N_SUB = S.MS_N_SUB
IX_PORT = S.MS_N_PML + S.MS_N_REF          # node layer of the port plane
X_PORT = IX_PORT * CELL
X_FIRST, X_LAST = S.MS_X_FIRST, S.MS_X_LAST
N_STATIONS = S.MS_N_STATIONS
DEEMBED_DISTANCE = 7.2e-3                  # 18 cells; declared, no emfit constant
LOAD_COLUMNS = (55, 54, 53)
LOAD_COLUMNS_MM = (22.0, 21.6, 21.2)       # the values the pre-registration names

# WHY an assertion and not a comment: if a future edit moves an MS_* constant,
# the pre-registration's typed geometry silently stops describing the mesh the
# study builds, and every table below would be about a different line.
_GEOMETRY_CHECKS = (
    ("h", H, 1.6e-3),
    ("w", W, 3.2e-3),
    ("eps_r", EPS_R, 4.4),
    ("cell = h/4", CELL, 0.4e-3),
    ("ix_port", IX_PORT, 8),
    ("x_port", X_PORT, 3.2e-3),
    ("x_first", X_FIRST, 10.4e-3),
    ("x_last", X_LAST, 20.0e-3),
    ("n_stations", N_STATIONS, 9),
)
for _name, _got, _want in _GEOMETRY_CHECKS:
    if not abs(float(_got) - float(_want)) <= 1e-15 * max(abs(float(_want)), 1.0):
        raise SystemExit(
            f"GEOMETRY MISMATCH: emfit says {_name} = {_got!r}, the "
            f"pre-registration says {_want!r}"
        )
for _n, _mm in zip(LOAD_COLUMNS, LOAD_COLUMNS_MM):
    if abs(_n * CELL - _mm * 1e-3) > 1e-15:
        raise SystemExit(
            f"GEOMETRY MISMATCH: load column N={_n} is x={_n * CELL!r} m, "
            f"the pre-registration says {_mm} mm"
        )

# The distance the truth model de-embeds over: port plane -> load column.
D_LOAD = {n: n * CELL - X_PORT for n in LOAD_COLUMNS}
D_N55 = D_LOAD[LOAD_COLUMNS[0]]

# ---------------------------------------------------------------------------
# the truth model
# ---------------------------------------------------------------------------
# WHY Gamma_load = Z_e/(Z_e + 2 Z0): the element sits in series in a line of
# impedance Z0, so the wave arriving at it sees Z_e against the two Z0 arms on
# either side of the junction; that is the textbook series-load reflection and
# it reduces to r/(r+2) for a real Z_e = R.
# WHY Y_e = 1/R + j/X_cut: the cut's own capacitance is in PARALLEL with the
# resistor (the strip is interrupted, so the gap capacitance straddles the same
# element), and admittances of parallel elements add.  X_cut = infinity is the
# ideal resistor the check is defined against.
def gamma_series_r(r_ohm: float, z0: float, x_cut: float | None) -> complex:
    if x_cut is None:
        z_e = complex(r_ohm, 0.0)
    else:
        z_e = 1.0 / (1.0 / r_ohm + 1j / x_cut)
    return z_e / (z_e + 2.0 * z0)


# WHY Gamma_port = Gamma_load * exp(-2 j beta d): the load sits d metres past
# the port plane, so its reflection is rotated back by the round trip 2 beta d
# on its way to the plane the instrument measures at.  No loss term, no
# dispersion: this is the lossless quasi-static line the checks are defined on.
def deembed(gamma_load: complex, d: float) -> complex:
    return gamma_load * cmath.exp(-2j * BETA * d)


# WHY -(Y Z0)/(2 + Y Z0): the S11 of a shunt admittance across a matched
# through-line; the 2 in the denominator is the two Z0 arms the shunt bridges.
def gamma_shunt(z0: float, cap: float) -> complex:
    yz = 1j * OMEGA * cap * z0
    return -yz / (2.0 + yz)


# WHY C is chosen from omega*C*Z0_HJ = 100 EXACTLY: that makes the lever of the
# check a pure number, so at the primary Z0 the load is independent of which
# bracket end is believed and any movement across the bracket is the check's
# Z0 sensitivity, not a choice of C.
C_SHUNT = 100.0 / (OMEGA * Z0_HJ)


# ---------------------------------------------------------------------------
# small angle helpers
# ---------------------------------------------------------------------------
def _deg(x: float) -> float:
    return math.degrees(x)


def _wrap180(x: float) -> float:
    """Map an angle in degrees to (-180, 180].

    WHY: a phase difference has to be read the short way round, otherwise a
    rotation that just passed 180 deg reports as nearly -360 deg and every
    "deviation" in this script would be nonsense.
    """
    return (x + 180.0) % 360.0 - 180.0


def _mod360(x: float) -> float:
    return x % 360.0


# ---------------------------------------------------------------------------
# TABLE 1 - the de-embed rotation
# ---------------------------------------------------------------------------
IDEAL_SERIES_PHASE = _wrap180(-_deg(2.0 * BETA * D_N55))   # Gamma_load = +1/3


def table1() -> list[dict]:
    rows = []
    for n in LOAD_COLUMNS:
        d = D_LOAD[n]
        two_bd = 2.0 * BETA * d
        g_series = 1.0 / 3.0                          # R = Z0 => r = 1
        g_short = -1.0 + 0.0j                         # Gamma_load = -1
        gp_series = deembed(g_series + 0.0j, d)
        gp_short = deembed(g_short, d)
        zin_short = (1.0 + gp_short) / (1.0 - gp_short)
        rows.append({
            "N": n,
            "x_load_mm": n * CELL * 1e3,
            "d_mm": d * 1e3,
            "two_beta_d_rad": two_bd,
            "two_beta_d_deg": _deg(two_bd),
            "two_beta_d_mod360_deg": _mod360(_deg(two_bd)),
            "deembed_phase_deg": _deg(-2.0 * BETA * d),
            "deembed_phase_mod360_deg": _mod360(_deg(-2.0 * BETA * d)),
            "series_gamma_load": g_series,
            "series_gamma_port_abs": abs(gp_series),
            "series_gamma_port_phase_deg": _wrap180(_deg(cmath.phase(gp_series))),
            "short_gamma_load": -1.0,
            "short_gamma_port_abs": abs(gp_short),
            "short_gamma_port_phase_deg": _wrap180(_deg(cmath.phase(gp_short))),
            "short_zin_over_z0_re": zin_short.real,
            "short_zin_over_z0_im": zin_short.imag,
            "short_witness": "+j" if zin_short.imag > 0 else "-j",
        })
    return rows


# ---------------------------------------------------------------------------
# TABLES 2 and 3 - the two series checks M and Q
# ---------------------------------------------------------------------------
X_CUTS = (("inf", None), ("300", 300.0), ("200", 200.0))


def series_check(r_ohm: float, ideal_mag: float, ideal_phase_deg: float) -> dict:
    rows = []
    for z0, tag in Z0_BRACKET:
        for x_tag, x_cut in X_CUTS:
            g_load = gamma_series_r(r_ohm, z0, x_cut)
            g_port = deembed(g_load, D_N55)
            rows.append({
                "z0_ohm": z0,
                "z0_tag": tag,
                "x_cut_ohm": x_tag,
                "r_over_z0": r_ohm / z0,
                "gamma_load_abs": abs(g_load),
                "gamma_load_phase_deg": _wrap180(_deg(cmath.phase(g_load))),
                "gamma_port_abs": abs(g_port),
                "gamma_port_phase_deg": _wrap180(_deg(cmath.phase(g_port))),
            })

    # WHY the bracket carries the identity of the row that attains each end: an
    # extreme without its row is not auditable, and the pre-registration has to
    # name WHICH bracket end and WHICH X_cut the quoted number belongs to.
    mag_lo_row = min(rows, key=lambda r: r["gamma_port_abs"])
    mag_hi_row = max(rows, key=lambda r: r["gamma_port_abs"])
    ph_lo_row = min(rows, key=lambda r: _wrap180(r["gamma_port_phase_deg"] - ideal_phase_deg))
    ph_hi_row = max(rows, key=lambda r: _wrap180(r["gamma_port_phase_deg"] - ideal_phase_deg))
    ph_lo = _wrap180(ph_lo_row["gamma_port_phase_deg"] - ideal_phase_deg)
    ph_hi = _wrap180(ph_hi_row["gamma_port_phase_deg"] - ideal_phase_deg)

    return {
        "r_ohm": r_ohm,
        "ideal_mag": ideal_mag,
        "ideal_phase_deg": ideal_phase_deg,
        "rows": rows,
        "mag_min": mag_lo_row["gamma_port_abs"],
        "mag_max": mag_hi_row["gamma_port_abs"],
        "mag_min_row": {"z0_ohm": mag_lo_row["z0_ohm"], "x_cut_ohm": mag_lo_row["x_cut_ohm"]},
        "mag_max_row": {"z0_ohm": mag_hi_row["z0_ohm"], "x_cut_ohm": mag_hi_row["x_cut_ohm"]},
        "mag_min_dev_from_ideal": mag_lo_row["gamma_port_abs"] - ideal_mag,
        "mag_max_dev_from_ideal": mag_hi_row["gamma_port_abs"] - ideal_mag,
        "mag_min_dev_pct": 100.0 * (mag_lo_row["gamma_port_abs"] - ideal_mag) / ideal_mag,
        "mag_max_dev_pct": 100.0 * (mag_hi_row["gamma_port_abs"] - ideal_mag) / ideal_mag,
        "phase_min": ph_lo_row["gamma_port_phase_deg"],
        "phase_max": ph_hi_row["gamma_port_phase_deg"],
        "phase_min_dev_from_ideal_deg": ph_lo,
        "phase_max_dev_from_ideal_deg": ph_hi,
        "phase_min_row": {"z0_ohm": ph_lo_row["z0_ohm"], "x_cut_ohm": ph_lo_row["x_cut_ohm"]},
        "phase_max_row": {"z0_ohm": ph_hi_row["z0_ohm"], "x_cut_ohm": ph_hi_row["x_cut_ohm"]},
    }


# ---------------------------------------------------------------------------
# TABLE 4 - the shunt check S
# ---------------------------------------------------------------------------
def shunt_check() -> dict:
    rows = []
    for z0, tag in Z0_BRACKET:
        g_load = gamma_shunt(z0, C_SHUNT)
        g_port = deembed(g_load, D_N55)
        rows.append({
            "z0_ohm": z0,
            "z0_tag": tag,
            "omega_c_z0": OMEGA * C_SHUNT * z0,
            "gamma_load_abs": abs(g_load),
            "gamma_load_phase_deg": _wrap180(_deg(cmath.phase(g_load))),
            "gamma_port_abs": abs(g_port),
            "gamma_port_phase_deg": _wrap180(_deg(cmath.phase(g_port))),
        })
    return {
        "capacitance_pf": C_SHUNT * 1e12,
        "rows": rows,
        "mag_min": min(r["gamma_port_abs"] for r in rows),
        "mag_max": max(r["gamma_port_abs"] for r in rows),
        "mag_spread": max(r["gamma_port_abs"] for r in rows) - min(r["gamma_port_abs"] for r in rows),
        "phase_min": min(r["gamma_port_phase_deg"] for r in rows),
        "phase_max": max(r["gamma_port_phase_deg"] for r in rows),
        "phase_spread_deg": max(r["gamma_port_phase_deg"] for r in rows)
        - min(r["gamma_port_phase_deg"] for r in rows),
    }


# ---------------------------------------------------------------------------
# TABLE 5 - sensitivities
# ---------------------------------------------------------------------------
# WHY the C_cut sensitivity is quoted about a "few hundred ohms" reactance: that
# is the only statement the Load semantics make about the cut's capacitance, so
# X_cut = 300 ohm at f0 is the nominal the derivative is taken at, and the
# nominal capacitance it implies is printed beside it.
X_CUT_NOMINAL = 300.0
C_CUT_NOMINAL = 1.0 / (OMEGA * X_CUT_NOMINAL)
DC_CUT = 10e-15


def _sensitivities() -> dict:
    out = {}

    def z0_pair(builder):
        base = builder(Z0_HJ)
        bumped = builder(Z0_HJ * 1.01)
        return {
            "gamma_abs_base": abs(base),
            "gamma_abs_per_1pct_rel_pct": 100.0 * (abs(bumped) / abs(base) - 1.0),
            "gamma_abs_per_1pct_abs": abs(bumped) - abs(base),
            "phase_per_ohm_deg": _wrap180(_deg(cmath.phase(bumped)) - _deg(cmath.phase(base)))
            / (0.01 * Z0_HJ),
            "phase_base_deg": _wrap180(_deg(cmath.phase(base))),
        }

    def cap_pair(builder):
        base = builder(C_CUT_NOMINAL)
        bumped = builder(C_CUT_NOMINAL + DC_CUT)
        return {
            "gamma_abs_per_10fF_rel_pct": 100.0 * (abs(bumped) / abs(base) - 1.0),
            "gamma_abs_per_10fF_abs": abs(bumped) - abs(base),
            "phase_per_10fF_deg": _wrap180(
                _deg(cmath.phase(bumped)) - _deg(cmath.phase(base))),
        }

    out["M"] = dict(
        description="series R = Z0_HJ, ideal resistor (X_cut = inf)",
        **z0_pair(lambda z: deembed(gamma_series_r(Z0_HJ, z, None), D_N55)),
        **cap_pair(lambda c: deembed(
            gamma_series_r(Z0_HJ, Z0_HJ, 1.0 / (OMEGA * c)), D_N55)),
    )
    out["Q"] = dict(
        description="series R = Z0_HJ/2, ideal resistor (X_cut = inf)",
        **z0_pair(lambda z: deembed(gamma_series_r(0.5 * Z0_HJ, z, None), D_N55)),
        **cap_pair(lambda c: deembed(
            gamma_series_r(0.5 * Z0_HJ, Z0_HJ, 1.0 / (OMEGA * c)), D_N55)),
    )
    # WHY S has no C_cut column: its capacitance IS the lever (chosen so that
    # omega C Z0 = 100), so a "what if the cut's C were wrong" sensitivity would
    # be asking about the definition of the check, not about the instrument.
    out["S"] = dict(
        description="shunt C with omega*C*Z0_HJ = 100 exactly",
        **z0_pair(lambda z: deembed(gamma_shunt(z, C_SHUNT), D_N55)),
    )
    out["nominal_cut_capacitance_pf"] = C_CUT_NOMINAL * 1e12
    out["nominal_cut_reactance_ohm"] = X_CUT_NOMINAL
    return out


# ---------------------------------------------------------------------------
# LEGACY NOTICE - marks the PRE-RULING material
# ---------------------------------------------------------------------------
# WHY this notice is ONE constant emitted in two places: the table-6 block and the
# per-load scenario-verdict summary at the foot of the output are the same
# pre-ruling material, and a single copy of the wording is the only way the two
# labels cannot drift apart.  Nothing under this notice is deleted or recomputed:
# the numbers stay exactly as they were, because the numeric record has to stay
# continuous; the label alone records that the ruling superseded them.
LEGACY_NOTICE = (
    "LEGACY -- SUPERSEDED BY THE TE RULING.",
    "  These numbers were computed before the 2026-12-10 theory-engineer ruling;",
    "  they answer the analytic-confirmation question (a 1 percent / 3 degree",
    "  claim) that the ruling CLOSED.  They are retained only so the numeric",
    "  record stays continuous, and they are NOT part of any tolerance, verdict",
    "  or freeze condition.",
)


# ---------------------------------------------------------------------------
# TABLE 6 - instrument-derived tolerances  [LEGACY, see LEGACY_NOTICE]
# ---------------------------------------------------------------------------
F_P_CANDIDATES = (0.0038, 0.0075)
DELTA_BETA_CANDIDATES = (("0", 0.0), ("0.033*beta", 0.033 * BETA))
CLAIM_MAG_PCT = 1.0
CLAIM_PHASE_DEG = 3.0


def _width_pct(check: str, brackets: dict) -> float:
    """The check's own truth-bracket width as a percentage of its predicted level.

    WHY referred to a predicted level per check: a bracket width is only a
    "1 % question" relative to something.  For M and Q that something is the
    ideal value the check is designed to reproduce (1/3 and 0.2).  For S the
    truth is not zero but a near-total reflection (~1), so the level is the
    mean of its two ends -- quoting its width against 0 would divide by nothing.
    """
    if check in ("M", "Q"):
        ideal = brackets[check]["ideal_mag"]
        return 100.0 * (brackets[check]["mag_max"] - brackets[check]["mag_min"]) / ideal
    lo, hi = brackets["S"]["mag_min"], brackets["S"]["mag_max"]
    return 100.0 * (hi - lo) / (0.5 * (hi + lo))


def table6(brackets: dict) -> dict:
    scenarios = []
    for f_p in F_P_CANDIDATES:
        # WHY max(0.01, 3 F_P): 3 sigma of the production spread, floored at the
        # 1 % the check is meant to demonstrate -- a tolerance below the claim
        # cannot test the claim, it would just inherit it.
        t_m_pct = 100.0 * max(0.01, 3.0 * f_p)
        for db_tag, d_beta in DELTA_BETA_CANDIDATES:
            # WHY (360/pi) d Delta_beta: the de-embed rotates by 2 beta d, so an
            # uncertainty in beta enters doubled; degrees(2 d Delta_beta) is the
            # same expression.  d is the N = 55 de-embed distance because that
            # is the longest one the pre-registration can use.
            t_phi = max(3.0, _deg(2.0 * D_N55 * d_beta))
            checks = {}
            for name in ("M", "Q", "S"):
                width_m_pct = _width_pct(name, brackets)
                width_phi_deg = (brackets[name]["phase_max"] - brackets[name]["phase_min"])
                exceeds_mag_claim = t_m_pct > CLAIM_MAG_PCT
                exceeds_phase_claim = t_phi > CLAIM_PHASE_DEG
                # WHY this rule: a tolerance larger than the accuracy being
                # claimed cannot distinguish a correct model from a wrong one at
                # that accuracy, so the check is unresolved AT THE FLOOR -- not
                # because the measurement failed, but because it could not have
                # failed.  Only a tolerance inside the claim is passable.
                verdict = ("UNRESOLVED_AT_FLOOR"
                           if (exceeds_mag_claim or exceeds_phase_claim)
                           else "PASSABLE_AT_CLAIM")
                checks[name] = {
                    "truth_bracket_width_pct": width_m_pct,
                    "truth_bracket_width_deg": width_phi_deg,
                    "t_m_gt_truth_width": t_m_pct > width_m_pct,
                    "t_m_gt_1pct": t_m_pct > CLAIM_MAG_PCT,
                    "t_phi_gt_truth_width": t_phi > width_phi_deg,
                    "t_phi_gt_3deg": t_phi > CLAIM_PHASE_DEG,
                    "verdict": verdict,
                }
            scenarios.append({
                "f_p": f_p,
                "t_m_pct": t_m_pct,
                "delta_beta_tag": db_tag,
                "delta_beta_per_m": d_beta,
                "t_phi_deg": t_phi,
                "checks": checks,
            })
    return {"scenarios": scenarios, "claim_mag_pct": CLAIM_MAG_PCT,
            "claim_phase_deg": CLAIM_PHASE_DEG}


# ---------------------------------------------------------------------------
# TABLE 7 - the lever arm: WHICH distance multiplies a beta error
# ---------------------------------------------------------------------------
# WHY the station centroid is the lever of the GRADED comparison: the estimator
# fits two counter-rotating exponentials across the station window and reports
# Gamma at the window's middle, so the rotation that carries that estimate to
# the load column is exp(+2 j beta (x_load - x_c)).  The port plane is a further
# x_c - x_port away and takes no part in the fit: grading there instead is
# ALGEBRAICALLY THE SAME COMPARISON, because with the same beta on both sides the
# factor exp(-2 j beta d) multiplies the measurement and the prediction alike and
# therefore cancels in their ratio.  So a beta error enters the graded phase
# through two candidate levers of different length -- 2 (x_load - x_c) for the
# graded comparison, 2 d for the table-1 de-embed -- and quoting the wrong one
# overstates the sensitivity by d / (x_load - x_c).
STATION_X = tuple(
    X_FIRST + i * (X_LAST - X_FIRST) / (N_STATIONS - 1) for i in range(N_STATIONS)
)
X_C = sum(STATION_X) / len(STATION_X)          # station centroid, 15.2 mm
X_LOAD = LOAD_COLUMNS[0] * CELL                # 22.0 mm, the N = 55 column
LEVER_FIT_TO_LOAD = X_LOAD - X_C               # 6.8 mm  -- the graded lever
LEVER_PORT_TO_LOAD = D_N55                     # 18.8 mm -- the table-1 lever
LEVERS = (
    ("fit_to_load", LEVER_FIT_TO_LOAD,
     "station centroid -> load column (the graded lever)"),
    ("port_to_load", LEVER_PORT_TO_LOAD,
     "port plane -> load column (the table-1 de-embed lever)"),
)

# WHY the last ladder rung is not a round number: the measured engine/model beta
# ratio recorded in the evidence file is 1.0455616..., i.e. delta = 0.045562 is
# the delta that evidence actually implies.  It is carried in both ladders so the
# tables can be read at the size of the discrepancy that was observed.
DELTA_LADDER_LEVER = (0.001, 0.003, 0.01, 0.03, 0.045562)

# WHY these two numbers are TYPED with a provenance string: they are a CITED
# measurement (the reported beta of a completed build), not something this file
# can recompute -- recomputing it would mean running the study.  Everything else
# in table 7 is arithmetic on the constants above.
BETA_ENGINE_CITED = 240.827412                 # rad/m, as reported
BETA_MODEL_CITED = 230.332850                  # rad/m, as reported
BETA_CITED_SOURCE = "evidence/termination/build_A_p51_n9600.json"


def _common_beta_cancellation(n_samples: int = 64,
                             seed: int = 20240501) -> tuple[float, tuple]:
    """Max |ratio_port - ratio_load| over random loads and two different betas.

    WHY a numerical check and not just the algebra: the claim that the port-plane
    and load-plane gradings are the same comparison is the whole reason table 7
    exists, and it is cheap to prove on data.  Two DIFFERENT betas are tried
    because the identity has to hold for whatever beta the engine supplies, not
    for the one this file happens to compute.
    """
    rng = random.Random(seed)
    betas = (BETA, 0.98 * BETA)
    worst = 0.0
    for _ in range(n_samples):
        g_meas = complex(rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0))
        g_pred = complex(rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0))
        if abs(g_pred) < 1e-3 or abs(g_meas) < 1e-3:
            continue
        g_meas /= max(1.0, abs(g_meas))        # keep |Gamma| <= 1
        g_pred /= max(1.0, abs(g_pred))
        for beta in betas:
            # the measured datum sits at the station centroid, the prediction at
            # the load column; both are rotated to the PORT plane with the SAME
            # beta, which is the only assumption the identity needs.
            meas_port = g_meas * cmath.exp(-2j * beta * (X_C - X_PORT))
            pred_port = g_pred * cmath.exp(-2j * beta * (X_LOAD - X_PORT))
            ratio_port = meas_port / pred_port
            # the same comparison done at the LOAD plane, where beta never enters
            ratio_load = (g_meas * cmath.exp(+2j * beta * LEVER_FIT_TO_LOAD)) / g_pred
            worst = max(worst, abs(ratio_port - ratio_load))
    return worst, betas


def table7() -> dict:
    worst, betas = _common_beta_cancellation()
    rows = []
    for delta in DELTA_LADDER_LEVER:
        rows.append({
            "delta_fraction": delta,
            "delta_percent": 100.0 * delta,
            "plane_rotation_deg": {
                tag: _deg(2.0 * lever * delta * BETA) for tag, lever, _d in LEVERS
            },
        })
    ratio = BETA_ENGINE_CITED / BETA_MODEL_CITED
    return {
        "x_port_m": X_PORT,
        "x_c_m": X_C,
        "x_load_m": X_LOAD,
        "d_m": D_N55,
        "station_x_m": list(STATION_X),
        "levers": {
            tag: {
                "L_m": lever,
                "L_mm": lever * 1e3,
                "two_L_m": 2.0 * lever,
                "two_L_mm": 2.0 * lever * 1e3,
                "description": desc,
            } for tag, lever, desc in LEVERS
        },
        "delta_ladder": rows,
        "common_beta_cancels_port_vs_load": worst < 1e-12,
        "common_beta_max_abs_deviation": worst,
        "common_beta_check": {
            "n_samples": 64,
            "seed": 20240501,
            "betas_rad_per_m": list(betas),
            "statistic": "max over samples and betas of |meas/pred at the port plane "
                         "- meas/pred at the load plane|",
        },
        "cited_beta_engine": {
            "beta_engine_rad_per_m": BETA_ENGINE_CITED,
            "beta_model_rad_per_m": BETA_MODEL_CITED,
            "beta_engine_over_model_measured": ratio,
            "delta_implied_fraction": ratio - 1.0,
            "two_d_beta_engine_deg": _deg(2.0 * D_N55 * BETA_ENGINE_CITED),
            "two_d_beta_engine_mod360_deg": _mod360(_deg(2.0 * D_N55 * BETA_ENGINE_CITED)),
            "two_d_beta_model_deg": _deg(2.0 * D_N55 * BETA_MODEL_CITED),
            "two_d_beta_model_mod360_deg": _mod360(_deg(2.0 * D_N55 * BETA_MODEL_CITED)),
            "two_d_delta_beta_deg": _deg(
                2.0 * D_N55 * (BETA_ENGINE_CITED - BETA_MODEL_CITED)),
            "two_d_delta_beta_fit_lever_deg": _deg(
                2.0 * LEVER_FIT_TO_LOAD * (BETA_ENGINE_CITED - BETA_MODEL_CITED)),
            "status": "CITED from " + BETA_CITED_SOURCE + "; NOT recomputed here",
        },
    }


# ---------------------------------------------------------------------------
# TABLE 8 - the estimator's beta-error transfer function (computed, not asserted)
# ---------------------------------------------------------------------------
# WHAT this is: the TRANSFER FUNCTION of the estimator used on the run, not a
# claim about how much a beta error "matters".  Exact 9-station data are built
# with the true beta, the same 2-amplitude linear least squares is re-run at
# beta (1 + delta), and the recovered load-plane Gamma is differenced against the
# truth it came from.  Every entry is therefore a property of the estimator.
# WHY the normalized residual is the useful column: it is computed from the data
# the run actually produced and needs no knowledge of the truth, so it is a
# SENSITIVE IN-RUN DETECTOR of a wrong beta -- if a real fit lands on the
# residual listed at delta = 1 %, the beta in use is off by about 1 %, and that
# is visible before any comparison against the truth column is attempted.
BETA_DELTA_LADDER = (0.0005, 0.001, 0.002, 0.003, 0.005, 0.01, 0.02, 0.03,
                     0.045562, 0.1)
BETA_TRANSFER_CASES = (("M", Z0_HJ), ("Q", 0.5 * Z0_HJ))


def _two_amplitude_fit(u: list[float], v: list[complex],
                      beta_used: float) -> tuple[complex, complex, float]:
    """Solve v = A exp(-j b u) + B exp(+j b u) by linear least squares.

    WHY linear: once beta is FIXED the model is linear in the two amplitudes, so
    the fit is one closed-form least-squares solve with no iteration and no start
    value -- i.e. the recovered B/A is a deterministic function of (data, beta),
    which is exactly what a transfer function has to be.
    """
    design = np.empty((len(u), 2), dtype=complex)
    for column, sign in enumerate((-1.0, +1.0)):
        design[:, column] = [cmath.exp(sign * 1j * beta_used * ui) for ui in u]
    rhs = np.asarray(v, dtype=complex)
    solution, *_ = np.linalg.lstsq(design, rhs, rcond=None)
    amp_a, amp_b = complex(solution[0]), complex(solution[1])
    residual = float(np.linalg.norm(rhs - design @ solution) / np.linalg.norm(rhs))
    return amp_a, amp_b, residual


def _invert_ladder(rows: list[dict], key: str, limit: float) -> dict:
    """Largest delta with |rows[i][key]| <= limit, by LINEAR INTERPOLATION.

    WHY interpolate: the ladder is a coarse sample of a smooth transfer function,
    so the crossing is quoted from the two rungs that bracket it instead of being
    snapped to a rung; the quoted delta then describes the curve, not the ladder's
    spacing.  |error| is used because the sign of the error is not what a
    tolerance bounds.
    """
    method = "linear interpolation in (delta, |error|) between the bracketing rungs"
    if abs(rows[0][key]) > limit:
        return {"delta": None, "method": method,
                "note": "limit already exceeded at the first rung "
                        f"(delta = {rows[0]['delta_fraction']})"}
    previous = rows[0]
    for row in rows[1:]:
        if abs(row[key]) > limit:
            x0, y0 = previous["delta_fraction"], abs(previous[key])
            x1, y1 = row["delta_fraction"], abs(row[key])
            return {"delta": x0 + (limit - y0) * (x1 - x0) / (y1 - y0),
                    "bracketed_by": [x0, x1], "method": method}
        previous = row
    return {"delta": rows[-1]["delta_fraction"], "method": method,
            "note": "stays within the limit over the whole ladder; the quoted "
                    "delta is the top rung, not a crossing"}


def _beta_transfer_case(r_ohm: float) -> dict:
    gamma_truth = gamma_series_r(r_ohm, Z0_HJ, X_CUT_NOMINAL)
    gamma_mid = gamma_truth * cmath.exp(-2j * BETA * LEVER_FIT_TO_LOAD)
    u = [x - X_C for x in STATION_X]
    v = [cmath.exp(-1j * BETA * ui) + gamma_mid * cmath.exp(+1j * BETA * ui)
         for ui in u]
    rows = []
    for delta in BETA_DELTA_LADDER:
        beta_used = BETA * (1.0 + delta)
        amp_a, amp_b, residual = _two_amplitude_fit(u, v, beta_used)
        gamma_mid_rec = amp_b / amp_a
        # WHY +2 j b (x_load - x_c) with the USED beta: the analysis rotates with
        # the beta it believes in, so a wrong beta is applied twice -- once in the
        # fit, once in the rotation -- exactly as it is on a real run.
        gamma_load_rec = gamma_mid_rec * cmath.exp(+2j * beta_used * LEVER_FIT_TO_LOAD)
        rows.append({
            "delta_fraction": delta,
            "delta_percent": 100.0 * delta,
            "beta_used_rad_per_m": beta_used,
            "plane_rotation_deg": _deg(2.0 * LEVER_FIT_TO_LOAD * delta * BETA),
            "recovered_abs_Gamma": abs(gamma_load_rec),
            "abs_error_percent_vs_truth": 100.0 * (abs(gamma_load_rec) - abs(gamma_truth))
                                         / abs(gamma_truth),
            "phase_error_deg_vs_truth": _wrap180(
                _deg(cmath.phase(gamma_load_rec) - cmath.phase(gamma_truth))),
            "normalized_residual": residual,
        })
    at_one_percent = next(r for r in rows if r["delta_fraction"] == 0.01)
    return {
        "r_ohm": r_ohm,
        "z0_ohm": Z0_HJ,
        "x_cut_ohm": X_CUT_NOMINAL,
        "truth_abs_Gamma": abs(gamma_truth),
        "truth_phase_deg": _wrap180(_deg(cmath.phase(gamma_truth))),
        "rows": rows,
        "delta_max_for_abs_error_0p1_percent": _invert_ladder(
            rows, "abs_error_percent_vs_truth", 0.1),
        "delta_max_for_phase_error_0p1_deg": _invert_ladder(
            rows, "phase_error_deg_vs_truth", 0.1),
        "normalized_residual_at_delta_0p01": at_one_percent["normalized_residual"],
    }


def table8() -> dict:
    return {
        "station_u_mm": [(x - X_C) * 1e3 for x in STATION_X],
        "beta_rad_per_m": BETA,
        "lever_mm": LEVER_FIT_TO_LOAD * 1e3,
        "cases": {name: _beta_transfer_case(r) for name, r in BETA_TRANSFER_CASES},
        "reading": "this is the ESTIMATOR'S BETA-ERROR TRANSFER FUNCTION; the "
                   "normalized residual is a sensitive in-run detector of a wrong beta",
    }


# ---------------------------------------------------------------------------
# TABLE 9 - full-model predictions for the declared wrong models
# ---------------------------------------------------------------------------
# WHY the full model in every row, series cut capacitance included: a wrong-model
# separation quoted against an IDEAL-RESISTOR shortcut would be a separation from
# a model nobody fits.  Every series variant below carries C_cut (X_cut over the
# full {inf, 300, 200} set) so the comparison is full model against full model.
# WHY the range and not the nominal centre: truth and wrong model are each known
# only to a bracket (Z0 by two independent routes, X_cut by a "few hundred ohms"
# statement), so the honest discriminator is whether the two RANGES overlap.  The
# separation is therefore the MINIMUM over all (truth, wrong) pairs of the two
# brackets -- if that minimum sits below the tolerances, some admissible pair of
# truth and wrong model is indistinguishable whatever the centres say.
# WHY the rule "separation > 2T": T is the PER-HYPOTHESIS uncertainty RADIUS, so
# two hypotheses are told apart when their radii do not overlap, i.e. when the
# separation exceeds the SUM of the two radii = 2T.  The pairwise-contrast
# alternative (each hypothesis against a shared reference) is NOT used here
# because it drags a third model into a two-hypothesis decision, and mixing the
# two rules would make the same number resolved under one and unresolved under
# the other.  Magnitude and phase are graded SEPARATELY and no overall label is
# issued: they are independent channels with independent tolerances.
THRESHOLDS_MAG_PCT = (1.0, 1.14, 2.25)
THRESHOLDS_PHI_DEG = (3.0, 5.0, 10.0, 16.375)
X_CUT_SERIES_ONLY = X_CUTS[1:]                  # (300, 200); inf would mean present
NO_CUT = (("n/a", None),)                       # model has no series cut to sweep
X_SERIES_SHUNT_CHECK = 1.0 / (OMEGA * C_SHUNT)  # = Z0_HJ/100 = 0.48685768 ohm


def _gamma_of_z(z_e: complex, z0: float) -> complex:
    return z_e / (z_e + 2.0 * z0)


def _gamma_shunt_r(r_ohm: float, z0: float) -> complex:
    z = 1.0 / (1.0 / r_ohm + 1.0 / z0)
    return (z - z0) / (z + z0)


def _gamma_series_c(x_ohm: float, z0: float) -> complex:
    z_s = -1j * x_ohm
    return z_s / (z_s + 2.0 * z0)


def _model_rows(builder, x_cuts) -> list[dict]:
    rows = []
    for z0, tag in Z0_BRACKET:
        for x_tag, x_cut in x_cuts:
            g = builder(z0, x_cut)
            rows.append({
                "z0_ohm": z0,
                "z0_tag": tag,
                "x_cut_ohm": x_tag,
                "gamma_abs": abs(g),
                "gamma_phase_deg": _wrap180(_deg(cmath.phase(g))),
            })
    return rows


def _range_block(rows: list[dict]) -> dict:
    return {
        "abs_Gamma_min": min(r["gamma_abs"] for r in rows),
        "abs_Gamma_max": max(r["gamma_abs"] for r in rows),
        "phase_deg_min": min(r["gamma_phase_deg"] for r in rows),
        "phase_deg_max": max(r["gamma_phase_deg"] for r in rows),
        "n_points": len(rows),
        "rows": rows,
    }


def _separations(truth_rows: list[dict], wrong_rows: list[dict]) -> dict:
    """MINIMUM separation over all (truth, wrong) range pairs.

    WHY the minimum and not centre-to-centre: both models are brackets, so the
    worst admissible pair is what decides whether the check can discriminate; a
    centre-to-centre number would be optimistic by half the bracket widths.
    """
    return {
        "mag_separation_percent": min(
            100.0 * abs(w["gamma_abs"] - t["gamma_abs"]) / t["gamma_abs"]
            for t in truth_rows for w in wrong_rows),
        "phase_separation_deg": min(
            abs(_wrap180(w["gamma_phase_deg"] - t["gamma_phase_deg"]))
            for t in truth_rows for w in wrong_rows),
    }


def _verdict_rows(separation: float, thresholds) -> list[dict]:
    return [{
        "T": t,
        "2T": 2.0 * t,
        "verdict": "RESOLVED" if separation > 2.0 * t else "UNRESOLVED_AT_FLOOR",
    } for t in thresholds]


def _series_variants(r_ohm: float) -> list[tuple]:
    return [
        ("W1_element_absent",
         "series element missing, bare cut only: Z_e = -j X_cut",
         lambda z0, x: _gamma_of_z(-1j * x, z0), X_CUT_SERIES_ONLY),
        ("W1b_perfect_open",
         "series element missing entirely: Z_e = inf, Gamma_load = +1 exactly",
         lambda z0, x: complex(1.0, 0.0), NO_CUT),
        ("W2_transposed",
         "same resistance applied as a SHUNT element: Z = 1/(1/R + 1/Z0)",
         lambda z0, x: _gamma_shunt_r(r_ohm, z0), NO_CUT),
        ("W3_value_off_R_x2",
         "R doubled, series, with the cut capacitance",
         lambda z0, x: gamma_series_r(2.0 * r_ohm, z0, x), X_CUTS),
        ("W3_value_off_R_half",
         "R halved, series, with the cut capacitance",
         lambda z0, x: gamma_series_r(0.5 * r_ohm, z0, x), X_CUTS),
    ]


def _shunt_variants() -> list[tuple]:
    return [
        ("W1_element_absent",
         "element absent = no capacitance at all: the perfect open, Gamma_load = +1",
         lambda z0, x: complex(1.0, 0.0), NO_CUT),
        ("W1b_perfect_open",
         "no capacitance at all: Z_e = inf, Gamma_load = +1 exactly",
         lambda z0, x: complex(1.0, 0.0), NO_CUT),
        ("W2_transposed",
         "capacitance applied as a SERIES element: X = 1/(omega C) = Z0_HJ/100",
         lambda z0, x: _gamma_series_c(X_SERIES_SHUNT_CHECK, z0), NO_CUT),
        ("W3_value_off_C_x2",
         "C doubled (X halved), shunt",
         lambda z0, x: gamma_shunt(z0, 2.0 * C_SHUNT), NO_CUT),
        ("W3_value_off_C_half",
         "C halved (X doubled), shunt",
         lambda z0, x: gamma_shunt(z0, 0.5 * C_SHUNT), NO_CUT),
    ]


def table9(brackets: dict) -> dict:
    # WHY the truth rows are lifted out of tables 2-4 rather than rebuilt: the
    # wrong models must be differenced against the SAME truth the earlier tables
    # print, or the pre-registration would carry two disagreeing truth columns.
    truth_rows = {
        "M": [{"z0_ohm": r["z0_ohm"], "x_cut_ohm": r["x_cut_ohm"],
               "gamma_abs": r["gamma_load_abs"],
               "gamma_phase_deg": r["gamma_load_phase_deg"]}
              for r in brackets["M"]["rows"]],
        "Q": [{"z0_ohm": r["z0_ohm"], "x_cut_ohm": r["x_cut_ohm"],
               "gamma_abs": r["gamma_load_abs"],
               "gamma_phase_deg": r["gamma_load_phase_deg"]}
              for r in brackets["Q"]["rows"]],
        "S": [{"z0_ohm": r["z0_ohm"], "x_cut_ohm": "n/a",
               "gamma_abs": r["gamma_load_abs"],
               "gamma_phase_deg": r["gamma_load_phase_deg"]}
              for r in brackets["S"]["rows"]],
    }
    variant_sets = {
        "M": _series_variants(Z0_HJ),
        "Q": _series_variants(0.5 * Z0_HJ),
        "S": _shunt_variants(),
    }
    cases = {}
    mag_counts = {t: 0 for t in THRESHOLDS_MAG_PCT}
    phi_counts = {t: 0 for t in THRESHOLDS_PHI_DEG}
    n_pairs = 0
    for name in ("M", "Q", "S"):
        truth = truth_rows[name]
        variants = {}
        for key, desc, builder, x_cuts in variant_sets[name]:
            wrong = _model_rows(builder, x_cuts)
            sep = _separations(truth, wrong)
            mag_verdicts = _verdict_rows(sep["mag_separation_percent"], THRESHOLDS_MAG_PCT)
            phi_verdicts = _verdict_rows(sep["phase_separation_deg"], THRESHOLDS_PHI_DEG)
            for verdict_row in mag_verdicts:
                mag_counts[verdict_row["T"]] += verdict_row["verdict"] == "RESOLVED"
            for verdict_row in phi_verdicts:
                phi_counts[verdict_row["T"]] += verdict_row["verdict"] == "RESOLVED"
            n_pairs += 1
            variants[key] = {
                "description": desc,
                **_range_block(wrong),
                **sep,
                "verdict_mag": mag_verdicts,
                "verdict_phase": phi_verdicts,
            }
        cases[name] = {"truth": _range_block(truth), "variants": variants}
    m_w2 = cases["M"]["variants"]["W2_transposed"]
    # WHY the two extra magnitudes beside the MINIMUM separation: the minimum is
    # the discriminator (0 % here - the brackets overlap), but a reader also needs
    # the two numbers that OVERSTATE it, or the 0 % line would look like a bug:
    # the nominal-centre gap (both models at the pre-registration's nominal point,
    # Z0_HJ and X_cut = 300 ohm) and the single most favourable pair in the whole
    # range set.  Only the first of the three is admissible as a verdict.
    m_truth_nominal = next(
        r for r in cases["M"]["truth"]["rows"]
        if r["z0_ohm"] == Z0_HJ and r["x_cut_ohm"] == str(int(X_CUT_NOMINAL)))
    m_w2_nominal = next(r for r in m_w2["rows"] if r["z0_ohm"] == Z0_HJ)
    m_w2_nominal_mag_sep = (100.0
                            * abs(m_w2_nominal["gamma_abs"] - m_truth_nominal["gamma_abs"])
                            / m_truth_nominal["gamma_abs"])
    m_w2_max_pair_mag_sep = max(
        100.0 * abs(w["gamma_abs"] - t["gamma_abs"]) / t["gamma_abs"]
        for t in cases["M"]["truth"]["rows"] for w in m_w2["rows"])
    return {
        "plane": "load plane (Gamma_load); the de-embed rotation is a common factor "
                 "and leaves both separations unchanged",
        "range_set": {
            "z0_ohm": [z0 for z0, _t in Z0_BRACKET],
            "x_cut_ohm_series": [tag for tag, _x in X_CUTS],
            "x_cut_ohm_shunt_variants": "n/a (no series cut in the model)",
        },
        "rule": "RESOLVED if separation > 2T, else UNRESOLVED_AT_FLOOR; T is the "
                "per-hypothesis uncertainty RADIUS and the rule is NON-OVERLAP",
        "thresholds_mag_pct": list(THRESHOLDS_MAG_PCT),
        "thresholds_phase_deg": list(THRESHOLDS_PHI_DEG),
        "cases": cases,
        "verdict_summary": {
            "n_case_variant_pairs": n_pairs,
            "mag_resolved_counts": {f"{t:.2f}": c for t, c in mag_counts.items()},
            "phase_resolved_counts": {f"{t:.3f}": c for t, c in phi_counts.items()},
        },
        "settles_TE_concern": {
            "M_W2_mag_separation_percent": m_w2["mag_separation_percent"],
            "M_W2_mag_separation_percent_nominal_centre": m_w2_nominal_mag_sep,
            "M_W2_mag_separation_percent_worst_pair": m_w2_max_pair_mag_sep,
            "M_W2_mag_brackets_overlap": m_w2["mag_separation_percent"] <= 0.0,
            "M_W2_phase_separation_deg": m_w2["phase_separation_deg"],
            "statement": "M's magnitude is not a W2 (transposed-element) discriminator: "
                         "the admissible brackets OVERLAP, so the guaranteed magnitude "
                         "separation is 0 %; only the nominal-centre gap "
                         f"({m_w2_nominal_mag_sep:.4f} %) and the most favourable single "
                         f"pair ({m_w2_max_pair_mag_sep:.4f} %) exceed the floor, and "
                         "neither is a verdict; M's PHASE is the W2 discriminator",
        },
    }


# ---------------------------------------------------------------------------
# TABLE 10 - the two tolerated uncertainties as explicit FUNCTIONS
# ---------------------------------------------------------------------------
# WHAT this is: tables 6-9 leave T_M and T_phi in prose, which cannot be checked
# against a measurement.  This table states each as a max() of three named terms,
# so a reader can evaluate T at whatever beta uncertainty a run actually achieves.
# WHY nothing new is derived here: every beta-transfer entry is read off table 8's
# OWN rows (the estimator's transfer function) and every constant is computed from
# BETA and the lever already defined above; there is no second implementation of
# the estimator and no new physics.
# WHY the rungs are these five: they are a SUBSET of BETA_DELTA_LADDER, so every
# entry is an exact table-8 row -- no interpolation, no extra solve.
T10_DELTA_RUNGS = (0.0005, 0.001, 0.003, 0.01, 0.045562)

# WHY the floors are ALIASED to the table-6 values rather than re-typed: the
# definition fixes them at 1 % and 3 deg, which are numerically the same two
# numbers, and a second literal copy could drift.  This is a NUMERIC alias only --
# table 6's CLAIM is closed (see LEGACY_NOTICE), while these two floors are live
# parts of the frozen definitions below.
T10_FLOOR_MAG_PCT = CLAIM_MAG_PCT
T10_FLOOR_PHI_DEG = CLAIM_PHASE_DEG

# WHY F_P = 0.0075 carries an explicit "illustrative only": it has no committed
# provenance anywhere in the repository, so a tolerance quoted at that F_P is a
# what-if and must never be mistaken for a frozen number.
T10_F_P_STATUS = {
    0.0038: "READ-ME-NOT: the smaller candidate F_P, kept for comparability",
    0.0075: "UNPROVEN: no committed provenance -> ILLUSTRATIVE ONLY",
}

# WHY degrees(1.0) * 2 * (x_load - x_c) and not a typed 0.77922: the de-embed
# rotation is 2 beta (x_load - x_c), so one rad/m of beta error moves the graded
# phase by exactly this many degrees.  Typing it would be a second copy of beta's
# unit that could silently disagree with the lever.
DEG_PER_RAD_PER_M = math.degrees(1.0) * 2.0 * LEVER_FIT_TO_LOAD


def table10(t8: dict) -> dict:
    """T_M and T_phi as functions of U_beta, evaluated on table 8's own rungs."""
    # WHY the 3 F_P term is formed once: it is the engineering (production-spread)
    # term of the magnitude definition and does not depend on the delta rung,
    # while U_beta and both transfer terms do.
    three_f_p = {f_p: 100.0 * 3.0 * f_p for f_p in F_P_CANDIDATES}

    # WHY _invert_ladder: the same helper table 8 already uses to quote the delta
    # at which a limit is reached; the "what U_beta must beat" question is exactly
    # that inversion, so re-using it keeps one implementation of the crossing.
    must_beat = {}
    for name in ("M", "Q"):
        case_rows = t8["cases"][name]["rows"]
        entries = {
            "u_beta_must_beat_mag_claim": _invert_ladder(
                case_rows, "abs_error_percent_vs_truth", T10_FLOOR_MAG_PCT),
            "u_beta_must_beat_phase_claim": _invert_ladder(
                case_rows, "phase_error_deg_vs_truth", T10_FLOOR_PHI_DEG),
        }
        must_beat[name] = {}
        for key, entry in entries.items():
            must_beat[name][key] = {
                "limit": (T10_FLOOR_MAG_PCT if "mag" in key else T10_FLOOR_PHI_DEG),
                "delta_fraction": entry["delta"],
                "delta_percent": (None if entry["delta"] is None
                                  else 100.0 * entry["delta"]),
                "u_beta_rad_per_m": (None if entry["delta"] is None
                                     else entry["delta"] * BETA),
                "bracketed_by": entry.get("bracketed_by"),
                "method": entry["method"],
                "note": entry.get("note"),
            }

    rows = []
    for name in ("M", "Q"):
        by_delta = {r["delta_fraction"]: r for r in t8["cases"][name]["rows"]}
        for delta in T10_DELTA_RUNGS:
            if delta not in by_delta:
                raise SystemExit(
                    f"TABLE 10 MISMATCH: table 8 has no row at delta_fraction = "
                    f"{delta!r} for case {name}; the table-10 rungs must be a "
                    f"subset of BETA_DELTA_LADDER"
                )
            src = by_delta[delta]
            u_beta = delta * BETA
            # WHY abs(): a tolerance bounds the SIZE of the error, and both
            # table-8 transfer columns are signed.
            mag_term = abs(src["abs_error_percent_vs_truth"])
            phi_term = abs(src["phase_error_deg_vs_truth"])
            port_term_deg = DEG_PER_RAD_PER_M * u_beta
            for f_p in F_P_CANDIDATES:
                rows.append({
                    "load": name,
                    "f_p": f_p,
                    "f_p_status": T10_F_P_STATUS[f_p],
                    "delta_fraction": delta,
                    "delta_percent": 100.0 * delta,
                    "u_beta_rad_per_m": u_beta,
                    "beta_transfer_mag_term_percent": mag_term,
                    "beta_transfer_phase_term_deg": phi_term,
                    "port_plane_term_deg": port_term_deg,
                    "three_f_p_term_percent": three_f_p[f_p],
                    "t_m_percent": max(T10_FLOOR_MAG_PCT, three_f_p[f_p], mag_term),
                    "t_phi_deg": max(T10_FLOOR_PHI_DEG, port_term_deg, phi_term),
                })

    return {
        "deg_per_rad_per_m": DEG_PER_RAD_PER_M,
        "deg_per_rad_per_m_definition":
            "degrees(1.0) * 2 * (x_load - x_c)  [deg per (rad/m)]",
        "beta_rad_per_m": BETA,
        "lever_one_way_m": LEVER_FIT_TO_LOAD,
        "lever_one_way_mm": LEVER_FIT_TO_LOAD * 1e3,
        "lever_2L_mm": 2.0 * LEVER_FIT_TO_LOAD * 1e3,
        "delta_rungs": list(T10_DELTA_RUNGS),
        "f_p_status": {f"{f_p:.4f}": T10_F_P_STATUS[f_p] for f_p in F_P_CANDIDATES},
        "definitions": {
            "u_beta_rad_per_m": "delta_fraction * beta",
            "t_m_percent": "max(1.0, 3*F_P*100.0, abs(dGamma_percent(U_beta)))",
            "t_phi_deg": "max(3.0, deg_per_rad_per_m*U_beta, abs(dPhase_deg(U_beta)))",
            "dGamma_percent_dPhase_deg_source":
                "table8_beta_transfer.cases[load].rows[*] "
                "(abs_error_percent_vs_truth, phase_error_deg_vs_truth)",
            "caption":
                "T_M and T_phi are max() of an engineering floor, a port-plane-floor "
                "term and a beta-transfer term; the beta-transfer term is the reason "
                "T is NOT a function of F_P alone.  These are the frozen definitions "
                "of T for the magnitude and phase channels respectively.",
        },
        "must_beat": must_beat,
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# assembling everything
# ---------------------------------------------------------------------------
def build() -> dict:
    t1 = table1()
    m = series_check(Z0_HJ, 1.0 / 3.0, IDEAL_SERIES_PHASE)
    q = series_check(0.5 * Z0_HJ, 0.2, IDEAL_SERIES_PHASE)
    s = shunt_check()
    brackets = {"M": m, "Q": q, "S": s}
    # WHY table 8 is built once and handed to table 10: table 10 quotes table 8's
    # own transfer entries, so it must consume the SAME rows the reader sees.
    t8 = table8()
    return {
        "constants": {
            "f0_hz": F0,
            "f0_source": "emfit.studies.snapped_tone(dt, MS_NSTEPS, n_warm=0, MS_F_TARGET)",
            "dt_s": _DT,
            "dt_source": "emfit.evolve.cfl_dt(grid) on the study mesh (cell = MS_H/MS_N_SUB)",
            "f_target_hz": F_TARGET,
            "eps_eff": EPS_EFF,
            "eps_eff_source": "emfit.microstrip.Microstrip(w=MS_W, h=MS_H, eps_r=MS_EPS_R).eps_eff "
                              "= emfit.microstrip.z0_eps_eff(w/h, eps_r, t/h=0)[1]",
            "z0_hj_ohm": Z0_HJ,
            "z0_hj_source": "emfit.microstrip.Microstrip(...).z0 = "
                            "emfit.microstrip.z0_eps_eff(w/h, eps_r, t/h=0)[0]",
            "z0_qs_n200_ohm": Z0_QS,
            "z0_qs_n200_source": "parsed from emfit.pulse_probe_pairing.Z0_PROVENANCE",
            "z0_qs_n200_provenance": Z0_QS_PROVENANCE,
            "beta_rad_per_m": BETA,
            "beta_source": "emfit.microstrip.Microstrip.beta(f0) = 2 pi f0 sqrt(eps_eff)/C0",
            "beta_at_f_target_rad_per_m": BETA_AT_TARGET,
            "omega_rad_per_s": OMEGA,
            "z0_bracket_min": {"value": Z0_LO, "which": Z0_LO_TAG},
            "z0_bracket_max": {"value": Z0_HI, "which": Z0_HI_TAG},
        },
        "geometry": {
            "h_m": H, "w_m": W, "eps_r": EPS_R, "cell_m": CELL,
            "nx_match_column": S.MS_N_LINE,
            "ix_port": IX_PORT, "x_port_m": X_PORT,
            "station_first_m": X_FIRST, "station_last_m": X_LAST,
            "n_stations": N_STATIONS,
            "deembed_distance_m": DEEMBED_DISTANCE,
            "load_columns": [
                {"N": n, "x_load_m": n * CELL, "d_m": D_LOAD[n],
                 "d_mm": D_LOAD[n] * 1e3} for n in LOAD_COLUMNS
            ],
        },
        "table1_deembed_rotation": t1,
        "table2_check_M": m,
        "table3_check_Q": q,
        "table4_check_S": s,
        "table5_sensitivities": _sensitivities(),
        "table6_instrument_tolerances": table6(brackets),
        "truth_model_P": {
            "note": "floor case: load free, Gamma_port is the residual only and the "
                    "numerical floor stands in for |Gamma| -> 0; no bracket is defined",
            "truth_gamma_mag": 0.0,
        },
        "table7_lever_arm": table7(),
        "table8_beta_transfer": t8,
        "table9_wrong_models": table9(brackets),
        "table10_tolerance_functions": table10(t8),
    }


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------
def _rule(width: int = 118) -> str:
    return "-" * width


def render(out: dict) -> str:
    c = out["constants"]
    g = out["geometry"]
    lines: list[str] = []
    add = lines.append

    add("=" * 118)
    add("MICROSTRIP LOADED-LINE PRE-REGISTRATION -- TRUTH COLUMN (computed, not typed)")
    add("=" * 118)

    # --- constants ---------------------------------------------------------
    add("")
    add("CONSTANTS  (every value below is read out of emfit at run time)")
    add(f"  f0                = {c['f0_hz']:.6f} Hz = {c['f0_hz'] / 1e9:.9f} GHz")
    add(f"                      <- {c['f0_source']}")
    add(f"                      dt = {float(c['dt_s']):.15e} s <- {c['dt_source']}")
    add(f"  eps_eff           = {c['eps_eff']:.9f}")
    add(f"                      <- {c['eps_eff_source']}")
    add(f"  Z0 (H.-J., primary) = {c['z0_hj_ohm']:.9f} ohm")
    add(f"                      <- {c['z0_hj_source']}")
    add(f"  Z0 (quasistatic n=200) = {c['z0_qs_n200_ohm']:.6f} ohm")
    add(f"                      <- {c['z0_qs_n200_source']}")
    add(f"                      provenance: {c['z0_qs_n200_provenance']}")
    add(f"  beta(f0)          = {c['beta_rad_per_m']:.6f} rad/m")
    add(f"                      <- {c['beta_source']}")
    add(f"  omega             = {c['omega_rad_per_s']:.6f} rad/s")
    add(f"  Z0 BRACKET        = [{c['z0_bracket_min']['value']:.6f}, "
        f"{c['z0_bracket_max']['value']:.6f}] ohm")
    add(f"    min {c['z0_bracket_min']['value']:.6f} ohm = {c['z0_bracket_min']['which']}"
        f"   (independent static solver)")
    add(f"    max {c['z0_bracket_max']['value']:.6f} ohm = {c['z0_bracket_max']['which']}"
        f"   (closed form; the project's primary analytic Z0)")
    add(f"  beta evaluated at the un-snapped request f_target = {c['f_target_hz'] / 1e9:.6f} GHz:")
    add(f"    beta({c['f_target_hz'] / 1e9:.6f} GHz) = {c['beta_at_f_target_rad_per_m']:.6f} rad/m")
    add("    NOTE: the value 229.953246 rad/m quoted in the briefing is THIS one (at the")
    add("    un-snapped 6.000000 GHz request), not beta at the analysed tone f0.  The")
    add("    tables below use beta(f0), the tone the study actually reports at.")

    # --- geometry ----------------------------------------------------------
    add("")
    add("GEOMETRY  (fixed by the pre-registration; every entry matched against emfit)")
    add(f"  h                = {g['h_m'] * 1e3:.4f} mm      w = {g['w_m'] * 1e3:.4f} mm"
        f"      eps_r = {g['eps_r']:.4f}")
    add(f"  cell = h/4       = {g['cell_m'] * 1e3:.4f} mm")
    add(f"  port column ix_port = {g['ix_port']}  ->  x_port = {g['x_port_m'] * 1e3:.4f} mm")
    add(f"  station window   = {g['station_first_m'] * 1e3:.4f} .. "
        f"{g['station_last_m'] * 1e3:.4f} mm  (n_stations = {g['n_stations']})")
    add(f"  deembed_distance = {g['deembed_distance_m'] * 1e3:.4f} mm  (18 cells; declared)")
    add(f"  far strip end    = {g['nx_match_column']} cells -> "
        f"{g['nx_match_column'] * g['cell_m'] * 1e3:.4f} mm")
    add("  load column candidates:")
    for row in g["load_columns"]:
        add(f"    N = {row['N']:2d}  x_load = {row['x_load_m'] * 1e3:.4f} mm   "
            f"d = x_load - x_port = {row['d_mm']:.4f} mm")

    # --- truth model -------------------------------------------------------
    add("")
    add("TRUTH MODEL  (the only physics in this file: series/parallel algebra + one rotation)")
    add("  M: R in PARALLEL with the cut capacitance -> Z_e = 1/(1/R + j/X_cut),")
    add("     Gamma_load = Z_e/(Z_e + 2 Z0),  Gamma_port = Gamma_load exp(-2 j beta d)")
    add("     ideal (X_cut = inf, R = Z0) gives Gamma_load = +1/3")
    add("  Q: the same with R = Z0/2; ideal gives Gamma_load = +0.2")
    add(f"  S: Gamma_load = -(Y Z0)/(2 + Y Z0) with Y = j omega C, C chosen so that")
    add(f"     omega C Z0_HJ = 100 exactly -> C = {out['table4_check_S']['capacitance_pf']:.6f} pF")
    add("  P: FLOOR CASE ONLY -- no load, Gamma_port is the residual and the numerical")
    add("     floor stands in for |Gamma| -> 0.  No bracket exists for it.")

    # --- table 1 -----------------------------------------------------------
    t1 = out["table1_deembed_rotation"]
    add("")
    add("TABLE 1 - DE-EMBED ROTATION  (port plane -> load column, lossless, no dispersion)")
    add(_rule())
    add("   N   x_load    d    2*beta*d   2*beta*d   2*beta*d   de-embed   (a) series R=Z0_HJ  "
        "(b) SHORT")
    add("      [mm]     [mm]   [rad]      [deg]      mod 360    phase      |Gam_port| phase   "
        "|Gam_port| phase  Zin/Z0")
    add(_rule())
    for r in t1:
        zin = f"{r['short_zin_over_z0_re']:+.3f}{r['short_zin_over_z0_im']:+.3f}j"
        add(f"  {r['N']:3d}  {r['x_load_mm']:7.4f} {r['d_mm']:7.4f} "
            f"{r['two_beta_d_rad']:9.6f} {r['two_beta_d_deg']:10.4f} "
            f"{r['two_beta_d_mod360_deg']:9.4f}  {r['deembed_phase_mod360_deg']:9.4f}  "
            f"{r['series_gamma_port_abs']:8.6f} {r['series_gamma_port_phase_deg']:9.4f}  "
            f"{r['short_gamma_port_abs']:8.6f} {r['short_gamma_port_phase_deg']:9.4f}  {zin}")
    add(_rule())
    add("  Zin/Z0 = (1 + Gamma_port)/(1 - Gamma_port) for the SHORTED load: the imaginary")
    add("  sign is the +j / -j witness (tan(beta d) > 0 inductive, < 0 capacitive).")
    for r in t1:
        add(f"    N = {r['N']:2d}: Zin/Z0 = {r['short_zin_over_z0_im']:+.6f}j  ->  "
            f"{r['short_witness']}  "
            f"(beta*d mod 180 = {_mod360(_deg(BETA * r['d_mm'] * 1e-3)) % 180.0:.4f} deg)")

    # --- tables 2 and 3 ----------------------------------------------------
    for key, title, ideal_txt in (
        ("table2_check_M", "TABLE 2 - CHECK M:  R = Z0_HJ, ideal Gamma_load = +1/3",
         "1/3 (+33.3333 %)"),
        ("table3_check_Q", "TABLE 3 - CHECK Q:  R = Z0_HJ/2, ideal Gamma_load = +0.2",
         "0.2 (+20.0000 %)"),
    ):
        blk = out[key]
        is_m = key == "table2_check_M"
        add("")
        add(title)
        add(_rule())
        add(f"  R = {blk['r_ohm']:.6f} ohm   "
            f"{'d = ' + format(D_N55 * 1e3, '.4f') + ' mm (N = 55)'}"
            f"   ideal = {ideal_txt}")
        add(_rule())
        add("   Z0 [ohm]  which bracket end        X_cut    r=R/Z0   |Gam_load|  ph_load   "
            "|Gam_port|  ph_port")
        add("                                     [ohm]             [deg]                 [deg]")
        add(_rule())
        for r in blk["rows"]:
            add(f"  {r['z0_ohm']:9.6f}  {r['z0_tag']:24s} {r['x_cut_ohm']:>6s}  "
                f"{r['r_over_z0']:8.5f}  {r['gamma_load_abs']:9.6f} "
                f"{r['gamma_load_phase_deg']:9.4f}  {r['gamma_port_abs']:10.6f} "
                f"{r['gamma_port_phase_deg']:9.4f}")
        add(_rule())
        add(f"  BRACKET over all 6 rows:")
        add(f"    |Gam_port|   min = {blk['mag_min']:.6f}  "
            f"(Z0 = {blk['mag_min_row']['z0_ohm']:.6f}, X_cut = {blk['mag_min_row']['x_cut_ohm']})")
        add(f"    |Gam_port|   max = {blk['mag_max']:.6f}  "
            f"(Z0 = {blk['mag_max_row']['z0_ohm']:.6f}, X_cut = {blk['mag_max_row']['x_cut_ohm']})")
        add(f"    |Gam_port|   width = {blk['mag_max'] - blk['mag_min']:.6f}"
            f"  = {100.0 * (blk['mag_max'] - blk['mag_min']) / blk['ideal_mag']:.6f} % of ideal")
        add(f"    ph_port      min = {blk['phase_min']:.4f} deg"
            f"  (Z0 = {blk['phase_min_row']['z0_ohm']:.6f}, "
            f"X_cut = {blk['phase_min_row']['x_cut_ohm']})")
        add(f"    ph_port      max = {blk['phase_max']:.4f} deg"
            f"  (Z0 = {blk['phase_max_row']['z0_ohm']:.6f}, "
            f"X_cut = {blk['phase_max_row']['x_cut_ohm']})")
        add(f"    ph_port      width = {blk['phase_max'] - blk['phase_min']:.4f} deg")
        add(f"  DEVIATION OF EACH BRACKET END FROM THE IDEAL "
            f"{'1/3' if is_m else '0.2'}:")
        add(f"    |Gam_port| min end: {blk['mag_min_dev_from_ideal']:+.6f} "
            f"({blk['mag_min_dev_pct']:+.4f} %)")
        add(f"    |Gam_port| max end: {blk['mag_max_dev_from_ideal']:+.6f} "
            f"({blk['mag_max_dev_pct']:+.4f} %)")
        add(f"  DEVIATION OF EACH PHASE BRACKET END FROM THE TABLE-1 IDEAL PHASE "
            f"({IDEAL_SERIES_PHASE:+.4f} deg):")
        add(f"    min end: {blk['phase_min_dev_from_ideal_deg']:+.4f} deg")
        add(f"    max end: {blk['phase_max_dev_from_ideal_deg']:+.4f} deg")

    # --- table 4 -----------------------------------------------------------
    s = out["table4_check_S"]
    add("")
    add("TABLE 4 - CHECK S:  SHUNT C with omega*C*Z0_HJ = 100 exactly (X_cut not applicable)")
    add(_rule())
    add(f"  C = {s['capacitance_pf']:.6f} pF   d = {D_N55 * 1e3:.4f} mm (N = 55)")
    add(_rule())
    add("   Z0 [ohm]  which bracket end        omega*C*Z0  |Gam_load|  ph_load   |Gam_port|   ph_port")
    add("                                                                  [deg]                 [deg]")
    add(_rule())
    for r in s["rows"]:
        add(f"  {r['z0_ohm']:9.6f}  {r['z0_tag']:24s} {r['omega_c_z0']:10.4f}  "
            f"{r['gamma_load_abs']:9.6f} {r['gamma_load_phase_deg']:9.4f}  "
            f"{r['gamma_port_abs']:10.6f} {r['gamma_port_phase_deg']:9.4f}")
    add(_rule())
    add(f"  BRACKET: |Gam_port| in [{s['mag_min']:.6f}, {s['mag_max']:.6f}], "
        f"width {s['mag_spread']:.6f}")
    add(f"           ph_port   in [{s['phase_min']:.4f}, {s['phase_max']:.4f}] deg, "
        f"width {s['phase_spread_deg']:.4f} deg")
    add(f"  SPREAD ACROSS THE Z0 BRACKET: |Gamma| moves by {s['mag_spread']:.6f} "
        f"({100.0 * s['mag_spread'] / s['mag_max']:.6f} %), phase by "
        f"{s['phase_spread_deg']:.4f} deg.")
    add("  READ THIS AS: the load is a near-total reflection (|Gamma| ~ 1) whose magnitude")
    add("  and phase barely move across the bracket, i.e. it is a GROSS-ERROR check, not a")
    add("  Z0-sensitive one: it can catch a wrong sign or a missing element, not a few")
    add("  per-cent error in Z0.")

    # --- table 5 -----------------------------------------------------------
    t5 = out["table5_sensitivities"]
    add("")
    add("TABLE 5 - SENSITIVITIES  (one-sided differences about Z0_HJ, d = d(N = 55))")
    add(_rule())
    add("  check  element                                        per +1 % of Z0        "
        "per +10 fF of C_cut")
    add("                                                        d|G|/|G|   d(phase)/dZ0  "
        "d|G|/|G|   d(phase)")
    add("                                                        [%]       [deg/ohm]     "
        "[%]        [deg]")
    add(_rule())
    for name in ("M", "Q", "S"):
        e = t5[name]
        cap_abs = (f"{e['gamma_abs_per_10fF_rel_pct']:+.6e}"
                   if "gamma_abs_per_10fF_rel_pct" in e else "n/a (C is the lever)")
        cap_ph = (f"{e['phase_per_10fF_deg']:+.6e}"
                  if "phase_per_10fF_deg" in e else "n/a")
        add(f"  {name}    {e['description']:48s} {e['gamma_abs_per_1pct_rel_pct']:+10.6f}  "
            f"{e['phase_per_ohm_deg']:+11.6f}   {cap_abs:>10s}  {cap_ph:>10s}")
    add(_rule())
    add(f"  C_cut nominal = {t5['nominal_cut_capacitance_pf']:.6f} pF "
        f"(X_cut = {t5['nominal_cut_reactance_ohm']:.1f} ohm at f0, the 'few hundred ohms'")
    add("  of the Load semantics).  M and Q are differentiated with X_cut = inf for the")
    add("  Z0 column, so their Z0 lever is the pure series-junction one.")

    # --- table 6 -----------------------------------------------------------
    t6 = out["table6_instrument_tolerances"]
    add("")
    for line in ("!" * 118,) + LEGACY_NOTICE + ("!" * 118,):
        add(line)
    add("TABLE 6 - INSTRUMENT-DERIVED TOLERANCES  (computed from F_P and Delta_beta)")
    add(_rule())
    add(f"  T_M    = 100 * max(0.01, 3 F_P)                [%]     claim being tested: "
        f"{t6['claim_mag_pct']:.1f} %")
    add(f"  T_phi  = max(3.0, degrees(2 d Delta_beta))     [deg]   claim being tested: "
        f"{t6['claim_phase_deg']:.1f} deg, d = d(N = 55) = {D_N55 * 1e3:.4f} mm")
    add("  A tolerance wider than the claim cannot test the claim: the check is then")
    add("  unresolved AT THE FLOOR -- not failed, but unable to distinguish.")
    for sc in t6["scenarios"]:
        add(_rule())
        add(f"  SCENARIO  F_P = {sc['f_p']:.4f}   Delta_beta = {sc['delta_beta_tag']} "
            f"= {sc['delta_beta_per_m']:.6f} /m")
        add(f"            T_M = {sc['t_m_pct']:.6f} %    T_phi = {sc['t_phi_deg']:.4f} deg")
        add("     check  truth-bracket width(T)   T_M > width?  T_M > 1 %?   "
            "phase width    T_phi > width?   VERDICT")
        for name in ("M", "Q", "S"):
            ch = sc["checks"][name]
            add(f"     {name:5s}  {ch['truth_bracket_width_pct']:11.6f} %          "
                f"{str(ch['t_m_gt_truth_width']):5s}        {str(ch['t_m_gt_1pct']):5s}"
                f"        {ch['truth_bracket_width_deg']:9.4f} deg     "
                f"{str(ch['t_phi_gt_truth_width']):5s}          {ch['verdict']}")

    # --- table 7 -----------------------------------------------------------
    t7 = out["table7_lever_arm"]
    lv_fit = t7["levers"]["fit_to_load"]
    lv_port = t7["levers"]["port_to_load"]
    lever_ratio = lv_port["L_mm"] / lv_fit["L_mm"]
    chk = t7["common_beta_check"]
    cb = t7["cited_beta_engine"]
    beta_txt = ", ".join(f"{b:.6f}" for b in chk["betas_rad_per_m"])
    add("")
    add("TABLE 7 - THE LEVER ARM: WHICH DISTANCE MULTIPLIES A BETA ERROR")
    add(_rule())
    add(f"  x_port = {t7['x_port_m'] * 1e3:.4f} mm   "
        f"x_c (station centroid) = {t7['x_c_m'] * 1e3:.4f} mm   "
        f"x_load = {t7['x_load_m'] * 1e3:.4f} mm (N = 55)")
    add("  The estimator reports Gamma at the STATION CENTROID and the pre-registration")
    add("  grades it against the LOAD COLUMN: that is the lever of the graded comparison.")
    add(_rule())
    add(f"  {'lever':14s} {'L [mm]':>8s} {'2L [mm]':>9s}   description")
    add(_rule())
    for tag in ("fit_to_load", "port_to_load"):
        lv = t7["levers"][tag]
        add(f"  {tag:14s} {lv['L_mm']:8.4f} {lv['two_L_mm']:9.4f}   {lv['description']}")
    add(_rule())
    add("  THE SAME BETA-ERROR FRACTION delta PUTS THIS MUCH ROTATION ON EACH LEVER:")
    add(f"  {'delta [%]':>9s}   {'delta_fraction':>14s}   {'graded [deg]':>21s}   "
        f"{'de-embed [deg]':>13s}   {'ratio':>14s}")
    add(f"  {'':9s}   {'':14s}   {'2*beta*L*delta':>21s}   {'2*beta*d*delta':>13s}   "
        f"{'de-embed/graded':>14s}")
    add(_rule())
    for r in t7["delta_ladder"]:
        fit_deg = r["plane_rotation_deg"]["fit_to_load"]
        port_deg = r["plane_rotation_deg"]["port_to_load"]
        add(f"  {r['delta_percent']:9.4f}   {r['delta_fraction']:14.6f}   "
            f"{fit_deg:21.4f}   {port_deg:13.4f}   {port_deg / fit_deg:14.4f}")
    add(_rule())
    add("  COMMON-BETA CANCELLATION OF THE PORT-PLANE CHOICE:")
    add(f"    common_beta_cancels_port_vs_load = "
        f"{t7['common_beta_cancels_port_vs_load']}")
    add(f"    common_beta_max_abs_deviation    = "
        f"{t7['common_beta_max_abs_deviation']:.6e}")
    add(f"    over {chk['n_samples']} random loads x {len(chk['betas_rad_per_m'])} betas "
        f"({beta_txt} rad/m), seed = {chk['seed']}")
    add(f"    statistic: {chk['statistic']}")
    add("    READ THIS AS: the de-embed factor exp(-2 j beta d) multiplies the measurement")
    add("    and the prediction alike and cancels in their ratio, so grading at the port")
    add("    plane is the SAME comparison as grading at the load column.  The graded lever")
    add(f"    is 2 (x_load - x_c) = {lv_fit['two_L_mm']:.4f} mm, NOT 2 d = "
        f"{lv_port['two_L_mm']:.4f} mm; quoting the latter")
    add(f"    overstates a beta error by d / (x_load - x_c) = {lever_ratio:.4f}.")
    add("")
    add("  CITED BETA OF THE COMPLETED BUILD (a measurement; NOT recomputed here):")
    add(f"    beta_engine = {cb['beta_engine_rad_per_m']:.6f} rad/m    "
        f"beta_model = {cb['beta_model_rad_per_m']:.6f} rad/m    "
        f"ratio = {cb['beta_engine_over_model_measured']:.9f}")
    add(f"    delta implied by the measurement = "
        f"{100.0 * cb['delta_implied_fraction']:.4f} %, i.e. the delta = 0.045562 rung")
    add("    of the ladder above is the observed discrepancy, not a round number.")
    add(f"    2*beta*d = {cb['two_d_beta_engine_deg']:.4f} deg (engine) vs "
        f"{cb['two_d_beta_model_deg']:.4f} deg (analytic)   [mod 360: "
        f"{cb['two_d_beta_engine_mod360_deg']:.4f} / "
        f"{cb['two_d_beta_model_mod360_deg']:.4f} deg]")
    add(f"    2*d*Delta_beta = {cb['two_d_delta_beta_deg']:.4f} deg at the table-1 lever d, "
        f"{cb['two_d_delta_beta_fit_lever_deg']:.4f} deg at the graded lever")
    add("    and that is a NUMERICAL-DISPERSION PHASE CONSEQUENCE (the FDTD mesh disperses")
    add("    the tone, so the engine's beta exceeds the analytic beta), NOT an instrument")
    add("    uncertainty: it does not belong in T_phi.")
    add(f"    source: {cb['status']}")

    # --- table 8 -----------------------------------------------------------
    t8 = out["table8_beta_transfer"]
    add("")
    add("TABLE 8 - ESTIMATOR BETA-ERROR TRANSFER FUNCTION  (exact data, 2-amplitude fit)")
    add(_rule())
    lever_2l_mm = 2.0 * t8["lever_mm"]
    add(f"  beta in use = {t8['beta_rad_per_m']:.6f} rad/m   fit = linear least squares "
        f"on 9 stations")
    # WHY the lever is spelled out in full here: the graded rotation is
    # 2*beta*(x_load - x_c) = beta * 13.6 mm, so quoting the ONE-WAY distance as
    # "2L" would halve the lever every row of this table was computed on.
    add(f"  THE LEVER: lever = 2*(x_load - x_c) = {lever_2l_mm:.4f} mm, i.e. the rotation "
        f"is 2*beta*(x_load - x_c) = beta * {lever_2l_mm:.4f} mm.")
    add(f"  The one-way distance is x_load - x_c = {t8['lever_mm']:.4f} mm -- that is NOT "
        f"the lever; every error")
    add(f"  entry below is on the {lever_2l_mm:.4f} mm lever.")
    add("  station u = x - x_c [mm]: "
        + "  ".join(f"{u:+.4f}" for u in t8["station_u_mm"]))
    add("  Truth data are built with the true beta; the fit and the load-plane rotation")
    add("  are then re-run at beta (1 + delta), so a wrong beta is applied twice -- once")
    add("  in the fit, once in the rotation -- exactly as it is on a real run.")
    for name in ("M", "Q"):
        cs = t8["cases"][name]
        add(_rule())
        add(f"  CASE {name}:  R = {cs['r_ohm']:.6f} ohm   Z0 = {cs['z0_ohm']:.6f} ohm   "
            f"X_cut = {cs['x_cut_ohm']:.1f} ohm")
        add(f"    truth:  |Gamma_load| = {cs['truth_abs_Gamma']:.9f}   "
            f"phase = {cs['truth_phase_deg']:+.4f} deg")
        for label, entry in (
            ("|abs err|   <= 0.1 %  ", cs["delta_max_for_abs_error_0p1_percent"]),
            ("|phase err| <= 0.1 deg", cs["delta_max_for_phase_error_0p1_deg"]),
        ):
            if entry["delta"] is None:
                reach_txt = f"UNREACHABLE  ({entry['note']})"
            else:
                reach_txt = (f"{100.0 * entry['delta']:.6f} % of beta   "
                             f"(delta_fraction = {entry['delta']:.9f}, bracketed by "
                             f"{entry['bracketed_by']})")
            add(f"    delta with {label} : {reach_txt}")
        add(f"    {'delta [%]':>9s}  {'delta_fraction':>14s}  {'|Gam| rec':>10s}  "
            f"{'abs err [%]':>12s}  {'phase err [deg]':>15s}  {'norm. residual':>14s}")
        for r in cs["rows"]:
            add(f"    {r['delta_percent']:9.4f}  {r['delta_fraction']:14.6f}  "
                f"{r['recovered_abs_Gamma']:10.6f}  "
                f"{r['abs_error_percent_vs_truth']:+12.6f}  "
                f"{r['phase_error_deg_vs_truth']:+15.6f}  "
                f"{r['normalized_residual']:14.9f}")
    reachable = [
        entry["delta"]
        for name in ("M", "Q")
        for entry in (t8["cases"][name]["delta_max_for_abs_error_0p1_percent"],
                      t8["cases"][name]["delta_max_for_phase_error_0p1_deg"])
        if entry["delta"] is not None
    ]
    tight = min(reachable)
    loose = max(reachable)
    slope = t8["cases"]["M"]["normalized_residual_at_delta_0p01"] / 0.01
    add(_rule())
    add("  (a) U_beta,P must beat the TIGHTEST delta quoted above for a 0.1 % / 0.1 deg")
    add(f"      grade: {100.0 * tight:.4f} % of beta = "
        f"{tight * t8['beta_rad_per_m']:.4f} rad/m.  The reachable entries span "
        f"{100.0 * tight:.4f} .. {100.0 * loose:.4f} %")
    add(f"      of beta = {tight * t8['beta_rad_per_m']:.4f} .. "
        f"{loose * t8['beta_rad_per_m']:.4f} rad/m, i.e. ~0.06 % of beta, ~0.14 rad/m.")
    add("  (b) The normalized residual is a NEAR-LINEAR in-run detector of a beta error,")
    add("      computable from the run's own data with no knowledge of the truth:")
    add(f"      residual ~= {slope:.4f} * delta_fraction "
        f"(M: {t8['cases']['M']['normalized_residual_at_delta_0p01']:.9f} at delta = 1 %),")
    add(f"      so a measured residual of 1e-4 implies delta ~ {100.0 * 1e-4 / slope:.4f} % "
        f"of beta.")
    add(f"  READING: {t8['reading']}")

    # --- table 9 -----------------------------------------------------------
    t9 = out["table9_wrong_models"]
    rs = t9["range_set"]
    vs = t9["verdict_summary"]
    te = t9["settles_TE_concern"]
    z0_txt = ", ".join(f"{z:.6f}" for z in rs["z0_ohm"])
    xcut_txt = ", ".join(rs["x_cut_ohm_series"])
    short = {
        "W1_element_absent": "W1 element absent",
        "W1b_perfect_open": "W1b perfect open",
        "W2_transposed": "W2 transposed",
        "W3_value_off_R_x2": "W3 R x2",
        "W3_value_off_R_half": "W3 R /2",
        "W3_value_off_C_x2": "W3 C x2",
        "W3_value_off_C_half": "W3 C /2",
    }
    add("")
    add("TABLE 9 - WRONG-MODEL SEPARATION AT THE LOAD PLANE  (minimum over all pairs)")
    add(_rule())
    add(f"  Z0 bracket = [{z0_txt}] ohm   X_cut (series) in [{xcut_txt}] ohm   "
        f"shunt variants: {rs['x_cut_ohm_shunt_variants']}")
    add(f"  plane: {t9['plane']}")
    add(f"  rule:  {t9['rule']}")
    add("  The separation of a case from a wrong model is the MINIMUM over every")
    add("  (truth point, wrong point) pair -- the gap between the two SETS, not between")
    add("  their centres.  The bracket column says whether the two |Gamma| intervals")
    add("  intersect at all; OVERLAP means magnitude cannot discriminate at any width.")
    for name in ("M", "Q", "S"):
        case = t9["cases"][name]
        tr = case["truth"]
        add(_rule())
        add(f"  CASE {name}   truth |Gamma_load| in [{tr['abs_Gamma_min']:.6f}, "
            f"{tr['abs_Gamma_max']:.6f}],  phase in [{tr['phase_deg_min']:+.4f}, "
            f"{tr['phase_deg_max']:+.4f}] deg   ({tr['n_points']} points)")
        add(f"    {'variant':19s} {'wrong |Gamma| bracket':26s} "
            f"{'wrong phase [deg]':>24s}  {'mag sep':>10s} {'phase sep':>11s}  "
            f"mag brackets")
        add(f"    {'':19s} {'':26s} {'':>24s}  {'[%]':>10s} {'[deg]':>11s}")
        for key, var in case["variants"].items():
            overlap = not (var["abs_Gamma_max"] < tr["abs_Gamma_min"]
                           or var["abs_Gamma_min"] > tr["abs_Gamma_max"])
            add(f"    {short.get(key, key):19s} "
                f"[{var['abs_Gamma_min']:.6f}, {var['abs_Gamma_max']:.6f}]  "
                f"[{var['phase_deg_min']:+10.4f}, {var['phase_deg_max']:+10.4f}]  "
                f"{var['mag_separation_percent']:10.6f} "
                f"{var['phase_separation_deg']:11.6f}  "
                f"{'OVERLAP' if overlap else 'clear'}")
    add(_rule())
    add(f"  RESOLVED-VERDICT COUNTS over the {vs['n_case_variant_pairs']} case-variant "
        f"pairs (RESOLVED iff separation > 2T):")
    add("    magnitude, at the declared T [%]:")
    for t, count in vs["mag_resolved_counts"].items():
        add(f"      T = {float(t):5.2f} %  (2T = {2.0 * float(t):5.2f} %)  ->  "
            f"{count:2d} of {vs['n_case_variant_pairs']} RESOLVED")
    add("    phase, at the declared T [deg]:")
    for t, count in vs["phase_resolved_counts"].items():
        add(f"      T = {float(t):7.3f} deg (2T = {2.0 * float(t):7.3f} deg) ->  "
            f"{count:2d} of {vs['n_case_variant_pairs']} RESOLVED")
    add(_rule())
    w1b_m = t9["cases"]["M"]["variants"]["W1b_perfect_open"]
    w1b_q = t9["cases"]["Q"]["variants"]["W1b_perfect_open"]
    m_inf = next(r for r in t9["cases"]["M"]["truth"]["rows"] if r["x_cut_ohm"] == "inf")
    add("  CAVEATS -- read these three before quoting any number in this table:")
    add("  (i)   The 'best single pair' number is the MAXIMUM over the (truth, wrong) pairs")
    add(f"        (M vs W2 magnitude: "
        f"{te['M_W2_mag_separation_percent_worst_pair']:.4f} %) and must NEVER be quoted "
        f"as the verdict.")
    add("        The verdict uses the MINIMUM separation between the two response SETS,")
    add(f"        which for M vs W2 magnitude is "
        f"{te['M_W2_mag_separation_percent']:.4f} % (the nominal-centre gap "
        f"{te['M_W2_mag_separation_percent_nominal_centre']:.4f} % is not a verdict")
    add("        either: it evaluates both models at one point instead of over the sets).")
    add(f"  (ii)  M_W2_mag_brackets_overlap = {te['M_W2_mag_brackets_overlap']}: "
        f"M's MAGNITUDE can never vote")
    add("        against W2 -- the admissible brackets overlap, so no admissible pair is")
    add(f"        separable by |Gamma|.  Only M's PHASE does, at "
        f"{te['M_W2_phase_separation_deg']:.4f} deg.")
    add(f"  (iii) W1b's {w1b_m['phase_separation_deg']:.2f} deg phase separation for M is "
        f"CORRECT, not a bug --")
    add(f"        and so is Q's {w1b_q['phase_separation_deg']:.2f} deg.  The truth bracket "
        f"contains the member")
    add(f"        X_cut = {m_inf['x_cut_ohm']} with Z0 = Z0_HJ, whose Gamma is exactly 1/3 "
        f"({m_inf['gamma_abs']:.6f},")
    add(f"        phase {m_inf['gamma_phase_deg']:+.4f} deg), which is "
        f"phase-indistinguishable from W1b's perfect open")
    add("        (Gamma = +1, phase 0).  MAGNITUDE rules W1b out: "
        + f"{w1b_m['mag_separation_percent']:.4f} % for M,"
        + f" {w1b_q['mag_separation_percent']:.4f} % for Q.")
    add(_rule())

    # --- table 10 ----------------------------------------------------------
    t10 = out["table10_tolerance_functions"]
    add("")
    add("TABLE 10 - THE TWO TOLERATED UNCERTAINTIES AS FUNCTIONS OF U_beta")
    add(_rule())
    add("  CAPTION: T_M and T_phi are max() of an engineering floor, a port-plane-floor")
    add("  term and a beta-transfer term; the beta-transfer term is the reason T is NOT a")
    add("  function of F_P alone.  These are the FROZEN DEFINITIONS of T for the")
    add("  magnitude and phase channels respectively.")
    add(_rule())
    add("  T_M   [%]   = max(1.0, 3*F_P*100, |dGamma_percent(U_beta)|)")
    add("  T_phi [deg] = max(3.0, deg_per_rad_per_m*U_beta, |dPhase_deg(U_beta)|)")
    add("  U_beta = delta_fraction * beta  [rad/m];  dGamma_percent / dPhase_deg are")
    add("  table 8's estimator transfer values, read off table 8's OWN rows (same rungs,")
    add("  no second implementation).")
    add(_rule())
    add(f"  deg_per_rad_per_m = {t10['deg_per_rad_per_m']!r} deg per (rad/m)")
    add(f"                    = degrees(1.0) * 2 * (x_load - x_c) with x_load - x_c = "
        f"{t10['lever_one_way_m']!r} m")
    add(f"  beta              = {t10['beta_rad_per_m']!r} rad/m")
    add(f"  lever 2*(x_load - x_c) = {t10['lever_2L_mm']:.4f} mm   "
        f"(one-way x_load - x_c = {t10['lever_one_way_mm']:.4f} mm)")
    add(_rule())
    add("  WHAT A MEASURED U_beta MUST BEAT (inversion of table 8's transfer curve):")
    for key, label in (("u_beta_must_beat_mag_claim", "beta-transfer MAGNITUDE term = 1 %"),
                       ("u_beta_must_beat_phase_claim", "beta-transfer PHASE term = 3 deg")):
        for name in ("M", "Q"):
            e = t10["must_beat"][name][key]
            if e["delta_fraction"] is None:
                detail = f"UNREACHABLE  ({e['note']})"
            else:
                detail = (f"delta_fraction = {e['delta_fraction']:.9f} "
                          f"({e['delta_percent']:.6f} % of beta)  ->  "
                          f"U_beta = {e['u_beta_rad_per_m']:.6f} rad/m")
            add(f"    {name}  {label:34s}: {detail}")
    add(_rule())
    f_p_values = sorted({row["f_p"] for row in t10["rows"]})
    for name in ("M", "Q"):
        for f_p in f_p_values:
            group = [row for row in t10["rows"]
                     if row["load"] == name and row["f_p"] == f_p]
            if not group:
                continue
            add(f"  LOAD {name}   F_P = {f_p:.4f}   [{group[0]['f_p_status']}]")
            add(f"    {'delta_fraction':>14s} {'U_beta [rad/m]':>14s} {'|dGam| [%]':>11s} "
                f"{'dPhi [deg]':>11s} {'3*F_P [%]':>10s} {'T_M [%]':>9s} "
                f"{'T_phi [deg]':>12s}")
            for row in group:
                add(f"    {row['delta_fraction']:14.6f} {row['u_beta_rad_per_m']:14.6f} "
                    f"{row['beta_transfer_mag_term_percent']:11.6f} "
                    f"{row['beta_transfer_phase_term_deg']:11.6f} "
                    f"{row['three_f_p_term_percent']:10.4f} "
                    f"{row['t_m_percent']:9.4f} {row['t_phi_deg']:12.4f}")
    add(_rule())
    add("  READ THIS AS: up to the crossings printed above T is set by the floor (1 % /")
    add("  3 deg) or by 3 F_P; past them it is set by the run's OWN beta-transfer error,")
    add("  so T is not a function of F_P alone.  F_P = 0.0075 is ILLUSTRATIVE ONLY: it")
    add("  has no committed provenance, and no frozen number may be quoted at it.")
    add(_rule())

    # --- scenario summary --------------------------------------------------
    add("")
    for line in ("!" * 118,) + LEGACY_NOTICE + ("!" * 118,):
        add(line)
    add("=" * 118)
    add("SCENARIO VERDICTS (all four F_P / Delta_beta combinations)  [LEGACY block]")
    add(_rule())
    for sc in t6["scenarios"]:
        verdicts = ", ".join(
            f"{n}={sc['checks'][n]['verdict']}" for n in ("M", "Q", "S"))
        add(f"  F_P = {sc['f_p']:.4f}, Delta_beta = {sc['delta_beta_tag']:>9s}: {verdicts}")
    add("=" * 118)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Truth-column generator for the microstrip loaded-line "
                    "pre-registration (pure arithmetic, no solver).")
    parser.add_argument("--json", action="store_true",
                        help="print one JSON object with the same numbers instead of tables")
    args = parser.parse_args(argv)

    out = build()
    if args.json:
        print(json.dumps(out, indent=2, sort_keys=False))
    else:
        print(render(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
