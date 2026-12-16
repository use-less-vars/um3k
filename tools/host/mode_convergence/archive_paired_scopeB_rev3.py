#!/usr/bin/env python3
"""Archive the paired Scope B rev3 raw evidence as a hashed, self-checking set.

The archiver copies the write-once ``pair.json`` anchor, both block
``meta.json`` files, every referenced case file and every referenced attempt
file of the rev3 pair directory into ``docs/design/paired_scopeB_rev3_evidence``
and writes a ``manifest.json`` beside them.  The manifest records the sha256 and
byte size of every archived file plus one aggregate ``all_sha256`` computed in
``sha256sum`` listing style.

Two modes, both fail closed (a refusal prints ``REFUSED: ...`` and exits 1):

  ``--write``  archive an untouched pair directory, then verify what was
               written.  The destination is WRITE-ONCE: an existing non-empty
               archive is never overwritten.
  (default)    verify an existing archive against its manifest: every listed
               file must be present and match, no unlisted file may exist, the
               archived anchor must match the sha256 recorded in both block
               metas, both archived metas must be COMPLETED runs, and every
               case/attempt sha256 those metas record must equal the archived
               file's sha256.

Verify mode never reads the pair directory: the manifest and the archived bytes
are the whole authority, so the archive can be re-verified after the pair
directory has been deleted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))

TAG = "pairedB_rev3"
META_SCHEMA = "pairedB_rev3_meta_v1"
PAIR_SCHEMA = "pairedB_rev3_pair_v1"
POLICY = "B"
BLOCKS = ("s1", "s2")
N_KEYS = 30
USABLE_STATUSES = ("ok", "skipped_budget")

MANIFEST_NAME = "manifest.json"
MANIFEST_SCHEMA = "pairedB_rev3_evidence_manifest_v1"

PAIR_DIR_REL = os.path.join("tools", "host", "mode_convergence", "out",
                            "paired", TAG)
OUT_DIR_REL = os.path.join("docs", "design", "paired_scopeB_rev3_evidence")
DEFAULT_PAIR_DIR = os.path.join(REPO_ROOT, PAIR_DIR_REL)
DEFAULT_OUT_DIR = os.path.join(REPO_ROOT, OUT_DIR_REL)

GOVERNING_DOC_FIELDS = ("manifest", "prereg", "ruling")


def doc_recorded(value):
    """A governing doc is recorded as {path, sha256} (or a bare non-empty str)."""
    if isinstance(value, dict):
        return bool(value.get("path"))
    return isinstance(value, str) and bool(value.strip())


class Fatal(Exception):
    """A refusal: the archive is not written / the archive is not admissible."""


# ---------------------------------------------------------------------------
# small hashing / io helpers (same shapes as the rev3 driver)
# ---------------------------------------------------------------------------

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return None


def write_json_atomic(path, payload):
    """indent=1, sort_keys=True: the pairing runner's serialisation."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp.%d" % (path, os.getpid())
    with open(tmp, "w") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def rel_to_repo(path):
    try:
        rel = os.path.relpath(os.path.abspath(path), REPO_ROOT)
    except ValueError:
        return os.path.abspath(path)
    return rel.replace(os.sep, "/")


def all_sha256(files):
    """Aggregate over the manifest file list, ``sha256sum`` listing style."""
    h = hashlib.sha256()
    for entry in sorted(files, key=lambda e: e["path"]):
        h.update(("%s  %s\n" % (entry["sha256"], entry["path"])).encode("utf-8"))
    return h.hexdigest()


def _resolve_recorded_file(entry_file, expected_abs, what):
    """A recorded path must point at the canonical place inside the pair."""
    if not isinstance(entry_file, str) or not entry_file:
        raise Fatal("%s: no file recorded in meta" % what)
    got = os.path.abspath(os.path.join(REPO_ROOT, entry_file))
    if got != os.path.abspath(expected_abs):
        raise Fatal("%s: meta records file %r, which is not %s"
                    % (what, entry_file, rel_to_repo(expected_abs)))
    return got


