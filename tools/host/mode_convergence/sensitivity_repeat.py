#!/usr/bin/env python3
"""Baseline-vs-repeat sensitivity study for the 2-D mode-convergence closure gap.

Read-only.  Reads the baseline case records from ``out/cases`` and the three
repeat generations of the selected subset from
``out/repeat/2026_12_14/r{1,2,3}/cases``, then writes exactly two CSV files
into ``docs/design``:

  * ``repeatability_sensitivity_2026_12_15.csv``        (analysis table)
  * ``repeatability_sensitivity_2026_12_15_inputs.csv`` (provenance table)

Nothing under ``out/`` is written and no existing file is modified.

Conventions
-----------
  gap        := beta(pec_box) - beta(open)      [rad/m]  (closure gap)
  width_diff := beta(W_max)   - beta(W_min)     [rad/m]
  change     := value(r1)     - value(baseline)
  every float is serialised with ``repr`` so each value round-trips exactly
  ``NOT DETERMINED`` marks a quantity whose repeat-generation record is not
  part of the repeat selection (baseline-only evidence)
  ``rel_change`` = change / baseline has no dedicated column, so it is reported
  in the ``note`` column of every row that has a numeric baseline
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

TAG_DEFAULT = "repeatability_sensitivity_2026_12_15"

CSV_A_HEADER = (
    "quantity_id",
    "kind",
    "closure",
    "eps",
    "dx_mm",
    "H_mm",
    "W_mm",
    "widths_mm",
    "baseline",
    "r1",
    "r2",
    "r3",
    "change",
    "r2_equals_r1",
    "r3_equals_r1",
    "note",
)

CSV_B_HEADER = (
    "case_key",
    "generation",
    "file_sha256",
    "spec_hash",
    "timestamp",
    "beta",
)

GENERATIONS = ("baseline", "r1", "r2", "r3")
REPEAT_GENERATIONS = ("r1", "r2", "r3")

CONTROL_CLOSURES = ("open", "pec_box")
CONTROL_W = 6.4
CONTROL_H = 2.4
CONTROL_EPS = (1.0, 4.4)
CONTROL_DX = (0.4, 0.2, 0.1333)
CONTROL_BASELINE_ONLY_MARK = "W6.4mm_H2.4mm_dx0.1333mm"

NOT_DETERMINED = "NOT DETERMINED"

# dx steps between the uniform-fill control records (single closure per row):
# (label, coarser dx, finer dx, whether the repeat generations hold both records)
DX_STEP_PAIRS = (
    ("0.4to0.2", 0.4, 0.2, True),
    ("0.2to0.1333", 0.2, 0.1333, False),
)

# expected dx_step baselines, asserted bit-exactly (repr comparison)
DX_STEP_BASELINE_ASSERT = {
    "S:open_eps1.0_0.4to0.2": 2.829665390891023e-10,
    "S:pec_box_eps1.0_0.4to0.2": 1.6279813053188263e-09,
    "S:open_eps4.4_0.4to0.2": -1.454054654459469e-10,
    "S:pec_box_eps4.4_0.4to0.2": -6.492086868092883e-10,
    "S:open_eps1.0_0.2to0.1333": -5.657000201608753e-09,
    "S:pec_box_eps1.0_0.2to0.1333": -1.779625335984747e-10,
    "S:open_eps4.4_0.2to0.1333": 1.507657998445211e-09,
    "S:pec_box_eps4.4_0.2to0.1333": 2.058925474557327e-09,
}


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="baseline-vs-repeat sensitivity study (read-only)")
    parser.add_argument("--repo-root", default=None,
                        help="workspace root (default: discovered from this script)")
    parser.add_argument("--baseline-dir", default=None,
                        help="baseline case directory (default: <repo>/out/cases)")
    parser.add_argument("--repeat-root", default=None,
                        help="repeat root (default: <repo>/out/repeat/2026_12_14)")
    parser.add_argument("--out-dir", default=None,
                        help="output directory (default: <repo>/docs/design)")
    parser.add_argument("--tag", default=TAG_DEFAULT,
                        help="output base name (default: %s)" % TAG_DEFAULT)
    return parser.parse_args(argv)


def find_repo_root(explicit):
    """Repository root: the ancestor that holds ``docs/design``."""
    if explicit:
        return Path(explicit).resolve()
    here = Path(__file__).resolve()
    for candidate in list(here.parents)[1:7]:
        if (candidate / "docs" / "design").is_dir():
            return candidate
    return here.parents[3]


def script_dir():
    """Directory holding this script; the solver ``out`` tree lives here."""
    return Path(__file__).resolve().parent


def num(value):
    return repr(float(value))


def rel(change, base):
    if change is None or base is None or base == 0.0:
        return "n/a"
    return num(change / base)


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_lines(path):
    with path.open("r", encoding="utf-8") as handle:
        return sum(1 for _ in handle)


def extract_beta(record, path):
    result = record.get("result")
    if not isinstance(result, dict) or "beta" not in result:
        raise SystemExit("record %s has no result.beta" % path)
    return float(result["beta"])


def load_case(path):
    raw = path.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    key = record.get("key")
    if key != path.stem:
        raise SystemExit("key/stem mismatch in %s: key=%r stem=%r"
                         % (path, key, path.stem))
    spec = record.get("spec")
    if not isinstance(spec, dict):
        raise SystemExit("record %s has no spec object" % path)
    return {
        "path": path,
        "key": key,
        "file_sha256": hashlib.sha256(raw).hexdigest(),
        "spec": spec,
        "spec_hash": record.get("spec_hash", ""),
        "timestamp": record.get("timestamp", ""),
        "beta": extract_beta(record, path),
    }


def geometry(inst):
    spec = inst["spec"]
    return (
        spec["closure"],
        float(spec["eps_r"]),
        float(spec["dx_mm"]),
        float(spec["box_h_mm"]),
        float(spec["box_w_mm"]),
    )


def is_control(inst):
    return "uniform_eps" in inst["spec"] or inst["key"].endswith("_uniform")


def control_key(closure, dx, eps):
    return "%s__W%gmm_H%gmm_dx%gmm__eps%g_uniform" % (
        closure, CONTROL_W, CONTROL_H, dx, eps)


# --------------------------------------------------------------------------- #
# input collection
# --------------------------------------------------------------------------- #
def collect(baseline_dir, repeat_root):
    repeats = {}
    for generation in REPEAT_GENERATIONS:
        directory = repeat_root / generation / "cases"
        if not directory.is_dir():
            raise SystemExit("missing repeat generation directory: %s" % directory)
        table = {}
        for path in sorted(directory.glob("*.json")):
            inst = load_case(path)
            if inst["key"] in table:
                raise SystemExit("duplicate repeat key %r in %s"
                                 % (inst["key"], generation))
            table[inst["key"]] = inst
        repeats[generation] = table

    if not repeats["r1"]:
        raise SystemExit("no repeat case records found under %s" % repeat_root)

    selected = sorted(repeats["r1"])
    for generation in REPEAT_GENERATIONS:
        if sorted(repeats[generation]) != selected:
            raise SystemExit("repeat generation %s key set differs from r1"
                             % generation)
    # Baseline key set: the repeat selection plus the baseline-only dx=0.1333 mm
    # uniform-fill control records.  No other baseline record is read (two of
    # them are unsolved: status 'skipped_budget', result null).
    baseline_paths = {path.stem: path
                      for path in sorted(baseline_dir.glob("*.json"))}
    control_only = sorted(key for key in baseline_paths
                          if CONTROL_BASELINE_ONLY_MARK in key)
    if len(control_only) != 4:
        raise SystemExit("expected exactly 4 baseline-only dx0.1333mm control "
                         "records, found %d: %r"
                         % (len(control_only), control_only))

    baseline = {}
    for key in sorted(set(selected) | set(control_only)):
        path = baseline_paths.get(key)
        if path is None:
            raise SystemExit("baseline record missing for key %r" % key)
        inst = load_case(path)
        if inst["beta"] is None:
            raise SystemExit("record %s has no numeric result.beta" % path)
        baseline[key] = inst
    return baseline, repeats, selected, control_only


def beta_table(baseline, repeats, selected):
    betas = {}
    input_rows = []
    for key in selected:
        per = {"baseline": baseline[key]["beta"]}
        for generation in REPEAT_GENERATIONS:
            per[generation] = repeats[generation][key]["beta"]
        betas[key] = per
        for generation in GENERATIONS:
            inst = (baseline[key] if generation == "baseline"
                    else repeats[generation][key])
            input_rows.append([
                key,
                generation,
                inst["file_sha256"],
                inst["spec_hash"],
                inst["timestamp"],
                num(inst["beta"]),
            ])
    return betas, input_rows


# --------------------------------------------------------------------------- #
# analysis rows
# --------------------------------------------------------------------------- #
def blank_row():
    return {name: "" for name in CSV_A_HEADER}


def fill_values(row, values):
    """values: {generation: float or None}; None means NOT DETERMINED."""
    base = values.get("baseline")
    r1 = values.get("r1")
    for generation in GENERATIONS:
        value = values.get(generation)
        row[generation] = NOT_DETERMINED if value is None else num(value)
    if base is None or r1 is None:
        row["change"] = NOT_DETERMINED
        row["r2_equals_r1"] = NOT_DETERMINED
        row["r3_equals_r1"] = NOT_DETERMINED
        return row
    row["change"] = num(r1 - base)
    r2 = values.get("r2")
    r3 = values.get("r3")
    row["r2_equals_r1"] = (NOT_DETERMINED if r2 is None else repr(r2 == r1))
    row["r3_equals_r1"] = (NOT_DETERMINED if r3 is None else repr(r3 == r1))
    return row


def values_note(values):
    base = values.get("baseline")
    r1 = values.get("r1")
    if base is None or r1 is None:
        return ("NOT DETERMINED: the repeat-generation record needed for this "
                "quantity is outside the repeat selection (baseline only)")
    parts = ["rel_change=%s" % rel(r1 - base, base)]
    for generation in ("r2", "r3"):
        value = values.get(generation)
        parts.append("%s_minus_baseline=%s"
                     % (generation, NOT_DETERMINED if value is None
                        else num(value - base)))
    return "; ".join(parts)


def record_rows(baseline, betas, selected):
    rows = []
    for key in selected:
        closure, eps, dx, H, W = geometry(baseline[key])
        per = betas[key]
        row = blank_row()
        row["quantity_id"] = "record_beta__%s" % key
        row["kind"] = "record_beta"
        row["closure"] = closure
        row["eps"] = num(eps)
        row["dx_mm"] = num(dx)
        row["H_mm"] = num(H)
        row["W_mm"] = num(W)
        fill_values(row, per)
        row["note"] = values_note(per)
        rows.append(row)
    return rows


def control_gap_rows(baseline, betas):
    rows = []
    for eps in CONTROL_EPS:
        for dx in sorted(CONTROL_DX, reverse=True):
            open_key = control_key("open", dx, eps)
            pec_key = control_key("pec_box", dx, eps)
            values = {}
            if open_key in baseline and pec_key in baseline:
                values["baseline"] = (baseline[pec_key]["beta"]
                                      - baseline[open_key]["beta"])
            else:
                values["baseline"] = None
            in_selection = open_key in betas and pec_key in betas
            for generation in REPEAT_GENERATIONS:
                values[generation] = (
                    betas[pec_key][generation] - betas[open_key][generation]
                    if in_selection else None)
            row = blank_row()
            row["quantity_id"] = "control_gap__eps%g__dx%gmm" % (eps, dx)
            row["kind"] = "control_gap"
            row["closure"] = "pec_box-open"
            row["eps"] = num(eps)
            row["dx_mm"] = num(dx)
            row["H_mm"] = num(CONTROL_H)
            row["W_mm"] = num(CONTROL_W)
            fill_values(row, values)
            note = values_note(values)
            if not in_selection:
                note = ("%s; control records %s and %s are not part of the "
                        "repeat selection" % (note, open_key, pec_key))
            row["note"] = note
            rows.append(row)
    return rows


def closure_gap_rows(baseline, betas, selected):
    pairs = {}
    for key in selected:
        inst = baseline[key]
        if is_control(inst):
            continue
        closure, eps, dx, H, W = geometry(inst)
        pairs.setdefault((eps, dx, H, W), {})[closure] = key

    rows = []
    unpaired = []
    for geom_key in sorted(pairs):
        eps, dx, H, W = geom_key
        pair = pairs[geom_key]
        if set(pair) != {"open", "pec_box"}:
            unpaired.append((geom_key, tuple(sorted(pair))))
            continue
        open_key, pec_key = pair["open"], pair["pec_box"]
        values = {"baseline": (baseline[pec_key]["beta"]
                               - baseline[open_key]["beta"])}
        for generation in REPEAT_GENERATIONS:
            values[generation] = (betas[pec_key][generation]
                                  - betas[open_key][generation])
        row = blank_row()
        row["quantity_id"] = ("closure_gap__eps%g__dx%gmm__H%gmm__W%gmm"
                              % (eps, dx, H, W))
        row["kind"] = "closure_gap"
        row["closure"] = "pec_box-open"
        row["eps"] = num(eps)
        row["dx_mm"] = num(dx)
        row["H_mm"] = num(H)
        row["W_mm"] = num(W)
        fill_values(row, values)
        row["note"] = values_note(values)
        rows.append(row)
    return rows, unpaired


def width_diff_rows(baseline, betas, selected):
    groups = {}
    for key in selected:
        inst = baseline[key]
        if is_control(inst):
            continue
        closure, eps, dx, H, W = geometry(inst)
        groups.setdefault((closure, eps, dx, H), {})[W] = key

    rows = []
    step_rows = []
    for group_key in sorted(groups):
        closure, eps, dx, H = group_key
        widths = sorted(groups[group_key])
        if len(widths) < 2:
            continue
        for w_a, w_b in zip(widths, widths[1:]):
            k_a = groups[group_key][w_a]
            k_b = groups[group_key][w_b]
            values = {"baseline": baseline[k_b]["beta"] - baseline[k_a]["beta"]}
            for generation in REPEAT_GENERATIONS:
                values[generation] = (betas[k_b][generation]
                                      - betas[k_a][generation])
            row = blank_row()
            row["quantity_id"] = ("W:%s_dx%s_H%s_%gto%g"
                                  % (closure, num(dx), num(H), w_a, w_b))
            row["kind"] = "width_step"
            row["closure"] = closure
            row["eps"] = num(eps)
            row["dx_mm"] = num(dx)
            row["H_mm"] = num(H)
            row["W_mm"] = ""
            row["widths_mm"] = ";".join(num(w) for w in widths)
            fill_values(row, values)
            row["note"] = ("%s; diff=beta(W=%s)-beta(W=%s)"
                           % (values_note(values), num(w_b), num(w_a)))
            step_rows.append(row)
        w_min, w_max = widths[0], widths[-1]
        k_min = groups[group_key][w_min]
        k_max = groups[group_key][w_max]
        values = {"baseline": baseline[k_max]["beta"] - baseline[k_min]["beta"]}
        for generation in REPEAT_GENERATIONS:
            values[generation] = (betas[k_max][generation]
                                  - betas[k_min][generation])
        row = blank_row()
        row["quantity_id"] = ("width_diff__%s__eps%g__dx%gmm__H%gmm"
                              % (closure, eps, dx, H))
        row["kind"] = "width_diff"
        row["closure"] = closure
        row["eps"] = num(eps)
        row["dx_mm"] = num(dx)
        row["H_mm"] = num(H)
        row["W_mm"] = ""
        row["widths_mm"] = ";".join(num(w) for w in widths)
        fill_values(row, values)
        row["note"] = ("%s; diff=beta(W=%s)-beta(W=%s)"
                       % (values_note(values), num(w_max), num(w_min)))
        rows.append(row)
    return rows, step_rows


def dx_step_rows(baseline, betas):
    """dx step beta(dx_finer) - beta(dx_coarser) for one closure at a time.

    The 0.2 -> 0.1333 mm step pairs a repeat-selected control record with a
    baseline-only one, so its repeat generations cannot be formed (the row
    falls out as NOT DETERMINED through fill_values()).
    """
    rows = []
    for closure in CONTROL_CLOSURES:
        for eps in CONTROL_EPS:
            for label, dx_from, dx_to, has_repeats in DX_STEP_PAIRS:
                coarser_key = control_key(closure, dx_from, eps)
                finer_key = control_key(closure, dx_to, eps)
                values = {"baseline": None}
                if coarser_key in baseline and finer_key in baseline:
                    values["baseline"] = (baseline[finer_key]["beta"]
                                          - baseline[coarser_key]["beta"])
                in_selection = coarser_key in betas and finer_key in betas
                if has_repeats and not in_selection:
                    raise SystemExit(
                        "dx_step %s: control records %s and %s are missing from "
                        "the repeat selection"
                        % (label, coarser_key, finer_key))
                for generation in REPEAT_GENERATIONS:
                    values[generation] = (
                        betas[finer_key][generation]
                        - betas[coarser_key][generation]
                        if has_repeats and in_selection else None)
                row = blank_row()
                row["quantity_id"] = ("S:%s_eps%s_%s"
                                      % (closure, num(eps), label))
                row["kind"] = "dx_step" if has_repeats else "dx_step_undetermined"
                row["closure"] = closure
                row["eps"] = num(eps)
                row["dx_mm"] = num(dx_to)
                row["H_mm"] = num(CONTROL_H)
                row["W_mm"] = ""
                row["widths_mm"] = ""
                fill_values(row, values)
                row["note"] = values_note(values)
                rows.append(row)
    assert_dx_step_baselines(rows)
    return rows


def assert_dx_step_baselines(rows):
    if len(rows) != len(DX_STEP_BASELINE_ASSERT):
        raise SystemExit("expected %d dx_step rows, built %d"
                         % (len(DX_STEP_BASELINE_ASSERT), len(rows)))
    for row in rows:
        quantity_id = row["quantity_id"]
        expected = DX_STEP_BASELINE_ASSERT.get(quantity_id)
        if expected is None:
            raise SystemExit("unexpected dx_step quantity_id %r" % quantity_id)
        actual = row["baseline"]
        if actual == NOT_DETERMINED or repr(float(actual)) != repr(expected):
            raise SystemExit("dx_step baseline mismatch for %s: got %s, "
                             "expected %s"
                             % (quantity_id, actual, repr(expected)))
    return None


# --------------------------------------------------------------------------- #
# output
# --------------------------------------------------------------------------- #
def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            if isinstance(row, dict):
                writer.writerow([row[name] for name in header])
            else:
                writer.writerow(list(row))


def drift_summary(betas, generation):
    best_key = None
    best_value = None
    nonzero = 0
    for key in sorted(betas):
        delta = betas[key][generation] - betas[key]["baseline"]
        if delta != 0.0:
            nonzero += 1
        if best_value is None or abs(delta) > abs(best_value):
            best_key, best_value = key, delta
    return best_key, best_value, nonzero


def main(argv=None):
    args = parse_args(argv)
    repo = find_repo_root(args.repo_root)
    mode_dir = script_dir()
    baseline_dir = (Path(args.baseline_dir).resolve() if args.baseline_dir
                    else mode_dir / "out" / "cases")
    repeat_root = (Path(args.repeat_root).resolve() if args.repeat_root
                   else mode_dir / "out" / "repeat" / "2026_12_14")
    out_dir = (Path(args.out_dir).resolve() if args.out_dir
               else repo / "docs" / "design")

    for read_only_root in ((repo / "out").resolve(),
                           (mode_dir / "out").resolve()):
        if out_dir == read_only_root or read_only_root in out_dir.parents:
            raise SystemExit("refusing to write under %s (read-only study)"
                             % read_only_root)

    baseline, repeats, selected, control_baseline_only = collect(
        baseline_dir, repeat_root)
    betas, input_rows = beta_table(baseline, repeats, selected)

    control_rows = control_gap_rows(baseline, betas)
    closure_rows, unpaired = closure_gap_rows(baseline, betas, selected)
    width_rows, width_step_rows = width_diff_rows(baseline, betas, selected)
    rec_rows = record_rows(baseline, betas, selected)
    dx_rows = dx_step_rows(baseline, betas)

    rows = []
    rows.extend(control_rows)
    rows.extend(closure_rows)
    rows.extend(width_rows)
    rows.extend(width_step_rows)
    rows.extend(rec_rows)
    rows.extend(dx_rows)

    analysis_path = out_dir / ("%s.csv" % args.tag)
    inputs_path = out_dir / ("%s_inputs.csv" % args.tag)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(analysis_path, CSV_A_HEADER, rows)
    write_csv(inputs_path, CSV_B_HEADER, input_rows)

    script_path = Path(__file__).resolve()
    lines = []
    add = lines.append

    add("== sensitivity_repeat.py: baseline-vs-repeat sensitivity study ==")
    add("script            : %s" % script_path)
    add("script_sha256     : %s" % sha256_file(script_path))
    add("repo_root         : %s" % repo)
    add("mode_dir          : %s" % mode_dir)
    add("baseline_dir      : %s" % baseline_dir)
    add("repeat_root       : %s" % repeat_root)
    add("baseline_records  : %d (repeat selection + %d baseline-only "
        "dx0.1333mm controls)" % (len(baseline), len(control_baseline_only)))
    add("selected_keys     : %d" % len(selected))
    add("analysis_csv      : %s" % analysis_path)
    add("analysis_sha256   : %s" % sha256_file(analysis_path))
    add("analysis_lines    : %d (%d data rows)" % (count_lines(analysis_path),
                                                   len(rows)))
    add("inputs_csv        : %s" % inputs_path)
    add("inputs_sha256     : %s" % sha256_file(inputs_path))
    add("inputs_lines      : %d (%d data rows)" % (count_lines(inputs_path),
                                                   len(input_rows)))
    dx_step_determined = sum(1 for r in dx_rows if r["kind"] == "dx_step")
    add("rows_by_kind      : control_gap=%d closure_gap=%d width_diff=%d "
        "width_step=%d record_beta=%d dx_step=%d dx_step_undetermined=%d"
        % (len(control_rows), len(closure_rows), len(width_rows),
           len(width_step_rows), len(rec_rows), dx_step_determined,
           len(dx_rows) - dx_step_determined))

    add("")
    add("-- per-record beta drift vs baseline (%d selected keys) --" % len(selected))
    for generation in REPEAT_GENERATIONS:
        key, value, nonzero = drift_summary(betas, generation)
        add("%s: max |beta - beta_baseline| = %s at %s ; non-zero: %d/%d"
            % (generation, num(value), key, nonzero, len(selected)))
    same_r2 = sum(1 for k in selected if betas[k]["r2"] == betas[k]["r1"])
    same_r3 = sum(1 for k in selected if betas[k]["r3"] == betas[k]["r1"])
    add("r2 == r1 exactly for %d/%d keys ; r3 == r1 exactly for %d/%d keys"
        % (same_r2, len(selected), same_r3, len(selected)))

    add("")
    add("-- closure gap beta(pec_box) - beta(open), uniform control box "
        "W=%s H=%s --" % (num(CONTROL_W), num(CONTROL_H)))
    for row in control_rows:
        add("%s eps=%s dx=%s | base=%s | r1=%s | r2=%s | r3=%s | change=%s"
            % (row["quantity_id"], row["eps"], row["dx_mm"], row["baseline"],
               row["r1"], row["r2"], row["r3"], row["change"]))
    control_determined = [r for r in control_rows if r["change"] != NOT_DETERMINED]
    add("control_gap rows: %d determined (with repeats), %d baseline only"
        % (len(control_determined), len(control_rows) - len(control_determined)))
    if control_determined:
        control_gaps = [abs(float(r["baseline"])) for r in control_determined]
        control_changes = [abs(float(r["change"])) for r in control_determined]
        add("control_gap determined: max |baseline| = %s ; max |change(r1)| = %s ; "
            "ratio = %s"
            % (num(max(control_gaps)), num(max(control_changes)),
               num(max(control_changes) / max(control_gaps))
               if max(control_gaps) else "n/a"))

    add("")
    add("-- closure gap on non-uniform (eps=4.4) width sweeps, pairs of the "
        "repeat selection --")
    for row in closure_rows:
        add("%s | base=%s | r1=%s | change=%s"
            % (row["quantity_id"], row["baseline"], row["r1"], row["change"]))
    if closure_rows:
        gaps = [abs(float(r["baseline"])) for r in closure_rows]
        changes = [abs(float(r["change"])) for r in closure_rows]
        add("closure_gap rows: %d ; min |gap_baseline| = %s ; max |gap_baseline| "
            "= %s" % (len(closure_rows), num(min(gaps)), num(max(gaps))))
        add("closure_gap max |change(r1)| = %s ; max|change|/min|gap| = %s"
            % (num(max(changes)),
               num(max(changes) / min(gaps)) if min(gaps) else "n/a"))
    add("unpaired non-uniform geometries in the repeat selection: %d"
        % len(unpaired))

    add("")
    add("-- width sensitivity beta(W_max) - beta(W_min) --")
    for row in width_rows:
        add("%s eps=%s dx=%s H=%s widths=[%s] | base=%s | r1=%s | change=%s"
            % (row["closure"], row["eps"], row["dx_mm"], row["H_mm"],
               row["widths_mm"], row["baseline"], row["r1"], row["change"]))
    if width_rows:
        width_changes = [abs(float(r["change"])) for r in width_rows]
        add("width_diff rows: %d ; max |change(r1)| = %s"
            % (len(width_rows), num(max(width_changes))))
    if width_step_rows:
        step_changes = [abs(float(r["change"])) for r in width_step_rows]
        add("width_step rows: %d ; max |change(r1)| = %s"
            % (len(width_step_rows), num(max(step_changes))))

    add("")
    add("-- dx step beta(dx_finer) - beta(dx_coarser), uniform control box "
        "W=%s H=%s, single closure --" % (num(CONTROL_W), num(CONTROL_H)))
    for row in dx_rows:
        add("%s | kind=%s | base=%s | r1=%s | r2=%s | r3=%s | change=%s"
            % (row["quantity_id"], row["kind"], row["baseline"], row["r1"],
               row["r2"], row["r3"], row["change"]))
    add("dx_step rows: %d determined (with repeats), %d baseline only "
        "(dx 0.2 -> 0.1333 mm, NOT DETERMINED)"
        % (dx_step_determined, len(dx_rows) - dx_step_determined))
    add("dx_step baselines asserted bit-exactly against "
        "DX_STEP_BASELINE_ASSERT: %d/%d"
        % (len(dx_rows), len(DX_STEP_BASELINE_ASSERT)))

    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
