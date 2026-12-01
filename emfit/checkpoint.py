"""Crash-safe restart checkpoints for long solver runs -- numpy + stdlib only.

A checkpoint is one *pair* of files in a directory, named after the step it was
taken at::

    <root>/<tag>-step00000200.npz     the arrays, written by a plain np.savez
    <root>/<tag>-step00000200.json    the manifest: array names, fingerprint, meta

Nothing else in this module touches the solver: it never imports :mod:`emfit`,
it holds no state between calls, and it only ever sees the arrays the caller
hands it.  That makes it testable with three-element arrays while the real run
that uses it has tens of millions of unknowns.

Why the pair, and in which order
--------------------------------
A checkpoint is only useful if a kill -9 five seconds later cannot leave a file
that *looks* like a checkpoint but is not one.  So:

1. the arrays are written to ``<name>.npz.tmp`` with plain :func:`numpy.savez`
   (never ``savez_compressed``: the run is being interrupted precisely because
   it is expensive, and re-deflating gigabytes buys nothing), then ``flush`` +
   ``fsync``;
2. the manifest is written to ``<name>.json.tmp`` the same way;
3. ``os.replace`` moves the ``.npz`` into place and *then* the ``.json`` -- the
   manifest is the commit record, so it is always the last thing to appear;
4. the directory itself is ``fsync``-ed, so the two renames survive a power cut;
5. only now is the directory pruned to the newest ``keep`` pairs.

A crash therefore leaves either a complete pair, or a ``.json``-less ``.npz``, or
a ``.tmp`` file -- and the last two are recognised as *not* a checkpoint.

What "valid" means
------------------
:meth:`Checkpoint.step_done` (and everything built on it) only ever reports a
step whose pair passes all of: the ``.json`` exists and parses; the ``.npz``
exists and opens as a zip archive; the archive holds every key the manifest
lists; and the manifest's ``fingerprint_sha256`` -- a hash of the caller's
canonicalised ``fingerprint`` -- agrees with the one stored inside the ``.npz``
as a 0-d string array.  The checks are structural, so they cost a zip directory
read rather than a full re-read of the arrays; a *truncated* archive is caught
because the zip trailer is what got cut off.  Invalid pairs never raise out of
``step_done``: it silently falls back to the next-newest valid step.

A fingerprint mismatch is the one thing that is *not* just "invalid": an older
pair written by a different geometry or resolution must not be resumed by
accident, so :meth:`Checkpoint.load` raises :class:`CheckpointMismatch` (a
``ValueError``) naming both hashes and the manifest it read.  Because a hash
names no field, the manifest also carries the caller's fingerprint *value* under
``fingerprint`` (diagnostics only, see :data:`_FP_TEXT_KEY`) so a refusal can say
which field differed, and every refusal is remembered for :meth:`Checkpoint.why`.

Typical use::

    ck = Checkpoint("temp/run42", every=200, keep=2,
                    fingerprint={"grid": [880, 96, 66], "n_sub": 12})
    start = ck.should_start(nsteps)
    state = ck.load()
    if state is not None:
        ck.restore_arrays(state["arrays"], live, into=["EX", "EY", "EZ"])
    for step in range(start + 1, nsteps + 1):
        ...
        ck.maybe_save(step, {"EX": EX, "EY": EY, "EZ": EZ}, meta={"t": t, "dt": dt})

With ``every=0`` (the default) the object is disabled and every method is a
cheap no-op that does not touch the disk at all, so wiring a study up cannot
change its behaviour until the checkpoint is actually asked for.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any, Iterable, Mapping

import numpy as np

__all__ = ["Checkpoint", "CheckpointMismatch", "restore_arrays"]

_VERSION = 1
"""Manifest schema version, stored in the ``.json`` next to the data."""

_FP_KEY = "fingerprint_sha256"
"""Name of the fingerprint both inside the ``.json`` and as a 0-d array in the ``.npz``."""

_FP_TEXT_KEY = "fingerprint"
"""Manifest key holding the caller's fingerprint VALUE, verbatim, for diagnostics.

DIAGNOSTIC ONLY.  ``fingerprint_sha256`` is the sole usability gate -- see the
HARD RULE in :meth:`Checkpoint._probe_strict`.  This key exists so a refusal can
name the field that differed instead of only two 64-character hex strings.
Manifests written before it existed simply lack it, and reading one only costs
the detail, never the verdict.
"""

_WHY_MAX_FIELDS = 6
"""How many differing fingerprint fields one explanation names before 'and N more'."""


def _jsonable(obj: Any) -> Any:
    """Last-resort encoder so a stray numpy scalar in ``meta`` cannot fail a save."""
    if isinstance(obj, np.generic):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)


def _canonical_json(obj: Any) -> str:
    """Deterministic JSON: sorted keys, no insignificant whitespace, UTF-8 safe."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=_jsonable)


