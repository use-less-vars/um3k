#!/usr/bin/env python3
"""PART 1 tests for the Scope-B paired acquisition ANALYSER
(``analyse_paired_scopeB.py``).

No solves, no git, no network.  Every fixture is a synthetic acquisition tree
written under ``tmp_path`` for the 30 REAL manifest rows: the specs are rebuilt
from the manifest with the analyser's own helpers, so the fixture exercises the
analyser against the real manifest keys, spec hashes and predictor numbers.

The fake betas are chosen so the paired difference is exact:
    open   -> beta = 1.0
    pec_box-> beta = 1.0 + DBETA[block][dx]
so dbeta(c, dx) = DBETA[block][dx] and M1 / M2 / S are known to 1e-12.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

MC_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = MC_DIR.parents[2]
if str(MC_DIR) not in sys.path:
    sys.path.insert(0, str(MC_DIR))

import analyse_paired_scopeB as A  # noqa: E402  (path insert above)

MANIFEST_REL = "docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv"
MANIFEST_PATH = REPO_ROOT / MANIFEST_REL
PREREG_REL = "docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md"
RULING_REL = "docs/design/te_ruling_2026_12_15_scopeB_preregistration.md"
RUNNER_REL = "tools/host/mode_convergence/run_mode_convergence.py"
DRIVER_REL = "tools/host/mode_convergence/run_paired_scopeB.py"
ANALYSER_REL = "tools/host/mode_convergence/analyse_paired_scopeB.py"
SOLVER_REL = "emfit/mode2d.py"

BLOCKS = ("s1", "s2")
T0 = dt.datetime(2026, 12, 20, 0, 0, 0, tzinfo=dt.timezone.utc)
RESOLUTION_STATUS = "NOT ASSESSED (deferred to TE review)"

DBETA = {
    "s1": {0.4: 0.030, 0.2: 0.022, 0.1333: 0.017},
    "s2": {0.4: 0.034, 0.2: 0.025, 0.1333: 0.019},
}

THREAD_ENV = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
}


# ---------------------------------------------------------------------------
# small file helpers
# ---------------------------------------------------------------------------
def _iso(seconds: float) -> str:
    return (T0 + dt.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(path) -> str:
    digest = hashlib.sha256()
    digest.update(Path(path).read_bytes())
    return digest.hexdigest()


def _dump(path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=True), encoding="utf-8")


def _sources() -> dict:
    """The ``sources`` block, hashed from the REAL files on disk (cached)."""
    package_files = {}
    for path in sorted((REPO_ROOT / "emfit").rglob("*.py")):
        package_files[path.relative_to(REPO_ROOT).as_posix()] = _sha(path)
    package_files = dict(sorted(package_files.items()))
    package_digest = hashlib.sha256(
        json.dumps(package_files, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return {
        "runner": {"path": RUNNER_REL, "sha256": _sha(REPO_ROOT / RUNNER_REL)},
        "driver": {"path": DRIVER_REL, "sha256": _sha(REPO_ROOT / DRIVER_REL)},
        "analyser": {"path": ANALYSER_REL,
                     "sha256": _sha(REPO_ROOT / ANALYSER_REL), "note": None},
        "solver": {"module": "emfit.mode2d", "file": SOLVER_REL,
                   "sha256": _sha(REPO_ROOT / SOLVER_REL),
                   "package_files": package_files,
                   "package_digest": package_digest,
                   "compiled_extensions": {}},
    }


SOURCES = _sources()
HASHES = {
    "runner": SOURCES["runner"]["sha256"],
    "driver": SOURCES["driver"]["sha256"],
    "analyser": SOURCES["analyser"]["sha256"],
    "solver": SOURCES["solver"]["sha256"],
    "package_digest": SOURCES["solver"]["package_digest"],
    "compiled_extensions": {},
}


# ---------------------------------------------------------------------------
# fixture context
# ---------------------------------------------------------------------------
class Ctx:
    def __init__(self, tmp_path):
        self.tmp = Path(tmp_path)
        self.paired = self.tmp / "pairedB"
        self.out = self.tmp / "analysis"
        self.manifest = MANIFEST_PATH
        self.rows = A.load_manifest(str(MANIFEST_PATH))
        self.keys = [row["key"].strip() for row in self.rows]
        self.by_key = {row["key"].strip(): row for row in self.rows}

    # -- paths ------------------------------------------------------------
    def block_dir(self, block):
        return self.paired / block

    def meta_path(self, block):
        return self.block_dir(block) / "meta.json"

    def case_path(self, block, key):
        return self.block_dir(block) / "cases" / ("%s.json" % key)

    def attempt_path(self, block, key, n=1):
        return self.block_dir(block) / "attempts" / ("%s.attempt%d.json" % (key, n))

    # -- meta / case access ------------------------------------------------
    def load_meta(self, block):
        return json.loads(self.meta_path(block).read_text(encoding="utf-8"))

    def save_meta(self, block, meta):
        _dump(self.meta_path(block), meta)

    def load_case(self, block, key):
        return json.loads(self.case_path(block, key).read_text(encoding="utf-8"))

    def write_case(self, block, key, obj, refresh_meta=True):
        path = self.case_path(block, key)
        _dump(path, obj)
        if refresh_meta:
            meta = self.load_meta(block)
            meta["records"][key]["sha256"] = _sha(path)
            self.save_meta(block, meta)
        return obj

    def write_attempt(self, block, key, n, obj, refresh_meta=True):
        path = self.attempt_path(block, key, n)
        _dump(path, obj)
        if refresh_meta:
            meta = self.load_meta(block)
            for att in meta["attempts"].get(key) or []:
                if att.get("attempt") == n:
                    att["sha256"] = _sha(path)
            self.save_meta(block, meta)
        return obj

    def drop_case(self, block, key):
        """Delete a key's retained files and drop it from records/attempts."""
        for path in (self.case_path(block, key), self.attempt_path(block, key, 1)):
            if path.exists():
                path.unlink()
        meta = self.load_meta(block)
        meta["records"].pop(key, None)
        meta["attempts"].pop(key, None)
        self.save_meta(block, meta)

    def set_gate(self, block, key):
        """Rewrite one key as a predicted-memory-gated (skipped_budget) case."""
        payload = self.load_case(block, key)
        payload["status"] = "skipped_budget"
        payload["result"] = None
        payload["predicted_gb"] = 60.0
        payload["note"] = "predicted-memory admission refusal (fixture)"
        cpath = self.case_path(block, key)
        apath = self.attempt_path(block, key, 1)
        _dump(cpath, payload)
        _dump(apath, payload)
        meta = self.load_meta(block)
        meta["records"][key] = {"file": str(cpath), "sha256": _sha(cpath),
                                "status": "skipped_budget", "attempt": 1}
        meta["attempts"][key][0]["status"] = "skipped_budget"
        meta["attempts"][key][0]["sha256"] = _sha(apath)
        self.save_meta(block, meta)

    # -- run the analyser --------------------------------------------------
    def run(self):
        code = A.main([
            "--paired-dir", str(self.paired),
            "--out-dir", str(self.out),
            "--manifest", str(self.manifest),
        ])
        checks = json.loads(
            (self.out / "paired_scopeB_checks.json").read_text(encoding="utf-8")
        )
        with open(self.out / "paired_scopeB_analysis.csv", "r",
                  encoding="utf-8", newline="") as handle:
            csv_rows = list(csv.DictReader(handle))
        md = (self.out / "paired_scopeB_analysis.md").read_text(encoding="utf-8")
        return SimpleNamespace(
            code=code,
            checks=checks,
            csv_rows=csv_rows,
            md=md,
            verdict=checks["level1"]["verdict"],
            failures=checks["level1"]["failures"],
            status={c["check"]: c["status"] for c in checks["level1"]["checks"]},
            failing={f["check"] for f in checks["level1"]["failures"]},
        )


