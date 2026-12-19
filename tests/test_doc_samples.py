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
(those are written `<clone>`). It also runs each sample again, in a fresh copy
of its setup, and fails when `tcw` prints something else (TCW-193).
"""

from __future__ import annotations

import difflib
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest

import tcw as tcw_package
from tests.test_examples import copy_setup

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"
DOCS = [REPO / "README.md", *sorted((REPO / "docs" / "guide").glob("*.md"))]

MARKER = re.compile(r"^(\s*)<!-- tcw-example: (\S+) -->$")
FORBIDDEN = ("/Users/", "/home/", "/private/", "/tmp/", "/var/", "C:\\")
# A command line runs tcw when it starts with `tcw ` or pipes into it, as
# `printf '...' | tcw work new ...` does to give text on standard input.
RUNS_TCW = re.compile(r"^\$ (?:tcw |.*\| tcw )")


class Sample(NamedTuple):
    """A marked block: the marker's line number, the project folder it names,
    and the block's lines without their indentation (None when the marker is
    not followed by a `console` fence with the same indentation). `outside`
    holds the lines that lack the indentation."""
    line: int
    indent: str
    folder: str
    block: list[str] | None
    outside: tuple[str, ...] = ()


def marked_samples(text: str) -> list[Sample]:
    """Every block of `text` with a well-formed marker, in order."""
    lines = text.splitlines()
    found: list[Sample] = []
    for number, line in enumerate(lines, start=1):
        match = MARKER.match(line)
        if match is None:
            continue
        indent, folder = match.groups()
        # The fence is the next line that is not blank.
        at = number
        while at < len(lines) and not lines[at].strip():
            at += 1
        block: list[str] | None = None
        outside: list[str] = []
        if at < len(lines) and lines[at] == f"{indent}```console":
            block = []
            for body in lines[at + 1:]:
                if body.strip() == "```":
                    break
                if body.strip() and not body.startswith(indent):
                    outside.append(body)
                block.append(body[len(indent):] if body.startswith(indent) else body)
        found.append(Sample(number, indent, folder, block, tuple(outside)))
    return found


def sample_problems(text: str, examples: Path) -> list[str]:
    """Every way a marked sample in `text` breaks the convention, by line."""
    problems: list[tuple[int, str]] = [
        (number, f"line {number}: a tcw-example marker not written "
                 f"exactly as '<!-- tcw-example: <folder> -->'")
        for number, line in enumerate(text.splitlines(), start=1)
        if "tcw-example" in line and MARKER.match(line) is None]
    for number, indent, folder, block, outside in marked_samples(text):
        where = f"line {number}"
        if not (examples / folder / ".tcw" / "tcw-config.yaml").is_file():
            problems.append((number, f"{where}: examples/{folder} is not a project folder"))
        if block is None:
            problems.append((number, f"{where}: the next line is not '{indent}```console'"))
            continue
        if not any(RUNS_TCW.match(body) for body in block):
            problems.append((number, f"{where}: the block holds no '$ ' line that runs tcw"))
        for body in block:
            leaked = [f for f in FORBIDDEN if f in body]
            if leaked:
                problems.append((number,
                    f"{where}: the block holds {leaked[0]!r}; write the folder "
                    f"holding examples/ as <clone>"))
                break
        problems.extend((number, f"{where}: {body!r} lacks the fence's indentation")
                        for body in outside)
        problems.extend((number, f"{where}: the block holds {name}; write what tcw printed")
                        for name in ("<day>", "<time>") if any(name in body for body in block))
    return [problem for _, problem in sorted(problems, key=lambda p: p[0])]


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


# -- running the samples again (TCW-193) ---------------------------------------------------

#: A time as a file's name or a command's output holds it, then a day.
TIME = re.compile(r"\d{8}T\d{6}Z|\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def days_in(folder: Path) -> set[str]:
    """Every time and day that a file's path or text under `folder` holds."""
    found: set[str] = set()
    for path in folder.rglob("*"):
        text = str(path.relative_to(folder))
        if path.is_file():
            text += "\n" + path.read_text(encoding="utf-8", errors="replace")
        found.update(TIME.findall(text), DAY.findall(text))
    return found


