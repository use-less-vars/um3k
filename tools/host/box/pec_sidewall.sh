#!/usr/bin/env bash
# pec_sidewall.sh -- the box3d PEC-SIDEWALL run: the lateral y boundary closed
#                   by perfect-electric walls instead of an absorber.
#
# This is a THIRD question, not a point on any sweep already run:
#   * strip width   -> n_strip varies, n_pml and n_clean held   (width_sweep.sh)
#   * PML thickness -> n_pml varies at strip 12                (already run)
#   * clearance     -> n_clean varies, strip 12 and n_pml 6    (ny_sweep.sh)
#   * lateral BC    -> the y PML is REMOVED, strip/nx/nz held  (THIS script)
# n_strip stays 12, n_pml stays 6 (it still governs the x faces), nz stays 33 and
# nx stays 440; boxstudy --pec-walls builds no y layer at all, so the wall stands
# where the layer's inner face did and its own rule gives
#     ny = n_strip + 2*n_clean = 12 + 36 = 48        (the PML box is 60)
# The strip keeps its 18 cells of clearance -- now against a reflector.  A
# reflected lateral wave is physically present and cannot leave, so the measured
# beta/k0 carries a standing-wave term the PML geometry does not have: this run
# bounds the boundary's influence (an upper bound), it does not re-measure the
# width.  Its ppm offset against the PML control at the same in-plane geometry is
# what it reads.
#
# COST: the 12-cell / n_pml-6 PML production run took 1517 s for 871200 cells
# (nx*ny*nz = 440*60*33), i.e. 1.741e-3 s/cell.  PEC -> ny 48 -> 440*48*33 =
# 696960 cells (0.800x) -> 696960*1.741e-3 = 1213 s ~ 20 min; the wall time is
# flagged below if it exceeds 2400 s.  The step count is untouched (warm 2400 +
# acc 1350 = 3750), so the dump is directly comparable to the PML controls.
#
# UNLIKE the sweeps this one dump needs the extractor TOLD it is PEC: ny=48 is
# ALSO the PML box at n_clean=12, and from ny alone the two are indistinguishable.
# So the verdict call carries --pec pec48, which makes box_width_verdict.py use
# ny = n_strip + 2*n_clean, take the clearance from --n-clean (18, its default),
# REFUSE a dump whose y axis disagrees, and keep the row out of every PML SPREAD
# axis.
#
# Progress: the solve appends to $LOG instead of scribbling over the terminal, so
# watch it live in a second shell with
#     tail -f temp/box_width/pec_sidewall.log
# Re-running is cheap: a dump that already exists (and is non-empty) is skipped
# and only re-reduced, so an interrupted run resumes where it stopped.
#
# Usage:  bash tools/host/box/pec_sidewall.sh [--dry-run] [--force]
#   --dry-run   print the exact solve and verdict commands, run nothing
#   --force     re-run even if the dump is already on disk (overwrites it)
# Env:    PEC_OUT     output dir, default temp/box_width

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                          # repository root
OUT="${PEC_OUT:-temp/box_width}"
LOG="$ROOT/$OUT/pec_sidewall.log"

usage() {
    printf '%s\n' \
        "usage: bash tools/host/box/pec_sidewall.sh [--dry-run] [--force]" \
        "  --dry-run   print the exact commands (solve + verdict), run nothing" \
        "  --force     re-run even if the dump is already present" \
        "  PEC_OUT     output dir, default temp/box_width"
}

DRY=0
FORCE=0
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY=1 ;;
        --force)   FORCE=1 ;;
        -h|--help) usage; exit 0 ;;
        *)
            printf '[usage] FATAL: unknown argument: %s\n' "$arg" >&2
            usage >&2
            exit 2
            ;;
    esac
done

mkdir -p "$ROOT/$OUT"
cd "$ROOT" || exit 2          # every path below is relative to the root

# The one run.  One column per quantity, so the banner, the solve and the final
# table all read the same numbers instead of repeating literals.
TAG=pec48
W=12                                    # strip cells, held
PML=6                                   # x-face PML cells, held
NC=18                                   # clearance cells against each y wall
NY=$(( W + 2 * NC ))                    # 48 -- NO 2*n_pml term under --pec-walls
SPEC="$ROOT/solves/specs/box3d-pec-sidewall-nc18.json"
DUMP="$OUT/dump_box_base_pec.npz"
NOMINAL=1213                            # ~20 min at 1.741e-3 s/cell, 696960 cells
BUDGET=2400                             # flag the wall time above this
NRUN=1

REF18_PPM=6074.9                # recorded strip-12 / n_pml-6 / n_clean-18 PML control
REF_ALPHA=1.94113               # Np/m, same control
REF_RMS=2.0411                  # %, same control

