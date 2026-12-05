#!/usr/bin/env python3
"""Read-only structural checker for the TE review v9 request document.

Every check locates its subject by heading or pattern; no line number is
hardcoded. The checked document and the rulings document are opened
read-only ("rb"). Output is one DOC line, one CHECK line per check,
indented diagnostics for any failure, and a SUMMARY line. The exit status
is 0 only when every check passes.
"""

import hashlib
import os
import re
import sys

DEFAULT_DOC = ("docs", "handover", "te_review_v9_request.md")
DEFAULT_RULINGS = ("docs", "design", "te_rulings_v9.md")

EXPECTED_SECTION_NUMBERS = list(range(0, 14))
REQUIRED_SUBSECTIONS = ("4.1", "4.2", "7.1")
DOCSTRING_PHRASE = "eighth of a guide wavelength"

NINE_CODE_MEMBERS = ("GAMMA_HAS_NO_UNCERTAINTY",
                     "GAMMA_HAS_NO_LABEL_OR_CLASS")
RULING_TABLE_HEADER = ("ruling", "what it required", "where it landed")
VERSION_TABLE_HEADER = ("revision", "commit", "lines", "sha256",
                        "what it did")
VERSION_DIGEST = re.compile(r"\b[0-9a-fA-F]{64}\b")
VERSION_NO_DIGEST_PHRASES = ("not recomputed", "no digest",
                             "digest not recorded", "not recorded",
                             "no sha256")
PLAIN_INTEGER = re.compile(r"[0-9]+")
RETIRED_CODE_NAMES = ("GAMMA_HAS_NO_PROVENANCE",
                      "DECLARED_GAMMA_IS_THE_RECORDS_OWN_RATIO")
REPLACEMENT_CODE_NAMES = ("GAMMA_HAS_NO_UNCERTAINTY",
                          "GAMMA_HAS_NO_LABEL_OR_CLASS",
                          "GAMMA_HAS_NO_LINEAGE",
                          "GAMMA_LINEAGE_OVERLAPS_RECORD")

RETIRED_DEMAND_PHRASES = ("corrected as the flaw",
                          "must be corrected",
                          "should be corrected to a quarter",
                          "asked for the docstring to be")
DOCSTRING_NEGATIONS = ("is correct",
                       "no correction",
                       "no surviving sentence",
                       "retracted",
                       "rules that figure correct")
DOCSTRING_DEMAND = re.compile(r"correct|flaw|must be|should be|needs to be|"
                              r"required to be")

SCALAR_REJECTION_CUES = ("not ", "n't", "never", "reject", "refus",
                         "retract", "revision 1", "special case",
                         "isotropic", "rather than", "instead of",
                         "only where")

PROVENANCE_OFFENCES = (
    re.compile(r"(?:free-text|free text)\s+provenance\s+string\s+"
               r"(?:is|serves|acts|counts)\s+(?:the\s+|a\s+)?"
               r"(?:test|proof|evidence|basis|sufficient|enough)",
               re.IGNORECASE),
    re.compile(r"provenance\s+string\s+is\s+the\s+test", re.IGNORECASE),
    re.compile(r"tests?\s+of\s+(?:the\s+)?independence\s+is\s+(?:a\s+|the\s+)?"
               r"(?:free-text\s+|free text\s+)?provenance", re.IGNORECASE),
    re.compile(r"independence\s+is\s+(?:established|proved|shown|determined)"
               r"\s+by\s+(?:a\s+|the\s+)?(?:free-text\s+|free text\s+)?"
               r"provenance", re.IGNORECASE),
    re.compile(r"provenance\s+string\s+(?:is|remains)\s+(?:a\s+)?sufficient",
               re.IGNORECASE),
)

BARE_LINE_POINTER = re.compile(r"\bline\s+\d+", re.IGNORECASE)


class Source(object):
    """A file read once, in full, read-only."""

    def __init__(self, path):
        self.path = path
        with open(path, "rb") as handle:
            self.raw = handle.read()
        self.text = self.raw.decode("utf-8", "replace")
        self.lines = split_lines(self.text)
        self.sha256 = hashlib.sha256(self.raw).hexdigest()


