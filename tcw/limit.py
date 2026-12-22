"""`--limit` on the commands that list things (TCW-50): the first rows of
each project a command covers. As `gh` does it, a terminal is also shown how
many there are, on standard output above the rows; anything else that reads
the output gets the rows alone, and nothing on standard error."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from tcw.output import is_terminal

NO_LIMIT = -1


@dataclass(frozen=True)
class Section:
    """One project's rows: those kept, and how many there were."""
    name: str
    rows: list
    total: int

    def heading(self, one: str, many: str, filtered: bool) -> str:
        return (f"Showing {len(self.rows)} of {self.total} "
                f"{one if self.total == 1 else many} in {self.name}"
                f"{' that match your search' if filtered else ''}")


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
        help=f"print only the first N of {each}rows; {NO_LIMIT} prints every row. In a "
             f"terminal, a line above them says how many there are")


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


def print_sections(sections: list[Section], line: Callable[[Any], object],
                   one: str, many: str, filtered: bool = False) -> None:
    """Each section's rows as `line` gives them. In a terminal, each has a
    heading above it, on the same stream, so nothing can part the two.
    `one` and `many` name what the rows are; `filtered` says that the totals
    count only what a filter let through."""
    terminal = is_terminal(sys.stdout)
    for section in sections:
        if terminal:
            print(f"\n{section.heading(one, many, filtered)}\n")
        for row in section.rows:
            print(line(row))
