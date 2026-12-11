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

import json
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
    "recipes": "simple-inheritance/recipes",
    "recipes-mobile": "simple-inheritance/recipes-mobile",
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


def new_item(tcw, project: Path, title: str, *options: str,
             request: str = "") -> str:
    """Make a work item with `tcw work new`; its id-path."""
    made = tcw(["work", "new", title, *options], project, stdin=request)
    assert made.code == 0, made.err
    return made.out.strip().split("/", 1)[1]


def test_05_stage_prompt_bindings(tcw, bookshelf):
    """Row 5: `blob`, `file`, `generate`, `skill` and `inherit: true`
    bindings, two limited by `when:`, and the `{{tcw:request}}` marker."""
    bug = new_item(tcw, bookshelf, "Overdue list shows returned books",
                   "--tag", "bug", request="Returned books stay on the list.")
    other = new_item(tcw, bookshelf, "Show new arrivals",
                     request="Members want to see what came in this week.")
    spec_bug = tcw(["work", "stage", "prompt", "spec", bug], bookshelf)
    spec_other = tcw(["work", "stage", "prompt", "spec", other], bookshelf)
    assert spec_bug.code == 0 and spec_other.code == 0, spec_bug.err
    reproduce = "For a bug, start with the steps that reproduce it."
    for_whom = "Name the member or librarian the change is for."
    assert reproduce in spec_bug.out and for_whom not in spec_bug.out
    assert for_whom in spec_other.out and reproduce not in spec_other.out
    spec_file = (bookshelf / ".tcw/prompts/spec.md").read_text().strip()
    assert spec_file.splitlines()[0] in spec_bug.out
    assert spec_file.splitlines()[0] in spec_other.out
    assert "# Stage: spec" in spec_other.out  # TCW's own text: inherit: true
    plan = tcw(["work", "stage", "prompt", "plan", other], bookshelf)
    assert ("Prompt files in .tcw/prompts: create-work.md implement.md "
            "spec.md") in plan.out, plan.out
    review = tcw(["work", "stage", "prompt", "review", other], bookshelf)
    assert "Invoke the code-review skill." in review.out
    implement = tcw(["work", "stage", "prompt", "implement", other], bookshelf)
    assert "Members want to see what came in this week." in implement.out
    assert "No request was written." not in implement.out
    lifecycle = tcw(["work", "lifecycle"], bookshelf)
    assert lifecycle.code == 0, lifecycle.err
    for shown in ("generate", "code-review", ".tcw/prompts/spec.md",
                  "require-acceptance-criteria.sh", "log-move.sh"):
        assert shown in lifecycle.out, shown


def _item_folder(project: Path, id_path: str) -> Path:
    return project / "docs" / "work" / id_path


def test_06_pre_and_post_hooks(tcw, bookshelf):
    """Row 6: a `pre` hook that refuses a move, with no side effect on a dry
    run, and a `post` hook whose effect is visible."""
    item = new_item(tcw, bookshelf, "Fix the due date on renewals",
                    "--tag", "bug", request="Renewals use the wrong day.")
    assert tcw(["work", "advance", item], bookshelf).code == 0  # -> spec
    folder = _item_folder(bookshelf, item)
    spec = folder / "spec" / "spec.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("# Spec\n\nCount the renewal from the old due date.\n")
    refused = tcw(["work", "advance", item], bookshelf)
    assert refused.code == 3, refused.out + refused.err
    assert "the spec has no '## Acceptance criteria' section" in refused.err
    spec.write_text(spec.read_text() + "\n## Acceptance criteria\n\n1. x\n")
    log = folder / "resources" / "moves.log"
    log.unlink()  # the post hook logged the move into spec; start afresh
    dry = tcw(["work", "advance", item, "--dry-run"], bookshelf)
    assert dry.code == 0, dry.out + dry.err
    assert not log.exists()
    moved = tcw(["work", "advance", item], bookshelf)
    assert moved.code == 0, moved.out + moved.err
    assert log.read_text().splitlines()[-1] == "spec -> plan"