def split_lines(text):
    if text.endswith("\n"):
        return text[:-1].split("\n")
    if not text:
        return []
    return text.split("\n")


def section_heading_pattern(number):
    return re.compile(r"^##\s+%d\." % number)


def find_heading(lines, pattern):
    for index, line in enumerate(lines):
        if pattern.match(line):
            return index
    return None


def section_bounds(lines, number):
    """Return (start, end) indexes of the `## <number>.` section, or None."""
    start = find_heading(lines, section_heading_pattern(number))
    if start is None:
        return None
    return start, block_end(lines, start)


def block_end(lines, start):
    """Index of the first top-level `## ` heading after `start`, else len."""
    for index in range(start + 1, len(lines)):
        if re.match(r"^## ", lines[index]):
            return index
    return len(lines)


def table_cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_table_line(line):
    return line.strip().startswith("|")


def table_blocks(lines, start, end):
    """Group the table lines between start and end into consecutive blocks."""
    blocks = []
    current = []
    for index in range(start, end):
        if is_table_line(lines[index]):
            if current and index == current[-1] + 1:
                current.append(index)
            else:
                if current:
                    blocks.append(current)
                current = [index]
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def is_delimiter_row(line):
    stripped = line.strip()
    return bool(re.match(r"^\|[\s:|-]+\|$", stripped)) and "-" in stripped


def first_bold(text):
    match = re.search(r"\*\*(.+?)\*\*", text)
    if match is None:
        return None
    return " ".join(match.group(1).split())


def segments(line):
    """Split a line into sentence-like segments for local classification."""
    return re.split(r"[.;]\s+", line)


def check_ascii(doc):
    problems = []
    high = sum(1 for byte in doc.raw if byte >= 0x80)
    if high:
        problems.append("%d byte(s) at or above 0x80 in the source" % high)
    for label, needle in (("em dash U+2014", "\u2014"),
                          ("en dash U+2013", "\u2013"),
                          ("tab", "\t"),
                          ("carriage return", "\r")):
        count = doc.text.count(needle)
        if count:
            problems.append("%d %s character(s)" % (count, label))
    if not doc.text.endswith("\n"):
        problems.append("the file does not end with a newline")
    elif doc.text.endswith("\n\n"):
        problems.append("the file ends with more than one trailing newline")
    return (not problems), problems


def check_headings(doc):
    problems = []
    found = []
    for index, line in enumerate(doc.lines):
        match = re.match(r"^##\s+(\d+)\.", line)
        if match:
            found.append((index + 1, int(match.group(1))))
    numbers = [number for _, number in found]
    if numbers != EXPECTED_SECTION_NUMBERS:
        problems.append("numbered section headings are %s, expected %s"
                        % (numbers, EXPECTED_SECTION_NUMBERS))
        seen = set()
        for line_no, number in found:
            if number in seen:
                problems.append("line %d: duplicate section number %d"
                                % (line_no, number))
            seen.add(number)
        missing = [number for number in EXPECTED_SECTION_NUMBERS
                   if number not in seen]
        if missing:
            problems.append("missing section number(s) %s" % (missing,))
        extra = [number for number in numbers
                 if number not in EXPECTED_SECTION_NUMBERS]
        if extra:
            problems.append("unexpected section number(s) %s" % (extra,))
        gaps = [number for number in seen if number + 1 in seen
                and number + 1 not in range(min(seen), max(seen) + 1)]
        if gaps:
            problems.append("section numbers are not contiguous: %s"
                            % (gaps,))
    for label in REQUIRED_SUBSECTIONS:
        pattern = re.compile(r"^###\s+%s(?:\s|$)" % re.escape(label))
        if find_heading(doc.lines, pattern) is None:
            problems.append("missing subheading '### %s'" % label)
    return (not problems), problems


