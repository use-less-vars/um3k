#!/usr/bin/env bash
# width_sweep.sh -- the box3d PEC-sheet WIDTH sweep: n_strip = 8, 16, 24 y cells.
#
# One recorded solve per width (each into its own dump), then ONE width-aware
# extraction over all three (tools/host/box/box_width_verdict.py).  The 12-cell
# production run is NOT re-run: temp/sheet-large/host_runs/box_verdict.py already
# recorded +6074.9 ppm for it, and that number is the control printed below.
#
# Cost is the box's cell count, which grows as ny grows.  The 12-cell reference
# run took 1517 s; the widths 8 / 16 / 24 have 813120 / 929280 / 1045440 cells
# against its 871200, so the nominal wall times are 1416 / 1618 / 1820 s and the
# whole sweep is 4854 s ~ 81 min.
#
# Progress: each solve appends to $LOG instead of scribbling over the terminal,
# so watch it live in a second shell with
#     tail -f temp/box_width/width_sweep.log
# Re-running is cheap: a width whose dump already exists (and is non-empty) is
# skipped, so an interrupted sweep resumes where it stopped.
#
# Usage:  bash tools/host/box/width_sweep.sh
# Env:    SWEEP_OUT   output dir, default temp/box_width

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"        # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                        # repository root
OUT="${SWEEP_OUT:-temp/box_width}"
LOG="$ROOT/$OUT/width_sweep.log"
mkdir -p "$ROOT/$OUT"
cd "$ROOT" || exit 2          # every path below is relative to the root

WIDTHS=(8 16 24)
NOMINAL=(1416 1618 1820)        # nominal seconds per width (cell-count scaling)
REF12_PPM=6074.9                # recorded 12-cell control, box_verdict.py

say() { printf '%s\n' "$*" | tee -a "$LOG"; }

say "================================================================"
say " box3d strip-width sweep   $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " root    $ROOT"
say " out     $OUT"
say " log     $LOG"
say " widths  ${WIDTHS[*]} cells   (12-cell control, already recorded: +${REF12_PPM} ppm)"
say "================================================================"

RUNARGS=()
fail=0
t_all0=$(date +%s)

for k in "${!WIDTHS[@]}"; do
    W="${WIDTHS[$k]}"
    ETA="${NOMINAL[$k]}"
    SPEC="$ROOT/solves/specs/box3d-stripw-$W.json"
    DUMP="$OUT/dump_box_base_w$W.npz"
    RUNARGS+=(--run "w$W:$W:$DUMP")

    if [ ! -f "$SPEC" ]; then
        say "[abort] n_strip=$W: spec missing: $SPEC"
        fail=1
        break
    fi
    if [ -s "$ROOT/$DUMP" ]; then
        say "[skip k=$((k+1))/${#WIDTHS[@]}] n_strip=$W: dump already present ($(wc -c <"$ROOT/$DUMP") bytes), nominal was ${ETA} s"
        continue
    fi

    say "[run $((k+1))/${#WIDTHS[@]}] n_strip=$W started $(date -u '+%H:%M:%S') elapsed $(( $(date +%s) - t_all0 )) s eta ~${ETA} s"
    t0=$(date +%s)
    python3 "$ROOT/tools/recorded_run.py" --spec "$SPEC" -- \
        python3 "$ROOT/tools/host/box/boxstudy.py" --variant base \
        --strip-cells "$W" --npz-out "$ROOT/$DUMP" >>"$LOG" 2>&1
    rc=$?
    el=$(( $(date +%s) - t0 ))
    if [ "$rc" -ne 0 ]; then
        say "[abort] n_strip=$W: recorded_run/boxstudy exited $rc after ${el} s -- last lines:"
        tail -n 15 "$LOG" 2>/dev/null | sed 's/^/        /' | tee -a "$LOG"
        fail=$rc
        break
    fi
    if [ ! -s "$ROOT/$DUMP" ]; then
        say "[abort] n_strip=$W: run finished rc=0 but dump is missing or empty: $ROOT/$DUMP"
        fail=1
        break
    fi
    pct=0
    [ "$el" -gt 0 ] && pct=$(( el * 100 / ETA ))
    say "[done $((k+1))/${#WIDTHS[@]}] n_strip=$W ${el} s (nominal ${ETA} s, ${pct}% of nominal) dump $(wc -c <"$ROOT/$DUMP") bytes"
done

if [ "$fail" -eq 0 ]; then
    say ""
    say "[verdict] reducing ${#WIDTHS[@]} dumps -> $OUT/verdict.txt"
    python3 "$ROOT/tools/host/box/box_width_verdict.py" "${RUNARGS[@]}" \
        --out "$ROOT/$OUT/verdict.txt" | tee -a "$LOG"
    fail=${PIPESTATUS[0]}
fi

t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " sweep finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(( t_all / 60 )) min $(( t_all % 60 )) s)"
for k in "${!WIDTHS[@]}"; do
    W="${WIDTHS[$k]}"
    DUMP="$OUT/dump_box_base_w$W.npz"
    if [ -s "$ROOT/$DUMP" ]; then
        say "  n_strip=$W  $(wc -c <"$ROOT/$DUMP") bytes  $OUT/dump_box_base_w$W.npz"
    else
        say "  n_strip=$W  MISSING"
    fi
done
if [ -f "$ROOT/$OUT/verdict.txt" ]; then
    grep -E '^(RESULT|SPREAD|versus)' "$ROOT/$OUT/verdict.txt" 2>/dev/null | sed 's/^/  /' | tee -a "$LOG" >/dev/null
    say "  extractor  $OUT/verdict.txt"
fi
say "  control    12-cell production run: +${REF12_PPM} ppm (unchanged, not re-run)"
say "  nominal    8/16/24 = 1416/1618/1820 s; total 4854 s ~ 80.9 min"
if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $OUT/verdict.txt"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
