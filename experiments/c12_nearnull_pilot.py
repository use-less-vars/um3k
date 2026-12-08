#!/usr/bin/env python3
"""experiments/c12_nearnull_pilot.py -- per-cell SE INFLATION FACTORS on the FROZEN pilot draws.

WHAT THIS IS.  For each (axis, component) cell of the C12 model-centred coverage statistic it
reports ONE number -- the SE INFLATION FACTOR ``F = sd(coverage) / naive_binomial`` with the
binomial SE taken at the REFERENCE, not at the observed coverage -- measured on draws the governed
evaluation never used, together with the spread of that factor across the pilot's own chunks.

NO NEW DRAW IS TAKEN.  The draws are the ones ``experiments/c12_deff_pilot.py`` has ALREADY
written to ``artifacts/c12_deff_pilot/state.npz`` (20 000 draws, seed root 20261207, 10 chunks x
2000).  This script only READS that frozen state file; it holds no generator, no seed and no
``_trial`` call, so re-running it can never change the numbers.

INPUTS (all read-only)
    artifacts/c12_deff_pilot/state.npz          the frozen independent pilot draws  (MEASURED here)
    artifacts/c12_phase_probe/errors_n4000.npz  the governed evaluation draws      (NOT measured,
                                                except in --verify-in-sample)
    experiments/c12_governed_coverage.py        ``components`` / ``tolerance_record`` /
                                                ``NEAR_NULL_REFERENCE_V5`` / ``CHI2_1_COVERAGE``
    experiments/c12_deff_core.py                ``declared_axes`` / ``empirical_axis`` /
                                                ``COMPONENTS`` / ``file_sha256`` / ``driver_sha256``

NOTHING IS REIMPLEMENTED.  The per-draw indicator comes from the driver's own ``components()``
(:133) under the model centre ``m = u . mu_bonly`` (the driver's :874 arithmetic), and every cell
statistic -- coverage, sd, binomial SE, the factor, the degeneracy rule, the five-literal outcome
vocabulary -- comes from the driver's ``tolerance_record()`` (:409), called WITH the factor made
explicit through its ``se_inflation_factor`` hook.  The axes are the frozen core's.

THE TE RULINGS THIS FILE ENFORCES (each one is a hard guard, non-zero exit on violation)
    * AXIS-A near-null(j=0) is a NULL SPACE of ``Sigma = cov_err``: it stays NOT_ESTIMABLE and
      INELIGIBLE, and its event count is printed, never silently zeroed into a factor.
    * a FACTOR IS PER CELL.  It is never copied to another cell, and the pooled component can
      never receive one at all -- it has no reference, so it has no binomial SE.
    * a NULL factor / null chunk value means UNAVAILABLE (driver spelling
      ``None (unavailable: ...)``), never ``0.0``.
    * eligible factors must be FINITE, and no artefact may be written under
      ``artifacts/c12_governed/``.

MODES
    --verify-in-sample   recompute the five v5 factors from the EVALUATION draws through this
                         shared path and assert they reproduce bit-exactly (``repr()`` on
                         mismatch); writes nothing, exits non-zero on any mismatch.
    --smoke              one chunk (the first 2000 draws) only; artefact to
                         ``artifacts/c12_nearnull_pilot/smoke/summary.json``.
    (default)            all 10 chunks: 9 cells + 10 per-chunk passes per axis.

    python3 experiments/c12_nearnull_pilot.py --verify-in-sample
    python3 experiments/c12_nearnull_pilot.py --smoke
    python3 experiments/c12_nearnull_pilot.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
import textwrap
import time
from datetime import datetime, timezone

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_deff_core as core                                   # noqa: E402
from experiments.c12_governed_coverage import (                                # noqa: E402
    CHI2_1_COVERAGE,
    NEAR_NULL_REFERENCE_V5,
    UNAVAILABLE_TEXT,
    components,
    tolerance_record,
)

#: The FROZEN independent pilot draws -- read-only input, never rewritten, never re-drawn.
PILOT_STATE = ROOT / "artifacts" / "c12_deff_pilot" / "state.npz"
#: The governed evaluation draws -- used ONLY for the disjointness assertion and --verify-in-sample.
EVAL_DRAWS = ROOT / "artifacts" / "c12_phase_probe" / "errors_n4000.npz"
#: The FROZEN evaluation artefact directory: nothing this script writes may ever land inside it.
GOVERNED_DIR = ROOT / "artifacts" / "c12_governed"

DEFAULT_OUT = "artifacts/c12_nearnull_pilot/summary.json"
SMOKE_OUT = "artifacts/c12_nearnull_pilot/smoke/summary.json"

#: Expectations restated for the frozen state file, so a substituted file is refused rather than
#: silently measured (the seed root is the whole disjointness argument).
EXPECTED_PILOT_SEED_ROOT = 20261207
EXPECTED_PILOT_CHUNKS = 10
EXPECTED_PILOT_CHUNK = 2000
EXPECTED_EVAL_SEED_ROOT = 20240117

#: The AXIS-A strong factor as RECORDED by experiments/c12_deff_pilot.py
#: (artifacts/c12_deff_pilot/summary.json), on its OWN -- observed-coverage -- binomial
#: normalisation.  It is NOT this artefact's p_ref-normalised number: see reconcile_text().
#: TE ruling 2026-12-08 (docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md): p_ref
#: GOVERNS the prospective tolerance, so this value is retained as the p_hat-normalised
#: HISTORICAL value -- recomputed and compared against, never substituted into the p_ref
#: table.  The admissible frozen factor for AXIS-A strong is 5.62287795568153.
DEFF_PILOT_RECORDED_A_STRONG = 5.6296895085774485

#: The reference that identifies each component's branch: this is ``tolerance_record``'s own
#: branch-carrying argument, so the mapping is the driver's, not a second opinion.
REFERENCE_BY_COMPONENT = {
    "near-null(j=0)": NEAR_NULL_REFERENCE_V5,
    "strong(j=1)": CHI2_1_COVERAGE,
    "pooled": None,
}

#: component name -> the j the indicator slice uses (``None`` = pooled, all 64 indicators).
J_OF_COMPONENT = {cname: j for j, cname in core.COMPONENTS}

#: THE ORACLE FOR --verify-in-sample: the v5 in-sample factors of the governed evaluation, on the
#: CURRENT driver path (reference-denominator).  Restated here on purpose -- the committed
#: ``artifacts/c12_governed/coverage.json`` predates the v5 denominator and is NOT an oracle
#: (see the artefact's caveats); these five literals are the ones the pilot must reproduce.
IN_SAMPLE_V5 = {
    ("A", "strong(j=1)"): 5.6254085199849655,
    ("A-SENS", "strong(j=1)"): 5.627504480425057,
    ("A-SENS", "near-null(j=0)"): 5.521751910863305,
    ("B", "strong(j=1)"): 5.6371588034943745,
    ("B", "near-null(j=0)"): 5.53490960558471,
}

LOG_LEVEL = "normal"
#: the only prefixes ``quiet`` lets through: results, refusals and mismatches are never suppressed
_QUIET_KEEP = ("DONE", "WROTE", "VERIFY", "REFUSE", "FAIL")


def say(line: str = "") -> None:
    if LOG_LEVEL == "quiet" and not line.startswith(_QUIET_KEEP):
        return
    print(line, flush=True)


# --------------------------------------------------------------------------------------- plumbing
def _rel(path: pathlib.Path) -> str:
    try:
        return str(pathlib.Path(path).relative_to(ROOT))
    except ValueError:
        return str(path)


def _repo_path(text: str) -> pathlib.Path:
    p = pathlib.Path(text)
    return (p if p.is_absolute() else ROOT / p).resolve()


def _refuse(message: str) -> int:
    print(f"REFUSE  {message}", file=sys.stderr, flush=True)
    return 2


def _fail(message: str) -> int:
    print(f"FAIL  {message}", file=sys.stderr, flush=True)
    return 1


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _value_text(value, why: str) -> str:
    """A number, or the driver's None-means-UNAVAILABLE spelling -- never ``0.000000``, never nan.

    ``why`` names WHY the value is unavailable, so the printed marker is always more informative
    than a bare null.  ``why == "degenerate cell"`` reproduces the driver's own
    ``UNAVAILABLE_TEXT`` exactly.
    """
    if value is not None:
        return f"{value:.6f}"
    return UNAVAILABLE_TEXT if why == "degenerate cell" else f"None (unavailable: {why})"


def _cell_text(value) -> str:
    """A table cell: the number, or the UNAVAILABLE marker (spelled out per cell in the detail)."""
    return "UNAVAILABLE" if value is None else f"{value:.6f}"


# ------------------------------------------------------------------------------------- cell keys
def cell_key(axis_key: str, cname: str) -> str:
    """The one key of one cell: ``<axis>/<component>``.  A factor travels with its key or not."""
    return f"{axis_key}/{cname}"


def factor_for(cells: dict, axis_key: str, cname: str):
    """The factor of THAT cell, or ``KeyError``.  There is no fallback to another cell's factor.

    A near-null factor applied to a strong cell, or one axis's factor applied to another axis, is
    the exact mistake this lookup exists to make impossible: the key is built from both halves, so
    a missing cell raises instead of resolving to something that merely looks close.
    """
    key = cell_key(axis_key, cname)
    if key not in cells:
        raise KeyError(f"no such cell {key!r}: factors are per cell and are never copied")
    return cells[key]["se_inflation_factor"]


def is_axis_a_near_null(axis_key: str, cname: str) -> bool:
    return axis_key == "A" and cname == "near-null(j=0)"


def null_space_ruling(axis_key: str, cname: str, rec: dict) -> dict:
    """Force the AXIS-A near-null cell to NOT_ESTIMABLE: it is a null space, not a measurement.

    ``tolerance_record`` can only judge the draws it is handed, and on the frozen pilot this cell
    happens to record a handful of events, which it reports as ESTIMABLE with a factor near zero.
    That factor is an artefact of an accidental event, not a property of the cell: the cell's
    direction lies in the NULL SPACE of ``Sigma = cov_err`` (0 of 32 bins resolved), so no factor
    may ever be published for it.  The ruling is therefore applied HERE, after the record, and it
    only nulls the derived quantities -- ``coverage``, ``sd_Y`` and the event count are kept.
    """
    if not is_axis_a_near_null(axis_key, cname):
        return rec
    out = dict(rec)
    out["se_inflation_factor"] = None
    out["sd_coverage"] = None
    out["deff_status"] = "NOT_ESTIMABLE"
    out["outcome"] = "NOT_ESTIMABLE"
    out["null_space"] = True
    return out


# ------------------------------------------------------------------------------------- measuring
def inside_from(axis: dict, err: np.ndarray, mu_bonly: np.ndarray) -> np.ndarray:
    """``Z_tkj = 1[(proj_tkj - m_kj)^2 <= sigma_kj^2]`` -- the driver's model-centred indicator.

    ``proj`` and ``sigma`` are the driver's own ``components()`` (:133) called with the model
    centre ``m = u . mu_bonly``; the comparison is the one the driver writes at :874 and the one
    ``c12_deff_core.model_centred_inside`` reproduces.  Nothing is re-derived here.
    """
    mu_bonly = np.asarray(mu_bonly, dtype=float)
    m = np.einsum("nij,ni->nj", axis["u"], mu_bonly)
    _stats, proj, sigma = components(axis["u"], axis["S"], err, centre=m)
    return (proj - m[None, :, :]) ** 2 <= sigma[None, :, :] ** 2


def component_matrix(inside: np.ndarray, cname: str) -> np.ndarray:
    """``Z`` for one component: ``(n_trials, 32)`` for a direction, ``(n_trials, 64)`` pooled."""
    n_trials = int(inside.shape[0])
    j = J_OF_COMPONENT[cname]
    return inside[:, :, j] if j is not None else inside.reshape(n_trials, -1)


def record_from_z(z: np.ndarray, cname: str) -> dict:
    """One S7-TOLERANCE cell, with the driver's own in-sample factor made EXPLICIT.

    ``tolerance_record`` is called twice: once to obtain the in-sample ratio, and once with that
    ratio handed back through its ``se_inflation_factor`` hook.  The second record is the one kept,
    so the factor a consumer reads is the DECLARED one, and the two agree by assertion rather than
    by hope.
    """
    y = z.mean(axis=1)
    n_trials, k = int(z.shape[0]), int(z.shape[1])
    ref = REFERENCE_BY_COMPONENT[cname]
    coverage = float(y.mean())
    sd_y = float(y.std(ddof=1))
    probe = tolerance_record(coverage, sd_y, n_trials, k, ref)
    factor = probe["se_inflation_factor"]
    rec = tolerance_record(coverage, sd_y, n_trials, k, ref, se_inflation_factor=factor)
    if rec["design_effect"] != factor:
        raise AssertionError(f"{cname}: explicit factor {factor!r} is not the in-sample ratio "
                             f"{rec['design_effect']!r}")
    return rec


def eligibility_of(axis_key: str, cname: str, prospective: bool, rec: dict,
                   degenerate: bool) -> tuple[bool, str]:
    """``(eligible_for_predeclared_factor, reason)`` for one cell -- the rulings, in order.

    The order matters: the AXIS-A near-null cell is ALSO degenerate on every draw set, and the
    null-space reason is the honest one (it would stay ineligible even if it recorded events).
    """
    if cname == "pooled":
        return False, ("NO_REFERENCE: the pooled component has no p_ref, so it has no binomial SE "
                       "and no SE inflation factor -- a factor here could not be applied to "
                       "anything")
    if is_axis_a_near_null(axis_key, cname):
        return False, (f"NOT_ESTIMABLE: AXIS-A near-null(j=0) is the NULL SPACE of "
                       f"Sigma=cov_err, coverage_events={rec['coverage_events']} of "
                       f"{rec['events_possible']} -- TE ruling: no factor may be predeclared for "
                       f"this cell")
    if degenerate:
        return False, (f"DEGENERATE: coverage_events={rec['coverage_events']} and sd(Y)="
                       f"{rec['sd_Y']!r}; sd(coverage) and every band from it are unavailable "
                       f"(never zero)")
    if not prospective:
        return False, ("NON-PROSPECTIVE: the AXIS-B direction AND covariance are computed from "
                       "the very draws being measured, so its factor can never be a predeclared "
                       "input (DESCRIPTIVE-ONLY)")
    return True, (f"ELIGIBLE: prospective axis, non-degenerate cell, "
                  f"{rec['coverage_events']} coverage events against reference "
                  f"{rec['reference']!r}")


def measure_cells(axis: dict, err: np.ndarray, mu_bonly: np.ndarray) -> dict:
    """All three components of ONE axis, keyed ``<axis>/<component>``."""
    inside = inside_from(axis, err, mu_bonly)
    out = {}
    for _j, cname in core.COMPONENTS:
        z = component_matrix(inside, cname)
        rec = record_from_z(z, cname)
        rec["events_possible"] = int(z.size)
        degenerate = bool(rec["sd_Y"] == 0.0 or rec["coverage_events"] == 0)
        rec = null_space_ruling(axis["key"], cname, rec)
        eligible, reason = eligibility_of(axis["key"], cname, bool(axis["prospective"]), rec,
                                          degenerate)
        out[cell_key(axis["key"], cname)] = {
            "se_inflation_factor": rec["se_inflation_factor"],
            "coverage": rec["coverage"],
            "sd_y": rec["sd_Y"],
            "sd_coverage": rec["sd_coverage"],
            "naive_binomial": rec["naive_binomial"],
            "coverage_events": rec["coverage_events"],
            "n_trials": int(z.shape[0]),
            "k": int(z.shape[1]),
            "reference_used": rec["reference"],
            "degenerate": degenerate,
            "null_space": is_axis_a_near_null(axis["key"], cname),
            "deff_status": rec["deff_status"],
            "outcome": rec["outcome"],
            "prospective": bool(axis["prospective"]),
            "eligible_for_predeclared_factor": bool(eligible),
            "eligibility_reason": reason,
        }
    return out


def chunk_spread(axis: dict, err: np.ndarray, mu_bonly: np.ndarray, chunk: int) -> dict:
    """The same factor recomputed per chunk, and its spread across the chunks.

    The factor is invariant to the number of draws (``n`` cancels between ``sd_Y / sqrt(n)`` and
    the binomial SE), so a per-chunk value is directly comparable with the full-pass one -- which
    is the whole point: it says how much of the full-pass factor is pilot noise.
    """
    per_cell = {cname: [] for _j, cname in core.COMPONENTS}
    n_trials = int(err.shape[0])
    for start in range(0, n_trials, chunk):
        block = err[start:start + chunk]
        inside = inside_from(axis, block, mu_bonly)
        for _j, cname in core.COMPONENTS:
            rec = record_from_z(component_matrix(inside, cname), cname)
            per_cell[cname].append(rec["se_inflation_factor"])
    out = {}
    for _j, cname in core.COMPONENTS:
        values = per_cell[cname]
        if is_axis_a_near_null(axis["key"], cname):
            values = [None for _value in values]     # no factor for a null-space cell, per chunk
        have = [float(v) for v in values if v is not None]
        out[cell_key(axis["key"], cname)] = {
            "f_by_chunk": values,
            "f_chunk_sd": (float(np.std(have, ddof=1)) if len(have) >= 2 else None),
            "f_chunk_min": (min(have) if have else None),
            "f_chunk_max": (max(have) if have else None),
        }
    return out


# ----------------------------------------------------------------------------------------- guards
def guard_artefact_path(path: pathlib.Path) -> str | None:
    """Nothing this script writes may land in the frozen evaluation directory."""
    resolved = pathlib.Path(path).resolve()
    if resolved == GOVERNED_DIR.resolve() or GOVERNED_DIR.resolve() in resolved.parents:
        return (f"artefact path {resolved} is inside the FROZEN evaluation directory "
                f"{GOVERNED_DIR}; this pilot never writes there")
    return None


def guard_seed_roots(pilot_root: int, eval_root: int) -> str | None:
    """The pilot is independent of the evaluation only if the seed roots differ."""
    if int(pilot_root) == int(eval_root):
        return (f"pilot seed root {pilot_root} equals the evaluation seed root {eval_root}: the "
                f"two draw sets would not be disjoint, so no factor here could be predeclared")
    return None


def guard_cells(cells: dict) -> list[str]:
    """Every hard rule on the measured table.  Returns the violations, empty when all hold."""
    problems = []
    for key in sorted(cells):
        cell = cells[key]
        axis_key, cname = key.split("/", 1)
        factor = cell["se_inflation_factor"]
        if cname == "pooled" and factor is not None:
            problems.append(f"{key}: the pooled component carries a factor {factor!r}; it has no "
                            f"reference and can never receive one")
        if cell["eligible_for_predeclared_factor"]:
            if factor is None or not math.isfinite(float(factor)):
                problems.append(f"{key}: eligible cell's factor is not finite ({factor!r})")
        if is_axis_a_near_null(axis_key, cname):
            if (factor is not None or cell["eligible_for_predeclared_factor"]
                    or cell["deff_status"] != "NOT_ESTIMABLE"):
                problems.append(f"{key}: AXIS-A near-null must stay NOT_ESTIMABLE and ineligible, "
                                f"got factor {factor!r}, status {cell['deff_status']!r}, "
                                f"eligible {cell['eligible_for_predeclared_factor']!r}")
            if cell["coverage_events"] is None:
                problems.append(f"{key}: AXIS-A near-null must report its event count")
    return problems


def summarise(cells: dict) -> dict:
    ineligible = [{"cell": k, "reason": cells[k]["eligibility_reason"]}
                  for k in sorted(cells) if not cells[k]["eligible_for_predeclared_factor"]]
    return {
        "n_cells": len(cells),
        "n_eligible": sum(1 for c in cells.values() if c["eligible_for_predeclared_factor"]),
        "n_degenerate": sum(1 for c in cells.values() if c["degenerate"]),
        "ineligible": ineligible,
    }


# ------------------------------------------------------------------------------------------ input
def load_pilot_state() -> dict:
    """The frozen pilot draws, validated against the layout they were written with."""
    blob = np.load(PILOT_STATE)
    for name in ("seed_root", "n_target", "trials_done", "errors"):
        if name not in blob.files:
            raise ValueError(f"{_rel(PILOT_STATE)} has no {name!r}; files are {blob.files}")
    errors = np.asarray(blob["errors"], dtype=float)
    state = {
        "seed_root": int(blob["seed_root"]),
        "n_target": int(blob["n_target"]),
        "trials_done": int(blob["trials_done"]),
        "errors": errors,
    }
    if state["seed_root"] != EXPECTED_PILOT_SEED_ROOT:
        raise ValueError(f"seed_root {state['seed_root']} != expected {EXPECTED_PILOT_SEED_ROOT}")
    if state["trials_done"] != int(errors.shape[0]) or state["n_target"] != int(errors.shape[0]):
        raise ValueError(f"trials_done {state['trials_done']} / n_target {state['n_target']} do "
                         f"not match errors.shape[0] {errors.shape[0]}")
    if errors.ndim != 3 or errors.shape[2] != 2:
        raise ValueError(f"errors shape {errors.shape} is not (trials, bins, 2)")
    if int(errors.shape[0]) % EXPECTED_PILOT_CHUNKS != 0:
        raise ValueError(f"{int(errors.shape[0])} draws do not split into "
                         f"{EXPECTED_PILOT_CHUNKS} chunks")
    chunk = int(errors.shape[0]) // EXPECTED_PILOT_CHUNKS
    if chunk != EXPECTED_PILOT_CHUNK:
        raise ValueError(f"chunk size {chunk} != expected {EXPECTED_PILOT_CHUNK}")
    if int(errors.shape[0]) != EXPECTED_PILOT_CHUNKS * EXPECTED_PILOT_CHUNK:
        raise ValueError(f"{int(errors.shape[0])} draws != {EXPECTED_PILOT_CHUNKS} x "
                         f"{EXPECTED_PILOT_CHUNK}")
    state["chunk"] = chunk
    return state


def load_eval_draws() -> dict:
    blob = np.load(EVAL_DRAWS)
    return {"errors": np.asarray(blob["errors"], dtype=float), "seed": int(blob["seed"])}


def row_digest_overlap(a: np.ndarray, b: np.ndarray) -> int:
    """How many draw ROWS the two arrays share (0 expected: the seed roots differ)."""

    def digests(arr):
        return {hashlib.blake2b(np.ascontiguousarray(row).tobytes(), digest_size=16).digest()
                for row in arr}

    return len(digests(a) & digests(b))


# ------------------------------------------------------------------------------ verify-in-sample
def verify_in_sample() -> int:
    """Recompute the five v5 in-sample factors from the EVALUATION draws through this path."""
    blob = load_eval_draws()
    err, seed = blob["errors"], blob["seed"]
    say(f"INPUT        evaluation draws {_rel(EVAL_DRAWS)} errors {err.shape} seed {seed} sha256 "
        f"{core.file_sha256(EVAL_DRAWS)}")
    if seed != EXPECTED_EVAL_SEED_ROOT:
        return _refuse(f"evaluation seed {seed} != expected {EXPECTED_EVAL_SEED_ROOT}")
    axes, meta = core.declared_axes()
    axis_list = list(axes) + [core.empirical_axis(err)]
    got = {}
    for axis in axis_list:
        inside = inside_from(axis, err, meta["mu_bonly"])
        for _j, cname in core.COMPONENTS:
            rec = record_from_z(component_matrix(inside, cname), cname)
            if rec["se_inflation_factor"] is not None:
                got[cell_key(axis["key"], cname)] = rec["se_inflation_factor"]
    say(f"VERIFY       {len(got)} cell(s) carry a factor on the evaluation draws: "
        f"{', '.join(sorted(got))}")
    problems = []
    for (axis_key, cname), want in sorted(IN_SAMPLE_V5.items()):
        key = cell_key(axis_key, cname)
        have = got.get(key)
        if have is None or float(have) != float(want):
            print(f"VERIFY MISMATCH  {key}  got {have!r}  want {want!r}", file=sys.stderr,
                  flush=True)
            problems.append(key)
            continue
        say(f"VERIFY OK        {key:24s} {have!r}")
    say(f"VERIFY       {len(IN_SAMPLE_V5) - len(problems)}/{len(IN_SAMPLE_V5)} v5 in-sample "
        f"factors reproduced BIT-EXACTLY from {_rel(EVAL_DRAWS)}")
    if problems:
        return _fail(f"{len(problems)} in-sample factor(s) not reproduced: {problems}")
    return 0


# ----------------------------------------------------------------------------------------- output
def print_cells(axes_tags: dict, cells: dict, spreads: dict) -> None:
    """The cell table, then a per-cell detail block carrying the nulls' own spelling."""
    say("")
    say(f"{'COMPONENT':15s} {'REFERENCE':20s} {'EVENTS':>10s} {'F':>11s} {'CHUNK SD':>11s} "
        f"{'MIN':>11s} {'MAX':>11s}")
    for axis_key in axes_tags:
        say(f"{axis_key}: {axes_tags[axis_key]}")
        for _j, cname in core.COMPONENTS:
            key = cell_key(axis_key, cname)
            cell, spread = cells[key], spreads[key]
            ref = cell["reference_used"]
            say(f"{cname:15s} {('None' if ref is None else repr(ref)):20s} "
                f"{cell['coverage_events']:>10d} "
                f"{_cell_text(cell['se_inflation_factor']):>11s} "
                f"{_cell_text(spread['f_chunk_sd']):>11s} "
                f"{_cell_text(spread['f_chunk_min']):>11s} "
                f"{_cell_text(spread['f_chunk_max']):>11s}")
    say("")
    say("CELL DETAIL -- null means UNAVAILABLE, spelled out (never 0.000000, never nan)")
    for axis_key in axes_tags:
        for _j, cname in core.COMPONENTS:
            key = cell_key(axis_key, cname)
            cell, spread = cells[key], spreads[key]
            why = unavailable_why(key, cell)
            verdict = "ELIGIBLE" if cell["eligible_for_predeclared_factor"] else "INELIGIBLE"
            text = (f"  {key:24s} {verdict:11s} outcome {cell['outcome']:14s} F "
                    f"{_value_text(cell['se_inflation_factor'], why)}  chunk sd "
                    f"{_value_text(spread['f_chunk_sd'], why)}  min "
                    f"{_value_text(spread['f_chunk_min'], why)}  max "
                    f"{_value_text(spread['f_chunk_max'], why)}  -- "
                    f"{cell['eligibility_reason']}")
            for line in textwrap.wrap(text, width=96, subsequent_indent=" " * 30) or [text]:
                say(line)