def section11_outcomes(lines):
    """Map RQ number -> (line number, outcome phrase) in section 11."""
    problems = []
    outcomes = {}
    bounds = section_bounds(lines, 11)
    if bounds is None:
        return outcomes, ["section 11 heading ('## 11.') not found"]
    start, end = bounds
    rows = 0
    for index in range(start, end):
        line = lines[index]
        match = re.match(r"^\|\s*RQ(\d+)\s*\|", line)
        if match is None:
            continue
        rq = int(match.group(1))
        cells = table_cells(line)
        if len(cells) < 3:
            problems.append("line %d: RQ%d row carries %d cells, need 3"
                            % (index + 1, rq, len(cells)))
            continue
        outcome = first_bold(cells[2])
        if outcome is None:
            problems.append("line %d: RQ%d outcome cell carries no bold "
                            "outcome" % (index + 1, rq))
            continue
        if rq in outcomes:
            problems.append("line %d: duplicate RQ%d row" % (index + 1, rq))
        outcomes[rq] = (index + 1, outcome)
        rows += 1
    if rows == 0:
        problems.append("section 11 carries no '| RQ<n> |' table rows")
    return outcomes, problems


def rulings_outcomes(lines):
    """Map RQ number -> outcome phrase from the rulings document."""
    problems = []
    outcomes = {}
    for index, line in enumerate(lines):
        match = re.match(r"^\|\s*RQ(\d+)(?=[\s|])", line)
        if match is None:
            continue
        rq = int(match.group(1))
        if rq in outcomes:
            continue
        cells = table_cells(line)
        if len(cells) < 2:
            problems.append("line %d: RQ%d ruling row carries fewer than two "
                            "cells" % (index + 1, rq))
            continue
        outcome = first_bold(cells[1])
        if outcome is None:
            problems.append("line %d: RQ%d ruling cell carries no bold "
                            "outcome" % (index + 1, rq))
            continue
        outcomes[rq] = outcome
    if not outcomes:
        problems.append("no '| RQ<n> ... |' ruling rows found")
    return outcomes, problems


def check_section11(doc, rulings, rulings_error):
    problems = []
    outcomes, doc_problems = section11_outcomes(doc.lines)
    problems.extend(doc_problems)
    if rulings is None:
        problems.append(rulings_error or "the rulings document is unavailable")
        return False, problems
    expected, ruling_problems = rulings_outcomes(rulings.lines)
    problems.extend(ruling_problems)
    for rq in sorted(outcomes):
        line_no, outcome = outcomes[rq]
        if rq not in expected:
            problems.append("line %d: RQ%d has no recorded ruling in %s"
                            % (line_no, rq, rulings.path))
        elif outcome != expected[rq]:
            problems.append("line %d: RQ%d records %r, the ruling records %r"
                            % (line_no, rq, outcome, expected[rq]))
    for rq in sorted(expected):
        if rq not in outcomes:
            problems.append("RQ%d is missing from section 11's table" % rq)
    return (not problems), problems


def check_docstring(doc):
    problems = []
    for index, line in enumerate(doc.lines):
        if DOCSTRING_PHRASE in line:
            for segment in segments(line):
                if DOCSTRING_PHRASE not in segment:
                    continue
                lowered = segment.lower()
                if any(marker in lowered for marker in DOCSTRING_NEGATIONS):
                    continue
                if DOCSTRING_DEMAND.search(lowered):
                    problems.append("line %d: a sentence asks for the phrase "
                                    "to be corrected: %s"
                                    % (index + 1, " ".join(segment.split())))
        for phrase in RETIRED_DEMAND_PHRASES:
            if phrase in line:
                lowered = line.lower()
                if "retract" not in lowered and "revision 1" not in lowered:
                    problems.append("line %d: carries the retired demand "
                                    "phrase %r with no retraction" %
                                    (index + 1, phrase))
    return (not problems), problems


def check_scalar_gamma(doc):
    problems = []
    for index, line in enumerate(doc.lines):
        lowered = line.lower()
        candidate = "sigma_gamma" in line or ("scalar" in lowered
                                              and "gamma" in lowered)
        if not candidate:
            continue
        if not any(cue in lowered for cue in SCALAR_REJECTION_CUES):
            problems.append("line %d: names the scalar gamma form without a "
                            "rejection cue" % (index + 1))
    return (not problems), problems


def check_provenance(doc):
    problems = []
    for index, line in enumerate(doc.lines):
        if "provenance" not in line.lower():
            continue
        for pattern in PROVENANCE_OFFENCES:
            if pattern.search(line):
                problems.append("line %d: makes a free-text provenance string "
                                "the test of independence: %s"
                                % (index + 1, " ".join(line.split())[:160]))
                break
    return (not problems), problems