# boxstudy's imports live in the project venv; the sweeps assumed the operator
# had exported it.  Set it here if it is not already on PYTHONPATH.  The compiled
# kernel (emfit_core) is installed INTO the venv's site-packages by
# `pip install -e .`, but README's explicit-compiler recipe writes it to
# build/cpp instead, so either directory is enough to make the import work.
PP_ADDED=""
for _PP in "$ROOT/.venv/lib/python3.12/site-packages" "$ROOT/build/cpp"; do
    [ -d "$_PP" ] || continue
    case ":${PYTHONPATH:-}:" in
        *":$_PP:"*) : ;;
        *) PYTHONPATH="$_PP${PYTHONPATH:+:$PYTHONPATH}"
           PP_ADDED="${PP_ADDED:+$PP_ADDED:}$_PP" ;;
    esac
done
if [ -n "$PP_ADDED" ]; then
    export PYTHONPATH
fi

if [ "$DRY" -eq 1 ]; then
    say() { printf '%s\n' "$*"; }
else
    say() { printf '%s\n' "$*" | tee -a "$LOG"; }
fi

say "================================================================"
say " box3d PEC SIDEWALLS (no lateral absorber)             $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " root    $ROOT"
say " out     $OUT"
say " log     $LOG"
say " run     $TAG  strip $W, n_pml $PML (x faces only), n_clean $NC, nz 33, nx 440"
say "         ny = n_strip + 2*n_clean = $NY   (the PML box at this strip is 60)"
say "         NOT a width point, NOT a PML point and NOT a clearance point:"
say "         the lateral PML is REMOVED, every other count is held"
say " control strip-12 / n_pml 6 / n_clean 18 PML run: +${REF18_PPM} ppm, alpha ${REF_ALPHA} Np/m, rms ${REF_RMS} %"

# --- preflight: fail fast, BEFORE the solve ----------------------------------
# recorded_run.py refuses with rc 2 when git is missing, and every solve needs
# python3; discovering either after a 20-minute run has started is a waste of the
# operator's afternoon.
missing=""
for tool in python3 git; do
    command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
done
if [ -n "$missing" ]; then
    if [ "$DRY" -eq 1 ]; then
        # Nothing is executed under --dry-run, so an incomplete PATH must not
        # hide the commands: report it and carry on.
        say "[preflight] WARNING: not on PATH:$missing (dry run: reported, not fatal)"
    else
        say "[preflight] FATAL: not on PATH:$missing"
        say "            python3 runs every solve; git is required by"
        say "            tools/recorded_run.py, which refuses with rc 2 without it."
        say "            Nothing was run.  Fix PATH and re-run."
        exit 2
    fi
fi
GITV="$(command -v git >/dev/null 2>&1 && git --version 2>&1 || echo 'git MISSING')"
say "  preflight   python3 $(python3 -V 2>&1)   ${GITV}"
MEM="$(awk '/^MemAvailable:/ {printf "%.1f GiB free mem", $2/1048576}' /proc/meminfo 2>/dev/null)"
DISK="$(df -Pk . 2>/dev/null | awk 'NR==2 {printf "%.1f GiB free disk", $4/1048576}')"
say "  machine     nproc $(nproc 2>/dev/null || echo '?')${MEM:+   $MEM}${DISK:+   $DISK}"
say "================================================================"

# TAG:NSTRIP:NPML:PATH -- n_pml is stated even though the PEC y relation has no
# n_pml term (the x faces still use it), so the geometry is stated, not inferred.
# --pec pec48 marks the row so the extractor uses ny = n_strip + 2*n_clean and
# takes the clearance from --n-clean (18, its default) instead of deriving it.
RUNARGS=(--run "$TAG:$W:$PML:$DUMP" --pec "$TAG")
VERDICT_OUT="$OUT/verdict_pec_sidewall.txt"

# recorded_run.py SKIPS a spec that is already recorded unless it is told
# --force, and a skipped solve leaves the stale dump in place.  This script's
# --force means "deliberately repeat", so it must be forwarded -- otherwise the
# re-run would silently do nothing.  Unquoted below: empty or "--force".
if [ "$FORCE" -eq 1 ]; then RR_FORCE="--force"; else RR_FORCE=""; fi

if [ ! -f "$SPEC" ]; then
    say "[abort] $TAG: spec missing: $SPEC"
    say " STATUS  FAILED (rc 1)"
    exit 1
fi

