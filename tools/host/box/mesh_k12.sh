#!/usr/bin/env bash
# mesh_k12.sh -- the box3d MESH-REFINEMENT point: the 12-cell strip at the
#                production in-plane counts, re-measured with the cell HALVED.
#
# A FIFTH question, not a point on any axis already run:
#   * strip width   -> n_strip varies, n_pml and n_clean held   (width_sweep.sh)
#   * PML thickness -> n_pml varies at strip 12                 (already run)
#   * clearance     -> n_clean varies, strip 12 and n_pml 6     (ny_sweep.sh)
#   * lateral BC    -> the y PML is replaced by walls           (pec_sidewall.sh)
#   * MESH          -> nothing physical moves, h halves         (THIS script)
# Everything physical is held: strip 3.2 mm, y clearance 4.8 mm, PML 1.6 mm,
# air column 7.2 mm, lid 8.8 mm, the same 108 mm line and the same
# 68.5333..104.8000 mm extraction window.  Only the cell changes,
# 2.6667e-4 -> 1.3333e-4 m (--n-sub 12 instead of 6), so EVERY cell count
# doubles:
#     n_strip 24, n_clean 36, n_pml 12, n_air 54, n_sub 12,
#     ny = 2*12 + 24 + 2*36 = 120, nz = 12 + 54 = 66, nx = 12 + 2 + 866 = 880,
#     line 866 cells = 115.4667 mm, stations 36..846 (811 of them), span 108 mm,
#     dt 2.542099826041281e-13 s, warm 4800 + acc 2700 = 7500 steps
#     (the 2400/1350 split of the h/1 run is held, so n_acc*dt is invariant and
#     the tone the builder snaps does not move),
#     total cells 6969600 = 8.000x the 871200 production box.
# This is the ONE rung of the mesh axis: the recorded +6074.9 ppm at 12 cells was
# taken at cell/1, and this run asks whether that excess is the DISCRETISATION
# (the strip edge, the 1.6 mm substrate step, the PML) or the physics, by
# re-measuring the same box with h halved.
#
# THE TRAP IN THE REDUCTION: box_width_verdict.py's --run TAG:N:PATH form is in
# CELLS, so the strip width at this mesh is 24, not the 12 of the h/1 row, and
# n_pml must be STATED (12) because ny alone cannot separate n_pml from n_clean.
# The extraction window is PHYSICAL and therefore identical to the h/1 run:
# --window-mm 68.5333333:104.8 (514..786 stations here, 257..393 cells at
# n_sub 6).  The verdict call below is exactly that form and was proven on a
# synthetic dump of this geometry before this script was written.
#
# COST: 6969600 cells x 7500 steps = 5.2272e10 cell-steps.  The two recorded box3d
# runs put the cost at 4.643e-7 s/cell-step (ctrl12: 871200 cells x 3750 = 3.267e9
# in 1517 s) and 6.313e-7 s/cell-step (pec48: 696960 x 3750 = 2.6136e9 in 1650 s),
# so this run is 5.2272e10 x those = 24270 s (6 h 45 min) .. 33000 s (9 h 10 min).
# NOMINAL below is the pessimistic end, and the wall time is flagged past BUDGET.
# It is ONE run, so there is nothing to shard; the dump is the checkpoint.
#
# Progress: the solve appends to $LOG instead of scribbling over the terminal, so
# watch it live in a second shell with
#     tail -f temp/box_width/mesh_k12.log
# (recorded_run.py relays the child and adds [alive] / [progress] lines; boxstudy
# prints "step n/7500" every 25 steps).  Re-running is cheap: a dump that already
# exists (and is non-empty) is skipped and only re-reduced, so an interrupted run
# resumes where it stopped.
#
# STEP 1 is a smoke GATE, not a run: boxstudy --smoke on the SAME argv builds the
# box through microstrip_wave on a short line with nsteps=1 and writes no dump,
# then checks the resolved (nx, ny, nz, cell, dt, f_target, j_strip) against the
# driver's own arithmetic.  It loops over ALL SEVEN variants in sorted(_GEOM), so
# it also proves the other boxes still resolve -- and it needs the run's
# ny=120 x nz=66 for each of them, which makes it a memory-hungry step: a kill
# here (rc 137) is about memory, not about this geometry.
#
# Usage:  bash tools/host/box/mesh_k12.sh [--dry-run] [--force]
#   --dry-run   print the exact smoke, solve and verdict commands, run nothing
#   --force     re-run even if the dump is already on disk (overwrites it)
# Env:    MESH_OUT    output dir, default temp/box_width

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                          # repository root
OUT="${MESH_OUT:-temp/box_width}"
LOG="$ROOT/$OUT/mesh_k12.log"