def roster_rows(lines):
    """Return (line number, code name) for the code rows of section 8."""
    bounds = section_bounds(lines, 8)
    if bounds is None:
        return None, ["section 8 heading ('## 8.') not found"]
    start, end = bounds
    rows = []
    for index in range(start, end):
        match = re.match(r"^\|\s*`([A-Z][A-Z0-9_]*)`\s*\|", lines[index])
        if match:
            rows.append((index + 1, match.group(1)))
    return rows, []


def check_codes_nine(doc):
    problems = []
    rows, roster_problems = roster_rows(doc.lines)
    problems.extend(roster_problems)
    if rows is None:
        return False, problems
    names = [name for _, name in rows]
    if len(rows) != 9:
        problems.append("section 8 carries %d code row(s), expected exactly "
                        "9: %s" % (len(rows), names))
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        problems.append("section 8 repeats code row(s) %s" % (duplicates,))
    for name in NINE_CODE_MEMBERS:
        if name not in names:
            problems.append("code %s is not a member of section 8's roster"
                            % name)
    return (not problems), problems


def check_code_names(doc):
    problems = []
    for name in RETIRED_CODE_NAMES:
        if name in doc.text:
            hits = [index + 1 for index, line in enumerate(doc.lines)
                    if name in line]
            problems.append("the retired code name %s is still present at "
                            "line(s) %s" % (name, hits))
    for name in REPLACEMENT_CODE_NAMES:
        if name not in doc.text:
            problems.append("the replacement code %s is missing" % name)
    rows, roster_problems = roster_rows(doc.lines)
    problems.extend(roster_problems)
    for line_no, name in rows or ():
        if "PROVENANCE" in name or "OWN_RATIO" in name or "STRING" in name:
            problems.append("line %d: code name %s uses retired provenance "
                            "vocabulary" % (line_no, name))
    return (not problems), problems


def check_fragments(doc):
    problems = []
    lines = doc.lines
    start = find_heading(lines, re.compile(r"^##\s+Revision log"))
    if start is None:
        return False, ["revision log heading ('## Revision log') not found"]
    end = block_end(lines, start)
    blocks = table_blocks(lines, start, end)
    rows = []
    for block in blocks:
        if table_cells(lines[block[0]]) == list(RULING_TABLE_HEADER):
            rows = [(index, table_cells(lines[index])) for index in block]
            break
    if len(rows) < 3:
        return False, ["the revision log carries no table headed "
                       "'| ruling | what it required | where it landed |' "
                       "(%d table block(s) seen)" % len(blocks)]
    if not is_delimiter_row(lines[rows[1][0]]):
        problems.append("line %d: the revision log table has no delimiter "
                        "row" % (rows[1][0] + 1))
    ranges = {}
    for number in EXPECTED_SECTION_NUMBERS:
        bounds = section_bounds(lines, number)
        if bounds is not None:
            ranges[number] = bounds
    for index, cells in rows[2:]:
        line_no = index + 1
        if len(cells) != 3:
            problems.append("line %d: the row carries %d cells, expected 3"
                            % (line_no, len(cells)))
            continue
        match = re.match(r'^section (\d+), "(.*)"$', cells[2])
        if match is None:
            problems.append("line %d: the third cell is not "
                            "'section <n>, \"<fragment>\"': %r"
                            % (line_no, cells[2]))
            continue
        section_number = int(match.group(1))
        fragment = match.group(2)
        occurrences = [(number + 1, lines[number].count(fragment))
                       for number in range(len(lines)) if fragment in lines[number]]
        total = sum(count for _, count in occurrences)
        if total != 2:
            problems.append("line %d: fragment %r occurs %d time(s), expected "
                            "exactly 2" % (line_no, fragment, total))
            continue
        on_row = lines[index].count(fragment)
        if on_row != 1:
            problems.append("line %d: fragment %r occurs %d time(s) in its own "
                            "row, expected 1" % (line_no, fragment, on_row))
            continue
        others = [(number, count) for number, count in occurrences
                  if number != line_no]
        if len(others) != 1 or others[0][1] != 1:
            problems.append("line %d: fragment %r has occurrences %s outside "
                            "its own row, expected one"
                            % (line_no, fragment, others))
            continue
        target = others[0][0] - 1
        if section_number not in ranges:
            problems.append("line %d: section %d is not present in the document"
                            % (line_no, section_number))
            continue
        low, high = ranges[section_number]
        if not low <= target < high:
            problems.append("line %d: fragment %r recurs at line %d, outside "
                            "section %d (lines %d to %d)"
                            % (line_no, fragment, target + 1, section_number,
                               low + 1, high))
    for index, line in enumerate(lines):
        if not is_table_line(line):
            continue
        cells = table_cells(line)
        if len(cells) < 3:
            continue
        if BARE_LINE_POINTER.search(cells[2]):
            problems.append("line %d: a third table cell carries a bare line "
                            "pointer: %r" % (index + 1, cells[2]))
    return (not problems), problems