def test_07_procedure_extended(tcw, bookshelf):
    """Row 7: a procedure extended with the project's text after TCW's."""
    shown = tcw(["work", "procedure", "create-work"], bookshelf)
    assert shown.code == 0, shown.err
    builtin = (REPO / "tcw/work/procedures/create-work.md").read_text()
    first = next(line for line in builtin.splitlines() if line.strip())
    own = (bookshelf / ".tcw/prompts/create-work.md").read_text().strip()
    assert first in shown.out
    assert own.splitlines()[0] in shown.out
    assert shown.out.index(first) < shown.out.index(own.splitlines()[0])


def test_08_tags_and_documentation(tcw, bookshelf):
    """Row 8: tags, documentation entries, and `{{tcw:documentation}}`."""
    tags = tcw(["work", "tags", "list"], bookshelf)
    assert tags.code == 0, tags.err
    assert set(tags.out.split()) >= {"bug", "feature", "docs"}
    docs = tcw(["work", "docs"], bookshelf)
    assert docs.code == 0, docs.err
    assert "README.md" in docs.out and "docs/changelog.md" in docs.out
    item = new_item(tcw, bookshelf, "Add a large-print flag", request="x")
    implement = tcw(["work", "stage", "prompt", "implement", item], bookshelf)
    assert "{{tcw:documentation}}" not in implement.out
    # once from TCW's own implement text, once from .tcw/prompts/implement.md
    assert implement.out.count("`docs/changelog.md`") >= 2, implement.out
    assert "This project declares no documentation entries." \
        not in implement.out


def _config(project: Path) -> dict:
    return yaml.safe_load((project / ".tcw/tcw-config.yaml").read_text())


def _write_config(project: Path, data: dict) -> None:
    (project / ".tcw/tcw-config.yaml").write_text(
        yaml.safe_dump(data, sort_keys=False))


def test_09_hook_limits(tcw, bookshelf):
    """Row 9: `work.hooks` limits; a hook past its timeout is stopped."""
    origin = tcw(["project", "config", "--origin"], bookshelf)
    assert origin.code == 0, origin.err
    assert re.search(r"(?m)^\s*timeout: 60\s+# bookshelf, project", origin.out)
    assert re.search(r"(?m)^\s*output-cap: 16384\s+# bookshelf, project",
                     origin.out)
    (bookshelf / ".tcw/hooks/slow.sh").write_text("sleep 5\n")
    config = _config(bookshelf)
    config["work"]["hooks"]["timeout"] = 1
    config["work"]["stages"]["spec"]["pre"] = [
        {"command": "sh .tcw/hooks/slow.sh"}]
    _write_config(bookshelf, config)
    item = new_item(tcw, bookshelf, "Slow check", request="x")
    stopped = tcw(["work", "advance", item], bookshelf)
    assert stopped.code == 3, stopped.out + stopped.err
    assert "exceeded the 1s timeout" in stopped.err


def test_11_environment_override(tcw, bookshelf, monkeypatch):
    """Row 11: `TCW_<KEY>__<PROJECT>` sets a key of the allowed list for one
    project; a shared key cannot be set that way."""
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG")
    monkeypatch.setenv("TCW_USER_NAME__BOOKSHELF", "Sam Example")
    origin = tcw(["project", "config", "--origin"], bookshelf)
    assert origin.code == 0, origin.err
    assert re.search(r"(?m)^\s*name: Sam Example\s+# bookshelf, environment "
                     r"TCW_USER_NAME__BOOKSHELF$", origin.out), origin.out
    monkeypatch.setenv("TCW_WORK_HOOKS_TIMEOUT__BOOKSHELF", "1")
    refused = tcw(["project", "config"], bookshelf)
    assert refused.code == 1
    assert "work.hooks.timeout is a shared key" in refused.err


def items_by_title(tcw, project: Path) -> dict[str, dict]:
    """Every item in the project, ended ones included, by title."""
    listed = tcw(["work", "list", "--all", "--json"], project)
    assert listed.code == 0, listed.err
    return {item["title"]: item
            for item in json.loads(listed.out)["items"]}


