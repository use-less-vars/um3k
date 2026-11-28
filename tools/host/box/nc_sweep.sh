#!/usr/bin/env bash
# =============================================================================
# nc_sweep.sh -- RESTARTABLE box3d LATERAL-CLEARANCE (n_clean) sweep
# =============================================================================
#
# WHAT IT RUNS.  Verbatim shape of the recorded command in
# temp/box_width/ny_sweep.log:15 (written by tools/host/box/ny_sweep.sh):
#
#   python3 tools/recorded_run.py --spec <SPEC.json> -- \
#       python3 tools/host/box/boxstudy.py --variant base --strip-cells 12 \
#               --n-clean <N> --npz-out temp/box_width/dump_box_base_nc<N>.npz
#
# Nothing else moves.  --variant base fixes eps_r = 1.0 (no flag is passed, and
# the real command passes none either), n_pml stays at the variant's registered
# 6 (the real command passes no --n-pml), nz stays 33 (n_sub 6 + n_air 27 +
# n_top 0) and nx stays 440 (n_pml 6 + n_ref 1 + n_line 433, base's registered
# n_line, unchanged by --n-clean).  Only n_clean changes, and boxstudy derives
# the y size itself:
#
#   ny = 2*n_pml + n_strip + 2*n_clean = 12 + 12 + 2*n_clean
#
# so ONE clearance cell = 0.26666667 mm of clearance per side and TWO cells of
# ny.  Clearance is quoted in mm below because that is the question being
# asked; the sweep itself only ever deals in whole cells.
#
# WHY THIS AXIS.  The recorded clearance anchors, all at strip 12 / n_pml 6
# (flux-weighted beta/k0, temp/box_width/verdict_ny.txt and verdict_nc36.txt):
#
#   n_clean 18 =  4.800 mm   +6074.9 ppm
#   n_clean 24 =  6.400 mm   +1859.3 ppm
#   n_clean 30 =  8.000 mm    +653.4 ppm
#   n_clean 36 =  9.600 mm    +392.2 ppm
#
# The excess falls steeply but has not reached 0 by 9.6 mm; between 30 and 36
# cells it only halves.  Two readings fit that: (a) the excess decays to 0 and
# 36 cells was still on the tail, or (b) it decays onto a residue (the working
# projection puts a ~+188 ppm floor under it, and ~238 ppm at 12 mm clearance
# against a 50 ppm target).  Three more points -- 12, 16 and 20 mm -- separate
# those: (a) keeps falling by orders of magnitude, (b) flattens onto the floor.
# Not run here: 25.6 mm (n_clean 96), which is in CLEANS but commented out
# below because it costs ~1.7 h and adds little to that discrimination.
#
# COST.  cells = nx*ny*nz = 440*ny*33, and the measured machine rate at this
# nx/nz and 3750 steps is 1.53e-3 .. 2.28e-3 s/cell (7 measured runs, median
# 1.95e-3).  This script projects with the median and prints the band with it:
#
#   n_clean 45  12.0 mm  ny 114  1,655,280 cells  ~3228 s (54 min)  dump ~143 MiB
#   n_clean 60  16.0 mm  ny 144  2,090,880 cells  ~4077 s (68 min)  dump ~180 MiB
#   n_clean 75  20.0 mm  ny 174  2,526,480 cells  ~4927 s (82 min)  dump ~218 MiB
#   n_clean 96  25.6 mm  ny 216  3,136,320 cells  ~6116 s (102 min) dump ~271 MiB
#
# The three active points total ~12,232 s ~ 3.4 h (fast rate 2.7 h, slow rate
# 4.0 h).  NO RUN AT ny > 96 HAS EVER BEEN MEASURED: the projection is linear
# in cells and is NOT validated -- treat the first finished run as the new
# calibration (the script prints projected vs actual on every run).
#
# RESTARTABILITY.  A point is DONE when BOTH its dump is non-empty AND its
# marker file exists (markers/<name>.done).  Re-running the script therefore
# resumes: everything finished is skipped with SKIP (done) and costs nothing.
# A dump without a marker (interrupted between the two writes, or a marker
# deleted) is ADOPTED rather than re-run -- a dump only appears when boxstudy
# wrote it at the end of a run, and re-running costs an hour.  Delete the dump
# to force a real re-run.
#
# Usage:
#   bash tools/host/box/nc_sweep.sh --plan     # print, run nothing
#   bash tools/host/box/nc_sweep.sh            # run / resume
#   nohup bash tools/host/box/nc_sweep.sh > temp/box_width/host_sweep/nohup.out 2>&1 &
#
# Files (all under temp/box_width/host_sweep unless stated):
#   specs/box3d-stripw-12-nc<N>.json   generated here, idempotent, one per point
#                                   (recorded_run.py refuses to start without one)
#   logs/<name>.log                 full child stdout/stderr of that run
#   logs/<name>.quicklook.txt       nc_quicklook.py output for that dump
#   markers/<name>.done             the done marker (name, wall, rc, bytes)
#   sweep_status.txt                ONE line per finished run (appended)
#   sweep.log                       this script's own narrative
#   sweep.pid                       PID to stop (see README)
#   ../dump_box_base_nc<N>.npz      the dumps themselves
#
# Progress: each solve's output is appended to logs/<name>.log, and this script
# renders ONE line from it -- the solver's own
#     step 1275/3750  34.00%  elapsed 640.1 s  eta 1250 s
# line, rewritten in place with a bar when stdout is a terminal, or printed
# once every 60 s when it is not (nohup).  If no such line has appeared yet the
# bar is driven by wall time against the projection and is labelled ESTIMATE.
#
# Stop: Ctrl-C in the foreground, or (nohup) kill -TERM "$(cat sweep.pid)".
# Either way the solve and its recorded_run wrapper are killed, nothing is
# marked done, and re-issuing the same command resumes at that point.
#
# A point that exits non-zero ABORTS the sweep (a bad spec, a missing tool or
# an OOM is systematic, not point-specific).  The failed point gets a status
# line but no marker, so re-running retries it.
# =============================================================================

