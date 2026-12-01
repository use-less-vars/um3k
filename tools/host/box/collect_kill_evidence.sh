#!/usr/bin/env bash
# =============================================================================
# collect_kill_evidence.sh -- one-shot forensic snapshot after an EXTERNAL kill
# =============================================================================
#
# WHY.  On 2026-12-01 a host FDTD solve (tools/host/box/boxstudy.py, pid 219474)
# died with exit 137 = SIGKILL after 13.3 h (step 10075/10200, 47906 s wall).
# The launcher cannot produce that signal, so something OUTSIDE killed it: the
# kernel OOM killer, systemd-oomd, earlyoom, a session teardown, or a thermal /
# MCE event.  The evidence that tells those apart lives in dmesg and the system
# journal, and it ROTS within hours to days, while the mtimes that bracket the
# kill live in temp/box_width/dispersion/ and are DESTROYED by a relaunch
# (dispersion_nsub12.sh:942 truncates the reduce file, the solver log is
# truncated per launch, run.log is only appended).  So run this FIRST.
#
#   sudo bash tools/host/box/collect_kill_evidence.sh
#
# ZERO ARGUMENTS.  Order matters: (0) copy the live artefacts with cp -p, then
# (a-i) probe kernel + journal, (i) verify the copies.  Output is ONE directory
#
#   temp/box_width/provenance/kill_evidence_<YYYYmmdd-HHMMSS>/
#       kill_evidence.txt   the report
#       <copies>            run.log, solve log, reduce file, any *.npz
#
# whose ABSOLUTE PATH is the LAST line of stdout.  This script never deletes,
# truncates or rewrites a source artefact.
#
# TIME ARITHMETIC -- the bug this is built around.  The kill time comes from
# the mtime EPOCH, never from `date -r FILE -d '-15 min'` (invalid on GNU date:
# "Failed to parse timestamp:", which is what broke the operator's paste):
#
#   TS=$(stat -c %Y run.log)
#   date -d "@$((TS - 900))"  '+%Y-%m-%d %H:%M:%S'      # window start
#   date -d "@$((TS + 1800))" '+%Y-%m-%d %H:%M:%S'      # window end
#
# MODES.  --dry-run     print every command it would run, execute none, exit 0.
#         --self-test   fake tree + stub journalctl/dmesg/dpkg first in PATH,
#                       run the whole flow, assert every section and every copy.
# =============================================================================
set -u
set -o pipefail
shopt -s nullglob

MODE=run
case "${1:-}" in
    "")          : ;;
    --dry-run)   MODE=dry ;;
    --self-test) MODE=selftest ;;
    -h|--help)   printf 'usage: %s [--dry-run|--self-test]\n  zero-argument kill-evidence collector; see the header\n' "${0##*/}"; exit 0 ;;
    *)           printf 'usage: %s [--dry-run|--self-test]\n' "${0##*/}" >&2; exit 2 ;;
esac
[ "$#" -le 1 ] || { printf 'usage: %s [--dry-run|--self-test]\n' "${0##*/}" >&2; exit 2; }

DRY=0
[ "$MODE" = dry ] && DRY=1

SELF_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd) || exit 1
SELF="$SELF_DIR/$(basename -- "${BASH_SOURCE[0]}")"
ROOT=${KILLEVID_ROOT:-$(cd -- "$SELF_DIR/../../.." && pwd)}
SRC="$ROOT/temp/box_width/dispersion"
PROV="$ROOT/temp/box_width/provenance"

SWEEP_SINCE='2026-11-30 00:00:00'
RE_KILL='out of memory|oom-kill|killed process|oom_reaper|invoked oom-killer'
RE_KERNEL="$RE_KILL|thermal|throttl|mce"
RE_BROAD='kill|oom|memory|sigkill|python3|boxstudy'
RE_POWER='suspend|hibernat|throttl|thermal|mce|battery|power supply'
MAXL=${KILLEVID_MAXL:-200}

OUT=""; REPORT=""; COPIES=(); SEEN=(); W_S=""; W_E=""; KT=0; KSRC=""

