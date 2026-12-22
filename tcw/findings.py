"""One problem a check found, in the shape every `tcw` check reports.

It sits at the top of the package because the stores, `validate` and the work
model all produce findings, and none should import another to get the type.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Iterable, Literal
from tcw.output import path_text

#: The checks of `tcw validate`, in the order it reports them (TCW-14).
CHECKS = ("configuration", "projects", "stores", "files", "links",
          "taxonomy", "capabilities", "work", "jira")


@dataclass(frozen=True)
class Finding:
    severity: Literal["error", "warning", "unresolved"]
    where: str  # a path, with ":<line>" when known, or a slug
    message: str
    #: Which of `CHECKS` found it. `tcw validate` sets it; "" elsewhere.
    check: str = field(default="", compare=False)
    #: A `tcw://` link to an object that does not exist, in a store that was
    #: read: what `--allow dangling-links` lets pass.
    missing_link: bool = field(default=False, compare=False)

    def __post_init__(self) -> None:
        """`where` is display text, spelled as `path_text` spells a path
        (TCW-229): converted here, when the finding is built, so every reader
        gets one spelling. A slug, a constant or a Jira key holds no `\\`
        (`tcw/ids.py`), and a Windows file name cannot either, so only a
        separator changes. Nothing reads `where` back as a path."""
        object.__setattr__(self, "where", path_text(self.where))

    def __str__(self) -> str:
        """One line, whatever the message holds: `validate` prints one finding
        per stdout line (TCW-73 Design 6.3), and a YAML parser's message spans
        several, pointing at the column."""
        message = " ".join(" ".join(self.message.split("\n")).split())
        return f"{self.severity}: {path_text(self.where)}: {message}"


def of(check: str, findings: Iterable[Finding]) -> list[Finding]:
    """`findings`, each said to be from `check` unless it names one already."""
    return [f if f.check else replace(f, check=check) for f in findings]


def located(finding: Finding, project_root: Path) -> Finding:
    """`finding` with its `where` relative to the project when it is a path
    inside it, absolute otherwise, so every finding names a file one way. The
    message loses a leading copy of that path, which some checks repeat."""
    where, line = finding.where, ""
    # `isabs`, not a leading `/`: on Windows an absolute path starts with a
    # drive (TCW-229).
    if not os.path.isabs(where):
        return finding
    if (m := re.fullmatch(r"(.+?)(:\d+)", where)):
        where, line = m.group(1), m.group(2)
    message = finding.message
    for spelling in dict.fromkeys((where, str(Path(where).resolve()),
                                   path_text(Path(where).resolve()))):
        if message.startswith(spelling + ": "):
            message = message[len(spelling) + 2:]
    for root in (project_root, project_root.resolve()):
        try:
            where = str(Path(where).relative_to(root))
            break
        except ValueError:
            continue
    return replace(finding, where=where + line, message=message)


@dataclass
class Run:
    """Which checks a run of `tcw validate` made (TCW-14 Design 3). A check
    that found nothing because it did not run must never read as passed, so
    each early end says what it skips."""

    made: set[str] = field(default_factory=set)
    skipped: dict[str, str] = field(default_factory=dict)
    #: Links marked as known to be missing, whose target is missing.
    known_missing: int = 0

    def did(self, *checks: str) -> None:
        self.made |= set(checks)

    def skip(self, reason: str, *checks: str) -> None:
        """`checks` did not run, or stopped halfway, for `reason`. The first
        reason given stands, and it counts over `did`."""
        for check in checks:
            self.skipped.setdefault(check, reason)

    def lines(self, findings: Iterable[Finding], *, allowed: bool = False) -> list[str]:
        """One line for each check made or skipped. One that is neither is
        of a store the project does not keep, and is left out. `allowed`:
        links to nothing do not fail the run."""
        findings = list(findings)
        out = []
        for check in CHECKS:
            own = [f for f in findings if f.check == check]
            errors = [f for f in own if f.severity == "error"]
            found = counted(own, zeros=False)
            found = f" ({found})" if found else ""
            if allowed and errors and all(f.missing_link for f in errors):
                found += ", allowed"
            if check in self.skipped:
                line = f"{check}: skip{found}: {self.skipped[check]}"
            elif check not in self.made and not own:
                continue
            else:
                line = f"{check}: {'fail' if errors else 'pass'}{found}"
            if check == "links" and self.known_missing:
                line += f"; {self.known_missing} known to be missing"
            out.append(line)
        return out


def counted(findings: Iterable[Finding], *, zeros: bool = True) -> str:
    """How many findings there are of each severity, as `1 error, 2 warnings,
    0 unresolved`; without the severities that have none when not `zeros`."""
    counts = {"error": 0, "warning": 0, "unresolved": 0}
    for finding in findings:
        counts[finding.severity] += 1
    plural = {"error": "errors", "warning": "warnings", "unresolved": "unresolved"}
    return ", ".join(f"{n} {name if n == 1 else plural[name]}"
                     for name, n in counts.items() if n or zeros)
