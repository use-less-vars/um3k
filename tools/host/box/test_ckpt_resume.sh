#!/usr/bin/env bash
# =============================================================================
# test_ckpt_resume.sh -- host-side acceptance test: does checkpoint/resume work?
#
# This is the test that may NOT be faked: every stage below runs a REAL solve
# and compares REAL arrays.  It is written to be run on the host, not in a
# container (the sandbox SIGKILLs a solve ~1 s in at ~348 MB).
#
# STAGES (each is independent, individually skippable and restartable):
#
#   T0  determinism baseline.  Two identical tiny solves, NO checkpointing.
#       Their npz dumps must have the same key SET and BIT-IDENTICAL array
#       contents, per key `.tobytes()` -- not allclose, not md5: np.savez
#       stamps every zip member, so the npz FILE BYTES are not reproducible
#       even for identical data.  If T0 fails nothing below means anything, so
#       the script says so and stops.
#
#   T1  resume equals uninterrupted.  No third unchecked solve is needed: T0's
#       FIRST dump IS dump A.  The same box then runs with --ckpt-dir and a
#       small --ckpt-every, is SIGKILLed mid-flight (only once a checkpoint at
#       step >= KILL_AT exists, so the kill is never inside the first interval
#       and never on a run that finished), and is re-run with the SAME
#       --ckpt-dir plus --resume.  The resumed dump must be bit-identical to
#       dump A, and boxstudy's own "continues at step N" line must report
#       0 < N < nsteps.  N == 0 is the silent start-over this feature exists to
#       remove, so it FAILS.
#
#   T2a --resume on an EMPTY ckpt dir must not crash: it must log "no usable
#       checkpoint, starting from step 0" and run to completion.  Its dump must
#       also equal dump A (turning checkpointing on may not move the numbers).
#       The finished directory it leaves behind is T2c's input.
#
#   T2b a checkpoint written by a DIFFERENT run must not be restored.  Same
#       directory, one geometry flag changed, so _ckpt_fingerprint()'s sha256
#       (n_clean is one of its items) no longer matches.  PASS only if the run
#       did NOT adopt the foreign state -- see the NOTE in stage_t2b, the code
#       currently announces "no usable checkpoint, starting from step 0"
#       instead of raising, and this test says which of the two happened.
#
#   T2c a resume of an ALREADY-FINISHED run must exit 3 and refuse rather than
#       re-dump a state none of its own steps advanced.  Uses T2a's directory,
#       whose newest checkpoint is the last step the run asked for.
#
#   T2d the same directory, the same TAG, one MATERIAL changed (--eps-r 6.0):
#       eps_r is not in the tag but IS in _ckpt_fingerprint, so the file name
#       still matches and only the sha256 can refuse it.  T2b could not show
#       this -- its plant carried nc4 while the run's tag was nc5, so the
#       FILENAME filter excluded the pair first ("0 pair(s) on disk") and the
#       fingerprint was never consulted.  This stage reads the tag the
#       mismatching run actually printed and FAILS ITSELF when it differs from
#       the planted one, so it can never quietly become a second copy of T2b.
#
# COST (why it is small, and the honest floor).  The box cannot be made smaller
# than the builder allows: --n-sub 6 is the lowest multiple of 6 that 'base'
# pre-registers, which pins nsteps >= warm 2400 + acc 1350 = 3750, pins
# nx = 440 (boxstudy.py:919: n_line = NX - n_pml - n_ref) and pins
# nz = n_sub + n_air = 33 (boxstudy.py:963).  ny is the ONLY reducible count:
# with --pec-walls ny = n_strip + 2*n_clean (boxstudy.py:955) = 12 + 2*4 = 20,
# so the box is 440 x 20 x 33 = 290,400 cells (~300 MB by the launcher's own
# 1000 B/cell a-priori bound).  That is the floor, and the whole suite is four
# full solves plus two instant refusals -- expect TENS OF MINUTES, not seconds;
# the measured duration of T0 run 1 is printed and the rest extrapolated.
#
# USAGE
#   bash tools/host/box/test_ckpt_resume.sh                 # all stages, new $WORK
#   bash tools/host/box/test_ckpt_resume.sh --help          # stages + options
#   bash tools/host/box/test_ckpt_resume.sh --list
#   bash tools/host/box/test_ckpt_resume.sh --work temp/ckpt_test/mine --reuse
#   bash tools/host/box/test_ckpt_resume.sh --stages T0,T1  # subset
#
# SAFETY.  Everything this script writes lives under $WORK.  It refuses to run
# while a solve looks live (pgrep -af 'dispersion_nsub12|boxstudy', excluding
# itself and its own parent) unless --force is given, so it cannot compete with
# a production job.  It never rm -rf's anything except the specific files it
# created, all under a $WORK that has been validated.
# =============================================================================
set -euo pipefail

