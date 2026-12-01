#!/usr/bin/env bash
# =============================================================================
# ckpt_test_lib.sh -- SHARED machinery for the checkpoint tests.  OWNER FILE.
#
# This file OWNS everything the checkpoint tests do that is not a stage: the
# message prefix, the interpreter/PYTHONPATH preflight, the "do not compete with
# a live solve" guard, the work-dir validation, the table of record, the solve
# driver, the checkpoint-state inspection and the array-content comparator.
# It RUNS NOTHING at source time except setting the defaults below.
#
#   tools/host/box/test_ckpt_resume.sh   sources it (stages T0..T2d)
#   tools/host/box/test_ckpt_scale.sh    sources it (stages R / S / CMP)
#
# The bodies below were MOVED VERBATIM out of test_ckpt_resume.sh (lines 135-390
# of the pre-split file): same comments, same order, same edge cases, so the
# stages that call them behave exactly as they did before the split.  The only
# edits the split needed are these three, and nothing else was touched:
#
#   * say()/die() take their prefix from CKPT_PREFIX, default 'ckpt-test' --
#     i.e. test_ckpt_resume.sh's output is unchanged byte for byte.  warn() is
#     the same thing on stderr (the live-solve guard used raw printf before).
#   * the three top-level SETUP blocks became functions the caller calls --
#     ckpt_preflight_engine / ckpt_guard_live_solves / ckpt_setup_work -- because
#     a sourced file must not do work by itself.
#   * run_solve() grew three knobs whose DEFAULTS reproduce the old behaviour
#     exactly: CKPT_KILL_SIG=KILL, CKPT_KILL_GRACE=0, CKPT_HEARTBEAT_S=0.  The
#     scale test sets them to SIGTERM + a grace window + a heartbeat.
#
# THE CALLER owns the globals these functions read and must set them before the
# first call:
#     PY BS REPO                       (the interpreter and boxstudy.py)
#     WORK REUSE FORCE                 (--work / --reuse / --force)
#     STAGES_SEL REDO_SEL              (--stages / --redo)
#     EVERY KEEP KILL_AT               (checkpoint cadence, kill point)
#     SOLVE_TIMEOUT SOLVE_MAX          (the two caps run_solve() honours)
#     WATCH_DIR SOLVE_PID SOLVE_RC KILLED LAST_PRINTED
# plus CKPT_PREFIX if the default message prefix is not what you want.
# =============================================================================

# --- messages: ONE prefix, set by the caller BEFORE it sources this file -----
CKPT_PREFIX=${CKPT_PREFIX:-ckpt-test}
die() { printf '[%s] FATAL: %s\n' "$CKPT_PREFIX" "$*" >&2; exit 2; }
say() { printf '[%s] %s\n' "$CKPT_PREFIX" "$*"; }
warn() { printf '[%s] %s\n' "$CKPT_PREFIX" "$*" >&2; }

# --- run_solve() knobs: the defaults ARE the pre-split behaviour -------------
# Deliberately NOT ${VAR:-default}.  These four are INTERNAL: they are set here
# or prefixed onto a single run_solve() call (test_ckpt_scale.sh does
# `CKPT_KILL_SIG=TERM CKPT_KILL_GRACE=30 ... run_solve ...`).  Reading the
# environment too would let a stray `export CKPT_KILL_SIG=TERM` in the operator's
# shell silently rewrite what the test simulates: T1 would then send a SIGTERM
# that boxstudy handles and exits from, and the stage would report a pass for a
# crash it never reproduced.  A call-site prefix still wins -- a temporary
# assignment on a function call applies to that call, after this file has run.
CKPT_KILL_SIG=KILL
CKPT_KILL_GRACE=0
CKPT_HEARTBEAT_S=0
CKPT_STAGE=solve