def id_path(item: dict) -> str:
    return item["full-id"].split("/", 1)[1]


ALL_STAGES = {"inbox", "request", "spec", "plan", "implement", "review", "qa",
              "completed", "discarded"}


def test_03_items_at_every_stage(tcw, bookshelf):
    """Row 3: an item at every stage, and a postmortem."""
    items = items_by_title(tcw, bookshelf)
    assert {item["stage"] for item in items.values()} == ALL_STAGES
    done = Path(items["Borrow a book"]["path"])
    assert (done / "postmortem" / "postmortem.md").is_file()


def test_04_item_details(tcw, bookshelf):
    """Row 4: a nested child item, `blocked-by`, priority, effort,
    complexity, tags, an assignee, comments, a handoff, rounds and
    `capabilities.yaml`."""
    items = items_by_title(tcw, bookshelf)
    reserve = items["Reserve a book"]
    child = items["Notify a member when a reserved book is back"]
    assert Path(child["path"]).parent == Path(reserve["path"])
    shown = tcw(["work", "show", id_path(reserve)], bookshelf)
    assert shown.code == 0, shown.err
    for line in ("priority: high", "effort: medium", "complexity: high",
                 "tags: feature", "assignee: Robin Example",
                 f"children: {child['full-id']}"):
        assert re.search(rf"(?m)^{re.escape(line)}$", shown.out), line
    comments = shown.out.split("\ncomments:\n", 1)[1]
    assert len(re.findall(r"(?m)^- \d{4}-\d{2}-\d{2}T", comments)) == 2
    search = tcw(["work", "show", id_path(items["Search by author"])],
                 bookshelf)
    assert re.search(rf"(?m)^blocked-by: {re.escape(reserve['full-id'])}$",
                     search.out), search.out
    handoff = tcw(["work", "path", id_path(reserve), "implement",
                   "--handoff"], bookshelf)
    assert handoff.code == 0, handoff.err
    assert any(Path(reserve["path"], "implement").glob("handoff-*.md"))
    assert (Path(reserve["path"]) / "implement" / "round-1.md").is_file()
    done = Path(items["Borrow a book"]["path"])
    declared = yaml.safe_load((done / "capabilities.yaml").read_text())
    assert "bookshelf.capabilities/lending/borrow-a-book" in str(declared)
    for stage in ("review", "qa"):
        assert "verdict: accepted" in (done / stage / "round-1.md").read_text()


def test_34_built_in_gates(tcw, bookshelf):
    """Row 34: the completion gate and the records gate refuse a move."""
    items = items_by_title(tcw, bookshelf)
    at_qa = Path(items["Renew a loan online"]["path"])
    (at_qa / "qa").mkdir(exist_ok=True)
    (at_qa / "qa" / "round-1.md").write_text(
        "---\nverdict: accepted\njudges: 1\n---\n\nTried it; it works.\n")
    (at_qa / "review" / "round-1.md").unlink()
    completion = tcw(["work", "advance", id_path(items["Renew a loan online"])],
                     bookshelf)
    assert completion.code == 3, completion.out + completion.err
    assert "completion gate" in completion.err
    assert "review" in completion.err
    at_implement = items["Reserve a book"]
    (Path(at_implement["path"]) / "capabilities.yaml").write_text(
        "changed:\n"
        "  - bookshelf.capabilities/lending/no-such-capability\n")
    records = tcw(["work", "advance", id_path(at_implement)], bookshelf)
    assert records.code == 3, records.out + records.err
    assert "records gate" in records.err
    assert "no-such-capability" in records.err


def test_35_forced_move(tcw, bookshelf):
    """Row 35: `--force --reason` moves past a refusing check, and the
    comment it records says so."""
    item = id_path(items_by_title(tcw, bookshelf)[
        "Fix renewals counting the wrong day"])
    refused = tcw(["work", "advance", item], bookshelf)
    assert refused.code == 3, refused.out + refused.err
    reason = "the reporter agreed the criteria by phone"
    forced = tcw(["work", "advance", item, "--force", "--reason", reason],
                 bookshelf)
    assert forced.code == 0, forced.out + forced.err
    assert forced.out.strip() == "plan"
    shown = tcw(["work", "show", item], bookshelf)
    assert reason in shown.out
    assert "require-acceptance-criteria.sh" in shown.out  # what it went past