def _sha256_of(fingerprint: Any) -> str | None:
    """``sha256`` of the canonical JSON of ``fingerprint``; ``None`` stays ``None``."""
    if fingerprint is None:
        return None
    return hashlib.sha256(_canonical_json(fingerprint).encode("utf-8")).hexdigest()


def _fp_fields(text: Any) -> dict[str, str] | None:
    """Split a fingerprint STRING into ``{name: value}``; ``None`` if unparseable.

    The documented form is ``'<kind>/<version> name=value|name=value|...'``, so the
    header before the first space is dropped (it never had to agree for the two
    digests to agree) and the rest must be well-formed pairs.  Anything else --
    a ``dict`` fingerprint, an empty string, a stray item without ``=`` -- returns
    ``None``, which is how the caller degrades to the sha256-only explanation.
    """
    if not isinstance(text, str):
        return None
    _head, sep, body = text.partition(" ")
    if not sep or not body:
        return None
    fields: dict[str, str] = {}
    for item in body.split("|"):
        name, eq, value = item.partition("=")
        if not eq or not name:
            return None
        fields[name] = value
    return fields


def _fp_why_text(here: Any, on_disk: Any,
                 limit: int = _WHY_MAX_FIELDS) -> str | None:
    """Name the fingerprint fields that differ, or ``None`` when that is impossible.

    ``here`` is the caller's current fingerprint, ``on_disk`` the one the manifest
    stored.  Returns a one-line explanation naming (i) fields present on both sides
    with different values, both values given, (ii) fields only on disk, (iii)
    fields only here -- capped at ``limit`` names followed by ``and N more``, so
    ten changed geometry counts still cost one readable line.

    DIAGNOSTIC ONLY: nothing here decides usability (see the HARD RULE in
    :meth:`Checkpoint._probe_strict`).  ``None`` means "cannot say" -- an old
    manifest with no string, a non-string fingerprint, or a malformed one.
    """
    mine = _fp_fields(here)
    theirs = _fp_fields(on_disk)
    if mine is None or theirs is None:
        return None
    changes = []
    for name in list(mine) + [key for key in theirs if key not in mine]:
        if name in theirs and name in mine:
            if mine[name] != theirs[name]:
                changes.append("%s %s here vs %s on disk"
                               % (name, mine[name], theirs[name]))
        elif name in mine:
            changes.append("%s %s here, absent on disk" % (name, mine[name]))
        else:
            changes.append("%s absent here, %s on disk" % (name, theirs[name]))
    if not changes:
        # same values, different text: the order or the header moved, which is
        # not a difference in the run -- say so rather than an empty clause.
        return ("the two fingerprint strings differ in no field value (only their"
                " order or header does)")
    extra = len(changes) - int(limit)
    if extra > 0:
        changes = changes[:int(limit)] + ["and %d more" % extra]
    return "; ".join(changes)


