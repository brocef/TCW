"""The command samples marked as run in an example follow one convention.

Some command samples in `README.md` and `docs/guide/` were run in the example
projects under `examples/`, and show exactly what `tcw` printed. Each is marked
by an HTML comment, `<!-- tcw-example: <folder> -->`, just before its
fence, with only blank lines between them (prettier puts one there;
TCW-222), naming the project folder under `examples/` it ran in;
`examples/README.md`, "Samples in the guides", explains the convention.

This module checks the shape of every marked sample: the folder it names is a
project, the block is a `console` block, it holds at least one command that
runs `tcw`, and it holds no absolute folder of the machine it was captured on
(those are written `<clone>`). It runs no `tcw` command: re-running the
samples and comparing their output is a separate check.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"
DOCS = [REPO / "README.md", *sorted((REPO / "docs" / "guide").glob("*.md"))]

MARKER = re.compile(r"^(\s*)<!-- tcw-example: (\S+) -->$")
FORBIDDEN = ("/Users/", "/home/", "/private/", "/tmp/", "/var/", "C:\\")
# A command line runs tcw when it starts with `tcw ` or pipes into it, as
# `printf '...' | tcw work new ...` does to give text on standard input.
RUNS_TCW = re.compile(r"^\$ (?:tcw |.*\| tcw )")


def sample_problems(text: str, examples: Path) -> list[str]:
    """Every way a marked sample in `text` breaks the convention, by line."""
    lines = text.splitlines()
    problems: list[str] = []
    for number, line in enumerate(lines, start=1):
        match = MARKER.match(line)
        if match is None:
            if "tcw-example" in line:
                problems.append(f"line {number}: a tcw-example marker not written "
                                f"exactly as '<!-- tcw-example: <folder> -->'")
            continue
        indent, folder = match.groups()
        where = f"line {number}"
        if not (examples / folder / ".tcw" / "tcw-config.yaml").is_file():
            problems.append(f"{where}: examples/{folder} is not a project folder")
        # The fence is the next line that is not blank.
        at = number
        while at < len(lines) and not lines[at].strip():
            at += 1
        following = lines[at] if at < len(lines) else ""
        if following != f"{indent}```console":
            problems.append(f"{where}: the next line is not '{indent}```console'")
            continue
        block: list[str] = []
        for body in lines[at + 1:]:
            if body.strip() == "```":
                break
            block.append(body[len(indent):] if body.startswith(indent) else body)
        if not any(RUNS_TCW.match(body) for body in block):
            problems.append(f"{where}: the block holds no '$ ' line that runs tcw")
        for body in block:
            leaked = [f for f in FORBIDDEN if f in body]
            if leaked:
                problems.append(
                    f"{where}: the block holds {leaked[0]!r}; write the folder "
                    f"holding examples/ as <clone>")
                break
    return problems


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(REPO)))
def test_every_marked_sample_follows_the_convention(doc):
    problems = sample_problems(doc.read_text(encoding="utf-8"), EXAMPLES)
    assert not problems, f"{doc.relative_to(REPO)}:\n  " + "\n  ".join(problems)


GOOD = (
    "Some text.\n"
    "\n"
    "<!-- tcw-example: unary/bookshelf -->\n"
    "```console\n"
    "$ tcw work list\n"
    "bookshelf.work/2026-12-10-search-by-author\n"
    "```\n"
)


def test_a_well_formed_sample_has_no_problems():
    assert sample_problems(GOOD, EXAMPLES) == []


def test_a_blank_line_between_marker_and_fence_is_allowed():
    """Prettier lays a comment and the fence after it out with one blank line
    between them (TCW-222)."""
    text = GOOD.replace("-->\n```", "-->\n\n```")
    assert text != GOOD
    assert sample_problems(text, EXAMPLES) == []


def test_an_indented_sample_inside_a_list_item_has_no_problems():
    text = "- a point:\n\n" + "".join(
        f"    {line}\n" if line else "\n" for line in GOOD.splitlines()[2:])
    assert sample_problems(text, EXAMPLES) == []


def test_a_command_piping_text_into_tcw_counts_as_running_it():
    text = GOOD.replace("$ tcw work list",
                        "$ printf 'Text.\\n' | tcw work new \"A title\"")
    assert sample_problems(text, EXAMPLES) == []


def test_a_marker_naming_a_missing_folder_is_reported():
    problems = sample_problems(GOOD.replace("unary/bookshelf", "no/such"), EXAMPLES)
    assert problems == ["line 3: examples/no/such is not a project folder"]


def test_a_marker_before_a_fence_that_is_not_console_is_reported():
    problems = sample_problems(GOOD.replace("```console", "```text"), EXAMPLES)
    assert problems == ["line 3: the next line is not '```console'"]


def test_a_misspelled_marker_is_reported():
    text = GOOD.replace("bookshelf -->", "bookshelf --> ")
    problems = sample_problems(text, EXAMPLES)
    assert problems and "not written exactly" in problems[0]


def test_a_block_with_no_tcw_command_is_reported():
    problems = sample_problems(GOOD.replace("$ tcw work list\n", ""), EXAMPLES)
    assert problems == ["line 3: the block holds no '$ ' line that runs tcw"]


def test_a_block_holding_a_folder_of_this_machine_is_reported():
    problems = sample_problems(
        GOOD.replace("bookshelf.work/", "/Users/someone/x/bookshelf.work/"), EXAMPLES)
    assert problems == [
        "line 3: the block holds '/Users/'; write the folder holding "
        "examples/ as <clone>"]


def test_examples_readme_explains_the_samples():
    text = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    assert "## Samples in the guides" in text.splitlines()
    assert "<clone>" in text
    assert "tcw-example" in text
