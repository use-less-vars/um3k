#!/usr/bin/env bash
# =============================================================================
# apply_ckpt_patch.sh -- give tools/host/box/dispersion_nsub12.sh OPT-IN
# checkpoint/resume, once (and only once) the current solve has ended.
#
#   bash tools/host/box/apply_ckpt_patch.sh          # from anywhere
#   chmod +x tools/host/box/apply_ckpt_patch.sh      # once, if you want ./apply...
#
# WHAT IT CHANGES.  Applies ckpt_launcher.patch (same directory as this file) to
# tools/host/box/dispersion_nsub12.sh.  Every added line sits inside a branch
# that only fires when CKPT_DIR is in the environment: with CKPT_DIR unset the
# launcher's argv, its messages and its on-disk behaviour are exactly what they
# are today.  With CKPT_DIR set the solve is given --ckpt-dir/--ckpt-every/
# --ckpt-keep, and CKPT_RESUME=1 adds --resume.
#
# THE FOUR GATES, in order.  Nothing is written unless all of them pass:
#   1. no dispersion_nsub12.sh and no boxstudy.py process is alive -- patching
#      the script out from under a running solve is the one thing not to do;
#   2. the target's md5 is the one the patch was generated against (EXPECT_MD5)
#      below, and the file does not already carry the checkpoint block;
#   3. bash -n passes on the file as it stands;
#   4. patch --dry-run says the patch applies cleanly.
# THEN: a timestamped backup, `patch -p1 --forward`, bash -n again, and a line
# count + md5 printout.  If the post-patch bash -n fails, the backup is restored
# and the exit status is 3.  No backup is ever deleted, and no dump, .part.npz,
# solve log or reduce file of any run is touched.
#
# EXIT: 0 applied (or already applied), 1 refused before touching anything,
#       2 the patch did not apply, 3 applied-but-broken, backup restored.
# =============================================================================

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"     # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                     # repository root
TARGET="$HERE/dispersion_nsub12.sh"
PATCHF="$HERE/ckpt_launcher.patch"

# The md5 of the bytes ckpt_launcher.patch was generated against:
#   tools/host/box/dispersion_nsub12.sh @ git blob 03e4dc8b, 1539 lines.
# If the live file differs, this script stops: it cannot tell a harmless local
# edit from a different experiment's launcher, and patching blind is worse.
EXPECT_MD5="cc1abe0f9861cad0a2a93134c89e2a91"
LINES_BEFORE=1539
LINES_AFTER=1610
MARKER="CKPT_ARGS=()"          # appears in the file only after the patch
STAMP="$(date -u '+%Y%m%dT%H%M%SZ')"
BACKUP="$TARGET.bak.$STAMP"

say()  { printf '%s\n' "$*"; }
head_() { printf '%s\n' "----------------------------------------------------------------"; }
die()  { printf '[abort] %s\n' "$*" >&2; exit 1; }

for _t in patch bash md5sum wc pgrep; do
    command -v "$_t" >/dev/null 2>&1 || die "'$_t' is not on PATH; nothing was changed."
done
# patch needs scratch space for its --dry-run output and takes TMPDIR from the
# environment: an inherited TMPDIR on a read-only filesystem makes patch refuse
# even to CHECK the file, which would look like a bad patch.  /tmp is always there.
if [ -z "${TMPDIR:-}" ] || [ ! -d "$TMPDIR" ] || [ ! -w "$TMPDIR" ]; then
    export TMPDIR=/tmp
fi
[ -f "$TARGET" ] || die "no such file: $TARGET"
[ -f "$PATCHF" ] || die "no such file: $PATCHF (it must sit next to this script)"
[ -w "$TARGET" ] || die "$TARGET is not writable by $(id -un); nothing was changed."

head_
say " apply_ckpt_patch.sh   $STAMP"
say " root    $ROOT"
say " target  ${TARGET#"$ROOT"/}"
say " patch   ${PATCHF#"$ROOT"/}   ($(grep -c '^@@' "$PATCHF") hunk(s), md5 $(md5sum "$PATCHF" | cut -d' ' -f1))"

# --- 0. already done?  Say so and do nothing (idempotent, safe mid-solve) -----
if grep -qF -- "$MARKER" "$TARGET"; then
    head_
    say " ALREADY PATCHED: $MARKER is already in the file. Nothing was changed."
    say " Nothing below this line was run; the file's own checksum is"
    say "   $(md5sum "$TARGET" | cut -d' ' -f1)  ($(wc -l <"$TARGET") lines)"
    say " A backup from an earlier apply, if any: $(ls -1 -- "${TARGET}.bak."* 2>/dev/null | tail -1 || true)"
    exit 0
fi

# --- 1. is anything running it? ----------------------------------------------
# pgrep -f matches the whole command line, so BOTH processes a live solve has
# are caught: the launcher ("bash tools/host/box/dispersion_nsub12.sh") and the
# solver child ("python3 .../boxstudy.py --variant base ...").  A hit on an
# editor, pager or grep of either name counts as a hit too: that is the safe
# direction (the file could be clobbered from an open buffer), and the list is
# printed so the operator can see which it is.
HITS=""
while IFS= read -r _line; do
    [ -n "$_line" ] || continue
    _pid="${_line%% *}"
    [ "$_pid" = "$$" ] && continue          # this script
    [ "$_pid" = "$PPID" ] && continue       # the shell that started it
    case "$_line" in *apply_ckpt_patch.sh*) continue ;; esac
    HITS="$HITS  $_line