usage() {
    printf '%s\n' \
        "usage: bash tools/host/box/mesh_k12.sh [--dry-run] [--force]" \
        "  --dry-run   print the exact commands (smoke + solve + verdict), run nothing" \
        "  --force     re-run even if the dump is already present" \
        "  MESH_OUT    output dir, default temp/box_width"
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

# The one run.  One column per quantity, so the banner, the solve, the extractor
# and the final table all read the same numbers instead of repeating literals.
TAG=base                                # boxstudy variant
W=12                                    # strip cells at the h/1 mesh (3.2 mm)
PML=6                                   # PML cells at the h/1 mesh (1.6 mm)
NC=18                                   # clearance cells at the h/1 mesh (4.8 mm)
NSUB=12                                 # --n-sub: the refinement itself (was 6)
KF=$(( NSUB / 6 ))                      # every count x this (2)
W_CELLS=$(( W * KF ))                   # 24 -- the strip in THIS mesh's cells
NY=$(( 2 * PML * KF + W_CELLS + 2 * NC * KF ))   # 120, boxstudy's own rule
ETAG=k12                                # the extractor row's tag
SPEC="$ROOT/solves/specs/box3d-mesh-k12-nc18.json"
DUMP="$OUT/dump_box_base_sub12.npz"     # what boxstudy derives for --n-sub 12
VERDICT_OUT="$OUT/verdict_mesh_k12.txt"
WIN_MM=68.5333333:104.8                 # PHYSICAL window: identical at h/1 and h/2
NOMINAL=33000                           # pessimistic end of 24270..33000 s
BUDGET=54000                            # flag the wall time above this
NRUN=1

# The extractor prints beta_phase / beta_ph_ls in rad/m, so their ppm-equivalents
# are computed here against the same k0 the tool prints.
K0=122.1413713289
REF_PPM=6074.9                  # h/1 control: strip-12 / n_pml-6 / n_clean-18
REF_BETA_K0=1.00607486          # same control
REF_RMS=2.0411                  # %, same control
REF_ALPHA=1.94113               # Np/m, same control
REF_BETA_PHASE=123.261349       # rad/m, same control (the tool prints rad/m)
REF_BETA_PH_LS=123.253373       # rad/m, same control
REF_PH_PPM=9169.5               # = (123.261349/122.1413713289 - 1)*1e6
REF_PLS_PPM=9104.2              # = (123.253373/122.1413713289 - 1)*1e6

# boxstudy's imports live in the project venv; the other box scripts assumed the
# operator had exported it.  Set it here if it is not already on PYTHONPATH.  The
# compiled kernel (emfit_core) is installed INTO the venv's site-packages by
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
say " box3d MESH REFINEMENT: the same box at h/2 (--n-sub $NSUB)   $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " root    $ROOT"
say " out     $OUT"
say " log     $LOG"
say " run     $TAG  strip $W cells, n_pml $PML, n_clean $NC, --n-sub $NSUB"
say "         NOT a width, PML, clearance or boundary point: every physical"
say "         length is held and only the cell halves (2.6667e-4 -> 1.3333e-4 m)"
say " expected  every count x$KF -> n_strip $W_CELLS, n_clean $(( NC * KF )), n_pml $(( PML * KF )), n_air 54, n_sub $NSUB"
say "           ny = 2*$(( PML * KF )) + $W_CELLS + 2*$(( NC * KF )) = $NY, nz = 12 + 54 = 66, nx = 12 + 2 + 866 = 880"
say "           line 866 cells = 115.4667 mm, stations 36..846 (811), span 108.0000 mm = 2.0995 lambda0"
say "           iy_node 59, j_centre 60, strip cells j 48..71, k_strip 12"
say "           cell 1.3333333333333333e-4 m, dt 2.542099826041281e-13 s"
say "           steps warm 4800 + acc 2700 = 7500, total cells 6969600 = 8.000x 871200"
say " control the SAME box at h/1: +${REF_PPM} ppm (beta_k0 ${REF_BETA_K0}), rms ${REF_RMS} %, alpha ${REF_ALPHA} Np/m"

if [ "$NY" -ne 120 ]; then
    say "[banner] FATAL: ny arithmetic gives $NY, the pre-registered box is 120"
    say "             (n_strip $W_CELLS, n_pml $(( PML * KF )), n_clean $(( NC * KF )))"
    say " STATUS  FAILED (rc 2)"
    exit 2
fi

# --- preflight: fail fast, BEFORE the smoke and the solve --------------------
# recorded_run.py refuses with rc 2 when git is missing, and every solve needs
# python3; discovering either after a 7-hour run has started is a waste of the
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
say "              the smoke gate builds SEVEN variants at ny $NY x nz 66 before"
say "              the solve allocates its first field: keep the machine free"
say "================================================================"

# The solve's argv, minus the dump: the smoke gate runs this SAME argv plus
# --smoke, so the geometry it checks is literally the geometry the solve builds.
BOX_ARGS=(--variant "$TAG" --strip-cells "$W" --n-pml "$PML" --n-clean "$NC" \
          --n-sub "$NSUB")

# TAG:NSTRIP:NPML:PATH -- N is in CELLS (24 here, not 12) and n_pml is STATED
# because ny = 120 is also the n_pml-12 / n_clean-18 box (the extractor derives
# n_clean = (120 - 24 - 24)/2 = 36).  --window-mm is PHYSICAL, so it is the same
# window the h/1 rows were read with.  NO --pec and NO --split-pml: this is the
# absorbing, unsplit production box.
RUNARGS=(--run "$ETAG:$W_CELLS:$(( PML * KF )):$DUMP" --n-sub "$NSUB" \
         --window-mm "$WIN_MM")

# recorded_run.py SKIPS a spec that is already recorded unless it is told
# --force, and a skipped solve leaves the stale dump in place.  This script's
# --force means "deliberately repeat", so it must be forwarded -- otherwise the
# re-run would silently do nothing.  Unquoted below: empty or "--force".
if [ "$FORCE" -eq 1 ]; then RR_FORCE="--force"; else RR_FORCE=""; fi

if [ ! -f "$SPEC" ]; then
    say "[abort] $ETAG: spec missing: $SPEC"
    say " STATUS  FAILED (rc 1)"
    exit 1
fi

if [ "$DRY" -eq 1 ]; then
    say ""
    say "[dry-run] nothing was executed.  STEP 1, the build-only smoke gate:"
    printf '    cd %q\n' "$ROOT"
    printf '    python3 %q %s --smoke\n' "$ROOT/tools/host/box/boxstudy.py" \
        "${BOX_ARGS[*]}"
    say ""
    say "[dry-run] STEP 2, the solve (7 h .. 9 h, writes $DUMP):"
    printf '    python3 %q%s --spec %q -- \\\n' \
        "$ROOT/tools/recorded_run.py" "${RR_FORCE:+ $RR_FORCE}" "$SPEC"
    printf '        python3 %q %s \\\n' "$ROOT/tools/host/box/boxstudy.py" \
        "${BOX_ARGS[*]}"
    printf '        --npz-out %q >>%q 2>&1\n' "$ROOT/$DUMP" "$LOG"
    say ""
    say "[dry-run] STEP 3, the extractor (proven on a synthetic dump of this box):"
    printf '    python3 %q \\\n' "$ROOT/tools/host/box/box_width_verdict.py"
    printf '        --run %q \\\n' "$ETAG:$W_CELLS:$(( PML * KF )):$DUMP"
    printf '        --n-sub %s --window-mm %q \\\n' "$NSUB" "$WIN_MM"
    printf '        --out %q\n' "$ROOT/$VERDICT_OUT"
    say ""
    say "[dry-run] expected geometry   ny $NY = 2*12 + $W_CELLS + 2*36, nz 66 = 12 + 54, nx 880 = 12 + 2 + 866"
    say "[dry-run] expected cost       $NOMINAL s ~ $(( NOMINAL / 3600 )) h $(( NOMINAL % 3600 / 60 )) min (6969600 cells x 7500 steps = 5.2272e10 cell-steps at 4.643e-7..6.313e-7 s/cell-step)"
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

# --- STEP 1: the smoke gate -------------------------------------------------
# Same argv plus --smoke: build-only, no time stepping, no dump.  Its geometry
# checks are the cheapest way to learn that this box resolves as the banner
# above says before paying 7 hours for it.
say ""
say "[smoke  1/3] $ETAG build-only gate: ${BOX_ARGS[*]} --smoke"
t0=$(date +%s)
python3 "$ROOT/tools/host/box/boxstudy.py" "${BOX_ARGS[@]}" --smoke 2>&1 | tee -a "$LOG"
rc=${PIPESTATUS[0]}
el=$(( $(date +%s) - t0 ))
if [ "$rc" -ne 0 ]; then
    say "[abort] $ETAG: the smoke gate exited $rc after ${el} s -- last lines:"
    tail -n 15 "$LOG" 2>/dev/null | sed 's/^/        /' | tee -a "$LOG"
    if [ "$rc" -eq 137 ] || [ "$rc" -eq 134 ]; then
        say "        SIGKILL/SIGABRT here is the build-only pass running out of"
        say "        memory (seven variants at ny $NY x nz 66), not a geometry"
        say "        error: the banner it printed BEFORE the build already carries"
        say "        the numbers to compare against 'expected' above."
    fi
    say " STATUS  FAILED (rc $rc) -- nothing was solved, no dump was written"
    exit "$rc"
fi
say "[smoke  ok  ] $ETAG the build-only gate passed in ${el} s -- every variant"
say "             resolved as pre-registered (ny $NY, nz 66, cell 1.3333e-4 m)"

# --- STEP 2: the solve ------------------------------------------------------
if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ]; then
    say "[skip 2/3] $ETAG --n-sub $NSUB: dump already present ($(wc -c <"$ROOT/$DUMP") bytes), nominal was ${NOMINAL} s -- reducing it only (--force re-runs)"
