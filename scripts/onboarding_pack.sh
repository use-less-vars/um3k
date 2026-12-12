#!/bin/sh
# Onboarding pack v2 helper: emit, or verify, docs/design/onboarding/.
set -u
SELF=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DIR=$(CDPATH= cd -- "$SELF/../docs/design/onboarding" && pwd) || {
  echo "onboarding_pack: pack directory not found next to $SELF" >&2; exit 1; }
FILES="00_README.md 01_ARCHITECTURE.md 02_PHYSICS_ROADMAP.md 03_KNOWN_BUGS.md 04_HISTORY_AND_VISION.md 05_GOVERNANCE.md 06_CURRENT_WORK.md 07_GLOSSARY.md 08_OPERATING_LIMITS.md STATE.json"

usage() {
  cat <<EOF
usage: onboarding_pack.sh <command> [arg]
  list          each pack file with its byte count
  cat-all       all ten files in reading order, bannered, one paste
  cat <name>    one file: 06 | 06_CURRENT_WORK | 06_CURRENT_WORK.md
  verify        recompute wc -c and sha256 against STATE.json
  -h            this message
pack: $DIR
EOF
}

sizes() { for f in $FILES; do printf '%7s  %s\n' "$(wc -c < "$DIR/$f" | tr -d ' ')" "$f"; done; }

resolve() {
  [ -f "$DIR/$1" ] && { echo "$1"; return 0; }
  for f in $FILES; do
    case $f in "$1"|"$1".md|"$1"_*) echo "$f"; return 0;; esac
  done
  return 1
}

verify() {
  if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 not found: cannot compare against STATE.json; hashes follow" >&2
    sizes; sha256sum "$DIR"/* 2>/dev/null; exit 2
  fi
  python3 - "$DIR" <<'PY'
import hashlib, json, os, sys
d = sys.argv[1]
st = json.load(open(os.path.join(d, "STATE.json")))
bad = 0
tot = 0
for name in sorted(st["files"]):
    rec = st["files"][name]
    b = open(os.path.join(d, name), "rb").read()
    n = len(b)
    tot += n
    got = hashlib.sha256(b).hexdigest()
    note = ""
    if name == "STATE.json":
        # a file cannot contain its own digest: it pins the hash of its own
        # content with that one field zeroed, so compare on that basis.
        got = hashlib.sha256(b.replace(rec["sha256"].encode(), b"0" * 64, 1)).hexdigest()
        note = "  (self-pinned)"
    ok = got == rec["sha256"] and n == rec["bytes"]
    bad += 0 if ok else 1
    print("%-26s %s %7d B%s" % (name, "PASS" if ok else "FAIL", n, note))
print("total %d B; recorded %d B; limit %d B" % (tot, st["total_bytes"], st["total_limit_bytes"]))
print("TOTAL " + ("PASS" if tot == st["total_bytes"] else "FAIL"))
sys.exit(1 if bad or tot != st["total_bytes"] else 0)
PY
}

case ${1:-} in
  list)    sizes ;;
  cat-all)
    for f in $FILES; do
      printf '===== %s =====\n' "$f"
      cat "$DIR/$f"
      printf '\n'
    done ;;
  cat)
    [ $# -ge 2 ] || { usage; exit 2; }
    f=$(resolve "$2") || { echo "onboarding_pack: no such pack file: $2" >&2; exit 2; }
    cat "$DIR/$f" ;;
  verify)  verify ;;
  -h|--help|help) usage ;;
  *) usage; exit 1 ;;
esac