# --- the geometry: the smallest box the builder will actually RUN ------------
# Every count below is provably the floor, see the COST note above.  They are
# shell vars (not flags) so the operator can only change them deliberately.
NSUB=${CKPT_NSUB:-6}          # multiple of 6; 6 = base's own pre-registered
NPML=${CKPT_NPML:-2}          # x/y PML thickness (only y width depends on it)
NCLEAN=${CKPT_NCLEAN:-4}      # must EXCEED NPML under --pec-walls
NGUARD=${CKPT_NGUARD:-0}      # extra settling steps; 0 = the historical window
VARIANT=${CKPT_VARIANT:-base}
STRIP_CELLS=${CKPT_STRIP:-12} # baked into --pec-walls' ny: n_strip + 2*n_clean
PY=${PYTHON:-python3}

WORK=""
REUSE=0
FORCE=0
STAGES_SEL=""
REDO_SEL=""
EVERY=25                      # ckpt interval: 3750/25 = 150 saves * 2 kept
KEEP=2
KILL_AT=0                     # 0 = derive from nsteps after T0
SOLVE_RC=0
SOLVE_PID=0
KILLED=0
LAST_PRINTED=0
WATCH_DIR=""
SOLVE_TIMEOUT=0               # >0: wrap the solve in `timeout`
SOLVE_MAX=${CKPT_MAX_SECONDS:-3600}   # hard per-run cap, so nothing hangs

ALL_STAGES=(T0 T1 T2a T2b T2c T2d)
STAGE_DESC=(
  "T0   determinism baseline: two unchecked runs, bit-identical dumps"
  "T1   SIGKILL mid-flight, resume must equal the uninterrupted dump"
  "T2a  --resume on an empty ckpt dir: no crash, starts from step 0"
  "T2b  a foreign fingerprint must not be restored"
  "T2c  --resume of an already-finished run: exit 3, no stale dump"
  "T2d  same tag, different --eps-r: only the fingerprint can refuse it"
)

usage() {
  sed -n '2,69p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  printf '\nSTAGES\n'
  printf '  %s\n' "${STAGE_DESC[@]}"
  printf '\nOPTIONS\n'
  cat <<'EOF'
  --work PATH      state dir (default temp/ckpt_test/<UTC stamp>)
  --reuse          use --work as a stable path and reuse recorded PASSes
  --force          start even if a solve looks live (default: refuse)
  --stages LIST    comma list of stages, default all (T0,T1,T2a,T2b,T2c,T2d)
  --redo LIST      force these stages to run again even if PASS is recorded
  --ckpt-every N   checkpoint interval, default 25 steps
  --ckpt-keep K     checkpoints kept, default 2
  --kill-at N       T1 kills after the checkpoint at step >= N (default nsteps/8)
  --list           print the stages and exit
  -h, --help       this text
EOF
}

die() { printf '[ckpt-test] FATAL: %s\n' "$*" >&2; exit 2; }
say() { printf '[ckpt-test] %s\n' "$*"; }

# --- arguments ---------------------------------------------------------------
while [ $# -gt 0 ]; do
  case "$1" in
    --work)       WORK=${2:?--work needs a path}; shift 2 ;;
    --reuse)      REUSE=1; shift ;;
    --force)      FORCE=1; shift ;;
    --stages)     STAGES_SEL=${2:?--stages needs a list}; shift 2 ;;
    --redo)       REDO_SEL=${2:?--redo needs a list}; shift 2 ;;
    --ckpt-every) EVERY=${2:?--ckpt-every needs N}; shift 2 ;;
    --ckpt-keep)  KEEP=${2:?--ckpt-keep needs K}; shift 2 ;;
    --kill-at)    KILL_AT=${2:?--kill-at needs N}; shift 2 ;;
    --list)       printf '  %s\n' "${STAGE_DESC[@]}"; exit 0 ;;
    -h|--help)    usage; exit 0 ;;
    *)            die "unknown argument '$1' (try --help)" ;;
  esac
done

# --- argument sanity, BEFORE any multi-minute solve --------------------------
case "$EVERY" in ''|*[!0-9]*) die "--ckpt-every must be a whole step count" ;; esac
case "$KEEP"  in ''|*[!0-9]*) die "--ckpt-keep must be a whole count" ;; esac
case "$KILL_AT" in ''|*[!0-9]*) die "--kill-at must be a whole step count" ;; esac
[ "$EVERY" -ge 1 ] || die "--ckpt-every $EVERY keeps nothing (boxstudy refuses it)"
[ "$KEEP" -ge 1 ] || die "--ckpt-keep $KEEP keeps nothing (boxstudy refuses it)"
[ $(( NSUB % 6 )) -eq 0 ] || die "n_sub $NSUB is not a multiple of 6 (boxstudy refuses it)"
[ "$NCLEAN" -gt "$NPML" ] || die "under --pec-walls n_clean ($NCLEAN) must exceed n_pml ($NPML)"

