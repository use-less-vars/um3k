#!/usr/bin/env bash
# =============================================================================
# dispersion_nsub12.sh -- is the +28.672 ppm excess a property of the BOX or of
#                         the CELL?  ONE guarded PEC-wall solve at --n-sub 12.
# =============================================================================
#
# THE QUESTION.  The settled, guarded, PEC-wall record at the production cell
# (temp/box_width/dump_box_base_pec_g1350.npz, read by settle_reduce.py as
# TEM tag=g1350) reads
#
#       beta/k0 - 1 = +28.672 ppm        alpha_lin 0.001430 Np/m
#                                        amp_taper 0.090045 %
#
# against an UNGUARDED -347.810 ppm on the same box, same reducer (TEM tag=g0r
# in temp/box_width/settle_guard_reduce.txt).  So the guard buys ~376.5 ppm and
# what is left is a ~29 ppm excess over k0.  Two completely different things can
# produce a residual excess of that size, and this run is built to tell them
# apart:
#
#   (a) DISCRETISATION.  h = 0.2666667 mm is 1/13.66 of a free-space wavelength
#       at f0, and a second-order scheme leaks O((h/lambda)^2) of phase error.  On
#       a fixed physical box refined by 2 that error must QUARTER, so the same
#       measurement would read about +7.441 ppm at h/2.
#   (b) THE BOX.  If the excess belongs to the physical cross-section (strip,
#       clearance, air column, PEC lid) then halving h on the SAME physical box
#       leaves it where it was, about +29.765 ppm.
#
# This script re-solves the identical physical box with the cell halved and asks
# which of the two the record looks like.  It is a DISPERSION / DISCRETISATION
# TEST.  It is NOT a PML validation (both boxes are PEC-walled in y) and it does
# not test any absorbing boundary at all.
#
# WHAT IT RUNS.  Exactly two commands, nothing else:
#
#   python3 tools/host/box/boxstudy.py --variant base --n-sub 12 \
#       --strip-cells 12 --n-pml 6 --n-clean 18 --pec-walls \
#       --n-guard 2700 --npz-out temp/box_width/dispersion/dump_box_base_sub12_pec_g2700.npz
#
#   python3 tools/host/box/settle_reduce.py --warm 4800 --acc 2700 --tag sub12 \
#       --ny 96 --nz 66 --k-strip 12 --strip 36 60 <that dump>
#
# THE TRAP THAT IS NOT A TRAP (checked in boxstudy.py before this script was
# written, so it is not a guess).  boxstudy's --n-sub K scales EVERY cell count
# with K/6 -- "the physical box and the simulated duration are held and only h
# changes" (boxstudy.py:45-50) -- so the counts that come OUT of the builder are
# NOT the counts that go IN on the command line:
#
#   knob                       CLI (production cells)   resolved at --n-sub 12
#   n_strip / --strip-cells    12                       24
#   n_clean / --n-clean        18                       36
#   n_pml / --n-pml            6                        12
#   n_ref                      1                        2
#   n_air                      27                       54
#   n_top                      0                        0
#   n_sub                      6 -> 12                  12
#   n_line                     433                      866
#   x_first / x_last           18 / 423                 36 / 846
#   n_stations                 406                      811     (boxstudy.py:557)
#   warm / acc                 2400 / 1350              4800 / 2700
#   cell                       2.6666667e-4 m           1.3333333e-4 m
#   dt                         5.0841997e-13 s          2.5420998e-13 s
#
# The CLI takes PRODUCTION-EQUIVALENT cells (boxstudy applies the factor AFTER
# the override, boxstudy.py:528-535), so this script passes 12/18/6 and NEVER the
# resolved 24/36/12 -- passing the resolved counts would ask for n_clean 72 and a
# ny of 168, i.e. a different, four-times-larger box.  The RESOLVED counts are
# what settle_reduce.py needs (it takes a dump, not a builder): --ny 96 --nz 66
# --k-strip 12 --strip 36 60.  With --pec-walls there is no lateral layer, so
# (boxstudy.py:574-620)
#       ny = n_strip + 2*n_clean = 24 + 72 = 96
#       j0 = n_pml + (n_clean - n_pml) = n_clean = 36   (the wall is 36 cells
#       j1 = j0 + n_strip = 60                            from the strip edge)
# and --strip is an INCLUSIVE NODE range (tem_project.laplace_tem), which is why
# it is 36 60 and not 36 59: the reference row is --strip 18 30 for the same
# 12-cell strip, j1 - j0 = n_strip.
#
# THE OTHER TRAP, AND WHY IT IS HARMLESS.  settle_reduce.py:36 hardcodes
# `CELL = tf.CELL` (2.6666667e-4 m, the production cell) and hands it to
# tem_project.analyse().  That looks fatal at h/2 and it is not: analyse() passes
# cell only to laplace_tem(), whose stencil coefficients are plain 4 / -1 (h never
# enters the matrix), so the mode SHAPE depends only on the integer arguments
# (ny, nz, k_strip, strip, refine); the station positions are read from the dump's
# own plane_station_x (tem_project.load_dump) and phase_beta() uses those.  cell
# reaches _capacitance() (an h scaling that settle_reduce never prints) and
# _contaminant() (selftest only).  So the ppm this script prints is the ppm of
# THIS dump, and no workaround is applied for a problem that does not exist.
# Verified by reading tem_project.py, not assumed.
#
# THE GUARD IS NOT SCALED BY --n-sub, ON PURPOSE, AND THAT IS A GATE HERE.  The
# guard is a step count in the RECORD, so its physical length is guard*dt and dt
# HALVES under --n-sub 12.  The measured transition was 1350 steps, which at
# n_sub 6 is 6.8636695e-10 s = 3.999994 RF periods; at n_sub 12 the same 1350
# steps is 1.999997 periods, i.e. half the settling that was measured.  This
# script therefore REFUSES --n-guard 1350 at --n-sub 12 (exit 2, with the
# arithmetic) rather than quietly re-labelling a two-period guard as the
# four-period one.  The default is 2700 steps = 6.86366954e-10 s = 3.999994
# periods (T0 = 1.71592e-10 s), the same physical guard as the reference row.
# Those counts divide by the ROUNDED T0 = 1.71592e-10 s; against the exact
# T0 = 1/F0 = 1.7159174e-10 s the same two guards are 4.000000 and 2.000000
# periods.  Every RF-period count this script prints is the rounded-T0 one.
# n_guard only ADDS steps (boxstudy.py:52-59): f*dt*acc = 4.000000 either way, so
# the tone does not move and the two records are read on the same DFT bin.
#
# THE TWO PRE-DECLARED READINGS, fixed HERE and not re-worded after the run:
#   R1  INVARIANT   |ppm - 29.765| <= TARGET  ->  the excess is a property of the
#                   fixed physical box, not of h; h^2 scaling is ruled out at this
#                   band.  Says NOTHING about the PML (both boxes are PEC).
#   R2  QUARTERED   |ppm -  7.441| <= TARGET  ->  consistent with h^2 numerical
#                   dispersion: the +28.672 ppm reference is (mostly) a
#                   discretisation artefact, and a finer cell would keep shrinking
#                   it.
#   R3  NEITHER     anything else: both distances are printed and no claim is
#                   made.  The two predictions are 22.324 ppm apart, so a band
#                   narrower than half of that can distinguish them; TARGET
#                   defaults to 5 ppm (DISPERSION_TARGET_PPM) and is NOT armed by
#                   any recorded repeat of the same box on disk.  If a band that
#                   is not empirically justified bothers you, set it -- the script
#                   prints which band it used before the solve starts.
#   Neither reading may be called a confirmation in advance: this run produces
#   ONE number, and a single number either sits in a band or it does not.
#
# COST.  880 x 96 x 66 = 5,575,680 cells (8.00x the 696,960-cell nc18 PEC row),
# warm 4800 + guard 2700 + acc 2700 = 10,200 steps.  At 3.5721e-07 s per
# CELL-step (the rate the 696,960-cell PEC solve implies: 1558 s) that is
# ~20315 s ~ 5 h 39 min.  Projections run +-20 %; the run prints its MEASURED
# wall time and the rate it implies, so the projection is never what gets quoted.
# This supersedes settle_clearance.sh's 3.4167e-07 estimate on the same box.
# The rate above is an IDLE-HOST best case.  The one MEASURED run of the 119-grid
# production solve did 4537/5100 steps in ~580 s = 7.82 steps/s = 5.42e-07 s per
# cell-step, 1.5x slower; at that rate this box is ~30825 s ~ 8 h 34 min.  The
# SECOND number is the budget -- quoting the first as a prediction is how a
# "5 h 39 min" estimate turns into an 8 h 34 min night.
#
# WATCHDOG.  Two independent stops, because a projection cannot see a hang:
#   (1) the memory watchdog below (VmHWM), unchanged;
#   (2) a STALL/CAP watchdog: the child is TERMed, and the run exits 3, when BOTH of its
#       own keys have been quiet for STALL_eff -- no new STEP COUNT and no CPU time
#       accumulated (utime+stime, /proc/PID/stat fields 14 and 15) -- or when
#       DISPERSION_CAP_S of wall time has passed.
#
#       STALL_eff is DERIVED from the child, not configured: max(FLOOR, 3 x the observed
#       print period x 1.5), where the period is the longest of the last 8 intervals
#       between NEW step counts, and FLOOR is DISPERSION_STALL_FLOOR_S (default 300 s).
#       Before the child has printed two step counts there is no period to measure, so
#       the limit is DISPERSION_STALL_NOPRINT_S (default 600 s).  The child prints every
#       25 steps, so at the MEASURED rate (~3 s/step) a new count lands about every 75 s
#       and the floor governs -- but that cadence is an IDLE-HOST figure.  This file used
#       to justify a fixed 180 s as "~2.4x the child's OWN print cadence"; 180/75 = 2.4x
#       is right only for that cadence, and a degraded block has been clocked printing at
#       159.9 s, against which 180 s was 1.13x.  That arithmetic TERMed a healthy solve.
#
#       Step count and CPU are read from the child, never from the log text or from the
#       elapsed clock, so a child that keeps printing progress lines while taking no steps
#       cannot look healthy -- and a child that is printing nothing because it is
#       COMPUTING accumulates CPU, so it is reported "slow, not wedged" instead of killed.
#       A child in uninterruptible sleep (state D) is reported "blocked" and never killed;
#       a child that has left /proc is reported "died", which is not a stall either.
#
# MEMORY, gated BEFORE the first step AND enforced while it runs.  Two
# independent guards, because neither alone is enough:
#   (1) an a-priori GATE on cells x bytes-per-cell against 85 % of MemAvailable;
#   (2) a RUNTIME WATCHDOG that reads the solve child's own VmHWM every poll and
#       TERMs it once it crosses a ceiling.  The gate can be wrong about the
#       per-cell set; the watchdog cannot -- it watches the process itself.
# The default bytes-per-cell is 1000 and it is a MEASURED LOWER BOUND.  It comes
# from a real solve at THIS geometry (5,575,680 cells, h/2) whose child reached
# VmHWM 5279 MB, i.e. ~947 B/cell, so 1000 is that measurement ROUNDED UP: a
# floor on what the box needs, never a ceiling on it -- the only honest direction
# for a gate that can refuse a box but cannot grow one.
# The mechanism that actually enforces the ceiling is the runtime VmHWM watchdog,
# not this arithmetic: it TERMs the solve child once the child's own VmHWM
# crosses min(1.25 x estimate + 256 MB, 0.9 x MemAvailable-at-start), and the run
# prints that ceiling together with which of the two bounds won
# (DISPERSION_MEM_CEIL_MB supersedes both, and says that it did).  Escalation
# if the gate refuses, in this order and never silently: (a) free host memory,
# (b) n_clean 12 -> ny = n_strip + 2*n_clean = 24 + 48 = 72 -> 4,181,760 cells,
# (c) a shorter box.  Every one of those changes the experiment, so the script
# stops and lets a human pick.  DISPERSION_MEM_CEIL_MB overrides the watchdog.
# The dump scales with stations x ny x nz: 811*96*66 station-cells at the recorded
# 115 bytes per station-cell (73.8 MB over 406*48*33) is ~0.56 GiB.
#
# OOM PROTECTION, AND WHAT IT IS WORTH.  A child that grows to ~5.3 GB on a host that
# is already short of memory is exactly what an OOM killer picks first.  Immediately
# after the spawn this script writes -1000 (the floor) to /proc/<child>/oom_score_adj,
# READS IT BACK, and prints ONE [oom] line that says what actually happened: protected,
# refused for want of privilege (with the sudo relaunch line), nothing to protect
# because the child had already gone, or no such file on this kernel.  It NEVER fails
# the launch when the protection fails -- an unprotected solve still solves, the
# operator just has to know it is killable.  The read-back is the evidence; the value
# on that line is the kernel's answer, not the number this script meant to write.
# Against earlyoom and the kernel OOM killer -1000 is a CERTAIN skip: both rank
# PROCESSES by oom_score_adj.  Against systemd-oomd it is only PROBABLE: that daemon
# selects a whole CGROUP on memory pressure and does not read a process's score, so
# nothing here can promise it will be passed over.
#
# SIGHUP / A CLOSED TERMINAL.  A 6-hour solve must not die because a laptop lid shut.
# The child is started under nohup, which sets SIGHUP to SIG_IGN and EXECS the solver
# IN PLACE -- so the pid in $CHILD is still python3's pid, not a wrapper's.  That
# matters more than it looks: the watchdog's whole liveness test is kill -0 $CHILD
# plus /proc/$CHILD/stat, so a wrapper (setsid --wait, a subshell, an `sh -c`) would
# leave the CPU key reading the wrapper -- 0 CPU forever -- and a healthy solve would
# be TERMed as a stall.  The script therefore checks the tracked pid's cmdline and
# says so if it does not name boxstudy.py.  If nohup is missing it starts the child
# anyway and SAYS the child is not detached, rather than implying protection it does
# not have.
#
# SUDO.  Run as root (sudo -E bash ...), every artefact is root-owned and the operator
# who started the run cannot read or overwrite it.  When EUID is 0 and SUDO_USER is
# set, an EXIT trap hands back exactly the files THIS run writes -- the dump, its
# .part.npz, the reduce file, the solve log, the run log -- to "$SUDO_USER:".  Their
# DIRECTORIES are deliberately not touched: --tee can put a log beside the repo root,
# and a trap that chowns a directory it was merely handed is a trap that chowns the
# repository.
#
# RESTARTABLE.  A dump already on disk that VALIDATES -- the record's own keys and
# station geometry, not just its size -- is not re-solved, only re-reduced; --force
# re-runs over it.  An invalid or truncated dump is moved aside to
# <dump>.rejected-<UTC> (never deleted) and re-solved, because `-s` on a file a
# killed child left behind is not evidence of a record.  The solve writes
# <dump>.part.npz and renames it to <dump> only after its own checks pass, so <dump>
# itself can only ever hold a verified record.
#
# WHAT IT WRITES.  $OUT/dispersion_nsub12.log (this run), $OUT/..._reduce.txt
# (every reduce line, the CLEAR line, the NOTE lines), the solve log
# $OUT/dispersion_nsub12_solve.log and the dump.  --plan / --dry-run write
# NOTHING at all (log and reduce go to /dev/null, no directory is created, and
# the preflight import runs with PYTHONDONTWRITEBYTECODE=1 so not even a
# __pycache__ appears).
# =============================================================================

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"       # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                       # repository root
OUT="${DISPERSION_OUT:-temp/box_width/dispersion}"
RED="$ROOT/$OUT/dispersion_nsub12_reduce.txt"