"
done < <(pgrep -af 'dispersion_nsub12|boxstudy' 2>/dev/null)
if [ -n "$HITS" ]; then
    head_
    say " REFUSED: something matching dispersion_nsub12|boxstudy is alive:"
    printf '%s' "$HITS"
    say ""
    say " Nothing was changed.  Wait for the solve to end (the launcher prints its"
    say " own STATUS line when it does), close any editor/pager/grep of those files,"
    say " and run this again."
    exit 1
fi

# --- 2. are these the bytes the patch was made for? --------------------------
NOW_MD5="$(md5sum "$TARGET" | cut -d' ' -f1)"
if [ "$NOW_MD5" != "$EXPECT_MD5" ]; then
    head_
    say " REFUSED: $TARGET is not the file this patch was generated against."
    say "   expected md5  $EXPECT_MD5   ($LINES_BEFORE lines, git blob 03e4dc8b)"
    say "   found    md5  $NOW_MD5   ($(wc -l <"$TARGET") lines)"
    say " Either it was already edited by hand (then apply the patch by hand, or"
    say " regenerate it with diff -u against your file), or this is a different"
    say " launcher.  Nothing was changed."
    exit 1
fi

# --- 3. the file as it stands must parse -------------------------------------
if ! bash -n "$TARGET" 2>/tmp/.apply_ckpt_n_before.$$; then
    head_
    say " REFUSED: bash -n already fails on $TARGET:"
    sed 's/^/   /' /tmp/.apply_ckpt_n_before.$$ >&2
    say " Nothing was changed."
    rm -f /tmp/.apply_ckpt_n_before.$$
    exit 1
fi
rm -f /tmp/.apply_ckpt_n_before.$$

# --- 4. would the patch apply?  (dry run: still nothing written) -------------
if ! out="$(cd "$ROOT" && patch -p1 --forward --dry-run --no-backup-if-mismatch \
                                --input="$PATCHF" 2>&1)"; then
    head_
    say " REFUSED: the patch does not apply cleanly (dry run). Nothing was changed."
    printf '%s\n' "$out" | sed 's/^/   /'
    exit 2
fi

# --- now write: backup, apply, verify ----------------------------------------
cp -p -- "$TARGET" "$BACKUP" || die "could not write the backup $BACKUP; nothing was changed."
if ! cmp -s -- "$TARGET" "$BACKUP"; then
    die "the backup $BACKUP does not match the target; nothing was changed."
fi

if ! out="$(cd "$ROOT" && patch -p1 --forward --no-backup-if-mismatch \
                                --input="$PATCHF" 2>&1)"; then
    head_
    say " FAILED: patch exited non-zero. Restoring the backup."
    printf '%s\n' "$out" | sed 's/^/   /'
    cp -p -- "$BACKUP" "$TARGET" && say "   restored $TARGET from ${BACKUP##*/}"
    exit 2
fi

if ! bash -n "$TARGET" 2>/tmp/.apply_ckpt_n_after.$$; then
    head_
    say " FAILED: the PATCHED file does not parse. Restoring the backup."
    sed 's/^/   /' /tmp/.apply_ckpt_n_after.$$ >&2
    cp -p -- "$BACKUP" "$TARGET" && say "   restored $TARGET from ${BACKUP##*/}"
    say "   md5 now $(md5sum "$TARGET" | cut -d' ' -f1) (was $EXPECT_MD5)"
    rm -f /tmp/.apply_ckpt_n_after.$$
    exit 3
fi
rm -f /tmp/.apply_ckpt_n_after.$$

NEW_LINES="$(wc -l <"$TARGET")"
NEW_MD5="$(md5sum "$TARGET" | cut -d' ' -f1)"

head_
say " APPLIED."
printf '%s\n' "$out" | sed 's/^/   /'
say "   lines   $LINES_BEFORE -> $NEW_LINES"
say "   md5     $NOW_MD5 -> $NEW_MD5"
say "   backup  ${BACKUP#"$ROOT"/}   (kept; delete it yourself once you are happy)"
if [ "$NEW_LINES" -ne "$LINES_AFTER" ]; then
    say "   NOTE: expected $LINES_AFTER lines after the patch, found $NEW_LINES."
    say "         The file parses, but it is not the file that was tested. Check it."
fi
head_
say " NEXT, when the solve is done (the syntax is unchanged when CKPT_DIR is unset):"
say "   CKPT_DIR=temp/box_width/ckpt bash tools/host/box/dispersion_nsub12.sh --dry-run"
say "   CKPT_DIR=temp/box_width/ckpt bash tools/host/box/dispersion_nsub12.sh"
say "   CKPT_DIR=temp/box_width/ckpt CKPT_RESUME=1 bash tools/host/box/dispersion_nsub12.sh   # after a kill"
exit 0