# a mistyped stage name must be an error, never an empty selection that then
# reports PASS on nothing at all.
for _lst in "$STAGES_SEL" "$REDO_SEL"; do
  [ -n "$_lst" ] || continue
  IFS=',' read -r -a _want <<< "$_lst"
  for _w in "${_want[@]}"; do
    _ok=0
    for _a in "${ALL_STAGES[@]}"; do [ "$_w" = "$_a" ] && _ok=1; done
    [ "$_ok" -eq 1 ] || die "unknown stage '$_w' (known: ${ALL_STAGES[*]})"
  done
done
NY=$(( STRIP_CELLS + 2 * NCLEAN ))
NSTEPS=$(( 2400 * NSUB / 6 + NGUARD + 1350 * NSUB / 6 ))

# --- where we are: run from the repo root, like the production launcher ------
SELF=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd -- "$SELF/../../.." && pwd)
BS="tools/host/box/boxstudy.py"
cd "$REPO"
[ -f "$BS" ] || die "$BS not found under $REPO"
command -v "$PY" >/dev/null 2>&1 || die "$PY not found"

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

# --- do not compete with a live solve ---------------------------------------
live_solves() {
  if command -v pgrep >/dev/null 2>&1; then
    pgrep -af 'dispersion_nsub12|boxstudy' 2>/dev/null || true
  else
    ps -eo pid=,args= 2>/dev/null | grep -E 'dispersion_nsub12|boxstudy' || true
  fi
}
HITS=$(live_solves | awk -v me="$$" -v pa="$PPID" 'NF && $1 != me && $1 != pa \
        && $0 !~ /test_ckpt_resume/ && $0 !~ /pgrep -af/ && $0 !~ /ps -eo/ {print}')
if [ -n "$HITS" ] && [ "$FORCE" -eq 0 ]; then
  printf '[ckpt-test] REFUSING to start: a solve looks live on this host.\n' >&2
  printf '%s\n' "$HITS" | sed 's/^/[ckpt-test]   /' >&2
  printf '[ckpt-test] This test would compete for the same cores and RAM.\n' \
         '           Wait for the solve, or pass --force if you are certain.\n' >&2
  exit 2
fi

# --- the work dir: validated, never destructive ------------------------------
if [ -z "$WORK" ]; then
  WORK="temp/ckpt_test/$(date -u +%Y%m%dT%H%M%SZ)"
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