def check_structure(doc):
    problems = []
    lines = doc.lines
    indices = [index for index, line in enumerate(lines) if is_table_line(line)]
    blocks = []
    current = []
    for index in indices:
        if current and index == current[-1] + 1:
            current.append(index)
        else:
            if current:
                blocks.append(current)
            current = [index]
    if current:
        blocks.append(current)
    for block in blocks:
        if len(block) < 2 or not is_delimiter_row(lines[block[1]]):
            problems.append("the table starting at line %d has no delimiter "
                            "row" % (block[0] + 1))
    for index, line in enumerate(lines):
        if line.strip() != "":
            continue
        if 0 < index < len(lines) - 1:
            if is_table_line(lines[index - 1]) and is_table_line(lines[index + 1]):
                problems.append("line %d: an empty line falls inside a table"
                                % (index + 1))
    if not doc.text.endswith("\n"):
        problems.append("the file does not end with a newline")
    elif doc.text.endswith("\n\n"):
        problems.append("the file ends with more than one trailing newline")
    return (not problems), problems


def version_table_rows(lines):
    """Return (header line number, [(line number, cells), ...]) or (None, []).

    The table is located by its header cells alone, never by line number.
    """
    for block in table_blocks(lines, 0, len(lines)):
        header = [cell.lower() for cell in table_cells(lines[block[0]])]
        if header != list(VERSION_TABLE_HEADER):
            continue
        data = block[1:]
        if data and is_delimiter_row(lines[data[0]]):
            data = data[1:]
        return block[0] + 1, [(index + 1, table_cells(lines[index]))
                              for index in data]
    return None, []


def check_version_table(doc):
    """Check the revision table that identifies each revision of the file.

    The rows are checked for consecutive numbering, for a bare integer line
    count in cell 3, and for a sha256 cell that carries either a full 64
    character hex digest or a stated absence of one. NO digest VALUE is
    verified here, and none can be: each row records the digest of the file
    as committed in that row's commit, a document cannot carry the digest of
    its own final bytes, and confirming that number needs the commit history,
    which this script does not read. The line count is the verifiable half,
    because filling a row changes cell text on an existing line and adds no
    line, so the newest row's stated count must equal the document's actual
    count and stops matching the moment the document is edited without a new
    row. Commit cells are not inspected: an abbreviated sha and a full 40
    character sha are both acceptable.
    """
    problems = []
    header_line, rows = version_table_rows(doc.lines)
    if header_line is None:
        return False, ["no table whose header cells are 'revision', 'commit', "
                       "'lines', 'sha256', 'what it did' was found"]
    if len(rows) < 2:
        problems.append("line %d: the version table carries %d data row(s), "
                        "expected at least 2" % (header_line, len(rows)))
    stated_lines = []
    for position, (line_no, cells) in enumerate(rows, start=1):
        if len(cells) != 5:
            problems.append("line %d: the version table row carries %d "
                            "cell(s), expected 5: %r"
                            % (line_no, len(cells), cells))
            stated_lines.append((line_no, None))
            continue
        if not PLAIN_INTEGER.fullmatch(cells[0]):
            problems.append("line %d: the revision cell is %r, which is not "
                            "a plain integer" % (line_no, cells[0]))
        elif int(cells[0]) != position:
            problems.append("line %d: the revision cell reads %r where row "
                            "%d of the table sits, so the rows are not "
                            "numbered 1, 2, 3, ... consecutively with none "
                            "missing and none repeated"
                            % (line_no, cells[0], position))
        if PLAIN_INTEGER.fullmatch(cells[2]):
            stated_lines.append((line_no, int(cells[2])))
        else:
            problems.append("line %d: the line count cell is %r, which is "
                            "not a bare integer (backticks, words or units "
                            "are a failure)" % (line_no, cells[2]))
            stated_lines.append((line_no, None))
        if not VERSION_DIGEST.search(cells[3]):
            lowered = cells[3].lower()
            if not any(phrase in lowered
                       for phrase in VERSION_NO_DIGEST_PHRASES):
                problems.append("line %d: the sha256 cell is %r, which "
                                "carries neither a full 64 character hex "
                                "digest nor a stated absence of one such as "
                                "'not recomputed'" % (line_no, cells[3]))
    if stated_lines:
        line_no, stated = stated_lines[-1]
        if stated is not None and stated != len(doc.lines):
            problems.append("line %d: the newest row states %d lines and the "
                            "document now carries %d lines, so the document "
                            "changed length after that row was written and a "
                            "new row is required"
                            % (line_no, stated, len(doc.lines)))
    return (not problems), problems


