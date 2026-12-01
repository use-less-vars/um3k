#!/usr/bin/env python3
"""test_checkpoint.py -- known-answer tests for :mod:`emfit.checkpoint`.

The module under test exists so that a solver which has been running for hours
can be killed and restarted, so every property that matters here is a property
about the *files*: what a crash leaves behind, what the loader then refuses to
believe, and what it falls back to.  All of that is decidable on three-element
arrays, which is why this test needs no grid, no eigensolver and no compiled
extension -- it is plain python + numpy so it runs anywhere the package imports.

Each case gets a fresh ``tempfile.mkdtemp()``; nothing touches the repository and
nothing outside that directory is read or written.

Run it directly (no pytest, no arguments)::

    python3 tools/host/box/test_checkpoint.py

One ``PASS``/``FAIL`` line per case, a final ``N/N`` line, exit 0 only when every
case passed.  Set ``CKPT_TEST_TRACE=1`` to also print a traceback per failure.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import traceback

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, os.pardir, os.pardir, os.pardir))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from emfit.checkpoint import Checkpoint, CheckpointMismatch, restore_arrays  # noqa: E402

NPZ = ".npz"
JSON = ".json"


def check(cond, msg="condition failed"):
    """Assert with a message that says what was actually seen."""
    if not cond:
        raise AssertionError(msg)


def names(root):
    return sorted(os.listdir(root))


# ---------------------------------------------------------------- 1 roundtrip
def case1_roundtrip(root):
    e = (np.arange(24).reshape(2, 3, 4) * (1.5 - 0.25j)).astype(np.complex128)
    h = np.linspace(-1.0, 1.0, 5).astype(np.float64)
    meta = {"nsteps": 300, "dt": 1e-12, "courant": 0.49, "note": "roundtrip"}

    ck = Checkpoint(root, every=1, keep=5, tag="ck", verbose=False)
    check(ck.enabled is True, "enabled False with every=1")
    check(ck.maybe_save(2, {"E": e, "H": h}, meta=meta) is True,
          "maybe_save did not return True")
    check(os.path.isfile(os.path.join(root, "ck-step00000002" + NPZ)), "no npz: %r" % names(root))
    check(os.path.isfile(os.path.join(root, "ck-step00000002" + JSON)), "no json: %r" % names(root))

    check(ck.step_done() == 2, "step_done %r != 2" % (ck.step_done(),))
    check(ck.should_start(300) == 2, "should_start(300) %r != 2" % (ck.should_start(300),))

    state = ck.load()
    check(state is not None, "load() returned None")
    check(sorted(state) == ["arrays", "meta"], "load() keys %r" % (sorted(state),))
    check(sorted(state["arrays"]) == ["E", "H"], "array names %r" % (sorted(state["arrays"]),))

    for name, ref in (("E", e), ("H", h)):
        got = state["arrays"][name]
        check(got.dtype == ref.dtype, "%s dtype %r != %r" % (name, got.dtype, ref.dtype))
        check(got.shape == ref.shape, "%s shape %r != %r" % (name, got.shape, ref.shape))
        check(got.tobytes() == ref.tobytes(), "%s not bit-identical" % name)
    check(state["meta"] == meta, "meta %r != %r" % (state["meta"], meta))
    check(ck.describe().startswith("checkpoint "), "describe %r" % (ck.describe(),))


# ----------------------------------------------------------------- 2 disabled
def case2_disabled(root):
    ck = Checkpoint(root, every=0, keep=2, verbose=False)
    check(ck.enabled is False, "enabled True with every=0")
    check(ck.step_done() is None, "step_done %r != None" % (ck.step_done(),))
    check(ck.should_start(500) == 0, "should_start %r != 0" % (ck.should_start(500),))
    check(ck.maybe_save(10, {"a": np.zeros(3)}) is False, "maybe_save did not return False")
    check(ck.load() is None, "load() not None")
    check(ck.clear() is None, "clear() not None")
    check(names(root) == [], "disabled instance touched the disk: %r" % (names(root),))
    check(ck.describe() == "checkpoint: disabled (every=0)", "describe %r" % (ck.describe(),))

    neg = Checkpoint(root, every=-4, verbose=False)
    check(neg.enabled is False, "enabled True with every=-4")
    check(neg.maybe_save(4, {"a": np.zeros(1)}) is False, "maybe_save(every=-4) not False")
    check(names(root) == [], "every=-4 wrote %r" % (names(root),))


# ----------------------------------------------------------------- 3 every-N
def case3_every_n(root):
    ck = Checkpoint(root, every=2, keep=5, verbose=False)
    check(ck.maybe_save(1, {"a": np.zeros(2)}) is False, "step 1 wrote a checkpoint")
    check(ck.step_done() is None, "step_done %r after step 1" % (ck.step_done(),))
    check(ck.maybe_save(0, {"a": np.zeros(2)}) is False, "step 0 wrote a checkpoint")
    check(ck.maybe_save(2, {"a": np.ones(2)}) is True, "step 2 did not write")
    check(ck.step_done() == 2, "step_done %r != 2" % (ck.step_done(),))
    check(ck.maybe_save(3, {"a": np.full(2, 3.0)}) is False, "step 3 wrote a checkpoint")
    check(ck.step_done() == 2, "step_done %r != 2 after step 3" % (ck.step_done(),))
    check(names(root) == ["ckpt-step00000002" + JSON, "ckpt-step00000002" + NPZ],
          "files %r" % (names(root),))


# ----------------------------------------------------- 4 stray *.tmp ignored
def case4_stray_tmp(root):
    ck = Checkpoint(root, every=1, keep=5, verbose=False)
    check(ck.maybe_save(4, {"a": np.arange(4.0)}) is True, "step 4 did not write")
    with open(os.path.join(root, "ckpt-step00000009" + NPZ + ".tmp"), "wb") as fh:
        fh.write(b"not a zip at all, only a crash would leave this")
    with open(os.path.join(root, "ckpt-step00000008" + JSON + ".tmp"), "w",
              encoding="utf-8") as fh:
        fh.write('{"keys": ["a"], "step": 8}')
    check(ck.step_done() == 4, "step_done %r != 4 (a .tmp was believed)" % (ck.step_done(),))
    check(ck.should_start(3) == 3, "should_start(3) %r != 3" % (ck.should_start(3),))
    check(ck.should_start(100) == 4, "should_start(100) %r != 4" % (ck.should_start(100),))
    state = ck.load()
    check(state is not None, "load() returned None")
    check(state["arrays"]["a"].tolist() == [0.0, 1.0, 2.0, 3.0],
          "restored %r" % (state["arrays"]["a"].tolist(),))


# ------------------------------------------- 5 garbage npz, no json => nothing
def case5_garbage_npz(root):
    with open(os.path.join(root, "ckpt-step00000005" + NPZ), "wb") as fh:
        fh.write(b"\x00" * 128)
    with open(os.path.join(root, "ckpt-step00000006" + NPZ), "wb") as fh:
        fh.write(b"PK\x03\x04 truncated local header, no central directory")
    ck = Checkpoint(root, every=1, keep=5, verbose=False)
    check(ck.step_done() is None, "step_done %r != None" % (ck.step_done(),))
    check(ck.should_start(50) == 0, "should_start %r != 0" % (ck.should_start(50),))
    check(ck.load() is None, "load() %r != None" % (ck.load(),))
    check("valid none" in ck.describe(), "describe %r" % (ck.describe(),))


# --------------------------------------- 6 truncated npz WITH json => falls back
def case6_truncated_npz(root):
    ck = Checkpoint(root, every=1, keep=5, verbose=False)
    check(ck.maybe_save(10, {"a": np.arange(1000.0)}) is True, "step 10 did not write")
    check(ck.maybe_save(20, {"a": np.arange(1000.0) * 2.0}) is True, "step 20 did not write")
    path = os.path.join(root, "ckpt-step00000020" + NPZ)
    with open(path, "rb") as fh:
        blob = fh.read()
    check(len(blob) > 200, "npz only %d bytes, truncation test would be vacuous" % len(blob))
    with open(path, "wb") as fh:                      # keep the head, cut the zip trailer
        fh.write(blob[: len(blob) // 2])
    check(ck.step_done() == 10, "step_done %r != 10 (did not fall back)" % (ck.step_done(),))
    check(ck.should_start(1000) == 10, "should_start %r != 10" % (ck.should_start(1000),))
    state = ck.load()
    check(state is not None, "load() returned None instead of the older pair")
    check(state["arrays"]["a"][1] == 1.0,
          "restored the wrong pair: a[1] = %r" % (state["arrays"]["a"][1],))

    solo = os.path.join(root, "solo")
    only = Checkpoint(solo, every=1, keep=5, verbose=False)
    check(only.maybe_save(7, {"a": np.arange(500.0)}) is True, "step 7 did not write")
    path = os.path.join(solo, "ckpt-step00000007" + NPZ)
    with open(path, "rb") as fh:
        blob = fh.read()
    with open(path, "wb") as fh:
        fh.write(blob[:16])
    check(only.step_done() is None,
          "step_done %r != None with only a truncated pair" % (only.step_done(),))
    check(only.load() is None, "load() %r != None with only a truncated pair" % (only.load(),))


# ------------------------------------------------------------------- 7 prune
def case7_prune(root):
    ck = Checkpoint(root, every=100, keep=2, verbose=False)
    for step in (100, 200, 300):
        check(ck.maybe_save(step, {"a": np.full(3, float(step))}) is True,
              "step %d did not write" % step)
    expected = ["ckpt-step00000200" + JSON, "ckpt-step00000200" + NPZ,
                "ckpt-step00000300" + JSON, "ckpt-step00000300" + NPZ]
    check(names(root) == expected, "files %r != %r" % (names(root), expected))
    check(not any(name.endswith(".tmp") for name in names(root)),
          "leftover .tmp: %r" % (names(root),))
    check(ck.step_done() == 300, "step_done %r != 300" % (ck.step_done(),))
    state = ck.load()
    check(state is not None and float(state["arrays"]["a"][0]) == 300.0, "load() gave %r" % (state,))
    ck.maybe_save(400, {"a": np.full(3, 400.0)})
    check(names(root) == ["ckpt-step00000300" + JSON, "ckpt-step00000300" + NPZ,
                          "ckpt-step00000400" + JSON, "ckpt-step00000400" + NPZ],
          "after a fourth write: %r" % (names(root),))


# ------------------------------------------------------- 8 fingerprint mismatch
def case8_fingerprint(root):
    writer_fp = {"grid": [8, 4, 2], "n_sub": 12, "eps_scale": 1.0}
    ck = Checkpoint(root, every=1, keep=3, tag="ck", fingerprint=writer_fp, verbose=False)
    check(ck.maybe_save(5, {"a": np.arange(3.0)}) is True, "step 5 did not write")
    with open(os.path.join(root, "ck-step00000005" + JSON), "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    stored = doc["fingerprint_sha256"]
    check(isinstance(stored, str) and len(stored) == 64, "stored hash %r" % (stored,))

    same = Checkpoint(root, every=1, keep=3, tag="ck", fingerprint=dict(writer_fp), verbose=False)
    check(same.step_done() == 5, "matching fingerprint: step_done %r != 5" % (same.step_done(),))
    check(same.load() is not None, "matching fingerprint: load() None")

    other = Checkpoint(root, every=1, keep=3, tag="ck",
                       fingerprint={"grid": [8, 4, 2], "n_sub": 12, "eps_scale": 1.1},
                       verbose=False)
    raised, msg = False, ""
    try:
        other.load()
    except CheckpointMismatch as exc:
        raised, msg = True, str(exc)
    check(raised, "load() did not raise CheckpointMismatch")
    check(isinstance(CheckpointMismatch("x"), ValueError), "CheckpointMismatch is not a ValueError")
    hashes = set(re.findall(r"[0-9a-f]{64}", msg))
    check(len(hashes) == 2, "message names %d hash(es), expected 2: %r" % (len(hashes), msg))
    check(stored in hashes, "message does not name the on-disk hash: %r" % (msg,))
    check(os.path.join(root, "ck-step00000005" + JSON) in msg,
          "message does not name the file: %r" % (msg,))
    check(other.step_done() is None, "step_done %r != None on a mismatch" % (other.step_done(),))


# ------------------------------------------------------------- 9 keep <= 0
def case9_keep_all(root):
    for keep, sub in ((0, "zero"), (-1, "neg")):
        where = os.path.join(root, sub)
        ck = Checkpoint(where, every=1, keep=keep, verbose=False)
        for step in (1, 2, 3, 4):
            check(ck.maybe_save(step, {"a": np.full(2, float(step))}) is True,
                  "keep=%d step %d did not write" % (keep, step))
        npz = [name for name in names(where) if name.endswith(NPZ)]
        js = [name for name in names(where) if name.endswith(JSON)]
        check(len(npz) == 4, "keep=%d kept %d npz" % (keep, len(npz)))
        check(len(js) == 4, "keep=%d kept %d json" % (keep, len(js)))
        check(ck.step_done() == 4, "keep=%d step_done %r != 4" % (keep, ck.step_done()))


# --------------------------------------------------------- 10 restore_arrays
def case10_restore_arrays(root):
    e = (np.arange(6).reshape(2, 3) * (1.0 + 1.0j)).astype(np.complex128)
    h = np.arange(4).astype(np.float64)
    ck = Checkpoint(root, every=1, keep=2, verbose=False)
    check(ck.maybe_save(3, {"E": e, "h": h}) is True, "step 3 did not write")
    state = ck.load()

    live_e = np.full((2, 3), -7.0, dtype=np.complex128)
    live_e_id = id(live_e)
    out = restore_arrays(state["arrays"], {"E": live_e}, into=["E"])
    check(id(out["E"]) == live_e_id, "the target array was rebound")
    check(id(live_e) == live_e_id, "the live array was rebound")
    check(live_e.tobytes() == e.tobytes(), "copyto did not mutate the target in place")
    check(out["h"] is state["arrays"]["h"], "names outside `into` are not by reference")
    check(sorted(out) == ["E", "h"], "restore_arrays returned %r" % (sorted(out),))

    plain = restore_arrays(state["arrays"], {}, into=None)
    check(sorted(plain) == ["E", "h"] and plain["E"] is state["arrays"]["E"],
          "into=None does not return the loaded arrays by reference")

    for bad, word in ((np.zeros((3, 2), dtype=np.complex128), "shape"),
                      (np.zeros((2, 3), dtype=np.complex64), "dtype")):
        raised, msg = False, ""
        try:
            restore_arrays(state["arrays"], {"E": bad}, into=["E"])
        except ValueError as exc:
            raised, msg = True, str(exc)
        check(raised, "no ValueError for a %s mismatch" % word)
        check(word in msg, "message does not mention %r: %r" % (word, msg))
        check(not bad.any(), "a rejected restore wrote into the target anyway")

    raised, msg = False, ""
    try:
        restore_arrays(state["arrays"], {"E": live_e}, into=["Hz"])
    except KeyError as exc:
        raised, msg = True, str(exc)
    check(raised, "no KeyError for a name missing from the checkpoint")
    check("Hz" in msg, "message does not name 'Hz': %r" % (msg,))

    raised, msg = False, ""
    try:
        restore_arrays(state["arrays"], {}, into=["E"])
    except KeyError as exc:
        raised, msg = True, str(exc)
    check(raised, "no KeyError for a name missing from the live state")
    check("E" in msg, "message does not name 'E': %r" % (msg,))


CASES = [
    ("1  roundtrip complex128+float64", case1_roundtrip),
    ("2  disabled touches nothing", case2_disabled),
    ("3  every-N writes only step 2", case3_every_n),
    ("4  stray .tmp ignored", case4_stray_tmp),
    ("5  garbage npz without json", case5_garbage_npz),
    ("6  truncated npz falls back", case6_truncated_npz),
    ("7  prune to newest keep pairs", case7_prune),
    ("8  fingerprint mismatch raises", case8_fingerprint),
    ("9  keep<=0 keeps everything", case9_keep_all),
    ("10 restore_arrays in place", case10_restore_arrays),
]


def main():
    passed = 0
    for label, fn in CASES:
        root = tempfile.mkdtemp(prefix="ckpt-test-")
        try:
            fn(root)
        except Exception as exc:                                  # noqa: BLE001
            print("FAIL %-34s %s: %s" % (label, type(exc).__name__, exc))
            if os.environ.get("CKPT_TEST_TRACE"):
                traceback.print_exc()
        else:
            passed += 1
            print("PASS %-34s %s" % (label, os.path.basename(root)))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    print("%d/%d" % (passed, len(CASES)))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
