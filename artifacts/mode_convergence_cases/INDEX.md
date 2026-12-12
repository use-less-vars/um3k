# mode_convergence case records — 2026-12-13 host run

Verbatim copy of the 22 case records produced by the 2026-12-13 host run of
`tools/host/mode_convergence/run_mode_convergence.py`.

| field | value |
|---|---|
| source | `tools/host/mode_convergence/out/` (gitignored) |
| cases | 22 JSON records, copied byte-identical |
| wall clock | 1848.3 s |
| errors | 0 |
| closures | `open` and `pec_box` |
| analysed result | `artifacts/mode_convergence_result.json` |
| errata | `tools/host/mode_convergence/README.md`, section `## ERRATA 2026-12-13` |

This directory is the *tracked* copy: `tools/host/*/out/` is gitignored, so the
primary measurement data is banked here.

## Grid covered

- **Lateral (window width W)** at H = 4.0 mm, dx = 0.4 mm:
  W = 6.4, 9.6, 12.8, 16.0, 19.2 mm.
- **Vertical (box height H)** at W = 12.8 mm, dx = 0.4 mm:
  H = 4.0, 5.6, 7.2, 8.8 mm.
- **Mesh refinement (dx 0.4 → 0.2)** triplet at W = 6.4, 9.6, 12.8 mm, H = 4.0 mm.
- Each grid point run under **both closures** (`open`, `pec_box`), giving 11
  points × 2 = 22 records.

Files:

- `open__W*_H*_dx*.json`, `pec_box__W*_H*_dx*.json` — the 22 case records.
- `run1_table.csv` (from `out/table.csv`) — the run's summary table.
- `run1_table.md` (from `out/table.md`) — the same table as Markdown.

## Do not edit these files

These are **measurement records**, not documents. They must never be edited,
regenerated in place, or "corrected". Any correction, reinterpretation or
retraction belongs in an errata section appended to
`tools/host/mode_convergence/README.md` (see `## ERRATA 2026-12-13`), which is
where the "mesh was the dominant error" claim from the original README is
marked SUPERSEDED.

## Constants used

- `k0(6 GHz) = 125.750701317 rad/m` (free-space wavenumber).
- **Warning:** `125.6637` is WRONG — that is `lambda0 = 50 mm` rounded, i.e. the
  wavelength, not the wavenumber. The true `lambda0 = 49.9654 mm`
  (`2*pi/125.750701317`). Do not use `125.6637` anywhere in this analysis.

## Run 2 (2026-12-13) — the 20-case extension

The first run's 22 records are joined here by the **20 extension cases** of the
second host run (`tools/host/mode_convergence/run_mode_convergence.py`, measured
2026-12-13, elapsed **3796.2 s**, **42 ok / 0 errors**). All 42 case JSONs in this
directory are now a verbatim, byte-identical copy of
`tools/host/mode_convergence/out/cases/`; the 22 run-1 records were **not**
touched (their sha256 values are unchanged).

| field | value |
|---|---|
| run1 tables | 22 rows — snapshot of the **first** run only |
| run2 tables | **all 42 rows** — the 20-case extension merged in |
| extension elapsed | 3796.2 s |
| extension errors | 0 (42 ok in the combined run) |
| cases now tracked | 42 JSON records, copied byte-identical |

The 20 extension cases are:

- **Large-box cases** (6): `open` at W19.2/H8.8 and W25.6/H4.0; `pec_box` at
  W12.8/H12.8, W12.8/H16.0, W19.2/H8.8 and W25.6/H4.0 — boxes that the first run
  could not afford.
- **Third mesh spacing, dx = 0.1333 mm** (2): `open` and `pec_box` at
  W6.4/H4.0 — the third point of the refinement triplet, which is what makes the
  observed convergence order measurable instead of assumed.
- **Uniform-fill calibration at all three spacings, both closures** (12):
  eps = 1.0 and 4.4 at dx = 0.4, 0.2 and 0.1333 mm.

The 12 uniform-fill records reproduce the exact analytic value
`beta = k0*sqrt(eps)` with a **maximum relative deviation of 4.15e-11** across
all three spacings and both closures. The solver's operator chain therefore
carries **no detectable error** — the discretisation bias is in the
microstrip field itself, not in the code that propagates it.

Files:

- `run1_table.csv` / `run1_table.md` — the **22-row** first-run table (kept).
- `run2_table.csv` (from `out/table.csv`) — the **42-row** table.
- `run2_table.md` (from `out/table.md`) — the same table as Markdown.
- `open__W*_H*_dx*.json`, `pec_box__W*_H*_dx*.json` — all 42 case records.