if [ "$DRY" -eq 1 ]; then
    say ""
    say "[dry-run] nothing was executed.  The solve WOULD be:"
    printf '    cd %q\n' "$ROOT"
    printf '    python3 %q%s --spec %q -- \\\n' \
        "$ROOT/tools/recorded_run.py" "${RR_FORCE:+ $RR_FORCE}" "$SPEC"
    printf '        python3 %q --variant base \\\n' "$ROOT/tools/host/box/boxstudy.py"
    printf '        --strip-cells %s --n-pml %s --n-clean %s \\\n' "$W" "$PML" "$NC"
    printf '        --pec-walls --npz-out %q >>%q 2>&1\n' "$ROOT/$DUMP" "$LOG"
    say ""
    say "[dry-run] then the extractor:"
    printf '    python3 %q \\\n' "$ROOT/tools/host/box/box_width_verdict.py"
    printf '        --run %q --pec %q \\\n' "$TAG:$W:$PML:$DUMP" "$TAG"
    printf '        --out %q\n' "$ROOT/$VERDICT_OUT"
    say ""
    say "[dry-run] expected geometry   ny $NY = $W + 2*$NC   (PML box: 60)"
    say "[dry-run] expected cost       $NOMINAL s ~ $(( NOMINAL / 60 )) min (696960 cells at 1.741e-3 s/cell = 0.800x the 1517 s PML control)"
    say "[dry-run] budget flag         $BUDGET s"
    if [ -s "$ROOT/$DUMP" ]; then
        if [ "$FORCE" -eq 1 ]; then
            say "[dry-run] dump on disk        $(wc -c <"$ROOT/$DUMP") bytes -- --force given, so it WOULD be re-run"
        else
            say "[dry-run] dump on disk        $(wc -c <"$ROOT/$DUMP") bytes -- the solve WOULD be skipped and only re-reduced"
        fi
    else
        say "[dry-run] dump on disk        none -- the solve WOULD run"
    fi
    say "================================================================"
    say " STATUS  ok (dry run -- nothing run)"
    exit 0
fi

fail=0
t_all0=$(date +%s)

if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ]; then
    say "[skip 1/$NRUN] $TAG strip=$W n_pml=$PML n_clean=$NC: dump already present ($(wc -c <"$ROOT/$DUMP") bytes), nominal was ${NOMINAL} s -- reducing it only (--force re-runs)"
else
    [ -s "$ROOT/$DUMP" ] && say "[force] $TAG: existing dump ($(wc -c <"$ROOT/$DUMP") bytes) will be overwritten"
    say "[run 1/$NRUN] $TAG strip=$W n_pml=$PML n_clean=$NC ny=$NY --pec-walls started $(date -u '+%H:%M:%S') elapsed $(( $(date +%s) - t_all0 )) s eta ~${NOMINAL} s"
    t0=$(date +%s)
    # shellcheck disable=SC2086
    python3 "$ROOT/tools/recorded_run.py" $RR_FORCE --spec "$SPEC" -- \
        python3 "$ROOT/tools/host/box/boxstudy.py" --variant base \
        --strip-cells "$W" --n-pml "$PML" --n-clean "$NC" \
        --pec-walls --npz-out "$ROOT/$DUMP" >>"$LOG" 2>&1
    rc=$?
    el=$(( $(date +%s) - t0 ))
    if [ "$rc" -ne 0 ]; then
        say "[abort] $TAG: recorded_run/boxstudy exited $rc after ${el} s -- last lines:"
        tail -n 15 "$LOG" 2>/dev/null | sed 's/^/        /' | tee -a "$LOG"
        fail=$rc
    elif [ ! -s "$ROOT/$DUMP" ]; then
        say "[abort] $TAG: run finished rc=0 but dump is missing or empty: $ROOT/$DUMP"
        fail=1
    else
        pct=0
        [ "$el" -gt 0 ] && pct=$(( el * 100 / NOMINAL ))
        say "[done 1/$NRUN] $TAG strip=$W n_pml=$PML n_clean=$NC ${el} s (nominal ${NOMINAL} s, ${pct}% of nominal) dump $(wc -c <"$ROOT/$DUMP") bytes"
    fi
fi

if [ "$fail" -eq 0 ]; then
    say ""
    say "[verdict] reducing 1 dump -> $VERDICT_OUT"
    say "          PEC row: n_clean from --n-clean, ny = n_strip + 2*n_clean, kept out of"
    say "          every PML SPREAD axis (not comparable to a PML clearance)"
    python3 "$ROOT/tools/host/box/box_width_verdict.py" "${RUNARGS[@]}" \
        --out "$ROOT/$VERDICT_OUT" | tee -a "$LOG"
    fail=${PIPESTATUS[0]}
fi

t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " run finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(( t_all / 60 )) min $(( t_all % 60 )) s)"
if [ -s "$ROOT/$DUMP" ]; then
    say "  ${TAG}  strip ${W} n_pml ${PML} n_clean ${NC} ny ${NY}  $(wc -c <"$ROOT/$DUMP") bytes  $DUMP"
else
    say "  ${TAG}  strip ${W} n_pml ${PML} n_clean ${NC} ny ${NY}  MISSING"
fi

if [ -f "$ROOT/$VERDICT_OUT" ]; then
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
    ' "$ROOT/$VERDICT_OUT" | tee -a "$LOG"
    say "  extractor   $VERDICT_OUT"
fi
say "  control     12-cell / n_pml-6 / n_clean-18 PML run: +${REF18_PPM} ppm, alpha ${REF_ALPHA} Np/m, rms ${REF_RMS} % (recorded, not re-run)"
say "  nominal     pec48 (ny 48) = ${NOMINAL} s ~ $(( NOMINAL / 60 )) min"
if [ "$t_all" -gt "$BUDGET" ] && [ "$fail" -eq 0 ]; then
    say "  NOTE        wall ${t_all} s exceeds the ${BUDGET} s budget -- re-check the machine load"
fi
if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $VERDICT_OUT"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
