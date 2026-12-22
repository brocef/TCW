"""Every guide's Contents list matches its headings (TCW-276).

A guide in `docs/guide/` starts with a `## Contents` list naming each later
heading, nested as the headings are, each linking to its section. Nothing else
keeps the two in step: a renamed heading leaves the list naming a section that
is gone, and a new one is missing from it.
"""

import re
from pathlib import Path

import pytest

GUIDES = sorted((Path(__file__).resolve().parent.parent / "docs/guide").rglob("*.md"))
HEADING = re.compile(r"^(#{2,6}) (.+?)\s*$")
ENTRY = re.compile(r"^( *)- \[(.+)\]\(#([^)]+)\)$")
FENCE = re.compile(r"^\s*(```|~~~)")


def anchor(title: str) -> str:
    """The anchor GitHub gives a heading, before any `-1` for a repeat."""
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


def headings(text: str) -> list[tuple[int, str]]:
    """(level, title) of each heading below the page title, outside code."""
    found, fenced = [], False
    for line in text.splitlines():
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced and (m := HEADING.match(line)):
            found.append((len(m[1]), m[2]))
    return found


def problems(text: str) -> list[str]:
    """How the Contents list differs from the headings after it."""
    all_headings = headings(text)
    if not all_headings or all_headings[0] != (2, "Contents"):
        return ["the first section is not `## Contents`"]
    expected, seen = [], {}
    for level, title in all_headings[1:]:
        slug = anchor(title)
        repeat = seen[slug] = seen.get(slug, -1) + 1
        expected.append(f"{'    ' * (level - 2)}- [{title}]"
                        f"(#{slug}{f'-{repeat}' if repeat else ''})")
    body = text.split("\n## Contents\n", 1)[1].split("\n## ", 1)[0]
    listed = [line for line in body.splitlines() if line.strip()]
    bad = [f"not a contents entry: {line}" for line in listed if not ENTRY.match(line)]
    bad += [f"no such heading here: {line}" for line in listed if line not in expected]
    bad += [f"missing from Contents: {line}" for line in expected if line not in listed]
    if not bad and listed != expected:
        bad.append("Contents is in another order than the headings")
    return bad


def test_there_are_guides_to_check():
    assert GUIDES


@pytest.mark.parametrize("guide", GUIDES, ids=lambda p: p.name)
def test_the_contents_list_matches_the_headings(guide):
    assert problems(guide.read_text(encoding="utf-8")) == []


SAMPLE = """# Guide

Intro.

## Contents

- [`one`: a key](#one-a-key)
    - [Two](#two)
        - [Three](#three)
- [Four](#four)

## `one`: a key

### Two

```sh
## not a heading
```

#### Three

## Four
"""


def test_a_matching_list_has_no_problems():
    assert problems(SAMPLE) == []


@pytest.mark.parametrize("old, new, said", [
    ("    - [Two](#two)\n", "", "missing from Contents"),
    ("### Two\n", "### Renamed\n", "no such heading here"),
    ("#### Three\n", "### Three\n", "no such heading here"),
    ("(#four)", "(#five)", "no such heading here"),
    ("## Contents", "## Overview", "the first section is not"),
])
def test_a_difference_is_reported(old, new, said):
    assert SAMPLE.count(old) == 1
    assert any(said in p for p in problems(SAMPLE.replace(old, new)))


def test_another_order_is_reported():
    first, second = "- [`one`: a key](#one-a-key)", "- [Four](#four)"
    swapped = SAMPLE.replace(first, "@").replace(second, first).replace("@", second)
    assert problems(swapped) == ["Contents is in another order than the headings"]
