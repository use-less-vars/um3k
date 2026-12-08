#!/usr/bin/env python3
"""Reproducible recomputation of the C12 v5 -> v6 delta.

PARAMETRISED COPY of experiments/c12_delta.py (that file is left byte-identical): same
flattener, same value encoding, same flip rule, same schema categories.  The two artefact
paths are --old / --new instead of being pinned to the v4/v5 pair, so the tool can diff any
two coverage artefacts, in particular v5 -> v6.

Reads and never writes:
    artifacts/c12_governed/coverage_v5_te_review.json          (v5, --old default)
    artifacts/c12_governed/coverage_v6_prospective_band.json   (v6, --new default)
Writes exactly one new file, --out, default
    artifacts/c12_delta/c12_v5_to_v6_delta_recomputed.json

OUTPUT PATH (template convention kept): c12_delta.py writes to artifacts/c12_delta/ precisely
because c12_governed/ is the reviewed directory, and this copy keeps that convention -- the
delta output never lands in the reviewed directory.  A guard refuses any --out that resolves
to either input.  No reviewed v5 -> v6 manifest exists yet, so --manifest defaults to None and
every rationale below is DERIVED from the artefacts, never inherited from a review.

PATH FLATTENING: dict keys are segments VERBATIM -- they legitimately contain '/' and runs of
spaces ('AXIS-A / Sigma=cov_err (first-order, no curvature block)',
'model_centred[mu_bonly  b_k*s^2]'), and those are NOT separators.  List elements append
'[i]' to the segment of the key that held the list.  Brackets that are part of a DICT KEY
stay put ('diagnostic_band_would_be[branch=near_null]').  The joined string is therefore
ambiguous, so flatten() also returns the TRUE key tuple and every consumer derives a leaf's
base from keys[-1].split('[', 1)[0] -- never from the joined path, never from keys[-1] whole.

VALUE ENCODING: old/new are repr() of the Python value (the string ESTIMABLE appears as
"'ESTIMABLE'", inner quotes included) or null when absent; old_type/new_type are
type(v).__name__ or the literal "ABSENT".  Comparing raw values can never match.

FLIP RULE: changed AND leaf base key in {would_be_preregistered_band,
diagnostic_band_would_be} AND value is str -- a band LABEL moved verdict, not a numeric
endpoint (so band_predeclared_2sd[0] / band_2sd_proposal_only[0] never count).

EXIT: 0 when every entry received a rationale and nothing is UNRESOLVED (and, when
--manifest is supplied, when the recomputation reproduces it); 1 on any unexplained entry,
printing the exact list.  --check writes nothing; --show-invariants prints the four spec
demonstrations before the report.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOVERNED_DIR = ROOT / "artifacts" / "c12_governed"
OUT_DIR = ROOT / "artifacts" / "c12_delta"   # NOT c12_governed: that dir is reviewed
OLD_JSON = GOVERNED_DIR / "coverage_v5_te_review.json"
NEW_JSON = GOVERNED_DIR / "coverage_v6_prospective_band.json"
OUT_JSON = OUT_DIR / "c12_v5_to_v6_delta_recomputed.json"
REVIEWED_MANIFEST = None          # no reviewed v5 -> v6 manifest exists yet
EMITTER = "experiments/c12_governed_coverage.py"  # bare path, deliberately no ':line'
PLACEHOLDER = "UNEXPLAINED - needs investigation"
BAND_LABEL_KEYS = frozenset({"would_be_preregistered_band", "diagnostic_band_would_be"})
#: every band-ish leaf name; the first four are the v5 set, the fifth is v6-only
BAND_ENDPOINT_KEYS = frozenset({"would_be_preregistered_band", "diagnostic_band_would_be",
                                "band_predeclared_2sd", "band_2sd_proposal_only",
                                "band_prospective_2sd"})


class _Absent:
    _i = None

    def __new__(cls):
        if cls._i is None:
            cls._i = super().__new__(cls)
        return cls._i

    def __repr__(self):
        return "ABSENT"


ABSENT = _Absent()


# ---- 1. flattener ---------------------------------------------------------

class Leaf:
    __slots__ = ("value", "keys", "leaf_key")

    def __init__(self, value, keys, leaf_key):
        self.value, self.keys, self.leaf_key = value, keys, leaf_key

    @property
    def leaf_base(self):
        return self.leaf_key.split("[", 1)[0]


def flatten(doc):
    """{joined path: Leaf(value, true key tuple, leaf key)}."""
    leaves = {}

    def walk(node, path, keys, leaf_key):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, path + [k], keys + (k,), k)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                if isinstance(v, list):
                    raise ValueError(
                        "flatten(): list directly inside a list at %r - the child path "
                        "segment would be built from path[-1], the previous ELEMENT, not "
                        "the key path; refusing to emit a wrong path" % "/".join(path))
                walk(v, path[:-1] + ["%s[%d]" % (path[-1], i)], keys, leaf_key)
        else:
            leaves["/".join(path)] = Leaf(node, keys, leaf_key)

    for k, v in doc.items():
        walk(v, [k], (k,), k)
    return leaves


# ---- 2. value / type encoding --------------------------------------------

def encode_value(v):
    return None if v is ABSENT else repr(v)


def encode_type(v):
    return "ABSENT" if v is ABSENT else type(v).__name__


def values_differ(a, b):
    return encode_value(a) != encode_value(b)


# ---- 3. kind --------------------------------------------------------------

def compute_entries(old, new):
    entries = []
    for path in sorted(set(old) | set(new)):
        o, n = old.get(path), new.get(path)
        ov = o.value if o is not None else ABSENT
        nv = n.value if n is not None else ABSENT
        if o is not None and n is not None:
            if not values_differ(ov, nv):
                continue
            kind = "changed"
        elif n is not None:
            kind = "only_in_new"
        else:
            kind = "only_in_old"
        leaf = n if n is not None else o
        entries.append({"path": path, "kind": kind,
                        "old": encode_value(ov), "new": encode_value(nv),
                        "old_type": encode_type(ov), "new_type": encode_type(nv),
                        "leaf_base": leaf.leaf_base, "keys": leaf.keys,
                        "_value": nv if n is not None else ov})
    return entries


# ---- 4. flip + schema category -------------------------------------------

def is_flip(e):
    return (e["kind"] == "changed"
            and e["leaf_base"] in BAND_LABEL_KEYS
            and isinstance(e["_value"], str))


def schema_category(e):
    if e["kind"] == "only_in_new":
        return "SCHEMA_ADDITION"
    if e["kind"] == "only_in_old":
        return "SCHEMA_REMOVAL"
    return "SEMANTIC_TRANSITION" if is_flip(e) else "VALUE_CHANGE"


# ---- 5. rationale table --------------------------------------------------
# basis "documented" = the artefact specifies it in estimators/<anchor>;
#       "derived"    = algebraic identity of documented fields;
#       "prose"      = the record's own explanatory string beside documented numeric
#                      fields, so the record itself is the evidence;
#       "function"   = no documentation entry exists; emitting function only.

RATIONALE_TABLE = {
    "band_predeclared_2sd": {"basis": "documented", "anchor": "band_predeclared_2sd",
        "what": "the predeclared two-standard-error band endpoints"},
    "cluster_variance_ratio": {"basis": "documented", "anchor": "cluster_variance_ratio",
        "what": "the cluster variance ratio of the design effect"},
    "intracluster_correlation": {"basis": "documented", "anchor": "intracluster_correlation",
        "what": "the intracluster correlation of the design effect"},
    "se_predeclared": {"basis": "documented", "anchor": "se_predeclared",
        "what": "the predeclared standard error of the coverage estimate"},
    "z_predeclared": {"basis": "documented", "anchor": "z_predeclared",
        "what": "the coverage z-score taken against the predeclared standard error"},
    "se_inflation_factor": {"basis": "documented", "anchor": "se_inflation_factor",
        "what": "the MEASURED standard-error inflation factor of this run"},
    "variance_design_effect": {"basis": "documented", "anchor": "variance_design_effect",
        "what": "the variance design effect"},
    "deff_status": {"basis": "documented", "anchor": "deff_status",
        "what": "whether the design effect is estimable in this cell"},
    "outcome": {"basis": "documented", "anchor": "outcome",
        "what": "the verdict, restricted to the single predeclared branch"},
    "coverage_events": {"basis": "derived", "anchor": None,
        "what": ("the integer event count behind the record's pre-existing 'coverage' "
                 "fraction: coverage_events == coverage * n_trials * k")},
    "sd_coverage": {"basis": "derived", "anchor": None,
        "what": ("sd(coverage) == sd(Y)/sqrt(n_trials) for a non-degenerate cell, and null "
                 "for a degenerate one -- a NULL here MEANS UNAVAILABLE, NOT A MEASURED ZERO, "
                 "so it is not a measured 0.0 that moved")},
    "band_2sd_proposal_only": {"basis": "derived", "anchor": None,
        "what": ("a proposal-only two-sigma band; null on a degenerate cell because every band "
                 "derived from sd(coverage) is then unavailable, not zero")},
    "design_effect_note": {"basis": "prose", "anchor": None,
        "what": ("the record's own prose note stating the design-effect identity, emitted "
                 "beside the numeric se_inflation_factor and variance_design_effect fields "
                 "that are documented in estimators/")},
    "reason": {"basis": "prose", "anchor": None,
        "what": ("the record's own prose reason, populated only when deff_status is not "
                 "ESTIMABLE; deff_status itself is documented in estimators/")},
    "reference": {"basis": "documented", "anchor": "near_null_reference",
        "what": ("the near-null reference; the same quantity is specified in the estimators "
                 "block under the name near_null_reference, and this summary node repeats it "
                 "for the near-null cells")},
    "wall_time_s": {"basis": "function", "anchor": None,
        "what": ("the emitting script's own recorded wall time; volatile by construction, no "
                 "evidential content, and excluded from every substantive comparison")},
    "classification": {"basis": "function", "anchor": None,
        "what": ("the axis classification. The emitting function is unchanged; the LABELS are "
                 "renamed, so the same function now writes "
                 "NEAR_NULL_DIRECTION_RESOLVED_IN_AT_LEAST_ONE_BIN / "
                 "NEAR_NULL_DIRECTION_RESOLVED_IN_NO_BIN where it wrote NEAR_NULL_DOMINATED / "
                 "NOT_NEAR_NULL_DOMINATED (observed old values include NEAR_NULL_DOMINATED and "
                 "NOT_NEAR_NULL_DOMINATED, observed new values include "
                 "NEAR_NULL_DIRECTION_RESOLVED_IN_AT_LEAST_ONE_BIN and "
                 "NEAR_NULL_DIRECTION_RESOLVED_IN_NO_BIN)")},
    # ---- v6 additions ----------------------------------------------------
    "se_inflation_factor_declared": {"basis": "prose", "anchor": None,
        "what": ("the DECLARED (frozen) SE inflation factor, published BESIDE the measured "
                 "se_inflation_factor / design_effect and never substituted for them; the "
                 "prospective cell's own band_reason names the identical number verbatim as "
                 "F_ref, and the value is the module constant F_REF_DECLARED of the emitter")},
    "band_prospective_2sd": {"basis": "derived", "anchor": None,
        "what": ("p_ref +- 2 * F_ref * naive_binomial with naive_binomial = "
                 "sqrt(p_ref(1-p_ref)/(n_trials*k)) -- the closed form the emitting function "
                 "uses, with the DECLARED factor F_ref in place of this run's measured one; "
                 "null on every cell without a declared factor, because there the predeclared "
                 "tolerance is unavailable")},
    "band_status": {"basis": "function", "anchor": None,
        "what": ("PROSPECTIVE exactly when a declared factor was supplied to the record, "
                 "PREDECLARED_TOLERANCE_UNAVAILABLE otherwise; a switch, not a measurement")},
    "band_reason": {"basis": "prose", "anchor": None,
        "what": ("the record's own prose naming whether a declared factor is frozen for the "
                 "cell, which band therefore judges the outcome, and that the measured factor "
                 "is published separately")},
}

REMOVAL_CAUSES = {
    "band_2sd_proposal_only": (
        "removed because the v6 emitter writes null for a degenerate cell's band instead of a "
        "degenerate interval: the two element leaves [0] and [1] are replaced by a single null "
        "leaf at the parent path, on the rule that a NULL MEANS UNAVAILABLE, NOT A MEASURED "
        "ZERO (the v5 side still carried 0.8797735417416143 twice, an interval of zero width "
        "that reads as a measured value)"),
}


def _emitter_for(keys):
    if len(keys) >= 2 and keys[1] == "tolerance":
        return "tolerance_record"
    if len(keys) >= 2 and keys[1] == "summary":
        return "main, the s7_json summary block"
    if len(keys) >= 2 and keys[1] == "estimators":
        return "main, the estimators block"
    if keys[0] == "axes":
        return "stats_record"
    return "main"


def _context(keys):
    if keys[0] == "axes" and len(keys) >= 4:
        return "axis %s, centring %s" % (keys[1], keys[2])
    if len(keys) >= 5 and keys[1] == "tolerance":
        return "tolerance record %s, branch %s" % (keys[2], keys[3])
    if len(keys) >= 2 and keys[1] == "summary":
        return ("summary cell %s" % keys[3]) if len(keys) >= 5 else ("summary node %s" % keys[2])
    if len(keys) >= 2 and keys[1] == "estimators":
        return "estimators entry %s" % keys[2]
    return "record %s" % keys[0]


def explain(entry):
    """Derived rationale, or None meaning 'cannot explain' -- never a placeholder."""
    field, keys = entry["leaf_base"], entry["keys"]
    ctx, emitter = _context(keys), _emitter_for(keys)
    if entry["kind"] == "only_in_old":
        cause = REMOVAL_CAUSES.get(field)
        if cause is None:
            return None
        return "%s: %s (emitted in v5 by %s in %s)" % (ctx, cause, emitter, EMITTER)
    row = RATIONALE_TABLE.get(field)
    if row is None:
        return None
    if row["anchor"] is not None:
        where = ("documented in artifacts/c12_governed/coverage_v6_prospective_band.json at "
                 "S7_independence_and_tolerance/estimators/%s" % row["anchor"])
    else:
        where = "no estimators entry exists - %s" % row["what"]
    return "%s: added by %s in %s; %s; %s." % (ctx, emitter, EMITTER, row["what"], where)


def attach_rationale(entries, reviewed_by_path):
    resolved, unresolved, kept = {}, [], 0
    for e in entries:
        ref = reviewed_by_path.get(e["path"])
        previous = ref["rationale"] if ref is not None else PLACEHOLDER
        if previous == PLACEHOLDER or previous is None:
            text = explain(e)
            if text is None:
                unresolved.append((e["path"], e["leaf_base"]))
                e["rationale"], e["rationale_basis"] = PLACEHOLDER, "UNRESOLVED"
                continue
            e["rationale"] = text
            basis = ("removal-cause" if e["kind"] == "only_in_old"
                     else RATIONALE_TABLE[e["leaf_base"]]["basis"])
            e["rationale_basis"] = basis
            resolved[basis] = resolved.get(basis, 0) + 1
        else:
            e["rationale"], e["rationale_basis"] = previous, "reviewed"
            kept += 1
    return resolved, unresolved, kept


# ---- 6. verification ------------------------------------------------------

def _md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def recomputed_counts(entries, old_leaves, new_leaves):
    return {
        "leaves_old": len(old_leaves),
        "leaves_new": len(new_leaves),
        "leaves_both": len(set(old_leaves) & set(new_leaves)),
        "changed": sum(1 for e in entries if e["kind"] == "changed"),
        "only_in_new": sum(1 for e in entries if e["kind"] == "only_in_new"),
        "only_in_old": sum(1 for e in entries if e["kind"] == "only_in_old"),
        "flip_set_size": sum(1 for e in entries if e["in_flip_set"]),
        "total": len(entries),
    }


def check_against_reviewed(entries, reviewed, old_leaves, new_leaves):
    ref_by = {e["path"]: e for e in reviewed["entries"]}
    rec_by = {e["path"]: e for e in entries}
    missing = sorted(p for p in ref_by if p not in rec_by)
    extra = sorted(p for p in rec_by if p not in ref_by)
    value_mis, type_mis, kind_mis, flip_mis = [], [], [], []
    for path, e in rec_by.items():
        ref = ref_by.get(path)
        if ref is None:
            continue
        if e["old"] != ref["old"] or e["new"] != ref["new"]:
            value_mis.append(path)
        if e["old_type"] != ref["old_type"] or e["new_type"] != ref["new_type"]:
            type_mis.append(path)
        if e["kind"] != ref["kind"]:
            kind_mis.append(path)
        if bool(e["in_flip_set"]) != bool(ref["in_flip_set"]):
            flip_mis.append(path)
    counts = recomputed_counts(entries, old_leaves, new_leaves)
    expected = {k: reviewed["counts"][k] for k in counts if k in reviewed["counts"]}
    counts_agree = (all(counts[k] == expected[k] for k in expected)
                    and len(entries) == len(ref_by))
    return {"reviewed_total": len(ref_by), "recomputed_total": len(entries),
            "reproduced": sum(1 for p in rec_by if p in ref_by),
            "missing": missing, "extra": extra,
            "value_mismatches": value_mis, "type_mismatches": type_mis,
            "kind_mismatches": kind_mis, "flip_mismatches": flip_mis,
            "counts_recomputed": counts, "counts_expected": expected,
            "counts_agree": counts_agree}


def checks_pass(r, unresolved):
    if unresolved:
        return False
    if r is None:
        return True
    return (r["reproduced"] == r["reviewed_total"]
            and not r["missing"] and not r["extra"]
            and not r["value_mismatches"] and not r["type_mismatches"]
            and not r["kind_mismatches"] and not r["flip_mismatches"]
            and r["counts_agree"])


# ---- 7. the four spec invariants, demonstrated ---------------------------

def demo_invariants(old_leaves, new_leaves, old_label, new_label):
    print("=" * 78)
    print("INVARIANT 1 - BRACKET RULE (a dict key may itself contain brackets)")
    for label, lv in ((old_label, old_leaves), (new_label, new_leaves)):
        per = {}
        for leaf in lv.values():
            if leaf.leaf_base in BAND_ENDPOINT_KEYS:
                per[leaf.leaf_base] = per.get(leaf.leaf_base, 0) + 1
        v5_four = sum(n for k, n in per.items()
                      if k in ("would_be_preregistered_band", "diagnostic_band_would_be",
                               "band_predeclared_2sd", "band_2sd_proposal_only"))
        scored = [p for p, l in lv.items() if l.leaf_base in BAND_LABEL_KEYS]
        naive = [p for p, l in lv.items() if l.keys[-1] in BAND_LABEL_KEYS]
        print("  %s: leaves=%d; by base key %s" % (label, len(lv), dict(sorted(per.items()))))
        print("      band-ish total (5 names) = %d; (the 4 pre-v6 names) = %d"
              % (sum(per.values()), v5_four))
        print("      leaves that WOULD be scored as a band flip: base rule = %d, "
              "keys[-1] whole = %d" % (len(scored), len(naive)))
    bracketed = sorted(p for p, l in new_leaves.items()
                       if "[" in l.keys[-1] and l.leaf_base in BAND_LABEL_KEYS)
    if bracketed:
        p = bracketed[0]
        l = new_leaves[p]
        print("  concrete bracketed KEY NAME, still scored under its base key:")
        print("      path      = %r" % p)
        print("      leaf key  = %r -> base = %r (in BAND_LABEL_KEYS=%s)"
              % (l.leaf_key, l.leaf_base, l.leaf_base in BAND_LABEL_KEYS))
        print("      value     = %r" % (l.value,))
        print("      such leaves in %s: %d" % (new_label, len(bracketed)))

    print("-" * 78)
    print("INVARIANT 2 - LIST ELEMENTS are distinct leaves of their parent key")
    for name in ("band_predeclared_2sd", "band_prospective_2sd", "band_2sd_proposal_only"):
        for side, lv in ((old_label, old_leaves), (new_label, new_leaves)):
            hits = sorted(p for p in lv
                          if p.endswith(name + "[0]") or p.endswith(name + "[1]"))
            if not hits:
                continue
            parent = hits[0].rsplit("/", 1)[0]
            group = [p for p in hits if p.rsplit("/", 1)[0] == parent]
            print("  %s %s: %d element leaves in this file, %d under one parent"
                  % (side, name, len(hits), len(group)))
            for p in group:
                l = lv[p]
                print("      %r\n          leaf key %r, base %r, value %r, flip-eligible=%s"
                      % (p, l.leaf_key, l.leaf_base, l.value,
                         l.leaf_base in BAND_LABEL_KEYS))

    print("-" * 78)
    print("INVARIANT 3 - repr() semantics; ABSENT is a literal, never an empty value")
    print("  repr(ABSENT) = %r" % (repr(ABSENT),))
    one_sided = sorted(p for p in new_leaves if p not in old_leaves)
    preferred = [p for p in one_sided
                 if new_leaves[p].leaf_base == "se_inflation_factor_declared"
                 and new_leaves[p].value is not None]
    one_sided = preferred + [p for p in one_sided if p not in preferred]
    if one_sided:
        p = one_sided[0]
        l = new_leaves[p]
        ov, nv = ABSENT, l.value
        print("  ADDED leaf  %r" % p)
        print("      old=%r old_type=%r | new=%r new_type=%r"
              % (encode_value(ov), encode_type(ov), encode_value(nv), encode_type(nv)))
        print("      ABSENT appears as the literal string %r in old_type; the old value is null"
              % encode_type(ov))
    str_changed = sorted(e["path"] for e in _demo_entries if
                         e["kind"] == "changed" and isinstance(e["_value"], str))
    if str_changed:
        p = str_changed[0]
        e = [x for x in _demo_entries if x["path"] == p][0]
        print("  CHANGED string leaf  %r" % p)
        print("      old=%r (%s) -> new=%r (%s)"
              % (e["old"], e["old_type"], e["new"], e["new_type"]))
        print("      inner quotes are part of the encoding: a raw value never matches")

    print("-" * 78)
    print("INVARIANT 4 - flatten REFUSES a list directly inside a list")
    try:
        flatten({"synthetic": [["a", "b"], ["c"]]})
    except ValueError as exc:
        print("  ValueError: %s" % exc)
    else:
        print("  FAIL: no ValueError raised")
    print("=" * 78)


_demo_entries: list = []


# ---- 8. output ------------------------------------------------------------

def build_payload(entries, report, resolved, unresolved, kept, md5_before, md5_after,
                  old_p, new_p):
    schema_counts = {}
    for e in entries:
        schema_counts[e["schema_category"]] = schema_counts.get(e["schema_category"], 0) + 1
    added_by_field, removed_paths, flip_paths = {}, [], []
    for e in entries:
        if e["kind"] == "only_in_new":
            added_by_field[e["leaf_base"]] = added_by_field.get(e["leaf_base"], 0) + 1
        elif e["kind"] == "only_in_old":
            removed_paths.append(e["path"])
        if e["in_flip_set"]:
            flip_paths.append(e["path"])
    return {
        "generated_from": {"old": str(old_p), "new": str(new_p)},
        "method": {
            "script": "experiments/c12_delta_v5_v6.py",
            "template": "experiments/c12_delta.py (byte-identical; this is a parametrised copy)",
            "flattener": ("dict keys are segments verbatim (they may contain '/' and spaces); "
                          "list elements append '[i]' to the segment of the key that held the "
                          "list; brackets that are part of a dict key are left untouched; "
                          "segments joined with '/'"),
            "value_encoding": ("old/new are repr() of the Python value, or null when the side is "
                               "absent; old_type/new_type are type(v).__name__ or 'ABSENT'"),
            "flip_rule": ("changed AND leaf base key in {would_be_preregistered_band, "
                          "diagnostic_band_would_be} AND the value is a str: a band LABEL moved "
                          "verdict, not a numeric endpoint"),
            "schema_category_rule": ("only_in_new -> SCHEMA_ADDITION; only_in_old -> "
                                     "SCHEMA_REMOVAL; changed and flip -> SEMANTIC_TRANSITION; "
                                     "other changed -> VALUE_CHANGE"),
            "rationale_source": ("no reviewed v5 -> v6 manifest exists, so every rationale is "
                                 "DERIVED from the two artefacts and the emitting functions, "
                                 "with rationale_basis recording the evidence class"),
            "rationale_table": {f: {"basis": r["basis"], "anchor": r["anchor"]}
                                for f, r in sorted(RATIONALE_TABLE.items())},
            "removal_causes": sorted(REMOVAL_CAUSES),
        },
        "counts": report,
        "schema_category_counts": schema_counts,
        "added_by_field": dict(sorted(added_by_field.items())),
        "removed_paths": removed_paths,
        "flip_paths": flip_paths,
        "rationale_summary": {"derived": sum(resolved.values()),
                              "derived_by_basis": dict(sorted(resolved.items())),
                              "kept_from_review": kept, "unresolved": len(unresolved)},
        "verification": {"old_md5_before": md5_before["old"],
                         "old_md5_after": md5_after["old"],
                         "old_unchanged": md5_before["old"] == md5_after["old"],
                         "new_md5_before": md5_before["new"],
                         "new_md5_after": md5_after["new"],
                         "new_unchanged": md5_before["new"] == md5_after["new"]},
        "entries": entries,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="verify and report, write nothing")
    ap.add_argument("--old", default=str(OLD_JSON), help="the OLD artefact (default: v5)")
    ap.add_argument("--new", default=str(NEW_JSON), help="the NEW artefact (default: v6)")
    ap.add_argument("--manifest", default=None,
                    help="optional reviewed delta manifest to reproduce (default: none exists)")
    ap.add_argument("--out", default=str(OUT_JSON), help="output JSON path")
    ap.add_argument("--show-invariants", action="store_true",
                    help="print the four flattener invariants before the report")
    a = ap.parse_args(argv)

    old_p, new_p = Path(a.old), Path(a.new)
    out_p = Path(a.out)
    for src in (old_p, new_p):
        if out_p.resolve() == src.resolve():
            print("FAIL: --out resolves to an input artefact (%s); refusing to overwrite" % src,
                  file=sys.stderr)
            return 1
    man_p = Path(a.manifest) if a.manifest else None
    if man_p is not None and not man_p.exists():
        print("FAIL: --manifest %s does not exist" % man_p, file=sys.stderr)
        return 1

    md5_before = {"old": _md5(old_p), "new": _md5(new_p)}
    old_leaves = flatten(json.loads(old_p.read_text(encoding="utf-8")))
    new_leaves = flatten(json.loads(new_p.read_text(encoding="utf-8")))
    entries = compute_entries(old_leaves, new_leaves)

    reviewed = None
    ref_by = {}
    if man_p is not None:
        reviewed = json.loads(man_p.read_text(encoding="utf-8"))
        ref_by = {e["path"]: e for e in reviewed["entries"]}
    for e in entries:
        e["schema_category"] = schema_category(e)
        e["in_flip_set"] = is_flip(e)
        ref = ref_by.get(e["path"])
        e["category"] = ref["category"] if ref is not None else None
        e["category_source"] = "reviewed" if ref is not None else "none"

    if a.show_invariants:
        _demo_entries[:] = entries
        demo_invariants(old_leaves, new_leaves, "OLD(v5)", "NEW(v6)")

    # _value is a private working field: is_flip() needs the live Python value, which the
    # repr-encoded old/new strings cannot supply.  It must never reach the payload.
    for e in entries:
        e.pop("_value", None)

    report = recomputed_counts(entries, old_leaves, new_leaves)
    verdict = (check_against_reviewed(entries, reviewed, old_leaves, new_leaves)
               if reviewed is not None else None)
    resolved, unresolved, kept = attach_rationale(entries, ref_by)

    added_by_field = {}
    for e in entries:
        if e["kind"] == "only_in_new":
            added_by_field[e["leaf_base"]] = added_by_field.get(e["leaf_base"], 0) + 1

    print("flattener: leaves OLD=%d NEW=%d both=%d"
          % (report["leaves_old"], report["leaves_new"], report["leaves_both"]))
    print("entries:   total=%d changed=%d only_in_new=%d only_in_old=%d flips=%d"
          % (report["total"], report["changed"], report["only_in_new"],
             report["only_in_old"], report["flip_set_size"]))
    print("added by field: %s" % dict(sorted(added_by_field.items())))
    removed = [e["path"] for e in entries if e["kind"] == "only_in_old"]
    if removed:
        print("REMOVED LEAVES (%d) -- reported loudly, not summarised:" % len(removed))
        for p in removed:
            print("  REMOVED %s" % p)
    print("changed leaves (%d):" % report["changed"])
    for e in entries:
        if e["kind"] == "changed":
            print("  CHANGED %s: %s -> %s" % (e["path"], e["old"], e["new"]))
    flips = [p for p in (e["path"] for e in entries if e["in_flip_set"])]
    print("band flips (%d): %s" % (len(flips), flips or "none"))
    print("rationale: derived %d %s, kept %d, unresolved %d"
          % (sum(resolved.values()), dict(sorted(resolved.items())), kept, len(unresolved)))
    for path, field in unresolved:
        print("  UNRESOLVED %s (field %r)" % (path, field))
    if verdict is not None:
        print("reviewed manifest: %d/%d paths reproduced, counts agree=%s"
              % (verdict["reproduced"], verdict["reviewed_total"], verdict["counts_agree"]))
        print("  missing: %s" % (verdict["missing"] or "none"))
        print("  extra:   %s" % (verdict["extra"] or "none"))

    if not checks_pass(verdict, unresolved):
        print("FAIL: checks did not pass; nothing written", file=sys.stderr)
        return 1
    if a.check:
        print("OK: --check passed; nothing written")
        return 0

    payload = build_payload(entries, report, resolved, unresolved, kept,
                            md5_before,
                            {"old": _md5(old_p), "new": _md5(new_p)},
                            old_p, new_p)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    print("wrote %s" % out_p)
    print("old md5 %s (was %s)" % (_md5(old_p), md5_before["old"]))
    print("new md5 %s (was %s)" % (_md5(new_p), md5_before["new"]))
    if _md5(old_p) != md5_before["old"] or _md5(new_p) != md5_before["new"]:
        print("FAIL: an input artefact changed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