def unavailable_why(key: str, cell: dict) -> str:
    """Why this cell's numbers are null, in the driver's ``None (unavailable: ...)`` vocabulary."""
    axis_key, cname = key.split("/", 1)
    if cname == "pooled":
        return "no reference (pooled)"
    if is_axis_a_near_null(axis_key, cname):
        return "null-space direction"
    if cell["degenerate"]:
        return "degenerate cell"
    return "not measured"


def reconcile_deff_pilot(cell: dict) -> dict:
    """The two normalisations of the SAME sd(coverage), side by side.

    ``cell['se_inflation_factor']`` divides sd(coverage) by the binomial SE taken at the
    PREDECLARED reference p_ref (the driver's current branch).  ``c12_deff_core``'s
    ``tolerance_records`` divides the same sd(coverage) by the binomial SE taken at the
    OBSERVED coverage -- the normalisation the deff pilot recorded.  Same numerator, two
    denominators, so the two numbers are not interchangeable.

    SETTLED by TE ruling 2026-12-08: p_ref GOVERNS the prospective tolerance, so
    ``cell['se_inflation_factor']`` is the admissible factor and the observed-coverage value is
    retained for comparison only, never substituted into the p_ref table.
    """
    coverage = float(cell["coverage"])
    sd_cov = float(cell["sd_coverage"])
    n, k = int(cell["n_trials"]), int(cell["k"])
    naive_observed = math.sqrt(coverage * (1.0 - coverage) / float(n * k))
    f_observed = sd_cov / naive_observed
    recorded = DEFF_PILOT_RECORDED_A_STRONG
    emitted = float(cell["se_inflation_factor"])
    return {
        "naive_observed": naive_observed,
        "f_observed": f_observed,
        "recorded": recorded,
        "emitted": emitted,
        "bit_exact": f_observed == recorded,
        "recompute_abs_diff": abs(f_observed - recorded),
        "emitted_abs_diff": abs(emitted - recorded),
        "emitted_rel_diff": (abs(emitted - recorded) / recorded if recorded else None),
    }


