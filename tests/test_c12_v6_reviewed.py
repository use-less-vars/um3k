"""Gate C12 software tests: the REVIEWED v6 record is an IMMUTABLE snapshot.

Four arms, all read-only over two governed artefacts -- nothing is executed, no record is
regenerated, nothing on disk is written, so no arm can flake and no arm can quietly refresh the
copy it is supposed to be guarding.

WHY THIS FILE EXISTS.  ``coverage_v6_prospective_band.json`` is a WORKING file: it is what the
emitter writes when the plan is re-run, and its bytes legitimately move whenever the run moves.
``coverage_v6_reviewed.json`` is a byte-identical COPY of it taken at the moment the v6 payload was
reviewed and accepted.  The copy exists so that the thing that was reviewed is still exactly
readable later: a reader must be able to say "this is the record the review signed off", not "this
is what the generator happens to produce today".  Nothing in this file re-derives the reviewed
bytes -- the reviewed file is never regenerated, and a mismatch is never repaired from the band
file.

TWO DIGESTS, TWO DIFFERENT JOBS, AND THEY ARE NOT INTERCHANGEABLE.

* The CANONICAL PAYLOAD digest hashes the payload MINUS the volatile execution keys.  ``v6``
  records one such key, ``wall_time_s``: a wall-clock reading of the run, which no reviewer
  signed, which no document quotes, and which moves whenever the emitter is re-run on a machine
  that took a different number of seconds to do it.  Excluding it lets the v6 payload be
  re-derived on another day and still be recognised as the same reviewed content, which is what
  makes a re-derivation checkable instead of merely coincidental.
* The RAW BYTE digest hashes the file exactly as it sits on disk, ``wall_time_s`` included.  It is
  strictly stronger than the payload digest and it is safe to be so: the reviewed copy is FROZEN,
  so its bytes are not supposed to move at all, and a raw pin cannot be re-worded into oblivion by
  widening an exclusion list.

WHAT THE ARMS PIN
-----------------
    arm 1  the reviewed payload is the REVIEWED payload: its canonical digest equals the pinned
           constant.  A failure here means the reviewed v6 content changed.  The constant is not
           the place to record that: the reviewed artefact is governed, so the response is to
           produce a v7 with its own digest, leaving the v6 record as history.
    arm 2  the volatile-key list is exactly ``{wall_time_s}`` and stays that way.  It is the arm
           that keeps the exclusion list honest: a key is volatile only if it names WHEN the run
           happened, never WHAT was measured.  Widening it to cover a coverage figure, a
           reference value, a tolerance, a band outcome or a provenance stamp would let the
           payload digest pass over exactly the scientific content it exists to defend.
    arm 3  the reviewed copy and the band file it was taken from still agree on the payload.
           They are two names for one v6 record; a disagreement means the WORKING file drifted
           under a FROZEN snapshot, and the correct response is to look at the working file, never
           to re-copy it over the snapshot.
    arm 4  the reviewed copy's RAW bytes are pinned.  This is what makes ``coverage_v6_reviewed.
           json`` a record rather than a description of one.

NO PASS/FAIL VERDICT ON THE MODEL IS ASSERTED ANYWHERE, and none may be added: passing this file
says the reviewed v6 bytes are the reviewed v6 bytes, never that the declared model is calibrated.
The gate stays OPEN.  See ``docs/design/c12_nearnull_tolerance.md`` and
``docs/design/c12_known_limitations.md``.

EXACT COMPARISONS, NO ``pytest.approx``.  Every arm below compares two strings produced by the
same code path -- a digest against a pinned digest, a key set against a pinned key set.  There is
no floating-point quantity in this file to approximate, and an ``approx`` on a hex digest would be
a way of not comparing it.
"""

import hashlib
import json
import pathlib

import pytest

#: The canonical payload digest of the reviewed v6 record: sha256 over the payload with the
#: volatile execution keys removed, re-serialised as ``json.dumps(obj, indent=2,
#: sort_keys=False) + "\n"``.  ``sort_keys=False`` is deliberate and load-bearing: the emitter
#: writes its keys in a fixed ORDER, and a digest that sorted them would stop noticing a payload
#: whose keys had been shuffled, which is a real change to the record a reader navigates.  Keys are
#: dropped from the PARSED object, so the surviving order is the artefact's own.
CANONICAL_PAYLOAD_SHA256 = "cefb34a133dfaa849f9187e49cdddd7271e35db9a7a309f7fe55028d33a4f83c"

