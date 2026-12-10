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
import re
import sys
from pathlib import Path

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
# TABLE 6 - instrument-derived tolerances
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
# assembling everything
# ---------------------------------------------------------------------------
def build() -> dict:
    t1 = table1()
    m = series_check(Z0_HJ, 1.0 / 3.0, IDEAL_SERIES_PHASE)
    q = series_check(0.5 * Z0_HJ, 0.2, IDEAL_SERIES_PHASE)
    s = shunt_check()
    brackets = {"M": m, "Q": q, "S": s}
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

    # --- scenario summary --------------------------------------------------
    add("")
    add("=" * 118)
    add("SCENARIO VERDICTS (all four F_P / Delta_beta combinations)")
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