def test_36_discard_and_reopen(tcw, bookshelf):
    """Row 36: a discarded item shows its reason; reopening one needs a
    reason and moves it back."""
    item = items_by_title(tcw, bookshelf)["Barcode scanner support"]
    assert item["stage"] == "discarded"
    shown = tcw(["work", "show", id_path(item)], bookshelf)
    assert "the library has no scanners" in shown.out
    bare = tcw(["work", "advance", id_path(item), "--to", "request"],
               bookshelf)
    assert bare.code == 3, bare.out + bare.err
    assert "needs a --reason" in bare.err
    reopened = tcw(["work", "advance", id_path(item), "--to", "request",
                    "--reason", "the library bought two scanners"], bookshelf)
    assert reopened.code == 0, reopened.out + reopened.err
    assert items_by_title(tcw, bookshelf)[
        "Barcode scanner support"]["stage"] == "request"


def test_37_rename_and_move(tcw, bookshelf):
    """Row 37: renaming and moving an object in each component; references
    to it follow."""
    def ok(*argv):
        result = tcw(list(argv), bookshelf)
        assert result.code == 0, (argv, result.out, result.err)
        return result

    ok("taxonomy", "rename", "shelf", "bookcase")
    ok("taxonomy", "move", "loan/due-date", "--top")
    terms = ok("taxonomy", "list").out.split()
    assert "bookshelf.taxonomy/bookcase" in terms
    assert "bookshelf.taxonomy/due-date" in terms
    assert "bookcase" in ok("taxonomy", "show", "catalogue").out

    ok("capabilities", "rename", "lending/fines", "late-fines")
    ok("capabilities", "move", "catalogue/print-labels", "--into", "lending")
    caps = ok("capabilities", "list").out.split()
    assert "bookshelf.capabilities/lending/late-fines" in caps
    assert "bookshelf.capabilities/lending/print-labels" in caps

    items = items_by_title(tcw, bookshelf)
    renamed = ok("work", "rename", id_path(items["Search by author"]),
                 "search-by-author-or-title")
    assert "search-by-author-or-title" in renamed.out
    child = items["Notify a member when a reserved book is back"]
    ok("work", "move", id_path(child), "--top")
    after = items_by_title(tcw, bookshelf)
    assert after["Search by author"]["full-id"].endswith(
        "-search-by-author-or-title")
    moved = after["Notify a member when a reserved book is back"]
    assert "/" not in id_path(moved)
    assert moved["parent"] == items["Reserve a book"]["full-id"]
    assert ok("validate").code == 0


def test_10_personal_configuration(tcw, bookshelf, monkeypatch):
    """Row 10: a personal-configuration template; copied into place, it
    names the person `--assign-me` uses and adds to a stage's prompt. The
    project's `.tcw/.gitignore` keeps the copy out of git."""
    template = bookshelf / "personal-config.example.yaml"
    personal = bookshelf / ".tcw" / "tcw-config.local.yaml"
    assert "/tcw-config.local.yaml" in (
        bookshelf / ".tcw" / ".gitignore").read_text().split()
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG")
    shutil.copy(template, personal)
    item = id_path(items_by_title(tcw, bookshelf)["Show a book's shelf on its page"])
    assigned = tcw(["work", "edit", item, "--assign-me"], bookshelf)
    assert assigned.code == 0, assigned.err
    shown = tcw(["work", "show", item], bookshelf)
    assert re.search(r"(?m)^assignee: Robin Example$", shown.out), shown.out
    prompt = tcw(["work", "stage", "prompt", "implement", item], bookshelf)
    assert prompt.code == 0, prompt.err
    assert "Before you start, read the notes in my-notes.md." in prompt.out
    assert "Keep each change small" in prompt.out  # the project's, kept
    assert "# Stage: implement" in prompt.out      # and TCW's own


