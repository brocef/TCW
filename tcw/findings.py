"""One problem a check found, in the shape every `tcw` check reports.

It sits at the top of the package because the stores, `validate` and the work
model all produce findings, and none should import another to get the type.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from tcw.output import path_text


@dataclass(frozen=True)
class Finding:
    severity: Literal["error", "warning", "unresolved"]
    where: str  # a path, with ":<line>" when known, or a slug
    message: str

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