# --- the table of record -----------------------------------------------------
record() {   # stage result detail
  local s=$1 r=$2 d=$3 tmp="$WORK/results.tsv.tmp"
  d=$(printf '%s' "$d" | tr '\t\n' '  ')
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
_sel_n=0
for _stg in "${ALL_STAGES[@]}"; do
  if selected "$_stg"; then _sel_n=$(( _sel_n + 1 )); fi
done
[ "$_sel_n" -ge 1 ] || die "no stage selected (nothing to do)"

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
  n=$(wc -l < "$1" 2>/dev/null || printf 0)
  if [ "$n" -gt "$LAST_PRINTED" ]; then
    sed -n "$(( LAST_PRINTED + 1 )),${n}p" "$1"
    LAST_PRINTED=$n
  fi
}
run_solve() {   # log, boxstudy args... -> sets SOLVE_RC / KILLED
  local log=$1 t0 quiet=0 st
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
  while kill -0 "$SOLVE_PID" 2>/dev/null; do
    stream "$log"
    if [ -n "$WATCH_DIR" ] && [ "$KILL_AT" -gt 0 ]; then
      st=$(newest_step "$WATCH_DIR")
      if [ -n "$st" ] && [ $(( 10#$st )) -ge "$KILL_AT" ]; then
        kill -9 "$SOLVE_PID" 2>/dev/null || true
        KILLED=1
        say "SIGKILL sent at step $(( 10#$st )) (>= $KILL_AT), $(( SECONDS - t0 )) s in"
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
    if [ "$quiet" -ge 30 ]; then
      say "... still running, $(( SECONDS - t0 )) s elapsed (no new output)"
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

# =============================================================================
# STAGE T0 -- determinism baseline
# =============================================================================
stage_T0() {
  local rc
  say "=== T0: two identical unchecked solves; their dumps must match bit for bit"
  rm -f -- "$WORK/dump_A.npz" "$WORK/dump_B.npz"
  say "geometry: variant $VARIANT --n-sub $NSUB --n-pml $NPML --n-clean $NCLEAN" \
      "--pec-walls --n-guard $NGUARD => nx=440 ny=$NY nz=33, ~3750 steps"
  run_solve "$WORK/t0_run1.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
    --pec-walls --n-guard "$NGUARD" --npz-out "$WORK/dump_A.npz"
  rc=$SOLVE_RC
  [ "$rc" -eq 0 ] || { record T0 FAIL "run 1 exited $rc, see t0_run1.log"; return 1; }
  [ -s "$WORK/dump_A.npz" ] || { record T0 FAIL "run 1 wrote no dump"; return 1; }
  local t1=$(( 2400 * NSUB / 6 + NGUARD + 1350 * NSUB / 6 ))
  local seen
  seen=$(nsteps_of_log "$WORK/t0_run1.log")
  [ -n "$seen" ] && t1=$seen
  NSTEPS=$t1
  say "one full solve = $NSTEPS steps; the suite is 4 of them plus 2 refusals"
  say "=== T0: run 2 (identical)"
  run_solve "$WORK/t0_run2.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
    --pec-walls --n-guard "$NGUARD" --npz-out "$WORK/dump_B.npz"
  rc=$SOLVE_RC
  [ "$rc" -eq 0 ] || { record T0 FAIL "run 2 exited $rc, see t0_run2.log"; return 1; }
  local c=0
  cmp_npz "$WORK/dump_A.npz" "$WORK/dump_B.npz" || c=$?
  case "$c" in
    0) record T0 PASS "$CMP_DETAIL, $NSTEPS steps"; return 0 ;;
    1) record T0 FAIL "NOT deterministic: $CMP_DETAIL"; return 1 ;;
    *) record T0 FAIL "could not compare the dumps: $CMP_DETAIL"; return 1 ;;
  esac
}

# =============================================================================
# STAGE T1 -- SIGKILL mid-flight, resume must equal uninterrupted dump A
# =============================================================================
stage_T1() {
  local d1="$WORK/ckpt_t1" rc start total prev step
  say "=== T1: run with --ckpt-dir every $EVERY steps, SIGKILL at step >= $KILL_AT,"
  say "        then --resume into the same dir; the dump must equal dump A"
  [ -s "$WORK/dump_A.npz" ] || { record T1 FAIL "no dump A from T0"; return 1; }
  rm -f -- "$WORK/dump_killed.npz" "$WORK/dump_C.npz"
  mkdir -p -- "$d1"
  # never kill inside the first checkpoint interval: if the kill landed before
  # any pair existed, the "resume" would not be a resume at all.
  if [ "$KILL_AT" -le 0 ]; then KILL_AT=$(( NSTEPS / 8 )); fi
  if [ "$KILL_AT" -lt $(( 2 * EVERY )) ]; then
    KILL_AT=$(( 2 * EVERY ))     # guard: kill after >= 2 checkpoints, not the 1st
    say "kill-at raised to $KILL_AT so the kill is not inside the first interval"
  fi
  KILLED=0
  WATCH_DIR=$d1
  run_solve "$WORK/t1_killed.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
    --pec-walls --n-guard "$NGUARD" --ckpt-dir "$d1" --ckpt-every "$EVERY" \
    --ckpt-keep "$KEEP" --npz-out "$WORK/dump_killed.npz"
  rc=$SOLVE_RC
  WATCH_DIR=""
  KILL_AT=0
  if [ "$KILLED" -ne 1 ]; then
    # NEVER a silent PASS: a run that finished (or died) before the kill point
    # proves nothing about mid-flight resume.
    record T1 FAIL "the solve ended (rc=$rc) before a checkpoint at step >= kill-at existed; lower --ckpt-every or enlarge the box"
    return 1
  fi
  [ -e "$WORK/dump_killed.npz" ] && {
    record T1 FAIL "a dump exists for the killed run: it finished, the kill was too late"
    return 1; }
  prev=$(newest_step "$d1")
  [ -n "$prev" ] || { record T1 FAIL "no checkpoint manifest after the kill"; return 1; }
  prev=$(( 10#$prev ))
  say "checkpoints on disk after the kill, newest step $prev:"
  ls -1 "$d1" | sed 's/^/    /'
  say "=== T1: --resume into the same dir"
  run_solve "$WORK/t1_resume.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
    --pec-walls --n-guard "$NGUARD" --ckpt-dir "$d1" --ckpt-every "$EVERY" \
    --ckpt-keep "$KEEP" --resume --npz-out "$WORK/dump_C.npz"
  rc=$SOLVE_RC
  [ "$rc" -eq 0 ] || { record T1 FAIL "the resumed run exited $rc, see t1_resume.log"; return 1; }
  start=$(sed -n 's/.*so the solve continues at step \([0-9]\{1,\}\).*/\1/p' \
          "$WORK/t1_resume.log" | head -n 1)
  total=$(sed -n 's/.*completed step [0-9]\{1,\} of \([0-9]\{1,\}\).*/\1/p' \
          "$WORK/t1_resume.log" | head -n 1)
  step=$start
  [ -n "$step" ] || { record T1 FAIL "no 'RESUME from' line in t1_resume.log: the resume point was never reported"; return 1; }
  [ -n "$total" ] || total=$NSTEPS
  if [ "$step" -eq 0 ]; then
    record T1 FAIL "the resume STARTED FROM STEP 0 (silent start-over) although step $prev was on disk"
    return 1
  fi
  if [ "$step" -ge "$total" ]; then
    record T1 FAIL "the resume started at step $step of $total: it ran nothing"
    return 1
  fi
  if [ "$step" -lt "$prev" ]; then
    record T1 FAIL "the resume started at step $step, BEHIND the step $prev that was on disk"
    return 1
  fi
  local c=0
  cmp_npz "$WORK/dump_A.npz" "$WORK/dump_C.npz" || c=$?
  case "$c" in
    0) record T1 PASS "resumed at step $step of $total, dump = A ($CMP_DETAIL)"; return 0 ;;
    1) record T1 FAIL "resumed at step $step of $total but the dump DIFFERS from A: $CMP_DETAIL"; return 1 ;;
    *) record T1 FAIL "could not compare: $CMP_DETAIL"; return 1 ;;
  esac
}

