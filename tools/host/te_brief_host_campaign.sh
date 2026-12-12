#!/bin/sh
# tools/host/te_brief_host_campaign.sh
#
# Assembles ONE review brief for the external theory engineer: a cover block of
# numbered asks (A-F), the whole draft host-measurement protocol verbatim, and
# the three source extracts the Campaign B residuals (R4, R8, R9-authority) need
# in order to be rulable.
#
# Usage, from the repository root:
#     sh tools/host/te_brief_host_campaign.sh > brief.md
#
# Writes to stdout only. Temporary files live in a mktemp directory and are
# removed on exit. Every path used here is relative to the repository root, so
# the script is portable to the operator's host. It invokes no git and reads no
# repository history: every statement it prints that is not authored prose is
# an extraction from a file it names on the spot.
#
# Extraction is by fixed-prefix match (awk index()==1), never by regex: the
# headings used as anchors contain '--', '.' and typewriter prose that a regex
# would have to escape. Every anchor is checked to match exactly one line, and
# every extracted section is checked to be at least $MIN_BYTES bytes.

set -u

PREREG=docs/prereg/prereg_host_measurement_campaign_v1.md
QUEUE=docs/design/decision_queue.md
CLOSURE=docs/handover/te_review_campaign_b_closure_request.md
CLAIM=docs/design/completeness_claim.md

# Anchors (fixed-prefix strings, verified unique in their files).
B6_START='### B6. Campaign B'"'"'s three residuals, and who moves each'
B6_END='## C. Not decisions — measurements that must be run'
CR8_START='## 8. Finding C -- the retention rule'
CR8_END='## 9. The defect class'
CC10_START='## 10. Rule 23 -- the appearance of verification: four recorded instances, and a mechanical remedy'

MIN_BYTES=200

fail() {
	printf 'FATAL: %s\n' "$1" >&2
	exit 1
}

# ---------------------------------------------------------------- prerequisites

for f in "$PREREG" "$QUEUE" "$CLOSURE" "$CLAIM"; do
	if [ ! -f "$f" ]; then
		fail "required input missing: $f (run this script from the repository root)"
	fi
	if [ ! -r "$f" ]; then
		fail "required input not readable: $f"
	fi
done

TMPD=$(mktemp -d) || fail "could not create a temporary directory (is TMPDIR writable?)"
trap 'rm -rf "$TMPD"' EXIT HUP INT TERM

BODY=$TMPD/brief.body
SIZES=$TMPD/sizes.txt
: > "$BODY"
: > "$SIZES"
TOTAL=0

# --------------------------------------------------------------------- emitters

# add_literal <n> <title> <file-with-prose> <provenance-line>
add_literal() {
	al_n=$1; al_title=$2; al_text=$3; al_prov=$4
	al_size=$(wc -c < "$al_text")
	{
		printf '\n<!-- ==== SECTION %s: %s ==== -->\n' "$al_n" "$al_title"
		printf 'provenance: %s\n\n' "$al_prov"
		cat "$al_text"
	} >> "$BODY"
	printf 'section %s (%s): %s bytes\n' "$al_n" "$al_title" "$al_size" >> "$SIZES"
	TOTAL=$((TOTAL + al_size))
}

# add_whole <n> <title> <source-file>
add_whole() {
	aw_n=$1; aw_title=$2; aw_src=$3
	aw_size=$(wc -c < "$aw_src")
	aw_lines=$(awk 'END { print NR }' "$aw_src")
	if [ "$aw_size" -lt "$MIN_BYTES" ]; then
		fail "section $aw_n extracted <200 bytes"
	fi
	{
		printf '\n<!-- ==== SECTION %s: %s ==== -->\n' "$aw_n" "$aw_title"
		printf 'provenance: %s, whole file verbatim (%s lines, %s bytes)\n\n' \
			"$aw_src" "$aw_lines" "$aw_size"
		cat "$aw_src"
	} >> "$BODY"
	printf 'section %s (%s): %s bytes\n' "$aw_n" "$aw_title" "$aw_size" >> "$SIZES"
	TOTAL=$((TOTAL + aw_size))
}

# count_prefix <file> <anchor>
count_prefix() {
	awk -v A="$2" 'index($0, A) == 1 { c++ } END { print c + 0 }' "$1"
}

# first_line <file> <anchor>
first_line() {
	awk -v A="$2" 'index($0, A) == 1 { print NR; exit }' "$1"
}

