"""Where each Markdown file in this repository belongs, and that every link
between them resolves (TCW-195).

The rules and the folder map are in `docs/development/documentation.md`. This
file checks:

- every relative link in every Markdown file git knows of, or would add,
  outside `docs/work/`, points at a file that exists (Design 12), with the
  known exceptions listed in `KNOWN_BROKEN` and each one's reason;
- that the folder map's parser and matcher read the map as the rules
  document says (Design 2 and 3);
- that every one of those Markdown files matches exactly one row of the map,
  and every row matches at least one file (Design 3);
- that no live file names a path this item moved files away from
  (criterion 10), outside the folders that record history.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from tests.test_docs_describe_3_0 import link_problems

REPO = Path(__file__).resolve().parent.parent

# Links that point at nothing and cannot be repointed, keyed by the file and
# the link's target (not its line number), each with the reason. A listed
# link that no longer occurs fails `test_every_known_broken_link_still_occurs`,
# so this list cannot go stale.
KNOWN_BROKEN = {
    ("docs/development/history/plan/phase-6-beyond.md",
     "../../../work/active/2026-06-19-cross-node-recursion-work-spec-2/"):
        "the folder of the 2026 work item for \"Spec 2\"; work items of that "
        "time were deleted when completed, and no folder under docs/work/ "
        "holds it now",
    ("docs/development/history/plan/phase-6-beyond.md",
     "../../../work/active/2026-06-19-skill-layer-capabilities-process-work-spec-3/"):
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
        capture_output=True, text=True, encoding="utf-8", check=True).stdout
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


# ── the folder map (Design 2 and 3) ───────────────────────────────────────────

RULES = "docs/development/documentation.md"
MAP_HEADING = "## The folder map"


class MapError(ValueError):
    """The folder map could not be read."""


def map_patterns(text: str) -> list[str]:
    """The pattern of every row of the table under `## The folder map`: the
    backticked text in the row's first column. Raises `MapError` naming the
    problem when the heading is missing, the table is, a row has no
    backticked pattern, or one stands apart from the table, where nobody
    would see that it is not read (TCW-203). As in Markdown, every line up to
    the next empty one is a row, with or without a `|` at its start."""
    lines = text.splitlines()
    if MAP_HEADING not in (line.rstrip() for line in lines):
        raise MapError(f"no heading {MAP_HEADING!r}")
    start = [line.rstrip() for line in lines].index(MAP_HEADING) + 1
    table, ended = [], False
    for line in lines[start:]:
        if line.startswith("#"):
            break
        if not line.strip():
            ended = bool(table)
        elif ended:
            if re.match(r"\s*(\||`[^`]+`\s*\|)", line):
                raise MapError(f"a row stands apart from the table: {line.strip()}")
        elif table or line.lstrip().startswith("|"):
            table.append(line)
    if len(table) < 3:
        raise MapError(f"no table with rows under {MAP_HEADING!r}")
    patterns = []
    for row in table[2:]:  # past the header and the separator line
        first = row.strip().strip("|").split("|")[0].strip()
        found = re.fullmatch(r"`([^`]+)`", first)
        if not found:
            raise MapError(f"a row has no backticked pattern: {row.strip()}")
        patterns.append(found.group(1))
    return patterns


def pattern_regex(pattern: str) -> re.Pattern:
    """`pattern` as a regular expression over a whole path: `**` is any
    characters, `*` any characters but `/`, and nothing else is special."""
    out = []
    for part in re.split(r"(\*\*|\*)", pattern):
        if part == "**":
            out.append(".*")
        elif part == "*":
            out.append("[^/]*")
        else:
            out.append(re.escape(part))
    return re.compile("".join(out))


def matches(pattern: str, path: str) -> bool:
    return pattern_regex(pattern).fullmatch(path) is not None


def coverage(patterns: list[str], paths: list[str]):
    """(paths matching no row, {path: patterns} for paths matching more than
    one, rows matching no path)."""
    unmatched, doubled, used = [], {}, set()
    for path in paths:
        hits = [p for p in patterns if matches(p, path)]
        used.update(hits)
        if not hits:
            unmatched.append(path)
        elif len(hits) > 1:
            doubled[path] = hits
    return unmatched, doubled, [p for p in patterns if p not in used]


def real_patterns() -> list[str]:
    return map_patterns((REPO / RULES).read_text(encoding="utf-8"))


def test_the_map_parser_needs_its_heading():
    with pytest.raises(MapError, match="no heading '## The folder map'"):
        map_patterns("# Rules\n\n| Pattern | Category |\n| --- | --- |\n| `a` | b |\n")


def test_the_map_parser_needs_a_backticked_pattern_in_every_row():
    text = ("## The folder map\n\n| Pattern | Category |\n| --- | --- |\n"
            "| `README.md` | entry |\n| docs/plain.md | no backticks |\n")
    with pytest.raises(MapError, match=r"a row has no backticked pattern: \| docs/plain.md"):
        map_patterns(text)


MAP = ("## The folder map\n\n| Pattern | Category |\n| --- | --- |\n"
       "| `README.md` | entry |\n")


@pytest.mark.parametrize("cut", ["\n", "\nSome text.\n", "\n  "],
                         ids=["a blank line", "text", "a blank line and an indent"])
@pytest.mark.parametrize("row", ["| `docs/**` | all |", "`docs/**` | all"])
def test_the_map_parser_reports_a_row_apart_from_the_table(cut, row):
    with pytest.raises(MapError, match=r"a row stands apart from the table: (\| )?`docs/\*\*`"):
        map_patterns(MAP + cut + row + "\n")


def test_the_map_parser_reports_text_that_markdown_reads_as_a_row():
    with pytest.raises(MapError, match="a row has no backticked pattern: Some text."):
        map_patterns(MAP + "Some text.\n")


@pytest.mark.parametrize("row", ["  | `docs/**` | all |", "`docs/**` | all"],
                         ids=["indented", "no pipe at the start"])
def test_the_map_parser_reads_a_row_written_another_way(row):
    assert map_patterns(MAP + row + "\n\n## Next\n\n| a |\n") == ["README.md", "docs/**"]


def test_the_map_parser_reads_the_real_map():
    patterns = real_patterns()
    assert patterns[0] == "README.md"
    assert "docs/upgrading/*.md" in patterns
    assert len(patterns) == len(set(patterns)), "a pattern is listed twice"


@pytest.mark.parametrize("path", ("docs/stray.md",
                                  "docs/migration-guide-4.X-to-5.0.0.md",
                                  "skills/new-skill/references/x.md"))
def test_a_misplaced_file_matches_no_row(path):
    unmatched, doubled, _ = coverage(real_patterns(), [path])
    assert unmatched == [path] and not doubled


def test_a_pattern_matches_the_whole_path():
    assert matches("README.md", "README.md")
    assert not matches("README.md", "tests/cli/README.md")
    assert matches("docs/release-notes/**", "docs/release-notes/upcoming/x.md")
    assert matches("skills/*/SKILL.md", "skills/work/SKILL.md")
    assert not matches("skills/*/SKILL.md", "skills/work/references/SKILL.md")
    assert not matches("docs/guide/x.md", "docs/guideXx.md")  # `.` is not special


def test_a_file_matching_two_rows_names_both_patterns():
    unmatched, doubled, _ = coverage(real_patterns() + ["docs/**"],
                                     ["docs/guide/cli.md"])
    assert not unmatched
    assert doubled == {"docs/guide/cli.md": ["docs/guide/**", "docs/**"]}


def test_a_row_matching_nothing_is_reported():
    _, _, empty = coverage(["README.md", "nothing/**"], ["README.md"])
    assert empty == ["nothing/**"]


# ── the whole repository against the map (Design 3, rules 1 and 2) ────────────


def test_every_markdown_file_matches_exactly_one_row():
    unmatched, doubled, _ = coverage(real_patterns(), markdown_files())
    problems = [f"{path}: matches no row of the folder map in {RULES}"
                for path in unmatched]
    problems += [f"{path}: matches more than one row: {', '.join(hits)}"
                 for path, hits in doubled.items()]
    assert not problems, "\n  ".join(["misplaced Markdown files:", *problems])


def test_every_row_of_the_map_matches_a_file():
    _, _, empty = coverage(real_patterns(), markdown_files())
    assert not empty, f"rows of the folder map that match no file: {empty}"


# ── no live file names a moved path (criterion 10) ─────────────────────────────

MOVED = (r"docs/(lifecycle|procedures|plan)/|docs/(releasing|use-cases)\.md"
         r"|docs/tcw-3\.0-migration-log|scripts/require_artifact"
         r"|docs/guide/examples/|docs/migration-guide-")

# Folders and files that may name the old paths: records of what was true
# then. The frozen configurations are compared byte for byte by
# `tests/migrate/test_migrate_config.py`.
HISTORY = ("docs/work", "docs/changelogs", "docs/release-notes",
           "docs/development/history", "docs/upgrading",
           "tests/fixtures/tcw-config-2.8.yaml",
           "tests/migrate/data/repo-tcw-config-3x.yaml",
           # This file, which names the old paths in order to check for them.
           "tests/test_documentation_layout.py")

# Lines that name an old path on purpose, matched by file and by text the
# line holds, each with its reason. A listed line that no longer occurs fails
# `test_no_live_file_names_a_moved_path`, so the list cannot go stale.
NAMES_A_MOVED_PATH = {
    ("tests/test_migration_guide.py", '"- file: docs/lifecycle/templates/spec-bug.md\\n"'):
        "asserts what the 2.8 to 3.0 guide says this repository's configuration was",
    ("tests/test_migration_guide.py", '"- file: docs/lifecycle/templates/spec.md\\n"'):
        "the same",
    ("tests/test_migration_guide.py", '"docs/lifecycle/templates/*.md", "docs/procedures/create-work.md"'):
        "asserts what the 2.8 to 3.0 guide's step 3 says",
    ("tests/test_migration_guide.py", '"scripts/require_artifact.py",'):
        "the same",
    ("tests/test_capabilities_cli_contract.py", "Planning doc: docs/plan/x.md"):
        "made-up 2.x data in a record, not a path in this repository",
    ("docs/development/documentation.md", "docs/migration-guide-"):
        "the pointers left at the old paths of the upgrade guides, and why each has its own row",
    ("tests/test_documented_cli_surface.py", '"docs/migration-guide-",'):
        "the pointers at the old paths, which the check of the CLI's surface leaves out",
    ("tests/test_migration_guide.py", '"docs/guide/examples/commit-item-after-move.sh"'):
        "asserts what the 2.8 to 3.0 guide says",
    ("tests/test_validate_command.py", "docs/migration-guide-2.8-to-3.0.0.md"):
        "checks that a message does not send the user to the old path",
    ("tests/test_capabilities_cli_contract.py", "docs/migration-guide-2.8-to-3.0.0.md"):
        "the same",
    ("tests/config/test_personal_merge.py", "docs/migration-guide-2.8-to-3.0.0.md"):
        "the same",
    ("tests/migrate/test_migrate_config.py", "docs/migration-guide-2.8-to-3.0.0.md"):
        "the same",
    ("tests/work/test_cli_config.py", "docs/migration-guide-2.8-to-3.0.0.md"):
        "the same",
    ("tests/work/test_validate_work.py", "docs/migration-guide-2.8-to-3.0.0.md"):
        "the same",
}


def lines_naming_a_moved_path() -> list[tuple[str, str]]:
    """(file, line) for every line of a tracked or new file that names a
    moved path, outside `HISTORY`."""
    out = subprocess.run(
        ["git", "-C", str(REPO), "grep", "--untracked", "-n", "-E", MOVED, "--",
         ".", *(f":!{p}" for p in HISTORY)],
        capture_output=True, text=True, encoding="utf-8")
    assert out.returncode in (0, 1), out.stderr
    found = []
    for hit in out.stdout.splitlines():
        rel, _, rest = hit.partition(":")
        _, _, line = rest.partition(":")
        found.append((rel, line))
    return found


@pytest.mark.parametrize("path", ["docs/guide/examples/x.sh", "docs/migration-guide-2.8.md",
                                  "docs/releasing.md", "docs/plan/x.md"])
def test_a_moved_path_is_one_the_check_knows(path):
    assert re.search(MOVED, f"see {path} for more")


def test_no_live_file_names_a_moved_path():
    found = lines_naming_a_moved_path()
    unexpected = [f"{rel}: {line.strip()}" for rel, line in found
                  if not any(rel == f and text in line for f, text in NAMES_A_MOVED_PATH)]
    stale = [key for key in NAMES_A_MOVED_PATH
             if not any(rel == key[0] and key[1] in line for rel, line in found)]
    assert not unexpected, "lines naming a moved path:\n  " + "\n  ".join(unexpected)
    assert not stale, f"listed exceptions that match no line any more: {stale}"