# ---------------------------------------------------------------------------
# fixture builder
# ---------------------------------------------------------------------------
def _result(row, spec, beta):
    eps_r = float(spec["eps_r"])
    return {
        "beta": beta,
        "beta_sq": beta * beta,
        "eps_eff": eps_r,
        "residual": 1.0e-3,
        "k0": 1.23456789,
        "chosen": 12,
        "n_candidates": 40,
        "curl_abs": 1.0e-9,
        "n_dof": int(row["predicted_n_dof"]),
        "n_pec": 24,
        "n_edges": 900,
        "n_nodes": 1200,
        "ny": 64,
        "nz": 32,
        "hs_m": 0.0024,
        "ws_m": 0.0128,
        "y0_m": 0.0,
        "eps_weighted": eps_r,
        "gap_rel": 0.05,
        "qf_note": "synthetic fixture value",
    }


def _payload(block, row, spec, index):
    key = row["key"].strip()
    dx = float(row["dx_mm"])
    if spec["closure"] == "pec_box":
        beta = 1.0 + DBETA[block][dx]
    else:
        beta = 1.0
    return {
        "key": key,
        "spec": spec,
        "spec_hash": row["spec_hash"].strip(),
        "status": "ok",
        "block": block,
        "attempt": 1,
        "mode2d_dense_max": 1000000000,
        "wall_s": float(row["predicted_wall_s"]),
        "rss_mb_highwater": 128.5,
        "note": "",
        "timestamp": _iso(40 + index),
        "result": _result(row, spec, beta),
    }


