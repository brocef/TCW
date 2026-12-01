"""No message or guide puts a possessive straight after a quoted name (TCW-132).

Messages used to print a project name in single quotes followed by `'s`, so
the output showed two quotes in a row, as in `'cc''s`. TCW-132 reworded every
one of them to name the project as `the <thing> of project '<P>'`, or alone
where nothing followed the possessive. This test fails if the pattern comes
back, in an f-string (`'{x}''s`) or after a `!r` value (`{x!r}'s`, which
prints its own quotes).

It also catches the possessive split across two string literals on
neighbouring lines, as in `f"'{x}'"` followed by `f"'s files"`.

It reads TCW's code and the other text files shipped inside `tcw/` (but not
the built web client in `tcw/serve/dist/`, which holds third-party code), the
web client's source, the guides, the capability records, the skills and the
README. It does not read `docs/work/` or the released
`docs/changelogs/v*.md` and `docs/release-notes/v*.md`: those are records of
past work and keep the wording they were written with.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r"''s\b|!r\}'s")
# A literal ending in a quoted value, then the next literal starting with 's.
SPLIT_END = re.compile(r"'[\"']\s*$")
SPLIT_START = re.compile(r"^\s*[frbFRB]*[\"']'s\b")
TEXT = ("*.py", "*.md", "*.html", "*.js", "*.ts", "*.tsx", "*.txt", "*.yaml")


def _scanned() -> list[Path]:
    dist = ROOT / "tcw/serve/dist"
    files = sorted({f for pattern in TEXT for f in (ROOT / "tcw").rglob(pattern)
                    if dist not in f.parents})
    for pattern in ("*.ts", "*.tsx"):
        files += sorted(f for f in (ROOT / "web/client/src").rglob(pattern))
    for folder in ("docs/guide", "docs/capabilities", "skills"):
        files += sorted((ROOT / folder).rglob("*.md"))
    files.append(ROOT / "README.md")
    return files


def test_the_scan_reads_the_folders_it_names():
    files = _scanned()
    for folder in ("tcw", "web/client/src", "docs/guide", "docs/capabilities",
                   "skills"):
        assert any(ROOT / folder in f.parents for f in files), folder
    assert (ROOT / "tcw/output.py") in files
    assert not any(ROOT / "tcw/serve/dist" in f.parents for f in files)


def _problems(lines: list[str]) -> list[tuple[int, str]]:
    """Each line, numbered from 1, that holds the pattern or ends a split one."""
    found = [(n, line) for n, line in enumerate(lines, 1) if PATTERN.search(line)]
    found += [(n + 1, lines[n]) for n in range(1, len(lines))
              if SPLIT_END.search(lines[n - 1]) and SPLIT_START.search(lines[n])]
    return found


def test_the_check_catches_each_form():
    assert _problems(["x = f\"'{p}''s files\""])
    assert _problems(["x = f\"{p!r}'s files\""])
    assert _problems(["x = (f\"in '{p}'\"", "     f\"'s files\")"])
    assert not _problems(["x = f\"the files of project '{p}'\""])
    assert not _problems(["x = f\"it's '{p}'\"", "     f\" and more\""])


def test_no_possessive_follows_a_quoted_name():
    found = [f"{path.relative_to(ROOT)}:{number}: {line.strip()}"
             for path in _scanned()
             for number, line in _problems(
                 path.read_text(encoding="utf-8").splitlines())]
    assert not found, "a possessive straight after a quoted name:\n" + "\n".join(found)
