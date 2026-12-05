#!/usr/bin/env python3
"""Read-only structural checker for the TE review v9 request document.

Every check locates its subject by heading or pattern; no line number is
hardcoded. THREE files are opened read-only ("rb"): the checked request
document, the rulings document it cites, and the manifest of revision
digests. Output is one DOC line, one CHECK line per check, indented
diagnostics for any failure, and a SUMMARY line. The exit status is 0 only
when every check passes.

No check in this file carries a self-test, and there is no harness here to
run one. Non-vacuity was shown by hand instead: a check was run against a
mutated copy of its input under `temp/` and observed to fail, naming the
line it objects to, while the unmutated input passed. The mutated copies
are not kept in the tree.
"""

import hashlib
import os
import re
import sys

DEFAULT_DOC = ("docs", "handover", "te_review_v9_request.md")
DEFAULT_RULINGS = ("docs", "design", "te_rulings_v9.md")
DEFAULT_MANIFEST = ("docs", "handover", "te_review_v9_request.manifest")

EXPECTED_SECTION_NUMBERS = list(range(0, 14))
REQUIRED_SUBSECTIONS = ("4.1", "4.2", "7.1")
DOCSTRING_PHRASE = "eighth of a guide wavelength"

NINE_CODE_MEMBERS = ("GAMMA_HAS_NO_UNCERTAINTY",
                     "GAMMA_HAS_NO_LABEL_OR_CLASS")
RULING_TABLE_HEADER = ("ruling", "what it required", "where it landed")
VERSION_TABLE_HEADER = ("revision", "lines", "what it did")
MANIFEST_HEADER = ("revision", "commit", "lines", "sha256")
MANIFEST_DIGEST = re.compile(r"[0-9a-f]{64}")
MANIFEST_COMMIT = re.compile(r"[0-9a-f]{7,40}")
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

COV_PRODUCT_FIELD = "cov_product_G"
COV_PRODUCT_SHAPE = "2 n_freq"
COV_PRODUCT_OLD_SHAPE = "float64[2, 2]"

FREQ_BIN_FIELD = "freq_bin_correlation"
FREQ_BIN_VALUES = ("INDEPENDENT_BINS", "CORRELATED_BINS")

INDEPENDENCE_FIELD = "independence_basis"
INDEPENDENCE_VALUES = ("NOT_ESTABLISHED",
                       "RECORD_IDS_DISJOINT_ONLY",
                       "SHARED_CHANNELS_DECLARED_DISJOINT",
                       "CROSS_COVARIANCE_DECLARED")
SHARED_CHANNELS = ("CALIBRATION",
                   "CLOCK_OR_REFERENCE",
                   "MODEL_CLASS",
                   "GENERATOR",
                   "UPSTREAM_RECORD")

CROSS_COV_FIELD = "cross_covariance"
CROSS_COV_SYMMETRY_TERMS = ("symmetric", "positive semi-definite",
                            "positive semidefinite", "PSD")
CROSS_COV_NEGATION_CUES = ("not ", "n't", "never", "neither", "nor",
                           "no requirement", "is not")
CROSS_COV_JOINT_EXEMPTION = "joint block"
CROSS_COV_SUM = "Sigma_1 + Sigma_2 + C + C^T"
CROSS_COV_JOINT = ("the joint block matrix `[[Sigma_1, C], "
                   "[C^T, Sigma_2]]` is positive semi-definite")

FIRST_ORDER_LABEL = "FIRST_ORDER"
FIRST_ORDER_ADEQUACY = "Adequacy is then ASSESSED and never asserted"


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


def subsection_bounds(lines, number):
    """Return (start, end) of the `### <number>` block, or None.

    The block runs from its heading to the next `##` or `###` heading.
    """
    pattern = re.compile(r"^###\s+%s\b" % re.escape(number))
    start = find_heading(lines, pattern)
    if start is None:
        return None
    for index in range(start + 1, len(lines)):
        if re.match(r"^#{2,3}\s", lines[index]):
            return start, index
    return start, len(lines)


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


def manifest_rows(lines):
    """Return (header line number, [(line number, cells), ...]) or (None, []).

    The table is located by its header cells alone, never by line number.
    """
    for block in table_blocks(lines, 0, len(lines)):
        header = [cell.lower() for cell in table_cells(lines[block[0]])]
        if header != list(MANIFEST_HEADER):
            continue
        data = block[1:]
        if data and is_delimiter_row(lines[data[0]]):
            data = data[1:]
        return block[0] + 1, [(index + 1, table_cells(lines[index]))
                              for index in data]
    return None, []


