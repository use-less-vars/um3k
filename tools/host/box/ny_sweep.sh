#!/usr/bin/env bash
# ny_sweep.sh -- the box3d sweep over its n_clean (LATERAL CLEARANCE / DOMAIN
#                SIZE) axis, at the registered strip width and PML thickness.
#
# Width axis of the study (n_strip = 8/16/24), the PML axis (n_pml = 12) and this
# one are three DIFFERENT questions and must never be paired with each other:
#   * strip width  -> n_strip varies, n_pml and n_clean held (width_sweep.sh)
#   * PML thickness-> n_pml varies at strip 12                     (already run)
#   * clearance    -> n_clean varies, strip 12 and n_pml 6 held   (THIS script)
# Here n_pml stays 6 and n_strip stays 12, and the clearance cells between the
# strip edge and the PML double: n_clean = 18 (control) -> 24 -> 30, so ny is
# DERIVED by boxstudy's own rule ny = 2*n_pml + n_strip + 2*n_clean = 60/72/84.
# This is the axis that says whether the recorded +6074.9 ppm at 12 cells is the
# lateral domain being too small rather than the strip.
#
# WHY two extra recorded solves and not one: n_clean 24 and 30 are 6 cells apart,
# so together with the nc18 control they show whether the trend is still falling
# at 24 cells or has already plateaued -- one point could not tell those apart.
#
# WHY the nc18 control is not re-run: temp/sheet-large/host_runs/dump_box_base.npz
# is the recorded strip-12 / n_pml-6 / n_clean-18 production dump behind the
# +6074.9 ppm reference.  It is added to the extraction as tag ctrl18, read in
# the TAG:N:NPML:PATH form so its geometry is stated rather than inferred; if no
# such dump is on disk the sweep says so and carries on -- the missing control is
# not a failure (the two new points still form the axis), the recorded
# +6074.9 ppm stands in its place.
#
# COST: the 12-cell / n_pml-6 production run took 1517 s for 871200 cells
# (nx*ny*nz = 440*60*33), i.e. 1.741e-3 s/cell.  nc24 -> ny 72 -> 1045440 cells
# -> 1820 s; nc30 -> ny 84 -> 1219680 cells -> 2124 s; the sweep is 3944 s
# ~ 66 min (flagged below if it exceeds 4800 s = 80 min).
#
# Progress: each solve appends to $LOG instead of scribbling over the terminal,
# so watch it live in a second shell with
#     tail -f temp/box_width/ny_sweep.log
# Re-running is cheap: a run whose dump already exists (and is non-empty) is
# skipped, so an interrupted sweep resumes where it stopped.
#
# Usage:  bash tools/host/box/ny_sweep.sh
# Env:    SWEEP_OUT   output dir, default temp/box_width

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"        # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                        # repository root
OUT="${SWEEP_OUT:-temp/box_width}"
LOG="$ROOT/$OUT/ny_sweep.log"
mkdir -p "$ROOT/$OUT"
cd "$ROOT" || exit 2          # every path below is relative to the root