# add_extract <n> <title> <source-file> <start-anchor> <end-anchor-or-empty>
# The end anchor line is EXCLUDED from the extract.
add_extract() {
	ae_n=$1; ae_title=$2; ae_src=$3; ae_a=$4; ae_b=$5

	ae_cs=$(count_prefix "$ae_src" "$ae_a")
	if [ "$ae_cs" -ne 1 ]; then
		fail "section $ae_n start anchor matched $ae_cs lines in $ae_src (must be exactly 1): $ae_a"
	fi
	ae_s=$(first_line "$ae_src" "$ae_a")

	if [ -n "$ae_b" ]; then
		ae_ce=$(count_prefix "$ae_src" "$ae_b")
		if [ "$ae_ce" -ne 1 ]; then
			fail "section $ae_n end anchor matched $ae_ce lines in $ae_src (must be exactly 1): $ae_b"
		fi
		ae_e=$(( $(first_line "$ae_src" "$ae_b") - 1 ))
		if [ "$ae_e" -lt "$ae_s" ]; then
			fail "section $ae_n end anchor precedes its start anchor in $ae_src"
		fi
	else
		ae_e=$(awk 'END { print NR }' "$ae_src")
	fi

	ae_out=$TMPD/sec$ae_n.part
	awk -v S="$ae_s" -v E="$ae_e" 'NR >= S && NR <= E' "$ae_src" > "$ae_out"

	ae_size=$(wc -c < "$ae_out")
	if [ "$ae_size" -lt "$MIN_BYTES" ]; then
		fail "section $ae_n extracted <200 bytes"
	fi

	ae_lines=$(awk 'END { print NR }' "$ae_src")
	{
		printf '\n<!-- ==== SECTION %s: %s ==== -->\n' "$ae_n" "$ae_title"
		printf 'provenance: %s, lines %s-%s of %s lines, extracted verbatim; start anchor "%s"' \
			"$ae_src" "$ae_s" "$ae_e" "$ae_lines" "$ae_a"
		if [ -n "$ae_b" ]; then
			printf '; end anchor (excluded) "%s"' "$ae_b"
		else
			printf '; section runs to end of file'
		fi
		printf '; %s bytes\n\n' "$ae_size"
		cat "$ae_out"
	} >> "$BODY"
	printf 'section %s (%s): %s bytes\n' "$ae_n" "$ae_title" "$ae_size" >> "$SIZES"
	TOTAL=$((TOTAL + ae_size))
}

# ---------------------------------------------------------------- COVER BLOCK

COVER=$TMPD/cover.txt
cat > "$COVER" <<'COVER_EOF'
WHAT THIS IS

This is a review request. It carries one draft measurement protocol, reproduced
whole as section 2, and three residual items from an earlier ruling family
(Campaign B), reproduced as sections 3 to 6. It asks for six rulings, lettered
A to F below.

Nothing has been run. No acquisition has been authorised. No result exists. The
protocol says so itself, in its own status line, which is line 3 of the
document reproduced in section 2:

  **Status: DRAFT v1. NOT FROZEN. NOT HASHED. NO ACQUISITION AUTHORISED.
  NOTHING HAS BEEN RUN UNDER THIS TEXT.**

The protocol authorises nothing until it is frozen, and it is not frozen: it is
a draft and it is unhashed. Its own sections 1.1, 1.3 and 12 state its limits.

THE ASKS

A. Protocol section 3: authorise, or refuse. It asks for two additive code
   changes, and until both exist neither measurement can be made:
     (i)  publish the station-fit amplitudes A_V, B_V, A_I, B_I, with beta,
          for every station (section 3.1);
     (ii) a known-termination far-end run mode, a PEC short (section 3.2).
   Answer for each change; a split answer is an answer.

B. Protocol section 13: answer Q1 to Q7. All seven questions are quoted
   verbatim in section 2 of this brief, inside the whole protocol, so they are
   not repeated here.

C. Protocol section 5.2: rank the two candidates and say which to run. They are
   (a) frequency-domain calibration with a known short at two or more line
   lengths, and (b) time-domain separation of incident and reflected pulses at
   one station. Say: run (a), run (b), run both, or run neither.

D. R4, the retention rule: the rule's operative text is section 4 of this
   brief, quoted verbatim there so that it can be ruled on as text and not as
   intent. Rule on which level the rule binds at: the ignore-rule level, the
   manifest level, or both.

E. R8, Rule 23: the Rule 23 text is section 5 of this brief. Check that text
   against your own invariant and say whether verbatim adoption of that
   numbered invariant may be claimed.