def check_version_table(doc):
    """Check the revision table that identifies each revision of the file.

    Each row carries three cells: consecutive numbering, a bare integer line
    count, and prose saying what that revision did. No digest is required,
    no digest is compared, and the commit behind a row is not inspected here
    at all; the manifest check owns those columns. The line count is what
    this check can verify, because filling in a row changes cell text on an
    existing line and adds no line, so the newest row's stated count must
    equal the document's actual count and stops matching the moment the
    document is edited without a new row.
    """
    problems = []
    header_line, rows = version_table_rows(doc.lines)
    if header_line is None:
        return False, ["no table whose header cells are 'revision', "
                       "'lines', 'what it did' was found"]
    if len(rows) < 2:
        problems.append("line %d: the version table carries %d data row(s), "
                        "expected at least 2" % (header_line, len(rows)))
    stated_lines = []
    for position, (line_no, cells) in enumerate(rows, start=1):
        if len(cells) != 3:
            problems.append("line %d: the version table row carries %d "
                            "cell(s), expected 3: %r"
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
        if PLAIN_INTEGER.fullmatch(cells[1]):
            stated_lines.append((line_no, int(cells[1])))
        else:
            problems.append("line %d: the line count cell is %r, which is "
                            "not a bare integer (backticks, words or units "
                            "are a failure)" % (line_no, cells[1]))
            stated_lines.append((line_no, None))
        if not cells[2].strip():
            problems.append("line %d: the 'what it did' cell is empty, and "
                            "every row must say what that revision did"
                            % line_no)
    if stated_lines:
        line_no, stated = stated_lines[-1]
        if stated is not None and stated != len(doc.lines):
            problems.append("line %d: the newest row states %d lines and the "
                            "document now carries %d lines, so the document "
                            "changed length after that row was written and a "
                            "new row is required"
                            % (line_no, stated, len(doc.lines)))
    return (not problems), problems


def check_manifest(doc, manifest, manifest_error):
    """Check the manifest of recorded revisions against the document.

    Older rows cannot be verified by this script at all: each one records the
    digest of the file as it stood at that row's commit, recovering those
    bytes needs the commit history, and there is no git here and no other way
    to read a past commit's contents. Older digests are therefore checked for
    shape only. The newest row is the one verifiable row, and only because it
    describes the file on disk: its digest must equal the sha256 of the bytes
    just read, its line count must equal the number of lines just counted,
    and it must agree with the newest row of the version table.
    """
    problems = []
    if manifest is None:
        problems.append(manifest_error
                        or "the manifest document is unavailable")
        return False, problems
    header_line, rows = manifest_rows(manifest.lines)
    if header_line is None:
        return False, ["no table in %s whose header cells are 'revision', "
                       "'commit', 'lines', 'sha256' was found"
                       % manifest.path]
    if len(rows) < 4:
        problems.append("line %d: the manifest carries %d data row(s), "
                        "expected at least 4" % (header_line, len(rows)))
    stated_lines = []
    for position, (line_no, cells) in enumerate(rows, start=1):
        newest = position == len(rows)
        if len(cells) != 4:
            problems.append("line %d: the manifest row carries %d cell(s), "
                            "expected 4: %r"
                            % (line_no, len(cells), cells))
            stated_lines.append((line_no, None))
            continue
        if not PLAIN_INTEGER.fullmatch(cells[0]):
            problems.append("line %d: the revision cell is %r, which is not "
                            "a plain integer" % (line_no, cells[0]))
        elif int(cells[0]) != position:
            problems.append("line %d: the revision cell reads %r where row "
                            "%d of the manifest sits, so the rows are not "
                            "numbered 1, 2, 3, ... consecutively"
                            % (line_no, cells[0], position))
        if not MANIFEST_COMMIT.fullmatch(cells[1]):
            problems.append("line %d: the commit cell is %r, which is not a "
                            "7 to 40 character lowercase hexadecimal "
                            "abbreviation" % (line_no, cells[1]))
        if PLAIN_INTEGER.fullmatch(cells[2]):
            stated_lines.append((line_no, int(cells[2])))
        else:
            problems.append("line %d: the line count cell is %r, which is "
                            "not a bare integer" % (line_no, cells[2]))
            stated_lines.append((line_no, None))
        if MANIFEST_DIGEST.fullmatch(cells[3]):
            if newest and cells[3] != doc.sha256:
                problems.append("line %d: the newest manifest row records "
                                "sha256 %s and the document on disk hashes "
                                "to %s" % (line_no, cells[3], doc.sha256))
        elif newest:
            problems.append("line %d: the newest manifest row carries %r "
                            "in the sha256 cell, and that row must carry "
                            "the full 64 character lowercase hex digest of "
                            "the file on disk" % (line_no, cells[3]))
        elif not any(phrase in cells[3].lower()
                     for phrase in VERSION_NO_DIGEST_PHRASES):
            problems.append("line %d: the sha256 cell is %r, which carries "
                            "neither a full 64 character lowercase hex "
                            "digest nor a stated absence of one such as "
                            "'not recomputed'" % (line_no, cells[3]))
    if stated_lines:
        line_no, stated = stated_lines[-1]
        if stated is not None and stated != len(doc.lines):
            problems.append("line %d: the newest manifest row states %d "
                            "lines and the document on disk carries %d "
                            "lines" % (line_no, stated, len(doc.lines)))
    table_rows = version_table_rows(doc.lines)[1]
    if rows and table_rows:
        manifest_line, manifest_cells = rows[-1]
        version_line, version_cells = table_rows[-1]
        if len(manifest_cells) == 4 and len(version_cells) == 3:
            if manifest_cells[0] != version_cells[0]:
                problems.append("line %d: the newest manifest row numbers "
                                "the revision %r and the newest version "
                                "table row (line %d) numbers it %r"
                                % (manifest_line, manifest_cells[0],
                                   version_line, version_cells[0]))
            if manifest_cells[2] != version_cells[1]:
                problems.append("line %d: the newest manifest row states %r "
                                "lines and the newest version table row "
                                "(line %d) states %r"
                                % (manifest_line, manifest_cells[2],
                                   version_line, version_cells[1]))
    return (not problems), problems


def check_cov_product_shape(doc):
    problems = []
    bounds = subsection_bounds(doc.lines, "4.1")
    if bounds is None:
        problems.append("the document carries no `### 4.1` heading")
        return (False, problems)
    start, end = bounds
    rows = 0
    for index in range(start, end):
        line = doc.lines[index]
        if not is_table_line(line):
            continue
        cells = table_cells(line)
        if len(cells) < 2 or COV_PRODUCT_FIELD not in cells[0]:
            continue
        rows += 1
        if COV_PRODUCT_SHAPE not in cells[1]:
            problems.append("line %d: the row declaring `%s` gives the type "
                            "cell %r, which does not state the `%s` square "
                            "shape the field is corrected to"
                            % (index + 1, COV_PRODUCT_FIELD, cells[1],
                               COV_PRODUCT_SHAPE))
        if COV_PRODUCT_OLD_SHAPE in cells[1]:
            problems.append("line %d: the row declaring `%s` still gives the "
                            "revision 3 shape `%s`, which covers one "
                            "frequency only"
                            % (index + 1, COV_PRODUCT_FIELD,
                               COV_PRODUCT_OLD_SHAPE))
    if not rows:
        problems.append("the `### 4.1` region carries no table row whose "
                        "first cell names `%s`" % COV_PRODUCT_FIELD)
    return (not problems), problems


def check_freq_bin_values(doc):
    problems = []
    if FREQ_BIN_FIELD not in doc.text:
        problems.append("the document carries no field `%s`"
                        % FREQ_BIN_FIELD)
    for value in FREQ_BIN_VALUES:
        if value not in doc.text:
            problems.append("the field `%s` does not carry the permitted "
                            "value `%s`" % (FREQ_BIN_FIELD, value))
    return (not problems), problems


def check_independence_values(doc):
    problems = []
    if INDEPENDENCE_FIELD not in doc.text:
        problems.append("the document carries no field `%s`"
                        % INDEPENDENCE_FIELD)
    for value in INDEPENDENCE_VALUES:
        if value not in doc.text:
            problems.append("the field `%s` does not carry the value `%s`"
                            % (INDEPENDENCE_FIELD, value))
    for channel in SHARED_CHANNELS:
        if channel not in doc.text:
            problems.append("the document does not name the shared channel "
                            "`%s`, one of the five that "
                            "`SHARED_CHANNELS_DECLARED_DISJOINT` requires"
                            % channel)
    return (not problems), problems


def check_cross_covariance_shape(doc):
    problems = []
    for index, line in enumerate(doc.lines):
        if CROSS_COV_FIELD not in line.lower():
            continue
        for segment in segments(line):
            lowered = segment.lower()
            if not any(term.lower() in lowered
                       for term in CROSS_COV_SYMMETRY_TERMS):
                continue
            if CROSS_COV_JOINT_EXEMPTION in lowered:
                continue
            if any(cue in lowered for cue in CROSS_COV_NEGATION_CUES):
                continue
            problems.append("line %d: a clause on `%s` states a symmetry or "
                            "PSD property without refusing it and without "
                            "attributing it to the joint block: %s"
                            % (index + 1, CROSS_COV_FIELD,
                               " ".join(segment.split())[:150]))
    flat = " ".join(doc.text.split())
    if CROSS_COV_SUM not in flat:
        problems.append("the document does not state the combined covariance "
                        "of the sum, %r" % CROSS_COV_SUM)
    if CROSS_COV_JOINT not in flat:
        problems.append("the document does not state the joint block matrix "
                        "condition, %r" % CROSS_COV_JOINT)
    return (not problems), problems


def check_first_order_label(doc):
    problems = []
    bounds = subsection_bounds(doc.lines, "7.1")
    if bounds is None:
        problems.append("the document carries no `### 7.1` heading")
        return (False, problems)
    start, end = bounds
    region = " ".join(" ".join(doc.lines[start:end]).split())
    if FIRST_ORDER_LABEL not in region:
        problems.append("the `### 7.1` region does not label the propagated "
                        "covariance `%s`" % FIRST_ORDER_LABEL)
    if FIRST_ORDER_ADEQUACY not in region:
        problems.append("the `### 7.1` region does not state that adequacy "
                        "is assessed and never asserted: %r is absent"
                        % FIRST_ORDER_ADEQUACY)
    return (not problems), problems


def check_fixture_disjoint(doc):
    """The 4.2 fixtures: a disjoint-basis fixture issues no combination."""
    problems = []
    bounds = subsection_bounds(doc.lines, "4.2")
    if bounds is None:
        problems.append("the document carries no `### 4.2` heading")
        return (False, problems)
    start, end = bounds
    basis = "RECORD_IDS_DISJOINT_ONLY"
    other_basis = "SHARED_CHANNELS_DECLARED_DISJOINT"
    negation = re.compile(r"\b(?:no|not|never|none|forbid|refus)")
    basis_lines = 0
    other_basis_lines = 0
    for index in range(start + 1, end):
        line = doc.lines[index]
        if basis in line:
            basis_lines += 1
        if other_basis in line:
            other_basis_lines += 1
        if basis not in line or "combined" not in line:
            continue
        for clause in segments(line):
            if basis not in clause or "combined" not in clause:
                continue
            if negation.search(clause):
                continue
            problems.append("line %d: the clause declaring `%s` issues or "
                            "permits a combined figure: %s"
                            % (index + 1, basis,
                               " ".join(clause.split())[:150]))
    region = " ".join(" ".join(doc.lines[start:end]).split())
    if "no combined figure" not in region:
        problems.append("the `### 4.2` region never states that fixture 1 "
                        "issues `no combined figure`")
    if not basis_lines:
        problems.append("no line of `### 4.2` declares `%s`" % basis)
    if not other_basis_lines:
        problems.append("no line of `### 4.2` declares `%s`" % other_basis)
    return (not problems), problems


def check_audit_limitations(doc):
    """The four C11 audit limitations are each stated on one line."""
    problems = []
    limitations = (
        ("the guard 3 numeric window",
         ("guard 3", "significant figures", "tripwire")),
        ("the guard 5 evasion limit", ("guard 5", "evad")),
        ("the component stage that cannot fire",
         ("cannot fire", "five admission stages and not six")),
        ("the assertion sites",
         ("three assertion sites", "fixture precondition")),
    )
    for label, tokens in limitations:
        found = None
        best = []
        for index, line in enumerate(doc.lines):
            present = [token for token in tokens if token in line]
            if len(present) > len(best):
                best = present
            if len(present) == len(tokens) and found is None:
                found = index + 1
        if found is None:
            problems.append("no single line states %s; the most any one "
                            "line carries of %s is %s"
                            % (label, list(tokens),
                               best if best else "none of them"))
    if "four limitations" not in doc.text:
        problems.append("the document does not count its C11 audit "
                        "limitations as `four limitations`")
    return (not problems), problems


def check_gate_cells(doc):
    """No census gate-acceptance cell reads as a qualified pass."""
    problems = []
    bounds = section_bounds(doc.lines, 13)
    if bounds is None:
        problems.append("the document carries no `## 13.` heading")
        return (False, problems)
    start, end = bounds
    header = None
    header_index = None
    for index in range(start, end):
        line = doc.lines[index]
        if not is_table_line(line):
            continue
        cells = table_cells(line)
        if "cap" in cells and "gate acceptance" in cells:
            header = cells
            header_index = index
            break
    if header is None:
        problems.append("the `## 13.` region carries no census table whose "
                        "header names `cap` and `gate acceptance`")
        return (False, problems)
    column = header.index("gate acceptance")
    if column < 1:
        problems.append("the census header places `gate acceptance` at "
                        "column %d, which is not a data column" % column)
        return (False, problems)
    rows = 0
    for index in range(header_index + 1, end):
        line = doc.lines[index]
        if not is_table_line(line):
            if rows:
                break
            continue
        cells = table_cells(line)
        if is_delimiter_row(line) or len(cells) != len(header):
            continue
        rows += 1
        cell = cells[column]
        for phrase in ("CONDITIONAL TRUTH", "AUDITED"):
            if phrase in cell:
                problems.append("line %d: the gate-acceptance cell of `%s` "
                                "carries `%s`, so a qualified pass can be "
                                "read out of it: %s"
                                % (index + 1, cells[0], phrase, cell))
    if rows < 12:
        problems.append("the census table carries %d capability rows, "
                        "fewer than the 12 the table is meant to carry"
                        % rows)
    return (not problems), problems


def check_questions_four(doc):
    """Sections 10 and 13 agree that four C11 questions are carried."""
    problems = []
    regions = (
        (10, ("four carried and one closed",)),
        (13, ("four open questions still carried", "having been closed")),
    )
    for number, phrases in regions:
        bounds = section_bounds(doc.lines, number)
        if bounds is None:
            problems.append("the document carries no `## %d.` heading"
                            % number)
            continue
        start, end = bounds
        region = " ".join(" ".join(doc.lines[start:end]).split())
        for phrase in phrases:
            if phrase in region:
                continue
            problems.append("the `## %d.` region, lines %d to %d, does not "
                            "state %r" % (number, start + 1, end, phrase))
    return (not problems), problems


def parse_args(argv):
    doc = None
    rulings = None
    manifest = None
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg in ("--doc", "--rulings", "--manifest"):
            if index + 1 >= len(argv):
                raise SystemExit("error: %s requires a value" % arg)
            if arg == "--doc":
                doc = argv[index + 1]
            elif arg == "--rulings":
                rulings = argv[index + 1]
            else:
                manifest = argv[index + 1]
            index += 2
        elif arg.startswith("--doc="):
            doc = arg.split("=", 1)[1]
            index += 1
        elif arg.startswith("--rulings="):
            rulings = arg.split("=", 1)[1]
            index += 1
        elif arg.startswith("--manifest="):
            manifest = arg.split("=", 1)[1]
            index += 1
        else:
            raise SystemExit("error: unknown argument %r" % arg)
    return doc, rulings, manifest


def main(argv):
    doc_arg, rulings_arg, manifest_arg = parse_args(argv)
    base = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(base)
    doc_path = os.path.abspath(doc_arg) if doc_arg else os.path.join(root,
                                                                    *DEFAULT_DOC)
    rulings_path = (os.path.abspath(rulings_arg) if rulings_arg
                    else os.path.join(root, *DEFAULT_RULINGS))
    manifest_path = (os.path.abspath(manifest_arg) if manifest_arg
                     else os.path.join(root, *DEFAULT_MANIFEST))
    # Built before the files are read, so the abort below can count them.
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
        ("manifest", lambda: check_manifest(doc, manifest, manifest_error)),
        ("cov_product_shape", lambda: check_cov_product_shape(doc)),
        ("freq_bin_values", lambda: check_freq_bin_values(doc)),
        ("independence_values", lambda: check_independence_values(doc)),
        ("cross_covariance_shape",
         lambda: check_cross_covariance_shape(doc)),
        ("first_order_label", lambda: check_first_order_label(doc)),
        ("fixture_disjoint", lambda: check_fixture_disjoint(doc)),
        ("audit_limitations", lambda: check_audit_limitations(doc)),
        ("gate_cells", lambda: check_gate_cells(doc)),
        ("questions_four", lambda: check_questions_four(doc)),
    ]
    try:
        doc = Source(doc_path)
    except OSError as exc:
        print("DOC %s UNREADABLE %s" % (doc_path, exc.strerror or exc))
        print("SUMMARY: %d checks, %d failed" % (len(checks), len(checks)))
        return 1
    print("DOC %s %d lines sha256 %s" % (doc.path, len(doc.lines), doc.sha256))
    rulings = None
    rulings_error = None
    try:
        rulings = Source(rulings_path)
    except OSError as exc:
        rulings_error = ("the rulings document %s could not be read: %s"
                         % (rulings_path, exc.strerror or exc))
    manifest = None
    manifest_error = None
    try:
        manifest = Source(manifest_path)
    except OSError as exc:
        manifest_error = ("the manifest document %s could not be read: %s"
                          % (manifest_path, exc.strerror or exc))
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