set -uo pipefail

SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"     # tools/host/box
ROOT="$(cd "$SELF/../../.." && pwd)"                     # repository root
HERE="$ROOT/temp/box_width/host_sweep"                   # specs/logs/markers stay here
OUT="$ROOT/temp/box_width"                               # dumps live with the old ones
SPECS="$HERE/specs"
LOGDIR="$HERE/logs"
MARK="$HERE/markers"
STATUS="$HERE/sweep_status.txt"
LOG="$HERE/sweep.log"
PIDFILE="$HERE/sweep.pid"
QUICKLOOK="$ROOT/tools/host/box/nc_quicklook.py"

# --- the fixed part of the solve ---------------------------------------------
VARIANT=base
STRIP=12                 # n_strip: the registered 12-cell PEC sheet
NPML=6                   # boxstudy's registered n_pml for base; NOT passed on
                         # the command line, exactly like the real command
NX=440
NZ=33
CELL_MM=0.2666666667     # cell = 2.6666667e-4 m, in mm
S_PER_CELL=1.95e-3       # nominal s/cell (median of 7 measured runs)
S_PER_CELL_FAST=1.53e-3  # best measured run
S_PER_CELL_SLOW=2.28e-3  # worst measured run
BYTES_PER_CELL=90.5      # measured on the nc24 and nc30 dumps
POLL=2                   # seconds between log polls
PROGRESS_EVERY=60        # seconds between progress prints when not a terminal

# --- the sweep: clearance cells, ONE PER LINE --------------------------------
# The only knob that moves.  Strip 12 and n_pml 6 are held, so this stays the
# clearance axis and never becomes a width or PML point.  Order is cheapest
# first: the first point calibrates the rate for the rest, and every finished
# point is an answer even if the later ones are never run.
CLEANS=(
    45      # 12.0 mm  ny 114  1,655,280 cells  ~3228 s  ~143 MiB
    60      # 16.0 mm  ny 144  2,090,880 cells  ~4077 s  ~180 MiB
    75      # 20.0 mm  ny 174  2,526,480 cells  ~4927 s  ~218 MiB
#   96      # 25.6 mm  ny 216  3,136,320 cells  ~6116 s  ~271 MiB  -- OFF: adds
#           # ~1.7 h and little discrimination to the floor-vs-decay question;
#           # uncomment to run it (it skips nothing, it is simply extra)
)
NRUN=${#CLEANS[@]}

# boxstudy's imports live in the project venv; the sweeps assumed the operator
# had exported it.  Set it here if it is not already on PYTHONPATH.  The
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

# --- modes --------------------------------------------------------------------
PLAN=0
case "${1:-}" in
    --plan|-n) PLAN=1 ;;
    ""|--run)  ;;
    *) printf 'usage: %s [--plan]\n' "$0" >&2; exit 2 ;;
