"""`--limit` on the commands that list things (TCW-50): the first rows of
each project a command covers, and how many there are, said on stderr."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from tcw.output import say

NO_LIMIT = -1


@dataclass(frozen=True)
class Section:
    """One project's rows: those kept, and how many there were."""
    name: str
    rows: list
    total: int

    @property
    def heading(self) -> str:
        count = (f"{self.total}" if len(self.rows) == self.total
                 else f"{len(self.rows)} of {self.total}")
        return f"# {self.name} ({count})"

    @property
    def note(self) -> str | None:
        left = self.total - len(self.rows)
        return f"and {left} additional row{'' if left == 1 else 's'}" if left else None


def _limit(text: str) -> int:
    try:
        number = int(text)
    except ValueError:
        number = NO_LIMIT - 1
    if number < NO_LIMIT:
        raise argparse.ArgumentTypeError(
            f"{text!r} is not a count: give 0 or more, or {NO_LIMIT} for no limit")
    return number


def limit_option(parser: argparse.ArgumentParser, *, each: str = "each project's ") -> None:
    parser.add_argument(
        "--limit", type=_limit, metavar="N",
        help=f"print only the first N of {each}rows, and say on stderr how many there "
             f"are; 0 prints the counts alone, {NO_LIMIT} every row")


def cut(sections: Iterable[tuple[str, list]], limit: int) -> list[Section]:
    """The first `limit` rows of each named section, in the order given."""
    return [Section(name, rows if limit == NO_LIMIT else rows[:limit], len(rows))
            for name, rows in sections]


def by_owner(rows: list, names: Iterable[str], owner: Callable[[Any], str]
             ) -> list[tuple[str, list]]:
    """`rows` as one section for each of `names`, a section without rows
    included, each keeping the order its rows had."""
    held: dict[str, list] = {name: [] for name in names}
    for row in rows:
        held.setdefault(owner(row), []).append(row)
    return list(held.items())


def print_sections(sections: list[Section], line: Callable[[Any], object] | None) -> None:
    """Each section's heading, its rows as `line` gives them, and its note.
    Without `line`, as for `--json`, only what stderr says. Standard output is
    flushed first, so the order holds where both streams are read together."""
    for section in sections:
        say(section.heading)
        if line is not None:
            for row in section.rows:
                print(line(row))
            sys.stdout.flush()
        if section.note:
            say(section.note)