usage() {
    printf '%s\n' \
        "usage: bash tools/host/box/dispersion_nsub12.sh [--plan | --dry-run] [--force] [--tee PATH]" \
        "  --plan       print the box, the cost, the memory gate and the two pre-declared" \
        "               readings; run nothing, write nothing" \
        "  --dry-run    --plan plus the exact command of the solve and of the reduce" \
        "  --force      re-solve even if the dump is already on disk (overwrites it)" \
        "  --tee PATH   put THIS run log at PATH (relative to the repo root) instead of" \
        "               $OUT/dispersion_nsub12.log; stdout is unchanged" \
        "  DISPERSION_OUT           output dir, default temp/box_width/dispersion" \
        "  DISPERSION_N_SUB         substrate cells, default 12 (cell = 1.6 mm / N_SUB;" \
        "                           must be a multiple of 6 or boxstudy refuses)" \
        "  DISPERSION_GUARD         guard in steps, default 2700 (3.999994 RF periods at" \
        "                           n_sub 12); 1350 is REFUSED at n_sub 12, see the header" \
        "  DISPERSION_TARGET_PPM    band that decides R1/R2, default 5" \
        "  DISPERSION_MEM_PER_CELL  bytes per cell for the a-priori memory gate, default 1000" \
        "                           (a MEASURED LOWER BOUND at this geometry: a real child at" \
        "                           5,575,680 cells reached VmHWM 5279 MB, ~947 B/cell, so 1000" \
        "                           is that rounded UP -- a floor, NOT a ceiling; see the header)" \
        "  DISPERSION_MEM_CEIL_MB   runtime watchdog ceiling for the solve child's VmHWM," \
        "                           default = min(1.25 x the gate estimate + 256 MB, 0.9 x" \
        "                           MemAvailable-at-start); the run prints which bound won" \
        "  DISPERSION_STALL_FLOOR_S stall watchdog FLOOR, default 300: the child is TERMed" \
        "                           when its OWN step count has not moved AND it has used no" \
        "                           CPU for max(this floor, 3 x its own observed print period" \
        "                           x 1.5) seconds; the run then exits 3" \
        "  DISPERSION_STALL_NOPRINT_S  the same limit before the child has printed two step" \
        "                           counts, i.e. while there is no period to measure, default 600" \
        "  DISPERSION_PROGRESS_EVERY  seconds between [hb] heartbeats in this run log, default 60" \
        "  DISPERSION_CAP_S         absolute wall cap for the solve child, in seconds; default" \
        "                           = max(4 x observed-rate nominal, nominal + 3600), exit 3" \
        "  DISPERSION_PROC_ROOT     procfs root for the PER-PID reads (stat, status, oom_score_adj," \
        "                           cmdline), default /proc; tests only -- the system-wide files" \
        "                           that decide the memory gate (/proc/meminfo) are NOT rerouted" \
        "  CKPT_DIR                 checkpoint directory for the solve; UNSET (the default) means no" \
        "                           checkpointing at all.  Set = the full stepper state is written there" \
        "                           every CKPT_EVERY steps (default 250) and the CKPT_KEEP (default 2)" \
        "                           newest are kept, so a killed run can be resumed" \
        "  CKPT_RESUME              1 = continue from the newest checkpoint in CKPT_DIR instead of" \
        "                           starting over; REFUSED without CKPT_DIR"
}

PLAN=0
DRY=0
FORCE=0
TEE_PATH=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --plan)    PLAN=1; shift ;;
        --dry-run) PLAN=1; DRY=1; shift ;;
        --force)   FORCE=1; shift ;;
        --tee)
            if [ "$#" -lt 2 ]; then
                printf '[usage] FATAL: --tee needs a path\n' >&2
                usage >&2
                exit 2
            fi
            TEE_PATH="$2"; shift 2 ;;
        --tee=*)   TEE_PATH="${1#--tee=}"; shift ;;
        -h|--help) usage; exit 0 ;;
        *)
            printf '[usage] FATAL: unknown argument: %s\n' "$1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

