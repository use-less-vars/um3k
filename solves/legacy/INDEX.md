# Legacy solves (reconstructed)

Every manifest listed here has `trust: "reconstructed"`. None of them was
written by the recorder; each one was parsed out of a log that already
existed. Reconstructed trust is never promoted to `recorded`.

74 reconstructed manifest(s) from the historical log tree, by family: box3d: 6, eigen2d: 18, openems: 33, sheet-fdtd: 17.

## Coverage

Generated from the manifests, not written by hand: an axis counts as present only
when the field holds a value and its provenance tag is not `absent`.

| axis | box3d | eigen2d | openems | sheet-fdtd | overall |
| --- | --- | --- | --- | --- | --- |
| `intent.question` | 6/6 | 18/18 | 33/33 | 17/17 | 74/74 (100.0 %) |
| `pre_declared_gate` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `on_pass/on_fail` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `config` | 6/6 | 18/18 | 33/33 | 17/17 | 74/74 (100.0 %) |
| `code.git_head` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `code.dirty` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `code.dirty_fingerprint` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `host.* (python/numpy)` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `argv` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `outputs[].path` | 6/6 | 0/18 | 0/33 | 1/17 | 7/74 (9.5 %) |
| `outputs[].sha256` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `verdict.passed` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `verdict.measured` | 0/6 | 0/18 | 0/33 | 0/17 | 0/74 (0.0 %) |
| `wall_s` | 6/6 | 16/18 | 0/33 | 15/17 | 37/74 (50.0 %) |

The axes the operator asked about are the columns at 0.0 %: `code.git_head`, `code.dirty`, `code.dirty_fingerprint`, `host.* (python/numpy)`, `argv` in every one of the 74 records -- the commit, the dirty tree, the software environment, the host and the command line cannot be recovered after the fact. Substantially present are `intent.question` 100.0 % and `config` 100.0 %, then `wall_s` 50.0 %; `outputs[].path` is only 9.5 % (7 of 74 -- a log names its dump only where it printed one). `intent.pre_declared_gate` is 0.0 % because no legacy log pre-declared a gate.

## How this count relates to the report's 60

`docs/report/modal_extraction_full_report.md` §15.2 counts **60 executions that
produced an accepted result**. This ledger counts one record per execution in the
log tree, so the two are different populations and neither is computed from the
other. What the records actually hold:

* 74 records total.
* 57 `finished` records that printed a result line.
* 6 `finished` openEMS setup-only port probes with no result (openems 6): `openems__openems_port_probe_out-v0`, `openems__openems_port_probe_out-v1`, `openems__openems_port_probe_out-v2`, `openems__openems_port_probe_out-v3`, `openems__openems_port_probe_out-v4`, `openems__openems_port_probe_out-v5`.
* 9 `failed` records (openems 7, sheet-fdtd 2), of which 2 died in a traceback: `sheet-fdtd__epsr1_long`, `sheet-fdtd__ms44_long`.
* 2 `abandoned` captures with no result line (eigen2d 2): `eigen2d__d2_ny60.stdout.txt`, `eigen2d__eigen2d_dense2_ny60_a6_s6.stdout.txt`.

The sum is exact: 57 + 6 + 9 + 2 = 74.

The report's 60 is **not** the complement of those kinds, and 74 - 60 = 14
is not a count of anything here: failures plus abandoned captures total
11, and adding the 6 probes overshoots to 17. Subtracting the
non-result kinds from 74 leaves 57 result-bearing records, so the ledger's own
count is 57, 3 below the report's 60. The two figures are not
interchangeable and are not reconciled by subtraction: the report's own note
describes an audit of 68 candidate files and variants, i.e. a different population
from these 74 execution records. Quoting 74 as "60 plus failures" would
be wrong, and so would quoting either number as the other.

## What a reconstruction cannot supply (spec §5 R8, §7)

* **code state** -- no log records the git head, branch or dirty set, so all
  `code.*` fields are `null` with provenance `absent`. The code that produced
  these numbers cannot be identified after the fact (`source` is not a guess).
* **host environment** -- python/numpy/scipy versions are absent everywhere
  except openEMS, whose manifest records the engine build ids the log prints.
* **intent** -- no log pre-declares a gate, so `intent.pre_declared_gate`,
  `on_pass` and `on_fail` are `null` and **no legacy manifest carries a gate**.
  The driver logs that do print tolerance/expect/PASS/FAIL lines
  (`host_runs/out8.log`, `out9.log`, `ps2_out8.log`, `ps2_out9.log`) are not
  run records and are deliberately not reconstructed as such.
* **wall_s** -- absent where the process died before reporting it, and absent
  for openEMS, which prints FDTD stepping time but not process wall time.