# Privilege is only ever taken NON-INTERACTIVELY (sudo -n), so nothing here can
# stop at a password prompt.  Unprivileged probes still run so the report
# records the real reason instead of a blank.
PRIV=0
if [ "$(id -u)" -eq 0 ]; then
    PRIV=1
elif [ "${KILLEVID_NO_SUDO:-0}" != 1 ] && sudo -n true 2>/dev/null; then
    PRIV=1
fi
OWNER=${SUDO_USER:-}

say() { if [ -n "$REPORT" ]; then printf '%s\n' "$*" >>"$REPORT"; fi; printf '%s\n' "$*"; }
head1() { say ""; say "======================================================================="; say " $*"; say "======================================================================="; }
rel() { printf '%s' "${1#"$ROOT/"}"; }
fmt() { if [ "$DRY" -eq 1 ]; then printf '@%s' "$1"; else date -d "@$1" '+%Y-%m-%d %H:%M:%S'; fi; }
mt_epoch() { if [ "$DRY" -eq 1 ]; then printf '0'; else stat -c %Y -- "$1" 2>/dev/null || printf '0'; fi; }

# probe <tag> <regex|-> <cmd...>  : run, indent, tee into the report.
#   rc != 0  -> print what came back AND "UNAVAILABLE: <tag> -- <reason>"
#   no match -> "([tag] (no matching lines)" ; never a silent hole.
probe() {
    local tag=$1 re=$2
    shift 2
    if [ "$DRY" -eq 1 ]; then
        if [ "$re" = - ]; then say "  [$tag] WOULD RUN: $*"
        else say "  [$tag] WOULD RUN: $* | grep -Ei '$re' | tail -n $MAXL"; fi
        return 0
    fi
    local out rc why body
    out=$("$@" 2>&1); rc=$?
    if [ "$rc" -ne 0 ]; then
        printf '%s\n' "$out" | grep -v '^$' | tail -n 20 | sed "s/^/  [$tag] /" | tee -a "$REPORT"
        why=$(printf '%s\n' "$out" | grep -v '^$' | tail -n 1)
        say "  UNAVAILABLE: $tag -- ${why:-no output} (exit $rc)"
        return 0
    fi
    if [ "$re" = - ]; then body=$out; else body=$(printf '%s\n' "$out" | grep -Ei -- "$re" | tail -n "$MAXL"); fi
    if [ -z "$body" ]; then say "  [$tag] (no matching lines)"; return 0; fi
    printf '%s\n' "$body" | sed "s/^/  [$tag] /" | tee -a "$REPORT"
}

probe_root() {  # probe_root <tag> <regex|-> <cmd...> : adds "sudo -n --" when we have it
    local tag=$1 re=$2
    shift 2
    local pre=()
    if [ "$PRIV" -eq 1 ] && [ "$(id -u)" -ne 0 ]; then pre=(sudo -n --); fi
    probe "$tag" "$re" ${pre[@]+"${pre[@]}"} "$@"
}

cp_one() {  # cp_one <file> : copy -p into OUT, never touch the source
    local f=$1 base sz mt g
    base=$(basename -- "$f")
    for g in ${SEEN[@]+"${SEEN[@]}"}; do
        [ "$g" = "$base" ] && return 0
    done
    SEEN+=("$base")
    sz=$(stat -c %s -- "$f" 2>/dev/null || printf '?')
    mt=$(stat -c %y -- "$f" 2>/dev/null || printf '?')
    if [ "$DRY" -eq 1 ]; then
        say "  [copy] WOULD RUN: cp -p $f -> $OUT/$base   (size $sz, mtime $mt)"
        return 0
    fi
    if cp -p -- "$f" "$OUT/$base"; then
        say "  [copy] $(rel "$f") -> $base   ($sz bytes, mtime $mt)"
        COPIES+=("$OUT/$base")
    else
        say "  [copy] FAILED: $(rel "$f") -- copy it by hand BEFORE relaunching"
    fi
}