def _hashed(path, recorded_sha, what):
    if not os.path.isfile(path):
        raise Fatal("%s: file is missing on disk: %s" % (what, rel_to_repo(path)))
    got = sha256_file(path)
    if recorded_sha is not None and got != recorded_sha:
        raise Fatal("%s: file sha256=%s, meta records %r"
                    % (what, got, recorded_sha))
    return got


# ---------------------------------------------------------------------------
# collect: read the pair directory, fail closed on anything incomplete
# ---------------------------------------------------------------------------

def _collect_block(block, block_dir, pair_sha, files):
    """Append one block's files to `files`; return (block_info, docs)."""
    meta_path = os.path.join(block_dir, "meta.json")
    if not os.path.isfile(meta_path):
        raise Fatal("block %s: meta.json is missing: %s"
                    % (block, rel_to_repo(meta_path)))
    meta = load_json(meta_path)
    if not isinstance(meta, dict):
        raise Fatal("block %s: meta.json is not a JSON object" % block)
    if meta.get("schema") != META_SCHEMA:
        raise Fatal("block %s: meta schema=%r, expected %r"
                    % (block, meta.get("schema"), META_SCHEMA))
    if meta.get("tag") != TAG:
        raise Fatal("block %s: meta tag=%r, expected %r"
                    % (block, meta.get("tag"), TAG))
    if meta.get("block") != block:
        raise Fatal("block %s: meta records block=%r"
                    % (block, meta.get("block")))
    if meta.get("policy") != POLICY:
        raise Fatal("block %s: meta policy=%r, expected %r"
                    % (block, meta.get("policy"), POLICY))
    if meta.get("completed") is not True:
        raise Fatal("block %s: meta completed is %r (an incomplete block is "
                    "not archivable)" % (block, meta.get("completed")))

    docs = {name: meta.get(name) for name in GOVERNING_DOC_FIELDS}
    missing = [name for name in GOVERNING_DOC_FIELDS
               if not doc_recorded(docs[name])]
    if missing:
        raise Fatal("block %s: governing document(s) missing from meta: %s"
                    % (block, ", ".join(missing)))

    recorded_pair_sha = (meta.get("pair") or {}).get("sha256")
    if recorded_pair_sha != pair_sha:
        raise Fatal("block %s: meta pair.sha256=%r but the anchor file is "
                    "sha256=%s" % (block, recorded_pair_sha, pair_sha))

    keys = meta.get("keys")
    if not isinstance(keys, list) or len(keys) != N_KEYS:
        raise Fatal("block %s: meta keys holds %s entries, expected %d"
                    % (block, len(keys) if isinstance(keys, list) else "no",
                       N_KEYS))
    records = meta.get("records") or {}
    attempts = meta.get("attempts") or {}

    meta_sha = sha256_file(meta_path)
    files.append({"path": "%s/meta.json" % block, "src": meta_path,
                  "sha256": meta_sha})

    n_ok = n_gated = n_attempts = 0
    referenced = set()
    for key in keys:
        rec = records.get(key)
        if not isinstance(rec, dict):
            raise Fatal("block %s key %s: no case record in meta"
                        % (block, key))
        if rec.get("status") not in USABLE_STATUSES:
            raise Fatal("block %s key %s: record status=%r, a usable record "
                        "(%s) is required to archive"
                        % (block, key, rec.get("status"),
                           "|".join(USABLE_STATUSES)))
        what = "block %s key %s case" % (block, key)
        src = _resolve_recorded_file(
            rec.get("file"),
            os.path.join(block_dir, "cases", "%s.json" % key), what)
        got = _hashed(src, rec.get("sha256"), what)
        files.append({"path": "%s/cases/%s.json" % (block, key),
                      "src": src, "sha256": got})
        referenced.add(os.path.abspath(src))
        if rec.get("status") == "ok":
            n_ok += 1
        else:
            n_gated += 1

        for entry in attempts.get(key) or []:
            n = entry.get("attempt") if isinstance(entry, dict) else None
            if not isinstance(n, int) or isinstance(n, bool) or n < 1:
                raise Fatal("block %s key %s: attempt entry has attempt=%r"
                            % (block, key, n))
            a_what = "block %s key %s attempt %d" % (block, key, n)
            a_src = _resolve_recorded_file(
                entry.get("file"),
                os.path.join(block_dir, "attempts",
                             "%s.attempt%d.json" % (key, n)), a_what)
            a_got = _hashed(a_src, entry.get("sha256"), a_what)
            files.append({"path": "%s/attempts/%s.attempt%d.json"
                                  % (block, key, n),
                          "src": a_src, "sha256": a_got})
            referenced.add(os.path.abspath(a_src))
            n_attempts += 1

    # every case/attempt file on disk must be referenced by the meta: an
    # unreferenced record is evidence the meta does not account for.
    for sub, kind in (("cases", "case"), ("attempts", "attempt")):
        d = os.path.join(block_dir, sub)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            p = os.path.abspath(os.path.join(d, name))
            if p in referenced or not name.endswith(".json"):
                continue
            raise Fatal("block %s: %s file on disk is not referenced by meta: "
                        "%s" % (block, kind, rel_to_repo(p)))

    info = {"completed": True, "n_cases": len(keys),
            "n_attempts": n_attempts, "keys_ok": n_ok, "keys_gated": n_gated,
            "meta_sha256": meta_sha}
    return info, docs