def _meta(ctx, block):
    keys = list(ctx.keys)
    return {
        "schema": "pairedB_meta_v1",
        "tag": "pairedB",
        "block": block,
        "out_dir": str(ctx.block_dir(block)),
        "keys": keys,
        "manifest": {"path": MANIFEST_REL, "sha256": _sha(MANIFEST_PATH),
                     "rows": 30},
        "prereg": {"path": PREREG_REL, "sha256": _sha(REPO_ROOT / PREREG_REL)},
        "ruling": {"path": RULING_REL, "sha256": _sha(REPO_ROOT / RULING_REL)},
        "repo_head": "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
        "sources": SOURCES,
        "source_tree": {
            "clean_tracked_start": True,
            "clean_tracked_end": True,
            "dirty_paths_start": [],
            "dirty_paths_end": [],
            "hashes_start": dict(HASHES),
            "hashes_end": dict(HASHES),
            "per_case_recheck_ok": True,
        },
        "env": {
            "platform": "fixture-linux-x86_64",
            "python": "3.12.15",
            "numpy": "2.0.0",
            "scipy": "1.14.0",
            "cpu_count": 8,
            "thread_env_set": dict(THREAD_ENV),
            "thread_env_inherited": {},
            "thread_env_asserted": True,
            "thread_assert_checks": [
                {"when": "start", "key": None, "sequence": 1, "ok": True,
                 "values": dict(THREAD_ENV)},
            ],
        },
        "max_gb": 48.0,
        "gate": {"kind": "predicted_memory_admission_threshold",
                 "note": "not a physical memory ceiling"},
        "started": _iso(0),
        "ended": _iso(300),
        "completed": True,
        "completed_at": _iso(300),
        "incarnations": [
            {"incarnation": 1, "pid": 12345,
             "argv": ["run_paired_scopeB.py", "--block", block],
             "started": _iso(0), "ended": _iso(300), "outcome": "completed",
             "keys_ok": list(keys), "keys_gated": [], "keys_skipped": []},
        ],
        "attempts": {},
        "records": {},
        "failures": [],
    }


def make_acquisition(tmp_path, mutate=None):
    """Build a complete synthetic pairedB acquisition for all 30 manifest keys."""
    ctx = Ctx(tmp_path)
    helpers = A.runner_helpers()
    maker = helpers[0]

    for block in BLOCKS:
        ctx.block_dir(block).mkdir(parents=True, exist_ok=True)
        meta = _meta(ctx, block)
        for index, row in enumerate(ctx.rows):
            key = row["key"].strip()
            spec = A.rebuild_spec(row, maker)
            payload = _payload(block, row, spec, index)
            cpath = ctx.case_path(block, key)
            apath = ctx.attempt_path(block, key, 1)
            _dump(cpath, payload)
            _dump(apath, payload)
            meta["records"][key] = {"file": str(cpath), "sha256": _sha(cpath),
                                    "status": "ok", "attempt": 1}
            meta["attempts"][key] = [
                {"attempt": 1, "incarnation": 1, "status": "ok",
                 "file": str(apath), "sha256": _sha(apath),
                 "timestamp": payload["timestamp"]},
            ]
        ctx.save_meta(block, meta)

    if mutate is not None:
        mutate(ctx)
    return ctx


# ---------------------------------------------------------------------------
# A. sanity: the PASS fixture
# ---------------------------------------------------------------------------
def test_a_sanity_pass(tmp_path):
    ctx = make_acquisition(tmp_path)
    res = ctx.run()

    assert res.code == 0, res.failures[:5]
    assert res.verdict == "PASS"
    assert res.failures == []
    assert len(res.checks["level1"]["checks"]) == 11
    assert set(res.status) == set(range(1, 12))
    assert all(status == "PASS" for status in res.status.values()), res.status
    for name in ("paired_scopeB_analysis.md", "paired_scopeB_analysis.csv",
                 "paired_scopeB_checks.json"):
        assert (ctx.out / name).is_file()


# ---------------------------------------------------------------------------
# B. manifest match (check 1)
# ---------------------------------------------------------------------------
def _control_key():
    """The manifest's dx=0.4mm control (uniform_eps) key, read from the CSV."""
    for row in A.load_manifest(str(MANIFEST_PATH)):
        key = row["key"].strip()
        if (key.startswith("open__W6.4mm_H2.4mm_dx0.4mm__eps")
                and row["uniform_eps"].strip()):
            return key
    raise AssertionError("no control row found in the manifest")


def test_b1_check1_spec_strip_w_mm_mismatch(tmp_path):
    def mutate(ctx):
        key = ctx.keys[0]
        payload = ctx.load_case("s1", key)
        payload["spec"]["strip_w_mm"] = 2.5
        ctx.write_case("s1", key, payload)

    res = make_acquisition(tmp_path, mutate).run()
    assert 1 in res.failing
    assert res.code == 2


def test_b2_check1_control_spec_missing_uniform_eps(tmp_path):
    control_key = _control_key()

    def mutate(ctx):
        payload = ctx.load_case("s1", control_key)
        assert payload["spec"].get("uniform_eps") is not None
        payload["spec"].pop("uniform_eps")
        ctx.write_case("s1", control_key, payload)

    res = make_acquisition(tmp_path, mutate).run()
    assert 1 in res.failing


