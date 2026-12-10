"""The example TCW projects under `examples/` (TCW-191).

Each row of the TCW-191 spec's feature list (Design 2) has a test here named
`test_<row>_<what>`. Two ways of running, because a reader runs in place:

- **In place, read-only.** `test_12_every_project_validates` runs
  `tcw -C <project> validate` on each project in the real checkout, which is
  what a reader with a fresh clone runs. `validate` writes nothing.
- **On a copy, for everything else.** A test that writes, or that needs a
  changed setup, copies the setup's files as git lists them into `tmp_path`
  (`copy_setup`), so what a developer's own trying-out leaves in the working
  tree (an ignored personal file, a hook's `moves.log`) never reaches it.

Never run `tcw` in `examples/` or a setup folder: neither holds a `.tcw/`, so
`tcw` there finds this repository's own Jira-backed project.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

import tcw as tcw_package
from tests.objectcli import tcw  # noqa: F401  (the fixture)

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"

# Project ID -> its folder, relative to `examples/`. Each setup adds its own.
PROJECTS: dict[str, str] = {
    "bookshelf": "unary/bookshelf",
}


def copy_setup(setup: str, dest: Path) -> Path:
    """Copy the files git lists under `examples/<setup>` into `dest`, keeping
    their paths below the setup folder, and return `dest`.

    Tracked files, plus new files git does not ignore, so a test works before
    its files are first committed, and ignored ones (a personal configuration
    file, a hook's log) never reach the copy.
    """
    prefix = f"examples/{setup}/"
    listed = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "--cached", "--others",
         "--exclude-standard", "-z", "--", prefix],
        capture_output=True, text=True, check=True).stdout
    for name in filter(None, listed.split("\0")):
        source = REPO / name
        if not source.is_file():  # tracked but deleted in the working tree
            continue
        target = dest / name[len(prefix):]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    return dest


def _lines_starting(text: str, prefixes: tuple[str, ...]) -> list[str]:
    return [line for line in text.splitlines() if line.startswith(prefixes)]


def _example_files(pattern: str) -> list[Path]:
    return sorted(EXAMPLES.glob(pattern)) if EXAMPLES.is_dir() else []


def _config_files() -> list[Path]:
    return _example_files("**/.tcw/tcw-config.yaml")


# ---------------------------------------------------------------------------
# Guard tests


@pytest.mark.parametrize("project_id", sorted(PROJECTS))
def test_12_every_project_validates(tcw, project_id):
    """Row 12, and criterion 4: in place, `tcw -C <project> validate` exits 0
    with no `error:` or `warning:` line."""
    folder = EXAMPLES / PROJECTS[project_id]
    result = tcw(["-C", str(folder), "validate"], REPO)
    bad = _lines_starting(result.out + "\n" + result.err,
                          ("error:", "warning:"))
    assert result.code == 0, result.out + result.err
    assert not bad, bad


def test_project_ids_unique_and_not_tcw():
    """Criteria 1 and 7: every project ID is unique, none is `tcw`, each
    project's folder is named after its ID, and no setup folder (nor
    `examples/` itself) is a project."""
    seen: dict[str, Path] = {}
    for config in _config_files():
        root = config.parent.parent
        project_id = yaml.safe_load(config.read_text())["id"]
        assert project_id != "tcw", root
        assert project_id not in seen, (root, seen.get(project_id))
        assert root.name == project_id, root
        seen[project_id] = root
    if EXAMPLES.is_dir():
        assert not (EXAMPLES / ".tcw").exists()
        for setup in (p for p in EXAMPLES.iterdir() if p.is_dir()):
            assert not (setup / ".tcw").exists(), setup


# The first word of a shell command, or of one after `;`, `&&`, `||` or `|`.
_GIT_CALL = re.compile(r"(?:^|;|&&|\|\||\|)\s*git(?:\s|$)")


def test_hooks_run_no_git():
    """Criterion 5: no hook script under `examples/` invokes `git`."""
    offenders = []
    for script in _example_files("**/.tcw/hooks/*.sh"):
        for number, line in enumerate(script.read_text().splitlines(), 1):
            code = line.split("#", 1)[0]
            if _GIT_CALL.search(code):
                offenders.append(f"{script.relative_to(REPO)}:{number}: {line}")
    assert not offenders, offenders


def _fenced_blocks(text: str) -> list[list[str]]:
    blocks, current = [], None
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            if current is None:
                current = []
            else:
                blocks.append(current)
                current = None
        elif current is not None:
            current.append(line.strip())
    return blocks


def _is_project(folder: str) -> bool:
    return (REPO / folder / ".tcw" / "tcw-config.yaml").is_file()


def test_readme_commands_run_in_a_project():
    """Criterion 12: every `tcw` command in a README under `examples/` either
    uses `tcw -C <project folder>` or follows a `cd <project folder>` in the
    same code block. Folders are read from the repository root."""
    problems = []
    for readme in _example_files("**/README.md"):
        for block in _fenced_blocks(readme.read_text()):
            here = None
            for line in block:
                words = line.split()
                if words[:1] == ["cd"] and len(words) > 1:
                    here = words[1]
                elif words[:1] == ["tcw"]:
                    if words[1:2] == ["-C"] and len(words) > 2:
                        if not _is_project(words[2]):
                            problems.append(f"{readme}: {line}")
                    elif here is None or not _is_project(here):
                        problems.append(f"{readme}: {line}")
    assert not problems, problems


def _bindings(config: dict):
    """Every binding in a configuration's `work.stages` and
    `work.procedures`, as dicts."""
    work = config.get("work") or {}
    for stage in (work.get("stages") or {}).values():
        for key in ("prompt", "pre", "post"):
            for binding in (stage or {}).get(key) or []:
                if isinstance(binding, dict):
                    yield binding
    for procedure in (work.get("procedures") or {}).values():
        for binding in procedure or []:
            if isinstance(binding, dict):
                yield binding


def test_prompt_files_under_prompts():
    """Criteria 5 and 11: every `file:` binding names a path under
    `.tcw/prompts/`, and every `command:` and `generate:` binding runs `sh` on
    a script under `.tcw/hooks/` or `.tcw/prompts/` that exists."""
    problems = []
    for path in _config_files():
        root = path.parent.parent
        for binding in _bindings(yaml.safe_load(path.read_text())):
            if "file" in binding and not str(binding["file"]).startswith(
                    ".tcw/prompts/"):
                problems.append(f"{path}: file {binding['file']}")
            for key in ("command", "generate"):
                if key not in binding:
                    continue
                words = str(binding[key]).split()
                ok = (len(words) >= 2 and words[0] == "sh"
                      and words[1].startswith((".tcw/hooks/", ".tcw/prompts/"))
                      and (root / words[1]).is_file())
                if not ok:
                    problems.append(f"{path}: {key} {binding[key]}")
    assert not problems, problems


def _major_minor(version: str) -> tuple[int, int]:
    major, minor = version.split(".")[:2]
    return int(major), int(minor)


_VERSION_LINE = re.compile(r"^tcw-version:\s*['\"]?([0-9][0-9.]*)", re.M)


def test_tcw_versions():
    """Criterion 9: every `tcw-version` under `examples/` is 4.x and no newer
    in major and minor than this TCW; every one in `shop-web` is at least
    4.3.0."""
    running = _major_minor(tcw_package.__version__)
    problems = []
    for path in _example_files("**/*"):
        if not path.is_file() or path.suffix not in (".yaml", ".yml", ".md"):
            continue
        for version in _VERSION_LINE.findall(path.read_text()):
            found = _major_minor(version)
            if found[0] != 4 or found > running:
                problems.append(f"{path}: {version}")
            if ("complex/shop-web/" in path.as_posix()
                    and tuple(int(p) for p in version.split(".")) < (4, 3, 0)):
                problems.append(f"{path}: {version} (shop-web needs 4.3.0)")
    assert not problems, problems


def test_examples_present():
    """`examples/` exists, and every project folder under it is in
    `PROJECTS`, so a project added without an entry fails here."""
    assert EXAMPLES.is_dir()
    found = {config.parent.parent.relative_to(EXAMPLES).as_posix()
             for config in _config_files()}
    assert found == set(PROJECTS.values())


# ---------------------------------------------------------------------------
# unary: bookshelf


@pytest.fixture
def bookshelf(tmp_path):
    """A copy of the `unary` setup; its `bookshelf` project's folder."""
    return copy_setup("unary", tmp_path / "unary") / "bookshelf"