# =============================================================================
# STAGE T2a -- empty ckpt dir + --resume: no crash, starts from step 0
# =============================================================================
stage_T2a() {
  local d2="$WORK/ckpt_t2a" rc c=0
  say "=== T2a: --resume on an EMPTY ckpt dir (must not crash, must say so)"
  mkdir -p -- "$d2"
  rm -f -- "$d2"/box_"$VARIANT"-step*.npz "$d2"/box_"$VARIANT"-step*.json \
           "$WORK/dump_D.npz"
  run_solve "$WORK/t2a_empty.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
    --pec-walls --n-guard "$NGUARD" --ckpt-dir "$d2" --ckpt-every "$EVERY" \
    --ckpt-keep "$KEEP" --resume --npz-out "$WORK/dump_D.npz"
  rc=$SOLVE_RC
  grep -qF 'no usable checkpoint, starting from step 0' "$WORK/t2a_empty.log" \
    || { record T2a FAIL "did not log 'no usable checkpoint, starting from step 0' (rc=$rc)"; return 1; }
  grep -q 'RESUME refused' "$WORK/t2a_empty.log" && {
    record T2a FAIL "an empty dir was treated as a finished run (RESUME refused)"; return 1; }
  [ "$rc" -eq 0 ] || { record T2a FAIL "crashed: exit $rc, see t2a_empty.log"; return 1; }
  [ -s "$WORK/dump_D.npz" ] || { record T2a FAIL "no dump written"; return 1; }
  cmp_npz "$WORK/dump_A.npz" "$WORK/dump_D.npz" || c=$?
  case "$c" in
    0) record T2a PASS "started from 0 and completed; dump = A ($CMP_DETAIL)"; return 0 ;;
    1) record T2a FAIL "started from 0 and completed, but with checkpointing on the dump DIFFERS from A: $CMP_DETAIL"; return 1 ;;
    *) record T2a FAIL "ran, but the dump could not be compared: $CMP_DETAIL"; return 1 ;;
  esac
}

# =============================================================================
# STAGE T2b -- a foreign fingerprint must not be restored
# =============================================================================
# NOTE (honest): Checkpoint.step_done() probes through _probe(), which SWALLOWS
# CheckpointMismatch, so boxstudy's resume path announces "no usable
# checkpoint, starting from step 0" rather than raising.  That is a refusal to
# restore, which is what this stage requires; it is not a hard error, and the
# DETAIL below records which behaviour was seen so nobody has to guess.
stage_T2b() {
  local src="$WORK/ckpt_t1" dst="$WORK/ckpt_t2b" rc foreign cperr
  say "=== T2b: same dir, one geometry flag changed (--n-clean $(( NCLEAN + 1 )))"
  if [ -z "$(newest_step "$src")" ]; then
    say "no checkpoint from T1; brewing a cheap one (--ckpt-every 5, 30 s cap)"
    src="$WORK/ckpt_t2b_src"
    mkdir -p -- "$src"
    rm -f -- "$src"/box_"$VARIANT"-step*.npz "$src"/box_"$VARIANT"-step*.json
    WATCH_DIR=""
    SOLVE_TIMEOUT=30
    KILL_AT=0
    run_solve "$WORK/t2b_brew.log" --variant "$VARIANT" --n-sub "$NSUB" \
      --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
      --pec-walls --n-guard "$NGUARD" --ckpt-dir "$src" --ckpt-every 5 \
      --ckpt-keep "$KEEP" --npz-out "$WORK/dump_t2b_src.npz"
    SOLVE_TIMEOUT=0
  fi
  foreign=$(newest_step "$src")
  [ -n "$foreign" ] || { record T2b FAIL "no checkpoint to plant a mismatch against"; return 1; }
  # The checkpoint tag is NOT "box_$VARIANT": boxstudy writes "<tag>-step########"
  # and the tag carries the geometry suffix (box_base_pml2_nc4_pec...), so the
  # old "box_$VARIANT-step*" globs matched NOTHING here and the cp died with a
  # cannot-stat that 2>/dev/null hid -- the stage then failed on this script's
  # own message alone.  Match the pair pattern itself, exactly as newest_step()
  # does, and keep cp's own words in the FAIL detail.
  mkdir -p -- "$dst"
  rm -f -- "$dst"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz \
           "$dst"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].json \
           "$WORK/dump_mismatch.npz"
  cperr=$( cp -- "$src"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz \
                 "$src"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].json \
                 "$dst"/ 2>&1 ) || {
    record T2b FAIL "could not copy the checkpoint into $dst: $(printf '%s' "$cperr" | head -n 1)"
    return 1; }
  [ -n "$(newest_step "$dst")" ] || {
    record T2b FAIL "the copy into $dst left no checkpoint manifest behind"; return 1; }
  say "planted step $(( 10#$foreign )) from a $NCLEAN-clean box into a $(( NCLEAN + 1 ))-clean run"
  SOLVE_TIMEOUT=20
  run_solve "$WORK/t2b_mismatch.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$(( NCLEAN + 1 ))" \
    --pec-walls --n-guard "$NGUARD" --ckpt-dir "$dst" --ckpt-every "$EVERY" \
    --ckpt-keep "$KEEP" --resume --npz-out "$WORK/dump_mismatch.npz"
  rc=$SOLVE_RC
  SOLVE_TIMEOUT=0
  if grep -q 'so the solve continues at step' "$WORK/t2b_mismatch.log"; then
    record T2b FAIL "RESTORED the foreign state: $(sed -n 's/.*so the solve continues at step \([0-9]*\).*/step \1/p' "$WORK/t2b_mismatch.log" | head -n 1) -- a mismatched checkpoint was adopted"
    return 1
  fi
  if grep -qF 'no usable checkpoint, starting from step 0' "$WORK/t2b_mismatch.log"; then
    record T2b PASS "refused to restore: logged 'no usable checkpoint, starting from step 0' (announces, does not raise; rc=$rc)"
    return 0
  fi
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 124 ]; then
    record T2b PASS "refused loudly: exit $rc ($(grep -m1 -i 'mismatch\|different run' "$WORK/t2b_mismatch.log" | cut -c1-120 || true))"
    return 0
  fi
  record T2b FAIL "neither restored nor refused in a way this test can see (rc=$rc), see t2b_mismatch.log"
  return 1
}