esac
if [ "$PLAN" -eq 1 ]; then
    LOG=/dev/null                       # plan mode writes NOTHING
fi

say() { printf '%s\n' "$*" | tee -a "$LOG"; }

cells_of() { echo $(( NX * (2 * NPML + STRIP + 2 * "$1") * NZ )); }
secs_of()  { awk -v c="$1" -v r="$2" 'BEGIN { printf "%d", c * r + 0.5 }'; }
mm_of()    { awk -v n="$1" -v c="$CELL_MM" 'BEGIN { printf "%.4f", n * c }'; }
mb_of()    { awk -v c="$1" -v b="$BYTES_PER_CELL" 'BEGIN { printf "%.0f", c * b / 1048576 }'; }
hms()      { awk -v s="$1" 'BEGIN { printf "%d min %02d s", int(s / 60), s % 60 }'; }

# --- preflight (run mode only): fail fast, BEFORE the first hour -------------
if [ "$PLAN" -eq 0 ]; then
    mkdir -p "$SPECS" "$LOGDIR" "$MARK" || exit 2
    printf '%s\n' "$$" > "$PIDFILE"
fi
trap 'rm -f "$PIDFILE"' EXIT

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
if [ ! -f "$ROOT/tools/recorded_run.py" ] || [ ! -f "$ROOT/tools/host/box/boxstudy.py" ]; then
    say "[preflight] FATAL: tools/recorded_run.py or tools/host/box/boxstudy.py missing under $ROOT"
    say "            Nothing was run."
    exit 2
fi

say "================================================================"
say " box3d LATERAL-CLEARANCE (n_clean) sweep -- $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " mode    $([ "$PLAN" -eq 1 ] && echo 'PLAN ONLY -- nothing is executed' || echo 'RUN')"
say " root    $ROOT"
say " pythonpath  ${PP_ADDED:-not touched (already on PYTHONPATH, or no .venv/build/cpp to add)}"
say " dumps   $OUT/dump_box_base_nc<N>.npz"
say " points  n_clean ${CLEANS[*]}   (strip $STRIP, n_pml $NPML held)"
say "         ny = 2*$NPML + $STRIP + 2*n_clean -> $(for nc in "${CLEANS[@]}"; do printf '%d ' $(( 2 * NPML + STRIP + 2 * nc )); done)"
say "         NOT width points and NOT PML points: n_strip and n_pml never move"
say " rate    nominal $S_PER_CELL s/cell (measured band $S_PER_CELL_FAST .. $S_PER_CELL_SLOW)"
say "================================================================"
if [ "$PLAN" -eq 0 ]; then
    MEM="$(awk '/^MemAvailable:/ {printf "%.1f GiB free mem", $2/1048576}' /proc/meminfo 2>/dev/null)"
    DISK="$(df -Pk "$OUT" 2>/dev/null | awk 'NR==2 {printf "%.1f GiB free disk", $4/1048576}')"
    say "  preflight   python3 $(python3 -V 2>&1)   git $(git --version 2>&1)"
    say "  machine     nproc $(nproc 2>/dev/null || echo '?')${MEM:+   $MEM}${DISK:+   $DISK}"
fi