#: The raw byte digest of the reviewed copy: the file exactly as it sits on disk, volatile keys and
#: all.  Pinned because the copy is frozen.
RAW_BYTE_SHA256 = "eff7d101234a102b428c386f4502d7ae70c26afa58e8d6a83e81fd1f63302b17"

#: Top-level keys whose VALUE is a property of the RUN and not of the record: they are excluded
#: from the payload digest so that re-deriving the same content on another machine still matches.
#: Today that is one key.  This set must NEVER grow to cover scientific content -- see arm 2.
VOLATILE_EXECUTION_KEYS = frozenset({"wall_time_s"})

#: Paths, resolved from this file so every arm runs from any working directory (``parents[1]`` is
#: the repo root because this file lives in ``tests/``).
REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
COVERAGE_REVIEWED_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage_v6_reviewed.json"
COVERAGE_V6_BAND_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage_v6_prospective_band.json"


def _payload(path):
    """The parsed payload of ``path``, or a skip when the governed artefact is absent.

    Both files this module pins live under ``artifacts/``, which a clean checkout may not carry.
    A missing artefact is a SKIP, never a pass: nothing is asserted about bytes that do not exist.
    """
    if not path.is_file():
        pytest.skip(f"governed record absent: {path.relative_to(REPO_ROOT)}")
    return json.loads(path.read_bytes().decode("utf-8"))


def _canonical_payload_sha256(path):
    """sha256 of ``path``'s payload with the volatile execution keys removed.

    The payload is read as BYTES and decoded here rather than via ``read_text`` so the digest is a
    function of the file and not of the process locale.  Each volatile key must be PRESENT: a key
    that disappeared is a change to the record's shape, and silently excluding an absence would
    turn "this key is gone" into "this key is stable".
    """
    payload = _payload(path)
    for key in VOLATILE_EXECUTION_KEYS:
        assert key in payload, (
            f"{path.name}: the volatile execution key {key!r} is absent from the payload. "
            "VOLATILE_EXECUTION_KEYS names keys that are present and whose value is a property of "
            "the run, never keys that may be missing; a vanished key is a change to the record's "
            "shape and must fail here rather than be excluded."
        )
    stable = {key: value for key, value in payload.items() if key not in VOLATILE_EXECUTION_KEYS}
    # ``sort_keys=False`` keeps the artefact's own key order; ``indent=2`` plus the trailing
    # newline is the emitter's serialisation, restated here rather than imported.
    canon = json.dumps(stable, indent=2, sort_keys=False) + "\n"
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def test_1_the_reviewed_payload_is_the_reviewed_payload():
    """Arm 1: the reviewed v6 payload still hashes to the pinned canonical digest.

    A failure here means the CONTENT of the reviewed record changed -- not that this file is stale.
    ``coverage_v6_reviewed.json`` is a governed artefact: it is the record the v6 review signed
    off.  Editing the record so the constant matches would destroy the only copy of what was
    reviewed, so the constant is NOT the thing to update.  The correct response is to produce a
    v7 with its own digest, leaving the v6 reviewed copy in place as history.
    """
    actual = _canonical_payload_sha256(COVERAGE_REVIEWED_JSON)
    assert actual == CANONICAL_PAYLOAD_SHA256, (
        f"{COVERAGE_REVIEWED_JSON.name}: canonical payload sha256 {actual} != the pinned "
        f"{CANONICAL_PAYLOAD_SHA256}. The reviewed v6 payload CHANGED. This file is a governed "
        "artefact -- it is the record the v6 review accepted, and this constant is what makes that "
        "record checkable. Do NOT edit the constant to match new bytes: that would overwrite the "
        "only copy of what was reviewed. Produce a v7 with its own digest and leave the v6 "
        "reviewed copy untouched as history."
    )


