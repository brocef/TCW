"""Where each Markdown file in this repository belongs, and that every link
between them resolves (TCW-195).

The rules and the folder map are in `docs/development/documentation.md`. This
file checks:

- every relative link in every Markdown file git knows of, or would add,
  outside `docs/work/`, points at a file that exists (Design 12), with the
  known exceptions listed in `KNOWN_BROKEN` and each one's reason;
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.test_docs_describe_3_0 import link_problems

REPO = Path(__file__).resolve().parent.parent

# Links that point at nothing and cannot be repointed, keyed by the file and
# the link's target (not its line number), each with the reason. A listed
# link that no longer occurs fails `test_every_known_broken_link_still_occurs`,
# so this list cannot go stale.
KNOWN_BROKEN = {
    ("docs/plan/phase-6-beyond.md",
     "../work/active/2026-06-19-cross-node-recursion-work-spec-2/"):
        "the folder of the 2026 work item for \"Spec 2\"; work items of that "
        "time were deleted when completed, and no folder under docs/work/ "
        "holds it now",
    ("docs/plan/phase-6-beyond.md",
     "../work/active/2026-06-19-skill-layer-capabilities-process-work-spec-3/"):
        "the same, for \"Spec 3\"",
}


def markdown_files() -> list[str]:
    """Every Markdown file git tracks, or would add if asked (`--others`
    without the ignored ones), by path from the repository root. The same
    listing `tests/test_documented_cli_surface.py` uses, so a new file that
    has not been staged is checked too."""
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files",
         "--cached", "--others", "--exclude-standard", "-z", "--", "*.md"],
        capture_output=True, text=True, check=True).stdout
    return sorted(p for p in out.split("\0") if p and (REPO / p).exists())


def _broken_links() -> list[tuple[str, str, str]]:
    """(file, target, problem) for every broken link outside `docs/work/`."""
    found = []
    for rel in markdown_files():
        if rel.startswith("docs/work/"):
            continue
        text = (REPO / rel).read_text(encoding="utf-8")
        for problem in link_problems(rel, text):
            # "<rel>:<line>: <target>: <what>"
            _, _, rest = problem.partition(":")
            _, _, rest = rest.partition(": ")
            target, _, _ = rest.rpartition(": ")
            found.append((rel, target, problem))
    return found


def test_every_link_in_every_markdown_file_resolves():
    problems = [p for rel, target, p in _broken_links()
                if (rel, target) not in KNOWN_BROKEN]
    assert not problems, "broken links:\n  " + "\n  ".join(problems)


def test_every_known_broken_link_still_occurs():
    seen = {(rel, target) for rel, target, _ in _broken_links()}
    stale = [key for key in KNOWN_BROKEN if key not in seen]
    assert not stale, f"listed as broken, but no longer found: {stale}"