def collect(pair_dir):
    """Read the pair directory once; fail closed on anything incomplete."""
    pair_dir = os.path.abspath(pair_dir)
    pair_path = os.path.join(pair_dir, "pair.json")
    if not os.path.isfile(pair_path):
        raise Fatal("pair anchor is missing: %s" % rel_to_repo(pair_path))
    pair = load_json(pair_path)
    if not isinstance(pair, dict):
        raise Fatal("pair anchor is not a JSON object: %s"
                    % rel_to_repo(pair_path))
    if pair.get("schema") != PAIR_SCHEMA:
        raise Fatal("pair anchor schema=%r, expected %r"
                    % (pair.get("schema"), PAIR_SCHEMA))
    if pair.get("tag") != TAG:
        raise Fatal("pair anchor tag=%r, expected %r"
                    % (pair.get("tag"), TAG))
    if pair.get("policy") != POLICY:
        raise Fatal("pair anchor policy=%r, expected %r"
                    % (pair.get("policy"), POLICY))
    frozen = pair.get("frozen_source_revision")
    if not (isinstance(frozen, str) and len(frozen) == 40
            and all(c in "0123456789abcdef" for c in frozen)):
        raise Fatal("pair anchor frozen_source_revision is not a 40-char hex "
                    "revision: %r" % (frozen,))
    docs_block = pair.get("governing_docs")
    if not isinstance(docs_block, dict) or not doc_recorded(
            docs_block.get("ruling")):
        raise Fatal("pair anchor governing_docs.ruling is null: the anchor "
                    "carries no ruling, so the evidence is not admissible")

    pair_sha = sha256_file(pair_path)
    files = [{"path": "pair.json", "src": pair_path, "sha256": pair_sha}]
    blocks = {}
    docs = None
    for block in BLOCKS:
        info, bdocs = _collect_block(block, os.path.join(pair_dir, block),
                                     pair_sha, files)
        if docs is None:
            docs = bdocs
        elif bdocs != docs:
            raise Fatal("block %s: governing docs differ from block %s"
                        % (block, BLOCKS[0]))
        blocks[block] = info
    return {"files": files, "blocks": blocks, "docs": docs, "pair_sha": pair_sha,
            "frozen_source_revision": frozen}


# ---------------------------------------------------------------------------
# verify: the manifest and the archived bytes are the whole authority
# ---------------------------------------------------------------------------

def _hashes_wellformed(path):
    return (isinstance(path, str) and bool(path) and not path.startswith("/")
            and "\\" not in path and ".." not in path.split("/"))