# =============================================================================
# STAGE T2c -- a resume of an ALREADY-FINISHED run must exit 3
# =============================================================================
stage_T2c() {
  local d2="$WORK/ckpt_t2a" rc last total
  say "=== T2c: --resume against a run that already finished (must exit 3)"
  total=$(nsteps_of_log "$WORK/t2a_empty.log")
  [ -n "$total" ] || total=$NSTEPS
  last=$(newest_step "$d2")
  [ -n "$last" ] || { record T2c FAIL "T2a left no checkpoint in $d2 (did T2a pass?)"; return 1; }
  last=$(( 10#$last ))
  if [ "$last" -ne "$total" ]; then
    record T2c FAIL "could not build a finished state: newest checkpoint is step $last, not nsteps=$total (choose --ckpt-every to divide nsteps)"
    return 1
  fi
  rm -f -- "$WORK/dump_refused.npz"
  run_solve "$WORK/t2c_refused.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
    --pec-walls --n-guard "$NGUARD" --ckpt-dir "$d2" --ckpt-every "$EVERY" \
    --ckpt-keep "$KEEP" --resume --npz-out "$WORK/dump_refused.npz"
  rc=$SOLVE_RC
  grep -qF 'RESUME refused' "$WORK/t2c_refused.log" \
    || { record T2c FAIL "did not say 'RESUME refused' (rc=$rc)"; return 1; }
  [ "$rc" -eq 3 ] || { record T2c FAIL "exited $rc, expected 3"; return 1; }
  [ -e "$WORK/dump_refused.npz" ] && {
    record T2c FAIL "re-dumped a stale state into dump_refused.npz despite refusing"
    return 1; }
  record T2c PASS "exit 3, 'RESUME refused' (step $last of $total), no stale dump"
  return 0
}

# =============================================================================
# STAGE T2d -- the FINGERPRINT must be what refuses, not the tag
# =============================================================================
# T2b's plant was excluded by the TAG before any state was read: the tag carries
# the geometry overrides (boxstudy.py:1441-1459 -> box_base_pml2_nc4_pec) but NOT
# the material, so its run counted "0 pair(s) on disk" and the FILENAME filter --
# not the sha256 -- did the refusing.  Here the plant is made under ITS OWN tag
# and the mismatching run changes ONE MATERIAL parameter (--eps-r 6.0): eps_r is
# absent from the tag but present in _ckpt_fingerprint (boxstudy.py:667), so the
# file name still matches and only CheckpointMismatch can exclude it.  Two things
# this stage enforces on itself:
#   * it reads the tag the mismatching run printed (ck.describe(), line
#     "checkpoint <dir>: every=N keep=K tag=<tag>, P pair(s) on disk, valid ..")
#     and FAILS if that tag differs from the planted one -- a tag exclusion here
#     would be T2b over again, claiming a fingerprint result it never earned;
#   * "RESUME refused" is a FAILURE, because that branch is only reachable when
#     step_done() found a VALID pair (then should_start() clamps to nsteps), i.e.
#     when the fingerprint did NOT exclude it.
# The planted pair was self-verified at write time (Checkpoint.maybe_save probes
# each pair before pruning), so "pairs on disk, valid none" is a fingerprint
# verdict, not a corrupt file.
stage_T2d() {
  local src="$WORK/ckpt_t1" dst="$WORK/ckpt_t2d" rc cperr pstep
  local planted="" ptags="" rtag="" pairs="" eps_d=6.0
  say "=== T2d: plant under ITS OWN tag, change only --eps-r $eps_d (a MATERIAL)"
  if [ -z "$(newest_step "$src")" ]; then
    say "no checkpoint from T1; brewing a cheap one (--ckpt-every 5, 30 s cap)"
    src="$WORK/ckpt_t2d_src"
    mkdir -p -- "$src"
    rm -f -- "$src"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz \
             "$src"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].json
    WATCH_DIR=""
    SOLVE_TIMEOUT=30
    KILL_AT=0
    run_solve "$WORK/t2d_brew.log" --variant "$VARIANT" --n-sub "$NSUB" \
      --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
      --pec-walls --n-guard "$NGUARD" --ckpt-dir "$src" --ckpt-every 5 \
      --ckpt-keep "$KEEP" --npz-out "$WORK/dump_t2d_src.npz"
    SOLVE_TIMEOUT=0
  fi
  pstep=$(newest_step "$src")
  [ -n "$pstep" ] || { record T2d FAIL "no checkpoint to plant a fingerprint mismatch against"; return 1; }
  # copy the PAIR PATTERN itself (the tag is not "box_$VARIANT": it carries the
  # geometry suffix), exactly as newest_step() and stage_T2b() do.
  mkdir -p -- "$dst"
  rm -f -- "$dst"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz \
           "$dst"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].json \
           "$WORK/dump_t2d.npz"
  cperr=$( cp -- "$src"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].npz \
                 "$src"/*-step[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].json \
                 "$dst"/ 2>&1 ) || {
    record T2d FAIL "could not copy the checkpoint into $dst: $(printf '%s' "$cperr" | head -n 1)"
    return 1; }
  [ -n "$(newest_step "$dst")" ] || {
    record T2d FAIL "the copy into $dst left no checkpoint manifest behind"; return 1; }
  # the tag the PLANTED pairs carry is their file-name prefix, nothing else
  ptags=$(ls -1 "$dst" | sed -n 's/^\(.*\)-step[0-9]\{8\}\.json$/\1/p' | sort -u)
  [ -n "$ptags" ] || { record T2d FAIL "the planted manifests in $dst carry no readable tag"; return 1; }
  [ "$(printf '%s\n' "$ptags" | wc -l | tr -d ' ')" -eq 1 ] || {
    record T2d FAIL "the plant is ambiguous: several tags in $dst ($(printf '%s' "$ptags" | tr '\n' ' '))"
    return 1; }
  planted=$ptags
  say "planted step $(( 10#$pstep )) under tag '$planted'; the run below keeps EVERY"
  say "geometry flag and changes only --eps-r $eps_d, so its tag must still match"
  SOLVE_TIMEOUT=20
  run_solve "$WORK/t2d_mismatch.log" --variant "$VARIANT" --n-sub "$NSUB" \
    --strip-cells "$STRIP_CELLS" --n-pml "$NPML" --n-clean "$NCLEAN" \
    --pec-walls --n-guard "$NGUARD" --eps-r "$eps_d" --ckpt-dir "$dst" \
    --ckpt-every "$EVERY" --ckpt-keep "$KEEP" --resume \
    --npz-out "$WORK/dump_t2d.npz"
  rc=$SOLVE_RC
  SOLVE_TIMEOUT=0
  if grep -q 'so the solve continues at step' "$WORK/t2d_mismatch.log"; then
    record T2d FAIL "RESTORED a checkpoint written with a different --eps-r: $(sed -n 's/.*so the solve continues at step \([0-9]*\).*/step \1/p' "$WORK/t2d_mismatch.log" | head -n 1) -- the fingerprint did not hold"
    return 1
  fi
  if grep -qF 'RESUME refused' "$WORK/t2d_mismatch.log"; then
    record T2d FAIL "the planted pair probed as VALID under --eps-r $eps_d ('RESUME refused' means step_done() found it): the fingerprint did NOT exclude it (rc=$rc)"
    return 1
  fi
  rtag=$(sed -n 's/.*tag=\([^,]*\),.*/\1/p' "$WORK/t2d_mismatch.log" | head -n 1)
  pairs=$(sed -n 's/.*, \([0-9]\{1,\}\) pair(s) on disk.*/\1/p' "$WORK/t2d_mismatch.log" | head -n 1)
  [ -n "$rtag" ] || {
    record T2d FAIL "VOID: the mismatching run never printed its checkpoint tag (rc=$rc), so this proves nothing about the fingerprint; see t2d_mismatch.log"
    return 1; }
  if [ "$rtag" != "$planted" ]; then
    record T2d FAIL "VOID: the TAG alone excluded the checkpoint (planted '$planted' vs this run '$rtag'), i.e. the filename filter did the work, not the fingerprint -- no fingerprint result claimed"
    return 1
  fi
  if [ -n "$pairs" ] && [ "$pairs" -eq 0 ]; then
    record T2d FAIL "VOID: tags match ('$planted') but the run counted $pairs pair(s) on disk, so the planted pair was never enumerated; see t2d_mismatch.log"
    return 1
  fi
  if grep -qF 'no usable checkpoint, starting from step 0' "$WORK/t2d_mismatch.log"; then
    record T2d PASS "fingerprint refused a SAME-TAG checkpoint: tags equal ('$planted'), ${pairs:-?} pair(s) on disk, valid none; logged 'no usable checkpoint, starting from step 0' (rc=$rc)"
    return 0
  fi
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 124 ]; then
    record T2d PASS "refused loudly under tags equal ('$planted'): exit $rc ($(grep -m1 -i 'mismatch\|different run' "$WORK/t2d_mismatch.log" | cut -c1-120 || true))"
    return 0
  fi
  record T2d FAIL "neither restored nor refused in a way this test can see (rc=$rc, tags equal '$planted'), see t2d_mismatch.log"
  return 1
}