def test_2_the_volatile_keys_are_execution_metadata_and_nothing_else():
    """Arm 2: the exclusion list is exactly ``{wall_time_s}``, and it may never grow into the science.

    The list exists so that the SAME content, re-derived on another machine, hashes the same.  A
    key belongs on it only if its value names WHEN the run happened.  Every other top-level key
    names WHAT the record says -- the sources it read, the references and tolerances it declares,
    the axes it measured, the band outcomes it rules, the provenance it carries -- and excluding
    any of those would let the payload digest pass over precisely the content it is there to
    defend.  So the set is asserted literally, and then the artefact is asked to confirm the
    exclusion is disjoint from everything else it stores.
    """
    assert VOLATILE_EXECUTION_KEYS == frozenset({"wall_time_s"}), (
        f"VOLATILE_EXECUTION_KEYS is {sorted(VOLATILE_EXECUTION_KEYS)}, not exactly "
        "['wall_time_s']. The exclusion list is for keys whose value is a property of the RUN "
        "(a wall-clock reading), never for keys that carry scientific content -- a coverage "
        "figure, a reference value, a tolerance, a band outcome or a provenance stamp. Widening "
        "it makes arm 1 pass over the very drift this module exists to catch."
    )

    payload = _payload(COVERAGE_REVIEWED_JSON)
    stored = set(payload)
    # Disjointness, asserted against the artefact rather than only against the constant: apart
    # from ``wall_time_s`` itself, nothing the exclusion names may be a stored top-level key.  This
    # is the arm's real content -- the constant above is a literal, this is the record agreeing
    # with it.
    outside_volatile = stored - {"wall_time_s"}
    assert VOLATILE_EXECUTION_KEYS.isdisjoint(outside_volatile), (
        f"{COVERAGE_REVIEWED_JSON.name}: the volatile exclusion also names "
        f"{sorted(VOLATILE_EXECUTION_KEYS & outside_volatile)}, which are stored top-level keys of "
        "the record and are NOT execution metadata"
    )
    # And it is a proper, non-empty part of the payload: the artefact it is applied to must still
    # carry the whole record around it.
    assert VOLATILE_EXECUTION_KEYS <= stored, (
        f"{COVERAGE_REVIEWED_JSON.name}: the payload does not carry the volatile keys "
        f"{sorted(VOLATILE_EXECUTION_KEYS)} at all"
    )
    assert outside_volatile, f"{COVERAGE_REVIEWED_JSON.name}: the payload has no stable keys at all"


def test_3_the_snapshot_and_the_band_file_are_one_record():
    """Arm 3: the reviewed copy and the band file it was copied from still agree on the payload.

    They are two names for one v6 record: ``coverage_v6_reviewed.json`` is the frozen copy of
    ``coverage_v6_prospective_band.json`` taken at review time.  Comparing their PAYLOAD digests
    (not their bytes) is the comparison that can still hold if the band file is legitimately
    re-emitted -- a fresh ``wall_time_s`` alone must not break the agreement.  A disagreement
    means the working file drifted under a frozen snapshot.  The frozen side is the record: look
    at what moved in the band file, and never regenerate or re-copy the snapshot to make this
    green.
    """
    reviewed = _canonical_payload_sha256(COVERAGE_REVIEWED_JSON)
    band = _canonical_payload_sha256(COVERAGE_V6_BAND_JSON)
    assert reviewed == band, (
        f"{COVERAGE_REVIEWED_JSON.name} and {COVERAGE_V6_BAND_JSON.name} no longer carry the same "
        f"v6 payload: {reviewed} != {band}. The reviewed file is a FROZEN SNAPSHOT of the band "
        "file; it is not regenerated and it is not re-copied. The band file moved -- investigate "
        "what changed there, and if a new record is wanted, produce a v7 from it with its own "
        "digest. Refreshing the snapshot would destroy the record of what was reviewed."
    )


def test_4_the_reviewed_bytes_are_pinned_raw():
    """Arm 4: the reviewed copy's raw bytes are pinned, ``wall_time_s`` and all.

    Strictly stronger than arm 1: the payload digest forgives a changed ``wall_time_s``, the raw
    digest forgives nothing.  It is safe to be that strict precisely because this file is FROZEN --
    its bytes are not supposed to move, so a raw pin costs no legitimate re-derivation and cannot
    be evaded by widening the volatile list.  A failure here means the reviewed copy itself was
    rewritten, which is the one thing a snapshot must never allow.
    """
    raw = COVERAGE_REVIEWED_JSON.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    assert actual == RAW_BYTE_SHA256, (
        f"{COVERAGE_REVIEWED_JSON.name}: raw byte sha256 {actual} != the pinned {RAW_BYTE_SHA256} "
        f"({len(raw)} bytes). The reviewed v6 snapshot was REWRITTEN -- including the volatile "
        "execution keys, which the payload digest deliberately forgives. A snapshot is a record of "
        "bytes, not a description of them: restore the reviewed copy, and if new bytes are wanted, "
        "record them as v7 with their own digest."
    )
