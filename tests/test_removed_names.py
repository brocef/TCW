"""No live file names a skill or a command the plugin no longer has (TCW-39)."""

import re
import subprocess
from pathlib import Path

import pytest

from tests.removed_names import REMOVED_NAMES

REPO = Path(__file__).resolve().parent.parent

#: What describes the past, and names what there was.
ARCHIVES = ("docs/work/", "docs/changelogs/", "docs/release-notes/",
            "docs/development/history/", "docs/upgrading/")

#: The two files this check is written in, which hold the names themselves.
OWN = ("tests/removed_names.py", "tests/test_removed_names.py")

#: Where a name is meant: the names, by file, and why.
MEANT = {
    "tcw/store/base.py": {"post-mortem"},         # the procedures 4.0 no longer has
    "tcw/work/config.py": {"post-mortem"},        # tells a user what became of it
    # Tests of what is said to someone who still uses an old name.
    "tests/test_command_suggestions.py": {"post-mortem"},
    "tests/test_procedure_config.py": {"post-mortem"},
    "tests/test_procedure_verb.py": {"post-mortem"},
    "tests/test_shipped_prompts.py": {"post-mortem", "work-stage"},
    "tests/test_migration_guide.py": {"post-mortem"},
    # Comments that say why a test is as it is.
    "tests/test_check_versions.py": {"post-mortem", "commands-verify-work", "work-stage"},
    "tests/test_plugin_manifests.py": {"work-stage", "tcw-work"},
    # Strings of their own that only look like one: a sample `work.path`, and a
    # state file's name in a regular expression, its dot escaped.
    "tests/test_configuration_text_home.py": {"tcw-work"},
    "tests/test_record_layout_parity.py": {"tcw-taxonomy"},
}

NAME = re.compile(
    r"(?:(?<![\w/.-])/?|(?<=\\n)/?|(?:\.\./)+|\b(?:skills|commands)/)(?:tcw:)?("
    + "|".join(re.escape(name) for name in sorted(REMOVED_NAMES, key=len, reverse=True))
    + r")(?![\w-]|\.yaml)")
ADDRESS = re.compile(r"tcw://\S+")


def named(text: str) -> list[tuple[int, str]]:
    """Each removed name in `text`, with its line: the whole name, with or
    without a slash before it, or as a folder of `skills/` or `commands/`, or of
    the folder above, as one skill links to another. A
    state file such as `tcw-taxonomy.yaml` is none, and neither is what a
    `tcw://` address holds."""
    return [(number, match.group(1))
            for number, line in enumerate(text.splitlines(), 1)
            for match in NAME.finditer(ADDRESS.sub("", line))]


def live_files() -> list[str]:
    listed = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], check=True,
                            capture_output=True, stdin=subprocess.DEVNULL).stdout.decode()
    return [file for file in listed.split("\0") if file and not file.startswith(ARCHIVES)]


def test_no_live_file_names_a_removed_skill_or_command():
    found, used = [], set()
    files = live_files()
    assert {"AGENTS.md", "CLAUDE.md"} & set(files)
    for folder in ("docs/capabilities/", "docs/taxonomy/", "agents/", "hooks/", "scripts/",
                   "evals/", "skills/", "tests/", "tcw/", "docs/guide/"):
        assert any(file.startswith(folder) for file in files), folder
    for file in files:
        if file in OWN:
            continue
        try:
            text = (REPO / file).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue                       # no text, or removed and not yet committed
        for line, name in named(text):
            if name in MEANT.get(file, ()):
                used.add((file, name))
            else:
                found.append(f"{file}:{line}: {name}")
    assert not found, "removed skills or commands are named:\n" + "\n".join(found)
    unused = {(file, name) for file, names in MEANT.items() for name in names} - used
    assert not unused, f"nothing to exempt any more: {sorted(unused)}"


def test_no_skill_that_exists_is_called_removed():
    skills = {path.parent.name for path in REPO.glob("skills/*/SKILL.md")}
    assert skills and not skills & set(REMOVED_NAMES), "take the name out of removed_names.py"


@pytest.mark.parametrize("text", [
    "Run /tcw-audit-work-backlog first.", "Run `tcw-audit-work-backlog` first.",
    "tcw-audit-work-backlog", "/tcw:tcw-audit-work-backlog",
    "[it](../skills/tcw-audit-work-backlog/SKILL.md)", "commands/tcw-audit-work-backlog.md",
    "[it](../tcw-audit-work-backlog/SKILL.md)", r'"First.\ntcw-audit-work-backlog"',
    r'"First.\n/tcw-audit-work-backlog"'])
def test_a_removed_name_is_found(text):
    assert named("First line.\n" + text) == [(2, "tcw-audit-work-backlog")]


@pytest.mark.parametrize("text", [
    "`tcw-taxonomy.yaml`", "tcw-work-item", "my-tcw-work", "docs/tcw-work/x",
    "[it](tcw://tcw.capabilities/skills/work-stage)", "tcw work"])
def test_what_only_looks_like_one_is_not(text):
    assert named(text) == []