# --- per-point spec JSON ------------------------------------------------------
# recorded_run.py requires slug/family/question/gate/on_pass/on_fail and refuses
# to launch without them, so the spec is generated here rather than checked for.
# Idempotent: rewritten only when its content changes, and written to a temp
# name then mv'd, so a killed sweep never leaves half a JSON behind.
write_spec() {
    local nc="$1" ny="$2" clr="$3" path="$4" tmp
    tmp="$path.tmp.$$"
    cat > "$tmp" <<JSON
{
  "slug": "stripw-$STRIP-nc$nc",
  "family": "box3d",
  "question": "boxstudy variant base at the 12-cell PEC sheet (n_strip = 12, n_pml held at the registered 6) with the lateral clearance set to $nc cells = $clr mm per side: ny is DERIVED = 2*6 + 12 + 2*$nc = $ny, while nx stays 440, nz stays 33 and eps_r = 1.0. Clearance-axis point of tools/host/box/nc_sweep.sh. The recorded anchors at this strip and n_pml are +6074.9 ppm at n_clean 18 (4.800 mm), +1859.3 at 24 (6.400 mm), +653.4 at 30 (8.000 mm) and +392.2 at 36 (9.600 mm), so the excess falls steeply but has not reached 0 by 9.6 mm. This point asks which live reading the axis follows: the excess keeps decaying towards 0 (the domain was still too small at 36 cells), or it settles on a residue of order +188 ppm (a floor clearance cannot remove).",
  "gate": {
    "metric": "beta_k0",
    "target": 1.0,
    "tol": 0.001,
    "kind": "abs"
  },
  "on_pass": "beta/k0 = 1.0 within 1000 ppm at $clr mm clearance: the excess seen at 18 clearance cells was the lateral domain being too small, and it continues to fall with clearance.",
  "on_fail": "beta/k0 misses 1.0 by more than 1000 ppm at $clr mm clearance: the excess has stopped falling, or is not a clearance effect at all. The ppm VALUE is what the sweep reads, not this gate: a floor of ~+188 ppm would FAIL here and is a perfectly good answer. NOT by itself evidence against the run.",
  "config": {
    "variant": "$VARIANT",
    "strip_cells": $STRIP,
    "n_pml": $NPML,
    "n_clean": $nc,
    "ny": $ny,
    "nz": $NZ,
    "eps_r": 1.0,
    "warm": 2400,
    "acc": 1350
  },
  "modules": [
    "tools/host/box/boxstudy.py",
    "tools/host/box/trackA_energy.py",
    "tools/host/box/box_width_verdict.py"
  ],
  "outputs": [
    "temp/box_width/dump_box_${VARIANT}_nc$nc.npz"
  ],
  "progress": {
    "regex": "^step [0-9]+/3750 "
  }
}
JSON
    if [ -f "$path" ] && cmp -s "$tmp" "$path"; then
        rm -f "$tmp"
    else
        mv "$tmp" "$path"
    fi
}

# --- live progress ------------------------------------------------------------
# The child's own line is the only trustworthy clock:
#   step 1275/3750  34.00%  elapsed 640.1 s  eta 1250 s
# recorded_run.py also relays a throttled "[progress] step 1275/3750" (every
# 10 s) and an "[alive] Ns" heartbeat; those give the step count but no clock.
# Output is tab separated: have <TAB> pct <TAB> n/total <TAB> elapsed <TAB> eta
progress_fields() {
    awk '
        /^\[progress\] step [0-9]+\/3750/ { sub(/^\[progress\] /, ""); last = $0; raw = 0; have = 1; next }
        /^step [0-9]+\/3750/              { last = $0; raw = 1; have = 1 }
        END {
            if (!have) { printf "0\t?\t?\t?\t?\n"; exit }
            split(last, f, " ")
            n = f[2]; pct = f[3]; gsub(/%/, "", pct)
            if (pct == "") pct = "?"
            if (raw) printf "1\t%s\t%s\t%s %s\t%s %s\n", pct, n, f[5], f[6], f[8], f[9]
            else     printf "1\t%s\t%s\t?\t?\n", pct, n
        }' "$1" 2>/dev/null
}
bar() {          # bar <pct 0..100> <width>
    local p="$1" w="$2" f i s=""
    [ "$p" -lt 0 ] 2>/dev/null && p=0
    [ "$p" -gt 100 ] 2>/dev/null && p=100
    f=$(( p * w / 100 ))
    for (( i = 0; i < w; i++ )); do
        if [ "$i" -lt "$f" ]; then s="$s#"; else s="$s."; fi
    done
    printf '%s' "$s"
}