LOG="$ROOT/$OUT/dispersion_nsub12.log"
if [ -n "$TEE_PATH" ]; then
    case "$TEE_PATH" in
        /*) LOG="$TEE_PATH" ;;
        *)  LOG="$ROOT/$TEE_PATH" ;;
    esac
fi

# The sudo remedy line has to name a command the operator can paste, so it is built
# from the invocation this run actually used, and the script is named absolutely (the
# remedy is printed from a run whose CWD the operator may have forgotten).
SELF="$HERE/$(basename -- "${BASH_SOURCE[0]}")"
RELAUNCH_ARGS=""
[ "$FORCE" -eq 1 ] && RELAUNCH_ARGS="$RELAUNCH_ARGS --force"
[ -n "$TEE_PATH" ] && RELAUNCH_ARGS="$RELAUNCH_ARGS --tee $TEE_PATH"

# nohup, if it is there, detaches the solve child from SIGHUP.  It is resolved to an
# absolute path once, here, and used as a PREFIX (never as a wrapper function or a
# subshell): nohup EXECS, so $! stays the solver's pid and the watchdog keeps watching
# the right process.  Empty means "not found", which is reported, never assumed away.
DETACH="$(command -v nohup 2>/dev/null)"

# --- checkpointing: OPT-IN, and INERT unless CKPT_DIR is in the environment ---
# boxstudy writes the whole stepper state every --ckpt-every steps, so a killed
# ten-hour solve can be CONTINUED instead of restarted.  With CKPT_DIR unset,
# CKPT_ARGS stays an EMPTY array: its expansion on the solve's command line
# vanishes, so the argv is byte-identical to the pre-checkpoint one.
CKPT_ARGS=()                # what the solve is actually given, one quoted word per flag
CKPT_FLAGS=""               # the same flags as one string, for --dry-run's PRINTOUT only
CKPT_STATE="OFF -- CKPT_DIR is not set: nothing is checkpointed, so an interrupted run restarts from step 0"
if [ "${CKPT_RESUME:-0}" = 1 ] && [ -z "${CKPT_DIR:-}" ]; then
    # Not downgraded to a fresh run: a resume that silently began at step 0 would
    # produce a dump that LOOKS resumed and is not (boxstudy.py refuses the same
    # combination, for the same reason).
    printf '[usage] FATAL: CKPT_RESUME=1 needs CKPT_DIR to say what to resume from.\n' >&2
    printf '        There is nothing to resume without a checkpoint directory, and this run\n' >&2
    printf '        will not silently start from step 0 in a mode that says RESUME.\n' >&2
    exit 2
fi
if [ -n "${CKPT_DIR:-}" ]; then
    # Absolute, so the count below and boxstudy (which runs after `cd $ROOT`) mean
    # the same directory.
    case "$CKPT_DIR" in /*) : ;; *) CKPT_DIR="$PWD/$CKPT_DIR" ;; esac
    CKPT_ARGS=(--ckpt-dir "$CKPT_DIR" --ckpt-every "${CKPT_EVERY:-250}" --ckpt-keep "${CKPT_KEEP:-2}")
    CKPT_FLAGS="${CKPT_ARGS[*]}"
    CKPT_N="$(ls -1 -- "$CKPT_DIR" 2>/dev/null | wc -l)"
    if [ "${CKPT_RESUME:-0}" = 1 ]; then
        CKPT_ARGS+=(--resume)
        CKPT_FLAGS="$CKPT_FLAGS --resume"
        CKPT_STATE="RESUME from $CKPT_DIR (${CKPT_N:-0} file(s) there) -- boxstudy prints the step it continues at"
    else
        CKPT_STATE="FRESH start in $CKPT_DIR (${CKPT_N:-0} file(s) there, DISCARDED first; CKPT_RESUME=1 would continue instead)"
    fi
fi

# --- the moving part: n_sub.  Everything else is held. ------------------------
N_SUB="${DISPERSION_N_SUB:-12}"
N_SUB0=6                    # boxstudy's pre-registered n_sub on every variant
case "$N_SUB" in
    ''|*[!0-9]*)
        printf '[usage] FATAL: DISPERSION_N_SUB must be a whole cell count, got "%s"\n' "$N_SUB" >&2
        exit 2
        ;;
esac
if [ "$N_SUB" -lt 1 ]; then
    printf '[usage] FATAL: DISPERSION_N_SUB %s is not a positive cell count\n' "$N_SUB" >&2
    exit 2
fi
if [ $(( N_SUB % N_SUB0 )) -ne 0 ]; then
    printf '[usage] FATAL: DISPERSION_N_SUB %s is not a multiple of %s.\n' "$N_SUB" "$N_SUB0" >&2
    printf '        boxstudy scales n_ref (1) and n_line (433) by n_sub/%s, so any other\n' "$N_SUB0" >&2
    printf '        value cannot hold this physical box and is refused rather than rounded\n' >&2
    printf '        (boxstudy.py:513-526).  Use 6 (production) or 12 (this test).\n' >&2
    exit 2
fi
FAC=$(( N_SUB / N_SUB0 ))

GUARD="${DISPERSION_GUARD:-2700}"
case "$GUARD" in
    ''|*[!0-9]*)
        printf '[usage] FATAL: DISPERSION_GUARD must be a whole step count, got "%s"\n' "$GUARD" >&2
        exit 2
        ;;
esac
TARGET="${DISPERSION_TARGET_PPM:-5}"
# 1000 B/cell is a MEASURED LOWER BOUND, not an inventory figure.  The earlier
# default was wrong LOW: a real child at this very geometry (5,575,680 cells, h/2)
# held VmHWM 5279 MB 15 s in -- ~950 B/cell -- and was killed from outside, while
# this gate had said FITS.  A lower bound is the honest direction for a gate that
# can only refuse.
# Provenance: temp/box_width/provenance/DISPERSION_NSUB12_MEMORY.md and
# temp/box_width/provenance/DISPERSION_NSUB12_POSTRUN_TEST.md section 7.
MEM_PER_CELL="${DISPERSION_MEM_PER_CELL:-1000}"      # MEASURED LOWER BOUND (VmHWM 5279 MB at 5,575,680 cells, 2026-11-30)
MEM_CELLS_MEASURED=5575680      # the cell count that VmHWM was measured at
MEM_HWM_MEASURED_MB=5279        # VmHWM of the real child at that count

# --- held geometry, in PRODUCTION cells (boxstudy scales them) ---------------
N_CLEAN0=18                 # the reference row's clearance, held: 4.8 mm/side
STRIP0=12                   # strip cells, held
PML0=6                      # n_pml, held
NX0=440                     # x cells at n_sub 6 (boxstudy's NX module constant)
N_REF0=1
N_AIR0=27
N_TOP0=0
X_FIRST0=18                 # station window, production cells (boxstudy X_FIRST)
X_LAST0=423                 # NX - n_pml - n_ref - 10 at production counts
WARM0=2400                  # the ramp, held physically: x FAC steps
ACC0=1350                   # 3.999994 RF periods, held physically: x FAC steps
RATE=3.5721e-07             # s per CELL-step, from the 696,960-cell PEC solve
RATE_OBS=5.42e-07           # s per CELL-step, MEASURED (2026-11-30 prod Run 1: 7.82 steps/s)
# --- the stall limit is DERIVED from the child, not configured -----------------
# The number that decides a kill is STALL_eff = max(FLOOR, 3 x observed print period
# x 1.5), where the period is the longest of the last 8 intervals between NEW STEP
# COUNTS.  FLOOR is a FLOOR, never the answer.
STALL_FLOOR_S="${DISPERSION_STALL_FLOOR_S:-300}"        # never call it stuck sooner than this
STALL_NOPRINT_S="${DISPERSION_STALL_NOPRINT_S:-600}"    # ... nor this, before a period exists
STEP_HIST_N=9               # step-count timestamps kept -> the last 8 intervals
# 300 s is ~4x the child's OWN print cadence here: boxstudy prints every 25 steps and at
# the MEASURED rate a step at this geometry is ~3.0 s, so a new step count lands about
# every 75 s.  The old default 180 s was justified as "~2.4x the child's OWN print
# cadence", and 180/75 = 2.4x is arithmetically right -- for that cadence.  It is the
# margin that failed: a degraded block has been clocked printing at 159.9 s, against
# which 180 s is 1.13x, and the run was TERMed at 87 %.  A fixed number cannot be a
# multiple of a cadence nobody measured, so the floor is only the floor and the derived
# value takes over from the first interval the child actually prints.
MM_PER_CELL0=0.2666666667   # 1/3.75 mm at production counts (clearance only)
SETTLE_TOL=0.01             # emfit.studies.MS_SETTLE_TOL, quoted for the verdict
POLL=2
PROGRESS_EVERY="${DISPERSION_PROGRESS_EVERY:-60}"   # s between [hb] heartbeats in this log

# --- the resolved geometry AT THIS n_sub (what the builder will build) -------
N_STRIP=$(( STRIP0 * FAC ))
N_CLEAN=$(( N_CLEAN0 * FAC ))
N_PML=$(( PML0 * FAC ))
N_REF=$(( N_REF0 * FAC ))
N_AIR=$(( N_AIR0 * FAC ))
N_TOP=$(( N_TOP0 * FAC ))
N_LINE=$(( NX0 * FAC - N_PML - N_REF ))
NX=$(( N_PML + N_REF + N_LINE ))                 # = NX0 * FAC
NY=$(( N_STRIP + 2 * N_CLEAN ))                  # PEC y walls: no lateral layer
NZ=$(( N_SUB + N_AIR + N_TOP ))
J0=$N_CLEAN                                      # = n_pml + (n_clean - n_pml)
J1=$(( J0 + N_STRIP ))                           # INCLUSIVE node range for reduce
XF=$(( X_FIRST0 * FAC ))
XL=$(( X_LAST0 * FAC ))
NST=$(( XL - XF + 1 ))
WARM=$(( WARM0 * FAC ))
ACC=$(( ACC0 * FAC ))
NSTEPS=$(( WARM + GUARD + ACC ))
CELLS=$(( NX * NY * NZ ))
K_STRIP=$N_SUB                                   # boxstudy: strip on node k=n_sub

H_CELL="$(awk -v n="$N_SUB" 'BEGIN { printf "%.7e", 1.6e-3 / n }')"     # T.H / n_sub
DT="$(awk -v n="$N_SUB" 'BEGIN { printf "%.8e", 0.99 * (1.6e-3 / n) / (299792458.0 * 1.7320508075688772) }')"
H_MM="$(awk -v h="$H_CELL" 'BEGIN { printf "%.7f", 1000.0 * h }')"
GUARD_PERIODS="$(awk -v g="$GUARD" -v dt="$DT" 'BEGIN { printf "%.6f", g * dt / 1.71592e-10 }')"
GUARD_SECS="$(awk -v g="$GUARD" -v dt="$DT" 'BEGIN { printf "%.8e", g * dt }')"
MM_CLEAR="$(awk -v n="$N_CLEAN0" -v m="$MM_PER_CELL0" 'BEGIN { printf "%.1f", n * m }')"

DUMP="$OUT/dump_box_base_sub${N_SUB}_pec_g${GUARD}.npz"
SOLVELOG="$ROOT/$OUT/dispersion_nsub12_solve.log"

# --- the recorded reference this run is read against (quoted, not re-run) ----
ANCHOR_RED="temp/box_width/settle_guard_reduce.txt"        # the g0r / g1350 pair
ANCHOR_G_TAG="g1350"
ANCHOR_U_TAG="g0r"
ANCHOR_DUMP="temp/box_width/dump_box_base_pec_g1350.npz"   # n_sub 6, ny 48, h 0.2666667 mm
REF_PPM="+28.672"           # nc18 PEC guarded, --ny 48 --strip 18 30 (quoted fallback)
REF_ALPHA="0.001430"
REF_TAPER="0.090045"
REF_U_PPM="-347.810"        # the same box, guard off, same reducer
PRED_INV="+29.765"          # R1: the excess belongs to the box -> unmoved at h/2
PRED_QUART="+7.441"         # R2: h^2 dispersion -> quartered at h/2

if [ "$PLAN" -eq 1 ]; then
    LOG=/dev/null           # plan/dry mode writes NOTHING
    RED=/dev/null
fi

# boxstudy's imports live in the project venv; the earlier sweeps assumed the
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
[ -n "$PP_ADDED" ] && export PYTHONPATH
# Nothing below may leave a __pycache__ behind in plan mode (plan writes nothing),
# and in run mode it keeps the tree clean across a 6-hour job.
export PYTHONDONTWRITEBYTECODE=1

if [ "$PLAN" -eq 0 ]; then
    mkdir -p "$ROOT/$OUT"
    mkdir -p "$(dirname "$LOG")" 2>/dev/null
fi

cd "$ROOT" || exit 2            # every path below is relative to the root

say() { printf '%s\n' "$*" | tee -a "$LOG"; }
hms() { awk -v s="$1" 'BEGIN { printf "%d min %02d s", int(s / 60), s % 60 }'; }
secs_of() { awk -v c="$1" -v s="$2" -v r="$RATE" 'BEGIN { printf "%d", c * s * r + 0.5 }'; }

# The reference ppm pair is READ out of settle_reduce.py's own output, never
# re-typed: anchor_ppm <tag> -> the ppm= field of the TEM block carrying that
# tag= (nothing is printed when the file or the line is absent, and the caller
# then says so instead of inventing a number).
anchor_ppm() {
    [ -s "$ROOT/$ANCHOR_RED" ] || return 0
    awk -v want="$1" '
        $1 == "TEM" {
            t = ""; p = ""
            for (i = 2; i <= NF; i++) {
                if ($i ~ /^tag=/) t = substr($i, 5)
                if ($i ~ /^ppm=/) p = substr($i, 5)
            }
            if (t == want && p != "") { print p; exit }
        }' "$ROOT/$ANCHOR_RED" 2>/dev/null
}
ANCHOR_G_PPM="$(anchor_ppm "$ANCHOR_G_TAG")"
ANCHOR_U_PPM="$(anchor_ppm "$ANCHOR_U_TAG")"
[ -n "$ANCHOR_G_PPM" ] || ANCHOR_G_PPM="$REF_PPM"
ANCHOR_DELTA_PPM="-"
if [ -n "$ANCHOR_G_PPM" ] && [ -n "$ANCHOR_U_PPM" ]; then
    ANCHOR_DELTA_PPM="$(awk -v g="$ANCHOR_G_PPM" -v u="$ANCHOR_U_PPM" \
        'BEGIN { printf "%+.1f", g - u }')"
fi
PRED_GAP="$(awk -v a="$PRED_INV" -v b="$PRED_QUART" 'BEGIN { printf "%.3f", a - b }')"

NOMINAL="$(secs_of "$CELLS" "$NSTEPS")"
NOMINAL_OBS="$(awk -v c="$CELLS" -v s="$NSTEPS" -v r="$RATE_OBS" 'BEGIN { printf "%d", c * s * r + 0.5 }')"
CAP_S="${DISPERSION_CAP_S:-$(awk -v n="$NOMINAL_OBS" 'BEGIN { m = 4 * n; if (m < n + 3600) m = n + 3600; printf "%d", m }')}"

# --- the guard gate, before anything else ------------------------------------
say "================================================================"
say " DISPERSION at --n-sub $N_SUB: box or cell?  $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " mode    $([ "$PLAN" -eq 1 ] && { [ "$DRY" -eq 1 ] && echo 'DRY RUN -- nothing is executed' || echo 'PLAN ONLY -- nothing is executed'; } || echo 'RUN')"
say " root    $ROOT"
say " pythonpath  ${PP_ADDED:-not touched (already on PYTHONPATH, or no .venv/build/cpp to add)}"
say " out     $OUT"
say " log     $LOG$([ -n "$TEE_PATH" ] && echo "   (--tee $TEE_PATH)")"
say " reduce  $RED"
say " ckpt    $CKPT_STATE"
say " question  the guarded PEC-wall row reads $REF_PPM ppm at h = 0.2666667 mm; what does"
say "           the SAME physical box read at h/2 = $H_MM mm?"
say " n_sub   $N_SUB  (boxstudy pre-registers $N_SUB0, factor $FAC; cell $H_CELL m, dt $DT s)"
say " held    strip $STRIP0 cells, n_clean $N_CLEAN0 ($MM_CLEAR mm/side), n_pml $PML0, nz-by-n_air"
say "         $N_AIR0, nx $NX0, warm $WARM0, acc $ACC0 -- ALL in PRODUCTION cells; boxstudy"
say "         scales them by $FAC, this script passes the production counts on purpose"
say "         (passing the resolved ones would ask for n_clean $(( N_CLEAN0 * FAC * FAC )) and a"
say "         different box: see the header)"

if [ "$GUARD" -eq 1350 ] && [ "$N_SUB" -ne "$N_SUB0" ]; then
    say ""
    say "  FATAL   DISPERSION_GUARD=$GUARD at --n-sub $N_SUB.  The guard is a STEP count and dt"
    say "          HALVES under this refinement: at n_sub $N_SUB0, $GUARD steps is 3.999994 RF"
    say "          periods (the transition that was measured); at n_sub $N_SUB it is only"
    say "          $GUARD_PERIODS periods, i.e. half the settling.  Quoting such a record against"
    say "          the +28.672 ppm reference would compare a 2-period guard with a 4-period"
    GUARD_OK=$(( 1350 * FAC ))
    say "          one.  Use DISPERSION_GUARD=$GUARD_OK (4 periods), which makes THIS record"
    say "          warm $WARM + guard $GUARD_OK + acc $ACC = $(( WARM + GUARD_OK + ACC )) nsteps (the"
    say "          $GUARD you asked for would have been $NSTEPS nsteps: a shorter, differently"
    say "          settled record), or 0 (unguarded, $(( WARM + ACC )) nsteps)."
    say "          Nothing was run."
    say " STATUS  FAILED (rc 2)"
    say "================================================================"
    exit 2
fi
if [ "$GUARD" -ne $(( 1350 * FAC )) ]; then
    say "  WARNING  DISPERSION_GUARD=$GUARD is not $(( 1350 * FAC )) steps = 3.999994 RF periods at"
    say "           this n_sub (it is $GUARD_PERIODS periods).  The reference record was taken"
    say "           with a 4-period guard; a different guard is a different record, and the"
    say "           R1/R2 reading below still applies to the ppm but not to the comparison"
    say "           of settling behaviour."
fi

# --- preflight: fail fast, BEFORE the 6-hour run -----------------------------
FPY=""
if ! command -v python3 >/dev/null 2>&1; then
    if [ "$PLAN" -eq 1 ]; then
        say ""
        say "  preflight   WARNING: python3 not on PATH (plan/dry run: reported, not fatal)"
    else
        say ""
        say "  preflight   FATAL: python3 not on PATH -- python3 runs both commands.  Nothing was run."
        say " STATUS  FAILED (rc 2)"
        say "================================================================"
        exit 2
    fi
else
    FPY="$(python3 -V 2>&1)"
fi

_missing=""
for f in tools/host/box/boxstudy.py tools/host/box/settle_reduce.py; do
    [ -f "$ROOT/$f" ] || _missing="$_missing $f"
done
if [ -n "$_missing" ]; then
    say ""
    say "  preflight   FATAL: missing under $ROOT:$_missing"
    say "              Nothing was run."
    say " STATUS  FAILED (rc 2)"
    say "================================================================"
    exit 2
fi

# The two things that actually break a boxstudy run here: the package must
# import (emfit.evolve is what studies' step loop pulls in) and the compiled
# kernel must resolve to a real file, not a stale/absent build.
IMPORT_STATUS="$(python3 - <<'PY' 2>&1
import importlib, os
try:
    import emfit.evolve                       # noqa: F401  (studies' step loop)
except Exception as exc:                      # noqa: BLE001
    print("FATAL emfit.evolve: %s: %s" % (type(exc).__name__, exc)); raise SystemExit(0)
try:
    ec = importlib.import_module("emfit_core")
except Exception as exc:                      # noqa: BLE001
    print("FATAL emfit_core: %s: %s" % (type(exc).__name__, exc)); raise SystemExit(0)
f = getattr(ec, "__file__", None) or "?"
print("ok emfit.evolve + emfit_core at %s%s" % (f, "" if os.path.exists(f) else " (MISSING ON DISK)"))
PY
)"
MEM="$(awk '/^MemAvailable:/ {printf "%.1f GiB free mem", $2/1048576}' /proc/meminfo 2>/dev/null)"
_free_kb() {
    local k
    k=$(df -Pk "$ROOT/$OUT" 2>/dev/null | awk 'NR==2 {print $4}')
    [ -n "${k:-}" ] || k=$(df -Pk "$ROOT" 2>/dev/null | awk 'NR==2 {print $4}')
    printf '%s' "${k:-}"
}
DISK="$(awk -v k="$(_free_kb)" 'BEGIN { if (k > 0) printf "%.1f GiB free disk", k/1048576; else printf "free disk unknown" }')"
say ""
say "  preflight   python3 ${FPY:-?}"
say "  imports     $IMPORT_STATUS"
say "  machine     nproc $(nproc 2>/dev/null || echo '?')${MEM:+   $MEM}${DISK:+   $DISK}"
if [ "$PLAN" -eq 1 ]; then
    say "              NOTE: MemAvailable/disk above are read from the CONTAINER this command"
    say "              runs in, NOT from the host.  In a sandboxed plan run they are the"
    say "              container limit and the gate below is indicative only; the real gate"
    say "              is the one the run mode applies on the host."
fi
case "$IMPORT_STATUS" in
    ok*) : ;;
    *)
        if [ "$PLAN" -eq 1 ]; then
            say "              (plan/dry run: reported, not fatal)"
        else
            say "              FATAL: boxstudy cannot import its own dependencies above."
            say "              Nothing was run.  Fix the import path (PYTHONPATH / the venv)"
            say "              and re-run."
            say " STATUS  FAILED (rc 2)"
            say "================================================================"
            exit 2
        fi
        ;;
esac
say "================================================================"

# --- is the dump on disk a COMPLETE record?  (read-only; prints a reason or nothing) --
# `-s` only says a file is there: a child killed mid-save leaves a truncated npz that
# passes it, and skipping the solve on that file reduces garbage.  This asks the record
# itself -- the keys boxstudy's dump carries and the station geometry THIS n_sub must
# produce -- so a stale dump from another n_sub is refused as well, not just a cut one.
DUMP_WHY=""
if [ -s "$ROOT/$DUMP" ] && command -v python3 >/dev/null 2>&1; then
    DUMP_WHY="$(python3 - "$ROOT/$DUMP" "$ACC" "$NST" <<'PY'
import sys
import numpy as np

path, acc, nst = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
try:
    with np.load(path, allow_pickle=True) as z:
        files = list(z.files)
        missing = [k for k in ("plane_f", "plane_dt", "plane_station_x", "x_port",
                               "plane_n_samples", "plane_Ey", "plane_Ez",
                               "plane_Hy", "plane_Hz") if k not in files]
        if missing:
            print("missing keys %s" % ", ".join(missing))
            raise SystemExit(0)
        ns = int(np.asarray(z["plane_n_samples"]).ravel()[0])
        sx = np.asarray(z["plane_station_x"]).ravel()
except SystemExit:
    raise
except Exception as exc:
    print("%s reading the record: %s" % (type(exc).__name__, exc))
    raise SystemExit(0)
if ns != acc:
    print("plane_n_samples=%d != acc=%d" % (ns, acc))
elif sx.size != nst:
    print("plane_station_x %d stations != %d" % (sx.size, nst))
PY
)"
fi

# --- the memory gate ---------------------------------------------------------
MEM_EST_GIB="$(awk -v c="$CELLS" -v b="$MEM_PER_CELL" 'BEGIN { printf "%.2f", c * b / 1073741824.0 }')"
MEM_AVAIL_GIB="$(awk '/^MemAvailable:/ {printf "%.2f", $2 / 1048576}' /proc/meminfo 2>/dev/null)"
[ -n "$MEM_AVAIL_GIB" ] || MEM_AVAIL_GIB="0.00"
MEM_HEAD_GIB="$(awk -v a="$MEM_AVAIL_GIB" -v e="$MEM_EST_GIB" 'BEGIN { printf "%+.2f", 0.85 * a - e }')"
MEM_OK=0
awk -v a="$MEM_AVAIL_GIB" -v e="$MEM_EST_GIB" 'BEGIN { exit !(e <= 0.85 * a) }' && MEM_OK=1
# The runtime ceiling -- min(estimate bound, machine bound), NOT the estimate bound
# alone.  The estimate is a LOWER bound (see MEM_PER_CELL), so a ceiling taken from it
# alone sits BELOW what the run legitimately needs: taken from the earlier, too-low
# B/cell it was 4244 MB while a real child on this geometry reached VmHWM 5279 MB,
# i.e. it would have killed a healthy run on a memory-rich host.
#   estimate bound  1.25 x estimate + 256 MB (25 % slack + interpreter/geometry floor);
#                   this is what trips first on a memory-rich host.
#   machine bound   0.9 x the MemAvailable read here, at gate time: leave the host 10 %
#                   and never let a watchdog allow more than the machine has.
# The smaller wins and the reason is printed, so the operator can see which bound it was.
MEM_EST_MB="$(awk -v e="$MEM_EST_GIB" 'BEGIN { printf "%.0f", e * 1024 }')"
MEM_EST_CEIL_MB="$(awk -v c="$CELLS" -v b="$MEM_PER_CELL" 'BEGIN { printf "%d", (c * b / 1048576.0) * 1.25 + 256 }')"
MEM_MACH_CEIL_MB="$(awk -v a="$MEM_AVAIL_GIB" 'BEGIN { printf "%d", a * 1024 * 0.9 }')"
if [ -n "${DISPERSION_MEM_CEIL_MB:-}" ]; then
    MEM_CEIL_MB="$DISPERSION_MEM_CEIL_MB"
    MEM_CEIL_WHY="OPERATOR OVERRIDE: DISPERSION_MEM_CEIL_MB=$MEM_CEIL_MB MB supersedes both bounds (estimate $MEM_EST_CEIL_MB MB, machine $MEM_MACH_CEIL_MB MB)"
elif [ "$MEM_EST_CEIL_MB" -le "$MEM_MACH_CEIL_MB" ]; then
    MEM_CEIL_MB="$MEM_EST_CEIL_MB"
    MEM_CEIL_WHY="FROM THE ESTIMATE: 1.25 x $MEM_EST_MB MB + 256 MB = $MEM_EST_CEIL_MB MB, which is below the machine's 0.9 x $MEM_AVAIL_GIB GiB = $MEM_MACH_CEIL_MB MB"
else
    MEM_CEIL_MB="$MEM_MACH_CEIL_MB"
    MEM_CEIL_WHY="FROM THE MACHINE: 0.9 x MemAvailable-at-start $MEM_AVAIL_GIB GiB = $MEM_MACH_CEIL_MB MB, which is below the estimate's 1.25 x $MEM_EST_MB MB + 256 MB = $MEM_EST_CEIL_MB MB"
fi
DUMP_MB="$(awk -v st="$NST" -v ny="$NY" -v nz="$NZ" 'BEGIN { printf "%d", (st * ny * nz * 115) / 1048576 + 1 }')"
NEED_MB=$(( DUMP_MB + 50 ))
free_mb="$(awk -v k="$(_free_kb)" 'BEGIN { printf "%d", k / 1024 }')"

say ""
say " RESOURCES (gated here, before the first step)"
say "   cells     $CELLS = nx $NX x ny $NY x nz $NZ   (ratio to the nc18 PEC row 696960:"
say "             $(awk -v c="$CELLS" 'BEGIN { printf "%.3f", c / 696960 }')x)"
say "   steps     warm $WARM + guard $GUARD + acc $ACC = $NSTEPS"
say "   nominal   idle-host $RATE s/cell-step -> $NOMINAL s ($(hms "$NOMINAL"))"
say "             MEASURED  $RATE_OBS s/cell-step -> $NOMINAL_OBS s ($(hms "$NOMINAL_OBS"))"
say "             (2026-11-30 prod Run 1: 4537/5100 steps in ~580 s.  The budget is the SECOND"
say "              number: the first is ~1.5x optimistic because that host was not idle.)"
say "             (the run prints its MEASURED wall time, so neither is ever quoted)"
say "   watchdog  stall limit DERIVED from the child: max(${STALL_FLOOR_S} s floor, 3 x its own observed"
say "             print period x 1.5), and a kill needs NO new step count AND NO CPU over that"
say "             window; ${STALL_NOPRINT_S} s until it has printed two step counts.  Absolute cap ${CAP_S} s"
say "             (overrides: DISPERSION_STALL_FLOOR_S, DISPERSION_STALL_NOPRINT_S, DISPERSION_CAP_S)"
say "   memory    estimate $MEM_EST_MB MB = $MEM_EST_GIB GiB = $CELLS cells x ${MEM_PER_CELL} B/cell"
say "             MEASURED LOWER BOUND (VmHWM $MEM_HWM_MEASURED_MB MB at $MEM_CELLS_MEASURED cells, 2026-11-30):"
say "             a real child on this geometry held $MEM_HWM_MEASURED_MB MB 15 s in, so ${MEM_PER_CELL} B/cell is a FLOOR --"
say "             the true peak is at least this, and this gate is not an upper bound."
say "             Provenance: temp/box_width/provenance/DISPERSION_NSUB12_MEMORY.md and"
say "             DISPERSION_NSUB12_POSTRUN_TEST.md 7 ($MEM_PER_CELL is DISPERSION_MEM_PER_CELL;"
say "             override it with a wall-clock VmHWM once one exists)."
say "             watchdog  the solve child is TERMed when its VmHWM exceeds $MEM_CEIL_MB MB"
say "             ($(awk -v m="$MEM_CEIL_MB" 'BEGIN { printf "%.2f", m / 1024 }') GiB)"
say "             ceiling   $MEM_CEIL_WHY"
say "             MemAvailable $MEM_AVAIL_GIB GiB   85 % of it $(awk -v a="$MEM_AVAIL_GIB" 'BEGIN { printf "%.2f", 0.85 * a }') GiB"
say "             headroom $MEM_HEAD_GIB GiB   -> $([ "$MEM_OK" -eq 1 ] && echo 'FITS' || echo 'DOES NOT FIT')"
say "   disk      dump ~$DUMP_MB MB, gate needs $NEED_MB MB; free $free_mb MB"
if [ "$MEM_OK" -eq 0 ] || { [ "${free_mb:-0}" -gt 0 ] && [ "${free_mb:-0}" -lt "$NEED_MB" ]; }; then
    say ""
    if [ "$PLAN" -eq 1 ]; then FIT_LABEL="WOULD FAIL"; else FIT_LABEL="FATAL"; fi
    say "  $FIT_LABEL   the box does not fit.  The arithmetic, plainly:"
    say "              $CELLS cells x ${MEM_PER_CELL} B/cell = $MEM_EST_MB MB = $MEM_EST_GIB GiB needed,"
    say "              MemAvailable $MEM_AVAIL_GIB GiB; this gate allows 85 % of it = $(awk -v a="$MEM_AVAIL_GIB" 'BEGIN { printf "%.2f", 0.85 * a }') GiB."
    say "              What would fit at ${MEM_PER_CELL} B/cell: $(awk -v a="$MEM_AVAIL_GIB" -v b="$MEM_PER_CELL" 'BEGIN { printf "%.0f", 0.85 * a * 1073741824.0 / b }') cells"
    say "              (this box is $CELLS, i.e. $(awk -v a="$MEM_AVAIL_GIB" -v b="$MEM_PER_CELL" -v c="$CELLS" 'BEGIN { printf "%.2f", c * b / (0.85 * a * 1073741824.0) }')x that)."
    say "          Escalation, in this order, and"
    say "          NEVER applied silently -- each one changes the experiment:"
    say "            (a) free host memory (close the other solves) and re-run;"
    say "            (b) --n-clean 12 -> ny $(( N_STRIP + 2 * ( 12 * FAC ) )) -> $(( NX * ( N_STRIP + 2 * ( 12 * FAC ) ) * NZ )) cells, a"
    say "                narrower clean box: a different geometry, not this test;"
    say "            (c) a shorter box (fewer x cells): a different box again."
    if [ "$PLAN" -eq 1 ]; then
        say "          plan/dry run: reported only; nothing is run here, so nothing is refused."
    else
        say "          Nothing was run."
        say " STATUS  FAILED (rc 2)"
        say "================================================================"
        exit 2
    fi
fi

# --- the recorded reference, and the rule this run is read by ----------------
say ""
say " RECORDED REFERENCE (quoted, not re-run here)"
say "   guarded row    n_clean $N_CLEAN0 = $MM_CLEAR mm, guard 1350, PEC walls, ny 48"
say "                  (n_sub $N_SUB0, h 0.2666667 mm):  ppm $ANCHOR_G_PPM"
say "                  alpha_lin $REF_ALPHA Np/m   amp_taper $REF_TAPER %"
say "                  dump $ANCHOR_DUMP"
if [ -s "$ROOT/$ANCHOR_DUMP" ]; then
    say "                  on disk: $(wc -c <"$ROOT/$ANCHOR_DUMP") bytes"
else
    say "                  NOT on disk -- the reference above is a quoted number only, and"
    say "                  this run cannot re-check it.  That does not stop the reading:"
    say "                  the R1/R2 predictions are pre-declared numbers."
fi
say "   same box, guard off   TEM tag=$ANCHOR_U_TAG  ppm $ANCHOR_U_PPM, so the guard is"
say "                  worth $ANCHOR_DELTA_PPM ppm on this estimator.  Read from"
say "                  $ANCHOR_RED at run time; nothing is re-reduced here."
say ""
say " VERDICT RULE (fixed before the run; nothing below may be re-worded later)"
say "   0. VALIDITY.  The run counts only if the dump exists and is non-empty, the solve log"
say "      carries one 'SETTLE verdict:' line, and settle_reduce.py printed a 'TEM' line with"
say "      a ppm and an alpha_lin.  Missing any of these, nothing is read."
say "   1. SETTLEDNESS.  If the reducer's beta drift |ppm_half_first - ppm_half_second|"
say "      exceeds $SETTLE_TOL * |ppm| (or the drift is unavailable) the record is UNSETTLED:"
say "      the ppm is printed but not quoted, and the answer is 'grow the guard', not"
say "      anything about dispersion.  The solve's own 'SETTLE verdict:' line is printed too"
say "      and both must agree before the number is quotable."
say "   2. ONE ESTIMATOR.  This run is compared with exactly three numbers, all of them"
say "      settle_reduce.py TEM ppm on a PEC box:  the reference $ANCHOR_G_PPM (n_sub $N_SUB0,"
say "      h 0.2666667 mm) and the two pre-declared predictions $PRED_INV / $PRED_QUART."
say "      No CE2/flux number is an input here."
say "   3. BAND.  TARGET = $TARGET ppm (DISPERSION_TARGET_PPM).  The predictions are $PRED_GAP ppm"
say "      apart, so a band narrower than half of that distinguishes them; a band that is"
say "      WIDER cannot, and the script prints the band it used.  The band is NOT armed by"
say "      a recorded repeat of either box on disk -- there is none."
say "   4. R1 / R2 / R3."
say "      R1 INVARIANT   |ppm - ($PRED_INV)| <= $TARGET  -> the excess belongs to the fixed"
say "                     physical box, not to h; h^2 scaling is ruled out at this band."
say "      R2 QUARTERED   |ppm - ($PRED_QUART)| <= $TARGET  -> consistent with h^2 numerical"
say "                     dispersion; the reference is (mostly) a discretisation artefact."
say "      R3 NEITHER     anything else: both distances printed, no claim made."
say "   5. SCOPE.  Both boxes are PEC-walled in y, so this run says NOTHING about the PML,"
say "      the absorber, or any absorption budget.  It also cannot see which part of a"
say "      fixed-box excess is physical: it only separates 'moves with h' from 'does not'."
say "      No answer here may be announced before the record exists."

# --- plan / dry-run: derive everything, run nothing, write nothing -----------
if [ "$PLAN" -eq 1 ]; then
    say "================================================================"
    say " THE BOX (resolved by boxstudy at --n-sub $N_SUB; this is what gets built)"
    say "   n_strip   $N_STRIP = $STRIP0 x $FAC production cells   (CLI --strip-cells $STRIP0)"
    say "   n_clean   $N_CLEAN = $N_CLEAN0 x $FAC                  (CLI --n-clean $N_CLEAN0)"
    say "   n_pml     $N_PML = $PML0 x $FAC   n_ref $N_REF   n_air $N_AIR   n_top $N_TOP"
    say "   n_sub     $N_SUB   cell $H_CELL m   dt $DT s   k_strip $K_STRIP (strip on node k=$K_STRIP)"
    say "   ny        $NY = n_strip + 2*n_clean = $N_STRIP + 2*$N_CLEAN   (PEC walls: no lateral layer)"
    say "   nz        $NZ = n_sub + n_air + n_top = $N_SUB + $N_AIR + $N_TOP"
    say "   nx        $NX = n_pml + n_ref + n_line = $N_PML + $N_REF + $N_LINE   (production 440 x $FAC)"
    say "   strip     y nodes $J0..$J1 INCLUSIVE for the reduce (j0 = n_clean = $J0, j1 = j0 + n_strip)"
    say "   stations  $NST = $XF..$XL cells, one plane per cell (production 406 -> $NST at n_sub $N_SUB)"
    say "   cells     $CELLS"
    say "   dump      $DUMP"
    say "   guard     $GUARD steps = $GUARD_SECS s = $GUARD_PERIODS RF periods (T0 1.71592e-10 s)"
    say "   nsteps    $WARM + $GUARD + $ACC = $NSTEPS"
    say ""
    say " WHAT WOULD RUN"
    if [ "$DRY" -eq 1 ]; then
        printf '   python3 %q --variant base --n-sub %s --strip-cells %s --n-pml %s --n-clean %s --pec-walls --n-guard %s --npz-out %q%s >>%q 2>&1\n' \
            "$ROOT/tools/host/box/boxstudy.py" "$N_SUB" "$STRIP0" "$PML0" "$N_CLEAN0" "$GUARD" \
            "$ROOT/$DUMP.part.npz" "${CKPT_FLAGS:+ $CKPT_FLAGS}" "$SOLVELOG"
    else
        say "   python3 tools/host/box/boxstudy.py --variant base --n-sub $N_SUB --strip-cells $STRIP0 \\"
        say "       --n-pml $PML0 --n-clean $N_CLEAN0 --pec-walls --n-guard $GUARD \\"
        say "       --npz-out $DUMP.part.npz"
        say "   (renamed to $DUMP only if the run and its dump check pass)"
    fi
    printf '   python3 %q --warm %s --acc %s --tag sub%s --ny %s --nz %s --k-strip %s --strip %s %s %q\n' \
        "$ROOT/tools/host/box/settle_reduce.py" "$WARM" "$ACC" "$N_SUB" "$NY" "$NZ" \
        "$K_STRIP" "$J0" "$J1" "$ROOT/$DUMP"
    say ""
    say "   note the CLI counts are PRODUCTION cells ($STRIP0/$N_CLEAN0/$PML0), not the resolved"
    say "   $N_STRIP/$N_CLEAN/$N_PML: boxstudy applies the n_sub factor AFTER the override."
    if [ -s "$ROOT/$DUMP" ] && [ -z "$DUMP_WHY" ]; then
        say "   the dump is already on disk ($(wc -c <"$ROOT/$DUMP") bytes) and it is a complete"
        say "   record: the solve WOULD be skipped and only the reduce run (--force re-solves)."
    elif [ -n "$DUMP_WHY" ]; then
        say "   the dump on disk is NOT a complete record ($DUMP_WHY): the solve WOULD run,"
        say "   and the file would first be moved aside to <dump>.rejected-<UTC> (never deleted)."
    fi
    say ""
    say " THE TWO READINGS, side by side"
    say "   reference (n_sub $N_SUB0, h 0.2666667 mm)   ppm $ANCHOR_G_PPM"
    say "   R1 invariant  (h/$FAC, same box)          ppm $PRED_INV"
    say "   R2 quartered  (h^2 dispersion)            ppm $PRED_QUART"
    say "   band $TARGET ppm; the predictions are $PRED_GAP ppm apart"
    say ""
    say " COST  idle-host $RATE s/cell-step -> $NOMINAL s ~ $(hms "$NOMINAL"); MEASURED-rate $RATE_OBS"
    say "       s/cell-step -> $NOMINAL_OBS s ~ $(hms "$NOMINAL_OBS").  The budget is the SECOND number: the"
    say "       first is ~1.5x optimistic because that host was not idle.  The watchdog stall limit"
    say "       is DERIVED: max($STALL_FLOOR_S s floor, 3 x the child's own observed print period x 1.5),"
    say "       and a kill needs no new step count AND no CPU over that window; ${STALL_NOPRINT_S} s before"
    say "       the first interval exists.  Absolute cap $CAP_S s."
    say ""
    say " NOTE  settle_reduce.py's own SETTLE line reports nsteps = warm + acc = $(( WARM + ACC )),"
    say "       because the reducer does not know about the guard.  The RECORD is $NSTEPS steps;"
    say "       every nsteps this script quotes comes from its own CLEAR line, not from the"
    say "       reducer."
    say " NOTE  settle_reduce.py's MODEL block models the UNGUARDED turn-on, so on a guarded row"
    say "       it is not a prediction of that row.  It stays in the reduce file because it is"
    say "       the dump's own output, and it is never tabulated here."
    say " NOTE  settle_reduce.py:98 hardcodes a 48-cell y slice for pair3_*.  That is the full"
    say "       transverse plane only at ny 48, so at ny $NY it is a different, off-centre"
    say "       estimator: SETTLE2 pair3_* are suppressed from this script's echo and the"
    say "       reason is written into the reduce file."
    say " NOTE  settle_reduce.py:36 hardcodes CELL = 2.6666667e-4 m.  At h/2 that is harmless:"
    say "       laplace_tem()'s stencil is 4/-1 (h never enters the matrix), the stations come"
    say "       from the dump's plane_station_x, and cell only reaches _capacitance() (not"
    say "       printed here).  See the header."
    say "================================================================"
    say " STATUS  ok ($([ "$DRY" -eq 1 ] && echo 'dry run' || echo 'plan') -- nothing run)"
    exit 0
fi

# --- live progress -----------------------------------------------------------
# The child's own line is the only trustworthy clock:
#   step 1275/10200  12.50%  elapsed 640.1 s  eta 4454 s
# boxstudy prints it every 25 steps.
progress_fields() {   # progress_fields <log> <nsteps>
    awk -v total="$2" '
        $1 == "step" && $2 ~ /^[0-9]+\/[0-9]+$/ { last = $0; have = 1 }
        END {
            if (!have) { printf "0\t?\t?\t?\t?\n"; exit }
            split(last, f, " ")
            pct = f[3]; gsub(/%/, "", pct)
            printf "1\t%s\t%s\t%s %s\t%s %s\n", pct, f[2], f[5], f[6], f[8], f[9]
        }' "$1" 2>/dev/null
}
last_step_n() {   # last_step_n <log> -> the last step number the child printed, or empty
    # THE STEP COUNT IS THE PROGRESS CLOCK.  Every progress line carries a new
    # elapsed/eta whether or not a step was taken, so the LINE is not evidence and the
    # NUMBER is: this is what the stall watchdog below is keyed on.
    awk '$1 == "step" && $2 ~ /^[0-9]+\/[0-9]+$/ { split($2, a, "/"); last = a[1] }
         END { print last }' "$1" 2>/dev/null
}
# --- the child's own vital signs ---------------------------------------------
# CLK_TCK is the kernel's USER_HZ, the unit of /proc/PID/stat fields 14/15.  It is 100
# on every Linux we run on, but it is READ rather than assumed: hardcoding it is how a
# CPU-liveness test silently reads zero and declares a healthy child wedged.
CLK_TCK="$(getconf CLK_TCK 2>/dev/null)"
case "$CLK_TCK" in ''|*[!0-9]*) CLK_TCK=100 ;; esac
[ "$CLK_TCK" -gt 0 ] 2>/dev/null || CLK_TCK=100
# --- which procfs -------------------------------------------------------------
# Every PER-PID read below (stat, status, oom_score_adj, cmdline) goes through
# PROC_ROOT instead of a literal /proc, so a test can point them at a stub tree
# (DISPERSION_PROC_ROOT) without touching the real one.  Production never sets it.
# The SYSTEM-WIDE files are deliberately NOT rerouted: /proc/meminfo still decides the
# memory gate, because a test that could move that too could make the gate "FITS" for
# a box that does not fit, and that is not a thing a test should be able to do.
PROC_ROOT="${DISPERSION_PROC_ROOT:-/proc}"
PROC_ROOT="${PROC_ROOT%/}"
[ -n "$PROC_ROOT" ] || PROC_ROOT=/proc

proc_stat() {    # proc_stat <pid> -> "<state> <utime+stime ticks>"; empty if the pid is gone
    # Field 3 of /proc/PID/stat is the state letter, 14 and 15 are utime and stime.  The
    # comm field (2) is parenthesised and may contain spaces and ')' -- "(my ) prog)" --
    # so the split is anchored on the LAST ')' in the line, never on a fixed index.
    awk '{
        i = 0
        for (k = 1; k <= length($0); k++) if (substr($0, k, 1) == ")") i = k
        if (i == 0) exit
        n = split(substr($0, i + 1), f, " ")
        if (n < 13) exit
        printf "%s %d\n", f[1], f[12] + f[13]
    }' "$PROC_ROOT/$1/stat" 2>/dev/null
}
proc_rss_mb() {  # proc_rss_mb <pid> -> VmRSS in MB, rounded; empty if the pid is gone
    awk '/^VmRSS:/ { printf "%d\n", ($2 + 512) / 1024; exit }' "$PROC_ROOT/$1/status" 2>/dev/null
}

# --- the OOM protection -------------------------------------------------------
# oom_protect <pid> -- prints ONE [oom] line (plus the remedy line when the write was
# refused for want of privilege) and ALWAYS returns 0: a launch must never fail because
# the protection did.  -1000 is the floor of oom_score_adj (its real floor is the
# process's oom_score_adj_min, which is -1000 only for a process that already had it),
# and lowering the score below its current value needs CAP_SYS_RESOURCE -- root, or
# sudo.  An unprivileged launcher is refused with EACCES and the run stays killable.
# The value on the success line is READ BACK from the kernel, not echoed from here: if
# the write silently did not take, the line says so instead of claiming protection.
OOM_ADJ=-1000
oom_protect() {
    local pid="$1" f="$PROC_ROOT/$1/oom_score_adj" back msg rc priv st
    # A finished child is not protected.  kill -0 still succeeds on a zombie, so the
    # state letter from /proc/PID/stat is what decides -- and this line must not claim
    # to have protected a pid that has already gone (the launcher reports the exit
    # below as [died], never as a stall).
    st="$(proc_stat "$pid")"
    st="${st%% *}"
    if [ "$st" = "Z" ]; then
        say "[oom]  nothing to protect: pid $pid had already exited when oom_score_adj was set (state Z in $PROC_ROOT/$pid/stat)"
        return 0
    fi
    if [ ! -e "$f" ]; then
        if kill -0 "$pid" 2>/dev/null; then
            say "[oom]  NOT protected: $f does not exist on this kernel, so oom_score_adj cannot be set (it arrived in 2.6.36; an older kernel, or a procfs mounted without it) -- this run is killable by earlyoom/systemd-oomd"
        else
            say "[oom]  nothing to protect: pid $pid had already left procfs before oom_score_adj could be set ($f does not exist)"
        fi
        return 0
    fi
    msg="$( { printf '%s\n' "$OOM_ADJ" >"$f"; } 2>&1 )"
    rc=$?
    back="$(cat -- "$f" 2>/dev/null)"
    if [ "$rc" -eq 0 ] && [ "$back" = "$OOM_ADJ" ]; then
        say "[oom]  protected pid $pid oom_score_adj=$back (earlyoom and the kernel OOM killer will skip it)"
        return 0
    fi
    if [ "$rc" -ne 0 ]; then
        priv=0
        [ "$EUID" -eq 0 ] || priv=1                     # only root can lower the score
        case "$msg" in *enied*|*ermitted*|*ermission*) priv=1 ;; esac
        case "$msg" in *ead-only*)
            # A read-only procfs (a container's, a read-only remount) is NOT a
            # privilege problem and sudo would not fix it, so it is not offered.
            say "[oom]  NOT protected: $f is on a read-only procfs here, so oom_score_adj cannot be written -- this run is killable by earlyoom/systemd-oomd"
            say "        sudo would not fix it: the procfs is read-only, not the privilege (the kernel said: ${msg:-no message})"
            return 0 ;;
        esac
        if [ "$priv" -eq 1 ]; then
            say "[oom]  NOT protected: cannot lower oom_score_adj without privilege -- this run is killable by earlyoom/systemd-oomd"
            say "        relaunch as: sudo -E bash $SELF$RELAUNCH_ARGS   (the kernel said: ${msg:-no message})"
        else
            say "[oom]  NOT protected: writing $OOM_ADJ to $f failed (${msg:-no message from the kernel}) -- this run is killable by earlyoom/systemd-oomd"
        fi
        return 0
    fi
    # The write returned 0 and the value did not stick: report what the kernel holds.
    say "[oom]  NOT protected: wrote $OOM_ADJ to $f but the kernel reads back '${back:-nothing}', so this run is killable by earlyoom/systemd-oomd"
    return 0
}
stall_eff_of() { # stall_eff_of <longest observed print interval s> <floor s> -> limit s
    awk -v p="$1" -v f="$2" 'BEGIN { v = 3 * p * 1.5; if (v < f) v = f; printf "%d\n", v + 0.5 }'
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
render_progress() {   # render_progress <tag> <eta_nominal> <t0> <nsteps> <stall_eff>
    local tag="$1" eta="$2" t0="$3" total="$4" steff="${5:-?}"
    local have pct n el et now wall left pctnum est line
    IFS=$'\t' read -r have pct n el et < <(progress_fields "$RUNLOG" "$total")
    now=$(date +%s)
    wall=$(( now - t0 ))
    est=""
    if [ "$have" = "1" ] && [ "$et" != "?" ] && [ "$el" != "?" ]; then
        pctnum="${pct%%.*}"; [ -z "$pctnum" ] && pctnum=0
        el="${el% s}"; et="${et% s}"
        line="step $n"
    else
        # No solver line yet (imports, geometry build, the first 25 steps):
        # drive the bar from wall time against the projection and LABEL it, so a
        # projected number is never mistaken for a measured one.
        est="ESTIMATE "
        pctnum=$(( eta > 0 ? wall * 100 / eta : 0 ))
        [ "$pctnum" -gt 99 ] && pctnum=99
        el="$wall"
        left=$(( eta - wall )); [ "$left" -lt 0 ] && left=0
        et="$left"
        line="?/$total"
    fi
    # STALL_eff is printed on the line that it governs: a limit you cannot see is a limit
    # you cannot argue with when it fires.  The [heartbeat] line that used to live here is
    # gone on purpose -- proof of life is now the [hb] line in the run log, one per
    # PROGRESS_EVERY, carrying CPU and state rather than a repeated step number.
    if [ -t 1 ]; then
        printf '\r  %-7s [%s] %3d%%  %-14s elapsed %6s s  eta %6s s  stall %4s s %s   ' \
            "$tag" "$(bar "$pctnum" 20)" "$pctnum" "$line" "$el" "$et" "$steff" "$est"
    else
        if [ $(( now - LASTSHOW )) -ge "$PROGRESS_EVERY" ] || [ "$LASTSHOW" -eq 0 ]; then
            printf '  %-7s [%s] %3d%%  %-14s elapsed %6s s  eta %6s s  stall %4s s %s\n' \
                "$tag" "$(bar "$pctnum" 20)" "$pctnum" "$line" "$el" "$et" "$steff" "$est"
            LASTSHOW=$now
        fi
    fi
}

# --- interruption ------------------------------------------------------------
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
    say "            nothing was recorded as done; the dump (if any) is incomplete"
    if [ -n "${CKPT_DIR:-}" ]; then
        say "            interrupted -- resume with the SAME command plus CKPT_DIR=$CKPT_DIR CKPT_RESUME=1"
        say "            (continues from the newest checkpoint; the reduce file is APPENDED to, not wiped)"
    else
        say "            interrupted -- no checkpoint (CKPT_DIR unset), so a rerun RESTARTS from step 0"
    fi
    exit 130
}
trap on_signal INT TERM

# --- giving the artefacts back under sudo ------------------------------------
# A run started with `sudo -E bash <script>` writes every artefact as root, which
# leaves the operator unable to overwrite, reduce or delete their own output without
# another sudo.  When (and only when) this is a sudo run -- EUID 0 with SUDO_USER set
# to a real, different, existing user -- the files THIS RUN writes are handed back on
# exit.  Only files, never directories: $OUT may be a directory the operator owns and
# --tee can put the launcher log next to the repo root, so a directory chown here would
# silently take ownership of things this run did not create.  Every path is built from
# this run's own variables, and symlinks and the /dev sinks are skipped: chown follows
# symlinks, which would be a way to write outside the run.  A failed chown prints one
# line and never changes the exit status -- losing ownership is a nuisance, turning a
# finished ten-hour solve into a failure is not.
chown_outputs() {
    local f
    [ "$EUID" -eq 0 ] || return 0
    [ -n "${SUDO_USER:-}" ] || return 0
    [ "$SUDO_USER" != "root" ] || return 0
    id -u "$SUDO_USER" >/dev/null 2>&1 || return 0
    for f in "$ROOT/$DUMP" "$ROOT/$DUMP.part.npz" "$RED" "$SOLVELOG" "$RUNLOG" "$LOG"; do
        case "$f" in ''|/dev/null|/dev/stdout|/dev/stderr|/dev/zero) continue ;; esac
        [ -e "$f" ] || continue
        [ -L "$f" ] && continue
        chown "$SUDO_USER:" "$f" 2>/dev/null || \
            printf '[chown] %s is still owned by root: chown to %s failed\n' "$f" "$SUDO_USER" >&2
    done
    return 0
}
trap chown_outputs EXIT

# A resume APPENDS: the reduce text of an earlier attempt is EVIDENCE and relaunching
# must not destroy it.  A fresh run truncates, exactly as before.
if [ "${CKPT_RESUME:-0}" = 1 ] && [ -s "$RED" ]; then
    printf '\n===== %s  RESUME (CKPT_DIR=%s, CKPT_RESUME=1) -- the reduce text above is from an EARLIER attempt and is KEPT =====\n\n' \
        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${CKPT_DIR:-?}" >>"$RED"
else
    : >"$RED"
fi
fail=0
TAG="sub${N_SUB}"
ELAPSED=""

say ""
say "----------------------------------------------------------------"
say "[solve] $TAG  n_sub $N_SUB  cell $H_CELL m  ny $NY  nz $NZ  nx $NX"
say "            strip nodes $J0..$J1 (inclusive), k_strip $K_STRIP"
say "            cells $CELLS   steps $WARM + $GUARD + $ACC = $NSTEPS"
say "            nominal   idle-host ${NOMINAL} s ($(hms "$NOMINAL")) at $RATE s/cell-step"
say "            MEASURED  ${NOMINAL_OBS} s ($(hms "$NOMINAL_OBS")) at $RATE_OBS s/cell-step  <- the budget"
say "            watchdog  stall limit derived live: max(${STALL_FLOOR_S} s floor, 3 x observed print"
say "                      period x 1.5), ${STALL_NOPRINT_S} s until a period exists;  kill needs no new"
say "                      step count AND no CPU;  absolute cap ${CAP_S} s"
say "            dump ${DUMP}.part.npz  (renamed to $DUMP only on a clean solve)"

if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ] && [ -z "$DUMP_WHY" ]; then
    say "[skip] $TAG: dump already present ($(wc -c <"$ROOT/$DUMP") bytes) and it is a complete record -- reducing it only (--force re-solves)"
else
    if [ -n "$DUMP_WHY" ] && [ "$FORCE" -eq 0 ]; then
        REJ="$ROOT/$DUMP.rejected-$(date -u '+%Y%m%dT%H%M%SZ')"
        if mv -- "$ROOT/$DUMP" "$REJ"; then
            say "[reject] $TAG: the dump on disk is NOT a complete record: $DUMP_WHY"
            say "            moved it aside to $REJ (never deleted) and re-solving"
        else
            say "[abort] $TAG: the dump on disk is not a complete record ($DUMP_WHY) and it could not"
            say "        be moved aside to $REJ -- refusing to solve over it"
            say " STATUS  FAILED (rc 1)"
            say "================================================================"
            exit 1
        fi
    elif [ -s "$ROOT/$DUMP" ]; then
        say "[force] $TAG: existing dump ($(wc -c <"$ROOT/$DUMP") bytes) will be overwritten"
    fi
    # A killed attempt leaves $DUMP.part.npz behind.  It is NOT a record (boxstudy writes
    # it only at the END of a clean solve, and a kill mid-save can leave it truncated), so
    # it is moved aside -- never deleted, and never mistaken for this run's output.
    if [ -e "$ROOT/$DUMP.part.npz" ]; then
        PARTOLD="$ROOT/$DUMP.part.npz.rejected-$(date -u '+%Y%m%dT%H%M%SZ')"
        if mv -- "$ROOT/$DUMP.part.npz" "$PARTOLD"; then
            say "[stale] $TAG: an earlier attempt left $DUMP.part.npz behind (a partial write, not a"
            say "            record): moved it aside to ${PARTOLD#"$ROOT/"} (never deleted); this run writes a new one"
        else
            say "[abort] $TAG: $DUMP.part.npz is left over from an earlier attempt and it could not be"
            say "        moved aside to ${PARTOLD#"$ROOT/"} -- refusing to solve over it"
            say " STATUS  FAILED (rc 1)"
            say "================================================================"
            exit 1
        fi
    fi
    RUNLOG="$SOLVELOG"
    : >"$RUNLOG"
    LASTSHOW=0
    t0=$(date +%s)
    # THE DUMP IS NOT WRITTEN TO ITS FINAL NAME.  np.savez appends ".npz" to a name that
    # does not already end in it, so the temp name must END in ".npz": hence DUMP.part.npz.
    # A kill (or a crash) mid-save leaves a truncated npz behind, and at the final name
    # that file passes a `-s` test and the next run would skip the solve and reduce
    # garbage.  Written to the part name and renamed below, only for a clean solve, the
    # final name can only ever hold a record.
    # SIGHUP.  The solve is a ten-hour job, so closing the terminal (or losing the
    # ssh session) must not kill it -- but the pid-based watchdog below reads
    # $PROC_ROOT/$CHILD/stat and kill -0 "$CHILD", so whatever detaches the child must
    # NOT insert a process between this script and python3: $! has to be the solver.
    # nohup is exactly that: it ignores SIGHUP and then EXECs the command IN PLACE, so
    # the pid is unchanged.  It is used as a PREFIX on the command line (never as a
    # wrapper function, never `setsid -f`, never `sh -c`): setsid is not on every box
    # and, when it is not already the process-group leader, it FORKS, which would make
    # $! the wrapper and every liveness read below a read of the wrong process.  If
    # nohup is missing DETACH is empty, the expansion below vanishes, and the run is
    # plain-backgrounded -- the [hup] line then says it will die with the terminal
    # instead of leaving that to be discovered ten hours later.
    # CKPT_ARGS is EMPTY unless CKPT_DIR was in the environment, so on a default launch
    # the expansion below vanishes and this argv is byte-identical to today's.
    ${DETACH:+"$DETACH"} python3 "$ROOT/tools/host/box/boxstudy.py" --variant base --n-sub "$N_SUB" \
        --strip-cells "$STRIP0" --n-pml "$PML0" --n-clean "$N_CLEAN0" --pec-walls \
        --n-guard "$GUARD" --npz-out "$ROOT/$DUMP.part.npz" \
        ${CKPT_ARGS[@]+"${CKPT_ARGS[@]}"} >>"$RUNLOG" 2>&1 &
    CHILD=$!
    say "[run]  $TAG launched pid $CHILD  $(date -u '+%H:%M:%S') UTC  log $OUT/dispersion_nsub12_solve.log"
    # Claim nothing is assumed above: read the child's OWN cmdline back.  If it carries
    # boxstudy.py then $CHILD really is the solver and the whole watchdog is sound; if
    # it does not, a wrapper got in and the CPU-liveness key is reading the wrapper, so
    # say so now rather than mis-diagnosing a stall later.  An unreadable cmdline (the
    # child is already gone, or a stub PROC_ROOT has no entry) is reported as nothing
    # at all -- silence is the only honest output when there is no evidence either way.
    CHILD_CMD="$(tr '\0' ' ' <"$PROC_ROOT/$CHILD/cmdline" 2>/dev/null)"
    case "$CHILD_CMD" in
        '')
            ;;
        *boxstudy.py*)
            if [ -n "$DETACH" ]; then
                say "[hup]  pid $CHILD is the solver itself (its cmdline carries boxstudy.py) and it runs under $DETACH: SIGHUP is"
                say "       ignored, so a closed terminal or a dropped ssh session does not kill it, and kill -0 /"
                say "       $PROC_ROOT/$CHILD/stat still name the solver, so the watchdog keeps reading the right process"
            else
                say "[hup]  pid $CHILD is the solver itself (its cmdline carries boxstudy.py) but nohup was not found on this"
                say "       box, so SIGHUP WILL kill it when the terminal closes -- rerun it under setsid/nohup by hand if"
                say "       the session is not going to stay open"
            fi
            ;;
        *)
            say "[hup]  WARNING: pid $CHILD has cmdline '$CHILD_CMD', which does not carry boxstudy.py -- a wrapper sits"
            say "       between this script and the solver, so kill -0 and the CPU-liveness key below are watching the"
            say "       wrapper, and the stall diagnosis that follows is about the wrong process"
            ;;
    esac
    oom_protect "$CHILD"
    LAST_STEP=""                # the last step count the child reported
    LAST_PROGRESS=$t0           # the STEP clock: reset ONLY by a NEW step count
    KILLED=""                   # "" | mem | stall | cap
    STEP_HIST=""                # timestamps of the last STEP_HIST_N new step counts
    CPU_PREV_TK=""              # child (utime+stime) at the previous poll, in ticks
    CPU_TK=0
    CPU_ADV_TS=$t0              # wall time when the child's CPU tick count last moved
    STEP_SILENT=0
    CPU_SILENT=0
    STALL_MAX=0                 # longest of the last 8 observed print intervals
    STEP_S=0                    # rolling s/step over that same window
    STALL_EFF=$STALL_NOPRINT_S  # no observed period yet -> the no-print limit
    HB_LAST=$(( t0 - PROGRESS_EVERY ))   # first poll emits a heartbeat
    SLOW_LAST=0
    BLK_LAST=0
    while kill -0 "$CHILD" 2>/dev/null; do
        sleep "$POLL"
        NOW=$(date +%s)
        # --- the child's own vital signs, read before anything is believed ----
        PS="$(proc_stat "$CHILD")"
        if [ -z "$PS" ]; then
            # ESRCH: /proc/PID/stat is gone.  The child is not quiet, it is ABSENT --
            # and this is the real test, because kill -0 still succeeds on a zombie.
            # The exit is reported below as "died", never as a stall.
            break
        fi
        PS_STATE="${PS%% *}"
        CPU_TK="${PS##* }"
        STEP_N="$(last_step_n "$RUNLOG")"
        if [ -n "$STEP_N" ] && [ "$STEP_N" != "$LAST_STEP" ]; then
            LAST_STEP="$STEP_N"
            LAST_PROGRESS=$NOW
            STEP_HIST="${STEP_HIST}${NOW}"$'\n'
            STEP_HIST="$(printf '%s' "$STEP_HIST" | tail -n "$STEP_HIST_N")"$'\n'
        fi
        # CPU LIVENESS.  utime+stime only ever grows, so a bigger number than the last
        # poll is PROOF the child ran on a CPU in between, whatever its log says.  A
        # child can be silent for ten minutes because it is slow -- a degraded block --
        # and this is the only key that tells that apart from a wedged one.
        if [ -z "$CPU_PREV_TK" ] || [ "$CPU_TK" -gt "$CPU_PREV_TK" ]; then
            CPU_ADV_TS=$NOW
        fi
        CPU_PREV_TK="$CPU_TK"
        STEP_SILENT=$(( NOW - LAST_PROGRESS ))
        CPU_SILENT=$(( NOW - CPU_ADV_TS ))
        # --- the DERIVED stall limit: max(floor, 3 x observed period x 1.5) ---
        if [ -n "$(printf '%s' "$STEP_HIST" | tr -d '[:space:]')" ]; then
            read -r STALL_MAX STEP_S <<<"$(printf '%s' "$STEP_HIST" | awk '
                NF { n++; t[n] = $1 + 0 }
                END {
                    if (n < 2) { print "0 0.00"; exit }
                    mx = 0
                    for (i = 2; i <= n; i++) { d = t[i] - t[i - 1]; if (d > mx) mx = d }
                    printf "%d %.2f\n", mx, (t[n] - t[1]) / (n - 1)
                }')"
        fi
        if [ "${STALL_MAX:-0}" -gt 0 ] 2>/dev/null; then
            STALL_EFF="$(stall_eff_of "$STALL_MAX" "$STALL_FLOOR_S")"
        else
            STALL_EFF="$STALL_NOPRINT_S"
        fi
        render_progress "$TAG" "$NOMINAL" "$t0" "$NSTEPS" "$STALL_EFF"
        # --- one heartbeat per PROGRESS_EVERY, into THIS log ------------------
        # The run log is the only place a night's evidence survives, so proof of life
        # has to land there: CPU seconds and the state letter are the two things a
        # step count alone cannot show.
        if [ $(( NOW - HB_LAST )) -ge "$PROGRESS_EVERY" ]; then
            HB_LAST=$NOW
            RSS_MB="$(proc_rss_mb "$CHILD")"
            [ -n "$RSS_MB" ] || RSS_MB="?"
            if [ "${STALL_MAX:-0}" -gt 0 ] 2>/dev/null; then
                STEP_RATE="${STEP_S} s/step"
            else
                STEP_RATE="no period yet"
            fi
            say "[hb] $TAG step ${LAST_STEP:-?}/$NSTEPS  ${STEP_RATE}  cpu $(awk -v t="$CPU_TK" -v c="$CLK_TCK" 'BEGIN { printf "%.1f", t / c }') s  rss ${RSS_MB} MB  state ${PS_STATE}  step-silent ${STEP_SILENT} s  cpu-silent ${CPU_SILENT} s  STALL_eff ${STALL_EFF} s"
        fi
        # --- RSS watchdog --------------------------------------------------
        # The gate above is an ESTIMATE; this is the enforced ceiling.  VmHWM is
        # the kernel's own high-water mark for the solve child, so it cannot miss
        # an allocation the child already made.  Over the ceiling the child is
        # TERMed (then KILLed by on_signal's pattern) and the run is recorded as
        # OOM-WATCHDOG, never as a solve that simply stopped producing lines.
        HWM_KB="$(awk '/^VmHWM:/ {print $2; exit}' "$PROC_ROOT/$CHILD/status" 2>/dev/null)"
        if [ -n "${HWM_KB:-}" ] && [ "$HWM_KB" -gt "$(( MEM_CEIL_MB * 1024 ))" ]; then
            WDG_MB=$(( HWM_KB / 1024 ))
            say "[watchdog] $TAG: VmHWM ${WDG_MB} MB exceeds the ${MEM_CEIL_MB} MB ceiling"
            say "           (DISPERSION_MEM_CEIL_MB; gate said ${MEM_EST_GIB} GiB at ${MEM_PER_CELL}"
            say "           B/cell) -- TERMing pid $CHILD.  This run is OOM-WATCHDOG, not a"
            say "           solve, and nothing may be read from its dump."
            kill -TERM "$CHILD" 2>/dev/null
            WDGD=1
            KILLED="mem"
            break
        fi
        # --- stall / cap watchdog -------------------------------------------
        # Progress is the child's STEP COUNT, not its log text: boxstudy rewrites the
        # line with a new elapsed/eta on every tick whether or not a step was taken, so
        # comparing TEXT calls a hang progress and the stall limit never fires.  A KILL
        # additionally needs the CPU key to be quiet over the same window, because "no
        # new step count" on its own is what killed a healthy solve at 87 %.
        if [ "$STEP_SILENT" -ge "$STALL_EFF" ]; then
            if [ "$PS_STATE" = "D" ]; then
                # Uninterruptible sleep: alive and blocked in the kernel (I/O, page
                # fault, swap).  Never a stall and never a kill -- it is not the
                # solver's fault, and it can come back on its own.
                if [ $(( NOW - BLK_LAST )) -ge "$STALL_EFF" ]; then
                    BLK_LAST=$NOW
                    say "[blocked] $TAG: no new step count for ${STEP_SILENT} s but state D (uninterruptible) -- alive, blocked in the kernel, NOT killing (STALL_eff ${STALL_EFF} s)"
                fi
            elif [ "$CPU_SILENT" -ge "$STALL_EFF" ]; then
                say "[stall] $TAG: no new step count for ${STEP_SILENT} s AND no CPU for ${CPU_SILENT} s -- TERMing pid $CHILD"
                say "        STALL_eff ${STALL_EFF} s = max(${STALL_FLOOR_S} s floor, 3 x ${STALL_MAX} s longest"
                say "        of the last 8 print intervals x 1.5); last step ${LAST_STEP:-none}"
                KILLED="stall"
            elif [ $(( NOW - SLOW_LAST )) -ge "$STALL_EFF" ]; then
                # Silent but burning CPU: slow, not wedged.  Worth a line, never a kill.
                SLOW_LAST=$NOW
                say "[slow]  $TAG: no new step count for ${STEP_SILENT} s (STALL_eff ${STALL_EFF} s) but the child used CPU ${CPU_SILENT} s ago -- slow, not wedged, NOT killing"
            fi
        fi
        # The wall cap is independent of the stall keys: a child blocked in D, or one
        # that is merely slow forever, still has to end inside DISPERSION_CAP_S.
        if [ -z "$KILLED" ] && [ $(( NOW - t0 )) -gt "$CAP_S" ]; then
            say "[cap]   $TAG: absolute cap ${CAP_S} s reached (last step ${LAST_STEP:-none}) -- TERMing pid $CHILD"
            KILLED="cap"
        fi
        if [ -n "$KILLED" ]; then
            kill -TERM "$CHILD" 2>/dev/null
            break
        fi
    done
    wait "$CHILD"
    src=$?
    CHILD=""
    [ -t 1 ] && printf '\n'
    ELAPSED=$(( $(date +%s) - t0 ))
    # A kill or a crash can only ever leave the PART file behind.  The final name is
    # written by this rename, and only for a solve that returned 0 with a non-empty
    # record, so $DUMP holds a record or nothing at all.
    PART="$ROOT/$DUMP.part.npz"
    if [ "$src" -eq 0 ] && [ -s "$PART" ]; then
        if ! mv -f -- "$PART" "$ROOT/$DUMP"; then
            say "[abort] $TAG: the solve wrote $PART but renaming it to $ROOT/$DUMP failed"
            src=1
        fi
    fi
    if [ -z "$KILLED" ] && [ "$src" -ne 0 ]; then
        say "[died]  $TAG: the solve child left /proc and exited ${src} after ${ELAPSED} s (last step ${LAST_STEP:-none})"
        say "        -- the LAUNCHER did not kill it, so this is the solver ending, not a stall."
    fi
    if [ -n "$KILLED" ] && [ "$KILLED" != "mem" ]; then
        if [ "$KILLED" = "stall" ]; then
            KWHY="no new step count for ${STEP_SILENT} s AND no CPU for ${CPU_SILENT} s (STALL_eff ${STALL_EFF} s = max(${STALL_FLOOR_S} s floor, 3 x ${STALL_MAX} s longest of the last 8 print intervals x 1.5))"
        else
            KWHY="absolute cap ${CAP_S} s reached"
        fi
        say "[abort] $TAG: stopped by the LAUNCHER after ${ELAPSED} s -- ${KWHY}."
        say "        That is NOT the solver failing: no reduction is attempted and nothing is"
        say "        read from the dump.  $DUMP was never created (only a clean solve is"
        say "        renamed into it)."
        # Say what is actually on disk.  The comment above the .part name is explicit that
        # the part name exists because a kill mid-SAVE can leave a truncated npz, so the
        # file may or may not be there -- and the earlier text promised it always was.
        if [ -s "$PART" ]; then
            say "        $PART IS on disk ($(wc -c <"$PART") bytes, mtime $(date -u -r "$PART" '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || echo '?')):"
            say "        left in place for inspection, and it is a PARTIAL write -- not a record."
        else
            say "        The solver wrote NO partial dump: boxstudy only writes $DUMP.part.npz at"
            say "        the END of a clean solve, so there is nothing to salvage here and a"
            say "        rerun starts from step 0, not from where this one stopped."
        fi
        fail=3
    elif [ "$src" -ne 0 ]; then
        [ "${WDGD:-0}" -eq 1 ] && say "[abort] $TAG: killed by the RSS watchdog at ${ELAPSED} s, not by the solver"
        say "[abort] $TAG: boxstudy exited $src after ${ELAPSED} s -- last lines:"
        tail -n 15 "$RUNLOG" 2>/dev/null | sed 's/^/        /'
        fail=1
    elif [ ! -s "$ROOT/$DUMP" ]; then
        say "[abort] $TAG: run finished rc=0 but the dump is missing or empty: $ROOT/$DUMP"
        fail=1
    else
        pct=0
        [ "$NOMINAL" -gt 0 ] && pct=$(( ELAPSED * 100 / NOMINAL ))
        rate=$(awk -v w="$ELAPSED" -v c="$CELLS" -v n="$NSTEPS" 'BEGIN { printf "%.4e", w / (c * n) }')
        say "[done] $TAG ${ELAPSED} s (nominal ${NOMINAL} s, ${pct}% of it, $rate s/cell-step) vs MEASURED-rate ${NOMINAL_OBS} s, dump $(wc -c <"$ROOT/$DUMP") bytes"
        if [ "$ELAPSED" -gt "$NOMINAL_OBS" ]; then
            say "  NOTE  wall ${ELAPSED} s exceeds the ${NOMINAL_OBS} s MEASURED-rate nominal (the idle-host"
            say "        number would have said ${NOMINAL} s): the host was loaded, so re-read the rate"
            say "        from THIS wall time before quoting any projection that uses it."
        fi
    fi
fi
RUNLOG="$SOLVELOG"

# The row's OWN settling/budget lines: read from the solve log, never recomputed.
DRIFT="-"; SETV="-"; BUDR="-"; BUDV="-"
if [ -f "$SOLVELOG" ] && [ "$([ -s "$ROOT/$DUMP" ] && echo y)" = "y" ]; then
    DRIFT=$(grep -m1 '^SETTLE beta:' "$SOLVELOG" 2>/dev/null | sed -n 's/.*|drift|\/|beta| = \([^ ]*\).*/\1/p')
    SETV=$(grep -m1 '^SETTLE verdict:' "$SOLVELOG" 2>/dev/null | sed -n 's/^SETTLE verdict: \([A-Za-z]*\).*/\1/p')
    BUDR=$(grep -m1 '^BUDGET ' "$SOLVELOG" 2>/dev/null | sed -n 's/.* rel=\([^ ]*\).*/\1/p')
    BUDV=$(grep -m1 '^BUDGET ' "$SOLVELOG" 2>/dev/null | sed -n 's/.* tol=[^ ]* \([A-Za-z]*\).*/\1/p')
    [ -n "$DRIFT" ] || DRIFT="-"
    [ -n "$SETV" ] || SETV="-"
    [ -n "$BUDR" ] || BUDR="-"
    [ -n "$BUDV" ] || BUDV="-"
