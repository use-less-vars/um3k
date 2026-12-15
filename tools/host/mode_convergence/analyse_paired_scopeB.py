#!/usr/bin/env python3
"""analyse_paired_scopeB.py -- read-only ANALYSER for the Scope-B paired
two-session acquisition (tag ``pairedB``, blocks ``s1`` and ``s2``).

This script NEVER solves anything and never imports numpy/emfit for physics.
It re-reads the artefacts written by ``run_paired_scopeB.py`` (``meta.json``,
the retained ``cases/<key>.json`` records, the per-attempt files and the
``failures`` list) and re-hashes files on disk.  Everything it reports is a
mechanical, deterministic function of those files.

LEVEL 1 -- 11 mechanical checks (see ``CHECKS``), each evaluated
independently; every failure is collected (the run never stops at the first).
The Level-1 verdict is PASS if and only if the failures list is empty.

LEVEL 2 -- pure DESCRIPTION of paired differences (dbeta, M1, M2, S).  No
threshold, no comparison to any number, no verdict: the ``resolution_status``
of every row is the literal string "NOT ASSESSED (deferred to TE review)".

Outputs (under <out-dir>):
    paired_scopeB_analysis.md
    paired_scopeB_analysis.csv
    paired_scopeB_checks.json

Exit status: 0 iff Level-1 verdict is PASS, else 2.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_PAIRED_DIR = "tools/host/mode_convergence/out/paired/pairedB"
DEFAULT_MANIFEST = (
    "docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv"
)

BLOCKS = ("s1", "s2")
CLOSURES = ("open", "pec_box")
#: dx ladder, coarse -> fine (the pairing axis inside one geometry signature)
DX_SEQUENCE = (0.4, 0.2, 0.1333)

DENSE_MAX_REQUIRED = 1e9
MAX_GB_REQUIRED = 48.0
EXPECTED_MANIFEST_KEYS = 30
EXPECTED_UNITS = 15
EXPECTED_GEOMETRIES = 5
MAX_ATTEMPTS = 2

RESOLUTION_STATUS = "NOT ASSESSED (deferred to TE review)"
FLAG_RAISED_TEXT = "description flag raised; NOT YET ASSESSABLE pending TE review"
NOT_DETERMINED = "NOT DETERMINED"

CHECKS = {
    1: "manifest match (spec / spec_hash / case_key rebuilt from the manifest row)",
    2: "retained-file sha256 (records, attempts, failures re-hashed on disk)",
    3: "existence of every artefact named in attempts and failures",
    4: "timestamps inside block and incarnation windows; incarnation ordering",
    5: "mode2d_dense_max == 1e9 in every ok record and every ok attempt",
    6: "result.n_dof == manifest predicted_n_dof for every ok record",
    7: "pair closure: both closures usable and specs agree outside 'closure'",
    8: "both blocks completed == true",
    9: "cross-block identity (env, repo_head, sources, source_tree)",
    10: "on-disk identity now (runner, driver, analyser, solver, package, extensions)",
    11: "per-block structural + admission consistency (schema/tag/keys/gate/hashes/attempts)",
}

MANIFEST_COLUMNS = (
    "arm", "key", "closure", "box_w_mm", "box_h_mm", "dx_mm", "eps_r",
    "uniform_eps", "guard", "strip_w_mm", "sub_h_mm", "f_ghz", "spec_hash",
    "predicted_n_dof", "predicted_gb", "predicted_wall_s",
    "existing_record_status",
)

SOURCE_COMPARE_PATHS = (
    "runner.path", "runner.sha256",
    "driver.path", "driver.sha256",
    "analyser.path", "analyser.sha256",
    "solver.module", "solver.file", "solver.sha256",
    "solver.package_digest",
    "solver.package_files", "solver.compiled_extensions",
)

ENV_IDENTITY_FIELDS = (
    "platform", "python", "numpy", "scipy", "cpu_count", "thread_env_set",
)


# --------------------------------------------------------------------------
# small utilities
# --------------------------------------------------------------------------
def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_or_none(path):
    if path is None:
        return None
    try:
        return sha256_file(path)
    except OSError:
        return None


def load_json_file(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def resolve(rel, block_dir=None):
    """Repo-relative (or absolute) path -> Path.  No git, no globbing."""
    if not rel:
        return None
    path = Path(str(rel))
    if path.is_absolute():
        return path
    candidate = REPO_ROOT / path
    if candidate.exists() or block_dir is None:
        return candidate
    alt = Path(block_dir) / path
    if alt.exists():
        return alt
    return candidate


def resolve_source_file(rel):
    """Resolve a recorded source path: repo-root relative first, then emfit/."""
    if not rel:
        return None
    path = Path(str(rel))
    if path.is_absolute():
        return path
    candidate = REPO_ROOT / path
    if candidate.exists():
        return candidate
    alt = REPO_ROOT / "emfit" / path
    if alt.exists():
        return alt
    return candidate


def parse_ts(value):
    """Strict ISO8601, timezone-aware (UTC or an explicit offset)."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("empty or non-string timestamp: %r" % (value,))
    text = value.strip()
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    stamp = _dt.datetime.fromisoformat(text)
    if stamp.tzinfo is None:
        raise ValueError("timestamp is not timezone-aware: %r" % (value,))
    return stamp.astimezone(_dt.timezone.utc)


def try_parse_ts(value):
    try:
        return parse_ts(value), None
    except Exception as exc:  # noqa: BLE001 - reported, never raised
        return None, "%s: %r" % (exc, value)


def dicts_equal(left, right, tol=1e-9):
    """Field-by-field compare of two JSON objects.  Returns (ok, differences)."""
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False, "not both objects"
    diffs = []
    only_left = sorted(set(left) - set(right))
    only_right = sorted(set(right) - set(left))
    if only_left:
        diffs.append("fields only in left: %s" % only_left)
    if only_right:
        diffs.append("fields only in right: %s" % only_right)
    for name in sorted(set(left) & set(right)):
        a = left[name]
        b = right[name]
        if isinstance(a, bool) or isinstance(b, bool):
            if a is not b:
                diffs.append("%s: %r != %r" % (name, a, b))
        elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
            if abs(float(a) - float(b)) > tol:
                diffs.append("%s: %r != %r" % (name, a, b))
        elif a != b:
            diffs.append("%s: %r != %r" % (name, a, b))
    return (not diffs), "; ".join(diffs)


def dig(obj, dotted):
    """Dotted lookup into nested dicts.  Returns (found, value)."""
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return False, None
        cur = cur[part]
    return True, cur


def fmt_num(value):
    if value is None:
        return NOT_DETERMINED
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        if float(value) == 0.0:
            return "0"
        return "%.12g" % float(value)
    return str(value)


def fmt_signed(value):
    if value is None:
        return NOT_DETERMINED
    return "%+.12g" % float(value)


def sign_of(value):
    if value is None:
        return None
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


# --------------------------------------------------------------------------
# runner helpers (lazy import; local fallback with identical behaviour)
# --------------------------------------------------------------------------
_FB_STRIP_W_MM = 3.2
_FB_SUB_H_MM = 1.6
_FB_EPS_R = 4.4
_FB_F_GHZ = 6.0


def _fb_mm(value):
    return "%.1f" % float(value)


def _fb_dxmm(value):
    out = ("%.4f" % float(value)).rstrip("0")
    return out + "0" if out.endswith(".") else out


def _fb_make_spec(closure, box_w_mm, box_h_mm, dx_mm):
    return {
        "closure": closure,
        "box_w_mm": float(box_w_mm),
        "box_h_mm": float(box_h_mm),
        "dx_mm": float(dx_mm),
        "strip_w_mm": _FB_STRIP_W_MM,
        "sub_h_mm": _FB_SUB_H_MM,
        "eps_r": _FB_EPS_R,
        "f_ghz": _FB_F_GHZ,
    }


def _fb_case_key(spec):
    key = "%s__W%smm_H%smm_dx%smm" % (
        spec["closure"], _fb_mm(spec["box_w_mm"]), _fb_mm(spec["box_h_mm"]),
        _fb_dxmm(spec["dx_mm"]),
    )
    if spec.get("uniform_eps") is not None:
        key += "__eps%g_uniform" % float(spec["uniform_eps"])
    return key