# The two runs, in execution order.  One column per run: strip cells, PML cells,
# clearance cells, spec, dump, extra boxstudy args, nominal seconds.
TAGS=(nc24 nc30)
STRIPS=(12 12)
PMLS=(6 6)
CLEANS=(24 30)
SPECS=(box3d-stripw-12-nc24.json box3d-stripw-12-nc30.json)
DUMPS=(dump_box_base_nc24.npz dump_box_base_nc30.npz)
EXTRAS=("--n-clean 24" "--n-clean 30")
NOMINAL=(1820 2124)
NRUN=${#TAGS[@]}

REF18_PPM=6074.9                # recorded strip-12 / n_pml-6 / n_clean-18 control

say() { printf '%s\n' "$*" | tee -a "$LOG"; }

say "================================================================"
say " box3d LATERAL-CLEARANCE (n_clean / domain size) sweep   $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " root    $ROOT"
say " out     $OUT"
say " log     $LOG"
say " runs    ${TAGS[*]}   (strip 12, n_pml 6 held; n_clean ${CLEANS[*]})"
say "         ny = 2*n_pml + n_strip + 2*n_clean = $(( 2 * PMLS[0] + STRIPS[0] + 2 * CLEANS[0] )) / $(( 2 * PMLS[1] + STRIPS[1] + 2 * CLEANS[1] ))"
say "         NOT width points and NOT PML points: n_strip and n_pml never move"
say " control strip-12 / n_pml 6 / n_clean 18: +${REF18_PPM} ppm (recorded, not re-run)"
say "================================================================"

# --- preflight: fail fast, BEFORE the first solve ----------------------------
# recorded_run.py refuses with rc 2 when git is missing, and every solve needs
# python3; discovering either after a 30-minute run has started is a waste of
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
    NC="${CLEANS[$k]}"
    ETA="${NOMINAL[$k]}"
    SPEC="$ROOT/solves/specs/${SPECS[$k]}"
    DUMP="$OUT/${DUMPS[$k]}"
    EXTRA="${EXTRAS[$k]}"
    # TAG:NSTRIP:NPML:PATH -- n_pml stated, n_clean derived from ny by the
    # extractor.  From ny alone n_pml and n_clean are indistinguishable (ny = 72
    # is BOTH this n_clean-24 box and the n_pml-12 box), so the old two-number
    # form would silently read one as the other.
    RUNARGS+=(--run "$TAG:$W:$PML:$DUMP")

    if [ ! -f "$SPEC" ]; then
        say "[abort] $TAG: spec missing: $SPEC"
        fail=1
        break
    fi
    if [ -s "$ROOT/$DUMP" ]; then
        say "[skip $((k+1))/$NRUN] $TAG strip=$W n_pml=$PML n_clean=$NC: dump already present ($(wc -c <"$ROOT/$DUMP") bytes), nominal was ${ETA} s"
        continue
    fi

    say "[run $((k+1))/$NRUN] $TAG strip=$W n_pml=$PML n_clean=$NC started $(date -u '+%H:%M:%S') elapsed $(( $(date +%s) - t_all0 )) s eta ~${ETA} s"
    t0=$(date +%s)
    # EXTRA is deliberately unquoted: it is either empty or "--n-clean 24".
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
    say "[done $((k+1))/$NRUN] $TAG strip=$W n_pml=$PML n_clean=$NC ${el} s (nominal ${ETA} s, ${pct}% of nominal) dump $(wc -c <"$ROOT/$DUMP") bytes"
done

# --- the optional same-geometry control ------------------------------------
CTRL=""
if [ "$fail" -eq 0 ]; then
    for cand in "temp/sheet-large/host_runs/dump_box_base.npz" \
                "$OUT/dump_box_base.npz" \
                "$OUT/dump_box_base_w12.npz"; do
        if [ -s "$ROOT/$cand" ]; then
            CTRL="$cand"
            break
        fi
    done
    if [ -n "$CTRL" ]; then
        RUNARGS+=(--run "ctrl18:12:6:$CTRL")
        say "[control] strip-12 / n_pml 6 / n_clean 18 dump found: $CTRL"
        say "          -- added as tag ctrl18 (geometry STATED, not inferred), so"
        say "          the n_clean axis has its +${REF18_PPM} ppm origin in this file"
    else
        say "[control] no strip-12 / n_pml 6 / n_clean 18 dump found (looked for"
        say "          temp/sheet-large/host_runs/dump_box_base.npz,"
        say "          $OUT/dump_box_base.npz, $OUT/dump_box_base_w12.npz)"
        say "          -- NOT a failure: the recorded +${REF18_PPM} ppm control stands in,"
        say "          and nc24 vs nc30 still form the n_clean axis on their own"
    fi
fi

if [ "$fail" -eq 0 ]; then
    say ""
    say "[verdict] reducing $(( ${#RUNARGS[@]} / 2 )) dumps -> $OUT/verdict_ny.txt"
    python3 "$ROOT/tools/host/box/box_width_verdict.py" "${RUNARGS[@]}" \
        --out "$ROOT/$OUT/verdict_ny.txt" | tee -a "$LOG"
    fail=${PIPESTATUS[0]}
fi

t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " sweep finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(( t_all / 60 )) min $(( t_all % 60 )) s)"
for k in $(seq 0 $((NRUN - 1))); do
    DUMP="$OUT/${DUMPS[$k]}"
    if [ -s "$ROOT/$DUMP" ]; then
        say "  ${TAGS[$k]}  strip ${STRIPS[$k]} n_pml ${PMLS[$k]} n_clean ${CLEANS[$k]}  $(wc -c <"$ROOT/$DUMP") bytes  $DUMP"
    else
        say "  ${TAGS[$k]}  strip ${STRIPS[$k]} n_pml ${PMLS[$k]} n_clean ${CLEANS[$k]}  MISSING"
    fi
done
[ -n "$CTRL" ] && say "  ctrl18 strip 12 n_pml 6 n_clean 18       $CTRL"

if [ -f "$ROOT/$OUT/verdict_ny.txt" ]; then
    say ""
    say "  run         | strip | n_pml | n_clean | ny  | ppm vs 1.0 | rms %    | alpha Np/m"
    awk '
        /^RESULT/ {
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k); v = $i; sub(/^[^=]*=/, "", v)
                r[k] = v
            }
            t = r["tag"]; tags[++n] = t
            ns[t] = r["n_strip"]; np[t] = r["n_pml"]; nc[t] = r["n_clean"]
            ny[t] = r["ny"]; pm[t] = r["ppm"]; rm[t] = r["rms_pct"]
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
                printf "  %-11s | %5s | %5s | %7s | %3s | %10s | %8s | %s\n",
                       t, ns[t], np[t], nc[t], ny[t], pm[t], rm[t], al[t]
            }
        }
    ' "$ROOT/$OUT/verdict_ny.txt" | tee -a "$LOG"
    grep -E '^(SPREAD|versus| +tag=|\[SPREAD\])' "$ROOT/$OUT/verdict_ny.txt" \
        2>/dev/null | sed 's/^/  /' | tee -a "$LOG"
    say "  extractor   $OUT/verdict_ny.txt"
fi
say "  control     12-cell / n_pml-6 / n_clean-18 production run: +${REF18_PPM} ppm (recorded, not re-run)"
say "  nominal     nc24 (ny 72) = 1820 s, nc30 (ny 84) = 2124 s; total 3944 s ~ 66 min"
if [ "$t_all" -gt 4800 ] && [ "$fail" -eq 0 ]; then
    say "  NOTE        wall ${t_all} s exceeds the 4800 s budget -- re-check the machine load"
fi
if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $OUT/verdict_ny.txt"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
