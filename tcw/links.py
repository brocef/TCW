"""Where a Markdown text makes a link of a `tcw://` address (TCW-260).

One description of the forms, read by `tcw validate`, by a rename or a move,
and by `tcw migrate`, so that none of them misses a link another one finds.
Which links lie in code is the caller's to say (`tcw.validate.code_spans`)."""

from __future__ import annotations

import re
from typing import Iterator, NamedTuple


class Link(NamedTuple):
    """One link: its address as written, at `start` to `end` of the text; the
    whole link runs from `begin` to `after`. `definition`: the address stands
    in a `[ref]: …` line, and what is displayed is a link elsewhere."""

    start: int
    end: int
    address: str
    begin: int
    after: int
    definition: bool


# Every part below can match a text in one way only, so a text that almost
# fits is not tried in many ways.
_BREAK = r"\r?\n[ \t]*(?:>[ \t]*)*"                    # in a quote, the `>` of the next line too
_GAP = rf"[ \t]*(?:{_BREAK})?"                        # between two parts, or none
_SPACE = rf"(?:[ \t]+(?:{_BREAK})?|{_BREAK})"         # the same, and at least one


def _quoted(opening: str, closing: str) -> str:
    """A title: any text without its sign, unless escaped, and without an
    empty line."""
    signs = re.escape("".join(sorted({opening, closing})))
    return (rf"{re.escape(opening)}(?:[^{signs}\\\n]|\\[^\n]|\\(?=\n)|\n(?![ \t]*\r?\n))*"
            rf"{re.escape(closing)}")


_TITLE = f"(?:{_quoted(chr(34), chr(34))}|{_quoted(chr(39), chr(39))}|{_quoted('(', ')')})"
# The scheme in any case, as `parse_address` reads it (TCW-155).
_ANGLED = r"<(tcw://[^<>\n]*)>"
# It stops at the `](` of a next link: many links that are never closed would
# otherwise each be read to the end of the text.
_PLAIN = r"(tcw://(?:[^)\s\]]|\](?!\())+)"

_LINK_RE = re.compile(
    # `](tcw://…)`, with a title or without.
    rf"\]\({_GAP}(?:{_ANGLED}|{_PLAIN})(?:{_SPACE}{_TITLE})?{_GAP}\)"
    # `[ref]: tcw://…`, also in a quote or a list. `[^1]:` is a footnote.
    r"|^(?:[ \t]*(?:>|(?:[-*+]|\d{1,9}[.)])(?=[ \t])))*[ \t]*"
    rf"\[(?!\^)(?:[^\[\]\\\n]|\\[^\n])+\]:{_GAP}(?:{_ANGLED}|(tcw://\S+))"
    rf"(?:{_SPACE}{_TITLE})?[ \t]*\r?$"
    # `<tcw://…>` by itself.
    r"|(?<!\\)<(tcw://[^<>\s]+)>",
    re.IGNORECASE | re.MULTILINE)


def find_links(text: str) -> Iterator[Link]:
    """Each link of `text` in the order of the file, those in code too."""
    for found in _LINK_RE.finditer(text):
        group = found.lastindex
        start, end = found.span(group)
        yield Link(start, end, found.group(group), found.start(), found.end(),
                   group in (3, 4))