def parse_args(argv):
    doc = None
    rulings = None
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg in ("--doc", "--rulings"):
            if index + 1 >= len(argv):
                raise SystemExit("error: %s requires a value" % arg)
            if arg == "--doc":
                doc = argv[index + 1]
            else:
                rulings = argv[index + 1]
            index += 2
        elif arg.startswith("--doc="):
            doc = arg.split("=", 1)[1]
            index += 1
        elif arg.startswith("--rulings="):
            rulings = arg.split("=", 1)[1]
            index += 1
        else:
            raise SystemExit("error: unknown argument %r" % arg)
    return doc, rulings


def main(argv):
    doc_arg, rulings_arg = parse_args(argv)
    base = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(base)
    doc_path = os.path.abspath(doc_arg) if doc_arg else os.path.join(root,
                                                                    *DEFAULT_DOC)
    rulings_path = (os.path.abspath(rulings_arg) if rulings_arg
                    else os.path.join(root, *DEFAULT_RULINGS))
    try:
        doc = Source(doc_path)
    except OSError as exc:
        print("DOC %s UNREADABLE %s" % (doc_path, exc.strerror or exc))
        print("SUMMARY: 11 checks, 11 failed")
        return 1
    print("DOC %s %d lines sha256 %s" % (doc.path, len(doc.lines), doc.sha256))
    rulings = None
    rulings_error = None
    try:
        rulings = Source(rulings_path)
    except OSError as exc:
        rulings_error = ("the rulings document %s could not be read: %s"
                         % (rulings_path, exc.strerror or exc))
    checks = [
        ("ascii", lambda: check_ascii(doc)),
        ("headings", lambda: check_headings(doc)),
        ("section11", lambda: check_section11(doc, rulings, rulings_error)),
        ("docstring", lambda: check_docstring(doc)),
        ("scalar_gamma", lambda: check_scalar_gamma(doc)),
        ("provenance", lambda: check_provenance(doc)),
        ("codes_nine", lambda: check_codes_nine(doc)),
        ("code_names", lambda: check_code_names(doc)),
        ("fragments", lambda: check_fragments(doc)),
        ("structure", lambda: check_structure(doc)),
        ("version_table", lambda: check_version_table(doc)),
    ]
    failed = 0
    for number, (name, runner) in enumerate(checks, start=1):
        try:
            ok, problems = runner()
        except Exception as exc:  # a checker must never abort the report
            ok = False
            problems = ["the check raised %s: %s" % (type(exc).__name__, exc)]
        if not ok:
            failed += 1
        print("CHECK %d %s %s" % (number, "PASS" if ok else "FAIL", name))
        if not ok:
            for problem in problems:
                print("    %s" % problem)
    print("SUMMARY: %d checks, %d failed" % (len(checks), failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
