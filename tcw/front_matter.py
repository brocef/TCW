"""YAML front matter at the top of a record's `description.md` (TCW-183
Design 2.2, 2.3, 2.5).

Under `record-layout: front-matter`, a term or capability keeps its fields at
the top of its `description.md`:

    ---
    tcw-version: 4.3.0
    name: Feature
    ---

    The body.

`parse` finds the YAML text and the body, and where each starts in the file,
without changing a character, so a writer can put the text back exactly and
a rewrite can edit a field by its place in the file. Parsing the YAML itself
is the caller's, with `yaml.safe_load` as for a state file.

`tcw.work.layout.split_front_matter`, which reads review and qa rounds, is a
separate, looser reader: it does not keep line endings or give positions.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from tcw.project_files import VERSION_KEY

BOM = "﻿"
DELIMITER = "---"


@dataclass(frozen=True)
class FrontMatter:
    """What `parse` found in one file's text. Positions are offsets into that
    text: `text[yaml_start:yaml_end] == yaml_text` and
    `text[body_start:] == body`."""

    bom: bool
    yaml_text: str
    yaml_start: int
    yaml_end: int
    body_start: int
    body: str

    def file_line(self, yaml_line: int) -> int:
        """The line of the file, counting the opening `---` as line 1, on
        which the YAML's own line `yaml_line` (counted from 1) stands."""
        return yaml_line + 1


def read_exact(path: Path) -> str:
    """The text of the file at `path` with its line endings as they are.
    `Path.read_text` can be told that only from Python 3.13."""
    return path.read_bytes().decode("utf-8")


def _line(text: str, start: int) -> tuple[str, int]:
    """The line starting at `start` without its line ending, and where the
    next line starts (`len(text)` at the end of the text)."""
    end = text.find("\n", start)
    if end < 0:
        line, after = text[start:], len(text)
    else:
        line, after = text[start:end], end + 1
    if line.endswith("\r"):
        line = line[:-1]
    return line, after


def opens(text: str) -> bool:
    """Whether `text` starts as front matter does: its first line, after an
    optional byte-order mark, is exactly `---`. When `parse` finds none in
    such a text, the closing line is what is missing."""
    return _line(text, 1 if text.startswith(BOM) else 0)[0] == DELIMITER


def parse(text: str) -> FrontMatter | None:
    """The front matter of `text`, or None when it has none: its first line,
    after an optional byte-order mark, is not exactly `---`, or no later line
    is. A trailing carriage return is allowed on both delimiter lines. One
    line ending after the closing line separates the front matter from the
    body, and is part of neither."""
    bom = text.startswith(BOM)
    start = 1 if bom else 0
    first, position = _line(text, start)
    if first != DELIMITER:
        return None
    yaml_start = position
    while position < len(text):
        line, after = _line(text, position)
        if line == DELIMITER:
            body_start = after
            if text.startswith("\r\n", body_start):
                body_start += 2
            elif text.startswith("\n", body_start):
                body_start += 1
            return FrontMatter(bom, text[yaml_start:position], yaml_start, position,
                               body_start, text[body_start:])
        position = after
    return None


def compose(yaml_text: str, body: str, *, bom: bool = False) -> str:
    """The text of a `description.md` holding `yaml_text` as its front matter
    and `body` below it (Design 2.3). `yaml_text` gains a final newline when
    it has none, so the closing `---` stands on its own line. A byte-order
    mark is written only when asked for, to keep one the file had."""
    if yaml_text and not yaml_text.endswith("\n"):
        yaml_text += "\n"
    text = f"{DELIMITER}\n{yaml_text}{DELIMITER}\n"
    if body:
        text += "\n" + body
    return (BOM if bom else "") + text


def is_record_text(text: str) -> bool:
    """Whether `text` is a front-matter record: it has front matter, and that
    front matter is a mapping holding `tcw-version` (Design 3.2, 3.4). Front
    matter that does not parse counts as not a record here. Only the keys are
    looked at and no value is built: this reads any `description.md`, records
    or not, and building a date such as 2024-02-30 raises a `ValueError`."""
    found = parse(text)
    if found is None:
        return False
    try:
        mapping = yaml.compose(found.yaml_text, Loader=yaml.SafeLoader)
    except yaml.YAMLError:
        return False
    return isinstance(mapping, yaml.MappingNode) and any(
        key.value == VERSION_KEY for key, _ in mapping.value)


def has_document_marker(yaml_text: str) -> bool:
    """Whether `yaml_text` holds a line that is exactly `---` or `...`, a YAML
    document marker, which as front matter would end it early (Design 5.3)."""
    return any(line.rstrip("\r") in (DELIMITER, "...")
               for line in yaml_text.split("\n"))


def on_file_lines(error, shift: int = 1):
    """`error`, a `yaml.YAMLError` raised by loading front matter's YAML
    alone, with each position it names moved `shift` lines down, so that its
    lines count from the file's first, the opening `---` (TCW-183 Design
    3.3). Returned for raising."""
    # The two names can hold one mark, which must move once.
    marks = {id(m): m for m in (getattr(error, "context_mark", None),
                                getattr(error, "problem_mark", None)) if m is not None}
    for mark in marks.values():
        mark.line += shift
    return error
