#!/usr/bin/env bash
# width_sweep.sh -- the box3d sweep over its TWO axes: strip WIDTH and PML THICKNESS.
#
# Width axis (n_pml held at the registered 6): n_strip = 8, 16, 24 y cells.
# PML axis   (strip held at 12 cells):        n_pml  = 12, i.e. twice the layer.
# Four recorded solves, one dump each, then ONE extraction over all of them
# (tools/host/box/box_width_verdict.py, which infers each dump's n_pml from its
# own ny and refuses to pair a thick-PML run with a width run).
#
# WHY the 12-cell reference is not re-run: temp/sheet-large/host_runs/
# box_verdict.py already recorded +6074.9 ppm for strip-12 / n_pml-6.  If a
# strip-12 / n_pml-6 dump (dump_box_base_w12.npz or the production
# dump_box_base.npz) happens to be on disk it is added to the extraction as the
# control tag ctrl12, so the pml-12 point has a same-width reference INSIDE the
# same verdict file; if none is found the sweep says so and carries on -- the
# missing control is not a failure, the recorded +6074.9 ppm stands in its place.
#
# COST: the 12-cell / n_pml-6 production run took 1517 s for 871200 cells
# (nx*ny*nz = 440*60*33).  Cell counts are 813120 / 929280 / 1045440 (widths
# 8/16/24) and 1045440 (strip 12 with n_pml 12 -> ny = 72), so the nominal wall
# times are 1416 / 1618 / 1820 / 1820 s and the whole sweep is 6674 s ~ 111 min
# (flagged below if it exceeds 7200 s = 2 h).
#
# Progress: each solve appends to $LOG instead of scribbling over the terminal,
# so watch it live in a second shell with
#     tail -f temp/box_width/width_sweep.log
# Re-running is cheap: a run whose dump already exists (and is non-empty) is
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