# ---------------------------------------------------------------------------
# simple-inheritance: recipes (the parent) and recipes-mobile (the child)


@pytest.fixture
def family(tmp_path):
    """A copy of the `simple-inheritance` setup; its folder."""
    return copy_setup("simple-inheritance", tmp_path / "simple-inheritance")


@pytest.fixture
def mobile(family):
    """The copied child project, `recipes-mobile`."""
    return family / "recipes-mobile"


def test_13_parent_found_next_door(tcw, mobile, tmp_path):
    """Row 13: the child finds its parent in the folder next to it, with no
    manifest; copied alone, its parent is reported unresolved."""
    info = tcw(["project", "info"], mobile)
    assert info.code == 0, info.err
    assert re.search(r"(?m)^\s+recipes \(inherit: all\)$", info.out), info.out
    assert re.search(r"(?m)^load order: recipes, recipes-mobile$", info.out)
    as_json = tcw(["project", "info", "--json"], mobile)
    [parent] = json.loads(as_json.out)["project"]["parents"]
    assert parent["id"] == "recipes" and parent["present"] is True
    assert Path(parent["path"]).resolve() == (mobile.parent
                                               / "recipes").resolve()
    alone = tmp_path / "alone" / "recipes-mobile"
    shutil.copytree(mobile, alone)
    checked = tcw(["validate"], alone)
    assert checked.code == 0, checked.out + checked.err
    report = checked.out + checked.err
    assert "recipes" in report and "unresolved" in report, report


def test_14_inherited_records(tcw, mobile):
    """Row 14: inherited taxonomy and capabilities, by full identifier,
    with `--scope up`."""
    own = tcw(["capabilities", "list"], mobile)
    assert own.code == 0, own.err
    assert "recipes.capabilities/recipes/share-a-recipe" not in own.out.split()
    up = tcw(["capabilities", "list", "--scope", "up"], mobile)
    assert up.code == 0, up.err
    assert "recipes.capabilities/recipes/share-a-recipe" in up.out.split()
    terms = tcw(["taxonomy", "list", "--scope", "up"], mobile)
    assert terms.code == 0, terms.err
    assert "recipes.taxonomy/ingredient" in terms.out.split()


def test_15_capability_override(tcw, mobile):
    """Row 15: a capability override written by `set`, shown by `show`."""
    shown = tcw(["capabilities", "show", "recipes/add-a-recipe"], mobile)
    assert shown.code == 0, shown.err
    assert re.search(r"(?m)^overrides: recipes\.capabilities/recipes/"
                     r"add-a-recipe$", shown.out), shown.out
    assert re.search(r"(?m)^Status: Partial$", shown.out), shown.out
    assert "no photo editing yet" in shown.out


def test_16_taxonomy_override(tcw, mobile):
    """Row 16: a taxonomy override holding only its labels."""
    shown = tcw(["taxonomy", "show", "recipe"], mobile)
    assert shown.code == 0, shown.err
    assert "Recipe card" in shown.out, shown.out
    assert re.search(r"(?m)^overrides: recipes\.taxonomy/recipe$",
                     shown.out), shown.out


def test_17_attached_documents(tcw, mobile, family):
    """Row 17: the parent's `prependedDocs`, then the description, then the
    child's `appendedDocs`; an override listing neither list keeps the
    parent's (`view-a-recipe`'s `appendedDocs`)."""
    shown = tcw(["capabilities", "show", "recipes/add-a-recipe"], mobile)
    assert shown.code == 0, shown.err
    before = (family / "recipes/docs/capabilities/recipes/add-a-recipe/"
              "resources/before-you-start.md").read_text().strip()
    description = (family / "recipes/docs/capabilities/recipes/add-a-recipe/"
                   "description.md").read_text().strip()
    out = shown.out
    assert before.splitlines()[0] in out, out
    assert description.splitlines()[0] in out, out
    assert "take a photo" in out, out
    assert (out.index(before.splitlines()[0])
            < out.index(description.splitlines()[0])
            < out.index("take a photo"))
    view = tcw(["capabilities", "show", "recipes/view-a-recipe"], mobile)
    assert view.code == 0, view.err
    assert re.search(r"(?m)^overrides: recipes\.capabilities/recipes/"
                     r"view-a-recipe$", view.out), view.out
    assert re.search(r"(?m)^Priority: P1$", view.out), view.out
    parent_view = family / "recipes/docs/capabilities/recipes/view-a-recipe"
    view_text = (parent_view / "description.md").read_text().strip()
    kept = (parent_view / "resources/allergies.md").read_text().strip()
    assert view.out.index(view_text) < view.out.index(kept), view.out
    assert before.splitlines()[0] not in view.out
    assert "take a photo" not in view.out