def test_b3_check1_control_spec_guard_true(tmp_path):
    control_key = _control_key()

    def mutate(ctx):
        payload = ctx.load_case("s1", control_key)
        assert payload["spec"].get("guard") is False
        payload["spec"]["guard"] = True
        ctx.write_case("s1", control_key, payload)

    res = make_acquisition(tmp_path, mutate).run()
    assert 1 in res.failing


def test_b4_check1_wrong_spec_hash(tmp_path):
    def mutate(ctx):
        key = ctx.keys[2]
        payload = ctx.load_case("s1", key)
        payload["spec_hash"] = "0123456789abcdef"
        ctx.write_case("s1", key, payload)

    res = make_acquisition(tmp_path, mutate).run()
    assert 1 in res.failing


# ---------------------------------------------------------------------------
# C. pair closure (check 7)
# ---------------------------------------------------------------------------
def _pair(ctx, index=0):
    """(open_key, pec_box_key) of the unit owning manifest row ``index``."""
    known = {}
    for row in ctx.rows:
        ident = (row["arm"], row["box_w_mm"], row["box_h_mm"], row["dx_mm"],
                 row["eps_r"], row["uniform_eps"], row["guard"])
        known.setdefault(ident, {})[row["closure"]] = row["key"].strip()
    row = ctx.rows[index]
    ident = (row["arm"], row["box_w_mm"], row["box_h_mm"], row["dx_mm"],
             row["eps_r"], row["uniform_eps"], row["guard"])
    return known[ident]["open"], known[ident]["pec_box"]


def test_c1_check7_missing_pec_box_record(tmp_path):
    def mutate(ctx):
        _open_key, pec_key = _pair(ctx, 0)
        ctx.drop_case("s1", pec_key)

    res = make_acquisition(tmp_path, mutate).run()
    assert 7 in res.failing


def test_c2_check7_specs_differ_outside_closure(tmp_path):
    def mutate(ctx):
        open_key, _pec_key = _pair(ctx, 0)
        payload = ctx.load_case("s1", open_key)
        payload["spec"]["f_ghz"] = 7.5
        ctx.write_case("s1", open_key, payload)

    res = make_acquisition(tmp_path, mutate).run()
    assert 7 in res.failing


# ---------------------------------------------------------------------------
# D. provenance / hashes (checks 2, 3, 10, 11)
# ---------------------------------------------------------------------------
def test_d1_check2_record_byte_changed(tmp_path):
    def mutate(ctx):
        path = ctx.case_path("s1", ctx.keys[3])
        raw = path.read_bytes()
        path.write_bytes(raw + b" ")          # one byte, meta NOT updated

    res = make_acquisition(tmp_path, mutate).run()
    assert 2 in res.failing


def test_d2_check3_attempt_file_deleted(tmp_path):
    def mutate(ctx):
        path = ctx.attempt_path("s1", ctx.keys[5], 1)
        assert path.exists()
        path.unlink()

    res = make_acquisition(tmp_path, mutate).run()
    assert res.failing & {2, 3}


