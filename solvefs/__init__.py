"""solvefs -- provenance records for solver runs (``solve-manifest/1``).

One run, one manifest under ``solves/<solve_id>/MANIFEST.json``, two lines in
the append-only ledger ``solves/LEDGER.jsonl``. See
``docs/design/solve_provenance.md``.

Public surface (exactly five names)::

    from solvefs import (
        SolveRecorder,       # context manager that files one solve
        load_manifest,       # read + validate one manifest
        iter_ledger,         # the ledger entries, in file order
        verify_manifest,     # re-hash a manifest's outputs and modules
        ManifestError,       # every refusal and every malformed manifest
    )

The repository root is ``$SOLVEFS_ROOT`` when set, else the current working
directory; every function that touches disk accepts an explicit ``root``.
"""

from __future__ import annotations

from .recorder import SolveRecorder, iter_ledger, load_manifest
from .schema import ManifestError
from .verify import verify_manifest

__all__ = [
    "SolveRecorder",
    "load_manifest",
    "iter_ledger",
    "verify_manifest",
    "ManifestError",
]
