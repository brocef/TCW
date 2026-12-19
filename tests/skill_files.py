"""The one reader of the front matter of a skill or an agent file, for every
test that looks at it (TCW-39)."""

from pathlib import Path

import yaml


def front_matter_lines(path: Path) -> list[str]:
    """The lines between the two `---` a SKILL.md or an agent file starts with."""
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines and lines[0] == "---", f"{path} is missing YAML frontmatter"
    return lines[1:lines.index("---", 1)]


def front_matter(path: Path) -> dict:
    """The `---`-delimited YAML front matter of a SKILL.md or an agent file.

    Parsed as YAML, not scanned line by line. A plain scalar containing ": "
    is a YAML error, and every one of the five per-stage skills shipped with
    one on first write — a `when_to_use` reading "runs no gate: `tcw work
    stage gate` is what refuses". A line-based scan sees the keys and passes;
    Codex, which actually parses this, refuses to load the skill.
    """
    front = yaml.safe_load("\n".join(front_matter_lines(path)))
    assert isinstance(front, dict), f"{path} frontmatter is not a YAML mapping"
    return front


def body(path: Path) -> str:
    """What follows the front matter."""
    front_matter_lines(path)                  # says so when there is none
    return path.read_text(encoding="utf-8").split("\n---\n", 1)[1]