def test_01_taxonomy(tcw, bookshelf):
    """Row 1: vocabulary terms and features, labels, a nested entry."""
    listed = tcw(["taxonomy", "list"], bookshelf)
    assert listed.code == 0, listed.err
    paths = {line.split("/", 1)[1] for line in listed.out.split()}
    assert paths == {"book", "member", "shelf", "loan", "loan/due-date",
                     "lending", "catalogue"}
    nested = tcw(["taxonomy", "show", "loan/due-date"], bookshelf)
    assert nested.code == 0, nested.err
    assert re.search(r"(?m)^parent:\s*bookshelf\.taxonomy/loan\s*$",
                     nested.out), nested.out
    feature = tcw(["taxonomy", "show", "lending"], bookshelf)
    assert re.search(r"(?m)^kind: Feature$", feature.out), feature.out
    assert "bookshelf.taxonomy/loan" in feature.out
    labelled = tcw(["taxonomy", "list", "--label", "area=lending"], bookshelf)
    assert labelled.code == 0, labelled.err
    assert "bookshelf.taxonomy/loan" in labelled.out.split()


STATUSES = ("Supported", "Partial", "Missing", "Blocked", "Omitted")


def test_02_capabilities(tcw, bookshelf):
    """Row 2: every status, the fields two of them require, the other
    fields, and a capability under another."""
    for status in STATUSES:
        listed = tcw(["capabilities", "list", "--status", status], bookshelf)
        assert listed.code == 0, listed.err
        assert listed.out.split(), status
    renew = tcw(["capabilities", "show", "lending/borrow-a-book/renew"],
                bookshelf)
    assert renew.code == 0, renew.err
    assert "Gaps" in renew.out
    assert "bookshelf.capabilities/lending/borrow-a-book" in renew.out
    fines = tcw(["capabilities", "show", "lending/fines"], bookshelf)
    assert "Blocked by" in fines.out
    borrow = tcw(["capabilities", "show", "lending/borrow-a-book"], bookshelf)
    for field in ("Subject", "Feature", "Priority", "Lifecycle", "Roles",
                  "When"):
        assert field in borrow.out, field
    old = tcw(["capabilities", "show", "catalogue/search-the-catalogue"],
              bookshelf)
    assert "Superseded by" in old.out


def test_33_tcw_links(tcw, bookshelf):
    """Row 33: `tcw://` links between objects, which `validate` checks."""
    assert tcw(["validate"], bookshelf).code == 0
    body = next((bookshelf / "docs" / "capabilities").rglob(
        "find-a-book/description.md"))
    text = body.read_text()
    assert "tcw://bookshelf.taxonomy/book" in text
    body.write_text(text.replace("tcw://bookshelf.taxonomy/book",
                                 "tcw://bookshelf.taxonomy/no-such-entry", 1))
    broken = tcw(["validate"], bookshelf)
    assert broken.code == 1, broken.out + broken.err
    assert "no-such-entry" in broken.out + broken.err