def comparable(lines: list[str], known: set[str]) -> list[str]:
    """`lines` without what differs from one run to the next: a time or a day
    that the setup's files do not hold (`known`), which only the run can have
    written, and spaces at the end of a line, which editors remove."""
    def replaced(pattern: re.Pattern, name: str, line: str) -> str:
        return pattern.sub(lambda m: m[0] if m[0] in known else name, line)
    return [replaced(DAY, "<day>", replaced(TIME, "<time>", line)).rstrip() for line in lines]


def run_sample(sample: Sample, folder: Path) -> tuple[list[str], set[str]]:
    """What the sample's commands print in a fresh copy of its setup below
    `folder`, each after its own `$ ` line, as `examples/README.md` says, and
    the times and days that the copy held before they ran."""
    setup = sample.folder.split("/")[0]
    clone = folder / "clone"
    known = days_in(copy_setup(setup, clone / "examples" / setup))
    commands = folder / "bin"
    commands.mkdir()
    program = "import sys; from tcw.cli import main; sys.argv[0] = 'tcw'; sys.exit(main())"
    (commands / "tcw").write_text(
        f"#!/bin/sh\nexec {shlex.quote(sys.executable)} -P -c {shlex.quote(program)} \"$@\"\n",
        encoding="utf-8")
    (commands / "tcw").chmod(0o755)
    env = {key: value for key, value in os.environ.items() if not key.startswith("TCW_")}
    env.update(TCW_NO_PERSONAL_CONFIG="1", PYTHONUNBUFFERED="1", PYTHONUTF8="1",
               PYTHONPATH=str(Path(tcw_package.__file__).resolve().parents[1]),
               PATH=f"{commands}{os.pathsep}{env['PATH']}")
    script = "\n".join(f"printf '%s\\n' {shlex.quote(line)}\n{line[2:]}"
                       for line in sample.block if line.startswith("$ "))
    done = subprocess.run(["sh", "-c", script], cwd=clone / "examples" / sample.folder,
                          env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8", timeout=120)
    printed = done.stdout.replace(str(clone.resolve()), "<clone>").removesuffix("\n")
    return printed.split("\n"), known


def sample_difference(sample: Sample, folder: Path) -> str:
    """How the sample and a new run differ, or an empty string: a line `-` for
    each line to take out of the document, and `+` for each to put in, as it
    has to stand there, indentation included."""
    printed, known = run_sample(sample, folder)
    matcher = difflib.SequenceMatcher(None, comparable(sample.block, known),
                                      comparable(printed, known), autojunk=False)
    said: list[str] = []
    for kind, a, b, c, d in matcher.get_opcodes():
        if kind != "equal":
            said.append(f"after line {a} of the sample:")
            said += [f"-{sample.indent}{line}" for line in sample.block[a:b]]
            said += [f"+{sample.indent}{line}".rstrip() for line in printed[c:d]]
    return "\n".join(said)


RUNS = [pytest.param(sample, id=f"{doc.relative_to(REPO).as_posix()}:{sample.line}")
        for doc in DOCS for sample in marked_samples(doc.read_text(encoding="utf-8"))
        if sample.block is not None]

needs_sh = pytest.mark.skipif(sys.platform == "win32",
                              reason="the samples are run with sh, and were recorded elsewhere")


@needs_sh
@pytest.mark.parametrize("sample", RUNS)
def test_every_marked_sample_shows_what_tcw_prints(sample, tmp_path):
    difference = sample_difference(sample, tmp_path)
    assert not difference, (f"tcw prints something else than this sample shows; correct the "
                            f"sample with the lines marked '+':\n{difference}")


def test_there_are_samples_to_run():
    assert len(RUNS) >= 30


SHOWN = """<!-- tcw-example: unary/bookshelf -->
```console
$ printf 'Why.\\n' | tcw work new "Lend a shelf"
created docs/work/2001-02-03-lend-a-shelf/
wrote docs/work/2001-02-03-lend-a-shelf/tcw-work-item.yaml
wrote docs/work/2001-02-03-lend-a-shelf/request/request.md
bookshelf.work/2001-02-03-lend-a-shelf
$ cd docs && tcw taxonomy path
<clone>/examples/unary/bookshelf/docs/taxonomy
$ tcw work list --stage spec
bookshelf.work/2026-12-10-fix-renewals-counting-the-wrong-day
```
"""


def difference_of(text: str, folder: Path) -> str:
    (sample,) = marked_samples(text)
    return sample_difference(sample, folder)


@needs_sh
def test_the_day_of_the_run_is_not_compared(tmp_path):
    assert difference_of(SHOWN, tmp_path) == ""


@needs_sh
@pytest.mark.parametrize("shown, changed, line", [
    ("docs/taxonomy", "docs/terms", r"\+<clone>/examples/unary/bookshelf/docs/taxonomy"),
    # Shown as it was printed, with the day of the run, to be copied as it is.
    ("wrote docs/work/2001-02-03-lend-a-shelf/tcw-work-item.yaml\n", "",
     r"\+wrote docs/work/20\d\d-\d\d-\d\d-lend-a-shelf/tcw-work-item.yaml"),
    ("$ cd docs", "one line more\n$ cd docs", "-one line more"),
    ("wrong-day\n", "wrong-day\n\n", "-"),
    ("--stage spec", "--stage spec && echo", r"\+"),
    # A day that the setup's own files hold does not come from the run.
    ("2026-12-10-fix", "2026-12-12-fix",
     r"\+bookshelf.work/2026-12-10-fix-renewals-counting-the-wrong-day"),
], ids=["a word", "a missing line", "an extra line", "a blank line at the end",
        "a blank line printed at the end",
        "a day of the setup"])
def test_anything_else_that_differs_is_reported(tmp_path, shown, changed, line):
    assert SHOWN.count(shown) == 1
    said = difference_of(SHOWN.replace(shown, changed), tmp_path).split("\n")
    assert any(re.fullmatch(line, each) for each in said), said


@needs_sh
def test_the_lines_to_copy_have_the_sample_s_indentation(tmp_path):
    text = "".join(f"    {line}\n" for line in SHOWN.replace("docs/taxonomy", "x").splitlines())
    said = difference_of(text, tmp_path).split("\n")
    assert "+    <clone>/examples/unary/bookshelf/docs/taxonomy" in said


def test_only_a_time_or_day_that_the_setup_does_not_hold_is_set_aside():
    lines = ["at 20261210T090000Z on 2026-12-10  ", "at 20261211T090000Z on 2026-12-11",
             "2026-12-10T09:00:00Z 2026-12-11T09:00:00Z"]
    known = {"20261210T090000Z", "2026-12-10", "2026-12-10T09:00:00Z"}
    assert comparable(lines, known) == ["at 20261210T090000Z on 2026-12-10",
                                        "at <time> on <day>", "2026-12-10T09:00:00Z <time>"]


@needs_sh
def test_the_days_come_from_the_copy_before_the_commands_run(tmp_path):
    """Not from the working tree, where a file that git ignores may hold any
    day, and not from after the run, which writes its own day."""
    (sample,) = marked_samples(SHOWN)
    _, known = run_sample(sample, tmp_path)
    assert {day for day in known if DAY.fullmatch(day)} == {"2026-12-10"}


def test_what_a_correction_must_not_leave_in_a_sample_is_reported():
    text = GOOD.replace("2026-12-10", "<day>")
    assert sample_problems(text, EXAMPLES) == [
        "line 3: the block holds <day>; write what tcw printed"]
    text = "    " + "\n    ".join(GOOD.splitlines()[2:]) + "\n"
    assert sample_problems(text, EXAMPLES) == []
    text = text.replace("    bookshelf.work", "bookshelf.work")
    assert sample_problems(text, EXAMPLES) == [
        "line 1: 'bookshelf.work/2026-12-10-search-by-author' lacks the fence's indentation"]
