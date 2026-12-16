#!/usr/bin/env python3
"""PART 1 tests for the REVISION-3 Scope-B paired acquisition ANALYSER
(``analyse_paired_scopeB_rev3.py``).

No solves, no git, no network.  Every fixture is a synthetic rev3 acquisition
tree written under ``tmp_path`` for the 30 REAL manifest rows: the rev2
manifest CSV and the rev2 prereg markdown are BYTE-COPIED into ``tmp_path``,
every path named by ``pair.json`` and by ``meta.json`` points at a copy, and
the specs are rebuilt from the manifest with the analyser's own helpers, so
the fixture exercises the analyser against the real manifest keys, spec hashes
and predictor numbers while reading no governing document from the repo.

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

import analyse_paired_scopeB_rev3 as A  # noqa: E402  (path insert above)
import run_paired_scopeB_rev3 as D  # noqa: E402  (path insert above)

TAG = "pairedB_rev3"
META_SCHEMA = "pairedB_rev3_meta_v1"
PAIR_SCHEMA = "pairedB_rev3_pair_v1"
POLICY = "B"

REV2_CSV_REL = (
    "docs/design/preregistration_paired_two_session_scopeB_2026_12_15"
    ".configs.csv"
)
REV2_MD_REL = (
    "docs/design/"
    "preregistration_paired_two_session_scopeB_2026_12_15_rev2.md"
)
REV2_CSV_SRC = REPO_ROOT / REV2_CSV_REL
REV2_MD_SRC = REPO_ROOT / REV2_MD_REL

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

#: 40-char lowercase hex: the write-once anchor's frozen revision
FROZEN_REV = "a1b2c3d4" * 5
HEADS = {"s1": "cafe1234" * 5, "s2": "beef5678" * 5}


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
    text = json.dumps(obj, indent=1, sort_keys=True)
    path.write_text(text, encoding="utf-8")


def _write_pair_file(path, pair) -> None:
    """Write ``pair.json`` exactly as the driver does (trailing newline)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(pair, indent=1, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8")


def _copy_bytes(src, dst) -> None:
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(Path(src).read_bytes())


# ---------------------------------------------------------------------------
# fixture context
# ---------------------------------------------------------------------------
class Ctx:
    def __init__(self, tmp_path):
        self.tmp = Path(tmp_path)
        self.paired = self.tmp / "pairedB_rev3"
        self.out = self.tmp / "analysis"
        self.manifest = self.tmp / "manifest.csv"
        self.ruling = self.tmp / "ruling.md"
        self.prereg_copy = self.tmp / "prereg_copy.md"
        _copy_bytes(REV2_CSV_SRC, self.manifest)
        _copy_bytes(REV2_MD_SRC, self.prereg_copy)
        self.ruling.write_bytes(b"# fixture ruling document\n")
        self.rows = A.load_manifest(str(self.manifest))
        self.keys = [row["key"].strip() for row in self.rows]
        self.by_key = {row["key"].strip(): row for row in self.rows}
        self.pair_path = self.paired / "pair.json"
        self.ext_path = None
        self.sources = None
        self.pair = None
        self.pair_sha = None

    # -- paths ------------------------------------------------------------
    def block_dir(self, block):
        return self.paired / block

    def meta_path(self, block):
        return self.block_dir(block) / "meta.json"

    def case_path(self, block, key):
        return self.block_dir(block) / "cases" / ("%s.json" % key)

    def attempt_path(self, block, key, n=1):
        return self.block_dir(block) / "attempts" / ("%s.attempt%d.json"
                                                     % (key, n))

    # -- meta / case access -----------------------------------------------
    def load_meta(self, block):
        return json.loads(self.meta_path(block).read_text(encoding="utf-8"))

    def save_meta(self, block, meta):
        _dump(self.meta_path(block), meta)

    def load_case(self, block, key):
        text = self.case_path(block, key).read_text(encoding="utf-8")
        return json.loads(text)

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
        paths = (self.case_path(block, key),
                 self.attempt_path(block, key, 1))
        for path in paths:
            if path.exists():
                path.unlink()
        meta = self.load_meta(block)
        meta["records"].pop(key, None)
        meta["attempts"].pop(key, None)
        self.save_meta(block, meta)

    def rewrite_pair(self, pair):
        """Rewrite ``pair.json`` and re-bind both metas to the new sha256."""
        _write_pair_file(self.pair_path, pair)
        sha = _sha(self.pair_path)
        for block in BLOCKS:
            meta = self.load_meta(block)
            meta["pair"]["sha256"] = sha
            self.save_meta(block, meta)
        self.pair = pair
        self.pair_sha = sha
        return sha

    # -- run the analyser --------------------------------------------------
    def run(self):
        code = A.main([
            "--paired-dir", str(self.paired),
            "--out-dir", str(self.out),
            "--manifest", str(self.manifest),
        ])
        checks_text = (self.out / "paired_scopeB_checks.json").read_text(
            encoding="utf-8")
        checks = json.loads(checks_text)
        with open(self.out / "paired_scopeB_analysis.csv", "r",
                  encoding="utf-8", newline="") as handle:
            csv_rows = list(csv.DictReader(handle))
        md_path = self.out / "paired_scopeB_analysis.md"
        md = md_path.read_text(encoding="utf-8")
        return SimpleNamespace(
            code=code,
            checks=checks,
            csv_rows=csv_rows,
            md=md,
            verdict=checks["level1"]["verdict"],
            failures=checks["level1"]["failures"],
            status={c["check"]: c["status"]
                    for c in checks["level1"]["checks"]},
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


def _sources(ctx):
    """The driver's real ``sources`` structure plus one fixture extension."""
    sources = D.hash_sources()
    ext = ctx.tmp / "fake_ext.so"
    ext.write_bytes(b"fixture-extension-bytes-1")
    ctx.ext_path = ext
    compiled = dict(sources["solver"].get("compiled_extensions") or {})
    compiled[str(ext)] = A.sha256_file(ext)
    sources["solver"]["compiled_extensions"] = compiled
    return sources


def _sources_copy(sources):
    """A deep copy of a ``sources`` object (what the driver records)."""
    return json.loads(json.dumps(sources))


def _governing(ctx):
    return {
        "prereg": {"path": str(ctx.prereg_copy),
                   "sha256": _sha(ctx.prereg_copy)},
        "manifest": {"path": str(ctx.manifest),
                     "sha256": _sha(ctx.manifest),
                     "rows": len(ctx.rows)},
        "ruling": {"path": str(ctx.ruling), "sha256": _sha(ctx.ruling)},
    }


def _pair_obj(ctx):
    sources = ctx.sources
    flat = D.flat_file_hashes(sources)
    return {
        "schema": PAIR_SCHEMA,
        "tag": TAG,
        "policy": POLICY,
        "created_utc": _iso(-10),
        "frozen_source_revision": FROZEN_REV,
        "governing_docs": _governing(ctx),
        "source_hashes": _sources_copy(sources),
        "file_hashes": flat,
        "n_files": len(flat),
    }


def _match_obj():
    return {"ok": True, "mismatching": [], "missing": [], "extra": [],
            "package_digest_ok": True}


def _meta(ctx, block, pair, pair_sha):
    keys = list(ctx.keys)
    governing = _governing(ctx)
    return {
        "schema": META_SCHEMA,
        "tag": TAG,
        "block": block,
        "out_dir": str(ctx.block_dir(block)),
        "keys": keys,
        "manifest": json.loads(json.dumps(governing["manifest"])),
        "prereg": json.loads(json.dumps(governing["prereg"])),
        "ruling": json.loads(json.dumps(governing["ruling"])),
        "pair": {"path": str(ctx.pair_path), "sha256": pair_sha},
        "policy": POLICY,
        "frozen_source_revision": FROZEN_REV,
        "source_hashes": _sources_copy(ctx.sources),
        "file_hashes": dict(pair["file_hashes"]),
        "source_tree": {
            "clean_tracked_start": True,
            "clean_tracked_end": True,
            "dirty_paths_start": [],
            "dirty_paths_end": [],
            "hashes_start": _sources_copy(ctx.sources),
            "hashes_end": _sources_copy(ctx.sources),
            "match_start": _match_obj(),
            "match_end": _match_obj(),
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
            {"incarnation": 1, "incarnation_head": HEADS[block], "pid": 12345,
             "argv": ["run_paired_scopeB_rev3.py", "--block", block],
             "started": _iso(0), "ended": _iso(300), "outcome": "completed",
             "keys_ok": list(keys), "keys_gated": [], "keys_skipped": [],
             "commits_since_anchor": []},
        ],
        "attempts": {},
        "records": {},
        "failures": [],
    }


def make_acquisition(tmp_path, mutate=None):
    """Build a complete synthetic rev3 paired acquisition (30 keys)."""
    ctx = Ctx(tmp_path)
    ctx.sources = _sources(ctx)
    pair = _pair_obj(ctx)
    _write_pair_file(ctx.pair_path, pair)
    pair_sha = _sha(ctx.pair_path)
    ctx.pair = json.loads(ctx.pair_path.read_text(encoding="utf-8"))
    ctx.pair_sha = pair_sha

    maker = A.runner_helpers()[0]
    for block in BLOCKS:
        ctx.block_dir(block).mkdir(parents=True, exist_ok=True)
        meta = _meta(ctx, block, ctx.pair, pair_sha)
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
def test_t15_happy_path_pass(tmp_path):
    ctx = make_acquisition(tmp_path)
    res = ctx.run()

    assert res.code == 0, res.failures[:5]
    assert res.verdict == "PASS"
    assert res.failures == []
    assert len(res.checks["level1"]["checks"]) == 11
    assert all(status == "PASS" for status in res.status.values()), res.status
    for name in ("paired_scopeB_analysis.md", "paired_scopeB_analysis.csv",
                 "paired_scopeB_checks.json"):
        assert (ctx.out / name).is_file()
    assert TAG in res.md
    assert "frozen_source_revision" in res.md
    assert ctx.pair_sha in res.md
    # ``repo_head`` may appear ONLY as part of the check-11 title: a rev3
    # meta never carries it, and the report never records one.
    for line in res.md.splitlines():
        if "repo_head" in line:
            assert line.startswith("| 11 |"), line


# ---------------------------------------------------------------------------
# pair anchor: missing (13a) / bad schema (13b)
# ---------------------------------------------------------------------------
def test_t13a_pair_json_missing(tmp_path):
    def mutate(ctx):
        ctx.pair_path.unlink()

    res = make_acquisition(tmp_path, mutate).run()
    assert 7 in res.failing
    assert {9, 10, 11} <= res.failing
    assert res.code == 2


def test_t13b_pair_json_bad_schema(tmp_path):
    def mutate(ctx):
        pair = json.loads(ctx.pair_path.read_text(encoding="utf-8"))
        pair["schema"] = "pairedB_rev3_pair_v0"
        _write_pair_file(ctx.pair_path, pair)

    res = make_acquisition(tmp_path, mutate).run()
    assert 7 in res.failing
    assert res.code == 2


# ---------------------------------------------------------------------------
# frozen identity: incarnation heads are informational, source identity
# differences fail 9, and the legacy repo_head key fails 11
# ---------------------------------------------------------------------------
def test_t9_incarnation_heads_differ_is_informational(tmp_path):
    new_head = "0f0f0f0f" * 5

    def mutate(ctx):
        meta = ctx.load_meta("s2")
        meta["incarnations"][0]["incarnation_head"] = new_head
        ctx.save_meta("s2", meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert res.code == 0, res.failures[:5]
    assert res.verdict == "PASS"
    assert 9 not in res.failing
    heads = res.checks["provenance"]["incarnation_heads"]
    assert heads["s1"] == [HEADS["s1"]]
    assert heads["s2"] == [new_head]
    assert HEADS["s1"] in res.md
    assert new_head in res.md


def test_t10_frozen_source_revision_differs(tmp_path):
    def mutate(ctx):
        meta = ctx.load_meta("s1")
        meta["frozen_source_revision"] = "9" * 40
        ctx.save_meta("s1", meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert 9 in res.failing
    assert res.code == 2


def test_t11_file_hashes_differ(tmp_path):
    def mutate(ctx):
        meta = ctx.load_meta("s1")
        rel = next(iter(sorted(meta["file_hashes"])))
        meta["file_hashes"][rel] = "0" * 64
        ctx.save_meta("s1", meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert 9 in res.failing
    assert res.code == 2


def test_t12_repo_head_key_forbidden(tmp_path):
    def mutate(ctx):
        meta = ctx.load_meta("s2")
        meta["repo_head"] = "deadbeef" * 5
        ctx.save_meta("s2", meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert 11 in res.failing
    assert res.code == 2


# ---------------------------------------------------------------------------
# protected-file integrity (14a / 14b / 14c) and a stale pair bind (13c)
# ---------------------------------------------------------------------------
def test_t14a_protected_file_changed_on_disk(tmp_path):
    def mutate(ctx):
        ctx.ext_path.write_bytes(b"fixture-extension-bytes-2")

    res = make_acquisition(tmp_path, mutate).run()
    assert 10 in res.failing
    assert res.code == 2
    details = [f["detail"] for f in res.failures if f["check"] == 10]
    assert any("fake_ext.so" in d for d in details), details


def test_t14b_protected_file_deleted(tmp_path):
    def mutate(ctx):
        ctx.ext_path.unlink()

    res = make_acquisition(tmp_path, mutate).run()
    assert 10 in res.failing
    assert res.code == 2
    details = [f["detail"] for f in res.failures if f["check"] == 10]
    assert any("fake_ext.so" in d or "missing" in d
               for d in details), details


def test_t14c_governing_ruling_changed(tmp_path):
    def mutate(ctx):
        ctx.ruling.write_bytes(ctx.ruling.read_bytes()
                               + b"fixture ruling amendment\n")

    res = make_acquisition(tmp_path, mutate).run()
    assert 10 in res.failing
    assert res.code == 2
    details = [f["detail"] for f in res.failures if f["check"] == 10]
    assert any("ruling" in d for d in details), details


def test_t13c_pair_json_rewritten_after_blocks(tmp_path):
    def mutate(ctx):
        pair = json.loads(ctx.pair_path.read_text(encoding="utf-8"))
        pair["created_utc"] = _iso(-5)
        _write_pair_file(ctx.pair_path, pair)

    res = make_acquisition(tmp_path, mutate).run()
    assert 7 in res.failing
    assert res.code == 2
    details = [f["detail"] for f in res.failures if f["check"] == 7]
    assert any("pair.sha256" in d for d in details), details


# ---------------------------------------------------------------------------
# round 9: the ruling binding is MANDATORY and the frozen integrity controls
# include the archiver script and the repository .gitignore
# ---------------------------------------------------------------------------
ARCHIVER_REL = "tools/host/mode_convergence/archive_paired_scopeB_rev3.py"


def _details(res, check=None):
    return [f["detail"] for f in res.failures
            if check is None or f["check"] == check]


def test_anchor_with_null_ruling_is_refused_by_analyser(tmp_path):
    """TE ruling round 9: an anchor without the bound ruling is not usable."""
    def mutate(ctx):
        pair = json.loads(ctx.pair_path.read_text(encoding="utf-8"))
        pair["governing_docs"]["ruling"] = None
        ctx.rewrite_pair(pair)

    res = make_acquisition(tmp_path, mutate).run()
    assert res.code == 2
    assert 7 in res.failing
    assert {9, 10, 11} <= res.failing
    joined = " ".join(_details(res))
    assert "ruling" in joined, joined
    assert "MANDATORY" in joined, joined
    seven = _details(res, 7)
    assert any("pair anchor" in d and "ruling" in d for d in seven), seven
    assert any("MANDATORY" in d for d in seven), seven
    for check in (9, 10, 11):
        texts = _details(res, check)
        assert any("unusable" in d for d in texts), (check, texts)
        assert any("ruling" in d for d in texts), (check, texts)


def test_anchor_without_gitignore_in_file_hashes_is_refused(tmp_path):
    """The repository .gitignore is inside the frozen integrity controls."""
    def mutate(ctx):
        pair = json.loads(ctx.pair_path.read_text(encoding="utf-8"))
        pair["file_hashes"].pop(".gitignore")
        pair["n_files"] = len(pair["file_hashes"])
        ctx.rewrite_pair(pair)

    res = make_acquisition(tmp_path, mutate).run()
    assert res.code == 2
    assert 7 in res.failing
    assert {9, 10, 11} <= res.failing
    seven = _details(res, 7)
    assert any("pair anchor" in d and ".gitignore" in d for d in seven), seven
    assert any("unusable" in d for d in _details(res)), _details(res)


def test_anchor_without_archiver_in_file_hashes_is_refused(tmp_path):
    """The archiver script is inside the frozen integrity controls."""
    def mutate(ctx):
        pair = json.loads(ctx.pair_path.read_text(encoding="utf-8"))
        pair["file_hashes"].pop(ARCHIVER_REL)
        pair["n_files"] = len(pair["file_hashes"])
        ctx.rewrite_pair(pair)

    res = make_acquisition(tmp_path, mutate).run()
    assert res.code == 2
    assert 7 in res.failing
    assert {9, 10, 11} <= res.failing
    seven = _details(res, 7)
    assert any("pair anchor" in d and "archiver" in d for d in seven), seven
    assert any("unusable" in d for d in _details(res)), _details(res)


def test_meta_with_null_ruling_is_refused(tmp_path):
    """A block meta that drops the ruling binding fails check 11."""
    def mutate(ctx):
        meta = ctx.load_meta("s2")
        meta["ruling"] = None
        ctx.save_meta("s2", meta)

    res = make_acquisition(tmp_path, mutate).run()
    assert res.code == 2
    assert 11 in res.failing
    eleven = _details(res, 11)
    assert any("ruling" in d and "MANDATORY" in d for d in eleven), eleven
    assert any("block s2" in d and "ruling" in d for d in eleven), eleven