def test_18_undo_override(tcw, mobile):
    """Row 18: `capabilities reset` and `taxonomy rm` undo an override."""
    reset = tcw(["capabilities", "reset", "recipes/add-a-recipe"], mobile)
    assert reset.code == 0, reset.err
    # no longer this project's own: `show` without `--scope up` refuses
    gone = tcw(["capabilities", "show", "recipes/add-a-recipe"], mobile)
    assert gone.code == 4 and "--scope up" in gone.err, gone.err
    shown = tcw(["capabilities", "show", "recipes/add-a-recipe", "--scope",
                 "up"], mobile)
    assert shown.code == 0, shown.err
    assert re.search(r"(?m)^owner: recipes$", shown.out), shown.out
    assert not re.search(r"(?m)^overrides:", shown.out), shown.out
    assert re.search(r"(?m)^Status: Supported$", shown.out), shown.out
    removed = tcw(["taxonomy", "rm", "recipe"], mobile)
    assert removed.code == 0, removed.err
    term = tcw(["taxonomy", "show", "recipe", "--scope", "up"], mobile)
    assert term.code == 0, term.err
    assert re.search(r"(?m)^owner: recipes$", term.out), term.out
    assert "Recipe card" not in term.out
    assert "Recipe" in term.out


def test_19_inherited_tags(tcw, mobile):
    """Row 19: `work.tags` with `- inherit: true` adds the parent's."""
    tags = tcw(["work", "tags", "list"], mobile)
    assert tags.code == 0, tags.err
    assert set(tags.out.split()) == {"feature", "bug", "offline"}


def test_20_add_at_inherited_path_refused(tcw, mobile):
    """Row 20: `capabilities add` at an inherited path is refused."""
    refused = tcw(["capabilities", "add", "recipes/share-a-recipe",
                   "Share a recipe", "--status", "Supported"], mobile,
                  stdin="Send a recipe to a friend.")
    assert refused.code == 3, refused.out + refused.err
    assert "set" in refused.err


def test_21_drift(tcw, mobile):
    """Row 21: `capabilities drift` names inherited capabilities the child
    never ruled on, and exits 1."""
    drift = tcw(["capabilities", "drift"], mobile)
    assert drift.code == 1, drift.out + drift.err
    found = {line.split(": ")[1] for line in drift.out.splitlines()
             if line.startswith("unreviewed: ")}
    assert {"recipes.capabilities/recipes/scale-a-recipe",
            "recipes.capabilities/recipes/share-a-recipe"} <= found, drift.out
    # the override that set a status has been ruled on
    assert not any(f.endswith("/recipes/add-a-recipe") for f in found)


def test_22_disabled_stage(tcw, mobile):
    """Row 22: `qa` disabled, so a completed item needs only its review
    verdict."""
    lifecycle = tcw(["work", "lifecycle", "--json"], mobile)
    assert lifecycle.code == 0, lifecycle.err
    stages = {stage["name"]: stage
              for stage in json.loads(lifecycle.out)["stages"]}
    assert stages["qa"]["enabled"] is False
    done = items_by_title(tcw, mobile)["Save recipes for offline use"]
    assert done["stage"] == "completed"
    folder = Path(done["path"])
    assert "verdict: accepted" in (folder / "review/round-1.md").read_text()
    assert not (folder / "qa").exists()