# =============================================================================
# run the selected stages, then print the table
# =============================================================================
printf '%s\n' "=============================================================================="
say "checkpoint/resume acceptance test"
say "box: variant $VARIANT --n-sub $NSUB --n-pml $NPML --n-clean $NCLEAN --pec-walls"
say "     --n-guard $NGUARD --strip-cells $STRIP_CELLS => nx=440 ny=$NY nz=33"
say "     $(( 440 * NY * 33 )) cells, ~$NSTEPS steps, ckpt every $EVERY keep $KEEP"
printf '%s\n' "=============================================================================="
say "stages: ${STAGES_SEL:-all}   (recorded PASSes in $RESULTS are skipped)"
BLOCKED=""
for s in "${ALL_STAGES[@]}"; do
  if [ -n "$BLOCKED" ]; then
    record "$s" "skipped" "not run: blocked by $BLOCKED"
    continue
  fi
  selected "$s" || { say "--- $s not selected"; continue; }
  if recorded_pass "$s" && ! must_redo "$s"; then
    say "--- $s: SKIPPED (PASS already recorded in $RESULTS; use --redo $s to force)"
    continue
  fi
  if ! "stage_$s"; then
    say "--- $s: FAIL (see $WORK)"
    if [ "$s" = "T0" ]; then
      BLOCKED=T0
      say "T0 failed: the two unchecked runs do not even reproduce each other,"
      say "so NO downstream stage can mean anything.  Stopping here."
    fi
    if [ "$s" = "T2a" ]; then
      record T2c skipped "not run: T2c needs T2a's finished ckpt dir"
    fi
  else
    say "--- $s: PASS"
  fi