fi

if [ "$fail" -eq 0 ]; then
    say "[reduce] $TAG warm $WARM acc $ACC ny $NY nz $NZ k_strip $K_STRIP strip $J0 $J1 -> $RED"
    python3 "$ROOT/tools/host/box/settle_reduce.py" --warm "$WARM" --acc "$ACC" \
        --tag "$TAG" --ny "$NY" --nz "$NZ" --k-strip "$K_STRIP" --strip "$J0" "$J1" \
        "$ROOT/$DUMP" 2>&1 | tee -a "$RED" \
        | sed -E 's/ pair3_[A-Za-z0-9_]*=[^ ]*//g'   # echo only: reduce file keeps them
    rrc=${PIPESTATUS[0]}
    if [ "$rrc" -ne 0 ]; then
        say "[abort] $TAG: settle_reduce.py exited $rrc -- nothing is read from this run"
        fail=1
    fi
    printf 'CLEAR tag=%s sub=%d h_mm=%s nc=%d mm=%s ny=%d j0=%d j1=%d cells=%d nsteps=%d drift_rel=%s sette_verdict=%s budget_rel=%s wall_s=%s\n' \
        "$TAG" "$N_SUB" "$H_MM" "$N_CLEAN0" "$MM_CLEAR" "$NY" "$J0" "$J1" "$CELLS" "$NSTEPS" \
        "$DRIFT" "$SETV" "$BUDR" "${ELAPSED:-skip}" >>"$RED"
    printf '# NOTE %s: the SETTLE2 pair3_* values above are SUPPRESSED and not quoted -- settle_reduce.py:98 hardcodes a 48-cell y slice, which is the full transverse plane only at ny 48, so at ny %s it is a different off-centre estimator.\n' \
        "$TAG" "$NY" >>"$RED"
    printf '# NOTE %s: nsteps=%s is THIS record (warm %s + guard %s + acc %s).  The reducer SETTLE line says nsteps=%s because the reducer does not know about the guard.\n' \
        "$TAG" "$NSTEPS" "$WARM" "$GUARD" "$ACC" "$(( WARM + ACC ))" >>"$RED"
    printf '# NOTE %s: settle_reduce.py:36 hardcodes CELL=2.6666667e-04 m while this dump is h=%s m.  Harmless for the TEM ppm (laplace_tem stencil is 4/-1, stations come from the dump plane_station_x); cell only reaches _capacitance(), which is not printed.\n' \
        "$TAG" "$H_CELL" >>"$RED"