collect() {
    local stamp f
    stamp=$(date '+%Y%m%d-%H%M%S')
    OUT="$PROV/kill_evidence_$stamp"
    REPORT="$OUT/kill_evidence.txt"
    if [ "$DRY" -eq 1 ]; then
        REPORT=""
        say "collect_kill_evidence -- DRY RUN: nothing is executed, nothing is created"
        say "  [out] WOULD CREATE: $OUT"
    else
        mkdir -p -- "$OUT" || { printf 'FATAL: cannot create %s\n' "$OUT" >&2; return 1; }
        : >"$REPORT" || { printf 'FATAL: cannot write %s\n' "$REPORT" >&2; return 1; }
    fi
    say "collect_kill_evidence  $(date '+%Y-%m-%d %H:%M:%S %Z')"
    say "  root    $ROOT"
    say "  source  $(rel "$SRC")"
    say "  out     $OUT"
    say "  mode    $MODE$([ "$PRIV" -eq 1 ] && printf '  privileged' || printf '  UNPRIVILEGED -- sudo -n true failed, privileged probes will say so')"

    head1 "0. PRESERVE THE LIVE ARTEFACTS FIRST (cp -p, the mtimes ARE the kill proxy)"
    probe ls_src - ls -la --time-style=full-iso "$SRC"
    for f in run.log dispersion_nsub12_solve.log dispersion_nsub12_reduce.txt; do
        cp_one "$SRC/$f"
    done
    for f in "$SRC"/*.npz "$SRC"/*.part.npz "$SRC"/*.txt "$SRC"/*.err; do
        cp_one "$f"
    done
    if [ "$DRY" -eq 0 ] && [ "${#COPIES[@]}" -eq 0 ]; then
        say "  [copy] nothing present to copy in $(rel "$SRC") -- only the probes below will speak"
    fi

    head1 "a. KILL TIME, DERIVED FROM THE MTIME EPOCH (never 'date -r FILE -d')"
    probe mtime_runlog - stat -c '%n  size=%s  mtime_epoch=%Y  mtime=%y' "$SRC/run.log"
    probe mtime_solve  - stat -c '%n  size=%s  mtime_epoch=%Y  mtime=%y' "$SRC/dispersion_nsub12_solve.log"
    probe mtime_reduce - stat -c '%n  size=%s  mtime_epoch=%Y  mtime=%y' "$SRC/dispersion_nsub12_reduce.txt"
    for f in "$SRC/run.log" "$SRC/dispersion_nsub12_solve.log"; do
        [ "$KT" -gt 0 ] && break
        [ -e "$f" ] || continue
        KT=$(mt_epoch "$f"); [ "$KT" -gt 0 ] && KSRC="$f"
    done
    if [ "$KT" -le 0 ]; then
        KT=$(date +%s)
        W_S=$(fmt $((KT - 21600))); W_E=$(fmt "$KT")
        say "  UNAVAILABLE: no live artefact with a usable mtime -- window falls back to the last 6 h"
        [ "$DRY" -eq 1 ] && say "  WOULD RUN: stat -c %Y $SRC/run.log  then  date -d @\$((TS - 900)) '+%Y-%m-%d %H:%M:%S'"
    else
        W_S=$(fmt $((KT - 900))); W_E=$(fmt $((KT + 1800)))
        say "  [ktime] source   $(rel "$KSRC")"
        say "  [ktime] epoch    $KT"
        say "  [ktime] local    $(fmt "$KT")   ($(date -d "@$KT" '+%Z %z' 2>/dev/null || printf 'zone unknown'))"
        say "  [ktime] utc      $(date -u -d "@$KT" '+%Y-%m-%d %H:%M:%SZ' 2>/dev/null || printf 'unavailable')"
        say "  [ktime] window   $W_S  ..  $W_E   (kill -15 min .. kill +30 min)"
        say "  [ktime] sweep    section (f) is unconditional since $SWEEP_SINCE, do not trust the window alone"
        [ "$DRY" -eq 1 ] && say "  WOULD RUN: date -d @$((KT - 900)) '+%Y-%m-%d %H:%M:%S'"
    fi

    head1 "b. DMESG -- kernel OOM killer, oom_reaper, thermal, MCE"
    probe dmesg_restrict - cat /proc/sys/kernel/dmesg_restrict
    probe_root dmesg_flt "$RE_KERNEL" dmesg -T
    probe_root dmesg_tail - sh -c 'dmesg -T 2>&1 | tail -n 60'

    head1 "c. JOURNAL -k IN THE KILL WINDOW ($W_S .. $W_E)"
    probe_root jkernel "$RE_KERNEL" journalctl --no-pager -o short-iso -k --since "$W_S" --until "$W_E"

    head1 "d. systemd-oomd (the other userspace killer)"
    probe_root j_oomd "$RE_KILL" journalctl --no-pager -o short-iso -u systemd-oomd --since "$W_S" --until "$W_E"
    probe_root j_oomd_all - journalctl --no-pager -o short-iso -u systemd-oomd -n 100
    probe_root oomd_status - systemctl status systemd-oomd --no-pager -l
    probe_root oomd_cat - systemctl cat systemd-oomd

    head1 "e. BROAD JOURNAL IN THE KILL WINDOW (kill|oom|memory|sigkill|python3|boxstudy)"
    probe_root jbroad "$RE_BROAD" journalctl --no-pager -o short-iso --since "$W_S" --until "$W_E"

    head1 "f. DAY-WIDE SWEEP since $SWEEP_SINCE (suspend|hibernat|throttl|thermal|mce|battery|power)"
    probe_root jsweep "$RE_POWER" journalctl --no-pager -o short-iso --since "$SWEEP_SINCE"
    probe_root jsweep_k "$RE_POWER" journalctl --no-pager -o short-iso -k --since "$SWEEP_SINCE"

    head1 "g. MEMORY AND CGROUP POSTURE RIGHT NOW"
    probe mem - free -h
    probe swap - swapon --show
    probe meminfo - sh -c 'head -n 20 /proc/meminfo'
    probe pressure - cat /proc/pressure/memory
    probe selfcgroup - cat /proc/self/cgroup
    probe_root slice_limits - systemctl show user.slice -p MemoryMax -p MemoryHigh -p ManagedOOMPreference
    probe user_limits - systemctl --user show -p MemoryMax -p MemoryHigh

    head1 "h. OTHER OOM DAEMONS (earlyoom / nohang)"
    probe_root dpkg_oom 'earlyoom|nohang' sh -c 'dpkg -l 2>/dev/null'
    probe pgrep_earlyoom - sh -c 'pgrep -a earlyoom || echo "earlyoom: not running"'
    probe pgrep_nohang - sh -c 'pgrep -a nohang || echo "nohang: not running"'

    head1 "i. COPY VERIFICATION (sha256sum + bytes of what landed in the out dir)"
    if [ "$DRY" -eq 1 ]; then
        say "  [sha] WOULD RUN: sha256sum <each copy in $OUT>"
    elif [ "${#COPIES[@]}" -eq 0 ]; then
        say "  UNAVAILABLE: nothing was copied -- $(rel "$SRC") held no live artefact"
    else
        for f in "${COPIES[@]}"; do
            probe sha - sha256sum "$f"
            probe bytes - stat -c '%n  size=%s  mtime=%y' "$f"
            probe same - sh -c "cmp -s -- '$SRC/$(basename -- "$f")' '$f' && echo 'identical to source' || echo 'DIFFERS -- source changed while copying'"
        done
    fi

    head1 "DONE"
    say "  report   ${REPORT:-$OUT/kill_evidence.txt}"
    say "  next     read top-down: (a) fixes the window, (b)-(h) name the killer, (i) proves the copies"
    if [ "$(id -u)" -eq 0 ] && [ -n "$OWNER" ] && [ "$OWNER" != root ]; then
        if chown -R -- "$OWNER": "$OUT"; then say "  [own] chown -R $OWNER: $OUT"
        else say "  UNAVAILABLE: could not chown $OUT to $OWNER -- it stays root-owned"; fi
    fi
    printf '%s\n' "$OUT"
}

self_test() {
    local base="$PROV/collect_selftest"
    local tree="$base/tree" fake="$base/fakebin"
    local d="$tree/temp/box_width/dispersion" sout="$base/selftest_stdout.txt"
    local t rc outdir rep s f
    rm -rf -- "$base"
    mkdir -p -- "$d" "$tree/temp/box_width/provenance" "$fake" || return 1
    printf 'preamble\n[hb] step 10075/10200 elapsed=47906\n[died] rc=137\n' >"$d/run.log"
    printf 'step 10075/10200 eta 0.0 s\n' >"$d/dispersion_nsub12_solve.log"
    : >"$d/dispersion_nsub12_reduce.txt"
    printf 'NPZ-STUB-NOT-A-REAL-DUMP\n' >"$d/dump_box_base_sub12_pec_g2700.npz"
    for t in journalctl dmesg dpkg; do
        {
            printf '#!/bin/sh\n'
            printf 'echo "STUB %s $*"\n' "$t"
            printf 'echo "Dec 01 04:10:36 jojo-Swift kernel: oom-kill:constraint=CONSTRAINT_NONE oom_mem=5968332kB"\n'
            printf 'echo "ii  earlyoom  1.7-2  amd64  Early OOM Daemon"\n'
            printf 'exit 0\n'
        } >"$fake/$t"
        chmod +x "$fake/$t"
    done
    printf 'self-test: fake tree %s, stubs %s\n' "${tree#"$ROOT/"}" "${fake#"$ROOT/"}"
    PATH="$fake:$PATH" KILLEVID_ROOT="$tree" KILLEVID_NO_SUDO=1 bash "$SELF" >"$sout" 2>&1
    rc=$?
    outdir=$(find "$tree/temp/box_width/provenance" -mindepth 1 -maxdepth 1 -type d -name 'kill_evidence_*' | head -n 1)
    rep="$outdir/kill_evidence.txt"
    local nt=0 nbad=0
    chk() {
        local desc=$1
        shift
        nt=$((nt + 1))
        if "$@" >/dev/null 2>&1; then printf '  PASS  %s\n' "$desc"
        else printf '  FAIL  %s\n' "$desc"; nbad=$((nbad + 1)); fi
    }
    chk "run exits 0"                  test "$rc" -eq 0
    chk "out dir created"             test -d "$outdir"
    chk "report written"              test -s "$rep"
    for s in "a. KILL TIME" "b. DMESG" "c. JOURNAL -k" "d. systemd-oomd" \
             "e. BROAD JOURNAL" "f. DAY-WIDE SWEEP" "g. MEMORY" \
             "h. OTHER OOM DAEMONS" "i. COPY VERIFICATION"; do
        chk "section present: $s"      grep -Fq "$s" "$rep"
    done
    for f in run.log dispersion_nsub12_solve.log dispersion_nsub12_reduce.txt dump_box_base_sub12_pec_g2700.npz; do
        chk "copy landed: $f"          test -e "$outdir/$f"
    done
    chk "stub journalctl was used"    grep -Fq 'STUB journalctl' "$rep"
    chk "stub dmesg was used"         grep -Fq 'STUB dmesg' "$rep"
    chk "stub dpkg was used"          grep -Fq 'ii  earlyoom  1.7-2' "$rep"
    chk "copy byte-identical"         cmp -s "$d/run.log" "$outdir/run.log"
    chk "kill time recovered"         grep -Fq '[ktime] epoch' "$rep"
    chk "last stdout line is the dir" test "$(tail -n 1 "$sout")" = "$outdir"
    printf 'self-test: %d/%d checks passed\n' "$((nt - nbad))" "$nt"
    if [ "$nbad" -ne 0 ]; then
        printf 'self-test FAILED -- full child output: %s\n' "${sout#"$ROOT/"}"
        return 1
    fi
    printf 'self-test PASSED\n'
    return 0
}

if [ "$MODE" = selftest ]; then self_test; exit $?; fi
collect
exit $?