def _fsync_dir(path: str) -> None:
    """``fsync`` a directory so the renames inside it are durable (best effort)."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


class CheckpointMismatch(ValueError):
    """The checkpoint on disk belongs to a run with a different fingerprint.

    ``why`` is the short form of the same complaint: the field-level diff when the
    manifest carries a parseable fingerprint string, otherwise the sha256 pair.
    It is what :meth:`Checkpoint.why` hands to a caller that only wants one line.
    """

    def __init__(self, message: str, why: str = ""):
        super().__init__(message)
        self.why = str(why or "")


class Checkpoint:
    """Restart points for a long run, kept as verified ``.npz`` / ``.json`` pairs.

    Parameters
    ----------
    root:
        Directory the pairs live in.  Created (``exist_ok``) while enabled.
    every:
        Write a checkpoint every ``every`` steps.  ``0`` (or anything ``<= 0``)
        disables the object: every method becomes a no-op that never touches the
        disk.
    keep:
        Number of newest pairs to keep after a successful write.  ``<= 0`` keeps
        everything.
    tag:
        File-name prefix of the pairs, so one directory can hold several runs.
    fingerprint:
        Any JSON-able description of the run (grid, resolution, materials...).
        Hashed with sha256 of its canonical JSON and stored on both sides; a
        later :meth:`load` refuses a pair whose hash differs.
    verbose:
        Print one line per write / prune / resume.
    """

    def __init__(self, root, every: int = 0, keep: int = 2, tag: str = "ckpt",
                 fingerprint: Any = None, verbose: bool = True):
        self.root = os.fspath(root)
        self.every = int(every)
        self.keep = int(keep)
        self.tag = str(tag)
        self.fingerprint = fingerprint
        self.verbose = bool(verbose)
        self._fp = _sha256_of(fingerprint)
        # (step, reason) per REFUSED candidate of the last probe sweep, newest
        # candidate first.  Diagnostics only: it never feeds back into a verdict.
        self._rejections: list[tuple[int, str]] = []
        self._pair_re = re.compile(r"^%s-step(\d{8,})\.(?:npz|json)$" % re.escape(self.tag))
        self._clear_re = re.compile(r"^%s-step\d{8,}\.(?:npz|json)(?:\.tmp)?$" % re.escape(self.tag))
        if self.enabled:
            os.makedirs(self.root, exist_ok=True)

    # ------------------------------------------------------------------ state
    @property
    def enabled(self) -> bool:
        """True iff checkpoints are asked for at all (``every > 0``)."""
        return self.every > 0

    # ------------------------------------------------------------------ paths
    def _paths(self, step: int) -> tuple[str, str]:
        base = os.path.join(self.root, "%s-step%08d" % (self.tag, int(step)))
        return base + ".npz", base + ".json"

    def _steps_on_disk(self) -> list[int]:
        """Steps that have at least a ``.npz`` or a ``.json``, newest first.

        ``*.tmp`` leftovers do not match, so a half-written save is invisible.
        """
        try:
            names = os.listdir(self.root)
        except OSError:
            return []
        steps = set()
        for name in names:
            hit = self._pair_re.match(name)
            if hit is not None:
                steps.add(int(hit.group(1)))
        return sorted(steps, reverse=True)

    def _manifest(self, step: int) -> dict | None:
        """Parsed manifest of ``step``; ``None`` if it is missing or unreadable."""
        _, json_path = self._paths(step)
        try:
            with open(json_path, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError):
            return None
        return doc if isinstance(doc, dict) else None

    def _probe_strict(self, step: int) -> dict | None:
        """Manifest of ``step`` iff the pair is VALID; otherwise ``None``.

        Raises :class:`CheckpointMismatch` on a fingerprint disagreement, and may
        let a genuine I/O or zip error escape -- :meth:`_probe` is the safe form.
        """
        doc = self._manifest(step)
        if doc is None:
            return None
        keys = doc.get("keys")
        if not isinstance(keys, list):
            return None
        npz_path, json_path = self._paths(step)
        if not os.path.isfile(npz_path):
            return None
        with np.load(npz_path, allow_pickle=False) as npz:
            files = set(npz.files)
            inner = npz[_FP_KEY].item() if _FP_KEY in files else None
        if any(key not in files for key in keys):
            return None
        want = self._fp
        got = doc.get(_FP_KEY)
        if got != want:
            # HARD RULE: the human-readable fingerprint string is DIAGNOSTIC ONLY.
            # The sha256 above is the SOLE usability gate.  A pair whose string
            # matches but whose sha256 differs is refused (this branch), and a
            # pair whose string differs but whose sha256 agrees is ACCEPTED (no
            # branch here tests the string).  So the diff below can only explain
            # a verdict, never change one -- and a manifest without the string
            # (any pair written before _FP_TEXT_KEY existed) or with an
            # unparseable one simply gets the sha256-only explanation.
            why = _fp_why_text(self.fingerprint, doc.get(_FP_TEXT_KEY))
            raise CheckpointMismatch(
                "checkpoint %s was written by a different run: expected "
                "sha256 %s, on disk %s%s"
                % (json_path, want, got,
                   "" if why is None else "; fields that differ: %s" % (why,)),
                why=("the fingerprint does not match: %s" % (why,)) if why is not None
                    else ("the fingerprint does not match: sha256 %s here vs %s"
                          " on disk" % (want, got)))
        if want is not None and (inner is None or str(inner) != str(want)):
            return None
        return doc

    def _probe(self, step: int) -> dict | None:
        """Validity probe that never raises: manifest if valid, else ``None``.

        The refusal itself is still silent (the verdict is unchanged), but it is
        now REMEMBERED -- see :meth:`why` / :meth:`rejections` -- so a caller can
        say why nothing on disk was usable instead of only that nothing was.
        """
        try:
            doc = self._probe_strict(step)
        except CheckpointMismatch as exc:
            self._reject(step, exc.why or str(exc))
            return None
        except Exception as exc:                                     # noqa: BLE001
            self._reject(step, "%s: %s" % (type(exc).__name__, exc))
            return None
        if doc is None:
            self._reject(step, "the pair is not a usable checkpoint (its manifest,"
                               " its array names or its inner %s did not check"
                               " out)" % _FP_KEY)
        return doc

    def _reset_rejections(self) -> None:
        """Forget the previous sweep; called at the top of every public reader."""
        self._rejections = []

    def _reject(self, step: int, reason: str) -> None:
        """Remember why candidate ``step`` was refused (newest candidate first)."""
        self._rejections.append((int(step), str(reason)))

    def why(self) -> str:
        """Why the NEWEST candidate pair was refused; ``''`` if none was refused.

        Empty means no candidate was refused at all (nothing on disk, or the
        newest pair is valid), so a caller may append it unconditionally.
        """
        return self._rejections[0][1] if self._rejections else ""

    def rejections(self) -> list[dict]:
        """Every refusal of the last probe as ``{'step': n, 'reason': str}``.

        Newest candidate step first, so ``rejections()[0]['reason'] == why()``.
        """
        return [{"step": step, "reason": reason} for step, reason in self._rejections]

    # ------------------------------------------------------------------- read
    def step_done(self) -> int | None:
        """Highest step with a VALID checkpoint, or ``None``."""
        if not self.enabled:
            return None
        self._reset_rejections()
        for step in self._steps_on_disk():
            if self._probe(step) is not None:
                return step
        return None

    def should_start(self, nsteps: int) -> int:
        """Step to resume from: ``0`` if there is nothing usable, else the done step."""
        if not self.enabled:
            return 0
        done = self.step_done()
        if done is None:
            return 0
        return int(min(done, int(nsteps)))

    def load(self) -> dict | None:
        """Newest fully readable VALID checkpoint as ``{'arrays': ..., 'meta': ...}``.

        Falls back to an older pair when the newest one cannot be read (truncated
        member data).  Raises :class:`CheckpointMismatch` if the newest VALID pair
        was written with a different fingerprint.
        """
        if not self.enabled:
            return None
        self._reset_rejections()
        for step in self._steps_on_disk():
            try:
                doc = self._probe_strict(step)
            except CheckpointMismatch:
                raise
            except Exception:                                        # noqa: BLE001
                continue
            if doc is None:
                continue
            npz_path, _ = self._paths(step)
            try:
                with np.load(npz_path, allow_pickle=False) as npz:
                    arrays = {name: npz[name] for name in npz.files if name != _FP_KEY}
            except Exception:                                        # noqa: BLE001
                continue
            meta = doc.get("meta")
            if self.verbose:
                print("[ckpt] resumed from %s (step %d)" % (npz_path, step))
            return {"arrays": arrays, "meta": meta if isinstance(meta, dict) else {}}
        return None

    # ------------------------------------------------------------------ write
    def maybe_save(self, step: int, arrays: Mapping[str, Any], meta: Any = None) -> bool:
        """Write a checkpoint if this step is due; True iff a VALID one now exists."""
        if not self.enabled:
            return False
        step = int(step)
        if step <= 0 or (step % self.every) != 0:
            return False

        npz_path, json_path = self._paths(step)
        os.makedirs(self.root, exist_ok=True)

        payload = {}
        for name, value in dict(arrays).items():
            if not isinstance(name, str):
                raise TypeError("Checkpoint.maybe_save: array name %r is not a string"
                                % (name,))
            payload[name] = np.asarray(value)
        want = self._fp
        if want is not None:
            payload[_FP_KEY] = np.array(want)

        npz_tmp = npz_path + ".tmp"
        json_tmp = json_path + ".tmp"

        with open(npz_tmp, "wb") as fh:
            np.savez(fh, **payload)                  # plain savez, never compressed
            fh.flush()
            os.fsync(fh.fileno())

        doc = {
            "version": _VERSION,
            "tag": self.tag,
            "step": step,
            _FP_KEY: want,
            # the value itself, verbatim, so a later refusal can name the field
            # that differs (diagnostics only; the digest above is the gate)
            _FP_TEXT_KEY: self.fingerprint,
            "keys": sorted(payload),
            "meta": {} if meta is None else meta,
        }
        blob = json.dumps(doc, sort_keys=True, indent=1, default=_jsonable) + "\n"
        with open(json_tmp, "w", encoding="utf-8") as fh:
            fh.write(blob)
            fh.flush()
            os.fsync(fh.fileno())

        os.replace(npz_tmp, npz_path)                # data first ...
        os.replace(json_tmp, json_path)              # ... manifest last
        _fsync_dir(self.root)

        ok = self._probe(step) is not None
        if ok:
            self._prune()                            # only after the pair verifies
            if self.verbose:
                print("[ckpt] wrote %s (%d array(s), step %d)"
                      % (npz_path, len(payload), step))
        elif self.verbose:
            print("[ckpt] WARNING step %d did not verify after write" % step)
        return ok

    def _prune(self) -> None:
        """Keep the newest ``keep`` pairs (``keep <= 0`` keeps everything)."""
        if self.keep <= 0:
            return
        for step in self._steps_on_disk()[self.keep:]:
            npz_path, json_path = self._paths(step)
            for path in (json_path, npz_path):       # manifest first: never a bare json
                try:
                    os.remove(path)
                except OSError:
                    pass
            if self.verbose:
                print("[ckpt] pruned step %d" % step)

    def clear(self) -> None:
        """Delete every pair and every ``.tmp`` leftover this tag owns."""
        try:
            names = os.listdir(self.root)
        except OSError:
            return
        for name in names:
            if self._clear_re.match(name) is not None:
                try:
                    os.remove(os.path.join(self.root, name))
                except OSError:
                    pass

    # ----------------------------------------------------------------- report
    def describe(self) -> str:
        """One-line summary of the checkpoint state (cheap; never raises).

        Carries the refusal count and the newest refusal reason when pairs were
        refused, so the single line boxstudy prints already explains itself
        ("valid none" plus *why* none).
        """
        if not self.enabled:
            return "checkpoint: disabled (every=0)"
        self._reset_rejections()
        steps = self._steps_on_disk()
        valid = [step for step in steps if self._probe(step) is not None]
        why = self.why()
        return ("checkpoint %s: every=%d keep=%d tag=%s, %d pair(s) on disk, valid %s%s"
                % (self.root, self.every, self.keep, self.tag, len(steps),
                   ("steps " + ",".join(str(step) for step in valid)) if valid else "none",
                   "" if not why else "; %d pair(s) rejected, newest: %s"
                   % (len(self.rejections()), why)))


def restore_arrays(arrays: Mapping[str, np.ndarray], state: Mapping[str, np.ndarray],
                   into: Iterable[str] | None = None) -> dict[str, np.ndarray]:
    """Put a loaded checkpoint back into the live arrays.

    ``arrays`` is ``load()['arrays']``, ``state`` maps the same names to the live
    arrays of the running solve.

    * names in ``into`` are restored **in place** with :func:`numpy.copyto`, so a
      reference the solver already holds stays the same object; shape and dtype
      must match exactly, otherwise ``ValueError`` is raised and nothing is copied
      into that name;
    * every other name is returned **by reference** to the loaded array;
    * a name that is missing from ``arrays`` or from ``state`` raises ``KeyError``
      naming it.

    Returns ``dict`` name -> array (the live one for ``into``, the loaded one
    otherwise).
    """
    targets = [] if into is None else [str(name) for name in into]
    out: dict[str, np.ndarray] = {}
    for name in targets:
        if name not in arrays:
            raise KeyError("restore_arrays: checkpoint has no array %r (it has: %s)"
                           % (name, ", ".join(sorted(arrays)) or "nothing"))
        if name not in state:
            raise KeyError("restore_arrays: live state has no array %r to restore into"
                           % (name,))
        dst = state[name]
        src = arrays[name]
        if tuple(np.shape(dst)) != tuple(np.shape(src)):
            raise ValueError("restore_arrays: %r shape %s does not match the "
                             "checkpoint's %s" % (name, tuple(np.shape(dst)),
                                                  tuple(np.shape(src))))
        if np.dtype(dst.dtype) != np.dtype(src.dtype):
            raise ValueError("restore_arrays: %r dtype %s does not match the "
                             "checkpoint's %s" % (name, np.dtype(dst.dtype),
                                                  np.dtype(src.dtype)))
        np.copyto(dst, src)
        out[name] = dst
    for name in arrays:
        if name not in out:
            out[name] = arrays[name]
    return out
