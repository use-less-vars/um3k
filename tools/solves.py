#!/usr/bin/env python3
"""solves -- inspect and verify the solve manifests under ``solves/``.

Two kinds of record live there and they are never conflated:

* ``solves/<solve_id>/MANIFEST.json`` -- written by the recorder at run time
  (``trust: "recorded"``; manifests recorded before the tag existed carry none).
* ``solves/legacy/<solve_id>.json`` -- reconstructed by retro mode from a log
  that already existed (``trust: "reconstructed"``, spec §5), plus its
  ``INDEX.md``.

Usage::

    python3 tools/solves.py list
    python3 tools/solves.py show <solve_id>
    python3 tools/solves.py verify [<solve_id> | --all | --recorded | --legacy]
    python3 tools/solves.py retro

``verify`` prints one line per finding as ``<severity> <solve_id>: <CODE>:
<message>`` and then ``N manifest(s), E error(s), W warning(s)``. It exits ``1``
only when there is at least one error: a warning (``NO_GIT_STATE`` on a
reconstruction, ``RECONSTRUCTED``) never fails a run by itself.

Exit codes: ``0`` fine, ``1`` verify found errors (or the requested solve is
absent).

The repository root is ``$SOLVEFS_ROOT`` when set, else the current working
directory. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow `python3 tools/solves.py` from any cwd: the repo root is this file's
# parent's parent.
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from solvefs import ManifestError, load_manifest, verify_manifest  # noqa: E402
from solvefs import recorder, retro  # noqa: E402


def _root(explicit: str | None) -> Path:
    return recorder.repo_root(explicit)


def _legacy_dir(root: Path) -> Path:
    return recorder.solves_dir(root) / retro.LEGACY_DIRNAME


def _entry(path: Path, solve_id: str, legacy: bool) -> dict:
    """One discovered record: its path, its trust, and its manifest or its error."""
    fallback = "reconstructed" if legacy else "recorded"
    try:
        manifest = load_manifest(path)
    except (ManifestError, ValueError, OSError) as exc:
        return {
            "path": path,
            "solve_id": solve_id,
            "legacy": legacy,
            "manifest": None,
            "trust": fallback,
            "error": str(exc),
        }
    return {
        "path": path,
        "solve_id": solve_id,
        "legacy": legacy,
        "manifest": manifest,
        "trust": manifest.get("trust", fallback),
        "error": None,
    }


def _discover(root: Path, *, recorded: bool = True, legacy: bool = True) -> list[dict]:
    """Every record under the root, from both locations, tagged with its trust."""
    entries: list[dict] = []
    directory = recorder.solves_dir(root)
    if recorded and directory.is_dir():
        for path in sorted(directory.glob(f"*/{recorder.MANIFEST_NAME}")):
            if path.is_file():
                entries.append(_entry(path, path.parent.name, False))
    legacy_dir = _legacy_dir(root)
    if legacy and legacy_dir.is_dir():
        for path in sorted(legacy_dir.glob("*.json")):
            if path.is_file():
                entries.append(_entry(path, path.stem, True))
    return entries


def _resolve(solve_id: str, root: Path) -> Path | None:
    """A solve_id resolves against the recorded set first, then the legacy set."""
    path = recorder.manifest_path(solve_id, root)
    if path.is_file():
        return path
    legacy = _legacy_dir(root) / f"{solve_id}.json"
    if legacy.is_file():
        return legacy
    return None


def _short(text: object, width: int = 60) -> str:
    flat = " ".join(str(text).split())
    return flat if len(flat) <= width else flat[: width - 3] + "..."


def _table(entries: list[dict]) -> None:
    print(
        f"{'solve_id':<40} {'family':<12} {'trust':<14} {'status':<9} {'wall_s':>8} "
        f"{'pass':<5} question"
    )
    for entry in entries:
        manifest = entry["manifest"]
        wall_s = manifest["wall_s"]
        wall = "-" if wall_s is None else f"{wall_s:g}"
        passed = manifest["verdict"]["passed"]
        verdict = "-" if passed is None else ("yes" if passed else "no")
        print(
            f"{manifest['solve_id']:<40} {manifest['intent']['family']:<12} "
            f"{entry['trust']:<14} {manifest['status']:<9} {wall:>8} {verdict:<5} "
            f"{_short(manifest['intent']['question'])}"
        )


def cmd_list(args: argparse.Namespace) -> int:
    root = _root(args.root)
    entries = _discover(root)
    for entry in entries:
        if entry["error"] is not None:
            print(f"# skipped {entry['solve_id']}: {entry['error']}", file=sys.stderr)

    rows = [entry for entry in entries if entry["manifest"] is not None]
    if not rows:
        print(f"no manifests under {recorder.solves_dir(root)}")
        return 0

    recorded = sorted(
        (entry for entry in rows if not entry["legacy"]), key=lambda e: e["solve_id"]
    )
    legacy = sorted(
        (entry for entry in rows if entry["legacy"]), key=lambda e: e["solve_id"]
    )

    if recorded:
        print("# recorded -- solves/<solve_id>/MANIFEST.json")
        _table(recorded)
    if legacy:
        if recorded:
            print()
        print(
            f"# legacy (reconstructed) -- {_legacy_dir(root)}; parsed from old logs, "
            "never recorded by the recorder"
        )
        _table(legacy)

    print(
        f"\n{len(recorded)} recorded manifest(s), {len(legacy)} legacy manifest(s) "
        f"in {recorder.solves_dir(root)}"
    )
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    root = _root(args.root)
    path = _resolve(args.solve_id, root)
    if path is None:
        print(
            f"no manifest for solve_id {args.solve_id!r} at "
            f"{recorder.manifest_path(args.solve_id, root)} or "
            f"{_legacy_dir(root) / (args.solve_id + '.json')}",
            file=sys.stderr,
        )
        return 1
    try:
        manifest = load_manifest(path)
    except (ManifestError, ValueError, OSError) as exc:
        print(f"MANIFEST_INVALID: {path}: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


def _finding(solve_id: str, text: str) -> str:
    """``<solve_id>: <CODE>: <message>`` -- the code is the leading token of text."""
    code, separator, message = text.partition(": ")
    if not separator:
        return f"{solve_id}: {code}"
    return f"{solve_id}: {code}: {message}"


def cmd_verify(args: argparse.Namespace) -> int:
    root = _root(args.root)

    if args.solve_id:
        path = _resolve(args.solve_id, root)
        if path is None:
            print(
                f"ERROR {args.solve_id}: MANIFEST_INVALID: no manifest at "
                f"{recorder.manifest_path(args.solve_id, root)} or "
                f"{_legacy_dir(root) / (args.solve_id + '.json')}"
            )
            print("\n0 manifest(s), 1 error(s), 0 warning(s)")
            return 1
        entries = [_entry(path, args.solve_id, path.parent == _legacy_dir(root))]
    else:
        # Default (and ``--all``) is both sets; the two flags each narrow it.
        entries = _discover(root, recorded=not args.legacy, legacy=not args.recorded)
        if not entries:
            print(f"no manifests under {recorder.solves_dir(root)}")
            return 0

    errors = 0
    warnings = 0
    for entry in entries:
        solve_id = entry["solve_id"]
        if entry["error"] is not None:
            print(f"ERROR {solve_id}: MANIFEST_INVALID: {entry['error']}")
            errors += 1
            continue
        report = verify_manifest(entry["path"])
        for problem in report["problems"]:
            print(f"ERROR {_finding(solve_id, problem)}")
            errors += 1
        for warning in report["warnings"]:
            print(f"WARNING {_finding(solve_id, warning)}")
            warnings += 1

    print(f"\n{len(entries)} manifest(s), {errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


def cmd_retro(args: argparse.Namespace) -> int:
    root = _root(args.root)
    try:
        records = retro.retro_all(root)
    except retro.RetroError as exc:
        print(f"retro: {exc}", file=sys.stderr)
        return 1
    print(
        f"reconstructed {len(records)} legacy manifest(s) -> "
        f"{_legacy_dir(root) / retro.INDEX_NAME}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="solves",
        description="Inspect and verify solve manifests (solve-manifest/1).",
    )
    parser.add_argument(
        "--root",
        default=None,
        metavar="DIR",
        help="repository root (default: $SOLVEFS_ROOT, else the current directory)",
    )
    subs = parser.add_subparsers(dest="command", required=True)

    # ``default=argparse.SUPPRESS`` so a subcommand-level --root never clobbers
    # the value already parsed by the top-level parser.
    p_list = subs.add_parser("list", help="list every record, recorded and legacy")
    p_list.add_argument("--root", default=argparse.SUPPRESS, metavar="DIR")
    p_list.set_defaults(func=cmd_list)

    p_show = subs.add_parser("show", help="print one manifest as JSON")
    p_show.add_argument("solve_id")
    p_show.add_argument("--root", default=argparse.SUPPRESS, metavar="DIR")
    p_show.set_defaults(func=cmd_show)

    p_verify = subs.add_parser("verify", help="re-hash outputs and modules")
    p_verify.add_argument("solve_id", nargs="?", default=None)
    scope = p_verify.add_mutually_exclusive_group()
    scope.add_argument(
        "--all", action="store_true", help="verify recorded and legacy (the default)"
    )
    scope.add_argument(
        "--recorded", action="store_true", help="only solves/<solve_id>/MANIFEST.json"
    )
    scope.add_argument(
        "--legacy", action="store_true", help="only reconstructed solves/legacy/*.json"
    )
    p_verify.add_argument("--root", default=argparse.SUPPRESS, metavar="DIR")
    p_verify.set_defaults(func=cmd_verify)

    p_retro = subs.add_parser(
        "retro", help="reconstruct legacy manifests from the historical logs"
    )
    p_retro.add_argument("--root", default=argparse.SUPPRESS, metavar="DIR")
    p_retro.set_defaults(func=cmd_retro)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