LASTSHOW=0
render_progress() {   # render_progress <name> <eta_nominal> <t0>
    local name="$1" eta="$2" t0="$3"
    local have pct n el et now wall left pctnum est line
    IFS=$'\t' read -r have pct n el et < <(progress_fields "$RUNLOG")
    now=$(date +%s)
    wall=$(( now - t0 ))
    est=""
    if [ "$have" = "1" ] && [ "$et" != "?" ] && [ "$el" != "?" ]; then
        pctnum="${pct%%.*}"; [ -z "$pctnum" ] && pctnum=0
        el="${el% s}"; et="${et% s}"
        line="step $n"
    else
        # No solver line yet (start-up, imports, spec check): drive the bar from
        # wall time against the projection and LABEL it, so a projected number is
        # never mistaken for a measured one.
        est="ESTIMATE "
        pctnum=$(( eta > 0 ? wall * 100 / eta : 0 ))
        [ "$pctnum" -gt 99 ] && pctnum=99
        el="$wall"
        left=$(( eta - wall )); [ "$left" -lt 0 ] && left=0
        et="$left"
        line="?/3750"
    fi
    if [ -t 1 ]; then
        printf '\r  %-6s [%s] %3d%%  %-12s elapsed %6s s  eta %6s s %s   ' \
            "$name" "$(bar "$pctnum" 20)" "$pctnum" "$line" "$el" "$et" "$est"
    else
        # nohup: a CR line would be one ever-growing line in nohup.out, so print
        # a plain line every PROGRESS_EVERY seconds instead.
        if [ $(( now - LASTSHOW )) -ge "$PROGRESS_EVERY" ] || [ "$LASTSHOW" -eq 0 ]; then
            printf '  %-6s [%s] %3d%%  %-12s elapsed %6s s  eta %6s s %s\n' \
                "$name" "$(bar "$pctnum" 20)" "$pctnum" "$line" "$el" "$et" "$est"
            LASTSHOW=$now
        fi
    fi
}

# --- interruption -------------------------------------------------------------
CHILD=""
RUNLOG=""
on_signal() {
    trap '' INT TERM
    printf '\n'
    say "[interrupt] signal received -- stopping the solve"
    if [ -n "$CHILD" ] && kill -0 "$CHILD" 2>/dev/null; then
        kill -TERM "$CHILD" 2>/dev/null
        for _ in 1 2 3 4 5 6; do
            kill -0 "$CHILD" 2>/dev/null || break
            sleep 1
        done
        kill -0 "$CHILD" 2>/dev/null && kill -KILL "$CHILD" 2>/dev/null
    fi
    say "            nothing was marked done"
    say "            interrupted, rerun the same command to resume"
    exit 130
}
trap on_signal INT TERM