else
    [ -s "$ROOT/$DUMP" ] && say "[force] $ETAG: existing dump ($(wc -c <"$ROOT/$DUMP") bytes) will be overwritten"
    say ""
    say "[run 2/3] $ETAG strip=$W n_pml=$PML n_clean=$NC --n-sub $NSUB ($(( W_CELLS )) cells, ny=$NY) started $(date -u '+%H:%M:%S') elapsed $(( $(date +%s) - t_all0 )) s eta ~${NOMINAL} s"
    say "          watch it live:  tail -f $OUT/mesh_k12.log"
    t0=$(date +%s)
    # shellcheck disable=SC2086
    python3 "$ROOT/tools/recorded_run.py" $RR_FORCE --spec "$SPEC" -- \
        python3 "$ROOT/tools/host/box/boxstudy.py" "${BOX_ARGS[@]}" \
        --npz-out "$ROOT/$DUMP" >>"$LOG" 2>&1
    rc=$?
    el=$(( $(date +%s) - t0 ))
    if [ "$rc" -ne 0 ]; then
        say "[abort] $ETAG: recorded_run/boxstudy exited $rc after ${el} s -- last lines:"
        tail -n 15 "$LOG" 2>/dev/null | sed 's/^/        /' | tee -a "$LOG"
        fail=$rc
    elif [ ! -s "$ROOT/$DUMP" ]; then
        say "[abort] $ETAG: run finished rc=0 but dump is missing or empty: $ROOT/$DUMP"
        fail=1
    else
        pct=0
        [ "$el" -gt 0 ] && pct=$(( el * 100 / NOMINAL ))
        say "[done 2/3] $ETAG strip=$W n_pml=$PML n_clean=$NC (--n-sub $NSUB) ${el} s (nominal ${NOMINAL} s, ${pct}% of nominal) dump $(wc -c <"$ROOT/$DUMP") bytes"
    fi