* **outputs** -- `sha256` is `null` everywhere: the dumps are hashed by the
  recorder at the moment of the run, never retroactively. openEMS manifests
  carry `outputs: []` with a note rather than a listing of the output
  directory.

## Copies and re-captures are not separate solves (R7)

15 duplicate group(s) collapsed:

* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny30_a4_s6.txt` -- md5 `320e1e7d` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny60_a4_s6.txt` -- md5 `869cd4e8` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny60_a4_s3.txt` -- md5 `7c9b59a3` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny30_a12_s3.txt` -- md5 `8c33c63a` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny30_a12_s6.txt` -- md5 `bb9b7293` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny30_a13_s3.txt` -- md5 `63c449a6` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny30_a3_s6.txt` -- md5 `b68db344` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny30_a6_s6.txt` -- md5 `5a0e8637` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/eigen2d_dense2_ny30_a9_s6.txt` -- md5 `4ca14b5d` -- byte-identical copy; not a separate solve
* `/workspace/temp/sheet-large/host_runs/ladder_a12_s6.stdout.txt` -- md5 `52450b00` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_a4_s12.stdout.txt` -- md5 `2a7b9ed5` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_run_stage8.log` -- md5 `44c88c27` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_a4_s16.stdout.txt` -- md5 `af1e7431` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_stage9.log` -- md5 `822006bb` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_a6_s12.stdout.txt` -- md5 `95f1c62e` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_a6_s6.stdout.txt` -- md5 `ddd4b379` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_run_1.log` -- md5 `170fb895` -- same execution, separate capture (bytes differ)
* `/workspace/temp/sheet-large/host_runs/ladder_a9_s6.stdout.txt` -- md5 `2846dde9` -- same execution, separate capture (bytes differ)

## Records

