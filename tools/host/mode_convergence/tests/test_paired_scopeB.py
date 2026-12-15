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