# The four runs, in execution order.  One column per run: strip cells, PML cells,
# spec, dump, extra boxstudy args, nominal seconds.
TAGS=(w8 w16 w24 w12pml12)
STRIPS=(8 16 24 12)
PMLS=(6 6 6 12)
SPECS=(box3d-stripw-8.json box3d-stripw-16.json box3d-stripw-24.json box3d-stripw-12-pml12.json)
DUMPS=(dump_box_base_w8.npz dump_box_base_w16.npz dump_box_base_w24.npz dump_box_base_w12_pml12.npz)
EXTRAS=("" "" "" "--n-pml 12")
NOMINAL=(1416 1618 1820 1820)
NRUN=${#TAGS[@]}

REF12_PPM=6074.9                # recorded strip-12 / n_pml-6 control, box_verdict.py

say() { printf '%s\n' "$*" | tee -a "$LOG"; }

say "================================================================"
say " box3d strip-WIDTH + PML-thickness sweep   $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " root    $ROOT"
say " out     $OUT"
say " log     $LOG"
say " runs    ${TAGS[*]}"
say "         widths 8/16/24 at n_pml 6 (width axis), then strip 12 at n_pml 12"
say "         (PML axis: NOT a width point, never paired with the widths)"
say " control strip-12 / n_pml 6: +${REF12_PPM} ppm (recorded, not re-run)"
say "================================================================"

# --- preflight: fail fast, BEFORE the first solve ----------------------------
# recorded_run.py refuses with rc 2 when git is missing, and every solve needs
# python3; discovering either after a 24-minute run has started is a waste of
# the operator's afternoon.  Everything else here is one-line and guarded, so a
# missing optional tool prints nothing rather than aborting.
missing=""
for tool in python3 git; do
    command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
done
if [ -n "$missing" ]; then
    say "[preflight] FATAL: not on PATH:$missing"
    say "            python3 runs every solve; git is required by"
    say "            tools/recorded_run.py, which refuses with rc 2 without it."
    say "            Nothing was run.  Fix PATH and re-run."
    exit 2
fi
say "  preflight   python3 $(python3 -V 2>&1)   git $(git --version 2>&1)"
MEM="$(awk '/^MemAvailable:/ {printf "%.1f GiB free mem", $2/1048576}' /proc/meminfo 2>/dev/null)"
DISK="$(df -Pk . 2>/dev/null | awk 'NR==2 {printf "%.1f GiB free disk", $4/1048576}')"
say "  machine     nproc $(nproc 2>/dev/null || echo '?')${MEM:+   $MEM}${DISK:+   $DISK}"

RUNARGS=()
fail=0
t_all0=$(date +%s)

for k in $(seq 0 $((NRUN - 1))); do
    TAG="${TAGS[$k]}"
    W="${STRIPS[$k]}"
    PML="${PMLS[$k]}"
    ETA="${NOMINAL[$k]}"
    SPEC="$ROOT/solves/specs/${SPECS[$k]}"
    DUMP="$OUT/${DUMPS[$k]}"
    EXTRA="${EXTRAS[$k]}"
    RUNARGS+=(--run "$TAG:$W:$DUMP")

    if [ ! -f "$SPEC" ]; then
        say "[abort] $TAG: spec missing: $SPEC"
        fail=1
        break
    fi
    if [ -s "$ROOT/$DUMP" ]; then
        say "[skip $((k+1))/$NRUN] $TAG strip=$W n_pml=$PML: dump already present ($(wc -c <"$ROOT/$DUMP") bytes), nominal was ${ETA} s"
        continue
    fi

    say "[run $((k+1))/$NRUN] $TAG strip=$W n_pml=$PML started $(date -u '+%H:%M:%S') elapsed $(( $(date +%s) - t_all0 )) s eta ~${ETA} s"
    t0=$(date +%s)
    # EXTRA is deliberately unquoted: it is either empty or "--n-pml 12".
    # shellcheck disable=SC2086
    python3 "$ROOT/tools/recorded_run.py" --spec "$SPEC" -- \
        python3 "$ROOT/tools/host/box/boxstudy.py" --variant base \
        --strip-cells "$W" $EXTRA --npz-out "$ROOT/$DUMP" >>"$LOG" 2>&1
    rc=$?
    el=$(( $(date +%s) - t0 ))
    if [ "$rc" -ne 0 ]; then
        say "[abort] $TAG: recorded_run/boxstudy exited $rc after ${el} s -- last lines:"
        tail -n 15 "$LOG" 2>/dev/null | sed 's/^/        /' | tee -a "$LOG"
        fail=$rc
        break
    fi
    if [ ! -s "$ROOT/$DUMP" ]; then
        say "[abort] $TAG: run finished rc=0 but dump is missing or empty: $ROOT/$DUMP"
        fail=1
        break
    fi
    pct=0
    [ "$el" -gt 0 ] && pct=$(( el * 100 / ETA ))
    say "[done $((k+1))/$NRUN] $TAG strip=$W n_pml=$PML ${el} s (nominal ${ETA} s, ${pct}% of nominal) dump $(wc -c <"$ROOT/$DUMP") bytes"
done

# --- the optional same-width control ---------------------------------------
CTRL=""
if [ "$fail" -eq 0 ]; then
    for cand in "$OUT/dump_box_base_w12.npz" \
                "temp/sheet-large/host_runs/dump_box_base.npz" \
                "$OUT/dump_box_base.npz"; do
        if [ -s "$ROOT/$cand" ]; then
            CTRL="$cand"
            break
        fi
    done
    if [ -n "$CTRL" ]; then
        RUNARGS+=(--run "ctrl12:12:$CTRL")
        say "[control] strip-12 / n_pml 6 dump found: $CTRL -- added as tag ctrl12"
        say "          (the pml-12 point gets a same-width reference in this file)"
    else
        say "[control] no strip-12 / n_pml 6 dump found (looked for"
        say "          $OUT/dump_box_base_w12.npz, temp/sheet-large/host_runs/dump_box_base.npz,"
        say "          $OUT/dump_box_base.npz) -- NOT a failure: the recorded"
        say "          +${REF12_PPM} ppm control stands in, the width-axis SPREAD is unaffected"
    fi
fi

if [ "$fail" -eq 0 ]; then
    say ""
    say "[verdict] reducing $(( ${#RUNARGS[@]} / 2 )) dumps -> $OUT/verdict.txt"
    python3 "$ROOT/tools/host/box/box_width_verdict.py" "${RUNARGS[@]}" \
        --out "$ROOT/$OUT/verdict.txt" | tee -a "$LOG"
    fail=${PIPESTATUS[0]}
fi

t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " sweep finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(( t_all / 60 )) min $(( t_all % 60 )) s)"
for k in $(seq 0 $((NRUN - 1))); do
    DUMP="$OUT/${DUMPS[$k]}"
    if [ -s "$ROOT/$DUMP" ]; then
        say "  ${TAGS[$k]}  strip ${STRIPS[$k]} n_pml ${PMLS[$k]}  $(wc -c <"$ROOT/$DUMP") bytes  $DUMP"
    else
        say "  ${TAGS[$k]}  strip ${STRIPS[$k]} n_pml ${PMLS[$k]}  MISSING"
    fi
done
[ -n "$CTRL" ] && say "  ctrl12  strip 12 n_pml 6        $CTRL"

if [ -f "$ROOT/$OUT/verdict.txt" ]; then
    say ""
    say "  run         | strip | n_pml | ppm vs 1.0 | rms %    | alpha Np/m"
    awk '
        /^RESULT/ {
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k); v = $i; sub(/^[^=]*=/, "", v)
                r[k] = v
            }
            t = r["tag"]; tags[++n] = t
            ns[t] = r["n_strip"]; np[t] = r["n_pml"]
            pm[t] = r["ppm"]; rm[t] = r["rms_pct"]
        }
        /^DIAG/ {
            t = ""
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k); v = $i; sub(/^[^=]*=/, "", v)
                if (k == "tag") t = v
                if (k == "alpha") al[t] = v
            }
        }
        END {
            for (i = 1; i <= n; i++) {
                t = tags[i]
                printf "  %-11s | %5s | %5s | %10s | %8s | %s\n",
                       t, ns[t], np[t], pm[t], rm[t], al[t]
            }
        }
    ' "$ROOT/$OUT/verdict.txt" | tee -a "$LOG"
    grep -E '^(SPREAD|versus|   group|\[SPREAD\])' "$ROOT/$OUT/verdict.txt" \
        2>/dev/null | sed 's/^/  /' | tee -a "$LOG"
    say "  extractor   $OUT/verdict.txt"
fi
say "  control     12-cell / n_pml-6 production run: +${REF12_PPM} ppm (recorded, not re-run)"
say "  nominal     8/16/24 = 1416/1618/1820 s, 12@pml12 = 1820 s; total 6674 s ~ 111 min"
if [ "$t_all" -gt 7200 ] && [ "$fail" -eq 0 ]; then
    say "  NOTE        wall ${t_all} s exceeds the 7200 s budget -- re-check the machine load"
fi
if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $OUT/verdict.txt"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