def verify(out_dir):
    """Return the list of problems; an empty list means the archive is sound."""
    problems = []
    out_dir = os.path.abspath(out_dir)

    def bad(msg):
        problems.append(msg)

    manifest_path = os.path.join(out_dir, MANIFEST_NAME)
    if not os.path.isfile(manifest_path):
        return ["manifest is missing: %s" % rel_to_repo(manifest_path)]
    manifest = load_json(manifest_path)
    if not isinstance(manifest, dict):
        return ["manifest is not a JSON object: %s"
                % rel_to_repo(manifest_path)]
    if manifest.get("schema") != MANIFEST_SCHEMA:
        bad("manifest schema=%r, expected %r"
            % (manifest.get("schema"), MANIFEST_SCHEMA))
    if manifest.get("tag") != TAG:
        bad("manifest tag=%r, expected %r" % (manifest.get("tag"), TAG))
    if manifest.get("policy") != POLICY:
        bad("manifest policy=%r, expected %r"
            % (manifest.get("policy"), POLICY))

    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        return problems + ["manifest carries no file list"]
    if manifest.get("n_files") != len(entries):
        bad("manifest n_files=%r but the file list holds %d entries"
            % (manifest.get("n_files"), len(entries)))
    paths = [e.get("path") for e in entries if isinstance(e, dict)]
    if len(paths) != len(entries):
        bad("manifest file list holds a non-object entry")
    if paths != sorted(paths):
        bad("manifest file list is not sorted by path")
    if len(set(paths)) != len(paths):
        bad("manifest file list repeats a path")

    listed = set()
    for entry in entries:
        p = entry.get("path")
        if not _hashes_wellformed(p):
            bad("manifest holds an inadmissible path: %r" % (p,))
            continue
        listed.add(p)
        dest = os.path.join(out_dir, *p.split("/"))
        if not os.path.isfile(dest):
            bad("archived file is missing: %s" % p)
            continue
        got = sha256_file(dest)
        if got != entry.get("sha256"):
            bad("archived file sha256=%s, manifest records %r: %s"
                % (got, entry.get("sha256"), p))
        size = os.path.getsize(dest)
        if entry.get("bytes") is not None and size != entry.get("bytes"):
            bad("archived file is %d bytes, manifest records %r: %s"
                % (size, entry.get("bytes"), p))

    present = set()
    for root, dirs, names in os.walk(out_dir):
        dirs.sort()
        for name in sorted(names):
            rel = os.path.relpath(os.path.join(root, name), out_dir)
            present.add(rel.replace(os.sep, "/"))
    present.discard(MANIFEST_NAME)
    for extra in sorted(present - listed):
        bad("unlisted file in the archive: %s" % extra)

    good_entries = [e for e in entries if isinstance(e, dict)
                    and isinstance(e.get("sha256"), str)]
    if len(good_entries) != len(entries):
        bad("manifest file list holds an entry without a sha256")
    elif manifest.get("all_sha256") != all_sha256(good_entries):
        bad("manifest all_sha256=%r does not recompute (%s)"
            % (manifest.get("all_sha256"), all_sha256(good_entries)))

    pair_path = os.path.join(out_dir, "pair.json")
    if not os.path.isfile(pair_path):
        bad("archived pair anchor is missing: pair.json")
        return problems
    pair_sha = sha256_file(pair_path)
    if manifest.get("pair_sha256") != pair_sha:
        bad("manifest pair_sha256=%r but the archived pair.json is sha256=%s"
            % (manifest.get("pair_sha256"), pair_sha))
    pair = load_json(pair_path)
    if not isinstance(pair, dict) or pair.get("schema") != PAIR_SCHEMA:
        bad("archived pair.json is not a %s object" % PAIR_SCHEMA)

    blocks = manifest.get("blocks") or {}
    for block in BLOCKS:
        meta_path = os.path.join(out_dir, block, "meta.json")
        rel_meta = "%s/meta.json" % block
        if rel_meta not in listed:
            bad("archived block %s meta.json is not in the manifest" % block)
        if not os.path.isfile(meta_path):
            bad("archived block %s meta.json is missing" % block)
            continue
        meta_sha = sha256_file(meta_path)
        recorded_meta_sha = (blocks.get(block) or {}).get("meta_sha256")
        if recorded_meta_sha != meta_sha:
            bad("%s: manifest records meta sha256=%r, archived file is %s"
                % (rel_meta, recorded_meta_sha, meta_sha))
        meta = load_json(meta_path)
        if not isinstance(meta, dict):
            bad("archived %s is not a JSON object" % rel_meta)
            continue
        if meta.get("schema") != META_SCHEMA or meta.get("block") != block:
            bad("archived %s carries schema=%r block=%r"
                % (rel_meta, meta.get("schema"), meta.get("block")))
        if meta.get("completed") is not True:
            bad("archived %s completed is %r"
                % (rel_meta, meta.get("completed")))
        rec_pair_sha = (meta.get("pair") or {}).get("sha256")
        if rec_pair_sha != pair_sha:
            bad("archived %s pair.sha256=%r but the archived anchor is "
                "sha256=%s" % (rel_meta, rec_pair_sha, pair_sha))
        keys = meta.get("keys")
        if not isinstance(keys, list) or len(keys) != N_KEYS:
            bad("archived %s keys holds %s entries, expected %d"
                % (rel_meta, len(keys) if isinstance(keys, list) else "no",
                   N_KEYS))
            continue
        records = meta.get("records") or {}
        case_rels = ["%s/cases/%s.json" % (block, k) for k in keys]
        for rel_case in case_rels:
            if rel_case not in listed:
                bad("archived %s is not in the manifest: %s"
                    % (block, rel_case.split("/")[-1], rel_case))
        for key in keys:
            rec = records.get(key)
            rel_case = "%s/cases/%s.json" % (block, key)
            dest = os.path.join(out_dir, block, "cases", "%s.json" % key)
            if not isinstance(rec, dict) or not os.path.isfile(dest):
                continue
            if rec.get("sha256") != sha256_file(dest):
                bad("archived %s: meta record sha256=%r, archived case "
                    "sha256=%s" % (rel_case, rec.get("sha256"),
                                   sha256_file(dest)))

        info = blocks.get(block) or {}
        attempts = meta.get("attempts") or {}
        n_attempts = 0
        for key in keys:
            for entry in attempts.get(key) or []:
                n = entry.get("attempt") if isinstance(entry, dict) else None
                if not isinstance(n, int) or isinstance(n, bool) or n < 1:
                    bad("archived %s: attempt entry has attempt=%r"
                        % (rel_meta, n))
                    continue
                rel_att = "%s/attempts/%s.attempt%d.json" % (block, key, n)
                dest = os.path.join(out_dir, block, "attempts",
                                    "%s.attempt%d.json" % (key, n))
                n_attempts += 1
                if rel_att not in listed:
                    bad("archived attempt is not in the manifest: %s" % rel_att)
                    continue
                if not os.path.isfile(dest):
                    continue
                if entry.get("sha256") != sha256_file(dest):
                    bad("archived %s: meta attempt sha256=%r, archived file "
                        "sha256=%s" % (rel_att, entry.get("sha256"),
                                       sha256_file(dest)))
        if info.get("n_attempts") != n_attempts:
            bad("manifest blocks[%s].n_attempts=%r, archived meta references "
                "%d attempts" % (block, info.get("n_attempts"), n_attempts))

        info = blocks.get(block) or {}
        if info.get("n_cases") != len(keys):
            bad("manifest blocks[%s].n_cases=%r, archived meta holds %d keys"
                % (block, info.get("n_cases"), len(keys)))
        if info.get("completed") is not True:
            bad("manifest blocks[%s].completed=%r" % (block,
                                                      info.get("completed")))
    return problems