fi

# --- STEP 3: the reduction --------------------------------------------------
if [ "$fail" -eq 0 ]; then
    say ""
    say "[reduce 3/3] $ETAG -> $VERDICT_OUT"
    say "             --run $ETAG:$W_CELLS:$(( PML * KF )):$DUMP (strip in CELLS at this mesh)"
    say "             --n-sub $NSUB --window-mm $WIN_MM (physical, same window as h/1)"
    python3 "$ROOT/tools/host/box/box_width_verdict.py" "${RUNARGS[@]}" \
        --out "$ROOT/$VERDICT_OUT" | tee -a "$LOG"
    fail=${PIPESTATUS[0]}
fi

t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " run finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(( t_all / 3600 )) h $(( t_all % 3600 / 60 )) min $(( t_all % 60 )) s)"
if [ -s "$ROOT/$DUMP" ]; then
    say "  ${ETAG}  strip ${W_CELLS} cells (--n-sub ${NSUB}) ny ${NY}  $(wc -c <"$ROOT/$DUMP") bytes  $DUMP"
else
    say "  ${ETAG}  strip ${W_CELLS} cells (--n-sub ${NSUB}) ny ${NY}  MISSING"
fi

if [ -f "$ROOT/$VERDICT_OUT" ]; then
    say ""
    say "  run  | n_strip | n_pml | n_clean | ny  | beta/k0    | ppm vs 1.0 | rms %  | alpha Np/m | beta_phase ppm | beta_ph_ls ppm"
    awk -v k0="$K0" '
        function kv(  i, k, v) {
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k); v = $i; sub(/^[^=]*=/, "", v)
                r[k] = v
            }
        }
        /^RESULT/ { kv(); t = r["tag"]; tags[++n] = t
                    ns[t] = r["n_strip"]; np[t] = r["n_pml"]; nc[t] = r["n_clean"]
                    ny[t] = r["ny"]; bk[t] = r["beta_k0"]; pm[t] = r["ppm"]
                    rm[t] = r["rms_pct"]
                    ph[t] = (r["beta_phase"] + 0.0) > 0 ? (r["beta_phase"] / k0 - 1) * 1e6 : 0 }
        /^DIAG/   { kv(); t = r["tag"]
                    al[t] = r["alpha"]
                    pl[t] = (r["beta_ph_ls"] + 0.0) > 0 ? (r["beta_ph_ls"] / k0 - 1) * 1e6 : 0 }
        END {
            for (i = 1; i <= n; i++) {
                t = tags[i]
                printf "  %-4s | %7s | %5s | %7s | %3s | %10s | %10s | %6s | %10s | %+14.1f | %+.1f\n",
                       t, ns[t], np[t], nc[t], ny[t], bk[t], pm[t], rm[t], al[t], ph[t], pl[t]
            }
        }
    ' "$ROOT/$VERDICT_OUT" | tee -a "$LOG"

    say ""
    awk -v k0="$K0" -v ref="$REF_PPM" -v refph="$REF_PH_PPM" \
        -v refpl="$REF_PLS_PPM" '
        function kv(  i, k, v) {
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k); v = $i; sub(/^[^=]*=/, "", v)
                r[k] = v
            }
        }
        /^RESULT/ { kv(); t = r["tag"]; tags[++n] = t; pm[t] = r["ppm"] + 0
                    ph[t] = (r["beta_phase"] + 0.0) > 0 ? (r["beta_phase"] / k0 - 1) * 1e6 : 0 }
        /^DIAG/   { kv(); t = r["tag"]
                    pl[t] = (r["beta_ph_ls"] + 0.0) > 0 ? (r["beta_ph_ls"] / k0 - 1) * 1e6 : 0 }
        END {
            printf "  DELTA against the h/1 control at the SAME box (nothing physical moved)\n"
            for (i = 1; i <= n; i++) {
                t = tags[i]
                printf "    %-12s %+10.1f ppm -> %+10.1f ppm   delta %+10.1f   dropped %.2f\n", "unit cell", ref, pm[t], pm[t] - ref, ref ? (ref - pm[t]) / ref : 0
                printf "    %-12s %+10.1f ppm -> %+10.1f ppm   delta %+10.1f   dropped %.2f\n", "beta_phase", refph, ph[t], ph[t] - refph, refph ? (refph - ph[t]) / refph : 0
                printf "    %-12s %+10.1f ppm -> %+10.1f ppm   delta %+10.1f   dropped %.2f\n", "beta_ph_ls", refpl, pl[t], pl[t] - refpl, refpl ? (refpl - pl[t]) / refpl : 0
            }
        }
    ' "$ROOT/$VERDICT_OUT" | tee -a "$LOG"
    say "    reading    the 'dropped' fraction is (h/1 - h/2)/h/1 on the SAME box:"
    say "               ~0.75 => the excess scales as h^2 (remaining 0.25: it was"
    say "               the discretisation), ~0.50 => as h (first order, e.g. a"
    say "               staircased strip edge), ~0.00 => not a mesh effect at all"
    say "               (a property of the model or of the solver, not of h)."
    say "  extractor  $VERDICT_OUT"
fi
say ""
say "  control    h/1 strip-12 / n_pml-6 / n_clean-18: +${REF_PPM} ppm (beta_k0 ${REF_BETA_K0}), rms ${REF_RMS} %, alpha ${REF_ALPHA} Np/m (recorded, not re-run)"
say "  nominal    k12 (--n-sub ${NSUB}) = ${NOMINAL} s ~ $(( NOMINAL / 3600 )) h $(( NOMINAL % 3600 / 60 )) min"
if [ "$t_all" -gt "$BUDGET" ] && [ "$fail" -eq 0 ]; then
    say "  NOTE       wall ${t_all} s exceeds the ${BUDGET} s budget -- re-check the machine load"
fi
if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $VERDICT_OUT"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