def test_d3_check3_failures_entry_nonexistent_file(tmp_path):
    def mutate(ctx):
        meta = ctx.load_meta("s1")
        meta["failures"].append({
            "key": ctx.keys[7], "attempt": 1,
            "file": str(ctx.block_dir("s1") / "cases" / "does_not_exist.json"),
            "sha256": "0" * 64, "status": "error", "note": "fixture",
            "timestamp": _iso(50),
        })
        ctx.save_meta("s1", meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert 3 in res.failing


def test_d4_check11_manifest_sha_altered(tmp_path):
    def mutate(ctx):
        for block in BLOCKS:
            meta = ctx.load_meta(block)
            meta["manifest"]["sha256"] = "0" * 64
            ctx.save_meta(block, meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert 11 in res.failing


def test_d5_check10_runner_sha_altered(tmp_path):
    def mutate(ctx):
        for block in BLOCKS:
            meta = ctx.load_meta(block)
            meta["sources"]["runner"]["sha256"] = "0" * 64
            ctx.save_meta(block, meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert 10 in res.failing
    assert 9 not in res.failing        # cross-block identity kept


# ---------------------------------------------------------------------------
# E. Level-2 content (pure description)
# ---------------------------------------------------------------------------
def test_e_level2_resolution_status_and_arithmetic(tmp_path):
    ctx = make_acquisition(tmp_path)
    res = ctx.run()
    assert res.code == 0

    assert RESOLUTION_STATUS == A.RESOLUTION_STATUS
    assert res.csv_rows, "no data rows in paired_scopeB_analysis.csv"
    for row in res.csv_rows:
        assert row["resolution_status"] == RESOLUTION_STATUS
    assert RESOLUTION_STATUS in res.md

    units = res.checks["level2"]["units"]
    assert len(units) >= 2
    checked = 0
    for unit in units:
        assert unit["resolution_status"] == RESOLUTION_STATUS
        expect_m1 = DBETA["s1"][0.2] - DBETA["s1"][0.4]
        expect_m2_s2 = DBETA["s2"][0.1333] - DBETA["s2"][0.2]
        expect_s04 = DBETA["s2"][0.4] - DBETA["s1"][0.4]
        assert unit["s1"]["M1"] == pytest.approx(expect_m1, abs=1e-12)
        assert unit["s2"]["M2"] == pytest.approx(expect_m2_s2, abs=1e-12)
        assert unit["S_by_dx"]["0.4"] == pytest.approx(expect_s04, abs=1e-12)
        checked += 1
    assert checked >= 2


# ===========================================================================
# PART 2: retention / restarts / gating / cross-block identity
#
# Where a mutation legitimately trips more than one check, the tests assert
# only that the TARGET check is in ``run().failing`` -- never exclusivity.
# ===========================================================================
def _fails(res, check):
    """The target check fails, the run exits non-zero and the verdict is FAIL."""
    assert check in res.failing, (check, sorted(res.failing))
    assert res.code != 0
    assert res.verdict == "FAIL"


def _manifest_key(index=0):
    return A.load_manifest(str(MANIFEST_PATH))[index]["key"].strip()


def _edit_meta(block, editor):
    """Mutate one block's meta.json in place."""

    def mutate(ctx):
        meta = ctx.load_meta(block)
        editor(meta)
        ctx.save_meta(block, meta)

    return mutate


def _edit_both(editor):
    """Mutate BOTH blocks' meta.json in place (editor(meta, block))."""

    def mutate(ctx):
        for block in BLOCKS:
            meta = ctx.load_meta(block)
            editor(meta, block)
            ctx.save_meta(block, meta)

    return mutate


# ---------------------------------------------------------------------------
# F. retention / retries (rev2 6.4, 9.3; checks 2, 3, 11)
# ---------------------------------------------------------------------------
def _retry_mutate(key):
    """attempt 1 = error + failures entry, attempt 2 = ok AND retained."""

    def mutate(ctx):
        for block in BLOCKS:
            ok1 = ctx.load_case(block, key)

            err = dict(ok1)
            err["status"] = "error"
            err["result"] = None
            err["attempt"] = 1
            err["timestamp"] = _iso(30)
            err["note"] = "synthetic first-attempt error"
            err_path = ctx.attempt_path(block, key, 1)
            _dump(err_path, err)

            ok2 = dict(ok1)
            ok2["attempt"] = 2
            ok2["timestamp"] = _iso(120)
            ok2_path = ctx.attempt_path(block, key, 2)
            _dump(ok2_path, ok2)

            retained = ctx.case_path(block, key)
            _dump(retained, ok2)

            meta = ctx.load_meta(block)
            meta["records"][key] = {"file": str(retained), "sha256": _sha(retained),
                                    "status": "ok", "attempt": 2}
            meta["attempts"][key] = [
                {"attempt": 1, "incarnation": 1, "status": "error",
                 "file": str(err_path), "sha256": _sha(err_path),
                 "timestamp": _iso(30)},
                {"attempt": 2, "incarnation": 1, "status": "ok",
                 "file": str(ok2_path), "sha256": _sha(ok2_path),
                 "timestamp": _iso(120)},
            ]
            meta["failures"] = list(meta.get("failures") or []) + [
                {"key": key, "attempt": 1, "file": str(err_path),
                 "sha256": _sha(err_path), "status": "error",
                 "note": "synthetic", "timestamp": _iso(30)},
            ]
            ctx.save_meta(block, meta)

    return mutate


def test_f1_retry_error_then_ok_passes(tmp_path):
    key = _manifest_key()
    ctx = make_acquisition(tmp_path, _retry_mutate(key))
    res = ctx.run()

    assert res.code == 0, res.failures[:5]
    assert res.verdict == "PASS"
    assert res.failures == []
    for block in BLOCKS:
        meta = ctx.load_meta(block)
        err_path = ctx.attempt_path(block, key, 1)
        assert err_path.is_file()
        assert any(ent.get("file") == str(err_path) for ent in meta["failures"])
        assert meta["records"][key]["attempt"] == 2
        assert meta["records"][key]["status"] == "ok"


def test_f2_three_attempts_fails_check11(tmp_path):
    key = _manifest_key()

    def mutate(ctx):
        for block in BLOCKS:
            meta = ctx.load_meta(block)
            meta["attempts"][key].append(
                {"attempt": 3, "incarnation": 1, "status": "ok",
                 "timestamp": _iso(150)})
            ctx.save_meta(block, meta)

    res = make_acquisition(tmp_path, mutate).run()
    _fails(res, 11)


def test_f3_error_attempt_without_failures_entry_fails_check11(tmp_path):
    key = _manifest_key()

    def mutate(ctx):
        for block in BLOCKS:
            meta = ctx.load_meta(block)
            meta["attempts"][key][0]["status"] = "error"
            ctx.save_meta(block, meta)

    res = make_acquisition(tmp_path, mutate).run()
    _fails(res, 11)
    assert any(f["check"] == 11 and f["key"] == key
               and "no failures entry" in f["detail"] for f in res.failures)


def test_f4_error_only_record_is_missing_not_determined(tmp_path):
    key = _manifest_key()

    def mutate(ctx):
        for block in BLOCKS:
            payload = ctx.load_case(block, key)
            payload["status"] = "error"
            payload["result"] = None
            payload["note"] = "synthetic error-only record"
            ctx.write_case(block, key, payload)
            att = ctx.attempt_path(block, key, 1)
            _dump(att, payload)
            meta = ctx.load_meta(block)
            meta["records"][key]["status"] = "error"
            meta["attempts"][key][0]["status"] = "error"
            meta["attempts"][key][0]["sha256"] = _sha(att)
            meta["failures"] = list(meta.get("failures") or []) + [
                {"key": key, "attempt": 1, "file": str(att),
                 "sha256": _sha(att), "status": "error",
                 "note": "synthetic", "timestamp": _iso(30)}]
            ctx.save_meta(block, meta)

    res = make_acquisition(tmp_path, mutate).run()
    _fails(res, 11)
    assert any(f["check"] == 11 and f["key"] == key
               and ("MISSING" in f["detail"] or "NOT DETERMINED" in f["detail"])
               for f in res.failures), [f for f in res.failures if f["check"] == 11][:5]


def test_f5_error_attempt_retained_while_ok_attempt_exists(tmp_path):
    """records[key] keeps the ERROR attempt although attempt 2 succeeded.

    The analyser has no dedicated "wrong-attempt retention" check; the
    inconsistency is caught by check 11 through the generic
    MISSING (NOT DETERMINED) record-status path (and by check 7, which
    requires records[*].status == "ok").
    """
    key = _manifest_key()

    def mutate(ctx):
        for block in BLOCKS:
            ok1 = ctx.load_case(block, key)
            err = dict(ok1)
            err["status"] = "error"
            err["result"] = None
            err["attempt"] = 1
            err["timestamp"] = _iso(30)
            err["note"] = "synthetic error"
            err_path = ctx.attempt_path(block, key, 1)
            _dump(err_path, err)

            ok2 = dict(ok1)
            ok2["attempt"] = 2
            ok2["timestamp"] = _iso(120)
            ok_path = ctx.attempt_path(block, key, 2)
            _dump(ok_path, ok2)

            retained = ctx.case_path(block, key)
            _dump(retained, err)

            meta = ctx.load_meta(block)
            meta["records"][key] = {"file": str(retained), "sha256": _sha(retained),
                                    "status": "error", "attempt": 1}
            meta["attempts"][key] = [
                {"attempt": 1, "incarnation": 1, "status": "error",
                 "file": str(err_path), "sha256": _sha(err_path),
                 "timestamp": _iso(30)},
                {"attempt": 2, "incarnation": 1, "status": "ok",
                 "file": str(ok_path), "sha256": _sha(ok_path),
                 "timestamp": _iso(120)},
            ]
            meta["failures"] = list(meta.get("failures") or []) + [
                {"key": key, "attempt": 1, "file": str(err_path),
                 "sha256": _sha(err_path), "status": "error",
                 "note": "synthetic", "timestamp": _iso(30)}]
            ctx.save_meta(block, meta)

    res = make_acquisition(tmp_path, mutate).run()
    _fails(res, 11)
    assert 7 in res.failing


# ---------------------------------------------------------------------------
# G. restart / incarnation windows (rev2 6.5; check 4)
# ---------------------------------------------------------------------------
RESTART_START = 200.0
RESTART_END = 400.0


def _legal_restart(ctx):
    """rev2 6.5: incarnation 1 interrupted (ended=null), incarnation 2 completed.

    Every record / attempt timestamp moves into [T0+200, T0+400] and every
    attempts entry is attributed to incarnation 2.
    """
    for block in BLOCKS:
        meta = ctx.load_meta(block)
        first = dict(meta["incarnations"][0])
        first.update({"incarnation": 1, "started": _iso(0), "ended": None,
                      "outcome": "interrupted"})
        second = dict(meta["incarnations"][0])
        second.update({"incarnation": 2, "started": _iso(RESTART_START),
                       "ended": _iso(RESTART_END), "outcome": "completed"})
        meta["incarnations"] = [first, second]
        meta["ended"] = _iso(RESTART_END)
        meta["completed"] = True
        meta["completed_at"] = _iso(RESTART_END)
        ctx.save_meta(block, meta)

        for index, key in enumerate(ctx.keys):
            stamp = _iso(RESTART_START + 1 + index)
            payload = ctx.load_case(block, key)
            payload["timestamp"] = stamp
            ctx.write_case(block, key, payload)
            ctx.write_attempt(block, key, 1, payload)
            meta = ctx.load_meta(block)
            meta["attempts"][key][0]["incarnation"] = 2
            meta["attempts"][key][0]["timestamp"] = stamp
            ctx.save_meta(block, meta)


def _restart_then(extra):
    def mutate(ctx):
        _legal_restart(ctx)
        extra(ctx)

    return mutate


def test_g1_legal_restart_interrupted_incarnation_passes(tmp_path):
    res = make_acquisition(tmp_path, _legal_restart).run()
    assert res.code == 0, res.failures[:5]
    assert res.verdict == "PASS"
    assert res.failures == []


def test_g2_record_timestamp_before_incarnation_start(tmp_path):
    key = _manifest_key()

    def extra(ctx):
        payload = ctx.load_case("s1", key)
        payload["timestamp"] = _iso(100)  # incarnation 2 starts at T0+200
        ctx.write_case("s1", key, payload)

    res = make_acquisition(tmp_path, _restart_then(extra)).run()
    _fails(res, 4)


def test_g3_record_timestamp_after_incarnation_end(tmp_path):
    key = _manifest_key()

    def extra(ctx):
        payload = ctx.load_case("s1", key)
        payload["timestamp"] = _iso(RESTART_END + 1)
        ctx.write_case("s1", key, payload)

    res = make_acquisition(tmp_path, _restart_then(extra)).run()
    _fails(res, 4)


def test_g4_non_last_incarnation_completed_without_end(tmp_path):
    def extra(ctx):
        meta = ctx.load_meta("s1")
        meta["incarnations"][0]["outcome"] = "completed"  # ended is null
        ctx.save_meta("s1", meta)

    res = make_acquisition(tmp_path, _restart_then(extra)).run()
    _fails(res, 4)


def test_g5_record_timestamp_not_iso(tmp_path):
    key = _manifest_key()

    def extra(ctx):
        payload = ctx.load_case("s1", key)
        payload["timestamp"] = "not-a-timestamp"
        ctx.write_case("s1", key, payload)

    res = make_acquisition(tmp_path, _restart_then(extra)).run()
    _fails(res, 4)


def test_g6_impossible_incarnation_order(tmp_path):
    def extra(ctx):
        meta = ctx.load_meta("s1")
        meta["incarnations"][0]["started"] = _iso(250)  # incarnation 2 starts 200
        ctx.save_meta("s1", meta)

    res = make_acquisition(tmp_path, _restart_then(extra)).run()
    _fails(res, 4)


def test_g7_completed_true_with_ended_null(tmp_path):
    def extra(ctx):
        meta = ctx.load_meta("s1")
        meta["completed"] = True
        meta["ended"] = None
        ctx.save_meta("s1", meta)

    res = make_acquisition(tmp_path, _restart_then(extra)).run()
    _fails(res, 4)


def test_g8_completed_true_with_completed_at_null(tmp_path):
    def extra(ctx):
        meta = ctx.load_meta("s1")
        meta["completed"] = True
        meta["completed_at"] = None
        ctx.save_meta("s1", meta)

    res = make_acquisition(tmp_path, _restart_then(extra)).run()
    _fails(res, 4)


def test_g9_completed_false_with_ended_is_accepted_by_check4(tmp_path):
    def mutate(ctx):
        for block in BLOCKS:
            meta = ctx.load_meta(block)
            meta["completed"] = False
            ctx.save_meta(block, meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert 4 not in res.failing, [f for f in res.failures if f["check"] == 4][:5]
    assert 8 in res.failing  # check 8 is what rejects an incomplete block
    assert res.code != 0
    assert res.verdict == "FAIL"


# ---------------------------------------------------------------------------
# H. gating (rev2 2, 9.1; check 11)
# ---------------------------------------------------------------------------
def _gate_key(key, predicted_gb):
    """Mark one key skipped_budget (predicted-memory admission) in both blocks."""

    def mutate(ctx):
        for block in BLOCKS:
            ctx.set_gate(block, key)
            payload = ctx.load_case(block, key)
            payload["predicted_gb"] = predicted_gb
            ctx.write_case(block, key, payload)
            ctx.write_attempt(block, key, 1, payload)

    return mutate


def test_h1_check11_accepts_gated_record_above_cap(tmp_path):
    """A skipped_budget record with predicted_gb > 48 is consistent for check 11.

    check 11 counts it as ``gated`` and does NOT fail.  The full-run verdict
    still cannot be PASS -- see test_h1b_gated_record_full_pass.
    """
    key = _manifest_key()
    res = make_acquisition(tmp_path, _gate_key(key, 60.0)).run()
    assert 11 not in res.failing, [f for f in res.failures if f["check"] == 11][:5]


def test_h1b_gated_record_full_pass(tmp_path):
    """A legally gated key is missing-by-gate, not a failure: verdict PASS.

    rev2 9.1: the unit that owns the key is reported as incomplete by gate
    (check 7 note, no failure) and check 11 counts it as gated.
    """
    key = _manifest_key()
    res = make_acquisition(tmp_path, _gate_key(key, 60.0)).run()
    assert res.verdict == "PASS"
    assert res.code == 0
    assert res.failures == []
    assert res.status[7] == "PASS"
    details = [text for entry in res.checks["level1"]["checks"]
               if entry.get("check") == 7
               for text in entry.get("details", [])]
    assert any("incomplete by gate" in text for text in details), details[:3]


def test_h2_gated_record_not_above_cap_fails_check11(tmp_path):
    key = _manifest_key()
    res = make_acquisition(tmp_path, _gate_key(key, 30.0)).run()
    _fails(res, 11)
    assert any(f["check"] == 11 and f["key"] == key
               and "not > max_gb" in f["detail"] for f in res.failures)


def test_h3_ok_record_above_cap_fails_check11(tmp_path):
    key = _manifest_key()

    def mutate(ctx):
        for block in BLOCKS:
            payload = ctx.load_case(block, key)
            payload["predicted_gb"] = 60.0
            ctx.write_case(block, key, payload)

    res = make_acquisition(tmp_path, mutate).run()
    _fails(res, 11)
    assert any(f["check"] == 11 and f["key"] == key
               and "solved-above-cap" in f["detail"] for f in res.failures)


def test_h4_wrong_max_gb_fails_check11(tmp_path):
    res = make_acquisition(
        tmp_path, _edit_both(lambda meta, block: meta.update({"max_gb": 50.0}))).run()
    _fails(res, 11)
    assert any(f["check"] == 11 and "max_gb" in f["detail"] for f in res.failures)


def test_h5_wrong_gate_kind_fails_check11(tmp_path):
    def editor(meta, block):
        gate = dict(meta["gate"])
        gate["kind"] = "physical_memory_ceiling"
        meta["gate"] = gate

    res = make_acquisition(tmp_path, _edit_both(editor)).run()
    _fails(res, 11)
    assert any(f["check"] == 11 and "gate.kind" in f["detail"] for f in res.failures)


# ---------------------------------------------------------------------------
# I. cross-block env / source identity (rev2 4.4, 4.5; check 9)
# ---------------------------------------------------------------------------
def test_i1_env_numpy_differs_fails_check9(tmp_path):
    res = make_acquisition(
        tmp_path,
        _edit_meta("s2", lambda meta: meta["env"].update({"numpy": "9.9.9"})),
    ).run()
    _fails(res, 9)


def test_i2_env_cpu_count_differs_fails_check9(tmp_path):
    res = make_acquisition(
        tmp_path,
        _edit_meta("s2", lambda meta: meta["env"].update({"cpu_count": 64})),
    ).run()
    _fails(res, 9)


def test_i3_env_thread_env_set_differs_fails_check9(tmp_path):
    def editor(meta):
        env = dict(meta["env"]["thread_env_set"])
        env["OMP_NUM_THREADS"] = "4"
        meta["env"]["thread_env_set"] = env

    res = make_acquisition(tmp_path, _edit_meta("s2", editor)).run()
    _fails(res, 9)


def test_i4_thread_assert_check_not_ok_fails_check9(tmp_path):
    def editor(meta):
        checks = list(meta["env"]["thread_assert_checks"])
        checks[0] = dict(checks[0], ok=False)
        meta["env"]["thread_assert_checks"] = checks

    res = make_acquisition(tmp_path, _edit_meta("s2", editor)).run()
    _fails(res, 9)


def test_i5_repo_head_differs_fails_check9(tmp_path):
    res = make_acquisition(
        tmp_path,
        _edit_meta("s2", lambda meta: meta.update({"repo_head": "cafebabe" * 5})),
    ).run()
    _fails(res, 9)


def test_i6_solver_package_digest_differs_fails_check9(tmp_path):
    def editor(meta):
        solver = dict(meta["sources"]["solver"])
        solver["package_digest"] = "0" * 64
        meta["sources"]["solver"] = solver

    res = make_acquisition(tmp_path, _edit_meta("s2", editor)).run()
    _fails(res, 9)


def test_i7_clean_tracked_start_false_fails_check9(tmp_path):
    res = make_acquisition(
        tmp_path,
        _edit_meta("s2", lambda meta: meta["source_tree"].update(
            {"clean_tracked_start": False})),
    ).run()
    _fails(res, 9)


def test_i8_per_case_recheck_ok_false_fails_check9(tmp_path):
    res = make_acquisition(
        tmp_path,
        _edit_meta("s2", lambda meta: meta["source_tree"].update(
            {"per_case_recheck_ok": False})),
    ).run()
    _fails(res, 9)


def test_i9_hashes_start_neq_hashes_end_fails_check9(tmp_path):
    def editor(meta):
        tree = meta["source_tree"]
        end = dict(tree["hashes_end"])
        end["runner"] = "f" * 64
        tree["hashes_end"] = end

    res = make_acquisition(tmp_path, _edit_meta("s2", editor)).run()
    _fails(res, 9)


def test_i10_block_not_completed_fails_check8(tmp_path):
    res = make_acquisition(
        tmp_path,
        _edit_meta("s1", lambda meta: meta.update({"completed": False})),
    ).run()
    _fails(res, 8)

