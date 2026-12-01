"""No message or guide puts a possessive straight after a quoted name (TCW-132).

Messages used to print a project name in single quotes followed by `'s`, so
the output showed two quotes in a row, as in `'cc''s`. TCW-132 reworded every
one of them to name the project as `the <thing> of project '<P>'`, or alone
where nothing followed the possessive. This test fails if the pattern comes
back, in an f-string (`'{x}''s`) or after a `!r` value (`{x!r}'s`, which
prints its own quotes).

It reads TCW's code, the guides, the capability records, the skills and the
README. It does not read `docs/work/` or the released
`docs/changelogs/v*.md` and `docs/release-notes/v*.md`: those are records of
past work and keep the wording they were written with.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r"''s\b|!r\}'s")


def _scanned() -> list[Path]:
    files = sorted((ROOT / "tcw").rglob("*.py"))
    for folder in ("docs/guide", "docs/capabilities", "skills"):
        files += sorted((ROOT / folder).rglob("*.md"))
    files.append(ROOT / "README.md")
    return files


def test_the_scan_reads_the_folders_it_names():
    files = _scanned()
    for folder in ("tcw", "docs/guide", "docs/capabilities", "skills"):
        assert any(ROOT / folder in f.parents for f in files), folder
    assert (ROOT / "tcw/output.py") in files


def test_no_possessive_follows_a_quoted_name():
    found = [f"{path.relative_to(ROOT)}:{number}: {line.strip()}"
             for path in _scanned()
             for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
             if PATTERN.search(line)]
    assert not found, "a possessive straight after a quoted name:\n" + "\n".join(found)
