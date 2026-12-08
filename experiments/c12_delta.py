#!/usr/bin/env python3
"""Reproducible recomputation of the C12 v4 -> v5 delta manifest.

WHY: artifacts/c12_governed/c12_v4_to_v5_delta_manifest.json (206 entries) was produced
by an ad-hoc inline run; nothing in the tree computed it, so it could not be regenerated
and therefore could not be audited. This script rebuilds it from the two byte-pinned
coverage artefacts alone and adds (a) schema_category, a NEW field, so the reviewed
C1..C12 `category` field is untouched, and (b) a real rationale for every entry the
reviewed manifest left as 'UNEXPLAINED - needs investigation', derived from evidence --
never invented, never left blank.

Reads and never writes:
    artifacts/c12_governed/coverage.json                     (v4)
    artifacts/c12_governed/coverage_v5_te_review.json        (v5)
    artifacts/c12_governed/c12_v4_to_v5_delta_manifest.json  (reviewed)
Writes exactly one new file under artifacts/c12_delta/.

PATH FLATTENING: dict keys are segments VERBATIM -- they legitimately contain '/' and
runs of spaces ('AXIS-A / Sigma=cov_err (first-order, no curvature block)',
'model_centred[mu_bonly  b_k*s^2]'), and those are NOT separators. List elements append
'[i]' to the segment of the key that held the list. Brackets that are part of a DICT KEY
stay put ('diagnostic_band_would_be[branch=near_null]'). The joined string is therefore
ambiguous, so flatten() also returns the TRUE key tuple and every consumer uses that,
never str.split('/').

VALUE ENCODING: old/new are repr() of the Python value (the string ESTIMABLE appears as
"'ESTIMABLE'", inner quotes included) or null when absent; old_type/new_type are
type(v).__name__ or the literal "ABSENT". Comparing raw values can never match.

FLIP RULE: changed AND leaf base key in {would_be_preregistered_band,
diagnostic_band_would_be} AND value is str -- a band LABEL moved verdict, not a numeric
endpoint (so band_predeclared_2sd[0] / band_2sd_proposal_only[0] never count). Leaf base
MUST be keys[-1].split('[',1)[0]; using keys[-1] whole scores 0 flips.

EXIT: 0 when every check passed (artefact written unless --check-manifest); 1 on any
disagreement or any unexplainable entry, with the exact list printed. Never relax a check.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOVERNED_DIR = ROOT / "artifacts" / "c12_governed"
OLD_JSON = GOVERNED_DIR / "coverage.json"
NEW_JSON = GOVERNED_DIR / "coverage_v5_te_review.json"
REVIEWED_MANIFEST = GOVERNED_DIR / "c12_v4_to_v5_delta_manifest.json"
OUT_DIR = ROOT / "artifacts" / "c12_delta"      # NOT c12_governed: that dir is reviewed
OUT_JSON = OUT_DIR / "c12_v4_to_v5_delta_recomputed.json"
EMITTER = "experiments/c12_governed_coverage.py"  # bare path, deliberately no ':line'
PLACEHOLDER = "UNEXPLAINED - needs investigation"
BAND_LABEL_KEYS = frozenset({"would_be_preregistered_band", "diagnostic_band_would_be"})
EXPECTED = {"leaves_both": 1048, "changed": 54, "only_in_new": 149,
            "only_in_old": 3, "flip_set_size": 18}
EXPECTED_TOTAL = 206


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


# ---- 5. rationale table: 14 rows, each declaring its evidence class -------
# basis "documented" = v5 specifies it in estimators/<anchor>;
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
        "what": "the standard-error inflation factor"},
    "variance_design_effect": {"basis": "documented", "anchor": "variance_design_effect",
        "what": "the variance design effect"},
    "deff_status": {"basis": "documented", "anchor": "deff_status",
        "what": "whether the design effect is estimable in this cell"},
    "outcome": {"basis": "documented", "anchor": "outcome",
        "what": "the verdict, restricted to the single predeclared branch"},
    "coverage_events": {"basis": "derived", "anchor": None,
        "what": ("the integer event count behind the record's pre-existing 'coverage' "
                 "fraction: coverage_events == coverage * n_trials * k, and the artefact "
                 "confirms it (0.680953125 * 4000 * 32 == 87162)")},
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
    "classification": {"basis": "function", "anchor": None,
        "what": ("the axis classification; there is no estimators entry, so the evidence is "
                 "the emitting function and the axis record it writes (observed values "
                 "include NEAR_NULL_DOMINATED)")},
}

REMOVAL_CAUSES = {
    "design_effect": ("removed because the v5 summary block publishes se_inflation_factor plus "
                      "variance_design_effect per cell instead of the scalar design_effect; the "
                      "scalar still exists inside each tolerance record, so the information is "
                      "decomposed rather than lost. Where the v4 node was a free-text string (the "
                      "AXIS-A cell) v5 replaces it with a structured cell carrying reason and "
                      "supersedes."),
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
        return "%s: %s (emitted in v4 by %s in %s)" % (ctx, cause, emitter, EMITTER)
    row = RATIONALE_TABLE.get(field)
    if row is None:
        return None
    if row["anchor"] is not None:
        where = ("documented in artifacts/c12_governed/coverage_v5_te_review.json at "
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
    counts = {
        "leaves_both": len(set(old_leaves) & set(new_leaves)),
        "changed": sum(1 for e in entries if e["kind"] == "changed"),
        "only_in_new": sum(1 for e in entries if e["kind"] == "only_in_new"),
        "only_in_old": sum(1 for e in entries if e["kind"] == "only_in_old"),
        "flip_set_size": sum(1 for e in entries if e["in_flip_set"]),
    }
    expected = {k: reviewed["counts"][k] for k in EXPECTED if k in reviewed["counts"]}
    counts_agree = all(counts[k] == expected[k] for k in expected) and len(entries) == EXPECTED_TOTAL
    return {"reviewed_total": len(ref_by), "recomputed_total": len(entries),
            "reproduced": sum(1 for p in rec_by if p in ref_by),
            "missing": missing, "extra": extra,
            "value_mismatches": value_mis, "type_mismatches": type_mis,
            "kind_mismatches": kind_mis, "flip_mismatches": flip_mis,
            "counts_recomputed": counts, "counts_expected": expected,
            "counts_agree": counts_agree}


def checks_pass(r, unresolved):
    return (r["reproduced"] == r["reviewed_total"] == EXPECTED_TOTAL
            and not r["missing"] and not r["extra"]
            and not r["value_mismatches"] and not r["type_mismatches"]
            and not r["kind_mismatches"] and not r["flip_mismatches"]
            and r["counts_agree"] and not unresolved)


# ---- 7. output ------------------------------------------------------------

def build_payload(entries, reviewed, report, resolved, unresolved, kept, md5_before, md5_after):
    schema_counts = {}
    for e in entries:
        schema_counts[e["schema_category"]] = schema_counts.get(e["schema_category"], 0) + 1
    return {
        "generated_from": reviewed["generated_from"],
        "method": {
            "script": "experiments/c12_delta.py",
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
            "category_source": ("'category' (C1..C12 change-origin buckets) is carried from the "
                                "reviewed manifest unchanged; it is not recomputable and is not "
                                "recomputed here"),
            "rationale_source": ("reviewed text kept verbatim; placeholders replaced by text "
                                 "derived from the artefacts and the emitting functions, with "
                                 "rationale_basis recording the evidence class"),
            "rationale_table": {f: {"basis": r["basis"], "anchor": r["anchor"]}
                                for f, r in sorted(RATIONALE_TABLE.items())},
            "removal_causes": sorted(REMOVAL_CAUSES),
        },
        "counts": dict(report["counts_recomputed"], total=len(entries)),
        "schema_category_counts": schema_counts,
        "rationale_summary": {"derived": sum(resolved.values()),
                              "derived_by_basis": dict(sorted(resolved.items())),
                              "kept_from_review": kept, "unresolved": len(unresolved)},
        "verification": {"reviewed_manifest_md5_before": md5_before["manifest"],
                         "reviewed_manifest_md5_after": md5_after["manifest"],
                         "reviewed_manifest_unchanged":
                             md5_before["manifest"] == md5_after["manifest"],
                         "v4_md5": md5_after["old"], "v5_md5": md5_after["new"],
                         "paths_reproduced": report["reproduced"],
                         "paths_reviewed": report["reviewed_total"],
                         "value_mismatches": 0, "type_mismatches": 0,
                         "kind_mismatches": 0, "flip_mismatches": 0},
        "entries": entries,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check-manifest", action="store_true",
                    help="verify against the reviewed manifest and write nothing")
    ap.add_argument("--old", default=str(OLD_JSON))
    ap.add_argument("--new", default=str(NEW_JSON))
    ap.add_argument("--manifest", default=str(REVIEWED_MANIFEST))
    ap.add_argument("--out", default=str(OUT_JSON))
    a = ap.parse_args(argv)

    old_p, new_p, man_p = Path(a.old), Path(a.new), Path(a.manifest)
    md5_before = {"old": _md5(old_p), "new": _md5(new_p), "manifest": _md5(man_p)}

    old_leaves = flatten(json.loads(old_p.read_text(encoding="utf-8")))
    new_leaves = flatten(json.loads(new_p.read_text(encoding="utf-8")))
    reviewed = json.loads(man_p.read_text(encoding="utf-8"))
    entries = compute_entries(old_leaves, new_leaves)

    ref_by = {e["path"]: e for e in reviewed["entries"]}
    for e in entries:
        e["schema_category"] = schema_category(e)
        e["in_flip_set"] = is_flip(e)
        ref = ref_by.get(e["path"])
        e["category"] = ref["category"] if ref is not None else None
        e["category_source"] = "reviewed" if ref is not None else "none"

    # _value is a private working field: is_flip() needs the live Python value, which the
    # repr-encoded old/new strings cannot supply. It must never reach the payload.
    for e in entries:
        e.pop("_value", None)

    report = check_against_reviewed(entries, reviewed, old_leaves, new_leaves)
    resolved, unresolved, kept = attach_rationale(entries, ref_by)

    schema_counts = {}
    for e in entries:
        schema_counts[e["schema_category"]] = schema_counts.get(e["schema_category"], 0) + 1

    print("flattener: %d/%d reviewed paths reproduced"
          % (report["reproduced"], report["reviewed_total"]))
    print("  missing: %s" % (report["missing"] or "none"))
    print("  extra:   %s" % (report["extra"] or "none"))
    print("values:  %d %s" % (len(report["value_mismatches"]), report["value_mismatches"] or ""))
    print("types:   %d %s" % (len(report["type_mismatches"]), report["type_mismatches"] or ""))
    print("kind:    %d %s" % (len(report["kind_mismatches"]), report["kind_mismatches"] or ""))
    print("flips:   %d %s" % (len(report["flip_mismatches"]), report["flip_mismatches"] or ""))
    print("counts recomputed: %s" % report["counts_recomputed"])
    print("counts reviewed:   %s" % report["counts_expected"])
    print("counts agree: %s" % report["counts_agree"])
    print("schema_category: %s" % schema_counts)
    print("rationale: derived %d %s, kept %d, unresolved %d"
          % (sum(resolved.values()), dict(sorted(resolved.items())), kept, len(unresolved)))
    for path, field in unresolved:
        print("  UNRESOLVED %s (field %r)" % (path, field))

    if not checks_pass(report, unresolved):
        print("FAIL: checks did not pass; nothing written", file=sys.stderr)
        return 1
    if a.check_manifest:
        print("OK: --check-manifest passed; nothing written")
        return 0

    payload = build_payload(entries, reviewed, report, resolved, unresolved, kept,
                            md5_before,
                            {"old": _md5(old_p), "new": _md5(new_p),
                             "manifest": _md5(man_p)})
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    md5_final = _md5(man_p)
    print("wrote %s" % out)
    print("reviewed manifest md5 before=%s after=%s unchanged=%s"
          % (md5_before["manifest"], md5_final, md5_before["manifest"] == md5_final))
    print("v4 md5 %s (was %s)" % (_md5(old_p), md5_before["old"]))
    print("v5 md5 %s (was %s)" % (_md5(new_p), md5_before["new"]))
    if md5_final != md5_before["manifest"]:
        print("FAIL: reviewed manifest changed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
