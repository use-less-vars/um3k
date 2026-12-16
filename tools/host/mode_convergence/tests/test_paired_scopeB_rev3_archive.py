#!/usr/bin/env python3
"""Tests for the REVISION-3 Scope-B paired EVIDENCE ARCHIVER
(``archive_paired_scopeB_rev3.py``).

No solves, no git, no network, no subprocess: every fixture is a synthetic
rev3 pair directory written under ``tmp_path`` (pair anchor + two completed
block metas + 30 case files per block + two attempt files per block) and the
archiver is driven through its own ``main([...])`` entry point.

Path counts the fixtures are built around:
    1 pair.json + 2 meta.json + 60 case files + 4 attempt files = 67 files,
    n_attempts == 2 per block (attempts are only recorded for key K01, which
    carries one failed attempt and its retry).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

MC_DIR = Path(__file__).resolve().parents[1]
if str(MC_DIR) not in sys.path:
    sys.path.insert(0, str(MC_DIR))

import archive_paired_scopeB_rev3 as AR  # noqa: E402  (path insert above)

KEYS = ["K%02d" % i for i in range(1, 31)]
FROZEN = "a" * 40


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _dump(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")


def _docs(ruling=True):
    """The governing-docs block in the real shape: {path, sha256} records."""
    return {
        "prereg": {"path": "docs/design/prereg.md", "sha256": "1" * 64},
        "manifest": {"path": "docs/design/prereg.configs.csv",
                     "sha256": "2" * 64, "rows": len(KEYS)},
        "ruling": ({"path": "docs/design/ruling.md", "sha256": "3" * 64}
                   if ruling else None),
    }


def build_pair(tmp_path, completed=True, drop_case=None, ruling=True):
    """Write a valid completed rev3 pair; return (pair_dir, out_dir)."""
    pair_dir = tmp_path / "pair"
    pair_dir.mkdir()
    pair_path = pair_dir / "pair.json"
    _dump(pair_path, {
        "schema": AR.PAIR_SCHEMA, "tag": AR.TAG, "policy": AR.POLICY,
        "created_utc": "2026-12-17T00:00:00Z",
        "frozen_source_revision": FROZEN,
        "governing_docs": _docs(ruling),
        "source_hashes": {"solver": {"sha256": "4" * 64}},
        "file_hashes": {}, "n_files": 0})
    pair_sha = _sha(pair_path)

    for block in AR.BLOCKS:
        bdir = pair_dir / block
        records = {}
        for idx, key in enumerate(KEYS):
            cpath = bdir / "cases" / ("%s.json" % key)
            _dump(cpath, {"key": key, "block": block, "attempt": 1,
                          "status": "ok",
                          "result": {"beta": 1.0 + idx / 1000.0}})
            records[key] = {"file": str(cpath), "sha256": _sha(cpath),
                            "status": "ok", "attempt": 1}
        # K01 carries one failed attempt and its successful retry
        a1 = bdir / "attempts" / "K01.attempt1.json"
        a2 = bdir / "attempts" / "K01.attempt2.json"
        _dump(a1, {"key": "K01", "block": block, "attempt": 1,
                   "status": "error", "error": "RuntimeError: boom"})
        _dump(a2, {"key": "K01", "block": block, "attempt": 2, "status": "ok",
                   "result": {"beta": 1.0}})
        c01 = bdir / "cases" / "K01.json"
        _dump(c01, {"key": "K01", "block": block, "attempt": 2, "status": "ok",
                    "result": {"beta": 1.0}})
        records["K01"] = {"file": str(c01), "sha256": _sha(c01),
                          "status": "ok", "attempt": 2}
        attempts = {"K01": [
            {"attempt": 1, "incarnation": 1, "status": "error",
             "file": str(a1), "sha256": _sha(a1),
             "timestamp": "2026-12-17T00:00:01Z"},
            {"attempt": 2, "incarnation": 1, "status": "ok",
             "file": str(a2), "sha256": _sha(a2),
             "timestamp": "2026-12-17T00:00:02Z"}]}
        docs = _docs(ruling)
        _dump(bdir / "meta.json", {
            "schema": AR.META_SCHEMA, "tag": AR.TAG, "block": block,
            "out_dir": str(bdir), "keys": list(KEYS),
            "manifest": docs["manifest"], "prereg": docs["prereg"],
            "ruling": docs["ruling"],
            "pair": {"path": str(pair_path), "sha256": pair_sha},
            "policy": AR.POLICY, "frozen_source_revision": FROZEN,
            "source_hashes": {}, "file_hashes": {}, "env": {}, "max_gb": 8.0,
            "started": "2026-12-17T00:00:00Z",
            "ended": "2026-12-17T01:00:00Z",
            "completed": bool(completed),
            "completed_at": "2026-12-17T01:00:00Z",
            "incarnations": [], "attempts": attempts, "records": records,
            "failures": []})

    if drop_case is not None:
        block, key = drop_case
        (pair_dir / block / "cases" / ("%s.json" % key)).unlink()
    return pair_dir, tmp_path / "arch"


def _write(pair_dir, out_dir, capsys):
    rc = AR.main(["--pair-dir", str(pair_dir), "--out", str(out_dir),
                  "--write"])
    return rc, capsys.readouterr()


def _verify(out_dir, capsys):
    rc = AR.main(["--out", str(out_dir)])
    return rc, capsys.readouterr()


def _archived(tmp_path, capsys, **kwargs):
    pair_dir, out_dir = build_pair(tmp_path, **kwargs)
    rc, (out, err) = _write(pair_dir, out_dir, capsys)
    assert rc == 0, err
    assert (out_dir / "manifest.json").is_file()
    return pair_dir, out_dir


def test_valid_pair_archives_and_verifies(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    assert (out_dir / "pair.json").is_file()
    assert (out_dir / "s1" / "meta.json").is_file()
    assert (out_dir / "s2" / "cases" / "K30.json").is_file()
    rc, (out, err) = _verify(out_dir, capsys)
    assert rc == 0, err
    assert "OK verify" in out
    assert "REFUSED" not in err


def test_second_write_is_refused_and_manifest_unchanged(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    before = (out_dir / "manifest.json").read_bytes()
    rc, (out, err) = _write(pair_dir, out_dir, capsys)
    assert rc == 1
    assert "REFUSED" in err and "write-once" in err
    assert (out_dir / "manifest.json").read_bytes() == before


def test_archive_refused_when_block_not_completed(tmp_path, capsys):
    pair_dir, out_dir = build_pair(tmp_path, completed=False)
    rc, (out, err) = _write(pair_dir, out_dir, capsys)
    assert rc == 1
    assert "REFUSED" in err and "completed" in err
    assert not out_dir.exists()


def test_archive_refused_when_a_case_file_is_missing(tmp_path, capsys):
    pair_dir, out_dir = build_pair(tmp_path, drop_case=("s2", "K07"))
    rc, (out, err) = _write(pair_dir, out_dir, capsys)
    assert rc == 1
    assert "REFUSED" in err and "K07" in err and "missing" in err
    assert not out_dir.exists()


def test_archive_refused_when_ruling_is_null(tmp_path, capsys):
    pair_dir, out_dir = build_pair(tmp_path, ruling=False)
    rc, (out, err) = _write(pair_dir, out_dir, capsys)
    assert rc == 1
    assert "REFUSED" in err and "ruling" in err
    assert not out_dir.exists()


def test_verify_fails_when_an_archived_case_file_is_altered(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    target = out_dir / "s1" / "cases" / "K05.json"
    target.write_bytes(target.read_bytes() + b"\n")
    rc, (out, err) = _verify(out_dir, capsys)
    assert rc == 1
    assert "REFUSED" in err and "verification failed" in err
    assert "s1/cases/K05.json" in out
    assert "sha256" in out


def test_verify_fails_when_an_archived_file_is_deleted(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    (out_dir / "s2" / "cases" / "K11.json").unlink()
    rc, (out, err) = _verify(out_dir, capsys)
    assert rc == 1
    assert "archived file is missing: s2/cases/K11.json" in out


def test_verify_fails_when_an_extra_file_is_added(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    (out_dir / "s1" / "cases" / "EXTRA.json").write_text("{}\n")
    rc, (out, err) = _verify(out_dir, capsys)
    assert rc == 1
    assert "unlisted file in the archive: s1/cases/EXTRA.json" in out


def test_verify_fails_when_the_manifest_is_missing(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    (out_dir / "manifest.json").unlink()
    rc, (out, err) = _verify(out_dir, capsys)
    assert rc == 1
    assert "REFUSED" in err and "no manifest to verify" in err


def test_verify_fails_when_the_anchored_pair_sha_is_altered(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    meta_path = out_dir / "s2" / "meta.json"
    meta = json.loads(meta_path.read_text())
    meta["pair"]["sha256"] = "0" * 64
    meta_path.write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    rc, (out, err) = _verify(out_dir, capsys)
    assert rc == 1
    assert "archived s2/meta.json pair.sha256" in out
    assert "s2/meta.json: manifest records meta sha256" in out


def test_manifest_records_the_expected_file_set(tmp_path, capsys):
    pair_dir, out_dir = _archived(tmp_path, capsys)
    manifest = json.loads((out_dir / "manifest.json").read_text())
    assert manifest["schema"] == AR.MANIFEST_SCHEMA
    assert manifest["tag"] == AR.TAG and manifest["policy"] == AR.POLICY
    assert manifest["n_files"] == 67 == len(manifest["files"])
    assert manifest["pair_sha256"] == _sha(out_dir / "pair.json")
    for block in ("s1", "s2"):
        info = manifest["blocks"][block]
        assert info["n_cases"] == 30
        assert info["n_attempts"] == 2
        assert info["completed"] is True
        assert info["meta_sha256"] == _sha(out_dir / block / "meta.json")
    paths = [entry["path"] for entry in manifest["files"]]
    assert paths == sorted(paths)
    assert len(set(paths)) == 67
    assert paths[:3] == ["pair.json", "s1/attempts/K01.attempt1.json",
                         "s1/attempts/K01.attempt2.json"]
    assert paths[-1] == "s2/meta.json"
    digest = hashlib.sha256()
    for entry in sorted(manifest["files"], key=lambda e: e["path"]):
        digest.update(("%s  %s\n" % (entry["sha256"], entry["path"]))
                      .encode("utf-8"))
    assert manifest["all_sha256"] == digest.hexdigest()
    on_disk = sorted(
        str(p.relative_to(out_dir)).replace("\\", "/")
        for p in out_dir.rglob("*") if p.is_file())
    assert on_disk == sorted(paths + ["manifest.json"])