| solve_id | family | status | wall_s | trust | log |
| --- | --- | --- | --- | --- | --- |
| `box3d__base` | box3d | finished | 1488.1 | reconstructed | `temp/sheet-large/host_runs/box_base.log` |
| `box3d__lid` | box3d | finished | 5459.9 | reconstructed | `temp/sheet-large/host_runs/box_lid.log` |
| `box3d__box_ms60` | box3d | finished | 2417.9 | reconstructed | `temp/sheet-large/host_runs/box_ms.log` |
| `box3d__ms96` | box3d | finished | 3292.6 | reconstructed | `temp/sheet-large/host_runs/box_ms.log` |
| `box3d__ms144` | box3d | finished | 6056.3 | reconstructed | `temp/sheet-large/host_runs/box_ms.log` |
| `box3d__wide` | box3d | finished | 2741.5 | reconstructed | `temp/sheet-large/host_runs/box_wide.log` |
| `eigen2d__d2_ny30_a4.stdout.txt` | eigen2d | finished | 7.9 | reconstructed | `temp/sheet-large/host_runs/d2_ny30_a4.stdout.txt` |
| `eigen2d__d2_ny30_a4_s6.stdout.txt` | eigen2d | finished | 6.5 | reconstructed | `temp/sheet-large/host_runs/d2_ny30_a4_s6.stdout.txt` |
| `eigen2d__d2_ny60.stdout.txt` | eigen2d | abandoned | absent | reconstructed | `temp/sheet-large/host_runs/d2_ny60.stdout.txt` |
| `eigen2d__d2_ny60_a4.stdout.txt` | eigen2d | finished | 55.9 | reconstructed | `temp/sheet-large/host_runs/d2_ny60_a4.stdout.txt` |
| `eigen2d__d2_ny60_a4_s3.stdout.txt` | eigen2d | finished | 16.3 | reconstructed | `temp/sheet-large/host_runs/d2_ny60_a4_s3.stdout.txt` |
| `eigen2d__d2m2_ny30_a12_s3.stdout.txt` | eigen2d | finished | 24.9 | reconstructed | `temp/sheet-large/host_runs/d2m2_ny30_a12_s3.stdout.txt` |
| `eigen2d__d2m2_ny30_a12_s6.stdout.txt` | eigen2d | finished | 41.1 | reconstructed | `temp/sheet-large/host_runs/d2m2_ny30_a12_s6.stdout.txt` |
| `eigen2d__d2m2_ny30_a13_s3.stdout.txt` | eigen2d | finished | 28.1 | reconstructed | `temp/sheet-large/host_runs/d2m2_ny30_a13_s3.stdout.txt` |
| `eigen2d__d2m2_ny30_a3_s6.stdout.txt` | eigen2d | finished | 7.2 | reconstructed | `temp/sheet-large/host_runs/d2m2_ny30_a3_s6.stdout.txt` |
| `eigen2d__d2m2_ny30_a6_s6.stdout.txt` | eigen2d | finished | 12.7 | reconstructed | `temp/sheet-large/host_runs/d2m2_ny30_a6_s6.stdout.txt` |
| `eigen2d__d2m2_ny30_a9_s6.stdout.txt` | eigen2d | finished | 22.4 | reconstructed | `temp/sheet-large/host_runs/d2m2_ny30_a9_s6.stdout.txt` |
| `eigen2d__eigen2d_dense2_ny60_a12_s6.txt` | eigen2d | finished | 110.1 | reconstructed | `temp/sheet-large/host_runs/eigen2d_dense2_ny60_a12_s6.txt` |
| `eigen2d__eigen2d_dense2_ny60_a4_s12.txt` | eigen2d | finished | 185.0 | reconstructed | `temp/sheet-large/host_runs/eigen2d_dense2_ny60_a4_s12.txt` |
| `eigen2d__eigen2d_dense2_ny60_a4_s16.txt` | eigen2d | finished | 396.5 | reconstructed | `temp/sheet-large/host_runs/eigen2d_dense2_ny60_a4_s16.txt` |
| `eigen2d__eigen2d_dense2_ny60_a6_s12.txt` | eigen2d | finished | 138.1 | reconstructed | `temp/sheet-large/host_runs/eigen2d_dense2_ny60_a6_s12.txt` |
| `eigen2d__eigen2d_dense2_ny60_a6_s6.stdout.txt` | eigen2d | abandoned | absent | reconstructed | `temp/sheet-large/host_runs/eigen2d_dense2_ny60_a6_s6.stdout.txt` |
| `eigen2d__eigen2d_dense2_ny60_a6_s6.txt` | eigen2d | finished | 72.4 | reconstructed | `temp/sheet-large/host_runs/eigen2d_dense2_ny60_a6_s6.txt` |
| `eigen2d__eigen2d_dense2_ny60_a9_s6.txt` | eigen2d | finished | 59.3 | reconstructed | `temp/sheet-large/host_runs/eigen2d_dense2_ny60_a9_s6.txt` |
| `openems__openems_out2-sim_c12.8mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out2/sim_c12.8mm_air/run_stdout.log` |
| `openems__openems_out2-sim_c12.8mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out2/sim_c12.8mm_dielectric/run_stdout.log` |
| `openems__openems_out2-sim_c4.8mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out2/sim_c4.8mm_air/run_stdout.log` |
| `openems__openems_out2-sim_c4.8mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out2/sim_c4.8mm_dielectric/run_stdout.log` |
| `openems__openems_out3-sim_c12.8mm_air` | openems | failed | absent | reconstructed | `temp/sheet-large/host_runs/openems_out3/sim_c12.8mm_air/run_stdout.log` |
| `openems__openems_out3-sim_c12.8mm_dielectric` | openems | failed | absent | reconstructed | `temp/sheet-large/host_runs/openems_out3/sim_c12.8mm_dielectric/run_stdout.log` |
| `openems__openems_out3-sim_c4.8mm_air` | openems | failed | absent | reconstructed | `temp/sheet-large/host_runs/openems_out3/sim_c4.8mm_air/run_stdout.log` |
| `openems__openems_out3-sim_c4.8mm_dielectric` | openems | failed | absent | reconstructed | `temp/sheet-large/host_runs/openems_out3/sim_c4.8mm_dielectric/run_stdout.log` |
| `openems__openems_out4-sim_c4.8mm_air` | openems | failed | absent | reconstructed | `temp/sheet-large/host_runs/openems_out4/sim_c4.8mm_air/run_stdout.log` |
| `openems__openems_out4-sim_c4.8mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out4/sim_c4.8mm_dielectric/run_stdout.log` |
| `openems__openems_out5-sim_c12.8mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out5/sim_c12.8mm_air/run_stdout.log` |
| `openems__openems_out5-sim_c12.8mm_dielectric` | openems | failed | absent | reconstructed | `temp/sheet-large/host_runs/openems_out5/sim_c12.8mm_dielectric/run_stdout.log` |
| `openems__openems_out5-sim_c4.8mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out5/sim_c4.8mm_air/run_stdout.log` |
| `openems__openems_out5-sim_c4.8mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out5/sim_c4.8mm_dielectric/run_stdout.log` |
| `openems__openems_out6-sim_c4.8mm_dielectric` | openems | failed | absent | reconstructed | `temp/sheet-large/host_runs/openems_out6/sim_c4.8mm_dielectric/run_stdout.log` |
| `openems__openems_out7-sim_c4.8mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out7/sim_c4.8mm_air/run_stdout.log` |
| `openems__openems_out7-sim_c4.8mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out7/sim_c4.8mm_dielectric/run_stdout.log` |
| `openems__openems_out8-sim_c6.4mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out8/sim_c6.4mm_air/run_stdout.log` |
| `openems__openems_out8-sim_c6.4mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out8/sim_c6.4mm_dielectric/run_stdout.log` |
| `openems__openems_out9-sim_c12.8mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c12.8mm_air/run_stdout.log` |
| `openems__openems_out9-sim_c12.8mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c12.8mm_dielectric/run_stdout.log` |
| `openems__openems_out9-sim_c20mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c20mm_air/run_stdout.log` |
| `openems__openems_out9-sim_c20mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c20mm_dielectric/run_stdout.log` |
| `openems__openems_out9-sim_c4.8mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c4.8mm_air/run_stdout.log` |
| `openems__openems_out9-sim_c4.8mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c4.8mm_dielectric/run_stdout.log` |
| `openems__openems_out9-sim_c6.4mm_air` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c6.4mm_air/run_stdout.log` |
| `openems__openems_out9-sim_c6.4mm_dielectric` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_out9/sim_c6.4mm_dielectric/run_stdout.log` |
| `openems__openems_port_probe_out-v0` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_port_probe_out/v0/engine_stdout.log` |
| `openems__openems_port_probe_out-v1` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_port_probe_out/v1/engine_stdout.log` |
| `openems__openems_port_probe_out-v2` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_port_probe_out/v2/engine_stdout.log` |
| `openems__openems_port_probe_out-v3` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_port_probe_out/v3/engine_stdout.log` |
| `openems__openems_port_probe_out-v4` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_port_probe_out/v4/engine_stdout.log` |
| `openems__openems_port_probe_out-v5` | openems | finished | absent | reconstructed | `temp/sheet-large/host_runs/openems_port_probe_out/v5/engine_stdout.log` |
| `sheet-fdtd__sheet-load50-cutbehind-3600` | sheet-fdtd | finished | 166.7 | reconstructed | `temp/sheet-large/cut-behind-load/sheet.log` |
| `sheet-fdtd__sheet-load50-cutbehind112-3600` | sheet-fdtd | finished | 126.3 | reconstructed | `temp/sheet-large/cut-behind-load/sheet112.log` |
| `sheet-fdtd__sheet-load50-downstream-3600` | sheet-fdtd | finished | 62.6 | reconstructed | `temp/sheet-large/downstream_run.log` |
| `sheet-fdtd__lumped-load50-fine-3600` | sheet-fdtd | finished | 99.0 | reconstructed | `temp/sheet-large/fine/lumped.log` |
| `sheet-fdtd__sheet-load50-fine-3600` | sheet-fdtd | finished | 128.5 | reconstructed | `temp/sheet-large/fine/sheet.log` |
| `sheet-fdtd__epsr1_long` | sheet-fdtd | failed | absent | reconstructed | `temp/sheet-large/host_runs/epsr1_long.log` |
| `sheet-fdtd__ms44_long` | sheet-fdtd | failed | absent | reconstructed | `temp/sheet-large/host_runs/ms44_long.log` |
| `sheet-fdtd__ppw_long` | sheet-fdtd | finished | 1244.4 | reconstructed | `temp/sheet-large/host_runs/ppw_long.log` |
| `sheet-fdtd__sheet-noload-fine-3600` | sheet-fdtd | finished | 119.4 | reconstructed | `temp/sheet-large/load_free_run.log` |
| `sheet-fdtd__lumped-cut-3600` | sheet-fdtd | finished | 41.5 | reconstructed | `temp/sheet-large/modal-lumped.log` |
| `sheet-fdtd__sheet-cut-3600` | sheet-fdtd | finished | 47.9 | reconstructed | `temp/sheet-large/modal-sheet.log` |
| `sheet-fdtd__sheet-noload-warm2400-5100` | sheet-fdtd | finished | 91.8 | reconstructed | `temp/sheet-large/r5100.log` |
| `sheet-fdtd__run` | sheet-fdtd | finished | 13.4 | reconstructed | `temp/sheet-large/run.log` |
| `sheet-fdtd__sheet-loadfree-3600` | sheet-fdtd | finished | 49.4 | reconstructed | `temp/sheet-large/run2.log` |
| `sheet-fdtd__lumped-loadfree-3600` | sheet-fdtd | finished | 37.0 | reconstructed | `temp/sheet-large/run2.log` |
| `sheet-fdtd__sheet-cut-3600-2` | sheet-fdtd | finished | 47.6 | reconstructed | `temp/sheet-large/run2.log` |
| `sheet-fdtd__lumped-cut-3600-2` | sheet-fdtd | finished | 40.2 | reconstructed | `temp/sheet-large/run2.log` |