fi

# --- the numbers that just landed -------------------------------------------
field_of() {   # field_of <block> <tag> <key> <file>  -> value or empty
    awk -v want="$1" -v tg="$2" -v key="$3" '
        $1 == want {
            t = ""; v = ""
            for (i = 2; i <= NF; i++) {
                if ($i ~ /^tag=/) t = substr($i, 5)
                if (index($i, key "=") == 1) v = substr($i, length(key) + 2)
            }
            if (t == tg) { print v; exit }
        }' "$4" 2>/dev/null
}
settle_field() {   # settle_field <tag> <key> <file>  -> value or empty
    # settle_reduce.py prints alpha_lin / amp_taper_pct on a TAG-LESS "SETTLE "
    # continuation line that follows the "SETTLE tag=..." line, so field_of (which
    # needs tag= on the same line) can never see them.  This matches the tag-less
    # line that belongs to <tag> instead.
    awk -v tg="$1" -v key="$2" '
        $1 == "SETTLE" {
            hastag = 0; v = ""
            for (i = 2; i <= NF; i++) {
                if ($i ~ /^tag=/) { hastag = 1; cur = substr($i, 5) }
                if (index($i, key "=") == 1) v = substr($i, length(key) + 2)
            }
            if (!hastag && cur == tg && v != "") { print v; exit }
        }' "$3" 2>/dev/null
}
PPM="$(field_of TEM "$TAG" ppm "$RED")"
ALPHA="$(settle_field "$TAG" alpha_lin "$RED")"
TAPER="$(settle_field "$TAG" amp_taper_pct "$RED")"
H1="$(field_of TEM "$TAG" half_first_ppm "$RED")"
H2="$(field_of TEM "$TAG" half_second_ppm "$RED")"