# --- the interpreter and its import path: EXACTLY the production launcher's ----
# tools/host/box/dispersion_nsub12.sh runs a plain `python3` from PATH and puts
# the project venv's site-packages and build/cpp on PYTHONPATH, because that is
# where the compiled kernel (emfit_core) actually lives.  Without them
# emfit.evolve._load_kernel() raises -- by design -- rather than silently
# recording step_engine='python', so stage T0 died 2 s in on an import, not on
# determinism.  Resolved ONCE, here; run_solve() is the only place a stage
# executes boxstudy, and every stage inherits this environment.
PP_ADDED=""
py_resolve() {   # -> exports PYTHONPATH as the launcher builds it; sets PP_ADDED
  local _PP
  for _PP in "$REPO/.venv/lib/python3.12/site-packages" "$REPO/build/cpp"; do
    [ -d "$_PP" ] || continue
    case ":${PYTHONPATH:-}:" in
      *":$_PP:"*) : ;;
      *) PYTHONPATH="$_PP${PYTHONPATH:+:$PYTHONPATH}"
         PP_ADDED="${PP_ADDED:+$PP_ADDED:}$_PP" ;;
    esac
  done
  if [ -n "$PP_ADDED" ]; then export PYTHONPATH; fi
  return 0
}

ckpt_preflight_engine() {   # -> the launcher's PYTHONPATH, then the engine line

py_resolve
# which engine every stage below will run, said out loud BEFORE the first solve:
# an extension that cannot be imported is a broken harness now, not a fallback.
if ! ENGINE=$("$PY" -c 'import json, sys, emfit.evolve as e
r = e.engine_report()
r["emfit_core"] = getattr(sys.modules.get("emfit_core"), "__file__", None)
print(json.dumps(r))' 2>&1); then
  say "engine probe FAILED: $PY cannot import emfit.evolve / emfit_core"
  printf '%s\n' "$ENGINE" | sed 's/^/    /'
  say "PYTHONPATH=${PYTHONPATH:-<unset>}"
  die "no usable compiled kernel -- fix the import path above or pass PYTHON=<venv python>; --force-python / EMFIT_FORCE_PYTHON=1 is the ONLY deliberate way to the Python reference"
fi
say "interpreter $PY ($("$PY" -V 2>&1))  pythonpath ${PP_ADDED:-not touched}"
say "engine      $ENGINE (every stage)"
}

# --- do not compete with a live solve ---------------------------------------
live_solves() {
  if command -v pgrep >/dev/null 2>&1; then
    pgrep -af 'dispersion_nsub12|boxstudy' 2>/dev/null || true
  else
    ps -eo pid=,args= 2>/dev/null | grep -E 'dispersion_nsub12|boxstudy' || true
  fi
}

ckpt_guard_live_solves() {   # -> exit 2 if a solve is live and $FORCE is 0

HITS=$(live_solves | awk -v me="$$" -v pa="$PPID" 'NF && $1 != me && $1 != pa \
        && $0 !~ /test_ckpt_resume|test_ckpt_scale|ckpt_test_lib/ \
        && $0 !~ /pgrep -af/ && $0 !~ /ps -eo/ {print}')
if [ -n "$HITS" ] && [ "$FORCE" -eq 0 ]; then
  warn "REFUSING to start: a solve looks live on this host."
  printf '%s\n' "$HITS" | sed "s/^/[$CKPT_PREFIX]   /" >&2
  warn "This test would compete for the same cores and RAM." \
       "Wait for the solve, or pass --force if you are certain."
  exit 2
fi
}

# -----------------------------------------------------------------------------
# --- the work dir: validated, never destructive -----------------------------

ckpt_setup_work() {   # <default root> -> WORK / WORK_ABS / RESULTS, validated
  local _def=${1:-temp/ckpt_test}

if [ -z "$WORK" ]; then
  WORK="$_def/$(date -u +%Y%m%dT%H%M%SZ)"
elif [ "$REUSE" -eq 0 ] && [ -d "$WORK" ] && [ -n "$(ls -A "$WORK" 2>/dev/null || true)" ]; then
  say "note: $WORK is not empty (pass --reuse to reuse its recorded PASSes)"
fi
case "$WORK" in
  ''|.|..|/|*/) die "refusing to use '$WORK' as the work dir" ;;
esac
mkdir -p -- "$WORK"
WORK_ABS=$(cd -- "$WORK" && pwd)
case "$WORK_ABS" in
  */temp/box_width/dispersion|*/temp/box_width/dispersion/*)
    die "$WORK_ABS is inside the LIVE solver's directory; pick another --work" ;;
esac
if [ "$(printf '%s' "$WORK_ABS" | tr -cd '/' | wc -c)" -lt 2 ]; then
  die "refusing to use '$WORK_ABS': too close to the filesystem root"
fi
RESULTS="$WORK/results.tsv"
[ -f "$RESULTS" ] || : > "$RESULTS"
say "work dir: $WORK_ABS"
}

# --- the table of record -----------------------------------------------------
record() {   # stage result detail
  local s=$1 r=$2 d=$3 tmp="$WORK/results.tsv.tmp"
  d=$(printf '%s' "$d" | tr '\t\n' '  ')
  # Optional elapsed stamp: a caller that sets RECORD_T0 gets ", <n> s" appended,
  # so results.tsv itself says which stage was slow, without opening a log.
  # Unset changes nothing (test_ckpt_scale.sh passes its own duration in $3).
  # Column 3 is free text: every matcher here and in the two tests reads $1/$2
  # only -- recorded_pass(), the summary awk, the FAIL scan.
  if [ -n "${RECORD_T0:-}" ]; then
    d="$d, $(( SECONDS - RECORD_T0 )) s"
  fi
  awk -F'\t' -v s="$s" '$1 != s' "$RESULTS" > "$tmp" 2>/dev/null || : > "$tmp"
  printf '%s\t%s\t%s\n' "$s" "$r" "$d" >> "$tmp"
  mv -f -- "$tmp" "$RESULTS"
}
recorded_pass() {  # stage -> 0 iff PASS is on record
  awk -F'\t' -v s="$1" '$1 == s && $2 == "PASS" {f = 1} END {exit !f}' "$RESULTS" 2>/dev/null
}
selected() {  # stage -> 0 iff it was asked for on the command line
  [ -z "$STAGES_SEL" ] && return 0
  case ",$STAGES_SEL," in *",$1,"*) return 0 ;; esac
  return 1
}
must_redo() {
  [ -n "$REDO_SEL" ] || return 1
  case ",$REDO_SEL," in *",$1,"*) return 0 ;; esac
  return 1
}

# --- checkpoint-state inspection (read-only; shared by every checkpoint test) --
ckpt_last_line() {   # log -> its last NON-EMPTY line, cut to 160 chars
  [ -f "$1" ] || { printf '%s' 'no log yet'; return 0; }
  local l
  l=$(awk 'NF { last = $0 } END { print last }' "$1" 2>/dev/null || true)
  printf '%s' "${l:0:160}"
}
ckpt_pair_steps() {   # dir -> every step with an .npz OR a .json, ascending
  [ -d "$1" ] || return 0
  ls -1 "$1" 2>/dev/null \
    | sed -n 's/.*-step\([0-9]\{8\}\)\.\(npz\|json\)$/\1/p' | sort -n | uniq
}
ckpt_complete_pairs() {   # dir -> steps with BOTH the .npz and the manifest
  local d=$1 f st
  [ -d "$d" ] || return 0
  for f in "$d"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz; do
    [ -f "$f" ] || continue
    st=${f##*-step}
    st=${st%.npz}
    [ -f "${f%.npz}.json" ] || continue
    printf '%s\n' "$st"
  done | sort -n
}
ckpt_incomplete_pairs() {   # dir -> steps with an .npz and NO manifest (a tear)
  local d=$1 f st
  [ -d "$d" ] || return 0
  for f in "$d"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz; do
    [ -f "$f" ] || continue
    st=${f##*-step}
    st=${st%.npz}
    [ -f "${f%.npz}.json" ] && continue
    printf '%s\n' "$st"
  done | sort -n
}
ckpt_pair_sizes() {   # dir -> "<step> <npz bytes> <manifest bytes>" per pair
  local d=$1 f st nb jb
  [ -d "$d" ] || return 0
  for f in "$d"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz; do
    [ -f "$f" ] || continue
    st=${f##*-step}
    st=${st%.npz}
    [ -f "${f%.npz}.json" ] || continue
    nb=$(wc -c < "$f" 2>/dev/null || printf 0)
    jb=$(wc -c < "${f%.npz}.json" 2>/dev/null || printf 0)
    printf '%s %s %s\n' "$st" "$nb" "$jb"
  done | sort -n
}
ckpt_state() {   # <state file> <message...> -> one timestamped line, fsynced soon
  local f=$1
  shift
  printf '%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$$" "$*" >> "$f"
}

# --- running a solve, with a progress display you can watch -------------------
newest_step() {   # dir -> newest 8-digit step with a MANIFEST (written last)
  [ -d "$1" ] || return 0
  ls -1 "$1" 2>/dev/null | sed -n 's/.*-step\([0-9]\{8\}\)\.json$/\1/p' \
    | sort -n | tail -n 1
}
nsteps_of_log() {   # parse boxstudy's own banner: the last "= N" on the line
  [ -f "$1" ] || return 0
  awk '/^nsteps /{v = ""; for (i = 1; i <= NF; i++) if ($i == "=") v = $(i + 1); print v}' \
    "$1" | tail -n 1
}
stream() {   # log -> echo the lines printed since last call (boxstudy's own
  local n                                 # "step n/N ... eta" line is the meter)
  STREAM_N=0                              # -> lines THIS call printed; the caller
  n=$(wc -l < "$1" 2>/dev/null || printf 0)   # needs to tell output from silence
  if [ "$n" -gt "$LAST_PRINTED" ]; then
    STREAM_N=$(( n - LAST_PRINTED ))
    sed -n "$(( LAST_PRINTED + 1 )),${n}p" "$1"
    LAST_PRINTED=$n
  fi
}
run_solve() {   # log, boxstudy args... -> sets SOLVE_RC / KILLED
  local log=$1 t0 quiet=0 st hb0 g0
  shift
  : > "$log"
  LAST_PRINTED=0
  if [ "$SOLVE_TIMEOUT" -gt 0 ]; then
    timeout -- "$SOLVE_TIMEOUT" "$PY" "$BS" "$@" >> "$log" 2>&1 &
  else
    "$PY" "$BS" "$@" >> "$log" 2>&1 &
  fi
  SOLVE_PID=$!
  t0=$SECONDS
  hb0=$SECONDS
  while kill -0 "$SOLVE_PID" 2>/dev/null; do
    stream "$log"
    if [ -n "$WATCH_DIR" ] && [ "$KILL_AT" -gt 0 ]; then
      st=$(newest_step "$WATCH_DIR")
      if [ -n "$st" ] && [ $(( 10#$st )) -ge "$KILL_AT" ]; then
        kill -s "$CKPT_KILL_SIG" "$SOLVE_PID" 2>/dev/null || true
        KILLED=1
        say "SIG$CKPT_KILL_SIG sent at step $(( 10#$st )) (>= $KILL_AT), $(( SECONDS - t0 )) s in"
        if [ "$CKPT_KILL_GRACE" -gt 0 ]; then
          # CKPT_KILL_GRACE > 0: give the signal that many seconds to be honoured
          # before escalating -- SIGTERM lets a run close its log and its files,
          # SIGKILL does not, and a test that only ever fires SIGKILL cannot tell
          # a clean interruption from a torn one.
          g0=$SECONDS
          while kill -0 "$SOLVE_PID" 2>/dev/null \
                && [ $(( SECONDS - g0 )) -lt "$CKPT_KILL_GRACE" ]; do
            sleep 1
          done
          if kill -0 "$SOLVE_PID" 2>/dev/null; then
            kill -9 "$SOLVE_PID" 2>/dev/null || true
            KILLED=2   # 2 == the signal was ignored and SIGKILL was needed
            say "SIGKILL escalated: the run ignored SIG$CKPT_KILL_SIG for ${CKPT_KILL_GRACE} s"
          fi
        fi
        break
      fi
    fi
    if [ $(( SECONDS - t0 )) -gt "$SOLVE_MAX" ]; then
      kill -9 "$SOLVE_PID" 2>/dev/null || true
      say "HARD CAP: killed after ${SOLVE_MAX} s (raise with CKPT_MAX_SECONDS)"
      break
    fi
    sleep 1
    quiet=$(( quiet + 1 ))
    if [ "$STREAM_N" -gt 0 ]; then
      # Output ARRIVED on the last tick, so the counter's premise ("nothing has
      # been said for a while") is gone: reset it.  Without this reset the
      # counter was just a count of loop iterations and printed "(no new
      # output)" every 30 s regardless -- a LIE whenever boxstudy's own meter is
      # printing, which at production geometry is every 25 steps (~11 s).  This
      # also changes the output of test_ckpt_resume.sh, but only in the
      # genuinely-silent case this line was written for: a silent run still gets
      # it at 30 s, and no run that used to print is now silent.
      # CKPT_HEARTBEAT_S is untouched -- it is deliberately independent of this.
      quiet=0
    fi
    if [ "$quiet" -ge 30 ]; then
      say "... still running, $(( SECONDS - t0 )) s elapsed (no new output)"
      quiet=0
    fi
    if [ "$CKPT_HEARTBEAT_S" -gt 0 ] && [ $(( SECONDS - hb0 )) -ge "$CKPT_HEARTBEAT_S" ]; then
      # a heartbeat that does NOT depend on the solve being quiet: over a long
      # production run the meter prints every 25 steps, so "new output" alone
      # cannot distinguish "stepping" from "wedged in a 40 s checkpoint write".
      say "$CKPT_STAGE heartbeat: $(( SECONDS - t0 )) s elapsed, last log line: $(ckpt_last_line "$log")"
      hb0=$SECONDS
      quiet=0
    fi
  done
  wait "$SOLVE_PID" && SOLVE_RC=0 || SOLVE_RC=$?
  stream "$log"
  say "boxstudy exited $SOLVE_RC after $(( SECONDS - t0 )) s"
  return 0
}
# --- array-content comparison: the ONLY honest way to compare npz dumps ------
cmp_npz() {  # a b -> 0 identical, 1 differs, 2 could not compare; sets CMP_DETAIL
  local a=$1 b=$2 rc=0
  CMP_DETAIL=$("$PY" - "$a" "$b" <<'PY'
import sys
try:
    import numpy as np
except Exception as exc:                                  # noqa: BLE001
    print("numpy unavailable: %s" % exc); sys.exit(2)
pa, pb = sys.argv[1], sys.argv[2]
try:
    a = np.load(pa, allow_pickle=False)
    b = np.load(pb, allow_pickle=False)
except Exception as exc:                                  # noqa: BLE001
    print("cannot load: %s" % exc); sys.exit(2)
ka, kb = set(a.files), set(b.files)
if ka != kb:
    print("KEY SETS DIFFER: only in A %r, only in B %r"
          % (sorted(ka - kb), sorted(kb - ka))); sys.exit(1)
bad, scalars = [], 0
for k in sorted(ka):
    x, y = a[k], b[k]
    if x.shape != y.shape or x.dtype != y.dtype:
        bad.append("%s: shape/dtype %r %r vs %r %r"
                   % (k, x.shape, x.dtype, y.shape, y.dtype)); continue
    if x.ndim == 0:
        scalars += 1
    if x.tobytes() != y.tobytes():
        n = int(np.size(x))
        diff = (int(np.count_nonzero(x != y)) if n and x.dtype.kind in "fiub"
                else None)
        bad.append("%s: BYTES DIFFER (%d element(s)%s)"
                   % (k, n, "" if diff is None else ", %d unequal" % diff))
if bad:
    print("%d of %d key(s) differ: %s" % (len(bad), len(ka), "; ".join(bad[:4])))
    sys.exit(1)
print("%d key(s) bit-identical (%d scalar(s))" % (len(ka), scalars))
PY
  ) || rc=$?
  return "$rc"
}
