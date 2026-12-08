#!/usr/bin/env python3
"""experiments/c12_nearnull_band_check.py -- apply the recorded near-null tolerance.

WHAT THIS FILE IS.  A BLIND CONSUMER of the governed record.  It fits nothing, re-derives no
published statistic, and reads one artefact, read-only: ``artifacts/c12_governed`` holds
``coverage.json``, and nothing here writes to it.  The band reported below comes from
``emfit/c12_nearnull_tolerance.py`` -- ``worst_case_se``, ``near_null_band``,
``hoeffding_halfwidth``, ``independence_halfwidth``, ``recorded_z`` -- evaluated on the
declared model's exact prediction ``p_primary`` and the recorded sample size ``n_draws``, and
on nothing else.

THE ORDER IS THE CLAIM.  The BAND BLOCK runs first and pulls the prediction, the sample size
and the seed; only the OBSERVATION BLOCK pulls the recorded coverage.  Because the width is a
function of ``p_primary``, ``n_draws`` and ``k`` alone, the observation cannot widen or narrow
it, so the band is not fitted to the number it is compared against.

WHAT THIS FILE IS NOT.  It issues NO VERDICT.  The emitted ``verdict`` field says so in
words, the ``status`` field says the band is a proposal, and no threshold is installed: the
record's gate stays OPEN.  Coverage inside the band is a NON-REJECTION of the declared model
at the recorded sampling design, never a certificate for it.

OUTPUTS.  ``artifacts/c12_governed/nearnull_band.json`` (new file; the source artefact is
never written) and an APPEND-ONLY dated record in ``evidence/logs/c12_nearnull_band_check.log``
which is git-committed (``.gitignore`` re-includes ``!evidence/logs/*.log``).  Both
destinations are overridable: ``--out PATH`` and ``--log PATH`` select the JSON artefact
and the log (their defaults are exactly the two committed paths named above), and
``--no-log`` suppresses the log entirely.  At those DEFAULT destinations, a re-run
rewrites the JSON with the same content and appends a second log record.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
# The checkout is not an installed package (pyproject builds a wheel, see [build-system]),
# so the tolerance module is imported by putting the repo root on the path.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from emfit.c12_nearnull_tolerance import (  # noqa: E402
    hoeffding_halfwidth,
    independence_halfwidth,
    near_null_band,
    recorded_z,
    worst_case_se,
)

# ----------------------------------------------------------------------
# provenance of every input: one key path per number, no defaulted value
# ----------------------------------------------------------------------
SOURCE_PATH = "artifacts/c12_governed/coverage.json"
OUT_PATH = "artifacts/c12_governed/nearnull_band.json"
LOG_PATH = "evidence/logs/c12_nearnull_band_check.log"

#: The declared model's exact prediction: S8 cubic median over the 32 near-null bins.
#: Provenance: docs/design/c12_known_limitations.md L4 (lines 44-46).
P_PRIMARY_KEY = ("s8_exact_model_coverage", "cubic", "A_sens", "p", "median")
#: Repointed with the canonical artefact: the s^3 cross-term correction moved this from
#: 0.8797710515240392 (the superseded bytes) to the value below.
P_PRIMARY_EXPECTED = 0.8797735417416143

#: The recorded coverage of the curvature pairing.  SENSITIVITY row, not a gate result.
OBSERVED_ROW_KEY = (
    "S7_independence_and_tolerance",
    "tolerance",
    "AXIS-A-SENS / Sigma=cov_err+curvature",
    "near-null(j=0)",
)
OBSERVED_FIELD = "coverage"
#: Repointed with the canonical artefact: was 0.8855234375 in the superseded bytes.  The FROZEN
#: artefact ``artifacts/c12_governed/nearnull_band.json`` was NOT regenerated -- it predates the
#: repointing and is applied unchanged to the observation below.
OBSERVED_EXPECTED = 0.8853046875
SD_COVERAGE_FIELD = "sd_coverage"
NAIVE_FIELD = "naive_binomial"

#: The sampling design: independent draws, each perturbing all 32 bins together.
N_DRAWS_KEY = ("sources", "n_trials")
N_DRAWS_EXPECTED = 4000
SEED_KEY = ("sources", "seed")

#: k is the caller's choice of scale in worst-case standard errors, stated once, here.
N_BINS = 32
K = 2.0
#: Level of the distribution-free cross-check (Hoeffding), not a tolerance of the record.
ALPHA = 0.05
#: Relative tolerance on p_primary: the value is compared to its recorded decimal literal.
REL_TOL = 1e-15

STATUS = "PROPOSED, awaiting theory review"
VERDICT = "none -- proposal only; gate OPEN, no threshold installed"
GENERATED_BY = "experiments/c12_nearnull_band_check.py"


# ----------------------------------------------------------------------
# destinations: the defaults are the committed paths, so a bare run is unchanged
# ----------------------------------------------------------------------
def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse the two output destinations; the defaults are the committed paths."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out",
        metavar="PATH",
        default=OUT_PATH,
        help=f"artefact to write (default: {OUT_PATH})",
    )
    log_group = parser.add_mutually_exclusive_group()
    log_group.add_argument(
        "--log",
        metavar="PATH",
        default=LOG_PATH,
        help=f"append-only log to append to (default: {LOG_PATH})",
    )
    log_group.add_argument(
        "--no-log", action="store_true", help="do not write or append the log at all"
    )
    return parser.parse_args(argv)


# ----------------------------------------------------------------------
# reading and reporting
# ----------------------------------------------------------------------
def _dotted(keys: tuple[str, ...]) -> str:
    """Render a key tuple as the dotted path quoted in the artefact and the log."""
    return ".".join(keys)


def _pull(tree: Any, keys: tuple[str, ...]) -> Any:
    """Walk ``keys`` into ``tree``, raising ``KeyError`` that names the dotted path."""
    node = tree
    for key in keys:
        try:
            node = node[key]
        except (KeyError, TypeError) as exc:
            raise KeyError(f"missing key path: {_dotted(keys)}") from exc
    return node


def _drift(keys: tuple[str, ...], found: Any, expected: Any) -> int:
    """Report a record that is not the one this check was written against; exit code 1."""
    print(
        f"artefact_drift: {_dotted(keys)} = {found!r}, expected {expected!r}",
        file=sys.stderr,
    )
    return 1


def _path_lines(label: str, keys: tuple[str, ...]) -> list[str]:
    """One key path for the log, soft-wrapped so no log line exceeds the 100-column rule."""
    text = textwrap.fill(
        f"{label} {_dotted(keys)}",
        width=98,
        initial_indent="  ",
        subsequent_indent="      ",
        break_on_hyphens=False,
    )
    return text.splitlines()


# ----------------------------------------------------------------------
# the check
# ----------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    source = ROOT / SOURCE_PATH
    raw = source.read_bytes()
    source_sha = hashlib.sha256(raw).hexdigest()
    record = json.loads(raw.decode("utf-8"))

    # ------------------------------------------------------------------
    # BAND BLOCK -- p_primary and n_draws ONLY.
    #
    # The recorded coverage has NOT been read at this point and cannot reach the band: the
    # width below is a function of p_primary, n_draws and k, so the OBSERVATION inferred
    # later can neither widen nor narrow it, and cannot be used to choose the formula.
    # ------------------------------------------------------------------
    p_primary = _pull(record, P_PRIMARY_KEY)
    if not isinstance(p_primary, float):
        return _drift(P_PRIMARY_KEY, p_primary, P_PRIMARY_EXPECTED)
    if abs(p_primary - P_PRIMARY_EXPECTED) > REL_TOL * abs(P_PRIMARY_EXPECTED):
        return _drift(P_PRIMARY_KEY, p_primary, P_PRIMARY_EXPECTED)

    n_draws = _pull(record, N_DRAWS_KEY)
    if n_draws != N_DRAWS_EXPECTED:
        return _drift(N_DRAWS_KEY, n_draws, N_DRAWS_EXPECTED)
    seed = _pull(record, SEED_KEY)

    se_worst = worst_case_se(p_primary, n_draws)
    band_lo, band_hi, halfwidth = near_null_band(p_primary, n_draws, k=K)
    assert band_lo <= p_primary <= band_hi, "the band is centred on p_primary by construction"

    hoeffding = hoeffding_halfwidth(n_draws, alpha=ALPHA)
    hoeffding_band = (p_primary - hoeffding, p_primary + hoeffding)
    independence = independence_halfwidth(p_primary, n_draws, N_BINS, k=K)
    independence_band = (p_primary - independence, p_primary + independence)
    ratio = halfwidth / independence

    # ------------------------------------------------------------------
    # OBSERVATION BLOCK -- the record enters HERE, after the band is fixed above.
    # ------------------------------------------------------------------
    observed = _pull(record, OBSERVED_ROW_KEY + (OBSERVED_FIELD,))
    if observed != OBSERVED_EXPECTED:
        return _drift(OBSERVED_ROW_KEY + (OBSERVED_FIELD,), observed, OBSERVED_EXPECTED)
    sd_coverage = _pull(record, OBSERVED_ROW_KEY + (SD_COVERAGE_FIELD,))
    naive_binomial = _pull(record, OBSERVED_ROW_KEY + (NAIVE_FIELD,))

    z_worst = recorded_z(observed, p_primary, n_draws)
    # The record's own ``z`` field is against its ``reference`` (the pure-quadratic limit),
    # not against p_primary, so it is NOT reproduced here: this is the same quotient with
    # p_primary as the reference, and it is labelled as such in the emitted field name.
    # GUARD: a degenerate cell writes a null ``sd_coverage``, and a literal 0.0 is refused
    # rather than divided by.  Neither case is a wrong record -- the band above is still
    # computable -- so the run continues and the missing quotient is carried as an explicit
    # NOT COMPUTED note in the payload and the log instead of being fabricated.
    z_record_sd: float | None = None
    z_record_sd_uncomputable: str | None = None
    if sd_coverage is None or float(sd_coverage) == 0.0:
        z_record_sd_uncomputable = (
            "the z-versus-record-sd comparison could NOT be computed: the record's "
            f"sd_coverage at the observed row is {sd_coverage!r}.  A null sd_coverage (what a "
            "degenerate cell writes) and a literal 0.0 are both refused rather than divided "
            "by; no quotient is fabricated for either."
        )
    else:
        z_record_sd = (observed - p_primary) / float(sd_coverage)
    inside_band = band_lo <= observed <= band_hi

    payload = {
        "what_this_is": (
            "The near-null tolerance band of emfit/c12_nearnull_tolerance.py applied to the "
            "declared model's exact prediction and to the recorded sampling design. The width "
            f"is computed from p_primary, n_draws and k = {K!r} alone, before the observed "
            "coverage is read, so the observation cannot widen or narrow it. This is a "
            "PROPOSAL for theory review: no threshold is installed, nothing is certified, "
            "and the record's gate stays OPEN."
        ),
        "generated_by": GENERATED_BY,
        "source_artefact": {
            "path": SOURCE_PATH,
            "sha256": source_sha,
            "written_by_this_script": False,
        },
        "key_paths": {
            "p_primary": _dotted(P_PRIMARY_KEY),
            "observed": _dotted(OBSERVED_ROW_KEY + (OBSERVED_FIELD,)),
            "n_draws": _dotted(N_DRAWS_KEY),
            "seed": _dotted(SEED_KEY),
            "sd_coverage": _dotted(OBSERVED_ROW_KEY + (SD_COVERAGE_FIELD,)),
            "naive_binomial": _dotted(OBSERVED_ROW_KEY + (NAIVE_FIELD,)),
        },
        "p_primary": p_primary,
        "n_draws": n_draws,
        "k": K,
        "band_lo": band_lo,
        "band_hi": band_hi,
        "halfwidth": halfwidth,
        "se_worst": se_worst,
        "observed": observed,
        "recorded_z": z_worst,
        "cross_checks": {
            "hoeffding_alpha": ALPHA,
            "hoeffding_halfwidth": hoeffding,
            "hoeffding_band": list(hoeffding_band),
            "independence_n_bins": N_BINS,
            "independence_halfwidth": independence,
            "independence_band": list(independence_band),
            "independence_admissible": False,
            "record_sd_coverage": sd_coverage,
            "record_naive_binomial": naive_binomial,
            "z_using_record_sd_coverage": z_record_sd,
            "ratio_halfwidth_over_independence": ratio,
            "inside_band": inside_band,
        },
        "verdict": VERDICT,
        "status": STATUS,
    }
    # Only a NOT COMPUTED run gains a key, so the computed payload stays byte-identical.
    if z_record_sd_uncomputable is not None:
        payload["cross_checks"]["z_using_record_sd_coverage_not_computed"] = (
            z_record_sd_uncomputable
        )

    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")
    out_sha = hashlib.sha256(out_path.read_bytes()).hexdigest()

    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    block: list[str] = [
        "=" * 78,
        "experiments/c12_nearnull_band_check.py -- near-null tolerance band, applied",
        "=" * 78,
        f"UTC            {stamp}",
        f"SOURCE         {SOURCE_PATH}",
        f"SOURCE_SHA256  {source_sha}",
        f"EMITTED        {args.out}",
        f"EMITTED_SHA256 {out_sha}",
        "",
        "KEY PATHS READ (read-only; the source artefact is never written)",
    ]
    read_paths = (
        ("p_primary", P_PRIMARY_KEY),
        ("observed", OBSERVED_ROW_KEY + (OBSERVED_FIELD,)),
        ("n_draws", N_DRAWS_KEY),
        ("seed", SEED_KEY),
        ("sd_coverage", OBSERVED_ROW_KEY + (SD_COVERAGE_FIELD,)),
        ("naive_binomial", OBSERVED_ROW_KEY + (NAIVE_FIELD,)),
    )
    for label, keys in read_paths:
        block.extend(_path_lines(f"{label}:", keys))
    if z_record_sd_uncomputable is None:
        z_record_sd_log_lines = [f"  z using the record's own sd_coverage      {z_record_sd!r}"]
    else:
        z_record_sd_log_lines = textwrap.fill(
            "z using the record's own sd_coverage      NOT COMPUTED: "
            + z_record_sd_uncomputable,
            width=98,
            initial_indent="  ",
            subsequent_indent="      ",
            break_on_hyphens=False,
        ).splitlines()
    block.extend(
        [
            "",
            "NUMBERS (provenance: p_primary and n_draws above; the rest is formula)",
            f"  p_primary     {p_primary!r}",
            f"  n_draws       {n_draws!r}   seed {seed!r}",
            f"  se_worst      {se_worst!r}   k {K!r}",
            f"  band_lo       {band_lo!r}",
            f"  band_hi       {band_hi!r}",
            f"  halfwidth     {halfwidth!r}",
            f"  observed      {observed!r}",
            f"  recorded_z    {z_worst!r}",
            "",
            "CROSS CHECKS",
            f"  hoeffding     alpha {ALPHA!r}   halfwidth {hoeffding!r}",
            "                band " + repr(list(hoeffding_band)),
            f"  independence  n_bins {N_BINS!r}   halfwidth {independence!r}",
            "                admissible false, band " + repr(list(independence_band)),
            f"  ratio halfwidth / independence_halfwidth   {ratio!r}",
            f"  record own sd_coverage {sd_coverage!r}",
            f"  record own naive_binomial {naive_binomial!r}",
            *z_record_sd_log_lines,
            f"  inside_band   {inside_band!r}",
            "",
            "NOTE no verdict is issued here.  The band is a PROPOSED tolerance awaiting theory",
            "     review; no threshold is installed and the record's gate stays OPEN.",
            "EXIT_CODE 0",
        ]
    )
    text = "\n".join(block) + "\n"
    if not args.no_log:
        log_path = ROOT / args.log
        log_path.parent.mkdir(parents=True, exist_ok=True)
        # Append-only, one record per run: a blank line separates consecutive records while
        # the file itself still ends with exactly one newline.
        separator = ""
        if log_path.is_file() and log_path.stat().st_size > 0:
            separator = "\n"
        with open(log_path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(separator + text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
