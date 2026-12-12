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