done

printf '%s\n' "=============================================================================="
say "results ($RESULTS)"
printf '%-6s %-8s %s\n' STAGE RESULT DETAIL
overall=0
for s in "${ALL_STAGES[@]}"; do
  if selected "$s"; then
    line=$(awk -F'\t' -v s="$s" '$1 == s {print $2 "\t" $3}' "$RESULTS" | tail -n 1)
    res=${line%%$'\t'*}
    det=${line#*$'\t'}
    [ -n "$line" ] || { res="NOT-RUN"; det="no record"; }
    printf '%-6s %-8s %s\n' "$s" "$res" "$det"
    [ "$res" = "PASS" ] || overall=1
  fi
done
printf '%s\n' "=============================================================================="

cat <<EOF
A REAL production run with checkpointing on (copy/paste; NOT the launcher -- it
is not patched for this yet).  Omit --resume for the first attempt: a fresh
--ckpt-dir run CLEARS stale checkpoints, so it can never adopt an old state.
After an interruption re-run the SAME line with --resume appended; --ckpt-every
and --ckpt-keep may be changed on a resume (they are not in the fingerprint).

  python3 tools/host/box/boxstudy.py --variant base --n-sub 12 --strip-cells 12 \\
      --n-pml 6 --n-clean 18 --pec-walls --n-guard 2700 \\
      --ckpt-dir temp/box_width/dispersion/ckpt --ckpt-every 250 --ckpt-keep 2 \\
      --npz-out temp/box_width/dispersion/dump_box_base_sub12_pec_g2700.npz

to resume that run after a crash:

  python3 tools/host/box/boxstudy.py --variant base --n-sub 12 --strip-cells 12 \\
      --n-pml 6 --n-clean 18 --pec-walls --n-guard 2700 --resume \\
      --ckpt-dir temp/box_width/dispersion/ckpt --ckpt-every 250 --ckpt-keep 2 \\
      --npz-out temp/box_width/dispersion/dump_box_base_sub12_pec_g2700.npz
EOF

if [ "$overall" -eq 0 ]; then
  say "VERDICT: PASS -- every selected stage passed"
else
  say "VERDICT: FAIL -- at least one selected stage did not pass (see the table)"
fi
exit "$overall"