# --- one finished point: status line, marker, quicklook -----------------------
record_result() {   # <name> <nc> <clr> <cells> <wall> <rc> <bytes> <dump>
    local name="$1" nc="$2" clr="$3" cells="$4" wall="$5" rc="$6" bytes="$7" dump="$8"
    local qlog="$LOGDIR/$name.quicklook.txt"
    if [ ! -f "$STATUS" ]; then
        printf '# finished(UTC)        name   clearance_mm  cells      wall_s  rc     dump_bytes  dump\n' >> "$STATUS"
    fi
    printf '%s  %-6s  %12s  %9s  %6s  %-5s  %10s  %s\n' \
        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$name" "$clr" "$cells" "$wall" "$rc" "$bytes" \
        "${dump#"$ROOT"/}" >> "$STATUS"
    if [ "$rc" != "0" ]; then
        say "  status      NOT marked done (rc $rc) -- re-running retries this point"
        return 0
    fi
    printf 'name=%s n_clean=%s clearance_mm=%s cells=%s wall_s=%s rc=%s dump_bytes=%s finished=%s\n' \
        "$name" "$nc" "$clr" "$cells" "$wall" "$rc" "$bytes" \
        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" > "$MARK/$name.done"
    say "  marker      ${MARK#"$ROOT"/}/$name.done"
    if [ -f "$QUICKLOOK" ] && [ "$bytes" -gt 0 ]; then
        if python3 "$QUICKLOOK" "$dump" > "$qlog" 2>&1; then
            say "  quicklook   $(cat "$qlog")"
        else
            say "  quicklook   FAILED -- $(tail -n 2 "$qlog" | tr '\n' ' ')"
        fi
    else
        say "  quicklook   SKIP (no nc_quicklook.py or no dump)"
    fi
}

# --- the sweep ---------------------------------------------------------------
fail=0
t_all0=$(date +%s)
pending=0
for k in $(seq 0 $(( NRUN - 1 ))); do
    NC="${CLEANS[$k]}"
    name="nc$NC"
    ny=$(( 2 * NPML + STRIP + 2 * NC ))
    clr=$(mm_of "$NC")
    cells=$(cells_of "$NC")
    eta=$(secs_of "$cells" "$S_PER_CELL")
    eta_lo=$(secs_of "$cells" "$S_PER_CELL_FAST")
    eta_hi=$(secs_of "$cells" "$S_PER_CELL_SLOW")
    mb=$(mb_of "$cells")
    spec="$SPECS/box3d-stripw-$STRIP-$name.json"
    dump="$OUT/dump_box_${VARIANT}_$name.npz"
    mark="$MARK/$name.done"
    RUNLOG="$LOGDIR/$name.log"

    if [ -s "$dump" ] && [ -f "$mark" ]; then
        say "[skip] $name  n_clean $NC  clearance $clr mm: SKIP (done) -- dump $(wc -c <"$dump") bytes, marker present"
        continue
    fi
    if [ -s "$dump" ]; then
        # A dump only exists once boxstudy wrote it at the end of a run, so this
        # is a finished solve whose marker was lost.  Adopt it: re-running would
        # cost an hour to reproduce something already on disk.
        bytes=$(wc -c <"$dump")
        say "[adopt] $name  n_clean $NC  clearance $clr mm: dump present ($bytes bytes) but NO marker"
        say "        adopting it as done instead of spending another ~$eta s; delete $dump to force a re-run"
        if [ "$PLAN" -eq 1 ]; then
            continue
        fi
        record_result "$name" "$NC" "$clr" "$cells" "?" "0" "$bytes" "$dump"
        continue
    fi
    pending=$(( pending + 1 ))

    say "[$([ "$PLAN" -eq 1 ] && echo plan || echo "run $(( k + 1 ))/$NRUN")] $name  n_clean $NC  clearance $clr mm"
    say "        ny      $ny = 2*$NPML + $STRIP + 2*$NC"
    say "        cells   $cells = $NX*$ny*$NZ   dump ~$mb MiB   projected $eta s ($(hms "$eta"))  band $eta_lo .. $eta_hi s"
    say "        spec    temp/box_width/host_sweep/specs/box3d-stripw-$STRIP-$name.json$([ -f "$spec" ] && echo ' (exists)' || echo ' (written at run time)')"
    say "        dump    temp/box_width/dump_box_${VARIANT}_$name.npz"
    say "        cmd     python3 $ROOT/tools/recorded_run.py --spec $spec -- python3 $ROOT/tools/host/box/boxstudy.py --variant $VARIANT --strip-cells $STRIP --n-clean $NC --npz-out $dump"

    if [ "$PLAN" -eq 1 ]; then
        continue
    fi

    write_spec "$NC" "$ny" "$clr" "$spec"
    if [ ! -f "$spec" ]; then
        say "[abort] $name: could not write spec $spec"
        fail=1
        break
    fi

    : > "$RUNLOG"
    LASTSHOW=0
    t0=$(date +%s)
    python3 "$ROOT/tools/recorded_run.py" --spec "$spec" -- \
        python3 "$ROOT/tools/host/box/boxstudy.py" --variant "$VARIANT" \
        --strip-cells "$STRIP" --n-clean "$NC" --npz-out "$dump" \
        >>"$RUNLOG" 2>&1 &
    CHILD=$!
    say "        launched pid $CHILD  $(date -u '+%H:%M:%S') UTC  log temp/box_width/host_sweep/logs/$name.log"

    while kill -0 "$CHILD" 2>/dev/null; do
        sleep "$POLL"
        render_progress "$name" "$eta" "$t0"
    done
    wait "$CHILD"
    rc=$?
    CHILD=""
    if [ -t 1 ]; then printf '\n'; fi
    wall=$(( $(date +%s) - t0 ))

    bytes=0
    [ -s "$dump" ] && bytes=$(wc -c <"$dump")

    if [ "$rc" -ne 0 ]; then
        say "[abort] $name: recorded_run/boxstudy exited $rc after $wall s -- last lines of logs/$name.log:"
        tail -n 15 "$RUNLOG" 2>/dev/null | sed 's/^/        /'
        record_result "$name" "$NC" "$clr" "$cells" "$wall" "$rc" "$bytes" "$dump"
        say "[abort] sweep stopped; fix the cause and re-run the same command --"
        say "        every finished point is skipped, this one is retried"
        fail=$rc
        break
    fi
    if [ "$bytes" -le 0 ]; then
        say "[abort] $name: run finished rc=0 but the dump is missing or empty: $dump"
        record_result "$name" "$NC" "$clr" "$cells" "$wall" "0" "0" "$dump"
        fail=1
        break
    fi

    rate=$(awk -v w="$wall" -v c="$cells" 'BEGIN { printf "%.3e", w / c }')
    say "[done $(( k + 1 ))/$NRUN] $name  n_clean $NC  clearance $clr mm  ${wall} s (projected $eta s, $(( wall * 100 / eta ))% of it, $rate s/cell)  dump $bytes bytes"
    if [ "$wall" -gt $(( eta * 3 / 2 )) ]; then
        say "        NOTE      wall ${wall} s exceeds 1.5x the projection: the remaining points will"
        say "                  run long too -- the projection is linear in cells and unvalidated above ny 96"
        S_PER_CELL=$(awk -v w="$wall" -v c="$cells" 'BEGIN { printf "%.4e", w / c }')
        say "                  re-projecting the REST of this sweep at the measured $S_PER_CELL s/cell"
    fi
    record_result "$name" "$NC" "$clr" "$cells" "$wall" "0" "$bytes" "$dump"
done

# --- summary -----------------------------------------------------------------
t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " sweep $([ "$PLAN" -eq 1 ] && echo 'PLAN' || echo 'finished')  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(hms "$t_all"))"
done_n=0
for k in $(seq 0 $(( NRUN - 1 ))); do
    NC="${CLEANS[$k]}"
    name="nc$NC"
    dump="$OUT/dump_box_${VARIANT}_$name.npz"
    mark="$MARK/$name.done"
    clr=$(mm_of "$NC")
    if [ -s "$dump" ] && [ -f "$mark" ]; then
        done_n=$(( done_n + 1 ))
        say "  $name  clearance $clr mm  $(wc -c <"$dump") bytes  DONE  temp/box_width/dump_box_${VARIANT}_$name.npz"
    elif [ -s "$dump" ]; then
        say "  $name  clearance $clr mm  $(wc -c <"$dump") bytes  dump only, no marker ($([ "$PLAN" -eq 1 ] && echo 'would be adopted' || echo 'adopted'))"
    else
        say "  $name  clearance $clr mm  PENDING"
    fi
done
if [ "$PLAN" -eq 1 ]; then
    say "  plan: $pending point(s) would run; nothing was executed and nothing was written"
    say "        launch:  nohup bash tools/host/box/nc_sweep.sh > temp/box_width/host_sweep/nohup.out 2>&1 &"
else
    [ -f "$STATUS" ] && say "  status   temp/box_width/host_sweep/sweep_status.txt"
    if [ "$done_n" -eq "$NRUN" ]; then
        say "  [next]   all $NRUN points are done.  Reduce them (NOT run by this script):"
        args=""
        for k in $(seq 0 $(( NRUN - 1 ))); do
            NC="${CLEANS[$k]}"
            args="$args --run nc$NC:$STRIP:$NPML:temp/box_width/dump_box_${VARIANT}_nc$NC.npz"
        done
        say "           python3 tools/host/box/box_width_verdict.py$args --out temp/box_width/verdict_clearance.txt"
    fi
fi
if [ "$fail" -eq 0 ]; then
    say " STATUS  ok"
else
    say " STATUS  FAILED (rc $fail) -- see temp/box_width/host_sweep/sweep.log"
fi
say "================================================================"
exit "$fail"