# ---------------------------------------------------------------------------
# archive: write-once, staged into a sibling directory
# ---------------------------------------------------------------------------

def archive(pair_dir, out_dir):
    """Archive the pair into `out_dir`; return the manifest that was written."""
    pair_dir = os.path.abspath(pair_dir)
    out_dir = os.path.abspath(out_dir)
    if os.path.exists(out_dir):
        if not os.path.isdir(out_dir):
            raise Fatal("archive destination exists and is not a directory: %s"
                        % rel_to_repo(out_dir))
        if os.listdir(out_dir):
            raise Fatal("archive destination is not empty: the archive is "
                        "write-once, %s holds %s"
                        % (rel_to_repo(out_dir),
                           ", ".join(sorted(os.listdir(out_dir))[:4])))

    collected = collect(pair_dir)
    entries = []
    staging = "%s.tmp.%d" % (out_dir, os.getpid())
    if os.path.exists(staging):
        shutil.rmtree(staging)
    os.makedirs(os.path.dirname(out_dir) or ".", exist_ok=True)
    os.makedirs(staging)
    try:
        for item in collected["files"]:
            dest = os.path.join(staging, *item["path"].split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(item["src"], dest)
            got = sha256_file(dest)
            if got != item["sha256"]:
                raise Fatal("copy of %s did not round-trip: sha256=%s, "
                            "source=%s" % (item["path"], got, item["sha256"]))
            entries.append({"path": item["path"], "sha256": got,
                            "bytes": os.path.getsize(dest)})
        entries.sort(key=lambda e: e["path"])
        manifest = {
            "schema": MANIFEST_SCHEMA,
            "tag": TAG,
            "policy": POLICY,
            "created_utc": now_iso(),
            "source_pair_dir": rel_to_repo(pair_dir),
            "pair_sha256": sha256_file(os.path.join(staging, "pair.json")),
            "frozen_source_revision": collected["frozen_source_revision"],
            "governing_docs": collected["docs"],
            "blocks": collected["blocks"],
            "n_files": len(entries),
            "files": entries,
            "all_sha256": all_sha256(entries),
        }
        write_json_atomic(os.path.join(staging, MANIFEST_NAME), manifest)
        if os.path.isdir(out_dir):
            os.rmdir(out_dir)          # empty, checked above
        os.replace(staging, out_dir)   # one rename: no half-archive is visible
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return manifest


# ---------------------------------------------------------------------------
# cli
# ---------------------------------------------------------------------------

def _summary(out_dir, manifest, mode, problems):
    blocks = manifest.get("blocks") or {}
    return {
        "mode": mode,
        "out_dir": rel_to_repo(out_dir),
        "n_files": manifest.get("n_files"),
        "pair_sha256": manifest.get("pair_sha256"),
        "all_sha256": manifest.get("all_sha256"),
        "blocks": {b: {"n_cases": (blocks.get(b) or {}).get("n_cases"),
                       "n_attempts": (blocks.get(b) or {}).get("n_attempts"),
                       "completed": (blocks.get(b) or {}).get("completed")}
                   for b in BLOCKS},
        "problems": problems,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Archive or verify the paired Scope B rev3 raw evidence "
                    "(write-once; verify is the default mode).")
    ap.add_argument("--pair-dir", default=DEFAULT_PAIR_DIR,
                    help="pair directory holding pair.json and s1/ s2/ "
                         "(default: %(default)s)")
    ap.add_argument("--out", default=DEFAULT_OUT_DIR,
                    help="evidence archive directory (default: %(default)s)")
    ap.add_argument("--write", action="store_true",
                    help="archive an untouched pair directory into --out, "
                         "then verify what was written")
    args = ap.parse_args(argv)
    try:
        if args.write:
            manifest = archive(args.pair_dir, args.out)
            manifest = load_json(os.path.join(os.path.abspath(args.out),
                                              MANIFEST_NAME)) or manifest
            problems = verify(args.out)
            mode = "write"
        else:
            manifest = load_json(os.path.join(os.path.abspath(args.out),
                                              MANIFEST_NAME))
            if not isinstance(manifest, dict):
                raise Fatal("no manifest to verify at %s"
                            % rel_to_repo(os.path.join(args.out,
                                                       MANIFEST_NAME)))
            problems = verify(args.out)
            mode = "verify"
    except Fatal as exc:
        sys.stderr.write("REFUSED: %s\n" % exc)
        return 1

    summary = _summary(args.out, manifest, mode, problems)
    print(json.dumps(summary, indent=1, sort_keys=True))
    for problem in problems:
        print("PROBLEM: %s" % problem)
    if problems:
        sys.stderr.write("REFUSED: archive verification failed with %d "
                         "problem(s)\n" % len(problems))
        return 1
    print("OK %s: %s verified, n_files=%d, blocks %s, pair_sha256=%s, "
          "all_sha256=%s"
          % (mode, rel_to_repo(args.out), manifest["n_files"],
             " ".join("%s=%d cases/%d attempts"
                      % (b, summary["blocks"][b]["n_cases"],
                         summary["blocks"][b]["n_attempts"]) for b in BLOCKS),
             manifest["pair_sha256"], manifest["all_sha256"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