def _fb_spec_hash(spec):
    blob = json.dumps(spec, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def runner_helpers():
    """Return (make_spec, case_key, spec_hash, source).

    The runner is imported LAZILY (its import does bootstrap/REPO setup and
    pulls in numpy) and any failure falls back to local implementations that
    reproduce ``make_spec`` / ``case_key`` / ``spec_hash`` exactly.
    """
    here = str(Path(__file__).resolve().parent)
    try:
        if here not in sys.path:
            sys.path.insert(0, here)
        import run_mode_convergence as rmc  # noqa: PLC0415 - deliberate lazy import
        maker = getattr(rmc, "make_spec", None)
        keyer = getattr(rmc, "case_key", None)
        hasher = getattr(rmc, "spec_hash", None)
        if callable(maker) and callable(keyer) and callable(hasher):
            return maker, keyer, hasher, "run_mode_convergence"
    except Exception:  # noqa: BLE001 - fall back, never traceback
        pass
    return _fb_make_spec, _fb_case_key, _fb_spec_hash, "local-fallback"


# --------------------------------------------------------------------------
# failure collection
# --------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.failures = []
        self.details = {n: [] for n in CHECKS}
        self.unevaluated = {n: [] for n in CHECKS}

    def fail(self, check, key, detail):
        self.failures.append({"check": int(check), "key": key, "detail": detail})
        self.details[check].append("FAIL: %s" % detail)

    def note(self, check, text):
        self.details[check].append(text)

    def not_evaluated(self, check, text):
        self.unevaluated[check].append(text)
        self.details[check].append("NOT EVALUATED: %s" % text)

    def failed(self, check):
        return any(f["check"] == check for f in self.failures)

    def status(self, check):
        if self.failed(check) or self.unevaluated[check]:
            return "FAIL"
        return "PASS"

    def truncate_details(self, check, limit=15):
        items = self.details[check]
        if len(items) <= limit:
            return list(items)
        return list(items[:limit]) + [
            "... (+%d more details; see the full failures list)" % (len(items) - limit)
        ]


# --------------------------------------------------------------------------
# loading
# --------------------------------------------------------------------------
def load_block(paired_dir, block):
    info = {
        "block": block,
        "dir": Path(paired_dir) / block,
        "meta_path": Path(paired_dir) / block / "meta.json",
        "meta": None,
        "meta_error": None,
    }
    if not info["meta_path"].exists():
        info["meta_error"] = "meta.json not found at %s" % info["meta_path"]
        return info
    try:
        meta = load_json_file(info["meta_path"])
    except Exception as exc:  # noqa: BLE001
        info["meta_error"] = "meta.json unreadable at %s: %s" % (info["meta_path"], exc)
        return info
    if not isinstance(meta, dict):
        info["meta_error"] = "meta.json is not a JSON object: %s" % info["meta_path"]
        return info
    info["meta"] = meta
    return info


def load_payloads(binfo):
    """Read the retained record files and the per-attempt files."""
    out = {"records": {}, "attempts": {}, "record_errors": {}, "attempt_errors": {}}
    meta = binfo["meta"] or {}
    block_dir = binfo["dir"]
    for key, rmeta in sorted((meta.get("records") or {}).items()):
        rel = (rmeta or {}).get("file")
        path = resolve(rel, block_dir)
        if path is None:
            out["record_errors"][key] = "records[%s] records no file" % key
            continue
        if not path.exists():
            out["record_errors"][key] = "record file not on disk: %s" % rel
            continue
        try:
            out["records"][key] = load_json_file(path)
        except Exception as exc:  # noqa: BLE001
            out["record_errors"][key] = "record file unreadable (%s): %s" % (rel, exc)
    for key, attempts in sorted((meta.get("attempts") or {}).items()):
        for att in attempts or []:
            rel = (att or {}).get("file")
            if not rel:
                continue
            ident = (key, att.get("attempt"))
            path = resolve(rel, block_dir)
            if path is None or not path.exists():
                out["attempt_errors"][ident] = "attempt file not on disk: %s" % rel
                continue
            try:
                out["attempts"][ident] = load_json_file(path)
            except Exception as exc:  # noqa: BLE001
                out["attempt_errors"][ident] = "attempt file unreadable (%s): %s" % (rel, exc)
    return out


def load_manifest(path):
    rows = []
    with open(path, "r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            row = {}
            for name in MANIFEST_COLUMNS:
                value = raw.get(name)
                row[name] = "" if value is None else str(value)
            rows.append(row)
    return rows


def rebuild_spec(row, make_spec):
    """Rebuild the spec the driver would have built from the manifest columns."""
    closure = row["closure"].strip()
    spec = dict(
        make_spec(
            closure,
            float(row["box_w_mm"]),
            float(row["box_h_mm"]),
            float(row["dx_mm"]),
        )
    )
    spec["closure"] = closure
    spec["strip_w_mm"] = float(row["strip_w_mm"])
    spec["sub_h_mm"] = float(row["sub_h_mm"])
    spec["eps_r"] = float(row["eps_r"])
    spec["f_ghz"] = float(row["f_ghz"])
    spec.pop("uniform_eps", None)
    spec.pop("guard", None)
    uniform = (row.get("uniform_eps") or "").strip()
    if uniform:
        value = float(uniform)
        spec["uniform_eps"] = value
        spec["eps_r"] = value
        spec["guard"] = (row.get("guard") or "").strip().lower() in ("true", "1", "yes")
    return spec


def unit_ident(row):
    return (
        row["arm"].strip(), row["box_w_mm"].strip(), row["box_h_mm"].strip(),
        row["dx_mm"].strip(), row["eps_r"].strip(),
        row["uniform_eps"].strip(), row["guard"].strip(),
    )


def geom_sig(ident):
    """Identity of a geometry signature: everything except dx and closure."""
    return (ident[0], ident[1], ident[2], ident[4], ident[5], ident[6])


def unit_label(ident):
    arm, w, h, dx, eps_r, uniform, guard = ident
    return "arm=%s W=%s H=%s dx=%s eps=%s uniform=%s guard=%s" % (
        arm, w, h, dx, eps_r, uniform or "-", guard or "-",
    )


def geom_label(sig):
    arm, w, h, eps_r, uniform, guard = sig
    return "arm=%s W=%s H=%s eps=%s uniform=%s guard=%s" % (
        arm, w, h, eps_r, uniform or "-", guard or "-",
    )


def build_units(rows):
    units = {}
    unit_order = []
    geoms = {}
    geom_order = []
    duplicates = []
    for row in rows:
        ident = unit_ident(row)
        closure = row["closure"].strip()
        if ident not in units:
            units[ident] = {}
            unit_order.append(ident)
        if closure in units[ident]:
            duplicates.append("duplicate manifest row for unit %s closure %s"
                              % (unit_label(ident), closure))
        units[ident][closure] = row
        sig = geom_sig(ident)
        if sig not in geoms:
            geoms[sig] = {}
            geom_order.append(sig)
        try:
            dx_value = round(float(row["dx_mm"]), 6)
        except (TypeError, ValueError):
            dx_value = None
        geoms[sig][dx_value] = ident
    return units, unit_order, geoms, geom_order, duplicates


# --------------------------------------------------------------------------
# Level-1 checks
# --------------------------------------------------------------------------
def check1(rep, blocks, payloads, manifest_rows, manifest_map, manifest_order,
           manifest_error, helpers):
    maker, keyer, hasher, _source = helpers
    if manifest_error:
        rep.fail(1, None, "manifest could not be loaded: %s" % manifest_error)
        return
    if len(manifest_rows) != EXPECTED_MANIFEST_KEYS:
        rep.fail(1, None, "manifest has %d rows, expected %d"
                 % (len(manifest_rows), EXPECTED_MANIFEST_KEYS))
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        account = set()
        for key in meta.get("keys") or []:
            if key not in manifest_map:
                rep.fail(1, key, "block %s: key is not a manifest key" % block)
            else:
                account.add(key)
        for key in manifest_order:
            if key not in account:
                rep.fail(1, key,
                         "block %s: manifest key not accounted for in meta.keys" % block)
        for key in sorted(meta.get("records") or {}):
            if key not in manifest_map:
                rep.fail(1, key, "block %s: records key is not a manifest key" % block)
        for key in sorted(meta.get("records") or {}):
            row = manifest_map.get(key)
            if row is None:
                continue
            payload = (payloads[block]["records"] or {}).get(key)
            if payload is None:
                rep.fail(1, key, "block %s: record payload unreadable; spec cannot be verified"
                         % block)
                continue
            spec_row = rebuild_spec(row, maker)
            rec_spec = payload.get("spec")
            if not isinstance(rec_spec, dict):
                rep.fail(1, key, "block %s: record has no 'spec' object" % block)
                continue
            ok, diffs = dicts_equal(rec_spec, spec_row)
            if not ok:
                rep.fail(1, key,
                         "block %s: record spec differs from manifest-rebuilt spec: %s"
                         % (block, diffs))
            rebuilt_hash = hasher(spec_row)
            if payload.get("spec_hash") != rebuilt_hash:
                rep.fail(1, key,
                         "block %s: record spec_hash %r != rebuilt spec_hash %r"
                         % (block, payload.get("spec_hash"), rebuilt_hash))
            row_hash = (row.get("spec_hash") or "").strip()
            if rebuilt_hash != row_hash:
                rep.fail(1, key,
                         "block %s: rebuilt spec_hash %r != manifest row spec_hash %r"
                         % (block, rebuilt_hash, row_hash))
            rebuilt_key = keyer(spec_row)
            if rebuilt_key != key:
                rep.fail(1, key, "block %s: rebuilt case_key %r != record key"
                         % (block, rebuilt_key))
            row_n_dof = (row.get("predicted_n_dof") or "").strip()
            rec_n_dof = payload.get("predicted_n_dof")
            if row_n_dof and rec_n_dof is not None:
                try:
                    if int(rec_n_dof) != int(row_n_dof):
                        rep.fail(1, key,
                                 "block %s: record predicted_n_dof %r != manifest %s"
                                 % (block, rec_n_dof, row_n_dof))
                except (TypeError, ValueError):
                    rep.fail(1, key,
                             "block %s: non-integer predicted_n_dof (%r / %r)"
                             % (block, rec_n_dof, row_n_dof))


def check2(rep, blocks):
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        block_dir = binfo["dir"]
        for key, rmeta in sorted((meta.get("records") or {}).items()):
            rmeta = rmeta or {}
            path = resolve(rmeta.get("file"), block_dir)
            actual = sha256_or_none(path)
            if actual is None:
                rep.fail(2, key, "block %s: retained record file missing on disk: %s"
                         % (block, rmeta.get("file")))
                continue
            if not rmeta.get("sha256"):
                rep.fail(2, key, "block %s: records[%s] records no sha256" % (block, key))
            elif actual != rmeta.get("sha256"):
                rep.fail(2, key, "block %s: record sha256 mismatch: disk %s != recorded %s"
                         % (block, actual, rmeta.get("sha256")))
        for key, attempts in sorted((meta.get("attempts") or {}).items()):
            for att in attempts or []:
                att = att or {}
                rel = att.get("file")
                if not rel:
                    continue
                path = resolve(rel, block_dir)
                actual = sha256_or_none(path)
                if actual is None:
                    rep.fail(2, key, "block %s: attempt %s file missing on disk: %s"
                             % (block, att.get("attempt"), rel))
                    continue
                if not att.get("sha256"):
                    rep.fail(2, key, "block %s: attempt %s records a file but no sha256"
                             % (block, att.get("attempt")))
                elif actual != att.get("sha256"):
                    rep.fail(2, key, "block %s: attempt %s sha256 mismatch: disk %s != recorded %s"
                             % (block, att.get("attempt"), actual, att.get("sha256")))
        for index, ent in enumerate(meta.get("failures") or []):
            ent = ent or {}
            rel = ent.get("file")
            if not rel:
                continue
            path = resolve(rel, block_dir)
            actual = sha256_or_none(path)
            if actual is None:
                rep.fail(2, ent.get("key"),
                         "block %s: failures[%d] file missing on disk: %s"
                         % (block, index, rel))
                continue
            if not ent.get("sha256"):
                rep.fail(2, ent.get("key"),
                         "block %s: failures[%d] records a file but no sha256"
                         % (block, index))
            elif actual != ent.get("sha256"):
                rep.fail(2, ent.get("key"),
                         "block %s: failures[%d] sha256 mismatch: disk %s != recorded %s"
                         % (block, index, actual, ent.get("sha256")))


def check3(rep, blocks):
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        block_dir = binfo["dir"]
        for key, rmeta in sorted((meta.get("records") or {}).items()):
            rel = (rmeta or {}).get("file")
            path = resolve(rel, block_dir)
            if path is None or not path.exists():
                rep.fail(3, key, "block %s: records[%s].file missing on disk: %s"
                         % (block, key, rel))
        for key, attempts in sorted((meta.get("attempts") or {}).items()):
            for att in attempts or []:
                att = att or {}
                rel = att.get("file")
                if not rel:
                    continue
                path = resolve(rel, block_dir)
                if path is None or not path.exists():
                    rep.fail(3, key, "block %s: attempt %s artefact missing on disk: %s"
                             % (block, att.get("attempt"), rel))
        for index, ent in enumerate(meta.get("failures") or []):
            ent = ent or {}
            rel = ent.get("file")
            if not rel:
                continue
            path = resolve(rel, block_dir)
            if path is None or not path.exists():
                rep.fail(3, ent.get("key"),
                         "block %s: failures[%d] artefact missing on disk: %s"
                         % (block, index, rel))


def check4(rep, blocks, payloads):
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        completed = meta.get("completed") is True
        ended_raw = meta.get("ended")

        # ---- completed / ended invariant (rev2 5.8, 6.5) ------------------
        # completed true REQUIRES meta.ended and meta.completed_at; completed
        # false imposes no requirement on ended (a block that ran to the end
        # with MISSING keys has ended set, a hard-crashed block has ended null).
        if completed:
            if ended_raw is None:
                rep.fail(4, None, "block %s: completed true but meta.ended is null" % block)
            if meta.get("completed_at") is None:
                rep.fail(4, None,
                         "block %s: completed true but meta.completed_at is null" % block)
        started, err = try_parse_ts(meta.get("started"))
        if started is None:
            rep.fail(4, None, "block %s: meta.started unparseable (%s)" % (block, err))
            continue

        latest_record = None
        for key, payload in sorted((payloads[block]["records"] or {}).items()):
            stamp, _err = try_parse_ts((payload or {}).get("timestamp"))
            if stamp is not None and (latest_record is None or stamp > latest_record):
                latest_record = stamp

        block_end = None
        if ended_raw is not None:
            ended, err = try_parse_ts(ended_raw)
            if ended is None:
                rep.fail(4, None, "block %s: meta.ended unparseable (%s)" % (block, err))
            else:
                block_end = ended
                if ended < started:
                    rep.fail(4, None, "block %s: meta.ended %s precedes meta.started %s"
                             % (block, ended_raw, meta.get("started")))

        incarnations = meta.get("incarnations") or []
        if not incarnations:
            rep.fail(4, None, "block %s: no incarnations recorded" % block)

        # ---- incarnation windows (rev2 6.5) ------------------------------
        # A previous incarnation interrupted by a restart is recorded with
        # outcome="interrupted" and ended=null ("touches nothing else"), so a
        # null ended is legal there; its effective end is the next
        # incarnation's started (non-overlapping windows).
        ordered = sorted(
            incarnations,
            key=lambda inc: ((inc or {}).get("incarnation")
                             if isinstance((inc or {}).get("incarnation"), int) else 10 ** 9),
        )
        n_inc = len(ordered)
        inc_map = {}
        info = []
        for position, inc in enumerate(ordered):
            inc = inc or {}
            number = inc.get("incarnation")
            is_last = (position == n_inc - 1)
            outcome = inc.get("outcome")
            inc_start, err = try_parse_ts(inc.get("started"))
            if inc_start is None:
                rep.fail(4, None, "block %s: incarnation %r started unparseable (%s)"
                         % (block, number, err))
                inc_map[number] = (inc, None, block_end)
                info.append((number, inc, None, block_end))
                continue
            inc_end_raw = inc.get("ended")
            inc_end = block_end
            if inc_end_raw is not None:
                parsed, _err = try_parse_ts(inc_end_raw)
                if parsed is None:
                    rep.fail(4, None, "block %s: incarnation %r ended unparseable (%s)"
                             % (block, number, inc_end_raw))
                else:
                    inc_end = parsed
            else:
                if is_last:
                    if outcome not in ("in_progress", "interrupted"):
                        rep.fail(4, None,
                                 "block %s: last incarnation %r has no end but outcome %r"
                                 % (block, number, outcome))
                elif outcome != "interrupted":
                    rep.fail(4, None,
                             "block %s: incarnation %r has no end but outcome %r is not "
                             "'interrupted'" % (block, number, outcome))
                if not is_last:
                    nxt_stamp, _e = try_parse_ts((ordered[position + 1] or {}).get("started"))
                    if nxt_stamp is not None:
                        inc_end = nxt_stamp
            if inc_start < started:
                rep.fail(4, None, "block %s: incarnation %r started %s precedes "
                                  "meta.started %s"
                         % (block, number, inc.get("started"), meta.get("started")))
            if position == 0 and inc_start != started:
                rep.fail(4, None, "block %s: first incarnation started %s != "
                                  "meta.started %s"
                         % (block, inc.get("started"), meta.get("started")))
            if inc_end is not None and inc_end < inc_start:
                rep.fail(4, None, "block %s: incarnation %r effective end %s precedes "
                                  "its started %s"
                         % (block, number, inc_end.isoformat(), inc.get("started")))
            inc_map[number] = (inc, inc_start, inc_end)
            info.append((number, inc, inc_start, inc_end))

        prev_number, prev_end = None, None
        for number, inc, inc_start, inc_end in info:
            if (prev_number is not None and isinstance(number, int)
                    and isinstance(prev_number, int)):
                if number != prev_number + 1:
                    rep.fail(4, None,
                             "block %s: incarnation numbers not sequential (%r -> %r)"
                             % (block, prev_number, number))
            if prev_end is not None and inc_start is not None and inc_start < prev_end:
                rep.fail(4, None,
                         "block %s: incarnation %r started %s < incarnation %r "
                         "effective end %s" % (block, number, inc.get("started"),
                                               prev_number, prev_end.isoformat()))
            prev_number, prev_end = number, inc_end

        if block_end is not None:
            for number, inc, inc_start, _e in info:
                if inc_start is not None and block_end < inc_start:
                    rep.fail(4, None,
                             "block %s: meta.ended %s precedes incarnation %r started %s"
                             % (block, ended_raw, number, inc.get("started")))

        horizon = block_end
        if horizon is None:
            horizon = latest_record
        for _n, _i, inc_start, _e in info:
            if inc_start is not None and (horizon is None or inc_start > horizon):
                horizon = inc_start

        def window_check(key, label, ts_raw, inc_number):
            stamp, err = try_parse_ts(ts_raw)
            if stamp is None:
                rep.fail(4, key, "block %s: %s timestamp invalid (%s)" % (block, label, err))
                return
            if stamp < started or (horizon is not None and stamp > horizon):
                rep.fail(4, key,
                         "block %s: %s timestamp %s outside block window [%s, %s]"
                         % (block, label, ts_raw, meta.get("started"),
                            horizon.isoformat() if horizon is not None else "unknown"))
            if inc_number is None:
                rep.fail(4, key, "block %s: %s has no incarnation" % (block, label))
                return
            record = inc_map.get(inc_number)
            if record is None:
                rep.fail(4, key, "block %s: %s names incarnation %r which is not recorded"
                         % (block, label, inc_number))
                return
            inc, inc_start, inc_end = record
            if inc_start is None:
                return
            upper = inc_end if inc_end is not None else horizon
            if stamp < inc_start or (upper is not None and stamp > upper):
                rep.fail(4, key,
                         "block %s: %s timestamp %s outside incarnation %r window [%s, %s]"
                         % (block, label, ts_raw, inc_number, inc.get("started"),
                            upper.isoformat() if upper is not None else "unknown"))

        for key, attempts in sorted((meta.get("attempts") or {}).items()):
            for att in attempts or []:
                att = att or {}
                if att.get("timestamp") is None:
                    continue
                window_check(key, "attempt %s entry" % att.get("attempt"),
                             att.get("timestamp"), att.get("incarnation"))
        for key, rmeta in sorted((meta.get("records") or {}).items()):
            rmeta = rmeta or {}
            payload = (payloads[block]["records"] or {}).get(key) or {}
            attempt_no = payload.get("attempt")
            if attempt_no is None:
                attempt_no = rmeta.get("attempt")
            att_list = (meta.get("attempts") or {}).get(key) or []
            entry = None
            for candidate in att_list:
                if (candidate or {}).get("attempt") == attempt_no:
                    entry = candidate
                    break
            if entry is None and isinstance(attempt_no, int):
                index = attempt_no - 1
                if 0 <= index < len(att_list):
                    entry = att_list[index]
            inc_number = (entry or {}).get("incarnation")
            ts_raw = payload.get("timestamp")
            if ts_raw is None:
                rep.fail(4, key, "block %s: retained record has no timestamp" % block)
                continue
            window_check(key, "record", ts_raw, inc_number)


def check5(rep, blocks, payloads):
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        for key, payload in sorted((payloads[block]["records"] or {}).items()):
            if (payload or {}).get("status") != "ok":
                continue
            value = payload.get("mode2d_dense_max")
            if value is None:
                rep.fail(5, key, "block %s: ok record has no mode2d_dense_max" % block)
            elif float(value) != DENSE_MAX_REQUIRED:
                rep.fail(5, key, "block %s: ok record mode2d_dense_max %r != %r"
                         % (block, value, DENSE_MAX_REQUIRED))
        for ident, payload in sorted((payloads[block]["attempts"] or {}).items(),
                                     key=lambda item: (str(item[0][0]), str(item[0][1]))):
            if (payload or {}).get("status") != "ok":
                continue
            key = ident[0]
            number = ident[1]
            value = payload.get("mode2d_dense_max")
            if value is None:
                rep.fail(5, key, "block %s: ok attempt %s file has no mode2d_dense_max"
                         % (block, number))
            elif float(value) != DENSE_MAX_REQUIRED:
                rep.fail(5, key, "block %s: ok attempt %s file mode2d_dense_max %r != %r"
                         % (block, number, value, DENSE_MAX_REQUIRED))
        for key, attempts in sorted((meta.get("attempts") or {}).items()):
            for att in attempts or []:
                att = att or {}
                if att.get("status") != "ok":
                    continue
                if "mode2d_dense_max" in att and att.get("mode2d_dense_max") is not None:
                    if float(att["mode2d_dense_max"]) != DENSE_MAX_REQUIRED:
                        rep.fail(5, key,
                                 "block %s: ok attempt %s entry mode2d_dense_max %r != %r"
                                 % (block, att.get("attempt"), att.get("mode2d_dense_max"),
                                    DENSE_MAX_REQUIRED))


def check6(rep, blocks, payloads, manifest_map, manifest_error):
    if manifest_error:
        rep.fail(6, None, "manifest could not be loaded: %s" % manifest_error)
        return
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        for key, payload in sorted((payloads[block]["records"] or {}).items()):
            payload = payload or {}
            if payload.get("status") != "ok":
                continue
            row = manifest_map.get(key)
            if row is None:
                rep.fail(6, key, "block %s: ok record key is not in the manifest" % block)
                continue
            result = payload.get("result") or {}
            n_dof = result.get("n_dof")
            if n_dof is None:
                rep.fail(6, key, "block %s: ok record result has no n_dof" % block)
                continue
            try:
                predicted = int((row.get("predicted_n_dof") or "").strip())
            except (TypeError, ValueError):
                rep.fail(6, key, "block %s: manifest predicted_n_dof %r is not an integer"
                         % (block, row.get("predicted_n_dof")))
                continue
            if int(n_dof) != predicted:
                rep.fail(6, key,
                         "block %s: result n_dof %s != manifest predicted_n_dof %s"
                         % (block, n_dof, predicted))


def usable_cells(blocks, payloads):
    """cells[block][closure][key] -> payload for USABLE ok records."""
    cells = {}
    for binfo in blocks:
        block = binfo["block"]
        records = (binfo["meta"] or {}).get("records") or {}
        cell = {}
        for key, rmeta in sorted(records.items()):
            payload = (payloads[block]["records"] or {}).get(key)
            if not isinstance(payload, dict):
                continue
            if payload.get("status") != "ok":
                continue
            result = payload.get("result")
            if not isinstance(result, dict):
                continue
            if not isinstance(result.get("beta"), (int, float)):
                continue
            cell[key] = payload
        cells[block] = cell
    return cells


def check7(rep, blocks, units, unit_order, duplicates, manifest_error, cells,
           manifest_rows, payloads=None):
    if manifest_error:
        rep.fail(7, None, "manifest could not be loaded: %s" % manifest_error)
        return
    for text in duplicates:
        rep.fail(7, None, text)
    if len(unit_order) != EXPECTED_UNITS:
        rep.fail(7, None, "manifest defines %d pairing units, expected %d"
                 % (len(unit_order), EXPECTED_UNITS))
    for ident in unit_order:
        members = units[ident]
        missing_closures = [c for c in CLOSURES if c not in members]
        if missing_closures:
            rep.fail(7, None, "unit %s: manifest lacks closure(s) %s"
                     % (unit_label(ident), missing_closures))
            continue
        keys = {c: members[c]["key"].strip() for c in CLOSURES}
        for binfo in blocks:
            meta = binfo["meta"]
            if meta is None:
                continue
            block = binfo["block"]
            records = meta.get("records") or {}
            specs = {}
            problems = []
            gated = []
            max_gb = None
            if meta.get("max_gb") is not None:
                try:
                    max_gb = float(meta["max_gb"])
                except (TypeError, ValueError):
                    max_gb = None
            for closure in CLOSURES:
                key = keys[closure]
                rmeta = records.get(key)
                if rmeta is None:
                    problems.append("closure %s key %s has no records entry" % (closure, key))
                    continue
                if rmeta.get("status") != "ok":
                    # rev2 9.1 / 9.3: a predicted-memory admission refusal is a
                    # LEGAL terminal state -- the unit is incomplete by gate
                    # ("missing-by-gate"), which is NOT a runtime failure and
                    # NOT the same as MISSING.  check 11 is the judge of whether
                    # the refusal itself is consistent, so check 7 never raises a
                    # second failure for it; the unit is skipped here.
                    if rmeta.get("status") == "skipped_budget":
                        payload = ((payloads or {}).get(block, {})
                                   .get("records", {}) or {}).get(key) or {}
                        predicted = payload.get("predicted_gb")
                        legal = False
                        if predicted is not None and max_gb is not None:
                            try:
                                legal = float(predicted) > max_gb
                            except (TypeError, ValueError):
                                legal = False
                        gated.append(
                            "key %s skipped_budget, predicted_gb=%s, max_gb=%s%s"
                            % (key, predicted, meta.get("max_gb"),
                               "" if legal else " [gate refusal NOT consistent; see check 11]"))
                        continue
                    problems.append("closure %s key %s record status %r (not usable ok)"
                                    % (closure, key, rmeta.get("status")))
                    continue
                payload = cells[block].get(key)
                if payload is None:
                    problems.append("closure %s key %s has no usable ok record payload"
                                    % (closure, key))
                    continue
                spec = payload.get("spec")
                if not isinstance(spec, dict):
                    problems.append("closure %s key %s record has no spec object"
                                    % (closure, key))
                    continue
                specs[closure] = spec
            if problems:
                for text in problems:
                    rep.fail(7, keys["pec_box"] if "pec_box" in keys else None,
                             "block %s unit %s: %s" % (block, unit_label(ident), text))
                continue
            if gated:
                rep.note(7, "block %s unit %s: incomplete by gate (missing-by-gate: %s)"
                         % (block, unit_label(ident), "; ".join(gated)))
                continue
            left = dict(specs["open"])
            right = dict(specs["pec_box"])
            left.pop("closure", None)
            right.pop("closure", None)
            ok, diffs = dicts_equal(left, right)
            if not ok:
                rep.fail(7, keys["pec_box"],
                         "block %s unit %s: open/pec_box specs differ outside 'closure': %s"
                         % (block, unit_label(ident), diffs))
            else:
                rep.note(7, "block %s unit %s: both closures usable; specs agree outside "
                            "'closure'" % (block, unit_label(ident)))


def check8(rep, blocks):
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        if meta.get("completed") is not True:
            rep.fail(8, None, "block %s: completed is %r (must be true)"
                     % (block, meta.get("completed")))
        if meta.get("fatal"):
            rep.fail(8, None, "block %s: meta records a fatal condition: %r"
                     % (block, str(meta.get("fatal"))[:300]))
        if meta.get("completed") is True and meta.get("ended") is None:
            rep.fail(8, None, "block %s: completed true but meta.ended is null" % block)


def check9(rep, blocks):
    readable = [b for b in blocks if b["meta"] is not None]
    for binfo in readable:
        meta = binfo["meta"]
        block = binfo["block"]
        env = meta.get("env") or {}
        if env.get("thread_env_asserted") is not True:
            rep.fail(9, None, "block %s: env.thread_env_asserted is %r (must be true)"
                     % (block, env.get("thread_env_asserted")))
        checks = env.get("thread_assert_checks")
        if not isinstance(checks, list) or not checks:
            rep.fail(9, None, "block %s: env.thread_assert_checks is missing or empty" % block)
        else:
            for position, entry in enumerate(checks):
                entry = entry or {}
                if entry.get("ok") is not True:
                    rep.fail(9, entry.get("key"),
                             "block %s: thread_assert_checks[%d] (when=%r sequence=%r) ok=%r"
                             % (block, position, entry.get("when"),
                                entry.get("sequence"), entry.get("ok")))
        tree = meta.get("source_tree") or {}
        for field in ("clean_tracked_start", "clean_tracked_end"):
            if tree.get(field) is not True:
                rep.fail(9, None, "block %s: source_tree.%s is %r (must be true)"
                         % (block, field, tree.get(field)))
        for field in ("dirty_paths_start", "dirty_paths_end"):
            value = tree.get(field)
            if value is None:
                rep.fail(9, None, "block %s: source_tree.%s missing" % (block, field))
            elif value:
                rep.fail(9, None, "block %s: source_tree.%s non-empty: %r"
                         % (block, field, value))
        if tree.get("per_case_recheck_ok") is not True:
            rep.fail(9, None, "block %s: source_tree.per_case_recheck_ok is %r (must be true)"
                     % (block, tree.get("per_case_recheck_ok")))
        start_hashes = tree.get("hashes_start")
        end_hashes = tree.get("hashes_end")
        if not isinstance(start_hashes, dict) or not isinstance(end_hashes, dict):
            rep.fail(9, None, "block %s: source_tree.hashes_start/hashes_end missing or "
                              "not objects" % block)
        else:
            ok, diffs = dicts_equal(start_hashes, end_hashes)
            if not ok:
                rep.fail(9, None,
                         "block %s: source_tree.hashes_start != hashes_end: %s"
                         % (block, diffs))
    if len(readable) != len(BLOCKS):
        missing = [b["block"] for b in blocks if b["meta"] is None]
        rep.not_evaluated(9, "cross-block comparison skipped; unreadable block meta: %s"
                          % missing)
        return
    first, second = readable[0], readable[1]
    m1, m2 = first["meta"], second["meta"]
    e1 = m1.get("env") or {}
    e2 = m2.get("env") or {}
    for field in ENV_IDENTITY_FIELDS:
        if field not in e1 or field not in e2:
            rep.fail(9, None, "env.%s missing in %s"
                     % (field, [b for b, m, e in ((first["block"], m1, e1),
                                                  (second["block"], m2, e2))
                                if field not in e]))
        elif e1.get(field) != e2.get(field):
            rep.fail(9, None, "env.%s differs between %s and %s: %r vs %r"
                     % (field, first["block"], second["block"], e1.get(field), e2.get(field)))
    if m1.get("repo_head") != m2.get("repo_head"):
        rep.fail(9, None, "repo_head differs between %s (%r) and %s (%r)"
                 % (first["block"], m1.get("repo_head"),
                    second["block"], m2.get("repo_head")))
    s1 = m1.get("sources") or {}
    s2 = m2.get("sources") or {}
    for dotted in SOURCE_COMPARE_PATHS:
        found1, value1 = dig(s1, dotted)
        found2, value2 = dig(s2, dotted)
        if not found1 or not found2:
            rep.fail(9, None, "sources.%s missing in %s"
                     % (dotted, [b for b, found in ((first["block"], found1),
                                                    (second["block"], found2)) if not found]))
            continue
        if isinstance(value1, dict) and isinstance(value2, dict):
            ok, diffs = dicts_equal(value1, value2)
            if not ok:
                rep.fail(9, None, "sources.%s differs between %s and %s: %s"
                         % (dotted, first["block"], second["block"], diffs))
        elif value1 != value2:
            rep.fail(9, None, "sources.%s differs between %s (%r) and %s (%r)"
                     % (dotted, first["block"], value1, second["block"], value2))


def check10(rep, blocks):
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        sources = meta.get("sources") or {}
        targets = []
        for name in ("runner", "driver", "analyser"):
            entry = sources.get(name) or {}
            targets.append(("%s" % name, entry.get("path"), entry.get("sha256")))
        solver = sources.get("solver") or {}
        targets.append(("solver.file", solver.get("file"), solver.get("sha256")))
        package_files = solver.get("package_files") or {}
        if isinstance(package_files, dict):
            for rel in sorted(package_files):
                targets.append(("solver.package_files[%s]" % rel, rel, package_files[rel]))
        compiled = solver.get("compiled_extensions") or {}
        if isinstance(compiled, dict):
            for rel in sorted(compiled):
                targets.append(("solver.compiled_extensions[%s]" % rel, rel, compiled[rel]))
        for name, rel, recorded in targets:
            if not rel:
                rep.fail(10, None, "block %s: %s records no path" % (block, name))
                continue
            path = resolve_source_file(rel)
            actual = sha256_or_none(path)
            if actual is None:
                rep.fail(10, None, "block %s: %s file missing on disk: %s"
                         % (block, name, rel))
                continue
            if actual != recorded:
                rep.fail(10, None, "block %s: %s on-disk sha256 %s != recorded %s (%s)"
                         % (block, name, actual, recorded, rel))


def check11(rep, blocks, payloads, manifest_order, manifest_map, manifest_sha_disk,
            manifest_error, manifest_path):
    if manifest_error:
        rep.fail(11, None, "manifest could not be loaded: %s" % manifest_error)
    summary = {}
    for binfo in blocks:
        meta = binfo["meta"]
        if meta is None:
            continue
        block = binfo["block"]
        counts = {"usable": 0, "gated": 0, "missing": 0, "complete": meta.get("completed") is True}
        if meta.get("schema") != "pairedB_meta_v1":
            rep.fail(11, None, "block %s: schema %r != 'pairedB_meta_v1'"
                     % (block, meta.get("schema")))
        if meta.get("tag") != "pairedB":
            rep.fail(11, None, "block %s: tag %r != 'pairedB'" % (block, meta.get("tag")))
        if meta.get("block") != block:
            rep.fail(11, None, "block %s: meta.block %r != %r"
                     % (block, meta.get("block"), block))
        max_gb = meta.get("max_gb")
        if max_gb is None:
            rep.fail(11, None, "block %s: max_gb missing" % block)
            max_gb_value = None
        else:
            max_gb_value = float(max_gb)
            if max_gb_value != MAX_GB_REQUIRED:
                rep.fail(11, None, "block %s: max_gb %r != %r"
                         % (block, max_gb, MAX_GB_REQUIRED))
        gate = meta.get("gate") or {}
        if gate.get("kind") != "predicted_memory_admission_threshold":
            rep.fail(11, None, "block %s: gate.kind %r != "
                               "'predicted_memory_admission_threshold'"
                     % (block, gate.get("kind")))
        keys = list(meta.get("keys") or [])
        if manifest_order and keys != list(manifest_order):
            missing = [k for k in manifest_order if k not in keys]
            extra = [k for k in keys if k not in manifest_order]
            rep.fail(11, None,
                     "block %s: meta.keys != manifest keys in manifest order "
                     "(n=%d expected=%d, missing=%s, extra=%s)"
                     % (block, len(keys), len(manifest_order), missing[:5], extra[:5]))
        if len(keys) != EXPECTED_MANIFEST_KEYS:
            rep.fail(11, None, "block %s: meta.keys has %d entries, expected %d"
                     % (block, len(keys), EXPECTED_MANIFEST_KEYS))
        manifest_rec = meta.get("manifest") or {}
        if manifest_error:
            pass
        else:
            if manifest_sha_disk is None:
                rep.fail(11, None, "manifest on disk unreadable: %s" % manifest_path)
            elif manifest_rec.get("sha256") != manifest_sha_disk:
                rep.fail(11, None,
                         "block %s: recorded manifest sha256 %r != manifest on disk %r"
                         % (block, manifest_rec.get("sha256"), manifest_sha_disk))
            declared = manifest_rec.get("path")
            if declared:
                declared_sha = sha256_or_none(resolve(declared))
                if declared_sha is None:
                    rep.fail(11, None, "block %s: meta.manifest.path missing on disk: %s"
                             % (block, declared))
                elif declared_sha != manifest_rec.get("sha256"):
                    rep.fail(11, None,
                             "block %s: meta.manifest.path %s sha256 %s != recorded %s"
                             % (block, declared, declared_sha, manifest_rec.get("sha256")))
        for name in ("prereg", "ruling"):
            entry = meta.get(name) or {}
            rel = entry.get("path")
            recorded = entry.get("sha256")
            if not rel:
                rep.fail(11, None, "block %s: %s path not recorded" % (block, name))
                continue
            actual = sha256_or_none(resolve(rel))
            if actual is None:
                rep.fail(11, None, "block %s: %s file missing on disk: %s"
                         % (block, name, rel))
            elif actual != recorded:
                rep.fail(11, None, "block %s: %s sha256 %s != recorded %s (%s)"
                         % (block, name, actual, recorded, rel))
        attempts_map = meta.get("attempts") or {}
        failures_list = meta.get("failures") or []
        for key in sorted(attempts_map):
            attempts = attempts_map.get(key) or []
            if len(attempts) > MAX_ATTEMPTS:
                rep.fail(11, key, "block %s: %d attempts recorded (max %d)"
                         % (block, len(attempts), MAX_ATTEMPTS))
            for att in attempts:
                att = att or {}
                number = att.get("attempt")
                if isinstance(number, int) and number > MAX_ATTEMPTS:
                    rep.fail(11, key, "block %s: attempt number %s exceeds max %d"
                             % (block, number, MAX_ATTEMPTS))
                status = att.get("status")
                if status in ("ok", "skipped_budget"):
                    continue
                matched = any(
                    (ent or {}).get("key") == key and (ent or {}).get("attempt") == number
                    for ent in failures_list
                )
                if not matched:
                    rep.fail(11, key,
                             "block %s: attempt %s status %r has no failures entry"
                             % (block, number, status))
        records_map = meta.get("records") or {}
        for key in manifest_order or sorted(records_map):
            rmeta = records_map.get(key)
            payload = (payloads[block]["records"] or {}).get(key)
            if rmeta is None:
                counts["missing"] += 1
                rep.fail(11, key, "block %s: key MISSING (NOT DETERMINED): no records entry"
                         % block)
                continue
            status = rmeta.get("status")
            if status == "ok":
                counts["usable"] += 1
                if payload is None:
                    continue
                predicted_gb = payload.get("predicted_gb")
                if predicted_gb is not None and max_gb_value is not None:
                    if float(predicted_gb) > max_gb_value:
                        rep.fail(11, key,
                                 "block %s: solved-above-cap inconsistency: status ok with "
                                 "predicted_gb %s > max_gb %s"
                                 % (block, predicted_gb, max_gb_value))
            elif status == "skipped_budget":
                counts["gated"] += 1
                predicted_gb = None
                if payload is not None:
                    predicted_gb = payload.get("predicted_gb")
                if predicted_gb is None:
                    rep.fail(11, key,
                             "block %s: gated record carries no predicted_gb" % block)
                elif max_gb_value is not None and float(predicted_gb) <= max_gb_value:
                    rep.fail(11, key,
                             "block %s: gated record predicted_gb %s is not > max_gb %s"
                             % (block, predicted_gb, max_gb_value))
            else:
                counts["missing"] += 1
                rep.fail(11, key,
                         "block %s: key MISSING (NOT DETERMINED): record status %r"
                         % (block, status))
        for key in sorted(records_map):
            if manifest_order and key not in manifest_map:
                rep.fail(11, key, "block %s: records key is not a manifest key" % block)
        summary[block] = counts
    return summary


# --------------------------------------------------------------------------
# Level-2: pure description of paired differences
# --------------------------------------------------------------------------
def build_raw_index(blocks, payloads, units, unit_order):
    """raw[block][ident][closure] -> detail dict (or None when unavailable)."""
    cells = usable_cells(blocks, payloads)
    raw = {}
    for binfo in blocks:
        block = binfo["block"]
        session = {}
        for ident in unit_order:
            members = units.get(ident) or {}
            per_closure = {}
            for closure in CLOSURES:
                row = members.get(closure)
                payload = cells[block].get(row["key"].strip()) if row else None
                if payload is None:
                    per_closure[closure] = None
                    continue
                result = payload.get("result") or {}
                per_closure[closure] = {
                    "key": row["key"].strip(),
                    "beta": result.get("beta"),
                    "eps_eff": result.get("eps_eff"),
                    "residual": result.get("residual"),
                    "n_dof": result.get("n_dof"),
                    "wall_s": payload.get("wall_s"),
                    "rss_mb_highwater": payload.get("rss_mb_highwater"),
                }
            session[ident] = per_closure
        raw[block] = session
    return raw


def dbeta_of(raw, block, ident):
    per_closure = (raw.get(block) or {}).get(ident)
    if not per_closure:
        return None
    pec = per_closure.get("pec_box")
    opn = per_closure.get("open")
    if not pec or not opn:
        return None
    beta_pec = pec.get("beta")
    beta_open = opn.get("beta")
    if not isinstance(beta_pec, (int, float)) or not isinstance(beta_open, (int, float)):
        return None
    return float(beta_pec) - float(beta_open)


def difference(a, b):
    if a is None or b is None:
        return None
    return float(a) - float(b)


def compare_abs(m1, m2, tol=1e-12):
    if m1 is None or m2 is None:
        return None
    left = abs(float(m1))
    right = abs(float(m2))
    if abs(right - left) <= tol:
        return "equal"
    return "larger" if right > left else "smaller"


def signs_agree(m1, m2):
    if m1 is None or m2 is None:
        return None
    return "yes" if sign_of(m1) == sign_of(m2) else "no"


def build_level2(blocks, payloads, units, unit_order, geoms, geom_order):
    raw = build_raw_index(blocks, payloads, units, unit_order)
    rows = []
    unit_records = []
    for sig in geom_order:
        by_dx = geoms[sig]
        arm, w, h, eps_r, uniform, guard = sig
        row = {
            "arm": arm, "box_w_mm": w, "box_h_mm": h, "eps_r": eps_r,
            "uniform_eps": uniform, "guard": guard,
        }
        session_values = {}
        flags = []
        have_all = True
        for block in BLOCKS:
            dbetas = {}
            for dx in DX_SEQUENCE:
                ident = by_dx.get(round(float(dx), 6))
                value = dbeta_of(raw, block, ident) if ident else None
                dbetas[dx] = value
                row["%s_dbeta_%s" % (block, fmt_dx(dx))] = fmt_num(value)
                if value is None:
                    have_all = False
            m1 = difference(dbetas[0.2], dbetas[0.4])
            m2 = difference(dbetas[0.1333], dbetas[0.2])
            row["%s_M1" % block] = fmt_signed(m1)
            row["%s_M2" % block] = fmt_signed(m2)
            agree = signs_agree(m1, m2)
            row["%s_step_signs_agree" % block] = (
                NOT_DETERMINED if agree is None
                else "step signs agree (within session): %s" % agree
            )
            comparison = compare_abs(m1, m2)
            row["%s_absM2_vs_absM1" % block] = (
                NOT_DETERMINED if comparison is None
                else "|M2| vs |M1|: %s" % comparison
            )
            session_values[block] = {
                "dbeta": dbetas, "M1": m1, "M2": m2,
                "signs_agree": agree, "abs_comparison": comparison,
            }
        s_values = {}
        for dx in DX_SEQUENCE:
            s_val = difference(session_values["s2"]["dbeta"][dx],
                               session_values["s1"]["dbeta"][dx])
            s_values[dx] = s_val
            row["S_%s" % fmt_dx(dx)] = fmt_num(s_val)
        # ---- description flags (pure description; never a verdict) ----
        if not have_all:
            flags.append("incomplete input")
        for block in BLOCKS:
            values = session_values[block]
            m1, m2 = values["M1"], values["M2"]
            if m1 is not None and m2 is not None and sign_of(m1) != sign_of(m2):
                flags.append("sign change between steps (%s)" % block)
            if m1 is not None and m2 is not None and abs(float(m2)) > abs(float(m1)):
                flags.append("growing final step (%s)" % block)
        for dx in DX_SEQUENCE:
            d1 = session_values["s1"]["dbeta"][dx]
            d2 = session_values["s2"]["dbeta"][dx]
            if d1 is not None and d2 is not None and sign_of(d1) != sign_of(d2):
                flags.append("cross-session sign difference at dx=%s" % fmt_dx(dx))
        if (session_values["s1"]["signs_agree"] is not None
                and session_values["s2"]["signs_agree"] is not None
                and session_values["s1"]["signs_agree"] != session_values["s2"]["signs_agree"]):
            flags.append("cross-session difference in step-sign agreement")
        if (session_values["s1"]["abs_comparison"] is not None
                and session_values["s2"]["abs_comparison"] is not None
                and session_values["s1"]["abs_comparison"]
                != session_values["s2"]["abs_comparison"]):
            flags.append("cross-session difference in |M2| vs |M1|")
        row["description_flags"] = (
            "%s [%s]" % (FLAG_RAISED_TEXT, "; ".join(flags)) if flags else "none"
        )
        row["resolution_status"] = RESOLUTION_STATUS
        rows.append(row)
        unit_records.append({
            "geometry": geom_label(sig),
            "dx_units": {
                fmt_dx(dx): (
                    unit_label(by_dx[round(float(dx), 6)])
                    if by_dx.get(round(float(dx), 6)) else NOT_DETERMINED
                ) for dx in DX_SEQUENCE
            },
            "s1": {
                "dbeta_by_dx": {fmt_dx(dx): session_values["s1"]["dbeta"][dx]
                                for dx in DX_SEQUENCE},
                "M1": session_values["s1"]["M1"],
                "M2": session_values["s1"]["M2"],
            },
            "s2": {
                "dbeta_by_dx": {fmt_dx(dx): session_values["s2"]["dbeta"][dx]
                                for dx in DX_SEQUENCE},
                "M1": session_values["s2"]["M1"],
                "M2": session_values["s2"]["M2"],
            },
            "S_by_dx": {fmt_dx(dx): s_values[dx] for dx in DX_SEQUENCE},
            "description_flags": flags,
            "resolution_status": RESOLUTION_STATUS,
        })
    return rows, unit_records, raw


def fmt_dx(value):
    text = ("%.4f" % float(value)).rstrip("0")
    return text + "0" if text.endswith(".") else text


LEVEL2_COLUMNS = (
    ("arm", "arm"),
    ("box_w_mm", "box_w_mm"),
    ("box_h_mm", "box_h_mm"),
    ("eps_r", "eps_r"),
    ("uniform_eps", "uniform_eps"),
    ("guard", "guard"),
    ("s1_dbeta_0.4", "s1 dbeta(0.4)"),
    ("s1_dbeta_0.2", "s1 dbeta(0.2)"),
    ("s1_dbeta_0.1333", "s1 dbeta(0.1333)"),
    ("s1_M1", "s1 M1=dbeta(0.2)-dbeta(0.4)"),
    ("s1_M2", "s1 M2=dbeta(0.1333)-dbeta(0.2)"),
    ("s1_step_signs_agree", "s1 step signs agree"),
    ("s1_absM2_vs_absM1", "s1 |M2| vs |M1|"),
    ("s2_dbeta_0.4", "s2 dbeta(0.4)"),
    ("s2_dbeta_0.2", "s2 dbeta(0.2)"),
    ("s2_dbeta_0.1333", "s2 dbeta(0.1333)"),
    ("s2_M1", "s2 M1=dbeta(0.2)-dbeta(0.4)"),
    ("s2_M2", "s2 M2=dbeta(0.1333)-dbeta(0.2)"),
    ("s2_step_signs_agree", "s2 step signs agree"),
    ("s2_absM2_vs_absM1", "s2 |M2| vs |M1|"),
    ("S_0.4", "S(c,0.4)"),
    ("S_0.2", "S(c,0.2)"),
    ("S_0.1333", "S(c,0.1333)"),
    ("description_flags", "description flags"),
    ("resolution_status", "resolution_status"),
)


# --------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------
def md_escape(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def raw_beta_rows(units, unit_order, raw):
    out = []
    for ident in unit_order:
        for closure in CLOSURES:
            row = (units.get(ident) or {}).get(closure) or {}
            key = row.get("key", "").strip()
            for block in BLOCKS:
                entry = ((raw.get(block) or {}).get(ident) or {}).get(closure)
                out.append({
                    "unit": unit_label(ident),
                    "closure": closure,
                    "dx_mm": ident[3],
                    "session": block,
                    "key": key or NOT_DETERMINED,
                    "beta": fmt_num(entry.get("beta")) if entry else NOT_DETERMINED,
                    "eps_eff": fmt_num(entry.get("eps_eff")) if entry else NOT_DETERMINED,
                    "residual": fmt_num(entry.get("residual")) if entry else NOT_DETERMINED,
                    "n_dof": fmt_num(entry.get("n_dof")) if entry else NOT_DETERMINED,
                    "wall_s": fmt_num(entry.get("wall_s")) if entry else NOT_DETERMINED,
                    "rss_mb_highwater": (
                        fmt_num(entry.get("rss_mb_highwater")) if entry else NOT_DETERMINED
                    ),
                })
    return out


def write_report(out_dir, context):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = context["report"]
    verdict = context["verdict"]
    level2_rows = context["level2_rows"]
    unit_records = context["unit_records"]
    raw_rows = context["raw_rows"]
    summary = context["counts"]
    blocks = context["blocks"]
    manifest_rows = context["manifest_rows"]

    lines = []
    add = lines.append
    add("# Scope-B paired acquisition analysis (tag `pairedB`)")
    add("")
    add("READ-ONLY analyser. Nothing in this report was produced by a solve: every")
    add("number below is re-read from the artefacts written by `run_paired_scopeB.py`")
    add("(or is an arithmetic difference between two such numbers).")
    add("")
    add("## Provenance")
    add("")
    add("- analyser: `%s`" % context["analyser_path"])
    add("- analyser sha256 (on disk now): `%s`" % context["analyser_sha_now"])
    add("- manifest: `%s` (sha256 on disk now `%s`, %d rows)"
        % (context["manifest_path"], context["manifest_sha_now"], len(manifest_rows)))
    add("- runner helper source used for spec rebuild: `%s`" % context["helper_source"])
    add("- repo_head (recorded): %s"
        % ", ".join("%s=`%s`" % (b["block"], (b["meta"] or {}).get("repo_head"))
                    for b in blocks))
    for name in ("prereg", "ruling"):
        entries = []
        for binfo in blocks:
            entry = ((binfo["meta"] or {}).get(name) or {})
            entries.append("%s: `%s` sha256 `%s`"
                           % (binfo["block"], entry.get("path"), entry.get("sha256")))
        add("- %s -- %s" % (name, " | ".join(entries)))
    add("")
    add("## Blocks")
    add("")
    add("| block | completed | started | ended | usable ok | gated | missing |")
    add("| --- | --- | --- | --- | --- | --- | --- |")
    for binfo in blocks:
        meta = binfo["meta"] or {}
        counts = summary.get(binfo["block"], {})
        add("| %s | %s | %s | %s | %s | %s | %s |" % (
            binfo["block"], meta.get("completed"), meta.get("started"),
            meta.get("ended"), counts.get("usable"), counts.get("gated"),
            counts.get("missing")))
    add("")
    add("## Recorded environment (per block, as written by the driver)")
    add("")
    add("| field | %s |" % " | ".join(b["block"] for b in blocks))
    add("| --- | %s |" % " | ".join("---" for _ in blocks))
    for field in ("platform", "python", "numpy", "scipy", "cpu_count",
                  "thread_env_set", "thread_env_asserted"):
        cells = []
        for binfo in blocks:
            env = (binfo["meta"] or {}).get("env") or {}
            cells.append(md_escape(env.get(field)))
        add("| env.%s | %s |" % (field, " | ".join(cells)))
    for field in ("clean_tracked_start", "clean_tracked_end", "per_case_recheck_ok"):
        cells = []
        for binfo in blocks:
            tree = (binfo["meta"] or {}).get("source_tree") or {}
            cells.append(md_escape(tree.get(field)))
        add("| source_tree.%s | %s |" % (field, " | ".join(cells)))
    add("")
    add("## Level-1 mechanical checks")
    add("")
    add("Verdict: **%s** (%d failure(s))" % (verdict, len(report.failures)))
    add("")
    add("| # | check | status | details |")
    add("| --- | --- | --- | --- |")
    for number in sorted(CHECKS):
        details = report.truncate_details(number, limit=6)
        add("| %d | %s | %s | %s |" % (
            number, md_escape(CHECKS[number]), report.status(number),
            md_escape(" ; ".join(details) if details else "-")))
    add("")
    add("## Level-1 failures (full list)")
    add("")
    if not report.failures:
        add("(none)")
    else:
        for item in report.failures:
            add("- check %d%s: %s" % (
                item["check"],
                "" if item["key"] is None else " [%s]" % item["key"],
                md_escape(item["detail"])))
    add("")
    add("## Wording")
    add("")
    add("Every derived quantity below is a PAIRED DIFFERENCE between two raw")
    add("numbers, and the raw inputs are listed further down in the RAW BETAS")
    add("table so the arithmetic can be checked without re-running anything:")
    add("")
    add("- `dbeta(c, dx) = beta(pec_box) - beta(open)` at the same box/eps/dx, per session;")
    add("- `M1 = dbeta(dx=0.2) - dbeta(dx=0.4)`, `M2 = dbeta(dx=0.1333) - dbeta(dx=0.2)`;")
    add("- `S(c, dx) = dbeta(s2, dx) - dbeta(s1, dx)`.")
    add("")
    add("No threshold is applied and no number is compared against any reference")
    add("value. The description flags are descriptions only; the resolution status of")
    add("every row is the literal string `%s`." % RESOLUTION_STATUS)
    add("")
    add("## Level-2 description (no threshold, no verdict)")
    add("")
    add("%d geometry signatures (3 physical boxes + 2 control fills); each row")
    add("aggregates the three dx pairing units (dx 0.4 / 0.2 / 0.1333) of one")
    add("geometry, i.e. the %d pairing units of the preregistration." % EXPECTED_UNITS)
    add("")
    header = [label for _csv_key, label in LEVEL2_COLUMNS]
    add("| " + " | ".join(md_escape(h) for h in header) + " |")
    add("| " + " | ".join("---" for _ in header) + " |")
    for row in level2_rows:
        add("| " + " | ".join(
            md_escape(row.get(csv_key, "")) for csv_key, _label in LEVEL2_COLUMNS) + " |")
    add("")
    add("## Per-unit cells (%d pairing units)" % len(unit_records))
    add("")
    add("| geometry | dx | s1 dbeta | s1 M1 | s1 M2 | s2 dbeta | s2 M1 | s2 M2 | S | flags | resolution_status |")
    add("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for record in unit_records:
        for dx_key in sorted(record["dbeta_by_dx"] if "dbeta_by_dx" in record else
                             record["s1"]["dbeta_by_dx"], key=lambda t: float(t)):
            add("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                md_escape(record["geometry"]), dx_key,
                fmt_num(record["s1"]["dbeta_by_dx"][dx_key]),
                fmt_signed(record["s1"]["M1"]),
                fmt_signed(record["s1"]["M2"]),
                fmt_num(record["s2"]["dbeta_by_dx"][dx_key]),
                fmt_signed(record["s2"]["M1"]),
                fmt_signed(record["s2"]["M2"]),
                fmt_num(record["S_by_dx"][dx_key]),
                md_escape("; ".join(record["description_flags"]) or "none"),
                record["resolution_status"]))
    add("")
    add("## RAW BETAS (inputs to the paired differences)")
    add("")
    add("| unit | closure | dx_mm | session | key | beta | eps_eff | residual | n_dof | wall_s | rss_mb_highwater |")
    add("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for entry in raw_rows:
        add("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            md_escape(entry["unit"]), entry["closure"], entry["dx_mm"],
            entry["session"], md_escape(entry["key"]), entry["beta"],
            entry["eps_eff"], entry["residual"], entry["n_dof"],
            entry["wall_s"], entry["rss_mb_highwater"]))
    add("")

    md_path = out_dir / "paired_scopeB_analysis.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")

    csv_path = out_dir / "paired_scopeB_analysis.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[k for k, _l in LEVEL2_COLUMNS])
        writer.writeheader()
        for row in level2_rows:
            writer.writerow({k: row.get(k, "") for k, _l in LEVEL2_COLUMNS})

    checks_path = out_dir / "paired_scopeB_checks.json"
    payload = {
        "level1": {
            "verdict": verdict,
            "checks": [
                {
                    "check": number,
                    "title": CHECKS[number],
                    "status": report.status(number),
                    "details": report.truncate_details(number, limit=15),
                    "failure_count": sum(1 for f in report.failures
                                         if f["check"] == number),
                }
                for number in sorted(CHECKS)
            ],
            "failures": report.failures,
        },
        "level2": {
            "note": ("pure description; no threshold applied and no verdict "
                     "reached; resolution_status is '%s' for every unit"
                     % RESOLUTION_STATUS),
            "pairing_units": len(unit_records),
            "geometry_rows": len(level2_rows),
            "rows": level2_rows,
            "units": unit_records,
            "raw_betas": raw_rows,
        },
        "provenance": {
            "paired_dir": context["paired_dir"],
            "out_dir": str(out_dir),
            "manifest": context["manifest_path"],
            "manifest_sha256_now": context["manifest_sha_now"],
            "analyser": context["analyser_path"],
            "analyser_sha256_now": context["analyser_sha_now"],
            "helper_source": context["helper_source"],
            "generated_utc": context["generated_utc"],
        },
    }
    with open(checks_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")

    return md_path, csv_path, checks_path


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=("Read-only analyser for the Scope-B paired acquisition "
                     "(pairedB). Performs 11 mechanical Level-1 checks and one "
                     "purely descriptive Level-2 pass. Never solves anything."),
    )
    parser.add_argument(
        "--paired-dir", default=DEFAULT_PAIRED_DIR,
        help="directory holding the s1/ and s2/ blocks (default: %s)"
             % DEFAULT_PAIRED_DIR,
    )
    parser.add_argument(
        "--out-dir", default=None,
        help="output directory (default: <paired-dir>/analysis)",
    )
    parser.add_argument(
        "--manifest", default=DEFAULT_MANIFEST,
        help="preregistration manifest CSV (default: %s)" % DEFAULT_MANIFEST,
    )
    return parser.parse_args(argv)


def analyse(args):
    paired_dir = Path(args.paired_dir)
    manifest_path = Path(args.manifest)
    out_dir = Path(args.out_dir) if args.out_dir else paired_dir / "analysis"

    blocks = [load_block(paired_dir, name) for name in BLOCKS]
    readable = [b for b in blocks if b["meta"] is not None]

    manifest_rows = []
    manifest_error = None
    if manifest_path.exists():
        try:
            manifest_rows = load_manifest(manifest_path)
        except Exception as exc:  # noqa: BLE001
            manifest_error = "manifest unreadable (%s): %s" % (manifest_path, exc)
    else:
        manifest_error = "manifest not found: %s" % manifest_path

    if not readable:
        print("Level-1 NOT EVALUABLE: no readable block meta.json")
        for binfo in blocks:
            print("  - %s" % binfo["meta_error"])
        print("paired-dir: %s" % paired_dir)
        print("nothing written; run run_paired_scopeB.py for both blocks first.")
        return 2

    report = Report()
    for binfo in blocks:
        if binfo["meta"] is None:
            for number in CHECKS:
                report.not_evaluated(number, "block %s: %s" % (binfo["block"],
                                                               binfo["meta_error"]))
            report.fail(11, None, "block %s: %s"
                        % (binfo["block"], binfo["meta_error"]))

    manifest_order = [row["key"].strip() for row in manifest_rows if row.get("key")]
    manifest_map = {}
    for row in manifest_rows:
        key = (row.get("key") or "").strip()
        if key:
            manifest_map[key] = row
    payloads = {b["block"]: load_payloads(b) for b in blocks}
    units, unit_order, geoms, geom_order, duplicates = build_units(manifest_rows)
    helpers = runner_helpers()
    manifest_sha = sha256_or_none(manifest_path)

    check1(report, blocks, payloads, manifest_rows, manifest_map, manifest_order,
           manifest_error, helpers)
    check2(report, blocks)
    check3(report, blocks)
    check4(report, blocks, payloads)
    check5(report, blocks, payloads)
    check6(report, blocks, payloads, manifest_map, manifest_error)
    cells = usable_cells(blocks, payloads)
    check7(report, blocks, units, unit_order, duplicates, manifest_error, cells,
           manifest_rows, payloads)
    check8(report, blocks)
    check9(report, blocks)
    check10(report, blocks)
    counts = check11(report, blocks, payloads, manifest_order, manifest_map,
                     manifest_sha, manifest_error, manifest_path)

    verdict = "PASS" if not report.failures else "FAIL"

    level2_rows, unit_records, raw = build_level2(blocks, payloads, units, unit_order,
                                                 geoms, geom_order)
    raw_rows = raw_beta_rows(units, unit_order, raw)

    analyser_path = Path(__file__).resolve()
    try:
        analyser_rel = str(analyser_path.relative_to(REPO_ROOT))
    except ValueError:
        analyser_rel = str(analyser_path)

    context = {
        "report": report,
        "verdict": verdict,
        "level2_rows": level2_rows,
        "unit_records": unit_records,
        "raw_rows": raw_rows,
        "counts": counts,
        "blocks": blocks,
        "manifest_rows": manifest_rows,
        "manifest_path": str(manifest_path),
        "manifest_sha_now": manifest_sha,
        "paired_dir": str(paired_dir),
        "analyser_path": analyser_rel,
        "analyser_sha_now": sha256_or_none(analyser_path),
        "helper_source": helpers[3],
        "generated_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
    }
    md_path, csv_path, checks_path = write_report(out_dir, context)

    print("Scope-B paired acquisition analysis (pairedB)")
    print("  paired-dir: %s" % paired_dir)
    print("  manifest  : %s" % manifest_path)
    print("  Level-1 verdict: %s  (%d failure(s))"
          % (verdict, len(report.failures)))
    for number in sorted(CHECKS):
        failures = sum(1 for f in report.failures if f["check"] == number)
        print("    [%s] check %2d: %s%s"
              % (report.status(number), number, CHECKS[number],
                 "" if failures == 0 else "  (%d failure(s))" % failures))
    for binfo in blocks:
        block_counts = counts.get(binfo["block"], {})
        print("  block %s: completed=%s usable=%s gated=%s missing=%s"
              % (binfo["block"], (binfo["meta"] or {}).get("completed"),
                 block_counts.get("usable"), block_counts.get("gated"),
                 block_counts.get("missing")))
    print("  Level-2 rows: %d geometry rows / %d pairing units; resolution_status "
          "= '%s'" % (len(level2_rows), len(unit_records), RESOLUTION_STATUS))
    print("  written: %s" % md_path)
    print("  written: %s" % csv_path)
    print("  written: %s" % checks_path)
    if report.failures:
        print("  first failures:")
        for item in report.failures[:10]:
            print("    - check %d%s: %s"
                  % (item["check"],
                     "" if item["key"] is None else " [%s]" % item["key"],
                     item["detail"]))
    return 0 if verdict == "PASS" else 2


def main(argv=None):
    args = parse_args(argv)
    try:
        return analyse(args)
    except Exception as exc:  # noqa: BLE001 - never a raw traceback
        print("pairedB analysis ABORTED: %s: %s" % (type(exc).__name__, exc))
        return 2


if __name__ == "__main__":
    sys.exit(main())
