# Recorded-run specs

A spec is the JSON document that `tools/recorded_run.py --spec` turns into one
manifest under `solves/<family>__<slug>/`. It says what question the run answers,
which gate the measured number is judged against, and what a pass or a fail
would mean -- so the record explains itself years later.

Required keys: `slug`, `family`, `question`, `gate` (`metric`, `target`, `tol`,
`kind`), `on_pass`, `on_fail`. Optional: `entrypoint`, `config`, `modules`
(paths, not dotted names), `outputs` (globs), `progress`, `verdict`.

The `verdict` block comes in exactly ONE of two forms. One-sided:
`{"regex", "group", "direction": "below"|"above", "threshold"}` -- pass iff the
captured number is `<=` / `>=` the threshold. Two-sided: `{"regex", "group",
"target", "tol"}` -- pass iff `|measured - target| <= tol`, so a value BELOW the
target fails exactly as one above it does. Supplying both forms is refused.

Deliberate repeat of the a6_s6 ladder rung:

    python tools/recorded_run.py --spec solves/specs/eigen2d-a6s6.json --force -- python3 temp/sheet-large/host_runs/eigen2d_dense2.py 60 6 6 230 400 1

`--force` is for a deliberate repeat only: without it an already-recorded solve
is skipped, because a second run of the same spec is a no-op, not new evidence.