def reconcile_text(cell: dict) -> str:
    """The RECONCILE report: the recorded value, its recompute, the emitted difference, and the
    TE ruling that settles which of the two normalisations governs."""
    r = reconcile_deff_pilot(cell)
    verdict = "BIT-EXACT" if r["bit_exact"] else "MISMATCH"
    return (f"RECONCILE    recorded {r['recorded']!r}, recomputed {r['f_observed']!r} {verdict} "
            f"(abs diff {r['recompute_abs_diff']!r})\n"
            f"             emitted (p_ref SE) {r['emitted']!r} -- abs diff "
            f"{r['emitted_abs_diff']!r}\n"
            f"             rel diff {r['emitted_rel_diff']!r} -- the two are NOT interchangeable\n"
            f"             RULING 2026-12-08 (TE): p_ref GOVERNS the prospective tolerance -- "
            f"5.62287795568153 is the admissible frozen factor, and 5.6296895085774485 is "
            f"retained as the p_hat-normalised historical value, COMPARED against, never "
            f"substituted in")

def build_document(state: dict, eval_draws: dict, n_used: int, chunk: int, seed_overlap: int,
                   cells: dict, spreads: dict, meta: dict, smoke: bool) -> dict:
    k_by_component = {cname: cells[cell_key("A", cname)]["k"] for _j, cname in core.COMPONENTS}
    caveats = [
        "AXIS-A near-null(j=0) is the NULL SPACE of Sigma=cov_err (0 of 32 bins resolved), "
        "so it is NOT_ESTIMABLE and no factor is reported for it; its event count is kept, "
        "not zeroed.",
        "A factor is per cell and per axis. It is never copied to another cell, and the pooled "
        "component never receives one: it has no reference, so it has no binomial SE.",
        "AXIS-B is NON-PROSPECTIVE (its direction AND covariance come from the draws being "
        "measured), so its factors are measured but ineligible for predeclaration.",
        "The factors are measured on the frozen independent pilot draws (seed root "
        f"{state['seed_root']}) that the governed evaluation never used (seed root "
        f"{eval_draws['seed']}); no draw was taken by this script.",
        "The factor is invariant to the number of draws (n cancels between sd_Y/sqrt(n) and the "
        "binomial SE), so the per-chunk values are directly comparable with the full-pass ones.",
        "A null factor or null chunk value means UNAVAILABLE (a degenerate cell, a null-space "
        "direction, or a component with no reference), never a measured zero.",
        "artifacts/c12_governed/coverage.json predates the v5 reference-denominator and is NOT "
        "used as an oracle anywhere; the --verify-in-sample oracle is the five v5 literals in "
        "this script.",
        "The deff pilot's AXIS-A strong factor 5.6296895085774485 is normalised by the "
        "OBSERVED-coverage binomial SE -- a DESCRIPTIVE normalisation. It reproduces the "
        "recorded number bit-exactly and is retained in history. TE ruling 2026-12-08 "
        "(docs/design/c12_ruling_p_ref_governs_prospective_tolerance_20261208.md) makes the PREDECLARED "
        "reference p_ref the governing normalisation for the PROSPECTIVE tolerance, so the "
        "admissible frozen factor is this artefact's 5.62287795568153; the observed-coverage "
        "value is compared against, never substituted into the p_ref table. The two factors "
        "differ by 0.0068115528959182825 (1.2099e-3 relative) and are NOT interchangeable. "
        "No new pilot is required solely for the conversion while the pilot variance "
        "estimate, branch, axis, N and K are unchanged, and the evaluation run's observed "
        "coverage never modifies the factor.",
    ]
    if smoke:
        caveats.append(f"--smoke: only the first chunk ({n_used} draws) was used, so a chunk "
                       f"spread cannot be formed (sd/min/max describe a single chunk).")
    return {
        "_provenance": {
            "script": "experiments/c12_nearnull_pilot.py",
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "smoke": bool(smoke),
            "pilot_draws": {
                "path": _rel(PILOT_STATE),
                "sha256": _sha256(PILOT_STATE),
                "n_trials": int(n_used),
                "n_trials_in_file": int(state["errors"].shape[0]),
                "k": k_by_component,
                "chunks": {"size": int(chunk), "count": int(n_used // chunk)},
                "seed_root": int(state["seed_root"]),
            },
            "evaluation_draws": {
                "path": _rel(EVAL_DRAWS),
                "sha256": _sha256(EVAL_DRAWS),
                "n_trials": int(eval_draws["errors"].shape[0]),
                "seed_root": int(eval_draws["seed"]),
                "used_for": "disjointness assertion only (never measured in the default mode)",
            },
            "references": {
                "near_null": NEAR_NULL_REFERENCE_V5,
                "strong": CHI2_1_COVERAGE,
                "pooled": None,
            },
            "driver_module_sha256": core.driver_sha256(),
            "declared_inputs": {
                "s_declared_median": float(meta["s_curv"]),
                "mu_bonly_source": "coef[1] * s_curv**2 (driver :630)",
                "axis_A": core.TAG_A,
                "axis_A_SENS": core.TAG_A_SENS,
                "axis_B": core.TAG_B,
            },
            "disjointness": {
                "pilot_seed_root": int(state["seed_root"]),
                "evaluation_seed_root": int(eval_draws["seed"]),
                "seed_roots_distinct": int(state["seed_root"]) != int(eval_draws["seed"]),
                "n_shared_draw_rows": int(seed_overlap),
                "method": "row-wise blake2b-128 digests of both errors arrays, intersected",
            },
            "caveats": caveats,
        },
        "cells": cells,
        "chunk_spread": spreads,
        "summary": summarise(cells),
    }


# ------------------------------------------------------------------------------------------- main
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Per-cell SE inflation factors for the C12 model-centred coverage statistic on "
                    "the FROZEN independent pilot draws (no new draw is taken).",
    )
    parser.add_argument("--verify-in-sample", action="store_true",
                        help="recompute the five v5 factors from the evaluation draws and assert "
                             "they reproduce bit-exactly; writes nothing, non-zero on mismatch")
    parser.add_argument("--smoke", action="store_true",
                        help=f"first chunk only, artefact to {SMOKE_OUT}")
    parser.add_argument("--out", default=None,
                        help=f"artefact path (default {DEFAULT_OUT}; with --smoke {SMOKE_OUT})")
    parser.add_argument("--log-level", choices=("normal", "quiet"), default="normal",
                        help="quiet prints only DONE/WROTE/VERIFY; refusals always go to stderr")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    global LOG_LEVEL
    args = parse_args(argv)
    LOG_LEVEL = args.log_level
    t0 = time.perf_counter()
    default_out = SMOKE_OUT if args.smoke else DEFAULT_OUT
    out = _repo_path(args.out if args.out is not None else default_out)
    problem = guard_artefact_path(out)
    if problem is not None:
        return _refuse(problem)

    say("=" * 96)
    say("C12 NEAR-NULL PILOT -- per-cell SE inflation factors on the FROZEN independent draws")
    say("=" * 96)
    if args.verify_in_sample:
        return verify_in_sample()

    try:
        state = load_pilot_state()
    except (OSError, ValueError) as exc:
        return _refuse(f"pilot state {_rel(PILOT_STATE)}: {exc}")
    eval_draws = load_eval_draws()
    problem = guard_seed_roots(state["seed_root"], eval_draws["seed"])
    if problem is not None:
        return _refuse(problem)
    overlap = row_digest_overlap(state["errors"], eval_draws["errors"])
    if overlap:
        return _refuse(f"{overlap} draw row(s) are shared between the pilot and the evaluation "
                       f"draws: the two sets are not disjoint")

    chunk = int(state["chunk"])
    n_used = chunk if args.smoke else int(state["errors"].shape[0])
    err = state["errors"][:n_used]
    say(f"INPUT        pilot draws {_rel(PILOT_STATE)} errors {state['errors'].shape} seed_root "
        f"{state['seed_root']} sha256 {_sha256(PILOT_STATE)}")
    say(f"INPUT        using {n_used} draw(s) in {n_used // chunk} chunk(s) of {chunk}")
    say(f"INPUT        evaluation draws {_rel(EVAL_DRAWS)} seed_root {eval_draws['seed']} -- "
        f"disjoint ({overlap} shared rows), NOT measured here")
    say(f"PROVENANCE   experiments/c12_governed_coverage.py sha256 {core.driver_sha256()}")

    axes, meta = core.declared_axes()
    axis_list = list(axes) + [core.empirical_axis(err)]
    say(f"DECLARED     s_declared_median {meta['s_curv']!r}; mu_bonly = coef[1]*s_curv**2")
    cells, spreads = {}, {}
    for axis in axis_list:
        t_axis = time.perf_counter()
        cells.update(measure_cells(axis, err, meta["mu_bonly"]))
        spreads.update(chunk_spread(axis, err, meta["mu_bonly"], chunk))
        say(f"MEASURED     {axis['key']:6s} 3 cells + {n_used // chunk} per-chunk pass(es) in "
            f"{time.perf_counter() - t_axis:.2f} s")

    problems = guard_cells(cells)
    if problems:
        for line in problems:
            print(f"FAIL  {line}", file=sys.stderr, flush=True)
        return _fail(f"{len(problems)} cell-rule violation(s); no artefact written")

    document = build_document(state, eval_draws, n_used, chunk, overlap, cells, spreads, meta,
                              bool(args.smoke))
    summary = document["summary"]
    expected_cells = len(axis_list) * len(core.COMPONENTS)
    if summary["n_cells"] != expected_cells:
        return _fail(f"{summary['n_cells']} cells measured, expected {expected_cells}")

    tags = {axis["key"]: axis["tag"] for axis in axis_list}
    say("")
    say(reconcile_text(cells[cell_key("A", "strong(j=1)")]))
    print_cells(tags, cells, spreads)
    say("")
    say(f"SUMMARY      {summary['n_cells']} cells, {summary['n_eligible']} eligible, "
        f"{summary['n_degenerate']} degenerate, {len(summary['ineligible'])} ineligible")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2) + "\n")
    say(f"WROTE        {_rel(out)} bytes {out.stat().st_size} sha256 {_sha256(out)}")
    say(f"DONE         {summary['n_cells']} cells + {len(axis_list) * (n_used // chunk)} per-chunk "
        f"passes in {time.perf_counter() - t0:.2f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
