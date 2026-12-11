"""No Markdown table is split by a paragraph in its middle (TCW-201).

A Markdown table ends at the first line that is not a table row. A paragraph
put between two of its rows therefore ends the table there, and the rows after
it show as stray text with `|` characters in it rather than as part of the
table. Two tables in `skills/configure/references/work.md` were broken this
way and repaired by hand (the D4 problem of TCW-197's spec); the user decided
on 2026-12-11 that a test should stop a third.

The rule, outside fenced code blocks: every run of table rows must open with
a header row and a separator row. A line is reported when it is a table row
(it starts, after any spaces, with `|`), the line before it is not a table row
(it is blank, a paragraph, or there is none), and the line after it is not a
separator row. So a paragraph placed inside a table is caught whether or not
blank lines surround it. (TCW-201's review widened this from the spec's first
rule, which skipped a row after a blank line and so missed the commonest case.)

Every Markdown file outside `docs/work/` is read. `docs/work/` is not, because
its documents are records of past work: they are not edited to satisfy a later
rule, and two old plans there hold rows this rule reports.
"""

from __future__ import annotations

import re
from pathlib import Path

from tests.test_documentation_layout import markdown_files

REPO = Path(__file__).resolve().parent.parent

FENCES = ("```", "~~~")
SEPARATOR = re.compile(r"^[\s|:-]*-[\s|:-]*$")


def _is_row(line: str) -> bool:
    return line.lstrip().startswith("|")


def _is_separator(line: str) -> bool:
    return bool(line.strip()) and SEPARATOR.match(line) is not None


def split_rows(text: str) -> list[int]:
    """The line numbers, counting from 1, of every table row cut off from the
    table above it by a paragraph line."""
    lines = text.splitlines()
    reported = []
    fence = None
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if fence is None:
            opening = next((f for f in FENCES if stripped.startswith(f)), None)
            if opening:
                fence = opening
                continue
        else:
            if stripped.startswith(fence):
                fence = None
            continue
        if not _is_row(line):
            continue
        if i > 0 and _is_row(lines[i - 1]):
            continue
        after = lines[i + 1] if i + 1 < len(lines) else ""
        if _is_separator(after):
            continue
        reported.append(i + 1)
    return reported


def test_no_table_is_split():
    problems = []
    for rel in markdown_files():
        if rel.startswith("docs/work/"):
            continue
        for line in split_rows((REPO / rel).read_text(encoding="utf-8")):
            problems.append(f"{rel}:{line}")
    assert not problems, (
        "a paragraph splits a table; the rows after it are not part of the "
        "table. Move the paragraph after the table, or start the rows again "
        "with a blank line, a header row and a separator row:\n  "
        + "\n  ".join(problems))


def test_a_row_after_a_paragraph_inside_a_table_is_reported():
    text = "| a | b |\n| - | - |\n| 1 | 2 |\nA paragraph.\n| 3 | 4 |\n"
    assert split_rows(text) == [5]


def test_a_table_that_starts_right_after_a_paragraph_is_not_reported():
    text = "A paragraph.\n| a | b |\n| --- | :-: |\n| 1 | 2 |\n"
    assert split_rows(text) == []


def test_rows_inside_a_backtick_fence_are_not_reported():
    text = "```md\n| a | b |\nA paragraph.\n| 1 | 2 |\n```\n"
    assert split_rows(text) == []


def test_rows_inside_a_tilde_fence_are_not_reported():
    text = "~~~\n| a | b |\nA paragraph.\n| 1 | 2 |\n~~~\n"
    assert split_rows(text) == []


def test_a_row_after_a_row_is_not_reported():
    text = "| a | b |\n| - | - |\n| 1 | 2 |\n| 3 | 4 |\n"
    assert split_rows(text) == []


def test_a_row_after_a_paragraph_with_blank_lines_around_it_is_reported():
    text = "| a | b |\n| --- | --- |\n| 1 | 2 |\n\nA paragraph.\n\n| 3 | 4 |\n"
    assert split_rows(text) == [7]


def test_a_table_after_a_blank_line_is_not_reported():
    text = "A paragraph.\n\n| a | b |\n| --- | --- |\n| 1 | 2 |\n"
    assert split_rows(text) == []


def test_a_table_on_the_first_line_is_not_reported():
    assert split_rows("| a | b |\n| - | - |\n| 1 | 2 |\n") == []