say ""
say "================================================================"
say " RESULT at --n-sub $N_SUB  (h $H_MM mm, $CELLS cells, $NSTEPS steps)"
say "----------------------------------------------------------------"
if [ -z "$PPM" ]; then
    say " [invalid] no TEM ppm line in $RED -- settle_reduce.py could not read this dump"
    say "           (see the FAILED= token above).  Nothing about dispersion is read; a"
    say "           missing number is not evidence for either reading."
else
    printf '  %-22s %-12s %s\n' "quantity" "this run" "reference (n_sub $N_SUB0, h 0.2666667 mm)" | tee -a "$LOG"
    printf '  %-22s %-12s %s\n' "TEM beta vs k0" "$PPM ppm" "$ANCHOR_G_PPM ppm" | tee -a "$LOG"
    printf '  %-22s %-12s %s\n' "alpha_lin" "${ALPHA:-?} Np/m" "$REF_ALPHA Np/m" | tee -a "$LOG"
    printf '  %-22s %-12s %s\n' "amp_taper" "${TAPER:-?} %" "$REF_TAPER %" | tee -a "$LOG"
    printf '  %-22s %-12s %s\n' "half-window ppm" "${H1:-?} / ${H2:-?}" "(the two halves of this record)" | tee -a "$LOG"
    say ""
    say "  pre-declared, fixed before the run:"
    say "    R1 invariant (excess belongs to the box)   $PRED_INV ppm"
    say "    R2 quartered (h^2 dispersion)             $PRED_QUART ppm"
    say "    band                                      $TARGET ppm   (gap $PRED_GAP ppm)"
    say ""
    awk -v ppm="$PPM" -v inv="$PRED_INV" -v q="$PRED_QUART" -v ref="$ANCHOR_G_PPM" \
        -v band="$TARGET" -v drift="$DRIFT" -v setv="$SETV" -v budv="$BUDV" \
        -v tol="$SETTLE_TOL" -v h="$(printf '%s' "$H_MM")" '
        function abs(x) { return (x < 0) ? -x : x }
        BEGIN {
            P = ppm + 0.0; I = inv + 0.0; Q = q + 0.0; R = ref + 0.0; T = band + 0.0
            dI = P - I; dQ = P - Q; dR = P - R
            printf "  [this run]   %+.3f ppm   vs reference %+.3f  -> %+.3f ppm\n", P, R, dR
            printf "  [distance]   |ppm - R1| = %.3f ppm   |ppm - R2| = %.3f ppm   band %.3f\n", abs(dI), abs(dQ), T
            printf "  [settled]    solve SETTLE verdict %s, beta drift_rel %s (tol %.2f); budget %s\n", setv, drift, tol, budv
            quotable = 1
            if (setv != "PASS" || drift == "-" || drift == "") quotable = 0
            else if (drift + 0.0 > tol) quotable = 0
            if (budv != "PASS") quotable = 0
            if (!quotable) {
                printf "  [reading]    NOT QUOTABLE: this record did not pass the settledness and/or\n"
                printf "               budget gate (rule 1).  The ppm above is printed, not quoted, and\n"
                printf "               the answer to the question is grow the guard / fix the run, not\n"
                printf "               anything about dispersion.\n"
                exit
            }
            if (abs(dI) <= T) {
                printf "  [reading]    R1 INVARIANT: the %+.1f ppm excess is unmoved by halving h.\n", P
                printf "               It is a property of the fixed physical box (strip, clearance,\n"
                printf "               air column, PEC lid), not of the cell: h^2 scaling is ruled out\n"
                printf "               at a %.0f ppm band.  This says NOTHING about the PML -- both boxes\n", T
                printf "               are PEC-walled.\n"
            } else if (abs(dQ) <= T) {
                printf "  [reading]    R2 QUARTERED: the %+.1f ppm excess is what h^2 numerical\n", P
                printf "               dispersion predicts at h/2, so the %+.1f ppm reference is (mostly) a\n", R
                printf "               discretisation artefact of the 0.2666667 mm cell and would keep\n"
                printf "               shrinking on a finer mesh.\n"
            } else {
                printf "  [reading]    R3 NEITHER: %+.3f ppm sits %.3f ppm from R1 and %.3f ppm from R2,\n", P, abs(dI), abs(dQ)
                printf "               both outside the %.0f ppm band.  Neither reading is claimed; the two\n", T
                printf "               remain the numbers any explanation has to be measured against.\n"
            }
        }' | tee -a "$LOG"
    # This pipeline's status is CHECKED.  awk's status used to be dropped here, so a
    # fatal in the block printed 'STATUS ok' over a lost verdict -- the whole
    # [this run]/[distance]/[settled]/[reading] decision silently missing.  A missing
    # verdict is a failed run and it says so.
    vrc=${PIPESTATUS[0]}
    if [ "$vrc" -ne 0 ]; then
        say "[abort] $TAG: the verdict block (awk) exited $vrc -- [this run]/[distance]/[settled]/[reading]"
        say "        were NOT printed.  This run has no reading, so 'STATUS ok' would be a lie:"
        say "        the numbers above are raw scrapes, not a verdict."
        fail=1
    fi
    say ""
    say "  [scope]      PEC-walled box, one solve, one number.  It separates 'moves with h'"
    say "               from 'does not'; it cannot say which part of a fixed-box excess is"
    say "               physical, and it tests no absorber."
    say ""
    printf '  SCALARS sub=%s h_mm=%s cells=%s beta_ppm=%s alpha=%s n_guard=%s nsteps=%s wall_s=%s sette=%s budget=%s\n' \
        "$N_SUB" "$H_MM" "$CELLS" "$PPM" "${ALPHA:-?}" "$GUARD" "$NSTEPS" "${ELAPSED:-skip}" "$SETV" "$BUDV" \
        | tee -a "$LOG"
    printf 'SCALARS sub=%s h_mm=%s cells=%s beta_ppm=%s alpha=%s n_guard=%s nsteps=%s wall_s=%s sette=%s budget=%s\n' \
        "$N_SUB" "$H_MM" "$CELLS" "$PPM" "${ALPHA:-?}" "$GUARD" "$NSTEPS" "${ELAPSED:-skip}" "$SETV" "$BUDV" >>"$RED"
fi

say ""
say "  reduce file  $RED"
say "  solve log    $OUT/dispersion_nsub12_solve.log"
say "  rerun        tools/host/box/dispersion_nsub12.sh$( [ "$FORCE" -eq 1 ] && echo ' --force')$( [ -n "$TEE_PATH" ] && echo " --tee $TEE_PATH")"

if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $RED"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