F. R9, the authority half only: one sentence, on section 6 of this brief.

WHAT IS NOT BEING ASKED

No numerical threshold. No acceptance verdict on anything. No physics ruling.
No reopening of DR-46. No C12 work of any kind. No `host_bash`, and no access to
any host machine. Every ask above is answerable from text, before any run.
COVER_EOF

add_literal "COVER BLOCK" "review request over a draft, unfrozen protocol plus three Campaign B residuals" \
	"$COVER" \
	"literal prose authored by this script, not an extraction; the status sentence is quoted verbatim from line 3 of $PREREG"

# ------------------------------------------------------------------- SECTION 1

S1=$TMPD/s1.txt
cat > "$S1" <<'S1_EOF'
The protocol under review is section 2 of this brief, reproduced whole and verbatim; its own sections 1.1, 1.3 and 12 state its limits.
S1_EOF

add_literal "1" "pointer to the protocol" "$S1" \
	"literal prose authored by this script, not an extraction; the protocol itself follows as section 2"

# ------------------------------------------------------------------- SECTION 2

add_whole "2" "the protocol under review, whole file verbatim" "$PREREG"

# ------------------------------------------------------------------- SECTION 3

add_extract "3" "B6 -- Campaign B's three residuals, and who moves each" \
	"$QUEUE" "$B6_START" "$B6_END"

# ------------------------------------------------------------------- SECTION 4

add_extract "4" "Finding C -- the retention rule, R4's missing operative text" \
	"$CLOSURE" "$CR8_START" "$CR8_END"

# ------------------------------------------------------------------- SECTION 5

add_extract "5" "Rule 23 -- the appearance of verification, R8's missing text" \
	"$CLAIM" "$CC10_START" ""

# ------------------------------------------------------------------- SECTION 6

S6=$TMPD/s6.txt
cat > "$S6" <<'S6_EOF'
The ruling's instruction here is procedural, and B6 quotes it: "For
`docs/design/decision_register.md`, first attempt exact recovery from
repository history. If no authoritative version exists, do not fabricate one or
assume `defect_register.md` is interchangeable".

B6 then reports the outcome of that recovery attempt in its own words: "no
commit reachable from HEAD has ever added, modified or deleted
`docs/design/decision_register.md`, and the path is absent from the working
tree". The ruling's own fallback therefore applies, and B6 quotes it too: "The
project owner must explicitly designate the authoritative decision-register
location and repair the KB pointer accordingly." B6 names the pointer that would
need repairing as `docs/kb/REGISTRY/decisions.md`:15-20, and observes that the
designation is a one-line act: point the KB at `defect_register.md` as the
register, or create the missing file, or drop the pointer.

The question, in one sentence: does the owner's designation remain the only
route to an authoritative decision register, or does something already in the
tree settle which register is authoritative?
S6_EOF

add_literal "6" "R9, the authority half -- which decision register is authoritative" "$S6" \
	"literal prose authored by this script; the two quoted passages are verbatim from item B6 in $QUEUE, extracted as section 3"

# ------------------------------------------------------------------- SECTION 7

S7=$TMPD/s7.txt
cat > "$S7" <<'S7_EOF'
A and B unblock two code changes and, after those, a freeze. Nothing can be
measured before both changes exist, and the matrix cannot be frozen before the
seven questions are answered.

C changes the run matrix. Which of section 5.2's two candidates is run decides
which rows exist at all; running neither removes method 2 from the campaign.

D, E and F close three residuals of Campaign B -- R4, R8, and the authority half
of R9 -- each of which now waits on a different party, and each of which this
brief puts in front of the one party that can move it.

One asymmetry, stated because it cannot be cured afterwards: an answer arriving
after a run is invisible to the protocol. The protocol forbids retrospective
justification (its section 1.3, item 2, in section 2 of this brief), so a run
executed before the text is frozen cannot be cited under it afterwards.
Answering before the freeze is therefore not a courtesy; it is the only ordering
in which the answer can matter.
S7_EOF

add_literal "7" "closing -- what an answer changes" "$S7" \
	"literal prose authored by this script; the retrospective-justification point is drawn from section 1.3 item 2 of $PREREG, in section 2 of this brief"

# ------------------------------------------------------------------- the brief

cat "$BODY"

printf '\n<!-- ==== SIZE REPORT: section body bytes; a truncated paste is visible here ==== -->\n'
cat "$SIZES"
printf 'TOTAL: %s bytes\n' "$TOTAL"
